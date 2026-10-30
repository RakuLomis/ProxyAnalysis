# PTP1 配对漂移驱动类别原型传输：完整实验报告

日期：2026-10-24。状态：全部60正式角色、八臂、480逻辑端点与11,520条H-post预测完成封存及独立统计复核。

## 1. 研究问题与结果摘要

本轮直接检验：利用合法目标C的真实pre/post关联预测目标post类别位置，能否构成更好的post-only六分类规则。唯一主候选为P-Proto-Cal；不与S融合、不新增small槽、不压制跨侧变化方向。CC1生成器及历史结果保持不变。

相对 RawPre-Proto-Cal、G-Proto-Cal、P-Proto-0 的预登记99%区间完全为正；相对 S、Post-Proto-Cal 的区间完全为负。

下表F1列为百分数；CE、Brier保留原值，越低越好。

| arm              |      F1_U |      F1_C |    F1_all |         CE |        CE_U |     CE_C |    Brier |   Brier_U |   Brier_C |   worst_deployment_F1_U |
|:-----------------|----------:|----------:|----------:|-----------:|------------:|---------:|---------:|----------:|----------:|------------------------:|
| S                | 84.156323 | 87.555775 | 86.422624 |   0.422030 |    0.633359 | 0.316365 | 0.204817 |  0.309596 |  0.152428 |               74.776368 |
| L-P              | 85.894989 | 88.736053 | 87.789032 |   0.380119 |    0.557460 | 0.291448 | 0.185072 |  0.273992 |  0.140613 |               81.142204 |
| P-Proto-Cal      | 18.709323 | 76.387772 | 57.161622 |  10.793568 |   30.130881 | 1.124912 | 0.680088 |  1.673916 |  0.183174 |                7.516155 |
| P-Proto-0        |  0.757576 | 75.224743 | 50.402354 | 476.758403 | 1428.880117 | 0.697546 | 0.755716 |  1.952142 |  0.157504 |                0.000000 |
| G-Proto-Cal      | 11.912725 | 75.941433 | 54.598530 |   7.976141 |   21.859277 | 1.034573 | 0.708241 |  1.754149 |  0.185288 |                8.300866 |
| Post-Proto-Cal   | 82.002870 | 85.087981 | 84.059611 |   1.219807 |    1.689544 | 0.984939 | 0.271297 |  0.362159 |  0.225866 |               68.670529 |
| RawPre-Proto-Cal |  1.154401 | 75.032361 | 50.406375 |  61.649419 |  182.990464 | 0.978896 | 0.759018 |  1.949782 |  0.163636 |                0.000000 |
| P-Matched-LR     | 68.051824 | 81.846013 | 77.247950 |   0.635563 |    1.034205 | 0.436242 | 0.313849 |  0.533048 |  0.204249 |               64.309379 |

![总体分类与概率质量](figures/pooled-results.png)

## 2. 数据、分类对象与任务隔离

分类对象为一次访问。固定六业务、30个全局内容、四TCP部署SS/VLESS/Trojan/VMess、每内容四重复，共480次不同访问及23,566对共同有效排他TCP连接。五个内容外折×四目标部署×三个业务遮蔽形成60正式角色。同一内容在全部部署、重复、两侧和内部连接上整体划分，没有随机拆flow。

每正式角色：三源24训练内容×四重复=288源访问；目标C四业务16内容64访问；目标U训练部分两业务8内容32访问的两侧数值禁用。H为全局留出六内容24访问，只以post进入冻结分类器。每臂1,440条角色化H预测仍对应480次不同访问，不把重复角色、生成视图或连接当独立样本。

合法源内任务为每正式角色两个，共120个；每作用域两个源部署18训练内容144访问、伪目标C12内容48访问，query六内容24访问，其中U八访问。每正式角色用于共同gamma选择的U-query只有16次访问、四内容。实际目标部署不参与源内query；role_target与query_deployment分别记账。

六业务：bing.com::search_results_view；developer.mozilla.org::document_view；github.com::repository_view；wikipedia.org::article_view；youtube.com::search_results_view；youtube.com::video_playback。

## 3. 八臂、训练资源与推理结构

| 方法             | 类别中心或训练材料                        | 分类器                         | 正式端点   |
|:-----------------|:------------------------------------------|:-------------------------------|:-----------|
| S                | 历史StrongPost                            | 原三槽post风险                 | 认证引用60 |
| L-P              | 历史CC1 CC-P-V                            | 原small生成风险，非H96 P-small | 认证引用60 |
| P-Proto-Cal      | 真实C中心；U为P-V源预测中心＋自身平移     | 共享post协方差LDA              | 解析构造60 |
| P-Proto-0        | 真实C中心；U为P-V源预测中心，不平移       | 共享post协方差LDA              | 解析构造60 |
| G-Proto-Cal      | 真实C中心；U为匿名G-V源预测中心＋自身平移 | 共享post协方差LDA              | 解析构造60 |
| Post-Proto-Cal   | 真实C中心；U为源post-CORAL中心＋自身平移  | 共享post协方差LDA              | 解析构造60 |
| RawPre-Proto-Cal | 真实C中心；U为源pre中心＋自身平移         | 共享post协方差LDA              | 解析构造60 |
| P-Matched-LR     | 与P-Proto-Cal相同校准材料                 | 原风险CUDA LR，无白化          | 新拟合60   |

输入固定Z167-POS=H96＋T11＋Q60-POS。均值和总体标准差只由合法真实源post与目标C-post拟合，标准差≤1e-12取1，无新增裁剪或特征重选。没有IP、端口、SNI、URL字符串、协议身份或C/U身份分类输入。

所有八臂推理只读取167维post；原型分类器是线性判别函数，不调用生成器、不获取该测试访问的pre。RawPre/G虽然训练使用另一侧信息，推理接口仍是post-only。纯post训练控制是Post-Proto-Cal和S。

