"""Post-seal CMA1 source diagnostics and full H evaluation, never model fitting."""
from common import *
from linear import predict, load_endpoint
import numpy as np
import pandas as pd
import torch

NAMES = ['S', 'Raw', 'L-P', 'L-G', 'P-Align', 'P-GroupAlign', 'G-Align']
COMPARISONS = [('P-Align', a) for a in ['L-P', 'S', 'Raw', 'P-GroupAlign', 'G-Align']]
SOURCE_CELLS = [('R','R'), ('P','R'), ('P','P'), ('G','R'), ('G','G'),
    ('P-Align','R'), ('P-Align','P-Align'), ('P-Align','P'),
    ('P-GroupAlign','R'), ('P-GroupAlign','P-GroupAlign'),
    ('G-Align','R'), ('G-Align','G-Align')]


def f1(cm):
    diag = np.diagonal(cm, axis1=-2, axis2=-1)
    den = cm.sum(-1)+cm.sum(-2)
    return np.divide(2*diag, den, out=np.zeros_like(diag, dtype=float), where=den > 0)


def statistic(cms):
    # [bootstrap, deployment, mask, endpoint, true, predicted]
    fs = f1(cms)
    values = [fs[:,:,g,:,:][..., ids].mean(-1) for g, ids in enumerate(MASKS.values())]
    return np.stack(values, axis=2).mean((1, 2))


def _deltas(r):
    # A single public integration point; never select or optimize at prediction.
    from align import load_deltas
    ds = load_deltas(r)
    require(set(ds) == set(NEW_ARMS), 'CMA1 all corrections must seal before prediction')
    return ds


def _predict_frame(model, data):
    with torch.no_grad():
        logits = predict(model, tensor(data[POS])); logp = logits.log_softmax(1); prob = logp.exp()
    out = data[[c for c in ['visit_id', 'view'] if c in data]].copy()
    if 'view' not in out: out['view'] = 0
    out['prediction'] = prob.argmax(1).cpu().numpy()
    for j in range(6):
        out[f'logit{j}'] = logits[:,j].cpu().numpy()
        out[f'logp{j}'] = logp[:,j].cpu().numpy()
        out[f'p{j}'] = prob[:,j].cpu().numpy()
    return out


def predict_outer():
    done = OUT/'outer/predictions/complete.json'
    if done.exists(): return verify_seal(done)
    verify_seal(OUT/'manifests/all-models-seal.json'); rows = []
    for r in contract()['roles']:
        guard(); q = old_frame(OLD/'packages'/r['id']/'H-post.parquet', 'H-query')
        require(len(q) == 24 and q.visit_id.is_unique and 'label_id' not in q,
                'CMA1 H post-only query schema')
        for arm in NAMES:
            a = _predict_frame(load_endpoint(r, arm), q)
            a['role_id'], a['target'], a['group'], a['arm'] = r['id'], r['target'], r['group'], arm
            rows.append(a)
        progress('CMA1_H_predicted', role_id=r['id'])
    d = pd.concat(rows, ignore_index=True)
    require(len(d) == 10080 and not d.duplicated(['role_id','arm','visit_id']).any(),
            'CMA1 seven-arm H predictions complete')
    path = OUT/'outer/predictions/visits.parquet'; save(d, path)
    return seal(done, [path], rows=10080, logical_endpoints=420, H_pre_reads=0, labels_read=False)


def _scored(d):
    d = d.copy(); d['truth'] = truths(d)
    y = d.truth.to_numpy(int)
    p = d[[f'p{j}' for j in range(6)]].to_numpy()
    lp = d[[f'logp{j}' for j in range(6)]].to_numpy()
    require(np.isfinite(lp).all() and np.isfinite(p).all() and
            abs(p.sum(1)-1).max() < 1e-12, 'CMA1 finite normalized model probabilities')
    d['CE'] = -lp[np.arange(len(d)), y]
    d['Brier'] = ((p-np.eye(6)[y])**2).sum(1)
    d['correct'] = d.prediction.eq(d.truth); d['confidence'] = p.max(1)
    return d


