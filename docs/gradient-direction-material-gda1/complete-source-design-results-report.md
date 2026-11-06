# GDA1：判别梯度方向材料评分——完整源内实验报告

日期：2026-10-31。本文报告120个源内任务的固定对照、开发选择和真实source-query评价；不包含实际H结果。

## 1. 核心结果

本轮只改变父访问评分及其固定三方向权重政策，全部使用同一份P生成材料。下表F1、准确率为百分数；相应差为百分点；CE为自然对数损失，Brier为六类平方误差之和。所有主指标先合并两inner的完整六类混淆矩阵，再三mask及20政策组等权。

| 方法 | CE | Brier | U-F1 % | C-F1 % | 六类F1 % | 正确率 % | 最差query部署U-F1 % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CE | 0.506878 | 0.231505 | 81.483864 | 86.317758 | 84.706460 | 85.069444 | 76.982427 |
| GP | 0.508205 | 0.231175 | 81.378526 | 86.371550 | 84.707209 | 85.069444 | 76.093538 |
| GG | 0.508282 | 0.231309 | 81.135367 | 86.226939 | 84.529749 | 84.895833 | 75.843538 |
| XI | 0.508335 | 0.231152 | 81.474478 | 86.574251 | 84.874327 | 85.243056 | 76.347507 |
| GS | 0.511213 | 0.232581 | 81.439049 | 86.424872 | 84.762931 | 85.104167 | 76.667742 |
| uniform | 0.511343 | 0.232646 | 81.347238 | 86.243927 | 84.611697 | 84.965278 | 76.689387 |
| S4 | 0.570957 | 0.261025 | 77.646367 | 84.962791 | 82.523983 | 83.020833 | 70.092910 |


同父梯度评分相对均匀材料的开发U-F1点估计为正，但相对原CE差评分并未形成同向优势；单纯改变评分含义的增量仍有限。
GP未在开发U-F1上超过输入余弦控制，现有结果不足以将作用归因于梯度方向超出普通输入几何的价值。
组级或评分归属置换控制至少有一项未被GP点估计超过，因此精确评分身份的独立增量尚不能据此成立。
GP的C实践范围全部通过；该筛查分别相对uniform和S4、按真实query部署进行，只描述本轮开发结果。

## 2. 研究问题与既有结果的关系

MUD1发现旧P权重政策的gross CE改善主要发生在错误→错误状态，实际类别改变很少。GDA1据此检验：在冻结S-4参照下，用生成M8与同父真实源post的数据梯度方向一致性替代CE大小差，是否更能产生真实post业务分类用途。

本轮的判别梯度分数是训练内、参考相关的局部一致性，不是某个训练父访问的因果效用，不是验证集影响函数，也不是充分重训后的精确收益导数。没有新增双层优化、Hessian求导、生成器训练或神经网络容量。

## 3. 数据、任务和独立单位

| 项目 | 固定配置 |
| --- | --- |
| 部署 | SS、VLESS、Trojan、VMess四个TCP部署 |
| 原队列 | 30内容×4部署×4重复=480次不同访问 |
| 业务 | Bing搜索、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索、YouTube播放 |
| 划分 | 五折全局内容；同内容的部署、重复、两侧及flow整体划分 |
| source任务 | 120=5折×4实际排除部署×3mask×2inner |
| 每任务训练资源 | 两源144访问＋伪目标C48访问 |
| 每任务查询 | 六内容24访问，每类4，U8/C16 |
| 所有source-query不同内容/访问 | 18内容、288次访问 |
| 原表示 | Z167-POS=H96+T11+Q60-POS |

46080条逻辑评分行、角色复用、M8和候选方向均不是新增独立样本；它们不能用作独立重复来缩小区间。source-query同时承担有限政策选择，因此选后结果属于开发证据。

## 4. 角色目标与实际query部署

| 实际排除目标／角色组织 | query真实伪目标部署 | 任务数 |
| --- | --- | --- |
| shadowsocks | vless | 30 |
| trojan | vmess | 30 |
| vless | trojan | 30 |
| vmess | shadowsocks | 30 |


role_target／excluded_deployment用于合法政策隔离，不是该组query真正来自的部署。报告中的部署分项使用query_deployment。不能把source中的outer字段当作实际H评价。

## 5. 原风险与模型配置

分类器保持六类LR，167输入，6×167权重和6偏置。t=4，lambda_x=0.0025，bias不惩罚，tau=0。生成器、尺度、P native M8、X/A/N/T行序和原质量均固定。

| 每类内部质量（再乘1/6） | X真实源post | A原CORAL源post | T真实伪目标C-post | N原P生成M8 |
| --- | ---: | ---: | ---: | ---: |
| C四类 | 1/4 | 9/40 | 1/2 | 1/40 |
| U两类 | 1/2 | 9/20 | 0 | 1/20 |

总生成质量恒为1/30，source原风险1488行。损失是sum(mass_i×CE_i)+0.0025||W||²，不再除以行数、父数、M8或类别数。所有臂共用P材料；GG不是旧G生成器，GS不是完全无配对的整条管线。

## 6. 梯度评分和数值约定

令a(x)=[x;1]，H(x,y)=(softmax(S4(x))−onehot_y)a(x)^T，保留6×168原坐标数据梯度。它包括bias列，不包含L2梯度或训练质量，不在Cholesky预条件坐标计算。

GP先对同父八视图的H取等权平均，再与同父X行H取Frobenius余弦。GG将同内容×源部署四个真实X梯度先按原父质量平均，得到匿名组中心；组中心包含当前重复。XI比较平均生成augmented输入与同父真实augmented输入的余弦。CE沿原生成平均CE减同父真实X CE。

教师S-4及全部参数固定，评分不是OOF。对所需范数≤1e−12的未定义方向，该家族业务×源部署cell整体回到乘子1；不加分母epsilon、不删除父访问。NaN/Inf及超出登记舍入范围的余弦为工程错误。

每业务×源部署内，按原生成父质量标准化，u=tanh(psi×z)，w=1+0.5(u−weighted_mean(u))/(1+abs(weighted_mean(u)))。psi仅−1、0、+1；最终乘子[0.5,1.5]，cell总质量和父内M8共同乘子保持。

GS对每个GP方向的最终乘子按既有种子2026103102跨内容循环置换，保持业务、源部署、重复位置、乘子集合及质量。它先拟合两个非零候选，最后继承GP方向，不单独用query选择更有利的置换。

## 7. 对照矩阵、预算和实际执行

| 方法 | 评分／分配 | 与GP的比较目的 |
| --- | --- | --- |
| uniform | 原L-P-4均匀父乘子 | 是否改善有效旧方案 |
| CE | 原CE差 | 是否改善评分定义 |
| GP | 同父数据梯度方向 | 主候选 |
| GG | 同内容同部署梯度中心 | 精确实例目标是否必要 |
| XI | 同父输入余弦 | 是否超出普通输入几何 |
| GS | GP最终乘子归属置换 | 条件分配是否有作用 |
| S4 | 冻结纯post参照 | 单侧监督参照 |

候选有1800个家族×方向逻辑端点，但零方向共享uniform；去重后1320个候选风险，含360个可兼容旧CE及uniform。新拟合上限960，其中先导192、剩余最多768。另120个S4为冻结参照，不新增教师训练。逻辑候选43200行，加S4为46080；非重复候选31680行，加S4为34560。实际新拟合、别名及重推理数量见工程/完整验收，不能把逻辑端点称作新训练次数。

执行顺序为：恢复合同与源码认证→先导端点核验复用→剩余96任务充分拟合→全部模型和逻辑别名封存→META-post推理及兼容旧预测复用→全部预测封存→META标签评分→固定政策选择→完整诊断及独立封存。实际H没有进入任何阶段。

## 8. 固定选择规则及全部方向

20个(outer,excluded_deployment)政策组各包含三mask×两inner六任务。CE、GP、GG、XI分别最小化完整六类CE，共80次有限选择；GS继承20次GP选择。并列容差1e−12，优先0、−1、+1。不同外层折、实际排除目标及遮蔽角色的目标C不得越权池化。

候选包含uniform，因此同一开发集上的选后CE不升是选择规则的直接结果；它不是评分有效性的独立证据。不把两个inner互换包装成新的独立验证。

| 家族 | 固定方向 | CE | Brier | U-F1 % | C-F1 % | 六类F1 % |
| --- | --- | --- | --- | --- | --- | --- |
| CE | -1 | 0.515856 | 0.234994 | 81.156843 | 86.179195 | 84.505078 |
| CE | 0 | 0.511343 | 0.232646 | 81.347238 | 86.243927 | 84.611697 |
| CE | 1 | 0.508839 | 0.231129 | 81.559459 | 86.360166 | 84.759930 |
| GG | -1 | 0.510932 | 0.232687 | 81.046747 | 86.094583 | 84.411971 |
| GG | 0 | 0.511343 | 0.232646 | 81.347238 | 86.243927 | 84.611697 |
| GG | 1 | 0.513655 | 0.233463 | 81.173504 | 86.294261 | 84.587342 |
| GP | -1 | 0.512047 | 0.233024 | 81.062391 | 86.337100 | 84.578864 |
| GP | 0 | 0.511343 | 0.232646 | 81.347238 | 86.243927 | 84.611697 |
| GP | 1 | 0.512959 | 0.233072 | 81.173023 | 86.280623 | 84.578090 |
| GS | -1 | 0.512911 | 0.233452 | 81.383902 | 86.356538 | 84.698993 |
| GS | 0 | 0.511343 | 0.232646 | 81.347238 | 86.243927 | 84.611697 |
| GS | 1 | 0.510774 | 0.232248 | 81.380893 | 86.302288 | 84.661823 |
| S4 | 0 | 0.570957 | 0.261025 | 77.646367 | 84.962791 | 82.523983 |
| XI | -1 | 0.512826 | 0.233221 | 81.208301 | 86.421269 | 84.683613 |
| XI | 0 | 0.511343 | 0.232646 | 81.347238 | 86.243927 | 84.611697 |
| XI | 1 | 0.512211 | 0.232860 | 81.244452 | 86.406502 | 84.685819 |


| 家族 | 选中方向 | 20组数量 |
| --- | --- | --- |
| CE | -1 | 7 |
| CE | 0 | 0 |
| CE | 1 | 13 |
| GP | -1 | 8 |
| GP | 0 | 4 |
| GP | 1 | 8 |
| GG | -1 | 7 |
| GG | 0 | 4 |
| GG | 1 | 9 |
| XI | -1 | 8 |
| XI | 0 | 4 |
| XI | 1 | 8 |
| GS | -1 | 8 |
| GS | 0 | 4 |
| GS | 1 | 8 |


| 政策组 | query部署 | CE ψ | GP ψ | GG ψ | XI ψ | GS跟随ψ |
| --- | --- | --- | --- | --- | --- | --- |
| 0/shadowsocks | vless | 1 | 1 | 0 | 0 | 1 |
| 0/trojan | vmess | -1 | 1 | 1 | 1 | 1 |
| 0/vless | trojan | -1 | 1 | 1 | 1 | 1 |
| 0/vmess | shadowsocks | 1 | 0 | 0 | 0 | 0 |
| 1/shadowsocks | vless | 1 | 0 | -1 | 0 | 0 |
| 1/trojan | vmess | 1 | -1 | -1 | -1 | -1 |
| 1/vless | trojan | 1 | 1 | 1 | 1 | 1 |
| 1/vmess | shadowsocks | 1 | -1 | -1 | -1 | -1 |
| 2/shadowsocks | vless | -1 | -1 | 1 | -1 | -1 |
| 2/trojan | vmess | -1 | -1 | 1 | -1 | -1 |
| 2/vless | trojan | -1 | 1 | 1 | 1 | 1 |
| 2/vmess | shadowsocks | 1 | -1 | -1 | -1 | -1 |
| 3/shadowsocks | vless | 1 | 1 | 0 | 1 | 1 |
| 3/trojan | vmess | -1 | -1 | -1 | -1 | -1 |
| 3/vless | trojan | -1 | -1 | -1 | -1 | -1 |
| 3/vmess | shadowsocks | 1 | -1 | -1 | -1 | -1 |
| 4/shadowsocks | vless | 1 | 0 | 1 | 1 | 0 |
| 4/trojan | vmess | 1 | 1 | 1 | 1 | 1 |
| 4/vless | trojan | 1 | 1 | 1 | 1 | 1 |
| 4/vmess | shadowsocks | 1 | 0 | 0 | 0 | 0 |


## 9. 主要开发比较

