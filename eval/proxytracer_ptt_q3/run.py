"""Finite Q3 four-cell comparison: two old cells, two new visit-head cells."""
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import gc,json,math,sys

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT/'src') not in sys.path:sys.path.insert(0,str(ROOT/'src'))
from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.pipeline import _checked
from eval.proxytracer_ptt_q2.run import prediction_rows

SCOPES={'DOM':'S1-DOM-vless-1','URL':'S1-URL-vless-1'}
METHODS={'SV':dict(arm='Full-SUP',points=(40,100,200)),
         'PV':dict(arm='Full-P',points=(20,50,100))}
INNER_SEED,FINAL_SEED=20261112,20261113


def read_ref(ref,guard=lambda:None):return c.read(_checked(ref,guard),ref['sha256'])


def task_pipeline(home,configuration,modelids,finals,predrefs,score_ref,clock):
    """Recover only deterministic metadata derived from sealed endpoint refs."""
    from eval.proxytracer_ptt_q2.run import _deterministic_ref
    from eval.proxytracer_ptt_full.pipeline import PipelineState
    home=Path(home)
    if not c.fs(home/'contract.json').exists():
        return PipelineState.create(home,configuration,modelids,['SV','PV'],guard=clock.guard)
    contract=_deterministic_ref(home/'contract.json',dict(schema='PTT-pipeline-state-v1',
        configuration=configuration,model_identities=modelids,prediction_keys=['SV','PV']),clock)
    models={};predictions={};barriers={}
    for method in METHODS:
        path=home/'models'/(method+'.json')
        if c.fs(path).exists():models[method]=_deterministic_ref(path,dict(kind='model',key=method,
            identity=modelids[method],artifact=finals[method]['complete'],contract=contract),clock)
    if c.fs(home/'models-complete.json').exists():
        c.require(set(models)==set(METHODS),'complete known model record set')
        barriers['models']=_deterministic_ref(home/'models-complete.json',dict(passed=True,kind='models',
            contract=contract,records=[models[k] for k in sorted(models)]),clock)
    for method in METHODS:
        path=home/'predictions'/(method+'.json')
        if c.fs(path).exists():
            c.require(method in predrefs and 'models' in barriers,'known prediction reference before recovery')
            predictions[method]=_deterministic_ref(path,dict(kind='prediction',key=method,model_key=method,
                artifact=predrefs[method],contract=contract,models_seal=barriers['models']),clock)
    if c.fs(home/'predictions-complete.json').exists():
        c.require(set(predictions)==set(METHODS),'complete known prediction records')
        barriers['predictions']=_deterministic_ref(home/'predictions-complete.json',dict(passed=True,
            kind='predictions',contract=contract,records=[predictions[k] for k in sorted(predictions)],
            models_seal=barriers['models']),clock)
    if c.fs(home/'score-complete.json').exists():
        c.require(score_ref is not None and 'predictions' in barriers,'known score before recovery')
        barriers['score']=_deterministic_ref(home/'score-complete.json',dict(passed=True,kind='score',
            contract=contract,artifact=score_ref,models_seal=barriers['models'],predictions_seal=barriers['predictions']),clock)
    return PipelineState.resume(home,contract,configuration,endpoint_refs=list(models.values())+list(predictions.values()),
                                barrier_refs=barriers,guard=clock.guard)


def check_sources(p0,clock):
    source=read_ref(p0['files']['sources'],clock.guard)
    seen=set()
    for entry in source['files']:
        ref=entry.get('live',entry);_checked(ref,clock.guard);seen.add(ref['path'])
    c.require(all((Path(__file__).parent/name).relative_to(c.ROOT).as_posix() in seen
                  for name in ['run.py','reader.py','runtime.py','model.py','trainer.py','fit.py','evaluation.py','scoring.py']),
              'complete Q3 executed source frozen')


