"""Fixed three-fold BN1 P3 scheduling, global seals, and one unified score."""
from copy import deepcopy
from pathlib import Path
import gc,json,traceback

from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,activate,read_ref,stop

METHODS={'FS':'Full-SUP','FP':'Full-P'}


def verify_a_endpoint(reference,guard=lambda:None):
    from .fit import A_SCHEMA,RECIPE,SEED
    from .freeze import assert_sources
    guard();value=read_ref(reference);context=value['identity_context']
    c.require(value['passed'] and value['production_complete'] and context['schema']==A_SCHEMA
        and context['phase']=='A' and context['arm']=='Full-P' and context['inner_repeat'] in (2,3,4)
        and context['recipe']==RECIPE and context['seed']==SEED and not context['engineering_override']
        and context['step_limit'] is None and context['epochs']==100 and context['points']==[100]
        and value['physical_A_updates']==100 and value['physical_B_updates']==0
        and value['identity_sha256']==c.digest(context),'complete fixed-policy A100 asset, not a B endpoint')
    codec=read_ref(value['codec']);statistics=read_ref(value['statistics']);source=read_ref(value['source_manifest'])
    c.require(c.digest(codec)==context['codec_sha256'] and c.digest(statistics)==context['statistics_sha256']
        and source['source_sha256']==context['source_sha256'],'authenticated A coordinate/statistic/source identity')
    c.require(codec['train_post_ids']==statistics['train_post_ids']==sorted(context['train_ids'])
        and len(context['train_ids'])==60,'complete current A role population')
    c.require(value['fixed_buffer_proof']['passed'] and value['fixed_buffer_proof']['counters_exact']
        and value['validation_reads']==value['outer_test_reads']==0,'fixed A buffers and legal training-only access')
    assert_sources(source,guard)
    for member in (value['asset'],*value['snapshots'].values()):
        c.require(c.file_hash(ROOT/member['path'],guard)==member['sha256'],'exact complete A asset and trajectory bytes')
    return value


def verify_completed(reference,phase,guard=lambda:None):
    if phase=='A':return verify_a_endpoint(reference,guard)
    from .fit import verify_endpoint
    c.require(phase=='B','explicit A asset / B classifier acceptance')
    value=read_ref(reference)
    return verify_endpoint(reference,value['identity_context'],guard=guard)


def schedule():
    jobs=[]
    for inner in (2,3,4):
        jobs.extend([dict(key=f'A-i{inner}',phase='A',method='FP',inner=inner,updates=100),
                     dict(key=f'FS-i{inner}',phase='B',method='FS',inner=inner,updates=200),
                     dict(key=f'FP-i{inner}',phase='B',method='FP',inner=inner,updates=200)])
    return jobs


class Journal:
    def __init__(self,clock,contract):
        self.clock,self.contract=clock,contract;self.sequence=0;self.previous=None
        self.state=dict(A={},models={},predictions={},model_seal=None,prediction_seal=None,score=None)
        pointer=OUT/'scheduler/current.json'
        if c.fs(pointer).exists():
            reference=c.read(pointer)['checkpoint'];head=read_ref(reference);value=head
            while True:
                c.require(value['contract']==contract,'same immutable P3 scheduler contract')
                if value['previous'] is None:break
                prior=read_ref(value['previous']);c.require(prior['sequence']+1==value['sequence'],'scheduler journal chain')
                value=prior
            self.state,self.sequence,self.previous=head['state'],head['sequence'],reference
    def seal(self):
        self.clock.guard();self.sequence+=1
        reference=c.put(OUT/'scheduler/checkpoints'/f'{self.sequence:06d}.json',dict(sequence=self.sequence,
            previous=self.previous,contract=self.contract,state=deepcopy(self.state),activity_seconds=self.clock.activity()))
        c.put(OUT/'scheduler/current.json',dict(checkpoint=reference),replace=True)
        self.previous=reference;self.clock.seal_events();return reference


