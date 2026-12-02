"""Synthetic normalization/moment/alias acceptance; no traffic or checkpoint I/O."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
from time import perf_counter

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
from torch import nn

from .normalization import (
    EPS, NUMERICAL_FIELDS, EXPERT_FIELDS, EXPERT_ORDER, FIELDS, FIELD_EXPERT,
    ChanMoments, statistics_from_encoded_batches, batchnorm_registry,
    apply_fixed_statistics, validate_fixed_statistics, FixedPopulationBatchNorm1d,
    BatchNormInputAudit,
)


class TinyEmbedding(nn.Module):
    def __init__(self):
        super().__init__()
        self.field_to_key_map = {field: field.replace('.', '__') for field in FIELDS}
        self.embedding_layers = nn.ModuleDict()
        for index, field in enumerate(NUMERICAL_FIELDS):
            norm = nn.BatchNorm1d(1)
            with torch.no_grad():
                norm.weight.fill_(.8+.01*index)
                norm.bias.fill_(.02*index)
                norm.running_mean.fill_(.1*index)
                norm.running_var.fill_(1+.1*index)
                norm.num_batches_tracked.fill_(13+index)
            self.embedding_layers[self.field_to_key_map[field]] = nn.Sequential(norm, nn.Linear(1, 4))


class TinyExpert(nn.Module):
    def __init__(self, embedder):
        super().__init__()
        self.field_embedder = embedder


class TinySharedModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.shared_field_embedder = TinyEmbedding()
        self.experts = nn.ModuleDict({expert: TinyExpert(self.shared_field_embedder) for expert in EXPERT_ORDER})

    def forward(self, view):
        # The real grouped ABI: each active expert consumes all its declared
        # fields, including encoded missing zeros.  Each BN object is called
        # through its expert alias rather than through the shared root path.
        n = view['presence'].shape[0]
        result = next(self.parameters()).new_zeros((n, 4))
        for expert in EXPERT_ORDER:
            selected = torch.nonzero(view['presence'][:, EXPERT_ORDER.index(expert)] > 0).view(-1)
            if not selected.numel():
                continue
            embedder = self.experts[expert].field_embedder
            contribution = result.new_zeros((selected.numel(), 4))
            for field in EXPERT_FIELDS[expert]:
                if field in NUMERICAL_FIELDS:
                    value = view['field_values'][field].reshape(-1, 1)[selected]
                    contribution = contribution+embedder.embedding_layers[embedder.field_to_key_map[field]](value)
            result = result.index_add(0, selected, contribution)
        return result


def fixture_batches(device):
    n = 36
    generator = torch.Generator().manual_seed(2026111506)
    presence = (torch.rand(n, 5, generator=generator) > .35)
    presence[:, EXPERT_ORDER.index('ip')] = True
    presence[:, EXPERT_ORDER.index('tcp_options')] = False  # no support
    presence[:, EXPERT_ORDER.index('tls_record')] = False
    presence[4, EXPERT_ORDER.index('tls_record')] = True  # N=1 support
    observed = torch.zeros(n, len(FIELDS), dtype=torch.bool)
    values = {}
    for field in FIELDS:
        active = presence[:, EXPERT_ORDER.index(FIELD_EXPERT[field])]
        obs = (torch.rand(n, generator=generator) > .4) & active
        if field not in NUMERICAL_FIELDS:
            # At least one real categorical field establishes natural expert
            # presence even when all its numeric fields are missing.
            obs = active.clone()
            value = torch.zeros(n, dtype=torch.long)
        else:
            value = torch.randn(n, generator=generator)
            value[~obs] = 0.
            if field == 'ip.frag_offset':
                value.zero_()  # supported, exactly constant, no variance floor
        observed[:, FIELDS.index(field)] = obs
        values[field] = value.to(device)
    presence, observed = presence.to(device=device, dtype=torch.float32), observed.to(device)
    packages = []
    for index, (start, stop) in enumerate(((0, 9), (9, 22), (22, 36))):
        packages.append(('synthetic-'+str(index), dict(
            field_values={field: value[start:stop] for field, value in values.items()},
            presence=presence[start:stop], observed=observed[start:stop])))
    codec = dict(train_post_ids=sorted(key for key, _ in packages),
                 numerical={field: {} for field in NUMERICAL_FIELDS})
    return packages, codec


def _direct_reference(packages, field):
    values = [view['field_values'][field].reshape(-1)[
        view['presence'][:, EXPERT_ORDER.index(FIELD_EXPERT[field])] > 0].double()
        for _, view in packages]
    value = torch.cat(values)
    if value.numel() < 2:
        return value.numel(), 0., 1., 0. if value.numel() == 0 else float(((value-value.mean())**2).sum())
    variance, mu = torch.var_mean(value, correction=0)
    return value.numel(), float(mu), float(variance), float(variance*value.numel())


def _close_number(a, b, *, atol=1e-12, rtol=1e-12):
    assert abs(a-b) <= atol+rtol*abs(b), (a, b)


def _snapshot_buffers(model):
    return {name: value.detach().clone() for name, value in model.named_buffers()}


def run_synthetic():
    if not torch.cuda.is_available():
        raise RuntimeError('BN1 normalization acceptance requires CUDA; no CPU model fallback')
    started = perf_counter()
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.manual_seed(2026111506)
    torch.cuda.manual_seed_all(2026111506)
    packages, codec = fixture_batches('cuda:0')
    reference = statistics_from_encoded_batches(packages, codec)
    reverse = statistics_from_encoded_batches(list(reversed(packages)), codec)
    cpu_packages = [(sid, dict(field_values={key: value.cpu() for key, value in view['field_values'].items()},
        presence=view['presence'].cpu(), observed=view['observed'].cpu())) for sid, view in packages]
    cpu_reference = statistics_from_encoded_batches(cpu_packages, codec)
    max_moment_error = 0.
    for field in NUMERICAL_FIELDS:
        row = reference['fields'][field]
        n, mu, variance, m2 = _direct_reference(packages, field)
        assert row['N'] == n
        for key, value in (('mu', mu), ('variance', variance), ('M2', m2)):
            _close_number(row[key], value)
            _close_number(row[key], reverse['fields'][field][key])
            _close_number(row[key], cpu_reference['fields'][field][key])
            max_moment_error = max(max_moment_error, abs(row[key]-value))
        assert row['observed_rows']+row['missing_zero_rows'] == n
    assert reference['fields']['ip.frag_offset']['variance'] == 0.
    assert reference['fields']['tcp.options.mss_val']['N'] == 0
    assert reference['fields']['tls.record.length']['N'] == 1
    assert reference['fields']['tls.record.length']['mu'] == 0.
    assert reference['fields']['tls.record.length']['variance'] == 1.
    assert sum(row['missing_zero_rows'] for row in reference['fields'].values()) > 0
    try:
        statistics_from_encoded_batches(packages+[packages[0]], codec)
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate visit/view unexpectedly counted')
    for bad_m2 in (-1., float('nan'), float('inf')):
        bad = deepcopy(reference)
        bad['fields']['ip.len']['M2'] = bad_m2
        try:
            apply_fixed_statistics(TinySharedModel().cuda(), bad)
        except ValueError:
            pass
        else:
            raise AssertionError('invalid M2 silently accepted')

    model = TinySharedModel().cuda()
    old_registry = batchnorm_registry(model)
    assert old_registry['unique_BN'] == 17 and old_registry['alias_paths'] == 102
    original_affine = {name: (id(value), value.detach().clone(), value.requires_grad)
                       for name, value in model.named_parameters() if '.0.' in name}
    old_counters = {name: value.clone() for name, value in model.named_buffers()
                    if name.endswith('num_batches_tracked')}
    apply_fixed_statistics(model, reference)
    assert validate_fixed_statistics(model, reference)['passed']
    registry = batchnorm_registry(model)
    assert registry['affine_scalars'] == 34 and registry['independent_running_buffers'] == 51
    for name, value in model.named_parameters():
        if name in original_affine:
            identity, original, requires_grad = original_affine[name]
            assert id(value) == identity and torch.equal(value, original) and value.requires_grad == requires_grad
    for name, value in model.named_buffers():
        if name in old_counters:
            assert torch.equal(value, old_counters[name])
    fixed_buffers = _snapshot_buffers(model)

    # Hooks through all expert aliases collect each actual field input once.
    model.eval()
    with BatchNormInputAudit(model) as audit, torch.no_grad():
        full_outputs = [model(view) for _, view in packages]
    hook_record = audit.verify(reference)

    # Batch partition/order changes with identical fixed rows preserve output.
    partition_max = 0.
    with torch.no_grad():
        for (_, view), expected in zip(packages, full_outputs):
            parts = []
            for start in range(0, len(expected), 3):
                stop = min(start+3, len(expected))
                small = dict(field_values={key: value[start:stop] for key, value in view['field_values'].items()},
                    presence=view['presence'][start:stop], observed=view['observed'][start:stop])
                parts.append(model(small))
            actual = torch.cat(parts)
            torch.testing.assert_close(actual, expected, atol=1e-4, rtol=1e-4)
            partition_max = max(partition_max, float((actual-expected).abs().max()))

    # Exact normalization (not whole-model dropout) and derivatives in both modes.
    norm = model.shared_field_embedder.embedding_layers['ip__len'][0]
    assert isinstance(norm, FixedPopulationBatchNorm1d) and isinstance(norm, nn.BatchNorm1d)
    values = torch.tensor([[-2.], [0.], [1.5]], device='cuda:0', requires_grad=True)
    model.train()
    output_train = norm(values)
    gradient_train = torch.autograd.grad(output_train.square().sum(), (values, norm.weight, norm.bias))
    model.eval()
    output_eval = norm(values)
    gradient_eval = torch.autograd.grad(output_eval.square().sum(), (values, norm.weight, norm.bias))
    assert torch.equal(output_train, output_eval)
    for a, b in zip(gradient_train, gradient_eval):
        assert torch.equal(a, b)

    # Synthetic update: gamma/beta remain learnable, fixed buffers/counters do not.
    model.train()
    old_weight = norm.weight.detach().clone()
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    optimizer.zero_grad(set_to_none=True)
    loss = model(packages[0][1]).square().mean()
    loss.backward()
    assert norm.weight.grad is not None and norm.bias.grad is not None
    assert torch.isfinite(norm.weight.grad).all() and torch.isfinite(norm.bias.grad).all()
    optimizer.step()
    assert not torch.equal(norm.weight, old_weight)
    for name, value in model.named_buffers():
        assert torch.equal(value, fixed_buffers[name]), name

    # Reconstruct policy then load tensor state. Ordinary BN reload must fail
    # explicit policy verification even though PyTorch tensor names match.
    state = deepcopy(model.state_dict())
    reloaded = TinySharedModel().cuda()
    apply_fixed_statistics(reloaded, reference)
    reloaded.load_state_dict(state, strict=True)
    validate_fixed_statistics(reloaded, reference)
    ordinary = TinySharedModel().cuda()
    ordinary.load_state_dict(state, strict=True)
    try:
        validate_fixed_statistics(ordinary, reference)
    except ValueError:
        pass
    else:
        raise AssertionError('ordinary-BN reload silently accepted fixed policy')
    torch.cuda.synchronize()
    return dict(passed=True, synthetic_only=True, captures_read=0, real_data_read=0,
        business_training_runs=0, synthetic_affine_optimizer_updates=1,
        independent_BN=17, alias_paths=102, affine_scalars=34, independent_running_buffers=51,
        actual_input_hook=hook_record, FP64_population_max_abs=max_moment_error,
        partition_max_abs=partition_max, train_eval_normalization_and_gradients_exact=True,
        fixed_buffers_and_counter_unchanged=True, affine_parameter_identity_preserved=True,
        checkpoint_policy_reconstruction_passed=True, ordinary_BN_rejected_by_policy_validation=True,
        population_denominator='N', no_new_variance_floor=True, original_eps=EPS,
        CPU_CUDA_FP64_reference=True, seconds=perf_counter()-started)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = run_synthetic()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, sort_keys=True, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, sort_keys=True))
