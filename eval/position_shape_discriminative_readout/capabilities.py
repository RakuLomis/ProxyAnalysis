"""PSD1 exact source-query post/label readers behind immutable local barriers.

Actual H, target-U training values and query-pre have no reader.  This file
does not infer permissions from a directory name or scan unregistered files.
"""
from common import *

POST_COLUMNS = ['visit_id'] + ['Z167-POS_'+v for v in REPCOLS]
LABEL_COLUMNS = ['visit_id', 'content_id', 'label_id', 'protocol', 'is_U']


def registered_source(s):
    registered = {v['id']: v for v in contract()['source_tasks']}
    require(s.get('kind') == 'source' and s.get('id') in registered
            and s == registered[s['id']], 'PSD1 exact immutable source-task capability')
    parent = {v['id']: v for v in contract()['roles']}[s['parent_role_id']]
    require(set(s['train_contents']).isdisjoint(s['validation_contents'])
            and set(s['train_contents']) | set(s['validation_contents']) == set(parent['train_contents'])
            and (set(s['train_contents']) | set(s['validation_contents'])).isdisjoint(parent['validation_contents']),
            'PSD1 source query closure within the actual outer training set')
    return parent


def source_query(s, kind, barrier):
    """Read post only after 36 source models; labels only after 864 predictions."""
    require(kind in {'post', 'label'}, 'PSD1 only source post/label query capabilities')
    parent = registered_source(s)
    marker = Path(barrier)
    expected = OUT/'selection'/parent['id']/('models-complete.json' if kind == 'post'
                                           else 'predictions-complete.json')
    require(marker.resolve() == expected.resolve(), 'PSD1 query exact role barrier path')
    receipt = sealed(marker)
    require(receipt['role_id'] == parent['id'] and s['id'] in receipt['source_task_ids']
            and len(receipt['source_task_ids']) == 2, 'PSD1 source query role/source barrier membership')
    require(receipt.get('models') == 36 if kind == 'post' else receipt.get('rows') == 864,
            'PSD1 complete source-candidate/prediction barrier')
    name = 'source-query-'+kind
    entry = contract()['packages'][s['id']][name]
    path, side = ROOT/entry['path'], ROOT/entry['metadata_path']
    # Checked expected values are inherited from the PTP contract; do not hash
    # an unknown current payload and add it as its own authority.
    checked(side, contract()['fixed'][rel(side)], 'PSD1 exact source query metadata')
    meta = read(side)
    columns = POST_COLUMNS if kind == 'post' else LABEL_COLUMNS
    require(meta['role_id'] == s['id'] and meta['kind'] == name and meta['rows'] == 24
            and meta['sha256'] == contract()['fixed'][rel(path)] == entry['sha256']
            and set(columns) <= set(meta['columns']), 'PSD1 source query schema and identity')
    require('/packages/source/' in rel(path) and path.name == name+'.parquet',
            'PSD1 source query is an immutable role-partitioned package')
    checked(path, meta['sha256'], 'PSD1 narrow source query payload')
    frame = ds.dataset(str(fs(path))).to_table(columns=columns).to_pandas()
    require(len(frame) == 24 and frame.visit_id.is_unique and not frame[columns].isna().any().any(),
            'PSD1 source query 24 distinct valid visits')
    if kind == 'post':
        frame = frame.rename(columns=dict(zip(POST_COLUMNS[1:], REPCOLS)))
        require(list(frame) == ['visit_id', *REPCOLS]
                and np.isfinite(frame[REPCOLS].to_numpy(dtype=np.float64)).all(),
                'PSD1 source inference only receives post numeric coordinates')
    else:
        y = truths(frame)
        require(set(frame.content_id) == set(s['validation_contents'])
                and frame.groupby('content_id').size().eq(4).all()
                and set(frame.protocol) == {s['query_deployment']}
                and np.array_equal(frame.is_U.to_numpy(bool), np.isin(y, s['missing']))
                and int(frame.is_U.sum()) == 8, 'PSD1 source label scope/true U membership')
    audit_read(path, 'PSD1-source-query-'+kind, source_query_authorized=True,
        role_id=parent['id'], source_task_id=s['id'], role_target=parent['target'],
        query_deployment=s['query_deployment'], side='post' if kind == 'post' else 'metadata',
        package=name, rows=24, columns=columns, barrier=rel(marker), barrier_sha256=sha(marker),
        sha256=meta['sha256'], actual_H_reads=0, target_U_training_numeric_reads=0)
    return frame
