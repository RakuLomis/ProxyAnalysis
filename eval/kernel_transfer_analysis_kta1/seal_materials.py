"""Postrun identity proof for own frozen pilot risk values, without fitting."""
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas
import pyarrow
import torch
import hashlib
import time
import common as c

def fingerprint(data):
    digest=hashlib.sha256()
    for name in ('x','y','mass'):
        a=data[name].detach().cpu().contiguous().numpy()
        digest.update(name.encode());digest.update(str((a.shape,str(a.dtype))).encode());digest.update(a.tobytes())
    digest.update(c.data_bytes(dict(tau=0.,lambda_x=.0025,bias_regularized=False)))
    return digest.hexdigest()

def main():
    clock=c.Clock();c.initialize(clock);clock.guard();start=time.perf_counter()
    primary=c.verify_receipt(c.OUT/'P0-P2-complete.json')
    contract=c.read(c.OUT/'contract.json');execution=c.read(c.OUT/'execution.json')
    c.require(primary['execution_passed'] is True,'completed real engineering pilot')
    registry=c.read(c.OUT/'pilot/endpoint-registry.json');entries=registry['endpoints'];records=[];files=[]
    for sid in contract['pilot_ids']:
        c.guard();directory=c.OUT/'pilot/scopes'/sid
        p=directory/'new-risk-values.pt';md=directory/'materials.json'
        m=c.read(md);c.require(m['passed'] is True and m['scope_id']==sid and m['source_snapshot']==execution['source_sha256'],
            'own material producer and frozen source identity')
        values=torch.load(c.fs(p),map_location='cpu',weights_only=True)
        c.require(set(values)=={'Raw','K10P','K01P','K11P','K11G','K11Pperm'},'exact six new risk payloads')
        for arm,risk in values.items():
            e=next(v for v in entries if v['scope_id']==sid and v['arm']==arm)
            endpoint=c.verify_receipt(c.ROOT/e['complete_path']);c.require(endpoint['risk_fingerprint']==fingerprint(risk),
                'saved risk bytes match independently accepted endpoint fingerprint')
            records.append(dict(scope_id=sid,arm=arm,risk_fingerprint=e['risk_fingerprint'],endpoint=e['complete_path']))
        files.extend([p,md])
    c.require(len(records)==72,'all new pilot risks independently matched')
    proof=c.OUT/'postrun-closeout/material-identity.json'
    c.immutable(proof,dict(passed=True,postrun_verification=True,original_acceptance_record_unchanged=True,
        primary=c.descriptor(c.OUT/'P0-P2-complete.json'),risks=records,risk_payloads=12,
        new_training=0,new_predictions=0,new_scoring=0,CPU_used_for_byte_hash_only=True,
        seconds=time.perf_counter()-start,activity_seconds=clock.activity()))
    files.extend([proof,c.OUT/'P0-P2-complete.json',c.CODE/'seal_materials.py'])
    c.seal(c.OUT/'postrun-closeout/materials-complete.json',files,postrun_only=True,new_training=0)
    clock.checkpoint('own-risk-bytes-verified');print(c.data_bytes(dict(passed=True,risks=len(records),
        seconds=time.perf_counter()-start,activity_seconds=clock.activity())).decode(),flush=True)

if __name__=='__main__':main()
