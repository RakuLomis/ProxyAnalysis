# TD1 任务失真与材料读出交叉实验

隔离运行根为 `outputs/task-distortion-cross-readout-20261020/run-01`。CC1、PQ2资产只读。

使用 Pytorch312 的 Python，依次执行：

```powershell
& 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' eval/task_distortion_cross_readout/run.py p0
& 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' eval/task_distortion_cross_readout/run.py diagnostic-a
& 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' eval/task_distortion_cross_readout/run.py pilot
& 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' eval/task_distortion_cross_readout/run.py full
```

`full`必须通过工程及预算promotion。训练端不接收query或真实H，所有正式模型封存后才预测H-post，全部预测封存后才评分。`status`读取状态；`report`只汇总已完成范围。

计划见 `plan/TD1-task-distortion-material-reader-cross-implementation-plan-20261020.md`。本轮用户已授权1小时先导、8小时累计活动和6.4小时保守预计门，禁止实际H-pre和目标U训练数值。不因局部业务不显著更改完整范围。
