"""Strict quality and source-only ENGINEERING reuse checks.

No historical hash is added to a whitelist here. A caller must authenticate
the old handoff, re-certify the repaired post inputs in a new namespace, and
provide an independent equivalence certificate. Neural tensors are never
deserialized by this module. Historical dual-side endpoints remain invalid.
"""
from pathlib import Path
import re

from . import common as c


POST_ONLY_ENGINEERING_ARMS = frozenset(('Full-SUP', 'Full-PostSSL', 'FieldMLP-SUP'))
HISTORICAL_DUAL_ARMS = frozenset(('Full-BothSSL', 'Full-P', 'Full-G'))
EXACT_FIELDS = ('scope_id', 'inner_repeat', 'train_ids', 'classes', 'recipe', 'seed', 'requested_stage_b_epochs')
REQUIRED_EQUIVALENCE_CHECKS = (
    'old_endpoint_artifacts_authenticated', 'training_post_members_equal',
    'selected_post_inputs_equal', 'field_codec_equal',
    'numerical_model_loss_optimizer_unchanged', 'permissions_unchanged',
    'engineering_schedule_equal', 'old_stop_and_audit_gaps_preserved',
)


def _require(ok, why):
    if not bool(ok):
        raise ValueError('PTT cache recovery: '+why)


def _sha(value):
    return isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value) is not None


def require_cache_quality(certificate, summary=None):
    """Literal booleans, not truthy strings; contradictory summaries fail."""
    _require(isinstance(certificate, dict) and certificate.get('passed') is True,
             'cache certificate is not explicitly quality-qualified')
    if summary is not None:
        _require(isinstance(summary, dict) and summary.get('passed') is True and
                 summary['passed'] == certificate['passed'], 'cache summary/certificate quality disagreement')
    return dict(passed=True, certificate_passed=True, summary_checked=summary is not None)


def _opaque(reference, guard):
    _require(isinstance(reference, dict) and set(reference) == {'path', 'sha256'} and _sha(reference['sha256']),
             'authenticated opaque descriptor')
    relative = Path(reference['path'])
    _require(not relative.is_absolute() and '..' not in relative.parts and ':' not in reference['path'],
             'canonical workspace-relative artifact')
    path = c.ROOT/relative
    _require(c.file_hash(path, guard) == reference['sha256'], 'changed opaque artifact '+reference['path'])
    return path


def verify_opaque_endpoint(endpoint, *, guard=lambda: None):
    """Read JSON metadata and hash PT/YAML bytes; never torch.load a model."""
    _require(isinstance(endpoint, dict) and endpoint.get('passed') is True, 'successful historical metadata')
    complete = endpoint.get('complete_ref')
    path = _opaque(complete, guard)
    stored = c.read(path, complete['sha256'])
    _require(stored == {key: value for key, value in endpoint.items() if key not in ('complete_ref', 'closeout_ref')},
             'aggregate endpoint exactly matches original sealed metadata')
    references = [complete]
    if endpoint.get('closeout_ref') is not None:
        closeout_path = _opaque(endpoint['closeout_ref'], guard)
        closeout = c.read(closeout_path, endpoint['closeout_ref']['sha256'])
        _require(closeout.get('passed') is True and closeout.get('complete') == complete,
                 'authenticated completion closeout chain')
        references.append(endpoint['closeout_ref'])
    for name in ('codec', 'model_config', 'vocabulary'):
        references.append(endpoint[name])
    _require(endpoint.get('snapshots'), 'historical engineering snapshot exists')
    references.extend(endpoint['snapshots'].values())
    if endpoint.get('pretraining_asset') is not None:
        references.append(endpoint['pretraining_asset'])
    for reference in references[1:]:
        guard()
        _opaque(reference, guard)
    return dict(passed=True, refs=references, opaque_files_verified=len(references),
                neural_tensors_loaded=0, numerical_program_compatibility_not_implied=True)


