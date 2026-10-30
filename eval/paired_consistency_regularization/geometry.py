"""Sealed, scope-local CUDA geometry for the PCGR1 seven-arm experiment.

Each worker reads only its own allowed C package.  Cross-arm checks receive
completed summaries, not an identity bridge or a reusable paired ordering.
"""
from common import *
import hashlib

DIM = 167
TRACE_FLOOR = 1e-12
REL_GATE = 1e-10
GEOMETRY_ARMS = ['Iso-Reg', 'PostRep-Reg', 'Group-M2-Reg',
                 'Group-Cov-Reg', 'Pair-M2-Reg', 'Pair-Cov-Reg']
BLOCKS = {'H96': (0, 96), 'T11': (96, 107), 'Q60': (107, 167)}


def _cuda64(x, name):
    require(isinstance(x, torch.Tensor) and x.is_cuda and x.dtype == torch.float64,
            name + ' must be CUDA float64')
    require(bool(torch.isfinite(x).all()), name + ' contains NaN/Inf')


def _relative_check(a, b, name):
    scale = max(1., float(a.abs().max()), float(b.abs().max()))
    error = float((a-b).abs().max())
    require(error <= REL_GATE * scale, name + ' failed')
    return {'maximum_absolute_error': error, 'scale': scale,
            'tolerance': REL_GATE * scale, 'passed': True}


def descriptor(matrix):
    """Describe, but never clip or whiten, the registered PSD matrix."""
    _cuda64(matrix, 'matrix')
    require(matrix.ndim == 2 and matrix.shape[0] == matrix.shape[1],
            'Geometry must be square')
    eig = torch.linalg.eigvalsh(matrix)
    threshold = REL_GATE * max(1., float(eig.max()))
    require(float(eig.min()) >= -threshold, 'Geometry PSD gate')
    symmetry = float((matrix-matrix.T).abs().max())
    require(symmetry <= REL_GATE * max(1., float(matrix.abs().max())),
            'Geometry symmetry gate')
    # Only diagnostic entropy uses nonnegative eigenvalue probabilities.  The
    # stored matrices and factors remain untouched by this diagnostic operation.
    positive = eig[eig > 0]
    probabilities = positive/positive.sum() if len(positive) else positive
    effective = float(torch.exp(-(probabilities*probabilities.log()).sum())) if len(positive) else 0.
    result = {'trace': float(matrix.trace()), 'min_eigenvalue': float(eig.min()),
              'max_eigenvalue': float(eig.max()), 'eigenvalues': eig.cpu().tolist(),
              'numerical_rank': int((eig > threshold).sum()),
              'effective_rank': effective, 'rank_tolerance': threshold,
              'symmetry_error': symmetry}
    if matrix.shape[0] == DIM:
        result['block_traces'] = {k: float(matrix[a:b, a:b].trace())
                                  for k, (a, b) in BLOCKS.items()}
        total_energy = float(matrix.square().sum())
        block_energy = sum(float(matrix[a:b, a:b].square().sum())
                           for a, b in BLOCKS.values())
        result['cross_block_Frobenius_squared'] = max(0., total_energy-block_energy)
        result['matrix_Frobenius_squared'] = total_energy
    return result


def normalize(raw_factor, mean_delta=None, rank_bound=None):
    """Factor-defined population matrix with exact trace or a zero branch."""
    _cuda64(raw_factor, 'raw_factor')
    require(raw_factor.ndim == 2 and raw_factor.shape[1] > 0,
            'Nonempty factor expected')
    d = raw_factor.shape[0]
    raw_matrix = raw_factor @ raw_factor.T
    raw_trace = float(raw_factor.square().sum())
    require(raw_trace >= 0, 'Negative factor trace')
    zero = raw_trace <= TRACE_FLOOR
    multiplier = 0. if zero else d/raw_trace
    normalized_factor = raw_factor * (multiplier**.5)
    matrix = normalized_factor @ normalized_factor.T
    checks = {'raw_factor': _relative_check(raw_matrix, raw_factor@raw_factor.T,
                                            'Raw factor replay'),
              'normalization': _relative_check(matrix, raw_matrix*multiplier,
                                               'Normalized factor replay')}
    expected_trace = 0. if zero else float(d)
    error = abs(float(matrix.trace())-expected_trace)
    require(error <= REL_GATE * max(1., expected_trace), 'Normalized trace gate')
    raw_description, normalized_description = descriptor(raw_matrix), descriptor(matrix)
    if rank_bound is not None:
        require(raw_description['numerical_rank'] <= rank_bound,
                'Raw geometry rank bound')
        require(normalized_description['numerical_rank'] <= rank_bound,
                'Normalized geometry rank bound')
    # Compact QR is an equivalent factorization, not a rank/spectrum correction.
    factor = normalized_factor
    compression_error = 0.
    if factor.shape[1] > d:
        _, rr = torch.linalg.qr(factor.T, mode='reduced')
        factor = rr.T.contiguous()
        compression_error = _relative_check(factor@factor.T, matrix,
                                             'Compact factor replay')['maximum_absolute_error']
    if mean_delta is None:
        mean_delta = torch.zeros(d, device=raw_factor.device, dtype=torch.float64)
    _cuda64(mean_delta, 'mean_delta')
    return {'matrix': matrix, 'factor': factor, 'raw_matrix': raw_matrix,
            'raw_factor': raw_factor, 'mean_delta': mean_delta,
            'audit': {'raw': raw_description, 'normalized': normalized_description,
                      'raw_trace': raw_trace, 'multiplier': multiplier,
                      'zero_matrix': zero,
                      'zero_reason': 'factor_trace_le_1e-12' if zero else None,
                      'normalized_trace_error': error,
                      'rank_bound': rank_bound, 'factor_checks': checks,
                      'compact_factor_error': compression_error}}


