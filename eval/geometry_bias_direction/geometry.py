"""Fixed GBD1 M/E geometry and canonical original-coordinate scores.

All inputs have already been authorized by the caller.  No data loader,
metadata routing, parameter selection, implicit clipping or added jitter is
part of this numerical module.  The original standard coordinate x is used
throughout; whitening is only a way of evaluating a fixed quadratic form.
"""
from common import *


def _matrix(value, name):
    require(torch.is_tensor(value) and value.is_cuda and value.dtype == torch.float64
            and value.ndim == 2 and bool(torch.isfinite(value).all()),
            'GBD1 '+name+' must be finite CUDA64 matrix')
    return value


def _relative(actual, expected, label):
    value = float((actual-expected).abs().max()/expected.abs().max().clamp_min(1.))
    require(value <= 1e-10, label)
    return value


def whiten(x, chol):
    return torch.linalg.solve_triangular(chol, x.T, upper=False).T


@torch.no_grad()
def prepare(bundle):
    """Freeze M/E transforms and their six-class ONE canonical parameters."""
    guard()
    covariance = _matrix(bundle['covariance'], 'original covariance')
    chol = _matrix(bundle['chol'], 'original Cholesky')
    d = covariance.shape[0]
    require(tuple(covariance.shape) == tuple(chol.shape) == (167, 167),
            'GBD1 common geometry dimension')
    eye = torch.eye(d, device=device(), dtype=torch.float64)
    inverse_chol = torch.linalg.solve_triangular(chol, eye, upper=False)
    inverse_trace = inverse_chol.square().sum()
    kappa = inverse_trace/d
    require(bool(torch.isfinite(kappa)) and float(kappa) > 0,
            'GBD1 positive finite isotropic precision')
    trace_error = _relative(kappa*d, inverse_trace, 'GBD1 M/E trace match')
    ev = torch.linalg.eigvalsh((covariance+covariance.T)/2)
    require(bool((ev > 0).all()), 'GBD1 original covariance SPD')
    inverse_ev = ev.reciprocal()
    eig_trace_error = _relative(inverse_ev.sum(), inverse_trace,
                               'GBD1 independent inverse-trace replay')
    canonical, support = {}, {}
    for m, dataset in bundle['datasets'].items():
        canonical[m], support[m] = {}, {}
        for metric in ('M', 'E'):
            mean = _matrix(dataset['one'], 'ONE means')
            weight = (torch.cholesky_solve(mean.T, chol).T if metric == 'M'
                      else mean*kappa)
            bias = -.5*(mean*weight).sum(1)+math.log(1/6)
            weight0, bias0 = weight-weight.mean(0, keepdim=True), bias-bias.mean()
            canonical[m][metric] = dict(weight=weight0, bias=bias0,
                                        original_weight=weight, original_bias=bias,
                                        norm_square=weight0.square().sum())
            support[m][metric] = {}
            for level in ('ONE', 'CONTENT'):
                values = dataset['one'] if level == 'ONE' else dataset['content']
                transformed = (whiten(values, chol) if metric == 'M'
                               else values*kappa.sqrt())
                support[m][metric][level] = transformed
    scalar_variance = covariance.trace()/d
    isotropy_error = float((covariance-scalar_variance*eye).abs().max()
                           / covariance.abs().max().clamp_min(1.))
    audit = dict(dimensions=d, kappa=float(kappa), inverse_trace=float(inverse_trace),
                 E_trace=float(kappa*d), trace_match_error=trace_error,
                 independent_eigen_trace_error=eig_trace_error,
                 covariance_eigenvalues=ev.cpu().tolist(),
                 precision_eigenvalues=inverse_ev.cpu().tolist(),
                 covariance_condition=float(ev[-1]/ev[0]),
                 precision_condition=float(inverse_ev.max()/inverse_ev.min()),
                 M_E_isotropy_relative_error=isotropy_error,
                 exactly_scalar_covariance=bool(torch.equal(covariance, covariance[0, 0]*eye)),
                 extra_jitter=0., new_gamma_selection=False)
    return dict(chol=chol, kappa=kappa, covariance=covariance,
                canonical=canonical, transformed_support=support,
                datasets=bundle['datasets'], parent_models=bundle['parent_models'],
                parent_supports=bundle['parent_supports'], audit=audit)


