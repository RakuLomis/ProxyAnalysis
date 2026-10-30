"""Full scientific pipeline; the independent parent owns gates and billing."""
import sys
sys.dont_write_bytecode=True
import json
import contextlib
import traceback
import shutil
CHANNEL=sys.stdout

def exchange(event_type,**payload):
    CHANNEL.write(json.dumps(dict(type=event_type,**payload),ensure_ascii=False,allow_nan=False)+'\n')
    CHANNEL.flush()
    line=sys.stdin.readline()
    if not line:raise RuntimeError('Coordinator IPC closed; numerical continuation forbidden')
    answer=json.loads(line)
    if answer.get('error'):raise RuntimeError(answer['error'])
    return answer

def snapshot(c):
    return dict(events={k:int(v['count']) for k,v in c._EVENTS.items()},
        counts=dict(c._READS),files=set(c._FILES))

def delta(c,before):
    frames=[]
    for k,v in c._EVENTS.items():
        n=int(v['count'])-before['events'].get(k,0)
        if n:frames.append(dict(v,count=n))
    return dict(events=frames,
        read_counts={k:int(v)-before['counts'].get(k,0) for k,v in c._READS.items()
                     if int(v)-before['counts'].get(k,0)},
        newly_authorized_files={k:v for k,v in c._FILES.items() if k not in before['files']},
        authorization_counts_not_payload_read_counts=True,
        provenance='Observed API event increments; not OS-wide proof; historical gaps retained')

def run():
    import common as c
    c.budget_start();c.configure()
    # Definition imports and fixed synthetic warm-up are inside parent billing
    # and before the new conservative forecast admission.
    import workflow,materials,c_oof,align,linear,evaluate,diagnostics,report,target_provider
    denied=c.engineering_denials()
    route=target_provider.capability_negative_tests()
    original=c.LEGACY/'engineering/LR-throughput.json'
    proof=c.read(original)
    c.require(proof['passed'] is True and proof['selected_workers']==8 and
              proof['maximum_logit_error']<=1e-10 and proof['maximum_objective_error']<=1e-10,
              'Inherited eight-stream numerical policy changed')
    shutil.copyfile(original,c.OUT/'engineering/LR-throughput.json')
    from kernel_adapter import adapter
    a=adapter()
    z=c.torch.full((1,1,12),2.,device=c.device(),dtype=c.torch.float64)
    c.torch.cuda.synchronize();start=c.time.perf_counter();a.summarize_views(z)
    c.torch.cuda.synchronize();warm=c.time.perf_counter()-start
    linear._load_backend()  # Verify/load definitions only; no extra LR fit.
    c.write(c.OUT/'engineering/permission-denials.json',denied)
    c.write(c.OUT/'engineering/anonymous-route.json',route)
    c.write(c.OUT/'engineering/runtime-interface.json',dict(passed=True,
        device=str(c.device()),CUDA_required=True,dtype='float64',LR_stream_workers=8,
        synthetic_warm_seconds=warm,engineering_new_LR=0,new_Ridge_fits=0,
        representation=167,original_functions_verified=True,
        anonymous_target_source='C-group-post',original_algorithm_and_numeric_gates_unchanged=True))
    files=[c.OUT/'engineering'/name for name in ['permission-denials.json','anonymous-route.json',
        'runtime-interface.json','LR-throughput.json']]
    c.seal(c.OUT/'engineering/complete.json',files,new_training=False,
        prior_math_and_throughput_evidence_inherited=True,historical_access_audit_complete=False)
    initial=delta(c,dict(events={},counts={},files=set()))
    answer=exchange('engineering_complete',observed=initial)
    if not answer.get('continue'):
        exchange('worker_stopped',reason='recovery_conservative_budget_gate_not_met');return
    from audit import ReceiptVerifier
    verifier=ReceiptVerifier(c.OUT/'audits/journal.jsonl',c._RUN_ID)
    c.require(verifier.verify(answer['receipt']),'Engineering journal receipt verification failed')
    seen=snapshot(c)
    def report_progress(name,fields):
        nonlocal seen
        observed=delta(c,seen)
        result=exchange('progress',name=name,fields=fields,observed=observed)
        c.require(verifier.verify(result['receipt']),'Progress audit receipt verification failed')
        seen=snapshot(c)
        if not result.get('continue',True) and not fields.get('phase_end'):
            raise c.SafeStop(result.get('reason','Coordinator safe-stop request'))
    c.PROGRESS_CALLBACK=report_progress
    workflow.run_full()
    exchange('worker_done',completion=c.read(c.OUT/'completion.json'),observed=delta(c,seen))

if __name__=='__main__':
    try:
        with contextlib.redirect_stdout(sys.stderr):run()
    except BaseException as exc:
        traceback.print_exc(file=sys.stderr)
        try:
            import common as c
            safe=isinstance(exc,c.SafeStop)
            observed=delta(c,dict(events={},counts={},files=set()))
            # Preserve a complete current-process API snapshot on stop; the
            # coordinator labels this cumulative, not another delta to sum.
            exchange('worker_stopped' if safe else 'worker_error',reason=str(exc),
                error_type=type(exc).__name__,observed=observed,cumulative_snapshot=True)
        except BaseException:traceback.print_exc(file=sys.stderr)
        sys.exit(0 if 'safe' in locals() and safe else 1)
