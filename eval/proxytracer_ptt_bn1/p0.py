"""BN1 metadata bootstrap; no models, packets, or query numerical values."""
from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,POLICY,bind,read_ref

Q3=dict(path='outputs/proxytracer-ptt-full/q3/run-01/complete.json',
        sha256='7e8a239e49995f48e417e5c74d1f19878e82217a6f8cda29045bf00e67f75621')
Q4=dict(path='outputs/proxytracer-ptt-full/q4/run-01/closeout/final-verification.json',
        sha256='57297baccc96bc7820ae65788e31bdd4fe462f3d5e3a54ac7f70d78b34a325f9')
Q4_P0=dict(path='outputs/proxytracer-ptt-full/q4/run-01/p0/complete.json',
        sha256='922ea40bd7d64b68ea9a307dbb670dfe346ebc3a7fb15ad8c56f12e3c69ac33c')


def initialize():
    bind();prior=read_ref(Q4);q3=read_ref(Q3);q4p0=read_ref(Q4_P0)
    c.require(prior['passed'] and prior['production_fits']==0 and q3['passed'],'closed historical pilots and Q3')
    book=read_ref(q4p0['files']['inventory']);dom=read_ref(q3['modules']['DOM']);cases=[]
    for method in ('SV','PV'):
        complete=dom['models'][method];fit=read_ref(complete)
        close=c.desc((ROOT/complete['path']).parent/'closeout.json');closing=read_ref(close)
        c.require(closing['passed'] and closing['complete']==complete,'bound existing final closeout')
        cases.append(dict(case='final-'+method,method=method,complete=complete,closeout=close,
            snapshot=fit['snapshots']['100'],scope_id=fit['scope_id'],inner_repeat=None))
    for inner in (2,3,4):
        for method in ('SV','PV'):
            selection=read_ref(dom['selections'][method]);hits=[]
            for reference in selection['sources']:
                block=read_ref(reference)
                if block['inner_repeat']==inner and block['recipe_id']=='Conservative-rate' and block['epoch']==100:
                    hits.append((reference,block))
            c.require(len(hits)==1,'single registered Conservative inner B100')
            oof,block=hits[0];complete=block['complete'];fit=read_ref(complete)
            close=c.desc((ROOT/complete['path']).parent/'closeout.json');closing=read_ref(close)
            c.require(closing['passed'] and closing['complete']==complete,'bound inner closeout')
            cases.append(dict(case=f'inner-{method}-i{inner}',method=method,complete=complete,closeout=close,
                snapshot=fit['snapshots']['100'],scope_id=fit['scope_id'],inner_repeat=inner,old_oof=oof))
    old=c.put(OUT/'p0/old-results.json',dict(Q3=Q3,Q4=Q4,Q4_P0=Q4_P0))
    inventory=c.put(OUT/'p0/inventory.json',book)
    case_ref=c.put(OUT/'p0/cases.json',dict(passed=True,cases=cases,final_train_only=True,
        inner_validation_authorized=True,all_pre_and_outer_test_denied=True))
    resource=c.put(OUT/'control/resource-contract.json',POLICY)
    contract=c.put(OUT/'contract.json',dict(schema='PTT-BN1-P0-P2-v1',
        plan=c.desc(ROOT/'plan/ProxyTracer-PTT-BN1-consistent-normalization-pilot-plan-20261115.md'),
        policy='fixed current-train-post actual BN input population; learned affine retained',
        variance='FP64 Chan M2/N, FP32 application, N<2 fixed mean0 variance1, eps1e-5',
        scope_id='S1-DOM-vless-1',model='Q3 header-only Full128 visit-head',
        independent_BN=17,learned_affine_scalars=34,constant_buffers=51,
        methods=['SV','PV'],inner_repeats=[2,3,4],recipe='Conservative-rate',B_epoch=100,A_epochs=100,
        source_training_not_yet_authorized=True,statistics_from_query=False,statistics_from_pre=False,
        case_roster=case_ref,resources=resource,final_test_reads=False,heldout_pre_reads=False))
    return c.put(OUT/'p0/complete.json',dict(passed=True,metadata_only=True,numeric_reads=0,optimizer_updates=0,
        files=dict(inventory=inventory,cases=case_ref,old=old,resources=resource,contract=contract)))


if __name__=='__main__':print(initialize())
