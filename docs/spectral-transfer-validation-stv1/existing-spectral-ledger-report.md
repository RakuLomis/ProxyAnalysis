# STV1阶段A：既有谱空间账本

状态：60角色的冻结训练派生账本已完成；没有新训练、生成或前向，没有读取实际H、query或目标U训练数值。

## 1. 数据与方法

来源为RBD1已封存60角色×10材料×三seed×六业务，共10800条谱偏移。所有向量只在各自role／seed坐标内计算；跨作用域仅汇总标量。RR的C为真实训练C，U为适配训练源U，全部OOF=False；此处不是生成→独立真实query验证。

## 2. 五张账本与核验

| table | rows |
| --- | --- |
| spectral-location-ledger | 10800 |
| spectral-within-class-ledger | 10800 |
| class-center-geometry | 27000 |
| feature-geometry-summary | 11880 |
| frozen-J-projected-shift-ledger | 32400 |
| frozen-J-error-group-ledger | 53651 |
| frozen-risk-ledger | 159120 |
| frozen-CE-path-ledger | 39780 |
| spectral-location-summary | 240 |
| spectral-location-business-summary | 480 |
| R-ID-within-scope-contrasts | 3240 |

代数核验包括两均值差、单位范数phi的trace恒等式、RMS和平方范数、保存Gram谱及实际六分数能量。阈值沿用原1e-10作实现重放，不设新业务放行门。误差完整保存于ledger-input-authentication.json。

## 3. U业务总体描述

| material | delta_x_RMS | delta_phi_RMS | finite_RFF_mean_distance_squared | original_J_projected_shift_norm |
| --- | --- | --- | --- | --- |
| P-NONE | 0.554493 | 0.0738833 | 0.370365 | 7.0467 |
| P-ID | 0.554493 | 0.0674288 | 0.30452 | 6.56854 |
| P-MARG | 0.554493 | 0.0730924 | 0.360885 | 7.25368 |
| R-NONE | 1.75779e-16 | 0.0683987 | 0.331058 | 7.07131 |
| R-ID | 1.89654e-16 | 0.0607018 | 0.256111 | 6.60014 |
| R-MARG | 2.02804e-16 | 0.0675294 | 0.320211 | 7.20409 |
| R-LIN-ID | 1.89284e-16 | 0.0606791 | 0.255887 | 6.59902 |
| R-GT-ID | 1.89247e-16 | 0.0600389 | 0.252037 | 6.44343 |
| RR | 0 | 0 | 0 | 0 |
| S | 0.396584 | 0.0312802 | 0.0767992 | 0.565043 |

上述平均数为各角色／seed／业务局部标量的等权描述；不是把不同Ω下的64维均值向量混合。原167维业务均值锁定不保证phi均值锁定。有限RFF均值距离不是精确RBF距离或信息量。

## 4. 业务分项

