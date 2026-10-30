# PCGR1 跨部署配对一致性几何正则：完整实验报告

日期：2026-10-24。状态：全部60角色、七臂、420个逻辑模型端点和10,080条H-post预测已封存并完成独立统计重放。

## 1. 实验目的与结论摘要

本轮在固定167维表示和完整StrongPost三槽风险上，将合法目标C的跨侧变化几何加入分类器二次正则。唯一主候选为Pair-Cov-Reg；Pair-M2-Reg是独立登记的次要家族，不在结果出现后互换主次。

主家族：相对 S、Iso-Reg、PostRep-Reg、Group-Cov-Reg、Pair-M2-Reg 的区间包含零。

次要家族：相对 S、Iso-Reg、PostRep-Reg、Group-M2-Reg 的区间包含零。

| arm           |     F1_U |     F1_C |   F1_all |       CE |     CE_U |     CE_C |    Brier |   Brier_U |   Brier_C |   worst_deployment_F1_U |
|:--------------|---------:|---------:|---------:|---------:|---------:|---------:|---------:|----------:|----------:|------------------------:|
| S             | 0.841563 | 0.875558 | 0.864226 | 0.422030 | 0.633359 | 0.316365 | 0.204817 |  0.309596 |  0.152428 |                0.747764 |
| Iso-Reg       | 0.832749 | 0.878903 | 0.863518 | 0.423388 | 0.611820 | 0.329172 | 0.208629 |  0.312581 |  0.156653 |                0.735967 |
| PostRep-Reg   | 0.847947 | 0.880344 | 0.869545 | 0.404755 | 0.586491 | 0.313887 | 0.196527 |  0.289421 |  0.150080 |                0.771788 |
| Group-M2-Reg  | 0.838741 | 0.877817 | 0.864792 | 0.414209 | 0.612960 | 0.314833 | 0.201633 |  0.301974 |  0.151462 |                0.745051 |
| Group-Cov-Reg | 0.837275 | 0.880446 | 0.866056 | 0.416037 | 0.598781 | 0.324665 | 0.201619 |  0.298059 |  0.153399 |                0.750363 |
| Pair-M2-Reg   | 0.838819 | 0.877605 | 0.864676 | 0.420258 | 0.625689 | 0.317543 | 0.203388 |  0.306473 |  0.151846 |                0.738146 |
| Pair-Cov-Reg  | 0.845985 | 0.876410 | 0.866268 | 0.421722 | 0.614551 | 0.325308 | 0.201039 |  0.297041 |  0.153038 |                0.761261 |

![七臂总体结果](figures/pooled-results.png)

## 2. 数据、分类对象与隔离方式

分类对象是一次访问，而不是连接或PCAP分片。固定30个全局内容、六类业务、四个TCP部署、四次重复，合计480次不同访问和23,566对共同有效排他TCP连接。五个内容外折×四目标部署×三个遮蔽组形成60角色。同一内容的全部部署、重复、两侧和内部连接整体进入同一外折。

每正式角色有三源288次真实post访问，目标C的16内容64次访问，目标U训练部分8内容32次访问（两侧数值不使用），H为六个全局留出内容24次访问。每臂1,440条角色化预测对应同一480次访问；不能将1,440、10,080或连接数当独立样本量。

内层沿用两个源内容折，每折216个源post、216个CORAL计算行和48个C-post计算行，共480行；72个源query访问用于选择lambda2。外层640计算行由288源post、288源CORAL和64目标C-post组成。

六业务：bing.com::search_results_view；developer.mozilla.org::document_view；github.com::repository_view；wikipedia.org::article_view；youtube.com::search_results_view；youtube.com::video_playback。部署：shadowsocks、vless、trojan、vmess。

## 3. 表示、材料、目标和模型配置

固定Z167-POS=96维物理直方图＋11维绝对总量＋60维正支撑分位数。均值与总体标准差只由当前作用域真实源post和C-post拟合，pre/post几何使用同一个post尺度。分类输入不含IP、端口、SNI、URL字符串或协议/内容身份坐标。

各业务质量均为1/6。U业务的source-post和source-CORAL各为1/12；C业务三槽分别为1/24、1/24、1/12；三个槽总质量各1/3。损失为加权CE之和，不再除计算行数。本轮没有原生成路线的1/30合成槽。

分类器是六类线性softmax，bias不正则；目标为加权CE＋lambda1||W||²＋(lambda2/5)||P6 W L||²。lambda1=0.0005(1+t)，t从历史Z167-POS选择认证复用。矩阵非退化时迹归一化为167，原始迹≤1e-12时登记合法零矩阵。

六个几何臂分别为单位阵、C-post内容内重复差、匿名4×4组差的M2/Cov、真实同次差的M2/Cov。协方差是全C的总体差分协方差，不等于纯重复噪声。归一化和选参不同，Cov/M2差不能单独归因为均值项。

每臂独立从[0,0.0005,0.0025,0.01,0.05,0.25]以两内折共144个query预测的CE选参；1e-12内并列优先较小lambda2。零系数及合法零矩阵是原S同目标别名，直接认证复用，不重训制造数值差异。

