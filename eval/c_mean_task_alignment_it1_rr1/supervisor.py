"""Finite, detached IT1-RR1 coordinator. No full-run command is provided."""
import time
BOOT=time.perf_counter()
import sys
sys.dont_write_bytecode=True
import os
import json
from pathlib import Path
import subprocess
import threading
import queue
import traceback
import uuid
import hashlib
import signal
from audit import Journal,write_json,sha,validate_receipt,verify_prefix
from control import decision,validate_stop_request

ROOT=Path(__file__).resolve().parents[2]
CODE=Path(__file__).resolve().parent
RUN_NAME=os.environ.get('IT1_RR1_OUTPUT_NAME','it1-rr1-01')
assert RUN_NAME in {'it1-rr1-01','it1-rr1-02','it1-rr1-03','it1-rr1-04','it1-rr1-05'}
OUT=ROOT/'outputs/c-mean-task-alignment-20261020'/RUN_NAME
DOC=ROOT/'docs/c-mean-task-alignment/rr1/it1/recovery-rr1'
if RUN_NAME!='it1-rr1-01': DOC=DOC/('attempt-'+RUN_NAME[-2:])
PARENT_ACTIVITY=4651.995934466395
PARENT_PILOT=4651.995936966414
RUN_ID=uuid.uuid4().hex
LAUNCH_OVERHEAD=float(os.environ.get('IT1_RR1_LAUNCH_OVERHEAD_SECONDS','0'))
BOOT-=LAUNCH_OVERHEAD
FLAGS=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'CREATE_NEW_PROCESS_GROUP',0)

def age(): return time.perf_counter()-BOOT
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def require(value,message):
    if not value: raise RuntimeError(message)
def key(value): return hashlib.sha256(value.encode()).hexdigest()[:24]

