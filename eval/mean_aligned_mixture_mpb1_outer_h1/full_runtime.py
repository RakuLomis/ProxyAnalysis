"""Approved MPB1-H1 cumulative budget; excludes waiting for confirmation."""
from __future__ import annotations
import time
import uuid
import common as c

FULL=c.OUT/'full'
HARD=7200.
GATE=5760.

class FullClock(c.Clock):
    def __init__(self):
        value=c.read(FULL/'budget/start.json')
        c.require(value['full_authorized'] and value['hard_seconds']==HARD and value['gate_seconds']==GATE,
            'approved MPB1-H1 full cumulative budget')
        self.start=float(value['started_unix']);self.base=float(value['inherited_activity_seconds'])
        self.limit=HARD;self.reserve=180.;self.closing=False;self.phases=[];self.session=uuid.uuid4().hex
    def activity(self):return self.base+max(0.,time.time()-self.start)
    def guard(self):
        boundary=self.limit if self.closing else self.limit-self.reserve
        if self.activity()>=boundary:raise TimeoutError('MPB1-H1 cumulative activity reserve/hard limit')
        if c.fs(FULL/'control/stop-request.json').exists() or c.fs(c.OUT/'control/stop-request.json').exists():
            raise InterruptedError('MPB1-H1 explicit safe stop')
    def checkpoint(self,stage):
        c.write(FULL/'budget/latest.json',dict(session=self.session,stage=stage,activity_seconds=self.activity(),
            inherited_activity_seconds=self.base,hard_seconds=HARD,gate_seconds=GATE,
            remaining_seconds=HARD-self.activity(),closing=self.closing))

def forecast(clock,remaining,slowest):
    value=dict(activity_seconds=clock.activity(),remaining_roles=int(remaining),slowest_role_seconds=float(slowest),
        conservative_remaining_training_seconds=int(remaining)*float(slowest)*1.25,
        global_lifecycle_statistics_report_reserve_seconds=900,
        conservative_cumulative_seconds=clock.activity()+int(remaining)*float(slowest)*1.25+900,
        hard_seconds=HARD,gate_seconds=GATE)
    c.write(FULL/'forecast.json',value)
    if value['conservative_cumulative_seconds']>GATE:raise TimeoutError('MPB1-H1 conservative forecast exceeds approved gate')
    return value
