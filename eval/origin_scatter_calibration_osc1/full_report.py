"""Final full-source OSC1 report from sealed statistics and timing only."""
from __future__ import annotations
import pandas as pd
import common
from full_runtime import FULL,HARD,GATE


def _table(frame,columns):
    lines=['| '+' | '.join(columns)+' |','| '+' | '.join(['---']*len(columns))+' |']
    for row in frame.to_dict('records'):
        values=[]
        for c in columns:
            v=row[c]
            values.append(f'{v:.6f}' if isinstance(v,float) else str(v).replace('|','/'))
        lines.append('| '+' | '.join(values)+' |')
    return '\n'.join(lines)


def generate(cfg,statistics,budget,gpu,timings):
    frame=pd.DataFrame(statistics['point_metrics'])
    primary=pd.DataFrame(statistics['primary']);mechanism=pd.DataFrame(statistics['mechanism'])
    columns=[c for c in ('arm','method','F1_U','F1_C','CE_U','Brier_U') if c in frame]
    pri_cols=[c for c in ('name','estimate','delta','lower','upper','ci_low','ci_high','positive','direction') if c in primary]
    mec_cols=[c for c in pri_cols if c in mechanism]
    lines=['# OSC1原坐标散布校准：完整源内实验报告','',
        '日期：2026-10-29。','',
        '本报告来自完整120个合法源内任务及封存后真实query-post评价。实际H、query-pre和目标U训练数值保持关闭；旧生成器和旧结果未覆盖。','',
        '## 1. 研究问题与设计','',
        '固定生成训练材料已有RR类别位置，从合法C内容外生成与真实C边际估计原标准化167维散布，检验BW父间优先收缩相对原O、等总trace TC、Group与真实post参照的用途。',
        '输入为H96＋T11＋Q60-POS；P/G分别估计C政策，同一对系数传至两U业务。BW与TC只作用于训练生成行，真实C、标签、质量、八视图槽不变。',
        'C四业务共12内容/48访问，严格held内容外C11完整核，内部供体LOCO至少10内容。真实C目标使用真实边际，不用均值重复的postG。','',
        '## 2. 固定模型与权限','',
        'L为167维多项LR；F为原167维＋64维冻结RFF的RF167。固定t=4、kappa=1、lambda_x=lambda_F=.0025，bias不正则化；F由同材料L暖启并共同充分求解。',
        'CUDA float64、四streams；1024 LBFGS＋最多32 Newton，4000迭代/20000函数评价；原坐标梯度≤1e−5、目标和梯度重放<1e−10。',
        '推理仅接收真实post167维，使用原mu/scale与Omega，不查标签、pre、父均值或M8；BW/TC不是测试侧归一化。','',
        '## 3. 实施步骤与规模','',
        'P0—P2先导及调度接口修订记录保留。新完整恢复合同继承903.1817317秒已发生活动，并逐项核验19个兼容作用域；补齐其余101项。',
        '全部3840端点封存→读取真实query-post并冻结前向→全部92160无标签预测封存→读取query标签→统一评分与预登记统计。',
        f'实际新拟合：{statistics.get("new_fits")}；旧参照端点1920。16方法、32物理变体、92160物理预测，L逻辑seed别名后138240逻辑事件。',
        'query独立支持18内容、288不同登记访问，不能将任务、重复、seed或M8当独立样本。','',
        '## 4. 全部方法结果','',_table(frame,columns),'',
        'F1以0—1小数保存；换算百分比应乘100，差值换算百分点亦乘100。CE/Brier越低越好。','',
        '## 5. 五项LR主比较','',_table(primary,pri_cols),'',
        '该家族为99%区间，共享内容簇bootstrap10000次；主候选固定P-BW-L。','',
        '## 6. 三项F机制比较','',_table(mechanism,mec_cols),'',
        '该家族为98.333333%区间；差中差由共享bootstrap四列直接计算，不相减两个独立区间。两家族分别解释。','',
        '## 7. 分项、概率与C代价','',
        '完整部署/业务/mask/seed成绩、混淆矩阵、错误修复与新增、CE/Brier和置信度见full/statistics。U-F1来自完整六类混淆矩阵，C→U误报进入precision。',
        f'C代价相对S-L全部通过：{statistics.get("C_cost_pass_vs_S_L")}；相对S-F全部通过：{statistics.get("C_cost_pass_vs_S_F")}。',
        '实践代价范围沿用总体1个百分点、每实际query部署2个百分点，不能只报告启用或受益子集。','',
        '## 8. CUDA、耗时与预算','',
        f'累计硬上限{HARD/3600:.1f}小时、保守预计门{GATE/3600:.1f}小时；报告阶段累计{budget["activity_seconds"]:.3f}秒，包含先导和工程修订。最终总活动见complete.json预算快照。',
        f'GPU平均/峰值利用率{gpu.get("mean_utilization_percent")}/{gpu.get("max_utilization_percent")}% ，Torch峰值allocated {gpu.get("torch_peak_allocated_MiB")} MiB。',
        '认证、上下文供体处理、M8聚合和大量小规模求解造成CUDA负载间歇，不以改变科学模型或精度门提高占用。','',
        '## 9. 解释边界','',
        '原O已经包含RR位置平移及CORAL参照，O与新材料均可出现原始摘要范围越界；本轮是训练特征干预，不是协议合法TCP流量生成。没有静默clip或补零。',
        'C内trace等式是构造验收，不是U泛化证据。减少散布、重构误差或修复弱F本身不能替代相对同材料L、RR及S的主比较。',
        '结果属于同批数据上已反复研究内容的完整源内评价，区间条件于固定模型；不是新的完整H、外部验证、Hy2/AnyTLS或未见代理配置验证。',
        '无论结果正向、不确定或不利，均保留原固定矩阵；不以结果挑选alpha、seed、网络或更多频率。','']
    path=common.DOC/'full-source-complete-report.md'
    common.textfile(path,'\n'.join(lines));return path
