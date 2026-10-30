# CMB1先导补充：入口支持范围、局部门控覆盖与独立原风险复核

本文件为P0/P1完成后的独立只读补充，不重写主工程报告，不修改分类器、修正器、生成器或资格门。只使用已保存合法C上下文/误差包及合法源pre/M8；未读取H、实际目标U训练数值或新业务真值。

固定四角色、十方法、各两U业务形成80条支持摘要和3,840条父访问角色记录；后者不是3,840次不同访问。40个最终LR与120个保存修正头均仅重放原风险，没有新增拟合。

## 支持范围

q坐标依次为log1p(F)、log1p(total_U)、零下行比例。距离是修正器当前C训练尺度内的最近父上下文距离。

| target | arm | U_business | any_outside_fraction | outside_F | outside_U | outside_p0 | nearest_distance_mean | nearest_distance_P90 | nearest_distance_max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shadowsocks | P-CONST | github.com::repository_view | 0.0625 | 0 | 0.0625 | 0 | 1.05747 | 1.38139 | 4.6164 |
| shadowsocks | P-CONST | youtube.com::search_results_view | 0.75 | 0.125 | 0.729167 | 0 | 1.48374 | 4.06256 | 4.65073 |
| shadowsocks | P-LIN | github.com::repository_view | 0.0625 | 0 | 0.0625 | 0 | 1.05747 | 1.38139 | 4.6164 |
| shadowsocks | P-LIN | youtube.com::search_results_view | 0.75 | 0.125 | 0.729167 | 0 | 1.48374 | 4.06256 | 4.65073 |
| shadowsocks | P-LOCAL4 | github.com::repository_view | 0.0625 | 0 | 0.0625 | 0 | 1.05747 | 1.38139 | 4.6164 |
| shadowsocks | P-LOCAL4 | youtube.com::search_results_view | 0.75 | 0.125 | 0.729167 | 0 | 1.48374 | 4.06256 | 4.65073 |
| shadowsocks | P-FOURIER8 | github.com::repository_view | 0.0625 | 0 | 0.0625 | 0 | 1.05747 | 1.38139 | 4.6164 |
| shadowsocks | P-FOURIER8 | youtube.com::search_results_view | 0.75 | 0.125 | 0.729167 | 0 | 1.48374 | 4.06256 | 4.65073 |
| shadowsocks | G-CONST | github.com::repository_view | 0.0625 | 0 | 0.0625 | 0 | 1.05747 | 1.38139 | 4.6164 |
| shadowsocks | G-CONST | youtube.com::search_results_view | 0.75 | 0.125 | 0.729167 | 0 | 1.48374 | 4.06256 | 4.65073 |
| shadowsocks | G-LIN | github.com::repository_view | 0.0625 | 0 | 0.0625 | 0 | 1.05747 | 1.38139 | 4.6164 |
| shadowsocks | G-LIN | youtube.com::search_results_view | 0.75 | 0.125 | 0.729167 | 0 | 1.48374 | 4.06256 | 4.65073 |
| shadowsocks | G-LOCAL4 | github.com::repository_view | 0.0625 | 0 | 0.0625 | 0 | 1.05747 | 1.38139 | 4.6164 |
| shadowsocks | G-LOCAL4 | youtube.com::search_results_view | 0.75 | 0.125 | 0.729167 | 0 | 1.48374 | 4.06256 | 4.65073 |
| shadowsocks | G-FOURIER8 | github.com::repository_view | 0.0625 | 0 | 0.0625 | 0 | 1.05747 | 1.38139 | 4.6164 |
| shadowsocks | G-FOURIER8 | youtube.com::search_results_view | 0.75 | 0.125 | 0.729167 | 0 | 1.48374 | 4.06256 | 4.65073 |
| shadowsocks | P-LOCAL4-GroupTarget | github.com::repository_view | 0.0625 | 0 | 0.0625 | 0 | 1.05747 | 1.38139 | 4.6164 |
| shadowsocks | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 0.75 | 0.125 | 0.729167 | 0 | 1.48374 | 4.06256 | 4.65073 |
| shadowsocks | P-FOURIER8-GroupTarget | github.com::repository_view | 0.0625 | 0 | 0.0625 | 0 | 1.05747 | 1.38139 | 4.6164 |
| shadowsocks | P-FOURIER8-GroupTarget | youtube.com::search_results_view | 0.75 | 0.125 | 0.729167 | 0 | 1.48374 | 4.06256 | 4.65073 |
| vless | P-CONST | github.com::repository_view | 0.0833333 | 0 | 0 | 0.0833333 | 0.484909 | 0.692162 | 0.886158 |
| vless | P-CONST | youtube.com::search_results_view | 0.270833 | 0.0208333 | 0.0833333 | 0.1875 | 0.865599 | 1.50703 | 2.01261 |
| vless | P-LIN | github.com::repository_view | 0.0833333 | 0 | 0 | 0.0833333 | 0.484909 | 0.692162 | 0.886158 |
| vless | P-LIN | youtube.com::search_results_view | 0.270833 | 0.0208333 | 0.0833333 | 0.1875 | 0.865599 | 1.50703 | 2.01261 |
| vless | P-LOCAL4 | github.com::repository_view | 0.0833333 | 0 | 0 | 0.0833333 | 0.484909 | 0.692162 | 0.886158 |
| vless | P-LOCAL4 | youtube.com::search_results_view | 0.270833 | 0.0208333 | 0.0833333 | 0.1875 | 0.865599 | 1.50703 | 2.01261 |
| vless | P-FOURIER8 | github.com::repository_view | 0.0833333 | 0 | 0 | 0.0833333 | 0.484909 | 0.692162 | 0.886158 |
| vless | P-FOURIER8 | youtube.com::search_results_view | 0.270833 | 0.0208333 | 0.0833333 | 0.1875 | 0.865599 | 1.50703 | 2.01261 |
| vless | G-CONST | github.com::repository_view | 0.0833333 | 0 | 0 | 0.0833333 | 0.484909 | 0.692162 | 0.886158 |
| vless | G-CONST | youtube.com::search_results_view | 0.270833 | 0.0208333 | 0.0833333 | 0.1875 | 0.865599 | 1.50703 | 2.01261 |
| vless | G-LIN | github.com::repository_view | 0.0833333 | 0 | 0 | 0.0833333 | 0.484909 | 0.692162 | 0.886158 |
| vless | G-LIN | youtube.com::search_results_view | 0.270833 | 0.0208333 | 0.0833333 | 0.1875 | 0.865599 | 1.50703 | 2.01261 |
| vless | G-LOCAL4 | github.com::repository_view | 0.0833333 | 0 | 0 | 0.0833333 | 0.484909 | 0.692162 | 0.886158 |
| vless | G-LOCAL4 | youtube.com::search_results_view | 0.270833 | 0.0208333 | 0.0833333 | 0.1875 | 0.865599 | 1.50703 | 2.01261 |
| vless | G-FOURIER8 | github.com::repository_view | 0.0833333 | 0 | 0 | 0.0833333 | 0.484909 | 0.692162 | 0.886158 |
| vless | G-FOURIER8 | youtube.com::search_results_view | 0.270833 | 0.0208333 | 0.0833333 | 0.1875 | 0.865599 | 1.50703 | 2.01261 |
| vless | P-LOCAL4-GroupTarget | github.com::repository_view | 0.0833333 | 0 | 0 | 0.0833333 | 0.484909 | 0.692162 | 0.886158 |
| vless | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 0.270833 | 0.0208333 | 0.0833333 | 0.1875 | 0.865599 | 1.50703 | 2.01261 |
| vless | P-FOURIER8-GroupTarget | github.com::repository_view | 0.0833333 | 0 | 0 | 0.0833333 | 0.484909 | 0.692162 | 0.886158 |
| vless | P-FOURIER8-GroupTarget | youtube.com::search_results_view | 0.270833 | 0.0208333 | 0.0833333 | 0.1875 | 0.865599 | 1.50703 | 2.01261 |
| trojan | P-CONST | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.587686 | 0.867457 | 1.60057 |
| trojan | P-CONST | youtube.com::search_results_view | 0.166667 | 0 | 0.125 | 0.0416667 | 0.94081 | 1.60455 | 2.31779 |
| trojan | P-LIN | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.587686 | 0.867457 | 1.60057 |
| trojan | P-LIN | youtube.com::search_results_view | 0.166667 | 0 | 0.125 | 0.0416667 | 0.94081 | 1.60455 | 2.31779 |
| trojan | P-LOCAL4 | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.587686 | 0.867457 | 1.60057 |
| trojan | P-LOCAL4 | youtube.com::search_results_view | 0.166667 | 0 | 0.125 | 0.0416667 | 0.94081 | 1.60455 | 2.31779 |
| trojan | P-FOURIER8 | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.587686 | 0.867457 | 1.60057 |
| trojan | P-FOURIER8 | youtube.com::search_results_view | 0.166667 | 0 | 0.125 | 0.0416667 | 0.94081 | 1.60455 | 2.31779 |
| trojan | G-CONST | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.587686 | 0.867457 | 1.60057 |
| trojan | G-CONST | youtube.com::search_results_view | 0.166667 | 0 | 0.125 | 0.0416667 | 0.94081 | 1.60455 | 2.31779 |
| trojan | G-LIN | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.587686 | 0.867457 | 1.60057 |
| trojan | G-LIN | youtube.com::search_results_view | 0.166667 | 0 | 0.125 | 0.0416667 | 0.94081 | 1.60455 | 2.31779 |
| trojan | G-LOCAL4 | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.587686 | 0.867457 | 1.60057 |
| trojan | G-LOCAL4 | youtube.com::search_results_view | 0.166667 | 0 | 0.125 | 0.0416667 | 0.94081 | 1.60455 | 2.31779 |
| trojan | G-FOURIER8 | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.587686 | 0.867457 | 1.60057 |
| trojan | G-FOURIER8 | youtube.com::search_results_view | 0.166667 | 0 | 0.125 | 0.0416667 | 0.94081 | 1.60455 | 2.31779 |
| trojan | P-LOCAL4-GroupTarget | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.587686 | 0.867457 | 1.60057 |
| trojan | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 0.166667 | 0 | 0.125 | 0.0416667 | 0.94081 | 1.60455 | 2.31779 |
| trojan | P-FOURIER8-GroupTarget | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.587686 | 0.867457 | 1.60057 |
| trojan | P-FOURIER8-GroupTarget | youtube.com::search_results_view | 0.166667 | 0 | 0.125 | 0.0416667 | 0.94081 | 1.60455 | 2.31779 |
| vmess | P-CONST | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.690594 | 1.03539 | 2.99632 |
| vmess | P-CONST | youtube.com::search_results_view | 0.145833 | 0.0208333 | 0.125 | 0.0208333 | 0.898995 | 1.88055 | 2.58993 |
| vmess | P-LIN | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.690594 | 1.03539 | 2.99632 |
| vmess | P-LIN | youtube.com::search_results_view | 0.145833 | 0.0208333 | 0.125 | 0.0208333 | 0.898995 | 1.88055 | 2.58993 |
| vmess | P-LOCAL4 | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.690594 | 1.03539 | 2.99632 |
| vmess | P-LOCAL4 | youtube.com::search_results_view | 0.145833 | 0.0208333 | 0.125 | 0.0208333 | 0.898995 | 1.88055 | 2.58993 |
| vmess | P-FOURIER8 | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.690594 | 1.03539 | 2.99632 |
| vmess | P-FOURIER8 | youtube.com::search_results_view | 0.145833 | 0.0208333 | 0.125 | 0.0208333 | 0.898995 | 1.88055 | 2.58993 |
| vmess | G-CONST | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.690594 | 1.03539 | 2.99632 |
| vmess | G-CONST | youtube.com::search_results_view | 0.145833 | 0.0208333 | 0.125 | 0.0208333 | 0.898995 | 1.88055 | 2.58993 |
| vmess | G-LIN | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.690594 | 1.03539 | 2.99632 |
| vmess | G-LIN | youtube.com::search_results_view | 0.145833 | 0.0208333 | 0.125 | 0.0208333 | 0.898995 | 1.88055 | 2.58993 |
| vmess | G-LOCAL4 | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.690594 | 1.03539 | 2.99632 |
| vmess | G-LOCAL4 | youtube.com::search_results_view | 0.145833 | 0.0208333 | 0.125 | 0.0208333 | 0.898995 | 1.88055 | 2.58993 |
| vmess | G-FOURIER8 | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.690594 | 1.03539 | 2.99632 |
| vmess | G-FOURIER8 | youtube.com::search_results_view | 0.145833 | 0.0208333 | 0.125 | 0.0208333 | 0.898995 | 1.88055 | 2.58993 |
| vmess | P-LOCAL4-GroupTarget | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.690594 | 1.03539 | 2.99632 |
| vmess | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 0.145833 | 0.0208333 | 0.125 | 0.0208333 | 0.898995 | 1.88055 | 2.58993 |
| vmess | P-FOURIER8-GroupTarget | github.com::repository_view | 0.0416667 | 0 | 0.0416667 | 0 | 0.690594 | 1.03539 | 2.99632 |
| vmess | P-FOURIER8-GroupTarget | youtube.com::search_results_view | 0.145833 | 0.0208333 | 0.125 | 0.0208333 | 0.898995 | 1.88055 | 2.58993 |

