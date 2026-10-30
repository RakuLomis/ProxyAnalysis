"""Read sealed OSC1 derivatives and write an additive results interpretation.

No model, kernel, original query feature, prediction replay, new scoring, or
bootstrap is used. Figures display already sealed points and intervals.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'outputs/origin-scatter-calibration-osc1/run-01'
FULL=BASE/'full'
DOC=ROOT/'docs/origin-scatter-calibration-osc1'
FIG=DOC/'figures'
REVIEW=BASE/'completed-results-review-20261029'
COMPLETE_SHA='1436edfc61f010644c6dcc5ed11cbc924c7c9e057833fe684bf5a20404d78767'
INPUTS={}
P='SRC-RP0';G='SRC-RG0'
MAIN=f'{P}::BW::L';OLD=f'{P}::O::L'


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for b in iter(lambda:stream.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def rel(path):return path.resolve().relative_to(ROOT).as_posix()


def checked(path,expected):
    assert sha(path)==expected, str(path)
    INPUTS[rel(path)]=expected
    return path


def read(path,expected=None):
    if expected is not None:checked(path,expected)
    else:INPUTS[rel(path)]=sha(path)
    return json.loads(path.read_text(encoding='utf-8-sig'))


def table(path,receipt):
    checked(path,receipt['files'][rel(path)])
    return pd.read_parquet(path)


def md(frame,columns,decimals=4):
    lines=['| '+' | '.join(columns)+' |','| '+' | '.join(['---']*len(columns))+' |']
    for row in frame.to_dict('records'):
        values=[]
        for c in columns:
            v=row[c]
            if isinstance(v,(float,np.floating)):v=f'{v:.{decimals}f}'
            values.append(str(v).replace('|','/'))
        lines.append('| '+' | '.join(values)+' |')
    return '\n'.join(lines)


def arm_name(value):
    return value.replace('SRC-RP0','P').replace('SRC-RG0','G')


def get_overall(frame,arm):return frame.set_index('arm').loc[arm]


def plot_comparisons(primary,mechanism):
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(1,2,figsize=(13.8,5.5),gridspec_kw={'width_ratios':[1.12,1]})
    names=[['BW-L vs O-L','BW-L vs TC-L','P vs G under BW-L','BW-L vs RR-L','BW-L vs S-L'],
           ['BW-F vs O-F','BW-F vs TC-F','Material x readout interaction']]
    for ax,records,labels,title in zip(axes,[primary,mechanism],names,
            ['LR primary family (99% intervals)','F mechanism family (98.333% intervals)']):
        for index,item in enumerate(records):
            point,lo,hi=[100*item[k] for k in ('estimate','lower','upper')]
            color='#20784b' if item['positive'] else '#c5423e' if item['negative'] else '#626b76'
            ax.errorbar(point,index,xerr=[[point-lo],[hi-point]],fmt='o',color=color,capsize=4,lw=1.8,ms=6)
            ax.annotate(f'{point:+.2f}',(point,index),xytext=(0,10),textcoords='offset points',ha='center',color=color)
        ax.axvline(0,color='#222',lw=1,linestyle='--')
        ax.set_yticks(range(len(labels)),labels);ax.invert_yaxis();ax.set_ylim(len(labels)-.5,-.7)
        ax.set_title(title,fontweight='bold');ax.set_xlabel('Change in U macro-F1 (percentage points)')
        ax.grid(axis='x',alpha=.2)
    fig.tight_layout();path=FIG/'OSC1-predeclared-comparisons.png'
    fig.savefig(path,dpi=190,bbox_inches='tight');plt.close(fig);return path


def plot_confusions(frame):
    fig,axes=plt.subplots(1,2,figsize=(13,5.6))
    labels=['Bing','MDN','GitHub','Wikipedia','YT search','YT video']
    matrices={}
    for ax,arm,title in zip(axes,[OLD,MAIN],['Original P-O-L','Calibrated P-BW-L']):
        part=frame[frame.arm.eq(arm)&frame.seed.eq(0)]
        cm=part.groupby(['truth','predicted'])['count'].sum().unstack(fill_value=0).reindex(index=range(6),columns=range(6),fill_value=0)
        matrix=cm.to_numpy();assert matrix.sum()==2880 and np.all(matrix.sum(1)==480)
        matrices[arm]=matrix.tolist()
        ax.imshow(matrix,cmap='Blues',vmin=0,vmax=480)
        for i in range(6):
            for j in range(6):ax.text(j,i,str(int(matrix[i,j])),ha='center',va='center',fontsize=10,
                color='white' if matrix[i,j]>260 else '#17212c')
        ax.set_xticks(range(6),labels,rotation=40,ha='right');ax.set_yticks(range(6),labels)
        ax.set_title(title,fontweight='bold');ax.set_xlabel('Predicted class');ax.set_ylabel('True class')
    fig.suptitle('Pooled role-event counts (2,880 per pipeline; descriptive, not the primary F1 aggregation)',fontsize=11)
    fig.tight_layout();path=FIG/'OSC1-original-vs-BW-confusion.png'
    fig.savefig(path,dpi=190,bbox_inches='tight');plt.close(fig);return path,matrices


def main():
    DOC.mkdir(parents=True,exist_ok=True);FIG.mkdir(exist_ok=True);REVIEW.mkdir(parents=True,exist_ok=True)
    complete=read(FULL/'complete.json',COMPLETE_SHA)
    assert complete['status']=='complete' and complete['passed'] and complete['error'] is None
    stat=read(FULL/'statistics/complete.json',complete['files'][rel(FULL/'statistics/complete.json')])
    model=read(FULL/'models-complete.json',complete['files'][rel(FULL/'models-complete.json')])
    overall=table(FULL/'statistics/overall-metrics.parquet',stat)
    deployment=table(FULL/'statistics/deployment-metrics.parquet',stat)
    business=table(FULL/'statistics/business-metrics.parquet',stat)
    flips=table(FULL/'statistics/error-flip-summary.parquet',stat)
    flip_business=table(FULL/'statistics/error-flip-business.parquet',stat)
    confidence=table(FULL/'statistics/confidence-and-branches-summary.parquet',stat)
    seeds=table(FULL/'statistics/seed-metrics.parquet',stat)
    costs=table(FULL/'statistics/C-cost.parquet',stat)
    confusions=table(FULL/'statistics/confusion-matrices.parquet',stat)
    geometry=table(FULL/'training-diagnostics/geometry.parquet',model)
    policies=table(FULL/'training-diagnostics/policies.parquet',model)
    primary=read(FULL/'statistics/primary-family.json',stat['files'][rel(FULL/'statistics/primary-family.json')])['comparisons']
    mechanism=read(FULL/'statistics/mechanism-family.json',stat['files'][rel(FULL/'statistics/mechanism-family.json')])['comparisons']
    replay=read(FULL/'statistics/independent-replay.json',stat['files'][rel(FULL/'statistics/independent-replay.json')])
    gpu=read(FULL/'engineering/GPU.json',read(FULL/'reports-complete.json',complete['files'][rel(FULL/'reports-complete.json')])['files'][rel(FULL/'engineering/GPU.json')])
    p0=read(BASE/'P0/origin-training-moments-complete.json')
    origin=table(BASE/'P0/origin-training-moments.parquet',p0)
    tail=read(FULL/'budget/closeout'/(Path(complete['budget_snapshot']).stem+'.json'))
    original=get_overall(overall,OLD);candidate=get_overall(overall,MAIN)
    allrows=[]
    order=[f'{m}::{d}::{r}' for m in (P,G) for d in ('O','BW','TC') for r in ('L','F')]+[f'{m}::O::{r}' for m in ('RR','S') for r in ('L','F')]
    for arm in order:
        row=get_overall(overall,arm)
        allrows.append(dict(方法=arm_name(arm),U_F1百分比=100*row.F1_U,C_F1百分比=100*row.F1_C,
            全六类F1百分比=100*row.F1_all,U_CE=row.CE_U,U_Brier=row.Brier_U,C_CE=row.CE_C))
    result_table=pd.DataFrame(allrows)
    pri=pd.DataFrame([dict(比较=x['name'],差值百分点=100*x['estimate'],下限=100*x['lower'],上限=100*x['upper'],
                          方向='正向' if x['positive'] else '负向' if x['negative'] else '不确定') for x in primary])
    mec=pd.DataFrame([dict(比较=x['name'],差值百分点=100*x['estimate'],下限=100*x['lower'],上限=100*x['upper'],
                          方向='正向' if x['positive'] else '负向' if x['negative'] else '不确定') for x in mechanism])
    fig1=plot_comparisons(primary,mechanism);fig2,matrices=plot_confusions(confusions)
    dep=[]
    for protocol in ('shadowsocks','vless','trojan','vmess'):
        d=deployment[deployment.query_deployment.eq(protocol)].set_index('arm')
        dep.append(dict(实际query部署=protocol,O_L_U_F1=100*d.loc[OLD,'F1_U'],BW_L_U_F1=100*d.loc[MAIN,'F1_U'],
            变化百分点=100*(d.loc[MAIN,'F1_U']-d.loc[OLD,'F1_U']),
            U_CE变化=d.loc[MAIN,'CE_U']-d.loc[OLD,'CE_U'],U_Brier变化=d.loc[MAIN,'Brier_U']-d.loc[OLD,'Brier_U']))
    biz=[]
    for label in business.label_id.unique():
        b=business[business.label_id.eq(label)&business.scope.eq('U')].set_index('arm')
        q=flip_business[(flip_business.comparison=='L1-BW-vs-original-L')&flip_business.label_id.eq(label)&flip_business.is_U.eq(True)]
        biz.append(dict(业务=label,O_L_U_F1=100*b.loc[OLD,'F1'],BW_L_U_F1=100*b.loc[MAIN,'F1'],
            变化百分点=100*(b.loc[MAIN,'F1']-b.loc[OLD,'F1']),修复=int(q.repaired.sum()),新增=int(q.new_error.sum())))
    fliprows=[]
    for x in flips[flips.candidate.eq(MAIN)].to_dict('records'):
        fliprows.append(dict(参照=arm_name(x['reference']),范围='U' if x['is_U'] else 'C',
            修复=int(x['repaired']),新增=int(x['new_error']),正确净变化=int(x['repaired']-x['new_error']),
            新增U到C=int(x['new_U_to_C']),修复U到C=int(x['repaired_U_to_C'])))
    conf=[]
    for arm in (OLD,MAIN,f'{P}::O::F',f'{P}::BW::F'):
        for outcome in ('all','wrong','correct'):
            q=confidence[confidence.arm.eq(arm)&confidence.scope.eq('U')&confidence.outcome.eq(outcome)]
            assert len(q)==1
            r=q.iloc[0]
            conf.append(dict(方法=arm_name(arm),U子集=outcome,CE=r.CE,平均置信度=r.confidence,
                真类概率=r.true_probability,线性margin=r.linear_margin,谱margin=r.Fourier_margin,谱RMS=r.Fourier_RMS))
    specrows=[]
    for s in (2026102701,2026102702,2026102703):
        sf=seeds[seeds.seed.eq(s)].set_index('arm')
        ff=flips[flips.comparison.eq('F1-BW-vs-original-F')&flips.candidate_seed.eq(s)&flips.is_U.eq(True)].iloc[0]
        specrows.append(dict(seed=s,O_F_U_F1=100*sf.loc[f'{P}::O::F','F1_U'],BW_F_U_F1=100*sf.loc[f'{P}::BW::F','F1_U'],
            变化百分点=100*(sf.loc[f'{P}::BW::F','F1_U']-sf.loc[f'{P}::O::F','F1_U']),
            U修复=int(ff.repaired),U新增=int(ff.new_error)))
    ctable=costs.copy();ctable['代价百分点']=100*ctable.delta_F1_C
    ctable['允许损失百分点']=100*ctable.allowed_loss
    for k in ('candidate','reference'):ctable[k]=ctable[k].map(arm_name)
    geometry_summary=geometry.groupby(['material','design'])[['T_T','T_B','T_W']].mean().reset_index()
    source_o=origin[origin.scope.eq('U')].groupby(['material','block'])[['T_T','T_B','T_W','rho_W']].mean().reset_index()
    blocks=source_o.pivot(index='material',columns='block',values='T_T').reset_index()
    policy_summary=policies.groupby(['query_deployment','kind']).agg(任务=('source_task_id','size'),
        alpha_B平均=('alpha_B','mean'),alpha_W平均=('alpha_W','mean'),父内系数为0=('alpha_W',lambda v:int((v==0).sum()))).reset_index()
    ce=[]
    opts=[]
    for e in model['endpoint_registry']:
        o=e['optimizer'];opts.append(dict(material=e['material'],design=e['design'],rule=e['rule'],**o))
    opts=pd.DataFrame(opts)
    missing_ce=opts.data_CE.isna()
    opts.loc[missing_ce,'data_CE']=opts.loc[missing_ce,'objective']-opts.loc[missing_ce,'regularization']
    assert np.isfinite(opts.data_CE).all() and (opts.data_CE>=-1e-12).all()
    train=opts.groupby(['material','design','rule'])[['data_CE','regularization']].mean().reset_index()
    trace_err=[]
    for (tid,mat,cls),part in geometry.groupby(['source_task_id','material','class_id']):
        q=part.set_index('design');trace_err.append(abs(q.loc['BW','T_T']-q.loc['TC','T_T']))
    labels=['Bing搜索','MDN文档','GitHub仓库','Wikipedia文章','YouTube搜索','YouTube播放']
    snapshot=Path(complete['budget_snapshot']).stem
    lines=['# OSC1完整源内实验：结果分析与阶段结论','',
        '日期：2026-10-29。','',
        '**实验已经正常完成。本轮不支持“合法C估计的原坐标散布收缩能够改善真实post分类”：主候选P-BW-L相对原P-O-L显著下降，F读出也显著下降。P-BW-L相对同结构G-BW-L仍有正向差异，但没有超过原P、RR或StrongPost。**','',
        '本文件是对已封存结果的追加解释，不覆盖[自动完整实验报告](full-source-complete-report.md)、任何旧停止、模型、预测或统计。本次只读取已封存统计／训练派生表，绘制已有区间，没有重训、重新推理、评分或bootstrap。','',
        '## 1. 完成状态与独立核验','',
        f'- 最新会话：`{snapshot}`，`status=complete`、`passed=true`、`error=null`。',
        '- 120/120源内任务、3840唯一端点全部完成；1920个新BW/TC读出、1920个原参照，未出现精确identity别名。',
        '- 92160条物理预测、138240条逻辑seed事件；真实支持仍为18个内容、288次不同访问。',
        f'- 预算账面累计{complete["activity_seconds"]:.3f}秒；含最后收尾核验{tail["verified_cumulative_activity_seconds"]:.3f}秒，约76分15秒。未达到7200秒预计门或9000秒硬上限。',
        '- 模型全局门后读取120份query-post；全部预测封存后读取120份标签。实际H、query-pre及目标U训练数值读取为0。',
        '- 独立模型文件核验8164成员通过；最终报告／预测／统计等336条哈希声明、293个不同文件复核通过，无缺失或SHA错误。',
        f'- 独立统计重放：物理误差{replay["physical_max_error"]:.3g}、逻辑误差{replay["logical_max_error"]:.3g}，家族区间误差{replay["family_interval_max_error"]}。','',
        '检查开始时，训练已完成而进程正在全局模型认证；CUDA较低与阶段心跳暂停并不等于停止。旧completion里的合成KeyError属于历史会话，随后已由真实完成记录更新。','',
        '## 2. 实验设计：检验了什么','',
        '研究问题固定为：保持RR类别位置和原八视图训练槽，从合法C内容外生成与真实C边际估计收缩规则，能否改善未校准业务U的真实post分类？父间优先分配是否优于等总trace的一般收缩？','',
        '| 设计 | 定义 | 作用 |','| --- | --- | --- |',
        '| O | 原已对齐RR类别均值的P/G材料 | 原材料参照 |',
        '| BW | 类别中心＋alpha_B×父间偏差＋alpha_W×父内偏差 | 从C定总trace，按预登记政策优先保留父间变化 |',
        '| TC | 类别中心＋gamma×整体类内偏差 | 每个U业务与BW同均值、同总trace，统一缩放B/W |',
        '| RR | 适配源真实post的U＋真实C | 合法真实材料参照 |',
        '| S | 原StrongPost资源与权重 | 强单侧参照 |','',
        'P/G使用同一校准算法与预算，各自从对应C生成分布估计系数，共享真实C-post边际散布；不把G的内容均值重复当真实方差。',
        '一条trace方程无法识别两个真实方差分量。本轮额外规定0≤alpha_W≤alpha_B≤1并优先最大化alpha_B；它是待检验政策，不是C数据证明父内变化无用。',
        '已有源post通过CORAL及RR类别位置进入流程；本轮不执行会代数抵消源post的ADD等价公式，不增加MoE、LayerNorm或跨父混合。','',
        '## 3. 数据、权限、训练材料与模型','',
        '分类对象仍是父访问。四TCP部署为SS/VLESS/Trojan/VMess，六业务为Bing搜索、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索与播放；不含Hy2/AnyTLS。',
        '120源内任务来自60父角色各两个任务。每任务两源部署144次训练访问；伪目标C四类12内容48访问；伪目标U两类六内容24访问两侧数值禁用。query六内容24访问，U8/C16。',
        '生成风险为真实C48＋源U48父×8视图＝432行；质量分别1/72、1/1152，总和1、每类1/6。RR为96行，S为336行，均沿原合法权重。没有为收缩方法增加C质量或减少U标签质量。',
        'C每内容的生成核完整排除该内容，只用其余11内容，内部供体LOCO最少10内容；所有C生成封存后，新增矩估计器才读取真实C边际。共同分类坐标本来允许使用完整C-post，不能声称其尺度也完全held外。',
        '所有部署／重复／两侧／内部flow随全局内容整体划分；分类器数值输入不包含IP、端口、SNI、域名字符串、协议身份或访问ID。','',
        '| 配置 | 固定值 |','| --- | --- |',
        '| 输入 | Z167-POS＝H96＋T11＋Q60-POS |',
        '| L | 167维多项LR，完整六类竞争 |',
        '| F | 167维线性＋64维冻结RFF，32对频率，RF167正则 |',
        '| 正则 | t=4；lambda_x=.0025；F的lambda_F=.0025；bias不惩罚 |',
        '| F初始化 | 同新材料已充分求解L，谱权重为0；随后全部W/V/b共同求解 |',
        '| 频率seed | 2026102701、2026102702、2026102703 |',
        '| 求解 | CUDA float64、四streams，1024 LBFGS＋最多32 Newton，4000迭代/20000函数评价 |',
        '| 验收 | 原坐标梯度≤1e−5；目标及梯度独立重放<1e−10 |',
        '| 推理 | 仅真实post167维；原mu/scale及Omega；不对query施加BW/TC |','',
        '## 4. 实施步骤与实际计算','',
        '按合同先完成P0账本／P1合成／P2先导；保留调度名单修订。完整启动后修正预测传参与固定恢复计数接口，并用人工3840端点/92160预测测试启动、预测、标签后置及幂等读回。',
        '最新完整会话复用27个已完成作用域、补齐93项；此前的19个先导/工程作用域和8个完整启动作用域都在同一120集合内，没有重复计作独立样本或新拟合。',
        '全部模型封存→query-post冻结推理→全预测封存→标签读取与评分→两组统计→报告封存。最终新读出精确为1920。',
        '当前新端点最大梯度9.9994911e−6，目标重放最大1.2490e−16、梯度重放最大2.5262e−17；LBFGS最多93、函数评价97、Newton0。已有端点同样满足原门。因此当前负结果不是未收敛模型的业务评分。','',
        '## 5. 全部16方法的真实query结果','',
        'F1以百分比展示，差异均用百分点；CE与Brier保持原值。F为三seed完整指标的均值，不是平均概率集成。','',
        md(result_table,list(result_table.columns)),'',
        '最直接的变化是：P-O-L 75.3635%→P-BW-L 71.4269%；P-O-F 73.1212%→P-BW-F 71.4201%。TC点估计稍高于BW，但仍低于原O。','',
        '## 6. 预登记统计结论','',
        '### 6.1 五项LR主家族：99%校正区间','',md(pri,list(pri.columns)),'',
        '该家族为1项正向、3项负向、1项不确定。主候选相对原O、RR、S均为负；保父间BW相对等trace TC未显示可靠优势。',
        'P-BW-L相对G-BW-L的+2.4199个百分点可以保留，但它是两条完整P/G生成及校准管线的差异，不单独识别新增C矩估计是否需要精确身份。两条管线均相对自己的O下降，不能将这个相对优势写成增强成功。','',
        '### 6.2 三项F机制家族：98.333333%区间','',md(mec,list(mec.columns)),'',
        '正向交互必须展开：原O的F−L＝−2.2423个百分点；BW的F−L约−0.0068个百分点，差中差为+2.2355。**这表示F与L的差距缩小，主要因为L下降更多；F自身也下降1.7011个百分点，不能称非线性分类得到了提升。**',
        '两家族共享10000次按业务分层的18内容簇抽样，分别解释；没有将8项再当作一个未经校正的成功家族。区间条件于固定模型，并不包含重新采集或独立重训练的不确定性。','',
        '![预登记两组比较](figures/OSC1-predeclared-comparisons.png)','',
        '## 7. 退化分布：四部署、六业务及逐seed','',
        '以下分项为已封存点估计，没有追加分项显著性检验。部署使用实际query_deployment，不把role_target组织标签称为测试部署。','',
        md(pd.DataFrame(dep),list(dep[0].keys())),'',
        md(pd.DataFrame(biz),list(biz[0].keys())),'',
        '退化不是只发生于一个协议或旧YouTube例外：四部署、六个U业务的F1点估计均下降，MDN与Bing最明显，VLESS的下降最大。','',
        md(pd.DataFrame(specrows),list(specrows[0].keys())),'',
        'F的三个seed均下降；它们共享内容与访问，不能当作三份独立外部验证。','',
        '## 8. 错误翻转与混淆矩阵','',
        '下表是L在120任务上的角色事件计数：每管线U960、C1920，并非独立访问数；L只使用seed0。','',
        md(pd.DataFrame(fliprows),list(fliprows[0].keys()),0),'',
        'P-BW-L相对P-O-L：U修复20、新增88，净少68个正确；88个新增U错误中86个是U→C。U→C总数261→336，U内部误分类22→15；反方向C→U109→70。',
        'C修复48、新增29，净增加19个正确，C accuracy提高0.9896个百分点；但C-F1下降1.3485个百分点。一项直接原因是U→C新增假阳性损害C类别precision；C内部误分也从206升至226。C accuracy只看真实C行，因此两者并不矛盾。',
        '这支持“当前材料变化使真实U更容易落到C决策区域”的描述。由于C/U每类质量始终1/6，不能归因于偷偷提高C权重；具体哪部分几何或拟合变化造成这一移动，仍未由本轮单独识别。','',
        '![O与BW完整六类混淆](figures/OSC1-original-vs-BW-confusion.png)','',
        '图是2880个角色事件的描述性汇总，每行真类480；它不是主报告的协议×mask等权U-F1估计器，也不构成新增独立样本。完整分部署、mask、seed矩阵保留在原confusion-matrices表。','',
        '## 9. 概率代价与谱分支','',
        md(pd.DataFrame(conf),list(conf[0].keys()),6),'',
        'P-BW-L的U-CE从0.947382升到1.164229，Brier从0.440654升到0.548152；F两项也同时恶化。',
        '不能简单解释为“整体更加自信”：L的U平均置信度0.816727→0.792459，错误组平均置信度0.746420→0.743658，均下降。但错误数283→351，错误组真类概率0.179893→0.161391；原统计中≥0.9置信错误75→106，≥0.99由16→23。更准确的描述是错误增多、真类概率下降，高置信错误的绝对数量增加。',
        'P-F的真实query谱RMS从0.243992降至0.018980，平均谱真类margin从−0.526793缩到−0.020950；同时线性margin从1.738669降到0.805695，总margin从1.211876降到0.784744。',
        '谱负向分量减弱与完整模型改善是不同问题，本轮前者发生、后者没有发生。不同模型的最强竞争类别可能不同，margin变化不是独立因果贡献；谱RMS变小也不证明Jensen均值问题已被完全消除。','',
        '## 10. C实践代价','',
        md(ctable,['candidate','reference','scope','query_deployment','代价百分点','允许损失百分点','passed']),'',
        'BW-L相对原O总体−1.3485个百分点、VMess−2.4470个百分点，超过原1/2个百分点范围；BW-F总体−1.0196个百分点、VMess−2.1435个百分点，也未通过，不能先四舍五入到1.00后当作合格。相对StrongPost，两读出总体约−5.44个百分点，四部署均超过2个百分点。','',
        '## 11. 原空间散布：假设哪部分成立，哪部分没有成立','',
        '### 11.1 散布失配得到直接测量','',
        md(source_o[source_o.block.eq('x167')],['material','T_T','T_B','T_W','rho_W'],6),'',
        '这里是标准化167维原坐标，不是旧0.7633等64维谱trace。P、G各240个任务—U业务单元都比对应RR具有更大原空间总trace。P/RR单元比值均值约15.1436、中位数11.9415；G/RR均值19.1396、中位数16.2962。比值均值不是均值的比，父内比例宏平均也不同于总trace加权比例。',
        'RR/S按M1计算行表示总体协方差，不把其W=0解释为真实条件随机性不存在。','',
        '### 11.2 收缩实际非常强','',
        md(policy_summary,list(policy_summary.columns),6),'',
        'P有110/120、G有118/120条C政策把alpha_W设为0，并进一步收缩父间结构；剩余P10项全部来自SS、G2项来自VMess。没有identity或放大分支。这是强支撑压缩，不能只称为轻微“配平二阶尺度”。','',
        md(geometry_summary,['material','design','T_T','T_B','T_W'],6),'',
        f'BW/TC业务均值保持，B/W按合同缩放；全120任务的BW/TC总trace差最大{max(trace_err):.3g}。因此本轮不是干预没有进入材料。',
        'BW和TC确实同均值、同总trace，但BW几乎删除了父内变化，TC仍将部分散布留给父内；BW没有可靠超过TC。C估计系数迁移至U，也不保证其trace等于U的真实分布或RR。','',
        '### 11.3 总trace接近，不代表各物理块均适配','',
        md(blocks,['material','H96','T11','Q60','x167'],6),'',
        'P的原散布过大主要来自H96与Q60；T11的平均trace为5.543674，反而低于RR的6.815316。统一两层收缩对每个块的协方差都不会放大，因此不能补足这种T11欠散布。',
        '这是完整标量trace目标的一项明确限制，不是已经证明T11造成分类损害的因果结论。匹配总量没有识别哪些分类方向该保留、也没有估计真实条件父内方差；后者在每父一个真实post下本来无法直接识别。','',
        '### 11.4 训练更容易，不等于迁移更好','',
        md(train,['material','design','rule','data_CE','regularization'],6),'',
        '旧L的摘要未单独保存data_CE，表中按已封存objective−regularization代数复原；F采用原保存字段，没有重新评分。新材料训练CE明显下降，但这些是各自材料上的训练风险，不是同一真实测试集。真实query性能反向下降说明：优化充分、材料易分类与生成→真实迁移是三个不同问题。','',
        '## 12. 执行、CUDA与审计限制','',
        f'GPU为{gpu["device"]}，最新完整会话平均利用率{gpu["mean_utilization_percent"]:.2f}%、峰值{gpu["max_utilization_percent"]:.0f}%；Torch峰值allocated {gpu["torch_peak_allocated_MiB"]:.2f} MiB（{gpu["torch_peak_allocated_MiB"]/1024:.2f} GiB）、reserved {gpu["torch_peak_reserved_MiB"]:.0f} MiB，整卡占用峰值{gpu["max_device_memory_MiB"]:.0f} MiB。',
        '大量C内容外子核、M8采样聚合、认证与小型凸求解使GPU负载间歇。全局模型认证阶段曾没有新心跳，随后自动完成预测与统计；该阶段不是新的业务失败。',
        '接口停止、合成fixture修订、源码交接和先导错误名单归档均保留。一次控制台中断未完整flush当前作用域日志，已明确保留缺口并从最后检查点到补记时点保守收费约198.61秒；不能将该上界当精确GPU训练时长，也不补造历史日志。最终源内post/标签阶段顺序及封存已独立核验。',
        '完整轮没有覆盖旧模型、结果或P0—P2记录。先导的物理范围诊断也仍保留：原O与新摘要都可能越过原始直方图或分位数范围，故本轮是训练特征干预，不是合法TCP生成；没有静默裁剪。','',
        '## 13. 研究判断与建议','',
        '1. **可以保留的测量结论**：当前标准化原空间存在明显生成／真实参照散布差异；C内容外校准和原坐标干预能被正确实现，P管线在BW条件下仍优于G。',
        '2. **当前方法结论**：C驱动、优先保父间的BW收缩没有改善任务，反而可靠损害原L和F的真实U表现，且C实践代价不合格。应停止将这套固定策略升级为新主方法。',
        '3. **正向交互的边界**：F/L差距缩小，不等于F变好；不能以谱负margin减弱掩盖整体下降。',
        '4. **不能扩展的否定**：不能据一组标量政策否定所有原空间二阶建模、真实配对信息或其他生成器；也不能把条件P/G差异独立归因于新增C身份监督。',
        '5. **本轮结项**：保留原O与现有有效参照，不按当前query结果重新选alpha或物理块，不自动追加实际H、MoE、频率或更大网络。后续若研究分类方向保持，应另立有限问题与对照，而不是改写这轮失败记录。','',
        '当前75%／71%是120源内任务的结果；历史完整H上的L-P 85.8950%属于不同训练与评价口径，不能直接相减作为本轮退化幅度。','',
        '## 14. 主要产物','',
        '- [自动完整报告](full-source-complete-report.md)',
        '- [P0—P2最终验收与预算报告](P0-P2-final-engineering-and-budget-report-20261029.md)',
        '- [完整源内恢复合同](../../plan/OSC1-full-source-recovery-contract-20261029.md)',
        '- [正式完成回执](../../outputs/origin-scatter-calibration-osc1/run-01/full/complete.json)',
        '- [五项LR主比较](../../outputs/origin-scatter-calibration-osc1/run-01/full/statistics/primary-family.json)',
        '- [三项F机制比较](../../outputs/origin-scatter-calibration-osc1/run-01/full/statistics/mechanism-family.json)',
        '- [完整统计表目录](../../outputs/origin-scatter-calibration-osc1/run-01/full/statistics/)',
        '- [训练政策表](../../outputs/origin-scatter-calibration-osc1/run-01/full/training-diagnostics/policies.parquet)',
        '- [训练几何表](../../outputs/origin-scatter-calibration-osc1/run-01/full/training-diagnostics/geometry.parquet)',
        '- 复现本追加分析：`D:/Tools/Anaconda/envs/Pytorch312/python.exe eval/osc1_full_results_review_20261029.py`。该脚本只消费封存派生结果。','']
    path=DOC/'full-source-results-analysis-20261029.md'
    path.write_text('\n'.join(lines),encoding='utf-8')
    derivatives=dict(overall=result_table,LR_primary=pri,F_mechanism=mec,deployment=pd.DataFrame(dep),business=pd.DataFrame(biz),
                     error_flips=pd.DataFrame(fliprows),probability=pd.DataFrame(conf),seed=pd.DataFrame(specrows),
                     policies=policy_summary,geometry=geometry_summary,training_CE=train,C_cost=ctable)
    outputs=[path,fig1,fig2]
    for name,value in derivatives.items():
        out=REVIEW/(name+'.parquet');value.to_parquet(out,index=False);outputs.append(out)
    obj=dict(passed=True,completed_experiment_sha256=COMPLETE_SHA,report=rel(path),
        inputs=INPUTS,files={rel(p):sha(p) for p in outputs},confusions=matrices,
        new_training=False,new_inference=False,new_scoring=False,new_bootstrap=False,
        original_results_modified=False,actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        source_script=rel(Path(__file__)),source_script_sha256=sha(Path(__file__)))
    (REVIEW/'complete.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(dict(passed=True,report=str(path),primary=pri.to_dict('records'),new_experiment=False),ensure_ascii=False))


if __name__=='__main__':main()
