"""TRC1 CUDA telemetry and frozen-forward engineering (never new LR fits).

The probe consumes four already sealed candidate/repeat models and an already
released, cached held-C post tensor without labels. Jobs repeat these four
models: a 32-job forward test is not 32 distinct models or 32 concurrent solves.
Dynamic LBFGS/Newton is deliberately outside every stream/Graph experiment.
"""
from __future__ import annotations

from contextlib import contextmanager
import csv
import io
import os
import shutil
import subprocess
import threading
import time

import numpy as np
import torch

import common as c

TOLERANCE = 1e-10
REPETITIONS = 10
JOB_TIERS = (32,16,8)
MAX_STREAMS = 8


def _psutil_metrics(process,state):
    cpu=process.cpu_times()
    cpu_seconds=float(cpu.user+cpu.system)
    now=time.perf_counter()
    last=state.get('cpu')
    percent=None if last is None else 100.*(cpu_seconds-last[1])/max(now-last[0],1e-9)
    state['cpu']=(now,cpu_seconds)
    import psutil
    return dict(process_CPU_seconds=cpu_seconds,process_CPU_one_core_percent=percent,
        process_RSS_bytes=int(process.memory_info().rss),system_CPU_percent=psutil.cpu_percent(None),
        system_memory_used_bytes=int(psutil.virtual_memory().used),CPU_source='psutil')


