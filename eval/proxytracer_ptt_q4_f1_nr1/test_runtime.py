from types import SimpleNamespace
import pytest
from . import runtime,run


def test_inherited_finite_scope():
    p=runtime.POLICY
    assert p['inherited_activity_seconds']==1824.346673
    assert p['hard_seconds']==3600 and p['reserve_seconds']==300
    assert p['maximum_registered_sequences']==1 and p['maximum_disposable_optimizer_updates']==4
    assert not p['production_authorized'] and not p['validation_numeric_authorized'] and not p['outer_test_authorized']


def test_diagnostic_sequence_cannot_silently_restart(tmp_path,monkeypatch):
    monkeypatch.setattr(run,'OUT',tmp_path/'out')
    monkeypatch.setattr(run.c,'ROOT',tmp_path)
    monkeypatch.setattr(run.c,'OUT',tmp_path/'out')
    clock=SimpleNamespace(activity=lambda:12.)
    ref=run.register_sequence(clock,{'path':'synthetic-p0','sha256':'0'*64})
    assert run.c.read(tmp_path/ref['path'])['maximum_optimizer_updates']==4
    with pytest.raises(RuntimeError):run.register_sequence(clock,{'path':'synthetic-p0','sha256':'0'*64})


def test_reserved_closeout_budget(tmp_path,monkeypatch):
    monkeypatch.setattr(runtime,'OUT',tmp_path/'out')
    clock=object.__new__(runtime.Clock)
    clock.hard,clock.reserve=3600,300;clock.closing=False
    clock.activity=lambda:3301.
    with pytest.raises(TimeoutError):clock.guard()
    clock.closing=True;clock.guard()
