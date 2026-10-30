"""CC1 trusted, filtered package producer; query reads are phase gated.

Training material is filtered by protocol and content in Arrow before selecting
numeric columns.  No public worker receives a complete native table, a target-U
training row, an actual H/pre value, or a source-post connection package.
"""
from common import *
from capabilities import assert_task_scope, authorize
from representation import aggregate, columns, from_atomic, summarize
from feasible_connection import validate, encode, decode
import pyarrow.dataset as ds


META = ['session_id', 'protocol', 'content_id', 'label_id', 'fold',
        'pair_id', 'repetition']
TRAIN_PACKAGES = ['source-pre', 'source-post', 'C-post', 'C-paired',
                  'C-group-pre', 'C-group-post', 'source-pre-flow']


def scope(r):
    """A metadata expression; never load the rows excluded by this scope."""
    assert_task_scope(r)
    return ((ds.field('protocol').isin(r['sources']) &
             ds.field('content_id').isin(r['train_contents'])) |
            ((ds.field('protocol') == r['target']) &
             ds.field('content_id').isin(r['C_contents'])))


def _native_read(r, cols, filt, purpose):
    require(worker_kind() in {None, 'controller'},
            'Only trusted controller may produce filtered native packages')
    expected = contract()['fixed'][rel(NATIVE)]
    checked(NATIVE, expected, 'native-fixed-source')
    require(len(cols) == len(set(cols)), 'Duplicate native column projection')
    d = ds.dataset(NATIVE).to_table(columns=cols, filter=filt).to_pandas()
    READS.append(dict(path=rel(NATIVE), sha256=expected, role_id=r['id'],
                      purpose=purpose, numeric_columns=[c for c in cols
                      if c.startswith('pre_') or c.startswith('post_')],
                      columns=cols, rows=len(d), filtered_before_numeric=True,
                      worker=worker_kind()))
    return d


def _existing(r, name):
    p = rolepath(r) / (name + '.parquet')
    meta = p.with_suffix('.package.json')
    if not p.exists():
        require(not meta.exists(), 'Incomplete immutable package metadata')
        return None
    require(meta.exists(), 'Incomplete immutable package payload')
    info = read(meta)
    require(info['kind'] == name and info['role_id'] == r['id'],
            'Existing package role/kind mismatch')
    checked(p, info['sha256'], 'existing-produced-package')
    d = pd.read_parquet(p)
    require(list(d) == info['columns'] and len(d) == info['rows'],
            'Existing package schema mismatch')
    return d


def _store_once(r, name, d):
    old = _existing(r, name)
    if old is not None:
        pd.testing.assert_frame_equal(old, d, check_exact=True)
        return old
    store(r, name, d)
    return d


def _side(raw, side):
    d = raw[META].copy()
    d[ATOMIC] = raw[[side + '_' + f for f in ATOMIC]].to_numpy()
    # Exactly the frozen PQ2 independent-side visit convention.
    d['visit_token'] = d.session_id.map(lambda v: token('pq1-' + side + ':', v))
    return d


def _summaries(d):
    return aggregate(d).sort_values(['protocol', 'visit_token']).reset_index(drop=True)


def _check_raw_scope(r, raw):
    assert_task_scope(r)
    require(raw.pair_id.is_unique, 'Native paired connection identity collision')
    require(not raw.content_id.isin(r['validation_contents']).any(),
            'Query values entered training producer')
    require(not ((raw.protocol == r['target']) &
                 raw.content_id.isin(r['U_contents'])).any(),
            'Target U values entered training producer')
    if r['kind'] == 'source':
        require(not raw.protocol.eq(r['excluded_deployment']).any(),
                'Actual target values entered source task producer')
    require(set(raw.protocol) == set(r['sources']) | {r['target']},
            'Training deployment scope differs from registry')
    source_count, c_count = ((144, 48) if r['kind'] == 'source' else (288, 64))
    s = raw[raw.protocol.isin(r['sources'])]
    cp = raw[raw.protocol == r['target']]
    require(s.session_id.nunique() == source_count and
            cp.session_id.nunique() == c_count,
            'Native task visit resources changed')
    require(set(cp.content_id) == set(r['C_contents']), 'C content scope differs')
    require(set(cp.label_id) == {LABELS[j] for j in range(6)
                                if j not in r['missing']}, 'C business scope differs')
    visits = raw[META[:5] + ['repetition']].drop_duplicates()
    require(visits.session_id.is_unique, 'Visit has conflicting metadata')
    require(visits.groupby(['protocol', 'content_id']).size().eq(4).all() and
            set(visits.repetition) == {1, 2, 3, 4}, 'Four repeats per task content')
    return source_count, c_count


