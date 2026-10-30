"""TD1 synthetic algebra tests; no data reader, fitted endpoint or query access."""
from common import *
from models import KEYS, initial, objective, independent_objective, forward, predict, replay
import inspect


def synthetic_slot():
    generator = torch.Generator(device=device()).manual_seed(20261020)
    x = torch.randn((12, 167), device=device(), dtype=torch.float64, generator=generator)*.05
    slot = dict(x=x, y=torch.arange(12, device=device()) % 6,
                mass=torch.full((12,), 1/12, device=device(), dtype=torch.float64),
                mu=torch.zeros(167, device=device(), dtype=torch.float64),
                scale=torch.ones(167, device=device(), dtype=torch.float64))
    model = dict(weight=torch.randn((6, 167), device=device(), dtype=torch.float64, generator=generator)*.01,
                 bias=torch.randn(6, device=device(), dtype=torch.float64, generator=generator)*.01,
                 mu=slot['mu'], scale=slot['scale'])
    return slot, model


def run_synthetic():
    configure()
    guard()
    slot, lr_model = synthetic_slot()
    recipe = dict(id='synthetic', lr=3e-4, gamma=1e-3)
    s = initial(slot, lr_model, 20261020)
    other = initial(slot, lr_model, 20261021)
    require(sum(v.numel() for v in s.values()) == 2400, 'Synthetic TD1 parameter count')
    require(all(s[k].dtype == torch.float64 and s[k].is_cuda for k in KEYS), 'Synthetic all-FP64 state')
    require(all(s[k].data_ptr() != other[k].data_ptr() for k in KEYS), 'Synthetic model state must be independent')
    z = forward(slot['x'], s)
    baseline = slot['x']@lr_model['weight'].T+lr_model['bias']
    initial_error = float((z-baseline).abs().max())
    require(initial_error <= 1e-10, 'Synthetic own-LR initial equality')
    p = {k: v.detach().clone().requires_grad_(True) for k, v in s.items()}
    value, parts = objective(p, slot, recipe)
    independent, _ = independent_objective(p, slot, recipe)
    oe = abs(float(value.detach())-float(independent.detach()))
    require(oe <= 1e-10, 'Synthetic independent loss')
    gg = torch.autograd.grad(parts[0], [p['A'], p['a']], retain_graph=True)
    require(all(float(g.abs().max()) == 0 for g in gg), 'Zero V gives zero initial CE branch gradient')
    no_bias = torch.autograd.grad(parts[1], [p['a'], p['c']], retain_graph=True, allow_unused=True)
    # stack([CE,L2])[1] can retain a zero-gradient path through CE even when
    # the mathematical L2 excludes both biases.  Zero and unused are equivalent.
    require(all(g is None or float(g.abs().max()) == 0 for g in no_bias), 'No bias regularization')
    # Finite differences use a fixed active-ReLU fixture; no learned trajectory.
    gen = torch.Generator(device=device()).manual_seed(20261021)
    for k in ('a',):
        p[k] = torch.ones_like(p[k]).requires_grad_()
    p['V'] = (torch.randn(p['V'].shape, device=device(), dtype=torch.float64, generator=gen)*.03).requires_grad_()
    active = slot['x']@p['A'].T+p['a']
    require(float(active.min()) > .5, 'Synthetic finite differences avoid ReLU boundary')
    val, _ = objective(p, slot, recipe)
    gradients = torch.autograd.grad(val, [p[k] for k in KEYS])
    directions = {k: torch.randn(p[k].shape, device=device(), dtype=torch.float64, generator=gen) for k in KEYS}
    norm = sum(v.square().sum() for v in directions.values()).sqrt()
    directions = {k: v/norm for k, v in directions.items()}
    differences = []
    zero_point = {k: v.detach().clone().requires_grad_(True) for k, v in p.items()}
    zero_point['V'] = torch.zeros_like(p['V']).requires_grad_()
    for point, state in [('V-zero', zero_point), ('V-nonzero', p)]:
        point_loss, _ = objective(state, slot, recipe)
        point_gradients = torch.autograd.grad(point_loss, [state[k] for k in KEYS])
        derivative = sum((g*directions[k]).sum() for k, g in zip(KEYS, point_gradients))
        for h in (1e-5, 1e-6):
            guard()
            plus = {k: state[k].detach()+h*directions[k] for k in KEYS}
            minus = {k: state[k].detach()-h*directions[k] for k in KEYS}
            finite = (objective(plus, slot, recipe)[0]-objective(minus, slot, recipe)[0])/(2*h)
            error = abs(float(finite-derivative))
            tolerance = 1e-7+1e-4*abs(float(derivative))
            require(error <= tolerance, 'Synthetic TD1 directional finite difference '+point)
            differences.append(dict(point=point, h=h, error=error, tolerance=tolerance))
    require(float(gradients[0].abs().max()) > 0, 'CE/L2 can reach nonlinear parameters after nonzero V')
    audit = replay(p, slot, recipe, gradients=True)
    model = dict(parameters={k:v.detach() for k, v in p.items()}, mu=slot['mu'], scale=slot['scale'])
    require(torch.allclose(predict(model, slot['x']), forward(slot['x'], model['parameters']), atol=1e-10, rtol=0),
            'Synthetic post-only inference')
    from train import fit_jobs
    from linear import fit_linear
    require(not any('query' in name for name in inspect.signature(fit_jobs).parameters), 'Train API cannot receive query')
    require(not any('query' in name for name in inspect.signature(fit_linear).parameters), 'LR API cannot receive query')
    return dict(passed=True, models_fitted=0, optimizer_updates=0, real_data_reads=0,
                parameter_count=2400, dtype='float64', initial_logit_error=initial_error,
                independent_objective_error=oe, finite_differences=differences,
                independent_replay=audit, independent_parameter_storage=True,
                zero_V_first_CE_gradient=True, no_bias_L2=True, post_only_inference=True)


if __name__ == '__main__':
    raise RuntimeError('Call run_synthetic only under the registered TD1 engineering budget')
