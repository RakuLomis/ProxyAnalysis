"""Small conditional model for a hard-codec pushforward distribution."""
from math import asinh, log

import torch
from torch import nn

from . import losses, spectrum


DIM = spectrum.ENCODED_DIM
STATES = 3
HIDDEN = 32
CONTEXT_DIM = 3
STEPS = 400
LEARNING_RATE = .002
REGULARIZATION = 1e-4


def safe_bounds(device):
    # Every floored exponential is <= 2**40. In the hard codec R_packet is
    # <= 2*2**40+2, and at most two further per-direction slack additions
    # give W <= 4*2**40+2. The stronger ceiling leaves room below 2**53-1
    # and retains the half-count roundtrip offset through exp(log(n + .5)).
    lower = [log(.5) - 1.] * DIM
    upper = [40. * log(2.)] * DIM
    upper[1], upper[6] = asinh(1.) + 1., 2.
    lower[1], lower[6] = -upper[1], -upper[6]
    return tuple(torch.tensor(side, dtype=torch.float64, device=device) for side in (lower, upper))


def context_from_atoms(atoms, parent, parents=None, *, synthetic=False):
    """Compute pre contexts without receiving a post side or identity fields."""
    spectrum.float64(atoms, synthetic=synthetic)
    spectrum.require(atoms.shape == (len(parent), DIM) and atoms.device == parent.device,
                     'atomic input shape for pre context')
    if parents is None:
        parents = int(parent.max()) + 1
    counts = spectrum.visit_counts(parent, parents)
    membership = (torch.arange(parents, device=parent.device)[:, None] == parent).to(atoms.dtype)
    up_down = atoms[:, 4:6]
    spectrum.require((up_down >= 0).all(), 'negative pre unique byte count')
    total = membership @ up_down.sum(1)
    zeros = membership @ (up_down[:, 1] == 0).to(atoms.dtype)
    return torch.stack((counts.to(atoms.dtype).log1p(), total.log1p(), zeros / counts), dim=1)


def _derangement(parent, parents, seed):
    generator = torch.Generator(device='cpu').manual_seed(seed)
    parent = parent.cpu()
    perm = torch.arange(len(parent))
    for visit in range(parents):
        positions = (parent == visit).nonzero().flatten()
        if len(positions) > 1:
            cycle = positions[torch.randperm(len(positions), generator=generator)]
            perm[cycle] = cycle.roll(1)
    return perm


class ConditionalTransport(nn.Module):
    def __init__(self, coordinates, context_coordinates, frequencies, *, seed, synthetic=False):
        super().__init__()
        self.synthetic = synthetic
        self.register_buffer('encoded_mean', coordinates.mean.detach().clone())
        self.register_buffer('encoded_scale', coordinates.scale.detach().clone())
        self.register_buffer('context_mean', context_coordinates.mean.detach().clone())
        self.register_buffer('context_scale', context_coordinates.scale.detach().clone())
        self.register_buffer('frequencies', frequencies.detach().clone())
        lower, upper = safe_bounds(frequencies.device)
        self.register_buffer('lower', lower)
        self.register_buffer('upper', upper)
        inputs = DIM + 2 * spectrum.FREQUENCIES + CONTEXT_DIM
        # Seed locally and initialize on CPU for a replayable frozen start.
        with torch.random.fork_rng(devices=[]):
            generator = torch.Generator(device='cpu').manual_seed(seed)
            self.hidden = nn.Linear(inputs, HIDDEN, dtype=torch.float64)
            self.output = nn.Linear(HIDDEN, STATES * 2 * DIM, dtype=torch.float64)
            self.gate = nn.Linear(CONTEXT_DIM, STATES, dtype=torch.float64)
            with torch.no_grad():
                self.hidden.weight.normal_(0., .08, generator=generator)
                self.output.weight.normal_(0., .01, generator=generator)
                self.output.bias.normal_(0., .015, generator=generator)
                self.gate.weight.normal_(0., .01, generator=generator)
                self.hidden.bias.zero_()
                self.gate.bias.zero_()
        self.to(frequencies.device)

    @property
    def coordinates(self):
        return spectrum.Coordinates(self.encoded_mean, self.encoded_scale)

    def inputs(self, pre_z, context, parent):
        spectrum.float64(pre_z, synthetic=self.synthetic)
        spectrum.float64(context, synthetic=self.synthetic)
        spectrum.require(pre_z.shape == (len(parent), DIM) and context.ndim == 2
                         and context.shape[1] == CONTEXT_DIM and pre_z.device == context.device
                         == parent.device == self.lower.device, 'model input dimensions/device')
        spectrum.visit_counts(parent, len(context))
        relative = (pre_z - self.lower) / (self.upper - self.lower)
        spectrum.require(((relative > 0.) & (relative < 1.)).all(), 'pre encoding outside open safe support')
        pre = self.coordinates.transform(pre_z)
        phase = torch.view_as_real(spectrum.phase(pre, self.frequencies)).flatten(1)
        context_std = (context - self.context_mean) / self.context_scale
        features = torch.cat((pre, phase, context_std[parent]), dim=1)
        width_limit = (self.upper - self.lower) * relative * (1. - relative)
        # Width starts narrow in both raw and standardized coordinates.
        relative_width = torch.minimum(torch.full_like(relative, .2), .05 * self.encoded_scale / width_limit)
        return features, context_std, torch.logit(relative)[:, None, :], torch.logit(relative_width)[:, None, :]

    def forward(self, inputs):
        features, context, center_init, width_init = inputs
        updates = self.output(self.hidden(features).tanh()).reshape(-1, STATES, 2, DIM)
        center_fraction = (center_init + updates[:, :, 0]).sigmoid()
        width_fraction = (width_init + updates[:, :, 1]).sigmoid()
        span = self.upper - self.lower
        centers = self.lower + span * center_fraction
        halfwidths = span * center_fraction * (1. - center_fraction) * width_fraction
        mixture = self.gate(context).softmax(-1)
        return centers, halfwidths, mixture


