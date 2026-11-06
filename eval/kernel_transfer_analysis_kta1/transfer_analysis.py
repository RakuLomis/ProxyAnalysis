"""KTA1 finite full-source transfer ledger.

This module has no source-query or H reader. Forecasts are committed before
held-C truth is requested. Each conditional M64 forecast is scored separately;
parent visits, source deployments and held contents retain equal mass.
"""
from __future__ import annotations
from collections import defaultdict
from copy import deepcopy
import hashlib
import math
import shutil
import time
import traceback
import pandas as pd
import pyarrow
import torch
import common as c
import asset_reader
import conditional_kernel as kernel
import diagnostics
import risk_adapter

VERSION='KTA1-full-source-fourlayer-parent-equal-v1'
VARIANTS=('K00P','K10P','K01P','K11P','K11Pperm','K00G','K11G')
P_VARIANTS=VARIANTS[:5]
M=64
PAIR_CHUNK=8
GIB=1024**3


def disk_guard(projected=0):
    """The 50 GiB reserve is an I/O safety condition, never a data filter."""
    c.guard()
    try:
        import full_runtime
        if hasattr(full_runtime,'disk_guard'):
            return full_runtime.disk_guard(int(projected))
    except ImportError:
        pass
    free=shutil.disk_usage(c.ROOT).free
    c.require(free-int(projected)>=50*GIB,'transfer write would violate fixed50GiB free reserve')
    return dict(passed=True,free_bytes=free,projected_bytes=int(projected),reserve_bytes=50*GIB)


def tensor_identity(value):
    c.require(torch.is_tensor(value),'explicit prediction tensor identity')
    a=value.detach().cpu().contiguous().numpy()
    h=hashlib.sha256();h.update(str((a.shape,str(a.dtype))).encode());h.update(a.tobytes())
    return dict(shape=list(a.shape),dtype=str(a.dtype),sha256=h.hexdigest())


def _code_identity(cfg):
    """Separate scientific compatibility from a new controller namespace."""
    return hashlib.sha256(c.data_bytes(dict(version=VERSION,M=M,variants=VARIANTS,
        connection_score='M2;connection-equal-within-parent;parent-equal',
        aggregation='conditional-M64-per-parent-not-parent-mixture',
        scientific_code={name:c.sha(c.CODE/name) for name in ('conditional_kernel.py','diagnostics.py',
            'risk_adapter.py','transfer_analysis.py','scopes.py','convex_head.py')},
        legacy=cfg['legacy_code'],t=4.,lambda_x=.0025,probe='strict-source-content/target-business-out'))).hexdigest()


def _scalar_mean(records):
    if not records:return {}
    keys=set.intersection(*(set(r) for r in records))
    return {k:sum(float(r[k]) for r in records)/len(records) for k in sorted(keys)
        if all(isinstance(r[k],(float,int)) and not isinstance(r[k],bool) for r in records)}


def _vector_mean(records,key):
    n=len(records);return [sum(float(r[key][j]) for r in records)/n for j in range(len(records[0][key]))]


def _compact_representation(score):
    out={}
    for name,v in score.items():
        keys=('crps_mean_raw','crps_mean_standardized','energy','energy_distance','mean_error_standardized','crps_by_coordinate')
        out[name]={k:v[k] for k in keys}
        out[name]['coverage']={lev:{k:v['coverage'][lev][k] for k in
            ('coverage','coverage_by_coordinate','width_standardized')} for lev in ('80','90')}
    return out


def _joint(features,truth,scale):
    """Joint summaries supplement full167 energy; no synthetic class target."""
    x=features/scale;y=truth/scale
    def one(v):
        centered=v-v.mean(0);cov=centered.T@centered/len(v)
        block={n:float(cov[ix,ix].diag().sum()) for n,ix in diagnostics.BLOCKS.items()}
        pairs={a+'::'+b:float(torch.linalg.vector_norm(cov[ia,ib]))
            for i,(a,ia) in enumerate(diagnostics.BLOCKS.items()) for b,ib in list(diagnostics.BLOCKS.items())[i+1:]}
        return dict(block_variance_trace=block,cross_block_covariance_Frobenius=pairs,population_divisor=len(v))
    return dict(forecast=one(x),true_bag=one(y),training_scale_only=True,small_true_bag_descriptive=True)


def _task_errors(probe,features,truth,label,missing):
    state=probe['state'];w,b,mu,sd=(state[k] for k in ('weight','bias','mu','scale'))
    pred=(((features-mu)/sd)@w.T+b).argmax(1)
    real=(((truth-mu)/sd)@w.T+b).argmax(1)
    def one(p):
        wrong=p!=label;into=torch.zeros_like(wrong)
        for y in missing:into|=p==int(y)
        return dict(correct_mass=float((~wrong).double().mean()),
            wrong_to_original_U_mass=float((wrong&into).double().mean()),
            wrong_to_original_C_mass=float((wrong&~into).double().mean()))
    return dict(generated=one(pred),real=one(real),original_U_businesses=list(map(int,missing)),
        true_label_is_held_C=True,actual_query_U_pair_not_observed=True)


