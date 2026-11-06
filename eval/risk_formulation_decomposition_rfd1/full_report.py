"""RFD1 full report from supplied summaries and sealed derived CSV/JSON.

No tensor decoder, raw/query reader, fitting, inference, scoring or bootstrap
is imported. The writer owns its Markdown only; statistical files are immutable.
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import math
from pathlib import Path
import re

import common as c


LP='P-C1-D05-BOLD-MN'
FP='P-C0-D50-BRR-MR'
EFFECTS=('E_C','E_D','E_B','E_M','I_CD','I_DB','I_BM')
HEADERS={'arm':'规则','name':'对比','contrast':'对比','effect':'效应','layer':'层级',
    'query_deployment':'实际query部署','role_target':'组织角色部署','protocol':'部署','group':'mask',
    'label_id':'业务','scope':'范围','class_id':'类别','F1_U':'U F1（%）','F1_C':'C F1（%）',
    'F1_all':'六类F1（%）','accuracy_U':'U准确率（%）','accuracy_C':'C准确率（%）','accuracy_all':'六类准确率（%）',
    'F1':'F1（%）','accuracy':'准确率（%）','estimate':'差值（pp）','lower':'下界（pp）','upper':'上界（pp）',
    'positive':'区间严格正','negative':'区间严格负','coverage':'单项覆盖率',
    'CE_U':'U CE','CE_C':'C CE','CE_all':'六类CE','Brier_U':'U Brier','Brier_C':'C Brier','Brier_all':'六类Brier',
    'reference':'参照','candidate':'候选','delta_F1_C':'C F1变化（pp）','allowed_loss':'允许损失（pp）',
    'passed':'通过','primary_screen':'主要实践筛查','repaired':'修复','new_error':'新增错误',
    'changed':'预测改变','both_wrong':'两者都错','wrong_to_wrong_changed':'错类改变','is_U':'属于U',
    'prediction_events':'角色事件','correct':'正确','errors':'错误','confidence':'最大概率',
    'true_probability':'真类概率','true_margin':'真类margin','factor':'因素','from_arm':'起点','to_arm':'终点'}


def _get(sources,keys,default=None):
    if isinstance(sources,dict):sources=[sources]
    for source in sources:
        if isinstance(source,dict):
            for key in keys:
                if key in source and source[key] is not None:return source[key]
    return default


def _records(value):
    if hasattr(value,'to_dict'):
        try:return value.to_dict('records')
        except (TypeError,ValueError):pass
    if isinstance(value,(list,tuple)):return [row for row in value if isinstance(row,dict)]
    if isinstance(value,dict):
        for key in ('records','rows','overall','comparisons','contrasts','effects'):
            if isinstance(value.get(key),(list,tuple)):return _records(value[key])
        return [value]
    return []


def _number(value):
    try:
        result=float(value)
        return result if math.isfinite(result) else None
    except (TypeError,ValueError,OverflowError):return None


def _flag(value):
    if isinstance(value,bool):return value
    if isinstance(value,str) and value.lower() in ('true','false'):return value.lower()=='true'
    return None


def _value(value,key=''):
    if value is None or value=='':return 'NA'
    if isinstance(value,bool):return '是' if value else '否'
    if key in ('passed','positive','negative','primary_screen','is_U'):
        flag=_flag(value)
        if flag is not None:return '是' if flag else '否'
    if isinstance(value,(dict,list,tuple)):return json.dumps(c.clean(value),ensure_ascii=False).replace('|','／')
    number=_number(value)
    if number is not None:
        if key.startswith(('F1','accuracy')) or key in ('precision','recall','estimate','lower','upper','delta_F1_C','allowed_loss'):
            return f'{100*number:.5f}'
        if number and abs(number)<1e-6:return f'{number:.6e}'
        if number.is_integer():return str(int(number))
        return f'{number:.7f}'
    return str(value).replace('|','／').replace('\n',' ').replace('\r',' ')


def _table(value,wanted=None):
    rows=_records(value)
    if not rows:return '尚未提供对应封存派生表；本报告不临时评分或补算。'
    available=list(dict.fromkeys(key for row in rows for key in row))
    fields=[key for key in (wanted or available) if key in available]
    if not fields:return '对应字段未出现在封存表中。'
    return '\n'.join(['| '+' | '.join(HEADERS.get(k,k) for k in fields)+' |',
        '| '+' | '.join('---' for _ in fields)+' |']+
        ['| '+' | '.join(_value(row.get(k),k) for k in fields)+' |' for row in rows])


def _scalars(value,prefix=''):
    rows=[]
    if isinstance(value,dict):
        for key,item in value.items():
            name=prefix+'.'+str(key) if prefix else str(key)
            if item is None or isinstance(item,(str,int,float,bool)):rows.append(dict(field=name,value=item))
            elif isinstance(item,dict) and name.count('.')<2:rows+=_scalars(item,name)
    return rows


def _duration(value):
    number=_number(value)
    if number is None:return '未提供汇总'
    return f'{number:.3f}秒（{int(number//3600)}小时{int(number%3600//60):02d}分{number%60:.2f}秒）'


def _link(path,label):return '['+label+']('+Path(path).resolve().as_posix()+')'


class _Derived:
    """Read only direct, hash-bound CSV/JSON members of this run's statistics."""
    def __init__(self,layer,supplied):
        self.layer=layer;self.loaded=[];self.notes=[];self.files={};self.folder=None
        candidates=[c.OUT/'full/statistics'/layer,c.OUT/'full'/layer/'statistics']
        for folder in candidates:
            marker=c.fs(folder/'complete.json')
            if marker.is_file():
                try:
                    receipt=json.loads(marker.read_text(encoding='utf-8-sig'))
                    if receipt.get('passed') is True and isinstance(receipt.get('files'),dict):
                        self.folder=c.fs(folder).resolve();self.files=dict(receipt['files']);break
                except Exception as exc:self.notes.append('统计回执读取失败：'+str(exc))
        if isinstance(supplied,dict) and supplied.get('passed') is True and isinstance(supplied.get('files'),dict):
            # The controller passes the accepted receipt it has just verified.
            self.files=dict(supplied['files'])
            if self.folder is None:self.folder=c.fs(candidates[0]).resolve()

    def load(self,*names):
        if self.folder is None:return None
        root=c.fs(c.ROOT).resolve()
        for name in names:
            path=self.folder/name
            if path.suffix not in ('.json','.csv'):continue
            if not path.resolve().is_relative_to(self.folder):raise RuntimeError('RFD1 report path escape')
            key=path.relative_to(root).as_posix()
            if key not in self.files:continue
            raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
            if digest!=self.files[key]:raise RuntimeError('RFD1 report derived member SHA conflict '+key)
            self.loaded.append(dict(layer=self.layer,path=key,sha256=digest))
            if path.suffix=='.csv':return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
            return json.loads(raw.decode('utf-8-sig'))
        return None


