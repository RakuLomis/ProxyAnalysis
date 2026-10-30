"""All-role CMB1 orchestration, strict compatible reuse and budget forecasts."""
from common import *
import full_contract
import scopes
import coordinates
import workflow
import transfer_diagnostics

def _coord_head(r,s):
    d=OUT/'coordinates'/s['id']; hm=OUT/'heads'/s['id']/'complete.json'
    if not hm.exists(): return False
    cm=sealed(d/'complete.json'); a=read(d/'audit.json')
    require(cm['role_id']==r['id'] and cm['scope_id']==s['id'] and a['passed'] and
        a['role_id']==r['id'] and a['scope_id']==s['id'] and
        a['train_contents']==s['train_contents'] and a['excluded']==s['held_contents'] and
        not a['full_C_delta_used'] and a['held_training_reads']==0,'Coordinate scope reuse identity')
    m=sealed(hm); logs=read(hm.with_name('logs.json'))
    require(m['role_id']==r['id'] and m['scope_id']==s['id'] and m['heads']==10 and
        logs['role_id']==r['id'] and logs['scope_id']==s['id'] and logs['passed'] and
        not logs['full_C_delta_used'] and {v['arm'] for v in logs['heads']}==set(NEW_ARMS),
        'Head complete and exact registered scope/arms')
    for h in logs['heads']:
        require(h['passed'] and h['gradient_max']<=1e-8 and h['equation_relative_error']<=1e-10 and
            h['gradient_replay_error']<=1e-10 and h['edf_error']<=1e-10 and
            h['mean_relative_error']<=1e-10 and not h['bias_penalized'],'Original head acceptance')
    ep=OUT/'error-packs'/r['id']/s['id'].replace('/','_')/'complete.json'; e=sealed(ep)
    require(e['role_id']==r['id'] and e['scope_id']==s['id'] and e['train_contents']==s['train_contents'] and
        e['rows']==4*len(s['train_contents']),'Head and error-pack provenance')
    return True

def _models(r):
    marker=OUT/'models'/r['id']/'complete.json'
    if not marker.exists(): return False
    m=sealed(marker); require(m['role_id']==r['id'] and m['arms']==10,'Role classifier seal')
    h=OUT/'heads'/scopes.final_scope(r)['id']/'complete.json'
    for arm in NEW_ARMS:
        p=marker.parent/(arm+'.pt'); meta=read(p.with_suffix('.json')); o=meta['optimizer']
        require(meta['role_id']==r['id'] and meta['arm']==arm and float(meta['t'])==float(r['ptp_t']) and
            meta['head_complete_sha256']==sha(h) and o['accepted'] and o['max_gradient']<=1e-5 and
            o['objective_replay_error']<1e-10 and o['gradient_replay_error']<1e-10,
            'Accepted classifier exact head, risk and role')
        checked(p,meta['sha256'],'Compatible final classifier payload')
        checked(ROOT/meta['material_audit'],meta['material_audit_sha256'],'Unchanged classifier material audit')
        a=read(ROOT/meta['material_audit'])
        require(a['passed'] and a['C_exact'] and a['C_rows']==64 and a['U_rows']==768 and
            a['rows']==832 and not a.get('physical_projection',False),'Fixed original classifier rows')
    return True

def _diagnostic(r,s):
    p=transfer_diagnostics._directory(r,s)/'complete.json'
    if not p.exists():return False
    d=sealed(p); sm=read(p.with_name('summary.json'))
    require(d['role_id']==r['id'] and d['scope_id']==s['id'] and d['heads']==10 and
        sm['passed'] and sm['scope_kind']==s['kind'] and sm['target']==r['target'] and
        not sm['full_C_delta_used'] and sm['H_pre_reads']==0 and sm['H_post_reads']==0 and
        sm['target_U_training_numeric_reads']==0,'Diagnostic legal scope and permission reuse')
    pm=sealed(p.with_name('predictions-complete.json'))
    require(not pm['held_target_post_consumed'] and pm['scope_id']==s['id'],'Held-post prediction barrier')
    require(sm['true_class_margin_available']==(s['kind']=='content'),'Business-out margin remains NA')
    return True

