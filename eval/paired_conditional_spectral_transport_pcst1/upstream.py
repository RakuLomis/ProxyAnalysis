"""PCST1's content-disjoint M64 panel with a forecast-before-truth barrier."""
from collections import defaultdict
from dataclasses import dataclass
import time

import torch

from eval.pseudo_target_rotation_ptv1.training_reader import token
from . import common as c, losses, pilot, post_features as pf, spectrum, transport


M = 64
ARMS = ('K00P', 'PCST-P', 'PCST-Perm')
PATHS = ('T', 'S')
VERSION = 'PCST1-C9-hard-M64-v1'
KEYS = ['content_token', 'local_visit']


def _splits(role, source):
    labels = source[source.content_id.isin(role['C_contents'])][['label_id', 'content_id']].drop_duplicates()
    by_label = [sorted(g.content_id.astype(str)) for _, g in labels.groupby('label_id', sort=True)]
    c.require(len(by_label) == 4 and all(len(g) == 3 for g in by_label)
              and set(sum(by_label, [])) == set(role['C_contents']), 'exact four covered businesses')
    mix = [[key for b, keys in enumerate(by_label) for j, key in enumerate(keys)
            if (b + 1 + j) % 4 == k] for k in range(4)]
    for scheme, buckets in (('LOBO', by_label), ('MIX', mix)):
        c.require(sorted(sum(buckets, [])) == sorted(role['C_contents']), 'held content partition')
        for slot, held in enumerate(buckets):
            train = sorted(set(role['C_contents']) - set(held))
            c.require(len(train) == 9 and len(held) == 3, 'exact C9 and held C3')
            yield dict(scheme=scheme, slot=slot, train=train, held=sorted(held))


def _descriptor_record(desc, purpose):
    return c.auth_json(c.ROOT / c.canonical(desc['path']), desc['sha256'], purpose)


def _read_held_post(reader, role, split, before, pre):
    """Only the paired C package's post columns, from the same source as held pre."""
    import pyarrow.dataset as ds

    c.guard()
    reader._scope(role)
    receipt = _descriptor_record(before, 'PCST1 sealed upstream forecast barrier')
    c.require(receipt['passed'] and receipt['role_id'] == role['id']
              and receipt['split'] == split and receipt['draws'] == M
              and receipt['truth_decoded'] is False, 'scope-specific forecast commitment')
    commit = c.bound(receipt, c.ROOT / before['path'].rsplit('/', 1)[0] / 'forecast-identities.json',
                     'same fixed forecast identities before held C post')
    c.require(commit['forecast_before_truth'] and set(commit['forecasts']) == set(PATHS)
              and all(set(commit['forecasts'][path]) == set(ARMS) for path in PATHS),
              'all methods and pathways forecast before opening truth')
    selected = reader._reader._contents(role, 'C-paired', split['held'])
    parts = reader._reader._parts(role, 'C-paired')
    c.require(len(parts) == 1 and set(selected) == set(split['held']), 'closed C3 post capability')
    producer, item = reader._reader._part_policy(role, 'C-paired', parts[0])
    md = c.auth_json(c.ROOT / c.canonical(item['metadata_path']), item['metadata_sha256'],
                     'exact C paired target sidecar after forecast')
    cols = [*KEYS, *(f'post_{column}' for column in pf.ATOMIC)]
    c.require(md['role_id'] == producer['id'] and md['sha256'] == item['sha256']
              and set(cols) <= set(md['columns'])
              and commit['held_pre_source']['path'] == item['path']
              and commit['held_pre_source']['sha256'] == item['sha256'],
              'same authenticated paired atom order and post-only columns')
    native = c.checked(c.ROOT / c.canonical(item['path']), item['sha256'], 'lawful held C post only')
    filt = reader._reader._predicate('C-paired', None, selected)
    frame = ds.dataset(str(native), format='parquet').to_table(columns=cols, filter=filt).to_pandas()
    c.guard()
    c.require(frame[KEYS].equals(pre[KEYS]) and not frame.isna().any().any()
              and len(frame) == commit['held_pre_source']['rows']
              and frame.local_visit.nunique() == 12
              and set(frame.content_token) == {token(key) for key in selected},
              'same paired row order, visit keys and held membership')
    frame.columns = [*KEYS, *pf.ATOMIC]
    c.event(operation='PCST1_held_C_post_after_forecast', path=item['path'], sha256=item['sha256'],
            role_id=role['id'], split=split['scheme'], slot=split['slot'], held_contents=selected,
            numeric=True, purpose='upper-panel-score-only', columns=cols, rows=len(frame),
            barrier=before, same_paired_row_order=True)
    return frame