def _codec_audit(d):
    a = tensor(d[ATOMIC])
    validate(a)
    back, audit = decode(encode(a))
    require(torch.equal(back, a), 'Native codec exact roundtrip failed')
    return dict(roundtrip_exact=True, **audit)


def _parent_package(r, name):
    """Read only one of the seven already permitted PQ2 outer packages."""
    require(r['kind'] == 'outer' and name in TRAIN_PACKAGES,
            'Unpermitted PQ2 source package')
    p = PQ2 / 'packages' / r['id'] / (name + '.parquet')
    meta = p.with_suffix('.package.json')
    fixed = contract()['fixed']
    require(rel(p) in fixed and rel(meta) in fixed,
            'PQ2 package and sidecar must be registered before reuse')
    checked(meta, fixed[rel(meta)], 'frozen-PQ2-permitted-package-metadata')
    info = read(meta)
    require(info['sha256'] == fixed[rel(p)] and info['role_id'] == r['id']
            and info['kind'] == name, 'PQ2 package identity changed')
    checked(p, info['sha256'], 'frozen-PQ2-permitted-package')
    d = pd.read_parquet(p)
    require(list(d) == info['columns'] and len(d) == info['rows'],
            'PQ2 package schema changed')
    return d


def _scope_matches_parent(r):
    path = PQ2 / 'manifests/contract.json'
    checked(path, contract()['fixed'][rel(path)], 'PQ2-role-registry-metadata')
    parent = read(path)
    matches = [x for x in parent['roles'] if x['id'] == r['id']]
    require(len(matches) == 1, 'PQ2 outer role not unique')
    old = matches[0]
    for k in ['target', 'sources', 'train_contents', 'C_contents',
              'U_contents', 'validation_contents', 'missing']:
        require(r[k] == old[k], 'Outer role scope changed: ' + k)


def prepare_task(r):
    """Create one immutable training scope; no query numeric reads."""
    require(worker_kind() in {None, 'controller'},
            'Worker cannot widen permissions by invoking trusted producer')
    assert_task_scope(r)
    marker = rolepath(r) / 'complete.json'
    if marker.exists():
        info = read(marker)
        require(info.get('passed') is True and info['role_id'] == r['id'],
                'Existing task preparation marker not accepted')
        for name in TRAIN_PACKAGES:
            require(_existing(r, name) is not None, 'Prepared package missing')
        return info
    if r['kind'] == 'outer':
        _scope_matches_parent(r)
        for name in TRAIN_PACKAGES:
            _store_once(r, name, _parent_package(r, name))
        result = dict(passed=True, role_id=r['id'], kind='outer',
                      reused_PQ2_packages=TRAIN_PACKAGES, source_visits=288,
                      C_visits=64, H_numeric_rows=0, U_numeric_rows=0,
                      source_post_flow_exported=False, native_numeric_reads=0)
    else:
        raw = _native_read(r, META + [s + '_' + f for s in ['pre', 'post']
                                     for f in ATOMIC], scope(r),
                           'source-task-allowed-training-scope')
        source_count, c_count = _check_raw_scope(r, raw)
        sides = {side: _side(raw, side) for side in ['pre', 'post']}
        codec = {side: _codec_audit(d) for side, d in sides.items()}
        pre, post = sides['pre'], sides['post']
        sourcepre = _summaries(pre[pre.protocol.isin(r['sources'])])
        sourcepost = _summaries(post[post.protocol.isin(r['sources'])])
        cp = _summaries(post[post.protocol == r['target']])
        require(len(sourcepre) == len(sourcepost) == source_count and
                len(cp) == c_count, 'Summary visit resources changed')
        for name, d in [('source-pre', sourcepre), ('source-post', sourcepost),
                        ('C-post', cp)]:
            _store_once(r, name, d)
        # Source sides are independent bags.  No source-post flow package or
        # common visit token is exposed to recover the source correspondence.
        sf = pre[pre.protocol.isin(r['sources'])][
            ['visit_token', 'protocol', 'content_id', 'label_id', *ATOMIC]].copy()
        sf = sf.sample(frac=1, random_state=19103).reset_index(drop=True)
        _store_once(r, 'source-pre-flow', sf)
        cpre, cpost = pre[pre.protocol == r['target']], post[post.protocol == r['target']]
        paired = cpre[['pair_id', 'content_id', 'visit_token', *ATOMIC]].merge(
            cpost[['pair_id', *ATOMIC]], on='pair_id', suffixes=('_pre', '_post'),
            validate='one_to_one')
        pair = pd.DataFrame({
            'content_token': paired.content_id.map(lambda x: token('pq-content:', x)),
            'local_visit': paired.visit_token.map(lambda x: token('pq-pair-visit:', x))})
        for side in ['pre', 'post']:
            for f in ATOMIC:
                pair[side + '_' + f] = paired[f + '_' + side].to_numpy()
        _store_once(r, 'C-paired', pair)
        for side, frame, seed in [('pre', cpre, 19103), ('post', cpost, 19209)]:
            g = frame[['content_id', 'visit_token', *ATOMIC]].rename(
                columns={'content_id': 'content_token', 'visit_token': 'local_visit'})
            g.content_token = g.content_token.map(lambda x: token('pq-content:', x))
            # Independent side salt, independent row order; no cross-side
            # bridge, session ID, pair ID, repetition, or business label.
            g.local_visit = g.local_visit.map(
                lambda x: token('cc1-group-' + side + ':' + r['id'] + ':', x))
            g = g.sample(frac=1, random_state=seed).reset_index(drop=True)
            require(set(g) == {'content_token', 'local_visit', *ATOMIC},
                    'Group package contains forbidden identity fields')
            _store_once(r, 'C-group-' + side, g)
        result = dict(passed=True, role_id=r['id'], kind='source',
                      source_visits=source_count, C_visits=c_count,
                      query_numeric_rows=0, U_numeric_rows=0,
                      actual_target_numeric_rows=0, source_post_flow_exported=False,
                      native_connections=len(raw), codec=codec,
                      parent_role_id=r['parent_role_id'])
    write(marker, result)
    return result


