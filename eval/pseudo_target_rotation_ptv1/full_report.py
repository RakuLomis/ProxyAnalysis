"""PTV1 fixed four-arm evaluation and reproducible report closeout.

Only the controller supplies the post-seal merged logits and labels. This
module scores them, checks the historical estimand, and writes full tables.
It has no model, feature, or query-package reader.
"""
from __future__ import annotations

import io
import math
import os
from pathlib import Path
import re
import time

try:
    from . import common as c
except ImportError:
    import common as c

STATISTICS_SHA='84648912f5b7e0685d4af0fb9cf15a8a8bcbc559cf9dcacf6d8240a65360e85f'
ARMS=('S','K00P','K11P','K11Pperm')
DEPLOYMENT={'shadowsocks':'SS','vless':'VLESS','trojan':'Trojan','vmess':'VMess'}
BUSINESS=('Bing 搜索','MDN 文档','GitHub 仓库','Wikipedia 文章','YouTube 搜索','YouTube 播放')
HISTORICAL_TOL=1e-12


def _descriptor(value):
    if isinstance(value,(Path,str)):return c.descriptor(value)
    c.require(isinstance(value,dict) and set(('path','sha256'))<=value.keys(),'explicit PTV1 artifact descriptor')
    c.canonical(value['path'])
    c.require(isinstance(value['sha256'],str) and re.fullmatch(r'[a-f0-9]{64}',value['sha256']),'explicit SHA256')
    return {key:value[key] for key in ('path','sha256')}


def _auth(value,purpose):
    d=_descriptor(value)
    return c.auth_json(c.ROOT/d['path'],d['sha256'],purpose)


def _member(seal,path):
    name=c.rel(path)
    c.require(name in seal['files'],'direct certified producer member '+name)
    return dict(path=name,sha256=seal['files'][name])


def _provenance(context,attempt):
    sources={};receipts={}
    for name in ('models_complete','predictions_complete','evaluation_input_complete'):
        d=_descriptor(context[name]);path=c.ROOT/d['path']
        c.require(path.is_relative_to(attempt),'full-run barriers belong to this attempt '+name)
        receipt=_auth(d,'PTV1 full barrier '+name)
        c.require(receipt['passed'] is True and isinstance(receipt.get('files'),dict),'sealed full barrier '+name)
        sources[name]=d;receipts[name]=receipt
    models=receipts['models_complete'];pred=receipts['predictions_complete'];merged=receipts['evaluation_input_complete']
    c.require(models['role_count']==360 and models['logical_endpoint_count']==1440
        and pred['new_prediction_rows']==23040 and pred['source_roles']==240 and pred['labels_read'] is False
        and pred['old_predictions_decoded'] is False and pred['models_complete']==sources['models_complete']
        and pred['files'].get(sources['models_complete']['path'])==sources['models_complete']['sha256'],
        'complete model barrier before new label-free predictions')
    c.require(merged['total_rows']==34560 and merged['new_rows']==23040 and merged['old_rows']==11520
        and merged['source_roles']==360
        and merged['files'].get(sources['predictions_complete']['path'])==sources['predictions_complete']['sha256'],
        'merged truth barrier directly binds all new predictions')
    replay=_auth(_member(merged,attempt/'old-score-replay.json'),'sealed historical row-reuse proof')
    c.require(replay==context['old_replay'] and replay['exact_raw_identity_truth_and_logit_reuse'] is True
        and replay['historical_rows_have_no_new_inference'] is True and replay['old_rows']==11520
        and replay['new_rows']==23040 and replay['total_rows']==34560
        and replay['predictions_complete']==sources['predictions_complete'],
        'exact historical identities, labels, and logits under new prediction barrier')
    archive=_descriptor(replay['old_score_archive'])
    c.require(merged['files'].get(archive['path'])==archive['sha256'],'merged barrier directly binds old-score archive')
    permissions=context['permissions']
    forbidden={key:value for key,value in permissions.items() if key in (
        'H_reads','actual_H_reads','H_pre_reads','actual_H_pre_reads','query_pre_reads','source_query_pre_reads',
        'target_U_training_numeric_reads','target_U_training_reads')}
    c.require({'actual_H_reads','query_pre_reads','target_U_training_numeric_reads'}<=forbidden.keys()
        and all(value==0 for value in forbidden.values()),'full statistics retains closed forbidden capabilities')
    c.require(permissions['source_query_post_reads']==240 and permissions['source_query_label_reads']==240
        and permissions['old_scored_prediction_decodes']==1,'verified source-only full reader counts')
    return dict(barriers=sources,permissions=permissions,old_score_archive=archive)


