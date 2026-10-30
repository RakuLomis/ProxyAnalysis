"""Display-only H1 report revision from already sealed derived records.

No torch, model loading, raw inputs, inference, scoring or bootstrap. The
original report and complete receipt remain byte-for-byte unchanged.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import statistics as std_statistics
import time

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def execute(root,expected):
    root=Path(root).resolve();out=root/'outputs/mean-aligned-mixture-mpb1-h1/run-01/full'
    marker=out/'complete.json';assert digest(marker)==expected,'accepted full receipt digest'
    parent=json.loads(marker.read_text(encoding='utf-8-sig'));assert parent['passed'] and parent['status']=='complete'
    for key,h in parent['files'].items():assert digest(root/key)==h,('changed sealed member',key)
    def member(name):
        p=out/name;key=p.relative_to(root).as_posix();assert key in parent['files']
        return json.loads(p.read_text(encoding='utf-8-sig'))
    completion=member('completion.json');replay=member('legacy-score-replay.json');norms=member('training-weight-norms.json')
    source=root/completion['report'];assert source.relative_to(root).as_posix() in parent['files']
    original=source.read_text(encoding='utf-8');text=original
    old='不能据此声称已可靠超过历史P-small；相对S或RR的正结果应独立保留。'
    new='本轮未可靠超过历史P-small；相对S和RR仅为点估计较高，校正区间均跨零，不能称为本轮正式显著正结果。上一轮源内正结果独立保留，不能替代这里的完整H裁决。'
    assert text.count(old)==1;text=text.replace(old,new)
    start=text.index('## 12. 历史管线重放与独立统计核验')
    stop=text.index('## 13. 训练侧诊断',start)
    section=text[start:stop]
    placeholder='本项尚未出现在传入汇总或已认证派生表中；报告不临时重算。'
    assert section.count(placeholder)==1
    rows=['以下直接展示已封存的`legacy-score-replay.json`，不重评分。两条历史管线的11项指标全部重放通过。','',
          '| 历史管线 | 指标 | 原聚合值 | 本轮值 | 绝对误差 |','| --- | --- | ---: | ---: | ---: |']
    for item in replay['comparisons']:
        rows.append('| {arm} | {metric} | {expected:.15g} | {actual:.15g} | {absolute_error:.3g} |'.format(**item))
    section=section.replace(placeholder,'\n'.join(rows));text=text[:start]+section+text[stop:]
    start=text.index('## 13. 训练侧诊断');stop=text.index('## 14. 计时、预算和CUDA',start)
    section=text[start:stop]
    table_start=section.index('| 方法 |\n| --- |\n')
    table_end=section.index('\n\n',table_start)
    rows=['以下为60角色的权重平方范数等权平均；原逐角色宽表保存在`full/training-weight-norms.json`。L2先按各角色实际t计算，再平均；这些量仅作训练侧描述。','',
          '| 方法 | H96平方范数 | T11平方范数 | Q60-POS平方范数 | 实际L2均值 |',
          '| --- | ---: | ---: | ---: | ---: |']
    arms=('F-P','F-RR','F-G','S-4','L-P-4','S-legacy','L-P-legacy')
    for arm in arms:
        values=[r for r in norms if r['arm']==arm];assert len(values)==60
        means={k:sum(float(r[k]) for r in values)/60 for k in ('H96','T11','Q60-POS')}
        reg=sum(.0005*(1+float(r['t']))*sum(float(r[k]) for k in means) for r in values)/60
        rows.append(f"| {arm} | {means['H96']:.8f} | {means['T11']:.8f} | {means['Q60-POS']:.8f} | {reg:.8f} |")
    section=section[:table_start]+'\n'.join(rows)+section[table_end:]
    text=text[:start]+section+text[stop:]
    notice=('> 展示修订r1：原报告及完整科学封存保留。本版只澄清点估计／显著性的措辞，补列已经封存的历史重放及权重范数；'
            '未重训、重新推理、评分或bootstrap。所有业务结果与原版一致。\n\n')
    first=text.index('\n')+1;text=text[:first]+'\n'+notice+text[first:]
    target=source.with_name('full-outer-H-complete-report-r1.md')
    assert not target.exists();target.write_text(text,encoding='utf-8')
    assert digest(source)==parent['files'][source.relative_to(root).as_posix()]
    start=json.loads((out/'budget/start.json').read_text(encoding='utf-8-sig'))
    activity=start['inherited_activity_seconds']+time.time()-start['started_unix']
    receipt=dict(passed=True,display_only=True,parent_complete_sha256=expected,
        original_report=source.relative_to(root).as_posix(),original_report_sha256=digest(source),
        files={p.relative_to(root).as_posix():digest(p) for p in (target,out/'legacy-score-replay.json',out/'training-weight-norms.json')},
        corrected_fields=['non_significant_positive_point_estimate_wording','historical_aggregate_replay_display','wide_weight_norms_display'],
        retraining=False,reinference=False,rescoring=False,new_bootstrap=False,
        cumulative_activity_seconds=activity,hard_seconds=7200,gate_seconds=5760)
    assert activity<7200
    done=out/'report-revision-r1-complete.json';assert not done.exists()
    done.write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,report=str(target),receipt=str(done),activity_seconds=activity),ensure_ascii=False))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',required=True);parser.add_argument('--parent-sha256',required=True)
    args=parser.parse_args();execute(args.root,args.parent_sha256)
