"""Independent standard-library KTA1 evaluation-first stage verifier.

This validates the complete source classifier evaluation without requiring
the deferred960-head transfer ledger. No model, table tensor, NumPy array,
Parquet, feature package, or query content is decoded. Saved confusion CSVs
provide a small independent replay of the six-class F1 aggregation.
"""
from __future__ import annotations
from collections import defaultdict
from copy import deepcopy
import argparse,ast,csv,json,math,struct,time
from pathlib import Path
import common as c
import verify_full as full

PARENT=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01/full-r2'
PARENT_STOP_SHA='b2562ef35f51173d5e388286b8e36ded6987e5c95db79dd8d1ff718785e0f645'
PARENT_MODELS_SHA='937f3e7ceb2421cd21181664f7c3197b9416791f4b90f586bce64cbb21238367'
ARMS=full.ARMS
REFERENCES=full.REFS
BOOTSTRAP_SEED=2026110207
METRICS=('F1_U','F1_C','F1_all','CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all',
    'accuracy_U','accuracy_C','accuracy_all')


def _contract(value):
    c.require(value.get('execution_stage')=='source-full' and value.get('full_round_authorized') is True
        and value.get('source_evaluation_first') is True,'explicit evaluation-first source contract')
    for name in ('full_transfer_resume_authorized','actual_H_allowed','actual_H_pre_allowed',
                 'source_query_pre_allowed','target_U_training_numeric_allowed'):
        c.require(value.get(name) is False,'evaluation stage closes '+name)
    c.require(value.get('no_new_fits') is True and value.get('no_new_generation') is True,
        'evaluation first never reopens fitting or generation')


def _bootstrap(value):
    c.require(value.get('passed') is True and value.get('CUDA64') is True
        and value.get('CPU_fixed_draws')==64 and value.get('seed')==BOOTSTRAP_SEED
        and value.get('draws')==10000 and value.get('content_stratified') is True
        and value.get('shared_across_all_arms') is True and value.get('unit')=='global content'
        and value.get('probabilities_ensembled') is False and value.get('conditional_on_frozen_models') is True,
        'same10000 shared business-stratified content bootstrap')
    error=value.get('max_abs_error')
    c.require(isinstance(error,(float,int)) and math.isfinite(error) and 0<=error<1e-12,
        'independent64-draw CPU bootstrap numerical replay')


def _endpoint_key(e):
    return tuple(e[k] for k in ('scope_id','arm','path','sha256','metadata_path','metadata_sha256',
        'complete_path','risk_fingerprint'))


def _csv_rows(receipt,path):
    full._direct(receipt,path)
    with c.fs(path).open('r',encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))


def _array_header(receipt,path,shape,kind):
    """Read only the .npy header, never decode the numeric array body."""
    full._direct(receipt,path)
    with c.fs(path).open('rb') as stream:
        c.require(stream.read(6)==b'\x93NUMPY','saved NumPy statistics magic')
        major,minor=stream.read(2);c.require(major in (1,2,3),'known NumPy header version')
        length=struct.unpack('<H' if major==1 else '<I',stream.read(2 if major==1 else 4))[0]
        c.require(0<length<65536,'bounded statistics header, no array body read')
        header=ast.literal_eval(stream.read(length).decode('utf8' if major==3 else 'latin1'))
        offset=stream.tell()
    c.require(header['shape']==shape and header['fortran_order'] is False and header['descr'] in ('<'+kind,'='+kind),
        'same original statistics array dimensions/type')
    c.require(c.fs(path).stat().st_size==offset+math.prod(shape)*8,'complete opaque statistics array storage')
    return dict(shape=list(shape),dtype=header['descr'],header_only=True,body_decoded=False)