def source_only_reuse_conditions(endpoint, expected, equivalence):
    """Pure metadata decision; equivalence itself must be hash-authenticated.

    Required independent certificate schema: PTT-post-source-equivalence-v1.
    ``post_caches`` has one row per original training parent, with literal
    old_passed/new_passed=True and equal canonical model-input SHA256. Canonical
    inputs must include packet ordering, scalar fields, natural observed mask,
    parent/connection grouping and the sampling selection, not merely bytes.

    Success permits ENGINEERING acceptance/timing reuse only, never production
    classification results or converting an old failed trajectory into success.
    """
    reasons = []
    arm = endpoint.get('arm') if isinstance(endpoint, dict) else None
    if arm in HISTORICAL_DUAL_ARMS:
        reasons.append('historical_dual_side_quality_invalid_requires_new_fit')
    elif arm not in POST_ONLY_ENGINEERING_ARMS:
        reasons.append('not_registered_post_only_engineering_arm')
    if not isinstance(endpoint, dict) or endpoint.get('passed') is not True:
        reasons.append('old_endpoint_not_sealed_success')
        endpoint = {} if not isinstance(endpoint, dict) else endpoint
    if endpoint.get('engineering_override') is not True or endpoint.get('production_complete') is not False:
        reasons.append('engineering_only_endpoint_required')
    for name in EXACT_FIELDS:
        if name not in expected or endpoint.get(name) != expected[name]:
            reasons.append('changed_or_missing_'+name)
    if endpoint.get('validation_pre_reads') != 0 or endpoint.get('outer_test_pre_reads') != 0 or endpoint.get('outer_test_reads') != 0:
        reasons.append('historical_permission_audit_not_zero')
    if (arm in ('Full-SUP', 'FieldMLP-SUP') and endpoint.get('pretraining_asset') is not None) or (
            arm == 'Full-PostSSL' and not isinstance(endpoint.get('pretraining_asset'), dict)):
        reasons.append('wrong_training_asset_for_arm')
    if not isinstance(equivalence, dict):
        equivalence = {}
    if equivalence.get('schema') != 'PTT-post-source-equivalence-v1' or equivalence.get('passed') is not True:
        reasons.append('independent_post_equivalence_not_passed')
    if equivalence.get('old_endpoint') != endpoint.get('complete_ref') or not isinstance(endpoint.get('complete_ref'), dict):
        reasons.append('equivalence_not_bound_to_old_endpoint')
    checks = equivalence.get('checks', {})
    for name in REQUIRED_EQUIVALENCE_CHECKS:
        if not isinstance(checks, dict) or checks.get(name) is not True:
            reasons.append('equivalence_check_not_passed_'+name)
    caches = equivalence.get('post_caches', [])
    ids = endpoint.get('train_ids', [])
    if (not isinstance(caches, list) or len(caches) != len(ids) or
            {row.get('session_id') for row in caches if isinstance(row, dict)} != set(ids)):
        reasons.append('post_cache_equivalence_roster_incomplete')
    elif any(not isinstance(row, dict) or row.get('side') != 'post' or row.get('old_passed') is not True
             or row.get('new_passed') is not True or not _sha(row.get('old_model_input_sha256'))
             or row.get('old_model_input_sha256') != row.get('new_model_input_sha256') for row in caches):
        reasons.append('post_cache_quality_or_model_input_changed')
    if not isinstance(equivalence.get('audit_gaps'), list):
        reasons.append('historical_audit_gaps_not_explicitly_preserved')
    return dict(passed=not reasons, reusable=not reasons, arm=arm, reasons=reasons,
                allowed_use='engineering acceptance and timing only' if not reasons else 'no reuse',
                production_reuse=False, historical_dual_endpoints_revalidated=False,
                source_hash_whitelist_modified=False, old_stop_preserved=True,
                audit_gaps=equivalence.get('audit_gaps', []))
