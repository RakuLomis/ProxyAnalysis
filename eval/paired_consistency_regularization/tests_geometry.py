"""Synthetic CUDA checks only; no historical dataset or model is loaded."""
from common import *
import geometry


def run_tests():
    checks = []

    def check(name, condition):
        require(condition, name)
        checks.append(name)

    # Five contents, four repeats and 167 coordinates, with deterministic values.
    n, d = 20, 167
    index = torch.arange(n*d, device=device(), dtype=torch.float64).reshape(n, d)
    a = torch.sin(index*.13)+torch.cos(index*.007)
    b = .9*a+.2*torch.cos(index*.11)+.1
    pair, pair_identity = geometry.pair_geometry(a, b)
    ga = {str(c): a[c*4:(c+1)*4] for c in range(5)}
    gb = {str(c): b[c*4:(c+1)*4] for c in range(5)}
    group, group_identity = geometry.group_geometry(ga, gb)
    rep, rep_identity = geometry.postrep_geometry(gb)
    check('Pair population M2 Cov mean identity', pair_identity['passed'])
    check('Group population M2 Cov mean identity', group_identity['passed'])
    check('Pair Group global mean equality',
          torch.allclose(pair['Pair-M2-Reg']['mean_delta'], group['Group-M2-Reg']['mean_delta'],
                         atol=1e-13, rtol=0))
    check('PostRep 12 directed differences and 8 over 3 identity', rep_identity['passed'])
    cross = []
    for content in ga:
        aa, bb = ga[content]-ga[content].mean(0), gb[content]-gb[content].mean(0)
        cba = bb.T@aa/4
        cross.append(cba+cba.T)
    expected = torch.stack(cross).mean(0)
    for suffix in ['M2', 'Cov']:
        actual = group['Group-'+suffix+'-Reg']['raw_matrix']-pair['Pair-'+suffix+'-Reg']['raw_matrix']
        check('Raw Group Pair cross-covariance '+suffix,
              geometry._relative_check(actual, expected, suffix)['passed'])
    permuted, _ = geometry.group_geometry(
        {k: v[torch.tensor([2, 0, 3, 1], device=device())] for k, v in ga.items()},
        {k: v[torch.tensor([1, 3, 0, 2], device=device())] for k, v in gb.items()})
    for arm in group:
        check('Anonymous independent side permutation '+arm,
              geometry._relative_check(group[arm]['raw_matrix'], permuted[arm]['raw_matrix'], arm)['passed'])
    all_geometries = {**geometry.isotropic(), **rep, **group, **pair}
    for arm, value in all_geometries.items():
        check('Trace 167 '+arm, abs(float(value['matrix'].trace())-167) < 1e-9)
        check('Factor replay '+arm,
              geometry._relative_check(value['matrix'], value['factor']@value['factor'].T, arm)['passed'])
        check('PSD '+arm, value['audit']['normalized']['min_eigenvalue'] >=
              -value['audit']['normalized']['rank_tolerance'])
    check('Pair M2 rank <= 20', pair['Pair-M2-Reg']['audit']['normalized']['numerical_rank'] <= 20)
    check('Pair Cov rank <= 19', pair['Pair-Cov-Reg']['audit']['normalized']['numerical_rank'] <= 19)
    check('PostRep rank <= 15', rep['PostRep-Reg']['audit']['normalized']['numerical_rank'] <= 15)
    zero = geometry.normalize(torch.zeros((d, 3), device=device(), dtype=torch.float64))
    tiny = geometry.normalize(torch.full((d, 3), 1e-9, device=device(), dtype=torch.float64))
    check('Exact zero trace branch', zero['audit']['zero_matrix'] and float(zero['matrix'].abs().max()) == 0)
    check('Small nonzero trace zero branch', tiny['audit']['zero_matrix'] and
          tiny['audit']['raw_trace'] > 0 and float(tiny['matrix'].abs().max()) == 0)
    raised = geometry.normalize(torch.full((d, 3), 1e-6, device=device(), dtype=torch.float64))
    check('Nondegenerate small factor exact trace', not raised['audit']['zero_matrix'] and
          abs(float(raised['matrix'].trace())-167) < 1e-9)
    m = pair['Pair-Cov-Reg']['matrix']
    l = pair['Pair-Cov-Reg']['factor']
    w = torch.sin(torch.arange(6*d, device=device(), dtype=torch.float64).reshape(6, d)*.03).requires_grad_()
    centered = w-w.mean(0, keepdim=True)
    penalty = (centered@l).square().sum()/5
    matrix_penalty = ((centered@m)*centered).sum()/5
    check('Centered penalty factor matrix equivalence', abs(float(penalty-matrix_penalty)) < 1e-10)
    gradient = torch.autograd.grad(penalty, w)[0]
    check('Penalty analytic autograd gradient',
          float((gradient-2*centered@m/5).abs().max()) < 1e-10)
    shifted = w+torch.cos(torch.arange(d, device=device(), dtype=torch.float64))[None, :]
    shifted_centered = shifted-shifted.mean(0, keepdim=True)
    check('Common class weight shift invariance',
          abs(float((shifted_centered@l).square().sum()/5-penalty)) < 1e-10)
    for name, mutation in [('NaN', float('nan')), ('Inf', float('inf'))]:
        bad = torch.zeros((d, 1), device=device(), dtype=torch.float64)
        bad[0, 0] = mutation
        try:
            geometry.normalize(bad)
            passed = False
        except RuntimeError:
            passed = True
        check('Reject '+name+' before geometry arithmetic', passed)
    return {'passed': True, 'checks': checks, 'count': len(checks),
            'device': str(device()), 'dtype': 'float64',
            'real_dataset_reads': 0, 'model_tensor_reads': 0}


if __name__ == '__main__':
    configure()
    print(run_tests())
