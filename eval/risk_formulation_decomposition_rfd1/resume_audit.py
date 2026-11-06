"""RFD1 recovery inventory: JSON and opaque SHA only, never tensor decoding.

The old execution and stop snapshots remain immutable. This audit creates
new evidence below the caller's recovery namespace and writes no budget.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import time
import common as c

OLD_FULL='outputs/risk-formulation-decomposition-rfd1/run-01/full'
RESOURCE='outputs/risk-formulation-decomposition-rfd1/run-01/contract.json'
ORIGINAL_RESOURCE_SHA='5c69d54074f6803a3c5ce1c7e80dcf7b9f2ac4489271cedb8b0bae527e1855ea'
ORIGINAL_FULL_SHA='41dfba70e741d2700683b6c1a9540bbfda7c8c8d3ba6641014509f416f718dac'
ORIGINAL_EXECUTION_SHA='0f55a3023aaf7f69820b2f4b6cbf38f5fd71205f9b09a57bc2d0ecaf226bdbe0'
SCIENCE=('assets.py','inventory.py','risk_builder.py','readouts.py','pipeline.py')


def run(outdir):
    """Authenticate compatible complete/partial endpoints, without fitting.

    Returns the sealed summary and exact remaining endpoint identities.
    guard() is supplied by the surrounding recovery budget controller.
    """
    started=time.perf_counter();outdir=c.fs(outdir)
    expected_root=c.fs(c.OUT/'full/recovery-rr1').resolve()
    c.require(outdir.resolve().is_relative_to(expected_root),'recovery audit output confined to full/recovery-rr1')
    outdir.mkdir(parents=True,exist_ok=True);hashes={};members={};read_metadata=[]

    def relative(path):return c.rel(path)
    def path(key):
        c.require(isinstance(key,str) and not Path(key).is_absolute() and '..' not in Path(key).parts,
                  'canonical inherited audit member path')
        p=c.ROOT/key
        c.require(p.resolve().is_relative_to(c.ROOT),'audit member inside workspace')
        c.require(not any(v in key.lower() for v in ['/h-pre','/source-query-pre','/target-u']),
                  'forbidden pre or target-U route')
        return c.fs(p)
    def checked(key,expected):
        c.guard();p=path(key)
        c.require(isinstance(expected,str) and len(expected)==64 and p.is_file(),'existing expected-SHA member '+key)
        stat=p.stat();stamp=(stat.st_size,stat.st_mtime_ns)
        if key in hashes:
            old,actual=hashes[key];c.require(old==stamp,'immutable audit member changed '+key)
        else:
            result=hashlib.sha256()
            with p.open('rb') as stream:
                for block in iter(lambda:stream.read(1024*1024),b''):c.guard();result.update(block)
            actual=result.hexdigest();after=p.stat()
            c.require(stamp==(after.st_size,after.st_mtime_ns),'member changed while hashing '+key)
            hashes[key]=(stamp,actual)
        c.require(actual==expected,'recovery member SHA differs from original evidence '+key)
        members[key]=expected;return p
    def read(key,expected=None):
        p=checked(key,expected) if expected else path(key)
        value=json.loads(p.read_text(encoding='utf-8-sig'));c.require(isinstance(value,dict),'metadata object '+key)
        read_metadata.append(key);return value
    def direct(key,receipt):
        c.require(key in receipt['files'],'exact receipt direct member '+key)
        expected=receipt['files'][key]
        return expected['sha256'] if isinstance(expected,dict) else expected
    def audit_receipt(key,expected=None):
        receipt=read(key,expected);c.require(receipt.get('passed') is True,'accepted original receipt '+key)
        for member,h in receipt['files'].items():checked(member,h['sha256'] if isinstance(h,dict) else h)
        return receipt

    # The two original contract digests and executed-source digest are carried
    # from the already sealed Full run. No newly observed hash grants a payload
    # capability and no historical whitelist is expanded here.
    seal_key=OLD_FULL+'/contract-seal.json';seal=read(seal_key)
    c.require(seal.get('passed') is True and seal.get('full_authorized') is True and
              direct(RESOURCE,seal)==ORIGINAL_RESOURCE_SHA and
              direct(OLD_FULL+'/contract.json',seal)==ORIGINAL_FULL_SHA,
              'old full seal binds the original authorized resource/full contracts')
    seal=audit_receipt(seal_key)
    resource=read(RESOURCE,ORIGINAL_RESOURCE_SHA)
    cfg=read(OLD_FULL+'/contract.json',ORIGINAL_FULL_SHA)
    c.require(cfg['full_authorized'] is True and cfg['hard_seconds']==28800. and cfg['gate_seconds']==23040. and
              cfg['expected_models']==3780 and cfg['expected_predictions']==90720 and
              cfg['H_pre_allowed'] is False and cfg['query_pre_allowed'] is False and
              cfg['target_U_training_allowed'] is False,'unchanged original full scope/budget/permissions')
    execution_key=cfg['execution_source_manifest']
    c.require(cfg['execution_source_manifest_sha256']==ORIGINAL_EXECUTION_SHA and
              direct(execution_key,seal)==ORIGINAL_EXECUTION_SHA,'original executed-source authority')
    execution=read(execution_key,ORIGINAL_EXECUTION_SHA)
    c.require(execution['passed'] is True,'original executed snapshot accepted')
    original_source={};scientific={}
    for filename,h in execution['files'].items():
        c.require(Path(filename).name==filename and filename.endswith('.py'),'closed executed Python filename')
        sourcekey=execution['snapshot']+'/'+filename;checked(sourcekey,h);original_source[filename]=h
        if filename in SCIENCE:
            live='eval/risk_formulation_decomposition_rfd1/'+filename;checked(live,h);scientific[live]=h
    c.require(set(SCIENCE)<=set(original_source),'all scientific modules are frozen in the original execution')
    for key,h in cfg['numerical_source_sha256'].items():checked(key,h);scientific[key]=h
    for name in ('plan/RFD1_arm_manifest_v1_repo.json',):
        checked(name,resource['manifest_sha256']);scientific[name]=resource['manifest_sha256']
    c.require(len(cfg['scopes'])==len({s['id'] for s in cfg['scopes']})==180 and
              len(cfg['arms'])==len(set(cfg['arms']))==21,'original180scope21arm registry')
    arms=tuple(cfg['arms']);rows=[];remaining=[];partial=[]

    def endpoint_receipt(scope,arm,done_key,expected=None,preparation=None):
        receipt=audit_receipt(done_key,expected)
        base=done_key.removesuffix('.complete.json');mp,sp=base+'.pt',base+'.json'
        c.require(set(receipt['files'])=={mp,sp},'owned endpoint receipt only model and sidecar')
        md=read(sp,direct(sp,receipt))
        c.require(receipt.get('scope_id')==scope['id'] and receipt.get('arm')==arm and
                  receipt.get('contract_sha256')==ORIGINAL_RESOURCE_SHA and
                  md.get('contract_sha256')==ORIGINAL_RESOURCE_SHA and md.get('scope_id')==scope['id'] and
                  md.get('arm')==arm and receipt.get('fingerprint')==md.get('fingerprint') and
                  md.get('sha256')==direct(mp,receipt) and md.get('optimizer',{}).get('accepted') is True and
                  md.get('risk_audit',{}).get('accepted') is True and
                  float(md['optimizer']['t'])==4. and md['optimizer']['dimensions']==167,
                  'same-scope accepted complete original numerical endpoint')
        if preparation is not None:
            c.require(md['fingerprint']==preparation['risk_signatures'][arm],
                      'owned endpoint exact ordered-risk signature from original preparation')
        return dict(scope_id=scope['id'],level=scope['level'],arm=arm,
            path=mp,sha256=direct(mp,receipt),metadata_path=sp,metadata_sha256=direct(sp,receipt),
            complete_path=done_key,complete_sha256=c.sha(path(done_key)),fingerprint=md['fingerprint'],
            training_rows=md['training_rows'],optimizer_accepted=True,risk_accepted=True,
            reuse_kind='accepted-original-RFD1-endpoint',independent_original_risk_replay_required=True)

    for i,scope in enumerate(cfg['scopes']):
        c.guard();sid=scope['id'];directory='outputs/risk-formulation-decomposition-rfd1/run-01/scopes/'+sid
        marker=directory+'/complete.json';prepkey=directory+'/preparation.json'
        expected_refs=cfg['entries'][sid]['refs'];new_arms=[a for a in arms if a not in expected_refs]
        row=dict(scope_id=sid,level=scope['level'],expected_arms=list(arms),
                 old_reference_arms=list(expected_refs),expected_new_arms=new_arms,
                 directory_exists=path(directory).is_dir(),complete=False)
        if path(marker).exists():
            receipt=audit_receipt(marker)
            c.require(receipt.get('scope_id')==sid and receipt.get('level')==scope['level'] and
                      receipt.get('models')==21 and receipt.get('contract_sha256')==ORIGINAL_RESOURCE_SHA and
                      receipt.get('owned_scientific_models')==len(new_arms) and receipt.get('old_reused')==len(expected_refs),
                      'compatible accepted complete scope header')
            prep=read(prepkey,direct(prepkey,receipt))
            c.require(prep['passed'] and prep['scope_id']==sid and prep['contract_sha256']==ORIGINAL_RESOURCE_SHA and
                      set(prep['risk_signatures'])==set(arms) and set(prep['old_reference_arms'])==set(expected_refs),
                      'scope preparation identities and ordered-risk signatures')
            registry_key=directory+'/registry.json';registry=read(registry_key,direct(registry_key,receipt))['endpoints']
            c.require(len(registry)==21 and len({e['arm'] for e in registry})==21 and
                      {e['arm'] for e in registry}==set(arms),'all21 accepted scope registry identities')
            own=[];old=[]
            for e in registry:
                arm=e['arm'];c.require(e.get('accepted') is True and e.get('risk_audit',{}).get('accepted') is True,
                                      'qualified original registry endpoint')
                for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:
                    c.require(direct(e[pk],receipt)==e[hk],'registry parameter/sidecar direct expected SHA')
                if arm in new_arms:
                    c.require(e['new_scientific_model'] is True,'owned endpoint classified as new science')
                    key=e['path'].removesuffix('.pt')+'.complete.json'
                    own.append(endpoint_receipt(scope,arm,key,direct(key,receipt),prep))
                else:
                    descriptor=expected_refs[arm]
                    c.require(e['new_scientific_model'] is False and all(e[k]==descriptor[k] for k in
                              ['path','sha256','metadata_path','metadata_sha256']),
                              'historical reference remains exact certified original descriptor')
                    md=read(e['metadata_path'],e['metadata_sha256'])
                    c.require(md['optimizer']['accepted'] is True and float(md['optimizer']['t'])==4. and
                              md['optimizer']['dimensions']==167 and md.get('sha256',e['sha256'])==e['sha256'],
                              'accepted same-coordinate original historical reference metadata')
                    old.append(dict(arm=arm,path=e['path'],sha256=e['sha256'],
                        metadata_path=e['metadata_path'],metadata_sha256=e['metadata_sha256'],
                        historical_fingerprint=deepcopy(e.get('historical_fingerprint'))))
            row.update(complete=True,receipt_path=marker,receipt_sha256=c.sha(path(marker)),
                accepted_new_endpoints=own,accepted_old_references=old,remaining_new_arms=[])
        else:
            prep=None
            if path(prepkey).exists():
                prep=read(prepkey)
                c.require(prep['passed'] and prep['scope_id']==sid and prep['contract_sha256']==ORIGINAL_RESOURCE_SHA and
                          set(prep['risk_signatures'])==set(arms) and set(prep['old_reference_arms'])==set(expected_refs),
                          'compatible partial preparation has all original signatures')
                members[prepkey]=c.sha(path(prepkey))
            own=[]
            for arm in new_arms:
                key=directory+'/models/'+arm+'.complete.json'
                if path(key).exists():
                    c.require(prep is not None,'partial endpoint cannot exist without source preparation')
                    item=endpoint_receipt(scope,arm,key,preparation=prep);own.append(item);partial.append(item)
            complete_arms={e['arm'] for e in own};pending=[a for a in new_arms if a not in complete_arms]
            for arm in pending:remaining.append(dict(scope_id=sid,level=scope['level'],arm=arm))
            modeldir=path(directory+'/models')
            files=[relative(p) for p in sorted(modeldir.glob('*')) if p.is_file()] if modeldir.exists() else []
            qualified_files={p for e in own for p in [e['path'],e['metadata_path'],e['complete_path']]}
            row.update(partial_preparation_passed=prep is not None,accepted_new_endpoints=own,
                accepted_old_references=[],remaining_new_arms=pending,
                unsealed_or_orphan_model_files=[p for p in files if p not in qualified_files])
        rows.append(row)
        if (i+1)%30==0:c.event(operation='RFD1_RR1_metadata_reuse_audit',completed_scopes=i+1,total_scopes=180,
                              numerical=False,opaque_SHA_only=True)

    snapshot_files=[];snapshot_rows=[]
    snapkeys=[OLD_FULL+'/'+v for v in ['budget/latest.json','progress.json','forecast.json']]
    # Original session logs are source evidence. Their native truncated tail
    # remains exactly as observed; no new end event is fabricated.
    latest_key=OLD_FULL+'/budget/latest.json'
    latest=read(latest_key) if path(latest_key).exists() else {}
    old_session=latest.get('session')
    if old_session:
        c.require(isinstance(old_session,str) and len(old_session)==32 and
                  all(v in '0123456789abcdef' for v in old_session),'original stopped session identity')
        old_log='outputs/risk-formulation-decomposition-rfd1/run-01/logs/'+old_session+'.jsonl'
        c.require(path(old_log).is_file(),'old session access/progress log remains available')
        snapkeys.append(old_log)
    for key in snapkeys:
        src=path(key)
        if not src.exists():continue
        payload=src.read_bytes();h=hashlib.sha256(payload).hexdigest()
        name=('full/'+key[len(OLD_FULL)+1:] if key.startswith(OLD_FULL+'/') else 'logs/'+Path(key).name)
        target=outdir/'original-stop-snapshot'/name
        if target.exists():c.require(target.read_bytes()==payload,'unequal previous immutable stop snapshot')
        else:c.atomic(target,payload)
        snapshot_files.append(target);snapshot_rows.append(dict(source=key,snapshot=relative(target),sha256=h,bytes=len(payload)))

    completed=[r for r in rows if r['complete']]
    accepted_owned=sum(len(r['accepted_new_endpoints']) for r in rows)
    total_new=sum(21-len(cfg['entries'][s['id']]['refs']) for s in cfg['scopes'])
    c.require(accepted_owned+len(remaining)==total_new,'all original newly fitted identities partition into accepted or remaining')
    top={name:path(OLD_FULL+'/'+name).exists() for name in ['models-complete.json','predictions-complete.json',
        'scoring/complete.json','statistics/complete.json','independent/complete.json','science-complete.json','complete.json']}
    summary=dict(passed=True,version='RFD1-RR1-opaque-reuse-audit-v1',scopes=180,
        complete_scopes=len(completed),complete_by_level={k:sum(r['level']==k for r in completed) for k in ['source','outer']},
        accepted_complete_logical_endpoints=21*len(completed),
        accepted_complete_new_endpoints=sum(len(r['accepted_new_endpoints']) for r in completed),
        accepted_complete_old_references=sum(len(r['accepted_old_references']) for r in completed),
        accepted_partial_new_endpoints=len(partial),accepted_owned_new_endpoints=accepted_owned,
        total_expected_new_endpoints=total_new,remaining_new_fits=len(remaining),
        old_reference_candidates=sum(len(cfg['entries'][s['id']]['refs']) for s in cfg['scopes']),
        original_contract_sha256=ORIGINAL_RESOURCE_SHA,original_full_contract_sha256=ORIGINAL_FULL_SHA,
        original_execution_sha256=ORIGINAL_EXECUTION_SHA,original_full_seal_sha256=c.sha(path(seal_key)),
        original_source_hashes=original_source,scientific_source_hashes=scientific,
        hashed_members=len(hashes),metadata_reads=len(read_metadata),top_gates=top,
        old_snapshot=snapshot_rows,production_tensor_decodes=0,model_loads=0,training=0,inference=0,
        H_reads=0,query_reads=0,target_U_training_numeric_reads=0,
        elapsed_seconds=time.perf_counter()-started,original_stop_and_audit_gaps_preserved=True)
    scoped=outdir/'scope-reuse-inventory.json';pending=outdir/'remaining-new-endpoints.json'
    partialpath=outdir/'accepted-partial-endpoints.json';authority=outdir/'opaque-member-audit.json'
    summarypath=outdir/'summary.json'
    c.immutable(scoped,dict(scopes=rows));c.immutable(pending,dict(remaining_new_endpoints=remaining))
    c.immutable(partialpath,dict(accepted_partial_endpoints=partial))
    c.immutable(authority,dict(passed=True,files=members,metadata_paths=read_metadata,opaque_SHA_only=True))
    c.immutable(summarypath,summary)
    receiptpath=outdir/'complete.json'
    c.seal(receiptpath,[scoped,pending,partialpath,authority,summarypath,*snapshot_files],
           version=summary['version'],scopes=180,complete_scopes=len(completed),
           accepted_partial_new_endpoints=len(partial),remaining_new_fits=len(remaining),new_training=False)
    return dict(passed=True,summary=summary,scopes=rows,
        remaining_scopes=[s for s in cfg['scopes'] if not next(r for r in rows if r['scope_id']==s['id'])['complete']],
        remaining_new_endpoints=remaining,partial_accepted_endpoints=partial,
        scientific_source_hashes=scientific,original_contract_sha256=ORIGINAL_RESOURCE_SHA,
        original_full_contract_sha256=ORIGINAL_FULL_SHA,old_snapshot=snapshot_rows,
        complete_path=relative(receiptpath),complete_sha256=c.sha(receiptpath),files=c.read(receiptpath)['files'])
