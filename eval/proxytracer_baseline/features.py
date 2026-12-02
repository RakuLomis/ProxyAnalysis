"""STAT178 from one side's positive transport-payload packet events."""

from hashlib import sha256
import json

import numpy as np

from . import common as c


GROUPS = ('all', 'up', 'down')
SUMMARY = ('min', 'max', 'mean', 'std', 'p10', 'p25', 'p50', 'p75', 'p90', 'p99')
RUN_SUMMARY = ('mean', 'std', 'p50', 'p90')
LENGTH_CUTS = (64, 128, 256, 512, 1024, 1500, 4096)
IAT_NS_CUTS = (100000, 1000000, 10000000, 100000000, 1000000000, 5000000000, 30000000000)


def schema():
    rows = []

    def add(name, unit, group, scope='all', transform='log1p'):
        rows.append(dict(index=len(rows), name=name, unit=unit, group=group,
                         scope=scope, transform=transform))

    for quantity, unit in (('packets', 'packets'), ('bytes', 'bytes'),
                           ('duration', 'ms'), ('runs', 'runs')):
        for scope in GROUPS:
            add(quantity+'.'+scope, unit, 'totals', scope)
    for name in ('up_packet_ratio', 'up_byte_ratio'):
        add(name, 'ratio', 'totals', transform='identity')
    add('direction_entropy', 'bits', 'totals', transform='identity')
    for scope in GROUPS:
        add('zero_IAT_ratio.'+scope, 'ratio', 'totals', scope, 'identity')
    for quantity, unit in (('length', 'bytes'), ('IAT', 'ms')):
        for scope in GROUPS:
            for statistic in SUMMARY:
                add(f'{quantity}.{scope}.{statistic}', unit, quantity, scope)
    for quantity in ('length', 'IAT'):
        for scope in GROUPS:
            for box in range(8):
                add(f'{quantity}_hist.{scope}.bin{box}', 'ratio', quantity+'_hist', scope, 'identity')
    for scope in GROUPS:
        for quantity, unit in (('packets', 'packets'), ('bytes', 'bytes'), ('duration', 'ms')):
            for statistic in RUN_SUMMARY:
                add(f'run_{quantity}.{scope}.{statistic}', unit, 'run_structure', scope)
    for fraction in (20, 40, 60, 80):
        for quantity in ('up_packets', 'down_packets', 'up_bytes', 'down_bytes'):
            add(f'cumulative.{fraction}.{quantity}', 'ratio', 'cumulative', transform='identity')
    c.require(len(rows) == len({r['name'] for r in rows}) == 178, 'STAT178 exact named field schema')
    return rows


