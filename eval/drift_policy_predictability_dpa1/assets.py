"""DPA1 access to already sealed source-training support evidence."""
from __future__ import annotations

from collections import Counter
import hashlib
from pathlib import Path

import common as c


KTA = c.ROOT / 'outputs/kernel-transfer-analysis-kta1/run-01'
PTV_COMPLETE_SHA = 'c3539dc472002219c4d0f8fde7eb02893df2a3775efd07b4a49edfc90be1eaf1'
PTV_P0_SHA = 'b918ca36156ccd9fc0a63444c4276ef5699d37780d439ef162fa7c8df47ada7c'
KTA_PILOT_MATERIAL_SHA = '34fa0dd246caaabe67cc73bd2a5ec1c0a52471acceb70f9df96a96a8e348a5d1'
KTA_RECOVERY_SHA = 'f507521cb8d2fdae3b36102d286594dcc5997588ceaad8a005c1eb58f082236f'
KTA_R2_STOP_SHA = 'b2562ef35f51173d5e388286b8e36ded6987e5c95db79dd8d1ff718785e0f645'
IDENTITY = ['visit_token', 'protocol', 'content_id', 'label_id']
FORBIDDEN = ('actual_H_allowed', 'actual_H_pre_allowed',
             'source_query_pre_allowed', 'target_U_training_numeric_allowed')


def _d(path, digest):
    name = c.rel(path) if isinstance(path, Path) else path
    c.require(isinstance(digest, str) and len(digest) == 64, 'producer SHA is required')
    return dict(path=c.canonical(name), sha256=digest)


def _json(descriptor, purpose):
    name = c.canonical(descriptor['path'])
    c.require(name.endswith('.json'), 'metadata reader accepts JSON only')
    return c.auth_json(c.ROOT / name, descriptor['sha256'], purpose)


def _seal(descriptor, purpose):
    # Verify only the members we actually use. Generic verify_receipt would
    # also read opaque model and feature bytes to hash unrelated members.
    marker = _json(descriptor, purpose)
    c.require(marker.get('passed') is True and isinstance(marker.get('files'), dict),
              'positive producer receipt ' + descriptor['path'])
    return marker


def _direct(marker, path):
    name = c.rel(path) if isinstance(path, Path) else path
    c.require(name in marker['files'], 'missing direct receipt member ' + name)
    return _d(name, marker['files'][name])


def _one(marker, suffix):
    names = [name for name in marker['files'] if name.endswith('/' + suffix)]
    c.require(len(names) == 1, 'unique directly sealed ' + suffix)
    return _direct(marker, names[0])


def _num_closed(row):
    return all(row.get(name) == 0 for name in ('H_reads', 'query_pre_reads',
        'target_U_training_numeric_reads') if name in row)


def _ancestry(inventory, registry):
    root = _seal(_d(c.FULL / 'complete.json', PTV_COMPLETE_SHA), 'original complete PTV1')
    c.require(root['completed'] and root['roles'] == 360 and root['logical_endpoints'] == 1440,
              'complete original role matrix')
    contract_desc = _direct(root, c.FULL / 'contract.json')
    contract = _json(contract_desc, 'original complete PTV1 permissions')
    c.require(contract['full_round_authorized'] and all(contract[name] is False for name in FORBIDDEN),
              'original PTV1 source-only permissions')
    p0_desc = _d(c.PTV / 'P0/complete.json', PTV_P0_SHA)
    c.require(contract['seals']['P0'] == p0_desc, 'original PTV1 contract binds P0')
    p0 = _seal(p0_desc, 'original PTV1 P0 producer')
    inv_desc = _direct(p0, c.PTV / 'P0/inventory.json')
    c.require(_json(inv_desc, 'original sealed PTV1 role/material catalog') == inventory,
              'supplied PTV1 inventory is the authenticated inventory')
    models_desc = _direct(root, c.FULL / 'models-complete.json')
    models = _seal(models_desc, 'original PTV1 all-model barrier')
    c.require(models['contract'] == contract_desc and models['role_count'] == 360
              and models['logical_endpoint_count'] == 1440, 'original PTV1 model scope')
    registry_desc = _direct(models, c.FULL / 'model-registry.json')
    original = _json(registry_desc, 'original PTV1 complete endpoint registry')
    c.require(original.get('passed') is True
              and (registry == original or registry == original['records']),
              'supplied endpoint registry is the authenticated registry')
    return original['records'], dict(ptv_complete=_d(c.FULL/'complete.json', PTV_COMPLETE_SHA),
        ptv_P0=p0_desc, ptv_inventory=inv_desc, ptv_models=models_desc, ptv_registry=registry_desc)


