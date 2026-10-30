"""TD1 fixed dispatch, bounded pilot and immutable whole-matrix phase barriers."""
from common import *
from materials import b_materials,c_materials,ensure_b_views,selection_query,frozen_outer_model
from linear import fit_linear,audit_replay
from train import slot_fingerprint,lr_fingerprint
from scheduler import dispatch_jobs,numerical_qualification
import gc

def model_path(scope,r,material,kind='LR',seed=None,recipe=None):
    base=OUT/scope/'models'/r['id']/material
    return base/(kind+(f'-{recipe}' if recipe else '')+(f'-s{seed}' if seed is not None else '')+'.pt')

def cached_lr(path,slot,t,context):
    fingerprint=slot_fingerprint(slot)
    if path.exists():
        m=artifact(path); info=read(path.with_suffix('.json'))
        require(info['training_fingerprint']==fingerprint and float(info['t'])==float(t),
                'Existing TD1 LR scope/objective fingerprint changed')
        require(info['optimizer']['accepted'] is True,'Existing LR not accepted')
        return m
    m,log=fit_linear(slot,t,context)
    put(path,m,training_fingerprint=fingerprint,t=float(t),optimizer=log,**context)
    return m

def pre_fit_initializers(tasks,scope,family,concurrency=None):
    """Use the qualified LR schedule for the same, previously missing 840 fits.

    This helper never fits an outer baseline, opens a validation/query package,
    or adds an alternative initializer.  It prepares the exact files cached_lr
    would otherwise create serially, with identical fingerprints/t/metadata.
    """
    from scheduler import train_initializers
    tasks=list(tasks)
    require((scope,family) in {('B','B'),('C/selection','C')},'Unregistered LR preparation family')
    if concurrency is None:
        qualification=read(OUT/'pilot/complete.json')
        require(qualification.get('passed') is True,'LR dispatch needs accepted engineering qualification')
        concurrency=int(qualification['LR_concurrency'])
    require(concurrency in {1,8,32},'Unqualified LR concurrency')
    cases=[];reused=0
    for r in tasks:
        guard()
        require(r['kind']==('source' if family=='B' else 'selection'),'LR preparation task scope')
        bag=b_materials(r) if family=='B' else c_materials(r)
        for material,slot in bag.items():
            path=model_path(scope,r,material)
            t=4. if family=='B' else r['t_effective']
            context=dict(role_id=r['id'],arm=('B-' if family=='B' else 'selection-')+material)
            if path.exists():
                cached_lr(path,slot,t,context);reused+=1
            else:
                cases.append(dict(id=r['id']+'/'+family+'/'+material,slot=slot,t=t,path=path,
                                  context=context,training_fingerprint=slot_fingerprint(slot)))
    result=train_initializers(cases,concurrency)
    result.update(reused=reused,scope=scope,family=family,tasks=len(tasks),
                  registered_total_unchanged=True,query_reads=0)
    progress('TD1_LR_initializers',new_fits=result['fits'],reused=reused,scope=scope,
             concurrency=concurrency,seconds=result['seconds'])
    return result

def b_jobs(tasks):
    for r in tasks:
        bag=b_materials(r)
        for material,slot in bag.items():
            p=model_path('B',r,material)
            init=cached_lr(p,slot,4.,dict(role_id=r['id'],arm='B-'+material))
            npath=model_path('B',r,material,'N',20261020,B_RECIPE['id'])
            if npath.exists():
                m=artifact(npath); require(m['training_fingerprint']==slot_fingerprint(slot),'B N cache changed')
                require(m.get('initial_lr_sha256')==lr_fingerprint(init),'B N initializer cache changed')
                continue
            yield dict(id=r['id']+'/B/'+material,slot=slot,init_model=init,
                       recipe=B_RECIPE,seed=20261020,path=npath)

def selection_jobs(tasks):
    for r in tasks:
        bag=c_materials(r)
        for material,slot in bag.items():
            p=model_path('C/selection',r,material)
            init=cached_lr(p,slot,r['t_effective'],dict(role_id=r['id'],arm='selection-'+material))
            for recipe in RECIPES:
                npth=model_path('C/selection',r,material,'N',20261020,recipe['id'])
                if npth.exists():
                    m=artifact(npth)
                    require(m['training_fingerprint']==slot_fingerprint(slot),'Selection cache changed')
                    require(m.get('initial_lr_sha256')==lr_fingerprint(init),'Selection N initializer cache changed')
                    continue
                yield dict(id=r['id']+'/'+material+'/'+recipe['id'],slot=slot,init_model=init,
                           recipe=recipe,seed=20261020,path=npth)

