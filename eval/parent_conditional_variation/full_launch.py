"""Freeze a new full namespace without editing accepted pilot source."""
from pathlib import Path
import argparse,ast,hashlib,json,os,shutil,subprocess,sys,time,uuid
START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2]
CODE=ROOT/'eval/parent_conditional_variation'
OUT=ROOT/'outputs/parent-conditional-variation-20261026/run-01'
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
    parser=argparse.ArgumentParser();parser.add_argument('--engineering-revision-reason')
    args=parser.parse_args()
    lock=OUT/'full/execution.lock';lock.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=read(OUT/'cost-ledger.json');charged=False
    try:
        if (OUT/'STOP').exists():raise RuntimeError('Explicit stop preserved; launch denied')
        if (OUT/'full/completion.json').exists():raise RuntimeError('Full experiment already complete')
        prior=read(OUT/'source-handoff.json');mp=ROOT/prior['path']
        if sha(mp)!=prior['sha256']:raise RuntimeError('Accepted pilot executing source manifest mismatch')
        pilot=read(mp)['source_files']
        for k,v in pilot.items():
            if sha(ROOT/k)!=v:raise RuntimeError('Scientific pilot source changed: '+k)
        full_auth=OUT/'manifests/full-recovery-contract.json'
        cfg=None
        if full_auth.exists():
            if sha(full_auth)!=read(full_auth.with_name('full-recovery-seal.json'))['sha256']:
                raise RuntimeError('Full authorization changed')
            cfg=read(full_auth)
        if cfg is not None and not args.engineering_revision_reason:
            handoff=read(OUT/'full/source-handoff.json');manifest=ROOT/handoff['path']
            if sha(manifest)!=handoff['sha256']:raise RuntimeError('Authorized snapshot manifest changed')
            old=read(manifest)
            for k,v in old['snapshot_files'].items():
                if sha(ROOT/k)!=v:raise RuntimeError('Authorized snapshot changed')
            snapshot=(ROOT/next(iter(old['snapshot_files']))).parent
        else:
            key='full-code-'+str(time.time_ns());snapshot=OUT/'full/source-snapshot'/key;snapshot.mkdir(parents=True)
            originals={};copies={}
            for p in sorted(CODE.glob('*.py')):
                ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
                v=sha(p);target=snapshot/p.name;shutil.copyfile(p,target)
                if sha(target)!=v or sha(p)!=v:raise RuntimeError('Source changed during full freeze')
                originals[rel(p)]=v;copies[rel(target)]=v
            manifest=OUT/'full/source-manifests'/(key+'.json');previous=None;changes=[]
            if cfg is not None:
                previous=read(OUT/'full/source-handoff.json');pm=ROOT/previous['path']
                if sha(pm)!=previous['sha256']:raise RuntimeError('Preserved prior full source manifest mismatch')
                before=read(pm)['source_files']
                changes=[k for k in set(originals)|set(before) if originals.get(k)!=before.get(k)]
                allowed={rel(CODE/n) for n in ['full_report.py','full_launch.py','full_contract.py']}
                if not set(changes)<=allowed:raise RuntimeError('Unregistered numerical/source change: '+str(changes))
            write(manifest,dict(passed=True,source_files=originals,snapshot_files=copies,pilot_source_files=pilot,
                pilot_executing_handoff=prior,pilot_original_contract_source=read(OUT/'manifests/contract.json')['source_manifest'],
                previous=previous,changed_files=changes,reason=args.engineering_revision_reason or
                'User authorized fixed PCV1 full run with 11700/9360 cumulative seconds; pilot science unchanged'))
            receipt=dict(passed=True,path=rel(manifest),sha256=sha(manifest),
                snapshot=rel(snapshot),pilot_source_unchanged=True,fresh_child_import=True,previous=previous,
                engineering_reason=args.engineering_revision_reason,
                original_authorized_manifest=cfg['execution_source_manifest'] if cfg else rel(manifest),
                original_authorized_manifest_sha256=cfg['execution_source_sha256'] if cfg else sha(manifest))
            write(OUT/'full/source-handoffs'/(key+'.json'),receipt)
            write(OUT/'full/source-handoff.json',receipt)
        # A preceding read-only agent audit reported ~5.3 seconds but has no
        # independently recoverable full tool transcript in this namespace.
        # Charge a clearly labelled conservative 6s once, without inventing
        # precise wall time or changing the retained pilot accounting.
        if not any(x['stage']=='Full_prelaunch_metadata_conservative_debit' for x in ledger['stages']):
            ledger['stages'].append(dict(stage='Full_prelaunch_metadata_conservative_debit',seconds=6.,
                status='complete',cost_kind='conservative_debit_not_exact_wall_time',
                evidence='Read-only reviewer reported about 5.3s; conservatively charged 6s; not independently reconstructed'))
            ledger['activity_seconds']+=6.
        handoff_tick=time.perf_counter();elapsed=handoff_tick-START;ledger['activity_seconds']+=elapsed
        ledger['stages'].append(dict(stage='Full_source_freeze_launch',seconds=elapsed,status='complete',
            unix=time.time(),continuous_handoff_tick=handoff_tick))
        write(OUT/'cost-ledger.json',ledger);charged=True
        env=dict(os.environ);env['PCV1_WORKSPACE_ROOT']=str(ROOT)
        env['PCV1_FULL_ACTIVITY_ORIGIN']=repr(handoff_tick)
        return subprocess.run([sys.executable,str(snapshot/'full_run.py'),'--source-manifest',rel(manifest)],
            env=env,cwd=str(ROOT),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).returncode
    except BaseException as e:
        write(OUT/'stops'/('full-launch-'+str(time.time_ns())+'.json'),dict(type=type(e).__name__,error=str(e),old_stops_preserved=True))
        if not charged:
            elapsed=time.perf_counter()-START;ledger['activity_seconds']+=elapsed
            ledger['stages'].append(dict(stage='Full_source_freeze_launch',seconds=elapsed,status='stopped'))
            write(OUT/'cost-ledger.json',ledger)
        raise
    finally:
        if lock.exists():lock.unlink()
if __name__=='__main__':sys.exit(main())
