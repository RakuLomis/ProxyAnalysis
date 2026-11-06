"""Full-r6 metadata recovery after the Full-r5 C9 import receipt stop.

Only authenticated producer metadata and opaque file SHA values are consumed.
No model, kernel, Arrow table, forecast tensor or new score is decoded here.
Existing probe references still require original-risk/coordinate replay by
the unchanged numerical caller. The incomplete Full-r5 import is excluded.
"""
from __future__ import annotations
from copy import deepcopy
import hashlib
from pathlib import Path
import time
import common as c
import transfer_recovery as old
from transfer_forecast_ledger import TransferForecastLedger

BASE=old.BASE
R2=old.R2;R3=old.R3;R4=old.R4;R5=BASE/'full-r5';NEW=BASE/'full-r6'
PINNED=dict(old.PINNED,**{'R5-stop':'66b695df3d0a2237aee33c83516db47a713e6e39bc11e47b46d701e5274793b3'})
ZERO=('source_query_reads','H_reads','query_pre_reads','target_U_training_numeric_reads')


def _authorization():
    c.require(c.OUT.absolute()==NEW.absolute() and c.fs(NEW/'budget/origin.json').exists(),
        'new Full-r6 recovery budget origin before importing prior results')
    path=NEW/'budget/source-full-authorization.json';value=c.read(path)
    c.require(value.get('passed') is True and value.get('cumulative_hard_seconds')==129600.
        and value.get('conservative_forecast_gate_seconds')==103680.
        and value.get('closeout_reserve_seconds')==300. and value.get('full_transfer_resume_authorized') is True,
        'unchanged approved36h hard/28.8h forecast and5min closeout')
    for key in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        c.require(value.get(key) is False,'unchanged closed observation permission '+key)
    return c.descriptor(path),value


def _same_probe(left,right):
    c.require(left['path']==right['path'] and left['sha256']==right['sha256']
        and left['risk_fingerprint']==right['risk_fingerprint'] and left['scope_id']==right['scope_id']
        and left['arm']==right['arm'],'repeated probe wrapper is same opaque parameter and original risk')


def _same_pool(left,right):
    c.require(left['sha256']==right['sha256'] and left['input_sha256']==right['input_sha256']
        and left['scope_id']==right['scope_id'] and left['kind']==right['kind']
        and left['train_contents']==right['train_contents'],'repeated C9 pool is same bytes and scientific scope')


def _same_content(left,right):
    c.require(left['complete_sha256']==right['complete_sha256'] and left['results_sha256']==right['results_sha256']
        and left['complete_path']==right['complete_path'] and left['results_path']==right['results_path'],
        'repeated held-content alias retains original completed producer')