def _metrics(a, missing, mass=None):
    mass = np.ones(len(a)) if mass is None else np.asarray(mass, float)
    cm = np.bincount(6*a.truth.to_numpy(int)+a.prediction.to_numpy(int),
        weights=mass, minlength=36).reshape(6,6)
    fs = f1(cm); covered = [j for j in range(6) if j not in missing]
    row = dict(F1_all=float(fs.mean()), F1_U=float(fs[missing].mean()), F1_C=float(fs[covered].mean()),
        CE=float(np.average(a.CE, weights=mass)), Brier=float(np.average(a.Brier, weights=mass)),
        accuracy=float(np.average(a.correct, weights=mass)))
    for is_u, suffix in [(True,'U'), (False,'C')]:
        ix = a.is_U.to_numpy(bool) == is_u; x = a.iloc[np.flatnonzero(ix)]; w = mass[ix]
        require(len(x) > 0, 'CMA1 U/C score support missing')
        row['CE_'+suffix] = float(np.average(x.CE, weights=w))
        row['Brier_'+suffix] = float(np.average(x.Brier, weights=w))
        row['errors_'+suffix] = float(np.sum(w*(~x.correct.to_numpy(bool))))
        wrong = ~x.correct.to_numpy(bool)
        row['wrong_confidence_'+suffix] = float(np.average(x.confidence.to_numpy()[wrong], weights=w[wrong])) if wrong.any() else 0.
        row['CE_max_'+suffix] = float(x.CE.max())
    return row, cm


