"""Complete synthetic selection, task barriers, resume and closeout checks."""
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timedelta,timezone
import math,json
from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_q1.test_run import synthetic_book
from . import run


class FakeClock:
    hard,reserve=21600,900
    def guard(self):pass
    def activity(self):return 2.
    def seal_events(self):pass
    def set_module(self,m):self.module=m


def run_synthetic(home):
    home=Path(home).absolute();home.mkdir(parents=True,exist_ok=False);clock=FakeClock()
    with patch.object(c,'OUT',home):
        cref=c.put(home/'contract.json',dict(synthetic=True));journal=run.Journal(home/'scheduler',cref,clock)
        book=synthetic_book();byid={v['session_id']:v for v in book['visits']};calls=[]
        def fake_fit(book,module,method,inner,recipe,points,seed,journal,p0,clock,engineering):
            scope=next(s for s in book['scopes'] if s['id']==run.SCOPES[module])
            calls.append((module,method,inner,recipe['id']))
            reader=type('Reader',(),{'scope':scope,'validation':[byid[s] for s in scope['train'] if byid[s]['repetition']==inner]})()
            return dict(synthetic=True),reader
        def fake_oof(module,method,recipe,inner,epoch,receipt,reader,journal,clock):
            key=f'{module}-{method}-i{inner}-{recipe["id"]}-E{epoch}';rows=[]
            for v in reader.validation:
                y=reader.scope['classes'].index(v['content_id'] if module=='URL' else v['domain'])
                ell=[-3.]*len(reader.scope['classes']);ell[y]=3.;total=sum(math.exp(x) for x in ell)
                rows.append(dict(session_id=v['session_id'],inner_repeat=inner,logits=ell,
                                 probabilities=[math.exp(x)/total for x in ell]))
            journal.state['oof'][key]=c.put(home/module/method/'oof'/(key+'.json'),dict(rows=rows));journal.seal()
        def fake_final(book,module,selections,finals,journal,clock):
            assert set(finals)==set(selections)=={'SV','PV'}
            assert selections['SV']['stage_b_epochs']==40 and selections['PV']['stage_b_epochs']==20
            assert all(v['recipe_id']=='Conservative-rate' for v in selections.values())
            ref=c.put(home/module/'complete.json',dict(synthetic=True,selections=selections))
            journal.state['modules'][module]={'complete':ref};journal.seal();return ref
        engineering={'timing_by_layer':{k:{'max_step_seconds':.1} for k in ('inner','final')}}
        with patch.object(run,'fit_job',fake_fit),patch.object(run,'oof_job',fake_oof),\
             patch.object(run,'final_task',fake_final),patch.object(run,'check_sources',lambda *args:None):
            result=run.run_modules(book,engineering,journal,{},clock)
        assert result['passed'] and len(calls)==28 and len(journal.state['oof'])==72
        assert sum(x[2] is None for x in calls)==4 and len(journal.state['selections'])==4
        restored=run.Journal(home/'scheduler',cref,clock);assert restored.state==journal.state
        with patch.object(run,'fit_job',side_effect=AssertionError('completed fit should not rerun')):
            run.run_modules(book,engineering,restored,{},clock)
        artifact=c.put(home/'barrier-artifact.json',dict(synthetic=True));ids={m:c.digest({'model':m}) for m in run.METHODS}
        finals={m:{'complete':artifact} for m in run.METHODS};configuration={'scope_id':run.SCOPES['DOM']}
        state=run.task_pipeline(home/'barrier',configuration,ids,finals,{},None,clock)
        def reject(action):
            try:action()
            except (ValueError,RuntimeError):return
            raise AssertionError('forbidden early read accepted')
        reject(lambda:state.authorize('test_post'))
        state.register_model('SV',ids['SV'],artifact);reject(lambda:state.seal_models())
        # Deterministically recover a record written before a journal update.
        state=run.task_pipeline(home/'barrier',configuration,ids,finals,{},None,clock)
        assert set(state.models)=={'SV'}
        state.register_model('PV',ids['PV'],artifact);state.seal_models()
        state.register_prediction('SV','SV',artifact);reject(lambda:state.authorize('test_labels'))
        state.register_prediction('PV','PV',artifact);state.seal_predictions();state.seal_score(artifact)
        restored_state=run.task_pipeline(home/'barrier',configuration,ids,finals,{'SV':artifact,'PV':artifact},artifact,clock)
        assert restored_state.state()=='scored'
        restored_state.seal_models();restored_state.seal_predictions();restored_state.seal_score(artifact)
        reject(lambda:run.admit(clock,engineering,99999999,level='module'))
    return dict(passed=True,synthetic_B_fit_calls=28,inner_fits=24,final_fits=4,OOF_blocks=72,
        logical_OOF_rows=2160,selections=4,two_models_before_test_post=True,two_predictions_before_labels=True,
        unjournaled_deterministic_model_record_recovered=True,scored_pipeline_resumed=True,
        unknown_numeric_files_not_fresh_certified=True,complete_module_skip=True,real_training=0,real_traffic_reads=0)


def closeout_synthetic(home):
    from . import launch
    root=Path(home).absolute();out=root/'outputs/proxytracer-ptt-full/q3/run-01'
    with patch.object(launch,'ROOT',root),patch.object(launch,'OUT',out):
        launch.put(out/'control/resource-contract.json',dict(new_activity_start=(datetime.now(timezone.utc)-timedelta(seconds=10)).isoformat(),hard_seconds=21600))
        fits={}
        for i in range(28):
            model=launch.put(out/'fits'/str(i)/'complete.json',dict(production_complete=True,
                physical_stage_b_updates=2,arm='Full-P' if i%2 else 'Full-SUP'))
            close=launch.put(out/'fits'/str(i)/'closeout.json',dict(passed=True))
            receipt=launch.put(out/'fits'/str(i)/'receipt.json',dict(complete=model,closeout=close))
            fits[str(i)]={'receipt':receipt}
        checkpoint=launch.put(out/'scheduler/checkpoint.json',dict(state={'fits':fits,'supplement_A':{}}))
        launch.put(out/'scheduler/current.json',dict(checkpoint=checkpoint));modules={}
        for name in ('DOM','URL'):
            score=launch.put(out/name/'summary.json',dict(methods={k:dict(macro_F1=.2,accuracy=.2,CE=1.,Brier=.8)
                for k in ('SL','PL','SV','PV','STAT178_LR')}))
            selection=launch.put(out/name/'selection.json',dict(synthetic=True))
            pred=launch.put(out/name/'prediction.json',dict(rows=[{}]*30))
            report=launch.put(out/name/'report.json',dict(synthetic=True))
            modules[name]=launch.put(out/name/'complete.json',dict(score=score,
                selections={'SV':selection,'PV':selection},predictions={'SV':pred,'PV':pred},report=report))
        launch.put(out/'complete.json',dict(passed=True,modules=modules))
        result=launch.finalize([{'gpu_percent':1.,'memory_MiB':1.}],0,'business')
        value=launch.checked(result)
        assert value['passed'] and value['training_pipelines']==28 and value['physical_B_updates']==56
        assert value['logical_test_predictions']==120 and value['independent_test_visits']==30
    return dict(passed=True,no_real_training=True,full_closeout_schema_replayed=True)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--home',type=Path,required=True);args=parser.parse_args()
    result=run_synthetic(args.home/'scheduler')
    result['closeout']=closeout_synthetic(args.home/'closeout-fixture')
    (args.home/'complete.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))
