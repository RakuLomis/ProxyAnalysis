# CC1上下文条件信道与访问联合残差：完整实验报告

## 1. 状态与研究问题

全部注册的60实际外层角色已完成统一H-post业务评价。本报告将固定源内先导、120任务源内诊断与完整实际H结果分开；不将局部恢复、概率分布评分或工程通过当成分类收益。PQ1、PQ2与旧停止记录均未改写。

研究问题是：加入pre访问组成条件，并在生成训练材料中保留访问内联合波动，能否在相同Z167-POS表示、真实数据和small质量下改善真实留出post分类？这是对条件遗漏与共同波动的检验，不预设它们是此前收益不足的唯一原因。

## 2. 数据、标签和隔离

四个实际TCP部署为SS、VLESS、Trojan、VMess。六业务为Bing搜索、MDN文档、GitHub仓库、Wikipedia文章、YouTube搜索和YouTube播放。30个全局内容，每类5个内容，每部署每内容4次重复，共480访问、23566对共同有效排他TCP连接。**分类对象是访问；连接用于生成访问摘要。**

五个全局内容折中，同内容的全部协议、重复、两侧、连接和登记实体整体划分。每外层角色使用三个源288访问、目标C四业务16内容64访问；目标U两业务8训练内容32访问两侧均禁止。H为六个留出内容24访问，仅在全部模型封存后读取post。G0遮蔽GitHub/YouTube搜索，G1遮蔽Bing/Wikipedia，G2遮蔽MDN/YouTube播放。IP、端口、SNI、URL文本、协议身份及配对身份不作为数值分类输入。

13方法×60角色×24查询=18720行角色预测，仍只有480次不同访问、30个不同内容。源内诊断的2880次任务查询暴露、生成draw、角色和重复均不是新增独立内容。

## 3. 表示、模型与配置

```json
{
  "task_unit": "visit, not flow/capture",
  "protocols": [
    "shadowsocks",
    "vless",
    "trojan",
    "vmess"
  ],
  "labels": [
    "bing.com::search_results_view",
    "developer.mozilla.org::document_view",
    "github.com::repository_view",
    "wikipedia.org::article_view",
    "youtube.com::search_results_view",
    "youtube.com::video_playback"
  ],
  "visits": 480,
  "contents": 30,
  "matched_exclusive_TCP_connections": 23566,
  "outer_roles": 60,
  "source_diagnostic_tasks": 120,
  "representation": "Z167-POS",
  "connection_inputs": 10,
  "pre_visit_context": 3,
  "center_design_columns": 14,
  "center_outputs": 12,
  "ridge_alpha": 1,
  "ridge_intercept_penalized": false,
  "K_contents": 8,
  "M_train": 8,
  "M_score": 64,
  "seed": 20261019,
  "small_beta": 0.1,
  "source_probe_t": 4,
  "outer_t": "frozen same-role PQ2 POS-S choice",
  "LR_weight_L2": ".0005 * (1+t) * ||W||_F^2",
  "LR_bias_penalized": false,
  "CUDA_dtype": "float64",
  "LBFGS_phase_max": 1024,
  "Newton_max": 32,
  "max_iter": 4000,
  "max_eval": 20000,
  "original_gradient_gate": 1e-05,
  "objective_gradient_replay_gate": 1e-10,
  "H_pre_allowed": false,
  "target_U_training_numeric_allowed": false,
  "actual_H_historically_studied": true
}
```

固定表示为H107加60维正支撑等权分位数，H96首箱保留零质量。三个pre访问条件为log(1+F)、log(1+总唯一字节)、下行唯一字节为零的连接比例。它们只进入连接中心/残差局部池，不新增分类器维度，也不从真实post或标签取得。

中心拟合内容—访问—连接等权，Ridge alpha=1、截距不惩罚；各LOCO独立拟合尺度。随机残差在原12维编码单位上添加，之后才调用冻结解码；必要摘要合法性不等于可生成合法TCP会话。

## 4. 方法矩阵与训练资源

| method    | center       | residual                      |   training_views |
|:----------|:-------------|:------------------------------|-----------------:|
| CC-P-C    | 上下文真配   | 无；单中心                    |                1 |
| CC-G-C    | 上下文匿名组 | 无；单中心                    |                1 |
| CC-P-I    | 上下文真配   | 每连接独立donor整向量         |                8 |
| CC-P-V    | 上下文真配   | 每访问共同donor块；预定主候选 |                8 |
| CC-P-SHUF | 上下文真配   | P-V逐连接跨视图置换           |                8 |
| CC-G-I    | 上下文匿名组 | 匿名乘积，每连接独立块        |                8 |
| CC-G-V    | 上下文匿名组 | 匿名乘积，每访问共同块        |                8 |

六冻结参照为同表示S、RawPre-small、P0、G0，以及ALL-S、ALL-RawPre-small。前四者用于同表示解释；ALL参照只作描述，不把跨表示差异归因给精确关联。

P残差来自内容外同连接误差；G仅保留各侧内部访问结构，以独立访问/连接乘积表示匿名控制，不读取P残差或恢复跨侧身份。K=8局部内容等权，精确减去其解析残差均值。P-I/P-V具有相同每连接理论边际，P-SHUF精确保留P-V每连接的有限整向量集合而改变同步组合。

随机方法每源pre访问生成8个完整访问，辅助总质量不变，每视图质量是原辅助质量的1/8。最终随机槽2944行（288主post＋288 CORAL＋2304生成＋64 C）；中心槽928行。真实训练访问仍352，所有方法每类CE质量1/6。不先平均视图再计算一次CE，不因视图增加扩大数据或标签权限。

## 5. 执行步骤与封存

| step   | operation                                                           |
|:-------|:--------------------------------------------------------------------|
| P0     | 冻结PQ2、native字段、fold、旧t、代码和权限；训练scope先过滤后选数值 |
| P1     | 原10连接输入加入3个pre访问条件，14列Ridge，保留解码前12维中心       |
| P2     | C内内容LOCO建原编码残差：P同连接；G独立访问/连接乘积                |
| P3     | K=8内容局部池；解析中心化；I/V/SHUF按固定随机键采样后冻结decode     |
| P4/P5  | 120源内模型/池/探针封存，64视图预测封存，再真实post、标签和概率诊断 |
| P6     | 60实际角色，7新方法、相同尺度/t与small质量；420最终LR封存           |
| P7     | 全模型后H-post预测、18720行封存，再H标签与6项家族统一评分           |

| phase                | marker                                      | exists   | passed   |   tasks |
|:---------------------|:--------------------------------------------|:---------|:---------|--------:|
| 契约                 | manifests/seal.json                         | True     | False    |       0 |
| 固定先导模型         | pilot/source-models-complete.json           | True     | True     |       4 |
| 固定先导生成         | pilot/source-predictions-complete.json      | True     | True     |       4 |
| 固定先导真实post预测 | pilot/source-real-predictions-complete.json | True     | True     |       4 |
| 固定先导离线评分     | pilot/source-diagnostics-complete.json      | True     | True     |       4 |
| 工程预算放行         | pilot/promotion.json                        | True     | True     |       0 |
| 120源内模型/池/探针  | source-models-complete.json                 | True     | True     |     120 |
| 120源内生成预测      | source-predictions-complete.json            | True     | True     |     120 |
| 120源内真实post预测  | source-real-predictions-complete.json       | True     | True     |     120 |
| 120源内离线诊断      | source-diagnostics-complete.json            | True     | True     |     120 |
| 正式全部模型         | models/complete.json                        | True     | True     |      60 |
| 正式全部H-post预测   | predictions/complete.json                   | True     | True     |      60 |
| 正式统一H评分        | scores/complete.json                        | True     | True     |      60 |

固定工程先导为f0/G0四实际角色及各自第一个源内任务；先导不读取实际H/U。源内诊断结果不回选方法，外层沿用PQ2同角色POS-S的t/尺度/CORAL。原LR、隐式反馈或GAN实验没有在本轮重新开启。

## 6. 数值验收与计算记录

| arm       |   accepted_models |   model_files |   maximum_original_gradient |   maximum_LBFGS_updates |   maximum_Newton_updates |   total_fit_seconds |
|:----------|------------------:|--------------:|----------------------------:|------------------------:|-------------------------:|--------------------:|
| CC-G-C    |                60 |            60 |                    0.000010 |               70.000000 |                 0.000000 |          147.182568 |
| CC-G-I    |                60 |            60 |                    0.000010 |               56.000000 |                 0.000000 |          126.421915 |
| CC-G-V    |                60 |            60 |                    0.000010 |               56.000000 |                 0.000000 |          127.524968 |
| CC-P-C    |                60 |            60 |                    0.000010 |               93.000000 |                 0.000000 |          163.808443 |
| CC-P-I    |                60 |            60 |                    0.000010 |               71.000000 |                 0.000000 |          142.757129 |
| CC-P-SHUF |                60 |            60 |                    0.000010 |               66.000000 |                 0.000000 |          141.787227 |
| CC-P-V    |                60 |            60 |                    0.000010 |               70.000000 |                 0.000000 |          143.046645 |

### 已登记与实际计算量

```json
{
  "accepted_outer_files": 420,
  "source_probe_files": 120,
  "kernel_completed_scopes": 360,
  "registered_main_LR_cap": 540,
  "registered_engineering_LR_cap": 100,
  "registered_logical_Ridge_cap": 5400,
  "engineering_LR_fits": 96,
  "activity_seconds_recorded": 21844.526722100003,
  "pilot_activity_seconds_recorded": 320.9954880000005,
  "full_cap_seconds": 28800,
  "pilot_cap_seconds": 3600,
  "forecast_gate_seconds": 23040,
  "completed_kernel_logical_Ridge": 5400
}
```

上述文件数、逻辑拟合数和物理求解次数不是同一数量。兼容缓存复用不增加独立数据；源内LOCO、生成64视图、聚合和审计均占用活动预算，不能仅按420个最终小LR估算。报告撰写时最新活动值以cost-ledger为准，结束前尚未记账的当前阶段须由主调最终补记。

### 工程及预算先导记录

