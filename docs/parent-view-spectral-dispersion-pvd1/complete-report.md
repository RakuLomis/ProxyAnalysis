# PVD1完整诊断报告：父访问之间与同父M8内部的谱散布


状态：完整120个源内作用域已完成冻结诊断。本报告只读取PVD1自行封存的派生表，不重新生成、训练或评价query／H。


## 1. 研究问题与主要发现


- **SRC-RG0**：总谱trace 0.891001，父间 0.129396，父内 0.761605；宏平均父内占比 85.27%，按总trace加权占比 85.48%。在此固定经验分布的汇总中，较大部分来自同父八视图内部。

- **SRC-RP0**：总谱trace 0.763310，父间 0.185231，父内 0.578079；宏平均父内占比 73.52%，按总trace加权占比 75.73%。在此固定经验分布的汇总中，较大部分来自同父八视图内部。


上述结果描述现有M8，不把任何组成称为无用噪声，也不预先主张压缩方差会提高业务识别。完整分项而非局部RMSE决定本轮诊断内容。


## 2. 实验设计与固定配置


| item | value |
| --- | --- |
| 源内任务／父角色 | 120／60 |
| 材料 | SRC-RP0、SRC-RG0最终训练材料 |
| 频率seed | 2026102701、2026102702、2026102703 |
| 每单元 | 同任务、同材料、同seed、同U业务 |
| 每业务支持 | 3内容×2源部署×4重复＝24父；每父8视图 |
| 主单元／父明细／谱分数单元 | 1440／34560／2880 |
| 既有M8行暴露／view-seed计算行 | 92160／276480；均非新增观测 |
| 算法与数值 | 冻结167维原坐标、cos32/sin32、64维phi、CUDA float64 |
| 新训练／新生成／新业务评价 | 全部为0 |


每生成U行沿用1/1152质量，一个业务质量1/6；业务内归一后父质量1/24、视图条件质量1/8。C48不混入M8。使用分类器实际消费的最终共同平移材料；原x平移不改变父内x差，但会改变非线性谱空间，故没有用平移前缓存替代。


## 3. 具体执行步骤与验收


1. 从已完成STV1生产者建立输入清单，核验任务、缓存成员、SHA和训练fingerprint。
2. 合成验收加权总体协方差、父／视图重排、复制质量、M=1、嵌套分解、线性投影及CPU/CUDA一致性。
3. 原固定12任务先导完成工程与计时验收，不按父内／父间谁更大或P/G优劣放行。
4. 核验兼容后复用先导、补足其余108任务；每任务逐视图冻结Phi前向，封存父明细与完整矩阵。
5. 与既有training-feature-moments及training-score-moments重放，全部任务封存后统一描述汇总。
6. 导出本报告与Python静态图，不打开source-query、实际H或目标U训练数值。


协方差全部采用原质量归一后的总体定义，未使用n−1修正。每个单元核验 `C_T=C_B+C_W`；单位Phi同时核验 `tr(C_T)=1−||mu||²`、`tr(C_W)=sum p_i(1−||mu_i||²)`。完整矩阵、trace与旧矩误差门为1e−10×max(1,参考绝对尺度)，Phi单位范数门1e−12。近零总trace的比例记NA。


| check | maximum |
| --- | --- |
| normalized_mass_error | 0.000000 |
| nested_reconstruction_max_abs_error | 6.938894e-18 |
| phi_unit_norm_error | 2.220446e-16 |
| unit_trace_total_error | 4.440892e-16 |
| unit_trace_within_error | 4.440892e-16 |
| unit_trace_between_error | 2.498002e-16 |
| total_symmetry_error | 5.204170e-18 |
| between_symmetry_error | 3.469447e-18 |
| within_symmetry_error | 5.204170e-18 |
| deployment_symmetry_error | 0.000000 |
| content_given_deployment_symmetry_error | 8.673617e-19 |
| parent_given_deployment_content_symmetry_error | 2.602085e-18 |
| reconstruction_max_abs_error | 3.122502e-17 |
| reconstruction_trace_error | 1.960238e-16 |
| total_replay_error | 2.949030e-17 |
| mean_replay_error | 1.465841e-16 |
| numpy_replay_error | 2.428613e-17 |
| reconstruction_error | 3.122502e-17 |


