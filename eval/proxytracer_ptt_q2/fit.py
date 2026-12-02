"""Q2 Full-P fitting with independently sealed, task-free Stage A reuse.

The numerical equations and schedules are the existing Full-P implementation.
Only the A asset boundary is new.  An asset may cross DOM/URL for the same
deployment/fold/inner-members/seed/recipe and exact source/data contracts.
Neither Q1 nor the original full fitter is changed by this module.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from pathlib import Path
from time import perf_counter

import pandas  # noqa: F401 -- native-library order is intentional
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_stage1.splits import weights
from eval.proxytracer_ptt_full import common as c, field_codec, graphs
from eval.proxytracer_ptt_full.contract import FIELDS, EXPERT_FIELDS, definition
from eval.proxytracer_ptt_full.fit import (
    _save_torch, _state, _lock_raw_caches, _assert_sources_unchanged, _views,
)
from eval.proxytracer_ptt_full.full_model import LatentTransport, build_model
from eval.proxytracer_ptt_full.pipeline import RECIPES, reset_classification_head, _checked
from eval.proxytracer_ptt_full.schedules import stage_a_schedule, stage_b_schedule
from eval.proxytracer_ptt_full.trainer import train_step


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT Q2 fit: '+why)


def _source_paths():
    full = Path(__file__).resolve().parents[1]/'proxytracer_ptt_full'
    paths = list(full.glob('*.py')) + list(Path(__file__).parent.glob('*.py'))
    paths += [c.UPSTREAM/name for name in ('models/FieldEmbedding.py',
        'models/ProtocolTreeGAttention_le.py', 'models/SparseProtocolTreeGAttention.py',
        'utils/pyg_batch_utils.py')]
    return sorted(set(paths))


def source_semantic(guard=lambda: None):
    """Same live-byte semantic identity before request creation and fitting."""
    files = []
    for path in _source_paths():
        guard()
        files.append(c.desc(path))
    return dict(upstream_revision=c.REVISION, files=files,
        runtime=dict(torch=torch.__version__, cuda=torch.version.cuda,
                     pandas=pandas.__version__, pyarrow=pyarrow.__version__))


def _lock_sources(home, guard):
    semantic = source_semantic(guard)
    pairs = []
    for live in semantic['files']:
        guard()
        original = c.ROOT/live['path']
        archive = home/'source-snapshot'/live['path']
        c.fs(archive.parent).mkdir(parents=True, exist_ok=True)
        with c.fs(archive).open('xb') as stream:
            stream.write(c.fs(original).read_bytes())
        archived = c.desc(archive)
        _require(live['sha256'] == archived['sha256'], 'exact frozen source bytes')
        pairs.append(dict(live=live, archived=archived))
    record = dict(passed=True, frozen_before_training=True, semantic=semantic,
                  files=pairs, source_sha256=c.digest(semantic))
    return record, c.put(home/'source-manifest.json', record)


def _arguments(reader, recipe, seed, phase_a_epochs, phase_b_epochs,
               engineering_override, step_limits, microbatch, execution):
    _require(reader.arm == 'Full-P', 'Q2 only adds the registered Full-P arm')
    _require(recipe in RECIPES and type(seed) is int, 'registered recipe and seed')
    _require(type(engineering_override) is bool and execution == 'two_pass',
             'explicit purpose and common validated two-pass backend')
    _require(type(microbatch) is int and microbatch == 2048, 'unchanged Q1 microbatch')
    points = tuple((20, 50, 100) if phase_b_epochs is None else
                   [phase_b_epochs] if type(phase_b_epochs) is int else phase_b_epochs)
    _require(points and tuple(sorted(set(points))) == points and
             all(type(x) is int and x > 0 for x in points), 'ordered B snapshots')
    _require(type(phase_a_epochs) is int and phase_a_epochs > 0, 'positive A epochs')
    limits = {} if step_limits is None else dict(step_limits)
    _require(set(limits) <= {'A', 'B'} and all(type(v) is int and v > 0 for v in limits.values()),
             'explicit engineering-only step limits')
    if not engineering_override:
        _require(phase_a_epochs == 100 and set(points) <= {20, 50, 100} and not limits,
                 'production uses A100 and registered B snapshots')
    return points, limits


def _context(reader, recipe, seed, phase_a_epochs, points, engineering, limits,
             microbatch, execution, codec, raw_refs, graph_info, source_hash):
    graph_definition = {name: {key: value.tolist() if torch.is_tensor(value) else value
                        for key, value in graph.items()} for name, graph in graph_info.items()}
    return dict(scope_id=reader.scope['id'], inner_repeat=reader.inner_repeat, arm=reader.arm,
        train_ids=[row['session_id'] for row in reader.train], recipe=recipe, seed=seed,
        phase_a_epochs=phase_a_epochs, phase_b_epochs=list(points), step_limits=limits,
        engineering_override=engineering, microbatch=microbatch, execution=execution,
        schema_sha256=c.digest(definition()), source_sha256=source_hash,
        raw_cache_refs=raw_refs, codec_sha256=c.digest(codec), graph_sha256=c.digest(graph_definition))


def expected_context(reader, recipe, seed, points=None, execution='two_pass', clock=None, *,
                     phase_a_epochs=100, phase_b_epochs=None,
                     engineering_override=False, step_limits=None, microbatch=2048,
                     ):
    """Independent training request identity, before constructing a model."""
    if clock is not None:
        _require(clock is reader.clock, 'request uses the same explicit reader clock')
    if points is not None:
        _require(phase_b_epochs is None, 'one B snapshot argument')
        phase_b_epochs = points
    points, limits = _arguments(reader, recipe, seed, phase_a_epochs, phase_b_epochs,
        engineering_override, step_limits, microbatch, execution)
    reader.clock.guard()
    codec = reader.prepare_raw(require_pre=True)
    raw_refs = _lock_raw_caches(reader, reader.clock.guard)
    return _context(reader, recipe, seed, phase_a_epochs, points, engineering_override,
        limits, microbatch, execution, codec, raw_refs, graphs.build_graphs(),
        c.digest(source_semantic(reader.clock.guard)))


def stage_a_context(context):
    """Remove only task/head and Stage B schedule from an exact fit context."""
    from eval.proxytracer_ptt_full.endpoint import _validate_context
    _validate_context(context)
    _require(context['arm'] == 'Full-P', 'only P assets in Q2')
    scope = context['scope_id']
    _require(('-DOM-' in scope) != ('-URL-' in scope), 'explicit DOM or URL scope')
    result = {key: deepcopy(value) for key, value in context.items()
              if key not in ('scope_id', 'phase_b_epochs', 'step_limits')}
    result['role_scope'] = scope.replace('-DOM-', '-TASK-').replace('-URL-', '-TASK-')
    result['step_limits_A'] = ({'A': context['step_limits']['A']}
                                if 'A' in context['step_limits'] else {})
    result['training_sides'] = ['pre', 'post']
    result['schema'] = 'PTT-Q2-stage-A-context-v1'
    return result


def _state_digest(state):
    """Exact CPU-byte digest, including BN buffers and alias state keys."""
    from hashlib import sha256
    value = sha256()
    for name, tensor in sorted(state.items()):
        array = tensor.detach().cpu().contiguous()
        value.update(c.digest(dict(name=name, shape=list(array.shape), dtype=str(array.dtype))).encode())
        value.update(array.reshape(-1).view(torch.uint8).numpy().tobytes())
    return value.hexdigest()


def _read_ref(reference, guard=lambda: None):
    path = _checked(reference, guard)
    return c.read(path, reference['sha256'])


def _asset_receipt(receipt, guard=lambda: None):
    """Accept a direct A receipt or the scheduler's authenticated fit handoff."""
    _require(isinstance(receipt, dict), 'explicit Stage A handoff')
    if set(receipt) == {'complete_ref', 'closeout_ref'}:
        return deepcopy(receipt)
    _require(set(receipt) == {'complete', 'closeout'}, 'registered Stage A fit handoff keys')
    complete_path = _checked(receipt['complete'], guard)
    closeout_path = _checked(receipt['closeout'], guard)
    complete = _read_ref(receipt['complete'], guard)
    closing = _read_ref(receipt['closeout'], guard)
    _require(complete_path.name == 'complete.json' and closeout_path == complete_path.parent/'closeout.json'
             and complete.get('passed') is True and closing.get('passed') is True and
             closing.get('complete') == receipt['complete'] and
             closing.get('identity_sha256') == complete.get('identity_sha256') and
             closing.get('source_checked_after_training') is True,
             'scheduler producer fit and independent closeout authenticated')
    return deepcopy(complete['stage_a_asset_receipt'])


