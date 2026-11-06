"""GDA1 full-source activity ledger: inherited pilot plus new active window."""
from __future__ import annotations
import contextlib
import time
import uuid
import common as c

FULL=c.OUT/'full'

class Clock:
    def __init__(self):
        origin=c.read(FULL/'budget'/'origin.json')
        self.start=float(origin['started_unix']);self.base=float(origin['inherited_activity_seconds'])
        self.limit=float(origin['hard_seconds']);self.gate=float(origin['forecast_gate_seconds']);self.reserve=300.
        self.closing=False;self.session=uuid.uuid4().hex;self.phases=[];self._tick=time.monotonic()
        c.require(self.limit==7200 and self.gate==5760,'approved cumulative source-only budget')
        c.checked(c.ROOT/origin['inherited_budget_path'],origin['inherited_budget_sha256'],'exact prior activity handoff')
        c.require(c.read(c.ROOT/origin['inherited_budget_path'])['activity_seconds']==self.base,'unchanged inherited activity')
    def activity(self):return self.base+max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=(self.limit if self.closing else self.limit-self.reserve):raise TimeoutError('GDA1 full-source cumulative reserve/hard limit')
        if c.fs(FULL/'control'/'stop-request.json').exists() or c.fs(c.OUT/'control'/'stop-request.json').exists():raise InterruptedError('GDA1 explicit safe stop')
        if time.monotonic()-self._tick>10:self._tick=time.monotonic();self.checkpoint('active')
    def checkpoint(self,stage):c.write(FULL/'budget'/'latest.json',dict(session=self.session,stage=stage,activity_seconds=self.activity(),inherited_activity_seconds=self.base,hard_seconds=self.limit,forecast_gate_seconds=self.gate,remaining_seconds=max(0.,self.limit-self.activity()),closing=self.closing))
    @contextlib.contextmanager
    def phase(self,name,**fields):
        self.guard();start=time.perf_counter();c.event(operation='full_phase_start',phase=name,**fields);self.checkpoint(name)
        try:yield
        finally:
            row=dict(phase=name,seconds=time.perf_counter()-start,**fields);self.phases.append(row);c.event(operation='full_phase_end',**row);self.checkpoint(name+'-end')

def forecast(clock,complete,timings):
    pilot=c.read(c.OUT/'timing.json')['scopes'];remaining=max(0,96-complete);seen=pilot+timings
    maximum=max(r['total_seconds'] for r in seen);conservative=1.2*(remaining*maximum+1200.)
    value=dict(activity_seconds=clock.activity(),new_source_scopes_complete=complete,remaining_source_scopes=remaining,observed_max_scope_seconds=maximum,conservative_remaining_seconds=conservative,conservative_cumulative_seconds=clock.activity()+conservative,gate_seconds=clock.gate,hard_seconds=clock.limit,source_only=True,tail_allowance_seconds=1200,passed=clock.activity()+conservative<clock.gate)
    c.write(FULL/'budget'/'forecast-latest.json',value);c.progress('full_source_budget_forecast',**value)
    c.require(value['passed'],'full-source conservative cumulative forecast exceeds approved5760s gate')
    return value
