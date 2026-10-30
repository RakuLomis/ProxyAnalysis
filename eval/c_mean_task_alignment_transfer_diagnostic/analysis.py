"""DI1 frozen-asset arithmetic; no readers, fitting, inference entrypoint or writes.

``analyze_visit`` consumes only caller-authorized CUDA tensors.  It deliberately
does not receive labels: six candidate class margins/log-probabilities are
retained, and ``score_analyzed`` attaches the previously sealed score metadata
later.  SVD is a decomposition of a frozen teacher, not a fitted representation.
"""
from common import device, guard, require
import numpy as np
import pandas as pd
import torch


BLOCKS = {'H96': (0, 96), 'T11': (96, 107), 'Q60': (107, 167)}
SVD_RELATIVE_TOLERANCE = 1e-10
ARITHMETIC_TOLERANCE = 1e-9
FOCAL_EXISTING_CELLS = [('P', 'R'), ('P', 'P'),
                        ('P-Align', 'R'), ('P-Align', 'P'),
                        ('P-Align', 'P-Align')]
NEW_CELL = ('P', 'P-Align')


def _base(r, visit_id=None):
    row = dict(role_id=str(r['id']), role_target=r.get('role_target', r.get('target')),
               query_deployment=r.get('query_deployment', r.get('target')),
               group=r['group'])
    if visit_id is not None:
        row['visit_id'] = str(visit_id)
    return row


def _cuda64(x, shape, name):
    require(torch.is_tensor(x) and x.is_cuda and x.dtype == torch.float64
            and tuple(x.shape) == tuple(shape) and bool(torch.isfinite(x).all()),
            'DI1 frozen CUDA64 tensor invalid: ' + name)
    return x.detach()


def _model(model, name):
    require(isinstance(model, dict), 'DI1 model dictionary required: ' + name)
    result = {key: _cuda64(model[key], shape, name + '.' + key) for key, shape in
              [('mu', (167,)), ('scale', (167,)), ('weight', (6, 167)), ('bias', (6,))]}
    require(bool((result['scale'] > 0).all()), 'DI1 nonpositive frozen model scale')
    return result


def _close(a, b, name):
    require(bool((torch.abs(a - b) <= ARITHMETIC_TOLERANCE *
                  (1 + torch.maximum(torch.abs(a), torch.abs(b)))).all()),
            'DI1 arithmetic identity failed: ' + name)


def _candidate_margins(logits):
    # Each column j is logit_j - max_{k != j}(logit_k), without selecting truth.
    top, ix = torch.topk(logits, 2, dim=1)
    largest_other = top[:, :1].expand(-1, 6).clone()
    largest_other.scatter_(1, ix[:, :1], top[:, 1:2])
    return logits - largest_other


def _host_rows(rows):
    """One compact CUDA->CPU transfer for all scalar diagnostic columns."""
    keys, values = [], []
    for i, row in enumerate(rows):
        for key, value in row.items():
            if torch.is_tensor(value):
                require(value.numel() == 1, 'DI1 row diagnostics must be scalar')
                keys.append((i, key)); values.append(value.reshape(()))
    if values:
        cpu = torch.stack(values).detach().cpu().numpy()
        for (i, key), value in zip(keys, cpu):
            rows[i][key] = (int(value) if key in {'mean_prediction', 'real_prediction'}
                            else float(value))
    return pd.DataFrame(rows)


