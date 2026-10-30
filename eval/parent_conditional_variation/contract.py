"""Metadata-only registration from accepted CMB1/GBD/PTP producer chains."""
from common import *
import common

def register():
    path=OUT/'manifests/contract.json'
    if (path.with_name('seal.json')).exists():return contract()
    require(not path.exists(),'Unsealed PCV1 contract requires inspection')
    parent=CMB/'manifests/contract.json';parentseal=read(parent.with_name('seal.json'))
    checked(parent,parentseal['sha256'],'CMB1 original scientific contract');base=read(parent)
    fullparent=CMB/'manifests/full-recovery-contract.json'
    checked(fullparent,read(fullparent.with_name('full-recovery-seal.json'))['sha256'],'CMB1 authorized full contract')
    full=read(fullparent)
    require(base['roles']==full['roles'] and len(base['roles'])==60,'Same sixty role registry')
    fixed=dict(base['fixed']);inventory=[]
    def add(p,digest,authority,verify=True):
        key=rel(p);require(digest is not None,'Input requires existing producer digest: '+key)
        require(key not in fixed or fixed[key]==digest,'Conflicting expected producer digest')
        if verify:checked(p,digest,authority)
        fixed[key]=digest;inventory.append(dict(path=key,sha256=digest,authority=authority,payload_verified=verify))
        return digest
    for p in [parent,fullparent]:
        add(p,sha(p),'Previously authenticated parent contract')
    # JSON binding only: prediction/statistical values are not read at P0/P1.
    mp=CMB/'full/models-complete.json';pred=CMB/'full/predictions-complete.json'
    mm=read(mp);pm=read(pred)
    add(mp,pm['models_complete_sha256'],'CMB prediction producer binds prior models')
    require(mm['passed'] and mm['roles']==60 and mm['endpoints']==1020 and
        mm['new_classifiers']==600 and mm['bias_heads']==5400 and mm['diagnostic_scopes']==480,
        'Accepted complete CMB1 scientific scope')
    st=CMB/'full/statistics-complete.json';sm=read(st)
    require(sm['passed'] and sm['independent_statistics_passed'] and sm['rows']==24480,
        'CMB scientific statistics completed despite administrative P7 stop')
    vm=CMB/'full/statistics/verification.json'
    add(vm,sm['files'][rel(vm)],'CMB accepted independent statistics')
    require(read(vm)['passed'],'CMB independent statistic verification')
    source=ROOT/full['execution_source_manifest']
    add(source,full['execution_source_manifest_sha256'],'CMB frozen executing source')
    sourceinfo=read(source)
    frozen=sourceinfo['source_files']
    for key in ['eval/conditional_mean_bias/bias_head.py','eval/conditional_mean_bias/context_basis.py',
                'eval/conditional_mean_bias/empirical_cf.py']:
        add(ROOT/key,frozen[key],'CMB immutable prediction/audit mathematics')
    heads={};diagnostics={};historical={};totals=dict(head_scopes=0,logical_heads=0,diagnostic_scopes=0)
    files=mm['files']
    def member_marker(p,expected,authority):
        add(p,expected,authority);m=read(p);require(m['passed'],'Unaccepted previous producer')
        for key,value in m['files'].items():
            add(ROOT/key,value,'Member of '+rel(p),verify=Path(key).suffix=='.json')
        return m
    for idx,r in enumerate(base['roles'],1):
        guard();rid=r['id'];heads[rid]={};diagnostics[rid]={};historical[rid]={}
        for s in base['scope_dag'][rid]['heads']:
            hd=CMB/'heads'/s['id'];marker=hd/'complete.json'
            h=member_marker(marker,files[rel(marker)],'CMB full model barrier frozen head')
            require(h['role_id']==rid and h['scope_id']==s['id'] and h['heads']==10,'Frozen head role/scope')
            logs=read(hd/'logs.json')
            require(logs['passed'] and logs['scope_id']==s['id'] and not logs['full_C_delta_used'],'Head logs scope')
            selected=[v for v in logs['heads'] if v['arm'] in HEAD_NAMES.values()]
            require(len(selected)==5 and all(v['passed'] and v['gradient_max']<=1e-8 and
                v['equation_relative_error']<=1e-10 and v['gradient_replay_error']<=1e-10 and
                v['edf_error']<=1e-10 for v in selected),'Five frozen original-head gates')
            ed=CMB/'error-packs'/rid/s['id'].replace('/','_');em=ed/'complete.json'
            e=member_marker(em,h['files'][rel(em)],'Frozen head target/error provenance')
            require(e['scope_id']==s['id'] and e['train_contents']==s['train_contents'] and
                e['rows']==4*len(s['train_contents']),'Strict old head-training membership')
            heads[rid][s['id']]=dict(model_path=rel(hd/'models.pt'),model_metadata=rel(hd/'models.json'),
                complete_path=rel(marker),logs_path=rel(hd/'logs.json'),
                error_path=rel(ed/'errors.pt'),error_metadata=rel(ed/'errors.json'),error_complete=rel(em))
            totals['head_scopes']+=1;totals['logical_heads']+=5
            if s['kind']!='final':
                dd=CMB/'diagnostics'/rid/(s['kind']+'-'+hashlib.sha256(s['id'].encode()).hexdigest()[:20])
                dm=dd/'complete.json'
                d=member_marker(dm,files[rel(dm)],'CMB completed strict external diagnostic')
                require(d['role_id']==rid and d['scope_id']==s['id'],'Old diagnostic exact identity')
                pp=dd/'predictions-complete.json'
                pr=read(pp)
                require(pr['passed'] and pr['scope_id']==s['id'] and not pr['held_target_post_consumed'],
                    'Old held-post prediction seal')
                diagnostics[rid][s['id']]=dict(complete_path=rel(dm),prediction_path=rel(dd/'predictions.pt'),
                    prediction_metadata=rel(dd/'predictions.json'),prediction_complete_path=rel(pp),
                    summary_path=rel(dd/'summary.json'),ground_truth_package=dict(base['packages'][rid]['C-paired']),
                    truth_mode='authenticated_original_C_post_aggregate')
                totals['diagnostic_scopes']+=1
        # PP bundle, exact training fingerprint and immutable old endpoint.
        bd=GBD/'materials'/rid;bm=bd/'complete.json'
        require(rel(bm) in fixed,'GBD producer already certified by CMB P0')
        gm=member_marker(bm,fixed[rel(bm)],'Certified original PP material producer')
        reuse=read(bd/'reuse.json')
        require(reuse['passed'] and reuse['role_id']==rid and reuse['original_rows']==832 and
            float(reuse['t'])==float(r['ptp_t']) and reuse['objective_difference']<1e-10 and
            reuse['gradient_value_difference']<1e-10,'Exact original PP restoration proof')
        oldpp=ROOT/base['historical_models'][rid]['PP']['path']
        require(read(oldpp.with_suffix('.json'))['training_fingerprint']==reuse['fingerprint'],
            'Original PP training fingerprint source')
        historical[rid]=dict(base['historical_models'][rid])
        if idx%10==0:progress('P0_inventory',roles=idx,total=60)
    require(totals==dict(head_scopes=540,logical_heads=2700,diagnostic_scopes=480),'Complete PCV frozen scope coverage')
    cfg=dict(base)
    cfg.update(version='PCV1-pilot-v1',experiment='PCV1',authorization='User approved plan; independent one-hour P0/P1 pilot; full budget awaits confirmation',
        plan_sha256=sha(PLAN),fixed=fixed,frozen_cmb_source_sha256=frozen,
        head_assets=heads,diagnostic_assets=diagnostics,historical_models=historical,
        arms=ARMS,material_arms=MATERIAL_ARMS,new_arms=NEW_ARMS,old_arms=OLD_ARMS,head_names=HEAD_NAMES,
        primary_family=PRIMARY,bootstrap_draws=10000,bootstrap_seed=20261026,family=9,
        alpha=1.,permutation_seed=20261026,permutation_namespace='PCV1-parent-cycle-v1',
        permutation_group=['role','business','source_deployment'],M=8,device='cuda:0',dtype='float64',
        pilot_activity_seconds=3600.,closeout_reserve_seconds=150.,full_authorized=False,
        full_activity_seconds=None,H_reads_allowed=False,H_pre_allowed=False,target_U_training_allowed=False,
        full_new_classifiers=540,formal_endpoints=720,formal_prediction_rows=17280,
        no_new_kernel=True,no_new_Ridge_head=True,no_new_M8_generation=True,
        original_CMB_P7_stop_preserved=True,source_handoff_gap_retained=True,old_results_preserved=True,
        pilot_new_LR=36,pilot_diagnostic_scopes=8,C_cost_overall=.01,C_cost_deployment=.02,
        base_contract=dict(path=rel(parent),sha256=sha(parent)),
        parent_scientific_models=dict(path=rel(mp),sha256=sha(mp)),
        parent_scientific_statistics=dict(path=rel(st),sha256=sha(st)),
        source_manifest=rel(common.SOURCE_MANIFEST),source_manifest_sha256=sha(common.SOURCE_MANIFEST))
    write(OUT/'manifests/inventory.json',dict(passed=True,files=inventory,metadata_only=True,scope_counts=totals,
        H_reads=0,target_U_training_numeric_reads=0))
    write(path,cfg);write(path.with_name('seal.json'),dict(passed=True,sha256=sha(path)))
    write(OUT/'manifests/P0-complete.json',dict(passed=True,roles=60,**totals,new_head_fits=0,new_M8=0,H_reads=0))
    return contract()
