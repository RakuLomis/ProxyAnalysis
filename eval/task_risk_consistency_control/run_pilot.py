"""Finite TRC1 P0--P2 parent. No query/H capability or full-run scheduler."""
import os
import time
os.environ['TRC1_BOOT']=str(time.perf_counter())
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import sys
sys.dont_write_bytecode=True
import traceback
import math
from collections import defaultdict
import numpy as np
import torch
import common as c
import frozen
import student
import fold_materials
import engineering
import inventory
import cuda_probe
import report


def permission_tests():
    """Reject forbidden requests before any payload access; restore test state."""
    r=c.contract()['source_tasks'][0];events=len(c._EVENTS);fits=len(c._FIT_RECORDS)
    saved=(c._PHASE,c._ACTIVE,dict(c._SCOPE_STATES))
    rows=[]
    def rejected(name,fn):
        try:fn()
        except RuntimeError as exc:rows.append(dict(test=name,passed=True,error=str(exc)))
        else:raise RuntimeError('Negative permission test unexpectedly allowed: '+name)
    try:
        rejected('native-pcap',lambda:c._path(c.ROOT/'Datasets/example.pcap'))
        rejected('actual-H-pre',lambda:c._path(c.OLD/'packages'/r['id']/'H-pre.parquet'))
        rejected('target-U-training',lambda:c._path(c.OLD/'packages'/r['id']/'U-training.parquet'))
        rejected('source-query-unavailable',lambda:c._path(c.OLD/'packages'/r['id']/'source-query-post.parquet'))
        c._PHASE='P1';c._ACTIVE=dict(role_id=r['id'],fold=0,K='P',released=False)
        rejected('global-held-content-in-training',lambda:c.read_package(r,'source-post',
            columns=c.META+c.POS,filters=[('content_id','in',r['train_contents'])]))
        rejected('training-without-Arrow-filter',lambda:c.read_package(r,'C-post',columns=c.META+c.POS))
        rejected('foreign-fold-statistics',lambda:c.pool(r,'P',1))
        rejected('cross-relation-kernel',lambda:c.pool(r,'G',0))
        rejected('full-scope-statistics-in-fold',lambda:c.pool(r,'P',None))
        rejected('held-risk-before-model-seal',lambda:c.read_held(r,0))
        rejected('held-mean-target-before-seal',lambda:c.mean_targets(r,'P',0))
        c._ACTIVE['released']=True
        rejected('training-after-held-release',lambda:c.read_package(r,'C-post',columns=c.META+c.POS))
        c._SCOPE_STATES[(r['id'],0,'P')]=c._ACTIVE
        rejected('released-scope-cannot-reopen',lambda:c.set_fit_scope(r,0,'P'))
    finally:
        c._PHASE,c._ACTIVE,c._SCOPE_STATES=saved
    c.require(len(c._EVENTS)==events and len(c._FIT_RECORDS)==fits,'Negative tests accessed payload/fitted')
    value=dict(passed=True,tests=rows,negative_tests_payload_reads=0,negative_tests_fits=0,
        capability_tests_not_OS_sandbox_proof=True)
    c.write(c.OUT/'P0/permission-checks.json',value)
    return value


def repeat_check(receipts):
    groups=defaultdict(list)
    for row in receipts:groups[(row['role_id'],row['K'])].append(row)
    rows=[]
    for (rid,K),folds in sorted(groups.items()):
        c.require(len(folds)==4 and sorted(v['fold'] for v in folds)==list(range(4)),
                  'Four-fold repeat comparison incomplete')
        weights=np.asarray([v['held_contents'] for v in folds],float);weights/=weights.sum()
        Q=np.asarray([[s['Q_raw'] for s in f['scores']] for f in folds])
        M=np.asarray([[s['M_raw'] for s in f['scores']] for f in folds])
        Mr=np.asarray([[s['M_raw_repeat_teacher'] for s in f['scores']] for f in folds])
        qa=weights@Q;ma=weights@M;mra=weights@Mr
        q_repeat=float(weights@np.asarray([f['Q_raw_zero_repeat'] for f in folds]))
        # Replacing the independently fitted zero changes Q's zero numerator
        # and denominator; nonzero candidate students stay fixed.
        qr=qa.copy();qr[0]=q_repeat
        penalty=np.asarray([0.,.125**2/12,.125**2/12])
        score_q=qa/max(float(qa[0]),1e-12)+penalty
        score_qr=qr/max(q_repeat,1e-12)+penalty
        score_m=ma/max(float(ma[0]),1e-12)+penalty
        score_mr=mra/max(float(mra[0]),1e-12)+penalty
        errors=dict(Q=float(np.max(np.abs(score_q-score_qr))),
                    M=float(np.max(np.abs(score_m-score_mr))))
        rows.append(dict(role_id=rid,K=K,Q_raw=qa.tolist(),M_raw=ma.tolist(),
            Q_raw_repeat_zero=q_repeat,M_raw_repeat_teacher=mra.tolist(),
            Q_selection_score=score_q.tolist(),Q_repeat_selection_score=score_qr.tolist(),
            M_selection_score=score_m.tolist(),M_repeat_selection_score=score_mr.tolist(),
            max_score_changes=errors,passed=max(errors.values())<=1e-5,
            denominator_floor_triggered=bool(min(qa[0],ma[0],q_repeat,mra[0])<1e-12),
            selected_delta=None,not_a_query_or_business_gate=True))
    out=dict(passed=all(v['passed'] for v in rows),gate=1e-5,
        aggregate_four_folds_before_normalization=True,rows=rows,
        maximum=max((max(v['max_score_changes'].values()) for v in rows),default=None))
    c.write(c.OUT/'P1/repeat-score-verification.json',out)
    c.require(out['passed'],'Independent repeat normalized selection score exceeds1e-5')
    return out


