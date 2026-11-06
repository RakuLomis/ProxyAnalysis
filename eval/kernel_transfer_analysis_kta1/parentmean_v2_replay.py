"""Post-pilot M64 per-parent score replay of immutable v1 forecasts.

No re-generation or fitting. The v1 mixture-distribution scores remain intact;
this separately names the intended equal-mean-of-conditional-scores estimand.
"""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import hashlib,json,subprocess,sys,time,traceback
from pathlib import Path
ROOT=Path(os.environ.get('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))).absolute()
OUT=ROOT/os.environ.get('KTA1_OUTPUT_RELATIVE','outputs/kernel-transfer-analysis-kta1/run-01')
EXECUTION=json.loads((OUT/'execution.json').read_text(encoding='utf8'))
sys.path.insert(0,str(ROOT/EXECUTION['snapshot']))
import common as c
OLD=c.OUT/'cost-probe'
DIR=c.OUT/'cost-probe-parentmean-v2'
VARIANTS=('K00P','K10P','K01P','K11P','K11Pperm','K00G','K11G')


def metadata():
    old=c.verify_receipt(OLD/'complete.json');c.require(old.get('execution_passed') is True,'accepted immutable v1 cost sample')
    def take(relative):
        p=c.rel(OLD/relative);c.require(p in old['files'],'v1 directly binds '+relative)
        return c.auth_json(c.ROOT/p,old['files'][p],'immutable v1 '+relative)
    prior=take('contract.json');probe=take('probe-replay.json')
    primary=c.verify_receipt(c.OUT/'P0-P2-complete.json');p=c.rel(c.OUT/'inventory.json')
    cfg=c.auth_json(c.ROOT/p,primary['files'][p],'accepted source-only pilot inventory')
    role=cfg['scope_registry'][prior['role_id']];spec=c.read(c.OUT/'contract.json')['representative_C9'][0]
    c.require(prior['head']==spec['head'] and role['id']==spec['role_id'],'same original fixed first representative')
    execution=c.read(c.OUT/'execution.json');c.require(execution==EXECUTION,'same production source')
    for filename,digest in execution['files'].items():c.checked(c.ROOT/execution['snapshot']/filename,digest,'frozen scientific source for pure replay')
    value=dict(passed=True,version='KTA1-M64-equal-parent-score-replay-v2',
        prior=c.descriptor(OLD/'complete.json'),prior_predictions=c.descriptor(OLD/'predictions-complete.json'),
        prior_forecasts=dict(path=c.rel(OLD/'forecasts.pt'),sha256=old['files'][c.rel(OLD/'forecasts.pt')]),
        original_v1_estimand='score finite mixture pooled across parents; valid separate cost diagnostic',
        v2_estimand='score each parent M64 against same4 true C-post visits, then equal parents/deployments',
        role_id=role['id'],held_content=prior['held_content'],held_business=prior['held_business'],
        variants=list(VARIANTS),paths=['T','S'],new_fits=0,new_generations=0,
        no_source_query_or_H=True,only_existing_legal_C_post_rescored=True,old_v1_unchanged=True,
        hard_seconds=3600,closeout_reserve_seconds=300,local_science_seconds=120,
        frozen_probe=prior['probe_reference'],frozen_probe_scope=probe['scope'])
    c.immutable(DIR/'contract.json',value);return cfg,role,value


def launch():
    clock=c.Clock();c.initialize(clock);clock.guard();metadata()
    raw=c.fs(__file__).read_bytes();digest=hashlib.sha256(raw).hexdigest();path=DIR/'source'/digest/'parentmean_v2_replay.py'
    if c.fs(path).exists():c.require(c.fs(path).read_bytes()==raw,'immutable v2 replay source')
    else:c.atomic(path,raw)
    c.immutable(DIR/'execution.json',dict(passed=True,self_source=c.descriptor(path),
        original_scientific_source_sha256=EXECUTION['source_sha256'],new_aggregation_only=True))
    env=dict(os.environ,KTA1_WORKSPACE_ROOT=str(c.ROOT),PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf8')
    return subprocess.call([sys.executable,'-u',str(path),'--child'],cwd=str(c.ROOT),env=env)


def main():
    import pandas,pyarrow
    import torch
    import asset_reader,diagnostics
    clock=c.Clock();c.initialize(clock);start=time.perf_counter();rows=[];stages=[];error=None;passed=False
    def guard():
        clock.guard()
        if time.perf_counter()-start>=120:raise TimeoutError('bounded120-second per-parent score replay')
    def phase(label,fn):
        guard();begin=time.perf_counter();out=fn();torch.cuda.synchronize();guard()
        stages.append(dict(phase=label,seconds=time.perf_counter()-begin));return out
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.backends.cuda.matmul.allow_tf32=False
        cfg,role,contract=metadata();asset_reader.configure(cfg)
        c.event(operation='KTA1_v2_frozen_forecast_and_probe_open',scope_id=role['id'],numerical=True,
            data_scope='existing-source-cost-forecasts-and-accepted-probe',H_reads=0,query_pre_reads=0,
            source_query_reads=0,target_U_training_numeric_reads=0,new_generation=0,new_fit=0)
        d=contract['prior_forecasts'];clouds=phase('load-frozen-v1-forecasts',lambda:torch.load(c.checked(c.ROOT/d['path'],d['sha256'],
            'already globally sealed M64 forecasts; no generation'),map_location='cuda:0',weights_only=True))
        entry=contract['frozen_probe'];model=phase('load-accepted-frozen-probe',lambda:torch.load(c.checked(c.ROOT/entry['path'],entry['sha256'],
            'same v1 accepted probe'),map_location='cuda:0',weights_only=True))
        probe=dict(state=model,scope_audit=contract['frozen_probe_scope'])
        truth=phase('same-C-post-bag-after-existing-forecast-seal',lambda:asset_reader.post_visits(role,'C-post',[contract['held_content']],
            purpose='held-C-score',barrier=contract['prior_predictions']))
        real=torch.tensor(truth[asset_reader.POS].to_numpy(dtype='float64'),device='cuda',dtype=torch.float64)
        c.require(len(real)==4 and len(clouds)==14,'same four true visits and fourteen frozen path/method cells')
        for path in ('T','S'):
            for variant in VARIANTS:
                cell=clouds[path+'::'+variant];features=cell['features']
                c.require(features.shape==(4 if path=='T' else 8,64,167),'fixed per-parent M64 shape')
                begin=time.perf_counter()
                for i,x in enumerate(features):
                    guard();rep=diagnostics.representation_score(x,real,model['scale'])
                    task=diagnostics.task_projection(probe,x,real,label=contract['held_business'])
                    compact={block:{k:r[k] for k in ('crps_mean_raw','crps_mean_standardized','energy','energy_distance','mean_error_standardized')}
                        | {'coverage':{level:{k:r['coverage'][level][k] for k in ('coverage','width_standardized')} for level in ('80','90')}}
                        for block,r in rep.items()}
                    rows.append(dict(path=path,variant=variant,parent=cell['visits'][i],M=64,truth_bag_visits=4,
                        representation=compact,task=task,parent_mass=1/len(features)))
                torch.cuda.synchronize();stages.append(dict(phase='per-parent-M64-'+path+'-'+variant,seconds=time.perf_counter()-begin))
        aggregate=[]
        for path in ('T','S'):
            for variant in VARIANTS:
                take=[r for r in rows if r['path']==path and r['variant']==variant];n=len(take)
                scalar=lambda key:sum(r['task'][key] for r in take)/n
                agg=dict(path=path,variant=variant,parents=n,M_per_parent=64,truth_bag_visits=4,parent_equal=True,
                    task={k:scalar(k) for k in ('expected_CE','real_CE','signed_CE_gap','mean_position_B','Jensen_J','expected_margin','real_margin')})
                agg['representation']={block:{k:sum(r['representation'][block][k] for r in take)/n
                    for k in ('crps_mean_raw','crps_mean_standardized','energy','energy_distance','mean_error_standardized')}
                    | {'coverage':{level:{k:sum(r['representation'][block]['coverage'][level][k] for r in take)/n
                    for k in ('coverage','width_standardized')} for level in ('80','90')}} for block in take[0]['representation']}
                aggregate.append(agg)
        c.immutable(DIR/'results.json',dict(passed=True,records=aggregate,per_parent=rows,
            parent_equal_conditional_scores=True,not_score_of_parent_mixture=True,old_v1_results_retained=True))
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.write(DIR/'stop-record.json',dict(passed=False,error=error,old_results_preserved=True))
    finally:
        clock.closing=True;access=asset_reader.access_snapshot()
        c.event(operation='KTA1_v2_parentmean_replay_final',passed=passed,new_generation=0,new_fit=0,
            H_reads=0,query_pre_reads=0,source_query_reads=0,target_U_training_numeric_reads=0)
        log=c.OUT/'logs'/(clock.session+'.jsonl');snapshot=DIR/'audit/sealed-access.jsonl'
        if c.fs(log).exists():c.atomic(snapshot,c.fs(log).read_bytes())
        summary=dict(passed=passed,elapsed_seconds=time.perf_counter()-start,activity_seconds=clock.activity(),
            per_parent_rows=len(rows),cells=14 if passed else None,stages=stages,access=access,error=error,
            new_fits=0,new_generations=0,business_model_predictions=0,frozen_probe_projection_replays=len(rows),
            original_v1_unchanged=True,scientific_modules_unchanged=True,full_scientific_matrix_completed=False)
        c.immutable(DIR/'summary.json',summary)
        files=[DIR/'contract.json',DIR/'execution.json',DIR/'summary.json',snapshot,OLD/'complete.json']
        if c.fs(DIR/'results.json').exists():files.append(DIR/'results.json')
        c.seal(DIR/('complete.json' if passed else 'partial-closeout.json'),files,execution_passed=passed,
            new_training=0,new_generation=0,original_v1_unchanged=True)
        clock.checkpoint('parentmean-v2-closed' if passed else 'parentmean-v2-stopped')
        print(c.data_bytes(summary).decode(),flush=True)
    return 0 if passed else 2


if __name__=='__main__':raise SystemExit(main() if '--child' in sys.argv else launch())
