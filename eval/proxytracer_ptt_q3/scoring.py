"""Score two sealed visit-head predictions against immutable Q1/Q2/LR references."""
from pathlib import Path
import numpy as np
from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.pipeline import PipelineState,_checked
from eval.proxytracer_ptt_q1.scoring import _rows_metrics


def read_ref(ref,guard=lambda:None):return c.read(_checked(ref,guard),ref['sha256'])


def differences(rows,reference,scope,byid):
    old={r['session_id']:r for r in reference};result=[]
    for row in rows:
        sid=row['session_id'];b=old[sid]
        truth=scope['classes'].index(byid[sid]['content_id' if scope['label']=='url' else 'domain'])
        pred=int(np.argmax(row['probabilities']));previous=int(np.argmax(b['probabilities']))
        result.append(dict(session_id=sid,content_id=byid[sid]['content_id'],truth=truth,
            prediction=pred,reference_prediction=previous,correct=pred==truth,reference_correct=previous==truth,
            repaired=pred==truth and previous!=truth,new_error=pred!=truth and previous==truth,
            confidence=max(row['probabilities']),reference_confidence=max(b['probabilities'])))
    return dict(repaired=sum(r['repaired'] for r in result),new_errors=sum(r['new_error'] for r in result),rows=result)


def score_module(book,scope,blocks,clock,home,*,pipeline_state):
    c.require(type(pipeline_state) is PipelineState,'actual complete Q3 pipeline')
    barrier=pipeline_state.authorize('test_labels')
    c.require(set(blocks)=={'SV','PV'},'both new predictions sealed before labels')
    byid={r['session_id']:r for r in book['visits']};allrows={}
    for method,block in blocks.items():
        c.require(block['scope']==scope['id'] and block['classes']==scope['classes'] and
                  len(block['rows'])==30 and {r['session_id'] for r in block['rows']}==set(scope['test']),
                  'complete exact Q3 held-out prediction roster')
        allrows[method]=block['rows']
    old_source=c.read(c.OUT/'p0/old-results.json')
    for method,name in [('SL','Q1'),('PL','Q2')]:
        old=read_ref(old_source[name]['modules'][scope['task']],clock.guard)
        pred=read_ref(old['prediction'],clock.guard)
        c.require(pred['classes']==scope['classes'] and {r['session_id'] for r in pred['rows']}==set(scope['test']),
                  'matched old prediction coordinates and visits')
        allrows[method]=pred['rows']
    base=c.read(c.OUT/'p0/baseline-source.json')
    sealed=read_ref(base['prediction_seal'],clock.guard)
    c.require(sealed['predictions']==base['predictions'] and sealed['models']==base['models'],'historical LR source chain')
    saved=read_ref(base['predictions'],clock.guard);saved=saved['rows'] if isinstance(saved,dict) else saved
    matched=[r for r in saved if r['scope']==scope['id'] and r['representation']==base['representation']
             and r['arm']==base['arm'] and r['seed'] is None]
    c.require(len(matched)==30 and {r['session_id'] for r in matched}==set(scope['test']),'exact matched STAT178-LR')
    allrows['STAT178_LR']=matched
    measured={}
    for key,rows in allrows.items():
        value=_rows_metrics(rows,scope,byid);value.pop('labels');measured[key]=value
    comps={}
    for left,right in [('PV','PL'),('PV','SV'),('SV','SL'),('PV','STAT178_LR')]:
        comps[left+'-'+right]=dict(delta={k:measured[left][k]-measured[right][k]
              for k in ['macro_F1','accuracy','CE','Brier']},**differences(allrows[left],allrows[right],scope,byid))
    interaction={k:(measured['PV'][k]-measured['PL'][k])-(measured['SV'][k]-measured['SL'][k])
                 for k in ['macro_F1','accuracy','CE','Brier']}
    clock.event('q3_authorized_test_label_score',scope=scope['id'],models=['SV','PV'],rows=30,predictions_seal=barrier)
    value=dict(passed=True,experiment='PTT-Q3',scope=scope['id'],classes=scope['classes'],task=scope['task'],
        methods=measured,comparisons=comps,readout_response_interaction=interaction,prediction_barrier=barrier,
        physical_test_visits=30,new_logical_predictions=60,old_results=old_source,statistical_significance_claim=False,
        actual_test_pre_reads=0,exact_pair_identity_contribution_established=False,activity_seconds=clock.activity())
    target=Path(home)/'evaluation/summary.json'
    if c.fs(target).exists():
        old=c.read(target)
        c.require({k:v for k,v in old.items() if k!='activity_seconds'}==
                  {k:v for k,v in value.items() if k!='activity_seconds'},'same immutable Q3 score')
        return c.desc(target)
    return c.put(target,value)


def render_report(home,summary,selections,train_metrics):
    rows=[]
    for key in ['SL','PL','SV','PV','STAT178_LR']:
        v=summary['methods'][key]
        rows.append(f"| {key} | {v['macro_F1']:.4%} | {v['accuracy']:.4%} | {v['CE']:.6f} | {v['Brier']:.6f} |")
    text=f"# PTT-Q3 {summary['task']}访问级结构对照\n\n同VLESS30个测试访问，训练／推理一致的访问级分类头；配对A按原身份复用。\n\n"
    text+='| 方法 | 宏F1 | Accuracy | CE | Brier |\n|---|---:|---:|---:|---:|\n'+'\n'.join(rows)
    text+='\n\nSL/PL为Q1/Q2旧逐包分类后汇聚，SV/PV为新访问级头。两个程序保留各自原B候选，不称相同FLOPs。单外折、单seed；未证明精确身份独立增量。混淆、翻转和完整选择见封存JSON。\n'
    path=Path(home)/'evaluation/report.md';c.fs(path.parent).mkdir(parents=True,exist_ok=True)
    if c.fs(path).exists():c.require(c.fs(path).read_text(encoding='utf-8')==text,'same immutable report')
    else:
        with c.fs(path).open('x',encoding='utf-8') as f:f.write(text)
    return c.desc(path)
