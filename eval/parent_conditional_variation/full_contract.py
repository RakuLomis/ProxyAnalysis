"""Append-only PCV1 full authorization; pilot records are immutable."""
from common import *
import common
PATH=OUT/'manifests/full-recovery-contract.json'
SEAL=OUT/'manifests/full-recovery-seal.json'
_FULL=None
def contract():
    global _FULL
    checked(PATH,read(SEAL)['sha256'],'PCV1 full authorization')
    if _FULL is None:_FULL=read(PATH)
    require(_FULL['full_authorized'] and _FULL['H_reads_allowed'] and
        not _FULL['H_pre_allowed'] and not _FULL['target_U_training_allowed'],
        'PCV1 full narrow data authorization')
    require(_FULL['budget']['hard_seconds']==11700 and _FULL['budget']['conservative_gate_seconds']==9360,
        'User accepted 3.25/2.6-hour cumulative budget')
    return _FULL
def register(manifest):
    if SEAL.exists():
        d=contract()
        same=d['execution_source_manifest']==rel(manifest) and d['execution_source_sha256']==sha(manifest)
        if not same:
            receipt=read(OUT/'full/source-handoff.json')
            require(receipt['path']==rel(manifest) and receipt['sha256']==sha(manifest) and
                receipt['original_authorized_manifest']==d['execution_source_manifest'] and
                receipt['original_authorized_manifest_sha256']==d['execution_source_sha256'] and
                bool(receipt.get('engineering_reason')),'Explicit bounded engineering execution revision')
            previous=receipt['previous'];checked(ROOT/previous['path'],previous['sha256'],'Preserved prior execution source')
            changed=set(read(manifest)['changed_files'])
            allowed={rel(ROOT/'eval/parent_conditional_variation'/n) for n in
                ['full_report.py','full_launch.py','full_contract.py']}
            require(changed and changed<=allowed,'Only report temporary directory and revision handoff interfaces change')
        return d
    require(not PATH.exists(),'Unsealed full authorization requires inspection')
    b=common.contract();cfg=dict(b);fixed=dict(b['fixed'])
    completion=read(OUT/'pilot-completion.json')
    require(completion['passed'] and completion['LR']==36 and completion['diagnostic_scopes']==8 and
        not completion['full_experiment_started'],'Completed accepted pilot')
    sealed(OUT/'engineering/complete.json');sealed(OUT/'reports/pilot-complete.json')
    require(sha(OUT/'reports/pilot-complete.json')==completion['report_receipt_sha256'],'Pilot report completion binding')
    cfull=CMB/'manifests/full-recovery-contract.json'
    checked(cfull,fixed[rel(cfull)],'PCV P0-certified CMB full authority');cm=read(cfull)
    require(cm['roles']==b['roles'] and cm['H_pre_allowed'] is False,'Same parent H partitions')
    packages={k:dict(v) for k,v in b['packages'].items()};added=[]
    for r in b['roles']:
        guard()
        for kind in ['H-post','H-label']:
            entry=dict(cm['packages'][r['id']][kind]);path=ROOT/entry['path'];side=ROOT/entry['metadata_path']
            for p in [path,side]:
                key=rel(p);require(key in cm['fixed'],'H field asset lacks authenticated producer');fixed[key]=cm['fixed'][key]
            checked(side,fixed[rel(side)],'Historical H metadata, no numeric projection')
            meta=read(side)
            require(meta['role_id']==r['id'] and meta['kind']==kind and meta['rows']==24 and
                meta['sha256']==fixed[rel(path)],'Inherited H capability exact role/kind')
            packages[r['id']][kind]=entry
            added.append(dict(path=rel(path),sha256=fixed[rel(path)],authority=rel(cfull),payload_read=False))
    # Bind saved historical H probabilities via the already certified scientific
    # completion chain.  No table or model selection score is opened here.
    cs=ROOT/b['parent_scientific_statistics']['path']
    checked(cs,b['parent_scientific_statistics']['sha256'],'Certified CMB final statistics receipt')
    si=CMB/'full/scoring-input-complete.json';checked(si,read(cs)['scoring_input_sha256'],'Scoring input parent')
    pr=CMB/'full/predictions-complete.json';checked(pr,read(si)['predictions_complete_sha256'],'CMB sealed prediction producer')
    pm=read(pr);require(pm['passed'] and pm['rows']==24480 and pm['H_labels_read'] is False,'Completed historical H predictions')
    fixed[rel(pr)]=sha(pr)
    pp=CMB/'full/predictions/visits.parquet'
    fixed[rel(pp)]=pm['files'][rel(pp)]
    cfg.update(version='PCV1-full-v1',full_authorized=True,full_authorization_required=False,H_reads_allowed=True,
        authorization='User accepted continuing full PCV1 after 3.25-hour hard /2.6-hour gate recommendation including pilot',
        packages=packages,fixed=fixed,old_predictions=dict(path=rel(pp),metadata_complete=rel(pr)),
        H_pre_allowed=False,target_U_training_allowed=False,full_activity_seconds=11700.,
        budget=dict(hard_seconds=11700.,conservative_gate_seconds=9360.,reserve_seconds=150.,
            inherited_pilot_seconds=237.12240570003632,continuous_activity=True,checkpoint_seconds=10.,
            prior_conservative_debit_seconds=30.,prior_debit_history_not_independently_reconstructed=True),
        inherited_contract=dict(path=rel(OUT/'manifests/contract.json'),sha256=sha(OUT/'manifests/contract.json')),
        pilot_completion=dict(path=rel(OUT/'pilot-completion.json'),sha256=sha(OUT/'pilot-completion.json')),
        pilot_scientific_source=read(OUT/'source-handoff.json'),
        execution_source_manifest=rel(manifest),execution_source_sha256=sha(manifest),
        trained_classifiers=540,reused_classifiers=180,formal_endpoints=720,formal_prediction_rows=17280,
        actual_H_pre_allowed=False,old_stops_preserved=True,source_handoff_gap_retained=True,
        H_prediction_barrier='full/models-complete.json',H_scoring_barrier='full/predictions-complete.json')
    write(OUT/'manifests/full-added-authorities.json',dict(passed=True,files=added,H_numeric_reads=0,
        old_predictions_authority=rel(pr),prediction_table_sha256=fixed[rel(pp)]))
    write(PATH,cfg);write(SEAL,dict(passed=True,sha256=sha(PATH),pilot_contract_unchanged=True))
    return contract()
