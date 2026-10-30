# WVI1完整源内实验报告：父内谱变化干预与真实post迁移



日期：2026-10-29。状态：全部120个源内任务、2160个新F拟合及1680个旧参照端点已形成完整评价。本报告基于本轮封存的预测与统计；没有修改生成器或旧结果。



## 1. 主要结果



唯一主候选P-W50-F的F1_U为**73.1750%**；原P-O-F为73.1212%，点差+0.0538个百分点。五项共同家族中，正向区间0项、负向区间1项、跨零4项。逐项结论见下表，不能用点估计代替区间。



| comparison | reference | delta_pp | lower_pp | upper_pp | interpretation |
| --- | --- | --- | --- | --- | --- |
| C1-W50-vs-original-F | P-O-F | 0.053849 | -0.042737 | 0.123829 | 区间跨零 |
| C2-W50-vs-trace-matched-T50 | P-T50-F | 0.010798 | 0.000000 | 0.036075 | 区间跨零 |
| C3-paired-vs-group-W50 | G-W50-F | 1.308225 | -1.590969 | 5.151581 | 区间跨零 |
| C4-W50-vs-same-material-L | P-L | -2.188470 | -3.656661 | -0.838915 | 区间为负 |
| C5-W50-vs-strong-post-F | S-F | -4.945767 | -10.608022 | 0.379676 | 区间跨零 |



![五项主比较](figures/five-primary-comparisons.png)



W0是预登记的强干预端点，不按其成绩重新选择主候选。区间跨零不代表等效；本轮不把局部方差下降或恢复误差当作分类成功。



## 2. 实验设计与固定配置



研究问题：在保持父访问谱均值与父间协方差的条件下，减少训练生成材料的父内谱变化，能否改善内容外真实post识别，并优于同总trace的普通整体收缩？



| item | configuration |
| --- | --- |
| 源内任务／父角色 | 120／60 |
| 部署 | Shadowsocks、VLESS、Trojan、VMess；每任务两个训练源部署、一个伪目标query部署 |
| 六业务 | Bing搜索、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索、YouTube播放 |
| 训练材料 | SRC-RP0、SRC-RG0最终167维材料；C48＋源U48父×8视图＝432行／任务／材料 |
| 每U业务 | 24父＝3内容×2源部署×4重复；每父8视图 |
| 原质量 | C每行1/72、源U每行1/1152；总质量1、六类各1/6 |
| 频率 | 原cos32后接sin32，除sqrt(32)；seed2026102701／02／03 |
| 模型 | W(6×167)、V(6×64)、bias(6)；同材料L嵌入初始化，V=0 |
| 目标 | sum(w_i CE_i)＋0.0025\|\|W\|\|²＋0.0025\|\|V\|\|²；bias不惩罚，t=4、kappa=1 |
| 求解 | 4000迭代／20000评价上限，1024 LBFGS＋最多32 Newton；原坐标梯度≤1e−5，独立风险及梯度重放<1e−10 |
| 真实query | 每任务24访问，U8／C16；去重18全局内容、每业务3个，288个不同登记真实访问 |
| 模型／预测 | 2160新拟合＋1680认证旧参照＝3840物理端点；92160物理预测事件 |
| L别名 | 240个物理seed0端点；三逻辑seed别名后103680逻辑预测事件，不是新增模型或访问 |



同内容在全部部署的重复、两侧与内部连接整体划分。query部署、源父访问部署、role_target是不同身份；下文部署成绩均按query_deployment报告。



## 3. 训练材料干预与推理接口



令h_im=Phi(x_im)、mu_i为同父谱均值、mu_y为业务谱均值，所有均值沿原质量计算：



| design | training_phi | between_covariance | within_covariance | role |
| --- | --- | --- | --- | --- |
| O | 原h_im | 原B | 原W | 复用旧F |
| W50 | mu_i＋0.5(h_im−mu_i) | 原B | 0.25W | 唯一主候选 |
| W0 | mu_i | 原B | 0 | 强干预端点；原x八视图仍保留 |
| T50 | mu_y＋gamma(h_im−mu_y) | gamma²B | gamma²W | 同业务均值、同总trace、同平均谱平方范数 |



T50的gamma=sqrt[(T_B＋0.25T_W)/(T_B＋T_W)]，只由当前作用域、当前材料、当前seed和当前训练业务计算；近零总trace保持原设计并登记，不加epsilon。原x/y/mass、C行、mu／scale／Omega完全保留。



干预后h通常不再是某条合法167维流量摘要的Phi像；这是训练谱特征干预，不是协议生成器修正。不进行单位球重归一化。推理统一使用原Phi(post)：`post → 原mu/scale → [x, Phi(x)] → 六类logits`，不需要父ID、业务标签、pre或其他重复访问。



W50保持谱B不变，但x与谱特征的交叉协方差仍可改变；T50匹配总幅度也不匹配全部方向。因此结果不能被简化成完整决策误差的单一成分归因。



## 4. 具体实施步骤与验收顺序



1. P0：认证STV1/PVD1完成来源、冻结120任务和原12先导任务、四设计、五比较及预算。
2. P1：先验收新设计恒等式、显式谱风险和梯度、权限与合成启动收尾；原12任务共216个新F只作工程及计时，不读取其query作业务放行。
3. P2：核验兼容后复用先导，补剩余1944新拟合；旧1680参照经认证复用。全部3840模型端点先封存。
4. P3：模型门后才开放合法source-query-post；新模型原Phi推理，旧无标签预测与分支记录按认证身份复用；全92160预测封存。
5. P4：预测门后读取合法query标签，计算完整六类混淆、五项家族区间、错误翻转及概率代价，再封存报告。



生成器新拟合／采样为0；实际H、query-pre和目标U训练数值不开放。旧有标签评分表没有被提前用作训练或选参。



工程先导摘要：