def main():
    clock=activate();stage='startup'
    try:
        clock.guard();torch,runtime=c.numeric_runtime();torch.backends.cuda.matmul.allow_tf32=False
        from .reader import P3Reader
        from .fit import produce_a,fit_b,RECIPE,SEED
        from .evaluation import load_inference,prediction_block,score_saved_predictions
        p0=c.read(OUT/'p0/complete.json');book=read_ref(p0['files']['inventory']);roles=read_ref(p0['files']['roles'])
        journal=Journal(clock,p0['files']['contract'])
        doneA=len(journal.state['A'])*100;doneB=len(journal.state['models'])*200
        clock.remaining_A=300-doneA;clock.remaining_B=1200-doneB
        clock.admission(clock.remaining_A,clock.remaining_B)
        for job in schedule():
            stage=job['key'];clock.begin_job(stage);clock.guard()
            target=journal.state['A'] if job['phase']=='A' else journal.state['models']
            inner=job['inner'];role=roles['roles'][str(inner)];arm=METHODS[job['method']]
            if job['key'] in target:
                verify_completed(target[job['key']],job['phase'],guard=clock.guard)
                continue
            clock.admission(clock.remaining_A,clock.remaining_B,A_seconds=clock.rates['A'],B_seconds=clock.rates['B'])
            reader=P3Reader(book,'S1-DOM-vless-1',inner,arm,clock)
            c.require([r['session_id'] for r in reader.train]==role['expected_train_ids'],'exact approved role members')
            home=OUT/'fits'/job['key']/'attempt-001'
            c.require(not c.fs(home).exists(),'partial or unknown producer cannot silently restart in place')
            request=c.put(OUT/'requests'/(job['key']+'.json'),dict(job=job,role=role,contract=p0['files']['contract'],
                recipe=RECIPE,seed=SEED,home=home.relative_to(ROOT).as_posix(),locked_before_training=True))
            print(json.dumps(dict(event='job_start',job=job['key'],activity_seconds=clock.activity())),flush=True)
            if job['phase']=='A':
                result=produce_a(reader,RECIPE,SEED,role['statistics'],home=home)
            else:
                init=None if arm=='Full-SUP' else dict(complete=journal.state['A'][f'A-i{inner}'])
                result=fit_b(reader,RECIPE,SEED,role['statistics'],home=home,init_asset=init)
            reference=result['complete'];value=read_ref(reference)
            verify_completed(reference,job['phase'],guard=clock.guard)
            target[job['key']]=reference
            receipt=c.put(OUT/'receipts'/(job['key']+'.json'),dict(passed=True,request=request,complete=reference,
                identity_sha256=value['identity_sha256'],phase=job['phase'],updates=job['updates'],independently_verified=True))
            journal.seal()
            print(json.dumps(dict(event='job_complete',job=job['key'],receipt=receipt,
                A_assets=len(journal.state['A']),B_models=len(journal.state['models']),activity_seconds=clock.activity())),flush=True)
            del result,reader;gc.collect();torch.cuda.empty_cache()
        c.require(len(journal.state['A'])==3 and len(journal.state['models'])==6,'complete declared fixed matrix')
        if journal.state['model_seal'] is None:
            journal.state['model_seal']=c.put(OUT/'models-complete.json',dict(passed=True,
                schema='PTT-BN1-P3-models-sealed-v1',models=journal.state['models'],
                contract=p0['files']['contract'],all_models_before_validation=True));journal.seal()
        stage='validation_predictions'
        for key,reference in sorted(journal.state['models'].items()):
            if key in journal.state['predictions']:read_ref(journal.state['predictions'][key]);continue
            method,inner=key.split('-i');inner=int(inner)
            value=read_ref(reference);reader=P3Reader(book,'S1-DOM-vless-1',inner,METHODS[method],clock).set_phase('B')
            loaded=load_inference(reference,value['snapshots']['100'],value['identity_context'],clock.guard,
                expected_classes=reader.scope['classes'])
            prediction=loaded.predict_cached(reader,reader.validation,model_seal_ref=journal.state['model_seal'])
            block=prediction_block(loaded,prediction,journal.state['model_seal'])
            journal.state['predictions'][key]=c.put(OUT/'predictions'/(key+'.json'),block);journal.seal()
            del loaded,prediction,reader;gc.collect();torch.cuda.empty_cache()
        if journal.state['prediction_seal'] is None:
            journal.state['prediction_seal']=c.put(OUT/'predictions-complete.json',dict(passed=True,
                schema='PTT-BN1-P3-predictions-sealed-v1',model_seal=journal.state['model_seal'],
                predictions=journal.state['predictions'],all_predictions_before_scoring=True));journal.seal()
        stage='unified_scoring'
        if journal.state['score'] is None:
            journal.state['score']=score_saved_predictions(book,journal.state['prediction_seal'],
                roles['baselines'],clock,OUT/'evaluation');journal.seal()
        else:read_ref(journal.state['score'])
        clock.seal_events()
        complete=c.put(OUT/'complete.json',dict(passed=True,status='complete',contract=p0['files']['contract'],
            A_assets=journal.state['A'],models=journal.state['models'],model_seal=journal.state['model_seal'],
            predictions=journal.state['predictions'],predictions_seal=journal.state['prediction_seal'],
            score=journal.state['score'],physical_A_updates=300,physical_B_updates=1200,
            inherited_activity_seconds=1563.403191,activity_seconds=clock.activity(),outer_test_reads=0,
            old_results_preserved=True,runtime=runtime,journal=journal.previous))
        print(json.dumps(dict(event='complete',artifact=complete,activity_seconds=clock.activity())),flush=True)
    except BaseException as error:
        failure=stop(clock,error,stage)
        print(json.dumps(dict(event='stopped',stage=stage,error=str(error),artifact=failure)),flush=True)
        traceback.print_exc();raise
    finally:clock.closing=True;clock.seal_events()


if __name__=='__main__':main()