def score_outer():
    done = OUT/'outer/scores/complete.json'
    if done.exists(): return verify_seal(done)
    verify_seal(OUT/'outer/predictions/complete.json'); labs = []
    for r in contract()['roles']:
        q = old_frame(OLD/'packages'/r['id']/'H-label.parquet', 'H-score').copy()
        q['role_id'] = r['id']; labs.append(q)
    d = pd.read_parquet(OUT/'outer/predictions/visits.parquet').merge(
        pd.concat(labs, ignore_index=True), on=['role_id','visit_id'], validate='many_to_one')
    require(len(d) == 10080 and d.protocol.eq(d.target).all(), 'CMA1 H label routing')
    d = _scored(d); save(d, OUT/'outer/scores/scored-visits.parquet')
    contents = sorted(d.content_id.unique())
    require(len(contents) == 30 and d.visit_id.nunique() == 480, 'CMA1 independent H units')
    cube = np.zeros((4,3,7,30,6,6)); summaries, classes, cms = [], [], []
    for ip, proto in enumerate(PROTOCOLS):
        for ig, group in enumerate(MASKS):
            for ia, arm in enumerate(NAMES):
                a = d[(d.target == proto)&(d.group == group)&(d.arm == arm)]
                require(len(a) == 120 and a.visit_id.is_unique, 'CMA1 five-fold six-class pooling')
                row, cm = _metrics(a, MASKS[group]); fs = f1(cm)
                summaries.append(dict(target=proto, group=group, arm=arm, **row))
                for j in range(6):
                    classes.append(dict(target=proto, group=group, arm=arm, business=LABELS[j],
                        F1=float(fs[j]), recall=float(cm[j,j]/cm[j].sum()) if cm[j].sum() else 0.,
                        precision=float(cm[j,j]/cm[:,j].sum()) if cm[:,j].sum() else 0.,
                        scope='U' if j in MASKS[group] else 'C'))
                    for k in range(6): cms.append(dict(target=proto, group=group, arm=arm, truth=j,
                                                       prediction=k, count=int(cm[j,k])))
                for ic, c in enumerate(contents):
                    x = a[a.content_id == c]; require(len(x) == 4, 'CMA1 four repetitions per content')
                    cube[ip,ig,ia,ic] = np.bincount(6*x.truth.to_numpy(int)+x.prediction.to_numpy(int),
                                                   minlength=36).reshape(6,6)
    summary = pd.DataFrame(summaries)
    numeric = [v for v in summary if v not in ['target','group','arm']]
    overall = summary.groupby('arm')[numeric].mean().reset_index()
    deployments = summary.groupby(['target','arm'])[numeric].mean().reset_index()
    for name, a in [('deployment-mask',summary), ('overall',overall), ('deployments',deployments),
                    ('classes',pd.DataFrame(classes)), ('confusion-cells',pd.DataFrame(cms))]:
        save(a, OUT/'outer/scores'/(name+'.parquet'))
    by_content = d.groupby(['target','group','arm','content_id','label_id','is_U']).agg(
        visits=('visit_id','size'), correct=('correct','sum'), CE=('CE','mean'),
        Brier=('Brier','mean'), confidence=('confidence','mean')).reset_index()
    require(by_content.visits.eq(4).all(), 'CMA1 complete H content-level groups')
    save(by_content, OUT/'outer/scores/contents.parquet')
    save(deployments.loc[deployments.groupby('arm').F1_U.idxmin()], OUT/'outer/scores/worst-deployment.parquet')
    point = statistic(cube.sum(3)[None])[0]
    lookup = overall.set_index('arm').F1_U
    require(max(abs(point[i]-lookup[a]) for i,a in enumerate(NAMES)) < 1e-12,
            'CMA1 registered equal-deployment/mask F1 point replay')
    weights = old_frame(OLD/'scores/bootstrap-content-weights.parquet', 'H-bootstrap')
    require(list(weights) == contents and len(weights) == 10000, 'CMA1 shared content bootstrap')
    w = weights.to_numpy(float); boots = []
    for start in range(0,len(w),250):
        guard(); cm = np.einsum('bc,pgacij->bpgaij', w[start:start+250], cube, optimize=True)
        boots.append(statistic(cm))
    boot = np.concatenate(boots)
    names, contrasts, primary = [], [], []
    for left, right in COMPARISONS:
        name = left+' minus '+right; names.append(name)
        delta = boot[:,NAMES.index(left)]-boot[:,NAMES.index(right)]; contrasts.append(delta)
        lo, hi = np.quantile(delta, [.005,.995]); value = point[NAMES.index(left)]-point[NAMES.index(right)]
        primary.append(dict(comparison=name, point=float(value), lower=float(lo), upper=float(hi), positive=bool(lo > 0)))
    write(OUT/'outer/scores/primary.json', dict(family=5, coverage=.99, nominal_family_coverage=.95,
        comparisons=primary, bootstrap_draws=10000, shared_contents=30,
        conditional_on_fixed_models=True, external_blind_validation=False))
    save(pd.DataFrame(boot, columns=NAMES), OUT/'outer/scores/bootstrap-endpoints.parquet')
    save(pd.DataFrame(np.stack(contrasts,1), columns=names), OUT/'outer/scores/bootstrap-comparisons.parquet')
    flips = []
    candidate = d[d.arm == 'P-Align']
    for ref in ['L-P','S','Raw','P-GroupAlign','G-Align','L-G']:
        a = candidate.merge(d[d.arm == ref], on=['role_id','visit_id'], suffixes=('_a','_b'), validate='one_to_one')
        ff = pd.DataFrame({k:a[k+'_a'] for k in ['target','group','content_id','label_id','is_U']})
        ff['role_id'], ff['visit_id'], ff['reference'] = a.role_id, a.visit_id, ref
        ff['repaired'] = a.correct_a & ~a.correct_b; ff['added_error'] = ~a.correct_a & a.correct_b
        ff['changed'] = a.prediction_a != a.prediction_b
        ff['CE_delta'] = a.CE_a-a.CE_b; ff['Brier_delta'] = a.Brier_a-a.Brier_b
        ff['confidence_delta'] = a.confidence_a-a.confidence_b; flips.append(ff)
    save(pd.concat(flips, ignore_index=True), OUT/'outer/scores/error-flips.parquet')
    pp = deployments[deployments.arm == 'P-Align'].set_index('target')
    cost = {}
    for ref in ['S','L-P']:
        rr = deployments[deployments.arm == ref].set_index('target')
        value = (rr.F1_C-pp.F1_C).to_dict(); avg = float(np.mean(list(value.values())))
        cost[ref] = dict(overall=avg, deployments=value, overall_limit=.01, deployment_limit=.02,
                        passed=avg <= .01 and max(value.values()) <= .02)
    write(OUT/'outer/scores/C-cost.json', dict(primary_reference='S', references=cost,
        passed=cost['S']['passed'], overall=cost['S']['overall'], deployments=cost['S']['deployments'],
        point_practice_screen=True, statistical_noninferiority=False))
    files = [p for p in (OUT/'outer/scores').rglob('*') if p.is_file() and p.name != 'complete.json']
    return seal(done, files, rows=10080, roles=60, independent_contents=30, unique_visits=480,
        main_family=5, H_pre_reads=0, target_U_training_numeric_reads=0)


