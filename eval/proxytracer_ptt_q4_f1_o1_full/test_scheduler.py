from .scheduler import Matrix,schedule,synthetic_replay,MODEL_SCHEMA,PREDICTION_SCHEMA


def test_full_barriers():
    r=synthetic_replay()
    assert r['passed'] and r['A_updates']==100 and r['B_updates']==600
    assert r['model_seal']['schema']==MODEL_SCHEMA
    assert r['predictions']['schema']==PREDICTION_SCHEMA
    assert r['real_data_reads']==r['CUDA_calls']==r['optimizer_updates']==0


def test_fixed_schedule():
    rows=schedule()
    assert [v['key'] for v in rows]==['A','JS','JP']
    assert [v['updates'] for v in rows]==[100,300,300]
    rows[0]['updates']=1
    assert schedule()[0]['updates']==100
