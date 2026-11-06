"""Independent PTV1 pilot readback, cost projection, and Markdown report.

This entry consumes JSON and checks opaque artifact hashes. The controller
supplies a closed attempt summary; this module has no tensor or query readers.
"""
from __future__ import annotations

from collections import defaultdict
import hashlib
import math
from pathlib import Path
import re

try:
    from . import common as c
except ImportError:
    import common as c

ARMS=('S','K00P','K11P','K11Pperm')
TIME_KEYS=('raw_read','operator_fit','generation','risk_assembly','lr_fit','seal','total')
LABELS={'raw_read':'合法训练包读取','operator_fit':'C核、尺度及CORAL','generation':'M8生成',
        'risk_assembly':'风险组装','lr_fit':'LR拟合或历史风险重放','seal':'端点封存','total':'角色总时间'}
FORBIDDEN=(('H_reads','actual_H_reads'),('query_pre_reads','source_query_pre_reads'),
    ('target_U_training_numeric_reads','target_U_training_reads'),
    ('source_query_reads','source_query_post_reads','source_query_decodes','source_query_decode_reads'))


def _desc(d):
    c.require(isinstance(d,dict) and set(('path','sha256'))<=d.keys(),'explicit artifact descriptor')
    path=c.ROOT/c.canonical(d['path']);digest=d['sha256']
    c.require(isinstance(digest,str) and re.fullmatch(r'[a-f0-9]{64}',digest),'explicit lowercase SHA256')
    return path,digest


def _read(d,purpose):
    path,digest=_desc(d)
    return c.auth_json(path,digest,purpose)


def _binding(seal,desc):
    _desc(desc)
    c.require(seal['files'].get(desc['path'])==desc['sha256'],'direct producer membership '+desc['path'])


def _source_descriptors(value):
    if isinstance(value,dict):
        if 'path' in value and 'sha256' in value:yield value
        else:
            for item in value.values():yield from _source_descriptors(item)
    elif isinstance(value,list):
        for item in value:yield from _source_descriptors(item)


def _permissions(value):
    c.require(isinstance(value,dict),'explicit pilot access counters')
    result={}
    for aliases in FORBIDDEN:
        present={name:value[name] for name in aliases if name in value}
        c.require(bool(present) and all(v==0 for v in present.values()),'zero forbidden accesses '+aliases[0])
        result[aliases[0]]=0
    return result


def _num(value,name):
    c.require(isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)
              and value>=0,'finite nonnegative '+name)
    return float(value)


def _numeric(value,arm):
    c.require(isinstance(value,dict) and value.get('accepted') is True,'numerically accepted endpoint')
    c.require(value.get('row_count')==(336 if arm=='S' else 1488),'same registered weighted risk row count')
    g=_num(value.get('max_gradient'),'original coordinate gradient')
    j=_num(value.get('objective_replay_error'),'objective replay error')
    d=_num(value.get('gradient_replay_error'),'gradient replay error')
    c.require(g<=1e-5 and j<1e-10 and d<1e-10,'unchanged original numerical gates')
    return dict(max_gradient=g,objective_replay_error=j,gradient_replay_error=d,row_count=value['row_count'])


