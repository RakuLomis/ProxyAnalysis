"""OSC1 sealed-source-query statistics. No model, generator or query reader.

The statistical unit for resampling is a shared global query content.  Physical
model predictions retain their seed, and complete metrics are averaged only
after pooling task events in each deployment/mask cell.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import hashlib
import json
import math
import os
import uuid

import numpy as np
import pandas as pd

SEEDS = (2026102701, 2026102702, 2026102703)
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')
PROTOCOLS = ('shadowsocks', 'vless', 'trojan', 'vmess')
MASKS = {'G0': [2, 4], 'G1': [0, 3], 'G2': [1, 5]}
MATERIALS = ('SRC-RP0', 'SRC-RG0')
DESIGNS = ('O', 'BW', 'TC')
VARIANTS = tuple((m, d, r, s) for m in MATERIALS for d in DESIGNS
                 for r, seeds in (('L', (0,)), ('F', SEEDS)) for s in seeds) + \
           tuple((m, 'O', r, s) for m in ('RR', 'S')
                 for r, seeds in (('L', (0,)), ('F', SEEDS)) for s in seeds)
ARMS = tuple('::'.join(v[:3]) for v in VARIANTS if v[3] in (SEEDS[0], 0))
METRICS = ('F1_U', 'F1_C', 'F1_all', 'accuracy_U', 'accuracy_C', 'accuracy_all',
           'CE_U', 'CE_C', 'CE_all', 'Brier_U', 'Brier_C', 'Brier_all',
           'correct_U', 'correct_C', 'correct_all', 'errors_U', 'errors_C', 'errors_all',
           'C_to_U', 'U_to_C', 'U_internal_wrong', 'C_internal_wrong')
BOOTSTRAP_SEED = 2026102901


def _require(condition, message):
    if not bool(condition):
        raise RuntimeError('OSC1 statistics: ' + message)


def _fs(path):
    text = str(Path(path).absolute())
    if os.name == 'nt' and not text.startswith('\\\\?\\'):
        text = '\\\\?\\UNC\\' + text[2:] if text.startswith('\\\\') else '\\\\?\\' + text
    return Path(text)


def _sha(path):
    h = hashlib.sha256()
    with _fs(path).open('rb') as f:
        for part in iter(lambda: f.read(1024*1024), b''):
            h.update(part)
    return h.hexdigest()


def _clean(value):
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [_clean(v) for v in value]
    if isinstance(value, np.generic):
        return _clean(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, Path):
        return str(value)
    return value


def _put(path, data):
    path = _fs(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        _require(path.read_bytes() == data, 'refuse replacing unequal sealed statistic ' + str(path))
        return
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    with temp.open('wb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def _json(path, value):
    _put(path, (json.dumps(_clean(value), ensure_ascii=False, sort_keys=True, indent=2,
                           allow_nan=False)+'\n').encode('utf-8'))


def _frame(path, value):
    b = BytesIO()
    value.to_parquet(b, index=False)
    _put(path, b.getvalue())


def _array(path, value):
    b = BytesIO()
    np.save(b, value, allow_pickle=False)
    _put(path, b.getvalue())


def arm(material, design, rule):
    return '::'.join((material, design, rule))


def _indices(name):
    return [i for i, v in enumerate(VARIANTS) if arm(*v[:3]) == name]


def _reduce(physical):
    return np.stack([physical[..., _indices(name)].mean(-1) for name in ARMS], -1)


def primary_specs():
    candidate = 'SRC-RP0::BW::L'
    return [dict(name=name, family='LR-primary', candidate=candidate, reference=reference,
                 terms={candidate: 1., reference: -1.})
            for name, reference in (
                ('L1-BW-vs-original-L', 'SRC-RP0::O::L'),
                ('L2-BW-vs-trace-matched-TC-L', 'SRC-RP0::TC::L'),
                ('L3-paired-vs-group-BW-L', 'SRC-RG0::BW::L'),
                ('L4-BW-vs-real-source-RR-L', 'RR::O::L'),
                ('L5-BW-vs-strong-post-L', 'S::O::L'))]


def mechanism_specs():
    candidate = 'SRC-RP0::BW::F'
    specs = [dict(name=name, family='F-mechanism', candidate=candidate, reference=reference,
                  terms={candidate: 1., reference: -1.})
             for name, reference in (
                 ('F1-BW-vs-original-F', 'SRC-RP0::O::F'),
                 ('F2-BW-vs-trace-matched-TC-F', 'SRC-RP0::TC::F'))]
    specs.append(dict(name='F3-material-by-readout-interaction', family='F-mechanism',
                      candidate='[F-L](SRC-RP0::BW)', reference='[F-L](SRC-RP0::O)',
                      is_interaction=True,
                      terms={'SRC-RP0::BW::F': 1., 'SRC-RP0::BW::L': -1.,
                             'SRC-RP0::O::F': -1., 'SRC-RP0::O::L': 1.}))
    return specs


def _truth(frame):
    values = frame.label_id.map(dict(zip(LABELS, range(6))))
    _require(values.notna().all(), 'canonical six business labels')
    return values.to_numpy(np.int64)


def validate(frame, cfg):
    needed = {'endpoint_id', 'source_task_id', 'parent_role_id', 'role_target', 'query_deployment',
              'group', 'material', 'design', 'rule', 'seed', 'visit_id', 'prediction',
              'content_id', 'label_id', 'protocol', 'is_U'}
    needed |= {f'{prefix}{j}' for prefix in ('score', 'logp', 'p', 'linear', 'Fourier') for j in range(6)}
    _require(needed <= set(frame), 'complete scored schema with frozen branch diagnostics')
    _require(len(VARIANTS) == len(set(VARIANTS)) == 32 and len(ARMS) == 16, 'fixed method inventory')
    _require(len(frame) == 92160 and frame.source_task_id.nunique() == 120
             and frame.endpoint_id.nunique() == 3840 and frame.visit_id.nunique() == 288
             and frame.content_id.nunique() == 18, 'full physical source-query support')
    identity = ['source_task_id', 'material', 'design', 'rule', 'seed', 'visit_id']
    _require(not frame.duplicated(identity).any(), 'no duplicate physical prediction')
    observed = set(frame[['material', 'design', 'rule', 'seed']].itertuples(index=False, name=None))
    _require(observed == set(VARIANTS), 'all predeclared physical variants and only seed0 L')
    counts = frame.groupby(identity[:-1], sort=False).size()
    _require(len(counts) == 3840 and counts.eq(24).all(), '24 query rows for every model')
    _require(frame.groupby(identity[:-1]).endpoint_id.nunique().eq(1).all()
             and frame.groupby('endpoint_id')[identity[:-1]].nunique().eq(1).all().all(), 'endpoint/variant bijection')
    _require(set(frame.query_deployment) == set(PROTOCOLS) and set(frame.group) == set(MASKS)
             and frame.protocol.eq(frame.query_deployment).all(), 'actual query deployment identity')
    _require(frame.is_U.isin([True, False]).all(), 'boolean U identity')
    registered = {t['id']: t for t in cfg.get('tasks', cfg.get('source_tasks', []))}
    _require(len(registered) == 120 and set(frame.source_task_id) == set(registered), 'exact original source task registry')
    for task_id, block in frame.groupby('source_task_id', sort=False):
        t = registered[task_id]
        for key in ('parent_role_id', 'role_target', 'query_deployment', 'group'):
            _require(block[key].nunique() == 1 and block[key].iloc[0] == t[key], 'immutable registered task ' + key)
        visits = block[['visit_id', 'content_id', 'label_id', 'is_U']].drop_duplicates()
        _require(len(visits) == 24 and visits.groupby('content_id').size().eq(4).all()
                 and visits.content_id.nunique() == visits.label_id.nunique() == 6
                 and int(visits.is_U.sum()) == 8
                 and set(visits.content_id) == set(t['validation_contents']), 'whole-content query coverage')
        _require(np.array_equal(np.isin(_truth(block), MASKS[t['group']]), block.is_U.to_numpy(bool)), 'U mask truth identity')
    tasks = frame[['source_task_id', 'query_deployment', 'group']].drop_duplicates()
    _require(tasks.groupby(['query_deployment', 'group']).size().eq(10).all(), 'ten task exposures per deployment/mask')
    contents = frame[['content_id', 'label_id']].drop_duplicates()
    _require(len(contents) == 18 and contents.groupby('label_id').size().eq(3).all(), 'three query contents per business')
    visits = frame[['visit_id', 'content_id', 'label_id', 'protocol']].drop_duplicates()
    _require(len(visits) == 288 and visits.visit_id.is_unique
             and visits.groupby(['protocol', 'content_id']).size().eq(4).all(), '288 unique registered real query visits')
    scores = frame[[f'score{j}' for j in range(6)]].to_numpy(float)
    lp = frame[[f'logp{j}' for j in range(6)]].to_numpy(float)
    probs = frame[[f'p{j}' for j in range(6)]].to_numpy(float)
    linear = frame[[f'linear{j}' for j in range(6)]].to_numpy(float)
    spectral = frame[[f'Fourier{j}' for j in range(6)]].to_numpy(float)
    _require(np.isfinite(np.concatenate((scores, lp, probs, linear, spectral), 1)).all(), 'finite scores/probabilities/branches')
    centered = scores - scores.max(1, keepdims=True)
    expected_lp = centered - np.log(np.exp(centered).sum(1, keepdims=True))
    lp_error = float(np.max(np.abs(lp-expected_lp)))
    branch_error = float(np.max(np.abs(scores-linear-spectral)))
    _require(lp_error <= 1e-10 and branch_error <= 1e-10*max(1.,float(np.abs(scores).max()))
             and np.max(np.abs(np.exp(lp)-probs)) <= 1e-10
             and np.max(np.abs(probs.sum(1)-1)) <= 1e-10
             and np.array_equal(scores.argmax(1), frame.prediction.to_numpy(int)), 'raw prediction and branch replay')
    return dict(passed=True, physical_rows=92160, physical_endpoints=3840, physical_variants=32,
                logical_methods=16, logical_seed_events=138240, tasks=120, contents=18,
                unique_registered_query_visits=288, task_visit_events=2880,
                logsoftmax_error=lp_error, branch_sum_error=branch_error)


def row_diagnostics(frame):
    d = frame.copy()
    y = _truth(d)
    probs = d[[f'p{j}' for j in range(6)]].to_numpy(float)
    lp = d[[f'logp{j}' for j in range(6)]].to_numpy(float)
    z = d[[f'score{j}' for j in range(6)]].to_numpy(float)
    linear = d[[f'linear{j}' for j in range(6)]].to_numpy(float)
    fourier = d[[f'Fourier{j}' for j in range(6)]].to_numpy(float)
    ix = np.arange(len(d))
    competitors = z.copy()
    competitors[ix, y] = -np.inf
    competitor = competitors.argmax(1)
    d['arm'] = [arm(m, a, r) for m, a, r in zip(d.material, d.design, d.rule)]
    d['true_class'] = y
    d['correct'] = d.prediction.to_numpy(int) == y
    d['CE'] = -lp[ix, y]
    d['Brier'] = ((probs-np.eye(6)[y])**2).sum(1)
    d['confidence'] = probs.max(1)
    d['true_probability'] = probs[ix, y]
    d['strongest_other_class'] = competitor
    d['true_margin'] = z[ix, y]-z[ix, competitor]
    d['linear_margin'] = linear[ix, y]-linear[ix, competitor]
    d['Fourier_margin'] = fourier[ix, y]-fourier[ix, competitor]
    l = linear-linear.mean(1, keepdims=True)
    f = fourier-fourier.mean(1, keepdims=True)
    total = z-z.mean(1, keepdims=True)
    d['linear_energy'] = (l*l).sum(1)
    d['Fourier_energy'] = (f*f).sum(1)
    d['linear_Fourier_cross'] = 2*(l*f).sum(1)
    d['total_energy'] = (total*total).sum(1)
    d['linear_RMS'] = np.sqrt(d.linear_energy/6)
    d['Fourier_RMS'] = np.sqrt(d.Fourier_energy/6)
    d['total_RMS'] = np.sqrt(d.total_energy/6)
    d['predicted_U'] = [int(p) in MASKS[g] for p, g in zip(d.prediction, d.group)]
    err = np.max(np.abs(d.true_margin-d.linear_margin-d.Fourier_margin))
    energy = np.max(np.abs(d.total_energy-d.linear_energy-d.Fourier_energy-d.linear_Fourier_cross))
    _require(err <= 1e-10*max(1.,float(np.abs(z).max()))
             and energy <= 1e-10*max(1.,float(d.total_energy.abs().max())), 'margin/centered score energy decomposition')
    return d


def f1(cm):
    tp = np.diagonal(cm, axis1=-2, axis2=-1)
    den = cm.sum(-1)+cm.sum(-2)
    return np.divide(2*tp, den, out=np.zeros_like(tp, dtype=float), where=den > 0)


def cube_from(frame, contents):
    cube = np.zeros((4, 3, 32, 18, 6, 6), np.float64)
    pmap = dict(zip(PROTOCOLS, range(4)))
    gmap = dict(zip(MASKS, range(3)))
    vmap = dict(zip(VARIANTS, range(32)))
    cmap = dict(zip(contents, range(18)))
    indexes = (frame.query_deployment.map(pmap).to_numpy(int), frame.group.map(gmap).to_numpy(int),
               np.asarray([vmap[(m,a,r,int(s))] for m,a,r,s in zip(frame.material,frame.design,frame.rule,frame.seed)]),
               frame.content_id.map(cmap).to_numpy(int), _truth(frame), frame.prediction.to_numpy(int))
    np.add.at(cube, indexes, 1.)
    return cube


def estimand_numpy(cube, multiplicities=None):
    cm = cube.sum(3) if multiplicities is None else np.einsum('bc,pgvcij->bpgvij', multiplicities, cube)
    ff = f1(cm)
    if multiplicities is None:
        physical = np.stack([np.take(ff[:,g], MASKS[group], axis=-1).mean(-1).mean(0)
                             for g,group in enumerate(MASKS)]).mean(0)
    else:
        physical = np.stack([np.take(ff[:,:,g], MASKS[group], axis=-1).mean(-1).mean(1)
                             for g,group in enumerate(MASKS)], 1).mean(1)
    return physical, _reduce(physical)


def multiplicities(contents, content_labels, draws=10000):
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    output = np.zeros((draws,18), np.float64)
    for label in LABELS:
        ix = np.asarray([i for i,c in enumerate(contents) if content_labels[c] == label])
        _require(len(ix) == 3, 'three strata contents')
        selected = rng.choice(ix, size=(draws,3), replace=True)
        np.add.at(output, (np.repeat(np.arange(draws),3), selected.ravel()), 1.)
    return output


def bootstrap_cuda(cube, mult, guard=None, chunk=128):
    import torch
    _require(torch.cuda.is_available(), 'CUDA required for main bootstrap')
    data = torch.as_tensor(cube, device='cuda', dtype=torch.float64)
    values = []
    for start in range(0,len(mult),chunk):
        if guard: guard()
        m = torch.as_tensor(mult[start:start+chunk], device='cuda', dtype=torch.float64)
        cm = torch.einsum('bc,pgvcij->bpgvij', m, data)
        tp = cm.diagonal(dim1=-2, dim2=-1)
        den = cm.sum(-1)+cm.sum(-2)
        ff = torch.where(den>0,2*tp/den.clamp_min(1),torch.zeros_like(tp))
        physical = torch.stack([ff[:,:,g][...,MASKS[group]].mean(-1).mean(1)
                                for g,group in enumerate(MASKS)],1).mean(1)
        values.append(physical.cpu().numpy())
    result = np.concatenate(values)
    return result, _reduce(result)


def _independent_replay(frame, contents, cube, mult, gpu_physical, gpu_logical, guard=None):
    restored = np.zeros_like(cube)
    vmap = dict(zip(VARIANTS,range(32)))
    cmap = dict(zip(contents,range(18)))
    for keys, block in frame.groupby(['query_deployment','group','material','design','rule','seed'],sort=False):
        dep,group,m,a,r,seed = keys
        truth = np.asarray([LABELS.index(v) for v in block.label_id])
        pred = block.prediction.to_numpy(int)
        codes = np.asarray([cmap[c]*36+y*6+p for c,y,p in zip(block.content_id,truth,pred)])
        restored[PROTOCOLS.index(dep),list(MASKS).index(group),vmap[(m,a,r,int(seed))]] = \
            np.bincount(codes,minlength=18*36).reshape(18,6,6)
    _require(np.array_equal(restored,cube), 'independent confusion-content count cube')
    labels = frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    independent_mult = np.zeros_like(mult)
    for label in LABELS:
        ids = [i for i,c in enumerate(contents) if labels[c] == label]
        choices = rng.choice(ids,size=(len(mult),3),replace=True)
        for i in ids:
            independent_mult[:,i] = np.count_nonzero(choices == i,axis=1)
    _require(np.array_equal(mult,independent_mult), 'independent shared stratified resampling')
    values=[]
    for start in range(0,len(mult),128):
        if guard: guard()
        cm=np.einsum('bc,pgvcij->bpgvij',independent_mult[start:start+128],restored)
        score=np.zeros((len(cm),32))
        for ip in range(4):
            for ig,group in enumerate(MASKS):
                for j in MASKS[group]:
                    den=cm[:,ip,ig,:,j,:].sum(-1)+cm[:,ip,ig,:,:,j].sum(-1)
                    score+=np.divide(2*cm[:,ip,ig,:,j,j],den,out=np.zeros_like(den),where=den>0)/24.
        values.append(score)
    physical=np.concatenate(values)
    logical=np.column_stack([physical[:,_indices(name)].mean(1) for name in ARMS])
    pe=float(np.max(np.abs(physical-gpu_physical)))
    le=float(np.max(np.abs(logical-gpu_logical)))
    _require(max(pe,le)<=1e-12, 'all-draw CPU/CUDA shared-content replay')
    return dict(passed=True,draws=len(mult),physical_max_error=pe,logical_max_error=le,
                independent_count_cube=True,independent_multiplicities=True)


def physical_summaries(frame):
    metrics=[]; classes=[]; matrices=[]
    keynames=['query_deployment','group','arm','material','design','rule','seed']
    for key,block in frame.groupby(keynames,sort=True):
        identity=dict(zip(keynames,key))
        truth=block.true_class.to_numpy(int);pred=block.prediction.to_numpy(int)
        cm=np.bincount(truth*6+pred,minlength=36).reshape(6,6)
        ff=f1(cm);u=MASKS[identity['group']];c=[j for j in range(6) if j not in u]
        row=dict(identity,F1_U=float(ff[u].mean()),F1_C=float(ff[c].mean()),F1_all=float(ff.mean()),
                 prediction_events=len(block),distinct_visits=block.visit_id.nunique(),tasks=block.source_task_id.nunique())
        for scope,take in [('U',block[block.is_U]),('C',block[~block.is_U]),('all',block)]:
            row.update({f'accuracy_{scope}':float(take.correct.mean()),f'CE_{scope}':float(take.CE.mean()),
                        f'Brier_{scope}':float(take.Brier.mean()),f'correct_{scope}':int(take.correct.sum()),
                        f'errors_{scope}':int((~take.correct).sum())})
        row.update(C_to_U=int((~block.is_U & block.predicted_U).sum()),
                   U_to_C=int((block.is_U & ~block.predicted_U).sum()),
                   U_internal_wrong=int((block.is_U & block.predicted_U & ~block.correct).sum()),
                   C_internal_wrong=int((~block.is_U & ~block.predicted_U & ~block.correct).sum()))
        metrics.append(row)
        for j,label in enumerate(LABELS):
            take=block[block.true_class.eq(j)]
            classes.append(dict(identity,label_id=label,class_id=j,scope='U' if j in u else 'C',
                                F1=float(ff[j]),accuracy=float(take.correct.mean()),CE=float(take.CE.mean()),
                                Brier=float(take.Brier.mean()),correct=int(take.correct.sum()),
                                errors=int((~take.correct).sum()),prediction_events=len(take)))
            for k in range(6):matrices.append(dict(identity,truth=j,predicted=k,count=int(cm[j,k])))
    return pd.DataFrame(metrics),pd.DataFrame(classes),pd.DataFrame(matrices)


def _mean_table(frame, keys, columns):
    return frame.groupby(keys,sort=True,dropna=False)[list(columns)].mean().reset_index()


def quality_summaries(frame):
    records=[]
    values=['CE','Brier','confidence','true_probability','true_margin','linear_margin','Fourier_margin',
            'linear_RMS','Fourier_RMS','total_RMS','linear_energy','Fourier_energy','linear_Fourier_cross','total_energy']
    for (name,seed),block in frame.groupby(['arm','seed'],sort=True):
        for scope,take in [('U',block[block.is_U]),('C',block[~block.is_U]),('all',block)]:
            for outcome,subset in [('all',take),('correct',take[take.correct]),('wrong',take[~take.correct])]:
                row=dict(arm=name,seed=int(seed),scope=scope,outcome=outcome,prediction_events=len(subset),
                         distinct_visits=subset.visit_id.nunique(),confidence_ge_09=int(subset.confidence.ge(.9).sum()),
                         confidence_ge_099=int(subset.confidence.ge(.99).sum()),CE_gt_5=int(subset.CE.gt(5).sum()),
                         CE_gt_10=int(subset.CE.gt(10).sum()))
                row.update({v:float(subset[v].mean()) if len(subset) else None for v in values})
                records.append(row)
    return pd.DataFrame(records)


def flips(frame):
    fields=['source_task_id','parent_role_id','visit_id','role_target','query_deployment','group',
            'content_id','label_id','is_U']
    values=['prediction','correct','predicted_U','confidence','true_probability','CE','Brier','true_margin']
    cache={(a,int(s)):d for (a,s),d in frame.groupby(['arm','seed'],sort=False)}
    records=[]
    specs = primary_specs() + [s for s in mechanism_specs() if not s.get('is_interaction')]
    for spec in specs:
        candidate_seeds = (0,) if spec['candidate'].endswith('::L') else SEEDS
        for seed in candidate_seeds:
            reference=spec['reference'];rs=0 if reference.endswith('::L') else seed
            left=cache[(spec['candidate'],seed)];right=cache[(reference,rs)]
            q=left[fields+values].merge(right[fields+values],on=fields,suffixes=('_candidate','_reference'),validate='one_to_one')
            _require(len(q)==2880,'all paired comparison query events')
            q['comparison']=spec['name'];q['candidate']=spec['candidate'];q['reference']=reference
            q['family']=spec['family']
            q['candidate_seed']=seed;q['reference_seed']=rs
            q['both_correct']=q.correct_candidate&q.correct_reference
            q['repaired']=q.correct_candidate&~q.correct_reference
            q['new_error']=~q.correct_candidate&q.correct_reference
            q['both_wrong']=~q.correct_candidate&~q.correct_reference
            q['changed']=q.prediction_candidate.ne(q.prediction_reference)
            q['wrong_to_wrong_changed']=q.both_wrong&q.changed
            q['new_U_to_C']=q.is_U&q.new_error&~q.predicted_U_candidate
            q['repaired_U_to_C']=q.is_U&q.repaired&~q.predicted_U_reference
            _require((q[['both_correct','repaired','new_error','both_wrong']].sum(1)==1).all(),'exclusive four-grid flip states')
            records.append(q)
    result=pd.concat(records,ignore_index=True)
    count_cols=['both_correct','repaired','new_error','both_wrong','changed','wrong_to_wrong_changed','new_U_to_C','repaired_U_to_C']
    summary=result.groupby(['comparison','candidate','reference','candidate_seed','is_U'],sort=True)[count_cols].sum().reset_index()
    business=result.groupby(['comparison','candidate','reference','candidate_seed','label_id','is_U'],sort=True)[count_cols].sum().reset_index()
    deployment=result.groupby(['comparison','candidate','reference','candidate_seed','query_deployment','is_U'],sort=True)[count_cols].sum().reset_index()
    return result,summary,business,deployment


def contrasts(points, samples, family='LR-primary'):
    specs = primary_specs() if family == 'LR-primary' else mechanism_specs()
    _require(family in ('LR-primary', 'F-mechanism'), 'registered family name')
    count = 5 if family == 'LR-primary' else 3
    _require(len(specs) == count, 'frozen family comparison count')
    coverage = 1. - .05/count
    tail = .05/(2*count)
    rows=[]
    for spec in specs:
        w=np.asarray([spec['terms'].get(name,0.) for name in ARMS])
        delta=samples@w
        lo,hi=np.quantile(delta,[tail,1.-tail])
        rows.append(dict(spec,estimate=float(points@w),lower=float(lo),upper=float(hi),
                         positive=bool(lo>0),negative=bool(hi<0),coverage=coverage,draws=len(samples),
                         bootstrap_seed=BOOTSTRAP_SEED,family_comparisons=count))
    return rows


def c_cost(overall, deployment):
    records=[]
    for rule in ('L','F'):
        candidate='SRC-RP0::BW::'+rule
        for reference in ('SRC-RP0::O::'+rule,'S::O::'+rule):
            a=overall.set_index('arm').loc[candidate];b=overall.set_index('arm').loc[reference]
            records.append(dict(candidate=candidate,reference=reference,scope='overall',query_deployment='all',
                                delta_F1_C=float(a.F1_C-b.F1_C),allowed_loss=.01,passed=bool(a.F1_C-b.F1_C>=-.01)))
            for dep in PROTOCOLS:
                q=deployment[deployment.query_deployment.eq(dep)].set_index('arm')
                delta=float(q.loc[candidate,'F1_C']-q.loc[reference,'F1_C'])
                records.append(dict(candidate=candidate,reference=reference,scope='deployment',query_deployment=dep,
                                    delta_F1_C=delta,allowed_loss=.02,passed=delta>=-.02))
    return pd.DataFrame(records)


def synthetic():
    """No production input; validate physical aliases and GPU resampling."""
    rng=np.random.default_rng(2026102902)
    cube=rng.integers(0,4,size=(4,3,32,18,6,6)).astype(float)
    contents=[f'c{i}' for i in range(18)]
    labels={c:LABELS[i//3] for i,c in enumerate(contents)}
    mult=multiplicities(contents,labels,draws=128)
    gpu_p,gpu_l=bootstrap_cuda(cube,mult,chunk=64)
    cpu_p,cpu_l=estimand_numpy(cube,mult)
    err=max(float(np.abs(cpu_p-gpu_p).max()),float(np.abs(cpu_l-gpu_l).max()))
    _require(err<=1e-12,'synthetic CPU/CUDA resampling')
    _,point=estimand_numpy(cube)
    rows=contrasts(point,gpu_l)
    mechanism=contrasts(point,gpu_l,'F-mechanism')
    _require(len(rows)==5 and all(q['coverage']==.99 for q in rows),'synthetic five-family intervals')
    _require(len(mechanism)==3 and all(abs(q['coverage']-(1.-.05/3))<1e-15 for q in mechanism),
             'synthetic three-family intervals')
    for name in ARMS:
        if name.endswith('::L'):
            _require(len(_indices(name))==1 and VARIANTS[_indices(name)[0]][3]==0,'single physical L alias')
    interaction=mechanism[-1]
    expected=point[ARMS.index('SRC-RP0::BW::F')]-point[ARMS.index('SRC-RP0::BW::L')] \
             -point[ARMS.index('SRC-RP0::O::F')]+point[ARMS.index('SRC-RP0::O::L')]
    _require(abs(interaction['estimate']-expected)<1e-12,'synthetic joint four-term interaction')
    fixture,fixture_cfg=synthetic_frame()
    scope=validate(fixture,fixture_cfg)
    diagnosed=row_diagnostics(fixture)
    s,c,cm=physical_summaries(diagnosed)
    flip_rows,_,_,_=flips(diagnosed)
    _require(len(flip_rows)==31680 and diagnosed.is_U.sum()==30720,
             'synthetic five L contrasts and two F contrasts have no fake L seed duplication')
    _require(len(cm)==4*3*32*36 and len(s)==4*3*32 and len(c)==4*3*32*6,
             'synthetic complete confusion and class summaries')
    return dict(passed=True,synthetic=True,production_reads=0,physical_variants=32,logical_methods=16,
                draws=128,maximum_error=err,five_comparison_family=True,three_comparison_family=True,
                four_term_interaction=True,L_aliases=True,full_schema=scope,flip_rows=len(flip_rows))


def synthetic_frame():
    """Complete artificial scope/schema; never reads any production package."""
    chunks=[];tasks=[]
    for ip,dep in enumerate(PROTOCOLS):
        for group,missing in MASKS.items():
            for index in range(10):
                tid=f'synthetic/{dep}/{group}/{index}'
                contents=[f'synthetic-content-{j}-{index%3}' for j in range(6)]
                task=dict(id=tid,parent_role_id=f'synthetic-parent-{ip}-{group}',
                          role_target=PROTOCOLS[(ip+1)%4],query_deployment=dep,
                          group=group,validation_contents=contents)
                tasks.append(task)
                truth=np.repeat(np.arange(6),4)
                visits=[f'{dep}::{contents[j]}::r{r}' for j in range(6) for r in range(4)]
                for vi,(material,design,rule,seed) in enumerate(VARIANTS):
                    scores=np.eye(6)[truth]*1.5+np.arange(6)[None,:]*.01
                    scores=scores+np.sin(np.arange(24)[:,None]+np.arange(6)[None,:]+vi)*.05
                    spectral=np.zeros_like(scores) if rule=='L' else np.cos(scores)*.02
                    centered=scores-scores.max(1,keepdims=True)
                    lp=centered-np.log(np.exp(centered).sum(1,keepdims=True))
                    values=dict(endpoint_id=[f'{tid}::{material}::{design}::{rule}::{seed}']*24,
                        source_task_id=[tid]*24,parent_role_id=[task['parent_role_id']]*24,
                        role_target=[task['role_target']]*24,query_deployment=[dep]*24,
                        group=[group]*24,material=[material]*24,design=[design]*24,
                        rule=[rule]*24,seed=[seed]*24,visit_id=visits,
                        prediction=scores.argmax(1),content_id=np.repeat(contents,4),
                        label_id=[LABELS[j] for j in truth],protocol=[dep]*24,
                        is_U=np.isin(truth,missing))
                    for j in range(6):
                        values.update({f'score{j}':scores[:,j],f'logp{j}':lp[:,j],f'p{j}':np.exp(lp[:,j]),
                                       f'linear{j}':scores[:,j]-spectral[:,j],f'Fourier{j}':spectral[:,j]})
                    chunks.append(pd.DataFrame(values))
    return pd.concat(chunks,ignore_index=True),dict(tasks=tasks)


def run(root, out, cfg, scored_frame, guard=None):
    root=Path(root);out=Path(out);dest=out/'statistics';marker=dest/'complete.json'
    if guard:guard()
    signature=hashlib.sha256()
    signature.update(pd.util.hash_pandas_object(scored_frame,index=False).to_numpy(np.uint64).tobytes())
    signature.update(json.dumps(dict(columns=list(scored_frame.columns),
        tasks=cfg.get('tasks',cfg.get('source_tasks')), source_sha256=_sha(__file__),
        seeds=SEEDS,bootstrap_seed=BOOTSTRAP_SEED,variants=VARIANTS,
        primary=primary_specs(),mechanism=mechanism_specs()),sort_keys=True,
        separators=(',',':'),ensure_ascii=False).encode('utf-8'))
    input_signature=signature.hexdigest()
    if _fs(marker).exists():
        done=json.loads(_fs(marker).read_text(encoding='utf-8-sig'))
        for path,digest in done['files'].items():_require(_sha(root/path)==digest,'cached statistic hash')
        _require(done.get('passed') is True and done.get('physical_rows')==92160
                 and done.get('input_signature')==input_signature,'cached full statistic source/risk scope')
        return done
    if guard:guard()
    acceptance=validate(scored_frame,cfg)
    frame=row_diagnostics(scored_frame)
    contents=sorted(frame.content_id.unique().tolist())
    labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    cube=cube_from(frame,contents)
    physical_points,points=estimand_numpy(cube)
    mult=multiplicities(contents,labels)
    boot_physical,boot_logical=bootstrap_cuda(cube,mult,guard=guard)
    replay=_independent_replay(frame,contents,cube,mult,boot_physical,boot_logical,guard)
    primary=contrasts(points,boot_logical)
    mechanism=contrasts(points,boot_logical,'F-mechanism')
    summaries,classes,matrices=physical_summaries(frame)
    overall=_mean_table(summaries,['arm','material','design','rule'],METRICS)
    deployment=_mean_table(summaries,['arm','material','design','rule','query_deployment'],METRICS)
    groups=_mean_table(summaries,['arm','material','design','rule','group'],METRICS)
    seed=_mean_table(summaries,['arm','material','design','rule','seed'],METRICS)
    business=_mean_table(classes,['arm','material','design','rule','label_id','class_id','scope'],
                         ['F1','accuracy','CE','Brier','correct','errors','prediction_events'])
    confidence=quality_summaries(frame)
    flip_rows,flip_summary,flip_business,flip_deployment=flips(frame)
    costs=c_cost(overall,deployment)
    point_lookup=overall.set_index('arm').F1_U
    point_error=max(abs(float(point_lookup[name])-float(points[i])) for i,name in enumerate(ARMS))
    _require(point_error<=1e-12,'full confusion cube/physical summary agreement')
    replay['point_summary_max_error']=point_error
    # Independent scalar family reconstruction, including signs and endpoints.
    interval_errors=[]
    for row in primary+mechanism:
        ids=[(ARMS.index(name),value) for name,value in row['terms'].items()]
        independent_delta=sum(value*boot_logical[:,idx] for idx,value in ids)
        tail=100*.05/(2*row['family_comparisons'])
        lo,hi=np.percentile(independent_delta,[tail,100.-tail])
        delta=sum(value*points[idx] for idx,value in ids)
        interval_errors.append(max(abs(float(lo)-row['lower']),abs(float(hi)-row['upper']),abs(float(delta)-row['estimate'])))
    _require(max(interval_errors)<=1e-12,'independent fixed two-family signed contrasts/quantiles')
    replay['family_interval_max_error']=max(interval_errors)
    quality=_mean_table(confidence,['arm','scope','outcome'],
                        ['CE','Brier','confidence','true_probability','true_margin','linear_margin','Fourier_margin',
                         'linear_RMS','Fourier_RMS','total_RMS','linear_energy','Fourier_energy','linear_Fourier_cross','total_energy'])
    tables={'physical-metrics':summaries,'overall-metrics':overall,'deployment-metrics':deployment,
            'mask-metrics':groups,'seed-metrics':seed,'business-metrics':business,'physical-class-metrics':classes,
            'confusion-matrices':matrices,'confidence-and-branches-by-seed':confidence,
            'confidence-and-branches-summary':quality,'error-flips':flip_rows,'error-flip-summary':flip_summary,
            'error-flip-business':flip_business,'error-flip-deployment':flip_deployment,'C-cost':costs}
    files=[]
    for name,value in tables.items():
        if guard:guard()
        path=dest/(name+'.parquet');_frame(path,value);files.append(path)
        if name!='error-flips':
            cp=dest/(name+'.csv');_put(cp,value.to_csv(index=False,lineterminator='\n').encode('utf-8-sig'));files.append(cp)
    p=dest/'primary-family.json';_json(p,dict(passed=True,comparisons=primary,coverage=.99,draws=10000,
        family_error_rate=.05,bootstrap_seed=BOOTSTRAP_SEED,independent_query_contents=18,
        conditioned_on_fitted_models=True,not_external_validation=True));files.append(p)
    cp=dest/'primary-family.csv';_put(cp,pd.DataFrame(primary).drop(columns=['terms']).to_csv(index=False).encode('utf-8-sig'));files.append(cp)
    p=dest/'mechanism-family.json';_json(p,dict(passed=True,comparisons=mechanism,
        coverage=1.-.05/3,draws=10000,family_error_rate=.05,bootstrap_seed=BOOTSTRAP_SEED,
        independent_query_contents=18,conditioned_on_fitted_models=True,
        not_external_validation=True,families_not_pooled=True));files.append(p)
    cp=dest/'mechanism-family.csv';_put(cp,pd.DataFrame(mechanism).drop(columns=['terms']).to_csv(index=False).encode('utf-8-sig'));files.append(cp)
    for name,value in [('confusion-content-cube',cube),('bootstrap-multiplicities',mult),
                       ('bootstrap-physical-F1_U',boot_physical),('bootstrap-logical-F1_U',boot_logical)]:
        path=dest/(name+'.npy');_array(path,value);files.append(path)
    support=dict(acceptance,query_contents=contents,content_labels=labels,
                 physical_reference_rows=46080,new_policy_endpoint_prediction_rows=46080,
                 aggregation='pool task events per query deployment/mask; equal cells; mean complete seed metrics',
                 independent_content_count=18,queries_per_business=3,
                 no_new_H=True,no_query_pre=True,no_target_U_training=True)
    for name,value in [('acceptance',support),('independent-replay',replay)]:
        path=dest/(name+'.json');_json(path,value);files.append(path)
    aliases=[]
    for name in ARMS:
        ids=_indices(name)
        for s in SEEDS:
            actual=0 if name.endswith('::L') else int(s)
            aliases.append(dict(arm=name,logical_seed=int(s),physical_seed=actual,L_alias=actual==0))
    p=dest/'logical-seed-aliases.csv';_put(p,pd.DataFrame(aliases).to_csv(index=False).encode('utf-8-sig'));files.append(p)
    result=dict(passed=True,version='OSC1-source-statistics-v1',input_signature=input_signature,
                physical_rows=92160,physical_endpoints=3840,
                new_fits=cfg.get('actual_new_fits'),new_fit_upper_bound=1920,old_reference_endpoints=1920,
                logical_methods=16,physical_variants=32,logical_prediction_events=138240,
                independent_contents=18,unique_registered_query_visits=288,source_tasks=120,
                draws=10000,bootstrap_seed=BOOTSTRAP_SEED,coverage=.99,primary=primary,mechanism=mechanism,
                families={'LR-primary':dict(coverage=.99,comparisons=5,family_error_rate=.05),
                          'F-mechanism':dict(coverage=1.-.05/3,comparisons=3,family_error_rate=.05)},
                point_metrics=overall.to_dict('records'),independent_replay=replay,
                C_cost_pass_vs_S_L=bool(costs[costs.reference.eq('S::O::L')].passed.all()),
                C_cost_pass_vs_S_F=bool(costs[costs.reference.eq('S::O::F')].passed.all()),
                C_cost_pass_vs_original_L=bool(costs[costs.reference.eq('SRC-RP0::O::L')].passed.all()),
                C_cost_pass_vs_original_F=bool(costs[costs.reference.eq('SRC-RP0::O::F')].passed.all()),
                files={_fs(path).resolve().relative_to(_fs(root).resolve()).as_posix():_sha(path) for path in files})
    _json(marker,result)
    return _clean(result)