def _physical_ledger(latent,atomic,truth,legacy,paired=False):
    result=diagnostics.codec_trace(latent,atomic,legacy['codec'].encode,legacy['codec'].decode,
        truth_atomic=truth if paired else None)
    result['atomic_mean_by_coordinate']=atomic.mean((0,1)).cpu().tolist()
    result['atomic_zero_mass_by_coordinate']=(atomic==0).double().mean((0,1)).cpu().tolist()
    result['decoded_zero_direction_up_mass']=float((atomic[:,:,4]==0).double().mean())
    result['decoded_zero_direction_down_mass']=float((atomic[:,:,5]==0).double().mean())
    result['decoded_both_direction_zero_mass']=float(((atomic[:,:,4]==0)&(atomic[:,:,5]==0)).double().mean())
    result['integer_atomic']=bool((atomic==atomic.round()).all())
    if truth is not None:
        real_mean=truth.mean(0);delta=atomic.mean((0,1))-real_mean
        result['truth_atomic_mean_by_coordinate']=real_mean.cpu().tolist()
        result['atomic_mean_error_by_coordinate']=delta.cpu().tolist()
        if paired:
            result['paired_atomic_MSE_by_coordinate']=(atomic-truth[None]).square().mean((0,1)).cpu().tolist()
            result['paired_physical_errors_are_not_extra_proper_scores']=True
    return result


def _connection_score(latent,truth,scale,predicted,delta,variant):
    """Finite original scores, guarded in eight-connection chunks."""
    n=len(truth);c.require(n>0 and latent.shape==(M,n,12),'whole paired parent M64')
    rows=[];weighted=[]
    for first in range(0,n,PAIR_CHUNK):
        c.guard();stop=min(first+PAIR_CHUNK,n)
        value=diagnostics.connection_encoding_score(latent[:,first:stop],truth[first:stop],scale,
            target_pair_certificate=dict(passed=True,input_path='T',same_connection_pair=True,held_content_excluded=True))
        weighted.append((stop-first,value));rows.extend(value['per_connection'])
    scalar=('crps_mean_raw','crps_mean_standardized','energy','mean_error_standardized')
    mean=latent.mean(0);error=mean-truth
    analytic=predicted+delta if variant in ('K10P','K11P','K11Pperm') else predicted
    out=dict(M=M,connections=n,input_path='T',same_connection_pair=True,
        connection_equal_within_parent=True,**{k:sum(count*v[k] for count,v in weighted)/n for k in scalar},
        crps_by_coordinate=_vector_mean(rows,'crps_by_coordinate'),
        mean_error_by_coordinate=error.mean(0).cpu().tolist(),
        sample_mean_MSE_by_coordinate=error.square().mean(0).cpu().tolist(),
        sample_variance_by_coordinate=latent.var(0,unbiased=False).mean(0).cpu().tolist(),
        analytic_mean_error_by_coordinate=(analytic-truth).mean(0).cpu().tolist(),
        analytic_mean_MSE_by_coordinate=(analytic-truth).square().mean(0).cpu().tolist())
    out['coverage']={lev:dict(
        coverage=sum(count*v['coverage'][lev]['coverage'] for count,v in weighted)/n,
        width_standardized=sum(count*v['coverage'][lev]['width_standardized'] for count,v in weighted)/n,
        coverage_by_coordinate=[sum(float(r['coverage'][lev]['coverage_by_coordinate'][j]) for r in rows)/n for j in range(12)])
        for lev in ('80','90')}
    return out


def _reference(entry,risk,coordinates):
    """Caller supplied a registry entry already certified by the full contract."""
    marker=c.ROOT/entry['complete_path'];receipt=c.verify_receipt(marker)
    c.require(receipt.get('risk_fingerprint')==risk_adapter.fingerprint(risk)==entry['risk_fingerprint'],
        'compatible strict probe original risk')
    for p,h in (('path','sha256'),('metadata_path','metadata_sha256')):
        c.require(receipt['files'].get(entry[p])==entry[h],'probe direct accepted producer binding')
        c.checked(c.ROOT/entry[p],entry[h],'accepted strict probe byte identity')
    md=c.auth_json(c.ROOT/entry['metadata_path'],entry['metadata_sha256'],'accepted strict probe original sidecar')
    state=torch.load(c.checked(c.ROOT/entry['path'],entry['sha256'],'accepted strict probe'),map_location='cuda:0',weights_only=True)
    c.require(md['accepted'] and md['scope_id']==entry['scope_id'],'compatible strict probe role')
    for name in ('mu','scale'):c.require(torch.equal(state[name],coordinates[name]),'strict probe original coordinate '+name)
    return dict(state=state,metadata=dict(path=entry['path'],sha256=entry['sha256'],
        risk_fingerprint=entry['risk_fingerprint'],expected_objective=md['expected_objective'],
        historical_optimizer=md['optimizer'],original_metadata_path=entry['metadata_path'],
        original_metadata_sha256=entry['metadata_sha256']))