## 4. 生成、原型与内容外平移的具体步骤

1. 认证历史完整P/G核、M8源视图和C四折子核。只从权威完成索引取得来源，不现场补白名单；CMA1旧held目标C-pre云不复用为本轮held源C-pre云。
2. 每源父访问生成八个完整连接集合，按原12维必要可行域解码并分别汇聚167维后求视图均值，再对源部署、内容、重复等权聚合类别中心。禁止先平均pre或生成原子再分箱。
3. C四折子核在排除held目标内容后封存，再用同内容源pre作新query。Post控制也逐折排除held内容重新拟合尺度和CORAL；RawPre不借用P/G映射。
4. 每折预测中心封存后才读取对应真实held C-post中心，在原始167维单位计算真实减预测误差。先按每类内容等权、再四个C业务等权得到各方法独立平移，最后转换到完整作用域尺度。
5. 仅U中心施加本方法平移，C中心始终用真实C中心。强度固定1，不根据H启用或裁剪。

正式四折各held四内容，每C类一个；源内四折各held三内容、缺一个C业务，按实际存在的cell汇总，不补零也不改成三折。该安排保留K=8及donor-LOCO资格。

校准是分类坐标上的共同平移，不声称其为精确协议开销；平移后原型不强制处于物理摘要可行域，不做隐含截断。

## 5. 共同度量、选择和匹配LR配置

每部署×业务内按内容及重复等权计算归一化总体中心矩，再业务等权、业务内可见部署等权汇总Sigma_post。不把跨部署均值差并入类内噪声，不以默认n−1替换这个协方差公式。

`Sigma_gamma=(1-gamma)Sigma_post+gamma*trace(Sigma_post)/167*I`，gamma固定候选0.25/0.5/0.75/1。只由每正式角色两个合法源内Post-Proto-Cal的U-query CE选择一次，任务等权；1e-12内并列取较大gamma。同角色五个原型臂共享尺度、协方差和gamma，不给P/G单独挑度量。

LDA同时解`Sigma_gamma w_y=mu_y`，bias为`−0.5 mu_y^T w_y+log(1/6)`；使用Cholesky与线性求解，不显式求逆。H上比较全部六类分数，不能事先判断该访问属于C还是U。

P-Matched-LR每角色832行：64真实C-post＋96个U源父访问各八视图。C类每访问质量1/(6×16)，U类每父访问质量1/(6×48)，每view再除8；总质量1、各类1/6，损失不再除行数。其类均值须与P-Proto-Cal中心一致。目标为加权CE＋0.0005(1+t_r)||W||²，bias不惩罚；t由历史S认证来源冻结，不重新选择、不默认全为4。LDA/LR材料相同，但统计假设和风险不同。

共同gamma选择分布：

|    gamma |     roles |
|---------:|----------:|
| 0.250000 | 22.000000 |
| 0.500000 | 26.000000 |
| 0.750000 | 12.000000 |

## 6. 工程执行、数值门与权限屏障

P0完成注册、资产兼容、源码冻结、控制文件读回和最小启动/退出；P1固定f0/G0四部署，不按业务成绩选样，以gamma=0.5作工程原型，并对固定i0源内任务验证四点度量。先导不以局部F1或恢复误差为放行门。

P2补全120源内Post作用域和480解析候选、60共同gamma选择，再构造全部正式原型和匹配LR。全部480模型端点封存后读取H-post投影；全部11,520预测封存后才读取H标签统一评分。

依赖沿用Pytorch312，pandas/Arrow先于Torch导入，实际数值计算CUDA float64。LR保留原目标、最多1024 LBFGS＋32 Newton、max_iter=4000/max_eval=20000、原坐标最大梯度≤1e-5、目标/梯度重放<1e-10。LDA保留协方差对称门、tau>1e-12、Cholesky状态、线性方程相对残差≤1e-10、仿射分数与马氏形式一致性及概率和≤1e-12；不为难角色追加jitter或放宽门。

## 7. 完整H主比较与统计口径

每部署×遮蔽先合并五折为120预测的完整6×6混淆矩阵，再取U两类/C四类F1，最后12个cell等权。保留C→U误报对U precision的影响，不改成简化二分类。CE、Brier分别报告all/U/C。

六业务各五内容分层重采样，30个全局内容共享重数，10,000次bootstrap，seed=20261024。五项主比较每项99%双侧区间属于同一主家族。L-P与P-Matched-LR只作描述，不补造显著性。

下面增量和区间单位为百分点：

|    CI_high |     CI_low | candidate   |   delta_F1_U | negative_increment   | positive_increment   | reference        |
|-----------:|-----------:|:------------|-------------:|:---------------------|:---------------------|:-----------------|
| -60.102557 | -71.028665 | P-Proto-Cal |   -65.447000 | True                 | False                | S                |
| -58.391859 | -69.457637 | P-Proto-Cal |   -63.293547 | True                 | False                | Post-Proto-Cal   |
|  21.363334 |  12.963684 | P-Proto-Cal |    17.554922 | False                | True                 | RawPre-Proto-Cal |
|  13.133410 |   0.688834 | P-Proto-Cal |     6.796598 | False                | True                 | G-Proto-Cal      |
|  21.723602 |  13.343495 | P-Proto-Cal |    17.951748 | False                | True                 | P-Proto-0        |

![五项主比较](figures/registered-intervals.png)

## 8. 部署、业务、C/U竞争与错误翻转

### 8.1 部署分项（遮蔽等权；数值为比例）

