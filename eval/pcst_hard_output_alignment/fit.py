"""PCST1 conditional transport fitted with one added hard-output score."""

from hashlib import sha256
from pathlib import Path

import torch

from eval.paired_conditional_spectral_transport_pcst1 import losses, spectrum, transport

from . import physical


PHYSICAL_WEIGHT = .25
TRAIN_DRAW_OFFSET = 1_000_003
AUDIT_DRAW_OFFSET = 2_000_003


def frozen_source_hashes():
    return {
        f'{module.__name__.rsplit(".", 1)[1]}.py': sha256(Path(module.__file__).read_bytes()).hexdigest()
        for module in (transport, spectrum, losses)
    }


def _gradient_audit(spectral, hard_output, objective, parameters):
    spectral_grad = torch.autograd.grad(spectral, parameters, retain_graph=True)
    hard_grad = torch.autograd.grad(hard_output, parameters, retain_graph=True)
    total_grad = torch.autograd.grad(objective, parameters)
    spectral_grad = torch.cat([g.flatten() for g in spectral_grad])
    hard_grad = torch.cat([g.flatten() for g in hard_grad])
    total_grad = torch.cat([g.flatten() for g in total_grad])
    replay_error = (total_grad - spectral_grad - PHYSICAL_WEIGHT * hard_grad).abs().max()
    spectrum.require(torch.isfinite(total_grad).all() and torch.isfinite(spectral_grad).all()
                     and torch.isfinite(hard_grad).all() and replay_error <= 1e-10,
                     'hard-output auxiliary gradient decomposition')
    return dict(spectral_with_l2_norm=float(spectral_grad.norm()),
                physical_surrogate_norm=float(hard_grad.norm()), total_norm=float(total_grad.norm()),
                weighted_physical_surrogate_norm=float(PHYSICAL_WEIGHT * hard_grad.norm()),
                gradient_additivity_max_abs=float(replay_error))


