"""Register only explicit completed-parent metadata; no data tensors in P0."""
from common import *


def register():
    if (OUT/'manifests/seal.json').exists(): return contract()
    require(not (OUT/'manifests/contract.json').exists(),'Unsealed MPD1 contract requires inspection')
    parent=parent_contract(); fixed={}; authorities=[]
    def add(p,digest=None,authority='completed PTP1 metadata',verify=True):
        p=Path(p); key=rel(p); digest=sha(p) if digest is None else digest
        require(key not in fixed or fixed[key]==digest,'Conflicting parent authority: '+key)
        if verify: checked(p,digest,authority)
        if key not in fixed: authorities.append(dict(path=key,sha256=digest,authority=authority,payload_verified=verify))
        fixed[key]=digest
    def inherited(p):
        key=rel(p); require(key in parent['fixed'],'Input absent from PTP1 authenticated inventory')
        add(p,parent['fixed'][key],authority='PTP1 frozen input registry',verify=Path(p).suffix.lower() not in {'.pt','.parquet'})
    completion=read(PTP/'completion.json'); require(completion['passed'] and completion['roles']==60,'PTP1 not completed')
    add(PTP/'completion.json'); add(ROOT/completion['report'],completion['report_sha256'],'PTP1 sealed report')
    add(PTP/'manifests/contract.json',read(PTP/'manifests/seal.json')['sha256'],'PTP1 contract seal')
    add(PTP/'manifests/seal.json'); add(PTP/'verification.json')
    verification=read(PTP/'verification.json'); require(verification['passed'],'PTP1 independent verification missing')
    active=read(PTP/'manifests/execution-code-active.json')
    add(PTP/'manifests/execution-code-active.json'); add(ROOT/active['path'],active['sha256'],'PTP1 active source seal')
    for k,v in read(ROOT/active['path'])['files'].items(): add(ROOT/k,v,'PTP1 frozen execution source')
    roles=parent['roles']; source=parent['source_tasks']
    require(len(roles)==60 and len(source)==120,'Parent role counts')
    for r in roles+source:
        assert_role(r)
        p=PTP/'prepared'/r['id']/'complete.json'; m=read(p)
        require(m['passed'] and m['role_id']==r['id'] and m['task_kind']==r['kind'],'Prepared completion identity')
        add(p)
        for k,v in m['files'].items(): add(ROOT/k,v,'completed PTP1 prepared bundle',verify=not k.endswith('.pt'))
        names=['source-post','C-post']+(['source-pre'] if r['kind']=='outer' else ['source-query-post'])
        for name in names:
            p=CC1/'packages'/r['id']/(name+'.parquet'); inherited(p.with_suffix('.package.json')); inherited(p)
    for marker,kind in [(PTP/'models/complete.json','models'),(PTP/'predictions/complete.json','predictions')]:
        add(marker,verification['verified_seal_hashes'][kind],'PTP1 independent verified global seal')
        m=read(marker); require(m['passed'],'Parent global seal not accepted')
        for k,v in m['files'].items(): add(ROOT/k,v,'PTP1 verified global producer',verify=not k.endswith(('.pt','.parquet')))
    for marker in [PTP/'selection/complete.json',PTP/'selection/candidates/complete.json']:
        add(marker); m=read(marker); require(m['passed'],'Parent source selection incomplete')
        for k,v in m['files'].items(): add(ROOT/k,v,'PTP1 completed source selection',verify=not k.endswith(('.pt','.parquet')))
    for r in roles:
        for kind in ['P','G']:
            e=parent['full_views'][r['id']][kind]; inherited(ROOT/e['metadata_path']); inherited(ROOT/e['path'])
        for name in ['H-post','H-label']:
            p=PQ2/'packages'/r['id']/(name+'.parquet'); inherited(p.with_suffix('.package.json')); inherited(p)
    # Do not register any pool tensor, pre-flow packet table, or actual H-pre.
    require(not any(k.endswith('/pool.pt') or k.endswith('/H-pre.parquet') or 'source-pre-flow.parquet' in k for k in fixed),'Forbidden numeric asset in MPD1 inventory')
    cfg=dict(experiment='MPD1',version='MPD1-v1',authorization='User approved implementation according to MPD1 plan; pilot1h,total8h,forecast6.4h; continue after engineering/budget acceptance',
             plan_sha256=sha(PLAN),parent_completion_sha256=sha(PTP/'completion.json'),parent_contract_sha256=sha(PTP/'manifests/contract.json'),
             roles=roles,source_tasks=source,arms=ARMS,core_arms=CORE_ARMS,primary_pairs=PRIMARY_PAIRS,primary_candidate='P-CONTENT',
             fixed=fixed,M=8,dimension=167,dtype='float64',prior=1/6,main_bandwidth=1.,sensitivity_bandwidths=[.5,2.],
             rand_seeds=RAND_SEEDS,rff_seeds=RFF_SEEDS,rff_D=[64,256,1024],bootstrap_seed=20261024,bootstrap_draws=10000,
             primary_coverage=1-.05/6,C_cost_overall=.01,C_cost_deployment=.02,
             pilot_seconds=3600,hard_seconds=28800,conservative_seconds=23040,
             pilot_role_ids=[r['id'] for r in roles if r['outer']==0 and r['group']=='G0'],
             rff_source_ids=[r['id'] for r in source if r['outer']==0 and r['inner_index']==0],
             H_pre_allowed=False,target_U_training_allowed=False,PCAP_allowed=False,new_training=0,new_generator_calls=0,
             historical_H_already_studied=True,historical_audit_gaps_retained=True,
             python=sys.executable,torch=torch.__version__,GPU=torch.cuda.get_device_name(0))
    require(len(cfg['pilot_role_ids'])==4 and len(cfg['rff_source_ids'])==12,'Fixed pilot/source subset counts')
    write(OUT/'manifests/parent-inventory.json',dict(passed=True,registered_inputs=len(fixed),authorities=authorities,numeric_columns_read=False,historical_audit_gaps_retained=True))
    write(OUT/'manifests/contract.json',cfg); write(OUT/'manifests/seal.json',dict(sha256=sha(OUT/'manifests/contract.json')))
    write(OUT/'budget-policy.json',dict(pilot_seconds=3600,hard_seconds=28800,conservative_seconds=23040,user_authorized=True))
    write(OUT/'manifests/role-registry.json',dict(roles=roles,source_tasks=source))
    progress('P0_registered',roles=60,assets=len(fixed),source_scopes=12,new_training=0)
    return cfg
