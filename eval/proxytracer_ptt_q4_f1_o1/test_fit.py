"""No-data CPU tests of final90 identities and three-batch B100 accounting."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import ast
import pytest
from . import fit


def reader(arm='Full-P'):
    rows = [dict(session_id=f'synthetic-{url}-{rep}', content_id=f'content-{url}',
                 protocol='vless', repetition=rep)
            for url in range(30) for rep in (2, 3, 4)]
    return SimpleNamespace(inner_repeat=None, train=rows, arm=arm,
        scope=dict(id='S1-DOM-vless-1', classes=['a', 'b', 'c', 'd', 'e']))


def fixture(phase='A', engineering=False, steps=3, arm=None):
    r = reader(arm or ('Full-P' if phase == 'A' else 'Full-SUP'))
    codec = dict(train_post_ids=sorted(row['session_id'] for row in r.train))
    scale = dict(synthetic='stat178'); statistics = dict(synthetic='fixed-population')
    source = dict(source_sha256='a'*64)
    refs = dict(training_numeric_sides=['pre', 'post'] if phase == 'A' else ['post'],
                stat_scale_sha256=fit.c.digest(scale))
    context = fit._context(r, fit.RECIPE, fit.SEED, phase, codec, scale, statistics,
        dict(path='synthetic/statistics.json', sha256='b'*64), refs, source,
        engineering, steps if engineering else None)
    if phase == 'B': context['initialization'] = None
    complete = dict(passed=True, schema=f'PTT-Q4-F1-O1-{phase}-complete-v1',
        identity_context=context, identity_sha256=fit.c.digest(context), production_complete=not engineering,
        physical_A_updates=(steps if engineering else 100) if phase == 'A' else 0,
        physical_B_updates=(steps if engineering else 300) if phase == 'B' else 0)
    return complete, r, codec, statistics, scale, source


def test_final_role_and_model_policy():
    assert fit.SNAPSHOT_SCHEMA == 'typed_q4_f1_o1'
    assert fit.A_SCHEMA == 'PTT-Q4-F1-O1-A-identity-v1'
    assert fit.B_SCHEMA == 'PTT-Q4-F1-O1-B-identity-v1'
    assert (fit.TRAIN_VISITS, fit.B_BATCHES, fit.A_STEPS, fit.B_STEPS) == (90, 3, 100, 300)
    assert fit.TRAINING_ROLE == 'outer-final90'
    assert fit.train_step_fusion.__module__ == 'eval.proxytracer_ptt_q4_f1_nr2.trainer'
    assert fit.READOUT == 'PTT128-STAT178-fusion192-direct-stat-NR2-v1'
    assert fit.POOLING_POLICY == 'ordered-parent-segment-fp64-accumulate-v1'


@pytest.mark.parametrize('phase', ['A', 'B'])
def test_complete_final_program_qualification(phase):
    complete, *_ = fixture(phase)
    fit._identity_policy(complete['identity_context'], phase)
    fit._qualification(complete, complete['identity_context'], phase, 'production')


@pytest.mark.parametrize('phase', ['A', 'B'])
def test_engineering_is_not_production(phase):
    complete, *_ = fixture(phase, True)
    fit._identity_policy(complete['identity_context'], phase)
    fit._qualification(complete, complete['identity_context'], phase, 'engineering')
    with pytest.raises(RuntimeError):
        fit._qualification(complete, complete['identity_context'], phase, 'production')


@pytest.mark.parametrize('phase,count', [('A', 99), ('A', 101), ('B', 200), ('B', 299), ('B', 301)])
def test_reject_old_or_incomplete_production_count(phase, count):
    complete, *_ = fixture(phase)
    complete['physical_'+phase+'_updates'] = count
    with pytest.raises(RuntimeError):
        fit._qualification(complete, complete['identity_context'], phase, 'production')


@pytest.mark.parametrize('key,value', [
    ('inner_repeat', 2), ('inner_repeat', 1), ('training_role', 'inner60'),
    ('train_visit_count', 60), ('batches_per_B_epoch', 2), ('seed', 20261113),
    ('schema', 'PTT-Q4-F1-NR2-B-identity-v1'), ('scope_id', 'S1-URL-vless-1'),
    ('model', 'header128'), ('pooling_policy', 'old-index-add'),
    ('learning_rate', .0003), ('microbatch', 1024), ('weight_decay', .001),
])
def test_reject_cross_role_or_changed_policy(key, value):
    complete, *_ = fixture('B')
    context = complete['identity_context']; context[key] = value
    with pytest.raises(RuntimeError): fit._identity_policy(context, 'B')


def test_unique_ninety_ids_required():
    complete, *_ = fixture('B'); context = complete['identity_context']
    context['train_ids'] = context['train_ids'][:60]
    with pytest.raises(RuntimeError): fit._identity_policy(context, 'B')
    complete, *_ = fixture('B'); context = complete['identity_context']
    context['train_ids'][-1] = context['train_ids'][0]
    with pytest.raises(RuntimeError): fit._identity_policy(context, 'B')


def test_no_pre_in_B_input_identity():
    complete, *_ = fixture('B')
    complete['identity_context']['input_references']['training_numeric_sides'] = ['pre', 'post']
    with pytest.raises(RuntimeError): fit._identity_policy(complete['identity_context'], 'B')


def test_validate_A_same_final_role_and_engineering_purpose():
    full, r, codec, stats, scale, source = fixture('A')
    assert fit.validate_a_identity(full, r, fit.RECIPE, fit.SEED, codec, stats, scale, source)
    short, r, codec, stats, scale, source = fixture('A', True)
    with pytest.raises(RuntimeError):
        fit.validate_a_identity(short, r, fit.RECIPE, fit.SEED, codec, stats, scale, source)
    assert fit.validate_a_identity(short, r, fit.RECIPE, fit.SEED, codec, stats, scale, source, engineering=True)
    r.inner_repeat = 2
    with pytest.raises(RuntimeError):
        fit.validate_a_identity(short, r, fit.RECIPE, fit.SEED, codec, stats, scale, source, engineering=True)


@pytest.mark.parametrize('steps,epoch,partial', [(1,0,True), (2,0,True), (3,1,False), (4,1,True), (6,2,False)])
def test_three_batch_engineering_progress(steps, epoch, partial):
    assert fit.validate_snapshot_progress(dict(completed_steps=steps, epoch=epoch, partial_epoch=partial),
        'engineering-final', dict(physical_B_updates=steps))


@pytest.mark.parametrize('steps,epoch,partial,key', [
    (200,100,False,'100'), (2,1,False,'1'), (3,1,True,'engineering-final'),
    (3,0,True,'engineering-final'), (0,0,False,'engineering-final'),
    (300,100,True,'100'), (301,100,False,'100'), (True,0,True,'engineering-final'),
])
def test_reject_old_two_batch_or_invalid_snapshot_progress(steps, epoch, partial, key):
    with pytest.raises(RuntimeError):
        fit.validate_snapshot_progress(dict(completed_steps=steps, epoch=epoch, partial_epoch=partial),
            key, dict(physical_B_updates=steps))


@pytest.mark.parametrize('epoch', [1,10,100])
def test_production_snapshot_epoch(epoch):
    assert fit.validate_snapshot_progress(dict(completed_steps=3*epoch, epoch=epoch, partial_epoch=False),
        str(epoch), dict(physical_B_updates=300))


def test_program_preflight_requires_final90(monkeypatch):
    # This is only a boolean eligibility stub. No CUDA API or model is executed.
    monkeypatch.setattr(fit.torch.cuda, 'is_available', lambda: True)
    r = reader('Full-SUP')
    fit._program(r, fit.RECIPE, fit.SEED, 'B', False, None)
    fit._program(r, fit.RECIPE, fit.SEED, 'B', True, 3)
    with pytest.raises(RuntimeError): fit._program(r, fit.RECIPE, fit.SEED, 'A', True, 3)
    r.inner_repeat = 2
    with pytest.raises(RuntimeError): fit._program(r, fit.RECIPE, fit.SEED, 'B', True, 3)
    r.inner_repeat = None; r.train = r.train[:60]
    with pytest.raises(RuntimeError): fit._program(r, fit.RECIPE, fit.SEED, 'B', True, 3)


def test_preserved_scientific_helpers():
    here = Path(fit.__file__)
    old = ast.parse((here.parents[1]/'proxytracer_ptt_q4_f1_nr2_full/fit.py').read_text())
    new = ast.parse(here.read_text())
    funcs = lambda tree: {node.name: ast.dump(node, include_attributes=False) for node in tree.body if isinstance(node, ast.FunctionDef)}
    before, after = funcs(old), funcs(new)
    unchanged = ['state', 'build_fixed_fusion_model', 'views', 'validate_scale', '_targets', '_head_state',
        '_head_frozen', '_audits', '_coordinate_files', '_initialize', 'training_eval']
    assert all(before[name] == after[name] for name in unchanged)


def synthetic_acceptance():
    """A root-callable, no-CUDA/no-file-read identity and count smoke check."""
    count = 0
    for phase in ('A', 'B'):
        for eng in (False, True):
            complete, r, codec, stats, scale, source = fixture(phase, eng)
            fit._identity_policy(complete['identity_context'], phase)
            fit._qualification(complete, complete['identity_context'], phase, 'engineering' if eng else 'production')
            count += 1
    assert fit.validate_snapshot_progress(dict(completed_steps=3, epoch=1, partial_epoch=False),
        'engineering-final', dict(physical_B_updates=3))
    return dict(passed=True, synthetic_only=True, positive_identity_checks=count,
        engineering_B_three_steps_one_complete_epoch=True,
        train_visits=90, B_batches_per_epoch=3, A_updates=100, B_updates=300,
        real_data_reads=0, model_loads=0, CUDA_calls=0, optimizer_updates=0)
