"""PCV1 complete fixed matrix, exact reuse and all-model pre-H barriers."""
from common import *
import full_contract
import workflow
import frozen_adapter
import diagnostics

def model_role(r):
    p=OUT/'models'/r['id']/'complete.json'
    if not p.exists():return False
    m=sealed(p)
    require(m['role_id']==r['id'] and m['arms']==9,'Complete nine-material role')
    frozen=ROOT/contract()['head_assets'][r['id']][final_scope(r)['id']]['complete_path']
    for arm in MATERIAL_ARMS:
        model=p.parent/(arm+'.pt');meta=read(model.with_suffix('.json'));op=meta['optimizer']
        require(meta['role_id']==r['id'] and meta['arm']==arm and float(meta['t'])==float(r['ptp_t']) and
            meta['frozen_head_complete_sha256']==sha(frozen) and op['accepted'] and
            op['max_gradient']<=1e-5 and op['objective_replay_error']<1e-10 and op['gradient_replay_error']<1e-10,
            'Accepted exact role, frozen head, t and original risk')
        checked(model,meta['sha256'],'Saved qualified LR')
        ma=ROOT/meta['material_audit'];checked(ma,meta['material_audit_sha256'],'Qualified material audit')
        a=read(ma)
        require(a['passed'] and a['role_id']==r['id'] and a['arm']==arm and
            a['training_fingerprint']==meta['training_fingerprint'] and a['old_delta_untouched'] and
            a['C_exact'] and a['rows']==832 and a['U_rows']==768 and
            a['mean_relative_error']<=1e-10 and a['within_parent_difference_error']<=1e-10 and
            a['centered_correction_error']<=1e-10 and a['alpha_zero_exact'] and a['CONST_exact'],
            'Fixed original PP class means and parent views')
        checked(ROOT/a['source_diagnostics'],a['source_diagnostics_sha256'],'Material diagnostic provenance')
    return True

def diagnostic_scope(r,s):
    p=diagnostics._directory(r,s)/'complete.json'
    if not p.exists():return False
    d=sealed(p);sm=read(p.with_name('summary.json'));pr=sealed(p.with_name('predictions-complete.json'))
    require(d['role_id']==r['id'] and d['scope_id']==s['id'] and d['heads']==5 and
        sm['passed'] and sm['scope_kind']==s['kind'] and sm['true_post_parents']==16 and
        not sm['S_parent_correspondence'] and not sm['T_permutation_registered'] and
        sm['H_post_reads']==0 and sm['target_U_training_numeric_reads']==0 and
        pr['scope_id']==s['id'] and not pr['held_target_post_consumed'],
        'Strict legal-C same-parent diagnostics and score-only barrier')
    return True

def reuse():
    marker=OUT/'full/reuse-complete.json'
    if marker.exists():return sealed(marker)
    require(read(OUT/'pilot-completion.json')['passed'],'Pilot completed')
    refs=[OUT/'pilot-completion.json',OUT/'verification/independent-risk-replay.json',
          OUT/'engineering/complete.json',OUT/'reports/pilot-complete.json']
    for r in pilot_roles():
        require(model_role(r),'All pilot models compatible');refs.append(OUT/'models'/r['id']/'complete.json')
        for s in pilot_scopes(r):
            require(diagnostic_scope(r,s),'All pilot diagnostics compatible')
            refs.append(diagnostics._directory(r,s)/'complete.json')
    rp=read(OUT/'verification/independent-risk-replay.json')
    require(rp['passed'] and len(rp['models'])==36 and len(rp['heads'])==60,'Independent accepted pilot replay')
    seal(marker,refs,roles=4,LR=36,diagnostics=8,frozen_heads_replayed=60,
        H_reads=0,new_fits=0,old_stops_preserved=True,source_handoff_gap_retained=True,
        contract_sha256=sha(full_contract.PATH))
    return read(marker)

def counts():
    result=dict(roles=0,LR=0,diagnostics=0,frozen_heads=0)
    for r in contract()['roles']:
        mr=(OUT/'models'/r['id']/'complete.json').exists()
        result['LR']+=9*mr;done=0
        for s in role_scopes(r):
            if s['kind']=='final':
                ap=OUT/'frozen-audits'/r['id']/'formal.json'
            else:
                ap=OUT/'frozen-audits'/r['id']/(s['kind']+'-'+str(s['index'])+'.json')
                flag=(diagnostics._directory(r,s)/'complete.json').exists()
                result['diagnostics']+=flag;done+=flag
            if ap.exists():result['frozen_heads']+=5
        result['roles']+=mr and done==8
    return result

