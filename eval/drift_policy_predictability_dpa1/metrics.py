"""Prediction aliasing and six-class pooling for DPA1. No payload readers."""
from __future__ import annotations

import numpy as np
import pandas as pd

try:
    from . import common as c
except ImportError:
    import common as c


POLICIES = ('Always-K00', 'Always-K11', 'Gate-K11', 'Gate-PERM')
ORIGINAL = ('K00P', 'K11P', 'K11Pperm')
SOURCE_SHA = '84648912f5b7e0685d4af0fb9cf15a8a8bcbc559cf9dcacf6d8240a65360e85f'
IDENTITY = ['scope_id', 'visit_id', 'content_id', 'protocol', 'true_class', 'is_U']
CELL = ['excluded_deployment', 'query_deployment', 'group']


def reference_statistics():
    """Load the frozen pooling and shared content-cluster math, with no data."""
    return c.load_module('_dpa1_original_statistics', c.PTV_CODE / 'statistics.py', SOURCE_SHA)


def alias_predictions(frame, roles, choices, contents=None):
    """Pick one original endpoint per role and copy its entire matched outcome view.

    The caller owns authorization and the sealed identity projection. A cropped
    feedback view supplies its allowed content sets explicitly.
    """
    registry = {role['id']: role for role in roles}
    c.require(len(registry) == len(roles) and set(choices) == set(registry)
              and all(type(v) is bool for v in choices.values()), 'one Boolean choice for every exact role')
    expected = {sid: set(role['validation_contents']) for sid, role in registry.items()}
    if contents is not None:
        c.require(set(contents) == set(registry) and all(0 < len(v) and set(v) <= expected[k]
                  for k, v in contents.items()), 'explicit whole-content feedback subset')
        expected = {sid: set(v) for sid, v in contents.items()}
    required = {*IDENTITY, 'arm', 'prediction', 'CE', 'Brier', 'correct'}
    c.require(required <= set(frame.columns) and set(frame.scope_id) == set(registry)
              and set(frame.arm) <= {'S', *ORIGINAL}, 'registered sealed endpoint outcome schema')
    base = frame[frame.arm.isin(ORIGINAL)].copy()
    c.require(set(base.scope_id) == set(registry) and not base.duplicated(['scope_id', 'visit_id', 'arm']).any()
              and not base[list(required)].isna().any().any(), 'complete unique matched prediction rows')
    c.require(np.isfinite(base[['CE', 'Brier']].to_numpy()).all()
              and base.true_class.isin(range(6)).all() and base.prediction.isin(range(6)).all()
              and np.array_equal(base.correct.to_numpy(), base.prediction.eq(base.true_class).to_numpy()),
              'finite sealed probability scores and true six-class decisions')
    for sid, part in base.groupby('scope_id', observed=True):
        c.guard()
        role = registry[sid]
        view = part[IDENTITY].drop_duplicates()
        c.require(set(part.arm) == set(ORIGINAL) and set(view.content_id) == expected[sid]
                  and set(view.protocol) == {role['query_deployment']}
                  and view.visit_id.is_unique and view.groupby('content_id', observed=True).size().eq(4).all()
                  and part.groupby('arm', observed=True).size().eq(len(view)).all()
                  and np.array_equal(view.is_U.to_numpy(), view.true_class.isin(role['missing']).to_numpy()),
                  'original three endpoints share exact legal query identities')
    for field in CELL:
        declared = base.scope_id.map({sid: role[field] for sid, role in registry.items()})
        if field in base:
            c.require(np.array_equal(declared, base[field]), 'original cell identity ' + field)
        base[field] = declared
    enabled = base.scope_id.map(choices)
    filters = (base.arm.eq('K00P'), base.arm.eq('K11P'),
               (enabled & base.arm.eq('K11P')) | (~enabled & base.arm.eq('K00P')),
               (enabled & base.arm.eq('K11Pperm')) | (~enabled & base.arm.eq('K00P')))
    result = []
    for policy, keep in zip(POLICIES, filters):
        part = base.loc[keep].copy()
        part['endpoint_arm'] = part.arm
        part['arm'] = policy
        result.append(part)
    return pd.concat(result, ignore_index=True)


def pool(frame, masks, legacy):
    """Average cells only after each cell's complete six-class confusion pool."""
    cells = sorted(set(frame[CELL].itertuples(index=False, name=None)))
    grouped = {(arm, ex, target, mask): part for (arm, ex, target, mask), part in
               frame.groupby(['arm', *CELL], observed=True, sort=False)}
    c.require(set(grouped) == {(arm, *cell) for arm in POLICIES for cell in cells}, 'every arm covers every cell')
    rows = []
    for arm in POLICIES:
        for cell in cells:
            c.guard()
            part = grouped[arm, *cell]
            c.require(set(part.true_class) == set(range(6)) and len(masks[cell[2]]) == 2,
                      'all six true classes present in each pooled cell')
            metrics, _, _ = legacy._cell(part, masks[cell[2]])
            rows.append(dict(arm=arm, **dict(zip(CELL, cell)), **metrics))
    result = pd.DataFrame(rows)
    return result, result.groupby('arm', observed=True)[list(legacy.METRICS)].mean().reset_index()


