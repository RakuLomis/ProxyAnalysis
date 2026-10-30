# PQ1完整结果分项表

日期：2026-10-19。所有表来自完整60角色冻结预测，不新增训练。分项差值为点估计；除主报告列明的四项比较外，不自动附带确认性显著性。

## shadowsocks 全部方法

| arm               |   F1_all |     F1_U |     F1_C |   accuracy |       CE |    Brier |
|:------------------|---------:|---------:|---------:|-----------:|---------:|---------:|
| H96-S             | 0.749149 | 0.660738 | 0.793354 |   0.755556 | 0.874065 | 0.380930 |
| H96-P-small       | 0.765109 | 0.716522 | 0.789403 |   0.769444 | 0.788722 | 0.342862 |
| H107-S            | 0.773122 | 0.671818 | 0.823773 |   0.783333 | 0.655926 | 0.323986 |
| Q71-E-S           | 0.781049 | 0.703643 | 0.819753 |   0.791667 | 0.909832 | 0.321484 |
| Q71-B-S           | 0.746137 | 0.677957 | 0.780228 |   0.755556 | 0.787238 | 0.353094 |
| Q131-S            | 0.768522 | 0.705567 | 0.799999 |   0.775000 | 0.924152 | 0.329692 |
| Q131-RawPre-small | 0.773508 | 0.703074 | 0.808725 |   0.780556 | 0.881508 | 0.326001 |
| Q131-P-small      | 0.781173 | 0.729866 | 0.806827 |   0.786111 | 0.847572 | 0.319115 |
| Q131-G-small      | 0.758874 | 0.693986 | 0.791318 |   0.766667 | 0.814997 | 0.348403 |

### shadowsocks U行概率指标

| arm               |     CE_U |   Brier_U |   accuracy_U |
|:------------------|---------:|----------:|-------------:|
| H96-S             | 1.453039 |  0.669340 |     0.550000 |
| H96-P-small       | 1.194478 |  0.534285 |     0.633333 |
| H107-S            | 1.109804 |  0.596300 |     0.558333 |
| Q71-E-S           | 1.863994 |  0.529012 |     0.658333 |
| Q71-B-S           | 1.245233 |  0.582213 |     0.583333 |
| Q131-S            | 1.953761 |  0.555933 |     0.625000 |
| Q131-RawPre-small | 1.858342 |  0.565211 |     0.625000 |
| Q131-P-small      | 1.737568 |  0.537009 |     0.658333 |
| Q131-G-small      | 1.531075 |  0.561613 |     0.616667 |

## vless 全部方法

| arm               |   F1_all |     F1_U |     F1_C |   accuracy |       CE |    Brier |
|:------------------|---------:|---------:|---------:|-----------:|---------:|---------:|
| H96-S             | 0.806377 | 0.810425 | 0.804353 |   0.805556 | 0.642466 | 0.293255 |
| H96-P-small       | 0.815818 | 0.814506 | 0.816473 |   0.813889 | 0.626141 | 0.286122 |
| H107-S            | 0.833826 | 0.829491 | 0.835993 |   0.833333 | 0.580302 | 0.248180 |
| Q71-E-S           | 0.822573 | 0.820499 | 0.823610 |   0.822222 | 0.610818 | 0.280727 |
| Q71-B-S           | 0.800133 | 0.784338 | 0.808031 |   0.800000 | 0.738400 | 0.306238 |
| Q131-S            | 0.819900 | 0.806513 | 0.826593 |   0.819444 | 0.571631 | 0.285759 |
| Q131-RawPre-small | 0.827561 | 0.820115 | 0.831284 |   0.827778 | 0.559927 | 0.278128 |
| Q131-P-small      | 0.839260 | 0.837959 | 0.839911 |   0.838889 | 0.567085 | 0.274204 |
| Q131-G-small      | 0.830228 | 0.818246 | 0.836218 |   0.830556 | 0.537909 | 0.270122 |

### vless U行概率指标

| arm               |     CE_U |   Brier_U |   accuracy_U |
|:------------------|---------:|----------:|-------------:|
| H96-S             | 0.781356 |  0.344601 |     0.775000 |
| H96-P-small       | 0.755536 |  0.323156 |     0.791667 |
| H107-S            | 0.754706 |  0.319989 |     0.800000 |
| Q71-E-S           | 0.826511 |  0.362589 |     0.783333 |
| Q71-B-S           | 0.823189 |  0.353201 |     0.750000 |
| Q131-S            | 0.748004 |  0.362672 |     0.766667 |
| Q131-RawPre-small | 0.729817 |  0.352501 |     0.783333 |
| Q131-P-small      | 0.744217 |  0.348494 |     0.800000 |
| Q131-G-small      | 0.702570 |  0.341596 |     0.775000 |

## trojan 全部方法

| arm               |   F1_all |     F1_U |     F1_C |   accuracy |       CE |    Brier |
|:------------------|---------:|---------:|---------:|-----------:|---------:|---------:|
| H96-S             | 0.868673 | 0.865599 | 0.870210 |   0.869444 | 0.396980 | 0.215725 |
| H96-P-small       | 0.877317 | 0.875343 | 0.878304 |   0.877778 | 0.394921 | 0.214494 |
| H107-S            | 0.925141 | 0.919153 | 0.928135 |   0.925000 | 0.235560 | 0.121064 |
| Q71-E-S           | 0.910521 | 0.910913 | 0.910324 |   0.911111 | 0.375393 | 0.165200 |
| Q71-B-S           | 0.840612 | 0.850033 | 0.835901 |   0.841667 | 0.624575 | 0.246251 |
| Q131-S            | 0.887782 | 0.892171 | 0.885588 |   0.888889 | 0.424713 | 0.163763 |
| Q131-RawPre-small | 0.890785 | 0.893686 | 0.889335 |   0.891667 | 0.420137 | 0.165524 |
| Q131-P-small      | 0.901663 | 0.910165 | 0.897412 |   0.902778 | 0.404808 | 0.158262 |
| Q131-G-small      | 0.893256 | 0.898226 | 0.890771 |   0.894444 | 0.418286 | 0.166464 |

### trojan U行概率指标

| arm               |     CE_U |   Brier_U |   accuracy_U |
|:------------------|---------:|----------:|-------------:|
| H96-S             | 0.490067 |  0.259932 |     0.841667 |
| H96-P-small       | 0.464646 |  0.248752 |     0.858333 |
| H107-S            | 0.313983 |  0.163865 |     0.900000 |
| Q71-E-S           | 0.413774 |  0.169609 |     0.908333 |
| Q71-B-S           | 0.748507 |  0.263853 |     0.833333 |
| Q131-S            | 0.520843 |  0.186989 |     0.875000 |
| Q131-RawPre-small | 0.517548 |  0.190374 |     0.883333 |
| Q131-P-small      | 0.489633 |  0.179761 |     0.900000 |
| Q131-G-small      | 0.510505 |  0.187657 |     0.891667 |

## vmess 全部方法

| arm               |   F1_all |     F1_U |     F1_C |   accuracy |       CE |    Brier |
|:------------------|---------:|---------:|---------:|-----------:|---------:|---------:|
| H96-S             | 0.794269 | 0.754071 | 0.814368 |   0.800000 | 0.786933 | 0.308556 |
| H96-P-small       | 0.812454 | 0.781354 | 0.828004 |   0.816667 | 0.752855 | 0.295766 |
| H107-S            | 0.853959 | 0.833428 | 0.864224 |   0.855556 | 0.497599 | 0.223573 |
| Q71-E-S           | 0.854309 | 0.847547 | 0.857690 |   0.855556 | 0.424177 | 0.215205 |
| Q71-B-S           | 0.828040 | 0.829460 | 0.827330 |   0.827778 | 0.651980 | 0.282397 |
| Q131-S            | 0.850774 | 0.860373 | 0.845975 |   0.850000 | 0.541257 | 0.236423 |
| Q131-RawPre-small | 0.858814 | 0.864815 | 0.855814 |   0.858333 | 0.540718 | 0.231924 |
| Q131-P-small      | 0.880923 | 0.888297 | 0.877236 |   0.880556 | 0.490579 | 0.210563 |
| Q131-G-small      | 0.853497 | 0.865546 | 0.847473 |   0.852778 | 0.529184 | 0.232280 |