def _history_sources(inventory,pd):
    d=_descriptor(inventory['origin']['complete']);full=_auth(d,'certified NLS1 source completion')
    c.require(full['execution_passed'] is True and full['source_full_experiment_completed'] is True,
              'only completed NLS1 source historical estimator')
    parent=(c.ROOT/d['path']).parent
    summary_d=_member(full,parent/'summary.json')
    summary=_auth(summary_d,'certified NLS1 source summary')
    old=summary['evaluation_summary']
    c.require(old['source_tasks']==120 and old['prediction_rows']==20160 and old['independent_contents']==18
              and old['independent_visits']==288 and old['actual_H_completed'] is False,
              'same historical source-120 cohort')
    eval_d=_descriptor(summary['evaluation_complete']);seal=_auth(eval_d,'certified NLS1 evaluation table seal')
    c.require(seal['passed'] is True and seal['source_only'] is True,'old source evaluation seal')
    cells_d=_member(seal,(c.ROOT/eval_d['path']).parent/'primary_deployment_mask_metrics.csv')
    cm_d=_member(seal,(c.ROOT/eval_d['path']).parent/'confusion_deployment_mask.csv')
    def table(desc):
        path=c.checked(c.ROOT/desc['path'],desc['sha256'],'historical aggregate table, not prediction data')
        return pd.read_csv(path,float_precision='round_trip')
    refs=dict(full=d,summary=summary_d,evaluation_complete=eval_d,cell_metrics=cells_d,confusions=cm_d)
    return old['performance'],table(cells_d),table(cm_d),refs


def _verify_history(tables,old_performance,old_cells,old_cm,rename,metrics,pd):
    """Same-arm twelve-cell metric replay and exact integer confusion replay."""
    def normalized(frame):
        out=frame[frame.arm.isin(rename)].copy();out['arm']=out.arm.map(rename)
        return out
    old=normalized(pd.DataFrame(old_performance));old_cells=normalized(old_cells);old_cm=normalized(old_cm)
    current=tables['historical_metrics'];cells=tables['historical_12cell_metrics']
    index=['arm','query_deployment','mask'];counts=['true_class','prediction','count']
    rings=cells[index+['excluded_deployment']]
    current_cm=tables['confusion_36cells'].merge(rings,on=index+['excluded_deployment'],validate='many_to_one')
    def aligned(left,right,keys,columns,expected):
        a=left.set_index(keys)[list(columns)].sort_index();b=right.set_index(keys)[list(columns)].sort_index()
        c.require(len(a)==len(b)==expected and a.index.is_unique and a.index.equals(b.index),'identical historical table keys')
        return a,b
    a,b=aligned(current,old,['arm'],metrics,4)
    p,q=aligned(cells,old_cells,index,metrics,48)
    m,n=aligned(current_cm,old_cm,index+counts[:2],['count'],48*36)
    delta_overall=float((a-b).abs().to_numpy().max());delta_cells=float((p-q).abs().to_numpy().max())
    c.require(math.isfinite(delta_overall) and math.isfinite(delta_cells)
              and max(delta_overall,delta_cells)<HISTORICAL_TOL,'same old twelve-cell floating estimand')
    c.require((m.to_numpy()==n.to_numpy()).all(),'exact historical confusion counts')
    return dict(passed=True,source_tasks=120,prediction_rows=11520,arms=4,pooled_cells=48,
        confusion_entries=48*36,confusion_counts_exact=True,metric_tolerance=HISTORICAL_TOL,
        max_overall_metric_abs_delta=delta_overall,max_cell_metric_abs_delta=delta_cells,
        original_F1_U={arm:float(b.loc[arm,'F1_U']) for arm in ARMS},
        replayed_F1_U={arm:float(a.loc[arm,'F1_U']) for arm in ARMS})


