"""Artificial-only recovery sidecar/contract handoff and concurrent I/O tests.

Parameter bytes deliberately are not a model, and are never deserialized.
No existing experiment file is changed. Runtime and dependencies are untouched.
"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import time,uuid
import common as c
import verify_full
from full_reuse import POLICY


def run():
    start=time.perf_counter();root=c.ROOT/'outputs/kernel-transfer-analysis-kta1/synthetic-recovery-tests'/uuid.uuid4().hex
    old=root/'full-old';new=root/'full-new'
    oldcontract=old/'contract.json';newcontract=new/'contract.json'
    c.immutable(oldcontract,dict(synthetic=True,version='old'))
    c.immutable(newcontract,dict(synthetic=True,version='new',same_scientific_target=True))
    stop=old/'stop-record.json';c.immutable(stop,dict(passed=False,synthetic=True,reason='artificial I/O stop'))
    parameter=old/'source/f1/vless/G2/i1/trojan/models/K11P.pt'
    c.atomic(parameter,b'artificial opaque parameter bytes, not a torch object')
    preserved={c.rel(p):c.sha(p) for p in (oldcontract,stop,parameter)}
    sid='source/synthetic';arm='K11P';fp='a'*64
    audit=dict(accepted=True,dimensions=167,local_dimensions=0,bias_regularized=False,lambda_x=.0025,
        policy=deepcopy(POLICY),max_gradient=1e-6,objective_replay_error=0.,gradient_replay_error=0.,objective=.5)
    def endpoint(directory,contract):
        side=directory/'K11P.json';marker=directory/'K11P.complete.json';h=c.sha(contract)
        md=dict(passed=True,accepted=True,scope_id=sid,arm=arm,contract_sha256=h,risk_fingerprint=fp,
            sha256=c.sha(parameter),parameter_path=c.rel(parameter),risk_audit=audit,t=4.,tau=0.,lambda_x=.0025,
            bias_regularized=False,expected_objective=.5,rows=1488,origin=dict(synthetic=True),
            H_reads=0,query_pre_reads=0,source_query_reads=0,target_U_training_numeric_reads=0)
        c.immutable(side,md);c.seal(marker,[parameter,side,contract],scope_id=sid,arm=arm,
            contract_sha256=h,risk_fingerprint=fp)
        return dict(scope_id=sid,arm=arm,accepted=True,path=c.rel(parameter),sha256=c.sha(parameter),
            metadata_path=c.rel(side),metadata_sha256=c.sha(side),complete_path=c.rel(marker),
            risk_fingerprint=fp,risk_audit=audit)
    original=endpoint(old/'metadata',oldcontract);inherited=endpoint(new/'metadata',newcontract)
    verify_full._endpoint(inherited,sid,arm,c.sha(newcontract))
    rejected=False
    try:verify_full._endpoint(original,sid,arm,c.sha(newcontract))
    except RuntimeError:rejected=True
    c.require(rejected,'new full contract cannot silently accept an old sidecar/receipt')
    forged=deepcopy(inherited);forged['metadata_path']=original['metadata_path'];forged['metadata_sha256']=original['metadata_sha256']
    rejected_binding=False
    try:verify_full._endpoint(forged,sid,arm,c.sha(newcontract))
    except RuntimeError:rejected_binding=True
    c.require(rejected_binding,'old sidecar cannot masquerade as newly sealed metadata')
    # Main-thread parent preflight mirrors the source-full worker interface.
    parent=new/'pilot/scopes/source/f1/vless/G2/i1/trojan/models'
    c.fs(parent).mkdir(parents=True,exist_ok=True)
    jobs=list(range(32))
    def io(index):
        p=parent/('artificial-'+str(index)+'.json');value=dict(synthetic=True,index=index)
        c.immutable(p,value);c.require(c.read(p)==value,'concurrent metadata write/readback')
        return c.descriptor(p)
    with ThreadPoolExecutor(max_workers=4) as pool:written=list(pool.map(io,jobs))
    c.require(len(written)==32,'all artificial concurrent endpoints retained')
    for name,h in preserved.items():c.require(c.sha(c.ROOT/name)==h,'old stop/contract/opaque parameters preserved')
    receipt=dict(passed=True,synthetic_only=True,parameter_bytes_deserialized=False,dependency_changes=False,
        old_parameter_reused_by_SHA=True,new_contract_sidecar_required=True,old_contract_rejected=True,
        mixed_old_sidecar_rejected=True,parallel_workers=4,parallel_io_artifacts=32,
        main_thread_directory_preflight=True,old_stop_and_parameter_unchanged=True,
        model_tensor_reads=0,real_dataset_reads=0,new_training=0,new_predictions=0,seconds=time.perf_counter()-start)
    c.immutable(root/'engineering-complete.json',receipt)
    c.seal(root/'complete.json',[root/'engineering-complete.json',oldcontract,newcontract,stop,parameter,
        c.ROOT/original['complete_path'],c.ROOT/inherited['complete_path'],*[c.ROOT/p['path'] for p in written]],
        synthetic_only=True,real_data_reads=0,new_training=0)
    return dict(receipt,complete=c.descriptor(root/'complete.json'))


if __name__=='__main__':print(c.data_bytes(run()).decode())