def one_parameters(geom, material, metric='M'):
    """Return the canonical (W0,b0), both in the original standard coordinate."""
    require(metric in ('M', 'E') and material in geom['canonical'], 'GBD1 ONE identity')
    entry = geom['canonical'][material][metric]
    return entry['weight'], entry['bias']


def fixed_scores(x, geom, material, level, metric='M', responsibilities=False):
    """Return the registered q, i.e. distance score plus shared query norm/2.

    An optional pair (q, per-class responsibilities) supports engineering
    checks.  Responsibilities depend only on post coordinates and fixed
    class supports, never on a query's true label or content.
    """
    x = _matrix(x, 'standard-coordinate query')
    require(x.shape[1] == 167 and metric in ('M', 'E')
            and material in geom['datasets'] and level in ('ONE', 'CONTENT'),
            'GBD1 fixed rule identity')
    if level == 'ONE':
        entry = geom['canonical'][material][metric]
        q = x@entry['original_weight'].T+entry['original_bias']
        require(bool(torch.isfinite(q).all()), 'GBD1 finite ONE class scores')
        if not responsibilities:
            return q
        return q, [torch.ones((len(x), 1), device=x.device, dtype=x.dtype) for _ in range(6)]
    transformed = whiten(x, geom['chol']) if metric == 'M' else x*geom['kappa'].sqrt()
    values = geom['transformed_support'][material][metric][level]
    dataset = geom['datasets'][material]
    labels, mass = dataset['content_labels'], dataset['content_mass']
    query_common = .5*transformed.square().sum(1)
    result, response = [], []
    for y in range(6):
        take = labels == y
        require(int(take.sum()) == 4 and abs(float(mass[take].sum())-1) <= 1e-12,
                'GBD1 CONTENT fixed mixture mass')
        distance = (transformed[:, None]-values[None, take]).square().sum(-1)
        component = mass[take].log()[None]-.5*distance
        log_response = component.logsumexp(1)
        result.append(log_response+math.log(1/6)+query_common)
        if responsibilities:
            response.append((component-log_response[:, None]).exp())
    q = torch.stack(result, 1)
    require(bool(torch.isfinite(q).all()), 'GBD1 finite fixed class scores')
    return (q, response) if responsibilities else q


def _score_check(actual, expected, label):
    a = actual-actual.mean(1, keepdim=True)
    b = expected-expected.mean(1, keepdim=True)
    score_error = _relative(a, b, label+' centered score replay')
    probability_error = float((a.softmax(1)-b.softmax(1)).abs().max())
    logp_error = _relative(a.log_softmax(1), b.log_softmax(1), label+' logp replay')
    require(probability_error <= 1e-10 and torch.equal(a.argmax(1), b.argmax(1)),
            label+' probability/argmax replay')
    return dict(score_relative_error=score_error, probability_error=probability_error,
                logp_relative_error=logp_error)


@torch.no_grad()
def audit_role(bundle, geom):
    """Authorized-training algebraic probes only; this function has no reader."""
    rows = []
    for m, dataset in bundle['datasets'].items():
        means = dataset['one']
        probes = torch.cat([means, -means, torch.zeros_like(means[:1])])
        white = whiten(probes, geom['chol'])
        for level in ('ONE', 'CONTENT'):
            actual = fixed_scores(probes, geom, m, level, 'M')
            if level == 'ONE':
                model = bundle['parent_models'][m]
                expected = probes@model['weight'].T+model['bias']
            else:
                old = bundle['parent_supports'][m]['CONTENT']
                expected_parts = []
                for y in range(6):
                    take = old['labels'] == y
                    distance = (white[:, None]-old['values'][None, take]).square().sum(-1)
                    expected_parts.append(torch.logsumexp(old['mass'][take].log()[None]-.5*distance, 1)
                                          + math.log(1/6))
                expected = torch.stack(expected_parts, 1)
            rows.append(dict(material=m, level=level, metric='M',
                             **_score_check(actual, expected, m+' '+level)))
        for metric in ('M', 'E'):
            q = fixed_scores(probes, geom, m, 'ONE', metric)
            w0, b0 = one_parameters(geom, m, metric)
            rows.append(dict(material=m, level='ONE-canonical', metric=metric,
                             **_score_check(q, probes@w0.T+b0, m+' '+metric+' canonical')))
    return dict(passed=True, roles=1, H_reads=0, source_query_reads=0,
                tests=rows, geometry=geom['audit'])
