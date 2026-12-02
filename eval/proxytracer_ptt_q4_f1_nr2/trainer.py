"""Q4-F1-NR2: shared ordered visit pooling and original FP32 packet VJP."""
from __future__ import annotations

from time import perf_counter
import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
from eval.proxytracer_ptt_full.losses import contrastive_loss, weighted_ce
from eval.proxytracer_ptt_full.trainer import (
    _snapshot_buffers, _restore_buffers, _snapshot_rng, _restore_rng, _per_view,
    SSL_ARMS, SUPERVISED_ARMS,
)
from .model import (
    canonical_batch, encode_packet_repr, fusion_repr, fusion_logits, validate_stat178, READOUT,
)
from .pooling import SegmentPlan, POOLING_POLICY, POLICY


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT-Q4-F1-NR2 fusion trainer: '+why)


def train_step_fusion(model, transport, views, connection_index, connection_to_visit, n_visits,
                      url_codes, ssl_mass, y, ce_mass, arm, optimizer, microbatch=2048, *,
                      phase='A', execution='two_pass', donor_index=None, clip_norm=5., guard=None):
    """One original weighted CE / four-view contrastive AdamW update.

    Each view adds ``stat178[n_visits,178]`` to the existing packet ABI.  Stage A
    returns fusion representations and ``None`` logits: classification modules
    are never executed and get no artificial zero gradients / AdamW decay.
    ``Joint-P`` and ``Joint-S`` are naming aliases for Full-P and Full-SUP.
    """
    started = perf_counter()
    guard = guard or (lambda: None)
    guard()
    arm = {'Joint-P': 'Full-P', 'Joint-S': 'Full-SUP'}.get(arm, arm)
    _require(phase in ('A', 'B') and arm in (*SSL_ARMS, *SUPERVISED_ARMS), 'registered phase and arm')
    _require(execution in ('retain', 'two_pass') and type(microbatch) is int and microbatch > 0
             and float(clip_norm) > 0, 'registered execution policy')
    views = list(views)
    _require((phase == 'A' and arm in SSL_ARMS and len(views) == 4 and transport is not None)
             or (phase == 'B' and len(views) == 1), 'four A views / one B post view')
    _require(type(n_visits) is int and n_visits > 0, 'positive visit count')
    device = next(model.parameters()).device
    _require(device.type == 'cuda' and torch.cuda.is_available()
             and all(p.dtype == torch.float32 and p.device == device for p in model.parameters()),
             'CUDA FP32 model, no CPU fallback')
    _require(getattr(model, 'ptt_readout', None) == READOUT
             and getattr(model, 'ptt_pooling_policy', None) == POOLING_POLICY,
             'model explicitly binds the NR2 pooling policy')
    connections = _per_view(connection_index, len(views), 'connection')
    parents = _per_view(connection_to_visit, len(views), 'parent')
    weights, members, plans = [], [], []
    for view, ci, cv in zip(views, connections, parents):
        _require(view['presence'].device == device and ci.device == cv.device == device
                 and view['presence'].ndim == 2 and view['presence'].shape[0] == ci.numel(),
                 'same-device exact packet ownership')
        _require(view['field_values'] and all(v.device == device and v.shape[0] == ci.numel()
                 for v in view['field_values'].values()), 'same-view packet fields')
        validate_stat178(model, view['stat178'], n_visits)
        coefficient, _, _ = packet_visit_weights(ci, cv, n_visits)
        weights.append(coefficient)
        members.append(cv[ci])
        plans.append(SegmentPlan(members[-1], n_visits))
    if phase == 'A':
        _require(all(p.device == device and p.dtype == torch.float32 for p in transport.parameters()),
                 'CUDA FP32 transport')
        _require(url_codes.device == ssl_mass.device == device and tuple(url_codes.shape)
                 == tuple(ssl_mass.shape) == (n_visits,), 'ordered SSL parents and masses')
        if arm == 'Full-G':
            target = torch.arange(n_visits, device=device)
            _require(donor_index is not None and donor_index.dtype == torch.long
                     and donor_index.device == device and tuple(donor_index.shape) == (n_visits,)
                     and torch.equal(donor_index.sort().values, target)
                     and (donor_index != target).all()
                     and torch.equal(url_codes, url_codes[donor_index])
                     and torch.equal(ssl_mass, ssl_mass[donor_index]), 'legal Group donor')
        else:
            _require(donor_index is None, 'only Group changes target identity')
    else:
        _require(y.device == ce_mass.device == device and tuple(y.shape)
                 == tuple(ce_mass.shape) == (n_visits,), 'ordered CE parents and masses')
    required = {id(p) for p in model.parameters() if p.requires_grad}
    if phase == 'A':
        required |= {id(p) for p in transport.parameters() if p.requires_grad}
    optimized = {id(p) for group in optimizer.param_groups for p in group['params']}
    _require(required <= optimized, 'all trainable stage parameters optimized')
    model.train()
    if phase == 'A':
        transport.train()
    optimizer.zero_grad(set_to_none=True)
    records = []

    def packet_forward(index, start, stop):
        view = views[index]
        masks = view.get('ssl_mask')
        batch = canonical_batch(model, {k: v[start:stop] for k, v in view['field_values'].items()},
            view['presence'][start:stop], ssl_mask=None if masks is None else
            {k: v[start:stop] for k, v in masks.items()})
        packet = encode_packet_repr(model, batch)
        _require(packet.shape == (stop-start, 128) and torch.isfinite(packet).all(), 'finite packet128')
        return packet

    def aggregate(record_replay):
        results = []
        for index, view in enumerate(views):
            pool = plans[index].accumulator()
            for start in range(0, view['presence'].shape[0], microbatch):
                guard()
                stop = min(start+microbatch, view['presence'].shape[0])
                if record_replay:
                    records.append(dict(view=index, start=start, stop=stop,
                        buffers=_snapshot_buffers(model), rng=_snapshot_rng(device)))
                packet = packet_forward(index, start, stop)
                pool.add(packet, weights[index][start:stop], start, stop)
            results.append(pool.finish())
        return results

    def objective(headers):
        representations = [fusion_repr(model, h, v['stat178']) for h, v in zip(headers, views)]
        if phase == 'B':
            logits = [fusion_logits(model, representations[0], views[0]['stat178'])]
            loss = weighted_ce(logits[0], y, ce_mass)
        else:
            logits = [None]*len(views)
            losses = []
            for first, second in ((0, 1), (2, 3)):
                query, key = transport(representations[first], representations[second])
                losses.append(contrastive_loss(query, key, url_codes, ssl_mass,
                    donor=donor_index if arm == 'Full-G' else None))
            loss = .5*(losses[0]+losses[1])
        return loss, representations, logits

    if execution == 'retain':
        headers = aggregate(False)
        loss, representations, logits = objective(headers)
        loss.backward()
    else:
        with torch.no_grad():
            first = aggregate(True)
        headers = [h.detach().requires_grad_() for h in first]
        loss, representations, logits = objective(headers)
        loss.backward()  # stat encoder, task head and transport exactly once.
        _require(all(h.grad is not None and torch.isfinite(h.grad).all() for h in headers), 'finite PTT VJP')
        gradients = [h.grad.detach().clone() for h in headers]
        final_buffers, final_rng = _snapshot_buffers(model), _snapshot_rng(device)
        try:
            for record in records:
                guard()
                index, start, stop = record['view'], record['start'], record['stop']
                _restore_buffers(model, record['buffers'])
                _restore_rng(record['rng'], device)
                packet = packet_forward(index, start, stop)
                torch.autograd.backward(packet, gradients[index][members[index][start:stop]]
                    *weights[index][start:stop, None].to(packet.dtype))
        finally:
            _restore_buffers(model, final_buffers)
            _restore_rng(final_rng, device)
    _require(torch.isfinite(loss), 'finite objective')
    parameters = [p for group in optimizer.param_groups for p in group['params'] if p.grad is not None]
    _require(parameters and all(torch.isfinite(p.grad).all() for p in parameters), 'finite nonempty gradients')
    _require(all(p.grad is not None for p in model.stat_encoder.parameters()), 'statistics branch gets gradients')
    if phase == 'B':
        _require(all(p.grad is not None for p in list(model.aggregator.parameters())
                     +list(model.stat_direct.parameters())), 'both task paths get CE gradients')
    else:
        _require(all(p.grad is None for p in list(model.aggregator.parameters())
                     +list(model.stat_direct.parameters())), 'A does not train classification paths')
    norm = torch.nn.utils.clip_grad_norm_(parameters, float(clip_norm), error_if_nonfinite=True)
    guard()
    optimizer.step()
    _require(all(torch.isfinite(p).all() for p in model.parameters()), 'finite updated model')
    if phase == 'A':
        _require(all(torch.isfinite(p).all() for p in transport.parameters()), 'finite updated transport')
    torch.cuda.synchronize(device)
    return dict(loss=float(loss.detach().item()),
        visit_representations=[v.detach() for v in representations],
        header_representations=[h.detach() for h in headers],
        visit_logits=[None if v is None else v.detach() for v in logits],
        audit=dict(passed=True, phase=phase, arm=arm, execution=execution,
            readout=READOUT, pooling_policy=POOLING_POLICY, pooling_numerics=dict(POLICY),
            visits=n_visits, views=len(views),
            microbatch=microbatch,
            microbatches=sum((v['presence'].shape[0]+microbatch-1)//microbatch for v in views),
            optimizer_steps=1, statistics_calls=len(views),
            class_head_calls=int(phase == 'B'), head_gradient_replayed=False,
            encoder_only_replay=execution == 'two_pass', replayed_BN_and_RNG=execution == 'two_pass',
            gradient_norm_before_clip=float(norm.item()), clip_norm=float(clip_norm),
            regularization='supplied optimizer exactly once', seconds=perf_counter()-started))


# Explicit alias for callers retaining the original full-trainer ABI.
train_step = train_step_fusion
