"""Metadata-only handoff of Full-r2's1080 frozen models to source evaluation.

This stage changes execution order, not training or scientific estimators.
All old sidecars and stop receipts remain intact. A newly owned global model
barrier binds the unchanged parameters to the current evaluation contract.
No model/table/tensor deserialization, fitting, inference or scoring occurs.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import time
import common as c
import full_reuse

BASE=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01'
OLD=BASE/'full-r2'
NEW=BASE/'full-r3'
STOP_SHA='b2562ef35f51173d5e388286b8e36ded6987e5c95db79dd8d1ff718785e0f645'
MODELS_SHA='937f3e7ceb2421cd21181664f7c3197b9416791f4b90f586bce64cbb21238367'
ARMS=('S','Raw','K00P','K00G','K10P','K01P','K11P','K11G','K11Pperm')
_COUNTERS=dict(model_tensor_decodes=0,query_payload_reads=0,new_training=0,new_inference=0,new_scoring=0)


def _direct(parent,path,digest=None):
    name=c.rel(path);c.require(name in parent['files'],'original directly sealed member '+name)
    expected=parent['files'][name]
    if digest is not None:c.require(expected==digest,'same supplied producer SHA')
    c.checked(path,expected,'frozen source-evaluation handoff member');return c.read(path)


def _entry(entry,global_seal,old_contract_sha,scopes):
    sid,arm=entry['scope_id'],entry['arm']
    c.require(sid in scopes and arm in ARMS and entry['accepted'],'registered complete frozen classifier')
    for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
        c.require(global_seal['files'].get(entry[pk])==entry[hk],'parameter and sidecar directly bound by original global seal')
        c.checked(c.ROOT/entry[pk],entry[hk],'unchanged classifier opaque source')
    c.require(entry['complete_path'] in global_seal['files'],'own endpoint complete directly bound by original global seal')
    marker=_direct(global_seal,c.ROOT/entry['complete_path']);c.verify_receipt(c.ROOT/entry['complete_path'])
    md=_direct(marker,c.ROOT/entry['metadata_path'],entry['metadata_sha256'])
    c.require(marker['scope_id']==sid and marker['arm']==arm and marker['contract_sha256']==old_contract_sha
        and marker['risk_fingerprint']==entry['risk_fingerprint']==md['risk_fingerprint'],
        'scope/risk/contract original producer agreement')
    c.require(md['accepted'] and md['passed'] and md['scope_id']==sid and md['arm']==arm
        and md['contract_sha256']==old_contract_sha and md['parameter_path']==entry['path']
        and md['sha256']==entry['sha256'] and md['risk_audit']==entry['risk_audit'],
        'preserved original parameter/sidecar numerical identity')
    c.require(md['t']==4. and md['tau']==0. and md['lambda_x']==.0025 and md['bias_regularized'] is False,
        'unchanged hard-CE W-only L2 risk')
    full_reuse._numeric(md['risk_audit'])
    c.require(abs(md['risk_audit']['objective']-md['expected_objective'])<1e-10,'original endpoint objective replay')
    for field in ('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads'):
        c.require(md[field]==0,'no forbidden original fit observation '+field)
    value=deepcopy(entry)
    value.update(new_fit=False,reused=True,new_baseline_fit=False,
        original_full_r2_new_fit=bool(entry['new_fit']),original_full_r2_reused=bool(entry['reused']),
        original_complete_sha256=global_seal['files'][entry['complete_path']],
        original_contract_sha256=old_contract_sha,parameter_source='frozen-KTA1-full-r2',
        no_new_fitting_in_evaluation_stage=True,use_original_stored_mu_scale=True)
    return value


def stage(cfgold=None):
    """Return (unchanged-science cfg,1080-model proof), metadata/opaque only."""
    start=time.perf_counter();c.guard()
    c.require(c.OUT.absolute()==NEW.absolute(),'new full-r3 evaluation namespace')
    c.require(c.fs(c.OUT/'budget/origin.json').exists(),'resume approved cumulative budget before handoff')
    c.checked(OLD/'stopped-complete.json',STOP_SHA,'preserved Full-r2 stop authority')
    stop=c.verify_receipt(OLD/'stopped-complete.json')
    c.require(stop['passed'] and stop['execution_passed'] is False,'old diagnostic forecast stop remains stopped')
    old_cfg=_direct(stop,OLD/'inventory.json');old_contract=_direct(stop,OLD/'contract.json')
    old_execution=_direct(stop,OLD/'execution.json');terminal=_direct(stop,OLD/'terminal-summary.json')
    c.require(terminal['models_complete'] is True and terminal['evaluation_complete'] is False
        and terminal['evaluation'] is None and terminal['error']['type']=='TimeoutError'
        and terminal['error']['message']=='KTA1 source-full conservative cumulative24h forecast gate',
        'classification complete, evaluation unread, stopped only on transfer forecast')
    readers=terminal['permissions']
    for r in readers.values():
        for field in ('H_reads','query_pre_reads','target_U_training_numeric_reads'):
            c.require(r.get(field)==0,'old frozen observation permission '+field)
    c.require(readers['source_evaluation_reader']['post_package_reads']==0
        and readers['source_evaluation_reader']['label_package_reads']==0,'no prior source-query prediction or label opening')
    if cfgold is not None:c.require(cfgold==old_cfg,'caller inventory is the exact sealed prior source definition')
    c.require(len(old_cfg['source_tasks'])==120 and len(old_cfg['scope_registry'])==120,'same120 source tasks')
    for key in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        c.require(old_cfg[key] is False,'source evaluation cannot add '+key)
    model_seal=_direct(stop,OLD/'models-complete.json',MODELS_SHA);c.verify_receipt(OLD/'models-complete.json')
    contract_sha=stop['files'][c.rel(OLD/'contract.json')]
    c.require(model_seal['passed'] and model_seal['source_only'] and model_seal['endpoints']==1080
        and model_seal['contract_sha256']==contract_sha,'original globally complete same-risk models')
    candidates=[name for name in model_seal['files'] if Path(name).name=='endpoint-registry.json']
    c.require(len(candidates)==1,'one globally sealed original classifier registry')
    registry=_direct(model_seal,c.ROOT/candidates[0]);endpoints=registry['endpoints']
    keys=[(e['scope_id'],e['arm']) for e in endpoints]
    c.require(len(keys)==len(set(keys))==1080
        and set(keys)=={(sid,arm) for sid in old_cfg['scope_registry'] for arm in ARMS},'complete source matrix, no new arm or omitted control')
    core={}
    for name in (*full_reuse.SCIENTIFIC_CORE,'evaluation.py'):
        digest=old_execution['files'][name]
        c.checked(c.ROOT/old_execution['snapshot']/name,digest,'original frozen scientific implementation')
        c.checked(c.CODE/name,digest,'current mathematical source unchanged')
        core[name]=digest
    values=[_entry(e,model_seal,contract_sha,old_cfg['scope_registry']) for e in endpoints]
    c.require(sum(e['original_full_r2_new_fit'] for e in values)==509,'prior fit bookkeeping preserved separately from zero new fits')
    cfg=deepcopy(old_cfg)
    cfg.update(execution_stage='source-full',active_stage='source-evaluation-first',
        training_authorized_in_this_stage=False,transfer_execution_in_this_stage=False,
        reuse_all_frozen_classifiers=True,model_parameter_refitting_allowed=False,new_scaling_allowed=False,
        source_evaluation_only=True,full_source_diagnostics_complete=False,
        original_classification_contract=dict(path=c.rel(OLD/'contract.json'),sha256=contract_sha),
        old_transfer_forecast_stop_preserved=dict(path=c.rel(OLD/'stopped-complete.json'),sha256=STOP_SHA))
    c.require(cfg['evaluation_entries']==old_contract['evaluation_entries']
        and cfg['evaluation_fixed']==old_contract['evaluation_fixed']
        and cfg['source_evaluation_policy']==old_contract['source_evaluation_policy'],
        'same typed source-query capability and fixed inference/statistical estimators')
    c.require(cfg['source_evaluation_policy']['primary_aggregation']=='pool full-six confusion within query-deployment x mask; equal12cells',
        'retain approved12cell full-six estimator')
    authorization=c.OUT/'budget/source-full-authorization.json'
    if c.fs(authorization).exists():cfg['source_full_authorization']=c.descriptor(authorization)
    proof=dict(passed=True,version='KTA1-frozen-model-source-evaluation-first-v1',
        parent_stop=dict(path=c.rel(OLD/'stopped-complete.json'),sha256=STOP_SHA),
        parent_models=dict(path=c.rel(OLD/'models-complete.json'),sha256=MODELS_SHA),
        parent_contract=dict(path=c.rel(OLD/'contract.json'),sha256=contract_sha),
        original_inventory=dict(path=c.rel(OLD/'inventory.json'),sha256=stop['files'][c.rel(OLD/'inventory.json')]),
        scientific_core=core,endpoints=values,source_tasks=120,models=1080,
        original_new_fits=509,original_reused_endpoints=571,current_stage_new_fits=0,current_stage_reused_models=1080,
        all_old_records_preserved=True,old_transfer_stop_not_reclassified=True,
        same_scope_members_and_target_masks=True,same_query_capabilities=True,same_stored_coordinates=True,
        no_new_normalization=True,source_query_pre_allowed=False,actual_H_allowed=False,
        target_U_training_numeric_allowed=False,query_post_requires_new_global_model_barrier=True,
        labels_require_all25920_predictions_sealed=True,
        transfer_not_resumed_or_declared_complete=True,metadata_only=True,**_COUNTERS,
        seconds=time.perf_counter()-start)
    return cfg,proof


def seal_models(proof):
    """Seal alias registry and new global barrier after the new contract exists."""
    c.guard();c.require(c.OUT.absolute()==NEW.absolute() and c.fs(c.OUT/'budget/origin.json').exists(),
        'new owned evaluation execution budget')
    c.require(proof['passed'] and proof['models']==1080 and proof['current_stage_new_fits']==0,'complete frozen-model handoff')
    contract=c.read(c.OUT/'contract.json')
    c.require(contract['active_stage']=='source-evaluation-first' and contract['training_authorized_in_this_stage'] is False
        and contract['reuse_all_frozen_classifiers'] is True,'new contract permits evaluation, no refitting')
    old_cfg=c.auth_json(c.ROOT/proof['original_inventory']['path'],proof['original_inventory']['sha256'],'frozen source inventory')
    for key in ('scope_registry','evaluation_entries','evaluation_fixed','source_evaluation_policy','labels'):
        c.require(contract[key]==old_cfg[key],'new evaluation contract has identical '+key)
    catalog=c.OUT/'reuse/evaluation-model-catalog.json';c.immutable(catalog,proof)
    catalog_marker=c.OUT/'reuse/evaluation-model-catalog-complete.json'
    c.seal(catalog_marker,[catalog,c.ROOT/proof['parent_stop']['path'],c.ROOT/proof['parent_models']['path'],Path(__file__).absolute()],
        metadata_only=True,new_fits=0,new_inference=0,new_scoring=0,old_source_stop_preserved=True)
    registry=c.OUT/'classification/endpoint-registry.json'
    c.immutable(registry,dict(passed=True,endpoints=proof['endpoints'],new_fits=0,reused_models=1080,
        original_full_r2_new_fits=509,original_full_r2_reused_endpoints=571,
        parameter_values_unchanged=True,original_sidecars_preserved=True))
    files=[registry,c.OUT/'contract.json',catalog_marker,c.ROOT/proof['parent_models']['path']]
    for e in proof['endpoints']:
        files.extend(c.ROOT/e[k] for k in ('path','metadata_path','complete_path'))
    marker=c.OUT/'models-complete.json';c.seal(marker,list(dict.fromkeys(files)),source_only=True,total=1080,endpoints=1080,
        contract_sha256=c.sha(c.OUT/'contract.json'),new_fits=0,reused_models=1080,actual_H_allowed=False,
        source_query_post_not_yet_read=True,old_transfer_forecast_stop_preserved=True)
    return dict(passed=True,endpoints=proof['endpoints'],model_barrier=c.descriptor(marker),
        catalog_complete=c.descriptor(catalog_marker),new_fits=0,reused_models=1080)


def engineering():
    good=dict(accepted=True,dimensions=167,local_dimensions=0,bias_regularized=False,lambda_x=.0025,
        policy=deepcopy(full_reuse.POLICY),max_gradient=1e-6,objective_replay_error=0.,gradient_replay_error=0.,objective=.5)
    full_reuse._numeric(good);bad=deepcopy(good);bad['max_gradient']=1.00001e-5;rejected=False
    try:full_reuse._numeric(bad)
    except RuntimeError:rejected=True
    c.require(rejected,'handoff cannot weaken recorded original numerical gates')
    c.require(len(ARMS)==9 and 120*len(ARMS)==1080,'unchanged finite classifier matrix')
    return dict(passed=True,synthetic_only=True,new_fits=0,model_tensor_decodes=0,source_query_reads=0,
        H_reads=0,query_pre_reads=0,original_sidecars_not_rewritten=True)
