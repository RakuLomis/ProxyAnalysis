"""New full-stage runtime context; the sealed pilot module on disk is unchanged."""
import contextlib
import datetime as dt
import hashlib
import importlib.util
from pathlib import Path
import sys
import time

START='2026-11-04T20:19:38+08:00'

def setup():
    root=Path(__file__).absolute().parents[2];code=Path(__file__).absolute().parent
    pilot=root/'outputs/generated-competition-alignment-gca1/run-01'
    import json
    execution=json.loads((pilot/'execution.json').read_text(encoding='utf-8-sig'))
    path=code/'common.py'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=execution['files']['common.py']:
        raise RuntimeError('GCA1 full: original pilot infrastructure source identity changed')
    spec=importlib.util.spec_from_file_location('_gca1_full_context',path)
    c=importlib.util.module_from_spec(spec);sys.modules[spec.name]=c;spec.loader.exec_module(c)
    c.PILOT=pilot;c.OUT=pilot/'full';c.DOC=root/'docs/generated-competition-alignment-gca1/full'
    c.START=START

    def authorized():
        value=c.read(c.OUT/'contract.json')
        c.require(value.get('experiment')=='GCA1' and value.get('stage')=='source-full'
            and value.get('full_round_authorized') is True and value.get('source_tasks')==120,
            'explicit GCA1 full source diagnostic authority')
        c.require(value['new_fits']==value['new_generation']==value['query_forward_passes']==0,
            'full frozen diagnostics only')
        for k in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed',
                  'target_U_training_numeric_allowed','source_query_features_allowed'):
            c.require(value[k] is False,'closed full capability '+k)
        return value
    c.science_authorized=authorized

    class FullClock:
        def __init__(self):
            self.origin=c.read(c.OUT/'budget/origin.json')
            self.start=self.origin['started_unix'];self.inherited=self.origin['inherited_activity_seconds']
            self.precharge=self.origin['precharge_seconds'];self.limit=7200.;self.gate=5760.;self.reserve=300.
            self.closing=False;self.phases=[];self._tick=time.monotonic()
        def activity(self):return self.inherited+self.precharge+max(0.,time.time()-self.start)
        def guard(self):
            if self.activity()>=(self.limit if self.closing else self.limit-self.reserve):
                raise TimeoutError('GCA1 full cumulative hard limit/reserved closeout')
            if c.fs(c.OUT/'control/stop-request.json').exists():raise InterruptedError('GCA1 full safe stop')
            if time.monotonic()-self._tick>10:self._tick=time.monotonic();self.checkpoint('active')
        def checkpoint(self,stage):
            c.write(c.OUT/'budget/latest.json',dict(stage=stage,activity_seconds=self.activity(),
                inherited_activity_seconds=self.inherited,hard_seconds=self.limit,forecast_gate_seconds=self.gate,
                reserve_seconds=self.reserve,closing=self.closing,full_round_authorized=True,confirmation_wait_charged=False))
        @contextlib.contextmanager
        def phase(self,name):
            self.guard();left=time.perf_counter();c.event(operation='phase_start',phase=name);self.checkpoint(name)
            try:yield
            finally:
                row=dict(phase=name,seconds=time.perf_counter()-left);self.phases.append(row)
                c.event(operation='phase_end',**row);self.checkpoint(name+'-end')
    c.Clock=FullClock
    sys.modules['common']=c
    return c

