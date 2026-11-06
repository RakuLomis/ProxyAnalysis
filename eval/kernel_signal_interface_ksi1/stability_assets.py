"""Authenticated KSI1 SR1 references and post-verification query bridge.

Old pilot metadata and tensors are retained byte-for-byte. This reader cannot
generate materials, fit models, open H or query-pre, or use target-U training.
All84 old fine states are read only by the explicit bounded numerical caller.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import time
import common as c
import assets as old

DIR=c.OUT/'stability-sr1'
PILOT_SHA='4721f5cf7bf444b4abe6ad317b453bc2d89fce33741d92a56e7c1736a964a61b'
REVIEW_SHA='e7b26cb15e375d9fb682726fb81ab69af75493592b89f712a92cc823c47a6b4b'
_STAGE=None
_GLOBAL=None
_COUNTS=dict(old_training_response_reads=0,old_reference_reads=0,old_query_metadata_reads=0,
    source_query_post_diagnostic_calls=0,new_material_generations=0,new_model_fits=0,
    H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)


def _path(name):
    return c.ROOT/old.canonical(name)


def _receipt(path,pin=None):
    if pin is not None:c.checked(path,pin,'preserved KSI1 pilot completion seal')
    return c.verify_receipt(path)


def _direct(producer,path,expected=None):
    name=c.rel(path);c.require(name in producer['files'],'direct old KSI1 producer member '+name)
    digest=producer['files'][name]
    if expected is not None:c.require(digest==expected,'same old member digest')
    return c.auth_json(path,digest,'authenticated old KSI1 metadata')


def _zero(value):
    if isinstance(value,dict):
        for key,item in value.items():
            if key in ('H_reads','actual_H_reads','actual_H_pre_reads','query_pre_reads','target_U_training_numeric_reads'):
                c.require(item==0,'unchanged closed KSI1 SR1 permission '+key)
            _zero(item)
    elif isinstance(value,list):
        for item in value:_zero(item)


def stage():
    """Authenticate prior fixed12 checkpoints; no Torch/Arrow deserialization."""
    started=time.perf_counter();c.guard()
    pilot=_receipt(c.OUT/'pilot-complete.json',PILOT_SHA)
    review=_receipt(c.OUT/'postpilot-review-complete.json',REVIEW_SHA)
    c.require(pilot['execution_passed'] is True and pilot['pilot_only'] is True
        and pilot['actual_H_completed'] is False and pilot['full_round_started'] is False,
        'completed old pilot retained as source-only pilot')
    status=_direct(review,c.OUT/'postpilot-review-status.json')
    c.require(status['engineering_pilot_completed'] is True and status['implicit_attribution_qualified'] is False
        and status['finite_checks']==144 and status['qualified_checks']==0
        and status['full_round_started'] is False and status['A1_started'] is False,
        'original144 failures and no-full-run state remain unchanged')
    summary=_direct(pilot,c.OUT/'pilot-summary.json')
    inv=_direct(pilot,c.OUT/'inventory.json');execution=_direct(pilot,c.OUT/'execution.json')
    contract=_direct(pilot,c.OUT/'contract.json')
    c.require(summary['passed'] and summary['reference_tasks']==84
        and summary['scope_counts']['completed_training_roles']==12
        and summary['scope_counts']['completed_query_roles']==12,'same completed12/84 pilot')
    _zero(summary['permissions'])
    c.require(all(contract[k] is False for k in ('actual_H_allowed','actual_H_pre_allowed',
        'source_query_pre_allowed','target_U_training_numeric_allowed','full_round_authorized','new_method_training_allowed')),
        'no extended training or inference capability')
    for name in ('convex_head.py','bounded_hessian.py','numerics.py'):
        digest=execution['files'][name]
        c.checked(c.ROOT/execution['snapshot']/name,digest,'old frozen numerical implementation')
        c.checked(c.CODE/name,digest,'unchanged current numerical implementation')
    roles=deepcopy(inv['pilot_roles']);rolemap={r['id']:r for r in roles}
    c.require(len(roles)==len(rolemap)==12 and list(inv['pilot_ids'])==[r['id'] for r in roles]
        and all(r['kind']==r['level']=='source' for r in roles),'same fixed source-only twelve roles')
    c.require(set(contract['pilot_ids'])==set(rolemap),'contract role identities unchanged')
    global_path=c.OUT/'training-responses-complete.json';glob=_direct(pilot,global_path);_receipt(global_path)
    c.require(glob['training_response_sealed'] is True and glob['roles']==12 and glob['reference_tasks']==84,
        'old all-role response barrier remains complete')
    registry=_direct(pilot,c.OUT/'training-response-registry.json')
    c.require(registry['reference_tasks']==84 and len(registry['roles'])==12,'old fixed reference registry')
    entries={};foreign_query_reads=0
    oldqueries={r['role_id']:r for r in summary['role_summaries']}
    for item in registry['roles']:
        c.guard();sid=item['role_id'];c.require(sid in rolemap and sid not in entries,'unique prior source role response')
        d=deepcopy(item['barrier']);path=_path(d['path'])
        c.require(path.absolute().is_relative_to((c.OUT/'roles').absolute())
            and glob['files'].get(d['path'])==d['sha256'],'old global response directly binds role barrier')
        barrier=_receipt(path,d['sha256'])
        c.require(barrier['role_id']==sid and barrier['training_response_sealed'] is True
            and barrier['source_query_reads']==0 and barrier['H_reads']==barrier['query_pre_reads']==0,
            'old role training response committed before query')
        directory=_path(item['directory']);c.require(path.parent.absolute()==directory.absolute(),'same old role response directory')
        md=_direct(barrier,directory/'training-response.json')
        c.require(md['passed'] and md['role_id']==sid and md['references']['reference_tasks']==7,
            'one center and six old mixed points per role')
        c.require(md['training']['H_dimensions']==1007 and md['training']['original_L2']==.0025
            and md['training']['bias_regularized'] is False,'same exact reduced target objective')
        tensor={}
        for name in ('training-response.pt','references.pt'):
            p=directory/name;c.require(c.rel(p) in barrier['files'],'old numeric response directly sealed')
            tensor[name]=dict(path=c.rel(p),sha256=barrier['files'][c.rel(p)])
            c.checked(p,tensor[name]['sha256'],'opaque authenticated prior KSI1 response, no tensor decoding')
        qd=deepcopy(oldqueries[sid]['query_diagnostic']);query=c.auth_json(_path(qd['path']),qd['sha256'],
            'preserved old finite-difference qualification metadata')
        c.require(_path(qd['path']).parent.absolute()==directory.absolute()
            and query['passed'] and query['derivative_qualified'] is False and len(query['finite_checks'])==12,
            'same original12 failure/weak checks per role')
        _zero(query);_COUNTS['old_query_metadata_reads']+=1
        c.require({(v['arm'],v['subset'],v['h']) for v in query['finite_checks']}==
            {(a,s,h) for a in ('K11P','K11Pperm') for s in ('all','U','C') for h in (.01,.02)},
            'exact original direction/subset/step registry')
        c.require(all(not v['derivative_passed'] for v in query['finite_checks']),
            'original qualification outcomes not reclassified')
        entries[sid]=dict(role_id=sid,barrier=d,directory=item['directory'],tensors=tensor,
            query_diagnostic=qd,old_finite_checks=deepcopy(query['finite_checks']),
            training_metadata=md)
    c.require(set(entries)==set(rolemap),'all original twelve source responses')
    proof=dict(passed=True,metadata_only=True,previous_pilot=c.descriptor(c.OUT/'pilot-complete.json'),
        previous_review=c.descriptor(c.OUT/'postpilot-review-complete.json'),
        previous_inventory=c.descriptor(c.OUT/'inventory.json'),
        previous_response_registry=c.descriptor(c.OUT/'training-response-registry.json'),
        previous_response_global=c.descriptor(global_path),previous_execution=c.descriptor(c.OUT/'execution.json'),
        original_finite_checks=144,original_qualified=0,old_failure_record_preserved=True,
        source_roles=12,old_reference_points=84,new_model_fits=0,new_generations=0,
        tensor_decodes=0,Arrow_decodes=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        seconds=time.perf_counter()-started)
    return dict(passed=True,inventory=inv,cfg=inv['cfg'],roles=roles,pilot_roles=roles,
        pilot_ids=[r['id'] for r in roles],entries=entries,origin_seals=proof,metadata_proof=proof)


def configure(value):
    global _STAGE
    c.require(_STAGE is None and value['passed'] and len(value['entries'])==12,'configure authenticated SR1 assets once')
    c.science_authorized();_STAGE=value
    return dict(passed=True,parent=old.configure(value['inventory']),source_roles=12,
        numerical_reads=0,new_global_barrier_required=True,old_failure_record_preserved=True)


def _scope(role):
    c.guard();c.science_authorized()
    c.require(_STAGE is not None and role['id'] in _STAGE['entries']
        and next(r for r in _STAGE['roles'] if r['id']==role['id'])==role
        and role['kind']==role['level']=='source','exact original source role, no external scope')
    return _STAGE['entries'][role['id']]


def _tensor(d,purpose):
    import torch
    p=c.checked(_path(d['path']),d['sha256'],purpose);c.guard()
    return torch.load(p,map_location='cuda:0',weights_only=True)


def load(role):
    item=_scope(role);pack=old.load_role(role)
    training=_tensor(item['tensors']['training-response.pt'],'same old training response for bounded posterior check')
    _COUNTS['old_training_response_reads']+=1
    refs=_tensor(item['tensors']['references.pt'],'same old fine reference states; no refitting')
    _COUNTS['old_reference_reads']+=1
    c.require(training['metadata']['H_dimensions']==1007 and refs['metadata']['reference_tasks']==7,
        'original numerical target and fixed seven reference states')
    return pack,training,refs


def _new_global(role,response_barrier):
    global _GLOBAL
    c.require(isinstance(response_barrier,dict) and {'path','sha256'}<=set(response_barrier),
        'new role training verification seal required')
    path=_path(response_barrier['path'])
    c.require(path.absolute().is_relative_to(DIR.absolute()),'SR1 role barrier is in current new output subnamespace')
    if _GLOBAL is None:
        p=DIR/'training-verifications-complete.json';value=_receipt(p)
        c.require(value.get('passed') is True and value.get('training_response_sealed') is True
            and value.get('roles')==12,'all twelve independent training verifications before any SR1 query')
        _GLOBAL=dict(descriptor=c.descriptor(p),value=value)
    else:
        c.checked(_path(_GLOBAL['descriptor']['path']),_GLOBAL['descriptor']['sha256'],'immutable SR1 all-role barrier')
    c.require(_GLOBAL['value']['files'].get(response_barrier['path'])==response_barrier['sha256'],
        'new global seal directly binds this role training verification')
    value=c.auth_json(path,response_barrier['sha256'],'role independent training verification before query')
    c.require(value.get('passed') is True and value.get('role_id')==role['id']
        and value.get('training_response_sealed') is True,'same role independent training verification committed')
    return deepcopy(_GLOBAL['descriptor'])


def query(role,new_training_barrier):
    item=_scope(role);glob=_new_global(role,new_training_barrier)
    value=old.query(role,item['barrier'])
    value['old_finite_checks']=deepcopy(item['old_finite_checks'])
    value['old_query_diagnostic']=deepcopy(item['query_diagnostic'])
    value['SR1_training_barrier']=deepcopy(new_training_barrier);value['SR1_global_barrier']=glob
    _COUNTS['source_query_post_diagnostic_calls']+=1
    return value


def clear_cache():old.clear_cache()


def access_snapshot():
    return dict(**deepcopy(_COUNTS),parent=old.access_snapshot())


def engineering():
    rejected=0
    for name in ('../escape','F:/outside','outputs\\wrong','/absolute'):
        try:old.canonical(name)
        except RuntimeError:rejected+=1
    c.require(rejected==4 and 12*7==84 and 12*2*2*3==144,'closed scope, old points and old step arithmetic')
    return dict(passed=True,synthetic_only=True,canonical_rejections=4,old_reference_points=84,
        original_finite_checks=144,old_qualified=0,new_model_fits=0,new_generations=0,
        source_query_requires_all12_new_training_seals=True,no_tensor_decodes=True)