越过C范围和大距离是外推描述，不是“应删除该访问”的门，也不是误差原因的因果判定。所有源输入保留，没有按该表重新选择方法、尺度或访问。

## LOCAL门控质量与内容覆盖

每专家记录E[p]、父访问有效质量数ESS及内容质量ESS。ESS=(sum mass)^2/sum mass²；它描述软门控集中程度，不是新增独立样本数。专家无已验证协议阶段语义。

| target | arm | U_business | expert | mean_source_gate | mean_training_C_gate | source_parent_ESS | training_C_parent_ESS | source_content_ESS | training_C_content_ESS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shadowsocks | P-LOCAL4 | github.com::repository_view | 0 | 0.178888 | 0.375742 | 44.6917 | 54.5786 | 3.92711 | 14.0765 |
| shadowsocks | P-LOCAL4 | github.com::repository_view | 1 | 0.0712429 | 0.173461 | 35.4859 | 39.6711 | 3.85522 | 14.3035 |
| shadowsocks | P-LOCAL4 | github.com::repository_view | 2 | 0.39628 | 0.232138 | 46.3985 | 52.5873 | 3.98783 | 14.5377 |
| shadowsocks | P-LOCAL4 | github.com::repository_view | 3 | 0.353589 | 0.21866 | 46.5651 | 50.6345 | 3.97465 | 13.117 |
| shadowsocks | P-LOCAL4 | youtube.com::search_results_view | 0 | 0.102004 | 0.375742 | 38.8469 | 54.5786 | 3.93 | 14.0765 |
| shadowsocks | P-LOCAL4 | youtube.com::search_results_view | 1 | 0.0582039 | 0.173461 | 30.1053 | 39.6711 | 3.63072 | 14.3035 |
| shadowsocks | P-LOCAL4 | youtube.com::search_results_view | 2 | 0.384854 | 0.232138 | 45.2468 | 52.5873 | 3.98409 | 14.5377 |
| shadowsocks | P-LOCAL4 | youtube.com::search_results_view | 3 | 0.454938 | 0.21866 | 45.6521 | 50.6345 | 3.997 | 13.117 |
| shadowsocks | G-LOCAL4 | github.com::repository_view | 0 | 0.178888 | 0.375742 | 44.6917 | 54.5786 | 3.92711 | 14.0765 |
| shadowsocks | G-LOCAL4 | github.com::repository_view | 1 | 0.0712429 | 0.173461 | 35.4859 | 39.6711 | 3.85522 | 14.3035 |
| shadowsocks | G-LOCAL4 | github.com::repository_view | 2 | 0.39628 | 0.232138 | 46.3985 | 52.5873 | 3.98783 | 14.5377 |
| shadowsocks | G-LOCAL4 | github.com::repository_view | 3 | 0.353589 | 0.21866 | 46.5651 | 50.6345 | 3.97465 | 13.117 |
| shadowsocks | G-LOCAL4 | youtube.com::search_results_view | 0 | 0.102004 | 0.375742 | 38.8469 | 54.5786 | 3.93 | 14.0765 |
| shadowsocks | G-LOCAL4 | youtube.com::search_results_view | 1 | 0.0582039 | 0.173461 | 30.1053 | 39.6711 | 3.63072 | 14.3035 |
| shadowsocks | G-LOCAL4 | youtube.com::search_results_view | 2 | 0.384854 | 0.232138 | 45.2468 | 52.5873 | 3.98409 | 14.5377 |
| shadowsocks | G-LOCAL4 | youtube.com::search_results_view | 3 | 0.454938 | 0.21866 | 45.6521 | 50.6345 | 3.997 | 13.117 |
| shadowsocks | P-LOCAL4-GroupTarget | github.com::repository_view | 0 | 0.178888 | 0.375742 | 44.6917 | 54.5786 | 3.92711 | 14.0765 |
| shadowsocks | P-LOCAL4-GroupTarget | github.com::repository_view | 1 | 0.0712429 | 0.173461 | 35.4859 | 39.6711 | 3.85522 | 14.3035 |
| shadowsocks | P-LOCAL4-GroupTarget | github.com::repository_view | 2 | 0.39628 | 0.232138 | 46.3985 | 52.5873 | 3.98783 | 14.5377 |
| shadowsocks | P-LOCAL4-GroupTarget | github.com::repository_view | 3 | 0.353589 | 0.21866 | 46.5651 | 50.6345 | 3.97465 | 13.117 |
| shadowsocks | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 0 | 0.102004 | 0.375742 | 38.8469 | 54.5786 | 3.93 | 14.0765 |
| shadowsocks | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 1 | 0.0582039 | 0.173461 | 30.1053 | 39.6711 | 3.63072 | 14.3035 |
| shadowsocks | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 2 | 0.384854 | 0.232138 | 45.2468 | 52.5873 | 3.98409 | 14.5377 |
| shadowsocks | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 3 | 0.454938 | 0.21866 | 45.6521 | 50.6345 | 3.997 | 13.117 |
| vless | P-LOCAL4 | github.com::repository_view | 0 | 0.272213 | 0.31696 | 46.2127 | 54.9233 | 3.97488 | 14.7639 |
| vless | P-LOCAL4 | github.com::repository_view | 1 | 0.141043 | 0.136465 | 41.2976 | 33.7612 | 3.93046 | 13.3814 |
| vless | P-LOCAL4 | github.com::repository_view | 2 | 0.372429 | 0.313056 | 46.043 | 59.4103 | 3.97549 | 15.5067 |
| vless | P-LOCAL4 | github.com::repository_view | 3 | 0.214315 | 0.233519 | 41.1683 | 52.6873 | 3.9655 | 14.6638 |
| vless | P-LOCAL4 | youtube.com::search_results_view | 0 | 0.202741 | 0.31696 | 42.2341 | 54.9233 | 3.99793 | 14.7639 |
| vless | P-LOCAL4 | youtube.com::search_results_view | 1 | 0.225175 | 0.136465 | 34.9131 | 33.7612 | 3.97652 | 13.3814 |
| vless | P-LOCAL4 | youtube.com::search_results_view | 2 | 0.346769 | 0.313056 | 43.7671 | 59.4103 | 3.98977 | 15.5067 |
| vless | P-LOCAL4 | youtube.com::search_results_view | 3 | 0.225315 | 0.233519 | 38.487 | 52.6873 | 3.93863 | 14.6638 |
| vless | G-LOCAL4 | github.com::repository_view | 0 | 0.272213 | 0.31696 | 46.2127 | 54.9233 | 3.97488 | 14.7639 |
| vless | G-LOCAL4 | github.com::repository_view | 1 | 0.141043 | 0.136465 | 41.2976 | 33.7612 | 3.93046 | 13.3814 |
| vless | G-LOCAL4 | github.com::repository_view | 2 | 0.372429 | 0.313056 | 46.043 | 59.4103 | 3.97549 | 15.5067 |
| vless | G-LOCAL4 | github.com::repository_view | 3 | 0.214315 | 0.233519 | 41.1683 | 52.6873 | 3.9655 | 14.6638 |
| vless | G-LOCAL4 | youtube.com::search_results_view | 0 | 0.202741 | 0.31696 | 42.2341 | 54.9233 | 3.99793 | 14.7639 |
| vless | G-LOCAL4 | youtube.com::search_results_view | 1 | 0.225175 | 0.136465 | 34.9131 | 33.7612 | 3.97652 | 13.3814 |
| vless | G-LOCAL4 | youtube.com::search_results_view | 2 | 0.346769 | 0.313056 | 43.7671 | 59.4103 | 3.98977 | 15.5067 |
| vless | G-LOCAL4 | youtube.com::search_results_view | 3 | 0.225315 | 0.233519 | 38.487 | 52.6873 | 3.93863 | 14.6638 |
| vless | P-LOCAL4-GroupTarget | github.com::repository_view | 0 | 0.272213 | 0.31696 | 46.2127 | 54.9233 | 3.97488 | 14.7639 |
| vless | P-LOCAL4-GroupTarget | github.com::repository_view | 1 | 0.141043 | 0.136465 | 41.2976 | 33.7612 | 3.93046 | 13.3814 |
| vless | P-LOCAL4-GroupTarget | github.com::repository_view | 2 | 0.372429 | 0.313056 | 46.043 | 59.4103 | 3.97549 | 15.5067 |
| vless | P-LOCAL4-GroupTarget | github.com::repository_view | 3 | 0.214315 | 0.233519 | 41.1683 | 52.6873 | 3.9655 | 14.6638 |
| vless | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 0 | 0.202741 | 0.31696 | 42.2341 | 54.9233 | 3.99793 | 14.7639 |
| vless | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 1 | 0.225175 | 0.136465 | 34.9131 | 33.7612 | 3.97652 | 13.3814 |
| vless | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 2 | 0.346769 | 0.313056 | 43.7671 | 59.4103 | 3.98977 | 15.5067 |
| vless | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 3 | 0.225315 | 0.233519 | 38.487 | 52.6873 | 3.93863 | 14.6638 |
| trojan | P-LOCAL4 | github.com::repository_view | 0 | 0.269615 | 0.31867 | 43.93 | 55.9685 | 3.92974 | 14.9011 |
| trojan | P-LOCAL4 | github.com::repository_view | 1 | 0.253282 | 0.275482 | 45.0342 | 59.5726 | 3.98244 | 15.4532 |
| trojan | P-LOCAL4 | github.com::repository_view | 2 | 0.337703 | 0.287636 | 45.607 | 58.1081 | 3.97084 | 15.3665 |
| trojan | P-LOCAL4 | github.com::repository_view | 3 | 0.1394 | 0.118212 | 24.2775 | 19.8334 | 3.74518 | 9.78009 |
| trojan | P-LOCAL4 | youtube.com::search_results_view | 0 | 0.195897 | 0.31867 | 38.5106 | 55.9685 | 3.96861 | 14.9011 |
| trojan | P-LOCAL4 | youtube.com::search_results_view | 1 | 0.214204 | 0.275482 | 42.2079 | 59.5726 | 3.91107 | 15.4532 |
| trojan | P-LOCAL4 | youtube.com::search_results_view | 2 | 0.325454 | 0.287636 | 43.9194 | 58.1081 | 3.99452 | 15.3665 |
| trojan | P-LOCAL4 | youtube.com::search_results_view | 3 | 0.264445 | 0.118212 | 28.1135 | 19.8334 | 3.87378 | 9.78009 |
| trojan | G-LOCAL4 | github.com::repository_view | 0 | 0.269615 | 0.31867 | 43.93 | 55.9685 | 3.92974 | 14.9011 |
| trojan | G-LOCAL4 | github.com::repository_view | 1 | 0.253282 | 0.275482 | 45.0342 | 59.5726 | 3.98244 | 15.4532 |
| trojan | G-LOCAL4 | github.com::repository_view | 2 | 0.337703 | 0.287636 | 45.607 | 58.1081 | 3.97084 | 15.3665 |
| trojan | G-LOCAL4 | github.com::repository_view | 3 | 0.1394 | 0.118212 | 24.2775 | 19.8334 | 3.74518 | 9.78009 |
| trojan | G-LOCAL4 | youtube.com::search_results_view | 0 | 0.195897 | 0.31867 | 38.5106 | 55.9685 | 3.96861 | 14.9011 |
| trojan | G-LOCAL4 | youtube.com::search_results_view | 1 | 0.214204 | 0.275482 | 42.2079 | 59.5726 | 3.91107 | 15.4532 |
| trojan | G-LOCAL4 | youtube.com::search_results_view | 2 | 0.325454 | 0.287636 | 43.9194 | 58.1081 | 3.99452 | 15.3665 |
| trojan | G-LOCAL4 | youtube.com::search_results_view | 3 | 0.264445 | 0.118212 | 28.1135 | 19.8334 | 3.87378 | 9.78009 |
| trojan | P-LOCAL4-GroupTarget | github.com::repository_view | 0 | 0.269615 | 0.31867 | 43.93 | 55.9685 | 3.92974 | 14.9011 |
| trojan | P-LOCAL4-GroupTarget | github.com::repository_view | 1 | 0.253282 | 0.275482 | 45.0342 | 59.5726 | 3.98244 | 15.4532 |
| trojan | P-LOCAL4-GroupTarget | github.com::repository_view | 2 | 0.337703 | 0.287636 | 45.607 | 58.1081 | 3.97084 | 15.3665 |
| trojan | P-LOCAL4-GroupTarget | github.com::repository_view | 3 | 0.1394 | 0.118212 | 24.2775 | 19.8334 | 3.74518 | 9.78009 |
| trojan | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 0 | 0.195897 | 0.31867 | 38.5106 | 55.9685 | 3.96861 | 14.9011 |
| trojan | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 1 | 0.214204 | 0.275482 | 42.2079 | 59.5726 | 3.91107 | 15.4532 |
| trojan | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 2 | 0.325454 | 0.287636 | 43.9194 | 58.1081 | 3.99452 | 15.3665 |
| trojan | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 3 | 0.264445 | 0.118212 | 28.1135 | 19.8334 | 3.87378 | 9.78009 |
| vmess | P-LOCAL4 | github.com::repository_view | 0 | 0.285927 | 0.320198 | 43.592 | 54.9707 | 3.94676 | 14.7792 |
| vmess | P-LOCAL4 | github.com::repository_view | 1 | 0.263109 | 0.173298 | 40.9483 | 43.3397 | 3.96944 | 13.9461 |
| vmess | P-LOCAL4 | github.com::repository_view | 2 | 0.309822 | 0.344374 | 46.2379 | 61.506 | 3.9924 | 15.7882 |
| vmess | P-LOCAL4 | github.com::repository_view | 3 | 0.141141 | 0.162131 | 27.4133 | 35.2802 | 3.78527 | 11.9125 |
| vmess | P-LOCAL4 | youtube.com::search_results_view | 0 | 0.181392 | 0.320198 | 37.8236 | 54.9707 | 3.96406 | 14.7792 |
| vmess | P-LOCAL4 | youtube.com::search_results_view | 1 | 0.267606 | 0.173298 | 35.7559 | 43.3397 | 3.84451 | 13.9461 |
| vmess | P-LOCAL4 | youtube.com::search_results_view | 2 | 0.271404 | 0.344374 | 43.4505 | 61.506 | 3.89075 | 15.7882 |
| vmess | P-LOCAL4 | youtube.com::search_results_view | 3 | 0.279597 | 0.162131 | 28.346 | 35.2802 | 3.98401 | 11.9125 |
| vmess | G-LOCAL4 | github.com::repository_view | 0 | 0.285927 | 0.320198 | 43.592 | 54.9707 | 3.94676 | 14.7792 |
| vmess | G-LOCAL4 | github.com::repository_view | 1 | 0.263109 | 0.173298 | 40.9483 | 43.3397 | 3.96944 | 13.9461 |
| vmess | G-LOCAL4 | github.com::repository_view | 2 | 0.309822 | 0.344374 | 46.2379 | 61.506 | 3.9924 | 15.7882 |
| vmess | G-LOCAL4 | github.com::repository_view | 3 | 0.141141 | 0.162131 | 27.4133 | 35.2802 | 3.78527 | 11.9125 |
| vmess | G-LOCAL4 | youtube.com::search_results_view | 0 | 0.181392 | 0.320198 | 37.8236 | 54.9707 | 3.96406 | 14.7792 |
| vmess | G-LOCAL4 | youtube.com::search_results_view | 1 | 0.267606 | 0.173298 | 35.7559 | 43.3397 | 3.84451 | 13.9461 |
| vmess | G-LOCAL4 | youtube.com::search_results_view | 2 | 0.271404 | 0.344374 | 43.4505 | 61.506 | 3.89075 | 15.7882 |
| vmess | G-LOCAL4 | youtube.com::search_results_view | 3 | 0.279597 | 0.162131 | 28.346 | 35.2802 | 3.98401 | 11.9125 |
| vmess | P-LOCAL4-GroupTarget | github.com::repository_view | 0 | 0.285927 | 0.320198 | 43.592 | 54.9707 | 3.94676 | 14.7792 |
| vmess | P-LOCAL4-GroupTarget | github.com::repository_view | 1 | 0.263109 | 0.173298 | 40.9483 | 43.3397 | 3.96944 | 13.9461 |
| vmess | P-LOCAL4-GroupTarget | github.com::repository_view | 2 | 0.309822 | 0.344374 | 46.2379 | 61.506 | 3.9924 | 15.7882 |
| vmess | P-LOCAL4-GroupTarget | github.com::repository_view | 3 | 0.141141 | 0.162131 | 27.4133 | 35.2802 | 3.78527 | 11.9125 |
| vmess | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 0 | 0.181392 | 0.320198 | 37.8236 | 54.9707 | 3.96406 | 14.7792 |
| vmess | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 1 | 0.267606 | 0.173298 | 35.7559 | 43.3397 | 3.84451 | 13.9461 |
| vmess | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 2 | 0.271404 | 0.344374 | 43.4505 | 61.506 | 3.89075 | 15.7882 |
| vmess | P-LOCAL4-GroupTarget | youtube.com::search_results_view | 3 | 0.279597 | 0.162131 | 28.346 | 35.2802 | 3.98401 | 11.9125 |
## 独立原风险验收

