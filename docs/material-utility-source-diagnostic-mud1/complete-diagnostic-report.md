# MUD1：源内材料效用的决策位置分解——完整诊断报告

日期：2026-10-31。本文仅报告冻结META预测上的解释性诊断；没有新增训练、生成、模型推理、政策选择或H评价。

## 1. 研究问题与本轮完成内容

本轮检验MUR1材料权重政策带来的开发CE变化，落在保持正确、修复错误、新增错误、保持错误中的哪些位置，以及它怎样改变完整六类C/U竞争。比较对象是整体父访问权重政策的有限改变；本轮不估计某一条生成训练父访问的因果效用。

| 家族 | 均匀CE | 选后CE | ΔCE | 均匀Brier | 选后Brier | ΔBrier | 均匀F1_U | 选后F1_U | ΔF1_U | 修复 | 新增错误 | WW换类 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D | 0.51134255 | 0.50936872 | -0.00197383 | 0.23264593 | 0.23232077 | -0.00032516 | 0.81347238 | 0.81201732 | -0.00145506 | 6 | 6 | 1 |
| G | 0.51000916 | 0.50636331 | -0.00364585 | 0.24479250 | 0.24316204 | -0.00163046 | 0.78684862 | 0.78166882 | -0.00517980 | 7 | 9 | 3 |
| P | 0.51134255 | 0.50687791 | -0.00446464 | 0.23264593 | 0.23150490 | -0.00114103 | 0.81347238 | 0.81483864 | 0.00136626 | 6 | 3 | 3 |

表中损失和F1为20个政策组等权描述；计数是重复角色查询事件，不是新增独立访问。Δ损失为候选减均匀，负值改善；F1使用0—1单位，乘100后为百分点变化。

## 2. 固定背景、材料与对照

上游MUR1固定167维访问表示、CC1原生成器、原P/G材料、small槽位、t=4与原正则。MUD1消费其已封存评分，三家族为P真实对应效用、G组级对应效用、D普通真实post难度。每家族方向ψ∈{−1,0,+1}均已充分拟合。均匀方向ψ=0是同scope、同家族的原参考。

P/G效用分数是冻结S参照对生成材料与同父真实源post的分类损失差；D使用普通真实源post困难度。它们是参考相关的困难分数，尚不能直接称为最优化意义上的材料效用。原政策只在合法源内选择，实际目标U训练两侧始终禁用。

## 3. 数据、数量与依赖边界

| 对象 | 数量 |
| --- | --- |
| 原META评分 | 120×3×3×24＝25920 |
| 非零对uniform端点 | 120×3×2＝720 |
| 非零比较行 | 17280 |
| 组×家族选择单元 | 60 |
| 完整选后scope×家族端点 | 360 |
| 完整选后变化行 | 8640 |
| 选0端点／精确零变化行 | 30／720 |
| META不同内容／不同访问 | 18／288 |

每个政策组由三mask×两个inner组成：六个作用域、12个query内容、48次不同访问。相同query会在mask、家族、候选中反复出现。17280候选变化行与8640选后行重叠，不能相加成独立样本；不同状态的独立内容覆盖也可能重叠。

先导使用f0全部24任务，5184输入行、3456候选比较、1728选后变化；通过工程验收后仅补其余96任务，核验复用已封存先导。

## 4. 角色组织与真实query部署

| 实际排除目标／角色组织 | query真实伪目标部署 | 任务数 | 政策组数 |
| --- | --- | --- | --- |
| shadowsocks | vless | 30 | 5 |
| trojan | vmess | 30 | 5 |
| vless | trojan | 30 | 5 |
| vmess | shadowsocks | 30 | 5 |

role_target／excluded_deployment是组织合法政策学习的实际排除目标，不是本轮query的真实部署。报告保留两者，不能把例如SS角色组的开发分数直接称作SS测试成绩。

## 5. 认证、权限与实施步骤

D0从已固定SHA的MUR1完成根选择source分支，仅登记META评分表、政策和既有源内排名诊断；祖先JSON中的H路径字符串不授予读取能力。评分文件先做字节SHA认证，再投影登记45列并按作用域过滤；投影与原48列内容签名分别记账。没有加载原query包、模型、核、NATIVE或PCAP。

D1按scope×family×visit严格连接候选与ψ=0；D2生成四格proper-loss贡献；D3重建完整六类竞争与margin；D4仅解释既有选中与未选中方向；D5在独立进程核验新派生表、计数、损失加回和封存。数据、标签、质量与原结果未回写。

工程验收检查来源、权限、唯一配对、六类各4访问、分组闭合、算术与恢复能力，不设置业务增益放行门。CE=−logp_y；Brier为六类平方误差之和，不除以6。原评分重放绝对误差门为1e−10，损失加回门为1e−12+1e−10×max(|R候选|,|R均匀|)。

## 6. 四格定义与原质量

CC为正确→正确；RC为错误→正确；NE为正确→错误；WW为错误→错误。WW是否更换错误类别另记。允许修复但CE上升、新增错误但CE下降，二者均完整保留。