def verify_reuse():
    receipt=OUT/'full/reuse-complete.json'; proof=OUT/'full/reuse-seal.json'
    if receipt.exists():
        require(proof.exists(),'Unsealed prior full reuse requires inspection')
        checked(receipt,read(proof)['sha256'],'Previously certified pilot reuse')
        old=read(receipt);require(old['passed'] and old['source_handoff_gap_retained'],'Preserved original reuse decision')
        # Subsequent complete candidates are audited by their scope entry and
        # by the global barrier; they do not make pilot counts "incorrect".
        return old
    cfg=full_contract.contract(); counts=dict(kernels=0,head_scopes=0,heads=0,LR=0,diagnostics=0)
    for p in (OUT/'kernels').rglob('complete.json'):
        guard(); m=sealed(p); counts['kernels']+=1
        require(m['frozen_code_sha256']==cfg['fixed_source_sha256'] or
            all(cfg['fixed_source_sha256'].get(k)==v for k,v in m['frozen_code_sha256'].items()),'Compatible CC1 kernel source')
        r=next(r for r in cfg['roles'] if r['id']==m['role_id'])
        s=scopes.kernel_scope(r,m['train_contents'])
        require(m['train_tokens']==s['train_tokens'] and m['kind'] in ['P','G'] and
            m['contents']==m['train_tokens'] and m['center_context_residual_and_donor_exclusion'],
            'Compatible complete kernel and registered donor scope')
    for r in cfg['roles']:
        for s in scopes.role_scopes(r)['heads']:
            if _coord_head(r,s):counts['head_scopes']+=1;counts['heads']+=10
            if s['kind']!='final' and _diagnostic(r,s):counts['diagnostics']+=1
        if _models(r):counts['LR']+=10
    require(counts==dict(kernels=328,head_scopes=12,heads=120,LR=40,diagnostics=8),
        'First full recovery exact pilot endpoint coverage')
    proof=OUT/'verification/pilot-support-review/complete.json'; sealed(proof)
    result=dict(passed=True,counts=counts,independent_saved_risk_replay=rel(proof),
        source_handoff_gap_retained=True,old_stops_preserved=True,new_training=0,
        H_pre_reads=0,H_reads=0,target_U_training_numeric_reads=0)
    write(receipt,result);write(proof,dict(passed=True,sha256=sha(receipt)));return result

def counts():
    completed={11:0,12:0,15:0}; parents=0; heads=0; lr=0; diagnostics=0
    for p in (OUT/'kernels').rglob('complete.json'):
        d=read(p)
        if d.get('passed') and len(d['train_contents']) in completed:completed[len(d['train_contents'])]+=1
    for p in (OUT/'raw-views').rglob('generation-audit.json'):
        if (p.parent/'complete.json').exists(): parents+=int(read(p)['new_generation_visits'])
    for r in full_contract.contract()['roles']:
        if (OUT/'models'/r['id']/'complete.json').exists():lr+=10
        for s in scopes.role_scopes(r)['heads']:
            if (OUT/'heads'/s['id']/'complete.json').exists():heads+=10
            if s['kind']!='final' and (transfer_diagnostics._directory(r,s)/'complete.json').exists():diagnostics+=1
    return dict(kernels=completed,generated_parents=parents,heads=heads,LR=lr,diagnostics=diagnostics)

def forecast(enforce=True):
    # Unit costs are frozen pilot maxima, not tuned to make admission pass.
    old=read(OUT/'engineering/acceptance.json')['forecast']; c=counts(); comp={}
    for item in old['kernel_cardinality']:
        n=item['contents'];comp['remaining_kernel_'+str(n)]=max(0,item['full_new_total']-c['kernels'][n])*item['max_unit_seconds']
    comp['remaining_generation']=max(0,115200-c['generated_parents'])*old['components']['remaining_generation']/(115200-2304)
    comp['remaining_final_LR']=max(0,600-c['LR'])*old['components']['remaining_final_LR']/560
    # The main pilot timings included 96 basis heads; retain the frozen
    # conservative per-head maximum for all 5,400 logical heads, including PGT.
    comp['remaining_bias_heads']=max(0,5400-c['heads'])*old['components']['remaining_bias_heads']/5280
    comp['remaining_diagnostic_scoring']=max(0,480-c['diagnostics'])*old['components']['remaining_diagnostic_scoring']/472
    comp['future_inventory_H_statistics_report_closeout_allowance']=1200.
    estimate=activity()+1.25*sum(comp.values())
    result=dict(passed=estimate<=56160.,activity_seconds=activity(),counts=c,components=comp,
        safety_multiplier=1.25,conservative_total_seconds=estimate,gate_seconds=56160.,hard_seconds=70200.,
        frozen_pilot_unit_costs=True,old_forecast_not_relabelled=True)
    write(OUT/'full/forecast-latest.json',result)
    if enforce and not result['passed']:raise BudgetStop('CMB1 conservative full estimate exceeds approved 15.6-hour gate')
    return result

