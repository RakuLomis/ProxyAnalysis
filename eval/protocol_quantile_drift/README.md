# PQ1

Isolated 2026-10-19 implementation of the approved local PQ1 plan.

Run in `Pytorch312`:

```powershell
& 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' eval/protocol_quantile_drift/run.py
```

Stages: sealed contract; synthetic CUDA tests; role-filtered training packages and event/codec replay; fixed four-role CUDA/budget pilot; full training; all-model seal; post-only H prediction; prediction seal; H scoring.

Raw PCAPs and actual target-U training observations are never consumed. Historical outputs remain read-only. A failed stage is retained; no automatic settings change or retry is authorized. Full execution requires the pilot budget gate, not a local F1 win.
