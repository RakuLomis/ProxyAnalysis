# KTA1 完整源内执行状态

状态：停止。累计活动 2.772 小时。

范围：120任务、九分类臂、960个MIX/LOBO校准头、1920个P/G核、1440个严格探针；实际H、query-pre及目标U训练数值关闭。

完整结果与停止详情：
```json
{
  "passed": false,
  "status": "stopped",
  "error": {
    "type": "TimeoutError",
    "message": "KTA1 source-full conservative cumulative24h forecast gate",
    "traceback": "Traceback (most recent call last):\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r2\\source-snapshots\\64ea15dce8bab40750d4cf59c573425f11ac6898d0ea0917e64495fa71c0d3a4\\run_full.py\", line 145, in main\n    begin=time.time();transfer=transfer_analysis.run(cfg,legacy,train,reuse);windows.append((begin,time.time()))\n                               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r2\\source-snapshots\\64ea15dce8bab40750d4cf59c573425f11ac6898d0ea0917e64495fa71c0d3a4\\transfer_analysis.py\", line 418, in run\n    if clock is not None and hasattr(clock,'update'):clock.update('transfer',len(head_entries),960,time.perf_counter()-start)\n                                                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r2\\source-snapshots\\64ea15dce8bab40750d4cf59c573425f11ac6898d0ea0917e64495fa71c0d3a4\\full_runtime.py\", line 96, in update\n    self.checkpoint(stage+'-progress');self.guard()\n                                       ^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r2\\source-snapshots\\64ea15dce8bab40750d4cf59c573425f11ac6898d0ea0917e64495fa71c0d3a4\\full_runtime.py\", line 103, in guard\n    if self.projected()>self.forecast_gate:raise TimeoutError('KTA1 source-full conservative cumulative24h forecast gate')\n                                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\nTimeoutError: KTA1 source-full conservative cumulative24h forecast gate\n",
    "numerical_failure": null,
    "resource_state": null
  },
  "resources": {
    "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
    "workers": 4,
    "persistent_streams": 4,
    "initialized_workers": 4,
    "active_tasks": 0,
    "peak_active_tasks": 4,
    "submitted_tasks": 1350,
    "completed_tasks": 1350,
    "failed_tasks": 0,
    "map_running": false,
    "closed": true,
    "device": "cuda:0",
    "callback_errors": [],
    "worker_allocator_empty_cache": false,
    "numerical_policy_changed": false,
    "model_or_data_reads": 0,
    "already_closed": false,
    "close_cleanup": {
      "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
      "label": "pool-close",
      "passed": true,
      "before": {
        "allocated_bytes": 354150400,
        "reserved_bytes": 463470592,
        "process_peak_allocated_bytes": 430142464,
        "process_peak_reserved_bytes": 543162368
      },
      "after": {
        "allocated_bytes": 335544320,
        "reserved_bytes": 335544320,
        "process_peak_allocated_bytes": 430142464,
        "process_peak_reserved_bytes": 543162368
      },
      "python_unreachable_collected": 4701,
      "released_reserved_bytes": 127926272,
      "seconds": 0.08239419991150498,
      "active_workers": 0,
      "caller_owned_tensors_unchanged": true,
      "process_peak_counters_reset": false,
      "model_or_data_reads": 0
    },
    "cleanup_history": [
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/shadowsocks/G0/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 421527552,
          "process_peak_allocated_bytes": 322974208,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 322974208,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 713,
        "released_reserved_bytes": 119537664,
        "seconds": 0.046586799900978804,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/shadowsocks/G0/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 325007872,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 325007872,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1497,
        "released_reserved_bytes": 117440512,
        "seconds": 0.048536699963733554,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/shadowsocks/G1/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 325042176,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 325042176,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1357,
        "released_reserved_bytes": 117440512,
        "seconds": 0.053390099899843335,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/shadowsocks/G1/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 325042176,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 325042176,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1481,
        "released_reserved_bytes": 117440512,
        "seconds": 0.06147660012356937,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/shadowsocks/G2/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 325042176,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 325042176,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1234,
        "released_reserved_bytes": 117440512,
        "seconds": 0.054723399924114347,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/shadowsocks/G2/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 325043712,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 325043712,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1489,
        "released_reserved_bytes": 117440512,
        "seconds": 0.0551511999219656,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vless/G0/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 325145088,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 325145088,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1102,
        "released_reserved_bytes": 117440512,
        "seconds": 0.05018789996393025,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vless/G0/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 325145088,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 325145088,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1324,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04850469995290041,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vless/G1/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 325700096,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 325700096,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1275,
        "released_reserved_bytes": 117440512,
        "seconds": 0.047640200005844235,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vless/G1/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1357,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04704129998572171,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vless/G2/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1102,
        "released_reserved_bytes": 117440512,
        "seconds": 0.0462013001088053,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vless/G2/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 1275,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04920249991118908,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/trojan/G0/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 640,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04899189993739128,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/trojan/G0/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 772,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04724629991687834,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/trojan/G1/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 706,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04688450018875301,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/trojan/G1/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 706,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04874950018711388,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/trojan/G2/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.0499698999337852,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/trojan/G2/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327168000,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 706,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04813130013644695,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vmess/G0/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327174144,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327174144,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.049017899902537465,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vmess/G0/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 327174144,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 327174144,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 615,
        "released_reserved_bytes": 117440512,
        "seconds": 0.050556099973618984,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vmess/G1/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 640,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04894719994626939,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vmess/G1/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04693249985575676,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vmess/G2/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 689,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04856509994715452,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f0/vmess/G2/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 648,
        "released_reserved_bytes": 117440512,
        "seconds": 0.053282100008800626,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/shadowsocks/G0/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 689,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04734589997678995,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/shadowsocks/G0/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.047782700043171644,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/shadowsocks/G1/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.0474008999299258,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/shadowsocks/G1/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 689,
        "released_reserved_bytes": 117440512,
        "seconds": 0.047006200067698956,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/shadowsocks/G2/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 689,
        "released_reserved_bytes": 117440512,
        "seconds": 0.050183899933472276,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/shadowsocks/G2/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 697,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04925889987498522,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vless/G0/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.04805270000360906,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vless/G0/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.054612299893051386,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vless/G1/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 706,
        "released_reserved_bytes": 117440512,
        "seconds": 0.049299900187179446,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vless/G1/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 706,
        "released_reserved_bytes": 117440512,
        "seconds": 0.049055299954488873,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vless/G2/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 419430400,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 329084416,
          "process_peak_reserved_bytes": 421527552
        },
        "python_unreachable_collected": 640,
        "released_reserved_bytes": 117440512,
        "seconds": 0.049321499885991216,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vless/G2/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 314778624,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 403720192,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 403720192,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1603,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07041750010102987,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/trojan/G0/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310767104,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1444,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06855319999158382,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/trojan/G0/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310409216,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1515,
        "released_reserved_bytes": 236978176,
        "seconds": 0.0734840000513941,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/trojan/G1/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 313979904,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1739,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06954179983586073,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/trojan/G1/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310478336,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1530,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07076209993101656,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/trojan/G2/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 308029440,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1101,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06961809983476996,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/trojan/G2/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 313604608,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1806,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06798859988339245,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vmess/G0/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 307345408,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 412841472,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1267,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07841400010511279,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vmess/G0/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 311725056,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414616576,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414616576,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1655,
        "released_reserved_bytes": 236978176,
        "seconds": 0.0707098999992013,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vmess/G1/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 311010816,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1490,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07634110003709793,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vmess/G1/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 314362880,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1817,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06962780002504587,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vmess/G2/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 307432448,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1277,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07463159994222224,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f1/vmess/G2/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 307362816,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1261,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07596200006082654,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/shadowsocks/G0/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 315476992,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 2073,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06967810005880892,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/shadowsocks/G0/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 314004480,
          "reserved_bytes": 541065216,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1907,
        "released_reserved_bytes": 239075328,
        "seconds": 0.0767709999345243,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/shadowsocks/G1/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 310583296,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1555,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07809520000591874,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/shadowsocks/G1/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 314902528,
          "reserved_bytes": 541065216,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1941,
        "released_reserved_bytes": 239075328,
        "seconds": 0.06823510001413524,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/shadowsocks/G2/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 310652416,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1570,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06959400000050664,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/shadowsocks/G2/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 307206144,
          "reserved_bytes": 543162368,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1225,
        "released_reserved_bytes": 241172480,
        "seconds": 0.08273439994081855,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vless/G0/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 313325568,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1751,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06995579996146262,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vless/G0/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 310600704,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1569,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06963829998858273,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vless/G1/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 310495744,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1534,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07853140006773174,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vless/G1/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 310669824,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1574,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06850569997914135,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vless/G2/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 310199808,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1466,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07809179998002946,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vless/G2/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 310234624,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1474,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07861480000428855,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/trojan/G0/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310060544,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1444,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07146170013584197,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/trojan/G0/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310356480,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1502,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06944709992967546,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/trojan/G1/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310286848,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1486,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08299289993010461,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/trojan/G1/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 307049472,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1199,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06914530019275844,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/trojan/G2/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310495744,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1534,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07677539996802807,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/trojan/G2/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310286848,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1496,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07253700005821884,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vmess/G0/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 310495744,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1534,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07559769996441901,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vmess/G0/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 313534464,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1789,
        "released_reserved_bytes": 236978176,
        "seconds": 0.0768707999959588,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vmess/G1/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 310669824,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1574,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07775840000249445,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vmess/G1/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 306910208,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1167,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06760810012929142,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vmess/G2/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 311254528,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1546,
        "released_reserved_bytes": 236978176,
        "seconds": 0.0671627998817712,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f2/vmess/G2/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 306997248,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1187,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08321690000593662,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/shadowsocks/G0/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 311209472,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 415831552,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1708,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08094189991243184,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/shadowsocks/G0/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 313917440,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1877,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07641590014100075,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/shadowsocks/G1/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 311192064,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1694,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06780859990976751,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/shadowsocks/G1/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 314039296,
          "reserved_bytes": 541065216,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1905,
        "released_reserved_bytes": 239075328,
        "seconds": 0.0703714000992477,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/shadowsocks/G2/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 310965760,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1652,
        "released_reserved_bytes": 236978176,
        "seconds": 0.0693278000690043,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/shadowsocks/G2/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 313882624,
          "reserved_bytes": 541065216,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1879,
        "released_reserved_bytes": 239075328,
        "seconds": 0.08345250017009676,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vless/G0/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 310321664,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1504,
        "released_reserved_bytes": 236978176,
        "seconds": 0.0705271998886019,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vless/G0/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 307362816,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1271,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06842079991474748,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vless/G1/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 314091520,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1917,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07293129991739988,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vless/G1/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 310600192,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1568,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07780320011079311,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vless/G2/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 306979840,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1173,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07766720000654459,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vless/G2/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 309990912,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1428,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07276050001382828,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/trojan/G0/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310321664,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1504,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08045340003445745,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/trojan/G0/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310547968,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1546,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07984000002034009,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/trojan/G1/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310801920,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1452,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07935879984870553,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/trojan/G1/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 313273344,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1729,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07779929996468127,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/trojan/G2/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 313186304,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1709,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07926250016316772,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/trojan/G2/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 307014656,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1191,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08127920003607869,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vmess/G0/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 307101696,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1211,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08140780008397996,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vmess/G0/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 307153920,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1213,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07811839994974434,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vmess/G1/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 310112768,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1446,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07842779997736216,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vmess/G1/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 314032128,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1751,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08169039990752935,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vmess/G2/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 310704640,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1592,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08058240008540452,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f3/vmess/G2/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 310252032,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1478,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06982940016314387,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/shadowsocks/G0/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 311028224,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1660,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08012760011479259,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/shadowsocks/G0/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 314571776,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1908,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07944360002875328,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/shadowsocks/G1/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 307641344,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1325,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08107050019316375,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/shadowsocks/G1/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 314815488,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1931,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08083219989202917,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/shadowsocks/G2/i0/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 309414912,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1257,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08304550009779632,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/shadowsocks/G2/i1/vless",
        "passed": true,
        "before": {
          "allocated_bytes": 308482048,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1205,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07967640017159283,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vless/G0/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 310147584,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1464,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08075880003161728,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vless/G0/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 310426112,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1528,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06970409979112446,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vless/G1/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 307502080,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1293,
        "released_reserved_bytes": 236978176,
        "seconds": 0.06908569997176528,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vless/G1/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 307014656,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1191,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08173769991844893,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vless/G2/i0/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 310749696,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1440,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07831799983978271,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vless/G2/i1/trojan",
        "passed": true,
        "before": {
          "allocated_bytes": 306979840,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1173,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08016689983196557,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/trojan/G0/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 306910208,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1167,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07882600021548569,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/trojan/G0/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310443520,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1522,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08430469990707934,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/trojan/G1/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 307084288,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1207,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07345080003142357,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/trojan/G1/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 310304256,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1500,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08464880008250475,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/trojan/G2/i0/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 307101696,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1211,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08392459992319345,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/trojan/G2/i1/vmess",
        "passed": true,
        "before": {
          "allocated_bytes": 307345408,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1267,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08110650000162423,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vmess/G0/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 307171328,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1227,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07940150005742908,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vmess/G0/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 310965760,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1652,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07924250001087785,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vmess/G1/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 310112768,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1446,
        "released_reserved_bytes": 236978176,
        "seconds": 0.0800821001175791,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vmess/G1/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 307188736,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1231,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08436729991808534,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vmess/G2/i0/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 314850816,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1940,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08547950000502169,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "source/f4/vmess/G2/i1/shadowsocks",
        "passed": true,
        "before": {
          "allocated_bytes": 307171328,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 416138240,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 1227,
        "released_reserved_bytes": 236978176,
        "seconds": 0.10985399992205203,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      },
      {
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "label": "pool-close",
        "passed": true,
        "before": {
          "allocated_bytes": 354150400,
          "reserved_bytes": 463470592,
          "process_peak_allocated_bytes": 430142464,
          "process_peak_reserved_bytes": 543162368
        },
        "after": {
          "allocated_bytes": 335544320,
          "reserved_bytes": 335544320,
          "process_peak_allocated_bytes": 430142464,
          "process_peak_reserved_bytes": 543162368
        },
        "python_unreachable_collected": 4701,
        "released_reserved_bytes": 127926272,
        "seconds": 0.08239419991150498,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      }
    ]
  },
  "permissions": {
    "training_reader": {
      "training_tensor_reads": 120,
      "training_arrow_reads": 1398,
      "kernel_tensor_reads": 170,
      "H_reads": 0,
      "source_query_reads": 0,
      "query_pre_reads": 0,
      "target_U_training_numeric_reads": 0
    },
    "source_evaluation_reader": {
      "post_package_reads": 0,
      "label_package_reads": 0,
      "query_pre_reads": 0,
      "H_reads": 0,
      "target_U_training_numeric_reads": 0
    }
  },
  "gpu": {
    "all": {
      "samples": 2737,
      "utilization_mean": 31.792108147606868,
      "utilization_max": 62.0,
      "memory_peak_MiB": 2189.0,
      "power_mean_W": 18.950189989039092
    },
    "fit": {
      "samples": 2663,
      "utilization_mean": 32.077356365001876,
      "utilization_max": 62.0,
      "memory_peak_MiB": 2184.0,
      "power_mean_W": 19.023188133683814
    },
    "sample_interval_seconds": 1.0,
    "device_level_not_process_exclusive": true,
    "errors": 0
  },
  "activity_seconds": 9977.554169654846,
  "session_seconds": 3005.9500706000254,
  "models_complete": true,
  "transfer_complete": false,
  "evaluation_complete": false,
  "model_summary": {
    "endpoints": 1080,
    "barrier": {
      "path": "outputs/kernel-transfer-analysis-kta1/run-01/full-r2/models-complete.json",
      "sha256": "937f3e7ceb2421cd21181664f7c3197b9416791f4b90f586bce64cbb21238367"
    }
  },
  "transfer": null,
  "evaluation": null,
  "source_only": true,
  "actual_H_allowed": false,
  "query_pre_allowed": false,
  "target_U_training_numeric_allowed": false,
  "all_old_records_preserved": true
}
```