def _f1_replay(rows,cfg,summary):
    """Recompute only reported F1 from the already produced small6x6 CSV."""
    masks={s['group']:tuple(map(int,s['missing'])) for s in cfg['source_tasks']}
    deployments={s['query_deployment'] for s in cfg['source_tasks']}
    c.require(len(deployments)==4 and len(masks)==3,'four source-query deployments and three masks')
    expected={(a,d,m,t,p) for a in ARMS for d in deployments for m in masks for t in range(6) for p in range(6)}
    cells={};seen=set()
    for r in rows:
        key=(r['arm'],r['query_deployment'],r['mask'],int(r['true_class']),int(r['prediction']))
        c.require(key in expected and key not in seen,'one full-six confusion count per saved cell')
        seen.add(key);count=int(r['count']);c.require(count>=0,'nonnegative confusion counts')
        matrix=cells.setdefault(key[:3],[[0]*6 for _ in range(6)]);matrix[key[3]][key[4]]=count
    c.require(seen==expected and len(cells)==108,'complete9x12x6x6 source confusion ledger')
    reported={r['arm']:r for r in summary['performance']};maximum=0.
    for arm in ARMS:
        values=[]
        for dep in sorted(deployments):
            for mask,missing in sorted(masks.items()):
                matrix=cells[(arm,dep,mask)]
                c.require(all(sum(row)==40 for row in matrix),'40 truth events per class;240 per deployment-mask cell')
                f=[]
                for label in range(6):
                    denominator=sum(matrix[label])+sum(row[label] for row in matrix)
                    f.append(0. if denominator==0 else 2*matrix[label][label]/denominator)
                known=[k for k in range(6) if k not in missing]
                values.append(dict(F1_U=sum(f[k] for k in missing)/2,
                    F1_C=sum(f[k] for k in known)/4,F1_all=sum(f)/6))
        for metric in ('F1_U','F1_C','F1_all'):
            actual=sum(v[metric] for v in values)/12;error=abs(actual-float(reported[arm][metric]))
            maximum=max(maximum,error);c.require(error<1e-12,'same full-six thenU/C selection and equal12-cell F1')
    return dict(passed=True,metadata_CSV_only=True,full_six_competition=True,equal12_deployment_mask_cells=True,
        complete_confusion_rows=len(rows),max_abs_error=maximum,new_query_scoring=False)


