# MFP1：固定关联材料、局部读出与后训练政策——完整源内实验报告

本报告覆盖完整120个合法源内任务。**它是包含有限正则选择的开发评价，不是60角色实际H评价。**本轮未读取实际H、query-pre或目标U训练数值；CC1生成器、native M8和全部旧结果保持。

## 1. 研究问题与实验设计

检验在当前L-P充分真实训练背景及small生成质量下，固定post门控的局部判别读出，是否提供同材料LR、同容量强post及Group管线不能替代的业务用途；同时检查材料政策与读出的交互。不是重新训练漂移生成器，也不是首次尝试非线性分类。

四风险为S（原强post）、P0（uniform L-P）、PW（冻结MUR父权重政策）及GW（自身Group材料及其冻结政策）。PW/GW方向及父质量规则不随新读出重搜。生成槽、标签、行顺序、类别质量与M8整体性保持；tau=0，不加入KL。

## 2. 数据、分类单位与隔离

源队列由SS、VLESS、Trojan、VMess的六业务构成。120任务对应5折×4排除目标部署×3遮蔽×2inner。每任务两源144次真实训练访问、伪目标C48次；query24次，含U8/C16。全部query去重支持18内容、288次访问，单个metric seed有2880条角色事件。

同内容的各部署、重复、两侧、内部连接及M8整体分折。分类单位是父访问，IP、端口、SNI、URL文本和协议身份不进入数值分类输入。role_target表示实际排除部署，query_deployment表示本轮真实query来源，二者分别认证，结果按后者报告。

## 3. 模型、材料与选择配置

输入为Z167-POS=H96+T11+Q60-POS。共享167维主路完整更新；POST-Q4来自每行实际输入视图的登记四坐标，真实X/T参考拟合固定K≤4软门控。门控对比×[1;T11]产生最多36维局部块，经真实参考中心化及有限秩白化后得到psi。

`logits(x)=W x+V psi(x)+b`。目标为`sum(mass*CE)+.0025||W||²+eta||V||²`，bias不惩罚。eta=.0025×kappa，kappa∈{1,10,100}，另有OFF精确LR参照。三个固定门控seed为2026110101/02/03；全部完成，既不选最好seed，也不平均概率形成集成。

数值政策为CUDA float64、可逆预条件化、最多1024步LBFGS及32步Newton收尾；max_iter4000、max_eval20000。原W/V/b梯度≤1e−5，独立目标和梯度重放误差<1e−10。

每风险臂在20个(outer fold,实际排除部署)政策组分别选择正则；每组只使用自身六个合法META任务。选择标准为三seed完整六类CE平均、池化两个inner、三个mask等权。并列容差1e−12，优先OFF、100、10、1。所有臂获得同一库和选择预算。OFF包含在库中，所以开发CE不升具有构造性，不能单独证明泛化增益。

## 4. 具体执行步骤与完成规模

1. 认证既有训练风险、MUR政策、尺度及OFF端点，保留所有旧停止记录。
2. 完成固定门控、低秩退化、原坐标数值、CUDA并发及预算先导。
3. 认证复用兼容先导，只补其余固定候选；全部模型封存后才进行source-query post前向。
4. 封存全部原始logits，再开放合法query标签；统一评分、有限选参及源内解释。
5. 导出固定kappa、选后管线、seed范围、混淆矩阵、部署／业务分项及错误翻转。

科学候选4320个LOCAL头，OFF参考480个逻辑端点，总计4800个逻辑端点、115200条逻辑预测。物理新拟合、复用和代数别名应以工程台账分别计数，不能将逻辑端点数当成新增训练数或独立样本数。

### 工程、CUDA与预算台账

