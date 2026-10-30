"""Synthetic PCV1 diagnostic tests: no persisted tensors, source data, or H."""
from common import np, pd, torch, require
import diagnostics as diag


def _expect_rejection(action, message):
    try:
        action()
    except RuntimeError:
        return
    raise RuntimeError('Missing expected rejection: ' + message)


def run_synthetic_tests():
    # CPU float64 is intentional for isolated algebra tests, never a scientific
    # training fallback.  No common.tensor/artifact/contract/guard is called.
    generator = torch.Generator(device='cpu').manual_seed(20261026)
    dtype = torch.float64
    scale = torch.arange(1, 168, dtype=dtype) / 83
    # A zero group mean does not imply zero parent error.  This specifically
    # rejects the old square-of-group-mean statistic.
    error = torch.zeros((4, 167), dtype=dtype)
    error[:, 0] = torch.tensor([-3., -1., 1., 3.], dtype=dtype)
    correction = error.clone()
    metrics, details = diag.parent_metrics(error, correction, scale)
    require(abs(metrics['standard_all_baseline_MSE'] - 5 / 167) <= 1e-14,
            'Synthetic parent-before-square reference')
    require(metrics['standard_all_RMSE_parent_centered'] == 0.
            and abs(metrics['standard_all_delta_MSE'] + 5 / 167) <= 1e-14,
            'Synthetic perfect parent correction and negative-better delta')
    before, _ = diag.parent_metrics(error, torch.zeros_like(error), scale)
    require(before['standard_all_RMSE_parent_centered'] > 0., 'Synthetic cannot score group mean instead of parents')
    bad, _ = diag.parent_metrics(error, -error, scale)
    require(bad['standard_all_delta_MSE'] > 0., 'Synthetic wrong correction harms delta')
    require(torch.equal(details['residual'], torch.zeros_like(error)), 'Synthetic parent residual vectors')
    # Unequal parent mass is independently normalized inside each group.
    e = torch.randn((16, 167), generator=generator, dtype=dtype)
    mass = torch.arange(1, 17, dtype=dtype)
    d, _, w = diag.centered(e, mass)
    weighted, _ = diag.parent_metrics(e, d, scale, mass)
    replay = (w[:, None] * d.square()).sum() / 167
    require(abs(weighted['standard_all_baseline_MSE'] - float(replay)) <= 1e-12
            and weighted['standard_all_RMSE_parent_centered'] < 1e-14,
            'Synthetic sixteen-parent weighted centering')
    shifted, _ = diag.parent_metrics(e + 1000., d, scale, mass)
    require(abs(shifted['standard_all_delta_MSE'] - weighted['standard_all_delta_MSE']) <= 1e-12,
            'Synthetic common category translation cancellation')
    _expect_rejection(lambda: diag.parent_metrics(e, d + 1., scale, mass), 'uncentered supplied correction')
    _expect_rejection(lambda: diag.parent_metrics(e, d, scale, torch.zeros(16)), 'zero group mass')
    # CF is permutation invariant as a distribution.  Centered CF can change
    # under parent-varying corrections and must not use constant-shift gates.
    raw = torch.randn((16, 167), generator=generator, dtype=dtype)
    omega = torch.randn((24, 167), generator=generator, dtype=dtype) / 8
    uniform = torch.ones(16, dtype=dtype) / 16
    cf = diag.cf_metrics(raw, uniform, raw.flip(0), uniform, omega)
    require(max(cf['CF_RMSE'], cf['centered_CF_RMSE']) <= 1e-14, 'Synthetic CF distribution order invariance')
    changed = diag.cf_metrics(raw + .7 * d, uniform, raw, uniform, omega)
    require(changed['centered_CF_RMSE'] > 1e-8, 'Synthetic parent variation changes centered CF')
    # Pure score fixture has two protocols only in the mock source population;
    # use three sources and sixteen held parents to verify S is distribution
    # only and T is joined by opaque local_visit even after truth shuffling.
    scope = dict(id='synthetic/business-0', role_id='synthetic', kind='business',
                 held_contents=['a', 'b', 'c', 'd'], train_contents=[])
    r = dict(id='synthetic', target='target', sources=['s1', 's2', 's3'])
    tmeta = pd.DataFrame([dict(local_visit='opaque-' + str(i), content_id='abcd'[i // 4], protocol='target')
                          for i in range(16)])
    smeta = pd.concat([tmeta.assign(local_visit=lambda x, p=p: p + '-' + x.local_visit, protocol=p)
                       for p in r['sources']], ignore_index=True)
    means = torch.randn((16, 167), generator=generator, dtype=dtype)
    true = means + e
    views = means[:, None, :].expand(-1, 8, -1).clone()
    pred = dict(coordinates=dict(mu=torch.zeros(167, dtype=dtype), scale=torch.ones(167, dtype=dtype)),
        frequencies=dict(omega=omega), paths=dict(T=dict(metadata=tmeta.to_dict('records'), raw_views=views),
            S=dict(metadata=smeta.to_dict('records'), raw_views=views.repeat(3, 1, 1))), corrections={})
    dc, _, _ = diag.centered(e)
    for arm in diag.HEAD_NAMES:
        pred['corrections'][arm] = dict(T=dict(d=dc), S=dict(d=dc.repeat(3, 1)))
    permutation = torch.randperm(16, generator=generator)
    outputs = diag.score_arrays(r, scope, pred, tmeta.iloc[permutation.tolist()].reset_index(drop=True), true[permutation])
    require(len(outputs['parent_errors']) == 6 and len(outputs['parent_vectors']) == 96
            and len(outputs['distribution']) == 12 and len(outputs['finite_cf']) == 12,
            'Synthetic five heads plus zero output cardinality')
    require(set(outputs['parent_errors'].path) == {'T'} and set(outputs['parent_vectors'].path) == {'T'},
            'Synthetic S cannot acquire fake parent errors')
    require(not outputs['distribution'].loc[outputs['distribution'].path.eq('S'), 'parent_correspondence'].any(),
            'Synthetic S correspondence explicitly false')
    require(float(outputs['parent_errors'].loc[outputs['parent_errors'].arm.ne(diag.ZERO),
                  'standard_all_RMSE_parent_centered'].max()) < 1e-14,
            'Synthetic shuffled local_visit join preserves perfect correction')
    # Four distinct content groups have different offsets.  A single global
    # center would mix them and cannot produce this zero per-group residual.
    content_scope = dict(scope, kind='content')
    offsets = torch.arange(4, dtype=dtype).repeat_interleave(4)[:, None] * 25
    content_error = e + offsets
    content_delta = torch.cat([diag.centered(content_error[i:i+4])[0] for i in range(0, 16, 4)])
    content_prediction = dict(pred, corrections={arm: dict(T=dict(d=content_delta),
        S=dict(d=content_delta.repeat(3, 1))) for arm in diag.HEAD_NAMES})
    content_outputs = diag.score_arrays(r, content_scope, content_prediction, tmeta, means + content_error)
    require(len(content_outputs['parent_errors']) == 24 and len(content_outputs['finite_cf']) == 48,
            'Synthetic four content groups retained independently')
    require(float(content_outputs['parent_errors'].loc[content_outputs['parent_errors'].arm.ne(diag.ZERO),
                  'standard_all_RMSE_parent_centered'].max()) < 1e-13,
            'Synthetic no global centering across four held groups')
    wrong = tmeta.copy()
    wrong.loc[0, 'local_visit'] = 'absent-parent'
    _expect_rejection(lambda: diag.score_arrays(r, scope, pred, wrong, true), 'parent identity mismatch')
    return dict(passed=True, synthetic_only=True, real_tensor_loads=0, H_reads=0,
        tests=['parent-before-square', 'delta-negative-better', 'four-parent-group', 'sixteen-parent-group',
               'weighted-centering', 'translation-cancellation', 'uncentered-rejection', 'zero-mass-rejection',
               'CF-order-invariance', 'centered-CF-can-change', 'five-heads-plus-zero',
               'opaque-local_visit-join', 'S-never-paired', 'four-independent-held-groups',
               'identity-mismatch-rejection'])


if __name__ == '__main__':
    import json
    print(json.dumps(run_synthetic_tests(), sort_keys=True))
