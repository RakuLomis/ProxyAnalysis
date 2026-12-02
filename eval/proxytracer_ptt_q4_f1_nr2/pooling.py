"""Ordered parent segments: original FP32 products, FP64 sums, one FP32 cast."""
from pathlib import Path

import pandas  # noqa: F401 -- supported native import order
import pyarrow  # noqa: F401
import torch

POOLING_POLICY = 'ordered-parent-segment-fp64-accumulate-v1'
POLICY = dict(pooling_policy=POOLING_POLICY, weights_dtype='float32-original',
    packet_product_dtype='float32-original', accumulator_dtype='float64',
    header_output_dtype='float32', replay_adjoint_dtype='float32-original', packet_microbatch=2048)


def _require(ok, why):
    if not bool(ok):raise ValueError('PTT-NR2 pooling: '+why)


class SegmentPlan:
    """Authenticate reader order; never sort or change the encoder partition."""
    def __init__(self, parent_tensor, n_visits):
        _require(type(n_visits) is int and n_visits > 0, 'positive visit count')
        _require(isinstance(parent_tensor, torch.Tensor) and parent_tensor.ndim == 1
                 and parent_tensor.dtype == torch.long, 'one-dimensional int64 parents')
        parents = parent_tensor.detach().cpu()
        ids, counts = torch.unique_consecutive(parents, return_counts=True)
        _require(torch.equal(ids, torch.arange(n_visits)),
                 'parents must be contiguous increasing segments covering every visit')
        self.n_visits, self.n_packets = n_visits, int(parents.numel())
        stops = counts.cumsum(0).tolist()
        self.bounds = tuple(zip([0]+stops[:-1], stops))

    def accumulator(self):return OrderedPool(self)


class OrderedPool:
    """Differentiable, non-atomic accumulation in original microbatch order."""
    def __init__(self, plan):
        self.plan, self.cursor, self.segment = plan, 0, 0
        self.sums = [None]*plan.n_visits
        self.shape = self.device = None
        self.finished = False

    def add(self, packet_repr, weights, start, stop):
        _require(not self.finished and type(start) is type(stop) is int and start == self.cursor
                 and start < stop <= self.plan.n_packets, 'complete ordered nonoverlapping chunks')
        _require(packet_repr.ndim == 2 and packet_repr.dtype == torch.float32
                 and packet_repr.shape[0] == stop-start, 'FP32 packet matrix matching chunk')
        _require(weights.dtype == torch.float32 and weights.device == packet_repr.device
                 and tuple(weights.shape) in ((stop-start,), (stop-start, 1)), 'original FP32 local weights')
        shape, device = packet_repr.shape[1], packet_repr.device
        _require(self.shape is None or (shape == self.shape and device == self.device), 'stable representation width/device')
        self.shape, self.device = shape, device
        # Multiplication MUST precede promotion; no FP64 reciprocal or product.
        product = packet_repr * weights.reshape(-1, 1)
        while self.segment < self.plan.n_visits:
            lo, hi = self.plan.bounds[self.segment]
            if lo >= stop:break
            part = product[max(lo, start)-start:min(hi, stop)-start].to(torch.float64).sum(dim=0)
            old = self.sums[self.segment]
            self.sums[self.segment] = part if old is None else old + part
            if hi > stop:break
            self.segment += 1
        self.cursor = stop
        return self

    def finish(self):
        _require(not self.finished and self.cursor == self.plan.n_packets
                 and all(value is not None for value in self.sums), 'all parent packets required before final cast')
        self.finished = True
        return torch.stack(self.sums).to(torch.float32)


def replay_adjoint(visit_gradient, weights, parent):
    """Original FP32 w*g, matching the retained graph's cast backward."""
    _require(visit_gradient.dtype == weights.dtype == torch.float32 and parent.dtype == torch.long
             and parent.ndim == 1 and weights.numel() == parent.numel()
             and visit_gradient.device == weights.device == parent.device, 'FP32 same-device replay operands')
    return weights.reshape(-1, 1) * visit_gradient[parent]


