# TRC1 启动链路修复与最小合成验证最终报告

日期：2026-10-22。修复范围：返回字段、目录前置条件、阶段计时、子进程预算、源码交接，以及最小启动/退出/读回流程。

## 1 结论

最新结项：最小启动链路通过；最终独立读回在API签名比较修订后通过。第一次读回失败及原completion保持原样，最新状态由本报告第11节和readback-cr1最终记录给出。

**修订后的最小启动链路已通过合成验证和运行前后源码一致性检查。** 原路径探针此次也真正执行，所需13项元数据句柄/身份检查全部通过，退出码0。正常、预期失败、异常退出、超时终止、错误返回结构和读回失败均按合同分别处理。

这次结果不再是“只有源码写好但探针没运行”。但通过范围仍然是**新目录下的启动链路和合成材料**，不是完整FR1验收，也没有恢复科学实验：

- 历史生产路径认证适配器尚未完成；
- 1550端点元数据和7377条历史封存验收未运行；
- 无模型或核张量加载、无训练、无实际H/U训练数值读取；
- 没有新的F1、CE、Brier或混淆矩阵。

首轮静态测试发现的路径拼写检查问题、之前Full-RR1/FR1/C1全部停止均保留，后续通过不倒改旧结果。

## 2 执行范围与不变设置

本次使用原Pytorch312及原依赖，没有安装/升级软件，不改DLL/PATH、模型、损失、训练质量、数据权限或任何科学数值门。

只运行标准库控制代码、合成JSON文件及固定的Windows元数据探针。ctypes仅用于原已交接探针的元数据接口，不导入NumPy/pandas/Arrow/Torch，不使用CUDA或读取训练张量。因此本次不产生GPU训练负载。

新增代码：

- 第一轮：`eval/trc1_startup_chain_repair/`；
- 修订后：`eval/trc1_startup_chain_repair_v2/`；
- 第一轮产物：`outputs/task-risk-consistency-control-20261022/startup-chain-repair-01/`；
- 修订后产物：`outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/`。

原所有目录只读。两次合成尝试继承同一6473秒账本、同一单调时钟、同一局部1200秒保护，没有重新计时或另开科学候选。

## 3 完整静态检查发现并修复的接口

| 问题 | 旧实现 | 本次修复与验证 |
| --- | --- | --- |
| 返回字段错配 | 调用端只读passed，探针只有required_capabilities_passed | 单一normalize_probe_result适配器；成功/失败都映射，冲突/缺失/错误类型拒绝 |
| 输出目录未创建 | 探针要求out已存在，调用方却未建 | 父进程显式创建空work目录，适配器/子入口再次检查；非空拒绝且不覆盖 |
| 阶段时钟错误 | 120秒从注册/编写开始，入口尚未运行就过期 | 准备计入总预算，Stage时钟仅从实际阶段调用开始 |
| 子进程没有有效guard | 传入lambda:None | 探针传入真实5秒Stage.guard；父进程另有7秒截止 |
| 旧预算硬编码 | 多套入口使用历史5123/5930秒及旧perf锚点 | 所有新执行从注册参数继承6473秒；父子使用同一基准，不导入旧runtime |
| 收尾成功与修复成功混淆 | 独立读回成功可被误当成修复成功 | startup_chain_smoke_passed、artifact_integrity_passed、production_path_authorization_passed、scientific_full_coverage_passed分开 |
| 交接仅填布尔值 | all_editors_handed_off=True未绑定实际交接 | 逐模块SHA及停止编辑声明、集合核对、AST、快照前后双读、内存字节执行 |

新入口不依靠`len(results)`或单一退出0宣告全局成功。父进程分别核对原始退出码、结果结构、身份、预算、日志最终性及读回状态。

## 4 第一轮静态失败与受控修订

### 4.1 捕获的问题

第一轮在静态输出路径反例中停止：

`ContractError: Owned path rejection missing`

原因是先调用Windows的abspath再检查尾部点号/空格；规范化可能先改变原始拼写，使某个应拒绝的反例没有被拒绝。

