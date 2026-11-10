"""HTG1 P0 metadata certification for legal META, H and HOA1 producers."""

from collections import Counter
from pathlib import Path

from eval.pcst_hard_output_alignment import full_registry as reg
from eval.pcst_hard_output_alignment import full_runner


c = reg.c
MUR = c.ROOT / 'outputs/material-utility-reference-mur1/run-01/full'
MUR_SHA = 'dc51eca18fa7242b4d4ca8d71baf3aa1dc464c603e77d6692799afda9e8e60ec'
HOA = reg.OUT / 'formal/a03'
HOA_SHA = '9ff595791be3c52d5a545d88470724f129321d18def1f4a1c75ed5943e9fde13'
F0 = reg.OUT / 'preparation/f0-01/complete.json'
F0_SHA = '596997c5b97c6934aa65f65a9c26a14514ac633e571a6f45d2f518d5e268188e'
POS = [f'Z167-POS_x{i:03d}' for i in range(167)]
FORBIDDEN_POST = {'label_id', 'label', 'truth', 'true_class', 'y', 'is_U', 'content_id'}
DEPLOYMENTS = {'shadowsocks', 'trojan', 'vless', 'vmess'}


def _require(condition, reason):
    c.require(condition, 'HTG1 inventory: ' + reason)


def _desc(path, sha):
    return dict(path=c.rel(path), sha256=sha)


def _read(desc, why):
    _require(Path(desc['path']).suffix == '.json', 'JSON-only authority')
    return reg.read(desc, 'HTG1 ' + why)


def _member(receipt, desc):
    _require(receipt['files'].get(desc['path']) == desc['sha256'], 'bound SHA256 member')


def _bound(receipt, path, why):
    return _read(reg.member(receipt, path), why)


def _members(scope, *, source):
    train = set(scope['train_contents'])
    held = set(scope['validation_contents'])
    cal = set(scope['C_contents'])
    withheld = set(scope['U_contents'])
    sizes = (18, 6, 12, 6) if source else (24, 6, 16, 8)
    _require(tuple(map(len, (train, held, cal, withheld))) == sizes
             and not train & held and not cal & withheld and cal | withheld == train
             and all(len(scope[k]) == n for k, n in zip(
                 ('train_contents', 'validation_contents', 'C_contents', 'U_contents'), sizes)),
             'exact disjoint role content sets')
    _require(scope['level'] == scope['kind'] == ('source' if source else 'outer')
             and scope['group'] in ('G0', 'G1', 'G2') and len(set(scope['missing'])) == 2,
             'exact registered role kind and mask')
    return train, held