def _take(stats,keys,derived,names):
    value=_get(stats,keys)
    return _records(value if value is not None else derived.load(*names))


def _arms():
    rows=[]
    for name in c.ARMS:
        match=re.fullmatch(r'P-C([01])-D(05|50)-B(OLD|RR)-M(N|R)',name)
        if match:
            cov,dose,real,position=match.groups();covered='native P 2.5%' if cov=='1' else '无生成'
            count_source=(1488 if real=='OLD' else 1440) if cov=='1' else (720 if real=='OLD' else 672)
            count_outer=(2944 if real=='OLD' else 2848) if cov=='1' else (1408 if real=='OLD' else 1312)
            detail='L-P-4角点' if name==LP else 'F-P角点' if name==FP else 'P核心格'
            rows.append(dict(arm=name,C_policy=covered,U_generation='5%' if dose=='05' else '50%',
                U_real='10/19 X＋9/19 A' if real=='OLD' else '原RR',U_position='native' if position=='N' else 'RR类均值',
                source_rows=count_source,outer_rows=count_outer,meaning=detail))
        else:
            values={'S-4':('无生成','0%','1/2 X＋1/2 A','NA',336,640),
                'RR-0':('无生成','0%','原RR','NA',288,544),
                'OLD-0':('无生成','0%','10/19 X＋9/19 A','NA',336,640),
                'G-LP4':('native G 2.5%','5%','10/19 X＋9/19 A','native',1488,2944),
                'G-FP':('无生成','50%','原RR','RR类均值',672,1312)}[name]
            rows.append(dict(zip(('arm','C_policy','U_generation','U_real','U_position','source_rows','outer_rows'),(name,*values)),meaning='预登记参照'))
    return rows


