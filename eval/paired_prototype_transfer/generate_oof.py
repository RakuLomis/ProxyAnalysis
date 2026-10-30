"""New source-pre C-OOF views; old target-C clouds cannot be reused here."""
from common import *
import hashlib
import numpy as np
import pandas as pd
import torch
from kernel_adapter import adapter, load_pool, pool_asset


VERSION = 'PTP1-source-pre-C-fourfold-M8-v1'
PURPOSE = 'PTP1-source-C-oof'
M = 8
SEED = 20261019
IDENTITY = ['visit_token', 'protocol', 'content_id', 'label_id']


def _query(r, fold_index, frame):
    require(r['kind'] == 'outer', 'PTP1 source OOF P/G is formal-role only')
    folds = [f for f in r['C_folds'] if f['index'] == int(fold_index)]
    require(len(folds) == 1, 'Unregistered source OOF fold')
    fold = folds[0]
    columns = ['content_token', 'local_visit', *IDENTITY, *ATOMIC]
    require(all(v in frame for v in columns) and len(frame) > 0,
            'Source OOF query identity or atomic schema missing')
    q = frame[columns].copy().reset_index(drop=True)
    require(not q[columns].isna().any().any(), 'Missing source OOF values')
    require(np.isfinite(q[ATOMIC].to_numpy(dtype=np.float64)).all(),
            'Nonfinite source OOF query')
    require(set(q.protocol.astype(str)) == set(r['sources']),
            'Source OOF query includes target or omits source deployment')
    require(sorted(q.content_id.astype(str).unique()) == sorted(fold['held_contents']) and
            sorted(q.content_token.astype(str).unique()) == sorted(fold['held_tokens']),
            'Source OOF query is not exactly the held C content set')
    require(not set(q.content_id.astype(str)) & set(r['validation_contents']),
            'Evaluation content entered source OOF query')
    require(np.array_equal(q.content_token.astype(str).to_numpy(),
                           q.content_id.map(lambda c: token('pq-content:', c)).to_numpy()),
            'Source OOF opaque content identity mismatch')
    require(q.local_visit.astype(str).equals(q.visit_token.astype(str)),
            'Source OOF local visit is not its own pre-side visit token')
    require(q.groupby('visit_token')[['protocol', 'content_id', 'label_id', 'content_token']]
            .nunique().eq(1).all().all(), 'Source OOF parent visit spans identities')
    visits = q[IDENTITY].drop_duplicates()
    require(visits.visit_token.is_unique and
            len(visits) == len(r['sources'])*len(fold['held_contents'])*4 and
            visits.groupby(['protocol', 'content_id']).size().eq(4).all(),
            'Source OOF requires all four complete parent visits per source/content')
    require(q.groupby('content_id').label_id.nunique().eq(1).all(),
            'Source OOF content has conflicting business labels')
    digest = hashlib.sha256((VERSION+'|'+r['id']+'|'+str(fold_index)).encode())
    digest.update(pd.util.hash_pandas_object(q[columns], index=False).to_numpy().tobytes())
    return q, fold, visits, digest.hexdigest()


def _validate_output(d, visits):
    expected = [*IDENTITY, 'view', *REPCOLS]
    require(list(d) == expected and len(d) == M*len(visits), 'Source OOF output shape changed')
    require(not d.duplicated(['visit_token', 'view']).any(), 'Duplicate source OOF view')
    require(d.groupby('visit_token').size().eq(M).all() and
            set(d.visit_token) == set(visits.visit_token) and
            sorted(d.view.unique()) == list(range(M)), 'Incomplete M8 parent visit coverage')
    reference = visits.set_index('visit_token')
    for column in IDENTITY[1:]:
        require(d[column].astype(str).equals(d.visit_token.map(reference[column]).astype(str)),
                'Generated source identity changed: '+column)
    require(np.isfinite(d[REPCOLS].to_numpy(dtype=np.float64)).all(),
            'Nonfinite generated source OOF representation')
    return dict(passed=True, parent_visits=len(visits), views=M, rows=len(d),
                schema=expected, complete_parent_visits=True)


