"""RR1 R0--R4 metadata closeout only; no traffic values or business scoring."""
from common import *
import json
import os
import pandas as pd


def _table(frame):
    if frame is None or len(frame) == 0:
        return '尚无该项封存记录。'
    def cell(value):
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return '—'
        if isinstance(value, float):
            return f'{value:.6f}'
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False, sort_keys=True)
        return str(value).replace('|', '\\|').replace('\n', ' ')
    return '\n'.join(['| '+' | '.join(map(str, frame.columns))+' |',
        '| '+' | '.join(['---']*len(frame.columns))+' |']+[
        '| '+' | '.join(cell(value) for value in row)+' |'
        for row in frame.itertuples(index=False, name=None)])


def _json(path):
    return read(path) if path.exists() else None


def _frame(path):
    return pd.read_parquet(path) if path.exists() else None


def _scalars(value):
    if value is None:
        return pd.DataFrame()
    return pd.DataFrame([dict(field=key, value=item) for key, item in value.items()
                         if isinstance(item, (str, int, float, bool)) or item is None])


def _markdown(path, text):
    # Fixed new DOC namespace only.  Never use the legacy document path.
    path = Path(path)
    require(path.resolve().is_relative_to(DOC.resolve()), 'RR1 report outside new DOC')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name+f'.{os.getpid()}.tmp')
    temporary.write_text(text, encoding='utf-8')
    os.replace(temporary, path)