def verify(root=None):
    started=time.perf_counter();root=c.OUT if root is None else Path(root)
    c.require(root.absolute()==c.OUT.absolute() and root.name=='full-r3','registered current evaluation-first namespace only')
    contract=c.read(root/'contract.json');cfg=c.read(root/'inventory.json');execution=c.read(root/'execution.json');_contract(contract)
    for name in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        c.require(cfg.get(name) is False,'source-evaluation inventory excludes '+name)
    c.require(contract['source_snapshot']==execution,'current frozen stage handoff')
    for name,h in execution['files'].items():c.checked(c.ROOT/execution['snapshot']/name,h,'evaluation-stage frozen source')
    authority=c.read(root/'budget/source-full-authorization.json');origin=c.read(root/'budget/origin.json')
    c.require(authority.get('passed') is True and authority.get('cumulative_hard_seconds')==108000.
        and authority.get('conservative_forecast_gate_seconds')==86400. and authority.get('closeout_reserve_seconds')==300
        and authority.get('active_scope')=='classification-evaluation-only'
        and authority.get('full_transfer_resume_authorized') is False,'unchanged global budget and restricted active stage')
    c.require(origin.get('hard_seconds')==108000. and origin.get('forecast_gate_seconds')==86400.
        and origin.get('closeout_reserve_seconds')==300 and origin.get('full_transfer_resume_authorized') is False,
        'new activity ledger does not override deferred full-diagnostic gate')
    # Full-r2 is the frozen producer, not a completed full960 experiment.
    c.checked(PARENT/'stopped-complete.json',PARENT_STOP_SHA,'previous recorded24h forecast stop')
    stopped=full._receipt(PARENT/'stopped-complete.json')
    c.require(stopped.get('execution_passed') is False,'old full stop is preserved as a stop')
    oldcfg=full._json(stopped,PARENT/'inventory.json');oldcontract=full._json(stopped,PARENT/'contract.json')
    oldexecution=full._json(stopped,PARENT/'execution.json');oldcontract_sha=stopped['files'][c.rel(PARENT/'contract.json')]
    c.require(cfg['scope_registry']==oldcfg['scope_registry'] and cfg['source_tasks']==oldcfg['source_tasks']
        and cfg['labels']==oldcfg['labels'] and cfg['evaluation_entries']==oldcfg['evaluation_entries']
        and cfg['evaluation_fixed']==oldcfg['evaluation_fixed'] and cfg['source_evaluation_policy']==oldcfg['source_evaluation_policy'],
        'same120 role members, query capabilities, labels and frozen statistical policy')
    c.require(len(cfg['scope_registry'])==len(cfg['source_tasks'])==120,'all120 existing source tasks')
    for name in (*full.CORE,'evaluation.py','transfer_analysis.py'):
        c.require(execution['files'][name]==oldexecution['files'][name],'unchanged frozen scientific source '+name)
        c.checked(c.ROOT/oldexecution['snapshot']/name,oldexecution['files'][name],'unchanged old frozen source '+name)
    c.checked(PARENT/'models-complete.json',PARENT_MODELS_SHA,'all1080 prior accepted classifiers')
    c.require(stopped['files'].get(c.rel(PARENT/'models-complete.json'))==PARENT_MODELS_SHA,'old stop directlybinds completed models')
    oldmodels=full._receipt(PARENT/'models-complete.json')
    oldendpoints=full._json(oldmodels,PARENT/'classification/endpoint-registry.json')['endpoints']
    own=full._receipt(root/'models-complete.json');contract_sha=c.sha(root/'contract.json')
    c.require(own['source_only'] and own['contract_sha256']==contract_sha and own['endpoints']==1080,
        'new stage barrier binds current contract while preserving original parameters')
    full._direct(own,PARENT/'models-complete.json',PARENT_MODELS_SHA)
    full._direct(own,root/'contract.json',contract_sha)
    c.require(own.get('new_fits')==0 and own.get('reused_models')==1080,'no hidden endpoint refitting in new barrier')
    endpoints=full._json(own,root/'classification/endpoint-registry.json')['endpoints']
    expected={(s['id'],a) for s in cfg['source_tasks'] for a in ARMS}
    keys=[(e['scope_id'],e['arm']) for e in endpoints]
    c.require(len(keys)==len(set(keys))==1080 and set(keys)==expected,'all1080 exactly once')
    c.require({_endpoint_key(e) for e in endpoints}=={_endpoint_key(e) for e in oldendpoints},
        'all parameter/sidecar/risk identities equal the completed prior producer')
    for e in endpoints:
        c.guard();md=full._endpoint(e,e['scope_id'],e['arm'],oldcontract_sha)
        c.require(md['rows']==(336 if e['arm']=='S' else 480 if e['arm']=='Raw' else 1488),'same original classification slots')
        c.require(e.get('new_fit') is False and e.get('reused') is True,'stage aliases are not new fits')
        for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):full._direct(own,e[pk],e[hk])
    receipt=full._receipt(root/'evaluation/complete.json');summary=full._json(receipt,root/'evaluation/summary.json')
    c.require(receipt['source_only'] and receipt['rows']==summary['prediction_rows']==25920
        and receipt['independent_contents']==summary['independent_contents']==18
        and receipt['distinct_query_visits']==summary['independent_visits']==288
        and summary['models']==1080 and summary['source_tasks']==120 and summary['role_events_per_arm']==2880
        and summary['actual_H_completed'] is False,'complete source-only classification evaluation')
    full._zero(receipt,('source_query_pre_reads','actual_H_reads','target_U_training_numeric_reads'))
    full._zero(summary,('query_pre_reads','target_U_training_numeric_reads'))
    c.require(summary['source_intervals_separate_from_outer_family'] is True and summary['old_results_not_replaced'] is True,
        'source family remains separate and old outcomes remain intact')
    access=full._json(receipt,root/'evaluation/access-summary.json')
    c.require(access['passed'] and access['post_package_reads']==access['label_package_reads']==120,'one post andlabel read per source task')
    full._zero(access,('H_reads','query_pre_reads','target_U_training_numeric_reads','actual_H_reads'))
    prediction=full._receipt(root/'evaluation/predictions/complete.json')
    c.require(prediction['rows']==25920 and prediction['labels_read'] is False and prediction['source_only']
        and prediction['models_complete_sha256']==c.sha(root/'models-complete.json'),'all predictions sealed before labels')
    full._direct(prediction,root/'models-complete.json',c.sha(root/'models-complete.json'))
    partitions=[p for p in prediction['files'] if p.startswith(c.rel(root/'evaluation/predictions')+'/') and p.endswith('.parquet')]
    c.require(len(partitions)==120,'all120 label-free prediction partitions retained')
    c.require(len(summary['performance'])==9 and {v['arm'] for v in summary['performance']}==set(ARMS)
        and summary['main_candidate']=='K11P' and set(summary['five_primary_comparisons'])==set(REFERENCES),
        'allnine methods and fixedmain candidate')
    for row in summary['performance']:
        for metric in METRICS:
            value=row[metric];c.require(isinstance(value,(int,float)) and math.isfinite(value) and value>=0,'finite recorded '+metric)
            if metric.startswith(('F1','accuracy')):c.require(value<=1,'bounded classification metric')
    _bootstrap(summary['bootstrap'])
    comparisons=summary['comparisons'];c.require(len(comparisons)==5 and {v['reference'] for v in comparisons}==set(REFERENCES),'fixedfive comparisons')
    for row in comparisons:
        c.require(row['candidate']=='K11P' and row['draws']==10000 and row['content_clusters']==18
            and row['individual_coverage']==.99 and row['family_comparisons']==5
            and row['family_nominal_coverage']==.95 and row['conditional_on_fixed_models'] is True,
            'shared stratified source bootstrap family')
        c.require(all(math.isfinite(float(row[k])) for k in ('delta_F1_U','lower99','upper99'))
            and row['lower99']<=row['upper99'] and row['supported_positive']==(row['lower99']>0),'recordedinterval semantics')
    headers={}
    for name,shape,kind in (('confusion_content_cube',(9,12,18,6,6),'i8'),
        ('shared_content_multiplicities',(10000,18),'i8'),('bootstrap_F1_U',(10000,9),'f8'),
        ('point_F1_U',(9,),'f8'),('primary_comparison_draws',(10000,5),'f8')):
        headers[name]=_array_header(receipt,root/'evaluation/statistics'/(name+'.npy'),shape,kind)
    confusion=full._direct(receipt,root/'evaluation/tables/confusion_deployment_mask.csv')
    replay=_f1_replay(_csv_rows(receipt,confusion),cfg,summary)
    c.require(not c.fs(root/'transfer/complete.json').exists(),'evaluation-only stage does not claim the deferred960-head matrix complete')
    return dict(passed=True,stage='classification-evaluation-only',source_evaluation_stage_complete=True,
        full_experiment_completed=False,full_transfer_stage_complete=False,deferred_transfer_heads=960,
        metadata_only=True,model_tensor_decodes=0,query_feature_decodes=0,Parquet_decodes=0,NumPy_array_decodes=0,
        new_model_fits=0,new_generations=0,new_query_scoring=0,new_bootstrap=0,
        classifiers=1080,source_tasks=120,arms=9,source_prediction_rows=25920,independent_contents=18,
        independent_visits=288,post_package_reads=120,label_package_reads=120,
        bootstrap_draws=10000,individual_coverage=.99,family_comparisons=5,business_stratified_content_bootstrap=True,
        old_forecast_stop_preserved=True,scientific_core_matches_full_r2=True,confusion_F1_replay=replay,
        statistics_header_validation=headers,unchanged_global_hard_hours=30,unchanged_forecast_gate_hours=24,
        H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,actual_H_completed=False,
        seconds=time.perf_counter()-started)


