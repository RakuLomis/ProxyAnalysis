"""Register only enumerated completed-run inputs, without decoding H numerics."""
from common import *
import inspect
import shutil

def register():
    configure()
    path=OUT/'manifests/contract.json'
    require(not path.exists(),'Contract already registered')
    started=time.perf_counter()
    old=read(PQ2/'manifests/contract.json')
    require(sha(PQ2/'manifests/contract.json')==read(PQ2/'manifests/seal.json')['sha256'],'PQ2 contract chain')
    require(read(PQ2/'completion.json')['passed'] and read(PQ2/'models/complete.json')['passed'],'PQ2 incomplete')
    cc=read(CC1/'manifests/contract.json')
    ccseal=read(CC1/'manifests/seal.json')
    require(sha(CC1/'manifests/contract.json')==ccseal['sha256'],'CC1 independent source index')
    roles=old['roles']; require(len(roles)==60 and len({r['id'] for r in roles})==60,'60 unique roles')
    fixed={}; authority=[]; legacy=[]
    def add(p,expected=None,source='completed PQ2 producer sidecar'):
        p=Path(p); digest=sha(p)
        if expected is not None: require(digest==expected,'Frozen input changed: '+rel(p))
        key=rel(p)
        if key in cc['fixed']:
            require(digest==cc['fixed'][key],'Independent CC1 input seal mismatch')
            source='PQ2 completed producer and CC1 independent frozen input index'
        if key not in fixed:
            fixed[key]=digest; authority.append(dict(path=key,sha256=digest,authority=source))
    for p in [PQ2/'manifests/contract.json',PQ2/'manifests/seal.json',PQ2/'completion.json',
              PQ2/'models/complete.json',PQ2/'predictions/complete.json',
              PQ2/'predictions/visits.parquet',CC1/'manifests/contract.json',CC1/'manifests/seal.json']:
        add(p)
    require(sha(PQ2/'predictions/visits.parquet')==read(PQ2/'predictions/complete.json')['sha256'],'Historical predictions seal')
    for key,expected in old['source_sha256'].items(): add(ROOT/key,expected,'PQ2 original source seal')
    backend=ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py'
    add(backend,old['fixed'][rel(backend)],'PQ2 frozen numerical backend')
    tcounts={}
    for r in roles:
        assert_role(r)
        choice=PQ2/'selection'/r['id']/'choices.json'
        add(choice)
        t=float(read(choice)['choices']['Z167-POS']['t'])
        require(t in (0.,.25,1.,4.),'Role t candidate')
        tcounts[str(t)]=tcounts.get(str(t),0)+1
        for name in ['source-post','C-post','C-paired','C-group-pre','C-group-post','inner-query-0','inner-query-1','H-post','H-label']:
            p=PQ2/'packages'/r['id']/(name+'.parquet'); side=p.with_suffix('.package.json')
            info=read(side)
            require(info['role_id']==r['id'] and info['kind']==name,'Historical package metadata identity')
            add(side); add(p,info['sha256'])
            if name.startswith('H-'): require(info['rows']==24,'H package size metadata')
        for scope in ['outer','i0','i1']:
            p=(PQ2/'models/outer'/r['id']/'Z167-POS-S.pt' if scope=='outer' else
               PQ2/'models/selection'/r['id']/f'Z167-POS-i{scope[1]}-t{t:g}.pt')
            info=read(p.with_suffix('.json')); log=info['optimizer']
            require(info['role_id']==r['id'] and float(info['t'])==t,'Historical S identity/t')
            require(log['accepted'] and log['dimensions']==167 and log['max_gradient']<=1e-5 and
                    log['objective_replay_error']<1e-10 and log['gradient_replay_error']<1e-10,'Historical S acceptance')
            add(p.with_suffix('.json')); add(p,info['sha256'])
            legacy.append(dict(role_id=r['id'],scope=scope,path=rel(p),sha256=info['sha256'],t=t))
    require(tcounts=={'4.0':56,'1.0':4},'Frozen t distribution changed')
    for directory in ['manifests','packages','materials','geometry','models','selection','predictions','scores',
                      'stages','failures','access-logs','pilot','diagnostics','source-snapshot']:
        writable(OUT/directory/'.directory').parent.mkdir(parents=True,exist_ok=True)
    code={rel(p):sha(p) for p in Path(__file__).parent.glob('*.py')}
    for source in Path(__file__).parent.glob('*.py'):
        target=OUT/'source-snapshot'/source.name
        require(not target.exists(),'Source snapshot already exists')
        shutil.copyfile(source,target)
        require(sha(target)==code[rel(source)],'Source snapshot copy mismatch')
    c=dict(version='PCGR1-v1',authorization='2026-10-24 user authorized implementation and automatic engineering repair/budget adjustment without changing scientific settings',
        plan_sha256=sha(PLAN),roles=roles,fixed=fixed,source_sha256=code,legacy_S=legacy,
        arms=ARMS,geometry_arms=GEO_ARMS,lambda2_candidates=LAMBDAS,
        primary_candidate='Pair-Cov-Reg',primary_references=['S','Iso-Reg','PostRep-Reg','Group-Cov-Reg','Pair-M2-Reg'],
        secondary_candidate='Pair-M2-Reg',secondary_references=['S','Iso-Reg','PostRep-Reg','Group-M2-Reg'],
        primary_family=5,primary_coverage=.99,secondary_family=4,secondary_coverage=.9875,
        bootstrap_seed=20261024,bootstrap_draws=10000,constant_scale_threshold=1e-12,
        matrix_zero_trace_threshold=1e-12,geometry_relative_tolerance=1e-10,
        gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10,
        lbfgs_updates=1024,newton_updates=32,max_iter=4000,max_eval=20000,
        C_cost_overall=.01,C_cost_deployment=.02,C_cost_reference='S',
        pilot_role_ids=[r['id'] for r in roles if r['outer']==0 and r['group']=='G0'],
        pilot_primary_fits=60,pilot_repeated_fits=8,main_positive_fit_cap=3960,
        physical_fit_cap=3980,PCAP_allowed=False,H_pre_allowed=False,target_U_training_allowed=False,
        historical_H_already_studied=True,source_query_pre_allowed=False,
        GPU=torch.cuda.get_device_name(0),torch=torch.__version__,python=sys.executable,
        installed_LBFGS_sha256=sha(Path(inspect.getfile(torch.optim.LBFGS))),t_distribution=tcounts)
    write(path,c); write(path.with_name('seal.json'),dict(sha256=sha(path)))
    write(OUT/'manifests/inventory.json',dict(passed=True,roles=60,historical_S=180,
          inputs=len(fixed),authorities=authority,H_numeric_decodes=0,registration_seconds=time.perf_counter()-started))
    write(OUT/'budget-policy.json',dict(hard_seconds=14400,conservative_seconds=11520,
          engineering_seconds=1800,autonomous_max_seconds=43200,
          user_authorized_time_extensions=True,revisions=[]))
    write(OUT/'cost-ledger.json',dict(activity_seconds=time.perf_counter()-started,
          stages=[dict(stage='P0_registration',seconds=time.perf_counter()-started,status='complete')]))
    progress('P0_registered',roles=60,inputs=len(fixed),legacy_S=180)
    return c

if __name__=='__main__': register()
