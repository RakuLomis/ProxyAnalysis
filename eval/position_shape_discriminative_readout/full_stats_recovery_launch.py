"""Freeze the one authorized statistical fix and inherit the closed budget."""
from pathlib import Path
import ast,hashlib,json,os,shutil,subprocess,sys,time,uuid
START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2]
CODE=ROOT/'eval/position_shape_discriminative_readout'
OUT=ROOT/'outputs/position-shape-discriminative-readout-20261027/run-01'
REC=OUT/'full/statistics-recovery/SR1-01'
OLD=OUT/'full/source-manifests/full-code-1793075447514270700.json'
OLD_SHA='6ef377d86088315ec462716ec4114fac47da4082f792da5cc2974381fdf267f0'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def require(v,m):
    if not v:raise RuntimeError(m)
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with tmp.open('w',encoding='utf-8') as h:json.dump(v,h,ensure_ascii=False,indent=2,sort_keys=True);h.write('\n');h.flush();os.fsync(h.fileno())
    for retry in range(7):
        try:os.replace(tmp,p);return
        except PermissionError:
            if retry==6:raise
            time.sleep(.02*2**retry)

def main():
    lock=OUT/'full/execution.lock';fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(fd,str(os.getpid()).encode());os.close(fd);ledger=None;charged=False
    try:
        ledger=read(OUT/'cost-ledger.json')
        require(abs(ledger['activity_seconds']-5830.267501699971)<1e-8,'SR1 must inherit exact stopped activity')
        require(not (OUT/'full/completion.json').exists() and not (OUT/'STOP').exists(),'SR1 closed or explicit stop')
        require(read(OUT/'full/active-session.json')['status']=='stopped','SR1 prior session must be closed')
        require(sha(OLD)==OLD_SHA,'SR1 original execution source authority')
        old=read(OLD)
        for p,d in old['snapshot_files'].items():require(sha(ROOT/p)==d,'SR1 immutable stopped source changed')
        current={rel(p):sha(p) for p in CODE.glob('*.py')}
        changed=[p for p,d in old['source_files'].items() if current.get(p)!=d]
        require(set(changed)=={'eval/position_shape_discriminative_readout/full_statistics.py',
            'eval/position_shape_discriminative_readout/tests_full_statistics.py'},'SR1 only authorized source files may differ')
        prior=ROOT/old['snapshot_directory']/'full_statistics.py'
        before=prior.read_text(encoding='utf-8-sig');after=(CODE/'full_statistics.py').read_text(encoding='utf-8-sig')
        a=before.index('def independent_replay(');b=before.index('\ndef _save(',a)
        body=before[a:b].replace('for scope, ids in','for metric_scope, ids in').replace('{scope}','{metric_scope}')
        require(before[:a]+body+before[b:]==after,'SR1 statistics difference must only rename shadowed variable')
        additions=set(current)-set(old['source_files'])
        require(additions=={'eval/position_shape_discriminative_readout/full_stats_recovery_launch.py',
            'eval/position_shape_discriminative_readout/full_stats_recovery.py'},'SR1 limited recovery wrappers')
        REC.mkdir(parents=True,exist_ok=False)
        snap=REC/'source-snapshot';snap.mkdir();copies={}
        for p in sorted(CODE.glob('*.py')):
            ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p));target=snap/p.name
            shutil.copyfile(p,target);require(sha(p)==sha(target)==current[rel(p)],'SR1 stable source freeze')
            copies[rel(target)]=sha(target)
        manifest=REC/'source-manifest.json'
        write(manifest,dict(passed=True,source_files=current,snapshot_files=copies,snapshot_directory=rel(snap),
            previous_source_manifest=rel(OLD),previous_source_sha256=OLD_SHA,changed_files=changed,added_files=sorted(additions),
            repair='Only independent_replay variable shadowing; full synthetic DataFrame regression added',
            new_training=0,new_inference=0,models_unchanged=True,scientific_thresholds_unchanged=True))
        tick=time.perf_counter();elapsed=tick-START;ledger['activity_seconds']+=elapsed
        ledger['stages'].append(dict(stage='PSD1_SR1_source_freeze',seconds=elapsed,status='complete',unix=time.time()))
        write(OUT/'cost-ledger.json',ledger);charged=True
        env=dict(os.environ);env['PSD1_WORKSPACE_ROOT']=str(ROOT);env['PSD1_SR1_ACTIVITY_ORIGIN']=repr(tick)
        return subprocess.run([sys.executable,'-u',str(snap/'full_stats_recovery.py'),'--source-manifest',rel(manifest)],
            cwd=str(ROOT),env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    except BaseException as exc:
        write(OUT/'stops'/('SR1-launch-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,old_stops_preserved=True))
        if ledger is not None and not charged:
            elapsed=time.perf_counter()-START;ledger['activity_seconds']+=elapsed
            ledger['stages'].append(dict(stage='PSD1_SR1_source_freeze',seconds=elapsed,status='stopped'));write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if lock.exists():lock.unlink()
if __name__=='__main__':sys.exit(main())
