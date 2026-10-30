"""Standard-library PSD1 snapshot launcher; import and closeout are charged."""
from pathlib import Path
import ast,hashlib,json,os,shutil,subprocess,sys,time,uuid,argparse
START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2]
CODE=ROOT/'eval/position_shape_discriminative_readout'
OUT=ROOT/'outputs/position-shape-discriminative-readout-20261027/run-01'
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.resolve().relative_to(ROOT).as_posix()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True); tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with tmp.open('w',encoding='utf-8') as h:
        json.dump(v,h,ensure_ascii=False,sort_keys=True,indent=2); h.write('\n'); h.flush(); os.fsync(h.fileno())
    for retry in range(7):
        try: os.replace(tmp,p); return
        except PermissionError:
            if retry==6: raise
            time.sleep(.02*2**retry)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--engineering-revision-reason'); args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True); lock=OUT/'execution.lock'
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY); os.write(fd,str(os.getpid()).encode()); os.close(fd)
    ledger=read(OUT/'cost-ledger.json') if (OUT/'cost-ledger.json').exists() else dict(activity_seconds=0.,stages=[])
    charged=False
    try:
        if (OUT/'pilot-completion.json').exists(): raise RuntimeError('PSD1 pilot already complete; full run awaits separate authorization')
        if ledger['activity_seconds']>=3480.: raise RuntimeError('PSD1 cumulative pilot reserve already reached')
        if (OUT/'STOP').exists(): raise RuntimeError('PSD1 explicit STOP')
        previous=read(OUT/'source-handoff.json') if (OUT/'source-handoff.json').exists() else None
        key='code-'+str(time.time_ns()); snapshot=OUT/'source-snapshot'/key; snapshot.mkdir(parents=True)
        sources={}; copies={}
        for p in sorted(CODE.glob('*.py')):
            ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p)); before=sha(p); target=snapshot/p.name
            shutil.copyfile(p,target)
            if sha(target)!=before or sha(p)!=before: raise RuntimeError('PSD1 source changed during freeze')
            sources[rel(p)]=before; copies[rel(target)]=before
        changes=[]
        if previous:
            old=ROOT/previous['path']
            if sha(old)!=previous['sha256']: raise RuntimeError('PSD1 prior source anchor mismatch')
            before=read(old)['source_files']
            changes=sorted(k for k in set(sources)|set(before) if sources.get(k)!=before.get(k))
            if changes and not args.engineering_revision_reason: raise RuntimeError('PSD1 changed source needs explicit engineering reason')
        manifest=OUT/'source-manifests'/(key+'.json')
        write(manifest,dict(passed=True,source_files=sources,snapshot_files=copies,previous=previous,changed_files=changes,
            reason=args.engineering_revision_reason or 'Authorized PSD1 P0/P1, one hour; full remains unauthorized'))
        handoff=dict(passed=True,path=rel(manifest),sha256=sha(manifest),snapshot=rel(snapshot),previous=previous,
            reason=args.engineering_revision_reason,fresh_child_process=True)
        write(OUT/'source-handoffs'/(key+'.json'),handoff); write(OUT/'source-handoff.json',handoff)
        tick=time.perf_counter(); dt=tick-START; ledger['activity_seconds']+=dt
        ledger['stages'].append(dict(stage='PSD1_source_freeze_launch',seconds=dt,status='complete',unix=time.time()))
        write(OUT/'cost-ledger.json',ledger); charged=True
        env=dict(os.environ); env['PSD1_WORKSPACE_ROOT']=str(ROOT); env['PSD1_ACTIVITY_ORIGIN']=repr(tick)
        return subprocess.run([sys.executable,str(snapshot/'run.py'),'--source-manifest',rel(manifest)],
            cwd=str(ROOT),env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    except BaseException as exc:
        write(OUT/'stops'/('launch-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,old_results_preserved=True))
        if not charged:
            dt=time.perf_counter()-START; ledger['activity_seconds']+=dt
            ledger['stages'].append(dict(stage='PSD1_source_freeze_launch',seconds=dt,status='stopped'))
            write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if lock.exists(): lock.unlink()
if __name__=='__main__': sys.exit(main())
