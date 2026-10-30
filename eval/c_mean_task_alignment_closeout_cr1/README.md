# CMA1 CR1：仅记录接口修复与独立结项

执行 `Pytorch312/python.exe -B eval/c_mean_task_alignment_closeout_cr1/run.py`。

这不是训练恢复入口。不导入原 `common`、`worker`、`workflow`，不运行 CUDA，不重新预测或评分。既有源码与原 stopped 目录保持只读，新输出写入 `outputs/c-mean-task-alignment-20261020/closeout-cr1-01`。已有 CR1 目录存在时拒绝隐式重跑。

`interfaces.py` 提供两项记录构造器；`patch.py` 核验旧源码 SHA，仅提取并修复两个函数 AST；`tests.py` 用合成对象重现旧故障、验证新代码和独立持久回执。

`verify.py` 核验已有模型、校正、阶段封存、源码与原 journal/回执，不修改原结果。深层 C-oof pool/cloud 只继承原核验，不声称全量重扫描。

最终状态是独立的 `closeout_complete_scientific_outputs_preserved`，不是将原 `finalization.complete=false` 改成 true，也不补造原 worker_done/worker_error 消息。原历史审计缺口始终保留。
