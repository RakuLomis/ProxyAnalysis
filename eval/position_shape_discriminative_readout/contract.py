"""PSD1 metadata-only pilot registration from completed PAD/PCV/PTP producers.

No model tensor, kernel, training table or query numerical column is decoded
here.  Expected hashes come from existing authenticated contracts/complete
receipts.  The report-stage mutable PAD cost-ledger mismatch is not inherited
as scientific authority; its historical record stays untouched.
"""
from common import *
import common

PAD_REPORT_SHA = '585fdbdb04adf7c5782d6d9bd3a095f6173abd45001f96b8ec4389b7244c1d37'
PILOT_IDS = (
    'main/f0/shadowsocks/G0/outer', 'main/f0/vless/G1/outer',
    'main/f0/trojan/G2/outer', 'main/f0/vmess/G0/outer',
    'main/f0/shadowsocks/G1/outer', 'main/f0/vless/G2/outer',
)
OLD_ALIAS = {'P-NONE-LR': 'PP', 'P-ID-LR': 'ID-LOCAL4',
             'P-MARG-LR': 'MARG-LOCAL4', 'RR-LR': 'RR',
             'S-LR': 'S', 'L-P-OLD-LR': 'L-P'}


def _primary():
    candidate = 'R-ID-RFF'
    def difference(name, reference):
        return dict(name=name, terms={candidate: 1., reference: -1.})
    position_lr = {'R-ID-LR': 1., 'R-NONE-LR': -1., 'P-ID-LR': -1., 'P-NONE-LR': 1.}
    position_rff = {'R-ID-RFF': 1., 'R-NONE-RFF': -1., 'P-ID-RFF': -1., 'P-NONE-RFF': 1.}
    three = dict(position_rff)
    three.update({key: -value for key, value in position_lr.items()})
    return [difference('C1-shape-at-R-RFF', 'R-NONE-RFF'),
        dict(name='C2-position-shape-LR', terms=position_lr),
        dict(name='C3-position-shape-RFF', terms=position_rff),
        dict(name='C4-readout-shape-at-R', terms={'R-ID-RFF': 1., 'R-NONE-RFF': -1.,
                                               'R-ID-LR': -1., 'R-NONE-LR': 1.}),
        dict(name='C5-three-factor-interaction', terms=three),
        difference('C6-ID-vs-MARG', 'R-MARG-RFF'),
        difference('C7-LOCAL4-vs-LIN', 'R-LIN-ID-RFF'),
        difference('C8-instance-target-vs-GroupTarget', 'R-GT-ID-RFF'),
        difference('C9-vs-RR-RFF', 'RR-RFF'),
        difference('C10-vs-S-RFF', 'S-RFF'),
        difference('C11-vs-old-L-P', 'L-P-OLD-LR')]


def _settings(cfg):
    require(cfg['experiment'] == 'PSD1' and cfg['version'] == 'PSD1-pilot-v1'
            and cfg['arms'] == ARMS and cfg['LR_arms'] == LR_ARMS and cfg['RFF_arms'] == RFF_ARMS,
            'PSD1 immutable rule/readout settings')
    require(cfg['frequency_seeds'] == list(SEEDS) and cfg['kappas'] == list(KAPPAS)
            and cfg['frequency_pairs'] == 32 and cfg['lambda_F_divisor'] == 167
            and cfg['primary_family'] == _primary() and cfg['family'] == 11,
            'PSD1 immutable frequency, penalty and eleven-test policy')
    require(cfg['pilot_activity_seconds'] == 3600. and cfg['closeout_reserve_seconds'] == 120.
            and cfg['full_authorized'] is False and cfg['H_reads_allowed'] is False
            and cfg['H_pre_allowed'] is False and cfg['target_U_training_allowed'] is False
            and cfg['source_query_pre_allowed'] is False
            and cfg['no_new_kernel'] and cfg['no_new_M8_generation'] and cfg['no_new_Ridge_head'],
            'PSD1 unchanged one-hour pilot capabilities and frozen generators')
    require(cfg['formal_new_classifiers'] == 2040 and cfg['source_selection_new_classifiers'] == 2160
            and cfg['formal_endpoints'] == 2460 and cfg['formal_prediction_rows'] == 59040
            and cfg['pilot_role_ids'] == list(PILOT_IDS) and len(cfg['pilot_source_ids']) == 12,
            'PSD1 fixed scientific matrix and pilot membership')


