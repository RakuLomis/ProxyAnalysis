"""PAD1 reuse-only legal-C prediction barrier and isolated score capability."""
from common import *
import alignment
import probe

VERSION = 'PAD1-frozen-legal-C-diagnostics-v1'
VECTOR_COLUMNS = ['arm', 'path', 'relation', 'local_visit', 'content_id', 'held_group', 'mass',
    'baseline_parent_mean_raw', 'truth_raw', 'error_standard', 'error_centered_standard',
    'correction_standard']


def _kind(scope):
    kind = scope.get('kind', scope.get('type'))
    require(kind in {'content', 'business'}, 'PAD1 external content/business scope required')
    return kind


def _registered(r, scope):
    roles = {row['id']: row for row in contract()['roles']}
    require(r['id'] in roles and r == roles[r['id']], 'PAD1 immutable diagnostic role')
    require(scope.get('role_id') == r['id'] and scope in contract()['scope_dag'][r['id']]['heads'],
            'PAD1 immutable diagnostic scope DAG')
    require(_kind(scope) in {'content', 'business'} and len(scope['train_contents']) == 12
            and len(scope['held_contents']) == 4
            and set(scope['train_contents']).isdisjoint(scope['held_contents'])
            and set(scope['train_contents']) | set(scope['held_contents']) == set(r['C_contents']),
            'PAD1 legal C12/C4 exclusion')


def _directory(r, scope):
    digest = hashlib.sha256(scope['id'].encode()).hexdigest()[:20]
    return OUT / 'diagnostics' / r['id'] / (_kind(scope) + '-' + digest)


def _metadata(value, r, scope, path):
    meta = pd.DataFrame(value).reset_index(drop=True)
    if 'local_visit' not in meta and 'visit_token' in meta:
        meta['local_visit'] = meta.visit_token
    required = ['local_visit', 'content_id', 'protocol', 'label_id']
    require(set(required) <= set(meta) and not meta[required].isna().any().any(),
            'PAD1 frozen diagnostic parent metadata')
    for column in required:
        meta[column] = meta[column].astype(str)
    expected = {str(r['target'])} if path == 'T' else set(map(str, r['sources']))
    require(meta.local_visit.is_unique and set(meta.content_id) == set(scope['held_contents'])
            and set(meta.protocol) == expected
            and meta.groupby(['protocol', 'content_id']).size().eq(4).all()
            and len(meta) == (16 if path == 'T' else 48), 'PAD1 complete frozen parent coverage')
    return meta


def _groups(meta, scope):
    return np.asarray(['held-business'] * len(meta), dtype=object) if _kind(scope) == 'business' else \
        meta.content_id.astype(str).to_numpy()


def _indices(groups):
    return [(str(name), np.flatnonzero(groups == name)) for name in sorted(set(groups.tolist()))]