def stage(cfgold=None):
    """Certify48 content cells/60 probes/32 C9 pools and return cfg,reuse,proof."""
    started=time.perf_counter();c.guard();authority,a=_authorization()
    stop2=old._receipt(R2/'stopped-complete.json',PINNED['R2-stop'])
    evaluation=old._receipt(R3/'evaluation-stage-complete.json',PINNED['R3-evaluation'])
    timing=old._receipt(R4/'timing-stage-complete.json',PINNED['R4-timing'])
    stop5=old._receipt(R5/'stopped-complete.json',PINNED['R5-stop'])
    c.require(stop2['execution_passed'] is False and evaluation['execution_passed'] is True
        and timing['execution_passed'] is True and stop5['execution_passed'] is False,
        'all old completion and stop states retain original meaning')
    cfg2=old._direct(stop2,R2/'inventory.json');cfg4=old._direct(timing,R4/'inventory.json')
    cfg5=old._direct(stop5,R5/'inventory.json');cfg=deepcopy(cfg2)
    if cfgold is not None:c.require(cfgold==cfg2,'same original complete source inventory')
    execution2=old._direct(stop2,R2/'execution.json');execution4=old._direct(timing,R4/'execution.json')
    execution5=old._direct(stop5,R5/'execution.json')
    for key in ('scope_registry','scope_dag','source_tasks','content_labels','legacy_code','pilot_ids','labels'):
        c.require(cfg2[key]==cfg4[key]==cfg5[key],'same complete source design '+key)
    source={}
    for name in old.ALL_CORE:
        digest=execution2['files'][name]
        c.require(execution4['files'][name]==digest==execution5['files'][name],
            'unchanged accepted mathematical and numerical source '+name)
        c.checked(c.ROOT/execution2['snapshot']/name,digest,'original immutable numerical source')
        c.checked(c.CODE/name,digest,'resumed mathematical/numerical source unchanged')
        source[name]=digest
    identity=old.scientific_identity(cfg)
    source_models=old._direct(stop2,R2/'models-complete.json');old._receipt(R2/'models-complete.json')
    c.require(source_models['source_only'] and source_models['endpoints']==1080,'all1080 source classifiers remain sealed')
    old._receipt(R3/'evaluation/complete.json')
    evaluation_terminal=old._direct(evaluation,R3/'terminal-summary.json')
    c.require(evaluation_terminal['source_evaluation_stage_complete'] is True
        and evaluation_terminal['actual_H_completed'] is False,'source-only business evaluation remains complete')
    terminal=old._direct(stop5,R5/'terminal-summary.json');stopped=old._direct(stop5,R5/'stop-record.json')
    c.require(terminal['passed'] is False and stopped['passed'] is False
        and terminal['error']==stopped['error'] and terminal['error']['type']=='RuntimeError'
        and terminal['error']['message']=='KTA1: immutable bytes differ outputs/kernel-transfer-analysis-kta1/run-01/full-r5/kernels/623742d19a66186b/P/2e73ffd92faa77c6/imported-pilot-cache.json',
        'preserve the exact cache receipt interface stop, not a numerical or scientific failure')
    c.require(all(terminal['permissions'][k]==0 for k in ZERO),'no forbidden R5 observations')
    c.require(terminal['resources']['failed_tasks']==0 and terminal['resources']['closed'] is True,
        'prior probe workers closed without failed numerical tasks')
    prior_catalog_seal=old._direct(stop5,R5/'reuse/transfer-catalog-complete.json')
    old._receipt(R5/'reuse/transfer-catalog-complete.json')
    prior_catalog=old._direct(prior_catalog_seal,R5/'reuse/transfer-catalog.json')
    c.require(prior_catalog['counts']['completed_heads']==9 and prior_catalog['counts']['completed_contents']==27
        and prior_catalog['counts']['strict_probes']==60 and prior_catalog['counts']['C9_kernels']==18,
        'R5 began from original9/27/60/18 accepted producer catalog')

    timing_complete=old._direct(timing,R4/'fixed-timing/complete.json');old._receipt(R4/'fixed-timing/complete.json')
    reg4=old._direct(timing_complete,R4/'fixed-timing/registry.json');reg2=c.read(R2/'transfer/registry.json')
    # R5 checkpoints were flushed on error but not directly included in its
    # terminal seal. Certify their entries independently against immutable
    # content/probe/kernel producers, then bind their present bytes below.
    reg5=c.read(R5/'transfer/registry.json');work5=c.read(R5/'transfer/work-unit-timings.json')
    ledger_state=c.read(R5/'budget/ledger-state.json');latest=c.read(R5/'budget/latest.json')
    c.require(reg2['scientific_identity']==reg5['scientific_identity']==identity,'same conditional transfer law')
    c.require(len(reg2['heads'])==1 and len(reg2['contents'])==3 and len(reg2['probes'])==12 and len(reg2['pools'])==2,
        'original first complete diagnostic head')
    c.require(len(reg4['head_measurements'])==8 and len(reg4['contents'])==24 and len(reg4['probes'])==48 and len(reg4['pools'])==16,
        'original complete fixed eight-head profile')
    c.require(len(reg5['heads'])==8 and len(reg5['contents'])==24 and len(reg5['probes'])==24 and len(reg5['pools'])==16,
        'R5 traversed eight heads and prepared two probe roles before stop')
    for reg in (reg2,reg4,reg5):
        c.require(all(reg[k]==0 for k in ZERO),'unchanged observation counters on producer checkpoint')
    probes={};pools={};contents={};aliases=[]
    contracts=(stop2['files'][c.rel(R2/'contract.json')],timing['files'][c.rel(R4/'contract.json')],
        stop5['files'][c.rel(R5/'contract.json')])
    for index,(reg,contract_sha) in enumerate(zip((reg2,reg4,reg5),contracts)):
        for record in reg['probes']:
            value=old._probe(record,cfg,contract_sha);key=(record['role_id'],record['content'])
            if key in probes:
                c.require(index==2,'original probe identities do not overlap before R5 aliasing')
                _same_probe(probes[key],value);aliases.append(dict(role_id=key[0],content=key[1],entry=value))
            else:
                c.require(index<2,'R5 introduced no new strict teacher parameter')
                probes[key]=value
        for record in reg['pools']:
            key,value=old._pool(record,cfg)
            if key in pools:_same_pool(pools[key],value)
            else:pools[key]=value
        for record in reg['contents']:
            key,value=old._content(record,cfg,identity)
            if key in contents:_same_content(contents[key],value)
            else:contents[key]=value
    c.require(len(probes)==60 and len(aliases)==24 and len(pools)==32 and len(contents)==48,
        'exact60 unique probes/24 wrappers/32 complete C9 pools/48 complete content cells')
    completed=sorted({(sid,hid) for sid,hid,content in contents})
    prepared=sorted({sid for sid,content in probes})
    c.require(len(completed)==16 and all(sum((s,h)==key for s,h,v in contents)==3 for key in completed)
        and len(prepared)==5 and all(sum(s==sid for s,v in probes)==12 for sid in prepared),
        'sixteen complete heads and five complete role preparations, no partial credit')
    # Check the eight directly produced head descriptors against all three
    # immutable content completions and the frozen registered head members.
    headmap={h['id']:h for role in cfg['scope_dag'].values() for h in role['heads']}
    measured={v['head_id']:v for v in work5['head_measurements']}
    c.require(len(measured)==8 and len(work5['role_preparations'])==2
        and work5['complete_role_startups_not_repeated_per_head']
        and work5['imported_work_not_used_as_cold_rate'],'same separate role/head work accounting')
    head_files=[]
    for item in reg5['heads']:
        path=c.ROOT/item['path'];c.checked(path,item['sha256'],'R5 completed head descriptor')
        c.require(path.absolute().is_relative_to((R5/'transfer/heads').absolute()),'own R5 head producer path')
        value=c.read(path);hid=value['head']['id'];sid=value['role_id']
        c.require(value['passed'] and value['scientific_identity']==identity and value['head']==headmap[hid]
            and len(value['content_entries'])==3 and value['seconds']==measured[hid]['seconds'],
            'R5 head members, timing and unchanged transfer definition')
        c.require({e['content'] for e in value['content_entries']}==set(headmap[hid]['held_contents']),
            'completed head contains all three registered held contents')
        for entry in value['content_entries']:_same_content(contents[(sid,hid,entry['content'])],entry)
        head_files.append(dict(item,head_id=hid))
    ledger=TransferForecastLedger.from_state(ledger_state)
    c.require(ledger.completed=={h for sid,h in completed} and ledger.prepared==set(prepared)
        and len(ledger.fresh_heads)==7 and len(ledger.head_records)==8 and len(ledger.role_records)==2,
        'saved ledger exactly recovers old9 plus seven fresh complete heads')
    for hid,row in ledger.head_records.items():
        c.require(all(measured[hid][k]==v for k,v in row.items()),'R5 ledger and measured head wall units agree')
    c.require(latest['stage']=='stopped-closed' and latest['closing'] is True
        and latest['ledger_counts']['completed_heads']==16 and latest['ledger_counts']['prepared_roles']==5
        and latest['hard_seconds']==129600. and latest['forecast_gate_seconds']==103680.
        and latest['projected_cumulative_seconds']<103680.,'unchanged closed prior budget, not an exhausted gate')
    c.require(abs(ledger.project(latest['activity_seconds'])['projected_cumulative_seconds']-
        latest['projected_cumulative_seconds'])<1.,'saved work-state independently replays prior forecast')
    partial=R5/'kernels/623742d19a66186b/P/2e73ffd92faa77c6'
    c.require(c.fs(partial/'pool.pt').exists() and not c.fs(partial/'complete.json').exists(),
        'known incomplete imported cache is explicitly excluded')
    old_i1_key=next(k for k,v in pools.items() if k[0]=='source/f0/shadowsocks/G0/i1/vless'
        and k[1]=='P' and k[2].startswith('2e73ffd92faa77c6'))
    c.require(pools[old_i1_key]['complete']['path'].startswith(c.rel(R4)+'/'),
        'incomplete R5 cache uses certified original complete R4 producer instead')
    inherited={}
    for (sid,kind,key),value in pools.items():inherited.setdefault(sid,{}).setdefault(kind,{})[key]=dict(complete=value['complete'])
    cfg.update(active_stage='full-transfer-diagnostics',full_transfer_resume_authorized=True,
        source_full_authorization=authority,inherited_C9_caches=inherited,
        classification_model_refitting=False,source_evaluation_rerun=False,
        training_authorized_in_this_stage='strict diagnostic probes only',source_query_allowed=False,
        source_models_complete=c.descriptor(R2/'models-complete.json'),
        completed_source_evaluation=c.descriptor(R3/'evaluation-stage-complete.json'),
        original_24h_forecast_gate_record_preserved=c.descriptor(R4/'budget/full-diagnostic-reassessment.json'))
    proof=dict(passed=True,version='KTA1-full-r6-transfer-content-recovery-v1',metadata_only=True,
        parent_R2_stop=dict(path=c.rel(R2/'stopped-complete.json'),sha256=PINNED['R2-stop']),
        parent_source_models=c.descriptor(R2/'models-complete.json'),
        parent_R3_evaluation=dict(path=c.rel(R3/'evaluation-stage-complete.json'),sha256=PINNED['R3-evaluation']),
        parent_R3_scored_evaluation=c.descriptor(R3/'evaluation/complete.json'),
        parent_R4_timing=dict(path=c.rel(R4/'timing-stage-complete.json'),sha256=PINNED['R4-timing']),
        parent_R4_reassessment=c.descriptor(R4/'budget/reassessment-complete.json'),
        parent_R5_stop=dict(path=c.rel(R5/'stopped-complete.json'),sha256=PINNED['R5-stop']),
        parent_R5_catalog=c.descriptor(R5/'reuse/transfer-catalog-complete.json'),
        parent_R5_registry=c.descriptor(R5/'transfer/registry.json'),
        parent_R5_work_timings=c.descriptor(R5/'transfer/work-unit-timings.json'),
        parent_R5_budget_ledger=c.descriptor(R5/'budget/ledger-state.json'),
        parent_R5_closed_budget=c.descriptor(R5/'budget/latest.json'),new_budget_authority=authority,
        R5_checkpoint_was_not_directly_bound_in_old_stop_seal=True,
        R5_checkpoint_entries_independently_authenticated_to_immutable_producers=True,
        original_missing_audit_events_not_reconstructed=True,
        old24h_gate_passed=prior_catalog['old24h_gate_passed'],old24h_forecast_seconds=prior_catalog['old24h_forecast_seconds'],
        new28p8h_primary_gate_passed=True,scientific_identity=identity,scientific_core=source,
        scope_registry_sha256=hashlib.sha256(c.data_bytes(cfg['scope_registry'])).hexdigest(),
        probes=[dict(role_id=s,content=v,entry=e) for (s,v),e in probes.items()],
        verified_R5_probe_aliases=aliases,pools=list(pools.values()),contents=list(contents.values()),
        completed_head_ids=[h for sid,h in completed],prepared_role_ids=prepared,
        completed_R5_head_descriptors=head_files,new_full_head_measurements=list(ledger.fresh_heads.values()),
        budget_ledger_state=c.descriptor(R5/'budget/ledger-state.json'),
        budget_state_restore_policy='TransferForecastLedger.from_state; retain seven cold heads and five prepared roles',
        excluded_incomplete_cache=dict(path=c.rel(partial),missing='complete.json',
            certified_complete_replacement=pools[old_i1_key]['complete']),
        counts=dict(classifiers_preserved=1080,source_statistics_preserved=True,strict_probes=60,
            C9_kernels=32,completed_contents=48,completed_heads=16,prepared_roles=5,remaining_heads=944,
            verified_repeated_probe_wrappers=24,new_fits_in_this_recovery=0,new_inference=0,new_scoring=0),
        new_tensor_decodes=0,new_main_model_fits=0,new_predictions=0,new_statistics=0,
        source_query_reads=0,actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        all_old_stop_and_gate_records_preserved=True,original_probe_risk_and_coordinates_replay_required=True,
        seconds=time.perf_counter()-started)
    return cfg,dict(probe_entries=probes),proof