Pytorch312、CUDA float64，最多1024次LBFGS＋32次Newton，原坐标最大梯度≤1e-5，独立目标/梯度重放误差<1e-10；依赖、数据权限、基础L2及验收政策保持登记定义。

## 4. 具体执行步骤

1. P0：认证历史合同、源码、包和S端点，建立独立权限及启动链路，复核内外层材料与几何匿名多重集。
2. P1：合成代数/梯度/Hessian/CUDA检查和固定真实工程先导，记录串行与最多八streams的吞吐及完整预算。
3. P2：补齐六几何臂五个非零候选及两个内折；独立数值验收后封存全60角色选择。
4. P3：拟合或认证复用全部最终端点，420逻辑模型全局封存后读取H-post，只投影visit_id及167输入列。
5. 全10,080预测封存后读取H-label，计算完整六类混淆及共享内容簇区间；C几何仅作冻结诊断。
6. P5：独立复核哈希、覆盖、精确S别名、混淆、错误翻转、实践代价和固定seed bootstrap，再生成本报告。

## 5. 正式比较与统计定义

每部署×遮蔽组合合并五折120条预测后构造完整6×6混淆矩阵，再计算U两类及C四类F1，最后12个cell等权。C→U误报保留在完整混淆矩阵，不另做简化二分类。CE与Brier的all/U/C范围分别列明。

按六业务各五内容分层、有放回抽取30个全局内容簇，10,000次共享重数，seed=20261024。主家族五项各99%双侧区间；次要家族四项各98.75%，两个家族分别控制。区间条件于固定模型。

### 5.1 唯一确认性主家族

|   CI_high |    CI_low | candidate    |   delta_F1_U | negative_increment   | positive_increment   | reference     |
|----------:|----------:|:-------------|-------------:|:---------------------|:---------------------|:--------------|
|  0.022732 | -0.011933 | Pair-Cov-Reg |     0.004422 | False                | False                | S             |
|  0.031734 | -0.003647 | Pair-Cov-Reg |     0.013236 | False                | False                | Iso-Reg       |
|  0.018295 | -0.022311 | Pair-Cov-Reg |    -0.001961 | False                | False                | PostRep-Reg   |
|  0.032369 | -0.009955 | Pair-Cov-Reg |     0.008711 | False                | False                | Group-Cov-Reg |
|  0.021613 | -0.006434 | Pair-Cov-Reg |     0.007167 | False                | False                | Pair-M2-Reg   |

### 5.2 预登记次要家族

|   CI_high |    CI_low | candidate   |   delta_F1_U | negative_increment   | positive_increment   | reference    |
|----------:|----------:|:------------|-------------:|:---------------------|:---------------------|:-------------|
|  0.005276 | -0.009548 | Pair-M2-Reg |    -0.002745 | False                | False                | S            |
|  0.022744 | -0.010323 | Pair-M2-Reg |     0.006070 | False                | False                | Iso-Reg      |
|  0.007709 | -0.026984 | Pair-M2-Reg |    -0.009128 | False                | False                | PostRep-Reg  |
|  0.005078 | -0.004706 | Pair-M2-Reg |     0.000078 | False                | False                | Group-M2-Reg |

![预登记区间](figures/comparison-intervals.png)

## 6. 部署、遮蔽、逐业务与错误翻转

### 6.1 各部署（遮蔽等权）

