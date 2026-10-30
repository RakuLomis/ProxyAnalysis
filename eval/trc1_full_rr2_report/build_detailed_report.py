"""Publish a detailed report from sealed predictions; never trains a model."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
RUN=ROOT/'outputs/task-risk-consistency-control-20261023/full-rr2-01'
RESULT=ROOT/'outputs/task-risk-consistency-control-20261023/full-rr2-report-analysis-01/results.json'
SELECTION=ROOT/'outputs/task-risk-consistency-control-20261023/full-rr2-report-selection-01/selection.json'
DOC=ROOT/'docs/task-risk-consistency-control/full-rr2-01'
MAIN=DOC/'Full-RR2-detailed-experiment-report-20261023.md'
APPENDIX=DOC/'Full-RR2-results-appendix-20261023.md'
FIG=DOC/'report-figures-20261023'
PUB=ROOT/'outputs/task-risk-consistency-control-20261023/full-rr2-report-publication-01'
ARMS=['S','Raw','L-P','L-G','Z-P','Z-G','M-P','M-G','R-P','R-G']
NEW=['Z-P','Z-G','M-P','M-G','R-P','R-G']
PROTOCOLS=['shadowsocks','vless','trojan','vmess']
SHORT={'shadowsocks':'SS','vless':'VLESS','trojan':'Trojan','vmess':'VMess'}
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback']
BUSINESS=['Bing搜索','MDN文档','GitHub仓库','Wikipedia文章','YouTube搜索','YouTube播放']

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def table(rows,columns):
    # columns: (key, display name, format); percentages are explicitly labelled.
    lines=['| '+' | '.join(v[1] for v in columns)+' |','| '+' | '.join('---' for _ in columns)+' |']
    for row in rows:
        values=[]
        for key,_,fmt in columns:
            value=row.get(key,'')
            if fmt=='pct':v=f'{100*float(value):.4f}'
            elif fmt=='pp':v=f'{100*float(value):+.4f}'
            elif fmt=='f':v=f'{float(value):.6f}'
            elif fmt=='i':v=str(int(value))
            else:v=str(value)
            values.append(v.replace('|','\\|').replace('\n',' '))
        lines.append('| '+' | '.join(values)+' |')
    return '\n'.join(lines)

def ordered(rows,order=ARMS):return sorted(rows,key=lambda r:order.index(r['arm']))
def business_grid(rows,scope,protocol=None,arms=ARMS):
    lookup={(r['business'],r['arm']):r for r in rows
            if r['scope']==scope and (protocol is None or r.get('target')==protocol)}
    data=[]
    for label,name in zip(LABELS,BUSINESS):
        data.append(dict(business=name,**{arm:lookup[(label,arm)]['F1'] for arm in arms}))
    return table(data,[('business','业务','s')]+[(arm,arm+' %','pct') for arm in arms])

def matrix_md(matrix):
    rows=[dict(truth=f'{i} {BUSINESS[i]}',**{str(j):v for j,v in enumerate(row)}) for i,row in enumerate(matrix)]
    return table(rows,[('truth','真实类别 / 预测类别','s')]+[(str(i),str(i),'i') for i in range(6)])

def make_figures(outer):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    FIG.mkdir(parents=True,exist_ok=False)
    primary=outer['primary_original']['comparisons']
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':180})
    fig,ax=plt.subplots(figsize=(8.6,4.3),layout='constrained')
    ys=np.arange(len(primary))
    for y,r in zip(ys,primary):
        point,lo,hi=[100*r[k] for k in ('point','lower','upper')]
        ax.errorbar(point,y,xerr=[[point-lo],[hi-point]],fmt='o',capsize=4,color='#166086')
        ax.text(hi+.09,y,f'{point:+.2f} [{lo:+.2f}, {hi:+.2f}]',va='center',fontsize=8)
    ax.axvline(0,color='#777777',linestyle='--',linewidth=1)
    ax.set_yticks(ys,[r['comparison'].replace(' minus ',' - ') for r in primary]);ax.invert_yaxis()
    ax.set_xlabel('Difference in formal F1_U (percentage points)')
    ax.set_title('Full-RR2: six registered comparisons\nNominal 99.1667% fixed-model content-bootstrap intervals')
    ax.set_xlim(-1.8,7.8);fig.savefig(FIG/'primary-intervals.png');plt.close(fig)
    values=np.array([[100*next(r['F1_U'] for r in outer['deployments'] if r['arm']==a and r['target']==p)
                     for p in PROTOCOLS] for a in ARMS])
    fig,ax=plt.subplots(figsize=(6.7,6.1),layout='constrained')
    image=ax.imshow(values,cmap='YlGnBu',vmin=70,vmax=95,aspect='auto')
    ax.set_xticks(range(4),[SHORT[p] for p in PROTOCOLS]);ax.set_yticks(range(10),ARMS)
    for i in range(10):
        for j in range(4):ax.text(j,i,f'{values[i,j]:.2f}',ha='center',va='center',color='white' if values[i,j]>86 else '#152b38')
    ax.set_title('Full-RR2: held-out H F1_U by deployment (%)')
    fig.colorbar(image,ax=ax,label='Formal F1_U (%)',shrink=.8)
    fig.savefig(FIG/'deployment-f1.png');plt.close(fig)

def main():
    require(not any(p.exists() for p in (MAIN,APPENDIX,FIG,PUB)),'Preserve existing publication paths')
    result=load(RESULT);selection=load(SELECTION)
    require(sha(RESULT)=='e10894180856d7b99aa21d41475f51eb2cce56530c25ef2f73319cf9dd6ec059','Derived results changed')
    for name,expected in result['input_sha256'].items():require(sha(ROOT/name)==expected,'Sealed result input changed')
    completion=load(RUN/'completion.json');final=load(RUN/'supervision/finalization.json')
    verification=load(RUN/'external-readback-01/verification.json');budget=load(RUN/'supervision/budget-accounting.json')
    require(completion['passed'] and final['passed'] and verification['scientific_full_coverage_passed'],'Full completion not accepted')
    worker_seal=load(RUN/'seal.json');original_report=ROOT/completion['report']
    original_hash=sha(original_report)
    require(worker_seal['files'][completion['report']]==original_hash,'Original sealed report changed')
    outer=result['scopes']['outer'];source=result['scopes']['source'];summary=selection['summary']
    env=load(RUN/'audits/environment.json');packages=load(RUN/'audits/historical-source-authority.json')['packages_unchanged']
    make_figures(outer)

    overall_cols=[('arm','实验臂','s'),('F1_U','F1_U %','pct'),('F1_C','F1_C %','pct'),
        ('F1_all','六类F1 %','pct'),('CE_U','CE_U','f'),('Brier_U','Brier_U','f'),('CE_C','CE_C','f'),('Brier_C','Brier_C','f')]
    overall=table(ordered(outer['overall']),overall_cols)
    primary_rows=[dict(r,verdict='未建立可靠正增量，也未建立可靠负差异') for r in outer['primary_original']['comparisons']]
    primary=table(primary_rows,[('comparison','预登记比较','s'),('point','差值 pp','pp'),('lower','下界 pp','pp'),('upper','上界 pp','pp')])
    dep=table([dict(r,target=SHORT[r['target']]) for p in PROTOCOLS for r in ordered([v for v in outer['deployments'] if v['target']==p])],
        [('target','部署','s')]+overall_cols[:4]+[('CE_U','CE_U','f'),('Brier_U','Brier_U','f')])
    worst=table(ordered([dict(r,target=SHORT[r['target']]) for r in outer['worst-deployment']]),
        [('arm','实验臂','s'),('target','最差部署','s'),('F1_U','最差F1_U %','pct')])
    flips=[r for r in outer['error_flips_C_U'] if r['reference']!='L-G']
    flips=sorted(flips,key=lambda r:([v['comparison'].split(' minus ')[1] for v in primary_rows].index(r['reference']),not r['is_U']))
    flips=table([dict(r,part='U' if r['is_U'] else 'C') for r in flips],
        [('reference','R-P相对参照','s'),('part','真实业务组','s'),('rows','情境行数','i'),('repaired','修复','i'),
         ('added_error','新增错误','i'),('net_repaired','净修复','i'),('changed','类别改变','i'),('mean_CE_delta','平均CE变化','f')])
    mechanism=[]
    for arm in ['M-P','R-P','M-G','R-G']:
        row=summary['outer/'+arm]
        mechanism.append(dict(arm=arm,M=row['relative_M_improvement']['mean'],Mmed=row['relative_M_improvement']['median'],
            Q=row['relative_Q_improvement']['mean'],Qmed=row['relative_Q_improvement']['median'],
            M_good=row['M_improved'],Q_good=row['Q_improved']))
    mechanism_table=table(mechanism,[('arm','臂','s'),('M','M改善均值 %','pct'),('Mmed','M改善中位 %','pct'),
        ('Q','真实held-C CE改善均值 %','pct'),('Qmed','CE改善中位 %','pct'),('M_good','M降低角色数/60','i'),('Q_good','CE降低角色数/60','i')])
    selections=[]
    for arm in ['M-P','R-P','M-G','R-G']:
        r=summary['outer/'+arm]
        selections.append(dict(arm=arm,zero=r['zero_count'],negative=r['signs'].get('negative',0),
            positive=r['signs'].get('positive',0),top='；'.join(f'{k}: {v}' for k,v in list(r['coordinates'].items())[:3])))
    selection_table=table(selections,[('arm','臂','s'),('zero','零点角色','i'),('negative','负方向','i'),('positive','正方向','i')])
    coord_rows=[]
    for i,name in enumerate(['log(N_unique+0.5)','asinh(D_unique)','log(E_up-R_unique_up+0.5)',
        'log(E_down-R_unique_down+0.5)','log(U_up-E_up+0.5)','log(U_down-E_down+0.5)',
        'D_packet','log(packet_run_pair_surplus+0.5)','log(P_up-max(E_up,R_packet_up)+0.5)',
        'log(P_down-max(E_down,R_packet_down)+0.5)','log(W_up-max(U_up,P_up)+0.5)','log(W_down-max(U_down,P_down)+0.5)']):
        coord_rows.append(dict(j=i,coordinate=name,negative=2*i+1,positive=2*i+2))
    coord_table=table(coord_rows,[('j','编码坐标j','i'),('coordinate','坐标含义','s'),('negative','−0.125候选ID','i'),('positive','+0.125候选ID','i')])
    calib=table(ordered([r for r in selection['calibration_overall'] if r['kind']=='outer']),
        [('arm','臂','s'),('F1_C','训练内C F1 %','pct'),('accuracy_C','训练内准确率 %','pct'),('CE_C','训练内CE','f'),('Brier_C','训练内Brier','f')])
    c_cost=outer['C_cost_original']['references'];cost_rows=[]
    for reference,values in c_cost.items():
        cost_rows.append(dict(reference=reference,deployment='总体',cost=values['overall']))
        cost_rows.extend(dict(reference=reference,deployment=SHORT[k],cost=v) for k,v in values['deployments'].items())
    cost=table(cost_rows,[('reference','参照','s'),('deployment','范围','s'),('cost','C代价 pp','pp')])
    source_overall=table(ordered(source['overall'],NEW),overall_cols)
    alias=table(outer['alias_L_P_Z_P'],[('left','左臂','s'),('right','右臂','s'),('matched_rows','匹配情境行','i'),
        ('changed_predictions','不同argmax行','i'),('max_probability_abs_difference','最大概率绝对差','f')])
    business=business_grid(outer['business_mean_C_U'],'U')
    rp_cm=next(x['matrix'] for x in outer['confusions_pooled_prediction_counts'] if x['arm']=='R-P')

    text=r'''# Full-RR2完整实验设计与结果报告

日期：2026年10月23日。实验：TRC1任务目标与训练风险一致性对照的Full-RR2恢复轮。

## 摘要

本轮已经完成全部训练、完整H预测与评分，并通过父监督器及独立进程的最终封存核验。576个折核单元、72个角色选择和432个最终逻辑模型全部完成；13,014次新LR拟合全部通过原数值门，1,694个历史候选经原训练矩阵数值复放后复用。

预登记主候选R-P的完整H结果为：F1_U 85.6177%、F1_C 88.9042%、六类宏F1 87.8087%，CE_U 0.555614、Brier_U 0.275634。R-P相对L-P、Z-P、S、Raw、M-P和R-G的六项确认性比较，其家族校正区间全部跨零。因而本轮没有建立“以合法C的真实post分类风险选漂移，能可靠改善未校准U业务”的新增效力证据，也没有证明该方法在所有意义上无效。

恢复型选择M-P的F1_U点估计86.1654%为本轮十臂最高，但M-P不是预登记主候选，不能在查看H后替换R-P或追加确认性胜利结论。C实践代价筛查通过，不能替代U主终点，也不是统计非劣性证明。

最有解释力的中间结果是：R-P在60/60正式角色中降低了选参使用的真实held-C CE，逐角色相对改善平均4.9638%，但这种改善没有可靠迁移到H上的U业务。源内选择成功、训练内C拟合和完整H效力必须分别表述。

## 1 研究问题与本轮相对历史实验的变化

本轮固定CC1生成器、167维表示、分类器形式和训练资源，仅检验“选择漂移时使用什么反馈”。比较如下：

- Z：不调整原CC1生成云，delta固定为0。
- M：按内容外C中的判别分数均值恢复目标选择delta。
- R：每个delta都充分拟合学生，再按内容外C真实post的六类CE选择delta。
- P与G：分别保留真实关联结构或使用匿名同内容关系，保持相同数据资源与候选预算。

因此，本轮不是新GAN，不是十维动态q，不是扩大网络，也不是重新搜索CC1局部残差池、生成视图数或正支撑分位数。Full-RR2与Full-RR1是同一科学设计的工程恢复，不将原Full-RR1的原子替换故障解释成分类负结果。

两个特别重要的命名：L-P/L-G是冻结的旧CC1 `CC-P-V/CC-G-V`，不是79.69%左右的旧H96 P-small；t=4是分类L2参数，不是温度，M=8才是生成视图数。

## 2 数据集、业务标签与统计单位

### 2.1 数据来源和有效队列

原始目录是`Datasets/extend/TrafficTracer-Content-Generalization-35-6Protocols-R5-20260927`。目录中的“35”和“R5”不是本轮最终成员数。本轮沿用上游冻结队列：四个TCP部署、六业务、30个全局内容、每业务5内容、每内容每部署4次访问，共480个不同父访问。

共同有效排他TCP连接共23,566对：SS 5,608、VLESS 5,957、Trojan 5,919、VMess 6,082。这些连接用于建立生成材料和访问摘要；分类对象仍是父访问，而不是单条flow、capture、PCAP或64URL类别。

| 部署 | 沿用的Extend配置审计 |
| --- | --- |
| SS | AES-256-GCM，无plugin/smux |
| VLESS | TCP+TLS，无REALITY/Vision/smux |
| Trojan | TCP+TLS |
| VMess | WS+TLS，security=auto；最终模式及alterId仍有历史记录边界 |

上述配置来自现有冻结审计，不沿用旧0916的Vision或SS cipher未知叙述。AnyTLS未取得本任务的排他TCP资格，Hy2没有本任务合格W缓存，二者没有进入本轮四部署分类。不能把本结果称作六协议完整比较。

### 2.2 六类及遮蔽业务

| 类别ID | 业务标签 | 本轮简称 | 被遮蔽为U的组 |
| --- | --- | --- | --- |
| 0 | bing.com::search_results_view | Bing搜索 | G1 |
| 1 | developer.mozilla.org::document_view | MDN文档 | G2 |
| 2 | github.com::repository_view | GitHub仓库 | G0 |
| 3 | wikipedia.org::article_view | Wikipedia文章 | G1 |
| 4 | youtube.com::search_results_view | YouTube搜索 | G0 |
| 5 | youtube.com::video_playback | YouTube播放 | G2 |

G0遮蔽GitHub仓库和YouTube搜索；G1遮蔽Bing搜索和Wikipedia文章；G2遮蔽MDN文档和YouTube播放。每个角色中C为其余四类，U为遮蔽的两类，但最终始终进行完整六分类。

### 2.3 正式角色和源内角色

| 项目 | 正式外层角色 | 源内描述任务 |
| --- | --- | --- |
| 角色数 | 5外折×4目标部署×3遮蔽＝60 | f0/i0下4角色组×3遮蔽＝12 |
| 全局训练内容 | 24，每业务4 | 18，每业务3 |
| 源部署 | 3个，每个提供六业务 | 2个，每个提供六业务 |
| 真实源访问 | 288 | 144 |
| 合法目标C | 16内容、64访问 | 12内容、48访问 |
| 目标U训练访问 | 8内容、32访问，两侧数值禁用 | 不开放实际目标U训练数值 |
| 留出query或H | 6内容、24访问/角色 | 6内容、24访问/任务 |

源内实际query部署映射为：SS角色组到VLESS，VLESS角色组到Trojan，Trojan角色组到VMess，VMess角色组到SS。role_target只是组织角色，不能将其作为源内实际测试部署名称。

完整H共有480次不同访问、30个全局内容。每次访问在三种遮蔽任务中分别评价，十臂共14,400条逻辑预测行；它们不是14,400个独立样本。源内六臂共1,728行，实际只有96次不同访问、6个query内容。源内任务不能当作额外的独立外部验证数据。

## 3 数据权限与防泄漏口径

1. 同内容在所有部署、全部重复、两侧及内部连接整体进入同一外折，不随机拆flow。
2. 每个C内折的持出内容同时从所有源部署训练数值中排除，而非只从目标C删除。
3. 源库六类业务的pre、post及标签可用。目标部署只开放C配对和标签；U两侧训练数值不参与核、尺度、CORAL、生成查询、分类拟合或选择。
4. 实际H-pre和源内query-pre始终没有读取。推理只接收冻结的真实post 167维摘要。
5. 每折所有训练可行候选先完成模型封存，才释放held-C真实post；全部72角色选择和最终模型封存后，才预测源内query与H-post；全部预测共同封存后，才释放评分标签。

这是一种受控API权限和日志保证，不宣称操作系统级隔离。历史访问日志缺失及156个派生文件SHA审计缺口保留，不能用新日志补造旧时序。

标签虽然用domain×activity定义，分类输入不包含IP、端口、SNI、域名字符串、URL、配对ID或显式协议ID。本轮每个目标角色分别训练、使用合法C校准；它不是一个协议身份未知的统一分类器，也不是完全未接触目标部署的零样本协议泛化。

## 4 167维访问表示与12维生成坐标

### 4.1 访问摘要

Z167-POS＝H96＋T11＋Q60-POS：

| 特征块 | 维度 | 定义 |
| --- | ---: | --- |
| H96 | 96 | 十项连接统计的固定物理分箱归一化直方图；四项字节统计各9箱，其余六项各10箱 |
| T11 | 11 | 十项统计的访问内总和取log1p，另加log1p连接数F |
| Q60-POS | 60 | 每统计只对正值连接取log1p后计算等权广义逆CDF分位数：.10/.25/.50/.75/.90/1；空正支撑置0，不插值 |

十项统计为W_up/down、U_up/down、P_up/down、E_up/down、packet方向run总数、unique-newbyte方向run总数。W是含重复传输的正payload字节，U是唯一TCP字节，P是正payload包数，E是正新字节事件数。FR_packet_runs按非空包方向序列计数：无非空包时为0，首个非空方向段记1，此后每次方向变化加1；不是只计切换次数。H96首箱仍保留零质量；Q60-POS不是丢掉零方向信息，也不是重新定义原FR。

### 4.2 连接生成与必要可行域

生成对象是12项方向统计(W、P、U、E、unique方向run、packet方向run各上下行)，不是167维向量直接平移。可行解码联合维持整数、零方向、上下界及方向交替等必要摘要约束，例如R_unique≤E≤U≤W、E≤P≤W、R_unique≤R_packet≤P。

12维编码用段数、方向差、事件余量、字节余量及packet余量表达。下表同时给出单坐标候选编号；零点候选ID为0。

{{COORD}}

其中N_unique为上下行unique run之和，D_unique/D_packet为相应上下行run差。packet_run_pair_surplus由packet总run减去给定unique run与方向差允许的最小packet run后除2得到。完整定义以原`feasible_connection.py`为准。

这只是必要摘要可行域，不保证某个摘要能构成真实TCP/协议会话，不生成PCAP，也不恢复明文、Vision阶段或精确协议开销K。

### 4.3 冻结CC1概率核

连接中心使用13个输入：十项连接log1p统计，加pre访问上下文log1p(F)、log1p(总U)、U_down零连接比例。带截距Ridge为14×12＝168个存储参数，alpha=1，偏置不惩罚，采用内容、访问、连接分层等权。

采样从pre上下文最近的8个训练内容构造局部池。完整12维残差共同抽样；访问共同残差模式在同一生成访问内共享donor内容和重复层，连接索引仍可不同。P使用真实同连接的内容LOCO残差；G使用同内容两侧匿名访问及连接的独立乘积，不恢复精确访问或连接身份桥。

局部解析残差均值被中心化，但有限M8样本的均值不必恰好为零；整数解码后的均值也不等于中心解码。各delta共用同一个原始M8随机云，不重新挑donor或抽取更有利随机样本。

## 5 分类器、训练材料与正则

分类器是自定义六类多项逻辑回归，不是sklearn默认模型，也没有新增神经网络。对训练内拟合的167维标准化输入x，logits＝Wx+b；模型存储6×167＋6＝1,008个参数。Newton处理softmax共同bias平移自由度，不为bias额外加正则。

固定目标为：

\[
J=\sum_i w_i\,CE(Wx_i+b,y_i)+0.0005(1+t)\|W\|_F^2,
\qquad t=4,
\]

即权重L2系数0.0025。加权CE的总质量已经是1，不再除以计算行数、访问数或类别数。beta=0.1替代CORAL槽中的10%，对应生成槽总质量1/30，而不是总训练质量10%。

| 槽位 | 输入 | 总质量 |
| --- | --- | ---: |
| source-real | 源真实post | 1/3 |
| source-CORAL | 源post经合法C拟合的CORAL变换 | 0.3 |
| source-generated | 源pre经目标P/G核生成M8视图 | 1/30 |
| C-real | 合法目标C真实post | 1/3 |

每类总质量固定为1/6，M8视图分摊各父访问的生成质量。不同候选、P/G及M/R使用同来源、标签、槽位和尺度。源内也使用matched-small规则，不复用旧CMA1中源生成质量2/3的特殊配方。

| 阶段 | 正式角色计算行 | 源内角色计算行 |
| --- | ---: | ---: |
| C内折训练 | 240＋240＋240×8＋48＝2,448 | 120＋120＋120×8＋36＝1,236 |
| 全C最终训练 | 288＋288＋288×8＋64＝2,944 | 144＋144＋144×8＋48＝1,488 |

这些是带质量计算行，不是独立采集访问。均值及总体标准差只由当前训练内真实源post和目标C-post拟合，std≤1e−12的维度按原规则将尺度置1。CORAL只从当前允许的源C业务和目标C训练数据拟合，协方差ridge=1；held-C、query和H不参与尺度或CORAL。

数值后端为CUDA float64：原LBFGS阶段最多1,024次更新，必要时最多32次Newton收尾；总政策仍为4,000次迭代、20,000次函数评价。原坐标最大梯度≤1e−5；独立目标及梯度重放误差≤1e−10；复用模型还必须与原sidecar目标差≤1e−10，材料、行组成和坐标指纹一致。不得以小变化早停代替验收。

## 6 25点候选、Mean与Risk反馈

### 6.1 候选不是模型容量搜索

\[
\mathcal D=\{0\}\cup\{\pm0.125e_j:j=0,\ldots,11\},\qquad
z_\delta=z_0+\mathrm{zscale}\odot\delta.
\]

每候选先在12维连接编码云上作用，再经原可行解码和原Z167-POS聚合，最后充分拟合LR。alpha、M、网络大小、概率温度及核结构均不搜索。非零候选若原解码失败则在Mean/Risk共同禁用，不clip、不重抽；零点或必需求解失败则停止。

### 6.2 Mean反馈

同一折、同一P/G关系下的delta0学生固定为教师h0。令Q为六类共同分量正交补上的6×5基，g0(x)=Q^T h0(x)。对每个held-C pre访问生成8视图，取五维分数平均，再计算与目标的平方误差并按内容等权：

\[
M_P(\delta)=\mathbb E_{c,r}\frac15
\left\|\frac18\sum_m g_0(\widetilde b_{c,r,m}(\delta))-g_0(b_{c,r})\right\|^2.
\]

G将右侧目标换成同内容匿名post bag的平均五维分数，不对访问ID建桥。组内post离散常数单独报告，不进入Mean选择或零点归一化。因此不能直接套用旧“匿名4×4平方损失加常数”在归一化选择下仍等价的结论。

Mean项本身不读取held-C业务标签，但教师已经经过业务监督训练，不能将其称为完全无监督目标。

### 6.3 Risk反馈

对每个delta先用相同训练材料充分拟合自己的学生h_delta，再在held-C真实post上计算完整六类CE：

\[
Q_K(\delta)=\mathbb E_{c\in C_{held},r}CE(h_{K,\delta}(b_{c,r}),y_c).
\]

这里不把U类别概率删除后重新归一化，不以生成物上的CE替代真实post CE，也不读取目标U训练数值。

四个C折先按held内容数汇总原M或Q，再计算：

\[
S_F(\delta)=\frac{\overline F(\delta)}{\max(\overline F(0),10^{-12})}
+\frac{\|\delta\|_2^2}{12},\qquad F\in\{M,Q\}.
\]

rho=1；在最小分数1e−4内视为tie，优先小范数再小候选ID。M接口不接收非零学生、其CE或Risk胜者；R接口只使用其允许的Q标量。

## 7 十个实验臂与公平性

| 臂 | 生成关系 | 选择或来源 | 解释 |
| --- | --- | --- | --- |
| S | 不新增当前生成材料 | 冻结强post参照 | 已有强目标侧基线，不是只见目标C的小模型 |
| Raw | 不做当前漂移生成 | 冻结直接补入口small参照 | 比较直接使用额外pre的已有方法 |
| L-P / L-G | 旧CC1 P-V/G-V | 冻结旧模型及原t选择 | 原方案参照，不回写旧结果 |
| Z-P / Z-G | 当前P/G概率核 | 固定delta0、t=4 | 本轮同训练规则零点参照 |
| M-P / M-G | 当前P/G概率核 | 四折Mean反馈选择 | 恢复目标选择对照 |
| R-P / R-G | 当前P/G概率核 | 四折真实held-C CE选择 | R-P为预登记主候选，R-G检验匿名关系替代 |

新六臂的比较更直接隔离选参目标。与L-P、S、Raw的比较还包含冻结历史管线差别，不能声称十臂除delta外完全相同。四个旧参照仅在正式H评价中复用；源内只报告当前六臂，不临时补造旧参照结果。

## 8 实际执行步骤与最终验收

1. 继承累计预算及历史封存，认证原源码、控制文件、补充索引和full-C complete.json；核验当前依赖版本。
2. 在新Full-RR2命名空间运行。只适配入口、来源认证、不可变预算快照和收尾，科学函数保持原字节。
3. 恢复1,550个原Full-RR1兼容候选与192个工程候选，精确重合48个，形成1,694个候选并集；不是1,742次独立候选。
4. 重建原key、M8云、训练矩阵、尺度和指纹。每个复用模型实际执行原目标数值复放；不直接复制62份旧receipt或旧评分。全部候选封存后才开held-C，重新计算合法M/Q。
5. 完成72角色×2关系×4折×25点。全部选择封存后进行全C最终拟合；选到同一候选的逻辑臂共享物理模型，不额外拟合。
6. 原56个t=4正式角色的112个零点在精确兼容后复用；原4个t=1角色的8个零点重新按t=4拟合。源内不复用旧生成质量不同的学生。
7. 封存432个新逻辑端点和240个旧参照逻辑引用，完成源内与H的post-only预测；所有预测共同封存后统一评分。
8. 子进程退出、日志关闭、发布器冻结后，独立进程读回封存字节及科学覆盖。返回码0本身不是完成证明。

| 工作量 | 实际结果 |
| --- | ---: |
| 折核单元 | 576/576 |
| P3候选求解或复放 | 14,400＝12,706次新拟合＋1,694次历史复放 |
| P3后角色选择 | 72/72 |
| 全C最终新拟合 | 308 |
| 最终旧零点引用并复放 | 112 |
| 最终不同物理候选来源 | 420＝308＋112 |
| 最终新逻辑端点 | 432；其中部分臂指向同一物理候选 |
| 本轮新拟合合计 | 13,014，全部accepted |
| 正式预测 | 14,400行 |
| 源内预测 | 1,728行 |
| 独立封存读回 | 73,061条核验记录，全部通过 |

最终状态为`complete_full_experiment_verified`，primary_error=null、closeout_errors为空。完成时间2026-10-23 08:02:38北京时间；从正式调度到最终封存约5小时55分15秒。新增活动保守计入22,011秒约6小时6分51秒，包含准备和尾部；继承8,716秒后累计30,727秒约8小时32分7秒。预算为累计15小时硬上限、12小时预计门，未启用18.75小时额度。

运行环境：Python 3.12.8、PyTorch 2.5.1、CUDA 12.4、NumPy 2.0.1、Pandas 2.2.3、Arrow 24.0.0，RTX 4060 Ti约16GiB。确定性算法开启、TF32关闭，训练与推理没有CPU回退。不得把历史冻结前向的CUDA Graph/8-stream测试写成本轮LR训练32模型并发的性能声明。

## 9 评分与统计口径

正式统计先在每个部署×遮蔽组内合并五个外折的120条六类预测，构造完整6×6混淆矩阵，再计算该遮蔽两类U的平均F1。最后对四部署、三遮蔽的12个cell等权平均；不是直接平均60个角色的F1，也不是删掉C后做二分类。

\[
F1_U=\frac1{12}\sum_{p,g}\frac12\sum_{k\in U_g}
\frac{2TP_{p,g,k}}{2TP_{p,g,k}+FP_{p,g,k}+FN_{p,g,k}}.
\]

C类误判为U会计入U的FP；因此U修复数、U准确率和F1_U不是同一个量。CE直接取真实类别负log概率；Brier为六个类别概率误差平方之和，不除6。F1越高越好，CE/Brier越低越好。

沿用原10,000次共享全局内容簇bootstrap：每业务从其5内容有放回抽5，所有部署、遮蔽和模型共享同一组内容权重。六项主比较各采用99.1667%名义区间，分位点为0.0041667与0.9958333，对应名义95%家族覆盖。

这些区间条件于已训练模型，不包含重新训练、模型选择及反复研究同一H的全部不确定性，不是外部盲测，也不保证严格有限样本覆盖。未新增bootstrap、温度校准或事后模型选择。

## 10 完整H主要结果

### 10.1 十臂总体

F1列单位为百分比；CE、Brier保留原量纲。

{{OVERALL}}

R-P相对S的F1_U点差为+1.4614个百分点，相对Raw为+0.2078，相对L-P/Z-P为−0.2773，相对M-P为−0.5477，相对R-G为+1.6693。不能只报告其中正向差值。

R-P的CE_U相对L-P略好，而Brier_U略差；它不是所有概率指标都同向退化，也不能从CE微小改善直接推出分类收益。M-P的最高F1_U点估计保留为描述结果，不将其改成新的确认性主方法。

### 10.2 六项确认性比较

{{PRIMARY}}

![预登记六项比较及区间](report-figures-20261023/primary-intervals.png)

六项区间全部跨零，既没有可靠正增量，也没有可靠负差异。例如R-P−L-P区间仍容许约1.31个百分点损害或0.92个百分点收益；不能称统计等效或证明无效。R-P−S虽然点差为正，其下界仍略低于零。

### 10.3 L-P与Z-P为何主比较完全相同

{{ALIAS}}

L-P与Z-P在1,440条正式评价情境上的argmax完全一致，因此F1及R-P相对二者的F1区间相同。但是最大类别概率差约0.147736；它们并非全部参数、概率或CE的精确别名。原t不同角色的重新拟合与其他历史差别不应被抹平。L-G与Z-G甚至存在1条argmax差异。

## 11 部署异质性

{{DEPLOYMENTS}}

![逐部署F1_U](report-figures-20261023/deployment-f1.png)

四部署表现明显不同。R-P相对L-P在SS约−0.620个百分点、Trojan约+0.037、VLESS约+0.432、VMess约−0.958；不支持所有协议一致获益的叙述。这些部署分项仅作描述，没有额外家族校正区间。

{{WORST}}

十臂的最差部署均为SS。R-P在SS的F1_U为80.5225%，仍高于S的74.7764%，但低于L-P的81.1422%。不能只报告合并均值而掩盖最差部署代价，也不能把SS最低分直接归因于某个协议封装机制。

## 12 逐业务结果与混淆结构

### 12.1 各业务在U身份下的F1

下表对每业务作为U的对应遮蔽组及四部署等权；不是把同业务在C中的成绩混进U。

{{BUSINESS}}

R-P相对L-P的业务F1_U点差依次约为：Bing+0.607、MDN+0.407、GitHub0、Wikipedia−1.735、YouTube搜索+1.207、YouTube播放−2.151个百分点。SS内部YouTube播放下降约8.602个百分点，同时YouTube搜索上升约5.544个百分点。每个业务在单部署仅5内容×4次＝20次访问，不能把这种分项解释为独立的大样本机制证明。

### 12.2 R-P完整六类混淆矩阵

行是真实类别，列是预测类别，类别ID见第2节。这里汇总四部署、三种遮蔽的评价情境：每类240行，总1,440行；每个真实访问重复出现在三个任务情境。该矩阵用于错误去向描述，不能用其混合F1替代第9节的正式等权F1_U。

{{MATRIX}}

主要混淆包括MDN与Wikipedia、Bing与MDN，以及YouTube搜索与播放。十个正式臂和六个源内臂的完整矩阵，以及逐部署、逐业务U/C表，见[完整结果附录](Full-RR2-results-appendix-20261023.md)。

## 13 错误修复与新增错误

所有比较均以R-P为候选，修复表示参照错误而R-P正确，新增表示参照正确而R-P错误。U每臂480个评价情境，C为960个情境；C含同一访问在两个遮蔽中的重复，不把这些行当成独立样本。

{{FLIPS}}

相对L-P，R-P在U修复3次却新增7次，净−4；在C修复8次、新增3次，净+5。相对M-P的U净−6；相对S的U净+8；相对R-G的U净+10。总修复数不能单独证明F1显著性，因为正式F1还取决于跨类别错误去向和部署、遮蔽等权。

相对L-P，U翻转按部署为SS修2增4、Trojan0/0、VLESS1/1、VMess0/2。其余详细翻转和平均概率变化均保存在附录及派生JSON中；没有根据这些错误重新训练或回选H上的候选。

## 14 C实践代价与三种C评价

C代价定义为参照F1_C减R-P的F1_C：正数是损害，负数是改善。主筛查参照S，总体允许不超过1个百分点、每部署不超过2个百分点；对L-P也作记录。

{{COST}}

两种参照的点实践筛查均通过。相对L-P，VMess约有0.0786个百分点C代价，其余部署改善；相对S全部部署改善。该筛查不构成统计非劣性证明，也不触发逐角色替换或新拟合。

需要严格区分：选择用held-C是C内内容外验证；下表calibration是最终模型训练内C；第10节F1_C则是H中属于C标签的未见内容。

{{CALIBRATION}}

训练内C几乎满分并不奇怪：这些真实C数值和标签已用于最终拟合。R-P训练内C F1约99.91%，而H-C为88.90%，不能把前者当作泛化效果，或据此断言U也应改善。

## 15 源内描述性结果

{{SOURCE}}

源内R-P的F1_U 76.0351%，低于Z-P的76.4815%与M-P的78.3366%；R-P高于R-G的73.7996%。这仅描述12个既定任务，只有6个query内容，不是新的60角色正式家族。没有根据这些query分数重选参数、改变角色、决定是否执行剩余外层或读取query-pre。

角色实际query部署映射和全部72个源内任务臂结果见附录。不能将SS角色组的源内结果称为SS测试结果，因为它实际在VLESS query上评价。

## 16 选择目标究竟改变了什么

### 16.1 正式60角色的held-C目标变化

相对改善定义为(F0−Fselected)/F0；正数为改善，负数为恶化。下表是逐角色相对改善的算术平均及中位数，不是恢复所有167维物理统计的MSE，也不是H上的收益。

{{MECHANISM}}

R-P在60/60角色降低Q，平均改善4.9638%、中位4.1102%，但M平均恶化97.7146%、中位恶化22.3923%。平均相对量受小分母和异质角色影响，不能把97.71%解读成全部特征恢复误差翻倍。M-P平均改善M约9.5545%，Q平均反而恶化约0.5054%，其中27个角色Q改善、33个恶化。

这说明Mean与Risk确实在优化不同反馈；它不是辅助项完全未生效或所有选择退回零点。但选参内Q改善也不是独立无偏效力检验，因为胜者本来就由这些Q值选择。

### 16.2 选择位置与零点率

{{SELECTION}}

M与R选择同一候选的正式角色比例仅为P的6/60和G的3/60。R-P有31/60选择下行唯一字节余量编码坐标log(U_down−E_down+0.5)，而M-P最常选择上行唯一字节余量坐标，19/60。候选号、方向和全部角色选择见附录。

不能从选择频率直接认定某坐标代表已定位的真实协议开销，或者证明内容级关联机制。它只说明当前有限方法族在合法C目标上偏好不同的操作。

### 16.3 为什么C选参改善不保证H-U提升

第一，Q只由目标C四业务评价，U业务只在源部署提供训练标签和材料。降低C的CE不等于降低U的六类F1风险。

第二，C内折训练、全C重新拟合与H未见内容是不同统计问题。P3使用较少源内容和目标C，P4回到全部合法训练内容；delta选择之后还要跨内容、跨业务和经最终重拟合迁移。

第三，CE、F1、Brier评价不同。CE能通过改变正确类别概率改善而不改变argmax，F1也受C到U的假阳性影响。完整H没有呈现预期的R-P对M-P或零点稳定增量，不能用单个局部目标下降代替整体裁决。

这些是设计与数据支持的解释边界，不是已唯一定位的因果来源。本报告没有更改生成器、放大残差、引入GAN或重新搜索分类器。

## 17 可以保留的结论与不能声称的结论

可以保留：本轮是实现完整、数值通过、权限按原合同执行的正式内部验证；Mean与真实post Risk选择产生了明确不同的候选与目标取舍；旧CC1 L-P依然是有竞争力的参照，C实践代价筛查通过。

尚未建立：R-P相对旧L-P、同规则零点、强post、Raw、Mean和Group的可靠新增F1_U；以精确身份为核心的独立贡献；从C校准向未校准业务U可靠迁移的任务收益。

不能声称：所有代理关联无用、所有生成模型无用、M-P已经成为新的显著胜者、概率恢复等于业务语义恢复，或本轮适用于未见协议、未见部署配置、跨日期、DIRECT到代理、单flow识别、64URL分类或无索引在线分段。

所有实验共用有限历史内容，H已被多次分析；不能把此前多次停止当成独立反证，也不能因本轮数值完整就把它称为外部盲测。后续若继续，应另立明确问题和验证范围，而非在本报告里回选更有利的臂或阈值。

## 18 结果来源与复核方式

本报告只读取已封存的预测、评分与元数据，没有训练、模型加载、新bootstrap或实际H-pre/目标U训练数值读取。完整数值、图表和附录由新的报告脚本生成；原报告、原实验输出、停止记录及封存均未覆盖。

- [完整结果附录](Full-RR2-results-appendix-20261023.md)：正式与源内逐部署、逐业务、混淆、选择和错误翻转。
- [本轮恢复合同](../../../outputs/task-risk-consistency-control-20261023/full-rr2-01/recovery-contract.json)。
- [最终父监督结项](../../../outputs/task-risk-consistency-control-20261023/full-rr2-01/supervision/finalization.json)。
- [独立读回](../../../outputs/task-risk-consistency-control-20261023/full-rr2-01/external-readback-01/verification.json)。
- [原六项主比较](../../../outputs/task-risk-consistency-control-20261023/full-rr2-01/outer/scores/primary.json)。
- [原C实践代价](../../../outputs/task-risk-consistency-control-20261023/full-rr2-01/outer/scores/C-cost.json)。
- [冻结预测结果诊断JSON](../../../outputs/task-risk-consistency-control-20261023/full-rr2-report-analysis-01/results.json)。
- [冻结选择诊断JSON](../../../outputs/task-risk-consistency-control-20261023/full-rr2-report-selection-01/selection.json)。
- [报告生成代码](../../../eval/trc1_full_rr2_report/build_detailed_report.py)、[预测分析代码](../../../eval/trc1_full_rr2_report/results_analysis.py)、[选择分析代码](../../../eval/trc1_full_rr2_report/selection_analysis.py)。

实现浏览入口为[训练材料](../../../eval/task_risk_consistency_control_full_rr1/fold_materials.py)、[LR求解](../../../eval/task_risk_consistency_control_full_rr1/student.py)、[Mean/Risk目标](../../../eval/task_risk_consistency_control_full_rr1/objectives.py)、[候选选择](../../../eval/task_risk_consistency_control_full_rr1/selection.py)、[正式评价](../../../eval/task_risk_consistency_control_full_rr1/evaluation.py)及[Full-RR2监督器](../../../eval/trc1_full_rr2/supervise.py)。这些链接便于阅读；复现时仍须采用恢复合同所认证的源码快照和哈希，而非假定工作区未来版本永远不变。

工程验收通过与方法有效是两种结论。本轮前者已经完成，后者应以第10节六项主比较及其有限统计范围为准。
'''
    substitutions={'COORD':coord_table,'OVERALL':overall,'PRIMARY':primary,'DEPLOYMENTS':dep,'WORST':worst,
        'BUSINESS':business,'MATRIX':matrix_md(rp_cm),'FLIPS':flips,'COST':cost,'CALIBRATION':calib,
        'SOURCE':source_overall,'MECHANISM':mechanism_table,'SELECTION':selection_table,'ALIAS':alias}
    for key,value in substitutions.items():text=text.replace('{{'+key+'}}',value)
    require('{{' not in text,'Unexpanded report table')
    MAIN.write_text(text.strip()+'\n',encoding='utf-8')

    appendix=['# Full-RR2完整结果明细附录','',
        '日期：2026年10月23日。与[主报告](Full-RR2-detailed-experiment-report-20261023.md)配套。所有新增汇总均为冻结预测的描述性整理，没有追加显著性检验。',
        '','## 1 正式与源内总体指标','',overall,'',source_overall,'',
        '## 2 正式逐部署完整指标','',dep,'',
        '## 3 正式业务在U与C身份下的F1','',
        '各表对其所属部署/遮蔽等权。C与U身份不可混为一个业务泛化指标；F1单位%。','']
    for scope in ['U','C']:
        appendix.extend([f'### 3 {scope} 总体','',business_grid(outer['business_mean_C_U'],scope),''])
        for p in PROTOCOLS:
            appendix.extend([f'### 3 {scope} {SHORT[p]}','',business_grid(outer['business_by_deployment_C_U'],scope,p),''])
    appendix.extend(['## 4 正式逐业务U与C的概率及分类指标','',
        'F1、precision、recall为各部署/遮蔽对应cell的平均，不能当作pooled混淆重算结果。',''])
    for scope in ['U','C']:
        rows=[dict(r,business=BUSINESS[LABELS.index(r['business'])]) for r in outer['business_mean_C_U'] if r['scope']==scope]
        rows=sorted(rows,key=lambda r:(ARMS.index(r['arm']),BUSINESS.index(r['business'])))
        appendix.extend([f'### 4 {scope}','',table(rows,[('arm','臂','s'),('business','业务','s'),('F1','F1 %','pct'),
            ('precision','precision %','pct'),('recall','recall %','pct'),('CE','CE','f'),('Brier','Brier','f')]),''])
    appendix.extend(['## 5 正式十臂混淆矩阵','',
        '均为评价情境计数：每矩阵1,440行、每类240，真实访问480。类别顺序固定为Bing、MDN、GitHub、Wikipedia、YT搜索、YT播放。正式F1_U仍以主报告等权cell定义为准。',''])
    for arm in ARMS:
        matrix=next(v['matrix'] for v in outer['confusions_pooled_prediction_counts'] if v['arm']==arm)
        appendix.extend([f'### 5 {arm}','',matrix_md(matrix),''])
    appendix.extend(['## 6 正式R-P错误翻转逐部署',''])
    rows=[dict(r,target=SHORT[r['target']],part='U' if r['is_U'] else 'C') for r in outer['error_flips_deployment_C_U']]
    appendix.extend([table(rows,[('reference','参照','s'),('target','部署','s'),('part','组','s'),('rows','情境数','i'),
        ('repaired','修复','i'),('added_error','新增','i'),('net_repaired','净修复','i'),('changed','类别改变','i'),
        ('mean_CE_delta','CE变化','f'),('mean_Brier_delta','Brier变化','f')]),''])
    appendix.extend(['## 7 源内逐实际query部署','',
        table(ordered_by_protocol(source['deployments']),[('query_deployment','实际query部署','s')]+overall_cols),'',
        '## 8 源内六臂混淆矩阵','',
        '每矩阵288逻辑行，每类48；实际96次访问，每次在三遮蔽重复。',''])
    for arm in NEW:
        matrix=next(v['matrix'] for v in source['confusions_pooled_prediction_counts'] if v['arm']==arm)
        appendix.extend([f'### 8 {arm}','',matrix_md(matrix),''])
    appendix.extend(['## 9 源内逐任务评价',''])
    import pandas as pd
    task_path=RUN/'source/scores/tasks.parquet'
    task_name=task_path.relative_to(ROOT).as_posix()
    task_expected=load(RUN/'source/scores/complete.json')['files'][task_name]
    require(sha(task_path)==task_expected,'Source task scores changed')
    tasks=pd.read_parquet(task_path).to_dict('records')
    appendix.extend([table(tasks,[('role_target','组织角色部署','s'),('query_deployment','实际query部署','s'),
        ('group','遮蔽','s')]+overall_cols),''])
    for scope in ['U','C']:
        appendix.extend([f'### 9 源内逐业务 {scope}','',business_grid(source['business_mean_C_U'],scope,arms=NEW),''])
    appendix.extend(['## 10 所有角色候选选择','',
        '组织角色部署与实际query部署分别保留；正式角色二者相同。',''])
    appendix.extend([table(selection['rows'],[('kind','范围','s'),('role_id','角色','s'),('query_deployment','实际query部署','s'),
        ('arm','臂','s'),('candidate_id','候选','i'),('coordinate','编码坐标','s'),('sign','方向','s'),
        ('M_relative_improvement','M改善 %','pct'),('Q_relative_improvement','Q改善 %','pct')]),''])
    appendix.extend(['## 11 选择坐标频数',''])
    freq=[]
    for kind in ['outer','source']:
        for arm in ['M-P','R-P','M-G','R-G']:
            for coordinate,n in summary[kind+'/'+arm]['coordinates'].items():
                freq.append(dict(kind=kind,arm=arm,coordinate=coordinate,n=n))
    appendix.extend([table(freq,[('kind','范围','s'),('arm','臂','s'),('coordinate','坐标','s'),('n','角色数','i')]),''])
    APPENDIX.write_text('\n'.join(appendix),encoding='utf-8')
    PUB.mkdir(parents=True)
    require(sha(original_report)==original_hash,'Original sealed report was modified')
    for name,expected in result['input_sha256'].items():require(sha(ROOT/name)==expected,'Input changed during reporting')
    outputs=[MAIN,APPENDIX,*sorted(FIG.glob('*.png'))]
    verification=dict(passed=True,training_performed=False,new_bootstrap_performed=False,
        actual_H_pre_reads=0,target_U_training_numeric_reads=0,original_sealed_report_unchanged=True,
        inputs={str(RESULT.relative_to(ROOT)):sha(RESULT),str(SELECTION.relative_to(ROOT)):sha(SELECTION),task_name:task_expected,
                **result['input_sha256']},outputs={str(p.relative_to(ROOT)):sha(p) for p in outputs},
        script_sha256=sha(__file__),formal_family_unchanged=6,formal_h_unique_visits=480,
        source_query_unique_visits=96,report_claims_are_not_new_confirmatory_tests=True)
    (PUB/'verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(passed=True,main=str(MAIN),appendix=str(APPENDIX),figures=len(outputs)-2,
        main_lines=len(MAIN.read_text(encoding='utf-8').splitlines()),appendix_lines=len(APPENDIX.read_text(encoding='utf-8').splitlines()))))

def ordered_by_protocol(rows):
    return [r for p in PROTOCOLS for r in ordered([x for x in rows if x['query_deployment']==p],NEW)]

if __name__=='__main__':main()