def _resume(cfg):
    """Accept an explicit retained source-handoff chain, never edit the old contract."""
    _settings(cfg)
    original = ROOT/cfg['source_manifest']
    checked(original, cfg['source_manifest_sha256'], 'PSD1 retained initial source manifest')
    current = Path(common.SOURCE_MANIFEST)
    if rel(current) == rel(original):
        require(sha(current) == cfg['source_manifest_sha256'], 'PSD1 unchanged executing source')
        return cfg
    handoff = read(OUT/'source-handoff.json')
    require(handoff['path'] == rel(current) and handoff['sha256'] == sha(current),
            'PSD1 current launcher/worker source-handoff identity')
    node, found, visited = handoff, False, set()
    for _ in range(32):
        if node is None:
            break
        require(node['path'] not in visited, 'PSD1 source handoff cycle denied')
        visited.add(node['path']); path = ROOT/node['path']
        checked(path, node['sha256'], 'PSD1 retained source-handoff member')
        manifest = read(path)
        if rel(path) == rel(original):
            require(node['sha256'] == cfg['source_manifest_sha256'], 'PSD1 original source chain anchor')
            found = True; break
        if manifest.get('changed_files'):
            require(isinstance(manifest.get('reason'), str) and manifest['reason'].strip(),
                    'PSD1 changed source requires explicit recorded engineering reason')
        node = manifest.get('previous')
    require(found, 'PSD1 source revision must retain initial contract source anchor')
    write(OUT/'manifests'/('resume-source-'+str(time.time_ns())+'.json'), dict(passed=True,
        initial_manifest=rel(original), initial_sha256=cfg['source_manifest_sha256'],
        executing_manifest=rel(current), executing_sha256=sha(current),
        source_chain_members=len(visited), scientific_settings_unchanged=True,
        old_contract_rewritten=False, old_stops_preserved=True))
    return cfg


def contract():
    return common.contract()


def _digest(value):
    digest = value.get('sha256') if isinstance(value, dict) else value
    require(isinstance(digest, str) and len(digest) == 64, 'PSD1 typed SHA256 authority')
    return digest


def _denied_legacy(key):
    lower = str(key).lower().replace('\\', '/')
    name = lower.rsplit('/', 1)[-1]
    return ('target-u' in lower or '/heldout-visits/' in lower
            or '/packages/h/' in lower or name.startswith(('h-', 'h_'))
            or any(part in lower for part in ['/predictions/', '/statistics/', '/scores/']))


