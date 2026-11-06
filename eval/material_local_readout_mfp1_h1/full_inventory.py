"""Full H1 typed training projection; held descriptors remain separately gated."""
from __future__ import annotations
from copy import deepcopy
import common as c
import inventory
import full_reuse


def project(base,pilotclosed,fullcontract):
    c.require(fullcontract.get('full_round_authorized') is True
        and fullcontract.get('actual_H_allowed') is False
        and fullcontract.get('actual_H_pre_allowed') is False
        and fullcontract.get('source_query_pre_allowed') is False
        and fullcontract.get('target_U_training_numeric_allowed') is False,
        'explicit full H1 training authority never grants pre/held input to training reader')
    c.require(fullcontract['hard_seconds']==28800 and fullcontract['forecast_gate_seconds']==23040
        and fullcontract['forecast_mode']=='warning_only','approved cumulative8h hard/6.4h warning policy')
    c.require(len(base['scopes'])==60 and base['full_authorized'] is False,'accepted pilot60 metadata projection')
    proof=full_reuse.certify(base,pilotclosed)
    cfg=deepcopy(base)
    cfg.update(full_authorized=True,full_round_authorized=True,full_experiment_authorized=True,
        allowed_training_scope_ids=list(cfg['scope_registry']),
        authorized_stages=['full-outer-training','globally-sealed-H-post','globally-sealed-H-label-score'],
        actual_H_allowed=False,actual_H_pre_allowed=False,source_query_allowed=False,
        source_query_pre_allowed=False,target_U_training_numeric_allowed=False,
        H_post_allowed='after_all1440_logical_models_sealed',
        H_label_allowed='after_all34560_predictions_sealed',
        full_round_budget=dict(hard_seconds=28800,forecast_gate_seconds=23040,forecast_mode='warning_only',
            closeout_reserve_seconds=300),
        pilot_verified=deepcopy(pilotclosed),pilot_reuse_certificate=proof['certificate'],
        original_pilot_numeric_scope_ids=deepcopy(base['allowed_training_scope_ids']),
        expected_pilot_LOCAL_reuse=39,expected_pilot_OFF_reuse=16,expected_pilot_basis_reuse=12,
        expected_remaining_LOCAL_fits=402,expected_remaining_GW_OFF_fits=48)
    # Add only already-sealed pilot numerical artifacts, with exact operations.
    # Held evaluation entries are not inspected here and payloads remain absent
    # from both the generic training fixed map and its operation whitelist.
    def register(name,digest,operation,purpose):
        name=inventory.canonical(name)
        c.require(name not in cfg['fixed'] or cfg['fixed'][name]==digest,'compatible old pilot artifact digest')
        cfg['fixed'][name]=digest
        d=cfg['whitelist'].setdefault(name,dict(path=name,sha256=digest,operations=[],purposes=[],ancestry=[]))
        c.require(d['sha256']==digest,'no current/prior capability hash conflict')
        if operation not in d['operations']:d['operations'].append(operation)
        if purpose not in d['purposes']:d['purposes'].append(purpose)
        d['ancestry'].append(dict(parent=pilotclosed['path'],kind='accepted-pilot-reuse'))
    for e in list(proof['candidates'].values())+list(proof['off'].values()):
        for pk,hk,op in [('path','sha256','parameter'),('metadata_path','metadata_sha256','metadata')]:
            register(e[pk],e[hk],op,'same-risk pilot model replay')
        register(e['complete_path'],e['prior_complete_sha256'],'metadata','accepted pilot endpoint receipt')
    for d in proof['bases'].values():
        register(d['path'],d['sha256'],'accepted-basis','same352-reference pilot basis replay')
        register(d['metadata_path'],d['metadata_sha256'],'metadata','accepted pilot basis metadata')
    for d in proof['coordinates'].values():
        register(d['path'],d['sha256'],'parameter','same outer pilot coordinate replay')
        register(d['metadata_path'],d['metadata_sha256'],'metadata','accepted pilot coordinate metadata')
    c.require(set(cfg['allowed_training_scope_ids'])==set(cfg['scope_registry']) and
        len(cfg['allowed_training_scope_ids'])==60,'exact full sixty-role numerical training scope grant')
    for kinds in cfg['evaluation_entries'].values():
        for d in kinds.values():
            c.require(d['path'] not in cfg['fixed'] and d['path'] not in cfg['whitelist'],
                'held payload remains absent from all training capabilities')
    cfg['full_projection_audit']=dict(passed=True,training_scopes=60,
        pilot_LOCAL_reuse=39,pilot_OFF_reuse=16,pilot_basis_reuse=12,
        remaining_scientific_LOCAL=402,remaining_GW_OFF=48,held_payload_training_authority=False,
        H_reads=0,new_training=0,model_or_tensor_decodes=0)
    return cfg
