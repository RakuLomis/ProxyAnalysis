"""Narrow CPU-only reader for already scored, source-only MUR1 results.

No Torch, model, raw query, pre observation, outer result or training capability
is available through this class.  Authorization precedes filesystem access.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import stat

import numpy as np
import pandas as pd

try:
    from . import common as c
    from .inventory import authorize_path
except ImportError:
    import common as c
    from inventory import authorize_path

FAMILIES = ('P', 'G', 'D')
PSIS = (-1, 0, 1)
INT_COLUMNS = ('psi', 'outer', 'inner_index', 'true_class', 'prediction')
BOOL_COLUMNS = ('is_U', 'correct', 'predicted_U')


def _require(ok, message):
    if not bool(ok):
        raise ValueError('MUD1 source-table acceptance: ' + str(message))


def validate_physical_schema(names, cfg):
    expected = list(cfg['projection_columns']) + list(cfg['unprojected_columns'])
    _require(len(names) == len(set(names)) == 48, 'exact48 unique physical columns')
    _require(len(cfg['projection_columns']) == 45 and len(cfg['unprojected_columns']) == 3,
             '45 projected +3 explicitly unprojected columns')
    _require(set(names) == set(expected), 'no unknown physical column capability')
    return dict(passed=True, physical_columns=48, projected_columns=45,
                unprojected_columns=list(cfg['unprojected_columns']))


def projection_fingerprint(frame, cfg, scope_ids):
    """A new diagnostic-purpose signature, never an old 48-column signature."""
    header = dict(purpose='MUD1-filtered45-source-diagnostic-v1', columns=list(frame.columns),
                  scope_ids=sorted(scope_ids), rows=len(frame),
                  dtypes=[str(frame[k].dtype) for k in frame.columns])
    h = hashlib.sha256(json.dumps(header, sort_keys=True, separators=(',', ':')).encode())
    h.update(pd.util.hash_pandas_object(frame, index=False).to_numpy(np.uint64).tobytes())
    return h.hexdigest()


def validate_frame(frame, cfg, scope_ids):
    """Replay existing score arithmetic and registered source identities only."""
    ids = list(scope_ids)
    registry = cfg['scope_registry']
    _require(ids and len(ids) == len(set(ids)) and set(ids) <= set(registry), 'unique registered source scope subset')
    _require(isinstance(frame, pd.DataFrame) and list(frame.columns) == list(cfg['projection_columns']),
             'exact ordered45 projected columns')
    _require(len(frame) == len(ids) * 9 * 24, '9arms x24visits per requested task')
    _require(not frame.isna().any().any(), 'no missing projected values')
    _require(set(frame.scope_id) == set(ids) and set(frame.level) == {'source'}, 'source-only table level and requested scopes')
    _require(frame.role_id.eq(frame.scope_id).all(), 'role_id alias equals scope_id')
    _require(not frame.duplicated(['scope_id', 'arm', 'visit_id']).any(), 'unique endpoint visit identities')
    for key in INT_COLUMNS:
        values = frame[key].to_numpy()
        _require(pd.api.types.is_integer_dtype(frame[key]) and not pd.api.types.is_bool_dtype(frame[key]),
                 'integer column ' + key)
        _require(np.isfinite(values).all(), 'finite integer ' + key)
    for key in BOOL_COLUMNS:
        _require(pd.api.types.is_bool_dtype(frame[key]), 'boolean column ' + key)
    _require(frame.psi.isin(PSIS).all() and frame.family.isin(FAMILIES).all(), 'fixed family/direction library')
    _require(frame.true_class.between(0, 5).all() and frame.prediction.between(0, 5).all(), 'six-class indices')
    expected_labels = np.asarray(cfg['labels'], dtype=object)[frame.true_class.to_numpy(int)]
    _require(np.array_equal(expected_labels, frame.label_id.to_numpy()), 'fixed six-label order')
    expected_arm = ['META-' + str(f) + '-psi' + str(int(p)) for f, p in zip(frame.family, frame.psi)]
    _require(np.array_equal(frame.arm.to_numpy(), expected_arm), 'arm identity derives from family and psi')
    invariant_cols = ['visit_id', 'content_id', 'label_id', 'true_class', 'is_U', 'query_deployment', 'protocol']
    for sid, chunk in frame.groupby('scope_id', sort=False):
        c.guard()
        s = registry[sid]
        _require(s['level'] == 'source', 'no outer scope registration')
        for col in ('outer', 'inner_index', 'excluded_deployment', 'role_target', 'query_deployment', 'group'):
            _require(chunk[col].eq(s[col]).all(), 'registered ' + col + ' at ' + sid)
        _require(chunk.protocol.eq(s['query_deployment']).all(), 'query_deployment, not actual excluded role, is observed protocol')
        _require(chunk.is_U.eq(chunk.true_class.isin(s['missing'])).all(), 'U mask identity')
        _require(chunk.predicted_U.eq(chunk.prediction.isin(s['missing'])).all(), 'predicted U membership')
        _require(set(chunk.content_id) == set(s['validation_contents']), 'exact held-out source query contents')
        _require(set(chunk.content_id).isdisjoint(s['train_contents']), 'query contents excluded from fitting')
        _require(chunk.arm.nunique() == 9 and len(chunk) == 216, 'all9 candidates at each task')
        baseline = None
        for arm, endpoint in chunk.groupby('arm', sort=False):
            _require(len(endpoint) == endpoint.visit_id.nunique() == 24, 'endpoint24 different visits')
            _require(endpoint.true_class.value_counts().to_dict() == {i: 4 for i in range(6)}, 'four visits per class')
            _require(endpoint.content_id.value_counts().eq(4).all(), 'four repetitions per content')
            one = endpoint[invariant_cols].set_index('visit_id').sort_index()
            if baseline is None:
                baseline = one
            else:
                _require(one.equals(baseline), 'all directions/families share query identity and truth')
    z = frame[['score' + str(k) for k in range(6)]].to_numpy(np.float64)
    old_logp = frame[['logp' + str(k) for k in range(6)]].to_numpy(np.float64)
    p = frame[['p' + str(k) for k in range(6)]].to_numpy(np.float64)
    for a in (z, old_logp, p):
        _require(np.isfinite(a).all(), 'finite existing logits/log-probabilities/probabilities')
    _require((p >= 0).all() and (p <= 1).all(), 'probability domain')
    center = z - z.max(axis=1, keepdims=True)
    lp = center - np.log(np.exp(center).sum(axis=1, keepdims=True))
    y = frame.true_class.to_numpy(int)
    ix = np.arange(len(frame))
    mask = np.eye(6, dtype=bool)[y]
    wrong_max = np.where(mask, -np.inf, z).max(axis=1)
    top = np.sort(z, axis=1)
    onehot = np.eye(6)[y]
    replays = {
        'logp': np.max(np.abs(lp - old_logp)),
        'probability': np.max(np.abs(np.exp(lp) - p)),
        'probability_sum': np.max(np.abs(p.sum(axis=1) - 1)),
        'CE': np.max(np.abs(-old_logp[ix, y] - frame.CE.to_numpy(float))),
        'Brier': np.max(np.abs(((p - onehot) ** 2).sum(axis=1) - frame.Brier.to_numpy(float))),
        'confidence': np.max(np.abs(p.max(axis=1) - frame.confidence.to_numpy(float))),
        'true_probability': np.max(np.abs(p[ix, y] - frame.true_probability.to_numpy(float))),
        'true_margin': np.max(np.abs(z[ix, y] - wrong_max - frame.true_margin.to_numpy(float))),
        'top_two_margin': np.max(np.abs(top[:, -1] - top[:, -2] - frame.top_two_margin.to_numpy(float))),
    }
    _require(all(np.isfinite(v) and v <= 1.e-10 for v in replays.values()), 'original score arithmetic <=1e-10: ' + str(replays))
    _require(np.array_equal(z.argmax(axis=1), frame.prediction.to_numpy()), 'saved predictions replay')
    _require(frame.correct.eq(frame.prediction.eq(frame.true_class)).all(), 'saved correctness replay')
    # Every fully included policy group has two disjoint6-content query folds,
    # shared by its three masks. Partial groups are left to the caller's stage.
    for group, group_ids in cfg['policy_groups'].items():
        if set(group_ids) <= set(ids):
            part = frame[frame.scope_id.isin(group_ids)]
            _require(part.content_id.nunique() == 12 and part.visit_id.nunique() == 48,
                     'full policy group12 contents48 actual query visits')
    full = set(ids) == set(registry)
    if full:
        _require(frame.content_id.nunique() == 18 and frame.visit_id.nunique() == 288,
                 'full120 global18contents288visits, not role/seed rows as independence')
    return dict(passed=True, scopes=len(ids), rows=len(frame), columns=45,
                replay_max_abs=replays, full_global_unique_check=full,
                unique_contents=int(frame.content_id.nunique()), unique_visits=int(frame.visit_id.nunique()),
                projected_frame_sha256=projection_fingerprint(frame, cfg, ids),
                signature_purpose='MUD1-filtered45-source-diagnostic-v1',
                compared_to_original48_signature=False)


class Reader:
    def __init__(self, cfg):
        self.cfg = copy.deepcopy(cfg)
        self.last_scored_audit = None

    def _authorized(self, descriptor, operation):
        name = descriptor['path']
        registered = authorize_path(self.cfg['whitelist'], name, operation)
        if registered['sha256'] != descriptor.get('sha256'):
            raise PermissionError('MUD1 descriptor digest differs from registered capability')
        # Only inspect components after the exact path has been authorized.
        current = c.ROOT
        for part in name.split('/'):
            current = current / part
            st = c.fs(current).lstat()
            if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400:
                raise PermissionError('MUD1 registered input must not traverse a reparse alias')
        return c.checked(c.ROOT / name, descriptor['sha256'], registered['purpose'])

    def scored(self, scope_ids):
        ids = list(scope_ids)
        _require(ids and len(ids) == len(set(ids)) and set(ids) <= set(self.cfg['scope_registry']),
                 'requested source scope registration before file access')
        c.guard()
        d = self.cfg['META_scored']
        path = self._authorized(d, 'scored')
        import pyarrow.dataset as ds
        dataset = ds.dataset(str(path), format='parquet')
        physical = validate_physical_schema(dataset.schema.names, self.cfg)
        _require(dataset.count_rows() == 25920, 'registered original scored table row count')
        predicate = ds.field('scope_id').isin(ids) & (ds.field('level') == 'source')
        # Both row predicate and column projection are passed into the Arrow
        # scan. The three known extra columns are never materialized.
        table = dataset.to_table(columns=list(self.cfg['projection_columns']), filter=predicate)
        frame = table.to_pandas()
        c.event(operation='frozen_META_scored_projection', path=d['path'], numerical=True,
                data_scope='frozen-source-derived', source_scopes=ids, rows=len(frame),
                projected_columns=list(self.cfg['projection_columns']), physical_schema=physical,
                predicate='scope_id in requested registered IDs AND level == source',
                unprojected_columns=list(self.cfg['unprojected_columns']))
        self.last_scored_audit = validate_frame(frame, self.cfg, ids)
        frame.attrs['MUD1_validation'] = copy.deepcopy(self.last_scored_audit)
        return frame

    def selection(self):
        d = self.cfg['selection']
        value = c.read(self._authorized(d, 'selection'))
        groups = self.cfg['policy_groups']
        _require(value.get('passed') is True and value.get('H_reads') == 0, 'accepted existing source-only selection')
        _require(set(value['choices']) == set(groups), 'exact20 frozen policy groups')
        for group, choices in value['choices'].items():
            _require(set(choices) == set(FAMILIES), 'three frozen families')
            _require(all(type(p) is int and p in PSIS for p in choices.values()), 'fixed selected psi')
        audits = value['audits']
        _require(len(audits) == 60 and len({(a['policy_group'], a['family']) for a in audits}) == 60,
                 'sixty existing group-family selection audits')
        for a in audits:
            group, family = a['policy_group'], a['family']
            _require(group in groups and family in FAMILIES and set(a['source_task_ids']) == set(groups[group]),
                     'frozen selection audit task membership')
            _require(a['selected_psi'] == value['choices'][group][family], 'frozen audit selected direction')
            _require(a.get('H_used') is False and a.get('independent_success_evidence') is False,
                     'selection is development-only, not H or independent confirmation')
        c.event(operation='frozen_policy_selection_read', path=d['path'], numerical=True,
                data_scope='frozen-source-derived', groups=20, families=3, reselection=False)
        return value

    def ranking(self):
        d = self.cfg['ranking']
        value = c.read(self._authorized(d, 'ranking'))
        _require(isinstance(value, dict), 'existing registered ranking JSON object')
        c.event(operation='frozen_ranking_diagnostic_read', path=d['path'], numerical=True,
                data_scope='frozen-source-derived', recomputed=False, new_oracle_selection=False,
                ancestry='explicit_manifest_pinned_postrun_input')
        return value