```json
{
  "M_score": 64,
  "M_train": 8,
  "actual_H_numeric_reads": 0,
  "actual_U_training_numeric_reads": 0,
  "conservative_full_seconds": 10510.009827199996,
  "engineering_replay_LR": 96,
  "gate_seconds": 23040,
  "outer_cost": [
    {
      "kernels": [
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/full-model.pt": "8fb1caa68431fd5faf7728df9111b3f9e89d9c96ad8bd74cb241146d3e410813",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "53d26fd8acd701016758cad3f85a37a908c05e1c78790d549ba1e24eed6c1204",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "d6c2061f1e7e316b235550d52e1d5d9e18576df4aa268c62eded8d8967cfdfd9",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "3238a67739edaa288e29d4ef27cc1b97b544f467e9e86b7b2e199cfb96adf813",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "3d952bf026abc6ee832707509f6842e38cec241c22f31d94646454e46922e2cc",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "2e3ef93b0530162b1eee8052728efcca6e2b31534b8b1356f2a790453fbe6761",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-78077800b9943910e14100c819f5a6c42f0a46eddd85e2731217e684b5389bbc.pt": "33212cd9e42d948897f7a001b8819624c63d92dee631c78cc0ad310b30273fd6",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "6b12d8fbec7f68a5ce0a224db8955c281402652ea01be485f5473f659543301f",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "10b8b6a6192730d35876fdcfd7b20c10ddcc3f276ee9fcac43ed03ae238a5554",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-8d5d47e1bcd8da7f71648bdaa5e9238d6b3cb1d9d3a83ed57c4ed954e1e541d7.pt": "b1cc92423266544c92c35ee28db9297a9a7aa274cf7ee2fb4ff98e3e0dfb4659",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "80177c57ccbd6b5e22248bbbf7532a542ffd2d33dc08a2c8d66d5dbaace24b18",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-94a487294b31df211cff3cf905f01292e532fdcf887f10bdaa27b8a29a5501da.pt": "a2e016da954bfa5afe3993d49a893dc48589b1d68006541ffb65f09976149e55",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "75ea10c576bd74874c22016240cc012f02b789a6ce6efdaf7af91cab8021d56a",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "fe3d6bb5c601641ac0a12e542c312c927388726222ae4f00b41c9644b814a5d9",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "1f29886b08ea2fe535ac5e93b6cbed2b21a44d4c29d6dab91d659fe9924f127d",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-d648c6ea24380d304bc0eb789574306706479b7cf4128af3791cce0a38cc1e7c.pt": "f6c899ac5b4c8ec59e664114b8a320058ab68f3863aa320551f830f40083779c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "dc064e2df2d6a3a554bfa9612f2e3e1c844d78b4678417ab002c4a2a9fede42f",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/P/pool.pt": "c0512b495dc9892bc9a08285a971e07bf108524f98c0cafdf93015321362e6ab"
          },
          "input_sha256": "ed0e5144a61120fb02f0bcce419f653f48d74263ce728515b24b3a53804124d6",
          "kind": "P",
          "logical_ridge": 17,
          "passed": true,
          "scope": {
            "contents": [
              "03e0e98918c56fc203ab585828aa63b0ee9a00146ef5eda0003e5c4ac8f79bc5",
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8b1cc7622e2221e2967ddbc7005384486b193c42e889eba0dc421ccbc2a8167f",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "c694edfeb49a8191860e422747afe75c5b58f2b0169273b385212ae555f21d5c",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32",
              "ff076aae73f4a2896b4a139a829092be641129173c94819156c53a7575bc0c58"
            ],
            "donor_loco_fits": 16,
            "forbidden_query_reads": 0,
            "post_rows": 2855,
            "pre_rows": 2855,
            "residual_units": "raw-12D-encoding",
            "visits": 64
          },
          "seconds": 1.2345638000042527,
          "task_id": "main/f0/shadowsocks/G0/outer"
        },
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/full-model.pt": "c887a386c55ac8549f3a43ac6ce5ef5b6e113692735adef261a4ab27959487c7",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "d0767f79a63223eb89d99cb57589b8e43b15defc705e3c8c60b850f318c13484",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "79e5a44b6a290e41362a0bc925641b7e74dc91fc6e44933a109e39961cbe3b6c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "1e821bbd798470630e70c7b2e2677318608b79223b7faef6cfea452fe19961a7",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "cc29c158bd7a4295cda7c62feb5456bd9e3f3f624f6604b63add489763c90b08",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "55d32b6c10ee5a17d6fa3f2271cd5705349edac18e47770fc17a0769ad077eeb",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-78077800b9943910e14100c819f5a6c42f0a46eddd85e2731217e684b5389bbc.pt": "9a2832452afce623ce3e8c88a27ce41feefca62bf80c57504fff0c2fad3b224c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "559bb726e68dbb1722cf7612a9a000981e0e2b4a83078ad49c705287f981f717",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "a2187bf078abbee25feaa87d0b3681304b4887290af05564def3f8254ae46d6a",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-8d5d47e1bcd8da7f71648bdaa5e9238d6b3cb1d9d3a83ed57c4ed954e1e541d7.pt": "69fbfe03433b852258f47547ba687fd128548c44e8518a4ec6cb3390eceb2f18",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "c9b492e812225b578d053b58c98d9a77d84c02bf6355d3f3dd67c1b9c17da0d6",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-94a487294b31df211cff3cf905f01292e532fdcf887f10bdaa27b8a29a5501da.pt": "faa643c8ff6b6fa6fad26d6498201367018b446d4e77f2aa18d9d8b81878c45b",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "cd8192e8c8bc3b8e7d020567c8f636e428dd8da62255809f591bb8f40901dd92",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "36febf180ddd9cb52c915dea23d318aeddfa2db73e8d8bc88da8ce5f4f0203ad",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "cffe7f4c6706beb9ee699a8de9a6483c1a5708b7bd54973cf5b4eb3e9a5cd33e",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-d648c6ea24380d304bc0eb789574306706479b7cf4128af3791cce0a38cc1e7c.pt": "7d96e1ec98e436034c725008a28442e5c940c98aefb70901b15dac6b3e0a4c07",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "e50ddc49e31b784061c84d280e49e6bbe9237383f58279df62b5b0b8a1216a91",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/shadowsocks/G0/outer/G/pool.pt": "49729553bbfacf9456caf914ec98b0c485266fe41658994daab9d5125a808a26"
          },
          "input_sha256": "0d8093a7755c371162cff65b0a15b74d13d9a64c9e060f4689e940df937ca41f",
          "kind": "G",
          "logical_ridge": 17,
          "passed": true,
          "scope": {
            "contents": [
              "03e0e98918c56fc203ab585828aa63b0ee9a00146ef5eda0003e5c4ac8f79bc5",
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8b1cc7622e2221e2967ddbc7005384486b193c42e889eba0dc421ccbc2a8167f",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "c694edfeb49a8191860e422747afe75c5b58f2b0169273b385212ae555f21d5c",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32",
              "ff076aae73f4a2896b4a139a829092be641129173c94819156c53a7575bc0c58"
            ],
            "donor_loco_fits": 16,
            "forbidden_query_reads": 0,
            "post_rows": 2855,
            "pre_rows": 2855,
            "residual_units": "raw-12D-encoding",
            "visits": 64
          },
          "seconds": 1.2572435999973095,
          "task_id": "main/f0/shadowsocks/G0/outer"
        }
      ],
      "probes": false,
      "seconds": 43.5509155999971,
      "task_id": "main/f0/shadowsocks/G0/outer",
      "training_views": true
    },
    {
      "kernels": [
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/full-model.pt": "491507d286a273c8a797b46c67183e40a7727eb2c4ebf4f8e631e1729f108c8e",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "fd755d6bd503bb99265033ccaf6bd55102b0afee7aeebda9c6a788491e58eb38",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "f2ba276d28634793ea2b93f618e47cd78fb2c8db75c34076a56b35d6e2e71839",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "6fa9f39a22370c24188a744c320bf31018693cf7503b864dfc04bcdf9e00c614",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "4a635f6d176d6c837f5746f1c0fa1c0ee321db397594fd2cb94e98fb7a0edea3",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "0df9746ac68d5187b934e2de2c499282fc16811a0af258d8ac24e49b9d1db1d0",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-78077800b9943910e14100c819f5a6c42f0a46eddd85e2731217e684b5389bbc.pt": "7b445e6c41abc73ea803fcf8d0b3b2dcc3dd6247076eb7ffff16af4d347f631d",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "141b378d381ea2e79de1831b76f0129ab2ed8c68d85a018d77ef747e8893ec20",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "14743e2038e7605877c0e4dddb605db82d065b2695fcc88e4dbfe4e7e7406fc5",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-8d5d47e1bcd8da7f71648bdaa5e9238d6b3cb1d9d3a83ed57c4ed954e1e541d7.pt": "d98bb20bbe3ff0b56cf8da7e99a763aeb6738ce406fec22a7eb17e239b3324bb",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "73c948cfbfddc3b82c16f8fd7a1e6bc528d211b809a6a880cc181a27bd54483b",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-94a487294b31df211cff3cf905f01292e532fdcf887f10bdaa27b8a29a5501da.pt": "735786d61808f189191f55a297b10a496d987e49c6d4699022e598e6a804dc51",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "29a6b4eb72c64e3633f6d6fde5908539733df2c3412fb78d1ccb77f68068a813",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "9d3dd3ed81b4dff1a4b892bebd2da7214c2454785a543aea2294e7536c99662f",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "edfc8c9acd5f77fe8638b1bd8365462dc02a49d2a2294f3e3e679126f5c2b606",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-d648c6ea24380d304bc0eb789574306706479b7cf4128af3791cce0a38cc1e7c.pt": "27b955ef884e2ca977e51606dfd0cf16d3ed731602af5eaf0d757689342bb163",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "7bf0af46128b0d7cfd1538662110b7711a8894abb259e7e7ebfc7c0886b55825",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/P/pool.pt": "e0a72ac6d3b626943def3dad1e778d7fd162cc470a18fc6858441d35d81a5146"
          },
          "input_sha256": "768d0a7eb3f61ba7b3d2351e53309bc52680a65803fcf7c2b8849e214905e0e8",
          "kind": "P",
          "logical_ridge": 17,
          "passed": true,
          "scope": {
            "contents": [
              "03e0e98918c56fc203ab585828aa63b0ee9a00146ef5eda0003e5c4ac8f79bc5",
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8b1cc7622e2221e2967ddbc7005384486b193c42e889eba0dc421ccbc2a8167f",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "c694edfeb49a8191860e422747afe75c5b58f2b0169273b385212ae555f21d5c",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32",
              "ff076aae73f4a2896b4a139a829092be641129173c94819156c53a7575bc0c58"
            ],
            "donor_loco_fits": 16,
            "forbidden_query_reads": 0,
            "post_rows": 3018,
            "pre_rows": 3018,
            "residual_units": "raw-12D-encoding",
            "visits": 64
          },
          "seconds": 1.3811129000023357,
          "task_id": "main/f0/vless/G0/outer"
        },
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/full-model.pt": "bc0245138984f7b8d6fedd3aaa8f7e63cf9cab29e436bbe6a10f2277dc8373b3",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "92b54058f34982bc2f844748c9ddc28920755ba8f7d8e1c63142b3e0b0da6de4",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "9691cec91a6e5bce4c0b11c7bf7aead54b6a447c75355f1f617b67e3c939021c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "1dbb264b909c62a5a432ec0e53d0b0044e1dc23619f8a62c75a5068c23b1abdd",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "418a5a5b5867b94835ffbcf6c6893084e31be51ee9f1dc93f5fdd53a25c3f5ae",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "3494f0c32eb5a1b1e508e2552eaa73eeafce289c3b9a64c65a19364cb54e1e19",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-78077800b9943910e14100c819f5a6c42f0a46eddd85e2731217e684b5389bbc.pt": "084ae191d5052cc15bb3f5e4e18c98d6f5625466a9f4e2aab2cf0fdafea00e44",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "9bf5bdf49292af3767797da9f335633b20ee3e7435c503e8838ca2deedcc4398",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "2658ff384641752c7cc026718097f87cbf4cc0ba203365b5b0a98df25d342601",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-8d5d47e1bcd8da7f71648bdaa5e9238d6b3cb1d9d3a83ed57c4ed954e1e541d7.pt": "1df8adede590ffafc162bfa14f86abb50f9492ff119cb2e81a4037a03353cef6",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "152ad055b17366676b16047d76f9bb1b54416297b8b54387a36b72b59fe2bb32",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-94a487294b31df211cff3cf905f01292e532fdcf887f10bdaa27b8a29a5501da.pt": "ee7ca845315ea71477fd823c56b264c21c416769cb09ee965bfeccd1de8922fd",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "8f5911db4f5f212b604848e8e902a3ab3fa8b909a7ac91ec3c95bf654df978aa",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "4a9be98702d12ca35b5f8941c86f26c2ee08adb78a78c242337fe715147c6f97",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "ae148021d1ea0fff65ff3cb291c04a491bf1a68cd631b37cf9c3241549349d69",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-d648c6ea24380d304bc0eb789574306706479b7cf4128af3791cce0a38cc1e7c.pt": "bb4f337fa7013683523c95bcaed15df8f0e6bf02a147ede47eb8bbc087885863",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "585b9f7d2fd61b211e07024a4fbc358cfd204f58874c323b697029979a54ff15",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vless/G0/outer/G/pool.pt": "58edeaebb4deb3796abaef8a8df80d2fde4a5dbb7b79e4bba263b8f8a7b050b9"
          },
          "input_sha256": "5033c5ed128877f74c7fe861eeef225feac059cd037135639335657bfb1778cf",
          "kind": "G",
          "logical_ridge": 17,
          "passed": true,
          "scope": {
            "contents": [
              "03e0e98918c56fc203ab585828aa63b0ee9a00146ef5eda0003e5c4ac8f79bc5",
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8b1cc7622e2221e2967ddbc7005384486b193c42e889eba0dc421ccbc2a8167f",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "c694edfeb49a8191860e422747afe75c5b58f2b0169273b385212ae555f21d5c",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32",
              "ff076aae73f4a2896b4a139a829092be641129173c94819156c53a7575bc0c58"
            ],
            "donor_loco_fits": 16,
            "forbidden_query_reads": 0,
            "post_rows": 3018,
            "pre_rows": 3018,
            "residual_units": "raw-12D-encoding",
            "visits": 64
          },
          "seconds": 1.4155305000022054,
          "task_id": "main/f0/vless/G0/outer"
        }
      ],
      "probes": false,
      "seconds": 44.12616049999633,
      "task_id": "main/f0/vless/G0/outer",
      "training_views": true
    },
    {
      "kernels": [
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/full-model.pt": "17f4dd8123299527e8595bbc41e8d164105b0555e2bea9a7d721c9d51e004947",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "0b62ca414d83b78a9c88cf148f12115653bcb5a4c28ae878f9ab30c0362f06fb",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "f24bc8851db0282e49055664967201be3504309c9e3d23f626989fc7a055292b",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "f97989c1d51e8bc54dcfd8a4566088f5fd4f523757483e94e3c48e417fb421e3",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "c5f61dc8199334fc67f70af1a2143ba711248e12f4d80db2d6c9e1343fc44f57",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "055929580e3a4381eeb15bc166fa9d426d5d8e2407c89303cd794e4baa2f4b4c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-78077800b9943910e14100c819f5a6c42f0a46eddd85e2731217e684b5389bbc.pt": "7aaa08ec0c719c29ef04980fa25cd701b61c2d18eb091c800f478b0d30fdcd42",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "44597caefa31eb9928cdb87a634f4e8c3b0891df0fad1caa6ca7ecc9984c7656",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "6ef5d99f3b6bc8fc433669712d93da6aefb1b92974c9eeea32d36e64b315af3a",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-8d5d47e1bcd8da7f71648bdaa5e9238d6b3cb1d9d3a83ed57c4ed954e1e541d7.pt": "7250fd66d33a25e0f0982a1742e35a0ca0430e67f502a7e1700cbc6acc642d8c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "c98e54c2b1349bc19732fac7566e84a239c076aa26019131e5a82c8daf046bdf",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-94a487294b31df211cff3cf905f01292e532fdcf887f10bdaa27b8a29a5501da.pt": "aa905a32febaeacc0db8a417685c4933c4088f01c454ce88919364175120fe4c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "2e2290141dd3df8597265a5dd0cc4a025c72181be13fd035f6ba67add84e2e03",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "f103d5d1ca3ce9389e33961f04ab294a440be1bdec72b865a5f4e422b53e51ae",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "81e2d15a90b4ad8cbd28d64240864a3cbd7cfb419d36ec5e45139d1bd0240054",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-d648c6ea24380d304bc0eb789574306706479b7cf4128af3791cce0a38cc1e7c.pt": "c5a9f372134f073acc929939fa8b641f80769fbc559a22cd32274ce8503866f9",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "0e6194ccaf23240fcdc2461d311fcd44b9513f80ef4ed249f85fec22893d0e85",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/P/pool.pt": "6b9b878d7b45f1a7e13eec65ba5275d504848caa83ebcd68ea9b967b6b646cd9"
          },
          "input_sha256": "e39fbc308d5c5834f09d64aa1a9a150b130fab70fe6199a448d6c630ea5ad258",
          "kind": "P",
          "logical_ridge": 17,
          "passed": true,
          "scope": {
            "contents": [
              "03e0e98918c56fc203ab585828aa63b0ee9a00146ef5eda0003e5c4ac8f79bc5",
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8b1cc7622e2221e2967ddbc7005384486b193c42e889eba0dc421ccbc2a8167f",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "c694edfeb49a8191860e422747afe75c5b58f2b0169273b385212ae555f21d5c",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32",
              "ff076aae73f4a2896b4a139a829092be641129173c94819156c53a7575bc0c58"
            ],
            "donor_loco_fits": 16,
            "forbidden_query_reads": 0,
            "post_rows": 3020,
            "pre_rows": 3020,
            "residual_units": "raw-12D-encoding",
            "visits": 64
          },
          "seconds": 1.540896899998188,
          "task_id": "main/f0/trojan/G0/outer"
        },
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/full-model.pt": "3c3992acff5a491d8c3377244626d2581a156094b1b5b024541d468638c245c8",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "a0091b9af540de84f959ac8ae226a5674f5a70bb516b6d62ae47a935c2e7b7c1",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "78425487e6adfd057c3783a58670f1a7f4699deb2b1481cbf88dddf78d88bb1e",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "3612ba649b36824d0cfcc563a3666f17bc4dd12e75a0f6329b8e8110f448b9cc",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "bc807749eaf440d4e162b387d5604c4cd9a991582dff1ef295cbfe6374b723b0",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "4b1a0b78b541c8f4a51d77d8c8bdfb0ec70dee6fe8dfb9bb1dd803e1ada6c544",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-78077800b9943910e14100c819f5a6c42f0a46eddd85e2731217e684b5389bbc.pt": "7378505e8417af76973a7b1c9f0c890f6cf70e43c369e27c007673ba17d6b11a",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "14d21f8f02caf3dca9d592586c0d4de3653382702e69556d7ef42c53319e3160",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "8743414b57cbdaec84c9c178d544e55ecb04d268cd23ee45771ff851bdf2839d",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-8d5d47e1bcd8da7f71648bdaa5e9238d6b3cb1d9d3a83ed57c4ed954e1e541d7.pt": "2e40cc7384cf9ac00b4991eb1460343958f868f742e501ad6995d1702fca64e1",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "41e36f312c81c85d86c9cf8ade90c8c4cd08ec8788267cbffaee187107004ab8",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-94a487294b31df211cff3cf905f01292e532fdcf887f10bdaa27b8a29a5501da.pt": "e6482572d47a334bd4e773c139078db58e6a8ac6a7cb151e9654204fb1167ff8",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "399b54d3860ce2c52c68209d454c0b764d1d0c23428907bb5fffabe26a3e87d9",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "df55454eb1dd8c43cae9f3403c7c1760e11a57d1fd5fb48d32627b71b468f212",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "17a432f1a23b8b7550a368a36afd066ca36c722ea8e8cda4856ccfa108c88221",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-d648c6ea24380d304bc0eb789574306706479b7cf4128af3791cce0a38cc1e7c.pt": "eb6aad34d32a0d82c43ef804dc5c7e8ab0dfb0cbf34a1acb56582cc98caeb343",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "745eb4ada68b14e47e602a0f70e9702bdc8ceeffac1d4f4e1ba97fcfb7b3a429",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/trojan/G0/outer/G/pool.pt": "08e0482c561497303373dcf74b1724ca15b7fb1b66320980f819bc4b23d1fe6a"
          },
          "input_sha256": "df8885901fb0ffdfe327f98a6671ba3d5c8185e5e5ec6c60327daa8c55da94d3",
          "kind": "G",
          "logical_ridge": 17,
          "passed": true,
          "scope": {
            "contents": [
              "03e0e98918c56fc203ab585828aa63b0ee9a00146ef5eda0003e5c4ac8f79bc5",
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8b1cc7622e2221e2967ddbc7005384486b193c42e889eba0dc421ccbc2a8167f",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "c694edfeb49a8191860e422747afe75c5b58f2b0169273b385212ae555f21d5c",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32",
              "ff076aae73f4a2896b4a139a829092be641129173c94819156c53a7575bc0c58"
            ],
            "donor_loco_fits": 16,
            "forbidden_query_reads": 0,
            "post_rows": 3020,
            "pre_rows": 3020,
            "residual_units": "raw-12D-encoding",
            "visits": 64
          },
          "seconds": 1.582326199997624,
          "task_id": "main/f0/trojan/G0/outer"
        }
      ],
      "probes": false,
      "seconds": 46.490769099997124,
      "task_id": "main/f0/trojan/G0/outer",
      "training_views": true
    },
    {
      "kernels": [
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/full-model.pt": "a5682f3fe4336732da2f59e81dc03e1c279bca0ab30716a3c174551c53be8ef8",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "ebc881a143c716d6c187bf42103575dc827c85286668a84753dae4dadc739c1b",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "6ba5adb2ffd664982539eff47dd6f3ea6ccf841b9d76023c304712ad7711aeb2",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "99ffe0727e359c72e7a9f8ed1c637ffe37a9bbbceedcafa487e859f238097732",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "84cb9376af0f6e8148594b980371257d42a89e09a5c3bbfb14732fe523a65aa6",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "3f70288d83715c56a3940e7f60ca89880ab653cac086f0bdfbeb3cf63940370c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-78077800b9943910e14100c819f5a6c42f0a46eddd85e2731217e684b5389bbc.pt": "86960b0eaf5609e518ce9dae312e7411a96c48b349616958ca3505ffe4c0aed2",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "23eb7f96e1213121d60c0c0e50eed9401cfad4f0958c633e755af3ddecdeb112",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "763d59047792fbb3b9c51a7195900429554b63c8ae305fb45e09e440538e25dc",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-8d5d47e1bcd8da7f71648bdaa5e9238d6b3cb1d9d3a83ed57c4ed954e1e541d7.pt": "cb18bc224858a644c85627ca65a5381688c698afb7a99b31c3f8aacd590084d0",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "e17d21c925d02a8c2982eae8570dcbbe67eeea306f4fd947354170da6d83e772",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-94a487294b31df211cff3cf905f01292e532fdcf887f10bdaa27b8a29a5501da.pt": "84684802001b5f46ad7fb9bade38a2d2d8ca5656f4da2b78c1ae567f52be73f5",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "8c89bcb035ab1f285f8ba90eb4166e6ede38431574ab3f7a4d927d6a21f40f90",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "e0bac5d026a7fec1a0dd66c4bcc19c7348e70a8adfdb8364b78e43d93057dca4",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "4be95e8098aad2e0d5764df6de94d7053efd4666b1c053baa98609becdf5ff94",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-d648c6ea24380d304bc0eb789574306706479b7cf4128af3791cce0a38cc1e7c.pt": "2739b1419f6377af78be639a91415a0ea36d414acfd283bb50b57c8a7b4935fa",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "f6f407bd2528528f490eec0276e4d336b4c7496dfd461657d0b417e0bdc27d67",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/P/pool.pt": "153021cdaffaa73a96db15b483fe0103ea03417a932349e9de94bbb03e795ad8"
          },
          "input_sha256": "5df0b7e39ee5af2750f6d9dae38814c5f331403cf5fdac85e82156fc619b2218",
          "kind": "P",
          "logical_ridge": 17,
          "passed": true,
          "scope": {
            "contents": [
              "03e0e98918c56fc203ab585828aa63b0ee9a00146ef5eda0003e5c4ac8f79bc5",
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8b1cc7622e2221e2967ddbc7005384486b193c42e889eba0dc421ccbc2a8167f",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "c694edfeb49a8191860e422747afe75c5b58f2b0169273b385212ae555f21d5c",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32",
              "ff076aae73f4a2896b4a139a829092be641129173c94819156c53a7575bc0c58"
            ],
            "donor_loco_fits": 16,
            "forbidden_query_reads": 0,
            "post_rows": 3060,
            "pre_rows": 3060,
            "residual_units": "raw-12D-encoding",
            "visits": 64
          },
          "seconds": 1.6643788000001223,
          "task_id": "main/f0/vmess/G0/outer"
        },
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/full-model.pt": "b9c0eb6d82533e6c4e66a8c8b16f3897777ad8852ebf3e39261280288bea04fa",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "e0bfbd473cf40fb5ed940496174321086a02d64d4dd1b7477e65702c70f4a7d8",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "ca618be12e18528e8d264c01d8c830c55e861595d485106bb0e8f68f6927d330",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "0a09ee1e3498857951b323e19e015c72d0d01e33109efbab53ce4f64738b8ded",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "95e63708e955748c5625820d47733ea9cd925665e7e5ff1caa395a4fe406e064",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "f7156224e85446b7eac02ffa21fad3ab3ac61919d05f77727d1fe5b178cfe5a3",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-78077800b9943910e14100c819f5a6c42f0a46eddd85e2731217e684b5389bbc.pt": "9b327415e864fa2e8bd41f7417cebb94c130d2cb2990d01241fc2b71fac2dba7",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "a367f1fcf855d76d451105e06230bdf826a6999dd1e06cc00813f55a50e3f0b0",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "d435c24733a3db083949e6a195eca55779660ee1f5936d56033ebdc2ae903836",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-8d5d47e1bcd8da7f71648bdaa5e9238d6b3cb1d9d3a83ed57c4ed954e1e541d7.pt": "3ab1ef0c86cf1a05f631398b5e2438c1c786d810d0c31f40013790399274867e",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "b6d1e9549df00a8fad9da9eeeb7fc411799343e8b418a177896a15bfaeff3747",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-94a487294b31df211cff3cf905f01292e532fdcf887f10bdaa27b8a29a5501da.pt": "ad29b196bd6bcc3e89bbb777f1163ac0578f1b25686d7beca1d3e7835ca56344",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "1b28f9ba9460932f70ada499d1018a59f08e0762d33fa5aef20baab32f9c84dc",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "9ca123ee484d8386632a64c815ba2c104ae7f7435f08b591afd3fb3cba0d5544",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "6d2b11453f0092b4ddff79f8e72af99038861e5f65205349810e37cccc6aabc0",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-d648c6ea24380d304bc0eb789574306706479b7cf4128af3791cce0a38cc1e7c.pt": "7b912712f97c04ce6c8dcf876a3a95c47ff6fd50946a7f79c8270d6feb3c6686",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "cf4d566546dd00b4f3c490fa61f9ecca9812b897cfd66f0955bab5e964f6ec7e",
            "outputs/context-conditional-channel-20261019/run-01/kernels/main/f0/vmess/G0/outer/G/pool.pt": "b1c44b66f0e55595e75851b5222a7e74bb64ab4c6617ccba23dada2a67baf4b6"
          },
          "input_sha256": "13730fc95ea870a84f73041fbaa564dbe1033c04ae156a58f3a29923e905b291",
          "kind": "G",
          "logical_ridge": 17,
          "passed": true,
          "scope": {
            "contents": [
              "03e0e98918c56fc203ab585828aa63b0ee9a00146ef5eda0003e5c4ac8f79bc5",
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8b1cc7622e2221e2967ddbc7005384486b193c42e889eba0dc421ccbc2a8167f",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "c694edfeb49a8191860e422747afe75c5b58f2b0169273b385212ae555f21d5c",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32",
              "ff076aae73f4a2896b4a139a829092be641129173c94819156c53a7575bc0c58"
            ],
            "donor_loco_fits": 16,
            "forbidden_query_reads": 0,
            "post_rows": 3060,
            "pre_rows": 3060,
            "residual_units": "raw-12D-encoding",
            "visits": 64
          },
          "seconds": 1.6854944000006071,
          "task_id": "main/f0/vmess/G0/outer"
        }
      ],
      "probes": false,
      "seconds": 46.52881780000462,
      "task_id": "main/f0/vmess/G0/outer",
      "training_views": true
    }
  ],
  "outer_four_seconds": 204.82260580000002,
  "passed": true,
  "pilot_LR_main": 32,
  "pilot_activity_seconds": 320.9375895999983,
  "pilot_ridge_logical_main": 248,
  "reason": "within_registered_budget",
  "selected_parallelism": 8,
  "source_cost": [
    {
      "kernels": [
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/full-model.pt": "6ce12cd5de30b124ff60fdf1d1ac8af8f29f9a5f490ff1dd429d6c68ab894e7a",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/legacy-model.pt": "b49e69efdb01f560ae997597bd9579104619782ab47b03ca20e46e193b9a010b",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "17dc31bcca5678573ddd801fe100152f242bf4646c4fb09146524f8537ff69fa",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "a9bf99561321794584e3f4a85ae663540733d11923c449733da948d28e1e0c75",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "cf1e0911dd4c4362b2231f3bbfe293847eece534c0fc77b8c5be741b055a2d0f",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "b883963bf9df6a67a5af31664ba9cb65639c5a595cc6f8289558017495668833",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "c48f54e3efbbe5e0bcd5229c456b8d389cf4f1b5fe142584ac56b8a3c615ff16",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "f8127451753abb7c1893f6f1ad697d17ff6f19d5d5951e1fbc5eefe240e38b3b",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "3ef0fd739af0aeff55e201e06e3f5e0a040581dd529290fa3fd9303bb7a54139",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "84b6e8ca4287ee6cc1253b3f0612e9c442e35ba46d0eefd6ed23191e9dd60406",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "7b35f1ff0e9e3e3f753bd1207dcb90dfb6470fdbd11d6072596f6ae1ae8d4c04",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "e3de502c854ee402199a344ccf93230f9f1875348e819a8b0d5abc95e34d98ef",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "7d55ab665ba0a7ed8a4d11b03c1d7791bc11f6f3599068bac4de1f1b4862a1de",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "bad749ef2e77d7e8ff3bae0c3bf9320575b419bb458b69ed83b27e1142ad6436",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/P/pool.pt": "3c9242f769441b3abb4c46b6942f3c38bdca2fcb0201ec2d42a99c81aff7c1a4"
          },
          "input_sha256": "7591e737c9914e543fd437a53493aa29bb8a8d6cab474a70e6a21bb03fd2ad4c",
          "kind": "P",
          "logical_ridge": 14,
          "passed": true,
          "scope": {
            "contents": [
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32"
            ],
            "donor_loco_fits": 12,
            "forbidden_query_reads": 0,
            "post_rows": 2274,
            "pre_rows": 2274,
            "residual_units": "raw-12D-encoding",
            "visits": 48
          },
          "seconds": 1.1730651000034413,
          "task_id": "source/f0/shadowsocks/G0/i0/vless"
        },
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/full-model.pt": "1ac5442aef72acc98ec6757500250e469ae436bf798416fc0b510607042377e5",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/legacy-model.pt": "6df0974ca4df1f291f506cfafb5597d1add593a03d0af4a863a3ece32318fe54",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "04a19dc1e1355f09ce84e5c1acffae1bc93f5a412aad8746c74bc65e72486d24",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "1e5906408346a07948f600752e162e06904b90c155a0a85b3dbfeee4fecb14b5",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "88c96914baf4322729230c36b8630eea4983e584a00e9d007b302c5ba8f0e61d",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "4bc9799c0a1f1a85de4d067785d45a66660a0ecac70c133e4cc023b86f993fc5",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "e6e294322b8a983d44ab52cd504c1bed578340a934105c39138a35f27c0ca615",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "c6d500e035165b9898836beaeabe3634d5c4e95d39c52a289599febd442a21da",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "a3ce677d48fd617d6857b33b5838b8ff2d082d64b93db88efc835c4784049355",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "80ae0bc40f6be572bb66c130b9f23dc921afd169c18fc985a91d74f5aaa5b855",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "547ccbf318e8e2f69fd77b2e7d02a7e54c2e8abe4c5dfff1daff41d7e7483088",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "a3fee232be93ab74bea145b3b8c69a8a1502dccc476c79d20c5843eac9c3c97c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "28a96071e5af97e0b8bb6bbd49758fb6e4ea7c5e104afe1627a196c471f64d1b",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "8badd4de3ab9991a80bde14df3f577090804578c6431c6ffa7c4fd2f3943b0f1",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/shadowsocks/G0/i0/vless/G/pool.pt": "a0bdad90b949e7e318ab67c4b48b6fb52f61b7a6436404959548ef8883f309cd"
          },
          "input_sha256": "6c995a680da5fda5c1b24dfba69f5bec7c7a00d66b4d41e08916b982140353e9",
          "kind": "G",
          "logical_ridge": 14,
          "passed": true,
          "scope": {
            "contents": [
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32"
            ],
            "donor_loco_fits": 12,
            "forbidden_query_reads": 0,
            "post_rows": 2274,
            "pre_rows": 2274,
            "residual_units": "raw-12D-encoding",
            "visits": 48
          },
          "seconds": 1.2299538000006578,
          "task_id": "source/f0/shadowsocks/G0/i0/vless"
        }
      ],
      "probes": true,
      "seconds": 2.8704111999977613,
      "task_id": "source/f0/shadowsocks/G0/i0/vless",
      "training_views": false
    },
    {
      "kernels": [
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/full-model.pt": "d6eb1b72a50df1b2dc90f2eda309f2e8dba35913d177e010420f76faadff7d5b",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/legacy-model.pt": "61ddb5e4b309bf2fc37df6089d5ef3c81147b94c2a1ca9a9a8ff00f95ec18dc3",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "4bb3de50186c419a642bfb1c3619789e465279526e5ce9157eeb71f2ee5e63a3",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "809b5ad0b51692c605a20b89f748c986c89df1d79231e6f3b47dab9d9f3d0bbb",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "71c0e4ba17026533a267e7087649fde51bbef6fb2876bea3bf20bce4b809eb6f",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "a022e04ea094cd5b20f783630d66d74e2e7233e2db9992fb4da98f32639e4215",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "17ef9634fcd6cb888e322fe155d959dfe0f681835622d155d28071dd171c1290",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "693e86a33854733434225d09527b9d9f93db28111c480523e9f251a2c47a1ea9",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "6b5b032f285058f7c54240398f5d3922c3790927a90ae058c8b1b2cdddfb91a2",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "20d589a9007fa607a229bbf17a3c22db392185bb07f8da09b74e2a31ab9ca44e",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "ed931fd0d7f1f0ad18e6541cb0432e4040f2603e6556b4a4624dd98e45851895",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "ad1d3a7324938d6610eeb701ec5d02da3879d3eb99dc83cf106b61e31f064a30",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "02a7e0f7a037cdc38a5df17a640d7c6932640b15d3d6862c65edda02e3247710",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "ed735c7944a8032de656b6bf24a80d0cf6eb8537b51a1380f95e72e3433b6767",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/P/pool.pt": "94032796e72c80b39322e6ba0d6ff8c8e244643209d2b2ea201ccfcc86f348c7"
          },
          "input_sha256": "1c016b1631281d0d3985e2b01d4b31cb7be9392844a6123edf40838f3f657c04",
          "kind": "P",
          "logical_ridge": 14,
          "passed": true,
          "scope": {
            "contents": [
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32"
            ],
            "donor_loco_fits": 12,
            "forbidden_query_reads": 0,
            "post_rows": 2246,
            "pre_rows": 2246,
            "residual_units": "raw-12D-encoding",
            "visits": 48
          },
          "seconds": 1.2368537000002107,
          "task_id": "source/f0/vless/G0/i0/trojan"
        },
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/full-model.pt": "5079818ce1cf99e4d05011359039c8dbf92a565385822332163ad0e18ad196dc",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/legacy-model.pt": "5958c7bcb002abd25cd1d31c1c8de1f54e6763f308a887d477b25b93d81beed0",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "87ff1ba58385fc0bbf10876e41ad99c8bf100ec1867d337305235c11bc459276",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "69590149a43ebd7660bed15155598566635fa968d89b46054734f5a8baf5f1e6",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "3de46cfa28b8530d4472a24d088d681f7e94bf9662a3305628ff5aab7eed4e80",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "12cd585c24cb66db6a2d102e36af86256df59c4f1bca7bf19813946597f99f5c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "0eb7ebf4f6369070c7381252e40ed79be0e2c9272499e050f0f19c6f3fcfc0dd",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "74921cc3868621eaea45e1cbf1ba280f8a44c06590cf987cb2f1379eee3a19e9",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "11a92d9461e06d3899eb4c92d0f23c11f2ff925d6344989af2bc65d8bb9fc203",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "a8c52c551a57be057569cb9368ec430bdd6d03574b4fd3352a2eeec2fe37960a",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "75fdfaeef6f67e143df7ac0071a66b6ca9dbc1341bbc198e01814493795391ac",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "e41a8a29d745edcd21bd73d76874f2e0f2224d026dd4a11f2760910c1d363856",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "48e8e43d26633cea3c706ea127a1eeec1bc07ff18069525b7886b9dc290be8f4",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "b20401989535706e9569a75ac733f26fbeb7decdedf49bccbce19b1722b31833",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vless/G0/i0/trojan/G/pool.pt": "0a6712fb5a8d12547cac271e2787b09624e4b6423edf63cf177e3ba4be4b0e70"
          },
          "input_sha256": "277d9f41b484e4d6d076d23803804b1a4db7d63c62c729daabd5dfd168964d82",
          "kind": "G",
          "logical_ridge": 14,
          "passed": true,
          "scope": {
            "contents": [
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32"
            ],
            "donor_loco_fits": 12,
            "forbidden_query_reads": 0,
            "post_rows": 2246,
            "pre_rows": 2246,
            "residual_units": "raw-12D-encoding",
            "visits": 48
          },
          "seconds": 1.285433600001852,
          "task_id": "source/f0/vless/G0/i0/trojan"
        }
      ],
      "probes": true,
      "seconds": 2.915768899998511,
      "task_id": "source/f0/vless/G0/i0/trojan",
      "training_views": false
    },
    {
      "kernels": [
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/full-model.pt": "02a46e753cc31a698cf6495ae79c53eb6065237a2e29dac0a21fb977985f5da5",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/legacy-model.pt": "0247a9fc626e9ae4ad7a7a9581608d6b0fd5d7241b68212129a3834459c73313",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "bcf0f0f1506d8ec3c3645c80294536c47faceb810e4f6c68b8b32c91bf6c3a27",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "349a33f253feda7e8efb19f2f317c990570996513ecb15f402ba525deb6c4bfc",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "6063019bfbe76908dceae11bba35cfb01bbc53a1461ffb728231076e2afdabcc",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "b936090410735a8235587f05a8037bc8bcdaf3932a19ba696050fc3ed2cb3412",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "fd1b526deabe646084757a735f9b044d3eeb87ffbf09a9997b031ccb87733243",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "7d7ea79d96a5702d5164bc82f60ccf162d6ef872c345c96b56e159bc40c967cc",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "9faecce38461e874c72faf85ed62f5b8fe2b8156341d575fa6e04891c503c587",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "c497a6d007797b63fd2ff5d29304c4e0cfcfdb92d4d0c90262bc6d164e722530",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "cf5b8101a80cb78cc6032759759e41ae22f1767d90f888c9a7238f643761df76",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "c584b068e4c76459dd5ec3889bf7f22dc2c5d450a33bce3deaf8f9f1462239ad",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "c285e7c45b28bab7033464640d2084be5344bf1935d2d840ae33de0ab18acdaf",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "a55b1ba13336c2e01d9379b96c8553b87625ad98944503b212ee7387744a7d00",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/P/pool.pt": "dc16d2dbd75dc804e0761c5ef87e284f70176da01a7dc612670a3add372d9f86"
          },
          "input_sha256": "4ef964b0fa57f82f7ab4f12263df71f1ca2432d54bd3006844fa68e6a1b6590a",
          "kind": "P",
          "logical_ridge": 14,
          "passed": true,
          "scope": {
            "contents": [
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32"
            ],
            "donor_loco_fits": 12,
            "forbidden_query_reads": 0,
            "post_rows": 2285,
            "pre_rows": 2285,
            "residual_units": "raw-12D-encoding",
            "visits": 48
          },
          "seconds": 1.17798419999599,
          "task_id": "source/f0/trojan/G0/i0/vmess"
        },
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/full-model.pt": "bd3d96224be4d9db42ff987706cba01b2fa4312afae450c3cae8271dfb48b4b8",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/legacy-model.pt": "047ef13df1a46eca25ef9485ef2b4629952b559fd2e68b82996d03997d853e2f",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "721ee93b3edc56de5ff002dfa7da22f150d2ae28bf461a5e7597e5c58c0aecf4",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "0a5cdd0243cfa7493e55ef32d92ab017ef62669c711e99b16f69bf5146df7fd8",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "77cf4f2189abd78bfd1e6a6136e3a176f69cec221f0e464773be1c94511a1d7a",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "6fb7325fc79fead441ace6aaa43280194dd7119f0f6ee734eddaaa592f00ac1d",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "b3aee40ab87e90d094c23f0c60cd9bf0929ba419bdd79e265c5b0c7906859c3a",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "f84e29a8c674d6bd432db2e761cad8ec7264651014ba4115007928ed4b74e9e1",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "19bdbd36cd0efa111ec5edeb222be157dbc393870ab2f6dd0cc19b3adc5149e3",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "a481a32d149748daa177734a0dad103a591e23811d940bfca1a524d55631f3f0",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "8cbf9c27b1a2526272b289cefa14aff83b17b78098cafa1614cd155599ed5d2c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "8e9f5b3b947ce33b312f1e69f64b613546a9f5dd1dbd76bdf7277898920e5579",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "ef9cd245db88f0f9ce8fb323513f89af9694d78b1933aef1101b27171d58cf07",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "7c6a3812627a3a25f93b0297e6c32b7a0300ef8781b2578104ff8b302d82950c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/trojan/G0/i0/vmess/G/pool.pt": "39b957fe253c3af9bb3926dae3ffc43fab9eccf7996e67434b634dd86ad7c5fc"
          },
          "input_sha256": "f5bdcfee60193e218c770e4c73bc8c85f6f6a5ee9c837f15cde7ee24214f2174",
          "kind": "G",
          "logical_ridge": 14,
          "passed": true,
          "scope": {
            "contents": [
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32"
            ],
            "donor_loco_fits": 12,
            "forbidden_query_reads": 0,
            "post_rows": 2285,
            "pre_rows": 2285,
            "residual_units": "raw-12D-encoding",
            "visits": 48
          },
          "seconds": 1.2826379999969504,
          "task_id": "source/f0/trojan/G0/i0/vmess"
        }
      ],
      "probes": true,
      "seconds": 2.956786499998998,
      "task_id": "source/f0/trojan/G0/i0/vmess",
      "training_views": false
    },
    {
      "kernels": [
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/full-model.pt": "b55778c5859f2e2cc084a6e3f6c77b6b293e64417c60884002e41250e0906969",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/legacy-model.pt": "09c1f81bb1b041d0060c5de5167e92e0cacbe94ac5e53d823d7124b06bdbf6ee",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "71e7e27811dc8a0aa8b8d84aeafd7dc41fb9330a280760c079d13cb75020131a",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "b26f9a91b8437e0d89fb855fda8619a56145668bb8e7600c3518a12d21b43c40",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "c1a00479327218cf00d30d64468fc87284d70fd4256fde2e8b9048f2838baa4c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "596efa8c22e9a6d5dcc463f32533724c7ce4e4dbe0954e1d21e096d2acadc82e",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "5b3e02c1cb759b2d7fbed66f48fcb28065805c7acb829a77ad38d9a6d53e2f9e",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "0bce5a3f323da82a0fa692033250ff2e12a72bfc0e6c0fafeac46e2bfacedfee",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "ceb551738c1a1b9899888345f03cb8ec068583203ebddc9e048e7e0145f9f64e",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "27463f5c0f1db639e03c3cb40a774836ea38e0233650d66eb597c8a150c4eff9",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "3dd817f1eb5b205beefb56cbd1524c243c6d6e582810d52d31cc7f3d2825896c",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "0f3cc8e642002cacd5660826f050cd8065d30cd92f76bb283d08303e201deaef",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "0f6b11f0e50c94f73b40529954aed9e4e75a39ad04a9c71cbe352356141a4140",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "11b25bc70de3d11c8e6d788efa1a126b880d359722005d9a7e0626b149f9d995",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/P/pool.pt": "87da4c2dc1f3dd340bf7ac9fb9fb2fd4a7604de65455f548f2df48ba7ef21a2b"
          },
          "input_sha256": "ffa6b292acbbd468850cebab583c4c1ad6177aa7dfbcba74c6a8ce8c738fb6b6",
          "kind": "P",
          "logical_ridge": 14,
          "passed": true,
          "scope": {
            "contents": [
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32"
            ],
            "donor_loco_fits": 12,
            "forbidden_query_reads": 0,
            "post_rows": 2145,
            "pre_rows": 2145,
            "residual_units": "raw-12D-encoding",
            "visits": 48
          },
          "seconds": 1.143931300000986,
          "task_id": "source/f0/vmess/G0/i0/shadowsocks"
        },
        {
          "files": {
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/full-model.pt": "84906657d2badb9236f81a561afa0df5a8d17d5872fcfad6e7259750774faa2b",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/legacy-model.pt": "b7160d59d0b251951f6838466d19c7759f8c5b80677bdbf8c4f81c6a19d04fa2",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-13f7bd3e4c140b4a7f19be6f362a48ea388b2a43ad6315ca7f288e66c7773475.pt": "38b04dd490cb94ea1626c6c19226692335811f2027d8e65d45e63b31be15f6e0",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-191a2ddc23c8e65f624e92435ef6caa693d2c2a10afad3a3a1954112b0b59e08.pt": "489bd5992627f47c8e6fbd6c9bb8137ce362430f2433ec47bc491007246b9a11",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-3b528c096c32236cb564c490496f3a77774647d902b92110f166c2fe6be52f48.pt": "1969896c0560b11c5dfcfabe0f7ec4b729c3e6a2138f0c0058d0f3255f4aa07d",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-570768c92343bf754fdc846b17f33fda41de39b60b7da9782584ddf219712c45.pt": "2a6b6fef972f3f520f569900eea8bd9f519b136fd92d59584d167e49c7b3c9ce",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-754e3cd6fa25c193e8012cb1cf050e397aacc18d5c8ddec0db7eeeb7c102e1b5.pt": "032b7d3644174cfa46f29aefa621dca62eaeaed6c4abab27c8de5f6305defe46",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-84d01a629c0795eb2f7545e53a190849dcebde4bbbcee2f3a32839e23760c7ef.pt": "a0ec271ac90714199d29b6c80080f23d86fe7bb6369382905e3de174747d6ce9",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-8a5a3bdac3b16bf2578abafdcb474f5041467bf2d6fc719015e630bc7322803d.pt": "54cdc792c08c5a2dc90b011e89bbfedfefe66bf632ae2e78d362037bcae22cc4",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-917e381b20f116bc904aa3c1ea7a3043fe8765e400d95395b8d711012330cc9d.pt": "1346a4fffbfd1b3945e440e09fb4b64431695561e73285458332fd7c3864789f",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-baf37d58312fc79ae9b2d811f4f137fe65e3056a5020b2cbf899cce14c28d882.pt": "baab8ddab42f2b541482bef69137e37c8c8b4209f8a8e6340f938225681efa34",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-bb64b6bf0d5edb3a124e8841eb78281f3fd5d686b8a8281019ee6b3ecf532b1f.pt": "4deb6afbf9e02398081d4013784fe5b6f95929fb6eb5b910b380a6522f8dedff",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-d0a759d22703a912a8e214c84cbda745157327dee5c7cab1c9b3252a223bde76.pt": "1d95c5af01ec6b5208525aa9d70607eace3355b1a875776b1dd0316596bea2a7",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/loco-fe5ac8a83993fef6c68231038669efa181bd8684cc3eb02db2f7c12ddcafc284.pt": "93f0b6c7f84a54715e84c8317236cec0c3c822324936a3d1e7b4bb684b30369f",
            "outputs/context-conditional-channel-20261019/run-01/kernels/source/f0/vmess/G0/i0/shadowsocks/G/pool.pt": "e46c0a78e7007a8fb8083a0ce85a79206101c75020189a262f9eb2ff931ffa08"
          },
          "input_sha256": "f495bee38e50a74e922cf00f4f745fb8fc655957089ccb2102426b647b92441a",
          "kind": "G",
          "logical_ridge": 14,
          "passed": true,
          "scope": {
            "contents": [
              "1bc2ddb53bf19362eadca1ba7b95e293faf69129c1f38ad1a755029f3b3cab1c",
              "41110e7af015f2b6bc7c6c824e79b6f4b84f51049cf66d0a64e9ce300342495e",
              "53d26ec9aefcb806634749d59236f4ab87ff28b75680df8fa8aaf0324c3f8482",
              "54e9943af48fc611f3cc52a2232d589121cf56cac0e0a44332f59a04e55613a5",
              "5acd898bfb64a26a6febb04794b23e23f28796cdd8ea67c4a5c11410f6eb0f6b",
              "63efc4b00af63d968deb18ffb9527762ad4f72a2ae115826498fc1b990a318ba",
              "87ec5fa81af209effb9d29d227daaa08513c4c8693a205f3c1f41f97dc8038d7",
              "8bf77501a4d4c21f4d0a871e6c855562866205dc37b040be37ee75b20e32a762",
              "997617d009cafa67978840c186c4b50575ed4fcac8b716d102df6348f1845ba9",
              "a3bbd8ee04fe02030a89c93f763813f27df56159840d9ae48d4a556ffb8e75a4",
              "f1b84021ae1ec6ebe45898a8a88df38c12ccae1739ec93ab3f644066c7592fb8",
              "fde959effad307c78014b799e8213002b13b0615076a0fc7da5be653e41fff32"
            ],
            "donor_loco_fits": 12,
            "forbidden_query_reads": 0,
            "post_rows": 2145,
            "pre_rows": 2145,
            "residual_units": "raw-12D-encoding",
            "visits": 48
          },
          "seconds": 1.2121040999991237,
          "task_id": "source/f0/vmess/G0/i0/shadowsocks"
        }
      ],
      "probes": true,
      "seconds": 2.8888856999983545,
      "task_id": "source/f0/vmess/G0/i0/shadowsocks",
      "training_views": false
    }
  ],
  "source_four_seconds": 66.44895309999993,
  "total_cap_seconds": 28800
}
```

