"""Freeze the approved full RR1 execution after all code writers handed off."""
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
import types
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
CODE=Path(__file__).resolve().parent
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-01'
REPAIR=ROOT/'outputs/task-risk-consistency-control-20261022/metadata-repair-01'
REPAIR_SEAL='c07abf884c3601bd3824909dd5dca5cd69bc787cc74039f6afae21c0c0521396'
SCI=['fold_materials.py','frozen.py','student.py','objectives.py','engineering.py',
     'cuda_probe.py','inventory.py','metadata_authority.py']

def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read_checked(path,expected):
    before=path.stat();raw=path.read_bytes();after=path.stat()
    require((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Registration input mutated')
    require(sha(raw)==expected,'Registration inherited SHA mismatch: '+str(path))
    return raw
def decode(raw):return json.loads(raw.decode('utf-8-sig'))
def rel(p):return p.relative_to(ROOT).as_posix()
def main():
    require(not OUT.exists() or not any(OUT.iterdir()),'Fresh RR1 registration only; no automatic retry')
    require(not any(n in sys.modules for n in ['numpy','pandas','pyarrow','torch']),'Registration must be stdlib-only')
    seal=decode(read_checked(REPAIR/'seal.json',REPAIR_SEAL))
    snapshot_path=REPAIR/'audits/verified-source-snapshot.json'
    snapshot=decode(read_checked(snapshot_path,seal['files'][rel(snapshot_path)]))
    names=sorted(p.name for p in CODE.iterdir() if p.is_file() and p.suffix=='.py')
    required=set(SCI+['endpoint_metadata.py','common.py','recovery.py','registry.py','runner.py',
        'selection.py','evaluation.py','training.py','report.py','supervise.py',
        'verify_closeout.py','snapshot_boot.py','register.py'])
    require(set(names)==required,'Explicit full RR1 source inventory incomplete or unexpected')
    payloads={name:(CODE/name).read_bytes() for name in names}
    for name,raw in payloads.items():ast.parse(raw.decode('utf-8-sig'),filename=str(CODE/name))
    provenance=[]
    for name in SCI+['selection.py','evaluation.py','training.py','endpoint_metadata.py']:
        folder='task_risk_consistency_control_metadata_rr1' if name=='endpoint_metadata.py' else 'task_risk_consistency_control_full'
        original='eval/'+folder+'/'+name
        item=snapshot['files'][original]
        archive=read_checked(ROOT/item['path'],item['sha256'])
        require(payloads[name]==archive,'Changed certified scientific/selection/evaluation body: '+name)
        provenance.append(dict(new_path=rel(CODE/name),source_path=original,
            certified_archive_path=item['path'],sha256=item['sha256'],byte_identical=True))
    # All other modules are execution/recovery wiring.  Their exact differences
    # are registered here, not mislabeled as byte-identical scientific bodies.
    for name in names:
        if name in SCI+['selection.py','evaluation.py','training.py','endpoint_metadata.py']:continue
        original='eval/task_risk_consistency_control_full/'+name
        source=snapshot['files'].get(original)
        provenance.append(dict(new_path=rel(CODE/name),new_sha256=sha(payloads[name]),
            certified_source=source,execution_interface_only=True))
    namespace={'__name__':'trc1_register_recovery_metadata','__file__':str(CODE/'recovery.py')}
    exec(compile(payloads['recovery.py'],str(CODE/'recovery.py'),'exec'),namespace)
    pins=namespace['PINS']
    budget=REPAIR/'report-closeout-01/budget-accounting.json'
    prior=decode(read_checked(budget,pins[rel(budget)]))
    require(prior['conservative_cumulative_charge_seconds']==2906 and
        prior['full_cap_seconds']==46800 and prior['estimate_gate_seconds']==37440,'Latest cumulative authority differs')
    plans=['TRC1-task-objective-training-risk-consistency-controlled-plan-20261022.md',
        'TRC1-full-RR1-recovery-contract-20261022.md']
    cfg=dict(version='TRC1-full-RR1-recovery-contract-v1',full_experiment_authorized=True,
        expected_output_root=rel(OUT),prior_conservative_charge_seconds=2906,
        cumulative_activity_cap_seconds=46800,conservative_estimate_gate_seconds=37440,
        preparation_allowance_seconds=120.,work_deadline_cumulative_seconds=45900.,
        closeout_reserve_seconds=900.,budget_reset=False,
        source_tasks=12,formal_roles=60,global_contents=30,visits=480,dimensions=167,classes=6,
        candidate_count=25,t=4.,M=8,beta=.1,maximum_method_LR=14720,
        previously_qualified_main_candidates=192,additional_engineering_repeat_solves=64,
        potential_historic_zero_aliases=112,historic_t1_new_zeros=8,source_new_zeros=24,
        old_control_pins=pins,code_sha256={rel(CODE/n):sha(raw) for n,raw in payloads.items()},
        plan_sha256={'plan/'+n:sha((ROOT/'plan'/n).read_bytes()) for n in plans},
        source_origin=provenance,certified_source_snapshot_sha256=seal['files'][rel(snapshot_path)],
        certified_repair_seal_sha256=REPAIR_SEAL,all_editors_handed_off_before_registration=True,
        immutable_memory_source_execution_required=True,
        code_hashes_are_execution_controls_not_payload_authorization=True,
        dependencies_model_loss_permissions_and_numerical_gates_unchanged=True,
        actual_H_pre_forbidden=True,target_U_training_values_forbidden=True,
        old_results_stops_and_audit_gaps_preserved=True,automatic_restart=False)
    require(names==sorted(p.name for p in CODE.iterdir() if p.is_file() and p.suffix=='.py'),
        'Source inventory changed during registration')
    require(all((CODE/n).read_bytes()==raw for n,raw in payloads.items()),'Source changed before registration commit')
    OUT.mkdir(parents=True,exist_ok=True)
    path=OUT/'recovery-contract.json'
    raw=(json.dumps(cfg,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n').encode()
    with path.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    print(json.dumps(dict(registered=True,path=rel(path),sha256=sha(raw),
        source_files=len(payloads),byte_identical_certified_modules=12,
        native_runtime_imported=False,full_experiment_started=False)),flush=True)

if __name__=='__main__':main()