| target      | arm              |   F1_all |   accuracy |         CE |    Brier |    errors |      max_CE |   wrong_confidence |     F1_U |   accuracy_U |        CE_U |   Brier_U |   errors_U |    max_CE_U |   wrong_confidence_U |     F1_C |   accuracy_C |     CE_C |   Brier_C |   errors_C |   max_CE_C |   wrong_confidence_C |
|:------------|:-----------------|---------:|-----------:|-----------:|---------:|----------:|------------:|-------------------:|---------:|-------------:|------------:|----------:|-----------:|------------:|---------------------:|---------:|-------------:|---------:|----------:|-----------:|-----------:|---------------------:|
| shadowsocks | S                | 0.804035 |   0.808333 |   0.556140 | 0.286555 | 23.000000 |    6.496761 |           0.730216 | 0.747764 |     0.666667 |    0.945754 |  0.492166 |  13.333333 |    6.343563 |             0.734248 | 0.832171 |     0.879167 | 0.361332 |  0.183749 |   9.666667 |   5.332232 |             0.726576 |
| shadowsocks | L-P              | 0.840960 |   0.841667 |   0.451350 | 0.239574 | 19.000000 |    5.634035 |           0.729233 | 0.811422 |     0.750000 |    0.721107 |  0.384127 |  10.000000 |    5.488439 |             0.723708 | 0.855728 |     0.887500 | 0.316471 |  0.167297 |   9.000000 |   4.465848 |             0.729041 |
| shadowsocks | P-Proto-Cal      | 0.608891 |   0.638889 |   7.432189 | 0.671768 | 43.333333 |  102.954981 |           0.950546 | 0.373918 |     0.283333 |   18.496470 |  1.376910 |  28.666667 |  102.954981 |             0.971335 | 0.726377 |     0.816667 | 1.900049 |  0.319197 |  14.666667 |  28.922370 |             0.918891 |
| shadowsocks | P-Proto-0        | 0.483865 |   0.575000 |  50.484881 | 0.814071 | 51.000000 |  237.046922 |           0.967652 | 0.030303 |     0.016667 |  148.497893 |  1.938476 |  39.333333 |  237.046922 |             0.984417 | 0.710647 |     0.854167 | 1.478375 |  0.251868 |  11.666667 |  28.922290 |             0.913852 |
| shadowsocks | G-Proto-Cal      | 0.504168 |   0.575000 |  12.056948 | 0.809194 | 51.000000 |   95.697677 |           0.959956 | 0.083009 |     0.050000 |   31.192006 |  1.868594 |  38.000000 |   87.080846 |             0.978262 | 0.714747 |     0.837500 | 2.489419 |  0.279494 |  13.000000 |  79.771462 |             0.903164 |
| shadowsocks | Post-Proto-Cal   | 0.742450 |   0.750000 |   2.481578 | 0.445195 | 30.000000 |   41.121836 |           0.910104 | 0.686705 |     0.633333 |    3.610730 |  0.692553 |  14.666667 |   22.643240 |             0.950357 | 0.770323 |     0.808333 | 1.917003 |  0.321516 |  15.333333 |  41.121836 |             0.856073 |
| shadowsocks | RawPre-Proto-Cal | 0.481988 |   0.575000 |  71.653109 | 0.816419 | 51.000000 |  476.261635 |           0.969920 | 0.030303 |     0.016667 |  210.950373 |  1.945704 |  39.333333 |  476.261635 |             0.986839 | 0.707831 |     0.854167 | 2.004476 |  0.251776 |  11.666667 |  68.775449 |             0.915852 |
| shadowsocks | P-Matched-LR     | 0.773077 |   0.775000 |   0.621235 | 0.309499 | 27.000000 |   10.669299 |           0.718336 | 0.716139 |     0.641667 |    0.950583 |  0.479337 |  14.333333 |    8.333651 |             0.689510 | 0.801546 |     0.841667 | 0.456560 |  0.224580 |  12.666667 |   6.446629 |             0.730608 |
| vless       | S                | 0.850145 |   0.850000 |   0.528120 | 0.237098 | 18.000000 |    8.300938 |           0.751412 | 0.835817 |     0.791667 |    0.732264 |  0.325207 |   8.333333 |    7.058065 |             0.757788 | 0.857309 |     0.879167 | 0.426048 |  0.193044 |   9.666667 |   7.178451 |             0.726349 |
| vless       | L-P              | 0.858171 |   0.858333 |   0.485166 | 0.219678 | 17.000000 |    7.803731 |           0.737723 | 0.839153 |     0.791667 |    0.674444 |  0.310916 |   8.333333 |    6.613631 |             0.739791 | 0.867680 |     0.891667 | 0.390527 |  0.174059 |   8.666667 |   6.830828 |             0.730550 |
| vless       | P-Proto-Cal      | 0.555552 |   0.630556 |   9.693381 | 0.709749 | 44.333333 |   90.019533 |           0.957217 | 0.157350 |     0.100000 |   27.476824 |  1.751077 |  36.000000 |   90.019533 |             0.968093 | 0.754653 |     0.895833 | 0.801660 |  0.189085 |   8.333333 |  19.468484 |             0.896919 |
| vless       | P-Proto-0        | 0.497528 |   0.605556 | 581.577914 | 0.767729 | 47.333333 | 2249.254707 |           0.968339 | 0.000000 |     0.000000 | 1743.280921 |  1.962378 |  40.000000 | 2249.254707 |             0.973786 | 0.746292 |     0.908333 | 0.726411 |  0.170404 |   7.333333 |  19.468484 |             0.916036 |
| vless       | G-Proto-Cal      | 0.530587 |   0.611111 |   9.040916 | 0.730653 | 46.666667 |   86.530549 |           0.941033 | 0.093136 |     0.058333 |   25.373327 |  1.782995 |  37.666667 |   86.530549 |             0.946408 | 0.749312 |     0.887500 | 0.874710 |  0.204482 |   9.000000 |  19.468484 |             0.911232 |
| vless       | Post-Proto-Cal   | 0.849520 |   0.850000 |   1.310819 | 0.273117 | 18.000000 |   27.760511 |           0.924360 | 0.846089 |     0.825000 |    1.787134 |  0.324199 |   7.000000 |   24.758757 |             0.926333 | 0.851235 |     0.862500 | 1.072661 |  0.247577 |  11.000000 |  22.022602 |             0.906753 |
| vless       | RawPre-Proto-Cal | 0.495961 |   0.602778 |  58.466309 | 0.773032 | 47.666667 |  382.025723 |           0.968487 | 0.000000 |     0.000000 |  173.799376 |  1.962378 |  40.000000 |  382.025723 |             0.973786 | 0.743941 |     0.904167 | 0.799776 |  0.178358 |   7.666667 |  19.468484 |             0.926438 |
| vless       | P-Matched-LR     | 0.751797 |   0.761111 |   0.740516 | 0.365562 | 28.666667 |    7.927748 |           0.754832 | 0.643094 |     0.566667 |    1.184350 |  0.612769 |  17.333333 |    5.927202 |             0.739318 | 0.806149 |     0.858333 | 0.518599 |  0.241958 |  11.333333 |   6.801830 |             0.784526 |
| trojan      | S                | 0.919048 |   0.919444 |   0.239495 | 0.120683 |  9.666667 |    4.856830 |           0.685551 | 0.926873 |     0.908333 |    0.314413 |  0.151016 |   3.666667 |    4.699523 |             0.739479 | 0.915135 |     0.925000 | 0.202036 |  0.105516 |   6.000000 |   3.471794 |             0.650414 |
| trojan      | L-P              | 0.916314 |   0.916667 |   0.249695 | 0.117394 | 10.000000 |    5.520889 |           0.644917 | 0.919165 |     0.908333 |    0.330483 |  0.143705 |   3.666667 |    5.203495 |             0.696769 | 0.914889 |     0.920833 | 0.209302 |  0.104239 |   6.333333 |   4.012615 |             0.614604 |
| trojan      | P-Proto-Cal      | 0.594936 |   0.680556 |  11.097479 | 0.611351 | 38.333333 |  107.995265 |           0.949629 | 0.141944 |     0.116667 |   32.902539 |  1.694624 |  35.333333 |  107.995265 |             0.956879 | 0.821432 |     0.962500 | 0.194949 |  0.069715 |   3.000000 |   9.067951 |             0.938289 |
| trojan      | P-Proto-0        | 0.533416 |   0.641667 | 648.805065 | 0.692673 | 43.000000 | 2595.908198 |           0.953973 | 0.000000 |     0.000000 | 1946.025302 |  1.938590 |  40.000000 | 2595.908198 |             0.958481 | 0.800124 |     0.962500 | 0.194947 |  0.069715 |   3.000000 |   9.067951 |             0.938289 |
| trojan      | G-Proto-Cal      | 0.581076 |   0.663889 |   6.154046 | 0.625945 | 40.333333 |   63.257829 |           0.929491 | 0.117638 |     0.066667 |   18.071370 |  1.738506 |  37.333333 |   63.257829 |             0.932608 | 0.812795 |     0.962500 | 0.195383 |  0.069665 |   3.000000 |   9.070905 |             0.935347 |
| trojan      | Post-Proto-Cal   | 0.908892 |   0.908333 |   0.411032 | 0.154928 | 11.000000 |   11.242006 |           0.856151 | 0.894576 |     0.883333 |    0.599048 |  0.194909 |   4.666667 |   10.878570 |             0.889310 | 0.916050 |     0.920833 | 0.317024 |  0.134937 |   6.333333 |   9.089600 |             0.847340 |
| trojan      | RawPre-Proto-Cal | 0.533827 |   0.641667 |  60.360240 | 0.692674 | 43.000000 |  411.538804 |           0.953973 | 0.000000 |     0.000000 |  180.690816 |  1.938590 |  40.000000 |  411.538804 |             0.958481 | 0.800741 |     0.962500 | 0.194952 |  0.069716 |   3.000000 |   9.067951 |             0.938289 |
| trojan      | P-Matched-LR     | 0.805733 |   0.813889 |   0.576504 | 0.260798 | 22.333333 |   10.558865 |           0.694503 | 0.710317 |     0.641667 |    1.040252 |  0.480513 |  14.333333 |    9.471719 |             0.692819 | 0.853440 |     0.900000 | 0.344630 |  0.150941 |   8.000000 |   7.971308 |             0.692319 |
| vmess       | S                | 0.883677 |   0.886111 |   0.364364 | 0.174934 | 13.666667 |    6.865208 |           0.726168 | 0.855799 |     0.808333 |    0.541005 |  0.269994 |   7.666667 |    4.914068 |             0.616883 | 0.897616 |     0.925000 | 0.276044 |  0.127404 |   6.000000 |   6.182882 |             0.756239 |
| vmess       | L-P              | 0.896116 |   0.897222 |   0.334264 | 0.163644 | 12.333333 |    6.830428 |           0.684738 | 0.866059 |     0.825000 |    0.503806 |  0.257221 |   7.000000 |    4.366401 |             0.692271 | 0.911145 |     0.933333 | 0.249493 |  0.116856 |   5.333333 |   5.315532 |             0.632718 |
| vmess       | P-Proto-Cal      | 0.527086 |   0.616667 |  14.951222 | 0.727485 | 46.000000 |  132.202359 |           0.960817 | 0.075162 |     0.041667 |   41.647689 |  1.873053 |  38.333333 |  116.469696 |             0.977421 | 0.753048 |     0.904167 | 1.602989 |  0.154701 |   7.666667 |  61.656384 |             0.837328 |
| vmess       | P-Proto-0        | 0.501285 |   0.608333 | 626.165751 | 0.748393 | 47.000000 | 2794.800776 |           0.962672 | 0.000000 |     0.000000 | 1877.716353 |  1.969123 |  40.000000 | 2794.800776 |             0.980321 | 0.751927 |     0.912500 | 0.390450 |  0.138028 |   7.000000 |  12.101198 |             0.832774 |
| vmess       | G-Proto-Cal      | 0.568111 |   0.627778 |   4.652655 | 0.667174 | 44.666667 |   43.706921 |           0.916620 | 0.182726 |     0.125000 |   12.800402 |  1.626500 |  35.000000 |   43.706921 |             0.942022 | 0.760804 |     0.879167 | 0.578782 |  0.187511 |   9.666667 |  15.666727 |             0.813615 |
| vmess       | Post-Proto-Cal   | 0.861523 |   0.861111 |   0.675800 | 0.211947 | 16.666667 |   19.277478 |           0.832875 | 0.852745 |     0.833333 |    0.761263 |  0.236974 |   6.666667 |   14.993402 |             0.802781 | 0.865912 |     0.875000 | 0.633068 |  0.199434 |  10.000000 |  16.248074 |             0.839388 |
| vmess       | RawPre-Proto-Cal | 0.504479 |   0.605556 |  56.118017 | 0.753948 | 47.333333 |  397.646860 |           0.962924 | 0.015873 |     0.008333 |  166.521293 |  1.952456 |  39.666667 |  397.646860 |             0.980108 | 0.748781 |     0.904167 | 0.916379 |  0.154695 |   7.666667 |  48.606731 |             0.857208 |
| vmess       | P-Matched-LR     | 0.759311 |   0.766667 |   0.603996 | 0.319536 | 28.000000 |    5.620851 |           0.694808 | 0.652523 |     0.583333 |    0.961633 |  0.559570 |  16.666667 |    4.492506 |             0.717132 | 0.812705 |     0.858333 | 0.425178 |  0.199518 |  11.333333 |   5.547236 |             0.662723 |

