# PCGR1：最终420端点原坐标目标独立补充核验

本审计在原完整实验完成后单独执行，仅重建允许的source-post与目标C-post训练材料，读取既有C几何和冻结模型。没有重新拟合分类器、修改参数、读取H数值或目标U训练数值；原报告、原verification及completion均保持不变。

## 1. 核验范围与方法

- 60角色×7方法，共420个最终逻辑端点；不是420个新训练模型。
- 各角色重建外层640行原三槽训练材料、风险质量、尺度与CORAL，并核对模型mu/scale。
- 非零方法使用本方法对应的已封存矩阵及已选择lambda2，完整重放加权CE、原W上的L2和几何二次项。
- 同时独立核对矩阵迹式、因子范数式和自动微分梯度；bias不添加正则。
- S、选零及零矩阵别名按其同一目标核验，不为别名制造新拟合。
- 原坐标最大梯度仍为≤1e−5；目标及梯度独立重放误差仍为<1e−10；与来源optimizer目标差<1e−10。

## 2. 全部核验结果

| 方法 | 端点数 | 历史S别名 | 非零模型 | 最大原梯度 | 最大目标重放误差 | 最大来源目标差 | 最大来源梯度值差 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| S | 60 | 60 | 0 | 9.99452e-06 | 5.55112e-17 | 0 | 0 |
| Iso-Reg | 60 | 4 | 56 | 9.96988e-06 | 1.11022e-16 | 0 | 0 |
| PostRep-Reg | 60 | 9 | 51 | 9.96196e-06 | 5.55112e-17 | 0 | 0 |
| Group-M2-Reg | 60 | 6 | 54 | 9.99399e-06 | 1.13798e-15 | 0 | 0 |
| Group-Cov-Reg | 60 | 4 | 56 | 9.97072e-06 | 9.99201e-16 | 0 | 0 |
| Pair-M2-Reg | 60 | 7 | 53 | 9.99953e-06 | 3.33067e-16 | 0 | 0 |
| Pair-Cov-Reg | 60 | 7 | 53 | 9.99965e-06 | 3.88578e-16 | 0 | 0 |

完整逐端点值保存在`endpoints.parquet`，包含角色、部署、遮蔽、所选系数、源模型哈希、材料指纹、几何指纹、完整目标、几何惩罚、原梯度、来源日志和两条独立重放误差。

## 3. 总体数值与来源封存

```json
{
  "passed": true,
  "roles": 60,
  "arms": 7,
  "endpoints": 420,
  "historical_aliases": 97,
  "positive_fits_replayed": 323,
  "maximum_original_gradient": 9.999646232371011e-06,
  "maximum_objective_replay_error": 1.1379786002407855e-15,
  "maximum_gradient_replay_error": 4.192826641435943e-15,
  "maximum_source_objective_error": 0.0,
  "maximum_source_gradient_value_error": 0.0,
  "new_optimizer_fits": 0,
  "H_numeric_reads": 0,
  "H_pre_reads": 0,
  "target_U_training_numeric_reads": 0,
  "original_results_unchanged": true,
  "wait": {
    "wait_seconds": 1700.4661831999547,
    "waiting_activity_seconds": 0.0,
    "original_producer_pid": 27584,
    "completion_observed": true,
    "process_visibility_not_used": true
  }
}
```

补充脚本及其独立源码快照、现合同、原模型封存、原verification、原报告与原completion的哈希绑定在`audit-manifest.json`。
本补充核验只确认最终端点确实满足其登记的完整训练目标及原数值门，不重新评分业务结果，也不修改统计家族或既有结论。

## 4. 活动预算与读取边界

等待原驱动完成的时间不计作计算活动；本核验以独立`P5_original_objective_replay`阶段计入原累计活动台账。读取日志在本阶段退出时独立封存，最终累计时间与日志引用见`completion-with-original-replay.json`。

- 仅允许source-post/C-post、冻结C矩阵、模型、元数据及既有报告文件哈希。
- 不读取任何H特征、H标签或H-pre；不读取目标U训练数值。
- 没有进行优化器更新、选参、warm-start或模型权重写回。
