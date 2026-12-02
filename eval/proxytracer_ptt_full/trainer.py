"""Single CUDA optimization steps with exact same-partition visit VJP replay.

This module provides numerical plumbing, not a real-data experiment launcher.
The first pass and retained-graph reference use the SAME packet microbatches;
it makes no claim of equivalence to changing a BatchNorm batch size.
"""
from __future__ import annotations

from time import perf_counter

import pandas  # noqa: F401 -- preserve native runtime import ordering
import pyarrow  # noqa: F401
import torch

from .aggregation import packet_visit_weights
from .full_model import canonical_batch
from .losses import contrastive_loss, weighted_ce


SSL_ARMS = ('Full-PostSSL', 'Full-BothSSL', 'Full-P', 'Full-G')
SUPERVISED_ARMS = ('Full-SUP', 'FieldMLP-SUP')


def _require(ok, message):
    if not bool(ok):
        raise ValueError('PTT train step: ' + message)


def _snapshot_buffers(model):
    return {name: value.detach().clone() for name, value in model.named_buffers()}


def _restore_buffers(model, state):
    with torch.no_grad():
        current = dict(model.named_buffers())
        _require(current.keys() == state.keys(), 'unchanged model buffer schema')
        for name, value in current.items():
            value.copy_(state[name])


def _snapshot_rng(device):
    return torch.get_rng_state().clone(), torch.cuda.get_rng_state(device).clone()


def _restore_rng(state, device):
    torch.set_rng_state(state[0])
    torch.cuda.set_rng_state(state[1], device)


def _per_view(value, count, name):
    result = list(value) if isinstance(value, (tuple, list)) else [value]*count
    _require(len(result) == count, 'one '+name+' tensor per view')
    return result


def _slice_view(model, view, start, stop):
    mask = view.get('ssl_mask')
    return canonical_batch(model, {name: value[start:stop] for name, value in view['field_values'].items()},
                           view['presence'][start:stop],
                           ssl_mask=None if mask is None else {name: value[start:stop] for name, value in mask.items()})


def _forward(model, batch):
    result = model(batch, return_packet_repr=True)
    _require(isinstance(result, (tuple, list)) and len(result) >= 3, 'packet logits and representation ABI')
    logits, representation = result[0], result[2]
    _require(logits.ndim == representation.ndim == 2 and logits.shape[0] == representation.shape[0]
             and logits.dtype == representation.dtype and torch.isfinite(logits).all()
             and torch.isfinite(representation).all(), 'finite same-dtype packet outputs')
    return representation, logits


def _objective(visit_outputs, transport, arm, phase, url_codes, ssl_mass, y, ce_mass, donor_index):
    if phase == 'B':
        return weighted_ce(visit_outputs[0][1], y, ce_mass)
    losses = []
    for first, second in ((0, 1), (2, 3)):
        query, key = transport(visit_outputs[first][0], visit_outputs[second][0])
        losses.append(contrastive_loss(query, key, url_codes, ssl_mass,
                                      donor=donor_index if arm == 'Full-G' else None))
    return .5*(losses[0]+losses[1])