def verify_stage_a_asset(receipt, expected, *, guard=lambda: None):
    """Validate an independently sealed asset; this function loads no tensors."""
    receipt = _asset_receipt(receipt, guard)
    _require(isinstance(receipt, dict) and set(receipt) == {'complete_ref', 'closeout_ref'},
             'explicit independent Stage A completion and closeout')
    complete_path = _checked(receipt['complete_ref'], guard)
    closing_path = _checked(receipt['closeout_ref'], guard)
    _require(complete_path.name == 'stage-a-complete.json' and
             closing_path == complete_path.parent/'stage-a-closeout.json', 'canonical A asset namespace')
    complete = _read_ref(receipt['complete_ref'], guard)
    closing = _read_ref(receipt['closeout_ref'], guard)
    context = complete.get('identity_context')
    _require(complete.get('passed') is True and complete.get('schema') == 'PTT-Q2-stage-A-complete-v1',
             'sealed A producer')
    _require(complete.get('identity_sha256') == c.digest(context), 'producer identity digest')
    wanted = stage_a_context(expected)
    _require(complete.get('stage_a_context') == stage_a_context(context) == wanted and
             complete.get('stage_a_key') == c.digest(wanted), 'exact task-free A compatibility')
    _require(closing.get('passed') is True and closing.get('complete_ref') == receipt['complete_ref'] and
             closing.get('stage_a_key') == complete['stage_a_key'] and
             closing.get('source_checked') is True, 'independent A closeout chain')
    source = _read_ref(complete['source_manifest'], guard)
    _require(source.get('passed') is True and source.get('frozen_before_training') is True and
             source.get('source_sha256') == context['source_sha256'] == c.digest(source['semantic']),
             'producer source semantic bound')
    _assert_sources_unchanged(source, guard)
    for member in context['raw_cache_refs'].values():
        _checked(member, guard)
    stage = complete.get('stage', {})
    _require(stage.get('phase') == 'A' and stage.get('complete') is True and
             stage.get('planned_epochs') == context['phase_a_epochs'] and
             stage.get('complete_epochs') == context['phase_a_epochs'] and
             stage.get('completed_steps') == stage.get('planned_steps') and
             stage.get('partial_epoch') is False, 'complete, nonpartial A schedule')
    if not expected['engineering_override']:
        _require(context['engineering_override'] is False and context['phase_a_epochs'] == 100 and
                 complete.get('reusable_for_production') is True, 'only complete production A100 may initialize production')
    else:
        _require(context['engineering_override'] is True, 'engineering remains separately qualified')
    asset_path = _checked(complete['pretraining_asset'], guard)
    _require(asset_path == complete_path.parent/'pretraining.pt', 'A tensors belong to producer')
    return complete


