"""Read-only CC1 result review. No model imports, training or native data reads.

Creates a separate review report and audit; does not rewrite sealed CC1 files.
"""
from pathlib import Path
import os
os.environ.setdefault('OMP_NUM_THREADS','1')
os.environ.setdefault('MKL_NUM_THREADS','1')
import hashlib
import json
import re
import time
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
OLD=ROOT/'outputs/context-conditional-channel-20261019/run-01'
OUT=ROOT/'outputs/context-conditional-channel-review-20261020/run-01'
DOC=ROOT/'docs/context-conditional-channel'
REPORT=DOC/'design-steps-results-analysis-20261020.md'
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view','github.com::repository_view','wikipedia.org::article_view','youtube.com::search_results_view','youtube.com::video_playback']
NAMES=dict(zip(LABELS,['Bing搜索','MDN文档','GitHub仓库','Wikipedia文章','YouTube搜索','YouTube播放']))
PROTOS=['shadowsocks','vless','trojan','vmess']
MASKS={'G0':[2,4],'G1':[0,3],'G2':[1,5]}
MAIN='CC-P-V'
_HASH={}

def require(ok,msg):
    if not bool(ok):raise RuntimeError(msg)
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    p=Path(p).resolve()
    require('Datasets' not in p.parts and p.suffix not in ['.pcap','.pcapng','.cap'],'No native/raw reads in result review')
    if p in _HASH:return _HASH[p]
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    _HASH[p]=h.hexdigest();return _HASH[p]
def dump(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def table(d,digits=4):return d.to_markdown(index=False,floatfmt=f'.{digits}f')
def f1(cm):
    numerator=2*np.diagonal(cm,axis1=-2,axis2=-1)
    den=cm.sum(-1)+cm.sum(-2)
    return np.divide(numerator,den,out=np.zeros_like(numerator,dtype=float),where=den>0)
def f1u(cm):
    fs=f1(cm)
    parts=[fs[:,:,g,:,:][...,ids].mean(-1) for g,ids in enumerate(MASKS.values())]
    return np.stack(parts,axis=2).mean((1,2))
def verify_marker(name):
    m=read(OLD/name);require(m.get('passed') is True,'Incomplete marker: '+name)
    for p,h in m.get('files',{}).items():require(sha(ROOT/p)==h,'Sealed output hash mismatch: '+p)
    return dict(marker=name,passed=True,members=len(m.get('files',{})),tasks=len(m.get('task_ids',[])))

def verify():
    c=read(OLD/'manifests/contract.json');completion=read(OLD/'completion.json')
    require(completion['passed'] and completion['predictions']==18720,'CC1 not fully completed')
    require(sha(OLD/'manifests/contract.json')==read(OLD/'manifests/seal.json')['sha256'],'Contract hash mismatch')
    require(sha(ROOT/'plan/CC1-context-conditional-channel-joint-residual-implementation-plan-20261019.md')==c['plan_sha256'],'Approved plan changed')
    for path,h in c['source_sha256'].items():require(sha(ROOT/path)==h,'Sealed code changed: '+path)
    require(sha(DOC/'complete-report.md')==completion['report_sha256'],'Original complete report seal changed')
    require(not list((OLD/'failures').glob('*.json')),'Recorded experiment failure exists')
    markers=[]
    for name in ['models/complete.json','predictions/complete.json','scores/complete.json','source-models-complete.json','source-diagnostics-complete.json']:
        markers.append(verify_marker(name));print('verified',name,flush=True)
    require(len(list((OLD/'models/outer').rglob('*.pt')))==420,'Outer model count')
    require(len(list((OLD/'models/probe').rglob('*.pt')))==120,'Probe count')
    d=pd.read_parquet(OLD/'scores/scored-visits.parquet');arms=c['arms'];contents=sorted(d.content_id.unique())
    require(len(d)==18720 and d.visit_id.nunique()==480 and len(contents)==30,'Prediction/data scope')
    require(not d.duplicated(['role_id','arm','visit_id']).any(),'Duplicated prediction keys')
    require(d.groupby(['role_id','arm']).size().eq(24).all(),'Incomplete 24-query endpoints')
    require(not {'label_id','truth','content_id'}&set(pd.read_parquet(OLD/'predictions/visits.parquet').columns),'Labels before prediction seal')
    require(np.array_equal(d.truth.to_numpy(),d.label_id.map(dict(zip(LABELS,range(6)))).to_numpy()),'Truth remapping')
    probs=d[[f'p{j}' for j in range(6)]].to_numpy();lp=d[[f'logp{j}' for j in range(6)]].to_numpy();truth=d.truth.to_numpy(int)
    require(np.isfinite(probs).all() and np.isfinite(lp).all() and np.max(abs(probs.sum(1)-1))<1e-12,'Prediction numeric values')
    require(np.array_equal(probs.argmax(1),d.prediction.to_numpy()),'Saved argmax changed')
    ce=-lp[np.arange(len(d)),truth];brier=((probs-np.eye(6)[truth])**2).sum(1)
    require(max(np.max(abs(ce-d.CE)),np.max(abs(brier-d.Brier)))<1e-12,'CE/Brier replay')
    cube=np.zeros((4,3,len(arms),30,6,6),dtype=float);summ=[]
    for ip,p in enumerate(PROTOS):
        for ig,g in enumerate(MASKS):
            for ia,arm in enumerate(arms):
                x=d[(d.target==p)&(d.group==g)&(d.arm==arm)]
                require(len(x)==120 and x.visit_id.is_unique,'Five-fold pooling')
                for ic,content in enumerate(contents):
                    q=x[x.content_id==content];require(len(q)==4,'Four repeats per content')
                    cube[ip,ig,ia,ic]=np.bincount(q.truth.to_numpy(int)*6+q.prediction.to_numpy(int),minlength=36).reshape(6,6)
                cm=cube[ip,ig,ia].sum(0);fs=f1(cm);covered=[j for j in range(6) if j not in MASKS[g]]
                stored=pd.read_parquet(OLD/'scores/confusion'/p/g/(arm+'.parquet'))[[f'pred{j}' for j in range(6)]].to_numpy()
                require(np.array_equal(cm,stored),'Saved confusion mismatch')
                summ.append(dict(target=p,group=g,arm=arm,F1_all=fs.mean(),F1_U=fs[MASKS[g]].mean(),F1_C=fs[covered].mean(),CE=x.CE.mean(),Brier=x.Brier.mean()))
    replay=pd.DataFrame(summ).groupby('arm').mean(numeric_only=True)
    saved=pd.read_parquet(OLD/'scores/pooled.parquet').set_index('arm')
    metrics=['F1_all','F1_U','F1_C','CE','Brier']
    error=float(abs(replay[metrics]-saved.loc[replay.index,metrics]).to_numpy().max());require(error<1e-12,'Pooled statistic replay')
    weights=pd.read_parquet(OLD/'scores/bootstrap-content-weights.parquet')
    require(list(weights.columns)==contents and len(weights)==10000,'Bootstrap identities')
    labels=d.groupby('content_id').label_id.first()
    for y in LABELS:
        ids=[q for q in contents if labels[q]==y]
        require(len(ids)==5 and np.all(weights[ids].sum(1).to_numpy()==5),'Business-stratified content weights')
    boot=[]
    for start in range(0,10000,128):
        cm=np.einsum('bc,pgacij->bpgaij',weights.iloc[start:start+128].to_numpy(),cube,optimize=True)
        boot.append(f1u(cm))
    boot=np.concatenate(boot);savedboot=pd.read_parquet(OLD/'scores/bootstrap-F1-U.parquet')[arms].to_numpy()
    be=float(np.max(abs(boot-savedboot)));require(be<1e-12,'Independent content bootstrap replay')
    primary=read(OLD/'scores/primary.json');point=f1u(cube.sum(3)[None])[0]
    for row in primary['comparisons']:
        a,b=arms.index(row['candidate']),arms.index(row['reference']);ci=np.quantile(boot[:,a]-boot[:,b],[.05/12,1-.05/12])
        require(abs(point[a]-point[b]-row['delta_F1_U'])<1e-12 and max(abs(ci-np.array([row['lower'],row['upper']])))<1e-12,'Primary interval replay')
    sf=pd.read_parquet(OLD/'source-diagnostics/visits.parquet')
    require(len(sf)==25920 and sf.task_id.nunique()==120 and sf.visit_id.nunique()==288 and sf.content_id.nunique()==18,'Source diagnostic scope')
    audit=dict(passed=True,contract_hash_verified=True,contract_seal_has_passed_field=False,
               old_complete_report_preserved=True,report_sha256=completion['report_sha256'],sealed_code_files=len(c['source_sha256']),
               markers=markers,prediction_rows=len(d),unique_visits=480,global_contents=30,outer_models=420,probes=120,
               confusion_matrices=156,pooled_max_error=error,bootstrap_max_error=be,primary_intervals_replayed=6,
               source_tasks=120,source_distinct_visits=288,source_distinct_contents=18,
               no_native_or_forbidden_values_opened=True,no_training_or_setting_changes=True)
    dump(OUT/'integrity-and-statistics.json',audit)
    return c,completion,d,sf,audit

def stages_and_io():
    ledger=read(OLD/'cost-ledger.json');previous=0.;rows=[]
    for e in ledger['events']:
        if e['stage'].startswith('task:'):continue
        value=e['activity_seconds'];rows.append(dict(stage=e['stage'],seconds=value-previous,minutes=(value-previous)/60,percent=100*(value-previous)/ledger['activity_seconds']));previous=value
    phase=pd.DataFrame(rows)
    # Stream the very large audit instead of loading a 1.6GB JSON list into RAM.
    purposes=Counter();sizes={};started=time.perf_counter()
    for name in ['source_generation','source_prediction_score']:
        p=OLD/'stages'/(name+'.json');sizes[name]=p.stat().st_size;carry=b''
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(8*1024*1024),b''):
                data=carry+chunk;lines=data.split(b'\n');carry=lines.pop()
                for line in lines:
                    if b'"purpose"' in line:
                        match=re.search(rb'"purpose"\s*:\s*"([^"]+)"',line)
                        if match:purposes[match[1].decode()]+=1
    io=dict(stage_bytes=sizes,read_audit_purposes=dict(purposes),review_scan_seconds=time.perf_counter()-started,
            timing_attribution='Stage attribution is observed; detailed IO-vs-scoring time has no profiler and is not identified')
    dump(OUT/'runtime-and-io-review.json',io);phase.to_parquet(OUT/'stage-timings.parquet',index=False)
    return phase,io