scope每行原质量1/24；政策组三mask×两inner合并后每行1/144。状态贡献是原质量乘损失差之和，空状态贡献为0、条件均值为NA。总体汇总再对20政策组等权。

| 家族 | 状态 | 事件数 | 原质量 | 状态内ΔCE均值 | 加权ΔCE贡献 | gross改善 | gross损害 | 绝对变化 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D | CC | 2441 | 0.84756944 | 0.00003858 | 0.00003270 | 0.00192919 | 0.00196189 | 0.00389108 |
| D | NE | 6 | 0.00208333 | 0.07588986 | 0.00015810 | 0.00000000 | 0.00015810 | 0.00015810 |
| D | RC | 6 | 0.00208333 | -0.04267292 | -0.00008890 | 0.00008890 | 0.00000000 | 0.00008890 |
| D | WW | 427 | 0.14826389 | -0.01400024 | -0.00207573 | 0.00489573 | 0.00282000 | 0.00771572 |
| G | CC | 2408 | 0.83611111 | -0.00056970 | -0.00047633 | 0.00350692 | 0.00303059 | 0.00653751 |
| G | NE | 9 | 0.00312500 | 0.13360431 | 0.00041751 | 0.00000000 | 0.00041751 | 0.00041751 |
| G | RC | 7 | 0.00243056 | -0.07654216 | -0.00018604 | 0.00018604 | 0.00000000 | 0.00018604 |
| G | WW | 456 | 0.15833333 | -0.02147991 | -0.00340099 | 0.00709716 | 0.00369617 | 0.01079333 |
| P | CC | 2444 | 0.84861111 | -0.00063764 | -0.00054111 | 0.00286163 | 0.00232052 | 0.00518215 |
| P | NE | 3 | 0.00104167 | 0.08387509 | 0.00008737 | 0.00000000 | 0.00008737 | 0.00008737 |
| P | RC | 6 | 0.00208333 | -0.07804165 | -0.00016259 | 0.00016259 | 0.00000000 | 0.00016259 |
| P | WW | 427 | 0.14826389 | -0.02595584 | -0.00384831 | 0.00709384 | 0.00324553 | 0.01033937 |

加回恒等式：四格贡献之和=选后风险−均匀风险。gross改善=max(−Δ损失,0)的原质量和，gross损害=max(Δ损失,0)的原质量和；净变化=损害−改善。没有使用“状态贡献／净ΔCE”百分比，避免相互抵消时比例失真。

## 7. Brier四格与正负抵消

| 家族 | 状态 | 事件数 | 原质量 | 状态内ΔBrier均值 | 加权贡献 | gross改善 | gross损害 | 绝对变化 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D | CC | 2441 | 0.84756944 | 0.00006255 | 0.00005302 | 0.00113275 | 0.00118577 | 0.00231852 |
| D | NE | 6 | 0.00208333 | 0.06522292 | 0.00013588 | 0.00000000 | 0.00013588 | 0.00013588 |
| D | RC | 6 | 0.00208333 | -0.03308371 | -0.00006892 | 0.00006892 | 0.00000000 | 0.00006892 |
| D | WW | 427 | 0.14826389 | -0.00300232 | -0.00044514 | 0.00160061 | 0.00115548 | 0.00275609 |
| G | CC | 2408 | 0.83611111 | -0.00043009 | -0.00035960 | 0.00211378 | 0.00175418 | 0.00386796 |
| G | NE | 9 | 0.00312500 | 0.11994949 | 0.00037484 | 0.00000000 | 0.00037484 | 0.00037484 |
| G | RC | 7 | 0.00243056 | -0.07085605 | -0.00017222 | 0.00017222 | 0.00000000 | 0.00017222 |
| G | WW | 456 | 0.15833333 | -0.00930615 | -0.00147347 | 0.00293057 | 0.00145710 | 0.00438767 |
| P | CC | 2444 | 0.84861111 | -0.00036272 | -0.00030781 | 0.00167251 | 0.00136470 | 0.00303720 |
| P | NE | 3 | 0.00104167 | 0.07910004 | 0.00008240 | 0.00000000 | 0.00008240 | 0.00008240 |
| P | RC | 6 | 0.00208333 | -0.07609844 | -0.00015854 | 0.00015854 | 0.00000000 | 0.00015854 |
| P | WW | 427 | 0.14826389 | -0.00510629 | -0.00075708 | 0.00240750 | 0.00165042 | 0.00405793 |

保持正确上的概率改善可以具有proper-loss意义；保持错误上的CE下降也可以提高真实类概率。它们均不自动等于修复分类错误，反之也不能被统称无用。

## 8. C/U的条件损失与完整风险

