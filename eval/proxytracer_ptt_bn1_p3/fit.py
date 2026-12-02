"""BN1 P3: fixed-role, fixed-population A100 / visit-readout B100 fitting.

No validation or test values are read here.  Original A loss / four-view order
and Q3 B visit loss are used unchanged.  CUDA outputs never enter JSON logs.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from time import perf_counter
import json
import math

import pandas  # noqa: F401 -- supported native import ordering
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_stage1.splits import weights
from eval.proxytracer_ptt_full import common as c, field_codec, graphs
from eval.proxytracer_ptt_full.fit import _save_torch, _views
from eval.proxytracer_ptt_full.full_model import LatentTransport
from eval.proxytracer_ptt_full.pipeline import RECIPES, reset_classification_head
from eval.proxytracer_ptt_full.schedules import stage_a_schedule, stage_b_schedule
from eval.proxytracer_ptt_full.trainer import train_step
from eval.proxytracer_ptt_q3.model import build_visit_model, forward_visits
from eval.proxytracer_ptt_q3.trainer import train_step_visit
from eval.proxytracer_ptt_bn1.normalization import (
    SCHEMA as NORMALIZATION_SCHEMA, NUMERICAL_FIELDS, apply_fixed_statistics,
    validate_fixed_statistics, batchnorm_registry,
)
from .runtime import ROOT, OUT, read_ref
from .freeze import source_manifest, assert_sources

SNAPSHOT_SCHEMA = 'typed_bn1_p3'
A_SCHEMA = 'PTT-BN1-P3-A-identity-v1'
B_SCHEMA = 'PTT-BN1-P3-B-identity-v1'
RECIPE = next(value for value in RECIPES if value['id'] == 'Conservative-rate')
SEED = 20261112


def state(model, encoder_only=False):
    return {name: value.detach().cpu().clone() for name, value in model.state_dict().items()
            if not encoder_only or not name.startswith('aggregator.')}


def json_step(result):
    """Only original scalar loss/audit; never serialize CUDA output tensors."""
    value = dict(loss=float(result['loss']), audit=result['audit'])
    c.require(math.isfinite(value['loss']), 'finite original training objective')
    # Strict JSON check rejects tensors, NaN/Inf, and accidental output payloads.
    encoded = json.dumps(value, allow_nan=False, sort_keys=True)
    return json.loads(encoded)


def fixed_buffers(model):
    registry = batchnorm_registry(model)
    return {field: {key: getattr(model.get_submodule(row['canonical_path']), key).detach().clone()
                    for key in ('running_mean', 'running_var', 'num_batches_tracked')}
            for field, row in registry['fields'].items()}


def assert_fixed_buffers(model, snapshot, statistics):
    validate_fixed_statistics(model, statistics)
    registry = batchnorm_registry(model)
    c.require(set(snapshot) == set(NUMERICAL_FIELDS), 'complete unique fixed-buffer reference')
    for field, row in registry['fields'].items():
        module = model.get_submodule(row['canonical_path'])
        for key, value in snapshot[field].items():
            c.require(torch.equal(getattr(module, key), value), 'fixed BN buffer changed: '+field+'.'+key)
    return dict(passed=True, independent_BN_objects=17, fixed_buffers_exact=True,
                counters_exact=True, alias_paths=102)


def affine_state(model):
    registry = batchnorm_registry(model)
    return {field: {key: getattr(model.get_submodule(row['canonical_path']), key).detach().cpu().clone()
                    for key in ('weight', 'bias')}
            for field, row in registry['fields'].items()}


def affine_change(model, before):
    now = affine_state(model)
    differences = {field: {key: float((now[field][key]-before[field][key]).abs().max().item())
                           for key in ('weight', 'bias')} for field in NUMERICAL_FIELDS}
    return dict(learned_affine_enabled=True, fields=differences,
                changed_fields=sum(any(value > 0 for value in row.values()) for row in differences.values()))


def _program(reader, recipe, seed, phase, engineering, steps):
    c.require(recipe == RECIPE and seed == SEED and reader.inner_repeat in (2, 3, 4)
              and reader.scope['id'] == 'S1-DOM-vless-1'
              and len(reader.scope['classes']) == 5 and len(reader.train) == 60,
              'fixed DOM5/VLESS inner member set, Conservative-rate and selection seed')
    c.require(reader.arm in ('Full-SUP', 'Full-P') and (phase != 'A' or reader.arm == 'Full-P'),
              'registered pure-post B or exact paired A/B')
    c.require(type(engineering) is bool and
              ((engineering and type(steps) is int and 0 < steps <= (100 if phase == 'A' else 200)) or
               (not engineering and steps is None)), 'explicit bounded engineering or complete A/B100')
    c.require(torch.cuda.is_available(), 'CUDA required, no CPU training fallback')


def _home(path):
    home = Path(path).absolute()
    c.require(home.is_relative_to(OUT.absolute()), 'new BN1 P3 output namespace only')
    c.fs(home).mkdir(parents=True, exist_ok=False)
    return home


def _input_refs(reader, require_pre):
    if hasattr(reader, 'input_refs'):
        return reader.input_refs(require_pre=require_pre)
    c.require(hasattr(reader, 'input_references'), 'Reader supplies role-authenticated header source refs')
    return reader.input_references(require_pre=require_pre)


def _statistics(statistics, statistics_ref, codec, reader, home, engineering):
    if isinstance(statistics, dict) and set(statistics) == {'path', 'sha256'}:
        c.require(statistics_ref is None or statistics_ref == statistics, 'one exact statistic source')
        statistics_ref = statistics
        statistics = read_ref(statistics_ref)
    elif statistics_ref is not None:
        c.require(read_ref(statistics_ref) == statistics, 'exact supplied sealed statistic payload')
    else:
        c.require(engineering, 'production requires an already authenticated statistic reference')
        statistics_ref = c.put(home/'engineering-statistics.json', statistics)
    c.require(statistics['schema'] == NORMALIZATION_SCHEMA and statistics['passed']
              and statistics['fit_side'] == 'post'
              and statistics['train_post_ids'] == sorted(row['session_id'] for row in reader.train)
              and statistics['codec_sha256'] == c.digest(codec)
              and statistics['scope_id'] == reader.scope['id']
              and statistics['inner_repeat'] == reader.inner_repeat,
              'same-role sealed train-post population and original codec')
    return statistics, statistics_ref


def _prepare(reader, home, require_pre, statistics, statistics_ref, engineering):
    reader.set_phase('A' if require_pre else 'B')
    codec = reader.prepare_raw(require_pre)
    codec_ref = c.put(home/'codec.json', codec)
    stats, stats_ref = _statistics(statistics, statistics_ref, codec, reader, home, engineering)
    cfg, vocab = field_codec.write_model_files(codec, home/'codec-files')
    refs = _input_refs(reader, require_pre)
    return codec, codec_ref, stats, stats_ref, cfg, vocab, refs


def _targets(reader):
    rows = reader.train
    contents = sorted({row['content_id'] for row in rows})
    y, ce = weights(rows, reader.scope['classes'], reader.scope['label'])
    _, mass = weights(rows, contents, 'url')
    codes = {value: index for index, value in enumerate(contents)}
    return (torch.tensor(y, device='cuda:0', dtype=torch.long),
            torch.tensor(ce, device='cuda:0', dtype=torch.float32),
            torch.tensor(mass, device='cuda:0', dtype=torch.float32),
            torch.tensor([codes[row['content_id']] for row in rows], device='cuda:0', dtype=torch.long))


def _context(reader, recipe, seed, phase, codec, statistics, stats_ref, refs, source, engineering, steps):
    return dict(schema=A_SCHEMA if phase == 'A' else B_SCHEMA,
        scope_id=reader.scope['id'], inner_repeat=reader.inner_repeat, arm=reader.arm,
        train_ids=[row['session_id'] for row in reader.train], classes=list(reader.scope['classes']),
        recipe=recipe, seed=seed, codec_sha256=c.digest(codec), statistics_sha256=c.digest(statistics),
        statistics_ref_sha256=stats_ref['sha256'], source_sha256=source['source_sha256'],
        normalization_policy=NORMALIZATION_SCHEMA, phase=phase, points=[100], epochs=100,
        microbatch=2048, execution='two_pass', clip_norm=5., engineering_override=engineering,
        step_limit=steps, input_references=refs, architecture='Q3-header128-visit-head',
        readout='head(pool(packet_repr))', learning_rate=recipe['lr_a' if phase == 'A' else 'lr_b'],
        weight_decay=1e-4, temperature=.2 if phase == 'A' else None)


def _save_snapshot(home, model, codec, codec_ref, stats_ref, context, identity, epoch, steps, serial, guard):
    return _save_torch(home/'snapshots'/(str(epoch)+'.pt'), dict(schema=SNAPSHOT_SCHEMA,
        kind='B-visit-snapshot', model=state(model), codec=codec, codec_ref=codec_ref,
        statistics_ref=stats_ref, normalization_policy=NORMALIZATION_SCHEMA,
        classes=context['classes'], arm=context['arm'], seed=context['seed'], epoch=epoch,
        completed_stage_b_steps=steps, identity_context=context, identity_sha256=identity,
        pure_post_inference=True, contains_pre_values=False, contains_transport=False,
        engineering_override=context['engineering_override'], partial_epoch=False), guard=guard, stats=serial)


def produce_a(reader, recipe, seed, statistics, *, home, engineering=False, steps=None, statistics_ref=None):
    _program(reader, recipe, seed, 'A', engineering, steps)
    clock = reader.clock
    clock.guard()
    started = perf_counter()
    home = _home(home)
    source, source_ref = source_manifest(home, clock.guard)
    codec, codec_ref, statistics, stats_ref, cfg, vocab, refs = _prepare(
        reader, home, True, statistics, statistics_ref, engineering)
    context = _context(reader, recipe, seed, 'A', codec, statistics, stats_ref, refs, source, engineering, steps)
    identity = c.digest(context)
    c.put(home/'identity-context.json', dict(identity_context=context, identity_sha256=identity,
        source_manifest=source_ref, locked_before_training=True))
    torch.manual_seed(seed)
    model = build_visit_model(cfg, vocab, graphs.build_graphs(), 5)
    apply_fixed_statistics(model, statistics)
    buffers, before_affine = fixed_buffers(model), affine_state(model)
    model.aggregator.requires_grad_(False)
    initial_head = {name: p.detach().clone() for name, p in model.aggregator.named_parameters()}
    torch.manual_seed(seed+200000)
    transport = LatentTransport().cuda()
    optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad]
        +list(transport.parameters()), lr=recipe['lr_a'], weight_decay=1e-4)
    torch.manual_seed(seed+600000)
    y, ce, mass, codes = _targets(reader)
    schedule = stage_a_schedule(reader.train, seed+400000, 100)
    c.require(len(schedule) == 100, 'single VLESS complete A100 has 100 updates')
    results, timings, serial, snapshots, diagnostics = [], [], [], {}, []
    members, epoch_mass = [], 0.
    t0 = perf_counter()
    for index, batch in enumerate(schedule):
        if engineering and index >= steps:
            break
        clock.guard()
        tick = perf_counter()
        indices = batch['indices']
        selected = torch.tensor(indices, device='cuda:0', dtype=torch.long)
        vv, ci, cv = _views(reader, indices, codec, 'A', index, seed)
        result = train_step(model, transport, vv, ci, cv, len(indices), codes[selected],
            mass[selected]*batch['mass_multiplier'], y[selected], ce[selected]*batch['mass_multiplier'],
            'Full-P', optimizer, phase='A', microbatch=2048, execution='two_pass', clip_norm=5., guard=clock.guard)
        results.append(json_step(result))
        assert_fixed_buffers(model, buffers, statistics)
        c.require(all(torch.equal(p, initial_head[name]) and p.grad is None
                      for name, p in model.aggregator.named_parameters()), 'A classification head frozen without decay')
        members.extend(indices)
        epoch_mass += float(mass[selected].sum().item())
        c.require(Counter(members) == Counter(range(60)) and abs(epoch_mass-1.) < 1e-5,
                  'complete once-per-parent A epoch and original URL mass')
        members, epoch_mass = [], 0.
        timings.append(perf_counter()-tick)
        epoch = batch['epoch']+1
        if epoch in (1, 3) or epoch % 10 == 0:
            snapshots[str(epoch)] = _save_torch(home/'snapshots'/(str(epoch)+'.pt'),
                dict(schema=SNAPSHOT_SCHEMA, kind='A-trajectory-snapshot', model=state(model),
                    transport=state(transport), codec=codec, codec_ref=codec_ref, statistics_ref=stats_ref,
                    identity_context=context, identity_sha256=identity, normalization_policy=NORMALIZATION_SCHEMA,
                    epoch=epoch, completed_steps=len(results), reusable_for_production=False,
                    class_head_frozen=True, engineering_override=engineering,
                    contains_raw_pre_values=False), guard=clock.guard, stats=serial)
        clock.progress('BN1-P3-A', scope=reader.scope['id'], inner_repeat=reader.inner_repeat,
            arm=reader.arm, phase='A', recipe=recipe['id'], completed_steps=len(results),
            completed_phase_steps=len(results), planned_steps=100, planned_phase_steps=100,
            epoch=batch['epoch']+1, loss=result['loss'], step_seconds=timings[-1],
            first_three_seconds=timings[:3], engineering_override=engineering,
            physical_B_updates=0, output=home.relative_to(ROOT).as_posix())
        if hasattr(clock, 'observe_step'):
            clock.observe_step('A', results[-1]['audit']['seconds'])
        del result, vv
    c.require(len(results) == (steps if engineering else 100), 'entire declared A work completed')
    timing = perf_counter()-t0
    buffer_proof = assert_fixed_buffers(model, buffers, statistics)
    assert_sources(source, clock.guard)
    asset = _save_torch(home/'asset.pt', dict(schema='typed_bn1_p3', kind='A-nonhead-asset',
        encoder=state(model, True), transport=state(transport), codec=codec, statistics_ref=stats_ref,
        normalization_policy=NORMALIZATION_SCHEMA, identity_context=context, identity_sha256=identity,
        completed_steps=len(results), reusable_for_production=not engineering,
        contains_raw_pre_values=False), guard=clock.guard, stats=serial)
    complete = c.put(home/'complete.json', dict(passed=True, schema='PTT-BN1-P3-A-complete-v1',
        identity_context=context, identity_sha256=identity, source_manifest=source_ref,
        codec=codec_ref, statistics=stats_ref, model_config=c.desc(cfg), vocabulary=c.desc(vocab),
        asset=asset, production_complete=not engineering, physical_A_updates=len(results),
        physical_B_updates=0, classes=list(reader.scope['classes']), fixed_buffer_proof=buffer_proof,
        affine_change=affine_change(model, before_affine), step_audits=results,
        snapshots=snapshots, training_diagnostics=diagnostics,
        step_seconds=timings, first_three_seconds=timings[:3], train_seconds=timing,
        seconds=perf_counter()-started, serialization=serial, validation_reads=0, outer_test_reads=0))
    return dict(complete=complete, complete_ref=complete, asset=asset, model=model, codec=codec,
                statistics=stats_ref, steps=len(results), train_seconds=timing)


def validate_a_identity(accepted, reader, recipe, seed, codec, statistics, source, *, engineering=False):
    """Pure-metadata same-role A authorization; never decode model tensors."""
    context = accepted['identity_context']
    c.require(accepted['passed'] and accepted['identity_sha256'] == c.digest(context)
              and context['schema'] == A_SCHEMA and context['phase'] == 'A'
              and context['scope_id'] == reader.scope['id'] and context['inner_repeat'] == reader.inner_repeat
              and context['arm'] == 'Full-P' and context['train_ids'] == [r['session_id'] for r in reader.train]
              and context['recipe'] == recipe and context['seed'] == seed
              and context['codec_sha256'] == c.digest(codec)
              and context['statistics_sha256'] == c.digest(statistics)
              and context['source_sha256'] == source['source_sha256'],
              'strict same-role A/B members, post coordinates, source and training policy')
    c.require(engineering or (accepted['production_complete'] and accepted['physical_A_updates'] == 100),
              'short engineering A cannot initialize production B')
    return context


def _initialization(init_asset, model, reader, recipe, seed, codec, statistics, source, engineering, guard):
    reference = init_asset.get('complete', init_asset.get('complete_ref'))
    c.require(reference is not None, 'canonical explicit new fixed-population A receipt')
    accepted = read_ref(reference)
    context = validate_a_identity(accepted, reader, recipe, seed, codec, statistics, source,
                                 engineering=engineering)
    c.require(read_ref(accepted['codec']) == codec and read_ref(accepted['statistics']) == statistics,
              'authenticated A original preprocessing/statistic files')
    producer_source = read_ref(accepted['source_manifest'])
    c.require(producer_source['source_sha256'] == source['source_sha256'], 'same authenticated A source')
    assert_sources(producer_source, guard)
    asset = accepted['asset']
    path = ROOT/asset['path']
    c.require(c.file_hash(path, guard) == asset['sha256'], 'exact authenticated A tensor payload')
    payload = torch.load(c.fs(path), map_location='cpu', weights_only=True)
    c.require(payload['schema'] == SNAPSHOT_SCHEMA and payload['kind'] == 'A-nonhead-asset'
              and payload['identity_context'] == context and payload['identity_sha256'] == c.digest(context)
              and payload['codec'] == codec and payload['statistics_ref'] == accepted['statistics']
              and (engineering or payload['reusable_for_production']), 'typed new A asset identity')
    expected = state(model, True)
    c.require(set(payload['encoder']) == set(expected), 'complete exact Q3 nonhead state schema')
    current = model.state_dict()
    current.update(payload['encoder'])
    model.load_state_dict(current, strict=True)
    validate_fixed_statistics(model, statistics)
    restored = state(model, True)
    c.require(all(torch.equal(value, restored[name]) for name, value in payload['encoder'].items()),
              'exact fixed-policy A nonhead restoration')
    return dict(complete=reference, asset=asset, identity_sha256=c.digest(context),
                raw_pre_values_loaded=False, A_optimizer_inherited=False, class_head_inherited=False)


def fit_b(reader, recipe, seed, statistics, *, home, init_asset=None, engineering=False,
          steps=None, statistics_ref=None):
    _program(reader, recipe, seed, 'B', engineering, steps)
    c.require((init_asset is not None) == (reader.arm == 'Full-P'), 'Pair alone initializes from new A')
    clock = reader.clock
    clock.guard()
    started = perf_counter()
    home = _home(home)
    source, source_ref = source_manifest(home, clock.guard)
    codec, codec_ref, statistics, stats_ref, cfg, vocab, refs = _prepare(
        reader, home, False, statistics, statistics_ref, engineering)
    context = _context(reader, recipe, seed, 'B', codec, statistics, stats_ref, refs, source, engineering, steps)
    context['initialization'] = None if init_asset is None else init_asset.get('complete', init_asset.get('complete_ref'))
    identity = c.digest(context)
    c.put(home/'identity-context.json', dict(identity_context=context, identity_sha256=identity,
        source_manifest=source_ref, locked_before_training=True))
    torch.manual_seed(seed)
    model = build_visit_model(cfg, vocab, graphs.build_graphs(), 5)
    apply_fixed_statistics(model, statistics)
    initialization = None if init_asset is None else _initialization(
        init_asset, model, reader, recipe, seed, codec, statistics, source, engineering, clock.guard)
    reset = reset_classification_head(model, seed+500000)
    model.requires_grad_(True)
    buffers, before_affine = fixed_buffers(model), affine_state(model)
    optimizer = torch.optim.AdamW(model.parameters(), lr=recipe['lr_b'], weight_decay=1e-4)
    torch.manual_seed(seed+610000)
    y, ce, _, _ = _targets(reader)
    schedule = stage_b_schedule(reader.train, seed+410000, 100)
    c.require(len(schedule) == 200, '60 visits / 30 per B batch / B100 = 200 updates')
    results, timings, snapshots, diagnostics, serial = [], [], {}, [], []
    members, epoch_mass = [], 0.
    t0 = perf_counter()
    for index, batch in enumerate(schedule):
        if engineering and index >= steps:
            break
        clock.guard()
        tick = perf_counter()
        indices = batch['indices']
        selected = torch.tensor(indices, device='cuda:0', dtype=torch.long)
        view, ci, cv = reader.batch(indices, 'post', codec)
        result = train_step_visit(model, view, ci, cv, len(indices), y[selected],
            ce[selected]*batch['mass_multiplier'], optimizer, microbatch=2048,
            execution='two_pass', clip_norm=5., guard=clock.guard)
        results.append(json_step(result))
        assert_fixed_buffers(model, buffers, statistics)
        members.extend(indices)
        epoch_mass += float(ce[selected].sum().item())
        timings.append(perf_counter()-tick)
        epoch = batch['epoch']+1
        if batch['batch'] == 1:
            c.require(Counter(members) == Counter(range(60)) and abs(epoch_mass-1.) < 1e-5,
                      'complete once-per-parent B epoch and original class mass')
            members, epoch_mass = [], 0.
            if epoch == 1 or epoch % 10 == 0:
                snapshots[str(epoch)] = _save_snapshot(home, model, codec, codec_ref, stats_ref,
                    context, identity, epoch, len(results), serial, clock.guard)
                diagnostic = training_eval(model, reader, codec, clock)
                diagnostic['epoch'] = epoch
                diagnostics.append(diagnostic)
        clock.progress('BN1-P3-B', scope=reader.scope['id'], inner_repeat=reader.inner_repeat,
            arm=reader.arm, phase='B', recipe=recipe['id'], epoch=epoch,
            completed_steps=len(results), completed_phase_steps=len(results), planned_steps=200,
            planned_phase_steps=200, loss=result['loss'], step_seconds=timings[-1],
            engineering_override=engineering, output=home.relative_to(ROOT).as_posix())
        if hasattr(clock, 'observe_step'):
            clock.observe_step('B', results[-1]['audit']['seconds'])
        del result, view
    c.require(len(results) == (steps if engineering else 200), 'entire declared B work completed')
    buffer_proof = assert_fixed_buffers(model, buffers, statistics)
    assert_sources(source, clock.guard)
    complete = c.put(home/'complete.json', dict(passed=True, schema='PTT-BN1-P3-B-complete-v1',
        identity_context=context, identity_sha256=identity, source_manifest=source_ref,
        codec=codec_ref, statistics=stats_ref, model_config=c.desc(cfg), vocabulary=c.desc(vocab),
        snapshots=snapshots, production_complete=not engineering,
        physical_A_updates=0, physical_B_updates=len(results), classes=list(reader.scope['classes']),
        initialization=initialization, head_reset=reset, fixed_buffer_proof=buffer_proof,
        affine_change=affine_change(model, before_affine), step_audits=results, step_seconds=timings,
        training_diagnostics=diagnostics, train_seconds=perf_counter()-t0,
        seconds=perf_counter()-started, serialization=serial, validation_reads=0, outer_test_reads=0,
        pre_B_reads=0, source_checked_after_training=True))
    return dict(complete=complete, complete_ref=complete, model=model, codec=codec, snapshots=snapshots,
                statistics=stats_ref, step_audits=results)


def training_eval(model, reader, codec, clock):
    from eval.proxytracer_ptt_q1.scoring import _rows_metrics
    mode = model.training
    model.eval()
    before = {name: value.detach().clone() for name, value in model.named_buffers()}
    records = []
    try:
        with torch.inference_mode():
            for first in range(0, len(reader.train), 30):
                clock.guard()
                rows = reader.train[first:first+30]
                view, ci, cv = reader.batch_rows(rows, 'post', codec, split='train')
                logits, _ = forward_visits(model, view, ci, cv, len(rows), microbatch=2048, guard=clock.guard)
                probabilities = logits.double().softmax(-1).cpu().tolist()
                for row, z, p in zip(rows, logits.double().cpu().tolist(), probabilities):
                    records.append(dict(session_id=row['session_id'], logits=z, probabilities=p))
    finally:
        c.require(all(torch.equal(before[name], value) for name, value in model.named_buffers()),
                  'training eval never changes fixed statistics / counters')
        model.train(mode)
    byid = {row['session_id']: row for row in reader.train}
    return dict(metrics=_rows_metrics(records, reader.scope, byid), rows=records,
                read_split='train', read_side='post', model_selection=False)


def verify_endpoint(completion_ref, expected_context=None, *, purpose='production', guard=lambda: None):
    """Independent metadata/file-hash acceptance; never decode tensor payloads."""
    c.require(purpose in ('engineering', 'production'), 'explicit endpoint purpose')
    guard()
    complete = read_ref(completion_ref)
    context = complete['identity_context']
    c.require(complete['passed'] and context['schema'] == B_SCHEMA and context['phase'] == 'B'
              and complete['identity_sha256'] == c.digest(context)
              and (expected_context is None or context == expected_context), 'typed B endpoint identity')
    c.require(context['scope_id'] == 'S1-DOM-vless-1' and context['inner_repeat'] in (2, 3, 4)
              and context['arm'] in ('Full-SUP', 'Full-P') and context['points'] == [100]
              and context['recipe'] == RECIPE and context['seed'] == SEED
              and context['normalization_policy'] == NORMALIZATION_SCHEMA, 'fixed BN1 P3 policy')
    if purpose == 'production':
        c.require(complete['production_complete'] and not context['engineering_override']
                  and complete['physical_B_updates'] == 200 and complete['physical_A_updates'] == 0
                  and set(complete['snapshots']) == {'1', *map(str, range(10, 101, 10))},
                  'complete B100 production snapshots and updates')
    codec, statistics = read_ref(complete['codec']), read_ref(complete['statistics'])
    c.require(c.digest(codec) == context['codec_sha256'] and c.digest(statistics) == context['statistics_sha256']
              and codec['train_post_ids'] == sorted(context['train_ids'])
              and statistics['train_post_ids'] == sorted(context['train_ids']), 'exact legal post coordinates')
    source = read_ref(complete['source_manifest'])
    c.require(source['source_sha256'] == context['source_sha256'], 'exact frozen source context')
    assert_sources(source, guard)
    for reference in (complete['model_config'], complete['vocabulary'], *complete['snapshots'].values()):
        guard()
        c.require(c.file_hash(ROOT/reference['path'], guard) == reference['sha256'], 'exact sealed endpoint file')
    c.require(complete['fixed_buffer_proof']['passed'] and complete['fixed_buffer_proof']['counters_exact']
              and complete['validation_reads'] == complete['outer_test_reads'] == complete['pre_B_reads'] == 0,
              'fixed buffers and training-only production')
    return complete
