"""Small synthetic CUDA tests for the CMA1 kernel and exposed latent cloud."""
from common import *
import copy
import numpy as np
import pandas as pd
import torch
from kernel_adapter import adapter, audit_pool_scope
from latent_cloud import make_visit, summarize, summarize_many, summarize_clouds


def batch_replay():
    """No fits or traffic values: ragged masks, zeros, integer extremes only."""
    a = adapter()
    clouds = []
    lengths = [1, 2, 3, 5, 8, 9, 17]
    for index, n in enumerate(lengths):
        rows = []
        for j in range(n):
            if (index+j) % 3 == 0:
                rows.append([20+j, 0, 3, 0, 8+j, 0, 2, 0, 1, 0, 1, 0])
            else:
                rows.append([1000+j*256, 2000+j*1024, 20, 30,
                             500+j*32, 900+j*64, 10, 15, 3, 3, 5, 5])
        atom = tensor(rows)
        latent = a.encode(atom)[None].expand(8, n, 12).clone()
        zero_atom, _ = a.decode(latent.reshape(-1, 12))
        features0, _ = a.summarize_views(zero_atom.reshape(8, n, 12))
        clouds.append(dict(latent=latent, zscale=tensor([.25]*12), features0=features0,
            audit=dict(visits=[dict(donor_index_sha256='synthetic-fixed-donor')])) )
    # Exact zero lies near the representable integer limit and makes the
    # safe-integer-sum test take its unpadded-F reduction fallback.
    huge = tensor([[2**52-4, 2**52-8, 20, 30, 100, 200, 10, 15, 3, 3, 5, 5]]*5)
    z = a.encode(huge)[None].expand(8, 5, 12).clone()
    decoded, _ = a.decode(z.reshape(-1, 12))
    features0, _ = a.summarize_views(decoded.reshape(8, 5, 12))
    clouds.append(dict(latent=z, zscale=tensor([.25]*12), features0=features0,
        audit=dict(visits=[dict(donor_index_sha256='synthetic-fixed-donor')])) )
    deltas = tensor([[0.]*12, [.03125, -.03125]*6, [-.03125, .03125]*6])
    got, audits = summarize_clouds(clouds, deltas)
    reference = torch.stack([torch.stack([summarize(c, delta) for c in clouds])
                             for delta in deltas])
    require(torch.equal(got, reference),
            'Power-two padded cloud batching differs from original per-visit formula')
    error = float((got-reference).abs().max())
    repeated, repeated_audits = summarize_clouds(clouds, deltas)
    require(torch.equal(got, repeated), 'Cached cloud layout changed deterministic output')
    require(audits == repeated_audits and all(v['feasible'] for v in audits),
            'Cached cloud layout changed candidate feasibility or counts')
    for i, delta in enumerate(deltas):
        expected_counts = {name: 0 for name in audits[i] if name != 'feasible'}
        for cloud in clouds:
            shifted = cloud['latent']+(cloud['zscale']*delta)[None, None]
            _, record = a.decode(shifted.reshape(-1, 12))
            for name, value in record.items():
                expected_counts[name] += value
        require(all(audits[i][name] == value for name, value in expected_counts.items()),
                'Batched per-candidate decoder audit differs from reference')
    # The same candidate cloud can be valid at delta=0 and overflow at +.25.
    unsafe = dict(clouds[-1], zscale=tensor([8.]*12))
    mixed, mixed_audit = summarize_clouds([unsafe], tensor([[0.]*12, [.25]*12]))
    require(mixed_audit[0]['feasible'] and not mixed_audit[1]['feasible'] and
            'Exp/count overflow; no clipping or retry' in mixed_audit[1]['reason'] and
            torch.equal(mixed[0, 0], summarize(unsafe, tensor([0.]*12))) and
            torch.isnan(mixed[1]).all(), 'Overflow candidate contaminated valid counterpart')
    failed = False
    try:
        summarize_clouds([unsafe], tensor([[.25]*12]))
    except RuntimeError as exc:
        failed = 'Exp/count overflow; no clipping or retry' in str(exc)
    require(failed, 'K1 no longer preserves original decoder failure')
    return dict(passed=True, maximum_error=error, output_shape=list(got.shape),
        exact=True, lengths=lengths+[5], candidates=3, M=8,
        zero_direction=True, integer_total_over_2pow53=True,
        padding_not_counted=True, deterministic_cache=True,
        decoder_audits_exact=True, invalid_candidate_isolated=True,
        single_candidate_original_failure=True,
        real_data_reads=0, scientific_fits=0)