def pair_geometry(pre, post):
    """Pair geometry receives aligned visits from C-paired only."""
    _cuda64(pre, 'pair pre'); _cuda64(post, 'pair post')
    require(pre.shape == post.shape and len(pre) > 0, 'Pair visit shapes')
    delta = post-pre
    mean = delta.mean(0)
    n = len(delta)
    m2 = normalize(delta.T/(n**.5), mean, n)
    cov = normalize((delta-mean).T/(n**.5), mean, n-1)
    identity = _relative_check(m2['raw_matrix'], cov['raw_matrix']+mean[:, None]*mean[None, :],
                               'Pair M2 Cov mean identity')
    return {'Pair-M2-Reg': m2, 'Pair-Cov-Reg': cov}, identity


def group_geometry(pre_groups, post_groups):
    """Anonymous groups; there is deliberately no paired identity argument."""
    require(set(pre_groups) == set(post_groups) and len(pre_groups) > 0,
            'Group content coverage')
    differences = []
    for content in sorted(pre_groups):
        a, b = pre_groups[content], post_groups[content]
        _cuda64(a, 'anonymous pre'); _cuda64(b, 'anonymous post')
        require(a.shape == b.shape and len(a) == 4, 'Four anonymous visits per side')
        differences.append((b[None, :, :]-a[:, None, :]).reshape(16, -1))
    delta = torch.cat(differences, 0)
    mean = delta.mean(0)
    n = len(delta)
    m2 = normalize(delta.T/(n**.5), mean)
    cov = normalize((delta-mean).T/(n**.5), mean)
    identity = _relative_check(m2['raw_matrix'], cov['raw_matrix']+mean[:, None]*mean[None, :],
                               'Group M2 Cov mean identity')
    return {'Group-M2-Reg': m2, 'Group-Cov-Reg': cov}, identity


def postrep_geometry(post_groups):
    require(len(post_groups) > 0, 'PostRep content coverage')
    differences = []
    within = []
    for content in sorted(post_groups):
        b = post_groups[content]
        _cuda64(b, 'PostRep post')
        require(len(b) == 4 and b.ndim == 2, 'Four post repeats per content')
        difference = b[:, None, :]-b[None, :, :]
        mask = ~torch.eye(4, device=b.device, dtype=torch.bool)
        differences.append(difference[mask])
        centered = b-b.mean(0)
        within.append(centered.T@centered/4)
    delta = torch.cat(differences, 0)
    result = normalize(delta.T/(len(delta)**.5), rank_bound=3*len(post_groups))
    identity = _relative_check(result['raw_matrix'], (8/3)*torch.stack(within).mean(0),
                               'PostRep directed differences 8 over 3 identity')
    return {'PostRep-Reg': result}, identity


def isotropic(d=DIM):
    eye = torch.eye(d, device=device(), dtype=torch.float64)
    result = normalize(eye)
    result['audit']['isotropic_definition'] = 'identity; no pre or repeat package'
    return {'Iso-Reg': result}


def _summary_table(frame, side=None):
    """Independently aggregate one side; no shared mask or record ordering."""
    expected = ['content_token', 'local_visit'] + ([side+'_'+v for v in ATOMIC] if side else ATOMIC)
    require(list(frame) == expected, 'Geometry atomic package schema')
    representation = frozen_module('representation')
    rows = []
    for (content, visit), records in frame.groupby(['content_token', 'local_visit'], sort=True):
        atom = records[expected[2:]].copy()
        atom.columns = ATOMIC
        values = representation.summarize(representation.from_atomic(atom))['Z167-POS']
        require(len(values) == DIM and np.isfinite(values).all(), 'Atomic visit summary')
        rows.append({'content_token': str(content), 'local_visit': str(visit),
                     **dict(zip(REPCOLS, values))})
    result = pd.DataFrame(rows)
    require(len(result) > 0 and result.groupby('content_token').size().eq(4).all(),
            'Exactly four summary visits per content')
    return result


