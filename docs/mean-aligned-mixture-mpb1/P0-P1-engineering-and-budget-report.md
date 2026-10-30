# MPB1 P0—P1：工程、权限、CUDA与预算验收

**工程先导通过，等待完整轮预算确认。**

本报告没有新的query业务评分。当前仅使用合法训练材料和已封存旧结果；实际H、query-pre、目标U训练数值与真实query-post均未读取。

## 1. 固定设计与实际完成范围

MPB1固定薄C／完整S-C × RR／MIX-P／MIX-G的2×3风险，加原StrongPost，共7臂。beta=0.5，167维，原CC1生成器、M8、尺度、CORAL和Post-delta不变。
主候选F-P；T-RR/T-P/S对应原RR/SPB1 MIX-P/StrongPost。T-G、F-RR、F-P、F-G为本轮四个新风险。
固定先导为f0、inner_index=0、四角色×三mask，共12/12任务、48/48个新方法模型、36/36个原端点风险重放；本会话实际新拟合48次。

| 方法 | C行数 | U行数 | 总行数 | 本轮方式 |
| --- | ---: | ---: | ---: | --- |
| T-RR | 48 | 48 | 96 | 原RR复用 |
| T-P | 48 | 432 | 480 | 原SPB1 MIX-P复用 |
| T-G | 48 | 432 | 480 | 新LR |
| F-RR | 240 | 48 | 288 | 新LR |
| F-P | 240 | 432 | 672 | 主候选、新LR |
| F-G | 240 | 432 | 672 | 新LR |
| S | 240 | 96 | 336 | 原StrongPost复用 |

## 2. 精确质量与资源解释

| 槽 | 行数 | 每行质量 | 总质量 |
| --- | ---: | ---: | ---: |
| Thin目标C | 48 | 1/72 | 2/3 |
| Full源原post C | 96 | 1/576 | 1/6 |
| Full源CORAL C | 96 | 1/576 | 1/6 |
| Full目标C | 48 | 1/144 | 1/3 |
| 纯RR-U | 48 | 1/144 | 1/3 |
| MIX RR-U | 48 | 1/288 | 1/6 |
| MIX P/G-U | 384 | 1/2304 | 1/6 |

Full-C是原S C行与质量的直接子集，不在Thin-C质量上追加源C；原C总质量2/3、六类各1/6。Full-C会改变C类别中心，不伪称仅扩大覆盖且中心不变。
CORAL96行是同96次源C访问的变换视图，240个C计算行来自144次真实访问。RR-U含Post-delta，不能替换为S的plain CORAL或把F-RR别名S。
损失直接sum(mass×CE)，不再除行数、父数或类别数。U同列在两C政策间、C同政策在三U列间x/y/mass逐字节相同。

## 3. 权限与来源

通过SPB1完成回执认证旧资源合同、训练bundle、参数/sidecar直接成员SHA。新ClosedTrainingReader只公开load_bundle/load_reference，不保存query描述符，不开放NATIVE/源访问桥/任意旧Reader转发。
原SPB1 MIX-P sidecar无内部参数SHA字段；本轮按其已认证父全局模型回执的直接参数及sidecar SHA、原风险指纹/上下文和数值资格认证。内部SHA存在却错误时始终拒绝，不补白名单。
T-P复用必须按原SPB1上下文对x/y/mass/mu/scale重建指纹；T-RR/S重建原STV1风险指纹，再分别独立验收原目标和梯度。
实际H、query-post、query-pre、目标U训练数值、新原始表及身份桥读取均为0；没有新生成器或M8拟合。

## 4. 数值、CUDA与合成验收

六类167维LR，CE＋0.0025||W||²，bias不惩罚；t=4，原零初始化/可逆预条件与1024 LBFGS＋最多32 Newton；4000迭代/20000函数评价，原坐标梯度≤1e−5、独立目标/梯度误差<1e−10。
Pytorch312、pandas/Arrow先于Torch、依赖版本不变；严格确定性CUDA float64、4 streams。288与672只是新的合法风险行数，不改变数学目标或数值门。

当前新模型最大原梯度9.97123772e-06；旧模型9.87921242e-06。独立目标最大误差1.11022302e-16，梯度误差8.89045781e-18。
新模型最多LBFGS 87次、函数评价93次、Newton 0次；完成回执及全部204个不同成员的实际SHA核验通过。

合成验收包括三种mask材料、S拆分重组、完整C质量、相同C/U槽位、672行原风险和AD/差分、历史MIX-P sidecar类型、840模型/20160预测全局门、提前读post/标签拒绝，以及封存后stdout通知与只读恢复。
验收只排除实现/数值错误，不以训练CE、局部MSE、trace或某组业务分数放行完整实验。

