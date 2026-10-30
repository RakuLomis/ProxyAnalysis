"""Freeze full RBD1 control code and inherit all independent pilot costs."""
from pathlib import Path
import ast,argparse,hashlib,json,os,shutil,subprocess,sys,time,uuid
START=time.perf_counter();ROOT=Path(__file__).resolve().parents[2]
CODE=ROOT/'eval/rff_branch_degradation_rbd1';OUT=ROOT/'outputs/rff-branch-degradation-rbd1/run-01'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def write(p,value):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
    for i in range(7):
        try:os.replace(tmp,p);return
        except PermissionError:
            if i==6:raise
            time.sleep(.02*2**i)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--engineering-revision-reason');args=parser.parse_args()
    lock=OUT/'full/execution.lock';lock.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=None;charged=False
    try:
        ledger=read(OUT/'cost-ledger.json')
        if (OUT/'full/completion.json').exists() or (OUT/'STOP').exists():raise RuntimeError('RBD1 full complete or explicit STOP')
        final=read(OUT/'pilot-final-completion.json');old=read(OUT/'pilot-completion.json');om=ROOT/old['source_manifest']
        if sha(om)!=old['source_sha256']:raise RuntimeError('RBD1 old execution source changed')
        current={rel(p):sha(p) for p in CODE.glob('*.py')};oldsource=read(om)
        for p,d in oldsource['source_files'].items():
            if current.get(p)!=d:raise RuntimeError('RBD1 pilot science source changed '+p)
        for p,d in oldsource['snapshot_files'].items():
            if sha(ROOT/p)!=d:raise RuntimeError('RBD1 immutable pilot snapshot changed')
        fr=read(ROOT/final['report_receipt']);fp=ROOT/fr['source_path']
        if sha(fp)!=fr['source_sha256']:raise RuntimeError('RBD1 append-only report source changed')
        previous=read(OUT/'full/source-handoff.json') if (OUT/'full/source-handoff.json').exists() else None
        if previous and not args.engineering_revision_reason:raise RuntimeError('RBD1 resumed full launch needs recorded handoff')
        key='full-code-'+str(time.time_ns());snap=OUT/'full/source-snapshots'/key;snap.mkdir(parents=True);copies={}
        for p in sorted(CODE.glob('*.py')):
            ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p));target=snap/p.name;shutil.copyfile(p,target)
            if sha(target)!=current[rel(p)] or sha(p)!=current[rel(p)]:raise RuntimeError('RBD1 source changed during freeze')
            copies[rel(target)]=sha(target)
        mp=OUT/'full/source-manifests'/(key+'.json')
        write(mp,dict(passed=True,source_files=current,snapshot_files=copies,snapshot_directory=rel(snap),
            pilot_source_manifest=rel(om),pilot_source_sha256=sha(om),pilot_science_unchanged=True,previous=previous,
            reason=args.engineering_revision_reason or 'User confirmed cumulative 7200-second hard / 5760-second conservative gate'))
        handoff=dict(passed=True,path=rel(mp),sha256=sha(mp),previous=previous,reason=args.engineering_revision_reason)
        write(OUT/'full/source-handoffs'/(key+'.json'),handoff);write(OUT/'full/source-handoff.json',handoff)
        tick=time.perf_counter();elapsed=tick-START;ledger['activity_seconds']+=elapsed
        ledger['stages'].append(dict(stage='RBD1_full_source_freeze',seconds=elapsed,status='complete',unix=time.time()));write(OUT/'cost-ledger.json',ledger);charged=True
        env=dict(os.environ);env['RBD1_WORKSPACE_ROOT']=str(ROOT);env['RBD1_FULL_ACTIVITY_ORIGIN']=repr(tick)
        return subprocess.run([sys.executable,'-u',str(snap/'full_run.py'),'--source-manifest',rel(mp)],cwd=str(ROOT),env=env,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    except BaseException as exc:
        write(OUT/'stops'/('full-launch-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,old_stops_preserved=True))
        if ledger is not None and not charged:
            elapsed=time.perf_counter()-START;ledger['activity_seconds']+=elapsed
            ledger['stages'].append(dict(stage='RBD1_full_source_freeze',seconds=elapsed,status='stopped'));write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if lock.exists():lock.unlink()
if __name__=='__main__':sys.exit(main())
