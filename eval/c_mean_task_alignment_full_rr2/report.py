"""Original result tables plus explicit immutable recovery provenance."""
from legacy import install
install('report.py',globals())
_original_report=report

def report():
    path=_original_report()
    record=read(OUT/'manifests/recovery-contract.json')
    reuse=read(OUT/'compatibility/reuse-complete.json')
    extra=['','## 11 IT1-RR1后完整恢复合同与历史边界','',
        '本轮为独立full-rr2运行，不重写旧CMA1/RR1/C1/IT1停止。旧16项IT2访问日志缺口和被中断尝试的未提交访问状态均保留，不能由新日志补造。','',
        '累计活动上限10.5小时，预计门8.4小时，已由用户单独批准；没有把旧8小时/6.4小时停止改判通过。原模型、损失、权重、浮点、正则及数值门不变。','',
        '72个既有LR以及其原v1校正端点保持原字节/指纹，通过RR1匿名来源、精确delta及C1材料/原风险证书继承；不重标为v2新拟合。后续新校正使用RR1显式paired/anonymous目标能力。','',
        f'恢复合同：`{rel(OUT/"manifests/recovery-contract.json")}`；复用索引：`{rel(OUT/"compatibility/reuse-complete.json")}`。',
        f'已登记复用端点数：{reuse["endpoint_count"]}；恢复合同版本：{record.get("version","见合同")}。','',
        '原报告中的最多540个新LR是原始全轮上界，本轮已继承72项，故最多468次新业务LR拟合；合法零delta别名另列，不把复用端点计作新训练。',
        '实际新拟合数、角色状态、历史保全与最终累计活动以运行目录的任务封存、复用索引及最终账本为准。预算估计不是运行时间保证。','']
    original_text=path.read_text(encoding='utf-8').replace(
        '合同：`'+rel(OUT/'manifests/contract.json')+'`',
        '原科学合同：`'+rel(LEGACY/'manifests/contract.json')+'`')
    textfile(path,original_text+'\n'.join(extra))
    m=read(OUT/'report/complete.json');m.update(report_sha256=sha(path),
        recovery_contract=rel(OUT/'manifests/recovery-contract.json'),
        historical_access_audit_complete=False,old_stop_records_preserved=True)
    write(OUT/'report/complete.json',m)
    return path
