"""TRC1 P0 inventory and bounded immutable-kernel reuse qualification.

The coordinator calls P0 once, before P1.  No view is generated, classifier is
fit, held numeric target is opened, or old model tensor is loaded here.  Pool
tensors are inspected one at a time through common's SHA/scoped capability.
"""
from __future__ import annotations

import hashlib
import time

import numpy as np
import pandas as pd

import common as c
import fold_materials as materials


VERSION = 'TRC1-P0-global-fold-and-reuse-inventory-v1'
PACKAGE_NAMES = ('source-post', 'source-pre', 'C-post', 'source-pre-flow')
PILOT_GROUPS = ('G0', 'G1', 'G2', 'G0')
_RESULT = None


def _fingerprint(value):
    return hashlib.sha256(c.encoded(value)).hexdigest()


def _groups(frame):
    return frame.groupby(['protocol', 'content_id', 'label_id'], observed=True).size().sort_index()


def _role_metadata(r, frames):
    source, pre, C, flow = [frames[name] for name in PACKAGE_NAMES]
    n, nc = (144, 48) if r['kind'] == 'source' else (288, 64)
    c.require(len(source) == len(pre) == n and len(C) == nc,
              'P0 full source/C visit counts changed: '+r['id'])
    for name, frame in [('source-post', source), ('source-pre', pre), ('C-post', C)]:
        c.require(list(frame) == c.META and frame.visit_token.is_unique and
                  not frame[c.META].isna().any().any() and _groups(frame).eq(4).all(),
                  'P0 complete four-repeat unique META scope failed: '+name)
        c.require(frame.groupby('content_id', observed=True).label_id.nunique().eq(1).all(),
                  'P0 a content has conflicting business labels')
    c.require(set(source.protocol) == set(pre.protocol) == set(r['sources']) and
              set(C.protocol) == {r['target']} and
              set(source.content_id) == set(pre.content_id) == set(r['train_contents']) and
              set(C.content_id) == set(r['C_contents']), 'P0 role/deployment/content mismatch')
    c.require(_groups(source).equals(_groups(pre)),
              'P0 independently ordered pre/post composition mismatch')
    query = set(r['validation_contents'])
    c.require(not (set(source.content_id)|set(C.content_id))&query,
              'P0 source/query content overlap')
    if r['kind'] == 'source':
        c.require(r['outer'] == 0 and r['inner_index'] == 0 and
                  r['excluded_deployment'] not in set(source.protocol)|set(C.protocol),
                  'P0 unregistered source scope or actual-target contamination')
    ys, yc = c.truths(source), c.truths(C)
    c.require(set(ys) == set(range(6)) and set(yc) == set(range(6))-set(r['missing']),
              'P0 six source/four C business support changed')
    for protocol in r['sources']:
        c.require(set(c.truths(source.loc[source.protocol.eq(protocol)])) == set(range(6)),
                  'P0 source deployment lacks a required business')
    c.require(list(flow) == c.META and len(flow) > 0 and
              not flow[c.META].isna().any().any() and
              set(flow.visit_token) == set(pre.visit_token),
              'P0 flow parent set/schema mismatch')
    parent = pre.set_index('visit_token')
    for column in ('protocol', 'content_id', 'label_id'):
        c.require(np.array_equal(flow[column].to_numpy(),
                                parent.loc[flow.visit_token, column].to_numpy()),
                  'P0 flow metadata differs from pre parent: '+column)
    c.require(flow.groupby('visit_token', observed=True).size().gt(0).all(),
              'P0 empty connection parent')
    return dict(role_id=r['id'], kind=r['kind'], role_target=r.get('role_target', r['target']),
        query_deployment=r['target'], source_visits=n, C_visits=nc,
        source_connections=len(flow), source_businesses=6, C_businesses=4,
        pre_post_check='independent side-local bags: composition only, no cross-side identity join',
        pre_flow_parent_identity_checked=True, four_repeats=True, query_overlap=False,
        metadata_fingerprints={name: materials._frame_fingerprint(frame, c.META)
                               for name, frame in frames.items()}, numeric_columns_read=0)


