"""Independent, frozen read-only CMB1 pilot support and risk review.

This script is intentionally outside the active CMB1 CODE directory.  It does
not fit a model, create a kernel, generate a view or access actual H/target U.
The caller must wait for the pilot process to exit before using its ledger.
"""
import time as _time
_STARTED = _time.perf_counter()
from pathlib import Path as _Path
import sys as _sys
_sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / 'conditional_mean_bias'))
from common import *
import scopes
import context_basis
import bias_head
import raw_views
import material
import numeric


VERSION = 'CMB1-independent-support-risk-review-v1'
DIRECTORY = OUT / 'verification/pilot-support-review'
STAGE = 'P1_independent_support_risk_review_v1'
_TAIL_START = None


def _freeze():
    script = Path(__file__).resolve()
    marker = DIRECTORY / 'source.json'
    current = sha(script)
    parent = read(OUT / 'manifests/execution-code-active.json')
    if marker.exists():
        info = read(marker)
        require(info['script_sha256'] == current and info['active_CMB1_source'] == parent,
                'Independent review source/parent changed; no silent revision')
        checked(ROOT / info['snapshot'], info['snapshot_sha256'], 'Independent review frozen source')
        return info
    snapshot = writable(DIRECTORY / 'source-snapshot.py')
    require(not fs(snapshot).exists(), 'Unsealed independent source snapshot')
    shutil.copyfile(script, fs(snapshot))
    require(sha(snapshot) == current, 'Independent review source snapshot identity')
    result = dict(version=VERSION, script=rel(script), script_sha256=current,
                  snapshot=rel(snapshot), snapshot_sha256=sha(snapshot),
                  active_CMB1_source=parent, main_CODE_unchanged=True,
                  interpretation='Additional read-only evidence, not a new training or selection stage')
    write(marker, result)
    return result


def _weights(n):
    require(n > 0, 'Positive parent support count')
    return torch.full((n,), 1. / n, device=device(), dtype=torch.float64)


def _effective(values):
    total = float(values.sum())
    squared = float(values.square().sum())
    return total * total / squared if squared > 0. else 0.


def _content_effective(gate, mass, ids):
    ids = np.asarray(ids).astype(str)
    contents = sorted(set(ids.tolist()))
    parts = torch.stack([(gate[np.flatnonzero(ids == c)] * mass[np.flatnonzero(ids == c)]).sum()
                         for c in contents])
    return _effective(parts), {c: float(parts[i]) for i, c in enumerate(contents)}


def _error_pack(r, scope):
    root = OUT / 'error-packs' / r['id'] / str(scope['id']).replace('/', '_')
    receipt = sealed(root / 'complete.json')
    require(receipt['role_id'] == r['id'] and receipt['scope_id'] == scope['id']
            and receipt['train_contents'] == sorted(scope['train_contents']),
            'Accepted error-pack role/scope identity')
    return artifact(root / 'errors.pt')


def _head_set(scope):
    directory = OUT / 'heads' / scope['id']
    marker = sealed(directory / 'complete.json')
    require(marker['scope_id'] == scope['id'] and marker['heads'] == 10,
            'Accepted ten-head set required')
    models, logs = artifact(directory / 'models.pt'), read(directory / 'logs.json')
    require(set(models) == set(NEW_ARMS) and logs['passed'], 'Ten fixed head identities')
    return models, {row['arm']: row for row in logs['heads']}