def _source_frames(r):
    from kernel_adapter import load_full_pool
    from latent_cloud import make_visit, summarize
    q = old_frame(OLD/'packages'/r['id']/'source-query-post.parquet', 'source-query-post')
    require(len(q) == 24 and q.visit_id.is_unique and 'label_id' not in q, 'CMA1 real source query schema')
    out = {'R':q.assign(view=0)}
    for kind in ['P','G']:
        d = old_frame(OLD/'source-predictions'/r['id']/('CC-'+kind+'-V.parquet'), 'source-query-post')
        require(len(d) == 1536 and not d.duplicated(['visit_id','view']).any() and
                set(d.visit_id) == set(q.visit_id), 'CMA1 old source query cloud coverage')
        out[kind] = d
    require(contract().get('source_query_pre_after_global_models_only') is True,
            'CMA1 aligned query-pre scoring not authorized')
    pre = old_frame(OLD/'packages'/r['id']/'source-query-pre.parquet', 'source-query-generate')
    require(pre.visit_id.nunique() == 24 and set(pre.visit_id) == set(q.visit_id)
            and set(['local_visit','content_token',*ATOMIC]) <= set(pre), 'CMA1 sealed source-query-pre schema')
    deltas = _deltas(r)
    parts = {arm: [] for arm in NEW_ARMS}
    for kind, arms in [('P',NEW_ARMS[:2]), ('G',NEW_ARMS[2:])]:
        pool = load_full_pool(r, kind)
        for visit, g in pre.groupby('local_visit', sort=True):
            guard(); g = g.reset_index(drop=True)
            cloud = make_visit(pool, g, M_SCORE, 'offline-score', r['id'])
            reference = out[kind][out[kind].visit_id.eq(g.visit_id.iloc[0])].sort_values('view')
            require(len(reference) == M_SCORE and
                    np.array_equal(reference.view.to_numpy(), np.arange(M_SCORE)) and
                    torch.equal(cloud['features0'], tensor(reference[POS])),
                    'CMA1 offline query cloud must exactly replay frozen original draw views')
            for arm in arms:
                z = summarize(cloud, deltas[arm]); a = pd.DataFrame(z.detach().cpu().numpy(), columns=POS)
                a['visit_id'], a['view'] = g.visit_id.iloc[0], np.arange(M_SCORE)
                parts[arm].append(a)
    for arm in NEW_ARMS:
        out[arm] = pd.concat(parts[arm], ignore_index=True)
        require(len(out[arm]) == 1536 and set(out[arm].visit_id) == set(q.visit_id),
                'CMA1 corrected source query coverage')
    return out


