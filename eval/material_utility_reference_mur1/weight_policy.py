"""MUR1 deterministic, bounded parent weights on an immutable native LP risk.

No readers, model fitting or validation/H access.  All scores are evaluated by
the same already-frozen S4 in the supplied training coordinate.  Original
members are joined by the authenticated bridge, never by row-order guesses.
"""
from __future__ import annotations

from collections import defaultdict
import hashlib
import json
import numpy as np
import torch
import torch.nn.functional as F

try:
    from .source_parent_bridge import scope_spec
except ImportError:
    from source_parent_bridge import scope_spec

VERSION = 'MUR1-bounded-parent-policy-v1'
KAPPA = .5
STD_THRESHOLD = 1e-12
PERMUTATION_SEED = 2026103102


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MUR1 weight policy: ' + str(message))


def _data(scope, data, teacher=None):
    spec = scope_spec(scope)
    x, y, mass = data['x'], data['y'], data['mass']
    require(x.is_cuda and x.dtype == torch.float64 and x.shape == (spec['lp_rows'], 167)
            and y.device == x.device and y.dtype == torch.long and y.shape == (len(x),)
            and mass.device == x.device and mass.dtype == torch.float64 and mass.shape == y.shape
            and bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all()) and bool((mass > 0).all())
            and bool(((y >= 0) & (y < 6)).all()), 'finite original CUDA64 LP x/y/mass')
    require(len(data['members']) == len(x) and abs(float(mass.sum()) - 1.) < 1e-12
            and float((F.one_hot(y, 6).to(mass.dtype).T @ mass - 1/6).abs().max()) < 1e-12,
            'complete original LP members and mass1/per-class1/6')
    if teacher is not None:
        w, b = teacher['weight'], teacher['bias']
        require(w.device == x.device and b.device == x.device and w.dtype == b.dtype == torch.float64
                and w.shape == (6, 167) and b.shape == (6,)
                and bool(torch.isfinite(w).all()) and bool(torch.isfinite(b).all()), 'frozen S4 CUDA64 parameters')
        for key in ('mu', 'scale'):
            if key in teacher and key in data:
                require(torch.equal(teacher[key], data[key]), 'frozen S4 and LP coordinate ' + key)
    return spec


def _family(kind, family):
    require(kind in ('P', 'G'), 'own P/G material kind')
    names = {'P_utility': 'utility', 'G_utility': 'utility', 'utility': 'utility',
             'P_real_post_difficulty': 'difficulty', 'real_post_difficulty': 'difficulty',
             'difficulty': 'difficulty', 'D': 'difficulty'}
    require(family in names, 'registered utility/difficulty family')
    require(not (str(family).startswith('P_') and kind != 'P')
            and not (str(family).startswith('G_') and kind != 'G')
            and not (names[family] == 'difficulty' and kind != 'P'), 'same registered family/material combination')
    return names[family]


