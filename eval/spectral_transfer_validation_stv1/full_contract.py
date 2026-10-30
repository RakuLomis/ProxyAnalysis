"""Separate full authorization; preserves the pilot scientific contract."""
from common import *
import common
PATH=OUT/'full/contract.json';SEAL=OUT/'full/contract-seal.json'
RECOVERY_PLAN=ROOT/'plan/STV1-full-recovery-contract-20261028.md'
PILOT_FINAL_SHA='fb8c192c89da5096f992dffd7f50310791f6372c94a4c86d89c11f8f4afa49d4'
_FULL=None

def primary():
    return [dict(name=n,terms=t) for n,t in [
        ('ST1-F-vs-L-RP0',{'SRC-RP0::F':1,'SRC-RP0::L':-1}),
        ('ST2-F-RP0-vs-S',{'SRC-RP0::F':1,'S::F':-1}),
        ('ST3-F-RP0-vs-RG0',{'SRC-RP0::F':1,'SRC-RG0::F':-1}),
        ('ST4-spectral-material-interaction',{'SRC-RP0::F':1,'SRC-RP0::L':-1,'RR::F':-1,'RR::L':1})]]

def contract():
    global _FULL
    checked(PATH,read(SEAL)['sha256'],'STV1 full authorization')
    if _FULL is None:_FULL=read(PATH)
    require(_FULL['full_authorized'] and _FULL['hard_seconds']==28800. and _FULL['gate_seconds']==23040.
        and _FULL['primary_family']==primary() and _FULL['bootstrap_seed']==2026102803,'STV1 frozen full policy')
    checked(RECOVERY_PLAN,_FULL['recovery_plan_sha256'],'STV1 full recovery policy')
    return _FULL

def register(manifest):
    if fs(SEAL).exists():return contract()
    base=common.contract();path=OUT/'pilot-final-completion.json';done=read(path)
    checked(ROOT/done['report_receipt'],PILOT_FINAL_SHA,'STV1 independently closed pilot report')
    require(done['passed'] and done['report_receipt_sha256']==PILOT_FINAL_SHA and not done['full_experiment_started']
        and abs(done['activity_seconds']-1607.4612821000435)<1e-8,'STV1 precise inherited pilot budget')
    checked(ROOT/done['original_pilot_completion'],done['original_pilot_completion_sha256'],'original pilot completion')
    original=read(ROOT/done['original_pilot_completion'])
    checked(ROOT/original['budget_snapshot'],original['budget_snapshot_sha256'],'original closed pilot budget')
    budget=read(ROOT/original['budget_snapshot']);oldmanifest=ROOT/budget['source_manifest']
    checked(oldmanifest,budget['source_sha256'],'pilot executing source snapshot')
    old=read(oldmanifest);new=read(manifest)
    for p,d in old['snapshot_files'].items():checked(ROOT/p,d,'preserved original pilot source')
    for p,d in old['source_files'].items():require(new['source_files'].get(p)==d,'STV1 pilot science/control changed '+p)
    checked(ROOT/done['budget_snapshot'],done['budget_snapshot_sha256'],'final pilot accounting snapshot')
    require(read(ROOT/done['budget_snapshot'])['activity_seconds']==done['activity_seconds'],'pilot budget final identity')
    require(read(OUT/'engineering/concurrency-choice.json')['selected']==4,'fixed qualified four-stream schedule')
    cfg=dict(base);cfg.update(version='STV1-full-v1',full_authorized=True,hard_seconds=28800.,gate_seconds=23040.,reserve_seconds=120.,
        query_numeric_allowed=True,source_query_post_allowed=True,source_query_labels_after_predictions=True,
        actual_H_allowed=False,source_query_pre_allowed=False,target_U_training_allowed=False,
        models=3360,source_task_ids=[s['id'] for s in base['source_tasks']],prediction_rows=80640,physical_variants_per_scope=28,logical_rules=12,
        primary_family=primary(),bootstrap_draws=10000,bootstrap_seed=2026102803,coverage=.9875,family=4,
        selected_concurrency=4,C_cost_overall=.01,C_cost_deployment=.02,inherited_activity_seconds=done['activity_seconds'],
        pilot_completion=rel(path),pilot_completion_sha256=sha(path),pilot_source_manifest=rel(oldmanifest),pilot_source_sha256=sha(oldmanifest),
        source_manifest=rel(manifest),source_manifest_sha256=sha(manifest),recovery_plan=rel(RECOVERY_PLAN),recovery_plan_sha256=sha(RECOVERY_PLAN),
        pilot_models=336,pilot_new_fits=276,pilot_reused_old=60,remaining_source_tasks=108,remaining_endpoints=3024,
        old_results_preserved=True,old_stops_preserved=True)
    write(PATH,cfg);write(SEAL,dict(passed=True,sha256=sha(PATH)));return contract()
