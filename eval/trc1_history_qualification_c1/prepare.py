"""Certified nested historical journal seal adapter, preserving first stop.

Only engineering authority derivation and owned output namespace change.
Original frozen code and all numeric/scientific gates remain byte-identical.
"""
import ast
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
PREVIOUS=ROOT/'outputs/task-risk-consistency-control-20261023/history-qualification-01'
OUT=ROOT/'outputs/task-risk-consistency-control-20261023/history-qualification-c1-01'
SNAPSHOT_SHA='263ce410448b35fb52e14cd66328969278fdbbca783cdd3295786ce811370080'

ADAPTER='''
# Engineering C1: the supervisor already certified the final journal bytes.
_flat_authorities = authorities
def authorities(reader):
    maps, merged = _flat_authorities(reader)
    path = OLD/'supervision/journal-and-log-seal.json'
    proof = reader.read_json(path)
    require(proof.get('child_exit_observed') is True and
            proof.get('journal_is_final_after_child_exit') is True and
            proof.get('descriptor_close_errors') == [], 'Nested historical seal is not final')
    records = proof['files']
    require(isinstance(records,list) and len(records)==9, 'Nested final journal inventory changed')
    mapping = {}
    for row in records:
        require(row.get('hash_complete') is True and isinstance(row.get('bytes'),int)
                and row['bytes']>=0, 'Nested raw-proof incomplete')
        key = rel(reader.path(ROOT/row['path']))
        require(key.startswith(OLDKEY), 'Nested journal authority escaped original run')
        sha = row['sha256']
        require(key not in mapping and (key not in merged or merged[key]==sha),
                'Nested seal duplicate or conflicting authority')
        mapping[key]=sha
    journal=rel(OLD/'audits/execution-boundaries.jsonl')
    require(journal in mapping,'Authenticated final journal missing')
    reader.add(mapping,'control')
    reader.add(mapping,'integrity')
    merged.update(mapping)
    maps['certified-supervisor-final-journal-list']=mapping
    write('nested-authority-chain.json',dict(passed=True,source_seal=rel(path),
        source_seal_sha256=reader.controls[reader.key(path)][1],
        certification='pinned supervisor seal -> final journal seal -> exact nine byte proofs',
        fresh_filesystem_whitelist=False,files=mapping,
        original_attempt_stop_preserved=True))
    return maps, merged
'''

def main():
    raw=(PREVIOUS/'source-snapshot.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SNAPSHOT_SHA:raise RuntimeError('Prior frozen source changed')
    prior=json.loads(raw);records={k:dict(v) for k,v in prior['modules'].items()}
    original_runtime=records['runtime']['source']
    before="OUT = ROOT/'outputs/task-risk-consistency-control-20261023/history-qualification-01'"
    after="OUT = ROOT/'outputs/task-risk-consistency-control-20261023/history-qualification-c1-01'"
    if original_runtime.count(before)!=1:raise RuntimeError('Owned namespace transform ambiguous')
    records['runtime']['source']=original_runtime.replace(before,after)
    records['runtime']['sha256']=hashlib.sha256(records['runtime']['source'].encode()).hexdigest()
    records['runtime']['path']=str(Path(__file__))+'#runtime-owned-namespace'
    records['runner']['source']+=ADAPTER
    records['runner']['sha256']=hashlib.sha256(records['runner']['source'].encode()).hexdigest()
    records['runner']['path']=str(Path(__file__))+'#nested-seal-adapter'
    for v in records.values():
        ast.parse(v['source']);
        if hashlib.sha256(v['source'].encode()).hexdigest()!=v['sha256']:raise RuntimeError('Source member SHA')
    ns={'__file__':records['runtime']['path']};exec(compile(records['runtime']['source'],ns['__file__'],'exec'),ns)
    ns['guard']()
    if OUT.exists():raise RuntimeError('Existing continuation namespace must be preserved')
    OUT.mkdir(parents=True)
    def save(name,obj):
        data=(json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n').encode()
        with (OUT/name).open('xb') as f:f.write(data)
    save('registration.json',dict(version='history-qualification-C1-certified-journal-chain',
        **ns['accounting'](),previous_attempt=str(PREVIOUS),previous_snapshot_sha256=SNAPSHOT_SHA,
        changes=['owned output namespace','derive exact journal authority from certified nested seal'],
        source_gates_unchanged=True,no_training=True,no_numeric_payload_loads=True,no_full_restart=True))
    self_raw=Path(__file__).read_bytes()
    save('adapter-source.json',dict(path=str(Path(__file__)),sha256=hashlib.sha256(self_raw).hexdigest(),source=self_raw.decode()))
    save('source-handoff.json',dict(modules={k:dict(sha256=v['sha256'],no_further_edits=True)
        for k,v in records.items()},prior_stopped_source_unchanged=True))
    save('source-snapshot.json',dict(modules=records,execution_from_snapshot=True,
        parent_snapshot_sha256=SNAPSHOT_SHA,adapter_source_sha256=hashlib.sha256(self_raw).hexdigest()))
    data=(OUT/'source-snapshot.json').read_bytes();sha=hashlib.sha256(data).hexdigest()
    ns['emit']('C1-source-frozen',sha256=sha)
    boot={'__file__':records['boot']['path']}
    exec(compile(records['boot']['source'],records['boot']['path'],'exec'),boot)
    return boot['execute'](str(OUT/'source-snapshot.json'),sha,'runner',[])

if __name__=='__main__':sys.exit(main())