def restore(state, *, synthetic=False):
    encoded = spectrum.Coordinates(state['encoded_mean'], state['encoded_scale'])
    context = spectrum.Coordinates(state['context_mean'], state['context_scale'])
    model = ConditionalTransport(encoded, context, state['frequencies'], seed=0, synthetic=synthetic)
    model.load_state_dict(state, strict=True)
    lower, upper = safe_bounds(model.lower.device)
    spectrum.require(torch.equal(model.lower, lower) and torch.equal(model.upper, upper)
                     and torch.equal(model.frequencies, spectrum.frequency_bank(model.lower.device)),
                     'transport state has different bounds or frequency bank')
    spectrum.require(all(bool(torch.isfinite(x).all()) for x in model.state_dict().values())
                     and (model.encoded_scale > 0).all() and (model.context_scale > 0).all(),
                     'invalid transport state')
    spectrum.float64(model.encoded_mean, synthetic=synthetic)
    return model.eval()


def _bounded(centers, halfwidths, model):
    spectrum.require(torch.isfinite(centers).all() and torch.isfinite(halfwidths).all()
                     and (halfwidths >= 0).all() and (centers - halfwidths >= model.lower).all()
                     and (centers + halfwidths <= model.upper).all(),
                     'learned support violates frozen bounds')


