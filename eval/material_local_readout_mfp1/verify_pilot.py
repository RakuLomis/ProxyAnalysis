"""Independent P0--P2 receipt/SHA verifier; stdlib only, no tensor decoder.

This verifier never imports Torch, opens query data, or replays a fit.  Opaque
parameter/basis bytes are hashed only after their registered source-pilot
lineage has been checked.  Missing evidence is an error, never a default pass.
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
KAPPAS = (1, 10, 100)
OUT_PREFIX = c.rel(c.OUT).rstrip('/')+'/'


def _require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1 independent pilot verification: ' + str(message))


def _relative(path):
    value = str(path)
    _require('\\' not in value and ':' not in value, 'canonical relative evidence path')
    parsed = PurePosixPath(value)
    _require(not parsed.is_absolute() and str(parsed) == value
             and all(piece not in ('', '.', '..') for piece in value.split('/')),
             'evidence path has no traversal/aliases')
    return value


def _json(path):
    return json.loads(c.fs(c.ROOT / _relative(path)).read_text(encoding='utf-8-sig'))


def _sha(path):
    """Independent streaming SHA; bytes are never unpickled or decoded."""
    result = hashlib.sha256()
    with c.fs(c.ROOT / _relative(path)).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            c.guard()
            result.update(chunk)
    return result.hexdigest()


def _digest(value):
    return isinstance(value, str) and len(value) == 64 and all(ch in '0123456789abcdef' for ch in value)


def _check_sha(path, expected):
    _require(_digest(expected), 'explicit canonical SHA256 required for ' + str(path))
    actual = _sha(path)
    _require(actual == expected, 'independent SHA mismatch ' + str(path))
    return actual


def _pilot_path(name, scope_id=None):
    name = _relative(name)
    _require(name.startswith(OUT_PREFIX), 'new pilot artifact stays in its namespace')
    if scope_id is not None:
        _require('/' + scope_id + '/' in name, 'artifact retains registered source scope')
    low = name.lower()
    _require(not any(token in low for token in ('/outer/', '/h-pre/', '/h-post/', '/h-label/',
                                               '/target-u/', '/source-query/', '/query-pre/')),
             'forbidden descendant is not evidence')
    return name


def _numeric(audit):
    _require(isinstance(audit, dict) and audit.get('accepted') is True,
             'accepted original-coordinate numerical audit')
    def value(names):
        for name in names:
            if name in audit:
                result = audit[name]
                _require(isinstance(result, (int, float)) and not isinstance(result, bool)
                         and math.isfinite(float(result)), 'finite ' + name)
                return float(result)
        raise RuntimeError('MFP1 independent pilot verification: missing numeric field ' + '/'.join(names))
    grad = value(('max_gradient', 'gradient_max', 'original_gradient_max'))
    obj = value(('objective_replay_error', 'objective_error', 'objective_replay'))
    replay = value(('gradient_replay_error', 'gradient_error', 'gradient_replay'))
    _require(0. <= grad <= 1e-5 and 0. <= obj < 1e-10 and 0. <= replay < 1e-10,
             'unchanged original-coordinate numerical acceptance')
    if 'bias_regularized' in audit:
        _require(audit['bias_regularized'] is False, 'bias is not regularized')
    return dict(max_gradient=grad, objective_replay_error=obj, gradient_replay_error=replay)


def _closed_receipt(path, expected_members=None):
    """Validate spelling before common's opaque sealed-member readback."""
    path = _pilot_path(path)
    receipt = _json(path)
    _require(receipt.get('passed') is True and isinstance(receipt.get('files'), dict),
             'positive immutable receipt with direct files')
    for name, digest in receipt['files'].items():
        _relative(name)
        _require(_digest(digest), 'direct member SHA spelling')
    if expected_members:
        for name, digest in expected_members.items():
            _require(receipt['files'].get(name) == digest, 'receipt direct membership ' + name)
    c.verify_receipt(c.ROOT / path)
    return receipt


def _find_file(files, descriptor, basename, *, required=True):
    if descriptor is not None:
        name = descriptor['path'] if isinstance(descriptor, dict) else descriptor
        name = _relative(name)
        _require(name in files, 'evidence descriptor bound in final receipt ' + name)
        if isinstance(descriptor, dict) and 'sha256' in descriptor:
            _require(files[name] == descriptor['sha256'], 'descriptor matches final receipt hash')
        return name
    matches = [name for name in files if PurePosixPath(name).name == basename]
    if not matches and not required:
        return None
    _require(len(matches) == 1, 'one sealed evidence file ' + basename)
    return matches[0]


