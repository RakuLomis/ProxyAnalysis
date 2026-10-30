# STV1 P0—P2详细结项与完整预算建议

日期：2026-10-28。状态：先导通过，完整源内实验待预算确认；没有读取真实query、query-pre、实际H或目标U训练数值。

## 1. 已执行范围

P0认证120源内任务及原18query内容／288访问的期望覆盖；P1完成60角色、10800谱偏移、27000业务对及原J分数账本；P2完成12固定源内任务，P/G核不重训，新增9216个训练访问视图和336个L/J/F端点。其中276新拟合、60精确复用旧RR/S J。不是336个新拟合，也不是9216次真实访问。

| rule | reused_old | endpoints |
| --- | --- | --- |
| F | False | 144 |
| J | False | 84 |
| J | True | 60 |
| L | False | 48 |

## 2. 工程与数值验收

| item | value |
| --- | --- |
| physical_endpoints | 336 |
| unique_model_files | 336 |
| generated_training_access_views | 9216 |
| maximum_original_gradient | 9.999944220935296e-06 |
| maximum_objective_replay_error | 1.249000902703301e-16 |
| maximum_gradient_replay_error | 1.734723475976807e-17 |
| independently_hashed_files | 906 |
| file_claims_verified | 906 |
| synthetic_NR2_fits | 19 |
| synthetic_Newton_exercises | 1 |

独立读回只解析元数据、流式核验参数文件字节，不解码模型／核。工程测试包含moment、数据质量、原CC1 codec／采样／聚合、FD/HVP、原L2、LR嵌入、Newton、并发一致及安全退出恢复。

## 3. 既有谱账本的主要观察

R-ID的原坐标U业务均值差RMS约1.90e-16，但有限谱均值距离平方仍约0.25611；R-NONE约0.33106，S约0.07680。R-ID旧J投影后的中心分数偏移范数约6.60，S约0.565。这支持继续检查非线性分布偏移和读出放大，但全部是同训练内容RR参照；不是新增真实query分类证据。GroupTarget距离略小等描述也不等于其业务收益更好。完整分项见[谱账本报告](existing-spectral-ledger-report.md)。

## 4. CUDA及并发

1/2/4/8路合成吞吐约5.75/6.10/7.55/7.41模型每秒，logits误差0、argmax精确一致，固定选择4路。P2采样457次，GPU均值29.15%、峰值73%；进程allocated峰值4937.22MiB、reserved6192.00MiB。整卡峰值还包括其他进程。小模型线搜索、同步、充分数值重放与落盘限制平均利用率，8路没有优于4路；不据此扩大科学候选。

## 5. 实际成本与完整轮建议

原先导关闭活动1598.538秒（26分38.54秒），包含两次工程停止；本次独立核验／报告另计，最终见pilot-final-completion.json。最慢source作用域45.390秒；剩余108任务，保守完整累计预计9225.861秒，即2.563小时。该值另留1200秒用于query、统计和报告，并对剩余乘1.25。
建议采用完整轮累计8小时硬上限、6.4小时预计门，包含本轮全部活动。按当前估计完成约还需2小时7分钟；这是外推，不是时间保证。下一轮先认证复用336个先导端点与既有缓存，仅补剩余3024逻辑端点；尚未实际重放的旧候选不能提前全部宣称复用通过。

## 6. 停止记录与来源边界

| path | sha256 | error |
| --- | --- | --- |
| outputs/spectral-transfer-validation-stv1/run-01/stops/P0_contract_inventory-1793177794325468000.json | d2313a336fd613a45e3c5288e4067327b399b63495cdf0f54a6592f9767c4ba3 | three query contents per business from existing task metadata |
| outputs/spectral-transfer-validation-stv1/run-01/stops/P2_engineering_synthetic-1793178981987094500.json | 9d598344bd81da46357bf0f2cef12d3317e787a91a119c1032b3cb81cd9de185 | could not determine the shape of object type 'DataFrame' |
| outputs/spectral-transfer-validation-stv1/run-01/stops/pilot-process-1793177924993281500.json | 3d31445ad649cc221faa0a8ae740dc27d4ad8a61c83191b67aa345666b4428ee | three query contents per business from existing task metadata |
| outputs/spectral-transfer-validation-stv1/run-01/stops/pilot-process-1793178993149271000.json | 4227e8d65ae38e0ea6651fef6c73ee4a27834fbbeeb7a08e26bb11925a14c677 | could not determine the shape of object type 'DataFrame' |

第一处是历史类别整数索引与名称字符串接口不一致，修复只作编码适配；第二处是DataFrame张量转换未沿用原CC1 np.asarray路径，修复只恢复原转换语义。同时修复了重复进度字段的潜在收尾异常并补合成检查。旧停止、执行快照和工程记录保留，模型、数据权限与数值门未变。历史CC1 source producer／pre-flow sidecar的外层摘要缺口在contract逐项记录，没有宣称事后补齐或消除。

## 7. 完整轮待验证问题

所有模型封存后才读真实source-query-post，全部预测封存后才读标签。按18内容做共享分层重采样，检验F对同材料L、同规则S、Group及谱增量交互四项比较。当前没有新的F1／CE／Brier；训练端点和谱偏移诊断不等于迁移收益。完整轮仍无实际H阶段。

[逐作用域完整计时与验收](P0-P2-engineering-and-budget-report.md)。
