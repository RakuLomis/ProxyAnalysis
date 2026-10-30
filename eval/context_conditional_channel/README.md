# CC1上下文条件信道实验

实施依据：`plan/CC1-context-conditional-channel-joint-residual-implementation-plan-20261019.md`，2026年10月20日获授权。

保留PQ2的Z167-POS、12维必要可行编码、分类目标及数据权限。新增三pre访问上下文、内容外整向量残差、访问块/独立连接/有限视图边际控制。七新方法与六冻结参照；120源内诊断、60正式外层角色。

使用Pytorch312、CUDA float64。执行入口：`D:/Tools/Anaconda/envs/Pytorch312/python.exe eval/context_conditional_channel/run.py`。状态查询追加`status`；不自动恢复失败运行。

先导活动上限1小时，全轮累计8小时，保守预计门6.4小时。P0与固定工程先导通过后继续注册矩阵；数值、权限、预算或支持域问题停止并保留记录。禁止实际H-pre和目标U训练数值。源内query-pre仅在适用模型/池/规则封存后离线使用，不能回写方法或选参。

新运行单独保存在`outputs/context-conditional-channel-20261019/run-01/`，文档在`docs/context-conditional-channel/`；不覆盖PQ1/PQ2。全部模型封存后才读取实际H-post，全部预测封存后才读取H标签。历史同批数据不是外部盲测。
