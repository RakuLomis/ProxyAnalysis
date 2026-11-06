# KSI1：漂移核到分类训练信号的衔接——固定源内先导报告

日期：2026-11-04。本文汇总新先导已保存的结果，不覆盖KTA1的原分类、概率诊断、封存或停止记录。
本轮是源内回溯诊断；实际H、H-pre、query-pre和目标U训练数值不进入执行。source-query-post及既有标签仅在训练侧方向封存后用于离线说明，不更新原模型、材料质量或新方法。

## 1. 状态与执行范围

|项目|记录|
|---|---|
|执行通过|True|
|状态|pilot-complete-awaiting-full-budget|
|累计活动秒|942.148|
|累计活动分钟|15.702|
|报告输入|outputs/kernel-signal-interface-ksi1/run-01/pilot-summary.json|
|来源摘要SHA|400b704ecbfa39f3f218f366a4df2eaca2255d45bc56b6b41a25b4ec6d78cbb0|
|角色结果条数|12|
|有限数值验证任务|84|

角色重复和视图不是独立样本。固定先导12角色的三端点输入应为864行角色访问预测；每项比较288个角色访问事件，实际不同访问与内容键以P1表为准。

作用域计数：

```json
{
  "completed_query_roles": 12,
  "completed_training_roles": 12,
  "pilot_expected": 12,
  "source_metadata": 120
}
```

## 2. 固定模型、材料及训练风险

继承KTA1的K00P、K11P、K11Pperm三个冻结端点。原材料为1488行：X144、A144、N1152（144父×M8）、T48。只比较原实际N数组，X/A/T、标签、质量和mu/scale保持原字节，不用R6的M64前八视图替代训练M8。
N总质量为1/30，内部U/C各占一半。损失是原逐行质量加权CE之和；不再除以行数、父数、M8或类别数。保留167维输入、六类竞争、W-L2=.0025、bias不惩罚和原t=4坐标。

## 3. 冻结预测的概率、margin及错误翻转

|项目|记录|
|---|---|
|角色数|12|
|原预测行|864|
|比较行|864|
|每比较角色访问事件|288|
|不同访问键|96|
|不同内容键|6|
|新增模型／bootstrap|0／0|

|比较|子集|事件|修复|新增错|ΔCE|Δmargin|margin改善未修复|
|---|---|---|---|---|---|---|---|
|K11P−K00P|all|288|4|2|-0.023750|0.071027|22|
|K11P−K00P|U|96|2|2|-0.035048|0.067227|12|
|K11P−K00P|C|192|2|0|-0.018101|0.072927|10|
|K11Pperm−K00P|all|288|4|2|-0.012042|0.001040|19|
|K11Pperm−K00P|U|96|2|2|-0.021338|0.020489|9|
|K11Pperm−K00P|C|192|2|0|-0.007394|-0.008684|10|
|K11P−K11Pperm|all|288|3|3|-0.011708|0.069987|20|
|K11P−K11Pperm|U|96|2|2|-0.013711|0.046739|11|
|K11P−K11Pperm|C|192|1|1|-0.010706|0.081611|9|

ΔCE为candidate−reference，负数表示损失下降；完整gross改善/损害和四格分母见P1/CE-change-by-transition.csv。margin为真类logit减最大其他类logit；零margin不能直接判为错误，仍沿用原first-argmax。

逐访问原概率、margin、竞争类别、U→C/C→U及内容/部署/mask表保存在P1目录。这些是同一批冻结预测的描述性拆解，没有新增F1区间或独立验证。

## 4. 材料、梯度和曲率响应

固定K00接收器计算新旧N数据梯度差d。若直接使用原N质量，求解H0 v=−d；如果N先归一质量1，才另乘1/30。H0为原完整风险的1007维Hessian：1002个有L2的W参数加5个bias对比坐标。
训练侧梯度/方向先封存，之后评估真实源内query的CE和logit变化。qᵀv是平滑CE的局部响应，不是F1导数；完整s=1端点仅用于核对一阶近似失配，不能拿终态正负强行验收局部导数。

各角色实际结果（包含数值资格、弱信号或未完成状态；未运行角色不按零影响计）：

