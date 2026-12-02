"""Synthetic-only fit contract, fixed-buffer and JSON-boundary acceptance.

No role Reader, traffic, real weights or business training is loaded.  The
independent engineering runner supplies the original A/B CUDA replay tests.
"""
from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace
from time import perf_counter
from pathlib import Path
import json

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_bn1.normalization import statistics_from_encoded_batches, apply_fixed_statistics
from eval.proxytracer_ptt_bn1.test_normalization import TinySharedModel, fixture_batches
from . import fit


def _rejected(callback):
    try:
        callback()
    except (RuntimeError, ValueError, TypeError):
        return
    raise AssertionError('invalid synthetic fit contract was accepted')


def run_synthetic():
    if not torch.cuda.is_available():
        raise RuntimeError('BN1 P3 synthetic fit acceptance requires CUDA')
    started = perf_counter()
    torch.set_num_threads(1)
    torch.manual_seed(2026111508)
    torch.cuda.manual_seed_all(2026111508)

    # A/B tensor outputs may be huge; the logging boundary must retain only the
    # original scalar objective and primitive training audit, exactly once.
    tensor = torch.ones(3, 128, device='cuda:0')
    value = fit.json_step(dict(loss=.25, audit=dict(passed=True, seconds=.1, phase='A'),
        visit_representations=[tensor], visit_logits=[tensor], CUDA_tensor=tensor))
    assert set(value) == {'loss', 'audit'} and value['loss'] == .25
    json.dumps(value, allow_nan=False)
    _rejected(lambda: fit.json_step(dict(loss=float('nan'), audit={})))
    _rejected(lambda: fit.json_step(dict(loss=1., audit=dict(accidental_tensor=tensor))))

    # Object/alias-aware fixed-buffer checks permit gamma/beta learning, while
    # detecting even one counter or population-buffer change.
    batches, codec = fixture_batches('cuda:0')
    statistics = statistics_from_encoded_batches(batches, codec)
    model = TinySharedModel().cuda()
    apply_fixed_statistics(model, statistics)
    buffers = fit.fixed_buffers(model)
    affine = fit.affine_state(model)
    fit.assert_fixed_buffers(model, buffers, statistics)
    first = model.shared_field_embedder.embedding_layers['ip__len'][0]
    with torch.no_grad():
        first.weight.add_(.01)
        first.bias.add_(.02)
    change = fit.affine_change(model, affine)
    assert change['changed_fields'] == 1
    fit.assert_fixed_buffers(model, buffers, statistics)
    with torch.no_grad():
        first.num_batches_tracked.add_(1)
    _rejected(lambda: fit.assert_fixed_buffers(model, buffers, statistics))
    with torch.no_grad():
        first.num_batches_tracked.sub_(1)
    fit.assert_fixed_buffers(model, buffers, statistics)

    # Immutable A authorization is role- and policy-specific; changing a fold,
    # member, source, recipe, seed, codec or moments must not look compatible.
    reader = SimpleNamespace(arm='Full-P', inner_repeat=2,
        scope=dict(id='S1-DOM-vless-1'), train=[dict(session_id=key) for key, _ in batches])
    source = dict(source_sha256='a'*64)
    context = dict(schema=fit.A_SCHEMA, phase='A', scope_id=reader.scope['id'], inner_repeat=2,
        arm='Full-P', train_ids=[row['session_id'] for row in reader.train], recipe=fit.RECIPE,
        seed=fit.SEED, codec_sha256=c.digest(codec), statistics_sha256=c.digest(statistics),
        source_sha256=source['source_sha256'])
    accepted = dict(passed=True, identity_context=context, identity_sha256=c.digest(context),
                    production_complete=True, physical_A_updates=100)
    assert fit.validate_a_identity(accepted, reader, fit.RECIPE, fit.SEED, codec, statistics, source) == context
    changes = dict(inner_repeat=3, scope_id='S1-DOM-shadowsocks-1', arm='Full-SUP',
        train_ids=list(reversed(context['train_ids'])), seed=fit.SEED+1,
        codec_sha256='b'*64, statistics_sha256='c'*64, source_sha256='d'*64,
        recipe={**fit.RECIPE, 'lr_a': .001})
    for key, other in changes.items():
        bad = deepcopy(accepted)
        bad['identity_context'][key] = other
        bad['identity_sha256'] = c.digest(bad['identity_context'])
        _rejected(lambda candidate=bad: fit.validate_a_identity(
            candidate, reader, fit.RECIPE, fit.SEED, codec, statistics, source))
    short = {**accepted, 'production_complete': False, 'physical_A_updates': 3}
    _rejected(lambda: fit.validate_a_identity(short, reader, fit.RECIPE, fit.SEED, codec, statistics, source))
    assert fit.validate_a_identity(short, reader, fit.RECIPE, fit.SEED, codec,
                                   statistics, source, engineering=True) == context
    state = fit.state(model, encoder_only=True)
    assert all(value.device.type == 'cpu' and not value.requires_grad for value in state.values())
    assert fit.SNAPSHOT_SCHEMA == 'typed_bn1_p3'
    torch.cuda.synchronize()
    return dict(passed=True, synthetic_only=True, real_data_reads=0, real_model_reads=0,
        model_forward_calls=0, optimizer_steps=0, business_training_runs=0,
        CUDA_outputs_excluded_from_JSON=True, fixed_buffer_counter_mutation_detected=True,
        affine_change_allowed=True, strict_same_role_A_identity_rejections=len(changes),
        engineering_A_production_rejected=True, typed_snapshot='typed_bn1_p3',
        seconds=perf_counter()-started)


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