```json
{
  "local_candidates": 4320,
  "OFF_logical_endpoints": 480,
  "new_fits": 4176,
  "reused_pilot": 144,
  "zero_rank_aliases": 0,
  "reused_scientific_candidates": 144,
  "original_pilot_candidates": 72,
  "prior_full_scientific_fits": 72,
  "inherited_activity_seconds": 6499.5525460243225,
  "activity_before_scoring": 32076.39457297325,
  "hard_seconds": 54000.0,
  "forecast_gate_seconds": 43200.0,
  "forecast_mode": "warning_only",
  "H_reads": 0,
  "query_pre_reads": 0,
  "target_U_training_numeric_reads": 0,
  "scope_timings": [
    {
      "scope_id": "source/f0/shadowsocks/G0/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 1.7726753000169992,
      "basis_seconds": 0.044582699658349156,
      "fit_wall_seconds": 0.7323802998289466,
      "total_seconds": 2.7808514998760074,
      "new_fit_count": 0,
      "pilot_reused": 36,
      "optimizer_seconds_sum": 0
    },
    {
      "scope_id": "source/f0/trojan/G0/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7213560999371111,
      "basis_seconds": 0.029274699976667762,
      "fit_wall_seconds": 0.7402737999800593,
      "total_seconds": 1.6049271998926997,
      "new_fit_count": 0,
      "pilot_reused": 36,
      "optimizer_seconds_sum": 0
    },
    {
      "scope_id": "source/f0/vless/G0/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.8098027999512851,
      "basis_seconds": 0.03173479996621609,
      "fit_wall_seconds": 0.6434742000419647,
      "total_seconds": 1.6013235000427812,
      "new_fit_count": 0,
      "pilot_reused": 36,
      "optimizer_seconds_sum": 0
    },
    {
      "scope_id": "source/f0/vmess/G0/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7243392001837492,
      "basis_seconds": 0.0304364999756217,
      "fit_wall_seconds": 0.6720292000100017,
      "total_seconds": 1.5416791001334786,
      "new_fit_count": 0,
      "pilot_reused": 36,
      "optimizer_seconds_sum": 0
    },
    {
      "scope_id": "source/f0/shadowsocks/G0/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7370359001215547,
      "basis_seconds": 0.2706995999906212,
      "fit_wall_seconds": 131.69638200011104,
      "total_seconds": 132.85029560001567,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 520.5671117999591
    },
    {
      "scope_id": "source/f0/shadowsocks/G1/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.6962921000085771,
      "basis_seconds": 0.16933730011805892,
      "fit_wall_seconds": 179.01334339985624,
      "total_seconds": 180.00154309999198,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 693.5445281993598
    },
    {
      "scope_id": "source/f0/shadowsocks/G1/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.692833999870345,
      "basis_seconds": 0.16188439982943237,
      "fit_wall_seconds": 349.8211618999485,
      "total_seconds": 350.787657499779,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1341.3024688002188
    },
    {
      "scope_id": "source/f0/shadowsocks/G2/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.8011225999798626,
      "basis_seconds": 0.1372534001711756,
      "fit_wall_seconds": 344.4102484998293,
      "total_seconds": 345.45959069998935,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1340.6484444993548
    },
    {
      "scope_id": "source/f0/shadowsocks/G2/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7072231001220644,
      "basis_seconds": 0.143876499729231,
      "fit_wall_seconds": 457.76152920001186,
      "total_seconds": 458.7341056999285,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1789.6822122000158
    },
    {
      "scope_id": "source/f0/trojan/G0/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.6959539998788387,
      "basis_seconds": 0.19696520012803376,
      "fit_wall_seconds": 66.37633030000143,
      "total_seconds": 67.37874489999376,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 258.062341700308
    },
    {
      "scope_id": "source/f0/trojan/G1/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7122591999359429,
      "basis_seconds": 0.15579150011762977,
      "fit_wall_seconds": 90.82460160017945,
      "total_seconds": 91.808075199835,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 358.07091240026057
    },
    {
      "scope_id": "source/f0/trojan/G1/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7178225999232382,
      "basis_seconds": 0.2577638002112508,
      "fit_wall_seconds": 126.85240199998952,
      "total_seconds": 127.96725109987892,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 487.24000049964525
    },
    {
      "scope_id": "source/f0/trojan/G2/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.6989947000984102,
      "basis_seconds": 0.15754769975319505,
      "fit_wall_seconds": 231.28679869999178,
      "total_seconds": 232.25502349995077,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 903.9205493000336
    },
    {
      "scope_id": "source/f0/trojan/G2/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.6874325000680983,
      "basis_seconds": 0.1383836001623422,
      "fit_wall_seconds": 78.33048669993877,
      "total_seconds": 79.2725170000922,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 301.65731970011257
    },
    {
      "scope_id": "source/f0/vless/G0/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.8357645999640226,
      "basis_seconds": 0.162098600063473,
      "fit_wall_seconds": 39.68725210009143,
      "total_seconds": 40.797669500112534,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 150.13567210012116
    },
    {
      "scope_id": "source/f0/vless/G1/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7064678000751883,
      "basis_seconds": 0.15683919982984662,
      "fit_wall_seconds": 135.33495839987881,
      "total_seconds": 136.31976979994215,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 489.94177239970304
    },
    {
      "scope_id": "source/f0/vless/G1/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.777730599977076,
      "basis_seconds": 0.24188959994353354,
      "fit_wall_seconds": 138.75247019995004,
      "total_seconds": 139.9122816999443,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 547.1792896001134
    },
    {
      "scope_id": "source/f0/vless/G2/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7780573000200093,
      "basis_seconds": 0.25116890016943216,
      "fit_wall_seconds": 63.66065840004012,
      "total_seconds": 64.83663580007851,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 245.9853331996128
    },
    {
      "scope_id": "source/f0/vless/G2/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7651257000397891,
      "basis_seconds": 0.23534739995375276,
      "fit_wall_seconds": 86.83669380005449,
      "total_seconds": 87.9754355000332,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 338.8236440005712
    },
    {
      "scope_id": "source/f0/vmess/G0/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7217931000050157,
      "basis_seconds": 0.21366199990734458,
      "fit_wall_seconds": 493.2473500999622,
      "total_seconds": 494.3221810001414,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1925.425196800381
    },
    {
      "scope_id": "source/f0/vmess/G1/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.5591227000113577,
      "basis_seconds": 0.13310029986314476,
      "fit_wall_seconds": 127.09270319994539,
      "total_seconds": 127.87922980007716,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 493.416814699769
    },
    {
      "scope_id": "source/f0/vmess/G1/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7490006000734866,
      "basis_seconds": 0.29191969987004995,
      "fit_wall_seconds": 179.88238850003108,
      "total_seconds": 181.06208719988354,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 663.3538392002229
    },
    {
      "scope_id": "source/f0/vmess/G2/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7194920999463648,
      "basis_seconds": 0.2565758000127971,
      "fit_wall_seconds": 116.59273179993033,
      "total_seconds": 117.71956260013394,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 457.954163600225
    },
    {
      "scope_id": "source/f0/vmess/G2/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7074698999058455,
      "basis_seconds": 0.2720389999449253,
      "fit_wall_seconds": 114.33088340004906,
      "total_seconds": 115.44714930001646,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 451.25727359973826
    },
    {
      "scope_id": "source/f1/shadowsocks/G0/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7390556000173092,
      "basis_seconds": 0.1916775000281632,
      "fit_wall_seconds": 291.97902110009454,
      "total_seconds": 293.044109800132,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1084.2670836993493
    },
    {
      "scope_id": "source/f1/shadowsocks/G0/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7689682000782341,
      "basis_seconds": 0.20936400000937283,
      "fit_wall_seconds": 349.91951300017536,
      "total_seconds": 351.0382552999072,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1323.3799152001739
    },
    {
      "scope_id": "source/f1/shadowsocks/G1/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7577711998019367,
      "basis_seconds": 0.21125249983742833,
      "fit_wall_seconds": 156.3049695000518,
      "total_seconds": 157.41669920017011,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 613.2204811004922
    },
    {
      "scope_id": "source/f1/shadowsocks/G1/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.8186313000041991,
      "basis_seconds": 0.25762459984980524,
      "fit_wall_seconds": 368.7718330998905,
      "total_seconds": 369.9935133000836,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1424.2988001003396
    },
    {
      "scope_id": "source/f1/shadowsocks/G2/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7829985001590103,
      "basis_seconds": 0.26115469983778894,
      "fit_wall_seconds": 269.23063799995,
      "total_seconds": 270.41491639986634,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 969.9535265993327
    },
    {
      "scope_id": "source/f1/shadowsocks/G2/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7505713000427932,
      "basis_seconds": 0.17805240000598133,
      "fit_wall_seconds": 476.0657794000581,
      "total_seconds": 477.12933410005644,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1842.4086079003755
    },
    {
      "scope_id": "source/f1/trojan/G0/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.76749960007146,
      "basis_seconds": 0.18195650028064847,
      "fit_wall_seconds": 57.470193000044674,
      "total_seconds": 58.554148899856955,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 224.40726949973032
    },
    {
      "scope_id": "source/f1/trojan/G0/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7728752000257373,
      "basis_seconds": 0.2622402000706643,
      "fit_wall_seconds": 276.33339260006323,
      "total_seconds": 277.5133523000404,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1095.2396258006338
    },
    {
      "scope_id": "source/f1/trojan/G1/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7465089000761509,
      "basis_seconds": 0.1762377000413835,
      "fit_wall_seconds": 112.80790630006231,
      "total_seconds": 113.86126470007002,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 389.21344040031545
    },
    {
      "scope_id": "source/f1/trojan/G1/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7904948000796139,
      "basis_seconds": 0.2740102002862841,
      "fit_wall_seconds": 178.14616049989127,
      "total_seconds": 179.3566447000485,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 671.3990418007597
    },
    {
      "scope_id": "source/f1/trojan/G2/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7847269000485539,
      "basis_seconds": 0.26342139998450875,
      "fit_wall_seconds": 293.2781497000251,
      "total_seconds": 294.47352999984287,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1097.6222956003621
    },
    {
      "scope_id": "source/f1/trojan/G2/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7465148000046611,
      "basis_seconds": 0.25309039978310466,
      "fit_wall_seconds": 283.15123270009644,
      "total_seconds": 284.29837760003284,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1115.2016321003903
    },
    {
      "scope_id": "source/f1/vless/G0/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7873266998212785,
      "basis_seconds": 0.23293529986403883,
      "fit_wall_seconds": 67.85359230008908,
      "total_seconds": 69.02032690006308,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 267.70520970015787
    },
    {
      "scope_id": "source/f1/vless/G0/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7791023999452591,
      "basis_seconds": 0.21890390012413263,
      "fit_wall_seconds": 99.68480059993453,
      "total_seconds": 100.81422670022584,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 392.73127250070684
    },
    {
      "scope_id": "source/f1/vless/G1/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7908330000936985,
      "basis_seconds": 0.25735019985586405,
      "fit_wall_seconds": 190.23798179998994,
      "total_seconds": 191.4249627001118,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 720.4169490998611
    },
    {
      "scope_id": "source/f1/vless/G1/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.783756900113076,
      "basis_seconds": 0.2827667996753007,
      "fit_wall_seconds": 336.9663295999635,
      "total_seconds": 338.17438709991984,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1310.5193389987107
    },
    {
      "scope_id": "source/f1/vless/G2/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.8082539001479745,
      "basis_seconds": 0.3055781996808946,
      "fit_wall_seconds": 106.06766679999419,
      "total_seconds": 107.3568593999371,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 410.3334104998503
    },
    {
      "scope_id": "source/f1/vless/G2/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7547362998593599,
      "basis_seconds": 0.24064839980565012,
      "fit_wall_seconds": 133.96595510002226,
      "total_seconds": 135.10507579986006,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 475.18996410025284
    },
    {
      "scope_id": "source/f1/vmess/G0/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.8027186999097466,
      "basis_seconds": 0.2674719998613,
      "fit_wall_seconds": 321.6129486998543,
      "total_seconds": 322.82626329991035,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1226.0553282003384
    },
    {
      "scope_id": "source/f1/vmess/G0/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7823697999119759,
      "basis_seconds": 0.21240559965372086,
      "fit_wall_seconds": 264.1631860001944,
      "total_seconds": 265.2993185999803,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1046.113645499805
    },
    {
      "scope_id": "source/f1/vmess/G1/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.755745799979195,
      "basis_seconds": 0.20830639987252653,
      "fit_wall_seconds": 323.2237827000208,
      "total_seconds": 324.3237491999753,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1223.7097211994696
    },
    {
      "scope_id": "source/f1/vmess/G1/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7774519000668079,
      "basis_seconds": 0.29693529987707734,
      "fit_wall_seconds": 161.87870300002396,
      "total_seconds": 163.09686719998717,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 571.874707999872
    },
    {
      "scope_id": "source/f1/vmess/G2/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7706119997892529,
      "basis_seconds": 0.21877040015533566,
      "fit_wall_seconds": 143.34979510004632,
      "total_seconds": 144.47443980001844,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 557.6550475000404
    },
    {
      "scope_id": "source/f1/vmess/G2/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7578516001813114,
      "basis_seconds": 0.2658368998672813,
      "fit_wall_seconds": 178.05164189985953,
      "total_seconds": 179.22100339992903,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 701.3731536993291
    },
    {
      "scope_id": "source/f2/shadowsocks/G0/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7316987998783588,
      "basis_seconds": 0.23134239972569048,
      "fit_wall_seconds": 682.473598399898,
      "total_seconds": 683.5792198001873,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 2658.823947799392
    },
    {
      "scope_id": "source/f2/shadowsocks/G0/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7063563000410795,
      "basis_seconds": 0.21120489994063973,
      "fit_wall_seconds": 81.70503449998796,
      "total_seconds": 82.76574810012244,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 318.5530672990717
    },
    {
      "scope_id": "source/f2/shadowsocks/G1/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7251723001245409,
      "basis_seconds": 0.23701580008491874,
      "fit_wall_seconds": 537.8074160001706,
      "total_seconds": 538.9017544998787,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 2098.656177500263
    },
    {
      "scope_id": "source/f2/shadowsocks/G1/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7095196999143809,
      "basis_seconds": 0.20671600010246038,
      "fit_wall_seconds": 316.891685300041,
      "total_seconds": 317.9499391000718,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1204.0664846000727
    },
    {
      "scope_id": "source/f2/shadowsocks/G2/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.6942986999638379,
      "basis_seconds": 0.21601009997539222,
      "fit_wall_seconds": 491.9434561000671,
      "total_seconds": 492.98872510017827,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1961.6650602994487
    },
    {
      "scope_id": "source/f2/shadowsocks/G2/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7185930998530239,
      "basis_seconds": 0.2358460002578795,
      "fit_wall_seconds": 168.57830679998733,
      "total_seconds": 169.67252360004932,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 656.3804419992957
    },
    {
      "scope_id": "source/f2/trojan/G0/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7615755998995155,
      "basis_seconds": 0.24439610005356371,
      "fit_wall_seconds": 104.43008779990487,
      "total_seconds": 105.57327289995737,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 398.1268099998124
    },
    {
      "scope_id": "source/f2/trojan/G0/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7937777999322861,
      "basis_seconds": 0.22603870020247996,
      "fit_wall_seconds": 182.32197630009614,
      "total_seconds": 183.4801054999698,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 696.8529956005514
    },
    {
      "scope_id": "source/f2/trojan/G1/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7739876999985427,
      "basis_seconds": 0.19409680017270148,
      "fit_wall_seconds": 185.33698490005918,
      "total_seconds": 186.4473863998428,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 677.7921874995809
    },
    {
      "scope_id": "source/f2/trojan/G1/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7591303999070078,
      "basis_seconds": 0.207462000194937,
      "fit_wall_seconds": 108.51467900001444,
      "total_seconds": 109.61687820008956,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 419.1887474004179
    },
    {
      "scope_id": "source/f2/trojan/G2/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7967507999856025,
      "basis_seconds": 0.25304960017092526,
      "fit_wall_seconds": 165.04638249985874,
      "total_seconds": 166.241348200012,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 651.28799809888
    },
    {
      "scope_id": "source/f2/trojan/G2/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7789892998989671,
      "basis_seconds": 0.22231859993189573,
      "fit_wall_seconds": 189.59646419994533,
      "total_seconds": 190.73772830003873,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 722.8044893995393
    },
    {
      "scope_id": "source/f2/vless/G0/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7742296999786049,
      "basis_seconds": 0.24435229995287955,
      "fit_wall_seconds": 145.25588650000282,
      "total_seconds": 146.41974099981599,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 573.8628239007667
    },
    {
      "scope_id": "source/f2/vless/G0/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7420523001346737,
      "basis_seconds": 0.24884980008937418,
      "fit_wall_seconds": 83.26328289997764,
      "total_seconds": 84.39204419986345,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 309.0856837986503
    },
    {
      "scope_id": "source/f2/vless/G1/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7698882999829948,
      "basis_seconds": 0.25292620016261935,
      "fit_wall_seconds": 150.65639590006322,
      "total_seconds": 151.81987849995494,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 567.7138217000756
    },
    {
      "scope_id": "source/f2/vless/G1/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.80542719992809,
      "basis_seconds": 0.2625831998884678,
      "fit_wall_seconds": 266.35706060007215,
      "total_seconds": 267.5684084999375,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1018.4754046988674
    },
    {
      "scope_id": "source/f2/vless/G2/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.8497884999960661,
      "basis_seconds": 0.277121800230816,
      "fit_wall_seconds": 94.60200640000403,
      "total_seconds": 95.91254149982706,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 373.0728131996002
    },
    {
      "scope_id": "source/f2/vless/G2/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7669337999541312,
      "basis_seconds": 0.2455379997845739,
      "fit_wall_seconds": 87.90601149993017,
      "total_seconds": 89.06452110013925,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 344.108644901542
    },
    {
      "scope_id": "source/f2/vmess/G0/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7817212999798357,
      "basis_seconds": 0.19547539995983243,
      "fit_wall_seconds": 422.9843307000119,
      "total_seconds": 424.09805559995584,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1601.1362371002324
    },
    {
      "scope_id": "source/f2/vmess/G0/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7704686000943184,
      "basis_seconds": 0.2175163000356406,
      "fit_wall_seconds": 545.8010018998757,
      "total_seconds": 546.9239852000028,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 2130.234930499224
    },
    {
      "scope_id": "source/f2/vmess/G1/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.6222219998016953,
      "basis_seconds": 0.1318554999306798,
      "fit_wall_seconds": 468.12149049993604,
      "total_seconds": 468.97987379995175,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1812.592460799031
    },
    {
      "scope_id": "source/f2/vmess/G1/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7857439001090825,
      "basis_seconds": 0.1976732003968209,
      "fit_wall_seconds": 171.4719278998673,
      "total_seconds": 172.589554999955,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 664.8337970993016
    },
    {
      "scope_id": "source/f2/vmess/G2/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7534121000207961,
      "basis_seconds": 0.22529849992133677,
      "fit_wall_seconds": 129.60602349997498,
      "total_seconds": 130.72402269998565,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 512.3795361993834
    },
    {
      "scope_id": "source/f2/vmess/G2/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7601898999419063,
      "basis_seconds": 0.22568299993872643,
      "fit_wall_seconds": 265.63948050001636,
      "total_seconds": 266.7587178000249,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 997.3244482001755
    },
    {
      "scope_id": "source/f3/shadowsocks/G0/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.8088779000099748,
      "basis_seconds": 0.2582211000844836,
      "fit_wall_seconds": 413.37681869999506,
      "total_seconds": 414.59296360006556,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1539.8901299999561
    },
    {
      "scope_id": "source/f3/shadowsocks/G0/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7566613999661058,
      "basis_seconds": 0.18829780025407672,
      "fit_wall_seconds": 126.03676330018789,
      "total_seconds": 127.12043559993617,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 410.0576653997414
    },
    {
      "scope_id": "source/f3/shadowsocks/G1/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7883647999260575,
      "basis_seconds": 0.29668199992738664,
      "fit_wall_seconds": 148.7903837999329,
      "total_seconds": 150.0246308001224,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 495.917985398788
    },
    {
      "scope_id": "source/f3/shadowsocks/G1/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7618509999010712,
      "basis_seconds": 0.25132529996335506,
      "fit_wall_seconds": 267.75402230001055,
      "total_seconds": 268.9051601998508,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1054.925795099698
    },
    {
      "scope_id": "source/f3/shadowsocks/G2/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7452591999899596,
      "basis_seconds": 0.21569110010750592,
      "fit_wall_seconds": 717.3460794000421,
      "total_seconds": 718.4388508999255,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 2841.706521299202
    },
    {
      "scope_id": "source/f3/shadowsocks/G2/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7459656000137329,
      "basis_seconds": 0.2287470002193004,
      "fit_wall_seconds": 666.7843812999781,
      "total_seconds": 667.901239000028,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 2552.43190660025
    },
    {
      "scope_id": "source/f3/trojan/G0/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7657405000645667,
      "basis_seconds": 0.16863690013997257,
      "fit_wall_seconds": 95.30764460004866,
      "total_seconds": 96.37409779988229,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 371.55169640062377
    },
    {
      "scope_id": "source/f3/trojan/G0/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7959322999231517,
      "basis_seconds": 0.25968050002120435,
      "fit_wall_seconds": 67.7351438999176,
      "total_seconds": 68.93150809989311,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 263.673911400605
    },
    {
      "scope_id": "source/f3/trojan/G1/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7598248000722378,
      "basis_seconds": 0.19902249984443188,
      "fit_wall_seconds": 158.4142219000496,
      "total_seconds": 159.5152116001118,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 575.4346458998043
    },
    {
      "scope_id": "source/f3/trojan/G1/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7475109999068081,
      "basis_seconds": 0.22221210016869009,
      "fit_wall_seconds": 109.2166428999044,
      "total_seconds": 110.32625190005638,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 431.13215610035695
    },
    {
      "scope_id": "source/f3/trojan/G2/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7787993000820279,
      "basis_seconds": 0.25172289996407926,
      "fit_wall_seconds": 204.8428698000498,
      "total_seconds": 206.01982900011353,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 785.7899866998196
    },
    {
      "scope_id": "source/f3/trojan/G2/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7424244000576437,
      "basis_seconds": 0.2049398000817746,
      "fit_wall_seconds": 115.06578669999726,
      "total_seconds": 116.15025190007873,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 451.22564390068874
    },
    {
      "scope_id": "source/f3/vless/G0/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.6998815000988543,
      "basis_seconds": 0.2302474998869002,
      "fit_wall_seconds": 139.20144860004075,
      "total_seconds": 140.27323759999126,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 536.6948986002244
    },
    {
      "scope_id": "source/f3/vless/G0/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.737888100091368,
      "basis_seconds": 0.26166550000198185,
      "fit_wall_seconds": 122.41415699990466,
      "total_seconds": 123.55671699997038,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 461.26044290023856
    },
    {
      "scope_id": "source/f3/vless/G1/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7247472999151796,
      "basis_seconds": 0.2908411002717912,
      "fit_wall_seconds": 107.93715370004065,
      "total_seconds": 109.09621999994852,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 403.5589315004181
    },
    {
      "scope_id": "source/f3/vless/G1/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7181019999552518,
      "basis_seconds": 0.25907050003297627,
      "fit_wall_seconds": 139.39479760010727,
      "total_seconds": 140.5105421000626,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 541.4239613008685
    },
    {
      "scope_id": "source/f3/vless/G2/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.765057799872011,
      "basis_seconds": 0.2787508999463171,
      "fit_wall_seconds": 114.73086649994366,
      "total_seconds": 115.91299119987525,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 421.2612085004803
    },
    {
      "scope_id": "source/f3/vless/G2/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7537403998430818,
      "basis_seconds": 0.29584759986028075,
      "fit_wall_seconds": 64.35829359991476,
      "total_seconds": 65.55541270016693,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 253.486585899489
    },
    {
      "scope_id": "source/f3/vmess/G0/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7663470001425594,
      "basis_seconds": 0.19391760020516813,
      "fit_wall_seconds": 232.58974760002457,
      "total_seconds": 233.68808300001547,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 865.6315025994554
    },
    {
      "scope_id": "source/f3/vmess/G0/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7531512000132352,
      "basis_seconds": 0.20707539981231093,
      "fit_wall_seconds": 132.06767780007794,
      "total_seconds": 133.16922529996373,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 498.5036327999551
    },
    {
      "scope_id": "source/f3/vmess/G1/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7427338000852615,
      "basis_seconds": 0.19477410009130836,
      "fit_wall_seconds": 230.68777379998937,
      "total_seconds": 231.76242849999107,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 823.8595854004379
    },
    {
      "scope_id": "source/f3/vmess/G1/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7731393999420106,
      "basis_seconds": 0.2369643000420183,
      "fit_wall_seconds": 109.74377220007591,
      "total_seconds": 110.89538699993864,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 433.8880406997632
    },
    {
      "scope_id": "source/f3/vmess/G2/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7731195997912437,
      "basis_seconds": 0.22454149997793138,
      "fit_wall_seconds": 94.72385650011711,
      "total_seconds": 95.86429199995473,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 373.43597549945116
    },
    {
      "scope_id": "source/f3/vmess/G2/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7828708000015467,
      "basis_seconds": 0.22774309990927577,
      "fit_wall_seconds": 163.33494190010242,
      "total_seconds": 164.48527830000967,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 611.7502017000224
    },
    {
      "scope_id": "source/f4/shadowsocks/G0/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7772240000776947,
      "basis_seconds": 0.2711181999184191,
      "fit_wall_seconds": 150.30774150020443,
      "total_seconds": 151.50687219994143,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 497.10598609992303
    },
    {
      "scope_id": "source/f4/shadowsocks/G0/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7608618999365717,
      "basis_seconds": 0.23194349999539554,
      "fit_wall_seconds": 58.93556770007126,
      "total_seconds": 60.068569200113416,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 224.60112420050427
    },
    {
      "scope_id": "source/f4/shadowsocks/G1/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7812524999026209,
      "basis_seconds": 0.21967560006305575,
      "fit_wall_seconds": 305.25331940012984,
      "total_seconds": 306.39366229996085,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1130.9455788987689
    },
    {
      "scope_id": "source/f4/shadowsocks/G1/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7636131001636386,
      "basis_seconds": 0.21505540004000068,
      "fit_wall_seconds": 270.1383279999718,
      "total_seconds": 271.2552686999552,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1031.0322625995614
    },
    {
      "scope_id": "source/f4/shadowsocks/G2/i0/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.7693815000820905,
      "basis_seconds": 0.24207099992781878,
      "fit_wall_seconds": 475.7880889000371,
      "total_seconds": 476.9368773000315,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1838.8939966997132
    },
    {
      "scope_id": "source/f4/shadowsocks/G2/i1/vless",
      "excluded_deployment": "shadowsocks",
      "query_deployment": "vless",
      "prepare_seconds": 0.769643499981612,
      "basis_seconds": 0.1924184998497367,
      "fit_wall_seconds": 505.16560720000416,
      "total_seconds": 506.26192670012824,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1949.2157603995875
    },
    {
      "scope_id": "source/f4/trojan/G0/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7707044999115169,
      "basis_seconds": 0.2587680001743138,
      "fit_wall_seconds": 66.93299910007045,
      "total_seconds": 68.10895480006002,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 254.8263204996474
    },
    {
      "scope_id": "source/f4/trojan/G0/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7652060999535024,
      "basis_seconds": 0.2524744998663664,
      "fit_wall_seconds": 58.93044919986278,
      "total_seconds": 60.0919661000371,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 229.13646600069478
    },
    {
      "scope_id": "source/f4/trojan/G1/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7531604999676347,
      "basis_seconds": 0.2184961000457406,
      "fit_wall_seconds": 141.15624309983104,
      "total_seconds": 142.26400510012172,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 544.7488720007241
    },
    {
      "scope_id": "source/f4/trojan/G1/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7601637002080679,
      "basis_seconds": 0.17621689988300204,
      "fit_wall_seconds": 285.64124629995786,
      "total_seconds": 286.71319599985145,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1096.9783052001148
    },
    {
      "scope_id": "source/f4/trojan/G2/i0/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7891323000658303,
      "basis_seconds": 0.2177894003689289,
      "fit_wall_seconds": 143.8448973998893,
      "total_seconds": 144.99048929987475,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 539.7476741995197
    },
    {
      "scope_id": "source/f4/trojan/G2/i1/vmess",
      "excluded_deployment": "trojan",
      "query_deployment": "vmess",
      "prepare_seconds": 0.7574088000692427,
      "basis_seconds": 0.27935170009732246,
      "fit_wall_seconds": 262.0959482998587,
      "total_seconds": 263.27093390002847,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 965.0619120993651
    },
    {
      "scope_id": "source/f4/vless/G0/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7618944998830557,
      "basis_seconds": 0.20420149993151426,
      "fit_wall_seconds": 67.72755359997973,
      "total_seconds": 68.82802759995684,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 264.89739979966544
    },
    {
      "scope_id": "source/f4/vless/G0/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7565620001405478,
      "basis_seconds": 0.24522729986347258,
      "fit_wall_seconds": 87.26587820006534,
      "total_seconds": 88.40582969994284,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 341.19637539912947
    },
    {
      "scope_id": "source/f4/vless/G1/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7518194001168013,
      "basis_seconds": 0.22681570006534457,
      "fit_wall_seconds": 320.076574300183,
      "total_seconds": 321.1912833000533,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1246.2059700991958
    },
    {
      "scope_id": "source/f4/vless/G1/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7713466000277549,
      "basis_seconds": 0.22076199972070754,
      "fit_wall_seconds": 132.55001959996298,
      "total_seconds": 133.6786591000855,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 521.2881844991352
    },
    {
      "scope_id": "source/f4/vless/G2/i0/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7353989998809993,
      "basis_seconds": 0.2887289999052882,
      "fit_wall_seconds": 323.4536766000092,
      "total_seconds": 324.62097200006247,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1242.1209440997336
    },
    {
      "scope_id": "source/f4/vless/G2/i1/trojan",
      "excluded_deployment": "vless",
      "query_deployment": "trojan",
      "prepare_seconds": 0.7673488000873476,
      "basis_seconds": 0.21306770015507936,
      "fit_wall_seconds": 59.11879179999232,
      "total_seconds": 60.236930600134656,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 231.81350339879282
    },
    {
      "scope_id": "source/f4/vmess/G0/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7547063999809325,
      "basis_seconds": 0.18505379976704717,
      "fit_wall_seconds": 294.64799680002034,
      "total_seconds": 295.7284813001752,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1146.6988224994857
    },
    {
      "scope_id": "source/f4/vmess/G0/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7751901999581605,
      "basis_seconds": 0.2680114000104368,
      "fit_wall_seconds": 204.61255169985816,
      "total_seconds": 205.799247500021,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 803.2204917003401
    },
    {
      "scope_id": "source/f4/vmess/G1/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7903640998993069,
      "basis_seconds": 0.2435856000520289,
      "fit_wall_seconds": 234.2172234999016,
      "total_seconds": 235.41108580003493,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 905.2923467995133
    },
    {
      "scope_id": "source/f4/vmess/G1/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7426672999281436,
      "basis_seconds": 0.20246739988215268,
      "fit_wall_seconds": 380.30353239993565,
      "total_seconds": 381.3856351999566,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1446.9485050998628
    },
    {
      "scope_id": "source/f4/vmess/G2/i0/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.7900223000906408,
      "basis_seconds": 0.2333015997428447,
      "fit_wall_seconds": 100.40507279988378,
      "total_seconds": 101.57637629983947,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 381.49155369983055
    },
    {
      "scope_id": "source/f4/vmess/G2/i1/shadowsocks",
      "excluded_deployment": "vmess",
      "query_deployment": "shadowsocks",
      "prepare_seconds": 0.8000993998721242,
      "basis_seconds": 0.2702621999196708,
      "fit_wall_seconds": 294.8609674999025,
      "total_seconds": 296.0746515998617,
      "new_fit_count": 36,
      "pilot_reused": 0,
      "optimizer_seconds_sum": 1155.6836532999296
    }
  ]
}
```

