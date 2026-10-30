"""CMA1 detailed design/result closeout; stopped runs never gain invented scores."""
from common import *
import numpy as np
import pandas as pd


def _table(df, decimals=6):
    def value(x):
        if isinstance(x,(float,np.floating)): return f'{x:.{decimals}f}'
        if isinstance(x,(bool,np.bool_)): return '是' if x else '否'
        return str(x).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(map(str,df.columns))+' |',
        '| '+' | '.join(['---']*len(df.columns))+' |']+
        ['| '+' | '.join(value(v) for v in row)+' |' for row in df.itertuples(index=False,name=None)])


def _alignment_table():
    rows=[];cfg=contract()
    for r in cfg['roles']+cfg['source_tasks']:
        for arm in NEW_ARMS:
            p=OUT/'alignment'/r['id']/(arm+'.json')
            if not p.exists():continue
            m=read(p);z=m['objective_zero'];e=m['objective_end']
            rows.append(dict(role_id=r['id'],kind=r['kind'],arm=arm,
                zero_delta=m['zero_delta'],candidate_evaluations=m['candidate_evaluations'],
                accepted_updates=m['accepted_updates'],objective_zero=z['objective'],
                objective_end=e['objective'],mean_mse_zero=z['mean_response_mse'],
                mean_mse_end=e['mean_response_mse'],shrinkage=e['shrinkage'],
                replay_error=max(m['replay_error'].values())))
    d=pd.DataFrame(rows)
    if len(d):save(d,OUT/'report/alignment-endpoints.parquet')
    return d


def _metadata_budget_summary():
    """Engineering/timing metadata only; never invokes any traffic reader."""
    lines=['### 工程、预算与GPU元数据','']
    for path in [OUT/'engineering/LR-throughput.json',OUT/'engineering/complete.json',OUT/'pilot/budget.json']:
        if not path.exists():continue
        m=read(path)
        if path.name=='LR-throughput.json':
            fields=['passed','engineering_LR','serial_seconds','eight_stream_seconds',
                    'maximum_logit_error','maximum_objective_error','selected_workers']
        elif path.parent.name=='pilot':
            fields=['passed','pilot_activity_seconds','activity_seconds','conservative_total_seconds',
                    'remaining_task_estimate','scoring_IO_and_LR_reserve','pilot_cap','full_cap','conservative_gate']
        else:fields=['passed','synthetic_only','engineering_business_LR','engineering_center_Ridge']
        lines += [f'来源：`{rel(path)}`。','',_table(pd.DataFrame([dict(field=k,value=m[k]) for k in fields if k in m])),'']
    gpu=[]
    for p in [OUT/'engineering/gpu-utilization.parquet',OUT/'pilot/gpu-utilization.parquet',OUT/'gpu-utilization-full.parquet']:
        if not p.exists():continue
        d=pd.read_parquet(p)
        for col in d:
            if pd.api.types.is_numeric_dtype(d[col]) and any(s in col.lower() for s in ['util','memory','mem_used','power']):
                a=d[col].dropna().to_numpy(float)
                if len(a):gpu.append(dict(phase=p.parent.name if p.parent != OUT else 'full',metric=col,
                    samples=len(a),mean=float(a.mean()),p50=float(np.quantile(a,.5)),
                    p90=float(np.quantile(a,.9)),maximum=float(a.max())))
    if gpu:lines += [_table(pd.DataFrame(gpu)),'']
    if len(lines)==2:lines+=['尚无工程／预算遥测产物。','']
    return lines


