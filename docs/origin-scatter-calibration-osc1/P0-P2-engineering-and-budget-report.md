# OSC1 P0—P2工程、权限与预算先导报告

日期：2026-10-29。

状态：**P2_passed_awaiting_full_confirmation**。完整源内实验未获授权、未启动；未读取query数值或评分。

## 1. 执行范围

保持基础CC1生成器、原结果、167维定义、原任务与训练质量不变。新增合法C的严格内容外生成／矩估计；固定RR类别位置的BW与等trace TC材料；同L／F凸读出。

- P0训练账本：120任务，11520行。
- 固定先导完成：12/12任务。
- 本会话已记录新科学拟合：192。
- 累计活动：473.889秒（7.90分钟）；上限3600秒、收尾预留120秒。

## 2. 权限与来源

只开放原120源内任务的合法训练缓存及伪目标C；真实C边际用于新增OOF矩估计时有生成封存屏障。共同分类坐标此前合法使用C-post，未伪称全流程首次读取。
源同连接pre/post身份没有新增。历史C原子包不因现场hash而取得历史认证；新增C-only投影沿认证原生特征SHA、固定Arrow条件及列投影产生独立包。
query-post／标签事件：0；实际H、query-pre及目标U训练数值没有开放读取入口。
底层Arrow读取仅向生产器返回满足C协议／内容条件的列；文件hash读取是字节认证，不是解码禁用样本数值。

## 3. 工程验收与停止

- `c-loco-synthetic.json`：passed=True。
- `runtime-closeout.json`：passed=True。

固定12任务完成；先导不计算F1，不用query成绩决定方法或预算。

## 4. CUDA与显存

- 设备：NVIDIA GeForce RTX 4060 Ti。
- 利用率均值／峰值：26.915865384615383／84.0% 。
- Torch峰值allocated／reserved：3897.13037109375／4116.0 MiB。
- 设备总占用峰值：6022.0 MiB；可能包括其他进程。
四CUDA streams用于独立读出；认证、Parquet、包封存和大量小型GPU算子仍可能使总体GPU占用偏低。未通过改变模型、dtype或数值门追求占用。

## 5. 逐任务详细计时

| task | 实际伪目标部署 | C-LOCO秒 | 校准秒 | 总秒 | 本会话新拟合 |
| --- | --- | ---: | ---: | ---: | ---: |
| source/f0/shadowsocks/G0/i0/vless | vless | 25.067 | 0.121 | 33.668 | 16 |
| source/f0/shadowsocks/G0/i1/vless | vless | 23.791 | 0.114 | 29.368 | 16 |
| source/f0/shadowsocks/G1/i0/vless | vless | 23.741 | 0.123 | 32.039 | 16 |
| source/f0/shadowsocks/G1/i1/vless | vless | 23.636 | 0.123 | 31.652 | 16 |
| source/f0/vless/G0/i0/trojan | trojan | 23.970 | 0.121 | 29.753 | 16 |
| source/f0/vless/G0/i1/trojan | trojan | 23.551 | 0.114 | 30.221 | 16 |
| source/f0/trojan/G0/i0/vmess | vmess | 23.487 | 0.116 | 30.637 | 16 |
| source/f0/trojan/G0/i1/vmess | vmess | 24.015 | 0.113 | 29.862 | 16 |
| source/f0/vmess/G0/i0/shadowsocks | shadowsocks | 24.316 | 0.114 | 31.220 | 16 |
| source/f0/vmess/G0/i1/shadowsocks | shadowsocks | 24.934 | 0.116 | 31.673 | 16 |
| source/f1/vless/G2/i0/trojan | trojan | 24.399 | 0.122 | 29.984 | 16 |
| source/f1/vless/G2/i1/trojan | trojan | 25.155 | 0.120 | 30.514 | 16 |

### 阶段活动

| 阶段 | 状态 | 秒 |
| --- | --- | ---: |
| P0_contract_and_capabilities | passed | 33.184 |
| P0_original_coordinate_ledger | passed | 46.445 |
| P1_engineering_synthetic | passed | 2.286 |
| P2_fixed_task | passed | 33.693 |
| P2_fixed_task | passed | 29.396 |
| P2_fixed_task | passed | 32.065 |
| P2_fixed_task | passed | 31.681 |
| P2_fixed_task | passed | 29.783 |
| P2_fixed_task | passed | 30.252 |
| P2_fixed_task | passed | 30.667 |
| P2_fixed_task | passed | 29.894 |
| P2_fixed_task | passed | 31.252 |
| P2_fixed_task | passed | 31.710 |
| P2_fixed_task | passed | 30.026 |
| P2_fixed_task | passed | 30.558 |
| P2_acceptance_and_forecast | passed | 0.011 |

## 6. 完整源内实验预算建议

剩余108任务保守预计：5445.136秒（90.75分钟）。
包含已发生活动的累计保守预计：5918.977秒（98.65分钟）。
按预计门=0.8B，建议累计硬上限至少：7398.721秒（123.31分钟）。
采用固定12任务中最慢总作用域×剩余任务×1.25，再加900秒推理／统计／收尾预留；保留冷缓存和已认证子核命中的差异。最终完整预算待用户确认。

完整源内固定矩阵上限为1920新读出＋1920旧参照、3840物理端点、92160条物理预测；C-LOCO最多1440 held作用域／2880种类化生成作用域另计。
本轮没有实际H、query评分、业务增益或最终F1结论。先导通过只证明实施与预算具备继续依据，不能预告分类成功。