### CUDA并发实测

```json
{
  "acceptance": "all models original NR2 gates; concurrent candidate adopted only if replay<=1e-10",
  "additional_LR_fits": 96,
  "cases": 32,
  "mean_GPU_utilization": 34.25,
  "models_per_second": {
    "1": 2.3281015822310294,
    "8": 2.6221042668607386,
    "32": 2.585278313612864
  },
  "passed": true,
  "peak_memory_MiB": 9386.0,
  "replay_errors": {
    "8": [
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0
    ],
    "32": [
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0,
      0.0
    ]
  },
  "selected_parallelism": 8,
  "streams": 8,
  "timings_seconds": {
    "1": 13.745104699999501,
    "8": 12.203938800004835,
    "32": 12.377777599998808
  }
}
```

并发仅改变数值执行，不新增方法候选；只有通过参数与原目标重放且吞吐更优的配置才启用。先导GPU占用不等于整个运行的平均占用；未监测的阶段不补造利用率。


## 7. 源内跨业务与概率诊断（不是实际H）

这部分是120个**合法源内伪目标任务**的离线共同真值诊断，不是实际目标H结果。每任务18训练内容、两个源144访问、伪目标C48访问、query24访问；query有16次校准业务新内容访问和8次未校准业务新内容访问。实际外层目标整部署不参与这些任务。