| 比较 | ΔU-F1 pp | ΔC-F1 pp | Δ六类F1 pp | ΔCE | ΔBrier | 修复 | 新增错误 | WW换类 | 预测换类 | U-F1正组 | 零组 | 负组 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GP-uniform | 0.031288 | 0.127623 | 0.095512 | -0.003137 | -0.001471 | 7 | 4 | 0 | 11 | 4 | 14 | 2 |
| GP-CE | -0.105338 | 0.053792 | 0.000749 | 0.001328 | -0.000330 | 8 | 8 | 3 | 19 | 3 | 12 | 5 |
| GP-GG | 0.243159 | 0.144611 | 0.177460 | -0.000076 | -0.000134 | 7 | 2 | 2 | 11 | 6 | 13 | 1 |
| GP-GS | -0.060523 | -0.053322 | -0.055722 | -0.003008 | -0.001406 | 5 | 6 | 0 | 11 | 3 | 14 | 3 |
| GP-XI | -0.095952 | -0.202701 | -0.167118 | -0.000129 | 0.000024 | 1 | 6 | 0 | 7 | 1 | 17 | 2 |
| GP-S4 | 3.732159 | 1.408759 | 2.183226 | -0.062751 | -0.029850 | 102 | 43 | 18 | 163 | 17 | 0 | 3 |


差值始终为GP减参照；F1正值改善，CE/Brier负值改善。没有新bootstrap、确认性区间、p值或等效性判断。所有比较共用有限内容，不能把组数或预测行数当作独立重复。

## 10. 真实query部署分项及C实践范围

| 方法 | 真实query部署 | U-F1 % | C-F1 % | 六类F1 % | CE | Brier |
| --- | --- | --- | --- | --- | --- | --- |
| CE | shadowsocks | 76.982427 | 86.357497 | 83.232474 | 0.431077 | 0.231998 |
| CE | trojan | 86.567769 | 89.687679 | 88.647709 | 0.338006 | 0.156829 |
| CE | vless | 79.649716 | 81.242078 | 80.711291 | 0.791833 | 0.313025 |
| CE | vmess | 82.735546 | 87.983777 | 86.234367 | 0.466596 | 0.224168 |
| GP | shadowsocks | 76.093538 | 86.314542 | 82.907541 | 0.436310 | 0.235169 |
| GP | trojan | 87.249698 | 90.030544 | 89.103595 | 0.336113 | 0.154442 |
| GP | vless | 79.521511 | 81.307437 | 80.712129 | 0.795494 | 0.313320 |
| GP | vmess | 82.649357 | 87.833678 | 86.105571 | 0.464904 | 0.221770 |
| GG | shadowsocks | 75.843538 | 86.024868 | 82.631091 | 0.435913 | 0.235305 |
| GG | trojan | 86.833031 | 89.994596 | 88.940741 | 0.337110 | 0.155102 |
| GG | vless | 79.521511 | 81.318331 | 80.719391 | 0.793699 | 0.312477 |
| GG | vmess | 82.343389 | 87.569963 | 85.827772 | 0.466405 | 0.222353 |
| XI | shadowsocks | 76.347507 | 86.582991 | 83.171163 | 0.436801 | 0.235297 |
| XI | trojan | 87.471920 | 90.336917 | 89.381918 | 0.336001 | 0.154458 |
| XI | vless | 79.429128 | 81.351010 | 80.710383 | 0.795068 | 0.313130 |
| XI | vmess | 82.649357 | 88.026087 | 86.233844 | 0.465469 | 0.221722 |
| GS | shadowsocks | 76.667742 | 86.360560 | 83.129621 | 0.440284 | 0.236957 |
| GS | trojan | 86.831397 | 89.615511 | 88.687473 | 0.338026 | 0.155818 |
| GS | vless | 79.521511 | 81.500434 | 80.840793 | 0.795570 | 0.313221 |
| GS | vmess | 82.735546 | 88.222982 | 86.393837 | 0.470973 | 0.224330 |
| uniform | shadowsocks | 76.689387 | 86.448210 | 83.195269 | 0.439942 | 0.236436 |
| uniform | trojan | 86.805254 | 89.846176 | 88.832535 | 0.339280 | 0.156054 |
| uniform | vless | 79.354845 | 81.000248 | 80.451780 | 0.796358 | 0.313816 |
| uniform | vmess | 82.539467 | 87.681074 | 85.967205 | 0.469790 | 0.224278 |
| S4 | shadowsocks | 70.092910 | 83.441435 | 78.991927 | 0.626073 | 0.304631 |
| S4 | trojan | 83.705745 | 90.353959 | 88.137888 | 0.359038 | 0.174354 |
| S4 | vless | 78.557064 | 79.900343 | 79.452583 | 0.789385 | 0.319864 |
| S4 | vmess | 78.229749 | 86.155428 | 83.513535 | 0.509330 | 0.245253 |


| 方法 | 参照 | 范围 | query部署 | ΔC-F1 pp | 允许下限pp | 通过 |
| --- | --- | --- | --- | --- | --- | --- |
| CE | uniform | overall | NA | 0.073831 | -1.000000 | 是 |
| CE | uniform | query_deployment | shadowsocks | -0.090712 | -2.000000 | 是 |
| CE | uniform | query_deployment | trojan | -0.158497 | -2.000000 | 是 |
| CE | uniform | query_deployment | vless | 0.241830 | -2.000000 | 是 |
| CE | uniform | query_deployment | vmess | 0.302703 | -2.000000 | 是 |
| CE | S4 | overall | NA | 1.354967 | -1.000000 | 是 |
| CE | S4 | query_deployment | shadowsocks | 2.916062 | -2.000000 | 是 |
| CE | S4 | query_deployment | trojan | -0.666280 | -2.000000 | 是 |
| CE | S4 | query_deployment | vless | 1.341735 | -2.000000 | 是 |
| CE | S4 | query_deployment | vmess | 1.828350 | -2.000000 | 是 |
| GP | uniform | overall | NA | 0.127623 | -1.000000 | 是 |
| GP | uniform | query_deployment | shadowsocks | -0.133668 | -2.000000 | 是 |
| GP | uniform | query_deployment | trojan | 0.184368 | -2.000000 | 是 |
| GP | uniform | query_deployment | vless | 0.307190 | -2.000000 | 是 |
| GP | uniform | query_deployment | vmess | 0.152604 | -2.000000 | 是 |
| GP | S4 | overall | NA | 1.408759 | -1.000000 | 是 |
| GP | S4 | query_deployment | shadowsocks | 2.873107 | -2.000000 | 是 |
| GP | S4 | query_deployment | trojan | -0.323415 | -2.000000 | 是 |
| GP | S4 | query_deployment | vless | 1.407094 | -2.000000 | 是 |
| GP | S4 | query_deployment | vmess | 1.678250 | -2.000000 | 是 |
| GG | uniform | overall | NA | -0.016987 | -1.000000 | 是 |
| GG | uniform | query_deployment | shadowsocks | -0.423342 | -2.000000 | 是 |
| GG | uniform | query_deployment | trojan | 0.148420 | -2.000000 | 是 |
| GG | uniform | query_deployment | vless | 0.318083 | -2.000000 | 是 |
| GG | uniform | query_deployment | vmess | -0.111111 | -2.000000 | 是 |
| GG | S4 | overall | NA | 1.264148 | -1.000000 | 是 |
| GG | S4 | query_deployment | shadowsocks | 2.583433 | -2.000000 | 是 |
| GG | S4 | query_deployment | trojan | -0.359362 | -2.000000 | 是 |
| GG | S4 | query_deployment | vless | 1.417987 | -2.000000 | 是 |
| GG | S4 | query_deployment | vmess | 1.414535 | -2.000000 | 是 |
| XI | uniform | overall | NA | 0.330324 | -1.000000 | 是 |
| XI | uniform | query_deployment | shadowsocks | 0.134781 | -2.000000 | 是 |
| XI | uniform | query_deployment | trojan | 0.490741 | -2.000000 | 是 |
| XI | uniform | query_deployment | vless | 0.350763 | -2.000000 | 是 |
| XI | uniform | query_deployment | vmess | 0.345013 | -2.000000 | 是 |
| XI | S4 | overall | NA | 1.611460 | -1.000000 | 是 |
| XI | S4 | query_deployment | shadowsocks | 3.141556 | -2.000000 | 是 |
| XI | S4 | query_deployment | trojan | -0.017042 | -2.000000 | 是 |
| XI | S4 | query_deployment | vless | 1.450667 | -2.000000 | 是 |
| XI | S4 | query_deployment | vmess | 1.870659 | -2.000000 | 是 |
| GS | uniform | overall | NA | 0.180945 | -1.000000 | 是 |
| GS | uniform | query_deployment | shadowsocks | -0.087650 | -2.000000 | 是 |
| GS | uniform | query_deployment | trojan | -0.230664 | -2.000000 | 是 |
| GS | uniform | query_deployment | vless | 0.500186 | -2.000000 | 是 |
| GS | uniform | query_deployment | vmess | 0.541908 | -2.000000 | 是 |
| GS | S4 | overall | NA | 1.462081 | -1.000000 | 是 |
| GS | S4 | query_deployment | shadowsocks | 2.919125 | -2.000000 | 是 |
| GS | S4 | query_deployment | trojan | -0.738447 | -2.000000 | 是 |
| GS | S4 | query_deployment | vless | 1.600091 | -2.000000 | 是 |
| GS | S4 | query_deployment | vmess | 2.067555 | -2.000000 | 是 |


实践范围分别相对uniform和S4：总体C-F1代价不超过1pp，各真实query部署不超过2pp。两套参照单独列出；只描述开发结果，不能替代未来实际H上的实践筛查，也不用于删除本轮不利角色。

## 11. 业务分项和完整混淆矩阵

| 方法 | 真实业务 | 角色事件 | 正确 | 召回 % | 汇总角色事件类别F1 % |
| --- | --- | --- | --- | --- | --- |
| CE | bing.com::search_results_view | 480 | 383 | 79.791667 | 83.442266 |
| CE | developer.mozilla.org::document_view | 480 | 373 | 77.708333 | 74.824473 |
| CE | github.com::repository_view | 480 | 438 | 91.250000 | 93.191489 |
| CE | wikipedia.org::article_view | 480 | 366 | 76.250000 | 78.456592 |
| CE | youtube.com::search_results_view | 480 | 459 | 95.625000 | 90.088322 |
| CE | youtube.com::video_playback | 480 | 431 | 89.791667 | 90.451207 |
| GP | bing.com::search_results_view | 480 | 383 | 79.791667 | 83.624454 |
| GP | developer.mozilla.org::document_view | 480 | 372 | 77.500000 | 74.474474 |
| GP | github.com::repository_view | 480 | 440 | 91.666667 | 93.418259 |
| GP | wikipedia.org::article_view | 480 | 364 | 75.833333 | 78.195489 |
| GP | youtube.com::search_results_view | 480 | 458 | 95.416667 | 90.157480 |
| GP | youtube.com::video_playback | 480 | 433 | 90.208333 | 90.585774 |
| GG | bing.com::search_results_view | 480 | 383 | 79.791667 | 83.533261 |
| GG | developer.mozilla.org::document_view | 480 | 370 | 77.083333 | 74.148297 |
| GG | github.com::repository_view | 480 | 439 | 91.458333 | 93.304995 |
| GG | wikipedia.org::article_view | 480 | 363 | 75.625000 | 77.813505 |
| GG | youtube.com::search_results_view | 480 | 457 | 95.208333 | 90.049261 |
| GG | youtube.com::video_playback | 480 | 433 | 90.208333 | 90.585774 |
| XI | bing.com::search_results_view | 480 | 385 | 80.208333 | 83.877996 |
| XI | developer.mozilla.org::document_view | 480 | 374 | 77.916667 | 74.800000 |
| XI | github.com::repository_view | 480 | 441 | 91.875000 | 93.630573 |
| XI | wikipedia.org::article_view | 480 | 364 | 75.833333 | 78.279570 |
| XI | youtube.com::search_results_view | 480 | 458 | 95.416667 | 90.157480 |
| XI | youtube.com::video_playback | 480 | 433 | 90.208333 | 90.775681 |
| GS | bing.com::search_results_view | 480 | 382 | 79.583333 | 83.315158 |
| GS | developer.mozilla.org::document_view | 480 | 372 | 77.500000 | 74.549098 |
| GS | github.com::repository_view | 480 | 438 | 91.250000 | 93.290735 |
| GS | wikipedia.org::article_view | 480 | 366 | 76.250000 | 78.540773 |
| GS | youtube.com::search_results_view | 480 | 460 | 95.833333 | 90.284593 |
| GS | youtube.com::video_playback | 480 | 433 | 90.208333 | 90.680628 |
| uniform | bing.com::search_results_view | 480 | 384 | 80.000000 | 83.478261 |
| uniform | developer.mozilla.org::document_view | 480 | 371 | 77.291667 | 74.423270 |
| uniform | github.com::repository_view | 480 | 438 | 91.250000 | 93.290735 |
| uniform | wikipedia.org::article_view | 480 | 365 | 76.041667 | 78.242229 |
| uniform | youtube.com::search_results_view | 480 | 458 | 95.416667 | 90.157480 |
| uniform | youtube.com::video_playback | 480 | 431 | 89.791667 | 90.261780 |
| S4 | bing.com::search_results_view | 480 | 380 | 79.166667 | 82.878953 |
| S4 | developer.mozilla.org::document_view | 480 | 340 | 70.833333 | 69.246436 |
| S4 | github.com::repository_view | 480 | 438 | 91.250000 | 93.290735 |
| S4 | wikipedia.org::article_view | 480 | 351 | 73.125000 | 73.662120 |
| S4 | youtube.com::search_results_view | 480 | 447 | 93.125000 | 88.866799 |
| S4 | youtube.com::video_playback | 480 | 435 | 90.625000 | 90.342679 |


