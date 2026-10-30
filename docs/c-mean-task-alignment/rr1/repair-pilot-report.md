# CMA1-RR1：匿名目标接口修复与工程预算先导报告

本轮仅覆盖R0—R4。报告生成不代表完整业务实验完成；无论先导通过与否，均停止等待后续明确授权。

## 1 当前状态与旧停止记录

- 当前记录状态：`not_ready`。
- 原运行保持`P2_pilot_budget_stopped`，不改写旧合同、代码、trace、模型、预算失败或停止报告。
- 原24作用域、72校正／LR端点是待核验资产，不因旧complete存在就自动获得新版本资格。
- 本轮不创建全轮promotion，不补齐其余156作用域，不打开源内query或实际H。

旧预算记录：

| field | value |
| --- | --- |
| H_reads | 0 |
| activity_seconds | 2216.553820 |
| conservative_gate | 23040 |
| conservative_total_seconds | 29417.233967 |
| full_cap | 28800 |
| passed | False |
| pilot_activity_seconds | 2216.553821 |
| pilot_cap | 3600 |
| remaining_task_estimate | 20320.544119 |
| scoring_IO_and_LR_reserve | 6880.136030 |
| source_query_reads | 0 |
| target_U_training_numeric_reads | 0 |

## 2 冻结实验设计与本次工程差异

保留四TCP部署、30内容、480访问、23,566共同有效排他连接，原六业务、五折、60正式角色和120源内任务。保留167维H96/T11/Q60、12维编码偏置及其范围、M8损失、内容／四重复等权、97候选、原残差和必要可行域。

分类仍采用原槽位与质量、原尺度及t、同一L2／bias政策、CUDA FP64和原NR2数值门。不因接口修复而更换模型、损失、统计门限或预算政策。

允许的差异只包括：显式分离kernel_relation与target_mode；匿名目标从独立C-group-post袋取得；角色内严格缓存、同核多校正材料汇聚批处理、合并CPU转出，以及完全相同风险的验收证书复用。

| field | value |
| --- | --- |
| legacy_sources_unchanged | True |
| model_loss_numeric_threshold_changes | False |
| paired_candidate_batch_was_already_enabled | True |
| passed | True |

## 3 匿名目标接口和资格

| 臂 | 生成核 | 目标模式 | 目标来源 |
| --- | --- | --- | --- |
| P-Align | 原P | paired | C-paired的post字段 |
| P-GroupAlign | 原P（不换成G） | anonymous | C-group-post独立袋 |
| G-Align | 原G | anonymous | C-group-post独立袋 |

匿名目标仍为同内容4×4平方平均，等价于每个生成pre访问匹配post内容均值，加参数无关的post方差常数；不提前平均生成侧四次访问，不向匿名消费者交付跨侧重复访问桥。数学等价与资源路径合规分别验收。

目标路由测试：

| field | value |
| --- | --- |
| anonymous_source | C-group-post |
| kernel_relation_changed | False |
| model_fits | 0 |
| paired_hook_calls | 0 |
| passed | True |
| real_package_reads | 0 |
| rejected_requests | 5 |
| synthetic_only | True |

权限／负测试：

| field | value |
| --- | --- |
| passed | True |
| real_forbidden_payload_reads | 0 |

## 4 旧资产与逐臂复用

| field | value |
| --- | --- |
| endpoints | 72 |
| legacy_files | 10800 |
| new_scientific_fits | 0 |
| passed | True |
| scopes | 24 |

逐臂状态计数：

| arm | status | endpoints |
| --- | --- | --- |
| G-Align | reused_exact | 24 |
| P-Align | reused_exact | 24 |
| P-GroupAlign | replay_verified | 24 |

reused_exact / replay_verified / recomputed必须分别解释；pending和integrity_stop不视为成功，兼容端点不得为制造小数差异而重新拟合。

