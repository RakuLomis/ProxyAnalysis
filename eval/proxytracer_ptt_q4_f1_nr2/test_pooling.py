"""CPU operator checks; CUDA acceptance is dispatched once by the NR2 root."""
import pandas  # noqa: F401 -- supported native import order
import pyarrow  # noqa: F401
import pytest
import torch

from .pooling import SegmentPlan, POLICY, _check_case, _fixture


def test_cpu_reference_adjoint_fixed_replays_and_metadata():
    result = _check_case(torch.device('cpu'))
    assert result['repeat_bitwise_equal'] and result['replays'] == 3
    assert result['forward_cpu_fp64_max_abs'] == 0.
    assert result['vjp_max_abs'] == [0., 0., 0.]
    assert POLICY['packet_product_dtype'] == 'float32-original'
    assert POLICY['accumulator_dtype'] == 'float64'


@pytest.mark.parametrize('parents,visits', [([0, 1, 0], 2), ([1, 1], 2), ([0, 2], 3), ([], 1), ([0, 1], 1)])
def test_layout_rejected_without_reordering(parents, visits):
    with pytest.raises(ValueError, match='contiguous'):
        SegmentPlan(torch.tensor(parents, dtype=torch.long), visits)


def test_rank_and_dtype_rejected():
    with pytest.raises(ValueError):SegmentPlan(torch.tensor([0.]), 1)
    with pytest.raises(ValueError):SegmentPlan(torch.tensor([[0]]), 1)


def test_incomplete_duplicate_and_out_of_order_chunks_rejected():
    packet, weights, parents = _fixture('cpu');pool = SegmentPlan(parents, 5).accumulator()
    with pytest.raises(ValueError):pool.finish()
    with pytest.raises(ValueError):pool.add(packet[1:4], weights[1:4], 1, 4)
    pool.add(packet[:4], weights[:4], 0, 4)
    with pytest.raises(ValueError):pool.add(packet[:4], weights[:4], 0, 4)
    with pytest.raises(ValueError):pool.finish()
    with pytest.raises(ValueError):pool.add(packet[4:8].double(), weights[4:8], 4, 8)
    with pytest.raises(ValueError):pool.add(packet[4:8], weights[4:8].double(), 4, 8)
    pool.add(packet[4:], weights[4:, None], 4, len(packet));assert pool.finish().dtype == torch.float32
    with pytest.raises(ValueError):pool.finish()


def test_fp32_product_is_rounded_before_promotion_and_final_cast_is_once():
    packet = torch.tensor([[.1], [.1], [.1]], requires_grad=True)
    weights = torch.full((3,), 1/3)
    pool = SegmentPlan(torch.zeros(3, dtype=torch.long), 1).accumulator()
    pool.add(packet[:1], weights[:1], 0, 1);pool.add(packet[1:], weights[1:], 1, 3)
    product = packet.detach()*weights[:, None]
    assert torch.equal(pool.sums[0], product.double().sum(0))
    assert not torch.equal(pool.sums[0], (packet.detach().double()*weights.double()[:, None]).sum(0))
    assert torch.equal(pool.finish(), product.double().sum(0, keepdim=True).float())


def test_cross_microbatch_cancellation_retains_fp64_until_completion():
    packet = torch.tensor([[1e8], [1.], [-1e8]], requires_grad=True)
    weights = torch.ones(3);pool = SegmentPlan(torch.zeros(3, dtype=torch.long), 1).accumulator()
    pool.add(packet[:2], weights[:2], 0, 2);pool.add(packet[2:], weights[2:], 2, 3)
    assert pool.sums[0].dtype == torch.float64 and pool.finish().item() == 1.
