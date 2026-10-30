# TRC1 full-C核元数据认证接口有限修复续跑报告

日期：2026-10-22。执行范围为R1—R5元数据修复续跑及继承核验；未恢复P0—P2或完整实验。

## 1 结项状态

子进程元数据检查全部通过；最终资格及精确累计预算以独立监督器verification和budget-accounting为准。

| 项目 | 结果 |
| --- | --- |
| 固定full-C元数据数 | 144 |
| R4逐项一致 | True |
| 合成marker测试数 | 28 |
| 隔离能力逻辑测试数 | 12 |
| 实际核张量加载 | 0 |
| 训练／生成／query或H评价 | 0 |
| 现场白名单补录 | 0 |
| full-C pool.json打开／散列 | 0 / 0 |

## 2 原因与修订

ER2已通过runtime及首份META，但full-C读取接口强制要求未登记的pool.json；原核生产代码只将*.pt纳入complete.files。新接口认证complete.json，取task_id、kind、input_sha256、scope及精确pool.pt预期SHA，不以当前旁车补授权。

inventory仅改变来源字段，full-C旁车字段为null，不把完成标记SHA冒充sidecar SHA。六个科学／数值模块保持逐字节相同；inventory数值检查、LOCO条件及720核循环在限定来源字段归一化后AST一致。

保留167维、六类、t=4、small质量、M8、原LR目标／正则、NR2及所有原数值门。有限验证没有调用训练操作。ER3的initialize未运行；生产runtime和核反序列化仍待独立P0恢复验收。

## 3 认证来源与范围

认证根是已接受的ER2本地修复快照，seal固定SHA写入本次登记。先认证ER2 access-events和合同，再沿原CMA1合同→资产索引、已封存历史supplement-02，以及CR1封存→preservation→SCI final_report追溯预期SHA。这不是外部不可变公证，不升级历史证据等级或填补旧审计缺口。

| marker预期SHA来源 | 数量 |
| --- | --- |
| CR1-sealed-SCI-access-index | 96 |
| already-sealed-historical-supplement-02 | 24 |
| original-CMA1-asset-index | 24 |

144项为12源内加60正式作用域乘P/G。R1用独立字段核对形成答案表；R4才调用新标准库解析核心，并重新认证相同marker字节。marker与pool.pt预期SHA均与原合并索引交叉核对，没有读取pool.pt字节。

## 4 执行步骤与检查

| 阶段 | 内容 |
| --- | --- |
| 继承核验 | 固定旧停止、740秒账本及原局部已计48秒，不重置120秒 |
| R1 | 独立认证144份完成标记和精确payload条目 |
| R2 | 封存六模块一致性及inventory来源字段受限差异 |
| R3 | 合成正负测试和原能力守卫AST隔离回放 |
| R4 | 重放144份实际认证JSON，对照独立R1答案 |
| R5 | 版本／代码／旧停止复核、报告、日志及封存 |

| 合成marker案例 | 预期 | 通过 |
| --- | --- | --- |
| valid-P-no-sidecar | accept | True |
| valid-G-no-sidecar | accept | True |
| authenticated-parent-payload-inheritance | accept | True |
| unregistered-marker | reject | True |
| missing-parent-anchor | reject | True |
| marker-byte-SHA-mismatch | reject | True |
| not-passed | reject | True |
| passed-not-boolean | reject | True |
| wrong-task | reject | True |
| wrong-kind | reject | True |
| missing-input | reject | True |
| bad-input-SHA | reject | True |
| missing-scope | reject | True |
| foreign-content | reject | True |
| missing-files | reject | True |
| missing-exact-payload | reject | True |
| bad-payload-digest | reject | True |
| payload-index-conflict | reject | True |
| wrong-marker-name | reject | True |
| wrong-payload-name | reject | True |
| foreign-role-path | reject | True |
| foreign-K-path | reject | True |
| path-traversal | reject | True |
| absolute-path | reject | True |
| backslash-path | reject | True |
| unsorted-content-expectation | reject | True |
| nonfinite-JSON | reject | True |
| invalid-JSON | reject | True |

| 隔离能力案例 | 预期 | 通过 |
| --- | --- | --- |
| P0-full | accept | True |
| P0-fold | accept | True |
| P1-fold | accept | True |
| P1-full | reject | True |
| P1-cross-fold | reject | True |
| P1-cross-K | reject | True |
| P1-cross-role | reject | True |
| P1-released | reject | True |
| foreign-role | reject | True |
| modified-role | reject | True |
| unregistered-K | reject | True |
| wrong-phase | reject | True |

能力测试只编译固定AST节点和前置守卫，不执行common顶层，不是生产runtime实测。源码SHA和提取节点清单保存在测试产物中。

## 5 权限与完整性

执行进程只使用标准库，并禁止导入Torch、NumPy、pandas、Arrow等计算库。文件审计拒绝核张量、Parquet、PCAP、Datasets和pool.json打开，另有H/U/query名称拒绝。API及审计hook记录不是操作系统级完整沙箱证明。

依赖版本及安装元数据前后复核；没有安装、升级、环境激活或PATH修改。旧停止前后SHA相同，旧代码和审计缺口保留。保全检查只读取旧JSON／代码／日志，不读取旧Parquet或核张量。

## 6 预算与恢复边界

| 预算字段 | 值 |
| --- | --- |
| 原累计秒 | 740 |
| 前置10秒及最终读回10秒保守预留合计 | 20 |
| 本次续跑剩余局部上限秒 | 72 |
| 含保守预留的计算停止点秒 | 52 |
| 原局部已计秒 | 48 |
| 原局部总上限秒 | 120 |
| 收尾预留秒 | 20 |
| 报告时累计快照秒 | 769.019448 |
| 原累计上限秒 | 1800 |
| 完整实验已授权 | False |

前置核对10秒及最终读回10秒为保守预留，不是重构的精确活动时间。监督器将其与启动后的实测时间相加，计入剩余72秒、原局部120秒及累计1800秒，不双计父子进程。最终向上取整和尾部预留见supervision/budget-accounting.json；原账本不改写。

元数据接口资格不等于P0的720核及LOCO检查通过，更不等于P1的256次LR或P2预算验收通过。目前没有LR计时，不能给出完整轮可靠预计。下一步须另行确认P0—P2恢复合同、实际剩余预算和复用边界；本次不自动续跑。

## 7 产物

运行目录：outputs/task-risk-consistency-control-20261022/engineering-repair-03-c1/。

recovery-contract.json、R0-preservation.json、full-C-metadata-coverage.json、R1-independent-reference.json、R3-tests.json、R4-replay.json、R5-integrity.json、read-boundaries.jsonl、completion.json、seal.json及supervision中的原始退出与独立账本。
