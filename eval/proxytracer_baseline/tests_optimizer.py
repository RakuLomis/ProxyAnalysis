"""Independent native-Adam first-update check, entirely synthetic."""


def run():
    from eval.pcst_connection_crps_audit.runtime import numeric_runtime
    torch, runtime = numeric_runtime()
    from . import common as c, network, trainer
    from .tests_training import make_fixture
    job = make_fixture(60, 178, 30, 'Post-SUP', c.RECIPES[5], c.SELECT_SEED)
    actual, = trainer.fit_jobs([job], execution='eager', guard=c.guard, steps=2,
        snapshot_steps={a: ((1, 2, 4) if a == 'Post-SUP' else (2,)) for a in c.ARMS})
    initial = network.initial_state(job['seed'], 178, 30)
    state = {key: torch.nn.Parameter(initial[key].clone()) for key in network.INFERENCE_NAMES}
    optimizer = torch.optim.Adam(list(state.values()), lr=job['lr'], betas=(.9, .999),
                                 eps=1e-8, weight_decay=0, foreach=False)
    indices = trainer.balanced_schedule(job['content_codes'], job['seed']+410000, 2)[0]
    x, y = job['xpost'][indices], job['y'][indices]
    mass = job['mass'][indices]*2
    objective = network.supervised_loss(network.logits_batched({key: value[None] for key, value in state.items()},
                      x[None]), y[None], mass[None]).sum()
    objective = objective+.5*job['gamma']*sum(value.square().sum() for key, value in state.items()
                        if key in ('post_w1', 'post_w2', 'head_x', 'head_z'))
    optimizer.zero_grad(set_to_none=False)
    objective.backward()
    unclipped = float(torch.nn.utils.clip_grad_norm_(list(state.values()), 5., foreach=False))
    optimizer.step()
    reference = {key: value.detach() for key, value in state.items()}
    measured = actual['snapshots'][1]
    differences = {key: float((measured[key]-reference[key]).abs().max()) for key in measured}
    first_moment_finite = all(torch.isfinite(optimizer.state[value]['exp_avg']).all() and
                             torch.isfinite(optimizer.state[value]['exp_avg_sq']).all() for value in state.values())
    logits_error = float((network.predict(measured, job['xpost'])-
                          network.predict(reference, job['xpost'])).abs().max())
    c.require(max(differences.values()) <= 5e-7 and logits_error <= 1e-5 and first_moment_finite,
              'independent native Adam first-update replay')
    return dict(passed=True, synthetic_only=True, runtime=runtime, reference='torch.optim.Adam foreach=False',
                parameters_max_abs=max(differences.values()), per_parameter_errors=differences,
                logits_max_abs=logits_error, parameter_limit=5e-7, logits_limit=1e-5,
                gradient_norm_before_clip=unclipped, bias_regularized=False,
                real_numeric_reads=0, real_models_fitted=0)


if __name__ == '__main__':
    print(run())