def _parent_indices(scope, data, bridge, kind, spec):
    rows = bridge.to_dict('records') if hasattr(bridge, 'to_dict') else list(bridge)
    require(len(rows) == spec['parents'] and len({row['pre_visit_token'] for row in rows}) == len(rows),
            'complete authenticated source-parent bridge')
    n = spec['parents']; mapping = {}
    for i, member in enumerate(data['members'][2*n:10*n]):
        parent = str(member.get('parent_token', member.get('visit_token')))
        view = member.get('view')
        require(view is not None and int(view) == view and int(view) in range(8), 'original native zero-based view')
        key = (parent, int(view));require(key not in mapping, 'unique original native parent/view')
        mapping[key] = 2*n+i
    result = []
    for row in rows:
        require(row['scope_id'] == scope['id'] and row['source_deployment'] in scope['sources']
                and row['content_id'] in scope['train_contents'], 'bridge scope and allowed source cohort')
        post = int(row['post_row_index'])
        require(0 <= post < n, 'bridge X row index')
        member = data['members'][post]
        require(str(member.get('parent_token', member.get('visit_token'))) == row['post_visit_token']
                and int(data['y'][post]) == int(row['class_id']), 'bridge exact original X parent/label')
        index = [mapping.get((row['pre_visit_token'], view)) for view in range(8)]
        require(all(value is not None for value in index), 'bridge exact original LP M8 identity coverage')
        for value in index:
            m = data['members'][value]
            require(int(data['y'][value]) == int(row['class_id']) and m['content_id'] == row['content_id']
                    and m.get('source_deployment', m.get('protocol')) == row['source_deployment'], 'same native parent lineage')
        result.append(dict(row, native_lp_rows=index))
    all_rows = [value for row in result for value in row['native_lp_rows']]
    require(len(all_rows) == len(set(all_rows)) == 8*n and set(all_rows) == set(range(2*n, 10*n))
            and {int(row['post_row_index']) for row in result} == set(range(n)), 'full LP-native/X parent bijections')
    return result


def _cells(rows):
    cells = defaultdict(list)
    for i, row in enumerate(rows):
        cells[(int(row['class_id']), str(row['source_deployment']))].append(i)
    return cells


def _weighted_copy(data, mass):
    value = dict(data, mass=mass)
    # A changed risk cannot retain an old checkpoint's certified fingerprint.
    for name in ('training_fingerprint', 'native_t_fingerprint', 'fingerprint', 'mathematical_context', 'context'):
        value.pop(name, None)
    return value


def content_cycle(scope_id, class_id, source_deployment, contents, seed=PERMUTATION_SEED):
    """Exact manifest seed derivation; no tensor/data-package operations."""
    require(seed == PERMUTATION_SEED and isinstance(scope_id, str)
            and isinstance(source_deployment, str) and not isinstance(class_id, bool)
            and int(class_id) == class_id and int(class_id) in range(6),
            'registered content-cycle seed and metadata identity')
    contents = sorted(contents)
    require(len(contents) == len(set(contents)) and len(contents) > 1
            and all(isinstance(value, str) for value in contents), 'unique whole-content permutation support')
    canonical = json.dumps([seed, scope_id, int(class_id), source_deployment],
                           ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    derived = int(hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:16], 16)
    order = list(np.random.default_rng(derived).permutation(contents))
    return {value: order[(j+1) % len(order)] for j, value in enumerate(order)}, derived


def _quality(scope, original, changed, rows, multipliers, spec):
    n = spec['parents'];base, mass = original['mass'], changed['mass']
    require(changed['x'] is original['x'] and changed['y'] is original['y']
            and changed['members'] is original['members'], 'original feature/label/member objects retained')
    require(torch.equal(base[:2*n], mass[:2*n]) and torch.equal(base[10*n:], mass[10*n:]),
            'original X/A/T mass unchanged bitwise')
    ratio = mass[2*n:10*n]/base[2*n:10*n]
    require(float(ratio.min()) >= .5-1e-12 and float(ratio.max()) <= 1.5+1e-12, 'final normalized mass-ratio bounds')
    errors = []
    for cell, ids in _cells(rows).items():
        index = [value for i in ids for value in rows[i]['native_lp_rows']]
        error = abs(float(mass[index].sum()-base[index].sum()));errors.append(error)
        require(error < 1e-12, 'original generated class x source quality')
    require(abs(float(mass.sum())-1.) < 1e-12
            and float((F.one_hot(original['y'], 6).to(mass.dtype).T @ mass-1/6).abs().max()) < 1e-12
            and abs(float(mass[2*n:10*n].sum())-1/30) < 1e-12, 'total/class/full-six generated mass unchanged')
    for i, row in enumerate(rows):
        require(float((mass[row['native_lp_rows']]/base[row['native_lp_rows']]-multipliers[i]).abs().max()) < 1e-12,
                'all eight views receive the same parent multiplier')
    return dict(passed=True, total_mass=float(mass.sum()), generated_mass=float(mass[2*n:10*n].sum()),
                min_ratio=float(ratio.min()), max_ratio=float(ratio.max()),
                max_cell_mass_error=max(errors or [0.]), X_A_T_mass_bitwise_unchanged=True,
                vectors_labels_members_unchanged=True)