```json
{
  "passed": true,
  "pilot_tasks": 12,
  "new_fits": 216,
  "reused_references": 168,
  "activity_seconds": 187.37722439994104,
  "slowest_scope_seconds": 18.487683999934234,
  "conservative_full_seconds": 3583.2145618910436,
  "conservative_remaining_seconds": 3395.8373371911002,
  "hard_seconds": 10800.0,
  "gate_seconds": 8640.0,
  "scientific_outcome_gate": false,
  "completed_timing": [
    {
      "source_task_id": "source/f0/shadowsocks/G0/i0/vless",
      "authenticated_input_seconds": 0.38335859996732324,
      "design_build_seconds": 0.3481121000368148,
      "reference_replay_seconds": 0.10145489999558777,
      "fit_seconds": 17.563154399977066,
      "scope_seconds": 18.487683999934234,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/shadowsocks/G0/i1/vless",
      "authenticated_input_seconds": 0.42232009989675134,
      "design_build_seconds": 0.431864200043492,
      "reference_replay_seconds": 0.07309580000583082,
      "fit_seconds": 8.760048600030132,
      "scope_seconds": 9.776534399949014,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/shadowsocks/G1/i0/vless",
      "authenticated_input_seconds": 0.38480430003255606,
      "design_build_seconds": 0.4361341999610886,
      "reference_replay_seconds": 0.08596950001083314,
      "fit_seconds": 9.79328230000101,
      "scope_seconds": 10.789683400071226,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/shadowsocks/G1/i1/vless",
      "authenticated_input_seconds": 0.4352167999604717,
      "design_build_seconds": 0.4991525000659749,
      "reference_replay_seconds": 0.08211389998905361,
      "fit_seconds": 11.57788769993931,
      "scope_seconds": 12.679186500026844,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vless/G0/i0/trojan",
      "authenticated_input_seconds": 0.4672634999733418,
      "design_build_seconds": 0.40873410005588084,
      "reference_replay_seconds": 0.09266610001213849,
      "fit_seconds": 5.561925299931318,
      "scope_seconds": 6.614666600013152,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vless/G0/i1/trojan",
      "authenticated_input_seconds": 0.3913016999140382,
      "design_build_seconds": 0.4875107000116259,
      "reference_replay_seconds": 0.08506449998822063,
      "fit_seconds": 4.43731139996089,
      "scope_seconds": 5.486760400002822,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/trojan/G0/i0/vmess",
      "authenticated_input_seconds": 0.36296089994721115,
      "design_build_seconds": 0.3672586000757292,
      "reference_replay_seconds": 0.09182339999824762,
      "fit_seconds": 5.073038199916482,
      "scope_seconds": 5.9791820999234915,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/trojan/G0/i1/vmess",
      "authenticated_input_seconds": 0.3652543999487534,
      "design_build_seconds": 0.3825527000008151,
      "reference_replay_seconds": 0.07912549993488938,
      "fit_seconds": 5.013122699921951,
      "scope_seconds": 5.927349700010382,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vmess/G0/i0/shadowsocks",
      "authenticated_input_seconds": 0.3681679000146687,
      "design_build_seconds": 0.35035780002363026,
      "reference_replay_seconds": 0.08343540003988892,
      "fit_seconds": 3.2840009999927133,
      "scope_seconds": 4.173778100055642,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vmess/G0/i1/shadowsocks",
      "authenticated_input_seconds": 0.35307130008004606,
      "design_build_seconds": 0.36123669997323304,
      "reference_replay_seconds": 0.0823401000816375,
      "fit_seconds": 4.020308000035584,
      "scope_seconds": 4.905949000036344,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vless/G2/i0/trojan",
      "authenticated_input_seconds": 0.3596246000379324,
      "design_build_seconds": 0.38871069997549057,
      "reference_replay_seconds": 0.07409799995366484,
      "fit_seconds": 6.664996300009079,
      "scope_seconds": 7.5747995000565425,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vless/G2/i1/trojan",
      "authenticated_input_seconds": 0.3700144999893382,
      "design_build_seconds": 0.4540584000060335,
      "reference_replay_seconds": 0.08736780006438494,
      "fit_seconds": 7.077925299992785,
      "scope_seconds": 8.072676600073464,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/shadowsocks/G2/i0/vless",
      "authenticated_input_seconds": 0.35911959991790354,
      "design_build_seconds": 0.36199920007493347,
      "reference_replay_seconds": 0.08546059997752309,
      "fit_seconds": 11.196746700094081,
      "scope_seconds": 12.08785639994312,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/shadowsocks/G2/i1/vless",
      "authenticated_input_seconds": 0.40549630008172244,
      "design_build_seconds": 0.42234409996308386,
      "reference_replay_seconds": 0.07708580000326037,
      "fit_seconds": 11.588416199898347,
      "scope_seconds": 12.574523700051941,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vless/G1/i0/trojan",
      "authenticated_input_seconds": 0.3781508000101894,
      "design_build_seconds": 0.44620560004841536,
      "reference_replay_seconds": 0.07332369999494404,
      "fit_seconds": 7.94114799995441,
      "scope_seconds": 8.920900499913841,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vless/G1/i1/trojan",
      "authenticated_input_seconds": 0.3956663999706507,
      "design_build_seconds": 0.42014179995749146,
      "reference_replay_seconds": 0.08466769999358803,
      "fit_seconds": 7.34060779993888,
      "scope_seconds": 8.325976499938406,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vless/G2/i0/trojan",
      "authenticated_input_seconds": 0.4535537000047043,
      "design_build_seconds": 0.472323999973014,
      "reference_replay_seconds": 0.07740509998984635,
      "fit_seconds": 7.267409699968994,
      "scope_seconds": 8.357779600075446,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vless/G2/i1/trojan",
      "authenticated_input_seconds": 0.3382538000587374,
      "design_build_seconds": 0.4485875000245869,
      "reference_replay_seconds": 0.08515099994838238,
      "fit_seconds": 7.074211500003003,
      "scope_seconds": 8.028062999946997,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/trojan/G1/i0/vmess",
      "authenticated_input_seconds": 0.3552407999522984,
      "design_build_seconds": 0.437649599974975,
      "reference_replay_seconds": 0.0822596000507474,
      "fit_seconds": 3.5978730999631807,
      "scope_seconds": 4.556869399966672,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/trojan/G1/i1/vmess",
      "authenticated_input_seconds": 0.3653078000061214,
      "design_build_seconds": 0.35442670003976673,
      "reference_replay_seconds": 0.07665609999094158,
      "fit_seconds": 3.555117500014603,
      "scope_seconds": 4.434499700088054,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/trojan/G2/i0/vmess",
      "authenticated_input_seconds": 0.3618299000663683,
      "design_build_seconds": 0.3675995001103729,
      "reference_replay_seconds": 0.08504430006723851,
      "fit_seconds": 7.0147309000603855,
      "scope_seconds": 7.912221200065687,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/trojan/G2/i1/vmess",
      "authenticated_input_seconds": 0.364291499950923,
      "design_build_seconds": 0.3798845000565052,
      "reference_replay_seconds": 0.07706849998794496,
      "fit_seconds": 7.84346599993296,
      "scope_seconds": 8.747632800019346,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vmess/G1/i0/shadowsocks",
      "authenticated_input_seconds": 0.3582532999571413,
      "design_build_seconds": 0.45103240001481026,
      "reference_replay_seconds": 0.07583020010497421,
      "fit_seconds": 3.8095271999482065,
      "scope_seconds": 4.778350400039926,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vmess/G1/i1/shadowsocks",
      "authenticated_input_seconds": 0.34370150009635836,
      "design_build_seconds": 0.38140630000270903,
      "reference_replay_seconds": 0.08437589998356998,
      "fit_seconds": 5.414505699998699,
      "scope_seconds": 6.311090400093235,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vmess/G2/i0/shadowsocks",
      "authenticated_input_seconds": 0.3507214999990538,
      "design_build_seconds": 0.44327050005085766,
      "reference_replay_seconds": 0.07953549991361797,
      "fit_seconds": 4.628102899994701,
      "scope_seconds": 5.586579700000584,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f0/vmess/G2/i1/shadowsocks",
      "authenticated_input_seconds": 0.34900379995815456,
      "design_build_seconds": 0.35588849999476224,
      "reference_replay_seconds": 0.09178340004291385,
      "fit_seconds": 7.19953850004822,
      "scope_seconds": 8.07745340000838,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/shadowsocks/G0/i0/vless",
      "authenticated_input_seconds": 0.47965890006162226,
      "design_build_seconds": 0.44125219993293285,
      "reference_replay_seconds": 0.08742239989805967,
      "fit_seconds": 8.36186939990148,
      "scope_seconds": 9.455818100017495,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/shadowsocks/G0/i1/vless",
      "authenticated_input_seconds": 0.3783412000630051,
      "design_build_seconds": 0.4543747999705374,
      "reference_replay_seconds": 0.08721229992806911,
      "fit_seconds": 9.246428599930368,
      "scope_seconds": 10.256576799903996,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/shadowsocks/G1/i0/vless",
      "authenticated_input_seconds": 0.44555149995721877,
      "design_build_seconds": 0.4324002000503242,
      "reference_replay_seconds": 0.0819284999743104,
      "fit_seconds": 10.054390700068325,
      "scope_seconds": 11.102617700002156,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/shadowsocks/G1/i1/vless",
      "authenticated_input_seconds": 0.3665676999371499,
      "design_build_seconds": 0.4508911999873817,
      "reference_replay_seconds": 0.08440390008036047,
      "fit_seconds": 11.528266799985431,
      "scope_seconds": 12.512220600037836,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/shadowsocks/G2/i0/vless",
      "authenticated_input_seconds": 0.3768248000415042,
      "design_build_seconds": 0.3525217999704182,
      "reference_replay_seconds": 0.08315319998655468,
      "fit_seconds": 11.45208509999793,
      "scope_seconds": 12.354904899955727,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/shadowsocks/G2/i1/vless",
      "authenticated_input_seconds": 0.49907840008381754,
      "design_build_seconds": 0.4600703999167308,
      "reference_replay_seconds": 0.07757349999155849,
      "fit_seconds": 10.18556010001339,
      "scope_seconds": 11.309092800016515,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vless/G0/i0/trojan",
      "authenticated_input_seconds": 0.44175769994035363,
      "design_build_seconds": 0.4893409999785945,
      "reference_replay_seconds": 0.07761809998191893,
      "fit_seconds": 4.6573935999767855,
      "scope_seconds": 5.752443399978802,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vless/G0/i1/trojan",
      "authenticated_input_seconds": 0.3734957000706345,
      "design_build_seconds": 0.37687679997179657,
      "reference_replay_seconds": 0.07698490004986525,
      "fit_seconds": 4.546878700028174,
      "scope_seconds": 5.458242200082168,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vless/G1/i0/trojan",
      "authenticated_input_seconds": 0.3590823000995442,
      "design_build_seconds": 0.3521548000862822,
      "reference_replay_seconds": 0.08291649993043393,
      "fit_seconds": 8.817401499953121,
      "scope_seconds": 9.696630400023423,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vless/G1/i1/trojan",
      "authenticated_input_seconds": 0.362665000022389,
      "design_build_seconds": 0.35726369998883456,
      "reference_replay_seconds": 0.09191960003226995,
      "fit_seconds": 7.548476800089702,
      "scope_seconds": 8.446587400045246,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/trojan/G0/i0/vmess",
      "authenticated_input_seconds": 0.352862500003539,
      "design_build_seconds": 0.36147579993121326,
      "reference_replay_seconds": 0.08970330003648996,
      "fit_seconds": 6.003554400056601,
      "scope_seconds": 6.891660999972373,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/trojan/G0/i1/vmess",
      "authenticated_input_seconds": 0.3799466999480501,
      "design_build_seconds": 0.3450185999972746,
      "reference_replay_seconds": 0.0789193999953568,
      "fit_seconds": 5.449090000009164,
      "scope_seconds": 6.336251299944706,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/trojan/G1/i0/vmess",
      "authenticated_input_seconds": 0.36572910007089376,
      "design_build_seconds": 0.42186350002884865,
      "reference_replay_seconds": 0.08873239997774363,
      "fit_seconds": 6.560315200011246,
      "scope_seconds": 7.524778499966487,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/trojan/G1/i1/vmess",
      "authenticated_input_seconds": 0.3892449999693781,
      "design_build_seconds": 0.43887890002224594,
      "reference_replay_seconds": 0.0796822999836877,
      "fit_seconds": 7.458417299902067,
      "scope_seconds": 8.454725400079042,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/trojan/G2/i0/vmess",
      "authenticated_input_seconds": 0.38217839994467795,
      "design_build_seconds": 0.35652310005389154,
      "reference_replay_seconds": 0.08804789988789707,
      "fit_seconds": 5.875334799988195,
      "scope_seconds": 6.787313999957405,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/trojan/G2/i1/vmess",
      "authenticated_input_seconds": 0.36546529992483556,
      "design_build_seconds": 0.4518093999940902,
      "reference_replay_seconds": 0.08703719999175519,
      "fit_seconds": 7.193587099900469,
      "scope_seconds": 8.180310499970801,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vmess/G0/i0/shadowsocks",
      "authenticated_input_seconds": 0.4185198999475688,
      "design_build_seconds": 0.38851229997817427,
      "reference_replay_seconds": 0.07990330003667623,
      "fit_seconds": 4.006194000015967,
      "scope_seconds": 4.980257099959999,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vmess/G0/i1/shadowsocks",
      "authenticated_input_seconds": 0.3597616000333801,
      "design_build_seconds": 0.4352379000047222,
      "reference_replay_seconds": 0.08200549997854978,
      "fit_seconds": 5.7052908999612555,
      "scope_seconds": 6.666275399969891,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vmess/G1/i0/shadowsocks",
      "authenticated_input_seconds": 0.3631061000050977,
      "design_build_seconds": 0.4426894999342039,
      "reference_replay_seconds": 0.07536529994104058,
      "fit_seconds": 4.345504599972628,
      "scope_seconds": 5.3105027000419796,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vmess/G1/i1/shadowsocks",
      "authenticated_input_seconds": 0.3599618000444025,
      "design_build_seconds": 0.3767792999278754,
      "reference_replay_seconds": 0.07823199999984354,
      "fit_seconds": 4.749239600030705,
      "scope_seconds": 5.650332899997011,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vmess/G2/i0/shadowsocks",
      "authenticated_input_seconds": 0.3918359000235796,
      "design_build_seconds": 0.3885485999053344,
      "reference_replay_seconds": 0.08780910004861653,
      "fit_seconds": 8.102436000015587,
      "scope_seconds": 9.055848799995147,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f1/vmess/G2/i1/shadowsocks",
      "authenticated_input_seconds": 0.3865178000414744,
      "design_build_seconds": 0.48321620002388954,
      "reference_replay_seconds": 0.07762789994012564,
      "fit_seconds": 6.457097599981353,
      "scope_seconds": 7.48817670007702,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/shadowsocks/G0/i0/vless",
      "authenticated_input_seconds": 0.3744598999619484,
      "design_build_seconds": 0.3930972000816837,
      "reference_replay_seconds": 0.08152120001614094,
      "fit_seconds": 6.5856324000051245,
      "scope_seconds": 7.519565899972804,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/shadowsocks/G0/i1/vless",
      "authenticated_input_seconds": 0.3685872000642121,
      "design_build_seconds": 0.45275570009835064,
      "reference_replay_seconds": 0.07699659990612417,
      "fit_seconds": 7.831260600010864,
      "scope_seconds": 8.81249789998401,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/shadowsocks/G1/i0/vless",
      "authenticated_input_seconds": 0.45563370001036674,
      "design_build_seconds": 0.4117516999831423,
      "reference_replay_seconds": 0.08828719996381551,
      "fit_seconds": 10.600007300032303,
      "scope_seconds": 11.637726499931887,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/shadowsocks/G1/i1/vless",
      "authenticated_input_seconds": 0.3786633999552578,
      "design_build_seconds": 0.3717132000019774,
      "reference_replay_seconds": 0.08619219996035099,
      "fit_seconds": 10.89757719996851,
      "scope_seconds": 11.817400499945506,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/shadowsocks/G2/i0/vless",
      "authenticated_input_seconds": 0.36575170001015067,
      "design_build_seconds": 0.41178249998483807,
      "reference_replay_seconds": 0.07590629998594522,
      "fit_seconds": 11.020674700033851,
      "scope_seconds": 11.95494950003922,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/shadowsocks/G2/i1/vless",
      "authenticated_input_seconds": 0.38707749999593943,
      "design_build_seconds": 0.46671750000678003,
      "reference_replay_seconds": 0.07449689996428788,
      "fit_seconds": 12.000027999980375,
      "scope_seconds": 13.011883600032888,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vless/G0/i0/trojan",
      "authenticated_input_seconds": 0.35762450005859137,
      "design_build_seconds": 0.43693440000060946,
      "reference_replay_seconds": 0.08714339998550713,
      "fit_seconds": 5.138060700031929,
      "scope_seconds": 6.1056171000236645,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vless/G0/i1/trojan",
      "authenticated_input_seconds": 0.37828669999726117,
      "design_build_seconds": 0.41765269997995347,
      "reference_replay_seconds": 0.08127990004140884,
      "fit_seconds": 5.92541380005423,
      "scope_seconds": 6.891388299991377,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vless/G1/i0/trojan",
      "authenticated_input_seconds": 0.3558347000507638,
      "design_build_seconds": 0.36350750003475696,
      "reference_replay_seconds": 0.08099109993781894,
      "fit_seconds": 10.005777799990028,
      "scope_seconds": 10.890810400014743,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vless/G1/i1/trojan",
      "authenticated_input_seconds": 0.3926610000198707,
      "design_build_seconds": 0.44618810003157705,
      "reference_replay_seconds": 0.07859709998592734,
      "fit_seconds": 8.454094600048847,
      "scope_seconds": 9.460930700064637,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vless/G2/i0/trojan",
      "authenticated_input_seconds": 0.37113019998651,
      "design_build_seconds": 0.4610138999996707,
      "reference_replay_seconds": 0.08446980000007898,
      "fit_seconds": 7.908963399939239,
      "scope_seconds": 8.909421299933456,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vless/G2/i1/trojan",
      "authenticated_input_seconds": 0.3938465000828728,
      "design_build_seconds": 0.4309116000076756,
      "reference_replay_seconds": 0.08455070003401488,
      "fit_seconds": 7.659818600048311,
      "scope_seconds": 8.654053600039333,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/trojan/G0/i0/vmess",
      "authenticated_input_seconds": 0.4134036999894306,
      "design_build_seconds": 0.46368689998053014,
      "reference_replay_seconds": 0.0807687999913469,
      "fit_seconds": 5.861549900029786,
      "scope_seconds": 6.9025184999918565,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/trojan/G0/i1/vmess",
      "authenticated_input_seconds": 0.3727958999807015,
      "design_build_seconds": 0.44082369992975146,
      "reference_replay_seconds": 0.07669400004670024,
      "fit_seconds": 6.228343799943104,
      "scope_seconds": 7.202364199911244,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/trojan/G1/i0/vmess",
      "authenticated_input_seconds": 0.35078979993704706,
      "design_build_seconds": 0.4460280000930652,
      "reference_replay_seconds": 0.07601900002919137,
      "fit_seconds": 7.05388010002207,
      "scope_seconds": 8.009171499987133,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/trojan/G1/i1/vmess",
      "authenticated_input_seconds": 0.39727020007558167,
      "design_build_seconds": 0.4448889000341296,
      "reference_replay_seconds": 0.07514830003492534,
      "fit_seconds": 6.999105000053532,
      "scope_seconds": 7.997699599945918,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/trojan/G2/i0/vmess",
      "authenticated_input_seconds": 0.3887133999960497,
      "design_build_seconds": 0.43048869993072003,
      "reference_replay_seconds": 0.07715930009726435,
      "fit_seconds": 7.583376300055534,
      "scope_seconds": 8.56504799996037,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/trojan/G2/i1/vmess",
      "authenticated_input_seconds": 0.35580699995625764,
      "design_build_seconds": 0.43972510006278753,
      "reference_replay_seconds": 0.08244230004493147,
      "fit_seconds": 7.359440900036134,
      "scope_seconds": 8.32306049996987,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vmess/G0/i0/shadowsocks",
      "authenticated_input_seconds": 0.35707970010116696,
      "design_build_seconds": 0.44358249998185784,
      "reference_replay_seconds": 0.08598510001320392,
      "fit_seconds": 3.364672200055793,
      "scope_seconds": 4.336337199900299,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vmess/G0/i1/shadowsocks",
      "authenticated_input_seconds": 0.35758549999445677,
      "design_build_seconds": 0.3560873999958858,
      "reference_replay_seconds": 0.08310180006083101,
      "fit_seconds": 3.6720953000476584,
      "scope_seconds": 4.5511965999612585,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vmess/G1/i0/shadowsocks",
      "authenticated_input_seconds": 0.3529419000260532,
      "design_build_seconds": 0.4032240000087768,
      "reference_replay_seconds": 0.0776975000044331,
      "fit_seconds": 4.947785899974406,
      "scope_seconds": 5.867993899970315,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vmess/G1/i1/shadowsocks",
      "authenticated_input_seconds": 0.3791789999231696,
      "design_build_seconds": 0.4330936000915244,
      "reference_replay_seconds": 0.07610409997869283,
      "fit_seconds": 6.189357800059952,
      "scope_seconds": 7.163907099980861,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vmess/G2/i0/shadowsocks",
      "authenticated_input_seconds": 0.40832799999043345,
      "design_build_seconds": 0.46047670010011643,
      "reference_replay_seconds": 0.08013939997181296,
      "fit_seconds": 7.6694195999298245,
      "scope_seconds": 8.707276200060733,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f2/vmess/G2/i1/shadowsocks",
      "authenticated_input_seconds": 0.44190139998681843,
      "design_build_seconds": 0.44238669995684177,
      "reference_replay_seconds": 0.07642629998736084,
      "fit_seconds": 6.381963799940422,
      "scope_seconds": 7.436989299952984,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/shadowsocks/G0/i0/vless",
      "authenticated_input_seconds": 0.3859006999991834,
      "design_build_seconds": 0.4165977999800816,
      "reference_replay_seconds": 0.08560400002170354,
      "fit_seconds": 8.00481159996707,
      "scope_seconds": 8.976746000000276,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/shadowsocks/G0/i1/vless",
      "authenticated_input_seconds": 0.38141249993350357,
      "design_build_seconds": 0.45746649999637157,
      "reference_replay_seconds": 0.08365499996580184,
      "fit_seconds": 7.589818099979311,
      "scope_seconds": 8.595100999926217,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/shadowsocks/G1/i0/vless",
      "authenticated_input_seconds": 0.37475600000470877,
      "design_build_seconds": 0.4207959999330342,
      "reference_replay_seconds": 0.08535700000356883,
      "fit_seconds": 13.577882100013085,
      "scope_seconds": 14.544767600018531,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/shadowsocks/G1/i1/vless",
      "authenticated_input_seconds": 0.37565830000676215,
      "design_build_seconds": 0.35942810005508363,
      "reference_replay_seconds": 0.08611080003902316,
      "fit_seconds": 10.774887600098737,
      "scope_seconds": 11.686427099979483,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/shadowsocks/G2/i0/vless",
      "authenticated_input_seconds": 0.4303534999489784,
      "design_build_seconds": 0.4359114000108093,
      "reference_replay_seconds": 0.0874130999436602,
      "fit_seconds": 9.244960499927402,
      "scope_seconds": 10.288920199964195,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/shadowsocks/G2/i1/vless",
      "authenticated_input_seconds": 0.4546662999782711,
      "design_build_seconds": 0.4190150999929756,
      "reference_replay_seconds": 0.08093719999305904,
      "fit_seconds": 10.918911500019021,
      "scope_seconds": 11.959691500058398,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vless/G0/i0/trojan",
      "authenticated_input_seconds": 0.3861724999733269,
      "design_build_seconds": 0.49924369994550943,
      "reference_replay_seconds": 0.08032289997208863,
      "fit_seconds": 6.52371800004039,
      "scope_seconds": 7.57677689997945,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vless/G0/i1/trojan",
      "authenticated_input_seconds": 0.36584779992699623,
      "design_build_seconds": 0.44228640000801533,
      "reference_replay_seconds": 0.07458399992901832,
      "fit_seconds": 6.687759299995378,
      "scope_seconds": 7.659047900000587,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vless/G1/i0/trojan",
      "authenticated_input_seconds": 0.36348390008788556,
      "design_build_seconds": 0.4208309999667108,
      "reference_replay_seconds": 0.07644189998973161,
      "fit_seconds": 10.10765070002526,
      "scope_seconds": 11.058504400076345,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vless/G1/i1/trojan",
      "authenticated_input_seconds": 0.3669109999900684,
      "design_build_seconds": 0.36050129996147007,
      "reference_replay_seconds": 0.07454609998967499,
      "fit_seconds": 7.612797899986617,
      "scope_seconds": 8.502617499907501,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vless/G2/i0/trojan",
      "authenticated_input_seconds": 0.37177510000765324,
      "design_build_seconds": 0.34101930004544556,
      "reference_replay_seconds": 0.07512249995488673,
      "fit_seconds": 6.52618790010456,
      "scope_seconds": 7.405245200032368,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vless/G2/i1/trojan",
      "authenticated_input_seconds": 0.36908380000386387,
      "design_build_seconds": 0.48789160000160336,
      "reference_replay_seconds": 0.08385249995626509,
      "fit_seconds": 6.261687900056131,
      "scope_seconds": 7.294829800026491,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/trojan/G0/i0/vmess",
      "authenticated_input_seconds": 0.3621508999494836,
      "design_build_seconds": 0.3673336999490857,
      "reference_replay_seconds": 0.09246349998284131,
      "fit_seconds": 8.080099100014195,
      "scope_seconds": 8.992862099898048,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/trojan/G0/i1/vmess",
      "authenticated_input_seconds": 0.37924000003840774,
      "design_build_seconds": 0.4091554000042379,
      "reference_replay_seconds": 0.09465920005459338,
      "fit_seconds": 6.747251700027846,
      "scope_seconds": 7.717668600031175,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/trojan/G1/i0/vmess",
      "authenticated_input_seconds": 0.40916360006667674,
      "design_build_seconds": 0.442490299930796,
      "reference_replay_seconds": 0.08162369998171926,
      "fit_seconds": 5.266663199989125,
      "scope_seconds": 6.2905533000594005,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/trojan/G1/i1/vmess",
      "authenticated_input_seconds": 0.3581061000004411,
      "design_build_seconds": 0.3809679999249056,
      "reference_replay_seconds": 0.09024420008063316,
      "fit_seconds": 8.315468500019051,
      "scope_seconds": 9.237843699986115,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/trojan/G2/i0/vmess",
      "authenticated_input_seconds": 0.35975559998769313,
      "design_build_seconds": 0.35279969999101013,
      "reference_replay_seconds": 0.0814341000514105,
      "fit_seconds": 7.776531400042586,
      "scope_seconds": 8.665485400008038,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/trojan/G2/i1/vmess",
      "authenticated_input_seconds": 0.35708600003272295,
      "design_build_seconds": 0.36647020000964403,
      "reference_replay_seconds": 0.07864239998161793,
      "fit_seconds": 7.346932900021784,
      "scope_seconds": 8.240836500073783,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vmess/G0/i0/shadowsocks",
      "authenticated_input_seconds": 0.3501635000575334,
      "design_build_seconds": 0.37865199998486787,
      "reference_replay_seconds": 0.08424689993262291,
      "fit_seconds": 5.266207900014706,
      "scope_seconds": 6.170502800028771,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vmess/G0/i1/shadowsocks",
      "authenticated_input_seconds": 0.3540864000096917,
      "design_build_seconds": 0.4697409000946209,
      "reference_replay_seconds": 0.07704809994902462,
      "fit_seconds": 5.105021100025624,
      "scope_seconds": 6.0894570999080315,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vmess/G1/i0/shadowsocks",
      "authenticated_input_seconds": 0.35835300001781434,
      "design_build_seconds": 0.3795492999488488,
      "reference_replay_seconds": 0.08771850005723536,
      "fit_seconds": 5.313530900049955,
      "scope_seconds": 6.224535400047898,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vmess/G1/i1/shadowsocks",
      "authenticated_input_seconds": 0.374570699990727,
      "design_build_seconds": 0.45295230008196086,
      "reference_replay_seconds": 0.07345490006264299,
      "fit_seconds": 5.841459500021301,
      "scope_seconds": 6.832035200088285,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vmess/G2/i0/shadowsocks",
      "authenticated_input_seconds": 0.3731225000228733,
      "design_build_seconds": 0.46738120005466044,
      "reference_replay_seconds": 0.07774360000621527,
      "fit_seconds": 6.968167900107801,
      "scope_seconds": 7.978849999955855,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f3/vmess/G2/i1/shadowsocks",
      "authenticated_input_seconds": 0.4011656000511721,
      "design_build_seconds": 0.425974499899894,
      "reference_replay_seconds": 0.07878690003417432,
      "fit_seconds": 7.140287199988961,
      "scope_seconds": 8.134055700036697,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/shadowsocks/G0/i0/vless",
      "authenticated_input_seconds": 0.36138200003188103,
      "design_build_seconds": 0.4239073999924585,
      "reference_replay_seconds": 0.09236540005076677,
      "fit_seconds": 6.636416300083511,
      "scope_seconds": 7.603517100098543,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/shadowsocks/G0/i1/vless",
      "authenticated_input_seconds": 0.3968929999973625,
      "design_build_seconds": 0.42957310006022453,
      "reference_replay_seconds": 0.0822831999976188,
      "fit_seconds": 8.386869700043462,
      "scope_seconds": 9.387111700023524,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/shadowsocks/G1/i0/vless",
      "authenticated_input_seconds": 0.3642871000338346,
      "design_build_seconds": 0.3994609999936074,
      "reference_replay_seconds": 0.08624920004513115,
      "fit_seconds": 13.488173100049607,
      "scope_seconds": 14.430160699994303,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/shadowsocks/G1/i1/vless",
      "authenticated_input_seconds": 0.37684729997999966,
      "design_build_seconds": 0.48590780002996325,
      "reference_replay_seconds": 0.0902077000355348,
      "fit_seconds": 9.116405199980363,
      "scope_seconds": 10.157648099935614,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/shadowsocks/G2/i0/vless",
      "authenticated_input_seconds": 0.36388980003539473,
      "design_build_seconds": 0.39375599997583777,
      "reference_replay_seconds": 0.07945850002579391,
      "fit_seconds": 10.24908169999253,
      "scope_seconds": 11.18000920000486,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/shadowsocks/G2/i1/vless",
      "authenticated_input_seconds": 0.4168782999040559,
      "design_build_seconds": 0.35649999999441206,
      "reference_replay_seconds": 0.08848389994818717,
      "fit_seconds": 9.47190360003151,
      "scope_seconds": 10.42139309993945,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vless/G0/i0/trojan",
      "authenticated_input_seconds": 0.37867149990051985,
      "design_build_seconds": 0.3863361000549048,
      "reference_replay_seconds": 0.09057170001324266,
      "fit_seconds": 4.531191700021736,
      "scope_seconds": 5.477001899969764,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vless/G0/i1/trojan",
      "authenticated_input_seconds": 0.3846728999633342,
      "design_build_seconds": 0.3824368000496179,
      "reference_replay_seconds": 0.09141280001495034,
      "fit_seconds": 6.083094100002199,
      "scope_seconds": 7.032235200051218,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vless/G1/i0/trojan",
      "authenticated_input_seconds": 0.37625650002155453,
      "design_build_seconds": 0.3879461999749765,
      "reference_replay_seconds": 0.08040279999841005,
      "fit_seconds": 9.733098199940287,
      "scope_seconds": 10.672672600019723,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vless/G1/i1/trojan",
      "authenticated_input_seconds": 0.37334240006748587,
      "design_build_seconds": 0.3854431000072509,
      "reference_replay_seconds": 0.08710589993279427,
      "fit_seconds": 7.33570639998652,
      "scope_seconds": 8.275383000029251,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vless/G2/i0/trojan",
      "authenticated_input_seconds": 0.3863401999697089,
      "design_build_seconds": 0.4544212999753654,
      "reference_replay_seconds": 0.08302739995997399,
      "fit_seconds": 6.51619849994313,
      "scope_seconds": 7.529145500040613,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vless/G2/i1/trojan",
      "authenticated_input_seconds": 0.37402460002340376,
      "design_build_seconds": 0.40357170009519905,
      "reference_replay_seconds": 0.08781910000834614,
      "fit_seconds": 6.93072740000207,
      "scope_seconds": 7.888269099988975,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/trojan/G0/i0/vmess",
      "authenticated_input_seconds": 0.3820813000202179,
      "design_build_seconds": 0.3916525000240654,
      "reference_replay_seconds": 0.09016180003527552,
      "fit_seconds": 5.174514799960889,
      "scope_seconds": 6.130042499979027,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/trojan/G0/i1/vmess",
      "authenticated_input_seconds": 0.37532880005892366,
      "design_build_seconds": 0.381338799954392,
      "reference_replay_seconds": 0.0942520999815315,
      "fit_seconds": 5.867335899965838,
      "scope_seconds": 6.813315900042653,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/trojan/G1/i0/vmess",
      "authenticated_input_seconds": 0.37345700000878423,
      "design_build_seconds": 0.3829149999655783,
      "reference_replay_seconds": 0.08811159990727901,
      "fit_seconds": 7.287373899947852,
      "scope_seconds": 8.225122300093062,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/trojan/G1/i1/vmess",
      "authenticated_input_seconds": 0.37048799998592585,
      "design_build_seconds": 0.37346899998374283,
      "reference_replay_seconds": 0.09082779998425394,
      "fit_seconds": 10.68833330005873,
      "scope_seconds": 11.613799100043252,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/trojan/G2/i0/vmess",
      "authenticated_input_seconds": 0.4259382999734953,
      "design_build_seconds": 0.41661740001291037,
      "reference_replay_seconds": 0.09787039994262159,
      "fit_seconds": 7.493738899938762,
      "scope_seconds": 8.536869099945761,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/trojan/G2/i1/vmess",
      "authenticated_input_seconds": 0.3715059000533074,
      "design_build_seconds": 0.3727103000273928,
      "reference_replay_seconds": 0.07972689997404814,
      "fit_seconds": 6.458988300058991,
      "scope_seconds": 7.379416900104843,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vmess/G0/i0/shadowsocks",
      "authenticated_input_seconds": 0.385091400006786,
      "design_build_seconds": 0.3619503000518307,
      "reference_replay_seconds": 0.07824619999155402,
      "fit_seconds": 4.707597100059502,
      "scope_seconds": 5.623786200070754,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vmess/G0/i1/shadowsocks",
      "authenticated_input_seconds": 0.36007130006328225,
      "design_build_seconds": 0.3724743000930175,
      "reference_replay_seconds": 0.08264639996923506,
      "fit_seconds": 5.087401099968702,
      "scope_seconds": 6.000200300011784,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vmess/G1/i0/shadowsocks",
      "authenticated_input_seconds": 0.37191969994455576,
      "design_build_seconds": 0.37855520006269217,
      "reference_replay_seconds": 0.0881404000101611,
      "fit_seconds": 5.219715300016105,
      "scope_seconds": 6.147302399971522,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vmess/G1/i1/shadowsocks",
      "authenticated_input_seconds": 0.3651935999514535,
      "design_build_seconds": 0.3806761000305414,
      "reference_replay_seconds": 0.07835610001347959,
      "fit_seconds": 6.702173399971798,
      "scope_seconds": 7.621896199998446,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vmess/G2/i0/shadowsocks",
      "authenticated_input_seconds": 0.37746970006264746,
      "design_build_seconds": 0.38850859995000064,
      "reference_replay_seconds": 0.08336940000299364,
      "fit_seconds": 10.34942289988976,
      "scope_seconds": 11.28962080006022,
      "new_fits": 18,
      "old_references": 14
    },
    {
      "source_task_id": "source/f4/vmess/G2/i1/shadowsocks",
      "authenticated_input_seconds": 0.4205307000083849,
      "design_build_seconds": 0.45970050001051277,
      "reference_replay_seconds": 0.08907670003827661,
      "fit_seconds": 7.103846200043336,
      "scope_seconds": 8.162782900035381,
      "new_fits": 18,
      "old_references": 14
    }
  ]
}
```