### vmess U行概率指标

| arm               |     CE_U |   Brier_U |   accuracy_U |
|:------------------|---------:|----------:|-------------:|
| H96-S             | 1.077531 |  0.458591 |     0.691667 |
| H96-P-small       | 1.030728 |  0.426912 |     0.733333 |
| H107-S            | 0.681090 |  0.316736 |     0.800000 |
| Q71-E-S           | 0.508454 |  0.262607 |     0.825000 |
| Q71-B-S           | 0.710318 |  0.310705 |     0.808333 |
| Q131-S            | 0.633047 |  0.269537 |     0.825000 |
| Q131-RawPre-small | 0.642579 |  0.274041 |     0.825000 |
| Q131-P-small      | 0.585207 |  0.252098 |     0.858333 |
| Q131-G-small      | 0.625529 |  0.269197 |     0.833333 |

## 六业务完整U分项

### GitHub repository

| arm               |       F1 |   precision |   recall |
|:------------------|---------:|------------:|---------:|
| H96-S             | 0.845006 |    0.957540 | 0.775000 |
| H96-P-small       | 0.898089 |    0.959500 | 0.850000 |
| H107-S            | 0.881873 |    0.972953 | 0.825000 |
| Q71-E-S           | 0.941271 |    0.960317 | 0.925000 |
| Q71-B-S           | 0.924832 |    0.928502 | 0.925000 |
| Q131-S            | 0.939078 |    0.972470 | 0.912500 |
| Q131-RawPre-small | 0.948018 |    0.974206 | 0.925000 |
| Q131-P-small      | 0.948018 |    0.974206 | 0.925000 |
| Q131-G-small      | 0.939078 |    0.972470 | 0.912500 |

### YouTube search

| arm               |       F1 |   precision |   recall |
|:------------------|---------:|------------:|---------:|
| H96-S             | 0.823825 |    0.853869 | 0.800000 |
| H96-P-small       | 0.847215 |    0.859874 | 0.837500 |
| H107-S            | 0.872855 |    0.887387 | 0.862500 |
| Q71-E-S           | 0.795361 |    0.868505 | 0.737500 |
| Q71-B-S           | 0.779926 |    0.839137 | 0.737500 |
| Q131-S            | 0.785785 |    0.845588 | 0.737500 |
| Q131-RawPre-small | 0.799007 |    0.863257 | 0.750000 |
| Q131-P-small      | 0.806831 |    0.864891 | 0.762500 |
| Q131-G-small      | 0.799007 |    0.863257 | 0.750000 |

### Bing search

| arm               |       F1 |   precision |   recall |
|:------------------|---------:|------------:|---------:|
| H96-S             | 0.834043 |    0.889583 | 0.787500 |
| H96-P-small       | 0.808373 |    0.847643 | 0.775000 |
| H107-S            | 0.862640 |    0.904885 | 0.825000 |
| Q71-E-S           | 0.836515 |    0.839474 | 0.837500 |
| Q71-B-S           | 0.831312 |    0.898317 | 0.775000 |
| Q131-S            | 0.818658 |    0.857939 | 0.787500 |
| Q131-RawPre-small | 0.822888 |    0.841777 | 0.812500 |
| Q131-P-small      | 0.851908 |    0.885714 | 0.825000 |
| Q131-G-small      | 0.827595 |    0.850176 | 0.812500 |

### Wikipedia article

| arm               |       F1 |   precision |   recall |
|:------------------|---------:|------------:|---------:|
| H96-S             | 0.752053 |    0.865549 | 0.675000 |
| H96-P-small       | 0.752301 |    0.850553 | 0.687500 |
| H107-S            | 0.755840 |    0.884514 | 0.687500 |
| Q71-E-S           | 0.786457 |    0.896943 | 0.712500 |
| Q71-B-S           | 0.692384 |    0.835996 | 0.625000 |
| Q131-S            | 0.809361 |    0.942045 | 0.725000 |
| Q131-RawPre-small | 0.774961 |    0.955592 | 0.675000 |
| Q131-P-small      | 0.821947 |    0.917045 | 0.762500 |
| Q131-G-small      | 0.802130 |    0.959722 | 0.712500 |

### MDN document

| arm               |       F1 |   precision |   recall |
|:------------------|---------:|------------:|---------:|
| H96-S             | 0.569841 |    0.713521 | 0.487500 |
| H96-P-small       | 0.606028 |    0.731459 | 0.537500 |
| H107-S            | 0.698196 |    0.786916 | 0.637500 |
| Q71-E-S           | 0.831928 |    0.820466 | 0.850000 |
| Q71-B-S           | 0.787373 |    0.871034 | 0.725000 |
| Q131-S            | 0.815567 |    0.833020 | 0.800000 |
| Q131-RawPre-small | 0.837266 |    0.865093 | 0.812500 |
| Q131-P-small      | 0.858553 |    0.881944 | 0.837500 |
| Q131-G-small      | 0.823397 |    0.834868 | 0.812500 |

### YouTube video

| arm               |       F1 |   precision |   recall |
|:------------------|---------:|------------:|---------:|
| H96-S             | 0.811483 |    0.899812 | 0.762500 |
| H96-P-small       | 0.869583 |    0.907096 | 0.837500 |
| H107-S            | 0.809431 |    0.939286 | 0.750000 |
| Q71-E-S           | 0.732372 |    0.827851 | 0.700000 |
| Q71-B-S           | 0.696853 |    0.759633 | 0.675000 |
| Q131-S            | 0.728487 |    0.833320 | 0.675000 |
| Q131-RawPre-small | 0.740392 |    0.814002 | 0.700000 |
| Q131-P-small      | 0.762172 |    0.855804 | 0.712500 |
| Q131-G-small      | 0.722797 |    0.820249 | 0.675000 |

## 部署和遮蔽组的主比较点差

