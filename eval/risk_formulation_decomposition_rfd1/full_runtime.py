"""Approved RFD1 cumulative active-time policy, separate from sealed pilot."""
from __future__ import annotations
import os,threading,time,uuid
import common as c

FULL=c.OUT/'full'
RECOVERY=c.ROOT/'plan/RFD1-full-source-and-outer-recovery-contract-20261030.md'
HARD=28800.;GATE=23040.

class FullClock(c.Clock):
    def __init__(self):
        d=c.read(FULL/'budget/origin.json')
        c.require(d['hard_seconds']==HARD and d['expected_gate_seconds']==GATE,'approved cumulative full budget')
        self.original_base=d['inherited_activity_seconds'];self.activity_anchor=None;self.ledger=FULL/'budget'
        if os.environ.get('RFD1_ACTIVITY_ORIGIN'):
            path=c.ROOT/os.environ['RFD1_ACTIVITY_ORIGIN']
            c.require(c.sha(path)==os.environ.get('RFD1_ACTIVITY_ORIGIN_SHA256'),'certified recovery activity anchor')
            anchor=c.read(path)
            c.require(anchor['passed'] and anchor['hard_seconds']==HARD and anchor['expected_gate_seconds']==GATE
                and anchor['original_origin_sha256']==c.sha(FULL/'budget/origin.json')
                and anchor['inherited_activity_seconds']>=self.original_base,'monotone same-limit recovery budget')
            d=anchor;self.activity_anchor=c.rel(path);self.ledger=path.parent/'budget'
        self.start=d['session_start_unix'];self.base=d['inherited_activity_seconds']
        self.limit=HARD;self.reserve=300.;self.session=uuid.uuid4().hex;self.closing=False;self.phases=[]
        self._tick=time.monotonic();self._lock=threading.RLock()
    def activity(self):return self.base+max(0.,time.time()-self.start)
    def guard(self):
        if self.activity()>=(self.limit if self.closing else self.limit-self.reserve):
            raise TimeoutError('RFD1 full cumulative activity reserve/hard limit')
        if c.fs(FULL/'control/stop-request.json').exists() or c.fs(c.OUT/'control/stop-request.json').exists():
            raise InterruptedError('RFD1 explicit safe stop')
        with self._lock:
            if time.monotonic()-self._tick>=10:
                self._tick=time.monotonic();self.checkpoint('running')
    def checkpoint(self,stage):
        value=dict(session=self.session,stage=stage,activity_seconds=self.activity(),
            inherited_activity_seconds=self.base,hard_seconds=HARD,gate_seconds=GATE,
            remaining_seconds=HARD-self.activity(),closing=self.closing,confirmation_idle_excluded=True,
            original_scientific_contract_base=self.original_base,activity_anchor=self.activity_anchor)
        c.write(self.ledger/'latest.json',value)
        if self.activity_anchor and os.environ.get('RFD1_PUBLISH_FULL_ACTIVITY')=='1':
            c.write(FULL/'budget/latest.json',value)

def forecast(clock,remaining,timing):
    total=0.;levels={}
    for level in ['source','outer']:
        n=sum(s['level']==level for s in remaining)
        slow=max(row['total_seconds'] for row in timing if row['level']==level)
        cost=n*slow*1.25;total+=cost
        levels[level]=dict(remaining_scopes=n,slowest_scope_seconds=slow,conservative_seconds=cost)
    value=dict(activity_seconds=clock.activity(),levels=levels,remaining_training_seconds=total,
        remaining_lifecycle_reserve_seconds=1200.,conservative_cumulative_seconds=clock.activity()+total+1200.,
        hard_seconds=HARD,gate_seconds=GATE)
    c.write(FULL/'forecast.json',value)
    if value['conservative_cumulative_seconds']>GATE:raise TimeoutError('RFD1 conservative full forecast exceeds approved gate')
    return value