def _endpoint(entry, scope_ids, inventory):
    scope = entry.get('scope_id')
    _require(scope in scope_ids and entry.get('arm') in ARMS and entry.get('accepted') is True,
             'accepted registered pilot scope/arm')
    _require(entry.get('seed') in SEEDS and entry.get('kappa') in KAPPAS,
             'fixed seed and regularization library')
    model = _relative(entry['path'])
    side = _pilot_path(entry['metadata_path'], scope)
    _check_sha(model, entry['sha256'])
    _check_sha(side, entry['metadata_sha256'])
    metadata = _json(side)
    for key in ('scope_id', 'arm', 'seed', 'kappa', 'risk_fingerprint'):
        _require(metadata.get(key) == entry.get(key), 'model metadata identity ' + key)
    _require(metadata.get('sha256') == entry['sha256'], 'sidecar directly identifies model bytes')
    if not model.startswith(OUT_PREFIX):
        _require(metadata.get('exact_historical_alias') is True and entry.get('new_fit') is False
                 and inventory['fixed'].get(model) == entry['sha256'],
                 'historical parameter is an explicitly authorized exact OFF alias')
    else:
        _pilot_path(model, scope)
    _require(isinstance(entry.get('risk_fingerprint'), str) and entry['risk_fingerprint'],
             'nonempty exact-risk fingerprint')
    material_fp = entry.get('material_risk_fingerprint')
    _require(_digest(material_fp) and metadata.get('original_risk_fingerprint') == material_fp,
             'original material fingerprint bound separately from full local objective')
    audit = _numeric(entry['risk_audit'])
    _require(metadata.get('optimizer', metadata.get('risk_audit', {})).get('accepted') is True,
             'sidecar original fit accepted')
    members = {model: entry['sha256'], side: entry['metadata_sha256']}
    receipt = _closed_receipt(entry['complete_path'], members)
    if 'scope_id' in receipt:
        _require(receipt['scope_id'] == scope, 'endpoint complete source scope')

    basis = _pilot_path(entry['basis_path'], scope)
    _check_sha(basis, entry['basis_sha256'])
    basis_side = entry.get('basis_metadata_path', str(PurePosixPath(basis).with_suffix('.json')))
    basis_side = _pilot_path(basis_side, scope)
    if 'basis_metadata_sha256' in entry:
        _check_sha(basis_side, entry['basis_metadata_sha256'])
    else:
        _require(basis_side in receipt['files'], 'basis sidecar directly bound by endpoint receipt')
        _check_sha(basis_side, receipt['files'][basis_side])
    bmeta = _json(basis_side)
    _require(bmeta.get('sha256') == entry['basis_sha256'] and bmeta.get('scope_id') == scope
             and bmeta.get('seed') == entry['seed'], 'basis sidecar directly identifies source/seed/bytes')
    rank = bmeta.get('rank', bmeta.get('dimensions'))
    _require(isinstance(rank, int) and not isinstance(rank, bool) and 0 <= rank <= 36,
             'local feature rank within the registered 36 dimensions')
    _require(bmeta.get('passed', bmeta.get('accepted')) is True, 'positive basis sidecar')
    if not model.startswith(OUT_PREFIX):
        _require(rank == 0, 'historical OFF alias requires an algebraically empty local branch')
    eta = entry.get('eta')
    _require(eta == .0025 * entry['kappa'] and metadata.get('eta') == eta,
             'fixed local penalty and coefficient units')
    original = dict(original_hard_risk=material_fp, basis_sha256=entry['basis_sha256'], eta=float(eta),
                    objective='MFP1-CE-original-W-L2-local-V-L2-v1', zero_initialization=True)
    risk = hashlib.sha256((json.dumps(original, ensure_ascii=False, sort_keys=True,
                                     indent=2, allow_nan=False) + '\n').encode('utf-8')).hexdigest()
    _require(risk == entry['risk_fingerprint'], 'full material/basis/penalty objective fingerprint replay')
    return dict(key=(scope, entry['arm'], entry['seed'], entry['kappa']),
                new_fit=entry.get('new_fit') is True, rank=rank, numeric=audit,
                model=model, basis=basis, risk_fingerprint=entry['risk_fingerprint'],
                material_risk_fingerprint=material_fp)


