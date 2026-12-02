"""Finite parent-epoch training implementation; never a self-starting launcher.

The production reader authenticates member/side access and raw-cache hashes.
This function consumes ONLY its training capability. Validation and outer test
inputs are not requested. It is intentionally sequential: separate workers
must own independent model RNGs before enabling concurrent training.
"""
from __future__ import annotations

from collections import Counter
from io import BytesIO
import os
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_stage1.splits import weights
from . import common as c, field_codec, graphs
from .contract import EXPERT_FIELDS, FIELDS, definition
from .cache_recovery import require_cache_quality
from .full_model import LatentTransport, build_model
from .pipeline import RECIPES, SSL_ARMS, reset_classification_head
from .schedules import PRE_ARMS, stage_a_schedule, stage_b_schedule
from .ssl_views import make_ssl_masks
from .trainer import train_step


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT finite fit: '+why)


def _tensor_schema(value):
    return {group: {name: dict(shape=list(tensor.shape), dtype=str(tensor.dtype))
                    for name, tensor in value[group].items()}
            for group in ('model', 'encoder', 'transport') if isinstance(value.get(group), dict)}


def _save_torch(path, value, *, guard=lambda: None, stats=None):
    started = perf_counter()
    guard()
    value = dict(value, tensor_schema_sha256=c.digest(_tensor_schema(value)))
    for group in _tensor_schema(value):
        _require(all(torch.is_tensor(tensor) and torch.isfinite(tensor).all() for tensor in value[group].values()),
                 'finite tensor payload before serialization')
    payload = BytesIO()
    torch.save(value, payload)
    serialized = perf_counter()
    c.fs(path.parent).mkdir(parents=True, exist_ok=True)
    with c.fs(path).open('xb') as stream:
        stream.write(payload.getvalue())
        stream.flush()
        os.fsync(stream.fileno())
    written = perf_counter()
    guard()
    with c.fs(path).open('rb') as stream:
        restored = torch.load(stream, map_location='cpu', weights_only=True)
    schema = _tensor_schema(value)
    _require(_tensor_schema(restored) == schema and restored['tensor_schema_sha256'] == c.digest(schema),
             'independent tensor schema readback')
    for group in schema:
        _require(set(restored[group]) == set(value[group]), 'exact checkpoint state keys')
        for name, tensor in value[group].items():
            target = restored[group][name]
            _require(torch.isfinite(target).all() and torch.equal(target, tensor.cpu()), 'exact finite tensor readback')
    _require(c.digest({key: val for key, val in restored.items() if key not in schema}) ==
             c.digest({key: val for key, val in value.items() if key not in schema}), 'same checkpoint metadata readback')
    checked = perf_counter()
    reference = dict(path=path.relative_to(c.ROOT).as_posix(), sha256=c.file_hash(path, guard))
    if stats is not None:
        stats.append(dict(path=reference['path'], serialization_seconds=serialized-started,
                          write_fsync_seconds=written-serialized, independent_readback_seconds=checked-written,
                          hash_seconds=perf_counter()-checked, total_seconds=perf_counter()-started,
                          tensor_schema_sha256=value['tensor_schema_sha256']))
    return reference


def _lock_sources(home, guard):
    """Freeze actual source bytes BEFORE constructing/updating a model."""
    source_paths = sorted(Path(__file__).parent.glob('*.py'))
    source_paths += [c.UPSTREAM/name for name in ('models/FieldEmbedding.py', 'models/ProtocolTreeGAttention_le.py',
        'models/SparseProtocolTreeGAttention.py', 'utils/pyg_batch_utils.py')]
    files = []
    for path in source_paths:
        guard()
        relative = path.relative_to(c.ROOT)
        target = home/'source-snapshot'/relative
        c.fs(target.parent).mkdir(parents=True, exist_ok=True)
        raw = c.fs(path).read_bytes()
        with c.fs(target).open('xb') as stream:
            stream.write(raw)
        live, archived = c.desc(path), c.desc(target)
        _require(live['sha256'] == archived['sha256'], 'same frozen source bytes')
        files.append(dict(live=live, archived=archived))
    semantic = dict(upstream_revision=c.REVISION, files=[row['live'] for row in files],
                    runtime=dict(torch=torch.__version__, cuda=torch.version.cuda,
                                 pandas=pandas.__version__, pyarrow=pyarrow.__version__))
    manifest = dict(passed=True, frozen_before_training=True, semantic=semantic, files=files,
                    source_sha256=c.digest(semantic))
    return manifest, c.put(home/'source-manifest.json', manifest)


