import json
from .scheduler import synthetic_replay,schedule


def test_fixed_matrix_and_barriers():
    value=synthetic_replay()
    assert value['passed'] and value['A_assets']==3 and value['B_models']==6
    assert value['A_updates']==300 and value['B_updates']==1200
    assert value['invalid_operations_rejected']==22
    assert json.loads(json.dumps(value))==value


def test_schedule_identity():
    rows=schedule()
    assert len(rows)==len({r['key'] for r in rows})==9
    for inner in (2,3,4):
        part=[r for r in rows if r['inner_repeat']==inner]
        assert [r['phase'] for r in part]==['A','B','B']