## 5. 主要源内结果：OFF与选后管线

| 方法 | U-F1% | C-F1% | 六类F1% | 六类CE | 六类Brier | U-CE | U-Brier | U-F1 seed最小% | U-F1 seed最大% |
|---|---|---|---|---|---|---|---|---|---|
| S-OFF | 77.64637 | 84.96279 | 82.52398 | 0.57096 | 0.26103 | 0.92035 | 0.43007 | 77.64637 | 77.64637 |
| S-SELECTED | 77.96512 | 84.83748 | 82.54669 | 0.55938 | 0.25677 | 0.88845 | 0.41964 | 77.72950 | 78.29209 |
| P0-OFF | 81.34724 | 86.24393 | 84.61170 | 0.51134 | 0.23265 | 0.78908 | 0.37080 | 81.34724 | 81.34724 |
| P0-SELECTED | 81.99229 | 86.51271 | 85.00590 | 0.49402 | 0.22558 | 0.74610 | 0.35495 | 81.75260 | 82.30191 |
| PW-OFF | 81.48386 | 86.31776 | 84.70646 | 0.50688 | 0.23150 | 0.78311 | 0.36927 | 81.48386 | 81.48386 |
| PW-SELECTED | 82.30312 | 86.64803 | 85.19973 | 0.49062 | 0.22484 | 0.74058 | 0.35379 | 82.11306 | 82.59533 |
| GW-OFF | 78.16688 | 85.90293 | 83.32424 | 0.50636 | 0.24316 | 0.80529 | 0.41447 | 78.16688 | 78.16688 |
| GW-SELECTED | 79.12402 | 86.06015 | 83.74811 | 0.49403 | 0.23694 | 0.77412 | 0.40007 | 78.67183 | 79.39743 |