def _roles(roles, source):
    require(len(roles) == 60 and len(source) == 120, 'PSD1 sixty roles and 120 source tasks')
    outer = {r['id']: r for r in roles}
    require(len(outer) == 60 and len({s['id'] for s in source}) == 120,
            'PSD1 unique immutable role identities')
    for r in roles:
        require(r['kind'] == 'outer' and len(r['train_contents']) == 24
                and len(r['validation_contents']) == 6 and len(r['C_contents']) == 16
                and len(r['U_contents']) == 8 and len(r['sources']) == 3,
                'PSD1 original formal membership')
        require(set(r['C_contents']).isdisjoint(r['U_contents'])
                and set(r['C_contents']) | set(r['U_contents']) == set(r['train_contents'])
                and set(r['train_contents']).isdisjoint(r['validation_contents']),
                'PSD1 formal C/U/H content partition')
        require(r['missing'] == MASKS[r['group']] and float(r['ptp_t']) in (0., .25, 1., 4.),
                'PSD1 fixed masking and historical source-selected t')
        ss = [s for s in source if s['parent_role_id'] == r['id']]
        require(len(ss) == 2 and {int(s['inner_index']) for s in ss} == {0, 1},
                'PSD1 exactly two original source tasks per formal role')
    for s in source:
        require(s['kind'] == 'source' and s['parent_role_id'] in outer,
                'PSD1 source task has certified parent role')
        p = outer[s['parent_role_id']]
        require(s['role_target'] == s['excluded_deployment'] == p['target']
                and s['query_deployment'] == s['target'] and s['target'] in p['sources']
                and set(s['sources']) == set(p['sources']) - {s['target']},
                'PSD1 source role_target/query_deployment semantic identity')
        require(s['missing'] == p['missing'] and len(s['train_contents']) == 18
                and len(s['validation_contents']) == 6 and len(s['C_contents']) == 12
                and len(s['U_contents']) == 6 and len(s['sources']) == 2,
                'PSD1 original source masking and dimensions')
        require(set(s['train_contents']).isdisjoint(s['validation_contents'])
                and set(s['train_contents']) | set(s['validation_contents']) == set(p['train_contents'])
                and (set(s['train_contents']) | set(s['validation_contents'])).isdisjoint(p['validation_contents']),
                'PSD1 source train/query closed inside outer training contents')
        require(set(s['C_contents']).isdisjoint(s['U_contents'])
                and set(s['C_contents']) | set(s['U_contents']) == set(s['train_contents']),
                'PSD1 source training C/U partition')
    return outer


