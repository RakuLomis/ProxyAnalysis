"""B1-A full post inference and stable scoring after explicit global barriers."""

from collections import defaultdict
from pathlib import Path
from time import perf_counter

import numpy as np

from . import common as c


REP_ARMS = {'STAT178': c.ARMS, 'W6-log': ('Post-SUP',)}
METRICS = ('macro_F1', 'accuracy', 'CE', 'Brier')
MODELS, ROWS = 680, 32640


def expected_models(book):
    return {(rid, rep, arm, seed) for rid in book['scopes'] for rep, arms in REP_ARMS.items()
            for arm in arms for seed in c.FINAL_SEEDS} | {
            (rid, rep, 'Post-LR', None) for rid in book['scopes'] for rep in REP_ARMS}


def _metrics(records, classes):
    y = np.asarray([r[0] for r in records], dtype=int)
    p = np.asarray([r[1] for r in records], dtype=float)
    scores = np.asarray([r[2] for r in records], dtype=float)
    k = len(classes)
    c.require(p.shape == scores.shape == (len(y), k) and np.isfinite(p).all()
              and np.isfinite(scores).all() and (p >= 0).all()
              and np.max(np.abs(p.sum(1)-1)) < 1e-9, 'stable complete probability/score matrix')
    shifted = scores-scores.max(1, keepdims=True)
    logp = shifted-np.log(np.exp(shifted).sum(1, keepdims=True))
    c.require(np.max(np.abs(np.exp(logp)-p)) < 1e-10, 'stored probability and score agreement')
    guesses = p.argmax(1)
    confusion = np.zeros((k,k), dtype=int)
    np.add.at(confusion, (y, guesses), 1)
    tp, support, predicted = confusion.diagonal(), confusion.sum(1), confusion.sum(0)
    den = support+predicted
    f1 = np.divide(2*tp, den, out=np.zeros(k), where=den > 0)
    recall = np.divide(tp, support, out=np.zeros(k), where=support > 0)
    precision = np.divide(tp, predicted, out=np.zeros(k), where=predicted > 0)
    target_p = p[np.arange(len(y)), y]
    return dict(macro_F1=float(f1.mean()), accuracy=float(np.mean(y == guesses)),
                CE=float(-logp[np.arange(len(y)), y].mean()),
                Brier=float((1-2*target_p+(p*p).sum(1)).mean()), rows=len(y),
                confusion=confusion.tolist(), by_class=[dict(label=label, F1=float(f1[i]),
                    precision=float(precision[i]), recall=float(recall[i]), support=int(support[i]))
                    for i, label in enumerate(classes)])


def _average_seeds(rows, fields):
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(row[f] for f in fields)].append(row)
    result = []
    for key, values in sorted(grouped.items()):
        neural = values[0]['arm'] != 'Post-LR'
        c.require((len(values) == 3 and {r['seed'] for r in values} == set(c.FINAL_SEEDS)) if neural
                  else len(values) == 1 and values[0]['seed'] is None,
                  'three actual neural seeds or one fixed deterministic LR')
        row = dict(zip(fields,key), fixed_reference=not neural)
        for metric in METRICS:
            array = [r[metric] for r in values]
            row[metric] = float(np.mean(array))
            row[metric+'_min'] = min(array)
            row[metric+'_max'] = max(array)
        result.append(row)
    return result


