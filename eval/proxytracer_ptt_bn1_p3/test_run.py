"""No-data scheduling/role/barrier contracts for the finite P3 controller."""
from .run import schedule,METHODS
from .runtime import POLICY


def test_declared_matrix():
    jobs=schedule()
    assert len(jobs)==9 and len({x['key'] for x in jobs})==9
    assert sum(x['updates'] for x in jobs if x['phase']=='A')==300
    assert sum(x['updates'] for x in jobs if x['phase']=='B')==1200
    for inner in (2,3,4):
        role=[x for x in jobs if x['inner']==inner]
        assert [x['phase'] for x in role]==['A','B','B']
        assert [x['method'] for x in role]==['FP','FS','FP']
    assert METHODS=={'FS':'Full-SUP','FP':'Full-P'}


def test_resource_contract():
    assert POLICY['hard_seconds']==18000 and POLICY['forecast_seconds']==14400
    assert POLICY['reserve_seconds']==300 and POLICY['inherited_activity_seconds']==1563.403191
    assert not POLICY['outer_test_authorized']


def test_A_uses_asset_verifier(monkeypatch):
    from . import run
    sentinel={'passed':True,'phase':'A'}
    monkeypatch.setattr(run,'verify_a_endpoint',lambda ref,guard:sentinel)
    assert run.verify_completed({'path':'unused','sha256':'0'*64},'A') is sentinel