| target      | group   | reference         |   delta_F1_U |
|:------------|:--------|:------------------|-------------:|
| shadowsocks | G0      | H96-P-small       |     0.014850 |
| shadowsocks | G0      | Q131-S            |     0.046349 |
| shadowsocks | G0      | Q131-RawPre-small |     0.015647 |
| shadowsocks | G0      | Q131-G-small      |     0.046349 |
| shadowsocks | G1      | H96-P-small       |     0.001368 |
| shadowsocks | G1      | Q131-S            |    -0.010669 |
| shadowsocks | G1      | Q131-RawPre-small |     0.040323 |
| shadowsocks | G1      | Q131-G-small      |     0.014461 |
| shadowsocks | G2      | H96-P-small       |     0.023814 |
| shadowsocks | G2      | Q131-S            |     0.037215 |
| shadowsocks | G2      | Q131-RawPre-small |     0.024404 |
| shadowsocks | G2      | Q131-G-small      |     0.046830 |
| trojan      | G0      | H96-P-small       |    -0.014744 |
| trojan      | G0      | Q131-S            |     0.015520 |
| trojan      | G0      | Q131-RawPre-small |     0.000000 |
| trojan      | G0      | Q131-G-small      |     0.000000 |
| trojan      | G1      | H96-P-small       |     0.027564 |
| trojan      | G1      | Q131-S            |     0.025000 |
| trojan      | G1      | Q131-RawPre-small |     0.024437 |
| trojan      | G1      | Q131-G-small      |     0.010976 |
| trojan      | G2      | H96-P-small       |     0.091643 |
| trojan      | G2      | Q131-S            |     0.013462 |
| trojan      | G2      | Q131-RawPre-small |     0.025000 |
| trojan      | G2      | Q131-G-small      |     0.024841 |
| vless       | G0      | H96-P-small       |     0.003263 |
| vless       | G0      | Q131-S            |     0.010924 |
| vless       | G0      | Q131-RawPre-small |     0.000000 |
| vless       | G0      | Q131-G-small      |     0.000000 |
| vless       | G1      | H96-P-small       |     0.076100 |
| vless       | G1      | Q131-S            |     0.059022 |
| vless       | G1      | Q131-RawPre-small |     0.053917 |
| vless       | G1      | Q131-G-small      |     0.044504 |
| vless       | G2      | H96-P-small       |    -0.009006 |
| vless       | G2      | Q131-S            |     0.024390 |
| vless       | G2      | Q131-RawPre-small |    -0.000384 |
| vless       | G2      | Q131-G-small      |     0.014634 |
| vmess       | G0      | H96-P-small       |     0.015723 |
| vmess       | G0      | Q131-S            |    -0.012821 |
| vmess       | G0      | Q131-RawPre-small |     0.000000 |
| vmess       | G0      | Q131-G-small      |    -0.012821 |
| vmess       | G1      | H96-P-small       |     0.121329 |
| vmess       | G1      | Q131-S            |     0.018318 |
| vmess       | G1      | Q131-RawPre-small |     0.033333 |
| vmess       | G1      | Q131-G-small      |     0.018318 |
| vmess       | G2      | H96-P-small       |     0.183775 |
| vmess       | G2      | Q131-S            |     0.078273 |
| vmess       | G2      | Q131-RawPre-small |     0.037112 |
| vmess       | G2      | Q131-G-small      |     0.062753 |

## 错误翻转全部分项

all有1440角色行，U有480行，C有960行；不是这些数量的独立内容。CE_delta和Brier_delta为新P减参照，负数表示改善。

| reference         | status   | target      |   rows |   repaired |   added |   net_correct |   both_correct |   both_wrong |   CE_delta |   Brier_delta |
|:------------------|:---------|:------------|-------:|-----------:|--------:|--------------:|---------------:|-------------:|-----------:|--------------:|
| H96-P-small       | all      | all         |   1440 |        172 |     125 |            47 |           1055 |           88 |  -0.063148 |     -0.044275 |
| H96-P-small       | all      | shadowsocks |    360 |         53 |      47 |             6 |            230 |           30 |   0.058851 |     -0.023748 |
| H96-P-small       | all      | vless       |    360 |         38 |      29 |             9 |            264 |           29 |  -0.059056 |     -0.011918 |
| H96-P-small       | all      | trojan      |    360 |         31 |      22 |             9 |            294 |           13 |   0.009887 |     -0.056232 |
| H96-P-small       | all      | vmess       |    360 |         50 |      27 |            23 |            267 |           16 |  -0.262275 |     -0.085203 |
| H96-P-small       | U        | all         |    480 |         75 |      51 |            24 |            311 |           43 |   0.027809 |     -0.053936 |
| H96-P-small       | U        | shadowsocks |    120 |         24 |      21 |             3 |             55 |           20 |   0.543090 |      0.002724 |
| H96-P-small       | U        | vless       |    120 |         13 |      12 |             1 |             83 |           12 |  -0.011320 |      0.025339 |
| H96-P-small       | U        | trojan      |    120 |         12 |       7 |             5 |             96 |            5 |   0.024987 |     -0.068991 |
| H96-P-small       | U        | vmess       |    120 |         26 |      11 |            15 |             77 |            6 |  -0.445521 |     -0.174815 |
| H96-P-small       | C        | all         |    960 |         97 |      74 |            23 |            744 |           45 |  -0.108627 |     -0.039445 |
| H96-P-small       | C        | shadowsocks |    240 |         29 |      26 |             3 |            175 |           10 |  -0.183269 |     -0.036983 |
| H96-P-small       | C        | vless       |    240 |         25 |      17 |             8 |            181 |           17 |  -0.082923 |     -0.030546 |
| H96-P-small       | C        | trojan      |    240 |         19 |      15 |             4 |            198 |            8 |   0.002337 |     -0.049853 |
| H96-P-small       | C        | vmess       |    240 |         24 |      16 |             8 |            190 |           10 |  -0.170653 |     -0.040397 |
| Q131-S            | all      | all         |   1440 |         31 |       4 |            27 |           1196 |          209 |  -0.037927 |     -0.013373 |
| Q131-S            | all      | shadowsocks |    360 |          7 |       3 |             4 |            276 |           74 |  -0.076579 |     -0.010577 |
| Q131-S            | all      | vless       |    360 |          7 |       0 |             7 |            295 |           58 |  -0.004546 |     -0.011555 |
| Q131-S            | all      | trojan      |    360 |          5 |       0 |             5 |            320 |           35 |  -0.019906 |     -0.005501 |
| Q131-S            | all      | vmess       |    360 |         12 |       1 |            11 |            305 |           42 |  -0.050678 |     -0.025860 |
| Q131-S            | U        | all         |    480 |         18 |       3 |            15 |            368 |           91 |  -0.074757 |     -0.014442 |
| Q131-S            | U        | shadowsocks |    120 |          6 |       2 |             4 |             73 |           39 |  -0.216192 |     -0.018924 |
| Q131-S            | U        | vless       |    120 |          4 |       0 |             4 |             92 |           24 |  -0.003788 |     -0.014177 |
| Q131-S            | U        | trojan      |    120 |          3 |       0 |             3 |            105 |           12 |  -0.031210 |     -0.007228 |
| Q131-S            | U        | vmess       |    120 |          5 |       1 |             4 |             98 |           16 |  -0.047840 |     -0.017440 |
| Q131-S            | C        | all         |    960 |         13 |       1 |            12 |            828 |          118 |  -0.019512 |     -0.012839 |
| Q131-S            | C        | shadowsocks |    240 |          1 |       1 |             0 |            203 |           35 |  -0.006773 |     -0.006403 |
| Q131-S            | C        | vless       |    240 |          3 |       0 |             3 |            203 |           34 |  -0.004924 |     -0.010244 |
| Q131-S            | C        | trojan      |    240 |          2 |       0 |             2 |            215 |           23 |  -0.014254 |     -0.004638 |
| Q131-S            | C        | vmess       |    240 |          7 |       0 |             7 |            207 |           26 |  -0.052097 |     -0.030070 |
| Q131-RawPre-small | all      | all         |   1440 |         24 |       6 |            18 |           1203 |          207 |  -0.023062 |     -0.009859 |
| Q131-RawPre-small | all      | shadowsocks |    360 |          5 |       3 |             2 |            278 |           74 |  -0.033936 |     -0.006886 |
| Q131-RawPre-small | all      | vless       |    360 |          5 |       1 |             4 |            297 |           57 |   0.007158 |     -0.003924 |
| Q131-RawPre-small | all      | trojan      |    360 |          5 |       1 |             4 |            320 |           34 |  -0.015330 |     -0.007263 |
| Q131-RawPre-small | all      | vmess       |    360 |          9 |       1 |             8 |            308 |           42 |  -0.050139 |     -0.021362 |
| Q131-RawPre-small | U        | all         |    480 |         13 |       1 |            12 |            373 |           93 |  -0.047915 |     -0.016191 |
| Q131-RawPre-small | U        | shadowsocks |    120 |          4 |       0 |             4 |             75 |           41 |  -0.120773 |     -0.028202 |
| Q131-RawPre-small | U        | vless       |    120 |          2 |       0 |             2 |             94 |           24 |   0.014400 |     -0.004007 |
| Q131-RawPre-small | U        | trojan      |    120 |          2 |       0 |             2 |            106 |           12 |  -0.027915 |     -0.010613 |
| Q131-RawPre-small | U        | vmess       |    120 |          5 |       1 |             4 |             98 |           16 |  -0.057372 |     -0.021943 |
| Q131-RawPre-small | C        | all         |    960 |         11 |       5 |             6 |            830 |          114 |  -0.010635 |     -0.006692 |
| Q131-RawPre-small | C        | shadowsocks |    240 |          1 |       3 |            -2 |            203 |           33 |   0.009483 |      0.003772 |
| Q131-RawPre-small | C        | vless       |    240 |          3 |       1 |             2 |            203 |           33 |   0.003537 |     -0.003882 |
| Q131-RawPre-small | C        | trojan      |    240 |          3 |       1 |             2 |            214 |           22 |  -0.009037 |     -0.005588 |
| Q131-RawPre-small | C        | vmess       |    240 |          4 |       0 |             4 |            210 |           26 |  -0.046523 |     -0.021071 |
| Q131-G-small      | all      | all         |   1440 |         32 |       9 |            23 |           1195 |          204 |   0.002417 |     -0.013781 |
| Q131-G-small      | all      | shadowsocks |    360 |         13 |       6 |             7 |            270 |           71 |   0.032575 |     -0.029288 |
| Q131-G-small      | all      | vless       |    360 |          4 |       1 |             3 |            298 |           57 |   0.029176 |      0.004082 |
| Q131-G-small      | all      | trojan      |    360 |          4 |       1 |             3 |            321 |           34 |  -0.013478 |     -0.008202 |
| Q131-G-small      | all      | vmess       |    360 |         11 |       1 |            10 |            306 |           42 |  -0.038604 |     -0.021717 |
| Q131-G-small      | U        | all         |    480 |         16 |       4 |            12 |            370 |           90 |   0.046737 |     -0.010675 |
| Q131-G-small      | U        | shadowsocks |    120 |          8 |       3 |             5 |             71 |           38 |   0.206493 |     -0.024604 |
| Q131-G-small      | U        | vless       |    120 |          3 |       0 |             3 |             93 |           24 |   0.041646 |      0.006898 |
| Q131-G-small      | U        | trojan      |    120 |          1 |       0 |             1 |            107 |           12 |  -0.020871 |     -0.007896 |
| Q131-G-small      | U        | vmess       |    120 |          4 |       1 |             3 |             99 |           16 |  -0.040322 |     -0.017099 |
| Q131-G-small      | C        | all         |    960 |         16 |       5 |            11 |            825 |          114 |  -0.019742 |     -0.015334 |
| Q131-G-small      | C        | shadowsocks |    240 |          5 |       3 |             2 |            199 |           33 |  -0.054384 |     -0.031631 |
| Q131-G-small      | C        | vless       |    240 |          1 |       1 |             0 |            205 |           33 |   0.022941 |      0.002674 |
| Q131-G-small      | C        | trojan      |    240 |          3 |       1 |             2 |            214 |           22 |  -0.009781 |     -0.008355 |
| Q131-G-small      | C        | vmess       |    240 |          7 |       0 |             7 |            207 |           26 |  -0.037746 |     -0.024026 |

