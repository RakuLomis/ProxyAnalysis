"""Closed, metadata-only authority for reusing the accepted MFP1 pilot.

No Torch import, tensor decoding, query access, or controller loading.  Opaque
model/basis bytes are SHA-checked only after the pilot's closed JSON ancestry
has authenticated them.  The full controller must still replay loaded tensors
against its independently reconstructed legal training risk.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path, PurePosixPath

try:
    from . import common as c
except ImportError:
    import common as c

PILOT = 'outputs/material-local-readout-mfp1/run-03'
VERIFIED = PILOT + '/verified-closeout-complete.json'
VERIFIED_SHA256 = '9c9134590a9c681259bf94d0095e1a942277f540c7c266a374fe28c82993e4f4'
EXECUTION_ID = '99be8e5365f5ccc547bce6076fd2e7af9ba7cbf84da42f0a0d68dd56cae0f8fd'
EXECUTION = PILOT + '/source-snapshots/' + EXECUTION_ID + '/execution.json'
MATH = ('local_basis.py', 'post_context.py', 'convex_head.py', 'risk_adapter.py')
ARMS = ('S', 'P0', 'PW', 'GW')
SEEDS = (2026110101, 2026110102, 2026110103)
KAPPAS = (1, 10, 100)
_CACHE = None


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1 full reuse: ' + str(message))


def canonical(name):
    require(isinstance(name, str) and name and '\\' not in name and ':' not in name,
            'canonical workspace-relative evidence path')
    p = PurePosixPath(name)
    require(not p.is_absolute() and str(p) == name
            and all(v not in ('', '.', '..') for v in name.split('/')), 'path alias/traversal rejected')
    return name


def json_read(name):
    return json.loads(c.fs(c.ROOT / canonical(name)).read_text(encoding='utf-8-sig'))


def sha(name, guard=None):
    digest = hashlib.sha256()
    with c.fs(c.ROOT / canonical(name)).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            if guard is not None:
                guard()
            digest.update(block)
    return digest.hexdigest()


def checked(name, digest, guard=None):
    require(isinstance(digest, str) and len(digest) == 64
            and all(v in '0123456789abcdef' for v in digest), 'explicit canonical SHA256')
    require(sha(name, guard) == digest, 'direct SHA conflict ' + name)
    return name


def receipt(name, digest=None, guard=None):
    """Read back directly sealed files without recursively decoding anything."""
    canonical(name)
    if digest is not None:
        checked(name, digest, guard)
    value = json_read(name)
    require(value.get('passed') is True and isinstance(value.get('files'), dict), 'positive closed receipt ' + name)
    for member, member_sha in value['files'].items():
        checked(member, member_sha, guard)
    return value


def _direct(parent, name, guard=None):
    require(name in parent['files'], 'direct closed receipt membership ' + name)
    checked(name, parent['files'][name], guard)
    return json_read(name)


def _numeric(value):
    require(value.get('accepted') is True, 'accepted original-coordinate numerical audit')
    for key, bound, inclusive in (('max_gradient', 1e-5, True),
                                   ('objective_replay_error', 1e-10, False),
                                   ('gradient_replay_error', 1e-10, False)):
        v = value.get(key)
        require(isinstance(v, (float, int)) and not isinstance(v, bool)
                and math.isfinite(v) and v >= 0 and (v <= bound if inclusive else v < bound),
                'unchanged numerical qualification ' + key)
    require(value.get('lambda_x') == .0025 and value.get('bias_regularized') is False,
            'unchanged W regularization and bias policy')


def _check_cfg(cfg, data):
    require(isinstance(cfg, dict) and len(cfg.get('source_tasks', cfg.get('scopes', []))) == 120,
            'full controller uses the exact 120 source scopes')
    registry = cfg.get('scope_registry')
    require(isinstance(registry, dict) and len(registry) == 120, 'closed source registry')
    for sid in data['pilot_ids']:
        require(registry.get(sid) == data['scope_registry'][sid], 'pilot scope unchanged in full controller ' + sid)
    require(cfg.get('M') == 8 and cfg.get('t') == 4. and cfg.get('lambda_x') == .0025
            and cfg.get('bias_regularized') is False, 'same scientific M/t/regularization')
    for name, digest in data['old_fixed'].items():
        require(cfg.get('fixed', {}).get(name) == digest, 'inherited fixed source authority changed ' + name)


def _certify(guard=None):
    verified = receipt(VERIFIED, VERIFIED_SHA256, guard)
    require(verified.get('scientific_candidates') == 72 and verified.get('new_training_in_closeout') == 0
            and verified.get('source_query_reads') == 0 and verified.get('H_reads') == 0,
            'accepted bounded pilot closeout')
    activity = verified.get('activity_seconds')
    require(isinstance(activity, (int, float)) and 2252. <= activity <= 2253., 'known cumulative pilot handoff')
    complete_name = PILOT + '/P0-P2-complete.json'
    complete = _direct(verified, complete_name, guard)
    require(complete.get('passed') is True and complete.get('full_authorized') is False,
            'pilot did not claim full authorization')
    for name, digest in complete['files'].items():
        checked(name, digest, guard)
    audit = _direct(verified, PILOT + '/independent-closeout.json', guard)
    require(audit.get('passed') is True and audit.get('scientific_candidates') == 72
            and audit.get('reference_endpoints') == 16 and audit.get('unique_basis_files') == 6
            and audit.get('tensor_decodes') == 0 and audit.get('model_fits') == 0,
            'independently accepted 72/16/6 pilot closure')
    inventory = _direct(complete, complete['inventory_path'], guard)
    contract = _direct(complete, complete['contract_path'], guard)
    execution = _direct(complete, EXECUTION, guard)
    require(contract.get('source_sha256') == EXECUTION_ID and execution.get('source_sha256') == EXECUTION_ID
            and contract.get('plan_sha256') == execution.get('plan_sha256'), 'same frozen science source identity')
    require(sha(c.rel(c.PLAN), guard) == contract['plan_sha256'], 'scientific plan unchanged')
    math_sha = {}
    for filename in MATH:
        digest = execution['files'][filename]
        checked(PILOT + '/source-snapshots/' + EXECUTION_ID + '/' + filename, digest, guard)
        checked('eval/material_local_readout_mfp1/' + filename, digest, guard)
        math_sha[filename] = digest
    pilot_ids = inventory.get('pilot_ids')
    require(isinstance(pilot_ids, list) and len(pilot_ids) == len(set(pilot_ids)) == 4,
            'four registered pilot scopes')
    candidates = _direct(complete, complete['registry_path'], guard)['endpoints']
    references = _direct(complete, complete['reference_registry_path'], guard)['references']
    require(len(candidates) == 72 and len(references) == 16, 'closed candidate/reference registry counts')
    candidate_map, basis_map, ref_map = {}, {}, {}
    for ref in references:
        key = (ref['scope_id'], ref['arm'])
        require(key[0] in pilot_ids and key[1] in ARMS and key not in ref_map, 'unique exact pilot OFF')
        ref_receipt = _direct(complete, ref['replay_path'], guard)
        require(ref_receipt.get('passed') is True and ref_receipt.get('accepted') is True,
                'accepted source OFF replay certificate')
        checked(ref['replay_path'], ref['replay_sha256'], guard)
        for k in ('scope_id', 'arm', 'risk_fingerprint', 'path', 'sha256', 'metadata_path', 'metadata_sha256'):
            require(ref_receipt[k] == ref[k], 'OFF direct identity ' + k)
        _numeric(ref['risk_audit'])
        require(abs(ref['risk_audit']['objective'] - ref['expected_objective']) < 1e-10,
                'OFF original risk/objective unchanged')
        for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
            require(inventory['fixed'].get(ref[pk]) == ref[hk], 'OFF inherited source-only authority')
            checked(ref[pk], ref[hk], guard)
        ref_map[key] = deepcopy(ref)
    for entry in candidates:
        key = (entry['scope_id'], entry['arm'], entry['seed'], entry['kappa'])
        require(key[0] in pilot_ids and key[1] in ARMS and key[2] in SEEDS and key[3] in KAPPAS
                and key not in candidate_map and entry.get('accepted') is True,
                'unique fixed accepted pilot candidate')
        marker = receipt(entry['complete_path'], guard=guard)
        require(marker['scope_id'] == key[0] and marker['risk_fingerprint'] == entry['risk_fingerprint'],
                'candidate original scope and risk certificate')
        for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256'),
                       ('basis_path', 'basis_sha256'), ('basis_metadata_path', 'basis_metadata_sha256')):
            require(marker['files'].get(entry[pk]) == entry[hk], 'direct candidate artifact membership ' + pk)
            checked(entry[pk], entry[hk], guard)
        meta = json_read(entry['metadata_path'])
        bmeta = json_read(entry['basis_metadata_path'])
        for k in ('scope_id', 'arm', 'seed', 'kappa', 'risk_fingerprint', 'sha256'):
            require(meta[k] == entry[k], 'candidate sidecar identity ' + k)
        require(meta.get('source_sha256') == EXECUTION_ID and meta.get('tau') == 0.
                and meta.get('lambda_x') == .0025 and meta.get('bias_regularized') is False,
                'same frozen model and training objective')
        material = entry['material_risk_fingerprint']
        require(meta['original_risk_fingerprint'] == material
                and ref_map[key[:2]]['risk_fingerprint'] == material,
                'candidate and OFF exact same hard-risk material')
        _numeric(entry['risk_audit'])
        require(bmeta.get('passed') is True and bmeta['scope_id'] == key[0]
                and bmeta['seed'] == key[2] and bmeta['sha256'] == entry['basis_sha256']
                and bmeta['source_sha256'] == EXECUTION_ID and 0 <= bmeta['rank'] <= 36,
                'source-only basis direct bytes and rank')
        bkey = (key[0], key[2])
        bentry = {k: entry[k] for k in ('basis_path', 'basis_sha256', 'basis_metadata_path', 'basis_metadata_sha256')}
        bentry.update(scope_id=key[0], seed=key[2], rank=bmeta['rank'],
                      pilot_verified_receipt=VERIFIED, pilot_verified_sha256=VERIFIED_SHA256)
        if bkey in basis_map:
            require(basis_map[bkey] == bentry, 'one common frozen basis per scope/seed')
        basis_map[bkey] = bentry
        candidate_map[key] = deepcopy(entry)
    require(len(basis_map) == 6 and len(candidate_map) == 72 and len(ref_map) == 16,
            'final exact accepted pilot inventory 72/16/6')
    expected = {(sid, arm, SEEDS[0], k) for sid in pilot_ids for arm in ARMS for k in KAPPAS}
    ss = [sid for sid in pilot_ids if '/shadowsocks/' in sid]
    require(len(ss) == 1, 'one fixed SS extra-seed role')
    expected |= {(ss[0], arm, seed, k) for arm in ARMS for seed in SEEDS[1:] for k in KAPPAS}
    require(set(candidate_map) == expected, 'fixed pilot 48+24 matrix')
    proof = dict(passed=True, pilot_verified_receipt=VERIFIED, pilot_verified_sha256=VERIFIED_SHA256,
                 execution_id=EXECUTION_ID, mathematical_source_sha256=math_sha,
                 pilot_scientific_candidates=72, pilot_OFF_references=16, pilot_basis_count=6,
                 inherited_activity_seconds=activity, opaque_SHA_only=True, tensor_decodes=0,
                 new_training=0, source_query_reads=0, H_reads=0,
                 loaded_tensor_numerical_replay_still_required=True,
                 old_stops_and_audit_gaps_preserved=True)
    return dict(proof=proof, candidates=candidate_map, basis=basis_map, references=ref_map,
                pilot_ids=pilot_ids, scope_registry=inventory['scope_registry'], old_fixed=inventory['fixed'])


def _data(cfg, guard=None):
    global _CACHE
    if _CACHE is None:
        _CACHE = _certify(guard)
    _check_cfg(cfg, _CACHE)
    # Cache does not permit later editing of mathematical source authority.
    for filename, digest in _CACHE['proof']['mathematical_source_sha256'].items():
        checked('eval/material_local_readout_mfp1/' + filename, digest, guard)
    return _CACHE


def certify_pilot(cfg, guard=None):
    return deepcopy(_data(cfg, guard)['proof'])


def pilot_candidates(cfg, guard=None):
    return deepcopy(_data(cfg, guard)['candidates'])


def pilot_basis(cfg, guard=None):
    return deepcopy(_data(cfg, guard)['basis'])


def pilot_references(cfg, guard=None):
    return deepcopy(_data(cfg, guard)['references'])
