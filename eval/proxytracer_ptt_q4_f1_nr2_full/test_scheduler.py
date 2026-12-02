"""CPU-only matrix/identity/barrier checks; no real data or CUDA dependencies."""
from copy import deepcopy
import json
import pytest
from .scheduler import (
    Matrix, schedule, plan, synthetic_replay, _synthetic_metadata,
    MODEL_SCHEMA, PREDICTION_SCHEMA, MODEL_KEYS, READOUT, POOLING_POLICY,
)


def _ref(key='x'):
    return dict(path=f'synthetic/{key}.json', sha256='a'*64)


def _all_models():
    matrix = Matrix()
    for job in schedule():
        matrix.accept(job['key'], _ref(job['key']), _synthetic_metadata(job, matrix))
    return matrix


def test_fixed_matrix_and_barriers():
    value = synthetic_replay()
    assert value['passed'] and value['A_assets'] == 3 and value['B_models'] == 6
    assert value['A_updates'] == 300 and value['B_updates'] == 1200
    assert value['invalid_operations_rejected'] == 37
    assert value['model_seal']['schema'] == MODEL_SCHEMA
    assert value['prediction_seal']['schema'] == PREDICTION_SCHEMA
    assert value['real_data_reads'] == value['optimizer_updates'] == value['CUDA_calls'] == 0
    assert json.loads(json.dumps(value)) == value


def test_schedule_identity_and_fresh_copies():
    rows = schedule()
    assert rows == plan()
    assert len(rows) == len({row['key'] for row in rows}) == 9
    for inner in (2, 3, 4):
        part = [row for row in rows if row['inner_repeat'] == inner]
        assert [row['phase'] for row in part] == ['A', 'B', 'B']
        assert [row['updates'] for row in part] == [100, 200, 200]
    rows[0]['inner_repeat'] = 1
    assert schedule()[0]['inner_repeat'] == 2


@pytest.mark.parametrize('key,value', [
    ('scope_id', 'S1-DOM-shadowsocks-1'), ('inner_repeat', 1), ('seed', 42),
    ('model', READOUT+'-old'), ('pooling_policy', POOLING_POLICY+'-old'),
    ('engineering', True), ('engineering_override', True), ('step_limit', 3),
    ('representation', 128), ('microbatch', 1024), ('execution', 'retain'),
    ('clip_norm', 10.), ('weight_decay', 0.), ('learning_rate', .001),
    ('epochs', 50), ('points', [50, 100]), ('arm', 'Full-SUP'),
])
def test_invalid_identity_rejected(key, value):
    matrix = Matrix(); job = schedule()[0]
    metadata = _synthetic_metadata(job, matrix)
    metadata['identity_context'][key] = value
    with pytest.raises(ValueError): matrix.accept(job['key'], _ref(), metadata)
    assert not matrix.A and not matrix.models


def test_order_and_phase_counts_rejected():
    matrix = Matrix(); first, second = schedule()[:2]
    with pytest.raises(ValueError):
        matrix.accept(second['key'], _ref(), _synthetic_metadata(second, matrix))
    metadata = _synthetic_metadata(first, matrix)
    metadata['physical_A_updates'] = 99
    with pytest.raises(ValueError): matrix.accept(first['key'], _ref(), metadata)
    metadata['physical_A_updates'] = 100; metadata['physical_B_updates'] = 1
    with pytest.raises(ValueError): matrix.accept(first['key'], _ref(), metadata)


def test_paired_b_own_complete_a_and_post_no_a():
    matrix = Matrix(); first, js, jp = schedule()[:3]
    matrix.accept(first['key'], _ref(first['key']), _synthetic_metadata(first, matrix))
    bad = _synthetic_metadata(js, matrix); bad['identity_context']['initialization'] = _ref(first['key'])
    with pytest.raises(ValueError): matrix.accept(js['key'], _ref(js['key']), bad)
    matrix.accept(js['key'], _ref(js['key']), _synthetic_metadata(js, matrix))
    bad = _synthetic_metadata(jp, matrix); bad['identity_context']['initialization'] = _ref('other-fold-A')
    with pytest.raises(ValueError): matrix.accept(jp['key'], _ref(jp['key']), bad)


def test_global_model_barrier_and_no_outer_or_pre():
    matrix = Matrix()
    for action in (matrix.seal_models, lambda: matrix.authorize_validation(2),
                   lambda: matrix.accept_prediction('JS-i2', _ref()), matrix.seal_predictions,
                   lambda: matrix.accept_score(_ref())):
        with pytest.raises(ValueError): action()
    matrix = _all_models(); matrix.seal_models()
    for inner in (2, 3, 4): assert matrix.authorize_validation(inner)
    for args in ((1,), (5,), (2, 'pre'), (2, 'post', 'train'), (2, 'post', 'test')):
        with pytest.raises(ValueError): matrix.authorize_validation(*args)
    with pytest.raises(ValueError): matrix.seal_models()


def test_all_accepted_but_unsealed_rejects_duplicates_cleanly():
    matrix = _all_models(); job = schedule()[-1]
    with pytest.raises(ValueError):
        matrix.accept(job['key'], _ref(), _synthetic_metadata(job, matrix))


def test_prediction_barrier_and_unique_score():
    matrix = _all_models(); matrix.seal_models()
    for key in sorted(MODEL_KEYS):
        with pytest.raises(ValueError): matrix.accept_score(_ref())
        matrix.accept_prediction(key, _ref(key))
    with pytest.raises(ValueError): matrix.accept_prediction('JS-i2', _ref())
    matrix.seal_predictions(); matrix.accept_score(_ref('scores'))
    with pytest.raises(ValueError): matrix.accept_score(_ref('scores2'))
    with pytest.raises(ValueError): matrix.accept_prediction('JS-i2', _ref())
    with pytest.raises(ValueError): matrix.seal_predictions()


def test_caller_mutations_cannot_rewrite_accepted_references_or_seals():
    matrix = Matrix(); first = schedule()[0]
    reference = _ref(first['key'])
    matrix.accept(first['key'], reference, _synthetic_metadata(first, matrix))
    reference['path'] = 'changed.json'
    assert matrix.A[first['key']]['path'] != reference['path']
    matrix = _all_models(); seal = matrix.seal_models()
    seal['models']['JS-i2']['path'] = 'changed.json'
    assert matrix.model_seal['models']['JS-i2']['path'] != 'changed.json'


@pytest.mark.parametrize('reference', [
    dict(path='../outside.json', sha256='a'*64), dict(path='/root/x.json', sha256='a'*64),
    dict(path='C:/x.json', sha256='a'*64), dict(path='..\\outside.json', sha256='a'*64),
    dict(path='x.json', sha256='not-a-hash'), dict(path='x.json', sha256='A'*64),
    dict(path='x.json', sha256='a'*64, extra=True),
])
def test_invalid_reference_rejected(reference):
    matrix = Matrix(); first = schedule()[0]
    with pytest.raises(ValueError):
        matrix.accept(first['key'], reference, _synthetic_metadata(first, matrix))


def test_unregistered_outer_endpoint_cannot_be_accepted():
    matrix = Matrix(); job = deepcopy(schedule()[0]); job['key'] = 'A-i1'; job['inner_repeat'] = 1
    with pytest.raises(ValueError): matrix.accept(job['key'], _ref(), _synthetic_metadata(job, matrix))
