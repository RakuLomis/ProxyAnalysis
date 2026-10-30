"""Supervised TRC1 full-rr1-01. Fixed scientific sequence; no automatic restart."""
import os
import time
os.environ.setdefault('TRC1_BOOT', str(time.perf_counter()))
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
import sys
sys.dont_write_bytecode = True
import json
import math
import traceback
from pathlib import Path
ENTRY = Path(__file__).resolve().parents[2] / 'outputs/task-risk-consistency-control-20261022/full-rr1-01/supervision/entry-import-boundaries.jsonl'
def boundary(stage, module):
    if os.environ.get('TRC1_SUPERVISED') != '1':
        raise RuntimeError('Full runtime requires independent supervisor')
    value = dict(stage=stage, module=module, pid=os.getpid(), activity_seconds=
        float(os.environ['TRC1_PRIOR_SECONDS']) + time.perf_counter()-float(os.environ['TRC1_BOOT']))
    with ENTRY.open('ab') as stream:
        stream.write((json.dumps(value, sort_keys=True)+'\n').encode()); stream.flush(); os.fsync(stream.fileno())
boundary('import_started', 'numpy')
import numpy as np
boundary('import_completed', 'numpy')
boundary('import_started', 'pandas')
import pandas as pd
boundary('import_completed', 'pandas')
boundary('import_started', 'pyarrow.dataset')
import pyarrow.dataset
boundary('import_completed', 'pyarrow.dataset')
boundary('import_started', 'pyarrow.parquet')
import pyarrow.parquet
boundary('import_completed', 'pyarrow.parquet')
boundary('import_started', 'torch')
import torch
boundary('import_completed', 'torch')
import common as c
import fold_materials
import training
import selection
import evaluation
import student
import cuda_probe
import report


def permission_tests():
    r = c.contract()['source_tasks'][0]
    saved = c._PHASE, c._ACTIVE, dict(c._SCOPE_STATES)
    events, fits = len(c._EVENTS), len(c._FIT_RECORDS)
    rows = []
    def reject(name, fn):
        try: fn()
        except RuntimeError as exc: rows.append(dict(test=name, passed=True, error=str(exc)))
        else: raise RuntimeError('Forbidden capability accepted: '+name)
    try:
        reject('native-PCAP', lambda:c._path(c.ROOT/'Datasets/example.pcap'))
        reject('H-pre', lambda:c._path(c.OLD/'packages'/r['id']/'H-pre.parquet'))
        reject('U-training', lambda:c._path(c.OLD/'packages'/r['id']/'U-training.parquet'))
        reject('query-before-models-seal', lambda:c.read_query_post(r))
        reject('query-label-before-predictions-seal', lambda:c.read_query_labels(r))
        c._PHASE='P3'; c._ACTIVE=dict(role_id=r['id'], fold=0, K='P', released=False)
        reject('global-held-in-train', lambda:c.read_package(r,'source-post', c.META+c.POS,
            [('content_id','in',r['train_contents'])]))
        reject('train-without-filter', lambda:c.read_package(r,'C-post', c.META+c.POS))
        reject('foreign-fold-pool', lambda:c.pool(r,'P',1))
        reject('full-C-pool-in-fold', lambda:c.pool(r,'P',None))
        reject('foreign-K-pool', lambda:c.pool(r,'G',0))
        reject('held-before-model-seal', lambda:c.read_held(r,0))
        reject('Mean-before-model-seal', lambda:c.mean_targets(r,'P',0))
        c._ACTIVE['released']=True
        reject('training-after-release', lambda:c.read_package(r,'C-post', c.META+c.POS))
        c._SCOPE_STATES[(r['id'],0,'P')]=c._ACTIVE
        reject('reopen-released-scope', lambda:c.set_fit_scope(r,0,'P'))
    finally:
        c._PHASE, c._ACTIVE, c._SCOPE_STATES = saved
    c.require(len(c._EVENTS)==events and len(c._FIT_RECORDS)==fits,
              'Permission negative tests performed numeric access')
    value=dict(passed=True, tests=rows, payload_reads=0, fits=0, API_not_OS_sandbox_proof=True)
    c.write(c.OUT/'P0/permission-checks.json',value)
    return value