def _effects(rows):
    descriptions={'E_C':'C生成替换开关','E_D':'U生成5%→50%剂量','E_B':'U真实OLD→RR配方',
        'E_M':'U生成native→RR均值位置','I_CD':'C生成×U剂量交互','I_DB':'U剂量×真实风险配方交互',
        'I_BM':'真实风险配方×生成位置交互'}
    lines=[]
    for expected in EFFECTS:
        row=next((r for r in rows if _get(r,('name','contrast','effect'))==expected),None)
        if row is None:lines.append('- '+descriptions[expected]+'：尚无可识别的正式区间。');continue
        lo,hi=_number(row.get('lower')),_number(row.get('upper'))
        result='平均对比区间严格为正。' if lo is not None and lo>0 else '平均对比区间严格为负。' if hi is not None and hi<0 else '区间包含或接触零，方向／幅度尚不确定。'
        lines.append('- '+descriptions[expected]+'：'+result)
    return '\n'.join(lines)


def _corner_contrast(overall):
    lookup={row.get('arm'):row for row in overall}
    # These are descriptive arithmetic differences of frozen point estimates;
    # no new interval, test, scoring pass or best-cell selection is made here.
    rows=[]
    for ref in (LP,'S-4','RR-0','G-FP'):
        a=_number(lookup.get(FP,{}).get('F1_U'));b=_number(lookup.get(ref,{}).get('F1_U'))
        if a is not None and b is not None:rows.append(dict(candidate=FP,reference=ref,estimate=a-b,status='描述性端点差，不属于本轮七项确认性家族'))
    return rows


def _worst(rows):
    result=[]
    for arm in c.ARMS:
        selected=[r for r in rows if r.get('arm')==arm and _number(r.get('F1_U')) is not None]
        if selected:
            row=min(selected,key=lambda r:_number(r['F1_U']))
            result.append({key:row.get(key) for key in ('arm','query_deployment','role_target','F1_U','F1_C','accuracy_U','CE_U','Brier_U')})
    return result


