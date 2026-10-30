"""TD1 source diagnosis / full-result report, always states its completed scope."""
from common import *

def _table(d): return d.to_markdown(index=False,floatfmt='.6f') if len(d) else '无已封存记录。'

def report():
    cfg=contract(); full=(OUT/'C/scores/complete.json').exists()
    completeA=(OUT/'A/complete.json').exists()
    failures=sorted((OUT/'failures').glob('*.json')) if (OUT/'failures').exists() else []
    lines=['# TD1任务失真与训练材料读出交叉实验报告','',
           '## 实施状态','',
           ('完整H评价已完成。' if full else '本报告仅包含已完成的准备、源内诊断或工程先导；未完成的完整H评价不填入业务成绩。'),'',
           f'运行根：`{rel(OUT)}`。授权先导1小时、全轮8小时、保守预计门6.4小时。',
           f'截至报告时累计活动：{elapsed():.3f}秒。旧CC1代码、生成器及原结果保持只读。','',
           '## 研究设计','',
           'A以旧冻结探针分解有符号CE差为平均logits偏移B和凸性代价J；另保存三块边际交叉项、尾部及八组合评分侧oracle。',
           'B在120源内任务上，以同质量真实、P-V生成、G-V生成材料，拟合固定LR和小非线性读出，比较三行三列交叉域评分。',
           'C冻结生成材料，比较S、RawPre-small、CC-P-V、CC-G-V四种材料的线性及小残差非线性学习程序。','',
           '## 数据与权限','',
           '四TCP部署、480访问、30内容、23,566对共同TCP连接、六业务和五外层内容折。实际H-pre及目标U训练数值禁止读取。',
           'A/B仅覆盖18个不同query内容、288次不同访问；120任务的重复暴露及64draw不增加独立样本数。',
           'C只允许在新增源部署U内容留出集选参；每scope24次真实source-post验证，不使用B当前query或实际目标U。历史t继承为固定条件，不是独立外部盲测。','',
           '## 配置与训练步骤','',
           'Z167-POS固定为H96、T11、Q60；CC1核K=8、训练8视图、诊断64视图、β=0.1辅助槽替换不变。',
           'N为167→8→6 ReLU残差读出，加完整167→6线性路径，共2400参数；各材料自己的LR初始化W/c，V=0。',
           '全CUDA FP64；2000步全批Adam，clip5，bias不正则。四配方为学习率3e-4/1e-3与L2系数1e-4/1e-3的笛卡尔积。',
           '60角色、两源内内容留出、四材料、四配方、单选择seed；正式三seed为20261020/21/22。',
           '科学拟合840 LR和3000 N，工程上限另96 LR和96 N；完整C为720个新N及240个旧LR引用。','']
    if completeA:
        marker=read(OUT/'A/complete.json'); lines+=['## A部分诊断','',f'封存记录：`{rel(OUT/"A/complete.json")}`。','']
        # The compact summary is optional; partition payloads remain the authoritative record.
        for name in ['summary.parquet','ce-decomposition-summary.parquet','summary.json']:
            p=OUT/'A'/name
            if p.exists() and p.suffix=='.parquet':
                a=pd.read_parquet(p)
                main=a[a.summary_level.eq('C-U')]
                keep=['method','subset','role_visit_exposures','unique_contents','unique_visits',
                      'real_CE','expected_CE','B','J','signed_CE_gap','generated_view_accuracy']
                lines+=[_table(main[keep]), '', '完整业务／内容／部署分项保存在运行目录的A/summary.parquet。','']; break
        lines+=['J使用KL(softmax(mean logits) || softmax(draw logits))，不是概率平均或信道互信息。B可以为负，不能把B/J直接写成非负责任份额。',
                '八组合使用真实query-post，仅属于评分侧、可能离开可行流形的oracle，不是生成训练材料或可部署修正器。','']
    for title,name in [('CUDA工程验收','pilot/complete.json'),('预算预计','pilot/budget-gate.json')]:
        p=OUT/name
        if p.exists():
            value=read(p); simple={k:v for k,v in value.items() if not isinstance(v,(dict,list))}
            lines+=['## '+title,'',_table(pd.DataFrame([simple])),'']
    b=OUT/'B/cross-domain-pooled.parquet'
    if b.exists(): lines+=['## B交叉读出结果','',_table(pd.read_parquet(b)),'',
        '此表为源内任务等权汇总；生成query采用每父访问每draw质量1/64，不将draw当独立访问，也不对概率做ensemble。','']
    if full:
        lines+=['## C完整真实H结果','',_table(pd.read_parquet(OUT/'C/scores/seed-mean.parquet')),'',
                '### 五项主比较','',_table(pd.DataFrame(read(OUT/'C/scores/primary.json')['comparisons'])),'',
                '共享30内容簇bootstrap共10,000次；先逐seed算完整六类混淆矩阵F1再平均，五项采用99%单项区间。',
                '### 部署分项','',_table(pd.read_parquet(OUT/'C/scores/deployments.parquet')),'',
                '### C业务代价','',_table(pd.DataFrame([read(OUT/'C/scores/C-cost.json')])),'']
    if failures:
        lines+=['## 保留的停止记录','']
        for p in failures:
            f=read(p); lines += [f'- `{rel(p)}`：{f.get("exception",f.get("reason","见原记录"))}']
        lines+=['']
    lines+=['## 结论边界','',
            '固定探针失真、生成域自身可读性与真实H分类是不同实验对象。A/B不能单独证明业务信息被不可逆删除；N整体提高也不等于关联的独立贡献成立。',
            'C须分别检验N-P对N-S、N-Raw、N-G、旧L-P及读出交互。概率质量和C代价完整报告，不用局部显著性代替整体效力判断。',
            '当前历史H已反复研究，本轮隔离不能制造全新外部盲测；不推广至未见部署配置、跨日期、Hy2共享carrier或无索引在线观察。','']
    from plot_results import plot_results
    figures=plot_results()
    if figures:
        lines+=['## 图示','']
        for figure in figures: lines += ['!['+figure.stem+'](figures/'+figure.name+')','']
    p=DOC/('complete-report.md' if full else 'pilot-and-source-diagnostic-report.md')
    textfile(p,'\n'.join(lines))
    write(OUT/'report-complete.json',dict(passed=True,report=rel(p),sha256=sha(p),full_H_evaluation=full))
    if full:
        write(OUT/'completion.json',dict(passed=True,roles=60,new_NN=720,frozen_LR=240,
              predictions=23040,report=rel(p),report_sha256=sha(p),activity_seconds=elapsed(),
              H_pre_reads=0,target_U_training_numeric_reads=0,old_CC1_mutated=False))
    return p
