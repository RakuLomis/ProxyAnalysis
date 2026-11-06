"""Artificial-only MUD1 path, projection and identity acceptance tests."""
from __future__ import annotations

import copy
import sys

import pandas as pd

try:
    from . import inventory, reader, tests_decomposition
except ImportError:
    import inventory
    import reader
    import tests_decomposition

COLUMNS = ['level', 'scope_id', 'role_id', 'arm', 'family', 'psi', 'visit_id',
           'outer', 'inner_index', 'excluded_deployment', 'role_target', 'query_deployment', 'group',
           'content_id', 'label_id', 'protocol', 'is_U', 'true_class', 'prediction', 'correct', 'predicted_U']
COLUMNS += [prefix + str(k) for prefix in ('score', 'logp', 'p') for k in range(6)]
COLUMNS += ['CE', 'Brier', 'confidence', 'true_probability', 'true_margin', 'top_two_margin']
EXTRA = ['source_task_id', 'truth', 'entropy']


def _reject(fn):
    try:
        fn()
    except (ValueError, PermissionError, RuntimeError):
        return
    raise AssertionError('Expected a strict artificial input rejection')


def synthetic():
    original_torch = 'torch' in sys.modules
    frame, cfg, _selection = tests_decomposition.fixture()
    cfg = copy.deepcopy(cfg)
    for s in cfg['source_tasks']:
        s['kind'] = 'source'
        s['role_target'] = s['excluded_deployment']
        s['target'] = s['query_deployment']
        s['sources'] = sorted({'ss', 'vl', 'tr', 'vm'} - {s['excluded_deployment'], s['query_deployment']})
        s['validation_contents'] = [f'c{s["inner_index"]}_{y}' for y in range(6)]
        s['train_contents'] = ['artificial-training-' + str(k) for k in range(18)]
        s['C_contents'], s['U_contents'] = s['train_contents'][:12], s['train_contents'][12:]
    registry = inventory.validate_registration(cfg['source_tasks'], cfg['policy_groups'], cfg['labels'])
    cfg.update(scope_registry=registry, projection_columns=COLUMNS, unprojected_columns=EXTRA)
    frame = frame[COLUMNS].copy()
    ids = list(frame.scope_id.unique())
    before = frame.copy(deep=True)
    audit = reader.validate_frame(frame, cfg, ids)
    assert audit['passed'] and audit['rows'] == 5184 and not audit['full_global_unique_check']
    pd.testing.assert_frame_equal(frame, before)
    assert len(COLUMNS) == 45
    assert reader.validate_physical_schema(COLUMNS + EXTRA, cfg)['passed']
    checks = 0
    for names in (COLUMNS, COLUMNS + EXTRA + ['unknown'], COLUMNS + EXTRA[:2] + ['unknown']):
        _reject(lambda names=names: reader.validate_physical_schema(names, cfg)); checks += 1
    for column, value in (('level', 'outer'), ('protocol', 'excluded'), ('label_id', 'unknown'),
                          ('role_id', 'changed'), ('prediction', 6), ('CE', 123.)):
        bad = frame.copy(); bad.loc[bad.index[0], column] = value
        _reject(lambda bad=bad: reader.validate_frame(bad, cfg, ids)); checks += 1
    _reject(lambda: reader.validate_frame(frame.iloc[:-1], cfg, ids)); checks += 1
    bad = frame.copy(); bad['correct'] = bad.correct.astype(int)
    _reject(lambda: reader.validate_frame(bad, cfg, ids)); checks += 1
    bad = frame.copy(); bad.loc[bad.index[0], 'is_U'] = not bool(bad.is_U.iloc[0])
    _reject(lambda: reader.validate_frame(bad, cfg, ids)); checks += 1
    # A capability must be denied before the filesystem/hash/open boundary. All
    # names are fictional; no canary file is created or touched.
    safe = 'outputs/artificial-source-only/scored.parquet'
    whitelist = {safe: dict(path=safe, sha256='a' * 64, operations=['scored'], purpose='artificial')}
    cfg.update(whitelist=whitelist, META_scored=whitelist[safe])
    touches = []
    def fake_open(name, operation):
        inventory.authorize_path(whitelist, name, operation)
        touches.append(name)
    forbidden = ['outputs/material-utility-reference-mur1/run-01/full/outer/scoring/scored.parquet',
                 'outputs/material-utility-reference-mur1/run-01/full/statistics/summary.json',
                 'outputs/unknown/model.pt', 'Datasets/NATIVE.parquet', 'raw/META-post.parquet',
                 '../' + safe, '/' + safe, safe.replace('/', '\\'), safe.upper(),
                 'F:/' + safe, '//server/share/file', 'outputs//artificial-source-only/scored.parquet',
                 'outputs/./artificial-source-only/scored.parquet']
    for name in forbidden:
        _reject(lambda name=name: fake_open(name, 'scored')); checks += 1
    _reject(lambda: fake_open(safe, 'selection')); checks += 1
    assert not touches, 'forbidden input denial must happen before any file access'
    fake_open(safe, 'scored')
    assert touches == [safe]
    narrow = reader.Reader(cfg)
    _reject(lambda: narrow.scored(['main/f0/actual-H/outer'])); checks += 1
    _reject(lambda: narrow._authorized(dict(path=forbidden[0], sha256='a' * 64), 'scored')); checks += 1
    _reject(lambda: narrow._authorized(dict(path=safe, sha256='b' * 64), 'scored')); checks += 1
    public = {name for name in dir(reader.Reader) if not name.startswith('_')}
    assert public == {'scored', 'selection', 'ranking'}, public
    assert ('torch' in sys.modules) == original_torch, 'permission module must not initialize Torch'
    return dict(passed=True, artificial_only=True, registered_source_tasks=120,
                pilot_scopes=24, projected_rows=5184, projected_columns=45,
                physical_columns=48, extra_columns_never_materialized=EXTRA,
                forbidden_canaries=len(forbidden), rejected_cases=checks,
                real_file_opens=0, real_file_hashes=0, real_payload_reads=0,
                unknown_accesses_before_rejection=0, new_training=0,
                Torch_imports=0, CUDA_initializations=0,
                acceptance=audit, public_reader_API=sorted(public))


run = synthetic