def _standardized(frame, mu, scale):
    return (tensor(frame[REPCOLS].to_numpy(dtype=np.float64))-mu)/scale


def _groups(frame, mu, scale):
    return {str(k): _standardized(v, mu, scale)
            for k, v in frame.groupby('content_token', sort=True)}


def build_pair(r, scope, materials):
    frame = source_package(r, 'C-paired', scope, 'pair')
    require(list(frame) == ['content_token', 'local_visit']+
            ['pre_'+v for v in ATOMIC]+['post_'+v for v in ATOMIC], 'Pair schema')
    summaries = []
    for side in ['pre', 'post']:
        summaries.append(_summary_table(frame[['content_token', 'local_visit']+
                                             [side+'_'+v for v in ATOMIC]], side))
    a, b = summaries
    require(a[['content_token', 'local_visit']].equals(b[['content_token', 'local_visit']]),
            'Same-packet pair visit alignment')
    mu, scale = materials['mu'], materials['scale']
    pre, post = _standardized(a, mu, scale), _standardized(b, mu, scale)
    result, check = pair_geometry(pre, post)
    direct = tensor(b[REPCOLS].to_numpy(float)-a[REPCOLS].to_numpy(float))/scale
    difference_check = _relative_check(post-pre, direct, 'Common scale direct difference replay')
    return result, {'pre': a, 'post': b}, {'M2_identity': check,
                                            'standardization_identity': difference_check}


def build_group(r, scope, materials):
    summaries = {side: _summary_table(source_package(r, 'C-group-'+side, scope, 'group'))
                 for side in ['pre', 'post']}
    groups = {side: _groups(frame, materials['mu'], materials['scale'])
              for side, frame in summaries.items()}
    result, check = group_geometry(groups['pre'], groups['post'])
    return result, summaries, {'M2_identity': check}


def build_postrep(materials):
    # C-post was already acquired by the source-post-only material producer.
    cp = materials['cp'].copy()
    require('content_id' in cp and len(cp) in {48, 64}, 'C-post scope visits')
    cp['content_token'] = cp.content_id.map(lambda c: token('pq-content:', c))
    require(cp.groupby('content_token').size().eq(4).all(), 'C-post four repeats')
    result, check = postrep_geometry(_groups(cp, materials['mu'], materials['scale']))
    return result, cp, {'directed_difference_identity': check}


def _anonymous_multiset(frame, content):
    values = frame.loc[frame.content_token == content, REPCOLS].to_numpy(float)
    return values[np.lexsort(values.T[::-1])]


def _multisets(a, b, label):
    require(set(a.content_token) == set(b.content_token), label+' content multiset')
    maximum = 0.
    for content in sorted(set(a.content_token)):
        av, bv = _anonymous_multiset(a, content), _anonymous_multiset(b, content)
        require(av.shape == bv.shape, label+' visit multiset shape')
        maximum = max(maximum, float(np.max(np.abs(av-bv))))
        require(np.array_equal(av, bv), label+' anonymous numeric multiset mismatch')
    return {'passed': True, 'maximum_absolute_error': maximum,
            'contents': len(set(a.content_token)), 'visits': len(a)}


def cross_arm_audit(pair, group, postrep, pair_summaries, group_summaries,
                    cp, materials):
    """Audit completed outputs; no result is fed back into a Group estimate."""
    checks = {}
    for side in ['pre', 'post']:
        checks['Pair_Group_'+side+'_multiset'] = _multisets(
            pair_summaries[side], group_summaries[side], 'Pair Group '+side)
    checks['Pair_Cpost_multiset'] = _multisets(pair_summaries['post'], cp, 'Pair C-post')
    checks['Group_Cpost_multiset'] = _multisets(group_summaries['post'], cp, 'Group C-post')
    checks['same_global_mean'] = _relative_check(pair['Pair-M2-Reg']['mean_delta'],
            group['Group-M2-Reg']['mean_delta'], 'Pair Group mean')
    a, b = pair_summaries['pre'], pair_summaries['post']
    cross = []
    for content in sorted(set(a.content_token)):
        aa = _standardized(a[a.content_token == content], materials['mu'], materials['scale'])
        bb = _standardized(b[b.content_token == content], materials['mu'], materials['scale'])
        aa, bb = aa-aa.mean(0), bb-bb.mean(0)
        cba = bb.T@aa/4
        cross.append(cba+cba.T)
    expected = torch.stack(cross).mean(0)
    for suffix in ['M2', 'Cov']:
        actual = group['Group-'+suffix+'-Reg']['raw_matrix']-pair['Pair-'+suffix+'-Reg']['raw_matrix']
        checks['raw_Group_minus_Pair_'+suffix] = _relative_check(
            actual, expected, 'Group Pair raw cross-covariance identity '+suffix)
    return checks