def _query_filter(r):
    assert_task_scope(r)
    return ((ds.field('protocol') == r['target']) &
            ds.field('content_id').isin(r['validation_contents']))


def _query_identity(d):
    require(d.session_id.nunique() == 24 and d.content_id.nunique() == 6,
            'Query visit/content coverage changed')
    require(d[['session_id', 'content_id']].drop_duplicates().session_id.is_unique,
            'Query visit has conflicting content identity')


def prepare_query_pre(r):
    """Only legal source query pre, after *all* source models/pools/probes seal."""
    authorize(r, 'source-query-pre', 'source-generation-query')
    old = _existing(r, 'source-query-pre')
    if old is not None:
        return old
    cols = ['session_id', 'content_id', 'protocol', 'pair_id',
            *['pre_' + f for f in ATOMIC]]
    d = _native_read(r, cols, _query_filter(r), 'sealed-source-query-pre-only')
    _query_identity(d)
    require(not d.protocol.eq(r['excluded_deployment']).any(),
            'Actual target query opened through source capability')
    out = pd.DataFrame({
        'connection_key': d.pair_id.map(lambda x: token('cc1-query-connection:' + r['id'] + ':', x)),
        'visit_token': d.session_id.map(lambda x: token('cc1-query-pre:' + r['id'] + ':', x)),
        'visit_id': d.session_id.map(lambda x: token('business-query-v1:', x)),
        'content_token': d.content_id.map(lambda x: token('pq-content:', x)),
    })
    out['local_visit'] = out.visit_token
    out[ATOMIC] = d[['pre_' + f for f in ATOMIC]].to_numpy()
    require(out.connection_key.is_unique, 'Source query connection key collision')
    _codec_audit(out)
    return _store_once(r, 'source-query-pre', out)


def _post_query(r, purpose):
    """Read post projection only; never select pre fields for truth production."""
    cols = ['session_id', 'content_id', 'protocol', 'pair_id',
            *['post_' + f for f in ATOMIC]]
    raw = _native_read(r, cols, _query_filter(r), purpose)
    _query_identity(raw)
    rows = []
    for sid, g in raw.groupby('session_id', sort=True):
        a = g[['post_' + f for f in ATOMIC]].copy()
        a.columns = ATOMIC
        v = summarize(from_atomic(a))
        row = dict(visit_id=token('business-query-v1:', sid), F=v['F'])
        row.update(dict(zip(HIST, v['H96'])))
        for rep in REPS:
            row.update(dict(zip(columns(rep), v[rep])))
        for j, f in enumerate(FEATURES):
            row['p0_' + f] = v['p0'][j]
            row['Fpos_' + f] = int(v['F_pos'][j])
        rows.append(row)
    return pd.DataFrame(rows), raw


def prepare_query_post(r):
    """Open source real-post only after generated prediction seal; H separately."""
    name, purpose = (('source-query-post', 'source-real-query')
                     if r['kind'] == 'source' else ('H-post', 'query'))
    authorize(r, name, purpose)
    old = _existing(r, name)
    if old is not None:
        return old
    d, _ = _post_query(r, 'sealed-' + name + '-post-only')
    return _store_once(r, name, d)


