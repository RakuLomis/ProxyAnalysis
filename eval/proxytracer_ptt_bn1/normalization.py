"""Training-post population normalization, preserving the 17 shared BN affines.

This module reads no files and does not construct/forward a traffic model.
Only ``compute_statistics`` calls the caller's role-authorized Reader.  Each
selected post visit is consumed once, before any mask/view or replay expansion.
"""
from __future__ import annotations

from contextlib import nullcontext
from hashlib import sha256
import json
import math

import pandas  # noqa: F401 -- native import ordering is intentional
import pyarrow  # noqa: F401
import torch
from torch import nn
from torch.nn import functional as F

from eval.proxytracer_ptt_full.contract import EXPERT_FIELDS, FIELDS

SCHEMA = 'PTT-BN1-fixed-population-v1'
EPS = 1e-5
NUMERICAL_FIELDS = (
    'ip.frag_offset', 'ip.hdr_len', 'ip.len', 'tcp.hdr_len', 'tcp.len',
    'tcp.options.mss_val', 'tcp.options.wscale.shift', 'tcp.urgent_pointer',
    'tcp.window_size_value', 'tls.handshake.cipher_suites_length',
    'tls.handshake.comp_methods_length', 'tls.handshake.extensions_length',
    'tls.handshake.length', 'tls.handshake.session_id_length',
    'tls.handshake.sig_hash_alg_len', 'tls.record.length', 'tls.record.version',
)
EXPERT_ORDER = tuple(sorted(EXPERT_FIELDS))
FIELD_EXPERT = {field: expert for expert, fields in EXPERT_FIELDS.items() for field in fields}


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT-BN1 normalization: '+why)


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
                            separators=(',', ':')).encode()).hexdigest()


class ChanMoments:
    """FP64 Chan population moments of original FP32 scalar inputs."""
    def __init__(self):
        self.N = 0
        self.mean = None
        self.M2 = None
        self.observed_rows = 0
        self.missing_zero_rows = 0

    def update(self, value, observed=None):
        _require(isinstance(value, torch.Tensor) and value.dtype == torch.float32
                 and (value.ndim == 1 or (value.ndim == 2 and value.shape[1] == 1)),
                 'moment inputs must be codec FP32 scalar rows')
        value = value.detach().reshape(-1)
        _require(torch.isfinite(value).all(), 'finite moment input')
        if observed is None:
            observed_count = value.numel()
        else:
            _require(observed.dtype == torch.bool and observed.device == value.device
                     and observed.numel() == value.numel(), 'same-input observed mask')
            observed = observed.reshape(-1)
            _require(torch.equal(value[~observed], torch.zeros_like(value[~observed])),
                     'active-expert missing fields retain their encoded zero')
            observed_count = int(observed.sum().item())
        n = value.numel()
        if not n:
            return self
        x = value.to(dtype=torch.float64)
        variance, mean = torch.var_mean(x, correction=0)
        m2 = variance*n
        _require(torch.isfinite(mean) and torch.isfinite(m2) and m2 >= 0, 'finite nonnegative chunk M2')
        self.merge(n, mean, m2, observed_count, n-observed_count)
        return self

    def merge(self, n, mean, m2, observed_rows=None, missing_zero_rows=0):
        observed_rows = n-missing_zero_rows if observed_rows is None else observed_rows
        _require(type(n) is int and n >= 0 and observed_rows+missing_zero_rows == n,
                 'exact integer merge support')
        if not n:
            return self
        _require(mean.dtype == m2.dtype == torch.float64 and mean.numel() == m2.numel() == 1
                 and mean.device == m2.device and torch.isfinite(mean) and torch.isfinite(m2)
                 and m2 >= 0, 'finite FP64 scalar merge moments')
        if self.N == 0:
            self.mean, self.M2 = mean.detach().clone(), m2.detach().clone()
        else:
            _require(self.mean.device == mean.device, 'unchanged accumulation device')
            total = self.N+n
            delta = mean-self.mean
            self.M2 = self.M2+m2+delta.square()*(self.N*n/total)
            self.mean = self.mean+delta*(n/total)
        self.N += n
        self.observed_rows += observed_rows
        self.missing_zero_rows += missing_zero_rows
        _require(torch.isfinite(self.mean) and torch.isfinite(self.M2) and self.M2 >= 0,
                 'finite nonnegative accumulated M2; no clipping')
        return self

    def record(self):
        actual_mean = None if self.N == 0 else float(self.mean.item())
        m2 = 0. if self.N == 0 else float(self.M2.item())
        supported = self.N >= 2
        mu = actual_mean if supported else 0.
        variance = m2/self.N if supported else 1.
        _require(math.isfinite(mu) and math.isfinite(variance) and variance >= 0
                 and math.isfinite(m2) and m2 >= 0, 'finite sealed population moments')
        return dict(N=self.N, mu=mu, variance=variance, M2=m2, observed_mean=actual_mean,
            observed_rows=self.observed_rows, missing_zero_rows=self.missing_zero_rows,
            fallback=not supported, fallback_policy='N<2: mu=0,var=1', eps=EPS,
            gain=1/math.sqrt(variance+EPS),
            unbiased_variance=m2/(self.N-1) if supported else None,
            population_vs_unbiased_difference=(m2/(self.N-1)-variance) if supported else None)