def selection_tests():
    same = [dict(fold=i, held_contents=3, values=[1.]*25, available=[True]*25) for i in range(4)]
    a=selection.select_mean(same); b=selection.select_risk(same)
    c.require(a['candidate_id']==b['candidate_id']==0, 'Equal feedback must select zero')
    shifted=[dict(v, values=[1.,.5]+[1.]*23) for v in same]
    c.require(selection.select_risk(shifted)['candidate_id']==1, 'Fixed candidate/tie test')
    invalid=[dict(v, available=[True,False]+[True]*23) for v in shifted]
    c.require(selection.select_risk(invalid)['candidate_id']==0, 'Joint unavailable mask test')
    try: selection.select_mean([dict(v, Q_raw=[0.]*25) for v in same])
    except RuntimeError: pass
    else: raise RuntimeError('Mean selector accepted foreign Risk fields')
    value=dict(passed=True, synthetic_only=True, native_numeric_packages=0,
        tests=['zero tie','finite winner','unavailable','Mean foreign-field rejection'])
    c.write(c.OUT/'P0/selection-interface-checks.json',value)
    return value


def budget_forecast(receipts, final_completed, stage):
    """Inherited protected scalar-NR2 rates, updated only at fixed progress nodes."""
    old=c.read_json(c.ROOT/'outputs/task-risk-consistency-control-20261022/engineering-repair-04-c1/P2/full-budget-recommendation.json')
    detail=[]; operation=0.
    for item in old['per_kind']:
        kind=item['kind']; finished=[r for r in receipts if r['kind']==kind]
        count=item['scopes']*8-len(finished)
        floor=25*item['protected_fit_seconds']+1.25*item['material_pipeline_p95_seconds']
        observed=[v['timings']['total_seconds'] for v in finished]
        protected=max(floor, 1.25*float(np.quantile(observed,.95)) if observed else 0.)
        # The original conservative operation included these final LR counts;
        # final material/reads/prediction/seals are charged to the retained tail.
        done=sum(x['kind']==kind for x in final_completed)
        final=item['final_students_max']*max(0.,1-done/item['scopes'])*item['protected_fit_seconds']*1.25
        remaining=count*protected+final; operation+=remaining
        detail.append(dict(kind=kind,folds_complete=len(finished),folds_remaining=count,
            inherited_protected_fold_seconds=floor,observed_protected_fold_seconds=protected,
            final_scopes_complete=done,remaining_seconds=remaining))
    tail=max(600., old['finalization_reserve_seconds'],.1*operation)
    estimate=c.elapsed()+operation+tail
    result=dict(stage=stage,activity_seconds=c.elapsed(),per_kind=detail,
        final_material_prediction_scoring_and_closeout_reserve_seconds=tail,
        conservative_total_seconds=estimate,conservative_total_hours=estimate/3600,
        hard_cap_seconds=46800.,estimate_gate_seconds=37440.,passed=estimate<=37440.,
        no_LR_concurrency_speedup_assumed=True,engineering_reuse_savings_not_precredited=True)
    c.write(c.OUT/'budget/latest-forecast.json',result)
    c.write(c.OUT/'budget/history'/f'{len(receipts):03d}-{len(final_completed):03d}.json',result)
    if not result['passed']:
        raise c.SafeStop('Conservative full cumulative estimate exceeds authorized10.4h gate')
    return result


