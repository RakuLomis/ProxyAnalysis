"""Freeze STV1 code before an independent one-hour P0/P1/P2 pilot."""
from pathlib import Path
import ast,json,hashlib,os,sys,time,subprocess,shutil,uuid,argparse
START=time.perf_counter();ROOT=Path(__file__).resolve().parents[2]
CODE=ROOT/'eval/spectral_transfer_validation_stv1';OUT=ROOT/'outputs/spectral-transfer-validation-stv1/run-01'
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);t=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with t.open('w',encoding='utf-8') as h:json.dump(v,h,ensure_ascii=False,indent=2,sort_keys=True);h.write('\n');h.flush();os.fsync(h.fileno())
    os.replace(t,p)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--engineering-revision-reason');args=parser.parse_args()
    lock=OUT/'execution.lock';lock.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    try:
        if (OUT/'pilot-completion.json').exists() or (OUT/'STOP').exists():raise RuntimeError('STV1 complete or STOP: inspect, do not relaunch')
        if (OUT/'active-session.json').exists() and json.loads((OUT/'active-session.json').read_text())['status']=='running':raise RuntimeError('STV1 unclosed active session')
        previous=json.loads((OUT/'active-session.json').read_text()) if (OUT/'active-session.json').exists() else None
        if previous and not args.engineering_revision_reason:raise RuntimeError('STV1 recovery needs an explicit engineering handoff reason')
        if previous:
            archive=OUT/'engineering-history'/('before-'+str(time.time_ns()));archive.mkdir(parents=True)
            preserved={}
            for p in sorted((OUT/'engineering').glob('*.json')):
                q=archive/p.name;shutil.copyfile(p,q);preserved[rel(q)]=sha(q)
            write(archive/'complete.json',dict(passed=True,files=preserved,reason=args.engineering_revision_reason))
        key='pilot-'+str(time.time_ns());dest=OUT/'source-snapshots'/key;dest.mkdir(parents=True)
        files={};originals={}
        for p in sorted(CODE.glob('*.py')):
            ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p));q=dest/p.name;shutil.copyfile(p,q)
            if sha(q)!=sha(p):raise RuntimeError('STV1 source changed while freezing')
            files[rel(q)]=sha(q);originals[rel(p)]=sha(p)
        manifest=OUT/'source-manifests'/(key+'.json');write(manifest,dict(passed=True,snapshot_files=files,source_files=originals,scope='independent P0 P1 P2; no query or H',
            previous=previous,engineering_revision_reason=args.engineering_revision_reason,old_stops_preserved=True))
        lp=OUT/'cost-ledger.json';ledger=json.loads(lp.read_text()) if lp.exists() else dict(activity_seconds=0.,stages=[])
        if not ledger['stages']:
            external=10.0104294;ledger['stages'].append(dict(stage='STV1_external_synthetic_ledger_precheck',seconds=external,status='complete'));ledger['activity_seconds']+=external
        elapsed=time.perf_counter()-START;ledger['stages'].append(dict(stage='STV1_source_freeze',seconds=elapsed,status='complete'));ledger['activity_seconds']+=elapsed;write(lp,ledger)
        env=dict(os.environ,STV1_WORKSPACE_ROOT=str(ROOT),STV1_ACTIVITY_ORIGIN=repr(time.perf_counter()))
        return subprocess.run([sys.executable,'-u',str(dest/'pilot.py'),'--source-manifest',rel(manifest)],cwd=str(ROOT),env=env,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    except BaseException as exc:
        write(OUT/'stops'/('launch-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,old_results_preserved=True));raise
    finally:
        if lock.exists():lock.unlink()
if __name__=='__main__':sys.exit(main())
