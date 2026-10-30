"""Freeze PAD1 sources and continuously charge subprocess import and shutdown."""
from pathlib import Path
import ast,hashlib,json,os,shutil,subprocess,sys,time,uuid,argparse
START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2]
CODE=ROOT/'eval/parent_assignment_alignment'
OUT=ROOT/'outputs/parent-assignment-alignment-20261026/run-01'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    for k in range(7):
        try:os.replace(tmp,p);return
        except PermissionError:
            if k==6:raise
            time.sleep(.02*2**k)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--engineering-revision-reason');args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True);lock=OUT/'execution.lock'
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=read(OUT/'cost-ledger.json') if (OUT/'cost-ledger.json').exists() else dict(activity_seconds=0.,stages=[])
    charged=False
    try:
        if (OUT/'pilot-completion.json').exists():raise RuntimeError('PAD pilot complete, full requires separate budget authorization')
        if (OUT/'STOP').exists():raise RuntimeError('Explicit STOP')
        previous=read(OUT/'source-handoff.json') if (OUT/'source-handoff.json').exists() else None
        if previous and not args.engineering_revision_reason:
            manifest=ROOT/previous['path'];m=read(manifest)
            if sha(manifest)!=previous['sha256']:raise RuntimeError('Prior manifest SHA mismatch')
            for k,v in m['snapshot_files'].items():
                if sha(ROOT/k)!=v:raise RuntimeError('Immutable source changed')
            snapshot=(ROOT/next(iter(m['snapshot_files']))).parent
        else:
            key='code-'+str(time.time_ns());snapshot=OUT/'source-snapshot'/key;snapshot.mkdir(parents=True)
            sources={};copies={}
            for p in sorted(CODE.glob('*.py')):
                ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p));v=sha(p);q=snapshot/p.name;shutil.copyfile(p,q)
                if sha(q)!=v or sha(p)!=v:raise RuntimeError('Source changed during freeze')
                sources[rel(p)]=v;copies[rel(q)]=v
            changes=[]
            if previous:
                old=ROOT/previous['path']
                if sha(old)!=previous['sha256']:raise RuntimeError('Prior source anchor')
                before=read(old)['source_files'];changes=sorted(k for k in set(sources)|set(before) if sources.get(k)!=before.get(k))
            manifest=OUT/'source-manifests'/(key+'.json')
            write(manifest,dict(passed=True,source_files=sources,snapshot_files=copies,previous=previous,
                changed_files=changes,reason=args.engineering_revision_reason or 'User authorized PAD1 P0/P1 original plan; no full run'))
            h=dict(passed=True,path=rel(manifest),sha256=sha(manifest),previous=previous,reason=args.engineering_revision_reason,
                snapshot=rel(snapshot),fresh_child_process=True)
            write(OUT/'source-handoffs'/(key+'.json'),h);write(OUT/'source-handoff.json',h)
        tick=time.perf_counter();elapsed=tick-START;ledger['activity_seconds']+=elapsed
        ledger['stages'].append(dict(stage='PAD1_source_freeze_launch',seconds=elapsed,status='complete',unix=time.time()))
        write(OUT/'cost-ledger.json',ledger);charged=True
        env=dict(os.environ);env['PAD1_WORKSPACE_ROOT']=str(ROOT);env['PAD1_ACTIVITY_ORIGIN']=repr(tick)
        return subprocess.run([sys.executable,str(snapshot/'run.py'),'--source-manifest',rel(manifest)],
            cwd=str(ROOT),env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    except BaseException as e:
        write(OUT/'stops'/('launch-'+str(time.time_ns())+'.json'),dict(error=str(e),type=type(e).__name__,old_results_preserved=True))
        if not charged:
            dt=time.perf_counter()-START;ledger['activity_seconds']+=dt
            ledger['stages'].append(dict(stage='PAD1_source_freeze_launch',seconds=dt,status='stopped'));write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if lock.exists():lock.unlink()
if __name__=='__main__':sys.exit(main())