| target      | arm           |   F1_all |   accuracy |       CE |    Brier |     F1_U |   accuracy_U |     CE_U |   Brier_U |     F1_C |   accuracy_C |     CE_C |   Brier_C |
|:------------|:--------------|---------:|-----------:|---------:|---------:|---------:|-------------:|---------:|----------:|---------:|-------------:|---------:|----------:|
| shadowsocks | S             | 0.804035 |   0.808333 | 0.556140 | 0.286555 | 0.747764 |     0.666667 | 0.945754 |  0.492166 | 0.832171 |     0.879167 | 0.361332 |  0.183749 |
| shadowsocks | Iso-Reg       | 0.809549 |   0.816667 | 0.531503 | 0.282409 | 0.735967 |     0.641667 | 0.883513 |  0.494562 | 0.846341 |     0.904167 | 0.355498 |  0.176333 |
| shadowsocks | PostRep-Reg   | 0.826711 |   0.830556 | 0.511738 | 0.260821 | 0.771788 |     0.691667 | 0.871369 |  0.449937 | 0.854173 |     0.900000 | 0.331922 |  0.166264 |
| shadowsocks | Group-M2-Reg  | 0.809487 |   0.813889 | 0.533907 | 0.276002 | 0.745051 |     0.658333 | 0.914425 |  0.480008 | 0.841704 |     0.891667 | 0.343648 |  0.173999 |
| shadowsocks | Group-Cov-Reg | 0.812478 |   0.816667 | 0.517247 | 0.273598 | 0.750363 |     0.658333 | 0.886997 |  0.482582 | 0.843535 |     0.895833 | 0.332371 |  0.169106 |
| shadowsocks | Pair-M2-Reg   | 0.803806 |   0.808333 | 0.553816 | 0.285275 | 0.738146 |     0.658333 | 0.944661 |  0.494637 | 0.836635 |     0.883333 | 0.358393 |  0.180593 |
| shadowsocks | Pair-Cov-Reg  | 0.805295 |   0.808333 | 0.551763 | 0.282971 | 0.761261 |     0.683333 | 0.907686 |  0.467606 | 0.827312 |     0.870833 | 0.373801 |  0.190654 |
| vless       | S             | 0.850145 |   0.850000 | 0.528120 | 0.237098 | 0.835817 |     0.791667 | 0.732264 |  0.325207 | 0.857309 |     0.879167 | 0.426048 |  0.193044 |
| vless       | Iso-Reg       | 0.850145 |   0.850000 | 0.521871 | 0.235425 | 0.835817 |     0.791667 | 0.719472 |  0.323586 | 0.857309 |     0.879167 | 0.423071 |  0.191345 |
| vless       | PostRep-Reg   | 0.847188 |   0.847222 | 0.516377 | 0.232517 | 0.831994 |     0.791667 | 0.677485 |  0.307202 | 0.854785 |     0.875000 | 0.435823 |  0.195174 |
| vless       | Group-M2-Reg  | 0.850238 |   0.850000 | 0.515387 | 0.231695 | 0.832875 |     0.791667 | 0.710048 |  0.319096 | 0.858919 |     0.879167 | 0.418056 |  0.187994 |
| vless       | Group-Cov-Reg | 0.852908 |   0.852778 | 0.505182 | 0.225850 | 0.836024 |     0.791667 | 0.685122 |  0.304546 | 0.861350 |     0.883333 | 0.415212 |  0.186502 |
| vless       | Pair-M2-Reg   | 0.852857 |   0.852778 | 0.519154 | 0.231612 | 0.835817 |     0.791667 | 0.723993 |  0.319833 | 0.861376 |     0.883333 | 0.416734 |  0.187502 |
| vless       | Pair-Cov-Reg  | 0.858542 |   0.858333 | 0.513261 | 0.223132 | 0.843837 |     0.791667 | 0.714823 |  0.309056 | 0.865894 |     0.891667 | 0.412480 |  0.180170 |
| trojan      | S             | 0.919048 |   0.919444 | 0.239495 | 0.120683 | 0.926873 |     0.908333 | 0.314413 |  0.151016 | 0.915135 |     0.925000 | 0.202036 |  0.105516 |
| trojan      | Iso-Reg       | 0.913725 |   0.913889 | 0.277862 | 0.136519 | 0.910640 |     0.900000 | 0.336354 |  0.166461 | 0.915267 |     0.920833 | 0.248615 |  0.121548 |
| trojan      | PostRep-Reg   | 0.922147 |   0.922222 | 0.232374 | 0.115840 | 0.927103 |     0.908333 | 0.286944 |  0.138537 | 0.919669 |     0.929167 | 0.205089 |  0.104491 |
| trojan      | Group-M2-Reg  | 0.921916 |   0.922222 | 0.242146 | 0.121957 | 0.927986 |     0.916667 | 0.307950 |  0.147841 | 0.918881 |     0.925000 | 0.209244 |  0.109015 |
| trojan      | Group-Cov-Reg | 0.919759 |   0.919444 | 0.265348 | 0.123475 | 0.913543 |     0.891667 | 0.313623 |  0.150130 | 0.922867 |     0.933333 | 0.241210 |  0.110147 |
| trojan      | Pair-M2-Reg   | 0.922004 |   0.922222 | 0.240336 | 0.120933 | 0.927773 |     0.916667 | 0.308111 |  0.149708 | 0.919120 |     0.925000 | 0.206449 |  0.106546 |
| trojan      | Pair-Cov-Reg  | 0.922027 |   0.922222 | 0.246436 | 0.121925 | 0.927536 |     0.908333 | 0.309917 |  0.156552 | 0.919272 |     0.929167 | 0.214696 |  0.104611 |
| vmess       | S             | 0.883677 |   0.886111 | 0.364364 | 0.174934 | 0.855799 |     0.808333 | 0.541005 |  0.269994 | 0.897616 |     0.925000 | 0.276044 |  0.127404 |
| vmess       | Iso-Reg       | 0.880653 |   0.883333 | 0.362318 | 0.180164 | 0.848571 |     0.800000 | 0.507943 |  0.265715 | 0.896694 |     0.925000 | 0.289505 |  0.137388 |
| vmess       | PostRep-Reg   | 0.882133 |   0.883333 | 0.358530 | 0.176929 | 0.860903 |     0.816667 | 0.510166 |  0.262007 | 0.892749 |     0.916667 | 0.282713 |  0.134390 |
| vmess       | Group-M2-Reg  | 0.877527 |   0.880556 | 0.365396 | 0.176878 | 0.849050 |     0.808333 | 0.519418 |  0.260950 | 0.891765 |     0.916667 | 0.288386 |  0.134842 |
| vmess       | Group-Cov-Reg | 0.879078 |   0.880556 | 0.376372 | 0.183555 | 0.849169 |     0.808333 | 0.509383 |  0.254980 | 0.894032 |     0.916667 | 0.309867 |  0.147843 |
| vmess       | Pair-M2-Reg   | 0.880039 |   0.883333 | 0.367727 | 0.175733 | 0.853538 |     0.816667 | 0.525990 |  0.261713 | 0.893289 |     0.916667 | 0.288595 |  0.132743 |
| vmess       | Pair-Cov-Reg  | 0.879209 |   0.880556 | 0.375429 | 0.176127 | 0.851307 |     0.808333 | 0.525776 |  0.254950 | 0.893160 |     0.916667 | 0.300255 |  0.136715 |