def _fixture(device):
    from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
    ci = torch.tensor([0, 1, 1, 2, 2, 2, 3, 3, 4, 4, 4, 4, 5, 5, 5, 6, 6, 6], device=device)
    cv = torch.tensor([0, 1, 1, 2, 3, 3, 4], device=device)
    weights, _, _ = packet_visit_weights(ci, cv, 5)  # default original FP32
    packet = torch.arange(18*5, device=device, dtype=torch.float32).reshape(18, 5)/17-2
    packet[:, 0] = 0;packet[8:11, 0] = torch.tensor([1e8, 1., -1e8], device=device)
    packet[:, 1] = 3.;packet[:, 2] = 0.  # constant / naturally absent expert coordinate
    packet[:8, 3] = 0.;packet[15:, 4] = 0.
    return packet, weights, cv[ci]


def _check_case(device, guard=lambda: None):
    packet, weights, parents = _fixture(device)
    plan = SegmentPlan(parents, 5);reference_product = packet.cpu()*weights.cpu()[:, None]
    reference = torch.stack([reference_product[lo:hi].double().sum(0) for lo, hi in plan.bounds]).float()
    device_product = packet*weights[:, None]
    device_reference = torch.stack([device_product[lo:hi].double().sum(0) for lo, hi in plan.bounds]).float()
    g = torch.arange(25, device=device, dtype=torch.float32).reshape(5, 5)/13-1
    runs, vjp_errors = [], []
    for _ in range(3):  # pre-registered fixed replay count, no optimizer
        guard();x = packet.detach().clone().requires_grad_(True);pool = plan.accumulator()
        for start in range(0, len(x), 4):
            stop = min(start+4, len(x));pool.add(x[start:stop], weights[start:stop], start, stop)
        _require(all(value.dtype == torch.float64 for value in pool.sums), 'FP64 internal sums')
        output = pool.finish();output.backward(g)
        adjoint = replay_adjoint(g, weights, parents)
        _require(torch.equal(x.grad.view(torch.int32), adjoint.view(torch.int32)), 'retained VJP equals original FP32 w*g bitwise')
        torch.testing.assert_close(output.cpu(), reference, atol=0., rtol=0.)
        torch.testing.assert_close(output, device_reference, atol=0., rtol=0.)
        _require(output.dtype == torch.float32 and torch.isfinite(output).all(), 'finite FP32 output')
        runs.append(output.detach().cpu());vjp_errors.append(float((x.grad-adjoint).abs().max()))
    _require(all(torch.equal(runs[0].view(torch.int32), value.view(torch.int32)) for value in runs[1:]),
             'three fixed replays bitwise equal')
    mass = torch.stack([weights[lo:hi].double().sum() for lo, hi in plan.bounds])
    torch.testing.assert_close(mass, torch.ones_like(mass), atol=1e-7, rtol=0.)
    return dict(device=str(device), passed=True, replays=3, repeat_bitwise_equal=True,
        forward_cpu_fp64_max_abs=float((runs[0]-reference).abs().max()),
        forward_device_fp64_max_abs=float((runs[0]-device_reference.cpu()).abs().max()), vjp_max_abs=vjp_errors,
        packet_product_dtype='float32', accumulator_dtype='float64', output_dtype='float32',
        visits=5, packet_lengths=[hi-lo for lo, hi in plan.bounds], microbatch=4, tail_packets=2,
        singleton_and_unequal_segments=True, multiple_connections=True, parent_crosses_microbatch=True,
        parents_absent_in_local_chunks=True, zero_and_constant_and_cancellation=True,
        missing_expert_zero_coordinate=True, original_weight_mass_max_abs=float((mass-1).abs().max()))


def synthetic_acceptance(clock, home):
    """Root-dispatched CUDA R1 only; never reads real data or updates parameters."""
    from eval.proxytracer_ptt_full import common as c
    clock.guard();_require(torch.cuda.is_available(), 'CUDA required for registered local acceptance')
    result = _check_case(torch.device('cuda:0'), clock.guard)
    result.update(policy=POLICY, real_numeric_reads=0, physical_disposable_updates=0,
                  production_endpoint=False, local_operator_only=True)
    return c.put(Path(home)/'complete.json', result)