@torch.no_grad()
def build(scope, lp_data, bridge, teacher, kind='P', family='P_utility', psi=0):
    require(psi in (-1, 0, 1) and not isinstance(psi, bool), 'three pre-registered policy directions')
    spec = _data(scope, lp_data, teacher);family_kind = _family(kind, family)
    rows = _parent_indices(scope, lp_data, bridge, kind, spec)
    x, y, mass = lp_data['x'], lp_data['y'], lp_data['mass'];n = spec['parents']
    source_loss = F.cross_entropy(x[:n] @ teacher['weight'].T + teacher['bias'], y[:n], reduction='none')
    generated_loss = F.cross_entropy(x[2*n:10*n] @ teacher['weight'].T + teacher['bias'], y[2*n:10*n], reduction='none')
    weights = torch.ones(n, device=x.device, dtype=torch.float64)
    scores = torch.empty_like(weights);parent_mass = torch.empty_like(weights)
    for i, row in enumerate(rows):
        indices = row['native_lp_rows'];post = int(row['post_row_index'])
        scores[i] = source_loss[post] if family_kind == 'difficulty' else generated_loss[[j-2*n for j in indices]].mean()-source_loss[post]
        parent_mass[i] = mass[indices].sum()
    require(bool(torch.isfinite(scores).all()) and bool((parent_mass > 0).all()), 'finite reference scores and original parent mass')
    scaled = torch.zeros_like(scores);u = torch.zeros_like(scores);cells = []
    for (label, deployment), ids in sorted(_cells(rows).items()):
        index = torch.tensor(ids, device=x.device, dtype=torch.long);q = parent_mass[index];pi = q/q.sum()
        mean = (pi*scores[index]).sum();std = torch.sqrt((pi*(scores[index]-mean).square()).sum())
        z = torch.zeros_like(q) if float(std) < STD_THRESHOLD else (scores[index]-mean)/std
        value = torch.tanh(float(psi)*z);center = (pi*value).sum()
        w = 1.+KAPPA*(value-center)/(1.+center.abs())
        require(abs(float((pi*w).sum())-1.) < 1e-12, 'parent-quality normalized multiplier mean1')
        scaled[index], u[index], weights[index] = z, value, w
        cells.append(dict(class_id=label, source_deployment=deployment, parents=len(ids),
            original_generated_mass=float(q.sum()), score_mean=float(mean), score_std=float(std),
            constant_score=bool(float(std)<STD_THRESHOLD), u_mean=float(center),
            weighted_multiplier_mean=float((pi*w).sum()),
            ESS_before=float(q.sum().square()/q.square().sum()),
            ESS_after=float((q*w).sum().square()/(q*w).square().sum())))
    new_mass = mass if psi == 0 else mass.clone()
    if psi != 0:
        for i, row in enumerate(rows):new_mass[row['native_lp_rows']] = mass[row['native_lp_rows']]*weights[i]
    changed = lp_data if psi == 0 else _weighted_copy(lp_data, new_mass)
    quality = _quality(scope, lp_data, changed, rows, weights, spec)
    parent_rows = [dict(row, raw_score=float(scores[i]), standardized_score=float(scaled[i]),
                        u=float(u[i]), multiplier=float(weights[i]), original_parent_mass=float(parent_mass[i]))
                   for i, row in enumerate(rows)]
    return changed, dict(passed=True, version=VERSION, scope_id=scope['id'], kind=kind, family=family,
        psi=int(psi), kappa_w=KAPPA, std_threshold=STD_THRESHOLD,
        parent_count=n, views_per_parent=8, original_rows=len(x), uniform_exact_alias=psi==0,
        parent_rows=parent_rows, cells=cells, quality=quality, scores_use_same_parent_source_post=True,
        score_units='natural-log cross entropy / nats', score_is_oof=False,
        teacher='same-scope frozen pure-post S4', real_input_reads=0, query_reads=0, new_training=0)