统计独立重放：

```json
{
  "passed": true,
  "draws": 10000,
  "physical_max_error": 5.551115123125783e-16,
  "logical_max_error": 6.661338147750939e-16,
  "independent_count_cube": true,
  "independent_multiplicities": true,
  "point_summary_max_error": 1.1102230246251565e-16,
  "family_interval_max_error": 0.0
}
```



## 5. 全部方法结果



| arm | F1_U | F1_C | F1_all | accuracy_U | CE_U | Brier_U | CE_C | Brier_C | U_to_C | C_to_U |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P-O-F | 73.1212% | 80.5233% | 78.0559% | 67.0833% | 0.976959 | 0.467938 | 0.514003 | 0.239233 | 24.694444 | 8.416667 |
| P-W50-F | 73.1750% | 80.5498% | 78.0915% | 67.1181% | 0.978431 | 0.469276 | 0.513618 | 0.239030 | 24.694444 | 8.388889 |
| P-W0-F | 73.2139% | 80.5140% | 78.0806% | 67.1528% | 0.979049 | 0.469772 | 0.513636 | 0.239034 | 24.666667 | 8.361111 |
| P-T50-F | 73.1642% | 80.5093% | 78.0609% | 67.1181% | 0.978031 | 0.468978 | 0.513621 | 0.239027 | 24.694444 | 8.416667 |
| P-L | 75.3635% | 80.8532% | 79.0233% | 70.5208% | 0.947382 | 0.440654 | 0.533735 | 0.248347 | 21.750000 | 9.083333 |
| G-O-F | 72.1206% | 80.0735% | 77.4225% | 66.5278% | 0.908564 | 0.478174 | 0.553792 | 0.255894 | 24.055556 | 8.777778 |
| G-W50-F | 71.8668% | 80.0050% | 77.2922% | 66.1458% | 0.911040 | 0.480877 | 0.552055 | 0.254967 | 24.361111 | 8.694444 |
| G-W0-F | 72.1019% | 80.1195% | 77.4470% | 66.3889% | 0.911128 | 0.481644 | 0.551292 | 0.254553 | 24.166667 | 8.638889 |
| G-T50-F | 71.9598% | 79.9984% | 77.3189% | 66.2500% | 0.911130 | 0.480832 | 0.552217 | 0.255066 | 24.305556 | 8.694444 |
| G-L | 74.4644% | 79.8822% | 78.0763% | 70.7292% | 0.838904 | 0.428259 | 0.598875 | 0.275971 | 20.416667 | 10.500000 |
| RR-F | 78.5112% | 81.2124% | 80.3120% | 74.3403% | 0.883660 | 0.385339 | 0.535863 | 0.245156 | 19.361111 | 8.916667 |
| S-F | 78.1208% | 84.9400% | 82.6669% | 71.2153% | 0.920095 | 0.430086 | 0.396155 | 0.176549 | 22.416667 | 5.833333 |



