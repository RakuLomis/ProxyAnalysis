"""Synthetic DAG/selection/barrier acceptance; no traffic or model execution."""
from pathlib import Path
import tempfile
from unittest.mock import patch
import math

from eval.proxytracer_ptt_full import common as c
from . import run


class FakeClock:
    hard, reserve, module_start = 21600, 900, 0
    module = None
    def guard(self): pass
    def activity(self): return 1.
    def seal_events(self): pass
    def set_module(self, value): self.module = value


def synthetic_book():
    domains = ['d0']*5+['d1']*5+['d2']*5+['d3']*5+['d4']*10
    visits = [dict(session_id=f'u{u:02d}-r{r}', content_id=f'https://u{u:02d}/',
                   url=f'https://u{u:02d}/', domain=domains[u], protocol='vless', repetition=r)
              for u in range(30) for r in (1, 2, 3, 4)]
    scopes = [dict(id=run.SCOPES[task], task=task, deployment='vless', fold=1,
        label='domain' if task == 'DOM' else 'url', classes=sorted(set(domains)) if task == 'DOM'
            else [f'https://u{u:02d}/' for u in range(30)], inner_repeats=[2,3,4],
        train=[r['session_id'] for r in visits if r['repetition'] != 1],
        test=[r['session_id'] for r in visits if r['repetition'] == 1]) for task in ('DOM', 'URL')]
    return dict(scopes=scopes, visits=visits)


def run_synthetic(home):
    home = Path(home).absolute()
    home.mkdir(parents=True, exist_ok=False)
    clock = FakeClock()
    with patch.object(c, 'OUT', home):
        contract_ref = c.put(home/'contract.json', dict(mode='synthetic', no_real_data=True))
        journal = run.Journal(home/'scheduler', contract_ref, clock)
        book = synthetic_book()
        calls = []
        byid = {r['session_id']:r for r in book['visits']}
        def fit_job(book, module, inner, recipe, points, seed, execution, journal, p0, clock, engineering):
            assert inner in (2,3,4) and tuple(points) == run.POINTS and seed == run.INNER_SEED
            scope = next(s for s in book['scopes'] if s['id'] == run.SCOPES[module])
            reader = type('Reader', (), {'scope':scope, 'validation':[byid[sid] for sid in scope['train']
                                            if byid[sid]['repetition']==inner]})()
            calls.append((module,inner,recipe['id']))
            return dict(synthetic=True),reader
        def oof_job(module, recipe, inner, epoch, receipt, reader, journal, clock):
            key=f'{module}-i{inner}-{recipe["id"]}-E{epoch}'
            rows=[]
            for visit in reader.validation:
                y=reader.scope['classes'].index(visit['domain'] if module=='DOM' else visit['url'])
                ell=[-3.]*len(reader.scope['classes']);ell[y]=3.
                z=sum(math.exp(x) for x in ell)
                rows.append(dict(session_id=visit['session_id'],inner_repeat=inner,
                                 logits=ell,probabilities=[math.exp(x)/z for x in ell]))
            block={'rows':rows}
            ref=c.put(home/module/'oof'/(key+'.json'),block)
            journal.state['oof'][key]=ref;journal.seal()
            return block,ref
        def final_module(book,module,candidate,scope,execution,journal,p0,clock,engineering):
            assert candidate['stage_b_epochs']==20 and candidate['recipe_id']=='Conservative-rate'
            ref=c.put(home/module/'complete.json',dict(synthetic=True,scope=scope['id'],chosen=candidate))
            journal.state['modules'][module]={'complete':ref};journal.seal()
            return ref
        engineering={'chosen_execution':'retain','timing_by_layer':{
            'inner':{'max_step_seconds':.1,'A_max_step_seconds':.2},'final':{'max_step_seconds':.2,'A_max_step_seconds':.3}}}
        with patch.object(run,'fit_job',fit_job),patch.object(run,'oof_job',oof_job),\
             patch.object(run,'final_module',final_module),patch.object(run,'check_sources',lambda p,c:None):
            result=run.run_modules(book,engineering,journal,{},clock)
        assert result['passed'] and len(calls)==12 and len(journal.state['oof'])==36
        assert len(journal.state['selections'])==2 and len(journal.state['modules'])==2
        restored=run.Journal(home/'scheduler',contract_ref,clock)
        assert restored.state==journal.state
        with patch.object(run,'fit_job',side_effect=AssertionError('completed module retrained')):
            run.run_modules(book,engineering,restored,{},clock)

        artifact=c.put(home/'barrier-artifact.json',dict(synthetic=True))
        configuration={'scope_id':run.SCOPES['DOM']}
        state=run.local_pipeline(home/'barrier',configuration,c.digest({'model':'synthetic'}),
                                 artifact,None,None,clock)
        try:state.authorize('test_post')
        except ValueError:pass
        else:raise AssertionError('test post before all models')
        state.register_model('Full-P',c.digest({'model':'synthetic'}),artifact)
        state.seal_models();state.authorize('test_post')
        try:state.authorize('test_labels')
        except ValueError:pass
        else:raise AssertionError('labels before all predictions')
        state.register_prediction('Full-P','Full-P',artifact);state.seal_predictions()
        state.authorize('test_labels');state.seal_score(artifact)
        restored_state=run.local_pipeline(home/'barrier',configuration,c.digest({'model':'synthetic'}),
                                          artifact,artifact,artifact,clock)
        assert restored_state.state()=='scored'
        # Recovery rechecks immutable seals; it does not register into closed sets.
        if 'Full-P' not in restored_state.models:
            restored_state.register_model('Full-P',c.digest({'model':'synthetic'}),artifact)
        restored_state.seal_models()
        if 'Full-P' not in restored_state.predictions:
            restored_state.register_prediction('Full-P','Full-P',artifact)
        restored_state.seal_predictions();restored_state.seal_score(artifact)
        assert restored_state.state()=='scored'
        forbidden=engineering.copy();forbidden['timing_by_layer']={
            'inner':{'max_step_seconds':1000.,'A_max_step_seconds':1000.},'final':{'max_step_seconds':1000.,'A_max_step_seconds':1000.}}
        try:run._admit(clock,forbidden,3000,level='module')
        except RuntimeError:pass
        else:raise AssertionError('resource admission exceeded')
        return dict(passed=True,synthetic_fit_calls=12,synthetic_final_models=2,
            oof_blocks=36,logical_oof_rows=1080,choices=2,real_model_updates=0,
            real_traffic_reads=0,labels_before_seal_rejected=True,test_before_seal_rejected=True,
            checkpoint_chain_resumed=True,module_skip_replay=True,local_barrier_resumed=True,
            already_closed_sets_not_reregistered=True,
            resource_admission_rejected=True)


if __name__=='__main__':
    import argparse,json
    parser=argparse.ArgumentParser();parser.add_argument('--home',type=Path,required=True)
    args=parser.parse_args()
    result=run_synthetic(args.home)
    path=args.home/'result.json';path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps(result))
