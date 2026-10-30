"""Separate full authorization; pilot training capability remains immutable."""
from common import *
import common
PATH=OUT/'full/contract.json';SEAL=OUT/'full/contract-seal.json'
RECOVERY_PLAN=ROOT/'plan/RBD1-full-recovery-contract-20261027.md'
_FULL=None

def primary():
    return [dict(name=n,terms=t) for n,t in [
        ('R1-LOCK-vs-J-R-ID',{'R-ID::LOCK':1,'R-ID::B11':-1}),
        ('R2-RF167-vs-J-R-ID',{'R-ID::RF167':1,'R-ID::B11':-1}),
        ('R3-LOCK-vs-LR-R-ID',{'R-ID::LOCK':1,'R-ID::B00':-1}),
        ('R4-RF167-vs-LR-R-ID',{'R-ID::RF167':1,'R-ID::B00':-1}),
        ('R5-LOCK-material-interaction',{'R-ID::LOCK':1,'R-ID::B11':-1,'RR::LOCK':-1,'RR::B11':1}),
        ('R6-RF167-material-interaction',{'R-ID::RF167':1,'R-ID::B11':-1,'RR::RF167':-1,'RR::B11':1}),
        ('R7-LOCK-R-ID-vs-S',{'R-ID::LOCK':1,'S::LOCK':-1}),
        ('R8-RF167-R-ID-vs-S',{'R-ID::RF167':1,'S::RF167':-1})]]

def contract():
    global _FULL
    checked(PATH,read(SEAL)['sha256'],'RBD1 full seal')
    if _FULL is None:_FULL=read(PATH)
    require(_FULL['full_authorized'] and _FULL['hard_seconds']==7200. and _FULL['gate_seconds']==5760.
        and _FULL['primary_family']==primary() and _FULL['bootstrap_seed']==2026102801,'RBD1 full frozen settings')
    checked(RECOVERY_PLAN,_FULL['recovery_plan_sha256'],'RBD1 recovery plan');return _FULL

def register(manifest):
    if fs(SEAL).exists():return contract()
    base=common.contract();cp=OUT/'pilot-final-completion.json';done=read(cp)
    require(done['passed'] and done['activity_seconds']==200.30051490000915 and not done['full_experiment_started'],'RBD1 accepted pilot authority')
    checked(ROOT/done['report_receipt'],done['report_receipt_sha256'],'RBD1 pilot report')
    receipt=sealed(ROOT/done['report_receipt']);checked(ROOT/done['budget_snapshot'],done['budget_snapshot_sha256'],'RBD1 inherited activity')
    require(read(ROOT/done['budget_snapshot'])['activity_seconds']==200.30051490000915,'RBD1 exact pilot accounting')
    original=read(OUT/'pilot-completion.json');oldmanifest=ROOT/original['source_manifest']
    checked(oldmanifest,original['source_sha256'],'RBD1 pilot execution source');oldsource=read(oldmanifest);executing=read(manifest)
    for p,d in oldsource['source_files'].items():require(executing['source_files'].get(p)==d,'RBD1 pilot science unchanged '+p)
    parent_path=ROOT/base['parent_contract'];old_file(parent_path,'RBD1 certified PSD1 H route metadata');parent=read(parent_path)
    fixed=dict(base['fixed']);packages={};routes=[]
    for r in base['roles']:
        packages[r['id']]={}
        for kind in ['H-post','H-label']:
            e=dict(parent['packages'][r['id']][kind]);payload=ROOT/e['path'];side=ROOT/e.get('metadata_path',str(payload.with_suffix('.package.json')))
            for p in [payload,side]:
                key=rel(p);require(key in parent['fixed'],'RBD1 inherited H producer only');fixed[key]=digest(parent['fixed'][key])
            checked(side,fixed[rel(side)],'RBD1 metadata-only H registration');meta=read(side)
            require(meta['role_id']==r['id'] and meta['kind']==kind and meta['rows']==24 and meta['sha256']==e['sha256']==fixed[rel(payload)],'RBD1 H package identity')
            e.update(metadata_path=rel(side),metadata_sha256=fixed[rel(side)]);packages[r['id']][kind]=e
            routes.append(dict(role_id=r['id'],kind=kind,path=rel(payload),sidecar=rel(side),payload_read=False))
    olddone=read(PSD/'full/completion.json');sp=ROOT/olddone['statistics_complete'];checked(sp,olddone['statistics_complete_sha256'],'old statistics metadata')
    sc=PSD/'full/scoring-input-complete.json';checked(sc,read(sp)['scoring_input_complete_sha256'],'old scoring receipt metadata')
    pp=PSD/'full/predictions-complete.json';checked(pp,read(sc)['predictions_complete_sha256'],'old prediction receipt metadata')
    payload=PSD/'full/predictions/visits.parquet';oldprediction=dict(path=rel(payload),sha256=read(pp)['files'][rel(payload)])
    fixed[rel(pp)]=sha(pp);fixed[rel(payload)]=oldprediction['sha256']
    value=dict(base);value.update(version='RBD1-full-v1',full_authorized=True,hard_seconds=7200.,gate_seconds=5760.,reserve_seconds=120.,
        inherited_activity_seconds=200.30051490000915,H_reads_allowed=True,H_pre_allowed=False,target_U_training_allowed=False,
        fixed=fixed,packages=packages,old_predictions=oldprediction,primary_family=primary(),family=8,
        bootstrap_draws=10000,bootstrap_seed=2026102801,coverage=1-.05/8,
        new_models=1440,old_endpoints=2400,nested_checks=1800,prediction_rows=178560,new_prediction_rows=120960,
        physical_variants_per_role=124,logical_rules=48,selected_concurrency=4,
        recovery_plan=rel(RECOVERY_PLAN),recovery_plan_sha256=sha(RECOVERY_PLAN),
        pilot_completion=dict(path=rel(cp),sha256=sha(cp)),
        source_manifest=rel(manifest),source_manifest_sha256=sha(manifest),
        pilot_source_manifest=rel(oldmanifest),pilot_source_sha256=sha(oldmanifest),
        old_results_preserved=True,old_stops_preserved=True)
    write(OUT/'full/H-metadata-registration.json',dict(passed=True,routes=routes,numeric_payloads_read=0,H_pre_allowed=False))
    write(PATH,value);write(SEAL,dict(passed=True,sha256=sha(PATH)));return contract()
