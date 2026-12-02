"""Full fixed matrix; seal every model before any validation post prediction."""
from copy import deepcopy
from pathlib import Path
import gc, json, traceback
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT, OUT, POLICY, Clock, bind, read_ref, stop
from .scheduler import Matrix, schedule

METHODS = dict(JS='Full-SUP', JP='Full-P')


def main():
    bind(); clock = Clock(); stage = 'P0'
    try:
        c.require(c.read(OUT/'control/resource-contract.json') == POLICY, 'approved full resources')
        from .p0 import initialize
        p0ref = initialize(clock); p0 = read_ref(p0ref)
        book = read_ref(p0['files']['inventory']); roles = read_ref(p0['files']['roles'])
        matrix = Matrix(); checkpoints = []; prior = None
        model_seal_ref = prediction_seal_ref = score_ref = None
        def checkpoint():
            nonlocal prior
            value = dict(passed=True, sequence=len(checkpoints)+1, previous=prior, contract=p0['files']['contract'],
                A=matrix.A, models=matrix.models, predictions=matrix.predictions,
                model_seal=model_seal_ref, prediction_seal=prediction_seal_ref, score=score_ref,
                activity_seconds=clock.activity(), remaining_A=clock.remaining_A, remaining_B=clock.remaining_B)
            prior = c.put(OUT/'scheduler/checkpoints'/f'{len(checkpoints)+1:06d}.json', deepcopy(value))
            checkpoints.append(prior)
            c.put(OUT/'scheduler/current.json', dict(checkpoint=prior), replace=True); clock.seal_events()
            return prior
        from .reader import FullReader
        from .fit import produce_a, fit_b, verify_a_asset, verify_endpoint, RECIPE, SEED
        from .freeze import assert_sources
        from .evaluation import predict_endpoint, score_saved_predictions
        torch, runtime = c.numeric_runtime(); torch.backends.cuda.matmul.allow_tf32 = False
        first_forecast = clock.admission()
        c.put(OUT/'budget/initial.json', dict(passed=True, conservative_cumulative_seconds=first_forecast,
            remaining_A=300, remaining_B=1200, rates=clock.rates, activity_seconds=clock.activity(),
            hard_seconds=18000, forecast_seconds=14400))
        for job in schedule():
            stage = job['key']; clock.begin_job(stage); clock.admission()
            inner = job['inner_repeat']; role = roles['roles'][str(inner)]
            reader = FullReader(book, 'S1-DOM-vless-1', inner, METHODS[job['method']], clock)
            c.require([r['session_id'] for r in reader.train] == role['expected_train_ids'], 'exact frozen role members')
            home = OUT/'fits'/job['key']/'attempt-001'
            c.require(not c.fs(home).exists(), 'no silent partial endpoint overwrite or restart')
            request = c.put(OUT/'requests'/(job['key']+'.json'), dict(job=job, contract=p0['files']['contract'],
                recipe=RECIPE, seed=SEED, role=role, production=True, locked_before_training=True))
            print(json.dumps(dict(event='job_start', job=stage, activity_seconds=clock.activity())), flush=True)
            if job['phase'] == 'A':
                result = produce_a(reader, RECIPE, SEED, role['statistics'], home=home)
            else:
                init = None if job['method'] == 'JS' else dict(complete=matrix.A[f'A-i{inner}'])
                result = fit_b(reader, RECIPE, SEED, role['statistics'], home=home, init_asset=init)
            reference = result['complete']
            if job['phase'] == 'A':
                metadata, payload = verify_a_asset(reference, purpose='production', guard=clock.guard); del payload
            else: metadata = verify_endpoint(reference, purpose='production', guard=clock.guard)
            matrix.accept(job['key'], reference, metadata)
            receipt = c.put(OUT/'receipts'/(job['key']+'.json'), dict(passed=True, request=request, complete=reference,
                identity_sha256=metadata['identity_sha256'], updates=job['updates'], independently_verified=True))
            checkpoint()
            print(json.dumps(dict(event='job_complete', job=stage, receipt=receipt,
                A_assets=len(matrix.A), B_models=len(matrix.models), activity_seconds=clock.activity())), flush=True)
            del result, reader; gc.collect(); torch.cuda.empty_cache()
        stage = 'models_seal'
        c.require(clock.remaining_A == clock.remaining_B == 0, 'complete exact 300A/1200B work')
        seal = matrix.seal_models(); seal.update(contract=p0['files']['contract'], all_models_before_validation=True)
        model_seal_ref = c.put(OUT/'models-complete.json', seal); checkpoint()
        clock.event('all_models_sealed', model_seal=model_seal_ref, validation_numeric_reads_before_seal=0)
        for key, reference in sorted(matrix.models.items()):
            stage = 'predict-'+key; method, inner = key.split('-i'); inner = int(inner)
            matrix.authorize_validation(inner)
            reader = FullReader(book, 'S1-DOM-vless-1', inner, METHODS[method], clock).set_phase('B')
            prediction = predict_endpoint(reference, reader, model_seal_ref, clock, OUT/'predictions'/key)
            matrix.accept_prediction(key, prediction); checkpoint()
            del reader; gc.collect(); torch.cuda.empty_cache()
        stage = 'predictions_seal'
        seal = matrix.seal_predictions(); seal.update(model_seal=model_seal_ref, all_predictions_before_scoring=True)
        prediction_seal_ref = c.put(OUT/'predictions-complete.json', seal); checkpoint()
        clock.event('all_predictions_sealed', prediction_seal=prediction_seal_ref)
        stage = 'unified_scoring'
        score_ref = score_saved_predictions(book, prediction_seal_ref, roles, clock, OUT/'evaluation')
        matrix.accept_score(score_ref); checkpoint()
        assert_sources(read_ref(p0['files']['source_manifest']), clock.guard)
        clock.seal_events()
        complete = c.put(OUT/'complete.json', dict(passed=True, status='complete', p0=p0ref,
            contract=p0['files']['contract'], A_assets=matrix.A, models=matrix.models,
            model_seal=model_seal_ref, predictions=matrix.predictions, predictions_seal=prediction_seal_ref,
            score=score_ref, physical_A_updates=300, physical_B_updates=1200,
            activity_seconds=clock.activity(), inherited_activity_seconds=POLICY['inherited_activity_seconds'],
            outer_test_reads=0, runtime=runtime, journal=prior, old_results_preserved=True))
        print(json.dumps(dict(event='complete', artifact=complete)), flush=True)
    except BaseException as error:
        failure = stop(clock, error, stage)
        print(json.dumps(dict(event='stopped', stage=stage, error=str(error), artifact=failure)), flush=True)
        traceback.print_exc(); raise
    finally: clock.closing = True; clock.seal_events()


if __name__ == '__main__': main()