| material | label_id | finite_RFF_mean_distance_squared | original_J_projected_shift_norm |
| --- | --- | --- | --- |
| P-ID | bing.com::search_results_view | 0.292573 | 7.29954 |
| P-ID | developer.mozilla.org::document_view | 0.374606 | 7.85807 |
| P-ID | github.com::repository_view | 0.2993 | 4.81857 |
| P-ID | wikipedia.org::article_view | 0.282415 | 7.90701 |
| P-ID | youtube.com::search_results_view | 0.301926 | 5.25481 |
| P-ID | youtube.com::video_playback | 0.276301 | 6.27327 |
| P-MARG | bing.com::search_results_view | 0.338703 | 8.04988 |
| P-MARG | developer.mozilla.org::document_view | 0.409479 | 8.283 |
| P-MARG | github.com::repository_view | 0.336975 | 5.2718 |
| P-MARG | wikipedia.org::article_view | 0.330471 | 8.43911 |
| P-MARG | youtube.com::search_results_view | 0.379352 | 6.03542 |
| P-MARG | youtube.com::video_playback | 0.370329 | 7.44289 |
| P-NONE | bing.com::search_results_view | 0.338705 | 7.61829 |
| P-NONE | developer.mozilla.org::document_view | 0.413636 | 8.03766 |
| P-NONE | github.com::repository_view | 0.346966 | 5.16788 |
| P-NONE | wikipedia.org::article_view | 0.35145 | 8.23667 |
| P-NONE | youtube.com::search_results_view | 0.400816 | 6.05662 |
| P-NONE | youtube.com::video_playback | 0.370618 | 7.16309 |
| R-GT-ID | bing.com::search_results_view | 0.222886 | 7.38867 |
| R-GT-ID | developer.mozilla.org::document_view | 0.320356 | 8.31702 |
| R-GT-ID | github.com::repository_view | 0.225755 | 4.09015 |
| R-GT-ID | wikipedia.org::article_view | 0.246162 | 7.87629 |
| R-GT-ID | youtube.com::search_results_view | 0.272344 | 4.56888 |
| R-GT-ID | youtube.com::video_playback | 0.22472 | 6.41955 |
| R-ID | bing.com::search_results_view | 0.227095 | 7.55359 |
| R-ID | developer.mozilla.org::document_view | 0.324062 | 8.41842 |
| R-ID | github.com::repository_view | 0.228367 | 4.23517 |
| R-ID | wikipedia.org::article_view | 0.250409 | 8.05477 |
| R-ID | youtube.com::search_results_view | 0.277242 | 4.7659 |
| R-ID | youtube.com::video_playback | 0.22949 | 6.57301 |
| R-LIN-ID | bing.com::search_results_view | 0.226486 | 7.54482 |
| R-LIN-ID | developer.mozilla.org::document_view | 0.323853 | 8.41935 |
| R-LIN-ID | github.com::repository_view | 0.22827 | 4.23479 |
| R-LIN-ID | wikipedia.org::article_view | 0.250385 | 8.05805 |
| R-LIN-ID | youtube.com::search_results_view | 0.276989 | 4.76386 |
| R-LIN-ID | youtube.com::video_playback | 0.229336 | 6.57324 |
| R-MARG | bing.com::search_results_view | 0.290239 | 8.32295 |
| R-MARG | developer.mozilla.org::document_view | 0.365764 | 8.76268 |
| R-MARG | github.com::repository_view | 0.276318 | 4.57592 |
| R-MARG | wikipedia.org::article_view | 0.301257 | 8.57498 |
| R-MARG | youtube.com::search_results_view | 0.357644 | 5.31568 |
| R-MARG | youtube.com::video_playback | 0.330044 | 7.67235 |
| R-NONE | bing.com::search_results_view | 0.307601 | 8.00849 |
| R-NONE | developer.mozilla.org::document_view | 0.365826 | 8.52968 |
| R-NONE | github.com::repository_view | 0.278332 | 4.55506 |
| R-NONE | wikipedia.org::article_view | 0.319261 | 8.28445 |
| R-NONE | youtube.com::search_results_view | 0.389437 | 5.54143 |
| R-NONE | youtube.com::video_playback | 0.325893 | 7.50877 |
| RR | bing.com::search_results_view | 0 | 0 |
| RR | developer.mozilla.org::document_view | 0 | 0 |
| RR | github.com::repository_view | 0 | 0 |
| RR | wikipedia.org::article_view | 0 | 0 |
| RR | youtube.com::search_results_view | 0 | 0 |
| RR | youtube.com::video_playback | 0 | 0 |
| S | bing.com::search_results_view | 0.0704351 | 0.575194 |
| S | developer.mozilla.org::document_view | 0.0829162 | 0.543666 |
| S | github.com::repository_view | 0.0750257 | 0.493127 |
| S | wikipedia.org::article_view | 0.0793392 | 0.745891 |
| S | youtube.com::search_results_view | 0.0744441 | 0.504175 |
| S | youtube.com::video_playback | 0.0786347 | 0.528207 |

## 5. 类间几何与类内变化

保留六业务15对、每role/material/seed完整计算，共27000业务对。只保存可识别的x相对中心变形，不补造缺失的绝对x中心。phi原完整协方差及特征向量没有保存，方差对角／trace／协方差差RMSE不能恢复任意VΣVᵀ。

![局部谱偏移](figures/existing-spectral-shifts.png)

![类中心距离差](figures/existing-class-center-geometry.png)

## 6. 模型投影与解释边界

实际六分数逐行已保存，因而可在原质量上计算原J谱分数空间的完整6×6协方差。保留全部正确／错误四格与margin、CE路径，不只看LR独对/J独错。这些投影属于旧J，不能称为LOCK/RF167投影；分支能量或补偿不是因果责任份额。

## 7. 下一步

本阶段只解释训练材料／同训练内容RR之间的关系。真正的源内生成训练→内容外真实query用途仍待阶段B；本账本不按偏移大小删除固定材料，也不决定新读出是否获业务资格。全部原结果和停止记录保留。完整来源、原质量、逐业务及原分数投影见新ledger目录。
