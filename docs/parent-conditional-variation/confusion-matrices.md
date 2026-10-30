# PCV1 完整六类混淆与错误流向

行真值、列预测，保留C→U；角色化计数不增加独立访问。

| target | group | arm | true_label | predicted_label | count |
| --- | --- | --- | --- | --- | --- |
| shadowsocks | G0 | PP | 0 | 0 | 16 |
| shadowsocks | G0 | PP | 0 | 1 | 3 |
| shadowsocks | G0 | PP | 0 | 2 | 0 |
| shadowsocks | G0 | PP | 0 | 3 | 1 |
| shadowsocks | G0 | PP | 0 | 4 | 0 |
| shadowsocks | G0 | PP | 0 | 5 | 0 |
| shadowsocks | G0 | PP | 1 | 0 | 1 |
| shadowsocks | G0 | PP | 1 | 1 | 14 |
| shadowsocks | G0 | PP | 1 | 2 | 0 |
| shadowsocks | G0 | PP | 1 | 3 | 5 |
| shadowsocks | G0 | PP | 1 | 4 | 0 |
| shadowsocks | G0 | PP | 1 | 5 | 0 |
| shadowsocks | G0 | PP | 2 | 0 | 0 |
| shadowsocks | G0 | PP | 2 | 1 | 0 |
| shadowsocks | G0 | PP | 2 | 2 | 19 |
| shadowsocks | G0 | PP | 2 | 3 | 0 |
| shadowsocks | G0 | PP | 2 | 4 | 0 |
| shadowsocks | G0 | PP | 2 | 5 | 1 |
| shadowsocks | G0 | PP | 3 | 0 | 0 |
| shadowsocks | G0 | PP | 3 | 1 | 6 |
| shadowsocks | G0 | PP | 3 | 2 | 0 |
| shadowsocks | G0 | PP | 3 | 3 | 14 |
| shadowsocks | G0 | PP | 3 | 4 | 0 |
| shadowsocks | G0 | PP | 3 | 5 | 0 |
| shadowsocks | G0 | PP | 4 | 0 | 0 |
| shadowsocks | G0 | PP | 4 | 1 | 0 |
| shadowsocks | G0 | PP | 4 | 2 | 0 |
| shadowsocks | G0 | PP | 4 | 3 | 0 |
| shadowsocks | G0 | PP | 4 | 4 | 18 |
| shadowsocks | G0 | PP | 4 | 5 | 2 |
| shadowsocks | G0 | PP | 5 | 0 | 1 |
| shadowsocks | G0 | PP | 5 | 1 | 0 |
| shadowsocks | G0 | PP | 5 | 2 | 1 |
| shadowsocks | G0 | PP | 5 | 3 | 0 |
| shadowsocks | G0 | PP | 5 | 4 | 1 |
| shadowsocks | G0 | PP | 5 | 5 | 17 |
| shadowsocks | G0 | PC-LIN | 0 | 0 | 16 |
| shadowsocks | G0 | PC-LIN | 0 | 1 | 3 |
| shadowsocks | G0 | PC-LIN | 0 | 2 | 0 |
| shadowsocks | G0 | PC-LIN | 0 | 3 | 1 |
| shadowsocks | G0 | PC-LIN | 0 | 4 | 0 |
| shadowsocks | G0 | PC-LIN | 0 | 5 | 0 |
| shadowsocks | G0 | PC-LIN | 1 | 0 | 1 |
| shadowsocks | G0 | PC-LIN | 1 | 1 | 15 |
| shadowsocks | G0 | PC-LIN | 1 | 2 | 0 |
| shadowsocks | G0 | PC-LIN | 1 | 3 | 4 |
| shadowsocks | G0 | PC-LIN | 1 | 4 | 0 |
| shadowsocks | G0 | PC-LIN | 1 | 5 | 0 |
| shadowsocks | G0 | PC-LIN | 2 | 0 | 0 |
| shadowsocks | G0 | PC-LIN | 2 | 1 | 0 |
| shadowsocks | G0 | PC-LIN | 2 | 2 | 19 |
| shadowsocks | G0 | PC-LIN | 2 | 3 | 0 |
| shadowsocks | G0 | PC-LIN | 2 | 4 | 0 |
| shadowsocks | G0 | PC-LIN | 2 | 5 | 1 |
| shadowsocks | G0 | PC-LIN | 3 | 0 | 0 |
| shadowsocks | G0 | PC-LIN | 3 | 1 | 5 |
| shadowsocks | G0 | PC-LIN | 3 | 2 | 0 |
| shadowsocks | G0 | PC-LIN | 3 | 3 | 15 |
| shadowsocks | G0 | PC-LIN | 3 | 4 | 0 |
| shadowsocks | G0 | PC-LIN | 3 | 5 | 0 |
| shadowsocks | G0 | PC-LIN | 4 | 0 | 0 |
| shadowsocks | G0 | PC-LIN | 4 | 1 | 0 |
| shadowsocks | G0 | PC-LIN | 4 | 2 | 0 |
| shadowsocks | G0 | PC-LIN | 4 | 3 | 0 |
| shadowsocks | G0 | PC-LIN | 4 | 4 | 17 |
| shadowsocks | G0 | PC-LIN | 4 | 5 | 3 |
| shadowsocks | G0 | PC-LIN | 5 | 0 | 1 |
| shadowsocks | G0 | PC-LIN | 5 | 1 | 0 |
| shadowsocks | G0 | PC-LIN | 5 | 2 | 1 |
| shadowsocks | G0 | PC-LIN | 5 | 3 | 0 |
| shadowsocks | G0 | PC-LIN | 5 | 4 | 1 |
| shadowsocks | G0 | PC-LIN | 5 | 5 | 17 |
| shadowsocks | G0 | PC-LOCAL4 | 0 | 0 | 16 |
| shadowsocks | G0 | PC-LOCAL4 | 0 | 1 | 3 |
| shadowsocks | G0 | PC-LOCAL4 | 0 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 0 | 3 | 1 |
| shadowsocks | G0 | PC-LOCAL4 | 0 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 0 | 5 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 1 | 0 | 1 |
| shadowsocks | G0 | PC-LOCAL4 | 1 | 1 | 15 |
| shadowsocks | G0 | PC-LOCAL4 | 1 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 1 | 3 | 4 |
| shadowsocks | G0 | PC-LOCAL4 | 1 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 1 | 5 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 2 | 0 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 2 | 1 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 2 | 2 | 19 |
| shadowsocks | G0 | PC-LOCAL4 | 2 | 3 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 2 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 2 | 5 | 1 |
| shadowsocks | G0 | PC-LOCAL4 | 3 | 0 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 3 | 1 | 5 |
| shadowsocks | G0 | PC-LOCAL4 | 3 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 3 | 3 | 15 |
| shadowsocks | G0 | PC-LOCAL4 | 3 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 3 | 5 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 4 | 0 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 4 | 1 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 4 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 4 | 3 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 4 | 4 | 17 |
| shadowsocks | G0 | PC-LOCAL4 | 4 | 5 | 3 |
| shadowsocks | G0 | PC-LOCAL4 | 5 | 0 | 1 |
| shadowsocks | G0 | PC-LOCAL4 | 5 | 1 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 5 | 2 | 1 |
| shadowsocks | G0 | PC-LOCAL4 | 5 | 3 | 0 |
| shadowsocks | G0 | PC-LOCAL4 | 5 | 4 | 1 |
| shadowsocks | G0 | PC-LOCAL4 | 5 | 5 | 17 |
| shadowsocks | G0 | PC-FOURIER8 | 0 | 0 | 16 |
| shadowsocks | G0 | PC-FOURIER8 | 0 | 1 | 3 |
| shadowsocks | G0 | PC-FOURIER8 | 0 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 0 | 3 | 1 |
| shadowsocks | G0 | PC-FOURIER8 | 0 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 0 | 5 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 1 | 0 | 1 |
| shadowsocks | G0 | PC-FOURIER8 | 1 | 1 | 14 |
| shadowsocks | G0 | PC-FOURIER8 | 1 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 1 | 3 | 5 |
| shadowsocks | G0 | PC-FOURIER8 | 1 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 1 | 5 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 2 | 0 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 2 | 1 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 2 | 2 | 19 |
| shadowsocks | G0 | PC-FOURIER8 | 2 | 3 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 2 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 2 | 5 | 1 |
| shadowsocks | G0 | PC-FOURIER8 | 3 | 0 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 3 | 1 | 5 |
| shadowsocks | G0 | PC-FOURIER8 | 3 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 3 | 3 | 15 |
| shadowsocks | G0 | PC-FOURIER8 | 3 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 3 | 5 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 4 | 0 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 4 | 1 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 4 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 4 | 3 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 4 | 4 | 17 |
| shadowsocks | G0 | PC-FOURIER8 | 4 | 5 | 3 |
| shadowsocks | G0 | PC-FOURIER8 | 5 | 0 | 1 |
| shadowsocks | G0 | PC-FOURIER8 | 5 | 1 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 5 | 2 | 1 |
| shadowsocks | G0 | PC-FOURIER8 | 5 | 3 | 0 |
| shadowsocks | G0 | PC-FOURIER8 | 5 | 4 | 1 |
| shadowsocks | G0 | PC-FOURIER8 | 5 | 5 | 17 |
| shadowsocks | G0 | PC-LIN-PERM | 0 | 0 | 16 |
| shadowsocks | G0 | PC-LIN-PERM | 0 | 1 | 3 |
| shadowsocks | G0 | PC-LIN-PERM | 0 | 2 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 0 | 3 | 1 |
| shadowsocks | G0 | PC-LIN-PERM | 0 | 4 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 0 | 5 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 1 | 0 | 1 |
| shadowsocks | G0 | PC-LIN-PERM | 1 | 1 | 14 |
| shadowsocks | G0 | PC-LIN-PERM | 1 | 2 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 1 | 3 | 5 |
| shadowsocks | G0 | PC-LIN-PERM | 1 | 4 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 1 | 5 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 2 | 0 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 2 | 1 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 2 | 2 | 19 |
| shadowsocks | G0 | PC-LIN-PERM | 2 | 3 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 2 | 4 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 2 | 5 | 1 |
| shadowsocks | G0 | PC-LIN-PERM | 3 | 0 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 3 | 1 | 6 |
| shadowsocks | G0 | PC-LIN-PERM | 3 | 2 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 3 | 3 | 14 |
| shadowsocks | G0 | PC-LIN-PERM | 3 | 4 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 3 | 5 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 4 | 0 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 4 | 1 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 4 | 2 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 4 | 3 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 4 | 4 | 18 |
| shadowsocks | G0 | PC-LIN-PERM | 4 | 5 | 2 |
| shadowsocks | G0 | PC-LIN-PERM | 5 | 0 | 1 |
| shadowsocks | G0 | PC-LIN-PERM | 5 | 1 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 5 | 2 | 1 |
| shadowsocks | G0 | PC-LIN-PERM | 5 | 3 | 0 |
| shadowsocks | G0 | PC-LIN-PERM | 5 | 4 | 1 |
| shadowsocks | G0 | PC-LIN-PERM | 5 | 5 | 17 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 0 | 0 | 16 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 0 | 1 | 3 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 0 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 0 | 3 | 1 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 0 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 1 | 0 | 1 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 1 | 1 | 14 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 1 | 3 | 5 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 1 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 2 | 0 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 2 | 2 | 19 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 2 | 3 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 2 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 2 | 5 | 1 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 3 | 0 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 3 | 1 | 6 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 3 | 3 | 14 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 3 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 4 | 0 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 4 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 4 | 3 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 4 | 4 | 18 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 4 | 5 | 2 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 5 | 0 | 1 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 5 | 2 | 1 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 5 | 4 | 1 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 5 | 5 | 17 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 0 | 0 | 16 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 0 | 1 | 3 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 0 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 0 | 3 | 1 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 0 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 1 | 0 | 1 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 1 | 1 | 14 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 1 | 3 | 5 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 1 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 2 | 0 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 2 | 2 | 19 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 2 | 3 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 2 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 2 | 5 | 1 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 3 | 0 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 3 | 1 | 6 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 3 | 3 | 14 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 3 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 4 | 0 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 4 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 4 | 3 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 4 | 4 | 18 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 4 | 5 | 2 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 5 | 0 | 1 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 5 | 2 | 1 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 5 | 4 | 1 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 5 | 5 | 17 |
| shadowsocks | G0 | PC-LOCAL4-GT | 0 | 0 | 16 |
| shadowsocks | G0 | PC-LOCAL4-GT | 0 | 1 | 3 |
| shadowsocks | G0 | PC-LOCAL4-GT | 0 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 0 | 3 | 1 |
| shadowsocks | G0 | PC-LOCAL4-GT | 0 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 0 | 5 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 1 | 0 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 1 | 1 | 14 |
| shadowsocks | G0 | PC-LOCAL4-GT | 1 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 1 | 3 | 6 |
| shadowsocks | G0 | PC-LOCAL4-GT | 1 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 1 | 5 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 2 | 0 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 2 | 1 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 2 | 2 | 19 |
| shadowsocks | G0 | PC-LOCAL4-GT | 2 | 3 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 2 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 2 | 5 | 1 |
| shadowsocks | G0 | PC-LOCAL4-GT | 3 | 0 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 3 | 1 | 5 |
| shadowsocks | G0 | PC-LOCAL4-GT | 3 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 3 | 3 | 15 |
| shadowsocks | G0 | PC-LOCAL4-GT | 3 | 4 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 3 | 5 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 4 | 0 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 4 | 1 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 4 | 2 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 4 | 3 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 4 | 4 | 17 |
| shadowsocks | G0 | PC-LOCAL4-GT | 4 | 5 | 3 |
| shadowsocks | G0 | PC-LOCAL4-GT | 5 | 0 | 1 |
| shadowsocks | G0 | PC-LOCAL4-GT | 5 | 1 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 5 | 2 | 1 |
| shadowsocks | G0 | PC-LOCAL4-GT | 5 | 3 | 0 |
| shadowsocks | G0 | PC-LOCAL4-GT | 5 | 4 | 1 |
| shadowsocks | G0 | PC-LOCAL4-GT | 5 | 5 | 17 |
| shadowsocks | G0 | PC-FOURIER8-GT | 0 | 0 | 16 |
| shadowsocks | G0 | PC-FOURIER8-GT | 0 | 1 | 3 |
| shadowsocks | G0 | PC-FOURIER8-GT | 0 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 0 | 3 | 1 |
| shadowsocks | G0 | PC-FOURIER8-GT | 0 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 0 | 5 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 1 | 0 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 1 | 1 | 14 |
| shadowsocks | G0 | PC-FOURIER8-GT | 1 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 1 | 3 | 6 |
| shadowsocks | G0 | PC-FOURIER8-GT | 1 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 1 | 5 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 2 | 0 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 2 | 1 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 2 | 2 | 19 |
| shadowsocks | G0 | PC-FOURIER8-GT | 2 | 3 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 2 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 2 | 5 | 1 |
| shadowsocks | G0 | PC-FOURIER8-GT | 3 | 0 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 3 | 1 | 6 |
| shadowsocks | G0 | PC-FOURIER8-GT | 3 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 3 | 3 | 14 |
| shadowsocks | G0 | PC-FOURIER8-GT | 3 | 4 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 3 | 5 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 4 | 0 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 4 | 1 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 4 | 2 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 4 | 3 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 4 | 4 | 17 |
| shadowsocks | G0 | PC-FOURIER8-GT | 4 | 5 | 3 |
| shadowsocks | G0 | PC-FOURIER8-GT | 5 | 0 | 1 |
| shadowsocks | G0 | PC-FOURIER8-GT | 5 | 1 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 5 | 2 | 1 |
| shadowsocks | G0 | PC-FOURIER8-GT | 5 | 3 | 0 |
| shadowsocks | G0 | PC-FOURIER8-GT | 5 | 4 | 1 |
| shadowsocks | G0 | PC-FOURIER8-GT | 5 | 5 | 17 |
| shadowsocks | G0 | RR | 0 | 0 | 16 |
| shadowsocks | G0 | RR | 0 | 1 | 3 |
| shadowsocks | G0 | RR | 0 | 2 | 0 |
| shadowsocks | G0 | RR | 0 | 3 | 0 |
| shadowsocks | G0 | RR | 0 | 4 | 0 |
| shadowsocks | G0 | RR | 0 | 5 | 1 |
| shadowsocks | G0 | RR | 1 | 0 | 0 |
| shadowsocks | G0 | RR | 1 | 1 | 15 |
| shadowsocks | G0 | RR | 1 | 2 | 0 |
| shadowsocks | G0 | RR | 1 | 3 | 4 |
| shadowsocks | G0 | RR | 1 | 4 | 0 |
| shadowsocks | G0 | RR | 1 | 5 | 1 |
| shadowsocks | G0 | RR | 2 | 0 | 1 |
| shadowsocks | G0 | RR | 2 | 1 | 0 |
| shadowsocks | G0 | RR | 2 | 2 | 18 |
| shadowsocks | G0 | RR | 2 | 3 | 0 |
| shadowsocks | G0 | RR | 2 | 4 | 0 |
| shadowsocks | G0 | RR | 2 | 5 | 1 |
| shadowsocks | G0 | RR | 3 | 0 | 0 |
| shadowsocks | G0 | RR | 3 | 1 | 5 |
| shadowsocks | G0 | RR | 3 | 2 | 0 |
| shadowsocks | G0 | RR | 3 | 3 | 14 |
| shadowsocks | G0 | RR | 3 | 4 | 1 |
| shadowsocks | G0 | RR | 3 | 5 | 0 |
| shadowsocks | G0 | RR | 4 | 0 | 0 |
| shadowsocks | G0 | RR | 4 | 1 | 0 |
| shadowsocks | G0 | RR | 4 | 2 | 0 |
| shadowsocks | G0 | RR | 4 | 3 | 0 |
| shadowsocks | G0 | RR | 4 | 4 | 19 |
| shadowsocks | G0 | RR | 4 | 5 | 1 |
| shadowsocks | G0 | RR | 5 | 0 | 1 |
| shadowsocks | G0 | RR | 5 | 1 | 0 |
| shadowsocks | G0 | RR | 5 | 2 | 1 |
| shadowsocks | G0 | RR | 5 | 3 | 0 |
| shadowsocks | G0 | RR | 5 | 4 | 0 |
| shadowsocks | G0 | RR | 5 | 5 | 18 |
| shadowsocks | G0 | S | 0 | 0 | 17 |
| shadowsocks | G0 | S | 0 | 1 | 2 |
| shadowsocks | G0 | S | 0 | 2 | 0 |
| shadowsocks | G0 | S | 0 | 3 | 0 |
| shadowsocks | G0 | S | 0 | 4 | 0 |
| shadowsocks | G0 | S | 0 | 5 | 1 |
| shadowsocks | G0 | S | 1 | 0 | 1 |
| shadowsocks | G0 | S | 1 | 1 | 17 |
| shadowsocks | G0 | S | 1 | 2 | 0 |
| shadowsocks | G0 | S | 1 | 3 | 1 |
| shadowsocks | G0 | S | 1 | 4 | 1 |
| shadowsocks | G0 | S | 1 | 5 | 0 |
| shadowsocks | G0 | S | 2 | 0 | 2 |
| shadowsocks | G0 | S | 2 | 1 | 0 |
| shadowsocks | G0 | S | 2 | 2 | 16 |
| shadowsocks | G0 | S | 2 | 3 | 0 |
| shadowsocks | G0 | S | 2 | 4 | 0 |
| shadowsocks | G0 | S | 2 | 5 | 2 |
| shadowsocks | G0 | S | 3 | 0 | 1 |
| shadowsocks | G0 | S | 3 | 1 | 4 |
| shadowsocks | G0 | S | 3 | 2 | 0 |
| shadowsocks | G0 | S | 3 | 3 | 15 |
| shadowsocks | G0 | S | 3 | 4 | 0 |
| shadowsocks | G0 | S | 3 | 5 | 0 |
| shadowsocks | G0 | S | 4 | 0 | 0 |
| shadowsocks | G0 | S | 4 | 1 | 0 |
| shadowsocks | G0 | S | 4 | 2 | 0 |
| shadowsocks | G0 | S | 4 | 3 | 2 |
| shadowsocks | G0 | S | 4 | 4 | 16 |
| shadowsocks | G0 | S | 4 | 5 | 2 |
| shadowsocks | G0 | S | 5 | 0 | 0 |
| shadowsocks | G0 | S | 5 | 1 | 0 |
| shadowsocks | G0 | S | 5 | 2 | 1 |
| shadowsocks | G0 | S | 5 | 3 | 0 |
| shadowsocks | G0 | S | 5 | 4 | 0 |
| shadowsocks | G0 | S | 5 | 5 | 19 |
| shadowsocks | G0 | L-P | 0 | 0 | 17 |
| shadowsocks | G0 | L-P | 0 | 1 | 2 |
| shadowsocks | G0 | L-P | 0 | 2 | 0 |
| shadowsocks | G0 | L-P | 0 | 3 | 0 |
| shadowsocks | G0 | L-P | 0 | 4 | 0 |
| shadowsocks | G0 | L-P | 0 | 5 | 1 |
| shadowsocks | G0 | L-P | 1 | 0 | 0 |
| shadowsocks | G0 | L-P | 1 | 1 | 18 |
| shadowsocks | G0 | L-P | 1 | 2 | 0 |
| shadowsocks | G0 | L-P | 1 | 3 | 2 |
| shadowsocks | G0 | L-P | 1 | 4 | 0 |
| shadowsocks | G0 | L-P | 1 | 5 | 0 |
| shadowsocks | G0 | L-P | 2 | 0 | 2 |
| shadowsocks | G0 | L-P | 2 | 1 | 0 |
| shadowsocks | G0 | L-P | 2 | 2 | 16 |
| shadowsocks | G0 | L-P | 2 | 3 | 0 |
| shadowsocks | G0 | L-P | 2 | 4 | 0 |
| shadowsocks | G0 | L-P | 2 | 5 | 2 |
| shadowsocks | G0 | L-P | 3 | 0 | 0 |
| shadowsocks | G0 | L-P | 3 | 1 | 5 |
| shadowsocks | G0 | L-P | 3 | 2 | 0 |
| shadowsocks | G0 | L-P | 3 | 3 | 15 |
| shadowsocks | G0 | L-P | 3 | 4 | 0 |
| shadowsocks | G0 | L-P | 3 | 5 | 0 |
| shadowsocks | G0 | L-P | 4 | 0 | 0 |
| shadowsocks | G0 | L-P | 4 | 1 | 0 |
| shadowsocks | G0 | L-P | 4 | 2 | 0 |
| shadowsocks | G0 | L-P | 4 | 3 | 1 |
| shadowsocks | G0 | L-P | 4 | 4 | 17 |
| shadowsocks | G0 | L-P | 4 | 5 | 2 |
| shadowsocks | G0 | L-P | 5 | 0 | 0 |
| shadowsocks | G0 | L-P | 5 | 1 | 0 |
| shadowsocks | G0 | L-P | 5 | 2 | 1 |
| shadowsocks | G0 | L-P | 5 | 3 | 0 |
| shadowsocks | G0 | L-P | 5 | 4 | 0 |
| shadowsocks | G0 | L-P | 5 | 5 | 19 |
| shadowsocks | G1 | PP | 0 | 0 | 13 |
| shadowsocks | G1 | PP | 0 | 1 | 4 |
| shadowsocks | G1 | PP | 0 | 2 | 1 |
| shadowsocks | G1 | PP | 0 | 3 | 2 |
| shadowsocks | G1 | PP | 0 | 4 | 0 |
| shadowsocks | G1 | PP | 0 | 5 | 0 |
| shadowsocks | G1 | PP | 1 | 0 | 1 |
| shadowsocks | G1 | PP | 1 | 1 | 16 |
| shadowsocks | G1 | PP | 1 | 2 | 0 |
| shadowsocks | G1 | PP | 1 | 3 | 2 |
| shadowsocks | G1 | PP | 1 | 4 | 1 |
| shadowsocks | G1 | PP | 1 | 5 | 0 |
| shadowsocks | G1 | PP | 2 | 0 | 1 |
| shadowsocks | G1 | PP | 2 | 1 | 0 |
| shadowsocks | G1 | PP | 2 | 2 | 18 |
| shadowsocks | G1 | PP | 2 | 3 | 1 |
| shadowsocks | G1 | PP | 2 | 4 | 0 |
| shadowsocks | G1 | PP | 2 | 5 | 0 |
| shadowsocks | G1 | PP | 3 | 0 | 0 |
| shadowsocks | G1 | PP | 3 | 1 | 13 |
| shadowsocks | G1 | PP | 3 | 2 | 0 |
| shadowsocks | G1 | PP | 3 | 3 | 7 |
| shadowsocks | G1 | PP | 3 | 4 | 0 |
| shadowsocks | G1 | PP | 3 | 5 | 0 |
| shadowsocks | G1 | PP | 4 | 0 | 0 |
| shadowsocks | G1 | PP | 4 | 1 | 0 |
| shadowsocks | G1 | PP | 4 | 2 | 0 |
| shadowsocks | G1 | PP | 4 | 3 | 0 |
| shadowsocks | G1 | PP | 4 | 4 | 19 |
| shadowsocks | G1 | PP | 4 | 5 | 1 |
| shadowsocks | G1 | PP | 5 | 0 | 0 |
| shadowsocks | G1 | PP | 5 | 1 | 0 |
| shadowsocks | G1 | PP | 5 | 2 | 1 |
| shadowsocks | G1 | PP | 5 | 3 | 0 |
| shadowsocks | G1 | PP | 5 | 4 | 0 |
| shadowsocks | G1 | PP | 5 | 5 | 19 |
| shadowsocks | G1 | PC-LIN | 0 | 0 | 13 |
| shadowsocks | G1 | PC-LIN | 0 | 1 | 4 |
| shadowsocks | G1 | PC-LIN | 0 | 2 | 1 |
| shadowsocks | G1 | PC-LIN | 0 | 3 | 2 |
| shadowsocks | G1 | PC-LIN | 0 | 4 | 0 |
| shadowsocks | G1 | PC-LIN | 0 | 5 | 0 |
| shadowsocks | G1 | PC-LIN | 1 | 0 | 1 |
| shadowsocks | G1 | PC-LIN | 1 | 1 | 16 |
| shadowsocks | G1 | PC-LIN | 1 | 2 | 0 |
| shadowsocks | G1 | PC-LIN | 1 | 3 | 2 |
| shadowsocks | G1 | PC-LIN | 1 | 4 | 1 |
| shadowsocks | G1 | PC-LIN | 1 | 5 | 0 |
| shadowsocks | G1 | PC-LIN | 2 | 0 | 1 |
| shadowsocks | G1 | PC-LIN | 2 | 1 | 0 |
| shadowsocks | G1 | PC-LIN | 2 | 2 | 18 |
| shadowsocks | G1 | PC-LIN | 2 | 3 | 1 |
| shadowsocks | G1 | PC-LIN | 2 | 4 | 0 |
| shadowsocks | G1 | PC-LIN | 2 | 5 | 0 |
| shadowsocks | G1 | PC-LIN | 3 | 0 | 0 |
| shadowsocks | G1 | PC-LIN | 3 | 1 | 13 |
| shadowsocks | G1 | PC-LIN | 3 | 2 | 0 |
| shadowsocks | G1 | PC-LIN | 3 | 3 | 7 |
| shadowsocks | G1 | PC-LIN | 3 | 4 | 0 |
| shadowsocks | G1 | PC-LIN | 3 | 5 | 0 |
| shadowsocks | G1 | PC-LIN | 4 | 0 | 0 |
| shadowsocks | G1 | PC-LIN | 4 | 1 | 0 |
| shadowsocks | G1 | PC-LIN | 4 | 2 | 0 |
| shadowsocks | G1 | PC-LIN | 4 | 3 | 0 |
| shadowsocks | G1 | PC-LIN | 4 | 4 | 19 |
| shadowsocks | G1 | PC-LIN | 4 | 5 | 1 |
| shadowsocks | G1 | PC-LIN | 5 | 0 | 0 |
| shadowsocks | G1 | PC-LIN | 5 | 1 | 0 |
| shadowsocks | G1 | PC-LIN | 5 | 2 | 1 |
| shadowsocks | G1 | PC-LIN | 5 | 3 | 0 |
| shadowsocks | G1 | PC-LIN | 5 | 4 | 0 |
| shadowsocks | G1 | PC-LIN | 5 | 5 | 19 |
| shadowsocks | G1 | PC-LOCAL4 | 0 | 0 | 13 |
| shadowsocks | G1 | PC-LOCAL4 | 0 | 1 | 4 |
| shadowsocks | G1 | PC-LOCAL4 | 0 | 2 | 1 |
| shadowsocks | G1 | PC-LOCAL4 | 0 | 3 | 2 |
| shadowsocks | G1 | PC-LOCAL4 | 0 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 0 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 1 | 0 | 1 |
| shadowsocks | G1 | PC-LOCAL4 | 1 | 1 | 16 |
| shadowsocks | G1 | PC-LOCAL4 | 1 | 2 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 1 | 3 | 2 |
| shadowsocks | G1 | PC-LOCAL4 | 1 | 4 | 1 |
| shadowsocks | G1 | PC-LOCAL4 | 1 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 2 | 0 | 1 |
| shadowsocks | G1 | PC-LOCAL4 | 2 | 1 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 2 | 2 | 18 |
| shadowsocks | G1 | PC-LOCAL4 | 2 | 3 | 1 |
| shadowsocks | G1 | PC-LOCAL4 | 2 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 2 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 3 | 0 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 3 | 1 | 13 |
| shadowsocks | G1 | PC-LOCAL4 | 3 | 2 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 3 | 3 | 7 |
| shadowsocks | G1 | PC-LOCAL4 | 3 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 3 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 4 | 0 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 4 | 1 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 4 | 2 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 4 | 3 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 4 | 4 | 19 |
| shadowsocks | G1 | PC-LOCAL4 | 4 | 5 | 1 |
| shadowsocks | G1 | PC-LOCAL4 | 5 | 0 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 5 | 1 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 5 | 2 | 1 |
| shadowsocks | G1 | PC-LOCAL4 | 5 | 3 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 5 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4 | 5 | 5 | 19 |
| shadowsocks | G1 | PC-FOURIER8 | 0 | 0 | 13 |
| shadowsocks | G1 | PC-FOURIER8 | 0 | 1 | 4 |
| shadowsocks | G1 | PC-FOURIER8 | 0 | 2 | 1 |
| shadowsocks | G1 | PC-FOURIER8 | 0 | 3 | 2 |
| shadowsocks | G1 | PC-FOURIER8 | 0 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 0 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 1 | 0 | 1 |
| shadowsocks | G1 | PC-FOURIER8 | 1 | 1 | 16 |
| shadowsocks | G1 | PC-FOURIER8 | 1 | 2 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 1 | 3 | 2 |
| shadowsocks | G1 | PC-FOURIER8 | 1 | 4 | 1 |
| shadowsocks | G1 | PC-FOURIER8 | 1 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 2 | 0 | 1 |
| shadowsocks | G1 | PC-FOURIER8 | 2 | 1 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 2 | 2 | 18 |
| shadowsocks | G1 | PC-FOURIER8 | 2 | 3 | 1 |
| shadowsocks | G1 | PC-FOURIER8 | 2 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 2 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 3 | 0 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 3 | 1 | 13 |
| shadowsocks | G1 | PC-FOURIER8 | 3 | 2 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 3 | 3 | 7 |
| shadowsocks | G1 | PC-FOURIER8 | 3 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 3 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 4 | 0 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 4 | 1 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 4 | 2 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 4 | 3 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 4 | 4 | 19 |
| shadowsocks | G1 | PC-FOURIER8 | 4 | 5 | 1 |
| shadowsocks | G1 | PC-FOURIER8 | 5 | 0 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 5 | 1 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 5 | 2 | 1 |
| shadowsocks | G1 | PC-FOURIER8 | 5 | 3 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 5 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8 | 5 | 5 | 19 |
| shadowsocks | G1 | PC-LIN-PERM | 0 | 0 | 13 |
| shadowsocks | G1 | PC-LIN-PERM | 0 | 1 | 4 |
| shadowsocks | G1 | PC-LIN-PERM | 0 | 2 | 1 |
| shadowsocks | G1 | PC-LIN-PERM | 0 | 3 | 2 |
| shadowsocks | G1 | PC-LIN-PERM | 0 | 4 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 0 | 5 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 1 | 0 | 1 |
| shadowsocks | G1 | PC-LIN-PERM | 1 | 1 | 16 |
| shadowsocks | G1 | PC-LIN-PERM | 1 | 2 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 1 | 3 | 2 |
| shadowsocks | G1 | PC-LIN-PERM | 1 | 4 | 1 |
| shadowsocks | G1 | PC-LIN-PERM | 1 | 5 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 2 | 0 | 1 |
| shadowsocks | G1 | PC-LIN-PERM | 2 | 1 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 2 | 2 | 18 |
| shadowsocks | G1 | PC-LIN-PERM | 2 | 3 | 1 |
| shadowsocks | G1 | PC-LIN-PERM | 2 | 4 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 2 | 5 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 3 | 0 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 3 | 1 | 12 |
| shadowsocks | G1 | PC-LIN-PERM | 3 | 2 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 3 | 3 | 8 |
| shadowsocks | G1 | PC-LIN-PERM | 3 | 4 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 3 | 5 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 4 | 0 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 4 | 1 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 4 | 2 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 4 | 3 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 4 | 4 | 19 |
| shadowsocks | G1 | PC-LIN-PERM | 4 | 5 | 1 |
| shadowsocks | G1 | PC-LIN-PERM | 5 | 0 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 5 | 1 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 5 | 2 | 1 |
| shadowsocks | G1 | PC-LIN-PERM | 5 | 3 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 5 | 4 | 0 |
| shadowsocks | G1 | PC-LIN-PERM | 5 | 5 | 19 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 0 | 0 | 13 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 0 | 1 | 4 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 0 | 2 | 1 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 0 | 3 | 2 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 0 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 1 | 0 | 1 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 1 | 1 | 16 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 1 | 3 | 2 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 1 | 4 | 1 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 2 | 0 | 1 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 2 | 2 | 18 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 2 | 3 | 1 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 2 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 2 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 3 | 0 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 3 | 1 | 12 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 3 | 3 | 8 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 3 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 4 | 0 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 4 | 2 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 4 | 3 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 4 | 4 | 19 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 4 | 5 | 1 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 5 | 0 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 5 | 2 | 1 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 5 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 5 | 5 | 19 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 0 | 0 | 13 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 0 | 1 | 4 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 0 | 2 | 1 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 0 | 3 | 2 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 0 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 1 | 0 | 1 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 1 | 1 | 16 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 1 | 3 | 2 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 1 | 4 | 1 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 2 | 0 | 1 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 2 | 2 | 18 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 2 | 3 | 1 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 2 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 2 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 3 | 0 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 3 | 1 | 12 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 3 | 3 | 8 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 3 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 4 | 0 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 4 | 2 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 4 | 3 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 4 | 4 | 19 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 4 | 5 | 1 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 5 | 0 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 5 | 2 | 1 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 5 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 5 | 5 | 19 |
| shadowsocks | G1 | PC-LOCAL4-GT | 0 | 0 | 13 |
| shadowsocks | G1 | PC-LOCAL4-GT | 0 | 1 | 4 |
| shadowsocks | G1 | PC-LOCAL4-GT | 0 | 2 | 1 |
| shadowsocks | G1 | PC-LOCAL4-GT | 0 | 3 | 2 |
| shadowsocks | G1 | PC-LOCAL4-GT | 0 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 0 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 1 | 0 | 1 |
| shadowsocks | G1 | PC-LOCAL4-GT | 1 | 1 | 16 |
| shadowsocks | G1 | PC-LOCAL4-GT | 1 | 2 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 1 | 3 | 2 |
| shadowsocks | G1 | PC-LOCAL4-GT | 1 | 4 | 1 |
| shadowsocks | G1 | PC-LOCAL4-GT | 1 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 2 | 0 | 1 |
| shadowsocks | G1 | PC-LOCAL4-GT | 2 | 1 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 2 | 2 | 18 |
| shadowsocks | G1 | PC-LOCAL4-GT | 2 | 3 | 1 |
| shadowsocks | G1 | PC-LOCAL4-GT | 2 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 2 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 3 | 0 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 3 | 1 | 13 |
| shadowsocks | G1 | PC-LOCAL4-GT | 3 | 2 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 3 | 3 | 7 |
| shadowsocks | G1 | PC-LOCAL4-GT | 3 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 3 | 5 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 4 | 0 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 4 | 1 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 4 | 2 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 4 | 3 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 4 | 4 | 19 |
| shadowsocks | G1 | PC-LOCAL4-GT | 4 | 5 | 1 |
| shadowsocks | G1 | PC-LOCAL4-GT | 5 | 0 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 5 | 1 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 5 | 2 | 1 |
| shadowsocks | G1 | PC-LOCAL4-GT | 5 | 3 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 5 | 4 | 0 |
| shadowsocks | G1 | PC-LOCAL4-GT | 5 | 5 | 19 |
| shadowsocks | G1 | PC-FOURIER8-GT | 0 | 0 | 13 |
| shadowsocks | G1 | PC-FOURIER8-GT | 0 | 1 | 4 |
| shadowsocks | G1 | PC-FOURIER8-GT | 0 | 2 | 1 |
| shadowsocks | G1 | PC-FOURIER8-GT | 0 | 3 | 2 |
| shadowsocks | G1 | PC-FOURIER8-GT | 0 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 0 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 1 | 0 | 1 |
| shadowsocks | G1 | PC-FOURIER8-GT | 1 | 1 | 16 |
| shadowsocks | G1 | PC-FOURIER8-GT | 1 | 2 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 1 | 3 | 2 |
| shadowsocks | G1 | PC-FOURIER8-GT | 1 | 4 | 1 |
| shadowsocks | G1 | PC-FOURIER8-GT | 1 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 2 | 0 | 1 |
| shadowsocks | G1 | PC-FOURIER8-GT | 2 | 1 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 2 | 2 | 18 |
| shadowsocks | G1 | PC-FOURIER8-GT | 2 | 3 | 1 |
| shadowsocks | G1 | PC-FOURIER8-GT | 2 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 2 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 3 | 0 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 3 | 1 | 13 |
| shadowsocks | G1 | PC-FOURIER8-GT | 3 | 2 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 3 | 3 | 7 |
| shadowsocks | G1 | PC-FOURIER8-GT | 3 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 3 | 5 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 4 | 0 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 4 | 1 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 4 | 2 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 4 | 3 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 4 | 4 | 19 |
| shadowsocks | G1 | PC-FOURIER8-GT | 4 | 5 | 1 |
| shadowsocks | G1 | PC-FOURIER8-GT | 5 | 0 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 5 | 1 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 5 | 2 | 1 |
| shadowsocks | G1 | PC-FOURIER8-GT | 5 | 3 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 5 | 4 | 0 |
| shadowsocks | G1 | PC-FOURIER8-GT | 5 | 5 | 19 |
| shadowsocks | G1 | RR | 0 | 0 | 16 |
| shadowsocks | G1 | RR | 0 | 1 | 4 |
| shadowsocks | G1 | RR | 0 | 2 | 0 |
| shadowsocks | G1 | RR | 0 | 3 | 0 |
| shadowsocks | G1 | RR | 0 | 4 | 0 |
| shadowsocks | G1 | RR | 0 | 5 | 0 |
| shadowsocks | G1 | RR | 1 | 0 | 0 |
| shadowsocks | G1 | RR | 1 | 1 | 17 |
| shadowsocks | G1 | RR | 1 | 2 | 0 |
| shadowsocks | G1 | RR | 1 | 3 | 2 |
| shadowsocks | G1 | RR | 1 | 4 | 1 |
| shadowsocks | G1 | RR | 1 | 5 | 0 |
| shadowsocks | G1 | RR | 2 | 0 | 1 |
| shadowsocks | G1 | RR | 2 | 1 | 0 |
| shadowsocks | G1 | RR | 2 | 2 | 19 |
| shadowsocks | G1 | RR | 2 | 3 | 0 |
| shadowsocks | G1 | RR | 2 | 4 | 0 |
| shadowsocks | G1 | RR | 2 | 5 | 0 |
| shadowsocks | G1 | RR | 3 | 0 | 0 |
| shadowsocks | G1 | RR | 3 | 1 | 7 |
| shadowsocks | G1 | RR | 3 | 2 | 0 |
| shadowsocks | G1 | RR | 3 | 3 | 13 |
| shadowsocks | G1 | RR | 3 | 4 | 0 |
| shadowsocks | G1 | RR | 3 | 5 | 0 |
| shadowsocks | G1 | RR | 4 | 0 | 0 |
| shadowsocks | G1 | RR | 4 | 1 | 0 |
| shadowsocks | G1 | RR | 4 | 2 | 0 |
| shadowsocks | G1 | RR | 4 | 3 | 0 |
| shadowsocks | G1 | RR | 4 | 4 | 19 |
| shadowsocks | G1 | RR | 4 | 5 | 1 |
| shadowsocks | G1 | RR | 5 | 0 | 0 |
| shadowsocks | G1 | RR | 5 | 1 | 0 |
| shadowsocks | G1 | RR | 5 | 2 | 1 |
| shadowsocks | G1 | RR | 5 | 3 | 0 |
| shadowsocks | G1 | RR | 5 | 4 | 0 |
| shadowsocks | G1 | RR | 5 | 5 | 19 |
| shadowsocks | G1 | S | 0 | 0 | 17 |
| shadowsocks | G1 | S | 0 | 1 | 1 |
| shadowsocks | G1 | S | 0 | 2 | 1 |
| shadowsocks | G1 | S | 0 | 3 | 0 |
| shadowsocks | G1 | S | 0 | 4 | 0 |
| shadowsocks | G1 | S | 0 | 5 | 1 |
| shadowsocks | G1 | S | 1 | 0 | 1 |
| shadowsocks | G1 | S | 1 | 1 | 16 |
| shadowsocks | G1 | S | 1 | 2 | 0 |
| shadowsocks | G1 | S | 1 | 3 | 1 |
| shadowsocks | G1 | S | 1 | 4 | 2 |
| shadowsocks | G1 | S | 1 | 5 | 0 |
| shadowsocks | G1 | S | 2 | 0 | 1 |
| shadowsocks | G1 | S | 2 | 1 | 0 |
| shadowsocks | G1 | S | 2 | 2 | 18 |
| shadowsocks | G1 | S | 2 | 3 | 0 |
| shadowsocks | G1 | S | 2 | 4 | 0 |
| shadowsocks | G1 | S | 2 | 5 | 1 |
| shadowsocks | G1 | S | 3 | 0 | 0 |
| shadowsocks | G1 | S | 3 | 1 | 9 |
| shadowsocks | G1 | S | 3 | 2 | 0 |
| shadowsocks | G1 | S | 3 | 3 | 11 |
| shadowsocks | G1 | S | 3 | 4 | 0 |
| shadowsocks | G1 | S | 3 | 5 | 0 |
| shadowsocks | G1 | S | 4 | 0 | 0 |
| shadowsocks | G1 | S | 4 | 1 | 0 |
| shadowsocks | G1 | S | 4 | 2 | 0 |
| shadowsocks | G1 | S | 4 | 3 | 1 |
| shadowsocks | G1 | S | 4 | 4 | 18 |
| shadowsocks | G1 | S | 4 | 5 | 1 |
| shadowsocks | G1 | S | 5 | 0 | 0 |
| shadowsocks | G1 | S | 5 | 1 | 0 |
| shadowsocks | G1 | S | 5 | 2 | 0 |
| shadowsocks | G1 | S | 5 | 3 | 0 |
| shadowsocks | G1 | S | 5 | 4 | 0 |
| shadowsocks | G1 | S | 5 | 5 | 20 |
| shadowsocks | G1 | L-P | 0 | 0 | 17 |
| shadowsocks | G1 | L-P | 0 | 1 | 1 |
| shadowsocks | G1 | L-P | 0 | 2 | 0 |
| shadowsocks | G1 | L-P | 0 | 3 | 1 |
| shadowsocks | G1 | L-P | 0 | 4 | 0 |
| shadowsocks | G1 | L-P | 0 | 5 | 1 |
| shadowsocks | G1 | L-P | 1 | 0 | 0 |
| shadowsocks | G1 | L-P | 1 | 1 | 18 |
| shadowsocks | G1 | L-P | 1 | 2 | 0 |
| shadowsocks | G1 | L-P | 1 | 3 | 1 |
| shadowsocks | G1 | L-P | 1 | 4 | 1 |
| shadowsocks | G1 | L-P | 1 | 5 | 0 |
| shadowsocks | G1 | L-P | 2 | 0 | 1 |
| shadowsocks | G1 | L-P | 2 | 1 | 0 |
| shadowsocks | G1 | L-P | 2 | 2 | 18 |
| shadowsocks | G1 | L-P | 2 | 3 | 0 |
| shadowsocks | G1 | L-P | 2 | 4 | 0 |
| shadowsocks | G1 | L-P | 2 | 5 | 1 |
| shadowsocks | G1 | L-P | 3 | 0 | 0 |
| shadowsocks | G1 | L-P | 3 | 1 | 7 |
| shadowsocks | G1 | L-P | 3 | 2 | 0 |
| shadowsocks | G1 | L-P | 3 | 3 | 13 |
| shadowsocks | G1 | L-P | 3 | 4 | 0 |
| shadowsocks | G1 | L-P | 3 | 5 | 0 |
| shadowsocks | G1 | L-P | 4 | 0 | 0 |
| shadowsocks | G1 | L-P | 4 | 1 | 0 |
| shadowsocks | G1 | L-P | 4 | 2 | 0 |
| shadowsocks | G1 | L-P | 4 | 3 | 0 |
| shadowsocks | G1 | L-P | 4 | 4 | 19 |
| shadowsocks | G1 | L-P | 4 | 5 | 1 |
| shadowsocks | G1 | L-P | 5 | 0 | 0 |
| shadowsocks | G1 | L-P | 5 | 1 | 0 |
| shadowsocks | G1 | L-P | 5 | 2 | 0 |
| shadowsocks | G1 | L-P | 5 | 3 | 0 |
| shadowsocks | G1 | L-P | 5 | 4 | 1 |
| shadowsocks | G1 | L-P | 5 | 5 | 19 |
| shadowsocks | G2 | PP | 0 | 0 | 16 |
| shadowsocks | G2 | PP | 0 | 1 | 0 |
| shadowsocks | G2 | PP | 0 | 2 | 0 |
| shadowsocks | G2 | PP | 0 | 3 | 3 |
| shadowsocks | G2 | PP | 0 | 4 | 1 |
| shadowsocks | G2 | PP | 0 | 5 | 0 |
| shadowsocks | G2 | PP | 1 | 0 | 1 |
| shadowsocks | G2 | PP | 1 | 1 | 8 |
| shadowsocks | G2 | PP | 1 | 2 | 0 |
| shadowsocks | G2 | PP | 1 | 3 | 10 |
| shadowsocks | G2 | PP | 1 | 4 | 1 |
| shadowsocks | G2 | PP | 1 | 5 | 0 |
| shadowsocks | G2 | PP | 2 | 0 | 1 |
| shadowsocks | G2 | PP | 2 | 1 | 0 |
| shadowsocks | G2 | PP | 2 | 2 | 19 |
| shadowsocks | G2 | PP | 2 | 3 | 0 |
| shadowsocks | G2 | PP | 2 | 4 | 0 |
| shadowsocks | G2 | PP | 2 | 5 | 0 |
| shadowsocks | G2 | PP | 3 | 0 | 2 |
| shadowsocks | G2 | PP | 3 | 1 | 3 |
| shadowsocks | G2 | PP | 3 | 2 | 0 |
| shadowsocks | G2 | PP | 3 | 3 | 15 |
| shadowsocks | G2 | PP | 3 | 4 | 0 |
| shadowsocks | G2 | PP | 3 | 5 | 0 |
| shadowsocks | G2 | PP | 4 | 0 | 0 |
| shadowsocks | G2 | PP | 4 | 1 | 0 |
| shadowsocks | G2 | PP | 4 | 2 | 0 |
| shadowsocks | G2 | PP | 4 | 3 | 0 |
| shadowsocks | G2 | PP | 4 | 4 | 19 |
| shadowsocks | G2 | PP | 4 | 5 | 1 |
| shadowsocks | G2 | PP | 5 | 0 | 1 |
| shadowsocks | G2 | PP | 5 | 1 | 0 |
| shadowsocks | G2 | PP | 5 | 2 | 0 |
| shadowsocks | G2 | PP | 5 | 3 | 0 |
| shadowsocks | G2 | PP | 5 | 4 | 7 |
| shadowsocks | G2 | PP | 5 | 5 | 12 |
| shadowsocks | G2 | PC-LIN | 0 | 0 | 15 |
| shadowsocks | G2 | PC-LIN | 0 | 1 | 0 |
| shadowsocks | G2 | PC-LIN | 0 | 2 | 0 |
| shadowsocks | G2 | PC-LIN | 0 | 3 | 3 |
| shadowsocks | G2 | PC-LIN | 0 | 4 | 2 |
| shadowsocks | G2 | PC-LIN | 0 | 5 | 0 |
| shadowsocks | G2 | PC-LIN | 1 | 0 | 1 |
| shadowsocks | G2 | PC-LIN | 1 | 1 | 9 |
| shadowsocks | G2 | PC-LIN | 1 | 2 | 0 |
| shadowsocks | G2 | PC-LIN | 1 | 3 | 9 |
| shadowsocks | G2 | PC-LIN | 1 | 4 | 1 |
| shadowsocks | G2 | PC-LIN | 1 | 5 | 0 |
| shadowsocks | G2 | PC-LIN | 2 | 0 | 1 |
| shadowsocks | G2 | PC-LIN | 2 | 1 | 0 |
| shadowsocks | G2 | PC-LIN | 2 | 2 | 19 |
| shadowsocks | G2 | PC-LIN | 2 | 3 | 0 |
| shadowsocks | G2 | PC-LIN | 2 | 4 | 0 |
| shadowsocks | G2 | PC-LIN | 2 | 5 | 0 |
| shadowsocks | G2 | PC-LIN | 3 | 0 | 2 |
| shadowsocks | G2 | PC-LIN | 3 | 1 | 3 |
| shadowsocks | G2 | PC-LIN | 3 | 2 | 0 |
| shadowsocks | G2 | PC-LIN | 3 | 3 | 15 |
| shadowsocks | G2 | PC-LIN | 3 | 4 | 0 |
| shadowsocks | G2 | PC-LIN | 3 | 5 | 0 |
| shadowsocks | G2 | PC-LIN | 4 | 0 | 0 |
| shadowsocks | G2 | PC-LIN | 4 | 1 | 0 |
| shadowsocks | G2 | PC-LIN | 4 | 2 | 0 |
| shadowsocks | G2 | PC-LIN | 4 | 3 | 0 |
| shadowsocks | G2 | PC-LIN | 4 | 4 | 19 |
| shadowsocks | G2 | PC-LIN | 4 | 5 | 1 |
| shadowsocks | G2 | PC-LIN | 5 | 0 | 1 |
| shadowsocks | G2 | PC-LIN | 5 | 1 | 0 |
| shadowsocks | G2 | PC-LIN | 5 | 2 | 0 |
| shadowsocks | G2 | PC-LIN | 5 | 3 | 0 |
| shadowsocks | G2 | PC-LIN | 5 | 4 | 9 |
| shadowsocks | G2 | PC-LIN | 5 | 5 | 10 |
| shadowsocks | G2 | PC-LOCAL4 | 0 | 0 | 15 |
| shadowsocks | G2 | PC-LOCAL4 | 0 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 0 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 0 | 3 | 3 |
| shadowsocks | G2 | PC-LOCAL4 | 0 | 4 | 2 |
| shadowsocks | G2 | PC-LOCAL4 | 0 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 1 | 0 | 1 |
| shadowsocks | G2 | PC-LOCAL4 | 1 | 1 | 9 |
| shadowsocks | G2 | PC-LOCAL4 | 1 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 1 | 3 | 9 |
| shadowsocks | G2 | PC-LOCAL4 | 1 | 4 | 1 |
| shadowsocks | G2 | PC-LOCAL4 | 1 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 2 | 0 | 1 |
| shadowsocks | G2 | PC-LOCAL4 | 2 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 2 | 2 | 19 |
| shadowsocks | G2 | PC-LOCAL4 | 2 | 3 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 2 | 4 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 2 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 3 | 0 | 2 |
| shadowsocks | G2 | PC-LOCAL4 | 3 | 1 | 3 |
| shadowsocks | G2 | PC-LOCAL4 | 3 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 3 | 3 | 15 |
| shadowsocks | G2 | PC-LOCAL4 | 3 | 4 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 3 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 4 | 0 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 4 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 4 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 4 | 3 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 4 | 4 | 19 |
| shadowsocks | G2 | PC-LOCAL4 | 4 | 5 | 1 |
| shadowsocks | G2 | PC-LOCAL4 | 5 | 0 | 1 |
| shadowsocks | G2 | PC-LOCAL4 | 5 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 5 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 5 | 3 | 0 |
| shadowsocks | G2 | PC-LOCAL4 | 5 | 4 | 9 |
| shadowsocks | G2 | PC-LOCAL4 | 5 | 5 | 10 |
| shadowsocks | G2 | PC-FOURIER8 | 0 | 0 | 15 |
| shadowsocks | G2 | PC-FOURIER8 | 0 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 0 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 0 | 3 | 3 |
| shadowsocks | G2 | PC-FOURIER8 | 0 | 4 | 2 |
| shadowsocks | G2 | PC-FOURIER8 | 0 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 1 | 0 | 1 |
| shadowsocks | G2 | PC-FOURIER8 | 1 | 1 | 9 |
| shadowsocks | G2 | PC-FOURIER8 | 1 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 1 | 3 | 9 |
| shadowsocks | G2 | PC-FOURIER8 | 1 | 4 | 1 |
| shadowsocks | G2 | PC-FOURIER8 | 1 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 2 | 0 | 1 |
| shadowsocks | G2 | PC-FOURIER8 | 2 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 2 | 2 | 19 |
| shadowsocks | G2 | PC-FOURIER8 | 2 | 3 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 2 | 4 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 2 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 3 | 0 | 2 |
| shadowsocks | G2 | PC-FOURIER8 | 3 | 1 | 3 |
| shadowsocks | G2 | PC-FOURIER8 | 3 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 3 | 3 | 15 |
| shadowsocks | G2 | PC-FOURIER8 | 3 | 4 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 3 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 4 | 0 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 4 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 4 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 4 | 3 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 4 | 4 | 19 |
| shadowsocks | G2 | PC-FOURIER8 | 4 | 5 | 1 |
| shadowsocks | G2 | PC-FOURIER8 | 5 | 0 | 1 |
| shadowsocks | G2 | PC-FOURIER8 | 5 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 5 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 5 | 3 | 0 |
| shadowsocks | G2 | PC-FOURIER8 | 5 | 4 | 8 |
| shadowsocks | G2 | PC-FOURIER8 | 5 | 5 | 11 |
| shadowsocks | G2 | PC-LIN-PERM | 0 | 0 | 16 |
| shadowsocks | G2 | PC-LIN-PERM | 0 | 1 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 0 | 2 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 0 | 3 | 3 |
| shadowsocks | G2 | PC-LIN-PERM | 0 | 4 | 1 |
| shadowsocks | G2 | PC-LIN-PERM | 0 | 5 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 1 | 0 | 1 |
| shadowsocks | G2 | PC-LIN-PERM | 1 | 1 | 9 |
| shadowsocks | G2 | PC-LIN-PERM | 1 | 2 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 1 | 3 | 9 |
| shadowsocks | G2 | PC-LIN-PERM | 1 | 4 | 1 |
| shadowsocks | G2 | PC-LIN-PERM | 1 | 5 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 2 | 0 | 1 |
| shadowsocks | G2 | PC-LIN-PERM | 2 | 1 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 2 | 2 | 19 |
| shadowsocks | G2 | PC-LIN-PERM | 2 | 3 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 2 | 4 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 2 | 5 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 3 | 0 | 2 |
| shadowsocks | G2 | PC-LIN-PERM | 3 | 1 | 3 |
| shadowsocks | G2 | PC-LIN-PERM | 3 | 2 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 3 | 3 | 15 |
| shadowsocks | G2 | PC-LIN-PERM | 3 | 4 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 3 | 5 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 4 | 0 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 4 | 1 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 4 | 2 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 4 | 3 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 4 | 4 | 19 |
| shadowsocks | G2 | PC-LIN-PERM | 4 | 5 | 1 |
| shadowsocks | G2 | PC-LIN-PERM | 5 | 0 | 1 |
| shadowsocks | G2 | PC-LIN-PERM | 5 | 1 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 5 | 2 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 5 | 3 | 0 |
| shadowsocks | G2 | PC-LIN-PERM | 5 | 4 | 7 |
| shadowsocks | G2 | PC-LIN-PERM | 5 | 5 | 12 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 0 | 0 | 16 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 0 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 0 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 0 | 3 | 3 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 0 | 4 | 1 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 1 | 0 | 1 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 1 | 1 | 9 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 1 | 3 | 9 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 1 | 4 | 1 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 2 | 0 | 1 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 2 | 2 | 19 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 2 | 3 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 2 | 4 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 2 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 3 | 0 | 2 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 3 | 1 | 3 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 3 | 3 | 15 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 3 | 4 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 4 | 0 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 4 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 4 | 3 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 4 | 4 | 19 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 4 | 5 | 1 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 5 | 0 | 1 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 5 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 5 | 4 | 7 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 5 | 5 | 12 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 0 | 0 | 16 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 0 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 0 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 0 | 3 | 3 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 0 | 4 | 1 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 1 | 0 | 1 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 1 | 1 | 9 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 1 | 3 | 9 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 1 | 4 | 1 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 2 | 0 | 1 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 2 | 2 | 19 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 2 | 3 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 2 | 4 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 2 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 3 | 0 | 2 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 3 | 1 | 3 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 3 | 3 | 15 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 3 | 4 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 4 | 0 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 4 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 4 | 3 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 4 | 4 | 19 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 4 | 5 | 1 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 5 | 0 | 1 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 5 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 5 | 4 | 7 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 5 | 5 | 12 |
| shadowsocks | G2 | PC-LOCAL4-GT | 0 | 0 | 16 |
| shadowsocks | G2 | PC-LOCAL4-GT | 0 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 0 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 0 | 3 | 3 |
| shadowsocks | G2 | PC-LOCAL4-GT | 0 | 4 | 1 |
| shadowsocks | G2 | PC-LOCAL4-GT | 0 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 1 | 0 | 1 |
| shadowsocks | G2 | PC-LOCAL4-GT | 1 | 1 | 9 |
| shadowsocks | G2 | PC-LOCAL4-GT | 1 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 1 | 3 | 9 |
| shadowsocks | G2 | PC-LOCAL4-GT | 1 | 4 | 1 |
| shadowsocks | G2 | PC-LOCAL4-GT | 1 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 2 | 0 | 1 |
| shadowsocks | G2 | PC-LOCAL4-GT | 2 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 2 | 2 | 19 |
| shadowsocks | G2 | PC-LOCAL4-GT | 2 | 3 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 2 | 4 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 2 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 3 | 0 | 2 |
| shadowsocks | G2 | PC-LOCAL4-GT | 3 | 1 | 3 |
| shadowsocks | G2 | PC-LOCAL4-GT | 3 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 3 | 3 | 15 |
| shadowsocks | G2 | PC-LOCAL4-GT | 3 | 4 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 3 | 5 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 4 | 0 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 4 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 4 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 4 | 3 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 4 | 4 | 18 |
| shadowsocks | G2 | PC-LOCAL4-GT | 4 | 5 | 2 |
| shadowsocks | G2 | PC-LOCAL4-GT | 5 | 0 | 1 |
| shadowsocks | G2 | PC-LOCAL4-GT | 5 | 1 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 5 | 2 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 5 | 3 | 0 |
| shadowsocks | G2 | PC-LOCAL4-GT | 5 | 4 | 7 |
| shadowsocks | G2 | PC-LOCAL4-GT | 5 | 5 | 12 |
| shadowsocks | G2 | PC-FOURIER8-GT | 0 | 0 | 16 |
| shadowsocks | G2 | PC-FOURIER8-GT | 0 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 0 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 0 | 3 | 3 |
| shadowsocks | G2 | PC-FOURIER8-GT | 0 | 4 | 1 |
| shadowsocks | G2 | PC-FOURIER8-GT | 0 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 1 | 0 | 1 |
| shadowsocks | G2 | PC-FOURIER8-GT | 1 | 1 | 9 |
| shadowsocks | G2 | PC-FOURIER8-GT | 1 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 1 | 3 | 9 |
| shadowsocks | G2 | PC-FOURIER8-GT | 1 | 4 | 1 |
| shadowsocks | G2 | PC-FOURIER8-GT | 1 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 2 | 0 | 1 |
| shadowsocks | G2 | PC-FOURIER8-GT | 2 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 2 | 2 | 19 |
| shadowsocks | G2 | PC-FOURIER8-GT | 2 | 3 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 2 | 4 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 2 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 3 | 0 | 2 |
| shadowsocks | G2 | PC-FOURIER8-GT | 3 | 1 | 3 |
| shadowsocks | G2 | PC-FOURIER8-GT | 3 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 3 | 3 | 15 |
| shadowsocks | G2 | PC-FOURIER8-GT | 3 | 4 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 3 | 5 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 4 | 0 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 4 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 4 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 4 | 3 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 4 | 4 | 18 |
| shadowsocks | G2 | PC-FOURIER8-GT | 4 | 5 | 2 |
| shadowsocks | G2 | PC-FOURIER8-GT | 5 | 0 | 1 |
| shadowsocks | G2 | PC-FOURIER8-GT | 5 | 1 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 5 | 2 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 5 | 3 | 0 |
| shadowsocks | G2 | PC-FOURIER8-GT | 5 | 4 | 7 |
| shadowsocks | G2 | PC-FOURIER8-GT | 5 | 5 | 12 |
| shadowsocks | G2 | RR | 0 | 0 | 15 |
| shadowsocks | G2 | RR | 0 | 1 | 0 |
| shadowsocks | G2 | RR | 0 | 2 | 0 |
| shadowsocks | G2 | RR | 0 | 3 | 3 |
| shadowsocks | G2 | RR | 0 | 4 | 2 |
| shadowsocks | G2 | RR | 0 | 5 | 0 |
| shadowsocks | G2 | RR | 1 | 0 | 2 |
| shadowsocks | G2 | RR | 1 | 1 | 13 |
| shadowsocks | G2 | RR | 1 | 2 | 0 |
| shadowsocks | G2 | RR | 1 | 3 | 4 |
| shadowsocks | G2 | RR | 1 | 4 | 1 |
| shadowsocks | G2 | RR | 1 | 5 | 0 |
| shadowsocks | G2 | RR | 2 | 0 | 1 |
| shadowsocks | G2 | RR | 2 | 1 | 0 |
| shadowsocks | G2 | RR | 2 | 2 | 19 |
| shadowsocks | G2 | RR | 2 | 3 | 0 |
| shadowsocks | G2 | RR | 2 | 4 | 0 |
| shadowsocks | G2 | RR | 2 | 5 | 0 |
| shadowsocks | G2 | RR | 3 | 0 | 2 |
| shadowsocks | G2 | RR | 3 | 1 | 4 |
| shadowsocks | G2 | RR | 3 | 2 | 0 |
| shadowsocks | G2 | RR | 3 | 3 | 14 |
| shadowsocks | G2 | RR | 3 | 4 | 0 |
| shadowsocks | G2 | RR | 3 | 5 | 0 |
| shadowsocks | G2 | RR | 4 | 0 | 0 |
| shadowsocks | G2 | RR | 4 | 1 | 0 |
| shadowsocks | G2 | RR | 4 | 2 | 0 |
| shadowsocks | G2 | RR | 4 | 3 | 0 |
| shadowsocks | G2 | RR | 4 | 4 | 19 |
| shadowsocks | G2 | RR | 4 | 5 | 1 |
| shadowsocks | G2 | RR | 5 | 0 | 1 |
| shadowsocks | G2 | RR | 5 | 1 | 0 |
| shadowsocks | G2 | RR | 5 | 2 | 1 |
| shadowsocks | G2 | RR | 5 | 3 | 0 |
| shadowsocks | G2 | RR | 5 | 4 | 12 |
| shadowsocks | G2 | RR | 5 | 5 | 6 |
| shadowsocks | G2 | S | 0 | 0 | 18 |
| shadowsocks | G2 | S | 0 | 1 | 1 |
| shadowsocks | G2 | S | 0 | 2 | 0 |
| shadowsocks | G2 | S | 0 | 3 | 1 |
| shadowsocks | G2 | S | 0 | 4 | 0 |
| shadowsocks | G2 | S | 0 | 5 | 0 |
| shadowsocks | G2 | S | 1 | 0 | 2 |
| shadowsocks | G2 | S | 1 | 1 | 12 |
| shadowsocks | G2 | S | 1 | 2 | 0 |
| shadowsocks | G2 | S | 1 | 3 | 4 |
| shadowsocks | G2 | S | 1 | 4 | 2 |
| shadowsocks | G2 | S | 1 | 5 | 0 |
| shadowsocks | G2 | S | 2 | 0 | 1 |
| shadowsocks | G2 | S | 2 | 1 | 0 |
| shadowsocks | G2 | S | 2 | 2 | 19 |
| shadowsocks | G2 | S | 2 | 3 | 0 |
| shadowsocks | G2 | S | 2 | 4 | 0 |
| shadowsocks | G2 | S | 2 | 5 | 0 |
| shadowsocks | G2 | S | 3 | 0 | 2 |
| shadowsocks | G2 | S | 3 | 1 | 3 |
| shadowsocks | G2 | S | 3 | 2 | 0 |
| shadowsocks | G2 | S | 3 | 3 | 15 |
| shadowsocks | G2 | S | 3 | 4 | 0 |
| shadowsocks | G2 | S | 3 | 5 | 0 |
| shadowsocks | G2 | S | 4 | 0 | 0 |
| shadowsocks | G2 | S | 4 | 1 | 0 |
| shadowsocks | G2 | S | 4 | 2 | 0 |
| shadowsocks | G2 | S | 4 | 3 | 0 |
| shadowsocks | G2 | S | 4 | 4 | 19 |
| shadowsocks | G2 | S | 4 | 5 | 1 |
| shadowsocks | G2 | S | 5 | 0 | 0 |
| shadowsocks | G2 | S | 5 | 1 | 0 |
| shadowsocks | G2 | S | 5 | 2 | 1 |
| shadowsocks | G2 | S | 5 | 3 | 1 |
| shadowsocks | G2 | S | 5 | 4 | 10 |
| shadowsocks | G2 | S | 5 | 5 | 8 |
| shadowsocks | G2 | L-P | 0 | 0 | 18 |
| shadowsocks | G2 | L-P | 0 | 1 | 1 |
| shadowsocks | G2 | L-P | 0 | 2 | 0 |
| shadowsocks | G2 | L-P | 0 | 3 | 1 |
| shadowsocks | G2 | L-P | 0 | 4 | 0 |
| shadowsocks | G2 | L-P | 0 | 5 | 0 |
| shadowsocks | G2 | L-P | 1 | 0 | 1 |
| shadowsocks | G2 | L-P | 1 | 1 | 16 |
| shadowsocks | G2 | L-P | 1 | 2 | 0 |
| shadowsocks | G2 | L-P | 1 | 3 | 2 |
| shadowsocks | G2 | L-P | 1 | 4 | 1 |
| shadowsocks | G2 | L-P | 1 | 5 | 0 |
| shadowsocks | G2 | L-P | 2 | 0 | 1 |
| shadowsocks | G2 | L-P | 2 | 1 | 0 |
| shadowsocks | G2 | L-P | 2 | 2 | 18 |
| shadowsocks | G2 | L-P | 2 | 3 | 0 |
| shadowsocks | G2 | L-P | 2 | 4 | 0 |
| shadowsocks | G2 | L-P | 2 | 5 | 1 |
| shadowsocks | G2 | L-P | 3 | 0 | 1 |
| shadowsocks | G2 | L-P | 3 | 1 | 4 |
| shadowsocks | G2 | L-P | 3 | 2 | 0 |
| shadowsocks | G2 | L-P | 3 | 3 | 15 |
| shadowsocks | G2 | L-P | 3 | 4 | 0 |
| shadowsocks | G2 | L-P | 3 | 5 | 0 |
| shadowsocks | G2 | L-P | 4 | 0 | 0 |
| shadowsocks | G2 | L-P | 4 | 1 | 0 |
| shadowsocks | G2 | L-P | 4 | 2 | 0 |
| shadowsocks | G2 | L-P | 4 | 3 | 0 |
| shadowsocks | G2 | L-P | 4 | 4 | 19 |
| shadowsocks | G2 | L-P | 4 | 5 | 1 |
| shadowsocks | G2 | L-P | 5 | 0 | 0 |
| shadowsocks | G2 | L-P | 5 | 1 | 0 |
| shadowsocks | G2 | L-P | 5 | 2 | 1 |
| shadowsocks | G2 | L-P | 5 | 3 | 0 |
| shadowsocks | G2 | L-P | 5 | 4 | 8 |
| shadowsocks | G2 | L-P | 5 | 5 | 11 |
| vless | G0 | PP | 0 | 0 | 15 |
| vless | G0 | PP | 0 | 1 | 5 |
| vless | G0 | PP | 0 | 2 | 0 |
| vless | G0 | PP | 0 | 3 | 0 |
| vless | G0 | PP | 0 | 4 | 0 |
| vless | G0 | PP | 0 | 5 | 0 |
| vless | G0 | PP | 1 | 0 | 2 |
| vless | G0 | PP | 1 | 1 | 15 |
| vless | G0 | PP | 1 | 2 | 0 |
| vless | G0 | PP | 1 | 3 | 3 |
| vless | G0 | PP | 1 | 4 | 0 |
| vless | G0 | PP | 1 | 5 | 0 |
| vless | G0 | PP | 2 | 0 | 1 |
| vless | G0 | PP | 2 | 1 | 0 |
| vless | G0 | PP | 2 | 2 | 17 |
| vless | G0 | PP | 2 | 3 | 2 |
| vless | G0 | PP | 2 | 4 | 0 |
| vless | G0 | PP | 2 | 5 | 0 |
| vless | G0 | PP | 3 | 0 | 0 |
| vless | G0 | PP | 3 | 1 | 1 |
| vless | G0 | PP | 3 | 2 | 0 |
| vless | G0 | PP | 3 | 3 | 18 |
| vless | G0 | PP | 3 | 4 | 1 |
| vless | G0 | PP | 3 | 5 | 0 |
| vless | G0 | PP | 4 | 0 | 1 |
| vless | G0 | PP | 4 | 1 | 0 |
| vless | G0 | PP | 4 | 2 | 0 |
| vless | G0 | PP | 4 | 3 | 2 |
| vless | G0 | PP | 4 | 4 | 6 |
| vless | G0 | PP | 4 | 5 | 11 |
| vless | G0 | PP | 5 | 0 | 1 |
| vless | G0 | PP | 5 | 1 | 0 |
| vless | G0 | PP | 5 | 2 | 0 |
| vless | G0 | PP | 5 | 3 | 0 |
| vless | G0 | PP | 5 | 4 | 1 |
| vless | G0 | PP | 5 | 5 | 18 |
| vless | G0 | PC-LIN | 0 | 0 | 15 |
| vless | G0 | PC-LIN | 0 | 1 | 5 |
| vless | G0 | PC-LIN | 0 | 2 | 0 |
| vless | G0 | PC-LIN | 0 | 3 | 0 |
| vless | G0 | PC-LIN | 0 | 4 | 0 |
| vless | G0 | PC-LIN | 0 | 5 | 0 |
| vless | G0 | PC-LIN | 1 | 0 | 3 |
| vless | G0 | PC-LIN | 1 | 1 | 14 |
| vless | G0 | PC-LIN | 1 | 2 | 0 |
| vless | G0 | PC-LIN | 1 | 3 | 3 |
| vless | G0 | PC-LIN | 1 | 4 | 0 |
| vless | G0 | PC-LIN | 1 | 5 | 0 |
| vless | G0 | PC-LIN | 2 | 0 | 1 |
| vless | G0 | PC-LIN | 2 | 1 | 0 |
| vless | G0 | PC-LIN | 2 | 2 | 17 |
| vless | G0 | PC-LIN | 2 | 3 | 2 |
| vless | G0 | PC-LIN | 2 | 4 | 0 |
| vless | G0 | PC-LIN | 2 | 5 | 0 |
| vless | G0 | PC-LIN | 3 | 0 | 0 |
| vless | G0 | PC-LIN | 3 | 1 | 1 |
| vless | G0 | PC-LIN | 3 | 2 | 0 |
| vless | G0 | PC-LIN | 3 | 3 | 18 |
| vless | G0 | PC-LIN | 3 | 4 | 1 |
| vless | G0 | PC-LIN | 3 | 5 | 0 |
| vless | G0 | PC-LIN | 4 | 0 | 0 |
| vless | G0 | PC-LIN | 4 | 1 | 0 |
| vless | G0 | PC-LIN | 4 | 2 | 0 |
| vless | G0 | PC-LIN | 4 | 3 | 2 |
| vless | G0 | PC-LIN | 4 | 4 | 7 |
| vless | G0 | PC-LIN | 4 | 5 | 11 |
| vless | G0 | PC-LIN | 5 | 0 | 1 |
| vless | G0 | PC-LIN | 5 | 1 | 0 |
| vless | G0 | PC-LIN | 5 | 2 | 0 |
| vless | G0 | PC-LIN | 5 | 3 | 0 |
| vless | G0 | PC-LIN | 5 | 4 | 1 |
| vless | G0 | PC-LIN | 5 | 5 | 18 |
| vless | G0 | PC-LOCAL4 | 0 | 0 | 15 |
| vless | G0 | PC-LOCAL4 | 0 | 1 | 5 |
| vless | G0 | PC-LOCAL4 | 0 | 2 | 0 |
| vless | G0 | PC-LOCAL4 | 0 | 3 | 0 |
| vless | G0 | PC-LOCAL4 | 0 | 4 | 0 |
| vless | G0 | PC-LOCAL4 | 0 | 5 | 0 |
| vless | G0 | PC-LOCAL4 | 1 | 0 | 3 |
| vless | G0 | PC-LOCAL4 | 1 | 1 | 14 |
| vless | G0 | PC-LOCAL4 | 1 | 2 | 0 |
| vless | G0 | PC-LOCAL4 | 1 | 3 | 3 |
| vless | G0 | PC-LOCAL4 | 1 | 4 | 0 |
| vless | G0 | PC-LOCAL4 | 1 | 5 | 0 |
| vless | G0 | PC-LOCAL4 | 2 | 0 | 1 |
| vless | G0 | PC-LOCAL4 | 2 | 1 | 0 |
| vless | G0 | PC-LOCAL4 | 2 | 2 | 17 |
| vless | G0 | PC-LOCAL4 | 2 | 3 | 2 |
| vless | G0 | PC-LOCAL4 | 2 | 4 | 0 |
| vless | G0 | PC-LOCAL4 | 2 | 5 | 0 |
| vless | G0 | PC-LOCAL4 | 3 | 0 | 0 |
| vless | G0 | PC-LOCAL4 | 3 | 1 | 1 |
| vless | G0 | PC-LOCAL4 | 3 | 2 | 0 |
| vless | G0 | PC-LOCAL4 | 3 | 3 | 18 |
| vless | G0 | PC-LOCAL4 | 3 | 4 | 1 |
| vless | G0 | PC-LOCAL4 | 3 | 5 | 0 |
| vless | G0 | PC-LOCAL4 | 4 | 0 | 0 |
| vless | G0 | PC-LOCAL4 | 4 | 1 | 0 |
| vless | G0 | PC-LOCAL4 | 4 | 2 | 0 |
| vless | G0 | PC-LOCAL4 | 4 | 3 | 2 |
| vless | G0 | PC-LOCAL4 | 4 | 4 | 7 |
| vless | G0 | PC-LOCAL4 | 4 | 5 | 11 |
| vless | G0 | PC-LOCAL4 | 5 | 0 | 1 |
| vless | G0 | PC-LOCAL4 | 5 | 1 | 0 |
| vless | G0 | PC-LOCAL4 | 5 | 2 | 0 |
| vless | G0 | PC-LOCAL4 | 5 | 3 | 0 |
| vless | G0 | PC-LOCAL4 | 5 | 4 | 1 |
| vless | G0 | PC-LOCAL4 | 5 | 5 | 18 |
| vless | G0 | PC-FOURIER8 | 0 | 0 | 15 |
| vless | G0 | PC-FOURIER8 | 0 | 1 | 5 |
| vless | G0 | PC-FOURIER8 | 0 | 2 | 0 |
| vless | G0 | PC-FOURIER8 | 0 | 3 | 0 |
| vless | G0 | PC-FOURIER8 | 0 | 4 | 0 |
| vless | G0 | PC-FOURIER8 | 0 | 5 | 0 |
| vless | G0 | PC-FOURIER8 | 1 | 0 | 3 |
| vless | G0 | PC-FOURIER8 | 1 | 1 | 14 |
| vless | G0 | PC-FOURIER8 | 1 | 2 | 0 |
| vless | G0 | PC-FOURIER8 | 1 | 3 | 3 |
| vless | G0 | PC-FOURIER8 | 1 | 4 | 0 |
| vless | G0 | PC-FOURIER8 | 1 | 5 | 0 |
| vless | G0 | PC-FOURIER8 | 2 | 0 | 1 |
| vless | G0 | PC-FOURIER8 | 2 | 1 | 0 |
| vless | G0 | PC-FOURIER8 | 2 | 2 | 17 |
| vless | G0 | PC-FOURIER8 | 2 | 3 | 2 |
| vless | G0 | PC-FOURIER8 | 2 | 4 | 0 |
| vless | G0 | PC-FOURIER8 | 2 | 5 | 0 |
| vless | G0 | PC-FOURIER8 | 3 | 0 | 0 |
| vless | G0 | PC-FOURIER8 | 3 | 1 | 1 |
| vless | G0 | PC-FOURIER8 | 3 | 2 | 0 |
| vless | G0 | PC-FOURIER8 | 3 | 3 | 18 |
| vless | G0 | PC-FOURIER8 | 3 | 4 | 1 |
| vless | G0 | PC-FOURIER8 | 3 | 5 | 0 |
| vless | G0 | PC-FOURIER8 | 4 | 0 | 0 |
| vless | G0 | PC-FOURIER8 | 4 | 1 | 0 |
| vless | G0 | PC-FOURIER8 | 4 | 2 | 0 |
| vless | G0 | PC-FOURIER8 | 4 | 3 | 2 |
| vless | G0 | PC-FOURIER8 | 4 | 4 | 7 |
| vless | G0 | PC-FOURIER8 | 4 | 5 | 11 |
| vless | G0 | PC-FOURIER8 | 5 | 0 | 1 |
| vless | G0 | PC-FOURIER8 | 5 | 1 | 0 |
| vless | G0 | PC-FOURIER8 | 5 | 2 | 0 |
| vless | G0 | PC-FOURIER8 | 5 | 3 | 0 |
| vless | G0 | PC-FOURIER8 | 5 | 4 | 1 |
| vless | G0 | PC-FOURIER8 | 5 | 5 | 18 |
| vless | G0 | PC-LIN-PERM | 0 | 0 | 15 |
| vless | G0 | PC-LIN-PERM | 0 | 1 | 5 |
| vless | G0 | PC-LIN-PERM | 0 | 2 | 0 |
| vless | G0 | PC-LIN-PERM | 0 | 3 | 0 |
| vless | G0 | PC-LIN-PERM | 0 | 4 | 0 |
| vless | G0 | PC-LIN-PERM | 0 | 5 | 0 |
| vless | G0 | PC-LIN-PERM | 1 | 0 | 2 |
| vless | G0 | PC-LIN-PERM | 1 | 1 | 15 |
| vless | G0 | PC-LIN-PERM | 1 | 2 | 0 |
| vless | G0 | PC-LIN-PERM | 1 | 3 | 3 |
| vless | G0 | PC-LIN-PERM | 1 | 4 | 0 |
| vless | G0 | PC-LIN-PERM | 1 | 5 | 0 |
| vless | G0 | PC-LIN-PERM | 2 | 0 | 1 |
| vless | G0 | PC-LIN-PERM | 2 | 1 | 0 |
| vless | G0 | PC-LIN-PERM | 2 | 2 | 17 |
| vless | G0 | PC-LIN-PERM | 2 | 3 | 2 |
| vless | G0 | PC-LIN-PERM | 2 | 4 | 0 |
| vless | G0 | PC-LIN-PERM | 2 | 5 | 0 |
| vless | G0 | PC-LIN-PERM | 3 | 0 | 0 |
| vless | G0 | PC-LIN-PERM | 3 | 1 | 1 |
| vless | G0 | PC-LIN-PERM | 3 | 2 | 0 |
| vless | G0 | PC-LIN-PERM | 3 | 3 | 18 |
| vless | G0 | PC-LIN-PERM | 3 | 4 | 1 |
| vless | G0 | PC-LIN-PERM | 3 | 5 | 0 |
| vless | G0 | PC-LIN-PERM | 4 | 0 | 0 |
| vless | G0 | PC-LIN-PERM | 4 | 1 | 0 |
| vless | G0 | PC-LIN-PERM | 4 | 2 | 0 |
| vless | G0 | PC-LIN-PERM | 4 | 3 | 2 |
| vless | G0 | PC-LIN-PERM | 4 | 4 | 9 |
| vless | G0 | PC-LIN-PERM | 4 | 5 | 9 |
| vless | G0 | PC-LIN-PERM | 5 | 0 | 1 |
| vless | G0 | PC-LIN-PERM | 5 | 1 | 0 |
| vless | G0 | PC-LIN-PERM | 5 | 2 | 0 |
| vless | G0 | PC-LIN-PERM | 5 | 3 | 0 |
| vless | G0 | PC-LIN-PERM | 5 | 4 | 1 |
| vless | G0 | PC-LIN-PERM | 5 | 5 | 18 |
| vless | G0 | PC-LOCAL4-PERM | 0 | 0 | 15 |
| vless | G0 | PC-LOCAL4-PERM | 0 | 1 | 5 |
| vless | G0 | PC-LOCAL4-PERM | 0 | 2 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 0 | 3 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 0 | 4 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 1 | 0 | 2 |
| vless | G0 | PC-LOCAL4-PERM | 1 | 1 | 15 |
| vless | G0 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 1 | 3 | 3 |
| vless | G0 | PC-LOCAL4-PERM | 1 | 4 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 2 | 0 | 1 |
| vless | G0 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 2 | 2 | 17 |
| vless | G0 | PC-LOCAL4-PERM | 2 | 3 | 2 |
| vless | G0 | PC-LOCAL4-PERM | 2 | 4 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 2 | 5 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 3 | 0 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 3 | 1 | 1 |
| vless | G0 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 3 | 3 | 18 |
| vless | G0 | PC-LOCAL4-PERM | 3 | 4 | 1 |
| vless | G0 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 4 | 0 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 4 | 2 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 4 | 3 | 2 |
| vless | G0 | PC-LOCAL4-PERM | 4 | 4 | 9 |
| vless | G0 | PC-LOCAL4-PERM | 4 | 5 | 9 |
| vless | G0 | PC-LOCAL4-PERM | 5 | 0 | 1 |
| vless | G0 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 5 | 2 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| vless | G0 | PC-LOCAL4-PERM | 5 | 4 | 1 |
| vless | G0 | PC-LOCAL4-PERM | 5 | 5 | 18 |
| vless | G0 | PC-FOURIER8-PERM | 0 | 0 | 15 |
| vless | G0 | PC-FOURIER8-PERM | 0 | 1 | 5 |
| vless | G0 | PC-FOURIER8-PERM | 0 | 2 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 0 | 3 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 0 | 4 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 1 | 0 | 2 |
| vless | G0 | PC-FOURIER8-PERM | 1 | 1 | 15 |
| vless | G0 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 1 | 3 | 3 |
| vless | G0 | PC-FOURIER8-PERM | 1 | 4 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 2 | 0 | 1 |
| vless | G0 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 2 | 2 | 17 |
| vless | G0 | PC-FOURIER8-PERM | 2 | 3 | 2 |
| vless | G0 | PC-FOURIER8-PERM | 2 | 4 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 2 | 5 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 3 | 0 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 3 | 1 | 1 |
| vless | G0 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 3 | 3 | 18 |
| vless | G0 | PC-FOURIER8-PERM | 3 | 4 | 1 |
| vless | G0 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 4 | 0 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 4 | 2 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 4 | 3 | 2 |
| vless | G0 | PC-FOURIER8-PERM | 4 | 4 | 9 |
| vless | G0 | PC-FOURIER8-PERM | 4 | 5 | 9 |
| vless | G0 | PC-FOURIER8-PERM | 5 | 0 | 1 |
| vless | G0 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 5 | 2 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| vless | G0 | PC-FOURIER8-PERM | 5 | 4 | 1 |
| vless | G0 | PC-FOURIER8-PERM | 5 | 5 | 18 |
| vless | G0 | PC-LOCAL4-GT | 0 | 0 | 15 |
| vless | G0 | PC-LOCAL4-GT | 0 | 1 | 5 |
| vless | G0 | PC-LOCAL4-GT | 0 | 2 | 0 |
| vless | G0 | PC-LOCAL4-GT | 0 | 3 | 0 |
| vless | G0 | PC-LOCAL4-GT | 0 | 4 | 0 |
| vless | G0 | PC-LOCAL4-GT | 0 | 5 | 0 |
| vless | G0 | PC-LOCAL4-GT | 1 | 0 | 3 |
| vless | G0 | PC-LOCAL4-GT | 1 | 1 | 14 |
| vless | G0 | PC-LOCAL4-GT | 1 | 2 | 0 |
| vless | G0 | PC-LOCAL4-GT | 1 | 3 | 3 |
| vless | G0 | PC-LOCAL4-GT | 1 | 4 | 0 |
| vless | G0 | PC-LOCAL4-GT | 1 | 5 | 0 |
| vless | G0 | PC-LOCAL4-GT | 2 | 0 | 1 |
| vless | G0 | PC-LOCAL4-GT | 2 | 1 | 0 |
| vless | G0 | PC-LOCAL4-GT | 2 | 2 | 17 |
| vless | G0 | PC-LOCAL4-GT | 2 | 3 | 2 |
| vless | G0 | PC-LOCAL4-GT | 2 | 4 | 0 |
| vless | G0 | PC-LOCAL4-GT | 2 | 5 | 0 |
| vless | G0 | PC-LOCAL4-GT | 3 | 0 | 0 |
| vless | G0 | PC-LOCAL4-GT | 3 | 1 | 1 |
| vless | G0 | PC-LOCAL4-GT | 3 | 2 | 0 |
| vless | G0 | PC-LOCAL4-GT | 3 | 3 | 18 |
| vless | G0 | PC-LOCAL4-GT | 3 | 4 | 1 |
| vless | G0 | PC-LOCAL4-GT | 3 | 5 | 0 |
| vless | G0 | PC-LOCAL4-GT | 4 | 0 | 0 |
| vless | G0 | PC-LOCAL4-GT | 4 | 1 | 0 |
| vless | G0 | PC-LOCAL4-GT | 4 | 2 | 0 |
| vless | G0 | PC-LOCAL4-GT | 4 | 3 | 2 |
| vless | G0 | PC-LOCAL4-GT | 4 | 4 | 9 |
| vless | G0 | PC-LOCAL4-GT | 4 | 5 | 9 |
| vless | G0 | PC-LOCAL4-GT | 5 | 0 | 1 |
| vless | G0 | PC-LOCAL4-GT | 5 | 1 | 0 |
| vless | G0 | PC-LOCAL4-GT | 5 | 2 | 0 |
| vless | G0 | PC-LOCAL4-GT | 5 | 3 | 0 |
| vless | G0 | PC-LOCAL4-GT | 5 | 4 | 2 |
| vless | G0 | PC-LOCAL4-GT | 5 | 5 | 17 |
| vless | G0 | PC-FOURIER8-GT | 0 | 0 | 15 |
| vless | G0 | PC-FOURIER8-GT | 0 | 1 | 5 |
| vless | G0 | PC-FOURIER8-GT | 0 | 2 | 0 |
| vless | G0 | PC-FOURIER8-GT | 0 | 3 | 0 |
| vless | G0 | PC-FOURIER8-GT | 0 | 4 | 0 |
| vless | G0 | PC-FOURIER8-GT | 0 | 5 | 0 |
| vless | G0 | PC-FOURIER8-GT | 1 | 0 | 2 |
| vless | G0 | PC-FOURIER8-GT | 1 | 1 | 15 |
| vless | G0 | PC-FOURIER8-GT | 1 | 2 | 0 |
| vless | G0 | PC-FOURIER8-GT | 1 | 3 | 3 |
| vless | G0 | PC-FOURIER8-GT | 1 | 4 | 0 |
| vless | G0 | PC-FOURIER8-GT | 1 | 5 | 0 |
| vless | G0 | PC-FOURIER8-GT | 2 | 0 | 1 |
| vless | G0 | PC-FOURIER8-GT | 2 | 1 | 0 |
| vless | G0 | PC-FOURIER8-GT | 2 | 2 | 17 |
| vless | G0 | PC-FOURIER8-GT | 2 | 3 | 2 |
| vless | G0 | PC-FOURIER8-GT | 2 | 4 | 0 |
| vless | G0 | PC-FOURIER8-GT | 2 | 5 | 0 |
| vless | G0 | PC-FOURIER8-GT | 3 | 0 | 0 |
| vless | G0 | PC-FOURIER8-GT | 3 | 1 | 1 |
| vless | G0 | PC-FOURIER8-GT | 3 | 2 | 0 |
| vless | G0 | PC-FOURIER8-GT | 3 | 3 | 18 |
| vless | G0 | PC-FOURIER8-GT | 3 | 4 | 1 |
| vless | G0 | PC-FOURIER8-GT | 3 | 5 | 0 |
| vless | G0 | PC-FOURIER8-GT | 4 | 0 | 0 |
| vless | G0 | PC-FOURIER8-GT | 4 | 1 | 0 |
| vless | G0 | PC-FOURIER8-GT | 4 | 2 | 0 |
| vless | G0 | PC-FOURIER8-GT | 4 | 3 | 2 |
| vless | G0 | PC-FOURIER8-GT | 4 | 4 | 9 |
| vless | G0 | PC-FOURIER8-GT | 4 | 5 | 9 |
| vless | G0 | PC-FOURIER8-GT | 5 | 0 | 1 |
| vless | G0 | PC-FOURIER8-GT | 5 | 1 | 0 |
| vless | G0 | PC-FOURIER8-GT | 5 | 2 | 0 |
| vless | G0 | PC-FOURIER8-GT | 5 | 3 | 0 |
| vless | G0 | PC-FOURIER8-GT | 5 | 4 | 2 |
| vless | G0 | PC-FOURIER8-GT | 5 | 5 | 17 |
| vless | G0 | RR | 0 | 0 | 16 |
| vless | G0 | RR | 0 | 1 | 4 |
| vless | G0 | RR | 0 | 2 | 0 |
| vless | G0 | RR | 0 | 3 | 0 |
| vless | G0 | RR | 0 | 4 | 0 |
| vless | G0 | RR | 0 | 5 | 0 |
| vless | G0 | RR | 1 | 0 | 2 |
| vless | G0 | RR | 1 | 1 | 15 |
| vless | G0 | RR | 1 | 2 | 0 |
| vless | G0 | RR | 1 | 3 | 3 |
| vless | G0 | RR | 1 | 4 | 0 |
| vless | G0 | RR | 1 | 5 | 0 |
| vless | G0 | RR | 2 | 0 | 0 |
| vless | G0 | RR | 2 | 1 | 0 |
| vless | G0 | RR | 2 | 2 | 16 |
| vless | G0 | RR | 2 | 3 | 2 |
| vless | G0 | RR | 2 | 4 | 1 |
| vless | G0 | RR | 2 | 5 | 1 |
| vless | G0 | RR | 3 | 0 | 1 |
| vless | G0 | RR | 3 | 1 | 1 |
| vless | G0 | RR | 3 | 2 | 0 |
| vless | G0 | RR | 3 | 3 | 18 |
| vless | G0 | RR | 3 | 4 | 0 |
| vless | G0 | RR | 3 | 5 | 0 |
| vless | G0 | RR | 4 | 0 | 0 |
| vless | G0 | RR | 4 | 1 | 0 |
| vless | G0 | RR | 4 | 2 | 0 |
| vless | G0 | RR | 4 | 3 | 1 |
| vless | G0 | RR | 4 | 4 | 17 |
| vless | G0 | RR | 4 | 5 | 2 |
| vless | G0 | RR | 5 | 0 | 1 |
| vless | G0 | RR | 5 | 1 | 0 |
| vless | G0 | RR | 5 | 2 | 0 |
| vless | G0 | RR | 5 | 3 | 0 |
| vless | G0 | RR | 5 | 4 | 0 |
| vless | G0 | RR | 5 | 5 | 19 |
| vless | G0 | S | 0 | 0 | 16 |
| vless | G0 | S | 0 | 1 | 3 |
| vless | G0 | S | 0 | 2 | 1 |
| vless | G0 | S | 0 | 3 | 0 |
| vless | G0 | S | 0 | 4 | 0 |
| vless | G0 | S | 0 | 5 | 0 |
| vless | G0 | S | 1 | 0 | 1 |
| vless | G0 | S | 1 | 1 | 18 |
| vless | G0 | S | 1 | 2 | 0 |
| vless | G0 | S | 1 | 3 | 1 |
| vless | G0 | S | 1 | 4 | 0 |
| vless | G0 | S | 1 | 5 | 0 |
| vless | G0 | S | 2 | 0 | 0 |
| vless | G0 | S | 2 | 1 | 0 |
| vless | G0 | S | 2 | 2 | 17 |
| vless | G0 | S | 2 | 3 | 0 |
| vless | G0 | S | 2 | 4 | 1 |
| vless | G0 | S | 2 | 5 | 2 |
| vless | G0 | S | 3 | 0 | 0 |
| vless | G0 | S | 3 | 1 | 3 |
| vless | G0 | S | 3 | 2 | 0 |
| vless | G0 | S | 3 | 3 | 16 |
| vless | G0 | S | 3 | 4 | 0 |
| vless | G0 | S | 3 | 5 | 1 |
| vless | G0 | S | 4 | 0 | 0 |
| vless | G0 | S | 4 | 1 | 0 |
| vless | G0 | S | 4 | 2 | 0 |
| vless | G0 | S | 4 | 3 | 1 |
| vless | G0 | S | 4 | 4 | 17 |
| vless | G0 | S | 4 | 5 | 2 |
| vless | G0 | S | 5 | 0 | 1 |
| vless | G0 | S | 5 | 1 | 0 |
| vless | G0 | S | 5 | 2 | 0 |
| vless | G0 | S | 5 | 3 | 0 |
| vless | G0 | S | 5 | 4 | 0 |
| vless | G0 | S | 5 | 5 | 19 |
| vless | G0 | L-P | 0 | 0 | 16 |
| vless | G0 | L-P | 0 | 1 | 3 |
| vless | G0 | L-P | 0 | 2 | 0 |
| vless | G0 | L-P | 0 | 3 | 0 |
| vless | G0 | L-P | 0 | 4 | 1 |
| vless | G0 | L-P | 0 | 5 | 0 |
| vless | G0 | L-P | 1 | 0 | 1 |
| vless | G0 | L-P | 1 | 1 | 18 |
| vless | G0 | L-P | 1 | 2 | 0 |
| vless | G0 | L-P | 1 | 3 | 1 |
| vless | G0 | L-P | 1 | 4 | 0 |
| vless | G0 | L-P | 1 | 5 | 0 |
| vless | G0 | L-P | 2 | 0 | 0 |
| vless | G0 | L-P | 2 | 1 | 0 |
| vless | G0 | L-P | 2 | 2 | 16 |
| vless | G0 | L-P | 2 | 3 | 1 |
| vless | G0 | L-P | 2 | 4 | 2 |
| vless | G0 | L-P | 2 | 5 | 1 |
| vless | G0 | L-P | 3 | 0 | 0 |
| vless | G0 | L-P | 3 | 1 | 2 |
| vless | G0 | L-P | 3 | 2 | 0 |
| vless | G0 | L-P | 3 | 3 | 17 |
| vless | G0 | L-P | 3 | 4 | 1 |
| vless | G0 | L-P | 3 | 5 | 0 |
| vless | G0 | L-P | 4 | 0 | 0 |
| vless | G0 | L-P | 4 | 1 | 0 |
| vless | G0 | L-P | 4 | 2 | 0 |
| vless | G0 | L-P | 4 | 3 | 0 |
| vless | G0 | L-P | 4 | 4 | 18 |
| vless | G0 | L-P | 4 | 5 | 2 |
| vless | G0 | L-P | 5 | 0 | 1 |
| vless | G0 | L-P | 5 | 1 | 0 |
| vless | G0 | L-P | 5 | 2 | 0 |
| vless | G0 | L-P | 5 | 3 | 0 |
| vless | G0 | L-P | 5 | 4 | 0 |
| vless | G0 | L-P | 5 | 5 | 19 |
| vless | G1 | PP | 0 | 0 | 11 |
| vless | G1 | PP | 0 | 1 | 8 |
| vless | G1 | PP | 0 | 2 | 1 |
| vless | G1 | PP | 0 | 3 | 0 |
| vless | G1 | PP | 0 | 4 | 0 |
| vless | G1 | PP | 0 | 5 | 0 |
| vless | G1 | PP | 1 | 0 | 0 |
| vless | G1 | PP | 1 | 1 | 19 |
| vless | G1 | PP | 1 | 2 | 0 |
| vless | G1 | PP | 1 | 3 | 1 |
| vless | G1 | PP | 1 | 4 | 0 |
| vless | G1 | PP | 1 | 5 | 0 |
| vless | G1 | PP | 2 | 0 | 0 |
| vless | G1 | PP | 2 | 1 | 0 |
| vless | G1 | PP | 2 | 2 | 17 |
| vless | G1 | PP | 2 | 3 | 1 |
| vless | G1 | PP | 2 | 4 | 1 |
| vless | G1 | PP | 2 | 5 | 1 |
| vless | G1 | PP | 3 | 0 | 1 |
| vless | G1 | PP | 3 | 1 | 10 |
| vless | G1 | PP | 3 | 2 | 0 |
| vless | G1 | PP | 3 | 3 | 6 |
| vless | G1 | PP | 3 | 4 | 3 |
| vless | G1 | PP | 3 | 5 | 0 |
| vless | G1 | PP | 4 | 0 | 2 |
| vless | G1 | PP | 4 | 1 | 0 |
| vless | G1 | PP | 4 | 2 | 0 |
| vless | G1 | PP | 4 | 3 | 0 |
| vless | G1 | PP | 4 | 4 | 18 |
| vless | G1 | PP | 4 | 5 | 0 |
| vless | G1 | PP | 5 | 0 | 1 |
| vless | G1 | PP | 5 | 1 | 0 |
| vless | G1 | PP | 5 | 2 | 0 |
| vless | G1 | PP | 5 | 3 | 0 |
| vless | G1 | PP | 5 | 4 | 0 |
| vless | G1 | PP | 5 | 5 | 19 |
| vless | G1 | PC-LIN | 0 | 0 | 11 |
| vless | G1 | PC-LIN | 0 | 1 | 8 |
| vless | G1 | PC-LIN | 0 | 2 | 1 |
| vless | G1 | PC-LIN | 0 | 3 | 0 |
| vless | G1 | PC-LIN | 0 | 4 | 0 |
| vless | G1 | PC-LIN | 0 | 5 | 0 |
| vless | G1 | PC-LIN | 1 | 0 | 0 |
| vless | G1 | PC-LIN | 1 | 1 | 19 |
| vless | G1 | PC-LIN | 1 | 2 | 0 |
| vless | G1 | PC-LIN | 1 | 3 | 1 |
| vless | G1 | PC-LIN | 1 | 4 | 0 |
| vless | G1 | PC-LIN | 1 | 5 | 0 |
| vless | G1 | PC-LIN | 2 | 0 | 0 |
| vless | G1 | PC-LIN | 2 | 1 | 0 |
| vless | G1 | PC-LIN | 2 | 2 | 17 |
| vless | G1 | PC-LIN | 2 | 3 | 1 |
| vless | G1 | PC-LIN | 2 | 4 | 1 |
| vless | G1 | PC-LIN | 2 | 5 | 1 |
| vless | G1 | PC-LIN | 3 | 0 | 0 |
| vless | G1 | PC-LIN | 3 | 1 | 11 |
| vless | G1 | PC-LIN | 3 | 2 | 0 |
| vless | G1 | PC-LIN | 3 | 3 | 8 |
| vless | G1 | PC-LIN | 3 | 4 | 1 |
| vless | G1 | PC-LIN | 3 | 5 | 0 |
| vless | G1 | PC-LIN | 4 | 0 | 2 |
| vless | G1 | PC-LIN | 4 | 1 | 0 |
| vless | G1 | PC-LIN | 4 | 2 | 0 |
| vless | G1 | PC-LIN | 4 | 3 | 0 |
| vless | G1 | PC-LIN | 4 | 4 | 18 |
| vless | G1 | PC-LIN | 4 | 5 | 0 |
| vless | G1 | PC-LIN | 5 | 0 | 1 |
| vless | G1 | PC-LIN | 5 | 1 | 0 |
| vless | G1 | PC-LIN | 5 | 2 | 0 |
| vless | G1 | PC-LIN | 5 | 3 | 0 |
| vless | G1 | PC-LIN | 5 | 4 | 0 |
| vless | G1 | PC-LIN | 5 | 5 | 19 |
| vless | G1 | PC-LOCAL4 | 0 | 0 | 11 |
| vless | G1 | PC-LOCAL4 | 0 | 1 | 8 |
| vless | G1 | PC-LOCAL4 | 0 | 2 | 1 |
| vless | G1 | PC-LOCAL4 | 0 | 3 | 0 |
| vless | G1 | PC-LOCAL4 | 0 | 4 | 0 |
| vless | G1 | PC-LOCAL4 | 0 | 5 | 0 |
| vless | G1 | PC-LOCAL4 | 1 | 0 | 0 |
| vless | G1 | PC-LOCAL4 | 1 | 1 | 19 |
| vless | G1 | PC-LOCAL4 | 1 | 2 | 0 |
| vless | G1 | PC-LOCAL4 | 1 | 3 | 1 |
| vless | G1 | PC-LOCAL4 | 1 | 4 | 0 |
| vless | G1 | PC-LOCAL4 | 1 | 5 | 0 |
| vless | G1 | PC-LOCAL4 | 2 | 0 | 0 |
| vless | G1 | PC-LOCAL4 | 2 | 1 | 0 |
| vless | G1 | PC-LOCAL4 | 2 | 2 | 17 |
| vless | G1 | PC-LOCAL4 | 2 | 3 | 1 |
| vless | G1 | PC-LOCAL4 | 2 | 4 | 1 |
| vless | G1 | PC-LOCAL4 | 2 | 5 | 1 |
| vless | G1 | PC-LOCAL4 | 3 | 0 | 0 |
| vless | G1 | PC-LOCAL4 | 3 | 1 | 11 |
| vless | G1 | PC-LOCAL4 | 3 | 2 | 0 |
| vless | G1 | PC-LOCAL4 | 3 | 3 | 8 |
| vless | G1 | PC-LOCAL4 | 3 | 4 | 1 |
| vless | G1 | PC-LOCAL4 | 3 | 5 | 0 |
| vless | G1 | PC-LOCAL4 | 4 | 0 | 2 |
| vless | G1 | PC-LOCAL4 | 4 | 1 | 0 |
| vless | G1 | PC-LOCAL4 | 4 | 2 | 0 |
| vless | G1 | PC-LOCAL4 | 4 | 3 | 0 |
| vless | G1 | PC-LOCAL4 | 4 | 4 | 18 |
| vless | G1 | PC-LOCAL4 | 4 | 5 | 0 |
| vless | G1 | PC-LOCAL4 | 5 | 0 | 1 |
| vless | G1 | PC-LOCAL4 | 5 | 1 | 0 |
| vless | G1 | PC-LOCAL4 | 5 | 2 | 0 |
| vless | G1 | PC-LOCAL4 | 5 | 3 | 0 |
| vless | G1 | PC-LOCAL4 | 5 | 4 | 0 |
| vless | G1 | PC-LOCAL4 | 5 | 5 | 19 |
| vless | G1 | PC-FOURIER8 | 0 | 0 | 11 |
| vless | G1 | PC-FOURIER8 | 0 | 1 | 8 |
| vless | G1 | PC-FOURIER8 | 0 | 2 | 1 |
| vless | G1 | PC-FOURIER8 | 0 | 3 | 0 |
| vless | G1 | PC-FOURIER8 | 0 | 4 | 0 |
| vless | G1 | PC-FOURIER8 | 0 | 5 | 0 |
| vless | G1 | PC-FOURIER8 | 1 | 0 | 0 |
| vless | G1 | PC-FOURIER8 | 1 | 1 | 19 |
| vless | G1 | PC-FOURIER8 | 1 | 2 | 0 |
| vless | G1 | PC-FOURIER8 | 1 | 3 | 1 |
| vless | G1 | PC-FOURIER8 | 1 | 4 | 0 |
| vless | G1 | PC-FOURIER8 | 1 | 5 | 0 |
| vless | G1 | PC-FOURIER8 | 2 | 0 | 0 |
| vless | G1 | PC-FOURIER8 | 2 | 1 | 0 |
| vless | G1 | PC-FOURIER8 | 2 | 2 | 17 |
| vless | G1 | PC-FOURIER8 | 2 | 3 | 1 |
| vless | G1 | PC-FOURIER8 | 2 | 4 | 1 |
| vless | G1 | PC-FOURIER8 | 2 | 5 | 1 |
| vless | G1 | PC-FOURIER8 | 3 | 0 | 0 |
| vless | G1 | PC-FOURIER8 | 3 | 1 | 11 |
| vless | G1 | PC-FOURIER8 | 3 | 2 | 0 |
| vless | G1 | PC-FOURIER8 | 3 | 3 | 8 |
| vless | G1 | PC-FOURIER8 | 3 | 4 | 1 |
| vless | G1 | PC-FOURIER8 | 3 | 5 | 0 |
| vless | G1 | PC-FOURIER8 | 4 | 0 | 2 |
| vless | G1 | PC-FOURIER8 | 4 | 1 | 0 |
| vless | G1 | PC-FOURIER8 | 4 | 2 | 0 |
| vless | G1 | PC-FOURIER8 | 4 | 3 | 0 |
| vless | G1 | PC-FOURIER8 | 4 | 4 | 18 |
| vless | G1 | PC-FOURIER8 | 4 | 5 | 0 |
| vless | G1 | PC-FOURIER8 | 5 | 0 | 1 |
| vless | G1 | PC-FOURIER8 | 5 | 1 | 0 |
| vless | G1 | PC-FOURIER8 | 5 | 2 | 0 |
| vless | G1 | PC-FOURIER8 | 5 | 3 | 0 |
| vless | G1 | PC-FOURIER8 | 5 | 4 | 0 |
| vless | G1 | PC-FOURIER8 | 5 | 5 | 19 |
| vless | G1 | PC-LIN-PERM | 0 | 0 | 10 |
| vless | G1 | PC-LIN-PERM | 0 | 1 | 9 |
| vless | G1 | PC-LIN-PERM | 0 | 2 | 1 |
| vless | G1 | PC-LIN-PERM | 0 | 3 | 0 |
| vless | G1 | PC-LIN-PERM | 0 | 4 | 0 |
| vless | G1 | PC-LIN-PERM | 0 | 5 | 0 |
| vless | G1 | PC-LIN-PERM | 1 | 0 | 0 |
| vless | G1 | PC-LIN-PERM | 1 | 1 | 19 |
| vless | G1 | PC-LIN-PERM | 1 | 2 | 0 |
| vless | G1 | PC-LIN-PERM | 1 | 3 | 1 |
| vless | G1 | PC-LIN-PERM | 1 | 4 | 0 |
| vless | G1 | PC-LIN-PERM | 1 | 5 | 0 |
| vless | G1 | PC-LIN-PERM | 2 | 0 | 0 |
| vless | G1 | PC-LIN-PERM | 2 | 1 | 0 |
| vless | G1 | PC-LIN-PERM | 2 | 2 | 17 |
| vless | G1 | PC-LIN-PERM | 2 | 3 | 1 |
| vless | G1 | PC-LIN-PERM | 2 | 4 | 1 |
| vless | G1 | PC-LIN-PERM | 2 | 5 | 1 |
| vless | G1 | PC-LIN-PERM | 3 | 0 | 0 |
| vless | G1 | PC-LIN-PERM | 3 | 1 | 10 |
| vless | G1 | PC-LIN-PERM | 3 | 2 | 0 |
| vless | G1 | PC-LIN-PERM | 3 | 3 | 9 |
| vless | G1 | PC-LIN-PERM | 3 | 4 | 1 |
| vless | G1 | PC-LIN-PERM | 3 | 5 | 0 |
| vless | G1 | PC-LIN-PERM | 4 | 0 | 2 |
| vless | G1 | PC-LIN-PERM | 4 | 1 | 0 |
| vless | G1 | PC-LIN-PERM | 4 | 2 | 0 |
| vless | G1 | PC-LIN-PERM | 4 | 3 | 0 |
| vless | G1 | PC-LIN-PERM | 4 | 4 | 18 |
| vless | G1 | PC-LIN-PERM | 4 | 5 | 0 |
| vless | G1 | PC-LIN-PERM | 5 | 0 | 1 |
| vless | G1 | PC-LIN-PERM | 5 | 1 | 0 |
| vless | G1 | PC-LIN-PERM | 5 | 2 | 0 |
| vless | G1 | PC-LIN-PERM | 5 | 3 | 0 |
| vless | G1 | PC-LIN-PERM | 5 | 4 | 0 |
| vless | G1 | PC-LIN-PERM | 5 | 5 | 19 |
| vless | G1 | PC-LOCAL4-PERM | 0 | 0 | 10 |
| vless | G1 | PC-LOCAL4-PERM | 0 | 1 | 9 |
| vless | G1 | PC-LOCAL4-PERM | 0 | 2 | 1 |
| vless | G1 | PC-LOCAL4-PERM | 0 | 3 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 0 | 4 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 1 | 0 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 1 | 1 | 19 |
| vless | G1 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 1 | 3 | 1 |
| vless | G1 | PC-LOCAL4-PERM | 1 | 4 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 2 | 0 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 2 | 2 | 17 |
| vless | G1 | PC-LOCAL4-PERM | 2 | 3 | 1 |
| vless | G1 | PC-LOCAL4-PERM | 2 | 4 | 1 |
| vless | G1 | PC-LOCAL4-PERM | 2 | 5 | 1 |
| vless | G1 | PC-LOCAL4-PERM | 3 | 0 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 3 | 1 | 10 |
| vless | G1 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 3 | 3 | 8 |
| vless | G1 | PC-LOCAL4-PERM | 3 | 4 | 2 |
| vless | G1 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 4 | 0 | 2 |
| vless | G1 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 4 | 2 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 4 | 3 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 4 | 4 | 18 |
| vless | G1 | PC-LOCAL4-PERM | 4 | 5 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 5 | 0 | 1 |
| vless | G1 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 5 | 2 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 5 | 4 | 0 |
| vless | G1 | PC-LOCAL4-PERM | 5 | 5 | 19 |
| vless | G1 | PC-FOURIER8-PERM | 0 | 0 | 10 |
| vless | G1 | PC-FOURIER8-PERM | 0 | 1 | 9 |
| vless | G1 | PC-FOURIER8-PERM | 0 | 2 | 1 |
| vless | G1 | PC-FOURIER8-PERM | 0 | 3 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 0 | 4 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 1 | 0 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 1 | 1 | 19 |
| vless | G1 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 1 | 3 | 1 |
| vless | G1 | PC-FOURIER8-PERM | 1 | 4 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 2 | 0 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 2 | 2 | 17 |
| vless | G1 | PC-FOURIER8-PERM | 2 | 3 | 1 |
| vless | G1 | PC-FOURIER8-PERM | 2 | 4 | 1 |
| vless | G1 | PC-FOURIER8-PERM | 2 | 5 | 1 |
| vless | G1 | PC-FOURIER8-PERM | 3 | 0 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 3 | 1 | 11 |
| vless | G1 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 3 | 3 | 7 |
| vless | G1 | PC-FOURIER8-PERM | 3 | 4 | 2 |
| vless | G1 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 4 | 0 | 2 |
| vless | G1 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 4 | 2 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 4 | 3 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 4 | 4 | 18 |
| vless | G1 | PC-FOURIER8-PERM | 4 | 5 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 5 | 0 | 1 |
| vless | G1 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 5 | 2 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 5 | 4 | 0 |
| vless | G1 | PC-FOURIER8-PERM | 5 | 5 | 19 |
| vless | G1 | PC-LOCAL4-GT | 0 | 0 | 11 |
| vless | G1 | PC-LOCAL4-GT | 0 | 1 | 8 |
| vless | G1 | PC-LOCAL4-GT | 0 | 2 | 1 |
| vless | G1 | PC-LOCAL4-GT | 0 | 3 | 0 |
| vless | G1 | PC-LOCAL4-GT | 0 | 4 | 0 |
| vless | G1 | PC-LOCAL4-GT | 0 | 5 | 0 |
| vless | G1 | PC-LOCAL4-GT | 1 | 0 | 0 |
| vless | G1 | PC-LOCAL4-GT | 1 | 1 | 19 |
| vless | G1 | PC-LOCAL4-GT | 1 | 2 | 0 |
| vless | G1 | PC-LOCAL4-GT | 1 | 3 | 1 |
| vless | G1 | PC-LOCAL4-GT | 1 | 4 | 0 |
| vless | G1 | PC-LOCAL4-GT | 1 | 5 | 0 |
| vless | G1 | PC-LOCAL4-GT | 2 | 0 | 0 |
| vless | G1 | PC-LOCAL4-GT | 2 | 1 | 0 |
| vless | G1 | PC-LOCAL4-GT | 2 | 2 | 17 |
| vless | G1 | PC-LOCAL4-GT | 2 | 3 | 1 |
| vless | G1 | PC-LOCAL4-GT | 2 | 4 | 1 |
| vless | G1 | PC-LOCAL4-GT | 2 | 5 | 1 |
| vless | G1 | PC-LOCAL4-GT | 3 | 0 | 1 |
| vless | G1 | PC-LOCAL4-GT | 3 | 1 | 10 |
| vless | G1 | PC-LOCAL4-GT | 3 | 2 | 0 |
| vless | G1 | PC-LOCAL4-GT | 3 | 3 | 7 |
| vless | G1 | PC-LOCAL4-GT | 3 | 4 | 2 |
| vless | G1 | PC-LOCAL4-GT | 3 | 5 | 0 |
| vless | G1 | PC-LOCAL4-GT | 4 | 0 | 2 |
| vless | G1 | PC-LOCAL4-GT | 4 | 1 | 0 |
| vless | G1 | PC-LOCAL4-GT | 4 | 2 | 0 |
| vless | G1 | PC-LOCAL4-GT | 4 | 3 | 0 |
| vless | G1 | PC-LOCAL4-GT | 4 | 4 | 18 |
| vless | G1 | PC-LOCAL4-GT | 4 | 5 | 0 |
| vless | G1 | PC-LOCAL4-GT | 5 | 0 | 1 |
| vless | G1 | PC-LOCAL4-GT | 5 | 1 | 0 |
| vless | G1 | PC-LOCAL4-GT | 5 | 2 | 0 |
| vless | G1 | PC-LOCAL4-GT | 5 | 3 | 0 |
| vless | G1 | PC-LOCAL4-GT | 5 | 4 | 0 |
| vless | G1 | PC-LOCAL4-GT | 5 | 5 | 19 |
| vless | G1 | PC-FOURIER8-GT | 0 | 0 | 11 |
| vless | G1 | PC-FOURIER8-GT | 0 | 1 | 8 |
| vless | G1 | PC-FOURIER8-GT | 0 | 2 | 1 |
| vless | G1 | PC-FOURIER8-GT | 0 | 3 | 0 |
| vless | G1 | PC-FOURIER8-GT | 0 | 4 | 0 |
| vless | G1 | PC-FOURIER8-GT | 0 | 5 | 0 |
| vless | G1 | PC-FOURIER8-GT | 1 | 0 | 0 |
| vless | G1 | PC-FOURIER8-GT | 1 | 1 | 19 |
| vless | G1 | PC-FOURIER8-GT | 1 | 2 | 0 |
| vless | G1 | PC-FOURIER8-GT | 1 | 3 | 1 |
| vless | G1 | PC-FOURIER8-GT | 1 | 4 | 0 |
| vless | G1 | PC-FOURIER8-GT | 1 | 5 | 0 |
| vless | G1 | PC-FOURIER8-GT | 2 | 0 | 0 |
| vless | G1 | PC-FOURIER8-GT | 2 | 1 | 0 |
| vless | G1 | PC-FOURIER8-GT | 2 | 2 | 17 |
| vless | G1 | PC-FOURIER8-GT | 2 | 3 | 1 |
| vless | G1 | PC-FOURIER8-GT | 2 | 4 | 1 |
| vless | G1 | PC-FOURIER8-GT | 2 | 5 | 1 |
| vless | G1 | PC-FOURIER8-GT | 3 | 0 | 1 |
| vless | G1 | PC-FOURIER8-GT | 3 | 1 | 10 |
| vless | G1 | PC-FOURIER8-GT | 3 | 2 | 0 |
| vless | G1 | PC-FOURIER8-GT | 3 | 3 | 7 |
| vless | G1 | PC-FOURIER8-GT | 3 | 4 | 2 |
| vless | G1 | PC-FOURIER8-GT | 3 | 5 | 0 |
| vless | G1 | PC-FOURIER8-GT | 4 | 0 | 2 |
| vless | G1 | PC-FOURIER8-GT | 4 | 1 | 0 |
| vless | G1 | PC-FOURIER8-GT | 4 | 2 | 0 |
| vless | G1 | PC-FOURIER8-GT | 4 | 3 | 0 |
| vless | G1 | PC-FOURIER8-GT | 4 | 4 | 18 |
| vless | G1 | PC-FOURIER8-GT | 4 | 5 | 0 |
| vless | G1 | PC-FOURIER8-GT | 5 | 0 | 1 |
| vless | G1 | PC-FOURIER8-GT | 5 | 1 | 0 |
| vless | G1 | PC-FOURIER8-GT | 5 | 2 | 0 |
| vless | G1 | PC-FOURIER8-GT | 5 | 3 | 0 |
| vless | G1 | PC-FOURIER8-GT | 5 | 4 | 0 |
| vless | G1 | PC-FOURIER8-GT | 5 | 5 | 19 |
| vless | G1 | RR | 0 | 0 | 14 |
| vless | G1 | RR | 0 | 1 | 5 |
| vless | G1 | RR | 0 | 2 | 1 |
| vless | G1 | RR | 0 | 3 | 0 |
| vless | G1 | RR | 0 | 4 | 0 |
| vless | G1 | RR | 0 | 5 | 0 |
| vless | G1 | RR | 1 | 0 | 1 |
| vless | G1 | RR | 1 | 1 | 18 |
| vless | G1 | RR | 1 | 2 | 0 |
| vless | G1 | RR | 1 | 3 | 1 |
| vless | G1 | RR | 1 | 4 | 0 |
| vless | G1 | RR | 1 | 5 | 0 |
| vless | G1 | RR | 2 | 0 | 0 |
| vless | G1 | RR | 2 | 1 | 0 |
| vless | G1 | RR | 2 | 2 | 18 |
| vless | G1 | RR | 2 | 3 | 0 |
| vless | G1 | RR | 2 | 4 | 1 |
| vless | G1 | RR | 2 | 5 | 1 |
| vless | G1 | RR | 3 | 0 | 1 |
| vless | G1 | RR | 3 | 1 | 4 |
| vless | G1 | RR | 3 | 2 | 0 |
| vless | G1 | RR | 3 | 3 | 13 |
| vless | G1 | RR | 3 | 4 | 2 |
| vless | G1 | RR | 3 | 5 | 0 |
| vless | G1 | RR | 4 | 0 | 1 |
| vless | G1 | RR | 4 | 1 | 0 |
| vless | G1 | RR | 4 | 2 | 0 |
| vless | G1 | RR | 4 | 3 | 1 |
| vless | G1 | RR | 4 | 4 | 18 |
| vless | G1 | RR | 4 | 5 | 0 |
| vless | G1 | RR | 5 | 0 | 1 |
| vless | G1 | RR | 5 | 1 | 0 |
| vless | G1 | RR | 5 | 2 | 0 |
| vless | G1 | RR | 5 | 3 | 0 |
| vless | G1 | RR | 5 | 4 | 0 |
| vless | G1 | RR | 5 | 5 | 19 |
| vless | G1 | S | 0 | 0 | 14 |
| vless | G1 | S | 0 | 1 | 5 |
| vless | G1 | S | 0 | 2 | 1 |
| vless | G1 | S | 0 | 3 | 0 |
| vless | G1 | S | 0 | 4 | 0 |
| vless | G1 | S | 0 | 5 | 0 |
| vless | G1 | S | 1 | 0 | 1 |
| vless | G1 | S | 1 | 1 | 18 |
| vless | G1 | S | 1 | 2 | 0 |
| vless | G1 | S | 1 | 3 | 1 |
| vless | G1 | S | 1 | 4 | 0 |
| vless | G1 | S | 1 | 5 | 0 |
| vless | G1 | S | 2 | 0 | 0 |
| vless | G1 | S | 2 | 1 | 0 |
| vless | G1 | S | 2 | 2 | 18 |
| vless | G1 | S | 2 | 3 | 0 |
| vless | G1 | S | 2 | 4 | 1 |
| vless | G1 | S | 2 | 5 | 1 |
| vless | G1 | S | 3 | 0 | 0 |
| vless | G1 | S | 3 | 1 | 3 |
| vless | G1 | S | 3 | 2 | 0 |
| vless | G1 | S | 3 | 3 | 15 |
| vless | G1 | S | 3 | 4 | 2 |
| vless | G1 | S | 3 | 5 | 0 |
| vless | G1 | S | 4 | 0 | 0 |
| vless | G1 | S | 4 | 1 | 0 |
| vless | G1 | S | 4 | 2 | 0 |
| vless | G1 | S | 4 | 3 | 1 |
| vless | G1 | S | 4 | 4 | 18 |
| vless | G1 | S | 4 | 5 | 1 |
| vless | G1 | S | 5 | 0 | 1 |
| vless | G1 | S | 5 | 1 | 0 |
| vless | G1 | S | 5 | 2 | 0 |
| vless | G1 | S | 5 | 3 | 0 |
| vless | G1 | S | 5 | 4 | 1 |
| vless | G1 | S | 5 | 5 | 18 |
| vless | G1 | L-P | 0 | 0 | 14 |
| vless | G1 | L-P | 0 | 1 | 5 |
| vless | G1 | L-P | 0 | 2 | 1 |
| vless | G1 | L-P | 0 | 3 | 0 |
| vless | G1 | L-P | 0 | 4 | 0 |
| vless | G1 | L-P | 0 | 5 | 0 |
| vless | G1 | L-P | 1 | 0 | 1 |
| vless | G1 | L-P | 1 | 1 | 18 |
| vless | G1 | L-P | 1 | 2 | 0 |
| vless | G1 | L-P | 1 | 3 | 1 |
| vless | G1 | L-P | 1 | 4 | 0 |
| vless | G1 | L-P | 1 | 5 | 0 |
| vless | G1 | L-P | 2 | 0 | 0 |
| vless | G1 | L-P | 2 | 1 | 0 |
| vless | G1 | L-P | 2 | 2 | 18 |
| vless | G1 | L-P | 2 | 3 | 0 |
| vless | G1 | L-P | 2 | 4 | 2 |
| vless | G1 | L-P | 2 | 5 | 0 |
| vless | G1 | L-P | 3 | 0 | 0 |
| vless | G1 | L-P | 3 | 1 | 3 |
| vless | G1 | L-P | 3 | 2 | 0 |
| vless | G1 | L-P | 3 | 3 | 15 |
| vless | G1 | L-P | 3 | 4 | 2 |
| vless | G1 | L-P | 3 | 5 | 0 |
| vless | G1 | L-P | 4 | 0 | 0 |
| vless | G1 | L-P | 4 | 1 | 0 |
| vless | G1 | L-P | 4 | 2 | 0 |
| vless | G1 | L-P | 4 | 3 | 0 |
| vless | G1 | L-P | 4 | 4 | 17 |
| vless | G1 | L-P | 4 | 5 | 3 |
| vless | G1 | L-P | 5 | 0 | 1 |
| vless | G1 | L-P | 5 | 1 | 0 |
| vless | G1 | L-P | 5 | 2 | 0 |
| vless | G1 | L-P | 5 | 3 | 0 |
| vless | G1 | L-P | 5 | 4 | 1 |
| vless | G1 | L-P | 5 | 5 | 18 |
| vless | G2 | PP | 0 | 0 | 17 |
| vless | G2 | PP | 0 | 1 | 2 |
| vless | G2 | PP | 0 | 2 | 1 |
| vless | G2 | PP | 0 | 3 | 0 |
| vless | G2 | PP | 0 | 4 | 0 |
| vless | G2 | PP | 0 | 5 | 0 |
| vless | G2 | PP | 1 | 0 | 2 |
| vless | G2 | PP | 1 | 1 | 15 |
| vless | G2 | PP | 1 | 2 | 0 |
| vless | G2 | PP | 1 | 3 | 3 |
| vless | G2 | PP | 1 | 4 | 0 |
| vless | G2 | PP | 1 | 5 | 0 |
| vless | G2 | PP | 2 | 0 | 0 |
| vless | G2 | PP | 2 | 1 | 0 |
| vless | G2 | PP | 2 | 2 | 19 |
| vless | G2 | PP | 2 | 3 | 0 |
| vless | G2 | PP | 2 | 4 | 1 |
| vless | G2 | PP | 2 | 5 | 0 |
| vless | G2 | PP | 3 | 0 | 1 |
| vless | G2 | PP | 3 | 1 | 4 |
| vless | G2 | PP | 3 | 2 | 0 |
| vless | G2 | PP | 3 | 3 | 14 |
| vless | G2 | PP | 3 | 4 | 0 |
| vless | G2 | PP | 3 | 5 | 1 |
| vless | G2 | PP | 4 | 0 | 0 |
| vless | G2 | PP | 4 | 1 | 0 |
| vless | G2 | PP | 4 | 2 | 0 |
| vless | G2 | PP | 4 | 3 | 1 |
| vless | G2 | PP | 4 | 4 | 17 |
| vless | G2 | PP | 4 | 5 | 2 |
| vless | G2 | PP | 5 | 0 | 1 |
| vless | G2 | PP | 5 | 1 | 0 |
| vless | G2 | PP | 5 | 2 | 0 |
| vless | G2 | PP | 5 | 3 | 0 |
| vless | G2 | PP | 5 | 4 | 6 |
| vless | G2 | PP | 5 | 5 | 13 |
| vless | G2 | PC-LIN | 0 | 0 | 18 |
| vless | G2 | PC-LIN | 0 | 1 | 1 |
| vless | G2 | PC-LIN | 0 | 2 | 1 |
| vless | G2 | PC-LIN | 0 | 3 | 0 |
| vless | G2 | PC-LIN | 0 | 4 | 0 |
| vless | G2 | PC-LIN | 0 | 5 | 0 |
| vless | G2 | PC-LIN | 1 | 0 | 3 |
| vless | G2 | PC-LIN | 1 | 1 | 14 |
| vless | G2 | PC-LIN | 1 | 2 | 0 |
| vless | G2 | PC-LIN | 1 | 3 | 3 |
| vless | G2 | PC-LIN | 1 | 4 | 0 |
| vless | G2 | PC-LIN | 1 | 5 | 0 |
| vless | G2 | PC-LIN | 2 | 0 | 0 |
| vless | G2 | PC-LIN | 2 | 1 | 0 |
| vless | G2 | PC-LIN | 2 | 2 | 17 |
| vless | G2 | PC-LIN | 2 | 3 | 0 |
| vless | G2 | PC-LIN | 2 | 4 | 2 |
| vless | G2 | PC-LIN | 2 | 5 | 1 |
| vless | G2 | PC-LIN | 3 | 0 | 1 |
| vless | G2 | PC-LIN | 3 | 1 | 4 |
| vless | G2 | PC-LIN | 3 | 2 | 0 |
| vless | G2 | PC-LIN | 3 | 3 | 14 |
| vless | G2 | PC-LIN | 3 | 4 | 0 |
| vless | G2 | PC-LIN | 3 | 5 | 1 |
| vless | G2 | PC-LIN | 4 | 0 | 0 |
| vless | G2 | PC-LIN | 4 | 1 | 0 |
| vless | G2 | PC-LIN | 4 | 2 | 0 |
| vless | G2 | PC-LIN | 4 | 3 | 0 |
| vless | G2 | PC-LIN | 4 | 4 | 17 |
| vless | G2 | PC-LIN | 4 | 5 | 3 |
| vless | G2 | PC-LIN | 5 | 0 | 1 |
| vless | G2 | PC-LIN | 5 | 1 | 0 |
| vless | G2 | PC-LIN | 5 | 2 | 0 |
| vless | G2 | PC-LIN | 5 | 3 | 0 |
| vless | G2 | PC-LIN | 5 | 4 | 5 |
| vless | G2 | PC-LIN | 5 | 5 | 14 |
| vless | G2 | PC-LOCAL4 | 0 | 0 | 18 |
| vless | G2 | PC-LOCAL4 | 0 | 1 | 1 |
| vless | G2 | PC-LOCAL4 | 0 | 2 | 1 |
| vless | G2 | PC-LOCAL4 | 0 | 3 | 0 |
| vless | G2 | PC-LOCAL4 | 0 | 4 | 0 |
| vless | G2 | PC-LOCAL4 | 0 | 5 | 0 |
| vless | G2 | PC-LOCAL4 | 1 | 0 | 3 |
| vless | G2 | PC-LOCAL4 | 1 | 1 | 14 |
| vless | G2 | PC-LOCAL4 | 1 | 2 | 0 |
| vless | G2 | PC-LOCAL4 | 1 | 3 | 3 |
| vless | G2 | PC-LOCAL4 | 1 | 4 | 0 |
| vless | G2 | PC-LOCAL4 | 1 | 5 | 0 |
| vless | G2 | PC-LOCAL4 | 2 | 0 | 0 |
| vless | G2 | PC-LOCAL4 | 2 | 1 | 0 |
| vless | G2 | PC-LOCAL4 | 2 | 2 | 17 |
| vless | G2 | PC-LOCAL4 | 2 | 3 | 0 |
| vless | G2 | PC-LOCAL4 | 2 | 4 | 2 |
| vless | G2 | PC-LOCAL4 | 2 | 5 | 1 |
| vless | G2 | PC-LOCAL4 | 3 | 0 | 1 |
| vless | G2 | PC-LOCAL4 | 3 | 1 | 4 |
| vless | G2 | PC-LOCAL4 | 3 | 2 | 0 |
| vless | G2 | PC-LOCAL4 | 3 | 3 | 14 |
| vless | G2 | PC-LOCAL4 | 3 | 4 | 0 |
| vless | G2 | PC-LOCAL4 | 3 | 5 | 1 |
| vless | G2 | PC-LOCAL4 | 4 | 0 | 0 |
| vless | G2 | PC-LOCAL4 | 4 | 1 | 0 |
| vless | G2 | PC-LOCAL4 | 4 | 2 | 0 |
| vless | G2 | PC-LOCAL4 | 4 | 3 | 0 |
| vless | G2 | PC-LOCAL4 | 4 | 4 | 17 |
| vless | G2 | PC-LOCAL4 | 4 | 5 | 3 |
| vless | G2 | PC-LOCAL4 | 5 | 0 | 1 |
| vless | G2 | PC-LOCAL4 | 5 | 1 | 0 |
| vless | G2 | PC-LOCAL4 | 5 | 2 | 0 |
| vless | G2 | PC-LOCAL4 | 5 | 3 | 0 |
| vless | G2 | PC-LOCAL4 | 5 | 4 | 5 |
| vless | G2 | PC-LOCAL4 | 5 | 5 | 14 |
| vless | G2 | PC-FOURIER8 | 0 | 0 | 18 |
| vless | G2 | PC-FOURIER8 | 0 | 1 | 1 |
| vless | G2 | PC-FOURIER8 | 0 | 2 | 1 |
| vless | G2 | PC-FOURIER8 | 0 | 3 | 0 |
| vless | G2 | PC-FOURIER8 | 0 | 4 | 0 |
| vless | G2 | PC-FOURIER8 | 0 | 5 | 0 |
| vless | G2 | PC-FOURIER8 | 1 | 0 | 3 |
| vless | G2 | PC-FOURIER8 | 1 | 1 | 14 |
| vless | G2 | PC-FOURIER8 | 1 | 2 | 0 |
| vless | G2 | PC-FOURIER8 | 1 | 3 | 3 |
| vless | G2 | PC-FOURIER8 | 1 | 4 | 0 |
| vless | G2 | PC-FOURIER8 | 1 | 5 | 0 |
| vless | G2 | PC-FOURIER8 | 2 | 0 | 0 |
| vless | G2 | PC-FOURIER8 | 2 | 1 | 0 |
| vless | G2 | PC-FOURIER8 | 2 | 2 | 17 |
| vless | G2 | PC-FOURIER8 | 2 | 3 | 0 |
| vless | G2 | PC-FOURIER8 | 2 | 4 | 2 |
| vless | G2 | PC-FOURIER8 | 2 | 5 | 1 |
| vless | G2 | PC-FOURIER8 | 3 | 0 | 1 |
| vless | G2 | PC-FOURIER8 | 3 | 1 | 4 |
| vless | G2 | PC-FOURIER8 | 3 | 2 | 0 |
| vless | G2 | PC-FOURIER8 | 3 | 3 | 14 |
| vless | G2 | PC-FOURIER8 | 3 | 4 | 0 |
| vless | G2 | PC-FOURIER8 | 3 | 5 | 1 |
| vless | G2 | PC-FOURIER8 | 4 | 0 | 0 |
| vless | G2 | PC-FOURIER8 | 4 | 1 | 0 |
| vless | G2 | PC-FOURIER8 | 4 | 2 | 0 |
| vless | G2 | PC-FOURIER8 | 4 | 3 | 0 |
| vless | G2 | PC-FOURIER8 | 4 | 4 | 17 |
| vless | G2 | PC-FOURIER8 | 4 | 5 | 3 |
| vless | G2 | PC-FOURIER8 | 5 | 0 | 1 |
| vless | G2 | PC-FOURIER8 | 5 | 1 | 0 |
| vless | G2 | PC-FOURIER8 | 5 | 2 | 0 |
| vless | G2 | PC-FOURIER8 | 5 | 3 | 0 |
| vless | G2 | PC-FOURIER8 | 5 | 4 | 5 |
| vless | G2 | PC-FOURIER8 | 5 | 5 | 14 |
| vless | G2 | PC-LIN-PERM | 0 | 0 | 18 |
| vless | G2 | PC-LIN-PERM | 0 | 1 | 1 |
| vless | G2 | PC-LIN-PERM | 0 | 2 | 1 |
| vless | G2 | PC-LIN-PERM | 0 | 3 | 0 |
| vless | G2 | PC-LIN-PERM | 0 | 4 | 0 |
| vless | G2 | PC-LIN-PERM | 0 | 5 | 0 |
| vless | G2 | PC-LIN-PERM | 1 | 0 | 2 |
| vless | G2 | PC-LIN-PERM | 1 | 1 | 15 |
| vless | G2 | PC-LIN-PERM | 1 | 2 | 0 |
| vless | G2 | PC-LIN-PERM | 1 | 3 | 3 |
| vless | G2 | PC-LIN-PERM | 1 | 4 | 0 |
| vless | G2 | PC-LIN-PERM | 1 | 5 | 0 |
| vless | G2 | PC-LIN-PERM | 2 | 0 | 0 |
| vless | G2 | PC-LIN-PERM | 2 | 1 | 0 |
| vless | G2 | PC-LIN-PERM | 2 | 2 | 18 |
| vless | G2 | PC-LIN-PERM | 2 | 3 | 0 |
| vless | G2 | PC-LIN-PERM | 2 | 4 | 1 |
| vless | G2 | PC-LIN-PERM | 2 | 5 | 1 |
| vless | G2 | PC-LIN-PERM | 3 | 0 | 1 |
| vless | G2 | PC-LIN-PERM | 3 | 1 | 4 |
| vless | G2 | PC-LIN-PERM | 3 | 2 | 0 |
| vless | G2 | PC-LIN-PERM | 3 | 3 | 14 |
| vless | G2 | PC-LIN-PERM | 3 | 4 | 0 |
| vless | G2 | PC-LIN-PERM | 3 | 5 | 1 |
| vless | G2 | PC-LIN-PERM | 4 | 0 | 0 |
| vless | G2 | PC-LIN-PERM | 4 | 1 | 0 |
| vless | G2 | PC-LIN-PERM | 4 | 2 | 0 |
| vless | G2 | PC-LIN-PERM | 4 | 3 | 1 |
| vless | G2 | PC-LIN-PERM | 4 | 4 | 17 |
| vless | G2 | PC-LIN-PERM | 4 | 5 | 2 |
| vless | G2 | PC-LIN-PERM | 5 | 0 | 1 |
| vless | G2 | PC-LIN-PERM | 5 | 1 | 0 |
| vless | G2 | PC-LIN-PERM | 5 | 2 | 0 |
| vless | G2 | PC-LIN-PERM | 5 | 3 | 0 |
| vless | G2 | PC-LIN-PERM | 5 | 4 | 2 |
| vless | G2 | PC-LIN-PERM | 5 | 5 | 17 |
| vless | G2 | PC-LOCAL4-PERM | 0 | 0 | 18 |
| vless | G2 | PC-LOCAL4-PERM | 0 | 1 | 1 |
| vless | G2 | PC-LOCAL4-PERM | 0 | 2 | 1 |
| vless | G2 | PC-LOCAL4-PERM | 0 | 3 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 0 | 4 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 1 | 0 | 2 |
| vless | G2 | PC-LOCAL4-PERM | 1 | 1 | 15 |
| vless | G2 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 1 | 3 | 3 |
| vless | G2 | PC-LOCAL4-PERM | 1 | 4 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 2 | 0 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 2 | 2 | 18 |
| vless | G2 | PC-LOCAL4-PERM | 2 | 3 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 2 | 4 | 1 |
| vless | G2 | PC-LOCAL4-PERM | 2 | 5 | 1 |
| vless | G2 | PC-LOCAL4-PERM | 3 | 0 | 1 |
| vless | G2 | PC-LOCAL4-PERM | 3 | 1 | 4 |
| vless | G2 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 3 | 3 | 14 |
| vless | G2 | PC-LOCAL4-PERM | 3 | 4 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 3 | 5 | 1 |
| vless | G2 | PC-LOCAL4-PERM | 4 | 0 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 4 | 2 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 4 | 3 | 1 |
| vless | G2 | PC-LOCAL4-PERM | 4 | 4 | 17 |
| vless | G2 | PC-LOCAL4-PERM | 4 | 5 | 2 |
| vless | G2 | PC-LOCAL4-PERM | 5 | 0 | 1 |
| vless | G2 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 5 | 2 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| vless | G2 | PC-LOCAL4-PERM | 5 | 4 | 2 |
| vless | G2 | PC-LOCAL4-PERM | 5 | 5 | 17 |
| vless | G2 | PC-FOURIER8-PERM | 0 | 0 | 18 |
| vless | G2 | PC-FOURIER8-PERM | 0 | 1 | 1 |
| vless | G2 | PC-FOURIER8-PERM | 0 | 2 | 1 |
| vless | G2 | PC-FOURIER8-PERM | 0 | 3 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 0 | 4 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 1 | 0 | 2 |
| vless | G2 | PC-FOURIER8-PERM | 1 | 1 | 15 |
| vless | G2 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 1 | 3 | 3 |
| vless | G2 | PC-FOURIER8-PERM | 1 | 4 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 2 | 0 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 2 | 2 | 18 |
| vless | G2 | PC-FOURIER8-PERM | 2 | 3 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 2 | 4 | 1 |
| vless | G2 | PC-FOURIER8-PERM | 2 | 5 | 1 |
| vless | G2 | PC-FOURIER8-PERM | 3 | 0 | 1 |
| vless | G2 | PC-FOURIER8-PERM | 3 | 1 | 4 |
| vless | G2 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 3 | 3 | 14 |
| vless | G2 | PC-FOURIER8-PERM | 3 | 4 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 3 | 5 | 1 |
| vless | G2 | PC-FOURIER8-PERM | 4 | 0 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 4 | 2 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 4 | 3 | 1 |
| vless | G2 | PC-FOURIER8-PERM | 4 | 4 | 17 |
| vless | G2 | PC-FOURIER8-PERM | 4 | 5 | 2 |
| vless | G2 | PC-FOURIER8-PERM | 5 | 0 | 1 |
| vless | G2 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 5 | 2 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| vless | G2 | PC-FOURIER8-PERM | 5 | 4 | 2 |
| vless | G2 | PC-FOURIER8-PERM | 5 | 5 | 17 |
| vless | G2 | PC-LOCAL4-GT | 0 | 0 | 17 |
| vless | G2 | PC-LOCAL4-GT | 0 | 1 | 1 |
| vless | G2 | PC-LOCAL4-GT | 0 | 2 | 1 |
| vless | G2 | PC-LOCAL4-GT | 0 | 3 | 1 |
| vless | G2 | PC-LOCAL4-GT | 0 | 4 | 0 |
| vless | G2 | PC-LOCAL4-GT | 0 | 5 | 0 |
| vless | G2 | PC-LOCAL4-GT | 1 | 0 | 2 |
| vless | G2 | PC-LOCAL4-GT | 1 | 1 | 15 |
| vless | G2 | PC-LOCAL4-GT | 1 | 2 | 0 |
| vless | G2 | PC-LOCAL4-GT | 1 | 3 | 3 |
| vless | G2 | PC-LOCAL4-GT | 1 | 4 | 0 |
| vless | G2 | PC-LOCAL4-GT | 1 | 5 | 0 |
| vless | G2 | PC-LOCAL4-GT | 2 | 0 | 0 |
| vless | G2 | PC-LOCAL4-GT | 2 | 1 | 0 |
| vless | G2 | PC-LOCAL4-GT | 2 | 2 | 17 |
| vless | G2 | PC-LOCAL4-GT | 2 | 3 | 0 |
| vless | G2 | PC-LOCAL4-GT | 2 | 4 | 2 |
| vless | G2 | PC-LOCAL4-GT | 2 | 5 | 1 |
| vless | G2 | PC-LOCAL4-GT | 3 | 0 | 1 |
| vless | G2 | PC-LOCAL4-GT | 3 | 1 | 4 |
| vless | G2 | PC-LOCAL4-GT | 3 | 2 | 0 |
| vless | G2 | PC-LOCAL4-GT | 3 | 3 | 14 |
| vless | G2 | PC-LOCAL4-GT | 3 | 4 | 0 |
| vless | G2 | PC-LOCAL4-GT | 3 | 5 | 1 |
| vless | G2 | PC-LOCAL4-GT | 4 | 0 | 0 |
| vless | G2 | PC-LOCAL4-GT | 4 | 1 | 0 |
| vless | G2 | PC-LOCAL4-GT | 4 | 2 | 0 |
| vless | G2 | PC-LOCAL4-GT | 4 | 3 | 1 |
| vless | G2 | PC-LOCAL4-GT | 4 | 4 | 17 |
| vless | G2 | PC-LOCAL4-GT | 4 | 5 | 2 |
| vless | G2 | PC-LOCAL4-GT | 5 | 0 | 1 |
| vless | G2 | PC-LOCAL4-GT | 5 | 1 | 0 |
| vless | G2 | PC-LOCAL4-GT | 5 | 2 | 0 |
| vless | G2 | PC-LOCAL4-GT | 5 | 3 | 0 |
| vless | G2 | PC-LOCAL4-GT | 5 | 4 | 5 |
| vless | G2 | PC-LOCAL4-GT | 5 | 5 | 14 |
| vless | G2 | PC-FOURIER8-GT | 0 | 0 | 17 |
| vless | G2 | PC-FOURIER8-GT | 0 | 1 | 1 |
| vless | G2 | PC-FOURIER8-GT | 0 | 2 | 1 |
| vless | G2 | PC-FOURIER8-GT | 0 | 3 | 1 |
| vless | G2 | PC-FOURIER8-GT | 0 | 4 | 0 |
| vless | G2 | PC-FOURIER8-GT | 0 | 5 | 0 |
| vless | G2 | PC-FOURIER8-GT | 1 | 0 | 2 |
| vless | G2 | PC-FOURIER8-GT | 1 | 1 | 15 |
| vless | G2 | PC-FOURIER8-GT | 1 | 2 | 0 |
| vless | G2 | PC-FOURIER8-GT | 1 | 3 | 3 |
| vless | G2 | PC-FOURIER8-GT | 1 | 4 | 0 |
| vless | G2 | PC-FOURIER8-GT | 1 | 5 | 0 |
| vless | G2 | PC-FOURIER8-GT | 2 | 0 | 0 |
| vless | G2 | PC-FOURIER8-GT | 2 | 1 | 0 |
| vless | G2 | PC-FOURIER8-GT | 2 | 2 | 17 |
| vless | G2 | PC-FOURIER8-GT | 2 | 3 | 0 |
| vless | G2 | PC-FOURIER8-GT | 2 | 4 | 2 |
| vless | G2 | PC-FOURIER8-GT | 2 | 5 | 1 |
| vless | G2 | PC-FOURIER8-GT | 3 | 0 | 1 |
| vless | G2 | PC-FOURIER8-GT | 3 | 1 | 4 |
| vless | G2 | PC-FOURIER8-GT | 3 | 2 | 0 |
| vless | G2 | PC-FOURIER8-GT | 3 | 3 | 14 |
| vless | G2 | PC-FOURIER8-GT | 3 | 4 | 0 |
| vless | G2 | PC-FOURIER8-GT | 3 | 5 | 1 |
| vless | G2 | PC-FOURIER8-GT | 4 | 0 | 0 |
| vless | G2 | PC-FOURIER8-GT | 4 | 1 | 0 |
| vless | G2 | PC-FOURIER8-GT | 4 | 2 | 0 |
| vless | G2 | PC-FOURIER8-GT | 4 | 3 | 1 |
| vless | G2 | PC-FOURIER8-GT | 4 | 4 | 17 |
| vless | G2 | PC-FOURIER8-GT | 4 | 5 | 2 |
| vless | G2 | PC-FOURIER8-GT | 5 | 0 | 1 |
| vless | G2 | PC-FOURIER8-GT | 5 | 1 | 0 |
| vless | G2 | PC-FOURIER8-GT | 5 | 2 | 0 |
| vless | G2 | PC-FOURIER8-GT | 5 | 3 | 0 |
| vless | G2 | PC-FOURIER8-GT | 5 | 4 | 5 |
| vless | G2 | PC-FOURIER8-GT | 5 | 5 | 14 |
| vless | G2 | RR | 0 | 0 | 15 |
| vless | G2 | RR | 0 | 1 | 4 |
| vless | G2 | RR | 0 | 2 | 1 |
| vless | G2 | RR | 0 | 3 | 0 |
| vless | G2 | RR | 0 | 4 | 0 |
| vless | G2 | RR | 0 | 5 | 0 |
| vless | G2 | RR | 1 | 0 | 2 |
| vless | G2 | RR | 1 | 1 | 14 |
| vless | G2 | RR | 1 | 2 | 0 |
| vless | G2 | RR | 1 | 3 | 4 |
| vless | G2 | RR | 1 | 4 | 0 |
| vless | G2 | RR | 1 | 5 | 0 |
| vless | G2 | RR | 2 | 0 | 0 |
| vless | G2 | RR | 2 | 1 | 0 |
| vless | G2 | RR | 2 | 2 | 17 |
| vless | G2 | RR | 2 | 3 | 1 |
| vless | G2 | RR | 2 | 4 | 1 |
| vless | G2 | RR | 2 | 5 | 1 |
| vless | G2 | RR | 3 | 0 | 0 |
| vless | G2 | RR | 3 | 1 | 3 |
| vless | G2 | RR | 3 | 2 | 0 |
| vless | G2 | RR | 3 | 3 | 16 |
| vless | G2 | RR | 3 | 4 | 1 |
| vless | G2 | RR | 3 | 5 | 0 |
| vless | G2 | RR | 4 | 0 | 1 |
| vless | G2 | RR | 4 | 1 | 0 |
| vless | G2 | RR | 4 | 2 | 0 |
| vless | G2 | RR | 4 | 3 | 0 |
| vless | G2 | RR | 4 | 4 | 19 |
| vless | G2 | RR | 4 | 5 | 0 |
| vless | G2 | RR | 5 | 0 | 1 |
| vless | G2 | RR | 5 | 1 | 0 |
| vless | G2 | RR | 5 | 2 | 0 |
| vless | G2 | RR | 5 | 3 | 0 |
| vless | G2 | RR | 5 | 4 | 1 |
| vless | G2 | RR | 5 | 5 | 18 |
| vless | G2 | S | 0 | 0 | 16 |
| vless | G2 | S | 0 | 1 | 3 |
| vless | G2 | S | 0 | 2 | 1 |
| vless | G2 | S | 0 | 3 | 0 |
| vless | G2 | S | 0 | 4 | 0 |
| vless | G2 | S | 0 | 5 | 0 |
| vless | G2 | S | 1 | 0 | 2 |
| vless | G2 | S | 1 | 1 | 14 |
| vless | G2 | S | 1 | 2 | 0 |
| vless | G2 | S | 1 | 3 | 4 |
| vless | G2 | S | 1 | 4 | 0 |
| vless | G2 | S | 1 | 5 | 0 |
| vless | G2 | S | 2 | 0 | 0 |
| vless | G2 | S | 2 | 1 | 0 |
| vless | G2 | S | 2 | 2 | 18 |
| vless | G2 | S | 2 | 3 | 0 |
| vless | G2 | S | 2 | 4 | 1 |
| vless | G2 | S | 2 | 5 | 1 |
| vless | G2 | S | 3 | 0 | 0 |
| vless | G2 | S | 3 | 1 | 1 |
| vless | G2 | S | 3 | 2 | 0 |
| vless | G2 | S | 3 | 3 | 18 |
| vless | G2 | S | 3 | 4 | 1 |
| vless | G2 | S | 3 | 5 | 0 |
| vless | G2 | S | 4 | 0 | 0 |
| vless | G2 | S | 4 | 1 | 0 |
| vless | G2 | S | 4 | 2 | 0 |
| vless | G2 | S | 4 | 3 | 1 |
| vless | G2 | S | 4 | 4 | 18 |
| vless | G2 | S | 4 | 5 | 1 |
| vless | G2 | S | 5 | 0 | 1 |
| vless | G2 | S | 5 | 1 | 0 |
| vless | G2 | S | 5 | 2 | 0 |
| vless | G2 | S | 5 | 3 | 0 |
| vless | G2 | S | 5 | 4 | 1 |
| vless | G2 | S | 5 | 5 | 18 |
| vless | G2 | L-P | 0 | 0 | 18 |
| vless | G2 | L-P | 0 | 1 | 1 |
| vless | G2 | L-P | 0 | 2 | 1 |
| vless | G2 | L-P | 0 | 3 | 0 |
| vless | G2 | L-P | 0 | 4 | 0 |
| vless | G2 | L-P | 0 | 5 | 0 |
| vless | G2 | L-P | 1 | 0 | 2 |
| vless | G2 | L-P | 1 | 1 | 14 |
| vless | G2 | L-P | 1 | 2 | 0 |
| vless | G2 | L-P | 1 | 3 | 4 |
| vless | G2 | L-P | 1 | 4 | 0 |
| vless | G2 | L-P | 1 | 5 | 0 |
| vless | G2 | L-P | 2 | 0 | 0 |
| vless | G2 | L-P | 2 | 1 | 0 |
| vless | G2 | L-P | 2 | 2 | 18 |
| vless | G2 | L-P | 2 | 3 | 0 |
| vless | G2 | L-P | 2 | 4 | 1 |
| vless | G2 | L-P | 2 | 5 | 1 |
| vless | G2 | L-P | 3 | 0 | 0 |
| vless | G2 | L-P | 3 | 1 | 1 |
| vless | G2 | L-P | 3 | 2 | 0 |
| vless | G2 | L-P | 3 | 3 | 18 |
| vless | G2 | L-P | 3 | 4 | 1 |
| vless | G2 | L-P | 3 | 5 | 0 |
| vless | G2 | L-P | 4 | 0 | 0 |
| vless | G2 | L-P | 4 | 1 | 0 |
| vless | G2 | L-P | 4 | 2 | 0 |
| vless | G2 | L-P | 4 | 3 | 0 |
| vless | G2 | L-P | 4 | 4 | 19 |
| vless | G2 | L-P | 4 | 5 | 1 |
| vless | G2 | L-P | 5 | 0 | 1 |
| vless | G2 | L-P | 5 | 1 | 0 |
| vless | G2 | L-P | 5 | 2 | 0 |
| vless | G2 | L-P | 5 | 3 | 0 |
| vless | G2 | L-P | 5 | 4 | 1 |
| vless | G2 | L-P | 5 | 5 | 18 |
| trojan | G0 | PP | 0 | 0 | 17 |
| trojan | G0 | PP | 0 | 1 | 1 |
| trojan | G0 | PP | 0 | 2 | 2 |
| trojan | G0 | PP | 0 | 3 | 0 |
| trojan | G0 | PP | 0 | 4 | 0 |
| trojan | G0 | PP | 0 | 5 | 0 |
| trojan | G0 | PP | 1 | 0 | 2 |
| trojan | G0 | PP | 1 | 1 | 17 |
| trojan | G0 | PP | 1 | 2 | 0 |
| trojan | G0 | PP | 1 | 3 | 1 |
| trojan | G0 | PP | 1 | 4 | 0 |
| trojan | G0 | PP | 1 | 5 | 0 |
| trojan | G0 | PP | 2 | 0 | 0 |
| trojan | G0 | PP | 2 | 1 | 0 |
| trojan | G0 | PP | 2 | 2 | 20 |
| trojan | G0 | PP | 2 | 3 | 0 |
| trojan | G0 | PP | 2 | 4 | 0 |
| trojan | G0 | PP | 2 | 5 | 0 |
| trojan | G0 | PP | 3 | 0 | 0 |
| trojan | G0 | PP | 3 | 1 | 3 |
| trojan | G0 | PP | 3 | 2 | 0 |
| trojan | G0 | PP | 3 | 3 | 16 |
| trojan | G0 | PP | 3 | 4 | 1 |
| trojan | G0 | PP | 3 | 5 | 0 |
| trojan | G0 | PP | 4 | 0 | 1 |
| trojan | G0 | PP | 4 | 1 | 0 |
| trojan | G0 | PP | 4 | 2 | 1 |
| trojan | G0 | PP | 4 | 3 | 0 |
| trojan | G0 | PP | 4 | 4 | 8 |
| trojan | G0 | PP | 4 | 5 | 10 |
| trojan | G0 | PP | 5 | 0 | 0 |
| trojan | G0 | PP | 5 | 1 | 0 |
| trojan | G0 | PP | 5 | 2 | 0 |
| trojan | G0 | PP | 5 | 3 | 0 |
| trojan | G0 | PP | 5 | 4 | 1 |
| trojan | G0 | PP | 5 | 5 | 19 |
| trojan | G0 | PC-LIN | 0 | 0 | 17 |
| trojan | G0 | PC-LIN | 0 | 1 | 1 |
| trojan | G0 | PC-LIN | 0 | 2 | 2 |
| trojan | G0 | PC-LIN | 0 | 3 | 0 |
| trojan | G0 | PC-LIN | 0 | 4 | 0 |
| trojan | G0 | PC-LIN | 0 | 5 | 0 |
| trojan | G0 | PC-LIN | 1 | 0 | 1 |
| trojan | G0 | PC-LIN | 1 | 1 | 17 |
| trojan | G0 | PC-LIN | 1 | 2 | 0 |
| trojan | G0 | PC-LIN | 1 | 3 | 2 |
| trojan | G0 | PC-LIN | 1 | 4 | 0 |
| trojan | G0 | PC-LIN | 1 | 5 | 0 |
| trojan | G0 | PC-LIN | 2 | 0 | 0 |
| trojan | G0 | PC-LIN | 2 | 1 | 0 |
| trojan | G0 | PC-LIN | 2 | 2 | 20 |
| trojan | G0 | PC-LIN | 2 | 3 | 0 |
| trojan | G0 | PC-LIN | 2 | 4 | 0 |
| trojan | G0 | PC-LIN | 2 | 5 | 0 |
| trojan | G0 | PC-LIN | 3 | 0 | 0 |
| trojan | G0 | PC-LIN | 3 | 1 | 3 |
| trojan | G0 | PC-LIN | 3 | 2 | 0 |
| trojan | G0 | PC-LIN | 3 | 3 | 16 |
| trojan | G0 | PC-LIN | 3 | 4 | 1 |
| trojan | G0 | PC-LIN | 3 | 5 | 0 |
| trojan | G0 | PC-LIN | 4 | 0 | 1 |
| trojan | G0 | PC-LIN | 4 | 1 | 0 |
| trojan | G0 | PC-LIN | 4 | 2 | 1 |
| trojan | G0 | PC-LIN | 4 | 3 | 0 |
| trojan | G0 | PC-LIN | 4 | 4 | 9 |
| trojan | G0 | PC-LIN | 4 | 5 | 9 |
| trojan | G0 | PC-LIN | 5 | 0 | 0 |
| trojan | G0 | PC-LIN | 5 | 1 | 0 |
| trojan | G0 | PC-LIN | 5 | 2 | 1 |
| trojan | G0 | PC-LIN | 5 | 3 | 0 |
| trojan | G0 | PC-LIN | 5 | 4 | 1 |
| trojan | G0 | PC-LIN | 5 | 5 | 18 |
| trojan | G0 | PC-LOCAL4 | 0 | 0 | 17 |
| trojan | G0 | PC-LOCAL4 | 0 | 1 | 1 |
| trojan | G0 | PC-LOCAL4 | 0 | 2 | 2 |
| trojan | G0 | PC-LOCAL4 | 0 | 3 | 0 |
| trojan | G0 | PC-LOCAL4 | 0 | 4 | 0 |
| trojan | G0 | PC-LOCAL4 | 0 | 5 | 0 |
| trojan | G0 | PC-LOCAL4 | 1 | 0 | 1 |
| trojan | G0 | PC-LOCAL4 | 1 | 1 | 17 |
| trojan | G0 | PC-LOCAL4 | 1 | 2 | 0 |
| trojan | G0 | PC-LOCAL4 | 1 | 3 | 2 |
| trojan | G0 | PC-LOCAL4 | 1 | 4 | 0 |
| trojan | G0 | PC-LOCAL4 | 1 | 5 | 0 |
| trojan | G0 | PC-LOCAL4 | 2 | 0 | 0 |
| trojan | G0 | PC-LOCAL4 | 2 | 1 | 0 |
| trojan | G0 | PC-LOCAL4 | 2 | 2 | 20 |
| trojan | G0 | PC-LOCAL4 | 2 | 3 | 0 |
| trojan | G0 | PC-LOCAL4 | 2 | 4 | 0 |
| trojan | G0 | PC-LOCAL4 | 2 | 5 | 0 |
| trojan | G0 | PC-LOCAL4 | 3 | 0 | 0 |
| trojan | G0 | PC-LOCAL4 | 3 | 1 | 3 |
| trojan | G0 | PC-LOCAL4 | 3 | 2 | 0 |
| trojan | G0 | PC-LOCAL4 | 3 | 3 | 16 |
| trojan | G0 | PC-LOCAL4 | 3 | 4 | 1 |
| trojan | G0 | PC-LOCAL4 | 3 | 5 | 0 |
| trojan | G0 | PC-LOCAL4 | 4 | 0 | 1 |
| trojan | G0 | PC-LOCAL4 | 4 | 1 | 0 |
| trojan | G0 | PC-LOCAL4 | 4 | 2 | 1 |
| trojan | G0 | PC-LOCAL4 | 4 | 3 | 0 |
| trojan | G0 | PC-LOCAL4 | 4 | 4 | 9 |
| trojan | G0 | PC-LOCAL4 | 4 | 5 | 9 |
| trojan | G0 | PC-LOCAL4 | 5 | 0 | 0 |
| trojan | G0 | PC-LOCAL4 | 5 | 1 | 0 |
| trojan | G0 | PC-LOCAL4 | 5 | 2 | 1 |
| trojan | G0 | PC-LOCAL4 | 5 | 3 | 0 |
| trojan | G0 | PC-LOCAL4 | 5 | 4 | 1 |
| trojan | G0 | PC-LOCAL4 | 5 | 5 | 18 |
| trojan | G0 | PC-FOURIER8 | 0 | 0 | 17 |
| trojan | G0 | PC-FOURIER8 | 0 | 1 | 1 |
| trojan | G0 | PC-FOURIER8 | 0 | 2 | 2 |
| trojan | G0 | PC-FOURIER8 | 0 | 3 | 0 |
| trojan | G0 | PC-FOURIER8 | 0 | 4 | 0 |
| trojan | G0 | PC-FOURIER8 | 0 | 5 | 0 |
| trojan | G0 | PC-FOURIER8 | 1 | 0 | 1 |
| trojan | G0 | PC-FOURIER8 | 1 | 1 | 17 |
| trojan | G0 | PC-FOURIER8 | 1 | 2 | 0 |
| trojan | G0 | PC-FOURIER8 | 1 | 3 | 2 |
| trojan | G0 | PC-FOURIER8 | 1 | 4 | 0 |
| trojan | G0 | PC-FOURIER8 | 1 | 5 | 0 |
| trojan | G0 | PC-FOURIER8 | 2 | 0 | 0 |
| trojan | G0 | PC-FOURIER8 | 2 | 1 | 0 |
| trojan | G0 | PC-FOURIER8 | 2 | 2 | 20 |
| trojan | G0 | PC-FOURIER8 | 2 | 3 | 0 |
| trojan | G0 | PC-FOURIER8 | 2 | 4 | 0 |
| trojan | G0 | PC-FOURIER8 | 2 | 5 | 0 |
| trojan | G0 | PC-FOURIER8 | 3 | 0 | 0 |
| trojan | G0 | PC-FOURIER8 | 3 | 1 | 3 |
| trojan | G0 | PC-FOURIER8 | 3 | 2 | 0 |
| trojan | G0 | PC-FOURIER8 | 3 | 3 | 16 |
| trojan | G0 | PC-FOURIER8 | 3 | 4 | 1 |
| trojan | G0 | PC-FOURIER8 | 3 | 5 | 0 |
| trojan | G0 | PC-FOURIER8 | 4 | 0 | 1 |
| trojan | G0 | PC-FOURIER8 | 4 | 1 | 0 |
| trojan | G0 | PC-FOURIER8 | 4 | 2 | 1 |
| trojan | G0 | PC-FOURIER8 | 4 | 3 | 0 |
| trojan | G0 | PC-FOURIER8 | 4 | 4 | 9 |
| trojan | G0 | PC-FOURIER8 | 4 | 5 | 9 |
| trojan | G0 | PC-FOURIER8 | 5 | 0 | 0 |
| trojan | G0 | PC-FOURIER8 | 5 | 1 | 0 |
| trojan | G0 | PC-FOURIER8 | 5 | 2 | 1 |
| trojan | G0 | PC-FOURIER8 | 5 | 3 | 0 |
| trojan | G0 | PC-FOURIER8 | 5 | 4 | 1 |
| trojan | G0 | PC-FOURIER8 | 5 | 5 | 18 |
| trojan | G0 | PC-LIN-PERM | 0 | 0 | 17 |
| trojan | G0 | PC-LIN-PERM | 0 | 1 | 1 |
| trojan | G0 | PC-LIN-PERM | 0 | 2 | 2 |
| trojan | G0 | PC-LIN-PERM | 0 | 3 | 0 |
| trojan | G0 | PC-LIN-PERM | 0 | 4 | 0 |
| trojan | G0 | PC-LIN-PERM | 0 | 5 | 0 |
| trojan | G0 | PC-LIN-PERM | 1 | 0 | 2 |
| trojan | G0 | PC-LIN-PERM | 1 | 1 | 16 |
| trojan | G0 | PC-LIN-PERM | 1 | 2 | 0 |
| trojan | G0 | PC-LIN-PERM | 1 | 3 | 2 |
| trojan | G0 | PC-LIN-PERM | 1 | 4 | 0 |
| trojan | G0 | PC-LIN-PERM | 1 | 5 | 0 |
| trojan | G0 | PC-LIN-PERM | 2 | 0 | 0 |
| trojan | G0 | PC-LIN-PERM | 2 | 1 | 0 |
| trojan | G0 | PC-LIN-PERM | 2 | 2 | 20 |
| trojan | G0 | PC-LIN-PERM | 2 | 3 | 0 |
| trojan | G0 | PC-LIN-PERM | 2 | 4 | 0 |
| trojan | G0 | PC-LIN-PERM | 2 | 5 | 0 |
| trojan | G0 | PC-LIN-PERM | 3 | 0 | 0 |
| trojan | G0 | PC-LIN-PERM | 3 | 1 | 3 |
| trojan | G0 | PC-LIN-PERM | 3 | 2 | 0 |
| trojan | G0 | PC-LIN-PERM | 3 | 3 | 16 |
| trojan | G0 | PC-LIN-PERM | 3 | 4 | 1 |
| trojan | G0 | PC-LIN-PERM | 3 | 5 | 0 |
| trojan | G0 | PC-LIN-PERM | 4 | 0 | 1 |
| trojan | G0 | PC-LIN-PERM | 4 | 1 | 0 |
| trojan | G0 | PC-LIN-PERM | 4 | 2 | 1 |
| trojan | G0 | PC-LIN-PERM | 4 | 3 | 0 |
| trojan | G0 | PC-LIN-PERM | 4 | 4 | 9 |
| trojan | G0 | PC-LIN-PERM | 4 | 5 | 9 |
| trojan | G0 | PC-LIN-PERM | 5 | 0 | 0 |
| trojan | G0 | PC-LIN-PERM | 5 | 1 | 0 |
| trojan | G0 | PC-LIN-PERM | 5 | 2 | 1 |
| trojan | G0 | PC-LIN-PERM | 5 | 3 | 0 |
| trojan | G0 | PC-LIN-PERM | 5 | 4 | 1 |
| trojan | G0 | PC-LIN-PERM | 5 | 5 | 18 |
| trojan | G0 | PC-LOCAL4-PERM | 0 | 0 | 17 |
| trojan | G0 | PC-LOCAL4-PERM | 0 | 1 | 1 |
| trojan | G0 | PC-LOCAL4-PERM | 0 | 2 | 2 |
| trojan | G0 | PC-LOCAL4-PERM | 0 | 3 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 0 | 4 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 1 | 0 | 2 |
| trojan | G0 | PC-LOCAL4-PERM | 1 | 1 | 16 |
| trojan | G0 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 1 | 3 | 2 |
| trojan | G0 | PC-LOCAL4-PERM | 1 | 4 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 2 | 0 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 2 | 2 | 20 |
| trojan | G0 | PC-LOCAL4-PERM | 2 | 3 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 2 | 4 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 2 | 5 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 3 | 0 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 3 | 1 | 3 |
| trojan | G0 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 3 | 3 | 16 |
| trojan | G0 | PC-LOCAL4-PERM | 3 | 4 | 1 |
| trojan | G0 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 4 | 0 | 1 |
| trojan | G0 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 4 | 2 | 1 |
| trojan | G0 | PC-LOCAL4-PERM | 4 | 3 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 4 | 4 | 9 |
| trojan | G0 | PC-LOCAL4-PERM | 4 | 5 | 9 |
| trojan | G0 | PC-LOCAL4-PERM | 5 | 0 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 5 | 2 | 1 |
| trojan | G0 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| trojan | G0 | PC-LOCAL4-PERM | 5 | 4 | 1 |
| trojan | G0 | PC-LOCAL4-PERM | 5 | 5 | 18 |
| trojan | G0 | PC-FOURIER8-PERM | 0 | 0 | 17 |
| trojan | G0 | PC-FOURIER8-PERM | 0 | 1 | 1 |
| trojan | G0 | PC-FOURIER8-PERM | 0 | 2 | 2 |
| trojan | G0 | PC-FOURIER8-PERM | 0 | 3 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 0 | 4 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 1 | 0 | 2 |
| trojan | G0 | PC-FOURIER8-PERM | 1 | 1 | 16 |
| trojan | G0 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 1 | 3 | 2 |
| trojan | G0 | PC-FOURIER8-PERM | 1 | 4 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 2 | 0 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 2 | 2 | 20 |
| trojan | G0 | PC-FOURIER8-PERM | 2 | 3 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 2 | 4 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 2 | 5 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 3 | 0 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 3 | 1 | 3 |
| trojan | G0 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 3 | 3 | 16 |
| trojan | G0 | PC-FOURIER8-PERM | 3 | 4 | 1 |
| trojan | G0 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 4 | 0 | 1 |
| trojan | G0 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 4 | 2 | 1 |
| trojan | G0 | PC-FOURIER8-PERM | 4 | 3 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 4 | 4 | 9 |
| trojan | G0 | PC-FOURIER8-PERM | 4 | 5 | 9 |
| trojan | G0 | PC-FOURIER8-PERM | 5 | 0 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 5 | 2 | 1 |
| trojan | G0 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| trojan | G0 | PC-FOURIER8-PERM | 5 | 4 | 1 |
| trojan | G0 | PC-FOURIER8-PERM | 5 | 5 | 18 |
| trojan | G0 | PC-LOCAL4-GT | 0 | 0 | 17 |
| trojan | G0 | PC-LOCAL4-GT | 0 | 1 | 1 |
| trojan | G0 | PC-LOCAL4-GT | 0 | 2 | 2 |
| trojan | G0 | PC-LOCAL4-GT | 0 | 3 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 0 | 4 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 0 | 5 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 1 | 0 | 2 |
| trojan | G0 | PC-LOCAL4-GT | 1 | 1 | 17 |
| trojan | G0 | PC-LOCAL4-GT | 1 | 2 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 1 | 3 | 1 |
| trojan | G0 | PC-LOCAL4-GT | 1 | 4 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 1 | 5 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 2 | 0 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 2 | 1 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 2 | 2 | 20 |
| trojan | G0 | PC-LOCAL4-GT | 2 | 3 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 2 | 4 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 2 | 5 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 3 | 0 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 3 | 1 | 3 |
| trojan | G0 | PC-LOCAL4-GT | 3 | 2 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 3 | 3 | 16 |
| trojan | G0 | PC-LOCAL4-GT | 3 | 4 | 1 |
| trojan | G0 | PC-LOCAL4-GT | 3 | 5 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 4 | 0 | 1 |
| trojan | G0 | PC-LOCAL4-GT | 4 | 1 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 4 | 2 | 1 |
| trojan | G0 | PC-LOCAL4-GT | 4 | 3 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 4 | 4 | 9 |
| trojan | G0 | PC-LOCAL4-GT | 4 | 5 | 9 |
| trojan | G0 | PC-LOCAL4-GT | 5 | 0 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 5 | 1 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 5 | 2 | 1 |
| trojan | G0 | PC-LOCAL4-GT | 5 | 3 | 0 |
| trojan | G0 | PC-LOCAL4-GT | 5 | 4 | 1 |
| trojan | G0 | PC-LOCAL4-GT | 5 | 5 | 18 |
| trojan | G0 | PC-FOURIER8-GT | 0 | 0 | 17 |
| trojan | G0 | PC-FOURIER8-GT | 0 | 1 | 1 |
| trojan | G0 | PC-FOURIER8-GT | 0 | 2 | 2 |
| trojan | G0 | PC-FOURIER8-GT | 0 | 3 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 0 | 4 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 0 | 5 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 1 | 0 | 2 |
| trojan | G0 | PC-FOURIER8-GT | 1 | 1 | 17 |
| trojan | G0 | PC-FOURIER8-GT | 1 | 2 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 1 | 3 | 1 |
| trojan | G0 | PC-FOURIER8-GT | 1 | 4 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 1 | 5 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 2 | 0 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 2 | 1 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 2 | 2 | 20 |
| trojan | G0 | PC-FOURIER8-GT | 2 | 3 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 2 | 4 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 2 | 5 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 3 | 0 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 3 | 1 | 3 |
| trojan | G0 | PC-FOURIER8-GT | 3 | 2 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 3 | 3 | 16 |
| trojan | G0 | PC-FOURIER8-GT | 3 | 4 | 1 |
| trojan | G0 | PC-FOURIER8-GT | 3 | 5 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 4 | 0 | 1 |
| trojan | G0 | PC-FOURIER8-GT | 4 | 1 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 4 | 2 | 1 |
| trojan | G0 | PC-FOURIER8-GT | 4 | 3 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 4 | 4 | 9 |
| trojan | G0 | PC-FOURIER8-GT | 4 | 5 | 9 |
| trojan | G0 | PC-FOURIER8-GT | 5 | 0 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 5 | 1 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 5 | 2 | 1 |
| trojan | G0 | PC-FOURIER8-GT | 5 | 3 | 0 |
| trojan | G0 | PC-FOURIER8-GT | 5 | 4 | 1 |
| trojan | G0 | PC-FOURIER8-GT | 5 | 5 | 18 |
| trojan | G0 | RR | 0 | 0 | 17 |
| trojan | G0 | RR | 0 | 1 | 3 |
| trojan | G0 | RR | 0 | 2 | 0 |
| trojan | G0 | RR | 0 | 3 | 0 |
| trojan | G0 | RR | 0 | 4 | 0 |
| trojan | G0 | RR | 0 | 5 | 0 |
| trojan | G0 | RR | 1 | 0 | 2 |
| trojan | G0 | RR | 1 | 1 | 17 |
| trojan | G0 | RR | 1 | 2 | 0 |
| trojan | G0 | RR | 1 | 3 | 1 |
| trojan | G0 | RR | 1 | 4 | 0 |
| trojan | G0 | RR | 1 | 5 | 0 |
| trojan | G0 | RR | 2 | 0 | 0 |
| trojan | G0 | RR | 2 | 1 | 0 |
| trojan | G0 | RR | 2 | 2 | 20 |
| trojan | G0 | RR | 2 | 3 | 0 |
| trojan | G0 | RR | 2 | 4 | 0 |
| trojan | G0 | RR | 2 | 5 | 0 |
| trojan | G0 | RR | 3 | 0 | 0 |
| trojan | G0 | RR | 3 | 1 | 3 |
| trojan | G0 | RR | 3 | 2 | 0 |
| trojan | G0 | RR | 3 | 3 | 15 |
| trojan | G0 | RR | 3 | 4 | 2 |
| trojan | G0 | RR | 3 | 5 | 0 |
| trojan | G0 | RR | 4 | 0 | 1 |
| trojan | G0 | RR | 4 | 1 | 0 |
| trojan | G0 | RR | 4 | 2 | 0 |
| trojan | G0 | RR | 4 | 3 | 0 |
| trojan | G0 | RR | 4 | 4 | 18 |
| trojan | G0 | RR | 4 | 5 | 1 |
| trojan | G0 | RR | 5 | 0 | 0 |
| trojan | G0 | RR | 5 | 1 | 0 |
| trojan | G0 | RR | 5 | 2 | 1 |
| trojan | G0 | RR | 5 | 3 | 0 |
| trojan | G0 | RR | 5 | 4 | 1 |
| trojan | G0 | RR | 5 | 5 | 18 |
| trojan | G0 | S | 0 | 0 | 17 |
| trojan | G0 | S | 0 | 1 | 3 |
| trojan | G0 | S | 0 | 2 | 0 |
| trojan | G0 | S | 0 | 3 | 0 |
| trojan | G0 | S | 0 | 4 | 0 |
| trojan | G0 | S | 0 | 5 | 0 |
| trojan | G0 | S | 1 | 0 | 0 |
| trojan | G0 | S | 1 | 1 | 19 |
| trojan | G0 | S | 1 | 2 | 0 |
| trojan | G0 | S | 1 | 3 | 1 |
| trojan | G0 | S | 1 | 4 | 0 |
| trojan | G0 | S | 1 | 5 | 0 |
| trojan | G0 | S | 2 | 0 | 0 |
| trojan | G0 | S | 2 | 1 | 0 |
| trojan | G0 | S | 2 | 2 | 20 |
| trojan | G0 | S | 2 | 3 | 0 |
| trojan | G0 | S | 2 | 4 | 0 |
| trojan | G0 | S | 2 | 5 | 0 |
| trojan | G0 | S | 3 | 0 | 0 |
| trojan | G0 | S | 3 | 1 | 0 |
| trojan | G0 | S | 3 | 2 | 0 |
| trojan | G0 | S | 3 | 3 | 20 |
| trojan | G0 | S | 3 | 4 | 0 |
| trojan | G0 | S | 3 | 5 | 0 |
| trojan | G0 | S | 4 | 0 | 1 |
| trojan | G0 | S | 4 | 1 | 0 |
| trojan | G0 | S | 4 | 2 | 0 |
| trojan | G0 | S | 4 | 3 | 1 |
| trojan | G0 | S | 4 | 4 | 17 |
| trojan | G0 | S | 4 | 5 | 1 |
| trojan | G0 | S | 5 | 0 | 0 |
| trojan | G0 | S | 5 | 1 | 0 |
| trojan | G0 | S | 5 | 2 | 1 |
| trojan | G0 | S | 5 | 3 | 0 |
| trojan | G0 | S | 5 | 4 | 1 |
| trojan | G0 | S | 5 | 5 | 18 |
| trojan | G0 | L-P | 0 | 0 | 17 |
| trojan | G0 | L-P | 0 | 1 | 3 |
| trojan | G0 | L-P | 0 | 2 | 0 |
| trojan | G0 | L-P | 0 | 3 | 0 |
| trojan | G0 | L-P | 0 | 4 | 0 |
| trojan | G0 | L-P | 0 | 5 | 0 |
| trojan | G0 | L-P | 1 | 0 | 0 |
| trojan | G0 | L-P | 1 | 1 | 19 |
| trojan | G0 | L-P | 1 | 2 | 0 |
| trojan | G0 | L-P | 1 | 3 | 1 |
| trojan | G0 | L-P | 1 | 4 | 0 |
| trojan | G0 | L-P | 1 | 5 | 0 |
| trojan | G0 | L-P | 2 | 0 | 0 |
| trojan | G0 | L-P | 2 | 1 | 0 |
| trojan | G0 | L-P | 2 | 2 | 20 |
| trojan | G0 | L-P | 2 | 3 | 0 |
| trojan | G0 | L-P | 2 | 4 | 0 |
| trojan | G0 | L-P | 2 | 5 | 0 |
| trojan | G0 | L-P | 3 | 0 | 0 |
| trojan | G0 | L-P | 3 | 1 | 0 |
| trojan | G0 | L-P | 3 | 2 | 0 |
| trojan | G0 | L-P | 3 | 3 | 19 |
| trojan | G0 | L-P | 3 | 4 | 1 |
| trojan | G0 | L-P | 3 | 5 | 0 |
| trojan | G0 | L-P | 4 | 0 | 1 |
| trojan | G0 | L-P | 4 | 1 | 0 |
| trojan | G0 | L-P | 4 | 2 | 0 |
| trojan | G0 | L-P | 4 | 3 | 1 |
| trojan | G0 | L-P | 4 | 4 | 16 |
| trojan | G0 | L-P | 4 | 5 | 2 |
| trojan | G0 | L-P | 5 | 0 | 0 |
| trojan | G0 | L-P | 5 | 1 | 0 |
| trojan | G0 | L-P | 5 | 2 | 1 |
| trojan | G0 | L-P | 5 | 3 | 0 |
| trojan | G0 | L-P | 5 | 4 | 1 |
| trojan | G0 | L-P | 5 | 5 | 18 |
| trojan | G1 | PP | 0 | 0 | 12 |
| trojan | G1 | PP | 0 | 1 | 6 |
| trojan | G1 | PP | 0 | 2 | 0 |
| trojan | G1 | PP | 0 | 3 | 0 |
| trojan | G1 | PP | 0 | 4 | 2 |
| trojan | G1 | PP | 0 | 5 | 0 |
| trojan | G1 | PP | 1 | 0 | 0 |
| trojan | G1 | PP | 1 | 1 | 20 |
| trojan | G1 | PP | 1 | 2 | 0 |
| trojan | G1 | PP | 1 | 3 | 0 |
| trojan | G1 | PP | 1 | 4 | 0 |
| trojan | G1 | PP | 1 | 5 | 0 |
| trojan | G1 | PP | 2 | 0 | 0 |
| trojan | G1 | PP | 2 | 1 | 0 |
| trojan | G1 | PP | 2 | 2 | 19 |
| trojan | G1 | PP | 2 | 3 | 0 |
| trojan | G1 | PP | 2 | 4 | 0 |
| trojan | G1 | PP | 2 | 5 | 1 |
| trojan | G1 | PP | 3 | 0 | 0 |
| trojan | G1 | PP | 3 | 1 | 12 |
| trojan | G1 | PP | 3 | 2 | 0 |
| trojan | G1 | PP | 3 | 3 | 6 |
| trojan | G1 | PP | 3 | 4 | 2 |
| trojan | G1 | PP | 3 | 5 | 0 |
| trojan | G1 | PP | 4 | 0 | 1 |
| trojan | G1 | PP | 4 | 1 | 0 |
| trojan | G1 | PP | 4 | 2 | 0 |
| trojan | G1 | PP | 4 | 3 | 0 |
| trojan | G1 | PP | 4 | 4 | 18 |
| trojan | G1 | PP | 4 | 5 | 1 |
| trojan | G1 | PP | 5 | 0 | 0 |
| trojan | G1 | PP | 5 | 1 | 0 |
| trojan | G1 | PP | 5 | 2 | 0 |
| trojan | G1 | PP | 5 | 3 | 0 |
| trojan | G1 | PP | 5 | 4 | 1 |
| trojan | G1 | PP | 5 | 5 | 19 |
| trojan | G1 | PC-LIN | 0 | 0 | 11 |
| trojan | G1 | PC-LIN | 0 | 1 | 6 |
| trojan | G1 | PC-LIN | 0 | 2 | 0 |
| trojan | G1 | PC-LIN | 0 | 3 | 2 |
| trojan | G1 | PC-LIN | 0 | 4 | 1 |
| trojan | G1 | PC-LIN | 0 | 5 | 0 |
| trojan | G1 | PC-LIN | 1 | 0 | 0 |
| trojan | G1 | PC-LIN | 1 | 1 | 20 |
| trojan | G1 | PC-LIN | 1 | 2 | 0 |
| trojan | G1 | PC-LIN | 1 | 3 | 0 |
| trojan | G1 | PC-LIN | 1 | 4 | 0 |
| trojan | G1 | PC-LIN | 1 | 5 | 0 |
| trojan | G1 | PC-LIN | 2 | 0 | 0 |
| trojan | G1 | PC-LIN | 2 | 1 | 0 |
| trojan | G1 | PC-LIN | 2 | 2 | 19 |
| trojan | G1 | PC-LIN | 2 | 3 | 0 |
| trojan | G1 | PC-LIN | 2 | 4 | 0 |
| trojan | G1 | PC-LIN | 2 | 5 | 1 |
| trojan | G1 | PC-LIN | 3 | 0 | 0 |
| trojan | G1 | PC-LIN | 3 | 1 | 12 |
| trojan | G1 | PC-LIN | 3 | 2 | 0 |
| trojan | G1 | PC-LIN | 3 | 3 | 6 |
| trojan | G1 | PC-LIN | 3 | 4 | 2 |
| trojan | G1 | PC-LIN | 3 | 5 | 0 |
| trojan | G1 | PC-LIN | 4 | 0 | 1 |
| trojan | G1 | PC-LIN | 4 | 1 | 0 |
| trojan | G1 | PC-LIN | 4 | 2 | 0 |
| trojan | G1 | PC-LIN | 4 | 3 | 0 |
| trojan | G1 | PC-LIN | 4 | 4 | 18 |
| trojan | G1 | PC-LIN | 4 | 5 | 1 |
| trojan | G1 | PC-LIN | 5 | 0 | 1 |
| trojan | G1 | PC-LIN | 5 | 1 | 0 |
| trojan | G1 | PC-LIN | 5 | 2 | 0 |
| trojan | G1 | PC-LIN | 5 | 3 | 0 |
| trojan | G1 | PC-LIN | 5 | 4 | 1 |
| trojan | G1 | PC-LIN | 5 | 5 | 18 |
| trojan | G1 | PC-LOCAL4 | 0 | 0 | 11 |
| trojan | G1 | PC-LOCAL4 | 0 | 1 | 6 |
| trojan | G1 | PC-LOCAL4 | 0 | 2 | 0 |
| trojan | G1 | PC-LOCAL4 | 0 | 3 | 2 |
| trojan | G1 | PC-LOCAL4 | 0 | 4 | 1 |
| trojan | G1 | PC-LOCAL4 | 0 | 5 | 0 |
| trojan | G1 | PC-LOCAL4 | 1 | 0 | 0 |
| trojan | G1 | PC-LOCAL4 | 1 | 1 | 20 |
| trojan | G1 | PC-LOCAL4 | 1 | 2 | 0 |
| trojan | G1 | PC-LOCAL4 | 1 | 3 | 0 |
| trojan | G1 | PC-LOCAL4 | 1 | 4 | 0 |
| trojan | G1 | PC-LOCAL4 | 1 | 5 | 0 |
| trojan | G1 | PC-LOCAL4 | 2 | 0 | 0 |
| trojan | G1 | PC-LOCAL4 | 2 | 1 | 0 |
| trojan | G1 | PC-LOCAL4 | 2 | 2 | 19 |
| trojan | G1 | PC-LOCAL4 | 2 | 3 | 0 |
| trojan | G1 | PC-LOCAL4 | 2 | 4 | 0 |
| trojan | G1 | PC-LOCAL4 | 2 | 5 | 1 |
| trojan | G1 | PC-LOCAL4 | 3 | 0 | 0 |
| trojan | G1 | PC-LOCAL4 | 3 | 1 | 12 |
| trojan | G1 | PC-LOCAL4 | 3 | 2 | 0 |
| trojan | G1 | PC-LOCAL4 | 3 | 3 | 6 |
| trojan | G1 | PC-LOCAL4 | 3 | 4 | 2 |
| trojan | G1 | PC-LOCAL4 | 3 | 5 | 0 |
| trojan | G1 | PC-LOCAL4 | 4 | 0 | 0 |
| trojan | G1 | PC-LOCAL4 | 4 | 1 | 0 |
| trojan | G1 | PC-LOCAL4 | 4 | 2 | 0 |
| trojan | G1 | PC-LOCAL4 | 4 | 3 | 0 |
| trojan | G1 | PC-LOCAL4 | 4 | 4 | 19 |
| trojan | G1 | PC-LOCAL4 | 4 | 5 | 1 |
| trojan | G1 | PC-LOCAL4 | 5 | 0 | 1 |
| trojan | G1 | PC-LOCAL4 | 5 | 1 | 0 |
| trojan | G1 | PC-LOCAL4 | 5 | 2 | 0 |
| trojan | G1 | PC-LOCAL4 | 5 | 3 | 0 |
| trojan | G1 | PC-LOCAL4 | 5 | 4 | 1 |
| trojan | G1 | PC-LOCAL4 | 5 | 5 | 18 |
| trojan | G1 | PC-FOURIER8 | 0 | 0 | 11 |
| trojan | G1 | PC-FOURIER8 | 0 | 1 | 6 |
| trojan | G1 | PC-FOURIER8 | 0 | 2 | 0 |
| trojan | G1 | PC-FOURIER8 | 0 | 3 | 2 |
| trojan | G1 | PC-FOURIER8 | 0 | 4 | 1 |
| trojan | G1 | PC-FOURIER8 | 0 | 5 | 0 |
| trojan | G1 | PC-FOURIER8 | 1 | 0 | 0 |
| trojan | G1 | PC-FOURIER8 | 1 | 1 | 20 |
| trojan | G1 | PC-FOURIER8 | 1 | 2 | 0 |
| trojan | G1 | PC-FOURIER8 | 1 | 3 | 0 |
| trojan | G1 | PC-FOURIER8 | 1 | 4 | 0 |
| trojan | G1 | PC-FOURIER8 | 1 | 5 | 0 |
| trojan | G1 | PC-FOURIER8 | 2 | 0 | 0 |
| trojan | G1 | PC-FOURIER8 | 2 | 1 | 0 |
| trojan | G1 | PC-FOURIER8 | 2 | 2 | 19 |
| trojan | G1 | PC-FOURIER8 | 2 | 3 | 0 |
| trojan | G1 | PC-FOURIER8 | 2 | 4 | 0 |
| trojan | G1 | PC-FOURIER8 | 2 | 5 | 1 |
| trojan | G1 | PC-FOURIER8 | 3 | 0 | 0 |
| trojan | G1 | PC-FOURIER8 | 3 | 1 | 12 |
| trojan | G1 | PC-FOURIER8 | 3 | 2 | 0 |
| trojan | G1 | PC-FOURIER8 | 3 | 3 | 6 |
| trojan | G1 | PC-FOURIER8 | 3 | 4 | 2 |
| trojan | G1 | PC-FOURIER8 | 3 | 5 | 0 |
| trojan | G1 | PC-FOURIER8 | 4 | 0 | 0 |
| trojan | G1 | PC-FOURIER8 | 4 | 1 | 0 |
| trojan | G1 | PC-FOURIER8 | 4 | 2 | 0 |
| trojan | G1 | PC-FOURIER8 | 4 | 3 | 0 |
| trojan | G1 | PC-FOURIER8 | 4 | 4 | 19 |
| trojan | G1 | PC-FOURIER8 | 4 | 5 | 1 |
| trojan | G1 | PC-FOURIER8 | 5 | 0 | 1 |
| trojan | G1 | PC-FOURIER8 | 5 | 1 | 0 |
| trojan | G1 | PC-FOURIER8 | 5 | 2 | 0 |
| trojan | G1 | PC-FOURIER8 | 5 | 3 | 0 |
| trojan | G1 | PC-FOURIER8 | 5 | 4 | 1 |
| trojan | G1 | PC-FOURIER8 | 5 | 5 | 18 |
| trojan | G1 | PC-LIN-PERM | 0 | 0 | 12 |
| trojan | G1 | PC-LIN-PERM | 0 | 1 | 6 |
| trojan | G1 | PC-LIN-PERM | 0 | 2 | 0 |
| trojan | G1 | PC-LIN-PERM | 0 | 3 | 1 |
| trojan | G1 | PC-LIN-PERM | 0 | 4 | 1 |
| trojan | G1 | PC-LIN-PERM | 0 | 5 | 0 |
| trojan | G1 | PC-LIN-PERM | 1 | 0 | 0 |
| trojan | G1 | PC-LIN-PERM | 1 | 1 | 20 |
| trojan | G1 | PC-LIN-PERM | 1 | 2 | 0 |
| trojan | G1 | PC-LIN-PERM | 1 | 3 | 0 |
| trojan | G1 | PC-LIN-PERM | 1 | 4 | 0 |
| trojan | G1 | PC-LIN-PERM | 1 | 5 | 0 |
| trojan | G1 | PC-LIN-PERM | 2 | 0 | 0 |
| trojan | G1 | PC-LIN-PERM | 2 | 1 | 0 |
| trojan | G1 | PC-LIN-PERM | 2 | 2 | 19 |
| trojan | G1 | PC-LIN-PERM | 2 | 3 | 0 |
| trojan | G1 | PC-LIN-PERM | 2 | 4 | 0 |
| trojan | G1 | PC-LIN-PERM | 2 | 5 | 1 |
| trojan | G1 | PC-LIN-PERM | 3 | 0 | 0 |
| trojan | G1 | PC-LIN-PERM | 3 | 1 | 12 |
| trojan | G1 | PC-LIN-PERM | 3 | 2 | 0 |
| trojan | G1 | PC-LIN-PERM | 3 | 3 | 6 |
| trojan | G1 | PC-LIN-PERM | 3 | 4 | 2 |
| trojan | G1 | PC-LIN-PERM | 3 | 5 | 0 |
| trojan | G1 | PC-LIN-PERM | 4 | 0 | 1 |
| trojan | G1 | PC-LIN-PERM | 4 | 1 | 0 |
| trojan | G1 | PC-LIN-PERM | 4 | 2 | 0 |
| trojan | G1 | PC-LIN-PERM | 4 | 3 | 0 |
| trojan | G1 | PC-LIN-PERM | 4 | 4 | 18 |
| trojan | G1 | PC-LIN-PERM | 4 | 5 | 1 |
| trojan | G1 | PC-LIN-PERM | 5 | 0 | 0 |
| trojan | G1 | PC-LIN-PERM | 5 | 1 | 0 |
| trojan | G1 | PC-LIN-PERM | 5 | 2 | 0 |
| trojan | G1 | PC-LIN-PERM | 5 | 3 | 0 |
| trojan | G1 | PC-LIN-PERM | 5 | 4 | 1 |
| trojan | G1 | PC-LIN-PERM | 5 | 5 | 19 |
| trojan | G1 | PC-LOCAL4-PERM | 0 | 0 | 12 |
| trojan | G1 | PC-LOCAL4-PERM | 0 | 1 | 6 |
| trojan | G1 | PC-LOCAL4-PERM | 0 | 2 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 0 | 3 | 1 |
| trojan | G1 | PC-LOCAL4-PERM | 0 | 4 | 1 |
| trojan | G1 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 1 | 0 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 1 | 1 | 20 |
| trojan | G1 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 1 | 3 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 1 | 4 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 2 | 0 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 2 | 2 | 19 |
| trojan | G1 | PC-LOCAL4-PERM | 2 | 3 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 2 | 4 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 2 | 5 | 1 |
| trojan | G1 | PC-LOCAL4-PERM | 3 | 0 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 3 | 1 | 12 |
| trojan | G1 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 3 | 3 | 6 |
| trojan | G1 | PC-LOCAL4-PERM | 3 | 4 | 2 |
| trojan | G1 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 4 | 0 | 1 |
| trojan | G1 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 4 | 2 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 4 | 3 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 4 | 4 | 18 |
| trojan | G1 | PC-LOCAL4-PERM | 4 | 5 | 1 |
| trojan | G1 | PC-LOCAL4-PERM | 5 | 0 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 5 | 2 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| trojan | G1 | PC-LOCAL4-PERM | 5 | 4 | 1 |
| trojan | G1 | PC-LOCAL4-PERM | 5 | 5 | 19 |
| trojan | G1 | PC-FOURIER8-PERM | 0 | 0 | 12 |
| trojan | G1 | PC-FOURIER8-PERM | 0 | 1 | 6 |
| trojan | G1 | PC-FOURIER8-PERM | 0 | 2 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 0 | 3 | 1 |
| trojan | G1 | PC-FOURIER8-PERM | 0 | 4 | 1 |
| trojan | G1 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 1 | 0 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 1 | 1 | 20 |
| trojan | G1 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 1 | 3 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 1 | 4 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 2 | 0 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 2 | 2 | 19 |
| trojan | G1 | PC-FOURIER8-PERM | 2 | 3 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 2 | 4 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 2 | 5 | 1 |
| trojan | G1 | PC-FOURIER8-PERM | 3 | 0 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 3 | 1 | 12 |
| trojan | G1 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 3 | 3 | 6 |
| trojan | G1 | PC-FOURIER8-PERM | 3 | 4 | 2 |
| trojan | G1 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 4 | 0 | 1 |
| trojan | G1 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 4 | 2 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 4 | 3 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 4 | 4 | 18 |
| trojan | G1 | PC-FOURIER8-PERM | 4 | 5 | 1 |
| trojan | G1 | PC-FOURIER8-PERM | 5 | 0 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 5 | 2 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| trojan | G1 | PC-FOURIER8-PERM | 5 | 4 | 1 |
| trojan | G1 | PC-FOURIER8-PERM | 5 | 5 | 19 |
| trojan | G1 | PC-LOCAL4-GT | 0 | 0 | 12 |
| trojan | G1 | PC-LOCAL4-GT | 0 | 1 | 6 |
| trojan | G1 | PC-LOCAL4-GT | 0 | 2 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 0 | 3 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 0 | 4 | 2 |
| trojan | G1 | PC-LOCAL4-GT | 0 | 5 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 1 | 0 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 1 | 1 | 20 |
| trojan | G1 | PC-LOCAL4-GT | 1 | 2 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 1 | 3 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 1 | 4 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 1 | 5 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 2 | 0 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 2 | 1 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 2 | 2 | 19 |
| trojan | G1 | PC-LOCAL4-GT | 2 | 3 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 2 | 4 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 2 | 5 | 1 |
| trojan | G1 | PC-LOCAL4-GT | 3 | 0 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 3 | 1 | 12 |
| trojan | G1 | PC-LOCAL4-GT | 3 | 2 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 3 | 3 | 6 |
| trojan | G1 | PC-LOCAL4-GT | 3 | 4 | 2 |
| trojan | G1 | PC-LOCAL4-GT | 3 | 5 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 4 | 0 | 1 |
| trojan | G1 | PC-LOCAL4-GT | 4 | 1 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 4 | 2 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 4 | 3 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 4 | 4 | 18 |
| trojan | G1 | PC-LOCAL4-GT | 4 | 5 | 1 |
| trojan | G1 | PC-LOCAL4-GT | 5 | 0 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 5 | 1 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 5 | 2 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 5 | 3 | 0 |
| trojan | G1 | PC-LOCAL4-GT | 5 | 4 | 1 |
| trojan | G1 | PC-LOCAL4-GT | 5 | 5 | 19 |
| trojan | G1 | PC-FOURIER8-GT | 0 | 0 | 12 |
| trojan | G1 | PC-FOURIER8-GT | 0 | 1 | 6 |
| trojan | G1 | PC-FOURIER8-GT | 0 | 2 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 0 | 3 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 0 | 4 | 2 |
| trojan | G1 | PC-FOURIER8-GT | 0 | 5 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 1 | 0 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 1 | 1 | 20 |
| trojan | G1 | PC-FOURIER8-GT | 1 | 2 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 1 | 3 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 1 | 4 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 1 | 5 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 2 | 0 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 2 | 1 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 2 | 2 | 19 |
| trojan | G1 | PC-FOURIER8-GT | 2 | 3 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 2 | 4 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 2 | 5 | 1 |
| trojan | G1 | PC-FOURIER8-GT | 3 | 0 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 3 | 1 | 12 |
| trojan | G1 | PC-FOURIER8-GT | 3 | 2 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 3 | 3 | 6 |
| trojan | G1 | PC-FOURIER8-GT | 3 | 4 | 2 |
| trojan | G1 | PC-FOURIER8-GT | 3 | 5 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 4 | 0 | 1 |
| trojan | G1 | PC-FOURIER8-GT | 4 | 1 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 4 | 2 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 4 | 3 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 4 | 4 | 18 |
| trojan | G1 | PC-FOURIER8-GT | 4 | 5 | 1 |
| trojan | G1 | PC-FOURIER8-GT | 5 | 0 | 1 |
| trojan | G1 | PC-FOURIER8-GT | 5 | 1 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 5 | 2 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 5 | 3 | 0 |
| trojan | G1 | PC-FOURIER8-GT | 5 | 4 | 1 |
| trojan | G1 | PC-FOURIER8-GT | 5 | 5 | 18 |
| trojan | G1 | RR | 0 | 0 | 17 |
| trojan | G1 | RR | 0 | 1 | 3 |
| trojan | G1 | RR | 0 | 2 | 0 |
| trojan | G1 | RR | 0 | 3 | 0 |
| trojan | G1 | RR | 0 | 4 | 0 |
| trojan | G1 | RR | 0 | 5 | 0 |
| trojan | G1 | RR | 1 | 0 | 0 |
| trojan | G1 | RR | 1 | 1 | 18 |
| trojan | G1 | RR | 1 | 2 | 0 |
| trojan | G1 | RR | 1 | 3 | 2 |
| trojan | G1 | RR | 1 | 4 | 0 |
| trojan | G1 | RR | 1 | 5 | 0 |
| trojan | G1 | RR | 2 | 0 | 0 |
| trojan | G1 | RR | 2 | 1 | 1 |
| trojan | G1 | RR | 2 | 2 | 19 |
| trojan | G1 | RR | 2 | 3 | 0 |
| trojan | G1 | RR | 2 | 4 | 0 |
| trojan | G1 | RR | 2 | 5 | 0 |
| trojan | G1 | RR | 3 | 0 | 0 |
| trojan | G1 | RR | 3 | 1 | 0 |
| trojan | G1 | RR | 3 | 2 | 0 |
| trojan | G1 | RR | 3 | 3 | 19 |
| trojan | G1 | RR | 3 | 4 | 1 |
| trojan | G1 | RR | 3 | 5 | 0 |
| trojan | G1 | RR | 4 | 0 | 1 |
| trojan | G1 | RR | 4 | 1 | 0 |
| trojan | G1 | RR | 4 | 2 | 0 |
| trojan | G1 | RR | 4 | 3 | 1 |
| trojan | G1 | RR | 4 | 4 | 17 |
| trojan | G1 | RR | 4 | 5 | 1 |
| trojan | G1 | RR | 5 | 0 | 0 |
| trojan | G1 | RR | 5 | 1 | 0 |
| trojan | G1 | RR | 5 | 2 | 0 |
| trojan | G1 | RR | 5 | 3 | 0 |
| trojan | G1 | RR | 5 | 4 | 2 |
| trojan | G1 | RR | 5 | 5 | 18 |
| trojan | G1 | S | 0 | 0 | 18 |
| trojan | G1 | S | 0 | 1 | 2 |
| trojan | G1 | S | 0 | 2 | 0 |
| trojan | G1 | S | 0 | 3 | 0 |
| trojan | G1 | S | 0 | 4 | 0 |
| trojan | G1 | S | 0 | 5 | 0 |
| trojan | G1 | S | 1 | 0 | 0 |
| trojan | G1 | S | 1 | 1 | 19 |
| trojan | G1 | S | 1 | 2 | 0 |
| trojan | G1 | S | 1 | 3 | 1 |
| trojan | G1 | S | 1 | 4 | 0 |
| trojan | G1 | S | 1 | 5 | 0 |
| trojan | G1 | S | 2 | 0 | 0 |
| trojan | G1 | S | 2 | 1 | 0 |
| trojan | G1 | S | 2 | 2 | 20 |
| trojan | G1 | S | 2 | 3 | 0 |
| trojan | G1 | S | 2 | 4 | 0 |
| trojan | G1 | S | 2 | 5 | 0 |
| trojan | G1 | S | 3 | 0 | 0 |
| trojan | G1 | S | 3 | 1 | 1 |
| trojan | G1 | S | 3 | 2 | 0 |
| trojan | G1 | S | 3 | 3 | 19 |
| trojan | G1 | S | 3 | 4 | 0 |
| trojan | G1 | S | 3 | 5 | 0 |
| trojan | G1 | S | 4 | 0 | 1 |
| trojan | G1 | S | 4 | 1 | 0 |
| trojan | G1 | S | 4 | 2 | 0 |
| trojan | G1 | S | 4 | 3 | 0 |
| trojan | G1 | S | 4 | 4 | 18 |
| trojan | G1 | S | 4 | 5 | 1 |
| trojan | G1 | S | 5 | 0 | 0 |
| trojan | G1 | S | 5 | 1 | 0 |
| trojan | G1 | S | 5 | 2 | 1 |
| trojan | G1 | S | 5 | 3 | 0 |
| trojan | G1 | S | 5 | 4 | 2 |
| trojan | G1 | S | 5 | 5 | 17 |
| trojan | G1 | L-P | 0 | 0 | 18 |
| trojan | G1 | L-P | 0 | 1 | 2 |
| trojan | G1 | L-P | 0 | 2 | 0 |
| trojan | G1 | L-P | 0 | 3 | 0 |
| trojan | G1 | L-P | 0 | 4 | 0 |
| trojan | G1 | L-P | 0 | 5 | 0 |
| trojan | G1 | L-P | 1 | 0 | 0 |
| trojan | G1 | L-P | 1 | 1 | 19 |
| trojan | G1 | L-P | 1 | 2 | 0 |
| trojan | G1 | L-P | 1 | 3 | 1 |
| trojan | G1 | L-P | 1 | 4 | 0 |
| trojan | G1 | L-P | 1 | 5 | 0 |
| trojan | G1 | L-P | 2 | 0 | 0 |
| trojan | G1 | L-P | 2 | 1 | 0 |
| trojan | G1 | L-P | 2 | 2 | 20 |
| trojan | G1 | L-P | 2 | 3 | 0 |
| trojan | G1 | L-P | 2 | 4 | 0 |
| trojan | G1 | L-P | 2 | 5 | 0 |
| trojan | G1 | L-P | 3 | 0 | 0 |
| trojan | G1 | L-P | 3 | 1 | 1 |
| trojan | G1 | L-P | 3 | 2 | 0 |
| trojan | G1 | L-P | 3 | 3 | 19 |
| trojan | G1 | L-P | 3 | 4 | 0 |
| trojan | G1 | L-P | 3 | 5 | 0 |
| trojan | G1 | L-P | 4 | 0 | 1 |
| trojan | G1 | L-P | 4 | 1 | 0 |
| trojan | G1 | L-P | 4 | 2 | 0 |
| trojan | G1 | L-P | 4 | 3 | 1 |
| trojan | G1 | L-P | 4 | 4 | 17 |
| trojan | G1 | L-P | 4 | 5 | 1 |
| trojan | G1 | L-P | 5 | 0 | 0 |
| trojan | G1 | L-P | 5 | 1 | 0 |
| trojan | G1 | L-P | 5 | 2 | 0 |
| trojan | G1 | L-P | 5 | 3 | 0 |
| trojan | G1 | L-P | 5 | 4 | 1 |
| trojan | G1 | L-P | 5 | 5 | 19 |
| trojan | G2 | PP | 0 | 0 | 16 |
| trojan | G2 | PP | 0 | 1 | 3 |
| trojan | G2 | PP | 0 | 2 | 1 |
| trojan | G2 | PP | 0 | 3 | 0 |
| trojan | G2 | PP | 0 | 4 | 0 |
| trojan | G2 | PP | 0 | 5 | 0 |
| trojan | G2 | PP | 1 | 0 | 2 |
| trojan | G2 | PP | 1 | 1 | 17 |
| trojan | G2 | PP | 1 | 2 | 0 |
| trojan | G2 | PP | 1 | 3 | 1 |
| trojan | G2 | PP | 1 | 4 | 0 |
| trojan | G2 | PP | 1 | 5 | 0 |
| trojan | G2 | PP | 2 | 0 | 0 |
| trojan | G2 | PP | 2 | 1 | 1 |
| trojan | G2 | PP | 2 | 2 | 19 |
| trojan | G2 | PP | 2 | 3 | 0 |
| trojan | G2 | PP | 2 | 4 | 0 |
| trojan | G2 | PP | 2 | 5 | 0 |
| trojan | G2 | PP | 3 | 0 | 0 |
| trojan | G2 | PP | 3 | 1 | 1 |
| trojan | G2 | PP | 3 | 2 | 0 |
| trojan | G2 | PP | 3 | 3 | 18 |
| trojan | G2 | PP | 3 | 4 | 1 |
| trojan | G2 | PP | 3 | 5 | 0 |
| trojan | G2 | PP | 4 | 0 | 1 |
| trojan | G2 | PP | 4 | 1 | 0 |
| trojan | G2 | PP | 4 | 2 | 0 |
| trojan | G2 | PP | 4 | 3 | 0 |
| trojan | G2 | PP | 4 | 4 | 18 |
| trojan | G2 | PP | 4 | 5 | 1 |
| trojan | G2 | PP | 5 | 0 | 0 |
| trojan | G2 | PP | 5 | 1 | 0 |
| trojan | G2 | PP | 5 | 2 | 0 |
| trojan | G2 | PP | 5 | 3 | 0 |
| trojan | G2 | PP | 5 | 4 | 6 |
| trojan | G2 | PP | 5 | 5 | 14 |
| trojan | G2 | PC-LIN | 0 | 0 | 16 |
| trojan | G2 | PC-LIN | 0 | 1 | 2 |
| trojan | G2 | PC-LIN | 0 | 2 | 2 |
| trojan | G2 | PC-LIN | 0 | 3 | 0 |
| trojan | G2 | PC-LIN | 0 | 4 | 0 |
| trojan | G2 | PC-LIN | 0 | 5 | 0 |
| trojan | G2 | PC-LIN | 1 | 0 | 2 |
| trojan | G2 | PC-LIN | 1 | 1 | 17 |
| trojan | G2 | PC-LIN | 1 | 2 | 0 |
| trojan | G2 | PC-LIN | 1 | 3 | 1 |
| trojan | G2 | PC-LIN | 1 | 4 | 0 |
| trojan | G2 | PC-LIN | 1 | 5 | 0 |
| trojan | G2 | PC-LIN | 2 | 0 | 0 |
| trojan | G2 | PC-LIN | 2 | 1 | 1 |
| trojan | G2 | PC-LIN | 2 | 2 | 19 |
| trojan | G2 | PC-LIN | 2 | 3 | 0 |
| trojan | G2 | PC-LIN | 2 | 4 | 0 |
| trojan | G2 | PC-LIN | 2 | 5 | 0 |
| trojan | G2 | PC-LIN | 3 | 0 | 0 |
| trojan | G2 | PC-LIN | 3 | 1 | 1 |
| trojan | G2 | PC-LIN | 3 | 2 | 0 |
| trojan | G2 | PC-LIN | 3 | 3 | 18 |
| trojan | G2 | PC-LIN | 3 | 4 | 1 |
| trojan | G2 | PC-LIN | 3 | 5 | 0 |
| trojan | G2 | PC-LIN | 4 | 0 | 0 |
| trojan | G2 | PC-LIN | 4 | 1 | 0 |
| trojan | G2 | PC-LIN | 4 | 2 | 0 |
| trojan | G2 | PC-LIN | 4 | 3 | 0 |
| trojan | G2 | PC-LIN | 4 | 4 | 19 |
| trojan | G2 | PC-LIN | 4 | 5 | 1 |
| trojan | G2 | PC-LIN | 5 | 0 | 0 |
| trojan | G2 | PC-LIN | 5 | 1 | 0 |
| trojan | G2 | PC-LIN | 5 | 2 | 1 |
| trojan | G2 | PC-LIN | 5 | 3 | 0 |
| trojan | G2 | PC-LIN | 5 | 4 | 4 |
| trojan | G2 | PC-LIN | 5 | 5 | 15 |
| trojan | G2 | PC-LOCAL4 | 0 | 0 | 16 |
| trojan | G2 | PC-LOCAL4 | 0 | 1 | 2 |
| trojan | G2 | PC-LOCAL4 | 0 | 2 | 2 |
| trojan | G2 | PC-LOCAL4 | 0 | 3 | 0 |
| trojan | G2 | PC-LOCAL4 | 0 | 4 | 0 |
| trojan | G2 | PC-LOCAL4 | 0 | 5 | 0 |
| trojan | G2 | PC-LOCAL4 | 1 | 0 | 2 |
| trojan | G2 | PC-LOCAL4 | 1 | 1 | 17 |
| trojan | G2 | PC-LOCAL4 | 1 | 2 | 0 |
| trojan | G2 | PC-LOCAL4 | 1 | 3 | 1 |
| trojan | G2 | PC-LOCAL4 | 1 | 4 | 0 |
| trojan | G2 | PC-LOCAL4 | 1 | 5 | 0 |
| trojan | G2 | PC-LOCAL4 | 2 | 0 | 0 |
| trojan | G2 | PC-LOCAL4 | 2 | 1 | 1 |
| trojan | G2 | PC-LOCAL4 | 2 | 2 | 19 |
| trojan | G2 | PC-LOCAL4 | 2 | 3 | 0 |
| trojan | G2 | PC-LOCAL4 | 2 | 4 | 0 |
| trojan | G2 | PC-LOCAL4 | 2 | 5 | 0 |
| trojan | G2 | PC-LOCAL4 | 3 | 0 | 0 |
| trojan | G2 | PC-LOCAL4 | 3 | 1 | 1 |
| trojan | G2 | PC-LOCAL4 | 3 | 2 | 0 |
| trojan | G2 | PC-LOCAL4 | 3 | 3 | 18 |
| trojan | G2 | PC-LOCAL4 | 3 | 4 | 1 |
| trojan | G2 | PC-LOCAL4 | 3 | 5 | 0 |
| trojan | G2 | PC-LOCAL4 | 4 | 0 | 0 |
| trojan | G2 | PC-LOCAL4 | 4 | 1 | 0 |
| trojan | G2 | PC-LOCAL4 | 4 | 2 | 0 |
| trojan | G2 | PC-LOCAL4 | 4 | 3 | 0 |
| trojan | G2 | PC-LOCAL4 | 4 | 4 | 19 |
| trojan | G2 | PC-LOCAL4 | 4 | 5 | 1 |
| trojan | G2 | PC-LOCAL4 | 5 | 0 | 0 |
| trojan | G2 | PC-LOCAL4 | 5 | 1 | 0 |
| trojan | G2 | PC-LOCAL4 | 5 | 2 | 1 |
| trojan | G2 | PC-LOCAL4 | 5 | 3 | 0 |
| trojan | G2 | PC-LOCAL4 | 5 | 4 | 4 |
| trojan | G2 | PC-LOCAL4 | 5 | 5 | 15 |
| trojan | G2 | PC-FOURIER8 | 0 | 0 | 16 |
| trojan | G2 | PC-FOURIER8 | 0 | 1 | 3 |
| trojan | G2 | PC-FOURIER8 | 0 | 2 | 1 |
| trojan | G2 | PC-FOURIER8 | 0 | 3 | 0 |
| trojan | G2 | PC-FOURIER8 | 0 | 4 | 0 |
| trojan | G2 | PC-FOURIER8 | 0 | 5 | 0 |
| trojan | G2 | PC-FOURIER8 | 1 | 0 | 2 |
| trojan | G2 | PC-FOURIER8 | 1 | 1 | 17 |
| trojan | G2 | PC-FOURIER8 | 1 | 2 | 0 |
| trojan | G2 | PC-FOURIER8 | 1 | 3 | 1 |
| trojan | G2 | PC-FOURIER8 | 1 | 4 | 0 |
| trojan | G2 | PC-FOURIER8 | 1 | 5 | 0 |
| trojan | G2 | PC-FOURIER8 | 2 | 0 | 0 |
| trojan | G2 | PC-FOURIER8 | 2 | 1 | 1 |
| trojan | G2 | PC-FOURIER8 | 2 | 2 | 19 |
| trojan | G2 | PC-FOURIER8 | 2 | 3 | 0 |
| trojan | G2 | PC-FOURIER8 | 2 | 4 | 0 |
| trojan | G2 | PC-FOURIER8 | 2 | 5 | 0 |
| trojan | G2 | PC-FOURIER8 | 3 | 0 | 0 |
| trojan | G2 | PC-FOURIER8 | 3 | 1 | 1 |
| trojan | G2 | PC-FOURIER8 | 3 | 2 | 0 |
| trojan | G2 | PC-FOURIER8 | 3 | 3 | 18 |
| trojan | G2 | PC-FOURIER8 | 3 | 4 | 1 |
| trojan | G2 | PC-FOURIER8 | 3 | 5 | 0 |
| trojan | G2 | PC-FOURIER8 | 4 | 0 | 0 |
| trojan | G2 | PC-FOURIER8 | 4 | 1 | 0 |
| trojan | G2 | PC-FOURIER8 | 4 | 2 | 0 |
| trojan | G2 | PC-FOURIER8 | 4 | 3 | 0 |
| trojan | G2 | PC-FOURIER8 | 4 | 4 | 19 |
| trojan | G2 | PC-FOURIER8 | 4 | 5 | 1 |
| trojan | G2 | PC-FOURIER8 | 5 | 0 | 0 |
| trojan | G2 | PC-FOURIER8 | 5 | 1 | 0 |
| trojan | G2 | PC-FOURIER8 | 5 | 2 | 1 |
| trojan | G2 | PC-FOURIER8 | 5 | 3 | 0 |
| trojan | G2 | PC-FOURIER8 | 5 | 4 | 4 |
| trojan | G2 | PC-FOURIER8 | 5 | 5 | 15 |
| trojan | G2 | PC-LIN-PERM | 0 | 0 | 16 |
| trojan | G2 | PC-LIN-PERM | 0 | 1 | 3 |
| trojan | G2 | PC-LIN-PERM | 0 | 2 | 1 |
| trojan | G2 | PC-LIN-PERM | 0 | 3 | 0 |
| trojan | G2 | PC-LIN-PERM | 0 | 4 | 0 |
| trojan | G2 | PC-LIN-PERM | 0 | 5 | 0 |
| trojan | G2 | PC-LIN-PERM | 1 | 0 | 2 |
| trojan | G2 | PC-LIN-PERM | 1 | 1 | 17 |
| trojan | G2 | PC-LIN-PERM | 1 | 2 | 0 |
| trojan | G2 | PC-LIN-PERM | 1 | 3 | 1 |
| trojan | G2 | PC-LIN-PERM | 1 | 4 | 0 |
| trojan | G2 | PC-LIN-PERM | 1 | 5 | 0 |
| trojan | G2 | PC-LIN-PERM | 2 | 0 | 0 |
| trojan | G2 | PC-LIN-PERM | 2 | 1 | 1 |
| trojan | G2 | PC-LIN-PERM | 2 | 2 | 19 |
| trojan | G2 | PC-LIN-PERM | 2 | 3 | 0 |
| trojan | G2 | PC-LIN-PERM | 2 | 4 | 0 |
| trojan | G2 | PC-LIN-PERM | 2 | 5 | 0 |
| trojan | G2 | PC-LIN-PERM | 3 | 0 | 0 |
| trojan | G2 | PC-LIN-PERM | 3 | 1 | 1 |
| trojan | G2 | PC-LIN-PERM | 3 | 2 | 0 |
| trojan | G2 | PC-LIN-PERM | 3 | 3 | 18 |
| trojan | G2 | PC-LIN-PERM | 3 | 4 | 1 |
| trojan | G2 | PC-LIN-PERM | 3 | 5 | 0 |
| trojan | G2 | PC-LIN-PERM | 4 | 0 | 0 |
| trojan | G2 | PC-LIN-PERM | 4 | 1 | 0 |
| trojan | G2 | PC-LIN-PERM | 4 | 2 | 0 |
| trojan | G2 | PC-LIN-PERM | 4 | 3 | 0 |
| trojan | G2 | PC-LIN-PERM | 4 | 4 | 19 |
| trojan | G2 | PC-LIN-PERM | 4 | 5 | 1 |
| trojan | G2 | PC-LIN-PERM | 5 | 0 | 0 |
| trojan | G2 | PC-LIN-PERM | 5 | 1 | 0 |
| trojan | G2 | PC-LIN-PERM | 5 | 2 | 1 |
| trojan | G2 | PC-LIN-PERM | 5 | 3 | 0 |
| trojan | G2 | PC-LIN-PERM | 5 | 4 | 4 |
| trojan | G2 | PC-LIN-PERM | 5 | 5 | 15 |
| trojan | G2 | PC-LOCAL4-PERM | 0 | 0 | 16 |
| trojan | G2 | PC-LOCAL4-PERM | 0 | 1 | 3 |
| trojan | G2 | PC-LOCAL4-PERM | 0 | 2 | 1 |
| trojan | G2 | PC-LOCAL4-PERM | 0 | 3 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 0 | 4 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 1 | 0 | 2 |
| trojan | G2 | PC-LOCAL4-PERM | 1 | 1 | 17 |
| trojan | G2 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 1 | 3 | 1 |
| trojan | G2 | PC-LOCAL4-PERM | 1 | 4 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 2 | 0 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 2 | 1 | 1 |
| trojan | G2 | PC-LOCAL4-PERM | 2 | 2 | 19 |
| trojan | G2 | PC-LOCAL4-PERM | 2 | 3 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 2 | 4 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 2 | 5 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 3 | 0 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 3 | 1 | 1 |
| trojan | G2 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 3 | 3 | 18 |
| trojan | G2 | PC-LOCAL4-PERM | 3 | 4 | 1 |
| trojan | G2 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 4 | 0 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 4 | 2 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 4 | 3 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 4 | 4 | 19 |
| trojan | G2 | PC-LOCAL4-PERM | 4 | 5 | 1 |
| trojan | G2 | PC-LOCAL4-PERM | 5 | 0 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 5 | 2 | 1 |
| trojan | G2 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| trojan | G2 | PC-LOCAL4-PERM | 5 | 4 | 4 |
| trojan | G2 | PC-LOCAL4-PERM | 5 | 5 | 15 |
| trojan | G2 | PC-FOURIER8-PERM | 0 | 0 | 16 |
| trojan | G2 | PC-FOURIER8-PERM | 0 | 1 | 3 |
| trojan | G2 | PC-FOURIER8-PERM | 0 | 2 | 1 |
| trojan | G2 | PC-FOURIER8-PERM | 0 | 3 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 0 | 4 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 1 | 0 | 2 |
| trojan | G2 | PC-FOURIER8-PERM | 1 | 1 | 17 |
| trojan | G2 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 1 | 3 | 1 |
| trojan | G2 | PC-FOURIER8-PERM | 1 | 4 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 2 | 0 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 2 | 1 | 1 |
| trojan | G2 | PC-FOURIER8-PERM | 2 | 2 | 19 |
| trojan | G2 | PC-FOURIER8-PERM | 2 | 3 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 2 | 4 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 2 | 5 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 3 | 0 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 3 | 1 | 1 |
| trojan | G2 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 3 | 3 | 18 |
| trojan | G2 | PC-FOURIER8-PERM | 3 | 4 | 1 |
| trojan | G2 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 4 | 0 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 4 | 2 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 4 | 3 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 4 | 4 | 19 |
| trojan | G2 | PC-FOURIER8-PERM | 4 | 5 | 1 |
| trojan | G2 | PC-FOURIER8-PERM | 5 | 0 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 5 | 2 | 1 |
| trojan | G2 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| trojan | G2 | PC-FOURIER8-PERM | 5 | 4 | 4 |
| trojan | G2 | PC-FOURIER8-PERM | 5 | 5 | 15 |
| trojan | G2 | PC-LOCAL4-GT | 0 | 0 | 16 |
| trojan | G2 | PC-LOCAL4-GT | 0 | 1 | 2 |
| trojan | G2 | PC-LOCAL4-GT | 0 | 2 | 2 |
| trojan | G2 | PC-LOCAL4-GT | 0 | 3 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 0 | 4 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 0 | 5 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 1 | 0 | 2 |
| trojan | G2 | PC-LOCAL4-GT | 1 | 1 | 17 |
| trojan | G2 | PC-LOCAL4-GT | 1 | 2 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 1 | 3 | 1 |
| trojan | G2 | PC-LOCAL4-GT | 1 | 4 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 1 | 5 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 2 | 0 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 2 | 1 | 1 |
| trojan | G2 | PC-LOCAL4-GT | 2 | 2 | 19 |
| trojan | G2 | PC-LOCAL4-GT | 2 | 3 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 2 | 4 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 2 | 5 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 3 | 0 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 3 | 1 | 1 |
| trojan | G2 | PC-LOCAL4-GT | 3 | 2 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 3 | 3 | 18 |
| trojan | G2 | PC-LOCAL4-GT | 3 | 4 | 1 |
| trojan | G2 | PC-LOCAL4-GT | 3 | 5 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 4 | 0 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 4 | 1 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 4 | 2 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 4 | 3 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 4 | 4 | 19 |
| trojan | G2 | PC-LOCAL4-GT | 4 | 5 | 1 |
| trojan | G2 | PC-LOCAL4-GT | 5 | 0 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 5 | 1 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 5 | 2 | 1 |
| trojan | G2 | PC-LOCAL4-GT | 5 | 3 | 0 |
| trojan | G2 | PC-LOCAL4-GT | 5 | 4 | 4 |
| trojan | G2 | PC-LOCAL4-GT | 5 | 5 | 15 |
| trojan | G2 | PC-FOURIER8-GT | 0 | 0 | 16 |
| trojan | G2 | PC-FOURIER8-GT | 0 | 1 | 2 |
| trojan | G2 | PC-FOURIER8-GT | 0 | 2 | 2 |
| trojan | G2 | PC-FOURIER8-GT | 0 | 3 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 0 | 4 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 0 | 5 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 1 | 0 | 2 |
| trojan | G2 | PC-FOURIER8-GT | 1 | 1 | 17 |
| trojan | G2 | PC-FOURIER8-GT | 1 | 2 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 1 | 3 | 1 |
| trojan | G2 | PC-FOURIER8-GT | 1 | 4 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 1 | 5 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 2 | 0 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 2 | 1 | 1 |
| trojan | G2 | PC-FOURIER8-GT | 2 | 2 | 19 |
| trojan | G2 | PC-FOURIER8-GT | 2 | 3 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 2 | 4 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 2 | 5 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 3 | 0 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 3 | 1 | 1 |
| trojan | G2 | PC-FOURIER8-GT | 3 | 2 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 3 | 3 | 18 |
| trojan | G2 | PC-FOURIER8-GT | 3 | 4 | 1 |
| trojan | G2 | PC-FOURIER8-GT | 3 | 5 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 4 | 0 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 4 | 1 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 4 | 2 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 4 | 3 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 4 | 4 | 19 |
| trojan | G2 | PC-FOURIER8-GT | 4 | 5 | 1 |
| trojan | G2 | PC-FOURIER8-GT | 5 | 0 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 5 | 1 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 5 | 2 | 1 |
| trojan | G2 | PC-FOURIER8-GT | 5 | 3 | 0 |
| trojan | G2 | PC-FOURIER8-GT | 5 | 4 | 3 |
| trojan | G2 | PC-FOURIER8-GT | 5 | 5 | 16 |
| trojan | G2 | RR | 0 | 0 | 16 |
| trojan | G2 | RR | 0 | 1 | 2 |
| trojan | G2 | RR | 0 | 2 | 1 |
| trojan | G2 | RR | 0 | 3 | 1 |
| trojan | G2 | RR | 0 | 4 | 0 |
| trojan | G2 | RR | 0 | 5 | 0 |
| trojan | G2 | RR | 1 | 0 | 0 |
| trojan | G2 | RR | 1 | 1 | 19 |
| trojan | G2 | RR | 1 | 2 | 0 |
| trojan | G2 | RR | 1 | 3 | 1 |
| trojan | G2 | RR | 1 | 4 | 0 |
| trojan | G2 | RR | 1 | 5 | 0 |
| trojan | G2 | RR | 2 | 0 | 0 |
| trojan | G2 | RR | 2 | 1 | 0 |
| trojan | G2 | RR | 2 | 2 | 20 |
| trojan | G2 | RR | 2 | 3 | 0 |
| trojan | G2 | RR | 2 | 4 | 0 |
| trojan | G2 | RR | 2 | 5 | 0 |
| trojan | G2 | RR | 3 | 0 | 0 |
| trojan | G2 | RR | 3 | 1 | 2 |
| trojan | G2 | RR | 3 | 2 | 0 |
| trojan | G2 | RR | 3 | 3 | 16 |
| trojan | G2 | RR | 3 | 4 | 1 |
| trojan | G2 | RR | 3 | 5 | 1 |
| trojan | G2 | RR | 4 | 0 | 0 |
| trojan | G2 | RR | 4 | 1 | 0 |
| trojan | G2 | RR | 4 | 2 | 0 |
| trojan | G2 | RR | 4 | 3 | 0 |
| trojan | G2 | RR | 4 | 4 | 20 |
| trojan | G2 | RR | 4 | 5 | 0 |
| trojan | G2 | RR | 5 | 0 | 0 |
| trojan | G2 | RR | 5 | 1 | 0 |
| trojan | G2 | RR | 5 | 2 | 0 |
| trojan | G2 | RR | 5 | 3 | 0 |
| trojan | G2 | RR | 5 | 4 | 3 |
| trojan | G2 | RR | 5 | 5 | 17 |
| trojan | G2 | S | 0 | 0 | 18 |
| trojan | G2 | S | 0 | 1 | 1 |
| trojan | G2 | S | 0 | 2 | 0 |
| trojan | G2 | S | 0 | 3 | 1 |
| trojan | G2 | S | 0 | 4 | 0 |
| trojan | G2 | S | 0 | 5 | 0 |
| trojan | G2 | S | 1 | 0 | 0 |
| trojan | G2 | S | 1 | 1 | 18 |
| trojan | G2 | S | 1 | 2 | 0 |
| trojan | G2 | S | 1 | 3 | 2 |
| trojan | G2 | S | 1 | 4 | 0 |
| trojan | G2 | S | 1 | 5 | 0 |
| trojan | G2 | S | 2 | 0 | 0 |
| trojan | G2 | S | 2 | 1 | 0 |
| trojan | G2 | S | 2 | 2 | 20 |
| trojan | G2 | S | 2 | 3 | 0 |
| trojan | G2 | S | 2 | 4 | 0 |
| trojan | G2 | S | 2 | 5 | 0 |
| trojan | G2 | S | 3 | 0 | 0 |
| trojan | G2 | S | 3 | 1 | 0 |
| trojan | G2 | S | 3 | 2 | 0 |
| trojan | G2 | S | 3 | 3 | 18 |
| trojan | G2 | S | 3 | 4 | 1 |
| trojan | G2 | S | 3 | 5 | 1 |
| trojan | G2 | S | 4 | 0 | 1 |
| trojan | G2 | S | 4 | 1 | 0 |
| trojan | G2 | S | 4 | 2 | 1 |
| trojan | G2 | S | 4 | 3 | 0 |
| trojan | G2 | S | 4 | 4 | 18 |
| trojan | G2 | S | 4 | 5 | 0 |
| trojan | G2 | S | 5 | 0 | 0 |
| trojan | G2 | S | 5 | 1 | 0 |
| trojan | G2 | S | 5 | 2 | 1 |
| trojan | G2 | S | 5 | 3 | 0 |
| trojan | G2 | S | 5 | 4 | 2 |
| trojan | G2 | S | 5 | 5 | 17 |
| trojan | G2 | L-P | 0 | 0 | 16 |
| trojan | G2 | L-P | 0 | 1 | 2 |
| trojan | G2 | L-P | 0 | 2 | 1 |
| trojan | G2 | L-P | 0 | 3 | 1 |
| trojan | G2 | L-P | 0 | 4 | 0 |
| trojan | G2 | L-P | 0 | 5 | 0 |
| trojan | G2 | L-P | 1 | 0 | 0 |
| trojan | G2 | L-P | 1 | 1 | 18 |
| trojan | G2 | L-P | 1 | 2 | 0 |
| trojan | G2 | L-P | 1 | 3 | 2 |
| trojan | G2 | L-P | 1 | 4 | 0 |
| trojan | G2 | L-P | 1 | 5 | 0 |
| trojan | G2 | L-P | 2 | 0 | 0 |
| trojan | G2 | L-P | 2 | 1 | 0 |
| trojan | G2 | L-P | 2 | 2 | 20 |
| trojan | G2 | L-P | 2 | 3 | 0 |
| trojan | G2 | L-P | 2 | 4 | 0 |
| trojan | G2 | L-P | 2 | 5 | 0 |
| trojan | G2 | L-P | 3 | 0 | 0 |
| trojan | G2 | L-P | 3 | 1 | 0 |
| trojan | G2 | L-P | 3 | 2 | 0 |
| trojan | G2 | L-P | 3 | 3 | 19 |
| trojan | G2 | L-P | 3 | 4 | 1 |
| trojan | G2 | L-P | 3 | 5 | 0 |
| trojan | G2 | L-P | 4 | 0 | 0 |
| trojan | G2 | L-P | 4 | 1 | 0 |
| trojan | G2 | L-P | 4 | 2 | 1 |
| trojan | G2 | L-P | 4 | 3 | 1 |
| trojan | G2 | L-P | 4 | 4 | 18 |
| trojan | G2 | L-P | 4 | 5 | 0 |
| trojan | G2 | L-P | 5 | 0 | 0 |
| trojan | G2 | L-P | 5 | 1 | 0 |
| trojan | G2 | L-P | 5 | 2 | 1 |
| trojan | G2 | L-P | 5 | 3 | 0 |
| trojan | G2 | L-P | 5 | 4 | 1 |
| trojan | G2 | L-P | 5 | 5 | 18 |
| vmess | G0 | PP | 0 | 0 | 14 |
| vmess | G0 | PP | 0 | 1 | 1 |
| vmess | G0 | PP | 0 | 2 | 1 |
| vmess | G0 | PP | 0 | 3 | 1 |
| vmess | G0 | PP | 0 | 4 | 3 |
| vmess | G0 | PP | 0 | 5 | 0 |
| vmess | G0 | PP | 1 | 0 | 0 |
| vmess | G0 | PP | 1 | 1 | 14 |
| vmess | G0 | PP | 1 | 2 | 2 |
| vmess | G0 | PP | 1 | 3 | 4 |
| vmess | G0 | PP | 1 | 4 | 0 |
| vmess | G0 | PP | 1 | 5 | 0 |
| vmess | G0 | PP | 2 | 0 | 0 |
| vmess | G0 | PP | 2 | 1 | 0 |
| vmess | G0 | PP | 2 | 2 | 20 |
| vmess | G0 | PP | 2 | 3 | 0 |
| vmess | G0 | PP | 2 | 4 | 0 |
| vmess | G0 | PP | 2 | 5 | 0 |
| vmess | G0 | PP | 3 | 0 | 1 |
| vmess | G0 | PP | 3 | 1 | 2 |
| vmess | G0 | PP | 3 | 2 | 0 |
| vmess | G0 | PP | 3 | 3 | 17 |
| vmess | G0 | PP | 3 | 4 | 0 |
| vmess | G0 | PP | 3 | 5 | 0 |
| vmess | G0 | PP | 4 | 0 | 0 |
| vmess | G0 | PP | 4 | 1 | 0 |
| vmess | G0 | PP | 4 | 2 | 1 |
| vmess | G0 | PP | 4 | 3 | 1 |
| vmess | G0 | PP | 4 | 4 | 11 |
| vmess | G0 | PP | 4 | 5 | 7 |
| vmess | G0 | PP | 5 | 0 | 1 |
| vmess | G0 | PP | 5 | 1 | 0 |
| vmess | G0 | PP | 5 | 2 | 0 |
| vmess | G0 | PP | 5 | 3 | 0 |
| vmess | G0 | PP | 5 | 4 | 0 |
| vmess | G0 | PP | 5 | 5 | 19 |
| vmess | G0 | PC-LIN | 0 | 0 | 14 |
| vmess | G0 | PC-LIN | 0 | 1 | 1 |
| vmess | G0 | PC-LIN | 0 | 2 | 1 |
| vmess | G0 | PC-LIN | 0 | 3 | 1 |
| vmess | G0 | PC-LIN | 0 | 4 | 3 |
| vmess | G0 | PC-LIN | 0 | 5 | 0 |
| vmess | G0 | PC-LIN | 1 | 0 | 0 |
| vmess | G0 | PC-LIN | 1 | 1 | 14 |
| vmess | G0 | PC-LIN | 1 | 2 | 2 |
| vmess | G0 | PC-LIN | 1 | 3 | 4 |
| vmess | G0 | PC-LIN | 1 | 4 | 0 |
| vmess | G0 | PC-LIN | 1 | 5 | 0 |
| vmess | G0 | PC-LIN | 2 | 0 | 0 |
| vmess | G0 | PC-LIN | 2 | 1 | 0 |
| vmess | G0 | PC-LIN | 2 | 2 | 20 |
| vmess | G0 | PC-LIN | 2 | 3 | 0 |
| vmess | G0 | PC-LIN | 2 | 4 | 0 |
| vmess | G0 | PC-LIN | 2 | 5 | 0 |
| vmess | G0 | PC-LIN | 3 | 0 | 1 |
| vmess | G0 | PC-LIN | 3 | 1 | 2 |
| vmess | G0 | PC-LIN | 3 | 2 | 0 |
| vmess | G0 | PC-LIN | 3 | 3 | 17 |
| vmess | G0 | PC-LIN | 3 | 4 | 0 |
| vmess | G0 | PC-LIN | 3 | 5 | 0 |
| vmess | G0 | PC-LIN | 4 | 0 | 0 |
| vmess | G0 | PC-LIN | 4 | 1 | 0 |
| vmess | G0 | PC-LIN | 4 | 2 | 1 |
| vmess | G0 | PC-LIN | 4 | 3 | 1 |
| vmess | G0 | PC-LIN | 4 | 4 | 10 |
| vmess | G0 | PC-LIN | 4 | 5 | 8 |
| vmess | G0 | PC-LIN | 5 | 0 | 1 |
| vmess | G0 | PC-LIN | 5 | 1 | 0 |
| vmess | G0 | PC-LIN | 5 | 2 | 0 |
| vmess | G0 | PC-LIN | 5 | 3 | 0 |
| vmess | G0 | PC-LIN | 5 | 4 | 0 |
| vmess | G0 | PC-LIN | 5 | 5 | 19 |
| vmess | G0 | PC-LOCAL4 | 0 | 0 | 14 |
| vmess | G0 | PC-LOCAL4 | 0 | 1 | 1 |
| vmess | G0 | PC-LOCAL4 | 0 | 2 | 1 |
| vmess | G0 | PC-LOCAL4 | 0 | 3 | 1 |
| vmess | G0 | PC-LOCAL4 | 0 | 4 | 3 |
| vmess | G0 | PC-LOCAL4 | 0 | 5 | 0 |
| vmess | G0 | PC-LOCAL4 | 1 | 0 | 0 |
| vmess | G0 | PC-LOCAL4 | 1 | 1 | 14 |
| vmess | G0 | PC-LOCAL4 | 1 | 2 | 2 |
| vmess | G0 | PC-LOCAL4 | 1 | 3 | 4 |
| vmess | G0 | PC-LOCAL4 | 1 | 4 | 0 |
| vmess | G0 | PC-LOCAL4 | 1 | 5 | 0 |
| vmess | G0 | PC-LOCAL4 | 2 | 0 | 0 |
| vmess | G0 | PC-LOCAL4 | 2 | 1 | 0 |
| vmess | G0 | PC-LOCAL4 | 2 | 2 | 20 |
| vmess | G0 | PC-LOCAL4 | 2 | 3 | 0 |
| vmess | G0 | PC-LOCAL4 | 2 | 4 | 0 |
| vmess | G0 | PC-LOCAL4 | 2 | 5 | 0 |
| vmess | G0 | PC-LOCAL4 | 3 | 0 | 1 |
| vmess | G0 | PC-LOCAL4 | 3 | 1 | 2 |
| vmess | G0 | PC-LOCAL4 | 3 | 2 | 0 |
| vmess | G0 | PC-LOCAL4 | 3 | 3 | 17 |
| vmess | G0 | PC-LOCAL4 | 3 | 4 | 0 |
| vmess | G0 | PC-LOCAL4 | 3 | 5 | 0 |
| vmess | G0 | PC-LOCAL4 | 4 | 0 | 0 |
| vmess | G0 | PC-LOCAL4 | 4 | 1 | 0 |
| vmess | G0 | PC-LOCAL4 | 4 | 2 | 1 |
| vmess | G0 | PC-LOCAL4 | 4 | 3 | 1 |
| vmess | G0 | PC-LOCAL4 | 4 | 4 | 10 |
| vmess | G0 | PC-LOCAL4 | 4 | 5 | 8 |
| vmess | G0 | PC-LOCAL4 | 5 | 0 | 1 |
| vmess | G0 | PC-LOCAL4 | 5 | 1 | 0 |
| vmess | G0 | PC-LOCAL4 | 5 | 2 | 0 |
| vmess | G0 | PC-LOCAL4 | 5 | 3 | 0 |
| vmess | G0 | PC-LOCAL4 | 5 | 4 | 0 |
| vmess | G0 | PC-LOCAL4 | 5 | 5 | 19 |
| vmess | G0 | PC-FOURIER8 | 0 | 0 | 14 |
| vmess | G0 | PC-FOURIER8 | 0 | 1 | 1 |
| vmess | G0 | PC-FOURIER8 | 0 | 2 | 1 |
| vmess | G0 | PC-FOURIER8 | 0 | 3 | 1 |
| vmess | G0 | PC-FOURIER8 | 0 | 4 | 3 |
| vmess | G0 | PC-FOURIER8 | 0 | 5 | 0 |
| vmess | G0 | PC-FOURIER8 | 1 | 0 | 0 |
| vmess | G0 | PC-FOURIER8 | 1 | 1 | 14 |
| vmess | G0 | PC-FOURIER8 | 1 | 2 | 2 |
| vmess | G0 | PC-FOURIER8 | 1 | 3 | 4 |
| vmess | G0 | PC-FOURIER8 | 1 | 4 | 0 |
| vmess | G0 | PC-FOURIER8 | 1 | 5 | 0 |
| vmess | G0 | PC-FOURIER8 | 2 | 0 | 0 |
| vmess | G0 | PC-FOURIER8 | 2 | 1 | 0 |
| vmess | G0 | PC-FOURIER8 | 2 | 2 | 20 |
| vmess | G0 | PC-FOURIER8 | 2 | 3 | 0 |
| vmess | G0 | PC-FOURIER8 | 2 | 4 | 0 |
| vmess | G0 | PC-FOURIER8 | 2 | 5 | 0 |
| vmess | G0 | PC-FOURIER8 | 3 | 0 | 1 |
| vmess | G0 | PC-FOURIER8 | 3 | 1 | 2 |
| vmess | G0 | PC-FOURIER8 | 3 | 2 | 0 |
| vmess | G0 | PC-FOURIER8 | 3 | 3 | 17 |
| vmess | G0 | PC-FOURIER8 | 3 | 4 | 0 |
| vmess | G0 | PC-FOURIER8 | 3 | 5 | 0 |
| vmess | G0 | PC-FOURIER8 | 4 | 0 | 0 |
| vmess | G0 | PC-FOURIER8 | 4 | 1 | 0 |
| vmess | G0 | PC-FOURIER8 | 4 | 2 | 1 |
| vmess | G0 | PC-FOURIER8 | 4 | 3 | 1 |
| vmess | G0 | PC-FOURIER8 | 4 | 4 | 10 |
| vmess | G0 | PC-FOURIER8 | 4 | 5 | 8 |
| vmess | G0 | PC-FOURIER8 | 5 | 0 | 1 |
| vmess | G0 | PC-FOURIER8 | 5 | 1 | 0 |
| vmess | G0 | PC-FOURIER8 | 5 | 2 | 0 |
| vmess | G0 | PC-FOURIER8 | 5 | 3 | 0 |
| vmess | G0 | PC-FOURIER8 | 5 | 4 | 0 |
| vmess | G0 | PC-FOURIER8 | 5 | 5 | 19 |
| vmess | G0 | PC-LIN-PERM | 0 | 0 | 13 |
| vmess | G0 | PC-LIN-PERM | 0 | 1 | 1 |
| vmess | G0 | PC-LIN-PERM | 0 | 2 | 1 |
| vmess | G0 | PC-LIN-PERM | 0 | 3 | 1 |
| vmess | G0 | PC-LIN-PERM | 0 | 4 | 4 |
| vmess | G0 | PC-LIN-PERM | 0 | 5 | 0 |
| vmess | G0 | PC-LIN-PERM | 1 | 0 | 0 |
| vmess | G0 | PC-LIN-PERM | 1 | 1 | 14 |
| vmess | G0 | PC-LIN-PERM | 1 | 2 | 2 |
| vmess | G0 | PC-LIN-PERM | 1 | 3 | 4 |
| vmess | G0 | PC-LIN-PERM | 1 | 4 | 0 |
| vmess | G0 | PC-LIN-PERM | 1 | 5 | 0 |
| vmess | G0 | PC-LIN-PERM | 2 | 0 | 0 |
| vmess | G0 | PC-LIN-PERM | 2 | 1 | 0 |
| vmess | G0 | PC-LIN-PERM | 2 | 2 | 20 |
| vmess | G0 | PC-LIN-PERM | 2 | 3 | 0 |
| vmess | G0 | PC-LIN-PERM | 2 | 4 | 0 |
| vmess | G0 | PC-LIN-PERM | 2 | 5 | 0 |
| vmess | G0 | PC-LIN-PERM | 3 | 0 | 1 |
| vmess | G0 | PC-LIN-PERM | 3 | 1 | 2 |
| vmess | G0 | PC-LIN-PERM | 3 | 2 | 0 |
| vmess | G0 | PC-LIN-PERM | 3 | 3 | 17 |
| vmess | G0 | PC-LIN-PERM | 3 | 4 | 0 |
| vmess | G0 | PC-LIN-PERM | 3 | 5 | 0 |
| vmess | G0 | PC-LIN-PERM | 4 | 0 | 0 |
| vmess | G0 | PC-LIN-PERM | 4 | 1 | 0 |
| vmess | G0 | PC-LIN-PERM | 4 | 2 | 1 |
| vmess | G0 | PC-LIN-PERM | 4 | 3 | 1 |
| vmess | G0 | PC-LIN-PERM | 4 | 4 | 10 |
| vmess | G0 | PC-LIN-PERM | 4 | 5 | 8 |
| vmess | G0 | PC-LIN-PERM | 5 | 0 | 0 |
| vmess | G0 | PC-LIN-PERM | 5 | 1 | 0 |
| vmess | G0 | PC-LIN-PERM | 5 | 2 | 0 |
| vmess | G0 | PC-LIN-PERM | 5 | 3 | 0 |
| vmess | G0 | PC-LIN-PERM | 5 | 4 | 1 |
| vmess | G0 | PC-LIN-PERM | 5 | 5 | 19 |
| vmess | G0 | PC-LOCAL4-PERM | 0 | 0 | 13 |
| vmess | G0 | PC-LOCAL4-PERM | 0 | 1 | 1 |
| vmess | G0 | PC-LOCAL4-PERM | 0 | 2 | 1 |
| vmess | G0 | PC-LOCAL4-PERM | 0 | 3 | 1 |
| vmess | G0 | PC-LOCAL4-PERM | 0 | 4 | 4 |
| vmess | G0 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 1 | 0 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 1 | 1 | 14 |
| vmess | G0 | PC-LOCAL4-PERM | 1 | 2 | 2 |
| vmess | G0 | PC-LOCAL4-PERM | 1 | 3 | 4 |
| vmess | G0 | PC-LOCAL4-PERM | 1 | 4 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 2 | 0 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 2 | 2 | 20 |
| vmess | G0 | PC-LOCAL4-PERM | 2 | 3 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 2 | 4 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 2 | 5 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 3 | 0 | 1 |
| vmess | G0 | PC-LOCAL4-PERM | 3 | 1 | 2 |
| vmess | G0 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 3 | 3 | 17 |
| vmess | G0 | PC-LOCAL4-PERM | 3 | 4 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 4 | 0 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 4 | 2 | 1 |
| vmess | G0 | PC-LOCAL4-PERM | 4 | 3 | 1 |
| vmess | G0 | PC-LOCAL4-PERM | 4 | 4 | 10 |
| vmess | G0 | PC-LOCAL4-PERM | 4 | 5 | 8 |
| vmess | G0 | PC-LOCAL4-PERM | 5 | 0 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 5 | 2 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| vmess | G0 | PC-LOCAL4-PERM | 5 | 4 | 1 |
| vmess | G0 | PC-LOCAL4-PERM | 5 | 5 | 19 |
| vmess | G0 | PC-FOURIER8-PERM | 0 | 0 | 13 |
| vmess | G0 | PC-FOURIER8-PERM | 0 | 1 | 1 |
| vmess | G0 | PC-FOURIER8-PERM | 0 | 2 | 1 |
| vmess | G0 | PC-FOURIER8-PERM | 0 | 3 | 1 |
| vmess | G0 | PC-FOURIER8-PERM | 0 | 4 | 4 |
| vmess | G0 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 1 | 0 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 1 | 1 | 14 |
| vmess | G0 | PC-FOURIER8-PERM | 1 | 2 | 2 |
| vmess | G0 | PC-FOURIER8-PERM | 1 | 3 | 4 |
| vmess | G0 | PC-FOURIER8-PERM | 1 | 4 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 2 | 0 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 2 | 2 | 20 |
| vmess | G0 | PC-FOURIER8-PERM | 2 | 3 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 2 | 4 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 2 | 5 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 3 | 0 | 1 |
| vmess | G0 | PC-FOURIER8-PERM | 3 | 1 | 2 |
| vmess | G0 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 3 | 3 | 17 |
| vmess | G0 | PC-FOURIER8-PERM | 3 | 4 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 4 | 0 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 4 | 2 | 1 |
| vmess | G0 | PC-FOURIER8-PERM | 4 | 3 | 1 |
| vmess | G0 | PC-FOURIER8-PERM | 4 | 4 | 10 |
| vmess | G0 | PC-FOURIER8-PERM | 4 | 5 | 8 |
| vmess | G0 | PC-FOURIER8-PERM | 5 | 0 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 5 | 2 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| vmess | G0 | PC-FOURIER8-PERM | 5 | 4 | 1 |
| vmess | G0 | PC-FOURIER8-PERM | 5 | 5 | 19 |
| vmess | G0 | PC-LOCAL4-GT | 0 | 0 | 14 |
| vmess | G0 | PC-LOCAL4-GT | 0 | 1 | 1 |
| vmess | G0 | PC-LOCAL4-GT | 0 | 2 | 1 |
| vmess | G0 | PC-LOCAL4-GT | 0 | 3 | 1 |
| vmess | G0 | PC-LOCAL4-GT | 0 | 4 | 3 |
| vmess | G0 | PC-LOCAL4-GT | 0 | 5 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 1 | 0 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 1 | 1 | 14 |
| vmess | G0 | PC-LOCAL4-GT | 1 | 2 | 2 |
| vmess | G0 | PC-LOCAL4-GT | 1 | 3 | 4 |
| vmess | G0 | PC-LOCAL4-GT | 1 | 4 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 1 | 5 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 2 | 0 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 2 | 1 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 2 | 2 | 20 |
| vmess | G0 | PC-LOCAL4-GT | 2 | 3 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 2 | 4 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 2 | 5 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 3 | 0 | 1 |
| vmess | G0 | PC-LOCAL4-GT | 3 | 1 | 2 |
| vmess | G0 | PC-LOCAL4-GT | 3 | 2 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 3 | 3 | 17 |
| vmess | G0 | PC-LOCAL4-GT | 3 | 4 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 3 | 5 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 4 | 0 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 4 | 1 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 4 | 2 | 1 |
| vmess | G0 | PC-LOCAL4-GT | 4 | 3 | 1 |
| vmess | G0 | PC-LOCAL4-GT | 4 | 4 | 10 |
| vmess | G0 | PC-LOCAL4-GT | 4 | 5 | 8 |
| vmess | G0 | PC-LOCAL4-GT | 5 | 0 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 5 | 1 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 5 | 2 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 5 | 3 | 0 |
| vmess | G0 | PC-LOCAL4-GT | 5 | 4 | 1 |
| vmess | G0 | PC-LOCAL4-GT | 5 | 5 | 19 |
| vmess | G0 | PC-FOURIER8-GT | 0 | 0 | 14 |
| vmess | G0 | PC-FOURIER8-GT | 0 | 1 | 1 |
| vmess | G0 | PC-FOURIER8-GT | 0 | 2 | 1 |
| vmess | G0 | PC-FOURIER8-GT | 0 | 3 | 1 |
| vmess | G0 | PC-FOURIER8-GT | 0 | 4 | 3 |
| vmess | G0 | PC-FOURIER8-GT | 0 | 5 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 1 | 0 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 1 | 1 | 14 |
| vmess | G0 | PC-FOURIER8-GT | 1 | 2 | 2 |
| vmess | G0 | PC-FOURIER8-GT | 1 | 3 | 4 |
| vmess | G0 | PC-FOURIER8-GT | 1 | 4 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 1 | 5 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 2 | 0 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 2 | 1 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 2 | 2 | 20 |
| vmess | G0 | PC-FOURIER8-GT | 2 | 3 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 2 | 4 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 2 | 5 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 3 | 0 | 1 |
| vmess | G0 | PC-FOURIER8-GT | 3 | 1 | 2 |
| vmess | G0 | PC-FOURIER8-GT | 3 | 2 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 3 | 3 | 17 |
| vmess | G0 | PC-FOURIER8-GT | 3 | 4 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 3 | 5 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 4 | 0 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 4 | 1 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 4 | 2 | 1 |
| vmess | G0 | PC-FOURIER8-GT | 4 | 3 | 1 |
| vmess | G0 | PC-FOURIER8-GT | 4 | 4 | 11 |
| vmess | G0 | PC-FOURIER8-GT | 4 | 5 | 7 |
| vmess | G0 | PC-FOURIER8-GT | 5 | 0 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 5 | 1 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 5 | 2 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 5 | 3 | 0 |
| vmess | G0 | PC-FOURIER8-GT | 5 | 4 | 1 |
| vmess | G0 | PC-FOURIER8-GT | 5 | 5 | 19 |
| vmess | G0 | RR | 0 | 0 | 15 |
| vmess | G0 | RR | 0 | 1 | 1 |
| vmess | G0 | RR | 0 | 2 | 1 |
| vmess | G0 | RR | 0 | 3 | 0 |
| vmess | G0 | RR | 0 | 4 | 2 |
| vmess | G0 | RR | 0 | 5 | 1 |
| vmess | G0 | RR | 1 | 0 | 0 |
| vmess | G0 | RR | 1 | 1 | 14 |
| vmess | G0 | RR | 1 | 2 | 0 |
| vmess | G0 | RR | 1 | 3 | 6 |
| vmess | G0 | RR | 1 | 4 | 0 |
| vmess | G0 | RR | 1 | 5 | 0 |
| vmess | G0 | RR | 2 | 0 | 0 |
| vmess | G0 | RR | 2 | 1 | 0 |
| vmess | G0 | RR | 2 | 2 | 20 |
| vmess | G0 | RR | 2 | 3 | 0 |
| vmess | G0 | RR | 2 | 4 | 0 |
| vmess | G0 | RR | 2 | 5 | 0 |
| vmess | G0 | RR | 3 | 0 | 0 |
| vmess | G0 | RR | 3 | 1 | 3 |
| vmess | G0 | RR | 3 | 2 | 0 |
| vmess | G0 | RR | 3 | 3 | 16 |
| vmess | G0 | RR | 3 | 4 | 1 |
| vmess | G0 | RR | 3 | 5 | 0 |
| vmess | G0 | RR | 4 | 0 | 2 |
| vmess | G0 | RR | 4 | 1 | 0 |
| vmess | G0 | RR | 4 | 2 | 0 |
| vmess | G0 | RR | 4 | 3 | 0 |
| vmess | G0 | RR | 4 | 4 | 18 |
| vmess | G0 | RR | 4 | 5 | 0 |
| vmess | G0 | RR | 5 | 0 | 1 |
| vmess | G0 | RR | 5 | 1 | 0 |
| vmess | G0 | RR | 5 | 2 | 0 |
| vmess | G0 | RR | 5 | 3 | 0 |
| vmess | G0 | RR | 5 | 4 | 0 |
| vmess | G0 | RR | 5 | 5 | 19 |
| vmess | G0 | S | 0 | 0 | 16 |
| vmess | G0 | S | 0 | 1 | 2 |
| vmess | G0 | S | 0 | 2 | 1 |
| vmess | G0 | S | 0 | 3 | 0 |
| vmess | G0 | S | 0 | 4 | 1 |
| vmess | G0 | S | 0 | 5 | 0 |
| vmess | G0 | S | 1 | 0 | 0 |
| vmess | G0 | S | 1 | 1 | 19 |
| vmess | G0 | S | 1 | 2 | 0 |
| vmess | G0 | S | 1 | 3 | 1 |
| vmess | G0 | S | 1 | 4 | 0 |
| vmess | G0 | S | 1 | 5 | 0 |
| vmess | G0 | S | 2 | 0 | 0 |
| vmess | G0 | S | 2 | 1 | 0 |
| vmess | G0 | S | 2 | 2 | 20 |
| vmess | G0 | S | 2 | 3 | 0 |
| vmess | G0 | S | 2 | 4 | 0 |
| vmess | G0 | S | 2 | 5 | 0 |
| vmess | G0 | S | 3 | 0 | 1 |
| vmess | G0 | S | 3 | 1 | 4 |
| vmess | G0 | S | 3 | 2 | 0 |
| vmess | G0 | S | 3 | 3 | 15 |
| vmess | G0 | S | 3 | 4 | 0 |
| vmess | G0 | S | 3 | 5 | 0 |
| vmess | G0 | S | 4 | 0 | 2 |
| vmess | G0 | S | 4 | 1 | 0 |
| vmess | G0 | S | 4 | 2 | 0 |
| vmess | G0 | S | 4 | 3 | 0 |
| vmess | G0 | S | 4 | 4 | 18 |
| vmess | G0 | S | 4 | 5 | 0 |
| vmess | G0 | S | 5 | 0 | 1 |
| vmess | G0 | S | 5 | 1 | 0 |
| vmess | G0 | S | 5 | 2 | 0 |
| vmess | G0 | S | 5 | 3 | 0 |
| vmess | G0 | S | 5 | 4 | 0 |
| vmess | G0 | S | 5 | 5 | 19 |
| vmess | G0 | L-P | 0 | 0 | 16 |
| vmess | G0 | L-P | 0 | 1 | 2 |
| vmess | G0 | L-P | 0 | 2 | 1 |
| vmess | G0 | L-P | 0 | 3 | 0 |
| vmess | G0 | L-P | 0 | 4 | 1 |
| vmess | G0 | L-P | 0 | 5 | 0 |
| vmess | G0 | L-P | 1 | 0 | 0 |
| vmess | G0 | L-P | 1 | 1 | 19 |
| vmess | G0 | L-P | 1 | 2 | 0 |
| vmess | G0 | L-P | 1 | 3 | 1 |
| vmess | G0 | L-P | 1 | 4 | 0 |
| vmess | G0 | L-P | 1 | 5 | 0 |
| vmess | G0 | L-P | 2 | 0 | 0 |
| vmess | G0 | L-P | 2 | 1 | 1 |
| vmess | G0 | L-P | 2 | 2 | 19 |
| vmess | G0 | L-P | 2 | 3 | 0 |
| vmess | G0 | L-P | 2 | 4 | 0 |
| vmess | G0 | L-P | 2 | 5 | 0 |
| vmess | G0 | L-P | 3 | 0 | 1 |
| vmess | G0 | L-P | 3 | 1 | 1 |
| vmess | G0 | L-P | 3 | 2 | 0 |
| vmess | G0 | L-P | 3 | 3 | 18 |
| vmess | G0 | L-P | 3 | 4 | 0 |
| vmess | G0 | L-P | 3 | 5 | 0 |
| vmess | G0 | L-P | 4 | 0 | 1 |
| vmess | G0 | L-P | 4 | 1 | 0 |
| vmess | G0 | L-P | 4 | 2 | 0 |
| vmess | G0 | L-P | 4 | 3 | 0 |
| vmess | G0 | L-P | 4 | 4 | 18 |
| vmess | G0 | L-P | 4 | 5 | 1 |
| vmess | G0 | L-P | 5 | 0 | 1 |
| vmess | G0 | L-P | 5 | 1 | 0 |
| vmess | G0 | L-P | 5 | 2 | 0 |
| vmess | G0 | L-P | 5 | 3 | 0 |
| vmess | G0 | L-P | 5 | 4 | 0 |
| vmess | G0 | L-P | 5 | 5 | 19 |
| vmess | G1 | PP | 0 | 0 | 10 |
| vmess | G1 | PP | 0 | 1 | 5 |
| vmess | G1 | PP | 0 | 2 | 1 |
| vmess | G1 | PP | 0 | 3 | 0 |
| vmess | G1 | PP | 0 | 4 | 4 |
| vmess | G1 | PP | 0 | 5 | 0 |
| vmess | G1 | PP | 1 | 0 | 0 |
| vmess | G1 | PP | 1 | 1 | 18 |
| vmess | G1 | PP | 1 | 2 | 0 |
| vmess | G1 | PP | 1 | 3 | 2 |
| vmess | G1 | PP | 1 | 4 | 0 |
| vmess | G1 | PP | 1 | 5 | 0 |
| vmess | G1 | PP | 2 | 0 | 1 |
| vmess | G1 | PP | 2 | 1 | 0 |
| vmess | G1 | PP | 2 | 2 | 18 |
| vmess | G1 | PP | 2 | 3 | 1 |
| vmess | G1 | PP | 2 | 4 | 0 |
| vmess | G1 | PP | 2 | 5 | 0 |
| vmess | G1 | PP | 3 | 0 | 0 |
| vmess | G1 | PP | 3 | 1 | 10 |
| vmess | G1 | PP | 3 | 2 | 0 |
| vmess | G1 | PP | 3 | 3 | 10 |
| vmess | G1 | PP | 3 | 4 | 0 |
| vmess | G1 | PP | 3 | 5 | 0 |
| vmess | G1 | PP | 4 | 0 | 0 |
| vmess | G1 | PP | 4 | 1 | 0 |
| vmess | G1 | PP | 4 | 2 | 0 |
| vmess | G1 | PP | 4 | 3 | 0 |
| vmess | G1 | PP | 4 | 4 | 19 |
| vmess | G1 | PP | 4 | 5 | 1 |
| vmess | G1 | PP | 5 | 0 | 1 |
| vmess | G1 | PP | 5 | 1 | 0 |
| vmess | G1 | PP | 5 | 2 | 0 |
| vmess | G1 | PP | 5 | 3 | 0 |
| vmess | G1 | PP | 5 | 4 | 0 |
| vmess | G1 | PP | 5 | 5 | 19 |
| vmess | G1 | PC-LIN | 0 | 0 | 10 |
| vmess | G1 | PC-LIN | 0 | 1 | 4 |
| vmess | G1 | PC-LIN | 0 | 2 | 1 |
| vmess | G1 | PC-LIN | 0 | 3 | 1 |
| vmess | G1 | PC-LIN | 0 | 4 | 4 |
| vmess | G1 | PC-LIN | 0 | 5 | 0 |
| vmess | G1 | PC-LIN | 1 | 0 | 0 |
| vmess | G1 | PC-LIN | 1 | 1 | 18 |
| vmess | G1 | PC-LIN | 1 | 2 | 0 |
| vmess | G1 | PC-LIN | 1 | 3 | 2 |
| vmess | G1 | PC-LIN | 1 | 4 | 0 |
| vmess | G1 | PC-LIN | 1 | 5 | 0 |
| vmess | G1 | PC-LIN | 2 | 0 | 1 |
| vmess | G1 | PC-LIN | 2 | 1 | 0 |
| vmess | G1 | PC-LIN | 2 | 2 | 18 |
| vmess | G1 | PC-LIN | 2 | 3 | 1 |
| vmess | G1 | PC-LIN | 2 | 4 | 0 |
| vmess | G1 | PC-LIN | 2 | 5 | 0 |
| vmess | G1 | PC-LIN | 3 | 0 | 0 |
| vmess | G1 | PC-LIN | 3 | 1 | 9 |
| vmess | G1 | PC-LIN | 3 | 2 | 0 |
| vmess | G1 | PC-LIN | 3 | 3 | 11 |
| vmess | G1 | PC-LIN | 3 | 4 | 0 |
| vmess | G1 | PC-LIN | 3 | 5 | 0 |
| vmess | G1 | PC-LIN | 4 | 0 | 0 |
| vmess | G1 | PC-LIN | 4 | 1 | 0 |
| vmess | G1 | PC-LIN | 4 | 2 | 0 |
| vmess | G1 | PC-LIN | 4 | 3 | 0 |
| vmess | G1 | PC-LIN | 4 | 4 | 20 |
| vmess | G1 | PC-LIN | 4 | 5 | 0 |
| vmess | G1 | PC-LIN | 5 | 0 | 1 |
| vmess | G1 | PC-LIN | 5 | 1 | 0 |
| vmess | G1 | PC-LIN | 5 | 2 | 0 |
| vmess | G1 | PC-LIN | 5 | 3 | 0 |
| vmess | G1 | PC-LIN | 5 | 4 | 0 |
| vmess | G1 | PC-LIN | 5 | 5 | 19 |
| vmess | G1 | PC-LOCAL4 | 0 | 0 | 10 |
| vmess | G1 | PC-LOCAL4 | 0 | 1 | 4 |
| vmess | G1 | PC-LOCAL4 | 0 | 2 | 1 |
| vmess | G1 | PC-LOCAL4 | 0 | 3 | 1 |
| vmess | G1 | PC-LOCAL4 | 0 | 4 | 4 |
| vmess | G1 | PC-LOCAL4 | 0 | 5 | 0 |
| vmess | G1 | PC-LOCAL4 | 1 | 0 | 0 |
| vmess | G1 | PC-LOCAL4 | 1 | 1 | 18 |
| vmess | G1 | PC-LOCAL4 | 1 | 2 | 0 |
| vmess | G1 | PC-LOCAL4 | 1 | 3 | 2 |
| vmess | G1 | PC-LOCAL4 | 1 | 4 | 0 |
| vmess | G1 | PC-LOCAL4 | 1 | 5 | 0 |
| vmess | G1 | PC-LOCAL4 | 2 | 0 | 1 |
| vmess | G1 | PC-LOCAL4 | 2 | 1 | 0 |
| vmess | G1 | PC-LOCAL4 | 2 | 2 | 18 |
| vmess | G1 | PC-LOCAL4 | 2 | 3 | 1 |
| vmess | G1 | PC-LOCAL4 | 2 | 4 | 0 |
| vmess | G1 | PC-LOCAL4 | 2 | 5 | 0 |
| vmess | G1 | PC-LOCAL4 | 3 | 0 | 0 |
| vmess | G1 | PC-LOCAL4 | 3 | 1 | 9 |
| vmess | G1 | PC-LOCAL4 | 3 | 2 | 0 |
| vmess | G1 | PC-LOCAL4 | 3 | 3 | 11 |
| vmess | G1 | PC-LOCAL4 | 3 | 4 | 0 |
| vmess | G1 | PC-LOCAL4 | 3 | 5 | 0 |
| vmess | G1 | PC-LOCAL4 | 4 | 0 | 0 |
| vmess | G1 | PC-LOCAL4 | 4 | 1 | 0 |
| vmess | G1 | PC-LOCAL4 | 4 | 2 | 0 |
| vmess | G1 | PC-LOCAL4 | 4 | 3 | 0 |
| vmess | G1 | PC-LOCAL4 | 4 | 4 | 20 |
| vmess | G1 | PC-LOCAL4 | 4 | 5 | 0 |
| vmess | G1 | PC-LOCAL4 | 5 | 0 | 1 |
| vmess | G1 | PC-LOCAL4 | 5 | 1 | 0 |
| vmess | G1 | PC-LOCAL4 | 5 | 2 | 0 |
| vmess | G1 | PC-LOCAL4 | 5 | 3 | 0 |
| vmess | G1 | PC-LOCAL4 | 5 | 4 | 0 |
| vmess | G1 | PC-LOCAL4 | 5 | 5 | 19 |
| vmess | G1 | PC-FOURIER8 | 0 | 0 | 10 |
| vmess | G1 | PC-FOURIER8 | 0 | 1 | 5 |
| vmess | G1 | PC-FOURIER8 | 0 | 2 | 1 |
| vmess | G1 | PC-FOURIER8 | 0 | 3 | 0 |
| vmess | G1 | PC-FOURIER8 | 0 | 4 | 4 |
| vmess | G1 | PC-FOURIER8 | 0 | 5 | 0 |
| vmess | G1 | PC-FOURIER8 | 1 | 0 | 0 |
| vmess | G1 | PC-FOURIER8 | 1 | 1 | 18 |
| vmess | G1 | PC-FOURIER8 | 1 | 2 | 0 |
| vmess | G1 | PC-FOURIER8 | 1 | 3 | 2 |
| vmess | G1 | PC-FOURIER8 | 1 | 4 | 0 |
| vmess | G1 | PC-FOURIER8 | 1 | 5 | 0 |
| vmess | G1 | PC-FOURIER8 | 2 | 0 | 1 |
| vmess | G1 | PC-FOURIER8 | 2 | 1 | 0 |
| vmess | G1 | PC-FOURIER8 | 2 | 2 | 18 |
| vmess | G1 | PC-FOURIER8 | 2 | 3 | 1 |
| vmess | G1 | PC-FOURIER8 | 2 | 4 | 0 |
| vmess | G1 | PC-FOURIER8 | 2 | 5 | 0 |
| vmess | G1 | PC-FOURIER8 | 3 | 0 | 0 |
| vmess | G1 | PC-FOURIER8 | 3 | 1 | 9 |
| vmess | G1 | PC-FOURIER8 | 3 | 2 | 0 |
| vmess | G1 | PC-FOURIER8 | 3 | 3 | 11 |
| vmess | G1 | PC-FOURIER8 | 3 | 4 | 0 |
| vmess | G1 | PC-FOURIER8 | 3 | 5 | 0 |
| vmess | G1 | PC-FOURIER8 | 4 | 0 | 0 |
| vmess | G1 | PC-FOURIER8 | 4 | 1 | 0 |
| vmess | G1 | PC-FOURIER8 | 4 | 2 | 0 |
| vmess | G1 | PC-FOURIER8 | 4 | 3 | 0 |
| vmess | G1 | PC-FOURIER8 | 4 | 4 | 20 |
| vmess | G1 | PC-FOURIER8 | 4 | 5 | 0 |
| vmess | G1 | PC-FOURIER8 | 5 | 0 | 1 |
| vmess | G1 | PC-FOURIER8 | 5 | 1 | 0 |
| vmess | G1 | PC-FOURIER8 | 5 | 2 | 0 |
| vmess | G1 | PC-FOURIER8 | 5 | 3 | 0 |
| vmess | G1 | PC-FOURIER8 | 5 | 4 | 0 |
| vmess | G1 | PC-FOURIER8 | 5 | 5 | 19 |
| vmess | G1 | PC-LIN-PERM | 0 | 0 | 10 |
| vmess | G1 | PC-LIN-PERM | 0 | 1 | 5 |
| vmess | G1 | PC-LIN-PERM | 0 | 2 | 1 |
| vmess | G1 | PC-LIN-PERM | 0 | 3 | 0 |
| vmess | G1 | PC-LIN-PERM | 0 | 4 | 4 |
| vmess | G1 | PC-LIN-PERM | 0 | 5 | 0 |
| vmess | G1 | PC-LIN-PERM | 1 | 0 | 0 |
| vmess | G1 | PC-LIN-PERM | 1 | 1 | 18 |
| vmess | G1 | PC-LIN-PERM | 1 | 2 | 0 |
| vmess | G1 | PC-LIN-PERM | 1 | 3 | 2 |
| vmess | G1 | PC-LIN-PERM | 1 | 4 | 0 |
| vmess | G1 | PC-LIN-PERM | 1 | 5 | 0 |
| vmess | G1 | PC-LIN-PERM | 2 | 0 | 1 |
| vmess | G1 | PC-LIN-PERM | 2 | 1 | 0 |
| vmess | G1 | PC-LIN-PERM | 2 | 2 | 18 |
| vmess | G1 | PC-LIN-PERM | 2 | 3 | 1 |
| vmess | G1 | PC-LIN-PERM | 2 | 4 | 0 |
| vmess | G1 | PC-LIN-PERM | 2 | 5 | 0 |
| vmess | G1 | PC-LIN-PERM | 3 | 0 | 0 |
| vmess | G1 | PC-LIN-PERM | 3 | 1 | 9 |
| vmess | G1 | PC-LIN-PERM | 3 | 2 | 0 |
| vmess | G1 | PC-LIN-PERM | 3 | 3 | 11 |
| vmess | G1 | PC-LIN-PERM | 3 | 4 | 0 |
| vmess | G1 | PC-LIN-PERM | 3 | 5 | 0 |
| vmess | G1 | PC-LIN-PERM | 4 | 0 | 0 |
| vmess | G1 | PC-LIN-PERM | 4 | 1 | 0 |
| vmess | G1 | PC-LIN-PERM | 4 | 2 | 0 |
| vmess | G1 | PC-LIN-PERM | 4 | 3 | 0 |
| vmess | G1 | PC-LIN-PERM | 4 | 4 | 20 |
| vmess | G1 | PC-LIN-PERM | 4 | 5 | 0 |
| vmess | G1 | PC-LIN-PERM | 5 | 0 | 1 |
| vmess | G1 | PC-LIN-PERM | 5 | 1 | 0 |
| vmess | G1 | PC-LIN-PERM | 5 | 2 | 0 |
| vmess | G1 | PC-LIN-PERM | 5 | 3 | 0 |
| vmess | G1 | PC-LIN-PERM | 5 | 4 | 0 |
| vmess | G1 | PC-LIN-PERM | 5 | 5 | 19 |
| vmess | G1 | PC-LOCAL4-PERM | 0 | 0 | 10 |
| vmess | G1 | PC-LOCAL4-PERM | 0 | 1 | 5 |
| vmess | G1 | PC-LOCAL4-PERM | 0 | 2 | 1 |
| vmess | G1 | PC-LOCAL4-PERM | 0 | 3 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 0 | 4 | 4 |
| vmess | G1 | PC-LOCAL4-PERM | 0 | 5 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 1 | 0 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 1 | 1 | 18 |
| vmess | G1 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 1 | 3 | 2 |
| vmess | G1 | PC-LOCAL4-PERM | 1 | 4 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 2 | 0 | 1 |
| vmess | G1 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 2 | 2 | 18 |
| vmess | G1 | PC-LOCAL4-PERM | 2 | 3 | 1 |
| vmess | G1 | PC-LOCAL4-PERM | 2 | 4 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 2 | 5 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 3 | 0 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 3 | 1 | 9 |
| vmess | G1 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 3 | 3 | 11 |
| vmess | G1 | PC-LOCAL4-PERM | 3 | 4 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 4 | 0 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 4 | 2 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 4 | 3 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 4 | 4 | 20 |
| vmess | G1 | PC-LOCAL4-PERM | 4 | 5 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 5 | 0 | 1 |
| vmess | G1 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 5 | 2 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 5 | 4 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 5 | 5 | 19 |
| vmess | G1 | PC-FOURIER8-PERM | 0 | 0 | 10 |
| vmess | G1 | PC-FOURIER8-PERM | 0 | 1 | 5 |
| vmess | G1 | PC-FOURIER8-PERM | 0 | 2 | 1 |
| vmess | G1 | PC-FOURIER8-PERM | 0 | 3 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 0 | 4 | 4 |
| vmess | G1 | PC-FOURIER8-PERM | 0 | 5 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 1 | 0 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 1 | 1 | 18 |
| vmess | G1 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 1 | 3 | 2 |
| vmess | G1 | PC-FOURIER8-PERM | 1 | 4 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 2 | 0 | 1 |
| vmess | G1 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 2 | 2 | 18 |
| vmess | G1 | PC-FOURIER8-PERM | 2 | 3 | 1 |
| vmess | G1 | PC-FOURIER8-PERM | 2 | 4 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 2 | 5 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 3 | 0 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 3 | 1 | 9 |
| vmess | G1 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 3 | 3 | 11 |
| vmess | G1 | PC-FOURIER8-PERM | 3 | 4 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 4 | 0 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 4 | 2 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 4 | 3 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 4 | 4 | 20 |
| vmess | G1 | PC-FOURIER8-PERM | 4 | 5 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 5 | 0 | 1 |
| vmess | G1 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 5 | 2 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 5 | 4 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 5 | 5 | 19 |
| vmess | G1 | PC-LOCAL4-GT | 0 | 0 | 10 |
| vmess | G1 | PC-LOCAL4-GT | 0 | 1 | 5 |
| vmess | G1 | PC-LOCAL4-GT | 0 | 2 | 1 |
| vmess | G1 | PC-LOCAL4-GT | 0 | 3 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 0 | 4 | 4 |
| vmess | G1 | PC-LOCAL4-GT | 0 | 5 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 1 | 0 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 1 | 1 | 18 |
| vmess | G1 | PC-LOCAL4-GT | 1 | 2 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 1 | 3 | 2 |
| vmess | G1 | PC-LOCAL4-GT | 1 | 4 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 1 | 5 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 2 | 0 | 1 |
| vmess | G1 | PC-LOCAL4-GT | 2 | 1 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 2 | 2 | 18 |
| vmess | G1 | PC-LOCAL4-GT | 2 | 3 | 1 |
| vmess | G1 | PC-LOCAL4-GT | 2 | 4 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 2 | 5 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 3 | 0 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 3 | 1 | 9 |
| vmess | G1 | PC-LOCAL4-GT | 3 | 2 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 3 | 3 | 11 |
| vmess | G1 | PC-LOCAL4-GT | 3 | 4 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 3 | 5 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 4 | 0 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 4 | 1 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 4 | 2 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 4 | 3 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 4 | 4 | 20 |
| vmess | G1 | PC-LOCAL4-GT | 4 | 5 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 5 | 0 | 1 |
| vmess | G1 | PC-LOCAL4-GT | 5 | 1 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 5 | 2 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 5 | 3 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 5 | 4 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 5 | 5 | 19 |
| vmess | G1 | PC-FOURIER8-GT | 0 | 0 | 10 |
| vmess | G1 | PC-FOURIER8-GT | 0 | 1 | 5 |
| vmess | G1 | PC-FOURIER8-GT | 0 | 2 | 1 |
| vmess | G1 | PC-FOURIER8-GT | 0 | 3 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 0 | 4 | 4 |
| vmess | G1 | PC-FOURIER8-GT | 0 | 5 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 1 | 0 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 1 | 1 | 18 |
| vmess | G1 | PC-FOURIER8-GT | 1 | 2 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 1 | 3 | 2 |
| vmess | G1 | PC-FOURIER8-GT | 1 | 4 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 1 | 5 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 2 | 0 | 1 |
| vmess | G1 | PC-FOURIER8-GT | 2 | 1 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 2 | 2 | 18 |
| vmess | G1 | PC-FOURIER8-GT | 2 | 3 | 1 |
| vmess | G1 | PC-FOURIER8-GT | 2 | 4 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 2 | 5 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 3 | 0 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 3 | 1 | 9 |
| vmess | G1 | PC-FOURIER8-GT | 3 | 2 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 3 | 3 | 11 |
| vmess | G1 | PC-FOURIER8-GT | 3 | 4 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 3 | 5 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 4 | 0 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 4 | 1 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 4 | 2 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 4 | 3 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 4 | 4 | 20 |
| vmess | G1 | PC-FOURIER8-GT | 4 | 5 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 5 | 0 | 1 |
| vmess | G1 | PC-FOURIER8-GT | 5 | 1 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 5 | 2 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 5 | 3 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 5 | 4 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 5 | 5 | 19 |
| vmess | G1 | RR | 0 | 0 | 17 |
| vmess | G1 | RR | 0 | 1 | 2 |
| vmess | G1 | RR | 0 | 2 | 0 |
| vmess | G1 | RR | 0 | 3 | 0 |
| vmess | G1 | RR | 0 | 4 | 1 |
| vmess | G1 | RR | 0 | 5 | 0 |
| vmess | G1 | RR | 1 | 0 | 0 |
| vmess | G1 | RR | 1 | 1 | 19 |
| vmess | G1 | RR | 1 | 2 | 0 |
| vmess | G1 | RR | 1 | 3 | 1 |
| vmess | G1 | RR | 1 | 4 | 0 |
| vmess | G1 | RR | 1 | 5 | 0 |
| vmess | G1 | RR | 2 | 0 | 0 |
| vmess | G1 | RR | 2 | 1 | 0 |
| vmess | G1 | RR | 2 | 2 | 20 |
| vmess | G1 | RR | 2 | 3 | 0 |
| vmess | G1 | RR | 2 | 4 | 0 |
| vmess | G1 | RR | 2 | 5 | 0 |
| vmess | G1 | RR | 3 | 0 | 1 |
| vmess | G1 | RR | 3 | 1 | 4 |
| vmess | G1 | RR | 3 | 2 | 0 |
| vmess | G1 | RR | 3 | 3 | 14 |
| vmess | G1 | RR | 3 | 4 | 1 |
| vmess | G1 | RR | 3 | 5 | 0 |
| vmess | G1 | RR | 4 | 0 | 0 |
| vmess | G1 | RR | 4 | 1 | 0 |
| vmess | G1 | RR | 4 | 2 | 0 |
| vmess | G1 | RR | 4 | 3 | 0 |
| vmess | G1 | RR | 4 | 4 | 20 |
| vmess | G1 | RR | 4 | 5 | 0 |
| vmess | G1 | RR | 5 | 0 | 1 |
| vmess | G1 | RR | 5 | 1 | 0 |
| vmess | G1 | RR | 5 | 2 | 0 |
| vmess | G1 | RR | 5 | 3 | 0 |
| vmess | G1 | RR | 5 | 4 | 0 |
| vmess | G1 | RR | 5 | 5 | 19 |
| vmess | G1 | S | 0 | 0 | 16 |
| vmess | G1 | S | 0 | 1 | 2 |
| vmess | G1 | S | 0 | 2 | 1 |
| vmess | G1 | S | 0 | 3 | 0 |
| vmess | G1 | S | 0 | 4 | 1 |
| vmess | G1 | S | 0 | 5 | 0 |
| vmess | G1 | S | 1 | 0 | 0 |
| vmess | G1 | S | 1 | 1 | 20 |
| vmess | G1 | S | 1 | 2 | 0 |
| vmess | G1 | S | 1 | 3 | 0 |
| vmess | G1 | S | 1 | 4 | 0 |
| vmess | G1 | S | 1 | 5 | 0 |
| vmess | G1 | S | 2 | 0 | 0 |
| vmess | G1 | S | 2 | 1 | 0 |
| vmess | G1 | S | 2 | 2 | 20 |
| vmess | G1 | S | 2 | 3 | 0 |
| vmess | G1 | S | 2 | 4 | 0 |
| vmess | G1 | S | 2 | 5 | 0 |
| vmess | G1 | S | 3 | 0 | 1 |
| vmess | G1 | S | 3 | 1 | 3 |
| vmess | G1 | S | 3 | 2 | 0 |
| vmess | G1 | S | 3 | 3 | 15 |
| vmess | G1 | S | 3 | 4 | 1 |
| vmess | G1 | S | 3 | 5 | 0 |
| vmess | G1 | S | 4 | 0 | 0 |
| vmess | G1 | S | 4 | 1 | 0 |
| vmess | G1 | S | 4 | 2 | 0 |
| vmess | G1 | S | 4 | 3 | 0 |
| vmess | G1 | S | 4 | 4 | 20 |
| vmess | G1 | S | 4 | 5 | 0 |
| vmess | G1 | S | 5 | 0 | 1 |
| vmess | G1 | S | 5 | 1 | 0 |
| vmess | G1 | S | 5 | 2 | 0 |
| vmess | G1 | S | 5 | 3 | 0 |
| vmess | G1 | S | 5 | 4 | 0 |
| vmess | G1 | S | 5 | 5 | 19 |
| vmess | G1 | L-P | 0 | 0 | 17 |
| vmess | G1 | L-P | 0 | 1 | 2 |
| vmess | G1 | L-P | 0 | 2 | 0 |
| vmess | G1 | L-P | 0 | 3 | 0 |
| vmess | G1 | L-P | 0 | 4 | 1 |
| vmess | G1 | L-P | 0 | 5 | 0 |
| vmess | G1 | L-P | 1 | 0 | 0 |
| vmess | G1 | L-P | 1 | 1 | 19 |
| vmess | G1 | L-P | 1 | 2 | 1 |
| vmess | G1 | L-P | 1 | 3 | 0 |
| vmess | G1 | L-P | 1 | 4 | 0 |
| vmess | G1 | L-P | 1 | 5 | 0 |
| vmess | G1 | L-P | 2 | 0 | 0 |
| vmess | G1 | L-P | 2 | 1 | 0 |
| vmess | G1 | L-P | 2 | 2 | 20 |
| vmess | G1 | L-P | 2 | 3 | 0 |
| vmess | G1 | L-P | 2 | 4 | 0 |
| vmess | G1 | L-P | 2 | 5 | 0 |
| vmess | G1 | L-P | 3 | 0 | 0 |
| vmess | G1 | L-P | 3 | 1 | 4 |
| vmess | G1 | L-P | 3 | 2 | 0 |
| vmess | G1 | L-P | 3 | 3 | 16 |
| vmess | G1 | L-P | 3 | 4 | 0 |
| vmess | G1 | L-P | 3 | 5 | 0 |
| vmess | G1 | L-P | 4 | 0 | 1 |
| vmess | G1 | L-P | 4 | 1 | 0 |
| vmess | G1 | L-P | 4 | 2 | 0 |
| vmess | G1 | L-P | 4 | 3 | 0 |
| vmess | G1 | L-P | 4 | 4 | 19 |
| vmess | G1 | L-P | 4 | 5 | 0 |
| vmess | G1 | L-P | 5 | 0 | 1 |
| vmess | G1 | L-P | 5 | 1 | 0 |
| vmess | G1 | L-P | 5 | 2 | 0 |
| vmess | G1 | L-P | 5 | 3 | 0 |
| vmess | G1 | L-P | 5 | 4 | 0 |
| vmess | G1 | L-P | 5 | 5 | 19 |
| vmess | G2 | PP | 0 | 0 | 12 |
| vmess | G2 | PP | 0 | 1 | 3 |
| vmess | G2 | PP | 0 | 2 | 1 |
| vmess | G2 | PP | 0 | 3 | 2 |
| vmess | G2 | PP | 0 | 4 | 1 |
| vmess | G2 | PP | 0 | 5 | 1 |
| vmess | G2 | PP | 1 | 0 | 0 |
| vmess | G2 | PP | 1 | 1 | 11 |
| vmess | G2 | PP | 1 | 2 | 0 |
| vmess | G2 | PP | 1 | 3 | 9 |
| vmess | G2 | PP | 1 | 4 | 0 |
| vmess | G2 | PP | 1 | 5 | 0 |
| vmess | G2 | PP | 2 | 0 | 0 |
| vmess | G2 | PP | 2 | 1 | 1 |
| vmess | G2 | PP | 2 | 2 | 19 |
| vmess | G2 | PP | 2 | 3 | 0 |
| vmess | G2 | PP | 2 | 4 | 0 |
| vmess | G2 | PP | 2 | 5 | 0 |
| vmess | G2 | PP | 3 | 0 | 0 |
| vmess | G2 | PP | 3 | 1 | 2 |
| vmess | G2 | PP | 3 | 2 | 0 |
| vmess | G2 | PP | 3 | 3 | 18 |
| vmess | G2 | PP | 3 | 4 | 0 |
| vmess | G2 | PP | 3 | 5 | 0 |
| vmess | G2 | PP | 4 | 0 | 0 |
| vmess | G2 | PP | 4 | 1 | 0 |
| vmess | G2 | PP | 4 | 2 | 0 |
| vmess | G2 | PP | 4 | 3 | 0 |
| vmess | G2 | PP | 4 | 4 | 19 |
| vmess | G2 | PP | 4 | 5 | 1 |
| vmess | G2 | PP | 5 | 0 | 0 |
| vmess | G2 | PP | 5 | 1 | 0 |
| vmess | G2 | PP | 5 | 2 | 0 |
| vmess | G2 | PP | 5 | 3 | 1 |
| vmess | G2 | PP | 5 | 4 | 11 |
| vmess | G2 | PP | 5 | 5 | 8 |
| vmess | G2 | PC-LIN | 0 | 0 | 11 |
| vmess | G2 | PC-LIN | 0 | 1 | 4 |
| vmess | G2 | PC-LIN | 0 | 2 | 1 |
| vmess | G2 | PC-LIN | 0 | 3 | 2 |
| vmess | G2 | PC-LIN | 0 | 4 | 1 |
| vmess | G2 | PC-LIN | 0 | 5 | 1 |
| vmess | G2 | PC-LIN | 1 | 0 | 0 |
| vmess | G2 | PC-LIN | 1 | 1 | 10 |
| vmess | G2 | PC-LIN | 1 | 2 | 0 |
| vmess | G2 | PC-LIN | 1 | 3 | 10 |
| vmess | G2 | PC-LIN | 1 | 4 | 0 |
| vmess | G2 | PC-LIN | 1 | 5 | 0 |
| vmess | G2 | PC-LIN | 2 | 0 | 0 |
| vmess | G2 | PC-LIN | 2 | 1 | 0 |
| vmess | G2 | PC-LIN | 2 | 2 | 20 |
| vmess | G2 | PC-LIN | 2 | 3 | 0 |
| vmess | G2 | PC-LIN | 2 | 4 | 0 |
| vmess | G2 | PC-LIN | 2 | 5 | 0 |
| vmess | G2 | PC-LIN | 3 | 0 | 1 |
| vmess | G2 | PC-LIN | 3 | 1 | 2 |
| vmess | G2 | PC-LIN | 3 | 2 | 0 |
| vmess | G2 | PC-LIN | 3 | 3 | 17 |
| vmess | G2 | PC-LIN | 3 | 4 | 0 |
| vmess | G2 | PC-LIN | 3 | 5 | 0 |
| vmess | G2 | PC-LIN | 4 | 0 | 1 |
| vmess | G2 | PC-LIN | 4 | 1 | 0 |
| vmess | G2 | PC-LIN | 4 | 2 | 0 |
| vmess | G2 | PC-LIN | 4 | 3 | 0 |
| vmess | G2 | PC-LIN | 4 | 4 | 19 |
| vmess | G2 | PC-LIN | 4 | 5 | 0 |
| vmess | G2 | PC-LIN | 5 | 0 | 0 |
| vmess | G2 | PC-LIN | 5 | 1 | 0 |
| vmess | G2 | PC-LIN | 5 | 2 | 0 |
| vmess | G2 | PC-LIN | 5 | 3 | 0 |
| vmess | G2 | PC-LIN | 5 | 4 | 11 |
| vmess | G2 | PC-LIN | 5 | 5 | 9 |
| vmess | G2 | PC-LOCAL4 | 0 | 0 | 11 |
| vmess | G2 | PC-LOCAL4 | 0 | 1 | 4 |
| vmess | G2 | PC-LOCAL4 | 0 | 2 | 1 |
| vmess | G2 | PC-LOCAL4 | 0 | 3 | 2 |
| vmess | G2 | PC-LOCAL4 | 0 | 4 | 1 |
| vmess | G2 | PC-LOCAL4 | 0 | 5 | 1 |
| vmess | G2 | PC-LOCAL4 | 1 | 0 | 0 |
| vmess | G2 | PC-LOCAL4 | 1 | 1 | 10 |
| vmess | G2 | PC-LOCAL4 | 1 | 2 | 0 |
| vmess | G2 | PC-LOCAL4 | 1 | 3 | 10 |
| vmess | G2 | PC-LOCAL4 | 1 | 4 | 0 |
| vmess | G2 | PC-LOCAL4 | 1 | 5 | 0 |
| vmess | G2 | PC-LOCAL4 | 2 | 0 | 0 |
| vmess | G2 | PC-LOCAL4 | 2 | 1 | 0 |
| vmess | G2 | PC-LOCAL4 | 2 | 2 | 20 |
| vmess | G2 | PC-LOCAL4 | 2 | 3 | 0 |
| vmess | G2 | PC-LOCAL4 | 2 | 4 | 0 |
| vmess | G2 | PC-LOCAL4 | 2 | 5 | 0 |
| vmess | G2 | PC-LOCAL4 | 3 | 0 | 1 |
| vmess | G2 | PC-LOCAL4 | 3 | 1 | 2 |
| vmess | G2 | PC-LOCAL4 | 3 | 2 | 0 |
| vmess | G2 | PC-LOCAL4 | 3 | 3 | 17 |
| vmess | G2 | PC-LOCAL4 | 3 | 4 | 0 |
| vmess | G2 | PC-LOCAL4 | 3 | 5 | 0 |
| vmess | G2 | PC-LOCAL4 | 4 | 0 | 1 |
| vmess | G2 | PC-LOCAL4 | 4 | 1 | 0 |
| vmess | G2 | PC-LOCAL4 | 4 | 2 | 0 |
| vmess | G2 | PC-LOCAL4 | 4 | 3 | 0 |
| vmess | G2 | PC-LOCAL4 | 4 | 4 | 19 |
| vmess | G2 | PC-LOCAL4 | 4 | 5 | 0 |
| vmess | G2 | PC-LOCAL4 | 5 | 0 | 0 |
| vmess | G2 | PC-LOCAL4 | 5 | 1 | 0 |
| vmess | G2 | PC-LOCAL4 | 5 | 2 | 0 |
| vmess | G2 | PC-LOCAL4 | 5 | 3 | 0 |
| vmess | G2 | PC-LOCAL4 | 5 | 4 | 11 |
| vmess | G2 | PC-LOCAL4 | 5 | 5 | 9 |
| vmess | G2 | PC-FOURIER8 | 0 | 0 | 11 |
| vmess | G2 | PC-FOURIER8 | 0 | 1 | 4 |
| vmess | G2 | PC-FOURIER8 | 0 | 2 | 1 |
| vmess | G2 | PC-FOURIER8 | 0 | 3 | 2 |
| vmess | G2 | PC-FOURIER8 | 0 | 4 | 1 |
| vmess | G2 | PC-FOURIER8 | 0 | 5 | 1 |
| vmess | G2 | PC-FOURIER8 | 1 | 0 | 0 |
| vmess | G2 | PC-FOURIER8 | 1 | 1 | 10 |
| vmess | G2 | PC-FOURIER8 | 1 | 2 | 0 |
| vmess | G2 | PC-FOURIER8 | 1 | 3 | 10 |
| vmess | G2 | PC-FOURIER8 | 1 | 4 | 0 |
| vmess | G2 | PC-FOURIER8 | 1 | 5 | 0 |
| vmess | G2 | PC-FOURIER8 | 2 | 0 | 0 |
| vmess | G2 | PC-FOURIER8 | 2 | 1 | 0 |
| vmess | G2 | PC-FOURIER8 | 2 | 2 | 20 |
| vmess | G2 | PC-FOURIER8 | 2 | 3 | 0 |
| vmess | G2 | PC-FOURIER8 | 2 | 4 | 0 |
| vmess | G2 | PC-FOURIER8 | 2 | 5 | 0 |
| vmess | G2 | PC-FOURIER8 | 3 | 0 | 1 |
| vmess | G2 | PC-FOURIER8 | 3 | 1 | 2 |
| vmess | G2 | PC-FOURIER8 | 3 | 2 | 0 |
| vmess | G2 | PC-FOURIER8 | 3 | 3 | 17 |
| vmess | G2 | PC-FOURIER8 | 3 | 4 | 0 |
| vmess | G2 | PC-FOURIER8 | 3 | 5 | 0 |
| vmess | G2 | PC-FOURIER8 | 4 | 0 | 1 |
| vmess | G2 | PC-FOURIER8 | 4 | 1 | 0 |
| vmess | G2 | PC-FOURIER8 | 4 | 2 | 0 |
| vmess | G2 | PC-FOURIER8 | 4 | 3 | 0 |
| vmess | G2 | PC-FOURIER8 | 4 | 4 | 19 |
| vmess | G2 | PC-FOURIER8 | 4 | 5 | 0 |
| vmess | G2 | PC-FOURIER8 | 5 | 0 | 0 |
| vmess | G2 | PC-FOURIER8 | 5 | 1 | 0 |
| vmess | G2 | PC-FOURIER8 | 5 | 2 | 0 |
| vmess | G2 | PC-FOURIER8 | 5 | 3 | 0 |
| vmess | G2 | PC-FOURIER8 | 5 | 4 | 11 |
| vmess | G2 | PC-FOURIER8 | 5 | 5 | 9 |
| vmess | G2 | PC-LIN-PERM | 0 | 0 | 11 |
| vmess | G2 | PC-LIN-PERM | 0 | 1 | 4 |
| vmess | G2 | PC-LIN-PERM | 0 | 2 | 1 |
| vmess | G2 | PC-LIN-PERM | 0 | 3 | 2 |
| vmess | G2 | PC-LIN-PERM | 0 | 4 | 1 |
| vmess | G2 | PC-LIN-PERM | 0 | 5 | 1 |
| vmess | G2 | PC-LIN-PERM | 1 | 0 | 0 |
| vmess | G2 | PC-LIN-PERM | 1 | 1 | 10 |
| vmess | G2 | PC-LIN-PERM | 1 | 2 | 0 |
| vmess | G2 | PC-LIN-PERM | 1 | 3 | 10 |
| vmess | G2 | PC-LIN-PERM | 1 | 4 | 0 |
| vmess | G2 | PC-LIN-PERM | 1 | 5 | 0 |
| vmess | G2 | PC-LIN-PERM | 2 | 0 | 0 |
| vmess | G2 | PC-LIN-PERM | 2 | 1 | 0 |
| vmess | G2 | PC-LIN-PERM | 2 | 2 | 20 |
| vmess | G2 | PC-LIN-PERM | 2 | 3 | 0 |
| vmess | G2 | PC-LIN-PERM | 2 | 4 | 0 |
| vmess | G2 | PC-LIN-PERM | 2 | 5 | 0 |
| vmess | G2 | PC-LIN-PERM | 3 | 0 | 1 |
| vmess | G2 | PC-LIN-PERM | 3 | 1 | 2 |
| vmess | G2 | PC-LIN-PERM | 3 | 2 | 0 |
| vmess | G2 | PC-LIN-PERM | 3 | 3 | 17 |
| vmess | G2 | PC-LIN-PERM | 3 | 4 | 0 |
| vmess | G2 | PC-LIN-PERM | 3 | 5 | 0 |
| vmess | G2 | PC-LIN-PERM | 4 | 0 | 1 |
| vmess | G2 | PC-LIN-PERM | 4 | 1 | 0 |
| vmess | G2 | PC-LIN-PERM | 4 | 2 | 0 |
| vmess | G2 | PC-LIN-PERM | 4 | 3 | 0 |
| vmess | G2 | PC-LIN-PERM | 4 | 4 | 19 |
| vmess | G2 | PC-LIN-PERM | 4 | 5 | 0 |
| vmess | G2 | PC-LIN-PERM | 5 | 0 | 0 |
| vmess | G2 | PC-LIN-PERM | 5 | 1 | 0 |
| vmess | G2 | PC-LIN-PERM | 5 | 2 | 0 |
| vmess | G2 | PC-LIN-PERM | 5 | 3 | 0 |
| vmess | G2 | PC-LIN-PERM | 5 | 4 | 8 |
| vmess | G2 | PC-LIN-PERM | 5 | 5 | 12 |
| vmess | G2 | PC-LOCAL4-PERM | 0 | 0 | 11 |
| vmess | G2 | PC-LOCAL4-PERM | 0 | 1 | 4 |
| vmess | G2 | PC-LOCAL4-PERM | 0 | 2 | 1 |
| vmess | G2 | PC-LOCAL4-PERM | 0 | 3 | 2 |
| vmess | G2 | PC-LOCAL4-PERM | 0 | 4 | 1 |
| vmess | G2 | PC-LOCAL4-PERM | 0 | 5 | 1 |
| vmess | G2 | PC-LOCAL4-PERM | 1 | 0 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 1 | 1 | 10 |
| vmess | G2 | PC-LOCAL4-PERM | 1 | 2 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 1 | 3 | 10 |
| vmess | G2 | PC-LOCAL4-PERM | 1 | 4 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 1 | 5 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 2 | 0 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 2 | 1 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 2 | 2 | 20 |
| vmess | G2 | PC-LOCAL4-PERM | 2 | 3 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 2 | 4 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 2 | 5 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 3 | 0 | 1 |
| vmess | G2 | PC-LOCAL4-PERM | 3 | 1 | 2 |
| vmess | G2 | PC-LOCAL4-PERM | 3 | 2 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 3 | 3 | 17 |
| vmess | G2 | PC-LOCAL4-PERM | 3 | 4 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 3 | 5 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 4 | 0 | 1 |
| vmess | G2 | PC-LOCAL4-PERM | 4 | 1 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 4 | 2 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 4 | 3 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 4 | 4 | 19 |
| vmess | G2 | PC-LOCAL4-PERM | 4 | 5 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 5 | 0 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 5 | 1 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 5 | 2 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 5 | 3 | 0 |
| vmess | G2 | PC-LOCAL4-PERM | 5 | 4 | 8 |
| vmess | G2 | PC-LOCAL4-PERM | 5 | 5 | 12 |
| vmess | G2 | PC-FOURIER8-PERM | 0 | 0 | 11 |
| vmess | G2 | PC-FOURIER8-PERM | 0 | 1 | 4 |
| vmess | G2 | PC-FOURIER8-PERM | 0 | 2 | 1 |
| vmess | G2 | PC-FOURIER8-PERM | 0 | 3 | 2 |
| vmess | G2 | PC-FOURIER8-PERM | 0 | 4 | 1 |
| vmess | G2 | PC-FOURIER8-PERM | 0 | 5 | 1 |
| vmess | G2 | PC-FOURIER8-PERM | 1 | 0 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 1 | 1 | 10 |
| vmess | G2 | PC-FOURIER8-PERM | 1 | 2 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 1 | 3 | 10 |
| vmess | G2 | PC-FOURIER8-PERM | 1 | 4 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 1 | 5 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 2 | 0 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 2 | 1 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 2 | 2 | 20 |
| vmess | G2 | PC-FOURIER8-PERM | 2 | 3 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 2 | 4 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 2 | 5 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 3 | 0 | 1 |
| vmess | G2 | PC-FOURIER8-PERM | 3 | 1 | 2 |
| vmess | G2 | PC-FOURIER8-PERM | 3 | 2 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 3 | 3 | 17 |
| vmess | G2 | PC-FOURIER8-PERM | 3 | 4 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 3 | 5 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 4 | 0 | 1 |
| vmess | G2 | PC-FOURIER8-PERM | 4 | 1 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 4 | 2 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 4 | 3 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 4 | 4 | 19 |
| vmess | G2 | PC-FOURIER8-PERM | 4 | 5 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 5 | 0 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 5 | 1 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 5 | 2 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 5 | 3 | 0 |
| vmess | G2 | PC-FOURIER8-PERM | 5 | 4 | 8 |
| vmess | G2 | PC-FOURIER8-PERM | 5 | 5 | 12 |
| vmess | G2 | PC-LOCAL4-GT | 0 | 0 | 11 |
| vmess | G2 | PC-LOCAL4-GT | 0 | 1 | 4 |
| vmess | G2 | PC-LOCAL4-GT | 0 | 2 | 1 |
| vmess | G2 | PC-LOCAL4-GT | 0 | 3 | 2 |
| vmess | G2 | PC-LOCAL4-GT | 0 | 4 | 1 |
| vmess | G2 | PC-LOCAL4-GT | 0 | 5 | 1 |
| vmess | G2 | PC-LOCAL4-GT | 1 | 0 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 1 | 1 | 11 |
| vmess | G2 | PC-LOCAL4-GT | 1 | 2 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 1 | 3 | 9 |
| vmess | G2 | PC-LOCAL4-GT | 1 | 4 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 1 | 5 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 2 | 0 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 2 | 1 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 2 | 2 | 20 |
| vmess | G2 | PC-LOCAL4-GT | 2 | 3 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 2 | 4 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 2 | 5 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 3 | 0 | 1 |
| vmess | G2 | PC-LOCAL4-GT | 3 | 1 | 2 |
| vmess | G2 | PC-LOCAL4-GT | 3 | 2 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 3 | 3 | 17 |
| vmess | G2 | PC-LOCAL4-GT | 3 | 4 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 3 | 5 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 4 | 0 | 1 |
| vmess | G2 | PC-LOCAL4-GT | 4 | 1 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 4 | 2 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 4 | 3 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 4 | 4 | 19 |
| vmess | G2 | PC-LOCAL4-GT | 4 | 5 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 5 | 0 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 5 | 1 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 5 | 2 | 0 |
| vmess | G2 | PC-LOCAL4-GT | 5 | 3 | 1 |
| vmess | G2 | PC-LOCAL4-GT | 5 | 4 | 11 |
| vmess | G2 | PC-LOCAL4-GT | 5 | 5 | 8 |
| vmess | G2 | PC-FOURIER8-GT | 0 | 0 | 12 |
| vmess | G2 | PC-FOURIER8-GT | 0 | 1 | 3 |
| vmess | G2 | PC-FOURIER8-GT | 0 | 2 | 1 |
| vmess | G2 | PC-FOURIER8-GT | 0 | 3 | 2 |
| vmess | G2 | PC-FOURIER8-GT | 0 | 4 | 1 |
| vmess | G2 | PC-FOURIER8-GT | 0 | 5 | 1 |
| vmess | G2 | PC-FOURIER8-GT | 1 | 0 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 1 | 1 | 11 |
| vmess | G2 | PC-FOURIER8-GT | 1 | 2 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 1 | 3 | 9 |
| vmess | G2 | PC-FOURIER8-GT | 1 | 4 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 1 | 5 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 2 | 0 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 2 | 1 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 2 | 2 | 20 |
| vmess | G2 | PC-FOURIER8-GT | 2 | 3 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 2 | 4 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 2 | 5 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 3 | 0 | 1 |
| vmess | G2 | PC-FOURIER8-GT | 3 | 1 | 2 |
| vmess | G2 | PC-FOURIER8-GT | 3 | 2 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 3 | 3 | 17 |
| vmess | G2 | PC-FOURIER8-GT | 3 | 4 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 3 | 5 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 4 | 0 | 1 |
| vmess | G2 | PC-FOURIER8-GT | 4 | 1 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 4 | 2 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 4 | 3 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 4 | 4 | 19 |
| vmess | G2 | PC-FOURIER8-GT | 4 | 5 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 5 | 0 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 5 | 1 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 5 | 2 | 0 |
| vmess | G2 | PC-FOURIER8-GT | 5 | 3 | 1 |
| vmess | G2 | PC-FOURIER8-GT | 5 | 4 | 11 |
| vmess | G2 | PC-FOURIER8-GT | 5 | 5 | 8 |
| vmess | G2 | RR | 0 | 0 | 13 |
| vmess | G2 | RR | 0 | 1 | 3 |
| vmess | G2 | RR | 0 | 2 | 2 |
| vmess | G2 | RR | 0 | 3 | 1 |
| vmess | G2 | RR | 0 | 4 | 1 |
| vmess | G2 | RR | 0 | 5 | 0 |
| vmess | G2 | RR | 1 | 0 | 0 |
| vmess | G2 | RR | 1 | 1 | 10 |
| vmess | G2 | RR | 1 | 2 | 0 |
| vmess | G2 | RR | 1 | 3 | 10 |
| vmess | G2 | RR | 1 | 4 | 0 |
| vmess | G2 | RR | 1 | 5 | 0 |
| vmess | G2 | RR | 2 | 0 | 0 |
| vmess | G2 | RR | 2 | 1 | 0 |
| vmess | G2 | RR | 2 | 2 | 20 |
| vmess | G2 | RR | 2 | 3 | 0 |
| vmess | G2 | RR | 2 | 4 | 0 |
| vmess | G2 | RR | 2 | 5 | 0 |
| vmess | G2 | RR | 3 | 0 | 0 |
| vmess | G2 | RR | 3 | 1 | 5 |
| vmess | G2 | RR | 3 | 2 | 0 |
| vmess | G2 | RR | 3 | 3 | 14 |
| vmess | G2 | RR | 3 | 4 | 1 |
| vmess | G2 | RR | 3 | 5 | 0 |
| vmess | G2 | RR | 4 | 0 | 1 |
| vmess | G2 | RR | 4 | 1 | 0 |
| vmess | G2 | RR | 4 | 2 | 0 |
| vmess | G2 | RR | 4 | 3 | 0 |
| vmess | G2 | RR | 4 | 4 | 19 |
| vmess | G2 | RR | 4 | 5 | 0 |
| vmess | G2 | RR | 5 | 0 | 1 |
| vmess | G2 | RR | 5 | 1 | 0 |
| vmess | G2 | RR | 5 | 2 | 0 |
| vmess | G2 | RR | 5 | 3 | 0 |
| vmess | G2 | RR | 5 | 4 | 1 |
| vmess | G2 | RR | 5 | 5 | 18 |
| vmess | G2 | S | 0 | 0 | 16 |
| vmess | G2 | S | 0 | 1 | 2 |
| vmess | G2 | S | 0 | 2 | 1 |
| vmess | G2 | S | 0 | 3 | 0 |
| vmess | G2 | S | 0 | 4 | 1 |
| vmess | G2 | S | 0 | 5 | 0 |
| vmess | G2 | S | 1 | 0 | 0 |
| vmess | G2 | S | 1 | 1 | 9 |
| vmess | G2 | S | 1 | 2 | 0 |
| vmess | G2 | S | 1 | 3 | 11 |
| vmess | G2 | S | 1 | 4 | 0 |
| vmess | G2 | S | 1 | 5 | 0 |
| vmess | G2 | S | 2 | 0 | 0 |
| vmess | G2 | S | 2 | 1 | 0 |
| vmess | G2 | S | 2 | 2 | 20 |
| vmess | G2 | S | 2 | 3 | 0 |
| vmess | G2 | S | 2 | 4 | 0 |
| vmess | G2 | S | 2 | 5 | 0 |
| vmess | G2 | S | 3 | 0 | 1 |
| vmess | G2 | S | 3 | 1 | 1 |
| vmess | G2 | S | 3 | 2 | 0 |
| vmess | G2 | S | 3 | 3 | 18 |
| vmess | G2 | S | 3 | 4 | 0 |
| vmess | G2 | S | 3 | 5 | 0 |
| vmess | G2 | S | 4 | 0 | 0 |
| vmess | G2 | S | 4 | 1 | 0 |
| vmess | G2 | S | 4 | 2 | 0 |
| vmess | G2 | S | 4 | 3 | 0 |
| vmess | G2 | S | 4 | 4 | 20 |
| vmess | G2 | S | 4 | 5 | 0 |
| vmess | G2 | S | 5 | 0 | 1 |
| vmess | G2 | S | 5 | 1 | 0 |
| vmess | G2 | S | 5 | 2 | 0 |
| vmess | G2 | S | 5 | 3 | 0 |
| vmess | G2 | S | 5 | 4 | 0 |
| vmess | G2 | S | 5 | 5 | 19 |
| vmess | G2 | L-P | 0 | 0 | 17 |
| vmess | G2 | L-P | 0 | 1 | 2 |
| vmess | G2 | L-P | 0 | 2 | 0 |
| vmess | G2 | L-P | 0 | 3 | 0 |
| vmess | G2 | L-P | 0 | 4 | 1 |
| vmess | G2 | L-P | 0 | 5 | 0 |
| vmess | G2 | L-P | 1 | 0 | 0 |
| vmess | G2 | L-P | 1 | 1 | 10 |
| vmess | G2 | L-P | 1 | 2 | 1 |
| vmess | G2 | L-P | 1 | 3 | 9 |
| vmess | G2 | L-P | 1 | 4 | 0 |
| vmess | G2 | L-P | 1 | 5 | 0 |
| vmess | G2 | L-P | 2 | 0 | 0 |
| vmess | G2 | L-P | 2 | 1 | 1 |
| vmess | G2 | L-P | 2 | 2 | 19 |
| vmess | G2 | L-P | 2 | 3 | 0 |
| vmess | G2 | L-P | 2 | 4 | 0 |
| vmess | G2 | L-P | 2 | 5 | 0 |
| vmess | G2 | L-P | 3 | 0 | 0 |
| vmess | G2 | L-P | 3 | 1 | 1 |
| vmess | G2 | L-P | 3 | 2 | 0 |
| vmess | G2 | L-P | 3 | 3 | 19 |
| vmess | G2 | L-P | 3 | 4 | 0 |
| vmess | G2 | L-P | 3 | 5 | 0 |
| vmess | G2 | L-P | 4 | 0 | 0 |
| vmess | G2 | L-P | 4 | 1 | 0 |
| vmess | G2 | L-P | 4 | 2 | 0 |
| vmess | G2 | L-P | 4 | 3 | 0 |
| vmess | G2 | L-P | 4 | 4 | 20 |
| vmess | G2 | L-P | 4 | 5 | 0 |
| vmess | G2 | L-P | 5 | 0 | 1 |
| vmess | G2 | L-P | 5 | 1 | 0 |
| vmess | G2 | L-P | 5 | 2 | 0 |
| vmess | G2 | L-P | 5 | 3 | 0 |
| vmess | G2 | L-P | 5 | 4 | 0 |
| vmess | G2 | L-P | 5 | 5 | 19 |

## C/U流向

| target | group | arm | U_correct | C_correct | U_to_C | C_to_U | U_to_U_error | C_to_C_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shadowsocks | G0 | PP | 37 | 61 | 3 | 2 | 0 | 17 |
| shadowsocks | G0 | PC-LIN | 36 | 63 | 4 | 2 | 0 | 15 |
| shadowsocks | G0 | PC-LOCAL4 | 36 | 63 | 4 | 2 | 0 | 15 |
| shadowsocks | G0 | PC-FOURIER8 | 36 | 62 | 4 | 2 | 0 | 16 |
| shadowsocks | G0 | PC-LIN-PERM | 37 | 61 | 3 | 2 | 0 | 17 |
| shadowsocks | G0 | PC-LOCAL4-PERM | 37 | 61 | 3 | 2 | 0 | 17 |
| shadowsocks | G0 | PC-FOURIER8-PERM | 37 | 61 | 3 | 2 | 0 | 17 |
| shadowsocks | G0 | PC-LOCAL4-GT | 36 | 62 | 4 | 2 | 0 | 16 |
| shadowsocks | G0 | PC-FOURIER8-GT | 36 | 61 | 4 | 2 | 0 | 17 |
| shadowsocks | G0 | RR | 37 | 63 | 3 | 2 | 0 | 15 |
| shadowsocks | G0 | S | 32 | 68 | 8 | 2 | 0 | 10 |
| shadowsocks | G0 | L-P | 33 | 69 | 7 | 1 | 0 | 10 |
| shadowsocks | G1 | PP | 20 | 72 | 18 | 5 | 2 | 3 |
| shadowsocks | G1 | PC-LIN | 20 | 72 | 18 | 5 | 2 | 3 |
| shadowsocks | G1 | PC-LOCAL4 | 20 | 72 | 18 | 5 | 2 | 3 |
| shadowsocks | G1 | PC-FOURIER8 | 20 | 72 | 18 | 5 | 2 | 3 |
| shadowsocks | G1 | PC-LIN-PERM | 21 | 72 | 17 | 5 | 2 | 3 |
| shadowsocks | G1 | PC-LOCAL4-PERM | 21 | 72 | 17 | 5 | 2 | 3 |
| shadowsocks | G1 | PC-FOURIER8-PERM | 21 | 72 | 17 | 5 | 2 | 3 |
| shadowsocks | G1 | PC-LOCAL4-GT | 20 | 72 | 18 | 5 | 2 | 3 |
| shadowsocks | G1 | PC-FOURIER8-GT | 20 | 72 | 18 | 5 | 2 | 3 |
| shadowsocks | G1 | RR | 29 | 74 | 11 | 3 | 0 | 3 |
| shadowsocks | G1 | S | 28 | 72 | 12 | 4 | 0 | 4 |
| shadowsocks | G1 | L-P | 30 | 74 | 9 | 2 | 1 | 4 |
| shadowsocks | G2 | PP | 20 | 69 | 20 | 4 | 0 | 7 |
| shadowsocks | G2 | PC-LIN | 19 | 68 | 21 | 4 | 0 | 8 |
| shadowsocks | G2 | PC-LOCAL4 | 19 | 68 | 21 | 4 | 0 | 8 |
| shadowsocks | G2 | PC-FOURIER8 | 20 | 68 | 20 | 4 | 0 | 8 |
| shadowsocks | G2 | PC-LIN-PERM | 21 | 69 | 19 | 4 | 0 | 7 |
| shadowsocks | G2 | PC-LOCAL4-PERM | 21 | 69 | 19 | 4 | 0 | 7 |
| shadowsocks | G2 | PC-FOURIER8-PERM | 21 | 69 | 19 | 4 | 0 | 7 |
| shadowsocks | G2 | PC-LOCAL4-GT | 21 | 68 | 19 | 5 | 0 | 7 |
| shadowsocks | G2 | PC-FOURIER8-GT | 21 | 68 | 19 | 5 | 0 | 7 |
| shadowsocks | G2 | RR | 19 | 67 | 21 | 5 | 0 | 8 |
| shadowsocks | G2 | S | 20 | 71 | 20 | 5 | 0 | 4 |
| shadowsocks | G2 | L-P | 27 | 70 | 13 | 7 | 0 | 3 |
| vless | G0 | PP | 23 | 66 | 17 | 2 | 0 | 12 |
| vless | G0 | PC-LIN | 24 | 65 | 16 | 2 | 0 | 13 |
| vless | G0 | PC-LOCAL4 | 24 | 65 | 16 | 2 | 0 | 13 |
| vless | G0 | PC-FOURIER8 | 24 | 65 | 16 | 2 | 0 | 13 |
| vless | G0 | PC-LIN-PERM | 26 | 66 | 14 | 2 | 0 | 12 |
| vless | G0 | PC-LOCAL4-PERM | 26 | 66 | 14 | 2 | 0 | 12 |
| vless | G0 | PC-FOURIER8-PERM | 26 | 66 | 14 | 2 | 0 | 12 |
| vless | G0 | PC-LOCAL4-GT | 26 | 64 | 14 | 3 | 0 | 13 |
| vless | G0 | PC-FOURIER8-GT | 26 | 65 | 14 | 3 | 0 | 12 |
| vless | G0 | RR | 33 | 68 | 6 | 0 | 1 | 12 |
| vless | G0 | S | 34 | 69 | 5 | 1 | 1 | 10 |
| vless | G0 | L-P | 34 | 70 | 4 | 2 | 2 | 8 |
| vless | G1 | PP | 17 | 73 | 22 | 5 | 1 | 2 |
| vless | G1 | PC-LIN | 19 | 73 | 21 | 5 | 0 | 2 |
| vless | G1 | PC-LOCAL4 | 19 | 73 | 21 | 5 | 0 | 2 |
| vless | G1 | PC-FOURIER8 | 19 | 73 | 21 | 5 | 0 | 2 |
| vless | G1 | PC-LIN-PERM | 19 | 73 | 21 | 5 | 0 | 2 |
| vless | G1 | PC-LOCAL4-PERM | 18 | 73 | 22 | 5 | 0 | 2 |
| vless | G1 | PC-FOURIER8-PERM | 17 | 73 | 23 | 5 | 0 | 2 |
| vless | G1 | PC-LOCAL4-GT | 18 | 73 | 21 | 5 | 1 | 2 |
| vless | G1 | PC-FOURIER8-GT | 18 | 73 | 21 | 5 | 1 | 2 |
| vless | G1 | RR | 27 | 73 | 12 | 5 | 1 | 2 |
| vless | G1 | S | 29 | 72 | 11 | 4 | 0 | 4 |
| vless | G1 | L-P | 29 | 71 | 11 | 3 | 0 | 6 |
| vless | G2 | PP | 28 | 67 | 12 | 9 | 0 | 4 |
| vless | G2 | PC-LIN | 28 | 66 | 12 | 10 | 0 | 4 |
| vless | G2 | PC-LOCAL4 | 28 | 66 | 12 | 10 | 0 | 4 |
| vless | G2 | PC-FOURIER8 | 28 | 66 | 12 | 10 | 0 | 4 |
| vless | G2 | PC-LIN-PERM | 32 | 67 | 8 | 9 | 0 | 4 |
| vless | G2 | PC-LOCAL4-PERM | 32 | 67 | 8 | 9 | 0 | 4 |
| vless | G2 | PC-FOURIER8-PERM | 32 | 67 | 8 | 9 | 0 | 4 |
| vless | G2 | PC-LOCAL4-GT | 29 | 65 | 11 | 9 | 0 | 6 |
| vless | G2 | PC-FOURIER8-GT | 29 | 65 | 11 | 9 | 0 | 6 |
| vless | G2 | RR | 32 | 67 | 8 | 8 | 0 | 5 |
| vless | G2 | S | 32 | 70 | 8 | 6 | 0 | 4 |
| vless | G2 | L-P | 32 | 73 | 8 | 4 | 0 | 3 |
| trojan | G0 | PP | 28 | 69 | 11 | 4 | 1 | 7 |
| trojan | G0 | PC-LIN | 29 | 68 | 10 | 5 | 1 | 7 |
| trojan | G0 | PC-LOCAL4 | 29 | 68 | 10 | 5 | 1 | 7 |
| trojan | G0 | PC-FOURIER8 | 29 | 68 | 10 | 5 | 1 | 7 |
| trojan | G0 | PC-LIN-PERM | 29 | 67 | 10 | 5 | 1 | 8 |
| trojan | G0 | PC-LOCAL4-PERM | 29 | 67 | 10 | 5 | 1 | 8 |
| trojan | G0 | PC-FOURIER8-PERM | 29 | 67 | 10 | 5 | 1 | 8 |
| trojan | G0 | PC-LOCAL4-GT | 29 | 68 | 10 | 5 | 1 | 7 |
| trojan | G0 | PC-FOURIER8-GT | 29 | 68 | 10 | 5 | 1 | 7 |
| trojan | G0 | RR | 38 | 67 | 2 | 4 | 0 | 9 |
| trojan | G0 | S | 37 | 74 | 3 | 2 | 0 | 4 |
| trojan | G0 | L-P | 36 | 73 | 4 | 3 | 0 | 4 |
| trojan | G1 | PP | 18 | 76 | 22 | 1 | 0 | 3 |
| trojan | G1 | PC-LIN | 17 | 75 | 21 | 2 | 2 | 3 |
| trojan | G1 | PC-LOCAL4 | 17 | 76 | 21 | 1 | 2 | 3 |
| trojan | G1 | PC-FOURIER8 | 17 | 76 | 21 | 1 | 2 | 3 |
| trojan | G1 | PC-LIN-PERM | 18 | 76 | 21 | 1 | 1 | 3 |
| trojan | G1 | PC-LOCAL4-PERM | 18 | 76 | 21 | 1 | 1 | 3 |
| trojan | G1 | PC-FOURIER8-PERM | 18 | 76 | 21 | 1 | 1 | 3 |
| trojan | G1 | PC-LOCAL4-GT | 18 | 76 | 22 | 1 | 0 | 3 |
| trojan | G1 | PC-FOURIER8-GT | 18 | 75 | 22 | 2 | 0 | 3 |
| trojan | G1 | RR | 36 | 72 | 4 | 4 | 0 | 4 |
| trojan | G1 | S | 37 | 74 | 3 | 2 | 0 | 4 |
| trojan | G1 | L-P | 37 | 75 | 3 | 3 | 0 | 2 |
| trojan | G2 | PP | 31 | 71 | 9 | 6 | 0 | 3 |
| trojan | G2 | PC-LIN | 32 | 72 | 8 | 5 | 0 | 3 |
| trojan | G2 | PC-LOCAL4 | 32 | 72 | 8 | 5 | 0 | 3 |
| trojan | G2 | PC-FOURIER8 | 32 | 72 | 8 | 6 | 0 | 2 |
| trojan | G2 | PC-LIN-PERM | 32 | 72 | 8 | 6 | 0 | 2 |
| trojan | G2 | PC-LOCAL4-PERM | 32 | 72 | 8 | 6 | 0 | 2 |
| trojan | G2 | PC-FOURIER8-PERM | 32 | 72 | 8 | 6 | 0 | 2 |
| trojan | G2 | PC-LOCAL4-GT | 32 | 72 | 8 | 5 | 0 | 3 |
| trojan | G2 | PC-FOURIER8-GT | 33 | 72 | 7 | 5 | 0 | 3 |
| trojan | G2 | RR | 36 | 72 | 4 | 5 | 0 | 3 |
| trojan | G2 | S | 35 | 74 | 5 | 2 | 0 | 4 |
| trojan | G2 | L-P | 36 | 73 | 4 | 2 | 0 | 5 |
| vmess | G0 | PP | 31 | 64 | 8 | 6 | 1 | 10 |
| vmess | G0 | PC-LIN | 30 | 64 | 9 | 6 | 1 | 10 |
| vmess | G0 | PC-LOCAL4 | 30 | 64 | 9 | 6 | 1 | 10 |
| vmess | G0 | PC-FOURIER8 | 30 | 64 | 9 | 6 | 1 | 10 |
| vmess | G0 | PC-LIN-PERM | 30 | 63 | 9 | 8 | 1 | 9 |
| vmess | G0 | PC-LOCAL4-PERM | 30 | 63 | 9 | 8 | 1 | 9 |
| vmess | G0 | PC-FOURIER8-PERM | 30 | 63 | 9 | 8 | 1 | 9 |
| vmess | G0 | PC-LOCAL4-GT | 30 | 64 | 9 | 7 | 1 | 9 |
| vmess | G0 | PC-FOURIER8-GT | 31 | 64 | 8 | 7 | 1 | 9 |
| vmess | G0 | RR | 38 | 64 | 2 | 4 | 0 | 12 |
| vmess | G0 | S | 38 | 69 | 2 | 2 | 0 | 9 |
| vmess | G0 | L-P | 37 | 72 | 3 | 2 | 0 | 6 |
| vmess | G1 | PP | 20 | 74 | 20 | 5 | 0 | 1 |
| vmess | G1 | PC-LIN | 21 | 75 | 18 | 5 | 1 | 0 |
| vmess | G1 | PC-LOCAL4 | 21 | 75 | 18 | 5 | 1 | 0 |
| vmess | G1 | PC-FOURIER8 | 21 | 75 | 19 | 5 | 0 | 0 |
| vmess | G1 | PC-LIN-PERM | 21 | 75 | 19 | 5 | 0 | 0 |
| vmess | G1 | PC-LOCAL4-PERM | 21 | 75 | 19 | 5 | 0 | 0 |
| vmess | G1 | PC-FOURIER8-PERM | 21 | 75 | 19 | 5 | 0 | 0 |
| vmess | G1 | PC-LOCAL4-GT | 21 | 75 | 19 | 5 | 0 | 0 |
| vmess | G1 | PC-FOURIER8-GT | 21 | 75 | 19 | 5 | 0 | 0 |
| vmess | G1 | RR | 31 | 78 | 8 | 2 | 1 | 0 |
| vmess | G1 | S | 31 | 79 | 8 | 1 | 1 | 0 |
| vmess | G1 | L-P | 33 | 77 | 7 | 2 | 0 | 1 |
| vmess | G2 | PP | 19 | 68 | 21 | 8 | 0 | 4 |
| vmess | G2 | PC-LIN | 19 | 67 | 21 | 7 | 0 | 6 |
| vmess | G2 | PC-LOCAL4 | 19 | 67 | 21 | 7 | 0 | 6 |
| vmess | G2 | PC-FOURIER8 | 19 | 67 | 21 | 7 | 0 | 6 |
| vmess | G2 | PC-LIN-PERM | 22 | 67 | 18 | 7 | 0 | 6 |
| vmess | G2 | PC-LOCAL4-PERM | 22 | 67 | 18 | 7 | 0 | 6 |
| vmess | G2 | PC-FOURIER8-PERM | 22 | 67 | 18 | 7 | 0 | 6 |
| vmess | G2 | PC-LOCAL4-GT | 19 | 67 | 21 | 7 | 0 | 6 |
| vmess | G2 | PC-FOURIER8-GT | 19 | 68 | 21 | 6 | 0 | 6 |
| vmess | G2 | RR | 28 | 66 | 12 | 8 | 0 | 6 |
| vmess | G2 | S | 28 | 74 | 12 | 3 | 0 | 3 |
| vmess | G2 | L-P | 29 | 75 | 11 | 4 | 0 | 1 |

## 修复及新增错误

| candidate | reference | target | group | is_U | repaired | added_error | changed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PP | PC-LIN | shadowsocks | G0 | False | 0 | 2 | 2 |
| PP | PC-LIN | shadowsocks | G0 | True | 1 | 0 | 1 |
| PP | PC-LIN | shadowsocks | G1 | True | 0 | 0 | 0 |
| PP | PC-LIN | shadowsocks | G1 | False | 0 | 0 | 0 |
| PP | PC-LIN | shadowsocks | G2 | False | 1 | 0 | 1 |
| PP | PC-LIN | shadowsocks | G2 | True | 2 | 1 | 3 |
| PP | PC-LIN | vless | G0 | False | 1 | 0 | 1 |
| PP | PC-LIN | vless | G0 | True | 0 | 1 | 1 |
| PP | PC-LIN | vless | G1 | True | 0 | 2 | 3 |
| PP | PC-LIN | vless | G1 | False | 0 | 0 | 0 |
| PP | PC-LIN | vless | G2 | False | 2 | 1 | 4 |
| PP | PC-LIN | vless | G2 | True | 1 | 1 | 2 |
| PP | PC-LIN | trojan | G0 | False | 1 | 0 | 2 |
| PP | PC-LIN | trojan | G0 | True | 0 | 1 | 1 |
| PP | PC-LIN | trojan | G1 | True | 1 | 0 | 3 |
| PP | PC-LIN | trojan | G1 | False | 1 | 0 | 1 |
| PP | PC-LIN | trojan | G2 | False | 0 | 1 | 2 |
| PP | PC-LIN | trojan | G2 | True | 0 | 1 | 2 |
| PP | PC-LIN | vmess | G0 | True | 1 | 0 | 1 |
| PP | PC-LIN | vmess | G0 | False | 1 | 1 | 2 |
| PP | PC-LIN | vmess | G1 | False | 0 | 1 | 1 |
| PP | PC-LIN | vmess | G1 | True | 0 | 1 | 2 |
| PP | PC-LIN | vmess | G2 | False | 2 | 1 | 4 |
| PP | PC-LIN | vmess | G2 | True | 1 | 1 | 2 |
| PP | PC-LOCAL4 | shadowsocks | G0 | False | 0 | 2 | 2 |
| PP | PC-LOCAL4 | shadowsocks | G0 | True | 1 | 0 | 1 |
| PP | PC-LOCAL4 | shadowsocks | G1 | True | 0 | 0 | 0 |
| PP | PC-LOCAL4 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4 | shadowsocks | G2 | False | 1 | 0 | 1 |
| PP | PC-LOCAL4 | shadowsocks | G2 | True | 2 | 1 | 3 |
| PP | PC-LOCAL4 | vless | G0 | False | 1 | 0 | 1 |
| PP | PC-LOCAL4 | vless | G0 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4 | vless | G1 | True | 0 | 2 | 3 |
| PP | PC-LOCAL4 | vless | G1 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4 | vless | G2 | False | 2 | 1 | 4 |
| PP | PC-LOCAL4 | vless | G2 | True | 1 | 1 | 2 |
| PP | PC-LOCAL4 | trojan | G0 | False | 1 | 0 | 2 |
| PP | PC-LOCAL4 | trojan | G0 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4 | trojan | G1 | True | 1 | 0 | 3 |
| PP | PC-LOCAL4 | trojan | G1 | False | 1 | 1 | 2 |
| PP | PC-LOCAL4 | trojan | G2 | False | 0 | 1 | 2 |
| PP | PC-LOCAL4 | trojan | G2 | True | 0 | 1 | 2 |
| PP | PC-LOCAL4 | vmess | G0 | True | 1 | 0 | 1 |
| PP | PC-LOCAL4 | vmess | G0 | False | 1 | 1 | 2 |
| PP | PC-LOCAL4 | vmess | G1 | False | 0 | 1 | 1 |
| PP | PC-LOCAL4 | vmess | G1 | True | 0 | 1 | 2 |
| PP | PC-LOCAL4 | vmess | G2 | False | 2 | 1 | 4 |
| PP | PC-LOCAL4 | vmess | G2 | True | 1 | 1 | 2 |
| PP | PC-FOURIER8 | shadowsocks | G0 | False | 0 | 1 | 1 |
| PP | PC-FOURIER8 | shadowsocks | G0 | True | 1 | 0 | 1 |
| PP | PC-FOURIER8 | shadowsocks | G1 | True | 0 | 0 | 0 |
| PP | PC-FOURIER8 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PP | PC-FOURIER8 | shadowsocks | G2 | False | 1 | 0 | 1 |
| PP | PC-FOURIER8 | shadowsocks | G2 | True | 1 | 1 | 2 |
| PP | PC-FOURIER8 | vless | G0 | False | 1 | 0 | 1 |
| PP | PC-FOURIER8 | vless | G0 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8 | vless | G1 | True | 0 | 2 | 3 |
| PP | PC-FOURIER8 | vless | G1 | False | 0 | 0 | 0 |
| PP | PC-FOURIER8 | vless | G2 | False | 2 | 1 | 4 |
| PP | PC-FOURIER8 | vless | G2 | True | 1 | 1 | 2 |
| PP | PC-FOURIER8 | trojan | G0 | False | 1 | 0 | 2 |
| PP | PC-FOURIER8 | trojan | G0 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8 | trojan | G1 | True | 1 | 0 | 3 |
| PP | PC-FOURIER8 | trojan | G1 | False | 1 | 1 | 2 |
| PP | PC-FOURIER8 | trojan | G2 | False | 0 | 1 | 1 |
| PP | PC-FOURIER8 | trojan | G2 | True | 0 | 1 | 2 |
| PP | PC-FOURIER8 | vmess | G0 | True | 1 | 0 | 1 |
| PP | PC-FOURIER8 | vmess | G0 | False | 1 | 1 | 2 |
| PP | PC-FOURIER8 | vmess | G1 | False | 0 | 1 | 1 |
| PP | PC-FOURIER8 | vmess | G1 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8 | vmess | G2 | False | 2 | 1 | 4 |
| PP | PC-FOURIER8 | vmess | G2 | True | 1 | 1 | 2 |
| PP | PC-LIN-PERM | shadowsocks | G0 | False | 0 | 0 | 0 |
| PP | PC-LIN-PERM | shadowsocks | G0 | True | 0 | 0 | 0 |
| PP | PC-LIN-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PP | PC-LIN-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PP | PC-LIN-PERM | shadowsocks | G2 | False | 0 | 0 | 0 |
| PP | PC-LIN-PERM | shadowsocks | G2 | True | 0 | 1 | 1 |
| PP | PC-LIN-PERM | vless | G0 | False | 0 | 0 | 0 |
| PP | PC-LIN-PERM | vless | G0 | True | 0 | 3 | 3 |
| PP | PC-LIN-PERM | vless | G1 | True | 1 | 3 | 5 |
| PP | PC-LIN-PERM | vless | G1 | False | 0 | 0 | 0 |
| PP | PC-LIN-PERM | vless | G2 | False | 1 | 1 | 2 |
| PP | PC-LIN-PERM | vless | G2 | True | 0 | 4 | 4 |
| PP | PC-LIN-PERM | trojan | G0 | False | 2 | 0 | 3 |
| PP | PC-LIN-PERM | trojan | G0 | True | 0 | 1 | 1 |
| PP | PC-LIN-PERM | trojan | G1 | True | 0 | 0 | 1 |
| PP | PC-LIN-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PP | PC-LIN-PERM | trojan | G2 | False | 0 | 1 | 1 |
| PP | PC-LIN-PERM | trojan | G2 | True | 0 | 1 | 2 |
| PP | PC-LIN-PERM | vmess | G0 | True | 1 | 0 | 1 |
| PP | PC-LIN-PERM | vmess | G0 | False | 2 | 1 | 5 |
| PP | PC-LIN-PERM | vmess | G1 | False | 0 | 1 | 1 |
| PP | PC-LIN-PERM | vmess | G1 | True | 0 | 1 | 1 |
| PP | PC-LIN-PERM | vmess | G2 | False | 2 | 1 | 4 |
| PP | PC-LIN-PERM | vmess | G2 | True | 1 | 4 | 5 |
| PP | PC-LOCAL4-PERM | shadowsocks | G0 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4-PERM | shadowsocks | G0 | True | 0 | 0 | 0 |
| PP | PC-LOCAL4-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4-PERM | shadowsocks | G2 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4-PERM | shadowsocks | G2 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4-PERM | vless | G0 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4-PERM | vless | G0 | True | 0 | 3 | 3 |
| PP | PC-LOCAL4-PERM | vless | G1 | True | 1 | 2 | 4 |
| PP | PC-LOCAL4-PERM | vless | G1 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4-PERM | vless | G2 | False | 1 | 1 | 2 |
| PP | PC-LOCAL4-PERM | vless | G2 | True | 0 | 4 | 4 |
| PP | PC-LOCAL4-PERM | trojan | G0 | False | 2 | 0 | 3 |
| PP | PC-LOCAL4-PERM | trojan | G0 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4-PERM | trojan | G1 | True | 0 | 0 | 1 |
| PP | PC-LOCAL4-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4-PERM | trojan | G2 | False | 0 | 1 | 1 |
| PP | PC-LOCAL4-PERM | trojan | G2 | True | 0 | 1 | 2 |
| PP | PC-LOCAL4-PERM | vmess | G0 | True | 1 | 0 | 1 |
| PP | PC-LOCAL4-PERM | vmess | G0 | False | 2 | 1 | 5 |
| PP | PC-LOCAL4-PERM | vmess | G1 | False | 0 | 1 | 1 |
| PP | PC-LOCAL4-PERM | vmess | G1 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4-PERM | vmess | G2 | False | 2 | 1 | 4 |
| PP | PC-LOCAL4-PERM | vmess | G2 | True | 1 | 4 | 5 |
| PP | PC-FOURIER8-PERM | shadowsocks | G0 | False | 0 | 0 | 0 |
| PP | PC-FOURIER8-PERM | shadowsocks | G0 | True | 0 | 0 | 0 |
| PP | PC-FOURIER8-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PP | PC-FOURIER8-PERM | shadowsocks | G2 | False | 0 | 0 | 0 |
| PP | PC-FOURIER8-PERM | shadowsocks | G2 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8-PERM | vless | G0 | False | 0 | 0 | 0 |
| PP | PC-FOURIER8-PERM | vless | G0 | True | 0 | 3 | 3 |
| PP | PC-FOURIER8-PERM | vless | G1 | True | 1 | 1 | 3 |
| PP | PC-FOURIER8-PERM | vless | G1 | False | 0 | 0 | 0 |
| PP | PC-FOURIER8-PERM | vless | G2 | False | 1 | 1 | 2 |
| PP | PC-FOURIER8-PERM | vless | G2 | True | 0 | 4 | 4 |
| PP | PC-FOURIER8-PERM | trojan | G0 | False | 2 | 0 | 3 |
| PP | PC-FOURIER8-PERM | trojan | G0 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8-PERM | trojan | G1 | True | 0 | 0 | 1 |
| PP | PC-FOURIER8-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PP | PC-FOURIER8-PERM | trojan | G2 | False | 0 | 1 | 1 |
| PP | PC-FOURIER8-PERM | trojan | G2 | True | 0 | 1 | 2 |
| PP | PC-FOURIER8-PERM | vmess | G0 | True | 1 | 0 | 1 |
| PP | PC-FOURIER8-PERM | vmess | G0 | False | 2 | 1 | 5 |
| PP | PC-FOURIER8-PERM | vmess | G1 | False | 0 | 1 | 1 |
| PP | PC-FOURIER8-PERM | vmess | G1 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8-PERM | vmess | G2 | False | 2 | 1 | 4 |
| PP | PC-FOURIER8-PERM | vmess | G2 | True | 1 | 4 | 5 |
| PP | PC-LOCAL4-GT | shadowsocks | G0 | False | 0 | 1 | 2 |
| PP | PC-LOCAL4-GT | shadowsocks | G0 | True | 1 | 0 | 1 |
| PP | PC-LOCAL4-GT | shadowsocks | G1 | True | 0 | 0 | 0 |
| PP | PC-LOCAL4-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4-GT | shadowsocks | G2 | False | 1 | 0 | 1 |
| PP | PC-LOCAL4-GT | shadowsocks | G2 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4-GT | vless | G0 | False | 2 | 0 | 2 |
| PP | PC-LOCAL4-GT | vless | G0 | True | 0 | 3 | 3 |
| PP | PC-LOCAL4-GT | vless | G1 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4-GT | vless | G1 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4-GT | vless | G2 | False | 3 | 1 | 4 |
| PP | PC-LOCAL4-GT | vless | G2 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4-GT | trojan | G0 | False | 1 | 0 | 1 |
| PP | PC-LOCAL4-GT | trojan | G0 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4-GT | trojan | G1 | True | 0 | 0 | 0 |
| PP | PC-LOCAL4-GT | trojan | G1 | False | 0 | 0 | 0 |
| PP | PC-LOCAL4-GT | trojan | G2 | False | 0 | 1 | 2 |
| PP | PC-LOCAL4-GT | trojan | G2 | True | 1 | 2 | 4 |
| PP | PC-LOCAL4-GT | vmess | G0 | True | 1 | 0 | 1 |
| PP | PC-LOCAL4-GT | vmess | G0 | False | 1 | 1 | 3 |
| PP | PC-LOCAL4-GT | vmess | G1 | False | 0 | 1 | 1 |
| PP | PC-LOCAL4-GT | vmess | G1 | True | 0 | 1 | 1 |
| PP | PC-LOCAL4-GT | vmess | G2 | False | 2 | 1 | 4 |
| PP | PC-LOCAL4-GT | vmess | G2 | True | 0 | 0 | 0 |
| PP | PC-FOURIER8-GT | shadowsocks | G0 | False | 0 | 0 | 1 |
| PP | PC-FOURIER8-GT | shadowsocks | G0 | True | 1 | 0 | 1 |
| PP | PC-FOURIER8-GT | shadowsocks | G1 | True | 0 | 0 | 0 |
| PP | PC-FOURIER8-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PP | PC-FOURIER8-GT | shadowsocks | G2 | False | 1 | 0 | 1 |
| PP | PC-FOURIER8-GT | shadowsocks | G2 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8-GT | vless | G0 | False | 1 | 0 | 1 |
| PP | PC-FOURIER8-GT | vless | G0 | True | 0 | 3 | 3 |
| PP | PC-FOURIER8-GT | vless | G1 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8-GT | vless | G1 | False | 0 | 0 | 0 |
| PP | PC-FOURIER8-GT | vless | G2 | False | 3 | 1 | 4 |
| PP | PC-FOURIER8-GT | vless | G2 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8-GT | trojan | G0 | False | 1 | 0 | 1 |
| PP | PC-FOURIER8-GT | trojan | G0 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8-GT | trojan | G1 | True | 0 | 0 | 0 |
| PP | PC-FOURIER8-GT | trojan | G1 | False | 1 | 0 | 1 |
| PP | PC-FOURIER8-GT | trojan | G2 | False | 0 | 1 | 2 |
| PP | PC-FOURIER8-GT | trojan | G2 | True | 0 | 2 | 3 |
| PP | PC-FOURIER8-GT | vmess | G0 | True | 0 | 0 | 0 |
| PP | PC-FOURIER8-GT | vmess | G0 | False | 1 | 1 | 3 |
| PP | PC-FOURIER8-GT | vmess | G1 | False | 0 | 1 | 1 |
| PP | PC-FOURIER8-GT | vmess | G1 | True | 0 | 1 | 1 |
| PP | PC-FOURIER8-GT | vmess | G2 | False | 1 | 1 | 3 |
| PP | PC-FOURIER8-GT | vmess | G2 | True | 0 | 0 | 0 |
| PP | RR | shadowsocks | G0 | False | 0 | 2 | 6 |
| PP | RR | shadowsocks | G0 | True | 1 | 1 | 2 |
| PP | RR | shadowsocks | G1 | True | 0 | 9 | 10 |
| PP | RR | shadowsocks | G1 | False | 0 | 2 | 3 |
| PP | RR | shadowsocks | G2 | False | 2 | 0 | 2 |
| PP | RR | shadowsocks | G2 | True | 8 | 7 | 15 |
| PP | RR | vless | G0 | False | 0 | 2 | 3 |
| PP | RR | vless | G0 | True | 1 | 11 | 13 |
| PP | RR | vless | G1 | True | 2 | 12 | 17 |
| PP | RR | vless | G1 | False | 3 | 3 | 6 |
| PP | RR | vless | G2 | False | 4 | 4 | 10 |
| PP | RR | vless | G2 | True | 2 | 6 | 8 |
| PP | RR | trojan | G0 | False | 3 | 1 | 5 |
| PP | RR | trojan | G0 | True | 0 | 10 | 10 |
| PP | RR | trojan | G1 | True | 1 | 19 | 21 |
| PP | RR | trojan | G1 | False | 4 | 0 | 5 |
| PP | RR | trojan | G2 | False | 4 | 5 | 9 |
| PP | RR | trojan | G2 | True | 1 | 6 | 7 |
| PP | RR | vmess | G0 | True | 2 | 9 | 11 |
| PP | RR | vmess | G0 | False | 3 | 3 | 10 |
| PP | RR | vmess | G1 | False | 0 | 4 | 4 |
| PP | RR | vmess | G1 | True | 1 | 12 | 14 |
| PP | RR | vmess | G2 | False | 5 | 3 | 11 |
| PP | RR | vmess | G2 | True | 6 | 15 | 21 |
| PP | S | shadowsocks | G0 | False | 3 | 10 | 16 |
| PP | S | shadowsocks | G0 | True | 6 | 1 | 7 |
| PP | S | shadowsocks | G1 | True | 0 | 8 | 10 |
| PP | S | shadowsocks | G1 | False | 4 | 4 | 8 |
| PP | S | shadowsocks | G2 | False | 3 | 5 | 9 |
| PP | S | shadowsocks | G2 | True | 8 | 8 | 18 |
| PP | S | vless | G0 | False | 3 | 6 | 11 |
| PP | S | vless | G0 | True | 2 | 13 | 17 |
| PP | S | vless | G1 | True | 2 | 14 | 18 |
| PP | S | vless | G1 | False | 3 | 2 | 6 |
| PP | S | vless | G2 | False | 3 | 6 | 10 |
| PP | S | vless | G2 | True | 2 | 6 | 8 |
| PP | S | trojan | G0 | False | 2 | 7 | 10 |
| PP | S | trojan | G0 | True | 1 | 10 | 11 |
| PP | S | trojan | G1 | True | 0 | 19 | 21 |
| PP | S | trojan | G1 | False | 3 | 1 | 4 |
| PP | S | trojan | G2 | False | 2 | 5 | 8 |
| PP | S | trojan | G2 | True | 1 | 5 | 7 |
| PP | S | vmess | G0 | True | 2 | 9 | 11 |
| PP | S | vmess | G0 | False | 4 | 9 | 16 |
| PP | S | vmess | G1 | False | 0 | 5 | 5 |
| PP | S | vmess | G1 | True | 2 | 13 | 16 |
| PP | S | vmess | G2 | False | 2 | 8 | 11 |
| PP | S | vmess | G2 | True | 5 | 14 | 19 |
| PP | L-P | shadowsocks | G0 | False | 2 | 10 | 13 |
| PP | L-P | shadowsocks | G0 | True | 5 | 1 | 6 |
| PP | L-P | shadowsocks | G1 | True | 0 | 10 | 11 |
| PP | L-P | shadowsocks | G1 | False | 2 | 4 | 6 |
| PP | L-P | shadowsocks | G2 | False | 4 | 5 | 10 |
| PP | L-P | shadowsocks | G2 | True | 3 | 10 | 14 |
| PP | L-P | vless | G0 | False | 2 | 6 | 9 |
| PP | L-P | vless | G0 | True | 1 | 12 | 15 |
| PP | L-P | vless | G1 | True | 2 | 14 | 18 |
| PP | L-P | vless | G1 | False | 4 | 2 | 8 |
| PP | L-P | vless | G2 | False | 1 | 7 | 9 |
| PP | L-P | vless | G2 | True | 3 | 7 | 10 |
| PP | L-P | trojan | G0 | False | 2 | 6 | 9 |
| PP | L-P | trojan | G0 | True | 1 | 9 | 11 |
| PP | L-P | trojan | G1 | True | 0 | 19 | 21 |
| PP | L-P | trojan | G1 | False | 2 | 1 | 3 |
| PP | L-P | trojan | G2 | False | 2 | 4 | 7 |
| PP | L-P | trojan | G2 | True | 1 | 6 | 8 |
| PP | L-P | vmess | G0 | True | 2 | 8 | 11 |
| PP | L-P | vmess | G0 | False | 3 | 11 | 16 |
| PP | L-P | vmess | G1 | False | 1 | 4 | 6 |
| PP | L-P | vmess | G1 | True | 1 | 14 | 15 |
| PP | L-P | vmess | G2 | False | 0 | 7 | 8 |
| PP | L-P | vmess | G2 | True | 5 | 15 | 20 |
| PC-LIN | PP | shadowsocks | G0 | False | 2 | 0 | 2 |
| PC-LIN | PP | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LIN | PP | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LIN | PP | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN | PP | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LIN | PP | shadowsocks | G2 | True | 1 | 2 | 3 |
| PC-LIN | PP | vless | G0 | False | 0 | 1 | 1 |
| PC-LIN | PP | vless | G0 | True | 1 | 0 | 1 |
| PC-LIN | PP | vless | G1 | True | 2 | 0 | 3 |
| PC-LIN | PP | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN | PP | vless | G2 | False | 1 | 2 | 4 |
| PC-LIN | PP | vless | G2 | True | 1 | 1 | 2 |
| PC-LIN | PP | trojan | G0 | False | 0 | 1 | 2 |
| PC-LIN | PP | trojan | G0 | True | 1 | 0 | 1 |
| PC-LIN | PP | trojan | G1 | True | 0 | 1 | 3 |
| PC-LIN | PP | trojan | G1 | False | 0 | 1 | 1 |
| PC-LIN | PP | trojan | G2 | False | 1 | 0 | 2 |
| PC-LIN | PP | trojan | G2 | True | 1 | 0 | 2 |
| PC-LIN | PP | vmess | G0 | True | 0 | 1 | 1 |
| PC-LIN | PP | vmess | G0 | False | 1 | 1 | 2 |
| PC-LIN | PP | vmess | G1 | False | 1 | 0 | 1 |
| PC-LIN | PP | vmess | G1 | True | 1 | 0 | 2 |
| PC-LIN | PP | vmess | G2 | False | 1 | 2 | 4 |
| PC-LIN | PP | vmess | G2 | True | 1 | 1 | 2 |
| PC-LIN | PC-LOCAL4 | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vless | G0 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vless | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vless | G1 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vless | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vless | G2 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | trojan | G0 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | trojan | G1 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | trojan | G1 | False | 0 | 1 | 1 |
| PC-LIN | PC-LOCAL4 | trojan | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | trojan | G2 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vmess | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vmess | G0 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vmess | G1 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4 | vmess | G2 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | shadowsocks | G0 | False | 1 | 0 | 1 |
| PC-LIN | PC-FOURIER8 | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | shadowsocks | G2 | True | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8 | vless | G0 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | vless | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | vless | G1 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | vless | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | vless | G2 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | trojan | G0 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | trojan | G1 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | trojan | G1 | False | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8 | trojan | G2 | False | 0 | 0 | 1 |
| PC-LIN | PC-FOURIER8 | trojan | G2 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | vmess | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | vmess | G0 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | vmess | G1 | True | 0 | 0 | 1 |
| PC-LIN | PC-FOURIER8 | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8 | vmess | G2 | True | 0 | 0 | 0 |
| PC-LIN | PC-LIN-PERM | shadowsocks | G0 | False | 2 | 0 | 2 |
| PC-LIN | PC-LIN-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LIN | PC-LIN-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-LIN | PC-LIN-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LIN-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LIN | PC-LIN-PERM | shadowsocks | G2 | True | 0 | 2 | 2 |
| PC-LIN | PC-LIN-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-LIN | PC-LIN-PERM | vless | G0 | True | 0 | 2 | 2 |
| PC-LIN | PC-LIN-PERM | vless | G1 | True | 1 | 1 | 2 |
| PC-LIN | PC-LIN-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LIN-PERM | vless | G2 | False | 0 | 1 | 2 |
| PC-LIN | PC-LIN-PERM | vless | G2 | True | 0 | 4 | 4 |
| PC-LIN | PC-LIN-PERM | trojan | G0 | False | 1 | 0 | 1 |
| PC-LIN | PC-LIN-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-LIN-PERM | trojan | G1 | True | 0 | 1 | 2 |
| PC-LIN | PC-LIN-PERM | trojan | G1 | False | 0 | 1 | 1 |
| PC-LIN | PC-LIN-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-LIN | PC-LIN-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-LIN | PC-LIN-PERM | vmess | G0 | True | 1 | 1 | 2 |
| PC-LIN | PC-LIN-PERM | vmess | G0 | False | 1 | 0 | 3 |
| PC-LIN | PC-LIN-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LIN-PERM | vmess | G1 | True | 0 | 0 | 1 |
| PC-LIN | PC-LIN-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-LIN-PERM | vmess | G2 | True | 0 | 3 | 3 |
| PC-LIN | PC-LOCAL4-PERM | shadowsocks | G0 | False | 2 | 0 | 2 |
| PC-LIN | PC-LOCAL4-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LIN | PC-LOCAL4-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-LIN | PC-LOCAL4-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LIN | PC-LOCAL4-PERM | shadowsocks | G2 | True | 0 | 2 | 2 |
| PC-LIN | PC-LOCAL4-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-LIN | PC-LOCAL4-PERM | vless | G0 | True | 0 | 2 | 2 |
| PC-LIN | PC-LOCAL4-PERM | vless | G1 | True | 2 | 1 | 3 |
| PC-LIN | PC-LOCAL4-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-PERM | vless | G2 | False | 0 | 1 | 2 |
| PC-LIN | PC-LOCAL4-PERM | vless | G2 | True | 0 | 4 | 4 |
| PC-LIN | PC-LOCAL4-PERM | trojan | G0 | False | 1 | 0 | 1 |
| PC-LIN | PC-LOCAL4-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-PERM | trojan | G1 | True | 0 | 1 | 2 |
| PC-LIN | PC-LOCAL4-PERM | trojan | G1 | False | 0 | 1 | 1 |
| PC-LIN | PC-LOCAL4-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-LIN | PC-LOCAL4-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-LIN | PC-LOCAL4-PERM | vmess | G0 | True | 1 | 1 | 2 |
| PC-LIN | PC-LOCAL4-PERM | vmess | G0 | False | 1 | 0 | 3 |
| PC-LIN | PC-LOCAL4-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-PERM | vmess | G1 | True | 0 | 0 | 1 |
| PC-LIN | PC-LOCAL4-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-PERM | vmess | G2 | True | 0 | 3 | 3 |
| PC-LIN | PC-FOURIER8-PERM | shadowsocks | G0 | False | 2 | 0 | 2 |
| PC-LIN | PC-FOURIER8-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8-PERM | shadowsocks | G2 | True | 0 | 2 | 2 |
| PC-LIN | PC-FOURIER8-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8-PERM | vless | G0 | True | 0 | 2 | 2 |
| PC-LIN | PC-FOURIER8-PERM | vless | G1 | True | 2 | 0 | 2 |
| PC-LIN | PC-FOURIER8-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-PERM | vless | G2 | False | 0 | 1 | 2 |
| PC-LIN | PC-FOURIER8-PERM | vless | G2 | True | 0 | 4 | 4 |
| PC-LIN | PC-FOURIER8-PERM | trojan | G0 | False | 1 | 0 | 1 |
| PC-LIN | PC-FOURIER8-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-PERM | trojan | G1 | True | 0 | 1 | 2 |
| PC-LIN | PC-FOURIER8-PERM | trojan | G1 | False | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-LIN | PC-FOURIER8-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-LIN | PC-FOURIER8-PERM | vmess | G0 | True | 1 | 1 | 2 |
| PC-LIN | PC-FOURIER8-PERM | vmess | G0 | False | 1 | 0 | 3 |
| PC-LIN | PC-FOURIER8-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-PERM | vmess | G1 | True | 0 | 0 | 1 |
| PC-LIN | PC-FOURIER8-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-PERM | vmess | G2 | True | 0 | 3 | 3 |
| PC-LIN | PC-LOCAL4-GT | shadowsocks | G0 | False | 1 | 0 | 2 |
| PC-LIN | PC-LOCAL4-GT | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-GT | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-GT | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-LIN | PC-LOCAL4-GT | shadowsocks | G2 | True | 0 | 2 | 2 |
| PC-LIN | PC-LOCAL4-GT | vless | G0 | False | 1 | 0 | 1 |
| PC-LIN | PC-LOCAL4-GT | vless | G0 | True | 0 | 2 | 2 |
| PC-LIN | PC-LOCAL4-GT | vless | G1 | True | 1 | 0 | 2 |
| PC-LIN | PC-LOCAL4-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-GT | vless | G2 | False | 1 | 0 | 2 |
| PC-LIN | PC-LOCAL4-GT | vless | G2 | True | 0 | 1 | 1 |
| PC-LIN | PC-LOCAL4-GT | trojan | G0 | False | 0 | 0 | 1 |
| PC-LIN | PC-LOCAL4-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-GT | trojan | G1 | True | 0 | 1 | 3 |
| PC-LIN | PC-LOCAL4-GT | trojan | G1 | False | 0 | 1 | 1 |
| PC-LIN | PC-LOCAL4-GT | trojan | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-GT | trojan | G2 | True | 1 | 1 | 2 |
| PC-LIN | PC-LOCAL4-GT | vmess | G0 | True | 1 | 1 | 2 |
| PC-LIN | PC-LOCAL4-GT | vmess | G0 | False | 1 | 1 | 3 |
| PC-LIN | PC-LOCAL4-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-GT | vmess | G1 | True | 0 | 0 | 1 |
| PC-LIN | PC-LOCAL4-GT | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-LOCAL4-GT | vmess | G2 | True | 1 | 1 | 2 |
| PC-LIN | PC-FOURIER8-GT | shadowsocks | G0 | False | 2 | 0 | 3 |
| PC-LIN | PC-FOURIER8-GT | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-GT | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-GT | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-LIN | PC-FOURIER8-GT | shadowsocks | G2 | True | 0 | 2 | 2 |
| PC-LIN | PC-FOURIER8-GT | vless | G0 | False | 1 | 1 | 2 |
| PC-LIN | PC-FOURIER8-GT | vless | G0 | True | 0 | 2 | 2 |
| PC-LIN | PC-FOURIER8-GT | vless | G1 | True | 1 | 0 | 2 |
| PC-LIN | PC-FOURIER8-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-GT | vless | G2 | False | 1 | 0 | 2 |
| PC-LIN | PC-FOURIER8-GT | vless | G2 | True | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8-GT | trojan | G0 | False | 0 | 0 | 1 |
| PC-LIN | PC-FOURIER8-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-GT | trojan | G1 | True | 0 | 1 | 3 |
| PC-LIN | PC-FOURIER8-GT | trojan | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-GT | trojan | G2 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-GT | trojan | G2 | True | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8-GT | vmess | G0 | True | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8-GT | vmess | G0 | False | 1 | 1 | 3 |
| PC-LIN | PC-FOURIER8-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN | PC-FOURIER8-GT | vmess | G1 | True | 0 | 0 | 1 |
| PC-LIN | PC-FOURIER8-GT | vmess | G2 | False | 0 | 1 | 1 |
| PC-LIN | PC-FOURIER8-GT | vmess | G2 | True | 1 | 1 | 2 |
| PC-LIN | RR | shadowsocks | G0 | False | 2 | 2 | 7 |
| PC-LIN | RR | shadowsocks | G0 | True | 1 | 2 | 3 |
| PC-LIN | RR | shadowsocks | G1 | True | 0 | 9 | 10 |
| PC-LIN | RR | shadowsocks | G1 | False | 0 | 2 | 3 |
| PC-LIN | RR | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LIN | RR | shadowsocks | G2 | True | 6 | 6 | 12 |
| PC-LIN | RR | vless | G0 | False | 0 | 3 | 4 |
| PC-LIN | RR | vless | G0 | True | 1 | 10 | 12 |
| PC-LIN | RR | vless | G1 | True | 4 | 12 | 17 |
| PC-LIN | RR | vless | G1 | False | 3 | 3 | 6 |
| PC-LIN | RR | vless | G2 | False | 3 | 4 | 10 |
| PC-LIN | RR | vless | G2 | True | 1 | 5 | 6 |
| PC-LIN | RR | trojan | G0 | False | 2 | 1 | 5 |
| PC-LIN | RR | trojan | G0 | True | 0 | 9 | 9 |
| PC-LIN | RR | trojan | G1 | True | 1 | 20 | 22 |
| PC-LIN | RR | trojan | G1 | False | 3 | 0 | 5 |
| PC-LIN | RR | trojan | G2 | False | 4 | 4 | 9 |
| PC-LIN | RR | trojan | G2 | True | 1 | 5 | 7 |
| PC-LIN | RR | vmess | G0 | True | 1 | 9 | 11 |
| PC-LIN | RR | vmess | G0 | False | 3 | 3 | 10 |
| PC-LIN | RR | vmess | G1 | False | 0 | 3 | 3 |
| PC-LIN | RR | vmess | G1 | True | 2 | 12 | 16 |
| PC-LIN | RR | vmess | G2 | False | 4 | 3 | 10 |
| PC-LIN | RR | vmess | G2 | True | 5 | 14 | 19 |
| PC-LIN | S | shadowsocks | G0 | False | 4 | 9 | 15 |
| PC-LIN | S | shadowsocks | G0 | True | 6 | 2 | 8 |
| PC-LIN | S | shadowsocks | G1 | True | 0 | 8 | 10 |
| PC-LIN | S | shadowsocks | G1 | False | 4 | 4 | 8 |
| PC-LIN | S | shadowsocks | G2 | False | 3 | 6 | 10 |
| PC-LIN | S | shadowsocks | G2 | True | 6 | 7 | 15 |
| PC-LIN | S | vless | G0 | False | 3 | 7 | 12 |
| PC-LIN | S | vless | G0 | True | 2 | 12 | 16 |
| PC-LIN | S | vless | G1 | True | 4 | 14 | 18 |
| PC-LIN | S | vless | G1 | False | 3 | 2 | 6 |
| PC-LIN | S | vless | G2 | False | 3 | 7 | 11 |
| PC-LIN | S | vless | G2 | True | 1 | 5 | 6 |
| PC-LIN | S | trojan | G0 | False | 1 | 7 | 9 |
| PC-LIN | S | trojan | G0 | True | 1 | 9 | 10 |
| PC-LIN | S | trojan | G1 | True | 0 | 20 | 22 |
| PC-LIN | S | trojan | G1 | False | 2 | 1 | 4 |
| PC-LIN | S | trojan | G2 | False | 3 | 5 | 9 |
| PC-LIN | S | trojan | G2 | True | 2 | 5 | 8 |
| PC-LIN | S | vmess | G0 | True | 1 | 9 | 11 |
| PC-LIN | S | vmess | G0 | False | 4 | 9 | 16 |
| PC-LIN | S | vmess | G1 | False | 0 | 4 | 4 |
| PC-LIN | S | vmess | G1 | True | 2 | 12 | 16 |
| PC-LIN | S | vmess | G2 | False | 1 | 8 | 11 |
| PC-LIN | S | vmess | G2 | True | 4 | 13 | 17 |
| PC-LIN | L-P | shadowsocks | G0 | False | 3 | 9 | 13 |
| PC-LIN | L-P | shadowsocks | G0 | True | 5 | 2 | 7 |
| PC-LIN | L-P | shadowsocks | G1 | True | 0 | 10 | 11 |
| PC-LIN | L-P | shadowsocks | G1 | False | 2 | 4 | 6 |
| PC-LIN | L-P | shadowsocks | G2 | False | 4 | 6 | 11 |
| PC-LIN | L-P | shadowsocks | G2 | True | 2 | 10 | 13 |
| PC-LIN | L-P | vless | G0 | False | 2 | 7 | 10 |
| PC-LIN | L-P | vless | G0 | True | 1 | 11 | 14 |
| PC-LIN | L-P | vless | G1 | True | 4 | 14 | 18 |
| PC-LIN | L-P | vless | G1 | False | 4 | 2 | 8 |
| PC-LIN | L-P | vless | G2 | False | 0 | 7 | 8 |
| PC-LIN | L-P | vless | G2 | True | 2 | 6 | 8 |
| PC-LIN | L-P | trojan | G0 | False | 1 | 6 | 8 |
| PC-LIN | L-P | trojan | G0 | True | 1 | 8 | 10 |
| PC-LIN | L-P | trojan | G1 | True | 0 | 20 | 22 |
| PC-LIN | L-P | trojan | G1 | False | 2 | 2 | 4 |
| PC-LIN | L-P | trojan | G2 | False | 2 | 3 | 6 |
| PC-LIN | L-P | trojan | G2 | True | 2 | 6 | 8 |
| PC-LIN | L-P | vmess | G0 | True | 2 | 9 | 12 |
| PC-LIN | L-P | vmess | G0 | False | 3 | 11 | 16 |
| PC-LIN | L-P | vmess | G1 | False | 1 | 3 | 5 |
| PC-LIN | L-P | vmess | G1 | True | 1 | 13 | 15 |
| PC-LIN | L-P | vmess | G2 | False | 1 | 9 | 11 |
| PC-LIN | L-P | vmess | G2 | True | 4 | 14 | 19 |
| PC-LOCAL4 | PP | shadowsocks | G0 | False | 2 | 0 | 2 |
| PC-LOCAL4 | PP | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PP | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PP | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PP | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4 | PP | shadowsocks | G2 | True | 1 | 2 | 3 |
| PC-LOCAL4 | PP | vless | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4 | PP | vless | G0 | True | 1 | 0 | 1 |
| PC-LOCAL4 | PP | vless | G1 | True | 2 | 0 | 3 |
| PC-LOCAL4 | PP | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PP | vless | G2 | False | 1 | 2 | 4 |
| PC-LOCAL4 | PP | vless | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PP | trojan | G0 | False | 0 | 1 | 2 |
| PC-LOCAL4 | PP | trojan | G0 | True | 1 | 0 | 1 |
| PC-LOCAL4 | PP | trojan | G1 | True | 0 | 1 | 3 |
| PC-LOCAL4 | PP | trojan | G1 | False | 1 | 1 | 2 |
| PC-LOCAL4 | PP | trojan | G2 | False | 1 | 0 | 2 |
| PC-LOCAL4 | PP | trojan | G2 | True | 1 | 0 | 2 |
| PC-LOCAL4 | PP | vmess | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PP | vmess | G0 | False | 1 | 1 | 2 |
| PC-LOCAL4 | PP | vmess | G1 | False | 1 | 0 | 1 |
| PC-LOCAL4 | PP | vmess | G1 | True | 1 | 0 | 2 |
| PC-LOCAL4 | PP | vmess | G2 | False | 1 | 2 | 4 |
| PC-LOCAL4 | PP | vmess | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LIN | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vless | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vless | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vless | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vless | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vless | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | trojan | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | trojan | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | trojan | G1 | False | 1 | 0 | 1 |
| PC-LOCAL4 | PC-LIN | trojan | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | trojan | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vmess | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vmess | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN | vmess | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | shadowsocks | G0 | False | 1 | 0 | 1 |
| PC-LOCAL4 | PC-FOURIER8 | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | shadowsocks | G2 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-FOURIER8 | vless | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | vless | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | vless | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | vless | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | vless | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | trojan | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | trojan | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | trojan | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4 | PC-FOURIER8 | trojan | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | vmess | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | vmess | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | vmess | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4 | PC-FOURIER8 | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8 | vmess | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN-PERM | shadowsocks | G0 | False | 2 | 0 | 2 |
| PC-LOCAL4 | PC-LIN-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-LIN-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-LIN-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4 | PC-LIN-PERM | shadowsocks | G2 | True | 0 | 2 | 2 |
| PC-LOCAL4 | PC-LIN-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4 | PC-LIN-PERM | vless | G0 | True | 0 | 2 | 2 |
| PC-LOCAL4 | PC-LIN-PERM | vless | G1 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LIN-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN-PERM | vless | G2 | False | 0 | 1 | 2 |
| PC-LOCAL4 | PC-LIN-PERM | vless | G2 | True | 0 | 4 | 4 |
| PC-LOCAL4 | PC-LIN-PERM | trojan | G0 | False | 1 | 0 | 1 |
| PC-LOCAL4 | PC-LIN-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN-PERM | trojan | G1 | True | 0 | 1 | 2 |
| PC-LOCAL4 | PC-LIN-PERM | trojan | G1 | False | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LIN-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4 | PC-LIN-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LIN-PERM | vmess | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LIN-PERM | vmess | G0 | False | 1 | 0 | 3 |
| PC-LOCAL4 | PC-LIN-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN-PERM | vmess | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4 | PC-LIN-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LIN-PERM | vmess | G2 | True | 0 | 3 | 3 |
| PC-LOCAL4 | PC-LOCAL4-PERM | shadowsocks | G0 | False | 2 | 0 | 2 |
| PC-LOCAL4 | PC-LOCAL4-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-LOCAL4-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-LOCAL4-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4 | PC-LOCAL4-PERM | shadowsocks | G2 | True | 0 | 2 | 2 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vless | G0 | True | 0 | 2 | 2 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vless | G1 | True | 2 | 1 | 3 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vless | G2 | False | 0 | 1 | 2 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vless | G2 | True | 0 | 4 | 4 |
| PC-LOCAL4 | PC-LOCAL4-PERM | trojan | G0 | False | 1 | 0 | 1 |
| PC-LOCAL4 | PC-LOCAL4-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-PERM | trojan | G1 | True | 0 | 1 | 2 |
| PC-LOCAL4 | PC-LOCAL4-PERM | trojan | G1 | False | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LOCAL4-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4 | PC-LOCAL4-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vmess | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vmess | G0 | False | 1 | 0 | 3 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vmess | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-PERM | vmess | G2 | True | 0 | 3 | 3 |
| PC-LOCAL4 | PC-FOURIER8-PERM | shadowsocks | G0 | False | 2 | 0 | 2 |
| PC-LOCAL4 | PC-FOURIER8-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-FOURIER8-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-FOURIER8-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4 | PC-FOURIER8-PERM | shadowsocks | G2 | True | 0 | 2 | 2 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vless | G0 | True | 0 | 2 | 2 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vless | G1 | True | 2 | 0 | 2 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vless | G2 | False | 0 | 1 | 2 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vless | G2 | True | 0 | 4 | 4 |
| PC-LOCAL4 | PC-FOURIER8-PERM | trojan | G0 | False | 1 | 0 | 1 |
| PC-LOCAL4 | PC-FOURIER8-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-PERM | trojan | G1 | True | 0 | 1 | 2 |
| PC-LOCAL4 | PC-FOURIER8-PERM | trojan | G1 | False | 1 | 1 | 2 |
| PC-LOCAL4 | PC-FOURIER8-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4 | PC-FOURIER8-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vmess | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vmess | G0 | False | 1 | 0 | 3 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vmess | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-PERM | vmess | G2 | True | 0 | 3 | 3 |
| PC-LOCAL4 | PC-LOCAL4-GT | shadowsocks | G0 | False | 1 | 0 | 2 |
| PC-LOCAL4 | PC-LOCAL4-GT | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-GT | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-GT | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LOCAL4-GT | shadowsocks | G2 | True | 0 | 2 | 2 |
| PC-LOCAL4 | PC-LOCAL4-GT | vless | G0 | False | 1 | 0 | 1 |
| PC-LOCAL4 | PC-LOCAL4-GT | vless | G0 | True | 0 | 2 | 2 |
| PC-LOCAL4 | PC-LOCAL4-GT | vless | G1 | True | 1 | 0 | 2 |
| PC-LOCAL4 | PC-LOCAL4-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-GT | vless | G2 | False | 1 | 0 | 2 |
| PC-LOCAL4 | PC-LOCAL4-GT | vless | G2 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-LOCAL4-GT | trojan | G0 | False | 0 | 0 | 1 |
| PC-LOCAL4 | PC-LOCAL4-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-GT | trojan | G1 | True | 0 | 1 | 3 |
| PC-LOCAL4 | PC-LOCAL4-GT | trojan | G1 | False | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LOCAL4-GT | trojan | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-GT | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LOCAL4-GT | vmess | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-LOCAL4-GT | vmess | G0 | False | 1 | 1 | 3 |
| PC-LOCAL4 | PC-LOCAL4-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-GT | vmess | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4 | PC-LOCAL4-GT | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-LOCAL4-GT | vmess | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4 | PC-FOURIER8-GT | shadowsocks | G0 | False | 2 | 0 | 3 |
| PC-LOCAL4 | PC-FOURIER8-GT | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-GT | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-GT | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-LOCAL4 | PC-FOURIER8-GT | shadowsocks | G2 | True | 0 | 2 | 2 |
| PC-LOCAL4 | PC-FOURIER8-GT | vless | G0 | False | 1 | 1 | 2 |
| PC-LOCAL4 | PC-FOURIER8-GT | vless | G0 | True | 0 | 2 | 2 |
| PC-LOCAL4 | PC-FOURIER8-GT | vless | G1 | True | 1 | 0 | 2 |
| PC-LOCAL4 | PC-FOURIER8-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-GT | vless | G2 | False | 1 | 0 | 2 |
| PC-LOCAL4 | PC-FOURIER8-GT | vless | G2 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-FOURIER8-GT | trojan | G0 | False | 0 | 0 | 1 |
| PC-LOCAL4 | PC-FOURIER8-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-GT | trojan | G1 | True | 0 | 1 | 3 |
| PC-LOCAL4 | PC-FOURIER8-GT | trojan | G1 | False | 1 | 0 | 1 |
| PC-LOCAL4 | PC-FOURIER8-GT | trojan | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-GT | trojan | G2 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-FOURIER8-GT | vmess | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4 | PC-FOURIER8-GT | vmess | G0 | False | 1 | 1 | 3 |
| PC-LOCAL4 | PC-FOURIER8-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4 | PC-FOURIER8-GT | vmess | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4 | PC-FOURIER8-GT | vmess | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4 | PC-FOURIER8-GT | vmess | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4 | RR | shadowsocks | G0 | False | 2 | 2 | 7 |
| PC-LOCAL4 | RR | shadowsocks | G0 | True | 1 | 2 | 3 |
| PC-LOCAL4 | RR | shadowsocks | G1 | True | 0 | 9 | 10 |
| PC-LOCAL4 | RR | shadowsocks | G1 | False | 0 | 2 | 3 |
| PC-LOCAL4 | RR | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LOCAL4 | RR | shadowsocks | G2 | True | 6 | 6 | 12 |
| PC-LOCAL4 | RR | vless | G0 | False | 0 | 3 | 4 |
| PC-LOCAL4 | RR | vless | G0 | True | 1 | 10 | 12 |
| PC-LOCAL4 | RR | vless | G1 | True | 4 | 12 | 17 |
| PC-LOCAL4 | RR | vless | G1 | False | 3 | 3 | 6 |
| PC-LOCAL4 | RR | vless | G2 | False | 3 | 4 | 10 |
| PC-LOCAL4 | RR | vless | G2 | True | 1 | 5 | 6 |
| PC-LOCAL4 | RR | trojan | G0 | False | 2 | 1 | 5 |
| PC-LOCAL4 | RR | trojan | G0 | True | 0 | 9 | 9 |
| PC-LOCAL4 | RR | trojan | G1 | True | 1 | 20 | 22 |
| PC-LOCAL4 | RR | trojan | G1 | False | 4 | 0 | 6 |
| PC-LOCAL4 | RR | trojan | G2 | False | 4 | 4 | 9 |
| PC-LOCAL4 | RR | trojan | G2 | True | 1 | 5 | 7 |
| PC-LOCAL4 | RR | vmess | G0 | True | 1 | 9 | 11 |
| PC-LOCAL4 | RR | vmess | G0 | False | 3 | 3 | 10 |
| PC-LOCAL4 | RR | vmess | G1 | False | 0 | 3 | 3 |
| PC-LOCAL4 | RR | vmess | G1 | True | 2 | 12 | 16 |
| PC-LOCAL4 | RR | vmess | G2 | False | 4 | 3 | 10 |
| PC-LOCAL4 | RR | vmess | G2 | True | 5 | 14 | 19 |
| PC-LOCAL4 | S | shadowsocks | G0 | False | 4 | 9 | 15 |
| PC-LOCAL4 | S | shadowsocks | G0 | True | 6 | 2 | 8 |
| PC-LOCAL4 | S | shadowsocks | G1 | True | 0 | 8 | 10 |
| PC-LOCAL4 | S | shadowsocks | G1 | False | 4 | 4 | 8 |
| PC-LOCAL4 | S | shadowsocks | G2 | False | 3 | 6 | 10 |
| PC-LOCAL4 | S | shadowsocks | G2 | True | 6 | 7 | 15 |
| PC-LOCAL4 | S | vless | G0 | False | 3 | 7 | 12 |
| PC-LOCAL4 | S | vless | G0 | True | 2 | 12 | 16 |
| PC-LOCAL4 | S | vless | G1 | True | 4 | 14 | 18 |
| PC-LOCAL4 | S | vless | G1 | False | 3 | 2 | 6 |
| PC-LOCAL4 | S | vless | G2 | False | 3 | 7 | 11 |
| PC-LOCAL4 | S | vless | G2 | True | 1 | 5 | 6 |
| PC-LOCAL4 | S | trojan | G0 | False | 1 | 7 | 9 |
| PC-LOCAL4 | S | trojan | G0 | True | 1 | 9 | 10 |
| PC-LOCAL4 | S | trojan | G1 | True | 0 | 20 | 22 |
| PC-LOCAL4 | S | trojan | G1 | False | 3 | 1 | 5 |
| PC-LOCAL4 | S | trojan | G2 | False | 3 | 5 | 9 |
| PC-LOCAL4 | S | trojan | G2 | True | 2 | 5 | 8 |
| PC-LOCAL4 | S | vmess | G0 | True | 1 | 9 | 11 |
| PC-LOCAL4 | S | vmess | G0 | False | 4 | 9 | 16 |
| PC-LOCAL4 | S | vmess | G1 | False | 0 | 4 | 4 |
| PC-LOCAL4 | S | vmess | G1 | True | 2 | 12 | 16 |
| PC-LOCAL4 | S | vmess | G2 | False | 1 | 8 | 11 |
| PC-LOCAL4 | S | vmess | G2 | True | 4 | 13 | 17 |
| PC-LOCAL4 | L-P | shadowsocks | G0 | False | 3 | 9 | 13 |
| PC-LOCAL4 | L-P | shadowsocks | G0 | True | 5 | 2 | 7 |
| PC-LOCAL4 | L-P | shadowsocks | G1 | True | 0 | 10 | 11 |
| PC-LOCAL4 | L-P | shadowsocks | G1 | False | 2 | 4 | 6 |
| PC-LOCAL4 | L-P | shadowsocks | G2 | False | 4 | 6 | 11 |
| PC-LOCAL4 | L-P | shadowsocks | G2 | True | 2 | 10 | 13 |
| PC-LOCAL4 | L-P | vless | G0 | False | 2 | 7 | 10 |
| PC-LOCAL4 | L-P | vless | G0 | True | 1 | 11 | 14 |
| PC-LOCAL4 | L-P | vless | G1 | True | 4 | 14 | 18 |
| PC-LOCAL4 | L-P | vless | G1 | False | 4 | 2 | 8 |
| PC-LOCAL4 | L-P | vless | G2 | False | 0 | 7 | 8 |
| PC-LOCAL4 | L-P | vless | G2 | True | 2 | 6 | 8 |
| PC-LOCAL4 | L-P | trojan | G0 | False | 1 | 6 | 8 |
| PC-LOCAL4 | L-P | trojan | G0 | True | 1 | 8 | 10 |
| PC-LOCAL4 | L-P | trojan | G1 | True | 0 | 20 | 22 |
| PC-LOCAL4 | L-P | trojan | G1 | False | 3 | 2 | 5 |
| PC-LOCAL4 | L-P | trojan | G2 | False | 2 | 3 | 6 |
| PC-LOCAL4 | L-P | trojan | G2 | True | 2 | 6 | 8 |
| PC-LOCAL4 | L-P | vmess | G0 | True | 2 | 9 | 12 |
| PC-LOCAL4 | L-P | vmess | G0 | False | 3 | 11 | 16 |
| PC-LOCAL4 | L-P | vmess | G1 | False | 1 | 3 | 5 |
| PC-LOCAL4 | L-P | vmess | G1 | True | 1 | 13 | 15 |
| PC-LOCAL4 | L-P | vmess | G2 | False | 1 | 9 | 11 |
| PC-LOCAL4 | L-P | vmess | G2 | True | 4 | 14 | 19 |
| PC-FOURIER8 | PP | shadowsocks | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PP | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PP | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PP | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PP | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PP | shadowsocks | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PP | vless | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PP | vless | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8 | PP | vless | G1 | True | 2 | 0 | 3 |
| PC-FOURIER8 | PP | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PP | vless | G2 | False | 1 | 2 | 4 |
| PC-FOURIER8 | PP | vless | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PP | trojan | G0 | False | 0 | 1 | 2 |
| PC-FOURIER8 | PP | trojan | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8 | PP | trojan | G1 | True | 0 | 1 | 3 |
| PC-FOURIER8 | PP | trojan | G1 | False | 1 | 1 | 2 |
| PC-FOURIER8 | PP | trojan | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PP | trojan | G2 | True | 1 | 0 | 2 |
| PC-FOURIER8 | PP | vmess | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PP | vmess | G0 | False | 1 | 1 | 2 |
| PC-FOURIER8 | PP | vmess | G1 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PP | vmess | G1 | True | 1 | 0 | 1 |
| PC-FOURIER8 | PP | vmess | G2 | False | 1 | 2 | 4 |
| PC-FOURIER8 | PP | vmess | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LIN | shadowsocks | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LIN | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8 | PC-LIN | vless | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | vless | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | vless | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | vless | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | vless | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | trojan | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | trojan | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | trojan | G1 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PC-LIN | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8 | PC-LIN | trojan | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | vmess | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | vmess | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | vmess | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8 | PC-LIN | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN | vmess | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | shadowsocks | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LOCAL4 | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8 | PC-LOCAL4 | vless | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | vless | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | vless | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | vless | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | vless | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | trojan | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | trojan | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | trojan | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8 | PC-LOCAL4 | trojan | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | vmess | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | vmess | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | vmess | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8 | PC-LOCAL4 | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4 | vmess | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN-PERM | shadowsocks | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PC-LIN-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LIN-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LIN-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LIN-PERM | shadowsocks | G2 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LIN-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LIN-PERM | vless | G0 | True | 0 | 2 | 2 |
| PC-FOURIER8 | PC-LIN-PERM | vless | G1 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LIN-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN-PERM | vless | G2 | False | 0 | 1 | 2 |
| PC-FOURIER8 | PC-LIN-PERM | vless | G2 | True | 0 | 4 | 4 |
| PC-FOURIER8 | PC-LIN-PERM | trojan | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PC-LIN-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN-PERM | trojan | G1 | True | 0 | 1 | 2 |
| PC-FOURIER8 | PC-LIN-PERM | trojan | G1 | False | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LIN-PERM | trojan | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LIN-PERM | vmess | G0 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LIN-PERM | vmess | G0 | False | 1 | 0 | 3 |
| PC-FOURIER8 | PC-LIN-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LIN-PERM | vmess | G2 | True | 0 | 3 | 3 |
| PC-FOURIER8 | PC-LOCAL4-PERM | shadowsocks | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PC-LOCAL4-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LOCAL4-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LOCAL4-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LOCAL4-PERM | shadowsocks | G2 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vless | G0 | True | 0 | 2 | 2 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vless | G1 | True | 2 | 1 | 3 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vless | G2 | False | 0 | 1 | 2 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vless | G2 | True | 0 | 4 | 4 |
| PC-FOURIER8 | PC-LOCAL4-PERM | trojan | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PC-LOCAL4-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-PERM | trojan | G1 | True | 0 | 1 | 2 |
| PC-FOURIER8 | PC-LOCAL4-PERM | trojan | G1 | False | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LOCAL4-PERM | trojan | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vmess | G0 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vmess | G0 | False | 1 | 0 | 3 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-PERM | vmess | G2 | True | 0 | 3 | 3 |
| PC-FOURIER8 | PC-FOURIER8-PERM | shadowsocks | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PC-FOURIER8-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-FOURIER8-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-FOURIER8-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PC-FOURIER8-PERM | shadowsocks | G2 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vless | G0 | True | 0 | 2 | 2 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vless | G1 | True | 2 | 0 | 2 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vless | G2 | False | 0 | 1 | 2 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vless | G2 | True | 0 | 4 | 4 |
| PC-FOURIER8 | PC-FOURIER8-PERM | trojan | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PC-FOURIER8-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-PERM | trojan | G1 | True | 0 | 1 | 2 |
| PC-FOURIER8 | PC-FOURIER8-PERM | trojan | G1 | False | 1 | 1 | 2 |
| PC-FOURIER8 | PC-FOURIER8-PERM | trojan | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vmess | G0 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vmess | G0 | False | 1 | 0 | 3 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-PERM | vmess | G2 | True | 0 | 3 | 3 |
| PC-FOURIER8 | PC-LOCAL4-GT | shadowsocks | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8 | PC-LOCAL4-GT | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-GT | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-GT | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LOCAL4-GT | shadowsocks | G2 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LOCAL4-GT | vless | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PC-LOCAL4-GT | vless | G0 | True | 0 | 2 | 2 |
| PC-FOURIER8 | PC-LOCAL4-GT | vless | G1 | True | 1 | 0 | 2 |
| PC-FOURIER8 | PC-LOCAL4-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-GT | vless | G2 | False | 1 | 0 | 2 |
| PC-FOURIER8 | PC-LOCAL4-GT | vless | G2 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-LOCAL4-GT | trojan | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8 | PC-LOCAL4-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-GT | trojan | G1 | True | 0 | 1 | 3 |
| PC-FOURIER8 | PC-LOCAL4-GT | trojan | G1 | False | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LOCAL4-GT | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8 | PC-LOCAL4-GT | trojan | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LOCAL4-GT | vmess | G0 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-LOCAL4-GT | vmess | G0 | False | 1 | 1 | 3 |
| PC-FOURIER8 | PC-LOCAL4-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-GT | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-GT | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-LOCAL4-GT | vmess | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8 | PC-FOURIER8-GT | shadowsocks | G0 | False | 1 | 0 | 2 |
| PC-FOURIER8 | PC-FOURIER8-GT | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-GT | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-GT | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-FOURIER8 | PC-FOURIER8-GT | shadowsocks | G2 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-FOURIER8-GT | vless | G0 | False | 1 | 1 | 2 |
| PC-FOURIER8 | PC-FOURIER8-GT | vless | G0 | True | 0 | 2 | 2 |
| PC-FOURIER8 | PC-FOURIER8-GT | vless | G1 | True | 1 | 0 | 2 |
| PC-FOURIER8 | PC-FOURIER8-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-GT | vless | G2 | False | 1 | 0 | 2 |
| PC-FOURIER8 | PC-FOURIER8-GT | vless | G2 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-FOURIER8-GT | trojan | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8 | PC-FOURIER8-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-GT | trojan | G1 | True | 0 | 1 | 3 |
| PC-FOURIER8 | PC-FOURIER8-GT | trojan | G1 | False | 1 | 0 | 1 |
| PC-FOURIER8 | PC-FOURIER8-GT | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8 | PC-FOURIER8-GT | trojan | G2 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-FOURIER8-GT | vmess | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8 | PC-FOURIER8-GT | vmess | G0 | False | 1 | 1 | 3 |
| PC-FOURIER8 | PC-FOURIER8-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-GT | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8 | PC-FOURIER8-GT | vmess | G2 | False | 0 | 1 | 1 |
| PC-FOURIER8 | PC-FOURIER8-GT | vmess | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8 | RR | shadowsocks | G0 | False | 1 | 2 | 6 |
| PC-FOURIER8 | RR | shadowsocks | G0 | True | 1 | 2 | 3 |
| PC-FOURIER8 | RR | shadowsocks | G1 | True | 0 | 9 | 10 |
| PC-FOURIER8 | RR | shadowsocks | G1 | False | 0 | 2 | 3 |
| PC-FOURIER8 | RR | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8 | RR | shadowsocks | G2 | True | 7 | 6 | 13 |
| PC-FOURIER8 | RR | vless | G0 | False | 0 | 3 | 4 |
| PC-FOURIER8 | RR | vless | G0 | True | 1 | 10 | 12 |
| PC-FOURIER8 | RR | vless | G1 | True | 4 | 12 | 17 |
| PC-FOURIER8 | RR | vless | G1 | False | 3 | 3 | 6 |
| PC-FOURIER8 | RR | vless | G2 | False | 3 | 4 | 10 |
| PC-FOURIER8 | RR | vless | G2 | True | 1 | 5 | 6 |
| PC-FOURIER8 | RR | trojan | G0 | False | 2 | 1 | 5 |
| PC-FOURIER8 | RR | trojan | G0 | True | 0 | 9 | 9 |
| PC-FOURIER8 | RR | trojan | G1 | True | 1 | 20 | 22 |
| PC-FOURIER8 | RR | trojan | G1 | False | 4 | 0 | 6 |
| PC-FOURIER8 | RR | trojan | G2 | False | 4 | 4 | 8 |
| PC-FOURIER8 | RR | trojan | G2 | True | 1 | 5 | 7 |
| PC-FOURIER8 | RR | vmess | G0 | True | 1 | 9 | 11 |
| PC-FOURIER8 | RR | vmess | G0 | False | 3 | 3 | 10 |
| PC-FOURIER8 | RR | vmess | G1 | False | 0 | 3 | 3 |
| PC-FOURIER8 | RR | vmess | G1 | True | 2 | 12 | 15 |
| PC-FOURIER8 | RR | vmess | G2 | False | 4 | 3 | 10 |
| PC-FOURIER8 | RR | vmess | G2 | True | 5 | 14 | 19 |
| PC-FOURIER8 | S | shadowsocks | G0 | False | 3 | 9 | 15 |
| PC-FOURIER8 | S | shadowsocks | G0 | True | 6 | 2 | 8 |
| PC-FOURIER8 | S | shadowsocks | G1 | True | 0 | 8 | 10 |
| PC-FOURIER8 | S | shadowsocks | G1 | False | 4 | 4 | 8 |
| PC-FOURIER8 | S | shadowsocks | G2 | False | 3 | 6 | 10 |
| PC-FOURIER8 | S | shadowsocks | G2 | True | 7 | 7 | 16 |
| PC-FOURIER8 | S | vless | G0 | False | 3 | 7 | 12 |
| PC-FOURIER8 | S | vless | G0 | True | 2 | 12 | 16 |
| PC-FOURIER8 | S | vless | G1 | True | 4 | 14 | 18 |
| PC-FOURIER8 | S | vless | G1 | False | 3 | 2 | 6 |
| PC-FOURIER8 | S | vless | G2 | False | 3 | 7 | 11 |
| PC-FOURIER8 | S | vless | G2 | True | 1 | 5 | 6 |
| PC-FOURIER8 | S | trojan | G0 | False | 1 | 7 | 9 |
| PC-FOURIER8 | S | trojan | G0 | True | 1 | 9 | 10 |
| PC-FOURIER8 | S | trojan | G1 | True | 0 | 20 | 22 |
| PC-FOURIER8 | S | trojan | G1 | False | 3 | 1 | 5 |
| PC-FOURIER8 | S | trojan | G2 | False | 3 | 5 | 9 |
| PC-FOURIER8 | S | trojan | G2 | True | 2 | 5 | 8 |
| PC-FOURIER8 | S | vmess | G0 | True | 1 | 9 | 11 |
| PC-FOURIER8 | S | vmess | G0 | False | 4 | 9 | 16 |
| PC-FOURIER8 | S | vmess | G1 | False | 0 | 4 | 4 |
| PC-FOURIER8 | S | vmess | G1 | True | 2 | 12 | 15 |
| PC-FOURIER8 | S | vmess | G2 | False | 1 | 8 | 11 |
| PC-FOURIER8 | S | vmess | G2 | True | 4 | 13 | 17 |
| PC-FOURIER8 | L-P | shadowsocks | G0 | False | 2 | 9 | 12 |
| PC-FOURIER8 | L-P | shadowsocks | G0 | True | 5 | 2 | 7 |
| PC-FOURIER8 | L-P | shadowsocks | G1 | True | 0 | 10 | 11 |
| PC-FOURIER8 | L-P | shadowsocks | G1 | False | 2 | 4 | 6 |
| PC-FOURIER8 | L-P | shadowsocks | G2 | False | 4 | 6 | 11 |
| PC-FOURIER8 | L-P | shadowsocks | G2 | True | 3 | 10 | 14 |
| PC-FOURIER8 | L-P | vless | G0 | False | 2 | 7 | 10 |
| PC-FOURIER8 | L-P | vless | G0 | True | 1 | 11 | 14 |
| PC-FOURIER8 | L-P | vless | G1 | True | 4 | 14 | 18 |
| PC-FOURIER8 | L-P | vless | G1 | False | 4 | 2 | 8 |
| PC-FOURIER8 | L-P | vless | G2 | False | 0 | 7 | 8 |
| PC-FOURIER8 | L-P | vless | G2 | True | 2 | 6 | 8 |
| PC-FOURIER8 | L-P | trojan | G0 | False | 1 | 6 | 8 |
| PC-FOURIER8 | L-P | trojan | G0 | True | 1 | 8 | 10 |
| PC-FOURIER8 | L-P | trojan | G1 | True | 0 | 20 | 22 |
| PC-FOURIER8 | L-P | trojan | G1 | False | 3 | 2 | 5 |
| PC-FOURIER8 | L-P | trojan | G2 | False | 2 | 3 | 6 |
| PC-FOURIER8 | L-P | trojan | G2 | True | 2 | 6 | 8 |
| PC-FOURIER8 | L-P | vmess | G0 | True | 2 | 9 | 12 |
| PC-FOURIER8 | L-P | vmess | G0 | False | 3 | 11 | 16 |
| PC-FOURIER8 | L-P | vmess | G1 | False | 1 | 3 | 5 |
| PC-FOURIER8 | L-P | vmess | G1 | True | 1 | 13 | 14 |
| PC-FOURIER8 | L-P | vmess | G2 | False | 1 | 9 | 11 |
| PC-FOURIER8 | L-P | vmess | G2 | True | 4 | 14 | 19 |
| PC-LIN-PERM | PP | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PP | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PP | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PP | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PP | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PP | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PP | vless | G0 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PP | vless | G0 | True | 3 | 0 | 3 |
| PC-LIN-PERM | PP | vless | G1 | True | 3 | 1 | 5 |
| PC-LIN-PERM | PP | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PP | vless | G2 | False | 1 | 1 | 2 |
| PC-LIN-PERM | PP | vless | G2 | True | 4 | 0 | 4 |
| PC-LIN-PERM | PP | trojan | G0 | False | 0 | 2 | 3 |
| PC-LIN-PERM | PP | trojan | G0 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PP | trojan | G1 | True | 0 | 0 | 1 |
| PC-LIN-PERM | PP | trojan | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PP | trojan | G2 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PP | trojan | G2 | True | 1 | 0 | 2 |
| PC-LIN-PERM | PP | vmess | G0 | True | 0 | 1 | 1 |
| PC-LIN-PERM | PP | vmess | G0 | False | 1 | 2 | 5 |
| PC-LIN-PERM | PP | vmess | G1 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PP | vmess | G1 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PP | vmess | G2 | False | 1 | 2 | 4 |
| PC-LIN-PERM | PP | vmess | G2 | True | 4 | 1 | 5 |
| PC-LIN-PERM | PC-LIN | shadowsocks | G0 | False | 0 | 2 | 2 |
| PC-LIN-PERM | PC-LIN | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LIN | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LIN | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LIN | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LIN | shadowsocks | G2 | True | 2 | 0 | 2 |
| PC-LIN-PERM | PC-LIN | vless | G0 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LIN | vless | G0 | True | 2 | 0 | 2 |
| PC-LIN-PERM | PC-LIN | vless | G1 | True | 1 | 1 | 2 |
| PC-LIN-PERM | PC-LIN | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LIN | vless | G2 | False | 1 | 0 | 2 |
| PC-LIN-PERM | PC-LIN | vless | G2 | True | 4 | 0 | 4 |
| PC-LIN-PERM | PC-LIN | trojan | G0 | False | 0 | 1 | 1 |
| PC-LIN-PERM | PC-LIN | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LIN | trojan | G1 | True | 1 | 0 | 2 |
| PC-LIN-PERM | PC-LIN | trojan | G1 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LIN | trojan | G2 | False | 0 | 0 | 1 |
| PC-LIN-PERM | PC-LIN | trojan | G2 | True | 1 | 1 | 2 |
| PC-LIN-PERM | PC-LIN | vmess | G0 | True | 1 | 1 | 2 |
| PC-LIN-PERM | PC-LIN | vmess | G0 | False | 0 | 1 | 3 |
| PC-LIN-PERM | PC-LIN | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LIN | vmess | G1 | True | 0 | 0 | 1 |
| PC-LIN-PERM | PC-LIN | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LIN | vmess | G2 | True | 3 | 0 | 3 |
| PC-LIN-PERM | PC-LOCAL4 | shadowsocks | G0 | False | 0 | 2 | 2 |
| PC-LIN-PERM | PC-LOCAL4 | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4 | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4 | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4 | shadowsocks | G2 | True | 2 | 0 | 2 |
| PC-LIN-PERM | PC-LOCAL4 | vless | G0 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4 | vless | G0 | True | 2 | 0 | 2 |
| PC-LIN-PERM | PC-LOCAL4 | vless | G1 | True | 1 | 1 | 2 |
| PC-LIN-PERM | PC-LOCAL4 | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4 | vless | G2 | False | 1 | 0 | 2 |
| PC-LIN-PERM | PC-LOCAL4 | vless | G2 | True | 4 | 0 | 4 |
| PC-LIN-PERM | PC-LOCAL4 | trojan | G0 | False | 0 | 1 | 1 |
| PC-LIN-PERM | PC-LOCAL4 | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4 | trojan | G1 | True | 1 | 0 | 2 |
| PC-LIN-PERM | PC-LOCAL4 | trojan | G1 | False | 1 | 1 | 2 |
| PC-LIN-PERM | PC-LOCAL4 | trojan | G2 | False | 0 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4 | trojan | G2 | True | 1 | 1 | 2 |
| PC-LIN-PERM | PC-LOCAL4 | vmess | G0 | True | 1 | 1 | 2 |
| PC-LIN-PERM | PC-LOCAL4 | vmess | G0 | False | 0 | 1 | 3 |
| PC-LIN-PERM | PC-LOCAL4 | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4 | vmess | G1 | True | 0 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4 | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4 | vmess | G2 | True | 3 | 0 | 3 |
| PC-LIN-PERM | PC-FOURIER8 | shadowsocks | G0 | False | 0 | 1 | 1 |
| PC-LIN-PERM | PC-FOURIER8 | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8 | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8 | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8 | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8 | vless | G0 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8 | vless | G0 | True | 2 | 0 | 2 |
| PC-LIN-PERM | PC-FOURIER8 | vless | G1 | True | 1 | 1 | 2 |
| PC-LIN-PERM | PC-FOURIER8 | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8 | vless | G2 | False | 1 | 0 | 2 |
| PC-LIN-PERM | PC-FOURIER8 | vless | G2 | True | 4 | 0 | 4 |
| PC-LIN-PERM | PC-FOURIER8 | trojan | G0 | False | 0 | 1 | 1 |
| PC-LIN-PERM | PC-FOURIER8 | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8 | trojan | G1 | True | 1 | 0 | 2 |
| PC-LIN-PERM | PC-FOURIER8 | trojan | G1 | False | 1 | 1 | 2 |
| PC-LIN-PERM | PC-FOURIER8 | trojan | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8 | trojan | G2 | True | 1 | 1 | 2 |
| PC-LIN-PERM | PC-FOURIER8 | vmess | G0 | True | 1 | 1 | 2 |
| PC-LIN-PERM | PC-FOURIER8 | vmess | G0 | False | 0 | 1 | 3 |
| PC-LIN-PERM | PC-FOURIER8 | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8 | vmess | G1 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8 | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8 | vmess | G2 | True | 3 | 0 | 3 |
| PC-LIN-PERM | PC-LOCAL4-PERM | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vless | G0 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vless | G1 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vless | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vless | G2 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | trojan | G0 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | trojan | G1 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | trojan | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | trojan | G2 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vmess | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vmess | G0 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-PERM | vmess | G2 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vless | G0 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vless | G1 | True | 2 | 0 | 2 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vless | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vless | G2 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | trojan | G0 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | trojan | G1 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | trojan | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | trojan | G2 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vmess | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vmess | G0 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-PERM | vmess | G2 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | shadowsocks | G0 | False | 0 | 1 | 2 |
| PC-LIN-PERM | PC-LOCAL4-GT | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4-GT | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4-GT | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | vless | G0 | False | 2 | 0 | 2 |
| PC-LIN-PERM | PC-LOCAL4-GT | vless | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | vless | G1 | True | 2 | 1 | 4 |
| PC-LIN-PERM | PC-LOCAL4-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | vless | G2 | False | 2 | 0 | 2 |
| PC-LIN-PERM | PC-LOCAL4-GT | vless | G2 | True | 3 | 0 | 3 |
| PC-LIN-PERM | PC-LOCAL4-GT | trojan | G0 | False | 0 | 1 | 2 |
| PC-LIN-PERM | PC-LOCAL4-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | trojan | G1 | True | 0 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4-GT | trojan | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | trojan | G2 | False | 0 | 0 | 1 |
| PC-LIN-PERM | PC-LOCAL4-GT | trojan | G2 | True | 1 | 1 | 2 |
| PC-LIN-PERM | PC-LOCAL4-GT | vmess | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | vmess | G0 | False | 1 | 2 | 4 |
| PC-LIN-PERM | PC-LOCAL4-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | vmess | G1 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | vmess | G2 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-LOCAL4-GT | vmess | G2 | True | 4 | 1 | 5 |
| PC-LIN-PERM | PC-FOURIER8-GT | shadowsocks | G0 | False | 0 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-GT | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-GT | vless | G0 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | vless | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-GT | vless | G1 | True | 2 | 1 | 4 |
| PC-LIN-PERM | PC-FOURIER8-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-GT | vless | G2 | False | 2 | 0 | 2 |
| PC-LIN-PERM | PC-FOURIER8-GT | vless | G2 | True | 3 | 0 | 3 |
| PC-LIN-PERM | PC-FOURIER8-GT | trojan | G0 | False | 0 | 1 | 2 |
| PC-LIN-PERM | PC-FOURIER8-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-GT | trojan | G1 | True | 0 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | trojan | G1 | False | 1 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | trojan | G2 | False | 0 | 0 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | trojan | G2 | True | 0 | 1 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | vmess | G0 | True | 0 | 1 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | vmess | G0 | False | 1 | 2 | 4 |
| PC-LIN-PERM | PC-FOURIER8-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-GT | vmess | G1 | True | 0 | 0 | 0 |
| PC-LIN-PERM | PC-FOURIER8-GT | vmess | G2 | False | 0 | 1 | 1 |
| PC-LIN-PERM | PC-FOURIER8-GT | vmess | G2 | True | 4 | 1 | 5 |
| PC-LIN-PERM | RR | shadowsocks | G0 | False | 0 | 2 | 6 |
| PC-LIN-PERM | RR | shadowsocks | G0 | True | 1 | 1 | 2 |
| PC-LIN-PERM | RR | shadowsocks | G1 | True | 0 | 8 | 9 |
| PC-LIN-PERM | RR | shadowsocks | G1 | False | 0 | 2 | 3 |
| PC-LIN-PERM | RR | shadowsocks | G2 | False | 2 | 0 | 2 |
| PC-LIN-PERM | RR | shadowsocks | G2 | True | 8 | 6 | 14 |
| PC-LIN-PERM | RR | vless | G0 | False | 0 | 2 | 3 |
| PC-LIN-PERM | RR | vless | G0 | True | 1 | 8 | 10 |
| PC-LIN-PERM | RR | vless | G1 | True | 3 | 11 | 15 |
| PC-LIN-PERM | RR | vless | G1 | False | 3 | 3 | 6 |
| PC-LIN-PERM | RR | vless | G2 | False | 4 | 4 | 10 |
| PC-LIN-PERM | RR | vless | G2 | True | 2 | 2 | 4 |
| PC-LIN-PERM | RR | trojan | G0 | False | 2 | 2 | 6 |
| PC-LIN-PERM | RR | trojan | G0 | True | 0 | 9 | 9 |
| PC-LIN-PERM | RR | trojan | G1 | True | 1 | 19 | 21 |
| PC-LIN-PERM | RR | trojan | G1 | False | 4 | 0 | 5 |
| PC-LIN-PERM | RR | trojan | G2 | False | 4 | 4 | 8 |
| PC-LIN-PERM | RR | trojan | G2 | True | 1 | 5 | 7 |
| PC-LIN-PERM | RR | vmess | G0 | True | 1 | 9 | 11 |
| PC-LIN-PERM | RR | vmess | G0 | False | 3 | 4 | 12 |
| PC-LIN-PERM | RR | vmess | G1 | False | 0 | 3 | 3 |
| PC-LIN-PERM | RR | vmess | G1 | True | 2 | 12 | 15 |
| PC-LIN-PERM | RR | vmess | G2 | False | 4 | 3 | 10 |
| PC-LIN-PERM | RR | vmess | G2 | True | 5 | 11 | 16 |
| PC-LIN-PERM | S | shadowsocks | G0 | False | 3 | 10 | 16 |
| PC-LIN-PERM | S | shadowsocks | G0 | True | 6 | 1 | 7 |
| PC-LIN-PERM | S | shadowsocks | G1 | True | 1 | 8 | 11 |
| PC-LIN-PERM | S | shadowsocks | G1 | False | 4 | 4 | 8 |
| PC-LIN-PERM | S | shadowsocks | G2 | False | 3 | 5 | 9 |
| PC-LIN-PERM | S | shadowsocks | G2 | True | 8 | 7 | 17 |
| PC-LIN-PERM | S | vless | G0 | False | 3 | 6 | 11 |
| PC-LIN-PERM | S | vless | G0 | True | 2 | 10 | 14 |
| PC-LIN-PERM | S | vless | G1 | True | 3 | 13 | 16 |
| PC-LIN-PERM | S | vless | G1 | False | 3 | 2 | 6 |
| PC-LIN-PERM | S | vless | G2 | False | 3 | 6 | 10 |
| PC-LIN-PERM | S | vless | G2 | True | 2 | 2 | 4 |
| PC-LIN-PERM | S | trojan | G0 | False | 1 | 8 | 10 |
| PC-LIN-PERM | S | trojan | G0 | True | 1 | 9 | 10 |
| PC-LIN-PERM | S | trojan | G1 | True | 0 | 19 | 21 |
| PC-LIN-PERM | S | trojan | G1 | False | 3 | 1 | 4 |
| PC-LIN-PERM | S | trojan | G2 | False | 3 | 5 | 9 |
| PC-LIN-PERM | S | trojan | G2 | True | 1 | 4 | 7 |
| PC-LIN-PERM | S | vmess | G0 | True | 1 | 9 | 11 |
| PC-LIN-PERM | S | vmess | G0 | False | 4 | 10 | 18 |
| PC-LIN-PERM | S | vmess | G1 | False | 0 | 4 | 4 |
| PC-LIN-PERM | S | vmess | G1 | True | 2 | 12 | 15 |
| PC-LIN-PERM | S | vmess | G2 | False | 1 | 8 | 11 |
| PC-LIN-PERM | S | vmess | G2 | True | 4 | 10 | 14 |
| PC-LIN-PERM | L-P | shadowsocks | G0 | False | 2 | 10 | 13 |
| PC-LIN-PERM | L-P | shadowsocks | G0 | True | 5 | 1 | 6 |
| PC-LIN-PERM | L-P | shadowsocks | G1 | True | 1 | 10 | 12 |
| PC-LIN-PERM | L-P | shadowsocks | G1 | False | 2 | 4 | 6 |
| PC-LIN-PERM | L-P | shadowsocks | G2 | False | 4 | 5 | 10 |
| PC-LIN-PERM | L-P | shadowsocks | G2 | True | 3 | 9 | 13 |
| PC-LIN-PERM | L-P | vless | G0 | False | 2 | 6 | 9 |
| PC-LIN-PERM | L-P | vless | G0 | True | 1 | 9 | 12 |
| PC-LIN-PERM | L-P | vless | G1 | True | 3 | 13 | 16 |
| PC-LIN-PERM | L-P | vless | G1 | False | 4 | 2 | 8 |
| PC-LIN-PERM | L-P | vless | G2 | False | 0 | 6 | 7 |
| PC-LIN-PERM | L-P | vless | G2 | True | 3 | 3 | 6 |
| PC-LIN-PERM | L-P | trojan | G0 | False | 1 | 7 | 9 |
| PC-LIN-PERM | L-P | trojan | G0 | True | 1 | 8 | 10 |
| PC-LIN-PERM | L-P | trojan | G1 | True | 0 | 19 | 21 |
| PC-LIN-PERM | L-P | trojan | G1 | False | 2 | 1 | 3 |
| PC-LIN-PERM | L-P | trojan | G2 | False | 2 | 3 | 6 |
| PC-LIN-PERM | L-P | trojan | G2 | True | 1 | 5 | 7 |
| PC-LIN-PERM | L-P | vmess | G0 | True | 1 | 8 | 10 |
| PC-LIN-PERM | L-P | vmess | G0 | False | 3 | 12 | 18 |
| PC-LIN-PERM | L-P | vmess | G1 | False | 1 | 3 | 5 |
| PC-LIN-PERM | L-P | vmess | G1 | True | 1 | 13 | 14 |
| PC-LIN-PERM | L-P | vmess | G2 | False | 1 | 9 | 11 |
| PC-LIN-PERM | L-P | vmess | G2 | True | 4 | 11 | 16 |
| PC-LOCAL4-PERM | PP | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PP | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PP | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PP | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PP | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PP | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PP | vless | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PP | vless | G0 | True | 3 | 0 | 3 |
| PC-LOCAL4-PERM | PP | vless | G1 | True | 2 | 1 | 4 |
| PC-LOCAL4-PERM | PP | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PP | vless | G2 | False | 1 | 1 | 2 |
| PC-LOCAL4-PERM | PP | vless | G2 | True | 4 | 0 | 4 |
| PC-LOCAL4-PERM | PP | trojan | G0 | False | 0 | 2 | 3 |
| PC-LOCAL4-PERM | PP | trojan | G0 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PP | trojan | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4-PERM | PP | trojan | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PP | trojan | G2 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PP | trojan | G2 | True | 1 | 0 | 2 |
| PC-LOCAL4-PERM | PP | vmess | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4-PERM | PP | vmess | G0 | False | 1 | 2 | 5 |
| PC-LOCAL4-PERM | PP | vmess | G1 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PP | vmess | G1 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PP | vmess | G2 | False | 1 | 2 | 4 |
| PC-LOCAL4-PERM | PP | vmess | G2 | True | 4 | 1 | 5 |
| PC-LOCAL4-PERM | PC-LIN | shadowsocks | G0 | False | 0 | 2 | 2 |
| PC-LOCAL4-PERM | PC-LIN | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LIN | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LIN | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LIN | shadowsocks | G2 | True | 2 | 0 | 2 |
| PC-LOCAL4-PERM | PC-LIN | vless | G0 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LIN | vless | G0 | True | 2 | 0 | 2 |
| PC-LOCAL4-PERM | PC-LIN | vless | G1 | True | 1 | 2 | 3 |
| PC-LOCAL4-PERM | PC-LIN | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN | vless | G2 | False | 1 | 0 | 2 |
| PC-LOCAL4-PERM | PC-LIN | vless | G2 | True | 4 | 0 | 4 |
| PC-LOCAL4-PERM | PC-LIN | trojan | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4-PERM | PC-LIN | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN | trojan | G1 | True | 1 | 0 | 2 |
| PC-LOCAL4-PERM | PC-LIN | trojan | G1 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LIN | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LIN | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-PERM | PC-LIN | vmess | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4-PERM | PC-LIN | vmess | G0 | False | 0 | 1 | 3 |
| PC-LOCAL4-PERM | PC-LIN | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN | vmess | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LIN | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN | vmess | G2 | True | 3 | 0 | 3 |
| PC-LOCAL4-PERM | PC-LOCAL4 | shadowsocks | G0 | False | 0 | 2 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4 | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4 | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4 | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4 | shadowsocks | G2 | True | 2 | 0 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vless | G0 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vless | G0 | True | 2 | 0 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vless | G1 | True | 1 | 2 | 3 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vless | G2 | False | 1 | 0 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vless | G2 | True | 4 | 0 | 4 |
| PC-LOCAL4-PERM | PC-LOCAL4 | trojan | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4 | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4 | trojan | G1 | True | 1 | 0 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4 | trojan | G1 | False | 1 | 1 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4 | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4 | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vmess | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vmess | G0 | False | 0 | 1 | 3 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vmess | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4 | vmess | G2 | True | 3 | 0 | 3 |
| PC-LOCAL4-PERM | PC-FOURIER8 | shadowsocks | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8 | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8 | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8 | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8 | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vless | G0 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vless | G0 | True | 2 | 0 | 2 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vless | G1 | True | 1 | 2 | 3 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vless | G2 | False | 1 | 0 | 2 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vless | G2 | True | 4 | 0 | 4 |
| PC-LOCAL4-PERM | PC-FOURIER8 | trojan | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8 | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8 | trojan | G1 | True | 1 | 0 | 2 |
| PC-LOCAL4-PERM | PC-FOURIER8 | trojan | G1 | False | 1 | 1 | 2 |
| PC-LOCAL4-PERM | PC-FOURIER8 | trojan | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8 | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vmess | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vmess | G0 | False | 0 | 1 | 3 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8 | vmess | G2 | True | 3 | 0 | 3 |
| PC-LOCAL4-PERM | PC-LIN-PERM | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vless | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vless | G1 | True | 0 | 1 | 1 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vless | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vless | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | trojan | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | trojan | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | trojan | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | trojan | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vmess | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vmess | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LIN-PERM | vmess | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vless | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vless | G1 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vless | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vless | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | trojan | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | trojan | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | trojan | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | trojan | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vmess | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vmess | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-PERM | vmess | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | shadowsocks | G0 | False | 0 | 1 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vless | G0 | False | 2 | 0 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vless | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vless | G1 | True | 1 | 1 | 3 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vless | G2 | False | 2 | 0 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vless | G2 | True | 3 | 0 | 3 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | trojan | G0 | False | 0 | 1 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | trojan | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | trojan | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vmess | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vmess | G0 | False | 1 | 2 | 4 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-LOCAL4-GT | vmess | G2 | True | 4 | 1 | 5 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | shadowsocks | G0 | False | 0 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vless | G0 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vless | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vless | G1 | True | 1 | 1 | 3 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vless | G2 | False | 2 | 0 | 2 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vless | G2 | True | 3 | 0 | 3 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | trojan | G0 | False | 0 | 1 | 2 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | trojan | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | trojan | G1 | False | 1 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | trojan | G2 | True | 0 | 1 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vmess | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vmess | G0 | False | 1 | 2 | 4 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vmess | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4-PERM | PC-FOURIER8-GT | vmess | G2 | True | 4 | 1 | 5 |
| PC-LOCAL4-PERM | RR | shadowsocks | G0 | False | 0 | 2 | 6 |
| PC-LOCAL4-PERM | RR | shadowsocks | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4-PERM | RR | shadowsocks | G1 | True | 0 | 8 | 9 |
| PC-LOCAL4-PERM | RR | shadowsocks | G1 | False | 0 | 2 | 3 |
| PC-LOCAL4-PERM | RR | shadowsocks | G2 | False | 2 | 0 | 2 |
| PC-LOCAL4-PERM | RR | shadowsocks | G2 | True | 8 | 6 | 14 |
| PC-LOCAL4-PERM | RR | vless | G0 | False | 0 | 2 | 3 |
| PC-LOCAL4-PERM | RR | vless | G0 | True | 1 | 8 | 10 |
| PC-LOCAL4-PERM | RR | vless | G1 | True | 2 | 11 | 14 |
| PC-LOCAL4-PERM | RR | vless | G1 | False | 3 | 3 | 6 |
| PC-LOCAL4-PERM | RR | vless | G2 | False | 4 | 4 | 10 |
| PC-LOCAL4-PERM | RR | vless | G2 | True | 2 | 2 | 4 |
| PC-LOCAL4-PERM | RR | trojan | G0 | False | 2 | 2 | 6 |
| PC-LOCAL4-PERM | RR | trojan | G0 | True | 0 | 9 | 9 |
| PC-LOCAL4-PERM | RR | trojan | G1 | True | 1 | 19 | 21 |
| PC-LOCAL4-PERM | RR | trojan | G1 | False | 4 | 0 | 5 |
| PC-LOCAL4-PERM | RR | trojan | G2 | False | 4 | 4 | 8 |
| PC-LOCAL4-PERM | RR | trojan | G2 | True | 1 | 5 | 7 |
| PC-LOCAL4-PERM | RR | vmess | G0 | True | 1 | 9 | 11 |
| PC-LOCAL4-PERM | RR | vmess | G0 | False | 3 | 4 | 12 |
| PC-LOCAL4-PERM | RR | vmess | G1 | False | 0 | 3 | 3 |
| PC-LOCAL4-PERM | RR | vmess | G1 | True | 2 | 12 | 15 |
| PC-LOCAL4-PERM | RR | vmess | G2 | False | 4 | 3 | 10 |
| PC-LOCAL4-PERM | RR | vmess | G2 | True | 5 | 11 | 16 |
| PC-LOCAL4-PERM | S | shadowsocks | G0 | False | 3 | 10 | 16 |
| PC-LOCAL4-PERM | S | shadowsocks | G0 | True | 6 | 1 | 7 |
| PC-LOCAL4-PERM | S | shadowsocks | G1 | True | 1 | 8 | 11 |
| PC-LOCAL4-PERM | S | shadowsocks | G1 | False | 4 | 4 | 8 |
| PC-LOCAL4-PERM | S | shadowsocks | G2 | False | 3 | 5 | 9 |
| PC-LOCAL4-PERM | S | shadowsocks | G2 | True | 8 | 7 | 17 |
| PC-LOCAL4-PERM | S | vless | G0 | False | 3 | 6 | 11 |
| PC-LOCAL4-PERM | S | vless | G0 | True | 2 | 10 | 14 |
| PC-LOCAL4-PERM | S | vless | G1 | True | 2 | 13 | 15 |
| PC-LOCAL4-PERM | S | vless | G1 | False | 3 | 2 | 6 |
| PC-LOCAL4-PERM | S | vless | G2 | False | 3 | 6 | 10 |
| PC-LOCAL4-PERM | S | vless | G2 | True | 2 | 2 | 4 |
| PC-LOCAL4-PERM | S | trojan | G0 | False | 1 | 8 | 10 |
| PC-LOCAL4-PERM | S | trojan | G0 | True | 1 | 9 | 10 |
| PC-LOCAL4-PERM | S | trojan | G1 | True | 0 | 19 | 21 |
| PC-LOCAL4-PERM | S | trojan | G1 | False | 3 | 1 | 4 |
| PC-LOCAL4-PERM | S | trojan | G2 | False | 3 | 5 | 9 |
| PC-LOCAL4-PERM | S | trojan | G2 | True | 1 | 4 | 7 |
| PC-LOCAL4-PERM | S | vmess | G0 | True | 1 | 9 | 11 |
| PC-LOCAL4-PERM | S | vmess | G0 | False | 4 | 10 | 18 |
| PC-LOCAL4-PERM | S | vmess | G1 | False | 0 | 4 | 4 |
| PC-LOCAL4-PERM | S | vmess | G1 | True | 2 | 12 | 15 |
| PC-LOCAL4-PERM | S | vmess | G2 | False | 1 | 8 | 11 |
| PC-LOCAL4-PERM | S | vmess | G2 | True | 4 | 10 | 14 |
| PC-LOCAL4-PERM | L-P | shadowsocks | G0 | False | 2 | 10 | 13 |
| PC-LOCAL4-PERM | L-P | shadowsocks | G0 | True | 5 | 1 | 6 |
| PC-LOCAL4-PERM | L-P | shadowsocks | G1 | True | 1 | 10 | 12 |
| PC-LOCAL4-PERM | L-P | shadowsocks | G1 | False | 2 | 4 | 6 |
| PC-LOCAL4-PERM | L-P | shadowsocks | G2 | False | 4 | 5 | 10 |
| PC-LOCAL4-PERM | L-P | shadowsocks | G2 | True | 3 | 9 | 13 |
| PC-LOCAL4-PERM | L-P | vless | G0 | False | 2 | 6 | 9 |
| PC-LOCAL4-PERM | L-P | vless | G0 | True | 1 | 9 | 12 |
| PC-LOCAL4-PERM | L-P | vless | G1 | True | 2 | 13 | 15 |
| PC-LOCAL4-PERM | L-P | vless | G1 | False | 4 | 2 | 8 |
| PC-LOCAL4-PERM | L-P | vless | G2 | False | 0 | 6 | 7 |
| PC-LOCAL4-PERM | L-P | vless | G2 | True | 3 | 3 | 6 |
| PC-LOCAL4-PERM | L-P | trojan | G0 | False | 1 | 7 | 9 |
| PC-LOCAL4-PERM | L-P | trojan | G0 | True | 1 | 8 | 10 |
| PC-LOCAL4-PERM | L-P | trojan | G1 | True | 0 | 19 | 21 |
| PC-LOCAL4-PERM | L-P | trojan | G1 | False | 2 | 1 | 3 |
| PC-LOCAL4-PERM | L-P | trojan | G2 | False | 2 | 3 | 6 |
| PC-LOCAL4-PERM | L-P | trojan | G2 | True | 1 | 5 | 7 |
| PC-LOCAL4-PERM | L-P | vmess | G0 | True | 1 | 8 | 10 |
| PC-LOCAL4-PERM | L-P | vmess | G0 | False | 3 | 12 | 18 |
| PC-LOCAL4-PERM | L-P | vmess | G1 | False | 1 | 3 | 5 |
| PC-LOCAL4-PERM | L-P | vmess | G1 | True | 1 | 13 | 14 |
| PC-LOCAL4-PERM | L-P | vmess | G2 | False | 1 | 9 | 11 |
| PC-LOCAL4-PERM | L-P | vmess | G2 | True | 4 | 11 | 16 |
| PC-FOURIER8-PERM | PP | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PP | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PP | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PP | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PP | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PP | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PP | vless | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PP | vless | G0 | True | 3 | 0 | 3 |
| PC-FOURIER8-PERM | PP | vless | G1 | True | 1 | 1 | 3 |
| PC-FOURIER8-PERM | PP | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PP | vless | G2 | False | 1 | 1 | 2 |
| PC-FOURIER8-PERM | PP | vless | G2 | True | 4 | 0 | 4 |
| PC-FOURIER8-PERM | PP | trojan | G0 | False | 0 | 2 | 3 |
| PC-FOURIER8-PERM | PP | trojan | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PP | trojan | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8-PERM | PP | trojan | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PP | trojan | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PP | trojan | G2 | True | 1 | 0 | 2 |
| PC-FOURIER8-PERM | PP | vmess | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8-PERM | PP | vmess | G0 | False | 1 | 2 | 5 |
| PC-FOURIER8-PERM | PP | vmess | G1 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PP | vmess | G1 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PP | vmess | G2 | False | 1 | 2 | 4 |
| PC-FOURIER8-PERM | PP | vmess | G2 | True | 4 | 1 | 5 |
| PC-FOURIER8-PERM | PC-LIN | shadowsocks | G0 | False | 0 | 2 | 2 |
| PC-FOURIER8-PERM | PC-LIN | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LIN | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LIN | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LIN | shadowsocks | G2 | True | 2 | 0 | 2 |
| PC-FOURIER8-PERM | PC-LIN | vless | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LIN | vless | G0 | True | 2 | 0 | 2 |
| PC-FOURIER8-PERM | PC-LIN | vless | G1 | True | 0 | 2 | 2 |
| PC-FOURIER8-PERM | PC-LIN | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN | vless | G2 | False | 1 | 0 | 2 |
| PC-FOURIER8-PERM | PC-LIN | vless | G2 | True | 4 | 0 | 4 |
| PC-FOURIER8-PERM | PC-LIN | trojan | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8-PERM | PC-LIN | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN | trojan | G1 | True | 1 | 0 | 2 |
| PC-FOURIER8-PERM | PC-LIN | trojan | G1 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LIN | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LIN | trojan | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8-PERM | PC-LIN | vmess | G0 | True | 1 | 1 | 2 |
| PC-FOURIER8-PERM | PC-LIN | vmess | G0 | False | 0 | 1 | 3 |
| PC-FOURIER8-PERM | PC-LIN | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN | vmess | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LIN | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN | vmess | G2 | True | 3 | 0 | 3 |
| PC-FOURIER8-PERM | PC-LOCAL4 | shadowsocks | G0 | False | 0 | 2 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4 | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4 | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4 | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4 | shadowsocks | G2 | True | 2 | 0 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vless | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vless | G0 | True | 2 | 0 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vless | G1 | True | 0 | 2 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vless | G2 | False | 1 | 0 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vless | G2 | True | 4 | 0 | 4 |
| PC-FOURIER8-PERM | PC-LOCAL4 | trojan | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4 | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4 | trojan | G1 | True | 1 | 0 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4 | trojan | G1 | False | 1 | 1 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4 | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4 | trojan | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vmess | G0 | True | 1 | 1 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vmess | G0 | False | 0 | 1 | 3 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vmess | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4 | vmess | G2 | True | 3 | 0 | 3 |
| PC-FOURIER8-PERM | PC-FOURIER8 | shadowsocks | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8 | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8 | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8 | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8 | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vless | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vless | G0 | True | 2 | 0 | 2 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vless | G1 | True | 0 | 2 | 2 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vless | G2 | False | 1 | 0 | 2 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vless | G2 | True | 4 | 0 | 4 |
| PC-FOURIER8-PERM | PC-FOURIER8 | trojan | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8 | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8 | trojan | G1 | True | 1 | 0 | 2 |
| PC-FOURIER8-PERM | PC-FOURIER8 | trojan | G1 | False | 1 | 1 | 2 |
| PC-FOURIER8-PERM | PC-FOURIER8 | trojan | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8 | trojan | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vmess | G0 | True | 1 | 1 | 2 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vmess | G0 | False | 0 | 1 | 3 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8 | vmess | G2 | True | 3 | 0 | 3 |
| PC-FOURIER8-PERM | PC-LIN-PERM | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vless | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vless | G1 | True | 0 | 2 | 2 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vless | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vless | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | trojan | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | trojan | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | trojan | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | trojan | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vmess | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vmess | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LIN-PERM | vmess | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | shadowsocks | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vless | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vless | G1 | True | 0 | 1 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vless | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vless | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | trojan | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | trojan | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | trojan | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | trojan | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vmess | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vmess | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-PERM | vmess | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | shadowsocks | G0 | False | 0 | 1 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vless | G0 | False | 2 | 0 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vless | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vless | G1 | True | 0 | 1 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vless | G2 | False | 2 | 0 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vless | G2 | True | 3 | 0 | 3 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | trojan | G0 | False | 0 | 1 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | trojan | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | trojan | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | trojan | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vmess | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vmess | G0 | False | 1 | 2 | 4 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vmess | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-LOCAL4-GT | vmess | G2 | True | 4 | 1 | 5 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | shadowsocks | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | shadowsocks | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | shadowsocks | G1 | True | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | shadowsocks | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vless | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vless | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vless | G1 | True | 0 | 1 | 2 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vless | G2 | False | 2 | 0 | 2 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vless | G2 | True | 3 | 0 | 3 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | trojan | G0 | False | 0 | 1 | 2 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | trojan | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | trojan | G1 | False | 1 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | trojan | G2 | True | 0 | 1 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vmess | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vmess | G0 | False | 1 | 2 | 4 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vmess | G2 | False | 0 | 1 | 1 |
| PC-FOURIER8-PERM | PC-FOURIER8-GT | vmess | G2 | True | 4 | 1 | 5 |
| PC-FOURIER8-PERM | RR | shadowsocks | G0 | False | 0 | 2 | 6 |
| PC-FOURIER8-PERM | RR | shadowsocks | G0 | True | 1 | 1 | 2 |
| PC-FOURIER8-PERM | RR | shadowsocks | G1 | True | 0 | 8 | 9 |
| PC-FOURIER8-PERM | RR | shadowsocks | G1 | False | 0 | 2 | 3 |
| PC-FOURIER8-PERM | RR | shadowsocks | G2 | False | 2 | 0 | 2 |
| PC-FOURIER8-PERM | RR | shadowsocks | G2 | True | 8 | 6 | 14 |
| PC-FOURIER8-PERM | RR | vless | G0 | False | 0 | 2 | 3 |
| PC-FOURIER8-PERM | RR | vless | G0 | True | 1 | 8 | 10 |
| PC-FOURIER8-PERM | RR | vless | G1 | True | 2 | 12 | 15 |
| PC-FOURIER8-PERM | RR | vless | G1 | False | 3 | 3 | 6 |
| PC-FOURIER8-PERM | RR | vless | G2 | False | 4 | 4 | 10 |
| PC-FOURIER8-PERM | RR | vless | G2 | True | 2 | 2 | 4 |
| PC-FOURIER8-PERM | RR | trojan | G0 | False | 2 | 2 | 6 |
| PC-FOURIER8-PERM | RR | trojan | G0 | True | 0 | 9 | 9 |
| PC-FOURIER8-PERM | RR | trojan | G1 | True | 1 | 19 | 21 |
| PC-FOURIER8-PERM | RR | trojan | G1 | False | 4 | 0 | 5 |
| PC-FOURIER8-PERM | RR | trojan | G2 | False | 4 | 4 | 8 |
| PC-FOURIER8-PERM | RR | trojan | G2 | True | 1 | 5 | 7 |
| PC-FOURIER8-PERM | RR | vmess | G0 | True | 1 | 9 | 11 |
| PC-FOURIER8-PERM | RR | vmess | G0 | False | 3 | 4 | 12 |
| PC-FOURIER8-PERM | RR | vmess | G1 | False | 0 | 3 | 3 |
| PC-FOURIER8-PERM | RR | vmess | G1 | True | 2 | 12 | 15 |
| PC-FOURIER8-PERM | RR | vmess | G2 | False | 4 | 3 | 10 |
| PC-FOURIER8-PERM | RR | vmess | G2 | True | 5 | 11 | 16 |
| PC-FOURIER8-PERM | S | shadowsocks | G0 | False | 3 | 10 | 16 |
| PC-FOURIER8-PERM | S | shadowsocks | G0 | True | 6 | 1 | 7 |
| PC-FOURIER8-PERM | S | shadowsocks | G1 | True | 1 | 8 | 11 |
| PC-FOURIER8-PERM | S | shadowsocks | G1 | False | 4 | 4 | 8 |
| PC-FOURIER8-PERM | S | shadowsocks | G2 | False | 3 | 5 | 9 |
| PC-FOURIER8-PERM | S | shadowsocks | G2 | True | 8 | 7 | 17 |
| PC-FOURIER8-PERM | S | vless | G0 | False | 3 | 6 | 11 |
| PC-FOURIER8-PERM | S | vless | G0 | True | 2 | 10 | 14 |
| PC-FOURIER8-PERM | S | vless | G1 | True | 2 | 14 | 16 |
| PC-FOURIER8-PERM | S | vless | G1 | False | 3 | 2 | 6 |
| PC-FOURIER8-PERM | S | vless | G2 | False | 3 | 6 | 10 |
| PC-FOURIER8-PERM | S | vless | G2 | True | 2 | 2 | 4 |
| PC-FOURIER8-PERM | S | trojan | G0 | False | 1 | 8 | 10 |
| PC-FOURIER8-PERM | S | trojan | G0 | True | 1 | 9 | 10 |
| PC-FOURIER8-PERM | S | trojan | G1 | True | 0 | 19 | 21 |
| PC-FOURIER8-PERM | S | trojan | G1 | False | 3 | 1 | 4 |
| PC-FOURIER8-PERM | S | trojan | G2 | False | 3 | 5 | 9 |
| PC-FOURIER8-PERM | S | trojan | G2 | True | 1 | 4 | 7 |
| PC-FOURIER8-PERM | S | vmess | G0 | True | 1 | 9 | 11 |
| PC-FOURIER8-PERM | S | vmess | G0 | False | 4 | 10 | 18 |
| PC-FOURIER8-PERM | S | vmess | G1 | False | 0 | 4 | 4 |
| PC-FOURIER8-PERM | S | vmess | G1 | True | 2 | 12 | 15 |
| PC-FOURIER8-PERM | S | vmess | G2 | False | 1 | 8 | 11 |
| PC-FOURIER8-PERM | S | vmess | G2 | True | 4 | 10 | 14 |
| PC-FOURIER8-PERM | L-P | shadowsocks | G0 | False | 2 | 10 | 13 |
| PC-FOURIER8-PERM | L-P | shadowsocks | G0 | True | 5 | 1 | 6 |
| PC-FOURIER8-PERM | L-P | shadowsocks | G1 | True | 1 | 10 | 12 |
| PC-FOURIER8-PERM | L-P | shadowsocks | G1 | False | 2 | 4 | 6 |
| PC-FOURIER8-PERM | L-P | shadowsocks | G2 | False | 4 | 5 | 10 |
| PC-FOURIER8-PERM | L-P | shadowsocks | G2 | True | 3 | 9 | 13 |
| PC-FOURIER8-PERM | L-P | vless | G0 | False | 2 | 6 | 9 |
| PC-FOURIER8-PERM | L-P | vless | G0 | True | 1 | 9 | 12 |
| PC-FOURIER8-PERM | L-P | vless | G1 | True | 2 | 14 | 16 |
| PC-FOURIER8-PERM | L-P | vless | G1 | False | 4 | 2 | 8 |
| PC-FOURIER8-PERM | L-P | vless | G2 | False | 0 | 6 | 7 |
| PC-FOURIER8-PERM | L-P | vless | G2 | True | 3 | 3 | 6 |
| PC-FOURIER8-PERM | L-P | trojan | G0 | False | 1 | 7 | 9 |
| PC-FOURIER8-PERM | L-P | trojan | G0 | True | 1 | 8 | 10 |
| PC-FOURIER8-PERM | L-P | trojan | G1 | True | 0 | 19 | 21 |
| PC-FOURIER8-PERM | L-P | trojan | G1 | False | 2 | 1 | 3 |
| PC-FOURIER8-PERM | L-P | trojan | G2 | False | 2 | 3 | 6 |
| PC-FOURIER8-PERM | L-P | trojan | G2 | True | 1 | 5 | 7 |
| PC-FOURIER8-PERM | L-P | vmess | G0 | True | 1 | 8 | 10 |
| PC-FOURIER8-PERM | L-P | vmess | G0 | False | 3 | 12 | 18 |
| PC-FOURIER8-PERM | L-P | vmess | G1 | False | 1 | 3 | 5 |
| PC-FOURIER8-PERM | L-P | vmess | G1 | True | 1 | 13 | 14 |
| PC-FOURIER8-PERM | L-P | vmess | G2 | False | 1 | 9 | 11 |
| PC-FOURIER8-PERM | L-P | vmess | G2 | True | 4 | 11 | 16 |
| PC-LOCAL4-GT | PP | shadowsocks | G0 | False | 1 | 0 | 2 |
| PC-LOCAL4-GT | PP | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4-GT | PP | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PP | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PP | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4-GT | PP | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-LOCAL4-GT | PP | vless | G0 | False | 0 | 2 | 2 |
| PC-LOCAL4-GT | PP | vless | G0 | True | 3 | 0 | 3 |
| PC-LOCAL4-GT | PP | vless | G1 | True | 1 | 0 | 1 |
| PC-LOCAL4-GT | PP | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PP | vless | G2 | False | 1 | 3 | 4 |
| PC-LOCAL4-GT | PP | vless | G2 | True | 1 | 0 | 1 |
| PC-LOCAL4-GT | PP | trojan | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4-GT | PP | trojan | G0 | True | 1 | 0 | 1 |
| PC-LOCAL4-GT | PP | trojan | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PP | trojan | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PP | trojan | G2 | False | 1 | 0 | 2 |
| PC-LOCAL4-GT | PP | trojan | G2 | True | 2 | 1 | 4 |
| PC-LOCAL4-GT | PP | vmess | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4-GT | PP | vmess | G0 | False | 1 | 1 | 3 |
| PC-LOCAL4-GT | PP | vmess | G1 | False | 1 | 0 | 1 |
| PC-LOCAL4-GT | PP | vmess | G1 | True | 1 | 0 | 1 |
| PC-LOCAL4-GT | PP | vmess | G2 | False | 1 | 2 | 4 |
| PC-LOCAL4-GT | PP | vmess | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN | shadowsocks | G0 | False | 0 | 1 | 2 |
| PC-LOCAL4-GT | PC-LIN | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LIN | shadowsocks | G2 | True | 2 | 0 | 2 |
| PC-LOCAL4-GT | PC-LIN | vless | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-LIN | vless | G0 | True | 2 | 0 | 2 |
| PC-LOCAL4-GT | PC-LIN | vless | G1 | True | 0 | 1 | 2 |
| PC-LOCAL4-GT | PC-LIN | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN | vless | G2 | False | 0 | 1 | 2 |
| PC-LOCAL4-GT | PC-LIN | vless | G2 | True | 1 | 0 | 1 |
| PC-LOCAL4-GT | PC-LIN | trojan | G0 | False | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-LIN | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN | trojan | G1 | True | 1 | 0 | 3 |
| PC-LOCAL4-GT | PC-LIN | trojan | G1 | False | 1 | 0 | 1 |
| PC-LOCAL4-GT | PC-LIN | trojan | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LIN | vmess | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LIN | vmess | G0 | False | 1 | 1 | 3 |
| PC-LOCAL4-GT | PC-LIN | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN | vmess | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-LIN | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN | vmess | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4 | shadowsocks | G0 | False | 0 | 1 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4 | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4 | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4 | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4 | shadowsocks | G2 | True | 2 | 0 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4 | vless | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-LOCAL4 | vless | G0 | True | 2 | 0 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4 | vless | G1 | True | 0 | 1 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4 | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4 | vless | G2 | False | 0 | 1 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4 | vless | G2 | True | 1 | 0 | 1 |
| PC-LOCAL4-GT | PC-LOCAL4 | trojan | G0 | False | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-LOCAL4 | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4 | trojan | G1 | True | 1 | 0 | 3 |
| PC-LOCAL4-GT | PC-LOCAL4 | trojan | G1 | False | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4 | trojan | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4 | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4 | vmess | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4 | vmess | G0 | False | 1 | 1 | 3 |
| PC-LOCAL4-GT | PC-LOCAL4 | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4 | vmess | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-LOCAL4 | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4 | vmess | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8 | shadowsocks | G0 | False | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8 | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8 | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8 | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8 | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8 | vless | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8 | vless | G0 | True | 2 | 0 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8 | vless | G1 | True | 0 | 1 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8 | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8 | vless | G2 | False | 0 | 1 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8 | vless | G2 | True | 1 | 0 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8 | trojan | G0 | False | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8 | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8 | trojan | G1 | True | 1 | 0 | 3 |
| PC-LOCAL4-GT | PC-FOURIER8 | trojan | G1 | False | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8 | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8 | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8 | vmess | G0 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8 | vmess | G0 | False | 1 | 1 | 3 |
| PC-LOCAL4-GT | PC-FOURIER8 | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8 | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8 | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8 | vmess | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LIN-PERM | shadowsocks | G0 | False | 1 | 0 | 2 |
| PC-LOCAL4-GT | PC-LIN-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-LIN-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-LIN-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-LIN-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN-PERM | vless | G0 | False | 0 | 2 | 2 |
| PC-LOCAL4-GT | PC-LIN-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN-PERM | vless | G1 | True | 1 | 2 | 4 |
| PC-LOCAL4-GT | PC-LIN-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN-PERM | vless | G2 | False | 0 | 2 | 2 |
| PC-LOCAL4-GT | PC-LIN-PERM | vless | G2 | True | 0 | 3 | 3 |
| PC-LOCAL4-GT | PC-LIN-PERM | trojan | G0 | False | 1 | 0 | 2 |
| PC-LOCAL4-GT | PC-LIN-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN-PERM | trojan | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-LIN-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-LIN-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LIN-PERM | vmess | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN-PERM | vmess | G0 | False | 2 | 1 | 4 |
| PC-LOCAL4-GT | PC-LIN-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LIN-PERM | vmess | G2 | True | 1 | 4 | 5 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | shadowsocks | G0 | False | 1 | 0 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vless | G0 | False | 0 | 2 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vless | G1 | True | 1 | 1 | 3 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vless | G2 | False | 0 | 2 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vless | G2 | True | 0 | 3 | 3 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | trojan | G0 | False | 1 | 0 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | trojan | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vmess | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vmess | G0 | False | 2 | 1 | 4 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-LOCAL4-PERM | vmess | G2 | True | 1 | 4 | 5 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | shadowsocks | G0 | False | 1 | 0 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vless | G0 | False | 0 | 2 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vless | G1 | True | 1 | 0 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vless | G2 | False | 0 | 2 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vless | G2 | True | 0 | 3 | 3 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | trojan | G0 | False | 1 | 0 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | trojan | G1 | True | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | trojan | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | trojan | G2 | True | 1 | 1 | 2 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vmess | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vmess | G0 | False | 2 | 1 | 4 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vmess | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-PERM | vmess | G2 | True | 1 | 4 | 5 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | shadowsocks | G0 | False | 1 | 0 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vless | G0 | False | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vless | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vless | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vless | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vless | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | trojan | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | trojan | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | trojan | G1 | False | 1 | 0 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | trojan | G2 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | trojan | G2 | True | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vmess | G0 | True | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vmess | G0 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vmess | G1 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vmess | G2 | False | 0 | 1 | 1 |
| PC-LOCAL4-GT | PC-FOURIER8-GT | vmess | G2 | True | 0 | 0 | 0 |
| PC-LOCAL4-GT | RR | shadowsocks | G0 | False | 1 | 2 | 5 |
| PC-LOCAL4-GT | RR | shadowsocks | G0 | True | 1 | 2 | 3 |
| PC-LOCAL4-GT | RR | shadowsocks | G1 | True | 0 | 9 | 10 |
| PC-LOCAL4-GT | RR | shadowsocks | G1 | False | 0 | 2 | 3 |
| PC-LOCAL4-GT | RR | shadowsocks | G2 | False | 2 | 1 | 3 |
| PC-LOCAL4-GT | RR | shadowsocks | G2 | True | 8 | 6 | 14 |
| PC-LOCAL4-GT | RR | vless | G0 | False | 0 | 4 | 5 |
| PC-LOCAL4-GT | RR | vless | G0 | True | 1 | 8 | 10 |
| PC-LOCAL4-GT | RR | vless | G1 | True | 3 | 12 | 17 |
| PC-LOCAL4-GT | RR | vless | G1 | False | 3 | 3 | 6 |
| PC-LOCAL4-GT | RR | vless | G2 | False | 3 | 5 | 11 |
| PC-LOCAL4-GT | RR | vless | G2 | True | 2 | 5 | 7 |
| PC-LOCAL4-GT | RR | trojan | G0 | False | 2 | 1 | 4 |
| PC-LOCAL4-GT | RR | trojan | G0 | True | 0 | 9 | 9 |
| PC-LOCAL4-GT | RR | trojan | G1 | True | 1 | 19 | 21 |
| PC-LOCAL4-GT | RR | trojan | G1 | False | 4 | 0 | 5 |
| PC-LOCAL4-GT | RR | trojan | G2 | False | 4 | 4 | 9 |
| PC-LOCAL4-GT | RR | trojan | G2 | True | 1 | 5 | 7 |
| PC-LOCAL4-GT | RR | vmess | G0 | True | 1 | 9 | 11 |
| PC-LOCAL4-GT | RR | vmess | G0 | False | 3 | 3 | 11 |
| PC-LOCAL4-GT | RR | vmess | G1 | False | 0 | 3 | 3 |
| PC-LOCAL4-GT | RR | vmess | G1 | True | 2 | 12 | 15 |
| PC-LOCAL4-GT | RR | vmess | G2 | False | 4 | 3 | 10 |
| PC-LOCAL4-GT | RR | vmess | G2 | True | 6 | 15 | 21 |
| PC-LOCAL4-GT | S | shadowsocks | G0 | False | 3 | 9 | 15 |
| PC-LOCAL4-GT | S | shadowsocks | G0 | True | 6 | 2 | 8 |
| PC-LOCAL4-GT | S | shadowsocks | G1 | True | 0 | 8 | 10 |
| PC-LOCAL4-GT | S | shadowsocks | G1 | False | 4 | 4 | 8 |
| PC-LOCAL4-GT | S | shadowsocks | G2 | False | 3 | 6 | 10 |
| PC-LOCAL4-GT | S | shadowsocks | G2 | True | 8 | 7 | 17 |
| PC-LOCAL4-GT | S | vless | G0 | False | 3 | 8 | 13 |
| PC-LOCAL4-GT | S | vless | G0 | True | 2 | 10 | 14 |
| PC-LOCAL4-GT | S | vless | G1 | True | 3 | 14 | 18 |
| PC-LOCAL4-GT | S | vless | G1 | False | 3 | 2 | 6 |
| PC-LOCAL4-GT | S | vless | G2 | False | 3 | 8 | 12 |
| PC-LOCAL4-GT | S | vless | G2 | True | 2 | 5 | 7 |
| PC-LOCAL4-GT | S | trojan | G0 | False | 1 | 7 | 9 |
| PC-LOCAL4-GT | S | trojan | G0 | True | 1 | 9 | 10 |
| PC-LOCAL4-GT | S | trojan | G1 | True | 0 | 19 | 21 |
| PC-LOCAL4-GT | S | trojan | G1 | False | 3 | 1 | 4 |
| PC-LOCAL4-GT | S | trojan | G2 | False | 3 | 5 | 9 |
| PC-LOCAL4-GT | S | trojan | G2 | True | 2 | 5 | 8 |
| PC-LOCAL4-GT | S | vmess | G0 | True | 1 | 9 | 11 |
| PC-LOCAL4-GT | S | vmess | G0 | False | 4 | 9 | 17 |
| PC-LOCAL4-GT | S | vmess | G1 | False | 0 | 4 | 4 |
| PC-LOCAL4-GT | S | vmess | G1 | True | 2 | 12 | 15 |
| PC-LOCAL4-GT | S | vmess | G2 | False | 1 | 8 | 11 |
| PC-LOCAL4-GT | S | vmess | G2 | True | 5 | 14 | 19 |
| PC-LOCAL4-GT | L-P | shadowsocks | G0 | False | 2 | 9 | 12 |
| PC-LOCAL4-GT | L-P | shadowsocks | G0 | True | 5 | 2 | 7 |
| PC-LOCAL4-GT | L-P | shadowsocks | G1 | True | 0 | 10 | 11 |
| PC-LOCAL4-GT | L-P | shadowsocks | G1 | False | 2 | 4 | 6 |
| PC-LOCAL4-GT | L-P | shadowsocks | G2 | False | 4 | 6 | 11 |
| PC-LOCAL4-GT | L-P | shadowsocks | G2 | True | 3 | 9 | 13 |
| PC-LOCAL4-GT | L-P | vless | G0 | False | 2 | 8 | 11 |
| PC-LOCAL4-GT | L-P | vless | G0 | True | 1 | 9 | 12 |
| PC-LOCAL4-GT | L-P | vless | G1 | True | 3 | 14 | 18 |
| PC-LOCAL4-GT | L-P | vless | G1 | False | 4 | 2 | 8 |
| PC-LOCAL4-GT | L-P | vless | G2 | False | 0 | 8 | 9 |
| PC-LOCAL4-GT | L-P | vless | G2 | True | 3 | 6 | 9 |
| PC-LOCAL4-GT | L-P | trojan | G0 | False | 1 | 6 | 8 |
| PC-LOCAL4-GT | L-P | trojan | G0 | True | 1 | 8 | 10 |
| PC-LOCAL4-GT | L-P | trojan | G1 | True | 0 | 19 | 21 |
| PC-LOCAL4-GT | L-P | trojan | G1 | False | 2 | 1 | 3 |
| PC-LOCAL4-GT | L-P | trojan | G2 | False | 2 | 3 | 6 |
| PC-LOCAL4-GT | L-P | trojan | G2 | True | 2 | 6 | 8 |
| PC-LOCAL4-GT | L-P | vmess | G0 | True | 1 | 8 | 10 |
| PC-LOCAL4-GT | L-P | vmess | G0 | False | 3 | 11 | 17 |
| PC-LOCAL4-GT | L-P | vmess | G1 | False | 1 | 3 | 5 |
| PC-LOCAL4-GT | L-P | vmess | G1 | True | 1 | 13 | 14 |
| PC-LOCAL4-GT | L-P | vmess | G2 | False | 1 | 9 | 11 |
| PC-LOCAL4-GT | L-P | vmess | G2 | True | 5 | 15 | 20 |
| PC-FOURIER8-GT | PP | shadowsocks | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PP | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8-GT | PP | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PP | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PP | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PP | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PP | vless | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PP | vless | G0 | True | 3 | 0 | 3 |
| PC-FOURIER8-GT | PP | vless | G1 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PP | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PP | vless | G2 | False | 1 | 3 | 4 |
| PC-FOURIER8-GT | PP | vless | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PP | trojan | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PP | trojan | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PP | trojan | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PP | trojan | G1 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PP | trojan | G2 | False | 1 | 0 | 2 |
| PC-FOURIER8-GT | PP | trojan | G2 | True | 2 | 0 | 3 |
| PC-FOURIER8-GT | PP | vmess | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PP | vmess | G0 | False | 1 | 1 | 3 |
| PC-FOURIER8-GT | PP | vmess | G1 | False | 1 | 0 | 1 |
| PC-FOURIER8-GT | PP | vmess | G1 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PP | vmess | G2 | False | 1 | 1 | 3 |
| PC-FOURIER8-GT | PP | vmess | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN | shadowsocks | G0 | False | 0 | 2 | 3 |
| PC-FOURIER8-GT | PC-LIN | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-FOURIER8-GT | PC-LIN | shadowsocks | G2 | True | 2 | 0 | 2 |
| PC-FOURIER8-GT | PC-LIN | vless | G0 | False | 1 | 1 | 2 |
| PC-FOURIER8-GT | PC-LIN | vless | G0 | True | 2 | 0 | 2 |
| PC-FOURIER8-GT | PC-LIN | vless | G1 | True | 0 | 1 | 2 |
| PC-FOURIER8-GT | PC-LIN | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN | vless | G2 | False | 0 | 1 | 2 |
| PC-FOURIER8-GT | PC-LIN | vless | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN | trojan | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN | trojan | G1 | True | 1 | 0 | 3 |
| PC-FOURIER8-GT | PC-LIN | trojan | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN | trojan | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN | trojan | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN | vmess | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN | vmess | G0 | False | 1 | 1 | 3 |
| PC-FOURIER8-GT | PC-LIN | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN | vmess | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN | vmess | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN | vmess | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8-GT | PC-LOCAL4 | shadowsocks | G0 | False | 0 | 2 | 3 |
| PC-FOURIER8-GT | PC-LOCAL4 | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4 | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4 | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-FOURIER8-GT | PC-LOCAL4 | shadowsocks | G2 | True | 2 | 0 | 2 |
| PC-FOURIER8-GT | PC-LOCAL4 | vless | G0 | False | 1 | 1 | 2 |
| PC-FOURIER8-GT | PC-LOCAL4 | vless | G0 | True | 2 | 0 | 2 |
| PC-FOURIER8-GT | PC-LOCAL4 | vless | G1 | True | 0 | 1 | 2 |
| PC-FOURIER8-GT | PC-LOCAL4 | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4 | vless | G2 | False | 0 | 1 | 2 |
| PC-FOURIER8-GT | PC-LOCAL4 | vless | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4 | trojan | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4 | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4 | trojan | G1 | True | 1 | 0 | 3 |
| PC-FOURIER8-GT | PC-LOCAL4 | trojan | G1 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4 | trojan | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4 | trojan | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4 | vmess | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4 | vmess | G0 | False | 1 | 1 | 3 |
| PC-FOURIER8-GT | PC-LOCAL4 | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4 | vmess | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4 | vmess | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4 | vmess | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8-GT | PC-FOURIER8 | shadowsocks | G0 | False | 0 | 1 | 2 |
| PC-FOURIER8-GT | PC-FOURIER8 | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8 | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8 | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8 | shadowsocks | G2 | False | 1 | 1 | 2 |
| PC-FOURIER8-GT | PC-FOURIER8 | shadowsocks | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8 | vless | G0 | False | 1 | 1 | 2 |
| PC-FOURIER8-GT | PC-FOURIER8 | vless | G0 | True | 2 | 0 | 2 |
| PC-FOURIER8-GT | PC-FOURIER8 | vless | G1 | True | 0 | 1 | 2 |
| PC-FOURIER8-GT | PC-FOURIER8 | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8 | vless | G2 | False | 0 | 1 | 2 |
| PC-FOURIER8-GT | PC-FOURIER8 | vless | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8 | trojan | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8 | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8 | trojan | G1 | True | 1 | 0 | 3 |
| PC-FOURIER8-GT | PC-FOURIER8 | trojan | G1 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8 | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8 | trojan | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8 | vmess | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8 | vmess | G0 | False | 1 | 1 | 3 |
| PC-FOURIER8-GT | PC-FOURIER8 | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8 | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8 | vmess | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8 | vmess | G2 | True | 1 | 1 | 2 |
| PC-FOURIER8-GT | PC-LIN-PERM | shadowsocks | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN-PERM | vless | G1 | True | 1 | 2 | 4 |
| PC-FOURIER8-GT | PC-LIN-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN-PERM | vless | G2 | False | 0 | 2 | 2 |
| PC-FOURIER8-GT | PC-LIN-PERM | vless | G2 | True | 0 | 3 | 3 |
| PC-FOURIER8-GT | PC-LIN-PERM | trojan | G0 | False | 1 | 0 | 2 |
| PC-FOURIER8-GT | PC-LIN-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN-PERM | trojan | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | trojan | G1 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | trojan | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | vmess | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | vmess | G0 | False | 2 | 1 | 4 |
| PC-FOURIER8-GT | PC-LIN-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LIN-PERM | vmess | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LIN-PERM | vmess | G2 | True | 1 | 4 | 5 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | shadowsocks | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vless | G1 | True | 1 | 1 | 3 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vless | G2 | False | 0 | 2 | 2 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vless | G2 | True | 0 | 3 | 3 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | trojan | G0 | False | 1 | 0 | 2 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | trojan | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | trojan | G1 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | trojan | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vmess | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vmess | G0 | False | 2 | 1 | 4 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vmess | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-PERM | vmess | G2 | True | 1 | 4 | 5 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | shadowsocks | G0 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | shadowsocks | G0 | True | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | shadowsocks | G1 | True | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | shadowsocks | G2 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vless | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vless | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vless | G1 | True | 1 | 0 | 2 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vless | G2 | False | 0 | 2 | 2 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vless | G2 | True | 0 | 3 | 3 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | trojan | G0 | False | 1 | 0 | 2 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | trojan | G1 | True | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | trojan | G1 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | trojan | G2 | False | 0 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | trojan | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vmess | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vmess | G0 | False | 2 | 1 | 4 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vmess | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-FOURIER8-PERM | vmess | G2 | True | 1 | 4 | 5 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | shadowsocks | G0 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | shadowsocks | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | shadowsocks | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | shadowsocks | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | shadowsocks | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | shadowsocks | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vless | G0 | False | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vless | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vless | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vless | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vless | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vless | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | trojan | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | trojan | G0 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | trojan | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | trojan | G1 | False | 0 | 1 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | trojan | G2 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | trojan | G2 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vmess | G0 | True | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vmess | G0 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vmess | G1 | False | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vmess | G1 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vmess | G2 | False | 1 | 0 | 1 |
| PC-FOURIER8-GT | PC-LOCAL4-GT | vmess | G2 | True | 0 | 0 | 0 |
| PC-FOURIER8-GT | RR | shadowsocks | G0 | False | 0 | 2 | 5 |
| PC-FOURIER8-GT | RR | shadowsocks | G0 | True | 1 | 2 | 3 |
| PC-FOURIER8-GT | RR | shadowsocks | G1 | True | 0 | 9 | 10 |
| PC-FOURIER8-GT | RR | shadowsocks | G1 | False | 0 | 2 | 3 |
| PC-FOURIER8-GT | RR | shadowsocks | G2 | False | 2 | 1 | 3 |
| PC-FOURIER8-GT | RR | shadowsocks | G2 | True | 8 | 6 | 14 |
| PC-FOURIER8-GT | RR | vless | G0 | False | 0 | 3 | 4 |
| PC-FOURIER8-GT | RR | vless | G0 | True | 1 | 8 | 10 |
| PC-FOURIER8-GT | RR | vless | G1 | True | 3 | 12 | 17 |
| PC-FOURIER8-GT | RR | vless | G1 | False | 3 | 3 | 6 |
| PC-FOURIER8-GT | RR | vless | G2 | False | 3 | 5 | 11 |
| PC-FOURIER8-GT | RR | vless | G2 | True | 2 | 5 | 7 |
| PC-FOURIER8-GT | RR | trojan | G0 | False | 2 | 1 | 4 |
| PC-FOURIER8-GT | RR | trojan | G0 | True | 0 | 9 | 9 |
| PC-FOURIER8-GT | RR | trojan | G1 | True | 1 | 19 | 21 |
| PC-FOURIER8-GT | RR | trojan | G1 | False | 3 | 0 | 5 |
| PC-FOURIER8-GT | RR | trojan | G2 | False | 4 | 4 | 9 |
| PC-FOURIER8-GT | RR | trojan | G2 | True | 1 | 4 | 6 |
| PC-FOURIER8-GT | RR | vmess | G0 | True | 2 | 9 | 11 |
| PC-FOURIER8-GT | RR | vmess | G0 | False | 3 | 3 | 11 |
| PC-FOURIER8-GT | RR | vmess | G1 | False | 0 | 3 | 3 |
| PC-FOURIER8-GT | RR | vmess | G1 | True | 2 | 12 | 15 |
| PC-FOURIER8-GT | RR | vmess | G2 | False | 5 | 3 | 10 |
| PC-FOURIER8-GT | RR | vmess | G2 | True | 6 | 15 | 21 |
| PC-FOURIER8-GT | S | shadowsocks | G0 | False | 3 | 10 | 16 |
| PC-FOURIER8-GT | S | shadowsocks | G0 | True | 6 | 2 | 8 |
| PC-FOURIER8-GT | S | shadowsocks | G1 | True | 0 | 8 | 10 |
| PC-FOURIER8-GT | S | shadowsocks | G1 | False | 4 | 4 | 8 |
| PC-FOURIER8-GT | S | shadowsocks | G2 | False | 3 | 6 | 10 |
| PC-FOURIER8-GT | S | shadowsocks | G2 | True | 8 | 7 | 17 |
| PC-FOURIER8-GT | S | vless | G0 | False | 3 | 7 | 12 |
| PC-FOURIER8-GT | S | vless | G0 | True | 2 | 10 | 14 |
| PC-FOURIER8-GT | S | vless | G1 | True | 3 | 14 | 18 |
| PC-FOURIER8-GT | S | vless | G1 | False | 3 | 2 | 6 |
| PC-FOURIER8-GT | S | vless | G2 | False | 3 | 8 | 12 |
| PC-FOURIER8-GT | S | vless | G2 | True | 2 | 5 | 7 |
| PC-FOURIER8-GT | S | trojan | G0 | False | 1 | 7 | 9 |
| PC-FOURIER8-GT | S | trojan | G0 | True | 1 | 9 | 10 |
| PC-FOURIER8-GT | S | trojan | G1 | True | 0 | 19 | 21 |
| PC-FOURIER8-GT | S | trojan | G1 | False | 2 | 1 | 4 |
| PC-FOURIER8-GT | S | trojan | G2 | False | 3 | 5 | 9 |
| PC-FOURIER8-GT | S | trojan | G2 | True | 2 | 4 | 7 |
| PC-FOURIER8-GT | S | vmess | G0 | True | 2 | 9 | 11 |
| PC-FOURIER8-GT | S | vmess | G0 | False | 4 | 9 | 17 |
| PC-FOURIER8-GT | S | vmess | G1 | False | 0 | 4 | 4 |
| PC-FOURIER8-GT | S | vmess | G1 | True | 2 | 12 | 15 |
| PC-FOURIER8-GT | S | vmess | G2 | False | 2 | 8 | 11 |
| PC-FOURIER8-GT | S | vmess | G2 | True | 5 | 14 | 19 |
| PC-FOURIER8-GT | L-P | shadowsocks | G0 | False | 2 | 10 | 13 |
| PC-FOURIER8-GT | L-P | shadowsocks | G0 | True | 5 | 2 | 7 |
| PC-FOURIER8-GT | L-P | shadowsocks | G1 | True | 0 | 10 | 11 |
| PC-FOURIER8-GT | L-P | shadowsocks | G1 | False | 2 | 4 | 6 |
| PC-FOURIER8-GT | L-P | shadowsocks | G2 | False | 4 | 6 | 11 |
| PC-FOURIER8-GT | L-P | shadowsocks | G2 | True | 3 | 9 | 13 |
| PC-FOURIER8-GT | L-P | vless | G0 | False | 2 | 7 | 10 |
| PC-FOURIER8-GT | L-P | vless | G0 | True | 1 | 9 | 12 |
| PC-FOURIER8-GT | L-P | vless | G1 | True | 3 | 14 | 18 |
| PC-FOURIER8-GT | L-P | vless | G1 | False | 4 | 2 | 8 |
| PC-FOURIER8-GT | L-P | vless | G2 | False | 0 | 8 | 9 |
| PC-FOURIER8-GT | L-P | vless | G2 | True | 3 | 6 | 9 |
| PC-FOURIER8-GT | L-P | trojan | G0 | False | 1 | 6 | 8 |
| PC-FOURIER8-GT | L-P | trojan | G0 | True | 1 | 8 | 10 |
| PC-FOURIER8-GT | L-P | trojan | G1 | True | 0 | 19 | 21 |
| PC-FOURIER8-GT | L-P | trojan | G1 | False | 2 | 2 | 4 |
| PC-FOURIER8-GT | L-P | trojan | G2 | False | 2 | 3 | 6 |
| PC-FOURIER8-GT | L-P | trojan | G2 | True | 2 | 5 | 7 |
| PC-FOURIER8-GT | L-P | vmess | G0 | True | 2 | 8 | 11 |
| PC-FOURIER8-GT | L-P | vmess | G0 | False | 3 | 11 | 17 |
| PC-FOURIER8-GT | L-P | vmess | G1 | False | 1 | 3 | 5 |
| PC-FOURIER8-GT | L-P | vmess | G1 | True | 1 | 13 | 14 |
| PC-FOURIER8-GT | L-P | vmess | G2 | False | 1 | 8 | 10 |
| PC-FOURIER8-GT | L-P | vmess | G2 | True | 5 | 15 | 20 |
| RR | PP | shadowsocks | G0 | False | 2 | 0 | 6 |
| RR | PP | shadowsocks | G0 | True | 1 | 1 | 2 |
| RR | PP | shadowsocks | G1 | True | 9 | 0 | 10 |
| RR | PP | shadowsocks | G1 | False | 2 | 0 | 3 |
| RR | PP | shadowsocks | G2 | False | 0 | 2 | 2 |
| RR | PP | shadowsocks | G2 | True | 7 | 8 | 15 |
| RR | PP | vless | G0 | False | 2 | 0 | 3 |
| RR | PP | vless | G0 | True | 11 | 1 | 13 |
| RR | PP | vless | G1 | True | 12 | 2 | 17 |
| RR | PP | vless | G1 | False | 3 | 3 | 6 |
| RR | PP | vless | G2 | False | 4 | 4 | 10 |
| RR | PP | vless | G2 | True | 6 | 2 | 8 |
| RR | PP | trojan | G0 | False | 1 | 3 | 5 |
| RR | PP | trojan | G0 | True | 10 | 0 | 10 |
| RR | PP | trojan | G1 | True | 19 | 1 | 21 |
| RR | PP | trojan | G1 | False | 0 | 4 | 5 |
| RR | PP | trojan | G2 | False | 5 | 4 | 9 |
| RR | PP | trojan | G2 | True | 6 | 1 | 7 |
| RR | PP | vmess | G0 | True | 9 | 2 | 11 |
| RR | PP | vmess | G0 | False | 3 | 3 | 10 |
| RR | PP | vmess | G1 | False | 4 | 0 | 4 |
| RR | PP | vmess | G1 | True | 12 | 1 | 14 |
| RR | PP | vmess | G2 | False | 3 | 5 | 11 |
| RR | PP | vmess | G2 | True | 15 | 6 | 21 |
| RR | PC-LIN | shadowsocks | G0 | False | 2 | 2 | 7 |
| RR | PC-LIN | shadowsocks | G0 | True | 2 | 1 | 3 |
| RR | PC-LIN | shadowsocks | G1 | True | 9 | 0 | 10 |
| RR | PC-LIN | shadowsocks | G1 | False | 2 | 0 | 3 |
| RR | PC-LIN | shadowsocks | G2 | False | 0 | 1 | 1 |
| RR | PC-LIN | shadowsocks | G2 | True | 6 | 6 | 12 |
| RR | PC-LIN | vless | G0 | False | 3 | 0 | 4 |
| RR | PC-LIN | vless | G0 | True | 10 | 1 | 12 |
| RR | PC-LIN | vless | G1 | True | 12 | 4 | 17 |
| RR | PC-LIN | vless | G1 | False | 3 | 3 | 6 |
| RR | PC-LIN | vless | G2 | False | 4 | 3 | 10 |
| RR | PC-LIN | vless | G2 | True | 5 | 1 | 6 |
| RR | PC-LIN | trojan | G0 | False | 1 | 2 | 5 |
| RR | PC-LIN | trojan | G0 | True | 9 | 0 | 9 |
| RR | PC-LIN | trojan | G1 | True | 20 | 1 | 22 |
| RR | PC-LIN | trojan | G1 | False | 0 | 3 | 5 |
| RR | PC-LIN | trojan | G2 | False | 4 | 4 | 9 |
| RR | PC-LIN | trojan | G2 | True | 5 | 1 | 7 |
| RR | PC-LIN | vmess | G0 | True | 9 | 1 | 11 |
| RR | PC-LIN | vmess | G0 | False | 3 | 3 | 10 |
| RR | PC-LIN | vmess | G1 | False | 3 | 0 | 3 |
| RR | PC-LIN | vmess | G1 | True | 12 | 2 | 16 |
| RR | PC-LIN | vmess | G2 | False | 3 | 4 | 10 |
| RR | PC-LIN | vmess | G2 | True | 14 | 5 | 19 |
| RR | PC-LOCAL4 | shadowsocks | G0 | False | 2 | 2 | 7 |
| RR | PC-LOCAL4 | shadowsocks | G0 | True | 2 | 1 | 3 |
| RR | PC-LOCAL4 | shadowsocks | G1 | True | 9 | 0 | 10 |
| RR | PC-LOCAL4 | shadowsocks | G1 | False | 2 | 0 | 3 |
| RR | PC-LOCAL4 | shadowsocks | G2 | False | 0 | 1 | 1 |
| RR | PC-LOCAL4 | shadowsocks | G2 | True | 6 | 6 | 12 |
| RR | PC-LOCAL4 | vless | G0 | False | 3 | 0 | 4 |
| RR | PC-LOCAL4 | vless | G0 | True | 10 | 1 | 12 |
| RR | PC-LOCAL4 | vless | G1 | True | 12 | 4 | 17 |
| RR | PC-LOCAL4 | vless | G1 | False | 3 | 3 | 6 |
| RR | PC-LOCAL4 | vless | G2 | False | 4 | 3 | 10 |
| RR | PC-LOCAL4 | vless | G2 | True | 5 | 1 | 6 |
| RR | PC-LOCAL4 | trojan | G0 | False | 1 | 2 | 5 |
| RR | PC-LOCAL4 | trojan | G0 | True | 9 | 0 | 9 |
| RR | PC-LOCAL4 | trojan | G1 | True | 20 | 1 | 22 |
| RR | PC-LOCAL4 | trojan | G1 | False | 0 | 4 | 6 |
| RR | PC-LOCAL4 | trojan | G2 | False | 4 | 4 | 9 |
| RR | PC-LOCAL4 | trojan | G2 | True | 5 | 1 | 7 |
| RR | PC-LOCAL4 | vmess | G0 | True | 9 | 1 | 11 |
| RR | PC-LOCAL4 | vmess | G0 | False | 3 | 3 | 10 |
| RR | PC-LOCAL4 | vmess | G1 | False | 3 | 0 | 3 |
| RR | PC-LOCAL4 | vmess | G1 | True | 12 | 2 | 16 |
| RR | PC-LOCAL4 | vmess | G2 | False | 3 | 4 | 10 |
| RR | PC-LOCAL4 | vmess | G2 | True | 14 | 5 | 19 |
| RR | PC-FOURIER8 | shadowsocks | G0 | False | 2 | 1 | 6 |
| RR | PC-FOURIER8 | shadowsocks | G0 | True | 2 | 1 | 3 |
| RR | PC-FOURIER8 | shadowsocks | G1 | True | 9 | 0 | 10 |
| RR | PC-FOURIER8 | shadowsocks | G1 | False | 2 | 0 | 3 |
| RR | PC-FOURIER8 | shadowsocks | G2 | False | 0 | 1 | 1 |
| RR | PC-FOURIER8 | shadowsocks | G2 | True | 6 | 7 | 13 |
| RR | PC-FOURIER8 | vless | G0 | False | 3 | 0 | 4 |
| RR | PC-FOURIER8 | vless | G0 | True | 10 | 1 | 12 |
| RR | PC-FOURIER8 | vless | G1 | True | 12 | 4 | 17 |
| RR | PC-FOURIER8 | vless | G1 | False | 3 | 3 | 6 |
| RR | PC-FOURIER8 | vless | G2 | False | 4 | 3 | 10 |
| RR | PC-FOURIER8 | vless | G2 | True | 5 | 1 | 6 |
| RR | PC-FOURIER8 | trojan | G0 | False | 1 | 2 | 5 |
| RR | PC-FOURIER8 | trojan | G0 | True | 9 | 0 | 9 |
| RR | PC-FOURIER8 | trojan | G1 | True | 20 | 1 | 22 |
| RR | PC-FOURIER8 | trojan | G1 | False | 0 | 4 | 6 |
| RR | PC-FOURIER8 | trojan | G2 | False | 4 | 4 | 8 |
| RR | PC-FOURIER8 | trojan | G2 | True | 5 | 1 | 7 |
| RR | PC-FOURIER8 | vmess | G0 | True | 9 | 1 | 11 |
| RR | PC-FOURIER8 | vmess | G0 | False | 3 | 3 | 10 |
| RR | PC-FOURIER8 | vmess | G1 | False | 3 | 0 | 3 |
| RR | PC-FOURIER8 | vmess | G1 | True | 12 | 2 | 15 |
| RR | PC-FOURIER8 | vmess | G2 | False | 3 | 4 | 10 |
| RR | PC-FOURIER8 | vmess | G2 | True | 14 | 5 | 19 |
| RR | PC-LIN-PERM | shadowsocks | G0 | False | 2 | 0 | 6 |
| RR | PC-LIN-PERM | shadowsocks | G0 | True | 1 | 1 | 2 |
| RR | PC-LIN-PERM | shadowsocks | G1 | True | 8 | 0 | 9 |
| RR | PC-LIN-PERM | shadowsocks | G1 | False | 2 | 0 | 3 |
| RR | PC-LIN-PERM | shadowsocks | G2 | False | 0 | 2 | 2 |
| RR | PC-LIN-PERM | shadowsocks | G2 | True | 6 | 8 | 14 |
| RR | PC-LIN-PERM | vless | G0 | False | 2 | 0 | 3 |
| RR | PC-LIN-PERM | vless | G0 | True | 8 | 1 | 10 |
| RR | PC-LIN-PERM | vless | G1 | True | 11 | 3 | 15 |
| RR | PC-LIN-PERM | vless | G1 | False | 3 | 3 | 6 |
| RR | PC-LIN-PERM | vless | G2 | False | 4 | 4 | 10 |
| RR | PC-LIN-PERM | vless | G2 | True | 2 | 2 | 4 |
| RR | PC-LIN-PERM | trojan | G0 | False | 2 | 2 | 6 |
| RR | PC-LIN-PERM | trojan | G0 | True | 9 | 0 | 9 |
| RR | PC-LIN-PERM | trojan | G1 | True | 19 | 1 | 21 |
| RR | PC-LIN-PERM | trojan | G1 | False | 0 | 4 | 5 |
| RR | PC-LIN-PERM | trojan | G2 | False | 4 | 4 | 8 |
| RR | PC-LIN-PERM | trojan | G2 | True | 5 | 1 | 7 |
| RR | PC-LIN-PERM | vmess | G0 | True | 9 | 1 | 11 |
| RR | PC-LIN-PERM | vmess | G0 | False | 4 | 3 | 12 |
| RR | PC-LIN-PERM | vmess | G1 | False | 3 | 0 | 3 |
| RR | PC-LIN-PERM | vmess | G1 | True | 12 | 2 | 15 |
| RR | PC-LIN-PERM | vmess | G2 | False | 3 | 4 | 10 |
| RR | PC-LIN-PERM | vmess | G2 | True | 11 | 5 | 16 |
| RR | PC-LOCAL4-PERM | shadowsocks | G0 | False | 2 | 0 | 6 |
| RR | PC-LOCAL4-PERM | shadowsocks | G0 | True | 1 | 1 | 2 |
| RR | PC-LOCAL4-PERM | shadowsocks | G1 | True | 8 | 0 | 9 |
| RR | PC-LOCAL4-PERM | shadowsocks | G1 | False | 2 | 0 | 3 |
| RR | PC-LOCAL4-PERM | shadowsocks | G2 | False | 0 | 2 | 2 |
| RR | PC-LOCAL4-PERM | shadowsocks | G2 | True | 6 | 8 | 14 |
| RR | PC-LOCAL4-PERM | vless | G0 | False | 2 | 0 | 3 |
| RR | PC-LOCAL4-PERM | vless | G0 | True | 8 | 1 | 10 |
| RR | PC-LOCAL4-PERM | vless | G1 | True | 11 | 2 | 14 |
| RR | PC-LOCAL4-PERM | vless | G1 | False | 3 | 3 | 6 |
| RR | PC-LOCAL4-PERM | vless | G2 | False | 4 | 4 | 10 |
| RR | PC-LOCAL4-PERM | vless | G2 | True | 2 | 2 | 4 |
| RR | PC-LOCAL4-PERM | trojan | G0 | False | 2 | 2 | 6 |
| RR | PC-LOCAL4-PERM | trojan | G0 | True | 9 | 0 | 9 |
| RR | PC-LOCAL4-PERM | trojan | G1 | True | 19 | 1 | 21 |
| RR | PC-LOCAL4-PERM | trojan | G1 | False | 0 | 4 | 5 |
| RR | PC-LOCAL4-PERM | trojan | G2 | False | 4 | 4 | 8 |
| RR | PC-LOCAL4-PERM | trojan | G2 | True | 5 | 1 | 7 |
| RR | PC-LOCAL4-PERM | vmess | G0 | True | 9 | 1 | 11 |
| RR | PC-LOCAL4-PERM | vmess | G0 | False | 4 | 3 | 12 |
| RR | PC-LOCAL4-PERM | vmess | G1 | False | 3 | 0 | 3 |
| RR | PC-LOCAL4-PERM | vmess | G1 | True | 12 | 2 | 15 |
| RR | PC-LOCAL4-PERM | vmess | G2 | False | 3 | 4 | 10 |
| RR | PC-LOCAL4-PERM | vmess | G2 | True | 11 | 5 | 16 |
| RR | PC-FOURIER8-PERM | shadowsocks | G0 | False | 2 | 0 | 6 |
| RR | PC-FOURIER8-PERM | shadowsocks | G0 | True | 1 | 1 | 2 |
| RR | PC-FOURIER8-PERM | shadowsocks | G1 | True | 8 | 0 | 9 |
| RR | PC-FOURIER8-PERM | shadowsocks | G1 | False | 2 | 0 | 3 |
| RR | PC-FOURIER8-PERM | shadowsocks | G2 | False | 0 | 2 | 2 |
| RR | PC-FOURIER8-PERM | shadowsocks | G2 | True | 6 | 8 | 14 |
| RR | PC-FOURIER8-PERM | vless | G0 | False | 2 | 0 | 3 |
| RR | PC-FOURIER8-PERM | vless | G0 | True | 8 | 1 | 10 |
| RR | PC-FOURIER8-PERM | vless | G1 | True | 12 | 2 | 15 |
| RR | PC-FOURIER8-PERM | vless | G1 | False | 3 | 3 | 6 |
| RR | PC-FOURIER8-PERM | vless | G2 | False | 4 | 4 | 10 |
| RR | PC-FOURIER8-PERM | vless | G2 | True | 2 | 2 | 4 |
| RR | PC-FOURIER8-PERM | trojan | G0 | False | 2 | 2 | 6 |
| RR | PC-FOURIER8-PERM | trojan | G0 | True | 9 | 0 | 9 |
| RR | PC-FOURIER8-PERM | trojan | G1 | True | 19 | 1 | 21 |
| RR | PC-FOURIER8-PERM | trojan | G1 | False | 0 | 4 | 5 |
| RR | PC-FOURIER8-PERM | trojan | G2 | False | 4 | 4 | 8 |
| RR | PC-FOURIER8-PERM | trojan | G2 | True | 5 | 1 | 7 |
| RR | PC-FOURIER8-PERM | vmess | G0 | True | 9 | 1 | 11 |
| RR | PC-FOURIER8-PERM | vmess | G0 | False | 4 | 3 | 12 |
| RR | PC-FOURIER8-PERM | vmess | G1 | False | 3 | 0 | 3 |
| RR | PC-FOURIER8-PERM | vmess | G1 | True | 12 | 2 | 15 |
| RR | PC-FOURIER8-PERM | vmess | G2 | False | 3 | 4 | 10 |
| RR | PC-FOURIER8-PERM | vmess | G2 | True | 11 | 5 | 16 |
| RR | PC-LOCAL4-GT | shadowsocks | G0 | False | 2 | 1 | 5 |
| RR | PC-LOCAL4-GT | shadowsocks | G0 | True | 2 | 1 | 3 |
| RR | PC-LOCAL4-GT | shadowsocks | G1 | True | 9 | 0 | 10 |
| RR | PC-LOCAL4-GT | shadowsocks | G1 | False | 2 | 0 | 3 |
| RR | PC-LOCAL4-GT | shadowsocks | G2 | False | 1 | 2 | 3 |
| RR | PC-LOCAL4-GT | shadowsocks | G2 | True | 6 | 8 | 14 |
| RR | PC-LOCAL4-GT | vless | G0 | False | 4 | 0 | 5 |
| RR | PC-LOCAL4-GT | vless | G0 | True | 8 | 1 | 10 |
| RR | PC-LOCAL4-GT | vless | G1 | True | 12 | 3 | 17 |
| RR | PC-LOCAL4-GT | vless | G1 | False | 3 | 3 | 6 |
| RR | PC-LOCAL4-GT | vless | G2 | False | 5 | 3 | 11 |
| RR | PC-LOCAL4-GT | vless | G2 | True | 5 | 2 | 7 |
| RR | PC-LOCAL4-GT | trojan | G0 | False | 1 | 2 | 4 |
| RR | PC-LOCAL4-GT | trojan | G0 | True | 9 | 0 | 9 |
| RR | PC-LOCAL4-GT | trojan | G1 | True | 19 | 1 | 21 |
| RR | PC-LOCAL4-GT | trojan | G1 | False | 0 | 4 | 5 |
| RR | PC-LOCAL4-GT | trojan | G2 | False | 4 | 4 | 9 |
| RR | PC-LOCAL4-GT | trojan | G2 | True | 5 | 1 | 7 |
| RR | PC-LOCAL4-GT | vmess | G0 | True | 9 | 1 | 11 |
| RR | PC-LOCAL4-GT | vmess | G0 | False | 3 | 3 | 11 |
| RR | PC-LOCAL4-GT | vmess | G1 | False | 3 | 0 | 3 |
| RR | PC-LOCAL4-GT | vmess | G1 | True | 12 | 2 | 15 |
| RR | PC-LOCAL4-GT | vmess | G2 | False | 3 | 4 | 10 |
| RR | PC-LOCAL4-GT | vmess | G2 | True | 15 | 6 | 21 |
| RR | PC-FOURIER8-GT | shadowsocks | G0 | False | 2 | 0 | 5 |
| RR | PC-FOURIER8-GT | shadowsocks | G0 | True | 2 | 1 | 3 |
| RR | PC-FOURIER8-GT | shadowsocks | G1 | True | 9 | 0 | 10 |
| RR | PC-FOURIER8-GT | shadowsocks | G1 | False | 2 | 0 | 3 |
| RR | PC-FOURIER8-GT | shadowsocks | G2 | False | 1 | 2 | 3 |
| RR | PC-FOURIER8-GT | shadowsocks | G2 | True | 6 | 8 | 14 |
| RR | PC-FOURIER8-GT | vless | G0 | False | 3 | 0 | 4 |
| RR | PC-FOURIER8-GT | vless | G0 | True | 8 | 1 | 10 |
| RR | PC-FOURIER8-GT | vless | G1 | True | 12 | 3 | 17 |
| RR | PC-FOURIER8-GT | vless | G1 | False | 3 | 3 | 6 |
| RR | PC-FOURIER8-GT | vless | G2 | False | 5 | 3 | 11 |
| RR | PC-FOURIER8-GT | vless | G2 | True | 5 | 2 | 7 |
| RR | PC-FOURIER8-GT | trojan | G0 | False | 1 | 2 | 4 |
| RR | PC-FOURIER8-GT | trojan | G0 | True | 9 | 0 | 9 |
| RR | PC-FOURIER8-GT | trojan | G1 | True | 19 | 1 | 21 |
| RR | PC-FOURIER8-GT | trojan | G1 | False | 0 | 3 | 5 |
| RR | PC-FOURIER8-GT | trojan | G2 | False | 4 | 4 | 9 |
| RR | PC-FOURIER8-GT | trojan | G2 | True | 4 | 1 | 6 |
| RR | PC-FOURIER8-GT | vmess | G0 | True | 9 | 2 | 11 |
| RR | PC-FOURIER8-GT | vmess | G0 | False | 3 | 3 | 11 |
| RR | PC-FOURIER8-GT | vmess | G1 | False | 3 | 0 | 3 |
| RR | PC-FOURIER8-GT | vmess | G1 | True | 12 | 2 | 15 |
| RR | PC-FOURIER8-GT | vmess | G2 | False | 3 | 5 | 10 |
| RR | PC-FOURIER8-GT | vmess | G2 | True | 15 | 6 | 21 |
| RR | S | shadowsocks | G0 | False | 3 | 8 | 13 |
| RR | S | shadowsocks | G0 | True | 5 | 0 | 5 |
| RR | S | shadowsocks | G1 | True | 3 | 2 | 6 |
| RR | S | shadowsocks | G1 | False | 4 | 2 | 6 |
| RR | S | shadowsocks | G2 | False | 2 | 6 | 9 |
| RR | S | shadowsocks | G2 | True | 2 | 3 | 8 |
| RR | S | vless | G0 | False | 3 | 4 | 9 |
| RR | S | vless | G0 | True | 1 | 2 | 4 |
| RR | S | vless | G1 | True | 0 | 2 | 2 |
| RR | S | vless | G1 | False | 2 | 1 | 3 |
| RR | S | vless | G2 | False | 1 | 4 | 6 |
| RR | S | vless | G2 | True | 0 | 0 | 0 |
| RR | S | trojan | G0 | False | 0 | 7 | 7 |
| RR | S | trojan | G0 | True | 1 | 0 | 1 |
| RR | S | trojan | G1 | True | 0 | 1 | 2 |
| RR | S | trojan | G1 | False | 1 | 3 | 4 |
| RR | S | trojan | G2 | False | 2 | 4 | 7 |
| RR | S | trojan | G2 | True | 2 | 1 | 3 |
| RR | S | vmess | G0 | True | 0 | 0 | 0 |
| RR | S | vmess | G0 | False | 2 | 7 | 10 |
| RR | S | vmess | G1 | False | 0 | 1 | 1 |
| RR | S | vmess | G1 | True | 2 | 2 | 4 |
| RR | S | vmess | G2 | False | 1 | 9 | 10 |
| RR | S | vmess | G2 | True | 1 | 1 | 2 |
| RR | L-P | shadowsocks | G0 | False | 2 | 8 | 10 |
| RR | L-P | shadowsocks | G0 | True | 4 | 0 | 4 |
| RR | L-P | shadowsocks | G1 | True | 1 | 2 | 5 |
| RR | L-P | shadowsocks | G1 | False | 2 | 2 | 4 |
| RR | L-P | shadowsocks | G2 | False | 3 | 6 | 10 |
| RR | L-P | shadowsocks | G2 | True | 0 | 8 | 9 |
| RR | L-P | vless | G0 | False | 2 | 4 | 8 |
| RR | L-P | vless | G0 | True | 0 | 1 | 2 |
| RR | L-P | vless | G1 | True | 0 | 2 | 2 |
| RR | L-P | vless | G1 | False | 5 | 3 | 8 |
| RR | L-P | vless | G2 | False | 0 | 6 | 7 |
| RR | L-P | vless | G2 | True | 1 | 1 | 2 |
| RR | L-P | trojan | G0 | False | 0 | 6 | 6 |
| RR | L-P | trojan | G0 | True | 2 | 0 | 2 |
| RR | L-P | trojan | G1 | True | 0 | 1 | 2 |
| RR | L-P | trojan | G1 | False | 1 | 4 | 5 |
| RR | L-P | trojan | G2 | False | 3 | 4 | 8 |
| RR | L-P | trojan | G2 | True | 2 | 2 | 4 |
| RR | L-P | vmess | G0 | True | 2 | 1 | 4 |
| RR | L-P | vmess | G0 | False | 2 | 10 | 12 |
| RR | L-P | vmess | G1 | False | 2 | 1 | 3 |
| RR | L-P | vmess | G1 | True | 1 | 3 | 5 |
| RR | L-P | vmess | G2 | False | 1 | 10 | 11 |
| RR | L-P | vmess | G2 | True | 1 | 2 | 4 |
| S | PP | shadowsocks | G0 | False | 10 | 3 | 16 |
| S | PP | shadowsocks | G0 | True | 1 | 6 | 7 |
| S | PP | shadowsocks | G1 | True | 8 | 0 | 10 |
| S | PP | shadowsocks | G1 | False | 4 | 4 | 8 |
| S | PP | shadowsocks | G2 | False | 5 | 3 | 9 |
| S | PP | shadowsocks | G2 | True | 8 | 8 | 18 |
| S | PP | vless | G0 | False | 6 | 3 | 11 |
| S | PP | vless | G0 | True | 13 | 2 | 17 |
| S | PP | vless | G1 | True | 14 | 2 | 18 |
| S | PP | vless | G1 | False | 2 | 3 | 6 |
| S | PP | vless | G2 | False | 6 | 3 | 10 |
| S | PP | vless | G2 | True | 6 | 2 | 8 |
| S | PP | trojan | G0 | False | 7 | 2 | 10 |
| S | PP | trojan | G0 | True | 10 | 1 | 11 |
| S | PP | trojan | G1 | True | 19 | 0 | 21 |
| S | PP | trojan | G1 | False | 1 | 3 | 4 |
| S | PP | trojan | G2 | False | 5 | 2 | 8 |
| S | PP | trojan | G2 | True | 5 | 1 | 7 |
| S | PP | vmess | G0 | True | 9 | 2 | 11 |
| S | PP | vmess | G0 | False | 9 | 4 | 16 |
| S | PP | vmess | G1 | False | 5 | 0 | 5 |
| S | PP | vmess | G1 | True | 13 | 2 | 16 |
| S | PP | vmess | G2 | False | 8 | 2 | 11 |
| S | PP | vmess | G2 | True | 14 | 5 | 19 |
| S | PC-LIN | shadowsocks | G0 | False | 9 | 4 | 15 |
| S | PC-LIN | shadowsocks | G0 | True | 2 | 6 | 8 |
| S | PC-LIN | shadowsocks | G1 | True | 8 | 0 | 10 |
| S | PC-LIN | shadowsocks | G1 | False | 4 | 4 | 8 |
| S | PC-LIN | shadowsocks | G2 | False | 6 | 3 | 10 |
| S | PC-LIN | shadowsocks | G2 | True | 7 | 6 | 15 |
| S | PC-LIN | vless | G0 | False | 7 | 3 | 12 |
| S | PC-LIN | vless | G0 | True | 12 | 2 | 16 |
| S | PC-LIN | vless | G1 | True | 14 | 4 | 18 |
| S | PC-LIN | vless | G1 | False | 2 | 3 | 6 |
| S | PC-LIN | vless | G2 | False | 7 | 3 | 11 |
| S | PC-LIN | vless | G2 | True | 5 | 1 | 6 |
| S | PC-LIN | trojan | G0 | False | 7 | 1 | 9 |
| S | PC-LIN | trojan | G0 | True | 9 | 1 | 10 |
| S | PC-LIN | trojan | G1 | True | 20 | 0 | 22 |
| S | PC-LIN | trojan | G1 | False | 1 | 2 | 4 |
| S | PC-LIN | trojan | G2 | False | 5 | 3 | 9 |
| S | PC-LIN | trojan | G2 | True | 5 | 2 | 8 |
| S | PC-LIN | vmess | G0 | True | 9 | 1 | 11 |
| S | PC-LIN | vmess | G0 | False | 9 | 4 | 16 |
| S | PC-LIN | vmess | G1 | False | 4 | 0 | 4 |
| S | PC-LIN | vmess | G1 | True | 12 | 2 | 16 |
| S | PC-LIN | vmess | G2 | False | 8 | 1 | 11 |
| S | PC-LIN | vmess | G2 | True | 13 | 4 | 17 |
| S | PC-LOCAL4 | shadowsocks | G0 | False | 9 | 4 | 15 |
| S | PC-LOCAL4 | shadowsocks | G0 | True | 2 | 6 | 8 |
| S | PC-LOCAL4 | shadowsocks | G1 | True | 8 | 0 | 10 |
| S | PC-LOCAL4 | shadowsocks | G1 | False | 4 | 4 | 8 |
| S | PC-LOCAL4 | shadowsocks | G2 | False | 6 | 3 | 10 |
| S | PC-LOCAL4 | shadowsocks | G2 | True | 7 | 6 | 15 |
| S | PC-LOCAL4 | vless | G0 | False | 7 | 3 | 12 |
| S | PC-LOCAL4 | vless | G0 | True | 12 | 2 | 16 |
| S | PC-LOCAL4 | vless | G1 | True | 14 | 4 | 18 |
| S | PC-LOCAL4 | vless | G1 | False | 2 | 3 | 6 |
| S | PC-LOCAL4 | vless | G2 | False | 7 | 3 | 11 |
| S | PC-LOCAL4 | vless | G2 | True | 5 | 1 | 6 |
| S | PC-LOCAL4 | trojan | G0 | False | 7 | 1 | 9 |
| S | PC-LOCAL4 | trojan | G0 | True | 9 | 1 | 10 |
| S | PC-LOCAL4 | trojan | G1 | True | 20 | 0 | 22 |
| S | PC-LOCAL4 | trojan | G1 | False | 1 | 3 | 5 |
| S | PC-LOCAL4 | trojan | G2 | False | 5 | 3 | 9 |
| S | PC-LOCAL4 | trojan | G2 | True | 5 | 2 | 8 |
| S | PC-LOCAL4 | vmess | G0 | True | 9 | 1 | 11 |
| S | PC-LOCAL4 | vmess | G0 | False | 9 | 4 | 16 |
| S | PC-LOCAL4 | vmess | G1 | False | 4 | 0 | 4 |
| S | PC-LOCAL4 | vmess | G1 | True | 12 | 2 | 16 |
| S | PC-LOCAL4 | vmess | G2 | False | 8 | 1 | 11 |
| S | PC-LOCAL4 | vmess | G2 | True | 13 | 4 | 17 |
| S | PC-FOURIER8 | shadowsocks | G0 | False | 9 | 3 | 15 |
| S | PC-FOURIER8 | shadowsocks | G0 | True | 2 | 6 | 8 |
| S | PC-FOURIER8 | shadowsocks | G1 | True | 8 | 0 | 10 |
| S | PC-FOURIER8 | shadowsocks | G1 | False | 4 | 4 | 8 |
| S | PC-FOURIER8 | shadowsocks | G2 | False | 6 | 3 | 10 |
| S | PC-FOURIER8 | shadowsocks | G2 | True | 7 | 7 | 16 |
| S | PC-FOURIER8 | vless | G0 | False | 7 | 3 | 12 |
| S | PC-FOURIER8 | vless | G0 | True | 12 | 2 | 16 |
| S | PC-FOURIER8 | vless | G1 | True | 14 | 4 | 18 |
| S | PC-FOURIER8 | vless | G1 | False | 2 | 3 | 6 |
| S | PC-FOURIER8 | vless | G2 | False | 7 | 3 | 11 |
| S | PC-FOURIER8 | vless | G2 | True | 5 | 1 | 6 |
| S | PC-FOURIER8 | trojan | G0 | False | 7 | 1 | 9 |
| S | PC-FOURIER8 | trojan | G0 | True | 9 | 1 | 10 |
| S | PC-FOURIER8 | trojan | G1 | True | 20 | 0 | 22 |
| S | PC-FOURIER8 | trojan | G1 | False | 1 | 3 | 5 |
| S | PC-FOURIER8 | trojan | G2 | False | 5 | 3 | 9 |
| S | PC-FOURIER8 | trojan | G2 | True | 5 | 2 | 8 |
| S | PC-FOURIER8 | vmess | G0 | True | 9 | 1 | 11 |
| S | PC-FOURIER8 | vmess | G0 | False | 9 | 4 | 16 |
| S | PC-FOURIER8 | vmess | G1 | False | 4 | 0 | 4 |
| S | PC-FOURIER8 | vmess | G1 | True | 12 | 2 | 15 |
| S | PC-FOURIER8 | vmess | G2 | False | 8 | 1 | 11 |
| S | PC-FOURIER8 | vmess | G2 | True | 13 | 4 | 17 |
| S | PC-LIN-PERM | shadowsocks | G0 | False | 10 | 3 | 16 |
| S | PC-LIN-PERM | shadowsocks | G0 | True | 1 | 6 | 7 |
| S | PC-LIN-PERM | shadowsocks | G1 | True | 8 | 1 | 11 |
| S | PC-LIN-PERM | shadowsocks | G1 | False | 4 | 4 | 8 |
| S | PC-LIN-PERM | shadowsocks | G2 | False | 5 | 3 | 9 |
| S | PC-LIN-PERM | shadowsocks | G2 | True | 7 | 8 | 17 |
| S | PC-LIN-PERM | vless | G0 | False | 6 | 3 | 11 |
| S | PC-LIN-PERM | vless | G0 | True | 10 | 2 | 14 |
| S | PC-LIN-PERM | vless | G1 | True | 13 | 3 | 16 |
| S | PC-LIN-PERM | vless | G1 | False | 2 | 3 | 6 |
| S | PC-LIN-PERM | vless | G2 | False | 6 | 3 | 10 |
| S | PC-LIN-PERM | vless | G2 | True | 2 | 2 | 4 |
| S | PC-LIN-PERM | trojan | G0 | False | 8 | 1 | 10 |
| S | PC-LIN-PERM | trojan | G0 | True | 9 | 1 | 10 |
| S | PC-LIN-PERM | trojan | G1 | True | 19 | 0 | 21 |
| S | PC-LIN-PERM | trojan | G1 | False | 1 | 3 | 4 |
| S | PC-LIN-PERM | trojan | G2 | False | 5 | 3 | 9 |
| S | PC-LIN-PERM | trojan | G2 | True | 4 | 1 | 7 |
| S | PC-LIN-PERM | vmess | G0 | True | 9 | 1 | 11 |
| S | PC-LIN-PERM | vmess | G0 | False | 10 | 4 | 18 |
| S | PC-LIN-PERM | vmess | G1 | False | 4 | 0 | 4 |
| S | PC-LIN-PERM | vmess | G1 | True | 12 | 2 | 15 |
| S | PC-LIN-PERM | vmess | G2 | False | 8 | 1 | 11 |
| S | PC-LIN-PERM | vmess | G2 | True | 10 | 4 | 14 |
| S | PC-LOCAL4-PERM | shadowsocks | G0 | False | 10 | 3 | 16 |
| S | PC-LOCAL4-PERM | shadowsocks | G0 | True | 1 | 6 | 7 |
| S | PC-LOCAL4-PERM | shadowsocks | G1 | True | 8 | 1 | 11 |
| S | PC-LOCAL4-PERM | shadowsocks | G1 | False | 4 | 4 | 8 |
| S | PC-LOCAL4-PERM | shadowsocks | G2 | False | 5 | 3 | 9 |
| S | PC-LOCAL4-PERM | shadowsocks | G2 | True | 7 | 8 | 17 |
| S | PC-LOCAL4-PERM | vless | G0 | False | 6 | 3 | 11 |
| S | PC-LOCAL4-PERM | vless | G0 | True | 10 | 2 | 14 |
| S | PC-LOCAL4-PERM | vless | G1 | True | 13 | 2 | 15 |
| S | PC-LOCAL4-PERM | vless | G1 | False | 2 | 3 | 6 |
| S | PC-LOCAL4-PERM | vless | G2 | False | 6 | 3 | 10 |
| S | PC-LOCAL4-PERM | vless | G2 | True | 2 | 2 | 4 |
| S | PC-LOCAL4-PERM | trojan | G0 | False | 8 | 1 | 10 |
| S | PC-LOCAL4-PERM | trojan | G0 | True | 9 | 1 | 10 |
| S | PC-LOCAL4-PERM | trojan | G1 | True | 19 | 0 | 21 |
| S | PC-LOCAL4-PERM | trojan | G1 | False | 1 | 3 | 4 |
| S | PC-LOCAL4-PERM | trojan | G2 | False | 5 | 3 | 9 |
| S | PC-LOCAL4-PERM | trojan | G2 | True | 4 | 1 | 7 |
| S | PC-LOCAL4-PERM | vmess | G0 | True | 9 | 1 | 11 |
| S | PC-LOCAL4-PERM | vmess | G0 | False | 10 | 4 | 18 |
| S | PC-LOCAL4-PERM | vmess | G1 | False | 4 | 0 | 4 |
| S | PC-LOCAL4-PERM | vmess | G1 | True | 12 | 2 | 15 |
| S | PC-LOCAL4-PERM | vmess | G2 | False | 8 | 1 | 11 |
| S | PC-LOCAL4-PERM | vmess | G2 | True | 10 | 4 | 14 |
| S | PC-FOURIER8-PERM | shadowsocks | G0 | False | 10 | 3 | 16 |
| S | PC-FOURIER8-PERM | shadowsocks | G0 | True | 1 | 6 | 7 |
| S | PC-FOURIER8-PERM | shadowsocks | G1 | True | 8 | 1 | 11 |
| S | PC-FOURIER8-PERM | shadowsocks | G1 | False | 4 | 4 | 8 |
| S | PC-FOURIER8-PERM | shadowsocks | G2 | False | 5 | 3 | 9 |
| S | PC-FOURIER8-PERM | shadowsocks | G2 | True | 7 | 8 | 17 |
| S | PC-FOURIER8-PERM | vless | G0 | False | 6 | 3 | 11 |
| S | PC-FOURIER8-PERM | vless | G0 | True | 10 | 2 | 14 |
| S | PC-FOURIER8-PERM | vless | G1 | True | 14 | 2 | 16 |
| S | PC-FOURIER8-PERM | vless | G1 | False | 2 | 3 | 6 |
| S | PC-FOURIER8-PERM | vless | G2 | False | 6 | 3 | 10 |
| S | PC-FOURIER8-PERM | vless | G2 | True | 2 | 2 | 4 |
| S | PC-FOURIER8-PERM | trojan | G0 | False | 8 | 1 | 10 |
| S | PC-FOURIER8-PERM | trojan | G0 | True | 9 | 1 | 10 |
| S | PC-FOURIER8-PERM | trojan | G1 | True | 19 | 0 | 21 |
| S | PC-FOURIER8-PERM | trojan | G1 | False | 1 | 3 | 4 |
| S | PC-FOURIER8-PERM | trojan | G2 | False | 5 | 3 | 9 |
| S | PC-FOURIER8-PERM | trojan | G2 | True | 4 | 1 | 7 |
| S | PC-FOURIER8-PERM | vmess | G0 | True | 9 | 1 | 11 |
| S | PC-FOURIER8-PERM | vmess | G0 | False | 10 | 4 | 18 |
| S | PC-FOURIER8-PERM | vmess | G1 | False | 4 | 0 | 4 |
| S | PC-FOURIER8-PERM | vmess | G1 | True | 12 | 2 | 15 |
| S | PC-FOURIER8-PERM | vmess | G2 | False | 8 | 1 | 11 |
| S | PC-FOURIER8-PERM | vmess | G2 | True | 10 | 4 | 14 |
| S | PC-LOCAL4-GT | shadowsocks | G0 | False | 9 | 3 | 15 |
| S | PC-LOCAL4-GT | shadowsocks | G0 | True | 2 | 6 | 8 |
| S | PC-LOCAL4-GT | shadowsocks | G1 | True | 8 | 0 | 10 |
| S | PC-LOCAL4-GT | shadowsocks | G1 | False | 4 | 4 | 8 |
| S | PC-LOCAL4-GT | shadowsocks | G2 | False | 6 | 3 | 10 |
| S | PC-LOCAL4-GT | shadowsocks | G2 | True | 7 | 8 | 17 |
| S | PC-LOCAL4-GT | vless | G0 | False | 8 | 3 | 13 |
| S | PC-LOCAL4-GT | vless | G0 | True | 10 | 2 | 14 |
| S | PC-LOCAL4-GT | vless | G1 | True | 14 | 3 | 18 |
| S | PC-LOCAL4-GT | vless | G1 | False | 2 | 3 | 6 |
| S | PC-LOCAL4-GT | vless | G2 | False | 8 | 3 | 12 |
| S | PC-LOCAL4-GT | vless | G2 | True | 5 | 2 | 7 |
| S | PC-LOCAL4-GT | trojan | G0 | False | 7 | 1 | 9 |
| S | PC-LOCAL4-GT | trojan | G0 | True | 9 | 1 | 10 |
| S | PC-LOCAL4-GT | trojan | G1 | True | 19 | 0 | 21 |
| S | PC-LOCAL4-GT | trojan | G1 | False | 1 | 3 | 4 |
| S | PC-LOCAL4-GT | trojan | G2 | False | 5 | 3 | 9 |
| S | PC-LOCAL4-GT | trojan | G2 | True | 5 | 2 | 8 |
| S | PC-LOCAL4-GT | vmess | G0 | True | 9 | 1 | 11 |
| S | PC-LOCAL4-GT | vmess | G0 | False | 9 | 4 | 17 |
| S | PC-LOCAL4-GT | vmess | G1 | False | 4 | 0 | 4 |
| S | PC-LOCAL4-GT | vmess | G1 | True | 12 | 2 | 15 |
| S | PC-LOCAL4-GT | vmess | G2 | False | 8 | 1 | 11 |
| S | PC-LOCAL4-GT | vmess | G2 | True | 14 | 5 | 19 |
| S | PC-FOURIER8-GT | shadowsocks | G0 | False | 10 | 3 | 16 |
| S | PC-FOURIER8-GT | shadowsocks | G0 | True | 2 | 6 | 8 |
| S | PC-FOURIER8-GT | shadowsocks | G1 | True | 8 | 0 | 10 |
| S | PC-FOURIER8-GT | shadowsocks | G1 | False | 4 | 4 | 8 |
| S | PC-FOURIER8-GT | shadowsocks | G2 | False | 6 | 3 | 10 |
| S | PC-FOURIER8-GT | shadowsocks | G2 | True | 7 | 8 | 17 |
| S | PC-FOURIER8-GT | vless | G0 | False | 7 | 3 | 12 |
| S | PC-FOURIER8-GT | vless | G0 | True | 10 | 2 | 14 |
| S | PC-FOURIER8-GT | vless | G1 | True | 14 | 3 | 18 |
| S | PC-FOURIER8-GT | vless | G1 | False | 2 | 3 | 6 |
| S | PC-FOURIER8-GT | vless | G2 | False | 8 | 3 | 12 |
| S | PC-FOURIER8-GT | vless | G2 | True | 5 | 2 | 7 |
| S | PC-FOURIER8-GT | trojan | G0 | False | 7 | 1 | 9 |
| S | PC-FOURIER8-GT | trojan | G0 | True | 9 | 1 | 10 |
| S | PC-FOURIER8-GT | trojan | G1 | True | 19 | 0 | 21 |
| S | PC-FOURIER8-GT | trojan | G1 | False | 1 | 2 | 4 |
| S | PC-FOURIER8-GT | trojan | G2 | False | 5 | 3 | 9 |
| S | PC-FOURIER8-GT | trojan | G2 | True | 4 | 2 | 7 |
| S | PC-FOURIER8-GT | vmess | G0 | True | 9 | 2 | 11 |
| S | PC-FOURIER8-GT | vmess | G0 | False | 9 | 4 | 17 |
| S | PC-FOURIER8-GT | vmess | G1 | False | 4 | 0 | 4 |
| S | PC-FOURIER8-GT | vmess | G1 | True | 12 | 2 | 15 |
| S | PC-FOURIER8-GT | vmess | G2 | False | 8 | 2 | 11 |
| S | PC-FOURIER8-GT | vmess | G2 | True | 14 | 5 | 19 |
| S | RR | shadowsocks | G0 | False | 8 | 3 | 13 |
| S | RR | shadowsocks | G0 | True | 0 | 5 | 5 |
| S | RR | shadowsocks | G1 | True | 2 | 3 | 6 |
| S | RR | shadowsocks | G1 | False | 2 | 4 | 6 |
| S | RR | shadowsocks | G2 | False | 6 | 2 | 9 |
| S | RR | shadowsocks | G2 | True | 3 | 2 | 8 |
| S | RR | vless | G0 | False | 4 | 3 | 9 |
| S | RR | vless | G0 | True | 2 | 1 | 4 |
| S | RR | vless | G1 | True | 2 | 0 | 2 |
| S | RR | vless | G1 | False | 1 | 2 | 3 |
| S | RR | vless | G2 | False | 4 | 1 | 6 |
| S | RR | vless | G2 | True | 0 | 0 | 0 |
| S | RR | trojan | G0 | False | 7 | 0 | 7 |
| S | RR | trojan | G0 | True | 0 | 1 | 1 |
| S | RR | trojan | G1 | True | 1 | 0 | 2 |
| S | RR | trojan | G1 | False | 3 | 1 | 4 |
| S | RR | trojan | G2 | False | 4 | 2 | 7 |
| S | RR | trojan | G2 | True | 1 | 2 | 3 |
| S | RR | vmess | G0 | True | 0 | 0 | 0 |
| S | RR | vmess | G0 | False | 7 | 2 | 10 |
| S | RR | vmess | G1 | False | 1 | 0 | 1 |
| S | RR | vmess | G1 | True | 2 | 2 | 4 |
| S | RR | vmess | G2 | False | 9 | 1 | 10 |
| S | RR | vmess | G2 | True | 1 | 1 | 2 |
| S | L-P | shadowsocks | G0 | False | 0 | 1 | 3 |
| S | L-P | shadowsocks | G0 | True | 0 | 1 | 1 |
| S | L-P | shadowsocks | G1 | True | 1 | 3 | 5 |
| S | L-P | shadowsocks | G1 | False | 1 | 3 | 4 |
| S | L-P | shadowsocks | G2 | False | 2 | 1 | 3 |
| S | L-P | shadowsocks | G2 | True | 0 | 7 | 8 |
| S | L-P | vless | G0 | False | 0 | 1 | 3 |
| S | L-P | vless | G0 | True | 1 | 1 | 3 |
| S | L-P | vless | G1 | True | 0 | 0 | 0 |
| S | L-P | vless | G1 | False | 3 | 2 | 5 |
| S | L-P | vless | G2 | False | 0 | 3 | 3 |
| S | L-P | vless | G2 | True | 1 | 1 | 2 |
| S | L-P | trojan | G0 | False | 1 | 0 | 1 |
| S | L-P | trojan | G0 | True | 1 | 0 | 1 |
| S | L-P | trojan | G1 | True | 0 | 0 | 0 |
| S | L-P | trojan | G1 | False | 2 | 3 | 5 |
| S | L-P | trojan | G2 | False | 3 | 2 | 5 |
| S | L-P | trojan | G2 | True | 0 | 1 | 1 |
| S | L-P | vmess | G0 | True | 2 | 1 | 4 |
| S | L-P | vmess | G0 | False | 0 | 3 | 3 |
| S | L-P | vmess | G1 | False | 2 | 0 | 2 |
| S | L-P | vmess | G1 | True | 0 | 2 | 3 |
| S | L-P | vmess | G2 | False | 1 | 2 | 3 |
| S | L-P | vmess | G2 | True | 0 | 1 | 2 |
| L-P | PP | shadowsocks | G0 | False | 10 | 2 | 13 |
| L-P | PP | shadowsocks | G0 | True | 1 | 5 | 6 |
| L-P | PP | shadowsocks | G1 | True | 10 | 0 | 11 |
| L-P | PP | shadowsocks | G1 | False | 4 | 2 | 6 |
| L-P | PP | shadowsocks | G2 | False | 5 | 4 | 10 |
| L-P | PP | shadowsocks | G2 | True | 10 | 3 | 14 |
| L-P | PP | vless | G0 | False | 6 | 2 | 9 |
| L-P | PP | vless | G0 | True | 12 | 1 | 15 |
| L-P | PP | vless | G1 | True | 14 | 2 | 18 |
| L-P | PP | vless | G1 | False | 2 | 4 | 8 |
| L-P | PP | vless | G2 | False | 7 | 1 | 9 |
| L-P | PP | vless | G2 | True | 7 | 3 | 10 |
| L-P | PP | trojan | G0 | False | 6 | 2 | 9 |
| L-P | PP | trojan | G0 | True | 9 | 1 | 11 |
| L-P | PP | trojan | G1 | True | 19 | 0 | 21 |
| L-P | PP | trojan | G1 | False | 1 | 2 | 3 |
| L-P | PP | trojan | G2 | False | 4 | 2 | 7 |
| L-P | PP | trojan | G2 | True | 6 | 1 | 8 |
| L-P | PP | vmess | G0 | True | 8 | 2 | 11 |
| L-P | PP | vmess | G0 | False | 11 | 3 | 16 |
| L-P | PP | vmess | G1 | False | 4 | 1 | 6 |
| L-P | PP | vmess | G1 | True | 14 | 1 | 15 |
| L-P | PP | vmess | G2 | False | 7 | 0 | 8 |
| L-P | PP | vmess | G2 | True | 15 | 5 | 20 |
| L-P | PC-LIN | shadowsocks | G0 | False | 9 | 3 | 13 |
| L-P | PC-LIN | shadowsocks | G0 | True | 2 | 5 | 7 |
| L-P | PC-LIN | shadowsocks | G1 | True | 10 | 0 | 11 |
| L-P | PC-LIN | shadowsocks | G1 | False | 4 | 2 | 6 |
| L-P | PC-LIN | shadowsocks | G2 | False | 6 | 4 | 11 |
| L-P | PC-LIN | shadowsocks | G2 | True | 10 | 2 | 13 |
| L-P | PC-LIN | vless | G0 | False | 7 | 2 | 10 |
| L-P | PC-LIN | vless | G0 | True | 11 | 1 | 14 |
| L-P | PC-LIN | vless | G1 | True | 14 | 4 | 18 |
| L-P | PC-LIN | vless | G1 | False | 2 | 4 | 8 |
| L-P | PC-LIN | vless | G2 | False | 7 | 0 | 8 |
| L-P | PC-LIN | vless | G2 | True | 6 | 2 | 8 |
| L-P | PC-LIN | trojan | G0 | False | 6 | 1 | 8 |
| L-P | PC-LIN | trojan | G0 | True | 8 | 1 | 10 |
| L-P | PC-LIN | trojan | G1 | True | 20 | 0 | 22 |
| L-P | PC-LIN | trojan | G1 | False | 2 | 2 | 4 |
| L-P | PC-LIN | trojan | G2 | False | 3 | 2 | 6 |
| L-P | PC-LIN | trojan | G2 | True | 6 | 2 | 8 |
| L-P | PC-LIN | vmess | G0 | True | 9 | 2 | 12 |
| L-P | PC-LIN | vmess | G0 | False | 11 | 3 | 16 |
| L-P | PC-LIN | vmess | G1 | False | 3 | 1 | 5 |
| L-P | PC-LIN | vmess | G1 | True | 13 | 1 | 15 |
| L-P | PC-LIN | vmess | G2 | False | 9 | 1 | 11 |
| L-P | PC-LIN | vmess | G2 | True | 14 | 4 | 19 |
| L-P | PC-LOCAL4 | shadowsocks | G0 | False | 9 | 3 | 13 |
| L-P | PC-LOCAL4 | shadowsocks | G0 | True | 2 | 5 | 7 |
| L-P | PC-LOCAL4 | shadowsocks | G1 | True | 10 | 0 | 11 |
| L-P | PC-LOCAL4 | shadowsocks | G1 | False | 4 | 2 | 6 |
| L-P | PC-LOCAL4 | shadowsocks | G2 | False | 6 | 4 | 11 |
| L-P | PC-LOCAL4 | shadowsocks | G2 | True | 10 | 2 | 13 |
| L-P | PC-LOCAL4 | vless | G0 | False | 7 | 2 | 10 |
| L-P | PC-LOCAL4 | vless | G0 | True | 11 | 1 | 14 |
| L-P | PC-LOCAL4 | vless | G1 | True | 14 | 4 | 18 |
| L-P | PC-LOCAL4 | vless | G1 | False | 2 | 4 | 8 |
| L-P | PC-LOCAL4 | vless | G2 | False | 7 | 0 | 8 |
| L-P | PC-LOCAL4 | vless | G2 | True | 6 | 2 | 8 |
| L-P | PC-LOCAL4 | trojan | G0 | False | 6 | 1 | 8 |
| L-P | PC-LOCAL4 | trojan | G0 | True | 8 | 1 | 10 |
| L-P | PC-LOCAL4 | trojan | G1 | True | 20 | 0 | 22 |
| L-P | PC-LOCAL4 | trojan | G1 | False | 2 | 3 | 5 |
| L-P | PC-LOCAL4 | trojan | G2 | False | 3 | 2 | 6 |
| L-P | PC-LOCAL4 | trojan | G2 | True | 6 | 2 | 8 |
| L-P | PC-LOCAL4 | vmess | G0 | True | 9 | 2 | 12 |
| L-P | PC-LOCAL4 | vmess | G0 | False | 11 | 3 | 16 |
| L-P | PC-LOCAL4 | vmess | G1 | False | 3 | 1 | 5 |
| L-P | PC-LOCAL4 | vmess | G1 | True | 13 | 1 | 15 |
| L-P | PC-LOCAL4 | vmess | G2 | False | 9 | 1 | 11 |
| L-P | PC-LOCAL4 | vmess | G2 | True | 14 | 4 | 19 |
| L-P | PC-FOURIER8 | shadowsocks | G0 | False | 9 | 2 | 12 |
| L-P | PC-FOURIER8 | shadowsocks | G0 | True | 2 | 5 | 7 |
| L-P | PC-FOURIER8 | shadowsocks | G1 | True | 10 | 0 | 11 |
| L-P | PC-FOURIER8 | shadowsocks | G1 | False | 4 | 2 | 6 |
| L-P | PC-FOURIER8 | shadowsocks | G2 | False | 6 | 4 | 11 |
| L-P | PC-FOURIER8 | shadowsocks | G2 | True | 10 | 3 | 14 |
| L-P | PC-FOURIER8 | vless | G0 | False | 7 | 2 | 10 |
| L-P | PC-FOURIER8 | vless | G0 | True | 11 | 1 | 14 |
| L-P | PC-FOURIER8 | vless | G1 | True | 14 | 4 | 18 |
| L-P | PC-FOURIER8 | vless | G1 | False | 2 | 4 | 8 |
| L-P | PC-FOURIER8 | vless | G2 | False | 7 | 0 | 8 |
| L-P | PC-FOURIER8 | vless | G2 | True | 6 | 2 | 8 |
| L-P | PC-FOURIER8 | trojan | G0 | False | 6 | 1 | 8 |
| L-P | PC-FOURIER8 | trojan | G0 | True | 8 | 1 | 10 |
| L-P | PC-FOURIER8 | trojan | G1 | True | 20 | 0 | 22 |
| L-P | PC-FOURIER8 | trojan | G1 | False | 2 | 3 | 5 |
| L-P | PC-FOURIER8 | trojan | G2 | False | 3 | 2 | 6 |
| L-P | PC-FOURIER8 | trojan | G2 | True | 6 | 2 | 8 |
| L-P | PC-FOURIER8 | vmess | G0 | True | 9 | 2 | 12 |
| L-P | PC-FOURIER8 | vmess | G0 | False | 11 | 3 | 16 |
| L-P | PC-FOURIER8 | vmess | G1 | False | 3 | 1 | 5 |
| L-P | PC-FOURIER8 | vmess | G1 | True | 13 | 1 | 14 |
| L-P | PC-FOURIER8 | vmess | G2 | False | 9 | 1 | 11 |
| L-P | PC-FOURIER8 | vmess | G2 | True | 14 | 4 | 19 |
| L-P | PC-LIN-PERM | shadowsocks | G0 | False | 10 | 2 | 13 |
| L-P | PC-LIN-PERM | shadowsocks | G0 | True | 1 | 5 | 6 |
| L-P | PC-LIN-PERM | shadowsocks | G1 | True | 10 | 1 | 12 |
| L-P | PC-LIN-PERM | shadowsocks | G1 | False | 4 | 2 | 6 |
| L-P | PC-LIN-PERM | shadowsocks | G2 | False | 5 | 4 | 10 |
| L-P | PC-LIN-PERM | shadowsocks | G2 | True | 9 | 3 | 13 |
| L-P | PC-LIN-PERM | vless | G0 | False | 6 | 2 | 9 |
| L-P | PC-LIN-PERM | vless | G0 | True | 9 | 1 | 12 |
| L-P | PC-LIN-PERM | vless | G1 | True | 13 | 3 | 16 |
| L-P | PC-LIN-PERM | vless | G1 | False | 2 | 4 | 8 |
| L-P | PC-LIN-PERM | vless | G2 | False | 6 | 0 | 7 |
| L-P | PC-LIN-PERM | vless | G2 | True | 3 | 3 | 6 |
| L-P | PC-LIN-PERM | trojan | G0 | False | 7 | 1 | 9 |
| L-P | PC-LIN-PERM | trojan | G0 | True | 8 | 1 | 10 |
| L-P | PC-LIN-PERM | trojan | G1 | True | 19 | 0 | 21 |
| L-P | PC-LIN-PERM | trojan | G1 | False | 1 | 2 | 3 |
| L-P | PC-LIN-PERM | trojan | G2 | False | 3 | 2 | 6 |
| L-P | PC-LIN-PERM | trojan | G2 | True | 5 | 1 | 7 |
| L-P | PC-LIN-PERM | vmess | G0 | True | 8 | 1 | 10 |
| L-P | PC-LIN-PERM | vmess | G0 | False | 12 | 3 | 18 |
| L-P | PC-LIN-PERM | vmess | G1 | False | 3 | 1 | 5 |
| L-P | PC-LIN-PERM | vmess | G1 | True | 13 | 1 | 14 |
| L-P | PC-LIN-PERM | vmess | G2 | False | 9 | 1 | 11 |
| L-P | PC-LIN-PERM | vmess | G2 | True | 11 | 4 | 16 |
| L-P | PC-LOCAL4-PERM | shadowsocks | G0 | False | 10 | 2 | 13 |
| L-P | PC-LOCAL4-PERM | shadowsocks | G0 | True | 1 | 5 | 6 |
| L-P | PC-LOCAL4-PERM | shadowsocks | G1 | True | 10 | 1 | 12 |
| L-P | PC-LOCAL4-PERM | shadowsocks | G1 | False | 4 | 2 | 6 |
| L-P | PC-LOCAL4-PERM | shadowsocks | G2 | False | 5 | 4 | 10 |
| L-P | PC-LOCAL4-PERM | shadowsocks | G2 | True | 9 | 3 | 13 |
| L-P | PC-LOCAL4-PERM | vless | G0 | False | 6 | 2 | 9 |
| L-P | PC-LOCAL4-PERM | vless | G0 | True | 9 | 1 | 12 |
| L-P | PC-LOCAL4-PERM | vless | G1 | True | 13 | 2 | 15 |
| L-P | PC-LOCAL4-PERM | vless | G1 | False | 2 | 4 | 8 |
| L-P | PC-LOCAL4-PERM | vless | G2 | False | 6 | 0 | 7 |
| L-P | PC-LOCAL4-PERM | vless | G2 | True | 3 | 3 | 6 |
| L-P | PC-LOCAL4-PERM | trojan | G0 | False | 7 | 1 | 9 |
| L-P | PC-LOCAL4-PERM | trojan | G0 | True | 8 | 1 | 10 |
| L-P | PC-LOCAL4-PERM | trojan | G1 | True | 19 | 0 | 21 |
| L-P | PC-LOCAL4-PERM | trojan | G1 | False | 1 | 2 | 3 |
| L-P | PC-LOCAL4-PERM | trojan | G2 | False | 3 | 2 | 6 |
| L-P | PC-LOCAL4-PERM | trojan | G2 | True | 5 | 1 | 7 |
| L-P | PC-LOCAL4-PERM | vmess | G0 | True | 8 | 1 | 10 |
| L-P | PC-LOCAL4-PERM | vmess | G0 | False | 12 | 3 | 18 |
| L-P | PC-LOCAL4-PERM | vmess | G1 | False | 3 | 1 | 5 |
| L-P | PC-LOCAL4-PERM | vmess | G1 | True | 13 | 1 | 14 |
| L-P | PC-LOCAL4-PERM | vmess | G2 | False | 9 | 1 | 11 |
| L-P | PC-LOCAL4-PERM | vmess | G2 | True | 11 | 4 | 16 |
| L-P | PC-FOURIER8-PERM | shadowsocks | G0 | False | 10 | 2 | 13 |
| L-P | PC-FOURIER8-PERM | shadowsocks | G0 | True | 1 | 5 | 6 |
| L-P | PC-FOURIER8-PERM | shadowsocks | G1 | True | 10 | 1 | 12 |
| L-P | PC-FOURIER8-PERM | shadowsocks | G1 | False | 4 | 2 | 6 |
| L-P | PC-FOURIER8-PERM | shadowsocks | G2 | False | 5 | 4 | 10 |
| L-P | PC-FOURIER8-PERM | shadowsocks | G2 | True | 9 | 3 | 13 |
| L-P | PC-FOURIER8-PERM | vless | G0 | False | 6 | 2 | 9 |
| L-P | PC-FOURIER8-PERM | vless | G0 | True | 9 | 1 | 12 |
| L-P | PC-FOURIER8-PERM | vless | G1 | True | 14 | 2 | 16 |
| L-P | PC-FOURIER8-PERM | vless | G1 | False | 2 | 4 | 8 |
| L-P | PC-FOURIER8-PERM | vless | G2 | False | 6 | 0 | 7 |
| L-P | PC-FOURIER8-PERM | vless | G2 | True | 3 | 3 | 6 |
| L-P | PC-FOURIER8-PERM | trojan | G0 | False | 7 | 1 | 9 |
| L-P | PC-FOURIER8-PERM | trojan | G0 | True | 8 | 1 | 10 |
| L-P | PC-FOURIER8-PERM | trojan | G1 | True | 19 | 0 | 21 |
| L-P | PC-FOURIER8-PERM | trojan | G1 | False | 1 | 2 | 3 |
| L-P | PC-FOURIER8-PERM | trojan | G2 | False | 3 | 2 | 6 |
| L-P | PC-FOURIER8-PERM | trojan | G2 | True | 5 | 1 | 7 |
| L-P | PC-FOURIER8-PERM | vmess | G0 | True | 8 | 1 | 10 |
| L-P | PC-FOURIER8-PERM | vmess | G0 | False | 12 | 3 | 18 |
| L-P | PC-FOURIER8-PERM | vmess | G1 | False | 3 | 1 | 5 |
| L-P | PC-FOURIER8-PERM | vmess | G1 | True | 13 | 1 | 14 |
| L-P | PC-FOURIER8-PERM | vmess | G2 | False | 9 | 1 | 11 |
| L-P | PC-FOURIER8-PERM | vmess | G2 | True | 11 | 4 | 16 |
| L-P | PC-LOCAL4-GT | shadowsocks | G0 | False | 9 | 2 | 12 |
| L-P | PC-LOCAL4-GT | shadowsocks | G0 | True | 2 | 5 | 7 |
| L-P | PC-LOCAL4-GT | shadowsocks | G1 | True | 10 | 0 | 11 |
| L-P | PC-LOCAL4-GT | shadowsocks | G1 | False | 4 | 2 | 6 |
| L-P | PC-LOCAL4-GT | shadowsocks | G2 | False | 6 | 4 | 11 |
| L-P | PC-LOCAL4-GT | shadowsocks | G2 | True | 9 | 3 | 13 |
| L-P | PC-LOCAL4-GT | vless | G0 | False | 8 | 2 | 11 |
| L-P | PC-LOCAL4-GT | vless | G0 | True | 9 | 1 | 12 |
| L-P | PC-LOCAL4-GT | vless | G1 | True | 14 | 3 | 18 |
| L-P | PC-LOCAL4-GT | vless | G1 | False | 2 | 4 | 8 |
| L-P | PC-LOCAL4-GT | vless | G2 | False | 8 | 0 | 9 |
| L-P | PC-LOCAL4-GT | vless | G2 | True | 6 | 3 | 9 |
| L-P | PC-LOCAL4-GT | trojan | G0 | False | 6 | 1 | 8 |
| L-P | PC-LOCAL4-GT | trojan | G0 | True | 8 | 1 | 10 |
| L-P | PC-LOCAL4-GT | trojan | G1 | True | 19 | 0 | 21 |
| L-P | PC-LOCAL4-GT | trojan | G1 | False | 1 | 2 | 3 |
| L-P | PC-LOCAL4-GT | trojan | G2 | False | 3 | 2 | 6 |
| L-P | PC-LOCAL4-GT | trojan | G2 | True | 6 | 2 | 8 |
| L-P | PC-LOCAL4-GT | vmess | G0 | True | 8 | 1 | 10 |
| L-P | PC-LOCAL4-GT | vmess | G0 | False | 11 | 3 | 17 |
| L-P | PC-LOCAL4-GT | vmess | G1 | False | 3 | 1 | 5 |
| L-P | PC-LOCAL4-GT | vmess | G1 | True | 13 | 1 | 14 |
| L-P | PC-LOCAL4-GT | vmess | G2 | False | 9 | 1 | 11 |
| L-P | PC-LOCAL4-GT | vmess | G2 | True | 15 | 5 | 20 |
| L-P | PC-FOURIER8-GT | shadowsocks | G0 | False | 10 | 2 | 13 |
| L-P | PC-FOURIER8-GT | shadowsocks | G0 | True | 2 | 5 | 7 |
| L-P | PC-FOURIER8-GT | shadowsocks | G1 | True | 10 | 0 | 11 |
| L-P | PC-FOURIER8-GT | shadowsocks | G1 | False | 4 | 2 | 6 |
| L-P | PC-FOURIER8-GT | shadowsocks | G2 | False | 6 | 4 | 11 |
| L-P | PC-FOURIER8-GT | shadowsocks | G2 | True | 9 | 3 | 13 |
| L-P | PC-FOURIER8-GT | vless | G0 | False | 7 | 2 | 10 |
| L-P | PC-FOURIER8-GT | vless | G0 | True | 9 | 1 | 12 |
| L-P | PC-FOURIER8-GT | vless | G1 | True | 14 | 3 | 18 |
| L-P | PC-FOURIER8-GT | vless | G1 | False | 2 | 4 | 8 |
| L-P | PC-FOURIER8-GT | vless | G2 | False | 8 | 0 | 9 |
| L-P | PC-FOURIER8-GT | vless | G2 | True | 6 | 3 | 9 |
| L-P | PC-FOURIER8-GT | trojan | G0 | False | 6 | 1 | 8 |
| L-P | PC-FOURIER8-GT | trojan | G0 | True | 8 | 1 | 10 |
| L-P | PC-FOURIER8-GT | trojan | G1 | True | 19 | 0 | 21 |
| L-P | PC-FOURIER8-GT | trojan | G1 | False | 2 | 2 | 4 |
| L-P | PC-FOURIER8-GT | trojan | G2 | False | 3 | 2 | 6 |
| L-P | PC-FOURIER8-GT | trojan | G2 | True | 5 | 2 | 7 |
| L-P | PC-FOURIER8-GT | vmess | G0 | True | 8 | 2 | 11 |
| L-P | PC-FOURIER8-GT | vmess | G0 | False | 11 | 3 | 17 |
| L-P | PC-FOURIER8-GT | vmess | G1 | False | 3 | 1 | 5 |
| L-P | PC-FOURIER8-GT | vmess | G1 | True | 13 | 1 | 14 |
| L-P | PC-FOURIER8-GT | vmess | G2 | False | 8 | 1 | 10 |
| L-P | PC-FOURIER8-GT | vmess | G2 | True | 15 | 5 | 20 |
| L-P | RR | shadowsocks | G0 | False | 8 | 2 | 10 |
| L-P | RR | shadowsocks | G0 | True | 0 | 4 | 4 |
| L-P | RR | shadowsocks | G1 | True | 2 | 1 | 5 |
| L-P | RR | shadowsocks | G1 | False | 2 | 2 | 4 |
| L-P | RR | shadowsocks | G2 | False | 6 | 3 | 10 |
| L-P | RR | shadowsocks | G2 | True | 8 | 0 | 9 |
| L-P | RR | vless | G0 | False | 4 | 2 | 8 |
| L-P | RR | vless | G0 | True | 1 | 0 | 2 |
| L-P | RR | vless | G1 | True | 2 | 0 | 2 |
| L-P | RR | vless | G1 | False | 3 | 5 | 8 |
| L-P | RR | vless | G2 | False | 6 | 0 | 7 |
| L-P | RR | vless | G2 | True | 1 | 1 | 2 |
| L-P | RR | trojan | G0 | False | 6 | 0 | 6 |
| L-P | RR | trojan | G0 | True | 0 | 2 | 2 |
| L-P | RR | trojan | G1 | True | 1 | 0 | 2 |
| L-P | RR | trojan | G1 | False | 4 | 1 | 5 |
| L-P | RR | trojan | G2 | False | 4 | 3 | 8 |
| L-P | RR | trojan | G2 | True | 2 | 2 | 4 |
| L-P | RR | vmess | G0 | True | 1 | 2 | 4 |
| L-P | RR | vmess | G0 | False | 10 | 2 | 12 |
| L-P | RR | vmess | G1 | False | 1 | 2 | 3 |
| L-P | RR | vmess | G1 | True | 3 | 1 | 5 |
| L-P | RR | vmess | G2 | False | 10 | 1 | 11 |
| L-P | RR | vmess | G2 | True | 2 | 1 | 4 |
| L-P | S | shadowsocks | G0 | False | 1 | 0 | 3 |
| L-P | S | shadowsocks | G0 | True | 1 | 0 | 1 |
| L-P | S | shadowsocks | G1 | True | 3 | 1 | 5 |
| L-P | S | shadowsocks | G1 | False | 3 | 1 | 4 |
| L-P | S | shadowsocks | G2 | False | 1 | 2 | 3 |
| L-P | S | shadowsocks | G2 | True | 7 | 0 | 8 |
| L-P | S | vless | G0 | False | 1 | 0 | 3 |
| L-P | S | vless | G0 | True | 1 | 1 | 3 |
| L-P | S | vless | G1 | True | 0 | 0 | 0 |
| L-P | S | vless | G1 | False | 2 | 3 | 5 |
| L-P | S | vless | G2 | False | 3 | 0 | 3 |
| L-P | S | vless | G2 | True | 1 | 1 | 2 |
| L-P | S | trojan | G0 | False | 0 | 1 | 1 |
| L-P | S | trojan | G0 | True | 0 | 1 | 1 |
| L-P | S | trojan | G1 | True | 0 | 0 | 0 |
| L-P | S | trojan | G1 | False | 3 | 2 | 5 |
| L-P | S | trojan | G2 | False | 2 | 3 | 5 |
| L-P | S | trojan | G2 | True | 1 | 0 | 1 |
| L-P | S | vmess | G0 | True | 1 | 2 | 4 |
| L-P | S | vmess | G0 | False | 3 | 0 | 3 |
| L-P | S | vmess | G1 | False | 0 | 2 | 2 |
| L-P | S | vmess | G1 | True | 2 | 0 | 3 |
| L-P | S | vmess | G2 | False | 2 | 1 | 3 |
| L-P | S | vmess | G2 | True | 1 | 0 | 2 |
