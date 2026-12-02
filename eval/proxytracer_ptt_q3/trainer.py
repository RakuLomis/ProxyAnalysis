"""B-only visit-head training with exact same-partition encoder VJP replay."""
from __future__ import annotations

from time import perf_counter
import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
from eval.proxytracer_ptt_full.losses import weighted_ce
from eval.proxytracer_ptt_full.trainer import (
    _snapshot_buffers, _restore_buffers, _snapshot_rng, _restore_rng,
)
from .model import canonical_batch, encode_packet_repr, visit_logits


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT-Q3 visit trainer: '+why)


def train_step_visit(model, view, connection_index, connection_to_visit, n_visits,
                     y, mass, optimizer, *, microbatch=2048, execution='two_pass',
                     guard=None, clip_norm=5.):
    """Update the encoder and class head once, using visit-level weighted CE.

    In two-pass mode only the encoder is replayed. The class head executes
    once, on the pooled leaf, and retains its gradients from the visit loss.
    After replay, BN and RNG include the first encoder pass AND head dropout.
    """
    started = perf_counter()
    guard = guard or (lambda: None)
    guard()
    _require(execution in ('retain','two_pass') and type(microbatch) is int and microbatch > 0
             and float(clip_norm) > 0, 'registered finite numerical policy')
    device = next(model.parameters()).device
    _require(device.type == 'cuda' and torch.cuda.is_available(), 'CUDA training required')
    _require(type(n_visits) is int and n_visits > 0, 'positive visit count')
    _require(y.device == mass.device == device and tuple(y.shape) == tuple(mass.shape) == (n_visits,),
             'ordered visit labels and masses')
    _require(view['presence'].device == device and view['presence'].shape[0] == connection_index.numel()
             and connection_index.device == connection_to_visit.device == device,
             'same-device exact packet ownership')
    _require(view['field_values'] and all(v.device == device and v.shape[0] == connection_index.numel()
             for v in view['field_values'].values()), 'same-view named packet inputs')
    required = {id(p) for p in model.parameters() if p.requires_grad}
    optimized = {id(p) for group in optimizer.param_groups for p in group['params']}
    _require(required <= optimized, 'all trainable encoder and head parameters optimized')
    coefficient, _, _ = packet_visit_weights(connection_index, connection_to_visit, n_visits)
    parent = connection_to_visit[connection_index]
    model.train()
    optimizer.zero_grad(set_to_none=True)
    records = []

    def packet_forward(start, stop):
        masks = view.get('ssl_mask')
        batch = canonical_batch(model, {k:v[start:stop] for k,v in view['field_values'].items()},
            view['presence'][start:stop], ssl_mask=None if masks is None else {k:v[start:stop] for k,v in masks.items()})
        representation = encode_packet_repr(model, batch)
        _require(representation.ndim == 2 and representation.shape[0] == stop-start
                 and torch.isfinite(representation).all(), 'finite packet features')
        return representation

    def aggregate(record):
        result = None
        for start in range(0, connection_index.numel(), microbatch):
            guard()
            stop = min(start+microbatch, connection_index.numel())
            if record:
                records.append(dict(start=start,stop=stop,
                    buffers=_snapshot_buffers(model),rng=_snapshot_rng(device)))
            packet = packet_forward(start,stop)
            if result is None:
                result = packet.new_zeros((n_visits,packet.shape[1]))
            result = result.index_add(0,parent[start:stop],packet*coefficient[start:stop,None].to(packet.dtype))
        _require(result is not None, 'nonempty packet encoding')
        return result

    if execution == 'retain':
        representation = aggregate(False)
        logits = visit_logits(model, representation)
        loss = weighted_ce(logits,y,mass)
        loss.backward()
    else:
        with torch.no_grad():
            first = aggregate(True)
        representation = first.detach().requires_grad_()
        logits = visit_logits(model,representation)
        loss = weighted_ce(logits,y,mass)
        loss.backward()  # Head parameter gradients accumulate exactly once.
        _require(representation.grad is not None and torch.isfinite(representation.grad).all(),
                 'finite visit-to-encoder VJP')
        gradient = representation.grad.detach().clone()
        final_buffers, final_rng = _snapshot_buffers(model), _snapshot_rng(device)
        try:
            for record in records:
                guard()
                start,stop = record['start'],record['stop']
                _restore_buffers(model,record['buffers']);_restore_rng(record['rng'],device)
                packet = packet_forward(start,stop)
                torch.autograd.backward(packet,gradient[parent[start:stop]]*coefficient[start:stop,None].to(packet.dtype))
        finally:
            _restore_buffers(model,final_buffers);_restore_rng(final_rng,device)
    _require(torch.isfinite(loss), 'finite visit CE')
    parameters = [p for group in optimizer.param_groups for p in group['params'] if p.grad is not None]
    _require(parameters and all(torch.isfinite(p.grad).all() for p in parameters), 'finite nonempty gradients')
    head_parameters = list(model.aggregator.parameters())
    _require(head_parameters and all(p.grad is not None for p in head_parameters), 'head receives visit CE gradients')
    norm = torch.nn.utils.clip_grad_norm_(parameters,float(clip_norm),error_if_nonfinite=True)
    guard();optimizer.step()
    _require(all(torch.isfinite(p).all() for p in model.parameters()), 'finite updated model')
    torch.cuda.synchronize(device)
    return dict(loss=float(loss.detach().item()),visit_representations=[representation.detach()],
        visit_logits=[logits.detach()],audit=dict(passed=True,phase='B',readout='visit-after-pooling',
            execution=execution,visits=n_visits,views=1,microbatch=microbatch,
            microbatches=(connection_index.numel()+microbatch-1)//microbatch,optimizer_steps=1,
            class_head_calls=1,head_gradient_replayed=False,encoder_only_replay=execution=='two_pass',
            replayed_BN_and_RNG=execution=='two_pass',gradient_norm_before_clip=float(norm.item()),
            clip_norm=float(clip_norm),regularization='supplied optimizer exactly once',seconds=perf_counter()-started))
