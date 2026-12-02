"""Q4 finite fitting: shared fusion A assets, then fully trainable post-only B."""
from collections import Counter
from pathlib import Path
from time import perf_counter

import pandas  # noqa: F401 -- required native import order
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_stage1.splits import weights
from eval.proxytracer_ptt_full import common as c,field_codec,graphs
from eval.proxytracer_ptt_full.contract import FIELDS,EXPERT_FIELDS
from eval.proxytracer_ptt_full.ssl_views import make_ssl_masks
from eval.proxytracer_ptt_full.fit import _save_torch,_assert_sources_unchanged
from eval.proxytracer_ptt_full.pipeline import RECIPES
from eval.proxytracer_ptt_full.schedules import stage_a_schedule,stage_b_schedule
from .runtime import ROOT,OUT,read_ref

SCHEMA='PTT-Q4-fusion-snapshot-v1'


def state(model,encoder_only=False):
    return {k:v.detach().cpu().clone() for k,v in model.state_dict().items()
            if not encoder_only or not k.startswith(('aggregator.','stat_direct.'))}


def source_manifest(home,guard):
    paths=[]
    for package in ('proxytracer_ptt_q4','proxytracer_ptt_q3','proxytracer_ptt_full'):
        paths.extend((ROOT/'eval'/package).glob('*.py'))
    paths.extend(ROOT/'eval'/p for p in ['proxytracer_stage1/splits.py','proxytracer_baseline/features.py',
        'proxytracer_stage1/post_data.py'])
    paths.extend(c.UPSTREAM/p for p in ['models/FieldEmbedding.py','models/ProtocolTreeGAttention_le.py',
        'models/SparseProtocolTreeGAttention.py','utils/pyg_batch_utils.py','Data/fields_embedding_configs_v1.yaml'])
    entries=[]
    for path in sorted(set(paths)):
        guard();live=c.desc(path);dest=home/'source-snapshot'/live['path']
        c.fs(dest.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(dest).open('xb') as f:f.write(c.fs(path).read_bytes())
        archived=c.desc(dest);c.require(live['sha256']==archived['sha256'],'exact Q4 source archive')
        entries.append(dict(live=live,archived=archived))
    semantic=dict(files=[e['live'] for e in entries],upstream_revision=c.REVISION,
        torch=torch.__version__,cuda=torch.version.cuda,pandas=pandas.__version__,pyarrow=pyarrow.__version__)
    value=dict(passed=True,files=entries,semantic=semantic,source_sha256=c.digest(semantic),frozen_before_training=True)
    return value,c.put(home/'source-manifest.json',value)


def views(reader,indices,codec,scale,phase,step,seed):
    sides=('pre','post') if phase=='A' else ('post',)
    raw={side:reader.batch(indices,side,codec) for side in sides}
    rows=[reader.train[i] for i in indices]
    stats={side:reader.stats_rows(rows,side,scale,split='train') for side in sides}
    order=('pre','post','pre','post') if phase=='A' else ('post',)
    result,ci,cv=[],[],[]
    for number,side in enumerate(order):
        view,conn,parent=raw[side]
        item=dict(field_values=view['field_values'],presence=view['presence'],stat178=stats[side])
        if phase=='A':
            masks=make_ssl_masks(view['observed'],FIELDS,EXPERT_FIELDS,
                seed=seed+300000,view_id=f'A-step{step}-view{number}')
            item['ssl_mask']={name:masks['field_mask'][:,j] for j,name in enumerate(FIELDS)}
        result.append(item);ci.append(conn);cv.append(parent)
    return result,ci,cv


def _prepare(reader,home,require_pre):
    reader.set_phase('A' if require_pre else 'B')
    codec=reader.prepare_raw(require_pre)
    scale=reader.fit_stat_scale()
    # Numerical pre is loaded only by the explicit Stage A preparation.
    if require_pre:
        for row in reader.train:reader.stats_raw(row,'pre',split='train')
    cfg,vocab=field_codec.write_model_files(codec,home/'codec-files')
    return codec,scale,cfg,vocab


def _targets(reader):
    rows=reader.train;contents=sorted({r['content_id'] for r in rows})
    y,ce=weights(rows,reader.scope['classes'],reader.scope['label'])
    _,ssl=weights(rows,contents,'url');codes={v:i for i,v in enumerate(contents)}
    return (torch.tensor(y,device='cuda',dtype=torch.long),torch.tensor(ce,device='cuda',dtype=torch.float32),
        torch.tensor(ssl,device='cuda',dtype=torch.float32),
        torch.tensor([codes[r['content_id']] for r in rows],device='cuda',dtype=torch.long))


def produce_a(reader,recipe,seed,*,home,engineering=False,steps=None):
    from .model import build_fusion_model,build_fusion_transport
    from .trainer import train_step_fusion
    c.require(reader.arm=='Full-P' and recipe in RECIPES,'explicit paired fusion A')
    c.require((engineering and type(steps) is int and steps>0) or (not engineering and steps is None),'finite A pilot or full A100')
    clock=reader.clock;clock.guard();started=perf_counter();home=Path(home)
    c.fs(home).mkdir(parents=True,exist_ok=False)
    source,sref=source_manifest(home,clock.guard)
    codec,scale,cfg,vocab=_prepare(reader,home,True)
    refs=reader.input_references(require_pre=True)
    context=dict(schema='PTT-Q4-task-independent-A-v1',train_ids=[r['session_id'] for r in reader.train],
        recipe=recipe,seed=seed,codec_sha256=c.digest(codec),stat_scale_sha256=c.digest(scale),
        source_sha256=source['source_sha256'],input_references=refs,engineering=engineering,
        epochs=100,step_limit=steps,temperature=.2,microbatch=2048,representation=192)
    identity=c.digest(context);c.put(home/'identity.json',context)
    torch.manual_seed(seed);model=build_fusion_model(cfg,vocab,graphs.build_graphs(),5)
    torch.manual_seed(seed+200000);transport=build_fusion_transport()
    model.aggregator.requires_grad_(False);model.stat_direct.requires_grad_(False)
    opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad]+list(transport.parameters()),
                         lr=recipe['lr_a'],weight_decay=recipe['weight_decay'])
    torch.manual_seed(seed+600000)
    y,ce,mass,codes=_targets(reader);schedule=stage_a_schedule(reader.train,seed+400000,100)
    rows=[];t0=perf_counter()
    for count,batch in enumerate(schedule):
        if steps is not None and count>=steps:break
        clock.guard();idx=batch['indices'];pick=torch.tensor(idx,device='cuda');n=len(idx)
        vv,ci,cv=views(reader,idx,codec,scale,'A',count,seed)
        result=train_step_fusion(model,transport,vv,ci,cv,n,codes[pick],mass[pick]*batch['mass_multiplier'],
            y[pick],ce[pick]*batch['mass_multiplier'],'Full-P',opt,phase='A',microbatch=2048,
            execution='two_pass',clip_norm=5.,guard=clock.guard)
        rows.append(dict(loss=result['loss'],audit=result['audit']))
        clock.progress('Q4-A',inner=reader.inner_repeat,recipe=recipe['id'],completed_steps=count+1,
                       planned_steps=len(schedule),loss=result['loss'],engineering=engineering)
    timing=perf_counter()-t0
    c.require(len(rows)==(steps if engineering else len(schedule)),'requested A work completed')
    serial=[]
    payload=dict(schema='PTT-Q4-fusion-A-v1',encoder=state(model,True),transport=state(transport),
        context=context,identity_sha256=identity,codec=codec,stat_scale=scale,
        reusable_for_production=not engineering,completed_steps=len(rows))
    asset=_save_torch(home/'asset.pt',payload,guard=clock.guard,stats=serial)
    _assert_sources_unchanged(source,clock.guard)
    complete=c.put(home/'complete.json',dict(passed=True,schema='PTT-Q4-A-complete-v1',
        identity_context=context,identity_sha256=identity,source=sref,asset=asset,codec=codec,stat_scale=scale,
        input_references=refs,physical_A_updates=len(rows),production_complete=not engineering,
        step_audits=rows,train_seconds=timing,seconds=perf_counter()-started,serialization=serial))
    return dict(complete=complete,asset=asset,model=model,codec=codec,stat_scale=scale,source=sref,
                train_seconds=timing,steps=len(rows))


