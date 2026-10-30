"""Frozen C-only score geometry; never requires H-pre or target-U values."""
from common import *


def _center(w):
    return w - w.mean(0, keepdim=True)


def _quadratic(w, matrix):
    v = (w @ matrix * w).sum()
    require(torch.isfinite(v), 'Nonfinite geometry diagnostic')
    require(float(v) >= -1e-9 * max(1., float((w * w).sum() * torch.linalg.matrix_norm(matrix))),
            'Unexpected negative quadratic in PSD geometry')
    return float(v)


def _spectral(w, matrix, k, eigensystem=None):
    """Include the complete eigenspace if k intersects an eigenvalue tie."""
    if eigensystem is None:
        values, vectors = torch.linalg.eigh(matrix)
        order = torch.argsort(values, descending=True)
        values, vectors = values[order], vectors[:, order]
    else:
        values, vectors = eigensystem
    high = max(1., abs(float(values[0])))
    tol = 1e-10 * high
    rank = int((values > tol).sum())
    norm = float((w * w).sum())
    total_penalty = float((w @ matrix * w).sum())
    n = min(k, rank)
    if n == 0:
        return dict(requested_k=k, included_dimensions=0, positive_rank=rank,
                    boundary_tie=False, weight_energy=0., weight_energy_fraction=None,
                    penalty_contribution=0., penalty_fraction=None,
                    defined=False, undefined_reason='zero-positive-spectrum-or-weight' if norm == 0 else 'zero-positive-spectrum')
    boundary = float(values[n - 1])
    include = (values >= boundary - tol) & (values > tol)
    count = int(include.sum())
    coeff = w @ vectors[:, include]
    energy = float(coeff.square().sum())
    contribution = float((coeff.square() * values[include][None]).sum())
    return dict(requested_k=k, included_dimensions=count, positive_rank=rank,
                boundary_tie=count > n, weight_energy=energy,
                weight_energy_fraction=energy / norm if norm > 0 else None,
                penalty_contribution=contribution,
                penalty_fraction=contribution / total_penalty if total_penalty > 1e-20 else None,
                defined=norm > 0, undefined_reason=None if norm > 0 else 'zero-weight')


def run():
    from geometry import load
    from reuse import load_endpoint
    from evaluate import _seal
    with stage('P4_C_only_geometry_diagnostics'):
        _seal(OUT / 'models/complete.json', 420)
        records, spectral, models = [], [], []
        for r in contract()['roles']:
            guard()
            geometries = load(r, 'outer')
            require(set(geometries) == set(ARMS) - {'S'}, 'Complete six-geometry C inventory')
            eigensystems = {}
            for name, geom in geometries.items():
                ev, ec = torch.linalg.eigh(geom['raw_matrix'])
                ix = torch.argsort(ev, descending=True)
                eigensystems[name] = (ev[ix], ec[:, ix])
            for arm in ARMS:
                m = load_endpoint(r, arm)
                endpoint = read(OUT / 'models/endpoints' / r['id'] / (arm + '.json'))
                lambda2 = float(endpoint['lambda2'])
                w = _center(m['weight'])
                norm = float(w.square().sum())
                models.append(dict(role_id=r['id'], target=r['target'], group=r['group'], arm=arm,
                                   centered_W_norm_squared=norm, raw_W_norm_squared=float(m['weight'].square().sum()),
                                   bias_norm_squared=float(m['bias'].square().sum())))
                for name, geom in geometries.items():
                    raw, matrix = geom['raw_matrix'], geom['matrix']
                    rawvalue, normalized = _quadratic(w, raw), _quadratic(w, matrix)
                    mean = geom.get('mean_delta')
                    meanvalue = float((w @ mean).square().sum()) if mean is not None else None
                    records.append(dict(role_id=r['id'], target=r['target'], group=r['group'], arm=arm,
                                        evaluated_geometry=name, raw_relative_score_squared=rawvalue,
                                        raw_per_contrast=rawvalue / 5., normalized_relative_score_squared=normalized,
                                        normalized_per_contrast=normalized / 5., mean_score_squared=meanvalue,
                                        selected_lambda2=lambda2, is_training_geometry=name == arm,
                                        candidate_weighted_cross_penalty=lambda2 * normalized / 5.,
                                        actual_training_geometric_penalty=(lambda2 * normalized / 5.
                                                                             if name == arm else None),
                                        raw_trace=float(torch.trace(raw)), normalized_trace=float(torch.trace(matrix)),
                                        C_training_diagnostic_only=True))
                    for k in [1, 5, 10]:
                        ss = _spectral(w, raw, k, eigensystems[name])
                        spectral.append(dict(role_id=r['id'], target=r['target'], group=r['group'], arm=arm,
                                             evaluated_geometry=name, **ss))
                # Raw M2 decomposition is evaluated on exactly the same fixed W.
                pair_m2 = _quadratic(w, geometries['Pair-M2-Reg']['raw_matrix'])
                pair_cov = _quadratic(w, geometries['Pair-Cov-Reg']['raw_matrix'])
                mu = geometries['Pair-M2-Reg']['mean_delta']
                meansq = float((w @ mu).square().sum())
                require(abs(pair_m2 - pair_cov - meansq) <= 1e-9 * max(1., pair_m2, pair_cov, meansq),
                        'C raw score M2=Cov+mean decomposition replay')
            progress('P4_geometry_role', role_id=r['id'])
        d = pd.DataFrame(records)
        sp = pd.DataFrame(spectral)
        require(len(d) == 60 * 7 * 6 and len(sp) == 60 * 7 * 6 * 3, 'All-arm common-C geometry coverage')
        save(d, OUT / 'diagnostics/C-score-geometry.parquet')
        save(sp, OUT / 'diagnostics/C-topk-energy.parquet')
        save(pd.DataFrame(models), OUT / 'diagnostics/weight-norms.parquet')
        pooled = d.groupby(['arm', 'evaluated_geometry'], sort=False).mean(numeric_only=True).reset_index()
        save(pooled, OUT / 'diagnostics/C-score-geometry-pooled.parquet')
        base = d[d.arm == 'S'][['role_id', 'evaluated_geometry', 'raw_relative_score_squared']].rename(
            columns={'raw_relative_score_squared': 'S_raw_relative_score_squared'})
        dd = d.merge(base, on=['role_id', 'evaluated_geometry'], validate='many_to_one')
        dd['raw_change_vs_S'] = dd.raw_relative_score_squared - dd.S_raw_relative_score_squared
        dd['raw_ratio_vs_S'] = dd.raw_relative_score_squared / dd.S_raw_relative_score_squared.replace(0., np.nan)
        save(dd, OUT / 'diagnostics/C-score-change-vs-S.parquet')
        files = {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p)
                 for p in sorted((OUT / 'diagnostics').glob('*.parquet'))}
        write(OUT / 'diagnostics/complete.json', dict(passed=True, C_only=True, H_pre_reads=0,
              target_U_training_reads=0, roles=60, arms=7, cross_geometry_rows=len(d),
              spectrum_rows=len(sp), files=files,
              interpretation='Training-C geometry is descriptive, not held-out invariance or causal noise.'))
