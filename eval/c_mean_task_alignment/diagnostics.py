"""Post-seal, independent-M64 checks on legal C only; never model selection.

The generator remains C-content-out.  The teacher and delta were fitted using
C, so an independent random cloud is a Monte Carlo check, not new test data.
"""
from common import *
import c_oof
import task_response
from align import load_deltas
from latent_cloud import make_visit, summarize_clouds
from kernel_adapter import audit_pool_scope


VERSION = 'CMA1-C-independent-M64-diagnostic-v1'
METHODS = ['L-P', 'P-Align', 'P-GroupAlign', 'L-G', 'G-Align']
BLOCKS = task_response.BLOCKS


def _root(r):
    return OUT/'C-diagnostics/per-role'/r['id']


def _key(cloud):
    return str(cloud['content_token']), str(cloud['local_visit'])


def _label_map(r):
    # Labels are a scoring-only C metadata read, not part of delta learning.
    data = package(r, 'C-post', 'train', columns=['content_id', 'label_id'])
    require(set(data.content_id) == set(r['C_contents']) and
            data.groupby('content_id').label_id.nunique().eq(1).all(),
            'C diagnostic business metadata scope changed')
    mapping = {token('pq-content:', content): LABELS.index(label)
               for content, label in data.groupby('content_id').label_id.first().items()}
    require(all(value not in r['missing'] for value in mapping.values()),
            'C diagnostic tried to score a forbidden target U business')
    return mapping


def _clouds(r, kind):
    """Load accepted OOF pools, read held pre only, and draw a new M64 cloud."""
    result, provenance = [], []
    for fold in c_oof._folds(r):
        guard()
        pool_path = c_oof.directory(r)/kind/('fold-'+str(fold['index']))/'kernel/pool.pt'
        pool = artifact(pool_path)
        scope = audit_pool_scope(pool, fold['train_tokens'], fold['held_tokens'])
        held, _ = c_oof._frames(r, kind, fold['held_tokens'], held=True)
        key = 'CMA1-C4-v1|'+r['id']+'|fold='+str(fold['index'])
        entries = []
        for _, frame in held.groupby('local_visit', sort=True):
            guard()
            cloud = make_visit(pool, frame.reset_index(drop=True), M_SCORE,
                               'CMA1-C-score', key)
            require(cloud['content_token'] in fold['held_tokens'] and
                    cloud['views'] == 64 and cloud['purpose'] == 'CMA1-C-score' and
                    cloud['key'] == key and cloud['zero_replay']['passed'],
                    'Independent C score cloud provenance changed')
            cloud['held_fold'] = int(fold['index'])
            result.append(cloud)
            entries.append(dict(content_token=cloud['content_token'],
                local_visit=cloud['local_visit'], connections=cloud['connections'],
                donor_index_sha256=cloud['audit']['visits'][0]['donor_index_sha256'],
                zero_replay=cloud['zero_replay']))
        provenance.append(dict(kind=kind, fold=fold['index'], pool=rel(pool_path),
            pool_sha256=sha(pool_path), scope_audit=scope, purpose='CMA1-C-score',
            key=key, M=M_SCORE, visits=entries))
        del pool
    require(len(result) == 4*len(r['C_contents']) and
            len(set(_key(cloud) for cloud in result)) == len(result),
            'C diagnostic cloud coverage mismatch')
    return result, provenance


def _real_scores(response, labels):
    model = response['teacher']['model']
    raw = response['real_raw']
    with torch.no_grad():
        logits = ((raw-model['mu'])/model['scale'])@model['weight'].T+model['bias']
        score = logits@response['q']
        y = torch.as_tensor([labels[c] for c, _ in response['real_keys']],
                            device=device(), dtype=torch.long)
        ce = -logits.log_softmax(1).gather(1, y[:, None]).flatten()
    groups = {}
    for content in sorted(set(c for c, _ in response['real_keys'])):
        ix = [i for i, (c, _) in enumerate(response['real_keys']) if c == content]
        require(len(ix) == 4, 'C diagnostic real content lost a repeat')
        values = score[ix]
        groups[content] = dict(ce=ce[ix].mean(), score=values.mean(0),
            raw=raw[ix].mean(0), constant=(values-values.mean(0)).square().sum(1).mean()/5.)
    paired = ({key: dict(ce=ce[i], score=score[i], raw=raw[i])
               for i, key in enumerate(response['real_keys'])}
              if response['mode'] == 'paired' else None)
    return groups, paired


