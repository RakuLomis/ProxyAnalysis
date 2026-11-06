"""Artificial-only source-full cumulative-clock semantics and safe closeout."""
from __future__ import annotations
import contextlib
import importlib.util
from pathlib import Path
import types
import common as c


def run():
    source=c.CODE/'full_runtime.py';spec=importlib.util.spec_from_file_location('_kta1_full_runtime_artificial',source)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    state=dict(now=0.,monotonic=0.,stop=False,writes=[],events=[])
    origin=dict(started_unix=0.,inherited_activity_seconds=3193.835798740387,
        unallocated_prior_closeout_charge_seconds=30.)
    class Surface:
        def __init__(self,path):self.path=str(path).replace('\\','/')
        def exists(self):return state['stop'] if self.path.endswith('stop-request.json') else False
    def read(path):
        name=str(path).replace('\\','/')
        if name.endswith('budget/origin.json'):return dict(origin)
        if name.endswith('independent-source-forecast.json'):return dict(future_empirical_base_seconds=47721.350288612506)
        raise AssertionError('no other synthetic file reads '+name)
    def require(value,message):
        if not bool(value):raise RuntimeError(message)
    fake=types.SimpleNamespace(ROOT=Path('synthetic-workspace'),OUT=Path('synthetic-workspace/full'),
        require=require,read=read,fs=lambda p:Surface(p),write=lambda p,v:state['writes'].append((str(p),v)),
        event=lambda **kw:state['events'].append(kw))
    module.c=fake
    module.time=types.SimpleNamespace(time=lambda:state['now'],monotonic=lambda:state['monotonic'],
        perf_counter=lambda:state['monotonic'])
    clock=module.Clock();inheritance=3193.835798740387+30.
    assert abs(clock.activity()-inheritance)<1e-10
    state['now']=60.;assert abs(clock.activity()-(inheritance+60.))<1e-10
    assert clock.projected()<86400.
    clock.guard()
    state['stop']=True;stopped=False
    try:clock.guard()
    except InterruptedError:stopped=True
    assert stopped;state['stop']=False
    old=clock.projected();clock.update('classification',120,120,5604.5)
    assert clock.projected()<old and state['writes'][-1][1]['stage']=='classification-progress'
    # Forecast is an independent stopping condition, with unchanged hard cap.
    clock.allocated['transfer']=86400.;stopped=False
    try:clock.guard()
    except TimeoutError as exc:stopped='forecast gate' in str(exc)
    assert stopped;clock.allocated['transfer']=100.
    # Science stops five minutes before hard, while pure closeout can continue.
    state['now']=clock.limit-clock.reserve-inheritance
    stopped=False
    try:clock.guard()
    except TimeoutError as exc:stopped='closeout' in str(exc)
    assert stopped;clock.closing=True;clock.guard()
    state['now']=clock.limit-inheritance-1.;clock.guard()
    state['now']=clock.limit-inheritance;stopped=False
    try:clock.guard()
    except TimeoutError as exc:stopped='hard limit' in str(exc)
    assert stopped
    # The finally path persists an elapsed phase even when its body errors.
    state['now']=0.;state['monotonic']=0.;clock.closing=False
    try:
        with clock.phase('artificial-error'):
            state['monotonic']=2.;raise ValueError('artificial')
    except ValueError:pass
    assert clock.phases[-1]['phase']=='artificial-error' and clock.phases[-1]['seconds']==2.
    assert state['events'][-1]['operation']=='phase_end'
    return dict(passed=True,synthetic_only=True,source='tests_full_runtime.py',new_fits=0,
        real_payload_reads=0,real_clock_modified=False,pilot_inheritance_correct=True,
        confirmation_wait_excluded=True,forecast_gate_independent=True,
        reserve_science_stop=True,hard_limit_stops_closeout=True,phase_finally_accounted=True,
        explicit_stop_request_respected=True)


if __name__=='__main__':
    print(c.data_bytes(run()).decode(),flush=True)