![部署分项](figures/deployment-results.png)

### 6.2 各业务F1（部署与遮蔽等权，描述性）

| arm           | label_id                             |       F1 |
|:--------------|:-------------------------------------|---------:|
| S             | bing.com::search_results_view        | 0.850314 |
| S             | developer.mozilla.org::document_view | 0.793257 |
| S             | github.com::repository_view          | 0.942439 |
| S             | wikipedia.org::article_view          | 0.823631 |
| S             | youtube.com::search_results_view     | 0.888645 |
| S             | youtube.com::video_playback          | 0.887071 |
| Iso-Reg       | bing.com::search_results_view        | 0.858110 |
| Iso-Reg       | developer.mozilla.org::document_view | 0.794336 |
| Iso-Reg       | github.com::repository_view          | 0.946864 |
| Iso-Reg       | wikipedia.org::article_view          | 0.806670 |
| Iso-Reg       | youtube.com::search_results_view     | 0.894279 |
| Iso-Reg       | youtube.com::video_playback          | 0.880849 |
| PostRep-Reg   | bing.com::search_results_view        | 0.856540 |
| PostRep-Reg   | developer.mozilla.org::document_view | 0.805369 |
| PostRep-Reg   | github.com::repository_view          | 0.945934 |
| PostRep-Reg   | wikipedia.org::article_view          | 0.816713 |
| PostRep-Reg   | youtube.com::search_results_view     | 0.892920 |
| PostRep-Reg   | youtube.com::video_playback          | 0.899794 |
| Group-M2-Reg  | bing.com::search_results_view        | 0.854190 |
| Group-M2-Reg  | developer.mozilla.org::document_view | 0.788192 |
| Group-M2-Reg  | github.com::repository_view          | 0.944542 |
| Group-M2-Reg  | wikipedia.org::article_view          | 0.816790 |
| Group-M2-Reg  | youtube.com::search_results_view     | 0.891752 |
| Group-M2-Reg  | youtube.com::video_playback          | 0.893284 |
| Group-Cov-Reg | bing.com::search_results_view        | 0.861441 |
| Group-Cov-Reg | developer.mozilla.org::document_view | 0.783694 |
| Group-Cov-Reg | github.com::repository_view          | 0.946199 |
| Group-Cov-Reg | wikipedia.org::article_view          | 0.806679 |
| Group-Cov-Reg | youtube.com::search_results_view     | 0.900074 |
| Group-Cov-Reg | youtube.com::video_playback          | 0.898248 |
| Pair-M2-Reg   | bing.com::search_results_view        | 0.857169 |
| Pair-M2-Reg   | developer.mozilla.org::document_view | 0.787471 |
| Pair-M2-Reg   | github.com::repository_view          | 0.942527 |
| Pair-M2-Reg   | wikipedia.org::article_view          | 0.813558 |
| Pair-M2-Reg   | youtube.com::search_results_view     | 0.895894 |
| Pair-M2-Reg   | youtube.com::video_playback          | 0.891439 |
| Pair-Cov-Reg  | bing.com::search_results_view        | 0.850972 |
| Pair-Cov-Reg  | developer.mozilla.org::document_view | 0.795024 |
| Pair-Cov-Reg  | github.com::repository_view          | 0.938521 |
| Pair-Cov-Reg  | wikipedia.org::article_view          | 0.822581 |
| Pair-Cov-Reg  | youtube.com::search_results_view     | 0.893251 |
| Pair-Cov-Reg  | youtube.com::video_playback          | 0.897261 |

### 6.3 修复与新增错误

下表是角色化预测计数，同一次访问在三个遮蔽及多个比较中复用；不代表额外独立内容。逐内容、逐访问和两方法置信度已保留在error-flips.parquet。

| candidate    | reference     | is_U   |   repaired |   added_error |   changed |   rows |
|:-------------|:--------------|:-------|-----------:|--------------:|----------:|-------:|
| Pair-Cov-Reg | Group-Cov-Reg | False  |         10 |            15 |        26 |    960 |
| Pair-Cov-Reg | Group-Cov-Reg | True   |         14 |             9 |        25 |    480 |
| Pair-Cov-Reg | Iso-Reg       | False  |         11 |            16 |        30 |    960 |
| Pair-Cov-Reg | Iso-Reg       | True   |         17 |            10 |        30 |    480 |
| Pair-Cov-Reg | Pair-M2-Reg   | False  |          7 |             7 |        16 |    960 |
| Pair-Cov-Reg | Pair-M2-Reg   | True   |          8 |             7 |        17 |    480 |
| Pair-Cov-Reg | PostRep-Reg   | False  |         12 |            15 |        33 |    960 |
| Pair-Cov-Reg | PostRep-Reg   | True   |         15 |            17 |        35 |    480 |
| Pair-Cov-Reg | S             | False  |          9 |             9 |        20 |    960 |
| Pair-Cov-Reg | S             | True   |         11 |             9 |        23 |    480 |
| Pair-M2-Reg  | Group-M2-Reg  | False  |          2 |             3 |         7 |    960 |
| Pair-M2-Reg  | Group-M2-Reg  | True   |          2 |             1 |         4 |    480 |
| Pair-M2-Reg  | Iso-Reg       | False  |          6 |            11 |        19 |    960 |
| Pair-M2-Reg  | Iso-Reg       | True   |         14 |             8 |        25 |    480 |
| Pair-M2-Reg  | PostRep-Reg   | False  |         11 |            14 |        31 |    960 |
| Pair-M2-Reg  | PostRep-Reg   | True   |         10 |            13 |        27 |    480 |
| Pair-M2-Reg  | S             | False  |          4 |             4 |         8 |    960 |
| Pair-M2-Reg  | S             | True   |          4 |             3 |        11 |    480 |