def figures(primary,pooled):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,(ax,bx)=plt.subplots(1,2,figsize=(12,5),gridspec_kw={'width_ratios':[1,1.3]})
    order=list(pooled.arm);vals=pooled.F1_U.to_numpy()*100
    ax.scatter(vals,np.arange(len(order)),c=['#c44e52' if a==MAIN else '#4c72b0' for a in order],s=45)
    ax.set_yticks(np.arange(len(order)),order);ax.invert_yaxis();ax.set_xlabel('F1_U (%)');ax.grid(axis='x',alpha=.25);ax.set_title('Complete H evaluation')
    refs=[r['reference'].replace('Z167-POS-','') for r in primary['comparisons']]
    for j,row in enumerate(primary['comparisons']):
        p,lo,hi=[100*row[k] for k in ['delta_F1_U','lower','upper']]
        bx.errorbar(p,j,xerr=[[p-lo],[hi-p]],fmt='o',color='#4c72b0',capsize=4)
    bx.set_yticks(range(6),['vs '+r for r in refs]);bx.invert_yaxis();bx.axvline(0,color='#555555',linestyle='--');bx.grid(axis='x',alpha=.25)
    bx.set_xlabel('CC-P-V minus reference (percentage points)');bx.set_title('Six prespecified intervals (99.1667% each)')
    fig.tight_layout();p=DOC/'figures/cc1-results-review-20261020.png';p.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(p,dpi=180,bbox_inches='tight');fig.savefig(p.with_suffix('.svg'),bbox_inches='tight');plt.close(fig)

