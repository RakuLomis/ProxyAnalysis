"""Freeze first, then execute a fresh child exclusively from that snapshot."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,time,uuid

START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/conditional-mean-bias-20261025/run-01'
CODE=ROOT/'eval/conditional_mean_bias'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True); t=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with t.open('w',encoding='utf-8') as h:json.dump(d,h,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False);h.write('\n');h.flush();os.fsync(h.fileno())
    for k in range(7):
        try:os.replace(t,p);return
        except PermissionError:
            if k==6:raise
            time.sleep(.02*2**k)
def rel(p):return p.resolve().relative_to(ROOT).as_posix()

def main():
    lock=OUT/'full/execution.lock';lock.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=read(OUT/'cost-ledger.json');charged=False
    try:
        if (OUT/'STOP').exists():raise RuntimeError('Existing STOP preserved; launch denied')
        if (OUT/'full/completion.json').exists():raise RuntimeError('Full experiment already complete; duplicate launch denied')
        active=read(OUT/'manifests/execution-code-active.json');previous=ROOT/active['path']
        if sha(previous)!=active['sha256']:raise RuntimeError('Pilot source manifest mismatch')
        prior=read(previous)
        for key,digest in prior['files'].items():
            if sha(ROOT/key)!=digest:raise RuntimeError('Pilot implementation changed: '+key)
        authorized=OUT/'manifests/full-recovery-contract.json'
        if authorized.exists():
            aseal=OUT/'manifests/full-recovery-seal.json'
            if sha(authorized)!=read(aseal)['sha256']:raise RuntimeError('Full authorization seal mismatch')
            cfg=read(authorized);manifest=ROOT/cfg['execution_source_manifest']
            if sha(manifest)!=cfg['execution_source_manifest_sha256']:raise RuntimeError('Previously authorized snapshot manifest changed')
            existing=read(manifest)
            for k,v in existing['snapshot_files'].items():
                if sha(ROOT/k)!=v:raise RuntimeError('Previously authorized snapshot byte mismatch')
            snapshot=(ROOT/next(iter(existing['snapshot_files']))).parent
            bootstrap=snapshot/'_full_bootstrap.py'
            elapsed=time.perf_counter()-START;ledger['activity_seconds']+=elapsed
            ledger['full_seconds']=ledger['activity_seconds']-ledger['pilot_seconds']
            ledger['stages'].append(dict(stage='Full_existing_snapshot_launch',status='complete',seconds=elapsed,unix=time.time(),
                manifest=rel(manifest),manifest_sha256=sha(manifest)))
            write(OUT/'cost-ledger.json',ledger);charged=True
            return subprocess.run([sys.executable,str(bootstrap),str(ROOT),str(manifest)],cwd=str(ROOT),
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
        # No workflow module or Torch is imported before the immutable copy.
        sid='full-code-'+str(time.time_ns());snapshot=OUT/'full/source-snapshot'/sid
        snapshot.mkdir(parents=True,exist_ok=False);source_files={};snap_files={}
        for p in sorted(CODE.glob('*.py')):
            expected=sha(p);target=snapshot/p.name;shutil.copyfile(p,target)
            if sha(target)!=expected or sha(p)!=expected:raise RuntimeError('Source changed during freeze: '+p.name)
            source_files[rel(p)]=expected;snap_files[rel(target)]=expected
        manifest=OUT/'full/source-manifests'/(sid+'.json')
        write(manifest,dict(passed=True,source_files=source_files,snapshot_files=snap_files,
            pilot_source_files=prior['files'],pilot_source_manifest=active,
            pilot_source_unchanged=True,source_handoff_gap_retained=True,
            reason='Authorized full execution and continuous accounting; scientific implementation unchanged'))
        bootstrap=snapshot/'_full_bootstrap.py'
        script='''import pathlib,sys,time
_started=time.perf_counter()
root=pathlib.Path(sys.argv[1]);manifest=pathlib.Path(sys.argv[2])
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import common
common.ROOT=root;common.CODE=pathlib.Path(__file__).resolve().parent
common.OUT=root/'outputs/conditional-mean-bias-20261025/run-01'
common.DOC=root/'docs/conditional-mean-bias'
common.PLAN=root/'plan/CMB1-conditional-mean-bias-local-fourier-implementation-plan-20261025.md'
for k,v in {'MGD':'material-gap-diagnosis-20261024','GBD':'geometry-bias-direction-20261024','PTP':'paired-prototype-transfer-20261024','CC1':'context-conditional-channel-20261019','CMA1':'c-mean-task-alignment-20261020','PQ2':'protocol-positive-quantile-drift-20261019'}.items():
    setattr(common,k,root/'outputs'/v/'run-01')
import full_run
full_run.main(_started,manifest)
'''
        bootstrap.write_text(script,encoding='utf-8')
        entry=read(manifest);entry['snapshot_files'][rel(bootstrap)]=sha(bootstrap);write(manifest,entry)
        write(OUT/'full/source-handoff.json',dict(passed=True,manifest=rel(manifest),sha256=sha(manifest),
            snapshot=rel(snapshot),fresh_child_import=True,old_source_manifest_unchanged=True))
        seconds=time.perf_counter()-START
        ledger['activity_seconds']+=seconds;ledger['full_seconds']=ledger['activity_seconds']-ledger['pilot_seconds']
        ledger['stages'].append(dict(stage='Full_source_freeze_launch',status='complete',seconds=seconds,unix=time.time(),
            manifest=rel(manifest),manifest_sha256=sha(manifest)))
        write(OUT/'cost-ledger.json',ledger);charged=True
        result=subprocess.run([sys.executable,str(bootstrap),str(ROOT),str(manifest)],cwd=str(ROOT),
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return result.returncode
    except BaseException as e:
        write(OUT/'stops'/('full-launch-'+str(time.time_ns())+'.json'),dict(type=type(e).__name__,error=str(e),old_stops_preserved=True))
        if not charged:
            seconds=time.perf_counter()-START;ledger['activity_seconds']+=seconds
            ledger['stages'].append(dict(stage='Full_source_freeze_launch',status='stopped',seconds=seconds,unix=time.time()))
            write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if lock.exists():lock.unlink()

if __name__=='__main__':sys.exit(main())