def budget(receipts,p0_seconds,monitor):
    """Measured scalar NR2 schedule, not an imagined concurrent-fit speedup."""
    detail=[]
    for kind,scope_count in [('source',12),('outer',60)]:
        subset=[r for r in receipts if r['kind']==kind]
        c.require(len(subset)==32,'Fixed engineering coverage incomplete for '+kind)
        fits=np.asarray([x for r in subset for x in
            r['timings']['fit_seconds']+[r['timings']['zero_repeat_fit_seconds']]],float)
        # 25 candidates/fold. Feature timing was measured for three at once;
        # linear scaling is conservative and claims no untested 25-way gain.
        prep=np.asarray([r['timings']['prepare_seconds']+r['timings']['source_cloud_seconds']+
            (r['timings']['source_feature_seconds']+r['timings']['held_feature_seconds'])*25/3+
            r['timings']['held_read_seconds']+r['timings']['scoring_seconds']*25/3+
            sum(r['timings']['seal_seconds'])*25/4 for r in subset])
        fit_p95=float(np.quantile(fits,.95));fit_max=float(fits.max())
        # Each deployment is represented, but not every role/group/outer fold.
        # Use the slower of P95 and per-deployment mean, then 25% unseen-tail reserve.
        by_deployment=[]
        for dep in sorted({r['deployment'] for r in subset}):
            fs=[x for r in subset if r['deployment']==dep for x in
                r['timings']['fit_seconds']+[r['timings']['zero_repeat_fit_seconds']]]
            by_deployment.append(dict(deployment=dep,mean=float(np.mean(fs)),max=float(np.max(fs))))
        protected=max(fit_p95,max(v['mean'] for v in by_deployment))*1.25
        fold_models=scope_count*2*4*25
        final_models=scope_count*4+(24 if kind=='source' else 8)
        seconds=fold_models*protected+final_models*protected*1.25+scope_count*8*float(np.quantile(prep,.95))*1.25
        detail.append(dict(kind=kind,scopes=scope_count,observed_fits=len(fits),
            fit_mean_seconds=float(fits.mean()),fit_p50_seconds=float(np.median(fits)),
            fit_p95_seconds=fit_p95,fit_max_seconds=fit_max,by_deployment=by_deployment,
            protected_fit_seconds=protected,fold_students_max=fold_models,final_students_max=final_models,
            material_pipeline_p95_seconds=float(np.quantile(prep,.95)),conservative_seconds=seconds))
    # The pilot is already paid. Use the full maximum rather than subtracting
    # uncertain candidate-reuse savings, and explicitly include final I/O/report.
    operation=sum(v['conservative_seconds'] for v in detail)
    finalization=max(600.,operation*.10)
    # A future, explicitly authorized continuation must recheck its inherited
    # assets once. This extra P0-sized reserve is not another completed pilot.
    conservative=c.elapsed()+p0_seconds+operation+finalization
    suggested_hours=max(1,math.ceil(conservative/.8/3600))
    value=dict(completed_pilot_seconds=c.elapsed(),P0_seconds=p0_seconds,
        full_fold_students_max=14400,full_new_final_and_zero_max=320,
        full_new_LR_max=14720,engineering_fits=len(c._FIT_RECORDS),
        old_outer_zero_alias_candidates=112,source_clouds=126720,unshifted_feature_rows=1013760,
        per_kind=detail,finalization_reserve_seconds=finalization,
        continuation_revalidation_reserve_seconds=p0_seconds,
        conservative_total_seconds=conservative,conservative_total_hours=conservative/3600,
        recommended_full_activity_cap_hours=suggested_hours,
        recommended_estimate_gate_hours=.8*suggested_hours,
        full_budget_confirmed=False,full_run_started=False,
        extrapolation='scalar original NR2; P95 + slow deployment +25% unseen-role reserve; no concurrent-LR speedup assumed',
        uncertainty='Final full-C 2944 rows and unobserved folds/groups are extrapolated, not measured runtimes',
        disk_estimate_GiB_range=[.5,3.],
        disk_policy='stream candidate matrices; save small models/audits, not25 copies of all M8 source rows')
    c.write(c.OUT/'P2/full-budget-recommendation.json',value)
    return value