这次错误在启动任何合成子进程或原路径探针之前被发现。首轮`stop.json`、`smoke-completion.json`和冻结源码保持原样，并生成独立attempt-seal。

### 4.2 修订方式

在v2中先检查原始路径组件，再作绝对化和所有者边界检查。不吞异常、不允许越界，也不改变真实历史数据授权。

第一轮源码未改。v2在独立代码/输出目录重新交接冻结；修改限于这个检查顺序和新目录接线，两次尝试继续使用原始活动起点。

这是一项用户已授权的启动接口修复，不是更换模型/损失或重启完整实验。

## 5 源码交接及冻结结果

修订后冻结闭包共8模块：

`contracts、boot、probe_adapter、workflow、prepare、synthetic_child、readback、legacy_probe`。

其中legacy_probe是原C1已交接的path_probe.py字节，预期SHA：

`cfbef09b3a5fbaacc0881e523ed4a4abdaace9d8952287dbf0e1f678d61ea6ea`。

本次没有改它的算法，而是修复调用契约、目录和guard。

合成child与readback由独立编辑者交付最终SHA和不再写入声明；其余模块由主协调者交接。冻结入口逐项校验：

1. 实际模块集合与回执集合完全一致；
2. 每项SHA与回执相同；
3. AST语法通过；
4. 缺失回执、过期SHA的内存负例均拒绝；
5. 创建只写一次快照前后，磁盘源码未变；
6. 父执行、子执行和最终独立读回使用同一认证内存闭包；
7. 合成流程结束时8项源码仍与快照一致。

原Full-RR1的21份登记源码另行核对，均未变化。原metadata冻后差异也未覆盖；本次不导入该元数据scanner。

## 6 最小合成流程及详细结果

### 6.1 静态合同和目录

| 测试 | 结果 |
| --- | --- |
| 仅含required_capabilities_passed=true/false的旧结果 | 正确产生同值passed |
| 冲突passed、缺字段、非布尔字段 | 全部拒绝 |
| 已累计410秒准备、阶段刚启动 | 总计费410秒，阶段耗时0，允许执行 |
| 同一阶段再经过121秒，限额120秒 | 正确触发阶段截止 |
| 多级输出父目录不存在 | 显式创建成功 |
| 输出目录已有文件 | 拒绝复用，原文件保留 |
| 父目录跳转、ADS、尾点歧义 | 拒绝 |
| 编辑回执缺失/过期 | 冻结前拒绝 |

410秒和121秒是注入的合成时钟，不是新的真实计费。实际准备时间仍由原单调时钟完整计入。

### 6.2 真实子进程生命周期

| 子流程 | 原始退出/状态 | 预期处理 |
| --- | --- | --- |
| success | 0 | 结果结构有效，passed=true |
| capability_failure | 2 | 结构有效、passed=false，作为预期能力失败保留 |
| fatal | 7 | os._exit(7)，无完整结果，原stdout/stderr关闭保留 |
| sleep | 超时，父终止后原始退出1 | 超时标记true，仅终止自己拥有的合成进程 |
| bad_schema | 0但缺passed | 父拒绝结构；不因退出0误报成功 |

所有子流程均使用父预建目录，父直接持有stdout/stderr，观察退出并关闭日志后才形成结果记录。退出1是实际Windows终止记录，未改写成2。

这组测试没有启动原科学worker、导入CUDA后端或读取实际流量特征。

### 6.3 原路径探针终于执行

本次原探针在预建空目录内创建40字节合成文件，执行固定元数据检查：

| 项目 | 结果 |
| --- | --- |
| 合成文件普通读取 | 通过 |
| strict resolve单次观察 | 仍返回WinError 5 |
| 必要组件记录 | 13项 |
| 元数据句柄/身份检查 | 13/13通过 |
| 关闭句柄 | 13个 |
| 活动guard | 有效5秒阶段guard |
| 实际探针阶段耗时 | 约0.0151秒 |
| 适配后passed及required_capabilities_passed | 同为true |
| 父观察原始退出 | 0 |

