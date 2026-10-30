"""MPB1-H1 metadata-only outer authority closure.

The three pinned historical contracts are authority roots. Numeric payload
digests are inherited from their direct producer members, never inferred by
reading a candidate payload and then adding its observed digest to a registry.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import common as c

ANCHORS = {
    'CMB1': ('outputs/conditional-mean-bias-20261025/run-01/manifests/contract.json',
             'b3cac87ba4e221db0e0f066e577c856475433e148687a407456c16a7ae57ec3f'),
    'PTP1': ('outputs/paired-prototype-transfer-20261024/run-01/manifests/contract.json',
             '8eba970c903c8677561a97d1e84daabc229ac093656d5a72b11393525b3c1676'),
    'STV1': ('outputs/spectral-transfer-validation-stv1/run-01/full/contract.json',
             'b4e63d690a87540a30c1f334a5df604841bb6895958dcff59edb409d3f9747fe'),
}
PSD = 'outputs/position-shape-discriminative-readout-20261027/run-01'
MGD = 'outputs/material-gap-diagnosis-20261024/run-01'
GBD = 'outputs/geometry-bias-direction-20261024/run-01'
CC = 'outputs/context-conditional-channel-20261019/run-01'
PQ = 'outputs/protocol-positive-quantile-drift-20261019/run-01'
NON4 = ('main/f1/vless/G2/outer', 'main/f3/vless/G1/outer',
        'main/f3/vless/G2/outer', 'main/f4/vless/G2/outer')
LABELS = ['bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback']
META = ['visit_token', 'protocol', 'content_id', 'label_id']
POS = ['Z167-POS_x%03d' % i for i in range(167)]


def build():
    """Authenticate JSON metadata only and return a closed outer registry."""
    fixed, authority = {}, []

    def add(key, expected, purpose, metadata=False):
        c.guard()
        key = Path(key).as_posix()
        c.require(not Path(key).is_absolute() and '..' not in Path(key).parts,
                  'H1 canonical workspace-relative authority path')
        c.require(isinstance(expected, str) and len(expected) == 64,
                  'H1 expected historical SHA required')
        c.require(key not in fixed or fixed[key] == expected, 'H1 conflicting ancestry SHA ' + key)
        fixed[key] = expected
        authority.append(dict(path=key, sha256=expected, purpose=purpose,
                              metadata_read=bool(metadata), payload_decoded=False))
        if metadata:
            return c.auth_json(c.ROOT/key, expected, purpose)
        return dict(path=key, sha256=expected)

    parents = {}
    for name, (path, expected) in ANCHORS.items():
        parents[name] = add(path, expected, 'pinned ' + name + ' historical contract', True)
    cmb, ptp, stv = parents['CMB1'], parents['PTP1'], parents['STV1']
    c.require(cmb['H_pre_allowed'] is False and cmb['target_U_training_allowed'] is False,
              'CMB1 original forbidden observation boundary')
    c.require(ptp['H_pre_allowed'] is False and ptp['target_U_training_allowed'] is False,
              'PTP1 original forbidden observation boundary')

    def member(key, receipt, purpose, metadata=False):
        c.require(key in receipt['files'], 'H1 missing direct producer member ' + key)
        digest = receipt['files'][key]
        if isinstance(digest, dict):
            digest = digest['sha256']
        return add(key, digest, purpose, metadata)

    def parent_meta(key, parent, purpose):
        c.require(key in parent['fixed'], 'H1 historical metadata absent from pinned parent ' + key)
        return add(key, parent['fixed'][key], purpose, True)

    def material(root, rid, parent=None, global_marker=None):
        base = root + '/materials/' + rid
        mk = base + '/complete.json'
        receipt = (parent_meta(mk, parent, 'completed original outer training material')
                   if parent is not None else member(mk, global_marker, 'PSD global material member', True))
        c.require(receipt['passed'] is True and receipt['role_id'] == rid,
                  'H1 completed material role identity')
        name = 'S' if root == PSD else 'bundle'
        side_key, tensor_key = base + '/' + name + '.json', base + '/' + name + '.pt'
        side = member(side_key, receipt, 'training material sidecar', True)
        payload = member(tensor_key, receipt, 'opaque original training tensor')
        c.require(side['role_id'] == rid and side['sha256'] == payload['sha256'],
                  'H1 material internal and direct member SHA agree')
        if parent is not None:
            c.require(parent['fixed'].get(side_key) == fixed[side_key] and
                      parent['fixed'].get(tensor_key) == payload['sha256'],
                      'H1 ancestor and direct material member agree')
        return dict(**payload, metadata_path=side_key, metadata_sha256=fixed[side_key],
                    complete=mk, complete_sha256=fixed[mk], role_id=rid,
                    origin=root, expected_rows=640 if root == PSD else None,
                    producer_material_fingerprint=side.get('fingerprint'))

    global_key = PSD + '/full/models-complete.json'
    psd_global = parent_meta(global_key, stv, 'STV-certified completed PSD outer producer')
    c.require(psd_global['passed'] is True and psd_global['roles'] == 60 and
              psd_global['all_selection_and_materials_sealed'] is True,
              'H1 accepted PSD model/material global barrier')
    roles = deepcopy(cmb['roles'])
    pby = {role['id']: role for role in ptp['roles']}
    c.require(len(roles) == len(pby) == 60, 'H1 exact sixty historical outer roles')
    entries, query_entries, counts = {}, {}, {1.: 0, 4.: 0}
    for role in roles:
        c.guard()
        rid = role['id']; old = pby[rid]
        c.require(role['kind'] == 'outer' and len(role['sources']) == 3 and
                  role['target'] not in role['sources'] and len(role['train_contents']) == 24 and
                  len(role['C_contents']) == 16 and len(role['U_contents']) == 8 and
                  len(role['validation_contents']) == 6 and len(set(role['missing'])) == 2 and
                  not set(role['train_contents']) & set(role['validation_contents']) and
                  set(role['C_contents']).isdisjoint(role['U_contents']) and
                  set(role['C_contents']) | set(role['U_contents']) == set(role['train_contents']),
                  'H1 registered outer deployment and global-content scope')
        for key in ('target', 'sources', 'train_contents', 'C_contents', 'U_contents',
                    'validation_contents', 'missing', 'C_folds', 'ptp_t'):
            c.require(role[key] == old[key], 'H1 old outer registry changed ' + key)
        choice_key = PQ + '/selection/' + rid + '/choices.json'
        choice = parent_meta(choice_key, ptp, 'original PQ2 source-only choice')
        t = float(choice['choices']['Z167-POS']['t'])
        c.require(t in counts and t == float(role['ptp_t']), 'H1 frozen historical regularization')
        counts[t] += 1
        e = dict(material_bundle=material(MGD, rid, parent=cmb),
                 gbd_bundle=material(GBD, rid, parent=cmb),
                 strong_bundle=material(PSD, rid, global_marker=psd_global), legacy_t=t)
        # Source pre provides original ordering/labels only, no numerical columns.
        pre_key = CC + '/packages/' + rid + '/source-pre.parquet'
        pre_side = pre_key.removesuffix('.parquet') + '.package.json'
        sm = parent_meta(pre_side, ptp, 'source-pre metadata-only projection capability')
        c.require(sm['role_id'] == rid and sm['kind'] == 'source-pre' and sm['rows'] == 288 and
                  set(META) <= set(sm['columns']) and ptp['fixed'].get(pre_key) == sm['sha256'],
                  'H1 source-pre identity-only package schema')
        e['source_pre_identity'] = dict(**add(pre_key, sm['sha256'], 'identity-only source-pre Arrow'),
            metadata_path=pre_side, metadata_sha256=fixed[pre_side], columns=META, expected_rows=288)
        view = ptp['full_views'][rid]['P']
        vm = parent_meta(view['metadata_path'], ptp, 'original unshifted full source CC-P-V M8 metadata')
        c.require(vm['task_id'] == rid and vm['method'] == 'CC-P-V' and vm['M'] == 8 and
                  vm['rows'] == 2304 and vm['purpose'] == 'classification-train' and
                  vm['sha256'] == ptp['fixed'][view['path']], 'H1 original source-all-business M8 identity')
        e['P_views'] = dict(**add(view['path'], vm['sha256'], 'original source-all-business P M8'),
            metadata_path=view['metadata_path'], metadata_sha256=fixed[view['metadata_path']],
            columns=META + ['view'] + POS, expected_rows=2304, M=8)
        legacy = {}
        for arm, origin in [('S', 'Z167-POS-S'), ('L-P', 'CC-P-V')]:
            src = ptp['historical_models'][rid][arm]
            key = src['path']; side = str(Path(key).with_suffix('.json')).replace('\\', '/')
            md = parent_meta(side, ptp, 'original accepted ' + arm + ' model metadata')
            c.require(md['role_id'] == rid and md['arm'] == origin and md['sha256'] == src['sha256'] and
                      md['optimizer']['accepted'] is True and md['optimizer']['dimensions'] == 167 and
                      float(md['t']) == t and float(md['optimizer']['t']) == t and
                      md['optimizer']['max_gradient'] <= 1e-5 and
                      ptp['fixed'].get(key) == src['sha256'], 'H1 original reference identity and numerical acceptance')
            if arm == 'L-P':
                c.require(md['training_rows'] == 2944 and len(md['training_fingerprint']) == 64,
                          'H1 L-P original complete risk fingerprint')
            legacy[arm] = dict(**add(key, src['sha256'], 'opaque historical ' + arm + ' parameters'),
                metadata_path=side, metadata_sha256=fixed[side], legacy_t=t, origin_arm=origin,
                fingerprint_kind='CC1-shape-dtype-t' if arm == 'L-P' else 'original-risk-only',
                expected_rows=640 if arm == 'S' else 2944,
                training_fingerprint=md.get('training_fingerprint'), optimizer=md['optimizer'])
            if arm == 'S':
                legacy[arm].update(certified_material_fingerprint=e['strong_bundle']['producer_material_fingerprint'],
                    material_fingerprint_kind='GBD-MGD-ordered-no-shape-t',
                    material_fingerprint_source=e['strong_bundle']['metadata_path'],
                    original_checkpoint_training_fingerprint_available=False)
        e['legacy'] = legacy; entries[rid] = e
        # Registration is metadata-only. The training reader never retains this map.
        query_entries[rid] = {}
        for name in ('H-post', 'H-label'):
            key = PQ + '/packages/' + rid + '/' + name + '.parquet'
            side = key.removesuffix('.parquet') + '.package.json'
            md = parent_meta(side, ptp, 'future post/label barrier descriptor metadata only')
            c.require(md['role_id'] == rid and md['kind'] == name and md['rows'] == 24 and
                      ptp['fixed'].get(key) == md['sha256'], 'H1 future held package identity')
            query_entries[rid][name] = dict(**add(key, md['sha256'], 'opaque future barrier-only ' + name),
                metadata_path=side, metadata_sha256=fixed[side], columns=md['columns'], expected_rows=24)
    c.require(counts == {4.: 56, 1.: 4} and
              {r['id'] for r in roles if float(r['ptp_t']) == 1.} == set(NON4),
              'H1 exact historical t1 exceptions')
    pilot = [r['id'] for r in roles if r['outer'] == 0] + list(NON4)
    c.require(len(pilot) == len(set(pilot)) == 16, 'H1 fixed f0 twelve plus all four t1 roles')
    # Backend source authentication is copied from historical pins, not local code discovery.
    source_code = {}
    for key in ('eval/position_shape_discriminative_readout/numeric.py',
                'eval/rff_branch_degradation_rbd1/solver.py',
                'eval/context_conditional_channel/numeric.py',
                'eval/role_asymmetric_transfer_v1/solver_v4.py'):
        expected = stv['fixed'].get(key, ptp['fixed'].get(key, ptp['fixed_source_sha256'].get(key)))
        c.require(expected is not None, 'H1 historical original numerical source absent')
        add(key, expected, 'original frozen numerical source')
        c.checked(c.ROOT/key, expected, 'original frozen numerical source')
        source_code[key] = expected
    return dict(experiment='MPB1-H1', version='MPB1-H1-outer-fixed4-v1', workspace_root=str(c.ROOT),
        roles=roles, pilot_ids=pilot, pilot_role_ids=pilot, fixed=fixed, entries=entries,
        role_entries=entries, query_entries=query_entries, labels=LABELS,
        source_anchors={name: dict(path=path, sha256=expected) for name, (path, expected) in ANCHORS.items()},
        authority_inventory=authority, numerical_source_sha256=source_code,
        legacy_t_counts={'4':56,'1':4}, legacy_t={r['id']:float(r['ptp_t']) for r in roles},
        t=4., lambda_x=.0025, bias_regularized=False, beta=.5, M=8,
        representation='Z167-POS', dimensions=167,
        arms=list(c.ARMS),
        expected_logical_models=420, expected_scientific_new_models=188,
        expected_unique_parameters=308, historical_unique_parameters=120,
        expected_pilot_logical_models=112, expected_pilot_new_models=56,
        expected_pilot_unique_parameters=88, expected_predictions=10080,
        actual_H_allowed=False, H_pre_allowed=False, target_U_training_allowed=False,
        new_source_pre_numeric_allowed=False, new_native_reads_allowed=False,
        new_generator_fits=0, new_M8=0, old_results_and_stops_preserved=True)