def seal_models(scope,tasks,materials,selection=False):
    files=[]
    for r in tasks:
        for material in materials:
            lp=model_path(scope,r,material)
            files.extend([lp,lp.with_suffix('.json')])
            recipes=RECIPES if selection else [B_RECIPE]
            for recipe in recipes:
                p=model_path(scope,r,material,'N',20261020,recipe['id'])
                require(p.exists(),'Missing registered model endpoint')
                files.extend([p,p.with_suffix('.json')])
    return seal(OUT/scope/'models/complete.json',files,task_ids=[r['id'] for r in tasks],
                NN=len(tasks)*len(materials)*(4 if selection else 1),LR=len(tasks)*len(materials))

def selection_choices():
    from models import predict
    verify_seal(OUT/'C/selection/models/complete.json')
    path=OUT/'C/selection/choices.json'
    if path.exists():
        verify_seal(OUT/'C/selection/complete.json'); return read(path)
    c=contract(); records=[]; choices={}
    for r in c['selection_tasks']:
        q=selection_query(r); require(len(q)==24,'Source-U validation visit count')
        raw=tensor(q[POS]); y=tensor(truths(q),torch.long)
        for material in ['S','Raw','P','G']:
            for recipe in RECIPES:
                p=model_path('C/selection',r,material,'N',20261020,recipe['id'])
                with torch.no_grad():
                    logits=predict(artifact(p),raw)
                    ce=F.cross_entropy(logits,y,reduction='none').cpu().numpy()
                qq=q[['content_id','protocol','label_id']].copy(); qq['CE']=ce
                # Exactly one content per business, four repeats, three source deployments.
                value=float(qq.groupby(['protocol','label_id','content_id']).CE.mean().mean())
                records.append(dict(role_id=r['parent_role_id'],selection_id=r['id'],material=material,
                                    recipe=recipe['id'],CE=value,rows=24))
    d=pd.DataFrame(records); require(len(d)==1920,'Selection comparison matrix incomplete')
    save(d,OUT/'C/selection/source-validation.parquet')
    mean=d.groupby(['role_id','material','recipe']).CE.mean().reset_index()
    for r in c['roles']:
        choices[r['id']]={}
        for material in ['S','Raw','P','G']:
            a=mean[(mean.role_id==r['id'])&(mean.material==material)]
            require(len(a)==4,'Fair four-recipe selection missing')
            best=float(a.CE.min())
            tied=[x for x in RECIPES if float(a.loc[a.recipe==x['id'],'CE'].iloc[0])<=best+1e-10]
            winner=sorted(tied,key=lambda v:(-v['gamma'],v['lr'],v['id']))[0]
            choices[r['id']][material]=dict(winner,validation_CE=float(a.loc[a.recipe==winner['id'],'CE'].iloc[0]))
    obj=dict(choices=choices,selection_seed=20261020,source_U_only=True,H_reads=0,
             historical_t_conditioning=True,query_AB_used_for_selection=False)
    write(path,obj)
    seal(OUT/'C/selection/complete.json',[path,OUT/'C/selection/source-validation.parquet'],roles=60,choices=240)
    return obj

def outer_jobs():
    choice=selection_choices()['choices']
    for r in contract()['roles']:
        bag=c_materials(r)
        for material,slot in bag.items():
            init=frozen_outer_model(r,material)
            for seed in SEEDS:
                recipe=choice[r['id']][material]
                p=model_path('C',r,material,'N',seed,recipe['id'])
                if p.exists():
                    m=artifact(p); require(m['training_fingerprint']==slot_fingerprint(slot),'Outer cache changed')
                    require(m.get('initial_lr_sha256')==lr_fingerprint(init),'Outer N initializer cache changed')
                    continue
                yield dict(id=r['id']+'/'+material+f'/s{seed}',slot=slot,init_model=init,
                           recipe={k:recipe[k] for k in ['id','lr','gamma']},seed=seed,path=p)

def seal_outer():
    choices=read(OUT/'C/selection/choices.json')['choices']; files=[]
    for r in contract()['roles']:
        for material in ['S','Raw','P','G']:
            # Compatibility file is produced by material code; its inputs and old models are frozen.
            for seed in SEEDS:
                p=model_path('C',r,material,'N',seed,choices[r['id']][material]['id'])
                require(p.exists(),'Missing outer N endpoint'); files.extend([p,p.with_suffix('.json')])
            old=(OLD if material in ['P','G'] else PQ2)/'models/outer'/r['id']/(ARM_MAP[material]+'.pt')
            files.extend([old,old.with_suffix('.json')])
    return seal(OUT/'manifests/all-outer-models-seal.json',files,new_NN=720,frozen_LR=240,
                H_pre_reads=0,target_U_training_numeric_reads=0)