上表将同业务角色事件汇总，用于定位类别错误；它与主指标按mask、政策组等权的F1口径不同。完整6×6计数保存在selected_confusion，全部候选mask混淆矩阵保存在candidate_mask_confusion，不做只保留U真类行的简化二分类。

## 12. 错误修复、概率变化和C/U竞争

RC为错误→正确，NE为正确→错误，CC为正确→正确，WW为错误→错误。准确率净变化满足修复减新增；F1不可按四格相加。下表为CE对完整六类原质量的加权贡献，空状态贡献0、状态内均值NA。gross比例以所有改善／损害的绝对量为分母，不除以净ΔCE。

| 比较 | 状态 | 角色事件 | 状态内ΔCE | 加权ΔCE贡献 | gross改善 | gross损害 | gross改善份额 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GP-uniform | CC | 2443 | -0.001030 | -0.000874 | 0.002335 | 0.001461 | 0.312607 |
| GP-uniform | RC | 7 | -0.155628 | -0.000378 | 0.000378 | 0.000000 | 0.050642 |
| GP-uniform | NE | 4 | 0.041707 | 0.000058 | 0.000001 | 0.000058 | 0.000076 |
| GP-uniform | WW | 426 | -0.013136 | -0.001943 | 0.004756 | 0.002812 | 0.636675 |
| GP-CE | CC | 2442 | -0.000368 | -0.000312 | 0.003366 | 0.003054 | 0.372010 |
| GP-CE | RC | 8 | -0.207034 | -0.000575 | 0.000577 | 0.000002 | 0.063754 |
| GP-CE | NE | 8 | 0.077129 | 0.000214 | 0.000000 | 0.000214 | 0.000000 |
| GP-CE | WW | 422 | 0.013652 | 0.002000 | 0.005105 | 0.007105 | 0.564237 |
| GP-GG | CC | 2443 | -0.000244 | -0.000207 | 0.002120 | 0.001914 | 0.326224 |
| GP-GG | RC | 7 | -0.076480 | -0.000186 | 0.000186 | 0.000000 | 0.028599 |
| GP-GG | NE | 2 | 0.072564 | 0.000050 | 0.000000 | 0.000050 | 0.000000 |
| GP-GG | WW | 428 | 0.001790 | 0.000266 | 0.004194 | 0.004460 | 0.645178 |
| GP-GS | CC | 2445 | -0.001201 | -0.001020 | 0.003123 | 0.002103 | 0.351699 |
| GP-GS | RC | 5 | -0.178533 | -0.000310 | 0.000310 | 0.000000 | 0.034908 |
| GP-GS | NE | 6 | 0.070006 | 0.000146 | 0.000000 | 0.000146 | 0.000000 |
| GP-GS | WW | 424 | -0.012388 | -0.001824 | 0.005446 | 0.003622 | 0.613392 |
| GP-XI | CC | 2449 | 0.000032 | 0.000027 | 0.000498 | 0.000526 | 0.244639 |
| GP-XI | RC | 1 | -0.038419 | -0.000013 | 0.000013 | 0.000000 | 0.006548 |
| GP-XI | NE | 6 | 0.012639 | 0.000026 | 0.000001 | 0.000028 | 0.000645 |
| GP-XI | WW | 424 | -0.001152 | -0.000170 | 0.001524 | 0.001355 | 0.748168 |
| GP-S4 | CC | 2348 | -0.007347 | -0.005990 | 0.023223 | 0.017233 | 0.182649 |
| GP-S4 | RC | 102 | -0.783996 | -0.027767 | 0.027767 | 0.000000 | 0.218383 |
| GP-S4 | NE | 43 | 0.905162 | 0.013515 | 0.000000 | 0.013515 | 0.000000 |
| GP-S4 | WW | 387 | -0.316348 | -0.042509 | 0.076157 | 0.033647 | 0.598969 |


| 比较 | 原C→U | 新C→U | 原U→C | 新U→C |
| --- | --- | --- | --- | --- |
| GP-uniform | 65 | 63 | 232 | 232 |
| GP-CE | 63 | 63 | 231 | 232 |
| GP-GG | 66 | 63 | 234 | 232 |
| GP-GS | 64 | 63 | 232 | 232 |
| GP-XI | 62 | 63 | 231 | 232 |
| GP-S4 | 70 | 63 | 269 | 232 |


C→U误报减少可改善U precision，即使新的C预测仍然错误；WW跨集合也可改变F1而不改变正确数。完整三维真类×原预测×新预测和truth_U×predU_before×predU_after×状态保存在对应派生表。

## 13. 工程与独立数值验收

```json
{
  "actual_H_authorized": false,
  "full_source_authorized": true,
  "independent": {
    "GS_following_checks": 20,
    "H_reads": 0,
    "checked_CM_cells": 34560,
    "checked_C_practical_cost_rows": 50,
    "checked_four_state_loss_rows": 144,
    "checked_group_metrics": 320,
    "checked_mask_metrics": 960,
    "full_six_CM_before_inner_mask_aggregation": true,
    "independent_implementation": true,
    "independently_checked_direction_selections": 80,
    "logical_prediction_endpoints": 1920,
    "max_errors": {
      "Brier_from_raw_scores": 8.881784197001252e-16,
      "CE_from_raw_scores": 1.7763568394002505e-15,
      "CU_Brier": 5.551115123125783e-17,
      "CU_CE": 2.220446049250313e-16,
      "C_practical_delta": 2.220446049250313e-16,
      "comparison_Brier": 8.456776945386935e-18,
      "comparison_Brier_C": 1.1058862159352145e-17,
      "comparison_Brier_U": 4.85722573273506e-17,
      "comparison_CE": 3.599551212651875e-17,
      "comparison_CE_C": 9.713773839112316e-18,
      "comparison_CE_U": 6.10405823109339e-17,
      "comparison_F1_C": 1.734723475976807e-17,
      "comparison_F1_U": 1.6479873021779667e-17,
      "comparison_F1_all": 2.7755575615628914e-17,
      "comparison_accuracy": 0.0,
      "four_state_loss_addback": 1.734723475976807e-18,
      "group_Brier": 1.1102230246251565e-16,
      "group_Brier_C": 1.1102230246251565e-16,
      "group_Brier_U": 1.1102230246251565e-16,
      "group_CE": 2.220446049250313e-16,
      "group_CE_C": 2.220446049250313e-16,
      "group_CE_U": 4.440892098500626e-16,
      "group_F1_C": 2.220446049250313e-16,
      "group_F1_U": 2.220446049250313e-16,
      "group_F1_all": 2.220446049250313e-16,
      "group_accuracy": 0.0,
      "mask_Brier": 1.1102230246251565e-16,
      "mask_Brier_C": 5.551115123125783e-17,
      "mask_Brier_U": 1.1102230246251565e-16,
      "mask_CE": 2.220446049250313e-16,
      "mask_CE_C": 2.220446049250313e-16,
      "mask_CE_U": 4.440892098500626e-16,
      "mask_F1_C": 1.1102230246251565e-16,
      "mask_F1_U": 0.0,
      "mask_F1_all": 2.220446049250313e-16,
      "mask_accuracy": 0.0,
      "selected_CU_loss_addback": 1.3877787807814457e-17,
      "selected_group_Brier": 5.551115123125783e-17,
      "selected_group_Brier_C": 5.551115123125783e-17,
      "selected_group_Brier_U": 1.1102230246251565e-16,
      "selected_group_CE": 2.220446049250313e-16,
      "selected_group_CE_C": 1.1102230246251565e-16,
      "selected_group_CE_U": 4.440892098500626e-16,
      "selected_group_F1_C": 2.220446049250313e-16,
      "selected_group_F1_U": 2.220446049250313e-16,
      "selected_group_F1_all": 2.220446049250313e-16,
      "selected_group_accuracy": 0.0,
      "state_absolute_change": 1.3877787807814457e-17,
      "state_conditional_loss": 2.220446049250313e-16,
      "state_gross_gain": 1.3877787807814457e-17,
      "state_gross_harm": 3.469446951953614e-18,
      "state_gross_net_addback": 6.938893903907228e-18,
      "state_original_mass": 0.0,
      "state_weighted_loss": 6.938893903907228e-18,
      "summary_Brier": 5.551115123125783e-17,
      "summary_Brier_C": 2.7755575615628914e-17,
      "summary_Brier_U": 1.1102230246251565e-16,
      "summary_CE": 1.1102230246251565e-16,
      "summary_CE_C": 5.551115123125783e-17,
      "summary_CE_U": 2.220446049250313e-16,
      "summary_F1_C": 2.220446049250313e-16,
      "summary_F1_U": 2.220446049250313e-16,
      "summary_F1_all": 2.220446049250313e-16,
      "summary_accuracy": 2.220446049250313e-16
    },
    "model_loads": 0,
    "new_error_role_events_across_overlapping_comparisons": 69,
    "new_inference": 0,
    "new_scoring": 0,
    "new_training": 0,
    "old_package_reads": 0,
    "passed": true,
    "policy_groups": 20,
    "primary_comparisons": 6,
    "producer_math_imported": false,
    "query_pre_reads": 0,
    "raw_feature_reads": 0,
    "repaired_role_events_across_overlapping_comparisons": 130,
    "scored_rows": 46080,
    "selected_group_rows": 140,
    "selected_methods": 7,
    "source_development_only": true,
    "source_only": true,
    "source_scopes": 120,
    "target_U_training_numeric_reads": 0,
    "unique_contents": 18,
    "unique_visits": 288,
    "zero_alias_pair_checks": 480
  },
  "legacy_prediction_reuse": {
    "extra_frozen_inference_rows_vs_reuse_estimate": 8640,
    "new_LR_fits": 0,
    "reason": "Current recovery grants accepted source model references but no closed per-prediction input/coordinate equivalence certificate; replay same frozen classifiers after the source post barrier, without opening old predictions or scores.",
    "reused": false,
    "source_endpoint_parameters_compatible": true
  },
  "model_acceptance": {
    "H_reads": 0,
    "logical_models": 1920,
    "new_fits": 768,
    "passed": true,
    "physical_model_definitions": 1440,
    "pilot_original_new_fits_reused": 192,
    "reused_pilot_candidates": 264,
    "source_only": true,
    "source_query_reads_before_models": 0
  },
  "passed": true,
  "source_only": true
}
```


```json
{
  "GS_followed_GP": 20,
  "H_efficacy_claimed": false,
  "all_120_source_tasks": true,
  "all_20_policy_groups": true,
  "all_uniform_aliases_exact": true,
  "full_six_class_competition": true,
  "group_metric_rows": 320,
  "independent_direction_selections": 80,
  "mask_metric_rows": 960,
  "passed": true,
  "score_rows": 46080,
  "source_development_only": true
}
```


沿用原NR2政策：max_iter=4000、max_eval=20000、1024次LBFGS阶段、最多32次Newton收尾。原坐标最大梯度≤1e−5，原目标与梯度重放误差<1e−10；未更换L2坐标、bias政策或业务风险。

## 14. CUDA利用率、实际计时与预算

```json
{
  "all": {
    "memory_peak_MiB": 7441.0,
    "power_mean_W": 20.253219814241486,
    "samples": 323,
    "utilization_max": 73.0,
    "utilization_mean": 31.479876160990713
  },
  "errors": 0,
  "fit": {
    "memory_peak_MiB": 7317.0,
    "power_mean_W": 21.4702688172043,
    "samples": 186,
    "utilization_max": 73.0,
    "utilization_mean": 33.516129032258064
  },
  "sampling_seconds": 2.0,
  "torch_peak_allocated_MiB": 5303.4306640625,
  "torch_peak_reserved_MiB": 5818.0
}
```