def score(book, predictions):
    """Pure scoring of sealed post predictions; never opens data or models."""
    scopes, visits = book['scopes'], book['by_id']
    expected = expected_models(book)
    expected_rows = {(rid,sid,rep,arm,seed) for rid,rep,arm,seed in expected for sid in scopes[rid]['test']}
    c.require(len(scopes) == 40 and len(visits) == 480 and len(expected) == MODELS
              and len(expected_rows) == len(predictions) == ROWS, 'entire fixed B1-A prediction matrix')
    indexed, grouped, folded = {}, defaultdict(list), defaultdict(list)
    for row in predictions:
        c.require(set(row) == {'scope','session_id','representation','arm','seed','logits','probabilities'},
                  'label-free frozen B1 prediction schema')
        key = row['scope'],row['session_id'],row['representation'],row['arm'],row['seed']
        c.require(key in expected_rows and key not in indexed, 'one authorized prediction per endpoint visit')
        scope, visit = scopes[row['scope']], visits[row['session_id']]
        label = visit['content_id' if scope['label'] == 'url' else 'domain']
        truth = scope['classes'].index(label)
        mode = 'pooled' if scope['deployment'] == 'pooled' else 'single'
        bucket = row['representation'],row['arm'],row['seed'],scope['task'],mode,visit['protocol']
        entry = truth,row['probabilities'],row['logits']
        grouped[bucket].append(entry)
        folded[bucket+(scope['fold'],)].append(entry)
        indexed[key] = row
    c.require(set(indexed) == expected_rows, 'complete logical prediction member set')
    classes = {s['task']:s['classes'] for s in scopes.values()}
    deployment, per_fold = [], []
    for key, rows in grouped.items():
        c.require(len(rows) == 120, 'each deployment has complete four-fold OOF visits')
        deployment.append(dict(zip(('representation','arm','seed','task','model','protocol'),key),
                               **_metrics(rows,classes[key[3]])))
    for key, rows in folded.items():
        measured = _metrics(rows,classes[key[3]])
        per_fold.append(dict(zip(('representation','arm','seed','task','model','protocol','fold'),key),
                             **{f:measured[f] for f in (*METRICS,'rows')}))
    overall = []
    for rep, arm, seed in sorted({(r['representation'],r['arm'],r['seed']) for r in deployment},
                                  key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2])):
        for task in ('DOM','URL'):
            for mode in ('single','pooled'):
                rows = [r for r in deployment if (r['representation'],r['arm'],r['seed'],r['task'],r['model'])
                        == (rep,arm,seed,task,mode)]
                c.require(len(rows) == 4 and {r['protocol'] for r in rows} ==
                          {'shadowsocks','vless','trojan','vmess'}, 'four deployment-equivalent metrics')
                overall.append(dict(representation=rep,arm=arm,seed=seed,task=task,model=mode,
                                    **{f:float(np.mean([r[f] for r in rows])) for f in METRICS}))
    averaged = _average_seeds(overall,('task','model','representation','arm'))
    dep_averaged = _average_seeds(deployment,('task','model','protocol','representation','arm'))
    fold_averaged = _average_seeds(per_fold,('task','model','protocol','fold','representation','arm'))
    contrast_seed = []
    for task in ('DOM','URL'):
        for mode in ('single','pooled'):
            for seed in c.FINAL_SEEDS:
                pool = {r['arm']:r for r in overall if (r['task'],r['model'],r['representation'],r['seed'])
                        == (task,mode,'STAT178',seed)}
                for reference in ('Post-SUP','Post-PT','ProxyTracer-G'):
                    contrast_seed.append(dict(task=task,model=mode,representation='STAT178',
                        arm='ProxyTracer-P',reference=reference,seed=seed,
                        **{f:pool['ProxyTracer-P'][f]-pool[reference][f] for f in METRICS}))
    primary = _average_seeds(contrast_seed,('task','model','representation','arm','reference'))
    input_comparisons = []
    for task in ('DOM','URL'):
        for mode in ('single','pooled'):
            for arm in ('Post-SUP','Post-LR'):
                rows = {r['representation']:r for r in averaged if
                        (r['task'],r['model'],r['arm']) == (task,mode,arm)}
                input_comparisons.append(dict(task=task,model=mode,arm=arm,
                    candidate='STAT178',reference='W6-log',
                    **{f:rows['STAT178'][f]-rows['W6-log'][f] for f in METRICS}))
    flips, individual = defaultdict(lambda:dict(repaired=0,added_errors=0,both_correct=0,both_wrong=0,changed=0)), []
    for rid,scope in scopes.items():
        mode = 'pooled' if scope['deployment'] == 'pooled' else 'single'
        for sid in scope['test']:
            visit=visits[sid]
            truth=scope['classes'].index(visit['content_id' if scope['label']=='url' else 'domain'])
            for seed in c.FINAL_SEEDS:
                pred=indexed[rid,sid,'STAT178','ProxyTracer-P',seed]
                candidate=int(np.argmax(pred['probabilities']))
                for ref in ('Post-SUP','Post-PT','ProxyTracer-G'):
                    old=int(np.argmax(indexed[rid,sid,'STAT178',ref,seed]['probabilities']))
                    correct,old_correct=candidate==truth,old==truth
                    values=flips[scope['task'],mode,visit['protocol'],ref,seed]
                    for field,value in dict(repaired=correct and not old_correct,
                        added_errors=not correct and old_correct,both_correct=correct and old_correct,
                        both_wrong=not correct and not old_correct,changed=candidate!=old).items():
                        values[field]+=int(value)
                    individual.append(dict(scope=rid,session_id=sid,task=scope['task'],model=mode,
                        protocol=visit['protocol'],content_id=visit['content_id'],repetition=visit['repetition'],
                        seed=seed,reference=ref,true_class=truth,candidate_class=candidate,reference_class=old,
                        repaired=bool(correct and not old_correct),added_error=bool(not correct and old_correct),
                        changed=bool(candidate!=old)))
    worst=[]
    for row in averaged:
        candidates=[r for r in dep_averaged if all(r[k]==row[k] for k in ('task','model','representation','arm'))]
        measured=min(candidates,key=lambda r:r['macro_F1'])
        worst.append(dict(task=row['task'],model=row['model'],representation=row['representation'],arm=row['arm'],
                          protocol=measured['protocol'],macro_F1=measured['macro_F1'],
                          seed_min=measured['macro_F1_min'],seed_max=measured['macro_F1_max']))
    return dict(passed=True,physical_visits=480,known_URLs=30,configured_domains=5,
        scopes=40,model_endpoints=MODELS,prediction_rows=ROWS,seeds=list(c.FINAL_SEEDS),
        primary_representation='STAT178',confidence_intervals_computed=False,
        probability_ensemble=False,mean_of_seed_metrics=True,
        estimand='merge four folds within deployment and seed; equal deployment metrics; LR fixed once',
        CE_estimand='mean unmodified negative log-softmax over test visits, then deployment equal',
        overall=averaged,deployment=dep_averaged,per_fold=fold_averaged,metrics_by_seed=overall,
        deployment_by_seed=deployment,per_fold_by_seed=per_fold,worst_deployment=worst,
        primary_contrasts=primary,contrasts_by_seed=contrast_seed,input_comparisons=input_comparisons,
        flips_by_seed=[dict(zip(('task','model','protocol','reference','seed'),k),**v) for k,v in sorted(flips.items())],
        flip_rows=individual)