def _lock_raw_caches(reader, guard):
    """Only current training sides; compare cached memory to sealed raw JSON."""
    refs = {}
    sides = ('post', 'pre') if reader.arm in PRE_ARMS else ('post',)
    for row in reader.train:
        for side in sides:
            guard()
            sid = row['session_id']
            folder = c.OUT/'cache'/sid/side
            complete_ref = c.desc(folder/'complete.json')
            saved = c.read(c.ROOT/complete_ref['path'], complete_ref['sha256'])
            summary_ref, selected_ref = saved['files']['summary'], saved['files']['selected']
            for member in (summary_ref, selected_ref):
                _require(c.file_hash(c.ROOT/member['path'], guard) == member['sha256'], 'authenticated raw cache file')
            summary = c.read(c.ROOT/summary_ref['path'], summary_ref['sha256'])
            require_cache_quality(saved, summary)
            _require(saved['session_id'] == sid and saved['side'] == side and
                     saved['window'] == [row['start_ns'], row['end_ns']], 'current role training cache identity')
            selected = c.read(c.ROOT/selected_ref['path'], selected_ref['sha256'])
            _require(c.digest(reader.get(row, side)) == c.digest(selected), 'memory package equals certified input bytes')
            refs[f'{sid}.{side}.complete'] = complete_ref
            refs[f'{sid}.{side}.summary'] = summary_ref
            refs[f'{sid}.{side}.selected'] = selected_ref
    return refs


def _assert_sources_unchanged(manifest, guard):
    for row in manifest['files']:
        guard()
        for member in (row['live'], row['archived']):
            _require(c.file_hash(c.ROOT/member['path'], guard) == member['sha256'], 'source changed during fit')


def _state(module, *, exclude_head=False):
    return {name: value.detach().cpu().clone() for name, value in module.state_dict().items()
            if not exclude_head or not name.startswith('aggregator.')}


def _views(reader, indices, codec, phase, step, seed):
    sides = ('pre', 'post') if phase == 'A' and reader.arm in PRE_ARMS else ('post',)
    raw = {side: reader.batch(indices, side, codec) for side in sides}
    if phase == 'B':
        view, ci, cv = raw['post']
        return [dict(field_values=view['field_values'], presence=view['presence'])], [ci], [cv]
    order = ('pre', 'pre', 'post', 'post') if reader.arm == 'Full-BothSSL' else (
        ('pre', 'post', 'pre', 'post') if reader.arm in ('Full-P', 'Full-G') else ('post',)*4)
    result, connections, parents = [], [], []
    for number, side in enumerate(order):
        view, ci, cv = raw[side]
        mask = make_ssl_masks(view['observed'], FIELDS, EXPERT_FIELDS,
                              seed=seed+300000, view_id=f'A-step{step}-view{number}')
        flat = {name: mask['field_mask'][:, j] for j, name in enumerate(FIELDS)}
        result.append(dict(field_values=view['field_values'], presence=view['presence'], ssl_mask=flat))
        connections.append(ci)
        parents.append(cv)
    return result, connections, parents


def fit_pipeline(reader, recipe, seed, *, phase_a_epochs=100, phase_b_epochs=None,
                 engineering_override=False, step_limits=None, microbatch=1024,
                 execution='two_pass', home=None):
    """Fit legal training members and seal post-only snapshots, without scoring.

    Production: A=100 epochs for SSL arms; B snapshots 20/50/100, or selected
    subset thereof. SUP/FieldMLP use 40/100/200. Engineering truncation requires
    ``engineering_override=True`` and is marked nonproduction everywhere.
    A step limit may stop mid-epoch; such output is never a production endpoint.
    """
    _require(torch.cuda.is_available(), 'CUDA required')
    _require(recipe in RECIPES and type(seed) is int, 'finite registered recipe and seed')
    _require(type(engineering_override) is bool and execution in ('retain', 'two_pass'), 'explicit execution policy')
    arm = reader.arm
    ssl = arm in SSL_ARMS
    allowed = (20, 50, 100) if ssl else (40, 100, 200)
    points = tuple(allowed if phase_b_epochs is None else
                   [phase_b_epochs] if type(phase_b_epochs) is int else phase_b_epochs)
    _require(points and all(type(x) is int and x > 0 for x in points) and tuple(sorted(set(points))) == points,
             'positive increasing unique snapshot epochs')
    _require(type(phase_a_epochs) is int and phase_a_epochs > 0, 'positive Stage A epoch count')
    limits = {} if step_limits is None else dict(step_limits)
    _require(set(limits) <= {'A', 'B'} and all(type(x) is int and x > 0 for x in limits.values()),
             'optional positive engineering step limits')
    if not engineering_override:
        _require((not ssl or phase_a_epochs == 100) and set(points) <= set(allowed) and not limits,
                 'production schedule cannot be silently shortened')
    devices = list(range(torch.cuda.device_count()))
    with torch.random.fork_rng(devices=devices):
        return _fit(reader, recipe, seed, ssl, phase_a_epochs, points,
                    engineering_override, limits, microbatch, execution, home)