| target | arm | objective | max_gradient | objective_replay_difference | objective_replay_error | gradient_replay_error |
| --- | --- | --- | --- | --- | --- | --- |
| shadowsocks | P-CONST | 0.0614816 | 9.47718e-06 | 0 | 6.93889e-18 | 3.46945e-18 |
| shadowsocks | P-LIN | 0.0623262 | 9.98373e-06 | 0 | 6.93889e-18 | 7.75205e-18 |
| shadowsocks | P-LOCAL4 | 0.0623366 | 9.65169e-06 | 0 | 2.77556e-17 | 3.03577e-18 |
| shadowsocks | P-FOURIER8 | 0.0624625 | 9.32869e-06 | 0 | 6.93889e-18 | 5.42101e-18 |
| shadowsocks | G-CONST | 0.246753 | 9.66859e-06 | 0 | 2.77556e-17 | 2.08167e-17 |
| shadowsocks | G-LIN | 0.242631 | 9.29633e-06 | 0 | 8.32667e-17 | 2.60209e-17 |
| shadowsocks | G-LOCAL4 | 0.244688 | 9.76116e-06 | 0 | 0 | 2.77556e-17 |
| shadowsocks | G-FOURIER8 | 0.259706 | 9.24513e-06 | 0 | 5.55112e-17 | 1.73472e-17 |
| shadowsocks | P-LOCAL4-GroupTarget | 0.0641392 | 9.85275e-06 | 0 | 0 | 1.51788e-18 |
| shadowsocks | P-FOURIER8-GroupTarget | 0.0639882 | 9.50464e-06 | 0 | 1.38778e-17 | 7.75205e-18 |
| vless | P-CONST | 0.092751 | 9.90674e-06 | 0 | 2.77556e-17 | 5.20417e-18 |
| vless | P-LIN | 0.101208 | 9.46735e-06 | 0 | 2.77556e-17 | 1.21431e-17 |
| vless | P-LOCAL4 | 0.101208 | 9.94707e-06 | 0 | 2.77556e-17 | 1.21431e-17 |
| vless | P-FOURIER8 | 0.100692 | 9.27618e-06 | 0 | 4.16334e-17 | 6.93889e-18 |
| vless | G-CONST | 0.286196 | 8.04084e-06 | 0 | 5.55112e-17 | 2.55872e-17 |
| vless | G-LIN | 0.305398 | 9.59025e-06 | 0 | 0 | 2.01662e-17 |
| vless | G-LOCAL4 | 0.305379 | 6.3128e-06 | 0 | 0 | 3.16587e-17 |
| vless | G-FOURIER8 | 0.305366 | 6.07629e-06 | 0 | 0 | 1.73472e-17 |
| vless | P-LOCAL4-GroupTarget | 0.106136 | 9.24375e-06 | 0 | 1.38778e-17 | 1.04083e-17 |
| vless | P-FOURIER8-GroupTarget | 0.10493 | 9.62151e-06 | 0 | 1.38778e-17 | 1.73472e-17 |
| trojan | P-CONST | 0.0905944 | 6.57147e-06 | 0 | 0 | 1.38778e-17 |
| trojan | P-LIN | 0.0901263 | 9.85039e-06 | 0 | 5.55112e-17 | 1.38778e-17 |
| trojan | P-LOCAL4 | 0.0902257 | 9.1594e-06 | 0 | 0 | 6.93889e-18 |
| trojan | P-FOURIER8 | 0.0910383 | 9.05689e-06 | 0 | 2.77556e-17 | 1.38778e-17 |
| trojan | G-CONST | 0.276588 | 9.53406e-06 | 0 | 5.55112e-17 | 2.08167e-17 |
| trojan | G-LIN | 0.287814 | 9.36148e-06 | 0 | 0 | 2.1684e-17 |
| trojan | G-LOCAL4 | 0.287901 | 9.79058e-06 | 0 | 0 | 2.77556e-17 |
| trojan | G-FOURIER8 | 0.289122 | 8.07099e-06 | 0 | 5.55112e-17 | 2.77556e-17 |
| trojan | P-LOCAL4-GroupTarget | 0.0952493 | 7.59065e-06 | 0 | 4.16334e-17 | 6.93889e-18 |
| trojan | P-FOURIER8-GroupTarget | 0.0955536 | 8.58275e-06 | 0 | 2.77556e-17 | 6.93889e-18 |
| vmess | P-CONST | 0.120212 | 9.38071e-06 | 0 | 0 | 1.38778e-17 |
| vmess | P-LIN | 0.109848 | 9.9242e-06 | 0 | 0 | 2.77556e-17 |
| vmess | P-LOCAL4 | 0.109991 | 8.91896e-06 | 0 | 4.16334e-17 | 6.93889e-18 |
| vmess | P-FOURIER8 | 0.112137 | 8.94138e-06 | 0 | 0 | 6.93889e-18 |
| vmess | G-CONST | 0.314664 | 4.96977e-06 | 0 | 0 | 6.245e-17 |
| vmess | G-LIN | 0.323841 | 9.79606e-06 | 0 | 0 | 2.08167e-17 |
| vmess | G-LOCAL4 | 0.323888 | 4.4345e-06 | 0 | 0 | 1.73472e-17 |
| vmess | G-FOURIER8 | 0.324974 | 9.35965e-06 | 0 | 5.55112e-17 | 4.51028e-17 |
| vmess | P-LOCAL4-GroupTarget | 0.118456 | 9.24908e-06 | 0 | 5.55112e-17 | 2.08167e-17 |
| vmess | P-FOURIER8-GroupTarget | 0.119715 | 7.70165e-06 | 0 | 0 | 7.37257e-18 |