def synthetic_frames(contents=9):
    rows = []
    for c in range(contents):
        for visit in range(4):
            for connection in range(2):
                if connection:
                    # A valid direction with no reverse payload or packets.
                    atom = [20+c+visit, 0, 3, 0, 8+c, 0, 2, 0, 1, 0, 1, 0]
                else:
                    atom = [1000+20*c+visit, 2000+30*c+visit, 20, 30,
                            500+10*c, 900+10*c, 10, 15, 3, 3, 5, 5]
                rows.append(dict(content_token='synthetic-content-'+str(c),
                    local_visit='synthetic-pre-'+str(c)+'-'+str(visit),
                    **dict(zip(ATOMIC, atom))))
    pre = pd.DataFrame(rows, columns=['content_token', 'local_visit', *ATOMIC])
    a = adapter()
    # Every target is itself decoded through the unchanged necessary codec.
    shifted = a.encode(tensor(pre[ATOMIC])) + tensor([.01, 0, .01, .01, .01, .01,
                                                   0, .01, .01, .01, .01, .01])
    values, _ = a.decode(shifted)
    paired = pre.copy()
    paired[ATOMIC] = values.cpu().numpy()
    grouped_pre, grouped_post = pre.copy(), paired.copy()
    grouped_pre.local_visit = 'group-pre-'+grouped_pre.local_visit
    grouped_post.local_visit = 'group-post-'+grouped_post.local_visit
    grouped_pre = grouped_pre.sample(frac=1, random_state=19103).reset_index(drop=True)
    grouped_post = grouped_post.sample(frac=1, random_state=19209).reset_index(drop=True)
    return dict(P=(pre, paired), G=(grouped_pre, grouped_post))


def run(cache_dir):
    """Only synthetic values are fitted; caller owns the P1 activity ledger."""
    a = adapter()
    frames = synthetic_frames(9)
    checks = []
    for kind, (pre, post) in frames.items():
        pool = a.fit_kernel(pre, post, kind, Path(cache_dir)/kind)
        scope = audit_pool_scope(pool, sorted(pre.content_token.unique()),
                                 ['excluded-content'])
        require(scope['logical_ridge'] == 10 and
                all(len(v['train_contents']) == (9 if v['held'] is None else 8)
                    for v in pool['audits']), 'Minimum source donor-8 scope')
        g = pre[pre.local_visit.eq(pre.local_visit.iloc[0])].reset_index(drop=True)
        cloud = make_visit(pool, g, 8, 'CMA1-synthetic', 'fixed-synthetic-key')
        zero = torch.zeros(12, device=device(), dtype=torch.float64)
        shifted = tensor([.03125, -.03125]*6)
        got = summarize(cloud, zero)
        moved = summarize(cloud, shifted)
        batched, _ = summarize_many(cloud, torch.stack([zero, shifted]))
        require(torch.equal(got, cloud['features0']) and torch.equal(got, batched[0])
                and torch.equal(moved, batched[1]), 'Cloud candidate batching changed output')
        n = len(g)
        require(got.shape == moved.shape == (8, 167) and
                torch.equal(got[:, 106], moved[:, 106]) and
                torch.equal(got[:, 106], tensor([float(np.log1p(n))]*8)),
                'Shared connection count lost under encoded shift')
        bad = copy.deepcopy(pool)
        bad['full_model']['train_contents'].append('excluded-content')
        rejected = False
        try:
            audit_pool_scope(bad, sorted(pre.content_token.unique()), ['excluded-content'])
        except RuntimeError:
            rejected = True
        require(rejected, 'Fake sliced-pool negative test was not rejected')
        checks.append(dict(kind=kind, passed=True, minimum_training_contents=9,
            donor_training_contents=8, logical_ridge=10, zero_replay=cloud['zero_replay'],
            negative_scope_rejected=rejected, batch_output_exact=True,
            original_donor_hash=cloud['audit']['visits'][0]['donor_index_sha256'],
            source_query_reads=0, actual_H_reads=0, real_data_reads=0))
    return dict(passed=True, checks=checks, synthetic_only=True,
                logical_ridge=20, real_scientific_fits=0,
                ragged_batch_replay=batch_replay())
