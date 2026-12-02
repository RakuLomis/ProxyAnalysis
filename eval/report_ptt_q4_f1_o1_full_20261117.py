"""Frozen O1 report, byte/metadata audit and posthoc post-stat diagnostics.

No Torch import, model/tensor loading, training or neural inference. The input
diagnostic reads only the registered training-post90 and sealed test-post30.
"""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from collections import Counter
import hashlib,json,math,statistics,os
import numpy as np
from eval.proxytracer_baseline import features

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/o1/full/run-01'
DOC=ROOT/'docs/proxytracer-ptt-full'
REPORT=DOC/'Q4-F1-O1-full-results-report-20261117.md'
ANALYSIS_START='2026-11-17T01:13:56+00:00'
METHODS=('JS','JP','LR');SHORT=['Bing','MDN','GitHub','Wikipedia','YouTube']


def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
def ref(p):return dict(path=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def checked(v,decode=True):
    assert set(v)=={'path','sha256'}
    p=ROOT/v['path'];assert ref(p)==v,p
    return read(p) if decode else p
def put(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:
        f.write((json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode());f.flush();os.fsync(f.fileno())
    return ref(p)
def pct(v):return f'{100*v:.4f}%'
def pp(v):return f'{100*v:+.4f}'
def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+''.join('| '+' | '.join(map(str,r))+' |\n' for r in rows)
def cm_table(cm):return table(['真类／预测']+SHORT,[[name]+row for name,row in zip(SHORT,cm)])
def centered(v):
    x=np.asarray(v,dtype=np.float64);return x-x.mean()


def replay_metrics(rows,classes,byid):
    cm=np.zeros((5,5),dtype=np.int64);ce=brier=0.
    for r in rows:
        truth=classes.index(byid[r['session_id']]['domain']);z=np.asarray(r['logits']);p=np.asarray(r['probabilities']);k=int(z.argmax())
        cm[truth,k]+=1;ce+=float(z.max()+np.log(np.exp(z-z.max()).sum())-z[truth])
        brier+=float(sum((p[j]-float(j==truth))**2 for j in range(5)))
        q=np.exp(z-z.max());q/=q.sum();assert np.max(np.abs(q-p))<1e-12
    diag=cm.diagonal();den=cm.sum(0)+cm.sum(1)
    return dict(confusion=cm.tolist(),macro_F1=float(np.divide(2*diag,den,out=np.zeros(5),where=den>0).mean()),
        accuracy=float(diag.sum()/len(rows)),balanced_accuracy=float((diag/cm.sum(1)).mean()),CE=ce/len(rows),Brier=brier/len(rows))


def input_diagnostic(p0,role,coordinate,book,predictions,classes):
    cache=checked(p0['files']['caches']);scale=checked(coordinate['files']['stat_scale'])
    train=[];references=[]
    for sid in role['expected_train_ids']:
        item=cache['stat_authority']['certificates'][sid+'.post'];cert=item['certificate']
        raw=checked(cert['raw']);assert raw['session_id']==sid and raw['side']=='post'
        train.append(raw['raw178']);references.append(cert['raw'])
    test=[]
    for sid in role['test_ids']:
        cert=read(OUT/'test-stat-cache'/sid/'post/complete.json');raw=checked(cert['raw'])
        assert raw['session_id']==sid and raw['side']=='post';test.append(raw['raw178']);references.append(cert['raw'])
    train_raw=np.asarray(train,dtype=np.float64);test_raw=np.asarray(test,dtype=np.float64)
    train=features.transforms(train_raw);test=features.transforms(test_raw)
    mu=np.asarray(scale['mu']);sigma=np.asarray(scale['scale']);trz=(train-mu)/sigma;tz=(test-mu)/sigma
    names=[r['name'] for r in features.schema()];byid={r['session_id']:r for r in book['visits']}
    lookup={m:{r['session_id']:r for r in predictions[m]['rows']} for m in ('JS','JP')}
    rows=[];components={m:[] for m in ('JS','JP')}
    for i,sid in enumerate(role['test_ids']):
        indices=np.argsort(np.abs(tz[i]))[-6:][::-1]
        rows.append(dict(session_id=sid,content_id=byid[sid]['content_id'],max_abs_standardized=float(np.abs(tz[i]).max()),
            top_dimensions=[dict(name=names[j],index=int(j),standardized=float(tz[i,j]),raw_test=float(test_raw[i,j]),
                transformed_test=float(test[i,j]),saved_scale=float(sigma[j]),
                raw_train_range=[float(train_raw[:,j].min()),float(train_raw[:,j].max())],
                transformed_train_range=[float(train[:,j].min()),float(train[:,j].max())]) for j in indices]))
        truth=classes.index(byid[sid]['domain'])
        for method in ('JS','JP'):
            r=lookup[method][sid];f=np.asarray(r['fusion_head_logits']);d=np.asarray(r['stat_direct_logits']);z=np.asarray(r['logits']);pred=int(z.argmax())
            assert np.max(np.abs(z-(f+d)))<1e-4
            head_prediction=int(f.argmax())
            opponent=pred if pred!=truth else head_prediction if head_prediction!=truth else int(np.argmax(np.where(np.arange(5)==truth,-np.inf,z)))
            components[method].append(dict(session_id=sid,content_id=byid[sid]['content_id'],truth=classes[truth],
                final_prediction=classes[pred],fusion_argmax=classes[int(f.argmax())],direct_argmax=classes[int(d.argmax())],
                opponent=classes[opponent],fusion_margin=float(f[truth]-f[opponent]),direct_margin=float(d[truth]-d[opponent]),
                final_margin=float(z[truth]-z[opponent]),fusion_centered_norm=float(np.linalg.norm(centered(f))),
                direct_centered_norm=float(np.linalg.norm(centered(d))),max_abs_standardized=float(np.abs(tz[i]).max())))
    j=names.index('length.all.p99');focus=[]
    for i,sid in enumerate(role['test_ids']):
        if abs(tz[i,j])>50:
            focus.append(dict(session_id=sid,content_id=byid[sid]['content_id'],raw=float(test_raw[i,j]),
                transformed=float(test[i,j]),standardized=float(tz[i,j])))
    focus.sort(key=lambda r:r['content_id'])
    return dict(passed=True,posthoc_exploratory=True,model_selection=False,model_loads=0,tensor_loads=0,
        training_or_inference_calls=0,source_raw_references=references,training_post_parents=90,test_post_parents=30,test_pre_reads=0,
        no_coordinate_refit=True,no_clipping_or_normalization_change=True,
        overall=dict(train_max_abs_standardized=float(np.abs(trz).max()),test_max_abs_standardized=float(np.abs(tz).max()),
            test_median_max_abs_standardized=float(np.median(np.abs(tz).max(1))),
            test_visits_gt10=int((np.abs(tz).max(1)>10).sum()),test_visits_gt50=int((np.abs(tz).max(1)>50).sum())),
        length_all_p99=dict(index=j,raw_train_counts={str(v):int((train_raw[:,j]==v).sum()) for v in np.unique(train_raw[:,j])},
            raw_train_range=[float(train_raw[:,j].min()),float(train_raw[:,j].max())],saved_mu=float(mu[j]),saved_scale=float(sigma[j]),
            configured_floor=float(scale['nonconstant_floor']),floor_active=bool(sigma[j]==scale['nonconstant_floor']),test_extremes=focus),
        test_input_rows=rows,logit_components=components,
        interpretation='Existing frozen outputs and legitimate post inputs only; no new classifier or branch-ablation endpoint')


def plot(scores,prior,training,diagnostic):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size':10,'savefig.dpi':180})
    folder=DOC/'figures/q4-f1-o1-full-20261117';folder.mkdir(parents=True,exist_ok=True)
    fig,axes=plt.subplots(1,3,figsize=(15,4.3),constrained_layout=True)
    for ax,method in zip(axes,METHODS):
        cm=np.asarray(scores['metrics'][method]['confusion']);fraction=cm/cm.sum(1,keepdims=True)
        ax.imshow(fraction,vmin=0,vmax=1,cmap='Blues')
        for i in range(5):
            for j in range(5):ax.text(j,i,str(cm[i,j]),ha='center',va='center',color='white' if fraction[i,j]>.55 else 'black')
        ax.set_xticks(range(5),SHORT,rotation=35,ha='right');ax.set_yticks(range(5),SHORT);ax.set_xlabel('Predicted domain');ax.set_ylabel('True domain')
        ax.set_title(f"{method}: F1 {100*scores['metrics'][method]['macro_F1']:.2f}%")
    cm_path=folder/'confusion-JS-JP-LR.png';fig.savefig(cm_path);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4),constrained_layout=True);x=np.arange(3)
    axes[0].bar(x-.17,[100*prior['metrics'][m]['macro_F1'] for m in METHODS],width=.34,label='Inner pooled90; fit60')
    axes[0].bar(x+.17,[100*scores['metrics'][m]['macro_F1'] for m in METHODS],width=.34,label='Outer30; fit90')
    axes[0].set_xticks(x,METHODS);axes[0].set_ylim(0,100);axes[0].set_ylabel('Macro-F1 (%)');axes[0].legend(fontsize=9)
    axes[0].set_title('Descriptive split comparison, different fits')
    boot=scores['primary_bootstrap'];point=100*boot['point'];lo,hi=[100*v for v in boot['interval']]
    axes[1].axhline(0,color='grey',linewidth=1);axes[1].errorbar([0],[point],yerr=[[point-lo],[hi-point]],fmt='o',capsize=6,color='#26794e')
    axes[1].set_xticks([0],['J-P minus J-S']);axes[1].set_xlim(-.6,.6);axes[1].set_ylim(-2,19)
    axes[1].set_ylabel('Macro-F1 difference (percentage points)');axes[1].set_title('Fixed-model paired URL bootstrap: 95% CI')
    perf_path=folder/'source-vs-outer-and-primary-CI.png';fig.savefig(perf_path);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4),constrained_layout=True)
    for method in ('JS','JP'):
        rows=training[method]['training_diagnostics'];ep=[r['epoch'] for r in rows]
        axes[0].plot(ep,[100*r['metrics']['macro_F1'] for r in rows],label=method)
        axes[1].plot(ep,[r['metrics']['CE'] for r in rows],label=method)
    axes[0].set_ylabel('Macro-F1 (%)');axes[0].set_ylim(0,103);axes[1].set_ylabel('Cross-entropy')
    for ax in axes:ax.set_xlabel('B epoch');ax.legend();ax.set_title('Training-post normal eval; no epoch selection')
    train_path=folder/'training-normal-eval.png';fig.savefig(train_path);plt.close(fig)
    entries=diagnostic['logit_components']['JP'];wanted=['437cf42b-162d-4807-9a82-0a422a01059e','ecf1ef14-a4a7-4df5-a512-7fb4e031257d']
    fig,axes=plt.subplots(1,2,figsize=(11,4),constrained_layout=True)
    rows=[next(v for v in entries if v['session_id']==sid) for sid in wanted]
    for ax,row,name in zip(axes,rows,['Wikipedia/TCP -> MDN','MDN/Fetch_API: rescued']):
        ax.bar(['fusion','direct-stat','sum'],[row['fusion_margin'],row['direct_margin'],row['final_margin']],color=['#5793c5','#d59443','#5c9b72'])
        ax.axhline(0,color='grey',linewidth=1);ax.set_ylabel('True-class margin against final competitor');ax.set_title(name)
    branch_path=folder/'frozen-logit-margin-examples.png';fig.savefig(branch_path);plt.close(fig)
    return [cm_path,perf_path,train_path,branch_path]


