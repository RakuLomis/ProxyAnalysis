"""Synthetic B1 scoring and 680-model/32640-prediction release-barrier tests."""

from copy import deepcopy
from math import log
from pathlib import Path
import tempfile
from unittest.mock import patch

import numpy as np

from eval.proxytracer_stage1 import splits
from . import common as c, full_score as f


def fixture():
    visits, content = [], 0
    for domain in splits.DOMAINS:
        for number in range(10 if domain == 'youtube.com' else 5):
            for protocol in splits.PROTOCOLS:
                for repeat in splits.REPEATS:
                    visits.append(dict(session_id=f'{content:02}-{protocol}-{repeat}',
                        content_id=f'url-{content:02}',domain=domain,url=f'https://{domain}/{number}',
                        protocol=protocol,repetition=repeat,fold=number%5))
            content += 1
    scopes={s['id']:s for s in splits.build(visits) if s['stage'] in ('S1','S2')}
    return dict(scopes=scopes,by_id={r['session_id']:r for r in visits},certificates={})


def _predictions(book):
    rows=[]
    for rid,rep,arm,seed in sorted(f.expected_models(book),key=lambda v:(v[0],v[1],v[2],-1 if v[3] is None else v[3])):
        scope=book['scopes'][rid]
        for sid in scope['test']:
            visit=book['by_id'][sid]
            truth=scope['classes'].index(visit['content_id' if scope['label']=='url' else 'domain'])
            k=len(scope['classes'])
            guess=(truth+1)%k if arm=='Post-SUP' and visit['repetition']==1 else truth
            p=np.full(k,.1/(k-1));p[guess]=.9
            rows.append(dict(scope=rid,session_id=sid,representation=rep,arm=arm,seed=seed,
                             probabilities=p.tolist(),logits=np.log(p).tolist()))
    return rows


def _refused(call):
    try:
        call()
    except RuntimeError:
        return True
    return False


def _score_checks(book):
    rows=_predictions(book)
    summary=f.score(book,rows)
    assert summary['prediction_rows']==32640 and len(summary['overall'])==28
    assert len(summary['primary_contrasts'])==12 and len(summary['input_comparisons'])==8
    assert len(summary['worst_deployment'])==28 and len(summary['flip_rows'])==17280
    assert len(summary['metrics_by_seed'])==68
    repairs=sum(r['repaired'] for r in summary['flips_by_seed'] if r['reference']=='Post-SUP')
    assert repairs==1440
    assert sum(r['added_errors'] for r in summary['flips_by_seed'])==0
    for row in summary['overall']:
        assert abs(row['accuracy']-(.75 if row['arm']=='Post-SUP' else 1.)) < 1e-12
        if row['arm']!='Post-SUP':
            assert abs(row['macro_F1']-1.)<1e-12 and abs(row['CE']+log(.9))<1e-12
        if row['arm']=='Post-LR':
            assert row['fixed_reference']
    broken={'missing_prediction':rows[:-1],
            'duplicate_prediction':[rows[1]]+rows[1:],
            'label_in_prediction':[dict(rows[0],label='leak')]+rows[1:],
            'wrong_class_probabilities':[dict(rows[0],probabilities=[0.]*len(rows[0]['probabilities']))]+rows[1:],
            'score_probability_mismatch':[dict(rows[0],logits=[0.]*len(rows[0]['logits']))]+rows[1:]}
    for name,value in broken.items():
        assert _refused(lambda:f.score(book,value)), name
    # A finite risk of1000 does not require clipping an underflowed probability.
    logits=[0.,-1000.,-1001.,-1002.,-1003.]
    measured=f._metrics([(1,[1.,0.,0.,0.,0.],logits)],list(range(5)))
    assert measured['CE']==1000. and measured['Brier']==2.
    assert 'STAT178' in f.report(summary)
    return dict(passed=True,predictions=32640,summary_cells=28,primary_contrasts=12,
                known_repairs=repairs,flip_rows=17280,rejected=list(broken),
                fixed_LR_not_seed_replicated=True,stable_unclipped_logit_CE=True)


