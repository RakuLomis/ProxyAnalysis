"""Metered, finite full recovery coordinator, independent of the CUDA worker."""
import time
BOOT=time.perf_counter()
import sys
sys.dont_write_bytecode=True
import os
import json
import uuid
import queue
import signal
import threading
import subprocess
import traceback
from pathlib import Path
from audit import Journal,write_json,sha,verify_prefix,ReceiptVerifier,run_incremental_test

ROOT=Path(__file__).resolve().parents[2]
CODE=Path(__file__).resolve().parent
OUT=ROOT/'outputs/c-mean-task-alignment-20261020/full-rr2-r1-01'
DOC=ROOT/'docs/c-mean-task-alignment/full-rr2/engineering-r1'
PRIOR=5368.315561366355
CAP=37800.
GATE=30240.
RESERVE=300.
RUN_ID=uuid.uuid4().hex
FLAGS=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'CREATE_NEW_PROCESS_GROUP',0)

def age():return time.perf_counter()-BOOT
def activity():return PRIOR+age()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def require(ok,message):
    if not ok:raise RuntimeError(message)

class Supervisor:
    def __init__(self):
        require(not (OUT/'cost-ledger.json').exists(),'Existing full recovery must be preserved; no implicit restart')
        self.journal=Journal(OUT/'audits',RUN_ID)
        self.receipt_verifier=ReceiptVerifier(self.journal.path,RUN_ID)
        self.worker=None;self.messages=queue.Queue();self.worker_done=False
        self.failure=None;self.stop_reason=None;self.state='registering';self.phase='R0_recovery'
        self.events=[];self.last_heartbeat=0.;self.audit_events=0;self.receipts=[]
        self.started_scopes=set();self.known_complete=set();self.report_done=False
        self.task_ids=[];self.tasks={};self.allowed_hashes={}
        self.checkpoint('coordinator_start')
        write_json(OUT/'control/coordinator.json',dict(run_id=RUN_ID,pid=os.getpid(),
            parent_start_monotonic=BOOT,full_cap_seconds=CAP,forecast_gate_seconds=GATE,
            stop_request_path=str(OUT/'control/stop-request.json'),
            terminal_control_group_isolated=True,cooperative_stop='registered guard/role/wave boundaries'))
        signal.signal(signal.SIGINT,lambda *_:self.request_stop('coordinator_signal'))
        signal.signal(signal.SIGTERM,lambda *_:self.request_stop('coordinator_signal'))

    def checkpoint(self,name):
        now=age()
        self.events.append(dict(stage=name,new_activity_seconds=now,unix=time.time()))
        # Bound ledger growth without dropping the durable journal prefix.
        self.events=self.events[-1000:]
        write_json(OUT/'cost-ledger.json',dict(run_id=RUN_ID,coordinator_pid=os.getpid(),
            state=self.state,stage=self.phase,parent_activity_seconds=PRIOR,
            continuation_seconds=now,activity_seconds=PRIOR+now,
            inherited_pilot_seconds=5349.800721466396,pilot_clock_running=False,
            full_cap_seconds=CAP,conservative_gate_seconds=GATE,closeout_reserve_seconds=RESERVE,
            complete_scopes=len(self.known_complete),new_scopes_started=len(self.started_scopes),
            accounting='Single live parent monotonic interval; imports, child, CUDA, audits, scoring and report included',
            final_write_tail_not_exact_exit=True,events=self.events,last_unix=time.time()))
        write_json(OUT/'coordinator-state.json',dict(run_id=RUN_ID,pid=os.getpid(),
            state=self.state,stage=self.phase,activity_seconds=activity(),complete_scopes=len(self.known_complete),
            stop_reason=self.stop_reason,failure=self.failure))
        self.last_heartbeat=age()

    def request_stop(self,reason):
        if self.stop_reason is not None:return
        self.stop_reason=str(reason);self.state='stop_requested'
        request=dict(run_id=RUN_ID,request_id=uuid.uuid4().hex,reason=self.stop_reason,unix=time.time())
        write_json(OUT/'control/stop-request.json',request)
        self.journal.append(dict(type='cooperative_stop_request',request=request,activity_seconds=activity()))
        self.checkpoint('cooperative_stop_request')

    def check_control(self):
        p=OUT/'control/stop-request.json'
        if p.exists() and self.stop_reason is None:
            req=read(p)
            require(req.get('run_id')==RUN_ID and isinstance(req.get('request_id'),str)
                and isinstance(req.get('reason'),str),'Invalid control request; stop integrity failure')
            self.stop_reason=req['reason'];self.state='stop_requested'
            self.journal.append(dict(type='external_cooperative_stop_request',request=req))
        if activity()>=CAP-600:self.request_stop('Cumulative cap: reserve safe stop and finalization')
        if age()-self.last_heartbeat>=5:self.checkpoint('heartbeat')

    def roots_and_hashes(self):
        base=ROOT/'outputs/c-mean-task-alignment-20261020/run-01'
        self.allowed_hashes.update(read(base/'manifests/frozen-asset-index.json')['files'])
        for p in (base/'manifests').glob('engineering-assets-supplement*.json'):
            self.allowed_hashes.update(read(p)['files'])
        self.allowed_hashes.update(read(OUT/'manifests/parent-stops-preserved.json')['files'])
        self.allowed_hashes.update(read(OUT/'manifests/execution-code.json')['files'])
        # The original scientific contract already required this exact plan.
        # Repair only the parent audit index omission; grant no new capability.
        plan='plan/CMA1-C-content-out-task-mean-alignment-implementation-plan-20261020.md'
        scientific_contract=read(base/'manifests/contract.json')
        expected=scientific_contract['plan_sha256']
        actual=sha(ROOT/plan)
        require(actual==expected,'Original scientific plan SHA changed; no authorization repair allowed')
        require(plan not in self.allowed_hashes or self.allowed_hashes[plan]==expected,
                'Scientific plan conflicts with an existing frozen authorization')
        self.allowed_hashes[plan]=expected
        write_json(OUT/'engineering/scientific-plan-authorization.json',dict(
            passed=True,path=plan,sha256=expected,verified_actual_sha256=actual,
            source_contract=str((base/'manifests/contract.json').relative_to(ROOT)).replace('\\','/'),
            source_field='plan_sha256',fixed_only='parent_authorization_index_omission',
            original_permission_not_new_permission=True,
            unknown_paths_and_SHA_conflicts_remain_rejected=True))
        self.out_prefix=OUT.relative_to(ROOT).as_posix()+'/'
        self.package_prefix='outputs/context-conditional-channel-20261019/run-01/packages/'

    def validate_observed(self,observed):
        for event in observed.get('events',[]):
            path=event['path'];name=path.rsplit('/',1)[-1]
            require(not name.startswith('H-pre') and not path.startswith('Datasets/'),
                    'Forbidden H-pre/native numeric API read')
            if name=='H-post.parquet':
                require(self.sealed('manifests/all-models-seal.json') and self.sealed('source/scores/complete.json'),
                        'H-post before complete model/source diagnostic barriers')
                require(event['purpose']=='H-query','H-post purpose mismatch')
            elif name=='H-label.parquet':
                require(self.sealed('outer/predictions/complete.json') and event['purpose']=='H-score',
                        'H labels before global prediction seal')
            elif name.startswith('source-query-'):
                marker='source/predictions/complete.json' if name=='source-query-label.parquet' else 'manifests/all-models-seal.json'
                require(self.sealed(marker),'Source diagnostic query before global phase barrier')
            if path.startswith(self.package_prefix) and name in {'C-paired.parquet','C-group-pre.parquet','C-group-post.parquet'}:
                rid=path[len(self.package_prefix):].rsplit('/',1)[0]
                require(rid in self.tasks,'C API role not registered')
                role=self.tasks[rid]
                import hashlib
                tokens={hashlib.sha256(('pq-content:'+v).encode()).hexdigest() for v in role['C_contents']}
                filt=event.get('filters')
                require(filt and len(filt)==1 and filt[0][:2]==['content_token','in'] and
                    set(filt[0][2])<=tokens and event.get('filtered_before_numeric') is True,
                    'C column/filter capability changed before numeric read')
                cols=event.get('columns') or []
                purpose=event['purpose']
                if purpose in {'C-oof-target-P','C-oof-target-G','RR1-legacy-comparison-target'}:
                    require(set(filt[0][2])==tokens and not any(v.startswith('pre_') for v in cols),
                            'C correction target accessed pre or incomplete C target set')
                    expected='C-paired.parquet' if purpose=='C-oof-target-P' else 'C-group-post.parquet'
                    require(name==expected and purpose!='RR1-legacy-comparison-target',
                            'Production target bypassed repaired anonymous capability')
                elif 'held-pre' in purpose:
                    require(name!='C-group-post.parquet' and not any(v.startswith('post_') for v in cols),
                            'Held generation accessed held post')
                if purpose.endswith('-G'):require(name!='C-paired.parquet','Group generator accessed paired C')
        for path,h in observed.get('newly_authorized_files',{}).items():
            require(not path.startswith('Datasets/') and not path.rsplit('/',1)[-1].startswith('H-pre'),
                    'Forbidden authorization path')
            if path.startswith(self.out_prefix):continue
            require(self.allowed_hashes.get(path)==h,'Authorization hash outside frozen sources: '+path)

    def sealed(self,relative):
        path=OUT/relative
        return path.exists() and read(path).get('passed') is True

    def completed(self):
        result=set()
        for rid in self.task_ids:
            r=self.tasks[rid]
            marker=OUT/'models'/r['kind']/rid/'complete.json'
            if marker.exists():
                m=read(marker)
                require(m.get('passed') is True and m.get('role_id')==rid and m.get('endpoints')==3,
                        'Unaccepted/changed task marker')
                result.add(rid)
        self.known_complete=result
        return result

    def rolling_forecast(self):
        done=self.completed()
        pending=[self.tasks[rid] for rid in self.task_ids if rid not in done]
        ns=sum(r['kind']=='source' for r in pending);no=sum(r['kind']=='outer' for r in pending)
        D=1.5*(ns*70.74064040000667+no*96.2090113000013)
        reserve=1800+.25*D
        estimate=activity()+D+reserve
        value=dict(passed=estimate<=GATE,activity_seconds=activity(),pending_source=ns,pending_outer=no,
            completed_scopes=len(done),D_seconds=D,reserve_seconds=reserve,
            conservative_total_seconds=estimate,conservative_total_hours=estimate/3600,
            conservative_gate_seconds=GATE,full_cap_seconds=CAP,
            model_or_reserve_formula_changed=False,all_runtime_components_measured=False)
        write_json(OUT/'budget/rolling-estimate.json',value)
        if not value['passed']:self.request_stop('Rolling registered conservative forecast exceeds approved8.4h')
        return value

    def spawn(self):
        env=dict(os.environ,CMA1_FULL_PARENT_START=str(BOOT),CMA1_FULL_RUN_ID=RUN_ID,
                 PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8')
        (OUT/'logs').mkdir(exist_ok=True)
        self.errfile=(OUT/'logs/worker.stderr.log').open('w',encoding='utf-8')
        self.worker=subprocess.Popen([sys.executable,'-B',str(CODE/'worker.py')],cwd=ROOT,env=env,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.errfile,text=True,
            encoding='utf-8',bufsize=1,creationflags=FLAGS)
        write_json(OUT/'control/worker.json',dict(run_id=RUN_ID,pid=self.worker.pid,
            worker_lifetime='single CUDA process for full authorized recovery',new_process_group=True))
        def consume():
            try:
                for line in self.worker.stdout:
                    try:self.messages.put(json.loads(line))
                    except Exception:self.messages.put(dict(type='invalid_ipc',line=line[:1000]))
            finally:self.messages.put(dict(type='eof'))
        threading.Thread(target=consume,daemon=True).start()

    def reply(self,value):
        self.worker.stdin.write(json.dumps(value,ensure_ascii=False,allow_nan=False)+'\n')
        self.worker.stdin.flush()

    def handle(self,msg):
        typ=msg['type']
        if typ=='eof':return None
        if typ not in {'engineering_complete','progress','worker_done','worker_error','worker_stopped'}:
            raise RuntimeError('Unknown/malformed worker IPC: '+str(msg)[:200])
        observed=msg.get('observed',{})
        try:
            self.validate_observed(observed)
        except BaseException as exc:
            # A rejected observation is not an accepted API audit, but its
            # snapshot must survive the fail-closed stop for diagnosis.
            rejected=OUT/'audits/rejected-observations'/(str(time.time_ns())+'.json')
            payload=dict(accepted=False,rejection_type=type(exc).__name__,
                reason=str(exc),activity_seconds=activity(),message=msg,
                observed=observed,cumulative_snapshot=msg.get('cumulative_snapshot',False))
            write_json(rejected,payload)
            self.journal.append(dict(type='rejected_observation',accepted=False,
                reason=str(exc),message=msg,observed=observed,
                persisted_path=rejected.relative_to(ROOT).as_posix(),
                persisted_sha256=sha(rejected),activity_seconds=activity()))
            raise
        receipt=self.journal.append(dict(**msg,activity_seconds=activity(),
            cumulative_snapshot=msg.get('cumulative_snapshot',False)))
        require(self.receipt_verifier.verify(receipt),'Current journal receipt invalid')
        self.audit_events+=1
        self.receipts.append(dict(type=typ,phase=msg.get('name'),event_id=receipt['event_id'],
            entry_hash=receipt['entry_hash'],byte_end=receipt['byte_end']))
        write_json(OUT/'audits/receipts.json',dict(run_id=RUN_ID,entries=self.receipts,
            count=len(self.receipts),historical_access_audit_complete=False))
        if typ=='engineering_complete':
            import recovery
            require(not (OUT/'pilot/promotion.json').exists(),'Duplicate recovery engineering promotion')
            gate=recovery.promotion(ROOT,OUT,age())
            self.phase='full_training' if gate['passed'] else 'forecast_gate_stop'
            self.state='running' if gate['passed'] else 'stopped'
            self.checkpoint('new_budget_promotion')
            if not gate['passed']:self.stop_reason='recovery_forecast_gate_not_met'
            return dict(receipt=receipt,**{'continue':gate['passed']})
        if typ=='progress':
            self.phase=msg['name'];fields=msg['fields']
            if self.phase=='CMA1_task_C_oof':
                rid=fields['role_id'];require(rid in self.tasks,'Task not in registered full scope')
                require(rid not in self.known_complete,'Reused/completed role unexpectedly retrained')
                bound=106.110960600010 if self.tasks[rid]['kind']=='source' else 144.313516950002
                if activity()+bound+RESERVE>=CAP:self.request_stop('Insufficient whole-role and finalization budget')
                else:self.started_scopes.add(rid)
            if self.phase in {'CMA1_LR_wave_complete','P3_complete_training_complete'}:
                self.rolling_forecast()
            self.checkpoint('worker_safe_boundary')
            return dict(receipt=receipt,reason=self.stop_reason,**{'continue':self.stop_reason is None})
        if typ=='worker_done':
            require(msg['completion'].get('passed') is True and self.sealed('outer/scores/complete.json')
                and self.sealed('source/scores/complete.json'),'Worker completion without full scores')
            self.worker_done=True;self.state='closing';return dict(receipt=receipt,**{'continue':False})
        if typ=='worker_error':
            self.failure=msg.get('error_type','WorkerError')+': '+msg.get('reason','unknown')
            self.state='stopped';return dict(receipt=receipt,**{'continue':False})
        self.stop_reason=msg.get('reason','worker_safe_stop');self.state='stopped'
        return dict(receipt=receipt,**{'continue':False})

    def execute(self):
        import recovery
        reg=recovery.register(ROOT,OUT,DOC,RUN_ID)
        self.task_ids=[r['id'] for r in reg['tasks']];self.tasks={r['id']:r for r in reg['tasks']}
        self.roots_and_hashes()
        require(run_incremental_test(OUT,RUN_ID)['passed'],'Incremental audit engineering failed')
        self.journal.append(dict(type='recovery_registered',scopes=180,reused_candidate_scopes=24,
            full_cap_seconds=CAP,forecast_gate_seconds=GATE,activity_seconds=activity()))
        reused=recovery.reuse(ROOT,OUT)
        self.completed();require(len(self.known_complete)==24 and reused['endpoint_count']==72,
                                 'Reused endpoint/task coverage incomplete')
        self.phase='engineering_startup';self.checkpoint('reuse72_verified')
        # A metadata-first bound is not a substitute for the post-CUDA gate.
        if activity()+recovery.REMAINING_SECONDS>GATE:
            self.stop_reason='Startup registration cost exhausted conservative forecast margin'
            write_json(OUT/'failures/recovery-registration-forecast.json',dict(
                reason=self.stop_reason,activity_seconds=activity(),full_experiment_started=False))
            return
        self.spawn()
        while True:
            self.check_control()
            # Full scopes/LR can exceed30s. Isolation is reserved for the real
            # cumulative deadline, not an IT1 short-sequence grace timeout.
            if activity()>=CAP-180 and self.worker.poll() is None:
                self.request_stop('Hard budget safety isolation with180s closeout reserve')
                self.worker.terminate();self.failure='Hard budget isolation; current uncommitted work uncertain'
                self.journal.append(dict(type='worker_deadline_isolation',activity_seconds=activity(),
                    current_scope_unknown=True));break
            try:msg=self.messages.get(timeout=.25)
            except queue.Empty:
                if self.worker.poll() is not None:break
                continue
            answer=self.handle(msg)
            if answer is not None:self.reply(answer)
            if msg['type']=='eof':break
        self.worker.wait(timeout=10)
        if not self.worker_done and self.failure is None and self.stop_reason is None:
            self.failure='Unexpected worker exit without a qualified completion or safe stop'
        self.checkpoint('worker_exit')

    def finalize(self):
        self.phase='finalizing';self.state='closing';self.checkpoint('closeout_start')
        if self.worker is not None and self.worker.poll() is None:
            self.worker.terminate()
            try:self.worker.wait(timeout=10)
            except subprocess.TimeoutExpired:self.worker.kill();self.worker.wait(timeout=3)
        if self.worker is not None:self.errfile.close()
        preservation=OUT/'manifests/parent-stops-preserved.json'
        if preservation.exists():
            # Metadata/code only, not another scan of inherited traffic/model
            # payloads. Historical gaps are retained even if hashes agree.
            for path,h in read(preservation).get('verified_metadata_files',{}).items():
                require(sha(ROOT/path)==h,'Preserved old metadata/code changed: '+path)
        code_index=OUT/'manifests/execution-code.json'
        if code_index.exists():
            for path,h in read(code_index)['files'].items():
                require(sha(ROOT/path)==h,'Recovery source changed after execution seal: '+path)
        prefix=verify_prefix(OUT/'audits/journal.jsonl',RUN_ID)
        good=self.worker_done and self.failure is None and self.stop_reason is None and prefix['complete'] and activity()<CAP
        self.state='complete' if good else 'stopped'
        self.completed()
        # A bounded metadata-only closeout exists even if the scientific worker
        # could not render its old full report. It never reads H labels itself.
        contract=OUT/'manifests/recovery-contract.json'
        budget=read(OUT/'budget/recovery-estimate.json') if (OUT/'budget/recovery-estimate.json').exists() else {}
        DOC.mkdir(parents=True,exist_ok=True)
        text=['# CMA1完整恢复执行状态','',f'状态：`{self.state}`。',
            f'已封存作用域：{len(self.known_complete)}/180；原72个LR单独登记复用。',
            f'最新累计活动观测：{activity():.6f}秒（{activity()/3600:.6f}小时）。',
            f'硬上限：10.5小时；启动保守预计门：8.4小时。',
            f'启动预计：{budget.get("conservative_total_hours","未通过准入")}小时。',
            f'停止原因：{self.stop_reason or self.failure or "无"}。','',
            '模型、损失、数据权限、数值验收与统计门保持不变。原停止与旧16项访问日志缺口保留；新API日志不是OS级全访问证明。',
            '所有作用域封存之前不执行源query/H；所有预测封存之前不读相应标签。停止时不制造缺失业务分数。','',
            '[科学结果报告（若已生成）](complete-report-20261020.md)。',
            '最终活动以cost-ledger.json与finalization.json为准；本文为写入时快照，不是精确退出时间。','']
        tmp=DOC/'recovery-state-20261021.md.tmp';target=DOC/'recovery-state-20261021.md'
        with tmp.open('w',encoding='utf-8') as stream:
            stream.write('\n'.join(text));stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,target)
        self.report_done=True
        self.journal.append(dict(type='coordinator_closeout',state=self.state,failure=self.failure,
            stop_reason=self.stop_reason,complete_scopes=len(self.known_complete),
            activity_seconds=activity(),historical_access_audit_complete=False))
        self.phase='complete' if good else 'stopped';self.checkpoint('final_ledger_observation')
        observed=activity()
        write_json(OUT/'finalization.json',dict(run_id=RUN_ID,state=self.state,
            complete=good,activity_seconds=observed,continuation_seconds=age(),
            full_cap_seconds=CAP,within_cap=observed<CAP,completed_scopes=len(self.known_complete),
            failure=self.failure,stop_reason=self.stop_reason,journal_entries=prefix['count']+1,
            historical_access_audit_complete=False,old_stops_preserved=True,
            final_tail='This atomic receipt write and process teardown follow the stated observation; not exact exit time'))
        self.checkpoint('after_finalization_write')
        if activity()>=CAP:
            self.state='stopped';self.failure='Finalization activity crossed cumulative cap'
            write_json(OUT/'failures/finalization-budget.json',dict(reason=self.failure,activity_seconds=activity()))
            old=read(OUT/'finalization.json')
            old.update(state='stopped',complete=False,within_cap=False,
                activity_seconds=activity(),failure=self.failure,
                previous_observation_preserved_in_journal=True)
            write_json(OUT/'finalization.json',old)
            self.checkpoint('finalization_cap_exceeded')
        print(json.dumps(dict(state=self.state,activity_seconds=activity(),
            scopes=len(self.known_complete),stop_reason=self.stop_reason,failure=self.failure),ensure_ascii=False),flush=True)

if __name__=='__main__':
    supervisor=None
    try:
        supervisor=Supervisor();supervisor.execute()
    except BaseException as exc:
        traceback.print_exc()
        if supervisor is not None:
            supervisor.failure=type(exc).__name__+': '+str(exc)
            write_json(OUT/'failures/coordinator.json',dict(reason=supervisor.failure,
                traceback=traceback.format_exc(),activity_seconds=activity(),automatic_retry=False))
    finally:
        if supervisor is not None:
            try:supervisor.finalize()
            except BaseException as exc:
                traceback.print_exc();supervisor.state='stopped';supervisor.phase='closeout_failed'
                write_json(OUT/'failures/closeout.json',dict(reason=str(exc),activity_seconds=activity(),
                    committed_prefix_preserved=True,automatic_retry=False))
                supervisor.checkpoint('closeout_failed')
