"""Pure Q3 support reconstruction from authenticated DPA1 training metadata."""

from collections import Counter, defaultdict
from math import isclose, isfinite, log1p
from statistics import mean


Q3_NAMES = ('log1p_F', 'log1p_total_U', 'zero_U_down_fraction')
CONTEXT_VERSION = 'cc1-pre-context-v1'
KERNEL_VERSION = 'KTA1-Q10-conditional-raw12-four-cell-v1'
THRESHOLD = 0.5
LABELS = (
    'bing.com::search_results_view',
    'developer.mozilla.org::document_view',
    'github.com::repository_view',
    'wikipedia.org::article_view',
    'youtube.com::search_results_view',
    'youtube.com::video_playback',
)


def _require(condition, message):
    if not condition:
        raise RuntimeError(f'DPA1 Q3: {message}')


def _identity(row, content_labels):
    fields = ('visit_token', 'protocol', 'content_id', 'label_id')
    _require(isinstance(row, dict) and all(type(row.get(key)) is str and row[key] for key in fields),
             'complete original source-pre parent identity')
    visit, deployment, content, label = (row[key] for key in fields)
    business = content_labels.get(content)
    _require(type(business) is int and 0 <= business < len(LABELS) and label == LABELS[business],
             'source parent business matches frozen content label')
    class_alias = row.get('class_id', business)
    _require(row.get('parent_token', visit) == visit
             and row.get('source_deployment', deployment) == deployment
             and type(class_alias) is int and class_alias == business,
             'original visit, deployment and class aliases agree')
    return dict(parent_token=visit, source_deployment=deployment, content_id=content,
                label_id=label, class_id=business)


def _parents(members, content_labels, members_kind, views_verified):
    if members_kind == 'identity':
        _require(views_verified is True and len(members) == 144,
                 'historical identity projection requires certified original M8 provenance')
        return [_identity(row, content_labels) for row in members]

    _require(members_kind == 'm8' and len(members) in (1152, 1488),
             'original ordered N rows or original full risk members required')
    if len(members) == 1488:
        _require(all(row.get('slot_type') != 'native-P' for row in members[:288] + members[1440:]),
                 'native rows occur exclusively in the original N slice')
        native = members[288:1440]
        offset = 288
    else:
        native = members
        offset = native[0].get('row_index')
        _require(type(offset) is int and offset in (0, 288), 'original N row coordinate convention')
    parents = []
    for start in range(0, len(native), 8):
        block = native[start:start + 8]
        parent = _identity(block[0], content_labels)
        for view, row in enumerate(block):
            _require(row.get('slot_type') == 'native-P' and type(row.get('view')) is int
                     and row['view'] == view and type(row.get('row_index')) is int
                     and row['row_index'] == offset + start + view
                     and _identity(row, content_labels) == parent,
                     'ordered native-P rows retain the same parent and all eight view identities')
        parents.append(parent)
    return parents


def _finite_vector(values, length):
    return (isinstance(values, (list, tuple)) and len(values) == length
            and all(type(value) in (int, float) and isfinite(value) for value in values))


def _audit_rows(audit):
    if isinstance(audit, dict):
        _require(audit.get('passed') is True and audit.get('variant') in ('K11', 'K11P')
                 and audit.get('kind') == 'P' and type(audit.get('M')) is int and audit['M'] == 8
                 and audit.get('version') == KERNEL_VERSION and audit.get('gamma') == 1.0
                 and audit.get('permuted_binding') is False,
                 'certified original unpermuted K11P M8 training generation audit')
        audit = audit.get('visits')
    _require(isinstance(audit, (list, tuple)) and len(audit) == 144,
             'original Q3 audit covers exactly 144 whole training parents')
    visits = {}
    for row in audit:
        _require(isinstance(row, dict), 'original Q3 visit audit row')
        token = row.get('visit')
        n = row.get('connections')
        _require(type(token) is str and token and token not in visits and type(n) is int and n > 0,
                 'unique whole-parent generation token and positive connection count')
        info = row.get('q3_selection')
        _require(isinstance(info, dict) and info.get('context_version') == CONTEXT_VERSION
                 and type(info.get('K')) is int and info['K'] == 8,
                 'registered three-dimensional context and eight-content donor geometry')
        below = info.get('below_training_range')
        above = info.get('above_training_range')
        _require(all(isinstance(flags, (list, tuple)) and len(flags) == 3
                     and all(type(flag) is bool for flag in flags) for flags in (below, above))
                 and not any(a and b for a, b in zip(below, above)),
                 'each of three coordinates has two consistent Boolean range flags')
        raw = info.get('query_context')
        distances = info.get('squared_distances')
        donors = info.get('contents')
        _require(_finite_vector(raw, 3) and isclose(raw[0], log1p(n), abs_tol=1e-12, rel_tol=1e-12)
                 and raw[1] >= 0 and 0 <= raw[2] <= 1
                 and _finite_vector(info.get('standardized_query'), 3),
                 'finite whole-visit Q3 with correct physical coordinates')
        _require(isinstance(donors, (list, tuple)) and len(donors) == 8
                 and all(type(donor) is str and donor for donor in donors) and len(set(donors)) == 8
                 and _finite_vector(distances, 8) and distances[0] >= 0
                 and all(left <= right for left, right in zip(distances, distances[1:])),
                 'eight unique donor contents and ordered finite squared distances')
        shift = row.get('conditional_mean_shift_rms')
        _require(type(shift) in (int, float) and isfinite(shift) and shift >= 0,
                 'conditional raw12 mean shift has finite nonnegative RMS')
        visits[token] = dict(connections=n, q3=list(raw), below=list(below), above=list(above),
                             in_range=not any(below) and not any(above),
                             nearest_squared_distance=distances[0],
                             eighth_squared_distance=distances[-1],
                             conditional_mean_shift_rms=shift)
    return visits


