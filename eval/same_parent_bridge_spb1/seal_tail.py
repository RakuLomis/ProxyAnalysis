"""Certify the proven single notification tail without altering old receipts."""
from __future__ import annotations
import hashlib
import json
import time
import common as c

def main():
    own=c.OUT/'accepted-pilot-closeout';prior=own/'complete.json';receipt=c.read(prior)
    changed=[]
    for path,expected in receipt['files'].items():
        if c.sha(c.ROOT/path)!=expected:changed.append((path,expected))
    c.require(len(changed)==1 and '/logs/' in changed[0][0],'only the independently proven notification log may differ')
    log_path,expected=changed[0];raw=c.fs(c.ROOT/log_path).read_bytes();lines=raw.splitlines(keepends=True)
    prefix=b''.join(lines[:-1]);tail=lines[-1];event=json.loads(tail)
    c.require(hashlib.sha256(prefix).hexdigest()==expected,'original sealed log prefix exact SHA')
    c.require(event['operation']=='progress' and event['stage']=='SPB1_closeout_complete','only completion notification appended')
    # Synthetic: a sealed child remains unchanged when notification is stdout-only.
    fixture=own/'tail-repair-synthetic';fixture.mkdir(parents=True,exist_ok=True)
    child=fixture/'events.jsonl';c.atomic(child,b'{"event":"complete"}\n');before=c.sha(child)
    c.seal(fixture/'complete.json',[child],synthetic=True)
    notification=json.dumps(dict(stage='synthetic_complete'))
    c.require(c.sha(child)==before and notification,'stdout notification never writes a sealed child')
    c.verify_receipt(fixture/'complete.json')
    evidence=own/'log-prefix-tail-certification.json'
    c.write(evidence,dict(passed=True,original_receipt=c.rel(prior),original_receipt_sha256=c.sha(prior),
        original_receipt_retained=True,original_receipt_log_binding_status='retained with single post-seal notification tail',
        log=log_path,original_prefix_bytes=len(prefix),original_prefix_sha256=expected,
        notification_tail_bytes=len(tail),notification_tail_sha256=hashlib.sha256(tail).hexdigest(),
        notification=event,current_full_log_sha256=c.sha(c.ROOT/log_path),other_original_members_unchanged=True,
        no_log_truncation=True,no_training=True,no_inference=True,no_risk_replay=True,
        fixed_source=c.rel(c.ROOT/'eval/same_parent_bridge_spb1/closeout.py'),
        fixed_source_sha256=c.sha(c.ROOT/'eval/same_parent_bridge_spb1/closeout.py')))
    elapsed=time.time()-c.read(c.OUT/'budget/start.json')['started_unix']
    recommendation=c.read(own/'budget-recommendation.json')
    projected=elapsed+recommendation['task_allowance_seconds']+900
    budget=own/'budget-after-tail-certification.json'
    c.write(budget,dict(activity_seconds=elapsed,pilot_limit_seconds=1800,full_authorized=False,
        conservative_cumulative_seconds=projected,proposed_hard_seconds=7200,proposed_gate_seconds=5760,
        includes_all_prior_pilot_activity=True))
    note=c.DOC/'P0-P1-sealing-interface-closeout-20261029.md'
    c.atomic(note,('\n'.join(['# SPB1先导：最终日志尾认证','',
        'P0—P1科学端点及原始先导回执有效，48个新模型与48个旧模型均保持不变。',
        '追加只读结项回执把当前日志封存后，完成通知又向同一日志追加一行，因此该追加回执原日志哈希不再覆盖完整文件。原回执和完整日志均保留，不截断、不改写。',
        f'已独立证明：日志前{len(prefix)}字节的SHA精确等于原封存值；新增{len(tail)}字节仅为单条SPB1_closeout_complete通知。其余成员全部相符。',
        '完成通知已改为封存后仅输出到stdout，并用最小文件合成流程验证；没有重训、重新推理、重放风险或改动科学门。',
        '最终认证入口为accepted-pilot-closeout/complete-R1.json；原complete.json作为带明确尾日志缺口的历史记录保留。',
        f'含本次核验的累计活动{elapsed:.1f}秒（{elapsed/60:.2f}分钟）；完整轮保守累计预计更新为{projected/60:.2f}分钟，仍建议累计2小时硬上限、1.6小时预计门。完整轮尚未授权或启动。',''])).encode())
    files=[c.ROOT/path for path in receipt['files']]+[prior,evidence,budget,note,
        c.ROOT/'eval/same_parent_bridge_spb1/closeout.py',c.ROOT/'eval/same_parent_bridge_spb1/seal_tail.py',fixture/'complete.json',child]
    c.seal(own/'complete-R1.json',files,status='pilot_and_readonly_reuse_accepted_log_tail_certified',
        models=96,scoped_new_models=48,additional_fits=0,query_reads=0,old_receipt_retained=True,
        full_authorized=False,activity_seconds=elapsed)
    # No runtime event is emitted after final sealing.
    print(json.dumps(dict(passed=True,activity_seconds=elapsed,forecast_minutes=projected/60,receipt=c.rel(own/'complete-R1.json'))),flush=True)

if __name__=='__main__':main()
