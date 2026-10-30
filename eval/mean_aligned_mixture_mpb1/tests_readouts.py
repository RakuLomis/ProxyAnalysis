"""MPB1 synthetic readout acceptance: no production package or model reads.

The owning runtime must call readouts.configure first and charge runtime to
its engineering budget. Full synthetic LR fitting is opt-in via solve=True.
"""
from __future__ import annotations

import time

import numpy as np
import torch

try:
    from . import readouts
except ImportError:
    import readouts


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MPB1 synthetic readout: ' + message)


def _rejected(callback, message):
    try:
        callback()
    except RuntimeError:
        return
    raise RuntimeError('MPB1 synthetic negative failed: ' + message)


def run(cuda=True, solve=False):
    """Validate original 480/672-row risks, derivatives, gauge and input shape.

    CPU mode is structural only. It never weakens the CUDA-only production
    fitting interface. No actual trained checkpoint is consumed in either mode.
    """
    started = time.perf_counter()
    require(readouts.ROW_COUNTS == (96, 288, 336, 480, 672), 'registered MIX480 and complete-C672 risks are accepted')
    require(readouts.POLICY == dict(max_iter=4000, max_eval=20000, lbfgs_phase_updates=1024,
                                  newton_max_updates=32, original_gradient_max=1e-5,
                                  objective_replay_tolerance=1e-10, gradient_replay_tolerance=1e-10),
            'unchanged numerical policy')
    if not cuda:
        x = torch.zeros((480, 167), dtype=torch.float64)
        y = torch.arange(480, dtype=torch.long) % 6
        mass = torch.full((480,), 1/480, dtype=torch.float64)
        _rejected(lambda: readouts.validate(dict(x=x, y=y, mass=mass)), 'CPU risk')
        return dict(passed=True, structural_only=True, source_data_reads=0,
                    real_model_reads=0, new_scientific_fits=0, synthetic_fits=0,
                    MIX480_declared=True, CPU_production_rejected=True,
                    seconds=time.perf_counter()-started)

    require(torch.cuda.is_available(), 'CUDA required for numerical engineering acceptance')
    rng = np.random.default_rng(2026103007)
    def tensor(value, dtype=torch.float64):
        return torch.as_tensor(value, device='cuda', dtype=dtype)
    x96 = tensor(rng.normal(size=(96, 167)) * .2)
    y96 = tensor(np.arange(96) % 6, torch.long)
    d96 = dict(x=x96, y=y96, mass=tensor(np.full(96, 1/96)))
    # Repeating each original row five times, sharing its mass, must leave the
    # exact mathematical training risk unchanged. This catches /N redivision.
    d480 = dict(x=x96.repeat_interleave(5, 0), y=y96.repeat_interleave(5),
                mass=tensor(np.full(480, 1/480)))
    d672 = dict(x=x96.repeat_interleave(7, 0), y=y96.repeat_interleave(7),
                mass=tensor(np.full(672, 1/672)))
    w = tensor(rng.normal(size=(6, 167)) * .03)
    b = tensor(rng.normal(size=6) * .02)
    state = dict(weight=w, bias=b)
    j96, g96, a96 = readouts.audit_details(state, d96)
    j480, g480, a480 = readouts.audit_details(state, d480)
    j672, g672, a672 = readouts.audit_details(state, d672)
    repeat_objective_error = abs(float(j96)-float(j480))
    repeat_gradient_error = float((g96-g480).abs().max())
    require(max(repeat_objective_error, repeat_gradient_error) < 1e-10,
            'same mass repeated rows retain original CE/L2/gradient')
    repeat672_objective_error = abs(float(j96)-float(j672))
    repeat672_gradient_error = float((g96-g672).abs().max())
    require(max(repeat672_objective_error,repeat672_gradient_error) < 1e-10,
            'complete-C672 keeps the same original weighted objective and derivative')
    # Pure structural checks for each legal row count, with six balanced labels.
    for rows in readouts.ROW_COUNTS:
        data = dict(x=tensor(rng.normal(size=(rows, 167)) * .1),
                    y=tensor(np.arange(rows) % 6, torch.long), mass=tensor(np.full(rows, 1/rows)))
        readouts.validate(data)
    logits = readouts.predict(state, d480['x'])
    expected = d480['x'] @ w.T + b
    require(torch.equal(logits, expected) and logits.shape == (480, 6),
            'same input only enters fixed linear post-only interface')
    common_shift = dict(weight=w, bias=b+.37)
    shift_j, shift_g, _ = readouts.audit_details(common_shift, d480)
    gauge_objective_error = abs(float(shift_j)-float(j480))
    gauge_gradient_error = float((shift_g-g480).abs().max())
    require(max(gauge_objective_error,gauge_gradient_error) < 1e-10,
            'unpenalized common bias gauge retains original risk/gradient')

    differences = []
    for rows,data,gradient in [(480,d480,g480),(672,d672,g672)]:
        direction = gradient / gradient.norm()
        analytic = float((gradient*direction).sum())
        for step in (1e-4, 1e-5):
            def endpoint(sign):
                return dict(weight=w+sign*step*direction[:, :167],
                            bias=b+sign*step*direction[:, 167])
            plus = readouts.audit_details(endpoint(1.), data)[0]
            minus = readouts.audit_details(endpoint(-1.), data)[0]
            finite = float((plus-minus)/(2*step))
            error = abs(finite-analytic)
            require(error < 1e-7*max(1.,abs(analytic)), 'synthetic directional finite difference')
            differences.append(dict(rows=rows,step=step,analytic=analytic,finite_difference=finite,absolute_error=error))

    bad = dict(d480, x=d480['x'].float())
    _rejected(lambda: readouts.validate(bad), 'float32 feature risk')
    zero = d480['mass'].clone();zero[0] = 0.
    _rejected(lambda: readouts.validate(dict(d480, mass=zero)), 'zero row mass')
    unequal = d480['mass'].clone();unequal[0] += 1e-3;unequal[5] -= 1e-3
    _rejected(lambda: readouts.validate(dict(d480, mass=unequal)), 'changed per-class mass')
    nonfinite = d480['x'].clone();nonfinite[0,0] = float('nan')
    _rejected(lambda: readouts.validate(dict(d480, x=nonfinite)), 'nonfinite feature')
    _rejected(lambda: readouts.predict(state, torch.zeros((1,167),dtype=torch.float64)),
              'CPU inference disallowed')
    _rejected(lambda: readouts.validate(dict(d480,x=d480['x'][:,:166])), '166-feature risk')
    _rejected(lambda: readouts.validate(dict(x=d480['x'][:432],y=d480['y'][:432],
                                            mass=tensor(np.full(432,1/432)))),
              '432 rows are outside this registered MPB1 matrix')

    fit_log = None
    if solve:
        solved, fit_log = readouts.fit(d480, context=dict(synthetic=True, production_reads=0))
        accepted = readouts.audit(solved, d480)
        require(accepted['accepted'] is True and fit_log['accepted'] is True,
                'synthetic480 original NR2 solve acceptance')
        fit_log = {key: fit_log[key] for key in (
            'accepted','objective','max_gradient','lbfgs_updates','newton_updates',
            'function_evaluations','seconds','cuda_event_seconds')}
    torch.cuda.synchronize()
    return dict(passed=True, structural_only=False, source_data_reads=0,
                real_model_reads=0, new_scientific_fits=0, synthetic_fits=int(bool(solve)),
                MIX480_accepted=True, original_risk_dimensions=[480,167],
                original_risk=a480, row_replication_objective_error=repeat_objective_error,
                row_replication_gradient_error=repeat_gradient_error,
                full_C672_accepted=True,full_C672_original_risk=a672,
                row672_replication_objective_error=repeat672_objective_error,
                row672_replication_gradient_error=repeat672_gradient_error,
                bias_gauge_objective_error=gauge_objective_error,
                bias_gauge_gradient_error=gauge_gradient_error,
                directional_checks=differences, negative_cases=7,
                solver_acceptance=fit_log, seconds=time.perf_counter()-started)