F1先在每个query部署／遮蔽单元中池化任务事件的完整六类混淆，再部署与遮蔽等权；每个频率seed先得到完整指标再平均，不是概率集成。上表U_to_C等计数为部署／遮蔽单元及seed的平均事件数；实际逐seed事件数另见错误翻转和置信度附件。



![完整源内F1](figures/source-query-F1.png)



## 6. 部署、遮蔽、业务与seed



| arm | query_deployment | F1_U | F1_C | CE_U | Brier_U |
| --- | --- | --- | --- | --- | --- |
| P-O-F | shadowsocks | 72.3894% | 78.4688% | 0.979425 | 0.526564 |
| P-O-F | trojan | 74.4122% | 85.1124% | 0.781153 | 0.415997 |
| P-O-F | vless | 71.7855% | 74.8872% | 1.165998 | 0.492922 |
| P-O-F | vmess | 73.8975% | 83.6250% | 0.981261 | 0.436270 |
| P-W50-F | shadowsocks | 72.3894% | 78.5210% | 0.979101 | 0.526194 |
| P-W50-F | trojan | 74.4554% | 85.1538% | 0.784068 | 0.418054 |
| P-W50-F | vless | 71.9742% | 74.8877% | 1.166333 | 0.493101 |
| P-W50-F | vmess | 73.8810% | 83.6367% | 0.984222 | 0.439756 |
| P-W0-F | shadowsocks | 72.3894% | 78.5210% | 0.978862 | 0.525811 |
| P-W0-F | trojan | 74.7173% | 85.2286% | 0.785530 | 0.418875 |
| P-W0-F | vless | 71.8845% | 74.8628% | 1.166434 | 0.493100 |
| P-W0-F | vmess | 73.8645% | 83.4435% | 0.985369 | 0.441302 |
| P-T50-F | shadowsocks | 72.3894% | 78.4688% | 0.979313 | 0.526342 |
| P-T50-F | trojan | 74.4122% | 85.1162% | 0.783530 | 0.417640 |
| P-T50-F | vless | 71.9742% | 74.8877% | 1.166234 | 0.493095 |
| P-T50-F | vmess | 73.8810% | 83.5645% | 0.983045 | 0.438834 |
| P-L | shadowsocks | 72.3894% | 78.5210% | 0.974989 | 0.524431 |
| P-L | trojan | 78.2194% | 85.8921% | 0.743557 | 0.385999 |
| P-L | vless | 74.0402% | 75.0400% | 1.123059 | 0.454210 |
| P-L | vmess | 76.8050% | 83.9596% | 0.947925 | 0.397976 |
| G-O-F | shadowsocks | 70.4188% | 77.1021% | 0.953886 | 0.538037 |
| G-O-F | trojan | 71.3711% | 85.0119% | 0.841236 | 0.471960 |
| G-O-F | vless | 72.3714% | 75.0662% | 0.982080 | 0.459205 |
| G-O-F | vmess | 74.3209% | 83.1139% | 0.857052 | 0.443494 |
| G-W50-F | shadowsocks | 70.5275% | 77.1233% | 0.955963 | 0.539568 |
| G-W50-F | trojan | 70.8392% | 84.9103% | 0.844515 | 0.476211 |
| G-W50-F | vless | 72.2444% | 74.9987% | 0.982339 | 0.459702 |
| G-W50-F | vmess | 73.8560% | 82.9876% | 0.861341 | 0.448026 |
| G-W0-F | shadowsocks | 70.7022% | 77.2030% | 0.957116 | 0.540443 |
| G-W0-F | trojan | 71.2454% | 84.8641% | 0.843995 | 0.477220 |
| G-W0-F | vless | 72.3523% | 75.0207% | 0.982418 | 0.460068 |
| G-W0-F | vmess | 74.1077% | 83.3901% | 0.860985 | 0.448845 |
| G-T50-F | shadowsocks | 70.4732% | 77.1472% | 0.955776 | 0.539410 |
| G-T50-F | trojan | 70.8392% | 84.9059% | 0.844564 | 0.475906 |
| G-T50-F | vless | 72.3714% | 75.0662% | 0.982179 | 0.459611 |
| G-T50-F | vmess | 74.1556% | 82.8745% | 0.862002 | 0.448399 |
| G-L | shadowsocks | 73.3359% | 76.9731% | 0.876016 | 0.486294 |
| G-L | trojan | 72.5936% | 84.6722% | 0.775562 | 0.423727 |
| G-L | vless | 73.6353% | 74.8279% | 0.921148 | 0.414058 |
| G-L | vmess | 78.2928% | 83.0556% | 0.782892 | 0.388959 |
| RR-F | shadowsocks | 71.8906% | 76.9853% | 1.037978 | 0.506100 |
| RR-F | trojan | 83.5799% | 86.7554% | 0.654474 | 0.282836 |
| RR-F | vless | 78.9480% | 77.6442% | 0.980710 | 0.386251 |
| RR-F | vmess | 79.6263% | 83.4645% | 0.861477 | 0.366171 |
| S-F | shadowsocks | 71.3793% | 83.4382% | 1.176901 | 0.575743 |
| S-F | trojan | 84.0668% | 90.2599% | 0.617499 | 0.309014 |
| S-F | vless | 78.6736% | 79.9025% | 1.039383 | 0.421705 |
| S-F | vmess | 78.3634% | 86.1596% | 0.846596 | 0.413883 |