| role_id | kind | arm | status | target_mode | target_source | legacy_delta_sha256 | legacy_model_sha256 | training_fingerprint | new_fingerprint |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | source | P-Align | reused_exact | paired | C-paired | 1d98cc870bb37ed4 | 418ece95dbbc0387 | 4bd52ebd8afc6570 | e4747eaf4f5ba282 |
| source/f0/shadowsocks/G0/i0/vless | source | P-GroupAlign | replay_verified | anonymous | C-group-post | b2717c05e58da5c9 | 351f6b51c4918f8c | 73f2da87b731c630 | 095eb797714163a6 |
| source/f0/shadowsocks/G0/i0/vless | source | G-Align | reused_exact | anonymous | C-group-post | 3fa47fdd7a93c16f | 1ae3797dc4ac0d74 | ab4438b79f866ebc | f040a8e84cfa85db |
| source/f0/shadowsocks/G1/i0/vless | source | P-Align | reused_exact | paired | C-paired | 41255aafe3b3f083 | 1c83b408a0ea2e25 | c299a8d578ec38b9 | 29b27570d78ed4e6 |
| source/f0/shadowsocks/G1/i0/vless | source | P-GroupAlign | replay_verified | anonymous | C-group-post | 29af789ffbc9067a | 4811ecff00fd4fc0 | e80b61ffe29a6590 | 86c3bc244bfd8ac5 |
| source/f0/shadowsocks/G1/i0/vless | source | G-Align | reused_exact | anonymous | C-group-post | c8b380e6e08c60ad | 8fa5e187ead06718 | af590bf502566401 | 55c64a53c9ec05c1 |
| source/f0/shadowsocks/G2/i0/vless | source | P-Align | reused_exact | paired | C-paired | 5e389cee2ae05972 | b273ba3ead6686ac | 6d994411c389d577 | b460ab98facb7a2b |
| source/f0/shadowsocks/G2/i0/vless | source | P-GroupAlign | replay_verified | anonymous | C-group-post | 4131a34786b49d58 | 4288d05e21600247 | a6549c48d5e07f03 | ce79de2acea6cd8a |
| source/f0/shadowsocks/G2/i0/vless | source | G-Align | reused_exact | anonymous | C-group-post | 3308e737125a0da1 | 6b1ec49b35cf96fc | 187bf90118a7e8d8 | 4c870534171f0d03 |
| source/f0/vless/G0/i0/trojan | source | P-Align | reused_exact | paired | C-paired | 0fdc4c3bed08ad31 | a112b3f1d70d1c4f | 4ded11f74a8c01b1 | 4582dbe15cb5312c |
| source/f0/vless/G0/i0/trojan | source | P-GroupAlign | replay_verified | anonymous | C-group-post | 3d4595e19f599c07 | d246231008f0053b | e86e2fedd66995c8 | 38fa4b0e9cfc778b |
| source/f0/vless/G0/i0/trojan | source | G-Align | reused_exact | anonymous | C-group-post | d93a54ed3cc5e849 | a11186e3d8f43c7b | cbc940437c1b2764 | de5bb53beda94d1a |
| source/f0/vless/G1/i0/trojan | source | P-Align | reused_exact | paired | C-paired | ca8feb597eec13fb | 052676e510fa75da | a0b86488328e5188 | ec18da79c5f30f9c |
| source/f0/vless/G1/i0/trojan | source | P-GroupAlign | replay_verified | anonymous | C-group-post | befd7f24fa02355b | ad2082fc459be03d | 256f5baff8552466 | a09a8fc8722534b7 |
| source/f0/vless/G1/i0/trojan | source | G-Align | reused_exact | anonymous | C-group-post | e5d8517bbfa8d4fa | 3baf02b51005d565 | 56183eb2d82bf339 | b7bb2682ccffb696 |
| source/f0/vless/G2/i0/trojan | source | P-Align | reused_exact | paired | C-paired | 9b6f37c3933f5204 | f3ca6cf40500cfdb | 265add1b1900cbc7 | 02db5f11e87dc6e6 |
| source/f0/vless/G2/i0/trojan | source | P-GroupAlign | replay_verified | anonymous | C-group-post | 605394d448d7d96d | 7f3c8bb5c27eff5f | 04bb0d88cb63680e | 11704b495b5b04dd |
| source/f0/vless/G2/i0/trojan | source | G-Align | reused_exact | anonymous | C-group-post | 37b53650d9a69b28 | e095ca633361f90d | e7378825175d8aee | 2c85a7b820f63537 |
| source/f0/trojan/G0/i0/vmess | source | P-Align | reused_exact | paired | C-paired | d9e20aad0e36ba34 | ec057b7f620fbdd2 | e9192f131ad97503 | 04ac28789b85dd22 |
| source/f0/trojan/G0/i0/vmess | source | P-GroupAlign | replay_verified | anonymous | C-group-post | 7e2af95e11964da6 | 9b67ff8d23f3fd44 | ccb60b37c53c2503 | 1e6d28ac07ab035b |
| source/f0/trojan/G0/i0/vmess | source | G-Align | reused_exact | anonymous | C-group-post | 555b7fce34842a2a | e72505dcebefb0d9 | a7c6b672b25792dc | cc45c6869619376d |
| source/f0/trojan/G1/i0/vmess | source | P-Align | reused_exact | paired | C-paired | 6b95a5ebede7b22e | e1a4de257de299c0 | 155befa5e67adcc1 | 6a9763bc440cce29 |
| source/f0/trojan/G1/i0/vmess | source | P-GroupAlign | replay_verified | anonymous | C-group-post | 7e5a4c481400ab73 | 33c11cbb8d16c8c6 | 98ae19343cb1c18f | f5f16fa254778c81 |
| source/f0/trojan/G1/i0/vmess | source | G-Align | reused_exact | anonymous | C-group-post | f980a08c0aace712 | 6ffe23c985f8e851 | 405035771ae4ca31 | ae6b063d9feb68d0 |
| source/f0/trojan/G2/i0/vmess | source | P-Align | reused_exact | paired | C-paired | 3ab05ea4f277533c | a41b9e6d8cee0667 | f443a52916434297 | 56bbda03856e4016 |
| source/f0/trojan/G2/i0/vmess | source | P-GroupAlign | replay_verified | anonymous | C-group-post | a212d34e3a1bc8db | fafc5ae0c7ce3b78 | a4f6baf7ee47f267 | 7e19c849f5243cf6 |
| source/f0/trojan/G2/i0/vmess | source | G-Align | reused_exact | anonymous | C-group-post | 83758ca87f06809c | 8c16abd8ba6a0b21 | ef359213917776d6 | b1c16abf5b4d7943 |
| source/f0/vmess/G0/i0/shadowsocks | source | P-Align | reused_exact | paired | C-paired | 10c007cdf90be64b | f309bbb5213a2f8f | c81779a26c6a5b5b | ed24fddd6fcef342 |
| source/f0/vmess/G0/i0/shadowsocks | source | P-GroupAlign | replay_verified | anonymous | C-group-post | db66433145ba630b | 489be1c47206cb70 | cc14544a4c05fb00 | 1ae165a4d3961b63 |
| source/f0/vmess/G0/i0/shadowsocks | source | G-Align | reused_exact | anonymous | C-group-post | 082699c8a9dabb40 | 863b2f0a53dc0ddc | 1a5dd23474ee1f27 | 58ef2de30aa81273 |
| source/f0/vmess/G1/i0/shadowsocks | source | P-Align | reused_exact | paired | C-paired | f954595c3665fbde | 049297b4f3f204c6 | 1ea8bbe66463176e | d1ea58f774f8aa7d |
| source/f0/vmess/G1/i0/shadowsocks | source | P-GroupAlign | replay_verified | anonymous | C-group-post | 1eb1b2ca1fdb59c8 | 88210f3d6f087bce | 2e480f4697a9165f | 89938b3417eefc35 |
| source/f0/vmess/G1/i0/shadowsocks | source | G-Align | reused_exact | anonymous | C-group-post | 2a4351d78c3cc6e8 | 0eac9ac83cb0a922 | fc793eec0a93bd62 | ad6bed8e155448ef |
| source/f0/vmess/G2/i0/shadowsocks | source | P-Align | reused_exact | paired | C-paired | 9539521631d3c313 | 66a8f54b376c5399 | ff5c9ba64fa347c3 | 7a3bd9a6683beb70 |
| source/f0/vmess/G2/i0/shadowsocks | source | P-GroupAlign | replay_verified | anonymous | C-group-post | 5fc566c8ca986b78 | 41fcb9667a5cf441 | 02cd626f1d6b0a74 | 1e8e759d5aa48459 |
| source/f0/vmess/G2/i0/shadowsocks | source | G-Align | reused_exact | anonymous | C-group-post | 57737ffc500f94ef | 87979abbd76a6aa2 | 9c9931c36b6b5c76 | 6eb58020e9172c10 |
| main/f0/shadowsocks/G0/outer | outer | P-Align | reused_exact | paired | C-paired | 15cb872e55bb969c | fe861bca456e6043 | cd086e87a50b3ce5 | 9760c10ec3593ee1 |
| main/f0/shadowsocks/G0/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | 6976b5ab195c0dc2 | 590579ab4725fcb4 | 517e5db2e2075b57 | 0081a2b1b4043d7c |
| main/f0/shadowsocks/G0/outer | outer | G-Align | reused_exact | anonymous | C-group-post | a8c17b2f3b219855 | 7922e31521b40121 | df6ce02552a6e4e3 | 214616b222a3509d |
| main/f0/shadowsocks/G1/outer | outer | P-Align | reused_exact | paired | C-paired | bf58cd08d5163f66 | 8df6a7d957ed4dd4 | 30ca2b0ed9a9a359 | 5a5cb3124e17faa2 |
| main/f0/shadowsocks/G1/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | eab39ceb98811b2d | ba5211d63329981f | 41e9b231ef313816 | 6040c949b103731f |
| main/f0/shadowsocks/G1/outer | outer | G-Align | reused_exact | anonymous | C-group-post | a8c87adf1ed50129 | 4e40f8fd9011bd6a | 2ab2e0ea08fb2976 | 018ce11181e1de97 |
| main/f0/shadowsocks/G2/outer | outer | P-Align | reused_exact | paired | C-paired | f7d3d643ef7cf482 | 6d4655b1046a0b44 | 004be2e548e07b4e | 2b2eecc11f79588e |
| main/f0/shadowsocks/G2/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | c28b3ff0096106cc | c6cdc947994fe8d9 | 477620ebf68735e2 | 41f0443aa0a002a2 |
| main/f0/shadowsocks/G2/outer | outer | G-Align | reused_exact | anonymous | C-group-post | 5942158f93051a17 | 2bb21886d63f896b | 49a49b8eb976a15b | d23d060c58489d31 |
| main/f0/vless/G0/outer | outer | P-Align | reused_exact | paired | C-paired | 9095d3c431a6f28b | 283d2d311622ab85 | 5003f75c15cd963e | 60c5c7faf63492d5 |
| main/f0/vless/G0/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | 0198d983bf3172ae | caf04385242c670a | aa4cec0825af6a00 | 5405f38a4a3a305f |
| main/f0/vless/G0/outer | outer | G-Align | reused_exact | anonymous | C-group-post | 2608b133dc8e57bb | 72c1d0886292d3df | 6e7bfe81a36d8669 | 0ffaf9d93cde9188 |
| main/f0/vless/G1/outer | outer | P-Align | reused_exact | paired | C-paired | 4f0c5d75ef5fc137 | — | — | 48eae82c90bc620b |
| main/f0/vless/G1/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | 1871e7e8ce65102f | — | — | f6e177ab9e921721 |
| main/f0/vless/G1/outer | outer | G-Align | reused_exact | anonymous | C-group-post | 44b8424263b3d20a | — | — | aa861aea2e3fec48 |
| main/f0/vless/G2/outer | outer | P-Align | reused_exact | paired | C-paired | 0afcfde8641fba2a | — | — | 52dbd456a44e58f2 |
| main/f0/vless/G2/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | 5a47454d60a61dd8 | — | — | 7dc9c40d3cb9a90b |
| main/f0/vless/G2/outer | outer | G-Align | reused_exact | anonymous | C-group-post | 4c204104bdd8f9d9 | — | — | 5fcd9a6ad0e12633 |
| main/f0/trojan/G0/outer | outer | P-Align | reused_exact | paired | C-paired | d8b42956a0455183 | — | — | 234b6c291807fef4 |
| main/f0/trojan/G0/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | c46cb15b261f1951 | — | — | 2e147cd607186c13 |
| main/f0/trojan/G0/outer | outer | G-Align | reused_exact | anonymous | C-group-post | 5c33dc6818d8acf9 | — | — | b6da7bd1eaa0cb61 |
| main/f0/trojan/G1/outer | outer | P-Align | reused_exact | paired | C-paired | 85448b10d05cb176 | — | — | 39922b2f6de24752 |
| main/f0/trojan/G1/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | d4419803aa6dc79f | — | — | 8844c52a197d9c61 |
| main/f0/trojan/G1/outer | outer | G-Align | reused_exact | anonymous | C-group-post | 1fc7db27814c2aba | — | — | 47b5342dcfef3dd9 |
| main/f0/trojan/G2/outer | outer | P-Align | reused_exact | paired | C-paired | dd03b3c0fba15201 | — | — | e475615e6493c3c2 |
| main/f0/trojan/G2/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | 8627883c2556d3b4 | — | — | cd04802d7c4ad3d5 |
| main/f0/trojan/G2/outer | outer | G-Align | reused_exact | anonymous | C-group-post | 40cbd958884a633b | — | — | 28d7b2302033fd84 |
| main/f0/vmess/G0/outer | outer | P-Align | reused_exact | paired | C-paired | ce6e644c59043885 | — | — | 5fcfec31a9c16175 |
| main/f0/vmess/G0/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | b700286e4d364f01 | — | — | ff1bd1b35e47f52d |
| main/f0/vmess/G0/outer | outer | G-Align | reused_exact | anonymous | C-group-post | 580dbd20c816860c | — | — | c4e7215ac0509cd2 |
| main/f0/vmess/G1/outer | outer | P-Align | reused_exact | paired | C-paired | d036cf8f438cf5f8 | — | — | afb2528a04020914 |
| main/f0/vmess/G1/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | ac56801893142c5a | — | — | b129ffef4d77dfd1 |
| main/f0/vmess/G1/outer | outer | G-Align | reused_exact | anonymous | C-group-post | 2bf9e552a83ab231 | — | — | 15ce7a2bf3a314f8 |
| main/f0/vmess/G2/outer | outer | P-Align | reused_exact | paired | C-paired | 2fd5516534d68e17 | — | — | 7a5d24dc1b1df627 |
| main/f0/vmess/G2/outer | outer | P-GroupAlign | replay_verified | anonymous | C-group-post | 152ce669b47596ca | — | — | d76e2721b84da199 |
| main/f0/vmess/G2/outer | outer | G-Align | reused_exact | anonymous | C-group-post | 830a59fb3cb99116 | — | — | 2e0a3afae551d9a9 |

