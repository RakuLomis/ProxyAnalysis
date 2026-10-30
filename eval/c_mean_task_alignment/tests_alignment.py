"""Synthetic CMA1 tests; no real package, model, training, or query reads."""
from common import *
import align
import task_response
from unittest.mock import patch


def run_tests():
    start = time.perf_counter()
    q = task_response.basis()
    eye = torch.eye(5, device=device(), dtype=torch.float64)
    projector = torch.eye(6, device=device(), dtype=torch.float64)-torch.ones(
        (6, 6), device=device(), dtype=torch.float64)/6.
    errors = {'basis_orthogonal': float((q.T@q-eye).abs().max()),
              'basis_class_projector': float((q@q.T-projector).abs().max())}
    generator = torch.Generator(device=device()).manual_seed(20261020)
    draw = torch.randn((4, 8, 6), generator=generator, device=device(), dtype=torch.float64)
    truth = torch.randn((4, 6), generator=generator, device=device(), dtype=torch.float64)
    predicted = (draw@q).mean(1)
    target = truth@q
    pair = (predicted-target).square().sum(1).mean()/5.
    shifted = ((draw+17.)@q).mean(1)
    errors['common_logit_shift'] = float((shifted-predicted).abs().max())
    group_full = ((predicted[:, None]-target[None]).square().sum(2)/5.).mean()
    center = target.mean(0)
    group_opt = (predicted-center).square().sum(1).mean()/5.
    constant = (target-center).square().sum(1).mean()/5.
    errors['anonymous_product_equivalence'] = float((group_full-group_opt-constant).abs())
    order = torch.tensor([2, 0, 3, 1], device=device())
    permuted = ((predicted[:, None]-target[order][None]).square().sum(2)/5.).mean()
    errors['anonymous_post_permutation'] = float((permuted-group_full).abs())
    wrong_pair = (predicted-target[order]).square().sum(1).mean()/5.
    require(abs(float(wrong_pair-pair)) > 1e-6, 'Synthetic paired identity was ineffective')
    pool_wrong = (predicted.mean(0)-center).square().sum()/5.
    require(abs(float(group_opt-pool_wrong)) > 1e-6,
            'Synthetic test cannot detect premature pre-repeat averaging')
    # The shrinkage uses dimension 12, not sample count, draw count, or 5.
    delta = tensor([.125]*12)
    errors['rho_one_shrinkage'] = abs(float(delta.square().sum()/12.)-.015625)
    blocks = [torch.randn((4, 5), generator=generator, device=device(), dtype=torch.float64)
              for _ in range(3)]
    expanded = sum(float(v.square().sum(1).mean()/5.) for v in blocks)
    expanded += sum(float(2*(blocks[i]*blocks[j]).sum(1).mean()/5.)
                    for i, j in [(0, 1), (0, 2), (1, 2)])
    errors['joint_block_cross_terms'] = abs(expanded-float(sum(blocks).square().sum(1).mean()/5.))

    target_delta = np.array([.07, -.08, .02, 0., .05, -.04, .03, -.06, .08, 0., .02, -.01])
    calls = []

    def evaluate(d):
        calls.append(tuple(d))
        return dict(objective=float(np.square(np.asarray(d)-target_delta).sum()),
                    mean_response_mse=0., shrinkage=0., elapsed_seconds=0.)

    full = align.coordinate_search(evaluate)
    require(len(calls) <= 97 and len(full['decisions']) == 48,
            'CMA1 synthetic search exceeded fixed budget')
    require(len(calls) == len(set(calls)), 'CMA1 cached candidate was evaluated twice')
    require(full['cache'][align._key(full['current'])]['objective'] <=
            full['cache'][align._key([0.]*12)]['objective'],
            'CMA1 synthetic search increased objective')
    # Interrupt at a fixed accepted coordinate cursor, persist a deep copy, and
    # verify exact trajectory/cache reuse on resume.  This is not real fitting.
    class SyntheticStop(Exception):
        pass

    interrupted = {}
    partial_calls = []

    def partial_evaluate(d):
        partial_calls.append(tuple(d))
        return dict(objective=float(np.square(np.asarray(d)-target_delta).sum()),
                    elapsed_seconds=0.)

    def stop(state):
        if state['next_coordinate'] == 7:
            interrupted['state'] = json.loads(json.dumps(state))
            raise SyntheticStop()

    try:
        align.coordinate_search(partial_evaluate, checkpoint=stop)
    except SyntheticStop:
        pass
    resumed = align.coordinate_search(partial_evaluate, interrupted['state'])
    require(resumed['current'] == full['current'] and resumed['decisions'] == full['decisions'],
            'CMA1 synthetic resume changed trajectory')
    require(len(partial_calls) == len(set(partial_calls)) == len(calls),
            'CMA1 synthetic resume added candidate evaluations')
    batch_calls = []
    def batched(ds):
        batch_calls.append(len(ds))
        return [dict(objective=float(np.square(np.asarray(d)-target_delta).sum()),
                     elapsed_seconds=0.) for d in ds]
    batch_state = align.coordinate_search(
        lambda d: dict(objective=float(np.square(np.asarray(d)-target_delta).sum()),
                       elapsed_seconds=0.), evaluate_many=batched)
    require(batch_state['current'] == full['current'] and
            batch_state['decisions'] == full['decisions'] and
            len(batch_state['cache']) == len(full['cache']),
            'CMA1 synthetic candidate batching changed trajectory')
    require(align._rejectable(RuntimeError('Exp/count overflow; no clipping or retry'), [.1]*12),
            'Known nonzero overflow not classified')
    require(not align._rejectable(RuntimeError('Exp/count overflow; no clipping or retry'), [0.]*12),
            'Zero overflow incorrectly classified as fallback')
    require(not align._rejectable(RuntimeError('hash mismatch'), [.1]*12),
            'Integrity error incorrectly classified as fallback')
    # Exercise both objective implementations on entirely synthetic features.
    # The temporary functions below do not invoke a decoder or open a package;
    # real codec/bucket equality is separately checked by the kernel P1 suite.
    model = dict(mu=torch.randn(167, generator=generator, device=device(), dtype=torch.float64),
                 scale=1+torch.rand(167, generator=generator, device=device(), dtype=torch.float64),
                 weight=.05*torch.randn((6, 167), generator=generator, device=device(), dtype=torch.float64),
                 bias=torch.randn(6, generator=generator, device=device(), dtype=torch.float64))
    real = torch.randn((4, 167), generator=generator, device=device(), dtype=torch.float64)
    synthetic_clouds = []
    for i in range(4):
        synthetic_clouds.append(dict(content_token='synthetic-content', local_visit='synthetic-'+str(i),
            features0=torch.randn((8, 167), generator=generator, device=device(), dtype=torch.float64),
            direction=.1*torch.randn((12, 167), generator=generator, device=device(), dtype=torch.float64)))

    def fake_single(cloud, delta):
        return cloud['features0']+(delta@cloud['direction'])[None]

    def fake_many(clouds, deltas):
        output = torch.stack([cloud['features0'][None]+(deltas@cloud['direction'])[:, None]
                              for cloud in clouds], 1)
        audits = []
        for i, d in enumerate(deltas):
            if float(d[0]) > .2:
                output[i] = float('nan')
                audits.append(dict(feasible=False, reason='Exp/count overflow; no clipping or retry'))
            else:
                audits.append(dict(feasible=True, decoder=dict(connections=32)))
        return output, audits

    ds = tensor([[.015625]*12, [-.03125]*12])
    objective_checks = {}
    with patch('latent_cloud.summarize_clouds', fake_many), patch('latent_cloud.summarize', fake_single):
        for mode in ('paired', 'group'):
            true_scores = task_response.scores(model, real, q)
            targets = true_scores if mode == 'paired' else true_scores.mean(0).expand(4, 5)
            constant = (0. if mode == 'paired' else
                        float((true_scores-true_scores.mean(0)).square().sum(1).mean()/5.))
            response = dict(teacher=dict(model=model), clouds=synthetic_clouds, q=q,
                targets=targets, raw_targets=real if mode == 'paired' else real.mean(0).expand(4, 167),
                weights=tensor([.25]*4), real_raw=real,
                real_keys=[('synthetic-content', 'synthetic-'+str(i)) for i in range(4)],
                mode=mode, group_constant=constant)
            batch = task_response.objective_many(response, ds)
            for i, d in enumerate(ds):
                single = task_response.objective(response, d)
                cpu = task_response.independent_replay(response, d)
                objective_checks[mode+'_batch_'+str(i)] = abs(batch[i]['objective']-single['objective'])
                objective_checks[mode+'_cpu_'+str(i)] = abs(batch[i]['objective']-cpu['objective'])
                objective_checks[mode+'_constant_'+str(i)] = abs(constant-cpu['group_constant'])
            reject = task_response.objective_many(response, tensor([[.25]+[0.]*11, [0.]*12]))
            require(reject[0]['valid'] is False and reject[0]['objective'] is None and
                    np.isfinite(reject[1]['objective']),
                    'CMA1 candidate batch incorrectly rejects the feasible companion')
    require(all(v < 1e-10 for v in objective_checks.values()),
            'CMA1 synthetic objective batch/CPU arithmetic mismatch')
    require(all(v <= 1e-12 for v in errors.values()), 'CMA1 synthetic algebra failed')
    return dict(passed=True, algebra_checks=errors, search_evaluations=len(calls),
        registered_max_evaluations=97, decision_slots=48, resume_exact=True,
        candidate_batch_exact=True, candidate_batch_sizes=batch_calls,
        synthetic_objective_checks=objective_checks, partial_batch_rejection=True,
        paired_vs_permuted_difference=float(wrong_pair-pair),
        group_vs_premature_pre_average_difference=float(group_opt-pool_wrong),
        elapsed_seconds=time.perf_counter()-start, real_data_reads=0,
        new_real_model_fits=0, actual_H_reads=0, actual_U_training_reads=0)