def _verify_old_rows(scored,archive,pd,probability_columns):
    keys=['scope_id','arm','visit_id'];exact=['true_class','prediction'];floating=['CE','Brier',*probability_columns]
    path=c.checked(c.ROOT/archive['path'],archive['sha256'],'sealed post-barrier old-score row archive')
    old=pd.read_parquet(path,columns=keys+exact+floating).set_index(keys).sort_index()
    current=scored[scored.is_historical_direction].set_index(keys)[exact+floating].sort_index()
    c.require(len(old)==len(current)==11520 and old.index.is_unique and current.index.is_unique
        and old.index.equals(current.index),'all historical scored row identities match')
    c.require((old[exact].to_numpy()==current[exact].to_numpy()).all(),'historical truth and argmax exact replay')
    errors=(old[floating]-current[floating]).abs().max()
    c.require(errors.notna().all() and float(errors.max())<HISTORICAL_TOL,'historical CUDA score row replay')
    return dict(passed=True,rows=11520,truth_and_argmax_exact=True,max_CE_abs_delta=float(errors['CE']),
        max_Brier_abs_delta=float(errors['Brier']),max_probability_abs_delta=float(errors[probability_columns].max()))


def _write_bytes(path,payload):
    if c.fs(path).exists():c.require(c.fs(path).read_bytes()==payload,'existing sealed output would change '+c.rel(path))
    else:c.atomic(path,payload)


def _pct(x):return f'{100*float(x):.2f}%'
def _pp(x):return f'{100*float(x):+.2f}'
def _num(x):return f'{float(x):.6f}'
def _dep(x):return DEPLOYMENT.get(x,x)


def _duration(seconds):
    s=int(round(float(seconds)));return f'{s//3600} 小时 {(s%3600)//60} 分 {s%60} 秒'


def _table(header,rows):
    return ['| '+' | '.join(header)+' |','| '+' | '.join('---' for _ in header)+' |',
            *['| '+' | '.join(str(v) for v in row)+' |' for row in rows],'']


def _support(row):
    if row['lower']>0:return '区间支持正增量'
    if row['upper']<0:return '区间支持下降'
    return '区间跨越或触及零'


