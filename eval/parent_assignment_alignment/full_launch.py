"""Freeze PAD1 complete execution and preserve pilot/audit costs and sources."""
from pathlib import Path
import ast,argparse,hashlib,json,os,shutil,subprocess,sys,time,uuid
START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2];CODE=ROOT/'eval/parent_assignment_alignment'
OUT=ROOT/'outputs/parent-assignment-alignment-20261026/run-01'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);q=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with q.open('w',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    for k in range(7):
        try:os.replace(q,p);return
        except PermissionError:
            if k==6:raise
            time.sleep(.02*2**k)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--engineering-revision-reason');args=ap.parse_args()
    lock=OUT/'full/execution.lock';lock.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=read(OUT/'cost-ledger.json');charged=False
    try:
        if (OUT/'full/completion.json').exists():raise RuntimeError('Complete PAD experiment already sealed')
        if (OUT/'STOP').exists():raise RuntimeError('Explicit STOP')
        cp=read(OUT/'pilot-completion.json');mp=ROOT/cp['source_manifest']
        if sha(mp)!=cp['source_manifest_sha256']:raise RuntimeError('Pilot source manifest changed')
        pilot=dict(read(mp)['source_files']);audit=read(OUT/'verification/independent-pilot-complete.json')
        if sha(OUT/'pilot-completion.json')!=audit['pilot_completion_sha256']:raise RuntimeError('Independent audit pilot binding')
        pilot[audit['source_file']]=audit['source_sha256']
        for k,v in pilot.items():
            if sha(ROOT/k)!=v:raise RuntimeError('Frozen pilot/audit source changed '+k)
        auth=OUT/'manifests/full-recovery-contract.json';cfg=read(auth) if auth.exists() else None
        if cfg and sha(auth)!=read(auth.with_name('full-recovery-seal.json'))['sha256']:raise RuntimeError('Full contract SHA')
        previous=read(OUT/'full/source-handoff.json') if (OUT/'full/source-handoff.json').exists() else None
        if cfg and not args.engineering_revision_reason:
            manifest=ROOT/previous['path'];m=read(manifest)
            if sha(manifest)!=previous['sha256']:raise RuntimeError('Full source manifest SHA')
            for k,v in m['snapshot_files'].items():
                if sha(ROOT/k)!=v:raise RuntimeError('Frozen snapshot changed')
            snapshot=(ROOT/next(iter(m['snapshot_files']))).parent
        else:
            key='full-code-'+str(time.time_ns());snapshot=OUT/'full/source-snapshot'/key;snapshot.mkdir(parents=True)
            originals={};copies={}
            for p in sorted(CODE.glob('*.py')):
                ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p));v=sha(p);q=snapshot/p.name;shutil.copyfile(p,q)
                if sha(p)!=v or sha(q)!=v:raise RuntimeError('Source changed during freeze')
                originals[rel(p)]=v;copies[rel(q)]=v
            changes=[]
            if previous:
                old=ROOT/previous['path']
                if sha(old)!=previous['sha256']:raise RuntimeError('Previous full source anchor')
                before=read(old)['source_files'];changes=sorted(k for k in set(before)|set(originals) if before.get(k)!=originals.get(k))
                if set(changes)&set(pilot) or any(not Path(k).name.startswith(('full_','tests_full_')) for k in changes):
                    raise RuntimeError('Revision would alter frozen pilot or unregistered source')
            manifest=OUT/'full/source-manifests'/(key+'.json')
            write(manifest,dict(passed=True,source_files=originals,snapshot_files=copies,pilot_source_files=pilot,
                changed_files=changes,previous=previous,reason=args.engineering_revision_reason or 'User confirmed PAD1 full 17100/13680 cumulative seconds'))
            h=dict(passed=True,path=rel(manifest),sha256=sha(manifest),snapshot=rel(snapshot),previous=previous,
                reason=args.engineering_revision_reason,pilot_unchanged=True,
                original_authorized_manifest=cfg['execution_source_manifest'] if cfg else rel(manifest),
                original_authorized_sha256=cfg['execution_source_sha256'] if cfg else sha(manifest))
            write(OUT/'full/source-handoffs'/(key+'.json'),h);write(OUT/'full/source-handoff.json',h)
        tick=time.perf_counter();dt=tick-START;ledger['activity_seconds']+=dt
        ledger['stages'].append(dict(stage='PAD1_full_source_freeze_launch',seconds=dt,status='complete',unix=time.time()))
        write(OUT/'cost-ledger.json',ledger);charged=True
        env=dict(os.environ);env['PAD1_WORKSPACE_ROOT']=str(ROOT);env['PAD1_FULL_ACTIVITY_ORIGIN']=repr(tick)
        child=subprocess.run([sys.executable,str(snapshot/'full_run.py'),'--source-manifest',rel(manifest)],cwd=str(ROOT),env=env,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return child.returncode
    except BaseException as e:
        write(OUT/'stops'/('full-launch-'+str(time.time_ns())+'.json'),dict(error=str(e),type=type(e).__name__,old_stops_preserved=True))
        if not charged:
            dt=time.perf_counter()-START;ledger['activity_seconds']+=dt;ledger['stages'].append(dict(stage='PAD1_full_source_freeze_launch',seconds=dt,status='stopped'));write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if lock.exists():lock.unlink()
if __name__=='__main__':sys.exit(main())
