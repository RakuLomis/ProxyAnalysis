"""Independent full H1 JSON/opaque-SHA closeout. Standard library only.

Does not import controllers, Torch, NumPy or pandas; does not decode any model,
kernel, training table or raw H package, or recompute scores/statistics.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import sys
try:
    from . import common as c
except ImportError:
    import common as c

FULL=c.OUT/'full'
RISKS=('S','P0','PW','GW')
SEEDS=(2026110101,2026110102,2026110103)
ARMS=tuple(r+'-'+mode for r in RISKS for mode in ('LR','LOCAL'))
PRIMARY=(('C1',{'PW-LOCAL':1.,'PW-LR':-1.}),('C2',{'PW-LOCAL':1.,'P0-LOCAL':-1.}),
         ('C3',{'PW-LOCAL':1.,'S-LOCAL':-1.}),('C4',{'PW-LOCAL':1.,'GW-LOCAL':-1.}),
         ('C5',{'PW-LOCAL':1.,'P0-LR':-1.}),
         ('C6',{'PW-LOCAL':1.,'PW-LR':-1.,'P0-LOCAL':-1.,'P0-LR':1.}))
_HASHES={}


def require(ok,message):
    if not bool(ok):raise RuntimeError('MFP1-H1 independent full verification: '+str(message))


def canonical(name):
    require(isinstance(name,str) and name and '\\' not in name and ':' not in name,'relative canonical path')
    p=PurePosixPath(name)
    require(not p.is_absolute() and str(p)==name and all(v not in ('','.','..') for v in name.split('/')),'no traversal/path alias')
    return name


def name(path):
    return c.rel(path) if Path(path).is_absolute() else canonical(str(path))


def read(path):return json.loads(c.fs(c.ROOT/canonical(path)).read_text(encoding='utf-8-sig'))


def sha(path):
    path=canonical(path);p=c.fs(c.ROOT/path);st=p.stat();key=(path,st.st_size,st.st_mtime_ns)
    if key not in _HASHES:
        h=hashlib.sha256()
        with p.open('rb') as stream:
            for block in iter(lambda:stream.read(1048576),b''):h.update(block)
        _HASHES[key]=h.hexdigest()
    return _HASHES[key]


def checked(path,digest):
    require(isinstance(digest,str) and len(digest)==64 and all(v in '0123456789abcdef' for v in digest),'explicit SHA256')
    require(sha(path)==digest,'opaque SHA conflict '+path)


def receipt(path):
    value=read(path)
    require(value.get('passed') is True and isinstance(value.get('files'),dict),'accepted sealed receipt '+path)
    # Receipt members are hashed as bytes, never tensor/table deserialized.
    for member,digest in value['files'].items():checked(member,digest)
    return value


def directly(parent,path,digest=None):
    canonical(path);require(path in parent['files'],'direct sealed member '+path)
    if digest is not None:require(parent['files'][path]==digest,'direct sealed member digest '+path)
    checked(path,parent['files'][path]);return path


def numeric(audit):
    require(audit.get('accepted') is True and audit.get('lambda_x')==.0025 and audit.get('bias_regularized') is False,
            'same original-coordinate hard-CE risk')
    for key,maximum,inclusive in (('max_gradient',1e-5,True),('objective_replay_error',1e-10,False),('gradient_replay_error',1e-10,False)):
        v=audit.get(key);require(isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v) and v>=0
            and (v<=maximum if inclusive else v<maximum),'original numerical gate '+key)


def descriptor(value):
    for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):checked(value[pk],value[hk])


def endpoint(entry,cfg,contract_sha,off):
    sid,arm=entry['scope_id'],entry['arm'];require(sid in cfg['scope_registry'] and arm in RISKS and entry['accepted'] is True,
        'accepted registered outer risk')
    descriptor(entry);md=read(entry['metadata_path']);done=receipt(entry['complete_path'])
    for k in ('scope_id','arm','seed','kappa','risk_fingerprint','material_risk_fingerprint','sha256','expected_objective'):
        require(md.get(k)==entry.get(k),'matching endpoint sidecar '+k)
    require(md.get('passed') is True and md.get('accepted') is True and md.get('tau')==0
        and md.get('lambda_x')==.0025 and md.get('bias_regularized') is False
        and md.get('contract_sha256')==entry.get('contract_sha256')==contract_sha,'same full contract and scientific objective')
    require(done.get('scope_id')==sid and done.get('risk_fingerprint')==entry['risk_fingerprint']
        and done.get('contract_sha256')==contract_sha,'scoped original endpoint seal')
    directly(done,entry['path'],entry['sha256']);directly(done,entry['metadata_path'],entry['metadata_sha256'])
    numeric(entry['risk_audit']);require(md['risk_audit']==entry['risk_audit'],'same registry/sidecar audit')
    require(entry['risk_audit'].get('row_count')==(640 if arm=='S' else 2944),'unchanged full risk calculation rows')
    require(abs(float(md['expected_objective'])-float(entry['risk_audit']['objective']))<1e-10,'expected original objective')
    coordinates=entry['coordinate_descriptor'];require(coordinates==md['coordinate_descriptor'],'same frozen preprocessing')
    descriptor(coordinates);cm=read(coordinates['metadata_path'])
    require(cm.get('passed') is True and cm.get('scope_id')==sid and cm.get('sha256')==coordinates['sha256']
        and cm.get('contract_sha256')==contract_sha,'outer coordinate sidecar with no test refit')
    require(md['new_fit']==entry['new_fit'] and md['reused']==entry['reused']
        and bool(entry['new_fit'])!=bool(entry['reused']),'new-fit versus reuse provenance')
    require(md.get('H_reads')==md.get('query_pre_reads')==md.get('target_U_training_numeric_reads')==0,'training endpoint zero held/pre/U')
    if off:
        require(entry['seed']==entry['kappa']==0 and md.get('readout')=='OFF' and md.get('eta')==0
            and entry['risk_fingerprint']==entry['material_risk_fingerprint'] and entry['risk_audit']['local_dimensions']==0,
            'OFF exact tau0/no local component interface')
        if entry['new_fit']:require(arm=='GW' and cfg['model_candidates'][sid][arm] is None,'only registered GW hard-LR gaps may be newly fit')
        return (sid,arm),None
    scope=cfg['scope_registry'][sid];group=str(scope['outer'])+'/'+scope['target']
    require(entry['seed'] in SEEDS and entry['kappa'] in (1,10,100)
        and entry['kappa']==cfg['local_choices'][group][arm] and md.get('readout')=='LOCAL','frozen selected local candidate')
    basis=entry['basis_descriptor'];require(basis==md['basis_descriptor'],'same local basis in sidecar')
    descriptor(basis);bm=read(basis['metadata_path'])
    require(bm.get('passed') is True and bm.get('scope_id')==sid and bm.get('seed')==entry['seed']
        and bm.get('reference_rows')==352 and bm.get('sha256')==basis['sha256'] and bm.get('contract_sha256')==contract_sha
        and 0<=bm.get('rank',-1)<=36 and bm.get('audit',{}).get('passed') is True,'registered352-row actual basis audit')
    for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):directly(done,basis[pk],basis[hk])
    eta=.0025*entry['kappa'];require(md.get('lambda_local')==eta,'unchanged local L2 units')
    definition=dict(original_hard_risk=entry['material_risk_fingerprint'],basis_sha256=basis['sha256'],eta=eta,
        objective='MFP1-CE-original-W-L2-local-V-L2-v1',zero_initialization=True)
    digest=hashlib.sha256((json.dumps(definition,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()).hexdigest()
    require(digest==entry['risk_fingerprint'],'independent material/basis/local-objective fingerprint')
    if bm['rank']==0:require(not entry['new_fit'] and md.get('zero_rank_alias') is True,'zero-rank exact OFF alias')
    return (sid,arm,entry['seed']),(sid,entry['seed'],basis['path'])


def models(root):
    global _HASHES
    prefix=name(root);marker=prefix+'/models-complete.json';done=receipt(marker)
    require(done.get('LOCAL')==441 and done.get('OFF')==240 and done.get('bases')==153
        and done.get('logical_endpoints')==1440 and done.get('H_reads')==0,'fixed full scientific/model counts and no held access')
    inv=directly(done,prefix+'/inventory.json');contract_path=directly(done,prefix+'/contract.json')
    cfg,contract=read(inv),read(contract_path);contract_sha=done['files'][contract_path]
    require(cfg.get('full_round_authorized') is True and contract.get('full_round_authorized') is True
        and len(cfg.get('scope_registry',{}))==60 and set(cfg['allowed_training_scope_ids'])==set(cfg['scope_registry']),
        'closed authorized60-role full inventory')
    for record in (cfg,contract):
        require(record.get('actual_H_allowed') is False and record.get('actual_H_pre_allowed') is False
            and record.get('source_query_pre_allowed') is False and record.get('target_U_training_numeric_allowed') is False,
            'no broad held/pre/U training capability')
        require(record.get('H_post_allowed')=='after_all1440_logical_models_sealed'
            and record.get('H_label_allowed')=='after_all34560_predictions_sealed','explicit model/prediction permission barriers')
    require(contract.get('hard_seconds')==28800 and contract.get('forecast_gate_seconds')==23040
        and contract.get('forecast_mode')=='warning_only' and contract.get('closeout_reserve_seconds')==300,
        'approved independent8h/6.4h warning budget')
    execution_descriptor=contract['source_execution'];directly(done,execution_descriptor['path'],execution_descriptor['sha256'])
    execution=read(execution_descriptor['path'])
    require(execution.get('passed') is True and execution.get('source_sha256')==contract['source_sha256'],
        'same explicitly frozen full-round source authority')
    snapshot=PurePosixPath(execution_descriptor['path']).parent
    for filename,digest in execution['files'].items():checked((snapshot/filename).as_posix(),digest)
    registries={}
    for kind in ('local','off','logical','basis'):
        path=done['registry_paths'][kind];directly(done,path);value=read(path)
        require(value.get('passed') is True and isinstance(value.get('endpoints'),list),'accepted full '+kind+' registry')
        registries[kind]=value['endpoints']
    local,off,logical,bases=(registries[k] for k in ('local','off','logical','basis'))
    require((len(local),len(off),len(logical),len(bases))==(441,240,1440,153),'441LOCAL/240OFF/1440logical/153basis')
    lm={};om={};basis_keys=set();coordinate_paths=set()
    for entry in off+local:
        key,basis=endpoint(entry,cfg,contract_sha,entry in off)
        mapping=om if len(key)==2 else lm;require(key not in mapping,'no duplicate physical scientific definition');mapping[key]=entry
        directly(done,entry['path'],entry['sha256']);directly(done,entry['metadata_path'],entry['metadata_sha256'])
        coordinate_paths.add(entry['coordinate_descriptor']['path'])
        if basis:basis_keys.add(basis)
    expected_off={(sid,a) for sid in cfg['scope_registry'] for a in RISKS};expected_local=set()
    for sid,scope in cfg['scope_registry'].items():
        require(scope['level']==scope['kind']=='outer' and len(scope['validation_contents'])==6
            and len(scope['train_contents'])==24 and not set(scope['validation_contents'])&set(scope['train_contents']),
            'same all-deployment content holdout')
        g=str(scope['outer'])+'/'+scope['target']
        for a in RISKS:
            if cfg['local_choices'][g][a]!=0:expected_local.update((sid,a,s) for s in SEEDS)
    require(set(om)==expected_off and set(lm)==expected_local and len(coordinate_paths)==60 and len(basis_keys)==153,
        'exact frozen selected risk/seed matrix and selected basis scopes')
    require({(b['scope_id'],b['seed'],b['path']) for b in bases}==basis_keys,'one registered basis per selected scope/seed')
    for b in bases:descriptor(b);directly(done,b['path'],b['sha256']);directly(done,b['metadata_path'],b['metadata_sha256'])
    for (sid,a,seed),e in lm.items():require(e['material_risk_fingerprint']==om[sid,a]['material_risk_fingerprint'],'LOCAL/OFF same material risk')
    expected={(sid,a+'-'+mode,seed) for sid in cfg['scope_registry'] for a in RISKS for mode in ('LR','LOCAL') for seed in SEEDS}
    seen=set()
    for alias in logical:
        sid,arm,seed=alias['scope_id'],alias['arm_label'],alias['seed'];key=(sid,arm,seed)
        require(key in expected and key not in seen,'complete unique logical seed aliases');seen.add(key)
        risk=alias['risk'];scope=cfg['scope_registry'][sid];k=cfg['local_choices'][str(scope['outer'])+'/'+scope['target']][risk]
        k=0 if arm.endswith('-LR') else k;e=om[sid,risk] if k==0 else lm[sid,risk,seed]
        require(alias['kappa']==k and alias['exact_alias']==(k==0),'exact OFF algebraic alias')
        for ak,ek in (('physical_path','path'),('physical_sha256','sha256'),('physical_metadata_path','metadata_path'),
            ('physical_metadata_sha256','metadata_sha256'),('physical_complete_path','complete_path')):
            require(alias[ak]==e[ek],'logical endpoint exact parameter dependency')
    require(seen==expected,'all1440 logical definitions covered')
    require(len({e['path'] for e in local+off})<=681,'physical files may alias scientific definitions')
    permissions=read(directly(done,prefix+'/permissions-training.json'))
    require(permissions.get('passed') is True and permissions.get('H_reads')==permissions.get('query_pre_reads')
        ==permissions.get('target_U_training_numeric_reads')==0,'explicit no held/pre/U during training')
    for event in permissions['events']:
        require(event.get('numerical') is True and event.get('data_scope') not in ('actual-H-post','actual-H-label')
            and event.get('H_reads',0)==event.get('actual_H_reads',0)==0,'no H through training numerical events')
    return dict(passed=True,models_complete=dict(path=marker,sha256=sha(marker)),cfg=cfg,contract=contract,
        counts=dict(LOCAL=441,OFF=240,bases=153,logical_endpoints=1440,coordinate_scopes=60,
                    unique_parameter_files=len({e['path'] for e in local+off})),
        metadata_only=True,model_decodes=0,kernel_decodes=0,raw_H_payload_reads=0)


def verify(root=None,models_only=False):
    root=root or FULL;prefix=name(root);base=models(root)
    if models_only:
        require(not {'torch','numpy','pandas','pyarrow'}&set(sys.modules),'models-only verifier has no numerical backend imports')
        return {k:v for k,v in base.items() if k not in ('cfg','contract')}
    science=receipt(prefix+'/science-complete.json')
    for basename in ('models-complete.json','predictions-complete.json','scoring-complete.json','statistics/complete.json',
                     'results-summary.json','runtime/gpu.json','models-independent-verification.json'):
        directly(science,prefix+'/'+basename)
    require(science.get('logical_endpoints')==1440 and science.get('logical_predictions')==34560
        and science.get('actual_H_pre_reads')==science.get('query_pre_reads')==science.get('target_U_training_numeric_reads')==0,
        'fixed science counts and prohibited sources stay zero')
    pred=receipt(prefix+'/predictions-complete.json');score=receipt(prefix+'/scoring-complete.json')
    require(pred.get('rows')==34560 and pred.get('labels_read') is False and pred.get('H_pre_reads')==0
        and pred.get('models_complete_path')==prefix+'/models-complete.json'
        and pred.get('models_complete_sha256')==base['models_complete']['sha256'],'label-free global model-to-prediction barrier')
    require(score.get('rows')==34560 and score.get('labels_read') is True
        and score.get('predictions_complete_sha256')==sha(prefix+'/predictions-complete.json')
        and score.get('H_pre_reads')==score.get('query_pre_reads')==score.get('target_U_training_numeric_reads')==0,
        'global prediction-to-label barrier and source limits')
    contract_sha=sha(prefix+'/contract.json')
    require(pred.get('contract_sha256')==score.get('contract_sha256')==contract_sha,'same immutable inference/score contract')
    for path in (pred['logical_path'],pred['physical_path']):directly(pred,path)
    directly(score,score['scored_path']);stats=receipt(prefix+'/statistics/complete.json')
    summary=read(directly(stats,prefix+'/statistics/summary.json'));accepted=read(directly(stats,prefix+'/statistics/acceptance.json'))
    replay=read(directly(stats,prefix+'/statistics/independent-replay.json'))
    require(stats.get('rows')==34560 and stats.get('logical_endpoints')==1440 and stats.get('content_clusters')==30
        and stats.get('draws')==10000 and stats.get('family_comparisons')==6 and stats.get('labels_after_all_predictions') is True,
        'complete predefined outer statistics dimensions')
    require(accepted.get('passed') is True and accepted.get('prediction_rows')==34560 and accepted.get('outer_roles')==60
        and accepted.get('unique_target_visits')==480 and accepted.get('global_content_clusters')==30
        and accepted.get('metric_seeds')==3 and accepted.get('seed_probabilities_ensembled') is False,
        '480 distinct targets/30 content clusters/three separate seeds')
    require(summary.get('passed') is True and summary.get('seeds')==list(SEEDS) and summary.get('arms')==list(ARMS)
        and summary.get('draws')==10000 and summary.get('bootstrap_seed')==2026103101
        and summary.get('family_comparisons')==6 and abs(summary.get('coverage',0)-(1-.05/6))<1e-15
        and summary.get('seed_probabilities_ensembled') is False,'fixed family, coverage and seedwise estimand')
    require(summary.get('array_shapes')=={'confusion_content_cube':[3,4,3,8,30,6,6],
        'bootstrap_multiplicities':[10000,30],'bootstrap_F1_U':[10000,8]},'bound bootstrap/cube array schemas')
    require(summary.get('score_receipt')==dict(path=prefix+'/scoring-complete.json',sha256=sha(prefix+'/scoring-complete.json')),
        'statistics bind exact post-seal scored input')
    require(replay.get('passed') is True and replay.get('draws')==10000
        and replay.get('bootstrap_max_error',1)<=1e-12 and replay.get('family_interval_max_error',1)<=1e-12
        and replay.get('multiplicities_exact') is True and replay.get('seedwise_confusions_preserved') is True,
        'all10000 NumPy/CUDA shared-cluster and six-interval replay')
    for row,(key,terms) in zip(summary['primary_comparisons'],PRIMARY):
        require(row.get('name')==key and row.get('terms')==terms and row.get('draws')==10000
            and row.get('family_comparisons')==6 and row.get('coverage')==1-.05/6
            and row.get('conditioned_on_fitted_selected_models') is True and row.get('external_validation') is False,
            'unchanged six primary contrast definitions and inference boundary')
    require(len(summary['primary_comparisons'])==6 and len(summary['overall'])==8 and len(summary['seed_metrics'])==24
        and len(summary['deployment'])==32 and len(summary['C_practice_cost'])==10,'complete result table cardinalities')
    table_counts={'cell_metrics':288,'seed_metrics':24,'overall_metrics':8,'deployment_metrics':32,'mask_metrics':24,
        'business_metrics':96,'confusion_matrices':10368,'primary_comparisons':6,'C_cost':10,
        'confidence_by_correctness':216,'error_flip_summary':72,'logit_decomposition_events':17280,
        'logit_decomposition_summary':96}
    for table,n in table_counts.items():require(summary['tables'][table]['rows']==n,'declared sealed table schema '+table)
    for table,schema in summary['tables'].items():
        require(schema['rows']>=0 and isinstance(schema['columns'],list) and len(set(schema['columns']))==len(schema['columns']),
            'explicit table column schema')
        for suffix in ('.csv','.parquet'):directly(stats,prefix+'/statistics/'+table+suffix)
    for array in summary['array_shapes']:directly(stats,prefix+'/statistics/'+array+'.npy')
    for r in summary['C_practice_cost']:
        require(r['candidate']=='PW-LOCAL' and r['reference'] in ('S-LOCAL','P0-LR')
            and r['allowed_loss_pp']==(1. if r['deployment']=='all' else 2.)
            and r['equivalence_claim'] is False,'fixed ten C practice conditions')
    result=read(prefix+'/results-summary.json')
    require(result['statistics_complete']==dict(path=prefix+'/statistics/complete.json',sha256=sha(prefix+'/statistics/complete.json')),
        'report summary binds sealed statistics')
    report=directly(science,science['report']);require(report.endswith('/full/complete-experiment-report.md'),'full report target')
    state=read(prefix+'/final-status.json');require(state.get('passed') is True and state.get('H_post_reads')==60
        and state.get('H_label_reads')==60 and state.get('actual_H_pre_reads')==state.get('query_pre_reads')
        ==state.get('target_U_training_numeric_reads')==0,'complete staged reads, no prohibited payload')
    snapshot=prefix+'/audit/'+state['session']+'.jsonl'
    events=[json.loads(line) for line in c.fs(c.ROOT/snapshot).read_text(encoding='utf8').splitlines() if line]
    post=[e for e in events if e.get('operation')=='H1_actual_H_post'];labels=[e for e in events if e.get('operation')=='H1_actual_H_label']
    mb=[e for e in events if e.get('operation')=='H1_global_models_barrier_passed']
    pb=[e for e in events if e.get('operation')=='H1_global_predictions_barrier_passed']
    require(len(post)==len(labels)==60 and len(mb)>=1 and len(pb)>=1
        and min(e['sequence'] for e in post)>min(e['sequence'] for e in mb)
        and min(e['sequence'] for e in labels)>min(e['sequence'] for e in pb)
        and max(e['sequence'] for e in post)<min(e['sequence'] for e in labels),'independent event chronology of both global barriers')
    require(all(e.get('global_models_sealed') is True and e.get('H_pre_reads')==e.get('query_pre_reads')
        ==e.get('target_U_training_numeric_reads')==0 for e in post+labels)
        and all(e.get('global_predictions_sealed') is True for e in labels),'every typed held operation retains allowed capability')
    require(not {'torch','numpy','pandas','pyarrow'}&set(sys.modules),'verifier has no numerical backend imports')
    return dict(passed=True,science_complete=dict(path=prefix+'/science-complete.json',sha256=sha(prefix+'/science-complete.json')),
        report=report,counts=dict(base['counts'],logical_predictions=34560,global_contents=30,distinct_target_visits=480),
        primary_family=6,bootstrap_draws=10000,all_draw_numpy_cuda_replay=True,metadata_and_opaque_SHA_only=True,
        parquet_schemas_verified_as_sealed_metadata=True,table_payloads_decoded=False,models_loaded=0,raw_H_payload_reads=0,
        H_pre_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,new_training=0,new_inference=0,new_scoring=0,new_statistics=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--models-only',action='store_true');parser.add_argument('--root')
    args=parser.parse_args()
    try:print(json.dumps(verify(args.root,models_only=args.models_only),ensure_ascii=False,allow_nan=False));raise SystemExit(0)
    except Exception as exc:print(json.dumps(dict(passed=False,error_type=type(exc).__name__,message=str(exc)),ensure_ascii=False));raise SystemExit(1)