def _probe_job(cfg,role,content,reuse):
    key=(role['id'],content);business=int(cfg['content_labels'][content]);arm='probe-'+hashlib.sha256(content.encode()).hexdigest()[:12]
    src=asset_reader.post_visits(role,'source-post',[v for v in role['train_contents'] if v!=content],purpose='strict-probe-source-train')
    tar=asset_reader.post_visits(role,'C-post',[v for v in role['C_contents'] if cfg['content_labels'][v]!=business],purpose='strict-probe-target-train')
    risk=risk_adapter.probe_from_frames(role,src,tar,content,business)
    ref=(reuse or {}).get('probe_references',{}).get(key)
    old=(reuse or {}).get('probe_entries',{}).get(key)
    if old is not None:ref=_reference(old,risk,risk)
    return dict(role=role,content=content,business=business,arm=arm,risk=risk,reference=ref)


def _fit_probe(job,train):
    role,content,business,arm,risk=(job[k] for k in ('role','content','business','arm','risk'))
    entry=train.fit(role,arm,risk,risk,reference=job['reference'])
    state=torch.load(c.checked(c.ROOT/entry['path'],entry['sha256'],'newly accepted strict source probe'),map_location='cuda:0',weights_only=True)
    c.require(risk_adapter.fingerprint(risk)==entry['risk_fingerprint'],'strict probe risk after final seal')
    probe=dict(state=state,scope_audit=risk['audit'])
    record=dict(role_id=role['id'],content=content,business=business,entry=entry,scope_audit=risk['audit'])
    return content,probe,entry,record


def _attempt(root):
    accepted=root/'accepted.json'
    if c.fs(accepted).exists():return None,c.read(accepted)
    for i in range(1,10000):
        path=root/('attempt-'+str(i).zfill(4))
        if not c.fs(path).exists():c.fs(path).mkdir(parents=True);return path,None
    raise RuntimeError('KTA1 finite transfer attempt namespace exhausted')


def _parent_summary(rows):
    """Equal visits imply equal source deployments (four repeats each)."""
    out=dict(parents=len(rows),M_per_parent=M,parent_equal=True,task=_scalar_mean([r['task'] for r in rows]))
    out['representation']={block:dict(**_scalar_mean([r['representation'][block] for r in rows]),
        coverage={lev:_scalar_mean([r['representation'][block]['coverage'][lev] for r in rows]) for lev in ('80','90')})
        for block in ('ALL167','H96','T11','Q60')}
    pairs=[r['connection'] for r in rows if r['connection'] is not None]
    if pairs:
        out['connection']=_scalar_mean(pairs)
        for key in ('crps_by_coordinate','mean_error_by_coordinate','sample_mean_MSE_by_coordinate','sample_variance_by_coordinate',
                    'analytic_mean_error_by_coordinate','analytic_mean_MSE_by_coordinate'):
            out['connection'][key]=_vector_mean(pairs,key)
        out['connection']['coverage']={lev:_scalar_mean([r['coverage'][lev] for r in pairs]) for lev in ('80','90')}
        out['connection']['visit_equal_not_connection_pooled']=True
    else:out['connection']=None
    out['codec']=_scalar_mean([r['codec'] for r in rows])
    out['encoded_parent_mean_bag']=_scalar_mean([r['encoded_parent_mean_bag'] for r in rows])
    out['encoded_parent_mean_bag']['not_a_connection_conditional_law']=True
    return out