@dataclass(frozen=True)
class Cloud:
    latent: torch.Tensor
    atoms: torch.Tensor
    access: torch.Tensor
    audit: dict

    def identity(self):
        return {name: {'shape': list(value.shape), 'sha256': pilot._tensor_hash(value)}
                for name, value in [('latent', self.latent), ('hard_atoms', self.atoms), ('Z167', self.access)]}


def _access(atoms, grouped, math):
    summarize = math.modules['gpu_representation'].summarize_views
    return torch.stack([summarize(atoms[:, ix])[0] for ix in grouped.groups])


def _clouds(role, split, prepared, models, frames, math):
    clouds, groups = {}, {}
    codec = math.modules['codec']
    seedkey = role['id'] + '|' + str(split['slot'])
    for path in PATHS:
        frame = frames[path]
        grouped = pf.grouped(frame, codec)
        groups[path] = grouped
        purpose = f"PCST1-full-M64-{split['scheme']}-{path}"
        raw, audit, details = math.kernel.generate(prepared, frame, 'K00P', M, purpose,
                                                   seedkey, guard=c.guard, return_details=True)
        clouds[path] = {'K00P': Cloud(details['latent'], raw, _access(raw, grouped, math), audit)}
        for short in ('P', 'Perm'):
            c.guard()
            model = models[short]
            z, states = transport.sample(model, grouped.encoded, grouped.context,
                                         grouped.parent, M, pf._seed(seedkey, purpose))
            flat, hard_audit = codec.decode(z.reshape(-1, len(pf.ATOMIC)))
            raw = flat.reshape(z.shape)
            occupancy = torch.bincount(states.reshape(-1), minlength=3).to(torch.float64) / states.numel()
            bound_near = ((z - model.lower < 1e-6) | (model.upper - z < 1e-6)).to(torch.float64).mean()
            clouds[path]['PCST-' + short] = Cloud(z, raw, _access(raw, grouped, math),
                dict(hard_audit, state_mass=occupancy.tolist(), near_support_bound=float(bound_near)))
        c.require(all(cloud.atoms.shape == cloud.latent.shape == (M, len(frame), 12)
                      and cloud.access.shape == (len(grouped.keys), M, 167)
                      for cloud in clouds[path].values()), 'all full hard M64 clouds with exact parent sizes')
    return clouds, groups, seedkey


def _crps(draw, truth):
    """Empirical CRPS over M draws, averaged over any number of truth observations."""
    n = len(draw)
    rank = torch.arange(n, dtype=draw.dtype, device=draw.device).reshape(-1, *([1] * (draw.ndim - 1)))
    spread = ((2 * rank - n + 1) * draw.sort(dim=0).values).sum(0) / (n * n)
    return (draw[:, None] - truth[None]).abs().mean((0, 1)) - spread


def _energy(draw, truth):
    def dist(a, b):
        return torch.cdist(a, b, compute_mode='donot_use_mm_for_euclid_dist')
    return dist(draw, truth).mean() - .5 * dist(draw, draw).mean()


def _phase_pairs(phase):
    n = phase.shape[-2]
    if n < 2:
        return None
    return (losses.squared_abs(phase.sum(-2)) - losses.squared_abs(phase).sum(-2)) / (n * (n - 1))