| 方法 | 最差query部署U-F1% |
|---|---|
| S-OFF | 70.09291 |
| S-SELECTED | 69.68750 |
| P0-OFF | 76.68939 |
| P0-SELECTED | 77.65279 |
| PW-OFF | 76.98243 |
| PW-SELECTED | 78.24038 |
| GW-OFF | 67.97093 |
| GW-SELECTED | 68.76092 |

F1_U从完整六类混淆矩阵计算，C→U假阳性保留在precision分母；**主口径继承MUR1/GDA1**：每个政策组×mask先池化两个inner的48条角色事件，形成完整六类混淆矩阵；三个mask等权，再对20个政策组等权，最后平均三个seed的完整指标。每seed有60个主指标cell，不先将五折全部混淆矩阵合并后再计算F1。

### 所有固定正则结果

| 方法 | U-F1% | C-F1% | 六类F1% | 六类CE | 六类Brier |
|---|---|---|---|---|---|
| S-OFF | 77.64637 | 84.96279 | 82.52398 | 0.57096 | 0.26103 |
| S-K1 | 77.18001 | 84.29779 | 81.92520 | 0.87742 | 0.27611 |
| S-K10 | 78.42359 | 84.68475 | 82.59770 | 0.62682 | 0.26103 |
| S-K100 | 77.97461 | 84.84521 | 82.55501 | 0.58232 | 0.26041 |
| S-SELECTED | 77.96512 | 84.83748 | 82.54669 | 0.55938 | 0.25677 |
| P0-OFF | 81.34724 | 86.24393 | 84.61170 | 0.51134 | 0.23265 |
| P0-K1 | 81.82244 | 86.15978 | 84.71400 | 0.62445 | 0.23747 |
| P0-K10 | 81.83394 | 86.22407 | 84.76069 | 0.53481 | 0.23257 |
| P0-K100 | 81.45430 | 86.29186 | 84.67934 | 0.51563 | 0.23169 |
| P0-SELECTED | 81.99229 | 86.51271 | 85.00590 | 0.49402 | 0.22558 |
| PW-OFF | 81.48386 | 86.31776 | 84.70646 | 0.50688 | 0.23150 |
| PW-K1 | 81.85108 | 86.22573 | 84.76751 | 0.62071 | 0.23700 |
| PW-K10 | 82.00285 | 86.30119 | 84.86841 | 0.53024 | 0.23144 |
| PW-K100 | 81.67599 | 86.45597 | 84.86264 | 0.51127 | 0.23057 |
| PW-SELECTED | 82.30312 | 86.64803 | 85.19973 | 0.49062 | 0.22484 |
| GW-OFF | 78.16688 | 85.90293 | 83.32424 | 0.50636 | 0.24316 |
| GW-K1 | 78.25439 | 85.35699 | 82.98946 | 0.55992 | 0.25102 |
| GW-K10 | 78.69322 | 85.67733 | 83.34929 | 0.51570 | 0.24475 |
| GW-K100 | 78.35289 | 86.02837 | 83.46988 | 0.50821 | 0.24357 |
| GW-SELECTED | 79.12402 | 86.06015 | 83.74811 | 0.49403 | 0.23694 |