def report():
    cfg=contract(); complete=(OUT/'outer/scores/complete.json').exists() and (OUT/'source/scores/complete.json').exists()
    failures=sorted((OUT/'failures').glob('*.json'),key=lambda p:p.stat().st_mtime_ns) if (OUT/'failures').exists() else []
    budget=read(OUT/'cost-ledger.json') if (OUT/'cost-ledger.json').exists() else {}
    lines=['# CMA1：合法 C 内容外任务均值校正实验报告','',
        '本报告由封存合同、校正轨迹与评分产物生成。旧 CC1、TD1 模型、结果和停止记录均不改写。','',
        '## 1 研究问题与冻结边界','',
        '检验在原12维连接编码中心加入受限偏置，是否能将合法C上的生成／真实平均判别位置匹配，转化为真实留出post业务用途。'
        '不是重新拟合GAN，也不是增加读出网络。L-P特指CC1的CC-P-V，不与PQ2确定性P-small混称。','',
        '## 2 数据、权限与独立单位','',
        '- 四个已见TCP部署：SS、VLESS、Trojan、VMess；30内容、每内容4重复、480独立访问、23,566对共同有效排他连接。',
        '- 正式60角色：三源288访问＋目标C64访问；每角色H24访问（16C、8U）。目标U训练两侧和实际H-pre始终禁止。',
        '- 源内120任务：144源访问＋48C；query覆盖18个不同内容、288次不同访问。源内分数不是正式H结果。',
        '- 源内query-pre仅在全模型封存后用于离线生成评分；不进入校正、选参或训练。',
        '- 访问、两侧、全部重复和内部连接整体按全局内容分折；角色、候选和随机view不增加独立样本数。','',
        '## 3 生成器四折内容外构造','',
        '正式C16每折hold4/train12，donor残差内部LOCO11；源内C12每折hold3/train9，donor内部LOCO8。'
        '中心、上下文尺度、近邻候选、局部残差均值和zscale均由相应训练子集建立。'
        '旧full-C池不能伪装成C内容外池。最终训练仍使用冻结的原完整C核。','',
        '冻结S教师本身见过合法C，所以只有生成核对该C内容外；C校正损失是训练反馈，不是独立泛化证据。','',
        '## 4 新方法及对照','',
        r'编码干预为 $z^\delta=z+s_z\odot\delta$，$\delta\in[-0.25,0.25]^{12}$。'
        '同一访问各连接共享一个12维校正，保留原残差、donor、随机key和连接数，经原必要可行域解码，再共同汇聚H96/T11/Q60。','',
        r'每C访问先对8个view的冻结S五维相对分数求均值，匹配真实post相对分数；加 $\|\delta\|^2/12$。'
        'P-Align为同次目标；P-GroupAlign和G-Align为同内容匿名4×4目标。内容及四次访问等权。',
        '','| 臂 | 材料／目标 |','| --- | --- |',
        '| S / Raw / L-P / L-G | 四条原冻结参照 |',
        '| P-Align | P核＋同次C访问分数目标 |',
        '| P-GroupAlign | 同P核＋匿名内容目标 |',
        '| G-Align | G核＋匿名内容目标 |','',
        'P-GroupAlign仍使用真配P核；与它的比较只隔离新增校正目标的访问身份，不是完全无精确关联管线。','',
        '## 5 搜索、分类配置和执行顺序','',
        '从δ=0开始，固定四档步长0.125/0.0625/0.03125/0.015625；逐12坐标比较正负方向，共至多97次目标评价。'
        '仅按既定C训练目标接受改善，不按源内query或H选点。正常完成仅表示固定算法终态，不宣称驻点或全局最优。','',
        '最终分类器为原167维六类LR。正式β=0.1仅替换CORAL辅助槽，生成质量为总风险1/30，每类质量1/6；'
        'source无CORAL、1200行、源质量2/3和C质量1/3。正式2944行，t继承原角色；source t=4。'
        'L2=0.0005(1+t)||W||²，bias不惩罚；CUDA FP64，1024次LBFGS＋最多32次Newton，原坐标梯度≤1e-5，独立重放≤1e-10。','',
        '顺序为P0登记→工程零重放→固定12+12作用域预算先导→全540校正和模型封存→源内诊断→H-post预测封存→H标签评分。'
        'δ=0且材料严格兼容时直接引用旧模型，不制造新拟合。','',
        '## 6 当前完成状态与实际成本','',
        f'- 状态：{"全部源内和正式评分已完成" if complete else "未形成完整评分，以下不得解释为业务结论"}。',
        f'- 累计活动时间：{float(budget.get("activity_seconds",0))/3600:.4f}小时。',
        '- 全轮登记上限：1440临时pool、15840逻辑Ridge、540校正、52380候选评价、最多540新业务LR。',
        '- 候选解码／汇聚上限22348800访问view计算当量；正式7臂420逻辑端点、10080行H预测。','']
    lines += _metadata_budget_summary()
    align=_alignment_table()
    if len(align):
        summary=align.groupby(['kind','arm']).agg(endpoints=('role_id','size'),zero_delta=('zero_delta','sum'),
            mean_evaluations=('candidate_evaluations','mean'),mean_updates=('accepted_updates','mean'),
            objective_zero=('objective_zero','mean'),objective_end=('objective_end','mean'),
            mean_mse_zero=('mean_mse_zero','mean'),mean_mse_end=('mean_mse_end','mean'),
            replay_error_max=('replay_error','max')).reset_index()
        lines += ['校正训练反馈（不是query/H泛化结果）：','',_table(summary),'']
    if not complete:
        if failures:
            m=read(failures[-1]);lines+=['### 最新停止记录','',
                f'记录：`{rel(failures[-1])}`；类型：`{m.get("type","")}`；原因：{m.get("exception","")}。','',
                '停止记录保持原样。报告没有修改配置、续训、评价尚未封存模型或填补缺失分数。','']
        lines+=['尚无完整业务裁决；不能据局部训练loss或已完成子集宣布成功／失败。','']
    else:
        verify_seal(OUT/'outer/scores/complete.json');verify_seal(OUT/'source/scores/complete.json')
        overall=pd.read_parquet(OUT/'outer/scores/overall.parquet')
        deploy=pd.read_parquet(OUT/'outer/scores/deployments.parquet')
        prim=read(OUT/'outer/scores/primary.json');cost=read(OUT/'outer/scores/C-cost.json')
        cross=pd.read_parquet(OUT/'source/scores/cross-domain-pooled.parquet')
        lines+=['## 7 源内诊断：材料到真实迁移','',
            '以下为120个合法源内任务的完整六类指标，再等权平均；生成域使用每draw质量1/64的期望混淆矩阵，不是概率集成。','',
            _table(cross[['material','domain','F1_U','F1_C','CE_U','Brier_U','CE_C','Brier_C']]),'',
            '真实query迁移与生成域自洽分列；source query仅评分，不作为是否完成H的业务门。','',
            '## 8 完整H：七臂结果','',_table(overall[['arm','F1_U','F1_C','F1_all','CE_U','Brier_U','CE_C','Brier_C']]),'',
            '### 五项预定主比较','',_table(pd.DataFrame(prim['comparisons'])),'',
            '共享30内容簇、10000次bootstrap；五项各99%区间，名义95%Bonferroni家族覆盖。'
            '完整六类混淆矩阵后计算U类宏F1，部署／遮蔽等权。区间条件于固定模型，不覆盖完整重训练选择或外部不确定性。','',
            '### 部署分项','',_table(deploy[['target','arm','F1_U','F1_C','CE_U','Brier_U','CE_C','Brier_C']]),'',
            '### C实践代价','',_table(pd.DataFrame([dict(reference=k,overall=v['overall'],passed=v['passed'],
                **v['deployments']) for k,v in cost['references'].items()])),'',
            '实践门相对S：总体F1代价≤1pp、各部署≤2pp。另列相对L-P变化；它不是统计非劣效检验。','']
        common=pd.read_parquet(OUT/'source/scores/block-response.parquet')
        cols=['score_mean_squared','H_energy','T_energy','Q_energy','HT_cross','HQ_cross','TQ_cross']
        means=common.groupby(['role_id','domain','is_U'])[cols].mean().groupby(['domain','is_U']).mean().reset_index()
        bj=pd.read_parquet(OUT/'source/scores/fixed-teacher-BJ.parquet')
        bjp=bj.groupby(['role_id','domain','is_U'])[['B','J','score_draw_variance']].mean().groupby(['domain','is_U']).mean().reset_index()
        lines+=['### 原P/G与校正后的共同真实目标均值误差','',
            '下表用相同真实query-post和相同冻结S评价，而不是比较两种不同C训练目标。每角色先等权平均访问，再等权平均任务。','',
            _table(means),'',_table(bjp),'',
            'score_draw_variance为五维类别对比分数的总体方差均值：每draw去除共同logit分量后，六坐标方差之和除以5。','',
            '### 三新臂的业务与内容分项文件','',
            '- [源内六业务分项](../../'+rel(OUT/'source/scores/classes.parquet')+')；'
            '[源内内容分项](../../'+rel(OUT/'source/scores/contents.parquet')+')。',
            '- [完整H六业务分项](../../'+rel(OUT/'outer/scores/classes.parquet')+')；'
            '[完整H内容分项](../../'+rel(OUT/'outer/scores/contents.parquet')+')。',
            '- 上述表均保留P-Align、P-GroupAlign、G-Align，业务表含U/C身份；H内容表可回查每内容四次访问。','']
        ff=pd.read_parquet(OUT/'outer/scores/error-flips.parquet')
        flips=ff.groupby(['reference','is_U']).agg(repaired=('repaired','sum'),added_error=('added_error','sum'),
            changed=('changed','sum'),CE_delta=('CE_delta','mean'),Brier_delta=('Brier_delta','mean')).reset_index()
        lines+=['### 真实H错误翻转','',_table(flips),'',
            '翻转数按角色暴露计数，不是新增独立访问；逐内容完整记录见封存error-flips产物。','']
        from plot_results import plot_results
        figs=plot_results();lines+=['## 9 图表','']
        for p in figs:lines += [f'![{p.stem}](figures/{p.name})','']
    lines+=['## 10 结论边界与来源','',
        '校正训练目标下降、分数均值更接近或必要合法率100%，都不能替代真实H分类用途。'
        '只有P-Align超过L-P，才能主张超出当前原生成器；精确身份归因分别受P-GroupAlign和G-Align控制约束。'
        '若只P→P改善而真实query/H不改善，应保留生成域失配结论。','',
        '编码残差不变不意味着解码后方差、score方差或J保持。该方法不恢复真实TCP会话、信息论可逆性或协议精确开销。'
        '本批H已被多次分析，新封存只保证本次流程隔离，不能使它成为新外部盲测。','',
        f'- 合同：`{rel(OUT/"manifests/contract.json")}`。',
        f'- 实施计划：`{rel(PLAN)}`。',
        f'- 输出根：`{rel(OUT)}`。','']
    path=DOC/'complete-report-20261020.md';textfile(path,'\n'.join(lines))
    write(OUT/'report/complete.json',dict(passed=True,business_evaluation_complete=complete,
        report=rel(path),report_sha256=sha(path),actual_H_pre_reads=0,target_U_training_numeric_reads=0))
    return path
