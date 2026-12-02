"""Pure fixed matrix and model/prediction barriers for the NR2 source-only run.

No filesystem, data, model or CUDA access occurs in this module. Endpoint
hashes and numerical contents must additionally be verified by the caller.
"""
from copy import deepcopy
from pathlib import PurePosixPath, PureWindowsPath
import re

MODEL_SCHEMA = 'PTT-Q4-F1-NR2-full-models-sealed-v1'
PREDICTION_SCHEMA = 'PTT-Q4-F1-NR2-full-predictions-sealed-v1'
INNERS = (2, 3, 4)
SCOPE_ID = 'S1-DOM-vless-1'
SEED = 20261112
READOUT = 'PTT128-STAT178-fusion192-direct-stat-NR2-v1'
POOLING_POLICY = 'ordered-parent-segment-fp64-accumulate-v1'
MODEL_KEYS = frozenset(f'{method}-i{inner}' for method in ('JS', 'JP') for inner in INNERS)


def schedule():
    """Exactly three A100 assets and six B100 classifiers in fixed order."""
    result = []
    for inner in INNERS:
        result.extend([
            dict(key=f'A-i{inner}', inner_repeat=inner, phase='A', method='JP', updates=100),
            dict(key=f'JS-i{inner}', inner_repeat=inner, phase='B', method='JS', updates=200),
            dict(key=f'JP-i{inner}', inner_repeat=inner, phase='B', method='JP', updates=200),
        ])
    return result


# An explicit alias makes the no-data fixed plan available to other callers.
plan = schedule


def _reference(value):
    if not isinstance(value, dict) or set(value) != {'path', 'sha256'}:
        raise ValueError('canonical endpoint reference required')
    path, sha = value['path'], value['sha256']
    if not isinstance(path, str) or not path or ':' in path or '\\' in path:
        raise ValueError('nonempty workspace-relative POSIX endpoint path required')
    if (PurePosixPath(path).is_absolute() or PureWindowsPath(path).is_absolute()
            or '..' in PurePosixPath(path).parts):
        raise ValueError('endpoint path cannot escape the workspace')
    if not isinstance(sha, str) or re.fullmatch('[0-9a-f]{64}', sha) is None:
        raise ValueError('endpoint reference requires lowercase SHA256')
    return deepcopy(value)


def _context(job, metadata):
    context = metadata.get('identity_context', {})
    if not (metadata.get('passed') is True and metadata.get('production_complete') is True
            and context.get('engineering') is False
            and context.get('engineering_override') is False and context.get('step_limit') is None
            and context.get('scope_id') == SCOPE_ID
            and context.get('inner_repeat') == job['inner_repeat']
            and context.get('phase') == job['phase'] and context.get('seed') == SEED
            and context.get('model') == READOUT and context.get('pooling_policy') == POOLING_POLICY
            and context.get('representation') == 192
            and context.get('recipe', {}).get('id') == 'Conservative-rate'
            and context.get('execution') == 'two_pass' and context.get('microbatch') == 2048
            and context.get('epochs') == 100 and context.get('points') == [100]
            and context.get('clip_norm') == 5. and context.get('weight_decay') == 1e-4):
        raise ValueError('complete production endpoint must match the fixed NR2 source-only identity')
    phase = job['phase']
    expected_schema = f'PTT-Q4-F1-NR2-{phase}-identity-v1'
    expected_arm = 'Full-P' if job['method'] == 'JP' else 'Full-SUP'
    expected_lr = .0003 if phase == 'A' else .00015
    if not (context.get('schema') == expected_schema and context.get('arm') == expected_arm
            and context.get('learning_rate') == expected_lr
            and metadata.get('physical_A_updates') == (100 if phase == 'A' else 0)
            and metadata.get('physical_B_updates') == (200 if phase == 'B' else 0)):
        raise ValueError('exact A100/B100 identity and phase update count required')
    return context


class Matrix:
    def __init__(self):
        self.A = {}; self.models = {}; self.predictions = {}
        self.model_seal = None; self.prediction_seal = None; self.score = None

    def accept(self, key, reference, metadata):
        if self.model_seal is not None:
            raise ValueError('cannot modify globally sealed models')
        job = next((row for row in schedule() if row['key'] == key), None)
        if job is None:
            raise ValueError('unregistered matrix job; outer repeat 1 is not authorized')
        accepted = len(self.A) + len(self.models)
        if accepted >= len(schedule()) or schedule()[accepted]['key'] != key:
            raise ValueError('accept endpoints in the preregistered fixed order')
        context = _context(job, metadata)
        reference = _reference(reference)
        if job['phase'] == 'A':
            target = self.A
        else:
            if job['method'] == 'JP':
                expected = self.A.get(f"A-i{job['inner_repeat']}")
                if expected is None or context.get('initialization') != expected:
                    raise ValueError('paired B must initialize from its own complete production A')
            elif context.get('initialization') is not None:
                raise ValueError('pure-post J-S must not inherit a paired A asset')
            target = self.models
        if key in target:
            raise ValueError('no duplicate accepted endpoint')
        target[key] = reference

    def seal_models(self):
        if self.model_seal is not None:
            raise ValueError('models already globally sealed')
        if set(self.A) != {f'A-i{inner}' for inner in INNERS} or set(self.models) != MODEL_KEYS:
            raise ValueError('all nine completed jobs required before validation post')
        self.model_seal = dict(passed=True, schema=MODEL_SCHEMA,
            A=deepcopy(self.A), models=deepcopy(self.models), source_only=True,
            authorized_inner_repeats=list(INNERS), outer_test_authorized=False,
            pooling_policy=POOLING_POLICY, readout=READOUT)
        return deepcopy(self.model_seal)

    def authorize_validation(self, inner_repeat, side='post', split='validation'):
        if self.model_seal is None:
            raise ValueError('six-model global seal required before validation')
        if inner_repeat not in INNERS or side != 'post' or split != 'validation':
            raise ValueError('only i2/i3/i4 validation post is authorized; no validation pre or outer repeat 1')
        return True

    def accept_prediction(self, key, reference):
        if self.model_seal is None:
            raise ValueError('six-model global seal required before validation')
        if self.prediction_seal is not None:
            raise ValueError('predictions already frozen')
        if key not in MODEL_KEYS or key in self.predictions:
            raise ValueError('exact unique registered prediction role required')
        self.predictions[key] = _reference(reference)

    def seal_predictions(self):
        if self.prediction_seal is not None:
            raise ValueError('predictions already globally sealed')
        if set(self.predictions) != MODEL_KEYS:
            raise ValueError('all six predictions required before scoring')
        self.prediction_seal = dict(passed=True, schema=PREDICTION_SCHEMA,
            predictions=deepcopy(self.predictions), models=deepcopy(self.model_seal),
            source_only=True, outer_test_authorized=False)
        return deepcopy(self.prediction_seal)

    def accept_score(self, reference):
        if self.prediction_seal is None:
            raise ValueError('complete prediction seal required before query label scoring')
        if self.score is not None:
            raise ValueError('one immutable score')
        self.score = _reference(reference)