def _role_identity(role, content_labels):
    role_id = role['id']
    historical = role.get('is_historical_direction')
    sources = tuple(role['sources'])
    target = role['query_deployment']
    excluded = role['excluded_deployment']
    _require(type(role_id) is str and role_id and type(historical) is bool
             and role['target'] == target and role['role_target'] == excluded
             and len(sources) == 2 and len({*sources, target, excluded}) == 4
             and all(type(deployment) is str and deployment for deployment in (*sources, target, excluded)),
             'two source deployments, pseudo-target and excluded deployment are distinct')
    train = set(role['train_contents'])
    c_contents, u_contents = set(role['C_contents']), set(role['U_contents'])
    held = set(role['validation_contents'])
    missing = set(role['missing'])
    _require(len(train) == len(role['train_contents']) == 18
             and len(c_contents) == len(role['C_contents']) == 12
             and len(u_contents) == len(role['U_contents']) == 6
             and len(held) == len(role['validation_contents']) == 6
             and not train & held and not c_contents & u_contents and c_contents | u_contents == train
             and len(missing) == len(role['missing']) == 2
             and all(type(content_labels.get(content)) is int for content in train)
             and Counter(content_labels[content] for content in train) == {i: 3 for i in range(6)}
             and {content_labels[content] for content in u_contents} == missing,
             'original balanced training scope, C/U mask and holdout isolation')
    return sources, train, u_contents, missing


def build(role, visits, members, *, content_labels, producer, members_kind='m8', views_verified=False):
    """Return the source-parent ledger, four U cells and fixed per-role decision.

    The loader authenticates file hashes and producer scopes before calling this
    function. Historical identity-only inputs also require the original M8 view
    guarantee from the authenticated producer chain. Invalid data raise and must
    never be treated as unsupported visits or an ordinary low-coverage fallback.
    """
    sources, train, u_contents, missing = _role_identity(role, content_labels)
    _require(isinstance(producer, (str, dict)) and bool(producer), 'authenticated producer receipt reference')
    _require(members_kind != 'identity' or role['is_historical_direction'],
             'new rotation requires the sealed ordered M8 member table')
    parent_rows = _parents(list(members), content_labels, members_kind, views_verified)
    tokens = {parent['parent_token'] for parent in parent_rows}
    by_scope = Counter((parent['source_deployment'], parent['content_id']) for parent in parent_rows)
    _require(len(parent_rows) == len(tokens) == 144
             and by_scope == {(source, content): 4 for source in sources for content in train},
             'exact parent coverage, two allowed sources and four repeats per training content')
    q3 = _audit_rows(visits)
    _require(set(q3) == tokens, 'K11P generation audit bijection with allowed source-pre parents')

    role_id = role['id']
    rows = []
    groups = defaultdict(list)
    for parent in sorted(parent_rows, key=lambda row: row['parent_token']):
        evidence = q3[parent['parent_token']]
        row = dict(role_id=role_id, **parent, is_U=parent['content_id'] in u_contents,
                   views_per_parent=8, in_range=evidence['in_range'], connections=evidence['connections'],
                   nearest_squared_distance=evidence['nearest_squared_distance'],
                   eighth_squared_distance=evidence['eighth_squared_distance'],
                   conditional_mean_shift_rms=evidence['conditional_mean_shift_rms'])
        for i, name in enumerate(Q3_NAMES):
            row[name] = evidence['q3'][i]
            row[f'{name}_below'] = evidence['below'][i]
            row[f'{name}_above'] = evidence['above'][i]
        rows.append(row)
        if row['is_U']:
            groups[(row['source_deployment'], row['class_id'])].append(row)

    _require(set(groups) == {(source, business) for source in sources for business in missing},
             'exact four source-deployment by U-business cells')
    cells = []
    for (source, business), group in sorted(groups.items()):
        repeats = Counter(row['content_id'] for row in group)
        _require(len(group) == 12 and len(repeats) == 3 and set(repeats.values()) == {4},
                 'each coverage cell has three contents with four repeats each')
        count = sum(row['in_range'] for row in group)
        cells.append(dict(role_id=role_id, source_deployment=source, class_id=business,
                          label_id=LABELS[business], contents=3, parents=12, in_range=count,
                          coverage=count / 12,
                          mean_nearest_squared_distance=mean(row['nearest_squared_distance'] for row in group),
                          mean_eighth_squared_distance=mean(row['eighth_squared_distance'] for row in group),
                          mean_conditional_shift_rms=mean(row['conditional_mean_shift_rms'] for row in group)))
    min_count = min(cell['in_range'] for cell in cells)
    enabled = min_count >= 6
    state = dict(passed=True, eligible=True, role_id=role_id, support_score=min_count / 12,
                 min_in_range=min_count, threshold=THRESHOLD, gate_enabled=enabled,
                 candidate_arm='K11P' if enabled else 'K00P',
                 gate_reason='q3_supported' if enabled else 'q3_below_threshold',
                 is_historical_direction=role['is_historical_direction'],
                 query_deployment=role['query_deployment'], excluded_deployment=role['excluded_deployment'],
                 group=role['group'], producer=producer, members_kind=members_kind,
                 parents=len(rows), U_parents=sum(len(group) for group in groups.values()),
                 views_per_parent=8, four_cells=len(cells))
    return dict(state=state, parents=rows, cells=cells)