LOG_MASK = np.asarray([r['transform'] == 'log1p' for r in schema()])
SCHEMA_SHA256 = sha256(json.dumps(dict(fields=schema(), length_cuts=LENGTH_CUTS,
    IAT_ns_cuts=IAT_NS_CUTS, quantile='linear', std_ddof=0,
    positive_payload_only=True, cumulative_rule='5*elapsed_ns<=q*duration_ns'),
    sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()


def transforms(raw):
    raw = np.asarray(raw, dtype=np.float64)
    c.require(raw.shape[-1:] == (178,) and np.isfinite(raw).all() and (raw >= 0).all(),
              'finite nonnegative STAT178 raw fields')
    result = raw.copy()
    result[..., LOG_MASK] = np.log1p(result[..., LOG_MASK])
    return result


def transforms_tensor(raw):
    import torch
    c.require(raw.is_cuda and raw.dtype == torch.float64 and raw.shape[-1:] == (178,)
              and torch.isfinite(raw).all() and (raw >= 0).all(), 'finite CUDA64 STAT178 raw fields')
    mask = torch.as_tensor(LOG_MASK, device=raw.device)
    return torch.where(mask, raw.log1p(), raw)


def _numpy_events(timestamp_ns, ordinals, direction, payload):
    fields = [np.asarray(x) for x in (timestamp_ns, ordinals, direction, payload)]
    c.require(all(x.ndim == 1 and np.issubdtype(x.dtype, np.integer) for x in fields)
              and len({len(x) for x in fields}) == 1, 'same-length integer W event arrays')
    t, o, d, length = (x.astype(np.int64, copy=False) for x in fields)
    c.require(len(o) and (o >= 0).all() and len(np.unique(o)) == len(o)
              and ((d == 1) | (d == -1)).all() and ((length >= 0) & (length <= 65527)).all(),
              'physical ordinal, direction and transport payload constraints')
    selected = length > 0
    c.require(selected.any(), 'nonempty positive-payload visit')
    order = np.lexsort((o[selected], t[selected]))
    return t[selected][order], d[selected][order], length[selected][order]


def w6_from_arrays(timestamp_ns, ordinals, direction, payload):
    _, d, length = _numpy_events(timestamp_ns, ordinals, direction, payload)
    starts = np.r_[True, d[1:] != d[:-1]]
    masks = (d == 1, d == -1)
    return np.asarray([int(length[m].sum()) for m in masks] +
                      [int(m.sum()) for m in masks] +
                      [int((m & starts).sum()) for m in masks], dtype=np.float64)


def _np_summary(values, run=False):
    v = np.asarray(values, dtype=np.float64)
    if not len(v):
        return [0.]*(4 if run else 10)
    if run:
        return [v.mean(), v.std(ddof=0), *np.quantile(v, (.5, .9), method='linear')]
    return [v.min(), v.max(), v.mean(), v.std(ddof=0),
            *np.quantile(v, (.1, .25, .5, .75, .9, .99), method='linear')]


def _np_hist(values, cuts):
    if not len(values):
        return [0.]*8
    bins = np.searchsorted(np.asarray(cuts, dtype=np.int64), values, side='right')
    return np.bincount(bins, minlength=8).astype(np.float64)/len(values)


def from_arrays(timestamp_ns, ordinals, direction, payload):
    """CPU reference; returns raw fields in schema() order before semantic transforms."""
    t, d, length = _numpy_events(timestamp_ns, ordinals, direction, payload)
    masks = (np.ones(len(d), dtype=bool), d == 1, d == -1)
    times = [t[m] for m in masks]
    lengths = [length[m] for m in masks]
    gaps = [np.diff(v) for v in times]
    starts = np.flatnonzero(np.r_[True, d[1:] != d[:-1]])
    ends = np.r_[starts[1:]-1, len(d)-1]
    run_d = d[starts]
    run_count = ends-starts+1
    run_bytes = np.add.reduceat(length, starts)
    run_ms = (t[ends]-t[starts]).astype(np.float64)/1e6
    run_masks = (np.ones(len(starts), dtype=bool), run_d == 1, run_d == -1)
    out = [float(m.sum()) for m in masks]
    out += [float(v.sum(dtype=np.int64)) for v in lengths]
    out += [float(v[-1]-v[0])/1e6 if len(v) else 0. for v in times]
    out += [float(m.sum()) for m in run_masks]
    proportion = float(masks[1].mean())
    entropy = sum(-p*np.log2(p) for p in (proportion, 1-proportion) if p > 0)
    out += [proportion, float(length[masks[1]].sum())/int(length.sum()), entropy]
    out += [float(np.mean(v == 0)) if len(v) else 0. for v in gaps]
    for values in lengths:
        out += _np_summary(values)
    for values in gaps:
        out += _np_summary(values.astype(np.float64)/1e6)
    for values in lengths:
        out.extend(_np_hist(values, LENGTH_CUTS))
    for values in gaps:
        out.extend(_np_hist(values, IAT_NS_CUTS))
    for m in run_masks:
        for values in (run_count, run_bytes, run_ms):
            out += _np_summary(values[m], run=True)
    elapsed = t-t[0]
    duration = int(t[-1]-t[0])
    for q in (1, 2, 3, 4):
        before = 5*elapsed <= q*duration
        out += [float((before & masks[1]).sum())/len(d), float((before & masks[2]).sum())/len(d),
                float(length[before & masks[1]].sum())/int(length.sum()),
                float(length[before & masks[2]].sum())/int(length.sum())]
    result = np.asarray(out, dtype=np.float64)
    c.require(result.shape == (178,) and np.isfinite(result).all() and (result >= 0).all(),
              'finite nonnegative CPU STAT178')
    return result


def from_tensors(timestamp_ns, ordinals, direction, payload):
    """Independent CUDA implementation, including sort, bins and quantiles."""
    import torch
    fields = (timestamp_ns, ordinals, direction, payload)
    c.require(all(v.is_cuda and v.ndim == 1 and v.dtype == torch.int64 for v in fields)
              and len({v.numel() for v in fields}) == 1
              and len({v.device for v in fields}) == 1, 'same-device CUDA int64 W arrays')
    t, o, d, length = fields
    c.require(o.numel() > 0 and (o >= 0).all() and o.unique().numel() == o.numel()
              and ((d == 1) | (d == -1)).all() and ((length >= 0) & (length <= 65527)).all(),
              'CUDA physical event schema')
    selected = length > 0
    c.require(selected.any(), 'CUDA positive-payload support')
    t, o, d, length = (v[selected] for v in fields)
    order = o.argsort(stable=True)
    order = order[t[order].argsort(stable=True)]
    t, d, length = t[order], d[order], length[order]
    zero = torch.zeros((), device=t.device, dtype=torch.float64)
    masks = (torch.ones_like(d, dtype=torch.bool), d == 1, d == -1)
    times = [t[m] for m in masks]
    lengths = [length[m] for m in masks]
    gaps = [v[1:]-v[:-1] for v in times]
    starts = torch.cat((torch.ones(1, device=t.device, dtype=torch.bool), d[1:] != d[:-1])).nonzero().flatten()
    ends = torch.cat((starts[1:]-1, starts.new_tensor([len(d)-1])))
    run_d = d[starts]
    run_count = ends-starts+1
    cumulative = torch.cat((length.new_zeros(1), length.cumsum(0)))
    run_bytes = cumulative[ends+1]-cumulative[starts]
    run_ms = (t[ends]-t[starts]).double()/1e6
    run_masks = (torch.ones_like(run_d, dtype=torch.bool), run_d == 1, run_d == -1)

    def describe(v, run=False):
        v = v.double()
        if not v.numel():
            return [zero]*(4 if run else 10)
        qs = v.new_tensor((.5, .9) if run else (.1, .25, .5, .75, .9, .99))
        quantiles = torch.quantile(v, qs, interpolation='linear').unbind()
        head = [v.mean(), v.std(unbiased=False)]
        return head+list(quantiles) if run else [v.min(), v.max()]+head+list(quantiles)

    def histogram(v, cuts):
        if not v.numel():
            return [zero]*8
        boxes = torch.bucketize(v.contiguous(), v.new_tensor(cuts), right=True)
        return list((torch.bincount(boxes, minlength=8).double()/v.numel()).unbind())

    out = [m.sum().double() for m in masks]
    out += [v.sum().double() for v in lengths]
    out += [(v[-1]-v[0]).double()/1e6 if v.numel() else zero for v in times]
    out += [m.sum().double() for m in run_masks]
    proportion = masks[1].double().mean()
    ratio = torch.stack((proportion, 1-proportion))
    entropy = -(torch.where(ratio > 0, ratio*ratio.clamp_min(torch.finfo(torch.float64).tiny).log2(), zero)).sum()
    out += [proportion, length[masks[1]].sum().double()/length.sum(), entropy]
    out += [(v == 0).double().mean() if v.numel() else zero for v in gaps]
    for v in lengths:
        out += describe(v)
    for v in gaps:
        out += describe(v.double()/1e6)
    for v in lengths:
        out += histogram(v, LENGTH_CUTS)
    for v in gaps:
        out += histogram(v, IAT_NS_CUTS)
    for m in run_masks:
        for v in (run_count, run_bytes, run_ms):
            out += describe(v[m], run=True)
    elapsed, duration = t-t[0], t[-1]-t[0]
    for q in (1, 2, 3, 4):
        before = 5*elapsed <= q*duration
        out += [(before & masks[1]).sum().double()/len(d), (before & masks[2]).sum().double()/len(d),
                length[before & masks[1]].sum().double()/length.sum(),
                length[before & masks[2]].sum().double()/length.sum()]
    result = torch.stack(out)
    c.require(result.shape == (178,) and torch.isfinite(result).all() and (result >= 0).all(),
              'finite nonnegative CUDA STAT178')
    return result


def from_arrays_gpu(timestamp_ns, ordinals, direction, payload, device='cuda:0'):
    import torch
    return from_tensors(*(torch.as_tensor(v, device=device, dtype=torch.int64)
                          for v in (timestamp_ns, ordinals, direction, payload)))