| 家族 | 损失 | 子集 | 事件数 | 原质量 | 均匀条件风险 | 选后条件风险 | 条件变化 | 完整风险贡献 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D | Brier | C | 1920 | 0.66666667 | 0.16356661 | 0.16312634 | -0.00044027 | -0.00029352 |
| D | Brier | U | 960 | 0.33333333 | 0.37080458 | 0.37070964 | -0.00009495 | -0.00003165 |
| D | Brier | all | 2880 | 1.00000000 | 0.23264593 | 0.23232077 | -0.00032516 | -0.00032516 |
| D | CE | C | 1920 | 0.66666667 | 0.37247281 | 0.37073224 | -0.00174058 | -0.00116038 |
| D | CE | U | 960 | 0.33333333 | 0.78908203 | 0.78664168 | -0.00244034 | -0.00081345 |
| D | CE | all | 2880 | 1.00000000 | 0.51134255 | 0.50936872 | -0.00197383 | -0.00197383 |
| G | Brier | C | 1920 | 0.66666667 | 0.15909372 | 0.15750934 | -0.00158438 | -0.00105625 |
| G | Brier | U | 960 | 0.33333333 | 0.41619006 | 0.41446746 | -0.00172261 | -0.00057420 |
| G | Brier | all | 2880 | 1.00000000 | 0.24479250 | 0.24316204 | -0.00163046 | -0.00163046 |
| G | CE | C | 1920 | 0.66666667 | 0.35983518 | 0.35689931 | -0.00293587 | -0.00195725 |
| G | CE | U | 960 | 0.33333333 | 0.81035711 | 0.80529132 | -0.00506579 | -0.00168860 |
| G | CE | all | 2880 | 1.00000000 | 0.51000916 | 0.50636331 | -0.00364585 | -0.00364585 |
| P | Brier | C | 1920 | 0.66666667 | 0.16356661 | 0.16262272 | -0.00094389 | -0.00062926 |
| P | Brier | U | 960 | 0.33333333 | 0.37080458 | 0.36926927 | -0.00153531 | -0.00051177 |
| P | Brier | all | 2880 | 1.00000000 | 0.23264593 | 0.23150490 | -0.00114103 | -0.00114103 |
| P | CE | C | 1920 | 0.66666667 | 0.37247281 | 0.36876326 | -0.00370956 | -0.00247304 |
| P | CE | U | 960 | 0.33333333 | 0.78908203 | 0.78310723 | -0.00597480 | -0.00199160 |
| P | CE | all | 2880 | 1.00000000 | 0.51134255 | 0.50687791 | -0.00446464 | -0.00446464 |

U有2类、每scope8行；C有4类、每scope16行。因此完整六类ΔCE=ΔCE_U/3+2ΔCE_C/3，Brier同样。不能用C/U各1/2平均，也不能将两个重新归一化的条件均值直接相加。

## 9. 完整六类竞争、修复与新增

| 家族 | 原U正确 | 新U正确 | 原C正确 | 新C正确 | 原C→U误报 | 新C→U误报 | 原U→C | 新U→C | 原U内错误 | 新U内错误 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D | 723 | 723 | 1724 | 1724 | 65 | 67 | 232 | 232 | 5 | 5 |
| G | 694 | 689 | 1723 | 1726 | 66 | 65 | 260 | 263 | 6 | 8 |
| P | 723 | 724 | 1724 | 1726 | 65 | 63 | 232 | 231 | 5 | 5 |

以上为完整角色事件数。C→U误报消失可提高U precision，即使新的C预测仍然错误。准确率变化满足(修复数−新增错误数)/原行数；F1没有这样的状态可加性。

| 家族 | 真实业务 | 角色事件 | CC | 修复 | 新增 | WW | WW换类 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D | bing.com::search_results_view | 480 | 382 | 1 | 2 | 95 | 1 |
| D | developer.mozilla.org::document_view | 480 | 369 | 3 | 2 | 106 | 0 |
| D | github.com::repository_view | 480 | 438 | 1 | 0 | 41 | 0 |
| D | wikipedia.org::article_view | 480 | 365 | 0 | 0 | 115 | 0 |
| D | youtube.com::search_results_view | 480 | 457 | 0 | 1 | 22 | 0 |
| D | youtube.com::video_playback | 480 | 430 | 1 | 1 | 48 | 0 |
| G | bing.com::search_results_view | 480 | 391 | 1 | 2 | 86 | 2 |
| G | developer.mozilla.org::document_view | 480 | 354 | 4 | 0 | 122 | 0 |
| G | github.com::repository_view | 480 | 433 | 0 | 0 | 47 | 0 |
| G | wikipedia.org::article_view | 480 | 348 | 0 | 3 | 129 | 1 |
| G | youtube.com::search_results_view | 480 | 449 | 1 | 3 | 27 | 0 |
| G | youtube.com::video_playback | 480 | 433 | 1 | 1 | 45 | 0 |
| P | bing.com::search_results_view | 480 | 383 | 0 | 1 | 96 | 2 |
| P | developer.mozilla.org::document_view | 480 | 370 | 3 | 1 | 106 | 0 |
| P | github.com::repository_view | 480 | 438 | 0 | 0 | 42 | 0 |
| P | wikipedia.org::article_view | 480 | 365 | 1 | 0 | 114 | 0 |
| P | youtube.com::search_results_view | 480 | 458 | 1 | 0 | 21 | 0 |
| P | youtube.com::video_playback | 480 | 430 | 1 | 1 | 48 | 1 |

## 10. F1口径与组间明细

