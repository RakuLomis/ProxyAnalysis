"""Metadata/opaque-SHA recovery of the remaining951 KTA1 transfer heads.

Classifiers and source evaluation remain the sealed Full-r2/Full-r3 results.
Only strict diagnostic probes, C9 caches and completed held-content ledgers
are referenced here; no tensor is decoded and no model/prediction is rerun.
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
R2=BASE/'full-r2';R3=BASE/'full-r3';R4=BASE/'full-r4';NEW=BASE/'full-r5'
PINNED={
    'R2-stop':'b2562ef35f51173d5e388286b8e36ded6987e5c95db79dd8d1ff718785e0f645',
    'R3-evaluation':'bd7fdaa18c9c1df872f1991ef2a3eddf7b8cae6662a324ff1e8579a7648d3bc8',
    'R4-timing':'54e5e10d14d4c15d3e8cd13d0d6719fad0e13da2266b33683fbc560ad5bd2881',
}
VARIANTS=('K00P','K10P','K01P','K11P','K11Pperm','K00G','K11G')
CORE=('conditional_kernel.py','diagnostics.py','risk_adapter.py','transfer_analysis.py','scopes.py','convex_head.py')
ALL_CORE=(*full_reuse.SCIENTIFIC_CORE,'evaluation.py','transfer_analysis.py')


def _direct(parent,path,expected=None):
    name=c.rel(path);c.require(name in parent['files'],'direct prior producer member '+name)
    digest=parent['files'][name]
    if expected is not None:c.require(digest==expected,'same direct prior SHA')
    return c.auth_json(path,digest,'certified transfer recovery metadata')


def _receipt(path,pin=None):
    if pin is not None:c.checked(path,pin,'pinned prior source stage')
    return c.verify_receipt(path)


def scientific_identity(cfg):
    """Exactly the pure transfer._code_identity formula, without Torch import."""
    return hashlib.sha256(c.data_bytes(dict(version='KTA1-full-source-fourlayer-parent-equal-v1',M=64,variants=VARIANTS,
        connection_score='M2;connection-equal-within-parent;parent-equal',
        aggregation='conditional-M64-per-parent-not-parent-mixture',
        scientific_code={name:c.sha(c.CODE/name) for name in CORE},legacy=cfg['legacy_code'],
        t=4.,lambda_x=.0025,probe='strict-source-content/target-business-out'))).hexdigest()


def _authorization():
    c.require(c.OUT.absolute()==NEW.absolute() and c.fs(NEW/'budget/origin.json').exists(),
        'new Full-r5 authorized cumulative budget before recovery')
    path=NEW/'budget/source-full-authorization.json';a=c.read(path)
    hard=a.get('cumulative_hard_seconds',a.get('hard_seconds'))
    gate=a.get('conservative_forecast_gate_seconds',a.get('forecast_gate_seconds'))
    c.require(a.get('passed') is True and hard==36*3600 and gate==28.8*3600,
        'explicit user-approved36h hard/28.8h forecast policy')
    for field in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        c.require(a.get(field) is False,'no added observation permission '+field)
    return c.descriptor(path),a


def _probe(record,cfg,contract_sha):
    sid=record['role_id'];content=record['content'];role=cfg['scope_registry'][sid]
    c.require(content in role['C_contents'] and content not in role['validation_contents'],'registered strict held-C probe content')
    entry=deepcopy(record['entry']);arm='probe-'+hashlib.sha256(content.encode()).hexdigest()[:12]
    c.require(entry['scope_id']==sid and entry['arm']==arm and entry['accepted'],'strict probe identity')
    receipt=_receipt(c.ROOT/entry['complete_path'])
    c.require(receipt['scope_id']==sid and receipt['arm']==arm and receipt['contract_sha256']==contract_sha
        and receipt['risk_fingerprint']==entry['risk_fingerprint'],'same strict probe producing contract/risk')
    md=_direct(receipt,c.ROOT/entry['metadata_path'],entry['metadata_sha256'])
    c.require(md['scope_id']==sid and md['arm']==arm and md['accepted'] and md['passed']
        and md['contract_sha256']==contract_sha and md['risk_fingerprint']==entry['risk_fingerprint']
        and md['risk_audit']==entry['risk_audit'] and md['parameter_path']==entry['path'] and md['sha256']==entry['sha256'],
        'same accepted strict probe parameter/sidecar')
    c.require(receipt['files'].get(entry['path'])==entry['sha256'],'strict probe parameter direct seal')
    c.checked(c.ROOT/entry['path'],entry['sha256'],'opaque strict probe parameter, not deserialized')
    full_reuse._numeric(entry['risk_audit'])
    c.require(entry['risk_audit']['row_count']==172 and md['lambda_x']==.0025 and md['t']==4.
        and md['tau']==0. and md['bias_regularized'] is False
        and abs(md['expected_objective']-entry['risk_audit']['objective'])<1e-10,'same strict source risk and numerical gates')
    audit=record['scope_audit'];business=int(cfg['content_labels'][content])
    c.require(audit['passed'] and audit['whole_source_content_excluded'] and audit['target_business_excluded']
        and audit['held_content']==content and audit['held_business']==business and audit['rows']==172
        and audit['source_rows']==136 and audit['target_C_rows']==36 and not audit['full_C_scaler_reused'],
        'source-content and entire target-business exclusions before independent probe scale')
    for field in ('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads'):
        c.require(md.get(field)==0,'probe fitting preserves original observation boundary')
    entry.update(held_content=content,held_business=business,new_fit=False,reused=True,
        original_probe_new_fit=bool(md['new_fit']),must_replay_original_risk=True,
        original_mu_scale_must_equal=True,original_complete_sha256=c.sha(c.ROOT/entry['complete_path']))
    return entry


def _pool(record,cfg):
    sid,headid,kind=record['role_id'],record['head_id'],record['kind'];role=cfg['scope_registry'][sid]
    c.require(kind in ('P','G'),'same P/G calibration kernel')
    heads=[h for h in cfg['scope_dag'][sid]['heads'] if h['id']==headid]
    c.require(len(heads)==1,'registered calibration head');head=heads[0]
    item=deepcopy(record['record']);marker=c.ROOT/item['complete_path']
    c.checked(marker,item['complete_sha256'],'accepted calibration producer SHA');receipt=_receipt(marker)
    c.require(receipt['role_id']==sid and receipt['kind']==kind and receipt['train_contents']==sorted(head['train_contents'])
        and len(receipt['train_contents'])==9 and receipt['logical_ridge']==10
        and receipt['input_sha256'] and receipt['audit']==item['audit'] and receipt['audit']['passed'],
        'unchanged full/LOCO calibration content and raw input identity')
    c.require(receipt['files'].get(item['path'])==item['sha256'],'C9 pool directly sealed')
    c.checked(c.ROOT/item['path'],item['sha256'],'opaque C9 pool, no tensor decoding')
    key=(sid,kind,__import__('scopes').scope_key(head['train_contents']))
    result=dict(scope_id=sid,head_id=headid,kind=kind,train_contents=sorted(head['train_contents']),
        complete=dict(path=item['complete_path'],sha256=item['complete_sha256']),
        path=item['path'],sha256=item['sha256'],input_sha256=receipt['input_sha256'],
        must_replay_current_input_fingerprint=True,must_audit_loaded_nested_scope=True,new_center_fits=0)
    return key,result


def _content(entry,cfg,identity):
    value=deepcopy(entry);sid,headid,content=(value[k] for k in ('role_id','head_id','content'))
    role=cfg['scope_registry'][sid];heads=[h for h in cfg['scope_dag'][sid]['heads'] if h['id']==headid]
    c.require(len(heads)==1 and content in heads[0]['held_contents'] and content not in heads[0]['train_contents'],
        'complete held content retains original registered source/fold exclusions')
    marker=c.ROOT/value['complete_path'];c.checked(marker,value['complete_sha256'],'accepted held-content producer')
    receipt=_receipt(marker)
    c.require(receipt['role_id']==sid and receipt['head_id']==headid and receipt['content']==content
        and receipt['scientific_identity']==identity and receipt['parent_rows']==84 and receipt['cells']==14,
        'same seven-output, T4/S8, parent-equal scientific interpretation')
    result=_direct(receipt,c.ROOT/value['results_path'],value['results_sha256'])
    c.require(result['passed'] and result['scientific_identity']==identity and result['parent_equal']
        and result['source_deployment_equal'] and result['content_equal_downstream']
        and result['prediction_SHA_unchanged_after_truth'] and len(result['per_parent'])==84 and len(result['records'])==14,
        'already accepted committed-prediction and equal-parent scoring evidence')
    for field in ('source_query_reads','H_reads','query_pre_reads','target_U_training_numeric_reads'):
        c.require(receipt.get(field)==0,'old content diagnostic observation boundary')
    c.require({(r['path'],r['variant']) for r in result['records']}=={(p,v) for p in ('T','S') for v in VARIANTS},
        'no candidate, route, or scientific control omitted')
    value.update(imported_without_generation_or_scoring=True,original_complete_sha256=value['complete_sha256'])
    return (sid,headid,content),value


def stage(cfgold=None):
    """Return cfg/reuse/proof; only called after complete R4 and new budget."""
    started=time.perf_counter();c.guard();authority,a=_authorization()
    oldstop=_receipt(R2/'stopped-complete.json',PINNED['R2-stop'])
    c.require(oldstop['execution_passed'] is False,'original Full-r2 forecast stop remains stopped')
    oldcfg=_direct(oldstop,R2/'inventory.json');oldexec=_direct(oldstop,R2/'execution.json')
    if cfgold is not None:c.require(cfgold==oldcfg,'exact original Full-r2 inventory before recovery')
    evaluation=_receipt(R3/'evaluation-stage-complete.json',PINNED['R3-evaluation'])
    c.require(evaluation['execution_passed'] is True,'source classification evaluation already accepted')
    evalseal=_receipt(R3/'evaluation/complete.json')
    evaluation_terminal=_direct(evaluation,R3/'terminal-summary.json')
    c.require(evaluation_terminal['source_evaluation_stage_complete'] is True
        and evaluation_terminal['actual_H_completed'] is False,'preserved source-only evaluation, not newH')
    timing=_receipt(R4/'timing-stage-complete.json',PINNED['R4-timing'])
    c.require(timing['execution_passed'] is True and timing['full960_resumed'] is False,'fixed timing completed without automatic full-run activation')
    timingcfg=_direct(timing,R4/'inventory.json');timingexec=_direct(timing,R4/'execution.json')
    timingseal=_direct(timing,R4/'fixed-timing/complete.json');_receipt(R4/'fixed-timing/complete.json')
    reconciliation=_direct(timing,R4/'budget/reassessment-complete.json');_receipt(R4/'budget/reassessment-complete.json')
    forecast=_direct(reconciliation,R4/'budget/full-diagnostic-reassessment.json')
    c.require(math.isfinite(forecast['projected_cumulative_seconds']) and forecast['projected_cumulative_seconds']<=28.8*3600,
        'complete fixed-timing primary forecast passes explicitly revised28.8h gate')
    c.require(reconciliation['full_gate_passed']==forecast['diagnostic_full_gate_passed'],
        'old24h gate record preserved verbatim, not relabelled as success')
    cfg=deepcopy(oldcfg)
    for key in ('scope_registry','scope_dag','source_tasks','content_labels','legacy_code','pilot_ids','labels'):
        c.require(oldcfg[key]==timingcfg[key],'same full source scope, legacy functions and semantic labels '+key)
    source={}
    for name in (*full_reuse.SCIENTIFIC_CORE,'evaluation.py','transfer_analysis.py'):
        h=oldexec['files'][name];c.require(timingexec['files'][name]==h,'R2/R4 frozen scientific source matches')
        c.checked(c.ROOT/oldexec['snapshot']/name,h,'original accepted immutable scientific source')
        c.checked(c.CODE/name,h,'resumed scientific source unchanged');source[name]=h
    identity=scientific_identity(cfg)
    original_modelseal=_direct(oldstop,R2/'models-complete.json');_receipt(R2/'models-complete.json')
    c.require(original_modelseal['source_only'] and original_modelseal['endpoints']==1080,'preserve all1080 classifiers, no refitting')
    # The source evaluation already authenticated and reused these same1080
    # opaque model bytes; the original global manifest is checked again here.
    definitions=_direct(timingseal,R4/'fixed-timing/definition.json')
    reg4=_direct(timingseal,R4/'fixed-timing/registry.json')
    c.require(len(reg4['head_measurements'])==8 and len(reg4['role_preparations'])==4
        and len(reg4['probes'])==48 and len(reg4['pools'])==16 and len(reg4['contents'])==24,
        'complete original eight fixed timing heads')
    reg2=c.read(R2/'transfer/registry.json')
    c.require(reg2['scientific_identity']==identity and len(reg2['heads'])==1 and len(reg2['contents'])==3
        and len(reg2['probes'])==12 and len(reg2['pools'])==2,'old complete first head is separate finite prior work')
    for parent in (reg2,reg4):
        for key in ('source_query_reads','H_reads','query_pre_reads','target_U_training_numeric_reads'):
            c.require(parent[key]==0,'diagnostic producer forbidden observation count')
    probes={};pools={};contents={};contract2=oldstop['files'][c.rel(R2/'contract.json')]
    contract4=timing['files'][c.rel(R4/'contract.json')]
    for registry,sha in ((reg2,contract2),(reg4,contract4)):
        for record in registry['probes']:
            entry=_probe(record,cfg,sha);key=(record['role_id'],record['content'])
            c.require(key not in probes,'strict source-content probe not counted twice');probes[key]=entry
        for record in registry['pools']:
            key,value=_pool(record,cfg);c.require(key not in pools,'same C9 scope not counted twice');pools[key]=value
        for record in registry['contents']:
            key,value=_content(record,cfg,identity);c.require(key not in contents,'held content result not counted twice');contents[key]=value
    c.require(len(probes)==60 and len(pools)==18 and len(contents)==27,'exact existing60 probes/18 C9 pools/27 content records')
    completed=sorted({(sid,head) for sid,head,content in contents})
    c.require(len(completed)==9 and all(sum((s,h)==key for s,h,content in contents)==3 for key in completed),
        'nine full heads rather than partial-content credit')
    prepared=sorted({sid for sid,content in probes})
    c.require(len(prepared)==5 and all(sum(s==sid for s,content in probes)==12 for sid in prepared),
        'five fully prepared source roles, twelve probes each')
    inherited={}
    for (sid,kind,key),p in pools.items():inherited.setdefault(sid,{}).setdefault(kind,{})[key]=dict(complete=p['complete'])
    cfg.update(active_stage='full-transfer-diagnostics',full_transfer_resume_authorized=True,
        source_full_authorization=authority,inherited_C9_caches=inherited,
        classification_model_refitting=False,source_evaluation_rerun=False,
        training_authorized_in_this_stage='strict diagnostic probes only',source_query_allowed=False,
        source_models_complete=c.descriptor(R2/'models-complete.json'),
        completed_source_evaluation=c.descriptor(R3/'evaluation-stage-complete.json'),
        original_24h_forecast_gate_record_preserved=c.descriptor(R4/'budget/full-diagnostic-reassessment.json'))
    proof=dict(passed=True,version='KTA1-existing-transfer-content-recovery-v1',metadata_only=True,
        parent_R2_stop=dict(path=c.rel(R2/'stopped-complete.json'),sha256=PINNED['R2-stop']),
        parent_source_models=c.descriptor(R2/'models-complete.json'),
        parent_R3_evaluation=dict(path=c.rel(R3/'evaluation-stage-complete.json'),sha256=PINNED['R3-evaluation']),
        parent_R3_scored_evaluation=c.descriptor(R3/'evaluation/complete.json'),
        parent_R4_timing=dict(path=c.rel(R4/'timing-stage-complete.json'),sha256=PINNED['R4-timing']),
        parent_R4_reassessment=c.descriptor(R4/'budget/reassessment-complete.json'),
        new_budget_authority=authority,old24h_gate_passed=forecast['diagnostic_full_gate_passed'],
        old24h_forecast_seconds=forecast['projected_cumulative_seconds'],new28p8h_primary_gate_passed=True,
        scientific_identity=identity,scientific_core=source,
        scope_registry_sha256=hashlib.sha256(c.data_bytes(cfg['scope_registry'])).hexdigest(),
        probes=[dict(role_id=s,content=v,entry=e) for (s,v),e in probes.items()],
        pools=list(pools.values()),contents=list(contents.values()),
        completed_head_ids=[h for s,h in completed],prepared_role_ids=prepared,
        counts=dict(classifiers_preserved=1080,source_statistics_preserved=True,strict_probes=60,
            C9_kernels=18,completed_contents=27,completed_heads=9,prepared_roles=5,remaining_heads=951,
            new_fits_in_this_recovery=0,new_inference=0,new_scoring=0),
        new_tensor_decodes=0,new_main_model_fits=0,new_predictions=0,new_statistics=0,
        source_query_reads=0,actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        all_old_stop_and_gate_records_preserved=True,original_probe_risk_and_coordinates_replay_required=True,
        seconds=time.perf_counter()-started)
    reuse=dict(probe_entries=probes)
    return cfg,reuse,proof


def import_contents(proof):
    """Publish authenticated accepted.json aliases; never copy or rescore data."""
    c.guard();c.require(c.OUT.absolute()==NEW.absolute() and c.fs(c.OUT/'contract.json').exists(),
        'new frozen transfer-only contract before importing prior results')
    contract=c.read(c.OUT/'contract.json')
    c.require(contract.get('full_transfer_resume_authorized') is True
        and contract.get('classification_model_refitting') is False and contract.get('source_evaluation_rerun') is False,
        'no new classifier fit or main source evaluation in transfer recovery')
    c.require(proof['passed'] and proof['counts']['completed_contents']==27 and proof['new28p8h_primary_gate_passed'],
        'only certified original27 content aliases')
    manifest=c.OUT/'reuse/transfer-catalog.json';c.immutable(manifest,proof)
    files=[manifest,c.OUT/'contract.json',Path(__file__).absolute()]
    for key in ('parent_R2_stop','parent_source_models','parent_R3_evaluation','parent_R3_scored_evaluation','parent_R4_timing','parent_R4_reassessment','new_budget_authority'):
        d=proof[key];c.checked(c.ROOT/d['path'],d['sha256'],'prior source phase authority');files.append(c.ROOT/d['path'])
    pointers=[]
    for old in proof['contents']:
        c.guard();marker=c.ROOT/old['complete_path'];c.checked(marker,old['complete_sha256'],'same old held-content complete at handoff')
        receipt=_receipt(marker);c.require(receipt['scientific_identity']==proof['scientific_identity'],'same frozen transfer computation')
        c.checked(c.ROOT/old['results_path'],old['results_sha256'],'same old score file at handoff')
        key=hashlib.sha256((old['role_id']+'|'+old['head_id']+'|'+old['content']).encode()).hexdigest()[:24]
        path=c.OUT/'transfer/contents'/key/'accepted.json'
        pointer=dict(old,imported_from_catalog=c.descriptor(manifest),imported_without_generation_or_scoring=True)
        c.immutable(path,pointer);files.extend([path,marker,c.ROOT/old['results_path']]);pointers.append(c.descriptor(path))
    for row in proof['probes']:
        e=row['entry'];files.extend(c.ROOT/e[k] for k in ('complete_path','path','metadata_path'))
    for row in proof['pools']:
        files.extend([c.ROOT/row['complete']['path'],c.ROOT/row['path']])
    receipt=c.OUT/'reuse/transfer-catalog-complete.json'
    c.seal(receipt,list(dict.fromkeys(files)),metadata_only=True,imported_content_pointers=27,new_model_fits=0,
        new_tensor_decodes=0,new_predictions=0,new_scoring=0,original_results_not_overwritten=True)
    return dict(passed=True,complete=c.descriptor(receipt),content_pointers=pointers,
        completed_head_ids=proof['completed_head_ids'],prepared_role_ids=proof['prepared_role_ids'])


def engineering():
    """Pure formulas only: no R4 artifacts, payloads, or budget mutation."""
    cfg=dict(legacy_code={'synthetic':dict(path='artificial.py',sha256='0'*64)})
    # Keys bind role, head andcontent, rather than content alone across folds.
    one=hashlib.sha256('s|h1|c'.encode()).hexdigest()[:24]
    two=hashlib.sha256('s|h2|c'.encode()).hexdigest()[:24]
    c.require(one!=two and 960-9==951 and 1440-60==1380 and 1920-18==1902,
        'reuse counts preserve scope and scientific matrix')
    c.require(25.62*3600>24*3600 and 25.62*3600<28.8*3600,'new approval does not relabel old24h gate')
    return dict(passed=True,synthetic_only=True,remaining_heads=951,remaining_probe_slots=1380,
        remaining_kernel_scopes=1902,old24h_gate_preserved=True,no_tensor_decodes=True,new_fits=0)
