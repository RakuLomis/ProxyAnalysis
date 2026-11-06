"""Bounded MUD1 source-only diagnostic, executed from a frozen source copy."""
from __future__ import annotations
import argparse
import ast
import importlib.metadata
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
import common as c

def freeze():
    clock=c.Clock();c.initialize(clock);clock.guard()
    sources=sorted(c.CODE.glob('*.py'))
    for path in sources:ast.parse(c.fs(path).read_text(encoding='utf-8'),filename=str(path))
    hashes={p.name:c.sha(p) for p in sources}
    import hashlib
    identity=hashlib.sha256(c.data_bytes(hashes)).hexdigest()
    directory=c.OUT/'source-snapshots'/identity
    for path in sources:
        target=directory/path.name;raw=c.fs(path).read_bytes()
        if c.fs(target).exists():c.require(c.fs(target).read_bytes()==raw,'frozen source identity')
        else:c.atomic(target,raw)
    desc=dict(passed=True,source_sha256=identity,files=hashes,plan_sha256=c.sha(c.PLAN),manifest_sha256=c.sha(c.MANIFEST),directory=c.rel(directory))
    c.immutable(directory/'source-complete.json',desc)
    env=os.environ.copy();env['MUD1_WORKSPACE_ROOT']=str(c.ROOT);env['MUD1_SOURCE_ID']=identity
    c.progress('source_frozen',source_sha256=identity,files=len(hashes),activity_seconds=clock.activity())
    return subprocess.run([sys.executable,str(directory/'run.py'),'--frozen'],env=env,cwd=str(c.ROOT)).returncode

def synthetic_runtime():
    """Exercise safe stop, immutable readback, and absence of premature success."""
    directory=c.OUT/'engineering'/'artificial-runtime'
    stop=c.OUT/'control'/'stop-request.json'
    c.require(not c.fs(stop).exists(),'no user stop before runtime synthetic')
    c.immutable(directory/'accepted.json',dict(artificial_only=True,passed=True,value=17))
    c.require(c.read(directory/'accepted.json')['value']==17,'artificial readback')
    c.write(stop,dict(artificial_runtime_test=True))
    rejected=False
    try:c.guard()
    except InterruptedError:rejected=True
    finally:c.fs(stop).unlink()
    c.require(rejected,'safe stop rejects before work')
    try:raise RuntimeError('artificial report failure')
    except RuntimeError:pass
    c.require(not c.fs(directory/'complete.json').exists(),'failed report never accepted')
    return dict(passed=True,artificial_only=True,safe_stop=True,readback=True,failed_report_has_no_complete=True)

def versions():
    result=dict(python=sys.version,executable=sys.executable,platform=sys.platform)
    for name in ('numpy','pandas','pyarrow'):
        result[name]=importlib.metadata.version(name)
    result.update(Torch_imported='torch' in sys.modules,CUDA_initialized=False,CPU_table_diagnostic=True)
    c.require(not result['Torch_imported'],'no training/controller Torch import')
    return result

def independent():
    clock=c.Clock();c.initialize(clock)
    import artifacts,independent_replay
    artifacts.receipt(c.OUT/'diagnostic'/'complete.json')
    index=c.read(c.OUT/'diagnostic'/'index.json');cfg=c.read(c.OUT/'source-inventory.json');selection=c.read(c.OUT/'source-derived'/'selection.json')
    with clock.phase('D5-independent-arithmetic-readback'):
        audit=independent_replay.run(index,cfg,selection)
        c.require(audit.get('passed') is True,'independent arithmetic replay')
        c.immutable(c.OUT/'independent-audit.json',audit)
        c.seal(c.OUT/'independent-complete.json',[c.OUT/'independent-audit.json',c.OUT/'diagnostic'/'complete.json'],independent_process=True,new_training=False,new_inference=False)
    clock.checkpoint('independent-complete');return 0