class Supervisor:
    def __init__(self):
        require(not (OUT/'cost-ledger.json').exists(),'Single execution only; existing run preserved')
        OUT.mkdir(parents=True,exist_ok=True)
        self.journal=Journal(OUT/'audits',RUN_ID)
        self.events=[];self.completed=[];self.sequence_receipts=[];self.sequences={}
        self.intents={};self.setups={};self.stop=False;self.stop_since=None
        self.worker=None;self.messages=queue.Queue();self.phase='R0_registration'
        self.worker_done=False;self.failure=None;self.report_done=False
        self.inflight=None;self.last_heartbeat=0;self.state='running'
        self.checkpoint('coordinator_start')
        write_json(OUT/'control/coordinator.json',dict(run_id=RUN_ID,pid=os.getpid(),
            stop_request_path=str(OUT/'control/stop-request.json'),
            detached_terminal_control_group=True,started_unix=time.time(),
            parent_start_monotonic=BOOT,full_experiment_allowed=False))
        signal.signal(signal.SIGINT,lambda *_:self.request_stop('coordinator_signal'))
        signal.signal(signal.SIGTERM,lambda *_:self.request_stop('coordinator_signal'))

    def checkpoint(self,stage):
        now=age()
        self.events.append(dict(stage=stage,rr1_activity_seconds=now,unix=time.time()))
        write_json(OUT/'cost-ledger.json',dict(run_id=RUN_ID,coordinator_pid=os.getpid(),
            state=self.state,stage=self.phase,parent_activity_seconds=PARENT_ACTIVITY,
            parent_pilot_seconds=PARENT_PILOT,rr1_activity_seconds=now,
            activity_seconds=PARENT_ACTIVITY+now,pilot_seconds=PARENT_PILOT+now,
            activity_cap_seconds=900,pilot_cap_seconds=5700,full_cap_seconds=28800,
            conservative_gate_seconds=23040,completed_new_scopes=len(self.completed),
            accounting='One live parent monotonic interval, no parent/child double charging',
            prior_launcher_tool_window_seconds_charged=LAUNCH_OVERHEAD,
            snapshot_unix=time.time(),snapshot_precedes_last_commit=True,
            events=self.events))
        write_json(OUT/'progress.json',dict(run_id=RUN_ID,pid=os.getpid(),stage=self.phase,
            state=self.state,rr1_activity_seconds=age(),completed_scopes=len(self.completed),
            inflight_sequence=self.inflight,stop_requested=self.stop,full_restart_allowed=False))
        self.last_heartbeat=age()

    def stage(self,name,**meta):
        self.phase=name
        write_json(OUT/'stages'/(name+'.json'),dict(passed=True,seconds=age(),**meta))
        self.checkpoint(name)

    def request_stop(self,reason):
        if not self.stop:
            self.stop=True;self.stop_since=age();self.state='stop_requested'
            self.journal.append(dict(type='cooperative_stop_requested',reason=reason,age=age()))
            self.checkpoint('cooperative_stop_requested')

    def control_poll(self):
        p=OUT/'control/stop-request.json'
        if p.exists() and not self.stop:
            req=read(p)
            require(validate_stop_request(req,RUN_ID),'Invalid/mismatched stop request; fail closed')
            self.request_stop(req['reason'])
        if age()>=780:self.request_stop('soft780s_budget_boundary')
        if age()-self.last_heartbeat>=5:self.checkpoint('heartbeat')

    def reply(self,value):
        self.worker.stdin.write(json.dumps(value,ensure_ascii=False,allow_nan=False)+'\n')
        self.worker.stdin.flush()

    def spawn(self):
        env=dict(os.environ,IT1_RR1_PARENT_START=str(BOOT),IT1_RR1_RUN_ID=RUN_ID,
                 PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1')
        (OUT/'logs').mkdir(exist_ok=True)
        self.errfile=(OUT/'logs/worker.stderr.log').open('w',encoding='utf-8')
        self.worker=subprocess.Popen([sys.executable,'-B',str(CODE/'worker.py')],cwd=ROOT,
            env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.errfile,
            text=True,encoding='utf-8',bufsize=1,creationflags=FLAGS)
        write_json(OUT/'control/worker.json',dict(run_id=RUN_ID,pid=self.worker.pid,
            lifetime='one process for eight scopes',new_process_group=True))
        def consume():
            try:
                for line in self.worker.stdout:
                    try:self.messages.put(json.loads(line))
                    except Exception:self.messages.put(dict(type='invalid_ipc',line=line[:1000]))
            finally:self.messages.put(dict(type='eof'))
        threading.Thread(target=consume,daemon=True).start()

    def validate_observed(self,observed,role_id=None,intent=None):
        require(isinstance(observed,dict),'Missing actual observed event delta')
        for e in observed.get('events',[]):
            path=e['path'];name=Path(path).name
            require(not name.startswith(('H-','source-query-')),'Forbidden H/query API read')
            require(not any(v.startswith('pre_') for v in e.get('columns') or []),
                    'Timing target requested pre values')
            if name in {'C-paired.parquet','C-group-post.parquet'}:
                require(role_id is not None and '/'+role_id+'/' in path,'Target role identity changed')
                require(e.get('filtered_before_numeric') is True,'Target filter not applied before numbers')
                if intent:
                    matches=[v for v in intent['targets'] if v['path']==path]
                    require(len(matches)==1,'Target not in durable read intent')
                    wanted=matches[0]
                    require(e['columns']==wanted['columns'] and e['filters']==wanted['filters'],
                            'Observed target projection/filter diverged from intent')
        for path in observed.get('authorized_files',{}):
            require(not Path(path).name.startswith(('H-','source-query-')) or path.endswith('.json'),
                    'Forbidden H/query payload authorization')
            if intent:
                allowed=intent['authorized_dependencies']
                require(path in allowed and observed['authorized_files'][path]==allowed[path],
                        'Authorization outside role intent/dependency hashes: '+path)

    def dispatch(self,msg):
        typ=msg['type']
        if typ=='admit_scope':
            require(msg['role_id'] in self.pending and msg['role_id'] not in self.completed,
                    'Unknown or duplicate scope')
            bound=70.36946745 if msg['kind']=='source' else 86.79628665
            choice=decision(age(),'scope',bound,self.stop)
            self.journal.append(dict(type=typ,**{k:v for k,v in msg.items() if k!='type'},decision=choice))
            self.phase='R4_scope_'+msg['role_id'];self.checkpoint('scope_admission')
            return dict(continue_=choice['allow_scope'],**{'continue':choice['allow_scope']})
        if typ=='engineering_complete':
            require(msg['interface']['passed'] is True,'Numerical interface engineering failed')
            self.validate_observed(msg['observed'])
            rec=self.journal.append(msg)
            self.stage('R3_CUDA_interface',interface=msg['interface'])
            return dict(receipt=rec,**{'continue':True})
        if typ=='setup_complete':
            self.validate_observed(msg['observed'],msg['role_id'],msg['intent'])
            require(msg['role_id'] not in self.setups,'Duplicate setup')
            rec=self.journal.append(msg);self.setups[msg['role_id']]=msg
            write_json(OUT/'audits/setup'/(key(msg['role_id'])+'.json'),dict(**msg,receipt=rec))
            return dict(receipt=rec)
        if typ=='read_intent':
            sid=msg['sequence_id'];require(sid not in self.intents,'Duplicate/orphan sequence refusal')
            choice=decision(age(),'sequence',stop_requested=self.stop)
            if not choice['allow_sequence']:return {'continue':False}
            require(msg['role_id'] in self.setups,'Sequence before setup')
            rec=self.journal.append(msg);self.intents[sid]=msg['intent'];self.inflight=sid
            write_json(OUT/'audits/intents'/(key(sid)+'.json'),dict(**msg,receipt=rec))
            return dict(receipt=rec,**{'continue':True})
        if typ=='sequence_complete':
            sid=msg['sequence_id'];require(sid in self.intents and sid not in self.sequences,'Unregistered sequence commit')
            seq=msg['sequence'];rows=msg['arms']
            require(sid==self.inflight and seq['role_id']==msg['role_id'] and len(rows)==3,'Sequence identity coverage')
            require(seq['fingerprints_verified'] and all(v['fingerprint_verified'] for v in rows),'Fingerprint failed')
            self.validate_observed(msg['observed'],msg['role_id'],self.intents[sid])
            rec=self.journal.append(msg)
            write_json(OUT/'audits/sequences'/(key(sid)+'.json'),dict(**msg,receipt=rec))
            require(validate_receipt(rec),'Coordinator durable receipt verification failed')
            self.sequences[sid]=msg;self.sequence_receipts.append(dict(sequence_id=sid,**rec))
            write_json(OUT/'audits/sequence-receipts.json',dict(entries=self.sequence_receipts,
                count=len(self.sequence_receipts),historical_access_audit_complete=False))
            self.inflight=None;self.checkpoint('sequence_durable_commit')
            return dict(receipt=rec)
        if typ=='scope_complete':
            rid=msg['role_id'];require(rid in self.pending and rid not in self.completed,'Duplicate scope commit')
            require(len(msg['sequences'])==4 and len(msg['arms'])==12 and len(msg['pairs'])==2 and
                    len(msg['receipts'])==4,'Incomplete scope coverage')
            expected={rid+'|'+rnd+'|'+ver for rnd in ['AB','BA'] for ver in ['old','new']}
            require(expected<=set(self.sequences),'Uncommitted sequence in scope')
            for receipt in msg['receipts']:require(validate_receipt(receipt),'Scope contains invalid audit receipt')
            require({v['entry_hash'] for v in msg['receipts']}==
                {v['entry_hash'] for v in self.sequence_receipts if v['sequence_id'] in expected},'Scope receipt membership')
            rec=self.journal.append(msg)
            write_json(OUT/'committed/scopes'/(key(rid)+'.json'),dict(**msg,scope_receipt=rec))
            self.completed.append(rid)
            write_json(OUT/'manifests/pending.json',dict(scope_ids=[v for v in self.pending if v not in self.completed],
                completed_new_scopes=len(self.completed),reused_scopes=16))
            self.checkpoint('scope_durable_commit')
            print('scope_complete',len(self.completed),rid,round(age(),3),flush=True)
            return dict(receipt=rec)
        if typ=='worker_done':
            require(len(self.completed)==8,'Worker done before all eight scopes')
            self.journal.append(msg);self.worker_done=True;return {'continue':False}
        if typ=='worker_stopped':
            self.journal.append(msg);self.request_stop(msg.get('reason','worker_safe_stop'));return {'continue':False}
        if typ=='worker_error':raise RuntimeError('Worker '+msg.get('error_type','error')+': '+msg.get('reason','unknown'))
        if typ=='eof':return None
        raise RuntimeError('Unknown/malformed IPC message: '+str(msg)[:200])

    def execute(self):
        import registry
        initial=registry.register(ROOT,OUT,DOC,RUN_ID)
        self.pending=initial['pending_ids']
        require(len(self.pending)==8,'Recovery fixed pending count changed')
        self.stage('R0_recovery',reused_scopes=16,pending=8)
        from engineering import run_tests
        test=run_tests(OUT,RUN_ID);require(test['passed'],'Control/audit engineering tests failed')
        self.stage('R1_control');self.stage('R2_durable_audit');self.stage('R3_engineering',tests_passed=True)
        require(age()-LAUNCH_OVERHEAD<60,'Current R0-R3 exceeded60s preparation allocation; no real timing admitted')
        self.spawn()
        while True:
            self.control_poll()
            if self.stop_since is not None and age()-self.stop_since>=30 and self.worker.poll() is None:
                self.worker.terminate();self.journal.append(dict(type='worker_force_terminated',
                    age=age(),inflight_unknown=self.inflight,reason='cooperative_grace30s'))
                self.failure='worker_force_terminated_after_grace';break
            try:msg=self.messages.get(timeout=.2)
            except queue.Empty:
                if self.worker.poll() is not None:break
                continue
            answer=self.dispatch(msg)
            if answer is not None:self.reply(answer)
            if msg['type']=='eof':break
        self.worker.wait(timeout=5)
        require(self.worker_done and self.worker.returncode==0,'Worker stopped/crashed or incomplete')
        self.stage('R4_remaining_eight',new_scopes=8,new_sequences=32,new_builds=96)

    def finalize(self):
        self.state='closing';self.phase='R5_closeout';self.checkpoint('closeout_start')
        if self.worker is not None and self.worker.poll() is None:
            self.worker.terminate()
            try:self.worker.wait(timeout=5)
            except subprocess.TimeoutExpired:self.worker.kill();self.worker.wait(timeout=2)
        if self.worker is not None:self.errfile.close()
        import registry
        estimate=registry.merge_and_estimate(ROOT,OUT,age())
        prefix=verify_prefix(OUT/'audits/journal.jsonl',RUN_ID)
        require(prefix['complete'],'Final journal prefix is incomplete')
        complete=bool(estimate.get('complete')) and len(self.completed)==8
        good=complete and self.failure is None and age()<900 and PARENT_PILOT+age()<5700
        q=dict(state='timing_inputs_complete_awaiting_full_budget_confirmation' if good else 'stopped_pending',
            target_init_inputs_complete=complete,registered_estimate_inputs_complete=complete,
            new_8_scope_access_audit_complete=complete and len(self.sequence_receipts)==32,
            historical_16_scope_access_audit_complete=False,all_runtime_components_measured=False,
            full_restart_allowed=False,full_experiment_started=False,new_model_fits=0,
            preserved_old_stops=True,historical_audit_gap_preserved=True,
            finite_execution_passed=good,activity_within900=age()<900,cumulative_pilot_within95min=PARENT_PILOT+age()<5700,
            failure=self.failure,journal_entries=prefix['count'],journal_tail_bytes=prefix['tail_bytes'])
        write_json(OUT/'manifests/qualification.json',q)
        self.stage('R5_metadata_merged',complete=complete)
        self.checkpoint('before_detailed_report')
        if decision(age(),'report')['allow_report']:
            command='from pathlib import Path; from report import report; report(Path('+repr(str(ROOT))+'),Path('+repr(str(OUT))+'),Path('+repr(str(DOC))+'))'
            report_proc=subprocess.Popen([sys.executable,'-B','-c',command],cwd=CODE,creationflags=FLAGS,
                stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True,encoding='utf-8')
            while report_proc.poll() is None and age()<890:
                time.sleep(.1)
                if age()-self.last_heartbeat>=5:self.checkpoint('report_heartbeat')
            if report_proc.poll() is None:
                report_proc.terminate();report_proc.wait(timeout=3)
            else:
                self.report_done=report_proc.returncode==0
                if not self.report_done:
                    write_json(OUT/'failures/report.json',dict(reason=report_proc.stderr.read(),passed=False))
        if hasattr(registry,'estimate_only'):registry.estimate_only(ROOT,OUT,age())
        # Verify the original metadata/code stops again. Do not rescan payloads.
        preserved=read(OUT/'manifests/preserved.json')
        for name,h in preserved.get('verified_metadata_files',preserved.get('files',{})).items():
            require(sha(ROOT/name)==h,'Preserved parent metadata changed: '+name)
        good=good and self.report_done and age()<900 and PARENT_PILOT+age()<5700
        q.update(finite_execution_passed=good,report_generation_passed=self.report_done,
                 state='timing_inputs_complete_awaiting_full_budget_confirmation' if good else 'stopped_pending',
                 final_activity_seconds_observed=age(),activity_within900=age()<900,
                 cumulative_pilot_within95min=PARENT_PILOT+age()<5700)
        write_json(OUT/'manifests/qualification.json',q)
        self.state='complete' if good else 'stopped';self.phase='R5_complete' if good else 'R5_stopped'
        self.checkpoint('final_ledger_observation')
        receipt=self.journal.append(dict(type='final_closeout',qualified=q,
            current_age_seconds=age(),report_generation_passed=self.report_done,
            full_restart_allowed=False))
        observed=age()
        write_json(OUT/'finalization.json',dict(run_id=RUN_ID,state=self.state,report_generation_passed=self.report_done,
            rr1_activity_seconds=observed,activity_seconds=PARENT_ACTIVITY+observed,
            pilot_seconds=PARENT_PILOT+observed,within900=observed<900,within5700=PARENT_PILOT+observed<5700,
            journal_receipt=receipt,observation='after report, budget refresh, preserved metadata, ledger and final journal fsync',
            unsampled_tail='This final atomic receipt write and process teardown follow the stated observation; not exact exit time',
            available_activity_margin_seconds=900-observed,full_restart_allowed=False))
        # Sample the receipt write instead of freezing/precharging an arbitrary tail.
        self.checkpoint('after_final_receipt_write')
        if age()>=900 or PARENT_PILOT+age()>=5700:
            self.state='stopped';self.phase='final_tail_budget_overrun'
            q.update(state='stopped_pending',finite_execution_passed=False,
                     activity_within900=age()<900,cumulative_pilot_within95min=PARENT_PILOT+age()<5700)
            write_json(OUT/'manifests/qualification.json',q)
            write_json(OUT/'failures/final-tail-budget.json',dict(reason='Measured final commit crossed budget',age=age()))
            self.checkpoint('final_tail_budget_overrun')
        print(json.dumps(dict(state=self.state,rr1_seconds=age(),completed_new_scopes=len(self.completed),
            full_restart_allowed=False),ensure_ascii=False),flush=True)

if __name__=='__main__':
    s=None
    try:
        s=Supervisor();s.execute()
    except BaseException as exc:
        traceback.print_exc()
        if s is not None:
            s.failure=type(exc).__name__+': '+str(exc)
            write_json(OUT/'failures/coordinator.json',dict(reason=s.failure,traceback=traceback.format_exc(),age=age()))
    finally:
        if s is not None:
            try:s.finalize()
            except BaseException as exc:
                traceback.print_exc();s.state='stopped';s.phase='finalization_failed'
                write_json(OUT/'failures/finalization.json',dict(reason=str(exc),age=age(),
                    committed_prefix_preserved=True,full_restart_allowed=False))
                s.checkpoint('finalization_failed')