def _render(summary,tables,history,context,artifact_index,attempt_name,report_path):
    rows={v['arm']:v for v in summary['performance']};old={v['arm']:v for v in summary['historical_performance']}
    new={v['arm']:v for v in summary['additional_performance']};boot=summary['bootstrap']
    text=[f'# PTV1 固定方法伪目标轮换完整报告（{attempt_name}）','',
          f'在 36 个轮换统计格中，K11P 的 $F1_U$ 为 {_pct(rows["K11P"]["F1_U"])}，'
          f'K00P 为 {_pct(rows["K00P"]["F1_U"])}，K11Pperm 为 {_pct(rows["K11Pperm"]["F1_U"])}，'
          f'S 为 {_pct(rows["S"]["F1_U"])}。','',
          '## 设计与执行','',
          'SS、VLESS、Trojan、VMess 轮流充当排除部署。每个排除部署对应三个合法伪目标，剩余两个部署提供源训练访问。'
          '每个方向保留五个外折、两个内折和三个固定业务遮蔽，合计 360 角色。'
          '历史环包含 120 角色，新增轮换包含 240 角色。','',
          '每角色有 144 个源访问、48 个伪目标 C 校准访问和 24 个整内容留出的真实 query-post 访问。'
          '每个 query 内容的四次访问进入同一划分。每臂共有 8,640 条角色预测事件。'
          f'合并 34,560 行后，按真实身份去重得到 {summary["independent_contents"]} 个内容和 '
          f'{summary["independent_visits"]} 次访问。','',
          '四臂均使用 H96+T11+Q60 的 167 维表示及带权六类线性 softmax。S 的风险有 336 行。'
          'K00P、K11P、K11Pperm 保留相同的既有训练槽与 M8 生成槽，合计 1,488 行。'
          '总质量为 1，各业务质量为 1/6，生成槽质量为 1/30。使用普通 CE、原 W 的 0.0025 L2 和不惩罚的 bias。'
          '所有方法固定 t=4。原目标梯度门为 $10^{-5}$，独立目标和梯度重放误差门为 $10^{-10}$。','',
          '完整模型与尺度封存后生成新 query-post 预测。新预测全部封存后，统一接入 query 标签及历史普通 CE 评分行。'
          '统计阶段对完整四臂使用相同的六类概率与内容簇权重。','',
          '## 主指标和区间','',
          '每个「排除部署 × 伪目标 × 遮蔽」格内，先池化十个角色的六类混淆矩阵，再计算两项 U 业务宏 F1、四项 C 业务宏 F1 和六类宏 F1。'
          '36 格等权。CE 和 Brier 使用相同的格权重。','']
    text+=_table(['方法','F1_U','F1_C','六类 F1','CE_U','Brier_U','CE_C','Brier_C','最差伪目标 F1_U','最差方向 F1_U'],[
        (a,*[_pct(rows[a][k]) for k in ('F1_U','F1_C','F1_all')],
         *[_num(rows[a][k]) for k in ('CE_U','Brier_U','CE_C','Brier_C')],
         _pct(rows[a]['worst_deployment_F1_U']),_pct(rows[a]['worst_direction_F1_U'])) for a in ARMS])
    text+=[f'Bootstrap 在每个业务的三个内容内分层抽取整内容簇，共 {boot["draws"]:,} 次，seed 为 `{boot["seed"]}`。'
           f'同一抽样权重用于全部方法、方向和遮蔽。三项比较的家族标称覆盖率为 95%，每项双侧区间为 98.333333%。'
           f'CUDA64 与固定 {boot["CPU_fixed_draws"]} 次 CPU 抽样的最大差为 `{boot["max_abs_error"]:.3g}`。','']
    text+=_table(['比较','ΔF1_U pp','98.333333% 区间 pp','ΔCE_U','ΔBrier_U','区间判断'],[
        (f'{v["candidate"]} − {v["reference"]}',_pp(v['delta_F1_U']),
         f'[{_pp(v["lower"])}, {_pp(v["upper"])}]',_num(v['delta_CE_U']),_num(v['delta_Brier_U']),_support(v))
        for v in summary['comparisons']])
    text+=['## 历史环与新增方向','',
           f'历史 120 角色的普通 CE 原评分行经原 12 格口径重放。全部 {history["pooled_cells"]} 个方法格的指标最大偏差为 '
           f'`{history["max_cell_metric_abs_delta"]:.3g}`，{history["confusion_entries"]:,} 项混淆计数逐项相等。'
           '历史 12 格和新增 24 格分别估计。两者以 1:2 权重组成主 36 格估计量。','']
    text+=_table(['方法','历史 12 格 F1_U','新增 24 格 F1_U','全 36 格 F1_U','历史 CE_U','新增 CE_U'],[
        (a,_pct(old[a]['F1_U']),_pct(new[a]['F1_U']),_pct(rows[a]['F1_U']),_num(old[a]['CE_U']),_num(new[a]['CE_U']))
        for a in ARMS])
    text+=['下表各方向先在三个遮蔽格内计算指标，再做等权汇总。方向差同时反映伪目标和两个源部署的组合。','']
    dirs=[]
    for (ex,q),part in tables['direction_metrics'].groupby(['excluded_deployment','query_deployment'],sort=True):
        d=part.set_index('arm').F1_U;dirs.append((_dep(ex),_dep(q),*[_pct(d[a]) for a in ARMS],
             _pp(d['K11P']-d['K00P']),_pp(d['K11P']-d['K11Pperm']),_pp(d['K00P']-d['S'])))
    text+=_table(['排除','伪目标',*ARMS,'K11P−K00P pp','K11P−PERM pp','K00P−S pp'],dirs)
    text+=['## C 业务代价与错误翻转','',
           'C 实践范围按总体 1 个百分点、各伪目标部署 2 个百分点记录。','']
    text+=_table(['对照','范围','ΔF1_C pp','可接受代价 pp','实践范围'],[
        (v['reference'],_dep(v['level']),_pp(v['delta_F1_C']),f'{100*v["allowed_loss"]:.2f}',
         '范围内' if v['passed'] else '超出') for v in summary['C_practice_cost']])
    text+=_table(['比较','子集','角色事件','修复','新增错误','共同错','错分方向（对照→候选）','ΔCE','ΔBrier'],[
        (f'{v.candidate} − {v.reference}',v.subset,v.events,v.repaired,v.new_error,v.both_wrong,
         f'U→C {v.reference_U_to_C}→{v.candidate_U_to_C}；C→U {v.reference_C_to_U}→{v.candidate_C_to_U}',
         _num(v.delta_CE),_num(v.delta_Brier)) for v in tables['error_flip_summary'].itertuples()])
    text+=['## 业务与混淆矩阵','',
           '同一业务在不同遮蔽格中分别进入 U 或 C。以下业务分项按所属格等权，完整方向、部署、内容、边际分数和翻转记录见附表。','']
    text+=_table(['方法','业务','子集','F1','CE','Brier','平均真类边际'],[
        (v.arm,BUSINESS[v.class_id],v.subset,_pct(v.F1),_num(v.CE),_num(v.Brier),_num(v.margin))
        for v in tables['overall_business_metrics'].itertuples()])
    text+=['下列混淆矩阵合计所有角色事件。行是真类，列是预测类。主 F1 采用前述 36 格口径。','']
    for arm in ARMS:
        frame=tables['confusion_overall'];matrix=frame[frame.arm.eq(arm)].pivot(index='true_class',columns='prediction',values='count')
        text += [f'**{arm}**','']
        text += _table(['真类 / 预测',*BUSINESS],[(BUSINESS[y],*[int(matrix.loc[y,j]) for j in range(6)]) for y in range(6)])
    text+=['## 工程与证据边界','',
           '本轮是同批数据上的固定方法方向轮换。区间以已拟合模型和 18 个内容为条件。'
           '伪目标接受 C 校准，方向结果的解释范围是内部迁移。实际 H、H-pre、query-pre 和目标 U 训练数值受权限屏障约束。'
           '历史材料全局封存缺口及 CMA1 访问审计缺口随来源记录保留。','']
    budget=context.get('budget',{});gpu=context.get('gpu',{})
    for key,label in (('inherited_seconds','继承先导活动'),('activity_seconds','报告开始时累计活动'),
                      ('hard_seconds','累计硬上限'),('forecast_gate_seconds','保守预计门')):
        if key in budget:text.append(f'- {label} {_duration(budget[key])}。')
    if gpu:
        for key,label in (('sample_count','GPU 采样数'),('mean_utilization_percent','GPU 平均利用率 %'),
                          ('max_utilization_percent','GPU 峰值利用率 %'),('max_observed_memory_used_MiB','全机显存峰值 MiB'),
                          ('peak_allocated_bytes','CUDA 分配峰值 bytes'),('peak_reserved_bytes','CUDA 保留峰值 bytes')):
            if key in gpu:text.append(f'- {label} `{gpu[key]}`。')
    training=context.get('training_counts',{})
    if training:
        text+=['','| 训练与复用计数 | 数值 |','| --- | ---: |']
        for key,label in (('logical_endpoints','逻辑端点'),('pilot_endpoints','先导兼容端点'),
                          ('historical_endpoints','历史普通 CE 端点'),('new_LR','本次新增 LR'),
                          ('historical_replays','本次历史风险重放')):
            if key in training:text.append(f'| {label} | {training[key]} |')
        text.append('')
    timings=context.get('timings',{});phase_rows=[]
    for stage in timings.get('phases',[]):
        if 'phase' in stage and 'seconds' in stage:phase_rows.append((stage['phase'],f'{float(stage["seconds"]):.3f}'))
    for key,label in (('score_seconds','统一概率评分'),('statistics_seconds','全部内容簇统计'),
                      ('historical_replay_seconds','历史行与统计重放')):
        phase_rows.append((label,f'{float(summary[key]):.3f}'))
    text+=_table(['阶段','活动秒数'],phase_rows)
    text+=['','运行计数、阶段计时、预算、权限和封存屏障随 `summary.json` 保存。','',
           '## 可复核产物','']
    for name,d in artifact_index.items():
        path=c.ROOT/d['path'];link=Path(os.path.relpath(path,report_path.parent)).as_posix()
        text.append(f'- [{name}]({link})')
    return '\n'.join(text+['']).encode('utf-8')