## 置信度和损失转移

| reference         | status   | transition   |   rows |   confidence_P |   confidence_reference |     CE_P |   CE_reference |   CE_delta |   Brier_delta |
|:------------------|:---------|:-------------|-------:|---------------:|-----------------------:|---------:|---------------:|-----------:|--------------:|
| H96-P-small       | C        | added        |     74 |       0.711105 |               0.839011 | 2.506446 |       0.201347 |   2.305099 |      1.174927 |
| H96-P-small       | C        | both_correct |    744 |       0.915219 |               0.891637 | 0.098586 |       0.130555 |  -0.031968 |     -0.018039 |
| H96-P-small       | C        | both_wrong   |     45 |       0.716429 |               0.759578 | 2.774585 |       3.780173 |  -1.005589 |     -0.126910 |
| H96-P-small       | C        | repaired     |     97 |       0.823368 |               0.690143 | 0.217932 |       2.339821 |  -2.121889 |     -1.089484 |
| H96-P-small       | U        | added        |     51 |       0.745219 |               0.779875 | 2.836990 |       0.292000 |   2.544990 |      1.253091 |
| H96-P-small       | U        | both_correct |    311 |       0.898868 |               0.871002 | 0.121057 |       0.161714 |  -0.040657 |     -0.026664 |
| H96-P-small       | U        | both_wrong   |     43 |       0.788425 |               0.724538 | 5.223892 |       3.924905 |   1.298988 |      0.108222 |
| H96-P-small       | U        | repaired     |     75 |       0.789510 |               0.703352 | 0.264432 |       2.393208 |  -2.128777 |     -1.148772 |
| Q131-S            | C        | added        |      1 |       0.449576 |               0.419599 | 0.959915 |       0.868456 |   0.091459 |      0.076859 |
| Q131-S            | C        | both_correct |    828 |       0.909655 |               0.908836 | 0.105355 |       0.107333 |  -0.001979 |     -0.001991 |
| Q131-S            | C        | both_wrong   |    118 |       0.715352 |               0.729835 | 2.621809 |       2.696054 |  -0.074246 |     -0.031593 |
| Q131-S            | C        | repaired     |     13 |       0.584298 |               0.597015 | 0.558000 |       1.205984 |  -0.647984 |     -0.540404 |
| Q131-S            | U        | added        |      3 |       0.524466 |               0.487869 | 1.185791 |       0.717734 |   0.468057 |      0.334808 |
| Q131-S            | U        | both_correct |    368 |       0.894670 |               0.894222 | 0.123840 |       0.124609 |  -0.000770 |     -0.000768 |
| Q131-S            | U        | both_wrong   |     91 |       0.772913 |               0.777607 | 4.019302 |       4.357281 |  -0.337979 |     -0.026449 |
| Q131-S            | U        | repaired     |     18 |       0.529021 |               0.504790 | 0.661567 |       1.008697 |  -0.347130 |     -0.291512 |
| Q131-RawPre-small | C        | added        |      5 |       0.517531 |               0.461719 | 1.086929 |       0.787872 |   0.299057 |      0.251580 |
| Q131-RawPre-small | C        | both_correct |    830 |       0.908939 |               0.905864 | 0.106400 |       0.110976 |  -0.004576 |     -0.003244 |
| Q131-RawPre-small | C        | both_wrong   |    114 |       0.721697 |               0.727365 | 2.674550 |       2.690867 |  -0.016317 |     -0.001028 |
| Q131-RawPre-small | C        | repaired     |     11 |       0.579155 |               0.586521 | 0.561395 |       1.111089 |  -0.549693 |     -0.442940 |
| Q131-RawPre-small | U        | added        |      1 |       0.477053 |               0.475381 | 0.784998 |       0.743639 |   0.041359 |      0.041930 |
| Q131-RawPre-small | U        | both_correct |    373 |       0.890106 |               0.884403 | 0.130649 |       0.138882 |  -0.008233 |     -0.005366 |
| Q131-RawPre-small | U        | both_wrong   |     93 |       0.768080 |               0.776778 | 3.962676 |       4.126375 |  -0.163698 |     -0.018821 |
| Q131-RawPre-small | U        | repaired     |     13 |       0.519360 |               0.536961 | 0.673021 |       1.038077 |  -0.365056 |     -0.312454 |
| Q131-G-small      | C        | added        |      5 |       0.471044 |               0.467311 | 1.206621 |       0.769088 |   0.437533 |      0.318574 |
| Q131-G-small      | C        | both_correct |    825 |       0.910287 |               0.907477 | 0.104687 |       0.109637 |  -0.004950 |     -0.003812 |
| Q131-G-small      | C        | both_wrong   |    114 |       0.723736 |               0.750067 | 2.669300 |       2.748312 |  -0.079012 |     -0.055528 |
| Q131-G-small      | C        | repaired     |     16 |       0.612701 |               0.545799 | 0.507543 |       1.010620 |  -0.503076 |     -0.427428 |
| Q131-G-small      | U        | added        |      4 |       0.556274 |               0.615152 | 1.005916 |       0.502703 |   0.503213 |      0.430028 |
| Q131-G-small      | U        | both_correct |    370 |       0.892624 |               0.891184 | 0.126562 |       0.128915 |  -0.002353 |     -0.000837 |
| Q131-G-small      | U        | both_wrong   |     90 |       0.774260 |               0.775398 | 4.058780 |       3.745481 |   0.313299 |     -0.013475 |
| Q131-G-small      | U        | repaired     |     16 |       0.530643 |               0.504786 | 0.665819 |       1.097418 |  -0.431600 |     -0.332604 |

