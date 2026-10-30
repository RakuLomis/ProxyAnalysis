"""Append-only full authorization; the pilot contract remains immutable."""
from common import *

PATH=OUT/'manifests/full-recovery-contract.json'
SEAL=OUT/'manifests/full-recovery-seal.json'
_FULL=None

def contract():
    global _FULL
    digest=read(SEAL)['sha256']; checked(PATH,digest,'CMB1 full authorization')
    if _FULL is None: _FULL=read(PATH)
    require(_FULL['full_authorized'] and _FULL['budget']['hard_seconds']==70200 and
            _FULL['budget']['conservative_gate_seconds']==56160 and
            not _FULL['H_pre_allowed'] and not _FULL['target_U_training_allowed'],
            'CMB1 unchanged full authorization and forbidden data')
    return _FULL

def register(source_manifest):
    if SEAL.exists():
        cfg=contract()
        require(cfg['execution_source_manifest']==rel(source_manifest) and
                cfg['execution_source_manifest_sha256']==sha(source_manifest),'Frozen full source handoff')
        return cfg
    require(not PATH.exists(),'Unsealed full contract requires inspection')
    import common
    base=common.contract(); cfg=dict(base); fixed=dict(base['fixed']); authority=[]
    pilot=read(OUT/'engineering/acceptance.json'); support=read(OUT/'verification/pilot-support-review/complete.json')
    require(all(pilot[k] for k in ['passed','engineering_passed','permissions_passed','numeric_passed']) and
            support['passed'] and support['no_new_training'],'Pilot and independent replay acceptance')
    for marker in [OUT/'reports/pilot-complete.json',OUT/'verification/pilot-support-review/complete.json']:
        sealed(marker)
    pp=PTP/'manifests/contract.json'; ps=pp.with_name('seal.json')
    checked(pp,read(ps)['sha256'],'Authenticated PTP parent contract'); parent=read(pp)
    require(parent['roles']==base['roles'] and parent['H_pre_allowed'] is False,'Parent role and H boundary')
    packages={k:dict(v) for k,v in base['packages'].items()}
    for r in base['roles']:
        guard()
        for name in ['H-post','H-label']:
            payload=PQ2/'packages'/r['id']/(name+'.parquet'); side=payload.with_suffix('.package.json')
            for p in [side,payload]:
                key=rel(p); require(key in parent['fixed'],'H asset absent from authenticated parent')
                fixed[key]=parent['fixed'][key]
            checked(side,fixed[rel(side)],'Parent-authorized H metadata only')
            meta=read(side)
            require(meta['role_id']==r['id'] and meta['kind']==name and meta['rows']==24 and
                    meta['sha256']==fixed[rel(payload)],'Authenticated H capability identity')
            packages[r['id']][name]=dict(path=rel(payload),metadata_path=rel(side),
                sha256=meta['sha256'],rows=24,authority_path=rel(pp),authority_sha256=sha(pp))
            authority.append(dict(path=rel(payload),sha256=meta['sha256'],metadata=rel(side),
                payload_read=False,authority=rel(pp)))
    # A completed historical producer receipt supplies the expected payload
    # digest.  No digest is invented from a new read of prediction values.
    completion=MGD/'completion.json'; old=read(checked(completion,base['fixed'][rel(completion)],'P0-certified MGD completion'))
    require(old['passed'],'Completed MGD producer')
    checked(ROOT/old['report'],old['report_sha256'],'Completed historical report')
    pr=MGD/'predictions/complete.json'; pm=read(pr)
    require(pm['passed'] and pm['roles']==60 and pm['rows']==14400 and not pm['H_labels_read'],
            'Historical prediction producer dimensions and pre-label barrier')
    fixed[rel(pr)]=sha(pr)
    for key,value in pm['files'].items():
        if key.endswith('/predictions/visits.parquet'):
            fixed[key]=value; authority.append(dict(path=key,sha256=value,authority=rel(pr),payload_read=False))
    require(rel(MGD/'predictions/visits.parquet') in fixed,'Historical predictions producer member')
    cfg.update(version='CMB1-full-recovery-v1',full_authorized=True,full_authorization_required=False,H_reads_allowed=True,
        H_pre_allowed=False,target_U_training_allowed=False,full_activity_seconds=70200,
        authorization='User approved 19.5-hour cumulative cap and 15.6-hour conservative gate, including pilot; full execution authorized',
        packages=packages,fixed=fixed,budget=dict(hard_seconds=70200.,conservative_gate_seconds=56160.,
            reserve_seconds=150.,inherited_activity_seconds=1008.9512224998325,
            inherited_pilot_seconds=1008.9512224998325,continuous_process_wall_time=True,
            checkpoint_seconds=10.,global_budget_not_per_role=True),
        inherited_contract=dict(path=rel(OUT/'manifests/contract.json'),sha256=sha(OUT/'manifests/contract.json')),
        pilot_acceptance=dict(path=rel(OUT/'engineering/acceptance.json'),sha256=sha(OUT/'engineering/acceptance.json')),
        independent_pilot_review=dict(path=rel(OUT/'verification/pilot-support-review/complete.json'),
            sha256=sha(OUT/'verification/pilot-support-review/complete.json')),
        execution_source_manifest=rel(source_manifest),execution_source_manifest_sha256=sha(source_manifest),
        historical_audit_gaps_retained=True,source_handoff_gap_retained=True,
        full_new_classifiers=600,full_reused_endpoints=420,formal_endpoints=1020,
        diagnostic_scopes=480,bias_heads=5400,C_cost_overall=.01,C_cost_deployment=.02,
        forecast_source=rel(OUT/'engineering/acceptance.json'),bootstrap_draws=10000,bootstrap_seed=20261025,
        H_prediction_barrier='full/models-complete.json',H_score_barrier='full/predictions-complete.json',
        historical_H_already_studied=True,old_stops_preserved=True)
    write(OUT/'manifests/full-authority-inventory.json',dict(passed=True,files=authority,
        H_numeric_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0))
    write(PATH,cfg); write(SEAL,dict(passed=True,sha256=sha(PATH),pilot_contract_unchanged=True))
    return contract()