def generate_source(r, kind, fold_index, frame):
    """Generate held *source* pre through certified C-train kernel, then aggregate.

    The caller supplies its already-authorized source-pre-flow projection.  This
    function never opens a query, H, U-training or historical C-paired package.
    All eight complete atomic visits are decoded before POS167 aggregation.
    """
    guard()
    require(kind in {'P', 'G'}, 'Unknown source OOF relation')
    q, fold, visits, query_hash = _query(r, fold_index, frame)
    entry = pool_asset(r, kind, fold_index)
    a = adapter()
    key = 'PTP1|'+r['id']+'|fold='+str(int(fold_index))
    directory = OUT/'source-oof'/r['id']/kind/('fold-'+str(int(fold_index)))
    payload, marker = directory/'views.parquet', directory/'complete.json'
    provenance = dict(version=VERSION, task_id=r['id'], kind=kind,
        held_fold=int(fold_index), M=M, seed=SEED, purpose=PURPOSE, key=key,
        key_sha256=hashlib.sha256(key.encode()).hexdigest(), query_sha256=query_hash,
        kernel_path=entry['path'], kernel_sha256=entry['sha256'],
        kernel_input_sha256=entry['input_sha256'],
        train_tokens=sorted(fold['train_tokens']), held_tokens=sorted(fold['held_tokens']),
        frozen_code_sha256=a.code_sha256, source_only=True,
        held_target_pre_consumed=False, held_real_post_consumed=False,
        query_pre_reads=0, H_pre_reads=0, target_U_training_numeric_reads=0,
        generation_order='complete-atomic-decode_then-per-view-POS167_then-parent-mean',
        posthoc_clipping=False, retries=0)
    if marker.exists():
        info = read(marker)
        require(info.get('passed') is True and
                all(info.get(k) == v for k, v in provenance.items()),
                'Source OOF cache provenance changed')
        require(info['payload_path'] == rel(payload), 'Source OOF cache path changed')
        checked(payload, info['payload_sha256'], 'PTP1-source-oof-view-cache')
        audit_path = directory/'generation-audit.json'
        require(info['generation_audit_path'] == rel(audit_path),
                'Source OOF cached audit path changed')
        checked(audit_path, info['generation_audit_sha256'], 'PTP1-source-oof-sampling-audit')
        result = pd.read_parquet(payload)
        _validate_output(result, visits)
        return result
    require(not payload.exists(), 'Unsealed source OOF payload; no silent overwrite')
    pool = load_pool(r, kind, fold_index)
    require(pool['kind'] == kind, 'Source OOF crossed P/G kernel capability')
    atomic, sampling = a.generate(pool, q, kind+'-V', M, PURPOSE, key)
    require(sampling['method'] == kind+'-V' and sampling['M'] == M and
            sampling['seed'] == SEED and sampling['pool_sha256'] == entry['input_sha256'] and
            sampling['shared_query_input'] == 'pre-only' and
            sampling['posthoc_clipping'] is False and sampling['retry_count'] == 0,
            'Frozen source OOF sampler audit changed')
    a.validate(atomic)
    records, aggregation = [], []
    for visit, positions in q.groupby('visit_token', sort=True).indices.items():
        guard()
        ix = np.asarray(positions)
        identity = q.iloc[int(ix[0])][IDENTITY].to_dict()
        summary, audit = a.summarize_views(atomic[:, ix, :])
        require(summary.shape == (M, 167) and len(REPCOLS) == 167,
                'Frozen source OOF POS167 shape changed')
        values = summary.detach().cpu().numpy()
        for view in range(M):
            records.append(dict(**identity, view=view, **dict(zip(REPCOLS, values[view]))))
        aggregation.append(dict(visit_token=str(visit), connections=len(ix), views=M,
            p0=audit['p0'].detach().cpu().tolist(),
            F_pos=audit['F_pos'].detach().cpu().tolist()))
    result = pd.DataFrame(records, columns=[*IDENTITY, 'view', *REPCOLS])
    validation = _validate_output(result, visits)
    torch.cuda.synchronize(device())
    save(result, payload)
    audit_path = directory/'generation-audit.json'
    write(audit_path, dict(passed=True, **provenance, sampling=sampling,
                           aggregation=aggregation, output_validation=validation,
                           source_query_connections=len(q)))
    write(marker, dict(passed=True, **provenance, payload_path=rel(payload),
        payload_sha256=sha(payload), generation_audit_path=rel(audit_path),
        generation_audit_sha256=sha(audit_path), rows=len(result),
        parent_visits=len(visits), source_query_connections=len(q)))
    del atomic, pool
    return result
