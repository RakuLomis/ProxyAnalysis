"""One guarded diagnostic sequence; no complete experiment can start here."""
import json,traceback
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,PRIOR_OUT,POLICY,Clock,bind,read_ref,stop


def register_sequence(clock,p0ref):
    token=OUT/'control/numerical-started.json'
    c.require(not c.fs(token).exists(),'one registered replay only; failed or partial sequence cannot auto-restart')
    return c.put(token,dict(policy=POLICY,p0=p0ref,activity_seconds=clock.activity(),
        maximum_sequences=1,maximum_optimizer_updates=4,production_authorized=False))


def main():
    bind();clock=Clock();stage='metadata'
    try:
        clock.guard()
        from .p0 import initialize,assert_sources
        p0ref=initialize(clock);p0=read_ref(p0ref)
        torch,runtime=c.numeric_runtime();torch.backends.cuda.matmul.allow_tf32=False
        from .diagnostic import run
        book=read_ref(p0['files']['inventory']);roles=read_ref(p0['files']['roles'])
        stage='registered-single-sequence'
        register_sequence(clock,p0ref)
        clock.progress('NR1-single-fixed-replay',production_authorized=False)
        print(json.dumps(dict(event='NR1_sequence_start',activity_seconds=clock.activity())),flush=True)
        diagnostic=run(clock,book,roles['roles']['2'],OUT/'diagnostic')
        stage='closeout';clock.guard();value=read_ref(diagnostic)
        assert_sources(p0['files']['source_manifest'],clock.guard)
        # A numerical mismatch is a diagnostic result, never an authorization.
        clock.event('NR1_diagnostic_completed',diagnostic=diagnostic,production_started=False)
        clock.seal_events()
        result=c.put(OUT/'complete.json',dict(passed=True,status='diagnostic_complete_no_production_authorization',
            p0=p0ref,diagnostic=diagnostic,runtime=runtime,activity_seconds=clock.activity(),
            hard_seconds=3600,production_started=False,automatic_restart=False,original_stop_preserved=True,
            no_actual_H_or_validation_reads=True))
        print(json.dumps(dict(event='NR1_complete',artifact=result,diagnostic_keys=list(value))),flush=True)
    except BaseException as error:
        failure=stop(clock,error,stage)
        print(json.dumps(dict(event='NR1_stopped',stage=stage,error=str(error),artifact=failure)),flush=True)
        traceback.print_exc();raise
    finally:clock.closing=True;clock.seal_events()


if __name__=='__main__':main()