每mask先合并两个inner的完整6×6混淆矩阵，再计算完整六类precision/recall中的U两类与C四类宏F1，最后三mask等权。没有删去C行计算简化U分类，也没有把四格ΔF1相加或分摊贡献比例。下表F1差是每政策组既定有限候选的描述，不是独立检验。

| 政策组 | 家族 | query部署 | 原选ψ | ΔCE | ΔBrier | ΔF1_U | ΔF1_C | 修复 | 新增 | WW换类 | ΔC→U | ΔU→C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0/shadowsocks | D | vless | -1 | -0.00043054 | -0.00033169 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 0/shadowsocks | G | vless | 1 | -0.00278177 | -0.00217359 | 0.01388889 | 0.00389864 | 1 | 0 | 0 | 0 | -1 |
| 0/shadowsocks | P | vless | 1 | -0.00203744 | 0.00055428 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 0/trojan | D | vmess | 1 | -0.00065489 | -0.00029055 | 0.00000000 | 0.01053922 | 1 | 0 | 0 | 0 | 0 |
| 0/trojan | G | vmess | -1 | -0.00579434 | -0.00315181 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 0/trojan | P | vmess | -1 | -0.00570251 | -0.00054825 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 0/vless | D | trojan | -1 | -0.00119905 | 0.00031151 | 0.00757021 | 0.00431645 | 2 | 1 | 0 | 0 | -1 |
| 0/vless | G | trojan | -1 | -0.00327101 | -0.00217988 | -0.00150560 | 0.00108932 | 1 | 1 | 0 | -1 | 1 |
| 0/vless | P | trojan | -1 | -0.00303210 | 0.00247774 | -0.01465201 | -0.01527778 | 0 | 2 | 0 | 0 | 1 |
| 0/vmess | D | shadowsocks | 0 | 0.00000000 | 0.00000000 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 0/vmess | G | shadowsocks | 0 | 0.00000000 | 0.00000000 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 0/vmess | P | shadowsocks | 1 | -0.01293949 | -0.00705155 | 0.01465201 | -0.00521503 | 1 | 1 | 0 | 0 | -1 |
| 1/shadowsocks | D | vless | 1 | -0.00228073 | 0.00018711 | -0.01428571 | -0.00350877 | 0 | 1 | 0 | 0 | 1 |
| 1/shadowsocks | G | vless | 1 | -0.00209048 | 0.00001902 | -0.02916667 | -0.00811977 | 0 | 2 | 1 | 1 | 0 |
| 1/shadowsocks | P | vless | 1 | -0.00918786 | -0.00131965 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 1/trojan | D | vmess | -1 | -0.00199420 | -0.00092712 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 1/trojan | G | vmess | 1 | -0.00575331 | -0.00170584 | 0.01111111 | 0.00389864 | 1 | 0 | 0 | 0 | -1 |
| 1/trojan | P | vmess | 1 | -0.00290354 | -0.00148146 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 1/vless | D | trojan | 1 | -0.00036316 | 0.00035290 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 1/vless | G | trojan | -1 | -0.00260379 | -0.00314602 | 0.00952381 | 0.00544662 | 1 | 0 | 0 | -1 | 0 |
| 1/vless | P | trojan | 1 | -0.00066332 | -0.00014922 | 0.01250000 | 0.00428922 | 1 | 0 | 0 | 0 | -1 |
| 1/vmess | D | shadowsocks | -1 | -0.00679003 | -0.00297853 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 1/vmess | G | shadowsocks | -1 | -0.00533382 | -0.00094405 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 1/vmess | P | shadowsocks | 1 | -0.00598067 | -0.00091420 | 0.00000000 | 0.00106998 | 0 | 0 | 1 | 0 | 0 |
| 2/shadowsocks | D | vless | -1 | -0.00489999 | 0.00058035 | -0.00119048 | -0.00057190 | 1 | 1 | 0 | 0 | 0 |
| 2/shadowsocks | G | vless | 0 | 0.00000000 | 0.00000000 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 2/shadowsocks | P | vless | -1 | -0.00374811 | 0.00129780 | 0.00833333 | 0.00555556 | 1 | 0 | 0 | -1 | 0 |
| 2/trojan | D | vmess | 1 | -0.00110977 | 0.00020149 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 2/trojan | G | vmess | 1 | -0.00467298 | -0.00331879 | -0.02107843 | -0.00006808 | 0 | 1 | 1 | 0 | 0 |
| 2/trojan | P | vmess | -1 | -0.00056052 | 0.00057978 | 0.00980392 | 0.00551471 | 1 | 0 | 0 | -1 | 0 |
| 2/vless | D | trojan | 1 | -0.00107435 | -0.00033501 | -0.00972222 | 0.00306373 | 0 | 0 | 1 | 1 | 0 |
| 2/vless | G | trojan | 1 | -0.00023959 | -0.00087436 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 2/vless | P | trojan | -1 | -0.00046063 | 0.00166550 | -0.00972222 | 0.00306373 | 0 | 0 | 1 | 1 | 0 |
| 2/vmess | D | shadowsocks | 1 | -0.00161273 | -0.00175668 | 0.01102941 | 0.00416667 | 1 | 0 | 0 | 0 | -1 |
| 2/vmess | G | shadowsocks | -1 | -0.00208588 | 0.00013794 | -0.02727273 | 0.00761063 | 1 | 1 | 0 | 0 | 1 |
| 2/vmess | P | shadowsocks | 1 | -0.00781046 | -0.00535300 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 3/shadowsocks | D | vless | 1 | -0.00357504 | -0.00003612 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 3/shadowsocks | G | vless | 1 | -0.01299680 | -0.00458071 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 3/shadowsocks | P | vless | 1 | -0.00297464 | -0.00196386 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 3/trojan | D | vmess | -1 | -0.00295468 | -0.00022418 | -0.00980392 | -0.00555556 | 0 | 1 | 0 | 1 | 0 |
| 3/trojan | G | vmess | 1 | -0.00136093 | -0.00052923 | 0.00000000 | 0.00208333 | 1 | 1 | 1 | 0 | 0 |
| 3/trojan | P | vmess | -1 | -0.00636537 | -0.00020153 | 0.00000000 | 0.00962046 | 1 | 0 | 0 | 0 | 0 |
| 3/vless | D | trojan | 0 | 0.00000000 | 0.00000000 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 3/vless | G | trojan | 0 | 0.00000000 | 0.00000000 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 3/vless | P | trojan | -1 | -0.00138197 | 0.00029133 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 3/vmess | D | shadowsocks | -1 | -0.00106457 | -0.00236295 | -0.01269841 | 0.00673907 | 1 | 1 | 0 | 0 | 1 |
| 3/vmess | G | shadowsocks | -1 | -0.00258221 | -0.00194895 | -0.03333333 | 0.00758170 | 1 | 1 | 0 | 0 | 1 |
| 3/vmess | P | shadowsocks | 1 | -0.00912521 | -0.00427563 | 0.00000000 | -0.00039058 | 0 | 0 | 1 | 0 | 0 |
| 4/shadowsocks | D | vless | 1 | -0.00383621 | -0.00044963 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 4/shadowsocks | G | vless | 1 | -0.00217244 | -0.00231740 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 4/shadowsocks | P | vless | 1 | -0.00467444 | -0.00252461 | 0.00641026 | 0.00653595 | 1 | 0 | 0 | -1 | 0 |
| 4/trojan | D | vmess | -1 | -0.00122785 | 0.00204957 | 0.00000000 | -0.00962046 | 0 | 1 | 0 | 0 | 0 |
| 4/trojan | G | vmess | -1 | -0.00899429 | -0.00159533 | -0.01465201 | -0.00486111 | 0 | 1 | 0 | 0 | 1 |
| 4/trojan | P | vmess | 1 | -0.00044008 | 0.00110191 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 4/vless | D | trojan | 1 | -0.00152627 | 0.00068651 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 4/vless | G | trojan | 1 | -0.00334858 | -0.00033846 | -0.01111111 | -0.00490196 | 0 | 1 | 0 | 0 | 1 |
| 4/vless | P | trojan | 1 | -0.00083356 | -0.00040982 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 4/vmess | D | shadowsocks | 1 | -0.00288261 | -0.00118027 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 4/vmess | G | shadowsocks | 1 | -0.00683470 | -0.00396165 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |
| 4/vmess | P | shadowsocks | 1 | -0.00847082 | -0.00459620 | 0.00000000 | 0.00000000 | 0 | 0 | 0 | 0 | 0 |

