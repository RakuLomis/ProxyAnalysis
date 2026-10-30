"""Append-only authorization for the complete fixed PAD1 matrix."""
from common import *
import common
PATH=OUT/'manifests/full-recovery-contract.json'
SEAL=OUT/'manifests/full-recovery-seal.json'
_FULL=None
def contract():
    global _FULL
    checked(PATH,read(SEAL)['sha256'],'PAD full authorization')
    if _FULL is None:_FULL=read(PATH)
    require(_FULL['full_authorized'] and _FULL['H_reads_allowed'] and not _FULL['H_pre_allowed']
        and not _FULL['target_U_training_allowed'],'Narrow full capability')
    require(_FULL['budget']['hard_seconds']==17100 and _FULL['budget']['conservative_gate_seconds']==13680,'Confirmed 4.75/3.8-hour cumulative budget')
    return _FULL

def register(manifest):
    if SEAL.exists():
        cfg=contract();same=cfg['execution_source_manifest']==rel(manifest) and cfg['execution_source_sha256']==sha(manifest)
        if not same:
            h=read(OUT/'full/source-handoff.json')
            require(h['path']==rel(manifest) and h['sha256']==sha(manifest) and h.get('reason')
                and h['original_authorized_manifest']==cfg['execution_source_manifest']
                and h['original_authorized_sha256']==cfg['execution_source_sha256'],'Explicit engineering source recovery')
            checked(ROOT/h['previous']['path'],h['previous']['sha256'],'Preserved previous full source')
            changes=set(read(manifest)['changed_files']);pilot=set(read(manifest)['pilot_source_files'])
            require(changes and not changes&pilot and all(Path(k).name.startswith(('full_','tests_full_')) for k in changes),
                'Engineering recovery cannot modify frozen pilot science')
        return cfg
    require(not PATH.exists(),'Unsealed full contract requires inspection')
    base=common.contract();fixed=dict(base['fixed']);pilot=OUT/'pilot-completion.json';p=read(pilot)
    require(p['passed'] and p['new_LR']==36 and p['diagnostics']==8 and not p['full_experiment_started'],'Accepted finite pilot')
    rp=ROOT/p['report_receipt'];checked(rp,p['report_receipt_sha256'],'Pilot report binding');sealed(OUT/'engineering/complete.json')
    audit=OUT/'verification/independent-pilot-complete.json';a=read(audit)
    require(a['passed'] and a['pilot_completion_sha256']==sha(pilot) and a['models']==36 and a['diagnostic_scopes']==8
        and a['MARG_independent_risk_replays']==12,'Independent pilot coverage and source')
    for k,v in a['files'].items():checked(ROOT/k,v,'Independent pilot bound member')
    checked(ROOT/a['source_file'],a['source_sha256'],'Independent audit source')
    previous=read(ROOT/p['source_manifest'])
    for k,v in previous['source_files'].items():checked(ROOT/k,v,'Pilot source unchanged')
    pcvp=PCV/'manifests/full-recovery-contract.json';checked(pcvp,base['fixed'][rel(pcvp)],'Previously certified H package producer')
    pcv=read(pcvp);require(pcv['roles']==base['roles'],'Same role and H membership')
    packages={k:dict(v) for k,v in base['packages'].items()};added=[]
    for r in base['roles']:
        for kind in ['H-post','H-label']:
            entry=dict(pcv['packages'][r['id']][kind]);packages[r['id']][kind]=entry
            for key in ['path','metadata_path']:
                path=entry[key];require(path in pcv['fixed'],'Existing H authority');fixed[path]=pcv['fixed'][path]
            side=ROOT/entry['metadata_path'];checked(side,fixed[rel(side)],'H metadata only before full barrier')
            m=read(side);require(m['role_id']==r['id'] and m['kind']==kind and m['rows']==24 and m['sha256']==fixed[entry['path']],'H exact partition metadata')
            added.append(dict(path=entry['path'],sha256=fixed[entry['path']],payload_read=False))
    pr=PCV/'full/predictions-complete.json';oldrp=PCV/'full/reports/complete.json'
    checked(oldrp,base['fixed'][rel(oldrp)],'Pilot-certified PCV complete report authority');oldreport=read(oldrp)
    checked(pr,oldreport['aggregate_inputs'][rel(pr)],'PCV full prediction producer bound by accepted report')
    pm=read(pr);require(pm['passed'] and pm['rows']==17280 and pm['H_labels_read'] is False,'Complete historical predictions')
    pp=PCV/'full/predictions/visits.parquet';fixed[rel(pr)]=sha(pr);fixed[rel(pp)]=pm['files'][rel(pp)]
    cfg=dict(base);cfg.update(version='PAD1-full-v1',full_authorized=True,H_reads_allowed=True,
        H_pre_allowed=False,target_U_training_allowed=False,full_authorization_required=False,
        authorization='User confirmed cumulative 17100s hard/13680s forecast including completed pilot and independent audit',
        packages=packages,fixed=fixed,old_predictions=dict(path=rel(pp),metadata_complete=rel(pr)),
        full_contract_path=rel(PATH),budget=dict(hard_seconds=17100.,conservative_gate_seconds=13680.,reserve_seconds=150.,
            inherited_activity_seconds=252.36772630002815,continuous_activity=True),
        inherited_contract=dict(path=rel(OUT/'manifests/contract.json'),sha256=sha(OUT/'manifests/contract.json')),
        pilot_completion=dict(path=rel(pilot),sha256=sha(pilot)),independent_pilot=dict(path=rel(audit),sha256=sha(audit)),
        execution_source_manifest=rel(manifest),execution_source_sha256=sha(manifest),
        formal_new_classifiers=2160,reused_classifiers=420,formal_endpoints=2580,formal_prediction_rows=61920,
        bootstrap_draws=10000,bootstrap_seed=20261026,primary_family=PRIMARY,old_results_preserved=True,old_stops_preserved=True,
        H_prediction_barrier='full/models-complete.json',H_scoring_barrier='full/predictions-complete.json')
    write(OUT/'manifests/full-added-authorities.json',dict(passed=True,metadata_only=True,files=added,H_numeric_reads=0))
    write(PATH,cfg);write(SEAL,dict(passed=True,sha256=sha(PATH),pilot_unchanged=True));return contract()
