# PQ2：正支撑分位数与总量直方图联合表示

环境：Pytorch312，CUDA float64。设计合同位于`plan/PQ2-positive-support-joint-representation-implementation-plan-20261019.md`。

完整受门控执行：

```powershell
& D:/Tools/Anaconda/envs/Pytorch312/python.exe eval/protocol_positive_quantile_drift/run.py
```

只读状态：在同一命令后加`status`。

不修改PQ1。预先注册60角色、8新臂、3冻结参照，四项主比较；不读取H-pre或实际目标U训练值。全模型后H-post、全预测后标签。共同真值LOCO使用独立P/G拟合子进程和C-only评分端。

运行失败不会自动改设置或重试；已接受产物不可覆盖。恢复前检查失败日志和完整性。
