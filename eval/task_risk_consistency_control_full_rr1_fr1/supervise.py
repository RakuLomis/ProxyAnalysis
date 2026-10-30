"""Bounded independent FR1 parent; owns raw logs and original child status."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import runtime as r

def child_command(entry,bundle_sha,args=()):
    bundle=r.OUT/'source-snapshot.json'
    boot='import json,hashlib,pathlib,sys; p=pathlib.Path(sys.argv[1]); raw=p.read_bytes(); assert hashlib.sha256(raw).hexdigest()==sys.argv[2]; b=json.loads(raw); rec=b["modules"]["frozen_boot"]; ns={"__file__":rec["path"]}; assert hashlib.sha256(rec["source"].encode()).hexdigest()==rec["sha256"]; exec(compile(rec["source"],rec["path"],"exec"),ns); sys.exit(ns["execute"](str(p),sys.argv[2],sys.argv[3],sys.argv[4:]))'
    return [sys.executable,'-B','-c',boot,str(bundle),bundle_sha,entry,*args]

def main():
    bundle_sha=sys.argv[1];r.guard();directory=r.OUT/'supervision';directory.mkdir()
    error=None; actions=[];child=None
    out=(directory/'worker.stdout.log').open('xb',buffering=0)
    err=(directory/'worker.stderr.log').open('xb',buffering=0)
    try:
        child=subprocess.Popen(child_command('runner',bundle_sha),cwd=r.ROOT,stdin=subprocess.DEVNULL,
            stdout=out,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        while child.poll() is None:
            if r.elapsed()>=900:
                child.terminate();actions.append('terminate_owned_FR1_worker_at_work_deadline')
                try:child.wait(timeout=3)
                except subprocess.TimeoutExpired:child.kill();child.wait(timeout=3);actions.append('kill_owned_FR1_worker')
                error='local_work_deadline';break
            time.sleep(.1)
    except BaseException as exc:
        error=repr(exc)
        if child is not None and child.poll() is None:child.terminate();child.wait(timeout=3)
    finally:
        out.close();err.close()
    rc=None if child is None else child.returncode
    complete=r.OUT/'worker-completion.json'
    value=json.loads(complete.read_text(encoding='utf-8-sig')) if complete.exists() else {}
    passed=error is None and rc==0 and value.get('passed') is True
    logs={r.rel(directory/name):r.rawhash(directory/name,lambda:r.guard(True)) for name in ['worker.stdout.log','worker.stderr.log']}
    r.write('supervision/stage-finalization.json',dict(passed=passed,raw_returncode=rc,error=error,
        actions=actions,child_exit_observed=child is not None and child.poll() is not None,
        logs_closed=out.closed and err.closed,logs=logs,bundle_sha256=bundle_sha,
        full_experiment_started=False,**r.clock()))
    print(json.dumps(dict(stage_worker_passed=passed,raw_returncode=rc,**r.clock())),flush=True)
    return 0 if passed else 2

if __name__=='__main__':sys.exit(main())