def import_contents(proof):
    """Publish48 accepted pointers after the new Full-r6 contract is frozen."""
    c.guard();c.require(c.OUT.absolute()==NEW.absolute() and c.fs(NEW/'contract.json').exists(),
        'new Full-r6 contract before importing old completed diagnostics')
    contract=c.read(NEW/'contract.json')
    c.require(contract.get('full_transfer_resume_authorized') is True
        and contract.get('classification_model_refitting') is False and contract.get('source_evaluation_rerun') is False,
        'no classifier refit or source business reevaluation')
    c.require(proof['passed'] and proof['counts']['completed_contents']==48
        and proof['counts']['completed_heads']==16 and proof['new28p8h_primary_gate_passed'],
        'exact sixteen whole completed heads and48 certified content cells')
    manifest=NEW/'reuse/transfer-catalog.json';c.immutable(manifest,proof)
    files=[manifest,NEW/'contract.json',Path(__file__).absolute()]
    for key,value in proof.items():
        if key.startswith('parent_') or key=='new_budget_authority':
            c.checked(c.ROOT/value['path'],value['sha256'],'authenticated old producer/stopped checkpoint')
            files.append(c.ROOT/value['path'])
    pointers=[]
    for entry in proof['contents']:
        c.guard();marker=c.ROOT/entry['complete_path'];c.checked(marker,entry['complete_sha256'],'same completed content producer')
        receipt=old._receipt(marker);c.require(receipt['scientific_identity']==proof['scientific_identity'],
            'same unchanged scientific transfer definition at handoff')
        c.checked(c.ROOT/entry['results_path'],entry['results_sha256'],'same already computed score bytes')
        key=hashlib.sha256((entry['role_id']+'|'+entry['head_id']+'|'+entry['content']).encode()).hexdigest()[:24]
        path=NEW/'transfer/contents'/key/'accepted.json'
        pointer=dict(entry,imported_from_catalog=c.descriptor(manifest),imported_without_generation_or_scoring=True)
        c.immutable(path,pointer);files.extend([path,marker,c.ROOT/entry['results_path']]);pointers.append(c.descriptor(path))
    for row in proof['probes']+proof['verified_R5_probe_aliases']:
        files.extend(c.ROOT/row['entry'][key] for key in ('complete_path','path','metadata_path'))
    for row in proof['pools']:files.extend([c.ROOT/row['complete']['path'],c.ROOT/row['path']])
    files.extend(c.ROOT/row['path'] for row in proof['completed_R5_head_descriptors'])
    marker=NEW/'reuse/transfer-catalog-complete.json'
    c.seal(marker,list(dict.fromkeys(files)),metadata_only=True,imported_content_pointers=48,completed_heads=16,
        new_model_fits=0,new_tensor_decodes=0,new_predictions=0,new_scoring=0,original_results_not_overwritten=True,
        R5_checkpoint_producer_evidence_verified=True,incomplete_R5_cache_excluded=True)
    return dict(passed=True,complete=c.descriptor(marker),content_pointers=pointers,
        completed_head_ids=proof['completed_head_ids'],prepared_role_ids=proof['prepared_role_ids'],
        budget_ledger_state=proof['budget_ledger_state'])


def engineering():
    one=hashlib.sha256('role|headA|content'.encode()).hexdigest()[:24]
    two=hashlib.sha256('role|headB|content'.encode()).hexdigest()[:24]
    c.require(one!=two and 9+7==16 and 27+21==48 and 18+14==32 and 960-16==944,
        'completed scientific work remains deduplicated by complete head/content scope')
    base=dict(path='opaque.pt',sha256='a'*64,risk_fingerprint='b'*64,scope_id='role',arm='probe')
    _same_probe(base,dict(base))
    rejected=False
    try:_same_probe(base,dict(base,sha256='c'*64))
    except RuntimeError:rejected=True
    c.require(rejected,'same probe key with changed bytes cannot be silently reused')
    return dict(passed=True,synthetic_only=True,remaining_heads=944,remaining_probe_slots=1380,
        remaining_kernel_scopes=1888,whole_head_credit_only=True,incomplete_cache_not_accepted=True,
        probe_alias_conflict_rejected=True,no_tensor_decodes=True,new_fits=0)