## 每内容U错误翻转相对 H96-P-small

每内容16次访问暴露。净正确数不等于宏F1贡献。

| reference   | content_id                                                         | business          |   repaired |   added |   CE_delta |   net_correct |
|:------------|:-------------------------------------------------------------------|:------------------|-----------:|--------:|-----------:|--------------:|
| H96-P-small | https://developer.mozilla.org/en-US/docs/Web/HTTP                  | MDN document      |          7 |       0 |  -1.297605 |             7 |
| H96-P-small | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview  | MDN document      |          6 |       0 |  -1.139490 |             6 |
| H96-P-small | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies   | MDN document      |          5 |       0 |  -0.467651 |             5 |
| H96-P-small | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching   | MDN document      |          5 |       1 |  -1.179290 |             4 |
| H96-P-small | https://en.wikipedia.org/wiki/Transport_Layer_Security             | Wikipedia article |          4 |       0 |  -1.022867 |             4 |
| H96-P-small | https://en.wikipedia.org/wiki/Transmission_Control_Protocol        | Wikipedia article |          4 |       1 |  -0.468442 |             3 |
| H96-P-small | https://www.bing.com/search?q=beginner+guitar+chords               | Bing search       |          5 |       2 |  -0.633500 |             3 |
| H96-P-small | https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API         | MDN document      |          4 |       2 |  -0.278650 |             2 |
| H96-P-small | https://en.wikipedia.org/wiki/Computer_network                     | Wikipedia article |          3 |       1 |  -0.003910 |             2 |
| H96-P-small | https://github.com/numpy/numpy                                     | GitHub repository |          4 |       2 |  -0.563310 |             2 |
| H96-P-small | https://github.com/scikit-learn/scikit-learn                       | GitHub repository |          2 |       0 |  -0.168365 |             2 |
| H96-P-small | https://www.bing.com/search?q=indoor+plant+care                    | Bing search       |          2 |       0 |  -0.103604 |             2 |
| H96-P-small | youtube_video:R6MlUcmOul8                                          | YouTube video     |          3 |       1 |  -0.089029 |             2 |
| H96-P-small | https://en.wikipedia.org/wiki/Domain_Name_System                   | Wikipedia article |          2 |       1 |  -0.157559 |             1 |
| H96-P-small | https://github.com/RakuLomis/TrafficTracer                         | GitHub repository |          1 |       0 |  -0.086163 |             1 |
| H96-P-small | https://github.com/pallets/flask                                   | GitHub repository |          2 |       1 |  -0.807090 |             1 |
| H96-P-small | https://github.com/python/cpython                                  | GitHub repository |          0 |       0 |  -0.081348 |             0 |
| H96-P-small | https://www.bing.com/search?q=solar+system+facts                   | Bing search       |          4 |       4 |   2.996626 |             0 |
| H96-P-small | https://www.bing.com/search?q=sourdough+bread+recipe               | Bing search       |          2 |       2 |   1.863184 |             0 |
| H96-P-small | https://www.youtube.com/results?search_query=bicycle+maintenance   | YouTube search    |          4 |       4 |   0.441655 |             0 |
| H96-P-small | https://www.youtube.com/results?search_query=bread+baking          | YouTube search    |          0 |       0 |  -0.012948 |             0 |
| H96-P-small | https://www.youtube.com/results?search_query=piano+practice        | YouTube search    |          1 |       1 |  -0.057298 |             0 |
| H96-P-small | https://www.bing.com/search?q=network+traffic+analysis             | Bing search       |          1 |       2 |  -0.208788 |            -1 |
| H96-P-small | https://www.youtube.com/results?search_query=astronomy+documentary | YouTube search    |          1 |       2 |   0.453965 |            -1 |
| H96-P-small | youtube_video:aircAruvnKk                                          | YouTube video     |          2 |       3 |   0.335821 |            -1 |
| H96-P-small | youtube_video:aqz-KE-bpKQ                                          | YouTube video     |          1 |       2 |   0.026308 |            -1 |
| H96-P-small | https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol          | Wikipedia article |          0 |       4 |   0.240252 |            -4 |
| H96-P-small | https://www.youtube.com/results?search_query=watercolor+tutorial   | YouTube search    |          0 |       5 |   1.979160 |            -5 |
| H96-P-small | youtube_video:eRsGyueVLvQ                                          | YouTube video     |          0 |       5 |   0.738089 |            -5 |
| H96-P-small | youtube_video:sAWK0mgrMp4                                          | YouTube video     |          0 |       5 |   0.586123 |            -5 |

## 每内容U错误翻转相对 Q131-G-small

每内容16次访问暴露。净正确数不等于宏F1贡献。

| reference    | content_id                                                         | business          |   repaired |   added |   CE_delta |   net_correct |
|:-------------|:-------------------------------------------------------------------|:------------------|-----------:|--------:|-----------:|--------------:|
| Q131-G-small | https://en.wikipedia.org/wiki/Computer_network                     | Wikipedia article |          2 |       0 |   0.031422 |             2 |
| Q131-G-small | https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API         | MDN document      |          1 |       0 |  -0.083346 |             1 |
| Q131-G-small | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies   | MDN document      |          1 |       0 |   0.043384 |             1 |
| Q131-G-small | https://en.wikipedia.org/wiki/Transmission_Control_Protocol        | Wikipedia article |          1 |       0 |   0.055606 |             1 |
| Q131-G-small | https://en.wikipedia.org/wiki/Transport_Layer_Security             | Wikipedia article |          1 |       0 |   0.023132 |             1 |
| Q131-G-small | https://github.com/RakuLomis/TrafficTracer                         | GitHub repository |          1 |       0 |  -0.055824 |             1 |
| Q131-G-small | https://github.com/pallets/flask                                   | GitHub repository |          1 |       0 |  -0.243252 |             1 |
| Q131-G-small | https://www.bing.com/search?q=indoor+plant+care                    | Bing search       |          1 |       0 |  -0.028841 |             1 |
| Q131-G-small | https://www.youtube.com/results?search_query=watercolor+tutorial   | YouTube search    |          1 |       0 |   0.039647 |             1 |
| Q131-G-small | youtube_video:R6MlUcmOul8                                          | YouTube video     |          1 |       0 |  -0.211708 |             1 |
| Q131-G-small | youtube_video:aqz-KE-bpKQ                                          | YouTube video     |          1 |       0 |  -0.308874 |             1 |
| Q131-G-small | youtube_video:eRsGyueVLvQ                                          | YouTube video     |          1 |       0 |  -0.249052 |             1 |
| Q131-G-small | https://developer.mozilla.org/en-US/docs/Web/HTTP                  | MDN document      |          0 |       0 |   0.032646 |             0 |
| Q131-G-small | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching   | MDN document      |          0 |       0 |  -0.020779 |             0 |
| Q131-G-small | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview  | MDN document      |          1 |       1 |   0.019876 |             0 |
| Q131-G-small | https://en.wikipedia.org/wiki/Domain_Name_System                   | Wikipedia article |          0 |       0 |  -0.048971 |             0 |
| Q131-G-small | https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol          | Wikipedia article |          1 |       1 |  -0.009873 |             0 |
| Q131-G-small | https://github.com/python/cpython                                  | GitHub repository |          0 |       0 |  -0.005467 |             0 |
| Q131-G-small | https://github.com/scikit-learn/scikit-learn                       | GitHub repository |          0 |       0 |   0.001606 |             0 |
| Q131-G-small | https://www.bing.com/search?q=beginner+guitar+chords               | Bing search       |          0 |       0 |  -0.046226 |             0 |
| Q131-G-small | https://www.bing.com/search?q=network+traffic+analysis             | Bing search       |          0 |       0 |   0.088871 |             0 |
| Q131-G-small | https://www.bing.com/search?q=solar+system+facts                   | Bing search       |          1 |       1 |   0.947585 |             0 |
| Q131-G-small | https://www.bing.com/search?q=sourdough+bread+recipe               | Bing search       |          0 |       0 |   1.718197 |             0 |
| Q131-G-small | https://www.youtube.com/results?search_query=astronomy+documentary | YouTube search    |          0 |       0 |  -0.094472 |             0 |
| Q131-G-small | https://www.youtube.com/results?search_query=bicycle+maintenance   | YouTube search    |          0 |       0 |   0.061099 |             0 |
| Q131-G-small | https://www.youtube.com/results?search_query=bread+baking          | YouTube search    |          0 |       0 |  -0.012647 |             0 |
| Q131-G-small | https://www.youtube.com/results?search_query=piano+practice        | YouTube search    |          0 |       0 |  -0.009287 |             0 |
| Q131-G-small | youtube_video:aircAruvnKk                                          | YouTube video     |          0 |       0 |   0.108831 |             0 |
| Q131-G-small | youtube_video:sAWK0mgrMp4                                          | YouTube video     |          0 |       0 |  -0.308816 |             0 |
| Q131-G-small | https://github.com/numpy/numpy                                     | GitHub repository |          0 |       1 |  -0.032370 |            -1 |

