"""Seal the complete HOA1 Z167 training matrix, with authenticated F1 and restart reuse."""
from collections import Counter
from math import isclose, isfinite
from pathlib import Path
import re
import time

from . import full_registry as reg


c = reg.c
ARMS = (*reg.REFERENCE_ARMS, *reg.NEW_ARMS)
SHORT_ARMS = ('P', 'Perm')
ROLES, C12_SCOPES = 360, 120


def _readback(path, payload):
    if not c.fs(path).exists():
        c.immutable(path, payload)
    desc = c.descriptor(path)
    c.require(reg.read(desc, 'HOA1 F3 exact checkpoint readback') == payload,
              'same immutable F3 checkpoint on restart')
    return desc


def _seal(path, members, **fields):
    expected = {c.rel(p): c.sha(p) for p in members}
    return _readback(path, dict(passed=True, files=expected, **fields))


def _scope(role):
    return dict(target=role['target'], contents=sorted(role['C_contents']), phase='full-C')


def _c12_key(reference):
    generator = reg.path(reference['PCST-P-167']['generator'])
    key = generator.parent.parent.name
    c.require(generator.name == 'model.pt' and generator.parent.name == 'P'
              and re.fullmatch(r'[0-9a-f]{64}', key), 'certified old full-C identity key')
    return key


def _pair(desc, key, scope, proof):
    path = reg.path(desc)
    seal = proof.receipt(desc)
    c.require(path.parent.name == key and seal['key'] == key and seal['scope'] == scope
              and scope['phase'] == 'full-C' and len(scope['contents']) == 12
              and seal['fit_count'] == 2, 'exact compatible 12-content generator pair')
    files = [path.with_name(arm+'.complete.json') for arm in SHORT_ARMS]
    c.require(set(seal['files']) == {c.rel(item) for item in files}, 'exact P/Perm generator receipt pair')
    result = {}
    for arm, marker in zip(SHORT_ARMS, files):
        receipt = proof.receipt(reg.member(seal, marker))
        meta_path = marker.with_name(arm+'.json')
        fit = c.bound(receipt, meta_path, 'HOA1 accepted full-C generator policy')
        audit = fit['audit']
        model = fit['model']
        c.require(receipt['key'] == fit['key'] == key and receipt['arm'] == fit['arm'] == arm
                  and receipt['new_fit'] and receipt['exact_state_readback']
                  and fit['scope'] == scope and reg.path(model) == marker.with_name(arm+'.pt')
                  and reg.member(receipt, reg.path(model)) == model
                  and audit['contents'] == 12 and audit['visits'] == 48 and audit['steps'] == 400
                  and audit['physical_weight'] == .25 and len(audit['physical_scales']) == 3,
                  'accepted same C12 rows, transport, hard output supervision and model bytes')
        result[arm] = fit
    for field in ('physical_scales', 'training_draw_seed', 'audit_draw_seed', 'frozen_source_sha256'):
        c.require(result['P']['audit'][field] == result['Perm']['audit'][field],
                  'C12 pair shares ' + field)
    return result


def _restore(fits, desc):
    import torch
    from eval.paired_conditional_spectral_transport_pcst1 import transport

    models = {}
    for arm in SHORT_ARMS:
        c.guard()
        model = fits[arm]['model']
        path = c.checked(reg.path(model), model['sha256'], 'HOA1 F3 exact compatible C12 weights')
        models[arm] = transport.restore(torch.load(path, map_location='cuda:0', weights_only=True))
        c.event(operation='HOA1_F3_C12_generator_decode', arm=arm, key=fits[arm]['key'],
                path=model['path'], pair=desc)
    a, b = (models[arm].state_dict() for arm in SHORT_ARMS)
    c.require(all(torch.equal(a[name], b[name]) for name in (
        'encoded_mean', 'encoded_scale', 'context_mean', 'context_scale', 'frequencies', 'lower', 'upper')),
        'restored C12 arms share frozen coordinate and support policy')
    return models, desc