def main():
    execution=read(OUT/'closeout/execution-complete.json');root=checked(execution['complete'])
    assert execution['returncode']==0 and root['passed'] and root['status']=='complete'
    assert root['physical_A_updates']==100 and root['physical_B_updates']==600 and root['test_pre_reads']==0
    p0=checked(root['p0']);policy=checked(p0['files']['resources']);role=checked(p0['files']['role'])
    coordinate=checked(p0['files']['coordinates']);book=checked(p0['files']['inventory']);byid={r['session_id']:r for r in book['visits']}
    source=checked(p0['files']['source_manifest']);scores=checked(root['score']);classes=scores['classes']
    for row in source['files']:
        checked(row['live'],False);checked(row['archived'],False)
    old_stop=checked(p0['files']['original_stop']);assert old_stop['status']=='stopped'
    training={};snapshot_count=0
    for method,item in {'A':root['A_asset'],**{m:root['models'][m] for m in ('JS','JP')}}.items():
        e=checked(item);training[method]=e;ctx=e['identity_context']
        assert e['production_complete'] and not ctx['engineering'] and ctx['inner_repeat'] is None
        assert ctx['training_role']=='outer-final90' and ctx['train_ids']==role['expected_train_ids']
        assert ctx['source_sha256']==source['source_sha256'] and ctx['batches_per_B_epoch']==3
        assert e['statistics']==coordinate['files']['statistics'] and e['fixed_buffer_proof']['passed']
        assert e['fixed_buffer_proof']['fixed_buffers_exact'] and e['fixed_buffer_proof']['counters_exact']
        assert e['physical_A_updates']==(100 if method=='A' else 0) and e['physical_B_updates']==(0 if method=='A' else 300)
        assert e['validation_reads']==e['outer_test_reads']==0
        for item in e['snapshots'].values():checked(item,False);snapshot_count+=1
        if method=='A':checked(e['asset'],False)
        elif method=='JP':assert ctx['initialization']==root['A_asset'] and not e['initialization']['A_optimizer_inherited']
        else:assert ctx['initialization'] is None
        receipt=read(OUT/'receipts'/f'{method}.json');assert receipt['complete']==root['A_asset'] if method=='A' else receipt['complete']==root['models'][method]
        checked(receipt['request'])
    lr=checked(root['models']['LR']);checked(lr['model'],False);checked(lr['metadata'])
    assert lr['numerical_parameters_verified'] and lr['pure_post_inference'] and set(lr['train_ids'])==set(role['expected_train_ids'])
    model_seal=checked(root['model_seal']);predseal=checked(root['predictions_seal'])
    assert model_seal['models']==root['models'] and predseal['predictions']==root['predictions']
    events=read(OUT/'control/access-events.json');lines=[json.loads(v) for v in (OUT/'journals/access.jsonl').read_text().splitlines()]
    assert events==[v['event'] for v in lines];flat=[];previous=None
    def expand(v):
        flat.append(v)
        for sub in v.get('operations',[]):expand(sub)
    for n,v in enumerate(lines,1):
        assert v['event']['sequence']==n and v['previous']==previous and v['sha256']==digest(v['event'])
        previous=v['sha256'];expand(v['event'])
    byop={r['operation']:r for r in flat}
    model_time=byop['O1_all_models_sealed']['activity_seconds'];pred_time=byop['O1_all_predictions_sealed']['activity_seconds'];label_time=byop['O1_all_predictions_authorize_test_labels']['activity_seconds']
    accesses=[v for v in flat if 'session_id' in v and 'split' in v and 'side' in v];test=[];counts=Counter()
    for a in accesses:
        assert a['inner_repeat'] is None;counts[(a['phase'],a['side'],a['split'])]+=1
        if a['split']=='train':assert a['session_id'] in role['expected_train_ids']
        else:
            assert a['split']=='test' and a['side']=='post' and a['phase']=='B' and a['session_id'] in role['test_ids']
            assert a['model_seal']==root['model_seal'] and a['activity_seconds']>model_time;test.append(a)
        if a['side']=='pre':assert a['phase']=='A' and a['split']=='train' and a['arm']=='Full-P'
    assert len({v['session_id'] for v in test})==30 and model_time<min(v['activity_seconds'] for v in test)<pred_time<label_time
    for sid in role['test_ids']:
        certificate=read(OUT/'test-stat-cache'/sid/'post/complete.json')
        assert certificate['W6_exact_replay'] and certificate['positive_payload_only'] and certificate['raw_capture_reads']==0
        assert certificate['session_id']==sid and certificate['side']=='post' and certificate['model_seal']==root['model_seal']
        checked(certificate['raw'],False);s=certificate['source'];assert ref(ROOT/s['path'])['sha256']==s['sha256']
    checkpoints=sorted((OUT/'scheduler/checkpoints').glob('*.json'));assert len(checkpoints)==10
    previous=None
    for n,path in enumerate(checkpoints,1):
        v=read(path);assert v['sequence']==n and v['previous']==previous and v['contract']==root['contract'];previous=ref(path)
    assert previous==root['journal'] and not list((OUT/'stops').glob('*.json'))
    predictions={m:checked(root['predictions'][m]) for m in METHODS};error=0.
    for m,block in predictions.items():
        assert block['labels_read'] is False and block['model_seal']==root['model_seal'] and block['test_pre_reads']==0
        assert len(block['rows'])==30 and {r['session_id'] for r in block['rows']}==set(role['test_ids'])
        replay=replay_metrics(block['rows'],classes,byid);expected=scores['metrics'][m]
        assert replay['confusion']==expected['confusion']
        for key in ('macro_F1','accuracy','balanced_accuracy','CE','Brier'):
            delta=abs(replay[key]-expected[key]);assert delta<1e-10;error=max(error,delta)
    bootstrap=checked(scores['bootstrap']);d=np.asarray(bootstrap['replicate_deltas']);assert len(d)==20000
    assert np.array_equal(np.quantile(d,[.025,.975]),np.asarray(scores['primary_bootstrap']['interval']))
    audit=put(OUT/'closeout/results-audit.json',dict(passed=True,metadata_and_bytes_only=True,
        source_files=len(source['files']),live_archive_hashes=2*len(source['files']),snapshots_hashed=snapshot_count,A_assets_hashed=1,
        complete_production_A_updates=100,complete_production_B_updates=600,LR_reused=True,
        journal_roots=len(events),expanded_events=len(flat),access_counts=[dict(phase=k[0],side=k[1],split=k[2],count=n) for k,n in sorted(counts.items())],
        model_seal_activity=model_time,first_test_activity=min(v['activity_seconds'] for v in test),prediction_seal_activity=pred_time,label_scoring_activity=label_time,
        test_post_visits=30,test_pre_reads=0,test_stat_certificates=30,score_replay_max_abs=error,
        model_loads=0,tensor_loads=0,new_training_or_inference_calls=0,original_stop=p0['files']['original_stop'],old_stop_preserved=True,
        complete=execution['complete'],execution=ref(OUT/'closeout/execution-complete.json')))
    diagnostic=input_diagnostic(p0,role,coordinate,book,predictions,classes)
    diagnostic_ref=put(OUT/'analysis/frozen-post-stat-scale-and-logit-diagnostic.json',diagnostic)
    prior_ref=dict(path='outputs/proxytracer-ptt-full/q4-f1/run-01/nr2/full/run-01/evaluation/scores.json',sha256='48bec6325ccbc373f8e2936b9cb696d0feb973616d3ca975b8b445824188274b')
    prior=checked(prior_ref);figures=plot(scores,prior,training,diagnostic)
    results=table(['模型','宏F1','Accuracy','正确／30','Balanced Acc.','CE↓','Brier↓'],[[m,pct(scores['metrics'][m]['macro_F1']),pct(scores['metrics'][m]['accuracy']),round(30*scores['metrics'][m]['accuracy']),pct(scores['metrics'][m]['balanced_accuracy']),f"{scores['metrics'][m]['CE']:.6f}",f"{scores['metrics'][m]['Brier']:.6f}"] for m in METHODS])
    comparison=table(['比较','Δ宏F1（pp）','修复','新增错误','其他错→错改判','ΔCE','ΔBrier'],[[k,pp(v['delta']['macro_F1']),v['repaired'],v['new_errors'],v['changed']-v['repaired']-v['new_errors'],f"{v['delta']['CE']:+.6f}",f"{v['delta']['Brier']:+.6f}"] for k,v in scores['comparisons'].items()])
    perclass=table(['类','支持','JS召回','JP召回','LR召回','JS F1','JP F1','LR F1'],[[SHORT[i],scores['metrics']['JS']['per_class'][i]['support']]+[pct(scores['metrics'][m]['per_class'][i]['recall']) for m in METHODS]+[pct(scores['metrics'][m]['per_class'][i]['F1']) for m in METHODS] for i in range(5)])
    changes=table(['内容','真类','JS→JP','含义'],[[v['content_id'],v['truth'],v['reference_prediction']+'→'+v['candidate_prediction'],'修复' if v['repaired'] else '仍错误'] for v in scores['comparisons']['JP-JS']['flips'] if v['changed']])
    source_outer=table(['方法','源内90合并F1（fit60）','外层30 F1（fit90）','描述性点差（pp）'],[[m,pct(prior['metrics'][m]['macro_F1']),pct(scores['metrics'][m]['macro_F1']),pp(scores['metrics'][m]['macro_F1']-prior['metrics'][m]['macro_F1'])] for m in METHODS])
    train_table=table(['模型','训练正确／90','训练宏F1','训练CE','训练MDN召回','训练Wiki召回','外层宏F1'],[[m,round(training[m]['training_diagnostics'][-1]['metrics']['accuracy']*90),pct(training[m]['training_diagnostics'][-1]['metrics']['macro_F1']),f"{training[m]['training_diagnostics'][-1]['metrics']['CE']:.6f}",'15/15',f"{training[m]['training_diagnostics'][-1]['metrics']['confusion'][3][3]}/15",pct(scores['metrics'][m]['macro_F1'])] for m in ('JS','JP')])
    component_rows=diagnostic['logit_components']['JP'];selected=['437cf42b-162d-4807-9a82-0a422a01059e','613f5a98-7126-4b6f-a164-b5cfb12ef662','3de353aa-6d17-4eaf-a7e9-254d201b6f66','684bce67-942b-48fe-aaa9-8e49b47c7f6b','ecf1ef14-a4a7-4df5-a512-7fb4e031257d']
    components=table(['内容','真类对竞争类','fusion margin','direct margin','合计margin','最终判断'],[[r['content_id'],r['truth']+' vs '+r['opponent'],f"{r['fusion_margin']:+.4f}",f"{r['direct_margin']:+.4f}",f"{r['final_margin']:+.4f}",r['final_prediction']] for sid in selected for r in component_rows if r['session_id']==sid])
    feature=diagnostic['length_all_p99'];norms={m:dict(fusion_median=statistics.median(r['fusion_centered_norm'] for r in diagnostic['logit_components'][m]),direct_median=statistics.median(r['direct_centered_norm'] for r in diagnostic['logit_components'][m]),direct_max=max(r['direct_centered_norm'] for r in diagnostic['logit_components'][m])) for m in ('JS','JP')}
    cost=table(['端点','更新数','端点总分钟','更新平均秒','首loss','终loss'],[[m,training[m]['physical_A_updates']+training[m]['physical_B_updates'],f"{training[m]['seconds']/60:.3f}",f"{statistics.mean(training[m]['step_seconds']):.3f}",f"{training[m]['step_audits'][0]['loss']:.6f}",f"{training[m]['step_audits'][-1]['loss']:.6f}"] for m in ('A','JS','JP')])
    end=datetime.fromisoformat(policy['start'])+timedelta(seconds=execution['activity_seconds']-policy['inherited_activity_seconds'])
    boot=scores['primary_bootstrap'];lo,hi=boot['interval']
    report=rf'''# Q4-F1-O1完整外层实验报告：固定融合基座与配对训练

报告日期：2026-11-17。正式运行完成于北京时间{(end+timedelta(hours=8)).strftime('%Y-%m-%d %H:%M:%S')}。本报告基于冻结产物做独立核验和只读分析；未重训、未重新推理，也未修改模型或原成绩。

## 1. 核心判断

**实验正常完成，但没有建立当前融合基座稳定、较强的外层能力。**J-P外层宏F1为63.8876%，J-S为56.9706%，LR为66.0952%。配对程序相对同架构纯post仍有+6.9170pp点增量，CE和Brier也改善；但只多修复1次访问，95%主比较区间下限为0，而且没有超过LR。

源内85.63%／81.33%的能力水平未在外层重复1复现。当前应保留“配对有正向点增量”及“外层基础泛化明显不足”这两个不同层级的事实，不把一个替代另一个，也不将结果解释成程序没有训练或实验又中断。

## 2. 实验设计与真实样本范围

| 项目 | 固定合同 |
|---|---|
| scope／部署 | S1-DOM-vless-1，VLESS单部署 |
| 分类单位／标签 | 父访问；五domain：Bing、MDN、GitHub、Wikipedia、YouTube |
| 内容 | 原30个URL／内容身份，未删样本 |
| 训练 | 重复2／3／4，90访问；前四类各15，YouTube30 |
| 外层测试 | 重复1，30访问；前四类各5，YouTube10 |
| 训练／测试关系 | 访问ID不交叉；同一URL的不同重复分属训练／测试 |
| 任务含义 | 已见URL的新访问识别，不是未知URL归属domain |
| seed | 20261112，固定，无外层选参／epoch／seed回选 |
| 主比较 | J-P − J-S的完整五类宏F1 |
| 测试输入 | 仅post；test-pre始终禁止 |

这是一轮对固定融合程序的新拟合及外层留出评价；该批外层曾被历史方法研究，不称全新外部盲测。30测试访问对应30个内容，不能将三模型90条逻辑预测、20000次bootstrap或训练重复当成独立新增测试样本。

## 3. 三臂与上下游模型结构

| 方法 | 结构和训练 | 正式新增计算 |
|---|---|---|
| J-S | PTT128＋STAT178编码64融合192，加direct-stat线性路径；纯post B100 | B300更新 |
| J-P | 同一融合结构；真实同访问pre/post A100后，再post B100完整微调 | A100＋B300更新 |
| LR | 固定历史L3、lambda0.01、STAT178纯post逻辑回归 | 认证复用，无新拟合 |

当前分类logits为：

[
z=operatorname{{MLP}}igl([h_{{PTT128}};,E_{{stat64}}(s_{{178}})]igr)+W_d s_{{178}}.
]

包支路保留29字段五专家、TCP＋UDP自然presence、512基础包预算、2048微批、连接内包均值与访问内连接等权。统计支路来自同侧完整W事件，方向、时间、总量等不局限于包支路抽样预算；IP地址、端口、SNI及URL／domain文本不是分类输入。

A用pre/post/pre/post四view，原已观测字段mask0.15、温度0.2、同访问正例及其他URL负例，同URL其他重复不作负例。A训练PTT、stat encoder与transport，冻结融合类别头和direct-stat；B重新初始化这两个分类输出路径，使用post CE，完整微调编码器和分类分支，只有BN人口统计／counter固定。推理删除transport，只读post。

因此当前并非“编码器冻结导致无法适配”；B阶段编码器确实参与训练。但direct-stat绕过预训练后的stat encoder，其分类权重只在B中学习；关联知识主要经预训练编码器进入融合路径，并不构成对直接统计路径外推的硬保护。

## 4. 配置、执行与封存步骤

- 90训练post新拟合的codec、FixedPopulation BN和STAT178尺度经认证后复用；没有平均内折坐标，也没有测试适配。
- Conservative-rate，AdamW，A学习率0.0003、B学习率0.00015、decay1e-4、clip5、dropout0.3。
- A100每epoch90访问一批，共100更新；B100每epoch三批30访问，共300更新／模型。类质量沿原约定，不另除以行数。
- 原NR2数值政策：包权重／乘积FP32，固定parent分段及跨微批FP64累加，最终FP32，VJP仍FP32；神经参数／损失／优化器FP32。
- typed_q4_f1_o1；Pytorch312，Torch2.5.1／CUDA12.4，RTX4060Ti；依赖版本不变。

步骤为：来源与坐标认证 → 34项生产接口合成验收 → LR权重／尺度资格核验 → A100 → J-S B300 → J-P B300 → 全模型封存 → 30测试post字段／统计投影 → 三份预测封存 → 统一标签评分与固定bootstrap。

生产总计100A＋600B更新。先导21次工程更新全部单列，未充当生产初始化；旧结果与停止保留。完整B100是唯一神经业务终态，训练轨迹不用于回选更好epoch。

## 5. 最终完整结果

{results}

LR分类成绩最高，J-P的CE最低，不能用单一指标将本轮描述成全方面成功或全方面失败。三方法都有明显概率质量问题，LR尤其有极端高置信错误。

{comparison}

J-P相对J-S：宏F1+6.9170pp，正确数19→20，CE下降0.114570，Brier下降0.039499。相对LR：宏F1−2.2076pp、正确数22→20；4次修复但6次新增错误。配对并未使融合模型成为本轮最强分类器。

## 6. 主比较不确定性

预登记20000次domain内分层URL配对bootstrap，seed2026111601，分层支持5／5／5／5／10，从完整混淆矩阵计算宏F1。J-P−J-S的95%区间为：

[
Delta F1=+6.9170,mathrm{{pp}},qquad CI_{{95%}}=[{100*lo:.4f},{100*hi:.4f}],mathrm{{pp}}.
]

下限触零，**不是严格为正的区间**。保存的重采样中{int((d<0).sum())}次负、{int((d==0).sum())}次零、{int((d>0).sum())}次正；这些频数只解释离散小样本结果，不另造p值或“方法获胜概率”。区间条件于固定模型和当前30内容，不覆盖训练随机性和新部署／新批次。

## 7. 为什么多判对1次，宏F1却增加6.92pp

J-P与J-S只有三个访问改变argmax：

{changes}

其中唯一额外修复是Wikipedia的Transport Layer Security访问；另外两个仍错误。它们改变了各类预测列的误投分布与precision，因此宏F1变化不等于Accuracy变化，也不是评分计算错误。

{perclass}

具体F1点差：Bing−5.4545pp、MDN+8.9286pp、GitHub+8.8889pp、Wikipedia+22.2222pp、YouTube不变；五类平均后得到+6.9170pp。

![外层三方法混淆矩阵]({figures[0].as_posix()})

### J-S混淆矩阵

{cm_table(scores['metrics']['JS']['confusion'])}

### J-P混淆矩阵

{cm_table(scores['metrics']['JP']['confusion'])}

### LR混淆矩阵

{cm_table(scores['metrics']['LR']['confusion'])}

J-S把5/5个Wikipedia判成MDN；J-P仍有4/5如此。J-P另有2个Bing和1个GitHub判成Wikipedia，3个YouTube判成Bing。MDN本身两模型都5/5正确，所以当前不是MDN类别消失，而是MDN吸收其他类别、Wikipedia与YouTube的新访问泛化不足。

## 8. 与源内结果的关系

{source_outer}

![源内、外层及主比较区间]({figures[1].as_posix()})

源内高分没有在外层复现。最明显的是Wikipedia召回：J-P源内73.33%→外层20%，J-S源内60%→外层0%；YouTube两者100%→70%；MDN反而都到100%。

这些是描述性跨划分对照，不是同一模型的纯因果迁移：训练成员60→90、B更新200→300、训练坐标人口和A负例集合均按final程序改变，测试重复也改变。尚不能仅凭这些表格唯一归因为冷缓存、页面是否完整加载或某个协议阶段，更不能通过回选某内折模型替换正式外层成绩。

## 9. 训练是否正常、是否又发生终态边界消失

{train_table}

A目标从4.343617下降到1.218395；J-S训练loss从1.729711到0.024431，J-P从1.640215到0.019363。

![训练post正常eval轨迹]({figures[2].as_posix()})

J-S从epoch60起MDN保持15/15；J-P也从epoch60起保持15/15。训练Wikipedia终态13/15和14/15，外层却0/5和1/5。规定训练量已完成且训练拟合良好，不能把低外层性能简单解释为没有训练起来；也不能由此证明神经优化已达全局最优。

J-P在epoch90训练F1曾为100%，B100为98.6652%；它只是训练轨迹，未读取对应外层预测，不据此改用epoch90，也未对其他checkpoint重新推理。

## 10. 冻结logits分量揭示的具体竞争

以下仅分析已保存的fusion-head和direct-stat输出，不加载权重、不重新推理、不将分量单独包装成新模型。错误例的margin为“真类−最终错误类”；最终正确但融合头原本错误的例子使用融合头的原错类，其余正确例使用最终最强非真类。

{components}

Wikipedia/TCP和三个YouTube错误中，融合头单独argmax是真类，但direct-stat负margin更大，最终变错。Wiki/TCP的margin约为fusion+3.1417、direct−11.7964、相加−8.6547。

反例同样重要：MDN/Fetch_API的融合头误判Wikipedia，强direct-stat信号将其救正；另三个Wikipedia→MDN错误中，fusion方向错误而direct方向相对有利，不能把所有错误归因于direct。

J-P中心化输出范数中位数：fusion **{norms['JP']['fusion_median']:.4f}**，direct **{norms['JP']['direct_median']:.4f}**；direct最大约 **{norms['JP']['direct_max']:.4f}**。大多数样本并非direct主导，问题集中在若干响应与竞争关系。因此当前证据不足以支持直接删除direct路径。

![两例冻结margin分解]({figures[3].as_posix()})

## 11. 新增只读诊断：一个近常量统计量的外推

为解释上述两个最大direct响应，本报告另外读取了已合法封存的训练post90和测试post30 raw178，按**保存的训练尺度**重放统计变换；不改尺度、不拟合模型、不读pre、不重新执行神经推理。这是看到结果后的探索性解释，不回写正式主比较或其统计检验。

`length.all.p99`原始值：

| 范围 | 实际值与数量 |
|---|---|
| 90训练post | 2796字节87次；2818字节3次 |
| 两个特殊测试post | MDN/Fetch_API、Wikipedia/TCP均4194字节 |
| 保存的log1p标准差 | {feature['saved_scale']:.12f} |
| 保存的非恒定floor | {feature['configured_floor']} |
| 两个测试标准化值 | 约+288.031753 |

该维训练近常量；原始约50%的增幅，在极窄训练尺度下成为288个训练标准差。其scale大于0.001，**不是这一维触发floor造成，也不是常数维scale1被误读**。

全178维的训练最大绝对标准化值约{diagnostic['overall']['train_max_abs_standardized']:.4f}；测试最大约{diagnostic['overall']['test_max_abs_standardized']:.4f}，但测试每访问最大值的中位数约{diagnostic['overall']['test_median_max_abs_standardized']:.4f}。30个测试中3个超过10、2个超过50，说明不是所有访问均全面失配。

这两个特殊访问恰好也是direct中心化范数最大的两个，一个被救对、一个被推错。它支持优先检查**训练支持过窄时的统计坐标外推及分支响应**，但尚未用冻结权重逐维分解证明该单一坐标贡献了全部大logit，也没有独立协议／抓包证据证明4194来自GRO、MTU或某种封装机制。

这些值不是非法输出，不能把训练最大值当成协议上限，更不能通过在这30例上选裁剪阈值或删维来改写本轮结果。

## 12. 概率质量

J-P的最差CE来自Wiki/TCP→MDN（8.6981）和Wiki/Computer_network→MDN（4.7994），两条占其总CE约37.79%。LR的MDN/Fetch_API和Wiki/TCP错误更极端，两条占其总CE约83.82%，因此LR正确数较多而CE最差并不矛盾。

J-P相对J-S的CE、Brier改善应保留；它们没有弥补Wikipedia和YouTube的分类错误。仅做正温度概率校准不能改变argmax，也不能作为提高宏F1的主要修复。当前没有拟合温度或删除任何异常样本。

## 13. 完整性、权限与实际成本

独立核验通过：191份live／archive源码一致；1份A100、2份B300生产资格完整，33份轨迹／B快照及1份A资产逐字节认证；LR使用原90训练post参数及其保存的mu／scale，没有新拟合。

913条日志根事件、78073条展开记录通过，pre仅A训练；测试只投影30个父访问post，test-pre为0。30份测试统计证书绑定同一model seal，声明W6精确重放、正载荷限定和0PCAP重扫，来源raw／W事件hash均一致；本次独立审计未重做原事件提取。

封存次序：model-seal活动 **{model_time:.6f}秒** < 首次test读取 **{min(v['activity_seconds'] for v in test):.6f}秒** < prediction-seal **{pred_time:.6f}秒** < 标签评分 **{label_time:.6f}秒**。10个调度检查点顺序正确，无本轮停止，原失败记录保持。

三方法冻结预测独立重算CM／F1／Accuracy／balanced accuracy／CE／Brier，最大误差{error:.3g}。主bootstrap保存分布及95%分位数一致。没有重新训练、加载模型张量或重新神经推理。

{cost}

累计执行 **{execution['activity_seconds']/60:.2f}分钟（约1小时18分50.5秒）**，包括已封存先导21分13.7秒；正式恢复新增约{(execution['activity_seconds']-policy['inherited_activity_seconds'])/60:.2f}分钟，含开发、核验和全部数值流程。低于2.4小时预计门及3小时硬限。

整卡采样平均利用率{execution['gpu']['mean_percent']:.2f}%，峰值{execution['gpu']['peak_percent']:.0f}%，峰值显存{execution['gpu']['peak_memory_MiB']:.0f} MiB。两个B的实测耗时不同，不构成配对方法天然更快的证据。

本报告分析活动从2026-11-17 UTC 01:13:56起另计并加到封存执行活动；完成后至用户发问的等待不计活动，未按旧start追计整夜等待。

## 14. 本轮能更新什么判断

1. **配对程序仍有正向点增量。**源内和本次外层都观察到J-P优于匹配J-S，但外层只多修复1个访问、CI触零，不能升级为稳定、显著、普遍的配对优势。
2. **当前基础模型的外层泛化没有解决。**训练拟合好、外层较弱，且JP未超过LR，不能继续用源内85.63%代表实际新访问能力。
3. **有一个可具体核查的结构入口。**统计直接路径绕过预训练表征，在训练近常量统计坐标上可能发生较大外推；已见到伤错和救对两面，不能预设删除它就是答案。
4. **不能据此否定代理关联或全部漂移方法。**此轮并未使用MoE、傅里叶或生成式漂移核，检验的是当前PTT／统计融合的访问级配对预训练程序。

下一步若继续，建议冻结当前训练和30例外层结果，先核对同URL跨重复的统计响应与支路逐维贡献，再设计训练内选择的稳定表示／分支融合对照。不立即增加epoch、换大网络或依据本次外层挑温度／删维；新假设若由这30例形成，后续同批重评不能再被描述成独立新验证。

## 15. 产物入口

- 完整根封存：`{execution['complete']['path']}`，SHA256 `{execution['complete']['sha256']}`。
- 正式评分：`{root['score']['path']}`，SHA256 `{root['score']['sha256']}`。
- 独立核验：`{audit['path']}`。
- 探索性冻结输入／logit诊断：`{diagnostic_ref['path']}`。
- 本报告与绘图生成：`eval/report_ptt_q4_f1_o1_full_20261117.py`。
- 三份逐访问预测、全部训练轨迹、30份test-stat缓存、bootstrap原分布、原始来源和旧停止均保留。
'''
    REPORT.parent.mkdir(parents=True,exist_ok=True)
    with REPORT.open('x',encoding='utf-8',newline='\n') as f:f.write(report)
    analysis_seconds=(datetime.now(timezone.utc)-datetime.fromisoformat(ANALYSIS_START)).total_seconds()
    final=put(OUT/'closeout/results-complete.json',dict(passed=True,status='complete',coordinator=execution['complete'],
        execution=ref(OUT/'closeout/execution-complete.json'),audit=audit,report=ref(REPORT),diagnostics=diagnostic_ref,
        figures=[ref(p) for p in figures],report_builder=ref(Path(__file__).resolve()),
        activity_seconds=execution['activity_seconds']+analysis_seconds,execution_activity_seconds=execution['activity_seconds'],
        analysis_activity_seconds=analysis_seconds,physical_A_updates=100,physical_B_updates=600,test_pre_reads=0,
        training_or_inference_rerun=False,old_results_and_stops_preserved=True,
        conclusion='positive paired point increment; lower CI touches zero; strong outer baseline advantage not established'))
    print(json.dumps(dict(passed=True,report=ref(REPORT),closeout=final),ensure_ascii=False))


if __name__=='__main__':main()
