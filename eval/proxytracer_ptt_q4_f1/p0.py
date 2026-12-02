"""Authenticate historical roots and freeze current roles; metadata only."""
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,POLICY,bind,read_ref,Clock

BN1=dict(path='outputs/proxytracer-ptt-full/bn1/p3/run-01/complete.json',
         sha256='26029964571e73bf5b4e695b02dcb6a64f776cdec37bcd14feb90fd9a82dcf6b')
LR_ROOT='outputs/proxytracer-baseline/run-01/stat/full/a01/'
LR_SELECTION=dict(path=LR_ROOT+'selection-complete.json',
    sha256='a5e31a964878c43c604687ec323e6b9440bf57b78783ed424a8a638a328a3cda')
LR_INNER=dict(path=LR_ROOT+'inner-complete.json',
    sha256='6460425dadaa21718032b85e4114ccee4b52fd7bc230d54a3007f1710267a223')
LR_REFS={str(inner):dict(path=LR_ROOT+f'models/S1-DOM-vless-1-inner{inner}-STAT178-Post-LR-L3.json',sha256=sha)
    for inner,sha in ((2,'49299e46ced9e13266cb5cfe8ebceb775a62284c6da459bc3a12e783a5429cae'),
                     (3,'81854a1e674d4b56d393eac2046b0dcf1030c9dddf28ac22bc5cac5ebbf727dd'),
                     (4,'9f582e2c05443473e3ace5c5e9200a7d661e2017d851a11ad68421bb4b23a672'))}


def put_same(path,value):
    if c.fs(path).exists():
        c.require(c.read(path)==value,'same earlier P0 metadata, no silent overwrite')
        return c.desc(path)
    return c.put(path,value)