固定元数据句柄策略为desired_access=0、share_mode=1、OPEN_EXISTING、BACKUP_SEMANTICS与OPEN_REPARSE_POINT，无重试。检查拒绝reparse、比较lstat与句柄身份并保证句柄最终关闭。

这说明：**当前环境中的strict路径解析失败，不等于同一文件不能读取或不能取得所需元数据身份。** 此次没有用strict=False把失败当成功，也没有修改ACL、提权或更换依赖。

但这仍只是固定probe的能力验证。生产读回所需的完整组件持有句柄、越界/链接反例及竞争防护没有因此自动验收；不能把新fixture读回直接用于历史模型/核权限。

### 6.4 最小读回

| 测试 | 结果 |
| --- | --- |
| 已知合成JSON及精确seal SHA | 通过，1文件、43字节 |
| 同一次稳定读取字节解析JSON | 通过 |
| 错误预期seal SHA | 拒绝，未核验载荷 |
| seal内错误文件SHA | 拒绝 |
| 最终独立进程读回 | 首次因ctime跨API比较失败；保留该失败，修订后44项通过，见第11节 |

新readback仅接受当前拥有的合成产物及一个明确报告路径，不承认目录前缀为历史数据授权。它检查组件属性、lstat/fstat身份、读前读后签名及SHA，不声明是操作系统安全沙箱。

上述正例只有合成JSON，没有执行历史MD/LOG/JSONL的完整类型测试，也没有扫描1550端点或7377条旧封存清单。

## 7 时间与预算

继承6473秒。完整上限46800秒、保守预计门37440秒保持不变。本次沿用1200秒局部保护，最后300秒只用于收尾；未新增120秒“入口启动前”硬截止。

| 时点 | 局部累计秒 |
| --- | ---: |
| 第一轮源码交接完成 | 约459.390 |
| 第一轮静态反例停止 | 约460.104 |
| v2新交接完成 | 约566.440 |
| v2静态测试通过 | 约567.188 |
| v2全部最小流程通过 | 约569.022 |

v2测试主体从静态通过到全部完成约1.835秒，准备、检查和受控修订仍全部计费。没有用测试很快来删除准备成本。

两次尝试同一个perf锚点300815.3900132并计入10秒前置准备；attempt2没有重置计时或继承额。最终账本包含报告及独立收尾费用，见[最新预算](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1/budget-accounting.json)。

最终累计、剩余额度应以该文件为准，不能继续从6473秒或569秒较早检查点启动下一阶段。

## 8 已解决与未解决

已经有执行证据支持：

- 旧返回字段能够正确适配，不会把成功结果当失败；
- 父/子目录前置条件明确；
- 准备计费与阶段执行计时不再混淆；
- 子进程收到实际guard，父有独立截止；
- 退出0、2、7、超时和结构错误被区别处理；
- 源码交接与冻结可被检查；
- 正向读回成功，错误SHA不会被吞掉；
- 原路径元数据能力可以在当前环境通过。

尚未完成：

- 将能力证据接入完整的历史生产路径认证适配器；
- R2历史控制类型及全部路径/链接负例；
- R3的1550候选、62单元、7选择元数据；
- R4的7377条历史清单以及48外部工程载荷待验；
- 全部1550端点的后续CUDA原风险重放；
- 原完整实验余下514单元、65作用域选择、全C模型、query/H预测和评分。

因此，本报告的“通过”只指最小启动链路。完成状态分别保存：

```text
startup_chain_smoke_passed = true
artifact_integrity_passed = 最终独立读回结果
production_path_authorization_passed = false
scientific_full_coverage_passed = false
full_restart = false
```

## 9 恢复建议

不再继续重写启动框架或重复这组探针。下一步应复用已冻结且通过的契约、Stage时钟、目录准备和父退出逻辑，集中补齐生产认证与历史验收：

