"""MFP1 full-r2: certified120-head stopped-source recovery, metadata only.

The latest independently closed stop is the authority.  Descendants are read
only through its sealed metadata pointers; no new data whitelist is created.
No Torch import, tensor decode, query read, training or activity-origin write.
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

OLD='outputs/material-local-readout-mfp1/run-03/full-r1'
ANCHOR=dict(path=OLD+'/stop-closeout/report-verified-complete.json',
            sha256='9b668128796f42d61c1a5aa4ff5361d2644e55e2a55d87a5e67e131901975419')
RECOVERY=c.OUT/'full-r2/recovery'
MATH=('local_basis.py','post_context.py','convex_head.py','risk_adapter.py')


def key(e):return (e['scope_id'],e['arm'],int(e.get('seed',0)),int(e.get('kappa',0)))


def _canonical(name):
    c.require(isinstance(name,str) and name and '\\' not in name and ':' not in name,'canonical R2 metadata spelling')
    p=PurePosixPath(name)
    c.require(not p.is_absolute() and str(p)==name and not any(v in ('','.','..') for v in name.split('/')),
              'R2 metadata path alias/traversal rejected')
    c.require(not any(v in name.lower() for v in ('/h-pre','/h-post','/h-label','/source-query','/target-u','/kernel')),
              'no query/H/kernel capability in R2 recovery')
    return name


class Authority:
    def __init__(self):self.cache={};self.reads=[]
    def read(self,d,purpose,code=False):
        name=_canonical(d['path']);digest=d['sha256']
        c.require(name.endswith('.py') if code else name.endswith('.json'),'only JSON/code metadata decoded')
        stamp=(name,digest)
        if stamp not in self.cache:
            path=c.checked(c.ROOT/name,digest,purpose)
            self.cache[stamp]=path.read_text(encoding='utf-8-sig') if code else c.read(path)
            c.event(operation='MFP1_R2_recovery_metadata_read',path=name,sha256=digest,purpose=purpose,
                    numerical=False,source_query_reads=0,H_reads=0,tensor_decodes=0)
        self.reads.append(dict(path=name,sha256=digest,purpose=purpose,numerical=False))
        return self.cache[stamp]
    def child(self,parent,name,purpose):
        c.require(name in parent.get('files',{}),'sealed R2 ancestor direct member '+name)
        return self.read(dict(path=name,sha256=parent['files'][name]),purpose)
    def opaque(self,name,digest):
        _canonical(name);c.checked(c.ROOT/name,digest,'previously accepted R2 parameter/basis opaque digest')


def _checker(a,execution_descriptor,execution):
    """Use the accepted old independent stdlib endpoint checker, privately."""
    directory=str(PurePosixPath(execution_descriptor['path']).parent)
    d=dict(path=directory+'/full_reuse.py',sha256=execution['files']['full_reuse.py'])
    reuse=c.load_module('_mfp1_r2_accepted_stdlib_full_reuse',c.ROOT/d['path'],d['sha256'])
    d=dict(path=directory+'/verify_full.py',sha256=execution['files']['verify_full.py'])
    text=a.read(d,'accepted independent metadata endpoint checker',code=True)
    tree=ast.parse(text,filename=d['path'])
    tries=[n for n in tree.body if isinstance(n,ast.Try)]
    c.require(len(tries)==1,'single independent-checker private runtime import block')
    imports=[n for n in ast.walk(tries[0]) if isinstance(n,ast.ImportFrom)]
    c.require(imports and all(n.module in (None,'common','full_reuse') for n in imports),
              'only common/full_reuse runtime dependency is injected')
    tree.body=[n for n in tree.body if n is not tries[0]]
    checker=types.ModuleType('_mfp1_r2_accepted_stdlib_verify_full')
    checker.c=c;checker.reuse=reuse;checker.__file__=str(c.ROOT/d['path'])
    exec(compile(tree,d['path'],'exec'),checker.__dict__)
    return checker,dict(checker=d,reuse=dict(path=directory+'/full_reuse.py',sha256=execution['files']['full_reuse.py']))


def _build(current_execution_descriptor=None):
    started=time.perf_counter();torch_preexisting='torch' in sys.modules;a=Authority()
    reportseal=a.read(ANCHOR,'latest accepted stopped-source report and metadata closure')
    c.require(reportseal.get('passed') is True and reportseal.get('scientific_complete') is False
              and reportseal.get('source_only') is True and reportseal.get('new_training')==0,
              'positive stopped-source closure, not a completed classification experiment')
    stop_name=OLD+'/stop-closeout/complete.json'
    closed=a.child(reportseal,stop_name,'independently closed R1 stop')
    c.require(closed.get('passed') is True and closed.get('metadata_closed') is True
              and closed.get('accepted_scientific_candidates')==120 and closed.get('scientific_complete') is False,
              'certified120 accepted scientific candidates before R2')
    independent=a.child(closed,OLD+'/stop-closeout/independent-endpoint-metadata.json','closed independent endpoint counts')
    c.require(independent.get('passed') is True and independent.get('Torch_imported') is False
              and independent['full_authorized_local']==108 and independent['full_authorized_OFF']==12
              and independent['scientific_candidates']==120 and independent['source_query_reads']==0,
              'old108LOCAL/12OFF source-only independent closure')
    budget=a.child(closed,OLD+'/stop-closeout/budget-handoff-complete.json','exact activity handoff; waiting excluded')
    c.require(budget.get('passed') is True and budget['charged_activity_seconds']==5423.816368818283
              and budget.get('waiting_for_user_counts_as_activity') is False,'same closed cumulative activity')
    forecast=a.child(closed,OLD+'/budget/forecast-latest.json','preserved old failed9.6h forecast')
    status=a.child(closed,OLD+'/final-status.json','preserved stopped-source final status')
    c.require(forecast.get('passed') is False and forecast['forecast_gate_seconds']==34560
              and status['status']=='stopped_source_incomplete' and status['new_fits']==24,
              'old stopped decision and24 R1 new fits remain unchanged')

    scope_receipts=[]
    for item in independent['complete_scopes']:
        name=item['complete_path']
        c.require(closed['files'].get(name)==item['complete_sha256'],'independent scope reference equals stop closure')
        scope_receipts.append((name,a.child(closed,name,'accepted R1 source-scope complete')))
    c.require(len(scope_receipts)==3,'three closed R1 source scopes')
    first_name,first_scope=scope_receipts[0]
    first_reg=a.child(first_scope,str(PurePosixPath(first_name).parent)+'/endpoint-registry.json','closed first endpoint registry')
    first_entry=first_reg['local_endpoints'][0]
    first_marker=a.child(first_scope,first_entry['complete_path'],'first accepted endpoint direct contract ancestry')
    contract_name=OLD+'/contract.json'
    contract=a.child(first_marker,contract_name,'original R1 contract directly bound by accepted model')
    contract_sha=first_marker['files'][contract_name]
    c.require(contract['source_sha256']=='6f371e620c9d7ffbd88009e59be81bd330076aeb6f43c1bc7cd03ab3e3c28206'
              and contract['source_only'] and contract['actual_H_allowed'] is False
              and contract['source_query_pre_allowed'] is False and contract['target_U_training_numeric_allowed'] is False,
              'same R1 science and source-only authority')
    cfg=a.read(dict(path=contract['inventory_path'],sha256=contract['inventory_sha256']),
               'closed source120 inventory, without payload reads')
    d=dict(path=contract['recovery_proof_path'],sha256=contract['recovery_proof_sha256'])
    old_proof=a.read(d,'R1 accepted scientific-source reuse proof')
    source_descriptor=old_proof['current_execution']
    source=a.read(source_descriptor,'accepted executed R1 frozen source')
    c.require(old_proof['current_scientific_core_verified'] is True
              and old_proof['scientific_candidates']==96 and source['source_sha256']==contract['source_sha256'],
              'R1 inherited96 science and executed-source identity')
    checker,checker_source=_checker(a,source_descriptor,source)

    inherited=a.child(closed,OLD+'/recovery/complete.json','accepted inherited96-candidate recovery closure')
    oldmaps=a.child(inherited,OLD+'/recovery/compatible-endpoints.json','closed inherited96 endpoints and8 bases')
    scientific={key(e):deepcopy(e) for e in oldmaps['scientific_entries']}
    old_scientific=deepcopy(scientific)
    bases={(e['scope_id'],e['seed']):deepcopy(e) for e in oldmaps['basis_entries']}
    c.require(len(scientific)==96 and len(bases)==8,'same original96 recovery set')
    full_map={};off_map={};endpoint_checks=[]
    cohort={k:('original-full' if e.get('original_full_new_fit') is True else 'pilot')
            for k,e in scientific.items()}
    for name,scope_receipt in scope_receipts:
        c.require(scope_receipt.get('passed') is True and scope_receipt['local_endpoints']==36
                  and scope_receipt['off_endpoints']==4,'accepted36LOCAL+4OFF scope complete')
        sid=scope_receipt['scope_id'];table=a.child(scope_receipt,str(PurePosixPath(name).parent)+'/endpoint-registry.json',
                                                  'closed R1 scope endpoint descriptors')
        for entry in [*table['local_endpoints'],*table['OFF_endpoints']]:
            c.require(entry['scope_id']==sid and entry['complete_path'] in scope_receipt['files'],
                      'individual endpoint retains same certified source scope')
            c.checked(c.ROOT/entry['complete_path'],scope_receipt['files'][entry['complete_path']],
                      'closed source endpoint marker before independent checker')
            audit=checker._endpoint(entry,cfg,guard=c.guard,contract_sha=contract_sha)
            endpoint_checks.append(dict(scope_id=sid,arm=entry['arm'],seed=entry['seed'],kappa=entry['kappa'],
                                        passed=True,source_contract_sha256=contract_sha,parameter=entry['path']))
            e=deepcopy(entry);k=key(e)
            e.update(reuse_origin='full-r1',new_fit_on_recovery=False,numerical_replay_still_required=True,
                     previous_full_authorization_contract_sha256=contract_sha,reuse_metadata_qualified=True)
            if e['kappa']==0:
                c.require(k not in off_map,'unique full-r1 OFF descriptor');off_map[k]=e;continue
            if k in old_scientific:
                prior=old_scientific[k]
                c.require(all(prior[n]==e[n] for n in ('path','sha256','risk_fingerprint','material_risk_fingerprint',
                                                      'basis_path','basis_sha256')),'R1 wrapper preserved existing scientific bytes')
            else:
                c.require(e['new_fit'] is True,'only original R1 new fits extend inherited96');cohort[k]='full-r1'
            e['scientific_origin_cohort']=cohort[k]
            scientific[k]=e;full_map[k]=e
            b={n:e[n] for n in ('basis_path','basis_sha256','basis_metadata_path','basis_metadata_sha256')}
            b.update(scope_id=sid,seed=e['seed'],rank=audit['rank'])
            bk=(sid,e['seed'])
            c.require(bk not in bases or all(bases[bk][n]==b[n] for n in b),'same inherited fixed local-basis bytes')
            bases[bk]=b
    for k,e in scientific.items():
        e.setdefault('scientific_origin_cohort',cohort[k]);e['new_fit_on_recovery']=False
        for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):a.opaque(e[pk],e[hk])
    pending={k:e for k,e in scientific.items() if k not in full_map}
    counts={label:sum(e['scientific_origin_cohort']==label for e in scientific.values())
            for label in ('pilot','original-full','full-r1')}
    c.require(len(scientific)==120 and len(full_map)==108 and len(pending)==12
              and len(bases)==10 and len(off_map)==12 and counts==dict(pilot=72,**{'original-full':24,'full-r1':24}),
              'closed120 science =72pilot+24oldfull+24R1,108 wrappers,12pending,10basis,12OFF')

    math_AST={};source_root=str(PurePosixPath(source_descriptor['path']).parent)
    current_verified=False
    current=None
    if current_execution_descriptor is not None:
        current=a.read(current_execution_descriptor,'new frozen R2 source identity')
        new_root=str(PurePosixPath(current_execution_descriptor['path']).parent)
    for leaf in MATH:
        text=a.read(dict(path=source_root+'/'+leaf,sha256=source['files'][leaf]),'accepted mathematical core AST',code=True)
        digest=hashlib.sha256(ast.dump(ast.parse(text),include_attributes=False).encode()).hexdigest()
        math_AST[leaf]=digest
        if current is not None:
            new_text=a.read(dict(path=new_root+'/'+leaf,sha256=current['files'][leaf]),'new mathematical core AST',code=True)
            c.require(hashlib.sha256(ast.dump(ast.parse(new_text),include_attributes=False).encode()).hexdigest()==digest,
                      'same mathematical source AST '+leaf)
    if current is not None:current_verified=True
    proof=dict(passed=True,metadata_only=True,opaque_SHA_only=True,root=ANCHOR,
        old_contract=dict(path=contract_name,sha256=contract_sha),old_execution=source_descriptor,
        current_execution=current_execution_descriptor,current_scientific_core_verified=current_verified,
        mathematical_core_AST_sha256=math_AST,checker_source=checker_source,
        scientific_candidates=120,scientific_origin_counts=counts,full_r1_authorized_LOCAL=108,
        pending_full_authorization_pilot=12,accepted_bases=10,full_r1_authorized_OFF=12,
        remaining_scientific_candidates=4200,endpoint_metadata_checks=endpoint_checks,
        inherited_budget_descriptor=dict(path=OLD+'/stop-closeout/budget-handoff-complete.json',
                                         sha256=closed['files'][OLD+'/stop-closeout/budget-handoff-complete.json']),
        inherited_charged_activity_seconds=budget['charged_activity_seconds'],
        new_approved_hard_seconds=54000,new_approved_forecast_gate_seconds=43200,
        new_origin_created=False,old_forecast_gate_rejection_preserved=True,
        all_old_results_stops_errors_and_audit_gaps_preserved=True,metadata_ancestry=a.reads,
        elapsed_metadata_seconds=time.perf_counter()-started,
        Torch_imported=(not torch_preexisting and 'torch' in sys.modules),
        Torch_preexisting_before_certification=torch_preexisting,
        tensor_decodes=0,new_training=0,source_query_reads=0,H_reads=0,
        numerical_replay_still_required=True)
    c.require(proof['Torch_imported'] is False,'metadata-only R2 certification must not import Torch')
    return dict(proof=proof,scientific_map=scientific,full_authorized_map=full_map,
                pending_full_pilot=pending,basis_map=bases,off_map=off_map)


def prepare():
    result=_build();proof=result['proof']
    handoff=dict(root=ANCHOR,old_contract=proof['old_contract'],old_execution=proof['old_execution'],
                 inherited_budget=proof['inherited_budget_descriptor'],
                 inherited_charged_activity_seconds=proof['inherited_charged_activity_seconds'],
                 approved_hard_seconds=54000,approved_forecast_gate_seconds=43200,
                 waiting_time_charged=False,old_records_preserved=True)
    maps=dict(scientific_entries=[result['scientific_map'][k] for k in sorted(result['scientific_map'])],
              full_authorized_entries=[result['full_authorized_map'][k] for k in sorted(result['full_authorized_map'])],
              pending_full_pilot_entries=[result['pending_full_pilot'][k] for k in sorted(result['pending_full_pilot'])],
              basis_entries=[result['basis_map'][k] for k in sorted(result['basis_map'])],
              OFF_entries=[result['off_map'][k] for k in sorted(result['off_map'])])
    for leaf,value in (('source-handoff.json',handoff),('maps.json',maps),('proof.json',proof)):
        c.immutable(RECOVERY/leaf,value)
    c.seal(RECOVERY/'complete.json',[RECOVERY/'source-handoff.json',RECOVERY/'maps.json',RECOVERY/'proof.json',c.ROOT/ANCHOR['path']],
           metadata_only=True,scientific_candidates=120,bases=10,OFF_endpoints=12,
           new_training=0,tensor_decodes=0,source_query_reads=0,H_reads=0)
    return dict(passed=True,complete=dict(path=c.rel(RECOVERY/'complete.json'),sha256=c.sha(RECOVERY/'complete.json')),
                maps=dict(path=c.rel(RECOVERY/'maps.json'),sha256=c.sha(RECOVERY/'maps.json')),
                proof=dict(path=c.rel(RECOVERY/'proof.json'),sha256=c.sha(RECOVERY/'proof.json')),
                elapsed_seconds=proof['elapsed_metadata_seconds'],scientific_candidates=120,bases=10,OFF_endpoints=12,
                Torch_imported=False,tensor_decodes=0,new_training=0)


def certify_current(current_execution_descriptor):
    complete=c.verify_receipt(RECOVERY/'complete.json')
    c.require(complete['scientific_candidates']==120 and complete['bases']==10 and complete['OFF_endpoints']==12,
              'accepted120-head R2 recovery preparation')
    result=_build(current_execution_descriptor)
    source=c.auth_json(c.ROOT/current_execution_descriptor['path'],current_execution_descriptor['sha256'],
                       'new frozen R2 execution source')
    directory=RECOVERY/'source-certificates'/source['source_sha256']
    c.immutable(directory/'certificate.json',result['proof'])
    result['certificate_descriptor']=dict(path=c.rel(directory/'certificate.json'),sha256=c.sha(directory/'certificate.json'))
    result['maps_descriptor']=dict(path=c.rel(RECOVERY/'maps.json'),sha256=c.sha(RECOVERY/'maps.json'))
    return result


if __name__=='__main__':
    import json
    c.require(sys.argv[1:]==['--prepare-metadata'],'metadata preparation only')
    print(json.dumps(prepare(),ensure_ascii=False,indent=2),flush=True)
