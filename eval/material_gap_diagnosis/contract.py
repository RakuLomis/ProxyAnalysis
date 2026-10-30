"""Finite MGD1 parent inventory; no numeric columns or kernels in registration."""
from common import *


def register():
    if (OUT/'manifests/seal.json').exists(): return contract()
    require(not (OUT/'manifests/contract.json').exists(),'Unsealed MGD1 contract requires inspection')
    fixed={}; authorities=[]; bytes_by_type={}; missing=[]
    def add(p,digest=None,authority='existing completed producer',verify=None):
        p=Path(p); key=rel(p)
        require('H-pre' not in key and 'target-U' not in key,'Forbidden inventory')
        if digest is None: digest=sha(p)
        require(key not in fixed or fixed[key]==digest,'Conflicting MGD1 source: '+key)
        if verify is None: verify=p.suffix in {'.json','.py','.md'}
        if verify: checked(p,digest,authority)
        if key not in fixed:
            size=p.stat().st_size; suffix=p.suffix
            bytes_by_type[suffix]=bytes_by_type.get(suffix,0)+size
            authorities.append(dict(path=key,sha256=digest,authority=authority,bytes=size,payload_verified=verify))
        fixed[key]=digest
        return digest
    # Explicit trust anchor is the already completed GBD1 run; all payloads
    # then follow its producer file maps, never a fresh arbitrary payload hash.
    close=GBD/'closeout/complete.json'; cl=read(close); require(cl['passed'],'GBD1 not closed')
    add(close)
    for k,v in cl['files'].items(): add(ROOT/k,v,'GBD1 closed source',verify=not k.endswith(('.pt','.parquet')))
    gcpath=GBD/'manifests/contract.json'; add(gcpath,read(gcpath.with_name('seal.json'))['sha256'],'GBD1 contract')
    add(gcpath.with_name('seal.json')); gc=read(gcpath)
    for key in ['eval/context_conditional_channel/numeric.py','eval/role_asymmetric_transfer_v1/solver_v4.py']:
        add(ROOT/key,gc['fixed'][key],'GBD1 certified unchanged NR2')
    for root in [GBD,PTP]:
        ap=root/'manifests/execution-code-active.json'; a=read(ap); add(ap)
        add(ROOT/a['path'],a['sha256'],'parent frozen source receipt')
        for k,v in read(ROOT/a['path'])['files'].items(): add(ROOT/k,v,'parent frozen source')
    pcpath=PTP/'manifests/contract.json'; add(pcpath,gc['fixed'][rel(pcpath)],'GBD1 authenticated PTP1 contract')
    add(pcpath.with_name('seal.json')); pt=read(pcpath)
    require(pt['roles']==gc['roles'] and len(pt['roles'])==60,'Same sixty global roles')
    for key in ['models/complete.json','materials/complete.json','predictions/complete.json',
                'predictions/scoring-input-complete.json','statistics/complete.json']:
        p=GBD/key; m=read(p); require(m['passed'],'Unaccepted GBD1 producer')
        add(p)
        for k,v in m['files'].items(): add(ROOT/k,v,'GBD1 completed scope',verify=not k.endswith(('.pt','.parquet')))
    roles=pt['roles']; packages={}; diag={}; model_count=0; cloud_count=0; source_count=0
    for index,r in enumerate(roles,1):
        guard(); rid=r['id']; require(r['kind']=='outer','MGD1 formal registry only')
        for key in ['materials','models']:
            mp=GBD/key/rid/'complete.json'
            require(rel(mp) in fixed,'Role missing from global completion')
            checked(mp,fixed[rel(mp)],'GBD1 role completion'); mm=read(mp)
            require(mm['passed'] and mm['role_id']==rid,'GBD1 role identity')
            for k,v in mm['files'].items(): add(ROOT/k,v,'GBD1 completed role',verify=not k.endswith(('.pt','.parquet')))
        pp=PTP/'models'/rid/'P-Matched-LR.pt'
        for path in [pp,pp.with_suffix('.json')]: add(path,gc['fixed'][rel(path)],'GBD1 verified P-FULL')
        for arm in ['S','L-P']:
            p=ROOT/pt['historical_models'][rid][arm]['path']
            for path in [p,p.with_suffix('.json')]: add(path,pt['fixed'][rel(path)],'PTP1 certified baseline')
        model_count+=5
        packages[rid]={}
        for name in ['source-post','C-post']:
            e=pt['packages'][rid][name]; path=ROOT/e['path']; side=path.with_suffix('.package.json')
            add(side,pt['fixed'][rel(side)],'PTP1 authorized post package')
            add(path,e['sha256'],'PTP1 authorized post payload',verify=False)
            meta=read(side); require(meta['role_id']==rid and meta['kind']==name,'Post package role/kind')
            packages[rid][name]=dict(path=rel(path),metadata_path=rel(side),sha256=e['sha256'],rows=meta['rows'])
        for kind in ['H-post','H-label']:
            p=PQ2/'packages'/rid/(kind+'.parquet')
            for path in [p,p.with_suffix('.package.json')]: add(path,pt['fixed'][rel(path)],'deferred H capability',verify=path.suffix=='.json')
        diag[rid]={}
        for f in r['C_folds']:
            k=str(f['index']); entry=pt['kernel_assets'][rid]['P'][k]
            require(sorted(entry['train_tokens'])==sorted(f['train_tokens']) and sorted(entry['held_tokens'])==sorted(f['held_tokens']),
                    'Twelve-C fold kernel scope')
            authority=ROOT/entry['authority_path']; add(authority,pt['fixed'][rel(authority)],'CMA1 completed fourfold producer')
            old=read(authority)
            require(old['passed'] and old['task_id']==rid and old['C_folds']==r['C_folds'],'CMA1 fold authority identity')
            # Register receipt-authorized files, never discover an unsealed pool.
            for path,digest in old['files'].items(): add(ROOT/path,digest,'CMA1 completed fold output',verify=not path.endswith(('.pt','.parquet')))
            for path in [ROOT/entry['path'],ROOT/entry['metadata_path']]:
                add(path,pt['fixed'][rel(path)],'PTP1 authenticated P subkernel',verify=path.suffix=='.json')
            source_root=PTP/'source-oof'/rid/'P'/('fold-'+k)
            source_marker=source_root/'complete.json'
            require(source_marker.exists(),'Missing completed P source OOF cache')
            add(source_marker,authority='PTP1 existing completed source OOF receipt')
            sm=read(source_marker)
            require(sm['passed'] and sm['task_id']==rid and sm['kind']=='P' and sm['held_fold']==f['index']
                    and sm['M']==8 and sm['seed']==20261019 and sm['source_only']
                    and sm['train_tokens']==sorted(f['train_tokens']) and sm['held_tokens']==sorted(f['held_tokens'])
                    and sm['kernel_input_sha256']==entry['input_sha256'] and sm['kernel_sha256']==entry['sha256']
                    and sm['rows']==384 and sm['parent_visits']==48 and sm['held_real_post_consumed'] is False,
                    'Source OOF scope, kernel or policy mismatch')
            add(ROOT/sm['payload_path'],sm['payload_sha256'],'completed P source OOF output',verify=False)
            add(ROOT/sm['generation_audit_path'],sm['generation_audit_sha256'],'source sampling receipt')
            for code,digest in sm['frozen_code_sha256'].items():
                require(pt['fixed_source_sha256'][code]==digest,'Source kernel algorithm differs')
                add(ROOT/code,digest,'frozen original CC1 generation source')
            selected=[]; scope=None
            for path in old['clouds']['P']:
                side=(ROOT/path).with_suffix('.json'); meta=read(old_file_for_registration(side,fixed))
                if meta['held_fold']!=f['index']: continue
                require(meta['task_id']==rid and meta['kind']=='P' and meta['M']==8
                        and meta['input_sha256']==entry['input_sha256'] and meta['purpose']=='CMA1-C-fit',
                        'Target P zero-cloud role/kernel/M/purpose')
                selected.append(path)
            require(len(selected)==16,'Sixteen target zero-cloud parents per fold')
            candidates=[p for p in old['files'] if p.endswith('/scope-audits.json')]
            require(len(candidates)==1,'Unique fourfold scope audit')
            scope=candidates[0]
            audits=read(ROOT/scope); matches=[a for a in audits['audits'] if a['kind']=='P' and a['held_fold']==f['index']]
            require(len(matches)==1 and matches[0]['passed'] and matches[0]['center_context_residual_and_donor_exclusion']
                    and matches[0]['contents']==sorted(f['train_tokens']) and matches[0]['excluded']==sorted(f['held_tokens'])
                    and matches[0]['logical_ridge']==13,'Original nested donor LOCO scope audit')
            diag[rid][k]=dict(source_marker=rel(source_marker),source_path=sm['payload_path'],source_audit=sm['generation_audit_path'],
                pool_entry=entry,authority_marker=rel(authority),target_clouds=selected,scope_audits=scope,
                fold_index=f['index'],train_contents=f['train_contents'],held_contents=f['held_contents'],
                source_views=384,target_views=128,kernel_tensor_needed=False,new_generation_required=False)
            source_count+=1; cloud_count+=len(selected)
        progress('P0_inventory_role',completed=index,total=60,numeric_columns_read=False)
    require(model_count==300 and source_count==240 and cloud_count==3840,'MGD1 registered counts')
    cfg=dict(experiment='MGD1',version='MGD1-v1',plan_sha256=sha(PLAN),
        authorization='User approved P0/P1 then full on engineering permissions budget acceptance;1h pilot,8h total,6.4h forecast;legal-C source diagnosis',
        roles=roles,fixed=fixed,packages=packages,diagnostic_assets=diag,
        historical_models=pt['historical_models'],arms=ARMS,new_arms=NEW_ARMS,contrast_families=CONTRAST_FAMILIES,
        pilot_role_ids=[r['id'] for r in roles if r['outer']==0 and r['group']=='G0'],
        pilot_diagnostic_folds=[dict(role_id=r['id'],fold=0) for r in roles if r['outer']==0 and r['group']=='G0'],
        dimension=167,bootstrap_draws=10000,bootstrap_seed=20261024,mechanism_coverage=1-.05/7,
        pilot_seconds=3600,hard_seconds=28800,conservative_seconds=23040,
        formal_new_fits=300,diagnostic_probes=240,formal_endpoints=600,formal_predictions=14400,
        H_pre_allowed=False,target_U_training_allowed=False,legal_C_source_diagnosis_allowed=True,
        new_generator_calls=0,new_Ridge_fits=0,C_cost_overall=.01,C_cost_deployment=.02,
        historical_H_already_studied=True,historical_audit_gaps_retained=True,
        full_policy=dict(lbfgs=1024,newton=32,max_iter=4000,max_eval=20000,original_gradient=1e-5,replay_error=1e-10),
        python=sys.executable,torch=torch.__version__,pandas=pd.__version__,GPU=torch.cuda.get_device_name(0))
    write(OUT/'manifests/asset-inventory.json',dict(passed=True,inputs=len(fixed),authorities=authorities,
          bytes_by_type=bytes_by_type,source_OOF=source_count,target_clouds=cloud_count,missing=missing,
          numeric_columns_read=False,kernel_tensor_loaded=False,new_generation_required=False))
    write(OUT/'manifests/contract.json',cfg); write(OUT/'manifests/seal.json',dict(sha256=sha(OUT/'manifests/contract.json')))
    write(OUT/'budget-policy.json',dict(pilot_seconds=3600,hard_seconds=28800,conservative_seconds=23040,user_authorized=True))
    progress('P0_registered',roles=60,arms=10,assets=len(fixed),diagnostic_scopes=240)
    return cfg


def old_file_for_registration(p,fixed):
    key=rel(p); require(key in fixed,'Producer sidecar not registered')
    return checked(p,fixed[key],'completed cloud sidecar')