冻结谱分数旧矩最大差：1.421085e-14。全部120份任务完成记录构成报告范围；原实验停止记录及历史审计缺口保持不变。


## 4. 主结果：总量与占比


| material | T_T | T_B | T_W | rho_B_macro | rho_W_macro | T_deployment | T_content_given_deployment | T_parent_given_deployment_content | cells | tasks | rho_B_trace_weighted | rho_W_trace_weighted |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SRC-RG0 | 0.891001 | 0.129396 | 0.761605 | 0.147305 | 0.852695 | 0.008911 | 0.021924 | 0.098560 | 720 | 120 | 0.145225 | 0.854775 |
| SRC-RP0 | 0.763310 | 0.185231 | 0.578079 | 0.264792 | 0.735208 | 0.014785 | 0.033030 | 0.137416 | 720 | 120 | 0.242668 | 0.757332 |


先在每任务内等权平均两个U业务和三seed，再对120任务等权。由于合同矩阵完整且平衡，这与1440单元按材料直接平均一致。宏平均占比先算每单元比例再平均；trace加权占比为sum(T_W)/sum(T_T)，两者不能互换。


![父间父内总览](figures/between-within-overview.png)


## 5. 业务、作用域与seed分项


| material | label_id | T_T | T_B | T_W | rho_W_macro | rho_W_trace_weighted | tasks |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SRC-RG0 | bing.com::search_results_view | 0.887947 | 0.132193 | 0.755753 | 0.848845 | 0.851125 | 40 |
| SRC-RG0 | developer.mozilla.org::document_view | 0.917393 | 0.119574 | 0.797819 | 0.869039 | 0.869659 | 40 |
| SRC-RG0 | github.com::repository_view | 0.887097 | 0.127757 | 0.759340 | 0.853995 | 0.855983 | 40 |
| SRC-RG0 | wikipedia.org::article_view | 0.890706 | 0.124023 | 0.766683 | 0.859334 | 0.860759 | 40 |
| SRC-RG0 | youtube.com::search_results_view | 0.884314 | 0.141319 | 0.742994 | 0.837101 | 0.840193 | 40 |
| SRC-RG0 | youtube.com::video_playback | 0.878548 | 0.131509 | 0.747038 | 0.847855 | 0.850310 | 40 |
| SRC-RP0 | bing.com::search_results_view | 0.799613 | 0.207421 | 0.592192 | 0.723105 | 0.740599 | 40 |
| SRC-RP0 | developer.mozilla.org::document_view | 0.781616 | 0.157217 | 0.624399 | 0.782976 | 0.798857 | 40 |
| SRC-RP0 | github.com::repository_view | 0.765883 | 0.177921 | 0.587963 | 0.746577 | 0.767692 | 40 |
| SRC-RP0 | wikipedia.org::article_view | 0.756092 | 0.184805 | 0.571287 | 0.735245 | 0.755578 | 40 |
| SRC-RP0 | youtube.com::search_results_view | 0.745021 | 0.198842 | 0.546180 | 0.699557 | 0.733106 | 40 |
| SRC-RP0 | youtube.com::video_playback | 0.731637 | 0.185181 | 0.546455 | 0.723788 | 0.746894 | 40 |


![业务分项](figures/business-between-within.png)


