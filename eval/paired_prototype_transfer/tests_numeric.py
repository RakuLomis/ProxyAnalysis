"""Synthetic-only PTP1 algebra tests.  No dataset or historical model reads."""
from common import *
import coordinates
import metric
import lda


def run():
    guard()
    gen = torch.Generator(device=device()).manual_seed(20261024)
    d = len(REPCOLS)
    means = torch.randn((6, d), generator=gen, device=device(), dtype=torch.float64)
    a = torch.randn((d, d), generator=gen, device=device(), dtype=torch.float64)/d**.5
    sigma = a@a.T+torch.eye(d, device=device(), dtype=torch.float64)*.3
    mu = torch.zeros(d, device=device(), dtype=torch.float64)
    scale = torch.ones(d, device=device(), dtype=torch.float64)
    sg, shrink_audit = metric.shrink(sigma, .5)
    model, log = lda.fit(means, sg, mu, scale, dict(test='synthetic-general-metric'))
    probe = torch.randn((17, d), generator=gen, device=device(), dtype=torch.float64)
    scores = lda.predict(model, probe)
    delta = probe[:, None]-means[None]
    rhs = delta.reshape(-1, d).T
    solve = torch.linalg.solve(sg, rhs).T.reshape(delta.shape)
    distance = -.5*(delta*solve).sum(-1)
    error = float(((scores-scores.mean(1, keepdim=True))-
                   (distance-distance.mean(1, keepdim=True))).abs().max())
    require(error < 1e-10*max(1., float(scores.abs().max())),
            'Synthetic independent Mahalanobis identity')
    identity, _ = metric.shrink(sigma, 1.)
    iso, _ = lda.fit(means, identity, mu, scale, dict(test='synthetic-gamma-one'))
    nearest = (probe[:, None]-means[None]).square().sum(-1).argmin(1)
    require(torch.equal(lda.predict(iso, probe).argmax(1), nearest),
            'Synthetic gamma-one nearest center')
    # Nonuniform repeats make an n-1 or row-weighted implementation disagree.
    frames, rows = [], []
    for y in range(6):
        for proto in ('source-a', 'source-b'):
            for content, values in ((0, [1., 3.]), (1, [5., 7., 9.])):
                for repeat, value in enumerate(values):
                    frames.append(dict(protocol=proto, label_id=LABELS[y],
                                       content_id=f'{y}-{content}'))
                    row = np.zeros(d)
                    row[0] = value+10*y+(100 if proto == 'source-b' else 0)
                    rows.append(row)
    source = pd.DataFrame(frames)
    main = tensor(np.asarray(rows))
    # C contributes a third deployment to four classes, with the same local
    # covariance and a large shifted mean that must not enter within noise.
    in_C = source.label_id.isin(LABELS[:4]) & source.protocol.eq('source-a')
    cp = source[in_C].copy()
    cp.protocol = 'target'
    cx = main[np.flatnonzero(in_C.to_numpy())].clone()
    cx[:, 0] += 1000.
    state = dict(source=source, cp=cp, main=main, C=cx)
    population = metric.build(state)
    values = tensor([[1.], [3.], [5.], [7.], [9.]]).squeeze(1)
    masses = tensor([.25, .25, 1/6, 1/6, 1/6])
    mean = masses@values
    expected = float((masses*(values-mean).square()).sum())
    require(abs(float(population[0, 0])-expected) < 1e-10
            and float(population[1:].abs().max()) == 0,
            'Synthetic class/deployment/content population covariance')
    # Frozen-CORAL holdout application and inverse must be consistent.
    source_raw = source.copy()
    cp_raw = cp.copy()
    source_raw = pd.concat([source_raw, pd.DataFrame(np.asarray(rows), columns=REPCOLS)], axis=1)
    cp_raw = pd.concat([cp_raw.reset_index(drop=True),
                       pd.DataFrame(cx.detach().cpu().numpy(), columns=REPCOLS)], axis=1)
    state2 = coordinates.fit(source_raw, cp_raw)
    require(float((coordinates.inverse(state2, state2['main'])-main).abs().max()) < 1e-10,
            'Synthetic coordinate roundtrip')
    replay = coordinates.coral(state2, source_raw, source_raw.protocol.to_numpy())
    require(float((replay-state2['aux']).abs().max()) < 1e-10,
            'Synthetic held CORAL formula replay')
    # Zero covariance cannot be silently made SPD with a new jitter.
    rejected = False
    try:
        metric.shrink(torch.zeros_like(sigma), .5)
    except (AssertionError, RuntimeError, ValueError):
        rejected = True
    require(rejected, 'Synthetic degenerate metric must stop')
    return dict(passed=True, tests=['lda-independent-Mahalanobis',
                 'gamma-one-nearest-center', 'population-content-deployment-mass',
                 'coordinate-roundtrip', 'held-CORAL-replay', 'degenerate-no-jitter'],
                lda_score_error=error, expected_population_variance=expected,
                cholesky_info=log['cholesky_info'],
                covariance_tau=shrink_audit['tau'], CUDA=True, dtype='float64',
                training_runs=0, dataset_reads=0)


def run_lr_audit():
    """Check the certified original risk on synthetic arrays; never optimize."""
    import numeric
    gen = torch.Generator(device=device()).manual_seed(20261025)
    d = len(REPCOLS)
    x = torch.randn((24, d), generator=gen, device=device(), dtype=torch.float64)
    y = torch.arange(6, device=device()).repeat_interleave(4)
    mass = torch.full((24,), 1/24, device=device(), dtype=torch.float64)
    theta = torch.randn((6, d+1), generator=gen, device=device(), dtype=torch.float64)*.02
    t = 4.
    value, gradient, log = numeric.audit(theta, x, y, mass, t)
    independent = (mass*torch.nn.functional.cross_entropy(
        x@theta[:, :d].T+theta[:, d], y, reduction='none')).sum()
    independent += .0005*(1+t)*theta[:, :d].square().sum()
    shifted = theta.clone()
    shifted[:, d] += 3.
    shifted_value, shifted_gradient, _ = numeric.audit(shifted, x, y, mass, t)
    error = abs(float(value)-float(independent))
    bias_error = abs(float(value)-float(shifted_value))
    require(error < 1e-10 and bias_error < 1e-10
            and float((gradient-shifted_gradient).abs().max()) < 1e-10,
            'PTP1 synthetic original LR risk/bias gauge audit')
    return dict(passed=True, original_objective_error=error,
                common_bias_shift_objective_error=bias_error,
                original_gradient_replay_error=log['gradient_replay_error'],
                original_objective_replay_error=log['objective_replay_error'],
                training_runs=0, dataset_reads=0, source_authentication=True)
