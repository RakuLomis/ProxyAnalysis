"""Fixed hard HOA1 states and the trainable parent-internal probability law."""
from dataclasses import dataclass
from math import log, sqrt

import torch

from eval.paired_conditional_spectral_transport_pcst1 import common as c, transport, upstream


STATES = 3
DRAWS = 8
FEATURES = 167
PARAMETERS = 8
BLOCKS = (96, 11, 60)


@dataclass(frozen=True)
class HardBank:
    keys: tuple
    views: torch.Tensor  # parent, state, view, Z167
    descriptors: torch.Tensor  # parent, state, descriptor
    base_probabilities: torch.Tensor
    pre_log_count: torch.Tensor  # standardized with the frozen C-training scale
    atoms: torch.Tensor | None  # state, view, connection, original atom
    audit: dict


@dataclass(frozen=True)
class EnergyTerms:
    target_distance: torch.Tensor  # parent, state
    pair_distance: torch.Tensor  # parent, state, other state
    mass: torch.Tensor


def visit_descriptors(atoms):
    """Descriptors of whole hard visits, with axes [..., connection, 12]."""
    c.require(atoms.ndim >= 2 and atoms.shape[-1] == 12 and atoms.shape[-2] > 0,
              'HTG1 nonempty hard visit atom panel')
    unique = atoms[..., 4:6].sum(-2)
    total_unique = unique.sum(-1)
    return torch.stack((total_unique.log1p(), unique[..., 1] / total_unique.clamp_min(1.),
                        atoms[..., 2:4].sum((-1, -2)).log1p(),
                        atoms[..., 8:10].sum((-1, -2)).log1p()), dim=-1)


def _checked_probabilities(probabilities, parents, *, positive=False):
    c.require(probabilities.shape == (parents, STATES) and torch.isfinite(probabilities).all()
              and (probabilities >= 0).all()
              and (not positive or (probabilities > 0).all())
              and (probabilities.sum(-1) - 1.).abs().amax() < 1e-12,
              'HTG1 finite normalized state law')


@torch.no_grad()
def make_bank(model, parents, runtime, seed, *, keep_atoms=False, draws=DRAWS, guard=None):
    """Generate original hard outputs with fixed per-state quadrature and no gradients."""
    guard = guard or c.guard
    guard()
    c.require(type(draws) is int and draws > 0, 'HTG1 fixed positive draw count per state')
    inputs = model.inputs(parents.encoded, parents.context, parents.parent)
    centers, widths, base = model(inputs)
    transport._bounded(centers, widths, model)
    _checked_probabilities(base, len(parents.keys), positive=True)
    rng = torch.Generator(device=centers.device).manual_seed(seed)
    # Reuse the same local-noise draw for each state. P and Perm callers
    # pass the same seed and ordered pre panel, so all laws share randomness.
    noise = torch.rand((draws, len(parents.values), 12), device=centers.device,
                       dtype=centers.dtype, generator=rng).mul_(2.).sub_(1.)
    latent = centers.transpose(0, 1)[:, None] + widths.transpose(0, 1)[:, None] * noise[None]
    atoms, audit = runtime.modules['codec'].decode(latent.reshape(-1, 12))
    atoms = atoms.reshape_as(latent)
    z167 = upstream._access(atoms.flatten(0, 1), parents, runtime)
    z167 = z167.reshape(len(parents.keys), STATES, draws, FEATURES)
    descriptors = torch.stack([visit_descriptors(atoms[..., rows, :]).mean(dim=1)
                               for rows in parents.groups])
    log_count = (parents.context[:, 0] - model.context_mean[0]) / model.context_scale[0]
    c.require(z167.shape == (len(parents.keys), STATES, draws, FEATURES)
              and torch.isfinite(z167).all() and torch.isfinite(descriptors).all()
              and torch.isfinite(log_count).all(), 'HTG1 complete finite Z167 bank')
    guard()
    return HardBank(parents.keys, z167, descriptors, base, log_count, atoms if keep_atoms else None,
                    dict(audit, passed=True, seed=seed, states=STATES, draws_per_state=draws,
                         parent_visits=len(parents.keys), pre_connections=len(parents.values),
                         common_state_noise=True, retry_count=0))


@torch.no_grad()
def truth_views(parents, runtime):
    """Aggregate each original hard visit in its certified parent order."""
    return upstream._access(parents.values[None], parents, runtime)[:, 0]


@torch.no_grad()
def truth_descriptors(parents):
    return torch.stack([visit_descriptors(parents.values[index]) for index in parents.groups])


def _parent_mass(reference, mass):
    if mass is None:
        return reference.new_full((len(reference),), 1. / len(reference))
    c.require(mass.shape == (len(reference),) and mass.device == reference.device
              and mass.dtype == reference.dtype and torch.isfinite(mass).all()
              and (mass >= 0).all() and mass.sum() > 0, 'HTG1 finite nonnegative parent masses')
    return mass / mass.sum()


@torch.no_grad()
def _fit_scale(values, width, mass):
    c.require(values.ndim == 2 and values.shape[1] == width and len(values)
              and torch.isfinite(values).all(), 'HTG1 legal reference scale rows')
    weights = _parent_mass(values, mass)
    center = weights @ values
    spread = (weights @ (values - center).square()).sqrt()
    return torch.where(spread > 1e-12, spread, 1.)


def fit_descriptor_scale(descriptors, mass=None):
    """Fit four scales to legal real post visit descriptors."""
    return _fit_scale(descriptors, 4, mass)


