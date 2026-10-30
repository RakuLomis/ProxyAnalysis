"""Append a metered, tensor-free independent pilot seal audit; never train."""
from pathlib import Path
import hashlib,json,time,os,uuid
START=time.perf_counter()
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/parent-assignment-alignment-20261026/run-01'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def rel(p):return p.relative_to(ROOT).as_posix()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);q=p.with_name(p.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
    with q.open('w',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    for k in range(7):
        try:os.replace(q,p);return
        except PermissionError:
            if k==6:raise
            time.sleep(.02*2**k)
def check(ok,message):
    if not ok:raise RuntimeError(message)
def main():
    ledger=read(OUT/'cost-ledger.json');base=float(ledger['activity_seconds'])
    check(read(OUT/'active-session.json')['status']=='complete','Pilot process closed before independent audit')
    refs={};statistics={};result=None;error=None
    def bind(p,expected=None):
        value=sha(p);check(expected is None or expected==value,'Hash changed '+rel(p));refs[rel(p)]=value;return read(p)
    def seal(p,expected=None):
        d=bind(p,expected);check(d['passed'],'Unaccepted seal '+rel(p))
        for k,v in d.get('files',{}).items():
            path=ROOT/k;check(sha(path)==v,'Sealed payload changed '+k);refs[k]=v
        return d
    try:
        cp=OUT/'pilot-completion.json';c=bind(cp);check(c['passed'] and c['new_LR']==36 and not c['full_experiment_started'],'Finite pilot completion')
        rp=seal(ROOT/c['report_receipt'],c['report_receipt_sha256']);check(rp['engineering_passed'],'Report complete')
        cfg=bind(OUT/'manifests/contract.json',read(OUT/'manifests/seal.json')['sha256'])
        source=bind(ROOT/c['source_manifest'],c['source_manifest_sha256'])
        for k,v in source['snapshot_files'].items():check(sha(ROOT/k)==v,'Snapshot changed '+k)
        seal(OUT/'engineering/complete.json');seal(OUT/'manifests/assignments-complete.json')
        all_new=[];material_audits=[];risk_checks=[];scopes=[]
        for rid in cfg['pilot_role_ids']:
            seal(OUT/'models'/rid/'pilot-complete.json')
            for h in ['LIN','LOCAL4','FOURIER8']:
                for policy in ['REP1','MIX01','MARG']:
                    arm=policy+'-'+h;m=bind(OUT/'models'/rid/(arm+'.json'));op=m['optimizer']
                    check(op['accepted'] and op['device']=='cuda:0' and op['dtype']=='float64' and op['max_gradient']<=1e-5
                        and op['objective_replay_error']<1e-10 and op['gradient_replay_error']<1e-10,'Original numerical qualification')
                    a=bind(ROOT/m['material_audit'],m['material_audit_sha256'])
                    check(a['passed'] and a['C_exact'] and a['mean_relative_error']<=1e-10
                        and a['within_parent_difference_error']<=1e-10 and a['training_fingerprint']==m['training_fingerprint'],'Material qualification')
                    check(a['rows']==(12352 if policy=='MARG' else 832),'Material row count')
                    all_new.append(op);material_audits.append(a)
                    if policy=='MARG':
                        rr=bind(OUT/'verification'/rid/(arm+'-risk.json'));check(rr['passed'],'Independent MARG risk qualification');risk_checks.append(rr)
            ss=cfg['scope_dag'][rid]['heads']
            chosen=[next(s for s in ss if s['kind']=='content' and s['index']==0),min((s for s in ss if s['kind']=='business'),key=lambda s:s['index'])]
            for s in chosen:
                d=OUT/'diagnostics'/rid/(s['kind']+'-'+hashlib.sha256(s['id'].encode()).hexdigest()[:20])
                seal(d/'predictions-complete.json');seal(d/'complete.json');a=bind(d/'summary.json')
                check(a['passed'] and a['baseline_kind']=='unshifted_M8' and a['true_post_parents']==16
                    and a['new_probe_fits']==a['new_head_fits']==a['new_generation']==0
                    and a['H_pre_reads']==a['H_post_reads']==a['target_U_training_numeric_reads']==0,'Diagnostic scope qualification')
                if s['kind']=='content':check(a['probe_reused'] and a['original_probe_risk_recomputed'],'Probe risk independently replayed by worker')
                scopes.append(a)
        check(len(all_new)==36 and len(scopes)==8 and len(risk_checks)==12,'Complete fixed matrix')
        check(sum(a['parent_cost_rows'] for a in scopes)==3840 and sum(a['task_cost_rows'] for a in scopes)==768,'Expected actual diagnostic rows')
        read_logs=[]
        for p in sorted((OUT/'stages').glob('*.json')):
            stage=bind(p);log=bind(ROOT/stage['access_log'],stage['access_sha256']);read_logs.extend(log['reads'])
        check(not any('H-' in Path(q['path']).name or 'target-U' in q['path'] for q in read_logs),'No forbidden reads recorded')
        statistics=dict(models=36,diagnostic_scopes=8,parent_cost_rows=3840,task_cost_rows=768,
            MARG_independent_risk_replays=12,max_LR_gradient=max(a['max_gradient'] for a in all_new),
            max_material_mean_error=max(a['mean_relative_error'] for a in material_audits),
            max_parent_view_error=max(a['within_parent_difference_error'] for a in material_audits),recorded_reads=len(read_logs))
        result=dict(passed=True,verification='PAD1-independent-JSON-seal-and-numerical-receipt-audit-v1',
            **statistics,files=refs,pilot_completion_sha256=refs[rel(cp)],report_receipt_sha256=c['report_receipt_sha256'],
            model_tensor_loads=0,new_fits=0,new_H_reads=0,numerical_replay_source='Accepted worker original-risk and independent MARG replays; no new tensor replay here',
            old_stops_preserved=True,old_pilot_completion_preserved=True)
    except BaseException as e:
        error=e;result=dict(passed=False,error=str(e),type=type(e).__name__,files=refs,new_fits=0,new_H_reads=0)
    finally:
        # Report/audit execution is a new measured row, never silently reset or
        # overwrite the closed training-run completion/activity snapshot.
        elapsed=time.perf_counter()-START;ledger['activity_seconds']=base+elapsed
        ledger['stages'].append(dict(stage='PAD1_independent_seal_audit',seconds=elapsed,status='complete' if error is None else 'stopped',unix=time.time()))
        write(OUT/'cost-ledger.json',ledger)
        result.update(audit_seconds=elapsed,latest_cumulative_activity_seconds=base+elapsed,
            pilot_activity_snapshot_seconds=base,source_file=rel(Path(__file__).resolve()),source_sha256=sha(Path(__file__).resolve()))
        write(OUT/'verification'/('independent-pilot-complete.json' if error is None else 'independent-pilot-stopped-'+str(time.time_ns())+'.json'),result)
    if error:raise error
    print(json.dumps({k:v for k,v in result.items() if k!='files'},ensure_ascii=False))
if __name__=='__main__':main()
