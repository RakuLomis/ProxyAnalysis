"""Finite startup/exit/readback smoke tests, never the full scientific runner."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
import traceback
import contracts as c

ROOT=Path('F:/Program/VSCode/MyGit/ProxyAnalysis')
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/startup-chain-repair-02'
REPORT=ROOT/'docs/task-risk-consistency-control/TRC1-startup-chain-repair-report-20261022.md'

def load(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def save(name,value):return c.write_new(c.owned_path(OUT,OUT/name),value)
def command(snapshot,sha,entry,args):
    boot='import json,hashlib,pathlib,sys;raw=pathlib.Path(sys.argv[1]).read_bytes();assert hashlib.sha256(raw).hexdigest()==sys.argv[2];s=json.loads(raw);v=s["modules"]["boot"];b=v["source"].encode();assert hashlib.sha256(b).hexdigest()==v["sha256"];ns={"__file__":v["path"]};exec(compile(b,v["path"],"exec"),ns);sys.exit(ns["execute"](sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4:]))'
    return [sys.executable,'-B','-c',boot,str(snapshot),sha,entry,*args]

def child_case(name,entry,args,budget,snapshot,sha,timeout=5.):
    budget.guard();directory=OUT/'cases'/name
    work=c.ensure_empty_directory(OUT,directory/'work')
    stage=budget.stage(timeout);timed_out=False;actions=[]
    with (directory/'stdout.log').open('xb',buffering=0) as so,(directory/'stderr.log').open('xb',buffering=0) as se:
        child=subprocess.Popen(command(snapshot,sha,entry,[*args,'--output',str(work),
            '--run-id','startup-repair-02','--worker-id',name]),cwd=ROOT,stdin=subprocess.DEVNULL,
            stdout=so,stderr=se,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        while child.poll() is None:
            try:stage.guard()
            except c.ContractError:
                timed_out=True;child.terminate();actions.append('terminate_owned_synthetic_child')
                try:child.wait(timeout=2)
                except subprocess.TimeoutExpired:child.kill();child.wait(timeout=2);actions.append('kill_owned_child')
                break
            time.sleep(.01)
    value=None;schema_error=None
    if (work/'result.json').exists():
        value=load(work/'result.json')
        try:c.validate_child_result(value,'startup-repair-02',name)
        except c.ContractError as exc:schema_error=str(exc)
    record=dict(raw_returncode=child.returncode,timed_out=timed_out,actions=actions,
        stage_elapsed_seconds=stage.elapsed(),global_local_seconds=budget.local(),
        child_exit_observed=child.poll() is not None,logs_closed=so.closed and se.closed,
        output_precreated=True,result=value,schema_error=schema_error)
    save('cases/'+name+'/parent-result.json',record)
    return record

def check_sources(snapshot):
    return all(c.digest(Path(v['path']))==v['sha256'] for v in snapshot['modules'].values())

def static_tests(reg):
    tests={}
    for value in [True,False]:
        fixed=c.normalize_probe_result({'required_capabilities_passed':value})
        c.require(fixed['passed']==value,'Historical field adapter incorrect')
    tests['old_probe_field_adapter']=True
    for bad in [{},{'required_capabilities_passed':True,'passed':False},{'required_capabilities_passed':1}]:
        try:c.normalize_probe_result(bad)
        except c.ContractError:pass
        else:raise c.ContractError('Bad probe schema accepted')
    tests['conflict_missing_wrongtype_rejected']=True
    fake=dict(reg,anchor_perf=0,preparation_allowance_seconds=10)
    now=[400.];b=c.Budget(fake,now=lambda:now[0]);s=b.stage(120)
    s.guard();c.require(b.local()==410 and s.elapsed()==0,'Preparation and stage clock confused')
    now[0]=521
    try:s.guard()
    except c.ContractError:pass
    else:raise c.ContractError('Stage timeout not enforced')
    tests['preparation_charged_stage_starts_at_invocation']=True
    folder=c.ensure_empty_directory(OUT,OUT/'unit-fixtures'/'new-parent'/'empty')
    c.require(folder.is_dir(),'Directory precondition missing')
    c.write_new(folder/'existing.json',{'fixed':True})
    try:c.ensure_empty_directory(OUT,folder)
    except c.ContractError:pass
    else:raise c.ContractError('Nonempty output accepted')
    c.require(load(folder/'existing.json')=={'fixed':True},'Existing output modified')
    tests['missing_dirs_created_nonempty_preserved']=True
    for path in ['../escape','cases/../escape','cases/value:stream','cases/trailing.']:
        try:c.owned_path(OUT,path)
        except (c.ContractError,ValueError):pass
        else:raise c.ContractError('Owned path rejection missing')
    tests['owned_output_ambiguities_rejected']=True
    return tests

def run(args,budget):
    results={};error=None
    try:
        budget.guard();snapshot=load(args.snapshot)
        c.require(check_sources(snapshot),'Source changed after handoff')
        prior=ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-finite-repair-c1-01'
        c.require(c.digest(prior/'seal.json')==budget.registration['old_root_seal_sha256'],'Old root seal changed')
        seal=load(prior/'seal.json');key=budget.registration['latest_budget_path']
        c.require(seal['files'][key]==budget.registration['latest_budget_sha256'],'Latest budget provenance changed')
        c.require(c.digest(ROOT/key)==budget.registration['latest_budget_sha256'] and
            load(ROOT/key)['conservative_cumulative_charge_seconds']==6473,'Latest inherited budget changed')
        old=ROOT/'outputs/task-risk-consistency-control-20261022/full-rr1-01/recovery-contract.json'
        c.require(c.digest(old)=='bb03c52bb9e499f3f8947efaf58d084e8d7891eba369d718970e0b5bbb72e368','Original source registry changed')
        scientific=load(old)['code_sha256']
        for path,sha in scientific.items():c.require(c.digest(ROOT/path)==sha,'Original scientific source changed')
        save('source-preservation.json',dict(passed=True,files=scientific))
        results['static_contracts']=static_tests(budget.registration)
        save('static-contract-tests.json',results['static_contracts'])
        print(json.dumps({'stage':'static_contracts_passed','local_seconds':budget.local()}),flush=True)
        for name in ['success','capability_failure','fatal','sleep','bad_schema']:
            value=child_case(name,'synthetic_child',['--case',name],budget,Path(args.snapshot),args.sha,timeout=1. if name=='sleep' else 5.)
            expected=(value['raw_returncode']==0 and value['result']['passed'] is True and not value['schema_error']) if name=='success' else (
                value['raw_returncode']==2 and value['result']['passed'] is False and not value['schema_error']) if name=='capability_failure' else (
                value['raw_returncode']==7 and value['result'] is None) if name=='fatal' else (
                value['timed_out'] and value['child_exit_observed']) if name=='sleep' else (
                value['raw_returncode']==0 and value['schema_error'] is not None)
            c.require(expected and value['logs_closed'],'Synthetic lifecycle test failed: '+name)
            results[name]=dict(test_passed=True,raw_returncode=value['raw_returncode'])
        # Execute only the original, fixed synthetic/metadata probe, never real data.
        value=child_case('legacy_probe','probe_adapter',['--root',str(ROOT),'--registration',str(OUT/'registration.json')],
            budget,Path(args.snapshot),args.sha,timeout=7.)
        c.require(value['raw_returncode'] in [0,2] and value['result'] is not None and
            not value['schema_error'],'Legacy probe adapter contract failed')
        results['legacy_probe']=dict(adapter_test_passed=True,capability_passed=value['result']['passed'],
            raw_returncode=value['raw_returncode'])
        fixture_root=OUT/'readback-fixture';fixture_root.mkdir()
        c.write_new(fixture_root/'fixed.json',{'synthetic_only':True,'value':7})
        c.write_new(fixture_root/'seal.json',{'files':{'fixed.json':c.digest(fixture_root/'fixed.json')}})
        import readback
        good=readback.verify_seal(fixture_root,fixture_root/'seal.json',c.digest(fixture_root/'seal.json'),guard=budget.guard)
        c.require(good['passed'],'Positive readback failed')
        wrong=readback.verify_seal(fixture_root,fixture_root/'seal.json','0'*64,guard=budget.guard)
        c.require(not wrong['passed'],'Wrong expected seal SHA accepted')
        corrupt=OUT/'readback-corrupt';corrupt.mkdir();c.write_new(corrupt/'item.json',{'actual':2})
        c.write_new(corrupt/'seal.json',{'files':{'item.json':'0'*64}})
        bad=readback.verify_seal(corrupt,corrupt/'seal.json',c.digest(corrupt/'seal.json'),guard=budget.guard)
        c.require(not bad['passed'],'Altered artifact SHA accepted')
        results['readback_tests']=dict(positive=good,wrong_seal_rejected=wrong,wrong_payload_rejected=bad)
        save('readback-tests.json',results['readback_tests'])
        c.require(check_sources(snapshot),'Frozen source drift during tests')
        results['source_handoff']=dict(passed=True,modules=len(snapshot['modules']),disk_matches_frozen=True,
            handoff_receipts_verified=snapshot['handoff_receipts_verified'])
        c.require(not any(n in sys.modules for n in ['numpy','pandas','pyarrow','torch']),'Scientific runtime import detected')
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        save('stop.json',error)
    completion=dict(passed=error is None,results=results,error=error,
        local_activity_seconds=budget.local(),cumulative_activity_seconds=budget.cumulative(),
        native_scientific_imports=False,model_loads=0,kernel_loads=0,training_calls=0,full_restart=False,
        production_path_authorization_passed=False,scientific_full_coverage_passed=False)
    save('smoke-completion.json',completion);print(json.dumps(completion,ensure_ascii=True),flush=True)
    return 0 if completion['passed'] else 2

def closeout(args,budget):
    budget.guard(True);smoke=load(OUT/'smoke-completion.json')
    c.require(REPORT.is_file(),'Detailed startup repair report missing')
    save('report-reference.json',{'path':str(REPORT.relative_to(ROOT)),'sha256':c.digest(REPORT)})
    charge=math.ceil(budget.cumulative()+30)
    c.require(charge<=7673,'Local1200second repair budget exceeded')
    save('budget-accounting.json',dict(prior_conservative_charge_seconds=6473,
        conservative_cumulative_charge_seconds=charge,additional_activity_charge_seconds=charge-6473,
        tail_allowance_seconds=30,local_activity_seconds_before_closeout=budget.local(),
        local_cap_seconds=1200,full_cap_seconds=46800,estimate_gate_seconds=37440,
        remaining_full_seconds=46800-charge,budget_reset=False,training_calls=0,full_restart=False))
    files={str(p.relative_to(OUT)).replace('\\','/'):c.digest(p) for p in OUT.rglob('*') if p.is_file()}
    files[str(REPORT)]=c.digest(REPORT)
    save('seal.json',{'files':files,'startup_smoke_passed':smoke['passed'],'scientific_complete':False})
    target=OUT/'independent-readback';target.mkdir()
    with (target/'stdout.log').open('xb') as so,(target/'stderr.log').open('xb') as se:
        child=subprocess.Popen(command(Path(args.snapshot),args.sha,'readback',
            ['--root',str(OUT),'--seal',str(OUT/'seal.json'),'--sha',c.digest(OUT/'seal.json'),
             '--output',str(target/'verification.json'),'--report',str(REPORT)]),cwd=ROOT,
            stdin=subprocess.DEVNULL,stdout=so,stderr=se,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:rc=child.wait(timeout=min(20,max(.1,1195-budget.local())))
        except subprocess.TimeoutExpired:child.terminate();child.wait(timeout=2);rc=2
    c.require(budget.cumulative()<charge,'Closeout allowance exhausted')
    result=dict(startup_chain_smoke_passed=smoke['passed'],artifact_integrity_passed=rc==0,
        production_path_authorization_passed=False,scientific_full_coverage_passed=False,
        full_restart=False,readback_raw_returncode=rc,logs_closed=True,
        observed_cumulative_seconds=budget.cumulative(),charged_cumulative_seconds=charge)
    save('completion.json',result)
    save('independent-readback/seal.json',{'files':{str(p.relative_to(OUT)).replace('\\','/'):c.digest(p) for p in target.iterdir() if p.is_file()},
        'finalization':{'completion.json':c.digest(OUT/'completion.json')}})
    print(json.dumps(result),flush=True)
    return 0 if smoke['passed'] and rc==0 else 2

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['run','closeout']);p.add_argument('--snapshot',required=True);p.add_argument('--sha',required=True)
    a=p.parse_args();reg=load(OUT/'registration.json');budget=c.Budget(reg)
    return run(a,budget) if a.mode=='run' else closeout(a,budget)
if __name__=='__main__':sys.exit(main())

