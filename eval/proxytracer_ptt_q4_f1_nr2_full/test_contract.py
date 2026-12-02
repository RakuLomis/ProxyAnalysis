"""No-data checks of fit equivalence, forecast policy and synthetic scoring."""
from pathlib import Path
from time import monotonic
import pytest


def test_only_fit_imports_changed():
    root = Path(__file__).resolve().parents[2]
    text = (root/'eval/proxytracer_ptt_q4_f1_nr2/fit.py').read_text()
    for short, long in [('from .model import (', 'from eval.proxytracer_ptt_q4_f1_nr2.model import ('),
        ('from .trainer import train_step_fusion', 'from eval.proxytracer_ptt_q4_f1_nr2.trainer import train_step_fusion'),
        ('from .pooling import POOLING_POLICY', 'from eval.proxytracer_ptt_q4_f1_nr2.pooling import POOLING_POLICY')]:
        text = text.replace(short, long)
    assert text == (Path(__file__).parent/'fit.py').read_text()


def test_budget_equation_and_gate():
    from .runtime import Clock, POLICY
    clock = Clock.__new__(Clock)
    clock.initial = 4626.754317; clock.anchor = monotonic()
    clock.hard = 18000; clock.reserve = 300; clock.forecast = 14400; clock.closing = False
    clock.remaining_A = 300; clock.remaining_B = 1200
    clock.rates = dict(A=11.23021119972691, B=1.7742237001657486)
    clock.guard = lambda: None
    value = clock.admission()
    assert 12949 < value < 12950
    clock.initial = 14500
    with pytest.raises(TimeoutError): clock.admission()
    assert POLICY['outer_test_authorized'] is False and POLICY['reserve_seconds'] == 300


def test_synthetic_scores_only():
    from .evaluation import synthetic_scoring_acceptance
    value = synthetic_scoring_acceptance()
    assert value['passed'] and value['optimizer_updates'] == value['real_data_reads'] == 0