def forecast(enforce=True):
    cfg=full_contract.contract();old=read(OUT/'engineering/acceptance.json')['forecast'];c=counts()
    comp=dict(remaining_LR=max(0,540-c['LR'])*old['LR_maximum_seconds'],
        remaining_material=max(0,540-c['LR'])*old['components']['remaining_material']/504.,
        remaining_formal_preparation=max(0,60-c['LR']//9)*old['components']['remaining_formal_preparation']/56.,
        remaining_diagnostics=max(0,480-c['diagnostics'])*old['components']['remaining_diagnostics']/472.,
        inventory_H_statistics_report_closeout=900.)
    estimate=activity()+1.25*sum(comp.values())
    result=dict(passed=estimate<=9360.,activity_seconds=activity(),counts=c,components=comp,
        safety_multiplier=1.25,conservative_total_seconds=estimate,gate_seconds=9360.,hard_seconds=11700.,
        frozen_pilot_unit_costs=True)
    write(OUT/'full/forecast-latest.json',result)
    if enforce and not result['passed']:raise BudgetStop('Full conservative estimate exceeds approved 2.6-hour gate')
    return result

def all_roles(clock):
    for index,r in enumerate(contract()['roles'],1):
        guard()
        if not model_role(r):
            admission(150.)
            with clock.phase('Full_formal_role',role_id=r['id']):
                with measure('full_formal_role',role_id=r['id'],target=r['target']):workflow.fit_role(r)
                require(model_role(r),'New role saved and exact original risk qualified')
        for s in role_scopes(r):
            if s['kind']=='final' or diagnostic_scope(r,s):continue
            admission(30.)
            with clock.phase('Full_diagnostic_scope',role_id=r['id'],scope_id=s['id']):
                with measure('full_diagnostic_scope',role_id=r['id'],target=r['target'],scope_kind=s['kind']):
                    heads=frozen_adapter.load_heads(r,s)
                    a=frozen_adapter.audit_heads(r,s,heads)
                    path=OUT/'frozen-audits'/r['id']/(s['kind']+'-'+str(s['index'])+'.json')
                    if path.exists():require(read(path)==canonical(a),'Accepted frozen audit immutable')
                    else:write(path,a)
                    diagnostics.run_scope(r,s,heads=heads)
                require(diagnostic_scope(r,s),'New legal-C scope qualified')
        progress('full_role_complete',completed=index,total=60,role_id=r['id'])
        forecast()

def scientific_barriers():
    cfg=full_contract.contract();diag_files=[];head_files=[]
    for r in cfg['roles']:
        for s in role_scopes(r):
            if s['kind']=='final':
                p=OUT/'frozen-audits'/r['id']/'formal.json';a=read(p)['head_replay']
            else:
                require(diagnostic_scope(r,s),'Every external diagnostic before H')
                dm=diagnostics._directory(r,s)/'complete.json';diag_files.extend([dm,dm.with_name('summary.json')])
                p=OUT/'frozen-audits'/r['id']/(s['kind']+'-'+str(s['index'])+'.json');a=read(p)
            require(a['passed'] and a['role_id']==r['id'] and a['scope_id']==s['id'] and
                len(a['heads'])==5 and a['new_head_fits']==0,'Frozen original head audit exact scope')
            for h in a['heads']:
                require(h['gradient_max']<=1e-8 and h['equation_relative_error']<=1e-10 and
                    h['gradient_replay_error']<=1e-10,'Frozen original head numerical gate')
            head_files.append(p)
    require(len(diag_files)==960 and len(head_files)==540,'All diagnostic and frozen-head audit coverage')
    dp=OUT/'full/diagnostics-complete.json';hp=OUT/'full/frozen-heads-complete.json'
    if not dp.exists():seal(dp,diag_files,roles=60,scopes=480,content=240,business=240,heads=5,H_reads=0)
    else:sealed(dp)
    if not hp.exists():seal(hp,head_files,roles=60,scopes=540,frozen_heads_replayed=2700,new_head_fits=0)
    else:sealed(hp)
    return dp,hp

def models_barrier():
    marker=OUT/'full/models-complete.json'
    if marker.exists():return sealed(marker)
    dp,hp=scientific_barriers();files=[dp,hp];registry=[];cfg=full_contract.contract()
    for r in cfg['roles']:
        guard();require(model_role(r),'All 540 trained classifiers qualified before H')
        files.append(OUT/'models'/r['id']/'complete.json')
        for arm in ARMS:
            if arm in MATERIAL_ARMS:
                p=OUT/'models'/r['id']/(arm+'.pt');meta=p.with_suffix('.json');digest=read(meta)['sha256']
            else:
                entry=cfg['historical_models'][r['id']][arm]
                p=ROOT/entry['path'];meta=ROOT/entry['metadata'];digest=entry['sha256']
                require(cfg['fixed'][rel(p)]==digest,'Authenticated old reference')
            checked(p,digest,'Full classifier before H');files.extend([p,meta])
            registry.append(dict(role_id=r['id'],arm=arm,path=rel(p),sha256=digest,metadata=rel(meta)))
        bundle=GBD/'materials'/r['id']/'bundle.pt'
        for p in [bundle,bundle.with_suffix('.json')]:
            require(rel(p) in cfg['fixed'],'Historical RR coordinate source')
            checked(p,cfg['fixed'][rel(p)],'Original preprocessing before H');files.append(p)
    require(len(registry)==720,'Twelve-arm complete matrix')
    seal(marker,files,roles=60,arms=12,arm_names=ARMS,endpoints=720,trained_classifiers=540,reused=180,
        endpoint_registry=registry,diagnostic_scopes=480,frozen_heads_replayed=2700,
        contract_sha256=sha(full_contract.PATH),H_reads=0,H_pre_reads=0,target_U_training_numeric_reads=0,
        source_handoff_gap_retained=True,all_endpoints_sealed_before_H=True)
    return read(marker)