def _score_method(r, method, values, clouds, response, labels, paired_reference=None):
    """Pure scoring of an already fixed correction on a shared M64 cloud."""
    model, q = response['teacher']['model'], response['q']
    require(values.shape == (len(clouds), M_SCORE, 167) and
            values.dtype == torch.float64 and values.is_cuda and torch.isfinite(values).all(),
            'C diagnostic candidate values invalid')
    groups, own_paired = _real_scores(response, labels)
    paired = paired_reference if paired_reference is not None else own_paired
    rows = []
    with torch.no_grad():
        logits = ((values-model['mu'])/model['scale'])@model['weight'].T+model['bias']
        score = logits@q
        mean_score = score.mean(1)
        mean_logits = logits.mean(1)
        centered = score-mean_score[:, None]
        covariance = torch.einsum('vmi,vmj->vij', centered, centered)/M_SCORE
        variance = covariance.diagonal(dim1=-2, dim2=-1).sum(1)/5.
        targets, raw_targets = response['targets'], response['raw_targets']
        mean_mse = (mean_score-targets).square().sum(1)/5.
        draw_mse = (score-targets[:, None]).square().sum(2).mean(1)/5.
        identity = (draw_mse-mean_mse-variance).abs()
        require((identity <= 1e-10*(1+draw_mse.abs())).all(),
                'C diagnostic mean/variance decomposition failed')
        y = torch.as_tensor([labels[cloud['content_token']] for cloud in clouds],
                            device=device(), dtype=torch.long)
        draw_ce = -logits.log_softmax(2).gather(2,
            y[:, None, None].expand(-1, M_SCORE, 1)).squeeze(2)
        ce_mean_logits = -mean_logits.log_softmax(1).gather(1, y[:, None]).flatten()
        expected_ce = draw_ce.mean(1)
        jensen = expected_ce-ce_mean_logits
        require((jensen >= -1e-10*(1+expected_ce.abs())).all(),
                'C diagnostic unexpected negative Jensen gap')
        scaled_error = (values-raw_targets[:, None])/model['scale']
        block_errors = {name: scaled_error[:, :, lo:hi]@model['weight'][:, lo:hi].T@q
                        for name, (lo, hi) in BLOCKS.items()}
        require((sum(block_errors.values())-(score-targets[:, None])).abs().max()
                <= 1e-9*(1+score.abs().max()), 'C diagnostic block error sum failed')
        grams = {}
        variance_grams = {}
        expected_grams = {}
        for left in BLOCKS:
            for right in BLOCKS:
                a, b = block_errors[left], block_errors[right]
                am, bm = a.mean(1), b.mean(1)
                grams[(left, right)] = (am*bm).sum(1)/5.
                expected_grams[(left, right)] = (a*b).sum(2).mean(1)/5.
                variance_grams[(left, right)] = ((a-am[:, None])*(b-bm[:, None])).sum(2).mean(1)/5.
        gram_error = (sum(grams.values())-mean_mse).abs()
        var_gram_error = (sum(variance_grams.values())-variance).abs()
        require((gram_error <= 1e-10*(1+mean_mse.abs())).all() and
                (var_gram_error <= 1e-10*(1+variance.abs())).all(),
                'C diagnostic H/T/Q Gram decomposition failed')
        # Complete the unchanged row arithmetic on CUDA, then transfer one
        # compact matrix.  Millions of per-cell float(cuda_scalar) calls would
        # otherwise serialize an already-completed diagnostic unnecessarily.
        group_scores = torch.stack([groups[cloud['content_token']]['score'] for cloud in clouds])
        real_content_ce = torch.stack([groups[cloud['content_token']]['ce'] for cloud in clouds])
        columns = dict(mean_response_mse=mean_mse, expected_draw_response_mse=draw_mse,
            score_variance=variance, mean_variance_identity_error=identity,
            group_response_mse=(mean_score-group_scores).square().sum(1)/5.,
            group_constant=torch.stack([groups[cloud['content_token']]['constant'] for cloud in clouds])
                if response['mode'] == 'group' else torch.zeros_like(mean_mse),
            mean_score_norm=mean_score.square().sum(1).sqrt(),
            target_score_norm=targets.square().sum(1).sqrt(),
            expected_generated_CE=expected_ce, mean_logits_CE=ce_mean_logits,
            real_content_mean_CE=real_content_ce, B_content=ce_mean_logits-real_content_ce,
            J=jensen, CE_gap_content=expected_ce-real_content_ce, CE_max=draw_ce.max(1).values,
            expected_accuracy=logits.argmax(2).eq(y[:, None]).to(torch.float64).mean(1),
            mean_logits_correct=mean_logits.argmax(1).eq(y).to(torch.float64),
            mean_gram_replay_error=gram_error, variance_gram_replay_error=var_gram_error)
        if paired is not None:
            require(all(_key(cloud) in paired for cloud in clouds),
                    'C paired diagnostic lost visit alignment')
            paired_score = torch.stack([paired[_key(cloud)]['score'] for cloud in clouds])
            paired_ce = torch.stack([paired[_key(cloud)]['ce'] for cloud in clouds])
            columns.update(paired_response_mse=(mean_score-paired_score).square().sum(1)/5.,
                real_paired_CE=paired_ce, B_paired=ce_mean_logits-paired_ce,
                CE_gap_paired=expected_ce-paired_ce)
        for j in range(5):
            columns['mean_score_'+str(j)] = mean_score[:, j]
            columns['target_score_'+str(j)] = targets[:, j]
            for k in range(5):
                columns['score_cov_'+str(j)+str(k)] = covariance[:, j, k]
        for left in BLOCKS:
            for right in BLOCKS:
                suffix = left+'__'+right
                columns['mean_error_gram_'+suffix] = grams[(left, right)]
                columns['expected_error_gram_'+suffix] = expected_grams[(left, right)]
                columns['score_variance_gram_'+suffix] = variance_grams[(left, right)]
        names = list(columns)
        cpu_values = torch.stack([columns[name] for name in names], 1).detach().cpu().numpy()
        for i, cloud in enumerate(clouds):
            content, visit = _key(cloud)
            row = dict(role_id=r['id'], scope=r['kind'], role_target=r.get('role_target', r['target']),
                target=r['target'], group=r['group'], method=method,
                target_mode=response['mode'], subset='C', content_token=content,
                local_visit=visit, label_id=LABELS[labels[content]], truth=int(labels[content]),
                fold=int(cloud['held_fold']), M=M_SCORE, score_dimensions=5)
            row.update({name: float(cpu_values[i, j]) for j, name in enumerate(names)})
            row['mean_logits_correct'] = bool(row['mean_logits_correct'])
            rows.append(row)
    return rows


