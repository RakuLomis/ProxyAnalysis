# NLS1：仅生成槽低温损失——P0—P1工程及预算先导报告

日期：2026-11-04。本轮仅实施固定12个源内任务的工程和数值先导，尚未完成120任务业务实验；未读取source-query，不存在本轮F1、CE或Brier业务结果。

## 1. 研究设计与唯一改动

生成器、实际M8、167维H96/T11/Q60坐标、原训练行与质量、t=4和六类线性分类器全部固定。仅N槽采用τ=0.25的缩放CE，X/A/T仍为普通CE。

$$J=\sum_{i\notin N}w_i CE(z_i,y_i)+\sum_{i\in N}w_i\,[0.25\,CE(z_i/0.25,y_i)]+0.0025\|W\|_F^2.$$

bias不惩罚；外乘τ保留，因此logits梯度为softmax(z/τ)−onehot(y)，没有额外统一乘4。Hessian的N协方差权重为w/τ，目标保持凸，但竞争梯度方向和范数都可能变化。推理仍使用原z及softmax(z)，不除以0.25。

零logits处，仅因目标定义改变，N总质量1/30对应的损失就减少约0.044794。新旧目标绝对值不可用于判定方法胜负；驻点验收针对各自目标，共同原CE风险仅另作重放诊断。

## 2. 固定矩阵、权限和实际完成范围

|项目|先导|完整轮计划|
|---|---|---|
|源内角色|12|120|
|三核|K00P / K11P / K11Pperm|相同|
|新A1 LR|36|360|
|已核验A0精确别名|36|360|
|已核验S精确别名|12|120|
|剩余新拟合|未启动|324|
|新生成|0|0|
|source-query读取|0|全部模型封存后|
|实际H／query-pre／目标U训练数值|0|0|

每角色使用原1488行：X144、A144、N1152、T48。N由144父访问×M8组成，认证区间[288,1440)，总质量1/30；全部六类总质量各1/6。只对认证N成员降温，不按C/U、错误状态或query信息选行。

完整轮七管线为三核×A0/A1加S，计划360新拟合＋480旧端点复用；完整20,160条角色访问预测中8,640条为新A1。先导36个新模型不是36个独立数据任务。

## 3. 工程及独立验收

|门|记录|
|---|---|
|执行状态|pilot-complete-awaiting-full-budget|
|独立metadata/hash核验|True|
|原数值门保持|True|
|新目标接受模型|36|
|模型载荷核验|仅封存SHA；报告/核验器不解码张量|
|形状/驻点来源|数值生产者审计元数据，经独立JSON及封存链核对|
|模型形状|[6, 167]|
|bias形状|[6]|
|推理温度|1|
|source-query、旧评分预测解码|0|

新目标的值、解析梯度与AD/HVP、τ=1旧风险等价、N成员mask和无N的S别名由工程产物单独保存。metadata-only核验不冒称重新计算模型参数梯度；它核对接受日志、配置、来源和每端点文件封存。

## 4. 36个新模型的数值验收

固定政策：max_iter=4000、max_eval=20000、LBFGS最多1024更新及Newton最多32更新；新目标原坐标最大梯度≤1e−5，独立目标和梯度重放误差均<1e−10。所有三核同政策、零参数初始化。