def predict_source():
    done = OUT/'source/predictions/complete.json'
    if done.exists(): return verify_seal(done)
    verify_seal(OUT/'manifests/all-models-seal.json'); files = []
    for r in contract()['source_tasks']:
        guard(); path = OUT/'source/predictions/tasks'/r['id']/'visits.parquet'
        response = path.with_name('fixed-teacher.parquet'); gram = path.with_name('block-response.parquet')
        meta = path.with_suffix('.json')
        if meta.exists():
            m = read(meta)
            for p in [path,response,gram]: checked(p,m['files'][rel(p)],'CMA1-source-prediction-resume')
            files.extend([path,response,gram,meta]); continue
        frames = _source_frames(r); predictions = []
        for material, domain in SOURCE_CELLS:
            a = _predict_frame(load_endpoint(r, material), frames[domain])
            a['material'], a['domain'] = material, domain; predictions.append(a)
        d = pd.concat(predictions, ignore_index=True)
        require(len(d) == 9360, 'CMA1 twelve source readout cells')
        save(d,path)
        teacher = old_artifact(OLD/'models/probe'/r['id']/'S.pt', 'source-fixed-teacher-diagnostic')
        rr = frames['R'].set_index('visit_id'); teachers, grams = [], []
        for domain, a in frames.items():
            t = _predict_frame(teacher,a); t['domain'] = domain; teachers.append(t)
            for visit, one in a.groupby('visit_id', sort=True):
                mean = tensor(one[POS]).mean(0); real = tensor(rr.loc[visit,POS].to_numpy(float))
                diff = mean-real; pieces = []
                for lo,hi in [(0,96),(96,107),(107,167)]:
                    s = (diff[lo:hi]/teacher['scale'][lo:hi])@teacher['weight'][:,lo:hi].T
                    pieces.append(s-s.mean())
                delta = sum(pieces); matrix = torch.stack(pieces)@torch.stack(pieces).T
                raw = tensor(one[POS])
                record = dict(visit_id=visit, domain=domain, score_mean_squared=float(delta.square().sum()/5),
                    raw_squared_error=float((mean-real).square().mean()),
                    draw_feature_variance=float((raw-mean).square().mean()),
                    mean_L2=float((mean-real).norm()),
                    H_energy=float(matrix[0,0]/5),T_energy=float(matrix[1,1]/5),Q_energy=float(matrix[2,2]/5),
                    HT_cross=float(2*matrix[0,1]/5),HQ_cross=float(2*matrix[0,2]/5),TQ_cross=float(2*matrix[1,2]/5))
                for block,(lo,hi) in zip(['H','T','Q'],[(0,96),(96,107),(107,167)]):
                    record[block+'_raw_MSE'] = float((mean[lo:hi]-real[lo:hi]).square().mean())
                require(abs(record['score_mean_squared']-sum(record[k] for k in
                    ['H_energy','T_energy','Q_energy','HT_cross','HQ_cross','TQ_cross'])) <=
                    1e-10*(1+abs(record['score_mean_squared'])),
                    'CMA1 exact H/T/Q score error decomposition')
                grams.append(record)
        save(pd.concat(teachers,ignore_index=True),response); save(pd.DataFrame(grams),gram)
        write(meta, dict(passed=True, task_id=r['id'], rows=9360, cells=12, labels_read=False,
            files={rel(p):sha(p) for p in [path,response,gram]}))
        files.extend([path,response,gram,meta]); progress('CMA1_source_predicted', task_id=r['id'])
    return seal(done, files, tasks=120, cells_per_task=12, prediction_rows=1123200,
                source_query_pre_offline_only=True, query_labels_read=False)


