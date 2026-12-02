"""Metadata-only Q4 bootstrap from already certified historical roots."""
from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT,OUT,POLICY,read_ref

Q3_ROOT=dict(path='outputs/proxytracer-ptt-full/q3/run-01/complete.json',
    sha256='7e8a239e49995f48e417e5c74d1f19878e82217a6f8cda29045bf00e67f75621')
Q2_P0=dict(path='outputs/proxytracer-ptt-full/q2/run-01/p0/complete.json',
    sha256='0101d1bb2075de4a594a31ff14f090da1c540f39cfc5779700cb5cad1d3916db')


def initialize():
    c.OUT=OUT
    folder=OUT/'p0'
    done=folder/'complete.json'
    if c.fs(done).exists():
        old=c.read(done)
        for ref in old['files'].values():read_ref(ref)
        c.require(old['passed'] and c.read(OUT/'control/resource-contract.json')==POLICY,'same reusable Q4 metadata contract')
        return c.desc(done)
    q3=read_ref(Q3_ROOT);prior=read_ref(Q2_P0)
    c.require(q3['passed'] and q3['new_B_fits']==28,'completed Q3 authority')
    book=read_ref(prior['files']['inventory'])
    baseline=read_ref(prior['files']['baseline'])
    b1=read_ref(baseline['inventory'])
    c.require(len(book['visits'])==480 and len(book['scopes'])==40 and b1['passed'],'existing scope and W-event inventory')
    byid={x['session_id']:x for x in book['visits']}
    for scope in [s for s in book['scopes'] if s['id'] in ('S1-DOM-vless-1','S1-URL-vless-1')]:
        c.require(len(scope['train'])==90 and len(scope['test'])==30 and not set(scope['train'])&set(scope['test']),'fixed disjoint outer scope')
        c.require({byid[s]['repetition'] for s in scope['train']}=={2,3,4},'outer training only repetitions two-three-four')
        for sid in scope['train']+scope['test']:
            c.require(b1['by_id'][sid]==byid[sid],'exact existing W-event parent metadata')
    dom=read_ref(q3['modules']['DOM']);cases=[]
    for method in ('SV','PV'):
        fitref=dom['models'][method];fit=read_ref(fitref)
        home=(ROOT/fitref['path']).parent
        close=c.desc(home/'closeout.json');closed=read_ref(close)
        c.require(closed['complete']==fitref and closed['passed'],'existing final fit closeout agrees with pinned model')
        cases.append(dict(case='final-'+method,method=method,complete=fitref,closeout=close,
                          snapshot=fit['snapshots']['100'],scope_id=fit['scope_id'],inner_repeat=None))
    selection=read_ref(dom['selections']['PV'])
    for repeat in (2,3,4):
        candidates=[]
        for ref in selection['sources']:
            oof=read_ref(ref)
            if oof['inner_repeat']==repeat and oof['recipe_id']=='Conservative-rate' and oof['epoch']==100:
                candidates.append((ref,oof))
        c.require(len(candidates)==1,'single pinned Conservative B100 inner trajectory')
        oofref,oof=candidates[0];fitref=oof['complete'];fit=read_ref(fitref)
        close=c.desc((ROOT/fitref['path']).parent/'closeout.json');closing=read_ref(close)
        c.require(closing['passed'] and closing['complete']==fitref,'inner producer closeout bound to existing OOF model')
        cases.append(dict(case=f'inner-PV-i{repeat}',method='PV',complete=fitref,closeout=close,
            snapshot=fit['snapshots']['100'],scope_id=fit['scope_id'],inner_repeat=repeat,oof=oofref))
    inventory=c.put(folder/'inventory.json',book)
    events=c.put(folder/'event-authority.json',dict(passed=True,authority=baseline['inventory'],baseline_source=baseline,
        current_inventory=inventory,event_refs=b1['event_refs'],source_metadata_only=True))
    old=c.put(folder/'old-results.json',dict(q3=Q3_ROOT,q2_p0=Q2_P0,q3_modules=q3['modules']))
    casesref=c.put(folder/'diagnostic-cases.json',dict(passed=True,cases=cases,only_train_post=True))
    resource=c.put(OUT/'control/resource-contract.json',POLICY)
    contract=c.put(OUT/'contract.json',dict(schema='PTT-Q4-contract-v1',
        plan=c.desc(ROOT/'plan/ProxyTracer-PTT-Q4-boundary-and-behavior-evidence-plan-20261115.md'),
        scopes=['S1-DOM-vless-1','S1-URL-vless-1'],architecture=dict(ptt=128,stat_input=178,stat_embedding=64,
            fused=192,hidden_head=256,stat_direct=True,stat_encoder='Linear-LeakyReLU'),
        arms=['Joint-S','Joint-P'],mask=.15,temperature=.2,A_epochs=100,
        S_epochs=[40,100,200],P_epochs=[20,50,100],B_fits=28,max_B_updates=9000,max_new_A_assets=8,
        seeds=dict(selection=20261112,final=20261113,diagnostic=[2026111501,2026111502,2026111503]),
        preprocessing='training-post-only; inherited STAT178 transforms; no clipping',
        test_pre=False,validation_pre=False,production_budget_pending=True,resource=resource))
    return c.put(done,dict(passed=True,metadata_only=True,numeric_reads=0,model_updates=0,
        historical_results_unchanged=True,files=dict(inventory=inventory,event_authority=events,old_results=old,
        diagnostic_cases=casesref,resources=resource,contract=contract)))


if __name__=='__main__':print(initialize())
