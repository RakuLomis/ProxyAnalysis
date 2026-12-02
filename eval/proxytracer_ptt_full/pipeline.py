"""Finite candidate/schedule contracts and hash-bound pipeline barriers.

No training or PCAP reader is launched here. This module is ready for a future
complete runner; it deliberately does not present single-step tests as epochs.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re

from . import common as c
from .schedules import ARMS, PRE_ARMS, stage_a_schedule, stage_b_schedule


RECIPES = (
    dict(id='U1-rate', lr_a=.001, lr_b=.0005, weight_decay=.0001),
    dict(id='Conservative-rate', lr_a=.0003, lr_b=.00015, weight_decay=.0001),
)
SSL_ARMS = frozenset(('Full-PostSSL', 'Full-BothSSL', 'Full-P', 'Full-G'))
IDENTITY_KEYS = frozenset(('arm', 'train_ids', 'training_sides', 'schema_sha256', 'codec_sha256',
    'upstream_revision', 'source_sha256', 'seed', 'recipe', 'augmentation_sha256',
    'sampling_sha256', 'url_groups_sha256', 'execution_sha256'))


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT pipeline: ' + why)


def _digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False).encode()
    return sha256(raw).hexdigest()


def _hex(value, length=64):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{'+str(length)+'}', value) is not None


def candidate_library(arm):
    """Two recipes x three Stage B snapshots; snapshots are not new fits."""
    _require(arm in ARMS, 'registered training arm')
    points = (20, 50, 100) if arm in SSL_ARMS else (40, 100, 200)
    return [dict(id=f'{recipe["id"]}-E{epoch}', recipe_id=recipe['id'], arm=arm,
                 stage_a_epochs=100 if arm in SSL_ARMS else 0,
                 stage_b_epochs=epoch, **{k: v for k, v in recipe.items() if k != 'id'})
            for recipe in RECIPES for epoch in points]


def epoch_schedule(rows, *, phase, seed, epochs):
    _require(phase in ('A', 'B'), 'explicit training phase')
    return (stage_a_schedule if phase == 'A' else stage_b_schedule)(rows, seed, epochs)


def stage_a_reuse_key(context):
    """A task-independent identity; DOM/URL labels/head shapes are rejected.

    URL grouping metadata remains explicitly bound because the legal negative
    mask uses it. Exact ordered membership and all numerical source contracts
    must match, including the new TCP+UDP schema when used.
    """
    _require(isinstance(context, dict) and set(context) == IDENTITY_KEYS, 'complete Stage A identity fields only')
    _require(context['arm'] in SSL_ARMS and type(context['seed']) is int, 'SSL arm and fixed seed')
    ids = context['train_ids']
    _require(isinstance(ids, (list, tuple)) and ids and len(ids) == len(set(ids)) and
             all(isinstance(x, str) and x for x in ids), 'exact ordered unique training parents')
    expected_sides = ['pre', 'post'] if context['arm'] in PRE_ARMS else ['post']
    _require(list(context['training_sides']) == expected_sides, 'same arm-specific training permission')
    _require(_hex(context['upstream_revision'], 40), 'fixed upstream commit')
    _require(all(_hex(context[key]) for key in IDENTITY_KEYS if key.endswith('_sha256')), 'authenticated numerical identities')
    _require(context['recipe'] in RECIPES, 'registered finite recipe')
    return _digest(dict(schema='PTT-stage-A-reuse-v1', context=context))


def stage_b_reuse_key(*, pretraining_key, task, classes, train_ids, seed, candidate,
                      schema_sha256, codec_sha256, source_sha256, execution_sha256):
    _require(pretraining_key is None or _hex(pretraining_key), 'optional accepted Stage A key')
    _require(task in ('DOM', 'URL') and len(classes) == len(set(classes)) and
             len(classes) == (5 if task == 'DOM' else 30), 'task-specific class head coordinates')
    _require(type(seed) is int and train_ids and len(train_ids) == len(set(train_ids)), 'exact Stage B members/seed')
    _require(candidate in candidate_library(candidate['arm']), 'registered candidate and snapshot')
    _require((pretraining_key is not None) == (candidate['arm'] in SSL_ARMS), 'SSL asset required only for SSL arms')
    _require(all(_hex(value) for value in (schema_sha256, codec_sha256, source_sha256, execution_sha256)),
             'bound Stage B data, preprocessing, source and backend')
    return _digest(dict(schema='PTT-stage-B-reuse-v1', pretraining_key=pretraining_key,
                        task=task, classes=list(classes), train_ids=list(train_ids), seed=seed, candidate=candidate,
                        schema_sha256=schema_sha256, codec_sha256=codec_sha256,
                        source_sha256=source_sha256, execution_sha256=execution_sha256))


def choose_oof(candidates, *, expected_ids, expected_inner_repeat, deployment_by_id, labels_by_id, classes):
    """Classification-first finite choice from complete concatenated inner OOF.

    Protocols are equal-weighted. CE is class-equal within protocol. Repeated
    query rows, incomplete candidates and wrong inner-held repetitions fail.
    """
    import numpy as np
    from eval.proxytracer_baseline.selection import metrics
    expected = set(expected_ids)
    _require(len(expected) == len(expected_ids) and candidates, 'complete nonempty expected OOF roster')
    _require(set(expected_inner_repeat) == set(deployment_by_id) == set(labels_by_id) == expected,
             'OOF metadata covers exactly the training roster')
    arm = candidates[0]['arm']
    library = {entry['id']: entry for entry in candidate_library(arm)}
    _require(len(candidates) == 6 and {entry['id'] for entry in candidates} == set(library),
             'all six predeclared candidates before selection')
    ranked = []
    for candidate in candidates:
        spec = {key: value for key, value in candidate.items() if key != 'rows'}
        _require(spec == library[candidate['id']], 'same finite candidate specification')
        records = candidate['rows']
        _require(len(records) == len(expected) and {r['session_id'] for r in records} == expected,
                 'each OOF parent predicted exactly once')
        _require(all(r['inner_repeat'] == expected_inner_repeat[r['session_id']] for r in records),
                 'each OOF row predicted under its held-out repetition')
        table = []
        for protocol in sorted(set(deployment_by_id.values())):
            rows = [r for r in records if deployment_by_id[r['session_id']] == protocol]
            labels = [labels_by_id[r['session_id']] for r in rows]
            counts = np.bincount(labels, minlength=len(classes))
            _require((counts > 0).all(), 'all closed classes represented per protocol')
            logits = np.asarray([r['logits'] for r in rows], dtype=np.float64)
            _require(logits.shape == (len(rows), len(classes)) and np.isfinite(logits).all(), 'finite OOF logits')
            shifted = logits-logits.max(1, keepdims=True)
            probability = np.exp(shifted)
            probability /= probability.sum(1, keepdims=True)
            mass = [1/(len(classes)*counts[y]) for y in labels]
            table.append(metrics(probability, labels, len(classes), mass=mass, logits=logits))
        ranked.append(dict(candidate=spec, macro_F1=float(np.mean([r['macro_F1'] for r in table])),
                           CE=float(np.mean([r['CE'] for r in table]))))
    chosen = min(ranked, key=lambda row: (-row['macro_F1'], row['CE'],
                 row['candidate']['stage_b_epochs'], row['candidate']['lr_b'], row['candidate']['recipe_id']))
    return dict(passed=True, chosen=chosen, candidates=ranked, outer_test_reads=0)


def reset_classification_head(model, seed, *, head_name='aggregator'):
    """Fresh nonzero Full head, unchanged encoder values, all encoder unfrozen.

    The default name is the upstream Full's ``aggregator``, NOT ``classifier``.
    This operation must precede creation/reset of the Stage B optimizer state.
    """
    import pandas  # noqa: F401
    import pyarrow  # noqa: F401
    import torch
    from torch import nn
    _require(type(seed) is int and hasattr(model, head_name), 'registered class head and independent seed')
    head = getattr(model, head_name)
    _require(isinstance(head, nn.Module), 'torch classification module')
    devices = list(range(torch.cuda.device_count())) if torch.cuda.is_available() else []
    with torch.random.fork_rng(devices=devices):
        torch.manual_seed(seed)
        for layer in head.modules():
            if not list(layer.children()) and hasattr(layer, 'reset_parameters'):
                layer.reset_parameters()
    for parameter in model.parameters():
        parameter.requires_grad_(True)
        parameter.grad = None
    linears = [layer for layer in head.modules() if isinstance(layer, nn.Linear)]
    _require(linears and all(torch.isfinite(layer.weight).all() and (layer.weight != 0).any() for layer in linears),
             'finite nonzero classification weights')
    return dict(passed=True, head_name=head_name, seed=seed, all_encoder_parameters_unfrozen=True,
                independent_RNG_restored=True, optimizer_must_be_reinitialized=True,
                head_parameters=sum(p.numel() for p in head.parameters()))


def _checked(reference, guard=lambda: None):
    _require(isinstance(reference, dict) and set(reference) == {'path', 'sha256'} and _hex(reference['sha256']),
             'canonical artifact descriptor')
    relative = Path(reference['path'])
    _require(not relative.is_absolute() and '..' not in relative.parts and ':' not in reference['path'],
             'workspace-relative artifact')
    path = c.ROOT/relative
    _require(c.file_hash(path, guard) == reference['sha256'], 'artifact hash mismatch: '+reference['path'])
    return path


def _read_checked(reference, guard=lambda: None):
    return c.read(_checked(reference, guard), expected=reference['sha256'])


class PipelineState:
    """Immutable models -> predictions -> score seals, with explicit resume.

    The caller must obtain resume descriptors from an authenticated prior
    handoff. We never silently certify unknown files by hashing them afresh.
    """

    @classmethod
    def create(cls, home, configuration, model_identities, prediction_keys, *, guard=lambda: None):
        home = Path(home).absolute()
        _require(home.is_relative_to(c.OUT) and home != c.OUT, 'own new output namespace')
        _require(model_identities and all(cls._key(key) and _hex(value) for key, value in model_identities.items()),
                 'expected final model identities')
        _require(prediction_keys and len(prediction_keys) == len(set(prediction_keys)) and
                 all(cls._key(key) for key in prediction_keys), 'exact expected prediction blocks')
        contract = dict(schema='PTT-pipeline-state-v1', configuration=configuration,
                        model_identities=model_identities, prediction_keys=list(prediction_keys))
        guard()
        reference = c.put(home/'contract.json', contract)
        return cls._initialize(home, reference, contract, guard)

    @staticmethod
    def _key(value):
        return isinstance(value, str) and re.fullmatch('[A-Za-z0-9_.-]+', value) is not None

    @classmethod
    def _initialize(cls, home, reference, contract, guard):
        self = cls()
        self.home, self.contract_ref, self.contract, self.guard = home, reference, contract, guard
        self.models, self.predictions, self.barriers = {}, {}, {}
        return self

    @classmethod
    def resume(cls, home, contract_ref, expected_configuration, *, endpoint_refs=(), barrier_refs=None,
               guard=lambda: None):
        home = Path(home).absolute()
        _require(home.is_relative_to(c.OUT) and home != c.OUT, 'same own namespace')
        contract = _read_checked(contract_ref, guard)
        _require(_checked(contract_ref, guard) == home/'contract.json' and
                 contract['schema'] == 'PTT-pipeline-state-v1' and contract['configuration'] == expected_configuration,
                 'identical authenticated recovery contract')
        self = cls._initialize(home, contract_ref, contract, guard)
        refs = list(endpoint_refs)
        for kind, reference in (barrier_refs or {}).items():
            _require(kind in ('models', 'predictions', 'score'), 'registered seal type')
            value = _read_checked(reference, guard)
            _require(_checked(reference, guard) == home/(kind+'-complete.json') and
                     value['contract'] == contract_ref and value['kind'] == kind, 'bound recovery seal')
            self.barriers[kind] = reference
            refs.extend(value.get('records', []))
        for reference in refs:
            value = _read_checked(reference, guard)
            _require(value['contract'] == contract_ref, 'endpoint belongs to this recovery contract')
            target = self.models if value['kind'] == 'model' else self.predictions if value['kind'] == 'prediction' else None
            _require(target is not None, 'registered endpoint record')
            previous = target.get(value['key'])
            _require(previous is None or previous == reference, 'no conflicting recovery endpoint')
            target[value['key']] = reference
        for reference in self.models.values():
            self._verify_record(reference, 'model')
        for reference in self.predictions.values():
            self._verify_record(reference, 'prediction')
        known = {row['path'] for row in (*self.models.values(), *self.predictions.values(), *self.barriers.values())}
        on_disk = [p for folder in ('models', 'predictions') for p in (home/folder).glob('*.json')]
        on_disk += list(home.glob('*-complete.json'))
        _require(all(p.relative_to(c.ROOT).as_posix() in known for p in on_disk),
                 'unknown unsealed files require explicit recovery provenance')
        self.state()
        return self

    def _verify_record(self, reference, kind):
        value = _read_checked(reference, self.guard)
        _require(value['contract'] == self.contract_ref and value['kind'] == kind, 'same contract and record kind')
        _require(_checked(reference, self.guard) == self.home/(kind+'s')/(value['key']+'.json'), 'canonical endpoint record path')
        _checked(value['artifact'], self.guard)
        if kind == 'model':
            _require(value['key'] in self.contract['model_identities'] and
                     value['identity'] == self.contract['model_identities'][value['key']], 'compatible model endpoint identity')
        else:
            _require(value['key'] in self.contract['prediction_keys'] and
                     value['models_seal'] == self.barriers.get('models') and value['model_key'] in self.models,
                     'prediction follows sealed model set')
        return value

    def register_model(self, key, identity, artifact_ref):
        self.guard()
        _require('models' not in self.barriers and self._key(key) and
                 self.contract['model_identities'].get(key) == identity, 'compatible open model endpoint')
        _checked(artifact_ref, self.guard)
        value = dict(kind='model', key=key, identity=identity, artifact=artifact_ref, contract=self.contract_ref)
        if key in self.models:
            _require(self._verify_record(self.models[key], 'model') == value, 'same resumed model endpoint')
            return self.models[key]
        reference = c.put(self.home/'models'/(key+'.json'), value)
        self.models[key] = reference
        return reference

    def seal_models(self):
        _require(set(self.models) == set(self.contract['model_identities']), 'all final models before test post')
        for value in self.models.values():
            self._verify_record(value, 'model')
        return self._seal('models', dict(records=[self.models[key] for key in sorted(self.models)]))

    def register_prediction(self, key, model_key, artifact_ref):
        self.authorize('test_post')
        _require('predictions' not in self.barriers and key in self.contract['prediction_keys'] and model_key in self.models,
                 'registered open prediction block')
        _checked(artifact_ref, self.guard)
        value = dict(kind='prediction', key=key, model_key=model_key, artifact=artifact_ref,
                     contract=self.contract_ref, models_seal=self.barriers['models'])
        if key in self.predictions:
            _require(self._verify_record(self.predictions[key], 'prediction') == value, 'same resumed prediction block')
            return self.predictions[key]
        reference = c.put(self.home/'predictions'/(key+'.json'), value)
        self.predictions[key] = reference
        return reference

    def seal_predictions(self):
        self.authorize('test_post')
        _require(set(self.predictions) == set(self.contract['prediction_keys']), 'all prediction blocks before labels')
        for value in self.predictions.values():
            self._verify_record(value, 'prediction')
        return self._seal('predictions', dict(records=[self.predictions[key] for key in sorted(self.predictions)],
                                             models_seal=self.barriers['models']))

    def seal_score(self, artifact_ref):
        self.authorize('test_labels')
        _checked(artifact_ref, self.guard)
        return self._seal('score', dict(artifact=artifact_ref, models_seal=self.barriers['models'],
                                       predictions_seal=self.barriers['predictions']))

    def _seal(self, kind, values):
        self.guard()
        value = dict(passed=True, kind=kind, contract=self.contract_ref, **values)
        if kind in self.barriers:
            _require(_read_checked(self.barriers[kind], self.guard) == value, 'same immutable seal replay')
            return self.barriers[kind]
        reference = c.put(self.home/(kind+'-complete.json'), value)
        self.barriers[kind] = reference
        return reference

    def state(self):
        _read_checked(self.contract_ref, self.guard)
        state = 'models_pending'
        for kind, predecessor in (('models', None), ('predictions', 'models'), ('score', 'predictions')):
            if kind not in self.barriers:
                continue
            _require(predecessor is None or predecessor in self.barriers, 'ordered immutable state transition')
            value = _read_checked(self.barriers[kind], self.guard)
            _require(value['contract'] == self.contract_ref and value['kind'] == kind and value['passed'], 'authenticated stage seal')
            if kind == 'models':
                _require(set(self.models) == set(self.contract['model_identities']) and
                         value['records'] == [self.models[key] for key in sorted(self.models)], 'complete model seal membership')
                for record in value['records']:
                    self._verify_record(record, 'model')
            elif kind == 'predictions':
                _require(set(self.predictions) == set(self.contract['prediction_keys']) and
                         value['models_seal'] == self.barriers['models'] and
                         value['records'] == [self.predictions[key] for key in sorted(self.predictions)],
                         'complete prediction seal membership')
                for record in value['records']:
                    self._verify_record(record, 'prediction')
            else:
                _require(value['models_seal'] == self.barriers['models'] and
                         value['predictions_seal'] == self.barriers['predictions'], 'same completed source seals')
                _checked(value['artifact'], self.guard)
            state = {'models': 'models_sealed', 'predictions': 'predictions_sealed', 'score': 'scored'}[kind]
        return state

    def authorize(self, observation):
        _require(observation in ('test_post', 'test_labels'), 'only registered observation gates')
        state = self.state()
        _require(state in (('models_sealed', 'predictions_sealed', 'scored') if observation == 'test_post'
                           else ('predictions_sealed', 'scored')), 'observation blocked until complete upstream seal')
        return dict(passed=True, observation=observation, state=state,
                    seal=self.barriers['models' if observation == 'test_post' else 'predictions'])
