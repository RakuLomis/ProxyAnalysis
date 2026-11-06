"""Metadata/opaque-SHA catalog of the stopped KTA1 Full-r1 endpoints.

An old registry is only a candidate index. Canonical immutable endpoint
receipts, accepted source contracts, recorded original numerical gates and
current source identity are checked independently. No tensor is decoded here;
original-risk and coordinate replay remains mandatory before numerical reuse.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
import math
from pathlib import Path
import time
import common as c
import full_reuse

BASE=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01'
OLD=BASE/'full-r1'
NEW=BASE/'full-r2'
STOP_SHA='9c91fbe0a717ebda61f0f9a885a3f69021aa132788394bac0953014ea014334d'
ARMS=('S','Raw','K00P','K00G','K10P','K01P','K11P','K11G','K11Pperm')
PARTIAL_SCOPE='source/f1/vless/G2/i1/trojan'
PARTIAL_ARMS={'Raw','K00P','K00G'}
SCIENCE_CORE=full_reuse.SCIENTIFIC_CORE
SCOPE_FIELDS=('level','kind','target','sources','C_contents','U_contents','train_contents','validation_contents','missing')


def _under(path,directory):
    return (c.ROOT/path).absolute().is_relative_to(directory.absolute())


def _direct(parent,path,expected=None):
    name=c.rel(path);c.require(name in parent['files'],'direct old seal membership '+name)
    digest=parent['files'][name]
    if expected is not None:c.require(digest==expected,'same recorded producer digest')
    c.checked(path,digest,'stopped source producer member');return c.read(path)


def _endpoint(path,old_contract_sha,role,arm):
    """Authenticate one canonical own output, without loading its parameters."""
    c.require(path==OLD/'pilot/scopes'/role['id']/'models'/(arm+'.complete.json'),
        'canonical stopped-run source endpoint, no path chosen by registry')
    marker=c.verify_receipt(path)
    c.require(marker.get('scope_id')==role['id'] and marker.get('arm')==arm
        and marker.get('contract_sha256')==old_contract_sha,'endpoint original source contract')
    mdpath=path.with_name(arm+'.json');md=_direct(marker,mdpath)
    _direct(marker,OLD/'contract.json',old_contract_sha)
    c.require(md.get('passed') is True and md.get('accepted') is True and md.get('scope_id')==role['id']
        and md.get('arm')==arm and md.get('contract_sha256')==old_contract_sha
        and md.get('risk_fingerprint')==marker.get('risk_fingerprint'),'sidecar/complete source/risk agreement')
    c.require(md.get('t')==4. and md.get('lambda_x')==.0025 and md.get('tau')==0.
        and md.get('bias_regularized') is False,'unchanged classifier risk policy')
    full_reuse._numeric(md['risk_audit'])
    c.require(isinstance(md.get('expected_objective'),(float,int)) and math.isfinite(md['expected_objective'])
        and abs(md['expected_objective']-md['risk_audit']['objective'])<1e-10,'original objective replay record')
    for field in ('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads'):
        c.require(md.get(field)==0,'original endpoint forbidden reads '+field)
    param=md['parameter_path'];c.require(marker['files'].get(param)==md['sha256'],'parameter directly bound by own receipt')
    c.checked(c.ROOT/param,md['sha256'],'stopped accepted parameter opaque identity')
    entry=dict(scope_id=role['id'],arm=arm,accepted=True,path=param,sha256=md['sha256'],
        metadata_path=c.rel(mdpath),metadata_sha256=c.sha(mdpath),complete_path=c.rel(path),
        complete_sha256=c.sha(path),risk_fingerprint=md['risk_fingerprint'],risk_audit=deepcopy(md['risk_audit']),
        expected_objective=md['expected_objective'],historical_optimizer=deepcopy(md['optimizer']),
        new_fit=False,reused=True,new_baseline_fit=False,original_run_new_fit=bool(md['new_fit']),
        original_run_new_baseline_fit=bool(md['new_baseline_fit']),original_old_contract_sha256=old_contract_sha,
        must_replay_original_risk=True,original_mu_scale_must_equal=True,
        importing_into_full_is_new_fit=False,reference_source='accepted-KTA1-source-full-r1')
    return entry


def certify(cfg):
    """Certify318 candidates +35 risks +original8 probes/16 C9 capabilities."""
    started=time.perf_counter();c.guard()
    c.require(c.OUT.absolute()==NEW.absolute(),'recovery catalog only in new full-r2 namespace')
    c.require(c.fs(NEW/'budget/origin.json').exists(),'activate resumed budget before metadata certification')
    c.require(cfg.get('full_round_authorized') is True and len(cfg['scope_registry'])==120,'authorized full-source inventory')
    for field in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        c.require(cfg.get(field) is False,'no added observation authority '+field)
    c.checked(OLD/'stopped-complete.json',STOP_SHA,'previous accepted stopped producer authority')
    stop=c.verify_receipt(OLD/'stopped-complete.json')
    c.require(stop['passed'] is True and stop['execution_passed'] is False,'preserve old stopped state, not successful execution')
    contract=_direct(stop,OLD/'contract.json');old_contract_sha=stop['files'][c.rel(OLD/'contract.json')]
    oldcfg=_direct(stop,OLD/'inventory.json');execution=_direct(stop,OLD/'execution.json')
    terminal=_direct(stop,OLD/'terminal-summary.json')
    c.require(terminal['models_complete'] is False and terminal['passed'] is False
        and terminal['error']['type']=='PermissionError','same recorded filesystem stop')
    c.require(cfg['scope_registry']==oldcfg['scope_registry'] and cfg['scope_dag']==oldcfg['scope_dag']
        and cfg['pilot_ids']==oldcfg['pilot_ids'] and cfg['labels']==oldcfg['labels'],
        'all120 source members/calibration folds/labels identical')
    for key in ('M','M_score','t','lambda_x'):
        c.require(cfg[key]==oldcfg[key],'unchanged source scientific configuration '+key)
    for key in ('evaluation_entries','evaluation_fixed','source_evaluation_policy'):
        if key in cfg:c.require(cfg[key]==oldcfg[key],'unchanged source query evaluation contract '+key)
    core={}
    for name in (*SCIENCE_CORE,'evaluation.py','transfer_analysis.py'):
        expected=execution['files'][name]
        c.checked(c.ROOT/execution['snapshot']/name,expected,'stopped immutable scientific source '+name)
        c.checked(c.CODE/name,expected,'recovery scientific source unchanged '+name);core[name]=expected
    restoration=_direct(stop,OLD/'restoration-complete.json');c.verify_receipt(OLD/'restoration-complete.json')
    pilotmarker=OLD/'reuse/pilot-catalog-complete.json';pilot_seal=_direct(restoration,pilotmarker)
    c.verify_receipt(pilotmarker)
    pilot=_direct(pilot_seal,OLD/'reuse/pilot-catalog.json')
    c.require(pilot['passed'] and pilot['counts']['classifier_endpoints']==108
        and pilot['counts']['strict_probes']==8 and pilot['counts']['C9_kernels']==16,
        'accepted pilot capabilities preserved behind old restoration chain')
    for name,h in pilot['scientific_core'].items():c.require(core[name]==h,'pilot and stopped core exact identity')
    # The old mutable registry supplies candidates, not new historical authority.
    registered=c.read(OLD/'classification/endpoint-registry.json')['endpoints']
    keys=[(e['scope_id'],e['arm']) for e in registered]
    c.require(len(keys)==len(set(keys))==315 and len({s for s,a in keys})==35,'same fully registered35 roles/315 models')
    models={};files=[];new_fit=0;extras=[];allentries={}
    for role in cfg['source_tasks']:
        c.guard();sid=role['id']
        for arm in ARMS:
            marker=OLD/'pilot/scopes'/sid/'models'/(arm+'.complete.json')
            if not c.fs(marker).exists():continue
            entry=_endpoint(marker,old_contract_sha,role,arm)
            c.require((sid,arm) not in allentries,'unique canonical source endpoint')
            allentries[(sid,arm)]=entry;models.setdefault(sid,{})[arm]=entry
            new_fit+=entry['original_run_new_fit'];files.extend([marker,c.ROOT/entry['path'],c.ROOT/entry['metadata_path']])
            if (sid,arm) not in keys:extras.append((sid,arm))
    c.require(len(allentries)==318 and set(extras)=={(PARTIAL_SCOPE,a) for a in PARTIAL_ARMS},
        'exact315 registered plus3 accepted partial candidates, no fabricated completion')
    for e in registered:
        current=allentries[(e['scope_id'],e['arm'])]
        for field in ('path','sha256','metadata_path','metadata_sha256','risk_fingerprint','complete_path','risk_audit'):
            c.require(current[field]==e[field],'old registry agrees with canonical accepted output '+field)
    completed={sid for sid,v in models.items() if len(v)==9};c.require(len(completed)==35,'35 whole roles, not36')
    material_values={};material_records=[]
    for sid in sorted(completed):
        c.guard();directory=OLD/'classification/materials'/hashlib.sha256(sid.encode()).hexdigest()[:20]
        marker=c.verify_receipt(directory/'complete.json')
        c.require(marker.get('role_id')==sid and marker['parent_fingerprints']=={a:e['risk_fingerprint'] for a,e in models[sid].items()},
            'material producer binds every accepted role risk fingerprint')
        md=_direct(marker,directory/'audit.json')
        c.require(md['passed'] and md['role_id']==sid and md['contract_sha256']==old_contract_sha,'same training material contract')
        p=directory/'new-risk-values.pt';name=c.rel(p);c.require(name in marker['files'],'canonical stopped risk payload seal')
        descriptor=dict(path=name,sha256=marker['files'][name],complete=c.descriptor(directory/'complete.json'),
            material_audit=c.descriptor(directory/'audit.json'),source_scope_id=sid,
            parent_fingerprints=deepcopy(marker['parent_fingerprints']),must_replay_loaded_risk_fingerprints=True)
        material_values[sid]=descriptor;material_records.append(dict(scope_id=sid,**descriptor))
        files.extend([directory/'complete.json',p,directory/'audit.json'])
    c.require(PARTIAL_SCOPE not in material_values,'partial role has no material seal; must regenerate and replay')
    # Re-authenticate only opaque pilot parameter/kernel identities; no torch.
    for values in pilot['probes'].values():
        for e in values.values():
            marker=c.verify_receipt(c.ROOT/e['complete_path'])
            for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
                c.require(marker['files'].get(e[pk])==e[hk],'accepted pilot probe direct member')
                c.checked(c.ROOT/e[pk],e[hk],'original pilot probe opaque SHA')
    for e in pilot['kernel_records']:
        marker=c.verify_receipt(c.ROOT/e['complete_path'])
        c.require(marker['files'].get(e['path'])==e['sha256'],'original pilot C9 pool direct producer')
    latest=c.read(OLD/'budget/latest.json')
    c.require(latest['stage']=='stopped-closed' and abs(latest['activity_seconds']-5768.214109420776)<1.,
        'inherit frozen old activity, not user waiting walltime')
    proof=dict(passed=True,version='KTA1-full-r1-compatible-source-recovery-v1',
        parent_stop=dict(path=c.rel(OLD/'stopped-complete.json'),sha256=STOP_SHA),
        parent_contract=dict(path=c.rel(OLD/'contract.json'),sha256=old_contract_sha),
        parent_restoration=c.descriptor(OLD/'restoration-complete.json'),parent_pilot_catalog=c.descriptor(pilotmarker),
        inherited_activity_seconds=latest['activity_seconds'],all_old_stop_records_preserved=True,
        original_scope_and_calibration_members_exact=True,scientific_core=core,
        models=models,material_values=material_values,material_records=material_records,
        probes=deepcopy(pilot['probes']),kernels=deepcopy(pilot['kernels']),kernel_records=deepcopy(pilot['kernel_records']),
        partial_role_requires_regeneration=PARTIAL_SCOPE,partial_role_accepted_arms=sorted(PARTIAL_ARMS),
        registered_endpoint_count=315,accepted_endpoint_count=318,fully_completed_roles=35,
        counts=dict(classifier_endpoints=318,registered_endpoints=315,unregistered_accepted_candidates=3,
            completed_source_roles=35,material_payloads=35,strict_probes=8,C9_kernels=16,
            original_full_r1_new_fits=int(new_fit),original_full_r1_reference_replays=318-int(new_fit),
            new_fits_in_this_certification=0),
        final_numerical_replay_still_mandatory=True,no_tensor_decodes=True,new_training=0,new_predictions=0,new_scoring=0,
        actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        audit_gap_from_historical_CMA1_preserved=True,old_runtime_audit_sequence_range=[15,6191],
        preclock_metadata_events_not_reconstructed=True,seconds=time.perf_counter()-started,
        opaque_members={c.rel(p):c.sha(p) for p in dict.fromkeys(files)})
    c.require(proof['counts']['original_full_r1_new_fits']==139,'record true new fits separately from imported endpoint replays')
    return proof


def persist(proof):
    c.guard();c.require(c.OUT.absolute()==NEW.absolute() and c.fs(c.OUT/'budget/origin.json').exists(),
        'new resumed budget origin before recovery catalog persistence')
    c.require(proof['passed'] and proof['accepted_endpoint_count']==318,'complete finite recovery catalog')
    path=c.OUT/'reuse/recovery-catalog.json';c.immutable(path,proof)
    files=[path,OLD/'stopped-complete.json',OLD/'restoration-complete.json',OLD/'reuse/pilot-catalog-complete.json',
        OLD/'classification/endpoint-registry.json',Path(__file__).absolute()]
    for name,h in proof['opaque_members'].items():c.checked(c.ROOT/name,h,'accepted own recovery member before seal');files.append(c.ROOT/name)
    return c.seal(c.OUT/'reuse/recovery-catalog-complete.json',list(dict.fromkeys(files)),metadata_only=True,
        new_fits=0,no_tensor_decodes=True,source_scope='complete-source120',parent_stop_preserved=True)


def engineering():
    """Pure artificial original-gate and closed-scope checks; no I/O needed."""
    good=dict(accepted=True,dimensions=167,local_dimensions=0,bias_regularized=False,lambda_x=.0025,
        policy=deepcopy(full_reuse.POLICY),max_gradient=1e-6,objective_replay_error=0.,gradient_replay_error=0.,objective=.5)
    full_reuse._numeric(good);bad=deepcopy(good);bad['max_gradient']=1.1e-5;rejected=False
    try:full_reuse._numeric(bad)
    except RuntimeError:rejected=True
    c.require(rejected,'recovery never weakens original numerical metadata gate')
    c.require(set(ARMS)=={'S','Raw','K00P','K00G',*NEW_ARMS()} and len(PARTIAL_ARMS)==3,
        'finite original matrix and accepted partial-arm list')
    return dict(passed=True,synthetic_only=True,original_gate_rejected=True,no_tensor_decodes=True,new_fits=0)


def NEW_ARMS():return ('K10P','K01P','K11P','K11G','K11Pperm')