## 11. 动态与固定竞争类margin

动态真类margin采用每个端点各自最大的错误竞争类。固定竞争类margin则先从均匀端点选择最强非真类j0，在前后两个端点都对同一个j0比较。两者分开保存，避免竞争类切换被误解释成同一边界的纯位移。并列沿原argmax第一索引规则，不按margin>0替代预测重放。

| 家族 | 子集 | 状态 | 事件 | 原动态margin | 新动态margin | 动态变化 | 原固定margin | 新固定margin | 固定变化 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D | C | CC | 1721 | 3.99771563 | 3.99822953 | 0.00051390 | 3.99771563 | 3.99866068 | 0.00094506 |
| D | C | NE | 3 | 0.05714612 | -0.03432644 | -0.09147256 | 0.05714612 | -0.03432644 | -0.09147256 |
| D | C | RC | 3 | -0.03900163 | 0.04098368 | 0.07998530 | -0.03900163 | 0.04098368 | 0.07998530 |
| D | C | WW | 193 | -2.46298678 | -2.44289930 | 0.02008748 | -2.46298678 | -2.44271299 | 0.02027379 |
| D | U | CC | 720 | 3.04737886 | 3.05022903 | 0.00285017 | 3.04737886 | 3.05105922 | 0.00368035 |
| D | U | NE | 3 | 0.10906240 | -0.07340302 | -0.18246542 | 0.10906240 | -0.07340302 | -0.18246542 |
| D | U | RC | 3 | -0.03741549 | 0.02172152 | 0.05913701 | -0.03741549 | 0.02172152 | 0.05913701 |
| D | U | WW | 234 | -2.35893545 | -2.34793159 | 0.01100386 | -2.35893545 | -2.34793159 | 0.01100386 |
| G | C | CC | 1721 | 3.48131415 | 3.48603910 | 0.00472495 | 3.48131415 | 3.48749613 | 0.00618198 |
| G | C | NE | 2 | 0.05188766 | -0.03032972 | -0.08221738 | 0.05188766 | -0.03032972 | -0.08221738 |
| G | C | RC | 5 | -0.05316468 | 0.10444589 | 0.15761057 | -0.05316468 | 0.10444589 | 0.15761057 |
| G | C | WW | 192 | -2.13354653 | -2.10502806 | 0.02851848 | -2.13354653 | -2.10355812 | 0.02998842 |
| G | U | CC | 687 | 2.42366777 | 2.42771961 | 0.00405184 | 2.42366777 | 2.42890550 | 0.00523772 |
| G | U | NE | 7 | 0.14710077 | -0.15315967 | -0.30026043 | 0.14710077 | -0.15315967 | -0.30026043 |
| G | U | RC | 2 | -0.09581216 | 0.06977710 | 0.16558926 | -0.09581216 | 0.06977710 | 0.16558926 |
| G | U | WW | 264 | -1.94651652 | -1.92121111 | 0.02530541 | -1.94651652 | -1.92025651 | 0.02626001 |
| P | C | CC | 1722 | 3.99540693 | 3.99713977 | 0.00173285 | 3.99540693 | 3.99880571 | 0.00339879 |
| P | C | NE | 2 | 0.07465245 | -0.03905560 | -0.11370805 | 0.07465245 | -0.03905560 | -0.11370805 |
| P | C | RC | 4 | -0.09316277 | 0.10195534 | 0.19511810 | -0.09316277 | 0.10195534 | 0.19511810 |
| P | C | WW | 192 | -2.47448335 | -2.44122485 | 0.03325850 | -2.47448335 | -2.44045391 | 0.03402944 |
| P | U | CC | 722 | 3.03905160 | 3.04724824 | 0.00819664 | 3.03905160 | 3.04810080 | 0.00904919 |
| P | U | NE | 1 | 0.24471016 | -0.06013889 | -0.30484905 | 0.24471016 | -0.06013889 | -0.30484905 |
| P | U | RC | 2 | -0.03271680 | 0.07003719 | 0.10275398 | -0.03271680 | 0.07003719 | 0.10275398 |
| P | U | WW | 235 | -2.34909663 | -2.32759627 | 0.02150035 | -2.34909663 | -2.32742231 | 0.02167432 |