def _restore_nonhead(model, encoder):
    current = model.state_dict()
    required = {name for name in current if not name.startswith('aggregator.')}
    _require(set(encoder) == required, 'exact encoder and BN keys; only class head excluded')
    for name, value in encoder.items():
        _require(value.shape == current[name].shape and value.dtype == current[name].dtype and
                 torch.isfinite(value).all(), 'compatible finite encoder tensor '+name)
    current.update(encoder)
    model.load_state_dict(current, strict=True)
    restored = _state(model, exclude_head=True)
    _require(all(torch.equal(restored[name], tensor.cpu()) for name, tensor in encoder.items()),
             'exact full nonhead and BN restoration')


def validate_stage_a_link(completion_ref, guard=lambda: None, *, expected_context=None):
    """Additional provenance audit after the original endpoint verifier."""
    complete = _read_ref(completion_ref, guard)
    context = complete['identity_context']
    if expected_context is not None:
        _require(context == expected_context, 'current independently requested consumer context')
    own = verify_stage_a_asset(complete['stage_a_asset_receipt'], context, guard=guard)
    _require(own['pretraining_asset'] == complete['pretraining_asset'] and
             own['identity_context'] == context and own['identity_sha256'] == c.digest(context),
             'consumer endpoint owns its exact A identity and payload')
    reference = complete.get('stage_a_reuse_link')
    if reference is None:
        _require(complete.get('stage_a_reused') is False and complete.get('physical_stage_a_updates') ==
                 complete['stages'][0]['completed_steps'], 'producer physical A work counted')
        return dict(passed=True, reused=False, stage_a_key=own['stage_a_key'], tensors_loaded=0)
    link = _read_ref(reference, guard)
    _require(link.get('passed') is True and link.get('consumer_identity_sha256') == c.digest(context) and
             link.get('consumer_pretraining_asset') == complete['pretraining_asset'] and
             complete.get('stage_a_reused') is True and complete.get('physical_stage_a_updates') == 0,
             'explicit consumer link and zero new A optimization')
    producer = verify_stage_a_asset(link['producer_receipt'], context, guard=guard)
    _require(link['stage_a_key'] == producer['stage_a_key'] == own['stage_a_key'] and
             link['initial_encoder_sha256'] == producer['initial_encoder_sha256'] == own['initial_encoder_sha256'] and
             link['initial_transport_sha256'] == producer['initial_transport_sha256'] == own['initial_transport_sha256'] and
             producer['encoder_sha256'] == own['encoder_sha256'] and
             producer['transport_sha256'] == own['transport_sha256'] and
             link['encoder_sha256'] == own['encoder_sha256'] and
             link['transport_sha256'] == own['transport_sha256'], 'same initial and trained encoder/transport')
    return dict(passed=True, reused=True, stage_a_key=own['stage_a_key'],
                producer=link['producer_receipt'], tensors_loaded=0)