def _synthetic_metadata(job, matrix):
    phase = job['phase']
    context = dict(schema=f'PTT-Q4-F1-NR2-{phase}-identity-v1',
        scope_id=SCOPE_ID, inner_repeat=job['inner_repeat'], phase=phase,
        engineering=False, engineering_override=False, step_limit=None,
        seed=SEED, model=READOUT, pooling_policy=POOLING_POLICY, representation=192,
        recipe=dict(id='Conservative-rate'), execution='two_pass', microbatch=2048,
        epochs=100, points=[100], clip_norm=5., weight_decay=1e-4,
        arm='Full-P' if job['method'] == 'JP' else 'Full-SUP',
        learning_rate=.0003 if phase == 'A' else .00015)
    if phase == 'B':
        context['initialization'] = (matrix.A[f"A-i{job['inner_repeat']}"]
                                     if job['method'] == 'JP' else None)
    return dict(passed=True, production_complete=True, identity_context=context,
        physical_A_updates=100 if phase == 'A' else 0,
        physical_B_updates=200 if phase == 'B' else 0)


def synthetic_replay():
    """Exercise one full matrix and deliberate invalid operations, without data."""
    matrix = Matrix(); rejected = 0
    def must_reject(operation):
        nonlocal rejected
        try:
            operation()
        except ValueError:
            rejected += 1
        else:
            raise AssertionError('invalid synthetic scheduler operation accepted')
    must_reject(matrix.seal_models)
    must_reject(lambda: matrix.accept_prediction('JS-i2', dict(path='synthetic/x.json', sha256='0'*64)))
    must_reject(matrix.seal_predictions)
    must_reject(lambda: matrix.accept_score(dict(path='synthetic/x.json', sha256='0'*64)))
    must_reject(lambda: matrix.authorize_validation(2))
    for job in schedule():
        metadata = _synthetic_metadata(job, matrix)
        reference = dict(path=f"synthetic/{job['key']}.json", sha256='0'*64)
        wrong = deepcopy(metadata); wrong['identity_context']['inner_repeat'] = 1
        must_reject(lambda: matrix.accept(job['key'], reference, wrong))
        short = deepcopy(metadata); short['production_complete'] = False
        must_reject(lambda: matrix.accept(job['key'], reference, short))
        bad_pool = deepcopy(metadata); bad_pool['identity_context']['pooling_policy'] = 'old-index-add'
        must_reject(lambda: matrix.accept(job['key'], reference, bad_pool))
        matrix.accept(job['key'], reference, metadata)
    model_seal = matrix.seal_models()
    for inner in INNERS:
        assert matrix.authorize_validation(inner)
    must_reject(lambda: matrix.authorize_validation(1))
    must_reject(lambda: matrix.authorize_validation(2, 'pre'))
    must_reject(lambda: matrix.authorize_validation(2, 'post', 'test'))
    must_reject(matrix.seal_models)
    for key in sorted(MODEL_KEYS):
        matrix.accept_prediction(key, dict(path=f'synthetic/pred/{key}.json', sha256='1'*64))
    prediction_seal = matrix.seal_predictions()
    matrix.accept_score(dict(path='synthetic/score.json', sha256='2'*64))
    must_reject(lambda: matrix.accept_score(dict(path='synthetic/score2.json', sha256='2'*64)))
    return dict(passed=True, synthetic_only=True, A_assets=len(matrix.A), B_models=len(matrix.models),
        A_updates=sum(row['updates'] for row in schedule() if row['phase'] == 'A'),
        B_updates=sum(row['updates'] for row in schedule() if row['phase'] == 'B'),
        prediction_blocks=len(matrix.predictions), invalid_operations_rejected=rejected,
        model_seal=model_seal, prediction_seal=prediction_seal, score=matrix.score,
        real_data_reads=0, optimizer_updates=0, CUDA_calls=0,
        outer_repeat_1_permanently_denied=True, validation_pre_permanently_denied=True)