def _digest_tensor(value):
    return hashlib.sha256(value.detach().cpu().contiguous().numpy().tobytes()).hexdigest()


def _fingerprint(materials):
    cp = materials['cp']
    cp_values = np.ascontiguousarray(cp[REPCOLS].to_numpy(dtype=np.float64))
    cp_keys = '\n'.join(str(row.content_id)+'\t'+str(row.visit_token)
                        for row in cp[['content_id', 'visit_token']].itertuples(index=False))
    return {'mu_sha256': _digest_tensor(materials['mu']),
            'scale_sha256': _digest_tensor(materials['scale']),
            'C_post_values_sha256': hashlib.sha256(cp_values.tobytes()).hexdigest(),
            'C_post_ordered_keys_sha256': hashlib.sha256(cp_keys.encode('utf-8')).hexdigest(),
            'columns': list(REPCOLS), 'representation': 'Z167-POS',
            'C_visits': len(cp)}


def _directory(r, scope):
    require(scope in {'outer', 'i0', 'i1'}, 'Unknown geometry scope')
    return OUT/'geometry'/r['id']/scope


def load(r, scope, materials=None):
    directory = _directory(r, scope)
    marker = directory/'complete.json'
    require(marker.exists(), 'Geometry not sealed')
    receipt = read(marker)
    require(receipt['role_id'] == r['id'] and receipt['scope'] == scope,
            'Geometry sealed role/scope mismatch')
    if materials is not None:
        require(receipt['fingerprint'] == _fingerprint(materials),
                'Geometry material fingerprint mismatch')
    checked(directory/'audit.json', receipt['audit_sha256'], 'sealed-geometry-audit')
    result = {}
    for arm in GEOMETRY_ARMS:
        path = directory/(arm+'.pt')
        checked(path, receipt['artifact_sha256'][arm], 'sealed-geometry')
        result[arm] = artifact(path)
        _cuda64(result[arm]['matrix'], 'cached '+arm)
        require(tuple(result[arm]['matrix'].shape) == (DIM, DIM), 'Cached geometry dimension')
    return result


def build(r, scope, materials):
    directory = _directory(r, scope)
    if (directory/'complete.json').exists():
        return load(r, scope, materials)
    _cuda64(materials['mu'], 'source post mu'); _cuda64(materials['scale'], 'source post scale')
    require(materials['mu'].shape == materials['scale'].shape == (DIM,) and
            bool((materials['scale'] > 0).all()), 'Shared standardization shape or scale')
    expected = 64 if scope == 'outer' else 48
    require(len(materials['cp']) == expected, 'Geometry scope C visit count')
    pair, pair_summaries, pair_audit = build_pair(r, scope, materials)
    group, group_summaries, group_audit = build_group(r, scope, materials)
    postrep, cp, post_audit = build_postrep(materials)
    cross = cross_arm_audit(pair, group, postrep, pair_summaries, group_summaries, cp, materials)
    geometries = {**isotropic(), **postrep, **group, **pair}
    require(list(geometries) == GEOMETRY_ARMS, 'Geometry arm coverage/order')
    fingerprint = _fingerprint(materials)
    audit = {'role_id': r['id'], 'scope': scope, 'fingerprint': fingerprint,
             'Pair': pair_audit, 'Group': group_audit, 'PostRep': post_audit,
             'cross_arm': cross, 'arms': {k: v['audit'] for k, v in geometries.items()},
             'H_numeric_reads': 0, 'U_numeric_reads': 0,
             'no_cross_side_group_visit_bridge': True}
    # The final marker is published last.  On an interrupted partial write we
    # require root recovery to classify the partial endpoint, not overwrite it.
    artifact_hashes = {}
    for arm, value in geometries.items():
        path = directory/(arm+'.pt')
        require(not path.exists(), 'Partial geometry artifact requires explicit recovery')
        put(path, value, role_id=r['id'], scope=scope, arm=arm,
            fingerprint=fingerprint, matrix_definition_version='PCGR1-v1')
        artifact_hashes[arm] = sha(path)
    write(directory/'audit.json', audit)
    write(directory/'complete.json', {'passed': True, 'role_id': r['id'], 'scope': scope,
          'fingerprint': fingerprint, 'artifact_sha256': artifact_hashes,
          'audit_sha256': sha(directory/'audit.json')})
    return geometries