def run_pilot():
    from contract import freeze_code
    require((OUT/'A/complete.json').exists(),'A must complete before engineering pilot')
    require(not (OUT/'pilot/promotion.json').exists(),'TD1 already promoted')
    freeze_code(); cfg=contract()
    rr=[r for r in cfg['roles'] if r['id'] in cfg['pilot_role_ids']]
    ss=[r for r in cfg['source_tasks'] if r['id'] in cfg['pilot_source_ids']]
    ii=[r for r in cfg['selection_tasks'] if r['parent_role_id'] in cfg['pilot_role_ids']]
    require((len(rr),len(ss),len(ii))==(4,4,8),'Fixed pilot membership')
    from tests_models import run_synthetic
    with stage('pilot_synthetic'):
        write(OUT/'pilot/synthetic-model-tests.json',run_synthetic())
    with stage('pilot_materials'):
        t=time.perf_counter()
        for r in ss: ensure_b_views(r)
        generated_seconds=time.perf_counter()-t
        # Engineering LR/N cases use independent eligible training tensors only.
        cases=[]; lr_cases=[]
        for r in rr:
            for material,slot in c_materials(r).items():
                init=frozen_outer_model(r,material)
                for seed in SEEDS[:2]:
                    cases.append(dict(id='engineering/'+r['id']+'/'+material+str(seed),slot=slot,
                                      init_model=init,seed=seed,recipe=B_RECIPE))
                    lr_cases.append(dict(id='engineering/'+r['id']+'/'+material+str(seed),slot=slot,
                                         t=r['t_effective'],context={'role_id':r['id'],'arm':'engineering-'+material}))
        require(len(cases)==len(lr_cases)==32,'32 fixed engineering cases')
    with stage('pilot_engineering'):
        engineering=numerical_qualification(cases,lr_cases,OUT/'pilot')
    # Qualify source-only training cost; no H predictions and no B query scores.
    with stage('pilot_B_train'):
        bt=time.perf_counter(); pre_fit_initializers(ss,'B','B')
        bresult=dispatch_jobs(b_jobs(ss)); bseconds=time.perf_counter()-bt
    with stage('pilot_C_selection_train'):
        ct=time.perf_counter(); pre_fit_initializers(ii,'C/selection','C')
        cresult=dispatch_jobs(selection_jobs(ii)); cseconds=time.perf_counter()-ct
    with stage('pilot_budget'):
        # Prefix implementation reports true full-shape update costs, not just kernel events.
        nbench=engineering.get('N',engineering.get('NN',{}))
        ejson=OUT/'pilot/numerical-qualification.json'
        if ejson.exists(): engineering=read(ejson)
        # Fixed factor2 allowance reflects source task heterogeneity and scoring/IO uncertainty.
        observed=elapsed()
        generation_full=generated_seconds*30
        btrain_full=bseconds*30
        cselect_full=cseconds*15
        # Outer N is <=2944 rows vs inner <=2704; inner NN count128 scales to outer720.
        outer_full=cseconds*(720/128)*1.25
        prediction_score_allowance=max(600.,(bseconds+cseconds)*.3)
        remaining_nominal=max(0.,generation_full-generated_seconds)+max(0.,btrain_full-bseconds)+max(0.,cselect_full-cseconds)+outer_full+prediction_score_allowance
        conservative=observed+2*remaining_nominal
        forecast=dict(passed=conservative<=23040,activity_seconds_so_far=observed,
            median_total_seconds=observed+remaining_nominal,conservative_total_seconds=conservative,
            conservative_gate_seconds=23040,total_cap_seconds=28800,
            pilot_cap_seconds=3600,generation_4tasks_seconds=generated_seconds,
            B_4tasks_train_seconds=bseconds,C_8scopes_train_seconds=cseconds,
            outer_shape_factor=1.25,remaining_factor=2.,prediction_score_allowance=prediction_score_allowance,
            numerical_qualification=engineering)
        write(OUT/'pilot/budget-gate.json',forecast)
        require(forecast['passed'],'TD1 conservative full forecast exceeds authorized 6.4h gate')
        write(OUT/'pilot/promotion.json',dict(passed=True,forecast=forecast,H_pre_reads=0,U_training_numeric_reads=0))
    promote(); progress('pilot_promoted',conservative_total_seconds=conservative)
    return forecast

def run_full():
    require((OUT/'pilot/promotion.json').exists() and read(OUT/'pilot/promotion.json')['passed'],
            'TD1 full requires engineering and budget promotion')
    codecheck(); cfg=contract()
    with stage('B_training_complete'):
        pre_fit_initializers(cfg['source_tasks'],'B','B')
        dispatch_jobs(b_jobs(cfg['source_tasks']))
        seal_models('B',cfg['source_tasks'],['R','P','G'])
    from cross_evaluate import predict_b,score_b
    with stage('B_prediction_score'):
        predict_b(); score_b()
    with stage('C_selection_complete'):
        pre_fit_initializers(cfg['selection_tasks'],'C/selection','C')
        dispatch_jobs(selection_jobs(cfg['selection_tasks']))
        seal_models('C/selection',cfg['selection_tasks'],['S','Raw','P','G'],selection=True)
        selection_choices()
    with stage('C_outer_models'):
        dispatch_jobs(outer_jobs()); seal_outer()
    from evaluate import predict_c,score_c
    with stage('C_outer_prediction_score'):
        predict_c(); score_c()
    from report import report
    with stage('final_report'):
        report()
    progress('TD1_completed')