query内容从中心、其每个LOCO残差donor、尺度、CORAL及固定t=4探针全部排除。生成前封存全部模型/池/探针，真实post在生成封存后打开，标签仅在完整预测后评分。M=64评分流与M=8训练流独立；所有draw仍归于原访问，不是新内容。

| method    | subset   |   tasks |   query_exposures |   visits |   contents |   ALL167_crps_mean_standardized |   ALL167_energy |   T11_crps_mean_standardized |   Q60_crps_mean_standardized |   ALL167_coverage80 |   ALL167_coverage90 |   margin_MSE |   expected_CE |   real_CE |   signed_CE_gap |   absolute_expected_CE_gap |   zero_mass_expected_MAE |   mean_vs_center_MSE_standardized |
|:----------|:---------|--------:|------------------:|---------:|-----------:|--------------------------------:|----------------:|-----------------------------:|-----------------------------:|--------------------:|--------------------:|-------------:|--------------:|----------:|----------------:|---------------------------:|-------------------------:|----------------------------------:|
| CC-G-C    | C        |     120 |              1920 |      288 |         18 |                        2.257769 |        6.287324 |                     1.559445 |                     2.275125 |            0.311421 |            0.311421 |   323.099341 |     13.868946 |  0.396259 |       13.472686 |                  13.665395 |                 0.016872 |                          0.000000 |
| CC-G-C    | U        |     120 |               960 |      288 |         18 |                        2.262053 |        6.291407 |                     1.558949 |                     2.281045 |            0.311134 |            0.311134 |   323.390474 |     13.999733 |  0.920352 |       13.079381 |                  13.583225 |                 0.016872 |                          0.000000 |
| CC-G-I    | C        |     120 |              1920 |      288 |         18 |                        1.508934 |        4.921877 |                     0.452310 |                     1.241448 |            0.722714 |            0.789702 |   257.906283 |     11.650222 |  0.396259 |       11.253963 |                  11.338305 |                 0.009954 |                         46.591054 |
| CC-G-I    | U        |     120 |               960 |      288 |         18 |                        1.515132 |        4.899387 |                     0.463695 |                     1.252074 |            0.718008 |            0.784356 |   272.594323 |     13.407176 |  0.920352 |       12.486824 |                  12.675187 |                 0.009999 |                         46.785958 |
| CC-G-V    | C        |     120 |              1920 |      288 |         18 |                        1.472430 |        4.839463 |                     0.432339 |                     1.204621 |            0.772252 |            0.834656 |   273.242840 |     12.106508 |  0.396259 |       11.710248 |                  11.785181 |                 0.011836 |                         46.388780 |
| CC-G-V    | U        |     120 |               960 |      288 |         18 |                        1.477518 |        4.820890 |                     0.446011 |                     1.212985 |            0.766685 |            0.830495 |   286.179247 |     13.795997 |  0.920352 |       12.875646 |                  13.032609 |                 0.011936 |                         46.504623 |
| CC-P-C    | C        |     120 |              1920 |      288 |         18 |                        2.170284 |        9.136445 |                     0.440785 |                     1.666201 |            0.390887 |            0.390887 |   827.175060 |     18.121507 |  0.396259 |       17.725248 |                  18.018247 |                 0.000171 |                          0.000000 |
| CC-P-C    | U        |     120 |               960 |      288 |         18 |                        2.179243 |        9.149477 |                     0.443754 |                     1.670994 |            0.389970 |            0.389970 |   813.055270 |     18.553325 |  0.920352 |       17.632973 |                  18.248102 |                 0.000171 |                          0.000000 |
| CC-P-I    | C        |     120 |              1920 |      288 |         18 |                        1.163768 |        3.546992 |                     0.228924 |                     1.290517 |            0.655501 |            0.715566 |   211.013378 |      8.429212 |  0.396259 |        8.032953 |                   8.191787 |                 0.000409 |                         74.343999 |
| CC-P-I    | U        |     120 |               960 |      288 |         18 |                        1.167415 |        3.552078 |                     0.232295 |                     1.293937 |            0.655221 |            0.714340 |   229.357760 |      9.321756 |  0.920352 |        8.401404 |                   8.753139 |                 0.000409 |                         73.977800 |
| CC-P-SHUF | C        |     120 |              1920 |      288 |         18 |                        1.164217 |        3.548380 |                     0.229351 |                     1.291349 |            0.655567 |            0.715457 |   211.510902 |      8.467770 |  0.396259 |        8.071511 |                   8.226912 |                 0.000408 |                         74.385400 |
| CC-P-SHUF | U        |     120 |               960 |      288 |         18 |                        1.169072 |        3.561321 |                     0.234565 |                     1.295183 |            0.654160 |            0.713760 |   229.133904 |      9.346537 |  0.920352 |        8.426185 |                   8.774736 |                 0.000404 |                         74.155578 |
| CC-P-V    | C        |     120 |              1920 |      288 |         18 |                        1.117412 |        3.445991 |                     0.220316 |                     1.248850 |            0.685657 |            0.750561 |   218.173662 |      8.587669 |  0.396259 |        8.191409 |                   8.337794 |                 0.000413 |                         74.237763 |
| CC-P-V    | U        |     120 |               960 |      288 |         18 |                        1.122890 |        3.461098 |                     0.224844 |                     1.254081 |            0.684169 |            0.749545 |   235.366469 |      9.509545 |  0.920352 |        8.589193 |                   8.920783 |                 0.000407 |                         74.012585 |
| Legacy-G0 | C        |     120 |              1920 |      288 |         18 |                        2.265930 |        6.281873 |                     1.559310 |                     2.280739 |            0.310966 |            0.310966 |   328.068105 |     13.975003 |  0.396259 |       13.578744 |                  13.768283 |                 0.016872 |                          0.000000 |
| Legacy-G0 | U        |     120 |               960 |      288 |         18 |                        2.267900 |        6.276358 |                     1.557483 |                     2.284928 |            0.311196 |            0.311196 |   325.722646 |     14.011547 |  0.920352 |       13.091196 |                  13.599024 |                 0.016872 |                          0.000000 |
| Legacy-P0 | C        |     120 |              1920 |      288 |         18 |                        2.198397 |        9.150991 |                     0.443267 |                     1.681059 |            0.388323 |            0.388323 |   839.596550 |     17.801473 |  0.396259 |       17.405214 |                  17.699630 |                 0.000171 |                          0.000000 |
| Legacy-P0 | U        |     120 |               960 |      288 |         18 |                        2.205255 |        9.169793 |                     0.447445 |                     1.685574 |            0.388367 |            0.388367 |   824.075715 |     18.389165 |  0.920352 |       17.468813 |                  18.090171 |                 0.000171 |                          0.000000 |