def _read_endpoint(e,role,p0,old):
    arm=e['arm'];sid=role['role_id']
    c.require(arm in ARMS and e.get('scope_id',sid)==sid,'endpoint matches role and fixed arm')
    seal_path,_=_desc(e['complete'])
    seal=_read(e['complete'],'PTV1 endpoint source seal independent readback')
    c.require(seal['passed'] is True and isinstance(seal.get('files'),dict),'positive endpoint producer seal')
    _binding(seal,e['model']);_binding(seal,e['metadata'])
    model_path,model_sha=_desc(e['model']);c.checked(model_path,model_sha,'opaque PTV1 model bytes, no decode')
    md=_read(e['metadata'],'PTV1 accepted endpoint metadata independent readback')
    c.require(md['passed'] is True and md.get('accepted',True) is True
              and md.get('scope_id',md.get('role_id'))==sid and md['arm']==arm,
              'readback model identity, role and ordinary CE arm')
    c.require(md.get('lambda_x',md.get('lambda_W'))==.0025 and md.get('t')==4.
              and md.get('bias_regularized') is False and md.get('tau',0)==0,
              'original classification regularization and ordinary CE')
    if 'sha256' in md:c.require(md['sha256']==model_sha,'parameter metadata binds exact parameter file')
    if 'model' in md:c.require(md['model']==e['model'],'parameter metadata model descriptor')
    audit=md.get('risk_audit',md.get('audit',e.get('numeric_audit')))
    numeric=_numeric(audit,arm)
    fingerprint=md.get('risk_fingerprint',e.get('risk_fingerprint'))
    c.require(isinstance(fingerprint,str) and re.fullmatch(r'[a-f0-9]{64}',fingerprint),'exact training risk fingerprint')
    if old:
        ref=p0['model_refs'][sid][arm]
        c.require(ref['model']==e['model'] and ref['metadata']==e['metadata']
                  and ref['accepted_metadata']['risk_fingerprint']==fingerprint,
                  'historical endpoint keeps original certified parameter and risk identity')
        replay=e.get('replay',e.get('numeric_audit'))
        c.require(isinstance(replay,dict) and replay.get('risk_fingerprint')==fingerprint,
                  'new replay verifies exact original risk fingerprint')
        if seal.get('historical_reference_replay') is True:
            name=c.rel(seal_path.parent/'replay.json')
            replay_desc=dict(path=name,sha256=seal['files'][name])
            c.require(_read(replay_desc,'direct sealed historical risk replay')==replay,
                      'summary replay and direct producer proof identical')
        c.require(_num(replay.get('original_objective_abs_difference',0.),'historical objective difference')<1e-10,
                  'exact historical objective replay within original tolerance')
        numeric=_numeric(replay,arm)
    else:
        c.require(model_path.is_relative_to(c.OUT/'pilot'),'new parameter file in current PTV1 pilot')
        c.require(seal.get('scope_id',seal.get('role_id',sid))==sid and seal.get('arm',arm)==arm,
                  'new producer scope and arm identity')
        if 'material_complete' in md:
            material=role['material'];c.require(md['material_complete']==material['complete']
                and seal['material_complete']==material['complete'],'same independently sealed role material')
            m=_read(material['complete'],'new role training-material producer seal')
            c.require(m['passed'] is True and m['risk_fingerprints'][arm]==fingerprint,
                      'new material seal binds arm risk fingerprint')
            for key in ('values','metadata'):
                _binding(m,material[key]);p,digest=_desc(material[key]);c.checked(p,digest,'opaque sealed material member')
    return dict(arm=arm,scope_id=sid,historical=old,model=e['model'],metadata=e['metadata'],
        complete=e['complete'],risk_fingerprint=fingerprint,**numeric)


def _p90(values):
    return sorted(values)[max(0,math.ceil(.9*len(values))-1)]


def _cost(rows,count):
    parts=[]
    for key in TIME_KEYS:
        values=[r['stage_seconds'][key] for r in rows]
        by_direction=defaultdict(list)
        for r,value in zip(rows,values):by_direction[(r['excluded_deployment'],r['query_deployment'])].append(value)
        mean=math.fsum(values)/len(values);p90=_p90(values)
        slowest=max(math.fsum(v)/len(v) for v in by_direction.values())
        parts.append(dict(stage=key,pilot_sum_seconds=sum(values),mean_seconds=mean,p90_seconds=p90,
            slowest_direction_mean_seconds=slowest,max_seconds=max(values),
            projected_mean_seconds=count*mean,projected_conservative_seconds=count*max(p90,slowest)))
    return parts


def _forecast(rows,activity,complete):
    if not complete:
        return dict(available=False,reason='固定36角色与144端点尚未全部验收，现有计时不能作为完整轮预算门。')
    new=[r for r in rows if not r['is_historical_direction']]
    old=[r for r in rows if r['is_historical_direction']]
    a=_cost(new,216);b=_cost(old,108)
    measured_mean=a[-1]['projected_mean_seconds']+b[-1]['projected_mean_seconds']
    measured_tail=a[-1]['projected_conservative_seconds']+b[-1]['projected_conservative_seconds']
    # Real query and full reporting were outside the pilot capability. Keep
    # their allowance explicit and separate from measured task wall time.
    assumed_point=600.;assumed_tail=max(1200.,.15*measured_tail);reserve=300.
    predicted=measured_mean+assumed_point+reserve
    conservative=1.25*measured_tail+assumed_tail+reserve
    total=activity+conservative
    hard=max(2.,math.ceil(total/(.8*3600)*2)/2)
    return dict(available=True,remaining_new_roles=216,remaining_new_LR=864,remaining_historical_roles=108,
        remaining_historical_model_replays=432,new_stage_costs=a,historical_stage_costs=b,
        projected_measured_mean_seconds=measured_mean,projected_measured_tail_seconds=measured_tail,
        tail_safety_multiplier=1.25,unmeasured_query_scoring_statistics_and_report_mean_seconds=assumed_point,
        unmeasured_query_scoring_statistics_and_report_conservative_seconds=assumed_tail,
        prediction_timing_measured=False,closeout_reserve_seconds=reserve,activity_already_seconds=activity,
        predicted_remaining_seconds=predicted,conservative_remaining_seconds=conservative,
        conservative_cumulative_seconds=total,recommended_hard_hours=hard,
        recommended_forecast_gate_hours=.8*hard,
        estimator='sum remaining role counts times within-cohort total wall mean; conservative uses 1.25 times max(P90, slowest direction mean), explicit unmeasured allowance and reserve',
        stage_rows_are_diagnostics_not_additive_to_role_total=True,full_round_authorized=False)