def _content(cfg,role,head,content,prepared,donors,probe,probe_entry,legacy,train,identity):
    key=hashlib.sha256((role['id']+'|'+head['id']+'|'+content).encode()).hexdigest()[:24]
    root=c.OUT/'transfer/contents'/key;directory,old=_attempt(root)
    if old is not None:
        marker=c.ROOT/old['complete_path'];record=c.verify_receipt(marker)
        c.require(record.get('scientific_identity')==identity and record['role_id']==role['id']
            and record['head_id']==head['id'] and record['content']==content,'exact complete transfer content reuse')
        return dict(old,reused_current=True)
    start=time.perf_counter();timings=[];rows=[];files=[];passed=False
    def phase(name,fn):
        c.guard();t=time.perf_counter();out=fn();torch.cuda.synchronize();c.guard()
        timings.append(dict(phase=name,seconds=time.perf_counter()-t));return out
    try:
        business=int(cfg['content_labels'][content]);summarize=legacy['gpu_representation'].summarize_views
        queries=dict(TP=asset_reader.target_atomic(role,'P',[content],side='pre',purpose='held-C-input'),
            TG=asset_reader.target_atomic(role,'G',[content],side='pre',purpose='held-C-input'),
            S=asset_reader.source_atomic(role,[content],purpose='source-training-pre'))
        c.require(queries['TP'].local_visit.nunique()==queries['TG'].local_visit.nunique()==4
            and queries['S'].local_visit.nunique()==8 and set(queries['S'].protocol)==set(role['sources']),
            'complete T4 and two-source4+4 held-content input capability')
        clouds={};supports=[];identities={};features={};audit={}
        for path in ('T','S'):
            pq=queries['TP'] if path=='T' else queries['S'];gq=queries['TG'] if path=='T' else queries['S']
            seedkey=role['id']+'|'+content+'|KTA1-transfer'
            purpose='KTA1-transfer-M64-'+path
            bundle=phase('generate-'+path+'-P-fourcells',lambda:kernel.generate_bundle(prepared['P'],pq,M,purpose,seedkey,
                guard=c.guard,return_details=True))
            bundle['K11Pperm']=phase('generate-'+path+'-PERM',lambda:kernel.generate(prepared['P'],pq,'K11Pperm',M,purpose,seedkey,
                guard=c.guard,return_details=True))
            for variant in ('K00G','K11G'):
                bundle[variant]=phase('generate-'+path+'-'+variant,lambda v=variant:kernel.generate(prepared['G'],gq,v,M,purpose,seedkey,
                    guard=c.guard,return_details=True))
            for variant in VARIANTS:
                atom,ga,detail=bundle[variant];q=gq if variant.endswith('G') else pq;values=[];visits=[];positions={};protocols={}
                for visit,ix in q.groupby('local_visit',sort=True).indices.items():
                    c.guard();ix=list(map(int,ix));index=torch.tensor(ix,device='cuda',dtype=torch.long)
                    values.append(summarize(atom[:,index])[0]);visits.append(str(visit));positions[str(visit)]=ix
                    protocols[str(visit)]=str(q.iloc[ix[0]].protocol) if path=='S' else role['target']
                x=torch.stack(values);name=path+'::'+variant
                clouds[name]=dict(features=x,visits=visits,positions=positions,protocols=protocols,atomic=atom,details=detail)
                features[name]=dict(features=x,visits=visits,protocols=protocols)
                identities[name]={k:tensor_identity(v) for k,v in dict(features=x,latent=detail['latent'],atomic=atom).items()}
                audit[name]=ga
            for kind,q in (('P',pq),('G',gq)):
                model=prepared[kind]['pool']['full_model'];trainq=legacy['center'].inputs(donors[kind],True)
                for visit,ix in q.groupby('local_visit',sort=True).indices.items():
                    qq=legacy['center'].inputs(q.iloc[ix],True)
                    support=phase('input-'+path+'-'+kind,lambda:diagnostics.input_support(trainq,qq,model['mean'],model['scale']))
                    supports.append(dict(path=path,kind=kind,parent=str(visit),**support))
        # Only the access forecasts persist; duplicated connection tensors are
        # committed by value SHA, then kept live until all post-truth rechecks.
        predicted_bytes=sum(v['features'].numel()*8 for v in features.values())
        disk_guard(predicted_bytes+8*1024**2)
        forecast=directory/'Z167-M64.pt';train.save(forecast,features)
        commit=directory/'forecast-identities.json';c.immutable(commit,dict(passed=True,identities=identities,
            role_id=role['id'],head=head,content=content,M=M,variants=VARIANTS,source_only=True,
            latent_atomic_retention='live until post-truth SHA verification; then reproducible from frozen seeds/kernel',
            seed_key=seedkey,purpose_by_path={p:'KTA1-transfer-M64-'+p for p in ('T','S')},
            probe=probe_entry,scientific_identity=identity))
        supportpath=directory/'input-support.json';c.immutable(supportpath,dict(passed=True,records=supports,post_or_label_used=False))
        auditpath=directory/'kernel-audits.json';c.immutable(auditpath,dict(passed=True,records=audit))
        files=[forecast,commit,supportpath,auditpath]
        barrier=directory/'predictions-complete.json'
        c.seal(barrier,files,role_id=role['id'],head_id=head['id'],held_contents=[content],labels_read=False,
            M_per_parent=M,scientific_identity=identity,all_forecasts_committed_before_truth=True)
        files.append(barrier)
        truth=phase('held-C-post-after-seal',lambda:asset_reader.post_visits(role,'C-post',[content],purpose='held-C-score',barrier=c.descriptor(barrier)))
        real=torch.tensor(truth[asset_reader.POS].to_numpy(dtype='float64'),device='cuda',dtype=torch.float64)
        paired=phase('held-C-paired-atomic-after-seal',lambda:asset_reader.target_atomic(role,'P',[content],side='post',
            purpose='score-held-C-paired',barrier=c.descriptor(barrier)))
        group_post=phase('held-C-group-atomic-after-seal',lambda:asset_reader.target_atomic(role,'G',[content],side='post',
            purpose='score-held-C-anonymous',barrier=c.descriptor(barrier)))
        c.require(queries['TP'][['content_token','local_visit']].reset_index(drop=True).equals(
            paired[['content_token','local_visit']].reset_index(drop=True)),'same original paired file/filter/order')
        # Truth bags use equal parent mass, avoiding connection-count weighting.
        atomic_bags={};encoded_bags={}
        for kind,frame in (('P',paired),('G',group_post)):
            real_visits=[torch.tensor(frame.iloc[ix][asset_reader.ATOMIC].to_numpy(dtype='float64'),device='cuda')
                for _,ix in frame.groupby('local_visit',sort=True).indices.items()]
            atomic_bags[kind]=torch.stack([v.mean(0) for v in real_visits])
            # Encode each actual connection before averaging. encode(mean(atom))
            # is not interchangeable with mean(encode(atom)).
            encoded_bags[kind]=torch.stack([legacy['codec'].encode(v).mean(0) for v in real_visits])
        for path in ('T','S'):
            for variant in VARIANTS:
                cloud=clouds[path+'::'+variant];detail=cloud['details'];kind='G' if variant.endswith('G') else 'P'
                for j,visit in enumerate(cloud['visits']):
                    c.guard();index=torch.tensor(cloud['positions'][visit],device='cuda',dtype=torch.long)
                    x=cloud['features'][j];latent=detail['latent'][:,index];atom=cloud['atomic'][:,index]
                    paired_scope=path=='T' and kind=='P'
                    real_atom=torch.tensor(paired.iloc[cloud['positions'][visit]][asset_reader.ATOMIC].to_numpy(dtype='float64'),device='cuda') \
                        if paired_scope else atomic_bags[kind]
                    rep=phase('Z167-'+path+'-'+variant,lambda:diagnostics.representation_score(x,real,probe['state']['scale']))
                    task=phase('task-'+path+'-'+variant,lambda:diagnostics.task_projection(probe,x,real,label=business))
                    joint=phase('joint-'+path+'-'+variant,lambda:_joint(x,real,probe['state']['scale']))
                    physical=phase('codec-'+path+'-'+variant,lambda:_physical_ledger(latent,atom,real_atom,legacy,paired=paired_scope))
                    encoded_bag=phase('encoded-parent-mean-bag-'+path+'-'+variant,
                        lambda:diagnostics.distribution_score(latent.mean(1),encoded_bags[kind],prepared[kind]['pool']['full_model']['zscale']))
                    encoded_bag.update(statistic='mean(raw12-encoding) within each parent',M_per_parent=M,
                        equal_true_parent_bag=4,not_a_connection_conditional_law=True,
                        arbitrary_source_or_G_connection_pairing=False)
                    connection=None
                    if paired_scope:
                        encoded=legacy['codec'].encode(real_atom)
                        connection=phase('encoded-pair-'+variant,lambda:_connection_score(latent,encoded,prepared['P']['pool']['full_model']['zscale'],
                            detail['predicted'][index],detail['delta'][index],variant))
                    rows.append(dict(path=path,variant=variant,parent=visit,source_deployment=cloud['protocols'][visit],
                        role_id=role['id'],role_target=role.get('actual_target',role.get('excluded_deployment')),
                        query_deployment=role['target'],head_id=head['id'],family=head['family'],content=content,business=business,
                        M=M,parent_mass=1/len(cloud['visits']),representation=_compact_representation(rep),task=task,
                        errors=_task_errors(probe,x,real,business,role['missing']),joint=joint,codec=physical,connection=connection,
                        encoded_parent_mean_bag=encoded_bag,
                        physical_pairing_used=paired_scope,source_pairing_never_inferred=True))
        # Fail closed if any live prediction was changed after seeing truth.
        for name,cloud in clouds.items():
            observed={k:tensor_identity(v) for k,v in dict(features=cloud['features'],latent=cloud['details']['latent'],atomic=cloud['atomic']).items()}
            c.require(observed==identities[name],'all committed prediction tensors unchanged after truth')
        summary=[]
        for path in ('T','S'):
            for variant in VARIANTS:
                selected=[r for r in rows if r['path']==path and r['variant']==variant]
                summary.append(dict(path=path,variant=variant,role_id=role['id'],head_id=head['id'],family=head['family'],
                    content=content,business=business,query_deployment=role['target'],**_parent_summary(selected)))
        result=directory/'results.json';disk_guard(4*1024**2)
        c.immutable(result,dict(passed=True,version=VERSION,scientific_identity=identity,parent_equal=True,
            source_deployment_equal=True,content_equal_downstream=True,per_parent=rows,records=summary,
            prediction_SHA_unchanged_after_truth=True,full_raw_connection_arrays_duplicated_on_disk=False))
        times=directory/'timing.json';c.immutable(times,dict(passed=True,role_id=role['id'],head_id=head['id'],content=content,
            seconds=time.perf_counter()-start,phases=timings,new_classifier_fits=0,new_probe_fits=0))
        files.extend([result,times]);marker=directory/'complete.json'
        c.seal(marker,files,role_id=role['id'],head_id=head['id'],content=content,scientific_identity=identity,
            parent_rows=len(rows),cells=len(summary),source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        accepted=dict(passed=True,role_id=role['id'],head_id=head['id'],content=content,complete_path=c.rel(marker),
            complete_sha256=c.sha(marker),results_path=c.rel(result),results_sha256=c.sha(result),
            parent_rows=len(rows),cells=len(summary),seconds=time.perf_counter()-start,reused_current=False)
        c.immutable(root/'accepted.json',accepted);passed=True;return accepted
    except BaseException as exc:
        c.write(directory/'stop-record.json',dict(passed=False,role_id=role['id'],head_id=head['id'],content=content,
            error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),seconds=time.perf_counter()-start,
            new_business_fits=0,prediction_commit_preserved=c.fs(directory/'predictions-complete.json').exists()))
        raise