![部署分项](figures/deployment-results.png)

### 8.2 逐业务U-F1（只含该类被遮蔽为U的组合；比例）

| arm              | label_id                             |       F1 |
|:-----------------|:-------------------------------------|---------:|
| S                | github.com::repository_view          | 0.927705 |
| S                | youtube.com::search_results_view     | 0.894354 |
| L-P              | github.com::repository_view          | 0.919841 |
| L-P              | youtube.com::search_results_view     | 0.885311 |
| P-Proto-Cal      | github.com::repository_view          | 0.381653 |
| P-Proto-Cal      | youtube.com::search_results_view     | 0.158103 |
| P-Proto-0        | github.com::repository_view          | 0.000000 |
| P-Proto-0        | youtube.com::search_results_view     | 0.045455 |
| G-Proto-Cal      | github.com::repository_view          | 0.023810 |
| G-Proto-Cal      | youtube.com::search_results_view     | 0.155925 |
| Post-Proto-Cal   | github.com::repository_view          | 0.901297 |
| Post-Proto-Cal   | youtube.com::search_results_view     | 0.893776 |
| RawPre-Proto-Cal | github.com::repository_view          | 0.000000 |
| RawPre-Proto-Cal | youtube.com::search_results_view     | 0.023810 |
| P-Matched-LR     | github.com::repository_view          | 0.927061 |
| P-Matched-LR     | youtube.com::search_results_view     | 0.633010 |
| S                | bing.com::search_results_view        | 0.853689 |
| S                | wikipedia.org::article_view          | 0.821155 |
| L-P              | bing.com::search_results_view        | 0.866847 |
| L-P              | wikipedia.org::article_view          | 0.847977 |
| P-Proto-Cal      | bing.com::search_results_view        | 0.062500 |
| P-Proto-Cal      | wikipedia.org::article_view          | 0.254611 |
| P-Proto-0        | bing.com::search_results_view        | 0.000000 |
| P-Proto-0        | wikipedia.org::article_view          | 0.000000 |
| G-Proto-Cal      | bing.com::search_results_view        | 0.109943 |
| G-Proto-Cal      | wikipedia.org::article_view          | 0.166129 |
| Post-Proto-Cal   | bing.com::search_results_view        | 0.856117 |
| Post-Proto-Cal   | wikipedia.org::article_view          | 0.697544 |
| RawPre-Proto-Cal | bing.com::search_results_view        | 0.045455 |
| RawPre-Proto-Cal | wikipedia.org::article_view          | 0.000000 |
| P-Matched-LR     | bing.com::search_results_view        | 0.680925 |
| P-Matched-LR     | wikipedia.org::article_view          | 0.483418 |
| S                | developer.mozilla.org::document_view | 0.722271 |
| S                | youtube.com::video_playback          | 0.830205 |
| L-P              | developer.mozilla.org::document_view | 0.761625 |
| L-P              | youtube.com::video_playback          | 0.872099 |
| P-Proto-Cal      | developer.mozilla.org::document_view | 0.107143 |
| P-Proto-Cal      | youtube.com::video_playback          | 0.158550 |
| P-Proto-0        | developer.mozilla.org::document_view | 0.000000 |
| P-Proto-0        | youtube.com::video_playback          | 0.000000 |
| G-Proto-Cal      | developer.mozilla.org::document_view | 0.131764 |
| G-Proto-Cal      | youtube.com::video_playback          | 0.127194 |
| Post-Proto-Cal   | developer.mozilla.org::document_view | 0.726959 |
| Post-Proto-Cal   | youtube.com::video_playback          | 0.844480 |
| RawPre-Proto-Cal | developer.mozilla.org::document_view | 0.000000 |
| RawPre-Proto-Cal | youtube.com::video_playback          | 0.000000 |
| P-Matched-LR     | developer.mozilla.org::document_view | 0.662989 |
| P-Matched-LR     | youtube.com::video_playback          | 0.695707 |