def score_source():
    done = OUT/'source/scores/complete.json'
    if done.exists(): return verify_seal(done)
    verify_seal(OUT/'source/predictions/complete.json')
    records, flips, teacher_records, gram_records, files = [], [], [], [], []
    classes, contents = [], []
    for r in contract()['source_tasks']:
        guard(); prefix = OUT/'source/predictions/tasks'/r['id']
        labels = old_frame(OLD/'packages'/r['id']/'source-query-label.parquet', 'source-score').copy()
        labels['is_U'] = truths(labels).astype(int); labels['is_U'] = labels.is_U.isin(r['missing'])
        data = pd.read_parquet(prefix/'visits.parquet').merge(labels,on='visit_id',validate='many_to_one')
        data = _scored(data); data['mass'] = np.where(data.domain.eq('R'),1.,1/64)
        data['role_id'],data['role_target'],data['query_deployment'],data['group'] = (
            r['id'],r['role_target'],r['query_deployment'],r['group'])
        for (material,domain),a in data.groupby(['material','domain'], sort=True):
            row,cm = _metrics(a,r['missing'],a.mass.to_numpy())
            records.append(dict(role_id=r['id'],role_target=r['role_target'],
                query_deployment=r['query_deployment'],group=r['group'], material=material,domain=domain,**row))
            fs=f1(cm)
            for k in range(6):
                aa=a[a.truth==k]
                classes.append(dict(role_id=r['id'],role_target=r['role_target'],
                    query_deployment=r['query_deployment'],group=r['group'],material=material,domain=domain,
                    business=LABELS[k],is_U=k in r['missing'],F1=float(fs[k]),
                    recall=float(cm[k,k]/cm[k].sum()) if cm[k].sum() else 0.,
                    precision=float(cm[k,k]/cm[:,k].sum()) if cm[:,k].sum() else 0.,
                    CE=float(np.average(aa.CE,weights=aa.mass)),
                    Brier=float(np.average(aa.Brier,weights=aa.mass))))
            for content,aa in a.groupby('content_id',sort=True):
                contents.append(dict(role_id=r['id'],role_target=r['role_target'],
                    query_deployment=r['query_deployment'],group=r['group'],material=material,domain=domain,
                    content_id=content,label_id=aa.label_id.iloc[0],is_U=bool(aa.is_U.iloc[0]),
                    accuracy=float(np.average(aa.correct,weights=aa.mass)),
                    CE=float(np.average(aa.CE,weights=aa.mass)),Brier=float(np.average(aa.Brier,weights=aa.mass))))
        real = data[data.domain == 'R']
        for candidate in NEW_ARMS:
            for ref in ['R','P','G']:
                a = real[real.material == candidate].merge(real[real.material == ref],
                    on='visit_id',suffixes=('_a','_b'),validate='one_to_one')
                f = pd.DataFrame({k:a[k+'_a'] for k in ['role_id','role_target','query_deployment','group','content_id','label_id','is_U']})
                f['visit_id'],f['candidate'],f['reference'] = a.visit_id,candidate,ref
                f['repaired'] = a.correct_a & ~a.correct_b; f['added_error'] = ~a.correct_a & a.correct_b
                f['CE_delta'],f['Brier_delta'] = a.CE_a-a.CE_b,a.Brier_a-a.Brier_b; flips.append(f)
        path = OUT/'source/scores/tasks'/r['id']/'visits.parquet';save(data,path);files.append(path)
        t = pd.read_parquet(prefix/'fixed-teacher.parquet').merge(labels,on='visit_id',validate='many_to_one')
        t = _scored(t)
        real_t = t[t.domain == 'R'].set_index('visit_id')
        for (domain,visit),a in t.groupby(['domain','visit_id'],sort=True):
            y = int(a.truth.iloc[0]); mean = a[[f'logit{j}' for j in range(6)]].to_numpy().mean(0)
            mce = float(np.logaddexp.reduce(mean)-mean[y]); rce = float(real_t.loc[visit,'CE'])
            b,j = mce-rce,float(a.CE.mean()-mce)
            require(j >= -1e-10, 'CMA1 fixed teacher Jensen diagnostic')
            logits = a[[f'logit{k}' for k in range(6)]].to_numpy()
            centered = logits-logits.mean(1,keepdims=True)
            teacher_records.append(dict(role_id=r['id'],role_target=r['role_target'],
                query_deployment=r['query_deployment'],group=r['group'],domain=domain,visit_id=visit,
                content_id=a.content_id.iloc[0],label_id=a.label_id.iloc[0],is_U=bool(a.is_U.iloc[0]),
                B=b,J=j,CE_generated=float(a.CE.mean()),CE_real=rce,
                score_draw_variance=float(centered.var(0,ddof=0).sum()/5),
                score_variance_definition='population variance in five class-contrast dimensions: sum(var(P6 logits))/5'))
        g = pd.read_parquet(prefix/'block-response.parquet').merge(labels,on='visit_id',validate='many_to_one')
        g['role_id'],g['role_target'],g['query_deployment'],g['group'] = r['id'],r['role_target'],r['query_deployment'],r['group']
        gram_records.append(g)
    metrics = pd.DataFrame(records); save(metrics,OUT/'source/scores/cross-domain-metrics.parquet')
    keys = ['role_id','role_target','query_deployment','group','material','domain']
    numeric = [c for c in metrics if c not in keys]
    save(metrics.groupby(['material','domain'])[numeric].mean().reset_index(),OUT/'source/scores/cross-domain-pooled.parquet')
    save(metrics.groupby(['query_deployment','material','domain'])[numeric].mean().reset_index(),OUT/'source/scores/deployments.parquet')
    save(pd.concat(flips,ignore_index=True),OUT/'source/scores/error-flips.parquet')
    save(pd.DataFrame(teacher_records),OUT/'source/scores/fixed-teacher-BJ.parquet')
    save(pd.concat(gram_records,ignore_index=True),OUT/'source/scores/block-response.parquet')
    save(pd.DataFrame(classes),OUT/'source/scores/classes.parquet')
    save(pd.DataFrame(contents),OUT/'source/scores/contents.parquet')
    files.extend([p for p in (OUT/'source/scores').glob('*.parquet')])
    return seal(done,files,tasks=120,independent_contents=18,independent_visits=288,
                cells_per_task=12,descriptive=True,no_view_independence_claim=True)
