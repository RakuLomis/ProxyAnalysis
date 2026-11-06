"""MUR1 independently bounded full lifecycle, inheriting accepted pilot cost."""
from __future__ import annotations
import contextlib
import time
import uuid
import common as c

FULL=c.OUT/'full'
HARD=28800.
GATE=23040.

class Clock:
    def __init__(self):
        d=c.read(FULL/'budget/origin.json')
        c.require(d['hard_seconds']==HARD and d['gate_seconds']==GATE,'approved8h/6.4h policy')
        self.base=float(d['inherited_activity_seconds']);self.start=float(d['session_start_unix'])
        c.require(self.base>=1427.7695002555847,'monotone inherited pilot cost')
        self.limit=HARD;self.reserve=300.;self.closing=False;self.session=uuid.uuid4().hex;self.phases=[];self._tick=time.monotonic()
    def activity(self):return self.base+max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=(self.limit if self.closing else self.limit-self.reserve):raise TimeoutError('MUR1 cumulative full safety/hard activity budget')
        if c.fs(FULL/'control/stop-request.json').exists() or c.fs(c.OUT/'control/stop-request.json').exists():raise InterruptedError('MUR1 full explicit safe stop')
        if time.monotonic()-self._tick>10:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage):
        value=dict(session=self.session,stage=stage,inherited_activity_seconds=self.base,activity_seconds=self.activity(),hard_seconds=HARD,gate_seconds=GATE,remaining_seconds=max(0.,HARD-self.activity()),closing=self.closing,confirmation_idle_excluded=True)
        c.write(FULL/'budget/latest.json',value)
    @contextlib.contextmanager
    def phase(self,name,**fields):
        self.guard();t=time.perf_counter();c.event(operation='phase_start',phase=name,**fields);self.checkpoint(name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-t,**fields);self.phases.append(row);c.event(operation='phase_end',**row);self.checkpoint(name+'-end')

def forecast(clock,completed_source,completed_outer,scope_timing):
    old=c.read(c.OUT/'P0-P2-forecast.json')
    # Use observed pilot and current full scope walls; never time readback as training.
    pilot=c.read(c.OUT/'P0-P2-timing.json')['scopes']
    rates={}
    for level in ['source','outer']:
        vals=[r['total_seconds'] for r in pilot+scope_timing if r['level']==level]
        rates[level]=max(vals)
    remaining=(120-completed_source)*rates['source']+(60-completed_outer)*rates['outer']
    conservative=remaining*1.2+1200.
    value=dict(activity_seconds=clock.activity(),completed_source=completed_source,completed_outer=completed_outer,remaining_source=120-completed_source,remaining_outer=60-completed_outer,scope_wall_rates=rates,remaining_training_plus_prepare_seconds=remaining,nonfit_and_closeout_reserve_seconds=1200,conservative_cumulative_seconds=clock.activity()+conservative,hard_seconds=HARD,gate_seconds=GATE)
    c.write(FULL/'forecast.json',value)
    c.require(value['conservative_cumulative_seconds']<=GATE,'full conservative forecast exceeds approved6.4h gate')
    return value
