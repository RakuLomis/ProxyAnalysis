"""Four-fold C-only generation, with a second donor LOCO inside every fold.

Training rows are filtered in Arrow before reading their numeric columns. Held
post values are not an input to generation; target_frames is separately gated
on the completed P/G cloud seal. This is generator cross-fitting, not teacher
or whole-classification-pipeline cross-fitting.
"""
from common import *
import hashlib
import numpy as np
import pandas as pd
import torch
from kernel_adapter import adapter, audit_pool_scope
from latent_cloud import make_visit, VERSION as CLOUD_VERSION


VERSION = 'CMA1-C-fourfold-clouds-v1'


def directory(r):
    return OUT/'C-oof'/r['id']


def _folds(r):
    require(r['kind'] in {'source', 'outer'}, 'C fourfold requires registered task')
    folds = r['C_folds']
    expected = sorted(token('pq-content:', c) for c in r['C_contents'])
    require(len(folds) == 4 and sorted(v['index'] for v in folds) == list(range(4)),
            'CMA1 requires its fixed four C folds')
    count = 12 if r['kind'] == 'source' else 16
    require(len(expected) == count, 'C content count changed')
    held = []
    for f in folds:
        ht, tr = sorted(f['held_tokens']), sorted(f['train_tokens'])
        require(len(ht) == count//4 and len(tr) == count*3//4 and
                not set(ht)&set(tr) and sorted(ht+tr) == expected,
                'C fold is not a content-disjoint three-quarter training scope')
        require(ht == sorted(token('pq-content:', c) for c in f['held_contents']) and
                tr == sorted(token('pq-content:', c) for c in f['train_contents']),
                'C fold opaque token and content registries differ')
        held.extend(ht)
    require(sorted(held) == expected, 'A C content is held zero or multiple times')
    return sorted(folds, key=lambda v: v['index'])


def _frames(r, kind, tokens, held=False):
    filt = [('content_token', 'in', sorted(tokens))]
    identity = ['content_token', 'local_visit']
    if kind == 'P':
        cols = identity + ['pre_'+v for v in ATOMIC]
        if not held:
            cols += ['post_'+v for v in ATOMIC]
        purpose = 'C-oof-held-pre-P' if held else 'C-oof-train-P'
        p = package(r, 'C-paired', purpose, columns=cols, filters=filt)
        a = p[identity].copy()
        a[ATOMIC] = p[['pre_'+v for v in ATOMIC]].to_numpy()
        if held:
            b = None
        else:
            b = p[identity].copy()
            b[ATOMIC] = p[['post_'+v for v in ATOMIC]].to_numpy()
    else:
        require(kind == 'G', 'Unknown C fold relation')
        purpose = 'C-oof-held-pre-G' if held else 'C-oof-train-G'
        a = package(r, 'C-group-pre', purpose, columns=identity+ATOMIC, filters=filt)
        b = None if held else package(r, 'C-group-post', purpose,
                                     columns=identity+ATOMIC, filters=filt)
    for side in [a] if b is None else [a, b]:
        require(list(side) == identity+ATOMIC and
                sorted(side.content_token.astype(str).unique()) == sorted(tokens),
                'Filtered C side schema or content scope changed')
        visits = side[identity].drop_duplicates()
        require(visits.groupby('content_token').size().eq(4).all() and
                visits.local_visit.is_unique, 'C scope must have four complete visits per content')
        adapter().validate(tensor(side[ATOMIC]))
    return a.reset_index(drop=True), None if b is None else b.reset_index(drop=True)


def _pack(cloud):
    result = dict(cloud)
    frame = result.pop('pre_frame')
    result['pre_metadata'] = frame.to_dict('list')
    return result


def _unpack(value):
    result = dict(value)
    result['pre_frame'] = pd.DataFrame(result.pop('pre_metadata'))
    return result


def _accepted(r):
    path = directory(r)/'complete.json'
    require(path.exists(), 'C targets require both relation OOF clouds sealed first')
    info = read(path)
    require(info.get('passed') is True and info['task_id'] == r['id'] and
            info['version'] == VERSION and info['C_folds'] == r['C_folds'],
            'C OOF cloud seal identity changed')
    for p, expected in info['files'].items():
        checked(ROOT/p, expected, 'CMA1-accepted-C-cloud-scope')
    return info


