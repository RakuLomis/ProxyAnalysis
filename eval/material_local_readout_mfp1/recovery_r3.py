"""MFP1 full-r3 metadata-only recovery from the independently closed R2 stop.

The144 heads are fully represented by four certified scope receipts.  No old
query, model tensor or kernel is decoded.  New budget policy is a controller
contract; this module preserves the previous forecast rejection unchanged.
"""
from __future__ import annotations
import ast
from copy import deepcopy
import hashlib
import os
os.environ.setdefault('MFP1_OUTPUT_RELATIVE','outputs/material-local-readout-mfp1/run-03')
from pathlib import PurePosixPath
import sys
import time
import types
import common as c

OLD='outputs/material-local-readout-mfp1/run-03/full-r2'
ANCHOR=dict(path=OLD+'/stop-closeout/complete.json',
            sha256='ac5ec9b24817b46a16a27e073d65056e80dbb0673560281e67c4b3b1d40d9f24')
RECOVERY=c.OUT/'full-r3/recovery'
MATH=('local_basis.py','post_context.py','convex_head.py','risk_adapter.py')
ENGINE=('bounded_hessian.py','resource_runtime.py')


def key(e):return (e['scope_id'],e['arm'],int(e['seed']),int(e['kappa']))


def _canonical(name):
    c.require(isinstance(name,str) and name and '\\' not in name and ':' not in name,'canonical R3 inherited path')
    p=PurePosixPath(name)
    c.require(not p.is_absolute() and str(p)==name and not any(v in ('','.','..') for v in name.split('/')),
              'R3 inherited path alias rejected')
    c.require(not any(v in name.lower() for v in ('/h-pre','/h-post','/h-label','/source-query','/target-u','/kernel')),
              'R3 certification grants no evaluation/kernel sibling')
    return name


class Authority:
    def __init__(self):self.cache={};self.reads=[]
    def read(self,d,purpose,code=False):
        name=_canonical(d['path']);digest=d['sha256'];stamp=(name,digest)
        c.require(name.endswith('.py') if code else name.endswith('.json'),'only source/JSON metadata decoded')
        if stamp not in self.cache:
            p=c.checked(c.ROOT/name,digest,purpose)
            self.cache[stamp]=p.read_text(encoding='utf-8-sig') if code else c.read(p)
            c.event(operation='MFP1_R3_recovery_metadata_read',path=name,sha256=digest,purpose=purpose,
                    numerical=False,tensor_decodes=0,source_query_reads=0,H_reads=0)
        self.reads.append(dict(path=name,sha256=digest,purpose=purpose,numerical=False))
        return self.cache[stamp]
    def child(self,parent,name,purpose):
        c.require(name in parent.get('files',{}),'exact sealed R3 ancestor member '+name)
        return self.read(dict(path=name,sha256=parent['files'][name]),purpose)