def _historical_ancestry(cfg):
    stop_desc = _d(KTA / 'full-r2/stopped-complete.json', KTA_R2_STOP_SHA)
    stop = _seal(stop_desc, 'historical R2 classification and original diagnostic stop')
    c.require(stop['execution_passed'] is False and stop['actual_H_allowed'] is False,
              'historical R2 execution stop is preserved')
    r2_contract = _direct(stop, KTA / 'full-r2/contract.json')
    r2_inventory = _json(_direct(stop, KTA / 'full-r2/inventory.json'), 'historical R2 role identity')
    c.require(r2_inventory['scope_registry'] == cfg['scope_registry']
              and r2_inventory['content_labels'] == cfg['content_labels'],
              'historical R2 original roles and content labels')
    recovery_desc = _d(KTA / 'full-r2/reuse/recovery-catalog-complete.json', KTA_RECOVERY_SHA)
    recovery = _seal(recovery_desc, 'historical R1 directly authenticated recovery catalog')
    recovered = _json(_direct(recovery, KTA / 'full-r2/reuse/recovery-catalog.json'),
                      'historical R1 metadata-only material references')
    c.require(recovered['passed'] and recovered['original_scope_and_calibration_members_exact']
              and len(recovered['material_values']) == 35, 'original thirty-five recovered risks')
    r1 = _seal(recovered['parent_stop'], 'historical R1 stop and original contract')
    r1_contract = recovered['parent_contract']
    c.require(_direct(r1, KTA / 'full-r1/contract.json') == r1_contract,
              'historical R1 original material contract')
    pilot_desc = _d(KTA / 'postrun-closeout/materials-complete.json', KTA_PILOT_MATERIAL_SHA)
    pilot = _seal(pilot_desc, 'original KTA1 pilot material post-run certificate')
    primary_desc = _direct(pilot, KTA / 'P0-P2-complete.json')
    primary = _seal(primary_desc, 'original KTA1 completed pilot')
    execution = _json(_direct(primary, KTA / 'execution.json'), 'original pilot source snapshot')
    material_identity = _json(_direct(pilot, KTA / 'postrun-closeout/material-identity.json'),
                              'historical pilot material fingerprint proof')
    c.require(primary['execution_passed'] and material_identity['primary'] == primary_desc
              and material_identity['risk_payloads'] == 12, 'original twelve material risk proofs')
    pilot_fingerprints = {row['scope_id']: row['risk_fingerprint']
                          for row in material_identity['risks'] if row['arm'] == 'K11P'}
    c.require(set(pilot_fingerprints) == set(cfg['pilot_ids']), 'original fixed twelve K11P pilots')
    return dict(recovered=recovered['material_values'], recovery=recovery, pilot=pilot,
        pilot_fingerprints=pilot_fingerprints, pilot_snapshot=execution['source_sha256'],
        r2_contract=r2_contract['sha256'], r1_contract=r1_contract['sha256'],
        sources=dict(kta_r2_stop=stop_desc, kta_r1_recovery=recovery_desc,
            kta_r1_stop=recovered['parent_stop'], kta_pilot_materials=pilot_desc))


