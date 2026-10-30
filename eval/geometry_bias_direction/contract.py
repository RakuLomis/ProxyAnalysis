"""GBD1 read-only completed-producer registration and explicit authorization."""
from common import *


def register():
    if (OUT/'manifests/seal.json').exists(): return contract()
    fixed={}; authorities=[]
    def add(p,digest=None,authority='completed producer metadata',verify=True):
        p=Path(p); key=rel(p); digest=sha(p) if digest is None else digest
        require(key not in fixed or fixed[key]==digest,'GBD1 conflicting input authority')
        if verify: checked(p,digest,authority)
        if key not in fixed: authorities.append(dict(path=key,sha256=digest,authority=authority,verified=verify))
        fixed[key]=digest
    for parent in [MPD,PTP]:
        completion=read(parent/'completion.json'); require(completion['passed'],'Parent run incomplete')
        add(parent/'completion.json'); add(ROOT/completion['report'],completion['report_sha256'],'parent sealed report')
        add(parent/'verification/complete.json' if parent==MPD else parent/'verification.json')
        active=parent/'manifests/execution-code-active.json'; a=read(active)
        add(active); add(ROOT/a['path'],a['sha256'],'parent active source seal')
        for k,v in read(ROOT/a['path'])['files'].items(): add(ROOT/k,v,'parent frozen execution source')
        c=parent/'manifests/contract.json'; add(c,read(c.with_name('seal.json'))['sha256'],'parent contract seal'); add(c.with_name('seal.json'))
    pt=parent_contract(); mc=read(MPD/'manifests/contract.json')
    require(mc['roles']==pt['roles'],'MPD1/PTP1 role definitions diverged')
    roles=pt['roles']; require(len(roles)==60,'Sixty roles')
    verification=read(MPD/'verification/complete.json')
    marker=MPD/'supports/complete.json'; add(marker,verification['seal_hashes'][rel(marker)],'MPD1 independently verified support seal')
    support=read(marker); require(support['passed'] and support['roles']==60,'Complete MPD1 supports')
    for key,digest in support['files'].items(): add(ROOT/key,digest,'MPD1 support receipt files',verify=key.endswith('.json'))
    for r in roles:
        marker=MPD/'materials'/r['id']/'complete.json'; require(rel(marker) in fixed,'MPD1 role marker absent from completed support producer')
        checked(marker,fixed[rel(marker)],'MPD1 material marker'); m=read(marker)
        require(m['passed'] and m['role_id']==r['id'] and m['task_kind']=='outer','MPD1 material identity')
        for key,digest in m['files'].items(): add(ROOT/key,digest,'MPD1 completed material bundle',verify=not key.endswith(('.pt','.parquet')))
    pv=read(PTP/'verification.json'); marker=PTP/'models/complete.json'
    add(marker,pv['verified_seal_hashes']['models'],'PTP1 verified models completion')
    for key,digest in read(marker)['files'].items(): add(ROOT/key,digest,'PTP1 completed classifier',verify=not key.endswith('.pt'))
    for key in ['eval/context_conditional_channel/numeric.py','eval/role_asymmetric_transfer_v1/solver_v4.py']:
        require(key in pt['fixed'],'Certified original NR2 backend absent')
        add(ROOT/key,pt['fixed'][key],'PTP1 certified original NR2 source')
    # Read-only H capabilities; payload hashes are only consumed after own global barriers.
    for r in roles:
        for kind in ['H-post','H-label']:
            p=PQ2/'packages'/r['id']/(kind+'.parquet')
            for item in [p.with_suffix('.package.json'),p]:
                key=rel(item); require(key in pt['fixed'],'Historical H package authority missing')
                add(item,pt['fixed'][key],'PTP1 historical H projection',verify=item.suffix=='.json')
    pred=MPD/'predictions/complete.json'; add(pred,verification['seal_hashes'][rel(pred)],'MPD1 verified prediction seal')
    for key,digest in read(pred)['files'].items(): add(ROOT/key,digest,'MPD1 fixed prediction references',verify=not key.endswith('.parquet'))
    require(not any(k.endswith('/pool.pt') or 'H-pre.parquet' in k for k in fixed),'Forbidden numeric inventory')
    cfg=dict(experiment='GBD1',version='GBD1-v1',authorization='User approved P0/P1 and full continuation on engineering/permissions/budget acceptance; pilot1h,total8h,forecast6.4h',
        plan_sha256=sha(PLAN),roles=roles,fixed=fixed,arms=ARMS,contrast_families=CONTRAST_FAMILIES,
        candidate='P-ONE-E-B5',dimension=167,M=8,bootstrap_draws=10000,bootstrap_seed=20261024,
        mechanism_coverage=1-.05/6,business_coverage=1-.05/3,
        pilot_seconds=3600,hard_seconds=28800,conservative_seconds=23040,
        pilot_role_ids=[r['id'] for r in roles if r['outer']==0 and r['group']=='G0'],
        lowdim_policy=dict(accepted_updates=128,function_evaluations=2000,line_candidates=25,Armijo=1e-4,damping=[0,1e-12,1e-10,1e-8,1e-6],gradient_gate=1e-5),
        full_policy=dict(lbfgs_phase=1024,newton=32,max_iter=4000,max_eval=20000,gradient_gate=1e-5),
        C_cost_overall=.01,C_cost_deployment=.02,order_tolerance_relative=1e-6,
        H_pre_allowed=False,target_U_training_allowed=False,source_query_pre_allowed=False,new_generation=0,
        formal_new_fits=1020,formal_logical_endpoints=1920,formal_predictions=46080,historical_H_already_studied=True,
        historical_audit_gaps_retained=True,python=sys.executable,torch=torch.__version__,GPU=torch.cuda.get_device_name(0))
    require(len(ARMS)==32 and len(cfg['pilot_role_ids'])==4,'Frozen GBD1 counts')
    write(OUT/'manifests/parent-inventory.json',dict(passed=True,inputs=len(fixed),authorities=authorities,numeric_columns_read=False))
    write(OUT/'manifests/contract.json',cfg); write(OUT/'manifests/seal.json',dict(sha256=sha(OUT/'manifests/contract.json')))
    write(OUT/'budget-policy.json',dict(pilot_seconds=3600,hard_seconds=28800,conservative_seconds=23040,user_authorized=True))
    progress('P0_registered',roles=60,inputs=len(fixed),arms=32)
    return cfg