def engineering():
    """Exercise the real ledger shape, fixed threshold and malformed inputs."""
    contents = [f'c{i}' for i in range(18)]
    labels = {content: i // 3 for i, content in enumerate(contents)}
    role = dict(id='synthetic', sources=['source-a', 'source-b'], target='target', query_deployment='target',
                role_target='excluded', excluded_deployment='excluded', is_historical_direction=False,
                group='G0', train_contents=contents, C_contents=contents[6:], U_contents=contents[:6],
                validation_contents=[f'held-{i}' for i in range(6)], missing=[0, 1])
    visits, members, identity = [], [], []
    for source in role['sources']:
        for i, content in enumerate(contents):
            for rep in range(4):
                parent = dict(visit_token=f'{source}-{content}-{rep}', protocol=source,
                              content_id=content, label_id=LABELS[i // 3])
                identity.append(parent)
                for view in range(8):
                    members.append(dict(parent, row_index=len(members), slot_type='native-P', view=view))
                visits.append(dict(visit=parent['visit_token'], connections=2, conditional_mean_shift_rms=0.,
                                   q3_selection=dict(context_version=CONTEXT_VERSION, K=8,
                                       query_context=[log1p(2), 4., .5], standardized_query=[0., 0., 0.],
                                       contents=[f'donor-{d}' for d in range(8)], squared_distances=list(range(8)),
                                       below_training_range=[i < 6 and rep >= 2, False, False],
                                       above_training_range=[False, False, False])))

    audit = dict(passed=True, variant='K11', kind='P', M=8, version=KERNEL_VERSION,
                 gamma=1., permuted_binding=False, visits=visits)
    args = dict(content_labels=labels, producer='synthetic')
    result = build(role, audit, members, **args)
    _require(result['state']['support_score'] == .5 and result['state']['gate_enabled']
             and len(result['parents']) == 144 and result['state']['U_parents'] == 48,
             'exact half coverage enables at equality and counts parents once')
    old = build(dict(role, is_historical_direction=True), audit, identity, members_kind='identity',
                views_verified=True, **args)
    _require(old['parents'] == result['parents'] and old['cells'] == result['cells'],
             'historical identity projection exactly reproduces ordered M8 ledger')
    full = [dict(slot_type='source-post')] * 288 + [dict(row, row_index=i + 288)
             for i, row in enumerate(members)] + [dict(slot_type='target-C')] * 48
    _require(build(role, audit, full, **args) == result, 'full original member table selects only N rows')
    visits[0]['q3_selection']['below_training_range'][0] = True
    low = build(role, audit, members, **args)
    _require(low['state']['support_score'] == 5 / 12 and not low['state']['gate_enabled'],
             'one deficient U/source cell is sufficient for fallback')

    def rejected(action):
        try:
            action()
        except RuntimeError:
            return True
        return False

    bad_members = [dict(members[0], view=1), *members[1:]]
    bad_visits = [visits[1], *visits[1:]]
    bad_bool = dict(visits[0], q3_selection=dict(visits[0]['q3_selection'], below_training_range=[1, False, False]))
    cases = dict(
        wrong_view_rejected=rejected(lambda: build(role, audit, bad_members, **args)),
        duplicate_parent_rejected=rejected(lambda: build(role, bad_visits, members, **args)),
        invalid_range_flag_rejected=rejected(lambda: build(role, [bad_bool, *visits[1:]], members, **args)),
        held_content_rejected=rejected(lambda: build(dict(role, validation_contents=[contents[0], *role['validation_contents'][1:]]),
                                                    audit, members, **args)),
        missing_historical_view_proof_rejected=rejected(lambda: build(dict(role, is_historical_direction=True), audit,
                                                                     identity, members_kind='identity', **args)),
        new_identity_only_rejected=rejected(lambda: build(role, audit, identity, members_kind='identity',
                                                         views_verified=True, **args)),
    )
    _require(all(cases.values()), 'malformed metadata must not fall back silently')
    return dict(passed=True, synthetic_only=True, parents=144, U_parents=48, cells=4,
                threshold_equality_enables=True, deficient_cell_falls_back=True,
                ordered_M8_historical_identity_equal=True, no_data_reads=True, **cases)