CRPS与energy采用有限经验分布的M² V统计量；coverage是有限预测集合的描述值，不是潜在连续信道的严格覆盖保证。期望CE和真实CE的有符号差、绝对差同时保留；生成样本更容易被探针识别不等于生成更真实。

summary.parquet还保存query-deployment、role-target、deployment-cross和business层。**query_deployment才是该源内查询流量所属部署；role_target仅为组织角色。**源内科学指标不回写模型、K/M/seed或正式t，也不作为局部显著性放行门。


## 8. 完整实际H总体结果

| arm                   |   F1_all |     F1_U |     F1_C |   accuracy |       CE |    Brier |     CE_U |   Brier_U |   errors_U |   max_CE_U |   wrong_confidence_U |     CE_C |   Brier_C |   errors_C |   max_CE_C |   wrong_confidence_C |
|:----------------------|---------:|---------:|---------:|-----------:|---------:|---------:|---------:|----------:|-----------:|-----------:|---------------------:|---------:|----------:|-----------:|-----------:|---------------------:|
| CC-P-C                | 0.870075 | 0.852221 | 0.879002 |   0.870833 | 0.408886 | 0.195383 | 0.595334 |  0.290616 |   7.833333 |   5.587655 |             0.709980 | 0.315662 |  0.147767 |   7.666667 |   5.620379 |             0.704719 |
| CC-G-C                | 0.865685 | 0.835522 | 0.880767 |   0.868056 | 0.412681 | 0.201735 | 0.625807 |  0.308740 |   8.666667 |   5.323870 |             0.689009 | 0.306118 |  0.148233 |   7.166667 |   4.816977 |             0.737543 |
| CC-P-I                | 0.876382 | 0.858843 | 0.885151 |   0.877083 | 0.382166 | 0.187109 | 0.560875 |  0.277790 |   7.500000 |   5.272440 |             0.710037 | 0.292811 |  0.141768 |   7.250000 |   5.094924 |             0.686265 |
| CC-P-V                | 0.877890 | 0.858950 | 0.887361 |   0.878472 | 0.380119 | 0.185072 | 0.557460 |  0.273992 |   7.250000 |   5.417992 |             0.713135 | 0.291448 |  0.140613 |   7.333333 |   5.156206 |             0.676728 |
| CC-P-SHUF             | 0.878704 | 0.859080 | 0.888516 |   0.879167 | 0.381325 | 0.184454 | 0.560916 |  0.274176 |   7.416667 |   5.467585 |             0.706270 | 0.291529 |  0.139593 |   7.083333 |   5.200788 |             0.682860 |
| CC-G-I                | 0.875065 | 0.843756 | 0.890720 |   0.877778 | 0.374939 | 0.186144 | 0.564989 |  0.295951 |   8.166667 |   4.173110 |             0.683187 | 0.279914 |  0.131240 |   6.500000 |   4.564714 |             0.668785 |
| CC-G-V                | 0.876289 | 0.845280 | 0.891794 |   0.878472 | 0.383953 | 0.188457 | 0.582536 |  0.301846 |   8.083333 |   4.650109 |             0.728136 | 0.284662 |  0.131762 |   6.500000 |   4.778446 |             0.651418 |
| Z167-POS-S            | 0.864226 | 0.841563 | 0.875558 |   0.865972 | 0.422030 | 0.204817 | 0.633359 |  0.309596 |   8.250000 |   5.753805 |             0.712100 | 0.316365 |  0.152428 |   7.833333 |   5.541340 |             0.714895 |
| Z167-POS-RawPre-small | 0.872989 | 0.854099 | 0.882434 |   0.874306 | 0.405952 | 0.196937 | 0.596697 |  0.290626 |   7.416667 |   5.342655 |             0.727760 | 0.310579 |  0.150092 |   7.666667 |   5.336087 |             0.737809 |
| Z167-POS-P-small      | 0.872037 | 0.852386 | 0.881862 |   0.872917 | 0.406073 | 0.193825 | 0.592182 |  0.288317 |   7.833333 |   5.651993 |             0.702502 | 0.313019 |  0.146579 |   7.416667 |   5.672682 |             0.709376 |
| Z167-POS-G-small      | 0.868214 | 0.838343 | 0.883150 |   0.870833 | 0.414581 | 0.201204 | 0.627268 |  0.305768 |   8.500000 |   5.501228 |             0.694126 | 0.308237 |  0.148922 |   7.000000 |   4.895442 |             0.747839 |
| Z167-ALL-S            | 0.874833 | 0.855152 | 0.884673 |   0.876389 | 0.433992 | 0.191963 | 0.707526 |  0.294909 |   7.750000 |   7.757062 |             0.710449 | 0.297224 |  0.140489 |   7.083333 |   5.570693 |             0.709252 |
| Z167-ALL-RawPre-small | 0.879711 | 0.861532 | 0.888800 |   0.880556 | 0.430869 | 0.188947 | 0.703321 |  0.284788 |   7.250000 |   7.966918 |             0.687383 | 0.294643 |  0.141027 |   7.083333 |   5.365204 |             0.731876 |

F1_U来自完整六类混淆矩阵，先合并五内容折，再对四部署和三个遮蔽等权；不是把全部角色当独立样本平均，也不是只保留两类的二分类F1。

## 9. 六项预登记主比较

| candidate   | confirmatory   |   coverage |   delta_F1_U |     lower | positive_increment   | reference             |    upper | interpretation   |
|:------------|:---------------|-----------:|-------------:|----------:|:---------------------|:----------------------|---------:|:-----------------|
| CC-P-V      | True           |   0.991667 |     0.017387 | -0.001062 | False                | Z167-POS-S            | 0.038273 | 仍不确定         |
| CC-P-V      | True           |   0.991667 |     0.004851 | -0.012231 | False                | Z167-POS-RawPre-small | 0.022810 | 仍不确定         |
| CC-P-V      | True           |   0.991667 |     0.006564 | -0.009093 | False                | Z167-POS-P-small      | 0.022989 | 仍不确定         |
| CC-P-V      | True           |   0.991667 |     0.006729 | -0.011234 | False                | CC-P-C                | 0.025110 | 仍不确定         |
| CC-P-V      | True           |   0.991667 |     0.013670 | -0.006266 | False                | CC-G-V                | 0.037243 | 仍不确定         |
| CC-P-V      | True           |   0.991667 |    -0.000130 | -0.005408 | False                | CC-P-SHUF             | 0.006780 | 仍不确定         |

30全局内容按六业务分层，每类五内容共享重采样10000次；六比较Bonferroni99.1667%双侧区间，分位点0.0041666667/0.9958333333。区间条件于固定模型，不包含重训练变异，也不是外部盲测。不同项目分别限定整体效力、精确身份、分布生成和共同波动归因；不把某项正向区间挪给另一未通过命题。

## 10. 预登记解释性比较