完整逐业务表在`classes.parquet`明确标注scope=C/U；不能将跨三个遮蔽平均、混合C/U的逐类数值称为纯U表现。

### 8.3 修复错误与新增错误

角色化预测可能在多个遮蔽及比较中复用，以下计数不是新增独立采集。

| candidate   | reference        | is_U   |   repaired |   added_error |   changed |   rows |
|:------------|:-----------------|:-------|-----------:|--------------:|----------:|-------:|
| P-Proto-Cal | G-Proto-Cal      | False  |         14 |            11 |        32 |    960 |
| P-Proto-Cal | G-Proto-Cal      | True   |         56 |            27 |       104 |    480 |
| P-Proto-Cal | L-P              | False  |         46 |            59 |       114 |    960 |
| P-Proto-Cal | L-P              | True   |          3 |           331 |       344 |    480 |
| P-Proto-Cal | P-Matched-LR     | False  |         62 |            33 |       108 |    960 |
| P-Proto-Cal | P-Matched-LR     | True   |          4 |           231 |       250 |    480 |
| P-Proto-Cal | P-Proto-0        | False  |          0 |            14 |        16 |    960 |
| P-Proto-Cal | P-Proto-0        | True   |         63 |             0 |        73 |    480 |
| P-Proto-Cal | Post-Proto-Cal   | False  |         38 |            11 |        55 |    960 |
| P-Proto-Cal | Post-Proto-Cal   | True   |          7 |           323 |       338 |    480 |
| P-Proto-Cal | RawPre-Proto-Cal | False  |          4 |            15 |        20 |    960 |
| P-Proto-Cal | RawPre-Proto-Cal | True   |         63 |             1 |        76 |    480 |
| P-Proto-Cal | S                | False  |         46 |            53 |       111 |    960 |
| P-Proto-Cal | S                | True   |          7 |           323 |       343 |    480 |