逐seed完整结果：



| arm | seed | F1_U | F1_C | CE_U | Brier_U |
| --- | --- | --- | --- | --- | --- |
| P-O-F | 2026102701 | 73.0329% | 80.4552% | 0.978269 | 0.470299 |
| P-O-F | 2026102702 | 73.1134% | 80.5366% | 0.973134 | 0.465009 |
| P-O-F | 2026102703 | 73.2172% | 80.5782% | 0.979475 | 0.468508 |
| P-W50-F | 2026102701 | 73.0653% | 80.5269% | 0.980551 | 0.472343 |
| P-W50-F | 2026102702 | 73.3146% | 80.5600% | 0.973829 | 0.465697 |
| P-W50-F | 2026102703 | 73.1451% | 80.5626% | 0.980914 | 0.469789 |
| P-W0-F | 2026102701 | 73.0902% | 80.5097% | 0.981746 | 0.473258 |
| P-W0-F | 2026102702 | 73.3269% | 80.5053% | 0.974015 | 0.465836 |
| P-W0-F | 2026102703 | 73.2247% | 80.5270% | 0.981385 | 0.470222 |
| P-T50-F | 2026102701 | 73.0329% | 80.4054% | 0.980050 | 0.471925 |
| P-T50-F | 2026102702 | 73.3146% | 80.5600% | 0.973467 | 0.465474 |
| P-T50-F | 2026102703 | 73.1451% | 80.5626% | 0.980574 | 0.469534 |
| P-L | 0 | 75.3635% | 80.8532% | 0.947382 | 0.440654 |
| G-O-F | 2026102701 | 71.8492% | 80.0419% | 0.913720 | 0.482706 |
| G-O-F | 2026102702 | 72.2559% | 80.0275% | 0.900389 | 0.472677 |
| G-O-F | 2026102703 | 72.2566% | 80.1512% | 0.911582 | 0.479139 |
| G-W50-F | 2026102701 | 71.4733% | 80.0154% | 0.917022 | 0.486117 |
| G-W50-F | 2026102702 | 71.9865% | 79.9107% | 0.901734 | 0.474542 |
| G-W50-F | 2026102703 | 72.1406% | 80.0888% | 0.914364 | 0.481972 |
| G-W0-F | 2026102701 | 71.6863% | 80.1395% | 0.917104 | 0.486945 |
| G-W0-F | 2026102702 | 72.3596% | 80.0678% | 0.901467 | 0.475075 |
| G-W0-F | 2026102703 | 72.2598% | 80.1512% | 0.914815 | 0.482912 |
| G-T50-F | 2026102701 | 71.6537% | 79.9604% | 0.917243 | 0.486128 |
| G-T50-F | 2026102702 | 72.1741% | 79.9754% | 0.901792 | 0.474448 |
| G-T50-F | 2026102703 | 72.0518% | 80.0595% | 0.914357 | 0.481918 |
| G-L | 0 | 74.4644% | 79.8822% | 0.838904 | 0.428259 |
| RR-F | 2026102701 | 78.5287% | 81.1863% | 0.883508 | 0.385212 |
| RR-F | 2026102702 | 78.5287% | 81.1863% | 0.883608 | 0.385306 |
| RR-F | 2026102703 | 78.4761% | 81.2645% | 0.883862 | 0.385500 |
| S-F | 2026102701 | 78.1604% | 84.9400% | 0.920239 | 0.430154 |
| S-F | 2026102702 | 78.0415% | 84.9400% | 0.919847 | 0.429997 |
| S-F | 2026102703 | 78.1604% | 84.9401% | 0.920199 | 0.430108 |



