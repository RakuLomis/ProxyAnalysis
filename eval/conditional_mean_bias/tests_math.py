"""Synthetic-only CMB1 invariants, scheduled and charged by the root runtime."""
from common import *
import context_basis
import bias_head
import empirical_cf


def _cpu_replay(model, q, y, w):
    psi = context_basis.transform(model['basis'], q).detach().cpu().numpy()
    yn, wn = y.detach().cpu().numpy(), w.detach().cpu().numpy()
    eta = wn @ yn
    penalty = model['penalty']
    if psi.shape[1]:
        a = np.sqrt(wn[:, None])*psi
        u, s, vh = np.linalg.svd(a, full_matrices=False)
        theta = vh.T @ ((s/(s*s+penalty))[:, None] * (u.T @ (np.sqrt(wn[:, None])*(yn-eta))))
    else:
        theta = np.empty((0, yn.shape[1]))
    result = eta + psi @ theta
    got = bias_head.predict(model, q).detach().cpu().numpy()
    error = float(np.max(np.abs(result-got))/max(1., float(np.max(np.abs(result)))))
    require(error <= 1e-10, 'CMB1 independent CPU/CUDA synthetic head prediction')
    objective = float(np.sum(wn[:, None]*(result-yn)**2)+penalty*np.sum(theta**2))
    theta_gpu = model['theta']
    eta_gpu = model['eta']
    psi_gpu = tensor(psi)
    residual_gpu = eta_gpu+psi_gpu @ theta_gpu-y
    objective_gpu = float((w[:, None]*residual_gpu.square()).sum()+penalty*theta_gpu.square().sum())
    objective_error = abs(objective-objective_gpu)/max(1., abs(objective))
    grad_cpu = 2*(psi.T @ (wn[:, None]*(result-yn))+penalty*theta)
    grad_gpu = 2*(psi_gpu.T @ (w[:, None]*residual_gpu)+penalty*theta_gpu)
    gradient_error = float(np.max(np.abs(grad_cpu-grad_gpu.detach().cpu().numpy()))) if grad_cpu.size else 0.
    require(objective_error <= 1e-10 and gradient_error <= 1e-10,
            'CMB1 independent CPU/CUDA objective and analytic gradient')
    return error


def run():
    guard()
    rng = np.random.default_rng(20261025)
    q = tensor(rng.normal(size=(64, 3)))
    q[:, 0] += 4.
    q[:, 1] += 12.
    q[:, 2] = torch.sigmoid(q[:, 2])
    w = tensor(np.full(64, 1./64))
    y = tensor(rng.normal(size=(64, 167))) + q @ tensor(rng.normal(size=(3, 167)))
    rows, models = [], {}
    for kind in context_basis.KINDS:
        model, log = bias_head.fit(q, y, w, kind, context='synthetic-no-real-data')
        replay = _cpu_replay(model, q, y, w)
        models[kind] = model
        rows.append(dict(kind=kind, cpu_CUDA_relative_error=replay,
                         edf=log['edf_nonintercept'], edf_target=log['edf_target'],
                         gradient=log['gradient_max'], rank=log['rank']))
    ids = np.repeat(np.arange(16).astype(str), 4)
    content_mean = y.reshape(16, 4, 167).mean(1).repeat_interleave(4, dim=0)
    # Only the same-content target identity differs; the source-P center is common.
    center = tensor(rng.normal(size=(64, 167)))
    pgt = []
    for kind in ['LOCAL4', 'FOURIER8']:
        pair, _ = bias_head.fit(q, y-center, w, kind)
        group, _ = bias_head.fit(q, content_mean-center, w, kind, basis=pair['basis'])
        pgt.append(dict(kind=kind, **bias_head.audit_pgt(pair, group, q, y, ids, w)))
    constant = tensor(np.tile([1., 2., .5], (16, 1)))
    wc = tensor(np.full(16, 1./16))
    for kind in context_basis.KINDS:
        model, log = bias_head.fit(constant, y[:16], wc, kind)
        require(log['rank'] == 0 and log['alias_CONST'], 'CMB1 all-identical input exact CONST alias')
        require(torch.equal(bias_head.predict(model, constant), model['eta'].expand(16, 167)),
                'CMB1 CONST alias exact predictions')
    # Rank-one and rank-two policies are deliberately not EDF=2.
    low_ranks = []
    for rank in [1, 2]:
        a = torch.zeros((64, 3), device=device(), dtype=torch.float64)
        a[:, :rank] = q[:, :rank]
        model, log = bias_head.fit(a, y, w, 'LIN')
        require(log['rank'] == rank and abs(log['edf_nonintercept']-rank/2.) <= 1e-10,
                'CMB1 registered low-rank EDF policy')
        low_ranks.append(dict(rank=rank, edf=log['edf_nonintercept']))
    freq = empirical_cf.fit_frequencies(y, w)
    cf = empirical_cf.translation_audit(y, w, tensor(rng.normal(size=167)), freq)
    # Numeric q ordering, not opaque identities, fixes local initialization.
    permutation = np.random.default_rng(8).permutation(len(q))
    basis, _ = context_basis.fit(q, w, 'LOCAL4')
    permuted, _ = context_basis.fit(q[permutation], w[permutation], 'LOCAL4')
    gate_error = float((basis['centers']-permuted['centers']).abs().max())
    require(gate_error <= 1e-10, 'CMB1 fixed numeric local routing independent of anonymous row order')
    shift, audit = bias_head.class_shift(models['FOURIER8'], q)
    require(shift.shape == (167,), 'CMB1 class shift dimension')
    return dict(passed=True, synthetic_only=True, actual_training=False,
                head_tests=rows, P_GroupTarget=pgt, low_rank_policy=low_ranks,
                characteristic_translation=cf, local_permutation_error=gate_error,
                class_shift_identity_error=audit['identity_error'],
                H_reads=0, target_U_training_numeric_reads=0)
