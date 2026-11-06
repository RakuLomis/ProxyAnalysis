"""Bounded MFP1 execution resources; no model, data, or optimizer changes.

Four persistent Python workers own four persistent CUDA streams.  A map waits
for its input-producing caller stream and bounds in-flight tasks to four.
Worker cleanup only drops unreachable local references; allocator collection
is an explicit *idle, after-scope* operation.  Returned tensors and caller
assets are never modified or deleted.  This module performs no file reads.
"""
from __future__ import annotations

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import gc
import threading
import time

import torch

VERSION = 'MFP1-four-persistent-workers-streams-idle-reclamation-v1'


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1 bounded resources: '+message)


class BoundedPool:
    """Fixed four-stream pool; ``map`` returns results in input order.

    ``guard`` is called before scheduling and before each task's function.
    ``callback`` receives only event-name/metadata.  It is never allowed to
    replace a model exception during worker-finally cleanup; callback failures
    are retained in ``snapshot()['callback_errors']`` for caller acceptance.
    """

    def __init__(self, workers=4, *, device=None, guard=None, callback=None):
        require(int(workers) == 4, 'registered resource policy requires exactly four workers')
        require(torch.cuda.is_available(), 'CUDA execution required; no CPU fallback')
        self.workers = 4
        self.device = torch.device('cuda', torch.cuda.current_device()) if device is None else torch.device(device)
        require(self.device.type == 'cuda', 'CUDA stream device')
        if self.device.index is None:
            self.device = torch.device('cuda', torch.cuda.current_device())
        self.guard = guard or (lambda: None)
        self.callback = callback
        self._lock = threading.RLock()
        self._thread = threading.local()
        self._next_worker = 0
        self._active = 0
        self._peak_active = 0
        self._submitted = 0
        self._completed = 0
        self._failed = 0
        self._map_running = False
        self._closed = False
        self._callback_errors = []
        self._cleanup_history = []
        self._streams = [torch.cuda.Stream(device=self.device) for _ in range(4)]
        self._executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix='MFP1-fixed-CUDA',
                                            initializer=self._initialize_worker)
        # Eagerly create all four workers once.  This is a CPU-only barrier;
        # no task, model, tensor payload, or training operation is performed.
        barrier = threading.Barrier(4)
        ready = [self._executor.submit(lambda: barrier.wait(timeout=30)) for _ in range(4)]
        try:
            for future in ready:
                future.result()
            require(self._next_worker == 4, 'all persistent workers initialized')
        except BaseException:
            self._executor.shutdown(wait=True, cancel_futures=True)
            self._closed = True
            raise
        self._emit('resource_pool_started', **self.snapshot())

    def _initialize_worker(self):
        with self._lock:
            index = self._next_worker
            require(index < 4, 'no additional worker beyond fixed pool')
            self._next_worker += 1
        torch.cuda.set_device(self.device)
        self._thread.index = index
        self._thread.stream = self._streams[index]

    def _emit(self, event, **metadata):
        if self.callback is None:
            return
        try:
            self.callback(event, **metadata)
        except BaseException as exc:
            with self._lock:
                if len(self._callback_errors) < 32:
                    self._callback_errors.append(dict(event=event,
                        error_type=type(exc).__name__, message=str(exc)))

    def snapshot(self):
        with self._lock:
            return dict(version=VERSION, workers=4, persistent_streams=4,
                initialized_workers=self._next_worker, active_tasks=self._active,
                peak_active_tasks=self._peak_active, submitted_tasks=self._submitted,
                completed_tasks=self._completed, failed_tasks=self._failed,
                map_running=self._map_running, closed=self._closed,
                device=str(self.device), callback_errors=list(self._callback_errors),
                worker_allocator_empty_cache=False,
                numerical_policy_changed=False, model_or_data_reads=0)

    def _invoke(self, function, job, input_ready):
        self.guard()
        index, stream = self._thread.index, self._thread.stream
        started = time.perf_counter()
        with self._lock:
            self._active += 1
            self._peak_active = max(self._peak_active, self._active)
        failed = False
        try:
            with torch.cuda.stream(stream):
                stream.wait_event(input_ready)
                self.guard()
                result = function(job)
                stream.synchronize()
            with self._lock:
                self._completed += 1
            return result
        except BaseException:
            failed = True
            # Work already launched by a failing numerical function must finish
            # before releasing its unreachable references.  Do not replace its
            # original exception if synchronization also reports a CUDA error.
            try:
                stream.synchronize()
            except BaseException as sync_error:
                self._emit('resource_failed_stream_sync', worker=index,
                           error_type=type(sync_error).__name__, message=str(sync_error))
            with self._lock:
                self._failed += 1
            raise
        finally:
            with self._lock:
                self._active -= 1
            # No gc/empty_cache/device-wide synchronization in a live worker.
            # Assignment only removes this wrapper's local ownership; outputs
            # retained in its Future and caller assets remain untouched.
            job = None
            function = None
            input_ready = None
            self._emit('resource_task_finished', worker=index, failed=failed,
                       seconds=time.perf_counter()-started)

    def map(self, function, jobs):
        require(callable(function), 'callable task function')
        with self._lock:
            require(not self._closed and not self._map_running, 'open idle pool before map')
            self._map_running = True
        pending, results = {}, {}
        submitted = 0
        iterator = iter(jobs)
        exhausted = False
        ready = torch.cuda.Event()
        ready.record(torch.cuda.current_stream(self.device))
        def fill():
            nonlocal submitted, exhausted
            while not exhausted and len(pending) < 4:
                self.guard()
                try:
                    job = next(iterator)
                except StopIteration:
                    exhausted = True
                    break
                future = self._executor.submit(self._invoke, function, job, ready)
                pending[future] = submitted
                submitted += 1
                with self._lock:
                    self._submitted += 1
        try:
            fill()
            while pending:
                self.guard()
                finished, _ = wait(tuple(pending), return_when=FIRST_COMPLETED)
                # Resolve the whole finished set before scheduling more.  An
                # exception stops new submissions but cannot erase already
                # sealed endpoints from concurrently completed functions.
                for future in finished:
                    index = pending.pop(future)
                    results[index] = future.result()
                fill()
            return [results[index] for index in range(submitted)]
        except BaseException as exc:
            for future in pending:
                future.cancel()
            if pending:
                wait(tuple(pending))
            try:
                exc.mfp1_resource_state = dict(self.snapshot(),
                    completed_return_values=len(results), map_submitted_tasks=submitted,
                    metadata_endpoint_recovery_required=True, in_flight_work_drained=True)
            except Exception:
                pass
            raise
        finally:
            pending.clear()
            results.clear()
            iterator = None
            jobs = None
            function = None
            ready = None
            with self._lock:
                self._map_running = False

    def _memory(self):
        return dict(allocated_bytes=int(torch.cuda.memory_allocated(self.device)),
                    reserved_bytes=int(torch.cuda.memory_reserved(self.device)),
                    process_peak_allocated_bytes=int(torch.cuda.max_memory_allocated(self.device)),
                    process_peak_reserved_bytes=int(torch.cuda.max_memory_reserved(self.device)))

    def scope_cleanup(self, label=None):
        """Reclaim only unreachable allocations after caller drops scope refs.

        This method cannot make reachable ``loaded/jobs/features`` disappear:
        the caller must release those after sealing/readback.  Active maps and
        workers are rejected rather than clearing another task's allocations.
        Process peak counters are observed and never reset.
        """
        with self._lock:
            require(not self._map_running and self._active == 0,
                    'scope cleanup requires all pool workers idle')
        started = time.perf_counter()
        for stream in self._streams:
            stream.synchronize()
        before = self._memory()
        collected = int(gc.collect())
        with torch.cuda.device(self.device):
            torch.cuda.empty_cache()
        after = self._memory()
        record = dict(version=VERSION, label=label, passed=True,
            before=before, after=after, python_unreachable_collected=collected,
            released_reserved_bytes=before['reserved_bytes']-after['reserved_bytes'],
            seconds=time.perf_counter()-started, active_workers=0,
            caller_owned_tensors_unchanged=True, process_peak_counters_reset=False,
            model_or_data_reads=0)
        with self._lock:
            self._cleanup_history.append(record)
        self._emit('resource_scope_cleanup', **record)
        return record

    def close(self):
        with self._lock:
            require(not self._map_running, 'close after synchronous map returns')
            if self._closed:
                return dict(self.snapshot(), already_closed=True,
                            cleanup_history=list(self._cleanup_history))
            self._closed = True
        self._executor.shutdown(wait=True, cancel_futures=True)
        cleanup = self.scope_cleanup('pool-close')
        return dict(self.snapshot(), already_closed=False, close_cleanup=cleanup,
                    cleanup_history=list(self._cleanup_history))

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
        return False


