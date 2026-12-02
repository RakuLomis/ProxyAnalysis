"""B1 independent statistical encoders and the post-only inference interface."""

from math import sqrt

import torch
from torch.nn import functional as F

ARMS = ('Post-SUP', 'Post-PT', 'ProxyTracer-P', 'ProxyTracer-G')
INFERENCE_NAMES = ('post_w1', 'post_b1', 'post_w2', 'post_b2', 'head_x', 'head_z', 'head_b')


def require(ok, message):
    if not bool(ok):
        raise ValueError('ProxyTracer B1 network: '+message)


def initial_state(seed, dimensions, classes, *, device='cuda:0'):
    state = {}
    for prefix, offset in (('post', 0), ('aux', 100000), ('drift', 200000)):
        rng = torch.Generator(device=device).manual_seed(seed+offset)
        incoming, middle = (64, 64) if prefix == 'drift' else (dimensions, 128)
        for suffix, n, m in (('1', incoming, middle), ('2', middle, 64)):
            gain = sqrt(6./n) if prefix != 'drift' or suffix == '1' else sqrt(6./(n+m))
            state[prefix+'_w'+suffix] = torch.empty((m, n), device=device).uniform_(-gain, gain, generator=rng)
            state[prefix+'_b'+suffix] = torch.zeros(m, device=device)
    state.update(head_state(seed, dimensions, classes, device=device))
    return state


def head_state(seed, dimensions, classes, *, device='cuda:0'):
    rng = torch.Generator(device=device).manual_seed(seed+500000)
    def weight(incoming):
        bound = sqrt(6./(incoming+classes))
        return torch.empty((classes, incoming), device=device).uniform_(-bound, bound, generator=rng)
    return dict(head_x=weight(dimensions), head_z=weight(64), head_b=torch.zeros(classes, device=device))


def encode_batched(state, x, prefix='post'):
    hidden = (torch.bmm(x, state[prefix+'_w1'].transpose(1, 2))+state[prefix+'_b1'][:, None]).relu()
    out = torch.bmm(hidden, state[prefix+'_w2'].transpose(1, 2))+state[prefix+'_b2'][:, None]
    return out if prefix == 'drift' else out.relu()


def logits_batched(state, x):
    return (torch.bmm(x, state['head_x'].transpose(1, 2))+
            torch.bmm(encode_batched(state, x), state['head_z'].transpose(1, 2))+state['head_b'][:, None])


def supervised_loss(logits, y, mass):
    losses = F.cross_entropy(logits.flatten(0, 1), y.flatten(), reduction='none').reshape_as(y)
    return (mass*losses).sum(-1)


def contrastive_loss(q, k, codes, mass, temperature=.2):
    q, k = F.normalize(q, dim=-1, eps=1e-8), F.normalize(k, dim=-1, eps=1e-8)
    sim = torch.bmm(q, k.transpose(1, 2))/temperature
    positive = sim.diagonal(dim1=-2, dim2=-1)
    allowed = codes[:, :, None] != codes[:, None, :]
    forward = sim.masked_fill(~allowed, -torch.inf).logsumexp(-1)
    reverse = sim.transpose(1, 2).masked_fill(~allowed.transpose(1, 2), -torch.inf).logsumexp(-1)
    return .5*((mass*(torch.logaddexp(positive, forward)-positive)).sum(-1)+
               (mass*(torch.logaddexp(positive, reverse)-positive)).sum(-1))


@torch.no_grad()
def predict(state, x):
    require(set(state) == set(INFERENCE_NAMES) and x.is_cuda and x.dtype == torch.float32
            and x.ndim == 2 and torch.isfinite(x).all(), 'finite post-only inference tensors')
    hidden = F.relu(F.linear(x, state['post_w1'], state['post_b1']))
    encoded = F.relu(F.linear(hidden, state['post_w2'], state['post_b2']))
    return F.linear(x, state['head_x'])+F.linear(encoded, state['head_z'], state['head_b'])
