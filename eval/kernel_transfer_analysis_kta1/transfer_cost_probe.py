"""Bounded post-pilot four-layer cost sample; no new model/kernel fits.

Executed only by explicit controller instruction after the main pilot closes.
Imports scientific modules from its already frozen primary source snapshot.
"""
from __future__ import annotations
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import traceback

ROOT=Path(os.environ.get('KTA1_WORKSPACE_ROOT',str(Path(__file__).absolute().parents[2]))).absolute()
OUT=ROOT/os.environ.get('KTA1_OUTPUT_RELATIVE','outputs/kernel-transfer-analysis-kta1/run-01')
EXECUTION=json.loads((OUT/'execution.json').read_text(encoding='utf8'))
sys.path.insert(0,str(ROOT/EXECUTION['snapshot']))
import common as c

DIR=c.OUT/'cost-probe'
VARIANTS=('K00P','K10P','K01P','K11P','K11Pperm','K00G','K11G')
LOCAL_SECONDS=600.
_LOCAL_START=None


def guard():
    c.guard()
    if _LOCAL_START is not None and time.perf_counter()-_LOCAL_START>=LOCAL_SECONDS:
        raise TimeoutError('KTA1 cost sample600-second local science cap; original cumulative reserve unchanged')


def save(path,value):
    from io import BytesIO
    import torch
    c.require(not c.fs(path).exists(),'new cost-probe numerical output; no overwrite')
    stream=BytesIO();torch.save(value,stream);c.atomic(path,stream.getvalue())


def metadata():
    """This method opens only sealed metadata and opaque source bytes."""
    primary=c.OUT/'P0-P2-complete.json';done=c.verify_receipt(primary)
    c.require(done.get('execution_passed') is True,'primary pilot must have completed before cost sample')
    def own(basename):
        path=c.rel(c.OUT/basename);c.require(path in done['files'],'direct primary member '+basename)
        return c.auth_json(c.ROOT/path,done['files'][path],'accepted primary '+basename)
    cfg=own('inventory.json');contract=own('contract.json');execution=own('execution.json')
    c.require(execution==EXECUTION and execution==contract['source_snapshot'],'same original frozen production source')
    for filename,digest in execution['files'].items():c.checked(c.ROOT/execution['snapshot']/filename,digest,'original frozen module before cost replay')
    spec=contract['representative_C9'][0];role=cfg['scope_registry'][spec['role_id']];head=spec['head']
    content=sorted(head['held_contents'])[0];business=int(cfg['content_labels'][content])
    c.require(role['id'] in cfg['pilot_ids'] and head in cfg['scope_dag'][role['id']]['heads'],
        'fixed first registered representative, no post hoc scope choice')
    probes=own('pilot/probe-registry.json')['endpoints'];arm='probe-'+hashlib.sha256(content.encode()).hexdigest()[:12]
    selected=[e for e in probes if e['scope_id']==role['id'] and e['arm']==arm]
    c.require(len(selected)==1 and selected[0]['accepted'] is True,'already accepted strict probe, no fit fallback')
    probe=selected[0]
    for k,h in [('path','sha256'),('metadata_path','metadata_sha256')]:c.checked(c.ROOT/probe[k],probe[h],'accepted strict probe opaque source')
    c.verify_receipt(c.ROOT/probe['complete_path'])
    value=dict(passed=True,version='KTA1-fixed-first-C9-fourlayer-cost-v1',primary=c.descriptor(primary),
        original_execution=c.descriptor(c.OUT/'execution.json'),role_id=role['id'],head=head,
        held_content=content,held_business=business,variants=list(VARIANTS),paths=['T','S'],M=64,
        T_visits_per_method=4,S_visits_per_method=8,S_source_deployments=role['sources'],
        target_G_input='anonymous pre-side bag; no cross-side visit mapping',
        probability_aggregation='score M64 of each input parent against same4-target-post bag; equal parent then equal source deployment',
        paired_connection_score='P variants, first canonical T visit only; all connections in that visit',
        scope_choice='contract.representative_C9[0], first lexicographic held content; fixed before payload',
        new_fits=0,new_kernel_fits=0,query_pre_allowed=False,actual_H_allowed=False,target_U_training_numeric_allowed=False,
        hard_seconds=3600,closeout_reserve_seconds=300,probe_reference=probe,
        local_science_seconds=600,paired_connection_chunk=8,
        representation_scale='accepted strict probe scale',encoded_scale='C9 full-center zscale',
        budget_inherits_original_origin=True,not_full_scientific_matrix=True)
    c.immutable(DIR/'contract.json',value);return cfg,role,head,content,business,probe