def _duration(seconds):
    s=int(round(seconds));return f'{s//3600} 小时 {(s%3600)//60} 分 {s%60} 秒'


def _render(summary,proof,forecast,attempt):
    rows=proof['roles'];endpoints=proof['endpoints'];gpu=summary.get('gpu',{})
    text=[f'# PTV1 固定 36 角色工程先导（{attempt}）','',
        f'本次完成 {len(rows)}/36 个角色的记录核验和 {len(endpoints)}/144 个端点的独立读回。',
        f'原方向接受 {proof["historical_endpoints"]} 个兼容端点，新增方向接受 {proof["new_endpoints"]} 个 LR。'
        f'累计活动 {_duration(proof["activity_seconds"])}。','',
        '本轮固定 f0/i1，覆盖四个排除部署、每个排除部署对应的三个合法伪目标和三个业务遮蔽。'
        '四臂为 S、K00P、K11P 和 K11Pperm，使用 167 维六分类普通 CE，原 W 正则为 0.0025，t=4。'
        'S 保留 336 行，其他臂各保留 1,488 行，其中 N 槽为 1,152 行。','']
    error=summary.get('failure',summary.get('error'))
    if error is not None:text+=['## 停止记录','',f'`{c.clean(error)}`','']
    text+=['## 数值和来源核验','',
        '| 核验项 | 观察值 |','| --- | ---: |',
        f'| 最大原坐标梯度 | {proof["max_gradient"]:.6g} |',
        f'| 最大目标重放误差 | {proof["max_objective_replay_error"]:.6g} |',
        f'| 最大梯度重放误差 | {proof["max_gradient_replay_error"]:.6g} |','',
        '独立读回认证了端点模型字节、侧车、生产者封存及风险指纹，历史臂另核对当前重放与原风险指纹。'
        '读取接口只解析 JSON 与文件摘要。H、query-pre、源内 query 及目标 U 训练数值的读取计数均为 0。','',
        '## 角色计时','',
        '| 排除部署 | 伪目标 | 角色 | 读取 s | 核/尺度 s | 生成 s | 风险 s | LR s | 封存 s | 总计 s |',
        '| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in rows:
        values=' | '.join(f'{row["stage_seconds"][k]:.3f}' for k in TIME_KEYS)
        text.append(f'| {row["excluded_deployment"]} | {row["query_deployment"]} | `{row["role_id"]}` | {values} |')
    text+=['','## CUDA 采样','']
    for name in ('name','device_name','sample_count','mean_utilization_percent','max_utilization_percent',
                 'max_observed_memory_used_MiB','peak_allocated_bytes','peak_reserved_bytes','sampling_errors'):
        if name in gpu:text.append(f'- `{name}` = `{gpu[name]}`')
    if not gpu:text.append('先导没有提供可封存的 GPU 采样记录。')
    text+=['','## 完整轮预算建议','']
    if not forecast['available']:text.append(forecast['reason'])
    else:
        text+=[f'兼容复用先导后，剩余 216 个新角色、864 个 LR，以及 108 个历史角色的 432 个风险重放。'
          f'按角色总耗时均值预计剩余 {_duration(forecast["predicted_remaining_seconds"])}，'
          f'保守剩余 {_duration(forecast["conservative_remaining_seconds"])}，'
          f'含已发生的保守累计为 {_duration(forecast["conservative_cumulative_seconds"])}。','',
          '保守估计对新旧角色分别取 P90 与最慢方向均值的较大者，乘剩余角色数，再乘 1.25。'
          f'预测、标签评分、统计和报告未取得真实计时，暂为这些阶段单独预留 '
          f'{_duration(forecast["unmeasured_query_scoring_statistics_and_report_conservative_seconds"])}，另留 5 分钟收尾。'
          '分项表描述计算开销，按实测角色总耗时作预算，避免重复累计。','',
          f'建议累计硬上限 {forecast["recommended_hard_hours"]:.2f} 小时，'
          f'保守预计门 {forecast["recommended_forecast_gate_hours"]:.2f} 小时。','',
          '| 角色组 | 阶段 | 先导均值 s/角色 | P90 | 最慢方向均值 | 剩余均值预计 h |',
          '| --- | --- | ---: | ---: | ---: | ---: |']
        for group,key in (('新增','new_stage_costs'),('历史','historical_stage_costs')):
            for row in forecast[key]:
                text.append(f'| {group} | {LABELS[row["stage"]]} | {row["mean_seconds"]:.3f} | '
                    f'{row["p90_seconds"]:.3f} | {row["slowest_direction_mean_seconds"]:.3f} | '
                    f'{row["projected_mean_seconds"]/3600:.3f} |')
    text+=['','本次先导的权限截至训练端点。完整轮预算由后续独立合同确认。','']
    return '\n'.join(text).encode('utf-8')


def run(summary_path):
    """Close one completed or interrupted attempt from its immutable summary."""
    path=Path(summary_path).absolute();directory=path.parent;attempt=directory.name
    c.require(directory.parent==c.OUT/'pilot' and re.fullmatch(r'[A-Za-z0-9_.-]+',attempt),
              'one dedicated PTV1 pilot attempt')
    summary=c.read(path);permission=_permissions(summary['permissions'])
    p0seal=c.verify_receipt(c.OUT/'P0/complete.json')
    p0path=c.OUT/'P0/inventory.json';p0=_read(dict(path=c.rel(p0path),sha256=p0seal['files'][c.rel(p0path)]),'certified P0 role and source registry')
    authority=c.read(c.OUT/'budget/authorization.json')
    c.require(authority['passed'] and authority['pilot_authorized'] and not authority['full_round_authorized'],
              'pilot-only authorization')
    sources=[]
    for d in _source_descriptors(summary.get('source_seals',{})):
        source,digest=_desc(d);c.checked(source,digest,'opaque source or seal readback');sources.append(d)
    registry={r['id']:r for r in p0['pilot_roles']};c.require(len(registry)==36,'exact fixed pilot registry')
    rows=[];endpoints=[];seen=set()
    for record in summary['roles']:
        sid=record['role_id'];c.require(sid in registry and sid not in seen,'unique legal fixed pilot role')
        seen.add(sid);expected=registry[sid];old=expected['is_historical_direction']
        for key in ('is_historical_direction','excluded_deployment','query_deployment'):
            c.require(record[key]==expected[key],'current role matches certified scope '+key)
        stages={key:_num(record['stage_seconds'][key],key) for key in TIME_KEYS}
        arms=[e['arm'] for e in record['endpoints']]
        c.require(len(arms)==len(set(arms))<=4,'unique endpoint arms in each role')
        endpoints.extend(_read_endpoint(e,record,p0,old) for e in record['endpoints'])
        rows.append(dict(role_id=sid,is_historical_direction=old,excluded_deployment=record['excluded_deployment'],
            query_deployment=record['query_deployment'],stage_seconds=stages,verified_arms=arms))
    old_count=sum(e['historical'] for e in endpoints);new_count=len(endpoints)-old_count
    completed=summary['passed'] is True and len(rows)==36 and old_count==48 and new_count==96
    activity=_num(summary['activity_seconds'],'cumulative pilot activity')
    if c._clock is not None:activity=max(activity,c._clock.activity())
    proof=dict(passed=True,pilot_complete=completed,roles=rows,endpoints=endpoints,activity_seconds=activity,
        source_seals=sources,permissions=permission,historical_endpoints=old_count,new_endpoints=new_count,
        max_gradient=max((e['max_gradient'] for e in endpoints),default=0.),
        max_objective_replay_error=max((e['objective_replay_error'] for e in endpoints),default=0.),
        max_gradient_replay_error=max((e['gradient_replay_error'] for e in endpoints),default=0.),
        tensors_deserialized=0,predictions_scored=0,full_round_authorized=False)
    forecast=_forecast(rows,activity,completed)
    proof_path=directory/'closeout-verification.json';forecast_path=directory/'full-budget-forecast.json'
    c.immutable(proof_path,proof);c.immutable(forecast_path,forecast)
    report=c.DOC/f'pilot-report-{attempt}-20261105.md';payload=_render(summary,proof,forecast,attempt)
    if c.fs(report).exists():c.require(c.fs(report).read_bytes()==payload,'immutable pilot report content')
    else:c.atomic(report,payload)
    seal_path=directory/'pilot-closeout-complete.json'
    c.seal(seal_path,[path,proof_path,forecast_path,report],experiment='PTV1',stage='pilot-closeout',
        execution_passed=completed,verified_roles=len(rows),verified_endpoints=len(endpoints),
        verified_historical_endpoints=old_count,verified_new_endpoints=new_count,
        cumulative_activity_seconds=activity,full_round_authorized=False)
    seal=c.read(seal_path)
    for name,digest in seal['files'].items():
        c.require(hashlib.sha256(c.fs(c.ROOT/name).read_bytes()).hexdigest()==digest,'independent closeout seal readback '+name)
    return dict(passed=completed,verification_passed=True,report=c.descriptor(report),proof=c.descriptor(proof_path),
        forecast=forecast,forecast_descriptor=c.descriptor(forecast_path),complete=c.descriptor(seal_path))