def _role(desc, role, refs, proof):
    from .full_training import _qualified

    path = reg.path(desc)
    seal = proof.receipt(desc)
    row = c.bound(seal, path.with_name('record.json'), 'HOA1 F3 original qualified role')
    rid = role['id']
    c.require(seal['passed'] and seal['role_id'] == row['role_id'] == rid
              and seal['z167_only'] and row['passed'] and row['fit_count'] == row['new_heads'] == 2
              and row['reference_count'] == 3 and seal['query_reads'] == row['query_reads'] == 0
              and set(row['endpoints']) == set(ARMS), 'exact complete and closed five-arm role')
    risk = row['risk']
    c.require(risk['row_count'] == 1488 and risk['dimensions'] == 167 and risk['t'] == 4.
              and risk['lambda_x'] == .0025 and risk['bias_regularized'] is False
              and isclose(risk['total_mass'], 1., rel_tol=0., abs_tol=1e-12)
              and isclose(risk['generated_mass'], 1/30, rel_tol=0., abs_tol=1e-12),
              'same 167 risk mass, t=4 and classifier objective')
    pair = row['generator']['pair']
    c.require(row['generator']['cache_key'] == _c12_key(refs)
              and reg.member(seal, reg.path(pair)) == pair, 'role seals its exact compatible C12 pair')
    for arm, endpoint in row['endpoints'].items():
        producer = endpoint['complete']
        c.require(reg.member(seal, reg.path(producer)) == producer and endpoint['arm'] == arm,
                  'role directly seals each endpoint and arm')
        accepted = proof.receipt(producer)
        c.require(accepted['role_id'] == rid and reg.member(accepted, reg.path(endpoint['model'])) == endpoint['model'],
                  'exact original numerical model bytes and role identity')
        _qualified(endpoint['audit'], arm)
        audit = endpoint['audit']
        c.require(isfinite(audit['objective']) and all(audit[key] >= 0. for key in (
            'max_gradient', 'objective_replay_error', 'gradient_replay_error')),
            'finite original numerical risk and nonnegative verification errors')
        if arm in reg.REFERENCE_ARMS:
            c.require(all(endpoint[k] == refs[arm][k] for k in ('model', 'complete', 'role_complete'))
                      and endpoint['scaler_exact'] is True, 'identical F0 certified original reference')
        else:
            meta = c.bound(accepted, reg.path(endpoint['model']).with_suffix('.json'),
                           'HOA1 exact accepted new 167-head risk and model')
            c.require(accepted['arm'] == meta['arm'] == arm and meta['role_id'] == rid
                      and meta['passed'] and meta['accepted'] and meta['model'] == endpoint['model']
                      and meta['audit'] == endpoint['audit'] and meta['risk_fingerprint'] == endpoint['risk_fingerprint'],
                      'new endpoint model and original-coordinate risk independently certified')
    return dict(row, complete=desc)


def _engineering(desc, roles, references, proof):
    seal = proof.receipt(desc)
    data = c.bound(seal, reg.path(desc).with_name('engineering-results.json'), 'HOA1 exact F1 engineering results')
    c.require(seal['experiment'] == reg.EXPERIMENT and seal['phase'] == 'F1'
              and seal['full_authorized'] is False and data['passed'] and len(data['training']) == 4
              and all(data['audit'][k] == 0 for k in ('H', 'source_query', 'query_pre', 'target_U')),
              'compatible F1 endpoints and closed read permissions')
    sources = [name for name in seal['files'] if name.endswith('/source-complete.json')]
    c.require(len(sources) == 1, 'single accepted F1 code identity')
    source = proof.receipt(dict(path=sources[0], sha256=seal['files'][sources[0]]))
    path = Path(__file__).with_name('full_training.py')
    c.checked(path, source['live'][c.rel(path)], 'unchanged F1/F3 167 classifier training code')
    output = {}
    for saved in data['training']:
        rid, endpoint = saved['role_id'], saved['complete']
        c.require(rid in roles and rid not in output and reg.member(seal, reg.path(endpoint)) == endpoint,
                  'four certified F1 roles in current 360-role roster')
        row = _role(endpoint, roles[rid], references[rid], proof)
        c.require(row == saved and row['replay_controls']
                  and row['generator']['fits'] == 2, 'exact qualified F1 result reuse')
        output[rid] = row
    c.require(len({_c12_key(references[rid]) for rid in output}) == 4, 'four F1 C12 generator pairs')
    return output


