# PTV1 固定 36 角色工程先导（p1-01）

本次完成 36/36 个角色的记录核验和 144/144 个端点的独立读回。
原方向接受 48 个兼容端点，新增方向接受 96 个 LR。累计活动 0 小时 37 分 42 秒。

本轮固定 f0/i1，覆盖四个排除部署、每个排除部署对应的三个合法伪目标和三个业务遮蔽。四臂为 S、K00P、K11P 和 K11Pperm，使用 167 维六分类普通 CE，原 W 正则为 0.0025，t=4。S 保留 336 行，其他臂各保留 1,488 行，其中 N 槽为 1,152 行。

## 数值和来源核验

| 核验项 | 观察值 |
| --- | ---: |
| 最大原坐标梯度 | 9.99763e-06 |
| 最大目标重放误差 | 6.93889e-17 |
| 最大梯度重放误差 | 1.97325e-17 |

独立读回认证了端点模型字节、侧车、生产者封存及风险指纹，历史臂另核对当前重放与原风险指纹。读取接口只解析 JSON 与文件摘要。H、query-pre、源内 query 及目标 U 训练数值的读取计数均为 0。

## 角色计时

| 排除部署 | 伪目标 | 角色 | 读取 s | C核准备 s | 生成 s | 风险 s | LR s | 封存 s | 总计 s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| shadowsocks | vless | `source/f0/shadowsocks/G0/i1/vless` | 0.557 | 0.000 | 0.000 | 0.265 | 0.000 | 0.049 | 0.889 |
| shadowsocks | vless | `source/f0/shadowsocks/G1/i1/vless` | 0.259 | 0.000 | 0.000 | 0.135 | 0.000 | 0.048 | 0.461 |
| shadowsocks | vless | `source/f0/shadowsocks/G2/i1/vless` | 0.251 | 0.000 | 0.000 | 0.133 | 0.000 | 0.047 | 0.449 |
| trojan | vmess | `source/f0/trojan/G0/i1/vmess` | 0.274 | 0.000 | 0.000 | 0.129 | 0.000 | 0.048 | 0.472 |
| trojan | vmess | `source/f0/trojan/G1/i1/vmess` | 0.246 | 0.000 | 0.000 | 0.126 | 0.000 | 0.048 | 0.439 |
| trojan | vmess | `source/f0/trojan/G2/i1/vmess` | 0.248 | 0.000 | 0.000 | 0.127 | 0.000 | 0.048 | 0.445 |
| vless | trojan | `source/f0/vless/G0/i1/trojan` | 0.247 | 0.000 | 0.000 | 0.123 | 0.000 | 0.052 | 0.443 |
| vless | trojan | `source/f0/vless/G1/i1/trojan` | 0.246 | 0.000 | 0.000 | 0.127 | 0.000 | 0.055 | 0.452 |
| vless | trojan | `source/f0/vless/G2/i1/trojan` | 0.250 | 0.000 | 0.000 | 0.129 | 0.000 | 0.048 | 0.448 |
| vmess | shadowsocks | `source/f0/vmess/G0/i1/shadowsocks` | 0.244 | 0.000 | 0.000 | 0.125 | 0.000 | 0.046 | 0.433 |
| vmess | shadowsocks | `source/f0/vmess/G1/i1/shadowsocks` | 0.249 | 0.000 | 0.000 | 0.112 | 0.000 | 0.047 | 0.429 |
| vmess | shadowsocks | `source/f0/vmess/G2/i1/shadowsocks` | 0.247 | 0.000 | 0.000 | 0.142 | 0.000 | 0.047 | 0.454 |
| shadowsocks | trojan | `source/f0/shadowsocks/G0/i1/trojan` | 0.160 | 0.183 | 19.517 | 0.235 | 10.466 | 0.269 | 30.833 |
| shadowsocks | vmess | `source/f0/shadowsocks/G0/i1/vmess` | 0.153 | 0.256 | 17.564 | 0.221 | 2.285 | 0.282 | 20.765 |
| shadowsocks | trojan | `source/f0/shadowsocks/G1/i1/trojan` | 0.158 | 0.157 | 17.543 | 0.213 | 2.101 | 0.283 | 20.458 |
| shadowsocks | vmess | `source/f0/shadowsocks/G1/i1/vmess` | 0.147 | 0.150 | 19.437 | 0.212 | 1.887 | 0.284 | 22.120 |
| shadowsocks | trojan | `source/f0/shadowsocks/G2/i1/trojan` | 0.157 | 0.152 | 17.602 | 0.216 | 2.755 | 0.290 | 21.176 |
| shadowsocks | vmess | `source/f0/shadowsocks/G2/i1/vmess` | 0.149 | 0.152 | 17.867 | 0.219 | 2.417 | 0.277 | 21.085 |
| trojan | shadowsocks | `source/f0/trojan/G0/i1/shadowsocks` | 0.144 | 0.158 | 17.716 | 0.219 | 1.542 | 0.284 | 20.065 |
| trojan | vless | `source/f0/trojan/G0/i1/vless` | 0.148 | 0.145 | 17.493 | 0.223 | 1.574 | 0.278 | 19.865 |
| trojan | shadowsocks | `source/f0/trojan/G1/i1/shadowsocks` | 0.145 | 0.155 | 17.669 | 0.217 | 1.382 | 0.279 | 19.850 |
| trojan | vless | `source/f0/trojan/G1/i1/vless` | 0.151 | 0.145 | 17.572 | 0.220 | 1.728 | 0.287 | 20.108 |
| trojan | shadowsocks | `source/f0/trojan/G2/i1/shadowsocks` | 0.147 | 0.165 | 17.525 | 0.221 | 2.134 | 0.277 | 20.473 |
| trojan | vless | `source/f0/trojan/G2/i1/vless` | 0.149 | 0.156 | 17.636 | 0.231 | 1.403 | 0.291 | 19.870 |
| vless | shadowsocks | `source/f0/vless/G0/i1/shadowsocks` | 0.145 | 0.144 | 17.688 | 0.219 | 1.877 | 0.287 | 20.363 |
| vless | vmess | `source/f0/vless/G0/i1/vmess` | 0.149 | 0.143 | 17.573 | 0.217 | 1.583 | 0.281 | 19.950 |
| vless | shadowsocks | `source/f0/vless/G1/i1/shadowsocks` | 0.146 | 0.135 | 17.723 | 0.213 | 1.818 | 0.280 | 20.318 |
| vless | vmess | `source/f0/vless/G1/i1/vmess` | 0.146 | 0.148 | 17.631 | 0.220 | 1.951 | 0.278 | 20.378 |
| vless | shadowsocks | `source/f0/vless/G2/i1/shadowsocks` | 0.149 | 0.135 | 17.769 | 0.215 | 2.091 | 0.280 | 20.642 |
| vless | vmess | `source/f0/vless/G2/i1/vmess` | 0.152 | 0.137 | 17.739 | 0.216 | 1.599 | 0.277 | 20.123 |
| vmess | trojan | `source/f0/vmess/G0/i1/trojan` | 0.145 | 0.140 | 17.600 | 0.208 | 1.730 | 0.275 | 20.101 |
| vmess | vless | `source/f0/vmess/G0/i1/vless` | 0.149 | 0.146 | 17.563 | 0.212 | 1.727 | 0.274 | 20.073 |
| vmess | trojan | `source/f0/vmess/G1/i1/trojan` | 0.146 | 0.145 | 17.614 | 0.207 | 1.563 | 0.277 | 19.956 |
| vmess | vless | `source/f0/vmess/G1/i1/vless` | 0.148 | 0.140 | 17.688 | 0.218 | 1.769 | 0.282 | 20.249 |
| vmess | trojan | `source/f0/vmess/G2/i1/trojan` | 0.144 | 0.139 | 17.538 | 0.222 | 1.650 | 0.281 | 19.977 |
| vmess | vless | `source/f0/vmess/G2/i1/vless` | 0.141 | 0.146 | 17.499 | 0.217 | 1.640 | 0.278 | 19.926 |

