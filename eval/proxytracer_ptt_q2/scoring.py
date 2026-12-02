"""Frozen local-module scoring and matched historical STAT178-LR comparison."""
from pathlib import Path
import json,os
import numpy as np
from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.pipeline import PipelineState,_checked
from eval.proxytracer_baseline.selection import metrics


def _rows_metrics(rows,scope,byid):
    ids=[r['session_id'] for r in rows]
    c.require(ids and len(ids)==len(set(ids)),'unique scored visits')
    labels=[scope['classes'].index(byid[sid]['content_id' if scope['label']=='url' else 'domain']) for sid in ids]
    p=np.asarray([r['probabilities'] for r in rows],dtype=np.float64)
    logits=np.asarray([r['logits'] for r in rows],dtype=np.float64)
    out=metrics(p,labels,len(scope['classes']),logits=logits)
    out['Brier']=float(np.square(p-np.eye(len(scope['classes']))[labels]).sum(1).mean())
    cm=np.asarray(out['confusion'],dtype=np.int64);den=cm.sum(0)+cm.sum(1)
    out['per_class']=[dict(label=label,support=int(cm[j].sum()),
        F1=float(2*cm[j,j]/den[j]) if den[j] else 0.) for j,label in enumerate(scope['classes'])]
    out['labels']=labels
    return out


def score_module(book,scope,prediction_rows,clock,module_home,*,pipeline_state):
    c.require(type(pipeline_state) is PipelineState,'actual authenticated local pipeline')
    barrier=pipeline_state.authorize('test_labels')
    config=pipeline_state.contract['configuration']
    c.require(scope['id'] in config.get('scope_ids',[config.get('scope_id')]),'same score module barrier')
    rows=list(prediction_rows);byid={r['session_id']:r for r in book['visits']}
    c.require(len(rows)==30 and {r['session_id'] for r in rows}==set(scope['test']),'complete30 local test predictions')
    c.require(not set(scope['test'])&set(scope['train']),'independent test parents')
    clock.event('authorized_module_test_label_score',scope=scope['id'],rows=30,prediction_seal=barrier['seal'])
    source=c.read(c.OUT/'p0/baseline-source.json')
    complete=c.read(_checked(source['complete'],clock.guard),source['complete']['sha256'])
    seal=c.read(_checked(source['prediction_seal'],clock.guard),source['prediction_seal']['sha256'])
    c.require(complete['evaluation']['predictions']==source['prediction_seal'] and
              seal['predictions']==source['predictions'] and seal['models']==source['models'],
              'same certified historical prediction chain')
    old=c.read(_checked(source['predictions'],clock.guard),source['predictions']['sha256'])
    if isinstance(old,dict):old=old['rows']
    selected=[r for r in old if r['scope']==scope['id'] and r['representation']==source['representation']
              and r['arm']==source['arm'] and r['seed'] is None]
    c.require(len(selected)==30 and {r['session_id'] for r in selected}==set(scope['test']),
              'same exact historical STAT178-LR test visits')
    byold={r['session_id']:r for r in selected}
    selected=[byold[r['session_id']] for r in rows]
    own=_rows_metrics(rows,scope,byid);base=_rows_metrics(selected,scope,byid)
    flips=[]
    for i,(r,b) in enumerate(zip(rows,selected)):
        truth=own['labels'][i];pred=int(np.argmax(r['probabilities']));oldpred=int(np.argmax(b['probabilities']))
        flips.append(dict(session_id=r['session_id'],content_id=byid[r['session_id']]['content_id'],
            truth=truth,prediction=pred,reference_prediction=oldpred,
            correct=pred==truth,reference_correct=oldpred==truth,
            repaired=pred==truth and oldpred!=truth,new_error=pred!=truth and oldpred==truth,
            confidence=float(max(r['probabilities'])),reference_confidence=float(max(b['probabilities'])),
            target_probability=float(r['probabilities'][truth]),reference_target_probability=float(b['probabilities'][truth])))
    q1source=c.read(c.OUT/'p0/q1-source.json')
    q1complete=c.read(_checked(q1source['modules'][scope['task']],clock.guard),q1source['modules'][scope['task']]['sha256'])
    q1pred=c.read(_checked(q1complete['prediction'],clock.guard),q1complete['prediction']['sha256'])
    c.require(q1pred['classes']==scope['classes'] and {r['session_id'] for r in q1pred['rows']}==set(scope['test']),'matched Q1 supervised predictions')
    q1by={r['session_id']:r for r in q1pred['rows']};q1rows=[q1by[r['session_id']] for r in rows]
    q1metrics=_rows_metrics(q1rows,scope,byid);q1flips=[]
    for i,(r,b) in enumerate(zip(rows,q1rows)):
        truth=own['labels'][i];pred=int(np.argmax(r['probabilities']));oldpred=int(np.argmax(b['probabilities']))
        q1flips.append(dict(session_id=r['session_id'],content_id=byid[r['session_id']]['content_id'],truth=truth,prediction=pred,reference_prediction=oldpred,correct=pred==truth,reference_correct=oldpred==truth,repaired=pred==truth and oldpred!=truth,new_error=pred!=truth and oldpred==truth,confidence=float(max(r['probabilities'])),reference_confidence=float(max(b['probabilities']))))
    q1metrics.pop('labels');own.pop('labels');base.pop('labels')
    result=dict(passed=True,experiment='PTT-Q2',scope=scope['id'],classes=scope['classes'],
        task=scope['task'],physical_test_visits=30,selection_seed=20261112,final_seed=20261113,
        Full_P=own,STAT178_LR=base,Q1_Full_SUP=q1metrics,q1_source=q1source,
        delta_vs_Q1={k:float(own[k]-q1metrics[k]) for k in ('macro_F1','accuracy','CE','Brier')},
        flips_vs_Q1=q1flips,repaired_vs_Q1=sum(r['repaired'] for r in q1flips),new_errors_vs_Q1=sum(r['new_error'] for r in q1flips),
        delta={k:float(own[k]-base[k]) for k in ('macro_F1','accuracy','CE','Brier')},
        repaired=sum(r['repaired'] for r in flips),new_errors=sum(r['new_error'] for r in flips),
        flips=flips,matched_baseline=source,predictions_barrier=barrier,
        interpretation='single-deployment, single-outer-repeat, single-final-seed local capability evaluation; not complete40-role evidence',
        graph_causal_contribution_established=False,statistical_significance_claim=False,
        pretrained_models_used=True,training_pre_authorized=True,test_pre_values_read=0,activity_seconds=clock.activity())
    target=Path(module_home)/'evaluation/summary.json'
    if c.fs(target).exists():
        old_result=c.read(target)
        stable=lambda value:{k:v for k,v in value.items() if k!='activity_seconds'}
        c.require(stable(old_result)==stable(result),'existing score equals independently recomputed sealed-prediction result')
        score_ref=c.desc(target)
        clock.event('deterministic_score_replay_verified',scope=scope['id'],artifact=score_ref,prediction_seal=barrier['seal'])
        result=old_result
    else:score_ref=c.put(target,result)
    pipeline_state.seal_score(score_ref)
    clock.seal_events()
    return dict(result,summary_ref=score_ref)