def fit_b(reader,recipe,seed,*,home,points=None,init=None,engineering=False,steps=None):
    from .model import build_fusion_model,reset_fusion_head
    from .trainer import train_step_fusion
    c.require(recipe in RECIPES and reader.arm in ('Full-SUP','Full-P'),'registered Q4 B program')
    allowed=(20,50,100) if reader.arm=='Full-P' else (40,100,200)
    points=tuple(points or allowed)
    c.require(points==tuple(sorted(set(points))) and (engineering or set(points)<=set(allowed)),'registered B epochs')
    c.require(engineering or steps is None,'no shortened production B')
    c.require((init is not None)==(reader.arm=='Full-P'),'Pair gets fusion A only')
    clock=reader.clock;started=perf_counter();clock.guard();home=Path(home)
    c.fs(home).mkdir(parents=True,exist_ok=False);source,sref=source_manifest(home,clock.guard)
    codec,scale,cfg,vocab=_prepare(reader,home,False)
    refs=reader.input_references(require_pre=False)
    torch.manual_seed(seed);model=build_fusion_model(cfg,vocab,graphs.build_graphs(),len(reader.scope['classes']))
    if init:
        accepted=read_ref(init['complete']);path=ROOT/accepted['asset']['path']
        c.require(c.file_hash(path,clock.guard)==accepted['asset']['sha256'],'exact fusion A payload')
        payload=torch.load(c.fs(path),map_location='cpu',weights_only=True);a=payload['context']
        c.require(a==accepted['identity_context'] and payload['identity_sha256']==c.digest(a),'bound A identity')
        c.require(a['train_ids']==[r['session_id'] for r in reader.train] and a['recipe']==recipe and a['seed']==seed
            and a['codec_sha256']==c.digest(codec) and a['stat_scale_sha256']==c.digest(scale),'same A/B members and coordinates')
        c.require(engineering or payload['reusable_for_production'],'engineering A cannot initialize production B')
        current=model.state_dict();expected=state(model,True)
        c.require(set(payload['encoder'])==set(expected),'same complete fusion encoder state')
        current.update(payload['encoder']);model.load_state_dict(current,strict=True)
    reset_fusion_head(model,seed+500000)
    model.requires_grad_(True)
    opt=torch.optim.AdamW(model.parameters(),lr=recipe['lr_b'],weight_decay=recipe['weight_decay'])
    context=dict(schema='PTT-Q4-B-identity-v1',scope_id=reader.scope['id'],inner_repeat=reader.inner_repeat,
        arm=reader.arm,train_ids=[r['session_id'] for r in reader.train],seed=seed,recipe=recipe,
        points=list(points),engineering=engineering,step_limit=steps,codec_sha256=c.digest(codec),
        stat_scale_sha256=c.digest(scale),source_sha256=source['source_sha256'],input_references=refs,
        initialization=None if init is None else init['complete'],model='PTT128-STAT64-direct178',microbatch=2048)
    identity=c.digest(context);c.put(home/'identity.json',context)
    y,mass,ssl,codes=_targets(reader);torch.manual_seed(seed+610000)
    schedule=stage_b_schedule(reader.train,seed+410000,max(points));per_epoch=sum(x['epoch']==0 for x in schedule)
    results=[];snapshots={};serial=[];diagnostics=[];t0=perf_counter()
    for count,batch in enumerate(schedule):
        if steps is not None and count>=steps:break
        clock.guard();idx=batch['indices'];pick=torch.tensor(idx,device='cuda')
        vv,ci,cv=views(reader,idx,codec,scale,'B',count,seed)
        result=train_step_fusion(model,None,vv,ci,cv,len(idx),codes[pick],ssl[pick],
            y[pick],mass[pick]*batch['mass_multiplier'],reader.arm,opt,phase='B',microbatch=2048,
            execution='two_pass',clip_norm=5.,guard=clock.guard)
        results.append(dict(loss=result['loss'],audit=result['audit']))
        epoch=batch['epoch']+1
        if batch['batch']+1==per_epoch and (epoch==1 or epoch%10==0 or epoch in points):
            key=str(epoch)
            snapshots[key]=_save_torch(home/'snapshots'/(key+'.pt'),dict(schema=SCHEMA,model=state(model),codec=codec,
                stat_scale=scale,classes=list(reader.scope['classes']),identity_context=context,identity_sha256=identity,
                epoch=epoch,completed_steps=count+1,pure_post_inference=True,contains_pre_values=False,
                contains_transport=False,engineering=engineering),guard=clock.guard,stats=serial)
            diagnostics.append(training_eval(model,reader,codec,scale,clock))
            diagnostics[-1]['epoch']=epoch
        clock.progress('Q4-B',scope=reader.scope['id'],arm=reader.arm,inner=reader.inner_repeat,recipe=recipe['id'],
            completed_steps=count+1,planned_steps=len(schedule),loss=result['loss'],engineering=engineering)
    c.require(len(results)==(steps if engineering else len(schedule)),'requested B work completed')
    _assert_sources_unchanged(source,clock.guard)
    complete=c.put(home/'complete.json',dict(passed=True,schema='PTT-Q4-B-complete-v1',identity_context=context,
        identity_sha256=identity,source=sref,codec=codec,stat_scale=scale,model_config=c.desc(cfg),vocabulary=c.desc(vocab),
        snapshots=snapshots,training_diagnostics=diagnostics,physical_B_updates=len(results),physical_A_updates=0,
        production_complete=not engineering,step_audits=results,train_seconds=perf_counter()-t0,
        seconds=perf_counter()-started,serialization=serial,validation_reads=0,test_reads=0,pre_B_reads=0))
    return dict(complete=complete,model=model,codec=codec,stat_scale=scale,step_audits=results)


def training_eval(model,reader,codec,scale,clock):
    from .model import forward_visits
    from eval.proxytracer_ptt_q2.scoring import _rows_metrics
    mode=model.training;model.eval();before={k:v.detach().clone() for k,v in model.named_buffers()};records=[]
    with torch.inference_mode():
        for first in range(0,len(reader.train),30):
            rows=reader.train[first:first+30]
            view,ci,cv=reader.batch_rows(rows,'post',codec,split='train')
            view['stat178']=reader.stats_rows(rows,'post',scale,split='train')
            logits,_=forward_visits(model,view,ci,cv,len(rows),guard=clock.guard)
            probability=logits.double().softmax(-1).cpu().tolist()
            for row,z,p in zip(rows,logits.double().cpu().tolist(),probability):
                records.append(dict(session_id=row['session_id'],logits=z,probabilities=p))
    c.require(all(torch.equal(before[k],v) for k,v in model.named_buffers()),'training eval does not modify BN')
    model.train(mode)
    byid={r['session_id']:r for r in reader.train}
    metrics=_rows_metrics(records,reader.scope,byid)
    return dict(metrics=metrics,rows=records)
