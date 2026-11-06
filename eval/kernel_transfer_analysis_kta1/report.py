"""Render controller-owned KTA1 pilot/engineering metadata, without readers."""
from __future__ import annotations
import json


def _json(value):return '```json\n'+json.dumps(value,ensure_ascii=False,indent=2,default=str)+'\n```'


def _table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |',
        *['| '+' | '.join(str(v).replace('|','\\|') for v in row)+' |' for row in rows]])


def _seconds(value):return 'NA' if value is None else f'{float(value):.3f} s ({float(value)/60:.2f} min)'


def build(summary):
    """The caller seals this report; no numerical result is fabricated here."""
    s=summary;status=s.get('status','engineering_scope_only');activity=s.get('activity_seconds',s.get('activity'))
    counts=s.get('counts',{});timings=s.get('timings',s.get('timing',{}));gpu=s.get('gpu',{})
    forecast=s.get('forecast',s.get('budget_forecast',{}))
    lines=['# KTA1：漂移核连接条件化先导、权限与预算报告','',
        f'状态：`{status}`。工程/数值验收通过标志：`{s.get("passed",False)}`。',
        '本报告只记录当前已执行范围、工程计时和预算，不把先导或局部恢复指标当作完整源内业务结果。实际H仍关闭，完整轮必须经独立预算确认。','',
        '## 1. 研究问题与本轮唯一主要修改','',
        '在固定167维访问表示、必要可行codec、M8和原small风险的前提下，保持旧q3八内容与donor访问共享，仅将donor访问内的连接残差抽样由均匀改为基于十个pre连接log统计的条件概率。',
        'K10仅改变解析条件中心；K01仅改变中心化条件残差形状；K11为预指定完整候选。PERM仅破坏新增条件与整12维残差的连接绑定，不能称为完全无配对管线。',
        '没有新增MUR重权、KL、MoE/Fourier读出、类均值对齐、RR插值或网络容量。','',
        '## 2. 任务、固定训练资源与完成范围','',
        '完整设计有120个合法META源内任务，来自20个(outer折,排除部署)政策组，每组6任务。每任务两源144访问、伪目标C四业务12内容48访问，真实query只在完整模型封存后按新合同开放post；query-pre、实际H和目标U训练数值不进入本先导。',
        'P1诊断MIX与LOBO均训练9内容36访问，留3内容12访问；每内容四次重复。K=8不修改，donor-LOCO中心再排除自身内容。当前先导若只测代表性一折，不能标为已完成480个折或完整120任务。','',
        _table(['层级','预定资源/范围','本报告解释'],[
            ['固定先导','12个登记META任务','仅报告控制器实际已完成者'],
            ['完整源内','120任务、18个query内容、288不同query访问','尚未完成则不得据先导填科学结果'],
            ['完整外层','60角色、30内容、480不同访问','独立合同后才能开放H-post/标签'],
            ['M8/M64','训练8视图、概率诊断64视图','合成视图不增加独立内容数']]),'',
        '实际完成计数（以控制器封存为准）：',_json(counts),'',
        '## 3. 原风险、坐标与分类器','',
        '分类为CUDA float64、六类充分求解LR，固定t=4，原W L2=0.0025，bias不惩罚。所有方法使用原S坐标与CORAL；仅五个新方法替换N数值，标签、原行顺序及质量不变。','',
        _table(['臂','source计算行','定义'],[
            ['S','336 = X144+A144+T48','合法真实post及原CORAL参照'],
            ['Raw','480 = X144+A144+Raw144+T48','独立源pre摘要、单视图small参照'],
            ['K00P/K00G','1488 = X144+A144+N1152+T48','冻结原P/G生成材料与风险'],
            ['K10P/K01P/K11P/K11G/K11Pperm','各1488','只替换N槽的1152行数值']]),'',
        '每类总质量1/6、总风险1；原S的U类X/A各0.5，C类X/A各0.25、T0.5。small方法仅将A的10%转入额外视图：U的X/A/N为0.5/0.45/0.05；C为0.25/0.225/0.025且T0.5。全局N质量1/30。CE为质量加权求和，不再除以行数或类别数。',
        'Raw没有兼容历史参数时，允许按已认证source-pre摘要构造本轮同定义Raw480并新拟合，记为必要的新baseline fit；不伪造历史Raw复用，也不将Raw复制8次冒充原风险。',
        '原数值资格保持：最大原坐标梯度≤1e−5，原目标和独立梯度重放误差<1e−10。核Ridge、概率归一、解析b1、gamma0旧路径、可行codec及身份排除另行验收。','',
        '## 4. 四层诊断与权限边界','',
        '- 输入：只用pre与训练尺度，记录13维支撑、最近距离、donor ESS和最大连接权重；不按post或是否分类错误选供体。',
        '- 编码：原12维编码的CRPS、energy、中心误差和80%/90%覆盖；使用M²经验V统计而不是连续密度/似然。',
        '- codec/汇聚：记录latent→encode(decode)→atomic→Z167，保留整数/零方向/边界操作和真实原子往返；各空间误差不相减成因果责任百分比。',
        '- 任务：同一内容的MIX/LOBO及S/T路径共用严格排除该源内容、排除目标整个held业务的六类真实post探针；其他同业务源内容保留。',
        'T路径可在独立评分端使用合法C真实同连接目标；S路径只对同内容目标post袋评分，不能按重复号或连接序号伪造跨部署同次访问。P/G训练与评分能力隔离；G不读取P残差或跨侧桥。',
        '已有CMB1外层内容/业务外表、TD1交叉矩阵和CMA1结果作为历史证据认证复用，不列作本轮新增结果。CMA1旧teacher并非完整交叉拟合，不能偷作合格业务外探针。','',
        '当前工程/权限验收明细：',_json(s.get('engineering',s.get('acceptance',{}))),
        _json(s.get('permissions',{})),'',
        '## 5. 计时与CUDA','',
        f'累计活动：{_seconds(activity)}。该实验独立计费，不继承已结束H1的剩余额度；人工等待是否计费以本轮budget origin/closeout为准。',
        '核构建、LOCO、M64评分、M8生成、原风险重放、LR、认证I/O及收尾分别记录。不能把全成本称为“只有60个小LR”；并发优化器秒数之和也不等于墙钟。',
        _json(timings),'',
        'CUDA监控（设备采样可能包含其他进程；训练作用域窗口不等于纯kernel执行）：',_json(gpu),'',
        '## 6. 完整预算建议与尚未覆盖的费用','',
        _json(forecast),'',
        '完整源内主矩阵最多新增600个新核科学LR，另有480个旧基线/控制的兼容引用候选；若Raw缺同定义参数，最多额外120个新baseline LR。严格held-C探针、范围不同的MIX/LOBO核及M64概率评分另计。',
        '未经实测的核×held层×输入路径不能用一个最快full-C角色直接外推；应展示同族最大值、作用域准备与读回、统计收尾预留及并发敏感性。预算建议是经验预测，不是运行时间上界。',
        '完整轮活动硬限及预计门仍待用户确认；本报告不自动继承8小时、15小时或历史warning-only政策。','',
        '## 7. 后续执行与停止规则','',
        '工程、权限、数值和预算验收通过后，按确认合同完成有限源内矩阵；不要求某个局部RMSE、某个f0或某个消融必须先赢。全部模型与固定核封存后才开放source-query-post，全部预测封存后才标签评分。',
        '主候选固定K11-P；五项主比较为相对旧L-P、S、Raw、K11-G和K11-P-PERM。九臂全部保留，不在源内看分数后改选四格最高者。',
        '若仅概率或恢复改善而完整真实post任务无新增支持，应结项本候选；若数值/权限/预算停止，应标实施未完成，保留旧结果、端点、停止及审计限制，不当成科学负结果。',
        '实际H与目标U训练两侧继续关闭；即使源内通过，外层也必须独立授权。未获query-pre直接核验证授权时，概率迁移结论仅限held-C业务外代理，不能写成直接验证真实U核。','']
    return '\n'.join(lines)