def fit_feature_scale(train_values, mass=None):
    """Fit Z167 scales to legal C-fitting real visits."""
    return _fit_scale(train_values, FEATURES, mass)


def gate_features(bank, descriptor_scale):
    c.require(descriptor_scale.shape == (4,) and torch.isfinite(descriptor_scale).all()
              and (descriptor_scale > 0).all(), 'HTG1 fixed real descriptor scale')
    base_mean = (bank.base_probabilities[..., None] * bank.descriptors).sum(1, keepdim=True)
    d = (bank.descriptors - base_mean) / descriptor_scale
    features = torch.cat((d, d * bank.pre_log_count[:, None, None]), dim=-1)
    c.require(torch.isfinite(features).all(), 'HTG1 finite gate covariates')
    return features


def gate_probabilities(base, features, eta):
    """Bounded log tilt. eta=0 is exact, while the local derivative remains live."""
    c.require(features.shape == (*base.shape, PARAMETERS) and eta.shape == (PARAMETERS,)
              and features.dtype == base.dtype == eta.dtype
              and features.device == base.device == eta.device, 'HTG1 aligned gate coordinates')
    _checked_probabilities(base, len(features), positive=True)
    # The expm1 form normalizes the change from the original law. It is
    # algebraically softmax(log(base) + shift), preserving exact zero tilt.
    change = (log(2.) * (features @ eta).tanh()).expm1()
    tilt = base * change
    probabilities = (base + tilt) / (1. + tilt.sum(-1, keepdim=True))
    _checked_probabilities(probabilities, len(features), positive=True)
    return probabilities


def state_view_masses(probabilities, parent_mass, draws=DRAWS):
    c.require(parent_mass.shape == (len(probabilities),) and torch.isfinite(parent_mass).all()
              and (parent_mass > 0).all() and type(draws) is int and draws > 0,
              'HTG1 positive parent mass and integer draws')
    _checked_probabilities(probabilities, len(parent_mass), positive=True)
    return (parent_mass[:, None, None] * probabilities[..., None] / draws).expand(-1, -1, draws)


@torch.no_grad()
def physical_terms(bank, truth_z167, train_scale, mass=None):
    """Energy score sufficient statistics for the exact finite hard mixture."""
    n, k, draws, d = bank.views.shape
    c.require(k == STATES and d == FEATURES and truth_z167.shape == (n, d)
              and train_scale.shape == (d,) and (train_scale > 0).all()
              and torch.isfinite(train_scale).all() and torch.isfinite(truth_z167).all(),
              'HTG1 aligned scoring-only truth and C-training scale')
    # Use a common Euclidean metric with equal per-coordinate block-average
    # squared scales. It keeps the cross-block joint score rather than a sum
    # of unrelated block-wise scores.
    block_weight = torch.cat([train_scale.new_full((size,), 1. / sqrt(len(BLOCKS) * size))
                              for size in BLOCKS])
    factor = block_weight / train_scale
    x = bank.views.reshape(n, k * draws, d) * factor
    y = truth_z167 * factor
    target = torch.linalg.vector_norm(x - y[:, None], dim=-1).reshape(n, k, draws).mean(-1)
    pair = torch.cdist(x, x, compute_mode='donot_use_mm_for_euclid_dist')
    pair = pair.reshape(n, k, draws, k, draws).mean(dim=(2, 4))
    c.require(torch.isfinite(target).all() and torch.isfinite(pair).all(), 'HTG1 finite hard energy terms')
    return EnergyTerms(target, pair, _parent_mass(truth_z167, mass))


def physical_score(terms, probabilities):
    """Expected hard energy including all pairs under independent state draws."""
    _checked_probabilities(probabilities, len(terms.mass))
    direct = (terms.target_distance * probabilities).sum(-1)
    spread = (terms.pair_distance * probabilities[:, :, None] * probabilities[:, None, :]).sum((1, 2))
    return terms.mass @ (direct - .5 * spread)


@torch.no_grad()
def sample_mixture(model, parents, runtime, probabilities, seed, *, draws=64, guard=None):
    """Independent post-free replay under the fitted gate's actual sample law."""
    guard = guard or c.guard
    guard()
    c.require(type(draws) is int and draws > 0, 'HTG1 positive independent replay draws')
    centers, widths, _ = model(model.inputs(parents.encoded, parents.context, parents.parent))
    transport._bounded(centers, widths, model)
    _checked_probabilities(probabilities, len(parents.keys))
    rng = torch.Generator(device=centers.device).manual_seed(seed)
    uniforms = torch.rand((draws, len(parents.keys), 1), dtype=centers.dtype,
                          device=centers.device, generator=rng)
    thresholds = torch.stack((probabilities[:, 0], probabilities[:, 0] + probabilities[:, 1]), dim=-1)
    states = (uniforms >= thresholds[None]).sum(-1)
    connection = torch.arange(len(parents.parent), device=parents.parent.device)[None]
    noise = torch.rand((draws, len(parents.parent), 12), dtype=centers.dtype,
                       device=centers.device, generator=rng).mul_(2.).sub_(1.)
    latent = centers[connection, states[:, parents.parent]] + widths[connection, states[:, parents.parent]] * noise
    hard, audit = runtime.modules['codec'].decode(latent.reshape(-1, 12))
    hard = hard.reshape_as(latent)
    views = upstream._access(hard, parents, runtime)
    guard()
    return hard, views, states, dict(audit, passed=True, seed=seed, draws=draws, retry_count=0)
