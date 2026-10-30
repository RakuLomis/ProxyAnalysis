"""MPB1-H1 exact global barriers and post-only outer inference."""
from __future__ import annotations
from io import BytesIO
import numpy as np
import pandas as pd
import torch
import common as c
import readouts
from full_runtime import FULL

POST_COLUMNS=['visit_id']+['Z167-POS_x%03d'%i for i in range(167)]

def certified_legacy_aggregates(resource):
    """Previously published aggregate CSV only, not historical H predictions."""
    source=resource['source_anchors']['STV1']
    stv=c.auth_json(c.ROOT/source['path'],source['sha256'],'pinned STV historical aggregate authority')
    key='outputs/position-shape-discriminative-readout-20261027/run-01/full/completion.json'
    c.require(key in stv['fixed'],'certified PSD completion direct historical member')
    completion=c.auth_json(c.ROOT/key,stv['fixed'][key],'historical PSD completed aggregate provenance')
    receipt=c.auth_json(c.ROOT/completion['report_receipt'],completion['report_receipt_sha256'],
        'historical PSD report aggregate receipt')
    table='docs/position-shape-discriminative-readout/tables/complete-results.csv'
    c.require(table in receipt['files'],'historical complete results direct member')
    path=c.checked(c.ROOT/table,receipt['files'][table],'previously published aggregate results CSV')
    frame=pd.read_csv(path)
    rows=[]
    for current,old in [('S-legacy','S-LR'),('L-P-legacy','L-P-OLD-LR')]:
        selected=frame[frame.arm.eq(old)]
        c.require(len(selected)==1,'one exact historical complete-pipeline aggregate')
        row=selected.iloc[0]
        rows.append(dict(arm=current,origin_arm=old,**{name:float(row[name]) for name in
            ('F1_U','F1_C','F1_all','accuracy_U','accuracy_C','CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all')}))
    return dict(passed=True,source=table,sha256=receipt['files'][table],rows=rows,
        row_level_predictions_read=False,labels_read=False,new_analysis_selection=False)

def frame_save(path,value):
    stream=BytesIO();value.to_parquet(stream,index=False);c.atomic(path,stream.getvalue())

def model_barrier(cfg,results):
    expected={(r['id'],a) for r in cfg['roles'] for a in c.ARMS};entries=[];files={}
    for result in results:
        receipt=c.verify_receipt(result['complete_path'])
        files[c.rel(result['complete_path'])]=c.sha(result['complete_path']);files.update(receipt['files'])
        for entry in result['entries']:
            row=dict(entry,endpoint_id=entry['role_id']+'::'+entry['arm'])
            for key,hkey in [('path','sha256'),('metadata_path','metadata_sha256')]:
                c.checked(c.ROOT/entry[key],entry[hkey],'global frozen qualified endpoint');files[entry[key]]=entry[hkey]
            entries.append(row)
    order={r['id']:i for i,r in enumerate(cfg['roles'])}
    entries.sort(key=lambda row:(order[row['role_id']],c.ARMS.index(row['arm'])))
    observed=[(row['role_id'],row['arm']) for row in entries]
    c.require(len(entries)==len(set(observed))==420 and set(observed)==expected,'all420 seven-arm outer identities')
    c.require(sum(row['new_scientific_model'] for row in entries)==188 and
        sum(row['exact_alias'] for row in entries)==112 and len({row['path'] for row in entries})==308,
        '188 new scientific parameters,120 historical parameters,112 aliases')
    c.immutable(FULL/'models-complete.json',dict(passed=True,files=files,
        contract_sha256=c.sha(FULL/'contract.json'),roles=60,models=420,role_ids=[r['id'] for r in cfg['roles']],
        endpoint_registry=entries,new_scientific_models=188,historical_unique_parameters=120,
        unique_parameter_models=308,exact_aliases=112,actual_H_post_reads=0,actual_H_label_reads=0,
        actual_H_pre_reads=0,target_U_training_numeric_reads=0))
    return entries

def load_state(entry):
    path=c.checked(c.ROOT/entry['path'],entry['sha256'],'frozen inference model parameters')
    c.checked(c.ROOT/entry['metadata_path'],entry['metadata_sha256'],'frozen inference model metadata')
    c.event(operation='frozen_state_for_post_inference',role_id=entry['role_id'],arm=entry['arm'],path=entry['path'],
        model_parameters=True,numerical=False,data_scope='model-parameters')
    return torch.load(path,map_location='cuda',weights_only=True)

@torch.no_grad()
def infer(role,frame,entries,state_loader=load_state):
    c.require(list(frame)==POST_COLUMNS and len(frame)==24 and frame.visit_id.is_unique,
        'exact24 raw post-only feature input')
    raw=frame[POST_COLUMNS[1:]].to_numpy(np.float64)
    c.require(np.isfinite(raw).all(),'finite raw post167')
    c.require(len(entries)==7 and {e['arm'] for e in entries}==set(c.ARMS),'same seven models per role')
    parts=[];state_cache={};score_cache={};coordinate=None
    for entry in entries:
        c.require(entry['role_id']==role['id'] and entry['accepted'],'qualified same-role endpoint')
        key=entry.get('path',entry['arm'])
        if key not in state_cache:state_cache[key]=state_loader(entry)
        state=state_cache[key]
        c.require(all(k in state for k in ('weight','bias','mu','scale')),'complete frozen post inference state')
        mu,scale=state['mu'],state['scale']
        c.require(mu.shape==scale.shape==(167,) and mu.is_cuda and scale.is_cuda and
            mu.dtype==scale.dtype==torch.float64 and bool(torch.isfinite(mu).all()) and
            bool(torch.isfinite(scale).all()) and bool((scale>0).all()),'frozen training coordinate')
        if coordinate is None:coordinate=(mu,scale)
        else:c.require(torch.equal(mu,coordinate[0]) and torch.equal(scale,coordinate[1]),'common original coordinate')
        if key not in score_cache:
            x=(torch.as_tensor(raw,device='cuda',dtype=torch.float64)-mu)/scale
            z=readouts.predict(state,x);logp=z.log_softmax(1);prob=logp.exp()
            score_cache[key]=tuple(value.cpu().numpy() for value in (z,logp,prob))
        z,logp,prob=score_cache[key]
        parts.append(pd.DataFrame(dict(role_id=role['id'],role_target=role['target'],query_deployment=role['target'],
            group=role['group'],arm=entry['arm'],endpoint_id=role['id']+'::'+entry['arm'],
            visit_id=frame.visit_id.astype(str).tolist(),prediction=z.argmax(1),exact_alias=entry.get('exact_alias',False),
            **{'score'+str(j):z[:,j] for j in range(6)},**{'logp'+str(j):logp[:,j] for j in range(6)},
            **{'p'+str(j):prob[:,j] for j in range(6)})))
    return pd.concat(parts,ignore_index=True)

