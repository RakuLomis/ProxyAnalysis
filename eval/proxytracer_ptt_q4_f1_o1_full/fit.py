"""Q4-F1 fixed-population fusion fitting and independent A/B receipts.

Only caller-authorized training inputs are consumed.  Production is the fixed
outer-final90 A100/B100 program.  Short engineering assets have a distinct
qualification and cannot initialize a production classifier.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
import math

import pandas  # noqa: F401 -- certified native-library load order
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_stage1.splits import weights
from eval.proxytracer_ptt_full import common as c, field_codec, graphs
from eval.proxytracer_ptt_full.contract import FIELDS, EXPERT_FIELDS
from eval.proxytracer_ptt_full.fit import _save_torch
from eval.proxytracer_ptt_full.endpoint import _tensor_schema
from eval.proxytracer_ptt_full.ssl_views import make_ssl_masks
from eval.proxytracer_ptt_full.schedules import stage_a_schedule, stage_b_schedule
from eval.proxytracer_ptt_full.pipeline import RECIPES
from eval.proxytracer_baseline import features
from eval.proxytracer_ptt_q4_f1_nr2.model import (
    build_fusion_model, build_fusion_transport, reset_fusion_head, forward_visits, READOUT,
)
from eval.proxytracer_ptt_q4_f1_nr2.trainer import train_step_fusion
from eval.proxytracer_ptt_q4_f1_nr2.pooling import POOLING_POLICY
from eval.proxytracer_ptt_bn1.normalization import (
    SCHEMA as NORMALIZATION_SCHEMA, apply_fixed_statistics, validate_fixed_statistics,
)
from eval.proxytracer_ptt_bn1_p3.fit import (
    json_step, fixed_buffers, assert_fixed_buffers, affine_state, affine_change,
)
from .runtime import ROOT, OUT, read_ref
from .freeze import source_manifest, assert_sources

SNAPSHOT_SCHEMA = 'typed_q4_f1_o1'
A_SCHEMA = 'PTT-Q4-F1-O1-A-identity-v1'
B_SCHEMA = 'PTT-Q4-F1-O1-B-identity-v1'
RECIPE = next(recipe for recipe in RECIPES if recipe['id'] == 'Conservative-rate')
SEED = 20261112
TRAIN_VISITS = 90
B_BATCHES = 3
A_STEPS = 100
B_STEPS = 300
TRAINING_ROLE = 'outer-final90'


def state(model, encoder_only=False):
    return {name: value.detach().cpu().clone() for name, value in model.state_dict().items()
            if not encoder_only or not name.startswith(('aggregator.', 'stat_direct.'))}


def build_fixed_fusion_model(config_path, vocab_path, graph_info, classes, statistics, *, device='cuda:0'):
    model = build_fusion_model(config_path, vocab_path, graph_info, classes, device=device)
    apply_fixed_statistics(model, statistics)
    validate_fixed_statistics(model, statistics)
    return model


def _home(home):
    path = Path(home).absolute()
    c.require(path.is_relative_to(OUT.absolute()), 'Q4-F1-O1 producer owns its new namespace')
    c.fs(path).mkdir(parents=True, exist_ok=False)
    return path


def _program(reader, recipe, seed, phase, engineering, steps):
    c.require(recipe == RECIPE and seed == SEED and reader.inner_repeat is None
              and reader.scope['id'] == 'S1-DOM-vless-1' and len(reader.train) == TRAIN_VISITS
              and len(reader.scope['classes']) == 5, 'fixed DOM5 VLESS outer-final90 recipe and seed')
    c.require(reader.arm in ('Full-P', 'Full-SUP') and (phase != 'A' or reader.arm == 'Full-P'),
              'registered paired A or pure-post B')
    c.require(type(engineering) is bool and
              ((engineering and type(steps) is int and 0 < steps <= (A_STEPS if phase == 'A' else B_STEPS))
               or (not engineering and steps is None)), 'explicit finite engineering or complete A/B100')
    c.require(torch.cuda.is_available(), 'CUDA FP32 fitting, no CPU fallback')


def views(reader, indices, codec, phase, step, seed):
    """Original four-view field masks; same-side STAT178 stays unmodified."""
    c.require(phase in ('A', 'B'), 'explicit fusion training phase')
    sides = ('pre', 'post') if phase == 'A' else ('post',)
    raw = {side: reader.batch(indices, side, codec) for side in sides}
    order = ('pre', 'post', 'pre', 'post') if phase == 'A' else ('post',)
    result, connections, parents = [], [], []
    for number, side in enumerate(order):
        view, ci, cv = raw[side]
        stat = view['stat178']
        c.require(stat.shape == (len(indices), 178) and stat.dtype == torch.float32 and stat.is_cuda
                  and torch.isfinite(stat).all(), 'Reader supplies finite ordered CUDA FP32 statistics')
        item = dict(field_values=view['field_values'], presence=view['presence'], stat178=stat)
        if phase == 'A':
            mask = make_ssl_masks(view['observed'], FIELDS, EXPERT_FIELDS,
                seed=seed+300000, view_id=f'A-step{step}-view{number}')
            item['ssl_mask'] = {field: mask['field_mask'][:, index] for index, field in enumerate(FIELDS)}
        result.append(item)
        connections.append(ci)
        parents.append(cv)
    return result, connections, parents


def _prepare(reader, home, require_pre, statistics_ref):
    reader.set_phase('A' if require_pre else 'B')
    codec = reader.prepare_raw(require_pre)
    scale = reader.fit_stat_scale()
    statistics = read_ref(statistics_ref)
    ids = sorted(row['session_id'] for row in reader.train)
    c.require(statistics['schema'] == NORMALIZATION_SCHEMA and statistics['passed']
              and statistics['fit_side'] == 'post' and statistics['train_post_ids'] == ids
              and statistics['codec_sha256'] == c.digest(codec)
              and statistics['scope_id'] == reader.scope['id']
              and statistics['inner_repeat'] == reader.inner_repeat,
              'exact original same-role post codec and sealed BN population')
    validate_scale(scale, ids)
    refs = reader.input_references(require_pre=require_pre)
    c.require(refs['stat_schema_sha256'] == features.SCHEMA_SHA256
              and refs['training_numeric_sides'] == (['pre', 'post'] if require_pre else ['post'])
              and refs['stat_scale_sha256'] == c.digest(scale),
              'exact permitted same-side input references and scale')
    codec_ref = c.put(home/'codec.json', codec)
    scale_ref = c.put(home/'stat-scale.json', scale)
    cfg, vocab = field_codec.write_model_files(codec, home/'codec-files')
    return codec, codec_ref, scale, scale_ref, statistics, cfg, vocab, refs


def validate_scale(scale, ids):
    c.require(scale['schema'] == 'PTT-Q4-STAT178-post-scale-v1'
              and scale['schema_sha256'] == features.SCHEMA_SHA256
              and scale['train_post_ids'] == sorted(ids) and scale['fit_side'] == 'post'
              and scale['semantic_transforms'] == '108 log1p; 70 identity'
              and scale['ddof'] == 0 and scale['clipping'] is False
              and scale['constant_scale'] == 1. and scale['nonconstant_floor'] == .001,
              'unchanged training-post-only STAT178 scale definition')
    c.require(len(scale['mu']) == len(scale['scale']) == 178
              and all(math.isfinite(v) for v in scale['mu'])
              and all(math.isfinite(v) and v > 0 for v in scale['scale']), 'finite saved scale coordinates')


def _context(reader, recipe, seed, phase, codec, scale, statistics, statistics_ref, refs,
             source, engineering, steps):
    return dict(schema=A_SCHEMA if phase == 'A' else B_SCHEMA, phase=phase,
        scope_id=reader.scope['id'], inner_repeat=reader.inner_repeat, arm=reader.arm,
        training_role=TRAINING_ROLE, train_visit_count=TRAIN_VISITS, batches_per_B_epoch=B_BATCHES,
        train_ids=[row['session_id'] for row in reader.train], classes=list(reader.scope['classes']),
        recipe=recipe, seed=seed, codec_sha256=c.digest(codec), statistics_sha256=c.digest(statistics),
        statistics_ref_sha256=statistics_ref['sha256'], stat_scale_sha256=c.digest(scale),
        stat_schema_sha256=features.SCHEMA_SHA256, source_sha256=source['source_sha256'],
        input_references=refs, normalization_policy=NORMALIZATION_SCHEMA, pooling_policy=POOLING_POLICY, model=READOUT,
        representation=192, architecture='PTT128-STAT64-direct178', microbatch=2048,
        execution='two_pass', clip_norm=5., epochs=100, points=[100],
        learning_rate=recipe['lr_a' if phase == 'A' else 'lr_b'], weight_decay=1e-4,
        temperature=.2 if phase == 'A' else None, engineering=engineering,
        engineering_override=engineering, step_limit=steps)


def _targets(reader):
    rows = reader.train
    contents = sorted({row['content_id'] for row in rows})
    y, ce = weights(rows, reader.scope['classes'], reader.scope['label'])
    _, mass = weights(rows, contents, 'url')
    codes = {content: index for index, content in enumerate(contents)}
    return (torch.tensor(y, device='cuda:0', dtype=torch.long),
        torch.tensor(ce, device='cuda:0', dtype=torch.float32),
        torch.tensor(mass, device='cuda:0', dtype=torch.float32),
        torch.tensor([codes[row['content_id']] for row in rows], device='cuda:0', dtype=torch.long))


def _head_state(model):
    return {name: value.detach().clone() for name, value in model.named_parameters()
            if name.startswith(('aggregator.', 'stat_direct.'))}


def _head_frozen(model, before):
    c.require(all(value.grad is None and not value.requires_grad and torch.equal(value, before[name])
                  for name, value in model.named_parameters() if name in before),
              'both A classification paths frozen without manufactured AdamW gradients')


def _snapshot(home, key, model, codec, codec_ref, scale, scale_ref, statistics_ref,
              context, epoch, completed_steps, serial, guard, *, partial=False):
    return _save_torch(home/'snapshots'/(key+'.pt'), dict(schema=SNAPSHOT_SCHEMA,
        kind='B-fusion-snapshot', model=state(model), codec=codec, codec_ref=codec_ref,
        stat_scale=scale, stat_scale_ref=scale_ref, statistics_ref=statistics_ref,
        normalization_policy=NORMALIZATION_SCHEMA, pooling_policy=POOLING_POLICY, identity_context=context,
        identity_sha256=c.digest(context), classes=context['classes'], arm=context['arm'], seed=context['seed'],
        epoch=epoch, completed_steps=completed_steps, completed_stage_b_steps=completed_steps,
        pure_post_inference=True, contains_pre_values=False, contains_transport=False,
        engineering=context['engineering'], engineering_override=context['engineering'], partial_epoch=partial),
        guard=guard, stats=serial)


def produce_a(reader, recipe, seed, statistics_ref, *, home, engineering=False, steps=None):
    _program(reader, recipe, seed, 'A', engineering, steps)
    clock, started = reader.clock, perf_counter()
    clock.guard()
    home = _home(home)
    source, source_ref = source_manifest(home, clock.guard)
    codec, codec_ref, scale, scale_ref, statistics, cfg, vocab, refs = _prepare(
        reader, home, True, statistics_ref)
    context = _context(reader, recipe, seed, 'A', codec, scale, statistics, statistics_ref,
                       refs, source, engineering, steps)
    identity = c.digest(context)
    c.put(home/'identity-context.json', dict(identity_context=context, identity_sha256=identity,
        source_manifest=source_ref, locked_before_training=True))
    torch.manual_seed(seed)
    model = build_fixed_fusion_model(cfg, vocab, graphs.build_graphs(), 5, statistics)
    model.aggregator.requires_grad_(False)
    model.stat_direct.requires_grad_(False)
    head = _head_state(model)
    before_buffers, before_affine = fixed_buffers(model), affine_state(model)
    torch.manual_seed(seed+200000)
    transport = build_fusion_transport()
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad]
        +list(transport.parameters()), lr=recipe['lr_a'], weight_decay=1e-4)
    torch.manual_seed(seed+600000)
    y, ce, mass, codes = _targets(reader)
    schedule = stage_a_schedule(reader.train, seed+400000, 100)
    c.require(len(schedule) == 100, 'one VLESS A100 = 100 original four-view updates')
    records, durations, snapshots, serial = [], [], {}, []
    t0 = perf_counter()
    for index, batch in enumerate(schedule):
        if engineering and index >= steps:
            break
        clock.guard()
        tick = perf_counter()
        indices = batch['indices']
        select = torch.tensor(indices, device='cuda:0', dtype=torch.long)
        vv, ci, cv = views(reader, indices, codec, 'A', index, seed)
        result = train_step_fusion(model, transport, vv, ci, cv, len(indices), codes[select],
            mass[select]*batch['mass_multiplier'], y[select], ce[select]*batch['mass_multiplier'],
            'Full-P', optimizer, phase='A', microbatch=2048, execution='two_pass',
            clip_norm=5., guard=clock.guard)
        records.append(json_step(result))
        assert_fixed_buffers(model, before_buffers, statistics)
        _head_frozen(model, head)
        c.require(Counter(indices) == Counter(range(TRAIN_VISITS)) and abs(float(mass[select].sum())-1.) < 1e-5,
                  'complete original once-per-parent A URL mass')
        durations.append(perf_counter()-tick)
        epoch = batch['epoch']+1
        if not engineering and (epoch == 1 or epoch % 10 == 0):
            snapshots[str(epoch)] = _save_torch(home/'snapshots'/(str(epoch)+'.pt'),
                dict(schema=SNAPSHOT_SCHEMA, kind='A-fusion-trajectory', model=state(model),
                    transport=state(transport), codec=codec, stat_scale=scale, statistics_ref=statistics_ref,
                    normalization_policy=NORMALIZATION_SCHEMA, pooling_policy=POOLING_POLICY, identity_context=context,
                    identity_sha256=identity, epoch=epoch, completed_steps=len(records),
                    reusable_for_production=False, class_heads_frozen=True, contains_raw_pre_values=False),
                guard=clock.guard, stats=serial)
        clock.progress('Q4-F1-O1-A', scope=reader.scope['id'], inner_repeat=reader.inner_repeat,
            arm=reader.arm, phase='A', completed_steps=len(records), planned_steps=100,
            completed_phase_steps=len(records), planned_phase_steps=100, loss=result['loss'],
            first_three_seconds=durations[:3], engineering_override=engineering)
        if hasattr(clock, 'observe_step'):
            clock.observe_step('A', records[-1]['audit']['seconds'])
        del result, vv
    c.require(len(records) == (steps if engineering else 100), 'entire registered A work finished')
    proof = assert_fixed_buffers(model, before_buffers, statistics)
    _head_frozen(model, head)
    assert_sources(source, clock.guard)
    asset = _save_torch(home/'asset.pt', dict(schema=SNAPSHOT_SCHEMA, kind='A-fusion-asset',
        encoder=state(model, True), transport=state(transport), codec=codec, stat_scale=scale,
        statistics_ref=statistics_ref, normalization_policy=NORMALIZATION_SCHEMA, pooling_policy=POOLING_POLICY,
        identity_context=context, identity_sha256=identity, completed_steps=len(records),
        reusable_for_production=not engineering, contains_raw_pre_values=False), guard=clock.guard, stats=serial)
    train_seconds = perf_counter()-t0
    complete_ref = c.put(home/'complete.json', dict(passed=True, schema='PTT-Q4-F1-O1-A-complete-v1',
        identity_context=context, identity_sha256=identity, source_manifest=source_ref,
        codec=codec_ref, stat_scale=scale_ref, statistics=statistics_ref, input_references=refs,
        model_config=c.desc(cfg), vocabulary=c.desc(vocab), asset=asset, snapshots=snapshots,
        production_complete=not engineering, physical_A_updates=len(records), physical_B_updates=0,
        classes=list(reader.scope['classes']), fixed_buffer_proof=proof, affine_change=affine_change(model, before_affine),
        A_heads_frozen=True, A_classification_calls=0, step_audits=records, step_seconds=durations,
        first_three_seconds=durations[:3], train_seconds=train_seconds, seconds=perf_counter()-started,
        validation_reads=0, outer_test_reads=0, serialization=serial, source_checked_after_training=True))
    return dict(complete=complete_ref, complete_ref=complete_ref, asset=asset, model=model,
        codec=codec, stat_scale=scale, statistics=statistics, statistics_ref=statistics_ref,
        steps=len(records), train_seconds=train_seconds, step_audits=records, step_seconds=durations)


def validate_a_identity(accepted, reader, recipe, seed, codec, statistics, scale, source, *, engineering=False):
    context = accepted['identity_context']
    c.require(accepted['passed'] and accepted['schema'] == 'PTT-Q4-F1-O1-A-complete-v1'
              and accepted['identity_sha256'] == c.digest(context)
              and context['schema'] == A_SCHEMA and context['phase'] == 'A'
              and context['scope_id'] == reader.scope['id'] and context['inner_repeat'] == reader.inner_repeat
              and reader.inner_repeat is None and len(reader.train) == TRAIN_VISITS
              and context.get('training_role') == TRAINING_ROLE
              and context.get('train_visit_count') == TRAIN_VISITS
              and context.get('batches_per_B_epoch') == B_BATCHES
              and context['arm'] == 'Full-P' and context['recipe'] == recipe and context['seed'] == seed
              and context['train_ids'] == [row['session_id'] for row in reader.train]
              and context['codec_sha256'] == c.digest(codec)
              and context['statistics_sha256'] == c.digest(statistics)
              and context['stat_scale_sha256'] == c.digest(scale)
              and context['source_sha256'] == source['source_sha256']
              and context['normalization_policy'] == NORMALIZATION_SCHEMA and context.get('pooling_policy') == POOLING_POLICY
              and context['representation'] == 192 and context['model'] == READOUT,
              'strict own same-role fixed-population fusion192 A identity')
    _qualification(accepted, context, 'A', 'engineering' if engineering else 'production')
    return context


def _qualification(complete, context, phase, purpose):
    c.require(purpose in ('engineering', 'production'), 'explicit endpoint qualification purpose')
    engineering = context['engineering']
    c.require(type(engineering) is bool and engineering == context['engineering_override']
              and complete['production_complete'] == (not engineering), 'honest engineering/production qualification')
    planned = A_STEPS if phase == 'A' else B_STEPS
    expected = context['step_limit'] if engineering else planned
    c.require(type(expected) is int and 0 < expected <= planned
              and (engineering or context['step_limit'] is None)
              and complete['physical_'+phase+'_updates'] == expected
              and complete['physical_'+('B' if phase == 'A' else 'A')+'_updates'] == 0,
              'complete declared phase work, no hidden other-stage updates')
    if purpose == 'production':
        c.require(not engineering and complete['production_complete'],
                  'short engineering A/B can never qualify production')


def _audits(complete, phase):
    c.require(all(row['audit'].get('pooling_policy') == POOLING_POLICY and row['audit'].get('readout') == READOUT for row in complete['step_audits']), 'all updates used registered NR2 pooling/readout')
    rows = complete['step_audits']
    c.require(len(rows) == complete['physical_'+phase+'_updates']
              and all(isinstance(row['loss'], (int, float)) and math.isfinite(row['loss'])
                      and row['audit']['passed'] is True and row['audit']['phase'] == phase
                      and row['audit']['views'] == (4 if phase == 'A' else 1)
                      and row['audit']['optimizer_steps'] == 1
                      and row['audit']['execution'] == 'two_pass'
                      and row['audit']['microbatch'] == 2048 for row in rows),
              'complete finite original single-update stage audits')


def _identity_policy(context, phase):
    c.require(context['schema'] == (A_SCHEMA if phase == 'A' else B_SCHEMA)
              and context['phase'] == phase and context['scope_id'] == 'S1-DOM-vless-1'
              and context['inner_repeat'] is None and context['recipe'] == RECIPE
              and context.get('training_role') == TRAINING_ROLE
              and context.get('train_visit_count') == TRAIN_VISITS
              and context.get('batches_per_B_epoch') == B_BATCHES
              and context['seed'] == SEED and context['epochs'] == 100 and context['points'] == [100]
              and context['microbatch'] == 2048 and context['execution'] == 'two_pass'
              and context['clip_norm'] == 5. and context['weight_decay'] == 1e-4
              and context['learning_rate'] == RECIPE['lr_a' if phase == 'A' else 'lr_b']
              and context['normalization_policy'] == NORMALIZATION_SCHEMA and context.get('pooling_policy') == POOLING_POLICY
              and context['model'] == READOUT and context['representation'] == 192
              and len(context['train_ids']) == len(set(context['train_ids'])) == TRAIN_VISITS
              and len(context['classes']) == len(set(context['classes'])) == 5
              and context['arm'] in (('Full-P',) if phase == 'A' else ('Full-P', 'Full-SUP'))
              and context['input_references']['training_numeric_sides'] ==
                  (['pre', 'post'] if phase == 'A' else ['post'])
              and context['input_references']['stat_scale_sha256'] == context['stat_scale_sha256'],
              'complete registered fixed-coordinate fusion training program')


def _coordinate_files(complete, context):
    codec, statistics, scale = (read_ref(complete[key]) for key in ('codec', 'statistics', 'stat_scale'))
    c.require(c.digest(codec) == context['codec_sha256']
              and c.digest(statistics) == context['statistics_sha256']
              and complete['statistics']['sha256'] == context['statistics_ref_sha256']
              and c.digest(scale) == context['stat_scale_sha256']
              and codec['train_post_ids'] == statistics['train_post_ids'] == sorted(context['train_ids'])
              and statistics['codec_sha256'] == c.digest(codec)
              and statistics['scope_id'] == context['scope_id']
              and statistics['inner_repeat'] == context['inner_repeat'],
              'all three independently bound post coordinates')
    validate_scale(scale, context['train_ids'])
    return codec, statistics, scale


def verify_a_asset(completion_ref, expected_context=None, *, purpose='production', guard=lambda: None):
    """Independent A verifier; no B endpoint assumptions or model forward."""
    guard()
    complete = read_ref(completion_ref)
    context = complete['identity_context']
    c.require(complete['passed'] and complete['schema'] == 'PTT-Q4-F1-O1-A-complete-v1'
              and context['schema'] == A_SCHEMA and context['phase'] == 'A'
              and complete['identity_sha256'] == c.digest(context)
              and (expected_context is None or context == expected_context), 'independent typed A receipt')
    _identity_policy(context, 'A')
    _qualification(complete, context, 'A', purpose)
    _audits(complete, 'A')
    codec, statistics, scale = _coordinate_files(complete, context)
    source = read_ref(complete['source_manifest'])
    c.require(source['source_sha256'] == context['source_sha256'], 'authenticated original A source')
    assert_sources(source, guard)
    asset_ref = complete['asset']
    c.require(c.file_hash(ROOT/asset_ref['path'], guard) == asset_ref['sha256'], 'exact independent A asset file')
    payload = torch.load(c.fs(ROOT/asset_ref['path']), map_location='cpu', weights_only=True)
    tensor_schema, tensor_digest, _ = _tensor_schema(payload, guard)
    c.require(set(tensor_schema) == {'encoder', 'transport'}
              and payload['tensor_schema_sha256'] == tensor_digest, 'independent finite A tensor-schema replay')
    c.require(payload['schema'] == SNAPSHOT_SCHEMA and payload['kind'] == 'A-fusion-asset'
              and payload['identity_context'] == context and payload['identity_sha256'] == c.digest(context)
              and payload['codec'] == codec and payload['stat_scale'] == scale
              and payload['statistics_ref'] == complete['statistics']
              and payload['normalization_policy'] == NORMALIZATION_SCHEMA and payload.get('pooling_policy') == POOLING_POLICY
              and payload['completed_steps'] == complete['physical_A_updates']
              and payload['reusable_for_production'] == complete['production_complete'],
              'A payload coordinates, work, type and purpose')
    c.require(not any(name.startswith(('aggregator.', 'stat_direct.')) for name in payload['encoder'])
              and payload['encoder']['stat_encoder.0.weight'].shape == (64, 178)
              and payload['encoder']['stat_encoder.0.bias'].shape == (64,)
              and payload['transport']['projector.0.weight'].shape == (128, 192),
              'A contains full fusion nonhead / 192 projector, never header-only A')
    c.require(complete['fixed_buffer_proof']['passed'] and complete['A_heads_frozen']
              and complete['A_classification_calls'] == 0
              and complete['validation_reads'] == complete['outer_test_reads'] == 0,
              'A fixed statistics and no classification/held-out stage')
    return complete, payload


def _initialize(init_asset, model, reader, recipe, seed, codec, statistics, scale, source, engineering, guard):
    reference = init_asset.get('complete', init_asset.get('complete_ref'))
    c.require(reference is not None, 'explicit new A source receipt')
    complete, payload = verify_a_asset(reference, purpose='engineering' if engineering else 'production', guard=guard)
    validate_a_identity(complete, reader, recipe, seed, codec, statistics, scale, source, engineering=engineering)
    expected = state(model, True)
    c.require(set(expected) == set(payload['encoder']) and
              all(expected[name].shape == value.shape and expected[name].dtype == value.dtype
                  and torch.isfinite(value).all() for name, value in payload['encoder'].items()),
              'exact complete own fusion encoder parameter/buffer schema')
    current = model.state_dict()
    current.update(payload['encoder'])
    model.load_state_dict(current, strict=True)
    validate_fixed_statistics(model, statistics)
    restored = state(model, True)
    c.require(all(torch.equal(value, restored[name]) for name, value in payload['encoder'].items()),
              'exact restored PTT+statistical encoder and fixed BN')
    return dict(complete=reference, asset=complete['asset'], identity_sha256=complete['identity_sha256'],
                A_optimizer_inherited=False, class_heads_inherited=False, raw_pre_values_loaded=False)


def fit_b(reader, recipe, seed, statistics_ref, *, home, init_asset=None, engineering=False, steps=None):
    _program(reader, recipe, seed, 'B', engineering, steps)
    c.require((init_asset is not None) == (reader.arm == 'Full-P'), 'only paired B receives its new fusion A')
    clock, started = reader.clock, perf_counter()
    clock.guard()
    home = _home(home)
    source, source_ref = source_manifest(home, clock.guard)
    codec, codec_ref, scale, scale_ref, statistics, cfg, vocab, refs = _prepare(
        reader, home, False, statistics_ref)
    context = _context(reader, recipe, seed, 'B', codec, scale, statistics, statistics_ref,
                       refs, source, engineering, steps)
    context['initialization'] = None if init_asset is None else init_asset.get('complete', init_asset.get('complete_ref'))
    identity = c.digest(context)
    c.put(home/'identity-context.json', dict(identity_context=context, identity_sha256=identity,
        source_manifest=source_ref, locked_before_training=True))
    torch.manual_seed(seed)
    model = build_fixed_fusion_model(cfg, vocab, graphs.build_graphs(), 5, statistics)
    initialization = None if init_asset is None else _initialize(init_asset, model, reader, recipe, seed,
        codec, statistics, scale, source, engineering, clock.guard)
    reset_fusion_head(model, seed+500000)
    model.requires_grad_(True)
    before_buffers, before_affine = fixed_buffers(model), affine_state(model)
    optimizer = torch.optim.AdamW(model.parameters(), lr=recipe['lr_b'], weight_decay=1e-4)
    torch.manual_seed(seed+610000)
    y, ce, ssl, codes = _targets(reader)
    schedule = stage_b_schedule(reader.train, seed+410000, 100)
    c.require(len(schedule) == B_STEPS, 'B100 uses complete 300 updates')
    records, durations, snapshots, diagnostics, serial = [], [], {}, [], []
    members, epoch_mass = [], 0.
    t0 = perf_counter()
    for index, batch in enumerate(schedule):
        if engineering and index >= steps:
            break
        clock.guard()
        tick = perf_counter()
        indices = batch['indices']
        select = torch.tensor(indices, device='cuda:0', dtype=torch.long)
        vv, ci, cv = views(reader, indices, codec, 'B', index, seed)
        result = train_step_fusion(model, None, vv, ci, cv, len(indices), codes[select], ssl[select],
            y[select], ce[select]*batch['mass_multiplier'], reader.arm, optimizer,
            phase='B', microbatch=2048, execution='two_pass', clip_norm=5., guard=clock.guard)
        records.append(json_step(result))
        assert_fixed_buffers(model, before_buffers, statistics)
        durations.append(perf_counter()-tick)
        members.extend(indices)
        epoch_mass += float(ce[select].sum().item())
        epoch = batch['epoch']+1
        if batch['batch'] == B_BATCHES-1:
            c.require(Counter(members) == Counter(range(TRAIN_VISITS)) and abs(epoch_mass-1.) < 1e-5,
                      'complete original class-mass B epoch')
            members, epoch_mass = [], 0.
            if not engineering and (epoch == 1 or epoch % 10 == 0):
                snapshots[str(epoch)] = _snapshot(home, str(epoch), model, codec, codec_ref, scale,
                    scale_ref, statistics_ref, context, epoch, len(records), serial, clock.guard)
                diagnostic = training_eval(model, reader, codec, clock)
                diagnostic['epoch'] = epoch
                diagnostics.append(diagnostic)
        clock.progress('Q4-F1-O1-B', scope=reader.scope['id'], inner_repeat=reader.inner_repeat,
            arm=reader.arm, phase='B', epoch=epoch, completed_steps=len(records), planned_steps=B_STEPS,
            completed_phase_steps=len(records), planned_phase_steps=B_STEPS, loss=result['loss'],
            first_three_seconds=durations[:3], engineering_override=engineering)
        if hasattr(clock, 'observe_step'):
            clock.observe_step('B', records[-1]['audit']['seconds'])
        del result, vv
    c.require(len(records) == (steps if engineering else B_STEPS), 'entire registered B work finished')
    if engineering:
        snapshots['engineering-final'] = _snapshot(home, 'engineering-final', model, codec, codec_ref,
            scale, scale_ref, statistics_ref, context, len(records)//B_BATCHES, len(records), serial,
            clock.guard, partial=bool(len(records) % B_BATCHES))
    proof = assert_fixed_buffers(model, before_buffers, statistics)
    assert_sources(source, clock.guard)
    train_seconds = perf_counter()-t0
    complete_ref = c.put(home/'complete.json', dict(passed=True, schema='PTT-Q4-F1-O1-B-complete-v1',
        identity_context=context, identity_sha256=identity, source_manifest=source_ref,
        codec=codec_ref, stat_scale=scale_ref, statistics=statistics_ref, input_references=refs,
        model_config=c.desc(cfg), vocabulary=c.desc(vocab), snapshots=snapshots,
        production_complete=not engineering, physical_A_updates=0, physical_B_updates=len(records),
        classes=list(reader.scope['classes']), initialization=initialization,
        fixed_buffer_proof=proof, affine_change=affine_change(model, before_affine),
        step_audits=records, step_seconds=durations, first_three_seconds=durations[:3],
        training_diagnostics=diagnostics, train_seconds=train_seconds, seconds=perf_counter()-started,
        validation_reads=0, outer_test_reads=0, pre_B_reads=0, serialization=serial,
        source_checked_after_training=True))
    return dict(complete=complete_ref, complete_ref=complete_ref, model=model, codec=codec,
        stat_scale=scale, statistics=statistics, statistics_ref=statistics_ref, snapshots=snapshots,
        steps=len(records), train_seconds=train_seconds, step_audits=records, step_seconds=durations)


def training_eval(model, reader, codec, clock):
    from eval.proxytracer_ptt_q1.scoring import _rows_metrics
    mode = model.training
    before = {name: value.detach().clone() for name, value in model.named_buffers()}
    model.eval()
    records = []
    try:
        with torch.inference_mode():
            for first in range(0, len(reader.train), 30):
                clock.guard()
                rows = reader.train[first:first+30]
                view, ci, cv = reader.batch_rows(rows, 'post', codec, split='train')
                logits, _ = forward_visits(model, view, ci, cv, len(rows), microbatch=2048, guard=clock.guard)
                probability = logits.double().softmax(-1).cpu().tolist()
                for row, z, p in zip(rows, logits.double().cpu().tolist(), probability):
                    records.append(dict(session_id=row['session_id'], logits=z, probabilities=p))
    finally:
        c.require(all(torch.equal(before[name], value) for name, value in model.named_buffers()),
                  'training post eval cannot change fixed population or counters')
        model.train(mode)
    return dict(metrics=_rows_metrics(records, reader.scope, {row['session_id']: row for row in reader.train}),
                rows=records, read_side='post', read_split='train', model_selection=False)


def verify_endpoint(completion_ref, expected_context=None, *, purpose='production', guard=lambda: None):
    """B metadata/hash verifier; independent of A receipt qualification."""
    guard()
    complete = read_ref(completion_ref)
    context = complete['identity_context']
    c.require(complete['passed'] and complete['schema'] == 'PTT-Q4-F1-O1-B-complete-v1'
              and context['schema'] == B_SCHEMA and context['phase'] == 'B'
              and complete['identity_sha256'] == c.digest(context)
              and (expected_context is None or context == expected_context), 'typed B-only endpoint identity')
    _identity_policy(context, 'B')
    _qualification(complete, context, 'B', purpose)
    _audits(complete, 'B')
    c.require(context['scope_id'] == 'S1-DOM-vless-1' and context['inner_repeat'] is None
              and context['arm'] in ('Full-P', 'Full-SUP') and context['recipe'] == RECIPE
              and context['seed'] == SEED and context['points'] == [100]
              and context['model'] == READOUT and context['representation'] == 192
              and context['normalization_policy'] == NORMALIZATION_SCHEMA and context.get('pooling_policy') == POOLING_POLICY,
              'fixed registered Q4-F1 B policy')
    codec, statistics, scale = _coordinate_files(complete, context)
    source = read_ref(complete['source_manifest'])
    c.require(source['source_sha256'] == context['source_sha256'], 'same independently archived B source')
    assert_sources(source, guard)
    c.require((context.get('initialization') is not None) == (context['arm'] == 'Full-P'),
              'only paired fusion B may have A initialization')
    if context['arm'] == 'Full-P':
        accepted_a, _ = verify_a_asset(context['initialization'], purpose=purpose, guard=guard)
        reader = SimpleNamespace(scope=dict(id=context['scope_id']), inner_repeat=context['inner_repeat'],
                                 train=[dict(session_id=sid) for sid in context['train_ids']])
        validate_a_identity(accepted_a, reader, context['recipe'], context['seed'], codec,
                            statistics, scale, source, engineering=context['engineering'])
        c.require(complete['initialization']['complete'] == context['initialization']
                  and complete['initialization']['asset'] == accepted_a['asset']
                  and complete['initialization']['A_optimizer_inherited'] is False
                  and complete['initialization']['class_heads_inherited'] is False,
                  'B receipt binds its independently qualified own A state')
    expected_keys = {'engineering-final'} if context['engineering'] else {'1', *map(str, range(10, 101, 10))}
    c.require(set(complete['snapshots']) == expected_keys, 'all and only declared typed snapshots')
    for ref in (complete['model_config'], complete['vocabulary'], *complete['snapshots'].values()):
        guard()
        c.require(c.file_hash(ROOT/ref['path'], guard) == ref['sha256'], 'exact typed B output bytes')
    c.require(complete['fixed_buffer_proof']['passed'] and complete['fixed_buffer_proof']['counters_exact']
              and complete['validation_reads'] == complete['outer_test_reads'] == complete['pre_B_reads'] == 0,
              'B uses fixed statistics and training post only')
    return complete


def read_snapshot(completion_ref, expected_context=None, *, snapshot_ref=None,
                  purpose='production', guard=lambda: None):
    """Independent weights-only CPU readback for a typed fusion B snapshot."""
    complete = verify_endpoint(completion_ref, expected_context, purpose=purpose, guard=guard)
    context = complete['identity_context']
    key = 'engineering-final' if context['engineering'] else '100'
    reference = complete['snapshots'][key] if snapshot_ref is None else snapshot_ref
    keys = [name for name, value in complete['snapshots'].items() if value == reference]
    c.require(len(keys) == 1, 'one exact snapshot from its own completion')
    home = (ROOT/completion_ref['path']).parent
    c.require(ROOT/reference['path'] == home/'snapshots'/(keys[0]+'.pt'), 'own canonical snapshot path')
    payload = torch.load(c.fs(ROOT/reference['path']), map_location='cpu', weights_only=True)
    schema, digest, _ = _tensor_schema(payload, guard)
    c.require(set(schema) == {'model'} and payload['tensor_schema_sha256'] == digest
              and payload['schema'] == SNAPSHOT_SCHEMA and payload['kind'] == 'B-fusion-snapshot'
              and payload['identity_context'] == context and payload['identity_sha256'] == c.digest(context)
              and payload['normalization_policy'] == NORMALIZATION_SCHEMA and payload.get('pooling_policy') == POOLING_POLICY
              and payload['codec_ref'] == complete['codec'] and payload['stat_scale_ref'] == complete['stat_scale']
              and payload['statistics_ref'] == complete['statistics']
              and payload['classes'] == complete['classes'] == context['classes']
              and payload['pure_post_inference'] is True and payload['contains_pre_values'] is False
              and payload['contains_transport'] is False,
              'typed post-only fusion snapshot metadata and finite tensor group')
    codec, _, scale = _coordinate_files(complete, context)
    c.require(payload['codec'] == codec and payload['stat_scale'] == scale
              and payload['engineering'] == payload['engineering_override'] == context['engineering']
              and payload['completed_steps'] == payload['completed_stage_b_steps'], 'same saved inference coordinates')
    validate_snapshot_progress(payload, keys[0], complete)
    shapes = {'stat_encoder.0.weight': (64, 178), 'stat_encoder.0.bias': (64,),
        'stat_direct.weight': (5, 178), 'aggregator.0.weight': (192,), 'aggregator.0.bias': (192,),
        'aggregator.1.weight': (256, 192), 'aggregator.1.bias': (256,),
        'aggregator.4.weight': (5, 256), 'aggregator.4.bias': (5,)}
    c.require(all(name in payload['model'] and tuple(payload['model'][name].shape) == shape
                  and payload['model'][name].dtype == torch.float32 for name, shape in shapes.items())
              and not any(name.startswith(('transport.', 'projector.', 'residual.')) for name in payload['model']),
              'fusion192/direct178 snapshot, never header128 or training transport')
    return complete, payload


def validate_snapshot_progress(payload, key, complete):
    """Independent no-tensor check of final90 three-batch B-epoch progress."""
    steps = payload['completed_steps']
    c.require(type(steps) is int and 0 < steps <= B_STEPS, 'bounded integer B update count')
    if key == 'engineering-final':
        c.require(steps == complete['physical_B_updates'] and payload['epoch'] == steps//B_BATCHES
                  and payload['partial_epoch'] == bool(steps % B_BATCHES),
                  'honest engineering three-batch partial-epoch endpoint')
    else:
        c.require(isinstance(key, str) and key.isdigit() and 1 <= int(key) <= 100
                  and payload['epoch'] == int(key) and steps == B_BATCHES*int(key)
                  and payload['partial_epoch'] is False, 'complete final90 production snapshot epoch')
    return True
