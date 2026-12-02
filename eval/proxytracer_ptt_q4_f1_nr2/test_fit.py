"""Synthetic-only fusion-fit purpose/identity/state/JSON interface checks."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
import json

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
from torch import nn

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_bn1.normalization import statistics_from_encoded_batches, apply_fixed_statistics
from eval.proxytracer_ptt_bn1.test_normalization import TinySharedModel, fixture_batches
from . import fit


def _rejected(callback):
    try:
        callback()
    except (RuntimeError, ValueError, TypeError):
        return
    raise AssertionError('invalid fusion fit contract unexpectedly accepted')


def _asset_fixture(engineering=False):
    reader = SimpleNamespace(scope=dict(id='S1-DOM-vless-1'), inner_repeat=2,
        train=[dict(session_id='synthetic-'+str(index)) for index in range(3)])
    codec = dict(train_post_ids=[row['session_id'] for row in reader.train])
    stats, scale = dict(synthetic='BN population'), dict(synthetic='STAT178 scale')
    source = dict(source_sha256='a'*64)
    context = dict(schema=fit.A_SCHEMA, phase='A', scope_id=reader.scope['id'], inner_repeat=2,
        arm='Full-P', train_ids=[row['session_id'] for row in reader.train], recipe=fit.RECIPE, seed=fit.SEED,
        codec_sha256=c.digest(codec), statistics_sha256=c.digest(stats), stat_scale_sha256=c.digest(scale),
        source_sha256=source['source_sha256'], normalization_policy=fit.NORMALIZATION_SCHEMA, pooling_policy=fit.POOLING_POLICY,
        representation=192, model=fit.READOUT, engineering=engineering, engineering_override=engineering,
        step_limit=3 if engineering else None)
    accepted = dict(passed=True, schema='PTT-Q4-F1-NR2-A-complete-v1', identity_context=context,
        identity_sha256=c.digest(context), production_complete=not engineering,
        physical_A_updates=3 if engineering else 100, physical_B_updates=0)
    return accepted, reader, codec, stats, scale, source


def run_synthetic():
    if not torch.cuda.is_available():
        raise RuntimeError('Q4-F1 synthetic fit checks require CUDA')
    started = perf_counter()
    torch.manual_seed(2026111602)
    torch.cuda.manual_seed_all(2026111602)
    tensor = torch.ones(3, 192, device='cuda:0')
    logged = fit.json_step(dict(loss=.25, audit=dict(passed=True, phase='A', seconds=.1),
        visit_representations=[tensor], visit_logits=[None]*4, header_representations=[tensor]))
    assert set(logged) == {'loss', 'audit'}
    json.dumps(logged, allow_nan=False)
    _rejected(lambda: fit.json_step(dict(loss=float('nan'), audit={})))
    _rejected(lambda: fit.json_step(dict(loss=1., audit=dict(accidental_tensor=tensor))))

    full, reader, codec, stats, scale, source = _asset_fixture()
    assert fit.validate_a_identity(full, reader, fit.RECIPE, fit.SEED, codec, stats, scale, source)
    short, *_ = _asset_fixture(True)
    _rejected(lambda: fit.validate_a_identity(short, reader, fit.RECIPE, fit.SEED,
                                             codec, stats, scale, source, engineering=False))
    assert fit.validate_a_identity(short, reader, fit.RECIPE, fit.SEED,
                                   codec, stats, scale, source, engineering=True)
    changes = dict(inner_repeat=3, scope_id='S1-DOM-shadowsocks-1', seed=fit.SEED+1,
        arm='Full-SUP', recipe={**fit.RECIPE, 'lr_a': .001}, train_ids=list(reversed(codec['train_post_ids'])),
        codec_sha256='b'*64, statistics_sha256='c'*64, stat_scale_sha256='d'*64,
        source_sha256='e'*64, normalization_policy='ordinary BN', representation=128,
        model='PTT-header128', schema='PTT-BN1-P3-A-identity-v1', pooling_policy='old-index-add')
    for key, value in changes.items():
        bad = deepcopy(full)
        bad['identity_context'][key] = value
        bad['identity_sha256'] = c.digest(bad['identity_context'])
        _rejected(lambda candidate=bad: fit.validate_a_identity(
            candidate, reader, fit.RECIPE, fit.SEED, codec, stats, scale, source))

    # Real module types, no model forward: changing the B head must preserve
    # the A-trained stat encoder, fixed populations and all other parameters.
    batches, moment_codec = fixture_batches('cuda:0')
    population = statistics_from_encoded_batches(batches, moment_codec)
    model = TinySharedModel().cuda()
    model.stat_encoder = nn.Sequential(nn.Linear(178, 64), nn.LeakyReLU()).cuda()
    model.aggregator = nn.Sequential(nn.LayerNorm(192), nn.Linear(192, 256),
        nn.LeakyReLU(), nn.Dropout(.3), nn.Linear(256, 5)).cuda()
    model.stat_direct = nn.Linear(178, 5, bias=False).cuda()
    model.ptt_classes = 5
    apply_fixed_statistics(model, population)
    buffers = fit.fixed_buffers(model)
    nonhead = fit.state(model, True)
    assert 'stat_encoder.0.weight' in nonhead
    assert not any(name.startswith(('aggregator.', 'stat_direct.')) for name in nonhead)
    model.aggregator.requires_grad_(False)
    model.stat_direct.requires_grad_(False)
    frozen = fit._head_state(model)
    fit._head_frozen(model, frozen)
    fit.reset_fusion_head(model, fit.SEED+500000)
    now = fit.state(model, True)
    assert all(torch.equal(value, now[name]) for name, value in nonhead.items())
    fit.assert_fixed_buffers(model, buffers, population)
    assert model.stat_direct.bias is None and model.aggregator[0].normalized_shape == (192,)
    assert all(value.requires_grad for value in model.aggregator.parameters())
    assert all(value.requires_grad for value in model.stat_direct.parameters())
    _rejected(lambda: fit._head_frozen(model, frozen))
    assert fit.SNAPSHOT_SCHEMA == 'typed_q4_f1_nr2'
    torch.cuda.synchronize()
    return dict(passed=True, synthetic_only=True, real_data_reads=0, real_model_reads=0,
        forward_calls=0, optimizer_steps=0, business_training_runs=0,
        JSON_loss_audit_only=True, invalid_identity_rejections=len(changes),
        engineering_A_cannot_initialize_production_B=True,
        engineering_A_can_initialize_explicit_engineering_B=True,
        frozen_A_paths_and_independent_B_reset=True, stat_encoder_and_fixed_BN_preserved=True,
        unique_typed_schema='typed_q4_f1_nr2', seconds=perf_counter()-started)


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