def prepare_predictions(r, scope):
    """Copy only frozen P T/S predictions, then seal before vector truth read."""
    guard(); _registered(r, scope)
    root = _directory(r, scope)
    marker = root / 'predictions-complete.json'
    if fs(marker).exists():
        receipt = sealed(marker)
        require(receipt['role_id'] == r['id'] and receipt['scope_id'] == scope['id'],
                'PAD1 cached prediction seal ownership')
        return artifact(root / 'predictions.pt'), marker
    asset = contract()['pcv_diagnostics'][r['id']][scope['id']]
    for name in ['complete_path', 'prediction_path', 'prediction_metadata', 'prediction_complete_path']:
        old_file(ROOT / asset[name], 'PAD1 frozen PCV prediction provenance ' + name)
    complete = sealed(ROOT / asset['complete_path'])
    barrier = sealed(ROOT / asset['prediction_complete_path'])
    require(complete.get('role_id') == barrier.get('role_id') == r['id']
            and complete.get('scope_id') == barrier.get('scope_id') == scope['id']
            and barrier.get('held_target_post_consumed') is False
            and barrier.get('full_C_delta_used') is False, 'PAD1 authenticated PCV prediction barrier')
    old = artifact(ROOT / asset['prediction_path'])
    require(old['role_id'] == r['id'] and old['scope'] == scope
            and old.get('held_target_post_consumed') is False and old.get('full_C_delta_used') is False,
            'PAD1 frozen prediction payload scope')
    coordinates = {name: old['coordinates'][name].detach() for name in ['mu', 'scale']}
    require(all(v.shape == (167,) and v.dtype == torch.float64 and v.is_cuda
                and bool(torch.isfinite(v).all()) for v in coordinates.values())
            and bool((coordinates['scale'] > 0).all()), 'PAD1 frozen CUDA64 output coordinates')
    paths = {}
    for path in ['T', 'S']:
        pack = old['paths'][path]
        meta = _metadata(pack['metadata'], r, scope, path)
        raw = pack['raw_views'].detach()
        require(raw.shape == (len(meta), 8, 167) and raw.dtype == torch.float64 and raw.is_cuda
                and bool(torch.isfinite(raw).all()), 'PAD1 frozen raw M8 path')
        paths[path] = dict(metadata=meta.to_dict('records'), raw_views=raw)
    corrections = {}
    for arm in alignment.HEADS:
        corrections[arm] = {}
        for path, pack in paths.items():
            info = old['corrections'][arm][path]
            chosen = {name: info[name].detach() for name in ['g', 'd', 'linear', 'nonlinear']}
            require(all(v.shape == (len(pack['metadata']), 167) and v.dtype == torch.float64
                        and v.is_cuda and bool(torch.isfinite(v).all()) for v in chosen.values()),
                    'PAD1 finite frozen P-head predictions')
            for _, ix in _indices(_groups(pd.DataFrame(pack['metadata']), scope)):
                relative(chosen['d'][ix].mean(0), chosen['d'].new_zeros(167),
                         'PAD1 frozen held-group correction centering', tol=1e-10)
                relative(chosen['d'][ix], chosen['g'][ix] - chosen['g'][ix].mean(0),
                         'PAD1 frozen prediction-minus-group-mean identity', tol=1e-10)
            relative(chosen['linear'] + chosen['nonlinear'], chosen['d'],
                     'PAD1 frozen own-head branch decomposition', tol=1e-10)
            corrections[arm][path] = chosen
    frequencies = old['frequencies']
    require(frequencies['omega'].shape == (24, 167) and frequencies.get('seed') == 20261026
            and frequencies.get('training_rows') == 48
            and frequencies.get('random_namespace') == 'CF-output', 'PAD1 frozen scope C48-only CF frequencies')
    registration = []
    tmeta = pd.DataFrame(paths['T']['metadata'])
    for group, ix in _indices(_groups(tmeta, scope)):
        for i in ix:
            for j in ix:
                registration.append(dict(held_group=group, recipient=str(tmeta.iloc[i].local_visit),
                    donor=str(tmeta.iloc[j].local_visit), recipient_content=str(tmeta.iloc[i].content_id),
                    donor_content=str(tmeta.iloc[j].content_id), identity=int(i) == int(j)))
    payload = dict(version=VERSION, role_id=r['id'], scope=scope, paths=paths,
        coordinates=coordinates, corrections=corrections, frequencies=frequencies,
        branch_contributions=[v for v in old['branch_contributions'] if v['arm'] in alignment.HEADS],
        baseline_kind='unshifted_M8', alpha=1., held_target_post_consumed=False,
        full_C_delta_used=False, S_parent_correspondence=False, new_head_fits=0, new_generation=0,
        provenance=dict(prediction_path=asset['prediction_path'],
            prediction_sha256=read(ROOT / asset['prediction_metadata'])['sha256'],
            complete_path=asset['complete_path'], complete_sha256=sha(ROOT / asset['complete_path'])))
    put(root / 'predictions.pt', payload, version=VERSION, role_id=r['id'], scope_id=scope['id'],
        held_target_post_consumed=False, baseline_kind='unshifted_M8')
    save(pd.DataFrame(registration), root / 'recipient-donor-registration.parquet')
    seal(marker, [root / 'predictions.pt', root / 'predictions.json', root / 'recipient-donor-registration.parquet'],
        version=VERSION, role_id=r['id'], scope_id=scope['id'], held_target_post_consumed=False,
        baseline_kind='unshifted_M8', heads=3, H_reads=0, target_U_training_numeric_reads=0)
    return payload, marker


