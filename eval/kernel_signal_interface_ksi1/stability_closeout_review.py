"""JSON/hash-only closeout of SR1; no model, tensor or feature readers."""
from __future__ import annotations
import collections
import statistics
import common as c
import stability_runtime as rt


def stats(values):
    values=sorted(values)
    return dict(n=len(values),min=min(values),median=statistics.median(values),max=max(values))


def table(headers,rows):
    return '\n'.join(['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|',
        *['|'+'|'.join(str(x) for x in row)+'|' for row in rows]])


def main():
    rt.authorize();clock=rt.Clock();clock.closing=True;c.initialize(clock);clock.guard()
    directory=rt.DIR
    anchors={c.OUT/'pilot-complete.json':'4721f5cf7bf444b4abe6ad317b453bc2d89fce33741d92a56e7c1736a964a61b',
        c.OUT/'postpilot-review-complete.json':'e7b26cb15e375d9fb682726fb81ab69af75493592b89f712a92cc823c47a6b4b'}
    for path,digest in anchors.items():c.checked(path,digest,'original closed qualification unchanged')
    receipt=c.verify_receipt(directory/'complete.json');summary=c.read(directory/'summary.json')
    c.require(receipt['execution_passed'] and summary['passed'],'completed SR1 before JSON-only review')
    roles=[];checks=[];points=[];truncation=[]
    for item in summary['role_results']:
        c.verify_receipt(c.ROOT/item['barrier']['path'])
        value=c.auth_json(c.ROOT/item['result']['path'],item['result']['sha256'],'own sealed SR1 result')
        sid=item['role_id'];bits=sid.split('/')
        roles.append(dict(role_id=sid,role_target=bits[2],mask=bits[3],query_deployment=bits[-1],
            fine_qualified=value['qualified_at_fine_count'],original_frozen_qualified=value['qualified_at_original_frozen_count']))
        checks.extend(dict(role_id=sid,**row) for row in value['finite_checks'])
        points.extend(dict(role_id=sid,**row) for row in value['point_audits'])
        truncation.extend(dict(role_id=sid,**row) for row in value['truncation'])
    c.require(len(checks)==144 and len(points)==84 and len(truncation)==72,'fixed original review scope')
    c.require(all(row['old_final_passed'] is False and row['allowance_source']=='old_frozen_record' for row in checks),
        'old failed records and exact numerical allowances retained')
    failures=[row for row in checks if not row['fine_derivative_qualified']]
    center_only=[row for row in checks if row['fine_derivative_qualified'] and not row['original_frozen_direction_qualified']]
    c.require(len(failures)==24 and len(center_only)==35,'separate registered-step failure and frozen-center mismatch')
    groups={}
    for field in ('h','arm','subset'):
        groups[field]=[]
        for key in sorted(set(row[field] for row in checks),key=str):
            rows=[row for row in checks if row[field]==key]
            groups[field].append(dict(value=key,n=len(rows),fine_qualified=sum(r['fine_derivative_qualified'] for r in rows),
                frozen_qualified=sum(r['original_frozen_direction_qualified'] for r in rows),
                registered_FD_failed=sum(not r['fine_FD_error_passed'] for r in rows)))
    paired=collections.defaultdict(list)
    for row in checks:paired[(row['role_id'],row['arm'],row['subset'])].append(row)
    both=dict(directions=len(paired),fine_both_steps=sum(all(r['fine_derivative_qualified'] for r in rows) for rows in paired.values()),
        frozen_both_steps=sum(all(r['original_frozen_direction_qualified'] for r in rows) for rows in paired.values()))
    numerical=dict(fine_gradient=stats([p['fine_audit']['max_gradient'] for p in points]),
        verified_gradient=stats([p['trial_audit']['max_gradient'] for p in points]),
        objective_drift=stats([p['objective_absolute_drift'] for p in points]),
        Newton_equation_relative_residual=stats([p['linear_relative_residual'] for p in points]),
        same_float_snapshots=sum(p['same_float_snapshot'] for p in points),
        posterior_risk_envelope=stats([r['fine_verified_empirical_uncertainty'] for r in checks]),
        envelope_divided_by_quarter_allowance=stats([4*r['fine_verified_empirical_uncertainty']/r['allowed_error'] for r in checks]),
        fine_verified_derivative_absolute_change=stats([abs(r['fine_verified_derivative_change']) for r in checks]),
        registered_FD_error_divided_by_allowance=stats([r['fine_FD_absolute_error']/r['allowed_error'] for r in checks]),
        h02_over_h01_FD_error_ratio=stats([r['error_ratio_h02_over_h01'] for r in truncation if r['error_ratio_h02_over_h01'] is not None]))
    result=dict(passed=True,metadata_only=True,source=c.descriptor(directory/'complete.json'),old_anchors_unchanged=True,
        aggregate=summary['aggregate'],groups=groups,both_steps=both,numerical=numerical,roles=roles,
        registered_step_failures=failures,fine_qualified_but_frozen_center_unstable=center_only,
        description_only_truncation=truncation,model_tensor_loads=0,feature_reads=0,new_fits=0,
        no_business_score_changes=True,full_round_authorized=False,A1_authorized=False,
        activity_seconds=clock.activity())
    c.immutable(directory/'closeout-analysis.json',result)
    lines=['# KSI1-SR1有限复核：结果解读与结项',
        '', '日期：2026-11-04。原先导、模型、预测、分类分数及原0/144资格记录保持不变。', '',
        '**本轮已完成。细档解的精度稳定性获得了支持，但原计划的全部局部归因资格仍未通过；不启动剩余108任务或A1。**', '',
        '## 1. 实施内容与固定口径', '',
        '复用原固定12个源内角色及84个细档点（12中心、72混合点）。逐点独立重算原目标、梯度和1007维无阻尼Hessian，执行一次Newton残差验算。没有新LBFGS拟合、生成材料或业务分类训练。', '',
        '保持167维H96/T11/Q60输入、原1488行风险、N质量1/30、原W-L2=0.0025及bias不惩罚。保持原h=0.01/0.02、原误差门及每条旧allowed_error。全部训练侧复核封存后才进行source-query-post离线评分。', '',
        '源内query仍只有6个不同内容、96次不同访问；角色事件和差分行不能视为独立的新访问。role_target与query_deployment继续分别记录。', '',
        '## 2. 关键结果', '',
        table(['检查','结果','含义'],[
            ['后验点核验','84 / 84','细档点经一次Newton验算仍满足固定精度政策'],
            ['细档→核验风险包络','144 / 144','原粗→细大变化并非最终细档的残余不稳定量'],
            ['细档→核验隐式导数稳定','144 / 144','新中心和重算Hessian得到相符的局部响应'],
            ['细档局部导数资格','120 / 144','其余24项在原步长直接FD误差超门'],
            ['兼顾原冻结中心的资格','85 / 144','另35项fine合格但原中心与fine响应未满足旧稳定要求'],
            ['旧最终资格','0 / 144，保留','新验收衡量不同的后验问题，不回写旧失败'],
            ['新增业务模型／实际H读取','0 / 0','本轮没有新的F1结果']]), '',
        f"144条是72个角色×方向×子集响应在两个步长下的检查；要求两个步长均通过时，细档为{both['fine_both_steps']}/72，兼顾原中心为{both['frozen_both_steps']}/72。不能把120条理解为120个独立任务。", '',
        '## 3. 按步长、方向和风险子集展开', '']
    for field,label in (('h','步长'),('arm','替换方向'),('subset','风险子集')):
        lines.extend([f'### {label}', '',table([label,'检查数','fine合格','兼顾原中心合格','直接FD失败'],
            [[r['value'],r['n'],r['fine_qualified'],r['frozen_qualified'],r['registered_FD_failed']] for r in groups[field]]), ''])
    lines.extend(['### 各角色（括号前为组织角色，query部署独立列出）','',
        table(['role_target','mask','query_deployment','fine / 12','原中心 / 12'],
            [[r['role_target'],r['mask'],r['query_deployment'],r['fine_qualified'],r['original_frozen_qualified']] for r in roles]), '',
        '## 4. 数值变化有多大', '',table(['量','中位数','最大值'],
            [[key,f"{value['median']:.6g}",f"{value['max']:.6g}"] for key,value in numerical.items() if isinstance(value,dict)]), '',
        f"84次验算中，与旧细档参数逐位完全相同的点为{numerical['same_float_snapshots']}个。每点均独立重算残差、Hessian和方程，不用重复快照充当零变化证据。", '',
        '原coarse→fine包络包含了从旧接受精度到细档精度的实际风险移动；它仍是旧验收量。新fine→verify包络只描述最终细档的后验稳定性，不是严格数值误差上界。', '',
        '## 5. 剩余失败在哪里', '',
        '**24项：原步长的直接差分误差超门。** fine和verified在相同24项失败，风险后验稳定门却全部通过。这支持应将当前问题与最终LR残差不稳区分。两步长误差比与二阶单侧差分的截断效应相符，但这是描述性证据，不是每项失败均由截断唯一解释的证明。Richardson只作描述，未用于发放资格。', '',
        '**35项：fine导数通过，但不能稳定代表原冻结theta0。** 原模型满足原1e−5梯度门，不等于其局部解级敏感性达到当前导数精度。不能将fine处的关系不加限定地写成原冻结分类器的因果归因。', '',
        '24+35=59，与144−85一致。不存在用失败trial回退fine、复制端点制造零差、回选步长或放宽导数门的处理。', '',
        '## 6. 对研究推进的含义', '',
        '本轮可以收紧上一轮“先导不稳定”的表述：执行、来源、原风险重放和最终细档解本身均正常；剩余限制是固定步长下的差分精度，以及原接受解与更精确中心的局部响应差异。', '',
        '旧冻结预测中CE改善主要落在仍判错的访问，且U修复与新增错误相抵，这些直接观察保持有效。解级局部CE导数不会自动解释完整s=1替换、类别翻转或F1；本轮也没有获得新的下游分类增益。', '',
        '当前在有限复核节点结项。若后续需要完整局部归因，应先单独登记有限差分精度政策与分析中心的适用对象；不默认增加精炼、缩步长、改门或启动A1。也可优先保留已有预测、margin及错误翻转的直接证据，避免数值归因成为新的无界分支。', '',
        '## 7. 成本、权限与产物', '',
        f"本次真实数值子进程约{summary['session_seconds']:.2f}秒；其中84点训练侧复核{summary['timings'][2]['seconds']:.2f}秒，query离线复核{summary['timings'][3]['seconds']:.2f}秒。", '',
        f"CUDA复核窗口设备利用率平均{summary['gpu']['fit']['utilization_mean']:.2f}%、峰值{summary['gpu']['fit']['utilization_max']:.0f}%，显存峰值{summary['gpu']['fit']['memory_peak_MiB']:.0f}MiB。设备级采样不等于进程独占利用率。", '',
        f"含此前先导、开发及本轮核验，本文生成前累计活动{clock.activity()/60:.2f}分钟；1小时上限保持。等待用户期间未计入活动。实际H/H-pre、query-pre、目标U训练数值读取均为0。", '',
        '- 原始完整复核报告：`docs/kernel-signal-interface-ksi1/stability-sr1-report-20261104.md`。',
        '- 逐项数值及24/35失败明细：`outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/closeout-analysis.json`。',
        '- SR1执行封存：`outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/complete.json`。',
        '- 本次元数据复核与补充报告封存：`outputs/kernel-signal-interface-ksi1/run-01/stability-sr1/closeout-review-complete.json`。'])
    report=c.DOC/'stability-sr1-results-interpretation-20261104.md'
    c.require(not c.fs(report).exists(),'new SR1 interpretation, no sealed report modification')
    c.atomic(report,('\n'.join(lines)+'\n').encode('utf8'))
    c.seal(directory/'closeout-review-complete.json',[directory/'closeout-analysis.json',report,
        directory/'complete.json',c.CODE/'stability_closeout_review.py'],metadata_only=True,
        old_records_preserved=True,new_fits=0,full_round_started=False,activity_seconds=clock.activity())
    clock.checkpoint('stability-reviewed-awaiting-qualified-next-contract')
    print(c.data_bytes(dict(passed=True,both_steps=both,numerical=numerical,groups=groups,
        report=c.rel(report),activity_seconds=clock.activity())).decode())


if __name__=='__main__':main()
