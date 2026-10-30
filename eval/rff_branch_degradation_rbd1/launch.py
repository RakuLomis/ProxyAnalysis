"""RBD1 atomic source handoff; all executable activity enters own ledger."""
from pathlib import Path
import ast,argparse,hashlib,json,os,shutil,subprocess,sys,time,uuid
START=time.perf_counter();ROOT=Path(__file__).resolve().parents[2]
CODE=ROOT/'eval/rff_branch_degradation_rbd1';OUT=ROOT/'outputs/rff-branch-degradation-rbd1/run-01'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def write(p,value):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with tmp.open('w',encoding='utf-8') as h:json.dump(value,h,ensure_ascii=False,indent=2,sort_keys=True);h.write('\n');h.flush();os.fsync(h.fileno())
    for i in range(7):
        try:os.replace(tmp,p);return
        except PermissionError:
            if i==6:raise
            time.sleep(.02*2**i)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--engineering-revision-reason');args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True);lock=OUT/'execution.lock'
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=None;charged=False
    try:
        ledger=read(OUT/'cost-ledger.json') if (OUT/'cost-ledger.json').exists() else dict(activity_seconds=0.,stages=[])
        if (OUT/'STOP').exists():raise RuntimeError('RBD1 explicit STOP')
        if (OUT/'pilot-completion.json').exists():raise RuntimeError('RBD1 pilot already completed')
        if (OUT/'active-session.json').exists() and read(OUT/'active-session.json')['status']=='running':raise RuntimeError('RBD1 unclosed session')
        prev=read(OUT/'source-handoff.json') if (OUT/'source-handoff.json').exists() else None
        if prev and not args.engineering_revision_reason:raise RuntimeError('RBD1 repeated launch requires recorded engineering handoff')
        key='code-'+str(time.time_ns());snap=OUT/'source-snapshots'/key;snap.mkdir(parents=True);sources={};copies={}
        for p in sorted(CODE.glob('*.py')):
            ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p));d=sha(p);target=snap/p.name;shutil.copyfile(p,target)
            if sha(target)!=d or sha(p)!=d:raise RuntimeError('RBD1 source changed during freeze')
            sources[rel(p)]=d;copies[rel(target)]=d
        manifest=OUT/'source-manifests'/(key+'.json')
        write(manifest,dict(passed=True,source_files=sources,snapshot_files=copies,snapshot_directory=rel(snap),previous=prev,
            reason=args.engineering_revision_reason or 'Authorized independent one-hour RBD1 engineering pilot; no actual H'))
        handoff=dict(passed=True,path=rel(manifest),sha256=sha(manifest),previous=prev,reason=args.engineering_revision_reason)
        write(OUT/'source-handoffs'/(key+'.json'),handoff);write(OUT/'source-handoff.json',handoff)
        tick=time.perf_counter();elapsed=tick-START;ledger['activity_seconds']+=elapsed
        ledger['stages'].append(dict(stage='RBD1_source_freeze',seconds=elapsed,status='complete',unix=time.time()));write(OUT/'cost-ledger.json',ledger);charged=True
        env=dict(os.environ);env['RBD1_WORKSPACE_ROOT']=str(ROOT);env['RBD1_ACTIVITY_ORIGIN']=repr(tick)
        return subprocess.run([sys.executable,'-u',str(snap/'pilot.py'),'--source-manifest',rel(manifest)],cwd=str(ROOT),env=env,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    except BaseException as exc:
        write(OUT/'stops'/('launch-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,old_stops_preserved=True))
        if ledger is not None and not charged:
            elapsed=time.perf_counter()-START;ledger['activity_seconds']+=elapsed
            ledger['stages'].append(dict(stage='RBD1_source_freeze',seconds=elapsed,status='stopped'));write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if lock.exists():lock.unlink()
if __name__=='__main__':sys.exit(main())
