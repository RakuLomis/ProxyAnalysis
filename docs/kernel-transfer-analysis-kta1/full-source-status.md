# KTA1 完整源内执行状态

状态：停止。累计活动 1.602 小时。

范围：120任务、九分类臂、960个MIX/LOBO校准头、1920个P/G核、1440个严格探针；实际H、query-pre及目标U训练数值关闭。

完整结果与停止详情：
```json
{
  "passed": false,
  "status": "stopped",
  "error": {
    "type": "PermissionError",
    "message": "[WinError 5] 拒绝访问。: '\\\\\\\\?\\\\F:\\\\Program\\\\VSCode\\\\MyGit\\\\ProxyAnalysis\\\\outputs\\\\kernel-transfer-analysis-kta1\\\\run-01\\\\full-r1\\\\pilot\\\\scopes\\\\source\\\\f1\\\\vless\\\\G2\\\\i1\\\\trojan'",
    "traceback": "Traceback (most recent call last):\n  File \"D:\\Tools\\Anaconda\\envs\\Pytorch312\\Lib\\pathlib.py\", line 1311, in mkdir\n    os.mkdir(self, mode)\nFileNotFoundError: [WinError 3] 系统找不到指定的路径。: '\\\\\\\\?\\\\F:\\\\Program\\\\VSCode\\\\MyGit\\\\ProxyAnalysis\\\\outputs\\\\kernel-transfer-analysis-kta1\\\\run-01\\\\full-r1\\\\pilot\\\\scopes\\\\source\\\\f1\\\\vless\\\\G2\\\\i1\\\\trojan\\\\models'\n\nDuring handling of the above exception, another exception occurred:\n\nTraceback (most recent call last):\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r1\\source-snapshots\\2b8aa426d491063c69cfcf97a32733d42a03b2243146080835323613a23600eb\\run_full.py\", line 102, in main\n    begin=time.time();models=classification.run(cfg,legacy,train,reuse);windows.append((begin,time.time()))\n                             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r1\\source-snapshots\\2b8aa426d491063c69cfcf97a32733d42a03b2243146080835323613a23600eb\\classification.py\", line 99, in run\n    accepted=train.POOL.map(fit,list(risk.ARMS));endpoints.extend(accepted)\n             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r1\\source-snapshots\\2b8aa426d491063c69cfcf97a32733d42a03b2243146080835323613a23600eb\\resource_runtime.py\", line 182, in map\n    results[index] = future.result()\n                     ^^^^^^^^^^^^^^^\n  File \"D:\\Tools\\Anaconda\\envs\\Pytorch312\\Lib\\concurrent\\futures\\_base.py\", line 449, in result\n    return self.__get_result()\n           ^^^^^^^^^^^^^^^^^^^\n  File \"D:\\Tools\\Anaconda\\envs\\Pytorch312\\Lib\\concurrent\\futures\\_base.py\", line 401, in __get_result\n    raise self._exception\n  File \"D:\\Tools\\Anaconda\\envs\\Pytorch312\\Lib\\concurrent\\futures\\thread.py\", line 59, in run\n    result = self.fn(*self.args, **self.kwargs)\n             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r1\\source-snapshots\\2b8aa426d491063c69cfcf97a32733d42a03b2243146080835323613a23600eb\\resource_runtime.py\", line 117, in _invoke\n    result = function(job)\n             ^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r1\\source-snapshots\\2b8aa426d491063c69cfcf97a32733d42a03b2243146080835323613a23600eb\\classification.py\", line 98, in fit\n    return train.fit(role,arm,risks[arm],coordinates,reference=ref)\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r1\\source-snapshots\\2b8aa426d491063c69cfcf97a32733d42a03b2243146080835323613a23600eb\\train.py\", line 79, in fit\n    c.immutable(side,metadata)\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r1\\source-snapshots\\2b8aa426d491063c69cfcf97a32733d42a03b2243146080835323613a23600eb\\common.py\", line 72, in immutable\n    else:atomic(path,raw)\n         ^^^^^^^^^^^^^^^^\n  File \"F:\\Program\\VSCode\\MyGit\\ProxyAnalysis\\outputs\\kernel-transfer-analysis-kta1\\run-01\\full-r1\\source-snapshots\\2b8aa426d491063c69cfcf97a32733d42a03b2243146080835323613a23600eb\\common.py\", line 56, in atomic\n    target=fs(path);target.parent.mkdir(parents=True,exist_ok=True)\n                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\n  File \"D:\\Tools\\Anaconda\\envs\\Pytorch312\\Lib\\pathlib.py\", line 1315, in mkdir\n    self.parent.mkdir(parents=True, exist_ok=True)\n  File \"D:\\Tools\\Anaconda\\envs\\Pytorch312\\Lib\\pathlib.py\", line 1311, in mkdir\n    os.mkdir(self, mode)\nPermissionError: [WinError 5] 拒绝访问。: '\\\\\\\\?\\\\F:\\\\Program\\\\VSCode\\\\MyGit\\\\ProxyAnalysis\\\\outputs\\\\kernel-transfer-analysis-kta1\\\\run-01\\\\full-r1\\\\pilot\\\\scopes\\\\source\\\\f1\\\\vless\\\\G2\\\\i1\\\\trojan'\n",
    "numerical_failure": null,
    "resource_state": {
      "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
      "workers": 4,
      "persistent_streams": 4,
      "initialized_workers": 4,
      "active_tasks": 0,
      "peak_active_tasks": 4,
      "submitted_tasks": 394,
      "completed_tasks": 393,
      "failed_tasks": 1,
      "map_running": true,
      "closed": false,
      "device": "cuda:0",
      "callback_errors": [],
      "worker_allocator_empty_cache": false,
      "numerical_policy_changed": false,
      "model_or_data_reads": 0,
      "completed_return_values": 0,
      "map_submitted_tasks": 4,
      "metadata_endpoint_recovery_required": true,
      "in_flight_work_drained": true
    }
  },
  "resources": {
    "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
    "workers": 4,
    "persistent_streams": 4,
    "initialized_workers": 4,
    "active_tasks": 0,
    "peak_active_tasks": 4,
    "submitted_tasks": 394,
    "completed_tasks": 393,
    "failed_tasks": 1,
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
        "allocated_bytes": 322177536,
        "reserved_bytes": 515899392,
        "process_peak_allocated_bytes": 417820160,
        "process_peak_reserved_bytes": 545259520
      },
      "after": {
        "allocated_bytes": 309603840,
        "reserved_bytes": 327155712,
        "process_peak_allocated_bytes": 417820160,
        "process_peak_reserved_bytes": 545259520
      },
      "python_unreachable_collected": 6595,
      "released_reserved_bytes": 188743680,
      "seconds": 0.08581850002519786,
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
          "allocated_bytes": 314832896,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 349828608,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 349828608,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 2001,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08431279985234141,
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
          "process_peak_allocated_bytes": 349828608,
          "process_peak_reserved_bytes": 538968064
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 349828608,
          "process_peak_reserved_bytes": 538968064
        },
        "python_unreachable_collected": 1382,
        "released_reserved_bytes": 117440512,
        "seconds": 0.07647319999523461,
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
          "allocated_bytes": 315302912,
          "reserved_bytes": 541065216,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 2109,
        "released_reserved_bytes": 239075328,
        "seconds": 0.07734890002757311,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1390,
        "released_reserved_bytes": 117440512,
        "seconds": 0.08180409995839,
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
          "allocated_bytes": 310756864,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1660,
        "released_reserved_bytes": 236978176,
        "seconds": 0.0821226998232305,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1374,
        "released_reserved_bytes": 117440512,
        "seconds": 0.06616819999180734,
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
          "allocated_bytes": 310234624,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1550,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08726880000904202,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1390,
        "released_reserved_bytes": 117440512,
        "seconds": 0.06868989998474717,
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
          "allocated_bytes": 313778176,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1911,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08080019988119602,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1275,
        "released_reserved_bytes": 117440512,
        "seconds": 0.0679927000310272,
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
          "allocated_bytes": 310112768,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1522,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08366570016369224,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 706,
        "released_reserved_bytes": 117440512,
        "seconds": 0.06928650010377169,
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
          "allocated_bytes": 313892864,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1775,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08119199983775616,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 640,
        "released_reserved_bytes": 117440512,
        "seconds": 0.07971529988572001,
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
          "allocated_bytes": 310182400,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1538,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08525720005854964,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.08037119987420738,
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
          "allocated_bytes": 314362880,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1883,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08123090001754463,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.08021849999204278,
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
          "allocated_bytes": 307310592,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1325,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08771319990046322,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.07217600010335445,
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
          "allocated_bytes": 314571776,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1941,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08044249983504415,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 673,
        "released_reserved_bytes": 117440512,
        "seconds": 0.0802297000773251,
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
          "allocated_bytes": 307380224,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 1275,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08237190009094775,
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
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 414662656,
          "process_peak_reserved_bytes": 541065216
        },
        "python_unreachable_collected": 656,
        "released_reserved_bytes": 117440512,
        "seconds": 0.07629840006120503,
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
          "allocated_bytes": 311122432,
          "reserved_bytes": 545259520,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 1678,
        "released_reserved_bytes": 243269632,
        "seconds": 0.0793109000660479,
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
          "allocated_bytes": 314126336,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 1925,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08177189994603395,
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
          "allocated_bytes": 307223552,
          "reserved_bytes": 545259520,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 1229,
        "released_reserved_bytes": 243269632,
        "seconds": 0.07388440007343888,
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
          "allocated_bytes": 314544128,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 2031,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08721949998289347,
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
          "allocated_bytes": 315006976,
          "reserved_bytes": 545259520,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 1965,
        "released_reserved_bytes": 243269632,
        "seconds": 0.08316739997826517,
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
          "allocated_bytes": 310791680,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 1602,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08536290004849434,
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
          "allocated_bytes": 310252032,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 1478,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07965630013495684,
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
          "allocated_bytes": 307362816,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 1271,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08399159996770322,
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
          "allocated_bytes": 310687232,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 1588,
        "released_reserved_bytes": 236978176,
        "seconds": 0.07717250008136034,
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
          "allocated_bytes": 307171328,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 1227,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08525560004636645,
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
          "allocated_bytes": 306927616,
          "reserved_bytes": 538968064,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 301989888,
          "reserved_bytes": 301989888,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 1171,
        "released_reserved_bytes": 236978176,
        "seconds": 0.08736909995786846,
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
          "allocated_bytes": 322177536,
          "reserved_bytes": 515899392,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "after": {
          "allocated_bytes": 309603840,
          "reserved_bytes": 327155712,
          "process_peak_allocated_bytes": 417820160,
          "process_peak_reserved_bytes": 545259520
        },
        "python_unreachable_collected": 6595,
        "released_reserved_bytes": 188743680,
        "seconds": 0.08581850002519786,
        "active_workers": 0,
        "caller_owned_tensors_unchanged": true,
        "process_peak_counters_reset": false,
        "model_or_data_reads": 0
      }
    ]
  },
  "permissions": {
    "training_reader": {
      "training_tensor_reads": 36,
      "training_arrow_reads": 396,
      "kernel_tensor_reads": 48,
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
      "samples": 848,
      "utilization_mean": 36.028301886792455,
      "utilization_max": 77.0,
      "memory_peak_MiB": 2236.0,
      "power_mean_W": 24.85251179245283
    },
    "fit": {
      "samples": 0,
      "utilization_mean": null,
      "utilization_max": null,
      "memory_peak_MiB": null,
      "power_mean_W": null
    },
    "sample_interval_seconds": 1.0,
    "device_level_not_process_exclusive": true,
    "errors": 0
  },
  "activity_seconds": 5768.155599832535,
  "session_seconds": 930.9829110000283,
  "models_complete": false,
  "transfer_complete": false,
  "evaluation_complete": false,
  "model_summary": null,
  "transfer": null,
  "evaluation": null,
  "source_only": true,
  "actual_H_allowed": false,
  "query_pre_allowed": false,
  "target_U_training_numeric_allowed": false,
  "all_old_records_preserved": true
}
```