def analyze_visit(r, visit_id, featuresP, featuresPA, realR, teacher, oldP, newPA):
    """Return 9 label-free rows: R/P/P-Align x S/P/P-Align projections.

    Feature energies use sum(squared)/167; individual block MSE uses its own
    width.  Class-contrast response energies use sum(squared centered logits)/5.
    H/T/Q ``cross`` columns already include the factor 2.  All mean errors are
    against the *same visit's real post*, never a method-specific target.
    """
    guard()
    p = _cuda64(featuresP, (64, 167), 'featuresP')
    pa = _cuda64(featuresPA, (64, 167), 'featuresPA')
    real = _cuda64(realR, (167,), 'realR')
    models = {'S': _model(teacher, 'teacher'), 'P': _model(oldP, 'oldP'),
              'P-Align': _model(newPA, 'newPA')}
    for name, model in models.items():
        require(torch.equal(model['mu'], models['S']['mu']) and
                torch.equal(model['scale'], models['S']['scale']),
                'DI1 frozen models must use identical coordinates: ' + name)
    rows = []
    with torch.no_grad():
        scale, mu = models['S']['scale'], models['S']['mu']
        tw = models['S']['weight'] - models['S']['weight'].mean(0, keepdim=True)
        _, singular, vh = torch.linalg.svd(tw, full_matrices=False)
        cutoff = singular.max() * SVD_RELATIVE_TOLERANCE
        rank = int((singular > cutoff).sum()) if bool(singular.max() > 0) else 0
        basis = vh[:rank]
        for domain, values in [('R', real[None]), ('P', p), ('P-Align', pa)]:
            raw_error = values - real[None]
            std_error = raw_error / scale
            mean_raw, mean_std = raw_error.mean(0), std_error.mean(0)
            visible = ((std_error @ basis.T) @ basis if rank else
                       torch.zeros_like(std_error))
            invisible = std_error - visible
            vm, im = visible.mean(0), invisible.mean(0)
            _close(visible + invisible, std_error, 'teacher visible+invisible')
            _close(visible.square().sum(1) + invisible.square().sum(1),
                   std_error.square().sum(1), 'teacher rowspace orthogonality')
            _close(std_error @ tw.T, visible @ tw.T, 'teacher rowspace null response')
            feature = dict(M=len(values), teacher_rowspace_rank=rank,
                svd_relative_tolerance=SVD_RELATIVE_TOLERANCE,
                raw_mean_MSE=mean_raw.square().mean(),
                raw_expected_MSE=raw_error.square().mean(),
                raw_draw_variance=(raw_error - mean_raw).square().mean(),
                std_mean_MSE=mean_std.square().mean(),
                std_expected_MSE=std_error.square().mean(),
                std_draw_variance=(std_error - mean_std).square().mean(),
                teacher_visible_mean_energy=vm.square().mean(),
                teacher_invisible_mean_energy=im.square().mean(),
                teacher_visible_expected_energy=visible.square().mean(),
                teacher_invisible_expected_energy=invisible.square().mean(),
                teacher_null_response_max=(invisible @ tw.T).abs().max())
            _close(feature['std_mean_MSE'], feature['teacher_visible_mean_energy'] +
                   feature['teacher_invisible_mean_energy'], 'rowspace mean energy')
            _close(feature['std_expected_MSE'], feature['teacher_visible_expected_energy'] +
                   feature['teacher_invisible_expected_energy'], 'rowspace draw energy')
            for block, (lo, hi) in BLOCKS.items():
                feature[block + '_raw_mean_MSE'] = mean_raw[lo:hi].square().mean()
                feature[block + '_std_mean_MSE'] = mean_std[lo:hi].square().mean()
                feature[block + '_raw_expected_MSE'] = raw_error[:, lo:hi].square().mean()
                feature[block + '_std_expected_MSE'] = std_error[:, lo:hi].square().mean()
            _close(feature['raw_expected_MSE'], feature['raw_mean_MSE'] +
                   feature['raw_draw_variance'], 'raw mean+variance')
            _close(feature['std_expected_MSE'], feature['std_mean_MSE'] +
                   feature['std_draw_variance'], 'std mean+variance')
            for name, model in models.items():
                guard()
                logits = ((values - mu) / scale) @ model['weight'].T + model['bias']
                real_logits = ((real - mu) / scale) @ model['weight'].T + model['bias']
                mean_logits = logits.mean(0)
                logp, mean_logp = logits.log_softmax(1), mean_logits.log_softmax(0)
                margins = _candidate_margins(logits)
                mean_margins = _candidate_margins(mean_logits[None])[0]
                real_margins = _candidate_margins(real_logits[None])[0]
                cw = model['weight'] - model['weight'].mean(0, keepdim=True)
                response = std_error @ cw.T
                rm = response.mean(0)
                pieces = {block: std_error[:, lo:hi] @ cw[:, lo:hi].T
                          for block, (lo, hi) in BLOCKS.items()}
                _close(sum(pieces.values()), response, 'block response sum')
                v_response, i_response = visible @ cw.T, invisible @ cw.T
                _close(v_response + i_response, response, 'response visible+invisible')
                row = dict(_base(r, visit_id), domain=domain, projection_model=name,
                           label_free=True, **feature)
                row.update(response_mean_MSE=rm.square().sum() / 5,
                    response_expected_MSE=response.square().sum(1).mean() / 5,
                    response_draw_variance=(response - rm).square().sum(1).mean() / 5,
                    visible_response_mean_energy=v_response.mean(0).square().sum() / 5,
                    invisible_response_mean_energy=i_response.mean(0).square().sum() / 5,
                    visible_invisible_response_mean_cross=
                        2 * (v_response.mean(0) * i_response.mean(0)).sum() / 5,
                    visible_response_expected_energy=v_response.square().sum(1).mean() / 5,
                    invisible_response_expected_energy=i_response.square().sum(1).mean() / 5,
                    visible_invisible_response_expected_cross=
                        2 * (v_response * i_response).sum(1).mean() / 5,
                    mean_prediction=mean_logits.argmax(),
                    real_prediction=real_logits.argmax())
                _close(row['response_expected_MSE'], row['response_mean_MSE'] +
                       row['response_draw_variance'], 'response mean+variance')
                _close(row['response_mean_MSE'], row['visible_response_mean_energy'] +
                       row['invisible_response_mean_energy'] +
                       row['visible_invisible_response_mean_cross'], 'response rowspace mean')
                _close(row['response_expected_MSE'], row['visible_response_expected_energy'] +
                       row['invisible_response_expected_energy'] +
                       row['visible_invisible_response_expected_cross'], 'response rowspace draws')
                block_energy, expected_block_energy = [], []
                for block, e in pieces.items():
                    row[block + '_response_mean_energy'] = e.mean(0).square().sum() / 5
                    row[block + '_response_expected_energy'] = e.square().sum(1).mean() / 5
                    block_energy.append(row[block + '_response_mean_energy'])
                    expected_block_energy.append(row[block + '_response_expected_energy'])
                for left, right in [('H96', 'T11'), ('H96', 'Q60'), ('T11', 'Q60')]:
                    row[left + '__' + right + '_response_mean_cross'] = (
                        2 * (pieces[left].mean(0) * pieces[right].mean(0)).sum() / 5)
                    row[left + '__' + right + '_response_expected_cross'] = (
                        2 * (pieces[left] * pieces[right]).sum(1).mean() / 5)
                    block_energy.append(row[left + '__' + right + '_response_mean_cross'])
                    expected_block_energy.append(row[left + '__' + right + '_response_expected_cross'])
                _close(sum(block_energy), row['response_mean_MSE'], 'H/T/Q Gram replay')
                _close(sum(expected_block_energy), row['response_expected_MSE'],
                       'H/T/Q expected Gram replay')
                for j in range(6):
                    row['mean_logit' + str(j)] = mean_logits[j]
                    row['real_logit' + str(j)] = real_logits[j]
                    row['expected_logp' + str(j)] = logp[:, j].mean()
                    row['mean_logp' + str(j)] = mean_logp[j]
                    row['real_logp' + str(j)] = real_logits.log_softmax(0)[j]
                    row['expected_margin' + str(j)] = margins[:, j].mean()
                    row['mean_margin' + str(j)] = mean_margins[j]
                    row['real_margin' + str(j)] = real_margins[j]
                    row['prediction_mass' + str(j)] = (logits.argmax(1) == j).double().mean()
                rows.append(row)
    return _host_rows(rows)


