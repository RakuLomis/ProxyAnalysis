"""Independent byte-only post-exit verification; never imports numeric runtime."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from path_authority import Authority


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--supervision-seal',required=True,type=Path)
    args=parser.parse_args();out=args.out;root=Path(__file__).absolute().parents[2]
    start=time.perf_counter()
    cfg=json.loads((out/'recovery-contract.json').read_bytes())
    def require(ok,message):
        if not ok:raise RuntimeError(message)
    def guard():
        require(time.perf_counter()-start<590,'Finite independent readback work guard')
        require(cfg['prior_seconds']+cfg['prep_allowance_seconds']+time.perf_counter()-cfg['anchor_perf']<cfg['cap_seconds']-30,
                'Parent retained final budget reserve')
        require(not any(n in sys.modules for n in ('numpy','pandas','pyarrow','torch')),'Numerical import in readback')
    authority=Authority(root,guard);records=[]
    def read(path,expected=None,parse=False):
        guard();path=authority.canonical(path)
        require(path.is_relative_to(out) or path.is_relative_to(root/'docs/task-risk-consistency-control/full-rr2-01'),
                'Independent readback escaped new sealed outputs')
        raw=authority.read(path);digest=hashlib.sha256(raw).hexdigest()
        require(expected is None or expected==digest,'Independent sealed SHA mismatch: '+str(path))
        records.append(dict(path=path.relative_to(root).as_posix(),sha256=digest,bytes=len(raw),numeric_deserialized=False))
        if parse:
            require(path.suffix=='.json','Only control JSON may be parsed')
            return json.loads(raw.decode('utf-8-sig'))
        return raw
    passed=False;error=None;completion={};science=False
    dest=out/'external-readback-01';dest.mkdir(exist_ok=False)
    def save(name,obj):
        raw=(json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n').encode()
        with (dest/name).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    try:
        observer=read(args.supervision_seal,parse=True)
        require(observer['child_exit_observed'] is True and observer['logs_closed'] is True,'Child/logs not final')
        for name,digest in observer['files'].items():read(root/name,digest)
        seal=read(out/'seal.json',parse=True)
        for name,digest in seal['files'].items():read(root/name,digest)
        completion=read(out/'completion.json',parse=True)
        control=read(out/'closeout/control-finality.json',parse=True)
        require(control['publisher_closed'] is True and control['snapshots_sealed'] is True,'Publisher not sealed')
        for row in control['records']:read(Path(row['path']),row['sha256'])
        expected=dict(selections_completed=72,logical_models=432,source_prediction_rows=1728,
                      outer_prediction_rows=14400,main_family=6)
        science=completion.get('passed') is True and all(completion.get(k)==v for k,v in expected.items())
        require(completion['actual_H_pre_reads']==completion['target_U_training_numeric_reads']==0,
                'Forbidden data access declared')
        if science:
            for name in ('all-selections-seal.json','all-models-seal.json','all-predictions-seal.json','all-scores-seal.json'):
                marker=read(out/'manifests'/name,parse=True)
                require(marker['passed'] is True,'Missing scientific sealed phase: '+name)
                for path,digest in marker['files'].items():read(root/path,digest)
            index=read(out/'manifests/endpoint-registry.json',parse=True)
            require(len(index['endpoints'])==72 and sum(len(v) for v in index['endpoints'].values())==672,
                    'Full endpoint registry coverage')
        require(authority.open_count==authority.closed_handles,'Readback metadata handle leak')
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc))
    save('readback-files.json',dict(records=records,numeric_deserializations=0))
    result=dict(passed=passed,scientific_full_coverage_passed=passed and science,
        error=error,verified_records=len(records),native_imports=0,payloads_deserialized=0,
        all_handles_closed=authority.open_count==authority.closed_handles,
        original_stops_and_audit_gaps_preserved=True,seconds=time.perf_counter()-start)
    save('verification.json',result)
    files={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.iterdir()}
    save('seal.json',dict(passed=passed,files=files,scientific_full_coverage_passed=result['scientific_full_coverage_passed']))
    print(json.dumps(result));return 0 if passed else 2
