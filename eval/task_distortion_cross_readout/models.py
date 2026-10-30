"""TD1: 2400-parameter, all-FP64, train-only residual readout definitions."""
from common import *

KEYS = ('A', 'a', 'V', 'W', 'c')
WEIGHTS = ('A', 'V', 'W')
INPUTS, WIDTH, CLASSES = 167, 8, 6


def check_slot(slot):
    for k in ('x', 'mass', 'mu', 'scale'):
        require(slot[k].is_cuda and slot[k].dtype == torch.float64 and torch.isfinite(slot[k]).all(),
                'TD1 CUDA64 finite slot '+k)
    require(slot['x'].ndim == 2 and slot['x'].shape[1] == INPUTS and len(slot['x']) > 0,
            'TD1 167-input training slot')
    require(slot['y'].is_cuda and slot['y'].dtype == torch.long and
            tuple(slot['y'].shape) == (len(slot['x']),), 'TD1 CUDA labels')
    require(tuple(slot['mass'].shape) == (len(slot['x']),) and (slot['mass'] > 0).all() and
            abs(float(slot['mass'].sum())-1) < 1e-12, 'TD1 positive normalized training mass')
    require(tuple(slot['mu'].shape) == (INPUTS,) and tuple(slot['scale'].shape) == (INPUTS,) and
            (slot['scale'] > 0).all(), 'TD1 training coordinate schema')
    require(float((F.one_hot(slot['y'], CLASSES).to(torch.float64).T@slot['mass']-1/CLASSES)
                  .abs().max()) < 1e-12, 'TD1 equal six-class mass')


def initial(slot, lr_model, seed):
    check_slot(slot)
    require(torch.equal(slot['mu'], lr_model['mu']) and torch.equal(slot['scale'], lr_model['scale']),
            'TD1 own-LR initialization uses different coordinates')
    require(tuple(lr_model['weight'].shape) == (CLASSES, INPUTS) and
            tuple(lr_model['bias'].shape) == (CLASSES,), 'TD1 own-LR shape')
    require(lr_model['weight'].dtype == lr_model['bias'].dtype == torch.float64 and
            lr_model['weight'].is_cuda and lr_model['bias'].is_cuda, 'TD1 own-LR CUDA64')
    generator = torch.Generator(device=device()).manual_seed(int(seed))
    A = torch.empty((WIDTH, INPUTS), device=device(), dtype=torch.float64)
    a = torch.empty(WIDTH, device=device(), dtype=torch.float64)
    bound = INPUTS**-.5
    A.uniform_(-bound, bound, generator=generator)
    a.uniform_(-bound, bound, generator=generator)
    result = dict(A=A, a=a, V=torch.zeros((CLASSES, WIDTH), device=device(), dtype=torch.float64),
                  W=lr_model['weight'].detach().clone(), c=lr_model['bias'].detach().clone())
    require(sum(v.numel() for v in result.values()) == 2400, 'TD1 parameter count')
    with torch.no_grad():
        own = slot['x']@lr_model['weight'].T+lr_model['bias']
        error = float((forward(slot['x'], result)-own).abs().max())
    require(error <= 1e-10, 'TD1 V=0 must reproduce this material own LR')
    return result


def forward(x, state):
    # Keep the frozen LR's matmul-then-bias numerical path, including at zero V.
    return x@state['W'].T+state['c'] + F.relu(F.linear(x, state['A'], state['a']))@state['V'].T


def predict(model, raw):
    """Caller supplies authorized raw post features; no reader exists here."""
    require(raw.is_cuda and raw.dtype == torch.float64 and raw.ndim == 2 and raw.shape[1] == INPUTS,
            'TD1 inference requires CUDA64 raw post tensor')
    guard()
    state = model['parameters'] if 'parameters' in model else model['state']
    logits = forward((raw-model['mu'])/model['scale'], state)
    require(torch.isfinite(logits).all(), 'TD1 nonfinite post-only inference')
    return logits


def objective(state, slot, recipe):
    logits = forward(slot['x'], state)
    ce = (F.cross_entropy(logits, slot['y'], reduction='none')*slot['mass']).sum()
    regularizer = float(recipe['gamma'])*sum(state[k].square().sum() for k in WEIGHTS)
    return ce+regularizer, torch.stack([ce, regularizer])


def independent_objective(state, slot, recipe):
    hidden = (slot['x']@state['A'].T+state['a']).clamp_min(0)
    logits = slot['x']@state['W'].T+state['c']+hidden@state['V'].T
    ce = (slot['mass']*(logits.logsumexp(1)-logits.gather(1, slot['y'][:, None]).squeeze(1))).sum()
    regularizer = float(recipe['gamma'])*(state['W'].square().sum()+state['A'].square().sum()+state['V'].square().sum())
    return ce+regularizer, torch.stack([ce, regularizer])


def replay(state, slot, recipe, gradients=False):
    require(all(state[k].is_cuda and state[k].dtype == torch.float64 and torch.isfinite(state[k]).all()
                for k in KEYS), 'TD1 finite CUDA64 parameters')
    with torch.enable_grad():
        p = {k: state[k].detach().clone().requires_grad_(True) for k in KEYS}
        value, parts = objective(p, slot, recipe)
        independent, _ = independent_objective(p, slot, recipe)
        error = abs(float(value.detach())-float(independent.detach()))
        require(error <= 1e-10, 'TD1 independent CE/L2 objective replay')
        result = dict(objective=float(value.detach()), CE=float(parts[0].detach()), L2=float(parts[1].detach()),
                      objective_replay_error=error,
                      parameter_norms={k: float(p[k].detach().norm()) for k in KEYS})
        if gradients:
            direct = torch.autograd.grad(value, [p[k] for k in KEYS], retain_graph=True)
            other = torch.autograd.grad(independent, [p[k] for k in KEYS])
            gradient_error = max(float((x-y).abs().max()) for x, y in zip(direct, other))
            require(gradient_error <= 1e-10, 'TD1 independent gradient replay')
            result['gradient_replay_error'] = gradient_error
            result['original_gradient_norm'] = float(sum(g.square().sum() for g in direct).sqrt())
    return result