### 6.4 C实践代价（相对同轮S）

总体F1_C代价上限0.01，各部署上限0.02；只作最终筛查，不据此在H上回退或重新选参。

| arm           |   overall_C_F1_cost | passed   |   shadowsocks |     vless |    trojan |    vmess |
|:--------------|--------------------:|:---------|--------------:|----------:|----------:|---------:|
| S             |            0.000000 | True     |      0.000000 |  0.000000 |  0.000000 | 0.000000 |
| Iso-Reg       |           -0.003345 | True     |     -0.014170 |  0.000000 | -0.000132 | 0.000922 |
| PostRep-Reg   |           -0.004786 | True     |     -0.022002 |  0.002523 | -0.004534 | 0.004867 |
| Group-M2-Reg  |           -0.002259 | True     |     -0.009533 | -0.001610 | -0.003746 | 0.005852 |
| Group-Cov-Reg |           -0.004888 | True     |     -0.011364 | -0.004041 | -0.007732 | 0.003584 |
| Pair-M2-Reg   |           -0.002047 | True     |     -0.004464 | -0.004067 | -0.003985 | 0.004327 |
| Pair-Cov-Reg  |           -0.000852 | True     |      0.004859 | -0.008586 | -0.004137 | 0.004456 |

## 7. 选择政策与C几何机制诊断

### 7.1 lambda2选择分布

| arm           |   lambda2 |   roles |
|:--------------|----------:|--------:|
| Group-Cov-Reg |  0.000000 |       4 |
| Group-Cov-Reg |  0.000500 |       4 |
| Group-Cov-Reg |  0.002500 |       5 |
| Group-Cov-Reg |  0.010000 |       2 |
| Group-Cov-Reg |  0.050000 |      18 |
| Group-Cov-Reg |  0.250000 |      27 |
| Group-M2-Reg  |  0.000000 |       6 |
| Group-M2-Reg  |  0.000500 |       2 |
| Group-M2-Reg  |  0.002500 |       3 |
| Group-M2-Reg  |  0.010000 |       1 |
| Group-M2-Reg  |  0.050000 |       1 |
| Group-M2-Reg  |  0.250000 |      47 |
| Iso-Reg       |  0.000000 |       4 |
| Iso-Reg       |  0.000500 |       5 |
| Iso-Reg       |  0.002500 |       4 |
| Iso-Reg       |  0.010000 |      10 |
| Iso-Reg       |  0.050000 |      37 |
| Pair-Cov-Reg  |  0.000000 |       7 |
| Pair-Cov-Reg  |  0.000500 |       5 |
| Pair-Cov-Reg  |  0.010000 |       6 |
| Pair-Cov-Reg  |  0.050000 |      16 |
| Pair-Cov-Reg  |  0.250000 |      26 |
| Pair-M2-Reg   |  0.000000 |       7 |
| Pair-M2-Reg   |  0.000500 |       3 |
| Pair-M2-Reg   |  0.002500 |       4 |
| Pair-M2-Reg   |  0.010000 |       1 |
| Pair-M2-Reg   |  0.050000 |       1 |
| Pair-M2-Reg   |  0.250000 |      44 |
| PostRep-Reg   |  0.000000 |       9 |
| PostRep-Reg   |  0.000500 |       8 |
| PostRep-Reg   |  0.002500 |      17 |
| PostRep-Reg   |  0.010000 |      18 |
| PostRep-Reg   |  0.050000 |       8 |
| S             |  0.000000 |      60 |

### 7.2 共同C几何交叉评价

所有七臂的同一W在相同原始Pair-M2、Pair-Cov、Group及PostRep矩阵上交叉评价；raw_relative_score_squared是||相对logit差||²总体均值（或对应协方差量），除5项另列，归一化量不与原始量混用。