def _references(references, scope_ids, inventory, files):
    _require(isinstance(references, list) and len(references) == 16,
             'four scopes by four exact OFF references')
    seen = set()
    for ref in references:
        key = (ref.get('scope_id'), ref.get('arm'))
        _require(key[0] in scope_ids and key[1] in ARMS and key not in seen,
                 'unique registered OFF scope and arm')
        seen.add(key)
        # References can retain old authenticated paths. Only opaque hashes and
        # their registered metadata are read, never their mixed parent trees.
        for path_key, hash_key in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
            _relative(ref[path_key])
            _require('/' + key[0] + '/' in ref[path_key], 'OFF retains exact source scope')
            _require(inventory['fixed'].get(ref[path_key]) == ref[hash_key],
                     'OFF exact parameter/metadata is inherited authenticated inventory')
            _check_sha(ref[path_key], ref[hash_key])
        meta = _json(ref['metadata_path'])
        _require(meta.get('sha256') == ref['sha256'], 'OFF sidecar parameter SHA')
        _require(_digest(ref.get('risk_fingerprint')), 'OFF exact reconstructed hard-risk fingerprint')
        if 'risk_fingerprint' in meta:
            _require(meta['risk_fingerprint'] == ref['risk_fingerprint'], 'historical exact-risk fingerprint')
        # A historical five-tensor training_fingerprint is not reinterpreted as
        # the new ordered hard-risk fingerprint.  The new immutable OFF replay
        # certificate binds it to the accepted old objective instead.
        replay_path = _pilot_path(ref['replay_path'], key[0])
        _require(files.get(replay_path) == ref['replay_sha256'], 'OFF replay is a final direct sealed member')
        _check_sha(replay_path, ref['replay_sha256'])
        replay = _json(replay_path)
        _require(replay.get('passed') is True and replay.get('accepted') is True,
                 'accepted immutable OFF replay')
        for name in ('scope_id', 'arm', 'path', 'sha256', 'metadata_path', 'metadata_sha256',
                     'risk_fingerprint', 'risk_audit', 'expected_objective'):
            _require(replay.get(name) == ref.get(name), 'OFF replay direct identity ' + name)
        expected = ref.get('expected_objective')
        _require(isinstance(expected, (int, float)) and math.isfinite(expected)
                 and abs(ref['risk_audit']['objective'] - expected) < 1e-10,
                 'OFF audit reproduces frozen original objective')
        _numeric(ref['risk_audit'])
        _require(ref.get('accepted', True) is True, 'OFF reference is accepted')
    return len(seen)


def _permission_evidence(value, scope_ids, files):
    _require(isinstance(value, dict) and value.get('passed') is True,
             'explicit closed source-only permission evidence')
    counts = {}
    for key in ('actual_H_reads', 'actual_H_pre_reads', 'query_pre_reads',
                'target_U_training_numeric_reads', 'source_query_reads'):
        _require(key in value and value[key] == 0, 'explicit zero forbidden/evaluation count ' + key)
        counts[key] = value[key]
    _require(value.get('full_authorized') is False, 'complete source experiment is not authorized')
    _require(set(value.get('pilot_ids', [])) == set(scope_ids), 'permission evidence closes all four pilot scopes')
    numeric = value.get('numeric_events')
    _require(isinstance(numeric, list) and len(numeric) > 0, 'typed numerical access events present')
    allowed = ('legal-training', 'model-parameters', 'own-accepted-model')
    for event in numeric:
        _require(event.get('scope_id') in scope_ids and event.get('data_scope') in allowed,
                 'only allowed pilot training or accepted source model payload was decoded')
        _require(event.get('query_reads') == 0 and event.get('H_reads') == 0,
                 'numerical event explicitly excludes evaluation')
    logs = [name for name in files if name.startswith(OUT_PREFIX + 'logs/') and name.endswith('.jsonl')]
    _require(len(logs) > 0, 'sealed typed access logs present')
    log_numeric = []
    for name in logs:
        with c.fs(c.ROOT / name).open('r', encoding='utf-8-sig') as stream:
            for line in stream:
                event = json.loads(line)
                if event.get('numerical') is True:
                    log_numeric.append(event)
                    _require(event.get('scope_id') in scope_ids and event.get('data_scope') in allowed,
                             'independent sealed log source-only numerical scope')
                    _require(event.get('query_reads') == 0 and event.get('H_reads') == 0,
                             'independent log excludes evaluation reads')
    _require(len(log_numeric) >= len(numeric), 'sealed log covers reported numerical access events')
    counts['typed_numeric_events'] = len(numeric)
    counts['sealed_log_numeric_events'] = len(log_numeric)
    counts['manual_pre_origin_audit_gap_preserved'] = value.get('pre_origin_manual_inspection_gap_disclosed') is True
    _require(counts['manual_pre_origin_audit_gap_preserved'], 'old audit coverage limit retained')
    return counts