|scope_id|kernel|accepted|objective|max_gradient|objective_replay_error|gradient_replay_error|lbfgs_updates|newton_updates|function_evaluations|seconds|
|---|---|---|---|---|---|---|---|---|---|---|
|source/f0/shadowsocks/G0/i1/vless|K00P|True|0.10526271|6.1463364e-06|1.3877788e-17|1.0408341e-17|71|0|76|3.0583176|
|source/f0/shadowsocks/G0/i1/vless|K11P|True|0.10295593|7.4667903e-06|0|8.6736174e-18|73|0|76|3.2110193|
|source/f0/shadowsocks/G0/i1/vless|K11Pperm|True|0.10605843|8.034051e-06|0|6.9388939e-18|71|0|75|3.0063053|
|source/f0/shadowsocks/G1/i1/vless|K00P|True|0.097778279|9.8440459e-06|0|1.3877788e-17|80|0|84|3.623104|
|source/f0/shadowsocks/G1/i1/vless|K11P|True|0.094616373|6.3993035e-06|0|5.2041704e-18|76|0|79|3.2826122|
|source/f0/shadowsocks/G1/i1/vless|K11Pperm|True|0.096124729|8.7301539e-06|4.1633363e-17|6.9388939e-18|87|0|92|4.2112543|
|source/f0/shadowsocks/G2/i1/vless|K00P|True|0.10693933|8.4855914e-06|1.3877788e-17|1.3877788e-17|71|0|74|3.0141771|
|source/f0/shadowsocks/G2/i1/vless|K11P|True|0.10339855|9.8690849e-06|2.7755576e-17|5.2041704e-18|71|0|75|2.947323|
|source/f0/shadowsocks/G2/i1/vless|K11Pperm|True|0.10852274|7.3302811e-06|0|6.9388939e-18|72|0|77|3.4606154|
|source/f0/vless/G0/i1/trojan|K00P|True|0.13705475|8.8533505e-06|2.7755576e-17|3.469447e-18|69|0|74|3.2385224|
|source/f0/vless/G0/i1/trojan|K11P|True|0.13552298|8.6863237e-06|2.7755576e-17|6.9388939e-18|68|0|71|3.119124|
|source/f0/vless/G0/i1/trojan|K11Pperm|True|0.13870848|9.2485317e-06|0|6.2883726e-18|69|0|72|2.6389694|
|source/f0/vless/G1/i1/trojan|K00P|True|0.1454847|7.5984237e-06|2.7755576e-17|3.6862874e-18|62|0|66|2.3792426|
|source/f0/vless/G1/i1/trojan|K11P|True|0.14129288|5.5244713e-06|2.7755576e-17|2.1684043e-18|55|0|60|1.9608678|
|source/f0/vless/G1/i1/trojan|K11Pperm|True|0.14458861|7.2179985e-06|2.7755576e-17|3.1441863e-18|59|0|63|2.1781632|
|source/f0/vless/G2/i1/trojan|K00P|True|0.13746377|9.6486687e-06|0|3.0357661e-18|54|0|57|1.8427588|
|source/f0/vless/G2/i1/trojan|K11P|True|0.13633268|9.2276072e-06|0|3.0357661e-18|53|0|55|1.8302404|
|source/f0/vless/G2/i1/trojan|K11Pperm|True|0.13822171|9.8908295e-06|0|2.3852448e-18|51|0|54|1.7046357|
|source/f0/trojan/G0/i1/vmess|K00P|True|0.16320477|6.0809946e-06|0|4.3368087e-18|46|0|49|1.5004976|
|source/f0/trojan/G0/i1/vmess|K11P|True|0.15760473|8.6919436e-06|2.7755576e-17|3.469447e-18|52|0|55|1.7699899|
|source/f0/trojan/G0/i1/vmess|K11Pperm|True|0.16334714|9.8827565e-06|5.5511151e-17|3.469447e-18|55|0|59|1.8963849|
|source/f0/trojan/G1/i1/vmess|K00P|True|0.15607116|7.6104834e-06|0|3.469447e-18|48|0|51|1.5558764|
|source/f0/trojan/G1/i1/vmess|K11P|True|0.14771273|5.2595049e-06|0|6.0715322e-18|53|0|56|1.7570504|
|source/f0/trojan/G1/i1/vmess|K11Pperm|True|0.15342741|6.1210293e-06|5.5511151e-17|5.2041704e-18|54|0|56|1.5696791|
|source/f0/trojan/G2/i1/vmess|K00P|True|0.16331694|9.8483621e-06|2.7755576e-17|3.469447e-18|50|0|52|1.7030929|
|source/f0/trojan/G2/i1/vmess|K11P|True|0.1600644|7.8667106e-06|2.7755576e-17|4.3368087e-18|50|0|52|1.7119203|
|source/f0/trojan/G2/i1/vmess|K11Pperm|True|0.16413927|7.5432308e-06|0|5.2041704e-18|48|0|52|1.6742604|
|source/f0/vmess/G0/i1/shadowsocks|K00P|True|0.11090965|8.2034451e-06|0|1.9515639e-18|54|0|58|1.9466656|
|source/f0/vmess/G0/i1/shadowsocks|K11P|True|0.11045105|8.6620599e-06|0|4.3368087e-18|52|0|54|1.8518459|
|source/f0/vmess/G0/i1/shadowsocks|K11Pperm|True|0.11083685|9.6180996e-06|1.3877788e-17|4.2283885e-18|53|0|57|1.834196|
|source/f0/vmess/G1/i1/shadowsocks|K00P|True|0.10426368|7.8296858e-06|2.7755576e-17|2.3852448e-18|52|0|56|1.7860922|
|source/f0/vmess/G1/i1/shadowsocks|K11P|True|0.10225353|9.8359253e-06|1.3877788e-17|1.7347235e-18|48|0|51|1.6138742|
|source/f0/vmess/G1/i1/shadowsocks|K11Pperm|True|0.10287356|9.1278528e-06|0|2.6020852e-18|51|0|55|1.8272576|
|source/f0/vmess/G2/i1/shadowsocks|K00P|True|0.096807953|9.7648457e-06|0|2.6020852e-18|63|0|66|2.3346889|
|source/f0/vmess/G2/i1/shadowsocks|K11P|True|0.096490652|8.4313674e-06|1.3877788e-17|2.6020852e-18|65|0|68|2.3738093|
|source/f0/vmess/G2/i1/shadowsocks|K11Pperm|True|0.097062546|9.5818882e-06|0|2.1684043e-18|63|0|66|2.3032366|