def _post_scales(cb, math, coords):
    grouped = pf.grouped(cb, math.modules['codec'])
    mass = spectrum.hierarchy(grouped.parent, grouped.parent_content)
    raw = spectrum.coordinates(grouped.values, mass.connection_mass)
    access = spectrum.coordinates(_access(grouped.values.unsqueeze(0), grouped, math)[:, 0], mass.visit_mass)
    c.require(coords.scale.shape == raw.scale.shape == (12,) and access.scale.shape == (167,),
              'raw and visit scales use only target C9')
    return raw.scale, access.scale


def _means(rows, fields):
    return {field: sum(row[field] for row in rows if row[field] is not None)
            / sum(row[field] is not None for row in rows)
            if any(row[field] is not None for row in rows) else None for field in fields}


def _members(frame, grouped):
    data = frame.drop_duplicates('local_visit').set_index('local_visit').loc[list(grouped.keys)]
    return data.content_token.astype(str).tolist()


def _score(role, split, clouds, groups, frames, truth, math, coords, scales):
    """Parent-equal conditional scores on T and same-content bag scores on S."""
    codec = math.modules['codec']
    frequencies = spectrum.frequency_bank(coords.mean.device, evaluation=True)
    u, v = spectrum.paired_indices(frequencies.device)
    raw_scale, access_scale = scales
    truth_group = pf.grouped(truth, codec)
    real_contents = _members(truth, truth_group)
    c.require(truth_group.keys == groups['T'].keys and torch.equal(truth_group.parent, groups['T'].parent),
              'paired scoring binds exact target connection order')
    real_phase = spectrum.phase(coords.transform(truth_group.encoded), frequencies)
    real_access = _access(truth_group.values.unsqueeze(0), truth_group, math)[:, 0]
    real = {key: [i for i, item in enumerate(real_contents) if item == key]
            for key in sorted(set(real_contents))}
    c.require(len(real) == 3 and all(len(indices) == 4 for indices in real.values()),
              'three held content bags of four target visits')
    real_bag_phase = torch.stack([real_phase[index].mean(0) for index in truth_group.groups])
    real_parent_moment = [_phase_pairs(real_phase[index]) for index in truth_group.groups]
    pre_phase = spectrum.phase(coords.transform(groups['T'].encoded), frequencies)
    reverse = {token(key): key for key in split['held']}
    rows = []
    for path, arms in clouds.items():
        grouped = groups[path]
        contents = _members(frames[path], grouped)
        if path == 'S':
            roster = frames[path][['content_token', 'protocol', 'local_visit']].drop_duplicates()
            c.require(set(roster.protocol) == set(role['sources'])
                      and len(roster.groupby(['content_token', 'protocol'])) == 6
                      and roster.groupby(['content_token', 'protocol']).size().eq(4).all(),
                      'two source deployments have identical four-visit weight within each held content')
        for arm, cloud in arms.items():
            c.guard()
            encoded_hard = codec.encode(cloud.atoms.reshape(-1, 12)).reshape(cloud.atoms.shape)
            hard_phase = spectrum.phase(coords.transform(encoded_hard), frequencies)
            latent_phase = spectrum.phase(coords.transform(cloud.latent), frequencies)
            by_content = defaultdict(list)
            for i, index in enumerate(grouped.groups):
                c.guard()
                key = contents[i]
                target = [i] if path == 'T' else real[key]
                r_access = real_access[target]
                x_access = cloud.access[i]
                decoded = hard_phase[:, index]
                unrounded = latent_phase[:, index]
                expect = decoded.mean(0)
                predicted_bag = expect.mean(0)
                measure = cloud.atoms[:, index]
                centered = x_access / access_scale
                within = (centered - centered.mean(0)).square().mean(0).sum()
                moments = _phase_pairs(decoded)
                target_moments = [real_parent_moment[j] for j in target if real_parent_moment[j] is not None]
                parent_error = (float((moments.mean(0) - torch.stack(target_moments).mean(0)).square().mean())
                                if moments is not None and target_moments else None)
                result = dict(visit_crps_raw=float(_crps(x_access, r_access).mean()),
                    visit_crps_std=float(_crps(x_access/access_scale, r_access/access_scale).mean()),
                    visit_energy_std=float(_energy(centered, r_access/access_scale)),
                    conditional_cf_mse=None, joint_cf_mse=None, parent_moment_mse=parent_error,
                    physical_crps_raw=None, physical_crps_std=None,
                    hard_vs_latent_cf_mse=float(losses.squared_abs(expect - unrounded.mean(0)).mean()),
                    cf_split_half_mc_mse=float(losses.squared_abs(
                        decoded[:M//2].mean(0)-decoded[M//2:].mean(0)).mean()),
                    within_parent_Z167_trace_std=float(within),
                    zero_up=float(measure[..., 4].eq(0).to(torch.float64).mean()),
                    zero_down=float(measure[..., 5].eq(0).to(torch.float64).mean()))
                if path == 'T':
                    paired_truth = real_phase[index]
                    joint = pre_phase[index][:, u] * (expect[:, v] - paired_truth[:, v])
                    physical = _crps(measure, truth_group.values[index].unsqueeze(0))
                    result.update(conditional_cf_mse=float(losses.squared_abs(expect - paired_truth).mean()),
                        joint_cf_mse=float(losses.squared_abs(joint.mean(0)).mean()),
                        physical_crps_raw=float(physical.mean()),
                        physical_crps_std=float((physical/raw_scale).mean()))
                by_content[key].append((result, predicted_bag, centered.mean(0)))
            for key, entries in sorted(by_content.items()):
                c.require(len(entries) == (4 if path == 'T' else 8), 'parent-equal content scoring')
                visit_scores = [entry[0] for entry in entries]
                metrics = _means(visit_scores, visit_scores[0])
                bag = torch.stack([entry[1] for entry in entries]).mean(0)
                real_avg = real_bag_phase[real[key]].mean(0)
                visit_centers = torch.stack([entry[2] for entry in entries])
                metrics.update(marginal_cf_mse=float(losses.squared_abs(bag - real_avg).mean()),
                    between_parent_Z167_trace_std=float(
                        (visit_centers - visit_centers.mean(0)).square().mean(0).sum()))
                target_z = real_access[real[key]] / access_scale
                target_atoms = [truth_group.values[truth_group.groups[j]] for j in real[key]]
                metrics.update(truth_between_parent_Z167_trace_std=float(
                    (target_z - target_z.mean(0)).square().mean(0).sum()),
                    truth_zero_up=sum(float(a[:, 4].eq(0).to(torch.float64).mean()) for a in target_atoms) / 4,
                    truth_zero_down=sum(float(a[:, 5].eq(0).to(torch.float64).mean()) for a in target_atoms) / 4)
                rows.append(dict(role_id=role['id'], target=role['target'], path=path, arm=arm,
                    scheme=split['scheme'], slot=split['slot'], content=reverse[key], visits=len(entries),
                    target_truth_visits=4, eligible_parent_moment_visits=sum(
                        score['parent_moment_mse'] is not None for score in visit_scores),
                    paired_connections=(path == 'T'), metrics=metrics))
    c.require(len(rows) == 18, 'three held contents x two paths x three methods')
    return rows


def _prepared_for(role, split, reader, source, math, cache, attempt):
    ca, cb = reader.target_atomic(role, contents=split['train'])
    parents, truth = pf.paired(ca, cb, math.modules['codec'])
    frame_t = reader.target_pre(role, split['held'])
    frame_s = source[source.content_id.isin(split['held'])].reset_index(drop=True)
    c.require(set(frame_t.content_token) == {token(key) for key in split['held']}
              and frame_t.local_visit.nunique() == 12 and frame_s.local_visit.nunique() == 24
              and set(ca.content_token) == {token(key) for key in split['train']}
              and ca.local_visit.nunique() == 36, 'separate C9 fit and held T12/S24 parent rosters')
    scope = dict(target=role['target'], contents=split['train'], phase=split['scheme'])
    models, model_record = pilot._models(role, parents, truth, cache, attempt, scope)
    pool = math.modules['residual_pool'].build_kernel(ca, cb, 'P')
    math.legacy.audit_pool_scope(pool, [token(key) for key in split['train']], [token(key) for key in split['held']])
    prepared = math.kernel.prepare(pool, ca, math.modules, guard=c.guard)
    scales = _post_scales(cb, math, models['P'].coordinates)
    return prepared, models, model_record, {'T': frame_t, 'S': frame_s}, scales


def _split(role, split, reader, source, math, cache, attempt, home, identity):
    c.guard()
    started = time.perf_counter()
    prepared, models, model_record, frames, scales = _prepared_for(role, split, reader, source, math, cache, attempt)
    fit_done = time.perf_counter()
    clouds, groups, seedkey = _clouds(role, split, prepared, models, frames, math)
    forecast = {path: {arm: cloud.identity() for arm, cloud in methods.items()}
                for path, methods in clouds.items()}
    part = reader._reader._parts(role, 'C-paired')
    c.require(len(part) == 1, 'exact one forecast held-pre descriptor')
    _, item = reader._reader._part_policy(role, 'C-paired', part[0])
    committed = home / 'forecast-identities.json'
    c.immutable(committed, dict(passed=True, forecast_before_truth=True, role_id=role['id'], split=split,
        scientific_identity=identity, held_pre_source=dict(path=item['path'], sha256=item['sha256'],
            rows=len(frames['T'])), draws=M, forecasts=forecast, seed_key=seedkey,
        generator_cache_key=model_record['cache_key'], K00_pool_sha256=prepared['pool']['input_sha256'],
        train_scales_sha256=pilot._tensor_hash(models['P'].coordinates.mean,
                                             models['P'].coordinates.scale, *scales),
        purpose_policy='PCST1-full-M64-{scheme}-{path}', independent_evaluation_seed=spectrum.EVALUATION_SEED,
        members={p: list(groups[p].keys) for p in PATHS}, forecast_payload_retained=False))
    barrier = home / 'predictions-complete.json'
    c.seal(barrier, [committed], role_id=role['id'], split=split, draws=M, truth_decoded=False,
           scientific_identity=identity)
    before = c.descriptor(barrier)
    generation_done = time.perf_counter()
    truth = _read_held_post(reader, role, split, before, frames['T'])
    rows = _score(role, split, clouds, groups, frames, truth, math, models['P'].coordinates, scales)
    c.require(all(cloud.identity() == forecast[path][arm] for path, methods in clouds.items()
                  for arm, cloud in methods.items()), 'same frozen forecasts after scoring')
    result = home / 'scores.json'
    c.immutable(result, dict(passed=True, role_id=role['id'], split=split, scientific_identity=identity,
        rows=rows, generator=model_record, forecast=before,
        decoded_constraints={p: {a: cloud.audit for a, cloud in methods.items()} for p, methods in clouds.items()},
        timings=dict(fit_s=fit_done - started, generation_commit_s=generation_done - fit_done,
                     truth_and_score_s=time.perf_counter() - generation_done)))
    complete = home / 'complete.json'
    c.seal(complete, [result, barrier, committed], role_id=role['id'], split=split, scored_rows=len(rows),
           scientific_identity=identity, exact_forecast_identity_after_score=True)
    return rows, c.descriptor(complete)


def _resume(homes, role, split, identity):
    for home in homes:
        marker = home / 'complete.json'
        if not c.fs(marker).is_file():
            continue
        receipt = c.verify_receipt(marker)
        c.require(receipt['scientific_identity'] == identity and receipt['role_id'] == role['id']
                  and receipt['split'] == split and receipt['scored_rows'] == 18
                  and receipt['exact_forecast_identity_after_score'], 'same qualified upstream split lineage')
        score = c.bound(receipt, home / 'scores.json', 'reuse qualified hard-M64 upstream score')
        c.require(score['passed'] and score['role_id'] == role['id'] and score['split'] == split
                  and len(score['rows']) == 18, 'resumed upstream score identity and coverage')
        return score['rows'], c.descriptor(marker)
    return None


def _aggregate(rows):
    grouped = defaultdict(list)
    regimes, pathways = defaultdict(dict), defaultdict(dict)
    for row in rows:
        group = (row['scheme'], row['path'], row['arm'])
        grouped[group].append(row['metrics'])
        regime = regimes[(row['role_id'], row['content'], row['path'], row['arm'])]
        pathway = pathways[(row['role_id'], row['content'], row['scheme'], row['arm'])]
        c.require(row['scheme'] not in regime and row['path'] not in pathway, 'no repeated held content')
        regime[row['scheme']] = pathway[row['path']] = row['metrics']

    def contrasts(index, a, b, keyname):
        delta = defaultdict(list)
        for (_, _, key, arm), item in index.items():
            c.require(set(item) == {a, b}, 'content-paired score contrasts')
            hi, lo = item[a], item[b]
            delta[key, arm].append({k: hi[k] - lo[k] if hi[k] is not None and lo[k] is not None else None
                                    for k in hi})
        return [{keyname: g[0], 'arm': g[1], 'rows': len(x), 'metrics': _means(x, x[0])}
                for g, x in sorted(delta.items())]

    return dict(by_regime=[dict(scheme=g[0], path=g[1], arm=g[2], rows=len(x), metrics=_means(x, x[0]))
                           for g, x in sorted(grouped.items())],
                LOBO_minus_MIX=contrasts(regimes, 'LOBO', 'MIX', 'path'),
                S_minus_T=contrasts(pathways, 'S', 'T', 'scheme'))


def run(inventory, roles36, reader, math, cache, attempt, *, progress=None, resume_roots=()):
    """Commit and score all 288 C9 splits, with split-level immutable recovery."""
    authority = c.science_authorized()
    roles = sorted(roles36, key=lambda role: role['id'])
    expected = {role['id']: role for role in inventory['pilot_roles']}
    c.require(authority['full_authorized'] and len(roles) == 36
              and {role['id']: role for role in roles} == expected, 'exact authorized upstream role roster')
    source_files = {f: c.sha(c.CODE / f) for f in ('upstream.py', 'transport.py', 'spectrum.py',
                    'losses.py', 'post_features.py', 'pilot.py', 'legacy_support.py', 'materials.py')}
    identity = c.digest([VERSION, M, source_files, math.certificate['support'],
                         authority['experiment'], sorted(expected)])
    home = attempt / 'upstream'
    marks, all_rows = [], []
    for role in roles:
        c.guard()
        source = reader.source_atomic(role)
        for split in _splits(role, source):
            c.guard()
            key = c.digest([role['id'], split])[:24]
            scope_home = home / 'scopes' / key
            previous = [scope_home, *(root / 'upstream' / 'scopes' / key for root in resume_roots)]
            result = _resume(previous, role, split, identity)
            if result is None:
                result = _split(role, split, reader, source, math, cache, attempt, scope_home, identity)
            rows, seal = result
            all_rows.extend(rows)
            marks.append(seal)
            if progress:
                progress(completed_splits=len(marks), total_splits=288, role_id=role['id'],
                         scheme=split['scheme'], slot=split['slot'])
        if hasattr(reader, 'clear_cache'):
            reader.clear_cache()
    c.require(len(marks) == 288 and len(all_rows) == 5184, 'complete qualified upstream panel')
    summary = home / 'summary.json'
    c.immutable(summary, dict(passed=True, version=VERSION, roles=36, splits=len(marks), rows=len(all_rows),
        finite_draws=M, paired_path='T', anonymous_cross_source_path='S',
        evaluation_frequency_seed=spectrum.EVALUATION_SEED, no_query_or_H_read=True,
        per_split=marks, scientific_identity=identity, retained_forecast_payload=False,
        **_aggregate(all_rows)))
    complete = home / 'complete.json'
    c.seal(complete, [summary, *[c.ROOT / mark['path'] for mark in marks]],
           scientific_identity=identity, roles=36, splits=len(marks), rows=len(all_rows))
    c.verify_receipt(complete)
    return dict(summary=c.descriptor(summary), complete=c.descriptor(complete), roles=36,
                splits=len(marks), rows=len(all_rows))