def _historical_candidate(role, endpoint, marker, original, inherited):
    sid = role['id']
    fp = endpoint['risk_fingerprint']
    replay = _json(_one(marker, 'replay.json'), 'PTV1 accepted historical K11P replay')
    c.require(marker['historical_reference_replay'] and marker['query_reads'] == 0
              and replay['accepted'] and replay['role_id'] == sid and replay['arm'] == 'K11P'
              and replay['model'] == endpoint['model'] and replay['metadata'] == endpoint['metadata']
              and replay['risk_fingerprint'] == replay['original_risk_fingerprint'] == fp
              and replay['row_count'] == 1488 and replay['no_new_generation']
              and replay['no_new_model_fit'] and replay['material_global_seal_gap_preserved'],
              'PTV1 historical same-risk and compatible producer proof')
    r2 = original['catalog']['materials'][sid]
    c.require(r2['complete'] == replay['material'] and r2['parent_fingerprints']['K11P'] == fp,
              'PTV1 historical replay binds original KTA1 R2 material risk')
    r2_material = _seal(r2['complete'], 'KTA1 R2 per-role material')
    c.require(r2_material['role_id'] == sid and r2_material['parent_fingerprints']['K11P'] == fp
              and _one(r2_material, 'audit.json') == r2['audit'],
              'KTA1 R2 direct compatible audit')
    cfg = original['cfg']
    base = dict(role_id=sid, risk_fingerprint=fp, historical=True,
                identity=cfg['entries'][sid]['source_pre_identity'],
                native_registered_rows=cfg['entries'][sid]['P_N']['expected_rows'])
    c.require(base['native_registered_rows'] == 1152, 'original KTA1 native P ordered M8 row count')
    if sid in inherited['pilot_fingerprints']:
        c.require(inherited['pilot_fingerprints'][sid] == fp,
                  'original pilot K11P eight-view risk exactly equals historical endpoint')
        audit = _direct(inherited['pilot'], KTA / 'pilot/scopes' / sid / 'materials.json')
        return dict(base, branch='KTA1-pilot', audit=audit, snapshot=inherited['pilot_snapshot'])
    if sid in inherited['recovered']:
        rec = inherited['recovered'][sid]
        c.require(rec['source_scope_id'] == sid and rec['parent_fingerprints']['K11P'] == fp
                  and _direct(inherited['recovery'], rec['complete']['path']) == rec['complete']
                  and _direct(inherited['recovery'], rec['material_audit']['path']) == rec['material_audit'],
                  'KTA1 R1 historical source catalog binds exact material and audit')
        r1 = _seal(rec['complete'], 'KTA1 R1 original per-role material')
        c.require(r1['role_id'] == sid and r1['parent_fingerprints']['K11P'] == fp
                  and _one(r1, 'audit.json') == rec['material_audit'], 'KTA1 R1 direct compatible audit')
        return dict(base, branch='KTA1-full-r1', audit=rec['material_audit'],
                    contract_sha256=inherited['r1_contract'])
    return dict(base, branch='KTA1-full-r2', audit=r2['audit'],
                contract_sha256=inherited['r2_contract'])