```json
{
  "activity_seconds": 2809.7458992004395,
  "forecast_gate_seconds": 5760.0,
  "hard_seconds": 7200.0,
  "inherited_pilot_seconds": 1165.8045797348022,
  "new_source_scopes": [
    {
      "fit_end_unix": 1793450326.5840313,
      "fit_start_unix": 1793450319.0131133,
      "fit_wall_seconds": 7.570761899929494,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.48002659995108843,
        "query_reads": 0,
        "scope_id": "source/f1/shadowsocks/G0/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.4838179999496788,
      "readonly_seconds": 0.18251969991251826,
      "scope_id": "source/f1/shadowsocks/G0/i0/vless",
      "total_seconds": 9.749092099955305
    },
    {
      "fit_end_unix": 1793450331.840586,
      "fit_start_unix": 1793450329.103804,
      "fit_wall_seconds": 2.7371578000020236,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.22190969996154308,
        "query_reads": 0,
        "scope_id": "source/f1/trojan/G0/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2258681000676006,
      "readonly_seconds": 0.17397110001184046,
      "scope_id": "source/f1/trojan/G0/i0/vmess",
      "total_seconds": 5.216238199966028
    },
    {
      "fit_end_unix": 1793450338.1546586,
      "fit_start_unix": 1793450334.2590911,
      "fit_wall_seconds": 3.8960464000701904,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21748670004308224,
        "query_reads": 0,
        "scope_id": "source/f1/vless/G0/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2214570001233369,
      "readonly_seconds": 0.16974799986928701,
      "scope_id": "source/f1/vless/G0/i0/trojan",
      "total_seconds": 6.280536599922925
    },
    {
      "fit_end_unix": 1793450344.474581,
      "fit_start_unix": 1793450340.8146782,
      "fit_wall_seconds": 3.6600571998860687,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23060969985090196,
        "query_reads": 0,
        "scope_id": "source/f1/vmess/G0/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.23456929996609688,
      "readonly_seconds": 0.25541989994235337,
      "scope_id": "source/f1/vmess/G0/i0/shadowsocks",
      "total_seconds": 6.372445899993181
    },
    {
      "fit_end_unix": 1793450351.3068585,
      "fit_start_unix": 1793450346.458807,
      "fit_wall_seconds": 4.8479993001092225,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21098390012048185,
        "query_reads": 0,
        "scope_id": "source/f1/shadowsocks/G1/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2148665999993682,
      "readonly_seconds": 0.1690722000785172,
      "scope_id": "source/f1/shadowsocks/G1/i0/vless",
      "total_seconds": 6.7143526000436395
    },
    {
      "fit_end_unix": 1793450357.2366216,
      "fit_start_unix": 1793450353.8751998,
      "fit_wall_seconds": 3.361502999905497,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21671519987285137,
        "query_reads": 0,
        "scope_id": "source/f1/trojan/G1/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22082250006496906,
      "readonly_seconds": 0.26887529995292425,
      "scope_id": "source/f1/trojan/G1/i0/vmess",
      "total_seconds": 5.9990858000237495
    },
    {
      "fit_end_unix": 1793450363.0922148,
      "fit_start_unix": 1793450359.2469952,
      "fit_wall_seconds": 3.845223000040278,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21474880003370345,
        "query_reads": 0,
        "scope_id": "source/f1/vless/G1/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21864820015616715,
      "readonly_seconds": 0.16598599986173213,
      "scope_id": "source/f1/vless/G1/i0/trojan",
      "total_seconds": 5.7222337001003325
    },
    {
      "fit_end_unix": 1793450368.6168842,
      "fit_start_unix": 1793450365.229819,
      "fit_wall_seconds": 3.386396500049159,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21557760005816817,
        "query_reads": 0,
        "scope_id": "source/f1/vmess/G1/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21953279990702868,
      "readonly_seconds": 0.1656008001882583,
      "scope_id": "source/f1/vmess/G1/i0/shadowsocks",
      "total_seconds": 5.490965199889615
    },
    {
      "fit_end_unix": 1793450376.2808945,
      "fit_start_unix": 1793450371.2465963,
      "fit_wall_seconds": 5.034329500049353,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21221500006504357,
        "query_reads": 0,
        "scope_id": "source/f1/shadowsocks/G2/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2160811999347061,
      "readonly_seconds": 0.17550739995203912,
      "scope_id": "source/f1/shadowsocks/G2/i0/vless",
      "total_seconds": 7.645050199935213
    },
    {
      "fit_end_unix": 1793450381.8184273,
      "fit_start_unix": 1793450378.6185265,
      "fit_wall_seconds": 3.2008630998898298,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21162079996429384,
        "query_reads": 0,
        "scope_id": "source/f1/trojan/G2/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.215656700078398,
      "readonly_seconds": 0.17185670020990074,
      "scope_id": "source/f1/trojan/G2/i0/vmess",
      "total_seconds": 5.504739499883726
    },
    {
      "fit_end_unix": 1793450387.1682796,
      "fit_start_unix": 1793450383.9785516,
      "fit_wall_seconds": 3.188639200059697,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21608839998953044,
        "query_reads": 0,
        "scope_id": "source/f1/vless/G2/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21996719995513558,
      "readonly_seconds": 0.1590009001083672,
      "scope_id": "source/f1/vless/G2/i0/trojan",
      "total_seconds": 5.30487160012126
    },
    {
      "fit_end_unix": 1793450394.2964208,
      "fit_start_unix": 1793450389.2400188,
      "fit_wall_seconds": 5.056467300048098,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21584199997596443,
        "query_reads": 0,
        "scope_id": "source/f1/vmess/G2/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21968880016356707,
      "readonly_seconds": 0.17636139993555844,
      "scope_id": "source/f1/vmess/G2/i0/shadowsocks",
      "total_seconds": 7.121529700001702
    },
    {
      "fit_end_unix": 1793450401.7688289,
      "fit_start_unix": 1793450396.5339963,
      "fit_wall_seconds": 5.235035999910906,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21031949995085597,
        "query_reads": 0,
        "scope_id": "source/f1/shadowsocks/G0/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21749450010247529,
      "readonly_seconds": 0.16307080001570284,
      "scope_id": "source/f1/shadowsocks/G0/i1/vless",
      "total_seconds": 7.400385399814695
    },
    {
      "fit_end_unix": 1793450407.5691442,
      "fit_start_unix": 1793450404.0084517,
      "fit_wall_seconds": 3.5610688000451773,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.22150119999423623,
        "query_reads": 0,
        "scope_id": "source/f1/trojan/G0/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22668759990483522,
      "readonly_seconds": 0.16745350020937622,
      "scope_id": "source/f1/trojan/G0/i1/vmess",
      "total_seconds": 5.7709111999720335
    },
    {
      "fit_end_unix": 1793450413.4000533,
      "fit_start_unix": 1793450409.760694,
      "fit_wall_seconds": 3.639525700127706,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21492509986273944,
        "query_reads": 0,
        "scope_id": "source/f1/vless/G0/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2191961999051273,
      "readonly_seconds": 0.16515180002897978,
      "scope_id": "source/f1/vless/G0/i1/trojan",
      "total_seconds": 5.7972614001482725
    },
    {
      "fit_end_unix": 1793450421.090446,
      "fit_start_unix": 1793450415.7352734,
      "fit_wall_seconds": 5.355232700007036,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.214430799940601,
        "query_reads": 0,
        "scope_id": "source/f1/vmess/G0/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21837910008616745,
      "readonly_seconds": 0.17471880000084639,
      "scope_id": "source/f1/vmess/G0/i1/shadowsocks",
      "total_seconds": 7.665581699926406
    },
    {
      "fit_end_unix": 1793450429.6821907,
      "fit_start_unix": 1793450423.417905,
      "fit_wall_seconds": 6.263729500118643,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21861889981664717,
        "query_reads": 0,
        "scope_id": "source/f1/shadowsocks/G1/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22259129979647696,
      "readonly_seconds": 0.16992769995704293,
      "scope_id": "source/f1/shadowsocks/G1/i1/vless",
      "total_seconds": 8.55605909996666
    },
    {
      "fit_end_unix": 1793450436.2557127,
      "fit_start_unix": 1793450432.4037008,
      "fit_wall_seconds": 3.851668099872768,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23809649981558323,
        "query_reads": 0,
        "scope_id": "source/f1/trojan/G1/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.24200309999287128,
      "readonly_seconds": 0.25690290005877614,
      "scope_id": "source/f1/trojan/G1/i1/vmess",
      "total_seconds": 6.626023799879476
    },
    {
      "fit_end_unix": 1793450441.8426692,
      "fit_start_unix": 1793450438.259943,
      "fit_wall_seconds": 3.5822901998180896,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23313200008124113,
        "query_reads": 0,
        "scope_id": "source/f1/vless/G1/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.23726830002851784,
      "readonly_seconds": 0.17644469998776913,
      "scope_id": "source/f1/vless/G1/i1/trojan",
      "total_seconds": 5.472804000135511
    },
    {
      "fit_end_unix": 1793450447.704705,
      "fit_start_unix": 1793450443.8786893,
      "fit_wall_seconds": 3.8256697000470012,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2222567000426352,
        "query_reads": 0,
        "scope_id": "source/f1/vmess/G1/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22610120009630919,
      "readonly_seconds": 0.1600223002023995,
      "scope_id": "source/f1/vmess/G1/i1/shadowsocks",
      "total_seconds": 5.81464649992995
    },
    {
      "fit_end_unix": 1793450455.1972964,
      "fit_start_unix": 1793450450.3483012,
      "fit_wall_seconds": 4.848323100013658,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.24196860007941723,
        "query_reads": 0,
        "scope_id": "source/f1/shadowsocks/G2/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.24625029996968806,
      "readonly_seconds": 0.1647479000966996,
      "scope_id": "source/f1/shadowsocks/G2/i1/vless",
      "total_seconds": 7.457559499889612
    },
    {
      "fit_end_unix": 1793450460.8911612,
      "fit_start_unix": 1793450457.2988446,
      "fit_wall_seconds": 3.5919546999502927,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21287339995615184,
        "query_reads": 0,
        "scope_id": "source/f1/trojan/G2/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21673289989121258,
      "readonly_seconds": 0.16571399988606572,
      "scope_id": "source/f1/trojan/G2/i1/vmess",
      "total_seconds": 5.6639503999613225
    },
    {
      "fit_end_unix": 1793450466.1072993,
      "fit_start_unix": 1793450463.131437,
      "fit_wall_seconds": 2.975527099799365,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2129895999096334,
        "query_reads": 0,
        "scope_id": "source/f1/vless/G2/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21707100002095103,
      "readonly_seconds": 0.22816779999993742,
      "scope_id": "source/f1/vless/G2/i1/trojan",
      "total_seconds": 5.249828099971637
    },
    {
      "fit_end_unix": 1793450472.282614,
      "fit_start_unix": 1793450468.3613667,
      "fit_wall_seconds": 3.9207985000684857,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.22025840007700026,
        "query_reads": 0,
        "scope_id": "source/f1/vmess/G2/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2245203999336809,
      "readonly_seconds": 0.16459230007603765,
      "scope_id": "source/f1/vmess/G2/i1/shadowsocks",
      "total_seconds": 6.076174299931154
    },
    {
      "fit_end_unix": 1793450480.6890244,
      "fit_start_unix": 1793450474.3336136,
      "fit_wall_seconds": 6.35603759996593,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21212160005234182,
        "query_reads": 0,
        "scope_id": "source/f2/shadowsocks/G0/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21594629995524883,
      "readonly_seconds": 0.1664253999479115,
      "scope_id": "source/f2/shadowsocks/G0/i0/vless",
      "total_seconds": 8.375263100024313
    },
    {
      "fit_end_unix": 1793450486.3178978,
      "fit_start_unix": 1793450483.3713646,
      "fit_wall_seconds": 2.946904100012034,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23259269981645048,
        "query_reads": 0,
        "scope_id": "source/f2/trojan/G0/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.23658559983596206,
      "readonly_seconds": 0.17913209996186197,
      "scope_id": "source/f2/trojan/G0/i0/vmess",
      "total_seconds": 5.609497600002214
    },
    {
      "fit_end_unix": 1793450492.5028205,
      "fit_start_unix": 1793450488.952582,
      "fit_wall_seconds": 3.550142800202593,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23297960008494556,
        "query_reads": 0,
        "scope_id": "source/f2/vless/G0/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.23684490006417036,
      "readonly_seconds": 0.16616409993730485,
      "scope_id": "source/f2/vless/G0/i0/trojan",
      "total_seconds": 6.142006899928674
    },
    {
      "fit_end_unix": 1793450499.238074,
      "fit_start_unix": 1793450495.154416,
      "fit_wall_seconds": 4.083286799956113,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2310359999537468,
        "query_reads": 0,
        "scope_id": "source/f2/vmess/G0/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2349392999894917,
      "readonly_seconds": 0.1637657000683248,
      "scope_id": "source/f2/vmess/G0/i0/shadowsocks",
      "total_seconds": 6.703558099921793
    },
    {
      "fit_end_unix": 1793450507.2902613,
      "fit_start_unix": 1793450501.8625996,
      "fit_wall_seconds": 5.427020699949935,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2484618998132646,
        "query_reads": 0,
        "scope_id": "source/f2/shadowsocks/G1/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.25341919995844364,
      "readonly_seconds": 0.16685859998688102,
      "scope_id": "source/f2/shadowsocks/G1/i0/vless",
      "total_seconds": 8.020411600125954
    },
    {
      "fit_end_unix": 1793450512.819132,
      "fit_start_unix": 1793450509.536017,
      "fit_wall_seconds": 3.2833322999067605,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21277129999361932,
        "query_reads": 0,
        "scope_id": "source/f2/trojan/G1/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21654359996318817,
      "readonly_seconds": 0.15832830010913312,
      "scope_id": "source/f2/trojan/G1/i0/vmess",
      "total_seconds": 5.492146600037813
    },
    {
      "fit_end_unix": 1793450519.6264546,
      "fit_start_unix": 1793450515.4742377,
      "fit_wall_seconds": 4.152368400013074,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23647090001031756,
        "query_reads": 0,
        "scope_id": "source/f2/vless/G1/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2404551999643445,
      "readonly_seconds": 0.16616849997080863,
      "scope_id": "source/f2/vless/G1/i0/trojan",
      "total_seconds": 6.785547100007534
    },
    {
      "fit_end_unix": 1793450526.4608412,
      "fit_start_unix": 1793450522.292387,
      "fit_wall_seconds": 4.168574900133535,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2711960000451654,
        "query_reads": 0,
        "scope_id": "source/f2/vmess/G1/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.27500469982624054,
      "readonly_seconds": 0.17560539999976754,
      "scope_id": "source/f2/vmess/G1/i0/shadowsocks",
      "total_seconds": 6.813123600091785
    },
    {
      "fit_end_unix": 1793450533.5311303,
      "fit_start_unix": 1793450529.0454347,
      "fit_wall_seconds": 4.4853595001623034,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21240380010567605,
        "query_reads": 0,
        "scope_id": "source/f2/shadowsocks/G2/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21664620004594326,
      "readonly_seconds": 0.164937200024724,
      "scope_id": "source/f2/shadowsocks/G2/i0/vless",
      "total_seconds": 7.025844200048596
    },
    {
      "fit_end_unix": 1793450539.1657052,
      "fit_start_unix": 1793450535.5926085,
      "fit_wall_seconds": 3.573268400039524,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21377809997648,
        "query_reads": 0,
        "scope_id": "source/f2/trojan/G2/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2178124999627471,
      "readonly_seconds": 0.17047249991446733,
      "scope_id": "source/f2/trojan/G2/i0/vmess",
      "total_seconds": 5.606158299837261
    },
    {
      "fit_end_unix": 1793450544.249193,
      "fit_start_unix": 1793450541.3582487,
      "fit_wall_seconds": 2.8908925000578165,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21757980016991496,
        "query_reads": 0,
        "scope_id": "source/f2/vless/G2/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2213401000481099,
      "readonly_seconds": 0.24001139984466136,
      "scope_id": "source/f2/vless/G2/i0/trojan",
      "total_seconds": 5.123778400011361
    },
    {
      "fit_end_unix": 1793450549.9127603,
      "fit_start_unix": 1793450546.2855196,
      "fit_wall_seconds": 3.627234499901533,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2178344998974353,
        "query_reads": 0,
        "scope_id": "source/f2/vmess/G2/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2227283997926861,
      "readonly_seconds": 0.16752499993890524,
      "scope_id": "source/f2/vmess/G2/i0/shadowsocks",
      "total_seconds": 5.557356899837032
    },
    {
      "fit_end_unix": 1793450556.6202226,
      "fit_start_unix": 1793450552.5338614,
      "fit_wall_seconds": 4.086366500006989,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.25033770012669265,
        "query_reads": 0,
        "scope_id": "source/f2/shadowsocks/G0/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2544588998425752,
      "readonly_seconds": 0.16673379996791482,
      "scope_id": "source/f2/shadowsocks/G0/i1/vless",
      "total_seconds": 6.6722174000460654
    },
    {
      "fit_end_unix": 1793450562.6637647,
      "fit_start_unix": 1793450559.2676532,
      "fit_wall_seconds": 3.395718399900943,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23398530017584562,
        "query_reads": 0,
        "scope_id": "source/f2/trojan/G0/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.23780820006504655,
      "readonly_seconds": 0.17105009988881648,
      "scope_id": "source/f2/trojan/G0/i1/vmess",
      "total_seconds": 6.0172363999299705
    },
    {
      "fit_end_unix": 1793450568.8985999,
      "fit_start_unix": 1793450565.2412593,
      "fit_wall_seconds": 3.6577822999097407,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21391479996964335,
        "query_reads": 0,
        "scope_id": "source/f2/vless/G0/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21774340001866221,
      "readonly_seconds": 0.16709360014647245,
      "scope_id": "source/f2/vless/G0/i1/trojan",
      "total_seconds": 6.199742400087416
    },
    {
      "fit_end_unix": 1793450575.13713,
      "fit_start_unix": 1793450571.2992795,
      "fit_wall_seconds": 3.838408200070262,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21015339996665716,
        "query_reads": 0,
        "scope_id": "source/f2/vmess/G0/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21404650015756488,
      "readonly_seconds": 0.1751353999134153,
      "scope_id": "source/f2/vmess/G0/i1/shadowsocks",
      "total_seconds": 6.216608199989423
    },
    {
      "fit_end_unix": 1793450582.541323,
      "fit_start_unix": 1793450577.5727022,
      "fit_wall_seconds": 4.968106299871579,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2146801999770105,
        "query_reads": 0,
        "scope_id": "source/f2/shadowsocks/G1/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21878180000931025,
      "readonly_seconds": 0.1699969000183046,
      "scope_id": "source/f2/shadowsocks/G1/i1/vless",
      "total_seconds": 7.3680108999833465
    },
    {
      "fit_end_unix": 1793450588.2172086,
      "fit_start_unix": 1793450584.7789228,
      "fit_wall_seconds": 3.4384530000388622,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2145712999626994,
        "query_reads": 0,
        "scope_id": "source/f2/trojan/G1/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21837169979698956,
      "readonly_seconds": 0.2381856997963041,
      "scope_id": "source/f2/trojan/G1/i1/vmess",
      "total_seconds": 5.715493900002912
    },
    {
      "fit_end_unix": 1793450594.203536,
      "fit_start_unix": 1793450590.2380226,
      "fit_wall_seconds": 3.9659222001209855,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21131980000063777,
        "query_reads": 0,
        "scope_id": "source/f2/vless/G1/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21526909992098808,
      "readonly_seconds": 0.16843939991667867,
      "scope_id": "source/f2/vless/G1/i1/trojan",
      "total_seconds": 5.8860297000501305
    },
    {
      "fit_end_unix": 1793450599.6436453,
      "fit_start_unix": 1793450596.6529875,
      "fit_wall_seconds": 2.9911962999030948,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21353879990056157,
        "query_reads": 0,
        "scope_id": "source/f2/vmess/G1/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21737890015356243,
      "readonly_seconds": 0.1614063000306487,
      "scope_id": "source/f2/vmess/G1/i1/shadowsocks",
      "total_seconds": 5.40128119988367
    },
    {
      "fit_end_unix": 1793450606.6820767,
      "fit_start_unix": 1793450602.3035944,
      "fit_wall_seconds": 4.378808100009337,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.24622449977323413,
        "query_reads": 0,
        "scope_id": "source/f2/shadowsocks/G2/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2505145000759512,
      "readonly_seconds": 0.16015600017271936,
      "scope_id": "source/f2/shadowsocks/G2/i1/vless",
      "total_seconds": 7.003229700028896
    },
    {
      "fit_end_unix": 1793450612.646934,
      "fit_start_unix": 1793450609.24234,
      "fit_wall_seconds": 3.404738999903202,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21063870005309582,
        "query_reads": 0,
        "scope_id": "source/f2/trojan/G2/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21494559990242124,
      "readonly_seconds": 0.16921729990281165,
      "scope_id": "source/f2/trojan/G2/i1/vmess",
      "total_seconds": 5.939527999842539
    },
    {
      "fit_end_unix": 1793450618.2121515,
      "fit_start_unix": 1793450614.9362037,
      "fit_wall_seconds": 3.2752727000042796,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21380849997512996,
        "query_reads": 0,
        "scope_id": "source/f2/vless/G2/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21769959991797805,
      "readonly_seconds": 0.24388940003700554,
      "scope_id": "source/f2/vless/G2/i1/trojan",
      "total_seconds": 5.60929279983975
    },
    {
      "fit_end_unix": 1793450624.0778778,
      "fit_start_unix": 1793450620.220029,
      "fit_wall_seconds": 3.8577560998965055,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2137699997983873,
        "query_reads": 0,
        "scope_id": "source/f2/vmess/G2/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21832929993979633,
      "readonly_seconds": 0.17704170010983944,
      "scope_id": "source/f2/vmess/G2/i1/shadowsocks",
      "total_seconds": 5.764005200006068
    },
    {
      "fit_end_unix": 1793450632.5950594,
      "fit_start_unix": 1793450626.819718,
      "fit_wall_seconds": 5.774705499876291,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2911969998385757,
        "query_reads": 0,
        "scope_id": "source/f3/shadowsocks/G0/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.295001600170508,
      "readonly_seconds": 0.16638870001770556,
      "scope_id": "source/f3/shadowsocks/G0/i0/vless",
      "total_seconds": 8.472226100042462
    },
    {
      "fit_end_unix": 1793450638.9935703,
      "fit_start_unix": 1793450635.2640135,
      "fit_wall_seconds": 3.7300116000697017,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21126609994098544,
        "query_reads": 0,
        "scope_id": "source/f3/trojan/G0/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21515289996750653,
      "readonly_seconds": 0.17136169993318617,
      "scope_id": "source/f3/trojan/G0/i0/vmess",
      "total_seconds": 6.373104100115597
    },
    {
      "fit_end_unix": 1793450645.3388894,
      "fit_start_unix": 1793450641.5429847,
      "fit_wall_seconds": 3.795895399991423,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21119250007905066,
        "query_reads": 0,
        "scope_id": "source/f3/vless/G0/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21503510000184178,
      "readonly_seconds": 0.16619860008358955,
      "scope_id": "source/f3/vless/G0/i0/trojan",
      "total_seconds": 6.310158299980685
    },
    {
      "fit_end_unix": 1793450651.2455165,
      "fit_start_unix": 1793450647.8266075,
      "fit_wall_seconds": 3.4183544002007693,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21487989998422563,
        "query_reads": 0,
        "scope_id": "source/f3/vmess/G0/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2188449001405388,
      "readonly_seconds": 0.1949175000190735,
      "scope_id": "source/f3/vmess/G0/i0/shadowsocks",
      "total_seconds": 5.902767299907282
    },
    {
      "fit_end_unix": 1793450659.5194216,
      "fit_start_unix": 1793450653.9400566,
      "fit_wall_seconds": 5.58016649982892,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23175679985433817,
        "query_reads": 0,
        "scope_id": "source/f3/shadowsocks/G1/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.23596950015053153,
      "readonly_seconds": 0.16946680005639791,
      "scope_id": "source/f3/shadowsocks/G1/i0/vless",
      "total_seconds": 8.216562199871987
    },
    {
      "fit_end_unix": 1793450664.758573,
      "fit_start_unix": 1793450661.564454,
      "fit_wall_seconds": 3.194284699857235,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21086429990828037,
        "query_reads": 0,
        "scope_id": "source/f3/trojan/G1/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21477859979495406,
      "readonly_seconds": 0.16900180000811815,
      "scope_id": "source/f3/trojan/G1/i0/vmess",
      "total_seconds": 5.207809099927545
    },
    {
      "fit_end_unix": 1793450671.8963175,
      "fit_start_unix": 1793450667.4513688,
      "fit_wall_seconds": 4.444956599967554,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.27782589988783,
        "query_reads": 0,
        "scope_id": "source/f3/vless/G1/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2817100998945534,
      "readonly_seconds": 0.16612680000253022,
      "scope_id": "source/f3/vless/G1/i0/trojan",
      "total_seconds": 7.1042867000214756
    },
    {
      "fit_end_unix": 1793450678.033247,
      "fit_start_unix": 1793450674.52503,
      "fit_wall_seconds": 3.5084534001071006,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2094350999686867,
        "query_reads": 0,
        "scope_id": "source/f3/vmess/G1/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2133589000441134,
      "readonly_seconds": 0.22118819993920624,
      "scope_id": "source/f3/vmess/G1/i0/shadowsocks",
      "total_seconds": 6.161390000022948
    },
    {
      "fit_end_unix": 1793450685.9323668,
      "fit_start_unix": 1793450680.021086,
      "fit_wall_seconds": 5.911412300076336,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2149082999676466,
        "query_reads": 0,
        "scope_id": "source/f3/shadowsocks/G2/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2188520000781864,
      "readonly_seconds": 0.16838650009594858,
      "scope_id": "source/f3/shadowsocks/G2/i0/vless",
      "total_seconds": 7.816535799996927
    },
    {
      "fit_end_unix": 1793450691.7136257,
      "fit_start_unix": 1793450688.560197,
      "fit_wall_seconds": 3.1536858999170363,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21149919996969402,
        "query_reads": 0,
        "scope_id": "source/f3/trojan/G2/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21534930006600916,
      "readonly_seconds": 0.16989360004663467,
      "scope_id": "source/f3/trojan/G2/i0/vmess",
      "total_seconds": 5.757440399844199
    },
    {
      "fit_end_unix": 1793450697.5231483,
      "fit_start_unix": 1793450694.3964164,
      "fit_wall_seconds": 3.1270558000542223,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23131190007552505,
        "query_reads": 0,
        "scope_id": "source/f3/vless/G2/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.23524339986033738,
      "readonly_seconds": 0.16912949993275106,
      "scope_id": "source/f3/vless/G2/i0/trojan",
      "total_seconds": 5.774359900038689
    },
    {
      "fit_end_unix": 1793450704.9986212,
      "fit_start_unix": 1793450699.8518019,
      "fit_wall_seconds": 5.1478509998414665,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21351570007391274,
        "query_reads": 0,
        "scope_id": "source/f3/vmess/G2/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21736519993282855,
      "readonly_seconds": 0.1782082999125123,
      "scope_id": "source/f3/vmess/G2/i0/shadowsocks",
      "total_seconds": 7.451176799833775
    },
    {
      "fit_end_unix": 1793450711.6062036,
      "fit_start_unix": 1793450707.1694088,
      "fit_wall_seconds": 4.437764799920842,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21116459998302162,
        "query_reads": 0,
        "scope_id": "source/f3/shadowsocks/G0/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21494000009261072,
      "readonly_seconds": 0.1706209999974817,
      "scope_id": "source/f3/shadowsocks/G0/i1/vless",
      "total_seconds": 6.564750100020319
    },
    {
      "fit_end_unix": 1793450718.2723246,
      "fit_start_unix": 1793450714.1795745,
      "fit_wall_seconds": 4.093457499984652,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2124931998550892,
        "query_reads": 0,
        "scope_id": "source/f3/trojan/G0/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2164395998697728,
      "readonly_seconds": 0.16626619989983737,
      "scope_id": "source/f3/trojan/G0/i1/vmess",
      "total_seconds": 6.630516399862245
    },
    {
      "fit_end_unix": 1793450725.3682835,
      "fit_start_unix": 1793450720.4019597,
      "fit_wall_seconds": 4.965756600024179,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21035380009561777,
        "query_reads": 0,
        "scope_id": "source/f3/vless/G0/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21421360014937818,
      "readonly_seconds": 0.16202339995652437,
      "scope_id": "source/f3/vless/G0/i1/trojan",
      "total_seconds": 7.062074800021946
    },
    {
      "fit_end_unix": 1793450731.4427304,
      "fit_start_unix": 1793450727.5409226,
      "fit_wall_seconds": 3.901964500080794,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21574630006216466,
        "query_reads": 0,
        "scope_id": "source/f3/vmess/G0/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22016389993950725,
      "readonly_seconds": 0.16504829982295632,
      "scope_id": "source/f3/vmess/G0/i1/shadowsocks",
      "total_seconds": 6.044195600086823
    },
    {
      "fit_end_unix": 1793450738.8941662,
      "fit_start_unix": 1793450734.0785162,
      "fit_wall_seconds": 4.815281999995932,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2258032001554966,
        "query_reads": 0,
        "scope_id": "source/f3/shadowsocks/G1/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2299508999567479,
      "readonly_seconds": 0.215820400044322,
      "scope_id": "source/f3/shadowsocks/G1/i1/vless",
      "total_seconds": 7.470165399834514
    },
    {
      "fit_end_unix": 1793450744.5930278,
      "fit_start_unix": 1793450741.0039752,
      "fit_wall_seconds": 3.5897592999972403,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2085569000337273,
        "query_reads": 0,
        "scope_id": "source/f3/trojan/G1/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21238030004315078,
      "readonly_seconds": 0.1678708998952061,
      "scope_id": "source/f3/trojan/G1/i1/vmess",
      "total_seconds": 5.621679600095376
    },
    {
      "fit_end_unix": 1793450751.2864423,
      "fit_start_unix": 1793450747.1661983,
      "fit_wall_seconds": 4.119882399914786,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.20934040006250143,
        "query_reads": 0,
        "scope_id": "source/f3/vless/G1/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21374849998392165,
      "readonly_seconds": 0.2152676999103278,
      "scope_id": "source/f3/vless/G1/i1/trojan",
      "total_seconds": 6.7041022998746485
    },
    {
      "fit_end_unix": 1793450757.3452053,
      "fit_start_unix": 1793450753.9559183,
      "fit_wall_seconds": 3.389562200056389,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21501859999261796,
        "query_reads": 0,
        "scope_id": "source/f3/vmess/G1/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21919269999489188,
      "readonly_seconds": 0.16977020003832877,
      "scope_id": "source/f3/vmess/G1/i1/shadowsocks",
      "total_seconds": 5.980998899787664
    },
    {
      "fit_end_unix": 1793450764.0389845,
      "fit_start_unix": 1793450759.6132789,
      "fit_wall_seconds": 4.425199400167912,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.22273920010775328,
        "query_reads": 0,
        "scope_id": "source/f3/shadowsocks/G2/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2266647000797093,
      "readonly_seconds": 0.17237269994802773,
      "scope_id": "source/f3/shadowsocks/G2/i1/vless",
      "total_seconds": 6.664240899961442
    },
    {
      "fit_end_unix": 1793450769.5587175,
      "fit_start_unix": 1793450766.127719,
      "fit_wall_seconds": 3.4317830000072718,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21336519997566938,
        "query_reads": 0,
        "scope_id": "source/f3/trojan/G2/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21735079982317984,
      "readonly_seconds": 0.17238130001351237,
      "scope_id": "source/f3/trojan/G2/i1/vmess",
      "total_seconds": 5.489344800123945
    },
    {
      "fit_end_unix": 1793450774.9405253,
      "fit_start_unix": 1793450771.8188736,
      "fit_wall_seconds": 3.1217380000744015,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2159957999829203,
        "query_reads": 0,
        "scope_id": "source/f3/vless/G2/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2198448998387903,
      "readonly_seconds": 0.16443869983777404,
      "scope_id": "source/f3/vless/G2/i1/trojan",
      "total_seconds": 5.342307199956849
    },
    {
      "fit_end_unix": 1793450781.3562415,
      "fit_start_unix": 1793450777.528053,
      "fit_wall_seconds": 3.8275259998627007,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2106614001095295,
        "query_reads": 0,
        "scope_id": "source/f3/vmess/G2/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2147501001600176,
      "readonly_seconds": 0.16089049982838333,
      "scope_id": "source/f3/vmess/G2/i1/shadowsocks",
      "total_seconds": 6.382321200100705
    },
    {
      "fit_end_unix": 1793450789.1520174,
      "fit_start_unix": 1793450783.7614481,
      "fit_wall_seconds": 5.391092399833724,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21641919994726777,
        "query_reads": 0,
        "scope_id": "source/f4/shadowsocks/G0/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22027839999645948,
      "readonly_seconds": 0.17798550007864833,
      "scope_id": "source/f4/shadowsocks/G0/i0/vless",
      "total_seconds": 7.7795232001226395
    },
    {
      "fit_end_unix": 1793450794.672906,
      "fit_start_unix": 1793450791.6319714,
      "fit_wall_seconds": 3.0414911000989377,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21416270011104643,
        "query_reads": 0,
        "scope_id": "source/f4/trojan/G0/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21817560005001724,
      "readonly_seconds": 0.16446839994750917,
      "scope_id": "source/f4/trojan/G0/i0/vmess",
      "total_seconds": 5.474284399999306
    },
    {
      "fit_end_unix": 1793450800.0351026,
      "fit_start_unix": 1793450796.654763,
      "fit_wall_seconds": 3.380261000012979,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21242540003731847,
        "query_reads": 0,
        "scope_id": "source/f4/vless/G0/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21646000002510846,
      "readonly_seconds": 0.21407320001162589,
      "scope_id": "source/f4/vless/G0/i0/trojan",
      "total_seconds": 5.380514099961147
    },
    {
      "fit_end_unix": 1793450805.9773252,
      "fit_start_unix": 1793450802.0659862,
      "fit_wall_seconds": 3.9110065000131726,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21042390004731715,
        "query_reads": 0,
        "scope_id": "source/f4/vmess/G0/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21446890011429787,
      "readonly_seconds": 0.169074899982661,
      "scope_id": "source/f4/vmess/G0/i0/shadowsocks",
      "total_seconds": 5.868455599993467
    },
    {
      "fit_end_unix": 1793450814.9259388,
      "fit_start_unix": 1793450808.504826,
      "fit_wall_seconds": 6.421138799982145,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21126650017686188,
        "query_reads": 0,
        "scope_id": "source/f4/shadowsocks/G1/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21529869991354644,
      "readonly_seconds": 0.16840660013258457,
      "scope_id": "source/f4/shadowsocks/G1/i0/vless",
      "total_seconds": 8.916851200163364
    },
    {
      "fit_end_unix": 1793450820.7728097,
      "fit_start_unix": 1793450817.4873276,
      "fit_wall_seconds": 3.2847519998904318,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.20815719990059733,
        "query_reads": 0,
        "scope_id": "source/f4/trojan/G1/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21201020013540983,
      "readonly_seconds": 0.16644709999673069,
      "scope_id": "source/f4/trojan/G1/i0/vmess",
      "total_seconds": 5.815463399980217
    },
    {
      "fit_end_unix": 1793450828.3544452,
      "fit_start_unix": 1793450823.4219673,
      "fit_wall_seconds": 4.931632699910551,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2534499999601394,
        "query_reads": 0,
        "scope_id": "source/f4/vless/G1/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.25822219997644424,
      "readonly_seconds": 0.1673630999866873,
      "scope_id": "source/f4/vless/G1/i0/trojan",
      "total_seconds": 7.5371866000350565
    },
    {
      "fit_end_unix": 1793450833.7583458,
      "fit_start_unix": 1793450830.5663998,
      "fit_wall_seconds": 3.191950200125575,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.22112039988860488,
        "query_reads": 0,
        "scope_id": "source/f4/vmess/G1/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22528319992125034,
      "readonly_seconds": 0.17095059994608164,
      "scope_id": "source/f4/vmess/G1/i0/shadowsocks",
      "total_seconds": 5.377140699885786
    },
    {
      "fit_end_unix": 1793450842.0266027,
      "fit_start_unix": 1793450836.3661048,
      "fit_wall_seconds": 5.660908099962398,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.217519799945876,
        "query_reads": 0,
        "scope_id": "source/f4/shadowsocks/G2/i0/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2217375000473112,
      "readonly_seconds": 0.16307469992898405,
      "scope_id": "source/f4/shadowsocks/G2/i0/vless",
      "total_seconds": 8.22719749994576
    },
    {
      "fit_end_unix": 1793450847.4346611,
      "fit_start_unix": 1793450844.4371293,
      "fit_wall_seconds": 2.9969845998566598,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21620059991255403,
        "query_reads": 0,
        "scope_id": "source/f4/trojan/G2/i0/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22086880006827414,
      "readonly_seconds": 0.16485219984315336,
      "scope_id": "source/f4/trojan/G2/i0/vmess",
      "total_seconds": 5.377481400035322
    },
    {
      "fit_end_unix": 1793450853.0836828,
      "fit_start_unix": 1793450850.0964348,
      "fit_wall_seconds": 2.9878851999528706,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2436348998453468,
        "query_reads": 0,
        "scope_id": "source/f4/vless/G2/i0/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.24846290005370975,
      "readonly_seconds": 0.16442859987728298,
      "scope_id": "source/f4/vless/G2/i0/trojan",
      "total_seconds": 5.612736399983987
    },
    {
      "fit_end_unix": 1793450859.9018793,
      "fit_start_unix": 1793450855.249849,
      "fit_wall_seconds": 4.652287400094792,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21801609988324344,
        "query_reads": 0,
        "scope_id": "source/f4/vmess/G2/i0/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2218830999918282,
      "readonly_seconds": 0.16371640004217625,
      "scope_id": "source/f4/vmess/G2/i0/shadowsocks",
      "total_seconds": 6.787709500174969
    },
    {
      "fit_end_unix": 1793450866.6584542,
      "fit_start_unix": 1793450862.0839796,
      "fit_wall_seconds": 4.574451700085774,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21819450007751584,
        "query_reads": 0,
        "scope_id": "source/f4/shadowsocks/G0/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22205610014498234,
      "readonly_seconds": 0.2486628999467939,
      "scope_id": "source/f4/shadowsocks/G0/i1/vless",
      "total_seconds": 6.804321100004017
    },
    {
      "fit_end_unix": 1793450872.0398824,
      "fit_start_unix": 1793450868.6798887,
      "fit_wall_seconds": 3.3597723999992013,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21202740003354847,
        "query_reads": 0,
        "scope_id": "source/f4/trojan/G0/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2160488001536578,
      "readonly_seconds": 0.20241079991683364,
      "scope_id": "source/f4/trojan/G0/i1/vmess",
      "total_seconds": 5.302679900079966
    },
    {
      "fit_end_unix": 1793450878.4005227,
      "fit_start_unix": 1793450874.7667391,
      "fit_wall_seconds": 3.6342716000508517,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.27084829984232783,
        "query_reads": 0,
        "scope_id": "source/f4/vless/G0/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2750430000014603,
      "readonly_seconds": 0.17181510012596846,
      "scope_id": "source/f4/vless/G0/i1/trojan",
      "total_seconds": 6.299521500011906
    },
    {
      "fit_end_unix": 1793450885.6991956,
      "fit_start_unix": 1793450881.0500593,
      "fit_wall_seconds": 4.648818999994546,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23300959984771907,
        "query_reads": 0,
        "scope_id": "source/f4/vmess/G0/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.23728500003926456,
      "readonly_seconds": 0.26019009994342923,
      "scope_id": "source/f4/vmess/G0/i1/shadowsocks",
      "total_seconds": 7.3531854001339525
    },
    {
      "fit_end_unix": 1793450892.6788785,
      "fit_start_unix": 1793450887.6825087,
      "fit_wall_seconds": 4.996632499853149,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21026539988815784,
        "query_reads": 0,
        "scope_id": "source/f4/shadowsocks/G1/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21486980002373457,
      "readonly_seconds": 0.23148650000803173,
      "scope_id": "source/f4/shadowsocks/G1/i1/vless",
      "total_seconds": 6.918285800144076
    },
    {
      "fit_end_unix": 1793450898.3789775,
      "fit_start_unix": 1793450894.686677,
      "fit_wall_seconds": 3.6920380000956357,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.22041899990290403,
        "query_reads": 0,
        "scope_id": "source/f4/trojan/G1/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22445099987089634,
      "readonly_seconds": 0.16064330004155636,
      "scope_id": "source/f4/trojan/G1/i1/vmess",
      "total_seconds": 5.599532400025055
    },
    {
      "fit_end_unix": 1793450904.0321586,
      "fit_start_unix": 1793450900.5318744,
      "fit_wall_seconds": 3.5009801001287997,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21951700001955032,
        "query_reads": 0,
        "scope_id": "source/f4/vless/G1/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22360120015218854,
      "readonly_seconds": 0.1662093000486493,
      "scope_id": "source/f4/vless/G1/i1/trojan",
      "total_seconds": 5.6274011000059545
    },
    {
      "fit_end_unix": 1793450910.2959888,
      "fit_start_unix": 1793450906.5635197,
      "fit_wall_seconds": 3.7326659997925162,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2143494999036193,
        "query_reads": 0,
        "scope_id": "source/f4/vmess/G1/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.21821040008217096,
      "readonly_seconds": 0.16630339995026588,
      "scope_id": "source/f4/vmess/G1/i1/shadowsocks",
      "total_seconds": 6.23370199999772
    },
    {
      "fit_end_unix": 1793450917.0045998,
      "fit_start_unix": 1793450912.5322294,
      "fit_wall_seconds": 4.472507900092751,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.21858349977992475,
        "query_reads": 0,
        "scope_id": "source/f4/shadowsocks/G2/i1/vless",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.22240539989434183,
      "readonly_seconds": 0.1637955999467522,
      "scope_id": "source/f4/shadowsocks/G2/i1/vless",
      "total_seconds": 6.675980699947104
    },
    {
      "fit_end_unix": 1793450922.8040116,
      "fit_start_unix": 1793450919.6023955,
      "fit_wall_seconds": 3.2018190999515355,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2248629000969231,
        "query_reads": 0,
        "scope_id": "source/f4/trojan/G2/i1/vmess",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2291927000042051,
      "readonly_seconds": 0.16678480012342334,
      "scope_id": "source/f4/trojan/G2/i1/vmess",
      "total_seconds": 5.768158599967137
    },
    {
      "fit_end_unix": 1793450928.5074918,
      "fit_start_unix": 1793450925.4388196,
      "fit_wall_seconds": 3.068730999948457,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.2129556001164019,
        "query_reads": 0,
        "scope_id": "source/f4/vless/G2/i1/trojan",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2169991999398917,
      "readonly_seconds": 0.163286600029096,
      "scope_id": "source/f4/vless/G2/i1/trojan",
      "total_seconds": 5.671578400069848
    },
    {
      "fit_end_unix": 1793450934.459258,
      "fit_start_unix": 1793450931.1621292,
      "fit_wall_seconds": 3.2973993001505733,
      "level": "source",
      "new_fits": 8,
      "prepare_detail": {
        "H_reads": 0,
        "level": "source",
        "prepare_seconds": 0.23587129986844957,
        "query_reads": 0,
        "scope_id": "source/f4/vmess/G2/i1/shadowsocks",
        "source_parents": 144,
        "training_rows": 1488
      },
      "prepare_seconds": 0.2396585000678897,
      "readonly_seconds": 0.16158010018989444,
      "scope_id": "source/f4/vmess/G2/i1/shadowsocks",
      "total_seconds": 5.918216000078246
    }
  ],
  "phases": [
    {
      "phase": "full-runtime-source-auth-and-native-import",
      "seconds": 5.062288299901411
    },
    {
      "phase": "full-source-recovery-contract-and-pilot-qualification",
      "seconds": 9.30229050014168
    },
    {
      "phase": "P3-qualified-pilot-model-coordinate-reuse",
      "seconds": 0.5406708000227809
    },
    {
      "phase": "P3-remaining96-source-models",
      "seconds": 617.6438280998264
    },
    {
      "phase": "P3-global-model-source-and-coordinate-seals",
      "seconds": 5.050510699860752
    },
    {
      "phase": "P4-global-source-post-predictions",
      "seconds": 19.974512999877334
    },
    {
      "phase": "P5-global-source-labels-and-fixed-development-selection",
      "seconds": 11.913396100047976
    },
    {
      "phase": "P6-independent-own-result-replay",
      "seconds": 6.306374100036919
    }
  ],
  "pilot_reused_scopes": 24
}
```


