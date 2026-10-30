"""Finite output characteristic-function ledger; never a density or a loss."""
from common import *
import hashlib


VERSION = 'CMB1-output-CF24-v1'
SEED_CF = 20261026


def _values(values, mass):
    x, w = tensor(values), tensor(mass)
    require(x.ndim == 2 and len(x) > 0 and w.shape == (len(x),), 'CMB1 CF values/weight shape')
    require(bool(torch.isfinite(x).all()) and bool(torch.isfinite(w).all())
            and bool((w >= 0).all()) and abs(float(w.sum()) - 1.) <= 1e-12,
            'CMB1 CF finite normalized empirical mass')
    return x, w


def fit_frequencies(train_std, mass):
    """Only current training target-C post may be supplied by the caller."""
    guard()
    x, w = _values(train_std, mass)
    require(x.shape[1] == 167, 'CMB1 CF output dimension')
    seed = int.from_bytes(hashlib.sha256((str(SEED_CF)+'|CF-output').encode()).digest()[:8], 'little')
    directions = tensor(np.random.default_rng(seed).standard_normal((8, 167)))
    directions = directions / directions.square().sum(1, keepdim=True).sqrt()
    projected = x @ directions.T
    mean = w @ projected
    sd = ((projected - mean).square() * w[:, None]).sum(0).sqrt()
    scale = torch.where(sd <= 1e-12, torch.ones_like(sd), sd)
    radii = tensor([.25, 1., 4.])
    omega = (directions[:, None, :] * radii[None, :, None] / scale[:, None, None]).reshape(24, 167)
    require(bool(torch.isfinite(omega).all()), 'CMB1 finite output frequencies')
    return dict(version=VERSION, omega=omega.detach(), directions=directions.detach(),
                projection_scale=scale.detach(), projection_sd=sd.detach(),
                degenerate_mask=(sd <= 1e-12).detach(), radii=radii,
                seed=SEED_CF, random_namespace='CF-output', training_rows=len(x),
                coordinate='current-scope-post-standardized',
                direction_sha256=hashlib.sha256(directions.detach().cpu().numpy().tobytes()).hexdigest())


def _frequency(freq):
    if isinstance(freq, dict):
        require(freq['version'] == VERSION, 'CMB1 CF version')
        omega = freq['omega']
    else:
        omega = tensor(freq)
    require(omega.ndim == 2 and bool(torch.isfinite(omega).all()), 'CMB1 CF frequency matrix')
    return omega


def empirical_cf(values, mass, freq):
    x, w = _values(values, mass)
    omega = _frequency(freq)
    require(omega.shape[1] == x.shape[1], 'CMB1 CF coordinates match')
    mean = w @ x
    angle = x @ omega.T
    center_angle = (x - mean) @ omega.T
    real, imag = w @ torch.cos(angle), w @ torch.sin(angle)
    centered_real, centered_imag = w @ torch.cos(center_angle), w @ torch.sin(center_angle)
    result = dict(real=real, imag=imag, modulus=(real.square()+imag.square()).sqrt(),
                  centered_real=centered_real, centered_imag=centered_imag, mean=mean)
    require(all(bool(torch.isfinite(v).all()) for v in result.values()), 'CMB1 finite empirical CF')
    return result


def translation_audit(values, mass, delta, freq):
    x, w = _values(values, mass)
    d = tensor(delta)
    require(d.shape == (x.shape[1],), 'CMB1 common translation vector')
    omega = _frequency(freq)
    old, new = empirical_cf(x, w, omega), empirical_cf(x + d, w, omega)
    phase = omega @ d
    c, s = torch.cos(phase), torch.sin(phase)
    expected_real = c*old['real'] - s*old['imag']
    expected_imag = s*old['real'] + c*old['imag']
    phase_error = max(float((new['real']-expected_real).abs().max()),
                      float((new['imag']-expected_imag).abs().max()))
    modulus_error = float((new['modulus']-old['modulus']).abs().max())
    centered_error = max(float((new['centered_real']-old['centered_real']).abs().max()),
                         float((new['centered_imag']-old['centered_imag']).abs().max()))
    require(max(phase_error, modulus_error, centered_error) <= 1e-10,
            'CMB1 phase/modulus/centered characteristic-function translation identity')
    return dict(passed=True, phase_max_absolute_error=phase_error,
                modulus_max_absolute_error=modulus_error,
                centered_max_absolute_error=centered_error,
                frequency_points=len(omega), rows=len(x),
                object='group-constant-translation', original_shape_preserved=True)


def errors(predicted, truth):
    """A descriptive finite-frequency discrepancy, not a density distance."""
    dr, di = predicted['real']-truth['real'], predicted['imag']-truth['imag']
    cr = predicted['centered_real']-truth['centered_real']
    ci = predicted['centered_imag']-truth['centered_imag']
    return dict(complex_RMSE=float((dr.square()+di.square()).mean().sqrt()),
                centered_complex_RMSE=float((cr.square()+ci.square()).mean().sqrt()),
                modulus_RMSE=float((predicted['modulus']-truth['modulus']).square().mean().sqrt()))