| arm           | evaluated_geometry   |   raw_relative_score_squared |   raw_per_contrast |   normalized_per_contrast |   mean_score_squared |
|:--------------|:---------------------|-----------------------------:|-------------------:|--------------------------:|---------------------:|
| S             | Iso-Reg              |                    28.308005 |           5.661601 |                  5.661601 |             0.000000 |
| S             | PostRep-Reg          |                    39.509891 |           7.901978 |                  9.347369 |             0.000000 |
| S             | Group-M2-Reg         |                  5946.292938 |        1189.258588 |                  4.568105 |          5730.631110 |
| S             | Group-Cov-Reg        |                   215.661827 |          43.132365 |                  5.254265 |          5730.631110 |
| S             | Pair-M2-Reg          |                  5928.675754 |        1185.735151 |                  4.560459 |          5730.631110 |
| S             | Pair-Cov-Reg         |                   198.044643 |          39.608929 |                  5.003148 |          5730.631110 |
| Iso-Reg       | Iso-Reg              |                    16.002993 |           3.200599 |                  3.200599 |             0.000000 |
| Iso-Reg       | PostRep-Reg          |                    25.982589 |           5.196518 |                  6.154444 |             0.000000 |
| Iso-Reg       | Group-M2-Reg         |                  3107.396264 |         621.479253 |                  2.419558 |          2990.088905 |
| Iso-Reg       | Group-Cov-Reg        |                   117.307359 |          23.461472 |                  2.895968 |          2990.088905 |
| Iso-Reg       | Pair-M2-Reg          |                  3096.534270 |         619.306854 |                  2.414093 |          2990.088905 |
| Iso-Reg       | Pair-Cov-Reg         |                   106.445365 |          21.289073 |                  2.719193 |          2990.088905 |
| PostRep-Reg   | Iso-Reg              |                    27.197215 |           5.439443 |                  5.439443 |             0.000000 |
| PostRep-Reg   | PostRep-Reg          |                    21.426063 |           4.285213 |                  4.905213 |             0.000000 |
| PostRep-Reg   | Group-M2-Reg         |                  4746.458600 |         949.291720 |                  3.612037 |          4577.510876 |
| PostRep-Reg   | Group-Cov-Reg        |                   168.947724 |          33.789545 |                  4.079676 |          4577.510876 |
| PostRep-Reg   | Pair-M2-Reg          |                  4737.425164 |         947.485033 |                  3.609850 |          4577.510876 |
| PostRep-Reg   | Pair-Cov-Reg         |                   159.914289 |          31.982858 |                  4.010528 |          4577.510876 |
| Group-M2-Reg  | Iso-Reg              |                    27.498859 |           5.499772 |                  5.499772 |             0.000000 |
| Group-M2-Reg  | PostRep-Reg          |                    33.440909 |           6.688182 |                  7.908527 |             0.000000 |
| Group-M2-Reg  | Group-M2-Reg         |                   632.648832 |         126.529766 |                  0.514127 |           580.273245 |
| Group-M2-Reg  | Group-Cov-Reg        |                    52.375587 |          10.475117 |                  1.384595 |           580.273245 |
| Group-M2-Reg  | Pair-M2-Reg          |                   614.734421 |         122.946884 |                  0.500669 |           580.273245 |
| Group-M2-Reg  | Pair-Cov-Reg         |                    34.461176 |           6.892235 |                  0.973423 |           580.273245 |
| Group-Cov-Reg | Iso-Reg              |                    25.494327 |           5.098865 |                  5.098865 |             0.000000 |
| Group-Cov-Reg | PostRep-Reg          |                    21.133250 |           4.226650 |                  4.748498 |             0.000000 |
| Group-Cov-Reg | Group-M2-Reg         |                   440.543435 |          88.108687 |                  0.357255 |           409.347869 |
| Group-Cov-Reg | Group-Cov-Reg        |                    31.195566 |           6.239113 |                  0.793312 |           409.347869 |
| Group-Cov-Reg | Pair-M2-Reg          |                   430.730735 |          86.146147 |                  0.350066 |           409.347869 |
| Group-Cov-Reg | Pair-Cov-Reg         |                    21.382867 |           4.276573 |                  0.577593 |           409.347869 |
| Pair-M2-Reg   | Iso-Reg              |                    27.940350 |           5.588070 |                  5.588070 |             0.000000 |
| Pair-M2-Reg   | PostRep-Reg          |                    37.715907 |           7.543181 |                  8.904460 |             0.000000 |
| Pair-M2-Reg   | Group-M2-Reg         |                   952.733655 |         190.546731 |                  0.747384 |           888.392744 |
| Pair-M2-Reg   | Group-Cov-Reg        |                    64.340911 |          12.868182 |                  1.710047 |           888.392744 |
| Pair-M2-Reg   | Pair-M2-Reg          |                   930.950255 |         186.190051 |                  0.730868 |           888.392744 |
| Pair-M2-Reg   | Pair-Cov-Reg         |                    42.557511 |           8.511502 |                  1.202070 |           888.392744 |
| Pair-Cov-Reg  | Iso-Reg              |                    27.150346 |           5.430069 |                  5.430069 |             0.000000 |
| Pair-Cov-Reg  | PostRep-Reg          |                    34.703972 |           6.940794 |                  8.128255 |             0.000000 |
| Pair-Cov-Reg  | Group-M2-Reg         |                   913.672941 |         182.734588 |                  0.712125 |           860.264718 |
| Pair-Cov-Reg  | Group-Cov-Reg        |                    53.408224 |          10.681645 |                  1.405744 |           860.264718 |
| Pair-Cov-Reg  | Pair-M2-Reg          |                   892.465536 |         178.493107 |                  0.696016 |           860.264718 |
| Pair-Cov-Reg  | Pair-Cov-Reg         |                    32.200818 |           6.440164 |                  0.897557 |           860.264718 |

