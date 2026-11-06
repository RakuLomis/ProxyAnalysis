"""MUR1 closed metadata inventory inherited from the completed RFD1 chain.

No tensor is decoded by this module.  ``build`` consumes only authenticated
JSON metadata, rather than rerunning the historical inventory/controller.
The separately exposed NativeMetadataReader projects only approved identity
columns after the exact sources x training-contents predicate is applied.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import common as c


RFD = 'outputs/risk-formulation-decomposition-rfd1/run-01'
FINAL = RFD + '/full/complete.json'
FINAL_SHA = '993f0e37e32836044ba9b88649275a6c23ccc76b82118550f1866bd373ac48aa'
NATIVE_PATH = 'outputs/protocol-probability-drift-20261004/run-01/features/paired-flow-features.parquet'
PTP_CONTRACT = 'outputs/paired-prototype-transfer-20261024/run-01/manifests/contract.json'
CC_CONTRACT = 'outputs/context-conditional-channel-20261019/run-01/manifests/contract.json'
META_COLUMNS = ['session_id', 'protocol', 'content_id', 'label_id', 'repetition']
REFERENCE_ARMS = {'P00': 'P-C1-D05-BOLD-MN', 'G00': 'G-LP4', 'S4': 'S-4'}


def validate_native_sidecar(scope, kind, desc, metadata):
    """Recognize the two certified producer schemas without inventing fields.

    TD1/source declares ``passed``. The older CC1/outer sidecar never declared
    it; acceptance there comes from the authenticated completed RFD1 contract
    and the original explicit identity/random-stream fields below. An explicit
    negative/invalid passed value is never treated as an absent legacy field.
    """
    md = metadata
    source = scope['level'] == 'source'
    if source:
        c.require(md.get('passed') is True, 'accepted TD1 source native sidecar')
    else:
        c.require(scope['level'] == 'outer' and
                  ('passed' not in md or md['passed'] is True),
                  'CC1 outer native schema cannot override an explicit rejection')
    c.require(md['task_id'] == scope['id'] and md['method'] == 'CC-' + kind + '-V'
              and md['M'] == 8 and md['purpose'] == 'classification-train'
              and md['seed'] == 20261019 and md['rows'] == desc['expected_rows'] ==
              (1152 if source else 2304) and md['sha256'] == desc['sha256'],
              'frozen native source, purpose, random stream and row support')
    return dict(passed=True, producer_schema='TD1-source-explicit-passed' if source
                else 'CC1-outer-legacy-sidecar', declared_passed='passed' in md,
                same_contract_membership_required=True, same_stream_and_SHA=True)


def synthetic_metadata_formats():
    """Pure artificial legacy/current JSON format acceptance and rejection."""
    cases = []
    sha = '0' * 64
    def fixture(level):
        scope = dict(id='synthetic/' + level, level=level)
        desc = dict(expected_rows=1152 if level == 'source' else 2304, sha256=sha)
        md = dict(task_id=scope['id'], method='CC-P-V', M=8,
                  purpose='classification-train', seed=20261019,
                  rows=desc['expected_rows'], sha256=sha)
        if level == 'source':
            md['passed'] = True
        return scope, desc, md
    for level in ('source', 'outer'):
        scope, desc, md = fixture(level)
        validate_native_sidecar(scope, 'P', desc, md)
        cases.append('accept-original-' + level)
    failures = [
        ('source-missing-passed', 'source', lambda x: x.pop('passed')),
        ('source-negative-passed', 'source', lambda x: x.update(passed=False)),
        ('outer-negative-passed', 'outer', lambda x: x.update(passed=False)),
        ('outer-invalid-passed', 'outer', lambda x: x.update(passed='true')),
        ('changed-scope', 'outer', lambda x: x.update(task_id='other')),
        ('changed-method', 'outer', lambda x: x.update(method='CC-G-V')),
        ('changed-M', 'outer', lambda x: x.update(M=7)),
        ('changed-purpose', 'outer', lambda x: x.update(purpose='query')),
        ('changed-seed', 'outer', lambda x: x.update(seed=20261020)),
        ('changed-row-support', 'outer', lambda x: x.update(rows=1152)),
        ('changed-SHA', 'outer', lambda x: x.update(sha256='1' * 64)),
    ]
    for name, level, change in failures:
        scope, desc, md = fixture(level)
        change(md)
        try:
            validate_native_sidecar(scope, 'P', desc, md)
        except (RuntimeError, KeyError):
            cases.append('reject-' + name)
        else:
            raise RuntimeError('MUR1 synthetic native schema did not reject ' + name)
    return dict(passed=True, cases=cases, accepted_original_schemas=2,
                rejected_mutations=len(failures), real_files_read=0,
                tensors_loaded=0, new_fits=0, META_reads=0, H_reads=0)


def _key(path):
    p = Path(path)
    c.require(isinstance(path, str) and not p.is_absolute() and '..' not in p.parts,
              'canonical inherited workspace-relative path')
    return p.as_posix()


def _digest(value):
    if isinstance(value, dict):
        value = value.get('sha256')
    c.require(isinstance(value, str) and len(value) == 64, 'explicit inherited SHA256')
    return value


class _Authority:
    def __init__(self):
        self.fixed = {}
        self.records = []

    def register(self, path, expected, purpose):
        key, expected = _key(path), _digest(expected)
        c.require(key not in self.fixed or self.fixed[key] == expected,
                  'conflicting historical authority: ' + key)
        self.fixed[key] = expected
        self.records.append(dict(path=key, sha256=expected, purpose=purpose,
                                 numerical_decoded=False))
        return dict(path=key, sha256=expected)

    def json(self, path, expected, purpose):
        desc = self.register(path, expected, purpose)
        c.require(desc['path'].endswith('.json'), 'JSON-only metadata authentication')
        return c.auth_json(c.ROOT / desc['path'], desc['sha256'], purpose)

    def member(self, path, receipt, purpose):
        key = _key(path)
        c.require(key in receipt.get('files', {}), 'missing direct historical member ' + key)
        return self.json(key, receipt['files'][key], purpose)


def build():
    """Return the 180-scope training contract and 540 accepted old references."""
    a = _Authority()
    manifest = c.read(c.MANIFEST)
    anchor = manifest['old_result_authority']
    c.require(anchor['path'] == FINAL and anchor['sha256'] == FINAL_SHA,
              'plan and pinned completed RFD1 authority agree')
    final = a.json(FINAL, FINAL_SHA, 'pinned completed RFD1 experiment')
    c.require(final.get('passed') is True and final.get('status') == 'complete'
              and final.get('models') == 3780 and final.get('predictions') == 90720,
              'complete RFD1 producer; no stopped source can grant new authority')
    seal = a.member(RFD + '/full/contract-seal.json', final, 'RFD1 final-bound contract seal')
    old = a.member(RFD + '/full/contract.json', seal, 'RFD1 closed training contract')
    models = a.member(RFD + '/full/models-complete.json', final, 'RFD1 complete model registry seal')
    c.require(models.get('passed') is True and models.get('models') == 3780,
              'complete accepted RFD1 model producer')
    registry = a.member(RFD + '/full/endpoint-registry.json', models, 'RFD1 global endpoint metadata')
    registered = {(r['scope_id'], r['arm']): r for r in registry['endpoints']}
    c.require(len(registered) == len(registry['endpoints']) == 3780,
              'unique complete RFD1 endpoint identities')

    scopes = deepcopy(old['scopes'])
    source = [s for s in scopes if s['level'] == 'source']
    outer = [s for s in scopes if s['level'] == 'outer']
    c.require(len(scopes) == len({s['id'] for s in scopes}) == 180
              and len(source) == 120 and len(outer) == 60,
              'unchanged 120 META tasks and 60 outer roles')
    entries = deepcopy(old['entries'])
    c.require(set(entries) == {s['id'] for s in scopes}, 'closed original training capabilities')
    refs, scope_receipts = {}, {}
    for index, scope in enumerate(scopes):
        c.guard()
        sid = scope['id']
        c.require(scope['kind'] == scope['level']
                  and len(scope['sources']) == (2 if scope['level'] == 'source' else 3)
                  and scope['target'] not in scope['sources']
                  and not set(scope['train_contents']) & set(scope['validation_contents'])
                  and set(scope['C_contents']).isdisjoint(scope['U_contents'])
                  and set(scope['C_contents']) | set(scope['U_contents']) == set(scope['train_contents']),
                  'unchanged training-only content and deployment scope')
        complete_path = RFD + '/scopes/' + sid + '/complete.json'
        receipt = a.member(complete_path, models, 'accepted RFD1 scope/model direct membership')
        c.require(receipt.get('passed') is True and receipt.get('scope_id') == sid
                  and receipt.get('models') == 21 and receipt.get('query_reads') == 0,
                  'closed accepted training scope before evaluation')
        scope_receipts[sid] = dict(path=complete_path, sha256=a.fixed[complete_path])
        refs[sid] = {}
        for name, original_arm in REFERENCE_ARMS.items():
            entry = deepcopy(registered[sid, original_arm])
            risk = entry['risk_audit']
            c.require(entry.get('accepted') is True and risk.get('accepted') is True
                      and risk['dimensions'] == 167 and risk['classes'] == 6
                      and float(risk['t']) == 4. and float(risk['lambda_x']) == .0025
                      and risk.get('bias_regularized') is False,
                      'same-risk accepted t4 reference')
            for pk, hk in [('path', 'sha256'), ('metadata_path', 'metadata_sha256')]:
                c.require(entry[pk] in receipt['files']
                          and _digest(receipt['files'][entry[pk]]) == entry[hk],
                          'reference parameter and sidecar directly bound by accepted scope')
                a.register(entry[pk], entry[hk], 'accepted parameter expected hash; no payload read'
                           if pk == 'path' else 'accepted LR metadata expected hash')
            metadata = a.json(entry['metadata_path'], entry['metadata_sha256'],
                              'same-risk accepted reference sidecar')
            optimizer = metadata.get('optimizer', {})
            c.require(optimizer.get('accepted') is True and optimizer.get('dimensions') == 167
                      and metadata.get('sha256') == entry['sha256'],
                      'accepted original optimizer and parameter identity')
            entry.update(mur1_arm=name, rfd_arm=original_arm,
                         parent_complete=complete_path,
                         parent_complete_sha256=a.fixed[complete_path],
                         metadata_only_qualified=True,
                         original_risk_replay_required=True)
            refs[sid][name] = entry
        # Reuse the already certified full-six native descriptors, not a new
        # path whitelist or a regenerated package.
        for kind in ('P', 'G'):
            desc = entries[sid][kind + '_N']
            for pk, hk in [('path', 'sha256'), ('metadata_path', 'metadata_sha256')]:
                c.require(desc[pk] in old['fixed'] and old['fixed'][desc[pk]] == desc[hk],
                          'native descriptor is inherited from the closed RFD1 contract')
                a.register(desc[pk], desc[hk], 'registered native M8 expected hash')
            md = a.json(desc['metadata_path'], desc['metadata_sha256'],
                        'registered native full-six M8 sidecar')
            validate_native_sidecar(scope, kind, desc, md)
        if (index + 1) % 24 == 0:
            c.progress('MUR1-authenticated-training-inventory', scopes=index + 1, total=180,
                       numerical_payload_reads=0)

    # The raw session identity source is granted by CC1's certified fixed map,
    # reached through RFD1 -> PTP1 -> CC1.  Only identity columns may be read.
    c.require(PTP_CONTRACT in old['fixed'], 'RFD1 registered PTP contract ancestor')
    ptp = a.json(PTP_CONTRACT, old['fixed'][PTP_CONTRACT], 'RFD1-certified PTP ancestor')
    c.require(CC_CONTRACT in ptp['fixed'], 'PTP certified CC1 contract ancestor')
    cc = a.json(CC_CONTRACT, ptp['fixed'][CC_CONTRACT], 'CC1 native identity authority')
    c.require(NATIVE_PATH in cc['fixed'], 'CC1 grants exact original native identity source')
    native = a.register(NATIVE_PATH, cc['fixed'][NATIVE_PATH],
                        'native opaque authentication; identity projection only')
    native.update(columns=list(META_COLUMNS), optional_columns=['fold'],
                  numeric_columns_allowed=False,
                  filter='scope.sources x scope.train_contents before materialization',
                  cc1_contract=CC_CONTRACT, cc1_contract_sha256=a.fixed[CC_CONTRACT])

    execution_paths = [p for p in final['files']
                       if '/source-snapshots/' in p and p.endswith('/execution.json')]
    c.require(len(execution_paths) == 1, 'unique completed RFD1 execution source authority')
    execution_path = execution_paths[0]
    execution = a.member(execution_path, final, 'completed RFD1 source snapshot authority')
    assets_path = str(Path(execution_path).parent / 'assets.py').replace('\\', '/')
    a.register(assets_path, execution['files']['assets.py'], 'certified standalone historical training reader')
    numerical = deepcopy(old['numerical_source_sha256'])
    for path, expected in numerical.items():
        # The complete-bound numerical_source_sha256 map is itself the
        # historical authority. RFD1's auxiliary fixed map repeats only some
        # of these entries (CC1 numeric.py is intentionally not repeated).
        c.require(path not in old['fixed'] or old['fixed'][path] == expected,
                  'numerical backend has no conflicting inherited hash')
        a.register(path, expected, 'original accepted NR2 numerical source')

    source_pilot = [s['id'] for s in source if s['outer'] == 0 and s['inner_index'] == 0]
    outer_pilot = [s['id'] for s in outer if s['outer'] == 0]
    c.require(len(source_pilot) == len(outer_pilot) == 12,
              'fixed f0/i0 source12 and f0 outer12 structural pilots')
    policy_groups = {}
    for scope in source:
        policy_groups.setdefault(str(scope['outer']) + '/' + scope['excluded_deployment'], []).append(scope['id'])
    c.require(len(policy_groups) == 20 and all(len(v) == 6 for v in policy_groups.values()),
              '20 isolated fold/excluded-deployment groups each with six legal META tasks')

    result = dict(
        experiment='MUR1', version='MUR1-P0-P2-closed-training-v1', workspace_root=str(c.ROOT),
        scopes=scopes, source_tasks=source, roles=outer, entries=entries,
        pilot_ids=source_pilot + outer_pilot, pilot_source_ids=source_pilot,
        pilot_role_ids=outer_pilot, model_refs=refs, scope_receipts=scope_receipts,
        labels=deepcopy(old['labels']), numerical_source_sha256=numerical,
        historical_assets_code=dict(path=assets_path, sha256=execution['files']['assets.py']),
        historical_execution=dict(path=execution_path, sha256=a.fixed[execution_path]),
        native=native, policy_groups=policy_groups,
        fixed=a.fixed, authority_inventory=a.records,
        inherited_training_contract=dict(path=RFD + '/full/contract.json',
                                         sha256=a.fixed[RFD + '/full/contract.json']),
        old_complete=dict(path=FINAL, sha256=FINAL_SHA),
        arms=[r['id'] for r in manifest['arms']], M=8, t=4., lambda_x=.0025,
        bias_regularized=False, expected_scopes=180, expected_model_refs=540,
        authorized_stages=['P0', 'P1', 'P2'], full_authorized=False,
        pilot_limit_seconds=3600., source_query_allowed=False, actual_H_allowed=False,
        actual_H_pre_allowed=False, source_query_pre_allowed=False,
        target_U_training_numeric_allowed=False, metadata_only_source_bridge_allowed=True,
        new_generation=False, new_kernel_loads=False, old_results_and_stops_preserved=True,
    )
    c.event(operation='MUR1_inventory_complete', scopes=180, accepted_reference_metadata=540,
            tensor_payload_reads=0, numerical=False, actual_H_reads=0, META_reads=0)
    return result


class NativeMetadataReader:
    """Only raw source-session identities; no numeric/evaluation capability."""
    def __init__(self, cfg):
        self.cfg = cfg
        self.scopes = {s['id']: deepcopy(s) for s in cfg['scopes']}
        self.descriptor = deepcopy(cfg['native'])

    def read(self, scope):
        import pyarrow.dataset as ds
        c.guard()
        c.require(scope == self.scopes.get(scope['id']), 'unaltered registered metadata scope')
        protocols, contents = list(scope['sources']), list(scope['train_contents'])
        c.require(scope['target'] not in protocols
                  and not set(contents) & set(scope['validation_contents']),
                  'source-only training identity capability')
        desc = self.descriptor
        path = c.checked(c.ROOT / desc['path'], desc['sha256'],
                         'CC1 native opaque hash; source identity projection only')
        dataset = ds.dataset(str(path))
        columns = list(META_COLUMNS) + (['fold'] if 'fold' in dataset.schema.names else [])
        predicate = ds.field('protocol').isin(protocols) & ds.field('content_id').isin(contents)
        frame = dataset.to_table(columns=columns, filter=predicate).to_pandas()
        c.guard()
        c.require(list(frame.columns) == columns and not frame.isna().any().any()
                  and set(frame.protocol) == set(protocols) and set(frame.content_id) == set(contents),
                  'complete strict source x training-content identity projection')
        for name in columns:
            c.require(bool(frame.groupby('session_id')[name].nunique().eq(1).all()),
                      'one source session has unique identity field ' + name)
        parents = frame.drop_duplicates('session_id')
        expected = 144 if scope['level'] == 'source' else 288
        c.require(len(parents) == expected and set(parents.label_id) == set(self.cfg['labels'])
                  and set(parents.repetition.astype(int)) == {1, 2, 3, 4}
                  and not parents.duplicated(['protocol', 'content_id', 'repetition']).any(),
                  'complete source parent, six-class and repetition identity coverage')
        c.event(operation='MUR1_source_session_metadata_projection', scope_id=scope['id'],
                path=desc['path'], columns=columns, rows=len(frame), unique_parents=len(parents),
                filter_protocols=protocols, filter_contents=contents,
                filtered_before_materialization=True, numerical=False,
                data_scope='training-identity', actual_H_reads=0, META_reads=0,
                target_U_training_numeric_reads=0)
        return frame


def metadata_bridge_read(scope, cfg):
    return NativeMetadataReader(cfg).read(scope)