def _models(home,book,endpoints,seal):
    c.require(c.ROOT/seal['path'] == Path(home)/'models-complete.json', 'same-run all-model barrier path')
    mark=c.read(seal,'680 models before any test post')
    c.require(mark['passed'] and mark['stage']=='B1-A-all-models-complete' and mark['endpoints']==endpoints
              and len(endpoints)==MODELS and mark['all_test_post_reads']==mark['all_test_label_reads']==0,
              'completed global B1 model barrier')
    chosen=c.read(mark['selection'],'sealed all-role inner selection')
    contract=c.read(mark['contract'],'frozen complete-round contract')
    c.require(chosen['passed'] and chosen['test_post_reads']==chosen['test_label_reads']==0
              and len(chosen['neural'])==200 and len(chosen['linear'])==80,
              'all legal model choices before test')
    c.require(contract['passed'] and contract['experiment']=='ProxyTracer-B1-A'
              and set(contract['roles'])==set(book['scopes']) and contract['execution']=='graph'
              and contract['concurrency']==1 and contract['final_seeds']==list(c.FINAL_SEEDS)
              and contract['test_pre_allowed'] is False and contract['plan']==c.desc(c.PLAN)
              and contract['recipes']==list(c.RECIPES) and contract['LR_lambdas']==list(c.LR_LAMBDAS)
              and contract['selection_seed']==c.SELECT_SEED,
              'same registered execution and side contract')
    manifest=c.read(mark['source'])
    mandatory={f'eval/proxytracer_baseline/{name}.py' for name in
               ('common','data','features','network','trainer','linear','selection','full','full_score','test_data')}
    c.require(mandatory <= {row['live']['path'] for row in manifest}
              and len({row['live']['path'] for row in manifest})==len(manifest),
              'nonempty exact frozen numerical source dependencies')
    for source in manifest:
        c.require(source['live']['sha256']==source['archived']['sha256'], 'identical archived source bytes')
        c.checked(source['live'],'unchanged complete numerical source')
        c.checked(source['archived'],'immutable complete source snapshot')
    lookup={(r['role_id'],r['representation'],r['arm']):r for r in chosen['neural']+chosen['linear']}
    c.require(len(lookup)==280,'unique all-role selected methods')
    c.require(set(lookup)=={key[:3] for key in expected_models(book)}, 'complete selected method identities')
    accepted={}
    for endpoint in endpoints:
        key=endpoint['role_id'],endpoint['representation'],endpoint['arm'],endpoint['seed']
        c.require(key in expected_models(book) and key not in accepted,'unique registered final endpoint')
        rid,rep,arm,seed=key
        scope=book['scopes'][rid]
        uid=(f'{rid}-final-{rep}-Post-LR' if arm=='Post-LR' else f'{rid}-final-{rep}-{arm}-{seed}')
        c.require(endpoint['uid']==uid
                  and endpoint['model']['path']==(Path(home)/'models'/(uid+'.pt')).relative_to(c.ROOT).as_posix()
                  and endpoint['metadata']['path']==(Path(home)/'models'/(uid+'.json')).relative_to(c.ROOT).as_posix(),
                  'same-run immutable final model and sidecar destinations')
        meta=c.read(endpoint['metadata'],'final endpoint identity and numerical audit')
        choice=lookup[rid,rep,arm]
        c.require(meta['passed'] and meta['model']==endpoint['model']
                  and meta['selection_choice']==choice and meta['train_ids']==scope['train']
                  and len(meta['train_ids'])==len(set(meta['train_ids']))
                  and not set(meta['train_ids']) & set(scope['test'])
                  and meta['classes']==scope['classes'] and meta['representation']==rep
                  and meta['pure_post_inference'] and all(meta['context'][f]==endpoint[f]
                  for f in ('role_id','representation','arm','seed','recipe_id','step','updates')),
                  'same selected recipe, actual members and post-only endpoint')
        audit=meta['audit']
        d=178 if rep=='STAT178' else 6
        c.require(audit['classes']==len(scope['classes']) and audit['dimensions']==d,
                  'same inference class and feature coordinate')
        if arm=='Post-LR':
            c.require(seed is None and endpoint['step']==endpoint['updates']==0
                      and audit['accepted'] and audit['row_count']==len(scope['train'])
                      and endpoint['recipe_id']==choice['recipe_id']
                      and endpoint['lambda_x']==choice['lambda_x']==audit['lambda_x']
                      and choice['lambda_x'] in c.LR_LAMBDAS and audit['bias_regularized'] is False
                      and audit['penalty_convention']=='lambda*sum(weight^2)'
                      and audit['max_gradient']<=1e-5 and audit['objective_replay_error']<1e-10
                      and audit['gradient_replay_error']<1e-10 and not audit['internally_refitted_scaler'],
                      'same accepted original-coordinate LR objective')
        else:
            recipe,=[r for r in c.RECIPES if r['id']==choice['recipe_id']]
            step=choice['step']
            c.require(step in ((120,720,2400) if arm=='Post-SUP' else (120,360,1200))
                      and endpoint['recipe_id']==choice['recipe_id'] and endpoint['step']==step
                      and audit['passed'] and audit['production_schedule'] and audit['final_step']==step
                      and audit['arm']==arm and audit['seed']==seed and audit['rows']==len(scope['train'])
                      and audit['lr']==choice['lr']==recipe['lr'] and audit['gamma']==choice['gamma']==recipe['gamma']
                      and audit['steps_per_phase']==1200 and audit['execution']=='graph'
                      and audit['independent_models']==1,'same selected neural coordinates and scalar Graph program')
            expected={1:step} if arm=='Post-SUP' and step<1200 else {1:1200,2:1200 if arm=='Post-SUP' else step}
            c.require({r['phase']:r['steps'] for r in audit['phases']}==expected
                      and audit['CE_updates']==step and audit['SSL_updates']==(0 if arm=='Post-SUP' else 1200)
                      and endpoint['updates']==sum(expected.values())
                      and choice['updates']==sum(expected.values())
                      and audit['adam_state_reset']==(2 in expected),'exact actual final update history')
            for phase,length in expected.items():
                exposure=audit['exposure'][str(phase)]
                c.require(exposure==dict(epochs=length//(len(scope['train'])//30),visits=len(scope['train']),
                          each_visit_exposures=length*30//len(scope['train']),rows_per_step=30),
                          'same full-epoch final resource exposures')
        c.checked(endpoint['model'],'opaque checkpoint hash before first outer post')
        accepted[key]=endpoint
    c.require(set(accepted)==expected_models(book),'all680 final model identities before test')
    c.event('B1_all_model_barrier_verified',barrier=seal,endpoints=MODELS)
    return accepted


def _label_packages(book):
    source=c.read(book['certificates']['stage1_complete'],'original separately sealed labels authority')
    registry=c.read(source['models'],'original fixed label-package registry')
    packages=c.read(registry['packages'],'original forty labels-only post-partitions registry')
    c.require(set(packages)==set(book['scopes']),'same closed-set test identities')
    return packages


def report(summary):
    lines=['# ProxyTracer B1-A：丰富统计与强post基线完整结果','',
        'STAT178和W6-log共享相同W事件范围、30URL、5域名、480次访问及全局重复划分。'
        '表中神经模型为三个seed指标均值，LR为单个确定性端点。seed范围不是置信区间。','',
        '| 任务 | 组织 | 表示 | 方法 | 宏F1 | seed范围 | Accuracy | CE | Brier |',
        '|---|---|---|---|---:|---|---:|---:|---:|']
    for row in summary['overall']:
        spread='固定端点' if row['fixed_reference'] else f"[{row['macro_F1_min']:.2%}, {row['macro_F1_max']:.2%}]"
        lines.append(f"| {row['task']} | {row['model']} | {row['representation']} | {row['arm']} | "
                     f"{row['macro_F1']:.2%} | {spread} | {row['accuracy']:.2%} | {row['CE']:.4f} | {row['Brier']:.4f} |")
    lines+=['','## 真配增量','',
            '| 任务 | 组织 | P减参照 | 宏F1差/pp | seed范围/pp |', '|---|---|---|---:|---|']
    for row in summary['primary_contrasts']:
        lines.append(f"| {row['task']} | {row['model']} | {row['reference']} | {100*row['macro_F1']:+.3f} | "
                     f"[{100*row['macro_F1_min']:+.3f}, {100*row['macro_F1_max']:+.3f}] |")
    lines+=['','## 丰富统计输入增量','',
            '| 任务 | 组织 | 学习程序 | STAT178减W6-log宏F1/pp |', '|---|---|---|---:|']
    for row in summary['input_comparisons']:
        lines.append(f"| {row['task']} | {row['model']} | {row['arm']} | {100*row['macro_F1']:+.3f} |")
    lines+=['','每个seed先合并四外折，再在四部署间等权。CE从封存logits计算未裁剪的负log-softmax，'
            '允许概率下溢而保持有限风险，不把零概率裁成另一个值。'
            '主测试仍为已知URL/域名的新访问；未知URL归属域名与A→B迁移尚未在本轮评价。','',
            '- [完整分项、混淆矩阵、选择及错误翻转](summary.json)',
            '- [全部无标签预测封存](predictions-complete.json)',
            '- [完整评分收据](complete.json)']
    return '\n'.join(lines)+'\n'


def evaluate(home,book,final_endpoints,model_seal):
    import torch
    from . import linear,network,test_data
    started=perf_counter()
    accepted=_models(home,book,final_endpoints,model_seal)
    packages=_label_packages(book)
    path=Path(home)/'evaluation'
    path.mkdir(exist_ok=False)
    predictions=[]
    for rid,scope in book['scopes'].items():
        for rep,arms in REP_ARMS.items():
            raw=test_data.read_post(book,rid,rep,model_seal)
            for arm in (*arms,'Post-LR'):
                for seed in (None,) if arm=='Post-LR' else c.FINAL_SEEDS:
                    endpoint=accepted[rid,rep,arm,seed]
                    state=torch.load(c.checked(endpoint['model']),map_location='cuda:0',weights_only=True)
                    c.require(set(state)==({'state','mu','scale'} if arm=='Post-LR' else {'inference','mu','scale'}),
                              'inference container has only post parameters and post scale')
                    z=linear.standardize(raw,state['mu'],state['scale'])
                    with torch.inference_mode():
                        scores=(linear.predict(state['state'],z) if arm=='Post-LR'
                                else network.predict(state['inference'],z.float())).double()
                        probabilities=scores.softmax(-1)
                    c.require(scores.shape==probabilities.shape==(len(scope['test']),len(scope['classes']))
                              and torch.isfinite(scores).all() and torch.isfinite(probabilities).all(),
                              'finite frozen final class scores and probabilities')
                    predictions.extend(dict(scope=rid,session_id=sid,representation=rep,arm=arm,seed=seed,
                        logits=a,probabilities=b) for sid,a,b in zip(scope['test'],scores.tolist(),probabilities.tolist(),strict=True))
    c.require(len(predictions)==ROWS,'all32640 predictions before score truth')
    frozen=c.put(path/'predictions.json',predictions)
    barrier=c.put(path/'predictions-complete.json',dict(passed=True,models=model_seal,predictions=frozen,
                  rows=ROWS,labels_read=False,test_pre_reads=0))
    c.read(barrier,'complete prediction barrier before labels')
    c.event('B1_all_prediction_barrier_verified',barrier=barrier,rows=ROWS)
    for rid,scope in book['scopes'].items():
        labels=c.read(packages[rid]['label'],'separate score labels after all predictions')
        key='content_id' if scope['label']=='url' else 'domain'
        c.require(set(labels)=={'ids','label'} and labels['ids']==scope['test']
                  and labels['label']==[book['by_id'][sid][key] for sid in scope['test']],
                  'exact scoring label members and order')
        c.event('B1_outer_label',role_id=rid,rows=len(labels['ids']),barrier=barrier,test_pre_reads=0)
    measured=score(book,c.read(frozen))
    measured['timing']=dict(evaluation_seconds=perf_counter()-started)
    summary=c.put(path/'summary.json',measured)
    output=path/'report.md'
    c.first.atomic(output,report(measured).encode('utf-8'))
    completed=c.put(path/'complete.json',dict(passed=True,models=model_seal,predictions=barrier,
                    summary=summary,report=c.desc(output),test_pre_reads=0,
                    evaluation_seconds=perf_counter()-started))
    return dict(complete=completed,predictions=barrier,summary=summary,report=c.desc(output),prediction_rows=ROWS)
