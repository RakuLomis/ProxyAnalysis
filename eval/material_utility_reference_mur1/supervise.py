"""Stdlib-only persistent launcher; never writes an MUR1 scientific state.

CLI::

    python supervise.py --command-json command.json --out-dir launcher/run-id

``command.json`` has ``argv`` (absolute Pytorch312 python and a workspace
Python script, optionally ``-u``/``-B`` before that script), ``workdir``, and
optional explicit environment overrides ``env``.  No shell is invoked.  Start
this supervisor outside the sandbox job when persistence is required: merely
running it in a sandbox does not itself escape that sandbox's job lifetime.

Artificial subprocesses are available with ``--synthetic-child --seconds 8
--exit-code 0`` or ``7``.  They do not import the experiment or Torch.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback
import uuid


ROOT = Path(__file__).resolve().parents[2]
PYTHON = Path('D:/Tools/Anaconda/envs/Pytorch312/python.exe')
ENV_NAMES = {
    'CUBLAS_WORKSPACE_CONFIG', 'OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS',
    'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'PYTHONUNBUFFERED',
    'PYTHONDONTWRITEBYTECODE', 'PYTHONUTF8', 'PYTHONIOENCODING',
    'CUDA_VISIBLE_DEVICES',
}
OUTPUTS = ('launch.json', 'heartbeat.json', 'exit.json', 'stdout.log', 'stderr.log')


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encoded(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2,
                       allow_nan=False) + '\n').encode('utf-8')


def within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def atomic(path: Path, value: object) -> None:
    """Replace only this launcher's own observation, with bounded AV retries."""
    data = encoded(value)
    temporary = path.with_name('.' + path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        with temporary.open('xb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        for attempt in range(10):
            try:
                os.replace(temporary, path)
                return
            except PermissionError:
                if attempt == 9:
                    raise
                time.sleep(.05)
    finally:
        if temporary.exists():
            temporary.unlink()


def specification(path: Path) -> tuple[dict, bytes]:
    data = path.read_bytes()
    spec = json.loads(data.decode('utf-8-sig'))
    require(isinstance(spec, dict) and set(spec) <= {'argv', 'workdir', 'env'},
            'command schema: argv, workdir and optional env only')
    argv = spec.get('argv')
    require(isinstance(argv, list) and len(argv) >= 2 and
            all(isinstance(x, str) and x and '\x00' not in x for x in argv),
            'argv must be a nonempty string list; no shell command string')
    executable = Path(argv[0])
    require(executable.is_absolute() and executable.resolve() == PYTHON.resolve()
            and executable.is_file(), 'only the fixed Pytorch312 python.exe is allowed')
    index = 1
    while index < len(argv) and argv[index] in {'-u', '-B'}:
        index += 1
    require(index < len(argv) and not argv[index].startswith('-'),
            'a workspace script is mandatory; -c/-m and arbitrary python switches are forbidden')
    script = Path(argv[index])
    require(script.is_absolute() and within(script.resolve(), ROOT) and
            script.suffix.lower() == '.py' and script.is_file(),
            'only an existing absolute .py script under this workspace is allowed')
    workdir = Path(spec.get('workdir', ''))
    require(workdir.is_absolute() and within(workdir.resolve(), ROOT) and workdir.is_dir(),
            'workdir must be an existing absolute directory under this workspace')
    env = spec.get('env', {})
    require(isinstance(env, dict), 'env must contain explicit overrides only')
    for key, value in env.items():
        require(isinstance(key, str) and re.fullmatch(r'[A-Z][A-Z0-9_]*', key) is not None,
                'invalid explicit environment key')
        require(key in ENV_NAMES or key.startswith('MUR1_'),
                'environment overrides restricted to MUR1 and numerical runtime settings')
        require(isinstance(value, str) and '\x00' not in value, 'invalid environment value')
    return dict(argv=list(argv), workdir=str(workdir.resolve()), env=env), data


def observe(outdir: Path, child: subprocess.Popen | None, started: float,
            state: str, sequence: int) -> None:
    atomic(outdir / 'heartbeat.json', dict(
        schema='MUR1-supervisor-heartbeat-v1', utc=utc(), supervisor_pid=os.getpid(),
        child_pid=None if child is None else child.pid, state=state,
        child_returncode=None if child is None else child.poll(),
        elapsed_seconds=max(0., time.monotonic() - started), sequence=sequence,
        scientific_state_modified=False,
    ))


def supervise(command_path: Path, outdir: Path, interval: float) -> int:
    """Return the child exit code; launcher failures are 70, without science edits."""
    require(math.isfinite(interval) and .2 <= interval <= 60.,
            'heartbeat interval must be between .2 and 60 seconds')
    command_path = command_path.resolve(strict=True)
    require(within(command_path, ROOT), 'command JSON must be inside this workspace')
    spec, raw = specification(command_path)
    require(outdir.is_absolute() and within(outdir.resolve(), ROOT),
            'independent launcher output directory must be absolute and inside workspace')
    outdir = outdir.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    require(not any((outdir / name).exists() for name in OUTPUTS),
            'launcher directory already contains observations; choose a new namespace')
    # The exclusive lock also prevents two supervisors from racing in one namespace.
    lock = outdir / 'launcher.lock'
    with lock.open('xb') as stream:
        stream.write(encoded(dict(supervisor_pid=os.getpid(), utc=utc())))
        stream.flush()
        os.fsync(stream.fileno())
    started = time.monotonic()
    child = None
    error = None
    child_code = None
    output_stream = error_stream = None
    sequence = 0
    launched_utc = utc()
    try:
        launch = dict(
            schema='MUR1-supervisor-launch-v1', utc=launched_utc,
            supervisor_pid=os.getpid(), supervisor_executable=sys.executable,
            supervisor_source=str(Path(__file__).resolve()),
            supervisor_source_sha256=digest(Path(__file__).read_bytes()),
            command_json=str(command_path), command_json_sha256=digest(raw),
            argv=spec['argv'], workdir=spec['workdir'],
            # Override contents stay in the separately authenticated command file.
            # Neither inherited environment nor explicit values are logged here.
            env_override_keys=sorted(spec['env']),
            env_overrides_sha256=digest(encoded(spec['env'])),
            heartbeat_seconds=interval, shell=False, torch_imported=False,
            budget_managed_by='experiment controller; supervisor never changes it',
            scientific_state_modified=False,
        )
        atomic(outdir / 'launch.json', launch)
        observe(outdir, None, started, 'starting', sequence)
        output_stream = (outdir / 'stdout.log').open('xb', buffering=0)
        error_stream = (outdir / 'stderr.log').open('xb', buffering=0)
        flags = 0
        if os.name == 'nt':
            flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
        child = subprocess.Popen(
            spec['argv'], cwd=spec['workdir'], env=dict(os.environ, **spec['env']),
            stdin=subprocess.DEVNULL, stdout=output_stream, stderr=error_stream,
            shell=False, close_fds=True, creationflags=flags,
        )
        launch.update(child_pid=child.pid, child_started_utc=utc())
        atomic(outdir / 'launch.json', launch)
        while True:
            sequence += 1
            observe(outdir, child, started, 'running', sequence)
            try:
                child_code = child.wait(timeout=interval)
                break
            except subprocess.TimeoutExpired:
                pass
    except BaseException as exc:
        error = dict(type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc())
        # Observation/launcher failures must not fabricate a scientific stop or
        # forcibly kill an experiment that may still be running.
        if child is not None:
            child_code = child.poll()
    finally:
        for stream in (output_stream, error_stream):
            if stream is not None:
                stream.close()
        running = child is not None and child.poll() is None
        sequence += 1
        final_state = 'launcher_error_child_running' if running else (
            'launcher_error' if error is not None else 'child_exited')
        record = dict(
            schema='MUR1-supervisor-exit-v1', utc=utc(), launched_utc=launched_utc,
            supervisor_pid=os.getpid(), child_pid=None if child is None else child.pid,
            child_exit_code=child_code, child_still_running=running,
            elapsed_seconds=max(0., time.monotonic() - started), state=final_state,
            error=error, scientific_state_modified=False,
            stdout='stdout.log', stderr='stderr.log',
        )
        # Finish records are independent of any accepted scientific receipt.
        atomic(outdir / 'exit.json', record)
        observe(outdir, child, started, final_state, sequence)
    return 70 if error is not None or child_code is None else int(child_code)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--command-json', type=Path)
    parser.add_argument('--out-dir', type=Path)
    parser.add_argument('--heartbeat-seconds', type=float, default=5.)
    parser.add_argument('--synthetic-child', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--seconds', type=float, default=0., help=argparse.SUPPRESS)
    parser.add_argument('--exit-code', type=int, choices=(0, 7), default=0, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.synthetic_child:
        require(args.command_json is None and args.out_dir is None and
                math.isfinite(args.seconds) and 0. <= args.seconds <= 300.,
                'synthetic child only supports finite sleep of at most 300 seconds')
        print(json.dumps(dict(synthetic=True, pid=os.getpid(), exit_code=args.exit_code)), flush=True)
        print('synthetic stderr capture', file=sys.stderr, flush=True)
        time.sleep(args.seconds)
        return args.exit_code
    parser.error('--command-json and --out-dir are required') if (
        args.command_json is None or args.out_dir is None) else None
    return supervise(args.command_json, args.out_dir, args.heartbeat_seconds)


if __name__ == '__main__':
    raise SystemExit(main())