def _validate(model, transport, views, connections, parents, n_visits, arm, phase,
              url_codes, ssl_mass, y, ce_mass, donor_index, optimizer):
    _require(phase in ('A', 'B') and arm in (*SSL_ARMS, *SUPERVISED_ARMS), 'registered phase and arm')
    _require((phase == 'A' and arm in SSL_ARMS and len(views) == 4 and transport is not None)
             or (phase == 'B' and len(views) == 1), 'four SSL views or one post CE view')
    _require(type(n_visits) is int and n_visits > 0, 'positive parent visit count')
    device = next(model.parameters()).device
    _require(device.type == 'cuda' and torch.cuda.is_available(), 'CUDA required; no CPU training fallback')
    for view, ci, cv in zip(views, connections, parents):
        _require(isinstance(view.get('field_values'), dict) and view['field_values'], 'named packet fields')
        presence = view['presence']
        _require(presence.is_cuda and presence.device == device and presence.ndim == 2,
                 'packet presence on model CUDA device')
        _require(ci.device == cv.device == device and ci.numel() == presence.shape[0], 'view-local packet ownership')
        _require(all(value.device == device and value.shape[0] == presence.shape[0]
                     for value in view['field_values'].values()), 'same-view packet field rows')
        packet_visit_weights(ci, cv, n_visits)
    if phase == 'A':
        _require(all(p.device == device for p in transport.parameters()), 'shared transport CUDA device')
        _require(url_codes.device == ssl_mass.device == device and tuple(url_codes.shape) ==
                 tuple(ssl_mass.shape) == (n_visits,), 'same ordered SSL parents and masses')
        if arm == 'Full-G':
            _require(donor_index is not None and donor_index.device == device and donor_index.dtype == torch.long
                     and tuple(donor_index.shape) == (n_visits,), 'explicit Group donor')
            _require(torch.equal(donor_index.sort().values, torch.arange(n_visits, device=device))
                     and (donor_index != torch.arange(n_visits, device=device)).all()
                     and torch.equal(url_codes, url_codes[donor_index])
                     and torch.equal(ssl_mass, ssl_mass[donor_index]), 'same-content, same-mass no-self donor')
        else:
            _require(donor_index is None, 'only Group changes the target index')
    else:
        _require(y.device == ce_mass.device == device and tuple(y.shape) == tuple(ce_mass.shape) == (n_visits,),
                 'one CE label and mass per parent')
    required = {id(p) for p in model.parameters() if p.requires_grad}
    if phase == 'A':
        required |= {id(p) for p in transport.parameters() if p.requires_grad}
    optimized = {id(p) for group in optimizer.param_groups for p in group['params']}
    _require(required <= optimized, 'optimizer includes all trainable stage parameters')
    return device


