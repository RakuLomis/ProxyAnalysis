"""MFP1 source post/label capability behind complete global owned seals.

This module contains no pre/H reader, classifier fitting, policy selection or
historical prediction reader.  post() returns raw167 without labels/content;
labels() is unavailable until all4800 models and115200 predictions are sealed.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import PurePosixPath
import hashlib
import common as c

import os
FULL = c.OUT/os.environ.get('MFP1_FULL_NAMESPACE','full')
ARMS = ('S', 'P0', 'PW', 'GW')
SEEDS = (2026110101, 2026110102, 2026110103)
KAPPAS = (1, 10, 100)
POS = ['Z167-POS_x%03d'%i for i in range(167)]
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')
FORBIDDEN_POST = {'label_id', 'label', 'truth', 'true_class', 'y', 'is_U', 'content_id'}
MODEL_DESCRIPTOR_FIELDS = ('scope_id', 'arm', 'path', 'sha256', 'metadata_path', 'metadata_sha256')
IDENTITY = ['scope_id', 'arm', 'seed', 'kappa', 'visit_id']


def canonical(name):
    c.require(isinstance(name, str) and name and '\\' not in name and ':' not in name,
              'exact source-query path spelling')
    p = PurePosixPath(name)
    c.require(not p.is_absolute() and str(p) == name
              and not any(k in ('', '.', '..') for k in name.split('/')), 'source-query traversal/alias rejected')
    return name


def _source(cfg):
    scopes = cfg['source_tasks']; registry = {s['id']: s for s in scopes}
    c.require(len(registry) == len(scopes) == 120 and tuple(cfg['labels']) == LABELS
              and all(s['id'].startswith('source/') and s['level'] == 'source' for s in scopes),
              'closed120 source-query registry and six labels')
    return registry


def model_key(entry, *, off=False):
    return (entry['scope_id'], entry['arm'], 0 if off else int(entry['seed']), 0 if off else int(entry['kappa']))


def frame_signature(frame):
    """Bind ordered prediction content, schema and dtypes to its global seal."""
    import pandas as pd
    h = hashlib.sha256(c.data_bytes(dict(columns=list(frame), dtypes=[str(x) for x in frame.dtypes])))
    h.update(pd.util.hash_pandas_object(frame, index=False).to_numpy().tobytes())
    return h.hexdigest()


def _descriptor_key(entry, off=False):
    return model_key(entry, off=off)+tuple(entry[k] for k in MODEL_DESCRIPTOR_FIELDS[2:])


def _owned_json(descriptor, default_path, purpose):
    if descriptor is None:
        path = default_path
        # This digest binds a newly owned receipt; it does not grant any new
        # historical payload capability.  Every member is checked separately.
        digest = c.sha(path)
    else:
        canonical(descriptor['path']); path = c.ROOT/descriptor['path']; digest = descriptor['sha256']
    relative = c.rel(path); canonical(relative)
    c.require(relative.startswith(c.rel(FULL)+'/'), 'source evaluation gate is owned full-source receipt')
    value = c.auth_json(path, digest, purpose)
    return value, dict(path=relative, sha256=digest)


class Barriers:
    def __init__(self, cfg, *, synthetic=False):
        self.cfg = cfg; self.scopes = _source(cfg); self.synthetic = synthetic
        self.local = {(sid, arm, seed, kappa) for sid in self.scopes
                      for arm in ARMS for seed in SEEDS for kappa in KAPPAS}
        self.off = {(sid, arm, 0, 0) for sid in self.scopes for arm in ARMS}
        self.expected = self.local | self.off
        self.models = False; self.predictions = False; self.visits = {}
        self.models_descriptor = None; self.predictions_descriptor = None

    def seal_models(self, local_entries, off_entries, receipt=None):
        local_entries = list(local_entries); off_entries = list(off_entries)
        local_keys = [model_key(e) for e in local_entries]; off_keys = [model_key(e, off=True) for e in off_entries]
        c.require(len(local_entries) == len(set(local_keys)) == 4320 and set(local_keys) == self.local
                  and len(off_entries) == len(set(off_keys)) == 480 and set(off_keys) == self.off,
                  'all4320 local and480 OFF exact source model definitions')
        for entry in [*local_entries, *off_entries]:
            c.require(entry.get('accepted') is True and entry.get('risk_audit', {}).get('accepted') is True,
                      'every source endpoint passed unchanged original-coordinate numerical acceptance')
        if not self.synthetic:
            value, descriptor = _owned_json(receipt, FULL/'models/complete.json', 'globally sealed4800 source endpoints')
            c.require(value.get('passed') is True and value.get('source_only') is True
                      and value.get('local_endpoints') == 4320 and value.get('off_endpoints') == 480
                      and value.get('total') == 4800
                      and value.get('contract_sha256') == c.sha(FULL/'contract.json'), 'owned complete source-model seal identity')
            for name, supplied, off in (('local_registry', local_entries, False), ('off_registry', off_entries, True)):
                d = value[name]; canonical(d['path'])
                c.require(d['path'].startswith(c.rel(FULL)+'/') and value['files'].get(d['path']) == d['sha256'],
                          'model endpoint registry directly bound by global seal')
                registered = c.auth_json(c.ROOT/d['path'], d['sha256'], 'global source endpoint registry readback')
                items = registered.get('endpoints', registered.get('references'))
                c.require(isinstance(items, list) and len(items) == len(supplied)
                          and {_descriptor_key(e, off) for e in items} == {_descriptor_key(e, off) for e in supplied},
                          'same globally sealed source-model endpoint descriptors')
            for entry in [*local_entries, *off_entries]:
                for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256'),
                               ('basis_path', 'basis_sha256'), ('basis_metadata_path', 'basis_metadata_sha256')):
                    if pk not in entry: continue
                    name = canonical(entry[pk]); digest = entry[hk]
                    c.require(value['files'].get(name) == digest, 'source model/basis is direct global seal member')
                    if not name.startswith(c.rel(c.OUT)+'/'):
                        c.require(self.cfg['fixed'].get(name) == digest, 'OFF parameter is exact inherited source reference')
                    else:
                        c.require('/scopes/'+entry['scope_id']+'/' in name,
                                  'owned parameter/basis path retains source scope')
                    c.checked(c.ROOT/name, digest, 'globally sealed source parameter/basis opaque readback')
            self.models_descriptor = descriptor
        else:
            self.models_descriptor = dict(path='synthetic/models.json', sha256='0'*64)
        self.models = True
        c.event(operation='MFP1_all_source_models_barrier_passed', numerical=False,
                local_endpoints=4320, off_endpoints=480, query_payload_reads=0, H_reads=0, synthetic=self.synthetic)
        return self.models_descriptor

    def allow_post(self):
        c.require(self.models, 'source-query post locked before all4800 source endpoints are sealed')

    def seal_predictions(self, frame, receipt=None):
        self.allow_post()
        c.require(set(IDENTITY) <= set(frame) and not FORBIDDEN_POST & set(frame)
                  and len(frame) == 115200 and not frame[IDENTITY].isna().any().any()
                  and not frame.duplicated(IDENTITY).any(), 'complete label-free115200 source prediction identities')
        keys = set(frame[['scope_id', 'arm', 'seed', 'kappa']].itertuples(index=False, name=None))
        c.require(keys == self.expected
                  and frame.groupby(['scope_id', 'arm', 'seed', 'kappa']).size().eq(24).all(),
                  'all4800 source models predicted exactly24 held visits')
        visits = {}
        for sid, part in frame.groupby('scope_id', sort=False):
            ids = set(part.visit_id.astype(str))
            c.require(len(ids) == 24 and all(ids) and all(
                set(g.visit_id.astype(str)) == ids for _, g in part.groupby(['arm', 'seed', 'kappa'], sort=False)),
                'same24 source query visits across every local/OFF model')
            visits[sid] = ids
        if not self.synthetic:
            value, descriptor = _owned_json(receipt, FULL/'predictions/complete.json', 'all source predictions sealed before labels')
            c.require(value.get('passed') is True and value.get('source_only') is True
                      and value.get('rows') == 115200 and value.get('labels_read') is False
                      and value.get('models_complete_sha256') == self.models_descriptor['sha256']
                      and value.get('prediction_frame_sha256') == frame_signature(frame),
                      'exact global model-bound label-free prediction content seal')
            c.require(value['files'].get(self.models_descriptor['path']) == self.models_descriptor['sha256'],
                      'prediction seal directly binds global model barrier')
            prediction_files = value.get('prediction_files')
            c.require(isinstance(prediction_files, list) and len(prediction_files) == len(set(prediction_files)) == 120,
                      'all120 sealed source prediction partitions')
            for name in prediction_files:
                canonical(name)
                c.require(name.startswith(c.rel(FULL)+'/predictions/') and name.endswith('.parquet')
                          and name in value['files'], 'owned prediction partition explicit direct membership')
                c.checked(c.ROOT/name, value['files'][name], 'global source prediction partition opaque readback')
            self.predictions_descriptor = descriptor
        else:
            self.predictions_descriptor = dict(path='synthetic/predictions.json', sha256='1'*64)
        self.visits = visits; self.predictions = True
        c.event(operation='MFP1_all_source_predictions_barrier_passed', numerical=False,
                source_scopes=120, rows=115200, labels_read=False, H_reads=0, synthetic=self.synthetic)
        return self.predictions_descriptor

    def allow_labels(self):
        c.require(self.models and self.predictions, 'source-query labels locked before all115200 source predictions sealed')


class EvaluationReader:
    def __init__(self, cfg, barriers):
        c.require(cfg.get('full_source_authorized') is True and cfg.get('source_only_evaluation') is True
                  and cfg.get('actual_H_allowed') is False and cfg.get('actual_H_pre_allowed') is False
                  and cfg.get('source_query_pre_allowed') is False
                  and cfg.get('target_U_training_numeric_allowed') is False,
                  'explicit source-only full permission; H/pre/target-U not granted')
        self.cfg = cfg; self.scopes = _source(cfg); self.entries = deepcopy(cfg['evaluation_entries']); self.barriers = barriers
        c.require(barriers.synthetic is False and set(self.entries) == set(self.scopes)
                  and barriers.scopes == self.scopes, 'reader and real barrier share closed120 source scopes')
        contract = c.read(FULL/'contract.json')
        c.require(contract.get('full_source_authorized') is True
                  and contract.get('evaluation_entries') == self.entries
                  and contract.get('evaluation_fixed') == cfg['evaluation_fixed'],
                  'query capability exactly equals immutable full-source contract')

    def _scope(self, scope):
        sid = scope if isinstance(scope, str) else scope['id']
        c.require(sid in self.scopes and (isinstance(scope, str) or scope == self.scopes[sid]),
                  'registered source scope checked before any query access')
        return sid, self.scopes[sid]

    def _table(self, scope, kind):
        c.require(kind in ('post', 'label'), 'only source post and post-seal label operations')
        sid, definition = self._scope(scope)
        if kind == 'post': self.barriers.allow_post()
        else: self.barriers.allow_labels()
        d = self.entries[sid][kind]
        expected = 'source-query-'+kind
        prefix = 'outputs/context-conditional-channel-20261019/run-01/packages/'+sid+'/'
        c.require(d['kind'] == expected and d['level'] == 'source'
                  and d['path'] == prefix+expected+'.parquet' and d['metadata_path'] == prefix+expected+'.package.json',
                  'no H/pre/query-truth sibling can use typed source reader')
        for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
            canonical(d[pk]); c.require(self.cfg['evaluation_fixed'].get(d[pk]) == d[hk],
                                       'exact historical typed package authority before open/hash')
        md = c.auth_json(c.ROOT/d['metadata_path'], d['metadata_sha256'], 'gated CC1 source-query sidecar')
        c.require(md['role_id'] == sid and md['kind'] == expected and md['rows'] == 24
                  and md['sha256'] == d['sha256'] and set(d['columns']) <= set(md['columns']),
                  'unchanged authenticated CC1 source-query producer metadata')
        c.event(operation='MFP1_source_query_open_authorized', scope_id=sid, kind=kind, path=d['path'],
                numerical=False, data_scope='source-query-capability', global_models_sealed=self.barriers.models,
                global_predictions_sealed=self.barriers.predictions, query_pre_reads=0, H_reads=0,
                target_U_training_numeric_reads=0)
        path = c.checked(c.ROOT/d['path'], d['sha256'], 'authorized source-query '+kind+' after global barrier')
        import pyarrow.dataset as ds
        dataset = ds.dataset(str(path), format='parquet')
        c.require(dataset.count_rows() == 24 and set(d['columns']) <= set(dataset.schema.names),
                  'physical24-row source partition and exact narrow projection')
        if kind == 'post':
            c.require(d['columns'] == [d['source_id']]+POS
                      and not FORBIDDEN_POST & set(md['columns'])
                      and not FORBIDDEN_POST & set(dataset.schema.names), 'source post physically excludes labels/content')
            predicate = ds.field(d['source_id']).is_valid()
        else:
            c.require(d['columns'] == [d['source_id'], 'content_id', 'label_id', 'protocol', 'is_U'],
                      'score-only source label projection')
            predicate = ds.field('content_id').isin(definition['validation_contents']) & (
                ds.field('protocol') == definition['query_deployment'])
        c.guard(); frame = dataset.to_table(columns=d['columns'], filter=predicate).to_pandas(); c.guard()
        if d['source_id'] != 'visit_id': frame = frame.rename(columns={d['source_id']: 'visit_id'})
        c.event(operation='MFP1_source_query_'+kind, scope_id=sid, path=d['path'], sha256=d['sha256'],
                columns=d['columns'], rows=len(frame), numerical=True, data_scope='source-query-'+kind,
                global_models_sealed=self.barriers.models, global_predictions_sealed=self.barriers.predictions,
                filtered_before_materialization=True, query_pre_reads=0, H_reads=0,
                target_U_training_numeric_reads=0, actual_H_pre_reads=0)
        return sid, definition, frame

    def post(self, scope):
        import numpy as np
        import torch
        _sid, _definition, frame = self._table(scope, 'post')
        c.require(list(frame) == ['visit_id']+POS and len(frame) == 24 and frame.visit_id.is_unique
                  and not frame.isna().any().any() and all(frame.visit_id.astype(str))
                  and np.isfinite(frame[POS].to_numpy(float)).all(), 'finite raw167 post-only24-row source input')
        c.require(torch.cuda.is_available(), 'production source inference requires CUDA64')
        return dict(x=torch.tensor(frame[POS].to_numpy(dtype=np.float64), device='cuda', dtype=torch.float64),
                    visit_ids=frame.visit_id.astype(str).tolist())

    def labels(self, scope, visits):
        import numpy as np
        sid, definition = self._scope(scope); self.barriers.allow_labels()
        c.require(len(visits) == len(set(visits)) == 24 and set(visits) == self.barriers.visits[sid],
                  'labels bind exact globally sealed prediction visit identities')
        _sid, _definition, frame = self._table(scope, 'label')
        c.require(list(frame) == ['visit_id', 'content_id', 'label_id', 'protocol', 'is_U'], 'narrow scoring-only label fields')
        y = frame.label_id.map(dict(zip(self.cfg['labels'], range(6))))
        c.require(len(frame) == 24 and frame.visit_id.is_unique and not frame.isna().any().any()
                  and set(frame.visit_id.astype(str)) == set(visits)
                  and set(frame.content_id) == set(definition['validation_contents'])
                  and not set(frame.content_id) & set(definition['train_contents'])
                  and set(frame.protocol) == {definition['query_deployment']} and y.notna().all()
                  and frame.groupby('label_id').size().eq(4).all() and frame.groupby('content_id').size().eq(4).all()
                  and int(frame.is_U.sum()) == 8
                  and np.array_equal(frame.is_U.to_numpy(bool), np.isin(y.to_numpy(int), definition['missing'])),
                  'complete six-business source-only held-content truth with eight U visits')
        return frame


def synthetic():
    """Pure artificial all-model/prediction barriers; no I/O or Torch import."""
    import pandas as pd
    cfg = dict(source_tasks=[dict(id='source/artificial/'+str(i), level='source') for i in range(120)], labels=list(LABELS))
    b = Barriers(cfg, synthetic=True); rejected = []
    def reject(name, fn):
        try: fn()
        except (RuntimeError, KeyError): rejected.append(name)
        else: raise AssertionError(name+' unexpectedly allowed')
    reject('post-before-all-models', b.allow_post); reject('labels-before-all-predictions', b.allow_labels)
    locals_ = [dict(scope_id=sid, arm=arm, seed=seed, kappa=kappa, accepted=True, risk_audit=dict(accepted=True))
               for sid, arm, seed, kappa in sorted(b.local)]
    offs = [dict(scope_id=sid, arm=arm, accepted=True, risk_audit=dict(accepted=True)) for sid, arm, _, _ in sorted(b.off)]
    reject('missing-local-model', lambda: b.seal_models(locals_[:-1], offs))
    reject('missing-OFF-model', lambda: b.seal_models(locals_, offs[:-1]))
    b.seal_models(locals_, offs); b.allow_post(); reject('labels-after-models-only', b.allow_labels)
    frame = pd.DataFrame([dict(scope_id=sid, arm=arm, seed=seed, kappa=kappa, visit_id='v'+str(i))
                          for sid, arm, seed, kappa in sorted(b.expected) for i in range(24)])
    reject('missing-prediction', lambda: b.seal_predictions(frame.iloc[:-1]))
    reject('labels-in-prediction', lambda: b.seal_predictions(frame.assign(content_id='forbidden')))
    b.seal_predictions(frame); b.allow_labels()
    for bad in ('../outside', 'F:/outside', 'outputs\\alias', '/absolute', 'outputs//double'):
        reject('path-'+bad, lambda value=bad: canonical(value))
    return dict(passed=True, synthetic_only=True, rejected=rejected, local_endpoints=4320,
                OFF_endpoints=480, prediction_rows=115200, tensor_reads=0, source_query_reads=0,
                H_reads=0, query_pre_reads=0, new_training=0)
