"""WVI1 final report from its sealed statistical derivatives only."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import hashlib
import json
import math
import os
import uuid

import numpy as np
import pandas as pd

NAMES = {
    'SRC-RP0::O::F': 'P-O-F', 'SRC-RP0::W50::F': 'P-W50-F',
    'SRC-RP0::W0::F': 'P-W0-F', 'SRC-RP0::T50::F': 'P-T50-F', 'SRC-RP0::O::L': 'P-L',
    'SRC-RG0::O::F': 'G-O-F', 'SRC-RG0::W50::F': 'G-W50-F',
    'SRC-RG0::W0::F': 'G-W0-F', 'SRC-RG0::T50::F': 'G-T50-F', 'SRC-RG0::O::L': 'G-L',
    'RR::O::F': 'RR-F', 'S::O::F': 'S-F'}
ORDER = list(NAMES)


def _require(condition, message):
    if not bool(condition):
        raise RuntimeError('WVI1 report: ' + message)


def _fs(path):
    value = str(Path(path).absolute())
    if os.name == 'nt' and not value.startswith('\\\\?\\'):
        value = '\\\\?\\UNC\\' + value[2:] if value.startswith('\\\\') else '\\\\?\\' + value
    return Path(value)


def _sha(path):
    h = hashlib.sha256()
    with _fs(path).open('rb') as f:
        for part in iter(lambda: f.read(1024*1024), b''):
            h.update(part)
    return h.hexdigest()


def _clean(value):
    if isinstance(value, dict):
        return {str(k): _clean(v) for k,v in value.items()}
    if isinstance(value, (list,tuple,np.ndarray)):
        return [_clean(v) for v in value]
    if isinstance(value, np.generic):
        return _clean(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, Path):
        return str(value)
    return value


def _put(path, content):
    path = _fs(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        _require(path.read_bytes() == content, 'unequal existing report output: ' + str(path))
        return
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with temp.open('wb') as f:
        f.write(content);f.flush();os.fsync(f.fileno())
    os.replace(temp,path)


def _read_table(root,out,receipt,name):
    path=out/'statistics'/(name+'.parquet')
    key=_fs(path).resolve().relative_to(_fs(root).resolve()).as_posix()
    _require(key in receipt['files'] and _sha(path)==receipt['files'][key], 'sealed statistic '+name)
    return pd.read_parquet(_fs(path))


def _fmt(value):
    if value is None or (isinstance(value,(float,np.floating)) and not math.isfinite(float(value))):return 'NA'
    if isinstance(value,(bool,np.bool_)):return '是' if value else '否'
    if isinstance(value,(float,np.floating)):
        return f'{value:.6e}' if 0<abs(value)<1e-4 else f'{value:.6f}'
    return str(value).replace('|','\\|').replace('\n',' ')


def _table(frame,columns=None,limit=None):
    if not isinstance(frame,pd.DataFrame):frame=pd.DataFrame(frame)
    if not len(frame):return '该口径无记录。'
    columns=[c for c in (columns or frame.columns.tolist()) if c in frame]
    subset=frame[columns].head(limit) if limit else frame[columns]
    lines=['| '+' | '.join(columns)+' |','| '+' | '.join(['---']*len(columns))+' |']
    lines+=['| '+' | '.join(_fmt(x) for x in row)+' |' for row in subset.itertuples(index=False,name=None)]
    if len(subset)<len(frame):lines+=['',f'正文按固定顺序展示{len(subset)}/{len(frame)}行；附件保留全部分项。']
    return '\n'.join(lines)


def _display(frame):
    d=frame.copy()
    for key in ('arm','candidate','reference'):
        if key in d:d[key]=d[key].map(lambda x:NAMES.get(x,x))
    if 'arm' in frame:
        d['_order']=frame.arm.map(dict(zip(ORDER,range(len(ORDER)))))
        d=d.sort_values(['_order']+[k for k in ('query_deployment','group','seed','label_id','scope','outcome') if k in d]).drop(columns='_order')
    for name in list(d.columns):
        if name.startswith('F1') or name.startswith('accuracy'):
            if pd.api.types.is_numeric_dtype(d[name]):d[name]=d[name].map(lambda v:f'{100*v:.4f}%')
    return d


def _plots(doc,overall,primary,flip_summary,quality):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
                         'figure.dpi':120,'savefig.dpi':180})
    files=[]
    def save(fig,name):
        b=BytesIO();fig.savefig(b,format='png',bbox_inches='tight',metadata={'Software':'WVI1 matplotlib'})
        path=doc/'figures'/name;_put(path,b.getvalue());files.append(path);plt.close(fig)
    d=overall.set_index('arm').loc[ORDER].reset_index()
    fig,ax=plt.subplots(figsize=(11,4.4))
    pos=np.arange(len(d))
    ax.bar(pos-.18,100*d.F1_U,.36,label='U F1',color='#3478a6')
    ax.bar(pos+.18,100*d.F1_C,.36,label='C F1',color='#e39a55')
    ax.set_xticks(pos,[NAMES[x] for x in d.arm],rotation=35,ha='right');ax.set_ylabel('F1 (%)')
    ax.set_ylim(0,100);ax.legend(ncols=2);ax.set_title('Source-query results: equal deployment/mask, mean seed metrics')
    save(fig,'source-query-F1.png')
    fig,ax=plt.subplots(figsize=(8.5,3.9))
    dd=pd.DataFrame(primary)
    x=100*dd.estimate.to_numpy();lo=100*dd.lower.to_numpy();hi=100*dd.upper.to_numpy();y=np.arange(len(dd))
    for j in range(len(dd)):
        color='#238b45' if dd.iloc[j].positive else '#cb4b40' if dd.iloc[j].negative else '#777777'
        ax.plot([lo[j],hi[j]],[j,j],color=color,lw=2);ax.plot(x[j],j,'o',color=color)
    ax.axvline(0,color='black',lw=.9);ax.set_yticks(y,[x.split('-')[0]+': vs '+NAMES[r] for x,r in zip(dd.name,dd.reference)])
    ax.invert_yaxis();ax.set_xlabel('Difference in U F1 (percentage points), 99% intervals')
    ax.set_title('Five predeclared comparisons: P-W50-F')
    save(fig,'five-primary-comparisons.png')
    q=flip_summary[flip_summary.is_U].groupby(['comparison','reference'],sort=False)[['repaired','new_error']].mean().reset_index()
    fig,ax=plt.subplots(figsize=(8.5,3.8));pos=np.arange(len(q))
    ax.bar(pos-.18,q.repaired,.36,label='Repaired',color='#32905c')
    ax.bar(pos+.18,q.new_error,.36,label='New errors',color='#cc6454')
    ax.set_xticks(pos,[NAMES[v] for v in q.reference],rotation=20,ha='right')
    ax.set_ylabel('U task-query events, mean across seeds');ax.set_title('P-W50-F error changes; repeated events are not independent visits')
    ax.legend();save(fig,'U-error-repairs-and-additions.png')
    q=quality[quality.scope.eq('U')&quality.outcome.eq('all')].set_index('arm').loc[ORDER].reset_index()
    fig,axes=plt.subplots(1,2,figsize=(11,4))
    axes[0].bar(np.arange(len(q)),q.Fourier_RMS,color='#8075b7');axes[0].set_ylabel('Frozen-query Fourier score RMS')
    axes[1].bar(np.arange(len(q)),q.Fourier_margin,color='#db9b55');axes[1].axhline(0,color='black',lw=.7)
    axes[1].set_ylabel('Fourier contribution to true-vs-other margin')
    for ax in axes:ax.set_xticks(np.arange(len(q)),[NAMES[x] for x in q.arm],rotation=55,ha='right')
    save(fig,'query-Fourier-usage.png')
    return files


def generate(root,out,doc,cfg,stats_receipt,pilot,budget,gpu,timing):
    root=Path(root);out=Path(out);doc=Path(doc)
    _require(stats_receipt.get('passed') is True and stats_receipt['physical_rows']==92160
             and stats_receipt['physical_endpoints']==3840,'complete WVI1 statistic receipt')
    names=('overall-metrics','deployment-metrics','mask-metrics','seed-metrics','business-metrics',
           'confidence-and-branches-summary','error-flip-summary','error-flip-business',
           'error-flip-deployment','C-cost')
    tables={name:_read_table(root,out,stats_receipt,name) for name in names}
    overall=tables['overall-metrics'];primary=stats_receipt['primary']
    for name,frame in tables.items():_put(doc/'tables'/(name+'.csv'),frame.to_csv(index=False,lineterminator='\n').encode('utf-8-sig'))
    ptable=pd.DataFrame(primary).drop(columns=['terms'])
    _put(doc/'tables/primary-family.csv',ptable.to_csv(index=False,lineterminator='\n').encode('utf-8-sig'))
    figures=_plots(doc,overall,primary,tables['error-flip-summary'],tables['confidence-and-branches-summary'])
    by_arm=overall.set_index('arm')
    candidate=by_arm.loc['SRC-RP0::W50::F'];baseline=by_arm.loc['SRC-RP0::O::F']
    delta=float(candidate.F1_U-baseline.F1_U)
    positive=[q['name'] for q in primary if q['positive']]
    negative=[q['name'] for q in primary if q['negative']]
    uncertain=[q['name'] for q in primary if not q['positive'] and not q['negative']]
    c_cost=tables['C-cost']
    lines=[]
    add=lambda value:lines.extend([value,''])
    add('# WVI1完整源内实验报告：父内谱变化干预与真实post迁移')
    add('日期：2026-10-29。状态：全部120个源内任务、2160个新F拟合及1680个旧参照端点已形成完整评价。本报告基于本轮封存的预测与统计；没有修改生成器或旧结果。')
    add('## 1. 主要结果')
    add(f'唯一主候选P-W50-F的F1_U为**{100*float(candidate.F1_U):.4f}%**；原P-O-F为{100*float(baseline.F1_U):.4f}%，点差{100*delta:+.4f}个百分点。五项共同家族中，正向区间{len(positive)}项、负向区间{len(negative)}项、跨零{len(uncertain)}项。逐项结论见下表，不能用点估计代替区间。')
    pp=[]
    for q in primary:
        pp.append(dict(comparison=q['name'],reference=NAMES[q['reference']],
                       delta_pp=100*q['estimate'],lower_pp=100*q['lower'],upper_pp=100*q['upper'],
                       interpretation='区间为正' if q['positive'] else '区间为负' if q['negative'] else '区间跨零'))
    add(_table(pd.DataFrame(pp)))
    add('![五项主比较](figures/five-primary-comparisons.png)')
    add('W0是预登记的强干预端点，不按其成绩重新选择主候选。区间跨零不代表等效；本轮不把局部方差下降或恢复误差当作分类成功。')
    add('## 2. 实验设计与固定配置')
    add('研究问题：在保持父访问谱均值与父间协方差的条件下，减少训练生成材料的父内谱变化，能否改善内容外真实post识别，并优于同总trace的普通整体收缩？')
    add(_table(pd.DataFrame([
        ('源内任务／父角色','120／60'),('部署','Shadowsocks、VLESS、Trojan、VMess；每任务两个训练源部署、一个伪目标query部署'),
        ('六业务','Bing搜索、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索、YouTube播放'),
        ('训练材料','SRC-RP0、SRC-RG0最终167维材料；C48＋源U48父×8视图＝432行／任务／材料'),
        ('每U业务','24父＝3内容×2源部署×4重复；每父8视图'),
        ('原质量','C每行1/72、源U每行1/1152；总质量1、六类各1/6'),
        ('频率','原cos32后接sin32，除sqrt(32)；seed2026102701／02／03'),
        ('模型','W(6×167)、V(6×64)、bias(6)；同材料L嵌入初始化，V=0'),
        ('目标','sum(w_i CE_i)＋0.0025||W||²＋0.0025||V||²；bias不惩罚，t=4、kappa=1'),
        ('求解','4000迭代／20000评价上限，1024 LBFGS＋最多32 Newton；原坐标梯度≤1e−5，独立风险及梯度重放<1e−10'),
        ('真实query','每任务24访问，U8／C16；去重18全局内容、每业务3个，288个不同登记真实访问'),
        ('模型／预测','2160新拟合＋1680认证旧参照＝3840物理端点；92160物理预测事件'),
        ('L别名','240个物理seed0端点；三逻辑seed别名后103680逻辑预测事件，不是新增模型或访问')],columns=['item','configuration'])))
    add('同内容在全部部署的重复、两侧与内部连接整体划分。query部署、源父访问部署、role_target是不同身份；下文部署成绩均按query_deployment报告。')
    add('## 3. 训练材料干预与推理接口')
    add('令h_im=Phi(x_im)、mu_i为同父谱均值、mu_y为业务谱均值，所有均值沿原质量计算：')
    add(_table(pd.DataFrame([
        ('O','原h_im','原B','原W','复用旧F'),
        ('W50','mu_i＋0.5(h_im−mu_i)','原B','0.25W','唯一主候选'),
        ('W0','mu_i','原B','0','强干预端点；原x八视图仍保留'),
        ('T50','mu_y＋gamma(h_im−mu_y)','gamma²B','gamma²W','同业务均值、同总trace、同平均谱平方范数')],
        columns=['design','training_phi','between_covariance','within_covariance','role'])))
    add('T50的gamma=sqrt[(T_B＋0.25T_W)/(T_B＋T_W)]，只由当前作用域、当前材料、当前seed和当前训练业务计算；近零总trace保持原设计并登记，不加epsilon。原x/y/mass、C行、mu／scale／Omega完全保留。')
    add('干预后h通常不再是某条合法167维流量摘要的Phi像；这是训练谱特征干预，不是协议生成器修正。不进行单位球重归一化。推理统一使用原Phi(post)：`post → 原mu/scale → [x, Phi(x)] → 六类logits`，不需要父ID、业务标签、pre或其他重复访问。')
    add('W50保持谱B不变，但x与谱特征的交叉协方差仍可改变；T50匹配总幅度也不匹配全部方向。因此结果不能被简化成完整决策误差的单一成分归因。')
    add('## 4. 具体实施步骤与验收顺序')
    add('1. P0：认证STV1/PVD1完成来源、冻结120任务和原12先导任务、四设计、五比较及预算。\n2. P1：先验收新设计恒等式、显式谱风险和梯度、权限与合成启动收尾；原12任务共216个新F只作工程及计时，不读取其query作业务放行。\n3. P2：核验兼容后复用先导，补剩余1944新拟合；旧1680参照经认证复用。全部3840模型端点先封存。\n4. P3：模型门后才开放合法source-query-post；新模型原Phi推理，旧无标签预测与分支记录按认证身份复用；全92160预测封存。\n5. P4：预测门后读取合法query标签，计算完整六类混淆、五项家族区间、错误翻转及概率代价，再封存报告。')
    add('生成器新拟合／采样为0；实际H、query-pre和目标U训练数值不开放。旧有标签评分表没有被提前用作训练或选参。')
    add('工程先导摘要：\n\n```json\n'+json.dumps(_clean(pilot),ensure_ascii=False,indent=2,default=str)+'\n```')
    add('统计独立重放：\n\n```json\n'+json.dumps(_clean(stats_receipt['independent_replay']),ensure_ascii=False,indent=2)+'\n```')
    add('## 5. 全部方法结果')
    add(_table(_display(overall),['arm','F1_U','F1_C','F1_all','accuracy_U','CE_U','Brier_U','CE_C','Brier_C','U_to_C','C_to_U']))
    add('F1先在每个query部署／遮蔽单元中池化任务事件的完整六类混淆，再部署与遮蔽等权；每个频率seed先得到完整指标再平均，不是概率集成。上表U_to_C等计数为部署／遮蔽单元及seed的平均事件数；实际逐seed事件数另见错误翻转和置信度附件。')
    add('![完整源内F1](figures/source-query-F1.png)')
    add('## 6. 部署、遮蔽、业务与seed')
    add(_table(_display(tables['deployment-metrics']),['arm','query_deployment','F1_U','F1_C','CE_U','Brier_U']))
    add('逐seed完整结果：')
    add(_table(_display(tables['seed-metrics']),['arm','seed','F1_U','F1_C','CE_U','Brier_U']))
    add('六业务分项分别保留U／C角色。正文列主候选与同材料原F、L和强post参照；其余全部方法见附件，不按得分筛选业务。')
    b=tables['business-metrics']
    b=b[b.arm.isin(['SRC-RP0::W50::F','SRC-RP0::O::F','SRC-RP0::O::L','S::O::F'])]
    add(_table(_display(b),['arm','label_id','scope','F1','accuracy','CE','Brier']))
    add('## 7. 错误修复、新增错误与U→C')
    ff=tables['error-flip-summary'].copy()
    ff['scope']=np.where(ff.is_U,'U','C')
    add(_table(_display(ff),['reference','candidate_seed','scope','both_correct','repaired','new_error','both_wrong','new_U_to_C','repaired_U_to_C']))
    add('每个seed、每比较为2880任务查询事件，其中U960、C1920。它们在内容、部署和任务之间有重复暴露，不能当作2880个独立访问。四格完整保留，错误类之间的翻转另外登记。')
    add('![U错误翻转](figures/U-error-repairs-and-additions.png)')
    add('## 8. 概率质量与谱支路实际使用')
    qq=tables['confidence-and-branches-summary']
    add(_table(_display(qq[qq.scope.eq('U')]),['arm','outcome','CE','Brier','confidence','true_probability','true_margin','linear_margin','Fourier_margin','Fourier_RMS']))
    add('margin的竞争类是当前完整模型中分数最高的错误类；在线性与谱分量之间使用同一个竞争类，二者相加重放完整margin。能量同时保留线性、谱与交叉项，不把分支RMS当作新增信息量或错误责任比例。')
    add('![谱支路使用](figures/query-Fourier-usage.png)')
    add('## 9. C业务实践代价')
    cc=c_cost.copy();cc['delta_F1_C_pp']=100*cc.delta_F1_C;cc['allowed_loss_pp']=100*cc.allowed_loss
    add(_table(_display(cc),['reference','scope','query_deployment','delta_F1_C_pp','allowed_loss_pp','passed']))
    add(f'相对S-F的总体1个百分点／各部署2个百分点实践筛查：{"通过" if stats_receipt["C_cost_pass_vs_S_F"] else "未全部通过"}；相对P-O-F：{"通过" if stats_receipt["C_cost_pass_vs_original"] else "未全部通过"}。这是完整结果的用途筛查，没有用于取消先导、内部任务或某个困难部署。')
    add('## 10. 统计口径与结论范围')
    add('五比较共同使用10000次按六业务分层的18内容簇bootstrap，seed2026102901；每业务3个query内容。每个内容的全部部署、重复、任务暴露和seed共享重采样，单项双侧99%区间采用Bonferroni名义家族错误率5%口径。区间条件于这些已拟合模型，不是独立重训练或外部数据验证。')
    add('本轮是完整源内真实post迁移评价，不是60角色实际H评价。原18个query内容在历史研究中已经反复使用；新增封存保证本轮拟合权限与执行次序，不把历史研究变成首次盲测。')
    add('若W50只优于O而未优于T50，应收紧为幅度／有效正则相关修复；若未超过L，就不能宣称新增谱分支已建立迁移优势。相对Group的差异决定精确对应归因，不能由大父内占比替代。即使W50有效，也不直接证明在必要可行域中缩放连接残差会得到相同收益。')
    add('## 11. CUDA、活动时间与预算')
    add('以下活动时间为报告开始前快照，尚不包含本文生成和最终封存尾部；最终累计以本轮`completion.json`及预算台账为准。累计硬上限3小时、保守预计门2.4小时，包含30分钟工程先导。')
    for title,obj in [('预算快照',budget),('CUDA记录',gpu),('分项计时与设计验收',timing)]:
        add(title+'：\n\n```json\n'+json.dumps(_clean(obj),ensure_ascii=False,indent=2,default=str)+'\n```')
    add('## 12. 文件与复核入口')
    add('- `tables/primary-family.csv`：五项99%家族区间。\n- `tables/overall-metrics.csv`、`deployment-metrics.csv`、`seed-metrics.csv`、`business-metrics.csv`：完整分项。\n- `tables/error-flip-summary.csv`、`error-flip-business.csv`、`error-flip-deployment.csv`：四格及错误来源。\n- `tables/confidence-and-branches-summary.csv`与`C-cost.csv`：概率、分支使用和代价。\n- 输出目录`statistics/confusion-matrices.parquet`：全部部署／遮蔽／物理模型的完整六类混淆。\n- 输出目录`statistics/error-flips.parquet`：43200行逐事件配对翻转。\n- `statistics/independent-replay.json`及四份npy：计数矩、共享重采样与CPU/CUDA重放。')
    gaps=cfg.get('retained_historical_audit_gaps',cfg.get('historical_audit_gaps',[]))
    add('继承的来源限制原样保留：\n\n```json\n'+json.dumps(_clean(gaps),ensure_ascii=False,indent=2)+'\n```')
    path=doc/'complete-report.md'
    _put(path,('\n\n'.join(lines).rstrip()+'\n').encode('utf-8'))
    return path