def _ast_functions(text,names):
    nodes={n.name:n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
    c.require(set(names)<=set(nodes),'independent metadata checker functions present')
    return {name:hashlib.sha256(ast.dump(nodes[name],include_attributes=False).encode()).hexdigest() for name in names}


def _checker(a,source_descriptor,source,old_descriptor,old_source):
    """Match R2 checker AST, execute the already trusted pure-stdlib R1 checker.

    The R2 module has a new full_runtime import; it is inspected as source text
    and never imported.  Its endpoint checking functions must remain identical.
    """
    old_root=str(PurePosixPath(old_descriptor['path']).parent)
    root=str(PurePosixPath(source_descriptor['path']).parent)
    texts={}
    for name in ('verify_full.py','full_reuse.py'):
        texts[name]=a.read(dict(path=old_root+'/'+name,sha256=old_source['files'][name]),'trusted stdlib metadata checker source',code=True)
        current=a.read(dict(path=root+'/'+name,sha256=source['files'][name]),'R2 checker source AST only',code=True)
        functions=('_endpoint','_source_scope','_original_risk') if name=='verify_full.py' else ('_numeric',)
        c.require(_ast_functions(texts[name],functions)==_ast_functions(current,functions),
                  'same endpoint scientific qualification AST despite new runtime import '+name)
    reuse=c.load_module('_mfp1_R3_trusted_stdlib_full_reuse',c.ROOT/(old_root+'/full_reuse.py'),old_source['files']['full_reuse.py'])
    tree=ast.parse(texts['verify_full.py']);tries=[n for n in tree.body if isinstance(n,ast.Try)]
    c.require(len(tries)==1,'single trusted checker runtime import block')
    imports=[n for n in ast.walk(tries[0]) if isinstance(n,ast.ImportFrom)]
    c.require(imports and all(n.module in (None,'common','full_reuse') for n in imports),'only trusted common/reuse imports injected')
    tree.body=[n for n in tree.body if n is not tries[0]]
    module=types.ModuleType('_mfp1_R3_trusted_stdlib_verify_full');module.c=c;module.reuse=reuse
    module.__file__=str(c.ROOT/(old_root+'/verify_full.py'))
    exec(compile(tree,module.__file__,'exec'),module.__dict__)
    return module,dict(trusted_execution=old_descriptor,matched_R2_execution=source_descriptor,
                      functions=['_endpoint','_source_scope','_original_risk','_numeric'],R2_runtime_import_executed=False)


def _cohort(path):
    prefixes={
        'pilot':'outputs/material-local-readout-mfp1/run-03/scopes/',
        'original-full':'outputs/material-local-readout-mfp1/run-03/full/scopes/',
        'full-r1':'outputs/material-local-readout-mfp1/run-03/full-r1/scopes/',
        'full-r2':'outputs/material-local-readout-mfp1/run-03/full-r2/scopes/'}
    matched=[name for name,prefix in prefixes.items() if path.startswith(prefix)]
    c.require(len(matched)==1,'unique original scientific parameter namespace')
    return matched[0]


def _build(current_execution_descriptor=None):
    started=time.perf_counter();torch_preexisting='torch' in sys.modules;a=Authority()
    closed=a.read(ANCHOR,'latest independently closed R2 stop and verified report root')
    c.require(closed.get('passed') is True and closed.get('metadata_closed') is True
              and closed['accepted_scientific_candidates']==144 and closed.get('scientific_complete') is False,
              'closed144-head stop is not a completed classification experiment')
    independent=a.child(closed,OLD+'/stop-closeout/independent-endpoint-metadata.json','accepted independent R2 endpoint proof')
    c.require(independent.get('passed') is True and independent.get('Torch_imported') is False
              and independent['full_authorized_LOCAL']==144 and independent['full_authorized_OFF']==16
              and independent['accepted_bases']==12 and independent['source_query_reads']==0,
              'same independent144LOCAL/16OFF/12basis closure')
    budget_path=OLD+'/stop-closeout/budget-handoff-complete.json'
    budget=a.child(closed,budget_path,'latest closed activity including all repair/report time')
    c.require(budget.get('passed') is True and budget['charged_activity_seconds']==6499.5525460243225
              and budget.get('waiting_for_user_counts_as_activity') is False,'exact closed cumulative activity with no waiting charge')
    status=a.child(closed,OLD+'/final-status.json','preserved previous forecast stop')
    forecast=a.child(closed,OLD+'/budget/forecast-latest.json','preserved12h automatic forecast rejection')
    c.require(status['status']=='stopped_source_incomplete' and status['unique_candidates']==144
              and forecast.get('passed') is False and forecast['forecast_gate_seconds']==43200,
              'old automatic-gate stop remains unchanged')
    contract_path=OLD+'/contract.json';contract=a.child(closed,contract_path,'previous science and explicit resource contract')
    contract_sha=closed['files'][contract_path]
    c.require(contract['source_only'] and contract['actual_H_allowed'] is False
              and contract['source_query_pre_allowed'] is False and contract['target_U_training_numeric_allowed'] is False,
              'source-only authority unchanged')
    cfg=a.read(dict(path=contract['inventory_path'],sha256=contract['inventory_sha256']),'certified source120 inventory metadata')
    oldproof=a.read(dict(path=contract['recovery_proof_path'],sha256=contract['recovery_proof_sha256']),
                    'R2 frozen-source compatibility proof')
    source_descriptor=oldproof['current_execution'];source=a.read(source_descriptor,'accepted executed R2 frozen source')
    old_descriptor=oldproof['old_execution'];old_source=a.read(old_descriptor,'trusted metadata-only checker execution')
    c.require(oldproof['current_scientific_core_verified'] is True
              and source['source_sha256']==contract['source_sha256'],'R2 source and scientific core already accepted')
    checker,checker_proof=_checker(a,source_descriptor,source,old_descriptor,old_source)

    scientific={};bases={};off_map={};checks=[];scope_ids=[]
    for record in independent['scopes']:
        name=record['complete_path'];c.require(closed['files'].get(name)==record['complete_sha256'],'same direct source-scope digest')
        done=a.child(closed,name,'accepted complete R2 source scope');sid=done['scope_id'];scope_ids.append(sid)
        c.require(done.get('passed') is True and done['local_endpoints']==36 and done['off_endpoints']==4,'complete36LOCAL/4OFF scope')
        table=a.child(done,str(PurePosixPath(name).parent)+'/endpoint-registry.json','accepted R2 scope endpoint registry')
        for entry in [*table['local_endpoints'],*table['OFF_endpoints']]:
            c.require(entry['scope_id']==sid and entry['complete_path'] in done['files'],'endpoint direct source scope')
            c.checked(c.ROOT/entry['complete_path'],done['files'][entry['complete_path']],'direct accepted R2 endpoint marker')
            audit=checker._endpoint(entry,cfg,guard=c.guard,contract_sha=contract_sha)
            e=deepcopy(entry);k=key(e)
            e.update(reuse_origin='full-r2',new_fit_on_recovery=False,reuse_metadata_qualified=True,
                     numerical_replay_still_required=True,previous_full_authorization_contract_sha256=contract_sha)
            checks.append(dict(scope_id=sid,arm=e['arm'],seed=e['seed'],kappa=e['kappa'],passed=True,parameter=e['path']))
            if e['kappa']==0:
                c.require(k not in off_map,'unique16 OFF endpoint definition');off_map[k]=e;continue
            c.require(k not in scientific,'unique144 scientific endpoint definition')
            e['scientific_origin_cohort']=_cohort(e['path']);scientific[k]=e
            b={n:e[n] for n in ('basis_path','basis_sha256','basis_metadata_path','basis_metadata_sha256')}
            b.update(scope_id=sid,seed=e['seed'],rank=audit['rank']);bk=(sid,e['seed'])
            c.require(bk not in bases or bases[bk]==b,'same frozen basis across all risks/kappas');bases[bk]=b
    counts={name:sum(e['scientific_origin_cohort']==name for e in scientific.values())
            for name in ('pilot','original-full','full-r1','full-r2')}
    c.require(len(scientific)==144 and len(bases)==12 and len(off_map)==16 and len(set(scope_ids))==4
              and counts=={'pilot':72,'original-full':24,'full-r1':24,'full-r2':24},
              'all144 science=72+24+24+24;12basis;16OFF;no pending old pilot')

    current=None;current_verified=False;math_ast={};engine_hashes={}
    source_root=str(PurePosixPath(source_descriptor['path']).parent)
    if current_execution_descriptor is not None:
        current=a.read(current_execution_descriptor,'new frozen R3 source handoff')
        current_root=str(PurePosixPath(current_execution_descriptor['path']).parent)
    for leaf in MATH:
        text=a.read(dict(path=source_root+'/'+leaf,sha256=source['files'][leaf]),'accepted scientific core AST',code=True)
        digest=hashlib.sha256(ast.dump(ast.parse(text),include_attributes=False).encode()).hexdigest();math_ast[leaf]=digest
        if current is not None:
            updated=a.read(dict(path=current_root+'/'+leaf,sha256=current['files'][leaf]),'new scientific core AST',code=True)
            c.require(hashlib.sha256(ast.dump(ast.parse(updated),include_attributes=False).encode()).hexdigest()==digest,
                      'same R3 scientific core AST '+leaf)
    for leaf in ENGINE:
        engine_hashes[leaf]=source['files'][leaf]
        if current is not None:c.require(current['files'][leaf]==source['files'][leaf],'same bounded-Hessian/four-stream implementation '+leaf)
    if current is not None:current_verified=True
    proof=dict(passed=True,metadata_only=True,opaque_SHA_only=True,root=ANCHOR,
        old_contract=dict(path=contract_path,sha256=contract_sha),old_execution=source_descriptor,
        current_execution=current_execution_descriptor,current_scientific_core_verified=current_verified,
        mathematical_core_AST_sha256=math_ast,bounded_execution_source_sha256=engine_hashes,
        independent_checker_compatibility=checker_proof,scientific_candidates=144,
        scientific_origin_counts=counts,full_r2_authorized_LOCAL=144,pending_full_authorization_pilot=0,
        accepted_bases=12,full_r2_authorized_OFF=16,remaining_scientific_candidates=4176,
        completed_scope_ids=scope_ids,endpoint_metadata_checks=checks,
        inherited_budget_descriptor=dict(path=budget_path,sha256=closed['files'][budget_path]),
        inherited_charged_activity_seconds=budget['charged_activity_seconds'],
        user_approved_resource_policy=dict(hard_seconds=54000,closeout_reserve_seconds=300,
                                           forecast_warning_seconds=43200,forecast_action='warning_only'),
        new_origin_created=False,old_automatic_forecast_rejection_preserved=True,
        all_old_stops_errors_results_schema_and_audit_gaps_preserved=True,metadata_ancestry=a.reads,
        elapsed_metadata_seconds=time.perf_counter()-started,
        Torch_imported=(not torch_preexisting and 'torch' in sys.modules),Torch_preexisting_before_certification=torch_preexisting,
        tensor_decodes=0,source_query_reads=0,H_reads=0,new_training=0,numerical_replay_still_required=True)
    c.require(proof['Torch_imported'] is False,'R3 metadata certification does not import Torch')
    return dict(proof=proof,scientific_map=scientific,full_authorized_map=deepcopy(scientific),
                pending_full_pilot={},basis_map=bases,off_map=off_map)


def prepare():
    result=_build();proof=result['proof']
    maps=dict(scientific_entries=[result['scientific_map'][k] for k in sorted(result['scientific_map'])],
              full_authorized_entries=[result['full_authorized_map'][k] for k in sorted(result['full_authorized_map'])],
              pending_full_pilot_entries=[],basis_entries=[result['basis_map'][k] for k in sorted(result['basis_map'])],
              OFF_entries=[result['off_map'][k] for k in sorted(result['off_map'])])
    handoff=dict(root=ANCHOR,old_contract=proof['old_contract'],old_execution=proof['old_execution'],
                 inherited_budget=proof['inherited_budget_descriptor'],
                 inherited_charged_activity_seconds=proof['inherited_charged_activity_seconds'],
                 resource_policy=proof['user_approved_resource_policy'],waiting_time_charged=False,
                 old_records_and_automatic_stop_preserved=True)
    for leaf,value in (('source-handoff.json',handoff),('maps.json',maps),('proof.json',proof)):c.immutable(RECOVERY/leaf,value)
    c.seal(RECOVERY/'complete.json',[RECOVERY/'source-handoff.json',RECOVERY/'maps.json',RECOVERY/'proof.json',c.ROOT/ANCHOR['path']],
           metadata_only=True,scientific_candidates=144,bases=12,OFF_endpoints=16,pending_full_pilot=0,
           new_training=0,tensor_decodes=0,source_query_reads=0,H_reads=0)
    return dict(passed=True,complete=dict(path=c.rel(RECOVERY/'complete.json'),sha256=c.sha(RECOVERY/'complete.json')),
                maps=dict(path=c.rel(RECOVERY/'maps.json'),sha256=c.sha(RECOVERY/'maps.json')),
                proof=dict(path=c.rel(RECOVERY/'proof.json'),sha256=c.sha(RECOVERY/'proof.json')),
                elapsed_seconds=proof['elapsed_metadata_seconds'],scientific_candidates=144,bases=12,OFF_endpoints=16,
                Torch_imported=False,tensor_decodes=0,new_training=0)


def certify_current(current_execution_descriptor):
    complete=c.verify_receipt(RECOVERY/'complete.json')
    c.require(complete['scientific_candidates']==144 and complete['bases']==12 and complete['OFF_endpoints']==16,
              'accepted144-head metadata preparation')
    result=_build(current_execution_descriptor)
    source=c.auth_json(c.ROOT/current_execution_descriptor['path'],current_execution_descriptor['sha256'],'new frozen R3 source')
    directory=RECOVERY/'source-certificates'/source['source_sha256'];c.immutable(directory/'certificate.json',result['proof'])
    result['certificate_descriptor']=dict(path=c.rel(directory/'certificate.json'),sha256=c.sha(directory/'certificate.json'))
    result['maps_descriptor']=dict(path=c.rel(RECOVERY/'maps.json'),sha256=c.sha(RECOVERY/'maps.json'))
    return result


if __name__=='__main__':
    import json
    c.require(sys.argv[1:]==['--prepare-metadata'],'metadata preparation only')
    print(json.dumps(prepare(),ensure_ascii=False,indent=2),flush=True)
