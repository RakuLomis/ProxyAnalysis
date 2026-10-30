# TRC1 ER2 启动入口恢复与来源保护停止报告

日期：2026-10-22。范围：只调整pandas和Arrow先于Torch的导入顺序，核验runtime及首份合法META，通过后推进原P0—P2；完整实验不在本次授权内。

## 1 结项结果

**入口加载与首份合法META读取通过，原生导入异常本次没有复现；P0随后因full-C核sidecar未登记而按原来源门停止。**这不是新的模型或业务负结果，也不是P0—P2验收通过。

| 阶段 | 实际完成 | 状态 |
| --- | --- | --- |
| 独立监督器退出码7自测 | 两路日志、原始退出码与独立收尾记录 | 通过 |
| 原生导入 | NumPy、pandas、dataset、parquet、Torch依次完成 | 通过 |
| 原runtime | 原冻结适配器和充分LR后端加载 | 通过 |
| 首份合法META | 原SHA、4列、144访问及四次重复等检查 | 通过 |
| P0元数据与全局内容划分 | 72作用域、288折资源、480访问、30内容、23,566条入口连接父关系 | 通过该子项 |
| P0冻结核检查 | 首个作用域的4折P/G共8个核已加载并校验；随后首个full-C核sidecar登记门失败 | 未完成720核全量检查 |
| P1 | 0次拟合、0份完成receipt | 未进入 |
| P2工程重放与完整预算 | 没有冻结分类器可供重放 | 未进入 |
| 完整业务实验 | 0次新H预测，无新业务分数 | 未启动 |

工作进程主动以原始退出码2结束，stderr为空，没有超时或监督器强制终止。异常由Python权限检查抛出并保存在stdout和停止记录中，区别于此前0xC0000005原生崩溃。工作进程收尾错误数为0，独立监督器记录的文件句柄收尾错误也为空。

## 2 代码与数值设置

新入口是`eval/task_risk_consistency_control_er2/run_pilot.py`，运行根目录为`outputs/task-risk-consistency-control-20261022/engineering-repair-02/`。相对ER1，改动限于：Arrow先加载的入口顺序、独立命名空间、630秒累计账本继承、入口边界日志和runtime／首份META前置检查。原CUBLAS、OMP/MKL政策保持不变，没有切换conda、修改PATH/DLL或增删依赖。

七个科学／数值／监测模块与原封存逐字节相同：`fold_materials.py`、`frozen.py`、`student.py`、`objectives.py`、`engineering.py`、`inventory.py`和`cuda_probe.py`。新运行前封存的11个代码文件在结束后再次核验。

Pytorch312解释器为`D:/Tools/Anaconda/envs/Pytorch312/python.exe`。沿用Python3.12.8、NumPy2.0.1、pandas2.2.3、pyarrow24.0.0、Torch2.5.1、psutil5.9.0；runtime报告CUDA12.4。

模型仍为167维、六类CUDA float64 LR，固定t=4，目标为加权CE加0.0025倍权重平方范数，bias不惩罚。原1024次LBFGS加最多32次Newton、max_iter=4000、max_eval=20000及以下门均未改变：

- 原坐标最大梯度不超过1e-5。
- 目标与梯度独立重放误差不超过1e-10。
- 四折汇总归一化选择分数独立复算差不超过1e-5。
- 原CUDA冻结前向重放门不变。

这些数值政策本次只完成加载与来源检查，没有实际LR拟合或数值验收结果。

## 3 入口与首份META证据

入口日志为10条有效JSONL记录，每个模块各有开始和完成边界。

| 模块 | 开始累计秒 | 完成累计秒 |
| --- | --- | --- |
| NumPy | 630.2946 | 630.9054 |
| pandas | 630.9065 | 633.1716 |
| pyarrow.dataset | 633.1726 | 633.2548 |
| pyarrow.parquet | 633.2557 | 633.2732 |
| Torch | 633.2741 | 640.8824 |

原runtime完成初始化，加载原冻结函数及NR2后端。13项负权限测试通过，没有测试性payload读取或拟合。

第一份META来自固定源内作用域`source/f0/shadowsocks/G0/i0/vless`的`source-post.parquet`。通过原能力接口核验SHA后，仅投影读取：

```text
visit_token, protocol, content_id, label_id
```

实际144行，父访问唯一，源协议及训练内容集合与冻结合同一致，每个协议—内容—标签组恰有4次重复。消费列指纹为`d06adf1fa4add6a14f2df6cc6596b324d2a59c0d85f726a6a581157f488494fb`。

该任务的`role_target`为SS，而query实际部署为VLESS；这里没有读取query或进行query业务评价。验证首份META后才进入P0台账。随后72作用域四种包的288次META投影全部完成，加上上述预检重读，共289次META投影；没有读取这些包的数值特征列。

## 4 新停止原因