def _fold_inventory(r, frames):
    resources, exclusions, all_held = [], [], []
    source, pre, C, flow = [frames[name] for name in PACKAGE_NAMES]
    c.require(len(r['C_folds']) == 4 and [f['index'] for f in r['C_folds']] == list(range(4)),
              'P0 four fixed ordered C folds required')
    for f in r['C_folds']:
        held, train = set(f['held_contents']), set(f['train_contents'])
        nheld = 3 if r['kind'] == 'source' else 4
        c.require(len(held) == nheld and len(train) == 3*nheld and
                  not held&train and held|train == set(r['C_contents']),
                  'P0 C fold partition mismatch')
        c.require(sorted(c.token('pq-content:', v) for v in held) == sorted(f['held_tokens']) and
                  sorted(c.token('pq-content:', v) for v in train) == sorted(f['train_tokens']),
                  'P0 opaque/content fold registry mismatch')
        all_held.extend(held)
        allowed = set(r['train_contents'])-held
        ss = source.loc[source.content_id.isin(allowed)]
        pp = pre.loc[pre.content_id.isin(allowed)]
        cc = C.loc[C.content_id.isin(train)]
        hh = C.loc[C.content_id.isin(held)]
        ff = flow.loc[flow.content_id.isin(allowed)]
        ns, nC = (120, 36) if r['kind'] == 'source' else (240, 48)
        c.require(len(ss) == len(pp) == ns and len(cc) == nC and len(hh) == 4*nheld and
                  _groups(ss).equals(_groups(pp)) and set(ff.visit_token) == set(pp.visit_token),
                  'P0 fold counts or globally filtered flow parent mismatch')
        c.require(set(c.truths(cc)) == set(range(6))-set(r['missing']) and
                  hh.drop_duplicates('content_id').label_id.nunique() == nheld,
                  'P0 C fold business support or held-business balance mismatch')
        for protocol in r['sources']:
            c.require(set(c.truths(ss.loc[ss.protocol.eq(protocol)])) == set(range(6)),
                      'P0 global content exclusion removed a required source business')
        fold_record = dict(role_id=r['id'], kind=r['kind'], fold=int(f['index']),
            role_target=r.get('role_target', r['target']), query_deployment=r['target'],
            held_contents='|'.join(sorted(held)), C_train_contents='|'.join(sorted(train)),
            held_C_contents=nheld, retained_source_contents=len(allowed),
            source_visits=len(ss), source_pre_visits=len(pp), C_visits=len(cc),
            held_C_visits=len(hh), source_connections=len(ff),
            excluded_source_visits=len(source)-len(ss), excluded_source_pre_visits=len(pre)-len(pp),
            excluded_source_connections=len(flow)-len(ff), excluded_C_visits=len(C)-len(cc),
            generated_rows=8*len(pp), small_rows=2*len(ss)+8*len(pp)+len(cc),
            source_real_mass=1/3, source_CORAL_mass=.3, generated_mass=1/30, C_mass=1/3,
            t=4., global_content_exclusion=True, numeric_columns_read=0)
        fold_record['scope_fingerprint'] = _fingerprint(fold_record)
        resources.append(fold_record)
        for name in PACKAGE_NAMES:
            frame = frames[name]
            if name == 'source-pre-flow':
                parents = frame.groupby(c.META, observed=True, sort=False).size().reset_index(name='connection_rows')
            else:
                parents = frame.copy(); parents['connection_rows'] = 0
            excluded = parents.content_id.isin(held)
            for position, ((_, row), remove) in enumerate(zip(parents.iterrows(), excluded)):
                exclusions.append(dict(role_id=r['id'], kind=r['kind'], fold=int(f['index']),
                    package=name, parent_position=position,
                    visit_token=str(row.visit_token), protocol=str(row.protocol),
                    content_id=str(row.content_id), label_id=str(row.label_id),
                    connection_rows=int(row.connection_rows), excluded=bool(remove),
                    retained_for_fit=not bool(remove),
                    exclusion_reason='held-C-content-global' if remove else 'retained-training',
                    scope_fingerprint=fold_record['scope_fingerprint']))
    c.require(sorted(all_held) == sorted(r['C_contents']),
              'P0 C content held zero/multiple times')
    return resources, exclusions