def run(inventory,scored,attempt,context):
    """Score the raw merged prediction frame after all evaluation barriers."""
    start=time.perf_counter();attempt=Path(attempt).absolute()
    c.require(attempt.parent==c.OUT/'full' and re.fullmatch(r'[A-Za-z0-9_.-]+',attempt.name),'current full attempt output namespace')
    provenance=_provenance(context,attempt)
    import pandas as pd
    import numpy as np
    module=c.load_module('_ptv1_full_statistics',c.CODE/'statistics.py',STATISTICS_SHA)
    roles=inventory['roles'];labels=inventory['inherited_metadata']['cfg']['labels']
    cfg=dict(source_tasks=roles,labels=labels)
    columns=['scope_id','arm','visit_id','content_id','label_id','protocol','is_U',*module.LOGITS]
    c.require(set(columns)<=set(scored.columns),'caller supplies sealed merged logits and labels')
    t=time.perf_counter();scored=module.score(scored[columns],cfg);score_seconds=time.perf_counter()-t
    t=time.perf_counter();result=module.evaluate(scored,cfg,guard=c.guard);statistics_seconds=time.perf_counter()-t
    t=time.perf_counter();performance,cells,cm,sources=_history_sources(inventory,pd)
    history=_verify_history(result['tables'],performance,cells,cm,inventory['old_scored_descriptor']['arm_rename'],module.METRICS,pd)
    rows=_verify_old_rows(scored,provenance['old_score_archive'],pd,module.PROBS)
    history.update(sources=sources,old_row_reuse=context['old_replay'],score_row_replay=rows)
    historical_seconds=time.perf_counter()-t
    output=attempt/'statistics';c.ensure_directory(output);index={};paths=[]
    for name,table in result['tables'].items():
        c.guard();path=output/(name+'.csv');_write_bytes(path,table.to_csv(index=False,float_format='%.17g',lineterminator='\n').encode('utf8'))
        index[name]=c.descriptor(path);paths.append(path)
    array=io.BytesIO();np.savez_compressed(array,**result['arrays']);path=output/'bootstrap-arrays.npz'
    _write_bytes(path,array.getvalue());index['bootstrap-arrays']=c.descriptor(path);paths.append(path)
    path=output/'scored-predictions.parquet';buffer=io.BytesIO();scored.to_parquet(buffer,index=False,engine='pyarrow')
    _write_bytes(path,buffer.getvalue());index['scored-predictions']=c.descriptor(path);paths.append(path)
    path=output/'historical-replay.json';c.immutable(path,history);index['historical-replay']=c.descriptor(path);paths.append(path)
    index_path=output/'table-index.json';c.immutable(index_path,index);paths.append(index_path)
    summary=dict(result['summary'],historical_replay=history,provenance=provenance,
        training_counts=context['training_counts'],timings=context['timings'],gpu=context['gpu'],budget=context['budget'],
        barriers=context['barriers'],known_audit_gaps=inventory['known_audit_gaps'],
        score_seconds=score_seconds,statistics_seconds=statistics_seconds,historical_replay_seconds=historical_seconds,
        report_stage_seconds=time.perf_counter()-start,table_index=c.descriptor(index_path),
        array_axes=dict(arms=list(ARMS),cells=sorted(set(zip(scored.excluded_deployment,scored.query_deployment,scored.group))),
                        contents=sorted(scored.content_id.unique()),businesses=labels))
    summary_path=output/'summary.json';c.immutable(summary_path,summary);paths.append(summary_path)
    report_path=c.DOC/f'full-results-report-{attempt.name}-20261105.md'
    report=_render(summary,result['tables'],history,context,dict(index,summary=c.descriptor(summary_path)),attempt.name,report_path)
    _write_bytes(report_path,report);paths.append(report_path)
    complete=output/'complete.json';c.seal(complete,paths,experiment='PTV1',stage='full-statistics-and-report',
        source_only=True,rows=34560,roles=360,arms=4,historical_exact_replay=True,
        actual_H_completed=False,models_complete=provenance['barriers']['models_complete'],
        predictions_complete=provenance['barriers']['predictions_complete'],
        evaluation_input_complete=provenance['barriers']['evaluation_input_complete'])
    c.verify_receipt(complete)
    return dict(passed=True,summary=c.descriptor(summary_path),report=c.descriptor(report_path),
        complete=c.descriptor(complete),table_index=c.descriptor(index_path),
        top_line={key:summary[key] for key in ('performance','historical_performance','additional_performance',
                  'comparisons','C_practice_cost','independent_contents','independent_visits','bootstrap')})


