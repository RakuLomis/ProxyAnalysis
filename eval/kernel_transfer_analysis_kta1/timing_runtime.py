"""Finite, prespecified diagnostic engineering continuation; no full-run unlock."""
import datetime as dt,time
import common as c
import staged_source

BASE=staged_source.BASE
PREVIOUS=BASE/'full-r3'
CURRENT=BASE/'full-r4'
START=dt.datetime.fromisoformat('2026-11-03T11:54:53+08:00').timestamp()

def authorize():
    c.require(c.OUT==CURRENT,'new finite timing namespace')
    previous=c.verify_receipt(PREVIOUS/'evaluation-stage-complete.json')
    terminal=c.read(PREVIOUS/'terminal-summary.json')
    c.require(previous['execution_passed'] and terminal['source_evaluation_stage_complete']
        and not terminal['full_diagnostic_experiment_complete'],'completed source evaluation only')
    c.immutable(CURRENT/'budget/origin.json',dict(passed=True,started_unix=START,
        started_iso='2026-11-03T11:54:53+08:00',
        inherited_activity_seconds=11111.56502699852,prior_readonly_analysis_seconds=0.,
        parent_evaluation=c.descriptor(PREVIOUS/'evaluation-stage-complete.json'),
        active_scope='fixed-diagnostic-timing-only',waiting_time_charged=False,
        hard_seconds=108000.,forecast_gate_seconds=86400.,closeout_reserve_seconds=300.,
        numeric_local_cap_seconds=1800,full_transfer_resume_authorized=False))
    authority=c.read(PREVIOUS/'budget/source-full-authorization.json')
    authority.update(active_scope='fixed-diagnostic-timing-only',
        continuation_order='fixed original eight MIX/LOBO scopes for workload timing, then reassess full gate',
        origin=c.descriptor(CURRENT/'budget/origin.json'),
        numeric_local_cap_seconds=1800,classification_model_training_allowed=False,
        diagnostic_strict_probe_training_allowed=True,full_transfer_resume_authorized=False)
    c.immutable(CURRENT/'budget/source-full-authorization.json',authority)
    return authority

class Clock(staged_source.Clock):
    def __init__(self):
        super().__init__();self.session=self.session.replace('kta1-eval','kta1-timing')
        self.numeric_started=None
    def begin_numeric(self):self.numeric_started=time.monotonic()
    def guard(self):
        super().guard()
        if not self.closing and self.numeric_started is not None and time.monotonic()-self.numeric_started>1800:
            raise TimeoutError('finite eight-head timing1800-second numerical limit')
    def update(self,stage,completed,total,seconds):
        c.require(stage in ('transfer','timing') and total==8 and 0<=completed<=total,'fixed eight timing heads only')
        self.completed=int(completed)*45;self.total=360;self.seconds=float(seconds)
        self.checkpoint('fixed-head-timing-progress');self.guard()
    def checkpoint(self,stage):
        with self._lock:
            c.write(c.OUT/'budget/latest.json',dict(passed=True,stage=stage,session=self.session,
                activity_seconds=self.activity(),hard_seconds=self.limit,forecast_gate_seconds=self.forecast_gate,
                projected_active_stage_cumulative_seconds=self.projected(),closeout_reserve_seconds=self.reserve,
                active_scope='fixed-diagnostic-timing-only',completed_timing_heads=self.completed//45,total_timing_heads=8,
                full_transfer_resume_authorized=False,old_full_stop_preserved=True,
                full_diagnostic_forecast_gate_passed=False,numeric_local_cap_seconds=1800,
                actual_H_allowed=False,source_query_pre_allowed=False,closing=self.closing))
