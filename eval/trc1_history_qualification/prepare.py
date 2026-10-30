"""Freeze final editor handoffs before any historical qualification execution."""
import ast
import hashlib
import json
from pathlib import Path
import sys
from runtime import ROOT,OUT,guard,write,accounting,rel,emit

CODE=ROOT/'eval/trc1_history_qualification'
NAMES=['runtime','path_authority','reader','metadata','runner','verify','prepare']
PINS={
 'path_authority':'26974a91b933529d5065242abe8e0a36c4274fd6f109836fae197ee1e588d3f9',
 'metadata':'8d7b3028f40cabf6e43df7e9fb7a372d38d7d73d05f77624185df4147160d7cd',
}

def main():
    guard()
    if OUT.exists():raise RuntimeError('Preserve prior output: new namespace must be absent')
    OUT.mkdir(parents=True)
    write('registration.json',dict(version='TRC1-history-qualification-finite-v1',
        **accounting(),authorized_scope='exact inherited control/seal bytes and endpoint metadata only',
        dependencies_unchanged=True,models_losses_permissions_numeric_gates_unchanged=True,
        old_stops_readonly=True,no_full_experiment_entry=True,
        no_model_or_kernel_deserialization=True,no_training=True))
    records={}
    for name in NAMES:
        p=CODE/(name+'.py');raw=p.read_bytes();ast.parse(raw,filename=str(p))
        sha=hashlib.sha256(raw).hexdigest()
        if name in PINS and sha!=PINS[name]:raise RuntimeError('Editor handoff mismatch: '+name)
        records[name]=dict(path=str(p),source=raw.decode('utf-8'),sha256=sha)
    p=ROOT/'eval/trc1_startup_chain_repair_v2/boot.py';raw=p.read_bytes()
    records['boot']=dict(path=str(p),source=raw.decode('utf-8'),sha256=hashlib.sha256(raw).hexdigest())
    write('source-handoff.json',dict(modules={k:dict(sha256=v['sha256'],no_further_edits=True)
        for k,v in records.items()},handoff_validated=True))
    write('source-snapshot.json',dict(modules=records,execution_from_snapshot=True))
    for k,v in records.items():
        if hashlib.sha256(Path(v['path']).read_bytes()).hexdigest()!=v['sha256']:
            raise RuntimeError('Source changed after freeze: '+k)
    snapshot=OUT/'source-snapshot.json';sha=hashlib.sha256(snapshot.read_bytes()).hexdigest()
    emit('source-frozen',sha256=sha,modules=len(records))
    namespace={'__file__':records['boot']['path']}
    exec(compile(records['boot']['source'],records['boot']['path'],'exec'),namespace)
    return namespace['execute'](str(snapshot),sha,'runner',[])

if __name__=='__main__':sys.exit(main())
