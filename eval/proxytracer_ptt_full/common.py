"""Append-only provenance, Windows I/O, and the approved one-hour engineering clock."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
LEGACY_OUT = ROOT / 'outputs/proxytracer-ptt-full/run-01'
OUT = LEGACY_OUT / 'input-v2'
PRIOR_OUT = OUT
OUT = PRIOR_OUT / 'parse-r1'
DOC = ROOT / 'docs/proxytracer-ptt-full'
UPSTREAM = ROOT / 'models/traffic_encoder'
REVISION = 'b4f90230f38dddf05992f419eccf68dccdb40ddc'
# Conservative wall-clock anchor includes development before the first timestamp.
START = '2026-11-12T17:21:00+08:00'
CAP, RESERVE = 3600, 300
RESOURCE_POLICY_SHA = 'e39a5eceda0fe0e1c411a9cfaa530e3279a714f7a2402f8da656a35ed4e8028f'
ARMS = ('Full-SUP','Full-PostSSL','Full-BothSSL','Full-P','Full-G','FieldMLP-SUP')
PAIRED = frozenset(('Full-BothSSL','Full-P','Full-G'))


def require(ok, why):
    if not bool(ok):
        raise RuntimeError('ProxyTracer PTT-Full: '+why)


def fs(path):
    path = Path(path).absolute()
    if os.name == 'nt' and not str(path).startswith('\\\\?\\'):
        return Path('\\\\?\\'+str(path))
    return path


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',',':')).encode()).hexdigest()


def file_hash(path, guard=lambda: None):
    h = sha256()
    with fs(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(4*1024*1024), b''):
            guard(); h.update(chunk)
    return h.hexdigest()


def desc(path):
    path = Path(path).absolute()
    return dict(path=path.relative_to(ROOT).as_posix(), sha256=file_hash(path))


def read(path, expected=None):
    raw = fs(path).read_bytes()
    require(expected is None or sha256(raw).hexdigest() == expected, 'changed authenticated source '+str(path))
    return json.loads(raw.decode('utf-8-sig'))


def put(path, value, *, replace=False):
    path = Path(path).absolute()
    require(path.is_relative_to(OUT) or path.is_relative_to(DOC), 'own output namespace only')
    fs(path.parent).mkdir(parents=True, exist_ok=True)
    data = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    if not replace:
        with fs(path).open('xb') as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
    else:
        temporary = path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
        with fs(temporary).open('xb') as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
        for i in range(8):
            try:
                os.replace(fs(temporary), fs(path)); break
            except PermissionError:
                if i == 7: raise
                time.sleep(.025*(i+1))
    require(fs(path).read_bytes() == data, 'independent written-byte readback')
    return desc(path)


class Clock:
    def __init__(self):
        self.closing = False
        event_path = OUT/'control/access-events.json'
        legacy_events = PRIOR_OUT/'control/access-events.json'
        self.events = read(event_path) if fs(event_path).exists() else read(legacy_events) if fs(legacy_events).exists() else []
        require(isinstance(self.events,list) and all(r['sequence']==i+1 for i,r in enumerate(self.events)),
                'existing append-only event sequence')
        self.anchor = time.monotonic()
        policy = read(OUT/'control/budget-r1.json',RESOURCE_POLICY_SHA)
        self.hard, self.reserve = policy['hard_seconds'], policy['reserve_seconds']
        require(self.hard == 6300 and self.reserve == RESERVE, 'approved cumulative engineering resource policy')
        inherited = read(ROOT/policy['inheritance']['path'],policy['inheritance']['sha256'])
        require(policy['inherited_activity_seconds'] >= inherited['activity_seconds'], 'never undercount inherited work')
        self.initial = policy['inherited_activity_seconds'] + (datetime.now(timezone.utc)-
                       datetime.fromisoformat(policy['resume_anchor'])).total_seconds()
        require(self.initial >= 0, 'pilot start precedes process')

    def activity(self):
        return self.initial+time.monotonic()-self.anchor

    def guard(self):
        if self.activity() >= self.hard-(0 if self.closing else self.reserve):
            raise TimeoutError('PTT-Full engineering activity cap / closeout reserve')
        if fs(OUT/'control/stop-request.json').exists() and not self.closing:
            raise InterruptedError('requested safe stop')

    def event(self, operation, **fields):
        self.events.append(dict(sequence=len(self.events)+1, operation=operation,
                               activity_seconds=self.activity(), **fields))

    def progress(self, stage, **fields):
        return put(OUT/'control/progress.json', dict(stage=stage, activity_seconds=self.activity(),
                   hard_seconds=self.hard, closeout_reserve=self.reserve, **fields), replace=True)

    def seal_events(self):
        return put(OUT/'control/access-events.json', self.events, replace=True)


def numeric_runtime():
    import pandas
    import pyarrow
    import torch
    require(torch.cuda.is_available(), 'CUDA required; CPU fallback disabled')
    torch.set_num_threads(1)
    return torch, dict(pandas=pandas.__version__, pyarrow=pyarrow.__version__, torch=torch.__version__,
                       cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(0))