def engineering():
    """Small synthetic historical replay positive and negative controls."""
    import pandas as pd
    rename={'S':'S','K00P_A0':'K00P','K11P_A0':'K11P','K11Pperm_A0':'K11Pperm'}
    performance=[dict(arm=k,F1_U=.5+i*.1) for i,k in enumerate(rename)]
    old=pd.DataFrame([dict(v,query_deployment=f'p{d}',mask=f'G{m}') for v in performance for d in range(4) for m in range(3)])
    cells=old.copy();cells['arm']=cells.arm.map(rename);cells['excluded_deployment']='synthetic'
    cm=pd.DataFrame([dict(arm=v.arm,query_deployment=v.query_deployment,mask=v.mask,
        true_class=i,prediction=j,count=int(i==j)) for v in old.itertuples() for i in range(6) for j in range(6)])
    new_cm=cm.copy();new_cm['arm']=new_cm.arm.map(rename);new_cm['excluded_deployment']='synthetic'
    overall=pd.DataFrame(performance);overall['arm']=overall.arm.map(rename)
    tables=dict(historical_metrics=overall,historical_12cell_metrics=cells,confusion_36cells=new_cm)
    proof=_verify_history(tables,performance,old,cm,rename,('F1_U',),pd)
    damaged=cm.copy();damaged.loc[0,'count']+=1
    try:_verify_history(tables,performance,old,damaged,rename,('F1_U',),pd)
    except RuntimeError:rejected=True
    else:rejected=False
    c.require(rejected,'historical exact confusion mismatch rejects report')
    return dict(passed=True,synthetic_only=True,old_confusion_entries=proof['confusion_entries'],
        old_48cell_float_replay=True,damaged_confusion_rejected=True,real_reads=0,new_training=0)