均值按该状态实际事件数加权；空状态为NA。这里没有新增高低置信阈值、margin区间搜索或选择最有利的竞争类。

## 12. 所有非零方向与选0政策

| 家族 | 候选ψ | 均匀CE | 候选CE | ΔCE | ΔBrier | ΔF1_U | ΔF1_C | 修复 | 新增 | WW换类 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D | -1 | 0.51134255 | 0.51174071 | 0.00039816 | 0.00005399 | 0.00266900 | 0.00099065 | 10 | 6 | 0 |
| D | 1 | 0.51134255 | 0.51176996 | 0.00042741 | 0.00028779 | -0.00328198 | 0.00058028 | 4 | 6 | 1 |
| G | -1 | 0.51000916 | 0.51181337 | 0.00180421 | 0.00091538 | -0.00403878 | 0.00041525 | 10 | 11 | 3 |
| G | 1 | 0.51000916 | 0.50986101 | -0.00014814 | -0.00009584 | -0.00546708 | -0.00104076 | 6 | 13 | 4 |
| P | -1 | 0.51134255 | 0.51585622 | 0.00451367 | 0.00234817 | -0.00190395 | -0.00064732 | 5 | 8 | 1 |
| P | 1 | 0.51134255 | 0.50883912 | -0.00250343 | -0.00151663 | 0.00212221 | 0.00116239 | 8 | 4 | 2 |

| 家族 | 选−1组 | 选0组 | 选+1组 |
| --- | --- | --- | --- |
| D | 8 | 2 | 10 |
| G | 7 | 3 | 10 |
| P | 7 | 0 | 13 |

G有3组、D有2组选0；它们对应30个scope×family、720行精确零变化，完整保留在8640选后分母中。非零选后7920行与720自比较组成完整政策视图。选0不要求新训练，也不被静默删除。

## 13. 既有排名诊断的复用

| 家族 | 库内F1潜在正组 | 三候选F1全同组 | CE选后F1正组 | 零组 | 负组 | CE选择非F1最优组 | 开发oracle潜在均值 | CE选后F1变化均值 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D | 5 | 8 | 2 | 13 | 5 | 9 | 0.00427030 | -0.00145506 |
| G | 6 | 4 | 3 | 10 | 7 | 8 | 0.00412770 | -0.00517980 |
| P | 7 | 7 | 5 | 13 | 2 | 4 | 0.00441370 | 0.00136626 |

此表直接复用已封存源内排名诊断，不新运行oracle搜索。开发oracle是在同一开发集上描述有限候选库可达到的最好分数，不是可部署政策、独立成功证据或H重新选择。

