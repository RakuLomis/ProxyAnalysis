"""Read-only GBD1 postflight mechanism diagnostics after main completion.

This independent entry point does not modify the frozen experiment source,
models, predictions, statistics or completion receipt.  It consumes sealed
training bundles, fitted states and *already scored* saved score columns.
No raw H package, H-pre, target-U training table, generator or optimizer is
opened.  New files are confined to OUT/postaudit and one new diagnostics MD.
"""
from pathlib import Path
import sys
import time as _time

_STARTED = _time.perf_counter()
_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_ROOT/'eval/geometry_bias_direction'))
from common import *


POST = OUT/'postaudit'
REPORT = DOC/'mechanism-diagnostics.md'
PAIRS = [(a, b) for a in range(6) for b in range(a+1, 6)]
ANGLE_ZERO_NORM = 1e-12
SOURCE_FILES = {}


def source(path):
    path = Path(path)
    SOURCE_FILES[rel(path)] = sha(path)
    return path


def _charge_startup():
    elapsed = _time.perf_counter()-_STARTED
    path = OUT/'cost-ledger.json'
    ledger = read(path)
    ledger['activity_seconds'] += elapsed
    ledger['stages'].append(dict(stage='GBD1_postaudit_startup', status='complete',
                                mode='full', seconds=elapsed, unix=time.time()))
    write(path, ledger)


def _load_role(r):
    for marker in [OUT/'materials'/r['id']/'complete.json',
                   OUT/'models'/r['id']/'complete.json']:
        sealed(source(marker))
    bp = OUT/'materials'/r['id']/'bundle.pt'
    sp = OUT/'models'/r['id']/'states.pt'
    for path in [bp, bp.with_suffix('.json'), sp, sp.with_suffix('.json')]:
        source(path)
    return artifact(bp), artifact(sp)


def _scalar(value):
    if value is None:
        return None
    return float(value)


def _row_identity(r, arm):
    return dict(role_id=r['id'], target=r['target'], group=r['group'], arm=arm)


def _margin_rows(r, arm, before, after, beta):
    """All 15 class-pair identities for every saved prediction row."""
    keys = ['visit_id']
    scorecols = [f'score{j}' for j in range(6)]
    merged = before[keys+scorecols].merge(after[keys+scorecols], on=keys,
            suffixes=('_F', '_changed'), validate='one_to_one')
    require(len(merged) == 24, 'Postaudit 24 saved score rows per endpoint')
    base = merged[[c+'_F' for c in scorecols]].to_numpy(float)
    changed = merged[[c+'_changed' for c in scorecols]].to_numpy(float)
    expected = np.asarray([beta[a]-beta[b] for a, b in PAIRS])
    observed = np.stack([(changed[:, a]-changed[:, b])-(base[:, a]-base[:, b])
                         for a, b in PAIRS], axis=1)
    error = np.abs(observed-expected[None])
    scale = max(1., float(np.abs(base).max()), float(np.abs(changed).max()))
    require(float(error.max()) <= 1e-10*scale, 'Postaudit exact B5 pair margin identity')
    return [dict(_row_identity(r, arm), visit_id=str(visit),
                 class_pairs=[a*6+b for a, b in PAIRS],
                 expected_pair_margin_shift=expected.tolist(),
                 observed_pair_margin_shift=observed[i].tolist(),
                 pair_absolute_errors=error[i].tolist(),
                 maximum_absolute_error=float(error[i].max()), score_scale=scale)
            for i, visit in enumerate(merged.visit_id)]


