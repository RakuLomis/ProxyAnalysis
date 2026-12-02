from . import runtime as r
import pytest


def test_pilot_is_not_production():
    assert r.POLICY['hard_seconds']==3600 and r.POLICY['reserve_seconds']==300
    assert not r.POLICY['production_authorized'] and not r.POLICY['validation_numeric_authorized']
    assert not r.POLICY['outer_test_authorized']


def test_progress_explicit_nonproduction_field_is_compatible(monkeypatch):
    clock=object.__new__(r.Clock)
    clock.hard,clock.reserve=3600,300
    clock.guard=lambda:None;clock.activity=lambda:12.
    written=[]
    monkeypatch.setattr(r.c,'put',lambda path,value,replace=False:written.append(value))
    clock.progress('synthetic',production_authorized=False,stage_detail='fixture')
    assert written[0]['production_authorized'] is False and written[0]['activity_seconds']==12.
    with pytest.raises(RuntimeError):clock.progress('synthetic',production_authorized=True)


def test_guard_preserves_closeout_reserve(monkeypatch,tmp_path):
    monkeypatch.setattr(r,'OUT',tmp_path)
    clock=object.__new__(r.Clock);clock.hard,clock.reserve=3600,300
    clock.closing=False;clock.activity=lambda:3301.
    with pytest.raises(TimeoutError):clock.guard()
    clock.closing=True;clock.guard()
    clock.activity=lambda:3600.
    with pytest.raises(TimeoutError):clock.guard()
