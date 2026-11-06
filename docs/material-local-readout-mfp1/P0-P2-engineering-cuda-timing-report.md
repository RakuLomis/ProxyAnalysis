# MFP1：P0—P2工程、CUDA与预算先导报告

本轮只执行固定局部读出的工程先导，未执行完整120任务、source-query评价或实际H。原CC1、MUR和全部旧结果保持。

## 1. 方法与固定范围

共享167维主路＋最多36维固定门控×T11局部设计，真实X/T参考中心化及有限秩白化。四风险S/P0/PW/GW；原父政策固定；三个门控seed、三个新块正则；tau=0。

目标为加权六类CE＋0.0025||W||²＋eta||V||²，bias不惩罚。原梯度≤1e−5、目标／梯度独立重放误差<1e−10；1024次LBFGS＋最多32次Newton，max_iter4000/max_eval20000。

## 2. 当前完成状态

```json
{
  "H_reads": 0,
  "activity_seconds": 862.6994802951813,
  "completed_scopes": 0,
  "error": {
    "activity_seconds": 862.6954786777496,
    "completed_scopes": 0,
    "completed_unique_endpoints": 0,
    "error_type": "RuntimeError",
    "message": "cumsum_cuda_kernel does not have a deterministic implementation, but you set 'torch.use_deterministic_algorithms(True)'. You can turn off determinism just for this operation, or you can use the 'warn_only=True' option, if that's acceptable for your application. You can also file an issue at https://github.com/pytorch/pytorch/issues to help us prioritize adding deterministic support for this operation.",
    "numeric_failure": null,
    "traceback": "Traceback (most recent call last):\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\material-local-readout-mfp1\\run-01\\source-snapshots\\e6a0ca4f0cc67a11f7e8e9a7d234bf5a722272fc86741dee332a5e5cf22bfd8b\\run.py\", line 159, in execute\n    synthetic['basis_CUDA']=tests_basis.run('cuda',guard=c.guard)\n                            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\material-local-readout-mfp1\\run-01\\source-snapshots\\e6a0ca4f0cc67a11f7e8e9a7d234bf5a722272fc86741dee332a5e5cf22bfd8b\\tests_basis.py\", line 53, in run\n    basis = lb.fit(x, mass, seed, guard, synthetic=True)\n            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"D:\\Tools\\Anaconda\\envs\\Pytorch312\\Lib\\site-packages\\torch\\utils\\_contextlib.py\", line 116, in decorate_context\n    return func(*args, **kwargs)\n           ^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\material-local-readout-mfp1\\run-01\\source-snapshots\\e6a0ca4f0cc67a11f7e8e9a7d234bf5a722272fc86741dee332a5e5cf22bfd8b\\local_basis.py\", line 162, in fit\n    centers, km = _kmeans(normalized, mass, int(seed), guard)\n                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\material-local-readout-mfp1\\run-01\\source-snapshots\\e6a0ca4f0cc67a11f7e8e9a7d234bf5a722272fc86741dee332a5e5cf22bfd8b\\local_basis.py\", line 67, in _kmeans\n    centers = [unique[_weighted_choice(rng, weights)].clone()]\n                      ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\material-local-readout-mfp1\\run-01\\source-snapshots\\e6a0ca4f0cc67a11f7e8e9a7d234bf5a722272fc86741dee332a5e5cf22bfd8b\\local_basis.py\", line 55, in _weighted_choice\n    cdf = weights.cumsum(0)\n          ^^^^^^^^^^^^^^^^^\nRuntimeError: cumsum_cuda_kernel does not have a deterministic implementation, but you set 'torch.use_deterministic_algorithms(True)'. You can turn off determinism just for this operation, or you can use the 'warn_only=True' option, if that's acceptable for your application. You can also file an issue at https://github.com/pytorch/pytorch/issues to help us prioritize adding deterministic support for this operation.\n"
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
      "memory_peak_MiB": 956.0,
      "power_mean_W": 17.2,
      "samples": 12,
      "utilization_max": 54.0,
      "utilization_mean": 28.75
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
    "torch_peak_allocated_MiB": 32.27685546875,
    "torch_peak_reserved_MiB": 34.0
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
    "source_sha256": "e6a0ca4f0cc67a11f7e8e9a7d234bf5a722272fc86741dee332a5e5cf22bfd8b",
    "torch": "2.5.1"
  }
}
```

GPU样本是设备整体利用率，不是本进程的独占利用率；拟合窗口与全程分别统计。较小凸头有线搜索、驻点检查与CPU调度，不能把低占用率解释为未使用CUDA。

## 6. 合成验收

```json
{
  "basis_CPU": {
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
    "seconds": 0.08984740008600056,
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
    "synthetic_only": true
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
