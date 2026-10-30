"""RR1 strictly separated paired and anonymous C-post target capabilities.

The anonymous provider never opens C-paired. Post-side visit identifiers are
used only inside the trusted aggregator, then replaced by an independent RR1
salt. The historical paired route is an explicit comparison-only capability.
"""
from common import *
import hashlib
import json
import copy
from collections import OrderedDict, Counter
import numpy as np
import pandas as pd


VERSION = 'CMA1-RR1-C-target-provider-v1'
ANONYMOUS_SALT = 'CMA1-RR1-anonymous-post-v1|'
IDENTITY = ['content_token', 'local_visit']
_TARGET_CACHE = OrderedDict()
_CACHE_STATS = Counter()


def _frame_copy(frame):
    result = frame.copy(deep=True)
    result.attrs = copy.deepcopy(frame.attrs)
    return result


def clear_cache(role_id=None):
    """Release this process's derived targets, without touching any artifact."""
    if role_id is None:
        _TARGET_CACHE.clear()
    else:
        for key in list(_TARGET_CACHE):
            if key[0] == str(role_id):
                del _TARGET_CACHE[key]


def cache_stats():
    return dict(hits=sum(v for k, v in _CACHE_STATS.items() if k[0] == 'hit'),
        misses=sum(v for k, v in _CACHE_STATS.items() if k[0] == 'miss'),
        events=[dict(status=k[0], role_id=k[1], target_mode=k[2], consumer=k[3], count=v)
                for k, v in _CACHE_STATS.items()],
        cached_roles=[key[0] for key in _TARGET_CACHE])


def target_request(r, *, target_mode, consumer='alignment'):
    """Return a numeric-column projection without opening any package."""
    require(target_mode in {'paired', 'anonymous'}, 'RR1 unknown target mode')
    require(consumer in {'alignment', 'diagnostic', 'legacy-comparison'},
            'RR1 unknown target consumer')
    if consumer == 'legacy-comparison':
        require(target_mode == 'paired', 'Historical comparison reads paired post only')
    name = 'C-paired' if target_mode == 'paired' else 'C-group-post'
    columns = IDENTITY + (['post_'+v for v in ATOMIC]
                          if name == 'C-paired' else list(ATOMIC))
    tokens = sorted(token('pq-content:', c) for c in r['C_contents'])
    require(len(tokens) == len(set(tokens)) and len(tokens) in {12, 16},
            'RR1 C target registry has changed content resources')
    purpose = ('RR1-legacy-comparison-target' if consumer == 'legacy-comparison'
               else 'C-oof-target-P' if target_mode == 'paired' else 'C-oof-target-G')
    request = dict(target_mode=target_mode, consumer=consumer, name=name,
        purpose=purpose, columns=columns,
        filters=[('content_token', 'in', tokens)])
    validate_request(request)
    return request


def validate_request(request):
    """Capability checks also used by synthetic forbidden-route tests."""
    mode, consumer, name = (request['target_mode'], request['consumer'], request['name'])
    require(mode in {'paired', 'anonymous'} and
            consumer in {'alignment', 'diagnostic', 'legacy-comparison'},
            'RR1 unregistered target request')
    if mode == 'anonymous':
        require(consumer != 'legacy-comparison' and name == 'C-group-post',
                'Anonymous target capability forbids paired/pre/bridge packages')
        require(request['columns'] == IDENTITY+list(ATOMIC),
                'Anonymous target projection must contain only post-side atomic values')
        require(request['purpose'] == 'C-oof-target-G', 'Anonymous target purpose changed')
    else:
        require(name == 'C-paired' and request['columns'] ==
                IDENTITY+['post_'+v for v in ATOMIC],
                'Paired target capability allows post projection only')
        expected = ('RR1-legacy-comparison-target' if consumer == 'legacy-comparison'
                    else 'C-oof-target-P')
        require(request['purpose'] == expected, 'Paired target consumer/purpose mismatch')
    filters = request['filters']
    require(len(filters) == 1 and filters[0][0] == 'content_token' and
            filters[0][1] == 'in' and len(filters[0][2]) in {12, 16},
            'RR1 target read requires its explicit complete C content filter')
    return True


def _consume_request(r, request, reader):
    validate_request(request)
    return reader(r, request['name'], request['purpose'],
                  columns=request['columns'], filters=request['filters'])


