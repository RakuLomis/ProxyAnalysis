"""STV1 P0: completed-producer metadata, no numerical payload decoding."""
from common import *
import common

RBD_REPORT_SHA='2db4b140e27df87fbcf55c2040075c66cb76fc7830bb91477b8b831c2ab4ffd7'
RBD_MODEL_SHA='cfd1be1e0c1c1b160296fccfcf8842bf1209f8e26596bd0c09d4b276de6fe094'
PILOTS=['main/f0/shadowsocks/G0/outer','main/f0/vless/G0/outer','main/f0/trojan/G0/outer',
        'main/f0/vmess/G0/outer','main/f1/vless/G2/outer','main/f0/shadowsocks/G1/outer']

def content_label(value):
    if isinstance(value,int) and not isinstance(value,bool):
        require(0<=value<len(LABELS),'STV1 invalid historical class index');return LABELS[value]
    require(isinstance(value,str) and value in LABELS,'STV1 invalid historical business label');return value

def register():
    guard()
    if fs(OUT/'contract-seal.json').exists():return contract()
    require(not fs(OUT/'contract.json').exists(),'STV1 unsealed contract must be inspected')
    fixed={};numeric={};origins=[]
    def add(path,expected,authority,verify=True):
        key=rel(path);expected=digest(expected)
        require(key not in fixed or fixed[key]==expected,'STV1 conflicting producer identity '+key)
        if verify:checked(path,expected,authority)
        fixed[key]=expected;origins.append(dict(path=key,sha256=expected,authority=authority,payload_hashed=verify))
        return expected
    def meta(path,expected,authority):
        add(path,expected,authority);return read(path)
    rd=meta(RBD/'full/reports/complete.json',RBD_REPORT_SHA,'previously verified completed RBD1 report')
    require(rd['passed'] and rd['full_experiment_complete'],'RBD1 completed')
    rc=read(RBD/'full/completion.json')
    require(rc['passed'] and rc['report_receipt_sha256']==RBD_REPORT_SHA and rc['roles']==60,'RBD1 final completion identity')
    rfull=meta(RBD/'full/contract.json',rc['full_contract_sha256'],'completed RBD1 contract')
    parent=meta(ROOT/rfull['parent_contract'],rfull['parent_contract_sha256'],'RBD1 certified PSD1 full contract')
    pm_path=PSD/'full/models-complete.json'
    pm=meta(pm_path,rfull['fixed'][rel(pm_path)],'certified PSD1 global model/material authority')
    rm=meta(RBD/'full/models-complete.json',RBD_MODEL_SHA,'certified RBD1 diagnostic authority')
    require(pm['passed'] and rm['passed'],'old scientific barriers accepted')
    roles=parent['roles'];tasks=parent['source_tasks'];byid={r['id']:r for r in roles}
    require(len(roles)==60 and len(tasks)==120,'STV1 original roles/source tasks')
    # Historical PTP contract certifies the old CC1 scientific contract.
    ptp_path=ROOT/'outputs/paired-prototype-transfer-20261024/run-01/manifests/contract.json'
    ptp=meta(ptp_path,parent['fixed'][rel(ptp_path)],'PSD1 inherited PTP contract')
    ccpath=CC/'manifests/contract.json'
    cc=meta(ccpath,ptp['fixed'][rel(ccpath)],'PTP certified original CC1 rules')
    source_barrier=CC/'source-models-complete.json';source_models=read(source_barrier)
    require(source_models['passed'] and source_models['rules_contract_sha256']==sha(ccpath)
        and set(source_models['task_ids'])=={s['id'] for s in tasks},'CC1 completed 120-source producer')
    # Its producer map supplies the expected pool bytes; never self-certify tensors.
    add(source_barrier,sha(source_barrier),'completed CC1 source producer file map; enclosing digest not inherited')
    sampling={}
    for name in ['context.py','feasible_connection.py','center.py','sampler.py','representation.py','gpu_representation.py']:
        path=ROOT/'eval/context_conditional_channel'/name;expected=parent['fixed_source_sha256'][rel(path)]
        require(cc['source_sha256'][rel(path)]==expected,'CC1/PSD1 sampling source agreement')
        add(path,expected,'original CC1 certified mathematical source');sampling[name]=dict(path=rel(path),sha256=expected)
    pdone=meta(PSD/'full/completion.json',rfull['fixed'][rel(PSD/'full/completion.json')],'certified completed PSD1 anchor')
    pmanifest=meta(ROOT/pdone['training_source_manifest'],pdone['training_source_manifest_sha256'],'PSD1 original training source')
    rmanifest=meta(ROOT/rfull['source_manifest'],rfull['source_manifest_sha256'],'RBD1 original training source')
    anchors={}
    for key,authority in [('eval/position_shape_discriminative_readout/numeric.py',pmanifest['source_files']),
                          ('eval/rff_branch_degradation_rbd1/solver.py',rmanifest['source_files']),
                          ('eval/role_asymmetric_transfer_v1/solver_v4.py',rfull['fixed'])]:
        expected=digest(authority[key]);add(ROOT/key,expected,'original certified NR2 implementation');anchors[key]=expected
    ledger_inputs={}
    for r in roles:
        p=RBD/'diagnostics'/r['id']/'complete.json';expected=rm['files'][rel(p)]
        done=meta(p,expected,'RBD1 accepted training-only diagnostic scope')
        require(done['passed'] and done['role_id']==r['id'] and done['nested_checks']==30,'RBD1 diagnostic identity')
        ledger_inputs[r['id']]=dict(complete=rel(p),complete_sha256=expected)
    entries={};reuse_rows=[];query_contents=set();qdeploy=set();old_t_counts={}
    for s in tasks:
        guard();rid=s['id'];par=byid[s['parent_role_id']]
        require(s['kind']=='source' and len(s['sources'])==2 and len(s['train_contents'])==18
            and len(s['C_contents'])==12 and len(s['U_contents'])==6 and len(s['validation_contents'])==6
            and set(s['train_contents']).isdisjoint(s['validation_contents'])
            and (set(s['train_contents'])|set(s['validation_contents']))==set(par['train_contents'])
            and not set(par['validation_contents'])&(set(s['train_contents'])|set(s['validation_contents']))
            and s['excluded_deployment']==par['target'] and s['query_deployment'] not in s['sources']
            and s['excluded_deployment'] not in [*s['sources'],s['query_deployment']], 'STV1 source content/deployment isolation')
        query_contents.update(s['validation_contents']);qdeploy.update((s['query_deployment'],c) for c in s['validation_contents'])
        prep=PSD/'selection/prepared'/rid/'complete.json'
        pr=meta(prep,pm['files'][rel(prep)],'PSD1 accepted source prepared scope')
        require(pr['passed'] and pr['source_task_id']==rid and pr['train_contents']==sorted(s['train_contents'])
            and pr['query_contents']==sorted(s['validation_contents']),'source prepared metadata closure')
        bp=prep.parent/'bundle.pt';add(bp,pr['files'][rel(bp)],'source prepared direct producer member',False)
        numeric[rel(bp)]=fixed[rel(bp)];old_t_counts[str(float(pr['parent_t']))]=old_t_counts.get(str(float(pr['parent_t'])),0)+1
        entry=dict(prepared=dict(path=rel(bp),sha256=fixed[rel(bp)],complete=rel(prep),complete_sha256=sha(prep)),kernels={},packages={},reuse_candidates=[])
        for kind in ['P','G']:
            kp=CC/'kernels'/rid/kind/'complete.json';kr=meta(kp,source_models['files'][rel(kp)],'CC1 global source kernel member')
            pool=kp.parent/'pool.pt';side=pool.with_suffix('.json');side_meta=read(side)
            require(kr['passed'] and kr['task_id']==rid and kr['kind']==kind and side_meta['sha256']==kr['files'][rel(pool)]
                and side_meta['input_sha256']==kr['input_sha256'],'source pool producer/sidecar agreement')
            add(pool,kr['files'][rel(pool)],'CC1 global/source kernel direct payload',False)
            add(side,sha(side),'CC1 pool sidecar matches direct payload; legacy sidecar digest not enclosed')
            numeric[rel(pool)]=fixed[rel(pool)]
            entry['kernels'][kind]=dict(complete=rel(kp),complete_sha256=sha(kp),pool=dict(path=rel(pool),sha256=fixed[rel(pool)]),
                metadata_path=rel(side),metadata_sha256=sha(side))
        # Original package is a scoped completed CC1 producer, not a new projection.
        path=CC/'packages'/rid/'source-pre-flow.parquet';side=path.with_suffix('.package.json');info=read(side)
        require(info['role_id']==rid and info['kind']=='source-pre-flow' and info['rows']>0
            and set(info['columns'])=={'visit_token','protocol','content_id','label_id',*ATOMIC},'CC1 source-only pre-flow package schema')
        add(side,sha(side),'completed CC1 source pre-flow producer sidecar; enclosing digest not inherited')
        add(path,info['sha256'],'completed scoped source-pre-flow sidecar',False);numeric[rel(path)]=info['sha256']
        entry['packages']['source-pre-flow']=dict(path=rel(path),sha256=info['sha256'],metadata_path=rel(side),metadata_sha256=sha(side),
            rows=info['rows'],columns=info['columns'])
        # No query payload or label is read to register expected coverage.
        for name in ['source-query-post','source-query-label']:
            e=dict(parent['packages'][rid][name]);p=ROOT/e['path'];side=ROOT/e['metadata_path']
            inf=meta(side,parent['fixed'][rel(side)],'certified query metadata only; payload remains gated')
            require(inf['role_id']==rid and inf['kind']==name and inf['rows']==24 and inf['sha256']==e['sha256'], 'future query package scope')
            entry['packages'][name]=e
        mp=PSD/'selection'/par['id']/'models-complete.json'
        # Cached per-parent authority is small enough; checked() avoids repeated hashes.
        mr=meta(mp,pm['files'][rel(mp)],'PSD1 source candidate producer')
        for e in mr['registry']:
            if e['source_task_id']!=rid or float(e['kappa'])!=1.:continue
            model=ROOT/e['path'];side=model.with_suffix('.json')
            md=meta(side,mr['files'][rel(side)],'accepted RR/S source model sidecar')
            require(md['sha256']==e['sha256'] and md['optimizer']['accepted'],'source model accepted identity')
            item=dict(e,metadata_path=rel(side),metadata_sha256=sha(side),candidate_compatible_metadata=float(md['t'])==4.,
                rejection_reason=None if float(md['t'])==4. else 'historical_t_not_four')
            entry['reuse_candidates'].append(item);add(model,e['sha256'],'PSD1 candidate producer member',False);numeric[rel(model)]=e['sha256']
            reuse_rows.append(dict(source_task_id=rid,material=e['reference'],seed=e['seed'],path=e['path'],old_t=float(md['t']),
                kappa=1.,metadata_compatible=float(md['t'])==4.,numerical_fingerprint_replay_pending=True))
        require(len(entry['reuse_candidates'])==6,'source RR/S three frequency candidate inventory')
        entries[rid]=entry
    require(len(query_contents)==18 and len(qdeploy)==72,'source metadata expected 18 contents and 72 deployment/content cells')
    labels=parent['content_labels'];qlabels={c:content_label(labels[c]) for c in sorted(query_contents)}
    require(all(sum(v==lab for v in qlabels.values())==3 for lab in LABELS),'three query contents per business from existing task metadata')
    pilotids=[s['id'] for s in tasks if s['parent_role_id'] in PILOTS];require(len(pilotids)==12,'fixed twelve source pilot tasks')
    cfg=dict(passed=True,experiment='STV1',version='STV1-pilot-v1',plan_sha256=sha(PLAN),roles=roles,source_tasks=tasks,
        source_entries=entries,ledger_inputs=ledger_inputs,sampling_sources=sampling,source_anchors=anchors,
        fixed={**fixed,**anchors},numeric_inputs=numeric,pilot_role_ids=PILOTS,pilot_source_ids=pilotids,
        seeds=list(SEEDS),t=4.,kappa=1.,M=8,materials=list(MATERIALS),readouts=['L','J','F'],
        hard_seconds=3600.,reserve_seconds=120.,full_authorized=False,query_numeric_allowed=False,
        full_proposed_hard_seconds=28800.,full_proposed_gate_seconds=23040.,bootstrap_draws=10000,bootstrap_seed=2026102803,
        expected_query_contents=sorted(query_contents),query_content_labels_from_prior_metadata=qlabels,
        expected_query_visits=288,expected_source_tasks=120,expected_scientific_endpoints=3360,
        metadata_compatible_old_J=sum(v['metadata_compatible'] for v in reuse_rows),old_parent_t_counts=old_t_counts,
        actual_H_allowed=False,source_query_pre_allowed=False,target_U_training_allowed=False,
        retained_historical_audit_gaps=['CC1 source global model receipt binds rules contract but has no inherited enclosing digest',
            'CC1 source-pre-flow and pool sidecar enclosing digests not in later PSD1 inventory; direct producer expected payload digests retained; new scope/schema checks required'],
        no_new_kernel_fit=True,no_outer_models_for_source_query=True)
    ap=OUT/'asset-origin-inventory.json';write(ap,dict(passed=True,origins=origins,metadata_only=True,tensor_decodes=0,query_payload_reads=0))
    save(pd.DataFrame(reuse_rows),OUT/'reuse-metadata-inventory.parquet')
    write(OUT/'contract.json',cfg);write(OUT/'contract-seal.json',dict(passed=True,sha256=sha(OUT/'contract.json')))
    common._CFG=cfg
    seal(OUT/'P0-complete.json',[OUT/'contract.json',OUT/'contract-seal.json',ap,OUT/'reuse-metadata-inventory.parquet'],
        metadata_only=True,roles=60,source_tasks=120,pilot_tasks=12,numerical_payload_decodes=0,
        expected_query_contents=18,expected_query_visits=288,metadata_compatible_old_J=cfg['metadata_compatible_old_J'],
        historical_audit_gaps_retained=True,actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
    progress('P0_complete',source_tasks=120,expected_query_contents=18,metadata_compatible_old_J=cfg['metadata_compatible_old_J'])
    return cfg