def run(cfg,legacy,train,reuse=None):
    """Complete registered960 heads, sharing12 strict probes per source task."""
    c.science_authorized();c.require(len(cfg['source_tasks'])==120 and cfg['calibration_heads']==960
        and cfg['probe_definitions']==1440,'fixed complete source design')
    identity=_code_identity(cfg);start=time.perf_counter();content_entries=[];probe_entries=[];head_entries=[];pool_entries=[];completed=False
    directory=c.OUT/'transfer';c.fs(directory).mkdir(parents=True,exist_ok=True)
    definition=directory/'definition.json'
    c.immutable(definition,dict(passed=True,version=VERSION,scientific_identity=identity,
        heads=960,contents=2880,probe_count=1440,P_G_pools=1920,parent_rows=241920,
        variants=VARIANTS,M=M,aggregation='connection->parent->deployment->content equal',
        raw_arrays_retained=False,free_disk_reserve_GiB=50,source_query_allowed=False,H_allowed=False,
        encoded_parent_mean_bag='M64 mean-latent by query-parent versus4 equal true means of per-connection encoded post; not paired connection law',
        query_pre_allowed=False,target_U_training_numeric_allowed=False))
    def checkpoint():
        c.write(directory/'registry.json',dict(passed=True,scientific_identity=identity,heads=head_entries,
            contents=content_entries,probes=probe_entries,pools=pool_entries,elapsed_seconds=time.perf_counter()-start,
            source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0))
    try:
        for role in cfg['source_tasks']:
            c.guard();models={}
            contents=sorted(role['C_contents'])
            # Readers are used only by the controller. The four persistent
            # workers receive already constructed immutable legal risks.
            for first in range(0,len(contents),4):
                jobs=[_probe_job(cfg,role,v,reuse) for v in contents[first:first+4]]
                result=train.POOL.map(lambda job:_fit_probe(job,train),jobs)
                for content,probe,entry,record in result:
                    models[content]=(probe,entry);probe_entries.append(record)
                checkpoint()
            for head in cfg['scope_dag'][role['id']]['heads']:
                c.guard();prepared={};donors={};head_start=time.perf_counter()
                for kind in ('P','G'):
                    pool,record=asset_reader.get_pool(role,kind,head['train_contents'])
                    a,_=asset_reader.calibration(role,kind,head['train_contents']);donors[kind]=a
                    prepared[kind]=kernel.prepare(pool,a,legacy,guard=c.guard)
                    pool_entries.append(dict(role_id=role['id'],head_id=head['id'],kind=kind,record=record,
                        preparation=prepared[kind]['audit']))
                selected=[]
                for content in sorted(head['held_contents']):
                    probe,entry=models[content]
                    value=_content(cfg,role,head,content,prepared,donors,probe,entry,legacy,train,identity)
                    selected.append(value);content_entries.append(value);checkpoint()
                headpath=directory/'heads'/(hashlib.sha256(head['id'].encode()).hexdigest()[:24]+'.json')
                c.immutable(headpath,dict(passed=True,role_id=role['id'],head=head,scientific_identity=identity,
                    content_entries=selected,seconds=time.perf_counter()-head_start))
                head_entries.append(c.descriptor(headpath));checkpoint()
                c.progress('transfer-head-complete',role_id=role['id'],head_id=head['id'],
                    completed_heads=len(head_entries),total_heads=960,elapsed_seconds=time.perf_counter()-start)
                clock=getattr(c,'_clock',None)
                if clock is not None and hasattr(clock,'update'):clock.update('transfer',len(head_entries),960,time.perf_counter()-start)
                del prepared,donors
            asset_reader.clear_cache();train.POOL.scope_cleanup('transfer-'+role['id'])
            del models
        c.require(len(head_entries)==960 and len(content_entries)==2880 and len(probe_entries)==1440
            and len(pool_entries)==1920,'complete all scopes, no silently skipped roles')
        checkpoint();summary=directory/'summary.json'
        c.immutable(summary,dict(passed=True,scientific_identity=identity,heads=960,contents=2880,strict_probes=1440,
            parent_rows=sum(v['parent_rows'] for v in content_entries),cells=sum(v['cells'] for v in content_entries),
            P_G_pools=1920,new_probe_fits=sum(v['entry']['new_fit'] for v in probe_entries),
            reused_probe_endpoints=sum(v['entry']['reused'] for v in probe_entries),
            new_Ridge_centers=sum(v['record'].get('new_center_fits',0) for v in pool_entries),
            seconds=time.perf_counter()-start,source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0))
        marker=directory/'complete.json';c.seal(marker,[definition,directory/'registry.json',summary,*[c.ROOT/v['path'] for v in head_entries]],
            complete_source_transfer_ledger=True,scientific_identity=identity,H_reads=0,query_pre_reads=0)
        completed=True
        return dict(passed=True,complete=c.descriptor(marker),summary=c.read(summary))
    finally:
        if not completed:checkpoint()