@torch.no_grad()
def permute(scope, lp_data, weighted_data, bridge, detail=None, seed=PERMUTATION_SEED):
    require(seed == PERMUTATION_SEED, 'fixed non-selected permutation seed')
    spec = _data(scope, lp_data);_data(scope, weighted_data)
    require(weighted_data['x'] is lp_data['x'] and weighted_data['y'] is lp_data['y'], 'permutation changes weights only')
    rows = _parent_indices(scope, lp_data, bridge, 'P', spec);base = lp_data['mass'];current = weighted_data['mass']
    old = torch.empty(spec['parents'], device=base.device, dtype=torch.float64)
    parent_mass = torch.empty_like(old)
    for i, row in enumerate(rows):
        ratio = current[row['native_lp_rows']]/base[row['native_lp_rows']]
        require(float((ratio-ratio[0]).abs().max()) < 1e-12, 'input whole-parent M8 multipliers')
        old[i] = ratio[0];parent_mass[i] = base[row['native_lp_rows']].sum()
    multipliers = torch.empty_like(old);donors = {}
    for (label, deployment), ids in sorted(_cells(rows).items()):
        q = parent_mass[ids]
        require(float((q/q[0]-1.).abs().max()) < 1e-12, 'same original parent mass before multiplier permutation')
        contents = sorted({rows[i]['content_id'] for i in ids})
        require(len(contents) == spec['contents_per_class'] and len(contents) > 1, 'complete nonself content cycle')
        next_content, _ = content_cycle(scope['id'], label, deployment, contents, seed)
        lookup = {(rows[i]['content_id'], int(rows[i]['repetition'])):i for i in ids}
        require(len(lookup) == len(ids), 'unique content/repetition identities')
        for i in ids:
            donor = lookup[(next_content[rows[i]['content_id']], int(rows[i]['repetition']))]
            require(donor != i and rows[donor]['content_id'] != rows[i]['content_id'], 'nonself cross-content donor')
            multipliers[i] = old[donor];donors[i] = donor
        require(torch.equal(torch.sort(old[ids]).values, torch.sort(multipliers[ids]).values), 'exact selected multiplier multiset')
    mass = base.clone()
    for i, row in enumerate(rows):mass[row['native_lp_rows']] = base[row['native_lp_rows']]*multipliers[i]
    # An all-one selected policy is algebraically P01, so preserve its bytes.
    alias = bool(torch.equal(old, torch.ones_like(old)))
    changed = lp_data if alias else _weighted_copy(lp_data, mass)
    quality = _quality(scope, lp_data, changed, rows, multipliers, spec)
    parent_rows = [dict(row, multiplier=float(multipliers[i]),
                       donor_pre_visit_token=rows[donors[i]]['pre_visit_token'],
                       donor_content_id=rows[donors[i]]['content_id']) for i,row in enumerate(rows)]
    return changed, dict(passed=True, version=VERSION, scope_id=scope['id'], family='permuted_P_utility',
        seed=seed, parent_rows=parent_rows, parent_count=spec['parents'], views_per_parent=8,
        quality=quality, uniform_exact_alias=alias, selected_psi=None if detail is None else detail['psi'],
        multiplier_multiset_preserved=True, nonself_content_donors=True,
        repetitions_aligned=True, new_policy_selection=False, new_training=0, query_reads=0,
        seed_derivation='int(sha256(canonical_json([seed,scope_id,class_id,source_deployment])).hexdigest()[:16],16)')