## 5. 逐任务实际计时

| 任务 | 材料准备秒 | 三旧风险重放秒 | 四新LR并发秒 | 总秒 |
| --- | ---: | ---: | ---: | ---: |
| source/f0/shadowsocks/G0/i0/vless | 0.143 | 0.111 | 5.422 | 5.675 |
| source/f0/shadowsocks/G1/i0/vless | 0.152 | 0.119 | 3.161 | 3.432 |
| source/f0/shadowsocks/G2/i0/vless | 0.149 | 0.136 | 2.806 | 3.091 |
| source/f0/vless/G0/i0/trojan | 0.141 | 0.117 | 2.576 | 2.833 |
| source/f0/vless/G1/i0/trojan | 0.148 | 0.120 | 2.265 | 2.533 |
| source/f0/vless/G2/i0/trojan | 0.148 | 0.184 | 2.677 | 3.010 |
| source/f0/trojan/G0/i0/vmess | 0.141 | 0.115 | 3.161 | 3.417 |
| source/f0/trojan/G1/i0/vmess | 0.145 | 0.121 | 1.940 | 2.207 |
| source/f0/trojan/G2/i0/vmess | 0.149 | 0.116 | 3.141 | 3.406 |
| source/f0/vmess/G0/i0/shadowsocks | 0.149 | 0.122 | 2.441 | 2.713 |
| source/f0/vmess/G1/i0/shadowsocks | 0.152 | 0.118 | 3.208 | 3.478 |
| source/f0/vmess/G2/i0/shadowsocks | 0.206 | 0.137 | 2.499 | 2.842 |

## 6. 阶段与显卡观测

| 阶段 | 秒 |
| --- | ---: |
| runtime_native_imports | 5.377 |
| P0_ancestry_contract_and_closed_capabilities | 1.956 |
| P1_synthetic_materials_permissions_numeric_lifecycle | 2.698 |
| P1_legal_training_task | 5.774 |
| P1_legal_training_task | 3.532 |
| P1_legal_training_task | 3.189 |
| P1_legal_training_task | 2.927 |
| P1_legal_training_task | 2.630 |
| P1_legal_training_task | 3.105 |
| P1_legal_training_task | 3.519 |
| P1_legal_training_task | 2.306 |
| P1_legal_training_task | 3.505 |
| P1_legal_training_task | 2.816 |
| P1_legal_training_task | 3.575 |
| P1_legal_training_task | 2.941 |
| P1_independent_seal_and_readonly_reuse | 7.640 |

已计累计活动1029.701秒（17.16分钟）；1800秒先导硬上限，包含实现、合成、启动、修复及收尾。
GPU有效采样27次，平均利用率31.81%，峰值57.00%；设备显存峰值4445.0 MiB，Torch allocated 2583.3 MiB、reserved 2682.0 MiB。
利用率包含认证和IO时段；实际拟合、风险和前向均在CUDA，CPU用于文件/元数据。小型动态线搜索不通过无关负载填满GPU。

## 7. 完整轮预算建议

完整剩余108任务、432个新LR及324个旧端点。最慢先导任务5.675秒；其余任务按该值×108×1.25预留766.2秒。
另为完整合同、全局哈希、统一post推理、统计/报告与收尾预留900秒，保守预计累计2695.9秒（44.93分钟）。900秒为显式保守预留，不能称全部已实测。
建议完整轮累计硬上限2小时、保守预计门1.6小时，包含全部已发生先导活动；先确认后启动，不重新从零获得预算。
先导中的48个新科学端点与36个旧参照核验后复用，不重训。全轮840个方法×任务端点、20160条真实post预测；其中最多480个新模型和360个原参照。

## 8. 下一阶段与结论边界

新主候选F-P相对F-RR、S、F-G、T-P，及交互(F-P−F-RR)−(T-P−T-RR)构成五项家族。10000次共享18内容、业务分层bootstrap，seed2026102903，99%区间；完整六类CM后U-F1，四部署×三mask等权。
C实践主参照S：总体代价1个百分点、各部署2个百分点；同时报告相对F-RR/T-P代价。不要求每个内部任务通过，不只汇报有利子集。
当前没有新的业务收益结论。完整轮需先冻结恢复合同，全部840端点封存后才读query-post，20160预测封存后才读标签。原18个内容、288次不同query访问不因角色和M8增加而变多。
既有SPB1所有结果、停止与日志尾认证链保留。本轮不自动开放实际H或目标U训练材料，也不根据先导选择beta或新网络。
