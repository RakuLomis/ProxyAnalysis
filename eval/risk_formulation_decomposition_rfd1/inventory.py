"""RFD1 closed metadata ancestry for 120 source and 60 outer scopes.

No numerical payload is decoded here. Every numerical digest is inherited
from a pinned completed producer or its exact historical direct membership.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import common as c

ANCHORS={
 'MPB1':('outputs/mean-aligned-mixture-mpb1/run-01/full/complete.json','5445940932540c4c18ebb644440344b1417d1ae1a03a47f20dd5594a8a4a34f4'),
 'H1':('outputs/mean-aligned-mixture-mpb1-h1/run-01/full/complete.json','6137918bd14c65b03aa7c828e5e98525b7c6606a4fc56296dd0ebcfb64df24c8'),
 'STV1':('outputs/spectral-transfer-validation-stv1/run-01/full/contract.json','b4e63d690a87540a30c1f334a5df604841bb6895958dcff59edb409d3f9747fe'),
 'PTP1':('outputs/paired-prototype-transfer-20261024/run-01/manifests/contract.json','8eba970c903c8677561a97d1e84daabc229ac093656d5a72b11393525b3c1676'),
 'C1':('outputs/task-risk-consistency-control-20261023/history-qualification-c1-01/final-seal.json','07ca5767077f3f693cb12b8ffe0e26f2bf6585e8268705df461c4952cc99af8c')}
CC='outputs/context-conditional-channel-20261019/run-01'
CMA='outputs/c-mean-task-alignment-20261020/run-01'
TD='outputs/task-distortion-cross-readout-20261020/run-01'
SOURCE='outputs/mean-aligned-mixture-mpb1/run-01'
OUTER='outputs/mean-aligned-mixture-mpb1-h1/run-01'
META=['visit_token','protocol','content_id','label_id']
POS=['Z167-POS_x%03d'%i for i in range(167)]


def build():
    fixed={};authorities=[]
    def add(path,expected,purpose,json=False):
        c.guard();key=Path(path).as_posix()
        c.require(not Path(key).is_absolute() and '..' not in Path(key).parts,'canonical inherited relative path')
        c.require(isinstance(expected,str) and len(expected)==64,'inherited expected digest required')
        c.require(key not in fixed or fixed[key]==expected,'conflicting historical authority '+key)
        fixed[key]=expected;authorities.append(dict(path=key,sha256=expected,purpose=purpose,metadata_read=json,numeric_decoded=False))
        return c.auth_json(c.ROOT/key,expected,purpose) if json else dict(path=key,sha256=expected)
    def member(path,receipt,purpose,json=False):
        c.require(path in receipt['files'],'not direct historical member '+path)
        expected=receipt['files'][path]
        if isinstance(expected,dict):expected=expected['sha256']
        return add(path,expected,purpose,json)
    def parent(path,authority,purpose,json=False):
        c.require(path in authority,'not inherited exact registered path '+path)
        return add(path,authority[path],purpose,json)
    roots={name:add(p,h,'pinned completed '+name,True) for name,(p,h) in ANCHORS.items()}
    def complete_resource(name,base):
        done=roots[name];c.require(done['passed'] and done['status']=='complete','completed parent experiment required')
        seal=member(base+'/full/contract-seal.json',done,'completed parent contract seal',True)
        full=member(base+'/full/contract.json',seal,'completed parent full contract',True)
        resource=add(full['resource_contract'],full['resource_contract_sha256'],'original closed parent resource contract',True)
        models=member(base+'/full/models-complete.json',done,'global completed model and material producer',True)
        c.require(models['passed'],'accepted global parent endpoints')
        return resource,models
    src,srcmodels=complete_resource('MPB1',SOURCE)
    out,outmodels=complete_resource('H1',OUTER)
    stv,ptp=roots['STV1'],roots['PTP1']
    # The accepted C1 audit already consumed both the original execution index
    # and supplementary source-view index with expected hashes. Raw observed
    # file hashes alone never create this new capability.
    c1base='outputs/task-risk-consistency-control-20261023/history-qualification-c1-01'
    c1seal=member(c1base+'/seal.json',roots['C1'],'accepted C1 historical closure',True)
    audit=member(c1base+'/access-audit.json',c1seal,'C1 inherited expected-hash reads',True)
    wanted=[CMA+'/manifests/execution-code.json',CMA+'/manifests/engineering-assets-supplement.json']
    audited={}
    for record in audit['records']:
        key=record.get('path')
        if key in wanted:
            expected=record.get('expected_sha256');actual=record.get('sha256')
            c.require(expected is not None and expected==actual,'accepted historical expected hash evidence')
            c.require(key not in audited or audited[key]==expected,'conflicting repeated C1 evidence')
            audited[key]=expected
    c.require(set(audited)==set(wanted),'C1 audit closes both explicit supplementary authorities')
    execution=parent(wanted[0],audited,'C1-certified original execution index',True)
    supplement=parent(wanted[1],audited,'C1-certified source-M8 supplementary index',True)
    c.require(execution['asset_supplement_sha256']==audited[wanted[1]] and
              execution['asset_supplements'][wanted[1]]==audited[wanted[1]],'execution-index supplemental SHA agreement')
    cm=parent(CMA+'/manifests/contract.json',ptp['fixed'],'PTP-certified CMA resource contract',True)
    oldindex=add(CMA+'/manifests/frozen-asset-index.json',cm['asset_index_sha256'],'CMA original package authority',True)
    c.require(supplement['parent_contract_sha256']==fixed[CMA+'/manifests/contract.json'] and
              supplement['P0_contract_unchanged'] is True and supplement['model_loss_permissions_thresholds_changed'] is False,
              'historical source-view supplement did not change science or permissions')

    def tensor_descriptor(path,receipt,purpose):
        payload=member(path,receipt,purpose)
        return dict(**payload,authority_files=deepcopy(receipt['files']))
    def marker_descriptor(path,expected,payload_path,purpose):
        marker=add(path,expected,purpose,True);c.require(marker['passed'],'accepted original training producer')
        return dict(**tensor_descriptor(payload_path,marker,purpose),complete=path,complete_sha256=fixed[path])
    def package_identity(scope,name):
        base=CC+'/packages/'+scope['id']+'/'+name;side=base+'.package.json';path=base+'.parquet'
        md=parent(side,oldindex['files'],'closed four-column identity package metadata',True)
        n=(144 if scope['level']=='source' else 288) if name!='C-post' else (48 if scope['level']=='source' else 64)
        c.require(md['role_id']==scope['id'] and md['kind']==name and md['rows']==n and
                  set(META)<=set(md['columns']) and oldindex['files'][path]==md['sha256'],'exact original identity package scope/schema')
        return dict(**parent(path,oldindex['files'],'metadata-only Arrow package'),metadata_path=side,
                    metadata_sha256=fixed[side],columns=META,expected_rows=n,kind=name)
    def native(scope,kind):
        tid=scope['id'];method='CC-'+kind+'-V'
        path=(TD+'/B/training-views/' if scope['level']=='source' else CC+'/views/')+tid+'/'+method+'.parquet'
        side=path[:-8]+'.json';mapping=supplement['files'] if scope['level']=='source' else ptp['fixed']
        md=parent(side,mapping,'original full-six-class '+kind+' M8 sidecar',True)
        expected_rows=1152 if scope['level']=='source' else 2304
        c.require(md['task_id']==tid and md['method']==method and md['M']==8 and md['rows']==expected_rows and
                  md['purpose']=='classification-train' and md['seed']==20261019 and mapping[path]==md['sha256'],
                  'native all-business M8 original stream identity')
        if scope['level']=='source':
            se=stv['source_entries'][tid]
            c.require(md['source_only'] is True and md['query_reads']==0 and md['key']==tid and
                      md['source_sha256']==se['packages']['source-pre-flow']['sha256'] and
                      md['pool_sha256']==se['kernels'][kind]['pool']['sha256'] and
                      all(stv['sampling_sources'][Path(k).name]['sha256']==h for k,h in md['frozen_code_sha256'].items()),
                      'same legal C12 frozen kernel/input/code/random stream as STV')
        return dict(**parent(path,mapping,'existing full-six-class native M8'),metadata_path=side,
                    metadata_sha256=fixed[side],columns=META+['view']+POS,expected_rows=expected_rows,kind=kind)
    def refs(scope,models):
        rid=scope['id'];field='source_task_id' if scope['level']=='source' else 'role_id'
        mapping=({'P-C0-D50-BRR-MR':'F-P','G-FP':'F-G','RR-0':'F-RR','S-4':'S'}
                 if scope['level']=='source' else
                 {'P-C0-D50-BRR-MR':'F-P','G-FP':'F-G','RR-0':'F-RR','S-4':'S-4','P-C1-D05-BOLD-MN':'L-P-4'})
        registry={(e[field],e['arm']):e for e in models['endpoint_registry']}
        result={}
        for current,old in mapping.items():
            entry=deepcopy(registry[rid,old]);c.require(entry['accepted'] and entry['risk_audit']['accepted'],'accepted inherited t4 endpoint')
            for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:
                c.require(models['files'][entry[pk]]==entry[hk],'endpoint direct global parameter/sidecar membership')
                add(entry[pk],entry[hk],'old qualified endpoint opaque' if pk=='path' else 'old endpoint sidecar')
            md=add(entry['metadata_path'],entry['metadata_sha256'],'original endpoint fingerprint metadata',True)
            c.require(md['optimizer']['accepted'] and md['optimizer']['dimensions']==167 and
                      float(entry.get('t_readout',md.get('t',md['optimizer'].get('t',4.))))==4.,'inherited endpoint fixed4 acceptance')
            if scope['level']=='source':
                kind='STV1-L-basis-h2' if old=='S' else 'MPB1-mathematical-context'
            elif 'context' in md:kind='H1-context'
            elif 'training_fingerprint' in md:kind='CC1-shape-dtype-t'
            elif old=='S-4':kind='original-risk-only'
            else:raise RuntimeError('Unrecognized historical fixed4 metadata format')
            entry.update(rfd_arm=current,origin_arm=old,signature_kind=kind,producer_metadata=md,
                parent_global_path=SOURCE+'/full/models-complete.json' if scope['level']=='source' else OUTER+'/full/models-complete.json',
                parent_global_sha256=fixed[SOURCE+'/full/models-complete.json' if scope['level']=='source' else OUTER+'/full/models-complete.json'])
            result[current]=entry
        return result

    scopes=[dict(deepcopy(s),level='source') for s in src['source_tasks']]+[dict(deepcopy(s),level='outer') for s in out['roles']]
    c.require(len(scopes)==len({s['id'] for s in scopes})==180,'120 source plus60 outer original scope ids')
    entries={}
    for s in scopes:
        c.guard();tid=s['id'];level=s['level']
        c.require(s['kind']==level and not set(s['train_contents'])&set(s['validation_contents']),'immutable content scopes')
        if level=='source':
            e=src['entries'][tid];d=e['bundle_complete'];payload=e['bundle']['path']
            core=marker_descriptor(d['path'],d['sha256'],payload,'STV source RR/S/aligned training bundle')
            base=SOURCE+'/tasks/'+tid;mk=base+'/complete.json'
            canon=marker_descriptor(mk,srcmodels['files'][mk],base+'/materials.pt','MPB source canonical fixed4 risks')
            nativet=4.;legacy_parent_t=None
        else:
            e=out['entries'][tid];d=e['material_bundle']
            core=marker_descriptor(d['complete'],d['complete_sha256'],d['path'],'MGD outer RR/P/G training bundle')
            base=OUTER+'/roles/'+tid;mk=base+'/complete.json'
            canon=marker_descriptor(mk,outmodels['files'][mk],base+'/materials.pt','H1 canonical fixed4 full risks')
            nativet=float(e['legacy_t']);legacy_parent_t=nativet
            sd=e['strong_bundle'];core['strong_bundle']=marker_descriptor(sd['complete'],sd['complete_sha256'],sd['path'],'PSD original S640 training cache')
        entries[tid]=dict(core=core,canonical=canon,native_t=nativet,legacy_parent_t=legacy_parent_t,
            source_post_identity=package_identity(s,'source-post'),C_identity=package_identity(s,'C-post'),
            source_pre_identity=package_identity(s,'source-pre'),P_N=native(s,'P'),G_N=native(s,'G'),
            refs=refs(s,srcmodels if level=='source' else outmodels),level=level)
        if level=='outer' and nativet==4.:
            # The original CC1 G-small endpoint is already a direct member of
            # CMA's inherited frozen index. This is not a new hash whitelist.
            base=CC+'/models/outer/'+tid+'/CC-G-V';mp,sp=base+'.pt',base+'.json'
            md=parent(sp,oldindex['files'],'original native-t4 G-small sidecar',True)
            model=parent(mp,oldindex['files'],'original native-t4 G-small opaque parameters')
            c.require(md['arm']=='CC-G-V' and md['role_id']==tid and md['training_rows']==2944 and
                      float(md['t'])==float(md['optimizer']['t'])==4. and md['optimizer']['accepted'] and
                      md['optimizer']['dimensions']==167 and md['sha256']==model['sha256'] and
                      isinstance(md['training_fingerprint'],str) and len(md['training_fingerprint'])==64,
                      'authenticated original complete G-small fixed4 risk')
            entries[tid]['refs']['G-LP4']=dict(**model,metadata_path=sp,metadata_sha256=fixed[sp],
                accepted=True,rfd_arm='G-LP4',origin_arm='CC-G-V',signature_kind='CC1-shape-dtype-t',
                producer_metadata=md,parent_global_path=CMA+'/manifests/frozen-asset-index.json',
                parent_global_sha256=fixed[CMA+'/manifests/frozen-asset-index.json'],
                parent_direct_membership=True,original_risk_replay_required=True)
        if len(entries)%20==0:c.event(operation='RFD1_inventory_scope',completed=len(entries),scopes=180,numerical=False)
    pilot=[tid for tid in src['pilot_source_ids']]+list(out['pilot_ids'])
    c.require(len(pilot)==len(set(pilot))==28,'fixed12 source and16 outer structural pilots')
    numerical=deepcopy(out['numerical_source_sha256'])
    for key in ['eval/position_shape_discriminative_readout/numeric.py','eval/rff_branch_degradation_rbd1/solver.py','eval/role_asymmetric_transfer_v1/solver_v4.py']:
        c.require(key in numerical,'historical NR2 source authority');add(key,numerical[key],'original NR2 source');c.checked(c.ROOT/key,numerical[key],'original NR2 source')
    return dict(experiment='RFD1',version='RFD1-P0-P2-closed-training-v1',workspace_root=str(c.ROOT),scopes=scopes,
        source_tasks=[s for s in scopes if s['level']=='source'],roles=[s for s in scopes if s['level']=='outer'],
        pilot_ids=pilot,pilot_source_ids=src['pilot_source_ids'],pilot_role_ids=out['pilot_ids'],
        entries=entries,fixed=fixed,authority_inventory=authorities,numerical_source_sha256=numerical,
        source_anchors={k:dict(path=p,sha256=h) for k,(p,h) in ANCHORS.items()},
        labels=out['labels'],arms=list(c.ARMS),M=8,t=4.,lambda_x=.0025,bias_regularized=False,
        expected_scopes=180,expected_reuse_candidates=sum(len(e['refs']) for e in entries.values()),
        optional_outer_G_LP4_reuse_candidates=sum('G-LP4' in e['refs'] for e in entries.values()),
        expected_logical_endpoints=3780,
        source_endpoints=2520,outer_endpoints=1260,pilot_logical_endpoints=588,
        source_new_small_LP_is_analogue=True,outer_native_t_preserved=True,full_authorized=False,
        actual_H_allowed=False,source_query_allowed=False,H_pre_allowed=False,query_pre_allowed=False,
        target_U_training_allowed=False,new_generation=False,new_kernel_loads=False,new_native_reads=False,
        old_results_and_stops_preserved=True)