k=1/5/10的权重能量与谱惩罚贡献详见C-topk-energy.parquet。若k切中并列特征值，包含完整并列子空间；零几何/零权重标记未定义，不制造除零比例。C是训练校准范围，这些值不能替代H上的泛化分类结论。

## 8. 计算成本、封存和核验

下表按新命名空间中已接受的唯一物理拟合文件统计；零系数逻辑别名不重复计数，吞吐重复求解和其他工程活动仍以工程记录及总活动台账单列，不与正式候选数混同。

| arm           | scope   |   fits |   sum_seconds |   mean_seconds |   maximum_seconds |   Newton_trigger_rate |   maximum_original_gradient |
|:--------------|:--------|-------:|--------------:|---------------:|------------------:|----------------------:|----------------------------:|
| Group-Cov-Reg | i0      |    300 |   1264.544640 |       4.215149 |          8.453688 |              0.000000 |                    0.000010 |
| Group-Cov-Reg | i1      |    300 |   1304.044871 |       4.346816 |          8.197438 |              0.000000 |                    0.000010 |
| Group-Cov-Reg | outer   |     56 |     25.650210 |       0.458039 |          0.882913 |              0.000000 |                    0.000010 |
| Group-M2-Reg  | i0      |    300 |   1463.102072 |       4.877007 |          8.714409 |              0.000000 |                    0.000010 |
| Group-M2-Reg  | i1      |    300 |   1524.689905 |       5.082300 |          8.521452 |              0.000000 |                    0.000010 |
| Group-M2-Reg  | outer   |     54 |     29.820915 |       0.552239 |          1.003230 |              0.000000 |                    0.000010 |
| Iso-Reg       | i0      |    300 |    877.873054 |       2.926244 |          8.257826 |              0.000000 |                    0.000010 |
| Iso-Reg       | i1      |    300 |    853.052905 |       2.843510 |          7.467354 |              0.000000 |                    0.000010 |
| Iso-Reg       | outer   |     60 |     22.956063 |       0.382601 |          1.061339 |              0.000000 |                    0.000010 |
| Pair-Cov-Reg  | i0      |    300 |   1036.838015 |       3.456127 |          8.366126 |              0.000000 |                    0.000010 |
| Pair-Cov-Reg  | i1      |    300 |   1036.632371 |       3.455441 |          7.759628 |              0.000000 |                    0.000010 |
| Pair-Cov-Reg  | outer   |     56 |     30.588025 |       0.546215 |          1.058400 |              0.000000 |                    0.000010 |
| Pair-M2-Reg   | i0      |    300 |   1503.559372 |       5.011865 |         10.466330 |              0.000000 |                    0.000010 |
| Pair-M2-Reg   | i1      |    300 |   1536.553991 |       5.121847 |          8.549510 |              0.000000 |                    0.000010 |
| Pair-M2-Reg   | outer   |     53 |     31.193572 |       0.588558 |          0.952410 |              0.000000 |                    0.000010 |
| PostRep-Reg   | i0      |    300 |    965.011146 |       3.216704 |          7.614822 |              0.000000 |                    0.000010 |
| PostRep-Reg   | i1      |    300 |    936.897921 |       3.122993 |          7.099758 |              0.000000 |                    0.000010 |
| PostRep-Reg   | outer   |     51 |     23.591694 |       0.462582 |          0.723452 |              0.000000 |                    0.000010 |

预算台账（本报告阶段开始时的已封存记录；最终完整活动时间以cost-ledger.json为准）：