def report(c,completion,d,source,audit,phase,io):
    pooled=pd.read_parquet(OLD/'scores/pooled.parquet');primary=read(OLD/'scores/primary.json');expl=read(OLD/'scores/exploratory.json')
    deploy=pd.read_parquet(OLD/'scores/deployments.parquet');business=pd.read_parquet(OLD/'scores/business-U.parquet')
    flips=pd.read_parquet(OLD/'scores/error-flip-summary.parquet');cost=read(OLD/'scores/C-cost.json');ss=pd.read_parquet(OLD/'source-diagnostics/summary.parquet')
    pilot=read(OLD/'pilot/promotion.json');concurrency=read(OLD/'pilot/concurrency.json')
    all_table=pooled[['arm','F1_U','F1_C','F1_all','CE','Brier','CE_U','Brier_U']].copy()
    for k in ['F1_U','F1_C','F1_all']:all_table[k]*=100
    pr=pd.DataFrame(primary['comparisons'])[['reference','delta_F1_U','lower','upper','positive_increment']].copy()
    for k in ['delta_F1_U','lower','upper']:pr[k]*=100
    ex=pd.DataFrame(expl['comparisons'])[['candidate','reference','delta_F1_U','lower','upper']].copy()
    for k in ['delta_F1_U','lower','upper']:ex[k]*=100
    show=['Z167-POS-S','Z167-POS-RawPre-small','Z167-POS-P-small','CC-P-C',MAIN,'CC-G-V','CC-P-SHUF']
    dt=deploy[deploy.arm.isin(show)].pivot(index='target',columns='arm',values='F1_U').reindex(PROTOS)[show]*100;dt=dt.reset_index()
    bt=business[business.arm.isin(show)].pivot(index='business',columns='arm',values='F1').reindex(LABELS)[show]*100
    bt.index=[NAMES[x] for x in bt.index];bt=bt.reset_index(names='业务')
    ft=flips[flips.candidate.eq(MAIN)&flips.reference.isin([r['reference'] for r in primary['comparisons']])][['reference','is_U','visits','repaired','added_error','net_repaired','changed','mean_CE_delta','mean_Brier_delta']]
    source_overall=ss[ss.summary_level.eq('overall')]
    source_cols=['method','ALL167_crps_mean_standardized','ALL167_energy','T11_mean_error_standardized','Q60_mean_error_standardized','ALL167_coverage90']
    su=source_overall[source_overall.subset.eq('U')][source_cols]
    sc=source_overall[source_overall.subset.eq('C')][source_cols]
    st=source_overall[source_overall.subset.eq('U')][['method','real_CE','expected_CE','absolute_expected_CE_gap','margin_MSE','real_probe_correct','generated_view_accuracy']]
    cp=pooled.set_index('arm');main=cp.loc[MAIN]
    cm=[]
    for r in c['roles']:
        for arm in c['new_arms']:
            x=read(OLD/'models/outer'/r['id']/(arm+'.json'));m=x['optimizer'];require(m['accepted'] and m['max_gradient']<=1e-5,'Unaccepted classifier metadata')
            cm.append(dict(arm=arm,gradient=m['max_gradient'],lbfgs=m['lbfgs_updates'],newton=m['newton_updates'],seconds=m['seconds'],t=x['t']))
    optim=pd.DataFrame(cm).groupby('arm').agg(models=('arm','size'),maximum_gradient=('gradient','max'),max_LBFGS=('lbfgs','max'),max_Newton=('newton','max'),fit_wall_seconds_sum=('seconds','sum')).reset_index()
    selected_t=pd.DataFrame(cm).groupby(['arm','t']).size().unstack('t',fill_value=0).astype(int).to_dict(orient='index')
    dump(OUT/'classifier-optimizer-review.json',dict(rows=cm,t_choices={a:{str(k):int(v) for k,v in values.items()} for a,values in selected_t.items()}))
    kernel_meta=[read(p) for p in (OLD/'kernels').rglob('complete.json')]
    require(len(kernel_meta)==360 and sum(k['logical_ridge'] for k in kernel_meta)==5400,'Kernel work count')
    primary_cost=pd.DataFrame([dict(reference=x['reference'],overall_cost_pp=100*x['overall_C_F1_cost'],**{p:100*x['deployment_C_cost'][p] for p in PROTOS},passed=x['passed']) for x in cost['comparisons']])
    figures(primary,pooled)
    text='''# CC1完整实验设计与结果分析报告

日期：2026年10月20日。本轮完整结束，未因预算、权限或数值问题中止；本报告使用封存预测独立复核，不修改原设置、不重启训练，也不覆盖原封存报告。

## 1 核心判断

CC1主候选CC-P-V的F1_U为**85.8950%**，同表示S、RawPre-small、原P-small分别为84.1563%、85.4099%、85.2386%。六项预登记主比较的校正区间全部跨零；当前不能宣称它可靠超过强post、等量原pre、原中心映射、组级管线或打乱控制。

点估计具有积极部分：相对S，F1_U提高1.7387个百分点，CE/Brier下降，最差SS部署改善，C代价筛查通过。但P-V与P-I/P-SHUF几乎持平，尚无访问共同波动的独立分类增益证据。当前结论是“完整实现后，整体增量仍不确定”，不是“配对或概率模型一律无效”。

![CC1完整H结果与六项主比较](figures/cc1-results-review-20261020.png)

## 2 状态和独立复核

核验completion、全模型/预测/评分及源内模型/诊断封存；核对注册代码、计划、模型产物和原报告哈希；从18,720条保存预测独立复算156个六类混淆矩阵、总体指标和10,000次共享内容簇bootstrap。没有重新执行模型拟合、特征提取或原始PCAP扫描。

'''
    text+=table(pd.DataFrame(audit['markers']))+'\n\n'
    text+=f"总体统计最大复算差异为{audit['pooled_max_error']:.3g}，bootstrap最大复算差异为{audit['bootstrap_max_error']:.3g}，六组主区间一致。360个冻结参照端点的预测重放误差为0。\n\n"
    text+='原自动报告的资格表把manifests/seal.json显示为passed=False，是因为这个文件只有sha256而没有passed字段；不是契约校验失败。本次按SHA256封存类型核验通过，保留原报告及completion哈希，不回写实验结果。\n\n'
    text+='''## 3 数据集和任务单位

数据沿用Datasets/extend的冻结四TCP共同有效队列和PQ2缓存，不新采集或合并0916。注册native缓存为outputs/protocol-probability-drift-20261004/run-01/features/paired-flow-features.parquet；本次复核不重新读取其数值。

四个TCP部署为SS、VLESS、Trojan、VMess。480次不同访问、30个全局内容、23,566对共同有效排他TCP连接；每业务5个内容，每部署每内容4次重复。分类对象是**父访问**，连接用于构造访问级摘要，不是连接分类或64 URL分类。

| 类别 | 业务标签 |
|---|---|
| 0 | Bing搜索结果浏览 |
| 1 | MDN文档浏览 |
| 2 | GitHub仓库浏览 |
| 3 | Wikipedia文章浏览 |
| 4 | YouTube搜索结果浏览 |
| 5 | YouTube视频播放 |

同内容在全部部署、重复、两侧、连接和登记实体上整体进同一外层折。5折×4实际目标部署×3业务遮蔽组=60角色；G0遮蔽GitHub/YouTube搜索，G1遮蔽Bing/Wikipedia，G2遮蔽MDN/YouTube播放。

每外层角色：三个源提供24训练内容×4重复×3部署=288访问；目标C四业务16内容64访问可用；目标U两业务8训练内容32访问两侧均不可用于训练。H为目标部署六留出内容24访问，仅模型全部封存后开放post。H的六类混淆矩阵先合并五折，再计算F1_U，不把任务变成二分类。

13方法×60角色×24查询=18,720条角色预测，但仍只有480次不同访问、30个内容；同访问在三遮蔽角色重复出现。全部数值分类输入不含IP、端口、SNI、URL文本、配置路径、协议ID或配对ID。

## 4 表示和模型

固定Z167-POS=96维物理直方图+11维绝对总量+60维正支撑等权分位数。直方图首箱保留零质量；正支撑分位只对大于0的连接值计算，分位点为0.10/0.25/0.50/0.75/0.90/1.00，空支撑用0。广义逆经验CDF，不插值。

连接的十统计为上下行W、U、P、E及packet方向段总数、唯一新字节方向段总数；生成端还保留两类方向段的上下行拆分，使用原12维必要可行编码。它不是合法TCP会话生成器，不恢复协议明文或initial/relay阶段。

新增pre访问上下文为log(1+连接数)、log(1+总唯一字节)、下行唯一字节为零的连接比例。三个上下文只进入连接中心和局部残差选择，不增加分类器维数，不取测试post或标签作为生成条件。

中心仍为加权Ridge：10个连接log统计+3个访问条件+截距，14×12=168系数；α=1、截距不惩罚；内容、访问、连接分层等权。各LOCO重新计算训练尺度，保留解码前编码中心。

最终模型是自定义CUDA FP64六类多项逻辑回归，不是MLP/GAN，也不是直接调用sklearn默认分类器。目标为加权CE+0.0005(1+t)||W||²，偏置不正则；1008个存储参数，Newton时去掉共同bias平移自由度。外层沿用PQ2同角色POS-S选择的t、尺度和CORAL，不对CC1重新搜索。

分类器是`logits(b)=W·((b−mu)/scale)+bias`，测试只接收真实post的167维摘要；生成器、pre和校准身份不进入推理接口。辅助训练风险是八个完整生成访问各自CE的质量平均，不是对平均特征做一次CE。原LR不惩罚bias，也没有额外温度校准或概率后处理。

## 5 随机核与配对控制

P使用逐内容LOCO的真实同连接残差；G不能读取P残差，只使用同内容两侧匿名访问及连接的独立乘积。整条12维残差一起采样，不逐坐标打散。K=8个pre上下文最近内容，各内容/侧内四访问/访问内连接分层等权。精确减去局部残差均值后添加到原编码中心，再调用冻结decode。

解析中心化只保证解码前总体期望；有限M的实际均值可以不为0，整数解码后的均值也不等于单中心解码。没有事后强制重中心、超界重抽或丢样本。

可概括为`z_hat=encode(pre)+predicted_increment`，`e=encode(post)−LOCO_z_hat`，`post_draw=decode(z_hat+e_draw−local_mean)`。输出必要条件和整数格点沿用PQ2；P/G在这一步获得相同的结构和预算，差别是对应关系权限及其训练目标。

| 方法 | 含义 | 训练视图数 |
|---|---|---:|
| CC-P-C | 上下文真配中心，无随机残差 | 1 |
| CC-G-C | 上下文匿名组中心，无随机残差 | 1 |
| CC-P-I | 每连接独立选donor块，抽整向量 | 8 |
| CC-P-V | 每访问共同选donor块，预定主候选 | 8 |
| CC-P-SHUF | P-V逐连接跨视图置换，精确保留有限边际 | 8 |
| CC-G-I | 匿名乘积，每连接独立选块 | 8 |
| CC-G-V | 匿名乘积，每访问共同选块 | 8 |

另保留六冻结参照：POS的S、RawPre-small、P-small、G-small，以及ALL的S、RawPre-small。ALL结果是额外强参照，不将跨表示差异归因给精确配对。P-SHUF是有限视图控制，不等同于独立同分布抽样核。

训练M=8、离线概率评分M=64，使用独立用途随机流，种子20261019。每视图分到原辅助质量的1/8，不平均特征后只算一次CE。β=0.1替换CORAL槽的10%，并非总训练质量10%；本任务辅助总质量为1/30，各类总质量始终1/6。中心928计算行，随机方法2944行，真实训练访问资源不增加。

## 6 执行步骤和数值验收

1. P0封存来源、角色、权限、旧t和代码，元数据核查身份跨折；训练数值读取先按协议/内容过滤。
2. 实现上下文中心及full/LOCO批量Ridge，建立P/G分离的内容外原编码残差库。
3. 验证局部采样质量、I/V边际和SHUF整向量集合、CPU/GPU聚合、随机重放与权限拒绝。
4. 固定f0/G0四角色及四伪目标先导；先完成模型/规则封存，再合法源内query预测和诊断。
5. 工程及预算通过后，补全120源内任务并统一离线评分；结果不回选K/M/seed/方法。
6. 补全60角色的七个新业务模型；全部模型封存后H-post前向，18,720行预测全部封存后再读标签评分。

环境Pytorch312、PyTorch2.5.1、RTX4060Ti16GB；分类拟合和前向使用CUDA float64。NR2为最多1024次LBFGS+32次Newton，总上限4000迭代/20000函数评价，原坐标梯度≤1e-5，目标/梯度独立重放≤1e-10，不新增bias惩罚。

'''
    text+=table(optim,8)+'\n\n'
    text+='同角色七方法共用旧S的t，60角色的冻结选择分布如下；没有CC1专属超参数搜索：\n\n'+table(pd.DataFrame([dict(t=k,roles=v) for k,v in selected_t[MAIN].items()]),4)+'\n\n'
    text+='全部420个外层模型验收通过，本轮这些端点均未需要Newton收尾。新主LR为420外层+120探针=540；另有96个工程重放LR。360个kernel scope合计5400次主逻辑Ridge，31次合成Ridge另计。13方法共780个逻辑外层端点，不等于780次新LR训练。\n\n'
    text+='''## 7 完整H总体结果

F1列为百分数，CE/Brier为原值。各部署与遮蔽组等权，先合并五折。

'''+table(all_table,6)+'\n\n'
    text+='''CC-P-V相对S的F1_U为+1.7387个百分点；相对原P-small为+0.6564，相对RawPre-small为+0.4851。ALL-RawPre-small点估计86.1532%仍略高于主候选，但没有在本轮事后改选表示或主方法。

主候选CE由S的0.422030降到0.380119，Brier由0.204817降到0.185072；U上CE由0.633359降到0.557460。这些是实际H上的概率质量点改善，并非已单独检验显著的概率收益，也不同于源内固定探针评分。

## 8 六项主比较和解释性比较

六项主比较使用同一30内容、按六业务各5内容分层的10,000次bootstrap；所有部署/遮蔽共享内容权重。各区间名义覆盖99.1667%，Bonferroni对应家族目标95%，不是“联合覆盖99.1667%”。区间条件于固定模型；不涵盖重新训练、外部部署或反复研究后的选择不确定性。

下表差值和上下限单位为百分点。

'''+table(pr,4)+'\n\n'
    text+='六项下限均不大于0，不能宣布任何一项确认性正增量。尤其相对S允许约-0.11到+3.83个百分点，相对RawPre允许约-1.22到+2.28；仍不能将它们解释成已证实无效或等效。\n\n'
    text+='以下为预登记解释性95%区间，不移入主家族挑选：\n\n'+table(ex,4)+'\n\n'
    text+='CP相对原P0为-0.0165个百分点，新增三上下文本身没有形成明显分类点改善；P-V相对P-I仅+0.0107，相对SHUF为-0.0130。当前数据不支持将完整方法的点改善专门归因给访问内共同donor。\n\n'
    text+='## 9 部署和业务分项\n\n下表F1_U为百分数；每个部署先对三遮蔽组等权。\n\n'+table(dt,4)+'\n\n'
    text+='相对S，SS提高6.3658个百分点、VLESS提高0.3336、VMess提高1.0260，Trojan下降0.7708。最差部署仍是SS，主候选81.1422%比S的74.7764%改善。相对G-V的总体差异主要来自SS；VLESS、Trojan并未呈同向优势，不能写成四协议一致收益。\n\n'
    text+='每业务只取它作为U时的完整六类矩阵F1，再部署等权，单位百分数：\n\n'+table(bt,4)+'\n\n'
    text+='相对S，YouTube播放+4.1894、MDN+3.9354、Wikipedia+2.6822个百分点；GitHub和YouTube搜索略降。相对RawPre，YouTube搜索下降3.7412个百分点，抵消MDN等业务改善。相对原P0，增量主要是播放，不能概括成所有业务普遍提升。\n\n'
    text+='## 10 错误翻转与C代价\n\nvisits为角色访问暴露：U480行、C960行，并非1440个不同访问。\n\n'+table(ft,5)+'\n\n'
    text+='相对S，U修复18次、新增6错；相对RawPre为13/11；相对原P0为12/5。对SHUF，U为修复2/新增0，但另有两次两者均错的预测类别变化，C净增3错；F1受各类假阳性和部署/遮蔽等权影响，不能用净修复数直接推算macro-F1。\n\n'
    text+='C代价定义为“参照F1_C−主候选F1_C”，负值是改善；单位百分点：\n\n'+table(primary_cost,4)+'\n\n'
    text+='相对S总体C改善1.1803个百分点，最大单部署代价为Trojan约0.0246个百分点；相对原P0，Trojan代价约1.5176个百分点。均满足总体≤1、各部署≤2的既定点估计筛查。通过实践门不等于统计非劣效，也不能补足六项主比较未确立的增量。\n\n'
    text+='''## 11 源内概率诊断与实际H分开解释

120个源内伪目标任务不是实际H：每任务两个源144访问、伪目标C四业务12内容48访问，query六内容24访问（C业务16、未校准U业务8）。实际外层目标整个部署不参与拟合；所有query内容从中心、donor LOCO、尺度、CORAL及t=4探针中整体排除。

实际源内query覆盖18个不同内容、288次不同访问，而不是全部30内容；2880次任务暴露中C1920、U960。九方法共25,920条访问方法评分，64个draw也不是独立内容。role_target仅为外层组织角色，query_deployment才是伪目标查询所属部署。

评分采用有限经验分布的M² V统计CRPS和energy；训练尺度固定；不估计经验KL/互信息，不给连续真实信道密度或精确协议K。覆盖是坐标平均的描述值，不是分类置信度。

### 未校准U业务的新内容

'''+table(su,5)+'\n\n'
    text+='### 校准C业务的新内容\n\n'+table(sc,5)+'\n\n'
    text+='P-V在源内U的CRPS/energy明显低于P中心，并优于G-V的点估计；90%区间坐标平均覆盖约74.95%，仍明显不到90%。P-V相对SHUF的CRPS/energy有所改善，但它们的H分类表现几乎相同，说明概率预测和分类效力不是同一个终点。\n\n'
    text+='同时，P-V的T11均值预测MSE由CP的0.6979降到0.2263，但Q60均值MSE由39.0315升到50.6830；CRPS改善不要求所有均值重构误差下降。不能据总体评分改善宣称各块均恢复更准确。\n\n'
    text+='### 固定源内post探针的任务失真\n\n'+table(st,5)+'\n\n'
    text+='真实query-post在这个固定探针上的U平均CE为0.9204，P-V生成视图期望CE仍为9.5095；生成视图识别率约29.94%，真实post约71.15%。相对中心的失真减少，但还远不是准确保留业务判别的post模拟器。该探针不是新最终分类器，数值不能和完整H的CE直接横比；只证明该固定探针下仍有明显任务相关差异。\n\n'
    text+='P-V的较好CRPS、较低部分任务失真和H上的正向点估计可以同时存在，但没有证明前两者导致了后者，也未证明精确身份或共享波动是不可替代机制。源内结果没有被用于回选参数或停止负向业务任务。\n\n'
    text+='## 12 计算量和耗时复盘\n\n'+table(phase,3)+'\n\n'
    total=completion['activity_seconds'];forecast=pilot['conservative_full_seconds']
    text+=f'最终累计{total:.2f}秒，即约{total/3600:.3f}小时；先导预计{forecast:.2f}秒，实际为其{total/forecast:.2f}倍。未超过8小时上限，实际也低于6.4小时，但先导估计显著偏低，不能将“保守”视作可靠完成时间保证。\n\n'
    text+='源内真实预测与评分阶段约占全程71.3%，不是最终LR训练耗尽时间。所有新外层LR各自拟合耗时之和约993秒（并发耗时不能简单等同墙钟），模型均在93次以内LBFGS收敛，未触发1024次后的Newton。没有证据把数小时耗时归因于凸分类器不收敛。\n\n'
    text+='代码层面可定位一个放大项：capabilities.require_barrier每次读取阶段门都会遍历整个files清单；common.checked即使命中哈希缓存也会stat并追加READS。truth、连接桥和labels分别重复要求多重全局门。完整源内门分别含4080/3240/2400个成员，而固定四任务先导很小，线性外推没有充分涵盖这种全局清单规模效应。\n\n'
    text+='流式只读审计得到以下purpose累计次数（生成与源内评分两阶段之和）：\n\n'+table(pd.DataFrame([dict(purpose=k,entries=v) for k,v in io['read_audit_purposes'].items() if k.startswith('phase-barrier-')]))+'\n\n'
    text+=f"源内评分阶段审计文件约{io['stage_bytes']['source_prediction_score']/1e9:.3f} GB，生成阶段约{io['stage_bytes']['source_generation']/1e9:.3f} GB。阶段归因和重复检查次数是已观测证据；缺少逐函数计时，不能把整段耗时精确归为stat、JSON或评分计算中的某一个。\n\n"
    text+='固定32模型工作集耗时：串行13.745秒、8并发12.204秒、32并发12.378秒，参数重放误差0，采用8并发。先导平均GPU占用与显存不是全程平均；没有补造完整6小时GPU利用率。此复核不修改缓存、审计、并发或科学设置。\n\n'
    text+='''## 13 结论强度与后续边界

| 层次 | 本轮判断 |
|---|---|
| 实现完成 | 完整120任务诊断、60角色H评价和数值/权限验收完成 |
| 整体效力 | F1与概率质量点估计改善；相对强同表示参照的确认性增量未建立 |
| 新增访问上下文 | CP相对原P0几乎不变，未建立独立业务贡献 |
| 随机核 | 对中心有积极分布评分和分类点变化，但主分类区间仍跨零 |
| 精确配对 | P-V相对指定G-V点估计较高，校正区间跨零，不能宣称身份价值确立 |
| 访问共同波动 | 生成评分有所改善，P-I/SHUF分类几乎可替代，额外业务作用未建立 |
| C代价 | 既定点估计实践筛查通过，不等于统计非劣效 |

建议按已登记范围结项，保留PQ2/P-small及所有CC1端点，不因主区间“差一点”改变K、M、seed、β或主候选。若后续研究，应另立假设；此报告没有启动新训练或数值修订。

限制仍包括：仅同批历史四TCP部署；H已多次研究；仅30个全局内容；单个生成训练种子；bootstrap条件于固定模型；未验证未见协议/配置、异批次、真实DIRECT或无索引在线分段。源内诊断仅覆盖18内容。AnyTLS、Hy2和64 URL分类不在本轮结论内。

推理只消费post数值摘要，但共同有效排他TCP集合、父访问和窗口来自既有离线关联与browser观测；这不等于完整物理连接重建和在线观测条件已独立通过。注册实体跨折审计不能扩张成普遍物理flow唯一性证明。

协议实现为部署相关模型提供支持约束和机制动机；SS cipher缺口、当前VLESS不同于历史Vision配置的边界继续保留。没有识别拥塞/握手隐状态，没有把统计残差解释为已分离的协议因果噪声，也没有获得互信息或KL的实测数值。

## 14 产物与复核入口

- [原封存完整报告](complete-report.md)：保留completion中登记的原哈希。
- [固定先导工程报告](engineering-and-budget-pilot-20261020.md)：仅先导，不是完整H结果。
- [主候选12组混淆矩阵](confusion-matrices-main.md)：每部署/遮蔽合并五折120访问。
- [全部156组混淆矩阵](confusion-matrices-all.md)：13方法完整矩阵。
- 原运行根：`outputs/context-conditional-channel-20261019/run-01/`。
- 新复核根：`outputs/context-conditional-channel-review-20261020/run-01/`，保存独立完整性、统计和耗时复核。
- 复核代码：`eval/context_conditional_channel_review/review.py`；只读取封存模型元数据和预测，不执行模型拟合或native数值读取。

本报告区分原封存结果、独立复算和解释性分析；未覆盖旧结果、修改门限、重启实验或访问禁止数据。
'''
    REPORT.write_text(text,encoding='utf-8')
    dump(OUT/'review-complete.json',dict(passed=True,report=str(REPORT.relative_to(ROOT)),sha256=sha(REPORT),original_complete_report_sha256=completion['report_sha256'],review_date='2026-10-20',no_training=True))
    print('report_written',REPORT,flush=True)

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    c,done,d,source,audit=verify();print('statistics_replayed',flush=True)
    phase,io=stages_and_io();print('runtime_audit_scanned',flush=True)
    report(c,done,d,source,audit,phase,io)
