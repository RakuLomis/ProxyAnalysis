# MFP1：P0—P2工程、CUDA与预算先导报告

本轮只执行固定局部读出的工程先导，未执行完整120任务、source-query评价或实际H。原CC1、MUR和全部旧结果保持。

## 1. 方法与固定范围

共享167维主路＋最多36维固定门控×T11局部设计，真实X/T参考中心化及有限秩白化。四风险S/P0/PW/GW；原父政策固定；三个门控seed、三个新块正则；tau=0。

目标为加权六类CE＋0.0025||W||²＋eta||V||²，bias不惩罚。原梯度≤1e−5、目标／梯度独立重放误差<1e−10；1024次LBFGS＋最多32次Newton，max_iter4000/max_eval20000。

## 2. 当前完成状态

```json
{
  "H_reads": 0,
  "activity_seconds": 1061.380875825882,
  "completed_scopes": 0,
  "error": {
    "activity_seconds": 1061.3778758049011,
    "completed_scopes": 0,
    "completed_unique_endpoints": 0,
    "error_type": "RuntimeError",
    "message": "MFP1 local basis: reference centering/whitening and independent NumPy audit",
    "numeric_failure": null,
    "traceback": "Traceback (most recent call last):\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\material-local-readout-mfp1\\run-02\\source-snapshots\\adbb657eb0a3b3af655c7d93eedaa2922f2943507a66d04a9baf46c15b5d890a\\run.py\", line 191, in execute\n    qa=local_basis.audit(real['x'],real['mass'],basis)\n       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"D:\\Tools\\Anaconda\\envs\\Pytorch312\\Lib\\site-packages\\torch\\utils\\_contextlib.py\", line 116, in decorate_context\n    return func(*args, **kwargs)\n           ^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\material-local-readout-mfp1\\run-02\\source-snapshots\\adbb657eb0a3b3af655c7d93eedaa2922f2943507a66d04a9baf46c15b5d890a\\local_basis.py\", line 275, in audit\n    require(mean_error < 1e-9 and covariance_error < 1e-8 and replay_error < 1e-8,\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\material-local-readout-mfp1\\run-02\\source-snapshots\\adbb657eb0a3b3af655c7d93eedaa2922f2943507a66d04a9baf46c15b5d890a\\local_basis.py\", line 26, in require\n    raise RuntimeError('MFP1 local basis: ' + str(message))\nRuntimeError: MFP1 local basis: reference centering/whitening and independent NumPy audit\n"
  },
  "full_started": false,
  "hard_seconds": 3600,
  "new_fits": 0,
  "passed": false,
  "query_pre_reads": 0,
  "real_replay_fits": 0,
  "source_query_reads": 0,
  "status": "stopped_pilot_incomplete",
  "target_U_training_numeric_reads": 0,
  "unique_endpoints": 0
}
```

## 3. 来源、权限与数值资格

```json
{}
```

## 4. 实际计时

| source作用域 | 准备秒 | 特征秒 | 拟合窗口秒 | 新拟合 |
|---|---:|---:|---:|---:|

累计包含实现、合成检查、资产准备、训练、封存及收尾。预算起点前的人工检查计入300秒保守额度；该额度不冒充精确计时，也不补写为逐open审计。

## 5. CUDA与数值环境

```json
{
  "GPU": {
    "all": {
      "memory_peak_MiB": 1888.0,
      "power_mean_W": 15.716000000000001,
      "samples": 15,
      "utilization_max": 49.0,
      "utilization_mean": 30.933333333333334
    },
    "device_level_not_process_exclusive": true,
    "errors": 0,
    "fit": {
      "memory_peak_MiB": null,
      "power_mean_W": null,
      "samples": 0,
      "utilization_max": null,
      "utilization_mean": null
    },
    "sample_interval_seconds": 1.0,
    "torch_peak_allocated_MiB": 319.650390625,
    "torch_peak_reserved_MiB": 414.0
  },
  "environment": {
    "CUDA": "12.4",
    "GPU": "NVIDIA GeForce RTX 4060 Ti",
    "TF32": false,
    "dependencies_changed": false,
    "dtype": "cuda.float64",
    "executable": "D:\\Tools\\Anaconda\\envs\\Pytorch312\\python.exe",
    "import_order": [
      "pandas",
      "pyarrow",
      "torch"
    ],
    "numpy": "2.0.1",
    "pandas": "2.2.3",
    "pyarrow": "24.0.0",
    "python": "3.12.8 | packaged by Anaconda, Inc. | (main, Dec 11 2024, 16:48:34) [MSC v.1929 64 bit (AMD64)]",
    "source_sha256": "adbb657eb0a3b3af655c7d93eedaa2922f2943507a66d04a9baf46c15b5d890a",
    "torch": "2.5.1"
  }
}
```