```json
{
  "activity_seconds": 2362.095176099974,
  "stages": [
    {
      "seconds": 1.5909661000478081,
      "stage": "P0_registration",
      "status": "complete"
    },
    {
      "access_log": "outputs/paired-consistency-regularization-20261024/run-01/access-logs/P0_startup_synthetic-1792776699734074300.json",
      "access_sha256": "9e9ba0a2d6de5abeac617c9d4e276803b3134f93e82c9edb408ad45197ef20ca",
      "seconds": 14.916509000002407,
      "stage": "P0_startup_synthetic",
      "status": "complete",
      "unix": 1792776699.7365704
    },
    {
      "access_log": "outputs/paired-consistency-regularization-20261024/run-01/access-logs/P0_legacy_compatibility-1792776718207852100.json",
      "access_sha256": "45a411fe59a0489ccfcb67ae6b99dba090a4f75752b1d1721624a6a10b762a06",
      "seconds": 18.465456200006884,
      "stage": "P0_legacy_compatibility",
      "status": "complete",
      "unix": 1792776718.2308533
    },
    {
      "access_log": "outputs/paired-consistency-regularization-20261024/run-01/access-logs/P1_fixed_engineering-1792776780783343400.json",
      "access_sha256": "6865b98752ce9a90f80b6651882b12db8b12997f18e46f2f3403672865c6db84",
      "seconds": 49.76164899999276,
      "stage": "P1_fixed_engineering",
      "status": "complete",
      "unix": 1792776780.787342
    },
    {
      "seconds": 0.05816600000252947,
      "stage": "engineering_scheduler_adoption",
      "status": "complete",
      "unix": 1792776942.6932921
    },
    {
      "access_log": "outputs/paired-consistency-regularization-20261024/run-01/access-logs/P2_all_source_selection-1792778968592040100.json",
      "access_sha256": "f06efee1faf4109cb14b1f99c96d04c0060536f66113282a94f597a6dc418fd7",
      "seconds": 2021.1000920999795,
      "stage": "P2_all_source_selection",
      "status": "complete",
      "unix": 1792778968.62104
    },
    {
      "access_log": "outputs/paired-consistency-regularization-20261024/run-01/access-logs/P3_all_model_endpoints-1792779194820905400.json",
      "access_sha256": "f750f0b3d6e24fad9ddf33c1712b5968f31effa6b8e90116afdbe2235630593e",
      "seconds": 226.19304149999516,
      "stage": "P3_all_model_endpoints",
      "status": "complete",
      "unix": 1792779194.8325422
    },
    {
      "access_log": "outputs/paired-consistency-regularization-20261024/run-01/access-logs/P3_post_only_prediction-1792779201796844500.json",
      "access_sha256": "fe348938ef006341178018367af1658488a0ead61c71b128735ec1734ec45bcb",
      "seconds": 6.957674600009341,
      "stage": "P3_post_only_prediction",
      "status": "complete",
      "unix": 1792779201.8048449
    },
    {
      "access_log": "outputs/paired-consistency-regularization-20261024/run-01/access-logs/P4_fixed_model_scoring-1792779204566199500.json",
      "access_sha256": "4e12634c106749a88c90839cdfa320757f4e0c6ec946471d73a6f46f28808181",
      "seconds": 2.7523975999793038,
      "stage": "P4_fixed_model_scoring",
      "status": "complete",
      "unix": 1792779204.5692012
    },
    {
      "access_log": "outputs/paired-consistency-regularization-20261024/run-01/access-logs/P4_C_only_geometry_diagnostics-1792779221902804500.json",
      "access_sha256": "97d0bd11774fc1ba33869ab71515931530bbafc3c2abcad1529ae1de202bc312",
      "seconds": 17.326691199967172,
      "stage": "P4_C_only_geometry_diagnostics",
      "status": "complete",
      "unix": 1792779221.9088037
    },
    {
      "access_log": "outputs/paired-consistency-regularization-20261024/run-01/access-logs/P5_independent_verification-1792779224889193300.json",
      "access_sha256": "b3a0ca0d069b31adf1db44e812fec26c1ce12cb38623c7c989dbdd0bea065f20",
      "seconds": 2.972533599997405,
      "stage": "P5_independent_verification",
      "status": "complete",
      "unix": 1792779224.892195
    }
  ]
}
```

独立核验：

```json
{
  "bootstrap_draws": 10000,
  "bootstrap_seed": 20261024,
  "exact_S_alias_endpoints": 97,
  "global_contents": 30,
  "logical_endpoints": 420,
  "no_new_training": true,
  "passed": true,
  "pooled_max_error": 0.0,
  "primary_family": 5,
  "projected_H_reads_checked": 60,
  "rows": 10080,
  "secondary_family": 4,
  "source_audit_files": 8,
  "summary_max_error": 0.0,
  "verified_seal_hashes": {
    "diagnostics": "4dd83c73376ec2694000a8dcb9b812c595ae54ee89e4ef7b9aaef07b6d120462",
    "models": "2736c305834a011b2c1c235d1d331197595d36072cffa86ca5e540fcec4cc10c",
    "predictions": "fcc20037ee6831a33ca8493944f561ffe892fd0b7bd0e680ea31c9668be0ebb8",
    "scores": "8d84d64ba2721bbaa5006a451af40e418ee69d7b8360a42570c8523cfab074f2"
  },
  "verifier": "independent-seal-and-statistical-replay-v1",
  "visits": 480
}
```

## 9. 结论层级与结束边界

主要判断以Pair-Cov-Reg的五项预登记比较及C代价为准。若只超过S而没有超过Iso，只能支持本轮额外正则政策；若超过Iso但未超过PostRep，配对几何相对单侧重复几何的独立用途尚未建立；只有相对Group-Cov的相应对照支持时才讨论精确身份增量。大量选零和区间跨零不等于等效，也不证明所有配对方法无用。

本轮是同批历史数据上的完整内部验证；实际H从未读取pre，目标U训练数值未参与拟合。结果不自动推广到未见配置、跨日期、共享carrier或无索引在线分段。旧Joint-DFC、Prob-Pair、Mean-Align等结果及其原统计家族保持不变。

## 10. 产物索引

- `models/complete.json`：420逻辑模型端点及来源哈希。
- `predictions/visits.parquet`、`complete.json`：全部post-only概率、logp、logit及屏障。
- `scores/`：总体、部署×遮蔽、逐类、完整混淆、错误翻转、C代价、两项家族和bootstrap。
- `diagnostics/`：仅C的原始/归一化几何交叉值、权重范数和固定top-k谱能量。
- `verification.json`：独立覆盖、哈希、别名及统计重放收据。