def _vectors(r, scope, prediction, barrier):
    receipt = sealed(barrier)
    require(receipt['role_id'] == r['id'] and receipt['scope_id'] == scope['id']
            and receipt['held_target_post_consumed'] is False, 'PAD1 truth requires own prediction seal')
    asset = contract()['pcv_diagnostics'][r['id']][scope['id']]
    path = ROOT / asset['vectors_path']
    old_file(path, 'PAD1 post-barrier sealed PCV parent-vector truth projection')
    producer = sealed(ROOT / asset['complete_path'])
    require(rel(path) in producer['files'], 'PAD1 parent-vector truth producer binding')
    frame = ds.dataset(fs(path)).to_table(columns=VECTOR_COLUMNS,
        filter=ds.field('arm').isin(list(alignment.HEADS)) & (ds.field('path') == 'T')).to_pandas()
    require(len(frame) == 48 and set(frame.arm) == set(alignment.HEADS)
            and set(frame.path) == {'T'} and set(frame.relation) == {'P'},
            'PAD1 exactly three-head true-parent vector projection')
    audit_read(path, 'PAD1-post-barrier-parent-vector-score-only', role_id=r['id'], scope_id=scope['id'],
        columns=VECTOR_COLUMNS, rows=len(frame), prediction_barrier=rel(barrier),
        prediction_barrier_sha256=sha(barrier), baseline_kind='unshifted_M8',
        H_reads=0, target_U_training_numeric_reads=0)
    meta = pd.DataFrame(prediction['paths']['T']['metadata'])
    raw = prediction['paths']['T']['raw_views']
    scale = prediction['coordinates']['scale']
    result, truth = {}, None
    for arm in alignment.HEADS:
        current = frame.loc[frame.arm.eq(arm)].copy()
        current['local_visit'] = current.local_visit.astype(str)
        require(len(current) == 16 and current.local_visit.is_unique
                and set(current.local_visit) == set(meta.local_visit), 'PAD1 exact same-parent vector join')
        current = current.set_index('local_visit').loc[meta.local_visit].reset_index()
        require(current.content_id.astype(str).tolist() == meta.content_id.astype(str).tolist(),
                'PAD1 vector true-parent content identity')
        values = {name: tensor(np.stack(current[name].to_numpy())) for name in [
            'baseline_parent_mean_raw', 'truth_raw', 'error_standard',
            'error_centered_standard', 'correction_standard']}
        relative(values['baseline_parent_mean_raw'], raw.mean(1), 'PAD1 cached raw M8 parent mean', tol=1e-10)
        relative(values['error_standard'], (values['truth_raw'] - raw.mean(1)) / scale,
                 'PAD1 cached uncentered true-parent error', tol=1e-10)
        relative(values['correction_standard'], prediction['corrections'][arm]['T']['d'],
                 'PAD1 cached frozen same-head correction', tol=1e-10)
        for name, ix in _indices(_groups(meta, scope)):
            require(set(current.iloc[ix].held_group.astype(str)) == {name}, 'PAD1 vector held-group identity')
            mass = current.iloc[ix]['mass'].to_numpy(dtype=np.float64)
            require(np.isfinite(mass).all() and np.max(np.abs(mass - 1. / len(ix))) <= 1e-12,
                    'PAD1 cached normalized equal held-group parent mass')
            relative(values['error_centered_standard'][ix], values['error_standard'][ix]
                     - values['error_standard'][ix].mean(0), 'PAD1 cached centered error replay', tol=1e-10)
        if truth is not None:
            relative(values['truth_raw'], truth, 'PAD1 all arms share exact parent truth', tol=1e-10)
        truth = values['truth_raw']
        result[arm] = values
    return result, truth


def _cf(values, omega):
    angle = values @ omega.T
    centered = (values - values.mean(0)) @ omega.T
    return dict(real=torch.cos(angle).mean(0), imag=torch.sin(angle).mean(0),
        centered_real=torch.cos(centered).mean(0), centered_imag=torch.sin(centered).mean(0))