class Journal:
    def __init__(self,home,contract_ref,clock):
        self.home,self.contract_ref,self.clock=Path(home),contract_ref,clock
        self.sequence,self.previous=0,None
        self.state={k:{} for k in ['fits','oof','selections','modules','supplement_A']}
        pointer=self.home/'current.json'
        if c.fs(pointer).exists():
            ref=c.read(pointer)['checkpoint'];head=read_ref(ref,clock.guard);value=head
            while True:
                c.require(value['contract']==contract_ref,'same Q3 scheduler contract')
                if value['previous'] is None:
                    c.require(value['sequence']==1,'initial checkpoint');break
                prior=read_ref(value['previous'],clock.guard)
                c.require(prior['sequence']+1==value['sequence'],'unbroken journal chain');value=prior
            self.sequence,self.previous,self.state=head['sequence'],ref,head['state']

    def seal(self):
        self.clock.guard();self.sequence+=1
        ref=c.put(self.home/'checkpoints'/f'{self.sequence:06d}.json',dict(schema='PTT-Q3-scheduler-v1',
            sequence=self.sequence,previous=self.previous,contract=self.contract_ref,state=deepcopy(self.state),
            activity_seconds=self.clock.activity()))
        c.put(self.home/'current.json',dict(checkpoint=ref),replace=True)
        self.previous=ref;self.clock.seal_events();return ref


def admit(clock,engineering,steps,*,level,overhead=90.,A_steps=0):
    timing=engineering['timing_by_layer']
    rate=max(float(timing[k]['max_step_seconds']) for k in (('inner','final') if level=='module' else (level,)))
    needed=1.25*(rate*steps+float(engineering.get('supplement_A_max_step_seconds',11.))*A_steps)+overhead
    c.require(math.isfinite(needed) and needed<=clock.hard-clock.reserve-clock.activity(),
              f'Q3 complete-job cost exceeds remaining budget: {needed:.1f}s')
    return needed


def initialization(reader,recipe,seed,journal,p0,clock,engineering):
    if reader.arm!='Full-P':return None
    from .fit import resolve_q2_asset,MissingInitializationAsset,produce_stage_a_asset
    try:return resolve_q2_asset(reader,recipe,seed,guard=clock.guard)
    except MissingInitializationAsset:
        c.require(reader.inner_repeat is None and recipe['id']=='U1-rate' and seed==FINAL_SEED,
                  'only the predeclared final U1 A may be missing')
        key=f'final-U1-s{seed}'
        if key in journal.state['supplement_A']:return journal.state['supplement_A'][key]
        from .reader import InitializationReader
        admit(clock,engineering,0,level='final',A_steps=100,overhead=120.)
        check_sources(p0,clock)
        source_reader=InitializationReader(reader.book,reader.scope['id'],None,'Full-P',clock)
        asset=produce_stage_a_asset(source_reader,recipe,seed,
            home=c.OUT/'initializations'/key,microbatch=2048,execution='two_pass')
        journal.state['supplement_A'][key]=asset;journal.seal()
        return asset


def fit_job(book,module,method,inner,recipe,points,seed,journal,p0,clock,engineering):
    import torch
    from .reader import VisitReader
    from .fit import expected_context,fit_pipeline,verify_endpoint
    config=METHODS[method];reader=VisitReader(book,SCOPES[module],inner,config['arm'],clock)
    asset=initialization(reader,recipe,seed,journal,p0,clock,engineering)
    expected=expected_context(reader,recipe,seed,phase_b_epochs=points,init_asset=asset,
                              microbatch=2048,execution='two_pass')
    key=f'{module}-{method}-'+('final' if inner is None else f'i{inner}')+'-'+recipe['id']
    entry=journal.state['fits'].get(key)
    if entry and entry.get('receipt'):
        receipt=read_ref(entry['receipt'],clock.guard);request=read_ref(receipt['request'],clock.guard)
        c.require(request['expected']==expected,'same independently reconstructed Q3 fit')
        verify_endpoint(receipt['complete'],expected,purpose='production',closeout_ref=receipt['closeout'],guard=clock.guard)
        return receipt,reader
    admit(clock,engineering,max(points)*(3 if inner is None else 2),level='final' if inner is None else 'inner')
    check_sources(p0,clock)
    attempt=1 if entry is None else entry['attempt']+1
    home=c.OUT/module/method/'fits'/key/f'attempt-{attempt:03d}'
    c.require(not c.fs(home).exists(),'unknown fit directory cannot become an accepted endpoint')
    request=c.put(c.OUT/module/method/'requests'/f'{key}-a{attempt:03d}.json',
        dict(expected=expected,init_asset=asset,home=home.relative_to(c.ROOT).as_posix(),locked_before_fit=True))
    journal.state['fits'][key]=dict(attempt=attempt,request=request,receipt=None);journal.seal()
    result=fit_pipeline(reader,recipe,seed,phase_b_epochs=points,init_asset=asset,
                        microbatch=2048,execution='two_pass',home=home)
    check_sources(p0,clock)
    verification=verify_endpoint(result['complete_ref'],expected,purpose='production',
                                closeout_ref=result['closeout_ref'],guard=clock.guard)
    receipt=dict(request=request,complete=result['complete_ref'],closeout=result['closeout_ref'],
                 verification=verification,seconds=result['seconds'])
    receipt_ref=c.put(c.OUT/module/method/'receipts'/f'{key}-a{attempt:03d}.json',receipt)
    journal.state['fits'][key]['receipt']=receipt_ref;journal.seal()
    clock.event('q3_fit_accepted',scope=SCOPES[module],method=method,inner_repeat=inner,
                complete=result['complete_ref'],seconds=result['seconds'])
    torch.cuda.empty_cache();return receipt,reader


