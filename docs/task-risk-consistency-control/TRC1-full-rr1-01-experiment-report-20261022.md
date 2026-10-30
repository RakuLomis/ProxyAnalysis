# TRC1 完整轮实验报告：Full-RR1-01

日期：2026-10-22。性质：同批历史数据上的完整内部验证，不是外部盲测。

## 1 执行状态

状态：停止／未形成完整业务评价。
已完成折核单元 62/576、选择 7/72、最终作用域 0/72。
新增 LR 启动 1502，验收 1502。
全部旧停止及历史审计缺口保留；未运行角色不当成零点回退。

停止原因：

```json
{"message": "[WinError 5] 拒绝访问。: 'F:\\\\Program\\\\VSCode\\\\MyGit\\\\ProxyAnalysis\\\\outputs\\\\task-risk-consistency-control-20261022\\\\full-rr1-01\\\\cost-ledger.json.19716.24620.tmp' -> 'F:\\\\Program\\\\VSCode\\\\MyGit\\\\ProxyAnalysis\\\\outputs\\\\task-risk-consistency-control-20261022\\\\full-rr1-01\\\\cost-ledger.json'", "stage": "P3-folds", "traceback": "Traceback (most recent call last):\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\eval\\task_risk_consistency_control_full_rr1\\runner.py\", line 197, in main\n    c.guard(); value=training.run_fold(r,fold,K)\n                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\eval\\task_risk_consistency_control_full_rr1\\training.py\", line 124, in run_fold\n    t = time.perf_counter(); clouds, audits = _clouds(bundle, pool, key); _sync()\n                                              ^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\eval\\task_risk_consistency_control_full_rr1\\training.py\", line 41, in _clouds\n    value = frozen.make_visit(pool, groups[visit], 8, 'classification-train', key)\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\eval\\task_risk_consistency_control_full_rr1\\frozen.py\", line 151, in make_visit\n    return _cloud_api()['make_visit'](pool,g,M,purpose,key)\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\eval\\c_mean_task_alignment\\latent_cloud.py\", line 36, in make_visit\n    guard()\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\eval\\task_risk_consistency_control_full_rr1\\common.py\", line 136, in guard\n    if OUT.exists() and elapsed()-_LAST_LEDGER>5:ledger('heartbeat')\n                                                 ^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\eval\\task_risk_consistency_control_full_rr1\\common.py\", line 117, in ledger\n    write(OUT/'cost-ledger.json',dict(stage=stage,phase=_PHASE,activity_seconds=elapsed(),\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\eval\\task_risk_consistency_control_full_rr1\\common.py\", line 105, in write\n    os.replace(tmp,p)\nPermissionError: [WinError 5] 拒绝访问。: 'F:\\\\Program\\\\VSCode\\\\MyGit\\\\ProxyAnalysis\\\\outputs\\\\task-risk-consistency-control-20261022\\\\full-rr1-01\\\\cost-ledger.json.19716.24620.tmp' -> 'F:\\\\Program\\\\VSCode\\\\MyGit\\\\ProxyAnalysis\\\\outputs\\\\task-risk-consistency-control-20261022\\\\full-rr1-01\\\\cost-ledger.json'\n", "type": "PermissionError"}
```

## 2 研究问题与对照

固定 CC1 生成器和 25 点单坐标候选库，对照两种合法 C 内容外目标：
Mean 使用同折零点分类器投影下的生成—真实 C 均值位置误差；Risk 使用该候选充分拟合学生对真实 held-C 的加权六类 CE。
P 保留精确对应，G 采用匿名同内容目标；G 组内不可约常数仅报告，不进入 Mean 的归一化或选择。

| 臂 | 定义 |
| --- | --- |
| Z-P / Z-G | 新固定 t=4 的零点 small 参照 |
| M-P / M-G | 以四折 Mean 反馈选 δ |
| R-P / R-G | 以四折真实 post CE 风险选 δ |
| L-P / L-G | 冻结的旧 CC1 原候选；不回写结果 |
| S / Raw | 冻结强 post 与直接补入口 small 参照 |

## 3 数据、权限和划分