def train_step(model, transport, views, connection_index, connection_to_visit, n_visits,
               url_codes, ssl_mass, y, ce_mass, arm, optimizer, microbatch=1024, *,
               phase='A', execution='two_pass', donor_index=None, clip_norm=5., guard=None):
    """Execute exactly one finite synthetic/engineering-compatible optimizer step.

    View ordering is ``[pre1,post1,pre2,post2]`` for P/G,
    ``[pre1,pre2,post1,post2]`` for BothSSL, and four post views for PostSSL.
    Stage B requires one post view. Each view can have a different packet and
    connection count; pass lists of connection/parent tensors in that case.

    The supplied optimizer owns the registered regularization policy (AdamW
    decay is applied ONCE). No extra L2 or loss normalization is introduced.
    """
    started = perf_counter()
    guard = guard or (lambda: None)
    guard()
    _require(type(microbatch) is int and microbatch > 0 and execution in ('retain', 'two_pass')
             and float(clip_norm) > 0, 'microbatch, execution and gradient clipping policy')
    views = list(views)
    connections = _per_view(connection_index, len(views), 'connection')
    parents = _per_view(connection_to_visit, len(views), 'parent')
    device = _validate(model, transport, views, connections, parents, n_visits, arm, phase,
                       url_codes, ssl_mass, y, ce_mass, donor_index, optimizer)
    model.train()
    if phase == 'A':
        transport.train()
    optimizer.zero_grad(set_to_none=True)
    records, outputs = [], []
    weights, members = [], []
    for ci, cv in zip(connections, parents):
        coefficient, _, _ = packet_visit_weights(ci, cv, n_visits)
        weights.append(coefficient)
        members.append(cv[ci])

    def forward_views(record_replay):
        result = []
        for index, view in enumerate(views):
            aggregated_repr = aggregated_logits = None
            packets = view['presence'].shape[0]
            for start in range(0, packets, microbatch):
                guard()
                stop = min(packets, start+microbatch)
                if record_replay:
                    records.append(dict(view=index, start=start, stop=stop,
                                        buffers=_snapshot_buffers(model), rng=_snapshot_rng(device)))
                representation, logits = _forward(model, _slice_view(model, view, start, stop))
                if aggregated_repr is None:
                    aggregated_repr = representation.new_zeros((n_visits, representation.shape[1]))
                    aggregated_logits = logits.new_zeros((n_visits, logits.shape[1]))
                coefficient = weights[index][start:stop, None].to(representation.dtype)
                visit = members[index][start:stop]
                aggregated_repr = aggregated_repr.index_add(0, visit, representation*coefficient)
                aggregated_logits = aggregated_logits.index_add(0, visit, logits*coefficient)
            result.append((aggregated_repr, aggregated_logits))
        return result

    if execution == 'retain':
        outputs = forward_views(False)
        loss = _objective(outputs, transport, arm, phase, url_codes, ssl_mass, y, ce_mass, donor_index)
        loss.backward()
    else:
        with torch.no_grad():
            first = forward_views(True)
        outputs = [(representation.detach().requires_grad_(), logits.detach().requires_grad_())
                   for representation, logits in first]
        loss = _objective(outputs, transport, arm, phase, url_codes, ssl_mass, y, ce_mass, donor_index)
        # Transport gradients are accumulated once here. Model gradients are
        # supplied only by the packet VJPs in the replay below.
        loss.backward()
        final_buffers, final_rng = _snapshot_buffers(model), _snapshot_rng(device)
        gradients = [(h.grad.detach().clone() if h.grad is not None else None,
                      ell.grad.detach().clone() if ell.grad is not None else None) for h, ell in outputs]
        try:
            for record in records:
                guard()
                index, start, stop = record['view'], record['start'], record['stop']
                _restore_buffers(model, record['buffers'])
                _restore_rng(record['rng'], device)
                representation, logits = _forward(model, _slice_view(model, views[index], start, stop))
                coefficient = weights[index][start:stop, None].to(representation.dtype)
                visit = members[index][start:stop]
                output_tensors, vjps = [], []
                for value, gradient in zip((representation, logits), gradients[index]):
                    if gradient is not None:
                        output_tensors.append(value)
                        vjps.append(gradient[visit]*coefficient)
                # Do not manufacture zero logits gradients in Stage A: that
                # would make AdamW decay an otherwise-unused classifier head.
                torch.autograd.backward(output_tensors, vjps)
        finally:
            _restore_buffers(model, final_buffers)
            _restore_rng(final_rng, device)
    _require(torch.isfinite(loss), 'finite objective')
    parameters = [p for group in optimizer.param_groups for p in group['params'] if p.grad is not None]
    _require(parameters and all(torch.isfinite(p.grad).all() for p in parameters), 'finite nonempty parameter gradients')
    norm = torch.nn.utils.clip_grad_norm_(parameters, float(clip_norm), error_if_nonfinite=True)
    guard()
    optimizer.step()
    _require(all(torch.isfinite(p).all() for p in model.parameters()), 'finite post-update model')
    if phase == 'A':
        _require(all(torch.isfinite(p).all() for p in transport.parameters()), 'finite post-update transport')
    torch.cuda.synchronize(device)
    return dict(loss=float(loss.detach().item()),
                visit_representations=[value[0].detach() for value in outputs],
                visit_logits=[value[1].detach() for value in outputs],
                audit=dict(passed=True, phase=phase, arm=arm, execution=execution,
                           visits=n_visits, views=len(views), microbatch=microbatch,
                           microbatches=sum((v['presence'].shape[0]+microbatch-1)//microbatch for v in views),
                           optimizer_steps=1, gradient_norm_before_clip=float(norm.item()),
                           clip_norm=float(clip_norm), regularization='supplied optimizer exactly once',
                           replayed_BN_and_RNG=execution == 'two_pass',
                           post_encoding_donor=arm == 'Full-G', seconds=perf_counter()-started))