class PopulationStatistics:
    """Unique-parent, post-only accumulator independent of model aliases."""
    def __init__(self, train_post_ids, codec):
        ids = list(train_post_ids)
        _require(ids and len(ids) == len(set(ids)) and all(isinstance(s, str) and s for s in ids),
                 'nonempty unique authorized training post IDs')
        _require(codec['train_post_ids'] == sorted(ids)
                 and set(codec['numerical']) == set(NUMERICAL_FIELDS),
                 'exact same-role original post codec / 17 numerical fields')
        self.train_post_ids = sorted(ids)
        self.allowed = set(ids)
        self.seen = set()
        self.codec_sha256 = _digest(codec)
        self.moments = {field: ChanMoments() for field in NUMERICAL_FIELDS}
        self.packet_rows = 0

    def update(self, session_id, view, *, side='post'):
        _require(side == 'post' and session_id in self.allowed and session_id not in self.seen,
                 'each authorized train-post parent exactly once; no pre/view/alias duplication')
        presence, observed = view['presence'], view['observed']
        _require(isinstance(presence, torch.Tensor) and presence.ndim == 2
                 and presence.shape[1] == len(EXPERT_ORDER)
                 and torch.isfinite(presence).all() and ((presence == 0) | (presence == 1)).all(),
                 'binary original grouped natural expert presence')
        n = presence.shape[0]
        _require(observed.dtype == torch.bool and observed.shape == (n, len(FIELDS))
                 and observed.device == presence.device, 'original named-field observed mask')
        for field in NUMERICAL_FIELDS:
            value = view['field_values'][field]
            _require(value.device == presence.device and value.shape[0] == n
                     and value.dtype == torch.float32, 'same-view original codec FP32 input')
            expert = FIELD_EXPERT[field]
            active = presence[:, EXPERT_ORDER.index(expert)] > 0
            obs = observed[:, FIELDS.index(field)]
            _require(not (obs & ~active).any(), 'observed field implies natural expert presence')
            self.moments[field].update(value.reshape(-1)[active], obs[active])
        self.packet_rows += n
        self.seen.add(session_id)
        return self

    def record(self):
        _require(self.seen == self.allowed, 'all and only authorized train-post parents consumed')
        return dict(schema=SCHEMA, passed=True, fit_side='post',
            train_post_ids=self.train_post_ids, codec_sha256=self.codec_sha256,
            packet_rows=self.packet_rows, parents=len(self.seen),
            field_order=list(NUMERICAL_FIELDS), expert_order=list(EXPERT_ORDER),
            fields={field: dict(self.moments[field].record(), expert=FIELD_EXPERT[field])
                    for field in NUMERICAL_FIELDS},
            accumulation='FP32 codec inputs promoted to FP64 Chan; population M2/N',
            weights='one actual active-expert scalar row; no class/connection/view/alias weights',
            missing_policy='include codec zero for missing field within naturally active expert',
            numerical_pre_reads=0, validation_reads=0, test_reads=0)


def statistics_from_encoded_batches(batches, codec, train_ids=None, clock=None):
    """Pure encoded-input API: iterable of ``(session_id, view)`` once per post.

    ``view`` is the original Reader ABI: field_values, presence and observed;
    the latter covers the fixed 29-field order.  No role/file reader is used.
    Explicit train IDs default to the independently provided codec member list.
    """
    ids = codec['train_post_ids'] if train_ids is None else train_ids
    accumulator = PopulationStatistics(ids, codec)
    for session_id, view in batches:
        if clock is not None:
            clock.guard()
        accumulator.update(session_id, view, side='post')
    return accumulator.record()