Extend 四 TCP 部署（SS、VLESS、Trojan、VMess），六业务、30 个全局内容、480 次不同访问。
五折、四部署、三遮蔽组形成60正式角色；f0/i0形成12源内描述任务。
每正式角色：三源288访问、合法目标C四业务64访问、目标U训练32访问两侧均禁止、实际H六业务24访问。
源内任务：两源144访问、C48访问、query24访问；12任务仅六个不同query内容和96次不同访问。
每作用域四个 C 内容折，held 内容从全部源部署及目标 C 全局排除；全部重复、两侧、内部连接随内容整体隔离。
只读合法训练包及认证核；实际H-pre、目标U训练数值和原始PCAP始终禁止。
全部可用候选先封存才读取 held-C；全部选择和全部模型先封存才预测query/H；全部预测共同封存才释放标签评分。

## 4 模型及数值配置

167维 Z167-POS；CUDA float64 六类逻辑回归；M8；β=0.1；固定 t=4。
训练质量 source-real=1/3、CORAL=0.3、generated=1/30、C-real=1/3，总量1、每类1/6；加权CE不再除行数。
目标 CE_w+0.0025‖W‖²，bias不惩罚；原LBFGS阶段1024次、最多32次Newton收尾，4000迭代/20000函数评价。
原坐标最大梯度≤1e−5；独立目标与梯度重放≤1e−10。
δ库：零点及12坐标各±0.125。先四折等内容汇总原反馈，再除自身零点max(F0,1e−12)，加‖δ‖²/12；tie=1e−4，小范数再小编号。
解码拒绝的非零点在Mean/Risk共同禁用；零点失败、任一必需LR未验收或身份冲突停止，不调门或换种子。
环境、模型、损失、权限与数值门均继承，不新增温度或模型搜索。

## 5 实施步骤与兼容复用

1. 认证 ER4-C1 工程、历史控制、补充索引、full-C complete.json 与当前源码。
2. 重建折材料，对最多192个工程主模型作指纹及原目标重放；64个工程独立重复不计主候选。
3. 完成72作用域×2核×4折×25点资格记录；Mean与Risk独立接口选择并全局封存。
4. 全C拟合六臂；56个旧t=4角色的112个零点仅在精确兼容时别名，4个旧t=1角色重新拟合8个零点。
5. 432新逻辑端点和240个旧参照逻辑引用封存，进行源内及完整H冻结post推理，统一封存后评分。
6. 父监督记录原始退出、日志、预算；独立进程读回新seal后才宣布结项。

## 6 候选选择

| kind | arm | candidate_id | roles |
| --- | --- | --- | --- |
| source | M-G | 1 | 1 |
| source | M-G | 2 | 2 |
| source | M-G | 7 | 1 |
| source | M-G | 9 | 2 |
| source | M-G | 12 | 1 |
| source | M-P | 2 | 1 |
| source | M-P | 5 | 1 |
| source | M-P | 7 | 1 |
| source | M-P | 9 | 2 |
| source | M-P | 10 | 1 |
| source | M-P | 11 | 1 |
| source | R-G | 2 | 3 |
| source | R-G | 5 | 2 |
| source | R-G | 8 | 1 |
| source | R-G | 11 | 1 |
| source | R-P | 5 | 3 |
| source | R-P | 8 | 1 |
| source | R-P | 11 | 2 |
| source | R-P | 12 | 1 |
| source | Z-G | 0 | 7 |
| source | Z-P | 0 | 7 |

## 10 成本、审计与文件

本报告生成时累计活动约1.370小时，已包含继承2906秒；最终以父监督和独立读回后的账本为准。
完整累计上限13小时，保守预计门10.4小时；源码、旧停止及来源指纹均保留。
静态CUDA Graph/8 streams验收只针对冻结前向，不宣称LR训练32并发；未为显存占用改求解器。
运行根：`outputs/task-risk-consistency-control-20261022/full-rr1-01`。恢复合同：`plan/TRC1-full-RR1-recovery-contract-20261022.md`。
访问日志是受控API记录，不等同操作系统级访问证明；历史缺失日志和156派生文件SHA缺口仍在。