def initialize():
    bind();clock=Clock();clock.guard()
    resources=put_same(OUT/'control/resource-contract.json',POLICY)
    previous=read_ref(BN1)
    c.require(previous['passed'] and previous['status']=='complete'
        and previous['physical_A_updates']==300 and previous['physical_B_updates']==1200
        and previous['outer_test_reads']==0,'completed sealed BN1-P3 source')
    prior=ROOT/'outputs/proxytracer-ptt-full/bn1/p3/run-01'
    closed=c.read(prior/'closeout/results-complete.json')
    c.require(closed['passed'] and closed['coordinator']==BN1,'original completed result chain')
    read_ref(closed['audit'])
    c.require(c.file_hash(ROOT/closed['report']['path'],clock.guard)==closed['report']['sha256'],
        'old report remains exactly sealed')
    old_p0=c.read(prior/'p0/complete.json');book=read_ref(old_p0['files']['inventory'])
    oldroles=read_ref(old_p0['files']['roles'])
    models=read_ref(previous['model_seal']);predictions=read_ref(previous['predictions_seal'])
    c.require(len(models['models'])==len(predictions['predictions'])==6,'all matched H references')
    scope=next(s for s in book['scopes'] if s['id']=='S1-DOM-vless-1')
    byid={row['session_id']:row for row in book['visits']}
    selection=read_ref(LR_SELECTION);read_ref(LR_INNER)
    chosen=[row for row in selection['linear'] if row['role_id']==scope['id'] and row['representation']=='STAT178']
    c.require(len(chosen)==1 and chosen[0]['lambda_x']==.01 and chosen[0]['recipe_id']=='L3'
        and selection['inner']==LR_INNER,'frozen historical LR policy, no new selection')
    rolebook={};reference_book={}
    for inner in (2,3,4):
        clock.guard();old=oldroles['roles'][str(inner)]
        train=old['expected_train_ids'];validation=[sid for sid in scope['train'] if byid[sid]['repetition']==inner]
        c.require(len(train)==60 and len(validation)==30 and not set(train)&set(validation)
            and not (set(train)|set(validation))&set(scope['test']),'source-only complete disjoint visit members')
        pair=read_ref(models['models'][f'FP-i{inner}']);sup=read_ref(models['models'][f'FS-i{inner}'])
        codec=read_ref(pair['codec']);statistics=read_ref(old['statistics'])
        c.require(sup['statistics']==pair['statistics']==old['statistics']
            and read_ref(sup['codec'])==codec and sorted(train)==codec['train_post_ids']==statistics['train_post_ids']
            and statistics['codec_sha256']==c.digest(codec),'exact role-owned field coordinates and BN moments')
        lrref=LR_REFS[str(inner)];lr=read_ref(lrref)
        c.require(lr['passed'] and lr['pure_post_inference'] and lr['classes']==scope['classes']
            and set(lr['train_ids'])==set(train) and set(lr['validation_ids'])==set(validation)
            and lr['context']==dict(role_id=scope['id'],inner_repeat=inner,representation='STAT178',
                                  arm='Post-LR',lambda_x=.01,recipe_id='L3')
            and lr['audit']['accepted'] and not lr['audit']['bias_regularized'], 'compatible LR metadata')
        c.require(c.file_hash(ROOT/lr['model']['path'],clock.guard)==lr['model']['sha256'],'LR model bytes; no tensor loading')
        rolebook[str(inner)]=dict(inner_repeat=inner,expected_train_ids=train,validation_ids=validation,
            codec=pair['codec'],statistics=old['statistics'],linear_reference=lrref,
            linear_model=lr['model'],header_models={m:models['models'][f'{m}-i{inner}'] for m in ('FS','FP')})
        for m in ('FS','FP'):
            new=predictions['predictions'][f'{m}-i{inner}'];legacy=oldroles['baselines'][f'{m}-i{inner}']
            # Authenticate old prediction bytes without consuming labels/scores.
            for source in (new,legacy):
                c.require(c.file_hash(ROOT/source['path'],clock.guard)==source['sha256'],'sealed old OOF bytes')
            reference_book[f'{m}-i{inner}']=dict(fixed=new,ema=legacy)
    from .reader import cache_inventory
    stat_authority=cache_inventory(clock.guard)
    c.require(stat_authority['passed'] and stat_authority['counts']=={'pre':90,'post':90}
        and stat_authority['numerical_decodes']==0,'complete historical full-W cache authority')
    roots=put_same(OUT/'p0/source-inventory.json',dict(passed=True,BN1=BN1,
        BN1_closeout=c.desc(prior/'closeout/results-complete.json'),Q4=stat_authority['root'],
        LR_selection=LR_SELECTION,LR_inner=LR_INNER,old_results_preserved=True))
    inventory=put_same(OUT/'p0/inventory.json',book)
    roles=put_same(OUT/'p0/roles.json',dict(passed=True,roles=rolebook,reference_OOF=reference_book))
    caches=put_same(OUT/'p0/stat-cache-inventory.json',stat_authority)
    references=put_same(OUT/'p0/reference-policy.json',dict(passed=True,method='historical selected STAT178-LR',
        lambda_x=.01,penalty='lambda*sum(W^2)',bias_regularized=False,source=LR_SELECTION,
        inner=LR_INNER,models=LR_REFS,independent_new_test=False,new_regularization_search=False))
    configuration=dict(scope=scope['id'],methods=['JS','JP'],inner_repeats=[2,3,4],
        architecture='PTT128-STAT178-fusion192-direct-stat-fixed-BN-v1',
        recipe='Conservative-rate',seed=20261112,A_epochs=100,B_epochs=100,
        production_A_assets=3,production_B_models=6,maximum_production_A_updates=300,
        maximum_production_B_updates=1200,packet_microbatch=2048,engineer_only=True,
        validation_pre=False,outer_test=False,all_models_before_validation=True,
        all_predictions_before_scoring=True)
    contract=put_same(OUT/'contract.json',dict(schema='PTT-Q4-F1-contract-v1',configuration=configuration,
        plan=c.desc(ROOT/'plan/ProxyTracer-PTT-Q4-F1-fixed-BN-behavior-fusion-plan-20261116.md'),
        resources=resources,source_inventory=roots,roles=roles,stat_cache_inventory=caches,references=references,
        complete_experiment_budget_awaits_measured_confirmation=True))
    event=clock.event('q4_f1_P0_complete',metadata_only=True,roles=3,raw_stat_cache_certificates=180,
        numerical_pre_reads=0,validation_numeric_reads=0,outer_test_reads=0)
    clock.seal_events()
    return put_same(OUT/'p0/complete.json',dict(passed=True,metadata_only=True,
        no_model_or_kernel_tensors_loaded=True,activity_seconds=event['activity_seconds'],
        files=dict(resources=resources,inventory=inventory,roles=roles,caches=caches,
            source_inventory=roots,references=references,contract=contract)))


if __name__=='__main__':print(initialize())