def prepare(r):
    """Build/load every P/G C fold cloud, seal all, and return no real targets."""
    folds = _folds(r)
    marker = directory(r)/'complete.json'
    if marker.exists():
        info = _accepted(r)
        return {kind: [_unpack(artifact(ROOT/p)) for p in info['clouds'][kind]]
                for kind in ['P', 'G']}
    a = adapter()
    result, paths, files, scope_audits = {'P': [], 'G': []}, {'P': [], 'G': []}, {}, []
    for fold in folds:
        for kind in ['P', 'G']:
            guard()
            current = directory(r)/kind/('fold-'+str(fold['index']))
            aa, bb = _frames(r, kind, fold['train_tokens'])
            pool = a.fit_kernel(aa, bb, kind, current/'kernel')
            scoped = audit_pool_scope(pool, fold['train_tokens'], fold['held_tokens'])
            scoped.update(task_id=r['id'], kind=kind, held_fold=fold['index'])
            scope_audits.append(scoped)
            q, _ = _frames(r, kind, fold['held_tokens'], held=True)
            key = 'CMA1-C4-v1|'+r['id']+'|fold='+str(fold['index'])
            for visit, frame in q.groupby('local_visit', sort=True):
                guard()
                cp = current/'clouds'/(hashlib.sha256(str(visit).encode()).hexdigest()+'.pt')
                if cp.exists():
                    meta = read(cp.with_suffix('.json'))
                    require(meta['task_id'] == r['id'] and meta['kind'] == kind and
                            meta['held_fold'] == fold['index'] and
                            meta['input_sha256'] == pool['input_sha256'] and
                            meta['purpose'] == 'CMA1-C-fit' and meta['key'] == key and
                            meta['M'] == M_TRAIN and meta['cloud_version'] == CLOUD_VERSION,
                            'Existing C OOF cloud provenance mismatch')
                    cloud = _unpack(artifact(cp))
                else:
                    require(not cp.with_suffix('.json').exists(), 'Incomplete C cloud snapshot')
                    cloud = make_visit(pool, frame.reset_index(drop=True), M_TRAIN,
                                       'CMA1-C-fit', key)
                    cloud.update(task_id=r['id'], kind=kind, held_fold=fold['index'],
                        train_tokens=sorted(fold['train_tokens']),
                        held_tokens=sorted(fold['held_tokens']))
                    put(cp, _pack(cloud), task_id=r['id'], kind=kind,
                        held_fold=fold['index'], input_sha256=pool['input_sha256'],
                        purpose='CMA1-C-fit', key=key, M=M_TRAIN,
                        cloud_version=CLOUD_VERSION, frozen_code_sha256=a.code_sha256)
                require(cloud['content_token'] in fold['held_tokens'] and
                        cloud['train_tokens'] == sorted(fold['train_tokens']) and
                        cloud['held_tokens'] == sorted(fold['held_tokens']) and
                        cloud['held_fold'] == fold['index'] and cloud['zero_replay']['passed'],
                        'C cloud held/train/zero-replay identity changed')
                result[kind].append(cloud)
                paths[kind].append(rel(cp))
            # All new Ridge tensors, sidecars and cloud payloads belong to this
            # fold. Record them before releasing the temporary pool.
            for p in sorted(current.rglob('*')):
                if p.is_file():
                    files[rel(p)] = sha(p)
            del pool
    expected_visits = 4*len(r['C_contents'])
    for kind in ['P', 'G']:
        require(len(result[kind]) == expected_visits and
                len({v['local_visit'] for v in result[kind]}) == expected_visits,
                'C OOF complete visit coverage changed')
        counts = pd.Series([v['content_token'] for v in result[kind]]).value_counts()
        require(counts.eq(4).all(), 'C OOF did not generate every content four times')
    audit_path = directory(r)/'scope-audits.json'
    write(audit_path, dict(passed=True, task_id=r['id'], audits=scope_audits,
                           teacher_cross_fitted=False, generator_cross_fitted=True))
    files[rel(audit_path)] = sha(audit_path)
    info = dict(passed=True, version=VERSION, task_id=r['id'], kind=r['kind'],
        C_folds=r['C_folds'], clouds=paths, files=files, views=M_TRAIN,
        purpose='CMA1-C-fit', seed=SEED, visits_per_kind=expected_visits,
        logical_Ridge=sum(v['logical_ridge'] for v in scope_audits),
        frozen_code_sha256=a.code_sha256, held_real_post_consumed=False,
        source_query_reads=0, actual_H_reads=0, target_U_training_reads=0)
    require(not marker.exists(), 'C OOF seal already exists')
    write(marker, info)
    return result


def target_frames(r, kind):
    """Independent post-only target read after this task's complete cloud seal."""
    _accepted(r)
    require(kind in {'P', 'G'}, 'Unknown C target relation')
    identity = ['content_token', 'local_visit']
    expected = sorted(token('pq-content:', c) for c in r['C_contents'])
    filt = [('content_token', 'in', expected)]
    if kind == 'P':
        d = package(r, 'C-paired', 'C-oof-target-P',
                    columns=identity+['post_'+v for v in ATOMIC], filters=filt)
        frame = d[identity].copy()
        frame[ATOMIC] = d[['post_'+v for v in ATOMIC]].to_numpy()
    else:
        frame = package(r, 'C-group-post', 'C-oof-target-G',
                        columns=identity+ATOMIC, filters=filt)
    require(sorted(frame.content_token.astype(str).unique()) == expected,
            'C target content scope differs from generated C')
    a = adapter()
    rows = []
    for visit, g in frame.groupby('local_visit', sort=True):
        require(g.content_token.nunique() == 1, 'C target visit spans contents')
        atom = tensor(g[ATOMIC])[None]
        features, _ = a.summarize_views(atom)
        row = dict(content_token=str(g.content_token.iloc[0]), local_visit=str(visit))
        row.update(zip(POS, features[0].detach().cpu().tolist()))
        rows.append(row)
    out = pd.DataFrame(rows, columns=identity+POS)
    require(len(out) == 4*len(expected) and out.local_visit.is_unique and
            out.groupby('content_token').size().eq(4).all(),
            'C targets lack four independent side-local repeats')
    return out