def compute_statistics(reader, codec, clock):
    """Caller-owned legal Reader; once per training post, no neural forward."""
    rows = sorted(reader.train, key=lambda row: row['session_id'])
    accumulator = PopulationStatistics([row['session_id'] for row in rows], codec)
    context = (reader._batch_events('bn1_population_train_post_batch')
               if hasattr(reader, '_batch_events') else nullcontext())
    with context:
        for row in rows:
            clock.guard()
            view, _, _ = reader.batch_rows([row], 'post', codec, split='train')
            accumulator.update(row['session_id'], view)
            if hasattr(clock, 'event'):
                clock.event('bn1_population_train_post_projection', session_id=row['session_id'],
                            side='post', split='train', packet_rows=int(view['presence'].shape[0]))
    result = accumulator.record()
    if hasattr(reader, 'scope'):
        result['scope_id'] = reader.scope['id']
    result['inner_repeat'] = getattr(reader, 'inner_repeat', None)
    return result


def _registry_objects(model):
    embedder = model.shared_field_embedder
    fields = {}
    for field in NUMERICAL_FIELDS:
        key = embedder.field_to_key_map[field]
        layer = embedder.embedding_layers[key]
        _require(isinstance(layer, nn.Sequential) and isinstance(layer[0], nn.BatchNorm1d),
                 'numerical BN->Linear interface: '+field)
        module = layer[0]
        _require(module.num_features == 1 and module.affine and module.track_running_stats
                 and module.eps == EPS and module.weight.numel() == module.bias.numel() == 1
                 and module.weight.dtype == module.bias.dtype == module.running_mean.dtype
                 == module.running_var.dtype == torch.float32,
                 'original scalar affine tracked BN policy: '+field)
        fields[field] = module
    _require(len({id(module) for module in fields.values()}) == 17,
             '17 distinct numerical BN objects')
    bn = {id(module): module for module in model.modules() if isinstance(module, nn.BatchNorm1d)}
    _require(set(bn) == {id(module) for module in fields.values()}, 'no undeclared independent BN')
    aliases = {field: [] for field in NUMERICAL_FIELDS}
    byid = {id(module): field for field, module in fields.items()}
    for name, module in model.named_modules(remove_duplicate=False):
        if id(module) in byid:
            aliases[byid[id(module)]].append(name)
    for field, module in fields.items():
        canonical = 'shared_field_embedder.embedding_layers.'+embedder.field_to_key_map[field]+'.0'
        expected = {canonical, *('experts.'+expert+'.field_embedder.'+canonical.split('.', 1)[1]
                                for expert in EXPERT_ORDER)}
        _require(set(aliases[field]) == expected, 'unchanged shared five-expert BN aliases: '+field)
    return fields, aliases


def batchnorm_registry(model):
    fields, aliases = _registry_objects(model)
    return dict(schema='PTT-BN1-module-registry-v1', passed=True, unique_BN=17,
        alias_paths=sum(len(value) for value in aliases.values()), affine_scalars=34,
        independent_running_buffers=51,
        fields={field: dict(canonical_path=next(path for path in aliases[field]
                                if path.startswith('shared_field_embedder.')),
            aliases=sorted(aliases[field]), alias_count=len(aliases[field]), object_id=id(module),
            expert=FIELD_EXPERT[field], eps=module.eps, num_features=module.num_features,
            fixed_population=isinstance(module, FixedPopulationBatchNorm1d),
            weight_requires_grad=module.weight.requires_grad, bias_requires_grad=module.bias.requires_grad,
            counter=int(module.num_batches_tracked.item()), dtype=str(module.weight.dtype))
            for field, module in fields.items()})


class FixedPopulationBatchNorm1d(nn.BatchNorm1d):
    """BN-compatible learned affine, fixed population buffers in every mode."""
    def forward(self, value):
        self._check_input_dim(value)
        _require(self.running_mean is not None and self.running_var is not None,
                 'fixed population buffers must exist')
        return F.batch_norm(value, self.running_mean, self.running_var,
                            self.weight, self.bias, training=False, momentum=0., eps=self.eps)


def _validate_record(stats):
    _require(stats.get('schema') == SCHEMA and stats.get('passed') is True
             and stats.get('fit_side') == 'post' and set(stats['fields']) == set(NUMERICAL_FIELDS),
             'complete registered train-post fixed statistics')
    for field, row in stats['fields'].items():
        n, mu, variance = row['N'], row['mu'], row['variance']
        _require(type(n) is int and n >= 0 and row['eps'] == EPS
                 and math.isfinite(mu) and math.isfinite(variance) and variance >= 0
                 and math.isfinite(row['M2']) and row['M2'] >= 0, 'finite exact population record: '+field)
        _require(type(row['observed_rows']) is int and type(row['missing_zero_rows']) is int
                 and row['observed_rows'] >= 0 and row['missing_zero_rows'] >= 0
                 and row['observed_rows']+row['missing_zero_rows'] == n,
                 'exact observed plus missing-zero input count')
        _require(row['fallback'] == (n < 2) and
                 ((n < 2 and mu == 0 and variance == 1.) or
                  (n >= 2 and variance == row['M2']/n)), 'exact support / population variance policy')


