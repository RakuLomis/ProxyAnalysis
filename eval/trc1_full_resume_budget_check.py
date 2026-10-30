"""Authenticated read-only full-resumption budget check; never imports science."""
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT=Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
OUT=ROOT/'outputs/task-risk-consistency-control-20261023/full-resume-budget-check-01'
HISTORY=ROOT/'outputs/task-risk-consistency-control-20261023/history-qualification-c1-01'
OLD=ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-01'
ANCHOR=314268.0009412
ALLOWANCE=10.
INHERITED=8503

def require(ok,message):
    if not ok:raise RuntimeError(message)
def elapsed():return ALLOWANCE+time.perf_counter()-ANCHOR
def write(name,obj):
    raw=(json.dumps(obj,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n').encode()
    with (OUT/name).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return hashlib.sha256(raw).hexdigest()

def main():
    started=time.perf_counter()
    def guard():
        require(time.perf_counter()-started<120,'Budget-check local guard')
        require(INHERITED+elapsed()<46800,'Inherited cumulative cap')
        require(not any(n in sys.modules for n in ('numpy','pandas','pyarrow','torch')),'Native import forbidden')
    p=ROOT/'eval/trc1_history_qualification/path_authority.py';raw=p.read_bytes()
    require(hashlib.sha256(raw).hexdigest()=='26974a91b933529d5065242abe8e0a36c4274fd6f109836fae197ee1e588d3f9',
            'Accepted path interface changed')
    module=importlib.util.module_from_spec(importlib.util.spec_from_loader('accepted_path_authority',loader=None))
    exec(compile(raw,str(p),'exec'),module.__dict__)
    authority=module.Authority(ROOT,guard);reads=[]
    def checked(path,expected):
        data=authority.read(path);require(hashlib.sha256(data).hexdigest()==expected,'Pinned metadata changed')
        reads.append(dict(path=path.relative_to(ROOT).as_posix(),sha256=expected,bytes=len(data)))
        return json.loads(data)
    tail=checked(HISTORY/'closeout-tail-seal.json','93c10f56142e015b6b78649043c6d3453589323622d076886424c6ae1cc370fd')
    sealpath=HISTORY/'final-seal.json'
    final=checked(sealpath,tail['files'][sealpath.relative_to(ROOT).as_posix()])
    budgetpath=HISTORY/'final-budget-accounting.json'
    budget=checked(budgetpath,final['files'][budgetpath.relative_to(ROOT).as_posix()])
    require(budget['conservative_cumulative_charge_seconds']==INHERITED and
            budget['full_cap_seconds']==46800 and budget['estimate_gate_seconds']==37440,
            'Latest budget authority mismatch')
    worker=checked(OLD/'seal.json','4c7d516ea80632aac7cf858aa13da7e7f92e1c6baf795fc14cd8b04258f30cae')
    forecastpath=OLD/'budget/latest-forecast.json'
    forecast=checked(forecastpath,worker['files'][forecastpath.relative_to(ROOT).as_posix()])
    operation=sum(row['remaining_seconds'] for row in forecast['per_kind'])
    reserve=forecast['final_material_prediction_scoring_and_closeout_reserve_seconds']
    remaining=operation+reserve
    base_total=INHERITED+remaining
    current=INHERITED+elapsed()
    projected=current+remaining
    require(base_total>37440,'Expected inherited budget barrier changed; re-audit before proceeding')
    require(authority.open_count==authority.closed_handles,'Metadata handle leak')
    require(not OUT.exists(),'Preserve existing check namespace')
    OUT.mkdir(parents=True)
    result=dict(state='stopped_before_full_restart',reason='inherited_conservative_forecast_exceeds_10_4h_gate',
        full_experiment_started=False,new_training_calls=0,numeric_payloads_loaded=0,
        source_remaining_seconds=forecast['per_kind'][0]['remaining_seconds'],
        outer_remaining_seconds=forecast['per_kind'][1]['remaining_seconds'],
        retained_reserve_seconds=reserve,remaining_conservative_seconds=remaining,
        latest_inherited_cumulative_seconds=INHERITED,
        total_before_new_preparation_and_numeric_replay=base_total,
        current_activity_seconds=current,updated_lower_bound_seconds=projected,
        updated_lower_bound_hours=projected/3600,estimate_gate_seconds=37440,
        estimate_excess_before_new_work_seconds=base_total-37440,
        unmeasured_historical_replay_cost_excluded=True,cap_seconds=46800,
        budget_gate_unchanged=True,scientific_settings_unchanged=True,old_stops_preserved=True)
    write('budget-check.json',result)
    write('authenticated-inputs.json',dict(passed=True,records=reads,all_handles_closed=True))
    charge=math.ceil(elapsed()+30)
    write('budget-accounting.json',dict(conservative_cumulative_charge_seconds=INHERITED+charge,
        inherited_activity_seconds=INHERITED,new_activity_seconds=elapsed(),tail_allowance_seconds=30,
        full_cap_seconds=46800,estimate_gate_seconds=37440,remaining_full_seconds=46800-INHERITED-charge,
        budget_reset=False,training_calls=0,full_restart=False))
    write('source-snapshot.json',dict(path=str(Path(__file__)),sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        source=Path(__file__).read_text(encoding='utf-8')))
    files={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir()}
    write('seal.json',dict(files=files,budget_check_completed=True,full_restart_permitted=False))
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0

if __name__=='__main__':sys.exit(main())