def _resume_sessions(attempt, authority, roles, references, pairs, rows, proof):
    directory = attempt / 'training-sessions'
    c.ensure_directory(directory)
    for session in sorted(c.fs(directory).iterdir()):
        c.guard()
        if not session.is_dir():
            continue
        session = directory / session.name
        c.require(re.fullmatch(r'[0-9a-f]{32}', session.name), 'canonical F3 process-session path')
        start = session / 'start.json'
        if not c.fs(start).exists():
            c.require(not c.fs(session/'roles').exists() and not c.fs(session/'generators').exists(),
                      'no restart endpoint can predate its F3 authority')
            continue
        expected = dict(passed=True, session=session.name, authority=authority, prohibited_reads=False)
        c.require(c.read(start) == expected, 'same authenticated F3 source and contract on restart')
        # A complete generator pair may exist even if its first role was interrupted.
        generator_dir = session / 'generators'
        if c.fs(generator_dir).exists():
            for child in sorted(c.fs(generator_dir).iterdir()):
                key = child.name
                c.require(key in pairs, 'no unrelated C12 cache in a resumable session')
                marker = generator_dir / key / 'complete.json'
                if c.fs(marker).exists():
                    desc = c.descriptor(marker)
                    c.require(pairs[key][1] is None or pairs[key][1] == desc,
                              'one sealed generator pair per exact full-C key')
                    pairs[key] = pairs[key][0], desc
        for role in roles.values():
            marker = session / 'roles' / c.digest(role['id'])[:20] / 'complete.json'
            if c.fs(marker).exists():
                rid = role['id']
                c.require(rid not in rows, 'one accepted producer per complete role')
                rows[rid] = _role(c.descriptor(marker), role, references[rid], proof)
    return directory


def _bridge(attempt, row, authority, f1=None):
    rid = row['role_id']
    home = attempt/'roles'/c.digest(rid)[:20]
    producer = reg.path(row['complete'])
    endpoints = [reg.path(row['endpoints'][arm]['complete']) for arm in reg.NEW_ARMS]
    binding = _readback(home/'bridge.json', dict(passed=True, role_id=rid, producer=row['complete'],
                        authority=authority, engineering=f1, new_endpoints=[c.descriptor(p) for p in endpoints]))
    return _seal(home/'complete.json', [reg.path(binding), producer, reg.path(authority), *endpoints],
                 experiment=reg.EXPERIMENT, role_id=rid, z167_only=True, query_reads=0,
                 new_heads=2, reference_count=3, reused_F1=f1 is not None)


def _finish(attempt, rows, pairs, authority, engineering, f1_roles):
    entries, role_seals = [], []
    for rid, row in rows.items():
        c.guard()
        new_seal = _bridge(attempt, row, authority, engineering if rid in f1_roles else None)
        role_seals.append(reg.path(new_seal))
        for arm in ARMS:
            old = row['endpoints'][arm]
            role_complete = old['role_complete'] if arm in reg.REFERENCE_ARMS else new_seal
            entries.append(dict(role_id=rid, arm=arm, model=old['model'], complete=old['complete'],
                                role_complete=role_complete))
    c.require(len(entries) == ROLES*len(ARMS) and len(pairs) == C12_SCOPES and
              all(desc for _, desc in pairs.values()), 'complete five-arm matrix and all 120 C12 pairs')
    registry = _readback(attempt/'model-registry.json', dict(passed=True, experiment=reg.EXPERIMENT,
                         roles=ROLES, logical_endpoints=len(entries), entries=entries, authority=authority,
                         C12_pairs={key: desc for key, (_, desc) in pairs.items()}))
    models = _seal(attempt/'models-complete.json',
                   [reg.path(registry), reg.path(authority), reg.path(engineering), *role_seals],
                   experiment=reg.EXPERIMENT, phase='F3', roles=ROLES, logical_endpoints=len(entries),
                   source_query_reads=0, query_label_reads=0)
    c.verify_receipt(reg.path(models))
    return registry, models