## 每内容U错误翻转相对 Q131-RawPre-small

每内容16次访问暴露。净正确数不等于宏F1贡献。

| reference         | content_id                                                         | business          |   repaired |   added |   CE_delta |   net_correct |
|:------------------|:-------------------------------------------------------------------|:------------------|-----------:|--------:|-----------:|--------------:|
| Q131-RawPre-small | https://en.wikipedia.org/wiki/Computer_network                     | Wikipedia article |          3 |       0 |  -0.089080 |             3 |
| Q131-RawPre-small | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies   | MDN document      |          2 |       0 |  -0.090850 |             2 |
| Q131-RawPre-small | https://en.wikipedia.org/wiki/Domain_Name_System                   | Wikipedia article |          2 |       0 |  -0.029576 |             2 |
| Q131-RawPre-small | https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API         | MDN document      |          1 |       0 |  -0.183813 |             1 |
| Q131-RawPre-small | https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol          | Wikipedia article |          1 |       0 |   0.003508 |             1 |
| Q131-RawPre-small | https://en.wikipedia.org/wiki/Transport_Layer_Security             | Wikipedia article |          1 |       0 |   0.010531 |             1 |
| Q131-RawPre-small | https://www.bing.com/search?q=solar+system+facts                   | Bing search       |          1 |       0 |  -0.226000 |             1 |
| Q131-RawPre-small | https://www.youtube.com/results?search_query=watercolor+tutorial   | YouTube search    |          1 |       0 |  -0.070647 |             1 |
| Q131-RawPre-small | youtube_video:eRsGyueVLvQ                                          | YouTube video     |          1 |       0 |  -0.161176 |             1 |
| Q131-RawPre-small | https://developer.mozilla.org/en-US/docs/Web/HTTP                  | MDN document      |          0 |       0 |   0.001559 |             0 |
| Q131-RawPre-small | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview  | MDN document      |          0 |       0 |   0.012781 |             0 |
| Q131-RawPre-small | https://en.wikipedia.org/wiki/Transmission_Control_Protocol        | Wikipedia article |          0 |       0 |   0.041890 |             0 |
| Q131-RawPre-small | https://github.com/RakuLomis/TrafficTracer                         | GitHub repository |          0 |       0 |  -0.012497 |             0 |
| Q131-RawPre-small | https://github.com/numpy/numpy                                     | GitHub repository |          0 |       0 |  -0.026058 |             0 |
| Q131-RawPre-small | https://github.com/pallets/flask                                   | GitHub repository |          0 |       0 |   0.009717 |             0 |
| Q131-RawPre-small | https://github.com/python/cpython                                  | GitHub repository |          0 |       0 |  -0.010206 |             0 |
| Q131-RawPre-small | https://github.com/scikit-learn/scikit-learn                       | GitHub repository |          0 |       0 |  -0.031019 |             0 |
| Q131-RawPre-small | https://www.bing.com/search?q=beginner+guitar+chords               | Bing search       |          0 |       0 |  -0.148326 |             0 |
| Q131-RawPre-small | https://www.bing.com/search?q=indoor+plant+care                    | Bing search       |          0 |       0 |  -0.017199 |             0 |
| Q131-RawPre-small | https://www.bing.com/search?q=network+traffic+analysis             | Bing search       |          0 |       0 |   0.069766 |             0 |
| Q131-RawPre-small | https://www.bing.com/search?q=sourdough+bread+recipe               | Bing search       |          0 |       0 |  -0.107508 |             0 |
| Q131-RawPre-small | https://www.youtube.com/results?search_query=astronomy+documentary | YouTube search    |          0 |       0 |  -0.149567 |             0 |
| Q131-RawPre-small | https://www.youtube.com/results?search_query=bicycle+maintenance   | YouTube search    |          0 |       0 |   0.065369 |             0 |
| Q131-RawPre-small | https://www.youtube.com/results?search_query=bread+baking          | YouTube search    |          0 |       0 |   0.004460 |             0 |
| Q131-RawPre-small | https://www.youtube.com/results?search_query=piano+practice        | YouTube search    |          0 |       0 |   0.000603 |             0 |
| Q131-RawPre-small | youtube_video:R6MlUcmOul8                                          | YouTube video     |          0 |       0 |  -0.062722 |             0 |
| Q131-RawPre-small | youtube_video:aircAruvnKk                                          | YouTube video     |          0 |       0 |   0.015585 |             0 |
| Q131-RawPre-small | youtube_video:aqz-KE-bpKQ                                          | YouTube video     |          0 |       0 |  -0.142510 |             0 |
| Q131-RawPre-small | youtube_video:sAWK0mgrMp4                                          | YouTube video     |          0 |       0 |  -0.057194 |             0 |
| Q131-RawPre-small | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching   | MDN document      |          0 |       1 |  -0.057274 |            -1 |

## 每内容U错误翻转相对 Q131-S

每内容16次访问暴露。净正确数不等于宏F1贡献。