def _support(r, scope, models, packs, error_pack):
    summary, gates, parents = [], [], []
    for arm in NEW_ARMS:
        guard()
        model = models[arm]
        relation = arm[0]
        source = packs[relation]
        labels = truths(source['meta'])
        training_meta = pd.DataFrame(error_pack['meta' + relation])
        training_q, training_mass = error_pack['q' + relation], error_pack['mass']
        require(torch.equal(model['basis']['training_q'], training_q)
                and torch.equal(model['basis']['mass'], training_mass),
                'Support basis fits exactly the certified current C input scope')
        trained_support = context_basis.support(model['basis'], training_q)
        for label in r['missing']:
            take = np.flatnonzero(labels == int(label))
            meta = source['meta'].iloc[take].reset_index(drop=True)
            q = source['q'][take]
            require(len(q) == 48 and meta.groupby('protocol').size().eq(16).all()
                    and meta.groupby(['protocol', 'content_id']).size().eq(4).all(),
                    'U source support requires deployment/content/repetition equal parents')
            result = context_basis.support(model['basis'], q)
            below, above = result['below'], result['above']
            outside = below | above
            distance = result['nearest_training_distance']
            row = dict(role_id=r['id'], target=r['target'], arm=arm,
                       U_label=int(label), U_business=LABELS[int(label)],
                       parents=48, distinct_source_contents=int(meta.content_id.nunique()),
                       below_fraction=below.to(torch.float64).mean(0).cpu().tolist(),
                       above_fraction=above.to(torch.float64).mean(0).cpu().tolist(),
                       outside_fraction=outside.to(torch.float64).mean(0).cpu().tolist(),
                       any_outside_fraction=float(outside.any(1).to(torch.float64).mean()),
                       nearest_distance_mean=float(distance.mean()),
                       nearest_distance_P90=float(torch.quantile(distance, .9)),
                       nearest_distance_max=float(distance.max()),
                       query_clipped=False, fitted_C_parents=len(training_q),
                       support_is_descriptive_not_qualification=True,
                       numerical_kind=model['kind'], CONST_alias=model['basis']['alias_CONST'])
            if 'gates' in result:
                source_gate = result['gates']
                train_gate = trained_support['gates']
                row['mean_local_gate'] = source_gate.mean(0).cpu().tolist()
                for expert in range(source_gate.shape[1]):
                    sw = _weights(len(q))
                    sg, tg = source_gate[:, expert], train_gate[:, expert]
                    source_content_ess, source_mass = _content_effective(sg, sw, meta.content_id)
                    train_content_ess, train_mass = _content_effective(tg, training_mass,
                                                                         training_meta.content_id)
                    gates.append(dict(role_id=r['id'], target=r['target'], arm=arm,
                        U_label=int(label), U_business=LABELS[int(label)], expert=expert,
                        mean_source_gate=float((sw * sg).sum()),
                        mean_training_C_gate=float((training_mass * tg).sum()),
                        source_parent_ESS=_effective(sw * sg), training_C_parent_ESS=_effective(training_mass * tg),
                        source_content_ESS=source_content_ess, training_C_content_ESS=train_content_ess,
                        source_content_gate_mass=source_mass, training_C_content_gate_mass=train_mass,
                        expert_has_protocol_semantics=False))
            else:
                row['mean_local_gate'] = None
            summary.append(row)
            for j in range(len(q)):
                parents.append(dict(role_id=r['id'], target=r['target'], arm=arm,
                    U_label=int(label), visit_token=str(meta.iloc[j].visit_token),
                    source_deployment=str(meta.iloc[j].protocol), content_id=str(meta.iloc[j].content_id),
                    q_raw=q[j].cpu().tolist(), below=below[j].cpu().tolist(), above=above[j].cpu().tolist(),
                    nearest_C_context_distance=float(distance[j]),
                    gates=None if 'gates' not in result else result['gates'][j].cpu().tolist()))
    return summary, gates, parents


def _risks(r, models, base, packs):
    records = []
    sealed(OUT / 'models' / r['id'] / 'complete.json')
    for arm in NEW_ARMS:
        guard()
        path = OUT / 'models' / r['id'] / (arm + '.pt')
        meta, model = read(path.with_suffix('.json')), artifact(path)
        require(meta['optimizer']['accepted'] and meta['role_id'] == r['id'] and meta['arm'] == arm,
                'Original accepted classifier endpoint identity')
        require(float(meta['t']) == float(r['ptp_t']) and torch.equal(model['mu'], base['mu'])
                and torch.equal(model['scale'], base['scale']), 'Accepted classifier t and post coordinates')
        m = material.build(r, arm, models[arm], base, packs)
        theta = torch.cat([model['weight'], model['bias'][:, None]], 1)
        _, _, audit = numeric.audit(theta, m['x'], m['y'], m['mass'], r['ptp_t'])
        difference = abs(audit['objective'] - meta['optimizer']['objective'])
        gradient_difference = abs(audit['max_gradient'] - meta['optimizer']['max_gradient'])
        require(audit['max_gradient'] <= 1e-5 and difference < 1e-10
                and gradient_difference < 1e-10, 'Independent final classifier original risk/gradient')
        records.append(dict(role_id=r['id'], target=r['target'], arm=arm,
            objective_saved=meta['optimizer']['objective'], objective_replay_difference=difference,
            gradient_saved=meta['optimizer']['max_gradient'], gradient_max_difference=gradient_difference,
            model_sha256=sha(path), original_material_reconstructed_without_generation=True,
            new_fit=False, **audit))
    return records