def oof_job(module,method,recipe,inner,epoch,receipt,reader,journal,clock):
    import torch
    from .evaluation import load_inference
    key=f'{module}-{method}-i{inner}-{recipe["id"]}-E{epoch}'
    complete=read_ref(receipt['complete'],clock.guard);request=read_ref(receipt['request'],clock.guard)
    expected=dict(scope=SCOPES[module],method=method,classes=reader.scope['classes'],inner_repeat=inner,
                  recipe_id=recipe['id'],epoch=epoch,complete=receipt['complete'],snapshot=complete['snapshots'][str(epoch)])
    if key not in journal.state['oof']:
        loaded=load_inference(receipt['complete'],expected['snapshot'],request['expected'],clock.guard,
            expected_classes=reader.scope['classes'],purpose='production',closeout_ref=receipt['closeout'])
        prediction=loaded.predict_cached(reader,reader.validation,split='validation')
        block=dict(expected,rows=prediction_rows(prediction,inner))
        journal.state['oof'][key]=c.put(c.OUT/module/method/'oof'/(key+'.json'),block);journal.seal()
        del loaded,prediction;gc.collect();torch.cuda.empty_cache()
    else:block=read_ref(journal.state['oof'][key],clock.guard)
    c.require({k:v for k,v in block.items() if k!='rows'}==expected and len(block['rows'])==30 and
              {r['session_id'] for r in block['rows']}=={r['session_id'] for r in reader.validation},'complete Q3 inner OOF')


def select_module(book,module,method,journal,clock):
    from eval.proxytracer_ptt_full.pipeline import candidate_library,choose_oof
    scope=next(s for s in book['scopes'] if s['id']==SCOPES[module]);byid={r['session_id']:r for r in book['visits']}
    candidates=[];sources=[]
    for candidate in candidate_library(METHODS[method]['arm']):
        rows=[]
        for inner in (2,3,4):
            key=f'{module}-{method}-i{inner}-{candidate["recipe_id"]}-E{candidate["stage_b_epochs"]}'
            ref=journal.state['oof'][key];sources.append(ref);rows+=read_ref(ref,clock.guard)['rows']
        candidates.append(dict(candidate,rows=rows))
    result=choose_oof(candidates,expected_ids=scope['train'],
        expected_inner_repeat={sid:byid[sid]['repetition'] for sid in scope['train']},
        deployment_by_id={sid:byid[sid]['protocol'] for sid in scope['train']},
        labels_by_id={sid:scope['classes'].index(byid[sid]['content_id' if scope['label']=='url' else 'domain']) for sid in scope['train']},
        classes=scope['classes'])
    value=dict(schema='PTT-Q3-selection-v1',scope=scope['id'],method=method,result=result,
               sources=sources,test_reads=0,final_seed=FINAL_SEED)
    key=module+'-'+method
    if key in journal.state['selections']:c.require(read_ref(journal.state['selections'][key],clock.guard)==value,'same selection')
    else:
        journal.state['selections'][key]=c.put(c.OUT/module/method/'selection.json',value);journal.seal()
    return result['chosen']['candidate'],scope


