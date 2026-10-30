"""Full TRC1 report from this run's sealed records; never a data capability."""
import math
import numpy as np
import pandas as pd
import common as c


def table(frame, fields=None):
    if fields is not None: frame=frame[fields]
    def show(x):
        if isinstance(x,(float,np.floating)): return f'{x:.6f}' if np.isfinite(x) else 'NA'
        return str(x).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(frame.columns)+' |',
        '| '+' | '.join(['---']*len(frame.columns))+' |']+
        ['| '+' | '.join(show(x) for x in row)+' |' for row in frame.itertuples(index=False,name=None)])


def own_frame(path):
    c.require(path.is_relative_to(c.OUT),'Report must not open legacy numeric tables')
    # These are only newly produced summaries, after score seal on success.
    return pd.read_parquet(path)


def generate(receipts,selections,final,error,closeout):
    complete=error is None and len(final)==72 and (c.OUT/'manifests/all-scores-seal.json').exists()
    lines=['# TRC1 完整轮实验报告：Full-RR1-01','',
        '日期：2026-10-22。性质：同批历史数据上的完整内部验证，不是外部盲测。','',
        '## 1 执行状态','',
        f'状态：{"全部业务评价完成，待父监督和独立读回确认最终封存" if complete else "停止／未形成完整业务评价"}。',
        f'已完成折核单元 {len(receipts)}/576、选择 {len(selections)}/72、最终作用域 {len(final)}/72。',
        f'新增 LR 启动 {len(c._FIT_RECORDS)}，验收 {sum(x["state"]=="accepted" for x in c._FIT_RECORDS)}。',
        '全部旧停止及历史审计缺口保留；未运行角色不当成零点回退。','']
    if error: lines+=['停止原因：', '', '```json',c.encoded(error).decode(),'```','']
    if closeout: lines+=['收尾错误：', '', '```json',c.encoded(closeout).decode(),'```','']
    lines+=['## 2 研究问题与对照','',
        '固定 CC1 生成器和 25 点单坐标候选库，对照两种合法 C 内容外目标：',
        'Mean 使用同折零点分类器投影下的生成—真实 C 均值位置误差；Risk 使用该候选充分拟合学生对真实 held-C 的加权六类 CE。',
        'P 保留精确对应，G 采用匿名同内容目标；G 组内不可约常数仅报告，不进入 Mean 的归一化或选择。','',
        '| 臂 | 定义 |','| --- | --- |',
        '| Z-P / Z-G | 新固定 t=4 的零点 small 参照 |',
        '| M-P / M-G | 以四折 Mean 反馈选 δ |',
        '| R-P / R-G | 以四折真实 post CE 风险选 δ |',
        '| L-P / L-G | 冻结的旧 CC1 原候选；不回写结果 |',
        '| S / Raw | 冻结强 post 与直接补入口 small 参照 |','',
        '## 3 数据、权限和划分','',
        'Extend 四 TCP 部署（SS、VLESS、Trojan、VMess），六业务、30 个全局内容、480 次不同访问。',
        '五折、四部署、三遮蔽组形成60正式角色；f0/i0形成12源内描述任务。',
        '每正式角色：三源288访问、合法目标C四业务64访问、目标U训练32访问两侧均禁止、实际H六业务24访问。',
        '源内任务：两源144访问、C48访问、query24访问；12任务仅六个不同query内容和96次不同访问。',
        '每作用域四个 C 内容折，held 内容从全部源部署及目标 C 全局排除；全部重复、两侧、内部连接随内容整体隔离。',
        '只读合法训练包及认证核；实际H-pre、目标U训练数值和原始PCAP始终禁止。',
        '全部可用候选先封存才读取 held-C；全部选择和全部模型先封存才预测query/H；全部预测共同封存才释放标签评分。','',
        '## 4 模型及数值配置','',
        '167维 Z167-POS；CUDA float64 六类逻辑回归；M8；β=0.1；固定 t=4。',
        '训练质量 source-real=1/3、CORAL=0.3、generated=1/30、C-real=1/3，总量1、每类1/6；加权CE不再除行数。',
        '目标 CE_w+0.0025‖W‖²，bias不惩罚；原LBFGS阶段1024次、最多32次Newton收尾，4000迭代/20000函数评价。',
        '原坐标最大梯度≤1e−5；独立目标与梯度重放≤1e−10。',
        'δ库：零点及12坐标各±0.125。先四折等内容汇总原反馈，再除自身零点max(F0,1e−12)，加‖δ‖²/12；tie=1e−4，小范数再小编号。',
        '解码拒绝的非零点在Mean/Risk共同禁用；零点失败、任一必需LR未验收或身份冲突停止，不调门或换种子。',
        '环境、模型、损失、权限与数值门均继承，不新增温度或模型搜索。','',
        '## 5 实施步骤与兼容复用','',
        '1. 认证 ER4-C1 工程、历史控制、补充索引、full-C complete.json 与当前源码。',
        '2. 重建折材料，对最多192个工程主模型作指纹及原目标重放；64个工程独立重复不计主候选。',
        '3. 完成72作用域×2核×4折×25点资格记录；Mean与Risk独立接口选择并全局封存。',
        '4. 全C拟合六臂；56个旧t=4角色的112个零点仅在精确兼容时别名，4个旧t=1角色重新拟合8个零点。',
        '5. 432新逻辑端点和240个旧参照逻辑引用封存，进行源内及完整H冻结post推理，统一封存后评分。',
        '6. 父监督记录原始退出、日志、预算；独立进程读回新seal后才宣布结项。','']
    if selections:
        rows=[]
        for item in selections:
            for arm,v in item['choices'].items():
                rows.append(dict(kind=item['kind'],role_id=item['role_id'],arm=arm,candidate_id=v['candidate_id']))
        s=pd.DataFrame(rows)
        lines+=['## 6 候选选择','',table(s.groupby(['kind','arm','candidate_id']).size().rename('roles').reset_index()),'']
    if complete:
        c.verify_seal(c.OUT/'manifests/all-scores-seal.json')
        lines+=['## 7 完整H结果','',table(own_frame(c.OUT/'outer/scores/overall.parquet'),
            ['arm','F1_U','F1_C','F1_all','CE_U','Brier_U','CE_C','Brier_C']),'',
            '### 7.1 六项主要比较','']
        primary=c.read_json(c.OUT/'outer/scores/primary.json')
        lines +=[table(pd.DataFrame(primary['comparisons'])),'',
            '共用原10000次、六业务分层共享30内容簇bootstrap。各比较99.1667%区间；六类混淆矩阵后计算U类macro F1，部署和遮蔽等权。',
            '区间条件于固定模型，不包含模型重训不确定性，不是独立外部验证。','',
            '### 7.2 部署与业务分项','',table(own_frame(c.OUT/'outer/scores/deployments.parquet'),
            ['target','arm','F1_U','F1_C','F1_all','CE_U','Brier_U']),'',
            '逐业务及完整6×6混淆矩阵分别见 `outer/scores/classes.parquet`、`confusion-cells.parquet`。','',
            '### 7.3 C实践代价与概率质量','']
        cost=c.read_json(c.OUT/'outer/scores/C-cost.json')
        lines+=['```json',c.encoded(cost).decode(),'```','',
            'C总体代价≤1个百分点、各部署≤2个百分点为完整方法实践筛查，不是逐角色事后回退或统计非劣证明。',
            'C→U、U→C概率及错误流向见 `C-U-probability-flow.parquet`；修复／新增错误见 `error-flips.parquet`；合法训练C诊断另存 `calibration/`，不是未见内容测试。','',
            '## 8 源内描述结果','',table(own_frame(c.OUT/'source/scores/overall.parquet'),
                ['arm','F1_U','F1_C','F1_all','CE_U','Brier_U']),'',
            '源内成绩不得称实际目标部署成绩，role_target和query_deployment分别保存。未用源内query选择模型或决定剩余角色是否执行。','']
        positive=[x['comparison'] for x in primary['comparisons'] if x['positive']]
        lines+=['## 9 结论边界','',
            '六项主比较中家族校正区间为正的比较：'+('、'.join(positive) if positive else '无')+'。',
            '任何其他点估计差不当作显著证据；未超过L-P不能推出所有关联方法无用，超过Z-P也不能独立证明精确身份贡献。',
            '只检验本25点方法族、当前四部署、既有历史数据。H已反复分析，不是新盲测；无跨日期/新协议/无索引在线结论。','']
    lines+=['## 10 成本、审计与文件','',
        f'本报告生成时累计活动约{c.elapsed()/3600:.3f}小时，已包含继承2906秒；最终以父监督和独立读回后的账本为准。',
        '完整累计上限13小时，保守预计门10.4小时；源码、旧停止及来源指纹均保留。',
        '静态CUDA Graph/8 streams验收只针对冻结前向，不宣称LR训练32并发；未为显存占用改求解器。',
        f'运行根：`{c.rel(c.OUT)}`。恢复合同：`plan/TRC1-full-RR1-recovery-contract-20261022.md`。',
        '访问日志是受控API记录，不等同操作系统级访问证明；历史缺失日志和156派生文件SHA缺口仍在。','']
    path=c.DOC/'TRC1-full-rr1-01-experiment-report-20261022.md'
    c.textfile(path,'\n'.join(lines))
    # Report is a deliverable outside OUT; include exact bytes in final seal.
    c.write(c.OUT/'closeout/report-reference.json',dict(path=c.rel(path),sha256=c.sha(path)))
    return c.rel(path)