| material | query_deployment | T_T | T_B | T_W | rho_W_macro | tasks |
| --- | --- | --- | --- | --- | --- | --- |
| SRC-RG0 | shadowsocks | 0.931117 | 0.117278 | 0.813839 | 0.873980 | 30 |
| SRC-RG0 | trojan | 0.831073 | 0.146862 | 0.684211 | 0.822904 | 30 |
| SRC-RG0 | vless | 0.992375 | 0.120184 | 0.872191 | 0.878891 | 30 |
| SRC-RG0 | vmess | 0.809437 | 0.133259 | 0.676178 | 0.835004 | 30 |
| SRC-RP0 | shadowsocks | 0.536581 | 0.216728 | 0.319853 | 0.590722 | 30 |
| SRC-RP0 | trojan | 0.761939 | 0.199707 | 0.562232 | 0.737113 | 30 |
| SRC-RP0 | vless | 0.984563 | 0.127735 | 0.856828 | 0.870237 | 30 |
| SRC-RP0 | vmess | 0.770159 | 0.196754 | 0.573405 | 0.742760 | 30 |


`query_deployment`仅标识映射的伪目标作用域；本轮没有读query作测试。父访问的实际原源部署在后表的`source_deployment`中。`role_target`仅组织父角色。


| material | seed | T_T | T_B | T_W | rho_W_macro |
| --- | --- | --- | --- | --- | --- |
| SRC-RG0 | 2026102701 | 0.920424 | 0.132543 | 0.787881 | 0.854670 |
| SRC-RG0 | 2026102702 | 0.861948 | 0.123880 | 0.738068 | 0.853519 |
| SRC-RG0 | 2026102703 | 0.890630 | 0.131765 | 0.758865 | 0.849895 |
| SRC-RP0 | 2026102701 | 0.795296 | 0.184467 | 0.610829 | 0.750173 |
| SRC-RP0 | 2026102702 | 0.736109 | 0.183208 | 0.552901 | 0.728879 |
| SRC-RP0 | 2026102703 | 0.758526 | 0.188017 | 0.570509 | 0.726572 |


完整业务×作用域×seed分项见`tables/dispersion-by-business-deployment-seed.csv`，没有据结果筛选业务或频率。


## 6. P／G总散布差由什么构成


| label_id | delta_T_T | delta_T_B | delta_T_W |
| --- | --- | --- | --- |
| bing.com::search_results_view | -0.088334 | 0.075227 | -0.163561 |
| developer.mozilla.org::document_view | -0.135777 | 0.037643 | -0.173420 |
| github.com::repository_view | -0.121213 | 0.050164 | -0.171377 |
| wikipedia.org::article_view | -0.134614 | 0.060782 | -0.195396 |
| youtube.com::search_results_view | -0.139292 | 0.057522 | -0.196815 |
| youtube.com::video_playback | -0.146911 | 0.053672 | -0.200583 |


差值方向为P−G；每单元均核验delta_T=delta_B+delta_W。负值只表示该组成较小，不表示它带来正向业务贡献。父键在同作用域内对齐；没有假定P/G同编号view共享相同随机残差。


![P与G的组成差](figures/paired-group-components.png)


## 7. 父内变化是否集中，父间结构在哪一层


| material | label_id | median | Q25 | Q75 | Q90 | maximum | task_parent_exposures |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SRC-RG0 | bing.com::search_results_view | 0.774485 | 0.683830 | 0.854592 | 0.876218 | 0.902349 | 960 |
| SRC-RG0 | developer.mozilla.org::document_view | 0.808750 | 0.745097 | 0.862852 | 0.878416 | 0.906913 | 960 |
| SRC-RG0 | github.com::repository_view | 0.771752 | 0.686557 | 0.854014 | 0.876079 | 0.907256 | 960 |
| SRC-RG0 | wikipedia.org::article_view | 0.785583 | 0.706354 | 0.857127 | 0.876552 | 0.903658 | 960 |
| SRC-RG0 | youtube.com::search_results_view | 0.749808 | 0.654930 | 0.851051 | 0.876408 | 0.910530 | 960 |
| SRC-RG0 | youtube.com::video_playback | 0.755427 | 0.664422 | 0.851037 | 0.875570 | 0.904211 | 960 |
| SRC-RP0 | bing.com::search_results_view | 0.574046 | 0.438059 | 0.799900 | 0.863413 | 0.891938 | 960 |
| SRC-RP0 | developer.mozilla.org::document_view | 0.632938 | 0.493825 | 0.795707 | 0.873247 | 0.902178 | 960 |
| SRC-RP0 | github.com::repository_view | 0.588536 | 0.433359 | 0.809082 | 0.866911 | 0.906584 | 960 |
| SRC-RP0 | wikipedia.org::article_view | 0.551701 | 0.408054 | 0.791184 | 0.863057 | 0.893534 | 960 |
| SRC-RP0 | youtube.com::search_results_view | 0.556857 | 0.344449 | 0.777889 | 0.857956 | 0.892265 | 960 |
| SRC-RP0 | youtube.com::video_playback | 0.514483 | 0.373154 | 0.769328 | 0.863117 | 0.895528 | 960 |