def _role(r):
    directory = _root(r)
    marker = directory/'complete.json'
    model_seal = OUT/'manifests/all-models-seal.json'
    source_signature = dict(version=VERSION, role_id=r['id'], M=M_SCORE,
        all_models_sha256=sha(model_seal),
        alignment_sha256=sha(OUT/'alignment'/r['id']/'complete.json'),
        C_oof_sha256=sha(c_oof.directory(r)/'complete.json'))
    if marker.exists():
        previous = verify_seal(marker)
        require(previous.get('source_signature') == source_signature,
                'C diagnostic accepted role provenance changed')
        return previous
    started = time.perf_counter()
    fit_clouds = c_oof.prepare(r)
    deltas = load_deltas(r)
    labels = _label_map(r)
    responses = {
        'P-paired': task_response.build(r, fit_clouds['P'], 'P', 'paired'),
        'P-group': task_response.build(r, fit_clouds['P'], 'P', 'group'),
        'G-group': task_response.build(r, fit_clouds['G'], 'G', 'group')}
    _, paired_reference = _real_scores(responses['P-paired'], labels)
    all_rows, provenance, decoder_provenance = [], [], {}
    for kind in ['P', 'G']:
        guard()
        score_clouds, audit = _clouds(r, kind)
        provenance.extend(audit)
        lookup = {_key(cloud): cloud for cloud in score_clouds}
        response0 = responses[kind+'-'+('paired' if kind == 'P' else 'group')]
        reference_keys = [_key(cloud) for cloud in response0['clouds']]
        require(set(lookup) == set(reference_keys), 'M8/M64 C pre visits differ')
        score_clouds = [lookup[key] for key in reference_keys]
        methods = ['L-P', 'P-Align', 'P-GroupAlign'] if kind == 'P' else ['L-G', 'G-Align']
        values = torch.stack([torch.zeros(12, device=device(), dtype=torch.float64)
                              if name in ('L-P', 'L-G') else deltas[name] for name in methods])
        summaries, decoder = summarize_clouds(score_clouds, values)
        require(all(a.get('feasible', True) for a in decoder),
                'Accepted C correction cannot decode the fixed independent score cloud')
        for index, method in enumerate(methods):
            decoder_provenance[method] = decoder[index]
            response = responses['P-group'] if method == 'P-GroupAlign' else response0
            rows = _score_method(r, method, summaries[index], score_clouds,
                                 response, labels, paired_reference if kind == 'P' else None)
            shrinkage = float(values[index].square().sum()/12.)
            for row in rows:
                row.update(delta_shrinkage=shrinkage,
                    optimizable_loss_M64=row['mean_response_mse']+shrinkage,
                    original_loss_M64=row['mean_response_mse']+shrinkage+row['group_constant'])
            all_rows.extend(rows)
        del summaries, score_clouds
    visits = pd.DataFrame(all_rows)
    require(len(visits) == 5*4*len(r['C_contents']) and
            not visits.duplicated(['method', 'content_token', 'local_visit']).any(),
            'C diagnostic complete five-method coverage failed')
    # Equal visits are also equal contents: every content retains four repeats.
    numeric = [name for name in visits.select_dtypes(include=[np.number]).columns
               if name not in ('truth', 'fold', 'M', 'score_dimensions')]
    summaries = []
    for method, data in visits.groupby('method', sort=False):
        summary = {name: float(data[name].mean()) for name in numeric if data[name].notna().any()}
        summary.update(role_id=r['id'], scope=r['kind'], role_target=r.get('role_target', r['target']),
            target=r['target'], group=r['group'], method=method,
            target_mode=data.target_mode.iloc[0], subset='C', M=M_SCORE,
            visits=len(data), contents=data.content_token.nunique())
        summaries.append(summary)
    paths = [directory/'per-visit.parquet', directory/'summary.parquet', directory/'provenance.json']
    save(visits, paths[0]); save(pd.DataFrame(summaries), paths[1])
    write(paths[2], dict(version=VERSION, role_id=r['id'], M=M_SCORE,
        source_signature=source_signature, clouds=provenance,
        method_decoder_audits=decoder_provenance,
        teachers={key: dict(path=value['teacher']['path'], sha256=value['teacher']['sha256'])
                  for key, value in responses.items()},
        scoring_only=True, new_model_fits=0, independent_purpose='CMA1-C-score',
        fit_purpose='CMA1-C-fit', actual_H_reads=0, source_query_reads=0,
        target_U_training_numeric_reads=0, teacher_C_seen=True,
        calibration_C_seen=True, independent_content_validation=False,
        B_content_definition='CE(mean logits)-mean real C-post CE within the same content',
        J_definition='mean draw CE-CE(mean logits)',
        paired_columns='P clouds only; G never receives a paired post visit'))
    return seal(marker, paths, source_signature=source_signature, methods=METHODS,
                rows=len(visits), seconds=time.perf_counter()-started,
                scoring_only=True, new_model_fits=0)