def _barrier_checks(book):
    from eval.pcst_connection_crps_audit.runtime import numeric_runtime
    torch,_=numeric_runtime()
    from . import network,linear,test_data
    registry,reads,writes,events,post_reads={ },[],[],[],[]

    def descriptor(path):
        return dict(path=Path(path).relative_to(c.ROOT).as_posix(),sha256='synthetic-only')

    def put(path,value,**kwargs):
        ref=descriptor(path)
        assert ref['path'] not in registry
        registry[ref['path']]=value
        writes.append(ref['path'])
        return ref

    def read(value,why='metadata'):
        key=value['path'] if isinstance(value,dict) else Path(value).relative_to(c.ROOT).as_posix()
        if why=='separate score labels after all predictions':
            assert len(post_reads)==80
            assert any(p.endswith('evaluation/predictions-complete.json') for p in writes)
        reads.append((key,why))
        return registry[key]

    def checked(value,why='source'):
        assert value['path'] in registry
        return c.ROOT/value['path']

    def load(path,**kwargs):
        raw=registry[Path(path).relative_to(c.ROOT).as_posix()]
        d,k=raw['dimensions'],raw['classes']
        value=dict(mu=torch.zeros(d,device='cuda',dtype=torch.float64),
                   scale=torch.ones(d,device='cuda',dtype=torch.float64))
        value['state' if raw['arm']=='Post-LR' else 'inference']=dict(classes=k)
        return value

    def predict(state,x):
        return torch.zeros((len(x),state['classes']),device='cuda',dtype=x.dtype)

    def post(book,rid,rep,barrier):
        assert sum(why=='final endpoint identity and numerical audit' for _,why in reads)==680
        assert events[0]['operation']=='B1_all_model_barrier_verified'
        post_reads.append((rid,rep))
        return torch.zeros((len(book['scopes'][rid]['test']),178 if rep=='STAT178' else 6),
                           device='cuda',dtype=torch.float64)

    with tempfile.TemporaryDirectory(prefix='B1-score-synthetic-',dir=c.OUT) as temporary:
        home=Path(temporary)
        nn,lr,models,packages=[],[],[],{}
        for rid,scope in book['scopes'].items():
            field='content_id' if scope['label']=='url' else 'domain'
            packages[rid]=dict(label=put(home/(rid+'-labels.json'),
                dict(ids=scope['test'],label=[book['by_id'][sid][field] for sid in scope['test']])))
            for rep,arms in f.REP_ARMS.items():
                for arm in (*arms,'Post-LR'):
                    choice=dict(role_id=rid,representation=rep,arm=arm,recipe_id='L2' if arm=='Post-LR' else 'C0',
                                step=0 if arm=='Post-LR' else 120,updates=0 if arm=='Post-LR' else 120 if arm=='Post-SUP' else 1320)
                    if arm=='Post-LR':choice.update(lambda_x=.0025)
                    else:choice.update(lr=c.RECIPES[0]['lr'],gamma=c.RECIPES[0]['gamma'])
                    (lr if arm=='Post-LR' else nn).append(choice)
                    for seed in (None,) if arm=='Post-LR' else c.FINAL_SEEDS:
                        uid=(f'{rid}-final-{rep}-Post-LR' if arm=='Post-LR' else f'{rid}-final-{rep}-{arm}-{seed}')
                        d,k=178 if rep=='STAT178' else 6,len(scope['classes'])
                        model=put(home/'models'/(uid+'.pt'),dict(dimensions=d,classes=k,arm=arm))
                        context=dict(role_id=rid,representation=rep,arm=arm,seed=seed,
                                     recipe_id=choice['recipe_id'],step=choice['step'],updates=choice['updates'])
                        audit=dict(dimensions=d,classes=k)
                        if arm=='Post-LR':
                            context['lambda_x']=.0025
                            audit.update(accepted=True,row_count=len(scope['train']),lambda_x=.0025,bias_regularized=False,
                                         max_gradient=0.,objective_replay_error=0.,gradient_replay_error=0.,
                                         penalty_convention='lambda*sum(weight^2)',internally_refitted_scaler=False)
                        else:
                            lengths={1:120} if arm=='Post-SUP' else {1:1200,2:120}
                            audit.update(passed=True,production_schedule=True,final_step=120,arm=arm,seed=seed,
                                rows=len(scope['train']),lr=choice['lr'],gamma=choice['gamma'],steps_per_phase=1200,
                                execution='graph',independent_models=1,CE_updates=120,SSL_updates=0 if arm=='Post-SUP' else 1200,
                                adam_state_reset=2 in lengths,phases=[dict(phase=p,steps=n) for p,n in lengths.items()],
                                exposure={str(p):dict(epochs=n//(len(scope['train'])//30),visits=len(scope['train']),
                                  each_visit_exposures=n*30//len(scope['train']),rows_per_step=30) for p,n in lengths.items()})
                        metadata=put(home/'models'/(uid+'.json'),dict(passed=True,context=context,model=model,
                            selection_choice=choice,train_ids=scope['train'],classes=scope['classes'],representation=rep,
                            pure_post_inference=True,audit=audit))
                        models.append(dict(uid=uid,model=model,metadata=metadata,**context))
        selected=put(home/'selection-complete.json',dict(passed=True,neural=nn,linear=lr,test_post_reads=0,test_label_reads=0))
        contract=put(home/'contract.json',dict(passed=True,experiment='ProxyTracer-B1-A',roles=list(book['scopes']),
             execution='graph',concurrency=1,final_seeds=list(c.FINAL_SEEDS),test_pre_allowed=False,
             plan=descriptor(c.PLAN),recipes=list(c.RECIPES),LR_lambdas=list(c.LR_LAMBDAS),selection_seed=c.SELECT_SEED))
        mandatory=('common','data','features','network','trainer','linear','selection','full','full_score','test_data')
        manifest=[]
        for name in mandatory:
            live=put(c.ROOT/f'eval/proxytracer_baseline/{name}.py',dict(synthetic_source=True))
            archived=put(home/f'source-snapshot/eval/proxytracer_baseline/{name}.py',dict(synthetic_source=True))
            manifest.append(dict(live=live,archived=archived))
        source=put(home/'source.json',manifest)
        seal=put(home/'models-complete.json',dict(passed=True,stage='B1-A-all-models-complete',endpoints=models,
                 selection=selected,contract=contract,source=source,all_test_post_reads=0,all_test_label_reads=0))
        package_ref=put(home/'old-packages.json',packages)
        old_models=put(home/'old-models.json',dict(packages=package_ref))
        old_complete=put(home/'old-complete.json',dict(models=old_models))
        book=deepcopy(book);book['certificates']['stage1_complete']=old_complete
        writes.clear()
        with patch.object(c,'read',side_effect=read),patch.object(c,'checked',side_effect=checked),\
             patch.object(c,'desc',side_effect=descriptor),patch.object(c,'put',side_effect=put),\
             patch.object(c,'event',side_effect=lambda operation,**kw:events.append(dict(operation=operation,**kw))),\
             patch.object(c.first,'atomic'),patch.object(torch,'load',side_effect=load),\
             patch.object(network,'predict',side_effect=predict),patch.object(linear,'predict',side_effect=predict),\
             patch.object(test_data,'read_post',side_effect=post):
            out=f.evaluate(home,book,models,seal)
            assert out['prediction_rows']==32640 and len(post_reads)==80
            assert sum(why=='separate score labels after all predictions' for _,why in reads)==40
            frozen=registry[out['predictions']['path']]
            assert frozen['rows']==32640 and frozen['labels_read'] is False
            assert registry[out['summary']['path']]['passed']
            assert len(registry[frozen['predictions']['path']])==32640
            original=registry[seal['path']]
            registry[seal['path']]=dict(original,endpoints=models[:-1])
            assert _refused(lambda:f._models(home,book,models,seal))
            registry[seal['path']]=original
            endpoint=models[0]
            meta=registry[endpoint['metadata']['path']]
            rejections=[]
            for field,value in (('lr',.123),('gamma',.123),('execution','eager'),('independent_models',4)):
                bad=deepcopy(meta);bad['audit'][field]=value
                registry[endpoint['metadata']['path']]=bad
                assert _refused(lambda:f._models(home,book,models,seal)),field
                rejections.append(field)
            bad=deepcopy(meta);bad['train_ids']=[scope['test'][0]]+meta['train_ids'][1:]
            registry[endpoint['metadata']['path']]=bad
            assert _refused(lambda:f._models(home,book,models,seal))
            rejections.append('train_members')
            registry[endpoint['metadata']['path']]=meta
            saved_source=registry[source['path']]
            registry[source['path']]=[]
            assert _refused(lambda:f._models(home,book,models,seal))
            registry[source['path']]=saved_source
            rejections.append('empty_source')
    return dict(passed=True,synthetic_only=True,models_before_post=680,post_partitions=80,
                predictions_before_labels=32640,label_partitions=40,malformed_model_rejections=rejections,
                incomplete_barrier_rejected=True,real_numeric_source_reads=0,real_model_loads=0,
                new_training=0,inference_fixture='mock logits with actual CUDA64 post scaling and softmax')


def run():
    book=fixture()
    return dict(passed=True,synthetic_only=True,scoring=_score_checks(book),barriers=_barrier_checks(book))


if __name__=='__main__':
    print(run())