def _pool_record(r, K, fold):
    started = time.perf_counter()
    pool = c.pool(r, K, fold)
    root = c.OLD/'kernels'/r['id']/K if fold is None else (
        c.inherited_root(r)/'C-oof'/r['id']/K/f'fold-{fold}'/'kernel')
    path = root/'pool.pt'
    expected = sorted(c.token('pq-content:', v) for v in r['C_contents']) if fold is None else (
        sorted(r['C_folds'][fold]['train_tokens']))
    forbidden = set() if fold is None else set(r['C_folds'][fold]['held_tokens'])
    c.require(pool['contents'] == expected and not set(pool['contents'])&forbidden and
              pool['scope']['donor_loco_fits'] == len(expected) and
              pool['scope']['forbidden_query_reads'] == 0,
              'P0 reused pool donor scope/count changed')
    seen = []
    for audit in pool['audits']:
        held = audit['held']
        c.require(held is None or held in expected, 'P0 foreign donor LOCO held content')
        train = expected if held is None else [v for v in expected if v != held]
        c.require(audit['train_contents'] == train and not set(train)&forbidden,
                  'P0 reused LOCO center contains globally held C')
        seen.append(held)
    c.require(len(seen) == len(set(seen)) and set(seen) == {None, *expected} and
              len(expected)-1 >= 8, 'P0 repeated/missing LOCO or K8 donor support')
    authority = c.pool_authority(r, K, fold)
    record = dict(role_id=r['id'], kind=r['kind'], K=K, fold=fold,
        path=c.rel(path), sha256=c.sha(path), sidecar=authority.get('sidecar'),
        sidecar_sha256=authority.get('sidecar_sha256'),
        metadata_source=authority['metadata_source'],
        metadata_path=authority['metadata_path'],
        metadata_sha256=authority['metadata_sha256'],
        payload_sha256=authority['payload_sha256'],
        authority_chain=authority['authority_chain'],
        input_sha256=pool['input_sha256'], train_tokens=expected,
        excluded_tokens=sorted(forbidden), LOCO_centers=len(seen),
        LOCO_train_counts=[len(v['train_contents']) for v in pool['audits']],
        nearest_contents=8, reused_frozen=True, new_Ridge_fits=0,
        held_content_in_kernel=False, seconds=time.perf_counter()-started)
    del pool
    return record


def _aliases(roles):
    rows, t_counts = [], {4.: 0, 1.: 0}
    for r in roles:
        choices_path = c.PQ2/'selection'/r['id']/'choices.json'
        choices = c.read_json(choices_path)
        t = float(choices['choices']['Z167-POS']['t'])
        c.require(t in t_counts, 'P0 historical outer t is neither4 nor1')
        t_counts[t] += 1
        for K in ('P', 'G'):
            arm = 'CC-'+K+'-V'
            path = c.OLD/'models/outer'/r['id']/(arm+'.json')
            metadata = c.read_json(path)
            c.require(metadata['role_id'] == r['id'] and metadata['arm'] == arm and
                      metadata['optimizer'].get('accepted') is True and float(metadata['t']) == t,
                      'P0 historical zero-model metadata identity/acceptance/t changed')
            rows.append(dict(role_id=r['id'], kind=r['kind'], K=K, old_arm=arm,
                metadata_path=c.rel(path), metadata_sha256=c.sha(path),
                historical_t=t, new_fixed_t=4., potential_alias=t == 4.,
                exact_alias_verified=False, model_tensor_loaded=False,
                declared_payload_sha256=metadata.get('sha256'),
                declared_training_fingerprint=metadata.get('training_fingerprint'),
                requires_new_t4_fit=t != 4.,
                deferred_checks='full-C training fingerprint; exact mu/scale/t; original risk and gradient; model payload SHA'))
    c.require(t_counts == {4.: 56, 1.: 4}, 'P0 expected56 t4/four t1 historical roles changed')
    c.require(sum(row['potential_alias'] for row in rows) == 112 and
              sum(row['requires_new_t4_fit'] for row in rows) == 8,
              'P0 potential aliases/new zero-model count changed')
    return pd.DataFrame(rows), {'t4': t_counts[4.], 't1': t_counts[1.]}