def _source_distribution(r, scope, prediction, truth):
    rows = []
    smeta = pd.DataFrame(prediction['paths']['S']['metadata'])
    tmeta = pd.DataFrame(prediction['paths']['T']['metadata'])
    source_raw = prediction['paths']['S']['raw_views']
    mu, scale = prediction['coordinates']['mu'], prediction['coordinates']['scale']
    target_groups = _groups(tmeta, scope)
    omega = prediction['frequencies']['omega']
    for arm in ['ZERO', *alignment.HEADS]:
        d = source_raw.new_zeros((len(smeta), 167)) if arm == 'ZERO' else prediction['corrections'][arm]['S']['d']
        corrected = source_raw + scale * d[:, None, :]
        for name, ix in _indices(_groups(smeta, scope)):
            bx = np.flatnonzero(target_groups == name)
            require(len(ix) == 3 * len(bx) and len(bx) in {4, 16}, 'PAD1 source/target group balance')
            mean_error = (corrected[ix].mean((0, 1)) - truth[bx].mean(0)) / scale
            left = _cf(((corrected[ix] - mu) / scale).reshape(-1, 167), omega)
            right = _cf((truth[bx] - mu) / scale, omega)
            differences = {k: left[k] - right[k] for k in left}
            record = dict(role_id=r['id'], scope_id=scope['id'], scope_kind=_kind(scope),
                target=r['target'], path='S', arm=arm, held_group=name,
                baseline_kind='unshifted_M8', parent_correspondence=False,
                comparison='group/distribution only; no same-parent S truth',
                predicted_parents=len(ix), target_parents=len(bx),
                CF_RMSE=float((differences['real'].square() + differences['imag'].square()).mean().sqrt()),
                centered_CF_RMSE=float((differences['centered_real'].square()
                                       + differences['centered_imag'].square()).mean().sqrt()),
                frequency_source='frozen-scope-C48-only', true_class_margin=None,
                true_class_margin_NA_reason='S distribution-only diagnostic')
            for name_block, (lo, hi) in alignment.BLOCKS.items():
                record['standard_' + name_block + '_group_mean_RMSE'] = float(mean_error[lo:hi].square().mean().sqrt())
                record['raw_' + name_block + '_group_mean_RMSE'] = float((mean_error[lo:hi] * scale[lo:hi]).square().mean().sqrt())
            rows.append(record)
    return rows