def engineering():
    """Artificial policy and metadata tests; no experimental file is opened."""
    contract=dict(execution_stage='source-full',full_round_authorized=True,source_evaluation_first=True,
        full_transfer_resume_authorized=False,actual_H_allowed=False,actual_H_pre_allowed=False,
        source_query_pre_allowed=False,target_U_training_numeric_allowed=False,no_new_fits=True,no_new_generation=True)
    _contract(contract);rejected=[]
    for field,value in (('full_transfer_resume_authorized',True),('actual_H_allowed',True),('no_new_fits',False)):
        bad=deepcopy(contract);bad[field]=value
        try:_contract(bad)
        except RuntimeError:rejected.append(field)
    c.require(len(rejected)==3,'evaluation-first contract rejects unauthorizedstage/fit/H')
    boot=dict(passed=True,CUDA64=True,CPU_fixed_draws=64,seed=BOOTSTRAP_SEED,draws=10000,content_stratified=True,
        shared_across_all_arms=True,unit='global content',probabilities_ensembled=False,
        conditional_on_frozen_models=True,max_abs_error=0.)
    _bootstrap(boot);bad=deepcopy(boot);bad['draws']=9999;blocked=False
    try:_bootstrap(bad)
    except RuntimeError:blocked=True
    c.require(blocked,'same10000 draw requirement retained')
    scope=[dict(group=m,missing=pair,query_deployment=d) for d in ('A','B','C','D')
        for m,pair in (('G0',[0,1]),('G1',[2,3]),('G2',[4,5]))]
    rows=[dict(arm=a,query_deployment=d,mask=m,true_class=str(t),prediction=str(p),count=str(40 if t==p else 0))
        for a in ARMS for d in ('A','B','C','D') for m in ('G0','G1','G2') for t in range(6) for p in range(6)]
    # A C->U false positive must reduce U F1 even though all true-U cases
    # remain correct. A reduced two-class confusion would miss this effect.
    for row in rows:
        if row['mask']=='G0' and row['true_class']=='2':
            if row['prediction']=='2':row['count']='30'
            elif row['prediction']=='0':row['count']='10'
    summary=dict(performance=[dict(arm=a,F1_U=(17/18+2)/3,F1_C=(27/28+2)/3,
        F1_all=((8/9+6/7+4)/6+2)/3) for a in ARMS])
    proof=_f1_replay(rows,dict(source_tasks=scope),summary)
    rows[0]['count']='39';rejected_count=False
    try:_f1_replay(rows,dict(source_tasks=scope),summary)
    except RuntimeError:rejected_count=True
    c.require(rejected_count,'one missing confusion event rejected')
    return dict(passed=True,synthetic_only=True,contract_permission_rejections=rejected,
        full960_completion_not_required=True,oldsidecar_contract_bound_atproducer=True,
        new_stage_barrier_contract_bound_atreader=True,bootstrap_mismatch_rejected=True,
        synthetic_confusion_replay=proof,missing_confusion_count_rejected=True,
        new_fits=0,real_dataset_reads=0,model_tensor_decodes=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root');parser.add_argument('--engineering',action='store_true');args=parser.parse_args()
    try:
        value=engineering() if args.engineering else verify(args.root)
        print(c.data_bytes(value).decode(),flush=True);raise SystemExit(0)
    except Exception as exc:
        print(json.dumps(dict(passed=False,error_type=type(exc).__name__,message=str(exc)),ensure_ascii=False),flush=True);raise SystemExit(1)
