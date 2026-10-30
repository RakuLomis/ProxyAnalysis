"""At most300s, stdlib-only native-import supervisor. Never runs TRC1."""
import time
BOOT=time.perf_counter()
from pathlib import Path
from datetime import datetime,timezone
import sys
sys.dont_write_bytecode=True
import os
import json
import hashlib
import importlib.metadata as metadata
import subprocess
import traceback
import math
import platform
import threading

ROOT=Path(__file__).resolve().parents[2]
CODE=Path(__file__).resolve().parent
OUT=ROOT/'outputs/task-risk-consistency-control-20261022/native-import-isolation-01'
DOC=ROOT/'docs/task-risk-consistency-control/TRC1-native-import-isolation-report-20261022.md'
PARENT=ROOT/'outputs/task-risk-consistency-control-20261022/engineering-repair-01'
PRIOR_FILE=PARENT/'external-report-01/budget-accounting.json'
PRIOR=538.;CAP=300.;WORK=270.;PER_CHILD=20.;RECOVERY=2.
ENV_KEYS=['CONDA_PREFIX','CONDA_DEFAULT_ENV','CONDA_SHLVL','PATH','PYTHONPATH','PYTHONHOME',
    'OMP_NUM_THREADS','MKL_NUM_THREADS','KMP_DUPLICATE_LIB_OK','CONDA_DLL_SEARCH_MODIFICATION_ENABLE',
    'CUBLAS_WORKSPACE_CONFIG','CUDA_PATH']
SEQUENCES={
    'I1':['pyarrow'], 'I2':['pyarrow.dataset','pyarrow.parquet'],
    'I3':['pandas','pyarrow.dataset','pyarrow.parquet'], 'I4':['torch'],
    'I5':['numpy','torch','pandas','pyarrow.dataset','pyarrow.parquet'],
    'I6':['numpy','pandas','pyarrow.dataset','pyarrow.parquet','torch']}
ROWS=[]
ACTIVE_CHILD=None
WATCHDOG_DONE=threading.Event()

def local():return time.perf_counter()-BOOT
def utc():return datetime.now(timezone.utc).isoformat()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):
            if local()>=295.:raise RuntimeError('Finite closeout hashing budget exhausted')
            h.update(b)
    return h.hexdigest()
def write(p,value):
    assert p.resolve().is_relative_to(OUT.resolve()) or p==DOC
    p.parent.mkdir(parents=True,exist_ok=True);temp=p.with_name(p.name+'.tmp')
    with temp.open('wb') as f:
        f.write(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False).encode()+b'\n')
        f.flush();os.fsync(f.fileno())
    os.replace(temp,p)
def progress(stage,**fields):
    row=dict(fields,stage=stage,local_seconds=local(),cumulative_activity_seconds=PRIOR+local(),
        pid=os.getpid(),UTC=utc(),new_fits=0,real_data_reads=0,full_experiment_started=False)
    write(OUT/'progress.json',row)
    write(OUT/'cost-ledger.json',dict(row,local_cap_seconds=CAP,pilot_cap_seconds=1800,
        previous_charge_seconds=PRIOR,remaining_local_seconds=max(CAP-local(),0),
        automatic_restart=False,budget_reset=False))
    print(json.dumps(row,ensure_ascii=False),flush=True)

def preservation():
    checks={}
    for base in [ROOT/'outputs/task-risk-consistency-control-20261022/run-01',PARENT]:
        seal=read(base/'P0/code-seal.json')
        for p,h in seal['files'].items():checks[p]=sha(ROOT/p)==h
    seal=read(PARENT/'supervision/journal-and-log-seal.json')
    for entry in seal['files']:checks[entry['path']]=sha(ROOT/entry['path'])==entry['sha256']
    for p in [PARENT/'supervision/stopping-record.json',PARENT/'supervision/budget-accounting.json',
              ROOT/'outputs/task-risk-consistency-control-20261022/run-01/external-closeout-01/observations.json']:
        checks[rel(p)]=dict(sha256=sha(p),preserved=True)
    if not all(v if isinstance(v,bool) else v['preserved'] for v in checks.values()):
        raise RuntimeError('Original interrupted evidence or code changed')
    return checks