def _metadata(existing, r):
    columns = [c for c in ['visit_id', 'content_id', 'label_id', 'protocol',
                          'truth', 'is_U'] if c in existing]
    require({'visit_id', 'truth', 'is_U'} <= set(columns), 'DI1 existing score metadata missing')
    require(existing['role_id'].eq(r['id']).all() if 'role_id' in existing else True,
            'DI1 mixed source tasks')
    for column in columns[1:]:
        require(existing.groupby('visit_id')[column].nunique(dropna=False).eq(1).all(),
                'DI1 conflicting existing metadata: ' + column)
    out = existing[columns].drop_duplicates('visit_id').copy()
    require(out.visit_id.is_unique and set(out.truth.astype(int)) == set(range(6)),
            'DI1 full six-class query metadata required')
    require(np.array_equal(out.is_U.to_numpy(bool),
                           np.isin(out.truth.to_numpy(int), list(r['missing']))),
            'DI1 query mask metadata changed')
    return out


def score_analyzed(rows, metadata):
    """Attach sealed source-score labels after label-free forward outputs seal."""
    data = rows.copy() if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows)
    require('truth' not in data and 'is_U' not in data and data.label_free.eq(True).all(),
            'DI1 projection forward rows must remain label-free until scoring')
    keep = [c for c in ['role_id', 'visit_id', 'truth', 'is_U', 'label_id', 'content_id']
            if c in metadata]
    keys = ['role_id', 'visit_id'] if 'role_id' in metadata else ['visit_id']
    m = metadata[keep].drop_duplicates()
    require(not m.duplicated(keys).any(), 'DI1 ambiguous score metadata')
    n = len(data)
    data = data.merge(m, on=keys, how='left', validate='many_to_one')
    require(len(data) == n and data.truth.notna().all(), 'DI1 projection scoring lost labels')
    y = data.truth.to_numpy(int)
    require(set(y) <= set(range(6)), 'DI1 six-class projection truth range')
    for prefix, destination in [('expected_logp', 'expected_CE'), ('mean_logp', 'mean_CE'),
                                ('real_logp', 'real_CE')]:
        values = data[[prefix + str(j) for j in range(6)]].to_numpy(float)
        data[destination] = -values[np.arange(len(data)), y]
    for prefix, destination in [('expected_margin', 'expected_true_margin'),
                                ('mean_margin', 'mean_true_margin'),
                                ('real_margin', 'real_true_margin')]:
        values = data[[prefix + str(j) for j in range(6)]].to_numpy(float)
        data[destination] = values[np.arange(len(data)), y]
    values = data[['prediction_mass' + str(j) for j in range(6)]].to_numpy(float)
    data['expected_accuracy'] = values[np.arange(len(data)), y]
    data['mean_accuracy'] = data.mean_prediction.to_numpy(int) == y
    data['real_accuracy'] = data.real_prediction.to_numpy(int) == y
    data['B_paired'] = data.mean_CE - data.real_CE
    data['J'] = data.expected_CE - data.mean_CE
    require((data.J >= -1e-9 * (1 + data.expected_CE.abs())).all(), 'DI1 Jensen identity')
    data['label_free'] = False
    return data