def stage(inventory, registry, *, attempt_dir=None):
    """Authenticate available training audit lineage without decoding any feature or query rows."""
    records, ancestry = _ancestry(inventory, registry)
    old = inventory['inherited_metadata']
    roles = {r['id']: r for r in inventory['roles']}
    endpoints = {r['scope_id']: r for r in records if r['arm'] == 'K11P'}
    c.require(len(records) == 1440 and len(roles) == len(endpoints) == 360
              and set(roles) == set(endpoints), 'exact complete PTV1 K11P role catalog')
    inherited = _historical_ancestry(old['cfg'])
    ancestry.update(inherited['sources'])
    entries = {}
    for sid, role in roles.items():
        c.guard()
        endpoint = endpoints[sid]
        c.require(endpoint['historical'] == role['is_historical_direction'],
                  'producer direction agrees with registered role')
        marker = _seal(endpoint['complete'], 'PTV1 K11P endpoint reference')
        c.require(marker['role_id'] == sid and marker['arm'] == 'K11P'
                  and _direct(marker, endpoint['model']['path']) == endpoint['model']
                  and _direct(marker, endpoint['metadata']['path']) == endpoint['metadata'],
                  'PTV1 endpoint directly binds recorded metadata and opaque model identity')
        if endpoint['historical']:
            candidate = _historical_candidate(role, endpoint, marker, old, inherited)
        else:
            fp = endpoint['risk_fingerprint']
            material = _seal(marker['material_complete'], 'PTV1 directly bound rotated material')
            c.require(material['role_id'] == sid and marker['risk_fingerprint'] == fp
                      and material['risk_fingerprints']['K11P'] == fp
                      and material['signature'] == marker['signature'], 'rotated same-risk producer')
            candidate = dict(branch='PTV1-rotated', role_id=sid, historical=False,
                risk_fingerprint=fp, audit=_one(material, 'summary.json'), signature=marker['signature'],
                material_values=_one(material, 'risk-values.pt'))
        # Absence is distinct from an integrity mismatch. In particular, a
        # rotated missing file cannot fall back to the historical subset.
        candidate['available'] = c.fs(c.ROOT / candidate['audit']['path']).is_file()
        entries[sid] = candidate
    counts = Counter(v['branch'] for v in entries.values())
    c.require(counts == {'PTV1-rotated': 240, 'KTA1-full-r2': 85,
                         'KTA1-full-r1': 23, 'KTA1-pilot': 12}, 'original 240/85/23/12 producer split')
    missing = sorted(sid for sid, value in entries.items() if not value['available'])
    c.require(not any(not entries[sid]['historical'] for sid in missing), 'all rotated evidence required')
    pilot_ids = sorted(r['id'] if isinstance(r, dict) else r for r in inventory['pilot_roles'])
    c.require(len(pilot_ids) == len(set(pilot_ids)) == 36 and set(pilot_ids) <= set(roles),
              'original fixed 36 role capability')
    return dict(passed=True, ancestry=ancestry, roles=roles, entries=entries,
        pilot_ids=pilot_ids, labels=old['cfg']['labels'], content_labels=old['cfg']['content_labels'],
        counts=dict(counts), missing_historical_ids=missing,
        available_historical=120-len(missing), available_rotated=240, metadata_only=True,
        historical_material_global_seal_gap_preserved=True, models_decoded=0,
        query_payload_reads=0, training_feature_decodes=0)


def _check_audit(audit, role):
    c.require(audit['passed'] and audit['variant'] == 'K11' and audit['kind'] == 'P'
              and audit['M'] == 8 and audit['gamma'] == 1. and not audit['permuted_binding']
              and len(audit['visits']) == 144, 'original genuine P K11 conditional M8 audit')
    donors = sorted(hashlib.sha256(('pq-content:'+str(content)).encode()).hexdigest()
                    for content in role['C_contents'])
    bandwidth = audit['bandwidth']
    c.require(len(donors) == len(set(donors)) == 12 and bandwidth['passed']
              and bandwidth['held_or_query_used'] is False
              and bandwidth['h_squared'] is not None and bandwidth['h_squared'] > 0.,
              'original target-C12 donor context support')
    for visit in audit['visits']:
        q = visit['q3_selection']
        indices = visit['selected_contents']
        c.require(len(indices) == len(set(indices)) == 8
                  and all(type(i) is int and 0 <= i < len(donors) for i in indices)
                  and q['contents'] == [donors[i] for i in indices],
                  'all selected donor tokens and ordered indices come from the role target C12')


