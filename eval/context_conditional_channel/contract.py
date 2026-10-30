"""CC1 immutable registration and authorized metadata-only P0 checks."""
from common import *
import inspect
import subprocess
import pyarrow.parquet as pq
from registry import build

def register():
    configure();require(not (OUT/'manifests/seal.json').exists(),'CC1 already registered')
    start=time.perf_counter();p=PQ2/'manifests/contract.json';old=read(p)
    require(sha(p)==read(p.with_name('seal.json'))['sha256'],'PQ2 contract seal')
    require(read(PQ2/'completion.json')['passed'],'PQ2 not completed')
    fixed=dict(old['fixed']);fixed.update(old['source_sha256'])
    for path,h in old['source_sha256'].items():require(sha(ROOT/path)==h,'PQ2 code changed: '+path)
    for p0 in [p,p.with_name('seal.json'),PQ2/'completion.json',PQ2/'predictions/visits.parquet',PQ2/'predictions/complete.json',NATIVE,FOLDS]:
        fixed[rel(p0)]=sha(p0)
    # No numeric fields are projected for global cohort/partition audits.
    cols=['session_id','content_id','protocol','label_id','fold','pair_id','logical_id','carrier_id','registered_epoch_proxy']
    meta=pq.read_table(NATIVE,columns=cols).to_pandas()
    cross={k:int(meta.groupby(k).fold.nunique().gt(1).sum()) for k in ['session_id','content_id','pair_id','logical_id','carrier_id','registered_epoch_proxy']}
    require(not any(cross.values()) and len(meta)==23566 and meta.session_id.nunique()==480 and meta.content_id.nunique()==30,'Frozen cohort changed')
    tasks=build(old['roles'],meta);refs=[];packages=[]
    for r in tasks['roles']:
        for name in ['source-pre','source-post','C-post','C-paired','C-group-pre','C-group-post','source-pre-flow']:
            pp=PQ2/'packages'/r['id']/(name+'.parquet');info=read(pp.with_suffix('.package.json'))
            require(info['role_id']==r['id'] and sha(pp)==info['sha256'],'Prior package identity/hash')
            fixed[rel(pp)]=info['sha256'];fixed[rel(pp.with_suffix('.package.json'))]=sha(pp.with_suffix('.package.json'))
            packages.append(dict(role_id=r['id'],name=name,path=rel(pp),sha256=info['sha256']))
        for arm in FROZEN_ARMS:
            pp=PQ2/'models/outer'/r['id']/(arm+'.pt');info=read(pp.with_suffix('.json'))
            require(sha(pp)==info['sha256'] and info['role_id']==r['id'] and info['arm']==arm,'Frozen model identity/hash')
            fixed[rel(pp)]=info['sha256'];fixed[rel(pp.with_suffix('.json'))]=sha(pp.with_suffix('.json'))
            refs.append(dict(role_id=r['id'],arm=arm,path=rel(pp),sha256=info['sha256']))
        pp=PQ2/'selection'/r['id']/'choices.json';fixed[rel(pp)]=sha(pp)
    code={rel(p0):sha(p0) for p0 in Path(__file__).parent.glob('*.py')}
    c=dict(version='CC1-v1',authorization_date='2026-10-20',authorization='User approved CC1, 1h pilot, 8h total, 6.4h conservative gate, pseudo-C pairs and sealed source-query pre offline only',
           plan_sha256=sha(PLAN),source_sha256=code,fixed=fixed,registered_unix=time.time(),**tasks,
           representations=REPS,main_representation='Z167-POS',arms=ARMS,new_arms=NEW_ARMS,frozen_arms=FROZEN_ARMS,
           seed=SEED,M_train=M_TRAIN,M_score=M_SCORE,K_contents=K_CONTENT,beta=.1,probe_t=4.,
           ridge_logical_cap=5400,main_LR_cap=540,engineering_LR_cap=100,pilot_LR_main=32,pilot_ridge_logical=248,
           pilot_activity_seconds=3600,full_activity_seconds=28800,full_conservative_gate_seconds=23040,
           H_pre_allowed=False,target_U_training_allowed=False,PCAP_allowed=False,source_pairing_training_allowed=False,
           pseudo_C_pairing_diagnostic_allowed=True,source_query_pre_only_after_seal=True,
           historical_H_already_studied=True,physical_post_input_qualified=False,
           bootstrap_draws=10000,bootstrap_seed=SEED,primary_family=6,primary_coverage=1-.05/6,
           C_cost_overall=.01,C_cost_deployment=.02,C_cost_primary_reference='Z167-POS-S',
           GPU=torch.cuda.get_device_name(0),torch=torch.__version__,python=sys.executable,dtype='float64',
           installed_LBFGS_sha256=sha(Path(inspect.getfile(torch.optim.LBFGS))),protocol_source=old.get('protocol_source'))
    write(OUT/'manifests/contract.json',c);write(OUT/'manifests/seal.json',dict(sha256=sha(OUT/'manifests/contract.json')))
    write(OUT/'manifests/role-registry.json',tasks)
    write(OUT/'manifests/frozen-reference-manifest.json',dict(endpoints=refs,packages=packages))
    write(OUT/'manifests/source-lineage.json',dict(files=fixed,PQ2_contract_sha256=sha(p),plan_sha256=sha(PLAN),old_runs_mutated=False))
    write(OUT/'manifests/permission-matrix.json',dict(P='C-paired only',G='independent same-content side-local C sets; no P residuals',source='independent sides only',
          source_query='pre after source models seal; post after generated predictions seal; labels after real predictions',H='post after all models; labels after all predictions',H_pre=False,U_training_numeric=False,function_capabilities_not_OS_sandbox=True))
    write(OUT/'manifests/cache-registry.json',dict(policy='scope + canonical numeric/weights/version/hash; no cross-capability shared residuals',expected_physical_ridge=5392,logical_cap=5400))
    write(OUT/'audits/cohort-replay.json',dict(passed=True,pairs=len(meta),visits=480,contents=30,crossfold=cross,metadata_only=True,source_tasks=120,outer_roles=60))
    progress('P0_registration_complete',seconds=time.perf_counter()-start,roles=60,source_tasks=120,gpu=c['GPU'])