拟合、评分梯度与模型推理均使用CUDA float64；TF32关闭。GPU小型矩阵、线搜索及同步、输入认证、文件I/O和审计成本分开计时。全程显存与设备利用率不是业务资格门。累计预算包含先导、后续实现和活动，等待用户确认的间隔不计活动；原停止及先导封存保持。

## 15. 结论与后续边界

同父梯度评分相对均匀材料的开发U-F1点估计为正，但相对原CE差评分并未形成同向优势；单纯改变评分含义的增量仍有限。
GP未在开发U-F1上超过输入余弦控制，现有结果不足以将作用归因于梯度方向超出普通输入几何的价值。
组级或评分归属置换控制至少有一项未被GP点估计超过，因此精确评分身份的独立增量尚不能据此成立。
GP的C实践范围全部通过；该筛查分别相对uniform和S4、按真实query部署进行，只描述本轮开发结果。

当前是同批历史数据上的源内开发轮。不存在新的实际H、跨日期、未见配置或外部内容验证；教师训练内高梯度相似不能证明可迁移效用。本轮不自动启动H，不根据query结果换评分、扩大三点库、修改生成比例或增加网络。

若GP主要改变概率而不改善真实source-query分类，应收束当前固定参照父权重候选；若点估计及对应控制支持，可另行制定独立H合同。后者也只能是新的历史内部验证，不能回写本轮为外部盲测。