### 次要描述口径：先池化实际query部署×mask

| 方法 | 次要池化U-F1% | 次要池化C-F1% | 次要池化六类F1% |
|---|---|---|---|
| S-OFF | 78.04154 | 84.94000 | 82.64052 |
| S-SELECTED | 78.36536 | 84.83520 | 82.67859 |
| P0-OFF | 81.65434 | 86.25203 | 84.71947 |
| P0-SELECTED | 82.25062 | 86.55308 | 85.11893 |
| PW-OFF | 81.80664 | 86.32854 | 84.82124 |
| PW-SELECTED | 82.58845 | 86.68764 | 85.32124 |
| GW-OFF | 78.54310 | 85.88867 | 83.44015 |
| GW-SELECTED | 79.52046 | 86.02995 | 83.86012 |

该表在实际query部署×mask内先池化五个政策组再计算F1。F1非线性使其与主口径可能不同；该表仅供诊断，主比较、交互和C实践成本全部采用上方20组等权口径。

## 6. 核心对照与政策×读出交互

| 候选 | 参照 | ΔU-F1 pp | ΔC-F1 pp | Δ六类CE | Δ六类Brier |
|---|---|---|---|---|---|
| PW-SELECTED | PW-OFF | 0.81925 | 0.33027 | -0.01626 | -0.00667 |
| PW-SELECTED | P0-OFF | 0.95588 | 0.40410 | -0.02073 | -0.00781 |
| PW-SELECTED | P0-SELECTED | 0.31083 | 0.13533 | -0.00340 | -0.00074 |
| PW-SELECTED | S-SELECTED | 4.33800 | 1.81055 | -0.06876 | -0.03193 |
| PW-SELECTED | GW-SELECTED | 3.17909 | 0.58788 | -0.00341 | -0.01210 |
| PW-K10 | PW-OFF | 0.51898 | -0.01656 | 0.02336 | -0.00007 |
| PW-K10 | P0-K10 | 0.16891 | 0.07713 | -0.00456 | -0.00113 |
| PW-K10 | S-K10 | 3.57926 | 1.61644 | -0.09658 | -0.02959 |
| PW-K10 | GW-K10 | 3.30963 | 0.62386 | 0.01455 | -0.01331 |