def load_endpoint(r, arm):
    c.require(c._PHASE=='P5_predict','Endpoint forward is P5 only')
    index=c.read_json(c.OUT/'manifests/endpoint-registry.json')
    item=index['endpoints'][r['id']][arm]
    p=c.ROOT/item['path']
    if p.is_relative_to(c.OUT):
        c.checked(p,item['sha256'],'new-frozen-endpoint')
    else:
        c.require(c._ASSETS.get(c.rel(p))==item['sha256'],'Old endpoint lacks authority')
        c.checked(p,item['sha256'],'legacy-frozen-endpoint')
    model=torch.load(p,map_location=c.device(),weights_only=True)
    for key, shape in [('weight',(6,167)),('bias',(6,)),('mu',(167,)),('scale',(167,))]:
        c.require(model[key].is_cuda and model[key].dtype==torch.float64 and
                  tuple(model[key].shape)==shape and bool(torch.isfinite(model[key]).all()),
                  'Frozen endpoint model schema: '+key)
    c.require(bool((model['scale']>0).all()),'Frozen scale invalid')
    return model,item


def endpoint_registry(all_endpoints):
    result={}; manifests=[]
    for r in c.contract()['source_tasks']+c.contract()['roles']:
        result[r['id']]={}
        for arm, record in all_endpoints[r['id']].items():
            p=c.OUT/'P3/models'/r['kind']/r['id']/(arm+'.json')
            result[r['id']][arm]=dict(record,endpoint_metadata_sha256=c.sha(p))
            manifests.append(p)
        manifests.append(c.OUT/'P3/models'/r['kind']/r['id']/'complete.json')
        if r['kind']=='outer':
            for arm, path in [('L-P',c.OLD/'models/outer'/r['id']/'CC-P-V.pt'),
                              ('L-G',c.OLD/'models/outer'/r['id']/'CC-G-V.pt'),
                              ('S',c.PQ2/'models/outer'/r['id']/'Z167-POS-S.pt'),
                              ('Raw',c.PQ2/'models/outer'/r['id']/'Z167-POS-RawPre-small.pt')]:
                info=c.read_json(path.with_suffix('.json'))
                c.require(c._ASSETS.get(c.rel(path))==info['sha256'],'Baseline authority missing')
                c.checked(path,info['sha256'],'frozen-baseline-index')
                result[r['id']][arm]=dict(path=c.rel(path),sha256=info['sha256'],
                    endpoint_metadata_sha256=c.sha(path.with_suffix('.json')),frozen_legacy=True)
    c.require(len(result)==72 and sum(len(v) for v in result.values())==672,
              'Six new plus four outer baselines inventory')
    registry=c.OUT/'manifests/endpoint-registry.json'
    c.write(registry,dict(passed=True,endpoints=result,new_logical_models=432,
        legacy_outer_logical_references=240,physical_new_fits=len(c._FIT_RECORDS)))
    c.seal(c.OUT/'manifests/all-models-seal.json',[registry,*manifests],
        logical_models=432,roles=72,all_selections_sealed=True,legacy_outer_references=240)


