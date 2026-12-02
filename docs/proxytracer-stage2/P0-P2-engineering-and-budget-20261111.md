# ProxyTracer 第二阶段 P0—P2 工程报告

累计活动 22.65 分钟。固定 SS 第1轮留出的 URL30、域名5 两个角色完成 96 条内层候选管线和 24 个正式候选。每条管线使用两个1000步阶段。

阶段一40个已知标签角色和同一物理访问台账已认证。新增pre读取按当前内层或外层训练成员开放，post对照训练任务只接收post。模型选择只使用合法内层真实post CE，外层测试尚未评分。

执行政策为 1 模型、graph。接受条件包含实际1000步的参数和logits重放。

| 角色 | 臂 | 选择配方 | 内层 CE |
| --- | --- | --- | ---: |
| S1-URL-shadowsocks-1 | Post-SUP | C1 | 30.36420 |
| S1-URL-shadowsocks-1 | Post-PT | C1 | 11.97075 |
| S1-URL-shadowsocks-1 | ProxyTracer-P | C1 | 12.69748 |
| S1-URL-shadowsocks-1 | ProxyTracer-G | C1 | 11.88789 |
| S1-DOM-shadowsocks-1 | Post-SUP | C1 | 6.44797 |
| S1-DOM-shadowsocks-1 | Post-PT | C1 | 4.21093 |
| S1-DOM-shadowsocks-1 | ProxyTracer-P | C1 | 4.40679 |
| S1-DOM-shadowsocks-1 | ProxyTracer-G | C1 | 4.49649 |

| 臂 | 后训练初始 CE 均值 | 后训练终态 CE 均值 |
| --- | ---: | ---: |
| Post-SUP | 0.551016 | 0.268946 |
| Post-PT | 1.291865 | 0.529015 |
| ProxyTracer-P | 1.291865 | 0.537284 |
| ProxyTracer-G | 1.291865 | 0.544392 |

GPU平均利用率 51.42%，峰值 99%，PyTorch峰值分配 2120.7 MiB。

按已测形状成本，完整轮剩余保守预计 1.85 小时，预计累计 2.23 小时。该估计包括大行数桶外推以及I/O、最终评分与调度预留。完整轮预算在本报告后登记。

工程先导结果用于核验代码和成本。三组预训练方法及充分post监督的外层分类效力，由全模型和预测封存后的完整矩阵评价。

- [完整先导收据](../../outputs/proxytracer-stage2/run-01/pilot/a01/complete.json)
- [合成及CUDA执行验收](../../outputs/proxytracer-stage2/run-01/pilot/a01/P1-complete.json)
- [训练读取日志](../../outputs/proxytracer-stage2/run-01/pilot/a01/access-log.json)