def _head_audits(r):
    records = []
    for scope in [scopes.final_scope(r), *scopes.pilot_scopes(r)]:
        pack = _error_pack(r, scope)
        models, saved = _head_set(scope)
        for arm in NEW_ARMS:
            guard()
            model = models[arm]
            relation = arm[0]
            q, mass = pack['q' + relation], pack['mass']
            target_name = 'errorPGT' if arm.endswith('-GroupTarget') else 'error' + relation
            target = pack[target_name]
            require(torch.equal(model['basis']['training_q'], q)
                    and torch.equal(model['basis']['mass'], mass), 'Accepted head q/mass current error pack')
            psi = context_basis.transform(model['basis'], q)
            # This differentiates only a saved parameter vector for independent
            # stationarity verification. No update, fit or lambda search occurs.
            audit = bias_head._audit(psi, target, mass, model['eta'], model['theta'], model['penalty'])
            difference = abs(audit['original_objective'] - saved[arm]['original_objective'])
            require(difference <= 1e-10 and model['penalty'] == saved[arm]['penalty'],
                    'Independent accepted head same target/penalty/objective')
            records.append(dict(role_id=r['id'], target=r['target'], scope_id=scope['id'],
                scope_kind=scope['kind'], arm=arm, penalty=model['penalty'],
                objective_replay_difference=difference, new_fit=False, **audit))
    return records


def _table(rows, columns):
    def value(x):
        if isinstance(x, (float, np.floating)):
            return f'{float(x):.6g}'
        return str(x).replace('|', '\\|')
    text = ['| ' + ' | '.join(columns) + ' |', '| ' + ' | '.join(['---']*len(columns)) + ' |']
    text.extend('| ' + ' | '.join(value(row.get(c)) for c in columns) + ' |' for row in rows)
    return '\n'.join(text) + '\n'


def _recovery_evidence():
    handoff = []
    for path in sorted((OUT / 'verification').glob('recovery-*.json')):
        item = read(path)
        if item.get('source_handoff_gap_retained'):
            require(item.get('passed') is True, 'Independent numeric handoff recovery must be accepted')
            handoff.append(dict(path=rel(path), sha256=sha(path),
                source_handoff_gap_retained=True, reason=item.get('reason'),
                rows_replayed=sum(r.get('rows', 0) for r in item.get('records', [])),
                new_generation=item.get('new_generation'), new_Ridge=item.get('new_Ridge')))
    recovered = []
    for path in sorted((OUT / 'kernels').rglob('path-recovery.json')):
        item = read(path)
        require(item.get('passed') is True and item.get('old_stop_and_directory_preserved') is True,
                'Long-path source recovery remains evidence, not rewritten history')
        recovered.append(dict(path=rel(path), sha256=sha(path),
            copied_centers=len(item.get('copied_centers', [])),
            unsaved_centers=len(item.get('unserialized_centers', [])),
            interrupted_compute_cost_requires_original_stop_ledger=item.get(
                'interrupted_compute_cost_requires_original_stop_ledger'),
            prior_unsaved_computation_not_reusable=item.get('prior_unsaved_computation_not_reusable')))
    accepted = [read(p) for p in sorted((OUT / 'kernels').rglob('complete.json'))]
    require(all(m.get('passed') for m in accepted), 'All reviewed accepted pool receipts passed')
    cfg = contract()
    pilots = set(cfg['pilot_role_ids'])
    sizes = {}
    for name in ['C-paired', 'source-pre-flow']:
        sizes[name] = dict(pilot_max_rows=max(cfg['packages'][rid][name]['rows'] for rid in pilots),
                          all_roles_max_rows=max(v[name]['rows'] for v in cfg['packages'].values()))
    return dict(source_handoff=handoff, path_recovery=recovered,
                source_handoff_gap_retained=bool(handoff),
                original_stops_retained=True,
                accepted_logical_centers_expected=4456,
                accepted_complete_pools=len(accepted),
                accepted_logical_centers=sum(m['logical_ridge'] for m in accepted),
                accepted_new_center_fits=sum(m['new_center_fits'] for m in accepted),
                copied_accepted_centers=sum(r['copied_centers'] for r in recovered),
                prior_computed_unsaved_centers=sum(r['unsaved_centers'] for r in recovered),
                P0_metadata_input_sizes=sizes)


