"""MUR1 full-six-class same-source-parent bridge; metadata in, metadata out.

There are no file, Arrow, tensor or model readers.  The caller owns the exact
historical SHA authority and must filter metadata before passing it here.
Session identifiers are used only to reproduce the certified token algorithm;
they are never returned in bridge records or diagnostics.
"""
from __future__ import annotations

import hashlib
import numpy as np
import pandas as pd

VERSION = 'MUR1-full-six-source-parent-metadata-bridge-v1'
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')
METADATA_COLUMNS = ('session_id', 'protocol', 'content_id', 'label_id', 'repetition')


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MUR1 source-parent bridge: ' + str(message))


def token(prefix, value):
    return hashlib.sha256((prefix + str(value)).encode()).hexdigest()


def scope_spec(scope):
    level = scope.get('level', scope.get('kind'))
    require(level in ('source', 'outer'), 'explicit source/outer scope')
    n, ns, nc, per_class_contents = (144, 2, 48, 3) if level == 'source' else (288, 3, 64, 4)
    require(isinstance(scope.get('id'), str) and len(scope['id']) > 0
            and len(scope['sources']) == len(set(scope['sources'])) == ns
            and len(scope['train_contents']) == len(set(scope['train_contents'])) == 6 * per_class_contents
            and len(scope['validation_contents']) == len(set(scope['validation_contents'])) == 6
            and not set(scope['train_contents']) & set(scope['validation_contents'])
            and len(scope['C_contents']) == len(set(scope['C_contents'])) == 4 * per_class_contents
            and len(scope['U_contents']) == len(set(scope['U_contents'])) == 2 * per_class_contents
            and set(scope['C_contents']).isdisjoint(scope['U_contents'])
            and set(scope['C_contents']) | set(scope['U_contents']) == set(scope['train_contents'])
            and len(scope['missing']) == len(set(scope['missing'])) == 2
            and set(scope['missing']) <= set(range(6)), 'registered full-six scope dimensions and content partition')
    require(scope['target'] not in scope['sources'], 'target excluded from source parents')
    if level == 'source':
        require(scope['target'] == scope['query_deployment']
                and scope['excluded_deployment'] not in [*scope['sources'], scope['target']],
                'actual-target/pseudo-target/source isolation')
    return dict(level=level, parents=n, sources=ns, target_C=nc,
                contents_per_class=per_class_contents, parents_per_source_class=4 * per_class_contents,
                native_rows=8 * n, lp_rows=10 * n + nc)


def _integer(values, message):
    values = np.asarray(values)
    require(not pd.isna(values).any() and np.array_equal(values, values.astype(np.int64)), message)
    return values.astype(np.int64)


def _identity(row):
    parent = row.get('parent_token', row.get('visit_token'))
    deployment = row.get('source_deployment', row.get('protocol'))
    label = row.get('class_id')
    if label is None:
        require(row.get('label_id') in LABELS, 'canonical business label')
        label = LABELS.index(row['label_id'])
    require(parent is not None and deployment is not None and row.get('content_id') is not None,
            'complete source lineage')
    require(not isinstance(label, bool) and int(label) == label and int(label) in range(6),
            'integer canonical six-class identity')
    if row.get('label_id') is not None:
        require(row['label_id'] == LABELS[int(label)], 'label/class agreement')
    if row.get('protocol') is not None and row.get('source_deployment') is not None:
        require(row['protocol'] == row['source_deployment'], 'source deployment aliases agree')
    if row.get('parent_token') is not None and row.get('visit_token') is not None:
        require(row['parent_token'] == row['visit_token'], 'parent and visit token aliases agree')
    return str(parent), str(deployment), str(row['content_id']), int(label)


def _post_members(scope, members, spec):
    rows = list(members)
    require(len(rows) == spec['parents'], 'post members must be the original X block only')
    result = {}
    for i, row in enumerate(rows):
        parent, deployment, content, label = _identity(row)
        require(parent not in result, 'unique real source-post parent')
        require(deployment in scope['sources'] and content in scope['train_contents'], 'source-only post members')
        result[parent] = dict(source_deployment=deployment, content_id=content, class_id=label, post_row_index=i)
    return result


def _native_members(scope, members, spec, name):
    rows = list(members)
    require(len(rows) == spec['native_rows'], name + ' exact full-six native M8 row count')
    result = {}
    for i, row in enumerate(rows):
        parent, deployment, content, label = _identity(row)
        require(deployment in scope['sources'] and content in scope['train_contents'], name + ' source-only native members')
        view = row.get('view')
        require(not isinstance(view, bool) and view is not None and int(view) == view and int(view) in range(8),
                name + ' certified zero-based view 0..7')
        part = result.setdefault(parent, dict(source_deployment=deployment, content_id=content,
                                              class_id=label, rows={}))
        require(all(part[k] == v for k, v in [('source_deployment', deployment), ('content_id', content), ('class_id', label)])
                and int(view) not in part['rows'], name + ' unique consistent parent/view lineage')
        part['rows'][int(view)] = i
    require(len(result) == spec['parents'] and all(set(row['rows']) == set(range(8)) for row in result.values()),
            name + ' all source parents have complete M8')
    return result