def launch():
    clock=c.Clock();c.initialize(clock);clock.guard();metadata()
    source=c.fs(__file__).read_bytes();digest=hashlib.sha256(source).hexdigest()
    target=DIR/'source'/digest/'transfer_cost_probe.py'
    if c.fs(target).exists():c.require(c.fs(target).read_bytes()==source,'immutable cost script')
    else:c.atomic(target,source)
    c.immutable(DIR/'execution.json',dict(passed=True,self_source=c.descriptor(target),
        original_source_snapshot=EXECUTION['snapshot'],original_source_sha256=EXECUTION['source_sha256'],
        new_engineering_interface_only=True,scientific_modules_changed=False))
    env=dict(os.environ,KTA1_WORKSPACE_ROOT=str(c.ROOT),PYTHONUNBUFFERED='1',PYTHONIOENCODING='utf-8')
    return subprocess.call([sys.executable,'-u',str(target),'--child'],cwd=str(c.ROOT),env=env)


def main():
    import pandas as pd
    import pyarrow
    import torch
    import asset_reader,legacy_math,conditional_kernel as kernel,risk_adapter,diagnostics,convex_head
    global _LOCAL_START
    clock=c.Clock();c.initialize(clock);clock.guard();started=time.perf_counter();_LOCAL_START=started
    timing=[];results=[];files=[];error=None;passed=False
    def phase(label,fn):
        guard();t=time.perf_counter();value=fn();torch.cuda.synchronize();guard()
        timing.append(dict(phase=label,seconds=time.perf_counter()-t));return value
    def scalar_average(records):
        keys=set.intersection(*(set(r) for r in records))
        return {k:sum(float(r[k]) for r in records)/len(records) for k in sorted(keys)
            if all(isinstance(r[k],(float,int)) and not isinstance(r[k],bool) for r in records)}
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
        c.require(torch.cuda.is_available(),'CUDA64 required')
        cfg,role,head,content,business,entry=metadata();legacy_math.configure(cfg);asset_reader.configure(cfg)
        legacy=legacy_math.modules()
        synthetic=phase('synthetic-fourlayer-scoring',diagnostics.engineering)
        c.immutable(DIR/'synthetic-acceptance.json',synthetic);files.append(DIR/'synthetic-acceptance.json')
        # Strict probe risk replay only; the teacher fit is never re-entered.
        src=asset_reader.post_visits(role,'source-post',[v for v in role['train_contents'] if v!=content])
        tar=asset_reader.post_visits(role,'C-post',[v for v in role['C_contents'] if cfg['content_labels'][v]!=business])
        data=risk_adapter.probe_from_frames(role,src,tar,content,business)
        c.event(operation='KTA1_cost_accepted_probe_parameter',scope_id=role['id'],path=entry['path'],numerical=True,
            data_scope='accepted-source-probe-parameters',H_reads=0,query_pre_reads=0,source_query_reads=0,target_U_training_numeric_reads=0)
        state=torch.load(c.checked(c.ROOT/entry['path'],entry['sha256'],'accepted strict probe parameters'),map_location='cuda:0',weights_only=True)
        md=c.auth_json(c.ROOT/entry['metadata_path'],entry['metadata_sha256'],'accepted strict probe sidecar')
        c.require(risk_adapter.fingerprint(data)==entry['risk_fingerprint'],'exact strict-probe risk reconstruction before reuse')
        for key in ('mu','scale'):c.require(torch.equal(state[key],data[key]),'strict probe own training '+key)
        audit=phase('strict-probe-original-risk-replay',lambda:convex_head.audit(state,data['x'],data['y'],data['mass'],data['x'].new_empty((len(data['x']),0)),.0025))
        c.require(abs(audit['objective']-md['expected_objective'])<1e-10,'original accepted probe objective')
        probe=dict(state=state,scope_audit=data['audit']);c.immutable(DIR/'probe-replay.json',dict(passed=True,audit=audit,scope=data['audit'],new_fit=False));files.append(DIR/'probe-replay.json')
        prepared={};donors={};pool_records=[]
        for kind in ('P','G'):
            rolekey=hashlib.sha256(role['id'].encode()).hexdigest()[:16]
            directory=c.OUT/'kernels'/rolekey/kind/(__import__('scopes').scope_key(head['train_contents'])[:16])
            c.require(c.fs(directory/'complete.json').exists() and c.fs(directory/'pool.pt').exists(),
                'C9 pool already sealed; this cost sample cannot fit a missing kernel')
            c.verify_receipt(directory/'complete.json')
            pool,record=phase('C9-'+kind+'-cache-replay',lambda k=kind:asset_reader.get_pool(role,k,head['train_contents']))
            c.require(record['new_center_fits']==0 and record.get('reused_current') is True,'no new Ridge fit in cost replay')
            a,_=asset_reader.calibration(role,kind,head['train_contents']);donors[kind]=a
            prepared[kind]=phase('conditional-preparation-'+kind,lambda p=pool,f=a:kernel.prepare(p,f,legacy,guard=guard));pool_records.append(record)
        queries=dict(TP=asset_reader.target_atomic(role,'P',[content],side='pre',purpose='held-C-input'),
                     TG=asset_reader.target_atomic(role,'G',[content],side='pre',purpose='held-C-input'),
                     S=asset_reader.source_atomic(role,[content],purpose='source-training-pre'))
        c.require(queries['TP'].local_visit.nunique()==queries['TG'].local_visit.nunique()==4
            and queries['S'].local_visit.nunique()==8,'fixed four target and eight two-source input visits')
        clouds={};supports=[];summarize=legacy['gpu_representation'].summarize_views
        for path in ('T','S'):
            pq=queries['TP'] if path=='T' else queries['S'];gq=queries['TG'] if path=='T' else queries['S']
            key=role['id']+'|'+head['id']+'|cost-fixed|'+path
            bundle=phase('M64-'+path+'-P-fourcells',lambda:kernel.generate_bundle(prepared['P'],pq,64,'KTA1-cost-engineering',key,
                guard=guard,return_details=True))
            bundle['K11Pperm']=phase('M64-'+path+'-PERM',lambda:kernel.generate(prepared['P'],pq,'K11Pperm',64,
                'KTA1-cost-engineering',key,guard=guard,return_details=True))
            for variant in ('K00G','K11G'):
                bundle[variant]=phase('M64-'+path+'-'+variant,lambda v=variant:kernel.generate(prepared['G'],gq,v,64,
                    'KTA1-cost-engineering',key,guard=guard,return_details=True))
            for variant in VARIANTS:
                atomic,ga,detail=bundle[variant];q=gq if variant.endswith('G') else pq
                features=[];visits=[];visit_positions={}
                for visit,positions in q.groupby('local_visit',sort=True).indices.items():
                    guard();ix=torch.as_tensor(positions,device='cuda',dtype=torch.long)
                    features.append(summarize(atomic[:,ix])[0]);visits.append(str(visit));visit_positions[str(visit)]=list(map(int,positions))
                clouds[path+'::'+variant]=dict(features=torch.stack(features),visits=visits,
                    visit_positions=visit_positions,atomic=atomic,details=detail,audit=ga)
            for kind,q in [('P',pq),('G',gq)]:
                pool=prepared[kind]['pool'];trainq=legacy['center'].inputs(donors[kind],True);qq=legacy['center'].inputs(q,True)
                support=phase('input-support-'+path+'-'+kind,lambda:diagnostics.input_support(trainq,qq,pool['full_model']['mean'],pool['full_model']['scale']))
                supports.append(dict(path=path,kind=kind,**support))
        forecasts=DIR/'forecasts.pt';save(forecasts,clouds);files.append(forecasts)
        c.immutable(DIR/'input-support.json',dict(passed=True,records=supports,pre_only=True));files.append(DIR/'input-support.json')
        barrier=DIR/'predictions-complete.json'
        c.seal(barrier,[forecasts,DIR/'contract.json',DIR/'probe-replay.json'],role_id=role['id'],held_contents=[content],
            labels_read=False,variants=list(VARIANTS),paths=['T','S'],M_per_parent=64,models_and_rules_frozen=True)
        files.append(barrier)
        truth=phase('held-C-post-bag-after-seal',lambda:asset_reader.post_visits(role,'C-post',[content],purpose='held-C-score',barrier=c.descriptor(barrier)))
        real=torch.as_tensor(truth[asset_reader.POS].to_numpy(dtype='float64'),device='cuda')
        paired=phase('held-C-paired-post-after-seal',lambda:asset_reader.target_atomic(role,'P',[content],side='post',purpose='score-held-C-paired',barrier=c.descriptor(barrier)))
        c.require(queries['TP'][['content_token','local_visit']].reset_index(drop=True).equals(paired[['content_token','local_visit']].reset_index(drop=True)),
            'same original paired package/filter/order, no inferred source relation')
        t_visit=sorted(queries['TP'].local_visit.astype(str).unique())[0]
        positions=queries['TP'].groupby('local_visit',sort=True).indices[t_visit];ix=torch.as_tensor(positions,device='cuda')
        real_atom=torch.as_tensor(paired.iloc[positions][asset_reader.ATOMIC].to_numpy(dtype='float64'),device='cuda')
        for path in ('T','S'):
            for variant in VARIANTS:
                cloud=clouds[path+'::'+variant]
                def representation_parents():
                    values=[]
                    for x in cloud['features']:guard();values.append(diagnostics.representation_score(x,real,state['scale']))
                    return dict(parent_equal_average=True,M_per_parent=64,true_bag_rows=4,
                        **{block:scalar_average([v[block] for v in values]) for block in values[0]},per_parent=values)
                def task_parents():
                    values=[]
                    for x in cloud['features']:guard();values.append(diagnostics.task_projection(probe,x,real,label=business))
                    return dict(parent_equal_average=True,**scalar_average(values),per_parent=values)
                rep=phase('bag-representation-'+path+'-'+variant,representation_parents)
                task=phase('bag-task-projection-'+path+'-'+variant,task_parents)
                row=dict(path=path,variant=variant,parents=len(cloud['visits']),M_per_parent=64,
                    real_bag_visits=4,same_target_post_bag=True,representation=rep,task=task,
                    uncertainty_is_finite_empirical_not_density=True,connection_pair_score=None)
                detail=cloud['details']
                def codec_parents():
                    values=[]
                    for visit in cloud['visits']:
                        guard();pos=torch.tensor(cloud['visit_positions'][visit],device='cuda',dtype=torch.long)
                        values.append(diagnostics.codec_trace(detail['latent'][:,pos],cloud['atomic'][:,pos],
                            legacy['codec'].encode,legacy['codec'].decode))
                    return dict(parent_equal_average=True,**scalar_average(values),per_parent=values)
                row['codec']=phase('codec-'+path+'-'+variant,codec_parents)
                if path=='T' and not variant.endswith('G'):
                    def paired_scores():
                        chunks=[];truth_encoded=legacy['codec'].encode(real_atom)
                        for first in range(0,len(ix),8):
                            guard();stop=min(first+8,len(ix))
                            value=diagnostics.connection_encoding_score(detail['latent'][:,ix[first:stop]],
                                truth_encoded[first:stop],prepared['P']['pool']['full_model']['zscale'],
                                target_pair_certificate=dict(passed=True,input_path='T',same_connection_pair=True,held_content_excluded=True))
                            chunks.append((stop-first,value));guard()
                        metrics=('crps_mean_raw','crps_mean_standardized','energy','mean_error_standardized')
                        return dict(M=64,connections=len(ix),input_path='T',same_connection_pair=True,
                            guarded_connection_chunks=8,**{k:sum(n*v[k] for n,v in chunks)/len(ix) for k in metrics},
                            coverage={level:{k:sum(n*v['coverage'][level][k] for n,v in chunks)/len(ix)
                                for k in ('coverage','width_standardized')} for level in ('80','90')})
                    row['connection_pair_score']=phase('paired-first-T-visit-'+variant,paired_scores)
                    row['paired_visit_scope']=dict(visit=t_visit,connections=len(ix),engineering_subset=True,source_pairing=False)
                results.append(row)
        c.immutable(DIR/'results.json',dict(passed=True,records=results,not_full_scientific_results=True));files.append(DIR/'results.json')
        c.immutable(DIR/'pool-reuse.json',dict(passed=True,records=pool_records,new_center_fits=0));files.append(DIR/'pool-reuse.json')
        passed=True
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        c.write(DIR/'stop-record.json',dict(passed=False,error=error,new_fits=0,old_primary_preserved=True))
    finally:
        clock.closing=True
        c.event(operation='KTA1_cost_probe_final',passed=passed,source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        access=asset_reader.access_snapshot()
        c.require(access['H_reads']==access['source_query_reads']==access['query_pre_reads']==access['target_U_training_numeric_reads']==0,
            'cost sample prohibited reads remain zero')
        snapshot=DIR/'audit/sealed-access.jsonl';log=c.OUT/'logs'/(clock.session+'.jsonl')
        if c.fs(log).exists():c.atomic(snapshot,c.fs(log).read_bytes());files.append(snapshot)
        summary=dict(passed=passed,activity_seconds=clock.activity(),elapsed_seconds=time.perf_counter()-started,
            timings=timing,results_cells=len(results),source_query_reads=0,H_reads=0,query_pre_reads=0,
            target_U_training_numeric_reads=0,new_model_fits=0,new_kernel_fits=0,access=access,error=error,
            scope='fixed first C9 head/one held content, T4/S8 input visits, seven variants, M64',
            paired_scope='only first canonical T visit, P variants, engineering cost sample',
            full_scientific_matrix_completed=False,old_primary_unchanged=True)
        c.immutable(DIR/'summary.json',summary);files.append(DIR/'summary.json')
        c.seal(DIR/('complete.json' if passed else 'partial-closeout.json'),list(dict.fromkeys(files+[DIR/'contract.json',DIR/'execution.json'])),
            execution_passed=passed,new_training=0,new_kernel_fits=0,old_results_preserved=True)
        clock.checkpoint('cost-probe-closed' if passed else 'cost-probe-stopped')
        print(c.data_bytes(summary).decode(),flush=True)
    return 0 if passed else 2


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--child',action='store_true');args=parser.parse_args()
    raise SystemExit(main() if args.child else launch())
