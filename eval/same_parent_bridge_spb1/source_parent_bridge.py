"""SPB1 trusted, metadata-only same-source-parent identity bridge.

No tensor, flow-feature, model or query reader is present.  ``build`` receives
certified old members and a checked metadata-reader callback.  ``produce`` is
the narrow Arrow producer for a caller that owns the certified native SHA.
Original session IDs never leave the producer/validator as bridge fields.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

VERSION = 'SPB1-source-parent-metadata-bridge-v1'
METADATA_COLUMNS = ['session_id', 'protocol', 'content_id', 'label_id', 'repetition']
SOURCE_POST_COLUMNS = ['visit_token', 'protocol', 'content_id', 'label_id']
LABELS = (
    'bing.com::search_results_view', 'developer.mozilla.org::document_view',
    'github.com::repository_view', 'wikipedia.org::article_view',
    'youtube.com::search_results_view', 'youtube.com::video_playback')


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('SPB1 source-parent bridge: ' + message)


def legacy_token(prefix, value):
    """Exact CC1 common.py::token, independently source-audited before use.

    The old function has no extra key or separator: sha256(prefix+str(value)).
    Changing an inherited salt must fail the bijection, never trigger guessing.
    """
    return hashlib.sha256((prefix + str(value)).encode()).hexdigest()


def _task(task):
    require(task.get('kind') == 'source' and len(task['sources']) == 2 and
            len(set(task['sources'])) == 2 and len(task['train_contents']) == 18 and
            len(task['U_contents']) == 6 and len(task['C_contents']) == 12 and
            len(task['validation_contents']) == 6 and len(set(task['missing'])) == 2,
            'exact original source-task dimensions required')
    require(set(task['U_contents']).isdisjoint(task['C_contents']) and
            set(task['U_contents']) | set(task['C_contents']) == set(task['train_contents']) and
            set(task['train_contents']).isdisjoint(task['validation_contents']) and
            task['target'] == task['query_deployment'] and
            task['query_deployment'] not in task['sources'] and
            task['excluded_deployment'] not in [*task['sources'], task['query_deployment']],
            'source/actual-target and U/C/query isolation failed')


def _members(values, task, name):
    """Keep original full-risk row indices while ignoring the 48 C rows."""
    frame = pd.DataFrame(values).copy()
    require(len(frame) in (384, 432), name + ' exact original generated-member size')
    if 'row_index' not in frame:
        frame['row_index'] = np.arange(len(frame)) + (48 if len(frame) == 384 else 0)
    require(frame.row_index.notna().all() and frame.row_index.is_unique,
            name + ' original full-risk row indices missing or duplicated')
    require(np.array_equal(frame.row_index.to_numpy(), frame.row_index.to_numpy().astype(np.int64)),
            name + ' row indices must be integers')
    frame['row_index'] = frame.row_index.astype(np.int64)
    if len(frame) == 432:
        require(set(frame.row_index) == set(range(432)), name + ' full original row indices changed')
        c = frame[frame.row_index.lt(48)]
        if 'slot_type' in c:
            require(c.slot_type.eq('real-C').all(), name + ' first48 rows are not original true C')
        frame = frame[frame.row_index.ge(48)].copy()
    require(set(frame.row_index) == set(range(48, 432)), name + ' U rows must be full-risk indices48..431')
    required = {'parent_token', 'content_id', 'class_id', 'view'}
    require(required <= set(frame), name + ' required generated lineage columns missing')
    if 'source_deployment' not in frame:
        require('protocol' in frame, name + ' source deployment missing')
        frame['source_deployment'] = frame.protocol
    if 'protocol' in frame:
        require(frame.protocol.eq(frame.source_deployment).all(), name + ' conflicting source protocols')
    if 'visit_token' in frame:
        require(frame.visit_token.eq(frame.parent_token).all(), name + ' generated parent/pre token mismatch')
    if 'source_task_id' in frame:
        require(frame.source_task_id.eq(task['id']).all(), name + ' foreign source-task member')
    require(not frame[list(required) + ['source_deployment']].isna().any().any(), name + ' missing generated lineage')
    require(set(frame.content_id) == set(task['U_contents']) and
            set(frame.source_deployment) == set(task['sources']) and
            set(map(int, frame.class_id)) == set(map(int, task['missing'])),
            name + ' generated source U cohort changed')
    require(np.array_equal(frame['view'].to_numpy(), frame['view'].to_numpy().astype(np.int64)),
            name + ' view identity must be integer')
    frame['view'] = frame['view'].astype(np.int64)
    groups = {}
    for parent, part in frame.groupby('parent_token', sort=True):
        part = part.sort_values('view')
        require(len(part) == 8 and part['view'].tolist() == list(range(8)), name + ' complete M8 parent required')
        for field in ('content_id', 'source_deployment', 'class_id'):
            require(part[field].nunique() == 1, name + ' parent spans conflicting ' + field)
        if 'label_id' in part:
            require(part.label_id.nunique() == 1 and
                    part.label_id.iloc[0] == LABELS[int(part.class_id.iloc[0])], name + ' wrong business label')
        first = part.iloc[0]
        groups[str(parent)] = dict(content_id=str(first.content_id),
            source_deployment=str(first.source_deployment), class_id=int(first.class_id),
            rows=[int(v) for v in part.row_index])
    require(len(groups) == 48, name + ' exactly48 source U parents required')
    return groups


def _source_post(frame, task):
    frame = pd.DataFrame(frame).copy().reset_index(drop=True)
    require(set(frame) == set(SOURCE_POST_COLUMNS),
            'source-post reader must project only four identity columns, not new post numerics')
    require(len(frame) == 144 and frame.visit_token.is_unique and not frame.isna().any().any(),
            'source-post identity package must be original144 distinct visits')
    require(set(frame.protocol) == set(task['sources']) and
            set(frame.content_id) == set(task['train_contents']) and
            frame.groupby(['protocol', 'content_id']).size().eq(4).all(),
            'source-post metadata source/content/four-repeat cohort changed')
    order = frame.sort_values(['protocol', 'visit_token']).reset_index(drop=True)
    require(frame.equals(order), 'source-post original protocol/token order must be preserved, never silently sorted')
    ys = frame.label_id.map(dict(zip(LABELS, range(6))))
    require(ys.notna().all() and set(ys.astype(int)) == set(range(6)), 'source-post six-class metadata invalid')
    u = frame[ys.isin(task['missing'])].copy()
    require(len(u) == 48 and set(u.content_id) == set(task['U_contents']),
            'source-post U order does not match original RR48 suffix')
    # This is the original source_select.prepare take-order, not a new sort.
    u['rr_row_index'] = np.arange(48, 96, dtype=np.int64)
    return u.set_index('visit_token', drop=False)


def validate_metadata_bridge(task, source_post_metadata_frame, generated_members_P,
                             generated_members_G, native_metadata_frame):
    """Pure identity/membership logic; receives metadata only and performs no I/O."""
    _task(task)
    post = _source_post(source_post_metadata_frame, task)
    p = _members(generated_members_P, task, 'P')
    g = _members(generated_members_G, task, 'G')
    require(set(p) == set(g), 'P/G generated pre-parent identity sets differ')
    for key in p:
        require({f: p[key][f] for f in ('content_id', 'source_deployment', 'class_id')} ==
                {f: g[key][f] for f in ('content_id', 'source_deployment', 'class_id')},
                'P/G parent lineage differs')
    raw = pd.DataFrame(native_metadata_frame).copy()
    require(set(raw) in (set(METADATA_COLUMNS), set(METADATA_COLUMNS + ['fold'])),
            'native projection must contain only registered metadata fields')
    require(len(raw) > 0 and not raw.isna().any().any(), 'native source identity metadata empty/incomplete')
    require(set(raw.protocol) == set(task['sources']) and set(raw.content_id) == set(task['U_contents']),
            'native metadata projection contains forbidden target, C or query scope')
    require(np.array_equal(raw.repetition.to_numpy(), raw.repetition.to_numpy().astype(np.int64)) and
            set(raw.repetition.astype(int)) == {1, 2, 3, 4}, 'native exact repetition1..4 required')
    raw['repetition'] = raw.repetition.astype(np.int64)
    for field in ('protocol', 'content_id', 'label_id', 'repetition'):
        require(raw.groupby('session_id')[field].nunique().eq(1).all(), 'one actual source session has conflicting '+field)
    if 'fold' in raw:
        require(raw.groupby('session_id')['fold'].nunique().eq(1).all(), 'source session spans conflicting global folds')
        if 'outer' in task:
            require(not raw['fold'].eq(int(task['outer'])).any(), 'global held outer content entered source bridge')
    parents = raw.drop_duplicates('session_id').reset_index(drop=True)
    require(len(parents) == 48 and parents.groupby(['protocol', 'content_id']).size().eq(4).all() and
            not parents.duplicated(['protocol', 'content_id', 'repetition']).any(),
            'exact48 parents and four distinct repeats per source content required')
    ys = parents.label_id.map(dict(zip(LABELS, range(6))))
    require(ys.notna().all() and set(ys.astype(int)) == set(task['missing']), 'native source U business metadata invalid')
    require(parents.assign(class_id=ys).groupby(['protocol', 'class_id']).size().eq(12).all(),
            'source task needs12 parents per source deployment/business')
    rows = []
    for record in parents.to_dict('records'):
        before = legacy_token('pq1-pre:', record['session_id'])
        after = legacy_token('pq1-post:', record['session_id'])
        require(before in p and after in post.index, 'legacy salt/source visit bijection failed; row-order fallback forbidden')
        pm, gm, rm = p[before], g[before], post.loc[after]
        label = LABELS.index(record['label_id'])
        for name, member in [('P', pm), ('G', gm)]:
            require(member['content_id'] == record['content_id'] and member['source_deployment'] == record['protocol']
                    and member['class_id'] == label, name + ' native/pre parent lineage mismatch')
        require(rm['protocol'] == record['protocol'] and rm['content_id'] == record['content_id'] and
                rm['label_id'] == record['label_id'], 'native/post/RR metadata lineage mismatch')
        rows.append(dict(source_task_id=task['id'],
            opaque_parent_key=legacy_token('SPB1-source-parent:'+task['id']+':', record['session_id']),
            pre_visit_token=before, post_visit_token=after, generated_parent_token=before,
            source_deployment=record['protocol'], content_id=record['content_id'],
            content_key=record['content_id'], class_id=label, repetition=int(record['repetition']),
            rr_row_index=int(rm['rr_row_index']), p_view_rows=pm['rows'], g_view_rows=gm['rows']))
    bridge = pd.DataFrame(rows).sort_values('pre_visit_token').reset_index(drop=True)
    for field in ('opaque_parent_key', 'pre_visit_token', 'post_visit_token', 'rr_row_index'):
        require(bridge[field].is_unique, 'bridge is not a bijection: '+field)
    require(set(bridge.pre_visit_token) == set(p) and set(bridge.post_visit_token) == set(post.index) and
            set(bridge.rr_row_index) == set(range(48, 96)), 'bridge missed a frozen P/G or RR parent')
    donors = {}
    for _, block in bridge.groupby(['source_deployment', 'content_id'], sort=True):
        lookup = block.set_index('repetition').rr_row_index.to_dict()
        require(set(lookup) == {1, 2, 3, 4}, 'REP four-repeat block incomplete')
        for row in block.to_dict('records'):
            donors[row['pre_visit_token']] = int(lookup[int(row['repetition']) % 4 + 1])
    bridge['rep_donor_rr_row_index'] = bridge.pre_visit_token.map(donors).astype(np.int64)
    require(bridge.rep_donor_rr_row_index.is_unique and
            set(bridge.rep_donor_rr_row_index) == set(bridge.rr_row_index) and
            bridge.rep_donor_rr_row_index.ne(bridge.rr_row_index).all(),
            'REP must be a no-self bijection of the same RR vector set')
    for column in ('p_view_rows', 'g_view_rows'):
        actual = [i for values in bridge[column] for i in values]
        require(len(actual) == len(set(actual)) == 384 and set(actual) == set(range(48, 432)),
                'bridge generated view-row partition incomplete: '+column)
    require('session_id' not in bridge and not any(str(c).startswith(('pre_', 'post_'))
            for c in bridge if c not in ('pre_visit_token', 'post_visit_token')),
            'raw session identity or numerical pre/post column escaped bridge')
    audit = dict(passed=True, version=VERSION, source_task_id=task['id'],
        native_metadata_rows=len(raw), source_U_parents=48, source_post_original_rows=144,
        generated_views_per_kind=384, views_per_parent=8, RR_rows=[48, 95],
        parents_per_source_business=12, contents_per_source_business=3,
        exact_old_salt='sha256((prefix+str(value)).encode()); prefix=pq1-pre:/pq1-post:',
        source_post_order_preserved=True, one_to_one=True, P_G_parents_equal=True,
        REP_policy='within-source/content repetition1->2->3->4->1', REP_no_self=True,
        raw_session_ids_exported=False, new_source_pre_numeric_columns=0,
        new_source_post_numeric_columns=0, new_source_post_flow_package=False,
        actual_H_reads=0, source_query_pre_reads=0, target_U_training_numeric_reads=0)
    return bridge, audit


def build(task, source_post_metadata_frame, generated_members_P, generated_members_G,
          native_descriptor, checked_read_native_callback=None):
    """Use a caller-certified reader; never silently open an arbitrary path.

    Callback keyword API: task, descriptor, columns, filter_protocols,
    filter_contents. It must verify the registered native SHA before reading,
    use Arrow filtering before projection/materialization, and log metadata I/O.
    """
    _task(task)
    require(callable(checked_read_native_callback), 'checked metadata projection callback required')
    require(isinstance(native_descriptor, dict) and isinstance(native_descriptor.get('path'), str) and
            isinstance(native_descriptor.get('sha256'), str) and len(native_descriptor['sha256']) == 64,
            'caller must supply the previously certified native descriptor')
    raw = checked_read_native_callback(task=task, descriptor=native_descriptor,
        columns=list(METADATA_COLUMNS), filter_protocols=sorted(task['sources']),
        filter_contents=sorted(task['U_contents']))
    bridge, audit = validate_metadata_bridge(task, source_post_metadata_frame,
        generated_members_P, generated_members_G, raw)
    audit.update(native_path=native_descriptor['path'], native_sha256=native_descriptor['sha256'],
                 trusted_projection_before_materialization=True)
    return bridge, audit


def produce(task, native_path, source_post_metadata_frame, generated_members_P, generated_members_G,
            guard=None, log=None, *, native_sha256, verify_callback):
    """Narrow native metadata projection for a SHA-owning trusted controller."""
    import pyarrow.dataset as ds
    guard = guard or (lambda: None)
    log = log or (lambda row: None)
    require(callable(verify_callback), 'native expected digest must be independently verified by the owner')
    descriptor = dict(path=str(native_path), sha256=str(native_sha256))
    def reader(*, task, descriptor, columns, filter_protocols, filter_contents):
        guard()
        verify_callback(Path(descriptor['path']), descriptor['sha256'], 'SPB1 source-parent metadata-only native')
        require(columns == METADATA_COLUMNS and filter_protocols == sorted(task['sources']) and
                filter_contents == sorted(task['U_contents']), 'producer projection request changed')
        filt = (ds.field('protocol').isin(filter_protocols) & ds.field('content_id').isin(filter_contents))
        raw = ds.dataset(str(native_path)).to_table(columns=columns, filter=filt).to_pandas()
        log(dict(operation='source_parent_metadata_projection', numerical=False,
            path=descriptor['path'], sha256=descriptor['sha256'], source_task_id=task['id'],
            columns=columns, filter_protocols=filter_protocols, filter_contents=filter_contents,
            rows=len(raw), filtered_before_materialization=True, actual_H_reads=0,
            source_query_pre_reads=0, target_U_training_numeric_reads=0,
            new_pre_post_numeric_columns=0))
        guard()
        return raw
    return build(task, source_post_metadata_frame, generated_members_P, generated_members_G,
                 descriptor, reader)