def report():
    """Summarize existing RR1 evidence; never run estimate, tests, or fitting."""
    budget = _json(OUT/'budget/recovery-estimate.json')
    qualification = _json(OUT/'manifests/recovery-qualification.json')
    legacy_budget = _json(LEGACY/'pilot/budget.json')
    inventory = _json(OUT/'manifests/inventory.json') or _json(OUT/'inventory.json')
    diff = _json(OUT/'engineering/version-diff.json')
    route = _json(OUT/'engineering/target-route-tests.json')
    negative = _json(OUT/'engineering/negative-capability-tests.json')
    material = _json(OUT/'engineering/material-batch-replay.json')
    endpoint = _frame(OUT/'compatibility/endpoint-decisions.parquet')
    cold = _frame(OUT/'timings/cold-path.parquet')
    failures = []
    if (OUT/'failures').exists():
        for p in sorted((OUT/'failures').glob('*.json'), key=lambda p: p.stat().st_mtime_ns):
            value = read(p)
            failures.append(dict(file=p.name, type=value.get('type'),
                reason=value.get('exception', value.get('reason')),
                seconds=value.get('seconds')))
    if budget and budget.get('passed') is True:
        state = ('awaiting_confirmation_full_resume' if qualification and
                 qualification.get('passed') is True else 'not_ready')
    else:
        state = (budget or {}).get('state', 'not_ready')
    lines = ['# CMA1-RR1：匿名目标接口修复与工程预算先导报告', '',
        '本轮仅覆盖R0—R4。报告生成不代表完整业务实验完成；无论先导通过与否，均停止等待后续明确授权。', '',
        '## 1 当前状态与旧停止记录', '',
        f'- 当前记录状态：`{state}`。',
        '- 原运行保持`P2_pilot_budget_stopped`，不改写旧合同、代码、trace、模型、预算失败或停止报告。',
        '- 原24作用域、72校正／LR端点是待核验资产，不因旧complete存在就自动获得新版本资格。',
        '- 本轮不创建全轮promotion，不补齐其余156作用域，不打开源内query或实际H。', '',
        '旧预算记录：', '', _table(_scalars(legacy_budget)), '',
        '## 2 冻结实验设计与本次工程差异', '',
        '保留四TCP部署、30内容、480访问、23,566共同有效排他连接，原六业务、五折、60正式角色和120源内任务。'
        '保留167维H96/T11/Q60、12维编码偏置及其范围、M8损失、内容／四重复等权、97候选、原残差和必要可行域。', '',
        '分类仍采用原槽位与质量、原尺度及t、同一L2／bias政策、CUDA FP64和原NR2数值门。'
        '不因接口修复而更换模型、损失、统计门限或预算政策。', '',
        '允许的差异只包括：显式分离kernel_relation与target_mode；匿名目标从独立C-group-post袋取得；'
        '角色内严格缓存、同核多校正材料汇聚批处理、合并CPU转出，以及完全相同风险的验收证书复用。', '',
        _table(_scalars(diff)), '',
        '## 3 匿名目标接口和资格', '',
        '| 臂 | 生成核 | 目标模式 | 目标来源 |',
        '| --- | --- | --- | --- |',
        '| P-Align | 原P | paired | C-paired的post字段 |',
        '| P-GroupAlign | 原P（不换成G） | anonymous | C-group-post独立袋 |',
        '| G-Align | 原G | anonymous | C-group-post独立袋 |', '',
        '匿名目标仍为同内容4×4平方平均，等价于每个生成pre访问匹配post内容均值，加参数无关的post方差常数；'
        '不提前平均生成侧四次访问，不向匿名消费者交付跨侧重复访问桥。'
        '数学等价与资源路径合规分别验收。', '',
        '目标路由测试：', '', _table(_scalars(route)), '',
        '权限／负测试：', '', _table(_scalars(negative)), '',
        '## 4 旧资产与逐臂复用', '',
        _table(_scalars(inventory)), '']
    if endpoint is not None:
        status = endpoint.groupby(['arm', 'status']).size().reset_index(name='endpoints')
        lines += ['逐臂状态计数：', '', _table(status), '',
            'reused_exact / replay_verified / recomputed必须分别解释；pending和integrity_stop不视为成功，'
            '兼容端点不得为制造小数差异而重新拟合。', '']
        cols = [name for name in ['role_id', 'kind', 'arm', 'status', 'target_mode', 'target_source',
                'legacy_delta_sha256', 'legacy_model_sha256', 'training_fingerprint', 'new_fingerprint']
                if name in endpoint]
        display = endpoint[cols].copy()
        for name in ['legacy_delta_sha256', 'legacy_model_sha256', 'training_fingerprint', 'new_fingerprint']:
            if name in display:
                display[name] = display[name].map(lambda v: str(v)[:16] if pd.notna(v) else '—')
        lines += [_table(display), '',
            '上表哈希仅展示前16位；完整来源、指纹、证书及逐臂决定保留在'
            '`compatibility/endpoint-decisions.parquet`与对应引用证书中。', '']
    else:
        lines += ['逐臂决定尚未完整落盘，不能宣称72端点全部可复用。', '']
    lines += ['## 5 材料逐值一致性与公平冷路径计时', '',
        '材料兼容必须同时核对完整x/y/mass/mu/scale/t、行顺序和浮点路径；delta接近、类别相同或loss接近均不能代替。'
        '冷计算表示未命中新版派生产物缓存，不声称清空操作系统磁盘缓存。', '',
        _table(_scalars(material)), '']
    if cold is not None:
        cols = [name for name in ['role_id', 'kind', 'material_seconds', 'extra_overhead_seconds',
                                 'passed', 'bit_exact', 'physical_LR_fits'] if name in cold]
        lines += [_table(cold[cols]), '']
    lines += ['原C-OOF和校正仍使用旧冷路径实测；不能把本轮读取旧池或旧delta的缓存秒数当成未运行156作用域的冷成本。'
        '新读取、排序、哈希或核验开销必须明确计入，不重复计算，也不能默认为免费。', '',
        '## 6 实际活动时间、预计与恢复预算门', '',
        f'- 报告观察时累计活动：{elapsed():.6f}秒；其中RR1：{repair_elapsed():.6f}秒；累计先导：{pilot_elapsed():.6f}秒。',
        '- RR1子上限20分钟，计入原1小时累计先导和8小时累计全轮；保守预计门仍为6.4小时。',
        '- 预计采用108源内和48正式剩余作用域，各以该类旧OOF＋旧align＋新cold材料＋新开销最大值的1.5倍外推。',
        '- 评分／I/O／LR预留保持1800＋0.25D；兼容pending成本未知时不能按0放行。', '']
    if budget:
        lines += [_table(_scalars(budget)), '', _table(pd.DataFrame(budget.get('details', []))), '']
        if budget.get('reasons'):
            lines += ['未就绪原因：', '', '\n'.join('- '+str(x) for x in budget['reasons']), '']
        lines += ['预算门：', '', _table(_scalars(budget.get('gates'))), '']
    else:
        lines += ['新版预算尚未封存，状态为not_ready；不填入推测值。', '']
    lines += ['## 7 阶段与停止原因', '']
    stages = []
    if (OUT/'stages').exists():
        for path in sorted((OUT/'stages').glob('*.json')):
            value = read(path)
            stages.append(dict(stage=path.stem, passed=value.get('passed'),
                               seconds=value.get('seconds'), state=value.get('state')))
    lines += [_table(pd.DataFrame(stages)), '', _table(pd.DataFrame(failures)), '',
        '## 8 结论与明确未执行范围', '',
        'RR1即使全部工程、端点和预算通过，也只取得`ready_for_resume`资格；本轮终态仍为'
        '`awaiting_confirmation_full_resume`，必须等待后续全轮恢复确认。'
        '未完成、来源冲突或预算仍超门时保持停止，不自动增预算、少跑控制或放宽数值验收。', '',
        '本报告没有新的源内query预测、实际H预测、F1、CE或Brier业务结果。'
        '材料重放、训练风险验收与预算通过不能解释成分类增量。'
        '独立M64 C复核、源内迁移和完整H五项比较只能在以后明确授权、全模型资格封存后执行。', '',
        '源内冻结S教师含CORAL，而R迁移读出不含CORAL；后续报告须区分两者，不能横比绝对CE。'
        '历史H已经反复分析，恢复后仍是同批内部评价，不成为外部盲测。', '',
        f'- 新运行目录：`{OUT}`。', f'- 旧运行目录（只读）：`{LEGACY}`。',
        '- 原24作用域／72端点及原停止记录保持来源归属；新引用证书不重贴旧文件哈希。', '']
    path = DOC/'repair-pilot-report.md'
    _markdown(path, '\n'.join(lines))
    write(OUT/'report/complete.json', dict(report_generation_passed=True,
        state=state, report=str(path), full_business_evaluation_complete=False,
        requires_confirmation_full_resume=True, full_experiment_started=False,
        new_query_or_H_results=False, old_stop_overwritten=False))
    return path
