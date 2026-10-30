"""Finite-frequency source-only MPD1 diagnostics, never class likelihoods.

Responses may be negative and are saved unchanged.  No clamp, shift, logarithm,
probability calibration, or H-driven frequency selection is performed.
"""
from common import *
import time
import scoring


FREQUENCY_PAIRS = (64, 256, 1024)
SEEDS = (20261027, 20261028, 20261029)
LEVELS = ('ONE', 'CONTENT', 'EMP')


def _features(value, omega):
    angles = value@omega.T
    return torch.cat([angles.cos(), angles.sin()], 1)/math.sqrt(len(omega))


def audit(query, supports, scope_meta):
    """Audit ONE/CONTENT/EMP for one authorized source scope.

    Returns one response row per query, representation, D and seed (27*Q),
    plus 27 summary rows.  The caller owns source-only query authorization and
    seals supports before opening the corresponding source query capability.
    """
    guard()
    require(set(supports) == set(LEVELS), 'MPD1 RFF requires exactly three representations')
    require(torch.is_tensor(query) and query.is_cuda and query.dtype == torch.float64
            and query.ndim == 2 and len(query) > 0 and bool(torch.isfinite(query).all()),
            'MPD1 RFF finite CUDA64 source queries required')
    meta = dict(scope_meta)
    # Metadata can identify an authorized source scope; it never enters scoring.
    require(not any(str(key).lower() in ('label', 'labels', 'truth', 'truths', 'y')
                    for key in meta), 'MPD1 RFF does not accept query truths')
    exact = {}
    for level in LEVELS:
        z, mass, labels = scoring.validate_support(supports[level])
        require(z.shape[1] == query.shape[1] and z.device == query.device,
                'MPD1 RFF query/support metric mismatch')
        scores = scoring.kernel_scores(query, supports[level])
        response = (scores-math.log(1/6)).exp()
        exact[level] = dict(scores=scores, response=response,
                            kernel=(-.5*scoring.distance(query, z)).exp())
    response_rows, summaries = [], []
    for seed in SEEDS:
        gen = torch.Generator(device=query.device).manual_seed(seed)
        frequencies = torch.randn((1024, query.shape[1]), generator=gen,
                                  device=query.device, dtype=query.dtype)
        for D in FREQUENCY_PAIRS:
            omega = frequencies[:D]
            for level in LEVELS:
                guard()
                started = time.perf_counter()
                ev0, ev1 = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
                ev0.record()
                z, mass, labels = scoring.validate_support(supports[level])
                qphi, zphi = _features(query, omega), _features(z, omega)
                embedded = torch.stack([(mass[labels == y, None]*zphi[labels == y]).sum(0)
                                        for y in range(6)])
                approximate = qphi@embedded.T
                approximate_kernel = qphi@zphi.T
                ex = exact[level]
                error = (approximate-ex['response']).abs()
                kernel_error = (approximate_kernel-ex['kernel']).abs()
                negative = approximate < 0
                covered = ex['response'] > 1e-12
                rank_same = (approximate.argsort(1, descending=True)
                             == ex['scores'].argsort(1, descending=True)).all(1)
                pred_same = approximate.argmax(1) == ex['scores'].argmax(1)
                require(bool(torch.isfinite(approximate).all()), 'MPD1 RFF nonfinite response')
                ev1.record()
                ev1.synchronize()
                cuda_seconds = ev0.elapsed_time(ev1)/1000
                a, e = approximate.detach().cpu().numpy(), ex['response'].detach().cpu().numpy()
                kd = kernel_error.detach().cpu().numpy()
                for i in range(len(query)):
                    row = dict(meta, level=level, frequency_pairs=D, feature_dimensions=2*D,
                               seed=seed, query_index=i, negative_classes=int(negative[i].sum()),
                               response_absolute_error_mean=float(error[i].mean()),
                               response_absolute_error_max=float(error[i].max()),
                               kernel_absolute_error_mean=float(kd[i].mean()),
                               kernel_absolute_error_max=float(kd[i].max()),
                               exact_response_underflow_classes=int((ex['response'][i] == 0).sum()),
                               response_argmax_equal=bool(pred_same[i]),
                               complete_ranking_equal=bool(rank_same[i]))
                    for y in range(6):
                        row['exact_response_'+str(y)] = float(e[i, y])
                        row['rff_response_'+str(y)] = float(a[i, y])
                    response_rows.append(row)
                relative = error[covered]/ex['response'][covered]
                summaries.append(dict(meta, level=level, frequency_pairs=D,
                    feature_dimensions=2*D, seed=seed, query_rows=len(query),
                    support_points=len(z), response_absolute_error_mean=float(error.mean()),
                    response_absolute_error_max=float(error.max()),
                    kernel_absolute_error_mean=float(kernel_error.mean()),
                    kernel_absolute_error_max=float(kernel_error.max()),
                    negative_response_fraction=float(negative.to(torch.float64).mean()),
                    exact_response_underflow_fraction=float((ex['response'] == 0).to(torch.float64).mean()),
                    relative_error_response_threshold=1e-12,
                    relative_error_covered_fraction=float(covered.to(torch.float64).mean()),
                    relative_error_mean_covered=float(relative.mean()) if len(relative) else None,
                    relative_error_max_covered=float(relative.max()) if len(relative) else None,
                    response_argmax_agreement=float(pred_same.to(torch.float64).mean()),
                    complete_ranking_agreement=float(rank_same.to(torch.float64).mean()),
                    cuda_seconds=cuda_seconds, elapsed_seconds=time.perf_counter()-started,
                    source_only=True, probabilities_produced=False, negative_response_clipping=False))
    require(len(response_rows) == 27*len(query) and len(summaries) == 27,
            'MPD1 RFF diagnostic endpoint/response coverage')
    return pd.DataFrame(response_rows), pd.DataFrame(summaries)
