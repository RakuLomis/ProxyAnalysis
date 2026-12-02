"""P3 recovery contract and compatible-role metadata, no numerical pre reads."""
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,INHERIT,POLICY,bind,read_ref


def initialize():
    bind();previous=read_ref(INHERIT);close=read_ref(previous['previous_closeout']);audit=read_ref(close['independent_audit'])
    c.require(previous['passed'] and audit['passed'] and close['source_P3_business_fits']==0,'completed unchanged pilot')
    p0ref=dict(path='outputs/proxytracer-ptt-full/bn1/run-01/p0/complete.json',
        sha256='d45facbf53cc20da41218adf61226d8d202b7fc6254827ca765c29685a573ce9')
    p0=read_ref(p0ref);book=read_ref(p0['files']['inventory']);casebook=read_ref(p0['files']['cases'])
    diagnostic=read_ref(close['diagnostic']);seal=read_ref(diagnostic['model_seal']);roles={};baselines={}
    for inner in (2,3,4):
        entries=[r for r in casebook['cases'] if r['inner_repeat']==inner]
        c.require({r['method'] for r in entries}=={'SV','PV'},'both original controls per role')
        sources=[]
        for case in entries:
            method='FS' if case['method']=='SV' else 'FP';key=f'{method}-i{inner}'
            old=read_ref(case['complete']);oof=read_ref(case['old_oof']);manifest=read_ref(seal['models'][case['case']])
            statistics=read_ref(manifest['statistics']);codec=read_ref(old['codec'])
            c.require(statistics['codec_sha256']==c.digest(codec) and statistics['train_post_ids']==sorted(old['train_ids']),
                      'same complete train-post statistics and raw coordinate system')
            c.require(oof['complete']==case['complete'] and oof['epoch']==100 and oof['inner_repeat']==inner,'compatible old B100 OOF')
            baselines[key]=case['old_oof'];sources.append(manifest['statistics'])
        c.require(sources[0]==sources[1],'same fixed statistics for fair S/P role')
        roles[str(inner)]=dict(inner_repeat=inner,statistics=sources[0],codec_source=entries[0]['complete'],
            expected_train_ids=read_ref(entries[0]['complete'])['train_ids'],old_cases=entries)
    resources=c.put(OUT/'control/resource-contract.json',POLICY)
    inventory=c.put(OUT/'p0/inventory.json',book)
    role_ref=c.put(OUT/'p0/roles.json',dict(passed=True,roles=roles,baselines=baselines))
    contract=c.put(OUT/'contract.json',dict(schema='PTT-BN1-P3-contract-v1',
        user_authorization='5h cumulative hard / 4h forecast; fixed three-fold P3, including prior pilot',
        inheritance=INHERIT,prior_P0_P2=p0ref,prior_closeout=previous['previous_closeout'],
        plan=c.desc(ROOT/'plan/ProxyTracer-PTT-BN1-consistent-normalization-pilot-plan-20261115.md'),
        scope='S1-DOM-vless-1',model='Q3 header128 + BN1 fixed post-population',methods=['FS','FP'],
        inner_repeats=[2,3,4],recipe='Conservative-rate',seed=20261112,A100_assets=3,B100_fits=6,
        maximum_A_updates=300,maximum_B_updates=1200,statistics='reused authenticated exact role train-post moments',
        pair_pre='only Full-P Stage A current training members',validation_pre=False,outer_test=False,
        all_models_before_validation=True,all_predictions_before_scoring=True,resources=resources,roles=role_ref))
    return c.put(OUT/'p0/complete.json',dict(passed=True,metadata_only=True,inheritance_verified=True,
        compatible_old_controls=6,compatible_statistic_sets=3,numerical_pre_reads=0,
        files=dict(inventory=inventory,roles=role_ref,resources=resources,contract=contract)))


if __name__=='__main__':print(initialize())