def engineering():
    """Artificial-only SHA, parent mass and no-pair-path checks."""
    c.require(torch.cuda.is_available(),'transfer engineering requires CUDA')
    x=torch.arange(64*167,device='cuda',dtype=torch.float64).reshape(64,167)
    before=tensor_identity(x);copy=x.clone();c.require(tensor_identity(copy)==before,'tensor SHA by value, independent allocation')
    copy[0,0]+=1;c.require(tensor_identity(copy)!=before,'post-truth prediction mutation is detected')
    a=[dict(score=1.,count=2),dict(score=3.,count=100)]
    c.require(_scalar_mean(a)['score']==2.,'equal parents do not use unequal connection counts')
    conditional=[torch.tensor([0.,2.],device='cuda',dtype=torch.float64),torch.tensor([8.,10.],device='cuda',dtype=torch.float64)]
    perparent=sum(float((v[:,None]-v[None]).abs().mean()) for v in conditional)/2
    mixture=torch.cat(conditional);pooled=float((mixture[:,None]-mixture[None]).abs().mean())
    c.require(perparent!=pooled,'conditional self pairs cannot be replaced by pooled parent mixture')
    return dict(passed=True,synthetic_only=True,mutation_detection=True,equal_parent_not_connection_weighted=True,
        per_parent_not_mixture=True,new_fits=0,H_reads=0,source_query_reads=0,query_pre_reads=0)