D4完整60行机制连接表：[selection-mechanism-summary.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/selection-mechanism-summary.csv)；包含原选ψ、CE/Brier、四格加权贡献、修复／新增、C/U竞争、F1和原排名字段。

## 14. 工程、计时与预算

本轮采用Pytorch312现有NumPy/pandas/Arrow执行CPU冻结表运算，无新增依赖。没有训练或分类推理，故不再重复CUDA、LR、Hessian或隐式梯度验收。授权独立累计1小时，包含实现、先导、全量与收尾；先导局部10分钟计入总额，累计预留最后2分钟收尾。

实际计时（秒）及资格凭据：

```json
{
  "qualification": {
    "engineering": {
      "business_performance_gate": false,
      "candidate_rows": 3456,
      "input_rows": 5184,
      "local_seconds": 22.469000000040978,
      "passed": true,
      "remaining_scopes": 96,
      "scope_count": 24,
      "selected_rows": 1728,
      "source_read": {
        "columns": 45,
        "compared_to_original48_signature": false,
        "full_global_unique_check": false,
        "passed": true,
        "projected_frame_sha256": "252a2ac26d4adbec0f576826af8746461fbb67953138fc33e899bd53480cb76c",
        "replay_max_abs": {
          "Brier": 0.0,
          "CE": 0.0,
          "confidence": 0.0,
          "logp": 3.552713678800501e-15,
          "probability": 4.440892098500626e-16,
          "probability_sum": 4.440892098500626e-16,
          "top_two_margin": 0.0,
          "true_margin": 0.0,
          "true_probability": 0.0
        },
        "rows": 5184,
        "scopes": 24,
        "signature_purpose": "MUD1-filtered45-source-diagnostic-v1",
        "unique_contents": 12,
        "unique_visits": 192
      }
    },
    "full_source": {
      "columns": 45,
      "compared_to_original48_signature": false,
      "full_global_unique_check": true,
      "passed": true,
      "projected_frame_sha256": "be953fb1fd16475b50962dbe37059cec37da5132b6bd70f515c4cd4fa2b49912",
      "replay_max_abs": {
        "Brier": 0.0,
        "CE": 0.0,
        "confidence": 0.0,
        "logp": 3.552713678800501e-15,
        "probability": 4.440892098500626e-16,
        "probability_sum": 4.440892098500626e-16,
        "top_two_margin": 0.0,
        "true_margin": 0.0,
        "true_probability": 0.0
      },
      "rows": 25920,
      "scopes": 120,
      "signature_purpose": "MUD1-filtered45-source-diagnostic-v1",
      "unique_contents": 18,
      "unique_visits": 288
    },
    "independent": {
      "H_reads": 0,
      "candidate_rows": 17280,
      "checked_four_state_rows": 43200,
      "checked_group_F1_rows": 180,
      "checked_loss_units": 1800,
      "checked_mask_F1_rows": 540,
      "exact_accuracy_count_checks": 1800,
      "forbidden_target_U_reads": 0,
      "full_six_class_CM_used": true,
      "independent_implementation": true,
      "mask_F1_before_group_average": true,
      "max_errors": {
        "CU_quality_addback": 2.0816681711721685e-17,
        "absolute_change": 6.938893903907228e-18,
        "conditional_change": 0.0,
        "conditional_contribution": 6.938893903907228e-18,
        "gross_gain": 6.938893903907228e-18,
        "gross_harm": 6.938893903907228e-18,
        "gross_share": 2.220446049250313e-16,
        "group_F1": 2.220446049250313e-16,
        "loss_after": 0.0,
        "loss_before": 0.0,
        "loss_delta": 0.0,
        "mask_F1": 0.0,
        "saved_delta_max": 0.0,
        "state_addback": 6.938893903907228e-18,
        "state_conditional": 0.0,
        "state_contribution": 6.938893903907228e-18,
        "state_quality": 1.1102230246251565e-16
      },
      "model_reads": 0,
      "new_H_scoring": 0,
      "new_error_role_events_in_candidate_and_selected": 66,
      "new_inference": 0,
      "new_training": 0,
      "old_input_package_reads": 0,
      "owns_only_sealed_derived_tables": true,
      "passed": true,
      "policy_groups": 20,
      "producer_math_modules_imported": false,
      "raw_feature_reads": 0,
      "repaired_role_events_in_candidate_and_selected": 62,
      "schema": "MUD1-independent-owned-table-replay-v1",
      "selected_rows": 8640,
      "selected_uniform_rows": 720,
      "source_scopes": 120
    },
    "passed": true,
    "serialization_interface_repair": {
      "changed_files": [
        "artifacts.py",
        "run.py"
      ],
      "cumulative_seconds": 3600,
      "inventory_sha256": "b926681b6df758bf0bf1c159bc02aacbfb4c6bf46f6a689ed8de17de38db9fb3",
      "original_partitions": [
        "outputs/material-utility-source-diagnostic-mud1/run-01/partitions/pilot-f0-all24/complete.json",
        "outputs/material-utility-source-diagnostic-mud1/run-01/partitions/remaining-f1-f4-96/complete.json"
      ],
      "original_source_sha256": "9075a847179021e6104f8d843b82000de4071bc41b786cb84f8af9366e4cddb8",
      "original_stops_preserved": true,
      "passed": true,
      "reason": "Parquet normalized nullable numeric object shares to float64; restore authenticated pandas metadata and require original exact fingerprint",
      "recomputed_partition_math": false,
      "recovery_source_sha256": "88b9fb2ea58ea15634dc4811e1159540238d97708bcf425c37a28b7ab007702a",
      "synthetic": {
        "artificial_only": true,
        "no_tolerance_relaxation": true,
        "nullable_numeric_object_roundtrip": true,
        "passed": true,
        "unchanged_original_fingerprint": true
      },
      "unchanged_numerical_modules": true
    }
  },
  "timing": {
    "activity_seconds_before_report": 1139.3042607307434,
    "hard_seconds": 3600,
    "origin": {
      "actual_H_reads_authorized": false,
      "hard_seconds": 3600,
      "includes_code_preparation": true,
      "new_training_authorized": false,
      "pilot_local_seconds": 600,
      "scope": "MUD1 D0-D5 source frozen diagnostic only",
      "started_local": "2026-10-31T17:18:26.654947+08:00",
      "started_unix": 1793438306.654947
    },
    "phases": [
      {
        "phase": "R1-sealed-partition-type-readback-repair",
        "seconds": 0.7499926998279989
      },
      {
        "phase": "D4-full-table-merge-and-contract-addback",
        "seconds": 3.065926200011745
      },
      {
        "phase": "D5-independent-process",
        "seconds": 8.08028810005635
      }
    ],
    "pilot_local_seconds": 22.469000000040978,
    "versions": {
      "CPU_table_diagnostic": true,
      "CUDA_initialized": false,
      "Torch_imported": false,
      "executable": "D:\\Tools\\Anaconda\\envs\\Pytorch312\\python.exe",
      "numpy": "2.0.1",
      "pandas": "2.2.3",
      "platform": "win32",
      "pyarrow": "24.0.0",
      "python": "3.12.8 | packaged by Anaconda, Inc. | (main, Dec 11 2024, 16:48:34) [MSC v.1929 64 bit (AMD64)]"
    }
  }
}
```