| candidate   | confirmatory   |   coverage |   delta_F1_U |     lower | positive_increment   | reference             |    upper |
|:------------|:---------------|-----------:|-------------:|----------:|:---------------------|:----------------------|---------:|
| CC-P-V      | False          |   0.950000 |     0.000107 | -0.004893 | False                | CC-P-I                | 0.006970 |
| CC-G-V      | False          |   0.950000 |     0.001524 | -0.008691 | False                | CC-G-I                | 0.011086 |
| CC-P-C      | False          |   0.950000 |    -0.000165 | -0.005661 | False                | Z167-POS-P-small      | 0.006384 |
| CC-G-C      | False          |   0.950000 |    -0.002821 | -0.008663 | False                | Z167-POS-G-small      | 0.004769 |
| CC-P-V      | False          |   0.950000 |     0.003798 | -0.014503 | False                | Z167-ALL-S            | 0.022802 |
| CC-P-V      | False          |   0.950000 |    -0.002582 | -0.017621 | False                | Z167-ALL-RawPre-small | 0.011369 |

这些为95%解释性区间，不能在看结果后替换六项主家族或更换主候选。

## 11. 部署与业务分项

| target      | arm                   |   F1_all |     F1_U |     F1_C |   accuracy |       CE |    Brier |     CE_U |   Brier_U |   errors_U |   max_CE_U |   wrong_confidence_U |     CE_C |   Brier_C |   errors_C |   max_CE_C |   wrong_confidence_C |
|:------------|:----------------------|---------:|---------:|---------:|-----------:|---------:|---------:|---------:|----------:|-----------:|-----------:|---------------------:|---------:|----------:|-----------:|-----------:|---------------------:|
| shadowsocks | CC-P-C                | 0.825511 | 0.787025 | 0.844754 |   0.827778 | 0.487438 | 0.258332 | 0.774830 |  0.417684 |  11.333333 |   5.140609 |             0.730129 | 0.343742 |  0.178656 |   9.333333 |   5.373474 |             0.745668 |
| shadowsocks | CC-G-C                | 0.791730 | 0.712754 | 0.831218 |   0.800000 | 0.558881 | 0.292393 | 0.973641 |  0.516734 |  15.000000 |   6.129784 |             0.727360 | 0.351501 |  0.180223 |   9.000000 |   4.312085 |             0.747234 |
| shadowsocks | CC-P-I                | 0.840919 | 0.809546 | 0.856605 |   0.841667 | 0.452538 | 0.242424 | 0.722276 |  0.390574 |  10.333333 |   4.993187 |             0.728753 | 0.317669 |  0.168350 |   8.666667 |   4.425972 |             0.741913 |
| shadowsocks | CC-P-V                | 0.840960 | 0.811422 | 0.855728 |   0.841667 | 0.451350 | 0.239574 | 0.721107 |  0.384127 |  10.000000 |   5.488439 |             0.723708 | 0.316471 |  0.167297 |   9.000000 |   4.465848 |             0.729041 |
| shadowsocks | CC-P-SHUF             | 0.840919 | 0.809546 | 0.856605 |   0.841667 | 0.457381 | 0.242365 | 0.730137 |  0.388304 |  10.333333 |   5.745992 |             0.730877 | 0.321004 |  0.169396 |   8.666667 |   4.465480 |             0.744760 |
| shadowsocks | CC-G-I                | 0.802529 | 0.726258 | 0.840665 |   0.811111 | 0.501788 | 0.276466 | 0.873968 |  0.496770 |  14.000000 |   4.599583 |             0.713898 | 0.315699 |  0.166314 |   8.666667 |   3.707898 |             0.698771 |
| shadowsocks | CC-G-V                | 0.806128 | 0.742759 | 0.837813 |   0.813889 | 0.501583 | 0.276736 | 0.887043 |  0.498479 |  13.333333 |   4.881486 |             0.734620 | 0.308854 |  0.165865 |   9.000000 |   3.711475 |             0.686432 |
| shadowsocks | Z167-POS-S            | 0.804035 | 0.747764 | 0.832171 |   0.808333 | 0.556140 | 0.286555 | 0.945754 |  0.492166 |  13.333333 |   6.343563 |             0.734248 | 0.361332 |  0.183749 |   9.666667 |   5.332232 |             0.726576 |
| shadowsocks | Z167-POS-RawPre-small | 0.836671 | 0.798695 | 0.855659 |   0.838889 | 0.500813 | 0.256231 | 0.822301 |  0.427562 |  10.666667 |   5.685781 |             0.783072 | 0.340069 |  0.170566 |   8.666667 |   4.705017 |             0.764290 |
| shadowsocks | Z167-POS-P-small      | 0.828207 | 0.791767 | 0.846427 |   0.830556 | 0.485222 | 0.258005 | 0.771210 |  0.417829 |  11.000000 |   4.981180 |             0.735706 | 0.342228 |  0.178093 |   9.333333 |   5.338349 |             0.744426 |
| shadowsocks | Z167-POS-G-small      | 0.790710 | 0.709377 | 0.831377 |   0.800000 | 0.563868 | 0.291875 | 0.973726 |  0.508656 |  15.000000 |   6.488755 |             0.729156 | 0.358939 |  0.183484 |   9.000000 |   4.524492 |             0.758539 |
| shadowsocks | Z167-ALL-S            | 0.822852 | 0.781025 | 0.843765 |   0.827778 | 0.633505 | 0.264658 | 1.265328 |  0.469262 |  12.000000 |  14.158687 |             0.769819 | 0.317593 |  0.162355 |   8.666667 |   5.053792 |             0.720717 |
| shadowsocks | Z167-ALL-RawPre-small | 0.837248 | 0.797703 | 0.857021 |   0.838889 | 0.630672 | 0.254327 | 1.267061 |  0.434474 |  11.000000 |  15.882656 |             0.784470 | 0.312477 |  0.164253 |   8.333333 |   4.504444 |             0.747279 |
| vless       | CC-P-C                | 0.838992 | 0.832891 | 0.842043 |   0.838889 | 0.551165 | 0.240301 | 0.759549 |  0.339658 |   9.000000 |   7.246689 |             0.765065 | 0.446972 |  0.190622 |  10.333333 |   7.409837 |             0.738792 |
| vless       | CC-G-C                | 0.841787 | 0.827484 | 0.848939 |   0.841667 | 0.526585 | 0.243433 | 0.733144 |  0.331204 |   8.666667 |   6.483399 |             0.732629 | 0.423305 |  0.199548 |  10.333333 |   6.081173 |             0.745067 |
| vless       | CC-P-I                | 0.858084 | 0.842857 | 0.865697 |   0.858333 | 0.487345 | 0.221750 | 0.678249 |  0.311898 |   8.333333 |   6.576208 |             0.749862 | 0.391893 |  0.176676 |   8.666667 |   6.719067 |             0.750891 |
| vless       | CC-P-V                | 0.858171 | 0.839153 | 0.867680 |   0.858333 | 0.485166 | 0.219678 | 0.674444 |  0.310916 |   8.333333 |   6.613631 |             0.739791 | 0.390527 |  0.174059 |   8.666667 |   6.830828 |             0.730550 |
| vless       | CC-P-SHUF             | 0.860784 | 0.842638 | 0.869858 |   0.861111 | 0.485893 | 0.217215 | 0.675238 |  0.309132 |   8.333333 |   6.558140 |             0.743900 | 0.391220 |  0.171257 |   8.333333 |   6.968090 |             0.737633 |
| vless       | CC-G-I                | 0.868853 | 0.857620 | 0.874470 |   0.869444 | 0.454349 | 0.195146 | 0.588693 |  0.269079 |   7.333333 |   5.950778 |             0.681888 | 0.387176 |  0.158180 |   8.333333 |   8.378880 |             0.658856 |
| vless       | CC-G-V                | 0.872229 | 0.850083 | 0.883302 |   0.872222 | 0.463758 | 0.196253 | 0.586541 |  0.271413 |   7.666667 |   5.972968 |             0.671029 | 0.402366 |  0.158674 |   7.666667 |   9.141860 |             0.675677 |
| vless       | Z167-POS-S            | 0.850145 | 0.835817 | 0.857309 |   0.850000 | 0.528120 | 0.237098 | 0.732264 |  0.325207 |   8.333333 |   7.058065 |             0.757788 | 0.426048 |  0.193044 |   9.666667 |   7.178451 |             0.726349 |
| vless       | Z167-POS-RawPre-small | 0.850505 | 0.841216 | 0.855150 |   0.850000 | 0.515542 | 0.231732 | 0.715276 |  0.313847 |   8.000000 |   7.099466 |             0.764701 | 0.415675 |  0.190675 |  10.000000 |   7.071947 |             0.738998 |
| vless       | Z167-POS-P-small      | 0.844450 | 0.829258 | 0.852046 |   0.844444 | 0.542535 | 0.236044 | 0.741975 |  0.330293 |   9.000000 |   7.478172 |             0.750899 | 0.442815 |  0.188919 |   9.666667 |   7.713633 |             0.752282 |
| vless       | Z167-POS-G-small      | 0.844334 | 0.825535 | 0.853733 |   0.844444 | 0.530028 | 0.242292 | 0.742543 |  0.332093 |   9.000000 |   6.663110 |             0.722595 | 0.423771 |  0.197392 |   9.666667 |   6.191068 |             0.757037 |
| vless       | Z167-ALL-S            | 0.858269 | 0.843767 | 0.865520 |   0.858333 | 0.534257 | 0.226977 | 0.754477 |  0.314437 |   8.000000 |   7.439650 |             0.757487 | 0.424147 |  0.183248 |   9.000000 |   7.720097 |             0.731208 |
| vless       | Z167-ALL-RawPre-small | 0.866865 | 0.855382 | 0.872606 |   0.866667 | 0.522884 | 0.219983 | 0.742132 |  0.304008 |   7.333333 |   7.699977 |             0.772908 | 0.413260 |  0.177971 |   8.666667 |   7.543962 |             0.774879 |
| trojan      | CC-P-C                | 0.930608 | 0.932051 | 0.929887 |   0.930556 | 0.238603 | 0.109216 | 0.312126 |  0.134934 |   3.333333 |   5.456499 |             0.706599 | 0.201841 |  0.096357 |   5.000000 |   4.090380 |             0.657912 |
| trojan      | CC-G-C                | 0.933472 | 0.934998 | 0.932709 |   0.933333 | 0.216810 | 0.104738 | 0.279691 |  0.128514 |   3.666667 |   4.416705 |             0.651680 | 0.185369 |  0.092850 |   4.333333 |   3.074068 |             0.679005 |
| trojan      | CC-P-I                | 0.921856 | 0.927075 | 0.919246 |   0.922222 | 0.246200 | 0.115858 | 0.323425 |  0.142933 |   3.666667 |   4.965347 |             0.688453 | 0.207587 |  0.102320 |   5.666667 |   3.981744 |             0.623442 |
| trojan      | CC-P-V                | 0.916314 | 0.919165 | 0.914889 |   0.916667 | 0.249695 | 0.117394 | 0.330483 |  0.143705 |   3.666667 |   5.203495 |             0.696769 | 0.209302 |  0.104239 |   6.333333 |   4.012615 |             0.614604 |
| trojan      | CC-P-SHUF             | 0.921900 | 0.923027 | 0.921337 |   0.922222 | 0.250757 | 0.117041 | 0.335957 |  0.146126 |   3.666667 |   5.326138 |             0.700870 | 0.208157 |  0.102498 |   5.666667 |   4.087652 |             0.631253 |
| trojan      | CC-G-I                | 0.928595 | 0.926635 | 0.929576 |   0.927778 | 0.228697 | 0.116767 | 0.315126 |  0.164399 |   4.000000 |   2.945832 |             0.711908 | 0.185483 |  0.092950 |   4.666667 |   2.136688 |             0.656688 |
| trojan      | CC-G-V                | 0.925746 | 0.922575 | 0.927332 |   0.925000 | 0.236238 | 0.119941 | 0.334054 |  0.170552 |   4.000000 |   3.486793 |             0.712286 | 0.187330 |  0.094635 |   5.000000 |   2.025818 |             0.642789 |
| trojan      | Z167-POS-S            | 0.919048 | 0.926873 | 0.915135 |   0.919444 | 0.239495 | 0.120683 | 0.314413 |  0.151016 |   3.666667 |   4.699523 |             0.739479 | 0.202036 |  0.105516 |   6.000000 |   3.471794 |             0.650414 |
| trojan      | Z167-POS-RawPre-small | 0.922012 | 0.923926 | 0.921055 |   0.922222 | 0.240205 | 0.122665 | 0.304187 |  0.151175 |   3.333333 |   3.995677 |             0.738606 | 0.208214 |  0.108410 |   6.000000 |   3.598043 |             0.653150 |
| trojan      | Z167-POS-P-small      | 0.930577 | 0.931601 | 0.930065 |   0.930556 | 0.239170 | 0.108881 | 0.316964 |  0.136211 |   3.666667 |   5.624315 |             0.686400 | 0.200273 |  0.095216 |   4.666667 |   4.137556 |             0.672608 |
| trojan      | Z167-POS-G-small      | 0.933391 | 0.934998 | 0.932588 |   0.933333 | 0.217884 | 0.105439 | 0.282283 |  0.129666 |   3.666667 |   4.449785 |             0.651230 | 0.185684 |  0.093326 |   4.333333 |   3.019341 |             0.688341 |
| trojan      | Z167-ALL-S            | 0.922218 | 0.925948 | 0.920353 |   0.922222 | 0.225188 | 0.113915 | 0.297408 |  0.149566 |   4.333333 |   4.303186 |             0.715085 | 0.189079 |  0.096089 |   5.000000 |   3.333867 |             0.629115 |
| trojan      | Z167-ALL-RawPre-small | 0.922197 | 0.921711 | 0.922440 |   0.922222 | 0.223467 | 0.115072 | 0.287658 |  0.151156 |   4.333333 |   3.461561 |             0.689485 | 0.191372 |  0.097030 |   5.000000 |   3.384106 |             0.633779 |
| vmess       | CC-P-C                | 0.885190 | 0.856916 | 0.899327 |   0.886111 | 0.358338 | 0.173684 | 0.534829 |  0.270187 |   7.666667 |   4.506823 |             0.638125 | 0.270093 |  0.125432 |   6.000000 |   5.607827 |             0.676504 |
| vmess       | CC-G-C                | 0.895752 | 0.866852 | 0.910202 |   0.897222 | 0.348449 | 0.166377 | 0.516752 |  0.258509 |   7.333333 |   4.265591 |             0.644367 | 0.264298 |  0.120312 |   5.000000 |   5.800583 |             0.778868 |
| vmess       | CC-P-I                | 0.884670 | 0.855895 | 0.899057 |   0.886111 | 0.342580 | 0.168402 | 0.519550 |  0.265754 |   7.666667 |   4.555018 |             0.673081 | 0.254096 |  0.119726 |   6.000000 |   5.252912 |             0.628817 |
| vmess       | CC-P-V                | 0.896116 | 0.866059 | 0.911145 |   0.897222 | 0.334264 | 0.163644 | 0.503806 |  0.257221 |   7.000000 |   4.366401 |             0.692271 | 0.249493 |  0.116856 |   5.333333 |   5.315532 |             0.632718 |
| vmess       | CC-P-SHUF             | 0.891212 | 0.861111 | 0.906263 |   0.891667 | 0.331268 | 0.161193 | 0.502333 |  0.253140 |   7.333333 |   4.240072 |             0.649433 | 0.245736 |  0.115220 |   5.666667 |   5.281931 |             0.617794 |
| vmess       | CC-G-I                | 0.900284 | 0.864509 | 0.918171 |   0.902778 | 0.314922 | 0.156197 | 0.482169 |  0.253557 |   7.333333 |   3.196248 |             0.625054 | 0.231299 |  0.107517 |   4.333333 |   4.035388 |             0.660825 |
| vmess       | CC-G-V                | 0.901054 | 0.865702 | 0.918730 |   0.902778 | 0.334234 | 0.160896 | 0.522505 |  0.266939 |   7.333333 |   4.259187 |             0.794609 | 0.240099 |  0.107875 |   4.333333 |   4.234632 |             0.600775 |
| vmess       | Z167-POS-S            | 0.883677 | 0.855799 | 0.897616 |   0.886111 | 0.364364 | 0.174934 | 0.541005 |  0.269994 |   7.666667 |   4.914068 |             0.616883 | 0.276044 |  0.127404 |   6.000000 |   6.182882 |             0.756239 |
| vmess       | Z167-POS-RawPre-small | 0.882766 | 0.852558 | 0.897871 |   0.886111 | 0.367247 | 0.177120 | 0.545025 |  0.269923 |   7.666667 |   4.589697 |             0.624660 | 0.278358 |  0.130718 |   6.000000 |   5.969339 |             0.794798 |
| vmess       | Z167-POS-P-small      | 0.884912 | 0.856916 | 0.898910 |   0.886111 | 0.357365 | 0.172371 | 0.538580 |  0.268936 |   7.666667 |   4.524306 |             0.637003 | 0.266757 |  0.124089 |   6.000000 |   5.501188 |             0.668189 |
| vmess       | Z167-POS-G-small      | 0.904423 | 0.883464 | 0.914903 |   0.905556 | 0.346544 | 0.165210 | 0.510519 |  0.252658 |   6.333333 |   4.403263 |             0.673521 | 0.264556 |  0.121487 |   5.000000 |   5.846866 |             0.787437 |
| vmess       | Z167-ALL-S            | 0.895992 | 0.869866 | 0.909054 |   0.897222 | 0.343016 | 0.162300 | 0.512893 |  0.246373 |   6.666667 |   5.126726 |             0.599406 | 0.258078 |  0.120264 |   5.666667 |   6.175017 |             0.755966 |
| vmess       | Z167-ALL-RawPre-small | 0.892534 | 0.871334 | 0.903134 |   0.894444 | 0.346452 | 0.166407 | 0.516433 |  0.249514 |   6.333333 |   4.823477 |             0.502670 | 0.261461 |  0.124853 |   6.333333 |   6.028305 |             0.771568 |