def verify(parent=None):
    """Read final sealed JSON evidence and opaque hashes, without Torch."""
    parent = parent or c.OUT / 'P0-P2-complete.json'
    parent_name = c.rel(parent) if Path(parent).is_absolute() else _relative(str(parent))
    final = _closed_receipt(parent_name)
    files = final['files']
    registry_name = _find_file(files, final.get('registry_path'), 'P2-endpoint-registry.json')
    inventory_name = _find_file(files, final.get('inventory_path'), 'inventory.json')
    inventory = _json(inventory_name)
    scope_ids = inventory.get('pilot_ids', inventory.get('pilot_source_ids'))
    _require(isinstance(scope_ids, list) and len(scope_ids) == len(set(scope_ids)) == 4,
             'four unique closed pilot source scopes')
    _require(inventory.get('full_authorized') is False and inventory.get('expected_scopes') == 120
             and inventory.get('authorized_stages') == ['P0', 'P1', 'P2'],
             'source-only engineering authorization')
    _require(all(str(s).startswith('source/') for s in scope_ids), 'no outer scope in pilot')
    for key in ('actual_H_allowed', 'actual_H_pre_allowed', 'source_query_pre_allowed',
                'target_U_training_numeric_allowed', 'source_query_allowed', 'META_post_allowed',
                'META_label_allowed'):
        _require(inventory.get(key) is False, 'inventory capability remains denied ' + key)
    registry = _json(registry_name)
    entries = registry.get('endpoints')
    _require(isinstance(entries, list) and len(entries) == 72, 'exactly 72 unique scientific candidates')
    audits = [_endpoint(entry, scope_ids, inventory) for entry in entries]
    keys = [a['key'] for a in audits]
    _require(len(set(keys)) == 72, 'candidate scope/arm/seed/kappa keys unique')
    expected = {(sid, arm, SEEDS[0], kappa) for sid in scope_ids for arm in ARMS for kappa in KAPPAS}
    extra_scopes = {sid for sid, _, seed, _ in keys if seed != SEEDS[0]}
    _require(len(extra_scopes) == 1 and '/shadowsocks/' in next(iter(extra_scopes)),
             'only fixed SS role receives the other two gate seeds')
    ss = next(iter(extra_scopes))
    expected |= {(ss, arm, seed, kappa) for arm in ARMS for seed in SEEDS[1:] for kappa in KAPPAS}
    _require(set(keys) == expected, 'exact fixed 48+24 pilot matrix')
    _require(sum(a['new_fit'] for a in audits) <= 72, 'at most 72 new scientific fits')

    refs = registry.get('references')
    if refs is None:
        refname = _find_file(files, final.get('reference_registry_path'), 'P1-reference-registry.json')
        refs = _json(refname)['references']
    reference_count = _references(refs, scope_ids, inventory, files)
    for sid in scope_ids:
        for arm in ARMS:
            fingerprints = {a['material_risk_fingerprint'] for a in audits if a['key'][:2] == (sid, arm)}
            _require(len(fingerprints) == 1, 'same material risk across seeds and local penalties')
            off = next(ref for ref in refs if (ref['scope_id'], ref['arm']) == (sid, arm))
            _require(off['risk_fingerprint'] in fingerprints, 'OFF and local candidate material risk identical')

    permission_name = _find_file(files, final.get('permissions_path'), 'P2-permissions.json')
    permissions = _permission_evidence(_json(permission_name), scope_ids, files)
    budget_name = _find_file(files, final.get('budget_path'), 'latest.json')
    budget = _json(budget_name)
    activity = budget.get('activity_seconds')
    _require(isinstance(activity, (float, int)) and math.isfinite(activity)
             and 0. <= activity <= 3600. and budget.get('hard_seconds') == 3600.,
             'independent one-hour cumulative engineering ceiling')
    replay_count = budget.get('real_replay_fits')
    _require(isinstance(replay_count, int) and not isinstance(replay_count, bool)
             and 0 <= replay_count <= 8, 'explicit at most eight extra numerical replay fits')
    result = dict(passed=True, verification='independent-stdlib-JSON-and-opaque-SHA',
                  parent=parent_name, scientific_candidates=72, pilot_scopes=4,
                  reference_endpoints=reference_count, new_scientific_fits=sum(a['new_fit'] for a in audits),
                  extra_numerical_replays=replay_count, unique_basis_files=len({a['basis'] for a in audits}),
                  local_rank_counts=dict(Counter(a['rank'] for a in audits)),
                  maximum_gradient=max(a['numeric']['max_gradient'] for a in audits),
                  maximum_objective_replay=max(a['numeric']['objective_replay_error'] for a in audits),
                  maximum_gradient_replay=max(a['numeric']['gradient_replay_error'] for a in audits),
                  activity_seconds=activity, hard_seconds=3600., permissions=permissions,
                  Torch_imported_by_verifier=False, tensor_decodes=0, model_fits=0,
                  full_authorized=False)
    return result


if __name__ == '__main__':
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