### 8.4 C/U竞争边界（角色化错误计数）

| arm              |   C_to_U |   U_to_C |   C_to_C_error |   U_to_U_error |
|:-----------------|---------:|---------:|---------------:|---------------:|
| S                |       34 |       97 |             60 |              2 |
| L-P              |       35 |       84 |             53 |              3 |
| P-Proto-Cal      |       16 |      404 |             85 |             11 |
| P-Proto-0        |        2 |      477 |             85 |              1 |
| G-Proto-Cal      |       24 |      419 |             80 |             25 |
| Post-Proto-Cal   |       49 |       91 |             79 |              8 |
| RawPre-Proto-Cal |        4 |      476 |             86 |              1 |
| P-Matched-LR     |       57 |      183 |             73 |              5 |

### 8.5 C实践代价

相对S总体C-F1代价不超过1pp，每部署三个遮蔽等权后不超过2pp。该筛查不表示每个cell都安全，也不是统计非劣检验；不据此回选另一个H方法。下表代价为比例。

| arm              |   overall_C_F1_cost | passed   |   shadowsocks |     vless |    trojan |     vmess |
|:-----------------|--------------------:|:---------|--------------:|----------:|----------:|----------:|
| S                |            0.000000 | True     |      0.000000 |  0.000000 |  0.000000 |  0.000000 |
| L-P              |           -0.011803 | True     |     -0.023557 | -0.010371 |  0.000246 | -0.013529 |
| P-Proto-Cal      |            0.111680 | False    |      0.105794 |  0.102655 |  0.093703 |  0.144568 |
| P-Proto-0        |            0.123310 | False    |      0.121524 |  0.111017 |  0.115011 |  0.145689 |
| G-Proto-Cal      |            0.116143 | False    |      0.117424 |  0.107997 |  0.102340 |  0.136812 |
| Post-Proto-Cal   |            0.024678 | False    |      0.061848 |  0.006074 | -0.000915 |  0.031704 |
| RawPre-Proto-Cal |            0.125234 | False    |      0.124340 |  0.113367 |  0.114394 |  0.148835 |
| P-Matched-LR     |            0.057098 | False    |      0.030625 |  0.051160 |  0.061695 |  0.084911 |

## 9. 原型与校准诊断索引

完整C预测中心、内容外误差、P/G/Post/Raw独立平移、各块欧氏/共同马氏距离及类间margin按封存诊断产物保留。若包含H-post类均值误差，只能在预测与评分封存后作离线诊断，不读取H-pre，不回写训练/原型/平移或gamma。少量H内容均值不是精确目标分布。

无本范围记录。

## 10. 活动预算、拟合成本与独立核验

批准先导上限1小时、完整轮累计活动上限8小时、保守预计门6.4小时，包含认证、失败、先导和收尾。新增源OOF主规模为184,320访问视图行；300个LDA不是全轮成本，不能只按60个小LR估时。并发时每模型耗时相加不等于墙钟时间，缓存复用也不等于新增独立数据。

已完成阶段的活动台账（报告自身最终成本由上层完成收据追加）：

| stage                                   | status   |    seconds |              unix |
|:----------------------------------------|:---------|-----------:|------------------:|
| P0_registration                         | complete |   4.282081 | 1792809665.740254 |
| P0_synthetic_permissions                | complete |   0.546510 | 1792809666.554688 |
| P1_engineering_budget                   | stopped  |   1.735530 | 1792809733.277680 |
| P1_engineering_budget                   | complete |  59.689709 | 1792809822.564067 |
| P2_source_candidate_models              | complete |  94.854791 | 1792809990.006222 |
| P2_source_selection                     | complete |   7.383755 | 1792809997.412637 |
| P3_all_model_endpoints                  | complete | 674.190376 | 1792810671.754539 |
| P3_post_only_prediction                 | complete |   8.897302 | 1792810680.698173 |
| P3_frozen_prediction_scoring            | complete |   2.772455 | 1792810683.486572 |
| P4_independent_statistical_verification | complete |  24.354741 | 1792810707.895412 |

匹配LR已保存优化器元数据：