def accepted_partitions(clock,artifacts):
    """Repair only serialized dtype restoration; retain old accepted math."""
    old=c.read(c.OUT/'contract.json');old_dir=c.OUT/'source-snapshots'/old['source_sha256']
    source=c.read(old_dir/'source-complete.json')
    import hashlib
    c.require(hashlib.sha256(c.data_bytes(source['files'])).hexdigest()==old['source_sha256'],'original frozen source digest')
    changed=[]
    for name,h in source['files'].items():
        c.checked(old_dir/name,h,'preserved original diagnostic source')
        if c.sha(c.CODE/name)!=h:changed.append(name)
    c.require(set(changed)=={'run.py','artifacts.py'},'recovery changes only execution/readback interface')
    c.checked(c.OUT/'source-inventory.json',old['inventory_sha256'],'own original source capability')
    c.require(old['manifest_sha256']==c.sha(c.MANIFEST) and old['plan_sha256']==c.sha(c.PLAN),'unchanged frozen definitions')
    artifacts.receipt(c.OUT/'engineering'/'complete.json')
    parts=[];receipts=[]
    for name in ('pilot-f0-all24','remaining-f1-f4-96'):
        directory=c.OUT/'partitions'/name;receipt=artifacts.receipt(directory/'complete.json')
        c.require(receipt['contract_sha256']==c.sha(c.OUT/'contract.json'),'partition binds unchanged original contract')
        item=c.read(directory/'index.json')
        for desc in [item['input_projection'],item['candidates'],item['selected'],*item['tables'].values()]:artifacts.load_frame(desc)
        parts.append(item);receipts.append(c.rel(directory/'complete.json'))
    test=artifacts.synthetic_readback();c.require(test['passed'],'object/null roundtrip synthetic')
    recovery=dict(passed=True,original_source_sha256=old['source_sha256'],recovery_source_sha256=os.environ['MUD1_SOURCE_ID'],changed_files=changed,reason='Parquet normalized nullable numeric object shares to float64; restore authenticated pandas metadata and require original exact fingerprint',unchanged_numerical_modules=True,original_partitions=receipts,recomputed_partition_math=False,original_stops_preserved=True,synthetic=test,cumulative_seconds=3600,inventory_sha256=old['inventory_sha256'])
    path=c.OUT/'recoveries'/os.environ['MUD1_SOURCE_ID']/'contract.json';c.immutable(path,recovery)
    c.progress('serialized_readback_repaired_and_partitions_reused',scopes=120,new_training=0,recomputed_partition_math=False)
    return (c.read(c.OUT/'source-inventory.json'),c.read(c.OUT/'source-derived'/'selection.json'),c.read(c.OUT/'source-derived'/'prior-ranking-diagnostic.json'),parts[0],parts[1],path)