def _score_frame(data):
    data = data.copy()
    p = data[['p' + str(j) for j in range(6)]].to_numpy(float)
    lp = data[['logp' + str(j) for j in range(6)]].to_numpy(float)
    y = data.truth.to_numpy(int)
    require(np.isfinite(p).all() and np.isfinite(lp).all() and
            np.max(np.abs(p.sum(1) - 1)) <= 1e-12 and (p >= 0).all() and
            np.array_equal(p.argmax(1), data.prediction.to_numpy(int)),
            'DI1 invalid frozen model probabilities')
    data['CE'] = -lp[np.arange(len(data)), y]
    data['Brier'] = ((p - np.eye(6)[y]) ** 2).sum(1)
    data['correct'] = data.prediction.to_numpy(int) == y
    data['confidence'] = p.max(1)
    return data


def _metrics(data, missing):
    mass = data.mass.to_numpy(float)
    y, p = data.truth.to_numpy(int), data.prediction.to_numpy(int)
    cm = np.bincount(6 * y + p, weights=mass, minlength=36).reshape(6, 6)
    den = cm.sum(0) + cm.sum(1)
    fs = np.divide(2 * cm.diagonal(), den, out=np.zeros(6), where=den > 0)
    missing = list(missing); covered = [j for j in range(6) if j not in missing]
    row = dict(F1_all=float(fs.mean()), F1_U=float(fs[missing].mean()),
               F1_C=float(fs[covered].mean()),
               CE=float(np.average(data.CE, weights=mass)),
               Brier=float(np.average(data.Brier, weights=mass)),
               accuracy=float(np.average(data.correct, weights=mass)),
               query_visits=int(data.visit_id.nunique()), draw_rows=len(data),
               total_mass=float(mass.sum()), descriptive=True)
    for is_u, suffix in [(True, 'U'), (False, 'C')]:
        a = data[data.is_U.eq(is_u)]
        require(len(a) > 0, 'DI1 query U/C coverage missing')
        w = a.mass.to_numpy(float)
        row['CE_' + suffix] = float(np.average(a.CE, weights=w))
        row['Brier_' + suffix] = float(np.average(a.Brier, weights=w))
        row['accuracy_' + suffix] = float(np.average(a.correct, weights=w))
        row['errors_' + suffix] = float(np.sum(w * ~a.correct.to_numpy(bool)))
    return row, cm, fs


