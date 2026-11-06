# KTA1 Full-r6：多层缓存导入修复与续跑验收

状态快照：2026-11-03 17:19:40（UTC+8）。本文件记录修复与启动验收，尚不是完整实验结果报告。

## 修复内容

旧接口把上一层`imported-pilot-cache.json`原样复制后，又尝试在相同名称写当前层凭证，导致不可变文件冲突。

新`cache_import.import_cache`以直接来源完成凭证的完整SHA命名当前层凭证：`imported-cache-<source SHA>.json`。历史文件保持原字节；当前凭证不包含自身。所有来源文件、作用域、输入指纹及已存在目的文件先核验，逐字节一致的部分复制可以补齐，异字节文件拒绝覆盖。

`asset_reader.get_pool`不再以`pool.pt`存在作为跳过导入认证的理由。无认证来源、也无本层完成凭证的孤立`pool.pt`拒绝进入数值构建。

模型、损失、生成与采样、数据权限、依赖版本、原风险与数值门均未改变；四个持久CUDA工作线程/streams及float64计算路径保持原样。独立结项验证和报告仅增加R6命名空间支持。

## 验收结果

- 合成验收通过：原生、二级/三级导入、历史旧凭证名、重复幂等、部分复制恢复，以及损坏、错作用域、basename重名、自引用、路径逃逸和孤立pool拒绝；包含实际`get_pool`接口的模拟验收。
- 上次出错的真实R4 P缓存已在独立修复验收目录完成23成员导入及重复导入，文件SHA不变、新凭证独立、旧凭证保留；仅复制/哈希，未反序列化张量或拟合。
- 已认证16个完整头、48个内容单元、60个唯一探针及32个完整C9核。R5半成品排除，使用相同作用域的完整R4来源。
- 已认证48份内容通过实际`transfer_analysis._content`的复用入口，原结果不重新生成或评分。1080个分类模型及25,920行源内预测、原统计均复用。
- 恢复台账保留R5的7条新增冷头计时。旧16头的短重放不会覆盖历史观测或降低冷耗时估计；合成验收验证新头正常推进至17。
- 实际H/H-pre、query-pre和目标U训练数值禁用；本阶段不重新读取source-query。

R5可变checkpoint未直接纳入原停止全局seal的缺口保持公开。新恢复索引独立核验不可变生产者后绑定checkpoint字节，不补造历史读取日志或修改旧停止状态。

## 实际启动核验

后台进程PID为20492，执行冻结源码，输出目录为`outputs/kernel-transfer-analysis-kta1/run-01/full-r6`。

已实际通过原故障角色`source/f0/shadowsocks/G0/i1/vless`的`mix-0`缓存导入，生成本层完成凭证。其后第一个新增头`mix-1`已完成并封存，耗时约47.84秒，包含3个新内容单元及20个核Ridge中心逻辑拟合。

截至快照时间：

|项目|数值|
|---|---:|
|累计完成诊断头|17 / 960|
|本次R6新增完整头|1|
|待完成头|943|
|累计活动|约4小时02分钟|
|保守累计预计|约25.50小时|
|保守剩余预计|约21.46小时|
|批准硬上限／预计门|36小时／28.8小时|
|收尾预留|300秒|
|当前停止记录|无|
|即时GPU采样|36%，约1535MiB显存|

控制台`completed_heads=10`表示R6当前循环遍历的头，其中含重放；预算台账的`ledger_counts.completed_heads=17`是跨阶段已认证身份并集，应使用后者判断累计完成量。`fresh_heads=8`包含R5旧7条冷观测和R6新增1条，并非R6新做8头。

预计值会按原分项政策随实测更新，不保证矩阵一定能在额度内完成。触及预算、完整性或数值门时仍安全停止，不自动放宽设置。最终仍为完整源内实验，不能提前表述为实际H已完成。

## 文件索引

- 恢复合同：`plan/KTA1-full-r6-cache-import-recovery-contract-20261103.md`
- 合成验收代码：`eval/kernel_transfer_analysis_kta1/tests_cache_import.py`、`tests_transfer_runtime_r6.py`
- 真实故障缓存验收：`full-r6/repair-validation/complete.json`
- 复用认证：`full-r6/reuse/transfer-catalog-complete.json`、`reuse/handoff-verified.json`
- 正式工程验收：`full-r6/engineering-complete.json`
- 冻结源码：`full-r6/execution.json`
- 进度与预算：`full-r6/budget/latest.json`
- 控制台：`full-r6/logs/console.log`