def score_predictions(r, scope, *, replay_probe_risk=True, oracle=False):
    guard(); _registered(r, scope)
    root = _directory(r, scope)
    complete = root / 'complete.json'
    if fs(complete).exists():
        sealed(complete)
        return read(root / 'summary.json')
    started = time.perf_counter()
    barrier = root / 'predictions-complete.json'
    receipt = sealed(barrier)
    require(receipt['role_id'] == r['id'] and receipt['scope_id'] == scope['id'], 'PAD1 scoring seal ownership')
    prediction = artifact(root / 'predictions.pt')
    require(prediction['version'] == VERSION and prediction['scope'] == scope
            and prediction['role_id'] == r['id'], 'PAD1 scoring own prediction payload')
    # Probe authentication and any original-risk audit occur before held truth
    # is decoded; no score may choose or fit this frozen probe.
    frozen_probe = probe.load(r, scope, prediction['coordinates'], replay_risk=replay_probe_risk) \
        if _kind(scope) == 'content' else None
    if frozen_probe is not None:
        write(root / 'probe-audit.json', frozen_probe['provenance'])
    vectors, truth = _vectors(r, scope, prediction, barrier)
    meta = pd.DataFrame(prediction['paths']['T']['metadata'])
    raw = prediction['paths']['T']['raw_views']
    scale = prediction['coordinates']['scale']
    costs, parents, audits, tasks, task_parents, margins = [], [], [], [], [], []
    for arm in alignment.HEADS:
        for name, ix in _indices(_groups(meta, scope)):
            guard()
            key = dict(role_id=r['id'], target=r['target'], scope_id=scope['id'],
                scope_kind=_kind(scope), arm=arm, path='T', held_group=name)
            selected = meta.iloc[ix].reset_index(drop=True)
            d = prediction['corrections'][arm]['T']['d'][ix]
            new_costs, new_parents, audit = alignment.evaluate_group(selected,
                vectors[arm]['error_standard'][ix], d, raw[ix], scale, key, oracle=oracle)
            costs.extend(new_costs); parents.extend(new_parents); audits.append(audit)
            if frozen_probe is not None:
                ct, cp, cm = probe.score_group(selected, raw[ix], truth[ix], d,
                    prediction['coordinates'], frozen_probe, key)
                tasks.extend(ct); task_parents.extend(cp); margins.extend(cm)
    expected = 3 * (4 * 4 ** 2 if _kind(scope) == 'content' else 16 ** 2)
    require(len(costs) == expected and len(parents) == 48,
            'PAD1 exact recipient/donor and separate zero-reference row counts')
    require(len(tasks) == (expected if frozen_probe is not None else 0), 'PAD1 lawful task matrix coverage')
    tables = {'target-parent-costs': pd.DataFrame(costs), 'target-parent-summary': pd.DataFrame(parents),
        'source-distribution-diagnostics': pd.DataFrame(_source_distribution(r, scope, prediction, truth)),
        'head-activity': pd.DataFrame(prediction['branch_contributions'])}
    if frozen_probe is not None:
        tables.update({'target-task-costs': pd.DataFrame(tasks), 'target-task-parent-summary': pd.DataFrame(task_parents),
                       'target-task-margins': pd.DataFrame(margins)})
    files = [barrier, root / 'predictions.pt', root / 'predictions.json', root / 'recipient-donor-registration.parquet']
    for name, frame in tables.items():
        path = root / (name + '.parquet'); save(frame, path); files.append(path)
    write(root / 'alignment-audits.json', dict(passed=True, groups=audits))
    files.append(root / 'alignment-audits.json')
    if frozen_probe is not None:
        files.append(root / 'probe-audit.json')
    summary = dict(passed=True, version=VERSION, role_id=r['id'], scope_id=scope['id'],
        scope_kind=_kind(scope), target=r['target'], heads=3, baseline_kind='unshifted_M8',
        parent_cost_rows=len(costs), parent_rows=len(parents), task_cost_rows=len(tasks),
        margin_rows=len(margins), source_distribution_rows=len(tables['source-distribution-diagnostics']),
        true_post_parents=16, paired_path='P/T', S_parent_correspondence=False,
        PP_absolute_status='NA_no_scope_PP_shift', business_task_status='NA' if frozen_probe is None else 'available',
        probe_reused=frozen_probe is not None, new_probe_fits=0, new_head_fits=0, new_generation=0,
        original_probe_risk_recomputed=bool(frozen_probe is not None
            and frozen_probe['provenance']['original_risk_recomputed']),
        H_pre_reads=0, H_post_reads=0, target_U_training_numeric_reads=0, full_C_delta_used=False,
        seconds=time.perf_counter() - started,
        outputs={name: rel(root / (name + '.parquet')) for name in tables})
    write(root / 'summary.json', summary); files.append(root / 'summary.json')
    seal(complete, files, version=VERSION, role_id=r['id'], scope_id=scope['id'],
        parent_cost_rows=len(costs), task_cost_rows=len(tasks), H_reads=0,
        target_U_training_numeric_reads=0, baseline_kind='unshifted_M8')
    return summary


def run_scope(r, scope, *, replay_probe_risk=True, oracle=False):
    prepare_predictions(r, scope)
    return score_predictions(r, scope, replay_probe_risk=replay_probe_risk, oracle=oracle)


def synthetic_test():
    a, p = alignment.synthetic_test(), probe.synthetic_test()
    require(a['passed'] and p['passed'], 'PAD1 synthetic alignment/probe algebra')
    return dict(passed=True, alignment=a, probe=p, data_reads=0, new_fits=0,
                H_reads=0, target_U_training_numeric_reads=0)


predict = prepare_predictions
score = score_predictions
run = run_scope