def _pooled_corner_matrices(rows):
    matrices={}
    for row in rows:
        arm=row.get('arm');truth=_get(row,('truth','true_class','true','class_true'));prediction=_get(row,('predicted','prediction','predicted_class'))
        count=_number(row.get('count'))
        if arm not in (LP,FP,'S-4') or count is None:continue
        try:i,j=int(truth),int(prediction)
        except (TypeError,ValueError):continue
        if i not in range(6) or j not in range(6) or count<0 or not count.is_integer():continue
        matrices[arm,i,j]=matrices.get((arm,i,j),0)+int(count)
    if not matrices:return '未提供可展示的完整计数；请见认证混淆矩阵派生表。'
    lines=[]
    for arm in (LP,FP,'S-4'):
        if not any(key[0]==arm for key in matrices):continue
        lines+=['### '+arm,'','| 真类／预测类 | 0 | 1 | 2 | 3 | 4 | 5 |','| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
        for i in range(6):lines.append('| '+str(i)+' | '+' | '.join(str(matrices.get((arm,i,j),0)) for j in range(6))+' |')
        lines+=['']
    return '\n'.join(lines)


def build(summary,statistics_summary,timing_rows,phases,forecast=None):
    summary=summary or {};statistics_summary=statistics_summary or {};forecast=forecast or {}
    if isinstance(statistics_summary.get('layers'),dict):statistics_summary=statistics_summary['layers']
    status=_get(summary,('status','state'),'以执行回执为准');passed=summary.get('passed') is True
    layers={};loaded=[];notes=[]
    for layer in ('source','outer'):
        stats=statistics_summary.get(layer,{})
        if not isinstance(stats,dict):stats={}
        derived=_Derived(layer,stats)
        tables={}
        for key,skeys,files in [
            ('overall',('overall','point_metrics'),('overall-metrics.csv','summary.json')),
            ('primary',('primary_comparisons','primary_factorial_family','contrasts'),('primary-factorial-family.csv','primary-factorial-family.json')),
            ('deployment',('deployment','deployment_metrics'),('deployment-metrics.csv',)),
            ('business',('business','business_metrics'),('business-metrics.csv',)),
            ('masks',('mask_metrics',),('mask-metrics.csv',)),
            ('cost',('C_cost','C_cost_rows'),('C-cost.csv',)),
            ('edges',('conditional_edge_effects','conditional_edges'),('conditional-edge-effects.csv',)),
            ('flips',('error_flip_summary',),('error-flip-summary.csv',)),
            ('flipdep',('error_flip_deployment',),('error-flip-deployment.csv',)),
            ('flipbusiness',('error_flip_business',),('error-flip-business.csv',)),
            ('quality',('confidence_summary',),('confidence-and-margins-summary.csv','confidence-and-branches-summary.csv')),
            ('counts',('global_event_counts',),('global-event-counts.csv',)),
            ('cm',('confusion_matrices',),('confusion-matrices.csv',))]:
            tables[key]=_take(stats,skeys,derived,files)
        tables['overall'].sort(key=lambda row:c.ARMS.index(row['arm']) if row.get('arm') in c.ARMS else 99)
        layers[layer]=(stats,tables);loaded+=derived.loaded;notes+=derived.notes
    path=c.DOC/'full-design-steps-results-report.md'
    text=['# RFD1：L-P／F-P训练风险配方分解完整实验报告','',
        '生成日期：'+dt.date.today().isoformat()+'。','',f'执行状态：**{status}**；运行汇总passed：**{_value(passed)}**。',
        '本轮是一项固定风险矩阵的归因实验。它不以16格最高分作为新主方法，不重新训练生成器，也不把完整历史H重复使用改写为新外部盲测。','',
        '## 1. 研究动机与证据层级','',
        '此前源内MPB1中F-P相对F-RR、S以及预定交互获得正向证据；完整H1中F-P为84.9771% U-F1，S-4为84.1563%，L-P-4为85.8950%，六项家族区间均跨零。H1没有证明F-P普遍退化，也没有识别唯一原因。RFD1因此保持生成材料和读出定义，以四因素交叉区分训练风险配方。',
        'source120任务与outer60角色分别评价；两个层级共享历史数据基础，不能将其当独立外部复现。源内80.67%与外层84.98%的绝对变化不是算法增量。','',
        '## 2. 数据、观测与权限','',
        '| 项目 | source源内 | outer完整H |','| --- | ---: | ---: |',
        '| 任务／角色 | 120 | 60 |','| 合法源部署数 | 2 | 3 |','| source真实训练访问 | 144 | 288 |',
        '| 目标C访问 | 48 | 64 |','| 每scope合法真实训练访问 | 192 | 352 |',
        '| 每scope query/H访问 | 24（U8/C16） | 24（U8/C16） |','| 全局评价内容 | 18（每业务3） | 30（每业务5） |',
        '| 不同评价访问 | 288 | 480 |','| 每规则角色化事件 | 2880（U960/C1920） | 1440（U480/C960） |',
        '| 逻辑端点／预测 | 2520／60480 | 1260／30240 |','',
        '四TCP部署为SS、VLESS、Trojan、VMess，六标签为Bing搜索、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索、YouTube播放。分类单位是完整父访问，不是单连接；23566对连接用于既有167维摘要。同内容全部部署、重复、两侧、内部连接和M8整体划分。',
        'G0遮蔽类{2,4}、G1{0,3}、G2{1,5}。source结果按query_deployment归属，不能把父组织角色role_target冒称实际query部署。目标U训练两侧、query-pre、H-pre始终禁止；最终冻结LR输入仅为post167维，不接收协议／内容／C-U身份作为特征。','',
        '### 实际读取与执行计数','',_table(_scalars(summary),('field','value')),'',
        '## 3. 原子材料与历史角点','',
        'X为原source-post，A为原plain CORAL，T为真实target-C，R为旧RR最终适配source-U（含原冻结Post_delta）。P-N/G-N为各自原native CC1 M8；P-R/G-R仅对U作各自类别常量平移至RR均值。Group不借P核或实例残差，减去自己的均值。',
        '源内native全六类优先认证复用TD1缓存，每kind1152行；outer沿用CC1各2304行。已有U-aligned缓存必须按父／view身份重放。M因素只改变类中心，不改变中心化数组或视图集合；出现非纯平移则不强套四因子解释。',
        '旧L-P逐C类为.25X＋.225A＋.025P-N＋.50T，逐U类为.50X＋.45A＋.05P-N；全局生成质量1/30。F-P逐C类为.25X＋.25A＋.50T，逐U类为.50R＋.50P-R；全局生成质量1/6。辅助槽10%、C类2.5%、U类5%、全目标1/30是不同分母。',
        'source新L-P-4是1488行新重建端点，无历史同scope真实query成绩可重放；不能挪父outer参数或核。outer L-P-4与F-P角点分别2944／1312行，必须以原成员、原浮点质量、行序、尺度及原目标认证兼容，不能仅凭F1相同建立别名。','',
        '## 4. 四因素与完整21规则','',
        '- C：开关C生成2.5%质量，关闭时质量原路归还C-CORAL，不改U。',
        '- D：U生成质量5%或50%；不搜索中间剂量。',
        '- B：其余U真实风险为OLD＝10/19 X＋9/19 A，或完整旧RR。OLD比例随D保持不变。',
        '- M：U生成native或RR类均值位置；不改变C生成位置。','',
        _table(_arms(),('arm','C_policy','U_generation','U_real','U_position','source_rows','outer_rows','meaning')),'',
        'OLD-0与S-4不同：前者真实U来源10:9，后者1:1。C因素是生成替换政策，开关会改变总生成质量，不能称总生成量固定的纯覆盖实验。B是整份风险配方替换，不是Post_delta单独因果效应。Group只在两个端点给出身份控制，不能为全部16格推定精确配对优势。','',
        '## 5. 模型、目标与数值配置','',
        '所有读出为167→6多项线性LR，1008个存储参数。每类质量1/6、总质量1，目标为sum(w·CE)＋.0025||W||²；bias不惩罚，不再次除行数、父访问数或类别数。t固定4；旧t=1只保留出处，不能直接充当t4端点。',
        '沿用原零初始化、原可逆预条件化与NR2，CUDA float64，最多1024次LBFGS＋32次Newton，4000迭代／20000函数评价。充分求解后原坐标最大梯度≤1e−5；独立目标与梯度重放误差各<1e−10。正则施于原W，不能移到预条件化参数或新增bias惩罚。','',
        _table(_scalars(_get(summary,('numerical_acceptance','numeric_acceptance','acceptance'),{})),('field','value')),'',
        '## 6. 实际执行步骤与封存','',
        '1. 冻结新有理数manifest及四因素／七contrast；独立核对质量、行数、角点与因子单位。',
        '2. 认证180作用域素材、native全六类M8、纯平移、尺度及可复用旧模型；不扫描PCAP、不拟合核。',
        '3. 在source12＋outer16固定先导只做工程、权限、数值和预算验收；全部新科学端点复用入正式范围。',
        '4. 在继承先导活动后补全固定120＋60矩阵，不以source业务分数筛删outer臂。',
        '5. **两层全部3780模型端点封存后**才开放任一层post；统一前向全部21规则。',
        '6. **全部90720无标签预测封存后**才分别开放source-query与H标签；各层独立评分与bootstrap。',
        '7. 独立重放计数、概率、内容簇权重、点值及区间；保存完整负结果和旧停止。',
        '8. 科学评价、报告、通知与最终封存分离记状态；不得在封存后追加原审计日志。','',
        '### 实际兼容、新拟合与恢复','',
        '基础候选为全轮780旧＋3000新；额外56个native t4 G-LP4只有完整认证后才可降低拟合数。实际数量以下列运行汇总为准，逻辑端点、物理新拟合、旧复用及重试不混计。',
        _table(_get(summary,('reuse_summary','model_counts','endpoint_counts','compatibility_summary'),{})),
        '','## 7. 统计设计与解释单位','',
        '各层先在部署×mask内合并该层所有内容折的完整六类混淆矩阵，再算U/C/all F1，最后对十二部署×mask单元等权。C→U误报继续进入U precision；不改成U二分类或按角色F1简单平均。',
        '四平均主效应E_C/E_D/E_B/E_M每格系数±1/8；I_CD/I_DB/I_BM为平均差中差，每格±1/4。f=c×d的I_CD=1；不能将交互除2，或把剂量效应除.45而冒充原预登记单位。',
        '每层七项Bonferroni家族，双侧99.285714%覆盖率，10000次业务分层共享内容簇bootstrap，seed2026103007。source18簇每业务3、outer30簇每业务5；同层所有规则、部署、mask共享重采样权重。两个层级不拼池，不声明合并14项0.05保证。',
        '区间条件于固定模型，不包含重新拟合和长期选题不确定性。平均主效应之和不是LP→FP角点差；关键条件边及交互必须共同解释，不能作唯一原因百分比分摊。','']
    for number,layer,title in [(8,'source','源内120任务'),(9,'outer','完整outer H60角色')]:
        stats,tables=layers[layer]
        text += [f'## {number}. {title}的完整结果','',
            '本层统计状态：'+_value(stats.get('passed'))+'。',
            _table(tables['overall'],('arm','F1_U','F1_C','F1_all','accuracy_U','accuracy_C','CE_U','CE_C','Brier_U','Brier_C')),'',
            f'### {number}.1 七项正式风险归因对比','',
            _table(tables['primary'],('name','contrast','effect','estimate','lower','upper','coverage','positive','negative')),'',
            _effects(tables['primary']),'',
            f'### {number}.2 历史角点的描述性点差','',
            _table(_corner_contrast(tables['overall']),('candidate','reference','estimate','status')),'',
            '这些点差有助于理解风险配方；本轮七项家族并不为“某格优于S／Group”的新确认性结论提供校正。最高格也不作为事后主候选。','',
            f'### {number}.3 各部署与最差部署','',
            _table(tables['deployment'],('arm','query_deployment','role_target','F1_U','F1_C','accuracy_U','CE_U','Brier_U')),'',
            _table(_worst(tables['deployment']),('arm','query_deployment','role_target','F1_U','F1_C','accuracy_U','CE_U','Brier_U')),'',
            f'### {number}.4 各业务与mask','',
            _table(tables['business'],('arm','scope','label_id','class_id','F1','accuracy','CE','Brier','correct','errors','prediction_events')),'',
            _table(tables['masks'],('arm','group','F1_U','F1_C','accuracy_U','CE_U','Brier_U')),'',
            f'### {number}.5 条件边与C实践代价','',
            '全部32条单因素条件边是已登记背景下的描述性对比，若带95%区间也不属于七项确认性家族。不能只留支持某因素的边。','',
            _table(tables['edges']),
            '', 'C实践范围为相对S-4与L-P-4的总体损失≤1个百分点、每部署≤2个百分点。它是实践筛查，不是统计非劣或逐角色放行门。','',
            _table(tables['cost'],('candidate','arm','reference','reference_name','scope','query_deployment','delta_F1_C','allowed_loss','passed','primary_screen')),'',
            f'### {number}.6 完整错误竞争与概率质量','',
            _table(tables['counts']),
            '',_table(tables['flips'],('comparison','candidate','reference','is_U','both_correct','repaired','new_error','both_wrong','changed',
                'wrong_to_wrong_changed','new_U_to_C','repaired_U_to_C','new_C_to_U','repaired_C_to_U')),'',
            _table(tables['quality']),
            '', 'F1、准确率、CE与Brier可能不同向。U正确数下降但U F1上升可以由C→U误报及类间分配改变造成，不能当成矛盾，也不能只报告有利指标。翻转是角色事件，不是新增独立访问或内容。','',
            f'### {number}.7 两角点与S的六类计数','',
            '下列只汇总已封存整数CM作展示，非主F1估计器；不从合并矩阵重算主分数。类号0–5依次为Bing、MDN、GitHub、Wikipedia、YouTube搜索、YouTube播放。','',
            _pooled_corner_matrices(tables['cm']),'',
            f'### {number}.8 样本及独立统计重放','',
            _table(_scalars(_get(stats,('acceptance','counts'),{})),('field','value')),'',
            _table(_scalars(_get(stats,('independent_replay','cpu_replay'),{})),('field','value')),'']
    text += ['## 10. 原子训练风险与材料诊断','',
        '每个模型在同scope合法X/A/T/R及native／aligned P/G上记录条件CE，再以该臂真正系数组合原训练风险；未优化原子的诊断CE不能直接加进目标。不同臂风险不同，训练CE更低不是共同query泛化更好的证明。',
        '均值、中心化SHA、父／view质量、正质量行数以及位置只平移的重放是材料资格，不是业务放行门。C/D/B/M的解释以本轮受控干预为限，未独立干预的协议机制仍保留未知。','',
        _table(_scalars(_get(summary,('training_diagnostics','material_acceptance','atomic_risk_acceptance'),{})),('field','value')),'',
        '## 11. 计时、累计预算与CUDA','',
        '- 累计活动：'+_duration(_get(summary,('activity_seconds','cumulative_activity_seconds')))+'。',
        '- 原先导活动：'+_duration(_get(summary,('original_pilot_activity_seconds','pilot_activity_seconds'),1873.001))+'。',
        '- 本次执行继承的累计活动（含此前完整轮及诊断，若有）：'+_duration(_get(summary,('inherited_activity_seconds',),1873.001))+'。',
        '- 本次恢复会话新增拟合：'+str(summary.get('actual_session_new_fits','未提供'))+'；完整轮累计已接受新增拟合：'+str(summary.get('full_cumulative_accepted_new_fits','未提供'))+'；先导新增拟合另计448。',
        '- 本轮累计硬上限8小时（28800秒），保守预计门6.4小时（23040秒），含全部先导及收尾。',
        '- 等待用户确认的空闲不计本次活动；实际计费以分段活动台账为准，不能直接用全日历墙钟差。','',
        _table(_scalars(_get(summary,('gpu','gpu_summary'),{})),('field','value')),'',
        ('上述GPU统计仅覆盖本次恢复执行会话。原段硬中断未留下完整GPU收尾；其采样缺口保留，不将恢复采样冒充全轮平均。'
            if summary.get('recovery_activity_origin') else 'GPU统计覆盖本次执行会话。'),' ',
        '### 逐scope计时','',_table(timing_rows),
        '','### 实际阶段','',_table(phases),
        '','### 保守预计与实际记账','',_table(_scalars(forecast),('field','value')),'',
        '数值使用CUDA64；认证、原始风险哈希、CPU线搜索、文件封存与统计会造成GPU空档。并行线程秒数不能相加当活动墙时；更高显存占用本身不是更高科学有效性。','',
        '## 12. 总体结论与范围','',
        '本轮首先回答四因素和三交互的方向、幅度及背景依赖。源内与outer在上述各自表和区间中分别裁决；一个层级的正式正结果不能替另一层级完成验证。',
        '若交互成立，应说明条件作用；若区间宽，应保留不确定。某格最高仅作为后续独立设计线索，不宣称新SOTA、任意未来配置最优或精确配对普遍有益。',
        '历史模型及原结果保持封存。完整H属于同批、历史已反复研究数据上的外层内部评价；本轮没有验证未见代理配置、跨日期、DIRECT攻击、单flow或无索引在线分段。','',
        '## 13. 产物与认证派生索引','',
        '- '+_link(c.PLAN,'固定实施计划')+'。',
        '- '+_link(c.MANIFEST,'21规则及七contrast有理数manifest')+'。',
        '- '+_link(c.DOC/'P0-P2-engineering-and-budget-report.md','工程、权限及计时先导报告')+'。',
        '- '+_link(c.OUT/'independent-closeout.json','先导独立闭链回执')+'。',
        '- '+_link(c.OUT/'full/models-complete.json','两层全部模型封存')+'。',
        '- '+_link(c.OUT/'full/predictions-complete.json','全部无标签预测封存')+'。',
        '- '+_link(c.OUT/'full/statistics/complete.json','两层统计回执')+'。','',
        _table(loaded,('layer','path','sha256')),'']
    if notes:text+=['### 展示限制','',*['- '+note for note in notes],'']
    if summary.get('error') is not None:text+=['### 本次停止记录','','```json',json.dumps(c.clean(summary['error']),ensure_ascii=False,indent=2),'```','']
    payload='\n'.join(text).encode('utf-8')
    # A report already included in a completed final seal is never overwritten.
    final=c.OUT/'full/complete.json'
    if c.fs(final).is_file() and c.fs(path).is_file():
        receipt=c.read(final);key=c.rel(path)
        if receipt.get('passed') is True and key in receipt.get('files',{}):
            previous=c.fs(path).read_bytes()
            c.require(hashlib.sha256(previous).hexdigest()==receipt['files'][key] and previous==payload,
                      'cannot replace an already accepted full report')
            return path.resolve()
    c.atomic(path,payload)
    return path.resolve()