六业务分项分别保留U／C角色。正文列主候选与同材料原F、L和强post参照；其余全部方法见附件，不按得分筛选业务。



| arm | label_id | scope | F1 | accuracy | CE | Brier |
| --- | --- | --- | --- | --- | --- | --- |
| P-O-F | bing.com::search_results_view | C | 75.5602% | 71.3542% | 0.967506 | 0.433263 |
| P-O-F | bing.com::search_results_view | U | 70.5829% | 60.6250% | 1.107034 | 0.560895 |
| P-O-F | developer.mozilla.org::document_view | C | 66.9895% | 78.1250% | 0.600103 | 0.305566 |
| P-O-F | developer.mozilla.org::document_view | U | 55.9342% | 47.9167% | 1.464934 | 0.698373 |
| P-O-F | github.com::repository_view | C | 93.3291% | 93.9583% | 0.255991 | 0.105369 |
| P-O-F | github.com::repository_view | U | 91.5901% | 87.7083% | 0.393623 | 0.172991 |
| P-O-F | wikipedia.org::article_view | C | 69.4881% | 75.1042% | 0.752756 | 0.357234 |
| P-O-F | wikipedia.org::article_view | U | 57.8905% | 50.0000% | 1.806428 | 0.738510 |
| P-O-F | youtube.com::search_results_view | C | 85.3392% | 92.6042% | 0.257253 | 0.115942 |
| P-O-F | youtube.com::search_results_view | U | 87.7282% | 87.5000% | 0.291962 | 0.163830 |
| P-O-F | youtube.com::video_playback | C | 92.4340% | 93.2292% | 0.250407 | 0.118026 |
| P-O-F | youtube.com::video_playback | U | 75.0010% | 68.7500% | 0.797775 | 0.473032 |
| P-W50-F | bing.com::search_results_view | C | 75.7389% | 71.5625% | 0.966724 | 0.432936 |
| P-W50-F | bing.com::search_results_view | U | 70.5829% | 60.6250% | 1.107487 | 0.561513 |
| P-W50-F | developer.mozilla.org::document_view | C | 67.0507% | 78.2292% | 0.599183 | 0.304844 |
| P-W50-F | developer.mozilla.org::document_view | U | 56.1323% | 48.1250% | 1.464668 | 0.699769 |
| P-W50-F | github.com::repository_view | C | 93.3308% | 93.9583% | 0.255908 | 0.105428 |
| P-W50-F | github.com::repository_view | U | 91.7094% | 87.9167% | 0.394066 | 0.173234 |
| P-W50-F | wikipedia.org::article_view | C | 69.5131% | 75.1042% | 0.752415 | 0.356992 |
| P-W50-F | wikipedia.org::article_view | U | 57.8113% | 49.7917% | 1.811182 | 0.742064 |
| P-W50-F | youtube.com::search_results_view | C | 85.2856% | 92.6042% | 0.257034 | 0.115835 |
| P-W50-F | youtube.com::search_results_view | U | 87.8131% | 87.5000% | 0.293192 | 0.164579 |
| P-W50-F | youtube.com::video_playback | C | 92.3798% | 93.1250% | 0.250443 | 0.118148 |
| P-W50-F | youtube.com::video_playback | U | 75.0010% | 68.7500% | 0.799993 | 0.474499 |
| P-L | bing.com::search_results_view | C | 75.8578% | 70.9375% | 0.988648 | 0.437694 |
| P-L | bing.com::search_results_view | U | 72.9505% | 63.7500% | 1.087128 | 0.543562 |
| P-L | developer.mozilla.org::document_view | C | 67.0230% | 76.8750% | 0.638704 | 0.326934 |
| P-L | developer.mozilla.org::document_view | U | 61.9484% | 55.6250% | 1.432906 | 0.648798 |
| P-L | github.com::repository_view | C | 93.0099% | 93.4375% | 0.269764 | 0.112564 |
| P-L | github.com::repository_view | U | 91.4708% | 87.5000% | 0.397268 | 0.172975 |
| P-L | wikipedia.org::article_view | C | 70.3653% | 75.0000% | 0.780988 | 0.370365 |
| P-L | wikipedia.org::article_view | U | 60.2093% | 55.0000% | 1.745020 | 0.684583 |
| P-L | youtube.com::search_results_view | C | 86.0059% | 92.5000% | 0.270877 | 0.123361 |
| P-L | youtube.com::search_results_view | U | 89.4855% | 90.6250% | 0.254733 | 0.141092 |
| P-L | youtube.com::video_playback | C | 92.8573% | 92.8125% | 0.253431 | 0.119162 |
| P-L | youtube.com::video_playback | U | 76.1165% | 70.6250% | 0.767240 | 0.452912 |
| S-F | bing.com::search_results_view | C | 83.6695% | 82.1875% | 0.578668 | 0.276277 |
| S-F | bing.com::search_results_view | U | 80.7452% | 73.1250% | 0.967571 | 0.441479 |
| S-F | developer.mozilla.org::document_view | C | 72.8211% | 82.1875% | 0.552658 | 0.273113 |
| S-F | developer.mozilla.org::document_view | U | 59.4032% | 48.1250% | 1.502608 | 0.712674 |
| S-F | github.com::repository_view | C | 94.3243% | 93.7500% | 0.341339 | 0.110926 |
| S-F | github.com::repository_view | U | 91.1328% | 86.6667% | 0.575598 | 0.240007 |
| S-F | wikipedia.org::article_view | C | 76.7519% | 82.5000% | 0.632168 | 0.277414 |
| S-F | wikipedia.org::article_view | U | 64.5258% | 54.3750% | 1.607597 | 0.710387 |
| S-F | youtube.com::search_results_view | C | 89.5791% | 96.5625% | 0.123771 | 0.056956 |
| S-F | youtube.com::search_results_view | U | 88.3992% | 86.2500% | 0.317234 | 0.166000 |
| S-F | youtube.com::video_playback | C | 92.4943% | 96.5625% | 0.148326 | 0.064612 |
| S-F | youtube.com::video_playback | U | 84.5184% | 78.7500% | 0.549963 | 0.309971 |



