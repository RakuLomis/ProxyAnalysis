"""Engineering-only CMB1 P0/P1 report from sealed new-run receipts.

No historical scores or H features are opened.  Missing stages stay not-run;
an incomplete pilot is never described as a complete business experiment.
"""
from common import *


def _table(frame, digits=5):
    if frame is None or len(frame) == 0:
        return '尚无记录。\n'
    def cell(x):
        if isinstance(x, (float, np.floating)):
            return f'{x:.{digits}f}' if math.isfinite(float(x)) else 'NA'
        if isinstance(x, (dict, list, tuple)):
            return json.dumps(x, ensure_ascii=False, default=scalar).replace('|','\\|')
        return str(x).replace('|','\\|').replace('\n',' ')
    rows = ['| '+' | '.join(map(str,frame.columns))+' |',
            '| '+' | '.join(['---']*len(frame.columns))+' |']
    rows.extend('| '+' | '.join(cell(x) for x in row)+' |' for row in frame.itertuples(index=False,name=None))
    return '\n'.join(rows)+'\n'


def _read_optional(path):
    return read(path) if path.exists() else None


def _scalars(value, prefix=''):
    rows=[]
    if isinstance(value, dict):
        for k,v in value.items():
            key=(prefix+'.' if prefix else '')+str(k)
            if isinstance(v,dict):
                rows.extend(_scalars(v,key))
            elif isinstance(v,(str,bool,int,float)) or v is None:
                rows.append(dict(field=key,value=v))
    return rows


def _source_table():
    rows=[]
    for p in sorted((OUT/'diagnostics').rglob('summary.json')) if (OUT/'diagnostics').exists() else []:
        m=read(p)
        if m.get('version','').startswith('CMB1-C-transfer'):
            rows.append({k:m.get(k) for k in ['role_id','scope_id','scope_kind','target','heads','error_rows',
                'margin_rows','finite_cf_rows','true_class_margin_available','seconds']})
    return pd.DataFrame(rows)


def _collect_stops():
    result=[]
    if (OUT/'stops').exists():
        for p in sorted((OUT/'stops').glob('*.json')):
            m=read(p)
            result.append(dict(path=rel(p),stage=m.get('stage'),error=m.get('error',m.get('reason')),
                               type=m.get('type'),activity_seconds=m.get('activity_seconds')))
    return pd.DataFrame(result)


def _source_error_summary():
    frames=[]
    for p in sorted((OUT/'diagnostics').rglob('errors.parquet')) if (OUT/'diagnostics').exists() else []:
        marker=p.parent/'complete.json'
        if marker.exists() and read(marker).get('passed'):
            sealed(marker)
            frames.append(pd.read_parquet(p))
    if not frames:
        return pd.DataFrame()
    d=pd.concat(frames,ignore_index=True)
    keys=['scope_kind','arm','path','mode']
    values=[v for v in d if v.endswith('_RMSE') or v.endswith('_signed_mean')]
    result=d.groupby(keys,dropna=False,sort=False)[values].mean().reset_index()
    result['roleized_group_records']=d.groupby(keys,dropna=False,sort=False).size().to_numpy()
    return result


def _timing_table(ledger):
    rows=[]
    for row in ledger.get('stages',[]):
        rows.append({k:row.get(k) for k in ['stage','status','mode','seconds','activity_seconds','access_log'] if k in row})
    return pd.DataFrame(rows)


def _operation_timings():
    records=[]
    directory=OUT/'timings'
    if directory.exists():
        for p in sorted(directory.glob('*.json')):
            row=read(p)
            if isinstance(row,dict) and isinstance(row.get('seconds'),(int,float)):
                records.append(row)
    if not records:
        return pd.DataFrame(),pd.DataFrame()
    d=pd.DataFrame(records)
    group=[c for c in ['kind','relation','train_contents_count','contents','kernel_contents','n_contents']
           if c in d and d[c].map(lambda x:not isinstance(x,(dict,list,tuple))).all()]
    if not group:
        group=['kind']
        d['kind']=d.get('kind','operation')
    summary=d.groupby(group,dropna=False)['seconds'].agg(['count','sum','mean','median','max']).reset_index()
    summary=summary.rename(columns={'sum':'component_sum_seconds','mean':'mean_seconds',
                                    'median':'median_seconds','max':'maximum_seconds'})
    return d,summary


