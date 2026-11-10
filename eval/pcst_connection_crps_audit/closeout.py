"""Read-only numerical-source verification and RCA1 diagnosis from derived scores."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re

from eval.paired_conditional_spectral_transport_pcst1.verify_report import Reader
from . import runtime as rt


c = rt.c


def _source(scope, report, receipt, reader):
    root=c.ROOT / report['path']
    desc=scope['forecast']
    archived=c.auth_json(c.ROOT/desc['path'], desc['sha256'], 'original forecast metadata only')
    proof=c.read(reader.member(receipt, root.with_name('forecast-replay-proof.json')))
    c.require(proof['passed'] and proof['truth_decoded'] is False and proof['exact_replay']
              and proof['scope_id']==scope['scope_id'] and proof['role_id']==scope['role']['id']
              and proof['split']==scope['split'] and proof['old_forecast']==desc
              and proof['path']=='T' and proof['draws']==64 and proof['forecasts']==archived['forecasts']['T']
              and proof['train_scales_sha256']==archived['train_scales_sha256']
              and proof['generator_cache_key']==archived['generator_cache_key']
              and proof['K00_pool_sha256']==archived['K00_pool_sha256']
              and proof['members']==archived['members']['T'],
              'independent replay provenance and nine tensor hashes per scope')
    side=c.read(reader.member(receipt,root.with_name('diagnostics.json')))
    rec=c.read(reader.member(receipt,root.with_name('record.json')))
    c.require(side['scope_id']==rec['scope_id']==scope['scope_id']
              and rec['original_scope']==scope['complete'] and side['retained_raw_forecasts'] is False,
              'same split report, no retained raw forecasts')
    return proof,side,rec['stage_seconds']


def _records(attempt, full_sha):
    from .run import _audit

    reader=Reader()
    root=attempt/'final-results'
    done=root/'complete.json'
    desc=dict(path=c.rel(done),sha256=full_sha)
    complete=reader.receipt(desc)
    c.require(complete['phase']=='D2' and complete['experiment']=='PCST1-RCA1' and complete['scopes']==288
              and complete['no_new_training'], 'complete frozen 288-split panel')
    source=c.rel(rt.OUT/'preparation/p0-01/complete.json')
    p0=reader.receipt(dict(path=source,sha256=complete['files'][source]))
    prior=c.read(reader.member(p0,rt.OUT/'preparation/p0-01/inventory.json'))
    stage=reader.receipt(dict(path=c.rel(attempt/'source-complete.json'),
                              sha256=complete['files'][c.rel(attempt/'source-complete.json')]))
    c.require(stage['phase']=='D1-D3','execution source provenance')
    scopes={r['scope_id']:r for r in prior['scopes']}
    results=[]
    for sid,scope in scopes.items():
        c.guard()
        path=attempt/'scopes'/sid/'complete.json'
        expected=complete['files'][c.rel(path)]
        item=dict(path=c.rel(path),sha256=expected)
        receipt=reader.receipt(item)
        c.require(receipt['exact_replay'] and receipt['original_scores_replayed']
                  and receipt['scope_id']==sid,'every scope received engineering acceptance')
        results.append(_source(scope,item,receipt,reader))
    summary=c.read(reader.member(complete,root/'summary.json'))
    audit=c.read(reader.member(complete,root/'audit.json'))
    snapshot=reader.member(complete,root/'access-log.snapshot.jsonl')
    events=[json.loads(row) for row in c.fs(snapshot).read_text(encoding='utf8').splitlines()]
    independently_observed=_audit(events,[dict(scope_id=sid) for sid in scopes])
    c.require(summary['scopes']==len(results)==288 and summary['role_content_occurrences']==864
              and audit['access']['held_C_post_reads']==audit['access']['ordered_replay_barriers']==288
              and audit['access']['forbidden_reads']==0
              and independently_observed==audit['access'],'all replay and release events verified')
    return dict(reader=reader, source=desc, results=results, summary=summary, audit=audit)


def _examine(attempt, result):
    import numpy as np
    import pandas as pd
    from statistics import median

    findings=result['summary']['findings']
    proofs=[x[0] for x in result['results']]
    scales=[dict(scope_id=x[1]['scope_id'],deployment=x[1]['deployment'],scheme=x[1]['scheme'],**r)
            for x in result['results'] for r in x[1]['scales']]
    scores=[r for x in result['results'] for r in x[1]['old_score_replay']]
    largest=sorted((x for f in findings for x in f['top3']),key=lambda x:x['raw_std_pcst'],reverse=True)[:3]
    phases=defaultdict(list)
    for _,side,_ in result['results']:
        for arm,values in side['parent_spectra'].items():
            for name,array in values.items():
                phases[side['scheme'],arm,name].extend(array)
    spectral_replay=[dict(scheme=k[0],arm=k[1],metric=k[2],parents=len(v),mean=float(np.mean(v)))
                     for k,v in sorted(phases.items())]
    c.require(all(math.isfinite(row['original_scale']) and row['original_scale']>0 for row in scales),
              'finite positive original scale')
    key=[r for r in scales if any(z['scope_id']==r['scope_id'] for z in largest)
         and r['space']=='raw' and r['axis']=='W_up']
    max_drift={name:max(r[name] for r in scores) for name in ('raw_abs_error','std_abs_error',
                  'direct_raw_max_abs_error','direct_latent_max_abs_error','direct_hard_max_abs_error')}
    geometry=[]
    for item in findings:
        arm=item['raw_standardized']
        geometry.append(dict(scheme=item['scheme'],pcst_raw_std=arm['P']['mean'],k00_raw_std=arm['K00']['mean'],
                    pcst_raw_std_connection_median=arm['P']['median'],
                    k00_raw_std_connection_median=arm['K00']['median'],
                    worse_connection_mass=arm['delta']['positive_mass'],
                    leading_standardized_coordinates=item['leading_standardized_coordinates'],
                    top3_share=item['top3_share'],omit_same3=item['omit_same3'],
                    latent_excess=item['latent_excess'],differential_decode=item['differential_decode'],
                    hard_encoded_excess=item['decoded_excess']))
    timing=Counter()
    for _,_,row in result['results']:
        timing.update(row)
    raw_table=next(item for item in result['summary']['output_files']
                   if item['path'].endswith('/raw-coordinate-crps.parquet'))
    raw_excess = pd.read_parquet(c.checked(c.ROOT/raw_table['path'],raw_table['sha256'],
                                           'sealed raw coordinate aggregates only'))
    coordinate_contributions={}
    for g in geometry:
        rows=raw_excess.loc[(raw_excess['scheme']==g['scheme']) & (raw_excess['group_type']=='all')
                           & (raw_excess['metric']=='raw_crps_std') & (raw_excess['arm']=='PCST-P_minus_K00P')]
        by_axis=dict(zip(rows['coordinate'],rows['mean']))
        c.require(len(by_axis)==12 and math.isclose(sum(by_axis.values())/12,
                  g['pcst_raw_std']-g['k00_raw_std'],rel_tol=1e-10,abs_tol=1e-10),
                  'physical coordinate contributions reproduce the same score difference')
        positive=sum(max(0.,value) for value in by_axis.values())
        coordinate_contributions[g['scheme']]=[
            dict(coordinate=k, paired_mean_excess=float(v), share_positive_excess=float(max(0.,v)/positive))
            for k,v in sorted(by_axis.items(),key=lambda x:x[1],reverse=True)] if positive else []
    by_scope={side['scope_id']: side for _,side,_ in result['results']}
    extreme_atoms=[]
    for case in largest:
        side=by_scope[case['scope_id']]
        ids=[int(k) for k,val in side['content'].items() if val['content']==case['content']]
        c.require(len(ids)==1,'same hashed held content within each extreme scope')
        desc=side['derived_scores']
        scores_path=c.checked(c.ROOT/desc['path'],desc['sha256'],'sealed derived extreme-score arrays only')
        with np.load(scores_path,allow_pickle=False) as z:
            ix=np.flatnonzero(z['content']==ids[0])
            c.require(len(ix)>0,'nonempty scored extreme content')
            top=ix[z['PCST-P__raw_crps_std'][ix,0].argmax()]
            extreme_atoms.append(dict(scope_id=case['scope_id'],content=case['content'],
                max_predicted_W_up=float(z['PCST-P__raw_prediction_max'][top,0]),
                signed_W_up_median_error=float(z['PCST-P__raw_signed_median_error'][top,0]),
                W_up_CRPScore=float(z['PCST-P__raw_crps'][top,0]),
                W_up_absolute_component=float(z['PCST-P__raw_absolute'][top,0]),
                W_up_spread_component=float(z['PCST-P__raw_spread'][top,0]),
                above_training_max_draw_fraction=float(z['PCST-P__raw_above_train_max_probability'][top,0])))
    top_branches={}
    for scheme in ('LOBO','MIX'):
        candidates=[]
        for proof,side,_ in result['results']:
            if side['scheme']!=scheme:
                continue
            for row in side['exponent_audit']:
                if row['arm']=='PCST-P':
                    candidates.append(dict(row,scope_id=side['scope_id'],deployment=side['deployment']))
        top_branches[scheme]=sorted(candidates,key=lambda r:r['exp_max'],reverse=True)[:6]
    scale_issues=[r for r in scales if (not r['independent_scale_close']
                   or r['original_fallback'] != r['stable_fallback'])]
    return dict(geometry=geometry, replay_maximum=max_drift, scale_rows=len(scales),
                scale_issues=scale_issues, most_extreme_W_up_training_scales=key, largest=largest,
                scope_count=len(proofs), legacy_pool_reconstructions=sum(v['K00_C9_rebuilt'] for v in proofs),
                pcst_pair_restorations=sum(v['PCST_C9_restored'] for v in proofs),
                sum_split_stage_seconds=dict(timing), median_split_seconds=median(x[2]['total'] for x in result['results']),
                largest_exp_values=top_branches, extreme_atoms=extreme_atoms,
                coordinate_contributions=coordinate_contributions, independent_frequency_joint=spectral_replay)


def run(name, full_sha):
    rt.bind()
    c.require(re.fullmatch(r'a1-\d\d',name),'exact RCA1 attempt identifier')
    attempt=rt.OUT/'execution'/name
    out=attempt/'independent-closeout'
    c.fs(out).mkdir(exist_ok=False)
    clock=rt.Clock(out)
    result=_records(attempt,full_sha)
    diagnostic=_examine(attempt,result)
    geom=diagnostic['geometry']
    hard_gap=all(v['hard_encoded_excess']>0 and v['differential_decode']>0 for v in geom)
    latent_gap=all(v['latent_excess']>0 for v in geom)
    if diagnostic['scale_issues']:
        finding='review_scale_differences_before_method_selection'
    elif hard_gap and all(v['latent_excess']<=0 for v in geom):
        finding='prioritize_hard_output_alignment_in_separate_contract'
    elif latent_gap and all(v['latent_excess'] >= v['differential_decode'] for v in geom):
        finding='prioritize_paired_numeric_loss_in_separate_contract'
    else:
        finding='mixed_or_path_dependent_evidence_review_coordinate_ledger'
    clock.closing=True
    body=dict(passed=True,experiment='PCST1-RCA1', finding=finding, diagnosis=diagnostic,
              original_diagnosis=result['source'], diagnostic_scope_only=True,
              new_method_authorized=False, original_numeric_payload_decodes=0,
              derived_aggregate_reads=1, derived_score_array_reads=len(diagnostic['extreme_atoms']),
              activity_seconds=clock.activity())
    decision=out/'decision.json'
    c.immutable(decision,body)
    summary=result['summary']
    lines=['# PCST1-RCA1 独立结项与下一轮选择依据','',
           f"逐切分核验通过，覆盖 {summary['scopes']} 个 T 切分、{summary['roles']} 个角色、"
           f"{summary['distinct_contents']} 个内容和 {summary['distinct_paired_visits']} 次配对访问。"
           f" 共复核 {len(result['reader'].receipts)} 份收据与 {len(result['reader'].files)} 个哈希成员。",'',
           '## 逐连接误差与解码差','',
           '| 留出 | 标准化 CRPS P／K00 | 加权连接中位数 P／K00 | P 较差的连接质量 | 解码前差 | 解码变化差 | 硬重编码差 |',
           '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in geom:
        lines.append(f"| {row['scheme']} | {row['pcst_raw_std']:.6f} / {row['k00_raw_std']:.6f} | "
                     f"{row['pcst_raw_std_connection_median']:.6f} / {row['k00_raw_std_connection_median']:.6f} | "
                     f"{row['worse_connection_mass']:.2%} | {row['latent_excess']:+.6f} | "
                     f"{row['differential_decode']:+.6f} | {row['hard_encoded_excess']:+.6f} |")
    lines += ['', f"- C9 独立尺度核对共 {diagnostic['scale_rows']} 项，需复查 {len(diagnostic['scale_issues'])} 项。",
              f"- 冻结模型恢复 {diagnostic['pcst_pair_restorations']} 个 P／Perm 作用域，"
              f"K00 数值重建 {diagnostic['legacy_pool_reconstructions']} 次。新候选和分类器拟合均为零。",
              f"- 原评分重汇总的最大 raw/std 误差分别为 {diagnostic['replay_maximum']['raw_abs_error']:.3g} "
              f"和 {diagnostic['replay_maximum']['std_abs_error']:.3g}。",'',
              '## 物理坐标与尾部','']
    for row in geom:
        top=diagnostic['coordinate_contributions'][row['scheme']][:3]
        axes='、'.join(f"{a['coordinate']} {a['share_positive_excess']:.1%}" for a in top)
        trimmed=row['omit_same3']
        lines.append(f"- {row['scheme']} 的正超额份额前三项为 {axes}。最高三个角色×内容"
                     f"单元占 P 总分 {row['top3_share']:.1%}。对两臂同时去除这些单元后，"
                     f"标准化均值为 P {trimmed['P']:.6f}、K00 {trimmed['K00']:.6f}。")
    by_scope={row['scope_id']:row for row in diagnostic['most_extreme_W_up_training_scales']}
    lines+=['', '| 最大三个内容单元中的 W_up 极端连接 | 最大预测字节 | 中位预测减真值（字节） | C9 最大字节 | C9 原分母 |',
              '| --- | ---: | ---: | ---: | ---: |']
    for i,row in enumerate(diagnostic['extreme_atoms'],1):
        scale=by_scope[row['scope_id']]
        lines.append(f"| {i} | {row['max_predicted_W_up']:,.0f} | "
                     f"{row['signed_W_up_median_error']:,.0f} | {scale['train_max']:,.0f} | "
                     f"{scale['original_scale']:,.3f} |")
    lines+=['', '前表保留角色内连接身份与冻结生成范围。绝对误差、散布扣减、输出上界和分支同现可由派生账本复核。','',
             '## 独立频率与诊断指向','',
             '| 留出 | K00 硬联合谱 MSE | PCST-P 硬联合谱 MSE |',
             '| --- | ---: | ---: |']
    phase={(r['scheme'],r['arm']):r['mean'] for r in diagnostic['independent_frequency_joint']
           if r['metric']=='hard_joint_cf_mse'}
    for regime in ('LOBO','MIX'):
        lines.append(f"| {regime} | {phase[regime,'K00P']:.6f} | {phase[regime,'PCST-P']:.6f} |")
    lines+=['']
    readings={
        'review_scale_differences_before_method_selection':'先查尺度差异，再选择生成器改动。',
        'prioritize_hard_output_alignment_in_separate_contract':
            '两种留出在共同编码坐标均显示，硬解码变化把解码前的 PCST 优势转成劣势。下一合同优先检验硬输出与拟合目标的对齐。具体应依据原物理坐标和分支账本选择一个输出修改。仅增加连续编码 CRPS 的理由较弱。',
        'prioritize_paired_numeric_loss_in_separate_contract':
            '共同编码坐标中的差距主要在解码前已有。下一合同优先检验谱目标加配对数值分布评分。',
        'mixed_or_path_dependent_evidence_review_coordinate_ledger':
            '共同编码坐标的贡献随留出或坐标变化。先按逐坐标账本定位，避免将多个改动合并。'}
    lines += [readings[finding],'',
              '这里的加法恒等式只解释共同编码评分，原物理量和单个算子的因果贡献分别判断。实际 H 与 query 继续封存。','',
              '## 工程计时','',
              f"单切分中位 {diagnostic['median_split_seconds']:.3f} 秒，独立结项时累计 {clock.activity()/60:.2f} 分钟。",'']
    path=rt.DOC/f'RCA1-independent-closeout-{name}-20261106.md'
    c.require(not c.fs(path).exists(),'immutable independent analysis destination')
    c.atomic(path,'\n'.join(lines).encode('utf8'))
    seal=out/'complete.json'
    log=out/'access-log.snapshot.jsonl'
    clock.snapshot_log(log)
    c.seal(seal,[decision,path,Path(__file__),log,c.ROOT/result['source']['path']],
           experiment='PCST1-RCA1',phase='D3-independent-closeout',scopes=288,
           activity_seconds=clock.activity(),report=c.descriptor(path),finding=finding)
    c.verify_receipt(seal)
    clock.checkpoint('D3-completed',complete=c.descriptor(seal),report=c.descriptor(path))
    complete=rt.OUT/'complete.json'
    c.seal(complete,[seal,c.ROOT/result['source']['path'],rt.OUT/'preparation/p0-01/complete.json'],
           experiment='PCST1-RCA1',completed=True,phase='D3-completed',scopes=288,
           new_PCST_or_classifier_fits=0,activity_seconds=clock.activity(),
           decision=c.descriptor(decision),report=c.descriptor(path))
    c.verify_receipt(complete)
    c.progress('RCA1-D3-completed',finding=finding,activity_seconds=clock.activity(),
               complete=c.descriptor(complete),report=c.descriptor(path))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--attempt',default='a1-01')
    parser.add_argument('--full-sha',required=True)
    args=parser.parse_args()
    c.require(re.fullmatch(r'[0-9a-f]{64}',args.full_sha),'explicit D2 digest')
    run(args.attempt,args.full_sha)


if __name__=='__main__':
    main()
