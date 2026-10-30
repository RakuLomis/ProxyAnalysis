"""PSD1 full-run authorization; registration decodes metadata only.

The pilot contract stays immutable and remains the training capability source.
This separate contract adds only certified H-post and H-label capabilities,
which the full evaluator may use after the global model/prediction barriers.
"""
from common import *
import common
import contract as pilot_contract

PATH = OUT/'manifests/full-recovery-contract.json'
SEAL = OUT/'manifests/full-recovery-seal.json'
RECOVERY_PLAN = ROOT/'plan/PSD1-full-recovery-contract-20261027.md'
PILOT_FINAL_SHA = '22a7d1688409e81bce02483ab374f5347255fed902512ee4139e041b725182c6'
PILOT_SOURCE_SHA = 'ae92fbfcb1321be206119f8384b761f1649e013cdf09e1b722491092483efaff'
PILOT_ACTIVITY = 642.8919960999629
_FULL = None


def _settings(cfg):
    require(cfg['experiment']=='PSD1' and cfg['version']=='PSD1-full-v1'
        and cfg['arms']==ARMS and cfg['LR_arms']==LR_ARMS and cfg['RFF_arms']==RFF_ARMS,
        'PSD1 full unchanged scientific matrix')
    require(cfg['frequency_seeds']==list(SEEDS) and cfg['kappas']==list(KAPPAS)
        and cfg['primary_family']==pilot_contract._primary() and cfg['family']==11,
        'PSD1 full unchanged frequency/selection/test family')
    require(cfg['full_authorized'] and cfg['H_reads_allowed'] and not cfg['H_pre_allowed']
        and not cfg['target_U_training_allowed'] and not cfg['source_query_pre_allowed'],
        'PSD1 full narrow post-only capabilities')
    require(cfg['full_activity_seconds']==48600. and cfg['conservative_gate_seconds']==38880.
        and cfg['closeout_reserve_seconds']==180. and cfg['inherited_pilot_activity_seconds']==PILOT_ACTIVITY,
        'PSD1 full exact authorized activity policy')
    require(cfg['formal_endpoints']==2460 and cfg['formal_new_classifiers']==2040
        and cfg['source_selection_new_classifiers']==2160 and cfg['formal_prediction_rows']==59040,
        'PSD1 full fixed physical computation counts')


def contract():
    global _FULL
    checked(PATH, read(SEAL)['sha256'], 'PSD1 full authorization seal')
    if _FULL is None: _FULL=read(PATH)
    _settings(_FULL)
    checked(ROOT/_FULL['recovery_plan'], _FULL['recovery_plan_sha256'], 'PSD1 full human recovery contract')
    return _FULL


def _source_identity(manifest, original):
    current=read(manifest)
    require(current.get('passed') is True, 'PSD1 accepted full source snapshot')
    for key,digest in current['snapshot_files'].items(): checked(ROOT/key,digest,'PSD1 full immutable execution source')
    differences=[]
    for key,digest in original['source_files'].items():
        require(key in current['source_files'],'PSD1 full retains pilot source '+key)
        if current['source_files'][key]!=digest:
            # The old executed report snapshot is retained. This repair changes
            # only the future immutable GPU index, never a mathematical path.
            require(Path(key).name=='report.py','PSD1 frozen pilot science changed: '+key)
            differences.append(dict(path=key,old_sha256=digest,new_sha256=current['source_files'][key],
                reason='Future report receipts bind immutable GPU sample; original pilot receipt and mismatch preserved'))
    return differences