上表哈希仅展示前16位；完整来源、指纹、证书及逐臂决定保留在`compatibility/endpoint-decisions.parquet`与对应引用证书中。

## 5 材料逐值一致性与公平冷路径计时

材料兼容必须同时核对完整x/y/mass/mu/scale/t、行顺序和浮点路径；delta接近、类别相同或loss接近均不能代替。冷计算表示未命中新版派生产物缓存，不声称清空操作系统磁盘缓存。

尚无该项封存记录。

| role_id | kind | material_seconds | extra_overhead_seconds | passed | bit_exact | physical_LR_fits |
| --- | --- | --- | --- | --- | --- | --- |
| source/f0/shadowsocks/G0/i0/vless | source | 20.724464 | 0.000000 | True | True | 0 |
| source/f0/shadowsocks/G1/i0/vless | source | 22.290965 | 0.000000 | True | True | 0 |
| source/f0/shadowsocks/G2/i0/vless | source | 23.057769 | 0.000000 | True | True | 0 |
| source/f0/vless/G0/i0/trojan | source | 22.182689 | 0.000000 | True | True | 0 |
| source/f0/vless/G1/i0/trojan | source | 24.234406 | 0.000000 | True | True | 0 |
| source/f0/vless/G2/i0/trojan | source | 22.790523 | 0.000000 | True | True | 0 |
| source/f0/trojan/G0/i0/vmess | source | 22.531242 | 0.000000 | True | True | 0 |
| source/f0/trojan/G1/i0/vmess | source | 22.267411 | 0.000000 | True | True | 0 |
| source/f0/trojan/G2/i0/vmess | source | 22.658932 | 0.000000 | True | True | 0 |
| source/f0/vmess/G0/i0/shadowsocks | source | 22.491353 | 0.000000 | True | True | 0 |
| source/f0/vmess/G1/i0/shadowsocks | source | 23.422336 | 0.000000 | True | True | 0 |
| source/f0/vmess/G2/i0/shadowsocks | source | 22.448527 | 0.000000 | True | True | 0 |
| main/f0/shadowsocks/G0/outer | outer | 44.187973 | 0.000000 | True | True | 0 |
| main/f0/shadowsocks/G1/outer | outer | 40.976242 | 0.000000 | True | True | 0 |
| main/f0/shadowsocks/G2/outer | outer | 42.862325 | 0.000000 | True | True | 0 |
| main/f0/vless/G0/outer | outer | 42.509575 | 0.000000 | True | True | 0 |