def synthetic():
    """Only arithmetic/resource checks, zero fitting and zero asset reads."""
    source = torch.arange(8, device='cuda', dtype=torch.float64)
    pool = BoundedPool(4)
    first = pool.map(lambda index: source[index].square(), range(8))
    require([float(value) for value in first] == [float(j*j) for j in range(8)],
            'persistent-stream results preserve input order and producer dependency')
    initial = pool.snapshot()
    second = pool.map(lambda index: source[index]+1, range(8))
    require([float(value) for value in second] == [float(j+1) for j in range(8)]
            and pool.snapshot()['initialized_workers'] == 4, 'second map reuses same workers')
    # An error must stop new work, drain existing work, preserve the exception,
    # and return the pool to an idle state suitable for closeout.
    try:
        pool.map(lambda index: (_ for _ in ()).throw(ValueError('synthetic-stop'))
                 if index == 0 else index, range(8))
    except ValueError as exc:
        require(str(exc) == 'synthetic-stop' and hasattr(exc, 'mfp1_resource_state'),
                'original worker error and metadata preserved')
    else:
        raise AssertionError('synthetic task failure was swallowed')
    require(not pool.snapshot()['map_running'] and pool.snapshot()['active_tasks'] == 0,
            'failed map safely drained before cleanup')
    del first, second, source
    cleanup = pool.scope_cleanup('synthetic-scope')
    closed = pool.close()
    return dict(passed=True, workers=initial['initialized_workers'], persistent_streams=4,
                failed_tasks=closed['failed_tasks'], peak_active_tasks=closed['peak_active_tasks'],
                scope_cleanup=cleanup, closed=closed['closed'], new_fits=0,
                model_or_data_reads=0)
