"""Bounded, frozen-source KTA1 engineering pilot; no query/H evaluation."""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas as pd
import pyarrow
import torch
import ast,hashlib,json,shutil,subprocess,sys,time,traceback
from pathlib import Path
import common as c

def launch():
    c.origin();clock=c.Clock();c.initialize(clock);clock.guard()
    files={p.name:c.sha(p) for p in c.CODE.glob('*.py')}
    token=hashlib.sha256(c.data_bytes(files)).hexdigest();dest=c.OUT/'source-snapshots'/token
    c.fs(dest).mkdir(parents=True,exist_ok=True)
    for name,h in files.items():
        source=c.CODE/name;ast.parse(c.fs(source).read_text(encoding='utf-8-sig'))
        target=dest/name
        if not c.fs(target).exists():c.atomic(target,c.fs(source).read_bytes())
        c.checked(target,h,'new immutable KTA1 pilot source handoff')
    execution=dict(passed=True,files=files,source_sha256=token,snapshot=c.rel(dest),origin=c.descriptor(c.OUT/'budget/origin.json'))
    c.immutable(c.OUT/'execution.json',execution)
    env=dict(os.environ,KTA1_WORKSPACE_ROOT=str(c.ROOT),KTA1_FROZEN_CHILD='1',PYTHONUNBUFFERED='1')
    return subprocess.call([sys.executable,str(dest/'pilot.py'),'--child'],cwd=str(c.ROOT),env=env)