def _stdlib_metrics(state):
    # No installation or CPU numerical fallback is needed when psutil is absent.
    cpu=os.times();cpu_seconds=float(cpu.user+cpu.system);now=time.perf_counter()
    last=state.get('cpu');state['cpu']=(now,cpu_seconds)
    result=dict(process_CPU_seconds=cpu_seconds,process_CPU_one_core_percent=None if last is None
        else 100.*(cpu_seconds-last[1])/max(now-last[0],1e-9),CPU_source='os.times',
        process_RSS_bytes=None,system_CPU_percent=None,system_memory_used_bytes=None)
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[
                (name,ctypes.c_size_t) for name in ('PeakWorkingSetSize','WorkingSetSize',
                'QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage',
                'QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        handle=ctypes.windll.kernel32.GetCurrentProcess()
        counters=Counters();counters.cb=ctypes.sizeof(counters)
        if ctypes.windll.psapi.GetProcessMemoryInfo(handle,ctypes.byref(counters),counters.cb):
            result['process_RSS_bytes']=int(counters.WorkingSetSize)
    return result


def _number(text):
    try:
        value=float(text.strip())
        return value if np.isfinite(value) else None
    except (TypeError,ValueError):
        return None


class Monitor:
    """Two-second telemetry; only new OUT is written, no package is opened."""
    def __init__(self,interval=2.):
        c.require(float(interval)==2.,'Registered monitor cadence is two seconds')
        self.interval=2.;self.samples=[];self._stop=threading.Event();self._thread=None
        self._state={};self._process=None;self._summary=None;self._started=None
        self._smi=shutil.which('nvidia-smi')
        self._path=c.OUT/'P2/telemetry-samples.jsonl'
        self._stream=None

    def _sample(self):
        row=dict(unix=time.time(),activity_seconds=c.elapsed(),pid=os.getpid(),
            phase=c._PHASE,telemetry_only=True,new_fits=0)
        try:
            row.update(_psutil_metrics(self._process,self._state) if self._process is not None
                       else _stdlib_metrics(self._state))
        except Exception as exc:
            row['CPU_monitor_error']=type(exc).__name__+': '+str(exc)
        try:
            if torch.cuda.is_available():
                row.update(CUDA_allocated_bytes=int(torch.cuda.memory_allocated(0)),
                    CUDA_reserved_bytes=int(torch.cuda.memory_reserved(0)),
                    CUDA_peak_allocated_bytes=int(torch.cuda.max_memory_allocated(0)),
                    CUDA_peak_reserved_bytes=int(torch.cuda.max_memory_reserved(0)))
            else:
                row['CUDA_available']=False
        except Exception as exc:
            row['CUDA_monitor_error']=type(exc).__name__+': '+str(exc)
        if self._smi is None:
            row.update(nvidia_smi_status='missing',GPU_telemetry_available=False,
                CPU_training_fallback=False)
        else:
            try:
                result=subprocess.run([self._smi,
                    '--query-gpu=index,name,utilization.gpu,utilization.memory,memory.used,memory.total,power.draw',
                    '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=3.,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if result.returncode:
                    row.update(nvidia_smi_status='query_failed',nvidia_smi_returncode=result.returncode,
                        nvidia_smi_error=result.stderr.strip()[:1000],GPU_telemetry_available=False)
                else:
                    gpus=[]
                    for fields in csv.reader(io.StringIO(result.stdout)):
                        if len(fields)!=7:continue
                        gpus.append(dict(index=fields[0].strip(),name=fields[1].strip(),
                            utilization_GPU_percent=_number(fields[2]),
                            utilization_memory_percent=_number(fields[3]),
                            memory_used_MiB=_number(fields[4]),memory_total_MiB=_number(fields[5]),
                            power_W=_number(fields[6])))
                    row.update(nvidia_smi_status='ok' if gpus else 'unparsed',
                        GPU_telemetry_available=bool(gpus),GPUs=gpus)
            except Exception as exc:
                row.update(nvidia_smi_status='query_exception',GPU_telemetry_available=False,
                    nvidia_smi_error=type(exc).__name__+': '+str(exc))
        self.samples.append(row)
        self._stream.write(c.encoded(row).decode('utf-8')+'\n');self._stream.flush()

    def _loop(self):
        while not self._stop.is_set():
            started=time.perf_counter()
            try:self._sample()
            except Exception as exc:
                self.samples.append(dict(unix=time.time(),activity_seconds=c.elapsed(),
                    monitor_write_error=type(exc).__name__+': '+str(exc)))
            self._stop.wait(max(0.,self.interval-(time.perf_counter()-started)))

    def start(self):
        c.require(self._thread is None and c.OUT.exists(),
                  'Monitor starts once after new runtime initialization')
        c.require(not self._path.exists(),'Existing telemetry retained, no append/restart')
        try:
            import psutil
            self._process=psutil.Process(os.getpid())
            psutil.cpu_percent(None)
        except ImportError:
            self._process=None
        self._started=time.perf_counter();self._started_unix=time.time()
        self._stream=c.writable(self._path).open('w',encoding='utf-8',newline='\n')
        self._thread=threading.Thread(target=self._loop,name='TRC1-telemetry',daemon=True)
        self._thread.start()
        return self

    def stop(self):
        if self._summary is not None:return self._summary
        c.require(self._thread is not None,'Monitor was not started')
        self._stop.set();self._thread.join(timeout=5.)
        c.require(not self._thread.is_alive(),'Telemetry query failed to finish within bounded tail')
        # Include the final CUDA allocator peak even if a short Graph probe ran
        # entirely between two periodic samples. This is an explicit end sample.
        self._sample()
        self._stream.flush();self._stream.close()
        gpus=[gpu for row in self.samples for gpu in row.get('GPUs',[]) if gpu['index']=='0']
        def values(name):return [v[name] for v in gpus if v.get(name) is not None]
        util=values('utilization_GPU_percent');used=values('memory_used_MiB')
        self._summary=dict(passed=True,telemetry_only=True,interval_seconds=self.interval,
            started_unix=self._started_unix,ended_unix=time.time(),
            wall_seconds=time.perf_counter()-self._started,samples=len(self.samples),
            nvidia_smi_executable=self._smi,nvidia_smi_missing=self._smi is None,
            successful_GPU_samples=len(gpus),GPU_utilization_mean_percent=float(np.mean(util)) if util else None,
            GPU_utilization_max_percent=max(util) if util else None,
            GPU_memory_used_peak_MiB=max(used) if used else None,
            CUDA_peak_allocated_bytes=max((v.get('CUDA_peak_allocated_bytes',0) for v in self.samples),default=0),
            CUDA_peak_reserved_bytes=max((v.get('CUDA_peak_reserved_bytes',0) for v in self.samples),default=0),
            CPU_one_core_percent_max=max((v['process_CPU_one_core_percent'] for v in self.samples
                if v.get('process_CPU_one_core_percent') is not None),default=None),
            process_RSS_peak_bytes=max((v['process_RSS_bytes'] for v in self.samples
                if v.get('process_RSS_bytes') is not None),default=None),
            sampler_errors=sum('monitor_write_error' in v or v.get('nvidia_smi_status') in
                {'query_failed','query_exception','unparsed'} for v in self.samples),
            sample_path=c.rel(self._path),new_fits=0,CPU_training_fallback=False,
            inference_or_solver_speedup_not_inferred_from_utilization=True)
        c.write(c.OUT/'P2/telemetry-summary.json',self._summary)
        return self._summary

    def __enter__(self):return self.start()
    def __exit__(self,exc_type,exc,tb):self.stop();return False


@contextmanager
def monitor():
    value=Monitor().start()
    try:yield value
    finally:value.stop()


def _forward(model,raw):
    return ((raw-model['mu'])/model['scale'])@model['weight'].T+model['bias']


def _error(actual,reference,name):
    error=float((actual-reference).abs().max())
    c.require(torch.isfinite(actual).all() and error<=TOLERANCE,
              'Frozen-forward arithmetic exceeds unchanged1e-10: '+name)
    return error


def _time(fn,repetitions=REPETITIONS):
    torch.cuda.synchronize();started=time.perf_counter()
    output=None
    with torch.no_grad():
        for _ in range(repetitions):c.guard();output=fn()
    torch.cuda.synchronize()
    return output,time.perf_counter()-started


def _tier(models,raw,jobs):
    chosen=[models[j%4] for j in range(jobs)]
    with torch.no_grad():
        references=torch.stack([_forward(model,raw) for model in chosen])
        mu=torch.stack([model['mu'] for model in chosen])
        scale=torch.stack([model['scale'] for model in chosen])
        weight=torch.stack([model['weight'] for model in chosen])
        bias=torch.stack([model['bias'] for model in chosen])
    def serial():return torch.stack([_forward(model,raw) for model in chosen])
    def batched():
        # Include normalization in every timed/captured forward as in serial;
        # do not compare a cached-preprocessing Graph against raw eager input.
        x=(raw[None]-mu[:,None,:])/scale[:,None,:]
        return torch.bmm(x,weight.transpose(1,2))+bias[:,None,:]
    serial_output,serial_s=_time(serial)
    serial_error=_error(serial_output,references,'serial-'+str(jobs))
    batched_output,batch_s=_time(batched)
    batch_error=_error(batched_output,references,'bmm-'+str(jobs))
    current=torch.cuda.current_stream()
    streams=[torch.cuda.Stream() for _ in range(min(MAX_STREAMS,jobs))]
    for stream in streams:stream.wait_stream(current)
    def streamed():
        output=[]
        for j,model in enumerate(chosen):
            with torch.cuda.stream(streams[j%len(streams)]):output.append(_forward(model,raw))
        for stream in streams:stream.synchronize()
        return torch.stack(output)
    streams_output,streams_s=_time(streamed)
    streams_error=_error(streams_output,references,'streams-'+str(jobs))
    graph_status=dict(attempted=True,enabled=False,captured='static frozen forward only',
        dynamic_LBFGS_captured=False,new_fits=0)
    graph=None;graph_output=None
    try:
        # Warming and capture do not use labels, optimize weights, or change raw.
        warm=torch.cuda.Stream();warm.wait_stream(torch.cuda.current_stream())
        with torch.cuda.stream(warm),torch.no_grad():
            for _ in range(3):batched()
        torch.cuda.current_stream().wait_stream(warm)
        graph=torch.cuda.CUDAGraph()
        with torch.cuda.graph(graph),torch.no_grad():graph_output=batched()
        _,graph_s=_time(graph.replay)
    except c.SafeStop:
        raise
    except RuntimeError as exc:
        # Static Graph support is optional. An arithmetic result, if available,
        # is checked below outside this optional-backend exception boundary.
        graph_status.update(reason=type(exc).__name__+': '+str(exc),
                            result='optional Graph unavailable; eager CUDA remains')
    else:
        graph_error=_error(graph_output,references,'CUDA-Graph-'+str(jobs))
        graph_status.update(enabled=True,max_logit_error=graph_error,
            total_seconds=graph_s,seconds_per_replay=graph_s/REPETITIONS,
            speedup_vs_serial=serial_s/graph_s if graph_s>0 else None)
    return dict(jobs=jobs,distinct_frozen_models=4,logical_alias_jobs=jobs-4,
        input_rows=len(raw),streams=len(streams),repetitions=REPETITIONS,
        normalization_included_in_each_timed_forward=True,
        serial_total_seconds=serial_s,batched_total_seconds=batch_s,
        streams_total_seconds=streams_s,
        serial_max_logit_error=serial_error,batched_max_logit_error=batch_error,
        streams_max_logit_error=streams_error,
        batched_speedup_vs_serial=serial_s/batch_s if batch_s>0 else None,
        streams_speedup_vs_serial=serial_s/streams_s if streams_s>0 else None,
        graph=graph_status,passed=True)


def run(models,raw):
    """Frozen 32/16/8-job probe from cached released held-C raw167 only."""
    c.guard();started=time.perf_counter()
    c.require(c._PHASE=='P2' and c._ACTIVE is not None and c._ACTIVE['released'],
              'Static forward probe requires the completed released P1 scope')
    c.require(isinstance(models,(list,tuple)) and len(models)==4,
              'Static probe uses exactly three sealed candidates plus zero repeat')
    c.require(raw.is_cuda and raw.dtype==torch.float64 and raw.ndim==2 and
              raw.shape[1]==167 and torch.isfinite(raw).all() and len(raw) in {12,16},
              'Probe requires cached label-free released held-C post CUDA64')
    scope={k:c._ACTIVE[k] for k in ['role_id','fold','K','released']}
    accepted=[v for v in c._FIT_RECORDS if v['role_id']==scope['role_id'] and
        v['fold']==scope['fold'] and v['K']==scope['K'] and v['state']=='accepted']
    c.require(len(accepted)==4 and
              sorted((int(v['candidate_id']),bool(v['repeat'])) for v in accepted)==
              [(0,False),(0,True),(1,False),(2,False)],
              'Probe scope lacks all three accepted candidates and independent zero')
    for model in models:
        for key,shape in [('weight',(6,167)),('bias',(6,)),('mu',(167,)),('scale',(167,))]:
            v=model[key]
            c.require(v.is_cuda and v.dtype==torch.float64 and tuple(v.shape)==shape and
                      torch.isfinite(v).all(),'Probe frozen model schema: '+key)
        c.require((model['scale']>0).all(),'Probe frozen scale must be positive')
    started_fits=len(c._FIT_RECORDS);tiers=[]
    for jobs in JOB_TIERS:
        c.guard()
        try:tiers.append(_tier(models,raw,jobs))
        except torch.cuda.OutOfMemoryError as exc:
            tiers.append(dict(jobs=jobs,passed=False,unsupported_memory=True,
                reason=str(exc),new_fits=0))
            torch.cuda.empty_cache()
    c.require(any(v.get('passed') for v in tiers),'No registered frozen-forward tier is feasible')
    c.require(len(c._FIT_RECORDS)==started_fits,'Static forward probe unexpectedly fitted a model')
    successful=[v for v in tiers if v.get('passed')]
    result=dict(passed=True,scope=scope,input_source='cached held-C post after release',
        input_rows=len(raw),input_columns=167,labels_received=False,package_reads=0,
        new_fits=0,parameter_updates=0,physical_models=4,job_tiers=list(JOB_TIERS),
        max_streams=MAX_STREAMS,largest_passed_forward_job_tier=max(v['jobs'] for v in successful),
        serial_LR_only=True,concurrent_LR_verified=False,batched_solver_verified=False,
        CUDA_Graph_dynamic_solver=False,model_and_loss_changed=False,
        tolerance=TOLERANCE,dtype='CUDA float64',tiers=tiers,
        original_gradient_and_objective_replay='the same four accepted student receipts, not a new fit',
        original_max_gradient=max(v['optimizer']['max_gradient'] for v in accepted),
        original_objective_replay_error=max(v['optimizer']['objective_replay_error'] for v in accepted),
        original_gradient_replay_error=max(v['optimizer']['gradient_replay_error'] for v in accepted),
        measured_scope='tiny frozen inference only; do not extrapolate these speedups to NR2 fitting',
        wall_seconds=time.perf_counter()-started)
    c.write(c.OUT/'P2/cuda-forward-probe.json',result)
    return result
