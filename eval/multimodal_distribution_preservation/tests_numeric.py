"""MPD1 synthetic-only algebra gates.  No dataset/model reads or fitting."""
from common import *
import scoring


def _error(left, right):
    absolute = float((left-right).abs().max())
    scale = max(1., float(left.abs().max()), float(right.abs().max()))
    require(absolute <= 1e-10*scale, 'MPD1 synthetic score/algebra replay gate')
    return absolute


def _probability(left, right):
    error = float((left.softmax(1)-right.softmax(1)).abs().max())
    require(error <= 1e-10 and torch.equal(left.argmax(1), right.argmax(1)),
            'MPD1 synthetic probability/argmax replay gate')
    require(float((left.softmax(1).sum(1)-1).abs().max()) <= 1e-12,
            'MPD1 synthetic probability sum gate')
    return error


def run():
    guard()
    gen = torch.Generator(device=device()).manual_seed(20261024)
    d, n = 17, 13
    rand = lambda shape: torch.randn(shape, generator=gen, device=device(), dtype=torch.float64)
    q, means = rand((n, d)), rand((6, d))
    a = rand((d, d))/math.sqrt(d)
    sigma = a@a.T+.3*torch.eye(d, device=device(), dtype=torch.float64)
    L = torch.linalg.cholesky(sigma)
    u, z = scoring.whiten(q, L), scoring.whiten(means, L)
    delta = q[:, None]-means[None]
    solved = torch.linalg.solve(sigma, delta.reshape(-1, d).T).T.reshape(delta.shape)
    distance_error = _error(scoring.distance(u, z), (delta*solved).sum(-1))
    labels = torch.arange(6, device=device(), dtype=torch.long)
    one = dict(values=z, labels=labels, mass=torch.ones(6, device=device(), dtype=torch.float64))
    scores = scoring.kernel_scores(u, one)
    weight = torch.linalg.solve(sigma, means.T).T
    affine = q@weight.T-.5*(means*weight).sum(1)+math.log(1/6)
    score_error = _error(scores+.5*u.square().sum(1, keepdim=True), affine)
    probability_error = _probability(scores, affine)
    duplicates = dict(values=z.repeat_interleave(4, 0), labels=labels.repeat_interleave(4),
                      mass=torch.full((24,), .25, device=device(), dtype=torch.float64))
    same, diag = scoring.kernel_scores(u, duplicates, diagnostic=True)
    duplication_error = _error(scores, same)
    _probability(scores, same)
    entropy_error = float((diag['entropy']-math.log(4)).abs().max())
    require(entropy_error < 1e-10, 'MPD1 duplicate responsibilities entropy')
    for h in (.5, 2.):
        _error(scoring.kernel_scores(u, one, h=h)-math.log(1/6),
               (scores-math.log(1/6))/(h*h))
        require(torch.equal(scoring.kernel_scores(u, one, h=h).argmax(1), scores.argmax(1)),
                'MPD1 ONE common bandwidth argmax invariance')

    points = rand((6, 4, d))
    pi = torch.tensor([.1, .2, .3, .4], device=device(), dtype=torch.float64)
    content = dict(values=points.reshape(-1, d), labels=labels.repeat_interleave(4),
                   mass=pi.repeat(6))
    gauss = scoring.gauss_from_content(content)
    expected_means = (points*pi[None, :, None]).sum(1)
    mean_error = _error(gauss['means'], expected_means)
    covariance_errors = []
    for y in range(6):
        centered = points[y]-expected_means[y]
        B = centered.T@(pi[:, None]*centered)
        covariance_errors.append(_error(gauss['factors'][y]@gauss['factors'][y].T, B))
    gsmall = scoring.gaussian_scores(u, gauss)
    gdense = scoring.gaussian_scores(u, gauss, dense=True)
    gaussian_error = _error(gsmall, gdense)
    _probability(gsmall, gdense)
    # Zero between-content covariance must reproduce the ONE distribution.
    collapsed = scoring.gauss_from_content(duplicates)
    _error(scoring.gaussian_scores(u, collapsed), scores)
    _probability(scoring.gaussian_scores(u, collapsed), scores)

    # Independent NumPy routes: dense Mahalanobis/LDA and mixture logsumexp.
    qn, mn, sn = (x.detach().cpu().numpy() for x in (q, means, sigma))
    nw = np.linalg.solve(sn, mn.T).T
    naffine = qn@nw.T-.5*(mn*nw).sum(1)+math.log(1/6)
    numpy_lda_error = _error(affine, tensor(naffine))
    un = u.detach().cpu().numpy()
    pn = points.detach().cpu().numpy()
    npcolumns = []
    for y in range(6):
        terms = np.log(pi.detach().cpu().numpy())[None]-.5*((un[:, None]-pn[y][None])**2).sum(-1)
        maxima = terms.max(1)
        npcolumns.append(maxima+np.log(np.exp(terms-maxima[:, None]).sum(1))+math.log(1/6))
    mix = scoring.kernel_scores(u, content)
    numpy_mix_error = _error(mix, tensor(np.stack(npcolumns, 1)))
    _probability(mix, tensor(np.stack(npcolumns, 1)))
    npgauss = []
    for y in range(6):
        mean = (pn[y]*pi.detach().cpu().numpy()[:, None]).sum(0)
        residual = pn[y]-mean
        cov = np.eye(d)+residual.T@(pi.detach().cpu().numpy()[:, None]*residual)
        v = un-mean
        quadratic = (v*np.linalg.solve(cov, v.T).T).sum(1)
        sign, logdet = np.linalg.slogdet(cov)
        require(sign == 1., 'MPD1 NumPy Gaussian determinant')
        npgauss.append(-.5*(quadratic+logdet)+math.log(1/6))
    numpy_gaussian_error = _error(gsmall, tensor(np.stack(npgauss, 1)))
    _probability(gsmall, tensor(np.stack(npgauss, 1)))
    return dict(passed=True, dataset_reads=0, model_reads=0, training_runs=0,
                CUDA=True, dtype='float64', dimensions=d, query_rows=n,
                whitened_distance_error=distance_error, ONE_affine_error=score_error,
                ONE_probability_error=probability_error, duplication_error=duplication_error,
                duplicate_entropy_error=entropy_error, moment_mean_error=mean_error,
                moment_covariance_error=max(covariance_errors),
                gaussian_lowrank_dense_error=gaussian_error, numpy_lda_error=numpy_lda_error,
                numpy_kernel_error=numpy_mix_error, numpy_gaussian_error=numpy_gaussian_error,
                tests=['whitening-Mahalanobis', 'ONE-affine-common-query-term',
                       'ONE-bandwidth-argmax', 'duplicate-split-mass', 'collapsed-mixture',
                       'Gaussian-same-moments', 'Gaussian-lowrank-dense',
                       'independent-NumPy-LDA-mixture-Gaussian'])
