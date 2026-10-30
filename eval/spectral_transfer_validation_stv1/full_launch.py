"""Freeze the full code and charge source handoff before the background run."""
from pathlib import Path
import ast,argparse,hashlib,json,os,shutil,subprocess,sys,time,uuid
START=time.perf_counter();ROOT=Path(__file__).resolve().parents[2]
CODE=ROOT/'eval/spectral_transfer_validation_stv1';OUT=ROOT/'outputs/spectral-transfer-validation-stv1/run-01'
def fs(p):
    value=str(Path(p).absolute());prefix='\\\\?\\'
    return Path(prefix+value if os.name=='nt' and not value.startswith(prefix) else value)
def read(p):return json.loads(fs(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(fs(p).read_bytes()).hexdigest()
def rel(p):return fs(p).resolve().relative_to(fs(ROOT).resolve()).as_posix()
def write(p,v):
    fs(p.parent).mkdir(parents=True,exist_ok=True);q=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with fs(q).open('w',encoding='utf-8') as h:json.dump(v,h,ensure_ascii=False,sort_keys=True,indent=2);h.write('\n');h.flush();os.fsync(h.fileno())
    for i in range(7):
        try:os.replace(fs(q),fs(p));return
        except PermissionError:
            if i==6:raise
            time.sleep(.02*2**i)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--engineering-revision-reason');args=parser.parse_args()
    lock=OUT/'full/execution.lock';fs(lock.parent).mkdir(parents=True,exist_ok=True)
    fd=os.open(fs(lock),os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=None;charged=False
    try:
        ledger=read(OUT/'cost-ledger.json')
        if fs(OUT/'full/completion.json').exists() or fs(OUT/'STOP').exists():raise RuntimeError('STV1 complete or explicit STOP; inspect')
        active=OUT/'full/active-session.json'
        if fs(active).exists() and read(active)['status']=='running':raise RuntimeError('STV1 unclosed full session')
        if fs(active).exists() and not args.engineering_revision_reason:raise RuntimeError('STV1 full recovery needs recorded engineering reason')
        final=read(OUT/'pilot-final-completion.json');old=read(ROOT/final['original_pilot_completion'])
        if sha(ROOT/final['original_pilot_completion'])!=final['original_pilot_completion_sha256']:raise RuntimeError('pilot completion authority')
        budget=read(ROOT/old['budget_snapshot']);op=ROOT/budget['source_manifest']
        if sha(op)!=budget['source_sha256']:raise RuntimeError('pilot executing snapshot authority')
        current={rel(p):sha(p) for p in CODE.glob('*.py')}
        for p,d in read(op)['source_files'].items():
            if current.get(p)!=d:raise RuntimeError('STV1 unchanged pilot implementation required '+p)
        key='full-'+str(time.time_ns());snap=OUT/'full/source-snapshots'/key;fs(snap).mkdir(parents=True);copies={}
        for p in sorted(CODE.glob('*.py')):
            ast.parse(fs(p).read_text(encoding='utf-8-sig'),filename=str(p));q=snap/p.name;shutil.copyfile(fs(p),fs(q))
            if sha(q)!=current[rel(p)] or sha(p)!=current[rel(p)]:raise RuntimeError('STV1 source freeze race')
            copies[rel(q)]=sha(q)
        manifest=OUT/'full/source-manifests'/(key+'.json')
        previous=read(active) if fs(active).exists() else None
        changes={}
        if previous:
            prior=ROOT/previous['source_manifest']
            if sha(prior)!=previous['source_sha256']:raise RuntimeError('STV1 previous full source authority')
            oldfiles=read(prior)['source_files']
            changes={p:dict(previous=d,current=current.get(p)) for p,d in oldfiles.items() if current.get(p)!=d}
        write(manifest,dict(passed=True,source_files=current,snapshot_files=copies,pilot_manifest=rel(op),pilot_manifest_sha256=sha(op),
            pilot_science_unchanged=True,engineering_revision_reason=args.engineering_revision_reason,
            previous_full_session=previous,engineering_source_changes=changes,
            authorization='User confirmed cumulative 8h hard and 6.4h gate including all pilot activity'))
        write(OUT/'full/source-handoffs'/(key+'.json'),dict(passed=True,path=rel(manifest),sha256=sha(manifest),
            previous=previous,changes=changes,reason=args.engineering_revision_reason))
        if not any(r['stage']=='STV1_full_external_report_synthetic_precheck' for r in ledger['stages']):
            cost=9.5493061;ledger['activity_seconds']+=cost;ledger['stages'].append(dict(stage='STV1_full_external_report_synthetic_precheck',seconds=cost,status='complete'))
        elapsed=time.perf_counter()-START;ledger['activity_seconds']+=elapsed
        ledger['stages'].append(dict(stage='STV1_full_source_freeze',seconds=elapsed,status='complete'));write(OUT/'cost-ledger.json',ledger);charged=True
        env=dict(os.environ,STV1_WORKSPACE_ROOT=str(ROOT),STV1_FULL_ACTIVITY_ORIGIN=repr(time.perf_counter()),PYTHONIOENCODING='utf-8')
        stdout=OUT/'full/runner.stdout.log';stderr=OUT/'full/runner.stderr.log'
        with fs(stdout).open('a',encoding='utf-8') as so,fs(stderr).open('a',encoding='utf-8') as se:
            return subprocess.run([sys.executable,'-u',str(snap/'full_run.py'),'--source-manifest',rel(manifest)],cwd=str(ROOT),env=env,
                stdout=so,stderr=se,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    except BaseException as exc:
        write(OUT/'stops'/('full-launch-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,old_stops_preserved=True))
        if ledger is not None and not charged:
            elapsed=time.perf_counter()-START;ledger['activity_seconds']+=elapsed
            ledger['stages'].append(dict(stage='STV1_full_source_freeze',seconds=elapsed,status='stopped'));write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if fs(lock).exists():fs(lock).unlink()
if __name__=='__main__':sys.exit(main())