def _report(support_rows, gate_rows, risks, head_rows, started, recovery):
    body = '# CMB1先导补充：入口支持范围、局部门控覆盖与独立原风险复核\n\n'
    body += ('本文件为P0/P1完成后的独立只读补充，不重写主工程报告，不修改分类器、修正器、生成器或资格门。'
             '只使用已保存合法C上下文/误差包及合法源pre/M8；未读取H、实际目标U训练数值或新业务真值。\n\n')
    body += (f'固定四角色、十方法、各两U业务形成{len(support_rows)}条支持摘要和3,840条父访问角色记录；'
             '后者不是3,840次不同访问。40个最终LR与120个保存修正头均仅重放原风险，没有新增拟合。\n\n')
    body += '## 支持范围\n\nq坐标依次为log1p(F)、log1p(total_U)、零下行比例。距离是修正器当前C训练尺度内的最近父上下文距离。\n\n'
    compact = []
    for row in support_rows:
        a = dict(row)
        for j, name in enumerate(['F', 'U', 'p0']):
            a['outside_' + name] = row['outside_fraction'][j]
        compact.append(a)
    body += _table(compact, ['target', 'arm', 'U_business', 'any_outside_fraction',
        'outside_F', 'outside_U', 'outside_p0', 'nearest_distance_mean', 'nearest_distance_P90', 'nearest_distance_max'])
    body += ('\n越过C范围和大距离是外推描述，不是“应删除该访问”的门，也不是误差原因的因果判定。'
             '所有源输入保留，没有按该表重新选择方法、尺度或访问。\n\n')
    body += '## LOCAL门控质量与内容覆盖\n\n'
    body += ('每专家记录E[p]、父访问有效质量数ESS及内容质量ESS。ESS=(sum mass)^2/sum mass²；'
             '它描述软门控集中程度，不是新增独立样本数。专家无已验证协议阶段语义。\n\n')
    body += _table(gate_rows, ['target', 'arm', 'U_business', 'expert', 'mean_source_gate',
        'mean_training_C_gate', 'source_parent_ESS', 'training_C_parent_ESS', 'source_content_ESS', 'training_C_content_ESS'])
    body += '## 独立原风险验收\n\n'
    body += _table(risks, ['target', 'arm', 'objective', 'max_gradient', 'objective_replay_difference',
                           'objective_replay_error', 'gradient_replay_error'])
    body += ('\n120个保存头的原目标/解析梯度/自动微分复核完整记录于verification/pilot-support-review/head-replay.parquet。'
             f'最大头梯度={max(r["gradient_max"] for r in head_rows):.6g}，'
             f'最大头目标重放差={max(r["objective_replay_difference"] for r in head_rows):.6g}。\n\n')
    body += '## 历史停止、源码交接和计算量口径\n\n'
    body += ('路径-only error_packs修订与此前freeze存在交错，独立误差目标重放仅核验数值兼容性，'
             '没有把原源码交接缺口追认成无缺口。本复核保留`source_handoff_gap_retained`及全部旧停止。\n\n')
    body += _table(recovery['source_handoff'], ['path', 'source_handoff_gap_retained',
        'rows_replayed', 'new_generation', 'new_Ridge'])
    body += _table(recovery['path_recovery'], ['path', 'copied_centers', 'unsaved_centers',
        'prior_unsaved_computation_not_reusable', 'interrupted_compute_cost_requires_original_stop_ledger'])
    body += (f'\n本固定先导的{recovery["accepted_logical_centers"]:,}个已接受逻辑中心应区分为'
             f'{recovery["copied_accepted_centers"]}个认证复制中心与'
             f'{recovery["accepted_new_center_fits"]:,}个后续新求解；'
             f'此前首次批量已经计算{recovery["copied_accepted_centers"]+recovery["prior_computed_unsaved_centers"]}个中心，'
             f'其中{recovery["copied_accepted_centers"]}个成功落盘，另'
             f'{recovery["prior_computed_unsaved_centers"]}个未封存不能复用。'
             '因此“后续新求解数”不是整轮实际中心求解工作量；首次中断计算的时间保留在旧停止活动账。'
             '本复核不据接受端点数扣除已经消耗的计算成本。\n\n'
             f'P0元数据规模参考：先导C-paired最大{recovery["P0_metadata_input_sizes"]["C-paired"]["pilot_max_rows"]:,}连接行、'
             f'全60角色最大{recovery["P0_metadata_input_sizes"]["C-paired"]["all_roles_max_rows"]:,}；'
             f'先导source-flow最大{recovery["P0_metadata_input_sizes"]["source-pre-flow"]["pilot_max_rows"]:,}、'
             f'全轮最大{recovery["P0_metadata_input_sizes"]["source-pre-flow"]["all_roles_max_rows"]:,}。这些只能解释先导输入规模覆盖，'
             '不是严格运行时间上界，也不能据此取消全轮预算安全额。\n\n')
    body += (f'本脚本报告生成前实测活动{time.perf_counter()-started:.3f}秒；包括导入与最终收尾的准确累计消耗见主cost-ledger。'
             '本复核不评价正式H分类效力，也不解除完整实验待用户确认的状态。\n')
    target = DOC / 'pilot-support-review.md'
    require(not fs(target).exists(), 'Supplemental report immutable')
    textfile(target, body)
    return target