各端点完整来源、目标/材料/mask指纹、原CE读回与求解成本见CSV附件。原CE梯度不再驻点并不构成新目标数值失败；同样，新目标驻点合格不构成业务有效证据。

## 5. CUDA与阶段计时

### gpu

```json
{
  "all": {
    "memory_peak_MiB": 2286.0,
    "power_mean_W": 23.98088888888889,
    "samples": 45,
    "utilization_max": 62.0,
    "utilization_mean": 29.755555555555556
  },
  "device_level_not_process_exclusive": true,
  "errors": 0,
  "fit": {
    "memory_peak_MiB": 2286.0,
    "power_mean_W": 25.167777777777776,
    "samples": 27,
    "utilization_max": 41.0,
    "utilization_mean": 31.74074074074074
  },
  "sample_interval_seconds": 1.0
}
```

### timings

```json
[
  {
    "phase": "P0-source-metadata-and-contract",
    "seconds": 15.301371000008658
  },
  {
    "phase": "P1-engineering-synthetic-CUDA",
    "seconds": 4.318127800012007
  },
  {
    "phase": "P1-fixed12-real-training-and-aliases",
    "seconds": 29.926802499918267
  }
]
```

### resources

```json
{
  "active_tasks": 0,
  "already_closed": false,
  "callback_errors": [],
  "cleanup_history": [
    {
      "active_workers": 0,
      "after": {
        "allocated_bytes": 335544320,
        "process_peak_allocated_bytes": 411564032,
        "process_peak_reserved_bytes": 513802240,
        "reserved_bytes": 335544320
      },
      "before": {
        "allocated_bytes": 368442368,
        "process_peak_allocated_bytes": 411564032,
        "process_peak_reserved_bytes": 513802240,
        "reserved_bytes": 513802240
      },
      "caller_owned_tensors_unchanged": true,
      "label": "nls1-pilot-role-batch",
      "model_or_data_reads": 0,
      "passed": true,
      "process_peak_counters_reset": false,
      "python_unreachable_collected": 4313,
      "released_reserved_bytes": 178257920,
      "seconds": 0.07904270011931658,
      "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
    },
    {
      "active_workers": 0,
      "after": {
        "allocated_bytes": 335544320,
        "process_peak_allocated_bytes": 411564032,
        "process_peak_reserved_bytes": 513802240,
        "reserved_bytes": 335544320
      },
      "before": {
        "allocated_bytes": 361136640,
        "process_peak_allocated_bytes": 411564032,
        "process_peak_reserved_bytes": 513802240,
        "reserved_bytes": 486539264
      },
      "caller_owned_tensors_unchanged": true,
      "label": "nls1-pilot-role-batch",
      "model_or_data_reads": 0,
      "passed": true,
      "process_peak_counters_reset": false,
      "python_unreachable_collected": 3162,
      "released_reserved_bytes": 150994944,
      "seconds": 0.07922199997119606,
      "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
    },
    {
      "active_workers": 0,
      "after": {
        "allocated_bytes": 335544320,
        "process_peak_allocated_bytes": 411564032,
        "process_peak_reserved_bytes": 513802240,
        "reserved_bytes": 335544320
      },
      "before": {
        "allocated_bytes": 358650880,
        "process_peak_allocated_bytes": 411564032,
        "process_peak_reserved_bytes": 513802240,
        "reserved_bytes": 486539264
      },
      "caller_owned_tensors_unchanged": true,
      "label": "nls1-pilot-role-batch",
      "model_or_data_reads": 0,
      "passed": true,
      "process_peak_counters_reset": false,
      "python_unreachable_collected": 2797,
      "released_reserved_bytes": 150994944,
      "seconds": 0.07797809992916882,
      "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
    },
    {
      "active_workers": 0,
      "after": {
        "allocated_bytes": 335544320,
        "process_peak_allocated_bytes": 411564032,
        "process_peak_reserved_bytes": 513802240,
        "reserved_bytes": 335544320
      },
      "before": {
        "allocated_bytes": 335544320,
        "process_peak_allocated_bytes": 411564032,
        "process_peak_reserved_bytes": 513802240,
        "reserved_bytes": 335544320
      },
      "caller_owned_tensors_unchanged": true,
      "label": "pool-close",
      "model_or_data_reads": 0,
      "passed": true,
      "process_peak_counters_reset": false,
      "python_unreachable_collected": 574,
      "released_reserved_bytes": 0,
      "seconds": 0.0723979000467807,
      "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
    }
  ],
  "close_cleanup": {
    "active_workers": 0,
    "after": {
      "allocated_bytes": 335544320,
      "process_peak_allocated_bytes": 411564032,
      "process_peak_reserved_bytes": 513802240,
      "reserved_bytes": 335544320
    },
    "before": {
      "allocated_bytes": 335544320,
      "process_peak_allocated_bytes": 411564032,
      "process_peak_reserved_bytes": 513802240,
      "reserved_bytes": 335544320
    },
    "caller_owned_tensors_unchanged": true,
    "label": "pool-close",
    "model_or_data_reads": 0,
    "passed": true,
    "process_peak_counters_reset": false,
    "python_unreachable_collected": 574,
    "released_reserved_bytes": 0,
    "seconds": 0.0723979000467807,
    "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
  },
  "closed": true,
  "completed_tasks": 36,
  "device": "cuda:0",
  "failed_tasks": 0,
  "initialized_workers": 4,
  "map_running": false,
  "model_or_data_reads": 0,
  "numerical_policy_changed": false,
  "peak_active_tasks": 4,
  "persistent_streams": 4,
  "submitted_tasks": 36,
  "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
  "worker_allocator_empty_cache": false,
  "workers": 4
}
```