def register():
    guard()
    path = OUT/'manifests/contract.json'
    if fs(path.with_name('seal.json')).exists():
        return _resume(contract())
    require(not fs(path).exists(), 'PSD1 unsealed contract requires explicit inspection')
    guard()
    report_path = PAD/'full/reports/complete.json'
    checked(report_path, PAD_REPORT_SHA, 'Previously completed PAD1 report receipt anchor')
    report = read(report_path)
    require(report.get('passed') is True and report.get('full_experiment_complete') is True,
            'PSD1 accepted PAD complete scientific parent')
    model_path = PAD/'full/models-complete.json'
    checked(model_path, report['aggregate_inputs'][rel(model_path)], 'PAD immutable models barrier')
    pad_models = read(model_path)
    require(pad_models['passed'] and pad_models['roles'] == 60
            and pad_models['endpoints'] == 2580, 'PSD1 PAD full endpoint inventory')
    full_path = PAD/'manifests/full-recovery-contract.json'
    checked(full_path, pad_models['contract_sha256'], 'PAD models bind full recovery contract')
    full = read(full_path)
    parent_path = ROOT/full['inherited_contract']['path']
    checked(parent_path, full['inherited_contract']['sha256'], 'PAD full binds original pilot contract')
    base = read(parent_path)
    require(base['roles'] == full['roles'] and len(base['roles']) == 60,
            'PSD1 original sixty-role source is unchanged')
    # Keep only prior authorities with no actual-H/target-U numerical route.
    fixed = {key: _digest(value) for key, value in base['fixed'].items()
             if not _denied_legacy(key)}
    inventory = []

    def add(p, expected, authority, verify=None):
        p = Path(p); key = rel(p); expected = _digest(expected)
        require(not _denied_legacy(key), 'PSD1 inventory refuses deferred/forbidden historical payload: '+key)
        require(key not in fixed or fixed[key] == expected, 'PSD1 producer hash conflict: '+key)
        if verify is None:
            verify = p.suffix.lower() in {'.json', '.py', '.md'}
        if verify:
            checked(p, expected, authority)
        fixed[key] = expected
        inventory.append(dict(path=key, sha256=expected, authority=authority,
                              payload_verified=bool(verify), metadata_only=p.suffix.lower() == '.json'))
        return expected

    def member_receipt(p, expected, authority, *, all_members=False):
        add(p, expected, authority, True)
        value = read(p)
        require(value.get('passed') is True, 'PSD1 old producer not accepted: '+rel(p))
        if all_members:
            for key, digest in value.get('files', {}).items():
                if not _denied_legacy(key):
                    add(ROOT/key, digest, 'direct member of '+rel(p), False)
        return value

    add(report_path, PAD_REPORT_SHA, 'Observed completed PAD report receipt', True)
    add(model_path, report['aggregate_inputs'][rel(model_path)], 'PAD scientific model barrier', True)
    add(full_path, pad_models['contract_sha256'], 'PAD full scientific contract', True)
    add(parent_path, full['inherited_contract']['sha256'], 'PAD inherited scientific contract', True)
    ptp_path = PTP/'manifests/contract.json'
    add(ptp_path, fixed[rel(ptp_path)], 'PAD inherited PTP contract', True)
    ptp = read(ptp_path)
    mgd_path = MGD/'manifests/contract.json'
    add(mgd_path, fixed[rel(mgd_path)], 'PAD inherited MGD scientific contract', True)
    mgd = read(mgd_path)
    # MGD authenticated PTP's original frozen execution source.  Those source
    # entries are not all copied into CMB/PCV/PAD's narrower input inventory.
    # Resolve the already recorded expected digest through that contract,
    # rather than self-certifying the current coordinates.py bytes.
    for code in ['eval/paired_prototype_transfer/coordinates.py']:
        require(code in mgd['fixed'], 'MGD prior frozen PTP source authority')
        add(ROOT/code, mgd['fixed'][code], 'MGD authenticated original PTP coordinate source', True)
    roles = [dict(r) for r in base['roles']]
    source = [dict(s) for s in ptp['source_tasks']]
    require(roles == ptp['roles'], 'PSD1 PAD/PTP role membership identity')
    _roles(roles, source)
    packages = {key: {name: dict(value) for name, value in values.items()
                      if not _denied_legacy(value.get('path', ''))}
                for key, values in base['packages'].items()}
    for r in roles + source:
        guard()
        names = ['source-post', 'C-post']
        names += ['source-pre'] if r['kind'] == 'outer' else ['source-query-post', 'source-query-label']
        entries = packages.setdefault(r['id'], {})
        for name in names:
            entry = dict(ptp['packages'][r['id']][name])
            payload = ROOT/entry['path']; side = payload.with_suffix('.package.json')
            require(rel(payload) in ptp['fixed'] and rel(side) in ptp['fixed'],
                    'PSD1 source package already certified by PTP')
            add(side, ptp['fixed'][rel(side)], 'PTP exact scoped package metadata', True)
            add(payload, ptp['fixed'][rel(payload)], 'PTP exact scoped package payload', False)
            meta = read(side)
            require(meta['role_id'] == r['id'] and meta['kind'] == name
                    and meta['sha256'] == entry['sha256'] == fixed[rel(payload)],
                    'PSD1 scoped package role/kind/hash')
            expected_rows = (288 if name in {'source-post', 'source-pre'} else 64) if r['kind'] == 'outer' else (
                            144 if name == 'source-post' else 48 if name == 'C-post' else 24)
            require(meta['rows'] == expected_rows, 'PSD1 scoped package expected row count')
            entry.update(metadata_path=rel(side), metadata_sha256=fixed[rel(side)], columns=meta['columns'])
            entries[name] = entry

    pcv_models_path = PCV/'full/models-complete.json'
    pcv_models = member_receipt(pcv_models_path, fixed[rel(pcv_models_path)], 'PAD-bound PCV full models')
    require(pcv_models['roles'] == 60 and pcv_models['endpoints'] == 720, 'PCV original complete matrix')
    registry = {(e.get('role_id', e.get('rid')), e['arm']): e for e in pad_models['endpoint_registry']}
    reuse, mgd_materials, corrections = {}, {}, {}
    for index, r in enumerate(roles, 1):
        guard(); rid = r['id']; reuse[rid] = {}; corrections[rid] = {}
        # MGD per-role caches were already bound in the PAD inherited inventory.
        mg_marker = MGD/'materials'/rid/'complete.json'
        mm = member_receipt(mg_marker, fixed[rel(mg_marker)], 'PAD-certified MGD material cache', all_members=True)
        require(mm['role_id'] == rid and mm['new_generator_calls'] == 0, 'MGD frozen material role')
        mp = MGD/'materials'/rid/'bundle.pt'
        mgd_materials[rid] = dict(path=rel(mp), metadata_path=rel(mp.with_suffix('.json')),
                                  sha256=fixed[rel(mp)], complete_path=rel(mg_marker))
        # PCV role completion binds the saved q/d and original PP row join.
        pc_marker = PCV/'models'/rid/'complete.json'
        pm = member_receipt(pc_marker, pcv_models['files'][rel(pc_marker)],
                            'PCV global model seal binds role diagnostics')
        require(pm['role_id'] == rid and pm['new_head_fits'] == 0, 'PCV frozen diagnostic role')
        for short, old in [('LIN', 'PC-LIN'), ('LOCAL4', 'PC-LOCAL4'), ('GT', 'PC-LOCAL4-GT')]:
            p = PCV/'materials'/rid/(old+'-diagnostics.pt'); side = p.with_suffix('.json')
            add(p, pm['files'][rel(p)], 'PCV completed saved centered correction', False)
            add(side, pm['files'][rel(side)], 'PCV centered correction metadata', True)
            meta = read(side)
            require(meta['role_id'] == rid and meta['arm'] == old and meta['training_only'] is True
                    and meta['sha256'] == fixed[rel(p)], 'PSD1 frozen correction metadata identity')
            value = dict(path=rel(p), metadata_path=rel(side), sha256=fixed[rel(p)],
                         complete_path=rel(pc_marker), old_arm=old)
            for alias in (short, HEAD_NAMES[short], old):
                corrections[rid][alias] = dict(value)
        for new, old in OLD_ALIAS.items():
            entry = dict(registry[(rid, old)]); p = ROOT/entry['path']
            side = ROOT/entry.get('metadata_path', entry.get('metadata'))
            add(p, entry['sha256'], 'PAD frozen original endpoint inventory', False)
            add(side, pad_models['files'][rel(side)], 'PAD frozen endpoint metadata', True)
            meta = read(side); op = meta['optimizer']
            require(meta['role_id'] == rid and meta['sha256'] == entry['sha256'] and op['accepted']
                    and op['dimensions'] == 167 and op['max_gradient'] <= 1e-5
                    and op['objective_replay_error'] < 1e-10 and op['gradient_replay_error'] < 1e-10
                    and float(op['t']) == float(r['ptp_t']), 'PSD1 reusable LR original acceptance')
            entry.update(arm=new, old_arm=old, metadata_path=rel(side), metadata=rel(side))
            reuse[rid][new] = entry
        rp = MGD/'fits'/rid/'RP.pt'; side = rp.with_suffix('.json')
        add(rp, fixed[rel(rp)], 'Previously bound MGD RP LR endpoint', False)
        add(side, fixed[rel(side)], 'Previously bound MGD RP metadata', True)
        meta = read(side); op = meta['optimizer']
        require(meta['role_id'] == rid and meta['arm'] == 'RP' and meta['accepted'] and op['accepted']
                and meta['sha256'] == fixed[rel(rp)] and float(meta['t']) == float(r['ptp_t'])
                and op['dimensions'] == 167 and op['max_gradient'] <= 1e-5
                and op['objective_replay_error'] < 1e-10 and op['gradient_replay_error'] < 1e-10,
                'PSD1 RP old endpoint metadata acceptance')
        reuse[rid]['R-NONE-LR'] = dict(path=rel(rp), metadata_path=rel(side), metadata=rel(side),
            sha256=fixed[rel(rp)], role_id=rid, arm='R-NONE-LR', old_arm='RP')
        # The original L-P risk requires its frozen M8, but no new generation.
        view = CC1/'views'/rid/'CC-P-V.parquet'; vs = view.with_suffix('.json')
        for p in (view, vs):
            require(rel(p) in ptp['fixed'], 'L-P original view already certified by PTP')
            add(p, ptp['fixed'][rel(p)], 'Original CC1 L-P view and sidecar', p.suffix == '.json')
        # Verify the three required final head metadata chains, not every history DAG.
        final = next(s for s in base['scope_dag'][rid]['heads'] if s['kind'] == 'final')
        head = base['head_assets'][rid][final['id']]
        hm = member_receipt(ROOT/head['complete_path'], fixed[head['complete_path']],
                            'PCV certified final frozen-head producer')
        require(hm['role_id'] == rid and hm['scope_id'] == final['id'] and hm['heads'] == 10,
                'PSD1 final frozen head scope identity')
        logs_path = ROOT/head['logs_path']
        add(logs_path, fixed[rel(logs_path)], 'Frozen head original risk acceptance', True)
        logs = read(logs_path)
        wanted = set(HEAD_NAMES.values()); selected = [v for v in logs['heads'] if v['arm'] in wanted]
        require(logs['passed'] and len(selected) == 3
                and all(v['passed'] and v['gradient_max'] <= 1e-8
                        and v['equation_relative_error'] <= 1e-10
                        and v['gradient_replay_error'] <= 1e-10 for v in selected),
                'PSD1 original LIN/LOCAL4/GT head acceptance unchanged')
        if index % 10 == 0:
            progress('P0_metadata_inventory', roles=index, total=60, tensors_loaded=0)

    for code in ['eval/context_conditional_channel/numeric.py',
                 'eval/role_asymmetric_transfer_v1/solver_v4.py',
                 'eval/paired_prototype_transfer/coordinates.py',
                 'eval/conditional_mean_bias/context_basis.py',
                 'eval/conditional_mean_bias/bias_head.py']:
        require(code in fixed, 'PSD1 frozen mathematics has previous authority: '+code)
        add(ROOT/code, fixed[code], 'Certified unchanged old numerical/prediction mathematics', True)
    pilot_source = [s['id'] for s in source if s['parent_role_id'] in PILOT_IDS]
    require(set(PILOT_IDS) <= {r['id'] for r in roles} and len(pilot_source) == 12,
            'PSD1 six fixed formal roles and twelve source scopes')
    unavailable = []
    for r in roles:
        for s in base['scope_dag'][r['id']]['heads']:
            if s['kind'] != 'final':
                unavailable.append(dict(role_id=r['id'], scope_id=s['id'], scope_kind=s['kind'],
                    exact_PP_position_available=False, exact_RP_position_available=False,
                    absolute_metric_status='NA_no_scope_position_asset',
                    baseline_available='unshifted_M8', complete_target_classes=4 if s['kind'] == 'content' else 1,
                    new_generation_permitted=False, full_C_shift_used=False))
    require(len(unavailable) == 480 and sum(len(v) for v in reuse.values()) == 420,
            'PSD1 complete reuse and strict position-availability inventory')
    cfg = dict(base)
    cfg.update(experiment='PSD1', version='PSD1-pilot-v1', plan_sha256=sha(PLAN),
        authorization='User authorized independent one-hour cumulative P0/P1 only; three RFF seeds and three kappas; full run awaits confirmation',
        fixed=fixed, roles=roles, source_tasks=source, packages=packages,
        reuse_endpoints=reuse, mgd_materials=mgd_materials, pcv_corrections=corrections,
        pilot_role_ids=list(PILOT_IDS), pilot_source_ids=pilot_source,
        arms=ARMS, LR_arms=LR_ARMS, RFF_arms=RFF_ARMS, old_LR_arms=OLD_LR_ARMS,
        old_arms=OLD_LR_ARMS, new_arms=NEW_LR_ARMS+RFF_ARMS,
        material_arms=BASE_MATERIALS+['RR', 'S'], head_names=HEAD_NAMES,
        primary_candidate='R-ID-RFF', primary_family=_primary(), family=11,
        bootstrap_draws=10000, bootstrap_seed=20261027, primary_coverage=1-.05/11,
        attachment_sha256='4942805367eaaa4f92843897e7d2d7da65ae049c5dc0b7942a0cfa832f9a1e02',
        frequency_seeds=list(SEEDS), kappas=list(KAPPAS), frequency_pairs=32,
        rff_dimensions=64, readout_dimensions=231, lambda_F_divisor=167,
        role_t_policy='unchanged historical source-selected parent-role ptp_t',
        kappa_selection='role own two source tasks; RR/S equal U-query CE averaged across all three seeds',
        kappa_tie_tolerance=1e-12, kappa_tie_policy='larger',
        pilot_activity_seconds=3600., closeout_reserve_seconds=120.,
        full_authorized=False, full_activity_seconds=None, H_reads_allowed=False,
        H_pre_allowed=False, target_U_training_allowed=False, source_query_pre_allowed=False,
        source_query_capability='exact registered source-post after candidate seal; labels after all candidate predictions',
        new_generator=False, no_new_kernel=True, no_new_M8_generation=True, no_new_Ridge_head=True,
        formal_endpoints=2460, formal_prediction_rows=59040, formal_new_classifiers=2040,
        source_selection_new_classifiers=2160, full_new_classifiers=4200, reused_classifiers=420,
        pilot_source_fits=216, pilot_formal_new_fits=204, pilot_reused_endpoints=42,
        old_results_preserved=True, old_stops_preserved=True, historical_audit_gaps_retained=True,
        scope_PP_shift_available=False, scope_RP_shift_available=False,
        absolute_scope_position_status='NA_no_scope_position_asset',
        source_manifest=rel(common.SOURCE_MANIFEST), source_manifest_sha256=sha(common.SOURCE_MANIFEST),
        parent_scientific_models=dict(path=rel(model_path), sha256=fixed[rel(model_path)]),
        parent_report=dict(path=rel(report_path), sha256=PAD_REPORT_SHA),
        parent_contract=dict(path=rel(parent_path), sha256=fixed[rel(parent_path)]))
    _settings(cfg)
    write(OUT/'manifests/inventory.json', dict(passed=True, metadata_only=True, authorities=inventory,
        prior_certified_input_count=len(fixed), roles=60, source_tasks=120, reusable_LR=420,
        correction_scopes=180, actual_H_reads=0, target_U_training_numeric_reads=0,
        kernel_tensors_loaded=0, model_tensors_loaded=0, historical_mutable_ledger_not_recertified=True))
    write(OUT/'manifests/scope-position-availability.json', dict(passed=True, scopes=unavailable,
        absolute_PP_RP_reconstruction=False, no_new_generation=True))
    write(OUT/'manifests/role-registry.json', dict(roles=roles, source_tasks=source,
        pilot_role_ids=list(PILOT_IDS), pilot_source_ids=pilot_source))
    write(path, cfg)
    write(path.with_name('seal.json'), dict(passed=True, sha256=sha(path)))
    write(OUT/'manifests/P0-complete.json', dict(passed=True, roles=60, source_tasks=120,
        reusable_LR=420, correction_scopes=180, metadata_only=True, actual_H_reads=0,
        target_U_training_numeric_reads=0, full_authorized=False))
    return contract()
