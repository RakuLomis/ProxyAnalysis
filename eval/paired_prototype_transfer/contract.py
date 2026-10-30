"""PTP1 bounded P0 metadata inventory; old producers remain read-only."""
from common import *
import shutil


def register():
    configure()
    marker=OUT/'manifests/seal.json'
    if marker.exists():return contract()
    require(not (OUT/'manifests/contract.json').exists(),'Unsealed contract requires inspection')
    fixed={};authorities=[]
    def add(p,expected=None,source='completed producer metadata',verify=True):
        p=Path(p);key=rel(p)
        digest=sha(p) if expected is None else expected
        if verify:checked(p,digest,'P0 '+source)
        require(key not in fixed or fixed[key]==digest,'Conflicting asset hash')
        if key not in fixed:authorities.append(dict(path=key,sha256=digest,authority=source,payload_verified=verify))
        fixed[key]=digest;return digest
    ccpath=CC1/'manifests/contract.json';add(ccpath,read(ccpath.with_name('seal.json'))['sha256'],'CC1 contract seal')
    add(ccpath.with_name('seal.json'));cc=read(ccpath)
    pqpath=PQ2/'manifests/contract.json';add(pqpath,read(pqpath.with_name('seal.json'))['sha256'],'PQ2 contract seal')
    add(pqpath.with_name('seal.json'));pq=read(pqpath)
    cmpath=CMA1/'manifests/contract.json';add(cmpath,read(cmpath.with_name('seal.json'))['sha256'],'CMA1 contract seal')
    add(cmpath.with_name('seal.json'));cm=read(cmpath)
    require(cm['old_CC1_contract_sha256']==fixed[rel(ccpath)],'CMA1 independent CC1 contract authentication')
    for old in [CC1,PQ2,CMAFULL]:
        m=read(old/'completion.json');require(m['passed'],'Historical experiment incomplete');add(old/'completion.json')
        rp=m.get('report')
        if rp:add(ROOT/rp,m['report_sha256'],'historical completion report')
    roles=[dict(r) for r in cm['roles']];source=[dict(r) for r in cm['source_tasks']]
    require(len(roles)==60 and len(source)==120,'Task registry counts')
    oldby={r['id']:r for r in cc['roles']+cc['source_tasks']}
    for r in roles+source:
        assert_role(r)
        for key in ['target','sources','train_contents','C_contents','U_contents','validation_contents','missing']:
            require(r[key]==oldby[r['id']][key],'Task registry changed '+key)
        require(len(r['C_folds'])==4,'Frozen fourfold missing')
    sourcecode={}
    for name in ['center.py','context.py','feasible_connection.py','residual_pool.py','sampler.py','representation.py','gpu_representation.py','numeric.py']:
        p=ROOT/'eval/context_conditional_channel'/name;k=rel(p)
        add(p,cc['source_sha256'][k],'original CC1 source seal');sourcecode[k]=fixed[k]
    b=ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py'
    add(b,cc['fixed'][rel(b)],'original CC1 frozen numerical backend')
    packages={}
    for r in roles+source:
        names=['source-post','C-post']
        names+=(['source-pre','source-pre-flow'] if r['kind']=='outer' else ['source-query-post','source-query-label'])
        packages[r['id']]={}
        for name in names:
            p=CC1/'packages'/r['id']/(name+'.parquet');side=p.with_suffix('.package.json');m=read(side)
            require(m['role_id']==r['id'] and m['kind']==name,'Historical package scope')
            add(side);add(p,m['sha256'],'completed CC1 scoped package',verify=False)
            packages[r['id']][name]=dict(path=rel(p),sha256=m['sha256'],rows=m['rows'])
    # Numeric field projection in P0 is prohibited. These are opaque metadata only.
    models={};views={};kernels={}
    for r in roles:
        rid=r['id'];models[rid]={};views[rid]={};kernels[rid]={}
        choice=PQ2/'selection'/rid/'choices.json';add(choice,source='PQ2 frozen parameter source')
        t=float(read(choice)['choices']['Z167-POS']['t']);require(t in {0.,.25,1.,4.},'Historical t grid')
        r['ptp_t']=t
        for arm,p in [('S',PQ2/'models/outer'/rid/'Z167-POS-S.pt'),('L-P',CC1/'models/outer'/rid/'CC-P-V.pt')]:
            m=read(p.with_suffix('.json'));log=m['optimizer']
            require(log['accepted'] and log['dimensions']==167 and log['max_gradient']<=1e-5 and log['objective_replay_error']<1e-10 and log['gradient_replay_error']<1e-10,'Historical LR acceptance')
            require(m['role_id']==rid and float(m['t'])==t,'Historical LR role/t identity')
            add(p.with_suffix('.json'));add(p,m['sha256'],'completed certified classifier',verify=False)
            models[rid][arm]=dict(path=rel(p),sha256=m['sha256'],t=t)
        for kind in ['P','G']:
            method='CC-'+kind+'-V';p=CC1/'views'/rid/(method+'.parquet');m=read(p.with_suffix('.json'))
            require(m['task_id']==rid and m['method']==method and m['M']==8 and m['rows']==2304 and m['purpose']=='classification-train','Full source M8 view identity')
            add(p.with_suffix('.json'));add(p,m['sha256'],'original CC1 M8 source views',verify=False)
            views[rid][kind]=dict(path=rel(p),sha256=m['sha256'],metadata_path=rel(p.with_suffix('.json')))
            kernels[rid][kind]={}
            p=CC1/'kernels'/rid/kind/'pool.pt';mp=p.parent/'complete.json';m=read(mp)
            require(m['passed'] and m['task_id']==rid and m['kind']==kind and rel(p) in m['files'],'Full-C completion identity')
            add(mp);add(p,m['files'][rel(p)],'CC1 full-C completed kernel',verify=False)
            sm=read(p.with_suffix('.json'));add(p.with_suffix('.json'))
            require(sm['sha256']==m['files'][rel(p)] and sm['input_sha256']==m['input_sha256'],'Full-C pool metadata agreement')
            kernels[rid][kind]['full']=dict(path=rel(p),sha256=m['files'][rel(p)],input_sha256=m['input_sha256'],kind=kind,task_id=rid,
                train_tokens=sorted(token('pq-content:',v) for v in r['C_contents']),held_tokens=[],metadata_path=rel(p.with_suffix('.json')),metadata_sha256=fixed[rel(p.with_suffix('.json'))],authority_path=rel(mp))
        # Follow completed CMA1 marker file maps; do not discover tensors by glob.
        candidates=[CMAFULL/'C-oof'/rid/'complete.json',CMA1/'C-oof'/rid/'complete.json']
        present=[p for p in candidates if p.exists()];require(present,'No certified C-fold marker')
        mp=present[0];m=read(mp)
        require(m['passed'] and m['task_id']==rid and m['C_folds']==r['C_folds'],'C-fold marker identity')
        require(m['frozen_code_sha256']=={k:sourcecode[k] for k in m['frozen_code_sha256']},'C-fold frozen algorithm agreement')
        add(mp,source='CMA1 completed C-oof producer marker; historical audit limitations retained')
        for f in r['C_folds']:
            for kind in ['P','G']:
                suffix='/'+kind+'/fold-'+str(f['index'])+'/kernel/pool.pt'
                matches=[k for k in m['files'] if k.endswith(suffix)];require(len(matches)==1,'Unique fold pool in completed producer')
                p=ROOT/matches[0];side=p.with_suffix('.json');sk=rel(side)
                require(sk in m['files'],'Pool sidecar absent from producer completion')
                add(side,m['files'][sk],'CMA1 completed pool sidecar')
                pm=read(side);require(pm['sha256']==m['files'][rel(p)] and pm['kind']==kind,'Fold pool sidecar agreement')
                add(p,pm['sha256'],'CMA1 original unadjusted C-fold kernel',verify=False)
                kernels[rid][kind][str(f['index'])]=dict(path=rel(p),sha256=pm['sha256'],input_sha256=pm['input_sha256'],kind=kind,task_id=rid,
                    train_tokens=f['train_tokens'],held_tokens=f['held_tokens'],metadata_path=sk,metadata_sha256=m['files'][sk],authority_path=rel(mp))
        for name in ['H-post','H-label']:
            p=PQ2/'packages'/rid/(name+'.parquet');side=p.with_suffix('.package.json');m=read(side)
            require(m['role_id']==rid and m['kind']==name and m['rows']==24,'H package metadata')
            add(side);add(p,m['sha256'],'PQ2 H projection after barrier only',verify=False)
    for old in [PQ2,CC1]:
        p=old/'predictions/visits.parquet';mp=old/'predictions/complete.json';m=read(mp);add(mp)
        expected=m.get('sha256') or m.get('files',{}).get(rel(p))
        require(expected is not None,'Historical prediction file authority')
        add(p,expected,'completed historical predictions',verify=False)
    cfg=dict(version='PTP1-v1',authorization='User approved P0/P1 and full continuation on engineering permissions/budget acceptance; 1h pilot,8h cumulative,6.4h conservative',
        plan_sha256=sha(PLAN),roles=roles,source_tasks=source,fixed=fixed,fixed_source_sha256=sourcecode,
        packages=packages,historical_models=models,full_views=views,kernel_assets=kernels,
        arms=ARMS,primary_candidate='P-Proto-Cal',primary_references=['S','Post-Proto-Cal','RawPre-Proto-Cal','G-Proto-Cal','P-Proto-0'],
        gamma_candidates=GAMMAS,gamma_tie_tolerance=1e-12,gamma_tie_policy='larger',M=8,seed=20261019,
        bootstrap_draws=10000,bootstrap_seed=20261024,primary_coverage=.99,C_cost_overall=.01,C_cost_deployment=.02,
        pilot_activity_seconds=3600,full_activity_seconds=28800,conservative_gate_seconds=23040,
        pilot_role_ids=[r['id'] for r in roles if r['outer']==0 and r['group']=='G0'],
        pilot_source_ids=[r['id'] for r in source if r['outer']==0 and r['group']=='G0' and r['inner_index']==0],
        dtype='float64',H_pre_allowed=False,target_U_training_allowed=False,source_query_pre_allowed=False,
        historical_H_already_studied=True,PCAP_allowed=False,python=sys.executable,torch=torch.__version__,GPU=torch.cuda.get_device_name(0))
    write(OUT/'manifests/asset-inventory.json',dict(passed=True,authorities=authorities,registered_inputs=len(fixed),fold_pools=480,full_pools=120,
        scope='No historical tensors or numeric training/query columns loaded in P0',historical_audit_gaps_retained=True))
    write(OUT/'manifests/contract.json',cfg);write(marker,dict(sha256=sha(OUT/'manifests/contract.json')))
    write(OUT/'budget-policy.json',dict(pilot_seconds=3600,hard_seconds=28800,conservative_seconds=23040,user_authorized=True))
    write(OUT/'manifests/role-registry.json',dict(roles=roles,source_tasks=source))
    progress('P0_registered',roles=60,source_tasks=120,assets=len(fixed))
    return cfg