GPU样本是设备整体利用率，不是本进程的独占利用率；拟合窗口与全程分别统计。较小凸头有线搜索、驻点检查与CPU调度，不能把低占用率解释为未使用CUDA。

## 6. 合成验收

```json
{
  "basis_CPU": {
    "CUBLAS_WORKSPACE_CONFIG": ":4096:8",
    "K1": {
      "alias_LR": true,
      "centered_mean_error": 0.0,
      "contrast_error": 0.0,
      "contrast_projector_error": 0.0,
      "gate_mass_error": 0.0,
      "independent_numpy_max_error": 0.0,
      "k": 1,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 0,
        "k": 1,
        "unique_inputs": 1
      },
      "passed": true,
      "rank": 0,
      "rank_threshold": 1e-10,
      "raw_dimensions": 0,
      "seed": 2026110101,
      "whitened_covariance_error": 0.0
    },
    "actual_view_sentinel": true,
    "deterministic_CDF_endpoint_checks": [
      {
        "actual": 1,
        "draw": 0.0,
        "expected": 1
      },
      {
        "actual": 1,
        "draw": 0.12499999999999999,
        "expected": 1
      },
      {
        "actual": 2,
        "draw": 0.125,
        "expected": 2
      },
      {
        "actual": 2,
        "draw": 0.12500000000000003,
        "expected": 2
      },
      {
        "actual": 4,
        "draw": 0.25,
        "expected": 4
      },
      {
        "actual": 5,
        "draw": 0.5,
        "expected": 5
      },
      {
        "actual": 5,
        "draw": 0.9999999999999999,
        "expected": 5
      }
    ],
    "deterministic_CDF_numpy_relative_error": 4.466551377276784e-16,
    "deterministic_replay": true,
    "device": "cpu",
    "expert_expansion_error": 0.0,
    "finite_rank": {
      "alias_LR": false,
      "centered_mean_error": 1.4744703682565685e-15,
      "contrast_error": 2.220446049250313e-16,
      "contrast_projector_error": 1.6653345369377348e-16,
      "gate_mass_error": 2.220446049250313e-16,
      "independent_numpy_max_error": 0.0,
      "k": 3,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 1,
        "k": 3,
        "movement": 0.0,
        "movement_tolerance": 1.6349843967452656e-10,
        "unique_inputs": 3
      },
      "passed": true,
      "rank": 2,
      "rank_threshold": 1e-10,
      "raw_dimensions": 24,
      "seed": 2026110101,
      "whitened_covariance_error": 9.992007221626409e-16
    },
    "invalid_rejected": true,
    "partial_constant": {
      "alias_LR": false,
      "centered_mean_error": 9.562302183395034e-15,
      "contrast_error": 2.220446049250313e-16,
      "contrast_projector_error": 2.220446049250313e-16,
      "gate_mass_error": 2.220446049250313e-16,
      "independent_numpy_max_error": 7.704947790898586e-14,
      "k": 4,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 5,
        "k": 4,
        "movement": 0.0,
        "movement_tolerance": 1.077104056316096e-10,
        "unique_inputs": 192
      },
      "passed": true,
      "rank": 33,
      "rank_threshold": 1e-10,
      "raw_dimensions": 36,
      "seed": 2026110101,
      "whitened_covariance_error": 2.3447910280083306e-13
    },
    "passed": true,
    "schema": {
      "hardcode_only": false,
      "passed": true,
      "q_indices": [
        106,
        98,
        99,
        27
      ],
      "q_names": [
        "log1p_F",
        "log1p_sum_U_up",
        "log1p_sum_U_down",
        "U_down_zero_bin"
      ],
      "source": "caller-authenticated producer schema",
      "t11_slice": [
        96,
        107
      ],
      "version": "MFP1-post-q4-v1"
    },
    "seconds": 0.09028240013867617,
    "seeds": [
      {
        "alias_LR": false,
        "centered_mean_error": 4.001550526940575e-16,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 1.3322676295501878e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 7,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.1102853448074151e-10,
          "unique_inputs": 192
        },
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110101,
        "whitened_covariance_error": 6.439293542825908e-14
      },
      {
        "alias_LR": false,
        "centered_mean_error": 6.318947782023115e-16,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 1.3489209749195652e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 8,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.202126410079215e-10,
          "unique_inputs": 192
        },
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110102,
        "whitened_covariance_error": 6.350475700855895e-14
      },
      {
        "alias_LR": false,
        "centered_mean_error": 8.226225674643758e-16,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 1.2434497875801753e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 6,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.3586868108210951e-10,
          "unique_inputs": 192
        },
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110103,
        "whitened_covariance_error": 1.176836406102666e-14
      }
    ],
    "strict_deterministic": true,
    "synthetic_only": true,
    "warn_only": false
  },
  "basis_CUDA": {
    "CUBLAS_WORKSPACE_CONFIG": ":4096:8",
    "K1": {
      "alias_LR": true,
      "centered_mean_error": 0.0,
      "contrast_error": 0.0,
      "contrast_projector_error": 0.0,
      "gate_mass_error": 0.0,
      "independent_numpy_max_error": 0.0,
      "k": 1,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 0,
        "k": 1,
        "unique_inputs": 1
      },
      "passed": true,
      "rank": 0,
      "rank_threshold": 1e-10,
      "raw_dimensions": 0,
      "seed": 2026110101,
      "whitened_covariance_error": 0.0
    },
    "actual_view_sentinel": true,
    "deterministic_CDF_endpoint_checks": [
      {
        "actual": 1,
        "draw": 0.0,
        "expected": 1
      },
      {
        "actual": 1,
        "draw": 0.12499999999999999,
        "expected": 1
      },
      {
        "actual": 2,
        "draw": 0.125,
        "expected": 2
      },
      {
        "actual": 2,
        "draw": 0.12500000000000003,
        "expected": 2
      },
      {
        "actual": 4,
        "draw": 0.25,
        "expected": 4
      },
      {
        "actual": 5,
        "draw": 0.5,
        "expected": 5
      },
      {
        "actual": 5,
        "draw": 0.9999999999999999,
        "expected": 5
      }
    ],
    "deterministic_CDF_numpy_relative_error": 4.466551377276784e-16,
    "deterministic_replay": true,
    "device": "cuda",
    "expert_expansion_error": 0.0,
    "finite_rank": {
      "alias_LR": false,
      "centered_mean_error": 4.163336342344337e-17,
      "contrast_error": 2.220446049250313e-16,
      "contrast_projector_error": 1.1102230246251565e-16,
      "gate_mass_error": 1.1102230246251565e-16,
      "independent_numpy_max_error": 4.440892098500626e-16,
      "k": 3,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 1,
        "k": 3,
        "movement": 1.3877787807814457e-17,
        "movement_tolerance": 1.6349843967452656e-10,
        "unique_inputs": 3
      },
      "passed": true,
      "rank": 2,
      "rank_threshold": 1e-10,
      "raw_dimensions": 24,
      "seed": 2026110101,
      "whitened_covariance_error": 1.7763568394002505e-15
    },
    "invalid_rejected": true,
    "partial_constant": {
      "alias_LR": false,
      "centered_mean_error": 3.83026943495679e-15,
      "contrast_error": 2.220446049250313e-16,
      "contrast_projector_error": 2.220446049250313e-16,
      "gate_mass_error": 2.220446049250313e-16,
      "independent_numpy_max_error": 1.0969003483296547e-13,
      "k": 4,
      "kmeans": {
        "converged": true,
        "empty_reseeds": 0,
        "iterations": 5,
        "k": 4,
        "movement": 0.0,
        "movement_tolerance": 1.077104056316096e-10,
        "unique_inputs": 192
      },
      "passed": true,
      "rank": 33,
      "rank_threshold": 1e-10,
      "raw_dimensions": 36,
      "seed": 2026110101,
      "whitened_covariance_error": 1.9966250874858815e-12
    },
    "passed": true,
    "schema": {
      "hardcode_only": false,
      "passed": true,
      "q_indices": [
        106,
        98,
        99,
        27
      ],
      "q_names": [
        "log1p_F",
        "log1p_sum_U_up",
        "log1p_sum_U_down",
        "U_down_zero_bin"
      ],
      "source": "caller-authenticated producer schema",
      "t11_slice": [
        96,
        107
      ],
      "version": "MFP1-post-q4-v1"
    },
    "seconds": 0.6265283999964595,
    "seeds": [
      {
        "alias_LR": false,
        "centered_mean_error": 2.7755575615628914e-16,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 1.4210854715202004e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 7,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.1102853448074151e-10,
          "unique_inputs": 192
        },
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110101,
        "whitened_covariance_error": 1.7319479184152442e-14
      },
      {
        "alias_LR": false,
        "centered_mean_error": 7.112366251504909e-17,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 2.1760371282653068e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 8,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.2021264100792148e-10,
          "unique_inputs": 192
        },
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110102,
        "whitened_covariance_error": 6.772360450213455e-15
      },
      {
        "alias_LR": false,
        "centered_mean_error": 3.469446951953614e-16,
        "contrast_error": 2.220446049250313e-16,
        "contrast_projector_error": 2.220446049250313e-16,
        "gate_mass_error": 2.220446049250313e-16,
        "independent_numpy_max_error": 1.7930101847696278e-14,
        "k": 4,
        "kmeans": {
          "converged": true,
          "empty_reseeds": 0,
          "iterations": 6,
          "k": 4,
          "movement": 0.0,
          "movement_tolerance": 1.3586868108210951e-10,
          "unique_inputs": 192
        },
        "passed": true,
        "rank": 36,
        "rank_threshold": 1e-10,
        "raw_dimensions": 36,
        "seed": 2026110103,
        "whitened_covariance_error": 3.197442310920451e-14
      }
    ],
    "strict_deterministic": true,
    "synthetic_only": true,
    "warn_only": false
  },
  "newton": {
    "common_bias_preserved": true,
    "function_evaluations": 4,
    "newton_updates": 4,
    "original_max_gradient": 2.680836581022252e-06,
    "passed": true,
    "production_reads": 0,
    "synthetic_fits": 1
  },
  "numeric": {
    "concurrency": {
      "logits_max_error": 0.0,
      "objective_error": 0.0,
      "passed": true,
      "production_reads": 0,
      "streams": 2,
      "synthetic_fits": 2
    },
    "cuda_smoke": {
      "first": {
        "accepted": true,
        "bias_gauge_removed_only_in_Newton": true,
        "bias_regularized": false,
        "closure_calls": 16,
        "cuda_event_seconds": 2.564113525390625,
        "data_CE": 0.055833884916167545,
        "device": "cuda:0",
        "dimensions": 170,
        "dtype": "float64",
        "function_evaluations": 16,
        "gradient_replay_error": 4.9873299934333204e-18,
        "initial_audit": {
          "bias_regularized": false,
          "data_CE": 1.791759469228055,
          "dimensions": 170,
          "gradient_replay_error": 3.469446951953614e-17,
          "lambda_local": 0.025,
          "lambda_x": 0.0025,
          "linear_L2": 0.0,
          "local_L2": 0.0,
          "local_dimensions": 3,
          "max_gradient": 0.10896773597354985,
          "objective": 1.791759469228055,
          "objective_replay_error": 0.0,
          "original_gradient_shape": [
            6,
            171
          ],
          "regularization": 0.0,
          "row_count": 24
        },
        "initial_objective": 1.791759469228055,
        "initialization": "zero",
        "lambda_local": 0.025,
        "lambda_x": 0.0025,
        "lbfgs_exit": {
          "condition": "opt_cond",
          "current_evals": 16,
          "gtd": -7.156083229647254e-08,
          "line_searches": [
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 2,
              "iterations": 1,
              "reason": "wolfe_satisfied",
              "step": 0.26674898659276697
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": 0.001021224039526887,
              "curvature": true,
              "evaluations": 2,
              "iterations": 1,
              "reason": "wolfe_satisfied",
              "step": 0.38519995532797036
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            },
            {
              "armijo": true,
              "bracket_width_times_direction": null,
              "curvature": true,
              "evaluations": 1,
              "iterations": 0,
              "reason": "wolfe_satisfied",
              "step": 1.0
            }
          ],
          "loss": 0.1751299266279628,
          "max_eval": 20000,
          "max_iter": 4000,
          "n_iter": 13,
          "prev_loss": 0.1751299646992533,
          "reason": "original_gradient_converged",
          "small_events": {},
          "t": 1.0,
          "unchanged_updates": 0
        },
        "lbfgs_updates": 13,
        "linear_L2": 0.1182925801695981,
        "local_AST_replacements": {
          "direction": 1,
          "optimal": 2,
          "small": 2,
          "updated": 2
        },
        "local_L2": 0.0010034615421972226,
        "local_dimensions": 3,
        "max_gradient": 6.782065595383607e-06,
        "newton_updates": 0,
        "numerical_source": {
          "adaptation_provenance": {
            "adaptation": "copied pure local LBFGS AST adaptation; no runtime legacy imports",
            "functions": [
              "_line_function",
              "install_local_step"
            ],
            "source": "eval/role_asymmetric_transfer_v1/solver_v4.py",
            "source_sha256": "6fba4ad758ab15457a1792db841e5a12289dc8b8f3acc96b6eb76b50996e5c5a"
          },
          "global_optimizer_patched": false,
          "installed_line_search_sha256": "91321f272f618e1b6ef6da6c4d341c7eeb7c2132f74518e2d753b50d7d3a65d0",
          "installed_step_sha256": "644900c719f7933debf48b0e9a7cbc95b568114c5897800d00d496d0b3a1454b",
          "old_controller_imported": false,
          "source_sha256": "9b8a7660843facce7ece23a355a8487d6df72b3ad1a7900c849777de7fbe76f5",
          "synthetic": true,
          "torch_version": "2.5.1",
          "version": "MFP1-local-block-original-coordinate-NR2-v1"
        },
        "objective": 0.17512992662796284,
        "objective_replay_error": 0.0,
        "original_W_V_bias_coordinates": true,
        "original_gradient_shape": [
          6,
          171
        ],
        "phase_checkpoint": false,
        "policy": {
          "gradient_replay_tolerance": 1e-10,
          "lbfgs_phase_updates": 1024,
          "max_eval": 20000,
          "max_iter": 4000,
          "newton_max_updates": 32,
          "objective_replay_tolerance": 1e-10,
          "original_gradient_max": 1e-05
        },
        "regularization": 0.11929604171179532,
        "reversible_preconditioning": true,
        "row_count": 24,
        "seconds": 2.564380700001493,
        "shared_global_optimizer_patch": false,
        "solver": "MFP1-original-coordinate-block-NR2",
        "synthetic": true,
        "version": "MFP1-local-block-original-coordinate-NR2-v1",
        "warm_start_inverse_max_error": 0.0
      },
      "passed": true,
      "probability_replay_error": 2.220446049250313e-16,
      "production_reads": 0,
      "replay": {
        "accepted": true,
        "bias_gauge_removed_only_in_Newton": true,
        "bias_regularized": false,
        "closure_calls": 1,
        "cuda_event_seconds": 0.027101503372192384,
        "data_CE": 0.05583388491616756,
        "device": "cuda:0",
        "dimensions": 170,
        "dtype": "float64",
        "function_evaluations": 1,
        "gradient_replay_error": 1.734723475976807e-18,
        "initial_audit": {
          "bias_regularized": false,
          "data_CE": 0.055833884916167545,
          "dimensions": 170,
          "gradient_replay_error": 4.9873299934333204e-18,
          "lambda_local": 0.025,
          "lambda_x": 0.0025,
          "linear_L2": 0.1182925801695981,
          "local_L2": 0.0010034615421972226,
          "local_dimensions": 3,
          "max_gradient": 6.782065595383607e-06,
          "objective": 0.17512992662796284,
          "objective_replay_error": 0.0,
          "original_gradient_shape": [
            6,
            171
          ],
          "regularization": 0.11929604171179532,
          "row_count": 24
        },
        "initial_objective": 0.17512992662796284,
        "initialization": "caller-frozen-initial-theta0@L",
        "lambda_local": 0.025,
        "lambda_x": 0.0025,
        "lbfgs_exit": {
          "condition": "opt_cond",
          "current_evals": 1,
          "line_searches": [],
          "loss": 0.17512992662796284,
          "max_eval": 20000,
          "max_iter": 4000,
          "reason": "original_gradient_converged",
          "small_events": {}
        },
        "lbfgs_updates": 0,
        "linear_L2": 0.1182925801695981,
        "local_AST_replacements": {
          "direction": 1,
          "optimal": 2,
          "small": 2,
          "updated": 2
        },
        "local_L2": 0.0010034615421972226,
        "local_dimensions": 3,
        "max_gradient": 6.782065595383174e-06,
        "newton_updates": 0,
        "numerical_source": {
          "adaptation_provenance": {
            "adaptation": "copied pure local LBFGS AST adaptation; no runtime legacy imports",
            "functions": [
              "_line_function",
              "install_local_step"
            ],
            "source": "eval/role_asymmetric_transfer_v1/solver_v4.py",
            "source_sha256": "6fba4ad758ab15457a1792db841e5a12289dc8b8f3acc96b6eb76b50996e5c5a"
          },
          "global_optimizer_patched": false,
          "installed_line_search_sha256": "91321f272f618e1b6ef6da6c4d341c7eeb7c2132f74518e2d753b50d7d3a65d0",
          "installed_step_sha256": "644900c719f7933debf48b0e9a7cbc95b568114c5897800d00d496d0b3a1454b",
          "old_controller_imported": false,
          "source_sha256": "9b8a7660843facce7ece23a355a8487d6df72b3ad1a7900c849777de7fbe76f5",
          "synthetic": true,
          "torch_version": "2.5.1",
          "version": "MFP1-local-block-original-coordinate-NR2-v1"
        },
        "objective": 0.17512992662796287,
        "objective_replay_error": 0.0,
        "original_W_V_bias_coordinates": true,
        "original_gradient_shape": [
          6,
          171
        ],
        "phase_checkpoint": false,
        "policy": {
          "gradient_replay_tolerance": 1e-10,
          "lbfgs_phase_updates": 1024,
          "max_eval": 20000,
          "max_iter": 4000,
          "newton_max_updates": 32,
          "objective_replay_tolerance": 1e-10,
          "original_gradient_max": 1e-05
        },
        "regularization": 0.11929604171179532,
        "reversible_preconditioning": true,
        "row_count": 24,
        "seconds": 0.027268700068816543,
        "shared_global_optimizer_patch": false,
        "solver": "MFP1-original-coordinate-block-NR2",
        "synthetic": true,
        "version": "MFP1-local-block-original-coordinate-NR2-v1",
        "warm_start_inverse_max_error": 9.402201239794294e-16
      },
      "seconds": 2.6016682002227753,
      "synthetic_fits": 2
    },
    "mathematical": {
      "Hessian_vector_error": 3.469446951953614e-18,
      "device": "cuda:0",
      "gauge_removed_without_bias_regularization": true,
      "gradient_replay_error": 2.7755575615628914e-17,
      "invalid_mass_rejected": true,
      "objective": 1.7963864705411927,
      "objective_replay_error": 0.0,
      "passed": true,
      "production_reads": 0,
      "zero_rank_LR_identity": true
    },
    "passed": true,
    "production_reads": 0,
    "synthetic_fits": 4
  },
  "permission_structure": {
    "H_reads": 0,
    "artificial_only": true,
    "file_opens": 0,
    "passed": true,
    "permission_canaries_rejected": 11,
    "query_reads": 0,
    "tensor_loads": 0
  },
  "runtime": {
    "H_reads": 0,
    "checks": [
      "atomic-create-seal-independent-byte-readback",
      "immutable-conflict-rejected",
      "corrupted-seal-readback-rejected",
      "reserve-stop-before-hard-limit",
      "reserved-closeout-window-allowed",
      "hard-limit-also-applies-to-closeout"
    ],
    "model_tensor_loads": 0,
    "passed": true,
    "query_reads": 0,
    "synthetic_only": true,
    "training_fits": 0
  }
}
```

## 7. 完整source轮预算建议

```json
{}
```

先导仅覆盖f0/G0/i1四角色及其中SS角色的三个seed。外推包含明确余量，不能保证其他折／遮蔽任务耗时一致。完整source累计硬上限需用户确认；本轮没有自动启动完整实验。

## 8. 结果边界

本报告没有新的F1、CE或Brier业务结果，不将训练目标和门控覆盖写成业务增益。下一轮如获授权，先封存全部候选模型，再统一source-query post前向、预测封存、标签评分及正则选择；实际H仍不读取。