def score_source(r, existing_scored_df, missing_pred_df):
    """Score the five frozen crosscells plus the sole missing P->P-Align cell.

    Existing labels are the only label source.  Draw mass is exactly 1/64;
    complete six-class matrices are formed before selecting the U/C F1 entries.
    Returned task rows must subsequently be averaged with equal task weight.
    """
    guard()
    metadata = _metadata(existing_scored_df, r)
    missing = missing_pred_df.copy()
    require(not {'truth', 'label_id', 'is_U'} & set(missing),
            'DI1 missing-cell prediction must seal before label association')
    require({'visit_id', 'view', 'prediction'} <= set(missing), 'DI1 missing prediction schema')
    for column, value in _base(r).items():
        if column in missing:
            require(missing[column].eq(value).all(), 'DI1 missing prediction identity: ' + column)
    if 'material' in missing:
        require(missing.material.eq('P').all(), 'DI1 new cell changed old classifier')
    if 'domain' in missing:
        require(missing.domain.eq('P-Align').all(), 'DI1 new cell input must be P-Align')
    require(set(missing.visit_id) == set(metadata.visit_id), 'DI1 missing query visit mismatch')
    for col in ['content_id', 'protocol', 'role_id', 'role_target', 'query_deployment', 'group']:
        if col in missing:
            missing = missing.drop(columns=col)
    missing = missing.merge(metadata, on='visit_id', validate='many_to_one')
    missing['material'], missing['domain'] = NEW_CELL
    missing = _score_frame(missing)
    frames, metrics, confusion, classes = [], [], [], []
    for material, domain in FOCAL_EXISTING_CELLS + [NEW_CELL]:
        if (material, domain) == NEW_CELL:
            data = missing.copy()
        else:
            data = existing_scored_df[existing_scored_df.material.eq(material) &
                                      existing_scored_df.domain.eq(domain)].copy()
            require(len(data) > 0, 'DI1 existing frozen cell missing')
            data = _score_frame(data)
        require(not data.duplicated(['visit_id', 'view']).any() and
                set(data.visit_id) == set(metadata.visit_id), 'DI1 duplicate/incomplete cell')
        M = 1 if domain == 'R' else 64
        require(data.groupby('visit_id').size().eq(M).all() and
                set(data.view.astype(int)) == set(range(M)), 'DI1 M64/real-view coverage')
        data['mass'] = 1. / M
        for k, value in _base(r).items():
            data[k] = value
        result, cm, fs = _metrics(data, r['missing'])
        metrics.append(dict(_base(r), material=material, domain=domain, **result))
        for truth in range(6):
            classes.append(dict(_base(r), material=material, domain=domain, truth=truth,
                scope='U' if truth in r['missing'] else 'C', F1=float(fs[truth])))
            for prediction in range(6):
                confusion.append(dict(_base(r), material=material, domain=domain,
                    truth=truth, prediction=prediction, mass=float(cm[truth, prediction])))
        frames.append(data)
    scored = pd.concat(frames, ignore_index=True)
    flips = []
    for candidate, reference in [(('P-Align', 'R'), ('P', 'R')),
                                 (('P-Align', 'P-Align'), ('P', 'P-Align')),
                                 (('P', 'P-Align'), ('P', 'P')),
                                 (('P-Align', 'P-Align'), ('P-Align', 'P'))]:
        a = scored[scored.material.eq(candidate[0]) & scored.domain.eq(candidate[1])]
        b = scored[scored.material.eq(reference[0]) & scored.domain.eq(reference[1])]
        joined = a.merge(b, on=['visit_id', 'view'], suffixes=('_a', '_b'), validate='one_to_one')
        require(len(joined) == len(a) == len(b) and
                joined.truth_a.eq(joined.truth_b).all(), 'DI1 crosscell comparison keys')
        f = pd.DataFrame({key: joined[key + '_a'] for key in
                          ['role_id', 'role_target', 'query_deployment', 'group',
                           'content_id', 'label_id', 'truth', 'is_U'] if key + '_a' in joined})
        f['visit_id'], f['view'] = joined.visit_id, joined.view
        f['candidate'], f['reference'] = '->'.join(candidate), '->'.join(reference)
        f['prediction_candidate'], f['prediction_reference'] = joined.prediction_a, joined.prediction_b
        f['mass'] = joined.mass_a
        f['repaired'] = joined.correct_a & ~joined.correct_b
        f['added_error'] = ~joined.correct_a & joined.correct_b
        f['changed'] = joined.prediction_a.ne(joined.prediction_b)
        f['CE_delta'], f['Brier_delta'] = joined.CE_a - joined.CE_b, joined.Brier_a - joined.Brier_b
        flips.append(f)
    return dict(metrics=pd.DataFrame(metrics), scored_missing=frames[-1],
                confusion=pd.DataFrame(confusion), classes=pd.DataFrame(classes),
                flips=pd.concat(flips, ignore_index=True))


