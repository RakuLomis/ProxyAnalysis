"""Independent tiny post encoders and directional pretraining objective."""

from math import sqrt

import torch
from torch.nn import functional as F


ARMS = ('Post-SUP', 'Post-PT', 'ProxyTracer-P', 'ProxyTracer-G')
INFERENCE_NAMES = ('post_w1', 'post_b1', 'post_w2', 'post_b2', 'head_x', 'head_z', 'head_b')


def require(condition, message):
    if not bool(condition):
        raise ValueError('ProxyTracer network: ' + message)


def _linear_state(generator, incoming, outgoing, device):
    bound = 1 / sqrt(incoming)
    weight = torch.empty((outgoing, incoming), device=device, dtype=torch.float32)
    bias = torch.empty(outgoing, device=device, dtype=torch.float32)
    return (weight.uniform_(-bound, bound, generator=generator),
            bias.uniform_(-bound, bound, generator=generator))


def initial_state(seed, dimensions, classes, warm_weight, warm_bias):
    require(warm_weight.is_cuda and warm_weight.dtype == torch.float32
            and warm_weight.shape == (classes, dimensions)
            and warm_bias.shape == (classes,) and warm_bias.device == warm_weight.device
            and warm_bias.dtype == torch.float32, 'original LR warm state shape and dtype')
    state = {}
    for prefix, offset, incoming in (('post', 0, dimensions), ('aux', 100000, dimensions),
                                     ('drift', 200000, 32)):
        rng = torch.Generator(device=warm_weight.device).manual_seed(seed + offset)
        middle = 64 if prefix != 'drift' else 32
        state[prefix+'_w1'], state[prefix+'_b1'] = _linear_state(rng, incoming, middle, warm_weight.device)
        state[prefix+'_w2'], state[prefix+'_b2'] = _linear_state(rng, middle, 32, warm_weight.device)
    state.update(head_x=warm_weight.detach().clone(), head_z=warm_weight.new_zeros((classes, 32)),
                 head_b=warm_bias.detach().clone())
    return state


def encode_batched(state, x, prefix='post'):
    h = torch.bmm(x, state[prefix+'_w1'].transpose(1, 2)) + state[prefix+'_b1'][:, None]
    return torch.bmm(h.relu(), state[prefix+'_w2'].transpose(1, 2)) + state[prefix+'_b2'][:, None]


def logits_batched(state, x):
    return (torch.bmm(x, state['head_x'].transpose(1, 2)) +
            torch.bmm(encode_batched(state, x), state['head_z'].transpose(1, 2)) +
            state['head_b'][:, None])


def supervised_loss(logits, y, mass):
    rows = F.cross_entropy(logits.flatten(0, 1), y.flatten(), reduction='none').reshape_as(y)
    return (mass * rows).sum(-1)


class _TargetPermutation(torch.autograd.Function):
    """The backward of a bijection is its inverse permutation, without scatter."""

    @staticmethod
    def forward(ctx, x, donor, inverse):
        ctx.save_for_backward(inverse)
        return x.gather(1, donor[..., None].expand(-1, -1, x.shape[-1]))

    @staticmethod
    def backward(ctx, gradient):
        inverse, = ctx.saved_tensors
        return gradient.gather(1, inverse[..., None].expand(-1, -1, gradient.shape[-1])), None, None


def permute_targets(x, donor, inverse):
    return _TargetPermutation.apply(x, donor, inverse)


def contrastive_loss(q, k, negative, mass, temperature=.2):
    """One paired target per query, with same-URL repeats excluded from negatives."""
    single = q.ndim == 2
    if single:
        q, k, negative, mass = (v.unsqueeze(0) for v in (q, k, negative, mass))
    q = F.normalize(q, dim=-1, eps=1e-8)
    k = F.normalize(k, dim=-1, eps=1e-8)
    similarity = torch.bmm(q, k.transpose(1, 2)) / temperature
    positive = similarity.diagonal(dim1=-2, dim2=-1)
    negative_logsum = similarity.masked_fill(~negative, -torch.inf).logsumexp(-1)
    reverse_logsum = similarity.transpose(1, 2).masked_fill(~negative.transpose(1, 2), -torch.inf).logsumexp(-1)
    row = torch.logaddexp(positive, negative_logsum) - positive
    column = torch.logaddexp(positive, reverse_logsum) - positive
    result = .5 * ((mass * row).sum(-1) + (mass * column).sum(-1))
    return result[0] if single else result


@torch.no_grad()
def predict(state, x):
    """Frozen post-only forward; x uses its training scope's standardization."""
    require(x.is_cuda and x.dtype == torch.float32 and x.ndim == 2 and torch.isfinite(x).all(),
            'prediction needs finite CUDA float32 standardized post')
    h = F.linear(F.relu(F.linear(x, state['post_w1'], state['post_b1'])),
                 state['post_w2'], state['post_b2'])
    return F.linear(x, state['head_x']) + F.linear(h, state['head_z'], state['head_b'])