def main():
    receipts=[];counts={};estimate={};checks={};mon=None;state='not_started';error=None
    try:
        c.initialize()
        c.seal(c.OUT/'P0/code-seal.json',sorted(c.CODE.glob('*.py')),
               scope='TRC1 P0-P2 code before fitting')
        mon=cuda_probe.Monitor();mon.start()
        checks['permissions']=permission_tests()
        started=time.perf_counter();counts=inventory.run()
        p0_seconds=time.perf_counter()-started
        frozen.adapter();student._backend()
        c.write(c.OUT/'P0/frozen-functions.json',frozen.provenance())
        c.write(c.OUT/'P0/student-policy.json',student.provenance())
        c.seal(c.OUT/'P0/runtime-ready.json',[c.OUT/'P0/code-seal.json',
            c.OUT/'P0/permission-checks.json',c.OUT/'P0/frozen-functions.json',
            c.OUT/'P0/student-policy.json',c.OUT/'P0/inventory.json'],counts=counts)
        c.phase('P1')
        for r in inventory.pilot_scopes():
            for fold in range(4):
                for K in ['P','G']:
                    c.guard();receipts.append(engineering.run_fold(r,fold,K))
                    c.write(c.OUT/'P1/receipts.json',receipts)
        c.require(len(receipts)==64 and len(c._FIT_RECORDS)==256 and
                  all(v['state']=='accepted' for v in c._FIT_RECORDS),'Pilot solve coverage incomplete')
        checks['repeat_stability']=repeat_check(receipts)
        c.phase('P2')
        checks['cuda_probe']=cuda_probe.run(*engineering.probe_inputs())
        c.require(checks['cuda_probe']['passed'],'Static CUDA engineering checks did not pass')
        c.require(not any(name in sys.modules for name in
            ['c_mean_task_alignment.common','context_conditional_channel.common']),
            'An old experiment runtime was imported')
        monitor=mon.stop();mon=None
        estimate=budget(receipts,p0_seconds,monitor)
        checks['monitor']=monitor
        checks['old_assets_unchanged']=all(c.sha(c.ROOT/p)==h for p,h in list(c._FILES.items())
            if not (c.ROOT/p).is_relative_to(c.OUT))
        c.require(checks['old_assets_unchanged'],'An inherited consumed asset changed')
        checks['passed']=True;state='P0_P2_complete_pending_full_budget_confirmation'
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        state='stop_engineering_pilot_incomplete'
        if isinstance(exc,c.SafeStop):state='stop_pilot_cumulative_budget'
        print(error['traceback'],flush=True)
        checks['passed']=False
    finally:
        if not c.OUT.exists():return 2
        c._PHASE='closeout'
        if mon is not None:
            try:checks['monitor']=mon.stop()
            except BaseException as exc:checks['monitor_closeout_error']=str(exc)
        c.audit_snapshot()
        if error is not None:
            checks['stopping_error']=error
            c.write(c.OUT/'stops/initial-stop.json',dict(state=state,error=error,
                activity_seconds=c.elapsed(),settings_changed=False,training_restart=False,
                old_results_preserved=True,full_experiment_started=False))
        try:
            result=report.generate(receipts,counts,estimate,checks)
            files=[p for p in c.OUT.rglob('*') if p.is_file() and p.name not in
                {'progress.json','cost-ledger.json','completion.json','seal.json'}]
            c.seal(c.OUT/'seal.json',files,pilot_only=True,full_experiment_started=False)
            c.write(c.OUT/'completion.json',dict(state=state,passed=checks.get('passed',False),
                completed_folds=len(receipts),fits_started=len(c._FIT_RECORDS),
                fits_accepted=sum(v['state']=='accepted' for v in c._FIT_RECORDS),
                activity_seconds=c.elapsed(),pilot_cap_seconds=1800.,report=result,
                actual_H_pre_reads=0,target_U_training_numeric_reads=0,query_reads=0,
                full_experiment_started=False,full_budget_pending_confirmation=True))
            c.progress(state,report=result)
        except BaseException as exc:
            c.write(c.OUT/'closeout-error.json',dict(type=type(exc).__name__,message=str(exc),
                traceback=traceback.format_exc(),original_error=error,activity_seconds=c.elapsed()))
            print(traceback.format_exc(),flush=True)
    return 0 if checks.get('passed') else 2


if __name__=='__main__':sys.exit(main())