def scale_records(r, fullpool, foldpools, delta):
    """Describe existing fold/full zscales and fixed-delta displacements only."""
    guard()
    d = delta['delta'] if isinstance(delta, dict) else delta
    d = torch.as_tensor(d, device=device(), dtype=torch.float64)
    d = _cuda64(d, (12,), 'fixed delta')
    require(bool((d.abs() <= .25).all()), 'DI1 fixed original delta box')
    full = _cuda64(fullpool['full_model']['zscale'], (12,), 'full zscale')
    require(bool((full > 0).all()), 'DI1 full zscale positive')
    entries = foldpools.items() if isinstance(foldpools, dict) else enumerate(foldpools)
    rows = []
    with torch.no_grad():
        for fold, pool in entries:
            z = _cuda64(pool['full_model']['zscale'], (12,), 'fold zscale')
            require(bool((z > 0).all()), 'DI1 fold zscale positive')
            for j in range(12):
                rows.append(dict(_base(r), fold=str(fold), latent_coordinate=j,
                    delta=d[j], full_zscale=full[j], fold_zscale=z[j],
                    full_over_fold=full[j] / z[j], fold_over_full=z[j] / full[j],
                    full_shift=full[j] * d[j], fold_shift=z[j] * d[j],
                    full_minus_fold_shift=(full[j] - z[j]) * d[j],
                    full_relative_to_fold_delta=d[j] * full[j] / z[j],
                    fitted=False, diagnostic_only=True))
    require(len(rows) > 0, 'DI1 empty fold/full scale diagnostic')
    return _host_rows(rows)