| 规则 | 指标 | 差中差（F1为pp） | 解释层级 |
|---|---|---|---|
| K10 | F1_U | 0.03228 | fixed_same_kappa_structure_interaction |
| K10 | F1_C | 0.00329 | fixed_same_kappa_structure_interaction |
| K10 | CE_full | -0.00010 | fixed_same_kappa_structure_interaction |
| K10 | Brier_full | 0.00001 | fixed_same_kappa_structure_interaction |
| SELECTED | F1_U | 0.17420 | independently_selected_learning_program_interaction |
| SELECTED | F1_C | 0.06149 | independently_selected_learning_program_interaction |
| SELECTED | CE_full | 0.00106 | independently_selected_learning_program_interaction |
| SELECTED | Brier_full | 0.00040 | independently_selected_learning_program_interaction |

共同固定kappa=10的差中差用于固定正则下的结构对照；各臂独立选后的差中差是**选择程序交互**。本轮不计算确认性家族区间，不把源内开发正差写成实际H上的正式增益。

## 7. 正则选择与seed敏感性

| 风险 | kappa（0为OFF） | 20组中的次数 |
|---|---|---|
| S | 0 | 7 |
| S | 1 | 1 |
| S | 10 | 8 |
| S | 100 | 4 |
| P0 | 0 | 8 |
| P0 | 1 | 5 |
| P0 | 10 | 4 |
| P0 | 100 | 3 |
| PW | 0 | 8 |
| PW | 1 | 5 |
| PW | 10 | 4 |
| PW | 100 | 3 |
| GW | 0 | 8 |
| GW | 1 | 6 |
| GW | 10 | 4 |
| GW | 100 | 2 |

逐组四候选完整CE及所选值保存于regularization_selection表；seed_metrics保存全部seed，OFF的三个metric seed为精确逻辑别名，不是重复拟合或三份新证据。

## 8. 部署、业务与C实践成本

| 方法 | query实际部署 | U-F1% | C-F1% | 六类CE | 六类Brier |
|---|---|---|---|---|---|
| S-OFF | vless | 78.55706 | 79.90034 | 0.78939 | 0.31986 |
| S-OFF | trojan | 83.70575 | 90.35396 | 0.35904 | 0.17435 |
| S-OFF | vmess | 78.22975 | 86.15543 | 0.50933 | 0.24525 |
| S-OFF | shadowsocks | 70.09291 | 83.44144 | 0.62607 | 0.30463 |
| S-SELECTED | vless | 78.66695 | 79.59280 | 0.78485 | 0.31851 |
| S-SELECTED | trojan | 84.18844 | 89.92656 | 0.34770 | 0.17134 |
| S-SELECTED | vmess | 79.31759 | 86.29263 | 0.48451 | 0.23550 |
| S-SELECTED | shadowsocks | 69.68750 | 83.53791 | 0.62045 | 0.30175 |
| P0-OFF | vless | 79.35484 | 81.00025 | 0.79636 | 0.31382 |
| P0-OFF | trojan | 86.80525 | 89.84618 | 0.33928 | 0.15605 |
| P0-OFF | vmess | 82.53947 | 87.68107 | 0.46979 | 0.22428 |
| P0-OFF | shadowsocks | 76.68939 | 86.44821 | 0.43994 | 0.23644 |
| P0-SELECTED | vless | 79.52151 | 81.10187 | 0.79324 | 0.31133 |
| P0-SELECTED | trojan | 88.02965 | 90.21642 | 0.31778 | 0.14698 |
| P0-SELECTED | vmess | 82.76521 | 88.03979 | 0.43534 | 0.21573 |
| P0-SELECTED | shadowsocks | 77.65279 | 86.69274 | 0.42972 | 0.22830 |
| PW-OFF | vless | 79.64972 | 81.24208 | 0.79183 | 0.31302 |
| PW-OFF | trojan | 86.56777 | 89.68768 | 0.33801 | 0.15683 |
| PW-OFF | vmess | 82.73555 | 87.98378 | 0.46660 | 0.22417 |
| PW-OFF | shadowsocks | 76.98243 | 86.35750 | 0.43108 | 0.23200 |
| PW-SELECTED | vless | 79.87357 | 81.38046 | 0.78816 | 0.31036 |
| PW-SELECTED | trojan | 88.12906 | 90.35765 | 0.31830 | 0.14787 |
| PW-SELECTED | vmess | 82.96946 | 87.88430 | 0.43433 | 0.21669 |
| PW-SELECTED | shadowsocks | 78.24038 | 86.96971 | 0.42167 | 0.22444 |
| GW-OFF | vless | 78.59518 | 80.77489 | 0.74358 | 0.30313 |
| GW-OFF | trojan | 84.61791 | 89.85544 | 0.33657 | 0.17664 |
| GW-OFF | vmess | 81.48350 | 86.35269 | 0.45664 | 0.22858 |
| GW-OFF | shadowsocks | 67.97093 | 86.62868 | 0.48867 | 0.26429 |
| GW-SELECTED | vless | 78.48407 | 80.67458 | 0.74348 | 0.30300 |
| GW-SELECTED | trojan | 86.46744 | 90.13206 | 0.31832 | 0.16558 |
| GW-SELECTED | vmess | 82.78366 | 87.43266 | 0.44149 | 0.22055 |
| GW-SELECTED | shadowsocks | 68.76092 | 86.00133 | 0.47282 | 0.25864 |