def build_bridge(scope, post_members, native_members_P, native_members_G, raw_metadata):
    spec = scope_spec(scope)
    post = _post_members(scope, post_members, spec)
    native = {kind: _native_members(scope, rows, spec, kind)
              for kind, rows in [('P', native_members_P), ('G', native_members_G)]}
    require(set(native['P']) == set(native['G']), 'P/G native source-parent identity equality')
    for parent in native['P']:
        require(all(native['P'][parent][key] == native['G'][parent][key]
                    for key in ('source_deployment', 'content_id', 'class_id')), 'P/G native parent lineage equality')
    raw = pd.DataFrame(raw_metadata).copy()
    require(set(raw) in (set(METADATA_COLUMNS), set(METADATA_COLUMNS) | {'fold'})
            and len(raw) > 0 and not raw.isna().any().any(), 'strict metadata-only projection')
    require(set(raw.protocol) == set(scope['sources']) and set(raw.content_id) == set(scope['train_contents']),
            'caller metadata filtered to exact allowed sources x training contents')
    raw['repetition'] = _integer(raw.repetition, 'integer repetition identities')
    require(set(raw.repetition) == {1, 2, 3, 4}, 'fixed repetitions 1..4')
    for field in ('protocol', 'content_id', 'label_id', 'repetition'):
        require(raw.groupby('session_id')[field].nunique().eq(1).all(), 'one source session conflicts in ' + field)
    if 'fold' in raw:
        raw['fold'] = _integer(raw.fold, 'integer original fold')
        require(raw.groupby('session_id').fold.nunique().eq(1).all(), 'one source session spans folds')
        if 'outer' in scope:
            require(not raw.fold.eq(int(scope['outer'])).any(), 'global held content entered source bridge')
    parents = raw.drop_duplicates('session_id').reset_index(drop=True)
    require(len(parents) == spec['parents']
            and parents.groupby(['protocol', 'content_id']).size().eq(4).all()
            and not parents.duplicated(['protocol', 'content_id', 'repetition']).any(),
            'exact full-six source parents and four repeats')
    labels = parents.label_id.map(dict(zip(LABELS, range(6))))
    require(labels.notna().all() and set(labels.astype(int)) == set(range(6)), 'full-six metadata vocabulary')
    require(parents.assign(class_id=labels).groupby(['protocol', 'class_id']).size()
            .eq(spec['parents_per_source_class']).all(), 'exact parent count per source/business')
    content_labels = parents[['content_id', 'label_id']].drop_duplicates()
    require(content_labels.content_id.is_unique
            and content_labels.groupby('label_id').size().eq(spec['contents_per_class']).all(),
            'one canonical business per training content')
    rows = []
    for item in parents.to_dict('records'):
        before = token('pq1-pre:', item['session_id'])
        after = token('pq1-post:', item['session_id'])
        require(before in native['P'] and after in post, 'exact inherited pre/post salts; no row-order fallback')
        label = LABELS.index(item['label_id'])
        for name, member in [('P', native['P'][before]), ('G', native['G'][before]), ('post', post[after])]:
            require(member['source_deployment'] == item['protocol'] and member['content_id'] == item['content_id']
                    and member['class_id'] == label, name + ' raw/source lineage equality')
        rows.append(dict(scope_id=scope['id'],
            opaque_parent_key=token('MUR1-parent:' + scope['id'] + ':', item['session_id']),
            pre_visit_token=before, post_visit_token=after, generated_parent_token=before,
            source_deployment=item['protocol'], content_id=item['content_id'], class_id=label,
            repetition=int(item['repetition']), post_row_index=post[after]['post_row_index'],
            p_view_rows=[native['P'][before]['rows'][m] for m in range(8)],
            g_view_rows=[native['G'][before]['rows'][m] for m in range(8)]))
    rows.sort(key=lambda row: row['pre_visit_token'])
    for key in ('opaque_parent_key', 'pre_visit_token', 'post_visit_token', 'post_row_index'):
        require(len({row[key] for row in rows}) == spec['parents'], 'complete bijective bridge ' + key)
    for key in ('p_view_rows', 'g_view_rows'):
        index = [value for row in rows for value in row[key]]
        require(len(index) == len(set(index)) == spec['native_rows'] and set(index) == set(range(spec['native_rows'])),
                'complete native M8 row partition ' + key)
    require(all('session_id' not in row for row in rows), 'no raw sessions returned')
    audit = dict(passed=True, version=VERSION, scope_id=scope['id'], level=spec['level'],
        source_parents=spec['parents'], native_rows_per_kind=spec['native_rows'], views_per_parent=8,
        source_deployments=len(scope['sources']), businesses=6, repeats=[1, 2, 3, 4],
        parents_per_source_business=spec['parents_per_source_class'], original_post_order_preserved=True,
        P_G_parent_sets_equal=True, one_to_one=True, row_order_fallback=False,
        exact_tokens='sha256((prefix+str(session_id)).encode()); pq1-pre:/pq1-post:',
        source_metadata_rows=len(raw), session_ids_exported=False, new_source_pre_numeric_reads=0,
        query_reads=0, H_reads=0, target_U_training_numeric_reads=0)
    return rows, audit