def packages():
    result={};binaries=[]
    for name in ['numpy','pandas','pyarrow','torch','psutil']:
        dist=metadata.distribution(name);base=Path(dist.locate_file(''))
        manifest={}
        for f in dist.files or []:
            if f.name in ['METADATA','WHEEL','INSTALLER'] and '.dist-info' in f.as_posix():
                p=Path(dist.locate_file(f))
                if p.is_file():manifest[str(p)]=sha(p)
        result[name]=dict(version=dist.version,site_packages=str(base),metadata_SHA=manifest)
    sites=Path(metadata.distribution('pyarrow').locate_file(''))
    patterns=['pyarrow/lib*.pyd','pyarrow/_dataset*.pyd','pyarrow/_parquet*.pyd',
        'pyarrow/arrow*.dll','pyarrow.libs/*.dll','torch/_C*.pyd','torch/lib/c10.dll',
        'torch/lib/libiomp5md.dll','torch/lib/torch_cpu.dll']
    for pattern in patterns:
        for p in sorted(sites.glob(pattern)):
            st=p.stat();entry=dict(path=str(p),bytes=st.st_size,mtime_ns=st.st_mtime_ns)
            if st.st_size<=32*1024*1024:entry['sha256']=sha(p)
            else:entry['hash_not_computed']='size>32MiB; same fixed size policy before and after'
            binaries.append(entry)
    return dict(packages=result,binaries=binaries)

def env_snapshot():return {k:os.environ.get(k) for k in ENV_KEYS}

def classify(rc,timeout,out,err,result,case):
    completed=rc==0 and ('NATIVE_ISOLATION_DONE '+case) in out and isinstance(result,dict) and result.get('passed') is True
    native=any(s in err.lower() for s in ['windows fatal exception','access violation','omp: error'])
    if timeout:status='timeout_terminated'
    elif rc is not None and rc&0xffffffff==0xC0000005:status='native_access_violation_exit'
    elif completed and native:status='completed_with_native_exception_trace'
    elif completed:status='clean_completed'
    elif rc==0:status='zero_exit_protocol_incomplete'
    else:status='other_nonzero_exit'
    return dict(status=status,clean_completed=status=='clean_completed',
        normal_process_completion=completed,native_exception_text=native)

