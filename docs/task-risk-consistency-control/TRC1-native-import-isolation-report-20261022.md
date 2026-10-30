# TRC1 原生导入隔离验证详细报告

日期：2026-10-22。仅环境诊断，无训练、真实流量读取或正式实验。

## 1 结果摘要

12个预登记导入格实际执行 12 项，干净完成 10 项；
3个条件合成格实际执行 3 项，干净完成 3 项。
“正常退出但带原生异常文本”单列，不当作干净通过；超时被终止也不冒充自发原生崩溃。

## 2 范围和预算

原累计保守计入538秒；本验证上限300秒，计算窗口270秒，预留30秒收尾。每子进程最多20秒，必要时仅终止本次明确启动的子进程。
六个预登记导入格各使用两个新进程；不是失败后不断重试。合成步骤只在预登记依赖格两次均干净完成、且预算充足时运行。
继承本次启动父环境，不改变依赖、DLL/PATH、OMP/MKL/KMP值或模型。仅启用无缓冲UTF-8日志和faulthandler。
这些格不是ER1完整重放：不启动其遥测线程或源数据加载，未复刻ER1在Torch导入后才执行OMP/MKL setdefault的步骤。

## 3 解释器与依赖

解释器：`D:\Tools\Anaconda\envs\Pytorch312\python.exe`；Python：`3.12.8`。

| 包 | 已安装版本 |
| --- | --- |
| numpy | 2.0.1 |
| pandas | 2.2.3 |
| pyarrow | 24.0.0 |
| torch | 2.5.1 |
| psutil | 5.9.0 |

环境、安装元数据及有限二进制哈希见environment-before.json；importlib.metadata只读取安装元数据，不在父进程导入原生包。
各子进程边界记录环境白名单及已导入扩展模块路径。搜索路径与模块路径不是完整DLL实际装载列表，不能直接作为DLL冲突证明。

## 4 完整固定矩阵

| 格 | 导入顺序 |
| --- | --- |
| I1 | pyarrow |
| I2 | pyarrow.dataset → pyarrow.parquet |
| I3 | pandas → pyarrow.dataset → pyarrow.parquet |
| I4 | torch |
| I5 | numpy → torch → pandas → pyarrow.dataset → pyarrow.parquet |
| I6 | numpy → pandas → pyarrow.dataset → pyarrow.parquet → torch |

| 格 | 次数 | 状态 | 原始退出码 | 十六进制 | 秒 | 最后开始的模块 |
| --- | --- | --- | --- | --- | --- | --- |
| I1 | 1 | clean_completed | 0 | 0x0 | 0.3147 | pyarrow |
| I2 | 1 | clean_completed | 0 | 0x0 | 0.8164 | pyarrow.parquet |
| I3 | 1 | clean_completed | 0 | 0x0 | 0.8187 | pyarrow.parquet |
| I4 | 1 | clean_completed | 0 | 0x0 | 4.0882 | torch |
| I5 | 1 | native_access_violation_exit | 3221225477 | 0xc0000005 | 19.1471 | pyarrow.dataset |
| I6 | 1 | clean_completed | 0 | 0x0 | 5.3516 | torch |
| I1 | 2 | clean_completed | 0 | 0x0 | 0.3146 | pyarrow |
| I2 | 2 | clean_completed | 0 | 0x0 | 0.8165 | pyarrow.parquet |
| I3 | 2 | clean_completed | 0 | 0x0 | 0.8176 | pyarrow.parquet |
| I4 | 2 | clean_completed | 0 | 0x0 | 4.0882 | torch |
| I5 | 2 | native_access_violation_exit | 3221225477 | 0xc0000005 | 19.2945 | pyarrow.dataset |
| I6 | 2 | clean_completed | 0 | 0x0 | 5.2982 | torch |
| S1 | 1 | clean_completed | 0 | 0x0 | 0.8157 | pyarrow.parquet |
| S2 | 1 | clean_completed | 0 | 0x0 | 5.3543 | torch |
| S3 | 1 | clean_completed | 0 | 0x0 | 6.0107 | torch |

## 5 合成 I/O 与 CUDA 条件检查

S1采用I3顺序，仅在I3两次干净完成后测试。S2采用I6顺序，要求I6两次干净完成且S1干净通过。S3同样采用I6顺序，要求Torch两次干净完成且S2干净通过。
合成表仅8行、4个META字段，全部为新造字符串；验证完整8行读回和固定content过滤后4行的精确内容。
S3至多一次16×8与8×6的CUDA float64矩阵乘法，对照独立整数求和，误差门1e-10；随后再次检查同样的合成Parquet。不构造模型、不反传、不调用优化器。
S3不是ER1首次在CUDA后延迟导入_dataset的完全重放，因为I6已提前加载dataset；即使通过也只支持该已加载路径的有限算术/I/O组合。

## 6 关键观察和解释边界

- I1：clean_completed；clean_completed。
- I2：clean_completed；clean_completed。
- I3：clean_completed；clean_completed。
- I4：clean_completed；clean_completed。
- I5：native_access_violation_exit；native_access_violation_exit。
- I6：clean_completed；clean_completed。

两次干净完成只说明这两次未复现，不能排除间歇性问题；若不同顺序结果不同，只支持顺序敏感候选，不足以认定某个DLL冲突。
原生崩溃的最终栈位置和完整stderr保留于cases目录；先出现异常文本但之后继续的进程，不会仅凭文本被记成实际崩溃。
这些技术重复不是独立环境样本，不报告显著性或把通过比例解释为可靠性概率。任何合成检查通过都不能代替TRC1 P0/P1或原LR数值验收。

## 7 完整性和后续

旧停止和代码核验：True；依赖元数据及二进制快照未变：True。
本次未恢复TRC1、未读取真实数据或历史H/U数值、未拟合模型，也未更改Pytorch312依赖版本。
若有干净完成顺序，只可登记为下一步有界恢复验证的候选，不自动更换正式加载策略。依赖、DLL搜索策略或读取架构的修改须另行确认。
原run-01及ER1停止记录、缺口和旧业务结果均保留；本诊断不能为旧运行补定根因。

## 8 计时和文件

报告生成前本轮实际时钟：80.010727秒；最终账本以budget-accounting.json和completion.json为准，父子耗时不重复相加。
本次最多新增300秒，因此累计最多838秒；不能从导入耗时推算完整训练矩阵预算。
运行目录：`outputs/task-risk-consistency-control-20261022/native-import-isolation-01`；代码：`eval/trc1_native_import_isolation`。
逐格launch/observation、两路日志、边界记录、版本与哈希、跳过原因及最终封存均在新目录，未覆盖旧文件。