def _authorize_evaluation(scope, entries, fixed):
    _require(set(entries) == {'post', 'label'}, 'only typed held-side capabilities')
    meta = scope['level'] == 'source'
    kind_prefix = 'source-query-' if meta else 'H-'
    for kind, desc in entries.items():
        columns = [desc['source_id']]
        if kind == 'post':
            columns += POS
        else:
            columns += ['content_id', 'label_id']
            if meta:
                columns += ['protocol', 'is_U']
        _require(desc['level'] == scope['level'] and desc['kind'] == kind_prefix + kind
                 and desc['expected_rows'] == 24 and desc['columns'] == columns
                 and all(fixed.get(c.canonical(desc[p])) == desc[h]
                         for p, h in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')))
                 and not any(x in desc['path'].lower() for x in
                             ('/h-pre', '/source-query-pre', '/target-u', '/kernels/')),
                 'typed held post/label descriptor and separate roles')
        md = _read(dict(path=desc['metadata_path'], sha256=desc['metadata_sha256']),
                   'inherited post/label sidecar only')
        _require(md['role_id'] == scope['id'] and md['kind'] == desc['kind']
                 and md['rows'] == 24 and md['sha256'] == desc['sha256']
                 and set(columns) <= set(md['columns'])
                 and (kind != 'post' or not FORBIDDEN_POST & set(md['columns'])),
                 'physical post sidecar excludes labels')


def _mur():
    root = _desc(MUR / 'complete.json', MUR_SHA)
    completed = _read(root, 'completed pinned MUR1 experiment')
    _require(completed['passed'] is True and completed['status'] == 'complete'
             and completed['models'] == 1620 and completed['predictions'] == 38880,
             'closed MUR1 completion')
    contract_receipt = _bound(completed, MUR / 'contract-seal.json', 'MUR1 exact contract seal')
    contract = _bound(completed, MUR / 'contract.json', 'MUR1 exact registered task contract')
    _member(contract_receipt, reg.member(completed, MUR / 'contract.json'))
    inherited = _bound(contract_receipt, MUR / 'inventory.json', 'MUR1 exact training role authority')
    _require(contract_receipt['passed'] is True and contract_receipt['full_authorized'] is True
             and contract['experiment'] == 'MUR1-full-v1' and contract['full_authorized'] is True
             and contract['t'] == 4 and contract['lambda_x'] == .0025
             and all(contract[k] is False for k in
                     ('actual_H_pre_allowed', 'source_query_pre_allowed', 'target_U_training_numeric_allowed'))
             and all(contract[k] == inherited[k] for k in
                     ('scopes', 'policy_groups', 'evaluation_entries', 'evaluation_fixed')),
             'same 167D training/evaluation membership, closed prohibited routes')
    return root, contract, inherited


def _roles(contract, ptv_state):
    src = [s for s in contract['scopes'] if s['level'] == 'source']
    outer = {s['id']: s for s in contract['scopes'] if s['level'] == 'outer'}
    ptv = {s['id']: s for s in ptv_state['ptv_inventory']['roles'] if s['is_historical_direction']}
    _require(len(src) == len(ptv) == 120 and len(outer) == 60
             and {s['id'] for s in src} == set(ptv)
             and set(contract['evaluation_entries']) == set(ptv) | set(outer),
             '120 historical META and 60 outer capabilities')
    for role in outer.values():
        _members(role, source=False)
        _require(role['target'] in DEPLOYMENTS and set(role['sources']) == DEPLOYMENTS - {role['target']},
                 'held actual target excluded from outer source library')
        _authorize_evaluation(role, contract['evaluation_entries'][role['id']], contract['evaluation_fixed'])
    expected_groups = {}
    by_id = {s['id']: s for s in src}
    for role in src:
        rid = role['id']
        train, query = _members(role, source=True)
        original = ptv[rid]
        parent = outer[role['parent_role_id']]
        target = parent['target']
        _require(all(role[key] == original[key] for key in (
                     'id', 'kind', 'level', 'sources', 'target', 'query_deployment', 'excluded_deployment',
                     'outer', 'inner_index', 'group', 'train_contents', 'validation_contents',
                     'C_contents', 'U_contents', 'missing', 'parent_role_id', 't_effective'))
                 and role['target'] == role['query_deployment'] and target == role['excluded_deployment']
                 and target != role['target']
                 and set(role['sources']) | {role['target']} == DEPLOYMENTS - {target}
                 and train | query == set(parent['train_contents'])
                 and not (train | query) & set(parent['validation_contents'])
                 and set(role['C_contents']) <= set(parent['C_contents'])
                 and set(role['U_contents']) <= set(parent['U_contents'])
                 and role['group'] == parent['group'] and role['outer'] == parent['outer'],
                 'META role excludes actual target deployment and every outer H content')
        expected_groups.setdefault(f"{role['outer']}/{target}", set()).add(rid)
        _authorize_evaluation(role, contract['evaluation_entries'][rid], contract['evaluation_fixed'])
    groups = contract['policy_groups']
    _require(len(groups) == 20 and set(expected_groups) == set(groups) and all(
        len(rids) == len(set(rids)) == 6 and expected_groups[key] == set(rids)
        and {(by_id[rid]['group'], by_id[rid]['inner_index']) for rid in rids}
        == {(mask, inner) for mask in ('G0', 'G1', 'G2') for inner in (0, 1)}
        for key, rids in groups.items()), '20 fold/deployment groups of six legal META tasks')
    pilot = sorted(rid for rid, s in ptv.items() if s['outer'] == 0 and s['inner_index'] == 1)
    _require(len(pilot) == 12 and Counter(ptv[rid]['excluded_deployment'] for rid in pilot)
             == dict.fromkeys(DEPLOYMENTS, 3), 'fixed f0/i1 four deployments by three masks')
    return ptv, by_id, outer, groups, pilot


def _pair(desc, key, scope):
    """Authenticate pair/arm metadata, leaving model tensors unopened."""
    path = reg.path(desc)
    seal = _read(desc, 'previous P/Perm kernel receipt')
    _require(seal['passed'] is True and seal['fit_count'] == 2
             and path.parent.name == seal['key'] == key and seal['scope'] == scope,
             'exact closed previous kernel scope')
    markers = {arm: path.with_name(arm + '.complete.json') for arm in ('P', 'Perm')}
    _require(set(seal['files']) == {c.rel(p) for p in markers.values()}, 'two exact upstream arm receipts')
    fits = {}
    for arm, marker in markers.items():
        fit_seal = _bound(seal, marker, 'closed accepted kernel arm')
        row = _bound(fit_seal, marker.with_name(arm + '.json'), 'kernel fit metadata only')
        audit = row['audit']
        _require(fit_seal['passed'] is True and fit_seal['new_fit'] is True
                 and fit_seal['exact_state_readback'] is True and fit_seal['key'] == row['key'] == key
                 and fit_seal['arm'] == row['arm'] == arm and row['scope'] == scope
                 and reg.path(row['model']) == marker.with_name(arm + '.pt')
                 and audit['contents'] == len(scope['contents']) and audit['visits'] == 4 * len(scope['contents'])
                 and audit['steps'] == 400 and audit['physical_weight'] == .25
                 and len(audit['physical_scales']) == 3, 'same numerical kernel policy and arm')
        _member(fit_seal, row['model'])
        fits[arm] = dict(row, complete=reg.member(seal, marker))
    for field in ('physical_scales', 'training_draw_seed', 'audit_draw_seed', 'frozen_source_sha256'):
        _require(fits['P']['audit'][field] == fits['Perm']['audit'][field], 'shared P/Perm policy ' + field)
    return fits


def _scope(role, train, held, phase, *, key=None, seal=None, fits=None, forecast=None):
    return dict(target=role['target'], kind=f'C{len(train)}', train=list(train), held=list(held),
                scope=dict(target=role['target'], contents=list(train), phase=phase),
                key=key, seal=seal, fits=fits, forecast=forecast)


def _first_mur_split(role, train_size, held_size):
    fold, = [item for item in role['C_folds'] if item['index'] == 0]
    train, held = fold['train_contents'], fold['held_contents']
    _require(len(train) == len(set(train)) == train_size and len(held) == len(set(held)) == held_size
             and not set(train) & set(held) and set(train) | set(held) == set(role['C_contents']),
             'legal deterministic MUR C-only physical split')
    return train, held


def _hoa(ptv_state, references, meta_roles, mur_meta, pilot_ids, outer_roles):
    origin = _desc(HOA / 'complete.json', HOA_SHA)
    completed = _read(origin, 'completed pinned HOA1-FULL')
    _require(completed['passed'] is True and completed['stage'] == 'completed' and completed['roles'] == 360
             and completed['S'] == 72 and completed['T'] == 288
             and all(completed[k] == 0 for k in ('actual_H_reads', 'query_pre_reads',
                                                  'target_U_training_numeric_reads')),
             'complete closed HOA1 donor authority')
    model_barrier = _bound(completed, HOA / 'models-complete.json', 'bound model registry')
    model_registry = _bound(model_barrier, HOA / 'model-registry.json', 'HOA1 C12 registry')
    _require(model_barrier['roles'] == 360 and model_barrier['logical_endpoints'] == 1800
             and model_barrier['source_query_reads'] == model_barrier['query_label_reads'] == 0
             and len(model_registry['C12_pairs']) == 120, 'same closed HOA1 C12 bank')
    c12_entries = {row['role_id']: row for row in model_registry['entries'] if row['arm'] == 'HOA1-P-167'}
    upstream = _bound(completed, HOA / 'upstream/complete.json', 'bound C9 evaluation seal')
    index = _bound(upstream, HOA / 'upstream/run-index.json', 'bound C9 forecast registry')
    source = {row['scope_id']: row for row in ptv_state['scopes']}
    _require(len(index['records']) == len(source) == 288, 'complete 288 C9 forecast records')
    pilot_wanted = {(rid, 'MIX', 0) for rid in pilot_ids}
    matched_c9 = {}
    for row in index['records']:
        identity = row['role_id'], row['scheme'], row['slot']
        if identity not in pilot_wanted:
            continue
        scope = source[row['scope_id']]
        split = scope['split']
        _require(scope['role'] == meta_roles[row['role_id']] and split['scheme'] == 'MIX' and split['slot'] == 0
                 and len(split['train']) == 9 and len(split['held']) == 3
                 and set(split['train']) | set(split['held']) == set(scope['role']['C_contents'])
                 and not set(split['train']) & set(split['held'])
                 and scope['generator_cache_key'] == row['C9_generator_key'],
                 'registered first MIX content split and original input key')
        _member(upstream, row['complete'])
        done = _read(row['complete'], 'closed C9 forecast scope')
        candidate_path = reg.path(row['complete']).with_name('candidate-complete.json')
        candidate_desc = reg.member(done, candidate_path)
        _require(row.get('candidate', candidate_desc) == candidate_desc and done['scope_id'] == row['scope_id'],
                 'exact preceding C9 forecast receipt')
        cand = _read(candidate_desc, 'C9 forecast sealed before held post')
        detail = _bound(cand, candidate_path.with_name('candidate-forecasts.json'), 'C9 forecast scope metadata')
        pair = detail['models']
        _member(cand, pair)
        _require(cand['passed'] is True and cand['truth_decoded'] is False
                 and detail['truth_decoded'] is False and detail['scope_id'] == row['scope_id']
                 and detail['split'] == split, 'pre-truth frozen C9 model fit')
        spec = _scope(scope['role'], split['train'], split['held'], 'MIX',
                      key=row['C9_generator_key'], seal=pair, forecast=scope)
        spec['fits'] = _pair(pair, spec['key'], spec['scope'])
        _require(row['role_id'] not in matched_c9, 'unique fixed-pilot MIX')
        matched_c9[row['role_id']] = spec
    _require(set(matched_c9) == set(pilot_ids), 'all twelve fixed pilot C9 roles have certified reusable fits')

    c12_cache, result = {}, {}
    for rid, role in meta_roles.items():
        entry = c12_entries[rid]
        bridge_desc = entry['role_complete']
        _member(model_barrier, bridge_desc)
        bridge_path = reg.path(bridge_desc)
        bridge = _read(bridge_desc, 'closed C12 role bridge')
        record_desc = _bound(bridge, bridge_path.with_name('bridge.json'), 'bound C12 producer bridge')['producer']
        _member(bridge, record_desc)
        producer = _read(record_desc, 'closed C12 producer receipt')
        record = _bound(producer, reg.path(record_desc).with_name('record.json'), 'C12 generator linkage metadata')
        generator = record['generator']
        key, pair = generator['cache_key'], generator['pair']
        original = reg.path(references[rid]['PCST-P-167']['generator'])
        _require(bridge['role_id'] == producer['role_id'] == record['role_id'] == rid
                 and bridge['query_reads'] == producer['query_reads'] == record['query_reads'] == 0
                 and record['endpoints']['HOA1-P-167']['model'] == entry['model']
                 and original.parent.parent.name == key and model_registry['C12_pairs'][key] == pair,
                 'same original role C12 input key and sealed kernel lineage')
        _member(producer, pair)
        spec = _scope(role, sorted(role['C_contents']), [], 'full-C', key=key, seal=pair)
        if key not in c12_cache:
            c12_cache[key] = spec['scope'], pair, _pair(pair, key, spec['scope'])
        old_scope, old_seal, fits = c12_cache[key]
        _require(old_scope == spec['scope'] and old_seal == pair, 'identical C12 scope upon reuse')
        spec['fits'] = fits
        c9 = matched_c9.get(rid)
        if c9 is None:
            train, held = _first_mur_split(mur_meta[rid], 9, 3)
            c9 = _scope(role, train, held, 'MIX')
        result[rid] = dict(C12=spec, C9=c9)
    outer = {}
    c12_by_members = {(scope['target'], tuple(scope['contents'])): (key, pair, fits)
                      for key, (scope, pair, fits) in c12_cache.items()}
    for rid, role in outer_roles.items():
        entry = dict(C16=_scope(role, sorted(role['C_contents']), [], 'full-C'))
        if role['outer'] == 0:
            train, held = _first_mur_split(role, 12, 4)
            scope = _scope(role, sorted(train), held, 'full-C')
            same_members = c12_by_members.get((role['target'], tuple(scope['train'])))
            if same_members is not None:
                scope['key'], scope['seal'], scope['fits'] = same_members
            entry['C12'] = scope
        outer[rid] = entry
    return origin, result, outer


def build():
    """Return HTG1 authority from JSON metadata, without opening data/tensors."""
    mur_root, mur_contract, mur_inventory = _mur()
    f0 = _desc(F0, F0_SHA)
    state, roster, reuse = full_runner.load_preparation(f0)
    meta, mur_meta, outer, groups, pilot = _roles(mur_contract, state)
    hoa_root, kernels, outer_kernels = _hoa(state, reuse['references'], meta, mur_meta, pilot, outer)
    definitions = [item for spec in [*kernels.values(), *outer_kernels.values()] for item in spec.values()]
    count = Counter((item['kind'], 'reusable' if item['fits'] is not None else 'needs_fit')
                    for item in definitions)
    fit_scopes = {(v['kind'], v['target'], v['scope']['phase'], tuple(sorted(v['train'])))
                  for v in definitions if v['fits'] is None}
    counts = dict(meta_roles=len(meta), outer_roles=len(outer), pilot_roles=len(pilot), policy_groups=len(groups),
                  per_role_kernel_scopes={f'{size}_{mode}': n for (size, mode), n in sorted(count.items())},
                  new_unique_kernel_scopes=dict(Counter(row[0] for row in sorted(fit_scopes))),
                  pilot_reused_C12=sum(kernels[rid]['C12']['fits'] is not None for rid in pilot),
                  pilot_reused_C9=sum(kernels[rid]['C9']['fits'] is not None for rid in pilot),
                  numerical_payload_reads=0, H_numeric_reads=0, query_numeric_reads=0,
                  actual_H_pre_allowed=False, source_query_pre_allowed=False,
                  target_U_training_numeric_allowed=False)
    return dict(meta_roles=meta, outer_roles=outer, pilot_ids=pilot, policy_groups=groups,
                evaluation_entries=mur_contract['evaluation_entries'], meta_kernel_scopes=kernels,
                outer_kernel_scopes=outer_kernels, ptv_state=state, ptv_roster=roster,
                mur_contract=mur_contract, mur_inventory=mur_inventory, counts=counts,
                receipts=dict(mur=mur_root, hoa=hoa_root, hoa_f0=f0))