def register(manifest):
    """Authenticate accepted pilot receipts and register only H metadata routes."""
    guard(); manifest=Path(manifest)
    if fs(SEAL).exists():
        cfg=contract(); original=read(ROOT/cfg['pilot_execution_source']['path'])
        differences=_source_identity(manifest,original)
        write(OUT/'full/source-verification'/('resume-'+str(time.time_ns())+'.json'),dict(
            passed=True,executing_source_manifest=rel(manifest),executing_source_sha256=sha(manifest),
            pilot_science_unchanged=True,permitted_report_interface_repairs=differences,
            prior_contract_unchanged=True,actual_H_reads=0,target_U_training_numeric_reads=0))
        return cfg
    require(not fs(PATH).exists(),'PSD1 unsealed full contract requires inspection')
    base=common.contract(); pilot_contract._settings(base)
    final_path=OUT/'pilot-final-completion.json'; final=read(final_path)
    require(final['passed'] and final['roles']==6 and final['physical_endpoints']==246
        and final['source_candidate_fits']==216 and final['formal_new_fits']==204
        and final['reused']==42 and final['actual_H_reads']==0
        and final['target_U_training_numeric_reads']==0
        and final['activity_seconds']==PILOT_ACTIVITY,'PSD1 exact accepted pilot anchor')
    report_path=ROOT/final['report_receipt']
    checked(report_path,PILOT_FINAL_SHA,'PSD1 accepted append-only pilot report')
    require(final['report_receipt_sha256']==PILOT_FINAL_SHA,'PSD1 pilot report anchor identity')
    report=read(report_path); require(report['passed'] and report['engineering_passed'],'PSD1 accepted pilot report')
    for key,digest in report['aggregate_inputs'].items(): checked(ROOT/key,digest,'PSD1 immutable pilot report member')
    checked(ROOT/report['report'],report['report_sha256'],'PSD1 detailed pilot report')
    original_path=ROOT/final['source_manifest']
    checked(original_path,PILOT_SOURCE_SHA,'PSD1 retained pilot execution manifest')
    require(final['source_manifest_sha256']==PILOT_SOURCE_SHA,'PSD1 original source anchor')
    original=read(original_path)
    for key,digest in original['snapshot_files'].items(): checked(ROOT/key,digest,'PSD1 unchanged executed pilot snapshot')
    differences=_source_identity(manifest,original)
    checked(ROOT/final['budget_snapshot'],final['budget_snapshot_sha256'],'PSD1 immutable inherited activity snapshot')
    budget=read(ROOT/final['budget_snapshot'])
    require(float(budget['activity_seconds'])==PILOT_ACTIVITY,'PSD1 inherited activity binding')
    engineering=sealed(OUT/'engineering/complete.json')
    require(engineering['source_candidate_fits']==216 and engineering['formal_new_fits']==204
        and engineering['historical_reused']==42 and engineering['selected_concurrency']==4,
        'PSD1 pilot engineering counts and accepted concurrency')
    for name in ['runtime-smoke','source-selection-metadata-audit','report-index-closeout']:
        p=OUT/'verification'/(name+'.json')
        require(rel(p) in report['aggregate_inputs'],'PSD1 independent audit bound by final report')
        checked(p,report['aggregate_inputs'][rel(p)],'PSD1 independent prior audit')
        require(read(p)['passed'],'PSD1 prior independent audit accepted')
    limitation=read(OUT/'verification/report-index-closeout.json')
    require(len(limitation['known_mutable_pointer_mismatch'])==1
        and Path(limitation['known_mutable_pointer_mismatch'][0]['path']).name=='GPU-latest.json',
        'PSD1 preserve exact historical mutable GPU exception')
    require(fs(RECOVERY_PLAN).exists(),'PSD1 full human recovery contract must exist')
    fixed=dict(base['fixed']); packages={rid:{name:dict(e) for name,e in entries.items()}
                                           for rid,entries in base['packages'].items()}
    authority=PAD/'manifests/full-recovery-contract.json'; authority_key=rel(authority)
    require(authority_key in base['fixed'],'PSD1 pilot already authenticated H metadata parent authority')
    checked(authority,base['fixed'][authority_key],'PSD1 existing PAD full authority')
    parent=read(authority)
    require(parent['roles']==base['roles'],'PSD1 H authority exact sixty formal role membership')
    inventory=[]
    for r in base['roles']:
        guard(); rid=r['id']
        for kind in ('H-post','H-label'):
            e=dict(parent['packages'][rid][kind]); payload=ROOT/e['path']; side=payload.with_suffix('.package.json')
            for p in (payload,side):
                key=rel(p)
                require(key in parent['fixed'],'PSD1 H route inherited producer authority')
                digest=digest_value(parent['fixed'][key])
                require(key not in fixed or digest_value(fixed[key])==digest,'PSD1 full authority conflict')
                fixed[key]=digest
            checked(side,fixed[rel(side)],'PSD1 H metadata-only registration')
            meta=read(side)
            require(meta['role_id']==rid and meta['kind']==kind and meta['rows']==24
                and meta['sha256']==e['sha256']==fixed[rel(payload)],'PSD1 H scoped package identity')
            require('visit_id' in meta['columns'] and (kind!='H-post'
                or all('Z167-POS_'+name in meta['columns'] for name in REPCOLS)),
                'PSD1 H exact predeclared metadata columns')
            e.update(metadata_path=rel(side),metadata_sha256=fixed[rel(side)],columns=meta['columns'])
            packages.setdefault(rid,{})[kind]=e
            inventory.append(dict(role_id=rid,kind=kind,path=rel(payload),sha256=e['sha256'],
                metadata_path=rel(side),metadata_sha256=fixed[rel(side)],payload_read=False,
                authority_path=authority_key,authority_sha256=digest_value(base['fixed'][authority_key])))
    cfg=dict(base)
    cfg.update(version='PSD1-full-v1',authorization='User confirmed cumulative 13.5 h and 10.8 h conservative gate; retain pilot, generators and all science',
        fixed=fixed,packages=packages,full_authorized=True,H_reads_allowed=True,
        H_post_requires='global 2460 model/2160 selection/material/diagnostic seal',
        H_label_requires='all 59040 post-only predictions sealed',H_pre_allowed=False,
        target_U_training_allowed=False,source_query_pre_allowed=False,
        full_activity_seconds=48600.,conservative_gate_seconds=38880.,forecast_gate_seconds=38880.,
        closeout_reserve_seconds=180.,inherited_pilot_activity_seconds=PILOT_ACTIVITY,
        budget=dict(hard_seconds=48600.,conservative_gate_seconds=38880.,reserve_seconds=180.,
                    inherited_activity_seconds=PILOT_ACTIVITY,continuous_activity=True),
        formal_physical_variants=41,selected_concurrency=4,maximum_concurrent_MARG=1,
        recovery_plan=rel(RECOVERY_PLAN),recovery_plan_sha256=sha(RECOVERY_PLAN),
        inherited_contract=dict(path=rel(OUT/'manifests/contract.json'),sha256=sha(OUT/'manifests/contract.json')),
        pilot_completion=dict(path=rel(final_path),sha256=sha(final_path)),
        pilot_report=dict(path=rel(report_path),sha256=PILOT_FINAL_SHA),
        pilot_execution_source=dict(path=rel(original_path),sha256=PILOT_SOURCE_SHA),
        pilot_budget_snapshot=dict(path=final['budget_snapshot'],sha256=final['budget_snapshot_sha256']),
        full_source_manifest=rel(manifest),full_source_manifest_sha256=sha(manifest),
        source_manifest=rel(manifest),source_manifest_sha256=sha(manifest),
        permitted_report_interface_repairs=differences,
        retained_mutable_GPU_pointer_exception=limitation['known_mutable_pointer_mismatch'],
        full_science_identical_to_accepted_pilot=True,old_results_preserved=True,old_stops_preserved=True,
        historical_audit_gaps_retained=True)
    _settings(cfg)
    write(OUT/'full/H-metadata-registration.json',dict(passed=True,inventory=inventory,packages=120,
        numeric_payloads_read=0,actual_H_reads=0,target_U_training_numeric_reads=0))
    write(PATH,cfg); write(SEAL,dict(passed=True,sha256=sha(PATH),metadata_only_registration=True))
    return contract()