## 7. 错误修复、新增错误与U→C



| reference | candidate_seed | scope | both_correct | repaired | new_error | both_wrong | new_U_to_C | repaired_U_to_C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P-O-F | 2026102701 | C | 1612 | 3 | 1 | 304 | 0 | 0 |
| P-O-F | 2026102701 | U | 643 | 0 | 0 | 317 | 0 | 0 |
| P-O-F | 2026102702 | C | 1614 | 0 | 0 | 306 | 0 | 0 |
| P-O-F | 2026102702 | U | 644 | 2 | 0 | 314 | 0 | 2 |
| P-O-F | 2026102703 | C | 1614 | 1 | 1 | 304 | 0 | 0 |
| P-O-F | 2026102703 | U | 644 | 0 | 1 | 315 | 1 | 0 |
| P-T50-F | 2026102701 | C | 1611 | 4 | 1 | 304 | 0 | 0 |
| P-T50-F | 2026102701 | U | 643 | 0 | 0 | 317 | 0 | 0 |
| P-T50-F | 2026102702 | C | 1614 | 0 | 0 | 306 | 0 | 0 |
| P-T50-F | 2026102702 | U | 646 | 0 | 0 | 314 | 0 | 0 |
| P-T50-F | 2026102703 | C | 1615 | 0 | 0 | 305 | 0 | 0 |
| P-T50-F | 2026102703 | U | 644 | 0 | 0 | 316 | 0 | 0 |
| G-W50-F | 2026102701 | C | 1549 | 66 | 54 | 251 | 0 | 0 |
| G-W50-F | 2026102701 | U | 577 | 66 | 53 | 264 | 52 | 56 |
| G-W50-F | 2026102702 | C | 1546 | 68 | 50 | 256 | 0 | 0 |
| G-W50-F | 2026102702 | U | 582 | 64 | 56 | 258 | 55 | 54 |
| G-W50-F | 2026102703 | C | 1553 | 62 | 49 | 256 | 0 | 0 |
| G-W50-F | 2026102703 | U | 584 | 60 | 53 | 263 | 52 | 51 |
| P-L | 2026102701 | C | 1604 | 11 | 1 | 304 | 0 | 0 |
| P-L | 2026102701 | U | 643 | 0 | 34 | 283 | 34 | 0 |
| P-L | 2026102702 | C | 1605 | 9 | 0 | 306 | 0 | 0 |
| P-L | 2026102702 | U | 645 | 1 | 32 | 282 | 32 | 1 |
| P-L | 2026102703 | C | 1604 | 11 | 1 | 304 | 0 | 0 |
| P-L | 2026102703 | U | 643 | 1 | 34 | 282 | 34 | 1 |
| S-F | 2026102701 | C | 1558 | 57 | 150 | 155 | 0 | 0 |
| S-F | 2026102701 | U | 578 | 65 | 106 | 211 | 94 | 64 |
| S-F | 2026102702 | C | 1557 | 57 | 151 | 155 | 0 | 0 |
| S-F | 2026102702 | U | 580 | 66 | 103 | 211 | 91 | 64 |
| S-F | 2026102703 | C | 1558 | 57 | 150 | 155 | 0 | 0 |
| S-F | 2026102703 | U | 578 | 66 | 106 | 210 | 94 | 65 |



每个seed、每比较为2880任务查询事件，其中U960、C1920。它们在内容、部署和任务之间有重复暴露，不能当作2880个独立访问。四格完整保留，错误类之间的翻转另外登记。



![U错误翻转](figures/U-error-repairs-and-additions.png)



## 8. 概率质量与谱支路实际使用