def _fit(reader, recipe, seed, ssl, phase_a_epochs, points, engineering, limits, microbatch, execution, home):
    started, clock = perf_counter(), reader.clock
    clock.guard()
    if home is None:
        inner = 'final' if reader.inner_repeat is None else 'i'+str(reader.inner_repeat)
        home = c.OUT/'fits'/reader.scope['id']/inner/reader.arm/recipe['id']/f's{seed}-{uuid4().hex[:8]}'
    home = Path(home).absolute()
    _require(home.is_relative_to(c.OUT), 'new own training namespace')
    c.fs(home).mkdir(parents=True, exist_ok=False)
    source_manifest, source_ref = _lock_sources(home, clock.guard)
    codec = reader.prepare_raw(require_pre=reader.arm in PRE_ARMS)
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
    raw_cache_refs = _lock_raw_caches(reader, clock.guard)
    graph_info = graphs.build_graphs()
    graph_definition = {name: {key: val.tolist() if torch.is_tensor(val) else val for key, val in graph.items()}
                        for name, graph in graph_info.items()}
    identity_context = dict(scope_id=reader.scope['id'], inner_repeat=reader.inner_repeat, arm=reader.arm,
        train_ids=ids, recipe=recipe, seed=seed, phase_a_epochs=phase_a_epochs if ssl else 0,
        phase_b_epochs=list(points), step_limits=limits, engineering_override=engineering,
        microbatch=microbatch, execution=execution, schema_sha256=c.digest(definition()),
        source_sha256=source_manifest['source_sha256'], raw_cache_refs=raw_cache_refs,
        codec_sha256=c.digest(codec), graph_sha256=c.digest(graph_definition))
    identity_sha256 = c.digest(identity_context)
    identity_ref = c.put(home/'identity-context.json', dict(identity_context=identity_context,
                         identity_sha256=identity_sha256, source_manifest=source_ref, locked_before_training=True))
    torch.manual_seed(seed)
    model = build_model(cfg, vocab, graph_info, len(classes),
                        architecture='field_mlp' if reader.arm == 'FieldMLP-SUP' else 'full')
    torch.manual_seed(seed+200000)
    transport = LatentTransport().to(device) if ssl else None
    records, snapshots, pretraining = [], {}, None
    serialization_stats = []
    elapsed = dict(prepare_and_build=perf_counter()-started)

    def run_stage(phase, epochs, optimizer, checkpoints):
        schedule = (stage_a_schedule if phase == 'A' else stage_b_schedule)(
            rows, seed+(400000 if phase == 'A' else 410000), epochs)
        batches_per_epoch = sum(entry['epoch'] == 0 for entry in schedule)
        count = 0
        epoch_members, epoch_mass = [], 0.
        last_audit = None
        for index, batch in enumerate(schedule):
            clock.guard()
            if phase in limits and count >= limits[phase]:
                break
            indices = batch['indices']
            selected = torch.tensor(indices, device=device, dtype=torch.long)
            views, ci, cv = _views(reader, indices, codec, phase, count, seed)
            factor = batch['mass_multiplier']
            donor = torch.tensor(batch['donor_index'], device=device, dtype=torch.long) if (
                phase == 'A' and reader.arm == 'Full-G') else None
            result = train_step(model, transport, views, ci, cv, len(indices),
                url_codes[selected], ssl_mass[selected]*factor, y[selected], ce_mass[selected]*factor,
                reader.arm, optimizer, microbatch=microbatch, phase=phase, execution=execution,
                donor_index=donor, clip_norm=5., guard=clock.guard)
            count += 1
            epoch_members.extend(indices)
            epoch_mass += float((ssl_mass if phase == 'A' else ce_mass)[selected].sum().item())
            last_audit = result['audit']
            finished = batch['batch']+1 == batches_per_epoch
            if finished:
                _require(Counter(epoch_members) == Counter(range(len(rows))), 'one complete exposure per parent epoch')
                _require(abs(epoch_mass-1.) < 1e-5, 'complete epoch original visit quality totals one')
                epoch_members, epoch_mass = [], 0.
                epoch = batch['epoch']+1
                if phase == 'B' and epoch in checkpoints:
                    save_snapshot(epoch, count, partial=False)
            clock.progress('PTT-finite-fit', scope=reader.scope['id'], inner_repeat=reader.inner_repeat,
                arm=reader.arm, recipe=recipe['id'], seed=seed, phase=phase,
                engineering_override=engineering, epoch=batch['epoch']+1,
                completed_phase_steps=count, planned_phase_steps=len(schedule),
                loss=result['loss'], output=home.relative_to(c.ROOT).as_posix())
        complete = count == len(schedule)
        summary = dict(phase=phase, completed_steps=count, planned_steps=len(schedule),
                       planned_epochs=epochs, complete_epochs=count//batches_per_epoch,
                       partial_epoch=bool(count % batches_per_epoch), complete=complete,
                       last_step=last_audit)
        records.append(summary)
        return summary

    def save_snapshot(epoch, completed_steps, *, partial):
        key = str(epoch) if not partial else 'engineering-partial'
        payload = dict(schema='PTT-post-only-snapshot-v1', model=_state(model), codec=codec,
                       classes=classes, arm=reader.arm, seed=seed, epoch=epoch,
                       identity_context=identity_context, identity_sha256=identity_sha256,
                       completed_stage_b_steps=completed_steps, pure_post_inference=True,
                       engineering_override=engineering, partial_epoch=partial,
                       contains_pre_values=False, contains_transport=False)
        snapshots[key] = _save_torch(home/'snapshots'/(key+'.pt'), payload, guard=clock.guard, stats=serialization_stats)

    if ssl:
        model.aggregator.requires_grad_(False)
        optimizer = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad] + list(transport.parameters()),
                                     lr=recipe['lr_a'], weight_decay=recipe['weight_decay'])
        torch.manual_seed(seed+600000)
        before = perf_counter()
        a = run_stage('A', phase_a_epochs, optimizer, ())
        elapsed['stage_a'] = perf_counter()-before
        pretraining = _save_torch(home/'pretraining.pt', dict(schema='PTT-training-asset-v1',
            encoder=_state(model, exclude_head=True), transport=_state(transport), codec=codec,
            training_sides=['pre', 'post'] if reader.arm in PRE_ARMS else ['post'],
            train_ids=ids, recipe=recipe, seed=seed, stage=a,
            identity_context=identity_context, identity_sha256=identity_sha256,
            engineering_override=engineering, reusable_for_production=not engineering and a['complete']),
            guard=clock.guard, stats=serialization_stats)
        del optimizer
    reset = reset_classification_head(model, seed+500000)
    optimizer = torch.optim.AdamW(model.parameters(), lr=recipe['lr_b'], weight_decay=recipe['weight_decay'])
    torch.manual_seed(seed+610000)
    before = perf_counter()
    b = run_stage('B', max(points), optimizer, points)
    elapsed['stage_b'] = perf_counter()-before
    if not b['complete']:
        _require(engineering, 'partial production trajectory cannot be accepted')
        save_snapshot(b['complete_epochs'], b['completed_steps'], partial=True)
    complete = all(row['complete'] for row in records)
    production = complete and not engineering
    _require(not production or set(snapshots) == set(map(str, points)), 'all selected production snapshots sealed')
    closing_started = perf_counter()
    _assert_sources_unchanged(source_manifest, clock.guard)
    elapsed['serialization_and_readback'] = sum(row['total_seconds'] for row in serialization_stats)
    elapsed['final_source_check'] = perf_counter()-closing_started
    result = dict(passed=True, scope_id=reader.scope['id'], inner_repeat=reader.inner_repeat,
        arm=reader.arm, seed=seed, recipe=recipe, train_ids=ids, classes=classes,
        codec=codec_ref, model_config=c.desc(cfg), vocabulary=c.desc(vocab),
        identity_context=identity_context, identity_sha256=identity_sha256, identity_record=identity_ref,
        source_manifest=source_ref, tensor_readbacks=serialization_stats,
        stages=records, pretraining_asset=pretraining, snapshots=snapshots, head_reset=reset,
        production_complete=production, engineering_override=engineering,
        requested_stage_b_epochs=list(points), validation_reads=0, outer_test_reads=0,
        validation_pre_reads=0, outer_test_pre_reads=0, timings=elapsed,
        seconds=perf_counter()-started, home=home.relative_to(c.ROOT).as_posix())
    completion_started = perf_counter()
    reference = c.put(home/'complete.json', result)
    closeout = c.put(home/'closeout.json', dict(passed=True, complete=reference,
        identity_sha256=identity_sha256, source_checked_after_training=True,
        completion_write_and_readback_seconds=perf_counter()-completion_started,
        total_seconds_at_closeout_record=perf_counter()-started,
        complete_seconds_excludes_its_own_write=True, tensor_readbacks=serialization_stats))
    clock.guard()
    return dict(result, complete_ref=reference, closeout_ref=closeout)