def training_metrics(reader,receipt,clock,home):
    import torch,numpy as np
    from .evaluation import load_inference
    from .model import forward_visits
    from .scoring import _rows_metrics
    complete=read_ref(receipt['complete'],clock.guard);request=read_ref(receipt['request'],clock.guard)
    target=home/'evaluation/train-diagnostic.json'
    if c.fs(target).exists():
        value=c.read(target);c.require(value['complete']==receipt['complete'],'same saved train diagnostic');return c.desc(target)
    loaded=load_inference(receipt['complete'],next(iter(complete['snapshots'].values())),request['expected'],clock.guard,
        expected_classes=reader.scope['classes'],closeout_ref=receipt['closeout'])
    before={n:v.clone() for n,v in loaded.model.named_buffers()};rows=[]
    with torch.inference_mode():
        for start in range(0,len(reader.train),30):
            members=reader.train[start:start+30]
            view,ci,cv=reader.batch_rows(members,'post',loaded.codec,split='train')
            ell,_=forward_visits(loaded.model,view,ci,cv,len(members),microbatch=2048,guard=clock.guard)
            ell=ell.double();p=ell.softmax(1)
            rows+=prediction_rows(dict(ids=[r['session_id'] for r in members],logits=ell,probabilities=p))
    c.require(all(torch.equal(before[n],v) for n,v in loaded.model.named_buffers()),'frozen training diagnostic buffers')
    value=_rows_metrics(rows,reader.scope,{r['session_id']:r for r in reader.book['visits']});labels=value.pop('labels')
    counts=np.bincount(labels,minlength=len(reader.scope['classes']));mass=1/(len(counts)*counts[np.array(labels)])
    ell=np.array([r['logits'] for r in rows]);shift=ell-ell.max(1,keepdims=True);logp=shift-np.log(np.exp(shift).sum(1,keepdims=True))
    value['CE_class_equal']=float(-mass@logp[np.arange(len(labels)),labels])
    result=c.put(target,dict(passed=True,complete=receipt['complete'],metrics=value,rows=len(rows),
        split='train_post',used_for_selection=False,weights_unchanged=True,buffers_unchanged=True,pre_numeric_reads=0))
    del loaded;gc.collect();torch.cuda.empty_cache();return result


def final_task(book,module,selections,finals,journal,clock):
    import torch
    from .evaluation import load_inference
    from .reader import VisitReader
    from .scoring import score_module,render_report
    home=c.OUT/module;scope=next(s for s in book['scopes'] if s['id']==SCOPES[module])
    info=journal.state['modules'].setdefault(module,{})
    modelids={m:read_ref(finals[m]['complete'],clock.guard)['identity_sha256'] for m in METHODS}
    config=dict(experiment='PTT-Q3',scope_id=scope['id'],scope_ids=[scope['id']],module=module,
                model_count=2,test_rows_per_model=30,readout='visit_after_pool',contract=journal.contract_ref)
    state=task_pipeline(home/'pipeline',config,modelids,finals,info.get('predictions',{}),info.get('score'),clock)
    info['pipeline']=state.contract_ref;journal.seal()
    for method in METHODS:
        if method not in state.models:state.register_model(method,modelids[method],finals[method]['complete'])
    modelseal=state.seal_models()
    info['endpoint_refs']=list(state.models.values());info['barrier_refs']={'models':modelseal};journal.seal()
    blocks={};byid={r['session_id']:r for r in book['visits']}
    for method in METHODS:
        receipt=finals[method];request=read_ref(receipt['request'],clock.guard);complete=read_ref(receipt['complete'],clock.guard)
        reader=VisitReader(book,scope['id'],None,METHODS[method]['arm'],clock)
        diag=training_metrics(reader,receipt,clock,home/method)
        info.setdefault('train_metrics',{})[method]=diag;journal.seal()
        predref=info.get('predictions',{}).get(method)
        if predref is None:
            loaded=load_inference(receipt['complete'],next(iter(complete['snapshots'].values())),request['expected'],clock.guard,
                expected_classes=scope['classes'],closeout_ref=receipt['closeout'])
            pred=loaded.predict_cached(reader,[byid[s] for s in scope['test']],split='test',pipeline_state=state)
            block=dict(scope=scope['id'],method=method,classes=scope['classes'],model=receipt['complete'],
                snapshot=loaded.snapshot_ref,models_seal=modelseal,labels_read=False,rows=prediction_rows(pred))
            predref=c.put(home/method/'outer-predictions.json',block)
            info.setdefault('predictions',{})[method]=predref;journal.seal()
            del loaded,pred;gc.collect();torch.cuda.empty_cache()
        else:block=read_ref(predref,clock.guard)
        c.require(block['model']==receipt['complete'] and block['models_seal']==modelseal,'matching final model prediction')
        blocks[method]=block
        if method not in state.predictions:state.register_prediction(method,method,predref)
        info['endpoint_refs']=list(state.models.values())+list(state.predictions.values());journal.seal()
    predseal=state.seal_predictions();info['barrier_refs']['predictions']=predseal;journal.seal()
    if 'score' not in info:
        info['score']=score_module(book,scope,blocks,clock,home,pipeline_state=state);journal.seal()
    scoreseal=state.seal_score(info['score']);info['barrier_refs']['score']=scoreseal;journal.seal()
    score=read_ref(info['score'],clock.guard)
    report=render_report(home,score,selections,info['train_metrics'])
    result=dict(passed=True,module=module,scope=scope['id'],models={m:finals[m]['complete'] for m in METHODS},
        selections={m:journal.state['selections'][module+'-'+m] for m in METHODS},score=info['score'],
        predictions=info['predictions'],model_seal=modelseal,predictions_seal=predseal,report=report,
        test_pre_reads=0,physical_test_visits=30,logical_new_test_predictions=60,activity_seconds=clock.activity())
    if 'complete' not in info:info['complete']=c.put(home/'complete.json',result);journal.seal()
    return info['complete']