def inference(frame, masks, legacy, draws=10000):
    """Fixed two-contrast family on the full 18-content evaluation support."""
    cells, point = pool(frame, masks, legacy)
    content_class = frame[['content_id', 'true_class']].drop_duplicates().sort_values('content_id')
    c.require(len(content_class) == 18 and content_class.content_id.is_unique,
              'full content support required for the interval, use descriptive results for strict six')
    keys = sorted(set(frame[CELL].itertuples(index=False, name=None)))
    c.require(len(keys) in (24, 36), '24- or 36-cell fixed retrospective scope')
    cell_idx = {value: i for i, value in enumerate(keys)}
    content_idx = dict(zip(content_class.content_id, range(18)))
    cube = np.zeros((4, len(keys), 18, 6, 6), dtype=np.int64)
    np.add.at(cube, (frame.arm.map(dict(zip(POLICIES, range(4)))).to_numpy(),
                    np.fromiter((cell_idx[v] for v in frame[CELL].itertuples(index=False, name=None)), np.int64),
                    frame.content_id.map(content_idx).to_numpy(), frame.true_class.to_numpy(np.int64),
                    frame.prediction.to_numpy(np.int64)), 1)
    boot = legacy.bootstrap(cube, content_class.true_class.to_numpy(), [masks[k[2]] for k in keys],
                            guard=c.guard, draws=draws, seed=2026110501)
    replay = point.set_index('arm').loc[list(POLICIES), 'F1_U'].to_numpy()
    c.require(np.max(np.abs(boot['point'] - replay)) < 1e-12, 'confusion pooling equals unweighted content replay')
    comparisons = []
    for reference in POLICIES[:2]:
        ref = POLICIES.index(reference)
        distribution = boot['samples'][:, 2] - boot['samples'][:, ref]
        lower, upper = np.quantile(distribution, [.0125, .9875])
        comparisons.append(dict(candidate='Gate-K11', reference=reference, delta_F1_U=replay[2]-replay[ref],
                                lower=float(lower), upper=float(upper), individual_coverage=.975))
    return dict(cells=cells, performance=point, comparisons=comparisons, bootstrap=boot['acceptance'])


def engineering(inventory):
    """Invent prediction values over the registered dimensions for numeric rehearsal."""
    legacy = reference_statistics()
    roles = inventory['roles']
    labels = inventory['inherited_metadata']['cfg']['content_labels']
    masks = {role['group']: role['missing'] for role in roles}
    rng = np.random.default_rng(23119)
    choices = {role['id']: bool(i % 3) for i, role in enumerate(roles)}
    rows = []
    for role in roles:
        sid = role['id']
        deployment = role['query_deployment']
        for content in role['validation_contents']:
            y = int(labels[content])
            for repeat in range(4):
                for arm in ORIGINAL:
                    pred = y if rng.random() < .8 else (y + 1) % 6
                    rows.append(dict(scope_id=sid, visit_id=f'synthetic/{deployment}/{content}/{repeat}',
                        content_id=content, protocol=deployment, true_class=y, is_U=y in role['missing'],
                        arm=arm, prediction=pred, correct=pred == y, CE=.2 if pred == y else 1.2,
                        Brier=.12 if pred == y else .85))
    fake = pd.DataFrame(rows)
    tests = []
    for subset in (roles, [r for r in roles if not r['is_historical_direction']]):
        ids = {r['id'] for r in subset}
        selection = {sid: choices[sid] for sid in ids}
        aliases = alias_predictions(fake[fake.scope_id.isin(ids)], subset, selection)
        result = inference(aliases, masks, legacy)
        tests.append(dict(roles=len(subset), rows=len(aliases), cells=len(result['cells'])//4,
                          bootstrap=result['bootstrap']))
    sample = roles[:1]
    sid = sample[0]['id']
    one = fake[fake.scope_id.eq(sid)]
    back = alias_predictions(one, sample, {sid: False})
    c.require(back[back.arm.str.startswith('Gate')].endpoint_arm.eq('K00P').all(), 'all-fallback alias identity')
    duplicate_rejected = False
    try:
        alias_predictions(pd.concat([one, one.iloc[:1]]), sample, {sid: True})
    except RuntimeError:
        duplicate_rejected = True
    c.require(duplicate_rejected, 'duplicated prediction identity rejected')
    return dict(passed=True, synthetic_only=True, cases=tests, all_fallback_exact=True,
                duplicate_identity_rejected=True, real_outcome_decodes=0)
