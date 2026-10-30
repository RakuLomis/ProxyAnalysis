"""Bounded PSD1 synthetic checks, invoked only inside the pilot's clock.

No package, historical model, H, or U reader exists in this module.  Most
checks evaluate fixed synthetic tensors; ``newton_probe`` is a separately
counted synthetic engineering solve and is not called implicitly by run().
"""
from common import *
import features
import numeric


def _sample():
    generator = torch.Generator(device=device()).manual_seed(20261027)
    x = torch.randn((72, 167), device=device(), dtype=torch.float64, generator=generator)
    y = torch.arange(6, device=device(), dtype=torch.long).repeat_interleave(12)
    mass = torch.full((72,), 1/72, device=device(), dtype=torch.float64)
    return generator, x, y, mass


def _fd(theta, direction, x, y, mass, t, kappa, h):
    return float((numeric.objective(theta+h*direction, x, y, mass, t, kappa)
                 -numeric.objective(theta-h*direction, x, y, mass, t, kappa))/(2*h))


def run_synthetic():
    guard(); gen, raw, y, mass = _sample(); records = []
    rejected = []
    for name, call, expected in [
            ('constant_reference', lambda: features.build(torch.zeros_like(raw), 'synthetic/constant'),
             'strictly positive pair distance'),
            ('unregistered_kappa', lambda: numeric.penalties(231, 1., .5, like=raw),
             'dimension or kappa mismatch'),
            ('wrong_linear_dimension', lambda: numeric.penalties(231, 1., None, like=raw),
             'dimension or kappa mismatch')]:
        try:
            call()
        except RuntimeError as exc:
            require(expected in str(exc), 'PSD1 negative test raised an unrelated error: '+str(exc))
            rejected.append(dict(case=name,rejected=True,error=str(exc)))
        else:
            raise RuntimeError('PSD1 negative check unexpectedly accepted: '+name)
    basis = features.build(raw, 'PSD1/synthetic/reference')
    second = features.build(raw*2, 'PSD1/synthetic/another-scope')
    h2_error = abs(second['h2']-4*basis['h2'])/max(1., abs(second['h2']))
    require(h2_error < 1e-12, 'PSD1 bandwidth squared-scale identity')
    lower = np.square(np.linalg.norm(raw.detach().cpu().numpy()[:, None, :]
                     -raw.detach().cpu().numpy()[None, :, :], axis=-1))
    lower = lower[np.triu_indices(len(raw), 1)]
    lower = np.sort(lower[lower > 0])[(len(lower[lower > 0])-1)//2]
    median_error = abs(float(lower)-basis['h2'])/max(1., abs(basis['h2']))
    require(median_error < 1e-12, 'PSD1 independent lower-median bandwidth')
    for seed in SEEDS:
        mapped = features.map_features(raw, basis, seed)
        record = features.feature_audit(raw, basis, seed)
        require(torch.equal(basis['seedmaps'][str(int(seed))]['Z'],
                            second['seedmaps'][str(int(seed))]['Z']),
                'PSD1 a seed must share its CPU Z across scopes')
        scale_error = float((features.fourier(raw, basis, seed)
                            -features.fourier(raw*2, second, seed)).abs().max())
        require(scale_error < 1e-12, 'PSD1 same standardized-frequency response identity')
        difference = float((features.fourier(raw[:2].mean(0, keepdim=True), basis, seed)
                            -features.fourier(raw[:2], basis, seed).mean(0, keepdim=True)).abs().max())
        require(difference > 1e-6, 'PSD1 synthetic witness: Fourier and input averaging differ')
        record.update(averaging_noncommutation_witness=difference,
                      bandwidth_scale_response_error=scale_error)
        records.append(record)

    x = features.map_features(raw, basis, SEEDS[0]); d = x.shape[1]
    theta = torch.randn((6, d+1), device=device(), dtype=torch.float64, generator=gen)*.015
    direction = torch.randn(theta.shape, device=device(), dtype=torch.float64, generator=gen)
    direction = direction/direction.square().sum().sqrt()
    derivatives = []
    for kappa in KAPPAS:
        value, gradient, log = numeric.audit(theta, x, y, mass, 1., kappa)
        expected = float((gradient*direction).sum())
        for h in (1e-4, 1e-5):
            fd = _fd(theta, direction, x, y, mass, 1., kappa, h)
            error = abs(fd-expected)
            require(error < 1e-8, 'PSD1 original-coordinate directional finite difference')
            derivatives.append(dict(kappa=float(kappa), h=h, analytic=expected,
                                    finite_difference=fd, absolute_error=error, **log))

    # With Fourier W exactly zero, the new risk reduces to the old LR risk.
    linear = theta[:, :168].clone()
    extended = torch.cat([linear[:, :167], torch.zeros((6, 64),device=device(),dtype=torch.float64),
                          linear[:, 167:]], dim=1)
    lv, _, linear_audit = numeric.audit(linear, raw, y, mass, 1., None)
    zv, _, _ = numeric.audit(extended, x, y, mass, 1., 1.)
    zero_error = abs(float(lv)-float(zv))
    require(zero_error < 1e-10, 'PSD1 zero-Fourier-W objective reduces exactly to original LR')
    shift = torch.zeros_like(theta); shift[:, -1] = .37
    bias_shift_error = abs(float(numeric.objective(theta+shift,x,y,mass,1.,1.))
                           -float(numeric.objective(theta,x,y,mass,1.,1.)))
    require(bias_shift_error < 1e-10, 'PSD1 common bias must remain unpenalized')

    # Independent autograd HVP in the same reduced bias coordinates.  No
    # numerical damping is added to the scientific objective or to this HVP.
    q = numeric.basis(x); size = 6*d
    packed = torch.cat([theta[:, :d].flatten(), q.T@theta[:, d]]).detach().requires_grad_()
    direction_u = torch.randn(packed.shape,device=device(),dtype=torch.float64,generator=gen)
    direction_u /= direction_u.square().sum().sqrt()
    decoded = torch.cat([packed[:size].reshape(6,d),(q@packed[size:])[:,None]],1)
    independent_logits = x@decoded[:,:d].T+decoded[:,d]
    independent_value = (mass*F.cross_entropy(independent_logits,y,reduction='none')).sum() \
        +.001*decoded[:,:167].square().sum()+.001*.25/167*decoded[:,167:d].square().sum()
    g = torch.autograd.grad(independent_value,packed,create_graph=True)[0]
    hv_auto = torch.autograd.grad((g*direction_u).sum(),packed)[0]
    hessian = numeric.reduced_hessian(decoded.detach(),x,y,mass,1.,.25)
    hv_error = float((hessian@direction_u-hv_auto).abs().max())
    require(hv_error < 1e-10, 'PSD1 analytic reduced Hessian vs independent autograd HVP')

    return dict(passed=True, synthetic_only=True, new_scientific_fits=0,
        H_reads=0,target_U_training_numeric_reads=0,CPU_fitting_fallback=False,
        feature_checks=records, directional_checks=derivatives,negative_checks=rejected,
        bandwidth_lower_median_relative_error=median_error,bandwidth_scale_relative_error=h2_error,
        zero_Fourier_weight_LR_objective_error=zero_error,
        common_bias_shift_objective_error=bias_shift_error,
        Hessian_vector_absolute_error=hv_error,Hessian_dimensions=list(hessian.shape),
        inherited_linear_audit=linear_audit,device=str(raw.device),dtype=str(raw.dtype))


def run():
    return run_synthetic()


def newton_probe():
    """One explicitly counted synthetic engineering solve, not real training."""
    guard(); gen, raw, y, mass = _sample()
    b = features.build(raw, 'PSD1/synthetic/Newton-engineering')
    x = features.map_features(raw,b,SEEDS[0])
    initial = torch.randn((6,232),device=device(),dtype=torch.float64,generator=gen)*.01
    log = dict(function_evaluations=0,synthetic_only=True,engineering_fit=True)
    before, _, start = numeric.audit(initial,x,y,mass,1.,.25)
    result = numeric.newton(initial,x,y,mass,1.,log,.25)
    after, _, final = numeric.audit(result,x,y,mass,1.,.25)
    require(start['max_gradient'] > 1e-5 and log['newton_updates'] > 0
            and final['max_gradient'] <= 1e-5 and float(after) <= float(before)+1e-10,
            'PSD1 controlled Newton path/acceptance')
    return dict(passed=True,synthetic_only=True,engineering_fit_count=1,
        initial=start,final=final,newton=log,H_reads=0,target_U_training_numeric_reads=0)