## 16. 结果文件与复核入口

计划：`plan/GDA1-gradient-direction-material-score-source-plan-20261031.md`。配置：`plan/GDA1_arm_manifest_v1.json`。运行：`outputs/gradient-direction-material-gda1/run-01/full/`。所有参数、评分、政策、逻辑别名、预测、标签评分、预算、日志和源码快照均由本轮封存凭据绑定。

```json
{
  "CU_transitions": {
    "columns": [
      "comparison",
      "truth_U",
      "predicted_U_before",
      "predicted_U_after",
      "decision_state",
      "count"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/CU_transitions.csv",
    "csv_sha256": "681768eca4c5f80c0a6cb46520a161b1b012984fbcf2442fe7bf3dc902eef541",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/CU_transitions.json",
    "rows": 192,
    "sha256": "4f19268b7bdd6df53f7ba79610b2c24c6390fecece4ca5572aeb256283cf9bf4"
  },
  "C_practical_cost": {
    "columns": [
      "method",
      "reference",
      "aggregation",
      "query_deployment",
      "delta_F1_C",
      "lower_allowed",
      "passed"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/C_practical_cost.csv",
    "csv_sha256": "45ce6b5b234157c51af86e71b199b6af06d96f53cde386a75883727ad0255022",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/C_practical_cost.json",
    "rows": 50,
    "sha256": "eb7ccad9c4cbcf015ac64b38e383a29caa317d45564505eb49d6f922c07c97fd"
  },
  "candidate_group_metrics": {
    "columns": [
      "policy_group",
      "family",
      "psi",
      "arm",
      "outer",
      "excluded_deployment",
      "query_deployment",
      "rows",
      "CE",
      "CE_U",
      "CE_C",
      "Brier",
      "Brier_U",
      "Brier_C",
      "F1_U",
      "F1_C",
      "F1_all",
      "accuracy",
      "correct",
      "correct_U",
      "correct_C",
      "C_to_U",
      "U_to_C",
      "U_internal_wrong"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/candidate_group_metrics.csv",
    "csv_sha256": "3716f28f12b13b0e2df837e2317eea19ea508cbbab3596df2d597a9c2ea964b7",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/candidate_group_metrics.json",
    "rows": 320,
    "sha256": "3ead033cf656944c8ba9cbe653aa61750b30c907c250d571c2cc99e67d979a33"
  },
  "candidate_mask_confusion": {
    "columns": [
      "policy_group",
      "family",
      "psi",
      "arm",
      "mask",
      "outer",
      "excluded_deployment",
      "query_deployment",
      "true_class",
      "prediction",
      "count"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/candidate_mask_confusion.csv",
    "csv_sha256": "1844bf07a7830b2d3630d8913ea7b5b48419cff5eca9e4c5ac1fc045819280ca",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/candidate_mask_confusion.json",
    "rows": 34560,
    "sha256": "d73b322f2bb4e2376cc43400575f3e809d8413eac201324d22ef95941e2af23f"
  },
  "candidate_mask_metrics": {
    "columns": [
      "policy_group",
      "family",
      "psi",
      "arm",
      "mask",
      "outer",
      "excluded_deployment",
      "query_deployment",
      "rows",
      "correct",
      "correct_U",
      "correct_C",
      "F1_U",
      "F1_C",
      "F1_all",
      "accuracy",
      "C_to_U",
      "U_to_C",
      "U_internal_wrong",
      "CE",
      "CE_U",
      "CE_C",
      "Brier",
      "Brier_U",
      "Brier_C"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/candidate_mask_metrics.csv",
    "csv_sha256": "f0531e18c38c909948636b05fb712a5765fe6bbb9532b01e547751240e8541f5",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/candidate_mask_metrics.json",
    "rows": 960,
    "sha256": "833b1e0a82663a00edaf89d7f2bfed18c911e5422e824493d315228f3a3a0b6b"
  },
  "fixed_candidate_summary": {
    "columns": [
      "family",
      "psi",
      "policy_groups",
      "CE",
      "CE_U",
      "CE_C",
      "Brier",
      "Brier_U",
      "Brier_C",
      "F1_U",
      "F1_C",
      "F1_all",
      "accuracy"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/fixed_candidate_summary.csv",
    "csv_sha256": "826e24616c1552291c511804e2d6458e39d19ff21de6595bbebf4d05f02f0ee4",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/fixed_candidate_summary.json",
    "rows": 16,
    "sha256": "2de82f9481fc7e9c214db8d6c1bef30544b7ab6f07e1e6d4e590d6a591205642"
  },
  "paired_visit_changes": {
    "columns": [
      "scope_id",
      "visit_id",
      "true_class_after",
      "content_id_after",
      "label_id_after",
      "query_deployment_after",
      "is_U_after",
      "policy_group_after",
      "group_after",
      "outer_after",
      "inner_index_after",
      "prediction_after",
      "CE_after",
      "Brier_after",
      "confidence_after",
      "true_probability_after",
      "true_margin_after",
      "top_two_margin_after",
      "true_class_before",
      "content_id_before",
      "label_id_before",
      "query_deployment_before",
      "is_U_before",
      "policy_group_before",
      "group_before",
      "outer_before",
      "inner_index_before",
      "prediction_before",
      "CE_before",
      "Brier_before",
      "confidence_before",
      "true_probability_before",
      "true_margin_before",
      "top_two_margin_before",
      "true_class",
      "content_id",
      "label_id",
      "query_deployment",
      "is_U",
      "policy_group",
      "group",
      "outer",
      "inner_index",
      "comparison",
      "decision_state",
      "prediction_changed",
      "predicted_U_before",
      "predicted_U_after",
      "delta_CE",
      "delta_Brier"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/paired_visit_changes.csv",
    "csv_sha256": "63a9b9c24e3a6cb294bd5b1fdc9f948c52bc8f8db961e317ee1232847b862d50",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/paired_visit_changes.json",
    "rows": 17280,
    "sha256": "deacc40922d8aae7a65ec624237464ca6747eb26ac07bb5e2933d6dbc30f7bbf"
  },
  "primary_comparisons": {
    "columns": [
      "comparison",
      "reference",
      "role_query_events",
      "repair_count",
      "new_error_count",
      "WW_changed",
      "prediction_changed",
      "correct_before",
      "correct_after",
      "development_only",
      "confirmatory_interval_computed",
      "delta_CE",
      "delta_CE_U",
      "delta_CE_C",
      "delta_Brier",
      "delta_Brier_U",
      "delta_Brier_C",
      "delta_F1_U",
      "delta_F1_C",
      "delta_F1_all",
      "delta_accuracy",
      "F1_U_positive_groups",
      "F1_U_negative_groups",
      "F1_U_equal_groups"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/primary_comparisons.csv",
    "csv_sha256": "9332d3ef60b0005fd92ecde5e05ba81342838bb7a8969bde0197924d3e892b18",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/primary_comparisons.json",
    "rows": 6,
    "sha256": "9de45da8ede6fe8779c8cb7e8facaf4e03cf160bbc40f3bea69b2c12758a225a"
  },
  "selected_business_metrics": {
    "columns": [
      "method",
      "true_class",
      "label",
      "role_query_events",
      "correct",
      "recall",
      "pooled_role_event_class_F1"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_business_metrics.csv",
    "csv_sha256": "7869ff70332656eb45b6c044cf0b4e9fd4c18405ca037dfdf8174a4c808e7f8a",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_business_metrics.json",
    "rows": 42,
    "sha256": "d722c8758d8daaa5635c04bf3288077ca9bd16ac33fe22a75f2de2f220f394c8"
  },
  "selected_confusion": {
    "columns": [
      "method",
      "true_class",
      "prediction",
      "count"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_confusion.csv",
    "csv_sha256": "0d2fe0f4727fc186d4b9289a63f3220c3e68d9dfc58618863962727ab9d68a1c",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_confusion.json",
    "rows": 252,
    "sha256": "9cbb28877447ec85232f10dcfa70d370bc5fe66199550be7305afe0e85e552b4"
  },
  "selected_group_metrics": {
    "columns": [
      "policy_group",
      "family",
      "psi",
      "arm",
      "outer",
      "excluded_deployment",
      "query_deployment",
      "rows",
      "CE",
      "CE_U",
      "CE_C",
      "Brier",
      "Brier_U",
      "Brier_C",
      "F1_U",
      "F1_C",
      "F1_all",
      "accuracy",
      "correct",
      "correct_U",
      "correct_C",
      "C_to_U",
      "U_to_C",
      "U_internal_wrong",
      "method",
      "selected_psi"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_group_metrics.csv",
    "csv_sha256": "df259aa4b941da0263888d7551f2a9307c5cfddad76cc26dea27a2ecebf46080",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_group_metrics.json",
    "rows": 140,
    "sha256": "e1174185dc107017568c706ec6a65f0885993ae52f9c8be48e4e31a81bdf6fcb"
  },
  "selected_policy_visits": {
    "columns": [
      "level",
      "scope_id",
      "role_id",
      "arm",
      "family",
      "psi",
      "visit_id",
      "query_deployment",
      "role_target",
      "excluded_deployment",
      "group",
      "outer",
      "inner_index",
      "prediction",
      "score0",
      "score1",
      "score2",
      "score3",
      "score4",
      "score5",
      "logp0",
      "logp1",
      "logp2",
      "logp3",
      "logp4",
      "logp5",
      "p0",
      "p1",
      "p2",
      "p3",
      "p4",
      "p5",
      "content_id",
      "label_id",
      "protocol",
      "is_U",
      "true_class",
      "truth",
      "correct",
      "CE",
      "Brier",
      "confidence",
      "true_probability",
      "true_margin",
      "top_two_margin",
      "entropy",
      "predicted_U",
      "policy_group",
      "method",
      "selected_psi"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_policy_visits.csv",
    "csv_sha256": "01c3ee35f82e97dc305db09cde8cfeab9c9dfe8e21a1086311b4d9c5cb53c1a2",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_policy_visits.json",
    "rows": 14400,
    "sha256": "379de04bc1e0192726c3bc6b96092ff341289eedad51b6a93908b5bad90d783b"
  },
  "selected_query_deployment_metrics": {
    "columns": [
      "method",
      "query_deployment",
      "policy_groups",
      "CE",
      "CE_U",
      "CE_C",
      "Brier",
      "Brier_U",
      "Brier_C",
      "F1_U",
      "F1_C",
      "F1_all",
      "accuracy"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_query_deployment_metrics.csv",
    "csv_sha256": "963f7a3766c6af3732c150faa719b42b481ddbee227c15c472a88298e9bedbbd",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_query_deployment_metrics.json",
    "rows": 28,
    "sha256": "4e1fe8abc91fa0b3f9b198da5db20725a9398519475857b3a1fd291eab83fd14"
  },
  "selected_summary": {
    "columns": [
      "method",
      "policy_groups",
      "role_query_events",
      "CE",
      "CE_U",
      "CE_C",
      "Brier",
      "Brier_U",
      "Brier_C",
      "F1_U",
      "F1_C",
      "F1_all",
      "accuracy",
      "correct",
      "correct_U",
      "correct_C",
      "C_to_U",
      "U_to_C",
      "U_internal_wrong",
      "selected_minus_one",
      "selected_zero",
      "selected_plus_one",
      "worst_query_deployment_F1_U"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_summary.csv",
    "csv_sha256": "d5c851ce7f13b8cd9276532810fa70099e04dd016f2508a27cc05cbfa6da63bc",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/selected_summary.json",
    "rows": 7,
    "sha256": "54f7ac2ab3c9b6454f331523bb139a194aa08fc7e584ae19e1c2a3f1dc60238d"
  },
  "six_class_prediction_transitions": {
    "columns": [
      "comparison",
      "true_class",
      "prediction_before",
      "prediction_after",
      "decision_state",
      "count"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/six_class_prediction_transitions.csv",
    "csv_sha256": "309add38a7c9de80dc2c7fd93f8b72788cd17b0d761c8c5f47efd184d7a6cb6a",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/six_class_prediction_transitions.json",
    "rows": 1296,
    "sha256": "b99b08620840cbee2652609db20648ce682b2db1894da3bd2b2362e32f188706"
  },
  "state_loss_contributions": {
    "columns": [
      "comparison",
      "subset",
      "loss",
      "decision_state",
      "count",
      "original_mass",
      "conditional_loss_change",
      "weighted_contribution",
      "gross_gain",
      "gross_harm",
      "absolute_change",
      "gross_gain_share",
      "gross_harm_share",
      "absolute_change_share"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/state_loss_contributions.csv",
    "csv_sha256": "792218c2d882c6746a08c6384a23d07c87a6315ada3dabbb7bb9cd3005ef4c34",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/state_loss_contributions.json",
    "rows": 144,
    "sha256": "e66105967e8e476a35a51a822ded47e6343c40fb7dd4b1a8dcd6bc237d4a5a91"
  },
  "training_score_distributions": {
    "columns": [
      "quantity",
      "parent_role_events",
      "valid_parent_role_events",
      "missing_parent_role_events",
      "mean",
      "min",
      "Q05",
      "Q50",
      "Q95",
      "max"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/training_score_distributions.csv",
    "csv_sha256": "98c8856d6fd785db99a0b5222c39e8023374c0d9baa58fae9d1498ed31760dfd",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/training_score_distributions.json",
    "rows": 10,
    "sha256": "b280c72b34977bec9d188ecbcb15dd20257c2f52597c6ad8135a3954787d5cb6"
  },
  "training_score_scope_correlations": {
    "columns": [
      "scope_id",
      "left",
      "right",
      "valid_parent_role_events",
      "Pearson",
      "Spearman"
    ],
    "csv_path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/training_score_scope_correlations.csv",
    "csv_sha256": "14fce71ba037d52f9c228b70c6d68fd3515ce4236203cd63331a7ac3a5dc14ad",
    "format": "canonical clean JSON records; CSV is human-readable companion",
    "path": "outputs/gradient-direction-material-gda1/run-01/full/analysis/tables/training_score_scope_correlations.json",
    "rows": 600,
    "sha256": "fe3850f9caf3f86c778ba50b3117a23550632ff6ec91c61b6c1f3a0b55d839ba"
  }
}
```