def prepare_query_truth(r):
    """Independent score-only post target and opaque connection bridge, no pre."""
    authorize(r, 'source-query-paired-truth', 'source-diagnostic-truth')
    authorize(r, 'source-query-connection-bridge', 'source-diagnostic-truth')
    a = _existing(r, 'source-query-paired-truth')
    b = _existing(r, 'source-query-connection-bridge')
    if a is not None and b is not None:
        return a, b
    truth, raw = _post_query(r, 'sealed-source-diagnostic-post-truth-only')
    bridge = pd.DataFrame({
        'connection_key': raw.pair_id.map(lambda x: token('cc1-query-connection:' + r['id'] + ':', x)),
        'visit_id': raw.session_id.map(lambda x: token('business-query-v1:', x)),
        'content_token': raw.content_id.map(lambda x: token('pq-content:', x)),
    })
    require(bridge.connection_key.is_unique, 'Score bridge connection key collision')
    require(bridge.groupby('visit_id').size().sort_index().equals(
        truth.set_index('visit_id').F.sort_index()), 'Post target/bridge F differs')
    return (_store_once(r, 'source-query-paired-truth', truth),
            _store_once(r, 'source-query-connection-bridge', bridge))


def query_labels(r):
    """Metadata-only scoring reader; never available to model/selection workers."""
    name, purpose = (('source-query-label', 'source-score')
                     if r['kind'] == 'source' else ('H-label', 'score'))
    authorize(r, name, purpose)
    old = _existing(r, name)
    if old is not None:
        return old
    d = _native_read(r, ['session_id', 'content_id', 'label_id', 'protocol'],
                     _query_filter(r), 'sealed-' + name + '-metadata-only')
    d = d.drop_duplicates()
    _query_identity(d)
    require(d.session_id.is_unique, 'Query label visit identity collision')
    d['visit_id'] = d.session_id.map(lambda x: token('business-query-v1:', x))
    out = d[['visit_id', 'content_id', 'label_id', 'protocol']].reset_index(drop=True)
    require(set(out.label_id) == set(LABELS), 'Full six-business query coverage')
    out['is_U'] = np.isin(truths(out), r['missing'])
    require(int(out.is_U.sum()) == 8, 'Source/query C-U resource split changed')
    return _store_once(r, name, out)


def metadata_audit(tasks=None):
    """P0 identity-only audit; safe before any query numeric barrier."""
    require(worker_kind() in {None, 'controller'}, 'Metadata producer is trusted-only')
    c = contract()
    if tasks is None:
        tasks = c.get('tasks', c.get('roles', []) + c.get('source_tasks', []))
    cols = ['session_id', 'protocol', 'content_id', 'label_id', 'fold',
            'pair_id', 'logical_id', 'carrier_id', 'registered_epoch_proxy',
            'repetition', 'common_valid_nonempty']
    checked(NATIVE, c['fixed'][rel(NATIVE)], 'native-metadata-seal')
    d = ds.dataset(NATIVE).to_table(columns=cols).to_pandas()
    READS.append(dict(path=rel(NATIVE), purpose='cohort-metadata-only',
                      columns=cols, numeric_columns=[], rows=len(d),
                      worker=worker_kind()))
    require(len(d) == 23566 and d.session_id.nunique() == 480 and
            d.content_id.nunique() == 30 and d.pair_id.is_unique,
            'CC1 frozen cohort changed')
    require(set(d.protocol) == set(PROTOCOLS) and
            set(d.repetition) == {1, 2, 3, 4} and d.common_valid_nonempty.all(),
            'CC1 frozen deployment/repetition/common validity changed')
    overlap = {k: int(d.groupby(k).fold.nunique().gt(1).sum()) for k in
               ['session_id', 'content_id', 'pair_id', 'logical_id',
                'carrier_id', 'registered_epoch_proxy']}
    require(not any(overlap.values()), 'Registered identity crosses content fold')
    views = d[['session_id', 'protocol', 'content_id', 'label_id', 'fold']].drop_duplicates()
    require(views.session_id.is_unique, 'Conflicting parent visit metadata')
    for r in tasks:
        assert_task_scope(r)
        train = views[((views.protocol.isin(r['sources'])) &
                       views.content_id.isin(r['train_contents'])) |
                      ((views.protocol == r['target']) &
                       views.content_id.isin(r['C_contents']))]
        require(len(train) == (192 if r['kind'] == 'source' else 352),
                'Metadata task training visit resources changed')
        query = views[views.protocol.eq(r['target']) &
                      views.content_id.isin(r['validation_contents'])]
        require(len(query) == 24 and query.content_id.nunique() == 6,
                'Metadata query resource coverage changed')
        require(not set(train.session_id) & set(query.session_id),
                'Training parent appears in query')
    result = dict(passed=True, visits=480, contents=30, paired_connections=23566,
                  tasks=len(tasks), crossfold=overlap, metadata_only=True,
                  H_pre_values_read=False, target_U_values_read=False,
                  query_numeric_rows=0)
    write(OUT / 'audits/cohort-and-task-metadata.json', result)
    return result
