"""H1 artificial statistics and global-count barriers; no real readers.

This module can only manufacture its own arrays. It never accepts an H path,
opens a payload, fits a model or enables an actual evaluation capability.
"""
from __future__ import annotations

import time
import numpy as np

ARMS = ('S-LR', 'S-LOCAL', 'P0-LR', 'P0-LOCAL', 'PW-LR', 'PW-LOCAL', 'GW-LR', 'GW-LOCAL')
SEEDS = (2026110101, 2026110102, 2026110103)
MASKS = ((2, 4), (0, 3), (1, 5))
BOOTSTRAP_SEED = 2026103101
TAIL = .05/(2*6)


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1-H1 synthetic engineering: '+str(message))


def synthetic_frame():
    """34560 artificial rows, underlying 30 contents and 480 visit tokens."""
    rows = []
    for seed in range(3):
        for arm in range(8):
            actual_seed = seed if arm % 2 else 0  # Exact LR metric-seed aliases.
            for fold in range(5):
                for deployment in range(4):
                    for mask in range(3):
                        role = fold*12+deployment*3+mask
                        for truth in range(6):
                            content = truth*5+fold
                            for rep in range(4):
                                code = 17*content+13*rep+7*deployment+3*mask+5*actual_seed+11*arm
                                pred = truth if code % 19 < 13+arm % 3 else (truth+1+(arm+actual_seed+rep) % 5) % 6
                                rows.append((seed, arm, deployment, mask, content, truth, pred,
                                             role, (deployment*30+content)*4+rep))
    array = np.asarray(rows, dtype=np.int64)
    return dict(zip(('seed_index', 'arm_index', 'deployment', 'mask', 'content',
                     'true_class', 'prediction', 'role', 'visit'), array.T))


def count_cube(frame):
    shape = (3, 8, 4, 3, 30, 6, 6)
    cube = np.zeros(shape, dtype=np.float64)
    index = tuple(frame[k] for k in ('seed_index', 'arm_index', 'deployment', 'mask', 'content', 'true_class', 'prediction'))
    np.add.at(cube, index, 1.)
    independent = np.bincount(np.ravel_multi_index(index, shape), minlength=int(np.prod(shape))).reshape(shape)
    require(np.array_equal(cube, independent) and cube.sum() == 34560, 'independent seed-axis content-CM cube')
    return cube


def multiplicities(draws=128):
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    result = np.zeros((draws, 30), dtype=np.float64)
    for business in range(6):
        ids = np.arange(5*business, 5*business+5)
        selected = rng.choice(ids, size=(draws, 5), replace=True)
        np.add.at(result, (np.repeat(np.arange(draws), 5), selected.ravel()), 1.)
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    alternate = np.zeros_like(result)
    for business in range(6):
        ids = list(range(5*business, 5*business+5))
        selected = rng.choice(ids, size=(draws, 5), replace=True)
        for value in ids:
            alternate[:, value] = (selected == value).sum(1)
    require(np.array_equal(result, alternate) and np.all(result.sum(1) == 30.),
            'MUR PCG64 business-stratified content multiplicities exact')
    return result


def f1_numpy(cm):
    diagonal = np.diagonal(cm, axis1=-2, axis2=-1)
    denominator = cm.sum(-1)+cm.sum(-2)
    return np.divide(2*diagonal, denominator, out=np.zeros_like(diagonal, dtype=np.float64), where=denominator > 0)


def numpy_points(cube, weights):
    cm = np.tensordot(weights, cube, axes=(1, 4))  # draw,seed,arm,dep,mask,true,pred
    values = f1_numpy(cm)
    # Each seed gets its complete nonlinear F1 before averaging metric seeds.
    per_mask = [np.take(values[:, :, :, :, mask, :], ids, axis=-1).mean(-1).mean(-1)
                for mask, ids in enumerate(MASKS)]
    per_seed = np.stack(per_mask, axis=-1).mean(-1)
    return per_seed.mean(1)


def cuda_points(cube, weights, guard=None, chunk=32):
    import torch
    require(torch.cuda.is_available(), 'CUDA64 main synthetic bootstrap')
    tensor = torch.as_tensor(cube, device='cuda', dtype=torch.float64)
    output = []
    for start in range(0, len(weights), chunk):
        if guard is not None:
            guard()
        mass = torch.as_tensor(weights[start:start+chunk], device='cuda', dtype=torch.float64)
        cm = torch.einsum('bc,sadmcij->bsadmij', mass, tensor)
        denominator = cm.sum(-1)+cm.sum(-2)
        safe = torch.where(denominator > 0, denominator, torch.ones_like(denominator))
        values = torch.where(denominator > 0, 2*cm.diagonal(dim1=-2, dim2=-1)/safe,
                             torch.zeros_like(denominator))
        per_mask = [values[:, :, :, :, mask, :].index_select(-1, torch.tensor(ids, device='cuda'))
                    .mean(-1).mean(-1) for mask, ids in enumerate(MASKS)]
        output.append(torch.stack(per_mask, -1).mean(-1).mean(1).cpu().numpy())
    return np.concatenate(output)


def contrast_matrix():
    return np.asarray([[0, 0, 0, 0, -1, 1, 0, 0],
                       [0, 0, 0, -1, 0, 1, 0, 0],
                       [0, -1, 0, 0, 0, 1, 0, 0],
                       [0, 0, 0, 0, 0, 1, 0, -1],
                       [0, 0, -1, 0, 0, 1, 0, 0],
                       [0, 0, 1, -1, -1, 1, 0, 0]], dtype=np.float64)


