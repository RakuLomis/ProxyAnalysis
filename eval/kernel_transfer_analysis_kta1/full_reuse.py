"""Metadata-only KTA1 pilot reuse certification for the source full round.

This module never decodes tensors or fits/predicts a model. A returned
reference remains conditional on independent original-risk and coordinate
replay by the numerical caller; an accepted historical receipt is not a
substitute for that replay. Only previously sealed pilot output is indexed.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
import math
from pathlib import Path
import time
import common as c

BASE=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01'
PRIMARY_SHA='f206b9b23aee5197882dfa8deec859090d8b5f2930abb7144d18fa5eeb25bb3e'
ARMS=('S','Raw','K00P','K00G','K10P','K01P','K11P','K11G','K11Pperm')
SCIENTIFIC_CORE=('conditional_kernel.py','diagnostics.py','risk_adapter.py','legacy_math.py','scopes.py',
                 'convex_head.py','bounded_hessian.py','resource_runtime.py','monitor.py')
POLICY=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,newton_max_updates=32,
            original_gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
_CERTIFIED=None


def _root(path):
    value=Path(path)
    return value if value.is_absolute() else c.ROOT/value


def _finite(value):return isinstance(value,(int,float)) and math.isfinite(float(value))


def _under(path,directory):
    return _root(path).absolute().is_relative_to(_root(directory).absolute())


def _direct(parent,path,digest=None):
    key=c.rel(_root(path));c.require(key in parent['files'],'directly sealed reuse metadata '+key)
    expected=parent['files'][key]
    if digest is not None:c.require(expected==digest,'same parent member SHA '+key)
    return c.checked(c.ROOT/key,expected,'sealed pilot reuse metadata')


def _json(parent,path):
    p=_direct(parent,path);return c.read(p)


def _numeric(audit):
    c.require(audit.get('accepted') is True,'accepted original-coordinate numerical audit')
    c.require(audit.get('dimensions')==167 and audit.get('local_dimensions')==0
        and audit.get('bias_regularized') is False and audit.get('lambda_x')==.0025,
        'unchanged six-class 167D hard-CE and original W-only L2')
    c.require(audit.get('policy')==POLICY,'identical accepted NR2 numerical policy')
    for field in ('max_gradient','objective_replay_error','gradient_replay_error','objective'):
        c.require(_finite(audit.get(field)),'finite recorded original audit '+field)
    c.require(audit['max_gradient']<=1e-5 and audit['objective_replay_error']<1e-10
        and audit['gradient_replay_error']<1e-10,'unchanged original residual/replay gates')


def _endpoint(e,old_contract_sha,scope_ids,*,probe=False):
    sid=e['scope_id'];arm=e['arm'];c.require(sid in scope_ids and e.get('accepted') is True,'registered accepted pilot role')
    c.require((probe and arm.startswith('probe-')) or (not probe and arm in ARMS),'registered pilot arm')
    c.require(_under(e['complete_path'],BASE/'pilot/scopes'/sid/'models')
        and _under(e['metadata_path'],BASE/'pilot/scopes'/sid/'models'),'own exact pilot endpoint metadata path')
    marker=c.verify_receipt(_root(e['complete_path']))
    c.require(marker.get('scope_id')==sid and marker.get('arm')==arm
        and marker.get('contract_sha256')==old_contract_sha
        and marker.get('risk_fingerprint')==e['risk_fingerprint'],'same endpoint scope/risk/contract producer')
    _direct(marker,e['path'],e['sha256']);_direct(marker,e['metadata_path'],e['metadata_sha256'])
    _direct(marker,BASE/'contract.json',old_contract_sha)
    md=c.read(_root(e['metadata_path']))
    c.require(md.get('passed') is True and md.get('accepted') is True and md.get('scope_id')==sid
        and md.get('arm')==arm and md.get('contract_sha256')==old_contract_sha
        and md.get('risk_fingerprint')==e['risk_fingerprint'] and md['parameter_path']==e['path']
        and md['sha256']==e['sha256'] and md['risk_audit']==e['risk_audit'],
        'parameter/sidecar/complete agreement before reuse')
    c.require(md.get('t')==4. and md.get('tau')==0 and md.get('lambda_x')==.0025
        and md.get('bias_regularized') is False,'same fixed risk and preprocessing contract')
    _numeric(e['risk_audit'])
    c.require(_finite(md.get('expected_objective'))
        and abs(md['expected_objective']-e['risk_audit']['objective'])<1e-10,'recorded original objective agreement')
    for field in ('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads'):
        c.require(md.get(field)==0,'pilot endpoint forbidden-read count '+field)
    result=deepcopy(e)
    result.update(pilot_complete_sha256=c.sha(_root(e['complete_path'])),expected_objective=md['expected_objective'],
        historical_optimizer=deepcopy(md['optimizer']),pilot_new_fit=bool(e['new_fit']),
        old_contract_sha256=old_contract_sha,original_metadata_path=e['metadata_path'],
        original_metadata_sha256=e['metadata_sha256'],must_replay_original_risk=True,
        original_mu_scale_must_equal=True,importing_into_full_is_new_fit=False,
        reference_source='accepted-KTA1-fixed12-pilot',new_fit=False,reused=True)
    return result


def certify(cfg):
    """Return a closed, JSON-compatible reuse catalog, with no payload loads.

    ``cfg`` is the independently authenticated full source inventory. The
    caller must already have initialized the newly authorized full clock.
    No current file digest is ever added to a historical data whitelist.
    """
    global _CERTIFIED
    started=time.perf_counter();c.guard()
    c.require(c.OUT.absolute()!=BASE.absolute(),'reuse certification writes/read-log only under new full namespace')
    for name in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        c.require(cfg.get(name) is False,'full source capabilities exclude '+name)
    c.require(cfg.get('full_round_authorized') is True and len(cfg['scope_registry'])==120,
        'authorized full source120 inventory before reuse certification')
    primary_path=BASE/'P0-P2-complete.json'
    c.checked(primary_path,PRIMARY_SHA,'previously accepted exact pilot primary authority')
    primary=c.verify_receipt(primary_path)
    c.require(primary.get('execution_passed') is True,'accepted source pilot complete')
    old_cfg=_json(primary,BASE/'inventory.json');old_contract=_json(primary,BASE/'contract.json')
    old_contract_sha=primary['files'][c.rel(BASE/'contract.json')]
    execution=_json(primary,BASE/'execution.json')
    c.require(len(old_cfg['pilot_ids'])==12 and cfg['scope_registry']==old_cfg['scope_registry']
        and cfg['scope_dag']==old_cfg['scope_dag'] and cfg['pilot_ids']==old_cfg['pilot_ids'],
        'all role members and calibration folds equal accepted pilot definitions')
    source_proofs={}
    for name in SCIENTIFIC_CORE:
        expected=execution['files'][name]
        old=c.ROOT/execution['snapshot']/name;c.checked(old,expected,'accepted immutable pilot scientific source '+name)
        c.checked(c.CODE/name,expected,'current full scientific core exactly matches pilot '+name)
        source_proofs[name]=expected
    numerical=c.read(BASE/'numerical-source-identity.json')
    for name in ('convex_head.py','bounded_hessian.py','resource_runtime.py','monitor.py'):
        c.require(numerical['files'][name]['sha256']==source_proofs[name],'same original accepted numerical backend')
    # Supplemental evidence is verified without rewriting or replaying it.
    final=c.verify_receipt(BASE/'pilot-closeout-complete.json')
    _direct(final,primary_path,PRIMARY_SHA)
    for name in ('postrun-closeout/complete.json','postrun-closeout/materials-complete.json'):
        _direct(final,BASE/name);c.verify_receipt(BASE/name)
    material_seal=c.verify_receipt(BASE/'postrun-closeout/materials-complete.json')
    material=_json(material_seal,BASE/'postrun-closeout/material-identity.json')
    c.require(material['passed'] and material['risk_payloads']==12 and len(material['risks'])==72
        and material['primary']['sha256']==PRIMARY_SHA,'accepted new risk bytes identity proof')
    endpoint_reg=_json(primary,BASE/'pilot/endpoint-registry.json')
    probe_reg=_json(primary,BASE/'pilot/probe-registry.json')
    kernel_reg=_json(primary,BASE/'pilot/kernel-registry.json')
    models={sid:{} for sid in old_cfg['pilot_ids']};probes={};kernels={};kernel_list=[]
    c.require(endpoint_reg['passed'] and len(endpoint_reg['endpoints'])==108,'all108 pilot endpoint records')
    for e in endpoint_reg['endpoints']:
        c.guard();ref=_endpoint(e,old_contract_sha,models)
        c.require(e['arm'] not in models[e['scope_id']],'no duplicate pilot endpoint identity')
        models[e['scope_id']][e['arm']]=ref
    for sid,arms in models.items():c.require(set(arms)==set(ARMS),'complete nine pilot arms '+sid)
    c.require(sum(e['pilot_new_fit'] for arms in models.values() for e in arms.values())==72,
        'pilot72 new fits are reused without refitting in full')
    for item in material['risks']:
        e=models[item['scope_id']][item['arm']]
        c.require(item['endpoint']==e['complete_path'] and item['risk_fingerprint']==e['risk_fingerprint'],
            'material proof uses exactly the accepted endpoint risk')
    c.require(probe_reg['passed'] and len(probe_reg['endpoints'])==8,'eight accepted strict pilot probes')
    for e in probe_reg['endpoints']:
        ref=_endpoint(e,old_contract_sha,models,probe=True);r=cfg['scope_registry'][e['scope_id']]
        matching=[v for v in r['C_contents'] if 'probe-'+hashlib.sha256(v.encode()).hexdigest()[:12]==e['arm']]
        c.require(len(matching)==1,'probe arm bound to exact registered held content')
        ref.update(held_content=matching[0],held_business=int(cfg['content_labels'][matching[0]]),
            must_reconstruct_strict_source_content_and_target_business_excluded_risk=True)
        probes.setdefault(e['scope_id'],{})[e['arm']]=ref
    c.require(kernel_reg['passed'],'accepted pilot kernel registry')
    for record in kernel_reg['records']:
        if record['family']=='full-C':continue
        p=record['pool'];sid=record['scope_id'];kind=record['kind'];contents=sorted(p['train_contents'])
        c.require(sid in models and kind in ('P','G') and len(contents)==9 and p['passed'] is True,
            'registered C9 pilot kernel capability')
        heads=[h for h in cfg['scope_dag'][sid]['heads'] if h['train_contents']==contents]
        c.require(len(heads)==1 and heads[0]['family']==record['family'],'kernel exact calibration head')
        c.require(_under(p['complete_path'],BASE/'kernels') and _under(p['path'],BASE/'kernels'),
            'only own accepted C9 private kernel outputs')
        marker=c.auth_json(_root(p['complete_path']),p['complete_sha256'],'accepted scoped pilot kernel producer')
        c.require(marker.get('passed') and marker.get('role_id')==sid and marker.get('kind')==kind
            and marker.get('train_contents')==contents and marker.get('logical_ridge')==10,
            'C9 scope/kind/10centers exact producer receipt')
        c.verify_receipt(_root(p['complete_path']));_direct(marker,p['path'],p['sha256'])
        c.require(marker.get('input_sha256') and marker['audit']==p['audit'] and p['audit']['passed'],
            'same registered raw12 input and nested LOCO scope audit')
        key=_kernel_key(sid,kind,contents);c.require(key not in kernels,'no duplicate C9 key')
        result=deepcopy(p);result.update(input_sha256=marker['input_sha256'],head_id=heads[0]['id'],
            scope_id=sid,kind=kind,source_complete_files=deepcopy(marker['files']),
            new_center_fits=0,source_new_center_fits=p['new_center_fits'],
            new_current_input_fingerprint_replay_required=True,
            loaded_pool_nested_scope_audit_required=True)
        kernels[key]=result;kernel_list.append(result)
    c.require(len(kernels)==16,'sixteen exact pilot C9 reuse candidates')
    proof=dict(passed=True,version='KTA1-pilot-source-full-reuse-v1',primary=c.descriptor(primary_path),
        pilot_final=c.descriptor(BASE/'pilot-closeout-complete.json'),old_contract_sha256=old_contract_sha,
        scientific_core=source_proofs,authority_only_modules_may_change=['common.py','inventory.py','asset_reader.py','train.py'],
        original_scope_and_calibration_members_exact=True,models=models,probes=probes,kernels=kernels,
        kernel_records=kernel_list,counts=dict(pilot_roles=12,classifier_endpoints=108,strict_probes=8,C9_kernels=16,
            original_pilot_new_classifier_fits=72,original_historical_parameter_replays=36,
            new_fits_in_this_certification=0,opaque_model_files_authenticated=116),
        no_tensor_decodes=True,new_training=0,new_predictions=0,new_scoring=0,
        actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        final_numerical_replay_still_mandatory=True,seconds=time.perf_counter()-started,
        audit_gap_from_historical_CMA1_preserved=True)
    _CERTIFIED=deepcopy(proof);return proof


def _kernel_key(scope_id,kind,contents):
    token=hashlib.sha256(__import__('json').dumps(sorted(map(str,contents)),separators=(',',':')).encode()).hexdigest()[:24]
    return scope_id+'|'+kind+'|'+token


def reference(scope_id,arm,proof=None):
    value=_CERTIFIED if proof is None else proof;c.require(value and value.get('passed') is True,'certify reuse metadata first')
    return deepcopy(value['models'].get(scope_id,{}).get(arm))


def probe_reference(scope_id,held_content,proof=None):
    value=_CERTIFIED if proof is None else proof;c.require(value and value.get('passed') is True,'certify reuse metadata first')
    arm='probe-'+hashlib.sha256(str(held_content).encode()).hexdigest()[:12]
    return deepcopy(value['probes'].get(scope_id,{}).get(arm))


def kernel_reference(scope_id,kind,contents,proof=None):
    value=_CERTIFIED if proof is None else proof;c.require(value and value.get('passed') is True,'certify reuse metadata first')
    return deepcopy(value['kernels'].get(_kernel_key(scope_id,kind,contents)))


def persist(proof):
    """Write a current full-run metadata receipt only after budget activation."""
    c.guard();c.require(c.OUT.absolute()!=BASE.absolute() and proof.get('passed') is True,'new full reuse receipt only')
    c.require(c.fs(c.OUT/'budget/origin.json').exists(),'full active clock provenance before persistence')
    path=c.OUT/'reuse/pilot-catalog.json';c.immutable(path,proof)
    return c.seal(c.OUT/'reuse/pilot-catalog-complete.json',[path,BASE/'P0-P2-complete.json',
        BASE/'pilot-closeout-complete.json',Path(__file__).absolute()],metadata_only=True,
        new_fits=0,no_tensor_decodes=True,source_scope='complete-source120')


def engineering():
    """Artificial metadata rejection checks; never opens a real payload."""
    good=dict(accepted=True,dimensions=167,local_dimensions=0,bias_regularized=False,lambda_x=.0025,
        policy=deepcopy(POLICY),max_gradient=1e-6,objective_replay_error=0.,gradient_replay_error=0.,objective=.5)
    _numeric(good);bad=deepcopy(good);bad['max_gradient']=1.1e-5
    rejected=False
    try:_numeric(bad)
    except RuntimeError:rejected=True
    c.require(rejected,'reuse cannot relax original gradient gate')
    bad=deepcopy(good);bad['policy']['max_eval']=25000;rejected=False
    try:_numeric(bad)
    except RuntimeError:rejected=True
    c.require(rejected,'reuse cannot silently alter numerical policy')
    c.require(_kernel_key('source/f0/x/G0/i1/y','P',['b','a'])==_kernel_key('source/f0/x/G0/i1/y','P',['a','b']),
        'exact sorted scope key')
    c.require(_kernel_key('source/f0/x/G0/i1/y','P',['a','b'])!=_kernel_key('source/f0/x/G0/i1/y','G',['a','b']),
        'anonymous and paired scope identities distinct')
    return dict(passed=True,synthetic_only=True,original_numerical_gates_unchanged=True,
        policy_change_rejected=True,scope_kind_binding=True,no_tensor_decodes=True,new_fits=0)