| arm | outcome | CE | Brier | confidence | true_probability | true_margin | linear_margin | Fourier_margin | Fourier_RMS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P-O-F | all | 0.976959 | 0.467938 | 0.804590 | 0.628004 | 1.211876 | 1.738669 | -0.526793 | 0.243992 |
| P-O-F | correct | 0.192939 | 0.082913 | 0.841525 | 0.841525 | 2.897588 | 3.407194 | -0.509606 | 0.239242 |
| P-O-F | wrong | 2.574792 | 1.252613 | 0.729317 | 0.192852 | -2.223591 | -1.661769 | -0.561823 | 0.253672 |
| P-W50-F | all | 0.978431 | 0.469276 | 0.803810 | 0.626888 | 1.204295 | 1.743662 | -0.539367 | 0.249777 |
| P-W50-F | correct | 0.195152 | 0.084382 | 0.840000 | 0.840000 | 2.885314 | 3.405646 | -0.520332 | 0.244555 |
| P-W50-F | wrong | 2.577272 | 1.254916 | 0.729934 | 0.191885 | -2.227057 | -1.648816 | -0.578241 | 0.260437 |
| P-W0-F | all | 0.979049 | 0.469772 | 0.803340 | 0.626416 | 1.201209 | 1.744343 | -0.543134 | 0.251490 |
| P-W0-F | correct | 0.196329 | 0.085222 | 0.839192 | 0.839192 | 2.879083 | 3.402020 | -0.522937 | 0.245962 |
| P-W0-F | wrong | 2.579268 | 1.255944 | 0.730039 | 0.191414 | -2.229121 | -1.644689 | -0.584432 | 0.262790 |
| P-T50-F | all | 0.978031 | 0.468978 | 0.803934 | 0.627090 | 1.205903 | 1.743465 | -0.537562 | 0.249084 |
| P-T50-F | correct | 0.194786 | 0.084117 | 0.840239 | 0.840239 | 2.887392 | 3.405745 | -0.518354 | 0.243750 |
| P-T50-F | wrong | 2.576801 | 1.254549 | 0.729823 | 0.192011 | -2.226409 | -1.649619 | -0.576790 | 0.259975 |
| P-L | all | 0.947382 | 0.440654 | 0.816727 | 0.649719 | 1.402449 | 1.402449 | 0.000000 | 0.000000 |
| P-L | correct | 0.188588 | 0.083298 | 0.846116 | 0.846116 | 3.007478 | 3.007478 | 0.000000 | 0.000000 |
| P-L | wrong | 2.762591 | 1.295530 | 0.746420 | 0.179893 | -2.437143 | -2.437143 | 0.000000 | 0.000000 |
| G-O-F | all | 0.908564 | 0.478174 | 0.811308 | 0.627498 | 1.767316 | 2.627629 | -0.860313 | 0.406976 |
| G-O-F | correct | 0.183756 | 0.080241 | 0.850525 | 0.850525 | 3.664758 | 4.485604 | -0.820846 | 0.390093 |
| G-O-F | wrong | 2.349247 | 1.269107 | 0.733356 | 0.184206 | -2.004172 | -1.065426 | -0.938746 | 0.440517 |
| G-W50-F | all | 0.911040 | 0.480877 | 0.810406 | 0.625480 | 1.752883 | 2.635229 | -0.882346 | 0.418020 |
| G-W50-F | correct | 0.183491 | 0.079719 | 0.850627 | 0.850627 | 3.666034 | 4.501170 | -0.835136 | 0.399400 |
| G-W50-F | wrong | 2.332702 | 1.264712 | 0.731823 | 0.185559 | -1.985388 | -1.010905 | -0.974483 | 0.454350 |
| G-W0-F | all | 0.911128 | 0.481644 | 0.810103 | 0.624821 | 1.747815 | 2.635680 | -0.887866 | 0.420820 |
| G-W0-F | correct | 0.186613 | 0.081837 | 0.848520 | 0.848520 | 3.644502 | 4.485749 | -0.841246 | 0.402760 |
| G-W0-F | wrong | 2.342314 | 1.271369 | 0.734212 | 0.182951 | -1.998827 | -1.018941 | -0.979885 | 0.456452 |
| G-T50-F | all | 0.911130 | 0.480832 | 0.810507 | 0.625524 | 1.753059 | 2.635208 | -0.882148 | 0.417954 |
| G-T50-F | correct | 0.184443 | 0.080331 | 0.850050 | 0.850050 | 3.660916 | 4.496652 | -0.835736 | 0.399599 |
| G-T50-F | wrong | 2.337706 | 1.267024 | 0.732871 | 0.184767 | -1.992273 | -1.019162 | -0.973111 | 0.453945 |
| G-L | all | 0.838904 | 0.428259 | 0.830192 | 0.664509 | 2.146233 | 2.146233 | 0.000000 | 0.000000 |
| G-L | correct | 0.163258 | 0.070669 | 0.866176 | 0.866176 | 3.920730 | 3.920730 | 0.000000 | 0.000000 |
| G-L | wrong | 2.471516 | 1.292329 | 0.743243 | 0.177207 | -2.141610 | -2.141610 | 0.000000 | 0.000000 |
| RR-F | all | 0.883660 | 0.385339 | 0.848985 | 0.698770 | 1.905585 | 1.919296 | -0.013711 | 0.019726 |
| RR-F | correct | 0.141864 | 0.057973 | 0.881756 | 0.881756 | 3.499439 | 3.511241 | -0.011802 | 0.019320 |
| RR-F | wrong | 3.032766 | 1.333773 | 0.754044 | 0.168628 | -2.712066 | -2.692824 | -0.019243 | 0.020903 |
| S-F | all | 0.920095 | 0.430086 | 0.829931 | 0.664091 | 1.619718 | 1.634786 | -0.015068 | 0.020911 |
| S-F | correct | 0.161740 | 0.069348 | 0.867251 | 0.867251 | 3.266575 | 3.277789 | -0.011214 | 0.020761 |
| S-F | wrong | 2.796320 | 1.322578 | 0.737599 | 0.161459 | -2.454716 | -2.430111 | -0.024605 | 0.021281 |



margin的竞争类是当前完整模型中分数最高的错误类；在线性与谱分量之间使用同一个竞争类，二者相加重放完整margin。能量同时保留线性、谱与交叉项，不把分支RMS当作新增信息量或错误责任比例。



![谱支路使用](figures/query-Fourier-usage.png)



## 9. C业务实践代价



| reference | scope | query_deployment | delta_F1_C_pp | allowed_loss_pp | passed |
| --- | --- | --- | --- | --- | --- |
| P-O-F | overall | all | 0.026465 | 1.000000 | 是 |
| P-O-F | deployment | shadowsocks | 0.052256 | 2.000000 | 是 |
| P-O-F | deployment | vless | 0.000459 | 2.000000 | 是 |
| P-O-F | deployment | trojan | 0.041478 | 2.000000 | 是 |
| P-O-F | deployment | vmess | 0.011665 | 2.000000 | 是 |
| S-F | overall | all | -4.390231 | 1.000000 | 否 |
| S-F | deployment | shadowsocks | -4.917193 | 2.000000 | 否 |
| S-F | deployment | vless | -5.014760 | 2.000000 | 否 |
| S-F | deployment | trojan | -5.106071 | 2.000000 | 否 |
| S-F | deployment | vmess | -2.522901 | 2.000000 | 否 |



相对S-F的总体1个百分点／各部署2个百分点实践筛查：未全部通过；相对P-O-F：通过。这是完整结果的用途筛查，没有用于取消先导、内部任务或某个困难部署。



## 10. 统计口径与结论范围



五比较共同使用10000次按六业务分层的18内容簇bootstrap，seed2026102901；每业务3个query内容。每个内容的全部部署、重复、任务暴露和seed共享重采样，单项双侧99%区间采用Bonferroni名义家族错误率5%口径。区间条件于这些已拟合模型，不是独立重训练或外部数据验证。



本轮是完整源内真实post迁移评价，不是60角色实际H评价。原18个query内容在历史研究中已经反复使用；新增封存保证本轮拟合权限与执行次序，不把历史研究变成首次盲测。



若W50只优于O而未优于T50，应收紧为幅度／有效正则相关修复；若未超过L，就不能宣称新增谱分支已建立迁移优势。相对Group的差异决定精确对应归因，不能由大父内占比替代。即使W50有效，也不直接证明在必要可行域中缩放连接残差会得到相同收益。



## 11. CUDA、活动时间与预算



以下活动时间为报告开始前快照，尚不包含本文生成和最终封存尾部；最终累计以本轮`completion.json`及预算台账为准。累计硬上限3小时、保守预计门2.4小时，包含30分钟工程先导。



预算快照：

```json
{
  "activity_seconds": 1339.9487353999866,
  "hard_seconds": 10800.0,
  "gate_seconds": 8640.0,
  "pilot_limit_seconds": 1800.0
}
```



CUDA记录：

```json
{
  "samples": 1177,
  "mean_utilization_percent": 36.12744265080714,
  "max_utilization_percent": 73.0,
  "max_device_memory_MiB": 7426.0,
  "torch_peak_allocated_MiB": 5346.18212890625,
  "torch_peak_reserved_MiB": 5648.0
}
```



分项计时与设计验收：

```json
{
  "design_rows": 5760,
  "new_fits": 2160,
  "reused_references": 1680,
  "source_tasks": 120,
  "fit_seconds": 883.5595168001018,
  "design_seconds": 49.48894530069083,
  "reference_replay_seconds": 9.958705499651842,
  "design_diagnostics": "outputs/within-parent-spectral-intervention-wvi1/run-01/training-diagnostics/geometry.parquet",
  "frozen_projection": "outputs/within-parent-spectral-intervention-wvi1/run-01/training-diagnostics/old-F-projection.parquet"
}
```



## 12. 文件与复核入口



- `tables/primary-family.csv`：五项99%家族区间。
- `tables/overall-metrics.csv`、`deployment-metrics.csv`、`seed-metrics.csv`、`business-metrics.csv`：完整分项。
- `tables/error-flip-summary.csv`、`error-flip-business.csv`、`error-flip-deployment.csv`：四格及错误来源。
- `tables/confidence-and-branches-summary.csv`与`C-cost.csv`：概率、分支使用和代价。
- 输出目录`statistics/confusion-matrices.parquet`：全部部署／遮蔽／物理模型的完整六类混淆。
- 输出目录`statistics/error-flips.parquet`：43200行逐事件配对翻转。
- `statistics/independent-replay.json`及四份npy：计数矩、共享重采样与CPU/CUDA重放。



继承的来源限制原样保留：

```json
[
  "CC1 source global model receipt binds rules contract but has no inherited enclosing digest",
  "CC1 source-pre-flow and pool sidecar enclosing digests not in later PSD1 inventory; direct producer expected payload digests retained; new scope/schema checks required"
]
```
