"""Metadata-only final source closeout and frozen aggregate baseline replay."""
from __future__ import annotations
import datetime as dt
from pathlib import Path
import time
import common as c
from full_runtime import FULL,Clock

def execute():
    clock=Clock();c.initialize(clock);clock.closing=True
    try:
        with clock.phase('full-source-final-document-and-baseline-review'):
            cfg=c.read(FULL/'inventory.json');registered=cfg['fixed']
            markers=['complete.json','meta/models-complete.json','meta/predictions-complete.json','meta/scoring/complete.json','analysis/complete.json','independent-complete.json']
            total=0
            for name in markers:
                value=c.read(FULL/name);c.require(value.get('passed') is True,'accepted own source seal')
                for key,h in value['files'].items():
                    p=(c.ROOT/key).absolute()
                    allowed=p.is_relative_to(c.OUT) or p.is_relative_to(c.DOC) or registered.get(key)==h or key=='plan/GDA1-full-source-recovery-contract-20261031.md'
                    c.require(allowed,'source-only receipt member scope');c.checked(p,h,'final source own seal readback');total+=1
            final=c.read(FULL/'complete.json');c.require(final['status']=='complete' and final['source_only'] and final['H_reads']==0,'completed source only')
            # This is only a postseal aggregate replay. No historical scored
            # table, prediction package, model or actual-H branch is opened.
            d=c.read(c.MANIFEST)['authority_roots']['diagnostic_background']
            oldroot=c.auth_json(c.ROOT/d['path'],d['sha256'],'frozen MUD1 source-diagnostic authority')
            oldpath='outputs/material-utility-source-diagnostic-mud1/run-01/summary.json'
            c.require(oldpath in oldroot['files'],'old source aggregate directly bound')
            old=c.auth_json(c.ROOT/oldpath,oldroot['files'][oldpath],'postseal source baseline aggregate only')
            c.require(old['source_only'] and old['H_reads']==0,'old aggregate is source only')
            op=next(r for r in old['selected_metrics'] if r['family']=='P')
            desc=c.read(FULL/'analysis/table-index.json')['selected_summary']
            rows=c.auth_json(c.ROOT/desc['path'],desc['sha256'],'own selected aggregate source table')['records']
            current={r['method']:r for r in rows};checks=[]
            for method,suffix in (('uniform','before'),('CE','after')):
                for metric in ('CE','Brier','F1_U','F1_C'):
                    a=float(current[method][metric]);b=float(op[metric+'_'+suffix]);error=abs(a-b)
                    c.require(error<=1e-12,'old uniform/CE aggregate source replay '+method+' '+metric)
                    checks.append(dict(method=method,metric=metric,new=a,frozen_MUD1=b,absolute_error=error))
            baseline=dict(passed=True,aggregate_checks=checks,max_absolute_error=max(x['absolute_error'] for x in checks),old_scored_or_prediction_reads=0,old_model_loads=0,H_reads=0,new_training=0,new_inference=0,postseal_only=True)
            c.immutable(FULL/'postrun-analysis'/'baseline-aggregate-replay.json',baseline)
            report=c.DOC/'results-interpretation-20261031.md';c.require(c.fs(report).exists(),'supplementary interpretation exists')
            review=dict(passed=True,status='complete',source_only=True,original_completion_sha256=c.sha(FULL/'complete.json'),verified_receipts=markers,verified_direct_members=total,aggregate_baseline_replay=baseline,max_independent_replay_error=max(c.read(FULL/'independent-audit.json')['max_errors'].values()),new_session_fits=768,pilot_new_fits_reused=192,total_scientific_new_fits=960,actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,actual_H_experiment_started=False,original_results_and_manual_metadata_log_gap_preserved=True,formal_complete_activity_seconds=c.read(FULL/'timing.json')['activity_seconds'],activity_seconds_including_final_review=clock.activity(),hard_seconds=7200,forecast_gate_seconds=5760,supplementary_report=c.rel(report),this_review_source_sha256=c.sha(Path(__file__)))
            c.immutable(FULL/'verified-closeout.json',review)
            budget=dict(passed=True,status='source_experiment_complete',activity_seconds=clock.activity(),inherited_pilot_seconds=clock.base,activity_end_unix=time.time(),activity_end_local=dt.datetime.now().astimezone().isoformat(),hard_seconds=7200,forecast_gate_seconds=5760,wait_after_closeout_is_not_activity=True,actual_H_authorized=False)
            c.immutable(FULL/'budget'/'final-closeout.json',budget)
        clock.checkpoint('source-verified-complete');c.event(operation='full_source_final_verified_closeout',new_fits=0,H_reads=0)
        files=[FULL/'complete.json',FULL/'verified-closeout.json',FULL/'postrun-analysis'/'baseline-aggregate-replay.json',FULL/'budget'/'final-closeout.json',report,Path(__file__),c.OUT/'logs'/(clock.session+'.jsonl')]
        c.seal(FULL/'verified-complete.json',files,status='complete',source_only=True,H_reads=0)
        print(c.data_bytes(dict(review=review,budget=budget)).decode(),flush=True);return 0
    except BaseException as exc:
        import traceback
        error=dict(error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),original_results_preserved=True,activity_seconds=clock.activity())
        c.write(FULL/'stops'/('final-review-'+clock.session+'.json'),error);print(c.data_bytes(error).decode(),flush=True);return 1

if __name__=='__main__':raise SystemExit(execute())