### 最差部署

| arm                   | target      |     F1_U |     F1_C |     CE_U |   Brier_U |
|:----------------------|:------------|---------:|---------:|---------:|----------:|
| CC-G-C                | shadowsocks | 0.712754 | 0.831218 | 0.973641 |  0.516734 |
| CC-G-I                | shadowsocks | 0.726258 | 0.840665 | 0.873968 |  0.496770 |
| CC-G-V                | shadowsocks | 0.742759 | 0.837813 | 0.887043 |  0.498479 |
| CC-P-C                | shadowsocks | 0.787025 | 0.844754 | 0.774830 |  0.417684 |
| CC-P-I                | shadowsocks | 0.809546 | 0.856605 | 0.722276 |  0.390574 |
| CC-P-SHUF             | shadowsocks | 0.809546 | 0.856605 | 0.730137 |  0.388304 |
| CC-P-V                | shadowsocks | 0.811422 | 0.855728 | 0.721107 |  0.384127 |
| Z167-ALL-RawPre-small | shadowsocks | 0.797703 | 0.857021 | 1.267061 |  0.434474 |
| Z167-ALL-S            | shadowsocks | 0.781025 | 0.843765 | 1.265328 |  0.469262 |
| Z167-POS-G-small      | shadowsocks | 0.709377 | 0.831377 | 0.973726 |  0.508656 |
| Z167-POS-P-small      | shadowsocks | 0.791767 | 0.846427 | 0.771210 |  0.417829 |
| Z167-POS-RawPre-small | shadowsocks | 0.798695 | 0.855659 | 0.822301 |  0.427562 |
| Z167-POS-S            | shadowsocks | 0.747764 | 0.832171 | 0.945754 |  0.492166 |

### U业务F1

| business                             |   CC-G-C |   CC-G-I |   CC-G-V |   CC-P-C |   CC-P-I |   CC-P-SHUF |   CC-P-V |   Z167-ALL-RawPre-small |   Z167-ALL-S |   Z167-POS-G-small |   Z167-POS-P-small |   Z167-POS-RawPre-small |   Z167-POS-S |
|:-------------------------------------|---------:|---------:|---------:|---------:|---------:|------------:|---------:|------------------------:|-------------:|-------------------:|-------------------:|------------------------:|-------------:|
| bing.com::search_results_view        | 0.867637 | 0.864075 | 0.866999 | 0.844133 | 0.857673 |    0.859424 | 0.866847 |                0.854525 |     0.851956 |           0.867637 |           0.844133 |                0.866509 |     0.853689 |
| developer.mozilla.org::document_view | 0.751081 | 0.756158 | 0.771876 | 0.768709 | 0.764367 |    0.758811 | 0.761625 |                0.782533 |     0.785590 |           0.758407 |           0.768709 |                0.718776 |     0.722271 |
| github.com::repository_view          | 0.946961 | 0.939848 | 0.931653 | 0.919932 | 0.919841 |    0.919841 | 0.919841 |                0.933751 |     0.927705 |           0.946961 |           0.919932 |                0.935173 |     0.927705 |
| wikipedia.org::article_view          | 0.777576 | 0.773504 | 0.778102 | 0.847039 | 0.853770 |    0.853770 | 0.847977 |                0.836058 |     0.832160 |           0.796601 |           0.853112 |                0.821155 |     0.821155 |
| youtube.com::search_results_view     | 0.874044 | 0.902919 | 0.909816 | 0.889311 | 0.885311 |    0.890537 | 0.885311 |                0.916271 |     0.910178 |           0.880775 |           0.890975 |                0.922723 |     0.894354 |
| youtube.com::video_playback          | 0.795833 | 0.826030 | 0.813233 | 0.844200 | 0.872099 |    0.872099 | 0.872099 |                0.846057 |     0.823319 |           0.779679 |           0.837452 |                0.860256 |     0.830205 |

逐部署×遮蔽×业务F1见[tables/classes.md](tables/classes.md)。YouTube、MDN或某部署的负向分项不删去，也不以删除业务改善主结果。

## 12. 概率质量与错误翻转

| arm                   |     CE_U |   Brier_U |     CE_C |   Brier_C |   max_CE_U |   max_CE_C |   wrong_confidence_U |   wrong_confidence_C |
|:----------------------|---------:|----------:|---------:|----------:|-----------:|-----------:|---------------------:|---------------------:|
| CC-P-C                | 0.595334 |  0.290616 | 0.315662 |  0.147767 |   5.587655 |   5.620379 |             0.709980 |             0.704719 |
| CC-G-C                | 0.625807 |  0.308740 | 0.306118 |  0.148233 |   5.323870 |   4.816977 |             0.689009 |             0.737543 |
| CC-P-I                | 0.560875 |  0.277790 | 0.292811 |  0.141768 |   5.272440 |   5.094924 |             0.710037 |             0.686265 |
| CC-P-V                | 0.557460 |  0.273992 | 0.291448 |  0.140613 |   5.417992 |   5.156206 |             0.713135 |             0.676728 |
| CC-P-SHUF             | 0.560916 |  0.274176 | 0.291529 |  0.139593 |   5.467585 |   5.200788 |             0.706270 |             0.682860 |
| CC-G-I                | 0.564989 |  0.295951 | 0.279914 |  0.131240 |   4.173110 |   4.564714 |             0.683187 |             0.668785 |
| CC-G-V                | 0.582536 |  0.301846 | 0.284662 |  0.131762 |   4.650109 |   4.778446 |             0.728136 |             0.651418 |
| Z167-POS-S            | 0.633359 |  0.309596 | 0.316365 |  0.152428 |   5.753805 |   5.541340 |             0.712100 |             0.714895 |
| Z167-POS-RawPre-small | 0.596697 |  0.290626 | 0.310579 |  0.150092 |   5.342655 |   5.336087 |             0.727760 |             0.737809 |
| Z167-POS-P-small      | 0.592182 |  0.288317 | 0.313019 |  0.146579 |   5.651993 |   5.672682 |             0.702502 |             0.709376 |
| Z167-POS-G-small      | 0.627268 |  0.305768 | 0.308237 |  0.148922 |   5.501228 |   4.895442 |             0.694126 |             0.747839 |
| Z167-ALL-S            | 0.707526 |  0.294909 | 0.297224 |  0.140489 |   7.757062 |   5.570693 |             0.710449 |             0.709252 |
| Z167-ALL-RawPre-small | 0.703321 |  0.284788 | 0.294643 |  0.141027 |   7.966918 |   5.365204 |             0.687383 |             0.731876 |

上述max_CE是部署/遮蔽最大值的等权平均，单访问极值保存在scored-visits中；CE/Brier不能从argmax或F1反推。

| candidate   | reference             | is_U   |   visits |   repaired |   added_error |   both_wrong |   changed |   mean_CE_delta |   mean_Brier_delta |   net_repaired |
|:------------|:----------------------|:-------|---------:|-----------:|--------------:|-------------:|----------:|----------------:|-------------------:|---------------:|
| CC-G-C      | Z167-POS-G-small      | False  |      960 |          1 |             3 |           83 |         5 |       -0.002119 |          -0.000689 |             -2 |
| CC-G-C      | Z167-POS-G-small      | True   |      480 |          2 |             4 |          100 |         7 |       -0.001461 |           0.002972 |             -2 |
| CC-G-V      | CC-G-I                | False  |      960 |          5 |             5 |           73 |        10 |        0.004748 |           0.000522 |              0 |
| CC-G-V      | CC-G-I                | True   |      480 |          7 |             6 |           91 |        13 |        0.017547 |           0.005894 |              1 |
| CC-P-C      | Z167-POS-P-small      | False  |      960 |          1 |             4 |           88 |         6 |        0.002644 |           0.001187 |             -3 |
| CC-P-C      | Z167-POS-P-small      | True   |      480 |          2 |             2 |           92 |         5 |        0.003151 |           0.002299 |              0 |
| CC-P-V      | CC-G-V                | False  |      960 |          9 |            19 |           69 |        32 |        0.006786 |           0.008851 |            -10 |
| CC-P-V      | CC-G-V                | True   |      480 |         22 |            12 |           75 |        39 |       -0.025076 |          -0.027854 |             10 |
| CC-P-V      | CC-P-C                | False  |      960 |         12 |             8 |           80 |        22 |       -0.024214 |          -0.007154 |              4 |
| CC-P-V      | CC-P-C                | True   |      480 |         13 |             6 |           81 |        20 |       -0.037874 |          -0.016624 |              7 |
| CC-P-V      | CC-P-I                | False  |      960 |          6 |             7 |           81 |        13 |       -0.001363 |          -0.001155 |             -1 |
| CC-P-V      | CC-P-I                | True   |      480 |          3 |             0 |           87 |         4 |       -0.003415 |          -0.003798 |              3 |
| CC-P-V      | CC-P-SHUF             | False  |      960 |          3 |             6 |           82 |         9 |       -0.000081 |           0.001020 |             -3 |
| CC-P-V      | CC-P-SHUF             | True   |      480 |          2 |             0 |           87 |         4 |       -0.003457 |          -0.000184 |              2 |
| CC-P-V      | Z167-ALL-RawPre-small | False  |      960 |         19 |            22 |           66 |        44 |       -0.003194 |          -0.000414 |             -3 |
| CC-P-V      | Z167-ALL-RawPre-small | True   |      480 |         12 |            12 |           75 |        27 |       -0.145861 |          -0.010796 |              0 |
| CC-P-V      | Z167-ALL-S            | False  |      960 |         18 |            21 |           67 |        43 |       -0.005776 |           0.000124 |             -3 |
| CC-P-V      | Z167-ALL-S            | True   |      480 |         19 |            13 |           74 |        36 |       -0.150067 |          -0.020917 |              6 |
| CC-P-V      | Z167-POS-P-small      | False  |      960 |         11 |            10 |           78 |        22 |       -0.021570 |          -0.005967 |              1 |
| CC-P-V      | Z167-POS-P-small      | True   |      480 |         12 |             5 |           82 |        17 |       -0.034723 |          -0.014325 |              7 |
| CC-P-V      | Z167-POS-RawPre-small | False  |      960 |         18 |            14 |           74 |        36 |       -0.019131 |          -0.009479 |              4 |
| CC-P-V      | Z167-POS-RawPre-small | True   |      480 |         13 |            11 |           76 |        27 |       -0.039237 |          -0.016634 |              2 |
| CC-P-V      | Z167-POS-S            | False  |      960 |         21 |            15 |           73 |        40 |       -0.024917 |          -0.011816 |              6 |
| CC-P-V      | Z167-POS-S            | True   |      480 |         18 |             6 |           81 |        30 |       -0.075899 |          -0.035604 |             12 |

repaired表示参照错、候选对；added_error表示参照对、候选错。U行每比较480次查询暴露；C行960次角色暴露，不能称960次不同访问。F1依赖类别错误结构，不一定随净正确数同幅变化。分部署、业务和内容记录完整保存，见tables/error-flips-by-deployment.md、tables/error-flips-by-business.md及输出error-flips-by-content.parquet。

### 已知SS Bing零质量异常（不删除）

