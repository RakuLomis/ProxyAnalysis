"""Fixed final90 training -> all-model barrier -> outer-post -> sealed score."""
from copy import deepcopy
import gc,json,traceback
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,POLICY,Clock,bind,read_ref,stop
from .scheduler import Matrix,schedule

ARMS=dict(JS='Full-SUP',JP='Full-P')


def main():
    bind();clock=Clock();stage='P0'
    try:
        c.require(c.read(OUT/'control/resource-contract.json')==POLICY,'approved cumulative full resources')
        from .p0 import initialize
        p0ref=initialize(clock);p0=read_ref(p0ref)
        book=read_ref(p0['files']['inventory']);role=read_ref(p0['files']['role']);coordinates=read_ref(p0['files']['coordinates'])
        codec=read_ref(coordinates['files']['codec']);scale=read_ref(coordinates['files']['stat_scale'])
        source=read_ref(p0['files']['source_manifest'])
        from .reader import FullReader
        from .fit import produce_a,fit_b,verify_a_asset,read_snapshot,RECIPE,SEED
        from .evaluation import verify_lr,predict_endpoint,predict_lr,score_saved_predictions
        from .freeze import assert_sources
        torch,runtime=c.numeric_runtime();torch.backends.cuda.matmul.allow_tf32=False
        matrix=Matrix();sequence=0;previous=None;model_seal_ref=prediction_seal_ref=score_ref=None
        def checkpoint():
            nonlocal sequence,previous
            sequence+=1
            value=dict(passed=True,sequence=sequence,previous=previous,contract=p0['files']['contract'],
                A=matrix.A,models=matrix.models,LR=matrix.LR,predictions=matrix.predictions,
                model_seal=model_seal_ref,prediction_seal=prediction_seal_ref,score=score_ref,
                remaining_A=clock.remaining_A,remaining_B=clock.remaining_B,activity_seconds=clock.activity())
            previous=c.put(OUT/'scheduler/checkpoints'/f'{sequence:06d}.json',deepcopy(value))
            c.put(OUT/'scheduler/current.json',dict(checkpoint=previous),replace=True);clock.seal_events()
            return previous
        def reader_for(arm):
            reader=FullReader(book,'S1-DOM-vless-1',None,arm,clock)
            c.require([v['session_id'] for v in reader.train]==role['expected_train_ids'],'exact final90 role order')
            reader._codec=deepcopy(codec);reader._stat_scale=deepcopy(scale)
            return reader
        initial=clock.admission()
        c.put(OUT/'budget/initial.json',dict(passed=True,activity_seconds=clock.activity(),remaining_A=100,remaining_B=600,
            rates=clock.rates,conservative_cumulative_seconds=initial,hard_seconds=10800,forecast_seconds=8640))
        stage='LR-qualification'
        lr=verify_lr(p0['files']['references'],role,clock)
        matrix.accept_lr(lr,read_ref(lr));checkpoint()
        for job in schedule():
            stage=job['key'];clock.begin_job(stage);clock.admission()
            reader=reader_for(ARMS[job['method']])
            home=OUT/'fits'/job['key']/'attempt-001'
            c.require(not c.fs(home).exists(),'no overwrite or silent restart of partial producer')
            request=c.put(OUT/'requests'/(job['key']+'.json'),dict(job=job,contract=p0['files']['contract'],
                role=p0['files']['role'],coordinates=p0['files']['coordinates'],recipe=RECIPE,seed=SEED,
                expected_source_sha256=source['source_sha256'],locked_before_training=True))
            print(json.dumps(dict(event='job_start',job=stage,activity_seconds=clock.activity())),flush=True)
            if job['phase']=='A':
                result=produce_a(reader,RECIPE,SEED,coordinates['files']['statistics'],home=home)
            else:
                init=None if job['key']=='JS' else dict(complete=matrix.A)
                result=fit_b(reader,RECIPE,SEED,coordinates['files']['statistics'],home=home,init_asset=init)
            reference=result['complete']
            if job['phase']=='A':metadata,payload=verify_a_asset(reference,purpose='production',guard=clock.guard)
            else:metadata,payload=read_snapshot(reference,purpose='production',guard=clock.guard)
            del payload
            ctx=metadata['identity_context']
            c.require(ctx['source_sha256']==source['source_sha256'] and ctx['train_ids']==role['expected_train_ids']
                and ctx['codec_sha256']==coordinates['codec_sha256'] and ctx['stat_scale_sha256']==coordinates['stat_scale_sha256']
                and metadata['statistics']==coordinates['files']['statistics'],'exact requested source, coordinate and role identity')
            matrix.accept(job['key'],reference,metadata)
            receipt=c.put(OUT/'receipts'/(job['key']+'.json'),dict(passed=True,request=request,complete=reference,
                phase=job['phase'],updates=job['updates'],identity_sha256=metadata['identity_sha256'],independently_verified=True))
            checkpoint()
            print(json.dumps(dict(event='job_complete',job=stage,receipt=receipt,activity_seconds=clock.activity())),flush=True)
            del result,reader;gc.collect();torch.cuda.empty_cache()
        stage='model-seal'
        c.require(clock.remaining_A==clock.remaining_B==0,'exact complete 100A/600B updates')
        seal=matrix.seal_models();seal.update(contract=p0['files']['contract'],all_models_before_test=True)
        model_seal_ref=c.put(OUT/'models-complete.json',seal);checkpoint()
        clock.event('O1_all_models_sealed',model_seal=model_seal_ref,test_numeric_reads_before_seal=0)
        for method in ('JS','JP','LR'):
            stage='predict-'+method
            matrix.authorize('post','test',production_approved=POLICY['production_authorized'])
            reader=reader_for(ARMS[method] if method!='LR' else 'Full-SUP').set_phase('B')
            if method=='LR':prediction=predict_lr(matrix.LR,reader,model_seal_ref,clock,OUT/'predictions'/method)
            else:prediction=predict_endpoint(matrix.models[method],reader,model_seal_ref,clock,OUT/'predictions'/method)
            matrix.accept_prediction(method,prediction);checkpoint()
            del reader;gc.collect();torch.cuda.empty_cache()
        stage='prediction-seal'
        seal=matrix.seal_predictions();seal.update(model_seal=model_seal_ref,all_predictions_before_scoring=True)
        prediction_seal_ref=c.put(OUT/'predictions-complete.json',seal);checkpoint()
        clock.event('O1_all_predictions_sealed',prediction_seal=prediction_seal_ref)
        stage='unified-scoring'
        score_ref=score_saved_predictions(book,prediction_seal_ref,clock,OUT/'evaluation')
        matrix.accept_score(score_ref);checkpoint()
        assert_sources(source,clock.guard);clock.seal_events()
        complete=c.put(OUT/'complete.json',dict(passed=True,status='complete',p0=p0ref,contract=p0['files']['contract'],
            A_asset=matrix.A,models={**matrix.models,'LR':matrix.LR},model_seal=model_seal_ref,predictions=matrix.predictions,
            predictions_seal=prediction_seal_ref,score=score_ref,physical_A_updates=100,physical_B_updates=600,
            train_visits=90,physical_test_visits=30,test_pre_reads=0,training_role='outer-final90',
            activity_seconds=clock.activity(),inherited_activity_seconds=POLICY['inherited_activity_seconds'],
            runtime=runtime,journal=previous,old_results_and_stops_preserved=True))
        print(json.dumps(dict(event='complete',artifact=complete)),flush=True)
    except BaseException as error:
        failure=stop(clock,error,stage)
        print(json.dumps(dict(event='stopped',stage=stage,error=str(error),artifact=failure)),flush=True)
        traceback.print_exc();raise
    finally:clock.closing=True;clock.seal_events()


if __name__=='__main__':main()
