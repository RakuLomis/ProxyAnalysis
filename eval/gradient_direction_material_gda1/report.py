"""Engineering-only GDA1 report. No classifier scoring or query reader."""
from __future__ import annotations
import json
import common as c

def forecast(clock,timings,entries):
    import numpy as np
    # Physical new fits only; old aliases are not evidence of fitting speed.
    jobs=[x for x in entries if x.get('new_fit') and x.get('optimizer_seconds',x.get('seconds',0))>0]
    times=[float(x.get('optimizer_seconds',x.get('seconds'))) for x in jobs]
    if not times or not timings:return dict(passed=False,reason='insufficient completed engineering timings',requires_user_confirmation=True,full_authorized=False)
    prep=[x['prepare_seconds'] for x in timings];wall=[x['fit_wall_seconds'] for x in timings]
    slow_job=max(times);median=float(np.median(times));slow_scope=max(wall)
    rest=96;baseline_new=sum(bool(x.get('new_fit')) for x in entries)
    typical=rest*(float(np.median(prep))+float(np.median(wall)))+600
    conservative=1.2*(rest*max(max(prep)+slow_scope,max(prep)+8*slow_job/4)+1200)
    return dict(passed=True,full_authorized=False,requires_user_confirmation=True,activity_seconds=clock.activity(),remaining_source_scopes=rest,remaining_max_new_lr=768,pilot_completed_new_fits=baseline_new,observed_median_new_LR_seconds=median,observed_max_new_LR_seconds=slow_job,observed_max_scope_fit_wall_seconds=slow_scope,observed_max_prepare_seconds=max(prep),typical_remaining_seconds=typical,conservative_remaining_seconds=conservative,typical_cumulative_seconds=clock.activity()+typical,conservative_cumulative_seconds=clock.activity()+conservative,proposed_cumulative_hard_seconds=28800,proposed_forecast_gate_seconds=23040,passes_proposed_forecast_gate=clock.activity()+conservative<23040,nonfit_conservative_reserve_seconds=1200,uncertainty_multiplier=1.2,includes_scope_preparation_and_audit=True,new_META_inference_rows_max=25920,query_scoring_executed=False)

def build(summary,qualification,timings,forecast_value,synthetic,environment,gpu):
    path=c.DOC/'P0-P2-engineering-cuda-timing-report.md'
    def block(v):return '```json\n'+json.dumps(c.clean(v),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n```\n'
    rows=['# GDA1：P0—P2工程、CUDA与预算先导报告','日期：2026-10-31。本报告仅覆盖已授权工程先导；不包含query分类成绩或完整source/H结果。',
      '## 1. 执行状态',block(summary),
      '## 2. 固定设计','同一P生成材料、167维坐标、M8与L-P-4风险下，比较旧CE差、同父梯度GP、同内容同部署梯度中心GG、输入余弦XI、GP乘子归属置换GS。所有零方向共用原uniform，S-4冻结。',
      '梯度为(p−onehot_y)[x;1]的6×168矩阵，含bias、不含L2；生成父先计算八视图梯度再平均，Group先平均四个真实X梯度。权重范围[0.5,1.5]，原cell质量和M8保持，生成质量恒1/30。',
      '本轮原LR目标、t=4、lambda=0.0025、bias不惩罚、1024次LBFGS阶段及最多32次Newton、原梯度1e−5及目标/梯度重放1e−10门保持。',
      '## 3. 工程任务与端点','固定f0全部24个source任务，覆盖两inner。每任务11个不同候选风险，其中CE±与uniform核验后复用；8个新风险最多192次新LR。五评分家族的零方向为逻辑别名。每个source含144次合法源访问及48次伪目标C访问；不把M8或角色累加当成独立访问。',
      '## 4. 工程与数值验收',block(qualification),
      '## 5. 合成验收',block(synthetic),
      '## 6. 环境与CUDA',block(environment),block(gpu),
      'GPU利用率按2秒采样，并分开全部活动与fit时间窗。当前是小型凸LR和解析评分，GPU采样不等于数值验收；来源认证、文件I/O、变长线搜索及CUDA同步均单列计时。',
      '## 7. 逐作用域计时',block(timings),
      '## 8. 完整source预算建议',block(forecast_value),
      '完整轮仍待预算确认。本轮不进行query推理、评分或方向选择；192个工程端点合格也不意味着新评分已有业务增益。完整source若获批准，只补剩余96任务并复用合格先导，再全局封存模型、预测、标签评分和开发选择。实际H仍需独立合同。',
      '## 9. 权限与结论边界','仅合法source训练材料、冻结参考参数和元数据身份桥进入数值路径。未读取META/query输入、标签或评分表、query-pre、实际H及目标U训练数值；未拟合生成器、教师或实际outer模型。高梯度一致性不是因果效用，也不是内容外恢复证明。',
      '实现期有两次人工JSON结构检查仅保留工具记录，未纳入common会话读取日志，不能回填为完整程序审计。随后4.75秒元数据预检与正式执行均有结构化日志；这些活动全部计入同一累计预算。披露保存在engineering/development-access-note.json。',
      '原停止记录与旧结果保留。恢复只复用风险、数值门、来源和封存完全兼容的端点；未运行角色不算作uniform完成。',
      '## 10. 产物','运行目录：`outputs/gradient-direction-material-gda1/run-01/`。配套计划：`plan/GDA1-gradient-direction-material-score-source-plan-20261031.md`；配置：`plan/GDA1_arm_manifest_v1.json`。完整性由本轮源快照、合同、作用域端点、权限日志、数值与独立读回、预算及报告凭据绑定。']
    c.atomic(path,('\n\n'.join(rows)+'\n').encode('utf-8'));return path
