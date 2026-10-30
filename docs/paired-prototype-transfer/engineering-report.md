# PTP1 工程与预算验收

工程数值与权限检查通过：True；预计门通过：True。

当前累计活动 1.10 分钟；全轮预计 0.430 小时，保守预计 0.533 小时，门限 6.4 小时。

| role_id                           | target      | kind   |   prepare_seconds |   model_seconds |   LR_max_gradient |   seconds |
|:----------------------------------|:------------|:-------|------------------:|----------------:|------------------:|----------:|
| main/f0/shadowsocks/G0/outer      | shadowsocks | outer  |            9.9645 |         9.84593 |       9.84005e-06 | 19.8166   |
| main/f0/vless/G0/outer            | vless       | outer  |           10.8825 |         1.38257 |       9.13547e-06 | 12.2706   |
| main/f0/trojan/G0/outer           | trojan      | outer  |           10.8465 |         1.2128  |       9.52438e-06 | 12.0647   |
| main/f0/vmess/G0/outer            | vmess       | outer  |           11.0617 |         1.1706  |       9.00533e-06 | 12.2387   |
| source/f0/shadowsocks/G0/i0/vless | vless       | source |          nan      |       nan       |     nan           |  0.794684 |
| source/f0/vless/G0/i0/trojan      | trojan      | source |          nan      |       nan       |     nan           |  0.795466 |
| source/f0/trojan/G0/i0/vmess      | vmess       | source |          nan      |       nan       |     nan           |  0.764369 |
| source/f0/vmess/G0/i0/shadowsocks | shadowsocks | source |          nan      |       nan       |     nan           |  0.806203 |

先导仅含固定四部署 G0 和四个 i0 源内任务，未读取实际 H、source-query-pre 或目标 U 训练数值。

源内 Post 四折及四点解析候选不包含新 P/G 核。LDA 工程 gamma=0.5，不是正式选择。

GPU采样：{'samples': 55, 'mean_utilization': 32.6, 'peak_utilization': 70.0, 'peak_memory_MiB': 1216.0}；独立 streams 重放误差 0。