### 角色加载与求解墙钟

|角色|加载秒|训练墙钟秒|
|---|---|---|
|source/f0/shadowsocks/G0/i1/vless|0.5893273|2.5783144|
|source/f0/shadowsocks/G1/i1/vless|0.5088462|2.5783144|
|source/f0/shadowsocks/G2/i1/vless|0.4860606|2.5783144|
|source/f0/vless/G0/i1/trojan|0.4836588|2.5783144|
|source/f0/vless/G1/i1/trojan|0.4779496|1.502203|
|source/f0/vless/G2/i1/trojan|0.5952192|1.502203|
|source/f0/trojan/G0/i1/vmess|0.4997181|1.502203|
|source/f0/trojan/G1/i1/vmess|0.4654817|1.502203|
|source/f0/trojan/G2/i1/vmess|0.4659677|1.5627532|
|source/f0/vmess/G0/i1/shadowsocks|0.5008997|1.5627532|
|source/f0/vmess/G1/i1/shadowsocks|0.459163|1.5627532|
|source/f0/vmess/G2/i1/shadowsocks|0.4600183|1.5627532|

四持久工作线程/四CUDA streams按模型并发；显存低不等于计算错误。小凸模型、线搜索同步、来源认证和I/O会限制平均占用；不通过扩大模型或科学矩阵填满显存。CUDA数值窗口与全活动平均应分别阅读。

