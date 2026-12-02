from pathlib import Path
from time import monotonic
import pytest


def test_fit_exact_scientific_reuse():
    here=Path(__file__).resolve().parent
    assert (here/'fit.py').read_bytes()==(here.parent/'proxytracer_ptt_q4_f1_o1/fit.py').read_bytes()


def test_budget_admission_and_stops():
    from .runtime import Clock,POLICY
    clock=Clock.__new__(Clock);clock.initial=1273.726944;clock.anchor=monotonic()
    clock.remaining_A=100;clock.remaining_B=600
    clock.rates=dict(A=17.259793399833143,B=1.888568399939686)
    clock.forecast=8640;clock.guard=lambda:None
    assert 6033 < clock.admission() < 6034
    clock.initial=9000
    with pytest.raises(TimeoutError):clock.admission()
    assert POLICY['hard_seconds']==10800 and POLICY['reserve_seconds']==300
    assert POLICY['production_authorized'] and POLICY['test_numeric_authorized']
    assert not POLICY['test_pre_authorized'] and not POLICY['other_H_or_U_authorized']


def test_control_requires_lr():
    from .scheduler import synthetic_replay
    r=synthetic_replay()
    assert r['passed'] and set(r['model_seal']['models'])=={'JS','JP','LR'}
    assert r['model_seal']['production_A_updates']==100
    assert r['model_seal']['production_B_updates']==600