失败路径为：

```text
outputs/context-conditional-channel-20261019/run-01/kernels/
source/f0/shadowsocks/G0/i0/vless/P/pool.json
```

`inventory._pool_record(..., fold=None)`调用`common.pool`检查full-C核。该接口先读取已登记的`complete.json`，再要求`pool.json`也存在于受信任资产SHA表。后一要求不满足，因此在加载这一full-C `pool.pt`之前停止。

已有来源清单登记了该full-C的`complete.json`和`pool.pt`。历史核生成接口的完成清单只纳入`*.pt`，没有为`pool.json`提供同样的历史SHA登记。因而本次揭示的是**读取接口对sidecar登记的假设，与已有可信清单覆盖范围不一致**；不是已经发现pool张量SHA错误，也不能仅凭sidecar当前内容一致就补称其历史SHA已认证。

停止后的只读元数据复核发现，sidecar记录的kind、input_sha256和pool.pt SHA与受信任complete相应字段一致。该观察单独保存在外部结项证据中，不写回工作进程读取日志，也不将sidecar提升为授权资产。本次没有修改索引、放宽来源门或重新读取核张量。

这与既往156个衍生文件历史SHA缺口不是同一个具体问题；原缺口仍保留，不通过本次说明回填。

## 5 权限与封存

| 项目 | 本次实际 |
| --- | --- |
| LR拟合开始／合格端点 | 0／0 |
| 生成训练视图 | 0 |
| 源内query读取 | 0 |
| 实际H-pre、H-post或H标签读取 | 0 |
| 目标U训练数值读取 | 0 |
| native PCAP读取 | 0 |
| 新模型选择或H评分 | 0 |
| 依赖安装或升级 | 0 |

P0允许的冻结核张量有8次加载，不应把“未读数值特征列”误写成“没有读任何数值张量”。本次模型未训练。

旧run-01、ER1、原生隔离验证的代码、封存日志和停止记录保持只读。新工作进程保存了access-events、部分counts、停止记录、报告及19项产物封存；监督器在工作进程退出后另外封存stdout、stderr、执行边界和入口导入日志。自动报告中的`passed=false`和`report_hash_is_finally_sealed=false`保持原样；外部结项仅追加读回核验和报告SHA，不将原停止状态改为通过。

## 6 活动预算

| 项目 | 秒 |
| --- | --- |
| 继承原累计保守计入 | 630 |
| 本次监督器实际包络 | 51.167227 |
| 监督器原始累计快照 | 681.167227 |
| 外部结项核验另保守预留 | 10 |
| 最终追加账本累计向上取整 | **692** |
| 累计上限 | 1800 |
| 剩余 | **1108，即18分28秒** |

监督器与子进程共用父时钟，没有将两者重复相加。原始监督器账本不改写，外部追加账本独立保存。本次没有触发1740秒计算停止点或1800秒累计上限。

本次没有任何LR计时，不能据51秒来源核验外推14,720次完整方法拟合，也不能给出有效的完整轮B／0.8B建议。完整实验继续待确认。

## 7 下一步需要独立确认的修复范围

当前授权只允许修改启动导入顺序，不能继续自动修改资产登记。建议下一步限定为**full-C核元数据授权接口修复计划**：

1. 只读核对full-C `complete.json`的既有受信任SHA、其pool.pt条目和必要身份字段，列出sidecar登记缺失的实际范围。
2. 优先评估直接从受信任complete派生所需元数据，维持原pool.pt SHA、作用域及身份验收；若依赖sidecar，则必须有独立来源证明，不能现场计算其SHA后直接加入白名单。
3. 仍保持七个科学模块、原依赖、数据权限、数值门和累计预算；原ER2停止与部分证据不覆盖。
4. 独立新版本核验后才讨论P0—P2续跑，不在这次停止后自行重启。

## 8 产物入口

- [自动生成的P0—P2工程报告](TRC1-ER2-engineering-budget-report-20261022.md)。其中未运行项保持空缺，不补零。
- [ER2恢复合同](../../plan/TRC1-ER2-Arrow-first-entry-recovery-contract-20261022.md)。
- 新运行：`outputs/task-risk-consistency-control-20261022/engineering-repair-02/`。
- runtime与首份META：`P0/entry-runtime-ready.json`、`P0/first-legal-META-read.json`。
- 已完成元数据检查：`P0/metadata-role-checks.json`、`P0/fold-resources.parquet`、`P0/parent-exclusions.parquet`。
- 原停止及权限记录：`stops/ER2-stop.json`、`completion.json`、`audits/access-events.json`。
- 原始过程：`supervision/entry-import-boundaries.jsonl`、`child.stdout.log`、`child.stderr.log`、`finalization.json`、`budget-accounting.json`。
- 外部读回及追加账本：`external-closeout-01/`，不覆盖原工作进程或监督器记录。