def _figures(source):
    if source.empty:
        return []
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
    files=[]
    for scope in ['content','business']:
        d=source[(source.scope_kind==scope)&source.path.eq('S')]
        if d.empty:
            continue
        for mode in ['group-constant-translation']:
            v=d[d['mode'].isin([mode,'uncorrected'])].copy()
            if v.empty:
                continue
            columns=[c for c in ['standard_H96_RMSE','standard_T11_RMSE','standard_Q60_RMSE'] if c in v]
            if not columns:
                continue
            labels=v.arm.tolist()
            fig,axes=plt.subplots(1,len(columns),figsize=(max(8,len(columns)*4),4.3),squeeze=False)
            for axis,column in zip(axes[0],columns):
                axis.bar(np.arange(len(v)),v[column].to_numpy(float),color='#277DA1')
                axis.set_xticks(np.arange(len(v)),labels,rotation=75,ha='right')
                axis.set_title(column.replace('standard_','').replace('_RMSE',''))
                axis.set_ylabel('Mean own-scope standardized RMSE')
            fig.suptitle(scope+'-out legal-C pilot; descriptive, not H classification')
            fig.tight_layout()
            path=DOC/'figures'/('pilot-'+scope+'-source-error.png')
            writable(path)
            fig.savefig(path,dpi=180)
            plt.close(fig)
            files.append(path)
    return files


