"""RCA1 clock and process-local binding of the existing receipt helpers."""
from datetime import datetime
from pathlib import Path
import time

from eval.paired_conditional_spectral_transport_pcst1 import common as c


ROOT = c.ROOT
CODE = Path(__file__).absolute().parent
OUT = ROOT / 'outputs/pcst-connection-crps-audit/run-01'
DOC = ROOT / 'docs/pcst-connection-crps-audit'
PLAN = ROOT / 'plan/PCST1-RCA1-connection-crps-audit-and-objective-alignment-plan-20261106.md'
OLD = ROOT / 'outputs/paired-conditional-spectral-transport-pcst1/run-01'
START = '2026-11-06T17:37:35+08:00'
HARD, EXPECTED, RESERVE = 3600, 2880, 300


def bind():
    """Use the frozen helpers in this process without writing to PCST1 paths."""
    c.require(c.OUT in (OLD, OUT), 'receipt helper can only bind from original PCST1 or RCA1')
    c.OUT, c.DOC, c.PLAN = OUT, DOC, PLAN
    c._io.OUT, c._io.DOC, c._io.PLAN = OUT, DOC, PLAN
    return c


class Clock(c.Clock):
    def __init__(self, attempt):
        self.attempt = attempt
        self.prelaunch = time.time() - datetime.fromisoformat(START).timestamp()
        c.require(self.prelaunch >= 0, 'registered RCA1 start precedes process launch')
        self.start = time.monotonic()
        self.closing = False
        self.phases = []
        c._io.initialize(self)

    def guard(self):
        if self.activity() >= (HARD if self.closing else HARD - RESERVE):
            raise TimeoutError('RCA1 hard limit or reserved closeout')
        if not self.closing and c.fs(OUT / 'control/stop-request.json').exists():
            raise InterruptedError('RCA1 requested safe stop')

    def checkpoint(self, stage, **fields):
        c.write(self.attempt / 'progress.json', dict(experiment='PCST1-RCA1', stage=stage,
                cumulative_activity_seconds=self.activity(), hard_seconds=HARD,
                expected_seconds=EXPECTED, reserve_seconds=RESERVE, **fields))


def start(attempt):
    bind()
    clock = Clock(attempt)
    c.ensure_directory(attempt.parent)
    c.fs(attempt).mkdir(exist_ok=False)
    return clock


def numeric_runtime():
    import os
    import pandas
    import pyarrow
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    import torch

    c.require(torch.cuda.is_available(), 'RCA1 production replay requires CUDA64')
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.cuda.reset_peak_memory_stats()
    return torch, dict(pandas=pandas.__version__, arrow=pyarrow.__version__,
                       torch=torch.__version__, cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(0))