| 候选 | 参照 | 部署 | ΔC-F1 pp | 容许损失pp | 实践范围 |
|---|---|---|---|---|---|
| PW-SELECTED | PW-OFF | all | 0.33027 | 1.00000 | True |
| PW-SELECTED | PW-OFF | shadowsocks | 0.61222 | 2.00000 | True |
| PW-SELECTED | PW-OFF | trojan | 0.66997 | 2.00000 | True |
| PW-SELECTED | PW-OFF | vless | 0.13838 | 2.00000 | True |
| PW-SELECTED | PW-OFF | vmess | -0.09948 | 2.00000 | True |
| PW-SELECTED | P0-OFF | all | 0.40410 | 1.00000 | True |
| PW-SELECTED | P0-OFF | shadowsocks | 0.52150 | 2.00000 | True |
| PW-SELECTED | P0-OFF | trojan | 0.51147 | 2.00000 | True |
| PW-SELECTED | P0-OFF | vless | 0.38021 | 2.00000 | True |
| PW-SELECTED | P0-OFF | vmess | 0.20323 | 2.00000 | True |
| PW-SELECTED | S-SELECTED | all | 1.81055 | 1.00000 | True |
| PW-SELECTED | S-SELECTED | shadowsocks | 3.43180 | 2.00000 | True |
| PW-SELECTED | S-SELECTED | trojan | 0.43108 | 2.00000 | True |
| PW-SELECTED | S-SELECTED | vless | 1.78766 | 2.00000 | True |
| PW-SELECTED | S-SELECTED | vmess | 1.59167 | 2.00000 | True |

总体1pp、各部署2pp是整体实践筛查，不是统计等效或逐内部折放行门。business_metrics与mask_metrics保存六业务、C/U位置及mask分项。

### 六业务在U位置的分项

| 方法 | 业务 | F1% | CE | Brier |
|---|---|---|---|---|
| S-SELECTED | github.com::repository_view | 90.20384 | 0.55555 | 0.23279 |
| S-SELECTED | youtube.com::search_results_view | 88.45448 | 0.33191 | 0.17539 |
| S-SELECTED | bing.com::search_results_view | 80.55307 | 0.94860 | 0.43300 |
| S-SELECTED | wikipedia.org::article_view | 63.34515 | 1.58079 | 0.69163 |
| S-SELECTED | developer.mozilla.org::document_view | 61.78381 | 1.36553 | 0.67223 |
| S-SELECTED | youtube.com::video_playback | 83.45036 | 0.54831 | 0.31278 |
| P0-OFF | github.com::repository_view | 90.71962 | 0.47155 | 0.20068 |
| P0-OFF | youtube.com::search_results_view | 91.22444 | 0.27375 | 0.14251 |
| P0-OFF | bing.com::search_results_view | 82.22845 | 0.95338 | 0.40844 |
| P0-OFF | wikipedia.org::article_view | 72.26279 | 1.42442 | 0.62839 |
| P0-OFF | developer.mozilla.org::document_view | 68.11044 | 1.11384 | 0.54759 |
| P0-OFF | youtube.com::video_playback | 83.53768 | 0.49756 | 0.29722 |
| PW-OFF | github.com::repository_view | 90.42795 | 0.46551 | 0.19854 |
| PW-OFF | youtube.com::search_results_view | 91.22444 | 0.27542 | 0.14455 |
| PW-OFF | bing.com::search_results_view | 82.47845 | 0.94531 | 0.40739 |
| PW-OFF | wikipedia.org::article_view | 72.83010 | 1.40426 | 0.62251 |
| PW-OFF | developer.mozilla.org::document_view | 68.55000 | 1.10855 | 0.54402 |
| PW-OFF | youtube.com::video_playback | 83.39224 | 0.49960 | 0.29860 |
| PW-SELECTED | github.com::repository_view | 91.44793 | 0.45758 | 0.18806 |
| PW-SELECTED | youtube.com::search_results_view | 90.85878 | 0.29297 | 0.15606 |
| PW-SELECTED | bing.com::search_results_view | 83.12329 | 0.89794 | 0.39184 |
| PW-SELECTED | wikipedia.org::article_view | 74.95331 | 1.36012 | 0.58699 |
| PW-SELECTED | developer.mozilla.org::document_view | 69.27552 | 0.94840 | 0.51288 |
| PW-SELECTED | youtube.com::video_playback | 84.15989 | 0.48646 | 0.28690 |
| GW-SELECTED | github.com::repository_view | 91.85104 | 0.47458 | 0.23823 |
| GW-SELECTED | youtube.com::search_results_view | 88.37029 | 0.41547 | 0.22306 |
| GW-SELECTED | bing.com::search_results_view | 83.80079 | 0.90861 | 0.38042 |
| GW-SELECTED | wikipedia.org::article_view | 62.65333 | 1.25250 | 0.65536 |
| GW-SELECTED | developer.mozilla.org::document_view | 66.86983 | 1.03422 | 0.57707 |
| GW-SELECTED | youtube.com::video_playback | 81.19888 | 0.55935 | 0.32631 |

## 9. 错误修复、新增与概率质量

