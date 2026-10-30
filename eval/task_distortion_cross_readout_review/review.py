"""Read-only, independent TD1 C replay from sealed predictions and score metadata.

Does not import experiment code, load models/features, fit anything, or read H-pre.
All generated review evidence goes to a separate review namespace.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'outputs/task-distortion-cross-readout-20261020/run-01'
OLD = ROOT / 'outputs/context-conditional-channel-20261019/run-01'
DEST = ROOT / 'outputs/task-distortion-cross-readout-review-20261020/run-01'
PROTOS = ['shadowsocks', 'vless', 'trojan', 'vmess']
GROUPS = {'G0': [2, 4], 'G1': [0, 3], 'G2': [1, 5]}
LABELS = ['bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback']
SEEDS = [20261020, 20261021, 20261022]
NAMES = ['LR-' + m for m in ['S', 'Raw', 'P', 'G']] + [
    f'N-{m}-s{s}' for m in ['S', 'Raw', 'P', 'G'] for s in SEEDS]
READS = {}


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def read_table(path):
    assert path.is_relative_to(RUN) or path == OLD / 'scores/bootstrap-content-weights.parquet'
    READS[path.relative_to(ROOT).as_posix()] = sha(path)
    return pd.read_parquet(path)


def output_json(name, obj):
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2,
                                      allow_nan=False) + '\n', encoding='utf-8')


def class_f1(cm):
    tp = np.diagonal(cm, axis1=-2, axis2=-1)
    fp = cm.sum(axis=-2) - tp
    fn = cm.sum(axis=-1) - tp
    den = 2 * tp + fp + fn
    return np.divide(2 * tp, den, out=np.zeros_like(tp, dtype=float), where=den != 0)


def u_stat(cm):
    """CM axes: batch, protocol, group, endpoint, true, predicted."""
    cls = class_f1(cm)
    selector = np.zeros((3, 6))
    for group_index, labels in enumerate(GROUPS.values()):
        selector[group_index, labels] = 0.5
    return np.einsum('bpgek, gk -> be', cls, selector, optimize=True) / 12.0


def contrasts(v):
    idx = {name: j for j, name in enumerate(NAMES)}
    def n(material):
        return v[..., [idx[f'N-{material}-s{s}'] for s in SEEDS]].mean(axis=-1)
    def lr(material):
        return v[..., idx['LR-' + material]]
    return np.stack([n('P') - n('S'), n('P') - n('Raw'), n('P') - n('G'),
                     n('P') - lr('P'), (n('P') - n('S')) - (lr('P') - lr('S'))], axis=-1)


def main():
    report = ROOT / 'docs/task-distortion-cross-readout/complete-report.md'
    old_report_sha = sha(report)
    prediction = read_table(RUN / 'C/predictions/visits.parquet')
    score = read_table(RUN / 'C/scores/scored-visits.parquet')
    assert len(prediction) == len(score) == 23040
    assert not {'truth', 'label_id', 'content_id', 'is_U'}.intersection(prediction)
    keys = ['role_id', 'endpoint', 'visit_id']
    prediction = prediction.sort_values(keys).reset_index(drop=True)
    score = score.sort_values(keys).reset_index(drop=True)
    pd.testing.assert_frame_equal(prediction, score[prediction.columns])
    assert not prediction.duplicated(keys).any()
    assert score.role_id.nunique() == 60 and score.visit_id.nunique() == 480
    assert score.truth.to_list() == score.label_id.map(dict(zip(LABELS, range(6)))).to_list()
    assert (score.protocol == score.target).all()
    assert score.is_U.to_list() == [y in GROUPS[g] for y, g in zip(score.truth, score.group)]
    logits = score[[f'logit{j}' for j in range(6)]].to_numpy()
    centered = logits - logits.max(axis=1, keepdims=True)
    logp = centered - np.log(np.exp(centered).sum(axis=1, keepdims=True))
    prob = np.exp(logp)
    truth = score.truth.to_numpy(int)
    ce = -logp[np.arange(len(truth)), truth]
    br = ((prob - np.eye(6)[truth]) ** 2).sum(axis=1)
    correct = logits.argmax(axis=1) == truth
    assert (correct == score.correct).all()
    assert (logits.argmax(axis=1) == score.prediction).all()
    logp_error = float(np.max(np.abs(logp - score[[f'logp{j}' for j in range(6)]].to_numpy())))
    prob_error = float(np.max(np.abs(prob - score[[f'p{j}' for j in range(6)]].to_numpy())))
    ce_error = float(np.max(np.abs(ce - score.CE.to_numpy())))
    br_error = float(np.max(np.abs(br - score.Brier.to_numpy())))
    assert max(logp_error, prob_error, ce_error, br_error) < 1e-12
    contents = sorted(score.content_id.unique())
    weights = read_table(OLD / 'scores/bootstrap-content-weights.parquet')
    assert list(weights) == contents and weights.shape == (10000, 30)
    cube = np.zeros((4, 3, 16, 30, 6, 6), dtype=float)
    index = [score.target.map(dict(zip(PROTOS, range(4)))).to_numpy(int),
             score.group.map(dict(zip(GROUPS, range(3)))).to_numpy(int),
             score.endpoint.map(dict(zip(NAMES, range(16)))).to_numpy(int),
             score.content_id.map(dict(zip(contents, range(30)))).to_numpy(int),
             truth, score.prediction.to_numpy(int)]
    np.add.at(cube, tuple(index), 1)
    assert (cube.sum(axis=(-1, -2)) == 4).all()
    point = u_stat(cube.sum(axis=3)[None])[0]
    rows = []
    for (target, group, endpoint), a in score.groupby(['target', 'group', 'endpoint']):
        cm = np.zeros((6, 6), float)
        np.add.at(cm, (a.truth.to_numpy(int), a.prediction.to_numpy(int)), 1)
        fs = class_f1(cm)
        meta = a.iloc[0]
        row = dict(target=target, group=group, endpoint=endpoint, material=meta.material,
                   family=meta.family, seed=int(meta.seed), F1_U=float(fs[GROUPS[group]].mean()),
                   F1_C=float(fs[[j for j in range(6) if j not in GROUPS[group]]].mean()),
                   F1_all=float(fs.mean()), CE=float(a.CE.mean()), Brier=float(a.Brier.mean()))
        for flag, suffix in [(True, 'U'), (False, 'C')]:
            sub = a[a.is_U == flag]
            row['CE_' + suffix] = float(sub.CE.mean())
            row['Brier_' + suffix] = float(sub.Brier.mean())
        rows.append(row)
    task = pd.DataFrame(rows)
    metrics = ['F1_U', 'F1_C', 'F1_all', 'CE', 'Brier', 'CE_U', 'Brier_U', 'CE_C', 'Brier_C']
    per_seed = task.groupby(['endpoint', 'material', 'family', 'seed'])[metrics].mean().reset_index()
    means = per_seed.groupby(['material', 'family'])[metrics].mean().reset_index()
    source_means = read_table(RUN / 'C/scores/seed-mean.parquet')
    mean_error = float(np.max(np.abs(means.set_index(['material', 'family'])[metrics].sort_index().to_numpy()
                                   - source_means.set_index(['material', 'family'])[metrics].sort_index().to_numpy())))
    assert mean_error < 1e-12
    point_error = float(np.max(np.abs(point - per_seed.set_index('endpoint').loc[NAMES].F1_U.to_numpy())))
    replayed = []
    w = weights.to_numpy(float)
    for start in range(0, 10000, 250):
        # Independent scoring expression; frozen draws are shared across deployments and arms.
        cms = np.tensordot(w[start:start+250], cube, axes=(1, 3))
        replayed.append(u_stat(cms))
    boot = np.concatenate(replayed)
    original_boot = read_table(RUN / 'C/scores/bootstrap-endpoints.parquet')
    bootstrap_error = float(np.max(np.abs(boot - original_boot[NAMES].to_numpy())))
    assert bootstrap_error < 1e-12
    cb, cp = contrasts(boot), contrasts(point)
    primary = json.loads((RUN / 'C/scores/primary.json').read_text(encoding='utf-8'))
    records = []
    for j, old in enumerate(primary['comparisons']):
        low, high = np.quantile(cb[:, j], [0.005, 0.995])
        assert max(abs(cp[j]-old['point']), abs(low-old['lower']), abs(high-old['upper'])) < 1e-12
        records.append(dict(comparison=old['comparison'], point=float(cp[j]), lower=float(low),
                            upper=float(high), positive=bool(low > 0)))
    flip = read_table(RUN / 'C/scores/error-flips.parquet')
    independent_flips = []
    for seed in SEEDS:
        a = score[(score.material == 'P') & (score.family == 'N') & (score.seed == seed)]
        for material, family, s in [('S','N',seed), ('Raw','N',seed), ('G','N',seed), ('P','LR',-1), ('S','LR',-1)]:
            ref = ('LR-' + material) if family == 'LR' else f'N-{material}-s{s}'
            b = score[score.endpoint == ref]
            m = a.merge(b, on=['role_id', 'visit_id'], suffixes=('_a', '_b'), validate='one_to_one')
            old = flip[(flip.seed == seed) & (flip.reference == ref)].set_index(['role_id', 'visit_id'])
            for flag, suffix in [(True, 'U'), (False, 'C')]:
                sub = m[m.is_U_a == flag]
                repaired = sub.correct_a & ~sub.correct_b
                added = ~sub.correct_a & sub.correct_b
                existing = old.loc[pd.MultiIndex.from_frame(sub[['role_id','visit_id']])]
                assert (existing.repaired.to_numpy() == repaired.to_numpy()).all()
                assert (existing.added_error.to_numpy() == added.to_numpy()).all()
                independent_flips.append(dict(seed=seed, reference=ref, subset=suffix,
                                              repaired=int(repaired.sum()), added_error=int(added.sum()),
                                              net_repaired=int(repaired.sum()-added.sum())))
    DEST.mkdir(parents=True, exist_ok=True)
    means.to_parquet(DEST / 'C-overall-independent.parquet', index=False)
    per_seed.to_parquet(DEST / 'C-seeds-independent.parquet', index=False)
    task.groupby(['target','material','family'])[metrics].mean().reset_index().to_parquet(
        DEST / 'C-deployments-independent.parquet', index=False)
    pd.DataFrame(independent_flips).to_parquet(DEST / 'C-error-flips-independent.parquet', index=False)
    training_rows = []
    for path in sorted((RUN / 'C/models').rglob('*.json')):
        meta = json.loads(path.read_text(encoding='utf-8'))
        if 'trace' not in meta:
            continue
        first, last = meta['trace'][0], meta['trace'][-1]
        training_rows.append(dict(material=path.parent.name, seed=meta['seed'],
                                  steps=meta['steps'], accepted=meta['accepted'],
                                  CE_initial=first['CE'], CE_final=last['CE'],
                                  objective_initial=first['objective'], objective_final=last['objective'],
                                  final_gradient_norm=last['original_gradient_norm'],
                                  initial_V_norm=first['parameter_norms']['V'],
                                  final_V_norm=last['parameter_norms']['V'],
                                  maximum_parameter_change=meta['maximum_parameter_change']))
    training = pd.DataFrame(training_rows)
    assert len(training) == 720 and training.accepted.all() and training.steps.eq(2000).all()
    training.to_parquet(DEST / 'C-training-traces-summary.parquet', index=False)
    train_summary = []
    for material, a in training.groupby('material'):
        train_summary.append(dict(material=material, models=len(a),
                                  mean_initial_CE=float(a.CE_initial.mean()),
                                  mean_final_CE=float(a.CE_final.mean()),
                                  CE_decreased_models=int((a.CE_final < a.CE_initial).sum()),
                                  objective_decreased_models=int((a.objective_final < a.objective_initial).sum()),
                                  median_final_V_norm=float(a.final_V_norm.median()),
                                  median_final_gradient_norm=float(a.final_gradient_norm.median())))
    overconfidence = []
    for endpoint, a in score[(score.is_U) & (score.material == 'P')].groupby('endpoint'):
        overconfidence.append(dict(endpoint=endpoint, visits=len(a), errors=int((~a.correct).sum()),
                                   wrong_confidence=float(a.loc[~a.correct, 'confidence'].mean()),
                                   CE_over_5=int((a.CE > 5).sum()), maximum_CE=float(a.CE.max())))
    confusions = []
    for endpoint, a in score[(score.is_U) & (score.material == 'P')].groupby('endpoint'):
        cm = np.zeros((6, 6), int)
        np.add.at(cm, (a.truth.to_numpy(int), a.prediction.to_numpy(int)), 1)
        confusions.append(dict(endpoint=endpoint, rows='truth', columns='prediction',
                               label_order=LABELS, counts=cm.tolist(), unique_U_visits=len(a)))
    output_json('C-additional-descriptive-diagnostics.json', dict(
        training_traces=train_summary, U_overconfidence=overconfidence, U_confusions=confusions,
        warning='Training CE is within each material risk, not comparable as one common training population; '
                'NN is a fixed-2000-step learner, not a claim of a globally optimized nonlinear optimum. '
                'Pooled U confusion is descriptive only; primary F1 still uses deployment/mask-equal statistics.'))
    assert sha(report) == old_report_sha
    output_json('C-independent-replay.json', dict(
        passed=True, source_run=RUN.relative_to(ROOT).as_posix(), independent_contents=30,
        unique_visits=480, logical_prediction_rows=23040, roles=60, endpoints=16, bootstrap_draws=10000,
        max_log_probability_error=logp_error, max_probability_error=prob_error,
        max_CE_error=ce_error, max_Brier_error=br_error, max_point_error=point_error,
        max_overall_metric_error=mean_error, max_bootstrap_endpoint_error=bootstrap_error,
        comparisons=records, original_report_sha256=old_report_sha,
        original_report_unchanged=True, models_fitted=0, model_or_feature_packages_opened=0,
        H_pre_reads=0, target_U_training_numeric_reads=0, inputs=READS,
        limitations=['Uses labels attached to already sealed and scored predictions after experiment completion.',
                     'Replays fixed-model content bootstrap; does not refit or estimate selection/retraining uncertainty.',
                     'Functional and artifact verification is not independent OS-level file-access isolation.']))
    print(json.dumps(dict(passed=True, max_bootstrap_endpoint_error=bootstrap_error,
                          comparisons=records), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