| reference   | content_id                                                         | business          |   repaired |   added |   CE_delta |   net_correct |
|:------------|:-------------------------------------------------------------------|:------------------|-----------:|--------:|-----------:|--------------:|
| Q131-S      | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies   | MDN document      |          2 |       0 |  -0.012417 |             2 |
| Q131-S      | https://en.wikipedia.org/wiki/Computer_network                     | Wikipedia article |          2 |       0 |  -0.057389 |             2 |
| Q131-S      | https://www.bing.com/search?q=solar+system+facts                   | Bing search       |          2 |       0 |  -0.450583 |             2 |
| Q131-S      | youtube_video:sAWK0mgrMp4                                          | YouTube video     |          2 |       0 |  -0.237766 |             2 |
| Q131-S      | https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API         | MDN document      |          1 |       0 |  -0.094299 |             1 |
| Q131-S      | https://en.wikipedia.org/wiki/Transmission_Control_Protocol        | Wikipedia article |          1 |       0 |   0.033078 |             1 |
| Q131-S      | https://github.com/RakuLomis/TrafficTracer                         | GitHub repository |          1 |       0 |  -0.101452 |             1 |
| Q131-S      | https://github.com/pallets/flask                                   | GitHub repository |          1 |       0 |  -0.010248 |             1 |
| Q131-S      | https://www.bing.com/search?q=beginner+guitar+chords               | Bing search       |          1 |       0 |  -0.086332 |             1 |
| Q131-S      | https://www.youtube.com/results?search_query=bicycle+maintenance   | YouTube search    |          1 |       0 |   0.054145 |             1 |
| Q131-S      | https://www.youtube.com/results?search_query=watercolor+tutorial   | YouTube search    |          1 |       0 |  -0.121166 |             1 |
| Q131-S      | youtube_video:eRsGyueVLvQ                                          | YouTube video     |          1 |       0 |  -0.462874 |             1 |
| Q131-S      | https://developer.mozilla.org/en-US/docs/Web/HTTP                  | MDN document      |          0 |       0 |   0.023147 |             0 |
| Q131-S      | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching   | MDN document      |          0 |       0 |  -0.087602 |             0 |
| Q131-S      | https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview  | MDN document      |          1 |       1 |   0.077454 |             0 |
| Q131-S      | https://en.wikipedia.org/wiki/Domain_Name_System                   | Wikipedia article |          0 |       0 |  -0.021536 |             0 |
| Q131-S      | https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol          | Wikipedia article |          1 |       1 |   0.042619 |             0 |
| Q131-S      | https://en.wikipedia.org/wiki/Transport_Layer_Security             | Wikipedia article |          0 |       0 |   0.006685 |             0 |
| Q131-S      | https://github.com/python/cpython                                  | GitHub repository |          0 |       0 |  -0.008585 |             0 |
| Q131-S      | https://github.com/scikit-learn/scikit-learn                       | GitHub repository |          0 |       0 |  -0.023051 |             0 |
| Q131-S      | https://www.bing.com/search?q=indoor+plant+care                    | Bing search       |          0 |       0 |   0.000524 |             0 |
| Q131-S      | https://www.bing.com/search?q=network+traffic+analysis             | Bing search       |          0 |       0 |   0.038909 |             0 |
| Q131-S      | https://www.bing.com/search?q=sourdough+bread+recipe               | Bing search       |          0 |       0 |  -0.289848 |             0 |
| Q131-S      | https://www.youtube.com/results?search_query=astronomy+documentary | YouTube search    |          0 |       0 |  -0.157975 |             0 |
| Q131-S      | https://www.youtube.com/results?search_query=bread+baking          | YouTube search    |          0 |       0 |   0.014634 |             0 |
| Q131-S      | https://www.youtube.com/results?search_query=piano+practice        | YouTube search    |          0 |       0 |  -0.006521 |             0 |
| Q131-S      | youtube_video:R6MlUcmOul8                                          | YouTube video     |          0 |       0 |  -0.124795 |             0 |
| Q131-S      | youtube_video:aircAruvnKk                                          | YouTube video     |          0 |       0 |   0.002071 |             0 |
| Q131-S      | youtube_video:aqz-KE-bpKQ                                          | YouTube video     |          0 |       0 |  -0.173252 |             0 |
| Q131-S      | https://github.com/numpy/numpy                                     | GitHub repository |          0 |       1 |  -0.008296 |            -1 |

## 极端CE案例

| role_id                      | target      | content_id                                                       | truth                            | prediction                           |      CE_P |   true_probability |   confidence |   CE_delta_old |   max_abs_standardized | largest_standardized_feature   |   outside_training_post_coordinate_ranges |   wrong_minus_true_logit |   bias_contribution |   CE_H96-P-small |   CE_Q131-G-small |   CE_Q131-S |
|:-----------------------------|:------------|:-----------------------------------------------------------------|:---------------------------------|:-------------------------------------|----------:|-------------------:|-------------:|---------------:|-----------------------:|:-------------------------------|------------------------------------------:|-------------------------:|--------------------:|-----------------:|------------------:|------------:|
| main/f3/shadowsocks/G1/outer | shadowsocks | https://www.bing.com/search?q=solar+system+facts                 | bing.com::search_results_view    | youtube.com::video_playback          | 45.015989 |           0.000000 |     0.999199 |      43.448056 |              42.304556 | equal:W_down:p50               |                                        10 |                45.015188 |           -0.963517 |         1.567933 |         30.582725 |   52.107149 |
| main/f0/shadowsocks/G1/outer | shadowsocks | https://www.bing.com/search?q=sourdough+bread+recipe             | bing.com::search_results_view    | youtube.com::video_playback          | 42.080345 |           0.000000 |     1.000000 |      29.497455 |              42.491216 | equal:W_down:p50               |                                        56 |                42.080344 |           -0.711051 |        12.582890 |         15.131898 |   45.481315 |
| main/f4/trojan/G0/outer      | trojan      | https://www.youtube.com/results?search_query=watercolor+tutorial | youtube.com::search_results_view | youtube.com::video_playback          | 10.781469 |           0.000021 |     0.597437 |       8.232869 |               5.705128 | byte:U_up:p50                  |                                         4 |                10.266362 |            0.459142 |         2.548599 |         12.046002 |   12.270504 |
| main/f3/trojan/G2/outer      | trojan      | youtube_video:sAWK0mgrMp4                                        | youtube.com::video_playback      | youtube.com::search_results_view     |  8.649224 |           0.000175 |     0.943153 |       5.966003 |               3.849803 | byte:U_up:p75                  |                                         0 |                 8.590698 |            1.473027 |         2.683221 |          8.981970 |    9.504210 |
| main/f4/vmess/G1/outer       | vmess       | https://www.bing.com/search?q=network+traffic+analysis           | bing.com::search_results_view    | youtube.com::search_results_view     |  6.044185 |           0.002372 |     0.975381 |       5.957267 |               2.256670 | equal:U_up:p75                 |                                         0 |                 6.019257 |           -0.346786 |         0.086918 |          5.423006 |    5.547405 |
| main/f2/trojan/G0/outer      | trojan      | https://www.youtube.com/results?search_query=bicycle+maintenance | youtube.com::search_results_view | bing.com::search_results_view        |  5.804901 |           0.003013 |     0.579611 |       5.679865 |               6.018088 | byte:W_up:p90                  |                                         3 |                 5.259503 |            1.297946 |         0.125037 |          5.576992 |    5.803252 |
| main/f0/shadowsocks/G1/outer | shadowsocks | https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol        | wikipedia.org::article_view      | developer.mozilla.org::document_view |  6.002789 |           0.002472 |     0.782025 |       5.659739 |               2.424223 | equal:U_down:p10               |                                         0 |                 5.756920 |           -0.287960 |         0.343051 |          5.904116 |    5.529798 |
| main/f0/vless/G2/outer       | vless       | youtube_video:aircAruvnKk                                        | youtube.com::video_playback      | bing.com::search_results_view        |  4.974411 |           0.006913 |     0.936456 |       4.945599 |               4.432744 | byte:W_up:p75                  |                                         5 |                 4.908759 |            3.034288 |         0.028812 |          3.668402 |    4.270122 |

## 零方向分位数案例

| content_id                                           | role_id                      |   F |   zero_U_down_fraction |   zero_W_down_fraction |   zero_U_down_connections |   training_zero_U_down_fraction_max |   equal_log1p_U_down_p50 |   byte_log1p_U_down_p50 |   training_equal_log1p_U_down_p50_min |      CE_P |    CE_old |
|:-----------------------------------------------------|:-----------------------------|----:|-----------------------:|-----------------------:|--------------------------:|------------------------------------:|-------------------------:|------------------------:|--------------------------------------:|----------:|----------:|
| https://www.bing.com/search?q=solar+system+facts     | main/f3/shadowsocks/G1/outer |  54 |               0.537037 |               0.537037 |                        29 |                            0.442623 |                 0.000000 |               13.224237 |                              8.420462 | 45.015989 |  1.567933 |
| https://www.bing.com/search?q=sourdough+bread+recipe | main/f0/shadowsocks/G1/outer |  58 |               0.637931 |               0.637931 |                        37 |                            0.442623 |                 0.000000 |               12.130228 |                              8.420462 | 42.080345 | 12.582890 |