1. 用本次13项元数据能力证据实现并验收原定的历史精确路径/句柄认证；不把fixture Reader当作其替代。
2. 接入已保存的R0/R1兼容证据，补R2—R6；新入口的返回结构与计时继续使用本次统一合同。
3. 对元数据scanner等接口做启动前静态schema核对，再执行1550/62/7，避免运行后再发现字段错配。
4. 将48外部工程载荷、1550数值重放和partial注册接线分别记账，更新完整轮预计。
5. 只有权限、来源、数值复用和预算均合格，且用户授权后，才恢复原完整实验。

旧停止全部保留；不降低科学数值门，不改训练权限，不宣称此次合成成功带来了任何业务分类收益。

## 10 文件入口

- [第一轮失败及保全](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-01/attempt-seal.json)
- [v2注册](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/registration.json)
- [源码交接](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/handoff.json)
- [冻结快照](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/source-snapshot.json)
- [静态合同测试](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/static-contract-tests.json)
- [合成流程汇总](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/smoke-completion.json)
- [实际路径探针结果](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/cases/legacy_probe/work/result.json)
- [探针父进程记录](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/cases/legacy_probe/parent-result.json)
- [读回正负测试](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-tests.json)
- [科学源码保全](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/source-preservation.json)
- [最终预算](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1/budget-accounting.json)
- [最终结项](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/completion.json)

报告、预算及最终结项由同一已冻结的收尾流程绑定，写入后不再修改。


## 11 最终读回CR1修订与结项

### 11.1 捕获的真实接口不一致

第一次最终独立读回以2退出，原错误为File identity changed before read，发生在新生成的seal.json，尚未核验其44项清单。

只读诊断显示：

| 字段 | lstat | fstat |
| --- | ---: | ---: |
| dev | 16367014764590867127 | 相同 |
| ino | 281474979413897 | 相同 |
| size | 4798 | 相同 |
| mtime_ns | 1792678412344668200 | 相同 |
| ctime_ns | 1792678412343163400 | 1792678412344668200 |

两次路径lstat之间、两次句柄fstat之间分别稳定。先前将所有五项在两种API之间直接比较，会因ctime表示差异误报；没有观察到文件号、大小、mtime或SHA变化。

### 11.2 修订没有取消身份检查

原readback及失败输出不改，另存标准库模块：

`eval/trc1_startup_chain_repair_readback_cr1/readback.py`

源码SHA：

`86a5a4400e45195a0b37fb3aff74fe6c25130c38912208ca5e9d1478236832be`

修订仅调整比较合同：

- 路径lstat前/后仍比较全部五项；
- 句柄fstat前/后仍比较全部五项；
- 路径与句柄之间比较dev、ino、size、mtime四个可比字段；
- 精确seal SHA和每个文件SHA继续必须一致；
- 路径作用域、reparse拒绝、JSON同字节解析和无数值载荷加载保持不变。

这是控制层跨API字段一致性修复，不修改任何模型梯度/目标验收门，也不是放宽SHA要求。

### 11.3 执行验证

在同一原始6473秒起点和1200秒局部额度内：

- 原封存44项用修订读取器全部通过；
- 注入错误文件号仍被拒绝；
- 错误载荷SHA仍被拒绝；
- 新源码交接冻结后，独立进程重读原封存44项通过，原始退出0；
- 最终合并封存、最新累计预算与最新状态由下列文件独立绑定。

第一次失败的independent-readback及旧completion不覆盖。新的成功只能证明新合成产物封存完整，不能改判FR1历史生产认证或科学覆盖。

最新入口：

- [CR1单元验证](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1/unit-validation.json)
- [独立原封存读回](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1/independent-verification.json)
- [最新累计预算](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1/budget-accounting.json)
- [最终状态](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1/completion.json)
- [最终独立聚合读回](../../outputs/task-risk-consistency-control-20261022/startup-chain-repair-02/readback-cr1/aggregate-verification.json)

最终通过口径仍是：startup_chain_smoke_passed=true、artifact_integrity_passed=true、production_path_authorization_passed=false、scientific_full_coverage_passed=false、full_restart=false。