def fit(pre_z, post_z, post_atoms, context, parent, parent_content, codec, *,
        arm='P', seed=spectrum.TRAIN_SEED, guard=None, synthetic=False, steps=transport.STEPS):
    """Fit a certified C training scope with exact-hard, surrogate-backward CRPS."""
    spectrum.require(arm in ('P', 'Perm') and isinstance(steps, int) and steps > 0
                     and (synthetic or steps == transport.STEPS), 'fixed optimizer contract and arm')
    spectrum.require(pre_z.shape == post_z.shape == post_atoms.shape == (len(parent), transport.DIM)
                     and pre_z.device == post_z.device == post_atoms.device == parent.device
                     and context.shape == (len(parent_content), transport.CONTEXT_DIM)
                     and context.device == parent.device, 'fit input dimensions/device')
    for value in (pre_z, post_z, post_atoms, context):
        spectrum.float64(value, synthetic=synthetic)
    if guard is not None:
        guard()
    spectrum.require(torch.equal(codec.encode(post_atoms), post_z), 'raw physical truth order/encoding differs')
    masses = spectrum.hierarchy(parent, parent_content)
    coordinates = spectrum.fit_coordinates(pre_z, post_z, parent, parent_content, synthetic=synthetic)
    context_coordinates = spectrum.coordinates(context, masses.visit_mass)
    frequencies = spectrum.frequency_bank(pre_z.device)
    model = transport.ConditionalTransport(coordinates, context_coordinates, frequencies,
                                           seed=seed, synthetic=synthetic)
    spectrum.require(((post_z > model.lower) & (post_z < model.upper)).all(),
                     'post encoding outside open safe support')
    canonical_post = coordinates.transform(post_z)
    identity = torch.arange(len(parent), device=parent.device)
    assignment = identity if arm == 'P' else transport._derangement(parent, len(context), seed).to(parent.device)
    spectrum.require(torch.equal(parent[assignment], parent), 'permutation crossed visits')
    changed = assignment != identity
    if arm == 'Perm':
        spectrum.require(torch.equal(changed, masses.counts[parent] > 1), 'missing within-visit derangement')

    target = losses.SpectralObjective.build(coordinates.transform(pre_z), canonical_post[assignment],
                                           canonical_post, parent, masses, frequencies)
    canonical_truth, physical_scale = physical.target_log_scale(post_atoms, masses.connection_mass)
    physical_truth = canonical_truth[assignment]
    inputs = model.inputs(pre_z, context, parent)
    optimizer = torch.optim.AdamW(model.parameters(), lr=transport.LEARNING_RATE, weight_decay=0.)
    parameters = tuple(model.parameters())
    weights = [p for p in parameters if p.ndim == 2]

    def draw_generator(offset):
        return torch.Generator(device=pre_z.device).manual_seed(seed + offset)

    def score(generator):
        centers, halfwidths, mixture = model(inputs)
        terms = target.terms(coordinates.transform(centers), halfwidths / coordinates.scale, mixture)
        l2 = transport.REGULARIZATION * sum(w.square().sum() for w in weights)
        spectral = terms.mean() + l2
        hard_output = physical.hard_log_crps(centers, halfwidths, mixture, parent, physical_truth,
                                            physical_scale, masses.connection_mass, codec, generator)
        return spectral + PHYSICAL_WEIGHT * hard_output, spectral, hard_output, terms, l2, centers, halfwidths, mixture

    def describe():
        # A common audit stream keeps the before/after score comparable without
        # advancing the independent optimizer stream.
        objective, spectral, hard_output, terms, l2, centers, halfwidths, mixture = score(
            draw_generator(AUDIT_DRAW_OFFSET))
        gradients = _gradient_audit(spectral, hard_output, objective, parameters)
        with torch.no_grad():
            transport._bounded(centers, halfwidths, model)
            spectrum.require(torch.isfinite(objective) and torch.isfinite(mixture).all(),
                             'nonfinite training result')
            occupancy = masses.visit_mass @ mixture
            near_bound = (((centers - halfwidths - model.lower) < 1e-6)
                          | ((model.upper - centers - halfwidths) < 1e-6)).to(torch.float64)
            return dict(objective=float(objective.detach()), terms=dict(zip(losses.NAMES, terms.tolist())),
                        spectral_with_l2=float(spectral.detach()), hard_log_crps=float(hard_output.detach()),
                        regularization=float(l2.detach()), state_mass=occupancy.tolist(),
                        near_support_boundary=float(near_bound.mean()),
                        center_min=centers.amin(dim=(0, 1)).tolist(),
                        center_max=centers.amax(dim=(0, 1)).tolist(),
                        mean_halfwidth=halfwidths.mean(dim=(0, 1)).tolist(), gradients=gradients)

    initial = describe()
    train_generator = draw_generator(TRAIN_DRAW_OFFSET)
    for _ in range(steps):
        if guard is not None:
            guard()
        optimizer.zero_grad(set_to_none=True)
        score(train_generator)[0].backward()
        optimizer.step()
    if guard is not None:
        guard()
    final = describe()
    with torch.no_grad():
        matched = (post_z[assignment] == post_z).all(1)
        alternate = spectrum.phase(canonical_post[assignment], frequencies)
        alternate_mass = (masses.connection_mass[:, None] * alternate).sum(0)
        alternate_parent = losses.parent_moment(alternate, target.membership, masses.counts)
        marginal_error = float(losses.squared_abs(alternate_mass - target.marginal).max().sqrt())
        parent_error = float((alternate_parent - target.parent_cf).abs().max())
        spectrum.require(marginal_error <= 1e-12 and parent_error <= 1e-12,
                         'within-visit permutation changed preserved target moments')
        spectrum.require(all(bool(torch.isfinite(x).all()) for x in parameters), 'nonfinite parameters')
    audit = dict(arm=arm, seed=seed, steps=steps, initial=initial, final=final,
                 bounds={'lower': model.lower.tolist(), 'upper': model.upper.tolist()},
                 visits=len(context), connections=len(parent), contents=len(torch.unique(parent_content)),
                 singleton_visits=int((masses.counts == 1).sum()), reassigned_connections=int(changed.sum()),
                 reassigned_equal_value_connections=int((changed & matched).sum()),
                 marginal_permutation_max_abs=marginal_error, parent_permutation_max_abs=parent_error,
                 scales=coordinates.scale.tolist(), parameters=sum(p.numel() for p in parameters),
                 physical_weight=PHYSICAL_WEIGHT, physical_scales=physical_scale.tolist(),
                 physical_scale_scope='canonical C9 target post, before any within-visit assignment',
                 training_draw_seed=seed + TRAIN_DRAW_OFFSET, audit_draw_seed=seed + AUDIT_DRAW_OFFSET,
                 frozen_source_sha256=frozen_source_hashes())
    return model.eval(), audit