def report_summary():
    """Read sealed JSON only; complete-scope descriptive tables, no new score."""
    directory=c.OUT/'transfer';done=c.verify_receipt(directory/'complete.json')
    c.require(done.get('complete_source_transfer_ledger') is True,'only complete960-head transfer gets scientific summary')
    registry=c.read(directory/'registry.json');c.require(len(registry['contents'])==2880,'all calibration content cells')
    allrows=[]
    for item in registry['contents']:
        c.guard();marker=c.verify_receipt(c.ROOT/item['complete_path'])
        c.require(marker['files'].get(item['results_path'])==item['results_sha256'],'accepted transfer scores directly bound')
        value=c.auth_json(c.ROOT/item['results_path'],item['results_sha256'],'already computed transfer layer records')
        c.require(value['parent_equal'] and value['prediction_SHA_unchanged_after_truth'],'original conditional scores and commit')
        allrows.extend(value['records'])
    c.require(len(allrows)==40320,'960 heads x3 content x2 paths x7 outputs')
    def measures(row):
        value={k:float(row['task'][k]) for k in ('expected_CE','real_CE','signed_CE_gap','mean_position_B','Jensen_J',
            'expected_margin','real_margin','generated_correct_mass','real_correct_mass')}
        for block in ('ALL167','H96','T11','Q60'):
            for key in ('crps_mean_standardized','energy','energy_distance','mean_error_standardized'):
                value[block+'::'+key]=float(row['representation'][block][key])
        for key in ('crps_mean_standardized','energy','mean_error_standardized'):
            value['encoded_parent_mean_bag::'+key]=float(row['encoded_parent_mean_bag'][key])
        if row['connection'] is not None:
            for key in ('crps_mean_standardized','energy','mean_error_standardized'):
                value['encoded::'+key]=float(row['connection'][key])
        return value
    groups=defaultdict(list);pair={};pathpair={}
    for row in allrows:
        groups[(row['family'],row['path'],row['variant'])].append(measures(row))
        pair.setdefault((row['role_id'],row['content'],row['path'],row['variant']),{})[row['family']]=measures(row)
        pathpair.setdefault((row['role_id'],row['head_id'],row['content'],row['variant']),{})[row['path']]=measures(row)
    descriptions=[]
    for (family,path,variant),rows in sorted(groups.items()):
        c.require(len(rows)==1440,'equal120 roles x12 held contents in each family/path/kernel')
        descriptions.append(dict(family=family,path=path,variant=variant,role_content_occurrences=len(rows),
            average=_scalar_mean(rows),descriptive_only=True,independent_sample_claim=False))
    def difference(a,b):return {k:float(a[k])-float(b[k]) for k in a.keys()&b.keys()}
    businessdiff=defaultdict(list);inputdiff=defaultdict(list)
    for (sid,content,path,variant),values in pair.items():
        c.require(set(values)=={'MIX','LOBO'},'same held content has exactlyboth training regimes')
        businessdiff[(path,variant)].append(difference(values['LOBO'],values['MIX']))
    for (sid,head,content,variant),values in pathpair.items():
        c.require(set(values)=={'T','S'},'same head/content has exactlyboth input paths')
        inputdiff[variant].append(difference(values['S'],values['T']))
    value=dict(passed=True,metadata_and_existing_scores_only=True,new_model_fits=0,new_predictions=0,new_scoring=0,
        cells=40320,content_cells=2880,source_query_or_H_read=False,descriptive=descriptions,
        LOBO_minus_MIX=[dict(path=p,variant=v,matched_role_content_occurrences=len(rows),average=_scalar_mean(rows))
            for (p,v),rows in sorted(businessdiff.items())],
        S_minus_T=[dict(variant=v,matched_head_content_occurrences=len(rows),average=_scalar_mean(rows))
            for v,rows in sorted(inputdiff.items())],
        uncertainty='No iid test treats tasks/repetitions or generated views as independent; these are descriptive paired ledgers.',
        U_kernel_limit='Held-C business-out proxy only; source-query-pre and actualH-pre were not observed.')
    target=directory/'descriptive-summary.json';disk_guard(8*1024**2);c.immutable(target,value)
    lines=['# KTA1：完整源内条件核迁移诊断账本','',
        '本表读取已封存的960头、2880内容单元、40320条路径/核单元，未重新生成、预测、评分或拟合。',
        '每个输入父访问各自形成M64条件分布，先评分再访问等权；两源各四次访问，因此部署也等权。最终表在角色及其12个held内容上等权。','',
        '|训练范围|输入|核|CRPS(std)|Energy|CE生成−真实|均值位置B|Jensen J|',
        '|---|---|---|---:|---:|---:|---:|---:|']
    for row in descriptions:
        avg=row['average'];lines.append('|'+ '|'.join([row['family'],row['path'],row['variant'],
            *[f'{avg[k]:.6f}' for k in ('ALL167::crps_mean_standardized','ALL167::energy','signed_CE_gap','mean_position_B','Jensen_J')]])+'|')
    lines.extend(['','CRPS、energy越小表示相应经验分布评分更好；CE差和B带符号，不能把负数自动等同于真实query分类收益。',
        '相同held内容的LOBO−MIX与同核S−T成对账本见descriptive-summary.json。连接编码误差只使用T路径的P候选；S和匿名G没有逐连接对应。',
        '这些是描述性迁移账本，不把多次任务、重复或M64视图当作独立样本。完整业务主比较由另行封存的source-query-post分类评价回答。',
        '本轮没有query-pre或实际H-pre，因此没有直接检验真实U入口的条件概率核。',''])
    report=directory/'diagnostic-report.md';c.atomic(report,'\n'.join(lines).encode('utf8'))
    receipt=directory/'descriptive-summary-complete.json';c.seal(receipt,[directory/'complete.json',target,report],
        existing_scores_only=True,new_fits=0,new_predictions=0,new_scoring=0)
    return dict(passed=True,summary=c.descriptor(target),report=c.descriptor(report),complete=c.descriptor(receipt))