## 6. 活动预算、剩余矩阵与建议

|项目|记录|
|---|---|
|本轮累计活动秒|725.51093|
|先导硬限秒|3600|
|收尾预留秒|300|
|剩余新LR|324|
|预计剩余秒|2006.0933|
|保守剩余秒|2268.0502|
|保守累计秒|2993.5612|
|建议完整硬限秒|14400|
|建议保守门秒|11520|

完整轮预算须包含本轮已经发生的先导活动，并另计剩余324模型、作用域认证/初始化、旧端点复用、新推理、标签释放、共享内容bootstrap和报告。并行工作耗时不重复相加；预算建议不是完成时长保证。完整轮仍等待用户确认。

## 7. 数据权限与封存

```json
{
  "H_reads": 0,
  "existing_prediction_reads": 0,
  "material_tensor_reads": 12,
  "model_tensor_reads": 48,
  "new_generation": 0,
  "query_pre_reads": 0,
  "source_query_post_reads": 0,
  "target_U_training_numeric_reads": 0,
  "training_role_reads": 12
}
```

先导不读取真实source-query输入/标签，不解码旧已评分预测，不读取实际H、H-pre、query-pre和目标U训练数值。所有旧模型、生成器、停止记录和科学分数保持不变。

## 8. 下一阶段与结论边界

本轮只裁决实现、来源、数值与预算能否支持完整矩阵，不以先导F1/MSE正向作为放行门。先导通过后，核验复用36个新端点，补324个；全部360新模型和480旧引用封存后，才执行post-only推理及统一评分。

完整轮五项主比较为K11-A1相对旧K00-A0、自身A0、同温度K00-A1、同温度PERM-A1，以及核×损失交互项。使用同内容簇重采样，并报告相对K00-A0与S的C代价、CE/Brier及错误翻转。仅某个损失主效应正向，不足以证明特别利用新增关联；这仍是同批历史数据的源内内部评价。

## 9. 完整附件

- [pilot-endpoints.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/n-slot-loss-smoothing-nls1/run-01/report-tables/pilot-endpoints.csv)
- [pilot-role-times.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/n-slot-loss-smoothing-nls1/run-01/report-tables/pilot-role-times.csv)

输入摘要：`outputs/n-slot-loss-smoothing-nls1/run-01/pilot-summary.json`；SHA：`f33f223467e4568011247cf598b741a33161b22f2b9622673714bce4afd152c9`。