| path                                                                                                    | role_id                      |   seconds |   lbfgs_updates |   newton_updates |   max_gradient |
|:--------------------------------------------------------------------------------------------------------|:-----------------------------|----------:|----------------:|-----------------:|---------------:|
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/shadowsocks/G0/outer/P-Matched-LR.json | main/f0/shadowsocks/G0/outer |  9.496664 |              77 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/shadowsocks/G1/outer/P-Matched-LR.json | main/f0/shadowsocks/G1/outer |  3.347205 |              70 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/shadowsocks/G2/outer/P-Matched-LR.json | main/f0/shadowsocks/G2/outer |  0.961538 |              76 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/trojan/G0/outer/P-Matched-LR.json      | main/f0/trojan/G0/outer      |  0.900156 |              72 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/trojan/G1/outer/P-Matched-LR.json      | main/f0/trojan/G1/outer      |  1.054420 |              76 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/trojan/G2/outer/P-Matched-LR.json      | main/f0/trojan/G2/outer      |  0.920269 |              67 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/vless/G0/outer/P-Matched-LR.json       | main/f0/vless/G0/outer       |  0.987917 |              76 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/vless/G1/outer/P-Matched-LR.json       | main/f0/vless/G1/outer       |  1.355747 |              90 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/vless/G2/outer/P-Matched-LR.json       | main/f0/vless/G2/outer       |  0.760583 |              61 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/vmess/G0/outer/P-Matched-LR.json       | main/f0/vmess/G0/outer       |  0.837514 |              67 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/vmess/G1/outer/P-Matched-LR.json       | main/f0/vmess/G1/outer       |  0.763056 |              61 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f0/vmess/G2/outer/P-Matched-LR.json       | main/f0/vmess/G2/outer       |  0.901214 |              65 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/shadowsocks/G0/outer/P-Matched-LR.json | main/f1/shadowsocks/G0/outer |  0.882660 |              69 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/shadowsocks/G1/outer/P-Matched-LR.json | main/f1/shadowsocks/G1/outer |  1.178631 |              84 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/shadowsocks/G2/outer/P-Matched-LR.json | main/f1/shadowsocks/G2/outer |  0.878435 |              77 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/trojan/G0/outer/P-Matched-LR.json      | main/f1/trojan/G0/outer      |  0.777327 |              63 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/trojan/G1/outer/P-Matched-LR.json      | main/f1/trojan/G1/outer      |  1.303698 |              83 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/trojan/G2/outer/P-Matched-LR.json      | main/f1/trojan/G2/outer      |  0.703937 |              59 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/vless/G0/outer/P-Matched-LR.json       | main/f1/vless/G0/outer       |  0.756809 |              75 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/vless/G1/outer/P-Matched-LR.json       | main/f1/vless/G1/outer       |  1.350509 |              87 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/vless/G2/outer/P-Matched-LR.json       | main/f1/vless/G2/outer       |  1.401554 |              88 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/vmess/G0/outer/P-Matched-LR.json       | main/f1/vmess/G0/outer       |  0.837184 |              66 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/vmess/G1/outer/P-Matched-LR.json       | main/f1/vmess/G1/outer       |  1.073657 |              73 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f1/vmess/G2/outer/P-Matched-LR.json       | main/f1/vmess/G2/outer       |  1.038960 |              72 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/shadowsocks/G0/outer/P-Matched-LR.json | main/f2/shadowsocks/G0/outer |  1.131596 |              79 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/shadowsocks/G1/outer/P-Matched-LR.json | main/f2/shadowsocks/G1/outer |  1.021858 |              75 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/shadowsocks/G2/outer/P-Matched-LR.json | main/f2/shadowsocks/G2/outer |  1.375717 |              89 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/trojan/G0/outer/P-Matched-LR.json      | main/f2/trojan/G0/outer      |  0.665274 |              57 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/trojan/G1/outer/P-Matched-LR.json      | main/f2/trojan/G1/outer      |  1.294175 |              86 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/trojan/G2/outer/P-Matched-LR.json      | main/f2/trojan/G2/outer      |  0.741416 |              61 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/vless/G0/outer/P-Matched-LR.json       | main/f2/vless/G0/outer       |  1.040551 |              73 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/vless/G1/outer/P-Matched-LR.json       | main/f2/vless/G1/outer       |  1.138370 |              80 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/vless/G2/outer/P-Matched-LR.json       | main/f2/vless/G2/outer       |  0.809021 |              65 |                0 |       0.000003 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/vmess/G0/outer/P-Matched-LR.json       | main/f2/vmess/G0/outer       |  0.765996 |              63 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/vmess/G1/outer/P-Matched-LR.json       | main/f2/vmess/G1/outer       |  0.942764 |              72 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f2/vmess/G2/outer/P-Matched-LR.json       | main/f2/vmess/G2/outer       |  0.964632 |              73 |                0 |       0.000007 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/shadowsocks/G0/outer/P-Matched-LR.json | main/f3/shadowsocks/G0/outer |  0.907348 |              70 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/shadowsocks/G1/outer/P-Matched-LR.json | main/f3/shadowsocks/G1/outer |  0.997182 |              74 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/shadowsocks/G2/outer/P-Matched-LR.json | main/f3/shadowsocks/G2/outer |  1.284839 |              86 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/trojan/G0/outer/P-Matched-LR.json      | main/f3/trojan/G0/outer      |  1.079350 |              74 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/trojan/G1/outer/P-Matched-LR.json      | main/f3/trojan/G1/outer      |  1.301338 |              86 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/trojan/G2/outer/P-Matched-LR.json      | main/f3/trojan/G2/outer      |  0.784950 |              60 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/vless/G0/outer/P-Matched-LR.json       | main/f3/vless/G0/outer       |  0.848931 |              67 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/vless/G1/outer/P-Matched-LR.json       | main/f3/vless/G1/outer       |  1.395522 |              91 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/vless/G2/outer/P-Matched-LR.json       | main/f3/vless/G2/outer       |  1.368856 |              86 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/vmess/G0/outer/P-Matched-LR.json       | main/f3/vmess/G0/outer       |  1.044505 |              75 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/vmess/G1/outer/P-Matched-LR.json       | main/f3/vmess/G1/outer       |  0.976694 |              72 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f3/vmess/G2/outer/P-Matched-LR.json       | main/f3/vmess/G2/outer       |  1.072412 |              75 |                0 |       0.000007 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/shadowsocks/G0/outer/P-Matched-LR.json | main/f4/shadowsocks/G0/outer |  0.801558 |              64 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/shadowsocks/G1/outer/P-Matched-LR.json | main/f4/shadowsocks/G1/outer |  1.562765 |              95 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/shadowsocks/G2/outer/P-Matched-LR.json | main/f4/shadowsocks/G2/outer |  1.179222 |              82 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/trojan/G0/outer/P-Matched-LR.json      | main/f4/trojan/G0/outer      |  0.935218 |              68 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/trojan/G1/outer/P-Matched-LR.json      | main/f4/trojan/G1/outer      |  1.207962 |              83 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/trojan/G2/outer/P-Matched-LR.json      | main/f4/trojan/G2/outer      |  0.666676 |              57 |                0 |       0.000009 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/vless/G0/outer/P-Matched-LR.json       | main/f4/vless/G0/outer       |  0.776267 |              61 |                0 |       0.000008 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/vless/G1/outer/P-Matched-LR.json       | main/f4/vless/G1/outer       |  1.189198 |              81 |                0 |       0.000007 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/vless/G2/outer/P-Matched-LR.json       | main/f4/vless/G2/outer       |  1.115428 |              80 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/vmess/G0/outer/P-Matched-LR.json       | main/f4/vmess/G0/outer       |  0.898393 |              68 |                0 |       0.000006 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/vmess/G1/outer/P-Matched-LR.json       | main/f4/vmess/G1/outer       |  1.015591 |              74 |                0 |       0.000010 |
| outputs/paired-prototype-transfer-20261024/run-01/models/main/f4/vmess/G2/outer/P-Matched-LR.json       | main/f4/vmess/G2/outer       |  0.856351 |              67 |                0 |       0.000008 |

