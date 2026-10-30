"""P0 finite source certification and numerical/permission contract, metadata only."""
from common import *
import scopes

def register():
    if (OUT/'manifests/seal.json').exists(): return contract()
    require(not (OUT/'manifests/contract.json').exists(),'Unsealed CMB1 contract requires inspection')
    fixed={}; authorities=[]; sizes={}
    def add(p,expected=None,authority='completed parent metadata',verify=None):
        p=Path(p); key=rel(p); digest=sha(p) if expected is None else expected
        require(key not in fixed or fixed[key]==digest,'Conflicting CMB1 source '+key)
        if verify is None: verify=p.suffix in {'.json','.py','.md'}
        if verify: checked(p,digest,authority)
        if key not in fixed:
            st=p.stat(); sizes[p.suffix]=sizes.get(p.suffix,0)+st.st_size
            authorities.append(dict(path=key,sha256=digest,authority=authority,bytes=st.st_size,payload_verified=verify))
        fixed[key]=digest; return digest
    def parent(root):
        path=root/'manifests/contract.json'; sealpath=path.with_name('seal.json')
        add(path,read(sealpath)['sha256'],'parent sealed contract'); add(sealpath)
        return read(path)
    pt=parent(PTP); mg=parent(MGD); cm=parent(CMA1)
    completion=read(MGD/'completion.json'); require(completion['passed'],'MGD1 completion required')
    add(MGD/'completion.json'); add(ROOT/completion['report'],completion['report_sha256'],'MGD1 completed report')
    index=CMA1/'manifests/frozen-asset-index.json'
    add(index,cm['asset_index_sha256'],'CMA1 immutable package source index')
    asset=read(index)['files']
    sources={**pt['fixed'],**mg['fixed'],**asset}
    sourcecode=dict(pt['fixed_source_sha256'])
    for name,digest in sourcecode.items(): add(ROOT/name,digest,'Original CC1 algorithm')
    backend=ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py'
    add(backend,pt['fixed'][rel(backend)],'Original NR2 local-step backend')
    roles=pt['roles']; require(len(roles)==60 and roles==mg['roles'],'Same sixty formal roles')
    packages={}; full_views={}; kernels={}; labels={}; reuse={}
    for i,r in enumerate(roles,1):
        guard(); rid=r['id']; require(r['kind']=='outer','Formal roles only')
        packages[rid]={}; full_views[rid]={}; kernels[rid]={}; reuse[rid]={}
        for name in ['source-post','C-post','source-pre-flow','C-paired','C-group-pre','C-group-post']:
            p=CC1/'packages'/rid/(name+'.parquet'); side=p.with_suffix('.package.json')
            require(rel(p) in sources and rel(side) in sources,'Package absent from frozen parent index')
            add(side,sources[rel(side)],'Certified parent package metadata')
            m=read(side); require(m['role_id']==rid and m['kind']==name and m['sha256']==sources[rel(p)],'Parent package identity')
            add(p,m['sha256'],'Certified parent package payload',False)
            packages[rid][name]=dict(path=rel(p),metadata_path=rel(side),sha256=m['sha256'],rows=m['rows'])
        # Pure identity projection; no traffic-valued column is read at P0.
        p=CC1/'packages'/rid/'source-post.parquet'
        meta=ds.dataset(p).to_table(columns=['content_id','label_id']).to_pandas().drop_duplicates()
        require(meta.content_id.is_unique and set(meta.content_id)==set(r['train_contents']),'Training identity registry')
        for c,label in meta.itertuples(index=False,name=None):
            require(label in LABELS,'Registered business label')
            y=LABELS.index(label); require(c not in labels or labels[c]==y,'Content business conflict'); labels[c]=y
        audit_read(p,'P0-identity-projection',columns=['content_id','label_id'],rows=len(meta),numeric_columns=[])
        for kind in ['P','G']:
            full_views[rid][kind]=dict(pt['full_views'][rid][kind])
            view=full_views[rid][kind]
            for p in [ROOT/view['path'],ROOT/view['metadata_path']]: add(p,sources[rel(p)],'Certified CC1 raw M8',p.suffix=='.json')
            audit=CC1/'views'/rid/('CC-'+kind+'-V-audit.json')
            producer=CC1/'views'/rid/(kind+'-complete.json')
            add(producer); prod=read(producer); require(prod['passed'] and prod['task_id']==rid and prod['kind']==kind,'Raw-M8 producer identity')
            add(audit,prod['files'][rel(audit)],'Completed M8 sampling audit')
            kernels[rid][kind]={}
            for key,entry in pt['kernel_assets'][rid][kind].items():
                e=dict(entry); kernels[rid][kind][key]=e
                for path in [e['path'],e['metadata_path'],e['authority_path']]:
                    p=ROOT/path; add(p,pt['fixed'][path],'PTP authenticated full/fold kernel',p.suffix=='.json')
        # Old seven-arm metadata, not H predictions or any test feature.
        for name in ['materials','models']:
            p=MGD/name/rid/'complete.json'
            if not p.exists(): continue
            add(p); m=read(p); require(m['passed'],'MGD completed role')
            for k,v in m['files'].items():
                if k.endswith(('.pt','.json')): add(ROOT/k,v,'MGD completed role member',k.endswith('.json'))
        # Original shared coordinate/material bundle and raw delta are a certified input.
        p=GBD/'materials'/rid/'complete.json'
        add(p,mg['fixed'][rel(p)],'MGD authenticated GBD material producer'); marker=read(p)
        for k,v in marker['files'].items(): add(ROOT/k,v,'GBD original coordinate and material',k.endswith('.json'))
        # A completed MGD diagnostic scope certifies probe and its coordinate metadata.
        for f in r['C_folds']:
            mp=MGD/'source-diagnostics'/rid/('fold-'+str(f['index']))/'complete.json'
            add(mp); mm=read(mp); require(mm['passed'],'MGD diagnostic completed scope')
            for k,v in mm['files'].items():
                if '/probe' in k: add(ROOT/k,v,'MGD content-out probe',k.endswith('.json'))
        # Baseline files resolve from already sealed parent maps.
        modelpaths={'PP':PTP/'models'/rid/'P-Matched-LR.pt',
            'G-FULL':GBD/'fits'/rid/'G-FULL-LR.pt','RR':GBD/'fits'/rid/'Post-FULL-LR.pt',
            'RP':MGD/'fits'/rid/'RP.pt','RG':MGD/'fits'/rid/'RG.pt',
            'S':ROOT/pt['historical_models'][rid]['S']['path'],
            'L-P':ROOT/pt['historical_models'][rid]['L-P']['path']}
        for arm,p in modelpaths.items():
            # New MGD fits are covered by its per-role completion file above.
            for q in [p,p.with_suffix('.json')]:
                digest=fixed.get(rel(q),sources.get(rel(q)))
                require(digest is not None,'Historical endpoint lacks producer authority '+rel(q))
                add(q,digest,'Certified previous classifier',q.suffix=='.json')
            m=read(p.with_suffix('.json')); require(m['sha256']==fixed[rel(p)],'Historical classifier sidecar hash')
            reuse[rid][arm]=dict(path=rel(p),sha256=fixed[rel(p)],metadata=rel(p.with_suffix('.json')))
        if i%10==0: progress('P0_inventory',roles=i,total=60)
    require(len(labels)==30,'Thirty global content identities')
    dag={r['id']:scopes.enumerate_role(r,labels) for r in roles}
    pilots=[next(r['id'] for r in roles if r['outer']==0 and r['group']=='G0' and r['target']==p) for p in PROTOCOLS]
    c=dict(version='CMB1-pilot-v1',authorization='User authorized only P0/P1; full experiment waits confirmation',
        plan_sha256=sha(PLAN),attachment_sha256=sha(ATTACHMENT),
        roles=roles,pilot_role_ids=pilots,packages=packages,full_views=full_views,kernel_assets=kernels,
        fixed=fixed,fixed_source_sha256=sourcecode,content_labels=labels,scope_dag=dag,historical_models=reuse,
        new_arms=NEW_ARMS,old_arms=OLD_ARMS,arms=ARMS,pilot_activity_seconds=3600,closeout_reserve_seconds=150,
        full_activity_seconds=None,full_authorized=False,seed=20261019,basis_seed=20261025,CF_seed=20261026,
        M=8,device='cuda:0',dtype='float64',H_reads_allowed=False,H_pre_allowed=False,target_U_training_allowed=False,
        business_true_class_margin='NA',business_margin_reason='no_legitimate_training_support_for_held_class',
        basis_policy=dict(kmeans_max_iter=100,kmeans_tol=1e-10,q_sd_floor=1e-10,
            EDF_regular=2.,EDF_low_rank='rank/2',rank_tolerance='max(n,p)*eps64*sigma_max',
            EDF_error=1e-10,root_max_expand=64,root_max_iter=160),
        old_results_preserved=True,bootstrap_draws=10000,bootstrap_seed=20261025,
        primary_family=[('P-LIN','P-CONST'),('P-LOCAL4','P-LIN'),('P-FOURIER8','P-LIN'),
                        ('P-LOCAL4','G-LOCAL4'),('P-FOURIER8','G-FOURIER8'),('P-LOCAL4','S'),('P-FOURIER8','S')])
    write(OUT/'manifests/inventory.json',dict(files=authorities,bytes_by_type=sizes,metadata_only=True))
    write(OUT/'manifests/contract.json',c)
    write(OUT/'manifests/seal.json',dict(passed=True,sha256=sha(OUT/'manifests/contract.json')))
    write(OUT/'manifests/P0-complete.json',dict(passed=True,roles=60,head_scopes=540,kernel_scopes=60*121,
         pilots=pilots,registered_assets=len(fixed),H_reads=0,target_U_reads=0))
    return c