## 17. 训练侧评分几何与M8抵消

以下仅对原训练侧已保存评分诊断作汇总，不使用query-pre，不更新评分或政策。跨作用域出现的相同父访问仍为重复角色事件，相关性和分位数不作为独立样本检验。

| 评分 | 参照量 | 作用域数 | 可定义相关数 | scope等权Pearson | scope等权Spearman |
| --- | --- | --- | --- | --- | --- |
| GP | XI | 120 | 120 | 0.959382 | 0.969903 |
| GP | CE | 120 | 120 | -0.087271 | -0.106745 |
| GP | GG | 120 | 120 | 0.672171 | 0.676363 |
| GP | real_gradient_norm | 120 | 120 | -0.004191 | -0.059510 |
| GP | generated_gradient_norm | 120 | 120 | -0.029228 | -0.054586 |


| 量 | 父角色事件 | 有效 | 缺失 | 均值 | 最小 | Q05 | Q50 | Q95 | 最大 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CE | 17280 | 17280 | 0 | 8.577456 | -0.470178 | -0.001582 | 4.876638 | 28.565229 | 77.065641 |
| GP | 17280 | 17280 | 0 | -0.009014 | -0.514671 | -0.194023 | -0.012389 | 0.201748 | 0.673979 |
| GG | 17280 | 17280 | 0 | -0.041635 | -0.491411 | -0.227114 | -0.037161 | 0.124627 | 0.603349 |
| XI | 17280 | 17280 | 0 | -0.007988 | -0.557584 | -0.233313 | -0.012552 | 0.261617 | 0.734256 |
| generated_gradient_norm | 17280 | 17280 | 0 | 56.888821 | 0.000000 | 0.391594 | 34.912085 | 191.094591 | 357.742537 |
| real_gradient_norm | 17280 | 17280 | 0 | 0.505140 | 0.000001 | 0.007664 | 0.218061 | 1.968556 | 9.599681 |
| group_gradient_norm | 17280 | 17280 | 0 | 0.428087 | 0.008731 | 0.054929 | 0.315669 | 1.169394 | 2.944557 |
| M8_mean_individual_gradient_norm | 17280 | 17280 | 0 | 64.103578 | 0.000000 | 0.418933 | 40.940993 | 211.096595 | 359.296556 |
| M8_cancellation_ratio | 17280 | 17280 | 0 | 0.887270 | 0.668206 | 0.781702 | 0.888778 | 0.985590 | 1.000000 |
| M8_individual_cosine_mean | 17280 | 17280 | 0 | -0.004089 | -0.413116 | -0.168397 | -0.007932 | 0.192300 | 0.614841 |


梯度方向与输入相似性接近可解释一部分共同排序，但相关性不是两种训练政策等效的证明；M8先平均梯度会发生抵消，其大小仅作定位，不据此删视图或改强度。
