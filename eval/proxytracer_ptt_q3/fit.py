"""Q3 visit-head B-only fitting and authenticated Q2 A initialization.

Old A producers retain their original identities and sources.  New consumers
bind a distinct B-only contract; no old source hash or model gate is relaxed.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from pathlib import Path
from time import perf_counter

import pandas  # noqa: F401 -- native loading order
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_stage1.splits import weights
from eval.proxytracer_ptt_full import common as c, field_codec, graphs
from eval.proxytracer_ptt_full.contract import definition
from eval.proxytracer_ptt_full.fit import _save_torch, _state, _assert_sources_unchanged, _lock_raw_caches, _views
from eval.proxytracer_ptt_full.pipeline import RECIPES, reset_classification_head, _checked
from eval.proxytracer_ptt_full.schedules import stage_b_schedule, stage_a_schedule
from eval.proxytracer_ptt_q2 import fit as old_a

Q2_CLOSE = dict(path='outputs/proxytracer-ptt-full/q2/run-01/closeout/complete.json',
    sha256='b8e308f202e8fece2a60731cf897a8da7fceefbd0ce3339cdd58ef548fbcef3c')
SCHEMA = 'PTT-Q3-B-only-identity-v1'
SNAPSHOT_SCHEMA = 'PTT-Q3-visit-head-snapshot-v1'


class MissingInitializationAsset(ValueError):
    """A registered but not yet produced final A100 asset is required."""


def _require(ok, why):
    if not bool(ok):raise ValueError('PTT Q3 fit: '+why)


def _read(reference, guard=lambda: None):
    return c.read(_checked(reference, guard), reference['sha256'])


def _source_paths():
    root=Path(__file__).resolve().parents[1]
    paths=[]
    for name in ('proxytracer_ptt_full','proxytracer_ptt_q2','proxytracer_ptt_q3'):
        paths.extend((root/name).glob('*.py'))
    paths += [c.UPSTREAM/name for name in ('models/FieldEmbedding.py','models/ProtocolTreeGAttention_le.py',
        'models/SparseProtocolTreeGAttention.py','utils/pyg_batch_utils.py','Data/fields_embedding_configs_v1.yaml')]
    paths += [root/'proxytracer_stage1/splits.py']
    return sorted(set(paths))


def source_semantic(guard=lambda:None):
    files=[]
    for path in _source_paths():guard();files.append(c.desc(path))
    return dict(upstream_revision=c.REVISION,files=files,
        runtime=dict(torch=torch.__version__,cuda=torch.version.cuda,pandas=pandas.__version__,pyarrow=pyarrow.__version__))


def _lock_sources(home,guard):
    semantic=source_semantic(guard);pairs=[]
    for live in semantic['files']:
        guard();target=home/'source-snapshot'/live['path'];c.fs(target.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(target).open('xb') as stream:stream.write(c.fs(c.ROOT/live['path']).read_bytes())
        archive=c.desc(target);_require(archive['sha256']==live['sha256'],'exact source archive')
        pairs.append(dict(live=live,archived=archive))
    value=dict(passed=True,frozen_before_training=True,semantic=semantic,files=pairs,source_sha256=c.digest(semantic))
    return value,c.put(home/'source-manifest.json',value)


def _post_refs(reader,guard):
    """B never opens pre, including for P-V initialization consumers."""
    result={}
    for row in reader.train:
        guard();sid=row['session_id'];package=reader.get(row,'post',split='train')
        path=c.OUT/'cache'/sid/'post/complete.json';ref=c.desc(path);saved=_read(ref,guard)
        _require(saved['passed'] and saved['session_id']==sid and saved['side']=='post','current train-post identity')
        selected=_read(saved['files']['selected'],guard)
        _require(c.digest(package)==c.digest(selected),'memory equals authenticated post package')
        for kind,member in (('complete',ref),('summary',saved['files']['summary']),('selected',saved['files']['selected'])):
            _checked(member,guard);result[f'{sid}.post.{kind}']=member
    return result


def _graph_digest(info):
    return c.digest({name:{key:val.tolist() if torch.is_tensor(val) else val for key,val in graph.items()}
                     for name,graph in info.items()})


def resolve_q2_asset(reader,recipe,seed,guard=lambda:None):
    """Resolve through sealed module/OOF references, never a folder scan."""
    close=_read(Q2_CLOSE,guard);_require(close['passed'] and close['status']=='complete','completed Q2 authority')
    choices=[]
    for module_ref in (m['complete'] for m in close['modules'].values()):
        module=_read(module_ref,guard)
        if reader.inner_repeat is None:
            candidates=[module['final_model']]
        else:
            selection=_read(module['selection'],guard);candidates=[]
            for ref in selection['sources']:
                block=_read(ref,guard)
                if block['inner_repeat']==reader.inner_repeat and block['recipe_id']==recipe['id']:
                    candidates.append(block['complete'])
        for reference in candidates:
            producer=_read(reference,guard);context=producer['identity_context']
            if context['inner_repeat']==reader.inner_repeat and context['recipe']==recipe and context['seed']==seed:
                choices.append(producer['stage_a_asset_receipt'])
    if not choices:
        raise MissingInitializationAsset(f'No sealed Q2 A100 for inner={reader.inner_repeat}, recipe={recipe["id"]}, seed={seed}; produce the explicit A-only asset')
    return deepcopy(choices[0])


def normalize_asset(receipt,guard=lambda:None):
    return old_a._asset_receipt(receipt,guard)


def _compatible_asset(producer,reader,recipe,seed,codec,post_refs):
    """Source hashes differ deliberately; all numerical initialization inputs must match."""
    context=producer['identity_context']
    _require(context['arm']=='Full-P' and context['engineering_override'] is False and context['phase_a_epochs']==100,
             'only complete production Full-P A100')
    _require(context['train_ids']==[r['session_id'] for r in reader.train] and context['inner_repeat']==reader.inner_repeat,
             'exact ordered training parents and inner role')
    normalize=lambda s:s.replace('-DOM-','-TASK-').replace('-URL-','-TASK-')
    _require(normalize(context['scope_id'])==normalize(reader.scope['id']),'same deployment and outer role')
    _require(context['recipe']==recipe and context['seed']==seed and context['microbatch']==2048 and context['execution']=='two_pass',
             'same A recipe, seed, partition and execution')
    _require(context['codec_sha256']==c.digest(codec) and context['schema_sha256']==c.digest(definition()) and
             context['graph_sha256']==_graph_digest(graphs.build_graphs()),'same coordinate/field/graph schema')
    old_post={k:v['sha256'] for k,v in context['raw_cache_refs'].items() if k.endswith('.post.selected')}
    new_post={k:v['sha256'] for k,v in post_refs.items() if k.endswith('.post.selected')}
    _require(old_post==new_post and len(new_post)==len(reader.train),'same exact post values despite new certified paths')
    pre_keys={k[:-len('.pre.selected')] for k in context['raw_cache_refs'] if k.endswith('.pre.selected')}
    _require(pre_keys==set(context['train_ids']),'producer pre belongs exactly to allowed training parents')


def initialization_metadata(receipt,reader,recipe,seed,codec,post_refs,guard=lambda:None):
    direct=normalize_asset(receipt,guard);a=_read(direct['complete_ref'],guard)
    # Verify against the PRODUCER context; the consumer source is separately bound.
    verified=old_a.verify_stage_a_asset(direct,a['identity_context'],guard=guard)
    _compatible_asset(verified,reader,recipe,seed,codec,post_refs)
    return dict(producer_receipt=direct,producer_identity_sha256=a['identity_sha256'],
        producer_source_sha256=a['identity_context']['source_sha256'],stage_a_key=a['stage_a_key'],
        producer_pretraining_asset=a['pretraining_asset'],encoder_sha256=a['encoder_sha256'],
        transport_sha256=a['transport_sha256'],producer_A_epochs=100,physical_A_updates_in_B_consumer=0)


def _arguments(reader,recipe,seed,points,engineering,limits,microbatch,execution):
    _require(reader.arm in ('Full-SUP','Full-P') and recipe in RECIPES and type(seed) is int,'registered visit-head program')
    _require(type(engineering) is bool and execution=='two_pass' and microbatch==2048,'registered B execution')
    allowed=(20,50,100) if reader.arm=='Full-P' else (40,100,200)
    points=tuple(allowed if points is None else [points] if type(points) is int else points)
    limits={} if limits is None else dict(limits)
    _require(points and points==tuple(sorted(set(points))) and all(type(p) is int and p>0 for p in points),'positive ordered B epochs')
    _require(set(limits)<={'B'} and all(type(v) is int and v>0 for v in limits.values()),'B-only step limits')
    _require(engineering or (set(points)<=set(allowed) and not limits),'production candidate schedule cannot be shortened')
    return points,limits


def _context(reader,recipe,seed,points,engineering,limits,microbatch,execution,codec,post_refs,init,source_sha):
    return dict(schema=SCHEMA,architecture='visit_head',readout='head(pool(packet_repr))',
        scope_id=reader.scope['id'],inner_repeat=reader.inner_repeat,arm=reader.arm,
        train_ids=[r['session_id'] for r in reader.train],recipe=recipe,seed=seed,phase_a_epochs=0,
        phase_b_epochs=list(points),step_limits=limits,engineering_override=engineering,microbatch=microbatch,
        execution=execution,schema_sha256=c.digest(definition()),source_sha256=source_sha,
        raw_cache_refs=post_refs,codec_sha256=c.digest(codec),graph_sha256=_graph_digest(graphs.build_graphs()),
        initialization=deepcopy(init),training_numeric_sides=['post'])


def expected_context(reader,recipe,seed,points=None,execution='two_pass',clock=None,*,phase_b_epochs=None,
                     engineering_override=False,step_limits=None,microbatch=2048,init_asset=None):
    if clock is not None:_require(clock is reader.clock,'same reader clock')
    if points is not None:_require(phase_b_epochs is None,'one B epochs argument');phase_b_epochs=points
    points,limits=_arguments(reader,recipe,seed,phase_b_epochs,engineering_override,step_limits,microbatch,execution)
    reader.clock.guard();codec=reader.prepare_raw(False);post_refs=_post_refs(reader,reader.clock.guard)
    if reader.arm=='Full-P':
        if init_asset is None:init_asset=resolve_q2_asset(reader,recipe,seed,reader.clock.guard)
        init=initialization_metadata(init_asset,reader,recipe,seed,codec,post_refs,reader.clock.guard)
    else:
        _require(init_asset is None,'SUP has no privileged initialization');init=None
    return _context(reader,recipe,seed,points,engineering_override,limits,microbatch,execution,codec,post_refs,init,
                    c.digest(source_semantic(reader.clock.guard)))


def fit_pipeline(reader,recipe,seed,*,phase_b_epochs=None,engineering_override=False,step_limits=None,
                 microbatch=2048,execution='two_pass',home=None,init_asset=None):
    points,limits=_arguments(reader,recipe,seed,phase_b_epochs,engineering_override,step_limits,microbatch,execution)
    _require(torch.cuda.is_available(),'CUDA required');_require(home is not None,'explicit current-run fit directory')
    with torch.random.fork_rng(devices=list(range(torch.cuda.device_count()))):
        return _fit(reader,recipe,seed,points,engineering_override,limits,microbatch,execution,Path(home).absolute(),init_asset)


def _fit(reader,recipe,seed,points,engineering,limits,microbatch,execution,home,asset):
    from .model import build_visit_model
    from .trainer import train_step_visit
    started,clock=perf_counter(),reader.clock;clock.guard()
    _require(home.is_relative_to(c.OUT),'current Q3 fit namespace');c.fs(home).mkdir(parents=True,exist_ok=False)
    source,source_ref=_lock_sources(home,clock.guard)
    codec=reader.prepare_raw(False);codec_ref=c.put(home/'codec.json',codec)
    cfg,vocab=field_codec.write_model_files(codec,home/'codec-files');post_refs=_post_refs(reader,clock.guard)
    init=None
    if reader.arm=='Full-P':
        if asset is None:asset=resolve_q2_asset(reader,recipe,seed,clock.guard)
        init=initialization_metadata(asset,reader,recipe,seed,codec,post_refs,clock.guard)
    context=_context(reader,recipe,seed,points,engineering,limits,microbatch,execution,codec,post_refs,init,source['source_sha256'])
    identity=c.digest(context)
    identity_ref=c.put(home/'identity-context.json',dict(identity_context=context,identity_sha256=identity,
        source_manifest=source_ref,locked_before_training=True))
    torch.manual_seed(seed);classes=list(reader.scope['classes'])
    model=build_visit_model(cfg,vocab,graphs.build_graphs(),len(classes))
    if init is not None:
        a_path=_checked(init['producer_pretraining_asset'],clock.guard)
        payload=torch.load(c.fs(a_path),map_location='cpu',weights_only=True)
        producer=_read(init['producer_receipt']['complete_ref'],clock.guard)
        _require(payload['schema']=='PTT-training-asset-v1' and payload['identity_context']==producer['identity_context'] and
                 payload['identity_sha256']==producer['identity_sha256'] and payload['reusable_for_production'] is True,
                 'initialization payload is the original production A state')
        _require(old_a._state_digest(payload['encoder'])==init['encoder_sha256'] and
                 old_a._state_digest(payload['transport'])==init['transport_sha256'],'exact producer encoder and transport bytes')
        old_a._restore_nonhead(model,payload['encoder'])
        _require(old_a._state_digest(_state(model,exclude_head=True))==init['encoder_sha256'],'exact consumer A encoder/BN restoration')
        del payload
    init_proof=c.put(home/'initialization.json',dict(passed=True,consumer_identity_sha256=identity,
        initialization=init,restored_encoder_sha256=old_a._state_digest(_state(model,exclude_head=True)),
        class_head_inherited=False,A_optimizer_inherited=False,raw_pre_values_loaded=False,new_A_optimization_updates=0))
    reset=reset_classification_head(model,seed+500000)
    optimizer=torch.optim.AdamW(model.parameters(),lr=recipe['lr_b'],weight_decay=recipe['weight_decay'])
    torch.manual_seed(seed+610000)
    rows=list(reader.train);labels,mass=weights(rows,classes,reader.scope['label'])
    y=torch.tensor(labels,device='cuda:0',dtype=torch.long);quality=torch.tensor(mass,device='cuda:0',dtype=torch.float32)
    schedule=stage_b_schedule(rows,seed+410000,max(points));per_epoch=sum(b['epoch']==0 for b in schedule)
    snapshots={};serialization=[];count=0;members=[];epoch_mass=0.;last=None
    elapsed=dict(prepare_and_build=perf_counter()-started);before=perf_counter()
    def save(epoch,partial=False):
        key='engineering-partial' if partial else str(epoch)
        snapshots[key]=_save_torch(home/'snapshots'/(key+'.pt'),dict(schema=SNAPSHOT_SCHEMA,model=_state(model),
            codec=codec,classes=classes,arm=reader.arm,seed=seed,epoch=epoch,identity_context=context,
            identity_sha256=identity,completed_stage_b_steps=count,pure_post_inference=True,
            architecture='visit_head',readout=context['readout'],engineering_override=engineering,partial_epoch=partial,
            contains_pre_values=False,contains_transport=False),guard=clock.guard,stats=serialization)
    for batch in schedule:
        clock.guard()
        if count>=limits.get('B',len(schedule)):break
        indices=batch['indices'];selected=torch.tensor(indices,device='cuda:0',dtype=torch.long)
        view,ci,cv=reader.batch(indices,'post',codec)
        result=train_step_visit(model,view,ci,cv,len(indices),y[selected],quality[selected]*batch['mass_multiplier'],
            optimizer,microbatch=microbatch,execution=execution,guard=clock.guard,clip_norm=5.)
        count+=1;last=result['audit'];members.extend(indices);epoch_mass+=float(quality[selected].sum().item())
        if batch['batch']+1==per_epoch:
            _require(Counter(members)==Counter(range(len(rows))) and abs(epoch_mass-1.)<1e-5,'complete once-per-parent epoch and original quality')
            members=[];epoch_mass=0.;epoch=batch['epoch']+1
            if epoch in points:save(epoch)
        clock.progress('PTT-Q3-B-fit',scope=reader.scope['id'],inner_repeat=reader.inner_repeat,arm=reader.arm,
            recipe=recipe['id'],seed=seed,phase='B',engineering_override=engineering,epoch=batch['epoch']+1,
            completed_phase_steps=count,planned_phase_steps=len(schedule),loss=result['loss'],
            output=home.relative_to(c.ROOT).as_posix())
    stage=dict(phase='B',completed_steps=count,planned_steps=len(schedule),planned_epochs=max(points),
        complete_epochs=count//per_epoch,partial_epoch=bool(count%per_epoch),complete=count==len(schedule),last_step=last)
    elapsed['stage_b']=perf_counter()-before
    if not stage['complete']:_require(engineering,'partial production is forbidden');save(stage['complete_epochs'],True)
    production=stage['complete'] and not engineering
    _require(not production or set(snapshots)==set(map(str,points)),'all production snapshots sealed')
    _assert_sources_unchanged(source,clock.guard)
    elapsed['serialization_and_readback']=sum(v['total_seconds'] for v in serialization)
    value=dict(schema='PTT-Q3-B-only-complete-v1',passed=True,scope_id=reader.scope['id'],inner_repeat=reader.inner_repeat,
        arm=reader.arm,seed=seed,recipe=recipe,train_ids=[r['session_id'] for r in rows],classes=classes,
        codec=codec_ref,model_config=c.desc(cfg),vocabulary=c.desc(vocab),identity_context=context,
        identity_sha256=identity,identity_record=identity_ref,source_manifest=source_ref,snapshots=snapshots,
        initialization_proof=init_proof,initialization=init,head_reset=reset,stages=[stage],
        production_complete=production,engineering_override=engineering,requested_stage_b_epochs=list(points),
        physical_stage_a_updates=0,physical_stage_b_updates=count,validation_reads=0,outer_test_reads=0,
        validation_pre_reads=0,outer_test_pre_reads=0,raw_pre_reads=0,timings=elapsed,tensor_readbacks=serialization,
        seconds=perf_counter()-started,home=home.relative_to(c.ROOT).as_posix())
    before=perf_counter();reference=c.put(home/'complete.json',value)
    close=c.put(home/'closeout.json',dict(passed=True,complete=reference,identity_sha256=identity,
        source_checked_after_training=True,completion_write_and_readback_seconds=perf_counter()-before,
        total_seconds_at_closeout_record=perf_counter()-started,complete_seconds_excludes_its_own_write=True))
    clock.guard();return dict(value,complete_ref=reference,closeout_ref=close)


def verify_endpoint(completion_ref,expected_context,purpose='engineering',closeout_ref=None,guard=lambda:None):
    _require(purpose in ('production','engineering'),'explicit verification purpose')
    complete=_read(completion_ref,guard);context=complete['identity_context']
    _require(context==expected_context and context['schema']==SCHEMA and context['architecture']=='visit_head' and
             context['readout']=='head(pool(packet_repr))','exact Q3 visit-head identity')
    identity=c.digest(context);_require(complete['passed'] and complete['identity_sha256']==identity,'completion identity')
    source=_read(complete['source_manifest'],guard)
    _require(source['passed'] and source['frozen_before_training'] and
             source['source_sha256']==context['source_sha256']==c.digest(source['semantic']),'new B source remains independently bound')
    _assert_sources_unchanged(source,guard)
    record=_read(complete['identity_record'],guard)
    _require(record['locked_before_training'] and record['identity_context']==context and
             record['identity_sha256']==identity and record['source_manifest']==complete['source_manifest'],'pre-update identity lock')
    for key in ('scope_id','inner_repeat','arm','seed','recipe','train_ids','engineering_override'):
        _require(complete[key]==context[key],'completion context field '+key)
    _require(context['phase_a_epochs']==0 and context['training_numeric_sides']==['post'] and
             all('.post.' in key for key in context['raw_cache_refs']),'B-only post contract')
    for member in context['raw_cache_refs'].values():_checked(member,guard)
    codec=_read(complete['codec'],guard);_require(c.digest(codec)==context['codec_sha256'],'saved post preprocessing')
    _checked(complete['model_config'],guard);_checked(complete['vocabulary'],guard)
    proof=_read(complete['initialization_proof'],guard)
    _require(proof['passed'] and proof['consumer_identity_sha256']==identity and proof['initialization']==context['initialization'] and
             proof['raw_pre_values_loaded'] is False and proof['new_A_optimization_updates']==0 and
             proof['class_head_inherited'] is False and proof['A_optimizer_inherited'] is False,'explicit new-B initialization proof')
    if context['arm']=='Full-P':
        init=context['initialization'];a=_read(init['producer_receipt']['complete_ref'],guard)
        old_a.verify_stage_a_asset(init['producer_receipt'],a['identity_context'],guard=guard)
        _require(proof['restored_encoder_sha256']==init['encoder_sha256']==a['encoder_sha256'] and
                 init['producer_identity_sha256']==a['identity_sha256'],'exact original A restoration')
    else:_require(context['arm']=='Full-SUP' and context['initialization'] is None,'post-supervised initialization')
    reset=complete['head_reset'];_require(reset['passed'] and reset['seed']==context['seed']+500000 and
        reset['all_encoder_parameters_unfrozen'] and reset['optimizer_must_be_reinitialized'],'fresh visit head and full B training')
    _require(all(complete[k]==0 for k in ('validation_reads','outer_test_reads','validation_pre_reads','outer_test_pre_reads','raw_pre_reads')),
             'no held-out or raw pre read in B fit')
    _require(len(complete['stages'])==1 and complete['stages'][0]['phase']=='B','B-only physical work')
    stage=complete['stages'][0];production=stage['complete'] and not context['engineering_override']
    _require(stage['complete']==(stage['completed_steps']==stage['planned_steps']) and
             complete['production_complete']==production and complete['physical_stage_a_updates']==0 and
             complete['physical_stage_b_updates']==stage['completed_steps'],'consistent physical work and qualification')
    points=context['phase_b_epochs'];_require(complete['requested_stage_b_epochs']==points,'requested B epochs')
    if purpose=='production':
        allowed={20,50,100} if context['arm']=='Full-P' else {40,100,200}
        _require(production and not context['step_limits'] and set(points)<=allowed and
                 set(complete['snapshots'])==set(map(str,points)),'complete registered production schedule')
    classes=complete['classes'];_require(len(classes) in (5,30) and len(set(classes))==len(classes),'closed class coordinates')
    tensors=[]
    from eval.proxytracer_ptt_full.endpoint import _tensor_schema
    for key,reference in complete['snapshots'].items():
        path=_checked(reference,guard);_require(path.is_relative_to((c.ROOT/completion_ref['path']).parent),'own snapshot namespace')
        payload=torch.load(c.fs(path),map_location='cpu',weights_only=True)
        _require(payload['schema']==SNAPSHOT_SCHEMA and payload['identity_context']==context and payload['identity_sha256']==identity and
                 payload['classes']==classes and payload['codec']==codec and payload['architecture']=='visit_head' and
                 payload['pure_post_inference'] is True and payload['contains_pre_values'] is False and payload['contains_transport'] is False,
                 'new typed post-only snapshot')
        schema,digest,count=_tensor_schema(payload,guard)
        _require(set(schema)=={'model'} and tuple(payload['model']['aggregator.4.weight'].shape)==(len(classes),256),
                 'visit encoder and same-sized class head only')
        _require(context['engineering_override'] or not payload['partial_epoch'],'no partial production snapshot')
        tensors.append(dict(kind='snapshot',key=key,artifact=reference,tensor_schema_sha256=digest,tensor_elements=count))
    _require(closeout_ref is not None,'independent closeout required')
    closing=_read(closeout_ref,guard)
    _require(closing['passed'] and closing['complete']==completion_ref and closing['identity_sha256']==identity and
             closing['source_checked_after_training'] is True and closing['complete_seconds_excludes_its_own_write'] is True,
             'exact fit/source closeout')
    return dict(passed=True,production_eligible=production,closeout_authenticated=True,identity_sha256=identity,
        architecture='visit_head',tensor_readbacks=tensors,physical_stage_a_updates=0,physical_stage_b_updates=stage['completed_steps'])


def produce_stage_a_asset(reader,recipe,seed,*,home,microbatch=2048,execution='two_pass'):
    """Explicit missing-final asset producer: original A100, physically no B."""
    from eval.proxytracer_ptt_full.full_model import build_model,LatentTransport
    from eval.proxytracer_ptt_full.trainer import train_step
    _require(reader.arm=='Full-P' and recipe in RECIPES and type(seed) is int and microbatch==2048 and execution=='two_pass',
             'fixed original A producer')
    _require(torch.cuda.is_available(),'CUDA A producer required')
    clock=reader.clock;home=Path(home).absolute();_require(home.is_relative_to(c.OUT),'own A producer namespace')
    with torch.random.fork_rng(devices=list(range(torch.cuda.device_count()))):
        clock.guard();c.fs(home).mkdir(parents=True,exist_ok=False);source,source_ref=_lock_sources(home,clock.guard)
        codec=reader.prepare_raw(True);raw=_lock_raw_caches(reader,clock.guard)
        cfg,vocab=field_codec.write_model_files(codec,home/'codec-files');info=graphs.build_graphs()
        context=old_a._context(reader,recipe,seed,100,(20,),False,{},2048,'two_pass',codec,raw,info,source['source_sha256'])
        identity=c.digest(context);c.put(home/'identity-context.json',dict(identity_context=context,identity_sha256=identity,
            source_manifest=source_ref,locked_before_training=True,physical_phases=['A']))
        torch.manual_seed(seed);model=build_model(cfg,vocab,info,len(reader.scope['classes']))
        initial_encoder=old_a._state_digest(_state(model,exclude_head=True));torch.manual_seed(seed+200000)
        transport=LatentTransport().cuda();initial_transport=old_a._state_digest(_state(transport))
        model.aggregator.requires_grad_(False)
        optimizer=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad]+list(transport.parameters()),
            lr=recipe['lr_a'],weight_decay=recipe['weight_decay']);torch.manual_seed(seed+600000)
        rows=list(reader.train);contents=sorted({r['content_id'] for r in rows});_,values=weights(rows,contents,'url')
        labels,ce=weights(rows,reader.scope['classes'],reader.scope['label']);codes={x:i for i,x in enumerate(contents)}
        mass=torch.tensor(values,device='cuda:0',dtype=torch.float32);y=torch.tensor(labels,device='cuda:0',dtype=torch.long)
        ce=torch.tensor(ce,device='cuda:0',dtype=torch.float32);urls=torch.tensor([codes[r['content_id']] for r in rows],device='cuda:0')
        schedule=stage_a_schedule(rows,seed+400000,100);per_epoch=sum(b['epoch']==0 for b in schedule)
        count=0;members=[];epoch_mass=0.;last=None
        for batch in schedule:
            clock.guard();indices=batch['indices'];selected=torch.tensor(indices,device='cuda:0',dtype=torch.long)
            views,ci,cv=_views(reader,indices,codec,'A',count,seed);factor=batch['mass_multiplier']
            result=train_step(model,transport,views,ci,cv,len(indices),urls[selected],mass[selected]*factor,
                y[selected],ce[selected]*factor,'Full-P',optimizer,microbatch=2048,phase='A',execution='two_pass',clip_norm=5.,guard=clock.guard)
            count+=1;members.extend(indices);epoch_mass+=float(mass[selected].sum().item());last=result['audit']
            if batch['batch']+1==per_epoch:
                _require(Counter(members)==Counter(range(len(rows))) and abs(epoch_mass-1.)<1e-5,'A complete epoch')
                members=[];epoch_mass=0.
            clock.progress('Q3-missing-A-producer',scope=reader.scope['id'],inner_repeat=reader.inner_repeat,
                arm='Full-P',recipe=recipe['id'],seed=seed,phase='A',epoch=batch['epoch']+1,
                completed_phase_steps=count,planned_phase_steps=len(schedule),loss=result['loss'],physical_B_updates=0)
        stage=dict(phase='A',complete=True,planned_epochs=100,complete_epochs=100,completed_steps=count,
            planned_steps=len(schedule),partial_epoch=False,last_step=last)
        payload=_save_torch(home/'pretraining.pt',dict(schema='PTT-training-asset-v1',encoder=_state(model,exclude_head=True),
            transport=_state(transport),codec=codec,training_sides=['pre','post'],train_ids=context['train_ids'],recipe=recipe,
            seed=seed,stage=stage,identity_context=context,identity_sha256=identity,engineering_override=False,
            reusable_for_production=True),guard=clock.guard)
        actx=old_a.stage_a_context(context);value=dict(schema='PTT-Q2-stage-A-complete-v1',passed=True,
            identity_context=context,identity_sha256=identity,stage_a_context=actx,stage_a_key=c.digest(actx),stage=stage,
            pretraining_asset=payload,source_manifest=source_ref,reusable_for_production=True,
            initial_encoder_sha256=initial_encoder,initial_transport_sha256=initial_transport,
            encoder_sha256=old_a._state_digest(_state(model,exclude_head=True)),transport_sha256=old_a._state_digest(_state(transport)),
            physical_stage_a_updates=count,physical_stage_b_updates=0,reused=False,A_only_producer=True)
        _assert_sources_unchanged(source,clock.guard);complete=c.put(home/'stage-a-complete.json',value)
        close=c.put(home/'stage-a-closeout.json',dict(passed=True,complete_ref=complete,stage_a_key=value['stage_a_key'],source_checked=True))
        receipt=dict(complete_ref=complete,closeout_ref=close)
        old_a.verify_stage_a_asset(receipt,context,guard=clock.guard)
        return receipt