def apply_fixed_statistics(model, stats, freeze_affine=False):
    """In-place, preserve affine Parameters, counter, shared object aliases.

    Use a caller-owned checkpoint clone for frozen diagnostics.  This operation
    changes only the clone's mean/variance and BN implementation.  Checkpoint
    loaders must construct/apply this policy and call validation; an ordinary
    BN object loaded with identical tensor keys is explicitly rejected there.
    """
    _require(type(freeze_affine) is bool, 'explicit affine policy')
    _validate_record(stats)
    old_fields, _ = _registry_objects(model)
    replacements = {}
    for field, old in old_fields.items():
        new = FixedPopulationBatchNorm1d(1, eps=old.eps, momentum=old.momentum,
                                       affine=True, track_running_stats=True)
        # Preserve parameter objects (including requires_grad) and counters.
        new.weight, new.bias = old.weight, old.bias
        new.running_mean, new.running_var = old.running_mean, old.running_var
        new.num_batches_tracked = old.num_batches_tracked
        new.train(old.training)
        with torch.no_grad():
            new.running_mean.copy_(new.running_mean.new_tensor([stats['fields'][field]['mu']]))
            new.running_var.copy_(new.running_var.new_tensor([stats['fields'][field]['variance']]))
        if freeze_affine:
            new.weight.requires_grad_(False)
            new.bias.requires_grad_(False)
        replacements[id(old)] = new
    visited = set()
    def replace(module):
        if id(module) in replacements:
            return replacements[id(module)]
        if id(module) in visited:
            return module
        visited.add(id(module))
        for name, child in tuple(module._modules.items()):
            if child is not None:
                module._modules[name] = replace(child)
        return module
    replace(model)
    model.ptt_normalization_policy = SCHEMA
    model.ptt_normalization_statistics_sha256 = _digest(stats)
    validate_fixed_statistics(model, stats)
    return model


def validate_fixed_statistics(model, stats):
    _validate_record(stats)
    fields, _ = _registry_objects(model)
    for field, module in fields.items():
        _require(isinstance(module, FixedPopulationBatchNorm1d),
                 'checkpoint must use fixed-population implementation, never ordinary BN')
        _require(torch.isfinite(module.running_mean).all() and torch.isfinite(module.running_var).all()
                 and (module.running_var >= 0).all(), 'finite once-rounded FP32 statistics: '+field)
        _require(torch.equal(module.running_mean, module.running_mean.new_tensor([stats['fields'][field]['mu']]))
                 and torch.equal(module.running_var,
                                 module.running_var.new_tensor([stats['fields'][field]['variance']])),
                 'exact once-rounded FP32 registered buffers: '+field)
    return dict(passed=True, schema=SCHEMA, unique_BN=17, alias_paths=102,
                learned_affine_preserved=True, fixed_mean_variance=True)


class BatchNormInputAudit:
    """Unique-object pre-hooks; caller performs one canonical post sweep.

    Hooks inspect actual BN inputs before masking/affine.  They never perform a
    model forward themselves and intentionally count a replay/view twice, so a
    mistaken repeated sweep fails against the once-per-parent reference.
    """
    def __init__(self, model):
        self.fields, _ = _registry_objects(model)
        self.moments = {field: ChanMoments() for field in NUMERICAL_FIELDS}
        self.calls = {field: 0 for field in NUMERICAL_FIELDS}
        self.handles = []

    def __enter__(self):
        for field, module in self.fields.items():
            def hook(_module, inputs, name=field):
                _require(len(inputs) == 1, 'one scalar BN input tensor')
                self.moments[name].update(inputs[0])
                self.calls[name] += 1
            self.handles.append(module.register_forward_pre_hook(hook))
        return self

    def __exit__(self, *_exc):
        for handle in self.handles:
            handle.remove()
        self.handles.clear()

    def verify(self, expected, *, atol=1e-4, rtol=1e-4):
        _validate_record(expected)
        rows = {}
        for field, moment in self.moments.items():
            actual, reference = moment.record(), expected['fields'][field]
            _require(actual['N'] == reference['N'], 'actual hook input count: '+field)
            differences = {}
            for key in ('mu', 'M2', 'variance'):
                error = abs(actual[key]-reference[key])
                _require(error <= float(atol)+float(rtol)*abs(reference[key]),
                         'actual hook population '+key+': '+field)
                differences[key] = error
            rows[field] = dict(N=actual['N'], unique_hook_calls=self.calls[field], absolute_error=differences)
        return dict(passed=True, unique_hooks=17, rows=rows,
                    atol=float(atol), rtol=float(rtol), alias_repetition=False)


install_input_hooks = BatchNormInputAudit