## shadowsocks 源内选择分布

| representation   |        t |   roles |
|:-----------------|---------:|--------:|
| H107             | 4.000000 |      15 |
| Q131             | 4.000000 |      15 |
| Q71-B            | 4.000000 |      15 |
| Q71-E            | 4.000000 |      15 |

## vless 源内选择分布

| representation   |        t |   roles |
|:-----------------|---------:|--------:|
| H107             | 4.000000 |      15 |
| Q131             | 1.000000 |       4 |
| Q131             | 4.000000 |      11 |
| Q71-B            | 4.000000 |      15 |
| Q71-E            | 0.250000 |       2 |
| Q71-E            | 1.000000 |       5 |
| Q71-E            | 4.000000 |       8 |

## trojan 源内选择分布

| representation   |        t |   roles |
|:-----------------|---------:|--------:|
| H107             | 4.000000 |      15 |
| Q131             | 4.000000 |      15 |
| Q71-B            | 4.000000 |      15 |
| Q71-E            | 4.000000 |      15 |

## vmess 源内选择分布

| representation   |        t |   roles |
|:-----------------|---------:|--------:|
| H107             | 4.000000 |      15 |
| Q131             | 4.000000 |      15 |
| Q71-B            | 4.000000 |      15 |
| Q71-E            | 4.000000 |      15 |

## 12个主候选完整六类混淆矩阵

每个部署与遮蔽合并五折，120访问。行是真类、列为预测；业务顺序固定为Bing、MDN、GitHub、Wikipedia、YouTube搜索、YouTube视频。主F1_U来自这些完整六类矩阵，而不是U行单独汇总矩阵。

### shadowsocks G0

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     20 |     0 |        0 |           0 |           0 |          0 |
| MDN       |      1 |    16 |        0 |           3 |           0 |          0 |
| GitHub    |      0 |     0 |       17 |           0 |           1 |          2 |
| Wikipedia |      0 |     7 |        0 |          13 |           0 |          0 |
| YT-search |      0 |     0 |        0 |           1 |          16 |          3 |
| YT-video  |      1 |     0 |        1 |           0 |           1 |         17 |

### shadowsocks G1

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     15 |     0 |        0 |           0 |           0 |          5 |
| MDN       |      2 |    16 |        0 |           2 |           0 |          0 |
| GitHub    |      0 |     0 |       19 |           0 |           0 |          1 |
| Wikipedia |      0 |    10 |        0 |           9 |           0 |          1 |
| YT-search |      0 |     0 |        0 |           0 |          17 |          3 |
| YT-video  |      1 |     0 |        0 |           0 |           2 |         17 |

### shadowsocks G2

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     18 |     0 |        1 |           1 |           0 |          0 |
| MDN       |      1 |    15 |        0 |           4 |           0 |          0 |
| GitHub    |      0 |     0 |       19 |           0 |           1 |          0 |
| Wikipedia |      2 |     3 |        0 |          15 |           0 |          0 |
| YT-search |      1 |     0 |        0 |           0 |          17 |          2 |
| YT-video  |      1 |     0 |        1 |           0 |          11 |          7 |

### vless G0

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     18 |     1 |        0 |           0 |           1 |          0 |
| MDN       |      2 |    17 |        0 |           1 |           0 |          0 |
| GitHub    |      1 |     0 |       18 |           1 |           0 |          0 |
| Wikipedia |      0 |     2 |        0 |          17 |           0 |          1 |
| YT-search |      1 |     0 |        0 |           0 |          13 |          6 |
| YT-video  |      1 |     0 |        0 |           0 |           0 |         19 |

### vless G1

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     17 |     2 |        0 |           0 |           1 |          0 |
| MDN       |      3 |    17 |        0 |           0 |           0 |          0 |
| GitHub    |      0 |     1 |       18 |           0 |           1 |          0 |
| Wikipedia |      0 |     3 |        0 |          15 |           2 |          0 |
| YT-search |      1 |     0 |        0 |           0 |          14 |          5 |
| YT-video  |      0 |     0 |        0 |           0 |           1 |         19 |

### vless G2

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     18 |     1 |        0 |           0 |           1 |          0 |
| MDN       |      3 |    16 |        0 |           1 |           0 |          0 |
| GitHub    |      1 |     1 |       18 |           0 |           0 |          0 |
| Wikipedia |      0 |     2 |        0 |          17 |           1 |          0 |
| YT-search |      1 |     0 |        0 |           1 |          14 |          4 |
| YT-video  |      1 |     0 |        0 |           0 |           2 |         17 |

### trojan G0

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     17 |     1 |        1 |           0 |           1 |          0 |
| MDN       |      0 |    18 |        0 |           2 |           0 |          0 |
| GitHub    |      0 |     0 |       20 |           0 |           0 |          0 |
| Wikipedia |      0 |     0 |        0 |          19 |           1 |          0 |
| YT-search |      1 |     0 |        0 |           0 |          16 |          3 |
| YT-video  |      0 |     0 |        0 |           0 |           1 |         19 |

### trojan G1

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     18 |     2 |        0 |           0 |           0 |          0 |
| MDN       |      0 |    19 |        0 |           1 |           0 |          0 |
| GitHub    |      0 |     0 |       20 |           0 |           0 |          0 |
| Wikipedia |      0 |     1 |        0 |          19 |           0 |          0 |
| YT-search |      2 |     0 |        1 |           0 |          15 |          2 |
| YT-video  |      0 |     0 |        0 |           0 |           2 |         18 |

### trojan G2

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     18 |     1 |        1 |           0 |           0 |          0 |
| MDN       |      0 |    19 |        0 |           1 |           0 |          0 |
| GitHub    |      0 |     0 |       20 |           0 |           0 |          0 |
| Wikipedia |      0 |     0 |        0 |          19 |           1 |          0 |
| YT-search |      2 |     0 |        2 |           0 |          15 |          1 |
| YT-video  |      0 |     0 |        2 |           0 |           2 |         16 |

### vmess G0

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     15 |     1 |        0 |           2 |           2 |          0 |
| MDN       |      0 |    19 |        0 |           1 |           0 |          0 |
| GitHub    |      0 |     0 |       19 |           0 |           0 |          1 |
| Wikipedia |      0 |     2 |        0 |          18 |           0 |          0 |
| YT-search |      1 |     0 |        0 |           0 |          16 |          3 |
| YT-video  |      0 |     0 |        0 |           0 |           2 |         18 |

### vmess G1

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     16 |     1 |        0 |           1 |           2 |          0 |
| MDN       |      0 |    19 |        0 |           1 |           0 |          0 |
| GitHub    |      0 |     0 |       20 |           0 |           0 |          0 |
| Wikipedia |      0 |     2 |        0 |          18 |           0 |          0 |
| YT-search |      0 |     0 |        0 |           0 |          17 |          3 |
| YT-video  |      0 |     0 |        0 |           0 |           3 |         17 |

### vmess G2

| truth     |   Bing |   MDN |   GitHub |   Wikipedia |   YT-search |   YT-video |
|:----------|-------:|------:|---------:|------------:|------------:|-----------:|
| Bing      |     16 |     0 |        0 |           1 |           3 |          0 |
| MDN       |      1 |    17 |        0 |           2 |           0 |          0 |
| GitHub    |      0 |     0 |       20 |           0 |           0 |          0 |
| Wikipedia |      1 |     1 |        0 |          18 |           0 |          0 |
| YT-search |      1 |     0 |        0 |           0 |          17 |          2 |
| YT-video  |      0 |     0 |        0 |           0 |           3 |         17 |