def fit(pre_z, post_z, context, parent, parent_content, *, arm='P', seed=spectrum.TRAIN_SEED,
        guard=None, synthetic=False, steps=STEPS):
    """Fit one legal target-C scope. All numeric arrays must be certified by caller."""
    spectrum.require(arm in ('P', 'Perm') and isinstance(steps, int) and steps > 0
                     and (synthetic or steps == STEPS), 'fixed optimizer contract and arm')
    spectrum.require(pre_z.shape == post_z.shape == (len(parent), DIM)
                     and pre_z.device == post_z.device == parent.device
                     and context.shape == (len(parent_content), CONTEXT_DIM)
                     and context.device == parent.device, 'fit input dimensions/device')
    spectrum.float64(pre_z, synthetic=synthetic)
    spectrum.float64(post_z, synthetic=synthetic)
    spectrum.float64(context, synthetic=synthetic)
    if guard is not None:
        guard()
    masses = spectrum.hierarchy(parent, parent_content)
    coordinates = spectrum.fit_coordinates(pre_z, post_z, parent, parent_content, synthetic=synthetic)
    context_coordinates = spectrum.coordinates(context, masses.visit_mass)
    frequencies = spectrum.frequency_bank(pre_z.device)
    model = ConditionalTransport(coordinates, context_coordinates, frequencies, seed=seed, synthetic=synthetic)
    spectrum.require(((post_z > model.lower) & (post_z < model.upper)).all(),
                     'post encoding outside open safe support')
    canonical_post = coordinates.transform(post_z)
    identity = torch.arange(len(parent), device=parent.device)
    assignment = identity if arm == 'P' else _derangement(parent, len(context), seed).to(parent.device)
    spectrum.require(torch.equal(parent[assignment], parent), 'permutation crossed visits')
    changed = assignment != identity
    if arm == 'Perm':
        spectrum.require(torch.equal(changed, masses.counts[parent] > 1), 'missing within-visit derangement')
    target = losses.SpectralObjective.build(coordinates.transform(pre_z), canonical_post[assignment],
                                           canonical_post, parent, masses, frequencies)
    inputs = model.inputs(pre_z, context, parent)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.)
    weights = [p for p in model.parameters() if p.ndim == 2]

    def score():
        centers, halfwidths, mixture = model(inputs)
        values = target.terms(coordinates.transform(centers), halfwidths / coordinates.scale, mixture)
        l2 = REGULARIZATION * sum(w.square().sum() for w in weights)
        return values.mean() + l2, values, l2, centers, halfwidths, mixture

    def describe(scored):
        objective, terms, penalty, centers, halfwidths, mixture = scored
        _bounded(centers, halfwidths, model)
        spectrum.require(torch.isfinite(objective) and torch.isfinite(mixture).all(), 'nonfinite training result')
        occupancy = masses.visit_mass @ mixture
        near_bound = (((centers - halfwidths - model.lower) < 1e-6)
                      | ((model.upper - centers - halfwidths) < 1e-6)).to(torch.float64)
        return dict(objective=float(objective), terms=dict(zip(losses.NAMES, terms.tolist())),
                    regularization=float(penalty), state_mass=occupancy.tolist(),
                    near_support_boundary=float(near_bound.mean()),
                    center_min=centers.amin(dim=(0, 1)).tolist(), center_max=centers.amax(dim=(0, 1)).tolist(),
                    mean_halfwidth=halfwidths.mean(dim=(0, 1)).tolist())

    with torch.no_grad():
        initial = describe(score())
    for _ in range(steps):
        if guard is not None:
            guard()
        optimizer.zero_grad(set_to_none=True)
        objective = score()[0]
        objective.backward()
        optimizer.step()
    if guard is not None:
        guard()
    with torch.no_grad():
        final = describe(score())
        matched = (post_z[assignment] == post_z).all(1)
        alternate = spectrum.phase(canonical_post[assignment], frequencies)
        alternate_mass = (masses.connection_mass[:, None] * alternate).sum(0)
        alternate_parent = losses.parent_moment(alternate, target.membership, masses.counts)
        marginal_error = float(losses.squared_abs(alternate_mass - target.marginal).max().sqrt())
        parent_error = float((alternate_parent - target.parent_cf).abs().max())
        spectrum.require(marginal_error <= 1e-12 and parent_error <= 1e-12,
                         'within-visit permutation changed preserved target moments')
    spectrum.require(all(bool(torch.isfinite(x).all()) for x in model.parameters()), 'nonfinite parameters')
    audit = dict(arm=arm, seed=seed, steps=steps, initial=initial, final=final,
                 bounds={'lower': model.lower.tolist(), 'upper': model.upper.tolist()},
                 visits=len(context), connections=len(parent), contents=len(torch.unique(parent_content)),
                 singleton_visits=int((masses.counts == 1).sum()), reassigned_connections=int(changed.sum()),
                 reassigned_equal_value_connections=int((changed & matched).sum()),
                 marginal_permutation_max_abs=marginal_error, parent_permutation_max_abs=parent_error,
                 scales=coordinates.scale.tolist(), parameters=sum(p.numel() for p in model.parameters()))
    return model.eval(), audit


@torch.no_grad()
def sample(model, pre_z, context, parent, M, seed):
    """Draw independent parent states per view and local noise per connection."""
    spectrum.require(isinstance(M, int) and M > 0, 'positive number of generated views')
    centers, halfwidths, mixture = model(model.inputs(pre_z, context, parent))
    _bounded(centers, halfwidths, model)
    spectrum.require(torch.isfinite(mixture).all(), 'nonfinite state probabilities')
    generator = torch.Generator(device=pre_z.device).manual_seed(seed)
    uniforms = torch.rand((M, len(context), 1), device=pre_z.device, dtype=pre_z.dtype, generator=generator)
    # Only the first two boundaries matter. Computing them directly is also
    # supported under deterministic CUDA, unlike torch.cumsum here.
    thresholds = torch.stack((mixture[:, 0], mixture[:, 0] + mixture[:, 1]), dim=1)
    state = (uniforms >= thresholds[None]).sum(-1)
    connection = torch.arange(len(parent), device=pre_z.device)[None, :]
    noise = torch.rand((M, len(parent), DIM), device=pre_z.device, dtype=pre_z.dtype, generator=generator)
    latent = centers[connection, state[:, parent]] + halfwidths[connection, state[:, parent]] * (2. * noise - 1.)
    spectrum.require(torch.isfinite(latent).all() and (latent >= model.lower).all()
                     and (latent <= model.upper).all(), 'sample violates frozen support')
    return latent, state