def _b1_saved_scores(r, scored, state):
    arm = 'P-ONE-M-B1'
    f = scored[scored.arm == 'P-ONE-M-F']
    changed = scored[scored.arm == arm]
    cols = [f'score{i}' for i in range(6)]
    joined = f[['visit_id']+cols].merge(changed[['visit_id']+cols], on='visit_id',
                 suffixes=('_F', '_B1'), validate='one_to_one')
    require(len(joined) == 24, 'Postaudit B1 saved score coverage')
    base = joined[[c+'_F' for c in cols]].to_numpy(float)
    modified = joined[[c+'_B1' for c in cols]].to_numpy(float)
    U = sorted(map(int, r['missing']))
    C = sorted(set(range(6))-set(U))
    group_shift = float(state['group_shift'])
    cpairs = [(a, b) for a in C for b in C if a < b]
    upairs = [(a, b) for a in U for b in U if a < b]
    cross = [(u, c) for u in U for c in C]
    results = []
    for i, visit in enumerate(joined.visit_id):
        cmargin = np.asarray([(modified[i, a]-modified[i, b])
                              -(base[i, a]-base[i, b]) for a, b in cpairs])
        umargin = np.asarray([(modified[i, a]-modified[i, b])
                              -(base[i, a]-base[i, b]) for a, b in upairs])
        cross_margin = np.asarray([(modified[i, a]-modified[i, b])
                                   -(base[i, a]-base[i, b]) for a, b in cross])
        scale = max(1., float(np.abs(base[i]).max()), float(np.abs(modified[i]).max()))
        error = max(float(np.abs(cmargin).max()), float(np.abs(umargin).max()),
                    float(np.abs(cross_margin-group_shift).max()))
        require(error <= 1e-10*scale, 'Postaudit B1 internal/cross margin identity')
        csort = np.array_equal(np.argsort(base[i, C], kind='stable'),
                              np.argsort(modified[i, C], kind='stable'))
        usort = np.array_equal(np.argsort(base[i, U], kind='stable'),
                              np.argsort(modified[i, U], kind='stable'))
        # Any machine-precision tie is retained explicitly, never label-resolved.
        min_internal = min([abs(base[i, a]-base[i, b]) for a, b in cpairs+upairs])
        results.append(dict(_row_identity(r, arm), visit_id=str(visit),
            group_shift=group_shift, C_class_pairs=[a*6+b for a, b in cpairs],
            U_class_pairs=[a*6+b for a, b in upairs],
            U_C_class_pairs=[a*6+b for a, b in cross],
            C_inside_margin_shifts=cmargin.tolist(), U_inside_margin_shifts=umargin.tolist(),
            U_minus_C_margin_shifts=cross_margin.tolist(),
            C_internal_order_exact=bool(csort), U_internal_order_exact=bool(usort),
            minimum_absolute_internal_base_margin=float(min_internal),
            possible_floating_tie=min_internal <= 1e-10*scale,
            maximum_absolute_margin_error=error, score_scale=scale))
    return results


def _angle_rows(r, bundle, states):
    import geometry
    rows = []
    for material in ['P', 'G', 'Post']:
        full = states[material+'-FULL-LR']['weight']
        for metric in ['M', 'E']:
            W0, _ = geometry.one_parameters(bundle['geometry'], material, metric)
            baselines = [('ONE', W0, None)]
            if material == 'P':
                amplitude = float(states['P-ONE-'+metric+'-SB6']['a'])
                baselines.append(('SB6', amplitude*W0, amplitude))
            for label, reference, amplitude in baselines:
                for a, b in PAIRS:
                    fv, rv = full[a]-full[b], reference[a]-reference[b]
                    fn, rn = float(fv.norm()), float(rv.norm())
                    defined = fn > ANGLE_ZERO_NORM and rn > ANGLE_ZERO_NORM
                    if amplitude is not None and amplitude == 0.:
                        defined = False
                    cosine = float((fv@rv)/(fv.norm()*rv.norm())) if defined else None
                    angle = (float(np.degrees(np.arccos(np.clip(cosine, -1., 1.))))
                             if defined else None)
                    rows.append(dict(role_id=r['id'], target=r['target'], group=r['group'],
                        material=material, metric=metric, reference=label,
                        class_a=a, class_b=b, FULL_normal_norm=fn, reference_normal_norm=rn,
                        reference_amplitude=amplitude, angle_defined=defined,
                        angle_degrees=angle, cosine=cosine,
                        zero_norm_diagnostic_threshold=ANGLE_ZERO_NORM,
                        norm_ratio=fn/rn if rn > ANGLE_ZERO_NORM else None,
                        difference_norm=float((fv-rv).norm()),
                        zero_amplitude_direction_not_identifiable=amplitude == 0.))
    return rows