def load_targets(r, *, target_mode, consumer='alignment'):
    """Load and aggregate only this role's already sealed, legal C post side."""
    import c_oof
    from kernel_adapter import adapter
    request = target_request(r, target_mode=target_mode, consumer=consumer)
    registry = {v['id']: v for v in contract()['roles']+contract()['source_tasks']}
    require(r.get('id') in registry and r == registry[r['id']],
            'RR1 target cache caller changed its sealed role or C/U permission')
    # The new read-only bridge validates the old completed P/G clouds and all
    # their files. Target data are unavailable before this generation barrier.
    c_oof._accepted(r)
    source = OLD/'packages'/r['id']/(request['name']+'.parquet')
    sidecar_path = source.with_suffix('.package.json')
    sidecar = old_read(sidecar_path, 'RR1-target-source-metadata:'+consumer)
    require(sidecar['role_id'] == r['id'] and sidecar['kind'] == request['name'],
            'RR1 target package role or source kind changed')
    sidecar_hash = sha(sidecar_path)
    # Cache hits still validate both current immutable files. checked() hashes
    # again when size/mtime/expected hash changes, rather than trusting a name.
    checked(source, sidecar['sha256'], 'RR1-target-payload-validation:'+consumer)
    key = (str(r['id']), str(r['kind']), target_mode, consumer,
           tuple(request['filters'][0][2]), sidecar['sha256'], sidecar_hash, VERSION)
    if key in _TARGET_CACHE:
        _TARGET_CACHE.move_to_end(key)
        _CACHE_STATS[('hit', str(r['id']), target_mode, consumer)] += 1
        return _frame_copy(_TARGET_CACHE[key])
    _CACHE_STATS[('miss', str(r['id']), target_mode, consumer)] += 1
    d = _consume_request(r, request, package)
    frame = d[IDENTITY].copy()
    if request['name'] == 'C-paired':
        frame[ATOMIC] = d[['post_'+v for v in ATOMIC]].to_numpy()
    else:
        frame[ATOMIC] = d[ATOMIC].to_numpy()
    expected = request['filters'][0][2]
    require(sorted(frame.content_token.astype(str).unique()) == expected,
            'RR1 C target producer crossed the registered content scope')
    visits = frame[IDENTITY].drop_duplicates()
    require(visits.local_visit.is_unique and visits.groupby('content_token').size().eq(4).all(),
            'RR1 C post side must have four whole side-local visits per content')
    a = adapter()
    rows = []
    for visit, g in frame.groupby('local_visit', sort=True):
        require(g.content_token.nunique() == 1, 'RR1 post visit spans C contents')
        values, _ = a.summarize_views(tensor(g[ATOMIC])[None])
        exported_visit = (token(ANONYMOUS_SALT+r['id']+'|', str(visit))
                          if target_mode == 'anonymous' else str(visit))
        row = dict(content_token=str(g.content_token.iloc[0]), local_visit=exported_visit)
        row.update(zip(POS, values[0].detach().cpu().tolist()))
        rows.append(row)
    # Deliberately preserve the old post-side groupby order. Do not resort by
    # the new anonymous salt and silently alter the FP64 reduction path.
    result = pd.DataFrame(rows, columns=IDENTITY+list(POS))
    require(len(result) == 4*len(expected) and result.local_visit.is_unique and
            result.groupby('content_token').size().eq(4).all(),
            'RR1 C target summaries lack complete four-repeat bags')
    result.attrs['target_provenance'] = dict(version=VERSION, role_id=r['id'],
        target_mode=target_mode, consumer=consumer, source_package=request['name'],
        source_path=rel(source), source_sha256=sidecar['sha256'],
        sidecar_path=rel(sidecar_path), sidecar_sha256=sidecar_hash,
        columns=request['columns'], filters=request['filters'],
        contents=expected, visits=len(result), rows_before_aggregation=len(frame),
        post_side_only=True, source_local_key_exported=target_mode == 'paired',
        anonymous_key_salt=ANONYMOUS_SALT if target_mode == 'anonymous' else None,
        cross_side_visit_join=False,
        comparison_only=consumer == 'legacy-comparison',
        target_row_order='original-post-side-local-visit-sort; anonymous rename afterwards')
    # Consumers receive separate copies, including nested provenance lists.
    # In particular a comparison reader cannot mutate an alignment consumer's
    # flags, and P/G generation relations are never part of the cache reuse.
    _TARGET_CACHE[key] = _frame_copy(result)
    _TARGET_CACHE.move_to_end(key)
    while len(_TARGET_CACHE) > 8:
        _TARGET_CACHE.popitem(last=False)
    return _frame_copy(result)


def historical_paired_post(r):
    """Old P-GroupAlign source, solely to audit the historical path deviation."""
    return load_targets(r, target_mode='paired', consumer='legacy-comparison')


def anonymous_bag_fingerprints(frame):
    """Per-content four-visit numeric multisets, independent of visit identity.

    This helper returns no old/new visit matching table. Exact composition is
    distinct from whether order-sensitive FP64 group targets are identical.
    """
    require(set(IDENTITY+list(POS)) <= set(frame), 'Target bag fingerprint schema')
    result = {}
    for content, g in frame.groupby('content_token', sort=True):
        require(len(g) == 4, 'Target bag fingerprint needs four complete visits')
        values = np.asarray(g[POS], dtype=np.float64)
        require(np.isfinite(values).all(), 'Nonfinite C post target bag')
        rows = sorted(hashlib.sha256(row.tobytes()).hexdigest() for row in values)
        result[str(content)] = dict(visits=4,
            sha256=hashlib.sha256(json.dumps(rows, separators=(',', ':')).encode()).hexdigest())
    return result


def capability_negative_tests():
    """Pure routing tests; no real package, contract, CUDA or target is read."""
    r = dict(id='synthetic/rr1', C_contents=['synthetic-'+str(i) for i in range(12)])
    request = target_request(r, target_mode='anonymous', consumer='alignment')
    calls = []
    def spy(role, name, purpose, **kwargs):
        if name == 'C-paired':
            raise RuntimeError('Forbidden synthetic paired hook called')
        calls.append(name)
        return 'synthetic-only'
    require(_consume_request(r, request, spy) == 'synthetic-only' and
            calls == ['C-group-post'], 'Anonymous target route touched the paired hook')
    rejected = 0
    for name in ['C-paired', 'C-group-pre', 'source-pre-flow', 'source-query-pre']:
        bad = dict(request, name=name)
        try:
            validate_request(bad)
        except RuntimeError:
            rejected += 1
    bad = dict(request, columns=IDENTITY+['pre_'+v for v in ATOMIC])
    try:
        validate_request(bad)
    except RuntimeError:
        rejected += 1
    require(rejected == 5, 'Anonymous target negative capabilities did not all reject')
    return dict(passed=True, synthetic_only=True, paired_hook_calls=0,
        anonymous_source='C-group-post', rejected_requests=rejected,
        kernel_relation_changed=False, real_package_reads=0, model_fits=0)
