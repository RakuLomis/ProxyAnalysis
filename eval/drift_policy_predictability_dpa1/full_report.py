"""Render and seal DPA1 results supplied after the controller's barriers.

This module reads only supplied summaries, tables, and artifact receipts. It
does not fit a model, decode old scores, or perform statistical selection.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
import re

try:
    from . import common as c
except ImportError:
    import common as c

DEPLOYMENTS={'shadowsocks':'SS','vless':'VLESS','trojan':'Trojan','vmess':'VMess'}
POLICIES=('Always-K00','Always-K11','Gate-K11','Gate-PERM')
METRICS=('F1_U','F1_C','F1_all','CE_U','CE_C','Brier_U','Brier_C')
BUSINESSES=('Bing 搜索','MDN 文档','GitHub 仓库','Wikipedia 文章','YouTube 搜索','YouTube 播放')
FORBIDDEN=('actual_H_reads','actual_H_pre_reads','query_pre_reads','target_U_training_numeric_reads',
           'new_LR_fits','new_kernel_fits','new_M8_generations','new_model_inference')
TOL=1e-12


def _records(value):
    if hasattr(value,'to_dict'):return value.to_dict('records')
    if isinstance(value,list):return value
    if isinstance(value,dict):return [dict(v,arm=k) for k,v in value.items()]
    raise RuntimeError('DPA1 report: expected explicit table records')


def _finite(value):
    return value is not None and math.isfinite(float(value))


def _equal(left,right):
    return _finite(left) and _finite(right) and abs(float(left)-float(right))<TOL


def _descriptor(item):
    c.require(isinstance(item,dict) and set(('path','sha256'))<=item.keys(),'report artifact descriptor')
    name=c.canonical(item['path']);digest=item['sha256']
    c.require(isinstance(digest,str) and re.fullmatch(r'[0-9a-f]{64}',digest),'report artifact SHA256')
    return c.ROOT/name,digest


def _descriptors(value):
    if isinstance(value,dict):
        if 'path' in value and 'sha256' in value:yield value
        else:
            for child in value.values():yield from _descriptors(child)
    elif isinstance(value,list):
        for child in value:yield from _descriptors(child)


def _check_seals(summary,attempt):
    descriptors=list(_descriptors(summary['seals']));verified=[];checked={}
    c.require(bool(descriptors),'explicit result and input seals')
    for descriptor in descriptors:
        path,digest=_descriptor(descriptor)
        if path in checked:
            c.require(checked[path]==digest,'one digest for each report input')
            continue
        c.checked(path,digest,'DPA1 report certifies already sealed input')
        checked[path]=digest;verified.append(dict(path=c.rel(path),sha256=digest))
        if path.suffix=='.json' and 'complete' in path.stem:
            marker=c.read(path)
            c.require(marker['passed'] is True and isinstance(marker.get('files'),dict),'positive input receipt '+path.name)
            c.verify_receipt(path)
    c.require(any(path.is_relative_to(attempt) for path in checked),'report binds this full attempt')
    return verified


def _arm_table(value,expected):
    rows=_records(value);by_arm={r['arm']:r for r in rows}
    c.require(len(rows)==len(by_arm) and set(by_arm)==set(expected),'exact named policy arms')
    for row in rows:
        c.require(all(key in row and _finite(row[key]) for key in METRICS),'complete finite fixed metric vector')
    return by_arm


def _n_support(support,key):
    named={'distinct_contents':'independent_contents','distinct_visits':'physical_visits'}
    for candidate in (key,'actual_'+key,named.get(key,key),'expected_'+key):
        if candidate in support:return support[candidate]
    raise RuntimeError('DPA1 report: absent support '+key)


def _cost_pass(costs):
    rows=_records(costs)
    c.require(len(rows)==5 and {r.get('query_deployment') for r in rows}=={None,*DEPLOYMENTS},
              'one overall and four pseudo-deployment C-practice checks')
    for row in rows:
        limit=.01 if row.get('query_deployment') is None else .02
        c.require(row['candidate']=='Gate-K11' and row['reference']=='Always-K00'
            and _finite(row['delta_F1_C']) and _equal(row['allowed_loss'],limit)
            and type(row['passed']) is bool and row['passed']==(row['delta_F1_C']>=-limit),
            'registered explicit C-practice decision')
    return all(r['passed'] for r in rows)


def _validate(summary):
    c.require(summary['experiment']=='DPA1' and summary['status']=='completed','complete DPA1 results only')
    scope=summary['selected_scope'];full=scope=='full360';counts=summary['counts']
    c.require(scope in ('full360','rotated240') and counts['roles']==(360 if full else 240)
        and counts['gate_enabled']+counts['gate_disabled']==counts['roles']
        and 0<=counts['gate_enabled']<=counts['roles'],'exact certified matrix scope and enablement')
    permissions=summary['permissions']
    c.require(all(key in permissions and permissions[key]==0 for key in FORBIDDEN),
              'closed forbidden read and fitting counters')
    development=_records(summary['strict']['development'])
    c.require(len(development)==4 and {r['meta_holdout_deployment'] for r in development}==set(DEPLOYMENTS),
              'four independently frozen development decisions')
    for row in development:
        c.require(row['selected_policy'] in ('Always-K00','Gate-K11') and _finite(row['delta_F1_U']),
                  'one fixed legal development policy')
        if 'passes_utility_gate' in row and 'F1_C_cost_pass' in row:
            c.require((row['selected_policy']=='Gate-K11')==bool(row['passes_utility_gate'] and row['F1_C_cost_pass']),
                      'selected policy matches the sealed development gate')
    confirm=summary['strict']['confirmation'];support=confirm['support']
    c.require(_n_support(support,'roles')==(72 if full else 48)
        and _n_support(support,'events_per_arm')==(1728 if full else 1152)
        and _n_support(support,'distinct_contents')==6 and _n_support(support,'distinct_visits')==96,
        'strict confirmation count and six-content description only')
    strict_rows=_records(confirm['performance']);strict_arms={row['arm'] for row in strict_rows}
    c.require({'Always-K00','Always-K11'}<=strict_arms and strict_arms&{'Gate-K11','Transferred-Rule','Selected-Policy'},
              'strict confirmation contains selected policy and both fixed references')
    strict_performance=_arm_table(strict_rows,strict_arms)
    c.require(0<=confirm['selected_enabled_roles']<=_n_support(support,'roles'),'strict role activation count')
    if confirm['selected_enabled_roles']==0:
        applied=next(arm for arm in ('Gate-K11','Transferred-Rule','Selected-Policy') if arm in strict_performance)
        c.require(all(_equal(strict_performance[applied][key],strict_performance['Always-K00'][key]) for key in METRICS),
                  'all-fallback strict policy exactly replays Always-K00')
    matrix=summary['matrix'];performance=_arm_table(matrix['performance'],POLICIES)
    comparisons=_records(matrix['comparisons'])
    c.require(len(comparisons)==2 and {(r['candidate'],r['reference']) for r in comparisons}==
        {('Gate-K11','Always-K00'),('Gate-K11','Always-K11')},'fixed two-comparison family')
    for row in comparisons:
        c.require(_equal(row['delta_F1_U'],performance[row['candidate']]['F1_U']-performance[row['reference']]['F1_U'])
            and _finite(row['lower']) and _finite(row['upper']) and row['lower']<=row['upper']
            and _equal(row['individual_coverage'],.975),'paired primary contrast, ordered 97.5% interval')
    bootstrap=matrix['bootstrap']
    c.require(bootstrap['passed'] is True and bootstrap['draws']==10000 and bootstrap['seed']==2026110501
        and bootstrap['independent_contents']==18 and bootstrap['CPU_fixed_draws']==64
        and float(bootstrap['max_abs_error'])<TOL,'shared content bootstrap and independent CPU replay')
    if counts['gate_enabled'] in (0,counts['roles']):
        other='Always-K00' if counts['gate_enabled']==0 else 'Always-K11'
        c.require(all(_equal(performance['Gate-K11'][key],performance[other][key]) for key in METRICS),
                  'uniform fixed gate must exactly replay its selected policy')
    return dict(matrix=performance,strict=strict_performance,comparisons=comparisons,cost_pass=_cost_pass(matrix['costs']))


def _percent(value):return f'{100*float(value):.2f}%' if _finite(value) else 'NA'
def _pp(value):return f'{100*float(value):+.3f}' if _finite(value) else 'NA'
def _number(value):return f'{float(value):.6f}' if _finite(value) else 'NA'
def _dep(value):return DEPLOYMENTS.get(value,value)


def _duration(seconds):
    whole=round(float(seconds));return f'{whole//3600} 小时 {(whole%3600)//60} 分 {whole%60} 秒'


def _table(columns,rows):
    def cell(v):return str(v).replace('|',r'\|').replace('\r',' ').replace('\n',' ')
    return ['| '+' | '.join(columns)+' |','| '+' | '.join('---' for _ in columns)+' |',
        *['| '+' | '.join(cell(v) for v in row)+' |' for row in rows],'']


def _metrics(performance,strict=False):
    order=[a for a in POLICIES if a in performance]
    order.extend(a for a in performance if a not in order)
    names={'Gate-K11':'按开发选择的策略'} if strict else {}
    return _table(['策略','F1_U','F1_C','六类 F1','CE_U','Brier_U','CE_C','Brier_C'],[
        (names.get(a,a),*[_percent(performance[a][k]) for k in ('F1_U','F1_C','F1_all')],
         *[_number(performance[a][k]) for k in ('CE_U','Brier_U','CE_C','Brier_C')]) for a in order])


def _scalar_rows(data,prefix=''):
    for key,value in data.items():
        label=f'{prefix}/{key}' if prefix else key
        if isinstance(value,dict):yield from _scalar_rows(value,label)
        elif isinstance(value,(str,int,float,bool)) or value is None:
            yield label,('NA' if value is None else f'{value:.6g}' if isinstance(value,float) else str(value))


def _cost_rows(value):
    for r in _records(value):
        yield (r.get('candidate','Gate-K11'),r.get('reference','Always-K00'),
            _dep(r.get('query_deployment') or r.get('deployment') or r.get('level','总体')),
            _pp(r.get('delta_F1_C')), _pp(r.get('allowed_loss',r.get('max_allowed_loss'))),
            '范围内' if r['passed'] else '超出')


def _detail_table(data,keys,columns):
    if data is None:return []
    rows=_records(data)
    return _table(columns,[(r.get(k,'NA') if not k.startswith('delta_') else _pp(r.get(k)) for k in keys) for r in rows])


def _stratified_metrics(table,dimensions):
    groups={}
    for row in _records(table):
        key=tuple(row[name] for name in dimensions)
        groups.setdefault(key,{})[row['arm']]=row
    rows=[]
    for key,arms in sorted(groups.items()):
        c.require(set(POLICIES)<=arms.keys(),'all four policies present in detailed metric stratum')
        labels=[_dep(v) if k.endswith('deployment') else BUSINESSES[int(v)] if k=='true_class'
                else 'U' if v else 'C' for k,v in zip(dimensions,key)]
        metric='F1' if 'true_class' in dimensions else 'F1_U'
        base=arms['Always-K00'][metric];gate=arms['Gate-K11'][metric]
        rows.append((*labels,*[_percent(arms[a][metric]) for a in POLICIES],_pp(gate-base)))
    fields={'excluded_deployment':'排除部署','query_deployment':'伪目标','true_class':'业务','is_U':'范围'}
    return _table([*(fields[k] for k in dimensions),*POLICIES,'Gate − K00 pp'],rows)


def _flips(table):
    return _table(['比较','范围','角色事件','修复','新增错误','共同错','U→C（参照→规则）','C→U（参照→规则）','ΔCE','ΔBrier'],[
        (f'{r["candidate"]} − {r["reference"]}',r['subset'],r['events'],r['repaired'],r['new_error'],r['both_wrong'],
         f'{r["reference_U_to_C"]}→{r["candidate_U_to_C"]}',f'{r["reference_C_to_U"]}→{r["candidate_C_to_U"]}',
         _number(r['delta_CE']),_number(r['delta_Brier'])) for r in _records(table)])


def _render(summary,proof,index,report_path,tables=None):
    tables=tables or {}
    scope=summary['selected_scope'];counts=summary['counts'];strict=summary['strict'];matrix=summary['matrix']
    confirmation=strict['confirmation'];support=confirmation['support'];performance=proof['matrix'];boot=matrix['bootstrap']
    full=scope=='full360';point=performance['Gate-K11']['F1_U']
    contrasts={row['reference']:row for row in proof['comparisons']}
    k00=contrasts['Always-K00'];k11=contrasts['Always-K11']
    text=['# DPA1 漂移增量的预判验证','',
        f'固定 Q3 规则在 {counts["roles"]} 个角色中启用 K11P {counts["gate_enabled"]} 次。'
        f'轮换矩阵中规则的 $F1_U$ 为 {_percent(point)}，相对 Always-K00 为 {_pp(k00["delta_F1_U"])} pp，'
        f'相对 Always-K11 为 {_pp(k11["delta_F1_U"])} pp。','',
        '## 规则和评价范围','',
        '用目标 C 的 48 次训练 pre 访问确定三维 Q3 边际范围。源 U 父访问的三维均在范围内时计为覆盖。'
        '分别计算两个源部署和两个 U 业务构成的四个小格，每格 3 个内容各 4 次访问。'
        '四个覆盖率的最小值达到 0.5 时，该角色选择 K11P，其余角色选择 K00P。'
        '三项条件分别是连接数、总唯一字节的 log1p，以及下行唯一字节为零的连接比例。','',
        '规则使用训练侧父访问与目标 C 范围，每角色只选一次端点。'
        'Always-K00 和 Always-K11 固定使用对应封存端点。Gate-PERM 使用与 Gate-K11 相同的选择掩码，'
        '启用时切换为置换端点。所有策略重放既有 PTV1 六分类 post 预测。','',
        f'本轮采用 {"完整 360 角色、36 格" if full else "新增 240 角色、24 格的预登记备选范围"}。'
        '固定矩阵的内容支持为 18 个内容、288 次物理访问。原角色数和策略别名行表示重复评价事件。','']
    availability=summary.get('availability',summary.get('lineage',counts.get('material_branches',{})))
    if availability:
        text+=['### 训练审计来源','']+_table(['来源和覆盖字段','数值'],list(_scalar_rows(availability)))
    text+=['## 严格双留出诊断','',
           '对每个确认部署 d，仅从 PTV1 排除 d 的开发角色中选择策略。开发基座、核、尺度与反馈均排除确认内容。'
           '三个开发块 f0/i0、f1/i0、f2/i0 裁切后分别保留 3、2、1 个内容。每个开发伪目标和遮蔽组合汇聚完整六类。'
           '确认使用 f3/i0 和 f4/i0 共同的六个内容。确认角色保留目标 C 校准。','',
           '开发只比较 Always-K00 和固定 Gate-K11。Gate-K11 达到 0.5 pp 的 U 改善、总体 C 代价不超过 1 pp、'
           '各开发伪目标 C 代价不超过 2 pp 时选用，否则沿用 Always-K00。开发选择封存后，再按角色提供确认侧合法训练状态。','']
    text+=_table(['留出部署','开发 ΔF1_U pp','C 范围','冻结选择'],[
        (_dep(r['meta_holdout_deployment']),_pp(r['delta_F1_U']),
         '范围内' if r.get('F1_C_cost_pass') else '超出' if 'F1_C_cost_pass' in r else '见开发附表',r['selected_policy'])
        for r in _records(strict['development'])])
    text+=[f'严格确认覆盖 {_n_support(support,"roles")} 个角色、每臂 {_n_support(support,"events_per_arm"):,} 条事件、'
           f'{_n_support(support,"distinct_contents")} 个内容与 {_n_support(support,"distinct_visits")} 次访问。'
           f'冻结选择最终启用 K11P {confirmation["selected_enabled_roles"]} 个角色。'
           '每业务一个内容，分业务内容 bootstrap 会退化，因此本节只报告描述性差异。','']
    text+=_metrics(proof['strict'],strict=True)
    if confirmation['selected_enabled_roles']==0:
        text+=['冻结策略在全部确认角色上使用 K00P，确认表给出基线重放，未形成 K11P 开启后的跨部署效应检验。','']
    text+=_detail_table(confirmation.get('comparisons'),('candidate','reference','delta_F1_U','delta_F1_C'),
                        ['策略','参照','ΔF1_U pp','ΔF1_C pp'])
    if 'strict-confirmation-deployments' in tables:
        text+=['各确认部署的 F1_U 如下。表中的 Gate-K11 列为该部署从开发区冻结的策略。','']
        text+=_stratified_metrics(tables['strict-confirmation-deployments'],('query_deployment',))
    text+=['## 固定规则轮换矩阵','',
           '每个排除部署、伪目标和业务遮蔽格先池化完整六类混淆矩阵，再取两个 U 业务的宏 F1。'
           '各格等权，C→U 错误计入 U 类的假阳性。C、全六类 F1 和概率指标另列。','']
    text+=_metrics(performance)
    text+=_table(['比较','ΔF1_U pp','97.5% 区间 pp','区间判断'],[
        (f'{v["candidate"]} − {v["reference"]}',_pp(v['delta_F1_U']),
         f'[{_pp(v["lower"])}, {_pp(v["upper"])}]',
         '支持正增量' if v['lower']>0 else '支持下降' if v['upper']<0 else '区间包含零')
        for v in proof['comparisons']])
    text+=[f'同一按业务分层的内容权重用于全部策略和格，共 {boot["draws"]:,} 次，seed `{boot["seed"]}`。'
           f'两项 97.5% 区间对应 95% 家族标称覆盖率。CUDA64 与固定 64 次 CPU 重放最大差 `{boot["max_abs_error"]:.3g}`。'
           '这些区间以既有端点和同批内容为条件。','',
           '### C 业务实践范围','']
    text+=_table(['策略','参照','范围','ΔF1_C pp','允许代价 pp','结果'],list(_cost_rows(matrix['costs'])))
    text+=['### 支持度鉴别力','',
           '过门和未过门角色使用同一批合法配对预测。正的 CE 获益表示 K11P 的 U 交叉熵低于 K00P。'
           'F1 以该层完整六类池化计算。空层及无法形成成对格差的情形记为 NA。','']
    signal=matrix.get('signal_summary',{})
    if isinstance(signal,dict):text+=_table(['鉴别统计','数值'],list(_scalar_rows(signal)))
    if counts['gate_enabled'] in (0,counts['roles']):
        text+=['全部角色处于同一门状态，规则在该矩阵中等同于相应固定端点，门状态的鉴别力无法判定。','']
    for name,title,dimensions in (
        ('matrix-deployments','伪目标部署 F1_U',('query_deployment',)),
        ('matrix-directions','迁移配置 F1_U',('excluded_deployment','query_deployment')),
        ('matrix-by_business','逐业务 F1',('true_class','is_U'))):
        if name in tables:text+=['### '+title,'']+_stratified_metrics(tables[name],dimensions)
    if 'matrix-flips' in tables:text+=['### 配对错误翻转','']+_flips(tables['matrix-flips'])
    text+=['逐部署、方向、业务、内容、门状态和配对错误翻转见完整附表。','',
           '## 上游漂移证据','']
    upstream=summary['upstream']
    if upstream['available']:
        text+=['兼容的 KTA1 目标 C 留业务记录仅作上游描述。Q3 覆盖与 CRPS 分别报告，均与策略的最终分类结果分开。','']
    else:text+=['本轮将上游 C 预测评分登记为缺项。'+str(upstream.get('reason','来源兼容性待验证。')),'']
    text+=_table(['上游证据字段','数值'],list(_scalar_rows(upstream)))
    text+=['## 结项判断','']
    if k00['lower']>0 and k11['lower']>0 and proof['cost_pass']:
        text+=['固定规则在本轮回顾矩阵中相对两项固定策略均获正向区间支持，C 代价在实践范围内。'
               '该规则可作为独立复核候选。严格双留出结果仅提供六内容的描述性补充。','']
    elif k11['lower']>0 and k00['lower']<=0:
        text+=['规则相对始终使用 K11P 有正向区间支持。相对固定 K00P 的收益尚未建立，分类主方案保留 K00P。','']
    elif k00['upper']<0:
        text+=['固定规则相对 Always-K00 的区间在零以下，分类主方案保留 K00P。','']
    elif not proof['cost_pass']:
        text+=['当前规则的 C 代价超出实践范围，分类主方案保留 K00P。','']
    else:
        text+=['当前规则尚未同时满足相对两固定策略的正向区间要求。分类主方案保留 K00P，'
               'Q3 覆盖及概率分项作为后续可审查的诊断。','']
    text+=['严格确认与轮换矩阵的评价使用同批历史内容。目标部署和两个源部署的组合随方向变化。'
           '实际 H、H-pre、query-pre、目标 U 训练数值以及新增拟合、生成和推理计数均为零。','',
           '## 工程与封存','']
    text+=_table(['计数或权限','数值'],list(_scalar_rows(counts))+list(_scalar_rows(summary['permissions'])))
    timings=summary['timings']
    phases=timings if isinstance(timings,list) else timings.get('phases',[])
    text+=_table(['阶段','秒'],[(p.get('phase',p.get('stage','NA')),_number(p.get('seconds'))) for p in phases])
    text+=_table(['预算字段','数值'],[(key,_duration(value) if key.endswith('_seconds') and _finite(value) else value)
        for key,value in summary['budget'].items() if isinstance(value,(str,int,float)) and not isinstance(value,bool)])
    text+=['## 附表与核验文件','']
    for name,desc in index.items():
        path=c.ROOT/desc['path'];text.append(f'- [{name}]({Path(os.path.relpath(path,report_path.parent)).as_posix()})')
    return '\n'.join(text+['']).encode('utf-8')


def _write_bytes(path,payload):
    if c.fs(path).exists():c.require(c.fs(path).read_bytes()==payload,'immutable report artifact '+c.rel(path))
    else:c.atomic(path,payload)


def run(summary,attempt,tables):
    """Validate supplied full results, persist each table and seal the report."""
    attempt=Path(attempt).absolute()
    c.require(attempt.parent==c.OUT/'full' and re.fullmatch(r'f1-\d\d',attempt.name),'full result attempt namespace')
    summary=c.clean(summary);proof=_validate(summary);verified=_check_seals(summary,attempt)
    c.require(bool(tables) and all(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',k) and hasattr(t,'to_csv')
        for k,t in tables.items()) and len({name.lower() for name in tables})==len(tables),'valid named complete report tables')
    directory=attempt/'report';index={};files=[]
    table_paths={name:directory/(name+'.csv') for name in tables}
    summary_path=directory/'summary.json';verification=directory/'verification.json'
    report_path=c.DOC/f'full-results-report-{attempt.name}-20261105.md'
    links={name:{'path':c.rel(path)} for name,path in dict(table_paths,summary=summary_path,verification=verification).items()}
    text=_render(summary,proof,links,report_path,tables)
    c.ensure_directory(directory)
    for name,table in tables.items():
        c.guard();path=table_paths[name]
        _write_bytes(path,table.to_csv(index=False,float_format='%.17g',lineterminator='\n').encode('utf-8'))
        index[name]=c.descriptor(path);files.append(path)
    table_index=directory/'table-index.json';c.immutable(table_index,index);files.append(table_index)
    c.immutable(summary_path,summary);files.append(summary_path)
    c.immutable(verification,dict(passed=True,verified_input_artifacts=verified,verified_statistic_family=True,
        strict_descriptive_only=True,selected_scope=summary['selected_scope'],tables=len(tables)));files.append(verification)
    _write_bytes(report_path,text);files.append(report_path)
    complete=directory/'complete.json';c.seal(complete,files,experiment='DPA1',phase='full-report',
        selected_scope=summary['selected_scope'],roles=summary['counts']['roles'],strict_descriptive_only=True,
        actual_H_reads=0,new_LR_fits=0,input_seals=summary['seals'])
    c.verify_receipt(complete)
    return dict(passed=True,report=c.descriptor(report_path),complete=c.descriptor(complete),
        summary=c.descriptor(summary_path),table_index=c.descriptor(table_index),verification=c.descriptor(verification))