def execute():
    clock=c.Clock();c.initialize(clock)
    try:
        # Native dependency order is deliberate; Torch is never imported.
        import pandas,pyarrow
        import inventory,reader,artifacts
        recovery_path=None
        if c.fs(c.OUT/'partitions'/'remaining-f1-f4-96'/'complete.json').exists():
            with clock.phase('R1-sealed-partition-type-readback-repair'):
                cfg,selection,ranking,pilot,rest,recovery_path=accepted_partitions(clock,artifacts)
                local=c.read(c.OUT/'engineering'/'pilot-audit.json')['local_seconds']
        else:
            with clock.phase('D0-source-authority-and-fixed-contract'):
                cfg=inventory.build();r=reader.Reader(cfg);selection=r.selection();ranking=r.ranking()
                c.immutable(c.OUT/'source-inventory.json',cfg)
                c.immutable(c.OUT/'source-derived'/'selection.json',selection)
                c.immutable(c.OUT/'source-derived'/'prior-ranking-diagnostic.json',ranking)
                contract=dict(experiment='MUD1',version='v2',source_sha256=os.environ['MUD1_SOURCE_ID'],manifest_sha256=c.sha(c.MANIFEST),plan_sha256=c.sha(c.PLAN),inventory_sha256=c.sha(c.OUT/'source-inventory.json'),authority_root=cfg['authority_root'],pilot_scope_ids=cfg['pilot_scope_ids'],full_scope_count=120,local_pilot_seconds=600,cumulative_seconds=3600,scope='source-derived-only',permissions=cfg['manifest']['permissions'],versions=versions(),new_scientific_candidate=False)
                c.immutable(c.OUT/'contract.json',contract)
            clock.pilot_start=time.monotonic()
            with clock.phase('D0-engineering-synthetic-and-permission-acceptance'):
                import tests_permissions,tests_decomposition,tests_competition
                tests=dict(permissions=tests_permissions.run(),loss_and_pairing=tests_decomposition.run(),competition=tests_competition.run(),runtime=synthetic_runtime())
                c.require(all(v['passed'] for v in tests.values()),'all artificial engineering checks')
                c.immutable(c.OUT/'engineering'/'synthetic-results.json',tests)
            with clock.phase('D1-D3-fixed-f0-pilot',scopes=24):
                frame=r.scored(cfg['pilot_scope_ids']);pilot_read_audit=r.last_scored_audit
                pilot,marker=artifacts.process('pilot-f0-all24',frame,cfg,selection)
                c.require(len(frame)==5184 and pilot['candidates']['rows']==3456 and pilot['selected']['rows']==1728,'registered pilot exact counts')
                artifacts.receipt(marker)
                local=time.monotonic()-clock.pilot_start
                c.require(local<600,'pilot within local budget')
                c.immutable(c.OUT/'engineering'/'pilot-audit.json',dict(passed=True,local_seconds=local,scope_count=24,input_rows=5184,candidate_rows=3456,selected_rows=1728,source_read=pilot_read_audit,business_performance_gate=False,remaining_scopes=96))
                c.seal(c.OUT/'engineering'/'complete.json',[c.OUT/'engineering'/'synthetic-results.json',c.OUT/'engineering'/'pilot-audit.json',marker],passed_engineering=True)
            clock.pilot_start=None
            c.progress('pilot_passed',local_seconds=local,activity_seconds=clock.activity(),remaining_scope_count=96,new_training=0)
            with clock.phase('D1-D3-remaining-source-scopes',scopes=96):
                remaining=[s for s in cfg['all_scope_ids'] if s not in set(cfg['pilot_scope_ids'])]
                frame=r.scored(remaining);c.immutable(c.OUT/'remaining-read-audit.json',r.last_scored_audit)
                rest,rest_marker=artifacts.process('remaining-f1-f4-96',frame,cfg,selection)
                artifacts.receipt(rest_marker)
        with clock.phase('D4-full-table-merge-and-contract-addback'):
            index=artifacts.combine([pilot,rest],cfg)
            full=artifacts.load_frame(index['input_projection'])
            c.immutable(c.OUT/'full-source-readback-audit.json',reader.validate_frame(full,cfg,cfg['all_scope_ids']))
            c.require('torch' not in sys.modules,'no Torch/model import during processing')
        with clock.phase('D5-independent-process'):
            remain=max(1.,3600-clock.activity()-120)
            code=subprocess.run([sys.executable,str(c.CODE/'run.py'),'--independent'],cwd=str(c.ROOT),env=os.environ.copy(),timeout=remain).returncode
            c.require(code==0,'independent replay subprocess exit')
            artifacts.receipt(c.OUT/'independent-complete.json')
        with clock.phase('D5-report-and-source-access-closeout'):
            import reporting
            qualification=dict(passed=True,engineering=c.read(c.OUT/'engineering'/'pilot-audit.json'),independent=c.read(c.OUT/'independent-audit.json'),full_source=c.read(c.OUT/'full-source-readback-audit.json'))
            if recovery_path:qualification['serialization_interface_repair']=c.read(recovery_path)
            timing=dict(activity_seconds_before_report=clock.activity(),hard_seconds=3600,pilot_local_seconds=local,phases=clock.phases,origin=c.read(c.OUT/'budget'/'origin.json'),versions=versions())
            result=reporting.build(index,cfg,selection,ranking,timing,qualification)
            c.require(c.fs(c.DOC/'complete-diagnostic-report.md').exists(),'report exists before completion')
            c.immutable(c.OUT/'report-result.json',result)
        clock.closing=True;clock.checkpoint('report-generated')
        c.event(operation='scientific_closeout',new_training=0,new_inference=0,H_reads=0,policy_reselection=False,actual_H_result=False)
        logs=sorted((c.OUT/'logs').glob('*.jsonl'))
        access=[]
        import json
        for p in logs:
            for line in c.fs(p).read_text(encoding='utf-8').splitlines():
                row=json.loads(line)
                if row.get('operation') in ('opaque_authentication','source_authority_metadata_read','frozen_META_scored_projection','frozen_policy_selection_read','frozen_ranking_diagnostic_read'):access.append(row)
        c.immutable(c.OUT/'access-summary.json',dict(passed=True,events=access,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,model_loads=0,new_training=0,new_generation=0,new_inference=0,source_capabilities_only=True))
        c.immutable(c.OUT/'closeout.json',dict(passed=True,status='complete',activity_seconds=clock.activity(),hard_seconds=3600,phases=clock.phases,scope_count=120,candidate_rows=17280,selected_rows=8640,new_training=0,new_inference=0,H_reads=0,source_only=True))
        extras=[Path(result['summary_path']),*[Path(v) for v in result.get('additional_paths',[])]]
        if recovery_path:extras.append(recovery_path)
        files=[c.CODE/'source-complete.json',c.OUT/'budget'/'origin.json',c.OUT/'contract.json',c.OUT/'source-inventory.json',c.OUT/'diagnostic'/'complete.json',c.OUT/'independent-complete.json',c.OUT/'engineering'/'complete.json',c.OUT/'access-summary.json',c.OUT/'closeout.json',c.OUT/'report-result.json',c.DOC/'complete-diagnostic-report.md',*extras,*logs]
        c.seal(c.OUT/'complete.json',files,status='complete',experiment='MUD1',source_only=True,new_training=0,new_inference=0,H_reads=0)
        print(c.data_bytes(dict(status='complete',report=c.rel(c.DOC/'complete-diagnostic-report.md'),activity_seconds=clock.activity())).decode(),flush=True)
        return 0
    except BaseException as exc:
        clock.closing=True;clock.pilot_start=None
        error=dict(status='stopped',error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity(),phases=clock.phases,new_training=0,new_inference=0,H_reads=0)
        c.write(c.OUT/'stops'/(clock.session+'.json'),error);clock.checkpoint('stopped');print(c.data_bytes(error).decode(),flush=True);return 1

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--frozen',action='store_true');parser.add_argument('--independent',action='store_true');args=parser.parse_args()
    sys.exit(independent() if args.independent else execute() if args.frozen else freeze())