| 候选 | 参照 | 子集 | 每seed修复均值 | 每seed新增错均值 | 错→错换类均值 | ΔCE | ΔBrier |
|---|---|---|---|---|---|---|---|
| PW-SELECTED | PW-OFF | all | 35.33333 | 21.66667 | 8.00000 | -0.01626 | -0.00667 |
| PW-SELECTED | PW-OFF | U | 19.33333 | 8.00000 | 4.33333 | -0.04253 | -0.01548 |
| PW-SELECTED | PW-OFF | C | 16.00000 | 13.66667 | 3.66667 | -0.00313 | -0.00226 |
| PW-SELECTED | P0-OFF | all | 38.33333 | 21.66667 | 5.00000 | -0.02073 | -0.00781 |
| PW-SELECTED | P0-OFF | U | 20.33333 | 8.00000 | 3.33333 | -0.04851 | -0.01702 |
| PW-SELECTED | P0-OFF | C | 18.00000 | 13.66667 | 1.66667 | -0.00684 | -0.00320 |
| PW-SELECTED | P0-SELECTED | all | 9.66667 | 4.00000 | 0.00000 | -0.00340 | -0.00074 |
| PW-SELECTED | P0-SELECTED | U | 4.00000 | 1.66667 | 0.00000 | -0.00552 | -0.00116 |
| PW-SELECTED | P0-SELECTED | C | 5.66667 | 2.33333 | 0.00000 | -0.00234 | -0.00054 |
| PW-SELECTED | S-SELECTED | all | 121.66667 | 49.66667 | 19.00000 | -0.06876 | -0.03193 |
| PW-SELECTED | S-SELECTED | U | 67.33333 | 19.33333 | 11.33333 | -0.14787 | -0.06585 |
| PW-SELECTED | S-SELECTED | C | 54.33333 | 30.33333 | 7.66667 | -0.02921 | -0.01498 |
| PW-SELECTED | GW-SELECTED | all | 105.00000 | 68.66667 | 34.33333 | -0.00341 | -0.01210 |
| PW-SELECTED | GW-SELECTED | U | 58.33333 | 26.00000 | 18.00000 | -0.03355 | -0.04629 |
| PW-SELECTED | GW-SELECTED | C | 46.66667 | 42.66667 | 16.33333 | 0.01166 | 0.00499 |
| PW-K10 | PW-OFF | all | 39.33333 | 36.00000 | 11.33333 | 0.02336 | -0.00007 |
| PW-K10 | PW-OFF | U | 22.33333 | 13.66667 | 3.66667 | -0.00202 | -0.00484 |
| PW-K10 | PW-OFF | C | 17.00000 | 22.33333 | 7.66667 | 0.03606 | 0.00232 |
| PW-K10 | P0-K10 | all | 7.33333 | 4.33333 | 0.33333 | -0.00456 | -0.00113 |
| PW-K10 | P0-K10 | U | 3.00000 | 3.00000 | 0.33333 | -0.00814 | -0.00167 |
| PW-K10 | P0-K10 | C | 4.33333 | 1.33333 | 0.00000 | -0.00278 | -0.00086 |
| PW-K10 | S-K10 | all | 110.00000 | 49.33333 | 19.33333 | -0.09658 | -0.02959 |
| PW-K10 | S-K10 | U | 58.66667 | 20.00000 | 9.00000 | -0.12586 | -0.05644 |
| PW-K10 | S-K10 | C | 51.33333 | 29.33333 | 10.33333 | -0.08194 | -0.01617 |
| PW-K10 | GW-K10 | all | 101.33333 | 62.00000 | 34.33333 | 0.01455 | -0.01331 |
| PW-K10 | GW-K10 | U | 63.66667 | 22.00000 | 19.00000 | -0.01999 | -0.04589 |
| PW-K10 | GW-K10 | C | 37.66667 | 40.00000 | 15.33333 | 0.03181 | 0.00297 |

完整error_changed_events给出content、实际部署、真类、两方预测、confidence、margin及CE/Brier变化。error_flips_deployment/business/content按seed分别保留，不能将三个seed修复数相加冒充独立访问收益。主政策组×mask×seed表及次要部署池化表同时记录U→C和C→U，避免只看U召回。

confidence_by_correctness逐seed保留正确／错误样本的CE、Brier、confidence、真类概率、margin及置信度≥0.9的错误数；不能只根据训练目标下降推断留出错误不过度自信。

## 10. 结论边界与结束规则

本轮直接检验固定材料下的局部读出，以及它与冻结父使用政策的结合。相对弱RFF模型的恢复不能替代对当前LR和同容量S的比较；PW与GW的差异属于整条P/G材料管线，不能唯一归给新增读出中的精确身份。

选后CE改善不能作为独立证据；真实源内query与模型选择共享同一有限内容，18个内容、288次不同访问才是支持范围。三seed、角色、M8、模型数量不增加独立样本。不计算本轮确认性区间，不据源内分数自动开启实际H，也不声称外部或跨批次泛化。

若未超过同材料LR或实践代价不合适，关闭这个固定候选；若只超过LR而未超过同容量S，保留容量解释；若整体有用途但未超过Group，精确身份归因仍有限。后续完整H或低维傅里叶方案均需独立合同，不因本轮结果自动扩频率、专家或正则库。


## 最终CUDA与活动预算

```json
{
  "GPU": {
    "all": {
      "memory_peak_MiB": 2642.0,
      "power_mean_W": 15.218853566633461,
      "samples": 23089,
      "utilization_max": 84.0,
      "utilization_mean": 37.14045649443458
    },
    "device_level_not_process_exclusive": true,
    "errors": 0,
    "fit": {
      "memory_peak_MiB": 2642.0,
      "power_mean_W": 15.235885133952022,
      "samples": 22844,
      "utilization_max": 79.0,
      "utilization_mean": 37.31579408159692
    },
    "sample_interval_seconds": 1.0,
    "torch_peak_allocated_MiB": 503.66357421875,
    "torch_peak_reserved_MiB": 754.0
  },
  "above_threshold_forecast_count": 114,
  "activity_seconds": 32096.35671210289,
  "actual_H_reads": 0,
  "forecast_gate_seconds": 43200.0,
  "forecast_mode": "warning_only",
  "hard_seconds": 54000.0,
  "inherited_activity_seconds": 6499.5525460243225,
  "numerical_qualification": {
    "max_gradient": 9.99998286963248e-06,
    "max_gradient_replay": 4.922353757236264e-14,
    "max_objective_replay": 1.1102230246251565e-16
  },
  "query_pre_reads": 0,
  "target_U_training_numeric_reads": 0
}
```


## 独立只读结项验收

```json
{
  "OFF_references": 480,
  "actual_H_evaluation": false,
  "budget_authority": {
    "activity_seconds": 32096.36771440506,
    "explicit_user_budget_revision": true,
    "forecast_gate_seconds": 43200.0,
    "forecast_mode": "warning_only",
    "hard_seconds": 54000.0,
    "inherited_activity_seconds": 6499.5525460243225,
    "namespace": "full-r3",
    "passed": true,
    "source_only": true,
    "warning_policy_explicitly_authorized": true
  },
  "cumulative_activity_seconds": 32096.36771440506,
  "final_receipt": "outputs/material-local-readout-mfp1/run-03/full-r3/complete.json",
  "gate_seconds": 43200.0,
  "hard_seconds": 54000.0,
  "local_candidates": 4320,
  "logical_models": 4800,
  "logical_prediction_rows": 115200,
  "metadata_only": true,
  "new_model_fits": 0,
  "new_predictions": 0,
  "old_results_stops_and_audit_gaps_preserved": true,
  "passed": true,
  "permissions": {
    "H_reads": 0,
    "models_before_query": true,
    "passed": true,
    "predictions_before_labels": true,
    "query_pre_reads": 0,
    "target_U_training_numeric_reads": 0
  },
  "pilot_proof": {
    "H_reads": 0,
    "execution_id": "99be8e5365f5ccc547bce6076fd2e7af9ba7cbf84da42f0a0d68dd56cae0f8fd",
    "inherited_activity_seconds": 2252.7227861881256,
    "loaded_tensor_numerical_replay_still_required": true,
    "mathematical_source_sha256": {
      "convex_head.py": "9b8a7660843facce7ece23a355a8487d6df72b3ad1a7900c849777de7fbe76f5",
      "local_basis.py": "c931ac1fa7144244ef316a9d0143ea6e99666de2279ad51784d42814c87c6782",
      "post_context.py": "eae5313fd773e82167937dd56050c6ea8422e3b00242d33740dad76ebdac0364",
      "risk_adapter.py": "f652eaa86ab47ce9aa1cf5a92a2a25c9b7860b311096853e323131ebea2da9a2"
    },
    "new_training": 0,
    "old_stops_and_audit_gaps_preserved": true,
    "opaque_SHA_only": true,
    "passed": true,
    "pilot_OFF_references": 16,
    "pilot_basis_count": 6,
    "pilot_scientific_candidates": 72,
    "pilot_verified_receipt": "outputs/material-local-readout-mfp1/run-03/verified-closeout-complete.json",
    "pilot_verified_sha256": "9c9134590a9c681259bf94d0095e1a942277f540c7c266a374fe28c82993e4f4",
    "source_query_reads": 0,
    "tensor_decodes": 0
  },
  "rescoring": 0,
  "selections": {
    "groups": 80,
    "kappa_counts": {
      "0": 31,
      "1": 17,
      "10": 20,
      "100": 12
    }
  },
  "source_scopes": 120,
  "tensor_decodes": 0,
  "verification": "independent-full-source-metadata-and-opaque-SHA"
}
```