def run_modules(book,engineering,journal,p0,clock):
    from eval.proxytracer_ptt_full.pipeline import RECIPES
    for module in ['DOM','URL']:
        if journal.state['modules'].get(module,{}).get('complete'):
            read_ref(journal.state['modules'][module]['complete'],clock.guard);continue
        clock.set_module(module);check_sources(p0,clock)
        needed=0
        for method,cfg in METHODS.items():
            for inner in (2,3,4):
                for recipe in RECIPES:
                    key=f'{module}-{method}-i{inner}-{recipe["id"]}'
                    if not journal.state['fits'].get(key,{}).get('receipt'):needed+=max(cfg['points'])*2
            selected=journal.state['selections'].get(module+'-'+method)
            chosen=read_ref(selected,clock.guard)['result']['chosen']['candidate'] if selected else None
            key=f'{module}-{method}-final-'+chosen['recipe_id'] if chosen else None
            if key is None or not journal.state['fits'].get(key,{}).get('receipt'):
                needed+=(chosen['stage_b_epochs'] if chosen else max(cfg['points']))*3
        admit(clock,engineering,needed,level='module',overhead=180.)
        selections={};finals={}
        for method,cfg in METHODS.items():
            for inner in (2,3,4):
                for recipe in RECIPES:
                    receipt,reader=fit_job(book,module,method,inner,recipe,cfg['points'],INNER_SEED,journal,p0,clock,engineering)
                    for epoch in cfg['points']:oof_job(module,method,recipe,inner,epoch,receipt,reader,journal,clock)
                    del reader;gc.collect()
            candidate,_=select_module(book,module,method,journal,clock);selections[method]=candidate
        # Both final model endpoints precede any new task test-post read.
        for method,candidate in selections.items():
            recipe=next(r for r in RECIPES if r['id']==candidate['recipe_id'])
            finals[method],reader=fit_job(book,module,method,None,recipe,(candidate['stage_b_epochs'],),
                FINAL_SEED,journal,p0,clock,engineering);del reader
        ref=final_task(book,module,selections,finals,journal,clock)
        print('Q3',module,'COMPLETE',ref,flush=True)
    return dict(passed=True,modules={k:v['complete'] for k,v in journal.state['modules'].items()},
        new_B_fits=28,independent_test_visits=30,logical_new_test_predictions=120,
        complete_four_outer_folds=False,activity_seconds=clock.activity())


def main():
    from .runtime import activate
    clock=activate()
    try:
        clock.set_stage('business');_,runtime=c.numeric_runtime()
        p0=c.read(c.OUT/'p0/complete.json');check_sources(p0,clock)
        engineering=c.read(c.OUT/'engineering/complete.json');c.require(engineering['passed'],'engineering accepted')
        book=read_ref(p0['files']['inventory'],clock.guard)
        journal=Journal(c.OUT/'scheduler',p0['files']['contract'],clock)
        result=run_modules(book,engineering,journal,p0,clock);result['runtime']=runtime
        c.put(c.OUT/'complete.json',result)
        clock.progress('Q3-completed',modules=['DOM','URL'])
    except BaseException as error:
        import traceback
        clock.closing=True
        c.put(c.OUT/'stops'/('run-'+datetime.now().strftime('%Y%m%dT%H%M%S')+'.json'),
            dict(reason=str(error),traceback=traceback.format_exc(),activity_seconds=clock.activity(),
                 old_results_preserved=True))
        raise
    finally:clock.closing=True;clock.seal_events()


if __name__=='__main__':main()
