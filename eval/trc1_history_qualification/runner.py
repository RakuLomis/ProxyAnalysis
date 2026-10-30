"""Historical SHA and metadata qualification only; no full experiment entry."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
import metadata
from reader import Reader
from runtime import ROOT,OUT,OLD,PRIOR,guard,require,write,emit,accounting,rel

OLDKEY='outputs/task-risk-consistency-control-20261022/full-rr1-01/'
PINNED={
 OLDKEY+'seal.json':'4c7d516ea80632aac7cf858aa13da7e7f92e1c6baf795fc14cd8b04258f30cae',
 OLDKEY+'supervision/seal.json':'da131caa9c1762df57ca9bb41225814b8bae2576e7fde5d8ac78abd84ea470b6',
 OLDKEY+'external-readback-01/seal.json':'e27c7747ca858518aa7903b8609cfe4de3626c85dd0dbf8380f7459c2430753a',
 OLDKEY+'recovery-contract.json':'bb03c52bb9e499f3f8947efaf58d084e8d7891eba369d718970e0b5bbb72e368',
 OLDKEY+'read-only-review-01/seal.json':'e2aa2c0497788d0987adbb9d8f9b7289cea85363a4dac673ff53055c44189f16',
 'outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1/budget-accounting.json':
 '4b1466531697c12d6ebdd007a42865122574321b6b3a52c3bf54167341163371',
 'outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1/aggregate-seal.json':
 '637b60b18b4950b6fca8fe23286794b33d84a66e0799408f81e47c248286d4a2',
 'outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1/tail-seal.json':
 'f99da445f1e67ca02d2cbcf45034f53e49d619387f54aa548b075ec8f7b5bc46',
 'outputs/task-risk-consistency-control-20261022/full-rr1-finite-repair-01/seal.json':
 '8f70429508993c264a5c8e55a508f159ae904be2d77ba089887408a5c584c54d',
 'outputs/task-risk-consistency-control-20261022/full-rr1-finite-repair-01/independent-readback/seal.json':
 '078a2bdc42abe903e9f53d984a63239ebecb8aa07059c72bfb2c2d1b1ec53063',
 'outputs/task-risk-consistency-control-20261022/full-rr1-finite-repair-c1-01/seal.json':
 '623ca32361af845d15c6176daebb2a7c3c455babab38d20e67d5f3c13b529433',
 'outputs/task-risk-consistency-control-20261022/full-rr1-finite-repair-c1-01/independent-readback/seal.json':
 '67c683b0d3de2fd8a920fabe1f0adc380812f62a4994ffaeb18133c7e4c3e867',
}

def authorities(reader):
    loaded={name:reader.read_json(ROOT/name) for name in PINNED}
    budget=loaded[rel(PRIOR/'budget-accounting.json')]
    require(budget['conservative_cumulative_charge_seconds']==7609,'Inherited latest budget changed')
    require(loaded[rel(PRIOR/'tail-seal.json')]['aggregate_seal_sha256']==
            PINNED[rel(PRIOR/'aggregate-seal.json')],'Prior aggregate/tail chain')
    maps={};merged={}
    def merge(label,mapping,base=ROOT):
        normalized={}
        for name,sha in mapping.items():
            path=Path(name);path=path if path.is_absolute() else base/path
            key=rel(reader.path(path))
            require(key not in merged or merged[key]==sha,'Inherited authority conflict: '+key)
            normalized[key]=sha;merged[key]=sha
        maps[label]=normalized
    for name,obj in loaded.items():
        if 'files' not in obj:continue
        base=PRIOR.parent if name==rel(PRIOR/'aggregate-seal.json') else ROOT
        merge(name,obj['files'],base)
    reader.add({k:v for k,v in merged.items() if Path(k).suffix.lower() in ('.json','.md','.log','.jsonl')},'control')
    pre=reader.read_json(OLD/'preverification/verification.json')
    require(pre['passed'] is True and len(pre['old_control_files'])==658,'658 old controls authentication')
    merge('historical-658',pre['old_control_files'])
    merge('bootstrap',PINNED)
    reader.add({k:v for k,v in merged.items() if Path(k).suffix.lower() in ('.json','.md','.log','.jsonl')},'control')
    reader.add(merged,'integrity')
    code=loaded[OLDKEY+'recovery-contract.json']['code_sha256']
    require(len(code)==21,'Original source closure changed')
    reader.add(code,'source')
    for name,sha in code.items():reader.read_source(ROOT/name,sha)
    worker=maps[OLDKEY+'seal.json']
    reader.add({k:v for k,v in worker.items() if Path(k).suffix in ('.pt','.parquet')},'payload')
    return maps,merged

def verify_groups(reader,maps):
    results=[]
    # Every inherited seal entry is hashed, even where its type is intentionally not parseable.
    # Identical entries may occur in multiple seals: counts are entries, not unique files.
    for label,mapping in maps.items():
        start=time.perf_counter();size=0
        emit('integrity-group-start',group=label,entries=len(mapping))
        for name,sha in sorted(mapping.items()):
            guard();raw=reader.read(ROOT/name,'integrity',sha);size+=len(raw)
        result=dict(group=label,entries=len(mapping),bytes=size,passed=True,
            seconds=time.perf_counter()-start,deserializations=0)
        results.append(result);emit('integrity-group-complete',**result)
    return dict(passed=True,groups=results,entries=sum(v['entries'] for v in results),
        bytes=sum(v['bytes'] for v in results),unique_files=len(reader.integrity),
        numeric_deserializations=0,foreign_engineering_payload_rawhash=0)

def negative_tests(reader):
    before=reader.open_count
    tests=[]
    for label,path,channel in [
        ('unpinned',OUT/'missing.json','control'),
        ('traversal','../outside.json','control'),
        ('forbidden_dataset','Datasets/synthetic.json','control'),
        ('foreign_payload','outputs/engineering/model.pt','payload')]:
        try:reader.read(path,channel)
        except RuntimeError:tests.append(dict(case=label,rejected=True))
        else:raise RuntimeError('Negative authority test accepted: '+label)
    require(before==reader.open_count,'Rejected paths opened data')
    return dict(passed=True,cases=tests,rejected_before_open=True)

def run():
    reader=Reader(ROOT,PINNED,guard=guard)
    status=dict(passed=False,full_restart=False,training_calls=0,numeric_payload_loads=0)
    try:
        guard();emit('authority-start')
        write('authority-negative-tests.json',negative_tests(reader))
        maps,merged=authorities(reader)
        write('inherited-authority.json',dict(passed=True,bootstrap_pins=PINNED,
            groups={k:len(v) for k,v in maps.items()},unique_files=len(merged),
            exact_paths_only=True,rawhash_does_not_authorize_parsing=True))
        emit('authority-complete',unique_files=len(merged))
        integrity=verify_groups(reader,maps);write('historical-integrity.json',integrity)
        emit('metadata-start')
        summary=metadata.scan(ROOT,OLD,OUT,guard,reader)
        write('path-authentication-summary.json',dict(passed=True,reads=reader.open_count,
            independently_checked_paths=len(reader.authority.audit),strict_resolve_not_used=True,
            no_permission_or_acl_changes=True,guard_applied=True))
        status.update(passed=True,metadata_passed=True,historical_integrity_passed=True,
            production_path_authentication_passed=True,summary=summary,
            numeric_replay_performed=False,scientific_full_coverage_passed=False,
            directly_consumable_endpoints=0)
    except Exception as exc:
        status.update(stop_reason=f'{type(exc).__name__}: {exc}',traceback=traceback.format_exc())
        emit('stopped',reason=status['stop_reason'])
    finally:
        guard(closeout=True)
        write('access-audit.json',dict(records=reader.audit,open_count=reader.open_count,
            json_parse_count=reader.parse_count,native_imports=0,numeric_deserializations=0))
        write('path-audit.json',dict(records=reader.authority.audit))
        write('completion.json',status)
        write('worker-budget.json',accounting())
        emit('closed',passed=status['passed'])
    return 0 if status['passed'] else 1

def main():return run()

if __name__=='__main__':sys.exit(main())