def render_report(module_home,summary,*,selection=None,train_metrics=None):
    home=Path(module_home);task=summary['task'];a=summary['Full_P'];b=summary['STAT178_LR'];d=summary['delta']
    text=f'''# PTT-Q2：VLESS {task}局部能力结果

本模块完成pre/post配对预训练、post微调、三内折选择和post-only单外折评价。测试为30次独立访问；不是完整40角色结果。

| 管线 | macro-F1 | accuracy | CE | Brier |
|---|---:|---:|---:|---:|
| Full-P | {a['macro_F1']:.4%} | {a['accuracy']:.4%} | {a['CE']:.6f} | {a['Brier']:.6f} |
| 匹配STAT178-LR | {b['macro_F1']:.4%} | {b['accuracy']:.4%} | {b['CE']:.6f} | {b['Brier']:.6f} |
| 差值 | {d['macro_F1']*100:+.3f}pp | {d['accuracy']*100:+.3f}pp | {d['CE']:+.6f} | {d['Brier']:+.6f} |

相对STAT178-LR修复{summary['repaired']}次、新增{summary['new_errors']}次错误；相对Q1纯post修复{summary['repaired_vs_Q1']}次、新增{summary['new_errors_vs_Q1']}次。输入表示不同，差异不能单独归因GAT；未进行显著性声明。

'''
    q=summary['Q1_Full_SUP'];d=summary['delta_vs_Q1']
    text+=f"匹配Q1 Full-SUP：macro-F1={q['macro_F1']:.4%}，accuracy={q['accuracy']:.4%}，CE={q['CE']:.6f}，Brier={q['Brier']:.6f}。Q2-Q1 macro-F1={d['macro_F1']*100:+.3f}pp。此比较包含预训练阶段变化，不独立归因精确配对身份。\n\n"
    if selection is not None:text+='选择与OOF：\n\n```json\n'+json.dumps(selection,ensure_ascii=False,indent=2)+'\n```\n\n'
    if train_metrics is not None:text+='最终训练集eval诊断：\n\n```json\n'+json.dumps(train_metrics,ensure_ascii=False,indent=2)+'\n```\n\n'
    text+='混淆矩阵、逐访问置信度和全部错误翻转见同目录summary.json。学习曲线为progress日志中每步在线训练CE，不将其当作固定参数的整训练集风险。\n'
    path=home/'evaluation/report.md';c.fs(path.parent).mkdir(parents=True,exist_ok=True)
    if c.fs(path).exists():
        c.require(c.fs(path).read_text(encoding='utf8')==text,'immutable report matches deterministic rendering')
    else:
        with c.fs(path).open('x',encoding='utf8') as f:f.write(text);f.flush();os.fsync(f.fileno())
    return c.desc(path)