def run(state, reader, runtime_math, attempt, references, roles, *, engineering,
        scientific_identity, progress=None, workers=4):
    """Create or resume the fixed full role matrix without reading any query or H."""
    from .full_training import train_role

    start = time.perf_counter()
    attempt = Path(attempt)
    c.require(attempt.is_relative_to(c.OUT) and re.fullmatch(r'[0-9a-f]{64}', scientific_identity)
              and workers == 4, 'new namespace, exact scientific identity and frozen four-slot scheduler')
    refs = references['references']
    role_map = {role['id']: role for role in roles}
    expected = {role['id']: role for role in state['ptv_inventory']['roles']}
    c.require(role_map == expected and len(roles) == len(role_map) == ROLES and set(refs) == set(role_map),
              'complete and original 360-role registry before F3')
    authority = _readback(attempt/'training-contract.json', dict(passed=True, experiment=reg.EXPERIMENT,
                          scientific_identity=scientific_identity, roles_digest=c.digest(roles),
                          references_digest=c.digest(refs), engineering=engineering, arms=list(ARMS),
                          query_and_H_allowed=False, workers=workers))
    proof = reg.Reader()
    f1 = _engineering(engineering, role_map, refs, proof)
    pairs = {_c12_key(refs[rid]): (_scope(role), None) for rid, role in role_map.items()}
    c.require(len(pairs) == C12_SCOPES
              and all(pairs[_c12_key(refs[rid])][0] == _scope(role) for rid, role in role_map.items()),
              'exact one full-C numeric generator identity per trained C12 scope')
    for rid, row in f1.items():
        pairs[_c12_key(refs[rid])] = _scope(role_map[rid]), row['generator']['pair']
    rows = dict(f1)
    sessions = _resume_sessions(attempt, authority, role_map, refs, pairs, rows, proof)
    resumed_roles = len(rows)-len(f1)
    cache = {}
    for key, (scope, desc) in pairs.items():
        if desc is not None:
            cache[key] = _restore(_pair(desc, key, scope, proof), desc)
    for rid, row in rows.items():
        c.require(row['generator']['pair'] == pairs[_c12_key(refs[rid])][1],
                  'all resumed roles use their same exact sealed generator pair')

    session = sessions/c.SESSION
    c.fs(session).mkdir(exist_ok=False)
    _readback(session/'start.json', dict(passed=True, session=c.SESSION, authority=authority, prohibited_reads=False))
    wall_start, fitted_roles, fitted_C12 = time.perf_counter(), 0, 0
    pool = runtime_math.scheduler.BoundedPool(workers, guard=c.guard)
    phases = Counter()

    def emit():
        if progress:
            progress(roles_completed=len(rows), total_roles=ROLES, C12_scopes_completed=len(cache),
                     total_C12_scopes=C12_SCOPES, new_heads_in_session=2*fitted_roles,
                     new_C12_fits_in_session=2*fitted_C12, elapsed_training_seconds=time.perf_counter()-wall_start)

    try:
        emit()
        for rid, role in role_map.items():
            c.guard()
            if rid in rows:
                continue
            home = session/'roles'/c.digest(rid)[:20]
            result = train_role(role, state['ptv_inventory'], reader, runtime_math, cache, home, refs[rid],
                                pool=pool, guard=c.guard)
            row = _role(result['complete'], role, refs[rid], proof)
            c.require(row == result, 'immediate durable role readback')
            key = row['generator']['cache_key']
            scope, earlier = pairs[key]
            pair = row['generator']['pair']
            if earlier is None:
                _pair(pair, key, scope, proof)
                pairs[key] = scope, pair
                fitted_C12 += 1
            else:
                c.require(pair == earlier, 'no refit of previously accepted C12 pair')
            rows[rid] = row
            phases.update(row['phase_seconds'])
            fitted_roles += 1
            emit()
    finally:
        scheduler = pool.close()

    c.require(set(rows) == set(role_map) and len(cache) == C12_SCOPES, 'all role and C12 coverage before model seal')
    # Canonical role order makes interrupted and uninterrupted global registries identical.
    rows = {rid: rows[rid] for rid in role_map}
    registry, models = _finish(attempt, rows, pairs, authority, engineering, set(f1))
    completed_phases = Counter()
    for rid, row in rows.items():
        if rid not in f1:
            completed_phases.update(row['phase_seconds'])
    result = dict(passed=True, registry=registry, models_complete=models, roles=ROLES, fits=2*(ROLES-len(f1)),
                  reference_heads=3*ROLES, reused_f1_heads=2*len(f1), resumed_heads=2*resumed_roles,
                  logical_endpoints=ROLES*len(ARMS), C12_scopes=C12_SCOPES,
                  new_C12_fits=2*(C12_SCOPES-len(f1)), new_heads_in_session=2*fitted_roles,
                  new_C12_fits_in_session=2*fitted_C12, phase_seconds=dict(completed_phases),
                  phase_seconds_this_session=dict(phases),
                  training_wall_seconds=time.perf_counter()-start, scheduler=scheduler, source_query_reads=0)
    session_result = _readback(session/'summary.json', result)
    # A prior accepted summary stays immutable if a later stage needs to re-enter F3.
    summary = attempt/'training-summary.json'
    if not c.fs(summary).exists():
        c.immutable(summary, result)
    saved = c.read(summary)
    c.require(all(saved[k] == result[k] for k in ('registry', 'models_complete', 'roles', 'logical_endpoints',
                                                  'fits', 'reused_f1_heads', 'new_C12_fits')),
              'same complete immutable F3 training summary on restart')
    return dict(saved, summary=c.descriptor(summary), session_summary=session_result)