独立核验收据：

```json
{
  "bootstrap_draws": 10000,
  "bootstrap_max_error": 5.551115123125783e-16,
  "bootstrap_seed": 20261024,
  "deployment_max_error": 0.0,
  "global_contents": 30,
  "historical_references": 120,
  "interval_max_error": 2.220446049250313e-16,
  "logical_endpoints": 480,
  "logp_replay_error": 1.4210854715202004e-14,
  "new_affine_endpoints": 360,
  "no_H_pre": true,
  "no_new_training": true,
  "no_target_U_training": true,
  "original_model_replay": {
    "H_reads": 0,
    "LDA_models": 300,
    "LR_models": 60,
    "files": {
      "outputs/paired-prototype-transfer-20261024/run-01/verification/LDA-original-score-replay.parquet": "ca86cf8187d53ce838b0b46060b018685415fb1a22a5ecb549c02ef1d2bb5e82",
      "outputs/paired-prototype-transfer-20261024/run-01/verification/LR-original-objective-replay.parquet": "96d5d18f9408d44a24282abcc2ad3076c7db07eb6f4002e90156be6cb6917a44"
    },
    "maximum_LDA_equation_relative_residual": 6.0614822263918224e-15,
    "maximum_LDA_score_error": 8.185452315956354e-12,
    "maximum_matched_material_class_mean_error": 1.3046450164617563e-14,
    "maximum_original_LR_gradient": 9.979550925005659e-06,
    "maximum_original_LR_gradient_replay_error": 4.163336342344337e-17,
    "maximum_original_LR_objective_replay_error": 5.551115123125783e-17,
    "no_generation": true,
    "no_new_training": true,
    "passed": true,
    "target_U_training_reads": 0
  },
  "passed": true,
  "pooled_max_error": 0.0,
  "primary_family": 5,
  "probability_replay_error": 4.440892098500626e-16,
  "probability_sum_error": 4.440892098500626e-16,
  "projected_H_reads_checked": 60,
  "rows": 11520,
  "source_audit_files": 9,
  "summary_max_error": 0.0,
  "verified_seal_hashes": {
    "models": "850fd8997a529ccb8b1313dc7249f8532ebcda71d48084ff813d3d058037d72c",
    "predictions": "d355ca7f67ce7f2dda37b6369f04a3917b47c181b7f4615fb74b1581b89e3a5d",
    "scores": "a583d1f6c3d18ef88ed2a7acaabd8871a61afda7071e6caa6978265d65d98d1d"
  },
  "verifier": "PTP1-independent-NumPy-statistical-replay-v1",
  "visits": 480
}
```

## 11. 结论层级与结束范围

相对 RawPre-Proto-Cal、G-Proto-Cal、P-Proto-0 的预登记99%区间完全为正；相对 S、Post-Proto-Cal 的区间完全为负。

P相对S及Post控制的比较回答整体效力，相对G回答精确对应管线增量，相对未校准P回答共同平移用途。相同材料LR检验读出方式，但不属于新确认性家族。中心误差降低不代替分类增益，区间跨零不表示等效；U改善也须与C代价、概率质量同时报告。

这是同批历史数据上的完整内部评价，H已被前序研究使用；固定模型bootstrap不是外部验证。本轮不自动推广至Hy2/共享carrier、未见配置、异批次、真实DIRECT或无索引在线访问分段。不根据结果继续扩大gamma、改变平移、重选业务或覆盖旧结果。

## 12. 产物索引

- `models/complete.json`：480逻辑端点，300新LDA、60新LR及120历史引用。
- `selection/`：120合法源内作用域、480个gamma候选、60共同选择。
- `predictions/`：11,520完整概率/logp/logit、历史概率重放和读取屏障。
- `scores/`：总体、部署×遮蔽、逐类scope、完整混淆、跨C/U错误、内容错误、五项主区间及共享bootstrap。
- `diagnostics/`：原型、独立平移和来源诊断；不是新训练材料。
- `verification.json`：独立NumPy概率、混淆、误差翻转和固定bootstrap复算。