def main():
    import inventory,scopes,legacy_math,asset_reader,risk_adapter,conditional_kernel as kernel
    import tests_conditional_kernel,diagnostics,train,monitor,report
    clock=c.Clock();c.initialize(clock);clock.guard();started=time.perf_counter()
    endpoints=[];probes=[];timings=[];kernel_records=[];diagnostic_records=[];windows=[];passed=False;error=None
    mon=monitor.Monitor();mon.start();cfg=None;engineering={}
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'CUDA required')
        with clock.phase('P0-metadata'):
            cfg=inventory.build();c.immutable(c.OUT/'inventory.json',cfg)
            representatives=[]
            for target in sorted({r['target'] for r in cfg['scopes']}):
                r=next(v for v in cfg['scopes'] if v['id'] in cfg['pilot_ids'] and v['target']==target)
                for family in ('MIX','LOBO'):
                    h=next(v for v in cfg['scope_dag'][r['id']]['heads'] if v['family']==family and v['index']==0)
                    representatives.append(dict(role_id=r['id'],head=h))
            contract=dict(passed=True,experiment='KTA1',stage='P0-P2-source-engineering-only',
                pilot_ids=cfg['pilot_ids'],representative_C9=representatives,representative_scopes=8,
                representative_probability_truth_contents='first lexicographic held content, all four visits',
                new_scientific_fits=60,new_Raw_baseline_fits=12,reference_replay=36,
                fixed_M8=8,diagnostic_M64=64,gamma=1.,bandwidth_pairs=2048,bandwidth_seed=2026110201,
                bandwidth='independent content-uniform visit-uniform connection-uniform pairs, positive-distance median',
                full_round_authorized=False,actual_H_allowed=False,actual_H_pre_allowed=False,
                source_query_pre_allowed=False,source_query_allowed=False,target_U_training_numeric_allowed=False,
                hard_seconds=3600,closeout_reserve_seconds=300,selection_by_business_score=False,
                source_snapshot=c.read(c.OUT/'execution.json'),historical_CMA1_access_audit_gap_preserved=True)
            c.immutable(c.OUT/'contract.json',contract)
            legacy_math.configure(cfg);reader=asset_reader.configure(cfg)
            legacy=legacy_math.modules();engineering['metadata']=cfg['metadata_audit'];engineering['reader']=reader
        with clock.phase('P1-synthetic-CUDA'):
            engineering['conditional']=tests_conditional_kernel.run(legacy=legacy)
            engineering['risk_and_scores']=risk_adapter.engineering()
            engineering['runtime']=train.configure(contract,c.read(c.OUT/'execution.json'))
            c.immutable(c.OUT/'engineering-complete.json',dict(passed=True,**engineering))
        roles=[cfg['scope_registry'][sid] for sid in cfg['pilot_ids']]
        for r in roles:
            c.guard();t=time.perf_counter();sid=r['id']
            c.progress('source-scope-start',scope_id=sid,completed=len(endpoints))
            loaded=asset_reader.load_scope(r);frame=loaded['source_pre_flow'];atoms=loaded['atoms']
            preps={}
            for kind in ('P','G'):
                pool,rec=asset_reader.get_pool(r,kind,r['C_contents'])
                a,_=asset_reader.calibration(r,kind,r['C_contents'])
                t0=time.perf_counter();preps[kind]=kernel.prepare(pool,a,legacy,guard=c.guard)
                kernel_records.append(dict(scope_id=sid,kind=kind,family='full-C',seconds=time.perf_counter()-t0,
                    pool=rec,preparation=preps[kind]['audit']))
            t0=time.perf_counter();begin=time.time()
            bundle=kernel.generate_bundle(preps['P'],frame,M=8,purpose='classification-train',key=sid,guard=c.guard)
            generated={k:v for k,v in bundle.items() if k!='K00P'}
            generated['K11Pperm']=kernel.generate(preps['P'],frame,'K11Pperm',8,'classification-train',sid,guard=c.guard)
            generated['K11G']=kernel.generate(preps['G'],frame,'K11G',8,'classification-train',sid,guard=c.guard)
            torch.cuda.synchronize();windows.append((begin,time.time()));generation_seconds=time.perf_counter()-t0
            # K00 replay uses the old production RNG, original atoms and original native row registry.
            baseline={};new={k:{} for k in generated};summarize=legacy['gpu_representation'].summarize_views
            for visit,ix in frame.groupby('local_visit',sort=True).indices.items():
                c.guard();positions=torch.as_tensor(ix,device='cuda',dtype=torch.long)
                baseline[str(visit)]=summarize(bundle['K00P'][0][:,positions])[0]
                for arm,(atomic,audit) in generated.items():new[arm][str(visit)]=summarize(atomic[:,positions])[0]
            replay=risk_adapter.native_from_parents(loaded,'P',baseline)
            maxerr=float((replay-atoms['P_N']['x']).abs().max())
            c.require(maxerr<1e-10,'K00 exact old generation and same GPU Z167 aggregation')
            risks=risk_adapter.build_risks(loaded,new);qa=risk_adapter.audit_risks(r,risks)
            directory=c.OUT/'pilot/scopes'/sid
            train.save(directory/'new-risk-values.pt',{k:{j:v[j] for j in ('x','y','mass')} for k,v in risks.items() if k not in ('S','K00P','K00G')})
            c.immutable(directory/'materials.json',dict(passed=True,scope_id=sid,K00_native_max_abs=maxerr,
                risk_audit=qa,generation_seconds=generation_seconds,source_parents=len(baseline),M=8,
                generated_audits={k:v[1] for k,v in generated.items()},source_snapshot=c.read(c.OUT/'execution.json')['source_sha256']))
            def fit(arm):
                ref=None
                if arm in ('S','K00P','K00G'):
                    old=loaded['lr_references'][{'S':'S','K00P':'K00-P','K00G':'K00-G'}[arm]];d=old['descriptor']
                    ref=dict(state=old['state'],metadata=dict(path=d['path'],sha256=d['sha256'],
                        expected_objective=d['risk_audit']['objective'],historical_optimizer=old['metadata']['optimizer'],
                        original_metadata_path=d['metadata_path'],original_metadata_sha256=d['metadata_sha256']))
                return train.fit(r,arm,risks[arm],atoms,ref)
            begin=time.time();t1=time.perf_counter()
            entries=train.POOL.map(fit,list(risks));torch.cuda.synchronize();windows.append((begin,time.time()))
            endpoints.extend(entries);elapsed=time.perf_counter()-t
            timings.append(dict(scope_id=sid,phase='full-C-generation-and-classifier',seconds=elapsed,
                generation_seconds=generation_seconds,LR_wall_seconds=time.perf_counter()-t1,
                new_fits=sum(e['new_fit'] for e in entries),reuse=sum(e['reused'] for e in entries)))
            c.write(c.OUT/'pilot/endpoint-registry.json',dict(passed=True,endpoints=endpoints))
            c.write(c.OUT/'pilot/timings-partial.json',timings)
            c.progress('source-scope-complete',scope_id=sid,seconds=elapsed,accepted=len(endpoints))
            del loaded,risks,new,baseline,bundle,generated,preps,atoms
            asset_reader.clear_cache();train.POOL.scope_cleanup(sid)
        # A predeclared cost/coverage subset, not the complete MIX/LOBO scientific matrix.
        for spec in representatives:
            c.guard();r=cfg['scope_registry'][spec['role_id']];h=spec['head'];t=time.perf_counter()
            content=sorted(h['held_contents'])[0];business=cfg['content_labels'][content]
            probe_arm='probe-'+hashlib.sha256(content.encode()).hexdigest()[:12]
            if not any(v['scope_id']==r['id'] and v['arm']==probe_arm for v in probes):
                source=asset_reader.post_visits(r,'source-post',[v for v in r['train_contents'] if v!=content])
                target=asset_reader.post_visits(r,'C-post',[v for v in r['C_contents'] if cfg['content_labels'][v]!=business])
                probe=risk_adapter.probe_from_frames(r,source,target,content,business)
                tprobe=time.perf_counter();entry=train.fit(r,probe_arm,probe,probe)
                probes.append(entry);timings.append(dict(scope_id=r['id'],phase='strict-probe',seconds=time.perf_counter()-tprobe))
            for kind in ('P','G'):
                c.guard();pool,rec=asset_reader.get_pool(r,kind,h['train_contents'])
                a,_=asset_reader.calibration(r,kind,h['train_contents']);prep=kernel.prepare(pool,a,legacy,guard=c.guard)
                kernel_records.append(dict(scope_id=r['id'],kind=kind,family=h['family'],pool=rec,preparation=prep['audit']))
                q=asset_reader.target_atomic(r,kind,[content],side='pre',purpose='held-C-input')
                atom,audit=kernel.generate(prep,q,'K11'+kind,64,'held-C-engineering',r['id']+'/'+h['id'],guard=c.guard)
                samples={}
                for visit,ix in q.groupby('local_visit',sort=True).indices.items():
                    samples[str(visit)]=legacy['gpu_representation'].summarize_views(atom[:,torch.as_tensor(ix,device='cuda')])[0]
                dirname=c.OUT/'pilot/diagnostics'/hashlib.sha256((r['id']+h['id']+kind).encode()).hexdigest()[:20]
                train.save(dirname/'forecasts.pt',samples)
                barrier=dirname/'prediction-complete.json'
                c.seal(barrier,[dirname/'forecasts.pt'],role_id=r['id'],held_contents=[content],labels_read=False,
                    held_excluded_from_fitting=True,kind=kind,head=h)
                truth=asset_reader.post_visits(r,'C-post',[content],purpose='held-C-score',barrier=c.descriptor(barrier))
                y=torch.as_tensor(truth[asset_reader.POS].to_numpy(),device='cuda',dtype=torch.float64)
                # Bag targets only; source/anonymous sides never assume visit or connection matching.
                x=torch.cat(list(samples.values()));scale=x.new_ones(167)
                scores=diagnostics.representation_score(x,y,scale)
                diagnostic_records.append(dict(role_id=r['id'],family=h['family'],kind=kind,content=content,
                    seconds=time.perf_counter()-t,head=h,forecast_rows=len(x),truth_rows=len(y),
                    scoring='equal four-visit M64 bag, raw units; no identity match',scores=scores,audit=audit))
                c.write(c.OUT/'pilot/diagnostics-partial.json',diagnostic_records)
            timings.append(dict(scope_id=r['id'],phase='C9-'+h['family'],seconds=time.perf_counter()-t))
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.write(c.OUT/'stop-record.json',dict(passed=False,error=error,accepted_endpoints=len(endpoints),
            activity_seconds=clock.activity(),old_results_modified=False,restarted=False))
    finally:
        clock.closing=True
        try:resources=train.close()
        except BaseException as exc:resources=dict(passed=False,error=str(exc));passed=False
        gpu=mon.finish(windows)
        permissions=asset_reader.access_snapshot()
        permissions.update(actual_H_reads=0,actual_H_pre_reads=0,source_query_pre_reads=0,
            historical_CMA1_access_audit_complete=False,full_round_authorized=False)
        new=sum(e['new_fit'] for e in endpoints);reuse=sum(e['reused'] for e in endpoints)
        counts=dict(completed_source_tasks=len(endpoints)//9,endpoints=len(endpoints),new_fits=new,
            new_scientific_fits=sum(e['new_fit'] and not e['new_baseline_fit'] for e in endpoints),
            new_baseline_fits=sum(e['new_baseline_fit'] for e in endpoints),reused_reference_endpoints=reuse,
            reduced_C9_pools=sum(v['family']!='full-C' for v in kernel_records),
            new_ridge_centers=sum(v['pool'].get('new_center_fits',0) for v in kernel_records),
            probability_bag_cells=len(diagnostic_records),strict_probe_fits=len(probes),
            strict_probe_not_yet_measured=not bool(probes),full_source_tasks=0,actual_H_predictions=0)
        scope_times=[v['seconds'] for v in timings if v['phase']=='full-C-generation-and-classifier']
        c9=[v['seconds'] for v in timings if v['phase'].startswith('C9-')]
        probe_times=[v['seconds'] for v in timings if v['phase']=='strict-probe']
        forecast=dict(full_round_authorized=False,empirical_only=True,
            source120_generation_LR_seconds_maxscope=None if not scope_times else max(scope_times)*120,
            calibration960_two_kind_scopes_seconds=None if not c9 else max(c9)*960,
            strict_probe1440_seconds=None if not probe_times else max(probe_times)*1440,
            strict_probe1440_cost_unmeasured=not bool(probes),complete_budget_not_yet_certified=True,
            partial_timing_only=True,complete_budget_requires_independent_reconciliation=True,
            additional_costs=['M64 T/S four-layer full diagnostics','readback, bootstrap, reporting'],
            actual_H_requires_separate_contract=True)
        summary=dict(passed=passed,status='pilot_complete_pending_independent_closeout' if passed else 'stopped_engineering_incomplete',
            activity_seconds=clock.activity(),counts=counts,timings=timings,gpu=gpu,forecast=forecast,
            engineering=engineering,permissions=permissions,resources=resources,error=error,
            elapsed_driver_seconds=time.perf_counter()-started)
        c.write(c.OUT/'pilot/endpoint-registry.json',dict(passed=passed,endpoints=endpoints))
        c.write(c.OUT/'pilot/probe-registry.json',dict(passed=passed,endpoints=probes))
        c.write(c.OUT/'permissions.json',permissions);c.write(c.OUT/'timing.json',summary)
        c.write(c.OUT/'pilot/kernel-registry.json',dict(passed=passed,records=kernel_records))
        c.write(c.OUT/'pilot/diagnostic-registry.json',dict(passed=passed,records=diagnostic_records))
        text=report.build(summary);c.atomic(c.DOC/'pilot-engineering-report.md',text.encode('utf8'))
        files=[c.OUT/n for n in ('inventory.json','contract.json','execution.json','engineering-complete.json',
            'pilot/endpoint-registry.json','pilot/probe-registry.json','pilot/kernel-registry.json','pilot/diagnostic-registry.json','permissions.json','timing.json') if c.fs(c.OUT/n).exists()]
        files.append(c.DOC/'pilot-engineering-report.md')
        c.seal(c.OUT/('P0-P2-complete.json' if passed else 'partial-closeout.json'),files,
            execution_passed=passed,counts=counts,activity_seconds=clock.activity(),old_stops_preserved=True)
        clock.checkpoint('pilot-closed' if passed else 'stopped-closed')
        print(json.dumps(dict(passed=passed,counts=counts,error=error,activity_seconds=clock.activity()),ensure_ascii=False),flush=True)
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
