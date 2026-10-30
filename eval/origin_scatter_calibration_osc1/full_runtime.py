"""OSC1 full namespace, inherited cumulative budget, immutable pilot outputs."""
from __future__ import annotations
import threading
import common

FULL=common.OUT/'full'
HARD=9000.
GATE=7200.
RESERVE=120.


class FullClock(common.Clock):
    def __init__(self,origin):
        super().__init__(origin,FULL)
        inherited=common.read(common.OUT/'budget/ledger.json')['activity_seconds']
        self.base=max(self.base,float(inherited))
        self.mode='full-source';self.limit=HARD

    def checkpoint(self,status,**extra):
        common.write(self.ledger,dict(session_id=self.session_id,status=status,phase=self.active_phase,
            activity_seconds=self.activity(),prior_activity_seconds=self.base,
            active_session_seconds=max(0.,self.now()-self.origin),hard_limit_seconds=HARD,
            full_hard_limit_seconds=HARD,estimate_gate_seconds=GATE,safety_reserve_seconds=RESERVE,
            inherited_pilot_activity_seconds=common.read(common.OUT/'budget/ledger.json')['activity_seconds'],
            full_authorized=True,actual_H_allowed=False,source_query_pre_allowed=False,
            target_U_training_numeric_allowed=False,**extra))

    def guard(self):
        request=FULL/'control/stop-request.json'
        if common.fs(request).exists():
            value=common.read(request)
            raise RuntimeError('OSC1 controlled safe stop: '+str(value.get('reason','operator request')))
        if self.activity()>=HARD-RESERVE:
            raise common.BudgetStop('OSC1 cumulative full-source 2.5-hour safety reserve reached')


class FullLog(common.AccessLog):
    def __init__(self,clock):
        super().__init__(FULL)
        self.clock=clock;self._generation_cache={}

    def __call__(self,row):
        value=dict(row)
        value.setdefault('activity_seconds',self.clock.activity())
        value.setdefault('phase',self.clock.active_phase)
        super().__call__(value)

    def flush(self):
        groups=[]
        for p in common.fs(common.OUT/'c-loco').glob('*/generated/*/*.tensor-receipt.json'):
            key=str(p);stat=p.stat();signature=(stat.st_size,stat.st_mtime_ns)
            if key in self._generation_cache:
                old,row=self._generation_cache[key]
                common.require(old==signature,'OSC1 accepted generation receipt mutated')
            else:
                obj=common.read(p)
                common.require(obj.get('kind')=='OSC1-owned-tensor-v1','OSC1 generation receipt kind')
                row=dict(path=common.rel(p),sha256=common.sha(p),views=32,parents=4)
                self._generation_cache[key]=(signature,row)
            groups.append(row)
        common.write(FULL/'access-log.json',dict(records=self.rows,events=len(self.rows),
            new_fits_this_full_execution=sum(r.get('operation')=='new_scientific_fit' for r in self.rows),
            source_query_post_events=sum(r.get('operation')=='source_query_post' for r in self.rows),
            source_query_label_events=sum(r.get('operation')=='source_query_label' for r in self.rows),
            actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,
            accepted_generation_groups=len(groups),accepted_C_generated_views=sum(g['views'] for g in groups),
            generation_count_includes_inherited_compatible_scopes=True,generated_receipts=groups))