def review():
    start = time.perf_counter()
    require((OUT / 'stages/P1_engineering_closeout.json').exists()
            and (OUT / 'pilot-completion.json').exists(), 'CMB1 pilot must finish before independent review')
    completion = read(OUT / 'pilot-completion.json')
    require(completion['passed'] and completion['final_LR'] == 40
            and completion['full_experiment_started'] is False, 'Accepted pilot-only completion')
    source = _freeze()
    summaries, gate_rows, parent_rows, risks, head_rows = [], [], [], [], []
    for r in scopes.pilot_roles():
        admission(15.)
        final = scopes.final_scope(r)
        models, _ = _head_set(final)
        errors = _error_pack(r, final)
        b, packs = material.base(r)
        a, g, p = _support(r, final, models, packs, errors)
        summaries.extend(a); gate_rows.extend(g); parent_rows.extend(p)
        risks.extend(_risks(r, models, b, packs))
        head_rows.extend(_head_audits(r))
        progress('P1_support_review_role_complete', role_id=r['id'], completed=len(risks)//10, total=4)
    require(len(summaries) == 80 and len(parent_rows) == 3840 and len(risks) == 40 and len(head_rows) == 120,
            'Independent review exact pilot coverage')
    files = []
    for name, rows in [('support-summary', summaries), ('local-gate-summary', gate_rows),
                       ('parent-support', parent_rows), ('LR-replay', risks), ('head-replay', head_rows)]:
        path = DIRECTORY / (name + '.parquet')
        require(not fs(path).exists(), 'Independent supplemental payload immutable')
        save(pd.DataFrame(rows), path)
        files.append(path)
    recovery = _recovery_evidence()
    recovery_path = DIRECTORY / 'recovery-evidence.json'
    write(recovery_path, recovery)
    files.append(recovery_path)
    report = _report(summaries, gate_rows, risks, head_rows, start, recovery)
    files.extend([report, DIRECTORY / 'source.json', ROOT / source['snapshot']])
    receipt = dict(version=VERSION, passed=True, roles=4, support_rows=80, parent_role_rows=3840,
        final_LR_replayed=40, saved_heads_replayed=120, no_new_training=True,
        new_generator_calls=0, new_LR=0, new_Ridge=0, H_reads=0, H_pre_reads=0,
        target_U_training_numeric_reads=0, active_CMB1_CODE_unchanged=True,
        max_LR_gradient=max(r['max_gradient'] for r in risks),
        max_head_gradient=max(r['gradient_max'] for r in head_rows),
        source_handoff_gap_retained=recovery['source_handoff_gap_retained'],
        report=rel(report), seconds=time.perf_counter()-start, source_sha256=source['script_sha256'])
    seal(DIRECTORY / 'complete.json', files, **{k: v for k, v in receipt.items() if k != 'passed'})
    return receipt


if __name__ == '__main__':
    try:
        configure()
        charge(time.perf_counter()-_STARTED, 'independent_support_review_startup')
        if (DIRECTORY / 'complete.json').exists():
            _TAIL_START = time.perf_counter()
            receipt = sealed(DIRECTORY / 'complete.json')
            require(receipt['source_sha256'] == sha(Path(__file__)), 'Sealed review source identity')
        else:
            admission(60.)
            with stage(STAGE):
                receipt = review()
            _TAIL_START = time.perf_counter()
        progress('pilot_support_review_complete_waiting_full_authorization', full_experiment_started=False)
        print(json.dumps({k: v for k, v in receipt.items() if k != 'files'}, ensure_ascii=False, default=scalar))
    except BaseException as exc:
        _TAIL_START = time.perf_counter()
        write(OUT / 'stops' / ('independent-support-review-' + str(time.time_ns()) + '.json'),
              dict(version=VERSION, error=str(exc), type=type(exc).__name__, activity_seconds=activity(),
                   old_results_preserved=True, main_CODE_unchanged=True, full_experiment_started=False))
        raise
    finally:
        if _TAIL_START is not None:
            charge(time.perf_counter()-_TAIL_START, 'independent_support_review_closeout')