原C-OOF和校正仍使用旧冷路径实测；不能把本轮读取旧池或旧delta的缓存秒数当成未运行156作用域的冷成本。新读取、排序、哈希或核验开销必须明确计入，不重复计算，也不能默认为免费。

## 6 实际活动时间、预计与恢复预算门

- 报告观察时累计活动：3416.833914秒；其中RR1：1200.098916秒；累计先导：3416.833917秒。
- RR1子上限20分钟，计入原1小时累计先导和8小时累计全轮；保守预计门仍为6.4小时。
- 预计采用108源内和48正式剩余作用域，各以该类旧OOF＋旧align＋新cold材料＋新开销最大值的1.5倍外推。
- 评分／I/O／LR预留保持1800＋0.25D；兼容pending成本未知时不能按0放行。

新版预算尚未封存，状态为not_ready；不填入推测值。

## 7 阶段与停止原因

| stage | passed | seconds | state |
| --- | --- | --- | --- |
| R0_inventory | True | 228.866040 | — |
| R1_engineering | True | 2.795718 | — |
| R2_compatibility | True | 511.267239 | — |

| file | type | reason | seconds |
| --- | --- | --- | --- |
| R3_material_replay-1792504424800583400.json | RuntimeError | RR1 cumulative repair 20min cap exhausted | 451.992301 |

## 8 结论与明确未执行范围

RR1即使全部工程、端点和预算通过，也只取得`ready_for_resume`资格；本轮终态仍为`awaiting_confirmation_full_resume`，必须等待后续全轮恢复确认。未完成、来源冲突或预算仍超门时保持停止，不自动增预算、少跑控制或放宽数值验收。

本报告没有新的源内query预测、实际H预测、F1、CE或Brier业务结果。材料重放、训练风险验收与预算通过不能解释成分类增量。独立M64 C复核、源内迁移和完整H五项比较只能在以后明确授权、全模型资格封存后执行。

源内冻结S教师含CORAL，而R迁移读出不含CORAL；后续报告须区分两者，不能横比绝对CE。历史H已经反复分析，恢复后仍是同批内部评价，不成为外部盲测。

- 新运行目录：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\rr1-01`。
- 旧运行目录（只读）：`F:\Program\VSCode\MyGit\ProxyAnalysis\outputs\c-mean-task-alignment-20261020\run-01`。
- 原24作用域／72端点及原停止记录保持来源归属；新引用证书不重贴旧文件哈希。