def _pilots(sources, roles):
    selected = {'source': [], 'outer': []}
    for kind, registered in [('source', sources), ('outer', roles)]:
        for target, group in zip(c.PROTOCOLS, PILOT_GROUPS):
            matches = [r for r in registered if r['outer'] == 0 and r['group'] == group and
                       r.get('role_target', r['target']) == target and
                       (kind != 'source' or r['inner_index'] == 0)]
            c.require(len(matches) == 1, 'P0 fixed target/group pilot scope missing/ambiguous')
            selected[kind].append(matches[0])
    return selected


def P0():
    """Register72 scopes,288 fold resources and720 existing pool inspections."""
    global _RESULT
    started = time.perf_counter()
    c.require(c._PHASE == 'P0', 'TRC1 P0 inventory cannot run after fitting starts')
    cfg = c.contract()
    roles, sources = cfg['roles'], cfg['source_tasks']
    c.require(len(roles) == 60 and len(sources) == 12 and
              len({r['id'] for r in roles+sources}) == 72, 'P0 fixed72 unique roles required')
    all_roles = sources+roles
    checks, resource_rows, parent_rows, all_source = [], [], [], []
    flow_parents = {}
    metadata_start = time.perf_counter()
    for r in all_roles:
        c.guard()
        frames = materials.prepare_metadata(r)
        checks.append(_role_metadata(r, frames))
        resources, excluded = _fold_inventory(r, frames)
        resource_rows.extend(resources); parent_rows.extend(excluded)
        all_source.append(frames['source-post'])
        for visit, frame in frames['source-pre-flow'].groupby('visit_token', observed=True, sort=False):
            first = frame.iloc[0]
            record = (str(first.protocol), str(first.content_id), str(first.label_id), len(frame))
            c.require(visit not in flow_parents or flow_parents[visit] == record,
                      'P0 repeated source parent connection count/identity conflict')
            flow_parents[visit] = record
    population = pd.concat(all_source, ignore_index=True).drop_duplicates()
    c.require(len(population) == population.visit_token.nunique() == 480 and
              population.content_id.nunique() == 30 and
              population.groupby('content_id', observed=True).label_id.nunique().eq(1).all(),
              'P0 global480 visits/30 contents metadata replay failed')
    c.require(len(flow_parents) == 480 and sum(v[3] for v in flow_parents.values()) == 23566,
              'P0 global480 source-pre parents/23566 connections replay failed')
    c.require(len(resource_rows) == 288, 'P0 requires all288 C-fold resource scopes')
    metadata_seconds = time.perf_counter()-metadata_start
    directory = c.OUT/'P0'
    resources_path, parents_path = directory/'fold-resources.parquet', directory/'parent-exclusions.parquet'
    c.save(pd.DataFrame(resource_rows), resources_path)
    c.save(pd.DataFrame(parent_rows), parents_path)
    checks_path = directory/'metadata-role-checks.json'
    c.write(checks_path, dict(passed=True, scopes=checks, distinct_visits=480,
                            contents=30, source_pre_connections=23566, numeric_columns_read=0))
    c.progress('P0_metadata_and_global_folds_checked', roles=72, fold_scopes=288)
    pool_start = time.perf_counter(); pools = []
    for r in all_roles:
        for fold in range(4):
            for K in ('P', 'G'):
                c.guard(); pools.append(_pool_record(r, K, fold))
        for K in ('P', 'G'):
            c.guard(); pools.append(_pool_record(r, K, None))
        c.progress('P0_frozen_role_kernels_checked', role_id=r['id'], pools=len(pools))
    c.require(len(pools) == 720 and sum(row['fold'] is not None for row in pools) == 576
              and sum(row['fold'] is None for row in pools) == 144,
              'P0 frozen fold/full kernel count changed')
    pool_seconds = time.perf_counter()-pool_start
    pools_path = directory/'pool-reuse-index.json'
    c.write(pools_path, dict(passed=True, pools=pools, new_Ridge_fits=0,
                            fold_pools=576, full_C_pools=144))
    aliases_start = time.perf_counter()
    aliases, old_t_counts = _aliases(roles)
    aliases_path = directory/'potential-zero-aliases.parquet'
    c.save(aliases, aliases_path)
    selected = _pilots(sources, roles)
    pilots_path = directory/'pilot-scopes.json'
    c.write(pilots_path, dict(passed=True,
        source_tasks=selected['source'], roles=selected['outer'],
        protocol_order=c.PROTOCOLS, group_order=list(PILOT_GROUPS),
        source_query_used_for_selection=False, business_score_gate=False))
    counts = dict(scopes=72, source_tasks=12, outer_roles=60, fold_resources=288,
        fold_pools=576, full_C_pools=144, pool_checks=720,
        distinct_visits=480, contents=30, source_pre_connections=23566,
        potential_outer_zero_aliases=112, exact_outer_zero_aliases=0,
        new_outer_zero_t4_models_required=8, new_source_small_zero_models_required=24,
        pilot_source_scopes=4, pilot_outer_scopes=4, pilot_fold_kernel_waves=64,
        pilot_source_receipts=32, pilot_outer_receipts=32,
        pilot_LR_max=256, old_t_counts=old_t_counts)
    timings = dict(metadata_seconds=metadata_seconds, pools_seconds=pool_seconds,
                   aliases_and_pilots_seconds=time.perf_counter()-aliases_start,
                   total_seconds=time.perf_counter()-started)
    files = [resources_path, parents_path, checks_path, pools_path, aliases_path, pilots_path]
    inventory_path = directory/'inventory.json'
    c.write(inventory_path, dict(passed=True, version=VERSION, counts=counts, timings=timings,
        pilot_source_ids=[r['id'] for r in selected['source']],
        pilot_role_ids=[r['id'] for r in selected['outer']],
        files={c.rel(path): c.sha(path) for path in files},
        exact_alias_verified=False, new_fits=0, full_experiment_started=False))
    files.append(inventory_path)
    completion = c.seal(directory/'complete.json', files, version=VERSION, counts=counts,
        timings=timings, new_fits=0, generated_training_views=0,
        H_reads=0, target_U_training_numeric_reads=0, source_query_reads=0,
        exact_alias_claimed=False, historical_audit_gaps_preserved=True)
    c.progress('P0_inventory_complete', scopes=72, pools=720, seconds=timings['total_seconds'])
    _RESULT = dict(passed=True, counts=counts, timings=timings,
        pilot_scopes=selected['source']+selected['outer'],
        pilot_source_ids=[r['id'] for r in selected['source']],
        pilot_role_ids=[r['id'] for r in selected['outer']],
        pilot_source_tasks=selected['source'], pilot_roles=selected['outer'],
        files=completion['files'], completion_path=c.rel(directory/'complete.json'))
    return _RESULT


def run():
    """Coordinator compatibility: run P0 once, then return its count map."""
    result = P0() if _RESULT is None else _RESULT
    return dict(result['counts'])


def pilot_scopes():
    """Fixed source4 then outer4 roles, never selected using held scores."""
    c.require(_RESULT is not None, 'P0 inventory must finish before pilot scope access')
    return [dict(r) for r in _RESULT['pilot_scopes']]
