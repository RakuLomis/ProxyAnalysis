"""Independent closed-form score checks, including underflow-safe CE."""
from math import log
from pathlib import Path
import json
import numpy as np
from .scoring import _rows_metrics,score_module


def run():
    labels=[str(i) for i in range(5)]
    scope=dict(classes=labels,label='domain')
    book={f's{i}':dict(domain=str(i%5),content_id=f'u{i}') for i in range(30)}
    rows=[dict(session_id=f's{i}',logits=[0.]*5,probabilities=[.2]*5) for i in range(30)]
    uniform=_rows_metrics(rows,scope,book)
    assert abs(uniform['CE']-log(5))<1e-12 and abs(uniform['Brier']-.8)<1e-12
    assert abs(uniform['macro_F1']-1/15)<1e-12 and uniform['accuracy']==.2
    extreme=[dict(session_id=f's{i}',logits=[1000.]+[-1000.]*4,probabilities=[1.,0.,0.,0.,0.]) for i in range(30)]
    result=_rows_metrics(extreme,scope,book)
    assert result['CE']==1600 and abs(result['Brier']-1.6)<1e-12
    try:score_module({},scope,[],None,Path('.'),pipeline_state=True)
    except RuntimeError:pass
    else:raise AssertionError('boolean score seal accepted')
    return dict(passed=True,cases=3,real_data_read=0,training_runs=0,CE_underflow_clipping=False)


if __name__=='__main__':
    value=run()
    out=Path(__file__).resolve().parents[2]/'outputs/proxytracer-ptt-full/q2/run-01/engineering/scoring-synthetic.json'
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf8') as f:json.dump(value,f,indent=2)
    print(value)