def run(acceptance=None):
    """Generate engineering report, including stopped/partial pilot faithfully."""
    ledger=_read_optional(OUT/'cost-ledger.json') or dict(activity_seconds=0.,stages=[])
    if acceptance is None:
        acceptance=_read_optional(OUT/'engineering/acceptance.json')
    elif isinstance(acceptance,(str,Path)):
        acceptance=read(Path(acceptance))
    acceptance=acceptance or dict(passed=False,status='acceptance_not_yet_sealed')
    summaries=_source_table()
    source=_source_error_summary()
    stops=_collect_stops()
    gpu=_read_optional(OUT/'engineering/GPU-latest.json') or {}
    times=_timing_table(ledger)
    operation_rows,operation_summary=_operation_timings()
    passed=acceptance.get('passed') is True
    body='# CMB1 P0/P1 工程、权限与预算先导报告\n\n'
    body+='日期：2026-10-25。此报告仅覆盖已授权的P0/P1，**没有启动完整60角色实验，也没有实际H业务分数**。\n\n'
    body+='## 1. 当前状态\n\n'
    body+='工程先导验收状态：**'+('通过' if passed else '未通过/尚未全部完成，见停止与逐项验收')+'**。\n\n'
    body+=(f"截至报告前台账累计活动为{float(ledger.get('activity_seconds',0.)):.3f}秒"
           f"（{float(ledger.get('activity_seconds',0.))/60:.3f}分钟）；独立先导上限3600秒，包含启动、核验、计算和收尾。"
           '完整轮预算尚待用户根据实测确认。报告与最终收尾仍按后续台账记账。\n\n')
    body+='## 2. 实验设计及固定配置\n\n'
    body+=('固定四TCP部署、六业务、30全局内容、480不同访问；正式范围仍为5折×4部署×3遮蔽的60角色。'
           '本先导只固定f0/G0四目标角色，不以分数选角色。\n\n'
           'CC1生成器、M=8、seed20261019、K=8残差池、12维codec及167维汇聚冻结。'
           '仅新增目标C内严格LOCO误差回归，比较CONST、LIN、固定LOCAL4与FOURIER8，'
           'P/G各四种及两个P-GroupTarget，共十条管线。新修正替换原PTP共同平移，不重复叠加。\n\n'
           '正式材料将父访问修正按业务平均为常量平移，类内中心化行向量及父内八视图差保持。'
           '逐父修正只用于明确标注的离线诊断，不冒称正式材料干预。\n\n')
    body+=_table(pd.DataFrame([
        ('q3','log1p(F)、log1p(sum unique bytes)、zero-down fraction；无标签/域名/协议/ID数值输入'),
        ('输入尺度','当前训练C总体SD；<1e-10置1；与CC1子核自己的context尺度分开'),
        ('LOCAL4','固定seed20261025；最多4中心；单次kmeans++；100步；tol1e-10'),
        ('FOURIER8','固定seed20261025、8个sin/cos频率对；只学输出系数'),
        ('回归','多输出加权平方风险＋统一设计EDF确定的Ridge；截距不惩罚'),
        ('最终LR','sum(w CE)+.0005(1+t)||W||²；继承原t，bias不正则'),
        ('训练质量','C64行各1/96；源U768行各1/2304；每类1/6，总1'),
        ('原NR2','1024 LBFGS＋最多32 Newton；max_iter4000/max_eval20000'),
        ('分类数值门','原梯度∞<=1e-5；原目标/梯度重放<1e-10'),
        ('设备','Pytorch312，CUDA float64；文件/元数据/报告可CPU'),
    ],columns=['项目','固定值']))+'\n'
    body+='## 3. 作用域与封存顺序\n\n'
    body+=('每先导角色完成正式16内容LOCO误差包、内容外fold-0及最小C类别业务外诊断。'
           '外诊断训练12内容，其误差再由11内容完整核LOCO产生，供体中心进一步排除自身；'
           '不能将旧full-C误差表按行切分替代。各LOCO原167输出统一进入父scope尺度。\n\n'
           '外验证内容在全部部署拟合中排除。源/目标输入路径与修正预测封存后，才读取held C-post评分。'
           'G使用独立组侧数据，只比较内容均值，不恢复逐访问桥。\n\n'
           '**业务外真类margin登记NA**：被留出业务在合法拟合中没有训练支持。内容外probe只在训练成员、尺度、t及原风险兼容后复用MGD1，'
           '不借full-C探针或实际H补齐。该限制不改变正式六分类。\n\n')
    body+='## 4. 工程/权限/数值验收明细\n\n'+_table(pd.DataFrame(_scalars(acceptance)))+'\n'
    body+='## 5. 详细活动计时\n\n'+_table(times,3)+'\n'
    body+='### 原子操作计时\n\n'+_table(operation_summary,4)+'\n'
    body+=('分项时间用于定位核、生成/汇聚、读写/哈希与LR成本。嵌套计时可能覆盖父操作，'
           '其component_sum不可与活动台账重复相加；累计活动以单一墙钟台账为准。\n\n')
    body+='## 6. CUDA观测\n\n'+_table(pd.DataFrame(_scalars(gpu)),3)+'\n'
    body+=('GPU监测覆盖其记录的运行阶段，包含I/O、哈希、评分与报告时可能空闲的采样。'
           '没有以显存占满替代吞吐，也没有为提高利用率降精度、放宽数值门或更换生成算法。\n\n')
    body+='## 7. 实际完成的合法C诊断作用域\n\n'+_table(summaries,3)+'\n'
    if not source.empty:
        body+='### 描述性均值误差\n\n'
        body+=('以下只是固定先导内、合法C的内容外/业务外误差，不是H、实际目标U恢复或完整分类收益；'
               '原单位与各scope标准坐标分别保留，角色化组数不增加独立内容。\n\n')
        body+=_table(source)+'\n'
    body+='## 8. 完整轮规模与预算建议\n\n'
    body+=_table(pd.DataFrame([
        ('新最终LR',600),('旧参照逻辑端点',420),('全部逻辑端点',1020),('全部角色化预测',24480),
        ('修正器逻辑拟合，含CONST代数求均值',5400),('默认新增完整核',13920),
        ('未去重新增中心Ridge逻辑上界',175200),('缓存条件满足时新增M8摘要行',675840),
    ],columns=['项目','完整计划数量']),0)+'\n'
    forecast=acceptance.get('forecast',acceptance.get('forecast_components',{}))
    if forecast:
        body+='实测推算及其缓存假设：\n\n'+_table(pd.DataFrame(_scalars(forecast)),3)+'\n'
    else:
        body+='尚无完整封存的分项预计，不能仅按“600个小LR”或MGD1耗时承诺整轮预算。\n\n'
    body+=('完整实验必须在用户确认累计上限B与0.8B预计门后启动。应以15/12/11核、P/G、连接F桶和四部署实测成本分项估计，'
           '加入已消耗活动、缓存认证、连接账本、H推理、独立统计和收尾额；只给均值不是保守预算。'
           '合格40先导最终端点可以认证复用；不符合合同的端点不得混装。\n\n')
    body+='## 9. 停止、未运行与限制\n\n'+_table(stops,3)+'\n'
    body+=('所有已有停止文件保留。未运行的其余角色/作用域是not_run，不是阴性结果或精确基线回退。'
           '工程资格只由权限、谱系、坐标、不变量、原目标、数值和预算决定，不要求LOCAL/Fourier先赢。'
           '本轮未授权完整H评价，故这里不能填入新的H-F1、CE、Brier或置信区间。\n\n'
           '即使未来完整业务结果正向，也只支持当前q3、固定门控/基、收缩与类别常量平移程序。'
           '不能据有限频点识别完整分布、协议状态或LTI传递函数；常量平移的中心化CF应保持，而逐父诊断不受此不变量约束。\n')
    figures=_figures(source)
    for p in figures:
        body+='\n!['+p.stem+'](figures/'+p.name+')\n'
    paths=[]
    if not operation_rows.empty:
        p=DOC/'pilot-operation-timings.md'
        textfile(p,'# CMB1 先导原子操作计时\n\n'+_table(operation_rows,5))
        paths.append(p)
    for name in ['pilot-engineering-report.md','P0-P1-engineering-timing-budget-report.md']:
        p=DOC/name
        textfile(p,body)
        paths.append(p)
    marker=OUT/'reports/pilot-complete.json'
    require(not marker.exists(),'CMB1 pilot report receipt already sealed')
    main=DOC/'pilot-engineering-report.md'
    seal(marker,[*paths,*figures],pilot_engineering_passed=passed,full_experiment_started=False,
         H_reads=0,target_U_training_numeric_reads=0,report=rel(main),new_training_in_report=False)
    return dict(passed=True,pilot_engineering_passed=passed,report=rel(main),files=[rel(p) for p in paths])