父内分布先对同任务、同材料、同父的三seed trace求均值，再计算分位数；父在不同任务中的重复暴露仍保留并明确标注，不能视为独立抽样。


![父内散布分布](figures/parent-within-distribution.png)


| material | T_B | T_deployment | T_content_given_deployment | T_parent_given_deployment_content |
| --- | --- | --- | --- | --- |
| SRC-RG0 | 0.129396 | 0.008911 | 0.021924 | 0.098560 |
| SRC-RP0 | 0.185231 | 0.014785 | 0.033030 | 0.137416 |


父间继续按部署→部署内内容→部署内容内父访问的固定顺序分解。部署与内容是交叉结构，此处是登记顺序下的嵌套描述，不是唯一ANOVA主效应，不是因果协议方差。


| material | source_deployment | T_T | T_B | T_W | rho_W_macro | tasks |
| --- | --- | --- | --- | --- | --- | --- |
| SRC-RG0 | shadowsocks | 0.811767 | 0.135083 | 0.676684 | 0.833377 | 60 |
| SRC-RG0 | trojan | 0.956775 | 0.114171 | 0.842604 | 0.880557 | 60 |
| SRC-RG0 | vless | 0.860227 | 0.114109 | 0.746118 | 0.866089 | 60 |
| SRC-RG0 | vmess | 0.899588 | 0.118576 | 0.781013 | 0.866311 | 60 |
| SRC-RP0 | shadowsocks | 0.734485 | 0.193159 | 0.541326 | 0.735805 | 60 |
| SRC-RP0 | trojan | 0.753278 | 0.163589 | 0.589689 | 0.740660 | 60 |
| SRC-RP0 | vless | 0.644170 | 0.186593 | 0.457576 | 0.690385 | 60 |
| SRC-RP0 | vmess | 0.862170 | 0.138444 | 0.723726 | 0.833512 | 60 |


因此，父间较大并不能单独定位为条件中心预测误差；其中还含内容、源部署与真实重复访问差异。


## 8. 既有J／F读出实际使用的谱方向


| material | rule | T_T | T_B | T_W | rho_W_macro | rho_W_trace_weighted |
| --- | --- | --- | --- | --- | --- | --- |
| SRC-RG0 | F | 0.100009 | 0.017320 | 0.082689 | 0.841916 | 0.826820 |
| SRC-RG0 | J | 18.310387 | 3.127200 | 15.183187 | 0.842921 | 0.829212 |
| SRC-RP0 | F | 0.042454 | 0.010763 | 0.031692 | 0.738731 | 0.746490 |
| SRC-RP0 | J | 13.701522 | 3.665979 | 10.035543 | 0.733516 | 0.732440 |


![冻结谱读出分项](figures/frozen-spectral-score-decomposition.png)


对每个冻结V，以A=P6V计算AC_TAᵀ、AC_BAᵀ、AC_WAᵀ，并与旧Fourier_covariance重放。这里仅是谱分支六类对比分数的散布；完整logits另有线性项及交叉协方差，不能把该比例写成完整错误贡献率。J和F的分数绝对单位保留，不通过再次标准化使其看起来相同。


