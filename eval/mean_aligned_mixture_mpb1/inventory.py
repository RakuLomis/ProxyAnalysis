"""MPB1 metadata-only ancestry and fixed seven-arm source contract."""
from __future__ import annotations
import copy
import common as c

SPB1_FINAL_SHA='6a44e6a44e5415c7664fd96143d025c3cf47a6c62d6f3f6a02dc3a5057f5b2cd'
REFERENCE_MAP={'T-RR':'RR','T-P':'MIX-P','S':'S'}

def _member(path,receipt,purpose):
    key=c.rel(path);c.require(key in receipt['files'],'not direct certified member '+key)
    return c.auth_json(path,receipt['files'][key],purpose)

def build():
    final=c.auth_json(c.OLD/'full/complete.json',SPB1_FINAL_SHA,'pinned SPB1 completed full authority')
    c.require(final['passed'] and final['status']=='complete' and final['models']==960,'accepted parent experiment')
    seal=_member(c.OLD/'full/contract-seal.json',final,'SPB1 full contract seal')
    full=_member(c.OLD/'full/contract.json',seal,'SPB1 certified full contract')
    base=c.auth_json(c.ROOT/full['resource_contract'],full['resource_contract_sha256'],'SPB1 original resource contract')
    resource_seal=_member(c.OLD/'contract-seal.json',seal,'SPB1 resource direct seal')
    c.require(resource_seal['files'][full['resource_contract']]==full['resource_contract_sha256'],'resource authority agreement')
    models=_member(c.OLD/'full/models-complete.json',final,'SPB1 globally accepted models')
    original={t['id']:t for t in full['source_tasks']}
    tasks=base['source_tasks']
    c.require(len(tasks)==120 and {t['id']:t for t in tasks}==original,'exact original 120 source tasks')
    pilot=[t['id'] for t in tasks if t['outer']==0 and t['inner_index']==0]
    c.require(len(pilot)==12 and set(pilot)==set(base['pilot_source_ids']),'fixed f0 inner0 twelve tasks')
    registry={(e['source_task_id'],e['arm']):e for e in models['endpoint_registry']}
    c.require(len(registry)==960,'parent endpoint identities')
    entries={}
    for t in tasks:
        tid=t['id'];old=base['entries'][tid]
        c.require(t['kind']=='source' and len(t['sources'])==2 and t['target']==t['query_deployment']
            and t['excluded_deployment'] not in [*t['sources'],t['target']]
            and not set(t['train_contents'])&set(t['validation_contents']),'fixed source-only scope')
        refs={}
        for new,origin in REFERENCE_MAP.items():
            e=copy.deepcopy(registry[tid,origin]);c.require(e['accepted'] and e['risk_audit']['accepted'],'accepted parent original risk')
            for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:
                c.require(models['files'][e[pk]]==e[hk],'parameter direct certified membership')
            e['origin_arm']=origin;e['mpb1_arm']=new
            e['parent_global_membership_checked']=True
            e['parent_global_membership']=dict(path=c.rel(c.OLD/'full/models-complete.json'),
                sha256=final['files'][c.rel(c.OLD/'full/models-complete.json')],
                parameter_path=e['path'],parameter_sha256=e['sha256'],
                metadata_path=e['metadata_path'],metadata_sha256=e['metadata_sha256'])
            if new in ('T-RR','S'):
                r=old['references']['RR' if new=='T-RR' else 'S']
                c.require(r['path']==e['path'] and r['sha256']==e['sha256'],'historical STV original model match')
                e['origin_fingerprint']=r['fingerprint'];e['origin_signature_kind']='STV1'
            else:e['origin_signature_kind']='SPB1'
            refs[new]=e
        entries[tid]=dict(bundle=copy.deepcopy(old['bundle']),bundle_complete=copy.deepcopy(old['bundle_complete']),
            bundle_metadata=copy.deepcopy(old['bundle_metadata']),references=refs)
    return dict(experiment='MPB1',version='MPB1-P0-P1-v1',workspace_root=str(c.ROOT),source_tasks=tasks,pilot_source_ids=pilot,
        labels=base['labels'],entries=entries,source_anchors=base['source_anchors'],query_entries=base['query_entries'],
        arms=list(c.ARMS),new_arms=list(c.NEW),main_candidate='F-P',beta=.5,
        expected_models=840,expected_new_models=480,expected_old_models=360,expected_predictions=20160,
        expected_pilot_models=84,expected_pilot_new_models=48,expected_pilot_old_models=36,
        authorized_stages=['P0','P1'],full_authorized=False,pilot_limit_seconds=1800,safety_reserve_seconds=120,
        actual_H_allowed=False,source_query_pre_allowed=False,source_query_post_allowed=False,
        target_U_training_numeric_allowed=False,new_source_parent_identity_allowed=False,new_native_reads_allowed=False,
        new_generator_fits=0,new_generated_views=0,source_post_new_package_allowed=False,
        row_counts=[96,288,336,480,672],numerical_policy=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,
            newton_max_updates=32,original_gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10),
        lambda_x=.0025,t=4.,bias_regularized=False,
        C_policies={'Thin':'real target C48, mass1/72','Full':'S C240 unchanged: source96+CORAL96 mass1/576, target48 mass1/144'},
        U_policies={'RR':'RR48 mass1/144','MIX-P':'RR48 mass1/288+P384 mass1/2304',
            'MIX-G':'RR48 mass1/288+G384 mass1/2304'},
        primary_comparisons=['F-P minus F-RR','F-P minus S','F-P minus F-G','F-P minus T-P',
            '(F-P minus F-RR) minus (T-P minus T-RR)'],
        primary_coverage=.99,bootstrap_draws=10000,bootstrap_seed=2026102903,
        C_main_practice_reference='S',C_cost_overall=.01,C_cost_deployment=.02,
        parent_complete=dict(path=c.rel(c.OLD/'full/complete.json'),sha256=SPB1_FINAL_SHA),
        plan=c.rel(c.PLAN),plan_sha256=c.sha(c.PLAN),old_results_and_stops_preserved=True)

def old_result_ledger():
    """Copy already sealed derived summaries, not labels or new statistics."""
    final=c.auth_json(c.OLD/'full/complete.json',SPB1_FINAL_SHA,'parent completed receipt')
    r=_member(c.OLD/'full/statistics/complete.json',final,'parent scored statistics final authority')
    summary=_member(c.OLD/'full/statistics/summary.json',r,'parent existing method summaries')
    p=c.OLD/'full/statistics/global-event-counts.csv'
    c.checked(p,r['files'][c.rel(p)],'parent already scored global event counts')
    return dict(passed=True,parent_overall=summary['overall'],
        original_confirmatory_comparisons=summary['primary_comparisons'],
        new_confirmatory_inference=False,new_bootstrap=False,
        count_note='per method U960/C1920 role events,18 contents/288 distinct visits; not U480',
        parent_counts_csv_path=c.rel(p),parent_counts_csv_sha256=c.sha(p),
        probability_note='BG has lower U-CE than MIX-P; minimum Brier alone is not proof of best calibration',
        risk_note='source-C used earlier in coordinates; MPB changes explicit C classification risk')