def _table(frame, columns, limit=30):
    part = frame.loc[:, columns].head(limit)
    rows = ['| '+' | '.join(columns)+' |', '| '+' | '.join(['---']*len(columns))+' |']
    for values in part.itertuples(index=False, name=None):
        text = []
        for value in values:
            if value is None or (isinstance(value, float) and not np.isfinite(value)):
                text.append('未定义')
            elif isinstance(value, (float, np.floating)):
                text.append(f'{value:.8g}')
            else:
                text.append(str(value))
        rows.append('| '+' | '.join(text)+' |')
    return '\n'.join(rows)


@torch.no_grad()
def diagnose():
    configure()
    import geometry
    for path in [CODE/'common.py', CODE/'geometry.py', OUT/'manifests/contract.json',
                 OUT/'manifests/seal.json', OUT/'manifests/execution-code-active.json']:
        source(path)
    active_source = read(OUT/'manifests/execution-code-active.json')
    source(ROOT/active_source['path'])
    main_completion = source(OUT/'completion.json')
    completed = read(main_completion)
    require(completed['passed'] and completed['logical_endpoints'] == 1920
            and completed['prediction_rows'] == 46080, 'GBD1 main run not fully complete')
    completion_hash = sha(main_completion)
    frozen_paths = [main_completion, OUT/'models/complete.json', OUT/'predictions/complete.json',
                    OUT/'verification/complete.json', OUT/'reports/complete.json',
                    ROOT/completed['report']]
    originals = {rel(path): sha(source(path)) for path in frozen_paths}
    for marker in [OUT/'models/complete.json', OUT/'predictions/complete.json',
                   OUT/'verification/complete.json', OUT/'reports/complete.json',
                   OUT/'predictions/scoring-input-complete.json']:
        sealed(source(marker))
    scored_path = source(OUT/'predictions/scored-visits.parquet')
    projected = ['role_id', 'arm', 'visit_id']+[f'score{i}' for i in range(6)]
    scored = pd.read_parquet(scored_path, columns=projected)
    audit_read(scored_path, 'sealed-score-only-mechanism-diagnostics', columns=projected,
               rows=len(scored), no_raw_H_package=True)
    require(len(scored) == 46080 and not scored.duplicated(['role_id', 'arm', 'visit_id']).any(),
            'Postaudit complete saved score inventory')
    bias_rows, margins, b1_training, b1_margin, sb_rows, angle_rows, responsibility = [], [], [], [], [], [], []
    for number, r in enumerate(contract()['roles'], 1):
        guard()
        bundle, states = _load_role(r)
        role_scores = scored[scored.role_id == r['id']]
        require(len(role_scores) == 32*24, 'Postaudit saved role score count')
        geom = bundle['geometry']
        for material in ['P', 'G', 'Post']:
            d = bundle['datasets'][material]
            x, y, mass = d['x'], d['y'], d['mass']
            training_class_mass = F.one_hot(y, 6).to(mass.dtype).T@mass
            for level in ['ONE', 'CONTENT']:
                for metric in ['M', 'E']:
                    stem = f'{material}-{level}-{metric}'
                    arm = stem+'-B5'
                    beta = states[arm]['beta']
                    q = geometry.fixed_scores(x, geom, material, level, metric)
                    probabilities = (q-q.mean(1, keepdim=True)+beta).softmax(1)
                    predicted_mass = mass@probabilities
                    unweighted_mass = probabilities.mean(0)
                    residual = predicted_mass-training_class_mass
                    require(float(residual.abs().max()) <= 1e-5,
                            'Postaudit B5 original bias gradient')
                    canonical = geom['canonical'][material][metric]
                    for label in range(6):
                        if level == 'ONE':
                            original_b0 = float(canonical['original_bias'][label])
                            canonical_b0 = float(canonical['bias'][label])
                            components, final_components = [], []
                        else:
                            values = geom['transformed_support'][material][metric]['CONTENT']
                            take = d['content_labels'] == label
                            components = (-.5*values[take].square().sum(1)
                                          +d['content_mass'][take].log()+math.log(1/6)).cpu().tolist()
                            final_components = [v+float(beta[label]) for v in components]
                            original_b0, canonical_b0 = None, None
                        bias_rows.append(dict(_row_identity(r, arm), material=material,
                            level=level, metric=metric, class_id=label,
                            beta=float(beta[label]), beta_sum=float(beta.sum()),
                            original_b0=original_b0, canonical_b0=canonical_b0,
                            final_original_intercept=(original_b0+float(beta[label])
                                                      if original_b0 is not None else None),
                            final_canonical_intercept=(canonical_b0+float(beta[label])
                                                       if canonical_b0 is not None else None),
                            CONTENT_component_b0=components,
                            CONTENT_component_b0_plus_beta=final_components,
                            single_linear_intercept_exists=level == 'ONE',
                            training_predicted_class_mass=float(predicted_mass[label]),
                            training_true_class_mass=float(training_class_mass[label]),
                            training_unweighted_average_probability=float(unweighted_mass[label]),
                            original_bias_gradient=float(residual[label]),
                            training_rows=len(x)))
                    before = role_scores[role_scores.arm == stem+'-F']
                    after = role_scores[role_scores.arm == arm]
                    margins.extend(_margin_rows(r, arm, before, after, beta.cpu().numpy()))
                    if level == 'CONTENT':
                        _, base_resp = geometry.fixed_scores(x, geom, material, level, metric,
                                                             responsibilities=True)
                        errors = []
                        for label in range(6):
                            values = geom['transformed_support'][material][metric]['CONTENT']
                            query = (geometry.whiten(x, geom['chol']) if metric == 'M'
                                     else x*geom['kappa'].sqrt())
                            take = d['content_labels'] == label
                            component = d['content_mass'][take].log()[None]-.5*(
                                query[:, None]-values[None, take]).square().sum(-1)
                            # The only new operation is the same beta on all four components.
                            shifted = component+beta[label]
                            after_resp = (shifted-shifted.logsumexp(1, keepdim=True)).exp()
                            error = float((base_resp[label]-after_resp).abs().max())
                            require(error <= 1e-10, 'Postaudit CONTENT responsibility invariance')
                            errors.append(error)
                        responsibility.append(dict(_row_identity(r, arm), material=material,
                            metric=metric, scope='authorized-matched-training-material-only',
                            training_rows=len(x), classes=6, prototypes_per_class=4,
                            maximum_responsibility_error=max(errors), per_class_errors=errors,
                            H_input_read=False))
        p = bundle['datasets']['P']
        q = geometry.fixed_scores(p['x'], geom, 'P', 'ONE', 'M')
        b1 = states['P-ONE-M-B1']
        prob = (q-q.mean(1, keepdim=True)+b1['beta']).softmax(1)
        U = sorted(map(int, r['missing']))
        predicted_U = float((p['mass']*prob[:, U].sum(1)).sum())
        b1_training.append(dict(_row_identity(r, 'P-ONE-M-B1'),
            group_shift=float(b1['group_shift']), beta=b1['beta'].cpu().tolist(),
            training_U_predicted_mass=predicted_U, training_U_true_mass=1/3,
            original_group_gradient=predicted_U-1/3, training_rows=len(p['x'])))
        require(abs(predicted_U-1/3) <= 1e-5, 'Postaudit B1 original group gradient')
        b1_margin.extend(_b1_saved_scores(r, role_scores, b1))
        for metric in ['M', 'E']:
            arm = 'P-ONE-'+metric+'-SB6'
            meta_path = source(OUT/'fits'/r['id']/(arm+'.json'))
            meta = read(meta_path)
            require(meta['accepted'] and meta['role_id'] == r['id'] and meta['arm'] == arm,
                    'Postaudit accepted SB6 metadata')
            log = meta['optimizer']
            state = states[arm]
            row = dict(_row_identity(r, arm), metric=metric, amplitude=float(state['a']),
                       final_bias=state['bias'].cpu().tolist(),
                       boundary_exact=float(state['a']) == 0., source_log=rel(meta_path))
            for key in ['objective', 'initial_objective', 'CE', 'L2', 'original_bias_gradient_max',
                        'amplitude_gradient', 'amplitude_boundary', 'amplitude_KKT_residual',
                        'amplitude_projected_residual', 'acceptance_residual', 'accepted_updates',
                        'function_evaluations', 'amplitude_identifiable', 'W0_norm_squared',
                        'lambda_r', 't', 'seconds']:
                row[key] = log.get(key)
            sb_rows.append(row)
        angle_rows.extend(_angle_rows(r, bundle, states))
        progress('GBD1_postaudit_role', completed=number, total=60,
                 new_training=0, new_H_package_reads=0)
    tables = {
        'B5-six-class-bias-and-training-mass': pd.DataFrame(bias_rows),
        'B5-all-saved-query-pair-margins': pd.DataFrame(margins),
        'B1-training-group-mass': pd.DataFrame(b1_training),
        'B1-all-saved-query-group-margins': pd.DataFrame(b1_margin),
        'SB6-amplitude-and-sealed-KKT': pd.DataFrame(sb_rows),
        'FULL-vs-fixed-and-SB6-class-normals': pd.DataFrame(angle_rows),
        'CONTENT-training-responsibility-replay': pd.DataFrame(responsibility)}
    expected_rows = [4320, 17280, 60, 1440, 120, 7200, 360]
    require([len(v) for v in tables.values()] == expected_rows,
            'Postaudit registered complete diagnostic counts')
    files = []
    for name, frame in tables.items():
        path = POST/(name+'.parquet')
        save(frame, path)
        files.append(path)
    b5 = tables['B5-six-class-bias-and-training-mass']
    mass = b5.groupby(['material', 'level', 'metric'], as_index=False).agg(
        beta_absolute_mean=('beta', lambda v: v.abs().mean()),
        maximum_bias_gradient=('original_bias_gradient', lambda v: v.abs().max()))
    sb = tables['SB6-amplitude-and-sealed-KKT']
    sbsummary = sb.groupby('metric', as_index=False).agg(
        amplitude_min=('amplitude', 'min'), amplitude_median=('amplitude', 'median'),
        amplitude_max=('amplitude', 'max'), exact_boundary_roles=('boundary_exact', 'sum'))
    directions = tables['FULL-vs-fixed-and-SB6-class-normals']
    angles = directions.groupby(['material', 'metric', 'reference'], as_index=False).agg(
        defined_pairs=('angle_defined', 'sum'), median_angle_degrees=('angle_degrees', 'median'),
        median_FULL_norm=('FULL_normal_norm', 'median'),
        median_reference_norm=('reference_normal_norm', 'median'))
    content = tables['CONTENT-training-responsibility-replay']
    margin = tables['B5-all-saved-query-pair-margins']
    groupmargin = tables['B1-all-saved-query-group-margins']
    report = (
        '# GBD1 冻结机制诊断补充报告\n\n'
        '本报告在完整实验完成并封存后生成，仅复核既有材料、参数和已保存六类分数。'
        '没有新拟合、生成、重新读取H包、读取H-pre或目标U训练数值；不修改原结果、原报告与完成回执。\n\n'
        '## 1 偏置与训练质量\n\n'
        '所有B5使用原匹配训练风险。下表的类别质量使用训练权重计算，不能由未加权行均值替代。'
        '预测质量接近1/6是驻点核验，不是目标U在真实域已校准的证明。\n\n'
        +_table(mass, list(mass.columns))+'\n\n'
        '4320行逐类台账保存原型b0、规范b0、beta与最终截距。CONTENT不存在一个全局线性截距，'
        '其b0列明确留空，另保存四个局部component截距及加同一beta后的值；不把ONE截距冒充CONTENT截距。\n\n'
        '## 2 既有预测的精确margin身份\n\n'
        f'B5覆盖{len(margin):,}条角色化query记录、每条15个类别对；最大绝对误差'
        f'为{margin.maximum_absolute_error.max():.8g}。全部数值只来自已封存score列，不重新处理测试输入。\n\n'
        f'B1覆盖{len(groupmargin):,}条记录；最大组内/跨组margin误差'
        f'为{groupmargin.maximum_absolute_margin_error.max():.8g}。'
        f'C内部严格排序一致{int(groupmargin.C_internal_order_exact.sum())}/{len(groupmargin)}，'
        f'U内部严格排序一致{int(groupmargin.U_internal_order_exact.sum())}/{len(groupmargin)}。'
        '如存在机器精度并列，逐行记录possible_floating_tie，不用真标签打破并列。'
        'B1仅改变训练资源类别集合之间的相对位置，不能将它解释为读取了测试样本C/U身份。\n\n'
        '## 3 SB6幅度与原KKT日志\n\n'+_table(sbsummary, list(sbsummary.columns))+'\n\n'
        '完整120行保存原目标、CE/L2、幅度梯度、bias梯度、边界状态及投影/KKT残差，'
        '均提取自原合格优化日志，不追加优化。a=0保留为合法边界，不报告虚构的方向保持。\n\n'
        '## 4 判别法向量\n\n'+_table(angles, list(angles.columns))+'\n\n'
        '共7200个预定类对比较。FULL与固定M/E、以及P的M/E-SB6比较均在原标准坐标。'
        f'法向范数≤{ANGLE_ZERO_NORM:g}时角度记未定义；a=0同样不赋予角度。'
        '角度仅用于描述方向变化，不是误差改善的因果贡献率。\n\n'
        '## 5 CONTENT责任核验的范围\n\n'
        f'{len(content)}个角色/材料/几何组合的最大责任误差'
        f'为{content.maximum_responsibility_error.max():.8g}。'
        '此项只用已封存合法匹配训练x验证：给某类四个component加相同beta，'
        '其类内责任不变。没有重新读取测试x，因此不将其表述成新增H逐输入责任重放。\n\n'
        '## 6 来源与边界\n\n'
        '所有明细、源文件哈希和独立源码副本在postaudit目录另行封存。'
        '本补充不重新选择模型，不重算新的确认性家族，也不覆盖原业务结论。'
        '角色化query记录仍对应原30个全局内容，不能当作新增独立样本。\n')
    textfile(REPORT, report)
    files.append(REPORT)
    for key, digest in originals.items():
        require(sha(ROOT/key) == digest, 'Main frozen result changed during postaudit')
    source_copy = POST/'source/mechanisms.py'
    textfile(source_copy, Path(__file__).read_text(encoding='utf-8'))
    files.append(source_copy)
    provenance = POST/'source-receipt.json'
    write(provenance, dict(passed=True, main_completion_sha256=completion_hash,
        script_path=rel(Path(__file__)), script_sha256=sha(Path(__file__)),
        source_copy=rel(source_copy), source_copy_sha256=sha(source_copy),
        source_files=SOURCE_FILES, unchanged_main_seals=originals,
        numerical_direction_undefined_threshold=ANGLE_ZERO_NORM,
        new_training=0, new_generation=0, new_H_package_reads=0,
        H_pre_reads=0, target_U_training_numeric_reads=0,
        CONTENT_responsibility_scope='authorized-matched-training-x-only',
        rows={name: len(frame) for name, frame in tables.items()}))
    files.append(provenance)
    seal(POST/'complete.json', files, main_completion_sha256=completion_hash,
         diagnostics=len(tables), rows={name: len(frame) for name, frame in tables.items()},
         original_results_unchanged=True, new_training=0, new_generation=0,
         new_H_package_reads=0, H_pre_reads=0, target_U_training_numeric_reads=0)


def main():
    if (POST/'complete.json').exists():
        sealed(POST/'complete.json')
        return
    _charge_startup()
    set_mode('full')
    with stage('GBD1_postaudit_mechanisms'):
        diagnose()


if __name__ == '__main__':
    main()
