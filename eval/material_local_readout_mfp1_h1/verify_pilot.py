"""H1 P0--P2 independent JSON/opaque-SHA closeout; stdlib only.

No Torch/NumPy imports, tensor deserialization, H payload access, inference,
fitting, or rescoring.  Invoke in a fresh process after the worker seals logs.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from pathlib import Path, PurePosixPath

try:
    from . import common as c
except ImportError:
    import common as c

ARMS = ('S', 'P0', 'PW', 'GW')
SEEDS = (2026110101, 2026110102, 2026110103)


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1-H1 independent pilot verification: '+str(message))


def canonical(name):
    require(isinstance(name, str) and name and '\\' not in name and ':' not in name,
            'canonical workspace-relative evidence path')
    p = PurePosixPath(name)
    require(not p.is_absolute() and str(p) == name and all(s not in ('', '.', '..') for s in name.split('/')),
            'no evidence path alias or traversal')
    return name


def read(name):
    return json.loads(c.fs(c.ROOT/canonical(name)).read_text(encoding='utf-8-sig'))


def sha(name):
    digest = hashlib.sha256()
    with c.fs(c.ROOT/canonical(name)).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            digest.update(block)
    return digest.hexdigest()


def checked(name, digest):
    require(isinstance(digest, str) and len(digest) == 64 and all(v in '0123456789abcdef' for v in digest),
            'explicit SHA256 for '+name)
    require(sha(name) == digest, 'independent opaque SHA conflict '+name)


def receipt(name):
    value = read(name)
    require(value.get('passed') is True and isinstance(value.get('files'), dict), 'positive closed receipt')
    for path, digest in value['files'].items():
        checked(path, digest)
    return value


def descriptor(parent, key, basename):
    d = parent.get(key)
    if d is not None:
        name = d['path'] if isinstance(d, dict) else d
    else:
        found = [n for n in parent['files'] if PurePosixPath(n).name == basename]
        require(len(found) == 1, 'one direct sealed descriptor '+key)
        name = found[0]
    canonical(name)
    require(name in parent['files'], 'descriptor directly bound by pilot receipt')
    if isinstance(d, dict):
        require(d['sha256'] == parent['files'][name], 'descriptor SHA matches parent')
    return name


def numeric(audit):
    require(audit.get('accepted') is True and audit.get('lambda_x') == .0025
            and audit.get('bias_regularized') is False, 'unchanged accepted original-coordinate risk')
    for key, maximum, inclusive in (('max_gradient', 1e-5, True),
                                     ('objective_replay_error', 1e-10, False),
                                     ('gradient_replay_error', 1e-10, False)):
        value = audit.get(key)
        require(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
                and value >= 0 and (value <= maximum if inclusive else value < maximum),
                'original numerical gate '+key)


def _zeros(value, alternatives, label):
    found = [value[k] for k in alternatives if k in value]
    require(len(found) > 0 and all(v == 0 for v in found), 'explicit zero '+label)


def _entry(entry, cfg, contract_sha, off):
    sid, arm = entry.get('scope_id'), entry.get('arm')
    require(sid in cfg['pilot_ids'] and arm in ARMS and entry.get('accepted') is True,
            'accepted fixed outer pilot scope/risk')
    require(cfg['scope_registry'][sid]['level'] == 'outer', 'source model is not an outer endpoint')
    for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
        checked(entry[pk], entry[hk])
    meta = read(entry['metadata_path']); marker = receipt(entry['complete_path'])
    for key in ('scope_id', 'arm', 'seed', 'kappa', 'risk_fingerprint', 'material_risk_fingerprint', 'sha256'):
        require(meta.get(key) == entry.get(key), 'direct model sidecar identity '+key)
    require(meta.get('accepted') is True and meta.get('contract_sha256') == contract_sha
            and meta.get('tau') == 0 and meta.get('lambda_x') == .0025
            and meta.get('bias_regularized') is False, 'same H1 contract and scientific objective')
    require(marker.get('contract_sha256') == contract_sha and marker.get('scope_id') == sid
            and marker.get('risk_fingerprint') == entry['risk_fingerprint'], 'endpoint direct immutable complete')
    for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
        require(marker['files'].get(entry[pk]) == entry[hk], 'parameter/sidecar directly sealed')
    numeric(entry['risk_audit'])
    require(meta.get('risk_audit') == entry['risk_audit'], 'sidecar original risk audit matches registry')
    require(isinstance(entry.get('expected_objective'), (float, int))
            and abs(entry['expected_objective']-entry['risk_audit']['objective']) < 1e-10,
            'original expected objective replay')
    coordinates = entry['coordinate_descriptor']
    require(coordinates == meta.get('coordinate_descriptor'), 'model frozen-coordinate descriptor')
    for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
        checked(coordinates[pk], coordinates[hk])
    coordmeta = read(coordinates['metadata_path'])
    require(coordmeta.get('passed') is True and coordmeta.get('scope_id') == sid
            and coordmeta.get('sha256') == coordinates['sha256']
            and coordmeta.get('contract_sha256') == contract_sha, 'same outer preprocessing without H refit')
    require(meta.get('new_fit') == entry.get('new_fit') and meta.get('reused') == entry.get('reused'),
            'physical fit/reuse provenance retained')
    material = entry['material_risk_fingerprint']
    if off:
        require(entry['seed'] == entry['kappa'] == 0 and meta.get('readout') == 'OFF'
                and meta.get('eta') == 0 and entry['risk_fingerprint'] == material
                and entry['risk_audit'].get('local_dimensions') == 0,
                'exact OFF interface, no residual V or positive effective local penalty')
        candidate = cfg['model_candidates'][sid][arm]
        if entry['reused']:
            require(not entry['new_fit'] and isinstance(candidate, dict)
                    and candidate['path'] == entry['path'] and candidate['sha256'] == entry['sha256'],
                    'exact authenticated original OFF parameter')
        else:
            require(entry['new_fit'] is True and arm == 'GW' and candidate is None,
                    'only registered Group hard-LR gap is newly fit')
        return dict(key=(sid, arm), numeric=entry['risk_audit'], material=material,
                    entry=entry, rank=0, new_fit=entry['new_fit'])
    scope = cfg['scope_registry'][sid]
    group = str(scope['outer'])+'/'+scope['target']
    require(entry['seed'] in SEEDS and entry['kappa'] == cfg['local_choices'][group][arm]
            and entry['kappa'] in (1, 10, 100), 'frozen exact nonOFF kappa and registered seed')
    basis = entry['basis_descriptor']
    require(basis == meta.get('basis_descriptor'), 'same basis descriptor in full sidecar')
    for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
        checked(basis[pk], basis[hk])
        require(marker['files'].get(basis[pk]) == basis[hk], 'basis directly sealed by endpoint')
    bm = read(basis['metadata_path'])
    require(bm.get('passed') is True and bm.get('scope_id') == sid and bm.get('seed') == entry['seed']
            and bm.get('reference_rows') == 352 and bm.get('sha256') == basis['sha256']
            and bm.get('contract_sha256') == contract_sha and 0 <= bm.get('rank', -1) <= 36,
            'same outer352-reference basis, finite rank and bytes')
    eta = .0025*entry['kappa']
    require(meta.get('lambda_local') == eta, 'original local coefficient units')
    definition = dict(original_hard_risk=material, basis_sha256=basis['sha256'], eta=eta,
                      objective='MFP1-CE-original-W-L2-local-V-L2-v1', zero_initialization=True)
    exact = hashlib.sha256((json.dumps(definition, ensure_ascii=False, sort_keys=True,
                                      indent=2, allow_nan=False)+'\n').encode()).hexdigest()
    require(exact == entry['risk_fingerprint'], 'independent material/basis/local-L2 objective fingerprint')
    if bm['rank'] == 0:
        require(not entry['new_fit'] and meta.get('zero_rank_alias') is True, 'zero-rank exact OFF algebraic alias')
    return dict(key=(sid, arm, entry['seed']), numeric=entry['risk_audit'], material=material,
                entry=entry, rank=bm['rank'], basis=(basis['path'], basis['sha256']), new_fit=entry['new_fit'])


def verify(complete=None):
    complete = complete or c.OUT/'P0-P2-complete.json'
    name = c.rel(complete) if Path(complete).is_absolute() else canonical(str(complete))
    final = receipt(name)
    invname = descriptor(final, 'inventory_path', 'inventory.json')
    contract_name = descriptor(final, 'contract_path', 'contract.json')
    cfg, contract = read(invname), read(contract_name)
    contract_sha = final['files'][contract_name]
    require(len(cfg.get('scope_registry', {})) == 60 and len(cfg.get('pilot_ids', [])) == 4,
            '60 registered outer roles and fixed four pilot roles')
    require(contract.get('authorized_stages') == ['P0', 'P1', 'P2']
            and contract.get('full_round_authorized') is False
            and cfg.get('full_authorized') is False and cfg.get('full_experiment_authorized') is False,
            'only independent pilot is authorized')
    for key in ('actual_H_allowed', 'H_label_allowed', 'actual_H_pre_allowed',
                'source_query_allowed', 'source_query_pre_allowed', 'target_U_training_numeric_allowed'):
        require(cfg.get(key) is False, 'closed training inventory denies '+key)
    for sid in cfg['pilot_ids']:
        scope = cfg['scope_registry'][sid]
        require(scope['outer'] == 0 and scope['group'] == 'G0' and scope['level'] == 'outer', 'fixed f0/G0 pilot')
    local_name = descriptor(final, 'local_registry_path', 'local-registry.json')
    off_name = descriptor(final, 'off_registry_path', 'off-registry.json')
    locals_, offs = read(local_name)['endpoints'], read(off_name)['endpoints']
    require(len(locals_) == 39 and len(offs) == 16, '39 LOCAL and16 OFF scientific endpoint definitions')
    local = [_entry(e, cfg, contract_sha, False) for e in locals_]
    off = [_entry(e, cfg, contract_sha, True) for e in offs]
    lm, om = {e['key']: e for e in local}, {e['key']: e for e in off}
    require(len(lm) == 39 and len(om) == 16, 'no duplicate logical scientific endpoint')
    expected = set()
    for sid in cfg['pilot_ids']:
        scope = cfg['scope_registry'][sid]; group = str(scope['outer'])+'/'+scope['target']
        for arm in ARMS:
            if cfg['local_choices'][group][arm] != 0:
                expected.update((sid, arm, seed) for seed in SEEDS)
    require(set(lm) == expected and set(om) == {(s, a) for s in cfg['pilot_ids'] for a in ARMS},
            'complete exact frozen 39/16 pilot matrix')
    for item in local:
        require(item['material'] == om[item['key'][:2]]['material'], 'LOCAL and OFF same original material risk')
    basis_keys = {(e['key'][0], e['key'][2], e['basis']) for e in local}
    require(len(basis_keys) == 12, 'four roles times three common bases')
    require(sum(e['new_fit'] for e in off) == 3 and sum(e['entry']['reused'] for e in off) == 13,
            'registered three new GW-LR plus thirteen exact OFF reuses')
    aliases_name = descriptor(final, 'alias_registry_path', 'alias-registry.json')
    aliases = read(aliases_name)
    require(aliases.get('passed') is True and aliases.get('physical_LOCAL') == 39
            and aliases.get('physical_OFF') == 16 and len(aliases.get('endpoints', [])) == 96,
            '96 logical seed/endpoints refer to the55 scientific definitions')
    seen = set()
    for alias in aliases['endpoints']:
        sid, risk, label, seed = alias['scope_id'], alias['risk'], alias['arm_label'], alias['seed']
        key = (sid, label, seed); require(key not in seen and sid in cfg['pilot_ids'] and risk in ARMS
                                      and seed in SEEDS and label in (risk+'-LR', risk+'-LOCAL'), 'exact logical alias identity')
        seen.add(key); scope = cfg['scope_registry'][sid]; group = str(scope['outer'])+'/'+scope['target']
        selected = cfg['local_choices'][group][risk]
        expected_entry = om[sid, risk]['entry'] if label.endswith('-LR') or selected == 0 else lm[sid, risk, seed]['entry']
        for ak, ek in (('physical_path', 'path'), ('physical_sha256', 'sha256'),
                       ('physical_metadata_path', 'metadata_path'), ('physical_metadata_sha256', 'metadata_sha256'),
                       ('physical_complete_path', 'complete_path')):
            require(alias[ak] == expected_entry[ek], 'logical alias directly maps to correct frozen physical endpoint')
        require(alias['kappa'] == (0 if label.endswith('-LR') else selected), 'frozen selected/OFF alias kappa')
    require(seen == {(s, a+'-'+r, seed) for s in cfg['pilot_ids'] for a in ARMS
                     for r in ('LR', 'LOCAL') for seed in SEEDS}, 'all96 logical model aliases')
    replay_name = descriptor(final, 'replay_path', 'replay.json')
    replay = read(replay_name)
    require(replay.get('passed') is True and replay.get('replay_count') == 4 and len(replay.get('rows', [])) == 4,
            'four extra serial numerical replays')
    replay_arms = set()
    for row in replay['rows']:
        require(row.get('passed') is True and row['arm'] in ARMS and row['arm'] not in replay_arms
                and row['seed'] == SEEDS[0] and row['kappa'] == 1
                and cfg['scope_registry'][row['scope_id']]['target'] == 'trojan', 'fixed Trojan seed01 four-risk k1 replays')
        replay_arms.add(row['arm']); numeric(row['risk_audit'])
        require(0 <= row['objective_error'] < 1e-10 and 0 <= row['logit_error'] < 1e-8
                and 0 <= row['probability_error'] < 1e-10 and row.get('new_scientific_endpoint') is False,
                'unchanged strict serial/parallel numerical agreement')
    permission_name = descriptor(final, 'permissions_path', 'permissions.json')
    permissions = read(permission_name)
    require(permissions.get('passed') is True, 'positive closed pilot permission report')
    _zeros(permissions, ('H_reads', 'H_payload_reads', 'actual_H_reads'), 'actual H payload reads')
    _zeros(permissions, ('query_pre_reads',), 'query-pre reads')
    _zeros(permissions, ('target_U_training_numeric_reads',), 'target U training reads')
    events = permissions.get('numeric_events')
    require(isinstance(events, list) and len(events) > 0, 'typed training/parameter audit events')
    for event in events:
        require(event.get('scope_id') in cfg['pilot_ids'], 'every numerical open is a fixed pilot role')
        _zeros(event, ('H_reads', 'H_payload_reads', 'actual_H_reads'), 'typed actual H payload reads')
        require(event.get('data_scope') not in ('H-post', 'H-label', 'source-query-post', 'source-query-label'),
                'no evaluation payload is opened')
    budget_name = descriptor(final, 'budget_path', 'budget-snapshot.json')
    budget = read(budget_name); activity = budget.get('activity_seconds')
    require(isinstance(activity, (int, float)) and math.isfinite(activity) and 0 <= activity <= 3600
            and budget.get('hard_seconds') == 3600, 'fresh cumulative one-hour pilot budget')
    return dict(passed=True, verification='independent-stdlib-JSON-opaque-SHA', parent=name,
        pilot_roles=4, LOCAL_scientific_definitions=39, OFF_scientific_definitions=16,
        LOCAL_new_fits=sum(e['new_fit'] for e in local), GW_LR_new_fits=3, OFF_exact_reuses=13,
        basis_count=12, logical_seed_endpoints=96, extra_serial_replays=4,
        max_original_gradient=max(e['numeric']['max_gradient'] for e in local+off),
        max_objective_replay=max(e['numeric']['objective_replay_error'] for e in local+off),
        max_gradient_replay=max(e['numeric']['gradient_replay_error'] for e in local+off),
        activity_seconds=activity, hard_seconds=3600, full_round_authorized=False,
        actual_H_payload_reads=0, tensor_deserializations=0, new_fits=0, inference=0, rescoring=0)


if __name__ == '__main__':
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