def fit_pipeline(reader, recipe, seed, *, phase_a_epochs=100, phase_b_epochs=None,
                 engineering_override=False, step_limits=None, microbatch=2048,
                 execution='two_pass', home=None, stage_a_asset=None):
    points, limits = _arguments(reader, recipe, seed, phase_a_epochs, phase_b_epochs,
        engineering_override, step_limits, microbatch, execution)
    _require(torch.cuda.is_available(), 'CUDA required; no CPU model fallback')
    _require(home is not None, 'explicit Q2-owned fit namespace')
    with torch.random.fork_rng(devices=list(range(torch.cuda.device_count()))):
        return _fit(reader, recipe, seed, phase_a_epochs, points, engineering_override,
                    limits, microbatch, execution, Path(home).absolute(), stage_a_asset)


def _fit(reader, recipe, seed, phase_a_epochs, points, engineering, limits,
         microbatch, execution, home, asset_receipt):
    started, clock = perf_counter(), reader.clock
    clock.guard()
    _require(home.is_relative_to(c.OUT), 'new current-run training namespace')
    c.fs(home).mkdir(parents=True, exist_ok=False)
    source_manifest, source_ref = _lock_sources(home, clock.guard)
    codec = reader.prepare_raw(require_pre=True)
    codec_ref = c.put(home/'codec.json', codec)
    cfg, vocab = field_codec.write_model_files(codec, home/'codec-files')
    rows, classes = list(reader.train), list(reader.scope['classes'])
    ids = [row['session_id'] for row in rows]
    contents = sorted({row['content_id'] for row in rows})
    _require(len(ids) == len(set(ids)) and len(contents) == 30, 'thirty-URL exact parent roster')
    labels, ce_values = weights(rows, classes, reader.scope['label'])
    _, ssl_values = weights(rows, contents, 'url')
    codes = {content: i for i, content in enumerate(contents)}
    device = 'cuda:0'
    y = torch.tensor(labels, device=device, dtype=torch.long)
    ce_mass = torch.tensor(ce_values, device=device, dtype=torch.float32)
    ssl_mass = torch.tensor(ssl_values, device=device, dtype=torch.float32)
    url_codes = torch.tensor([codes[row['content_id']] for row in rows], device=device, dtype=torch.long)
    raw_refs = _lock_raw_caches(reader, clock.guard)
    graph_info = graphs.build_graphs()
    context = _context(reader, recipe, seed, phase_a_epochs, points, engineering,
        limits, microbatch, execution, codec, raw_refs, graph_info, source_manifest['source_sha256'])
    identity = c.digest(context)
    identity_ref = c.put(home/'identity-context.json', dict(identity_context=context,
        identity_sha256=identity, source_manifest=source_ref, locked_before_training=True))
    torch.manual_seed(seed)
    model = build_model(cfg, vocab, graph_info, len(classes))
    initial_encoder = _state_digest(_state(model, exclude_head=True))
    torch.manual_seed(seed+200000)
    transport = LatentTransport().to(device)
    initial_transport = _state_digest(_state(transport))
    stages, snapshots, serialization_stats = [], {}, []
    elapsed = dict(prepare_and_build=perf_counter()-started)

    def save_snapshot(epoch, completed_steps, *, partial):
        key = str(epoch) if not partial else 'engineering-partial'
        payload = dict(schema='PTT-post-only-snapshot-v1', model=_state(model), codec=codec,
            classes=classes, arm=reader.arm, seed=seed, epoch=epoch, identity_context=context,
            identity_sha256=identity, completed_stage_b_steps=completed_steps,
            pure_post_inference=True, engineering_override=engineering, partial_epoch=partial,
            contains_pre_values=False, contains_transport=False)
        snapshots[key] = _save_torch(home/'snapshots'/(key+'.pt'), payload,
                                   guard=clock.guard, stats=serialization_stats)

    def run_stage(phase, epochs, optimizer, checkpoints):
        schedule = (stage_a_schedule if phase == 'A' else stage_b_schedule)(
            rows, seed+(400000 if phase == 'A' else 410000), epochs)
        per_epoch = sum(entry['epoch'] == 0 for entry in schedule)
        count, epoch_members, epoch_mass, last_audit = 0, [], 0., None
        for batch in schedule:
            clock.guard()
            if phase in limits and count >= limits[phase]:
                break
            indices = batch['indices']
            selected = torch.tensor(indices, device=device, dtype=torch.long)
            views, ci, cv = _views(reader, indices, codec, phase, count, seed)
            factor = batch['mass_multiplier']
            result = train_step(model, transport, views, ci, cv, len(indices),
                url_codes[selected], ssl_mass[selected]*factor, y[selected], ce_mass[selected]*factor,
                reader.arm, optimizer, microbatch=microbatch, phase=phase, execution=execution,
                donor_index=None, clip_norm=5., guard=clock.guard)
            count += 1
            epoch_members.extend(indices)
            epoch_mass += float((ssl_mass if phase == 'A' else ce_mass)[selected].sum().item())
            last_audit = result['audit']
            if batch['batch']+1 == per_epoch:
                _require(Counter(epoch_members) == Counter(range(len(rows))), 'complete parent epoch')
                _require(abs(epoch_mass-1.) < 1e-5, 'original visit mass totals one per epoch')
                epoch_members, epoch_mass = [], 0.
                if phase == 'B' and batch['epoch']+1 in checkpoints:
                    save_snapshot(batch['epoch']+1, count, partial=False)
            clock.progress('PTT-finite-fit', scope=reader.scope['id'], inner_repeat=reader.inner_repeat,
                arm=reader.arm, recipe=recipe['id'], seed=seed, phase=phase,
                engineering_override=engineering, epoch=batch['epoch']+1,
                completed_phase_steps=count, planned_phase_steps=len(schedule), loss=result['loss'],
                output=home.relative_to(c.ROOT).as_posix())
        summary = dict(phase=phase, completed_steps=count, planned_steps=len(schedule),
            planned_epochs=epochs, complete_epochs=count//per_epoch,
            partial_epoch=bool(count % per_epoch), complete=count == len(schedule), last_step=last_audit)
        stages.append(summary)
        return summary

    model.aggregator.requires_grad_(False)
    before = perf_counter()
    producer = None
    if asset_receipt is None:
        optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad]+list(transport.parameters()),
                                     lr=recipe['lr_a'], weight_decay=recipe['weight_decay'])
        torch.manual_seed(seed+600000)
        a = run_stage('A', phase_a_epochs, optimizer, ())
        del optimizer
        physical_a = a['completed_steps']
    else:
        producer = verify_stage_a_asset(asset_receipt, context, guard=clock.guard)
        _require(producer['initial_encoder_sha256'] == initial_encoder and
                 producer['initial_transport_sha256'] == initial_transport,
                 'task head shape does not change initial encoder/transport')
        path = _checked(producer['pretraining_asset'], clock.guard)
        payload = torch.load(c.fs(path), map_location='cpu', weights_only=True)
        _require(payload.get('identity_context') == producer['identity_context'] and
                 payload.get('identity_sha256') == producer['identity_sha256'] and
                 payload.get('schema') == 'PTT-training-asset-v1' and
                 payload.get('engineering_override') is engineering and
                 payload.get('train_ids') == ids and payload.get('recipe') == recipe and
                 payload.get('seed') == seed and payload.get('training_sides') == ['pre', 'post'] and
                 payload.get('stage') == producer['stage'] and
                 payload.get('reusable_for_production') is producer['reusable_for_production'],
                 'producer tensor metadata matches independent A receipt')
        _require(_state_digest(payload['encoder']) == producer['encoder_sha256'] and
                 _state_digest(payload['transport']) == producer['transport_sha256'], 'exact A state bytes')
        _restore_nonhead(model, payload['encoder'])
        transport.load_state_dict(payload['transport'], strict=True)
        _require(_state_digest(_state(transport)) == producer['transport_sha256'], 'exact transport load')
        a = deepcopy(producer['stage'])
        stages.append(a)
        physical_a = 0
    elapsed['stage_a'] = perf_counter()-before
    pretraining = _save_torch(home/'pretraining.pt', dict(schema='PTT-training-asset-v1',
        encoder=_state(model, exclude_head=True), transport=_state(transport), codec=codec,
        training_sides=['pre', 'post'], train_ids=ids, recipe=recipe, seed=seed, stage=a,
        identity_context=context, identity_sha256=identity, engineering_override=engineering,
        reusable_for_production=not engineering and a['complete']), guard=clock.guard, stats=serialization_stats)
    a_context = stage_a_context(context)
    own_a = dict(schema='PTT-Q2-stage-A-complete-v1', passed=a['complete'],
        identity_context=context, identity_sha256=identity, stage_a_context=a_context,
        stage_a_key=c.digest(a_context), stage=a, pretraining_asset=pretraining,
        source_manifest=source_ref, reusable_for_production=not engineering and a['complete'],
        initial_encoder_sha256=initial_encoder, initial_transport_sha256=initial_transport,
        encoder_sha256=_state_digest(_state(model, exclude_head=True)),
        transport_sha256=_state_digest(_state(transport)),
        physical_stage_a_updates=physical_a, reused=asset_receipt is not None)
    _assert_sources_unchanged(source_manifest, clock.guard)
    a_complete_ref = c.put(home/'stage-a-complete.json', own_a)
    a_close_ref = c.put(home/'stage-a-closeout.json', dict(passed=a['complete'],
        complete_ref=a_complete_ref, stage_a_key=own_a['stage_a_key'], source_checked=True))
    own_receipt = dict(complete_ref=a_complete_ref, closeout_ref=a_close_ref)
    link_ref = None
    if producer is not None:
        link_ref = c.put(home/'stage-a-reuse.json', dict(passed=True,
            producer_receipt=asset_receipt, consumer_identity_sha256=identity,
            consumer_pretraining_asset=pretraining, stage_a_key=own_a['stage_a_key'],
            initial_encoder_sha256=initial_encoder, initial_transport_sha256=initial_transport,
            encoder_sha256=own_a['encoder_sha256'], transport_sha256=own_a['transport_sha256'],
            semantic_A_steps=a['completed_steps'], physical_A_steps=0,
            optimizer_or_RNG_inherited=False, class_head_inherited=False))
    reset = reset_classification_head(model, seed+500000)
    optimizer = torch.optim.AdamW(model.parameters(), lr=recipe['lr_b'], weight_decay=recipe['weight_decay'])
    torch.manual_seed(seed+610000)
    before = perf_counter()
    b = run_stage('B', max(points), optimizer, points)
    elapsed['stage_b'] = perf_counter()-before
    if not b['complete']:
        _require(engineering, 'partial production B cannot be accepted')
        save_snapshot(b['complete_epochs'], b['completed_steps'], partial=True)
    complete = all(stage['complete'] for stage in stages)
    production = complete and not engineering
    _require(not production or set(snapshots) == set(map(str, points)), 'all production B snapshots sealed')
    before = perf_counter()
    _assert_sources_unchanged(source_manifest, clock.guard)
    elapsed['serialization_and_readback'] = sum(row['total_seconds'] for row in serialization_stats)
    elapsed['final_source_check'] = perf_counter()-before
    result = dict(passed=True, scope_id=reader.scope['id'], inner_repeat=reader.inner_repeat,
        arm=reader.arm, seed=seed, recipe=recipe, train_ids=ids, classes=classes,
        codec=codec_ref, model_config=c.desc(cfg), vocabulary=c.desc(vocab), identity_context=context,
        identity_sha256=identity, identity_record=identity_ref, source_manifest=source_ref,
        tensor_readbacks=serialization_stats, stages=stages, pretraining_asset=pretraining,
        snapshots=snapshots, head_reset=reset, production_complete=production,
        engineering_override=engineering, requested_stage_b_epochs=list(points),
        validation_reads=0, outer_test_reads=0, validation_pre_reads=0, outer_test_pre_reads=0,
        timings=elapsed, seconds=perf_counter()-started, home=home.relative_to(c.ROOT).as_posix(),
        stage_a_reused=producer is not None, stage_a_reuse_link=link_ref,
        stage_a_asset_receipt=own_receipt, physical_stage_a_updates=physical_a,
        physical_stage_b_updates=b['completed_steps'])
    before = perf_counter()
    reference = c.put(home/'complete.json', result)
    closeout = c.put(home/'closeout.json', dict(passed=True, complete=reference,
        identity_sha256=identity, source_checked_after_training=True,
        completion_write_and_readback_seconds=perf_counter()-before,
        total_seconds_at_closeout_record=perf_counter()-started,
        complete_seconds_excludes_its_own_write=True, tensor_readbacks=serialization_stats))
    clock.guard()
    return dict(result, complete_ref=reference, closeout_ref=closeout)
