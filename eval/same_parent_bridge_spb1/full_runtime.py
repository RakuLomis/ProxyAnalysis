"""SPB1 authorized cumulative full-source activity accounting."""
from __future__ import annotations
import time
import uuid
import common as c

FULL=c.OUT/'full'
HARD=7200.
GATE=5760.

class FullClock(c.Clock):
    def __init__(self):
        d=c.read(FULL/'budget/start.json')
        c.require(d['full_authorized'] and d['hard_seconds']==HARD and d['gate_seconds']==GATE,'approved full budget')
        self.start=d['started_unix'];self.base=d['inherited_activity_seconds']+d['unmetered_prelude_conservative_seconds']
        self.limit=HARD;self.reserve=120.;self.session=uuid.uuid4().hex;self.closing=False;self.phases=[]
    def activity(self):return self.base+max(0.,time.time()-self.start)
    def guard(self):
        cutoff=self.limit if self.closing else self.limit-self.reserve
        if self.activity()>=cutoff:raise TimeoutError('SPB1 cumulative full activity reserve/hard limit')
        if c.fs(FULL/'control/stop-request.json').exists() or c.fs(c.OUT/'control/stop-request.json').exists():
            raise InterruptedError('SPB1 explicit safe stop')
    def checkpoint(self,stage):
        c.write(FULL/'budget/latest.json',dict(session=self.session,stage=stage,activity_seconds=self.activity(),
            inherited_activity_seconds=self.base,hard_seconds=HARD,gate_seconds=GATE,
            remaining_seconds=HARD-self.activity(),closing=self.closing))

def forecast(clock,remaining,slowest):
    value=dict(activity_seconds=clock.activity(),remaining_tasks=int(remaining),slowest_task_seconds=float(slowest),
        conservative_remaining_training_seconds=remaining*slowest*1.25,
        unmeasured_lifecycle_statistics_reserve_seconds=900,
        conservative_cumulative_seconds=clock.activity()+remaining*slowest*1.25+900,
        hard_seconds=HARD,gate_seconds=GATE)
    c.write(FULL/'forecast.json',value)
    if value['conservative_cumulative_seconds']>GATE:
        raise TimeoutError('SPB1 full conservative forecast exceeds approved 5760-second gate')
    return value