def run_C_diagnostics():
    """Score every sealed role on legal C M64 clouds; no fitting or selection."""
    verify_seal(OUT/'manifests/all-models-seal.json')
    c = contract()
    tasks = c['source_tasks']+c['roles']
    require(len(tasks) == 180 and len(set(r['id'] for r in tasks)) == 180,
            'C diagnostic registry must retain 120 source and 60 outer scopes')
    marker = OUT/'C-diagnostics/complete.json'
    if marker.exists():
        previous = verify_seal(marker)
        require(previous.get('version') == VERSION and previous.get('task_ids') == [r['id'] for r in tasks]
                and previous.get('all_models_sha256') == sha(OUT/'manifests/all-models-seal.json'),
                'C diagnostic global seal incompatible')
        return previous
    files, per_role, per_visit = [], [], []
    for r in tasks:
        guard()
        _role(r)
        directory = _root(r)
        files.append(directory/'complete.json')
        per_role.append(pd.read_parquet(directory/'summary.parquet'))
        per_visit.append(pd.read_parquet(directory/'per-visit.parquet'))
        progress('CMA1_C_M64_scored', role_id=r['id'], completed=len(files), scopes=180)
    role = pd.concat(per_role, ignore_index=True)
    visits = pd.concat(per_visit, ignore_index=True)
    require(len(role) == 900 and len(visits) == 48000,
            'C diagnostic final M64 coverage changed')
    excluded = {'M', 'visits', 'contents'}
    metrics = [name for name in role.select_dtypes(include=[np.number]).columns if name not in excluded]
    summary = []
    # Never mix the different source/outer resource scopes into one average.
    for keys, values in [('overall', ['scope', 'method', 'target_mode']),
                         ('deployment', ['scope', 'target', 'method', 'target_mode']),
                         ('role_target', ['scope', 'role_target', 'method', 'target_mode'])]:
        for group, data in role.groupby(values, sort=False):
            row = dict(zip(values, group if isinstance(group, tuple) else [group]))
            row.update({name: float(data[name].mean()) for name in metrics if data[name].notna().any()})
            row.update(summary_level=keys, subset='C', tasks=len(data), M=M_SCORE,
                       averaging='task-equal within scope; visits/content-equal within each task')
            summary.append(row)
    paths = [OUT/'C-diagnostics/per-role.parquet', OUT/'C-diagnostics/per-visit.parquet',
             OUT/'C-diagnostics/summary.parquet']
    save(role, paths[0]); save(visits, paths[1]); save(pd.DataFrame(summary), paths[2])
    return seal(marker, [*files, *paths], version=VERSION, task_ids=[r['id'] for r in tasks],
        source_tasks=120, outer_roles=60, role_methods=900, visit_rows=48000, M=M_SCORE,
        all_models_sha256=sha(OUT/'manifests/all-models-seal.json'),
        scoring_only=True, used_to_select_delta=False, new_model_fits=0,
        actual_H_reads=0, source_query_reads=0, target_U_training_numeric_reads=0,
        independent_content_validation=False)
