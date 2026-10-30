"""PQ2 registration: new roots, unchanged atomic mapping and restricted scopes."""
from common import *
import inspect
import subprocess
import pyarrow.parquet as pq


def run():
    configure(); require(not (OUT/'manifests/seal.json').exists(),'Already registered')
    op=OLD/'manifests/contract.json'; oc=read(op)
    require(sha(op)==read(op.with_name('seal.json'))['sha256'],'PQ1 contract seal')
    require(read(OLD/'completion.json')['passed'],'PQ1 not completed')
    fixed=dict(oc['fixed']); fixed.update(oc['source_sha256'])
    fixed.update({rel(p):sha(p) for p in [op,op.with_name('seal.json'),OLD/'completion.json',OLD/'predictions/visits.parquet',OLD/'predictions/complete.json',OLD/'audits/event-subsequence.json',OLD/'audits/native-relations.json',OLD/'audits/codec-roundtrip.json']})
    refs=[]
    for r in oc['roles']:
        for kind in ['P','G']:
            p=OLD/'mappings'/r['id']/(kind+'.pt'); info=read(p.with_suffix('.json'))
            require(sha(p)==info['sha256'] and info['role_id']==r['id'] and info['kind']==kind,'Mapper identity')
            require(info['optimizer']['gradient_max']<=1e-8,'Prior mapper acceptance')
            fixed[rel(p)]=info['sha256']; fixed[rel(p.with_suffix('.json'))]=sha(p.with_suffix('.json'))
        for name in ['source-pre','source-post','C-post','C-paired','C-group-pre','C-group-post','source-pre-flow']:
            p=OLD/'packages'/r['id']/(name+'.parquet'); info=read(p.with_suffix('.package.json'))
            require(info['sha256']==sha(p) and info['role_id']==r['id'],'Prior permitted package')
            fixed[rel(p)]=info['sha256']; fixed[rel(p.with_suffix('.package.json'))]=sha(p.with_suffix('.package.json'))
        for arm in ['H96-P-small','H107-S','Q131-P-small']:
            p=(ROOT/'outputs/strongpost-training-intervention-20261009/run-01/models'/r['id']/'P-small.pt') if arm=='H96-P-small' else OLD/'models/outer'/r['id']/(arm+'.pt')
            info=read(p.with_suffix('.json')); require(sha(p)==info['sha256'],'Frozen reference checksum')
            fixed[rel(p)]=info['sha256']; fixed[rel(p.with_suffix('.json'))]=sha(p.with_suffix('.json'))
            refs.append(dict(role_id=r['id'],arm=arm,path=rel(p),sha256=info['sha256']))
    for path,expected in fixed.items(): require(sha(ROOT/path)==expected,'Frozen source mismatch: '+path)
    meta=pq.read_table(NATIVE,columns=['session_id','content_id','protocol','fold','pair_id','logical_id','carrier_id','registered_epoch_proxy']).to_pandas()
    overlap={k:int(meta.groupby(k).fold.nunique().gt(1).sum()) for k in ['session_id','content_id','pair_id','logical_id','carrier_id','registered_epoch_proxy']}
    require(not any(overlap.values()) and len(meta)==23566 and meta.session_id.nunique()==480 and meta.content_id.nunique()==30,'Cohort changed')
    state=subprocess.run(['git','-c','safe.directory='+str(ROOT).replace('\\','/'),'status','--short'],cwd=ROOT,capture_output=True,text=True)
    code={rel(p):sha(p) for p in Path(__file__).parent.rglob('*.py')}
    c=dict(version='PQ2-v1',authorization='2026-10-19 user authorized implementation according to PQ2 plan; source-only engineering/budget gates before full matrix',
       plan_sha256=sha(PLAN),registered_unix=time.time(),roles=oc['roles'],fixed=fixed,source_sha256=code,
       representations=REPS,arms=ARMS,classifier_cap=1440,outer_cap=480,loco_ridge_cap=1920,
       final_mapper_fits=0,reused_final_mappers=120,engineering_replay_fit_cap=40,
       pilot_role_ids=oc['pilot_role_ids'],pilot_activity_seconds=3600,full_activity_seconds=28800,full_conservative_gate_seconds=23040,
       GPU=torch.cuda.get_device_name(0),torch=torch.__version__,python=sys.executable,dtype='float64',
       installed_LBFGS_sha256=sha(Path(inspect.getfile(torch.optim.LBFGS))),
       PCAP_allowed=False,H_pre_allowed=False,target_U_training_allowed=False,member_changes_allowed=False,
       beta=.1,t_candidates=TS,protocol_numeric_input=False,physical_post_input_qualified=False,
       historical_H_already_studied=True,bootstrap_seed=20261019,bootstrap_draws=10000,
       protocol_source=oc['protocol_source'])
    write(OUT/'manifests/contract.json',c); write(OUT/'manifests/seal.json',dict(sha256=sha(OUT/'manifests/contract.json')))
    write(OUT/'manifests/lineage.json',dict(files=fixed,PQ1_contract_sha256=sha(op),git_status=state.stdout,git_error=state.stderr))
    write(OUT/'manifests/compatibility.json',dict(passed=True,roles=60,reused_final_mappers=120,old_code_unchanged=True,old_LOCO_scores_not_common_truth=True))
    write(OUT/'manifests/frozen-reference-manifest.json',dict(endpoints=refs,predictions=rel(OLD/'predictions/visits.parquet')))
    write(OUT/'manifests/permission-matrix.json',dict(source='independent sides',P='C exact',G='C content-anonymous',
        diagnostic='C-only prediction seal before truth; no results used for selection',U='no training numeric access',H='post after all models; labels after all predictions',H_pre=False))
    write(OUT/'audits/cohort-replay.json',dict(pairs=len(meta),visits=480,contents=30,crossfold=overlap,metadata_only=True))
    write(OUT/'feature-schema.json',dict(representations=REPS,features=FEATURES,quantiles=[.1,.25,.5,.75,.9,1.],
        positive_support='raw integer >0 per feature/side',empty_support_placeholder=0,zero_mass='first bin in each H96 block',order='H96,T11,Q60',columns=COLS))
    textfile(DOC/'experiment-contract.md','# PQ2实验契约\n\n实施依据：`plan/PQ2-positive-support-joint-representation-implementation-plan-20261019.md`。\n\n四部署、480访问、30内容、60角色。两个167维表示；8个新臂，3个冻结参照。1440个分类拟合、1920个C-only LOCO Ridge；120个最终映射只读复用。源内选择和工程先导不读实际H/U；全部模型后预测、全部预测后评分。历史H已有多次分析，不称外部盲测。\n\n正支撑分位数排除特定零阈值归零机制，不保证分类或概率收益。原PQ1代码和结果保持不变。\n')
    progress('P0_contract_complete',roles=60,mappers=120,gpu=c['GPU'])