def main():
    receipts=[]; selections=[]; final=[]; endpoints={}; error=None; closeout=[]
    mon=None; stage='initializing'; report_path=None; checks={}
    started=False
    try:
        c.initialize(); started=True
        mon=cuda_probe.Monitor().start()
        c.phase('P0'); permission_tests(); selection_tests()
        for r in c.contract()['source_tasks']+c.contract()['roles']:
            fold_materials.prepare_metadata(r)
        c.seal(c.OUT/'P0/complete.json',[c.OUT/'P0/permission-checks.json',
            c.OUT/'P0/selection-interface-checks.json'],passed_inventory_inherited=True,
            metadata_prepared_scopes=72,full_numeric_kernel_inventory_not_repeated=True)
        budget_forecast(receipts,final,'before-P3')
        c.phase('P3'); stage='P3-folds'
        for r in c.contract()['source_tasks']+c.contract()['roles']:
            role_receipts=[]
            for K in ['P','G']:
                for fold in range(4):
                    c.guard(); value=training.run_fold(r,fold,K)
                    receipts.append(value); role_receipts.append(value)
                    budget_forecast(receipts,final,'P3-fold-complete')
            selections.append(selection.select_role(r,role_receipts))
        c.write(c.OUT/'P3/selections.json',dict(passed=True,selections=selections,scopes=72))
        c.seal(c.OUT/'manifests/all-selections-seal.json',
            [c.OUT/'P3/selections.json']+[c.OUT/'P3/selection'/r['role_id']/'choices.json' for r in selections],
            selections_completed=72,fold_receipts=len(receipts),query_used=False,H_used=False)
        c.phase('P4'); stage='P4-final'
        lookup={v['role_id']:v for v in selections}
        for r in c.contract()['source_tasks']+c.contract()['roles']:
            endpoints[r['id']]=training.run_final(r,lookup[r['id']]); final.append(r)
            budget_forecast(receipts,final,'P4-role-complete')
        endpoint_registry(endpoints)
        c.phase('P5_predict'); stage='P5-predict'
        evaluation.predict_all(load_endpoint)
        evaluation.diagnose_C(load_endpoint)
        c.phase('P6_score'); stage='P6-score'; evaluation.score_all()
        checks['science_complete']=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),stage=stage,traceback=traceback.format_exc())
        print(json.dumps(dict(state='stopped',error=error),ensure_ascii=False),flush=True)
    finally:
        c._PHASE='closeout'
        def protect(name,fn):
            try:return fn()
            except BaseException as exc:
                closeout.append(dict(stage=name,type=type(exc).__name__,message=str(exc)))
                return None
        if error:
            protect('original-stop',lambda:c.write(c.OUT/'stops/fullRR1-initial-stop.json',dict(
                error=error,activity_seconds=c.elapsed(),settings_changed=False,automatic_restart=False)))
        if mon: protect('monitor-stop',mon.stop)
        protect('partial-progress',lambda:c.write(c.OUT/'closeout/partial-counts.json',dict(
            folds_completed=len(receipts),selections_completed=len(selections),final_roles=len(final),
            new_fits_started=len(c._FIT_RECORDS),new_fits_accepted=sum(v['state']=='accepted' for v in c._FIT_RECORDS),
            unrun_roles_not_fallback=True)))
        protect('fit-records',lambda:c.write(c.OUT/'closeout/fit-records.json',dict(records=c._FIT_RECORDS)))
        protect('access-snapshot',c.audit_snapshot)
        report_path=protect('report',lambda:report.generate(receipts,selections,final,error,closeout))
        protect('ledger',lambda:c.ledger('fullRR1-closeout'))
        def seal():
            files=[p for p in c.OUT.rglob('*') if p.is_file() and
                not p.is_relative_to(c.OUT/'supervision') and p.name not in
                {'progress.json','cost-ledger.json','completion.json','seal.json','execution-boundaries.jsonl'}
                and not p.name.endswith('.tmp')]
            return c.seal(c.OUT/'seal.json',files,full_experiment_started=started,
                scientific_complete=bool(checks.get('science_complete')),old_stops_preserved=True)
        sealed=protect('artifact-seal',seal)
        passed=bool(checks.get('science_complete') and error is None and not closeout and sealed)
        completion=dict(version='TRC1-fullRR1-completion-v1',passed=passed,
            state='complete' if passed else 'stopped',primary_error=error,closeout_errors=closeout,
            selections_completed=len(selections),logical_models=6*len(final),
            source_prediction_rows=1728 if (c.OUT/'source/predictions/complete.json').exists() else 0,
            outer_prediction_rows=14400 if (c.OUT/'outer/predictions/complete.json').exists() else 0,
            main_family=6,actual_H_pre_reads=0,target_U_training_numeric_reads=0,source_query_pre_reads=0,
            fits_started=len(c._FIT_RECORDS),fits_accepted=sum(v['state']=='accepted' for v in c._FIT_RECORDS),
            activity_seconds=c.elapsed(),prior_activity_seconds=2906.,full_cap_seconds=46800.,
            report=report_path,old_stops_preserved=True,audit_gaps_preserved=True,automatic_restart=False)
        protect('completion',lambda:c.write(c.OUT/'completion.json',completion))
        if closeout:passed=False
    return 0 if passed else 2


if __name__=='__main__':
    sys.exit(main())