## CUDA 采样

以下采样来自真实先导过程，覆盖训练材料读取、生成、拟合和封存。原机器记录的 `interpretation` 字段沿用了合成测试的说明文字。这里校正采样范围，保留原始采样值。全机显存与本进程分配量分别报告。

- `sample_count` = `1448`
- `mean_utilization_percent` = `37.896408839779006`
- `max_utilization_percent` = `61.0`
- `max_observed_memory_used_MiB` = `2346.0`
- `peak_allocated_bytes` = `426861568`
- `peak_reserved_bytes` = `524288000`
- `sampling_errors` = `[]`

## 完整轮预算建议

兼容复用先导后，剩余 216 个新角色、864 个 LR，以及 108 个历史角色的 432 个风险重放。按角色总耗时均值预计剩余 1 小时 30 分 41 秒，保守剩余 2 小时 15 分 3 秒，含已发生的保守累计为 2 小时 52 分 45 秒。

保守估计对新旧角色分别取 P90 与最慢方向均值的较大者，乘剩余角色数，再乘 1.25。预测、标签评分、统计和报告未取得真实计时，暂为这些阶段单独预留 0 小时 20 分 0 秒，另留 5 分钟收尾。分项表描述计算开销，按实测角色总耗时作预算，避免重复累计。

建议累计硬上限 4.00 小时，保守预计门 3.20 小时。

| 角色组 | 阶段 | 先导均值 s/角色 | P90 | 最慢方向均值 | 剩余均值预计 h |
| --- | --- | ---: | ---: | ---: | ---: |
| 新增 | 合法训练包读取 | 0.149 | 0.157 | 0.158 | 0.009 |
| 新增 | C核认证与条件准备 | 0.153 | 0.165 | 0.186 | 0.009 |
| 新增 | M8生成 | 17.782 | 17.867 | 18.290 | 1.067 |
| 新增 | 尺度、CORAL 及风险组装 | 0.218 | 0.223 | 0.225 | 0.013 |
| 新增 | LR拟合及逐端点封存 | 2.195 | 2.417 | 5.107 | 0.132 |
| 新增 | 端点封存 | 0.280 | 0.287 | 0.286 | 0.017 |
| 新增 | 角色总时间 | 20.780 | 21.176 | 24.156 | 1.247 |
| 历史 | 合法训练包读取 | 0.276 | 0.274 | 0.356 | 0.008 |
| 历史 | C核认证与条件准备 | 0.000 | 0.000 | 0.000 | 0.000 |
| 历史 | M8生成 | 0.000 | 0.000 | 0.000 | 0.000 |
| 历史 | 风险组装及数值重放 | 0.139 | 0.142 | 0.177 | 0.004 |
| 历史 | LR拟合及逐端点封存 | 0.000 | 0.000 | 0.000 | 0.000 |
| 历史 | 端点封存 | 0.049 | 0.052 | 0.052 | 0.001 |
| 历史 | 角色总时间 | 0.485 | 0.472 | 0.600 | 0.015 |

本次先导的权限截至训练端点。完整轮预算由后续独立合同确认。

本版校正 CUDA 采样说明和计时列名。表中的秒数及预算均取自原封存。[原工程报告](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/pseudo-target-rotation-ptv1/pilot-report-p1-01-20261105.md)
