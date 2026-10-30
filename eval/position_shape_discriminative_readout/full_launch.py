"""Freeze complete PSD1 execution and continuously inherit all pilot costs."""
from pathlib import Path
import ast,argparse,hashlib,json,os,shutil,subprocess,sys,time,uuid
START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2];CODE=ROOT/'eval/position_shape_discriminative_readout'
OUT=ROOT/'outputs/position-shape-discriminative-readout-20261027/run-01'
PILOT_MANIFEST_SHA='ae92fbfcb1321be206119f8384b761f1649e013cdf09e1b722491092483efaff'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);temp=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with temp.open('w',encoding='utf-8') as h:json.dump(v,h,ensure_ascii=False,sort_keys=True,indent=2);h.write('\n');h.flush();os.fsync(h.fileno())
    for retry in range(7):
        try:os.replace(temp,p);return
        except PermissionError:
            if retry==6:raise
            time.sleep(.02*2**retry)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--engineering-revision-reason');args=parser.parse_args()
    lock=OUT/'full/execution.lock';lock.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=None;charged=False
    try:
        ledger=read(OUT/'cost-ledger.json')
        if (OUT/'full/completion.json').exists():raise RuntimeError('PSD1 complete full experiment already sealed')
        if (OUT/'STOP').exists():raise RuntimeError('PSD1 explicit STOP')
        pilot=read(OUT/'pilot-final-completion.json');old_manifest=ROOT/pilot['source_manifest']
        if sha(old_manifest)!=pilot['source_manifest_sha256'] or sha(old_manifest)!=PILOT_MANIFEST_SHA:
            raise RuntimeError('Original pilot source anchor changed')
        old=read(old_manifest)
        for path,value in old['snapshot_files'].items():
            if sha(ROOT/path)!=value:raise RuntimeError('Executed pilot snapshot changed '+path)
        current={rel(p):sha(p) for p in CODE.glob('*.py')}
        pilot_changes=[p for p,value in old['source_files'].items() if current.get(p)!=value]
        allowed={'eval/position_shape_discriminative_readout/report.py'}
        if set(pilot_changes)-allowed:raise RuntimeError('Pilot scientific source changed '+str(pilot_changes))
        previous=read(OUT/'full/source-handoff.json') if (OUT/'full/source-handoff.json').exists() else None
        cfg=read(OUT/'manifests/full-recovery-contract.json') if (OUT/'manifests/full-recovery-contract.json').exists() else None
        if previous and not args.engineering_revision_reason:
            manifest=ROOT/previous['path'];value=read(manifest)
            if sha(manifest)!=previous['sha256']:raise RuntimeError('Full source anchor changed')
            for path,digest in value['snapshot_files'].items():
                if sha(ROOT/path)!=digest:raise RuntimeError('Full immutable source changed')
            snapshot=ROOT/value['snapshot_directory']
        else:
            key='full-code-'+str(time.time_ns());snapshot=OUT/'full/source-snapshot'/key;snapshot.mkdir(parents=True)
            copies={}
            for p in sorted(CODE.glob('*.py')):
                ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p));value=sha(p);target=snapshot/p.name
                shutil.copyfile(p,target)
                if sha(target)!=value or sha(p)!=value:raise RuntimeError('Source changed during full freeze')
                copies[rel(target)]=value
            changes=[]
            if previous:
                last=ROOT/previous['path']
                if sha(last)!=previous['sha256']:raise RuntimeError('Prior full source anchor')
                before=read(last)['source_files'];changes=sorted(p for p in set(before)|set(current) if before.get(p)!=current.get(p))
                if any(not Path(p).name.startswith(('full_','tests_full_')) for p in changes):
                    raise RuntimeError('Full repair would change frozen science or pilot interface')
            manifest=OUT/'full/source-manifests'/(key+'.json')
            write(manifest,dict(passed=True,source_files=current,snapshot_files=copies,snapshot_directory=rel(snapshot),
                pilot_source_files=old['source_files'],pilot_manifest=rel(old_manifest),pilot_manifest_sha256=PILOT_MANIFEST_SHA,
                pilot_interface_changes=pilot_changes,pilot_science_unchanged=True,changed_files=changes,previous=previous,
                reason=args.engineering_revision_reason or 'User confirmed PSD1 cumulative 48600s hard / 38880s forecast'))
            handoff=dict(passed=True,path=rel(manifest),sha256=sha(manifest),snapshot=rel(snapshot),previous=previous,
                reason=args.engineering_revision_reason or 'Authorized full PSD1, unchanged science; immutable GPU report interface fix retained',
                pilot_science_unchanged=True,
                original_authorized_manifest=cfg['full_source_manifest'] if cfg else rel(manifest),
                original_authorized_sha256=cfg['full_source_manifest_sha256'] if cfg else sha(manifest))
            write(OUT/'full/source-handoffs'/(key+'.json'),handoff);write(OUT/'full/source-handoff.json',handoff)
        tick=time.perf_counter();elapsed=tick-START;ledger['activity_seconds']+=elapsed
        ledger['stages'].append(dict(stage='PSD1_full_source_freeze_launch',seconds=elapsed,status='complete',unix=time.time()))
        write(OUT/'cost-ledger.json',ledger);charged=True
        env=dict(os.environ);env['PSD1_WORKSPACE_ROOT']=str(ROOT);env['PSD1_FULL_ACTIVITY_ORIGIN']=repr(tick)
        return subprocess.run([sys.executable,str(snapshot/'full_run.py'),'--source-manifest',rel(manifest)],cwd=str(ROOT),env=env,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    except BaseException as exc:
        write(OUT/'stops'/('full-launch-'+str(time.time_ns())+'.json'),dict(error=str(exc),type=type(exc).__name__,old_stops_preserved=True))
        if not charged and ledger is not None:
            elapsed=time.perf_counter()-START;ledger['activity_seconds']+=elapsed
            ledger['stages'].append(dict(stage='PSD1_full_source_freeze_launch',seconds=elapsed,status='stopped'));write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if lock.exists():lock.unlink()
if __name__=='__main__':sys.exit(main())