class ArtificialBarriers:
    """Only count/schema canaries, not an H payload authorization interface."""
    def __init__(self):
        self.models = False
        self.predictions = False

    def seal_models(self, keys):
        expected = {(role, arm, seed) for role in range(60) for arm in range(8) for seed in range(3)}
        require(len(keys) == len(set(keys)) == 1440 and set(keys) == expected, 'all1440 logical model aliases')
        self.models = True

    def allow(self, kind):
        require(kind in ('post', 'label'), 'pre and U training always prohibited')
        require(self.models, 'H post locked before every logical model is sealed')
        if kind == 'label':
            require(self.predictions, 'H labels locked before every prediction is sealed')

    def seal_predictions(self, frame):
        self.allow('post')
        require(not {'content', 'true_class', 'label', 'is_U'} & set(frame), 'label-free prediction seal')
        require(len(frame['role']) == 34560, 'all34560 logical predictions')
        encoded = (frame['seed_index']*8+frame['arm_index'])*60+frame['role']
        require(np.array_equal(np.bincount(encoded, minlength=1440), np.full(1440, 24)),
                'each logical endpoint covers all24 visits')
        self.predictions = True


def run(guard=None):
    """128 generated draws only; never load real H, fit, infer or score it."""
    started = time.perf_counter()
    if guard is not None:
        guard()
    frame = synthetic_frame()
    require(len(frame['role']) == 34560 and len(np.unique(frame['visit'])) == 480
            and len(np.unique(frame['content'])) == 30, 'synthetic logical/physical denominator')
    cube = count_cube(frame)
    weights = multiplicities(128)
    gpu = cuda_points(cube, weights, guard)
    cpu = numpy_points(cube, weights)
    error = float(np.abs(gpu-cpu).max())
    require(error <= 1e-12, 'all128 seed-averaged bootstrap F1 CPU/CUDA agreement')
    matrix = contrast_matrix()
    differences_gpu, differences_cpu = gpu @ matrix.T, cpu @ matrix.T
    cpu_intervals = np.quantile(differences_cpu, [TAIL, 1-TAIL], axis=0)
    import torch
    gpu_intervals = torch.quantile(torch.as_tensor(differences_gpu, device='cuda', dtype=torch.float64),
        torch.tensor([TAIL, 1-TAIL], device='cuda', dtype=torch.float64), dim=0).cpu().numpy()
    interval_error = float(np.abs(cpu_intervals-gpu_intervals).max())
    require(interval_error <= 1e-12, 'all six Bonferroni family endpoints replay')
    # A six-class C->U false positive must reduce U precision and F1.
    cm = np.eye(6, dtype=np.float64)*4
    cm[0, 2] += 8.
    full_u = float(f1_numpy(cm)[list(MASKS[0])].mean())
    truncated = cm.copy(); truncated[[0, 1, 3, 5]] = 0.
    wrong_u = float(f1_numpy(truncated)[list(MASKS[0])].mean())
    require(full_u < wrong_u and abs(full_u-.75) <= 1e-12,
            'discarding C rows incorrectly removes C->U false positives')
    # A separate artificial example makes seed pooling visibly wrong.
    seed_cm = np.zeros((3, 6, 6)); seed_cm[:, 0, 0] = 1.; seed_cm[1, 1, 0] = 8.
    proper = float(f1_numpy(seed_cm)[:, 0].mean())
    pooled = float(f1_numpy(seed_cm.sum(0))[0])
    require(abs(proper-pooled) > .1, 'seed F1 average differs from pooled-seed F1')
    barriers = ArtificialBarriers(); rejected = []
    def reject(name, fn):
        try:
            fn()
        except RuntimeError:
            rejected.append(name)
        else:
            raise AssertionError(name+' unexpectedly passed')
    reject('H-post-before-models', lambda: barriers.allow('post'))
    reject('H-label-before-models', lambda: barriers.allow('label'))
    reject('H-pre-always-prohibited', lambda: barriers.allow('pre'))
    keys = [(role, arm, seed) for role in range(60) for arm in range(8) for seed in range(3)]
    reject('incomplete-model-registry', lambda: barriers.seal_models(keys[:-1]))
    barriers.seal_models(keys)
    reject('H-label-before-predictions', lambda: barriers.allow('label'))
    clean = {key: frame[key] for key in ('role', 'arm_index', 'seed_index', 'visit', 'prediction')}
    reject('incomplete-predictions', lambda: barriers.seal_predictions({k: v[:-1] for k, v in clean.items()}))
    reject('labels-in-prediction-schema', lambda: barriers.seal_predictions(dict(clean, true_class=frame['true_class'])))
    barriers.seal_predictions(clean); barriers.allow('label')
    if guard is not None:
        guard()
    return dict(passed=True, synthetic_only=True, draws=128, bootstrap_seed=BOOTSTRAP_SEED,
        logical_model_aliases=1440, logical_prediction_rows=34560, independent_contents=30,
        artificial_distinct_visits=480, cube_shape=list(cube.shape), cube_exact=True,
        shared_multiplicities_exact=True, all_draw_numpy_CUDA_F1_max_error=error,
        all_six_family_interval_max_error=interval_error, family_comparisons=6,
        family_error_rate=.05, individual_coverage=1-.05/6, tail=TAIL,
        seed_mean_before_pooling=dict(proper=proper, wrong_pooled=pooled),
        C_to_U_false_positive=dict(full_six_F1_U=full_u, incorrect_true_U_only=wrong_u),
        barrier_canaries=rejected, H_payload_reads=0, real_labels_read=0,
        real_predictions=0, new_model_fits=0, seconds=time.perf_counter()-started)


if __name__ == '__main__':
    import os
    os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
    import pandas, pyarrow
    import json
    print(json.dumps(run(), ensure_ascii=False, indent=2))