def all_roles(clock):
    cfg=full_contract.contract()
    for index,r in enumerate(cfg['roles'],1):
        guard(); f=scopes.final_scope(r)
        if not _models(r):
            admission(240.)
            with clock.phase('Full_P2_P4_formal',role_id=r['id']):
                s=coordinates.load(r,f);heads=workflow.fit_heads(r,f,s)
                require(_coord_head(r,f),'New complete formal head provenance')
                workflow.fit_formal_role(r,heads);require(_models(r),'New accepted formal classifier')
        for s in scopes.role_scopes(r)['heads']:
            if s['kind']=='final' or _diagnostic(r,s):continue
            admission(300.)
            with clock.phase('Full_P2_P3_diagnostic',role_id=r['id'],scope_id=s['id']):
                coordinate=coordinates.load(r,s);heads=workflow.fit_heads(r,s,coordinate)
                require(_coord_head(r,s),'New diagnostic head provenance')
                workflow.diagnose_scope(r,s,heads,coordinate)
                require(_diagnostic(r,s),'New complete legal-C diagnostic')
        progress('full_role_complete',completed=index,total=60,role_id=r['id'],H_reads=0)
        forecast()

def models_barrier():
    marker=OUT/'full/models-complete.json'
    if marker.exists(): return sealed(marker)
    cfg=full_contract.contract(); files=[]; endpoints=[]; head_scopes=0; diag=0
    for r in cfg['roles']:
        guard();require(_models(r),'All sixty formal classifiers must be complete')
        files.append(OUT/'models'/r['id']/'complete.json')
        for s in scopes.role_scopes(r)['heads']:
            require(_coord_head(r,s),'All head scopes complete');head_scopes+=1
            files.append(OUT/'heads'/s['id']/'complete.json')
            if s['kind']!='final':
                require(_diagnostic(r,s),'All frozen-C diagnostics complete');diag+=1
                files.append(transfer_diagnostics._directory(r,s)/'complete.json')
        for arm in ARMS:
            if arm in NEW_ARMS:
                p=OUT/'models'/r['id']/(arm+'.pt');meta=p.with_suffix('.json');digest=read(meta)['sha256']
            else:
                item=cfg['historical_models'][r['id']][arm];p=ROOT/item['path'];meta=ROOT/item['metadata'];digest=item['sha256']
            checked(p,digest,'Full endpoint before any H');files.extend([p,meta])
            endpoints.append(dict(role_id=r['id'],arm=arm,path=rel(p),sha256=digest,metadata=rel(meta)))
        # GBD fitted endpoints predate storage of mu/scale inside the model;
        # bind their exact original coordinate bundle before any H prediction.
        bundle=GBD/'materials'/r['id']/'bundle.pt'
        for p in [bundle,bundle.with_suffix('.json'),bundle.parent/'complete.json']:
            key=rel(p);require(key in cfg['fixed'],'Original GBD coordinate authority')
            checked(p,cfg['fixed'][key],'Full historical coordinate before H');files.append(p)
    require(head_scopes==540 and diag==480 and len(endpoints)==1020,'Full matrix coverage')
    seal(marker,files,roles=60,arms=17,arm_names=ARMS,endpoints=1020,new_classifiers=600,reused=420,
        endpoint_registry=endpoints,bias_heads=5400,diagnostic_scopes=480,
        contract_sha256=sha(full_contract.PATH),H_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0,
        source_handoff_gap_retained=True,all_endpoints_sealed_before_H=True)
    return read(marker)