def predict(cfg,entries,reader):
    parts=[];files=[]
    for index,role in enumerate(cfg['roles'],1):
        c.guard();frame=reader.load_post(role,FULL/'models-complete.json')
        value=infer(role,frame,[entry for entry in entries if entry['role_id']==role['id']])
        c.require(len(value)==168,'seven frozen models times24 visits')
        path=FULL/'predictions'/role['id']/'predictions.parquet'
        frame_save(path,value);files.append(path);parts.append(value)
        if index==1 or index%10==0:c.progress('H1_H_post_predictions',completed=index,total=60)
    predictions=pd.concat(parts,ignore_index=True)
    c.require(len(predictions)==10080 and not predictions.duplicated(['role_id','arm','visit_id']).any(),
        '10080 complete unique role-arm-visit predictions')
    c.seal(FULL/'predictions-complete.json',files,contract_sha256=c.sha(FULL/'contract.json'),roles=60,models=420,
        role_ids=[r['id'] for r in cfg['roles']],rows=10080,labels_read=False,
        models_complete_sha256=c.sha(FULL/'models-complete.json'),prediction_files=[c.rel(path) for path in files])
    return predictions

def score(cfg,predictions,reader):
    parts=[]
    for role in cfg['roles']:
        value=reader.load_labels(role,FULL/'predictions-complete.json').copy();value['role_id']=role['id'];parts.append(value)
    labels=pd.concat(parts,ignore_index=True)
    c.require(len(labels)==1440 and not labels.duplicated(['role_id','visit_id']).any(),'60role label identities')
    scored=predictions.merge(labels,on=['role_id','visit_id'],how='left',validate='many_to_one')
    c.require(len(scored)==10080 and scored.label_id.notna().all(),'all sealed predictions obtain labels only at scoring')
    path=FULL/'scoring/scored.parquet';frame_save(path,scored)
    c.seal(FULL/'scoring/complete.json',[path,FULL/'predictions-complete.json'],contract_sha256=c.sha(FULL/'contract.json'),
        rows=10080,labels_after_all_predictions=True)
    return scored

def collect_training_ledgers(results):
    slots=[];norms=[];audits=[]
    for result in results:
        directory=result['complete_path'].parent;role_id=result['entries'][0]['role_id']
        audits.append(result['material_audit'])
        for item in c.read(directory/'training-slots.json'):
            slots.extend(dict(role_id=role_id,arm=item['arm'],**row) for row in item['slots'])
            norms.append(dict(role_id=role_id,arm=item['arm'],t=item['t'],**item['weight_squared_norms']))
    c.write(FULL/'material-audits.json',audits);c.write(FULL/'training-slot-risks.json',slots);c.write(FULL/'training-weight-norms.json',norms)
    return dict(material_audits=audits,slot_risks=slots,weight_norms=norms)

def synthetic():
    rng=np.random.default_rng(2026103003);raw=rng.normal(size=(24,167));mu=rng.normal(size=167);scale=rng.uniform(.5,2.,167)
    role=dict(id='synthetic',target='synthetic-deployment',group='G0')
    frame=pd.DataFrame(raw,columns=POST_COLUMNS[1:]);frame.insert(0,'visit_id',['v'+str(i) for i in range(24)])
    states={arm:dict(weight=torch.tensor(rng.normal(size=(6,167)),device='cuda'),
        bias=torch.tensor(rng.normal(size=6),device='cuda'),mu=torch.tensor(mu,device='cuda'),
        scale=torch.tensor(scale,device='cuda')) for arm in c.ARMS}
    entries=[dict(role_id='synthetic',arm=arm,accepted=True,path=arm) for arm in c.ARMS]
    value=infer(role,frame,entries,lambda entry:states[entry['arm']]);error=0.
    for arm in c.ARMS:
        expected=((raw-mu)/scale)@states[arm]['weight'].cpu().numpy().T+states[arm]['bias'].cpu().numpy()
        actual=value[value.arm==arm][['score'+str(j) for j in range(6)]].to_numpy()
        error=max(error,float(np.max(np.abs(expected-actual))))
    c.require(error<1e-10 and len(value)==168,'independent post-only NumPy/CUDA forward')
    rejected=[]
    for name in ('label_id','content_id','is_U','pre','parent_token'):
        bad=frame.copy();bad[name]=0
        try:infer(role,bad,entries,lambda entry:states[entry['arm']])
        except RuntimeError:rejected.append(name)
    c.require(len(rejected)==5,'privileged inference columns rejected')
    return dict(passed=True,synthetic_only=True,numpy_forward_error=error,forbidden_fields_rejected=rejected,
        actual_H_reads=0,actual_training=False)