## 9. 样本支持、重叠及信息边界


| scope | parent_seed_material_exposures | task_parent_exposures | distinct_registered_parent_keys | distinct_registered_parent_content_deployment_keys | distinct_contents | source_deployments | tasks |
| --- | --- | --- | --- | --- | --- | --- | --- |
| all | 34560 | 5760 | 480 | 480 | 30 | 4 | 120 |
| shadowsocks | 8640 | 1440 | 120 | 120 | 30 | 1 | 60 |
| trojan | 8640 | 1440 | 120 | 120 | 30 | 1 | 60 |
| vless | 8640 | 1440 | 120 | 120 | 30 | 1 | 60 |
| vmess | 8640 | 1440 | 120 | 120 | 30 | 1 | 60 |


父身份统计明确称“不同登记父访问键”；没有独立身份认证时，不把匿名键数量直接升级为全局不同物理访问数。内容／父访问在任务间重叠，三频率seed和M8不增加独立内容。完整重叠次数见`registered-parent-overlap.csv`。本轮未采用旧18个query内容bootstrap，未新设显著性家族、业务CI或互信息估计。


有限八视图的父均值本身含采样波动；本分解是M8经验分布的精确代数分解，不是无限次采样生成器方差的无偏估计。没有以W/M等事后扣除把父间项称作纯中心结构，也没有把父内项定义为纯噪声。


## 10. CUDA、时间与实际成本


报告生成前累计活动：132.723556秒。包含先导及此前运行开销，尚不包含本次报告与最终收尾。最终包含报告和收尾的累计以`outputs/parent-view-spectral-dispersion-pvd1/run-01/completion.json`及`budget/ledger.json`为准。


```json
{
  "activity_seconds": 132.72355649992824,
  "hard_limit_seconds": 3600.0,
  "estimate_gate_seconds": 2880.0,
  "pilot_acceptance": {
    "activity_seconds": 40.98188949993346,
    "cells": 144,
    "conservative_full_activity_seconds": 299.83655780763365,
    "conservative_remaining_seconds": 258.8546680076979,
    "estimate_gate_seconds": 2880.0,
    "hard_limit_seconds": 3600.0,
    "no_scientific_outcome_gate": true,
    "passed": true,
    "pilot_tasks": 12,
    "scores": 288,
    "slowest_task_seconds": 0.806330900057219
  }
}
```


CUDA与显存记录：

```json
{
  "samples": 116,
  "mean_utilization_percent": 30.405172413793103,
  "max_utilization_percent": 65.0,
  "max_device_memory_MiB": 1213.0,
  "torch_peak_allocated_MiB": 37.39599609375,
  "torch_peak_reserved_MiB": 40.0
}
```


本轮计算量小，认证、读取、写盘与逐任务封存可占主要时间；GPU利用率较低本身不改变数值验收结果。没有为占满显卡新增训练或复制样本。


## 11. 结果能支持什么，下一步怎样结束


本轮将较大谱散布定位到父间与父内的经验组成，并给出它们在固定谱判别方向上的量级。如果父内占主要部分，下一项有限干预可固定中心后受控改变随机残差；如果父间占主要部分，可优先检查内容／部署结构与条件位置。但任何新采样、压缩、删视图或分类训练都需要另行固定合同，不能自动开始。


旧STV1的生成→真实分类结果继续成立；本轮没有新F1，不以几何份额改写原分类结论。大散布不等于无用信息，父内占比较大不等于删视图有益，父间占比较大不等于中心已经预测错。


继承的历史来源／审计限制：

```json
[
  "CC1 source global model receipt binds rules contract but has no inherited enclosing digest",
  "CC1 source-pre-flow and pool sidecar enclosing digests not in later PSD1 inventory; direct producer expected payload digests retained; new scope/schema checks required"
]
```