def run_case(case,repeat,gate=True):
    global ACTIVE_CHILD
    key=f'{case}-r{repeat}';directory=OUT/'cases'/key
    base=dict(case=case,repeat=repeat,key=key,sequence=SEQUENCES.get(case,SEQUENCES['I3'] if case=='S1' else SEQUENCES['I6']))
    if not gate:
        row=dict(base,status='skipped_by_clean_dependency_gate',clean_completed=False,executed=False)
        ROWS.append(row);write(OUT/'case-results.json',ROWS);return row
    if local()+PER_CHILD+2*RECOVERY>WORK:
        row=dict(base,status='not_run_budget',clean_completed=False,executed=False)
        ROWS.append(row);write(OUT/'case-results.json',ROWS);return row
    directory.mkdir(parents=True);start=time.perf_counter();child=None;timedout=False;actions=[]
    cmd=[sys.executable,'-u','-B','-X','faulthandler',str(CODE/'probe.py'),case,str(repeat)]
    env=os.environ.copy();env.update(PYTHONFAULTHANDLER='1',PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8')
    write(directory/'launch.json',dict(base,command=cmd,cwd=str(ROOT),environment_whitelist=env_snapshot(),
        maximum_seconds=PER_CHILD,launched_at=utc(),parent_local_seconds=local(),
        environment_policy='inherited unchanged except diagnostic stdout/faulthandler transport',
        DLL_PATH_OMP_KMP_modified=False,real_data_allowed=False,training_allowed=False))
    with (directory/'stdout.log').open('xb',buffering=0) as stdout,(directory/'stderr.log').open('xb',buffering=0) as stderr:
        try:
            child=subprocess.Popen(cmd,cwd=str(ROOT),env=env,stdout=stdout,stderr=stderr,
                stdin=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            ACTIVE_CHILD=child
            while child.poll() is None:
                if time.perf_counter()-start>=PER_CHILD or local()>=WORK:
                    timedout=True;child.terminate();actions.append('terminate_own_child')
                    try:child.wait(timeout=RECOVERY)
                    except subprocess.TimeoutExpired:
                        child.kill();actions.append('kill_own_child');child.wait(timeout=RECOVERY)
                    break
                time.sleep(.05)
        finally:
            if child is not None and child.poll() is None:
                child.kill();actions.append('kill_own_child_on_parent_exception')
                try:child.wait(timeout=RECOVERY)
                except subprocess.TimeoutExpired:
                    write(OUT/'cleanup-unconfirmed.json',dict(pid=child.pid,seconds=local(),
                        state='own_child_reaping_unconfirmed',new_fits=0,real_data_reads=0))
                    raise RuntimeError('Own diagnostic child exit could not be confirmed')
            stdout.flush();os.fsync(stdout.fileno());stderr.flush();os.fsync(stderr.fileno())
            ACTIVE_CHILD=None
    rc=child.returncode;out=(directory/'stdout.log').read_text(encoding='utf-8',errors='replace')
    err=(directory/'stderr.log').read_text(encoding='utf-8',errors='replace')
    result=read(directory/'result.json') if (directory/'result.json').exists() else None
    boundaries=[]
    if (directory/'boundaries.jsonl').exists():
        for line in (directory/'boundaries.jsonl').read_text(encoding='utf-8').splitlines():
            try:boundaries.append(json.loads(line))
            except ValueError:boundaries.append(dict(stage='partial_unparseable_tail'))
    row=dict(base,**classify(rc,timedout,out,err,result,case),executed=True,pid=child.pid,
        raw_returncode=rc,unsigned_exit_hex=hex(rc&0xffffffff),timeout=timedout,
        termination_actions=actions,seconds=time.perf_counter()-start,result=result,
        last_boundary=boundaries[-1] if boundaries else None,
        modules_completed=[v['module'] for v in boundaries if v.get('stage')=='import_completed'],
        last_started_module=next((v['module'] for v in reversed(boundaries) if v.get('stage')=='import_started'),None),
        stderr_bytes=(directory/'stderr.log').stat().st_size,
        stdout_sha256=sha(directory/'stdout.log'),stderr_sha256=sha(directory/'stderr.log'))
    write(directory/'observation.json',row);ROWS.append(row);write(OUT/'case-results.json',ROWS)
    progress('case_completed',case=key,status=row['status'],seconds=row['seconds'],rc=rc)
    return row

def clean(case):return len([r for r in ROWS if r['case']==case and r['clean_completed']])==2

def report(summary,inventory):
    def cell(x):return str(x).replace('|','\\|').replace('\n',' ')
    lines=['# TRC1 原生导入隔离验证详细报告','','日期：2026-10-22。仅环境诊断，无训练、真实流量读取或正式实验。','',
        '## 1 结果摘要','',
        f"12个预登记导入格实际执行 {sum(r.get('executed',False) for r in ROWS if r['case'].startswith('I'))} 项，干净完成 {sum(r['clean_completed'] for r in ROWS if r['case'].startswith('I'))} 项；",
        f"3个条件合成格实际执行 {sum(r.get('executed',False) for r in ROWS if r['case'].startswith('S'))} 项，干净完成 {sum(r['clean_completed'] for r in ROWS if r['case'].startswith('S'))} 项。",
        '“正常退出但带原生异常文本”单列，不当作干净通过；超时被终止也不冒充自发原生崩溃。','',
        '## 2 范围和预算','',
        '原累计保守计入538秒；本验证上限300秒，计算窗口270秒，预留30秒收尾。每子进程最多20秒，必要时仅终止本次明确启动的子进程。',
        '六个预登记导入格各使用两个新进程；不是失败后不断重试。合成步骤只在预登记依赖格两次均干净完成、且预算充足时运行。',
        '继承本次启动父环境，不改变依赖、DLL/PATH、OMP/MKL/KMP值或模型。仅启用无缓冲UTF-8日志和faulthandler。',
        '这些格不是ER1完整重放：不启动其遥测线程或源数据加载，未复刻ER1在Torch导入后才执行OMP/MKL setdefault的步骤。','',
        '## 3 解释器与依赖','',f"解释器：`{sys.executable}`；Python：`{platform.python_version()}`。",'',
        '| 包 | 已安装版本 |','| --- | --- |']
    for name,v in inventory.get('packages',{}).items():lines.append(f"| {name} | {v['version']} |")
    lines+=['','环境、安装元数据及有限二进制哈希见environment-before.json；importlib.metadata只读取安装元数据，不在父进程导入原生包。',
        '各子进程边界记录环境白名单及已导入扩展模块路径。搜索路径与模块路径不是完整DLL实际装载列表，不能直接作为DLL冲突证明。','',
        '## 4 完整固定矩阵','', '| 格 | 导入顺序 |','| --- | --- |']
    for k,v in SEQUENCES.items():lines.append('| '+k+' | '+ ' → '.join(v)+' |')
    lines+=['','| 格 | 次数 | 状态 | 原始退出码 | 十六进制 | 秒 | 最后开始的模块 |', '| --- | --- | --- | --- | --- | --- | --- |']
    for r in ROWS:lines.append('| '+' | '.join(cell(x) for x in [r['case'],r['repeat'],r['status'],r.get('raw_returncode','—'),r.get('unsigned_exit_hex','—'),round(r.get('seconds',0),4),r.get('last_started_module','—')])+' |')
    lines+=['','## 5 合成 I/O 与 CUDA 条件检查','',
        'S1采用I3顺序，仅在I3两次干净完成后测试。S2采用I6顺序，要求I6两次干净完成且S1干净通过。S3同样采用I6顺序，要求Torch两次干净完成且S2干净通过。',
        '合成表仅8行、4个META字段，全部为新造字符串；验证完整8行读回和固定content过滤后4行的精确内容。',
        'S3至多一次16×8与8×6的CUDA float64矩阵乘法，对照独立整数求和，误差门1e-10；随后再次检查同样的合成Parquet。不构造模型、不反传、不调用优化器。',
        'S3不是ER1首次在CUDA后延迟导入_dataset的完全重放，因为I6已提前加载dataset；即使通过也只支持该已加载路径的有限算术/I/O组合。','',
        '## 6 关键观察和解释边界','']
    for case in SEQUENCES:
        group=[r for r in ROWS if r['case']==case]
        lines.append(f"- {case}："+'；'.join(r['status'] for r in group)+'。')
    lines+=['',
        '两次干净完成只说明这两次未复现，不能排除间歇性问题；若不同顺序结果不同，只支持顺序敏感候选，不足以认定某个DLL冲突。',
        '原生崩溃的最终栈位置和完整stderr保留于cases目录；先出现异常文本但之后继续的进程，不会仅凭文本被记成实际崩溃。',
        '这些技术重复不是独立环境样本，不报告显著性或把通过比例解释为可靠性概率。任何合成检查通过都不能代替TRC1 P0/P1或原LR数值验收。','',
        '## 7 完整性和后续','',
        f"旧停止和代码核验：{summary.get('preservation_passed')}；依赖元数据及二进制快照未变：{summary.get('dependency_snapshot_unchanged')}。", 
        '本次未恢复TRC1、未读取真实数据或历史H/U数值、未拟合模型，也未更改Pytorch312依赖版本。',
        '若有干净完成顺序，只可登记为下一步有界恢复验证的候选，不自动更换正式加载策略。依赖、DLL搜索策略或读取架构的修改须另行确认。',
        '原run-01及ER1停止记录、缺口和旧业务结果均保留；本诊断不能为旧运行补定根因。','',
        '## 8 计时和文件','',f"报告生成前本轮实际时钟：{local():.6f}秒；最终账本以budget-accounting.json和completion.json为准，父子耗时不重复相加。", 
        '本次最多新增300秒，因此累计最多838秒；不能从导入耗时推算完整训练矩阵预算。',
        f"运行目录：`{rel(OUT)}`；代码：`{rel(CODE)}`。", 
        '逐格launch/observation、两路日志、边界记录、版本与哈希、跳过原因及最终封存均在新目录，未覆盖旧文件。','']
    DOC.parent.mkdir(parents=True,exist_ok=True);assert not DOC.exists(),'Preserve prior report'
    DOC.write_text('\n'.join(lines),encoding='utf-8')
    return dict(path=rel(DOC),sha256=sha(DOC))

def main():
    assert not OUT.exists(),'Preserve earlier diagnostics; no automatic restart'
    OUT.mkdir(parents=True)
    def watchdog():
        # Independent of all native probes. At298s retain a finite parent tail;
        # native subprocesses cannot outlive this supervisor's hard window.
        if WATCHDOG_DONE.wait(max(0.,298.-local())):return
        child=ACTIVE_CHILD;actions=[]
        try:
            if child is not None and child.poll() is None:
                child.kill();actions.append(dict(action='kill_own_child_at_hard_deadline',pid=child.pid))
                child.wait(timeout=.5)
            write(OUT/'watchdog-stop.json',dict(state='hard_local_budget_stop',seconds=local(),
                cap=CAP,cumulative_activity_seconds=PRIOR+local(),actions=actions,
                new_fits=0,real_data_reads=0,full_experiment_started=False))
        finally:os._exit(124)
    threading.Thread(target=watchdog,name='native-isolation-hard-deadline',daemon=True).start()
    inventory={};err=None;summary={};before_preservation={};code_hashes={}
    try:
        prior=read(PRIOR_FILE)
        assert prior['conservative_cumulative_charge_seconds']==PRIOR and prior['pilot_cumulative_cap_seconds']==1800
        assert Path(sys.executable).resolve()==Path('D:/Tools/Anaconda/envs/Pytorch312/python.exe').resolve()
        code_hashes={rel(p):sha(p) for p in CODE.glob('*.py')}
        write(OUT/'contract.json',dict(version='TRC1-native-import-isolation-v1',prior_seconds=PRIOR,
            local_cap_seconds=CAP,pilot_cap_seconds=1800,work_deadline=WORK,per_child_max=PER_CHILD,
            repeats=2,import_sequences=SEQUENCES,real_data_allowed=False,training_allowed=False,
            full_experiment_allowed=False,dependency_mutations_allowed=False,code_SHA=code_hashes,
            conditional_synthetics={'S1':'clean(I3)','S2':'clean(I6) and clean(S1)','S3':'clean(I4) and clean(S2)'},
            environment_inheritance='unchanged except stdout encoding/unbuffered and faulthandler',
            all_failures_and_skips_retained=True))
        before_preservation=preservation();inventory=packages()
        write(OUT/'environment-before.json',dict(inventory,python=sys.executable,version=sys.version,
            prefix=sys.prefix,base_prefix=sys.base_prefix,architecture=platform.architecture(),
            environment=env_snapshot(),native_packages_imported_by_supervisor=False))
        progress('D0_verified',package_versions={k:v['version'] for k,v in inventory['packages'].items()})
        for repeat in [1,2]:
            for case in SEQUENCES:run_case(case,repeat)
        s1=run_case('S1',1,gate=clean('I3'))
        s2=run_case('S2',1,gate=clean('I6') and s1['clean_completed'])
        run_case('S3',1,gate=clean('I4') and s2['clean_completed'])
    except BaseException as exc:
        err=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        write(OUT/'parent-error.json',err);print(err['traceback'],flush=True)
    finally:
        try:
            after=packages();write(OUT/'environment-after.json',after)
            unchanged=after==inventory
            preserved=preservation()==before_preservation
            code_unchanged=all(sha(ROOT/p)==h for p,h in code_hashes.items())
            summary=dict(diagnostic_execution_completed=err is None,error=err,
                preservation_passed=preserved,dependency_snapshot_unchanged=unchanged,
                new_code_unchanged=code_unchanged,case_results=ROWS,
                native_children_reaped=ACTIVE_CHILD is None or ACTIVE_CHILD.poll() is not None,
                new_fits=0,real_data_reads=0,full_experiment_started=False,
                TRC1_engineering_pilot_passed=False)
            reference=report(summary,inventory)
            write(OUT/'summary.json',dict(summary,report=reference))
            # Case logs are closed and no native children remain before sealing.
            files=[p for p in OUT.rglob('*') if p.is_file() and p.name not in
                ['seal.json','completion.json','budget-accounting.json','cost-ledger.json','progress.json']]
            write(OUT/'seal.json',dict(evidence_sealed=True,files={rel(p):sha(p) for p in files},report=reference))
            used=local();charged=math.ceil(PRIOR+used+1.)
            budget=dict(prior_charge_seconds=PRIOR,diagnostic_activity_seconds=used,
                final_tail_reserve_seconds=1.,conservative_cumulative_charge_seconds=charged,
                remaining_pilot_seconds=1800-charged,local_cap_seconds=CAP,pilot_cap_seconds=1800,
                measured_local_cap_overrun_seconds=max(used-CAP,0),budget_reset=False,
                full_budget_authorized=False,full_experiment_started=False)
            write(OUT/'budget-accounting.json',budget)
            write(OUT/'completion.json',dict(summary,report=reference,
                native_diagnostic_completed=err is None and preserved and unchanged and code_unchanged and local()<=CAP,
                budget_within_cap=local()<=CAP,
                import_rows_executed=sum(r.get('executed',False) for r in ROWS if r['case'].startswith('I')),
                import_rows_clean=sum(r['clean_completed'] for r in ROWS if r['case'].startswith('I')),
                synthetic_rows_executed=sum(r.get('executed',False) for r in ROWS if r['case'].startswith('S')),
                all_imports_clean=all(clean(k) for k in SEQUENCES),
                diagnostic_seconds=local(),budget=budget))
            progress('native_isolation_closed',report=reference,all_imports_clean=all(clean(k) for k in SEQUENCES))
        except BaseException as exc:
            write(OUT/'closeout-error.json',dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
            print(traceback.format_exc(),flush=True)
            return 2
        finally:WATCHDOG_DONE.set()
    return 0 if err is None else 2

if __name__=='__main__':sys.exit(main())