| arm                   | content_id                                           |   F |   p0_U_down |   Fpos_U_down | correct   |   prediction |   confidence |   true_probability |        CE |   input_max_abs_standardized |   POS_U_down_P50 |
|:----------------------|:-----------------------------------------------------|----:|------------:|--------------:|:----------|-------------:|-------------:|-------------------:|----------:|-----------------------------:|-----------------:|
| CC-P-C                | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.999777 |           0.999777 |  0.000223 |                    12.470765 |         8.891512 |
| CC-P-C                | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.977564 |           0.977564 |  0.022692 |                     7.132237 |         8.988696 |
| CC-P-C                | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            3 |     0.755630 |           0.010190 |  4.586333 |                    33.472775 |         8.799360 |
| CC-P-C                | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.848461 |           0.848461 |  0.164332 |                     4.890775 |         8.891374 |
| CC-G-C                | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.948811 |           0.948811 |  0.052546 |                    12.470765 |         8.891512 |
| CC-G-C                | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.982743 |           0.982743 |  0.017407 |                     7.132237 |         8.988696 |
| CC-G-C                | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            1 |     0.944857 |           0.021000 |  3.863236 |                    33.472775 |         8.799360 |
| CC-G-C                | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.868103 |           0.868103 |  0.141445 |                     4.890775 |         8.891374 |
| CC-P-I                | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.998966 |           0.998966 |  0.001034 |                    12.470765 |         8.891512 |
| CC-P-I                | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.978383 |           0.978383 |  0.021854 |                     7.132237 |         8.988696 |
| CC-P-I                | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            3 |     0.789015 |           0.011027 |  4.507398 |                    33.472775 |         8.799360 |
| CC-P-I                | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.864216 |           0.864216 |  0.145933 |                     4.890775 |         8.891374 |
| CC-P-V                | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.999785 |           0.999785 |  0.000215 |                    12.470765 |         8.891512 |
| CC-P-V                | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.974560 |           0.974560 |  0.025769 |                     7.132237 |         8.988696 |
| CC-P-V                | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            3 |     0.663591 |           0.002865 |  5.855081 |                    33.472775 |         8.799360 |
| CC-P-V                | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.858625 |           0.858625 |  0.152423 |                     4.890775 |         8.891374 |
| CC-P-SHUF             | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.999613 |           0.999613 |  0.000388 |                    12.470765 |         8.891512 |
| CC-P-SHUF             | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.974995 |           0.974995 |  0.025323 |                     7.132237 |         8.988696 |
| CC-P-SHUF             | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            3 |     0.946439 |           0.001126 |  6.789017 |                    33.472775 |         8.799360 |
| CC-P-SHUF             | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.853530 |           0.853530 |  0.158375 |                     4.890775 |         8.891374 |
| CC-G-I                | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.991169 |           0.991169 |  0.008870 |                    12.470765 |         8.891512 |
| CC-G-I                | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.890467 |           0.890467 |  0.116009 |                     7.132237 |         8.988696 |
| CC-G-I                | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            2 |     0.881361 |           0.100453 |  2.298061 |                    33.472775 |         8.799360 |
| CC-G-I                | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.802620 |           0.802620 |  0.219873 |                     4.890775 |         8.891374 |
| CC-G-V                | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.984383 |           0.984383 |  0.015740 |                    12.470765 |         8.891512 |
| CC-G-V                | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.884951 |           0.884951 |  0.122222 |                     7.132237 |         8.988696 |
| CC-G-V                | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            2 |     0.929571 |           0.067168 |  2.700562 |                    33.472775 |         8.799360 |
| CC-G-V                | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.821504 |           0.821504 |  0.196618 |                     4.890775 |         8.891374 |
| Z167-POS-S            | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.924768 |           0.924768 |  0.078212 |                    12.470765 |         8.891512 |
| Z167-POS-S            | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.896546 |           0.896546 |  0.109206 |                     7.132237 |         8.988696 |
| Z167-POS-S            | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            2 |     0.622827 |           0.000971 |  6.937344 |                    33.472775 |         8.799360 |
| Z167-POS-S            | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.816457 |           0.816457 |  0.202781 |                     4.890775 |         8.891374 |
| Z167-POS-RawPre-small | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.999766 |           0.999766 |  0.000234 |                    12.470765 |         8.891512 |
| Z167-POS-RawPre-small | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.953827 |           0.953827 |  0.047273 |                     7.132237 |         8.988696 |
| Z167-POS-RawPre-small | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            3 |     0.536665 |           0.001311 |  6.637015 |                    33.472775 |         8.799360 |
| Z167-POS-RawPre-small | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.849098 |           0.849098 |  0.163581 |                     4.890775 |         8.891374 |
| Z167-POS-P-small      | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.999604 |           0.999604 |  0.000396 |                    12.470765 |         8.891512 |
| Z167-POS-P-small      | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.977918 |           0.977918 |  0.022330 |                     7.132237 |         8.988696 |
| Z167-POS-P-small      | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            3 |     0.666668 |           0.011146 |  4.496694 |                    33.472775 |         8.799360 |
| Z167-POS-P-small      | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.848458 |           0.848458 |  0.164334 |                     4.890775 |         8.891374 |
| Z167-POS-G-small      | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.944324 |           0.944324 |  0.057286 |                    12.470765 |         8.891512 |
| Z167-POS-G-small      | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.979817 |           0.979817 |  0.020389 |                     7.132237 |         8.988696 |
| Z167-POS-G-small      | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            1 |     0.990712 |           0.001425 |  6.553914 |                    33.472775 |         8.799360 |
| Z167-POS-G-small      | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.871828 |           0.871828 |  0.137163 |                     4.890775 |         8.891374 |
| Z167-ALL-S            | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.982938 |           0.982938 |  0.017210 |                    12.470765 |         8.891512 |
| Z167-ALL-S            | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.987860 |           0.987860 |  0.012214 |                     4.050709 |         8.988696 |
| Z167-ALL-S            | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            5 |     1.000000 |           0.000000 | 29.674912 |                    42.491216 |         8.799360 |
| Z167-ALL-S            | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.910552 |           0.910552 |  0.093705 |                     4.890775 |         8.891374 |
| Z167-ALL-RawPre-small | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |    0.162791 |            36 | True      |            0 |     0.999857 |           0.999857 |  0.000143 |                    12.470765 |         8.891512 |
| Z167-ALL-RawPre-small | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |    0.121951 |            36 | True      |            0 |     0.989890 |           0.989890 |  0.010162 |                     4.050709 |         8.988696 |
| Z167-ALL-RawPre-small | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |    0.637931 |            21 | False     |            5 |     0.999997 |           0.000000 | 36.704759 |                    42.491216 |         8.799360 |
| Z167-ALL-RawPre-small | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |    0.104167 |            43 | True      |            0 |     0.935869 |           0.935869 |  0.066280 |                     4.890775 |         8.891374 |
| CC-P-C                | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.684294 |           0.684294 |  0.379368 |                     6.823467 |         8.900685 |
| CC-P-C                | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.998634 |           0.998634 |  0.001367 |                     9.307195 |         9.074177 |
| CC-P-C                | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | False     |            4 |     0.493023 |           0.311714 |  1.165668 |                     7.437274 |         8.993179 |
| CC-P-C                | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.777076 |           0.777076 |  0.252217 |                     5.225842 |         9.084777 |
| CC-G-C                | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.581878 |           0.581878 |  0.541495 |                     6.823467 |         8.900685 |
| CC-G-C                | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.987199 |           0.987199 |  0.012884 |                     9.307195 |         9.074177 |
| CC-G-C                | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | True      |            0 |     0.745478 |           0.745478 |  0.293729 |                     7.437274 |         8.993179 |
| CC-G-C                | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.697058 |           0.697058 |  0.360887 |                     5.225842 |         9.084777 |
| CC-P-I                | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.486055 |           0.486055 |  0.721433 |                     6.823467 |         8.900685 |
| CC-P-I                | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.996088 |           0.996088 |  0.003920 |                     9.307195 |         9.074177 |
| CC-P-I                | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | True      |            0 |     0.376835 |           0.376835 |  0.975947 |                     7.437274 |         8.993179 |
| CC-P-I                | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.739733 |           0.739733 |  0.301466 |                     5.225842 |         9.084777 |
| CC-P-V                | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.519432 |           0.519432 |  0.655019 |                     6.823467 |         8.900685 |
| CC-P-V                | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.996926 |           0.996926 |  0.003079 |                     9.307195 |         9.074177 |
| CC-P-V                | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | True      |            0 |     0.426441 |           0.426441 |  0.852282 |                     7.437274 |         8.993179 |
| CC-P-V                | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.772430 |           0.772430 |  0.258214 |                     5.225842 |         9.084777 |
| CC-P-SHUF             | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.528167 |           0.528167 |  0.638343 |                     6.823467 |         8.900685 |
| CC-P-SHUF             | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.997440 |           0.997440 |  0.002564 |                     9.307195 |         9.074177 |
| CC-P-SHUF             | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | True      |            0 |     0.402058 |           0.402058 |  0.911160 |                     7.437274 |         8.993179 |
| CC-P-SHUF             | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.761430 |           0.761430 |  0.272557 |                     5.225842 |         9.084777 |
| CC-G-I                | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.616087 |           0.616087 |  0.484367 |                     6.823467 |         8.900685 |
| CC-G-I                | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.979338 |           0.979338 |  0.020878 |                     9.307195 |         9.074177 |
| CC-G-I                | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | True      |            0 |     0.512069 |           0.512069 |  0.669297 |                     7.437274 |         8.993179 |
| CC-G-I                | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.494574 |           0.494574 |  0.704059 |                     5.225842 |         9.084777 |
| CC-G-V                | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.482419 |           0.482419 |  0.728943 |                     6.823467 |         8.900685 |
| CC-G-V                | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.979508 |           0.979508 |  0.020705 |                     9.307195 |         9.074177 |
| CC-G-V                | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | False     |            4 |     0.478496 |           0.357247 |  1.029327 |                     7.437274 |         8.993179 |
| CC-G-V                | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.334064 |           0.334064 |  1.096422 |                     5.225842 |         9.084777 |
| Z167-POS-S            | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | False     |            5 |     0.527423 |           0.354680 |  1.036539 |                     6.823467 |         8.900685 |
| Z167-POS-S            | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.995169 |           0.995169 |  0.004843 |                     9.307195 |         9.074177 |
| Z167-POS-S            | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | True      |            0 |     0.506957 |           0.506957 |  0.679330 |                     7.437274 |         8.993179 |
| Z167-POS-S            | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.642240 |           0.642240 |  0.442793 |                     5.225842 |         9.084777 |
| Z167-POS-RawPre-small | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.524749 |           0.524749 |  0.644834 |                     6.823467 |         8.900685 |
| Z167-POS-RawPre-small | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.998413 |           0.998413 |  0.001588 |                     9.307195 |         9.074177 |
| Z167-POS-RawPre-small | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | True      |            0 |     0.526987 |           0.526987 |  0.640580 |                     7.437274 |         8.993179 |
| Z167-POS-RawPre-small | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.759929 |           0.759929 |  0.274531 |                     5.225842 |         9.084777 |
| Z167-POS-P-small      | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.621851 |           0.621851 |  0.475055 |                     6.823467 |         8.900685 |
| Z167-POS-P-small      | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.998476 |           0.998476 |  0.001525 |                     9.307195 |         9.074177 |
| Z167-POS-P-small      | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | False     |            4 |     0.482871 |           0.337955 |  1.084844 |                     7.437274 |         8.993179 |
| Z167-POS-P-small      | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.777127 |           0.777127 |  0.252152 |                     5.225842 |         9.084777 |
| Z167-POS-G-small      | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.816015 |           0.816015 |  0.203322 |                     6.823467 |         8.900685 |
| Z167-POS-G-small      | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.983338 |           0.983338 |  0.016802 |                     9.307195 |         9.074177 |
| Z167-POS-G-small      | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | True      |            0 |     0.502976 |           0.502976 |  0.687213 |                     7.437274 |         8.993179 |
| Z167-POS-G-small      | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.714141 |           0.714141 |  0.336675 |                     5.225842 |         9.084777 |
| Z167-ALL-S            | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.635967 |           0.635967 |  0.452608 |                     6.823467 |         8.900685 |
| Z167-ALL-S            | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.999112 |           0.999112 |  0.000889 |                     9.307195 |         9.074177 |
| Z167-ALL-S            | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | False     |            5 |     0.998386 |           0.000000 | 21.257341 |                    42.304556 |         8.993179 |
| Z167-ALL-S            | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.813726 |           0.813726 |  0.206132 |                     3.914850 |         9.084777 |
| Z167-ALL-RawPre-small | https://www.bing.com/search?q=solar+system+facts     |  48 |    0.104167 |            43 | True      |            0 |     0.754261 |           0.754261 |  0.282016 |                     6.823467 |         8.900685 |
| Z167-ALL-RawPre-small | https://www.bing.com/search?q=solar+system+facts     |  44 |    0.090909 |            40 | True      |            0 |     0.999487 |           0.999487 |  0.000513 |                     9.307195 |         9.074177 |
| Z167-ALL-RawPre-small | https://www.bing.com/search?q=solar+system+facts     |  54 |    0.537037 |            25 | False     |            5 |     0.933152 |           0.000000 | 27.628219 |                    42.304556 |         8.993179 |
| Z167-ALL-RawPre-small | https://www.bing.com/search?q=solar+system+facts     |  46 |    0.152174 |            39 | True      |            0 |     0.874864 |           0.874864 |  0.133687 |                     3.914850 |         9.084777 |

## 13. C业务实践代价

```json
{
  "comparisons": [
    {
      "candidate": "CC-P-V",
      "deployment_C_cost": {
        "shadowsocks": -0.02355724459589296,
        "trojan": 0.0002459518696047436,
        "vless": -0.010371250486783187,
        "vmess": -0.013528594735467192
      },
      "overall_C_F1_cost": -0.011802784487134649,
      "passed": true,
      "reference": "Z167-POS-S"
    },
    {
      "candidate": "CC-P-V",
      "deployment_C_cost": {
        "shadowsocks": -0.00930085971910081,
        "trojan": 0.015176154315853433,
        "vless": -0.015634109234282323,
        "vmess": -0.012234831109241987
      },
      "overall_C_F1_cost": -0.005498411436692922,
      "passed": true,
      "reference": "Z167-POS-P-small"
    },
    {
      "candidate": "CC-P-V",
      "deployment_C_cost": {
        "shadowsocks": -6.903339469791862e-05,
        "trojan": 0.006166397135364525,
        "vless": -0.012530273973836067,
        "vmess": -0.013274227131475524
      },
      "overall_C_F1_cost": -0.004926784341161246,
      "passed": true,
      "reference": "Z167-POS-RawPre-small"
    }
  ],
  "deployment_limit": 0.02,
  "overall_limit": 0.01,
  "passed": true,
  "point_estimate_practice_screen_not_noninferiority": true,
  "primary_reference": "Z167-POS-S"
}
```

主筛查相对同表示S：C总体F1代价≤1个百分点、每部署≤2个百分点；同时列出相对P0和RawPre的成本。这是点估计实践筛查，不是统计非劣效结论。

## 14. 混淆矩阵、产物和复现

主候选12矩阵见[主候选混淆矩阵](confusion-matrices-main.md)；所有13方法的156矩阵见[完整混淆矩阵](confusion-matrices-all.md)。每矩阵行是真实六业务，列为预测六业务，每部署/遮蔽先合并五折120访问。

运行入口为eval/context_conditional_channel/run.py（如主调已生成）；数据/代码哈希和权限在manifests/contract.json；生成规则、种子和donor审计保留于kernels/views/source-predictions。正式predictions/complete.json必须先于H标签，scores/complete.json封存本轮统计输入与输出。本报告不执行重训练或重新选参。

## 15. 结论边界与停止规则

本轮给出的数据仍是历史同批四TCP部署的内部验证，H已被反复研究；没有验证未见协议、未见配置、跨日期、真实DIRECT或无索引在线分段。访问窗口依赖既有离线关联和browser观测；注册实体跨折审计不等于普遍物理TCP重建已经完成。

经验离散核不自动给真实目标所有原子正概率；必要可行解码、概率评分、恢复误差和F1分别评价。访问共享项不被解释成已识别的拥塞、握手或协议内部状态。协议与节点/路径未随机化，称为协议约束的部署条件模型，而非纯协议因果效应。

若整体有效但G或SHUF比较不确定，只保留已支持的效力并收紧机制归因；若不确定或不利，本轮按注册范围结项，不默认继续调K/M/seed/β。旧PQ1/PQ2区间和结果不改写，也不把不同轮分别通过的比较拼成同一方法全部通过。

## 16. 保留的停止/恢复记录

本阶段没有可报告的记录。