120个保存头的原目标/解析梯度/自动微分复核完整记录于verification/pilot-support-review/head-replay.parquet。最大头梯度=1.35003e-13，最大头目标重放差=0。

## 历史停止、源码交接和计算量口径

路径-only error_packs修订与此前freeze存在交错，独立误差目标重放仅核验数值兼容性，没有把原源码交接缺口追认成无缺口。本复核保留`source_handoff_gap_retained`及全部旧停止。

| path | source_handoff_gap_retained | rows_replayed | new_generation | new_Ridge |
| --- | --- | --- | --- | --- |
| outputs/conditional-mean-bias-20261025/run-01/verification/recovery-1792913573712465400.json | True | 128 | 0 | 0 |
| path | copied_centers | unsaved_centers | prior_unsaved_computation_not_reusable | interrupted_compute_cost_requires_original_stop_ledger |
| --- | --- | --- | --- | --- |
| outputs/conditional-mean-bias-20261025/run-01/kernels/main/f0/shadowsocks/G0/outer/P/58771e7dddcc68182dfb9a80/path-recovery.json | 1 | 15 | True | True |

本固定先导的4,456个已接受逻辑中心应区分为1个认证复制中心与4,455个后续新求解；此前首次批量已经计算16个中心，其中1个成功落盘，另15个未封存不能复用。因此“后续新求解数”不是整轮实际中心求解工作量；首次中断计算的时间保留在旧停止活动账。本复核不据接受端点数扣除已经消耗的计算成本。

P0元数据规模参考：先导C-paired最大3,060连接行、全60角色最大3,403；先导source-flow最大14,341、全轮最大14,479。这些只能解释先导输入规模覆盖，不是严格运行时间上界，也不能据此取消全轮预算安全额。

本脚本报告生成前实测活动14.646秒；包括导入与最终收尾的准确累计消耗见主cost-ledger。本复核不评价正式H分类效力，也不解除完整实验待用户确认的状态。