def _source_identity(role, descriptor, labels):
    import pyarrow.dataset as ds

    sid = role['id']
    name = c.canonical(descriptor['path'])
    md = _json(_d(descriptor['metadata_path'], descriptor['metadata_sha256']),
               'original historical source-pre identity capability')
    c.require(name.endswith('/'+sid+'/source-pre.parquet') and md['role_id'] == sid
              and md['kind'] == descriptor['kind'] == 'source-pre'
              and md['sha256'] == descriptor['sha256']
              and md['rows'] == descriptor['expected_rows'] == 144
              and descriptor['columns'] == IDENTITY and set(IDENTITY) <= set(md['columns']),
              'original training source-pre four-column metadata permission')
    path = c.checked(c.ROOT / name, descriptor['sha256'], 'original training-only identity package')
    # The package producer has already isolated this role's training visits.
    # Projection further excludes every numeric traffic column.
    predicate = ds.field('content_id').isin(role['train_contents']) & ds.field('protocol').isin(role['sources'])
    table = ds.dataset(str(path), format='parquet').to_table(columns=IDENTITY, filter=predicate, use_threads=False)
    c.require(table.column_names == IDENTITY and table.num_rows == 144,
              'only four allowed source-pre identity columns')
    rows = table.to_pylist()
    classes = {name: k for k, name in enumerate(labels)}
    c.require(len({row['visit_token'] for row in rows}) == 144
              and Counter((row['protocol'], row['content_id']) for row in rows) ==
                  {(dep, content):4 for dep in role['sources'] for content in role['train_contents']}
              and all(row['label_id'] in classes for row in rows),
              'exact authorized source training deployment/content membership')
    c.event(operation='DPA1_source_identity_projection', scope_id=sid, path=name, columns=IDENTITY,
            rows=144, query_reads=0, H_reads=0, target_U_training_numeric_reads=0)
    return rows


class TrainingReader:
    def __init__(self, proof, allowed_ids):
        self.proof = proof
        self.ids = frozenset(allowed_ids)
        c.require(proof['passed'] and self.ids and self.ids <= set(proof['roles']),
                  'explicit training-only role capability')

    def read(self, role):
        sid = role['id']
        c.require(sid in self.ids and self.proof['roles'][sid] == role,
                  'role must exactly match authorized source-training scope')
        c.guard()
        entry = self.proof['entries'][sid]
        c.require(entry['available'], 'registered source-training audit is absent')
        md = _json(entry['audit'], 'original authorized K11P training-support audit')
        c.require(md['passed'] and _num_closed(md), 'training support excludes forbidden reads')
        if not entry['historical']:
            c.require(md['role_id'] == sid and md['signature'] == entry['signature']
                      and md['material'] == entry['material_values'] and md['query_reads'] == 0,
                      'rotated role sidecar agrees with direct material receipt')
            material = md['generation']
            c.require(material['passed'] and material['M'] == 8 and material['parent_count'] == 144,
                      'rotated original eight views and 144 parent generation')
            audit = material['generation_audits']['K11P']
            members = md['ordered_members']['K11P']
            members_kind = 'm8'
        else:
            if entry['branch'] == 'KTA1-pilot':
                c.require(md['scope_id'] == sid and md['M'] == 8 and md['source_parents'] == 144
                          and md['source_snapshot'] == entry['snapshot'], 'original historical pilot producer')
                audit = md['generated_audits']['K11P']
            else:
                c.require(md['role_id'] == sid and md['contract_sha256'] == entry['contract_sha256']
                          and md['audit']['passed'], 'original historical material producer')
                audit = md['audit']['generated_audits']['K11P']
            risk = md['risk_audit']
            items = [r for r in risk['arms'] if r['arm'] == 'K11P']
            c.require(risk['passed'] and risk['scope_id'] == sid and _num_closed(risk)
                      and len(items) == 1 and items[0]['rows'] == 1488
                      and items[0]['fingerprint'] == entry['risk_fingerprint']
                      and entry['native_registered_rows'] == 1152,
                      'same accepted K11P M8 risk with original ordered native slot')
            # The certified original KTA1 risk_adapter proved each native
            # parent had eight views and preserved its ordered N membership.
            # Only source-pre identity rows are projected for the join here.
            members = _source_identity(role, entry['identity'], self.proof['labels'])
            members_kind = 'identity'
        _check_audit(audit, role)
        producer = dict(branch=entry['branch'], audit=entry['audit'],
                        risk_fingerprint=entry['risk_fingerprint'])
        c.event(operation='DPA1_K11P_support_audit_read', scope_id=sid, producer=producer,
                parent_count=144, views_per_parent=8, query_reads=0, H_reads=0,
                query_pre_reads=0, target_U_training_numeric_reads=0)
        return dict(visits=audit, members=members, producer=producer,
                    members_kind=members_kind, views_verified=True)


def configure(proof, allowed_ids):
    return TrainingReader(proof, allowed_ids)
