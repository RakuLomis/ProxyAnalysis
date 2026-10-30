"""PCV1 immutable-source launcher, no numerical import before handoff."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,time,uuid
START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/parent-conditional-variation-20261026/run-01'
CODE=ROOT/'eval/parent_conditional_variation'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);temp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with temp.open('w',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    os.replace(temp,p)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--engineering-revision-reason')
    args=parser.parse_args()
    OUT.mkdir(parents=True,exist_ok=True);lock=OUT/'execution.lock'
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=read(OUT/'cost-ledger.json') if (OUT/'cost-ledger.json').exists() else dict(activity_seconds=0.,stages=[])
    if not ledger['stages']:
        # Metadata-only review was run before the worker clock existed.  Its
        # first total wall time was not recoverable; reserve a conservative
        # debit rather than falsely reporting precise zero or 10 seconds.
        ledger['activity_seconds']=30.
        ledger['stages'].append(dict(stage='Prelaunch_metadata_synthetic_conservative_debit',seconds=30.,
            status='complete',cost_kind='conservative_debit_not_exact_wall_time',
            evidence='Latest direct test 6.641s; first session >=10.002s, failed conda startup .528s; total conservatively debited 30s'))
    charged=False
    try:
        if (OUT/'pilot-completion.json').exists():raise RuntimeError('Pilot already complete; duplicate launch denied')
        if (OUT/'STOP').exists():raise RuntimeError('Existing explicit STOP requires inspection')
        handoff=OUT/'source-handoff.json'
        previous=read(handoff) if handoff.exists() else None
        if previous is not None and not args.engineering_revision_reason:
            h=read(handoff);manifest=ROOT/h['path']
            if sha(manifest)!=h['sha256']:raise RuntimeError('Frozen source manifest changed')
            for k,v in read(manifest)['snapshot_files'].items():
                if sha(ROOT/k)!=v:raise RuntimeError('Executing snapshot changed')
            snapshot=(ROOT/next(iter(read(manifest)['snapshot_files']))).parent
        else:
            key='code-'+str(time.time_ns());snapshot=OUT/'source-snapshot'/key;snapshot.mkdir(parents=True)
            originals={};copies={}
            for p in sorted(CODE.glob('*.py')):
                v=sha(p);dest=snapshot/p.name;shutil.copyfile(p,dest)
                if sha(dest)!=v or sha(p)!=v:raise RuntimeError('Source changed during immutable handoff')
                originals[rel(p)]=v;copies[rel(dest)]=v
            manifest=OUT/'source-manifests'/(key+'.json')
            changes=[]
            if previous is not None:
                oldmanifest=ROOT/previous['path']
                if sha(oldmanifest)!=previous['sha256']:raise RuntimeError('Prior engineering source manifest changed')
                before=read(oldmanifest)['source_files']
                changes=[k for k in set(originals)|set(before) if originals.get(k)!=before.get(k)]
                allowed={rel(CODE/'workflow.py'),rel(CODE/'launch.py')}
                if not set(changes)<=allowed:raise RuntimeError('Unregistered scientific source change: '+str(changes))
            write(manifest,dict(passed=True,source_files=originals,snapshot_files=copies,
                reason=args.engineering_revision_reason or 'Authorized PCV1 P0/P1 original plan; no old files modified',
                previous=previous,changed_files=changes,models_materials_objectives_unchanged=True))
            receipt=dict(passed=True,path=rel(manifest),sha256=sha(manifest),fresh_snapshot_process=True,
                previous=previous,engineering_reason=args.engineering_revision_reason)
            write(OUT/'source-handoffs'/(key+'.json'),receipt)
            write(handoff,receipt)
        elapsed=time.perf_counter()-START;ledger['activity_seconds']+=elapsed
        ledger['stages'].append(dict(stage='Source_freeze_launch',seconds=elapsed,status='complete',unix=time.time()))
        write(OUT/'cost-ledger.json',ledger);charged=True
        env=dict(os.environ);env['PCV1_WORKSPACE_ROOT']=str(ROOT)
        return subprocess.run([sys.executable,str(snapshot/'run.py'),'--source-manifest',rel(manifest)],
            cwd=str(ROOT),env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    except BaseException as e:
        write(OUT/'stops'/('launcher-'+str(time.time_ns())+'.json'),dict(type=type(e).__name__,error=str(e)))
        if not charged:
            elapsed=time.perf_counter()-START;ledger['activity_seconds']+=elapsed
            ledger['stages'].append(dict(stage='Source_freeze_launch',seconds=elapsed,status='stopped'));write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if lock.exists():lock.unlink()
if __name__=='__main__':sys.exit(main())