### source/f0/shadowsocks/G0/i1/vless

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/623742d19a66186b546f/training-response-complete.json",
    "sha256": "73c3501b1c11ba2382b294d481d08be9d7241270e108fd136efdbabea92c36d1"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/623742d19a66186b546f",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.5150739999953657,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 12.4643095000647
    },
    "role_id": "source/f0/shadowsocks/G0/i1/vless",
    "role_seconds": 13.117550373077393,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 6.661338147750939e-16,
      "HVP_relative_error": 5.6757082353211e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.055404380846775236,
        "dimensions": 167,
        "gradient_replay_error": 5.204170427930421e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.05632599132018802,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 8.677333270101415e-06,
        "objective": 0.11173037216696326,
        "objective_replay_error": 2.7755575615628914e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.05632599132018802,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.014420819686479224,
          "N_gradient": {
            "max_abs": 0.003258740288293429,
            "norm": 0.01887715112643507
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.11173037216696328,
          "total_gradient": {
            "max_abs": 8.677333270101415e-06,
            "norm": 3.3282437535819056e-05
          },
          "weighted_data_CE": 0.055404380846775264
        },
        {
          "N_CE": 0.021978699849125684,
          "N_gradient": {
            "max_abs": 0.21158413773799173,
            "norm": 0.5271867815121354
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.11928825232960975,
          "total_gradient": {
            "max_abs": 0.21267255574530078,
            "norm": 0.5258924861452966
          },
          "weighted_data_CE": 0.06296226100942173
        },
        {
          "N_CE": 0.01972684632273261,
          "N_gradient": {
            "max_abs": 0.053027938909352035,
            "norm": 0.11818924551736415
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.11703639880321667,
          "total_gradient": {
            "max_abs": 0.05292374735075473,
            "norm": 0.11477474737546743
          },
          "weighted_data_CE": 0.06071040748302865
        },
        {
          "N_CE": 0.029303256971688164,
          "N_gradient": {
            "max_abs": 0.4410191089669701,
            "norm": 0.8606161670348625
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.12498743855098737,
          "total_gradient": {
            "max_abs": 0.44023544128897185,
            "norm": 0.8609445753130661
          },
          "weighted_data_CE": 0.06950967134681038
        },
        {
          "N_CE": 0.013991086162195118,
          "N_gradient": {
            "max_abs": 0.0030593269702352223,
            "norm": 0.017522878162959426
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.10967526774149432,
          "total_gradient": {
            "max_abs": 6.653176527190671e-06,
            "norm": 3.298626995707817e-05
          },
          "weighted_data_CE": 0.05419750053731732
        },
        {
          "N_CE": 0.03148422100260985,
          "N_gradient": {
            "max_abs": 0.4448465881964775,
            "norm": 0.8801311900442853
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.12716840258190903,
          "total_gradient": {
            "max_abs": 0.4440629205184792,
            "norm": 0.8804000812396081
          },
          "weighted_data_CE": 0.07169063537773204
        },
        {
          "N_CE": 0.01714410031483157,
          "N_gradient": {
            "max_abs": 0.026715289513992595,
            "norm": 0.06781457276411954
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.11523334198666976,
          "total_gradient": {
            "max_abs": 0.026961091246716546,
            "norm": 0.06681857595030492
          },
          "weighted_data_CE": 0.05854424240870241
        },
        {
          "N_CE": 0.018713126795270867,
          "N_gradient": {
            "max_abs": 0.21574299177826117,
            "norm": 0.4643021695672849
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.11680236846710906,
          "total_gradient": {
            "max_abs": 0.21658390930790197,
            "norm": 0.4629306687028649
          },
          "weighted_data_CE": 0.06011326888914171
        },
        {
          "N_CE": 0.014920655551455698,
          "N_gradient": {
            "max_abs": 0.00371799566991999,
            "norm": 0.019390196849923172
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.1130098972232939,
          "total_gradient": {
            "max_abs": 4.730098967943558e-06,
            "norm": 2.7595465764402645e-05
          },
          "weighted_data_CE": 0.05632079764532654
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.021978699849125684,
          "N_old_loss": 0.014420819686479224,
          "alpha_equivalence_error": 1.1102230246251565e-16,
          "d": {
            "max_abs": 0.2126742709294937,
            "norm": 0.5258884184005217
          },
          "delta_N_loss": 0.00755788016264646,
          "linear_absolute_residual": 2.4147350785597155e-15,
          "linear_residual": 1.1354147673839936e-14,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.3903396776215448,
            "norm": 1.4665191486838118
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.01972684632273261,
          "N_old_loss": 0.014420819686479224,
          "alpha_equivalence_error": 7.632783294297951e-17,
          "d": {
            "max_abs": 0.05293219650293264,
            "norm": 0.1147896543371676
          },
          "delta_N_loss": 0.005306026636253387,
          "linear_absolute_residual": 1.1188966420050406e-15,
          "linear_residual": 2.113829986146616e-14,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.17996424361015476,
            "norm": 0.8493506100562127
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.11173037216696326,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.00186056308105052,
        "norm": 0.0028541994995848106
      },
      "residual_correction_equation": 3.997310937633056e-14,
      "seconds": 0.5366309999953955,
      "slot_gradients": [
        {
          "CE": 0.012543887344680524,
          "blocks": {
            "H96": {
              "max_abs": 0.002774668335437569,
              "norm": 0.011864696573626727
            },
            "Q60": {
              "max_abs": 0.001808178892740832,
              "norm": 0.011590060492951521
            },
            "T11": {
              "max_abs": 0.001426083716950627,
              "norm": 0.004884228735654282
            },
            "bias": {
              "max_abs": 0.0003008906863313225,
              "norm": 0.0005038393805655631
            }
          },
          "gradient": {
            "max_abs": 0.002774668335437569,
            "norm": 0.01729768977285999
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.01617945614535262,
          "blocks": {
            "H96": {
              "max_abs": 0.0028251695000125706,
              "norm": 0.01976683182409142
            },
            "Q60": {
              "max_abs": 0.0042323430658336315,
              "norm": 0.022930305066417283
            },
            "T11": {
              "max_abs": 0.004075527904327987,
              "norm": 0.01236892210403609
            },
            "bias": {
              "max_abs": 0.002094073563452226,
              "norm": 0.00272729644657091
            }
          },
          "gradient": {
            "max_abs": 0.0042323430658336315,
            "norm": 0.03281699118938338
          },
          "mass": 0.29999999999999993,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.014420819686479224,
          "blocks": {
            "H96": {
              "max_abs": 0.003077332012518471,
              "norm": 0.014054404488260567
            },
            "Q60": {
              "max_abs": 0.003258740288293429,
              "norm": 0.011765047868469528
            },
            "T11": {
              "max_abs": 0.0018127124778166146,
              "norm": 0.004503372683452345
            },
            "bias": {
              "max_abs": 0.00022713991854203365,
              "norm": 0.00035189807783753217
            }
          },
          "gradient": {
            "max_abs": 0.003258740288293429,
            "norm": 0.01887715112643507
          },
          "mass": 0.03333333333333333,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.012260217670262901,
          "blocks": {
            "H96": {
              "max_abs": 0.005707442464689195,
              "norm": 0.021885345924743577
            },
            "Q60": {
              "max_abs": 0.005654019912203945,
              "norm": 0.02730764350721879
            },
            "T11": {
              "max_abs": 0.005292161714499411,
              "norm": 0.014306995626912802
            },
            "bias": {
              "max_abs": 0.002474826231450503,
              "norm": 0.003136804395415829
            }
          },
          "gradient": {
            "max_abs": 0.005707442464689195,
            "norm": 0.037936861043668876
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.012068466998681462,
          "blocks": {
            "H96": {
              "max_abs": 0.002256611290469864,
              "norm": 0.010616395020341115
            },
            "Q60": {
              "max_abs": 0.0016711946774158617,
              "norm": 0.01074944057892742
            },
            "T11": {
              "max_abs": 0.0011936223478166575,
              "norm": 0.004310644375227413
            },
            "bias": {
              "max_abs": 0.00028948042431514156,
              "norm": 0.0004780333453414507
            }
          },
          "gradient": {
            "max_abs": 0.002256611290469864,
            "norm": 0.01571841234974936
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.015878644390808747,
          "blocks": {
            "H96": {
              "max_abs": 0.0029344296476464947,
              "norm": 0.019764801651871788
            },
            "Q60": {
              "max_abs": 0.004442940407408133,
              "norm": 0.02279484247133756
            },
            "T11": {
              "max_abs": 0.00417073037181126,
              "norm": 0.012755076614557662
            },
            "bias": {
              "max_abs": 0.0019340271913342168,
              "norm": 0.002556235016254195
            }
          },
          "gradient": {
            "max_abs": 0.004442940407408133,
            "norm": 0.032855418800138404
          },
          "mass": 0.29999999999999993,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.013991086162195118,
          "blocks": {
            "H96": {
              "max_abs": 0.0030593269702352223,
              "norm": 0.012848632257949287
            },
            "Q60": {
              "max_abs": 0.002943513937017745,
              "norm": 0.010904187901696944
            },
            "T11": {
              "max_abs": 0.002005733968632909,
              "norm": 0.004777577437489945
            },
            "bias": {
              "max_abs": 0.0003731717217766611,
              "norm": 0.00048718399725186965
            }
          },
          "gradient": {
            "max_abs": 0.0030593269702352223,
            "norm": 0.017522878162959426
          },
          "mass": 0.03333333333333333,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.01225930298563199,
          "blocks": {
            "H96": {
              "max_abs": 0.005785321091821419,
              "norm": 0.021997694902320588
            },
            "Q60": {
              "max_abs": 0.005637240202648645,
              "norm": 0.02739357586038274
            },
            "T11": {
              "max_abs": 0.005255320363357066,
              "norm": 0.014148224639901983
            },
            "bias": {
              "max_abs": 0.002464894411220388,
              "norm": 0.0031532684664414305
            }
          },
          "gradient": {
            "max_abs": 0.005785321091821419,
            "norm": 0.03800555146181553
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.01268059617253156,
          "blocks": {
            "H96": {
              "max_abs": 0.0027438622140497928,
              "norm": 0.011660946392791364
            },
            "Q60": {
              "max_abs": 0.0019350485336171379,
              "norm": 0.011524495777945338
            },
            "T11": {
              "max_abs": 0.0013339361480927637,
              "norm": 0.004854080547157963
            },
            "bias": {
              "max_abs": 0.0003595809791086188,
              "norm": 0.0005100392144298765
            }
          },
          "gradient": {
            "max_abs": 0.0027438622140497928,
            "norm": 0.017105961290438704
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.01640672577103006,
          "blocks": {
            "H96": {
              "max_abs": 0.002826407594434998,
              "norm": 0.020160964801625193
            },
            "Q60": {
              "max_abs": 0.00429411572560983,
              "norm": 0.023275107666056578
            },
            "T11": {
              "max_abs": 0.004085985541399785,
              "norm": 0.012625587809991486
            },
            "bias": {
              "max_abs": 0.002094072049494052,
              "norm": 0.002760345500927252
            }
          },
          "gradient": {
            "max_abs": 0.00429411572560983,
            "norm": 0.03339491149009368
          },
          "mass": 0.29999999999999993,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.014920655551455698,
          "blocks": {
            "H96": {
              "max_abs": 0.0029590525338976867,
              "norm": 0.014357721881773759
            },
            "Q60": {
              "max_abs": 0.00371799566991999,
              "norm": 0.012176481859489666
            },
            "T11": {
              "max_abs": 0.001857623251434261,
              "norm": 0.00462799779288327
            },
            "bias": {
              "max_abs": 0.00027138693802215857,
              "norm": 0.0003879203513507976
            }
          },
          "gradient": {
            "max_abs": 0.00371799566991999,
            "norm": 0.019390196849923172
          },
          "mass": 0.03333333333333333,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.012312820150309224,
          "blocks": {
            "H96": {
              "max_abs": 0.005820874004590195,
              "norm": 0.02210422462186392
            },
            "Q60": {
              "max_abs": 0.005675816991347502,
              "norm": 0.02754880244859804
            },
            "T11": {
              "max_abs": 0.005334278415075946,
              "norm": 0.01430665314937825
            },
            "bias": {
              "max_abs": 0.0025204562551382047,
              "norm": 0.003195413825834114
            }
          },
          "gradient": {
            "max_abs": 0.005820874004590195,
            "norm": 0.03824165603554118
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/623742d19a66186b546f/query-diagnostic.json",
    "sha256": "f5ba7bcacf3e2570c3ddc098e1fd2aff9c1b272e5487f06d9cacbf22b20a29af"
  },
  "query_seconds": 0.688261300092563,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 9
  },
  "role_id": "source/f0/shadowsocks/G0/i1/vless"
}
```

### source/f0/shadowsocks/G1/i1/vless

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/958e1fa3051b3de093bf/training-response-complete.json",
    "sha256": "46277732679f9241eba29d9a50c093a2b62362a1c0cff5e11b9db767528fa49b"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/958e1fa3051b3de093bf",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.45609740004874766,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 12.307600700063631
    },
    "role_id": "source/f0/shadowsocks/G1/i1/vless",
    "role_seconds": 12.818305253982544,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 4.440892098500626e-16,
      "HVP_relative_error": 3.6298061332603683e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.04995943709204686,
        "dimensions": 167,
        "gradient_replay_error": 8.673617379884035e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.05426760551305177,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 5.20745906363857e-06,
        "objective": 0.10422704260509863,
        "objective_replay_error": 2.7755575615628914e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.05426760551305177,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.013781654109049205,
          "N_gradient": {
            "max_abs": 0.004550650746277911,
            "norm": 0.018322269765530953
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.1042270426050986,
          "total_gradient": {
            "max_abs": 5.20745906363857e-06,
            "norm": 2.296907553207142e-05
          },
          "weighted_data_CE": 0.04995943709204683
        },
        {
          "N_CE": 0.017080899512764675,
          "N_gradient": {
            "max_abs": 0.15847767774814286,
            "norm": 0.35484866707042034
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.10752628800881409,
          "total_gradient": {
            "max_abs": 0.1589395373786597,
            "norm": 0.352828891129086
          },
          "weighted_data_CE": 0.053258682495762315
        },
        {
          "N_CE": 0.015476477369360203,
          "N_gradient": {
            "max_abs": 0.037131246612656515,
            "norm": 0.09740878877121315
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.10592186586540961,
          "total_gradient": {
            "max_abs": 0.036955472660844646,
            "norm": 0.09787856963959778
          },
          "weighted_data_CE": 0.05165426035235784
        },
        {
          "N_CE": 0.03353467417796296,
          "N_gradient": {
            "max_abs": 0.5605782438982756,
            "norm": 1.0569650941481255
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.12144316677529088,
          "total_gradient": {
            "max_abs": 0.5602152260552851,
            "norm": 1.0581749529441309
          },
          "weighted_data_CE": 0.0682276633319667
        },
        {
          "N_CE": 0.012564097160404481,
          "N_gradient": {
            "max_abs": 0.003917618286393254,
            "norm": 0.01654505915785106
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.1004725897577324,
          "total_gradient": {
            "max_abs": 7.055205184156537e-06,
            "norm": 3.0009004535961166e-05
          },
          "weighted_data_CE": 0.047257086314408225
        },
        {
          "N_CE": 0.030342547313810555,
          "N_gradient": {
            "max_abs": 0.5372405134674152,
            "norm": 1.0215883976329696
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.11825103991113847,
          "total_gradient": {
            "max_abs": 0.5368774956244247,
            "norm": 1.023073823666152
          },
          "weighted_data_CE": 0.06503553646781429
        },
        {
          "N_CE": 0.018089661394552307,
          "N_gradient": {
            "max_abs": 0.024244406625436386,
            "norm": 0.06404513228531228
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.10747729783658128,
          "total_gradient": {
            "max_abs": 0.024497330744283556,
            "norm": 0.06009148967030218
          },
          "weighted_data_CE": 0.05355061278121297
        },
        {
          "N_CE": 0.01865756955716502,
          "N_gradient": {
            "max_abs": 0.19375775659620229,
            "norm": 0.4097477249132573
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.108045205999194,
          "total_gradient": {
            "max_abs": 0.19418637262837313,
            "norm": 0.40762105843172863
          },
          "weighted_data_CE": 0.05411852094382569
        },
        {
          "N_CE": 0.013265492936930457,
          "N_gradient": {
            "max_abs": 0.0037365323737136697,
            "norm": 0.017386856011420503
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.10265312937895943,
          "total_gradient": {
            "max_abs": 9.251575285211954e-06,
            "norm": 3.0439464324466305e-05
          },
          "weighted_data_CE": 0.04872644432359112
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.017080899512764675,
          "N_old_loss": 0.013781654109049205,
          "alpha_equivalence_error": 1.1102230246251565e-16,
          "d": {
            "max_abs": 0.15894085293250867,
            "norm": 0.352826110718814
          },
          "delta_N_loss": 0.00329924540371547,
          "linear_absolute_residual": 3.3306690738754696e-16,
          "linear_residual": 2.0955399523933454e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.15574790582015607,
            "norm": 0.8085328029484923
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.015476477369360203,
          "N_old_loss": 0.013781654109049205,
          "alpha_equivalence_error": 1.2836953722228372e-16,
          "d": {
            "max_abs": 0.036956809484278874,
            "norm": 0.09788181312539429
          },
          "delta_N_loss": 0.0016948232603109983,
          "linear_absolute_residual": 6.591949208711867e-16,
          "linear_residual": 1.783690015642727e-14,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.1460246987179845,
            "norm": 0.689001123370713
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.10422704260509863,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.0014419534642962446,
        "norm": 0.0021576007923449574
      },
      "residual_correction_equation": 5.709282797098421e-14,
      "seconds": 0.3836614000611007,
      "slot_gradients": [
        {
          "CE": 0.012551508838886834,
          "blocks": {
            "H96": {
              "max_abs": 0.0017641014950015483,
              "norm": 0.00987923281937694
            },
            "Q60": {
              "max_abs": 0.002239757443676494,
              "norm": 0.011468903944305301
            },
            "T11": {
              "max_abs": 0.0011254179666910808,
              "norm": 0.004391416642894426
            },
            "bias": {
              "max_abs": 0.0006688362742068978,
              "norm": 0.0007715391540743103
            }
          },
          "gradient": {
            "max_abs": 0.002239757443676494,
            "norm": 0.01578020315398113
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.015139767743483943,
          "blocks": {
            "H96": {
              "max_abs": 0.002928245477679052,
              "norm": 0.02079063410310224
            },
            "Q60": {
              "max_abs": 0.003164666657550227,
              "norm": 0.02439043437742199
            },
            "T11": {
              "max_abs": 0.0031371701482094086,
              "norm": 0.010607898795710112
            },
            "bias": {
              "max_abs": 0.0020810865394865767,
              "norm": 0.003298667583110932
            }
          },
          "gradient": {
            "max_abs": 0.003164666657550227,
            "norm": 0.0339197948138296
          },
          "mass": 0.3,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.013781654109049205,
          "blocks": {
            "H96": {
              "max_abs": 0.0032681943613386884,
              "norm": 0.013928858712267112
            },
            "Q60": {
              "max_abs": 0.004550650746277911,
              "norm": 0.011365860061175216
            },
            "T11": {
              "max_abs": 0.0012117189432019285,
              "norm": 0.0035263126797861473
            },
            "bias": {
              "max_abs": 0.00022347486429587747,
              "norm": 0.0002735110395426676
            }
          },
          "gradient": {
            "max_abs": 0.004550650746277911,
            "norm": 0.018322269765530953
          },
          "mass": 0.03333333333333333,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.008486506400626861,
          "blocks": {
            "H96": {
              "max_abs": 0.003944276308448038,
              "norm": 0.02166400589308053
            },
            "Q60": {
              "max_abs": 0.0049493600783989495,
              "norm": 0.026368517842907307
            },
            "T11": {
              "max_abs": 0.0031059431586461764,
              "norm": 0.011277162382454822
            },
            "bias": {
              "max_abs": 0.001998202644719268,
              "norm": 0.003501811262641491
            }
          },
          "gradient": {
            "max_abs": 0.0049493600783989495,
            "norm": 0.03611183958325255
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.011978102581693389,
          "blocks": {
            "H96": {
              "max_abs": 0.0015960398950370682,
              "norm": 0.009358533449078934
            },
            "Q60": {
              "max_abs": 0.0020515391315690528,
              "norm": 0.010930310030550741
            },
            "T11": {
              "max_abs": 0.001033467554893805,
              "norm": 0.004181892373492682
            },
            "bias": {
              "max_abs": 0.0007118394109211194,
              "norm": 0.0008039429786079138
            }
          },
          "gradient": {
            "max_abs": 0.0020515391315690528,
            "norm": 0.01500627781356245
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.01446320307202578,
          "blocks": {
            "H96": {
              "max_abs": 0.002831204263563416,
              "norm": 0.020003725106658647
            },
            "Q60": {
              "max_abs": 0.0030424106866403845,
              "norm": 0.02348530938048248
            },
            "T11": {
              "max_abs": 0.002895808368873995,
              "norm": 0.009868230663397592
            },
            "bias": {
              "max_abs": 0.0020547573910160606,
              "norm": 0.0032230533830217493
            }
          },
          "gradient": {
            "max_abs": 0.0030424106866403845,
            "norm": 0.03254963631710149
          },
          "mass": 0.3,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.012564097160404481,
          "blocks": {
            "H96": {
              "max_abs": 0.0027329037819757143,
              "norm": 0.012289987728156123
            },
            "Q60": {
              "max_abs": 0.003917618286393254,
              "norm": 0.010578564495049198
            },
            "T11": {
              "max_abs": 0.000947829452346733,
              "norm": 0.0032654834177247762
            },
            "bias": {
              "max_abs": 0.0002898561690999289,
              "norm": 0.0003546483486667888
            }
          },
          "gradient": {
            "max_abs": 0.003917618286393254,
            "norm": 0.01654505915785106
          },
          "mass": 0.03333333333333333,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.008251683500284575,
          "blocks": {
            "H96": {
              "max_abs": 0.0039027152775495642,
              "norm": 0.02122411029709297
            },
            "Q60": {
              "max_abs": 0.004949825823952524,
              "norm": 0.02617317789425097
            },
            "T11": {
              "max_abs": 0.002967100466640123,
              "norm": 0.01085599859568511
            },
            "bias": {
              "max_abs": 0.0019262210525615212,
              "norm": 0.003444420556478228
            }
          },
          "gradient": {
            "max_abs": 0.004949825823952524,
            "norm": 0.03556985855280679
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.01231136652260045,
          "blocks": {
            "H96": {
              "max_abs": 0.0017796892786898614,
              "norm": 0.009648090896359174
            },
            "Q60": {
              "max_abs": 0.0022964947133407177,
              "norm": 0.01115198030980517
            },
            "T11": {
              "max_abs": 0.001080030488108309,
              "norm": 0.004222360232349145
            },
            "bias": {
              "max_abs": 0.0006495628768004089,
              "norm": 0.0007438283790185755
            }
          },
          "gradient": {
            "max_abs": 0.0022964947133407177,
            "norm": 0.015356885405701506
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.01477082427192135,
          "blocks": {
            "H96": {
              "max_abs": 0.0027799017134438643,
              "norm": 0.020531121788178543
            },
            "Q60": {
              "max_abs": 0.0030502295896346595,
              "norm": 0.023833578882574827
            },
            "T11": {
              "max_abs": 0.0031491471723718014,
              "norm": 0.010533183971332023
            },
            "bias": {
              "max_abs": 0.0019779234530759617,
              "norm": 0.003209781098189053
            }
          },
          "gradient": {
            "max_abs": 0.0031491471723718014,
            "norm": 0.03332892292746878
          },
          "mass": 0.3,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.013265492936930457,
          "blocks": {
            "H96": {
              "max_abs": 0.0032303114020024175,
              "norm": 0.013373361351482434
            },
            "Q60": {
              "max_abs": 0.0037365323737136697,
              "norm": 0.010648865015945483
            },
            "T11": {
              "max_abs": 0.001095084758372228,
              "norm": 0.0031585779041632643
            },
            "bias": {
              "max_abs": 0.00022779726394124366,
              "norm": 0.0002846535087596961
            }
          },
          "gradient": {
            "max_abs": 0.0037365323737136697,
            "norm": 0.017386856011420503
          },
          "mass": 0.03333333333333333,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.008378760592138861,
          "blocks": {
            "H96": {
              "max_abs": 0.004207067944504323,
              "norm": 0.021858402846318
            },
            "Q60": {
              "max_abs": 0.00484971503744765,
              "norm": 0.026491785969507024
            },
            "T11": {
              "max_abs": 0.0031745630651519893,
              "norm": 0.011386167606322542
            },
            "bias": {
              "max_abs": 0.0020262859190810175,
              "norm": 0.0034678223217668542
            }
          },
          "gradient": {
            "max_abs": 0.00484971503744765,
            "norm": 0.036349348044507006
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/958e1fa3051b3de093bf/query-diagnostic.json",
    "sha256": "574e7da7c0d50295a6fb80d771114626beffbc555ba6fcc5d2e95fa6e3d040b2"
  },
  "query_seconds": 0.6589023999404162,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 10
  },
  "role_id": "source/f0/shadowsocks/G1/i1/vless"
}
```

### source/f0/shadowsocks/G2/i1/vless

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/878d511753be54b53952/training-response-complete.json",
    "sha256": "f37ec75c08eb10f39edc34b540db67798cac6fa4f4a7994b5562b9b02e9b70ba"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/878d511753be54b53952",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.45657839998602867,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 12.124891300220042
    },
    "role_id": "source/f0/shadowsocks/G2/i1/vless",
    "role_seconds": 12.638795375823975,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 5.551115123125783e-16,
      "HVP_relative_error": 5.863568517065345e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.056141078393732974,
        "dimensions": 167,
        "gradient_replay_error": 1.3877787807814457e-17,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.05722181634671214,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 7.198164777684937e-06,
        "objective": 0.11336289474044511,
        "objective_replay_error": 1.3877787807814457e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.05722181634671214,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.014761384629949335,
          "N_gradient": {
            "max_abs": 0.0037006623301905073,
            "norm": 0.019554593921755403
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.1133628947404451,
          "total_gradient": {
            "max_abs": 7.198164777684937e-06,
            "norm": 2.3852460392545083e-05
          },
          "weighted_data_CE": 0.05614107839373296
        },
        {
          "N_CE": 0.019635513400118473,
          "N_gradient": {
            "max_abs": 0.13195506413166969,
            "norm": 0.38432228197349916
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.11823702351061424,
          "total_gradient": {
            "max_abs": 0.13205877595567386,
            "norm": 0.3813844604119957
          },
          "weighted_data_CE": 0.0610152071639021
        },
        {
          "N_CE": 0.020414427222422038,
          "N_gradient": {
            "max_abs": 0.06461428980546924,
            "norm": 0.13749348479937223
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.1190159373329178,
          "total_gradient": {
            "max_abs": 0.06395203170929105,
            "norm": 0.1367634481387642
          },
          "weighted_data_CE": 0.06179412098620567
        },
        {
          "N_CE": 0.02879372965575052,
          "N_gradient": {
            "max_abs": 0.323117382544507,
            "norm": 0.6840007512820137
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.12524014608561337,
          "total_gradient": {
            "max_abs": 0.32261309549915945,
            "norm": 0.686242122910839
          },
          "weighted_data_CE": 0.06849209009346782
        },
        {
          "N_CE": 0.013544920576014929,
          "N_gradient": {
            "max_abs": 0.003343210812136453,
            "norm": 0.01824305242504571
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.10999133700587777,
          "total_gradient": {
            "max_abs": 9.967639400707004e-06,
            "norm": 3.020467046227009e-05
          },
          "weighted_data_CE": 0.05324328101373222
        },
        {
          "N_CE": 0.03125828899797925,
          "N_gradient": {
            "max_abs": 0.35316965393512045,
            "norm": 0.7384883393827036
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.1277047054278421,
          "total_gradient": {
            "max_abs": 0.35266536688977246,
            "norm": 0.7409473963972891
          },
          "weighted_data_CE": 0.07095664943569654
        },
        {
          "N_CE": 0.01743696696831048,
          "N_gradient": {
            "max_abs": 0.05316394776869256,
            "norm": 0.11671175793278787
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.11670459902496697,
          "total_gradient": {
            "max_abs": 0.0514091543235988,
            "norm": 0.11160308925777648
          },
          "weighted_data_CE": 0.05921812204436743
        },
        {
          "N_CE": 0.017659905254793655,
          "N_gradient": {
            "max_abs": 0.1259373619542417,
            "norm": 0.35607252034314507
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.11692753731145016,
          "total_gradient": {
            "max_abs": 0.1265949333695308,
            "norm": 0.3525860846349361
          },
          "weighted_data_CE": 0.05944106033085062
        },
        {
          "N_CE": 0.015846187272012778,
          "N_gradient": {
            "max_abs": 0.00376912630122829,
            "norm": 0.02115140230320036
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.11511381932866926,
          "total_gradient": {
            "max_abs": 6.778717664240176e-06,
            "norm": 2.6563581211874123e-05
          },
          "weighted_data_CE": 0.05762734234806973
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.019635513400118473,
          "N_old_loss": 0.014761384629949335,
          "alpha_equivalence_error": 1.3877787807814457e-16,
          "d": {
            "max_abs": 0.13205742093122097,
            "norm": 0.3813840397809899
          },
          "delta_N_loss": 0.004874128770169139,
          "linear_absolute_residual": 6.800116025829084e-16,
          "linear_residual": 5.149363040620614e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.1796245079561448,
            "norm": 1.1283534744917145
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.020414427222422038,
          "N_old_loss": 0.014761384629949335,
          "alpha_equivalence_error": 1.5352302762394743e-16,
          "d": {
            "max_abs": 0.06395522431610286,
            "norm": 0.13676409738130366
          },
          "delta_N_loss": 0.005653042592472703,
          "linear_absolute_residual": 1.1761425167122752e-15,
          "linear_residual": 1.8390092901544905e-14,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.15005748210468112,
            "norm": 0.8418437279123507
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.11336289474044511,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.0016063246279938467,
        "norm": 0.0022480595018388705
      },
      "residual_correction_equation": 4.14798942687124e-14,
      "seconds": 0.3892626999877393,
      "slot_gradients": [
        {
          "CE": 0.014426796782846052,
          "blocks": {
            "H96": {
              "max_abs": 0.0021141823289940057,
              "norm": 0.014016432989157989
            },
            "Q60": {
              "max_abs": 0.003129802146156884,
              "norm": 0.015186968400626033
            },
            "T11": {
              "max_abs": 0.002746235621940798,
              "norm": 0.008493855474004127
            },
            "bias": {
              "max_abs": 0.00103034428096983,
              "norm": 0.0016340015440196366
            }
          },
          "gradient": {
            "max_abs": 0.003129802146156884,
            "norm": 0.022403569911964884
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.01636653027027469,
          "blocks": {
            "H96": {
              "max_abs": 0.0032726427889187247,
              "norm": 0.01942020192471367
            },
            "Q60": {
              "max_abs": 0.0028885509697832413,
              "norm": 0.01930722801851563
            },
            "T11": {
              "max_abs": 0.002264397610806351,
              "norm": 0.009091444456204563
            },
            "bias": {
              "max_abs": 0.0010854416909247331,
              "norm": 0.0018191883353660583
            }
          },
          "gradient": {
            "max_abs": 0.0032726427889187247,
            "norm": 0.02891153930622498
          },
          "mass": 0.29999999999999993,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.014761384629949335,
          "blocks": {
            "H96": {
              "max_abs": 0.0037006623301905073,
              "norm": 0.014702830330494725
            },
            "Q60": {
              "max_abs": 0.00367332792327733,
              "norm": 0.012167076371275272
            },
            "T11": {
              "max_abs": 0.001528583657038968,
              "norm": 0.004251240378607674
            },
            "bias": {
              "max_abs": 0.00020282351245843656,
              "norm": 0.0003132595350319098
            }
          },
          "gradient": {
            "max_abs": 0.0037006623301905073,
            "norm": 0.019554593921755403
          },
          "mass": 0.03333333333333333,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.01058636671066288,
          "blocks": {
            "H96": {
              "max_abs": 0.005463263219889542,
              "norm": 0.028007922369200036
            },
            "Q60": {
              "max_abs": 0.0046852065537781335,
              "norm": 0.029921516399177804
            },
            "T11": {
              "max_abs": 0.003842637401347187,
              "norm": 0.013850466978671528
            },
            "bias": {
              "max_abs": 0.002015061492015096,
              "norm": 0.0033070746168577148
            }
          },
          "gradient": {
            "max_abs": 0.005463263219889542,
            "norm": 0.04338793653902127
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.01366935928661766,
          "blocks": {
            "H96": {
              "max_abs": 0.0021068177404548515,
              "norm": 0.013253478447828987
            },
            "Q60": {
              "max_abs": 0.0027835781049808375,
              "norm": 0.014306540642106494
            },
            "T11": {
              "max_abs": 0.0026499234877691846,
              "norm": 0.007815753780476869
            },
            "bias": {
              "max_abs": 0.0009588720062329996,
              "norm": 0.0015314287988215194
            }
          },
          "gradient": {
            "max_abs": 0.0027835781049808375,
            "norm": 0.02106568483183518
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.015626483250091708,
          "blocks": {
            "H96": {
              "max_abs": 0.0031407988030982647,
              "norm": 0.01849033668648644
            },
            "Q60": {
              "max_abs": 0.002391722609986894,
              "norm": 0.018561192718073258
            },
            "T11": {
              "max_abs": 0.002217421134724425,
              "norm": 0.008825290373370862
            },
            "bias": {
              "max_abs": 0.0011844527288993624,
              "norm": 0.001957601193657602
            }
          },
          "gradient": {
            "max_abs": 0.0031407988030982647,
            "norm": 0.027715129054449738
          },
          "mass": 0.29999999999999993,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.013544920576014929,
          "blocks": {
            "H96": {
              "max_abs": 0.0030548482647278843,
              "norm": 0.014061030197956906
            },
            "Q60": {
              "max_abs": 0.003343210812136453,
              "norm": 0.010819827658029591
            },
            "T11": {
              "max_abs": 0.0012627817449817277,
              "norm": 0.004223987996736775
            },
            "bias": {
              "max_abs": 0.00028835018720613936,
              "norm": 0.0004308670433807594
            }
          },
          "gradient": {
            "max_abs": 0.003343210812136453,
            "norm": 0.01824305242504571
          },
          "mass": 0.03333333333333333,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.010402517901007935,
          "blocks": {
            "H96": {
              "max_abs": 0.005241526109002065,
              "norm": 0.026901689993078994
            },
            "Q60": {
              "max_abs": 0.004582118706778395,
              "norm": 0.02928143170004998
            },
            "T11": {
              "max_abs": 0.003713848810886357,
              "norm": 0.013532518509985898
            },
            "bias": {
              "max_abs": 0.0019868864629026084,
              "norm": 0.0033311512879124435
            }
          },
          "gradient": {
            "max_abs": 0.005241526109002065,
            "norm": 0.04213465074038813
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.014446140686243773,
          "blocks": {
            "H96": {
              "max_abs": 0.0021212845648646466,
              "norm": 0.014135190334018746
            },
            "Q60": {
              "max_abs": 0.002901390825082023,
              "norm": 0.014922442193154093
            },
            "T11": {
              "max_abs": 0.0027156552173327885,
              "norm": 0.008298999552101855
            },
            "bias": {
              "max_abs": 0.0010322255180227715,
              "norm": 0.001614815500315692
            }
          },
          "gradient": {
            "max_abs": 0.002901390825082023,
            "norm": 0.022225298860820954
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.0165695498861115,
          "blocks": {
            "H96": {
              "max_abs": 0.003281051014091483,
              "norm": 0.019956586585702967
            },
            "Q60": {
              "max_abs": 0.0028913193681181035,
              "norm": 0.019305928522925384
            },
            "T11": {
              "max_abs": 0.0022359907242156716,
              "norm": 0.009235197206639238
            },
            "bias": {
              "max_abs": 0.0011077441881842424,
              "norm": 0.0018630891995700873
            }
          },
          "gradient": {
            "max_abs": 0.003281051014091483,
            "norm": 0.02932139480133978
          },
          "mass": 0.29999999999999993,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.015846187272012778,
          "blocks": {
            "H96": {
              "max_abs": 0.00376912630122829,
              "norm": 0.016252557212436836
            },
            "Q60": {
              "max_abs": 0.003530897725540494,
              "norm": 0.01275833358123595
            },
            "T11": {
              "max_abs": 0.0015298930602321505,
              "norm": 0.004512750765248442
            },
            "bias": {
              "max_abs": 0.0001910928996973056,
              "norm": 0.0003101744814673618
            }
          },
          "gradient": {
            "max_abs": 0.00376912630122829,
            "norm": 0.02115140230320036
          },
          "mass": 0.03333333333333333,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.010765464503701683,
          "blocks": {
            "H96": {
              "max_abs": 0.005651995670022564,
              "norm": 0.028240719372824553
            },
            "Q60": {
              "max_abs": 0.004995648775604431,
              "norm": 0.02989553731340949
            },
            "T11": {
              "max_abs": 0.003877402770279705,
              "norm": 0.014141405915677556
            },
            "bias": {
              "max_abs": 0.002019272022407605,
              "norm": 0.0032944900473900495
            }
          },
          "gradient": {
            "max_abs": 0.005651995670022564,
            "norm": 0.04361323661339983
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/878d511753be54b53952/query-diagnostic.json",
    "sha256": "623debffebeb24beb6cc4d02c87c6234b038aa493c7b05c2a8ecae6f2f33a938"
  },
  "query_seconds": 0.643360499991104,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 0
  },
  "role_id": "source/f0/shadowsocks/G2/i1/vless"
}
```

### source/f0/vless/G0/i1/trojan

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/f5fe3b0c790e24fb2093/training-response-complete.json",
    "sha256": "cb8d88d0bdd75f7def65dcdc717e52ada408eddfcb8fc8df2ac7ef59b169ff09"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/f5fe3b0c790e24fb2093",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.45330719999037683,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 11.499444300075993
    },
    "role_id": "source/f0/vless/G0/i1/trojan",
    "role_seconds": 12.014338254928589,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 5.551115123125783e-17,
      "HVP_relative_error": 5.367317299189333e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.07691343462539574,
        "dimensions": 167,
        "gradient_replay_error": 4.336808689942018e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.06673984624569604,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 9.856859381677844e-06,
        "objective": 0.14365328087109178,
        "objective_replay_error": 2.7755575615628914e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.06673984624569604,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.01849278148032754,
          "N_gradient": {
            "max_abs": 0.004343949054713495,
            "norm": 0.019677248688447415
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.1436532808710918,
          "total_gradient": {
            "max_abs": 9.856859381677844e-06,
            "norm": 5.074901936023156e-05
          },
          "weighted_data_CE": 0.07691343462539577
        },
        {
          "N_CE": 0.02444854929918726,
          "N_gradient": {
            "max_abs": 0.04648154689732174,
            "norm": 0.1435676257914217
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.1496090486899515,
          "total_gradient": {
            "max_abs": 0.04724366723607715,
            "norm": 0.13785157944786
          },
          "weighted_data_CE": 0.08286920244425547
        },
        {
          "N_CE": 0.0229765812702158,
          "N_gradient": {
            "max_abs": 0.007551371359405314,
            "norm": 0.03149594195740611
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.14813708066098005,
          "total_gradient": {
            "max_abs": 0.007146183707393938,
            "norm": 0.02488296590921563
          },
          "weighted_data_CE": 0.08139723441528401
        },
        {
          "N_CE": 0.02619077996955136,
          "N_gradient": {
            "max_abs": 0.05929263183676553,
            "norm": 0.17810912174321455
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.1511134200967806,
          "total_gradient": {
            "max_abs": 0.061455160893348924,
            "norm": 0.18193933820140804
          },
          "weighted_data_CE": 0.08402042332956935
        },
        {
          "N_CE": 0.01766586283780988,
          "N_gradient": {
            "max_abs": 0.004430446067312315,
            "norm": 0.019704721243016074
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.14258850296503914,
          "total_gradient": {
            "max_abs": 9.528142773082124e-06,
            "norm": 5.828259840629963e-05
          },
          "weighted_data_CE": 0.07549550619782788
        },
        {
          "N_CE": 0.02907197071551708,
          "N_gradient": {
            "max_abs": 0.06088260213416824,
            "norm": 0.18335548129124693
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.15399461084274632,
          "total_gradient": {
            "max_abs": 0.06320369635805387,
            "norm": 0.18690403882168546
          },
          "weighted_data_CE": 0.08690161407553507
        },
        {
          "N_CE": 0.019085566904894775,
          "N_gradient": {
            "max_abs": 0.00865774547416828,
            "norm": 0.0382896049980797
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.1460556292066952,
          "total_gradient": {
            "max_abs": 0.008263792346974027,
            "norm": 0.03054403562729972
          },
          "weighted_data_CE": 0.07835769089486072
        },
        {
          "N_CE": 0.0222046692229037,
          "N_gradient": {
            "max_abs": 0.03660818078012865,
            "norm": 0.12843320476796005
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.14917473152470412,
          "total_gradient": {
            "max_abs": 0.0377102720062503,
            "norm": 0.12273948360339795
          },
          "weighted_data_CE": 0.08147679321286963
        },
        {
          "N_CE": 0.018509110540121942,
          "N_gradient": {
            "max_abs": 0.004720775029247316,
            "norm": 0.02119206949771994
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.14547917284192238,
          "total_gradient": {
            "max_abs": 9.587457801445588e-06,
            "norm": 5.176778994651035e-05
          },
          "weighted_data_CE": 0.0777812345300879
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.02444854929918726,
          "N_old_loss": 0.01849278148032754,
          "alpha_equivalence_error": 3.469446951953614e-17,
          "d": {
            "max_abs": 0.04724171805050045,
            "norm": 0.13785005191288935
          },
          "delta_N_loss": 0.005955767818859717,
          "linear_absolute_residual": 1.3183898417423734e-16,
          "linear_residual": 2.79073220904676e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.35204963350987156,
            "norm": 1.2949593646571256
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.0229765812702158,
          "N_old_loss": 0.01849278148032754,
          "alpha_equivalence_error": 2.688821387764051e-17,
          "d": {
            "max_abs": 0.007151835965755596,
            "norm": 0.024885072398576364
          },
          "delta_N_loss": 0.004483799789888259,
          "linear_absolute_residual": 9.69276742202041e-17,
          "linear_residual": 1.355283799632891e-14,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.11531398906091357,
            "norm": 0.6872596365861486
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.14365328087109178,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.0020043866953768233,
        "norm": 0.004760783221437935
      },
      "residual_correction_equation": 1.542503632696301e-14,
      "seconds": 0.38477419991977513,
      "slot_gradients": [
        {
          "CE": 0.018908056505314394,
          "blocks": {
            "H96": {
              "max_abs": 0.002444444926699084,
              "norm": 0.014088418317580332
            },
            "Q60": {
              "max_abs": 0.0018161163815755578,
              "norm": 0.01169463518198693
            },
            "T11": {
              "max_abs": 0.0012362163417369192,
              "norm": 0.004070182724897521
            },
            "bias": {
              "max_abs": 0.0004857581416310207,
              "norm": 0.0007084164305991033
            }
          },
          "gradient": {
            "max_abs": 0.002444444926699084,
            "norm": 0.018770089610443966
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.025316216918219392,
          "blocks": {
            "H96": {
              "max_abs": 0.0037932695939367485,
              "norm": 0.027554691991954865
            },
            "Q60": {
              "max_abs": 0.00415459110069139,
              "norm": 0.019143334479955147
            },
            "T11": {
              "max_abs": 0.003214749956835292,
              "norm": 0.01038063036384427
            },
            "bias": {
              "max_abs": 0.002506080090204178,
              "norm": 0.003513024072766506
            }
          },
          "gradient": {
            "max_abs": 0.00415459110069139,
            "norm": 0.03529627644199235
          },
          "mass": 0.29999999999999993,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.01849278148032754,
          "blocks": {
            "H96": {
              "max_abs": 0.004343949054713495,
              "norm": 0.01651632832787866
            },
            "Q60": {
              "max_abs": 0.003914358053330931,
              "norm": 0.010172227045367967
            },
            "T11": {
              "max_abs": 0.001183446594528268,
              "norm": 0.0032654066618039166
            },
            "bias": {
              "max_abs": 0.00033754589101593526,
              "norm": 0.0005176203079956595
            }
          },
          "gradient": {
            "max_abs": 0.004343949054713495,
            "norm": 0.019677248688447415
          },
          "mass": 0.03333333333333334,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.014196379721534435,
          "blocks": {
            "H96": {
              "max_abs": 0.004317458082507129,
              "norm": 0.027898121798873368
            },
            "Q60": {
              "max_abs": 0.003616400384114747,
              "norm": 0.020561065716530998
            },
            "T11": {
              "max_abs": 0.00301724069646026,
              "norm": 0.011962583622364612
            },
            "bias": {
              "max_abs": 0.0029162934493688567,
              "norm": 0.004118034792277008
            }
          },
          "gradient": {
            "max_abs": 0.004317458082507129,
            "norm": 0.03689341730955198
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.018652086158970918,
          "blocks": {
            "H96": {
              "max_abs": 0.002579721613392046,
              "norm": 0.014093064308655307
            },
            "Q60": {
              "max_abs": 0.0018690793408836885,
              "norm": 0.011734409503543514
            },
            "T11": {
              "max_abs": 0.0011779876825332122,
              "norm": 0.0041244734472392856
            },
            "bias": {
              "max_abs": 0.0005150929743787498,
              "norm": 0.0007208256551752352
            }
          },
          "gradient": {
            "max_abs": 0.002579721613392046,
            "norm": 0.018810680446142484
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.025061741956282753,
          "blocks": {
            "H96": {
              "max_abs": 0.003713615007665638,
              "norm": 0.027125031360267796
            },
            "Q60": {
              "max_abs": 0.004099525691907089,
              "norm": 0.01895844199354573
            },
            "T11": {
              "max_abs": 0.0032880178880557035,
              "norm": 0.010599880354572164
            },
            "bias": {
              "max_abs": 0.0025265860464345363,
              "norm": 0.0034534293005029685
            }
          },
          "gradient": {
            "max_abs": 0.004099525691907089,
            "norm": 0.03492096056214616
          },
          "mass": 0.29999999999999993,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.01766586283780988,
          "blocks": {
            "H96": {
              "max_abs": 0.004430446067312315,
              "norm": 0.016201097385690033
            },
            "Q60": {
              "max_abs": 0.003910720415484252,
              "norm": 0.010587412124079766
            },
            "T11": {
              "max_abs": 0.0010723730362641095,
              "norm": 0.0036463182182875325
            },
            "bias": {
              "max_abs": 0.0004158707215115224,
              "norm": 0.0006415221977685282
            }
          },
          "gradient": {
            "max_abs": 0.004430446067312315,
            "norm": 0.019704721243016074
          },
          "mass": 0.03333333333333334,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.01411581524476432,
          "blocks": {
            "H96": {
              "max_abs": 0.004504441388010959,
              "norm": 0.028239450646969394
            },
            "Q60": {
              "max_abs": 0.00358951313854803,
              "norm": 0.020763502061029233
            },
            "T11": {
              "max_abs": 0.0030791671955305946,
              "norm": 0.012291489659611403
            },
            "bias": {
              "max_abs": 0.003032003061933581,
              "norm": 0.004240545248689094
            }
          },
          "gradient": {
            "max_abs": 0.004504441388010959,
            "norm": 0.03738519135619743
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.019184877027954683,
          "blocks": {
            "H96": {
              "max_abs": 0.0025750907076872885,
              "norm": 0.014441489130877292
            },
            "Q60": {
              "max_abs": 0.0018122330414428736,
              "norm": 0.011928855647577693
            },
            "T11": {
              "max_abs": 0.0012072985380247297,
              "norm": 0.003983139418839755
            },
            "bias": {
              "max_abs": 0.00047493482841492584,
              "norm": 0.0006620212425160576
            }
          },
          "gradient": {
            "max_abs": 0.0025750907076872885,
            "norm": 0.019161364177256557
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.025668825733685705,
          "blocks": {
            "H96": {
              "max_abs": 0.0038531276712928577,
              "norm": 0.028038942774178042
            },
            "Q60": {
              "max_abs": 0.0042295370099533075,
              "norm": 0.019468397072458187
            },
            "T11": {
              "max_abs": 0.0032192159359887024,
              "norm": 0.010564252422287989
            },
            "bias": {
              "max_abs": 0.0026501326635461806,
              "norm": 0.003641987959922405
            }
          },
          "gradient": {
            "max_abs": 0.0042295370099533075,
            "norm": 0.03591752082210808
          },
          "mass": 0.29999999999999993,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.018509110540121942,
          "blocks": {
            "H96": {
              "max_abs": 0.004720775029247316,
              "norm": 0.017331502591483108
            },
            "Q60": {
              "max_abs": 0.004387718642861561,
              "norm": 0.011554053522068416
            },
            "T11": {
              "max_abs": 0.0014413052476863445,
              "norm": 0.0038615269845317735
            },
            "bias": {
              "max_abs": 0.00031939015804404515,
              "norm": 0.00056150162467935
            }
          },
          "gradient": {
            "max_abs": 0.004720775029247316,
            "norm": 0.02119206949771994
          },
          "mass": 0.03333333333333334,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.01441842122832556,
          "blocks": {
            "H96": {
              "max_abs": 0.004480830277323067,
              "norm": 0.028563173624918097
            },
            "Q60": {
              "max_abs": 0.0036594066688204075,
              "norm": 0.021067066138943415
            },
            "T11": {
              "max_abs": 0.0031170547291747464,
              "norm": 0.012296889299687003
            },
            "bias": {
              "max_abs": 0.0030177183885104495,
              "norm": 0.004218104445949735
            }
          },
          "gradient": {
            "max_abs": 0.004480830277323067,
            "norm": 0.03779791071997936
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/f5fe3b0c790e24fb2093/query-diagnostic.json",
    "sha256": "c94cd9ce01ef40465b49db52d6dc50bbc72c118832957b836bd132e97434ee4d"
  },
  "query_seconds": 0.7480340998154134,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 11
  },
  "role_id": "source/f0/vless/G0/i1/trojan"
}
```

### source/f0/vless/G1/i1/trojan

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/a438173492525b327e14/training-response-complete.json",
    "sha256": "070db0e8b13bde51484a6892451e29ee9b0ed0c13eb5f457a22abea79592bd69"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/a438173492525b327e14",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.45369610004127026,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 3.0835001000668854
    },
    "role_id": "source/f0/vless/G1/i1/trojan",
    "role_seconds": 3.6502981185913086,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 8.326672684688674e-17,
      "HVP_relative_error": 4.719744060665892e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.08128353749687789,
        "dimensions": 167,
        "gradient_replay_error": 3.686287386450715e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.07092691644035831,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 6.7860508402984416e-06,
        "objective": 0.1522104539372362,
        "objective_replay_error": 2.7755575615628914e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.07092691644035831,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.020936520001719035,
          "N_gradient": {
            "max_abs": 0.007060556394623985,
            "norm": 0.02364291010614822
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.15221045393723617,
          "total_gradient": {
            "max_abs": 6.7860508402984416e-06,
            "norm": 6.589849305029043e-05
          },
          "weighted_data_CE": 0.08128353749687786
        },
        {
          "N_CE": 0.021690128224115302,
          "N_gradient": {
            "max_abs": 0.026159870792867794,
            "norm": 0.08780921466985442
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.15296406215963246,
          "total_gradient": {
            "max_abs": 0.0266631094825721,
            "norm": 0.08425507662371719
          },
          "weighted_data_CE": 0.08203714571927415
        },
        {
          "N_CE": 0.022449922791939907,
          "N_gradient": {
            "max_abs": 0.010654283015866557,
            "norm": 0.040288535043007764
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.15372385672745703,
          "total_gradient": {
            "max_abs": 0.011551021862575362,
            "norm": 0.03336123826863216
          },
          "weighted_data_CE": 0.08279694028709872
        },
        {
          "N_CE": 0.029318479711802174,
          "N_gradient": {
            "max_abs": 0.049687142511510865,
            "norm": 0.1580290277111741
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.15916919394288465,
          "total_gradient": {
            "max_abs": 0.04886801150995177,
            "norm": 0.1584856036314284
          },
          "weighted_data_CE": 0.08834799324830823
        },
        {
          "N_CE": 0.018147446558966086,
          "N_gradient": {
            "max_abs": 0.006783154723595834,
            "norm": 0.021820642376326686
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.14799816079004854,
          "total_gradient": {
            "max_abs": 7.786133378596819e-06,
            "norm": 7.412347393408986e-05
          },
          "weighted_data_CE": 0.07717696009547213
        },
        {
          "N_CE": 0.029645722877801328,
          "N_gradient": {
            "max_abs": 0.0557688033172357,
            "norm": 0.17286700179594963
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.15949643710888378,
          "total_gradient": {
            "max_abs": 0.05494967231567664,
            "norm": 0.17323798000071317
          },
          "weighted_data_CE": 0.08867523641430737
        },
        {
          "N_CE": 0.02317196955303646,
          "N_gradient": {
            "max_abs": 0.008807953679296654,
            "norm": 0.031738603569738476
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.15455638903501662,
          "total_gradient": {
            "max_abs": 0.007946395213245288,
            "norm": 0.022568667763854047
          },
          "weighted_data_CE": 0.08360858643344478
        },
        {
          "N_CE": 0.022769015179197143,
          "N_gradient": {
            "max_abs": 0.033653321530064,
            "norm": 0.1034991723851656
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.1541534346611773,
          "total_gradient": {
            "max_abs": 0.03510657404346818,
            "norm": 0.09946829881429231
          },
          "weighted_data_CE": 0.08320563205960547
        },
        {
          "N_CE": 0.01998361598563405,
          "N_gradient": {
            "max_abs": 0.007140163129554351,
            "norm": 0.023894924820358713
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.15136803546761424,
          "total_gradient": {
            "max_abs": 8.244429711598889e-06,
            "norm": 6.547665166169206e-05
          },
          "weighted_data_CE": 0.0804202328660424
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.021690128224115302,
          "N_old_loss": 0.020936520001719035,
          "alpha_equivalence_error": 2.7755575615628914e-17,
          "d": {
            "max_abs": 0.02666757577483133,
            "norm": 0.08426241911974647
          },
          "delta_N_loss": 0.0007536082223962674,
          "linear_absolute_residual": 1.0408340855860843e-16,
          "linear_residual": 3.902994761782644e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.170583656422164,
            "norm": 0.8603647123831399
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.022449922791939907,
          "N_old_loss": 0.020936520001719035,
          "alpha_equivalence_error": 2.949029909160572e-17,
          "d": {
            "max_abs": 0.011554778563881166,
            "norm": 0.0333651460702446
          },
          "delta_N_loss": 0.0015134027902208719,
          "linear_absolute_residual": 5.724587470723463e-17,
          "linear_residual": 4.954303052260844e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.1309410545229441,
            "norm": 0.6667620515228802
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.1522104539372362,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.0032879844605403223,
        "norm": 0.005883929514111173
      },
      "residual_correction_equation": 2.0595253349268022e-14,
      "seconds": 0.42404649988748133,
      "slot_gradients": [
        {
          "CE": 0.019720500070813662,
          "blocks": {
            "H96": {
              "max_abs": 0.0032374484963163023,
              "norm": 0.01407061699955804
            },
            "Q60": {
              "max_abs": 0.002522792179224232,
              "norm": 0.010311852765341023
            },
            "T11": {
              "max_abs": 0.0012188759123570795,
              "norm": 0.0034345274017646937
            },
            "bias": {
              "max_abs": 0.0003262167915941133,
              "norm": 0.0006088697334969271
            }
          },
          "gradient": {
            "max_abs": 0.0032374484963163023,
            "norm": 0.017789976701169795
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.028728101557555775,
          "blocks": {
            "H96": {
              "max_abs": 0.005127273974924413,
              "norm": 0.03176530652407192
            },
            "Q60": {
              "max_abs": 0.004163627683399943,
              "norm": 0.019180784636645788
            },
            "T11": {
              "max_abs": 0.0035750454487371787,
              "norm": 0.010334309559509675
            },
            "bias": {
              "max_abs": 0.003134869684934232,
              "norm": 0.00520232446899376
            }
          },
          "gradient": {
            "max_abs": 0.005127273974924413,
            "norm": 0.038869002197099135
          },
          "mass": 0.3,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.020936520001719035,
          "blocks": {
            "H96": {
              "max_abs": 0.0058189155969767346,
              "norm": 0.01868714867575321
            },
            "Q60": {
              "max_abs": 0.007060556394623985,
              "norm": 0.01393124743960994
            },
            "T11": {
              "max_abs": 0.001248744873494986,
              "norm": 0.0039027852638331226
            },
            "bias": {
              "max_abs": 0.00043715465557816183,
              "norm": 0.0006828503631609487
            }
          },
          "gradient": {
            "max_abs": 0.007060556394623985,
            "norm": 0.02364291010614822
          },
          "mass": 0.03333333333333333,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.011898415866789396,
          "blocks": {
            "H96": {
              "max_abs": 0.005279928038532763,
              "norm": 0.033011102092549455
            },
            "Q60": {
              "max_abs": 0.0034102913024969747,
              "norm": 0.01934021479537104
            },
            "T11": {
              "max_abs": 0.004682248656218075,
              "norm": 0.012331981095238809
            },
            "bias": {
              "max_abs": 0.0033708017535992686,
              "norm": 0.005776190621351097
            }
          },
          "gradient": {
            "max_abs": 0.005279928038532763,
            "norm": 0.040610576276671126
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.019345398423992452,
          "blocks": {
            "H96": {
              "max_abs": 0.0027222056650656073,
              "norm": 0.013454921654385265
            },
            "Q60": {
              "max_abs": 0.0025435776985029985,
              "norm": 0.010078116369002436
            },
            "T11": {
              "max_abs": 0.001126608450197966,
              "norm": 0.0033005437439234528
            },
            "bias": {
              "max_abs": 0.000351943221436085,
              "norm": 0.0006432572399464021
            }
          },
          "gradient": {
            "max_abs": 0.0027222056650656073,
            "norm": 0.017143824402830778
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.028094738042899213,
          "blocks": {
            "H96": {
              "max_abs": 0.0048971669569388854,
              "norm": 0.031040702714592413
            },
            "Q60": {
              "max_abs": 0.004053499905956145,
              "norm": 0.01888917550645204
            },
            "T11": {
              "max_abs": 0.0036318299984416788,
              "norm": 0.010364658085009783
            },
            "bias": {
              "max_abs": 0.002978044367301793,
              "norm": 0.0050444183974499
            }
          },
          "gradient": {
            "max_abs": 0.0048971669569388854,
            "norm": 0.03812084037002519
          },
          "mass": 0.3,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.018147446558966086,
          "blocks": {
            "H96": {
              "max_abs": 0.00431874494039324,
              "norm": 0.016607346349146863
            },
            "Q60": {
              "max_abs": 0.006783154723595834,
              "norm": 0.013600873428993477
            },
            "T11": {
              "max_abs": 0.0010524208565769566,
              "norm": 0.003867706682943382
            },
            "bias": {
              "max_abs": 0.0003469079444882349,
              "norm": 0.0006273499328418164
            }
          },
          "gradient": {
            "max_abs": 0.006783154723595834,
            "norm": 0.021820642376326686
          },
          "mass": 0.03333333333333333,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.011589377069614383,
          "blocks": {
            "H96": {
              "max_abs": 0.00523391748388484,
              "norm": 0.032409984555722526
            },
            "Q60": {
              "max_abs": 0.0033437119337578728,
              "norm": 0.018732187629018855
            },
            "T11": {
              "max_abs": 0.004633050011343205,
              "norm": 0.011992749727038026
            },
            "bias": {
              "max_abs": 0.0033347423355477436,
              "norm": 0.005683427663458502
            }
          },
          "gradient": {
            "max_abs": 0.00523391748388484,
            "norm": 0.039716864784271125
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.019767665951412577,
          "blocks": {
            "H96": {
              "max_abs": 0.0034885734770002804,
              "norm": 0.014051855411901567
            },
            "Q60": {
              "max_abs": 0.00252566092432618,
              "norm": 0.010080815078707533
            },
            "T11": {
              "max_abs": 0.0012532666727788325,
              "norm": 0.0033220618838072763
            },
            "bias": {
              "max_abs": 0.00031072246471976764,
              "norm": 0.000529948260936107
            }
          },
          "gradient": {
            "max_abs": 0.0034885734770002804,
            "norm": 0.017618013891673456
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.028835931481049275,
          "blocks": {
            "H96": {
              "max_abs": 0.0049317779811498125,
              "norm": 0.03162519170038389
            },
            "Q60": {
              "max_abs": 0.004250990509576563,
              "norm": 0.01919838615717158
            },
            "T11": {
              "max_abs": 0.0036402880973839874,
              "norm": 0.010655081212134623
            },
            "bias": {
              "max_abs": 0.002992958668217652,
              "norm": 0.005150015118400256
            }
          },
          "gradient": {
            "max_abs": 0.0049317779811498125,
            "norm": 0.038843071357487206
          },
          "mass": 0.3,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.01998361598563405,
          "blocks": {
            "H96": {
              "max_abs": 0.006136481501499045,
              "norm": 0.01895192400011488
            },
            "Q60": {
              "max_abs": 0.007140163129554351,
              "norm": 0.014092579698296392
            },
            "T11": {
              "max_abs": 0.0011336983204597115,
              "norm": 0.0035829247933646816
            },
            "bias": {
              "max_abs": 0.00033581682354190395,
              "norm": 0.0005948581652137593
            }
          },
          "gradient": {
            "max_abs": 0.007140163129554351,
            "norm": 0.023894924820358713
          },
          "mass": 0.03333333333333333,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.011833019447946494,
          "blocks": {
            "H96": {
              "max_abs": 0.005219675730736131,
              "norm": 0.0326487670994664
            },
            "Q60": {
              "max_abs": 0.0033547126590491084,
              "norm": 0.019258440040695986
            },
            "T11": {
              "max_abs": 0.004601175782089497,
              "norm": 0.01225581964890969
            },
            "bias": {
              "max_abs": 0.0033320063695298084,
              "norm": 0.005681231712096213
            }
          },
          "gradient": {
            "max_abs": 0.005219675730736131,
            "norm": 0.04024066369916643
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/a438173492525b327e14/query-diagnostic.json",
    "sha256": "e815c6ab2e00a8c2568aa5b1fe0e32167b75093bc74cad1254cba72eb5f2bb0e"
  },
  "query_seconds": 0.6439797000493854,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 12
  },
  "role_id": "source/f0/vless/G1/i1/trojan"
}
```

### source/f0/vless/G2/i1/trojan

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/494d89659e779c4aef7c/training-response-complete.json",
    "sha256": "d42f740a6004ce13e6dff75dfabd9cdc35d790be583e3de72d0027c501b6b5ca"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/494d89659e779c4aef7c",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.4485194000881165,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 2.918157000094652
    },
    "role_id": "source/f0/vless/G2/i1/trojan",
    "role_seconds": 3.4802143573760986,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 8.326672684688674e-17,
      "HVP_relative_error": 6.792938629152157e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.07602943002224953,
        "dimensions": 167,
        "gradient_replay_error": 3.469446951953614e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.06800077264589595,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 9.708927355019364e-06,
        "objective": 0.14403020266814548,
        "objective_replay_error": 5.551115123125783e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.06800077264589595,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.017985254502638524,
          "N_gradient": {
            "max_abs": 0.005209070171817656,
            "norm": 0.019561257978866434
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.14403020266814542,
          "total_gradient": {
            "max_abs": 9.708927355019364e-06,
            "norm": 8.049311980366867e-05
          },
          "weighted_data_CE": 0.07602943002224948
        },
        {
          "N_CE": 0.02259850904330036,
          "N_gradient": {
            "max_abs": 0.04013364635648905,
            "norm": 0.12154880761989657
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.14864345720880728,
          "total_gradient": {
            "max_abs": 0.041198717022668405,
            "norm": 0.11750863577120468
          },
          "weighted_data_CE": 0.08064268456291133
        },
        {
          "N_CE": 0.020656027458703048,
          "N_gradient": {
            "max_abs": 0.007275075657916152,
            "norm": 0.02987386536543471
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.14670097562420997,
          "total_gradient": {
            "max_abs": 0.005376638120567976,
            "norm": 0.01897320808727005
          },
          "weighted_data_CE": 0.07870020297831402
        },
        {
          "N_CE": 0.028448690029829755,
          "N_gradient": {
            "max_abs": 0.08897749581102565,
            "norm": 0.24375216047642045
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.15329717795896597,
          "total_gradient": {
            "max_abs": 0.0879530347077636,
            "norm": 0.24578673850422575
          },
          "weighted_data_CE": 0.08598560263218442
        },
        {
          "N_CE": 0.018177583547375406,
          "N_gradient": {
            "max_abs": 0.004716200268469998,
            "norm": 0.018453361378091008
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.14302607147651164,
          "total_gradient": {
            "max_abs": 9.201849440398143e-06,
            "norm": 7.744497025969793e-05
          },
          "weighted_data_CE": 0.0757144961497301
        },
        {
          "N_CE": 0.02968950628848651,
          "N_gradient": {
            "max_abs": 0.08091845276388814,
            "norm": 0.23053784095764754
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.15453799421762274,
          "total_gradient": {
            "max_abs": 0.07989399166062609,
            "norm": 0.23238867686946324
          },
          "weighted_data_CE": 0.08722641889084119
        },
        {
          "N_CE": 0.01923446069248921,
          "N_gradient": {
            "max_abs": 0.00809068424010182,
            "norm": 0.03092705530959872
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.1458867977835006,
          "total_gradient": {
            "max_abs": 0.007032379078237401,
            "norm": 0.02526306646550259
          },
          "weighted_data_CE": 0.0777078032580644
        },
        {
          "N_CE": 0.02194719010066424,
          "N_gradient": {
            "max_abs": 0.03317157347151167,
            "norm": 0.10524651538754928
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.14859952719167566,
          "total_gradient": {
            "max_abs": 0.03422987863337607,
            "norm": 0.1010980024393528
          },
          "weighted_data_CE": 0.08042053266623944
        },
        {
          "N_CE": 0.01808292621483367,
          "N_gradient": {
            "max_abs": 0.005133627686560543,
            "norm": 0.020205980281278516
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.14473526330584507,
          "total_gradient": {
            "max_abs": 9.949544688716964e-06,
            "norm": 8.121378144840902e-05
          },
          "weighted_data_CE": 0.07655626878040886
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.02259850904330036,
          "N_old_loss": 0.017985254502638524,
          "alpha_equivalence_error": 2.0816681711721685e-17,
          "d": {
            "max_abs": 0.041194634326922594,
            "norm": 0.11750586706567011
          },
          "delta_N_loss": 0.004613254540661835,
          "linear_absolute_residual": 1.734723475976807e-16,
          "linear_residual": 4.2110422979118066e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.18053699512236646,
            "norm": 0.9423455438774856
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.020656027458703048,
          "N_old_loss": 0.017985254502638524,
          "alpha_equivalence_error": 2.42861286636753e-17,
          "d": {
            "max_abs": 0.005372555424822166,
            "norm": 0.018965883732673303
          },
          "delta_N_loss": 0.0026707729560645245,
          "linear_absolute_residual": 5.0306980803327406e-17,
          "linear_residual": 9.363696942222348e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.0842428352171157,
            "norm": 0.5967128409126411
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.14403020266814548,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.008511998235814461,
        "norm": 0.011564772775044634
      },
      "residual_correction_equation": 4.719829572395256e-14,
      "seconds": 0.4313215999864042,
      "slot_gradients": [
        {
          "CE": 0.019874048074616478,
          "blocks": {
            "H96": {
              "max_abs": 0.0024920085578353044,
              "norm": 0.013503657775436655
            },
            "Q60": {
              "max_abs": 0.001965051125196486,
              "norm": 0.012045712614182727
            },
            "T11": {
              "max_abs": 0.0012986218545532032,
              "norm": 0.0033099520789928224
            },
            "bias": {
              "max_abs": 0.000607479444206045,
              "norm": 0.0007084909343227564
            }
          },
          "gradient": {
            "max_abs": 0.0024920085578353044,
            "norm": 0.018409391838646875
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.026174012850530528,
          "blocks": {
            "H96": {
              "max_abs": 0.006008893553779422,
              "norm": 0.03096173459549104
            },
            "Q60": {
              "max_abs": 0.003959330352521428,
              "norm": 0.02072626970276975
            },
            "T11": {
              "max_abs": 0.005162240826231081,
              "norm": 0.011765828432092238
            },
            "bias": {
              "max_abs": 0.0037772438627341753,
              "norm": 0.004881653777729728
            }
          },
          "gradient": {
            "max_abs": 0.006008893553779422,
            "norm": 0.03937604001486984
          },
          "mass": 0.3,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.017985254502638524,
          "blocks": {
            "H96": {
              "max_abs": 0.005209070171817656,
              "norm": 0.01664996375435016
            },
            "Q60": {
              "max_abs": 0.003936106752717883,
              "norm": 0.00976527047399945
            },
            "T11": {
              "max_abs": 0.0011397609839832853,
              "norm": 0.0031507036568214925
            },
            "bias": {
              "max_abs": 0.00025955213029191265,
              "norm": 0.0003661689925675229
            }
          },
          "gradient": {
            "max_abs": 0.005209070171817656,
            "norm": 0.019561257978866434
          },
          "mass": 0.03333333333333333,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.011996114594463963,
          "blocks": {
            "H96": {
              "max_abs": 0.005661235638679226,
              "norm": 0.032557212501325705
            },
            "Q60": {
              "max_abs": 0.0033655016530326942,
              "norm": 0.019483106301141678
            },
            "T11": {
              "max_abs": 0.002791355736117866,
              "norm": 0.01117004299474147
            },
            "bias": {
              "max_abs": 0.00384882093782256,
              "norm": 0.005148866847078429
            }
          },
          "gradient": {
            "max_abs": 0.005661235638679226,
            "norm": 0.03988538839363836
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.019874947053167988,
          "blocks": {
            "H96": {
              "max_abs": 0.0020033432325115017,
              "norm": 0.013312438638699282
            },
            "Q60": {
              "max_abs": 0.001991756773300058,
              "norm": 0.011805094660280051
            },
            "T11": {
              "max_abs": 0.001132617489688954,
              "norm": 0.0031845571632599006
            },
            "bias": {
              "max_abs": 0.0005800581239661839,
              "norm": 0.0006657921653844924
            }
          },
          "gradient": {
            "max_abs": 0.0020033432325115017,
            "norm": 0.018087729707756676
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.02596428755234162,
          "blocks": {
            "H96": {
              "max_abs": 0.006275135432957029,
              "norm": 0.031838522975241125
            },
            "Q60": {
              "max_abs": 0.003957343867610363,
              "norm": 0.020987191699698874
            },
            "T11": {
              "max_abs": 0.0053748383340014175,
              "norm": 0.011767675654787537
            },
            "bias": {
              "max_abs": 0.003940337473326972,
              "norm": 0.005045153829602344
            }
          },
          "gradient": {
            "max_abs": 0.006275135432957029,
            "norm": 0.040225433846827516
          },
          "mass": 0.3,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.018177583547375406,
          "blocks": {
            "H96": {
              "max_abs": 0.004716200268469998,
              "norm": 0.01529037889633913
            },
            "Q60": {
              "max_abs": 0.0038115217264697286,
              "norm": 0.009827289961427838
            },
            "T11": {
              "max_abs": 0.001031281777792129,
              "norm": 0.0031537009256372246
            },
            "bias": {
              "max_abs": 0.0002917002289508638,
              "norm": 0.0004576044607106863
            }
          },
          "gradient": {
            "max_abs": 0.004716200268469998,
            "norm": 0.018453361378091008
          },
          "mass": 0.03333333333333333,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.011697677996845072,
          "blocks": {
            "H96": {
              "max_abs": 0.005690149605407627,
              "norm": 0.032275062838624996
            },
            "Q60": {
              "max_abs": 0.0031010325941933843,
              "norm": 0.01938649566493873
            },
            "T11": {
              "max_abs": 0.002834672756814967,
              "norm": 0.010827069654675229
            },
            "bias": {
              "max_abs": 0.0038706986040998254,
              "norm": 0.005142946765711511
            }
          },
          "gradient": {
            "max_abs": 0.005690149605407627,
            "norm": 0.0395119125599611
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.02001565048824781,
          "blocks": {
            "H96": {
              "max_abs": 0.002439531042563072,
              "norm": 0.013683439671927061
            },
            "Q60": {
              "max_abs": 0.0018801093159101898,
              "norm": 0.011982913216234292
            },
            "T11": {
              "max_abs": 0.0013790542969670362,
              "norm": 0.0032905159372004986
            },
            "bias": {
              "max_abs": 0.0005691575624407422,
              "norm": 0.0006836723343174177
            }
          },
          "gradient": {
            "max_abs": 0.002439531042563072,
            "norm": 0.018496530306972476
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.026372789639920464,
          "blocks": {
            "H96": {
              "max_abs": 0.006154100270444326,
              "norm": 0.03156877311993852
            },
            "Q60": {
              "max_abs": 0.003932992579039267,
              "norm": 0.020927333040496883
            },
            "T11": {
              "max_abs": 0.0052204544345602595,
              "norm": 0.011642948188443678
            },
            "bias": {
              "max_abs": 0.0038544898620239466,
              "norm": 0.004975712702489858
            }
          },
          "gradient": {
            "max_abs": 0.006154100270444326,
            "norm": 0.03993565654778356
          },
          "mass": 0.3,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.01808292621483367,
          "blocks": {
            "H96": {
              "max_abs": 0.005133627686560543,
              "norm": 0.017421519086947283
            },
            "Q60": {
              "max_abs": 0.0037498173031575693,
              "norm": 0.009695248553015524
            },
            "T11": {
              "max_abs": 0.0010215458037997286,
              "norm": 0.0032576574630252715
            },
            "bias": {
              "max_abs": 0.00029837177604664727,
              "norm": 0.000402660128885266
            }
          },
          "gradient": {
            "max_abs": 0.005133627686560543,
            "norm": 0.020205980281278516
          },
          "mass": 0.03333333333333333,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.01208490243740691,
          "blocks": {
            "H96": {
              "max_abs": 0.005767083687362108,
              "norm": 0.03327113760422615
            },
            "Q60": {
              "max_abs": 0.0033508791620757436,
              "norm": 0.01980462521910519
            },
            "T11": {
              "max_abs": 0.0028096018737242983,
              "norm": 0.011144602081278548
            },
            "bias": {
              "max_abs": 0.003926989621215578,
              "norm": 0.0052332758947802715
            }
          },
          "gradient": {
            "max_abs": 0.005767083687362108,
            "norm": 0.04062980568116829
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/494d89659e779c4aef7c/query-diagnostic.json",
    "sha256": "80123e1ebd2472525f67a0f20a38f76ff8d4ecf3a4e86fbe2a44226798485e61"
  },
  "query_seconds": 0.6353112999349833,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 12
  },
  "role_id": "source/f0/vless/G2/i1/trojan"
}
```

### source/f0/trojan/G0/i1/vmess

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/1d3094ce08c34cb7b592/training-response-complete.json",
    "sha256": "f77671d4e7ed117c9373d9b4c4a432ce5c56aca34c81b8ce584bbc6a0ca0a8be"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/1d3094ce08c34cb7b592",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.44226590008474886,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 3.4754705000668764
    },
    "role_id": "source/f0/trojan/G0/i1/vmess",
    "role_seconds": 4.0299458503723145,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 1.6653345369377348e-16,
      "HVP_relative_error": 7.078620669504574e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.09802603747833796,
        "dimensions": 167,
        "gradient_replay_error": 5.204170427930421e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.0735427942227127,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 8.14069284167814e-06,
        "objective": 0.17156883170105067,
        "objective_replay_error": 2.7755575615628914e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.0735427942227127,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.028384987187233052,
          "N_gradient": {
            "max_abs": 0.005297764738752887,
            "norm": 0.028994035281254382
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.17156883170105064,
          "total_gradient": {
            "max_abs": 8.14069284167814e-06,
            "norm": 7.279295332873414e-05
          },
          "weighted_data_CE": 0.09802603747833794
        },
        {
          "N_CE": 0.03737277834870523,
          "N_gradient": {
            "max_abs": 0.08148646293039204,
            "norm": 0.26650138252335603
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.1805566228625228,
          "total_gradient": {
            "max_abs": 0.08240366883731691,
            "norm": 0.26099334706821514
          },
          "weighted_data_CE": 0.1070138286398101
        },
        {
          "N_CE": 0.032268363770044564,
          "N_gradient": {
            "max_abs": 0.027080333718577577,
            "norm": 0.07166072548852925
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.17545220828386215,
          "total_gradient": {
            "max_abs": 0.022236075317237054,
            "norm": 0.062021494686339135
          },
          "weighted_data_CE": 0.10190941406114945
        },
        {
          "N_CE": 0.05219782621308041,
          "N_gradient": {
            "max_abs": 0.16614016010997162,
            "norm": 0.34978181344839504
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.19123459578168256,
          "total_gradient": {
            "max_abs": 0.16674005807236697,
            "norm": 0.3536838079917747
          },
          "weighted_data_CE": 0.11885007932432018
        },
        {
          "N_CE": 0.027052276735510333,
          "N_gradient": {
            "max_abs": 0.005167041308398633,
            "norm": 0.027278553440661543
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.16608904630411248,
          "total_gradient": {
            "max_abs": 8.98266132672227e-06,
            "norm": 6.409164766214335e-05
          },
          "weighted_data_CE": 0.0937045298467501
        },
        {
          "N_CE": 0.05324163678903164,
          "N_gradient": {
            "max_abs": 0.13922013475690387,
            "norm": 0.32503066501019606
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.1922784063576338,
          "total_gradient": {
            "max_abs": 0.13982003271929916,
            "norm": 0.32862525151880373
          },
          "weighted_data_CE": 0.11989388990027142
        },
        {
          "N_CE": 0.03187383609301689,
          "N_gradient": {
            "max_abs": 0.022971893195320097,
            "norm": 0.06576527186292373
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.17518523083710227,
          "total_gradient": {
            "max_abs": 0.024326940931432575,
            "norm": 0.06250582181696106
          },
          "weighted_data_CE": 0.10150004170721574
        },
        {
          "N_CE": 0.03850297690371891,
          "N_gradient": {
            "max_abs": 0.08585360793952998,
            "norm": 0.2902975461935004
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.1818143716478043,
          "total_gradient": {
            "max_abs": 0.08714861486920193,
            "norm": 0.285451550982472
          },
          "weighted_data_CE": 0.10812918251791778
        },
        {
          "N_CE": 0.02845411142535863,
          "N_gradient": {
            "max_abs": 0.0061863405930778145,
            "norm": 0.030017224414628986
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.17176550616944403,
          "total_gradient": {
            "max_abs": 9.53108056166941e-06,
            "norm": 5.5924752200370345e-05
          },
          "weighted_data_CE": 0.0980803170395575
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.03737277834870523,
          "N_old_loss": 0.028384987187233052,
          "alpha_equivalence_error": 8.326672684688674e-17,
          "d": {
            "max_abs": 0.0824062473520573,
            "norm": 0.26098862391152505
          },
          "delta_N_loss": 0.008987791161472174,
          "linear_absolute_residual": 2.636779683484747e-16,
          "linear_residual": 3.1997327486833055e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.24557137617416075,
            "norm": 1.3388741922203875
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.032268363770044564,
          "N_old_loss": 0.028384987187233052,
          "alpha_equivalence_error": 6.245004513516506e-17,
          "d": {
            "max_abs": 0.022240405184917593,
            "norm": 0.06202639021150149
          },
          "delta_N_loss": 0.0038833765828115117,
          "linear_absolute_residual": 8.673617379884035e-17,
          "linear_residual": 3.899936762737614e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.12824296335788302,
            "norm": 0.7643645105275136
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.17156883170105067,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.0028219413367363837,
        "norm": 0.004604614404036772
      },
      "residual_correction_equation": 3.745772834596825e-14,
      "seconds": 0.42339339992031455,
      "slot_gradients": [
        {
          "CE": 0.01792630471409414,
          "blocks": {
            "H96": {
              "max_abs": 0.0032937769099233485,
              "norm": 0.014112631565043358
            },
            "Q60": {
              "max_abs": 0.002356774584904522,
              "norm": 0.010824175472489869
            },
            "T11": {
              "max_abs": 0.001377291426223247,
              "norm": 0.0045604765946609
            },
            "bias": {
              "max_abs": 0.0005273374029909734,
              "norm": 0.0009078081879283702
            }
          },
          "gradient": {
            "max_abs": 0.0032937769099233485,
            "norm": 0.018383449263574807
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.02915180206934565,
          "blocks": {
            "H96": {
              "max_abs": 0.007388059999154531,
              "norm": 0.04010423052375425
            },
            "Q60": {
              "max_abs": 0.006688999258731128,
              "norm": 0.04030135151898184
            },
            "T11": {
              "max_abs": 0.005824365082296152,
              "norm": 0.021359306311947088
            },
            "bias": {
              "max_abs": 0.003427126325488485,
              "norm": 0.004849506045991195
            }
          },
          "gradient": {
            "max_abs": 0.007388059999154531,
            "norm": 0.060928531208101926
          },
          "mass": 0.29999999999999993,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.028384987187233052,
          "blocks": {
            "H96": {
              "max_abs": 0.005297764738752887,
              "norm": 0.022871430978939483
            },
            "Q60": {
              "max_abs": 0.004405941545300584,
              "norm": 0.016975380699532496
            },
            "T11": {
              "max_abs": 0.0020335311842410797,
              "norm": 0.005374665011036985
            },
            "bias": {
              "max_abs": 0.0005227836679620691,
              "norm": 0.000707921599688632
            }
          },
          "gradient": {
            "max_abs": 0.005297764738752887,
            "norm": 0.028994035281254382
          },
          "mass": 0.033333333333333326,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.022562943507665086,
          "blocks": {
            "H96": {
              "max_abs": 0.008612584619912987,
              "norm": 0.0479179233667399
            },
            "Q60": {
              "max_abs": 0.006973952408463571,
              "norm": 0.04763066938837421
            },
            "T11": {
              "max_abs": 0.006886132292152684,
              "norm": 0.026525447443016614
            },
            "bias": {
              "max_abs": 0.004371763035543567,
              "norm": 0.005729247264812246
            }
          },
          "gradient": {
            "max_abs": 0.008612584619912987,
            "norm": 0.07280955763111709
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.017244407281709794,
          "blocks": {
            "H96": {
              "max_abs": 0.0029366065879835885,
              "norm": 0.013983242293564624
            },
            "Q60": {
              "max_abs": 0.001963213322863488,
              "norm": 0.010693845430832554
            },
            "T11": {
              "max_abs": 0.0011619572428348067,
              "norm": 0.004097617860448285
            },
            "bias": {
              "max_abs": 0.0005299365745590695,
              "norm": 0.0009022696303948505
            }
          },
          "gradient": {
            "max_abs": 0.0029366065879835885,
            "norm": 0.018096794129217206
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.027864284263245935,
          "blocks": {
            "H96": {
              "max_abs": 0.006945682360189079,
              "norm": 0.03772108263061248
            },
            "Q60": {
              "max_abs": 0.006326896574338017,
              "norm": 0.03819274826419969
            },
            "T11": {
              "max_abs": 0.005544780710751461,
              "norm": 0.0203807922994905
            },
            "bias": {
              "max_abs": 0.003181843502229977,
              "norm": 0.0045497570340497975
            }
          },
          "gradient": {
            "max_abs": 0.006945682360189079,
            "norm": 0.05759898504853952
          },
          "mass": 0.29999999999999993,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.027052276735510333,
          "blocks": {
            "H96": {
              "max_abs": 0.005167041308398633,
              "norm": 0.021235015970568257
            },
            "Q60": {
              "max_abs": 0.003399326210561059,
              "norm": 0.01629010317505875
            },
            "T11": {
              "max_abs": 0.0021104653167138936,
              "norm": 0.0052010721145582485
            },
            "bias": {
              "max_abs": 0.0006222337723978857,
              "norm": 0.0008803192317814176
            }
          },
          "gradient": {
            "max_abs": 0.005167041308398633,
            "norm": 0.027278553440661543
          },
          "mass": 0.033333333333333326,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.021543561566284036,
          "blocks": {
            "H96": {
              "max_abs": 0.008486706387050558,
              "norm": 0.04656823851772199
            },
            "Q60": {
              "max_abs": 0.006825033915188549,
              "norm": 0.046357435755600265
            },
            "T11": {
              "max_abs": 0.006800733457720276,
              "norm": 0.025772275362134237
            },
            "bias": {
              "max_abs": 0.004298545019028864,
              "norm": 0.005582131676613747
            }
          },
          "gradient": {
            "max_abs": 0.008486706387050558,
            "norm": 0.07080242269777764
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.018151353296231312,
          "blocks": {
            "H96": {
              "max_abs": 0.0033695283233356327,
              "norm": 0.014552588413584205
            },
            "Q60": {
              "max_abs": 0.002229673116112079,
              "norm": 0.010762607777930767
            },
            "T11": {
              "max_abs": 0.0013479072889322236,
              "norm": 0.004738452400442774
            },
            "bias": {
              "max_abs": 0.00056352738677026,
              "norm": 0.0009440301058294163
            }
          },
          "gradient": {
            "max_abs": 0.0033695283233356327,
            "norm": 0.01873381113678515
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.02932649603086057,
          "blocks": {
            "H96": {
              "max_abs": 0.007161126298852136,
              "norm": 0.03957123389232448
            },
            "Q60": {
              "max_abs": 0.0066111984025663635,
              "norm": 0.039833709320943406
            },
            "T11": {
              "max_abs": 0.005609134557303774,
              "norm": 0.021009690230804276
            },
            "bias": {
              "max_abs": 0.0033107530322192807,
              "norm": 0.004769934142499863
            }
          },
          "gradient": {
            "max_abs": 0.007161126298852136,
            "norm": 0.06013955691011202
          },
          "mass": 0.29999999999999993,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.02845411142535863,
          "blocks": {
            "H96": {
              "max_abs": 0.0061863405930778145,
              "norm": 0.023800152712190544
            },
            "Q60": {
              "max_abs": 0.004135147637984906,
              "norm": 0.01715961039651577
            },
            "T11": {
              "max_abs": 0.0023903383096414476,
              "norm": 0.006283737175394664
            },
            "bias": {
              "max_abs": 0.0006080134516801204,
              "norm": 0.0008055498649732769
            }
          },
          "gradient": {
            "max_abs": 0.0061863405930778145,
            "norm": 0.030017224414628986
          },
          "mass": 0.033333333333333326,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.02214835628710697,
          "blocks": {
            "H96": {
              "max_abs": 0.008600476236966708,
              "norm": 0.04824974654019229
            },
            "Q60": {
              "max_abs": 0.006946268242394717,
              "norm": 0.047672584009168385
            },
            "T11": {
              "max_abs": 0.0068626799006497345,
              "norm": 0.02654009266590558
            },
            "bias": {
              "max_abs": 0.0043555435643435085,
              "norm": 0.005770423866470669
            }
          },
          "gradient": {
            "max_abs": 0.008600476236966708,
            "norm": 0.07306427045839577
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/1d3094ce08c34cb7b592/query-diagnostic.json",
    "sha256": "5c6c73a03f229693cb2cfb2109784a3d8dc961d46a104ccec1a824abe77db8f3"
  },
  "query_seconds": 0.6400371000636369,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 9
  },
  "role_id": "source/f0/trojan/G0/i1/vmess"
}
```

### source/f0/trojan/G1/i1/vmess

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/142f71afe758350cf577/training-response-complete.json",
    "sha256": "e3205ecde2996ed6e31197b7d95ef254b26aae192c794dc99080099bf4e0ce49"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/142f71afe758350cf577",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.4487457999493927,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 3.2797356999944896
    },
    "role_id": "source/f0/trojan/G1/i1/vmess",
    "role_seconds": 3.906928539276123,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 5.551115123125783e-17,
      "HVP_relative_error": 5.588260430302827e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.09573608178225522,
        "dimensions": 167,
        "gradient_replay_error": 3.469446951953614e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.06837518639203856,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 7.441812272545509e-06,
        "objective": 0.16411126817429378,
        "objective_replay_error": 5.551115123125783e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.06837518639203856,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.0347500822568307,
          "N_gradient": {
            "max_abs": 0.005393185570773956,
            "norm": 0.03042698864341049
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.16411126817429383,
          "total_gradient": {
            "max_abs": 7.441812272545509e-06,
            "norm": 7.864614238398589e-05
          },
          "weighted_data_CE": 0.09573608178225528
        },
        {
          "N_CE": 0.037378430428283344,
          "N_gradient": {
            "max_abs": 0.041803103320014925,
            "norm": 0.1599812515379497
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.16673961634574647,
          "total_gradient": {
            "max_abs": 0.04104886375482897,
            "norm": 0.15680634230952065
          },
          "weighted_data_CE": 0.09836442995370791
        },
        {
          "N_CE": 0.03553998128888346,
          "N_gradient": {
            "max_abs": 0.009522651494956154,
            "norm": 0.0390569541700982
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.16490116720634662,
          "total_gradient": {
            "max_abs": 0.00956143104935772,
            "norm": 0.03189682583797848
          },
          "weighted_data_CE": 0.09652598081430806
        },
        {
          "N_CE": 0.05096218035817579,
          "N_gradient": {
            "max_abs": 0.05696459511874495,
            "norm": 0.196142828640644
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.17753826684766397,
          "total_gradient": {
            "max_abs": 0.056596793171999366,
            "norm": 0.19754724236067536
          },
          "weighted_data_CE": 0.10874232678550542
        },
        {
          "N_CE": 0.02942997303418748,
          "N_gradient": {
            "max_abs": 0.005094171185537489,
            "norm": 0.029010509261677128
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.15600605952367563,
          "total_gradient": {
            "max_abs": 9.144351996037887e-06,
            "norm": 8.41221873392649e-05
          },
          "weighted_data_CE": 0.08721011946151709
        },
        {
          "N_CE": 0.048389496887418636,
          "N_gradient": {
            "max_abs": 0.06825101876566932,
            "norm": 0.20438007172226677
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.17496558337690682,
          "total_gradient": {
            "max_abs": 0.06788321681892373,
            "norm": 0.20696371696628443
          },
          "weighted_data_CE": 0.10616964331474828
        },
        {
          "N_CE": 0.0380834857807643,
          "N_gradient": {
            "max_abs": 0.009107296704735004,
            "norm": 0.0465696516636324
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.1670718306435845,
          "total_gradient": {
            "max_abs": 0.010102372323248076,
            "norm": 0.03177742095849172
          },
          "weighted_data_CE": 0.0983349139803605
        },
        {
          "N_CE": 0.03609295319589531,
          "N_gradient": {
            "max_abs": 0.037361025173165,
            "norm": 0.13253367122462287
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.16508129805871552,
          "total_gradient": {
            "max_abs": 0.03780981261737974,
            "norm": 0.12843483890524338
          },
          "weighted_data_CE": 0.09634438139549152
        },
        {
          "N_CE": 0.03268572110373374,
          "N_gradient": {
            "max_abs": 0.005830290805020551,
            "norm": 0.030152681356515068
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.16167406596655393,
          "total_gradient": {
            "max_abs": 9.862805987567162e-06,
            "norm": 9.838511368693671e-05
          },
          "weighted_data_CE": 0.09293714930332993
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.037378430428283344,
          "N_old_loss": 0.0347500822568307,
          "alpha_equivalence_error": 3.469446951953614e-17,
          "d": {
            "max_abs": 0.04104814471635363,
            "norm": 0.1568195202745633
          },
          "delta_N_loss": 0.0026283481714526463,
          "linear_absolute_residual": 1.3183898417423734e-16,
          "linear_residual": 3.211813471358001e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.1459544388293693,
            "norm": 1.2626919359755742
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.03553998128888346,
          "N_old_loss": 0.0347500822568307,
          "alpha_equivalence_error": 2.6020852139652106e-17,
          "d": {
            "max_abs": 0.009562474402995708,
            "norm": 0.031893688181005894
          },
          "delta_N_loss": 0.0007898990320527599,
          "linear_absolute_residual": 3.469446951953614e-17,
          "linear_residual": 3.628189531013766e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.1781257529139076,
            "norm": 0.8487525886928476
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.16411126817429378,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.0028915586525016016,
        "norm": 0.00682814295937983
      },
      "residual_correction_equation": 2.54958568203795e-14,
      "seconds": 0.5004656000528485,
      "slot_gradients": [
        {
          "CE": 0.01872715608687474,
          "blocks": {
            "H96": {
              "max_abs": 0.002450914763268773,
              "norm": 0.013859303995712068
            },
            "Q60": {
              "max_abs": 0.0022671656755446235,
              "norm": 0.010840551490037787
            },
            "T11": {
              "max_abs": 0.000996885128674488,
              "norm": 0.00273839114205725
            },
            "bias": {
              "max_abs": 0.0005607613056402082,
              "norm": 0.0009847415704892048
            }
          },
          "gradient": {
            "max_abs": 0.002450914763268773,
            "norm": 0.017834415209399723
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.029689441066666728,
          "blocks": {
            "H96": {
              "max_abs": 0.007806251646445876,
              "norm": 0.05503515583725188
            },
            "Q60": {
              "max_abs": 0.008208239132815922,
              "norm": 0.055944897017275896
            },
            "T11": {
              "max_abs": 0.004627594568699738,
              "norm": 0.01520166336820603
            },
            "bias": {
              "max_abs": 0.005125137455786929,
              "norm": 0.007660850630000268
            }
          },
          "gradient": {
            "max_abs": 0.008208239132815922,
            "norm": 0.08030242263991565
          },
          "mass": 0.29999999999999993,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.0347500822568307,
          "blocks": {
            "H96": {
              "max_abs": 0.005393185570773956,
              "norm": 0.02304357473805518
            },
            "Q60": {
              "max_abs": 0.004109634721595647,
              "norm": 0.01886486278509564
            },
            "T11": {
              "max_abs": 0.0018335774685024836,
              "norm": 0.006170547973679703
            },
            "bias": {
              "max_abs": 0.0007105110952669051,
              "norm": 0.0009146534873529454
            }
          },
          "gradient": {
            "max_abs": 0.005393185570773956,
            "norm": 0.03042698864341049
          },
          "mass": 0.03333333333333333,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.012569402371883111,
          "blocks": {
            "H96": {
              "max_abs": 0.0074709287944984114,
              "norm": 0.052719014111289195
            },
            "Q60": {
              "max_abs": 0.007634137736919976,
              "norm": 0.053807665574317425
            },
            "T11": {
              "max_abs": 0.005965951751846285,
              "norm": 0.014302302329519737
            },
            "bias": {
              "max_abs": 0.0049374436239990795,
              "norm": 0.007472312401825814
            }
          },
          "gradient": {
            "max_abs": 0.007634137736919976,
            "norm": 0.07703863075093793
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.0176834756790658,
          "blocks": {
            "H96": {
              "max_abs": 0.0023181236156993015,
              "norm": 0.013706630169221305
            },
            "Q60": {
              "max_abs": 0.002061235346912049,
              "norm": 0.010470392797800206
            },
            "T11": {
              "max_abs": 0.000976990611431686,
              "norm": 0.0027254051056881715
            },
            "bias": {
              "max_abs": 0.0004921862468869121,
              "norm": 0.0009349382093777101
            }
          },
          "gradient": {
            "max_abs": 0.0023181236156993015,
            "norm": 0.017487217571171797
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.028188052808218494,
          "blocks": {
            "H96": {
              "max_abs": 0.007301622212727562,
              "norm": 0.051997085810166516
            },
            "Q60": {
              "max_abs": 0.007731171286782934,
              "norm": 0.052701010546343026
            },
            "T11": {
              "max_abs": 0.00419065965832571,
              "norm": 0.014011264842442224
            },
            "bias": {
              "max_abs": 0.004778314233835425,
              "norm": 0.007206594320527395
            }
          },
          "gradient": {
            "max_abs": 0.007731171286782934,
            "norm": 0.07569243019973196
          },
          "mass": 0.29999999999999993,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.02942997303418748,
          "blocks": {
            "H96": {
              "max_abs": 0.005094171185537489,
              "norm": 0.022508312774420714
            },
            "Q60": {
              "max_abs": 0.0031734666659846322,
              "norm": 0.01751187130963354
            },
            "T11": {
              "max_abs": 0.0014412784145041173,
              "norm": 0.0052320893757328455
            },
            "bias": {
              "max_abs": 0.0007303909711155446,
              "norm": 0.0009721664825948357
            }
          },
          "gradient": {
            "max_abs": 0.005094171185537489,
            "norm": 0.029010509261677128
          },
          "mass": 0.03333333333333333,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.01190861794004534,
          "blocks": {
            "H96": {
              "max_abs": 0.006900843671830939,
              "norm": 0.04877931589681769
            },
            "Q60": {
              "max_abs": 0.006979575757274328,
              "norm": 0.049779359720600797
            },
            "T11": {
              "max_abs": 0.005501192576134196,
              "norm": 0.013558041677903811
            },
            "bias": {
              "max_abs": 0.004537445490382099,
              "norm": 0.00689268481215971
            }
          },
          "gradient": {
            "max_abs": 0.006979575757274328,
            "norm": 0.07133537629825792
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.0184452884965532,
          "blocks": {
            "H96": {
              "max_abs": 0.0023178241418371982,
              "norm": 0.01362166697951158
            },
            "Q60": {
              "max_abs": 0.0021034027774785085,
              "norm": 0.010464705292432024
            },
            "T11": {
              "max_abs": 0.0009477735598770437,
              "norm": 0.002674986400762017
            },
            "bias": {
              "max_abs": 0.0005023283565836793,
              "norm": 0.0009090700040104338
            }
          },
          "gradient": {
            "max_abs": 0.0023178241418371982,
            "norm": 0.017408096641351237
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.02942706163275098,
          "blocks": {
            "H96": {
              "max_abs": 0.0078028655153830895,
              "norm": 0.05526345546094848
            },
            "Q60": {
              "max_abs": 0.008250886786435856,
              "norm": 0.0561481694914607
            },
            "T11": {
              "max_abs": 0.004470184968696814,
              "norm": 0.014664744158385982
            },
            "bias": {
              "max_abs": 0.005122404580383218,
              "norm": 0.007677857571609415
            }
          },
          "gradient": {
            "max_abs": 0.008250886786435856,
            "norm": 0.08050261278273439
          },
          "mass": 0.29999999999999993,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.03268572110373374,
          "blocks": {
            "H96": {
              "max_abs": 0.005830290805020551,
              "norm": 0.023433059064270557
            },
            "Q60": {
              "max_abs": 0.003942252026216425,
              "norm": 0.018170249451865437
            },
            "T11": {
              "max_abs": 0.0018329698023518636,
              "norm": 0.00540714636808134
            },
            "bias": {
              "max_abs": 0.0006699701963790426,
              "norm": 0.0008250690207900145
            }
          },
          "gradient": {
            "max_abs": 0.005830290805020551,
            "norm": 0.030152681356515068
          },
          "mass": 0.03333333333333333,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.012379078070292012,
          "blocks": {
            "H96": {
              "max_abs": 0.007489797771406333,
              "norm": 0.05207088040075844
            },
            "Q60": {
              "max_abs": 0.007542316803020584,
              "norm": 0.05320299699420808
            },
            "T11": {
              "max_abs": 0.005908284216825299,
              "norm": 0.014198411062576802
            },
            "bias": {
              "max_abs": 0.004908164479432134,
              "norm": 0.007425450151720031
            }
          },
          "gradient": {
            "max_abs": 0.007542316803020584,
            "norm": 0.07614898332567144
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/142f71afe758350cf577/query-diagnostic.json",
    "sha256": "1e91d70de02e8707a918f3d496634cda7b3e1601c425f408f513ce9ce8712148"
  },
  "query_seconds": 0.7557166998740286,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 12
  },
  "role_id": "source/f0/trojan/G1/i1/vmess"
}
```

### source/f0/trojan/G2/i1/vmess

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/4a6e25cc8cff221ec80e/training-response-complete.json",
    "sha256": "8517e4672f35254c388d0730015cd7db1167ac73d86c01d08c9f7c0e1b13bd91"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/4a6e25cc8cff221ec80e",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.44729289994575083,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 3.277589299948886
    },
    "role_id": "source/f0/trojan/G2/i1/vmess",
    "role_seconds": 3.820138692855835,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 5.551115123125783e-17,
      "HVP_relative_error": 3.449376461704858e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.09896758522972551,
        "dimensions": 167,
        "gradient_replay_error": 5.204170427930421e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.07207575845320432,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 7.636831510517687e-06,
        "objective": 0.17104334368292984,
        "objective_replay_error": 2.7755575615628914e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.07207575845320432,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.030188430721430924,
          "N_gradient": {
            "max_abs": 0.005300013109045494,
            "norm": 0.030342937687655728
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.17104334368292987,
          "total_gradient": {
            "max_abs": 7.636831510517687e-06,
            "norm": 6.674853562568187e-05
          },
          "weighted_data_CE": 0.09896758522972554
        },
        {
          "N_CE": 0.03505057666069268,
          "N_gradient": {
            "max_abs": 0.04191081400713773,
            "norm": 0.14831553571570438
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.17590548962219163,
          "total_gradient": {
            "max_abs": 0.04226557910484774,
            "norm": 0.14138968228420823
          },
          "weighted_data_CE": 0.1038297311689873
        },
        {
          "N_CE": 0.0348739048820238,
          "N_gradient": {
            "max_abs": 0.012703438035203999,
            "norm": 0.04568242614018548
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.17572881784352273,
          "total_gradient": {
            "max_abs": 0.00990775685046082,
            "norm": 0.030746222574003047
          },
          "weighted_data_CE": 0.10365305939031841
        },
        {
          "N_CE": 0.043571776673534124,
          "N_gradient": {
            "max_abs": 0.09899267855830096,
            "norm": 0.267166944706497
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.18203807897831464,
          "total_gradient": {
            "max_abs": 0.10238688049330688,
            "norm": 0.2708199628073279
          },
          "weighted_data_CE": 0.11090666003388515
        },
        {
          "N_CE": 0.029782298791387878,
          "N_gradient": {
            "max_abs": 0.004680788525252943,
            "norm": 0.029487055469046928
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.1682486010961684,
          "total_gradient": {
            "max_abs": 9.76547416826456e-06,
            "norm": 7.933101915386219e-05
          },
          "weighted_data_CE": 0.09711718215173891
        },
        {
          "N_CE": 0.04555572849388835,
          "N_gradient": {
            "max_abs": 0.09766231209767295,
            "norm": 0.25789845403831535
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.18402203079866886,
          "total_gradient": {
            "max_abs": 0.10105651403267889,
            "norm": 0.26158623448422774
          },
          "weighted_data_CE": 0.11289061185423936
        },
        {
          "N_CE": 0.03449969383621917,
          "N_gradient": {
            "max_abs": 0.012678832713448551,
            "norm": 0.04408360836509167
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.17482800633332007,
          "total_gradient": {
            "max_abs": 0.0135407582748113,
            "norm": 0.03589910332964517
          },
          "weighted_data_CE": 0.10327164810384089
        },
        {
          "N_CE": 0.035585991719628285,
          "N_gradient": {
            "max_abs": 0.034652096853659275,
            "norm": 0.11879735025717134
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.1759143042167292,
          "total_gradient": {
            "max_abs": 0.035674913540715524,
            "norm": 0.10880637679374312
          },
          "weighted_data_CE": 0.10435794598725003
        },
        {
          "N_CE": 0.031555899571629256,
          "N_gradient": {
            "max_abs": 0.005477163822116531,
            "norm": 0.03029740022340196
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.17188421206873017,
          "total_gradient": {
            "max_abs": 8.760050131484729e-06,
            "norm": 5.854455299697948e-05
          },
          "weighted_data_CE": 0.10032785383925098
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.03505057666069268,
          "N_old_loss": 0.030188430721430924,
          "alpha_equivalence_error": 8.326672684688674e-17,
          "d": {
            "max_abs": 0.04226756222340364,
            "norm": 0.14140394640550652
          },
          "delta_N_loss": 0.004862145939261757,
          "linear_absolute_residual": 1.0755285551056204e-16,
          "linear_residual": 2.5445720039896174e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.18504040747598707,
            "norm": 0.9496340033762306
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.0348739048820238,
          "N_old_loss": 0.030188430721430924,
          "alpha_equivalence_error": 6.765421556309548e-17,
          "d": {
            "max_abs": 0.009912130841743064,
            "norm": 0.03075603436897388
          },
          "delta_N_loss": 0.004685474160592874,
          "linear_absolute_residual": 7.892991815694472e-17,
          "linear_residual": 7.962961689785843e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.30220625883550317,
            "norm": 0.899146422825206
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.17104334368292984,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.0025097416497502165,
        "norm": 0.005253210305661835
      },
      "residual_correction_equation": 1.464067249402866e-14,
      "seconds": 0.42434650007635355,
      "slot_gradients": [
        {
          "CE": 0.019516589692104687,
          "blocks": {
            "H96": {
              "max_abs": 0.002343142517444777,
              "norm": 0.014551282109254325
            },
            "Q60": {
              "max_abs": 0.0020012854615785282,
              "norm": 0.012814888316780803
            },
            "T11": {
              "max_abs": 0.0014846741478098957,
              "norm": 0.0052059155986527205
            },
            "bias": {
              "max_abs": 0.0007024678348950547,
              "norm": 0.0009193956967935154
            }
          },
          "gradient": {
            "max_abs": 0.002343142517444777,
            "norm": 0.020097463005619598
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.030065614205454342,
          "blocks": {
            "H96": {
              "max_abs": 0.008420355989070386,
              "norm": 0.05195596916675291
            },
            "Q60": {
              "max_abs": 0.0072250179886939915,
              "norm": 0.05229280470407272
            },
            "T11": {
              "max_abs": 0.004600450933070068,
              "norm": 0.014770278165082626
            },
            "bias": {
              "max_abs": 0.00464085924729926,
              "norm": 0.006863209055952915
            }
          },
          "gradient": {
            "max_abs": 0.008420355989070386,
            "norm": 0.07549321102916803
          },
          "mass": 0.3,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.030188430721430924,
          "blocks": {
            "H96": {
              "max_abs": 0.005300013109045494,
              "norm": 0.024710644207974235
            },
            "Q60": {
              "max_abs": 0.005075465150465655,
              "norm": 0.01684371789024408
            },
            "T11": {
              "max_abs": 0.0017125543845282515,
              "norm": 0.005067023927105596
            },
            "bias": {
              "max_abs": 0.000726187316565855,
              "norm": 0.0008320856325395047
            }
          },
          "gradient": {
            "max_abs": 0.005300013109045494,
            "norm": 0.030342937687655728
          },
          "mass": 0.03333333333333333,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.019196950610735588,
          "blocks": {
            "H96": {
              "max_abs": 0.009555481488635258,
              "norm": 0.057597196616166295
            },
            "Q60": {
              "max_abs": 0.007416742637249103,
              "norm": 0.057888437646625386
            },
            "T11": {
              "max_abs": 0.005856806138540713,
              "norm": 0.018975525952356957
            },
            "bias": {
              "max_abs": 0.004792292414914678,
              "norm": 0.0076882327337874845
            }
          },
          "gradient": {
            "max_abs": 0.009555481488635258,
            "norm": 0.08418840644023386
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.019205818337202047,
          "blocks": {
            "H96": {
              "max_abs": 0.0024141878619145865,
              "norm": 0.014612494484339301
            },
            "Q60": {
              "max_abs": 0.002228337946270475,
              "norm": 0.012983733051983175
            },
            "T11": {
              "max_abs": 0.0014989562387978028,
              "norm": 0.005211814946523877
            },
            "bias": {
              "max_abs": 0.0006970203291581109,
              "norm": 0.0009196974937923396
            }
          },
          "gradient": {
            "max_abs": 0.0024141878619145865,
            "norm": 0.02025120187882449
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.029590928056422258,
          "blocks": {
            "H96": {
              "max_abs": 0.00854312194550836,
              "norm": 0.05186670092053262
            },
            "Q60": {
              "max_abs": 0.007369315737795338,
              "norm": 0.05246719497230323
            },
            "T11": {
              "max_abs": 0.004755022535450877,
              "norm": 0.01468906611209563
            },
            "bias": {
              "max_abs": 0.004740401293703005,
              "norm": 0.006916067862061964
            }
          },
          "gradient": {
            "max_abs": 0.00854312194550836,
            "norm": 0.07554178890230111
          },
          "mass": 0.3,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.029782298791387878,
          "blocks": {
            "H96": {
              "max_abs": 0.004680788525252943,
              "norm": 0.023812137751629176
            },
            "Q60": {
              "max_abs": 0.003973121818325281,
              "norm": 0.016587164352115335
            },
            "T11": {
              "max_abs": 0.0015875929147353925,
              "norm": 0.005145032594330367
            },
            "bias": {
              "max_abs": 0.0008055655056610937,
              "norm": 0.0009290609728534392
            }
          },
          "gradient": {
            "max_abs": 0.004680788525252943,
            "norm": 0.029487055469046928
          },
          "mass": 0.03333333333333333,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.018538136966726727,
          "blocks": {
            "H96": {
              "max_abs": 0.009636274078220281,
              "norm": 0.058410348661833256
            },
            "Q60": {
              "max_abs": 0.0076445533848433,
              "norm": 0.05863929341977887
            },
            "T11": {
              "max_abs": 0.0059241836043470416,
              "norm": 0.018675458620113314
            },
            "bias": {
              "max_abs": 0.004930998450236304,
              "norm": 0.007839310571368538
            }
          },
          "gradient": {
            "max_abs": 0.009636274078220281,
            "norm": 0.08520893796118915
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.019456198186364633,
          "blocks": {
            "H96": {
              "max_abs": 0.0024758721693280456,
              "norm": 0.014762561696063029
            },
            "Q60": {
              "max_abs": 0.0019922631881078372,
              "norm": 0.012692473117615358
            },
            "T11": {
              "max_abs": 0.0013335541893824002,
              "norm": 0.0049606490335680825
            },
            "bias": {
              "max_abs": 0.0007296590535969538,
              "norm": 0.000945363072321342
            }
          },
          "gradient": {
            "max_abs": 0.0024758721693280456,
            "norm": 0.02011302691899468
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.02985512427918418,
          "blocks": {
            "H96": {
              "max_abs": 0.00832275935470761,
              "norm": 0.051909875469634284
            },
            "Q60": {
              "max_abs": 0.007189119047564539,
              "norm": 0.052605925060917005
            },
            "T11": {
              "max_abs": 0.004633079423053718,
              "norm": 0.01510743245019005
            },
            "bias": {
              "max_abs": 0.004627220745790132,
              "norm": 0.006913572369372786
            }
          },
          "gradient": {
            "max_abs": 0.00832275935470761,
            "norm": 0.07574992093019876
          },
          "mass": 0.3,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.031555899571629256,
          "blocks": {
            "H96": {
              "max_abs": 0.005477163822116531,
              "norm": 0.025063521880242117
            },
            "Q60": {
              "max_abs": 0.003974868324210317,
              "norm": 0.016251831153855183
            },
            "T11": {
              "max_abs": 0.0018377362694372333,
              "norm": 0.0049992497037600865
            },
            "bias": {
              "max_abs": 0.0006985725894158274,
              "norm": 0.0007986349614551718
            }
          },
          "gradient": {
            "max_abs": 0.005477163822116531,
            "norm": 0.03029740022340196
          },
          "mass": 0.03333333333333333,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.019460631802072907,
          "blocks": {
            "H96": {
              "max_abs": 0.009534796967894825,
              "norm": 0.05819693748861042
            },
            "Q60": {
              "max_abs": 0.007382282133619356,
              "norm": 0.058051437916390204
            },
            "T11": {
              "max_abs": 0.005922762146033105,
              "norm": 0.019171346841556604
            },
            "bias": {
              "max_abs": 0.004773603643840811,
              "norm": 0.007717591766020874
            }
          },
          "gradient": {
            "max_abs": 0.009534796967894825,
            "norm": 0.08475821340495535
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/4a6e25cc8cff221ec80e/query-diagnostic.json",
    "sha256": "7fb35b0bffe844139deb69cc2fc30920e0962b98ff252146952f241bbe34187e"
  },
  "query_seconds": 0.6333584999665618,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 12
  },
  "role_id": "source/f0/trojan/G2/i1/vmess"
}
```

### source/f0/vmess/G0/i1/shadowsocks

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/644ceb901006041345c1/training-response-complete.json",
    "sha256": "c7efb04b85c29579667f53ef5982b517894e7e718f8b33a6e8f81aa62095a3d9"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/644ceb901006041345c1",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.4418058998417109,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 2.999561100034043
    },
    "role_id": "source/f0/vmess/G0/i1/shadowsocks",
    "role_seconds": 3.630411148071289,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 2.2551405187698492e-17,
      "HVP_relative_error": 1.157290179702262e-15,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.05450001480604099,
        "dimensions": 167,
        "gradient_replay_error": 3.469446951953614e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.061143258017571006,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 9.361985463682927e-06,
        "objective": 0.115643272823612,
        "objective_replay_error": 0.0,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.061143258017571006,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.008676656428209459,
          "N_gradient": {
            "max_abs": 0.0022652126778690235,
            "norm": 0.013264492344248428
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.115643272823612,
          "total_gradient": {
            "max_abs": 9.361985463682927e-06,
            "norm": 9.633106102348457e-05
          },
          "weighted_data_CE": 0.054500014806041
        },
        {
          "N_CE": 0.009864668291216103,
          "N_gradient": {
            "max_abs": 0.004290879270745824,
            "norm": 0.02595585708475237
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.11683128468661864,
          "total_gradient": {
            "max_abs": 0.003553483636862929,
            "norm": 0.020321306728161598
          },
          "weighted_data_CE": 0.05568802666904764
        },
        {
          "N_CE": 0.009422031389015487,
          "N_gradient": {
            "max_abs": 0.004467816766564783,
            "norm": 0.016059578376307396
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.11638864778441804,
          "total_gradient": {
            "max_abs": 0.0024227349897873486,
            "norm": 0.00951767191315206
          },
          "weighted_data_CE": 0.055245389766847036
        },
        {
          "N_CE": 0.01201427292264638,
          "N_gradient": {
            "max_abs": 0.010574288674304077,
            "norm": 0.034976214989543404
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.11839149105867143,
          "total_gradient": {
            "max_abs": 0.009387027025173987,
            "norm": 0.033671860863223595
          },
          "weighted_data_CE": 0.05755968670054837
        },
        {
          "N_CE": 0.00894214366228676,
          "N_gradient": {
            "max_abs": 0.002103007173766534,
            "norm": 0.013813202446703683
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.11531936179831181,
          "total_gradient": {
            "max_abs": 9.141583118437731e-06,
            "norm": 0.00010852127707501816
          },
          "weighted_data_CE": 0.05448755744018875
        },
        {
          "N_CE": 0.012011843812101153,
          "N_gradient": {
            "max_abs": 0.01127757594734776,
            "norm": 0.033716213520564565
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.1183890619481262,
          "total_gradient": {
            "max_abs": 0.010090314298217662,
            "norm": 0.03284851475925541
          },
          "weighted_data_CE": 0.057557257590003144
        },
        {
          "N_CE": 0.009402474459477868,
          "N_gradient": {
            "max_abs": 0.003571492244010332,
            "norm": 0.015773360221734367
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.1164680288435248,
          "total_gradient": {
            "max_abs": 0.002365197873125167,
            "norm": 0.008796117332474335
          },
          "weighted_data_CE": 0.055261359377619015
        },
        {
          "N_CE": 0.009907440953417446,
          "N_gradient": {
            "max_abs": 0.003971384888432301,
            "norm": 0.025327178442519967
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.11697299533746439,
          "total_gradient": {
            "max_abs": 0.003683099968406136,
            "norm": 0.02019829718004122
          },
          "weighted_data_CE": 0.055766325871558595
        },
        {
          "N_CE": 0.008480909936241215,
          "N_gradient": {
            "max_abs": 0.00272516019765458,
            "norm": 0.013274501494413657
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.11554646432028816,
          "total_gradient": {
            "max_abs": 9.979028389971764e-06,
            "norm": 0.00011391784968780263
          },
          "weighted_data_CE": 0.05433979485438237
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.009864668291216103,
          "N_old_loss": 0.008676656428209459,
          "alpha_equivalence_error": 5.204170427930421e-18,
          "d": {
            "max_abs": 0.0035577373611580714,
            "norm": 0.020312281827632225
          },
          "delta_N_loss": 0.0011880118630066445,
          "linear_absolute_residual": 1.3877787807814457e-17,
          "linear_residual": 3.900734202396865e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.08877326357899687,
            "norm": 0.4606044613701247
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.009422031389015487,
          "N_old_loss": 0.008676656428209459,
          "alpha_equivalence_error": 3.686287386450715e-18,
          "d": {
            "max_abs": 0.002420996613352513,
            "norm": 0.009523375289743424
          },
          "delta_N_loss": 0.0007453749608060285,
          "linear_absolute_residual": 9.452887691357992e-18,
          "linear_residual": 3.904543954841786e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.07615488980639,
            "norm": 0.3969502582300872
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.115643272823612,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.006247864591704731,
        "norm": 0.008876554291434559
      },
      "residual_correction_equation": 2.5005243995039785e-14,
      "seconds": 0.49898270005360246,
      "slot_gradients": [
        {
          "CE": 0.011601995002880075,
          "blocks": {
            "H96": {
              "max_abs": 0.001953895646452975,
              "norm": 0.009488391667988708
            },
            "Q60": {
              "max_abs": 0.002234051039840584,
              "norm": 0.009279662349982959
            },
            "T11": {
              "max_abs": 0.0009611652944464008,
              "norm": 0.0030937368417971504
            },
            "bias": {
              "max_abs": 0.0002355749175773673,
              "norm": 0.00039068824659145736
            }
          },
          "gradient": {
            "max_abs": 0.002234051039840584,
            "norm": 0.013633251803116031
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.017809596448607475,
          "blocks": {
            "H96": {
              "max_abs": 0.004425667788697064,
              "norm": 0.034663346313727465
            },
            "Q60": {
              "max_abs": 0.005705593724679058,
              "norm": 0.03317314726152878
            },
            "T11": {
              "max_abs": 0.004335865774078912,
              "norm": 0.016899474312316455
            },
            "bias": {
              "max_abs": 0.0023193171511227345,
              "norm": 0.0033904623421653784
            }
          },
          "gradient": {
            "max_abs": 0.005705593724679058,
            "norm": 0.05098129798099262
          },
          "mass": 0.29999999999999993,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.008676656428209459,
          "blocks": {
            "H96": {
              "max_abs": 0.0022652126778690235,
              "norm": 0.010821630885721915
            },
            "Q60": {
              "max_abs": 0.002017538843790646,
              "norm": 0.007295919472267876
            },
            "T11": {
              "max_abs": 0.0005557009446948438,
              "norm": 0.0023390633493698106
            },
            "bias": {
              "max_abs": 0.0002499741658949019,
              "norm": 0.00037068022017906223
            }
          },
          "gradient": {
            "max_abs": 0.0022652126778690235,
            "norm": 0.013264492344248428
          },
          "mass": 0.03333333333333333,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.016411766926343996,
          "blocks": {
            "H96": {
              "max_abs": 0.005925636223691807,
              "norm": 0.03880641434162175
            },
            "Q60": {
              "max_abs": 0.007659920373333724,
              "norm": 0.03913398051690467
            },
            "T11": {
              "max_abs": 0.005608665304883053,
              "norm": 0.018792346718797353
            },
            "bias": {
              "max_abs": 0.0023036964411270585,
              "norm": 0.003683942893226353
            }
          },
          "gradient": {
            "max_abs": 0.007659920373333724,
            "norm": 0.058344922277702514
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.011662982137968712,
          "blocks": {
            "H96": {
              "max_abs": 0.0018941726848832857,
              "norm": 0.00932717662986039
            },
            "Q60": {
              "max_abs": 0.002241499774279266,
              "norm": 0.009308942645669884
            },
            "T11": {
              "max_abs": 0.0009917642440420134,
              "norm": 0.0032468118681759843
            },
            "bias": {
              "max_abs": 0.00021732752992716637,
              "norm": 0.0003740686468106772
            }
          },
          "gradient": {
            "max_abs": 0.002241499774279266,
            "norm": 0.013576978740678666
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.01755019316924248,
          "blocks": {
            "H96": {
              "max_abs": 0.00427582553910066,
              "norm": 0.03342468334105821
            },
            "Q60": {
              "max_abs": 0.00558850973304074,
              "norm": 0.032408184968991234
            },
            "T11": {
              "max_abs": 0.004260467345019952,
              "norm": 0.016675176167839735
            },
            "bias": {
              "max_abs": 0.0022273923020370364,
              "norm": 0.0032817365359469283
            }
          },
          "gradient": {
            "max_abs": 0.00558850973304074,
            "norm": 0.049561388240789046
          },
          "mass": 0.29999999999999993,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.00894214366228676,
          "blocks": {
            "H96": {
              "max_abs": 0.0017180988071705098,
              "norm": 0.010707233154859884
            },
            "Q60": {
              "max_abs": 0.002103007173766534,
              "norm": 0.008311420019047904
            },
            "T11": {
              "max_abs": 0.0006484500702763419,
              "norm": 0.0026095397911193243
            },
            "bias": {
              "max_abs": 0.0003499685362060705,
              "norm": 0.0005199224428936649
            }
          },
          "gradient": {
            "max_abs": 0.002103007173766534,
            "norm": 0.013813202446703683
          },
          "mass": 0.03333333333333333,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.016332238470690798,
          "blocks": {
            "H96": {
              "max_abs": 0.006014196602544979,
              "norm": 0.03921599445578188
            },
            "Q60": {
              "max_abs": 0.007700938859388432,
              "norm": 0.039626425566453655
            },
            "T11": {
              "max_abs": 0.005686477226803751,
              "norm": 0.019043403876628232
            },
            "bias": {
              "max_abs": 0.002361501652713543,
              "norm": 0.0037419859020687003
            }
          },
          "gradient": {
            "max_abs": 0.007700938859388432,
            "norm": 0.059032207429752
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.011637617340479566,
          "blocks": {
            "H96": {
              "max_abs": 0.001992654406400003,
              "norm": 0.009435092307233618
            },
            "Q60": {
              "max_abs": 0.0022979614601350866,
              "norm": 0.009201737351521909
            },
            "T11": {
              "max_abs": 0.0009873569443643788,
              "norm": 0.0031708730505927785
            },
            "bias": {
              "max_abs": 0.0002428128636397753,
              "norm": 0.00040568536135218204
            }
          },
          "gradient": {
            "max_abs": 0.0022979614601350866,
            "norm": 0.013561414146312449
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.017717645932549722,
          "blocks": {
            "H96": {
              "max_abs": 0.004500863704717176,
              "norm": 0.03495558602550544
            },
            "Q60": {
              "max_abs": 0.005723508300414639,
              "norm": 0.033536584438621404
            },
            "T11": {
              "max_abs": 0.004399322141583402,
              "norm": 0.016994439521388828
            },
            "bias": {
              "max_abs": 0.0023562178727446494,
              "norm": 0.00343065870060116
            }
          },
          "gradient": {
            "max_abs": 0.005723508300414639,
            "norm": 0.05145071315308903
          },
          "mass": 0.29999999999999993,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.008480909936241215,
          "blocks": {
            "H96": {
              "max_abs": 0.00272516019765458,
              "norm": 0.010814207407001791
            },
            "Q60": {
              "max_abs": 0.0018115557471537844,
              "norm": 0.007336127127543803
            },
            "T11": {
              "max_abs": 0.0005504332716167631,
              "norm": 0.0023048444519538492
            },
            "bias": {
              "max_abs": 0.00024376784809022623,
              "norm": 0.0003663862775152561
            }
          },
          "gradient": {
            "max_abs": 0.00272516019765458,
            "norm": 0.013274501494413657
          },
          "mass": 0.03333333333333333,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.016503621645111866,
          "blocks": {
            "H96": {
              "max_abs": 0.005963422877153008,
              "norm": 0.03902500882451752
            },
            "Q60": {
              "max_abs": 0.0076504275834833055,
              "norm": 0.03938281583149093
            },
            "T11": {
              "max_abs": 0.005688853432139161,
              "norm": 0.019039512663236575
            },
            "bias": {
              "max_abs": 0.0023315393126003637,
              "norm": 0.0037305519989059596
            }
          },
          "gradient": {
            "max_abs": 0.0076504275834833055,
            "norm": 0.05873991451509689
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/644ceb901006041345c1/query-diagnostic.json",
    "sha256": "97ba9e530ba3edd06c43ec85418358907eb0708c966faab1bacd44b58373496b"
  },
  "query_seconds": 0.641826500184834,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 12
  },
  "role_id": "source/f0/vmess/G0/i1/shadowsocks"
}
```

### source/f0/vmess/G1/i1/shadowsocks

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/9ccf6e37755602984eeb/training-response-complete.json",
    "sha256": "bb98d4213ae8be9e4b5afe936494d89eedb54a4096fa20cc39d30fd63650f7ab"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/9ccf6e37755602984eeb",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.4345234001521021,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 2.8562358000781387
    },
    "role_id": "source/f0/vmess/G1/i1/shadowsocks",
    "role_seconds": 3.4023823738098145,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 1.734723475976807e-17,
      "HVP_relative_error": 9.252317617641463e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.05036339231227683,
        "dimensions": 167,
        "gradient_replay_error": 1.951563910473908e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.058410899613665856,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 8.992027160199502e-06,
        "objective": 0.10877429192594268,
        "objective_replay_error": 2.7755575615628914e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.058410899613665856,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.00909086501757057,
          "N_gradient": {
            "max_abs": 0.0028880287525130457,
            "norm": 0.01315666238055167
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.1087742919259427,
          "total_gradient": {
            "max_abs": 8.992027160199502e-06,
            "norm": 8.976556246227042e-05
          },
          "weighted_data_CE": 0.05036339231227685
        },
        {
          "N_CE": 0.008611763018854897,
          "N_gradient": {
            "max_abs": 0.005304399473674463,
            "norm": 0.018752193520803078
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.10829518992722703,
          "total_gradient": {
            "max_abs": 0.004713319984748634,
            "norm": 0.01770965731517506
          },
          "weighted_data_CE": 0.049884290313561175
        },
        {
          "N_CE": 0.00899384727030357,
          "N_gradient": {
            "max_abs": 0.002923726784631953,
            "norm": 0.014457135075506703
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.1086772741786757,
          "total_gradient": {
            "max_abs": 0.0024632529875816198,
            "norm": 0.011387002654446303
          },
          "weighted_data_CE": 0.05026637456500985
        },
        {
          "N_CE": 0.012490565428948285,
          "N_gradient": {
            "max_abs": 0.011178749057604485,
            "norm": 0.038728912127401906
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.11121804130275807,
          "total_gradient": {
            "max_abs": 0.009861240714810624,
            "norm": 0.03455086546823963
          },
          "weighted_data_CE": 0.0530466355462597
        },
        {
          "N_CE": 0.008195344028903383,
          "N_gradient": {
            "max_abs": 0.00213539538619688,
            "norm": 0.011687494611559414
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.10692281990271317,
          "total_gradient": {
            "max_abs": 9.77063005985185e-06,
            "norm": 9.542242467032073e-05
          },
          "weighted_data_CE": 0.0487514141462148
        },
        {
          "N_CE": 0.010296301503929602,
          "N_gradient": {
            "max_abs": 0.007991316154363637,
            "norm": 0.027736927872986556
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.1090237773777394,
          "total_gradient": {
            "max_abs": 0.007001427147663689,
            "norm": 0.024205444879305166
          },
          "weighted_data_CE": 0.050852371621241024
        },
        {
          "N_CE": 0.01166096741346285,
          "N_gradient": {
            "max_abs": 0.006143728014107001,
            "norm": 0.02465721334522696
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.11071957782747215,
          "total_gradient": {
            "max_abs": 0.003837488092996417,
            "norm": 0.018669031698620282
          },
          "weighted_data_CE": 0.05255201583278284
        },
        {
          "N_CE": 0.00919127536272326,
          "N_gradient": {
            "max_abs": 0.004025396130256612,
            "norm": 0.017669800751060998
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.10824988577673256,
          "total_gradient": {
            "max_abs": 0.004394877163056558,
            "norm": 0.014359859487255653
          },
          "weighted_data_CE": 0.050082323782043255
        },
        {
          "N_CE": 0.00827116549813712,
          "N_gradient": {
            "max_abs": 0.002418782136704388,
            "norm": 0.011687020986470146
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.10732977591214643,
          "total_gradient": {
            "max_abs": 9.909819518950724e-06,
            "norm": 9.133776102464582e-05
          },
          "weighted_data_CE": 0.04916221391745713
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.008611763018854897,
          "N_old_loss": 0.00909086501757057,
          "alpha_equivalence_error": 9.107298248878237e-18,
          "d": {
            "max_abs": 0.004717005684551707,
            "norm": 0.01774235637936126
          },
          "delta_N_loss": -0.00047910199871567354,
          "linear_absolute_residual": 1.3877787807814457e-17,
          "linear_residual": 2.942075701384992e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.050001621689668214,
            "norm": 0.4318996978802284
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.00899384727030357,
          "N_old_loss": 0.00909086501757057,
          "alpha_equivalence_error": 1.3986208025063007e-17,
          "d": {
            "max_abs": 0.0024666045514741635,
            "norm": 0.011387198350362612
          },
          "delta_N_loss": -9.70177472669996e-05,
          "linear_absolute_residual": 5.990217002982412e-18,
          "linear_residual": 2.428527507338931e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.07829515699543953,
            "norm": 0.46961528837110167
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.10877429192594268,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.007569157328408047,
        "norm": 0.010126899315681412
      },
      "residual_correction_equation": 3.43352509699651e-14,
      "seconds": 0.42049689986743033,
      "slot_gradients": [
        {
          "CE": 0.011476949364942854,
          "blocks": {
            "H96": {
              "max_abs": 0.0011888563000872422,
              "norm": 0.00855308919863445
            },
            "Q60": {
              "max_abs": 0.0013846446513539079,
              "norm": 0.007592399433054208
            },
            "T11": {
              "max_abs": 0.0009186612621743209,
              "norm": 0.003306560676810248
            },
            "bias": {
              "max_abs": 0.0002654599135867483,
              "norm": 0.0004008694152365431
            }
          },
          "gradient": {
            "max_abs": 0.0013846446513539079,
            "norm": 0.0119119227578229
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.021758045446030144,
          "blocks": {
            "H96": {
              "max_abs": 0.0035397951812968387,
              "norm": 0.030845308438663194
            },
            "Q60": {
              "max_abs": 0.0036719209237379247,
              "norm": 0.02961925284651138
            },
            "T11": {
              "max_abs": 0.003136878607205035,
              "norm": 0.012549836282160937
            },
            "bias": {
              "max_abs": 0.0017060469227361868,
              "norm": 0.0027848226556667992
            }
          },
          "gradient": {
            "max_abs": 0.0036719209237379247,
            "norm": 0.04465407954257257
          },
          "mass": 0.3,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.00909086501757057,
          "blocks": {
            "H96": {
              "max_abs": 0.0028880287525130457,
              "norm": 0.009825271264575292
            },
            "Q60": {
              "max_abs": 0.0021087913988325022,
              "norm": 0.00847963861104259
            },
            "T11": {
              "max_abs": 0.0007297602991435887,
              "norm": 0.0021506877642918885
            },
            "bias": {
              "max_abs": 0.00013268220343080574,
              "norm": 0.00017911097111959648
            }
          },
          "gradient": {
            "max_abs": 0.0028880287525130457,
            "norm": 0.01315666238055167
          },
          "mass": 0.03333333333333333,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.008037532483733286,
          "blocks": {
            "H96": {
              "max_abs": 0.003297150762585296,
              "norm": 0.029750773370460226
            },
            "Q60": {
              "max_abs": 0.003538794134196991,
              "norm": 0.02854403822323619
            },
            "T11": {
              "max_abs": 0.003492603744886953,
              "norm": 0.012532749230129226
            },
            "bias": {
              "max_abs": 0.0018426105709132526,
              "norm": 0.002842404472890939
            }
          },
          "gradient": {
            "max_abs": 0.003538794134196991,
            "norm": 0.04318587385572821
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.01134720636304445,
          "blocks": {
            "H96": {
              "max_abs": 0.0011885362203321128,
              "norm": 0.008506329603295079
            },
            "Q60": {
              "max_abs": 0.001445272413594316,
              "norm": 0.0076551716810494864
            },
            "T11": {
              "max_abs": 0.0008911196141420884,
              "norm": 0.003377122236005411
            },
            "bias": {
              "max_abs": 0.00025163785187429043,
              "norm": 0.000381380762694818
            }
          },
          "gradient": {
            "max_abs": 0.001445272413594316,
            "norm": 0.011937742779491946
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.021396337397630697,
          "blocks": {
            "H96": {
              "max_abs": 0.0033735739678557395,
              "norm": 0.030095257337933137
            },
            "Q60": {
              "max_abs": 0.0035790279286496782,
              "norm": 0.02914406778983344
            },
            "T11": {
              "max_abs": 0.003091077194221902,
              "norm": 0.012434137065789913
            },
            "bias": {
              "max_abs": 0.0016606611606618015,
              "norm": 0.00272461873720564
            }
          },
          "gradient": {
            "max_abs": 0.0035790279286496782,
            "norm": 0.04378507181002229
          },
          "mass": 0.3,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.008195344028903383,
          "blocks": {
            "H96": {
              "max_abs": 0.0015957562256307734,
              "norm": 0.008450590915645323
            },
            "Q60": {
              "max_abs": 0.00213539538619688,
              "norm": 0.007851599965133705
            },
            "T11": {
              "max_abs": 0.0005783023935489003,
              "norm": 0.0018736032224751476
            },
            "bias": {
              "max_abs": 0.00010109877716843224,
              "norm": 0.00016441540039248908
            }
          },
          "gradient": {
            "max_abs": 0.00213539538619688,
            "norm": 0.011687494611559414
          },
          "mass": 0.03333333333333333,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.007812526356636268,
          "blocks": {
            "H96": {
              "max_abs": 0.0031891942264067126,
              "norm": 0.028764518404711222
            },
            "Q60": {
              "max_abs": 0.003380037711199987,
              "norm": 0.02754614053841253
            },
            "T11": {
              "max_abs": 0.003397820446259968,
              "norm": 0.012089207264534968
            },
            "bias": {
              "max_abs": 0.0017602013316477417,
              "norm": 0.0027575726012477606
            }
          },
          "gradient": {
            "max_abs": 0.003397820446259968,
            "norm": 0.041712594219887385
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.011365522128440383,
          "blocks": {
            "H96": {
              "max_abs": 0.0012543069451889266,
              "norm": 0.008537720551352034
            },
            "Q60": {
              "max_abs": 0.0014436148111129404,
              "norm": 0.007755065503356059
            },
            "T11": {
              "max_abs": 0.0009029345723348876,
              "norm": 0.0032035424312529845
            },
            "bias": {
              "max_abs": 0.00024608400352568087,
              "norm": 0.00036600722828254153
            }
          },
          "gradient": {
            "max_abs": 0.0014436148111129404,
            "norm": 0.011976241421009991
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.021668784147297025,
          "blocks": {
            "H96": {
              "max_abs": 0.003418073750927057,
              "norm": 0.030540971869033522
            },
            "Q60": {
              "max_abs": 0.0036702544855783713,
              "norm": 0.0294782824831411
            },
            "T11": {
              "max_abs": 0.0032008973162198527,
              "norm": 0.01266441666042831
            },
            "bias": {
              "max_abs": 0.0016905430664622002,
              "norm": 0.0027668663665091665
            }
          },
          "gradient": {
            "max_abs": 0.0036702544855783713,
            "norm": 0.04438201324523274
          },
          "mass": 0.3,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.00827116549813712,
          "blocks": {
            "H96": {
              "max_abs": 0.002418782136704388,
              "norm": 0.0088842312213913
            },
            "Q60": {
              "max_abs": 0.0016182836859082394,
              "norm": 0.007420076289642854
            },
            "T11": {
              "max_abs": 0.0004256139363093018,
              "norm": 0.0016072217483949814
            },
            "bias": {
              "max_abs": 8.880464798624417e-05,
              "norm": 0.0001272841326161381
            }
          },
          "gradient": {
            "max_abs": 0.002418782136704388,
            "norm": 0.011687020986470146
          },
          "mass": 0.03333333333333333,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.007856742143582588,
          "blocks": {
            "H96": {
              "max_abs": 0.0032538141447347323,
              "norm": 0.029450376809787293
            },
            "Q60": {
              "max_abs": 0.003426337979029214,
              "norm": 0.028393842219890855
            },
            "T11": {
              "max_abs": 0.003583127722654567,
              "norm": 0.012719686379633586
            },
            "bias": {
              "max_abs": 0.0018020812814794039,
              "norm": 0.0028315531375473057
            }
          },
          "gradient": {
            "max_abs": 0.003583127722654567,
            "norm": 0.04293417153053618
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/9ccf6e37755602984eeb/query-diagnostic.json",
    "sha256": "b07139bc60cc9151549de8f960f1fe092c45a540d34a36aed51b737ee2c152ff"
  },
  "query_seconds": 0.7227431999053806,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 12
  },
  "role_id": "source/f0/vmess/G1/i1/shadowsocks"
}
```

### source/f0/vmess/G2/i1/shadowsocks

```json
{
  "barrier": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/3b08017bc56f9ce212ef/training-response-complete.json",
    "sha256": "0d8beb399b7dbd905cfd275818fa2aa7ecbe7cafc1d3ddc2a6ddf53a9c55ac1c"
  },
  "directory": "outputs/kernel-signal-interface-ksi1/run-01/roles/3b08017bc56f9ce212ef",
  "metadata": {
    "H_reads": 0,
    "load_seconds": 0.4542664000764489,
    "passed": true,
    "query_pre_reads": 0,
    "references": {
      "center_tasks": 1,
      "mixed_point_fits": 6,
      "negative_s_used": false,
      "new_business_candidates": 0,
      "numerical_validation_jobs": 7,
      "passed": true,
      "reference_tasks": 7,
      "seconds": 2.5497876000590622
    },
    "role_id": "source/f0/vmess/G2/i1/shadowsocks",
    "role_seconds": 3.1160848140716553,
    "source_query_reads": 0,
    "target_U_training_numeric_reads": 0,
    "training": {
      "HVP_abs_error": 1.5612511283791264e-17,
      "HVP_relative_error": 8.474203541531505e-16,
      "H_dimensions": 1007,
      "actual_H_reads": 0,
      "base_audit": {
        "bias_regularized": false,
        "data_CE": 0.04660162838782543,
        "dimensions": 167,
        "gradient_replay_error": 3.469446951953614e-18,
        "lambda_local": 0.0025,
        "lambda_x": 0.0025,
        "linear_L2": 0.05522273743564382,
        "local_L2": 0.0,
        "local_dimensions": 0,
        "max_gradient": 9.46440801441711e-06,
        "objective": 0.10182436582346925,
        "objective_replay_error": 1.3877787807814457e-17,
        "original_gradient_shape": [
          6,
          168
        ],
        "regularization": 0.05522273743564382,
        "row_count": 1488
      },
      "bias_regularized": false,
      "cholesky_info": 0,
      "cross_losses": [
        {
          "N_CE": 0.008491679364904282,
          "N_gradient": {
            "max_abs": 0.0029090310910324076,
            "norm": 0.01687002388651905
          },
          "material": "K00P",
          "model": "K00P",
          "objective": 0.10182436582346924,
          "total_gradient": {
            "max_abs": 9.46440801441711e-06,
            "norm": 7.954792688859554e-05
          },
          "weighted_data_CE": 0.04660162838782542
        },
        {
          "N_CE": 0.009275661091267096,
          "N_gradient": {
            "max_abs": 0.004208947996303865,
            "norm": 0.022302734368857165
          },
          "material": "K11P",
          "model": "K00P",
          "objective": 0.10260834754983206,
          "total_gradient": {
            "max_abs": 0.003443040554785024,
            "norm": 0.013801190823299924
          },
          "weighted_data_CE": 0.04738561011418824
        },
        {
          "N_CE": 0.009518069538539758,
          "N_gradient": {
            "max_abs": 0.0037750408385998327,
            "norm": 0.01780275311054291
          },
          "material": "K11Pperm",
          "model": "K00P",
          "objective": 0.10285075599710472,
          "total_gradient": {
            "max_abs": 0.0014769305872029653,
            "norm": 0.007224143763891455
          },
          "weighted_data_CE": 0.0476280185614609
        },
        {
          "N_CE": 0.011201012809448994,
          "N_gradient": {
            "max_abs": 0.013185985989114628,
            "norm": 0.035215282811651226
          },
          "material": "K00P",
          "model": "K11P",
          "objective": 0.10383350857078485,
          "total_gradient": {
            "max_abs": 0.011135945574797603,
            "norm": 0.030215042938280506
          },
          "weighted_data_CE": 0.048973672400695736
        },
        {
          "N_CE": 0.008850712909781407,
          "N_gradient": {
            "max_abs": 0.0023553606633581158,
            "norm": 0.01636570277945557
          },
          "material": "K11P",
          "model": "K11P",
          "objective": 0.10148320867111728,
          "total_gradient": {
            "max_abs": 8.76173109633082e-06,
            "norm": 7.851317132420699e-05
          },
          "weighted_data_CE": 0.04662337250102816
        },
        {
          "N_CE": 0.011022359488069122,
          "N_gradient": {
            "max_abs": 0.011847579675502675,
            "norm": 0.031271079855818645
          },
          "material": "K11Pperm",
          "model": "K11P",
          "objective": 0.10365485524940499,
          "total_gradient": {
            "max_abs": 0.009827219489746047,
            "norm": 0.02660162111457338
          },
          "weighted_data_CE": 0.04879501907931587
        },
        {
          "N_CE": 0.009499449740617026,
          "N_gradient": {
            "max_abs": 0.002996231818966793,
            "norm": 0.018872193408731235
          },
          "material": "K00P",
          "model": "K11Pperm",
          "objective": 0.10266899474382946,
          "total_gradient": {
            "max_abs": 0.001921674629359862,
            "norm": 0.007317803201485384
          },
          "weighted_data_CE": 0.04763597987601923
        },
        {
          "N_CE": 0.009358769832602643,
          "N_gradient": {
            "max_abs": 0.003567663810513228,
            "norm": 0.0222281352306321
          },
          "material": "K11P",
          "model": "K11Pperm",
          "objective": 0.10252831483581508,
          "total_gradient": {
            "max_abs": 0.0027289916884546592,
            "norm": 0.01258607185897261
          },
          "weighted_data_CE": 0.047495299968004855
        },
        {
          "N_CE": 0.008855015926579992,
          "N_gradient": {
            "max_abs": 0.0028704072121241856,
            "norm": 0.016676569013607305
          },
          "material": "K11Pperm",
          "model": "K11Pperm",
          "objective": 0.10202456092979242,
          "total_gradient": {
            "max_abs": 8.902627618976967e-06,
            "norm": 7.312450618383847e-05
          },
          "weighted_data_CE": 0.0469915460619822
        }
      ],
      "directions": {
        "K11P": {
          "N_new_loss": 0.009275661091267096,
          "N_old_loss": 0.008491679364904282,
          "alpha_equivalence_error": 5.204170427930421e-18,
          "d": {
            "max_abs": 0.0034377058534748664,
            "norm": 0.01379447789751032
          },
          "delta_N_loss": 0.0007839817263628132,
          "linear_absolute_residual": 7.37257477290143e-18,
          "linear_residual": 2.1446205949962707e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.054727261856880344,
            "norm": 0.41499452620412985
          }
        },
        "K11Pperm": {
          "N_new_loss": 0.009518069538539758,
          "N_old_loss": 0.008491679364904282,
          "alpha_equivalence_error": 5.9631119486702744e-18,
          "d": {
            "max_abs": 0.0014807466408901047,
            "norm": 0.007221509417170521
          },
          "delta_N_loss": 0.001026390173635476,
          "linear_absolute_residual": 7.765598060427426e-18,
          "linear_residual": 5.244379994513699e-15,
          "parent_audit": {
            "parents": 144,
            "qualified": true,
            "views": 8
          },
          "v": {
            "max_abs": 0.05835212423229615,
            "norm": 0.41778161543261166
          }
        }
      },
      "hessian_symmetry_error": 0.0,
      "jitter": 0.0,
      "linear_qualified": true,
      "new_business_model_fits": 0,
      "new_query_reads": 0,
      "objective": 0.10182436582346925,
      "original_L2": 0.0025,
      "passed": true,
      "query_pre_reads": 0,
      "residual_correction": {
        "max_abs": 0.005810390128184841,
        "norm": 0.008795734273652857
      },
      "residual_correction_equation": 1.9048805650868893e-14,
      "seconds": 0.420763700036332,
      "slot_gradients": [
        {
          "CE": 0.012626534506813024,
          "blocks": {
            "H96": {
              "max_abs": 0.0018343311049590894,
              "norm": 0.01032849217572109
            },
            "Q60": {
              "max_abs": 0.0016956805694339596,
              "norm": 0.008720542605927677
            },
            "T11": {
              "max_abs": 0.0012240227561231198,
              "norm": 0.0039244393561825314
            },
            "bias": {
              "max_abs": 0.0002651864993034889,
              "norm": 0.0004145717363723013
            }
          },
          "gradient": {
            "max_abs": 0.0018343311049590894,
            "norm": 0.014081857404145406
          },
          "mass": 0.33333333333333337,
          "model": "K00P",
          "slot": "X"
        },
        {
          "CE": 0.0162143574674357,
          "blocks": {
            "H96": {
              "max_abs": 0.004705797228351543,
              "norm": 0.03394349884016521
            },
            "Q60": {
              "max_abs": 0.0061497933932589555,
              "norm": 0.03288330003864986
            },
            "T11": {
              "max_abs": 0.004521013679824138,
              "norm": 0.019182318553364188
            },
            "bias": {
              "max_abs": 0.0020312511602006136,
              "norm": 0.003073044199323622
            }
          },
          "gradient": {
            "max_abs": 0.0061497933932589555,
            "norm": 0.05109674628269303
          },
          "mass": 0.3,
          "model": "K00P",
          "slot": "A"
        },
        {
          "CE": 0.008491679364904282,
          "blocks": {
            "H96": {
              "max_abs": 0.0029090310910324076,
              "norm": 0.012291306264791442
            },
            "Q60": {
              "max_abs": 0.002482304279051915,
              "norm": 0.010881672724143344
            },
            "T11": {
              "max_abs": 0.0010828231108366607,
              "norm": 0.0038358698608027706
            },
            "bias": {
              "max_abs": 0.0004462010070061662,
              "norm": 0.0006299185442909191
            }
          },
          "gradient": {
            "max_abs": 0.0029090310910324076,
            "norm": 0.01687002388651905
          },
          "mass": 0.03333333333333333,
          "model": "K00P",
          "slot": "N"
        },
        {
          "CE": 0.009269057048672414,
          "blocks": {
            "H96": {
              "max_abs": 0.006330033460725752,
              "norm": 0.03762914657022324
            },
            "Q60": {
              "max_abs": 0.0058944133661044725,
              "norm": 0.03712574067209771
            },
            "T11": {
              "max_abs": 0.005413619947469456,
              "norm": 0.021730523844016088
            },
            "bias": {
              "max_abs": 0.0026409458805698913,
              "norm": 0.003544665436461174
            }
          },
          "gradient": {
            "max_abs": 0.006330033460725752,
            "norm": 0.05726302132831438
          },
          "mass": 0.3333333333333333,
          "model": "K00P",
          "slot": "T"
        },
        {
          "CE": 0.012591095084671482,
          "blocks": {
            "H96": {
              "max_abs": 0.0016699096163275418,
              "norm": 0.009916734480516788
            },
            "Q60": {
              "max_abs": 0.0015715618741013002,
              "norm": 0.008376961893086746
            },
            "T11": {
              "max_abs": 0.001167265975365336,
              "norm": 0.003924788848565422
            },
            "bias": {
              "max_abs": 0.0002733241977910005,
              "norm": 0.00040587764653080883
            }
          },
          "gradient": {
            "max_abs": 0.0016699096163275418,
            "norm": 0.01356774916797458
          },
          "mass": 0.33333333333333337,
          "model": "K11P",
          "slot": "X"
        },
        {
          "CE": 0.016020136190132636,
          "blocks": {
            "H96": {
              "max_abs": 0.004668042678498564,
              "norm": 0.033402313350378195
            },
            "Q60": {
              "max_abs": 0.006108850416960263,
              "norm": 0.03270554524018865
            },
            "T11": {
              "max_abs": 0.004502428574996347,
              "norm": 0.019142614412647908
            },
            "bias": {
              "max_abs": 0.0020119978543252405,
              "norm": 0.003049594543255401
            }
          },
          "gradient": {
            "max_abs": 0.006108850416960263,
            "norm": 0.05060738029225034
          },
          "mass": 0.3,
          "model": "K11P",
          "slot": "A"
        },
        {
          "CE": 0.008850712909781407,
          "blocks": {
            "H96": {
              "max_abs": 0.002048817221504008,
              "norm": 0.011380718560880236
            },
            "Q60": {
              "max_abs": 0.0023553606633581158,
              "norm": 0.011027864562259158
            },
            "T11": {
              "max_abs": 0.0011870871067811723,
              "norm": 0.0040304887853183195
            },
            "bias": {
              "max_abs": 0.0005013514053142689,
              "norm": 0.000675896331849599
            }
          },
          "gradient": {
            "max_abs": 0.0023553606633581158,
            "norm": 0.01636570277945557
          },
          "mass": 0.03333333333333333,
          "model": "K11P",
          "slot": "N"
        },
        {
          "CE": 0.009161428316442632,
          "blocks": {
            "H96": {
              "max_abs": 0.006354339161858205,
              "norm": 0.037763820257132555
            },
            "Q60": {
              "max_abs": 0.005916962161071096,
              "norm": 0.03721822922152851
            },
            "T11": {
              "max_abs": 0.005488637718995745,
              "norm": 0.021823531920384356
            },
            "bias": {
              "max_abs": 0.0026554660245784543,
              "norm": 0.003560608299415877
            }
          },
          "gradient": {
            "max_abs": 0.006354339161858205,
            "norm": 0.05744777788340605
          },
          "mass": 0.3333333333333333,
          "model": "K11P",
          "slot": "T"
        },
        {
          "CE": 0.012766396030512862,
          "blocks": {
            "H96": {
              "max_abs": 0.0018147636982458058,
              "norm": 0.010312077605331031
            },
            "Q60": {
              "max_abs": 0.001667808498650506,
              "norm": 0.00880865619493206
            },
            "T11": {
              "max_abs": 0.0012218630702306122,
              "norm": 0.004090765303754557
            },
            "bias": {
              "max_abs": 0.00026089756069271085,
              "norm": 0.00040305849803808964
            }
          },
          "gradient": {
            "max_abs": 0.0018147636982458058,
            "norm": 0.014171386150342795
          },
          "mass": 0.33333333333333337,
          "model": "K11Pperm",
          "slot": "X"
        },
        {
          "CE": 0.01614543732913854,
          "blocks": {
            "H96": {
              "max_abs": 0.004717451394542396,
              "norm": 0.033754533630312854
            },
            "Q60": {
              "max_abs": 0.00618556066248633,
              "norm": 0.032794691291669335
            },
            "T11": {
              "max_abs": 0.004519932972392046,
              "norm": 0.019103632498837484
            },
            "bias": {
              "max_abs": 0.002040800713588263,
              "norm": 0.003060442813006304
            }
          },
          "gradient": {
            "max_abs": 0.00618556066248633,
            "norm": 0.050883940515433115
          },
          "mass": 0.3,
          "model": "K11Pperm",
          "slot": "A"
        },
        {
          "CE": 0.008855015926579992,
          "blocks": {
            "H96": {
              "max_abs": 0.0028704072121241856,
              "norm": 0.011734842677014606
            },
            "Q60": {
              "max_abs": 0.0026473373631492824,
              "norm": 0.011164326971729489
            },
            "T11": {
              "max_abs": 0.001106432990423852,
              "norm": 0.003924978634495466
            },
            "bias": {
              "max_abs": 0.0004380035687942909,
              "norm": 0.0005947834886676266
            }
          },
          "gradient": {
            "max_abs": 0.0028704072121241856,
            "norm": 0.016676569013607305
          },
          "mass": 0.03333333333333333,
          "model": "K11Pperm",
          "slot": "N"
        },
        {
          "CE": 0.009224696775750808,
          "blocks": {
            "H96": {
              "max_abs": 0.006298483274027885,
              "norm": 0.03732116993373611
            },
            "Q60": {
              "max_abs": 0.0058619159025122,
              "norm": 0.03684115777514996
            },
            "T11": {
              "max_abs": 0.005277118329596732,
              "norm": 0.02137905721211445
            },
            "bias": {
              "max_abs": 0.002635252546202075,
              "norm": 0.00351957795827589
            }
          },
          "gradient": {
            "max_abs": 0.006298483274027885,
            "norm": 0.056741449996625434
          },
          "mass": 0.3333333333333333,
          "model": "K11Pperm",
          "slot": "T"
        }
      ]
    }
  },
  "query_diagnostic": {
    "path": "outputs/kernel-signal-interface-ksi1/run-01/roles/3b08017bc56f9ce212ef/query-diagnostic.json",
    "sha256": "678102bd9f39d74443c30d84974b6111bb0330bf5c6f01345200126412ed2ff0"
  },
  "query_seconds": 0.6436745000537485,
  "query_summary": {
    "derivative_qualified": false,
    "finite_checks": 12,
    "weak_checks": 12
  },
  "role_id": "source/f0/vmess/G2/i1/shadowsocks"
}
```

### 已封存query响应与局部数值资格

|角色|数值模块资格标志|FD记录|FD通过|弱/无法判定|原/精炼中心稳定|
|---|---|---|---|---|---|
|source/f0/shadowsocks/G0/i1/vless|False|12|0|9|10|
|source/f0/shadowsocks/G1/i1/vless|False|12|0|10|8|
|source/f0/shadowsocks/G2/i1/vless|False|12|0|0|12|
|source/f0/vless/G0/i1/trojan|False|12|0|11|12|
|source/f0/vless/G1/i1/trojan|False|12|0|12|2|
|source/f0/vless/G2/i1/trojan|False|12|0|12|4|
|source/f0/trojan/G0/i1/vmess|False|12|0|9|12|
|source/f0/trojan/G1/i1/vmess|False|12|0|12|8|
|source/f0/trojan/G2/i1/vmess|False|12|0|12|12|
|source/f0/vmess/G0/i1/shadowsocks|False|12|0|12|10|
|source/f0/vmess/G1/i1/shadowsocks|False|12|0|12|2|
|source/f0/vmess/G2/i1/shadowsocks|False|12|0|12|8|

表中数值模块标志原样引用；有限差分通过、弱信号、原/精炼中心一致性分列，不能把执行通过等同于可靠业务归因。完整逐步长记录见每角色query-diagnostic.json。

|角色|替换方向|子集|局部CE方向|完整端点ΔCE|基线残余梯度CE方向|全替换logit相对误差|全替换余弦|
|---|---|---|---|---|---|---|---|
|source/f0/shadowsocks/G0/i1/vless|K11P|all|-0.028488|-0.034405|0.000089|2.358772|0.245403|
|source/f0/shadowsocks/G0/i1/vless|K11P|U|0.021419|-0.056623|0.000278|2.358772|0.245403|
|source/f0/shadowsocks/G0/i1/vless|K11P|C|-0.053441|-0.023296|-0.000006|2.358772|0.245403|
|source/f0/shadowsocks/G0/i1/vless|K11Pperm|all|0.010801|0.019458|0.000089|0.634134|0.905368|
|source/f0/shadowsocks/G0/i1/vless|K11Pperm|U|0.095554|0.075437|0.000278|0.634134|0.905368|
|source/f0/shadowsocks/G0/i1/vless|K11Pperm|C|-0.031575|-0.008532|-0.000006|0.634134|0.905368|
|source/f0/shadowsocks/G1/i1/vless|K11P|all|-0.052430|-0.017675|-0.000101|1.255834|0.320935|
|source/f0/shadowsocks/G1/i1/vless|K11P|U|-0.021156|0.006498|0.000020|1.255834|0.320935|
|source/f0/shadowsocks/G1/i1/vless|K11P|C|-0.068066|-0.029762|-0.000162|1.255834|0.320935|
|source/f0/shadowsocks/G1/i1/vless|K11Pperm|all|-0.019473|0.010359|-0.000101|0.742462|0.822014|
|source/f0/shadowsocks/G1/i1/vless|K11Pperm|U|-0.023310|0.005422|0.000020|0.742462|0.822014|
|source/f0/shadowsocks/G1/i1/vless|K11Pperm|C|-0.017554|0.012828|-0.000162|0.742462|0.822014|
|source/f0/shadowsocks/G2/i1/vless|K11P|all|-0.046194|0.003776|0.000011|1.518691|0.399014|
|source/f0/shadowsocks/G2/i1/vless|K11P|U|0.094670|0.091997|0.000074|1.518691|0.399014|
|source/f0/shadowsocks/G2/i1/vless|K11P|C|-0.116626|-0.040335|-0.000020|1.518691|0.399014|
|source/f0/shadowsocks/G2/i1/vless|K11Pperm|all|-0.071944|-0.037111|0.000011|0.745163|0.914804|
|source/f0/shadowsocks/G2/i1/vless|K11Pperm|U|-0.161585|-0.082838|0.000074|0.745163|0.914804|
|source/f0/shadowsocks/G2/i1/vless|K11Pperm|C|-0.027124|-0.014247|-0.000020|0.745163|0.914804|
|source/f0/vless/G0/i1/trojan|K11P|all|0.039120|0.012578|0.000032|1.630202|0.538402|
|source/f0/vless/G0/i1/trojan|K11P|U|0.110634|0.037573|0.000093|1.630202|0.538402|
|source/f0/vless/G0/i1/trojan|K11P|C|0.003363|0.000081|0.000001|1.630202|0.538402|
|source/f0/vless/G0/i1/trojan|K11Pperm|all|0.003783|-0.001881|0.000032|0.361763|0.953018|
|source/f0/vless/G0/i1/trojan|K11Pperm|U|0.031597|0.011920|0.000093|0.361763|0.953018|
|source/f0/vless/G0/i1/trojan|K11Pperm|C|-0.010123|-0.008782|0.000001|0.361763|0.953018|
|source/f0/vless/G1/i1/trojan|K11P|all|-0.010970|-0.016416|-0.000156|0.734205|0.752291|
|source/f0/vless/G1/i1/trojan|K11P|U|-0.009180|-0.021211|-0.000106|0.734205|0.752291|
|source/f0/vless/G1/i1/trojan|K11P|C|-0.011864|-0.014019|-0.000181|0.734205|0.752291|
|source/f0/vless/G1/i1/trojan|K11Pperm|all|-0.013129|-0.009099|-0.000156|0.420177|0.918844|
|source/f0/vless/G1/i1/trojan|K11Pperm|U|0.000788|-0.000674|-0.000106|0.420177|0.918844|
|source/f0/vless/G1/i1/trojan|K11Pperm|C|-0.020088|-0.013311|-0.000181|0.420177|0.918844|
|source/f0/vless/G2/i1/trojan|K11P|all|0.003778|-0.007207|-0.000139|1.043856|0.666991|
|source/f0/vless/G2/i1/trojan|K11P|U|-0.005380|-0.020661|-0.000186|1.043856|0.666991|
|source/f0/vless/G2/i1/trojan|K11P|C|0.008358|-0.000480|-0.000115|1.043856|0.666991|
|source/f0/vless/G2/i1/trojan|K11Pperm|all|-0.003274|-0.001640|-0.000139|0.322289|0.958731|
|source/f0/vless/G2/i1/trojan|K11Pperm|U|-0.015658|-0.008393|-0.000186|0.322289|0.958731|
|source/f0/vless/G2/i1/trojan|K11Pperm|C|0.002918|0.001737|-0.000115|0.322289|0.958731|
|source/f0/trojan/G0/i1/vmess|K11P|all|-0.079510|-0.079374|-0.000042|1.052789|0.469509|
|source/f0/trojan/G0/i1/vmess|K11P|U|-0.026851|-0.032664|0.000007|1.052789|0.469509|
|source/f0/trojan/G0/i1/vmess|K11P|C|-0.105839|-0.102728|-0.000066|1.052789|0.469509|
|source/f0/trojan/G0/i1/vmess|K11Pperm|all|-0.038874|-0.043733|-0.000042|0.375921|0.941443|
|source/f0/trojan/G0/i1/vmess|K11Pperm|U|-0.006901|-0.005503|0.000007|0.375921|0.941443|
|source/f0/trojan/G0/i1/vmess|K11Pperm|C|-0.054861|-0.062849|-0.000066|0.375921|0.941443|
|source/f0/trojan/G1/i1/vmess|K11P|all|-0.116430|-0.080853|-0.000531|0.943988|0.722187|
|source/f0/trojan/G1/i1/vmess|K11P|U|-0.344791|-0.228866|-0.001649|0.943988|0.722187|
|source/f0/trojan/G1/i1/vmess|K11P|C|-0.002249|-0.006847|0.000028|0.943988|0.722187|
|source/f0/trojan/G1/i1/vmess|K11Pperm|all|0.004960|0.035704|-0.000531|0.399922|0.963542|
|source/f0/trojan/G1/i1/vmess|K11Pperm|U|-0.001465|0.093401|-0.001649|0.399922|0.963542|
|source/f0/trojan/G1/i1/vmess|K11Pperm|C|0.008173|0.006855|0.000028|0.399922|0.963542|
|source/f0/trojan/G2/i1/vmess|K11P|all|-0.073688|-0.067187|0.000136|0.655082|0.794023|
|source/f0/trojan/G2/i1/vmess|K11P|U|-0.179646|-0.173865|0.000324|0.655082|0.794023|
|source/f0/trojan/G2/i1/vmess|K11P|C|-0.020709|-0.013849|0.000041|0.655082|0.794023|
|source/f0/trojan/G2/i1/vmess|K11Pperm|all|-0.068115|-0.068258|0.000136|1.035950|0.800349|
|source/f0/trojan/G2/i1/vmess|K11Pperm|U|-0.214180|-0.229538|0.000324|1.035950|0.800349|
|source/f0/trojan/G2/i1/vmess|K11Pperm|C|0.004918|0.012382|0.000041|1.035950|0.800349|
|source/f0/vmess/G0/i1/shadowsocks|K11P|all|-0.026640|-0.016269|0.000130|0.524680|0.894477|
|source/f0/vmess/G0/i1/shadowsocks|K11P|U|-0.084400|-0.051063|0.000703|0.524680|0.894477|
|source/f0/vmess/G0/i1/shadowsocks|K11P|C|0.002240|0.001128|-0.000156|0.524680|0.894477|
|source/f0/vmess/G0/i1/shadowsocks|K11Pperm|all|-0.016489|-0.011526|0.000130|0.243807|0.970727|
|source/f0/vmess/G0/i1/shadowsocks|K11Pperm|U|-0.053124|-0.042399|0.000703|0.243807|0.970727|
|source/f0/vmess/G0/i1/shadowsocks|K11Pperm|C|0.001829|0.003910|-0.000156|0.243807|0.970727|
|source/f0/vmess/G1/i1/shadowsocks|K11P|all|0.001817|0.009287|0.000296|0.432177|0.903942|
|source/f0/vmess/G1/i1/shadowsocks|K11P|U|0.029009|0.031845|0.000105|0.432177|0.903942|
|source/f0/vmess/G1/i1/shadowsocks|K11P|C|-0.011779|-0.001992|0.000392|0.432177|0.903942|
|source/f0/vmess/G1/i1/shadowsocks|K11Pperm|all|-0.031795|-0.012980|0.000296|0.373897|0.927471|
|source/f0/vmess/G1/i1/shadowsocks|K11Pperm|U|-0.039329|-0.007985|0.000105|0.373897|0.927471|
|source/f0/vmess/G1/i1/shadowsocks|K11Pperm|C|-0.028027|-0.015478|0.000392|0.373897|0.927471|
|source/f0/vmess/G2/i1/shadowsocks|K11P|all|0.004522|0.008746|0.000023|0.315166|0.950344|
|source/f0/vmess/G2/i1/shadowsocks|K11P|U|-0.016141|-0.003540|-0.000173|0.315166|0.950344|
|source/f0/vmess/G2/i1/shadowsocks|K11P|C|0.014853|0.014889|0.000121|0.315166|0.950344|
|source/f0/vmess/G2/i1/shadowsocks|K11Pperm|all|-0.037408|-0.023798|0.000023|0.254458|0.974847|
|source/f0/vmess/G2/i1/shadowsocks|K11Pperm|U|-0.098057|-0.064902|-0.000173|0.254458|0.974847|
|source/f0/vmess/G2/i1/shadowsocks|K11Pperm|C|-0.007084|-0.003247|0.000121|0.254458|0.974847|

局部CE方向为qᵀv。完整端点ΔCE来自旧已封存参数；从s=0外推到s=1的误差不用于否决局部导数本身，也不能把该导数当F1导数。

## 5. 有限数值验证及解释门

固定12角色×两方向×s∈{.01,.02,.04}，最多72个混合点及12个共享中心精度核验任务，总计最多84。中间风险为2640行、正权重凸混合；不采用负s。原模型和旧结果不覆盖。
右侧二阶差分使用h=.01/.02，参考风险和导数必须在同一精度中心计算。原分类1e−5驻点合格并不自动授予本次影响量精度资格；记录原残差Newton响应、方程残差、HVP、有限校正稳定性及弱信号。资格不通过时只关闭局部归因，不撤销冻结预测和材料诊断。

## 6. 权限、CUDA与实际计时

```json
{
  "H_reads": 0,
  "existing_prediction_reads": 1,
  "material_tensor_reads": 24,
  "model_tensor_reads": 72,
  "new_generation": 0,
  "query_pre_reads": 0,
  "source_query_post_reads": 12,
  "target_U_training_numeric_reads": 0,
  "training_role_reads": 24
}
```

CUDA采样：

```json
{
  "all": {
    "memory_peak_MiB": 2673.0,
    "power_mean_W": 26.9296,
    "samples": 50,
    "utilization_max": 85.0,
    "utilization_mean": 31.84
  },
  "device_level_not_process_exclusive": true,
  "errors": 0,
  "fit": {
    "memory_peak_MiB": 2673.0,
    "power_mean_W": 31.327083333333334,
    "samples": 24,
    "utilization_max": 85.0,
    "utilization_mean": 40.833333333333336
  },
  "sample_interval_seconds": 1.0
}
```

分项计时：

```json
[
  {
    "phase": "P0-authenticated-assets",
    "seconds": 17.1902922000736
  },
  {
    "phase": "engineering-synthetic",
    "seconds": 0.8136783000081778
  },
  {
    "phase": "P1-frozen-prediction-decomposition",
    "seconds": 0.3504804000258446
  },
  {
    "phase": "P2-P3-fixed12-training-side",
    "seconds": 26.941403300035745
  },
  {
    "phase": "P4-frozen-query-diagnostic",
    "seconds": 9.029903300106525
  }
]
```

完整轮费用建议（仅按已记录的分项时间，不把72个先导参考拟合外推给108个剩余角色）：

```json
{
  "full_budget_not_authorized": true,
  "new_finite_reference_tasks_in_remaining108": 0,
  "per_role_means": {
    "query_seconds_including_pilot_FD": 0.671267149989338,
    "single_pack_load_seconds": null,
    "training_seconds": 0.43651218332039815
  },
  "policy": "one training response plus two load passes plus query; current FD query cost conservatively retained",
  "reference_fit_time_not_extrapolated_to_remaining108": true,
  "remaining_roles": 108,
  "status": "incomplete per-phase timing; do not replace missing values with zero",
  "timed_loads": 0,
  "timed_queries": 12,
  "timed_training_roles": 12
}
```

上述外推仅在权限、来源及数值路径具备相应资格时用于预算建议；缺失计时不当作零成本，尚未授权完整轮。

## 7. 结论边界与下一节点

本先导用于核验真实M8重放、梯度/曲率计算和预算，不要求某项F1先赢，也不以找到“衔接是主要原因”为成功条件。诊断产生的父访问贡献和query标签不回写训练质量。
完整120任务预算应根据分项实测及已接受端点复用量制定，不能把最多84个数值任务称为整轮成本。实际H及A1衔接干预未授权运行，后续须在完整诊断后另登记。
