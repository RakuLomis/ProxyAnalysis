"""MPB1 engineering delivery only; no query, score or optimizer reader."""
from __future__ import annotations
import common as c

def build(summary,rows,phases,forecast,acceptance):
    ok=summary['passed'];g=summary.get('gpu',{})
    lines=['# MPB1 P0—P1：工程、权限、CUDA与预算验收','',
        '**工程先导通过，等待完整轮预算确认。**' if ok else '**先导停止，保留当前错误和已接受资产。**','',
        '本报告没有新的query业务评分。当前仅使用合法训练材料和已封存旧结果；实际H、query-pre、目标U训练数值与真实query-post均未读取。','',
        '## 1. 固定设计与实际完成范围','',
        'MPB1固定薄C／完整S-C × RR／MIX-P／MIX-G的2×3风险，加原StrongPost，共7臂。beta=0.5，167维，原CC1生成器、M8、尺度、CORAL和Post-delta不变。',
        '主候选F-P；T-RR/T-P/S对应原RR/SPB1 MIX-P/StrongPost。T-G、F-RR、F-P、F-G为本轮四个新风险。',
        f"固定先导为f0、inner_index=0、四角色×三mask，共{summary['tasks_completed']}/12任务、{summary['owned_models']}/48个新方法模型、{summary['old_reused']}/36个原端点风险重放；本会话实际新拟合{summary['actual_session_fits']}次。",'',
        '| 方法 | C行数 | U行数 | 总行数 | 本轮方式 |',
        '| --- | ---: | ---: | ---: | --- |',
        '| T-RR | 48 | 48 | 96 | 原RR复用 |','| T-P | 48 | 432 | 480 | 原SPB1 MIX-P复用 |',
        '| T-G | 48 | 432 | 480 | 新LR |','| F-RR | 240 | 48 | 288 | 新LR |',
        '| F-P | 240 | 432 | 672 | 主候选、新LR |','| F-G | 240 | 432 | 672 | 新LR |',
        '| S | 240 | 96 | 336 | 原StrongPost复用 |','',
        '## 2. 精确质量与资源解释','',
        '| 槽 | 行数 | 每行质量 | 总质量 |','| --- | ---: | ---: | ---: |',
        '| Thin目标C | 48 | 1/72 | 2/3 |',
        '| Full源原post C | 96 | 1/576 | 1/6 |','| Full源CORAL C | 96 | 1/576 | 1/6 |',
        '| Full目标C | 48 | 1/144 | 1/3 |','| 纯RR-U | 48 | 1/144 | 1/3 |',
        '| MIX RR-U | 48 | 1/288 | 1/6 |','| MIX P/G-U | 384 | 1/2304 | 1/6 |','',
        'Full-C是原S C行与质量的直接子集，不在Thin-C质量上追加源C；原C总质量2/3、六类各1/6。Full-C会改变C类别中心，不伪称仅扩大覆盖且中心不变。',
        'CORAL96行是同96次源C访问的变换视图，240个C计算行来自144次真实访问。RR-U含Post-delta，不能替换为S的plain CORAL或把F-RR别名S。',
        '损失直接sum(mass×CE)，不再除行数、父数或类别数。U同列在两C政策间、C同政策在三U列间x/y/mass逐字节相同。','',
        '## 3. 权限与来源','',
        '通过SPB1完成回执认证旧资源合同、训练bundle、参数/sidecar直接成员SHA。新ClosedTrainingReader只公开load_bundle/load_reference，不保存query描述符，不开放NATIVE/源访问桥/任意旧Reader转发。',
        '原SPB1 MIX-P sidecar无内部参数SHA字段；本轮按其已认证父全局模型回执的直接参数及sidecar SHA、原风险指纹/上下文和数值资格认证。内部SHA存在却错误时始终拒绝，不补白名单。',
        'T-P复用必须按原SPB1上下文对x/y/mass/mu/scale重建指纹；T-RR/S重建原STV1风险指纹，再分别独立验收原目标和梯度。',
        '实际H、query-post、query-pre、目标U训练数值、新原始表及身份桥读取均为0；没有新生成器或M8拟合。','',
        '## 4. 数值、CUDA与合成验收','',
        '六类167维LR，CE＋0.0025||W||²，bias不惩罚；t=4，原零初始化/可逆预条件与1024 LBFGS＋最多32 Newton；4000迭代/20000函数评价，原坐标梯度≤1e−5、独立目标/梯度误差<1e−10。',
        'Pytorch312、pandas/Arrow先于Torch、依赖版本不变；严格确定性CUDA float64、4 streams。288与672只是新的合法风险行数，不改变数学目标或数值门。','']
    if acceptance:
        lines += [f"当前新模型最大原梯度{acceptance['new_max_gradient']:.8e}；旧模型{acceptance['old_max_gradient']:.8e}。独立目标最大误差{acceptance['objective_replay_error']:.8e}，梯度误差{acceptance['gradient_replay_error']:.8e}。",
            f"新模型最多LBFGS {acceptance['max_lbfgs_updates']}次、函数评价{acceptance['max_function_evaluations']}次、Newton {acceptance['max_newton_updates']}次；完成回执及全部{acceptance['verified_member_files']}个不同成员的实际SHA核验通过。",'']
    lines += ['合成验收包括三种mask材料、S拆分重组、完整C质量、相同C/U槽位、672行原风险和AD/差分、历史MIX-P sidecar类型、840模型/20160预测全局门、提前读post/标签拒绝，以及封存后stdout通知与只读恢复。',
        '验收只排除实现/数值错误，不以训练CE、局部MSE、trace或某组业务分数放行完整实验。','',
        '## 5. 逐任务实际计时','',
        '| 任务 | 材料准备秒 | 三旧风险重放秒 | 四新LR并发秒 | 总秒 |',
        '| --- | ---: | ---: | ---: | ---: |']
    for r in rows:
        if 'total_seconds' in r:lines.append(f"| {r['task_id']} | {r['prepare_seconds']:.3f} | {r['old_audit_seconds']:.3f} | {r['four_fit_wall_seconds']:.3f} | {r['total_seconds']:.3f} |")
        else:lines.append(f"| {r['task_id']} | 只读复用 | 7风险重放 | 0新拟合 | {r['reuse_verification_seconds']:.3f} |")
    lines += ['', '## 6. 阶段与显卡观测','', '| 阶段 | 秒 |','| --- | ---: |']
    for r in phases:lines.append(f"| {r['phase']} | {r['seconds']:.3f} |")
    lines += ['',f"已计累计活动{summary['activity_seconds']:.3f}秒（{summary['activity_seconds']/60:.2f}分钟）；1800秒先导硬上限，包含实现、合成、启动、修复及收尾。",
        f"GPU有效采样{g.get('samples',0)}次，平均利用率{g.get('utilization_mean',0):.2f}%，峰值{g.get('utilization_peak',0):.2f}%；设备显存峰值{g.get('device_memory_peak_MiB',0):.1f} MiB，Torch allocated {g.get('torch_peak_allocated_MiB',0):.1f} MiB、reserved {g.get('torch_peak_reserved_MiB',0):.1f} MiB。",
        '利用率包含认证和IO时段；实际拟合、风险和前向均在CUDA，CPU用于文件/元数据。小型动态线搜索不通过无关负载填满GPU。','']
    if forecast:
        lines += ['## 7. 完整轮预算建议','',
            f"完整剩余108任务、432个新LR及324个旧端点。最慢先导任务{forecast['cold_slowest_task_seconds']:.3f}秒；其余任务按该值×108×1.25预留{forecast['remaining_task_allowance_seconds']:.1f}秒。",
            f"另为完整合同、全局哈希、统一post推理、统计/报告与收尾预留900秒，保守预计累计{forecast['conservative_cumulative_seconds']:.1f}秒（{forecast['conservative_cumulative_seconds']/60:.2f}分钟）。900秒为显式保守预留，不能称全部已实测。",
            '建议完整轮累计硬上限2小时、保守预计门1.6小时，包含全部已发生先导活动；先确认后启动，不重新从零获得预算。',
            '先导中的48个新科学端点与36个旧参照核验后复用，不重训。全轮840个方法×任务端点、20160条真实post预测；其中最多480个新模型和360个原参照。','']
    if summary['error']:
        lines += ['## 停止记录','', '```json',c.data_bytes(summary['error']).decode().strip(),'```','']
    lines += ['## 8. 下一阶段与结论边界','',
        '新主候选F-P相对F-RR、S、F-G、T-P，及交互(F-P−F-RR)−(T-P−T-RR)构成五项家族。10000次共享18内容、业务分层bootstrap，seed2026102903，99%区间；完整六类CM后U-F1，四部署×三mask等权。',
        'C实践主参照S：总体代价1个百分点、各部署2个百分点；同时报告相对F-RR/T-P代价。不要求每个内部任务通过，不只汇报有利子集。',
        '当前没有新的业务收益结论。完整轮需先冻结恢复合同，全部840端点封存后才读query-post，20160预测封存后才读标签。原18个内容、288次不同query访问不因角色和M8增加而变多。',
        '既有SPB1所有结果、停止与日志尾认证链保留。本轮不自动开放实际H或目标U训练材料，也不根据先导选择beta或新网络。','']
    path=c.DOC/'P0-P1-engineering-and-budget-report.md';c.atomic(path,'\n'.join(lines).encode('utf-8'));return path