## 15. 结果的解释层级

本轮能够定位同一开发候选的CE/Brier变化发生在何种决策状态、C/U竞争和margin位置；能够验证修复与新增的抵消，以及保留全部选0政策后的实际分母。所有结果仍条件于既有有限候选与固定充分训练模型。

不能由本诊断推断某条训练父访问的因果贡献、最优父权重政策、未见部署收益、外部验证、鲁棒性或新的H分类增量。两个非零方向和选择组都共享有限内容，不产生额外独立重复。没有bootstrap、显著性检验、等效性检验或H重选。

若损失改善主要来自原本正确访问的概率变化，应如实保留其概率用途，同时收紧分类修复解释；若既有候选确有修复而被CE排序错过，只能提出另行登记的同库选择敏感性。若作用取决于具体竞争类，标量困难差尚不足以直接代表任务效用。本轮不自动授权新训练、KL网格或扩大权重幅度。

## 16. 可复核产物

以下均为本次MUD1自有命名空间的已认证派生表；原始MUR1参数、H预测和报告未被本报告打开。

- `competition-CU_competition`：[competition-CU_competition.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/competition-CU_competition.parquet)，180行。

- `competition-confusion_changes`：[competition-confusion_changes.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/competition-confusion_changes.parquet)，19440行。

- `competition-group_F1`：[competition-group_F1.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/competition-group_F1.parquet)，180行。

- `competition-margin_summary`：[competition-margin_summary.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/competition-margin_summary.parquet)，1440行。

- `competition-margin_visit_changes`：[competition-margin_visit_changes.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/competition-margin_visit_changes.parquet)，25920行。

- `competition-mask_F1`：[competition-mask_F1.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/competition-mask_F1.parquet)，540行。

- `competition-membership_transition_counts`：[competition-membership_transition_counts.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/competition-membership_transition_counts.parquet)，5760行。

- `competition-transition_counts`：[competition-transition_counts.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/competition-transition_counts.parquet)，116640行。

- `loss-conditional_loss`：[loss-conditional_loss.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/loss-conditional_loss.parquet)，10800行。

- `loss-group_loss`：[loss-group_loss.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/loss-group_loss.parquet)，180行。

- `loss-mask_loss`：[loss-mask_loss.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/loss-mask_loss.parquet)，540行。

- `loss-scope_loss`：[loss-scope_loss.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/loss-scope_loss.parquet)，1080行。

- `loss-state_contributions`：[loss-state_contributions.parquet](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/diagnostic/tables/loss-state_contributions.parquet)，43200行。


机器可读汇总：[summary.json](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/material-utility-source-diagnostic-mud1/run-01/summary.json)。完整输入authority、访问日志、预算、代码快照和独立核验由本次运行完成凭据绑定。