def freeze_code(allow_engineering_revision=False):
    p=OUT/'manifests/execution-code.json'
    files={rel(f):sha(f) for f in CODE.glob('*.py')}
    if p.exists():
        old=read(p)
        active=OUT/'manifests/execution-code-active.json'
        if active.exists():
            info=read(active);p=ROOT/info['path'];checked(p,info['sha256'],'active source revision');old=read(p)
        if old['files']==files:return
        require(allow_engineering_revision,'Execution source changed after seal')
        changed=[k for k in set(files)|set(old['files']) if files.get(k)!=old['files'].get(k)]
        require(set(changed)<={rel(CODE/v) for v in ['common.py','contract.py','run.py','workflow.py','prototypes.py']},'Unregistered engineering revision scope')
        new=OUT/'manifests'/('execution-code-engineering-'+str(time.time_ns())+'.json')
        snapshot=OUT/'source-snapshot'/new.stem
        for f in CODE.glob('*.py'):
            target=writable(snapshot/f.name);shutil.copyfile(f,target)
        obj=dict(files=files,contract_sha256=sha(OUT/'manifests/contract.json'),parent_path=rel(p),parent_sha256=sha(p),changed=changed,
                 reason='CUDA64 reductions/shared cache and scalar pandas validation interface; explicit source handoff',
                 science_data_models_losses_thresholds_unchanged=True,prior_P0_synthetic_compatible=True)
        write(new,obj);write(active,dict(path=rel(new),sha256=sha(new)))
        return
    for f in CODE.glob('*.py'):
        target=writable(OUT/'source-snapshot'/f.name);shutil.copyfile(f,target)
        require(sha(target)==files[rel(f)],'Execution source snapshot replay')
    write(p,dict(files=files,contract_sha256=sha(OUT/'manifests/contract.json')))
