"""TD1 immutable authorization and metadata-only P0 provenance replay."""
from common import *
import shutil
import subprocess

META = ['visit_token','content_id','protocol','label_id']

def register():
    configure(); require(not (OUT/'manifests/seal.json').exists(),'TD1 already registered')
    began=time.perf_counter(); c=read(OLD/'manifests/contract.json')
    require(sha(OLD/'manifests/contract.json')==read(OLD/'manifests/seal.json')['sha256'],'CC1 contract hash changed')
    require(read(OLD/'completion.json')['passed'] is True,'CC1 not completed')
    require(sha(ROOT/'docs/context-conditional-channel/complete-report.md')==read(OLD/'completion.json')['report_sha256'],
            'CC1 original report changed')
    files={}
    def add(p,h=None):
        p=Path(p).resolve(); key=rel(p)
        if 'Datasets' in p.parts or p.name=='paired-flow-features.parquet' or p.suffix in {'.pcap','.pcapng'}: return
        expected=h or sha(p)
        if key in files: require(files[key]==expected,'Conflicting immutable asset hashes')
        files[key]=expected
    for name in ['manifests/contract.json','manifests/seal.json','completion.json','audits/cohort-replay.json']:
        add(OLD/name)
    for f,h in c['source_sha256'].items():
        require(sha(ROOT/f)==h,'Frozen CC1 code changed: '+f); add(ROOT/f,h)
    for f,h in c['fixed'].items(): add(ROOT/f,h)
    marker_names=['source-models-complete.json','source-predictions-complete.json','source-real-predictions-complete.json',
                  'source-diagnostics-complete.json','models/complete.json','predictions/complete.json','scores/complete.json']
    for name in marker_names:
        m=read(OLD/name); require(m.get('passed') is True,'CC1 phase not completed: '+name); add(OLD/name)
        for f,h in m.get('files',{}).items(): add(ROOT/f,h)
    # Package sidecars are role-scoped; register payloads without opening their numeric columns.
    for sidecar in (OLD/'packages').rglob('*.package.json'):
        m=read(sidecar); payload=sidecar.with_name(sidecar.name.replace('.package.json','.parquet'))
        if m['kind'] in {'source-query-pre','source-query-paired-truth','source-query-connection-bridge'}: continue
        add(sidecar); add(payload,m['sha256'])
    for root in [OLD/'source-predictions',OLD/'source-probe-predictions',OLD/'views']:
        for sidecar in root.rglob('*.json'):
            if sidecar.name.endswith(('-audit.json','-complete.json')): continue
            m=read(sidecar)
            if 'sha256' in m and sidecar.with_suffix('.parquet').exists():
                add(sidecar); add(sidecar.with_suffix('.parquet'),m['sha256'])
    for f in ['source-diagnostics/visits.parquet','source-diagnostics/summary.parquet',
              'scores/bootstrap-content-weights.parquet']:
        add(OLD/f)
    for p in [ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py']:
        add(p)
    roles=[]
    for parent in c['roles']:
        r=dict(parent)
        t=read(PQ2/'selection'/r['id']/'choices.json')['choices']['Z167-POS']['t']
        require(float(t) in [0,.25,1,4],'Unknown frozen t'); r['t_effective']=float(t)
        roles.append(r)
    # Source package metadata gives the 30-content label map without opening H labels or native data.
    metadata=[]; flow_counts={}; visit_records={}
    for r in roles:
        path=OLD/'packages'/r['id']/'source-post.parquet'
        checked(path,files[rel(path)],'P0-metadata')
        d=pd.read_parquet(path,columns=META)
        require(len(d)==288 and set(d.content_id)==set(r['train_contents']), 'Outer source metadata scope')
        require(set(d.protocol)==set(r['sources']), 'Source deployment metadata scope')
        metadata.append(d)
        fp=OLD/'packages'/r['id']/'source-pre-flow.parquet'; checked(fp,files[rel(fp)],'P0-metadata')
        f=pd.read_parquet(fp,columns=META)
        require(set(f.content_id)==set(r['train_contents']) and set(f.protocol)==set(r['sources']), 'Flow metadata scope')
        for key,g in f.groupby('visit_token'):
            value=(str(g.protocol.iloc[0]),str(g.content_id.iloc[0]),str(g.label_id.iloc[0]),len(g))
            require(key not in visit_records or visit_records[key]==value,'Pre-visit identity/count changed across roles')
            visit_records[key]=value
    meta=pd.concat(metadata).drop_duplicates()
    require(len(meta)==480 and meta.visit_token.nunique()==480 and meta.content_id.nunique()==30, '480/30 metadata replay')
    require(len(visit_records)==480 and sum(v[3] for v in visit_records.values())==23566, '23566 common connections replay')
    labels=meta.groupby('content_id').label_id.first().to_dict()
    require(meta.groupby('content_id').label_id.nunique().eq(1).all(),'Content label conflict')
    folds={}
    for r in roles:
        for k in r['validation_contents']:
            require(k not in folds or folds[k]==r['outer'],'Content crosses outer folds'); folds[k]=r['outer']
    require(len(folds)==30,'Global content fold coverage')
    selectors=[]; audits=[]
    for r in roles:
        oldq=set().union(*(set(x) for x in r['inner_validation_contents']))
        pool=sorted(set(r['U_contents'])-oldq)
        bylabel={j:sorted([k for k in pool if LABELS.index(labels[k])==j],
                        key=lambda k:token('TD1-select-v1|',k)) for j in r['missing']}
        require(all(len(v)==2 for v in bylabel.values()), 'Two unused U contents per business required')
        for i in range(2):
            val=sorted(bylabel[j][i] for j in r['missing'])
            require(not set(val)&oldq and not set(val)&set(r['C_contents']), 'Selection/query/kernel scope conflict')
            s={k:r[k] for k in ['outer','target','sources','group','missing','C_contents','U_contents','t_effective']}
            s.update(id=f"selection/f{r['outer']}/{r['target']}/{r['group']}/i{i}",kind='selection',
                     parent_role_id=r['id'],inner_index=i,validation_contents=val,
                     train_contents=sorted(set(r['train_contents'])-set(val)))
            require(len(s['train_contents'])==22,'22 training contents required')
            selectors.append(s); audits.append(dict(id=s['id'],validation_contents=val,
                parent_B_query_overlap=0,kernel_C_overlap=0,source_train_visits=264,source_validation_visits=24))
    require(len(selectors)==120,'TD1 selection scope count')
    for f,h in files.items(): checked(ROOT/f,h,'P0-frozen-asset')
    index=OUT/'manifests/frozen-asset-index.json'; write(index,dict(files=files,old_roots=[rel(OLD),rel(PQ2)]))
    oldcohort=read(OLD/'audits/cohort-replay.json')
    require(oldcohort['passed'] and not any(oldcohort['crossfold'].values()),'Inherited pair-ID fold audit invalid')
    write(OUT/'audits/cohort-and-folds.json',dict(passed=True,visits=480,contents=30,common_pairs=23566,
        new_checks='Independent visit/content/flow-count metadata replay; source packages only',
        inherited_pair_identity_fold_audit=oldcohort,native_numeric_reads=0,H_pre_reads=0,U_training_numeric_reads=0))
    write(OUT/'audits/selection-scope.json',dict(passed=True,scopes=audits, historical_t_conditioning=True))
    auth=dict(version='TD1-v1',authorization_date='2026-10-20',authorization='User: implement TD1; pilot 1h, cumulative full 8h, conservative 6.4h; source-U selection allowed; no actual H-pre or target-U training values',
        plan_sha256=sha(PLAN),attachment_sha256=sha(ATTACHMENT),old_contract_sha256=sha(OLD/'manifests/contract.json'),
        source_sha256={**c['source_sha256'],rel(ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py'):files[rel(ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py')]},
        old_completion_sha256=sha(OLD/'completion.json'),asset_index_sha256=sha(index),roles=roles,
        source_tasks=c['source_tasks'],selection_tasks=selectors,recipes=RECIPES,seeds=SEEDS,
        source_seed=20261020,generator_seed=SEED,beta=.1,M_train=8,M_score=64,K_contents=8,
        pilot_source_ids=c['pilot_source_ids'],pilot_role_ids=c['pilot_role_ids'],
        pilot_activity_seconds=3600,full_activity_seconds=28800,conservative_gate_seconds=23040,
        new_source_U_selection_allowed=True,H_pre_allowed=False,target_U_training_numeric_allowed=False,
        generator_fits_allowed=0,PCAP_allowed=False,native_numeric_reads_allowed=False,
        NN_scientific_cap=3000,LR_scientific_cap=840,engineering_NN_cap=96,engineering_LR_cap=96,
        optimizer='Adam full batch; 2000 steps; clip5; explicit L2; no bias penalty',
        dtype='CUDA float64',bootstrap_draws=10000,primary_family=5,primary_coverage=.99,
        C_cost_overall=.01,C_cost_deployment=.02,historical_H_already_studied=True,
        GPU=torch.cuda.get_device_name(0),torch=torch.__version__,python=sys.executable)
    write(OUT/'manifests/contract.json',auth);write(OUT/'manifests/seal.json',dict(sha256=sha(OUT/'manifests/contract.json')))
    write(OUT/'manifests/task-registry.json',dict(roles=roles,source_tasks=c['source_tasks'],selection_tasks=selectors))
    write(OUT/'manifests/permission-matrix.json',dict(source_query='A/B score only; no train/selection',
        selection='source deployment U contents; actual target U forbidden',H='post after all models, labels after all predictions',
        H_pre=False,target_U_training_numeric=False,native=False,OS_sandbox_claim=False))
    write(OUT/'audits/environment.json',dict(passed=True,python=sys.executable,torch=torch.__version__,
          cuda=torch.version.cuda,GPU=torch.cuda.get_device_name(0),free_disk_bytes=shutil.disk_usage(ROOT).free))
    progress('P0_registered',roles=60,source_tasks=120,selection_tasks=120,assets=len(files),seconds=time.perf_counter()-began)
    return auth

def freeze_code():
    p=OUT/'manifests/execution-code.json'
    files={rel(f):sha(f) for f in CODE.glob('*.py')}
    if p.exists():
        require(read(p)['files']==files,'Execution code changed; preserve stop record and register engineering revision')
        return read(p)
    obj=dict(files=files,authorization_sha256=sha(OUT/'manifests/contract.json'))
    write(p,obj); return obj
