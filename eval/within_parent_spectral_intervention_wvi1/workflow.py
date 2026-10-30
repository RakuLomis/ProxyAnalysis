"""WVI1 fixed source training, global barriers, and post-only evaluation."""
from __future__ import annotations
import concurrent.futures
import hashlib
import math
import threading
import time

import numpy as np
import pandas as pd
import torch

import common
from common import ROOT, OUT, fs, rel, sha, read, write, seal, sealed, require, save_frame, save_tensor, progress
import designs
import readouts
import evaluate

MATERIALS=('SRC-RP0','SRC-RG0')
NEW_DESIGNS=('W50','W0','T50')


def optimizer_summary(value):
    names=('accepted','objective','max_gradient','raw_max_gradient','objective_replay_error',
           'gradient_replay_error','lbfgs_updates','newton_updates','function_evaluations',
           'seconds','cuda_event_seconds','lambda_x','lambda_F','bias_regularized','solver',
           'data_CE','linear_L2','fourier_L2','spectral_L2','regularization')
    return {key:value[key] for key in names if key in value}


def parallel(jobs, workers=4):
    streams=[torch.cuda.Stream() for _ in range(workers)]
    locks=[threading.Lock() for _ in streams]
    current=torch.cuda.current_stream()
    def invoke(index,job):
        k=index%workers
        with locks[k],torch.cuda.stream(streams[k]):
            streams[k].wait_stream(current)
            value=job()
            streams[k].synchronize()
            return value
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers,thread_name_prefix='WVI1-F') as pool:
        futures=[pool.submit(invoke,i,job) for i,job in enumerate(jobs)]
        results=[]
        failure=None
        for future in futures:
            try:
                results.append(future.result())
            except BaseException as exc:
                failure=failure or exc
                for pending in futures: pending.cancel()
        if failure is not None: raise failure
        return results


def reference_specs(cfg):
    return ([(m,'F',int(s)) for m in ('SRC-RP0','SRC-RG0','RR','S') for s in cfg['seeds']]
            +[(m,'L',0) for m in MATERIALS])


class Workflow:
    def __init__(self,cfg,reader,clock,access,pvd_reference=None):
        self.cfg,self.reader,self.clock,self.access=cfg,reader,clock,access
        self.tasks={t['id']:t for t in cfg['tasks']}
        self.pvd_reference=pvd_reference
        self.timings=[]

    def load_new(self,entry):
        common.guard()
        require(entry['path'].startswith(rel(OUT/'models')+'/'), 'WVI1 owned numerical endpoint namespace')
        require(sha(ROOT/entry['metadata_path'])==entry['metadata_sha256'], 'WVI1 new endpoint metadata SHA')
        meta=read(ROOT/entry['metadata_path'])
        require(meta['sha256']==entry['sha256'] and meta['fingerprint']==entry['fingerprint']
                and meta['optimizer']['accepted'], 'WVI1 new accepted model identity')
        require(sha(ROOT/entry['path'])==entry['sha256'], 'WVI1 new model bytes')
        value=torch.load(fs(ROOT/entry['path']),map_location='cuda',weights_only=True)
        require(value['weight'].shape==(6,231) and value['bias'].shape==(6,)
                and value['weight'].dtype==value['bias'].dtype==torch.float64
                and bool(torch.isfinite(value['weight']).all()) and bool(torch.isfinite(value['bias']).all()),
                'WVI1 owned post classifier schema')
        self.access(dict(operation='owned_model_read',numerical=True,accepted=True,path=entry['path'],
                         sha256=entry['sha256'],purpose='WVI1 frozen new classifier'))
        return value

    def run_task(self,taskid):
        common.guard()
        task=self.tasks[taskid];directory=OUT/'models'/taskid;done_path=directory/'complete.json'
        if fs(done_path).exists():
            done=sealed(done_path)
            require(done['contract_sha256']==sha(OUT/'contract.json') and done['passed'], 'WVI1 same-contract complete task')
            registry=read(directory/'registry.json')['endpoints']
            require(len(registry)==32, 'WVI1 cached complete32 endpoints')
            self.timings.append(done['timing'])
            return done
        started=time.perf_counter();timing=dict(source_task_id=taskid)
        t=time.perf_counter();bundle=self.reader.load_bundle(taskid)
        refs={(m,r,s):self.reader.load_reference(taskid,m,r,s) for m,r,s in reference_specs(self.cfg)}
        timing['authenticated_input_seconds']=time.perf_counter()-t
        t=time.perf_counter();built={};design_records=[];old_projection=[]
        for material in MATERIALS:
            data=bundle['datasets'][material]
            members=pd.DataFrame(data['members'])
            for seed in self.cfg['seeds']:
                seed=int(seed);value=designs.build(task,bundle,material,seed);built[(material,seed)]=value
                design_records.extend(value['diagnostics'])
                for label in task['missing']:
                    rows=members[(members.slot_type=='generated-source-U')&(members.class_id==int(label))]
                    index=torch.as_tensor(rows.row_index.to_numpy(np.int64),device='cuda',dtype=torch.long)
                    weights=data['mass'][index];parents=rows.parent_token.tolist()
                    base=designs.moments(value['O'][index],weights,parents)
                    if self.pvd_reference is not None:
                        old=self.pvd_reference[(self.pvd_reference.source_task_id==taskid)&
                            (self.pvd_reference.material==material)&(self.pvd_reference.seed==seed)&
                            (self.pvd_reference.class_id==int(label))]
                        require(len(old)==1, 'WVI1 PVD1 exact training moment key')
                        require(max(abs(base[k]-float(old.iloc[0][k])) for k in ('T_T','T_B','T_W'))<1e-10,
                                'WVI1 original material PVD1 trace replay')
                    V=refs[(material,'F',seed)]['weight'][:,167:]
                    A=V-V.mean(0,keepdim=True)
                    for design in ('O',*NEW_DESIGNS):
                        mom=base if design=='O' else designs.moments(value[design][index],weights,parents)
                        old_projection.append(dict(source_task_id=taskid,material=material,seed=seed,class_id=int(label),
                            design=design,**{'score_'+key:float((A@mom[matrix]@A.T).trace())
                                for key,matrix in [('T_T','total'),('T_B','between'),('T_W','within')]}))
        timing['design_build_seconds']=time.perf_counter()-t
        source_marker=self.cfg['entries'][taskid]['bundle_complete']['sha256']
        design_directory=OUT/'designs'/taskid;design_done=design_directory/'complete.json'
        if fs(design_done).exists():
            cached=sealed(design_done)
            require(cached['contract_sha256']==sha(OUT/'contract.json') and cached['source_material_receipt']==source_marker,
                    'WVI1 existing designs preserve source and contract')
        else:
            payload={m+'|'+str(s):dict(values={d:built[(m,int(s))][d] for d in designs.DESIGNS},
                         audit=built[(m,int(s))]['audit'],gamma_by_class=built[(m,int(s))]['gamma_by_class'])
                     for m in MATERIALS for s in self.cfg['seeds']}
            save_tensor(payload,design_directory/'training-designs.pt')
            save_frame(pd.DataFrame(design_records),design_directory/'geometry.parquet')
            save_frame(pd.DataFrame(old_projection),design_directory/'old-F-projection.parquet')
            write(design_directory/'audits.json',{m+'|'+str(s):built[(m,int(s))]['audit'] for m in MATERIALS for s in self.cfg['seeds']})
            seal(design_done,[design_directory/p for p in ('training-designs.pt','geometry.parquet','old-F-projection.parquet','audits.json')],
                 passed=True,source_task_id=taskid,contract_sha256=sha(OUT/'contract.json'),
                 source_material_receipt=source_marker,training_only=True,rows_unchanged=True)
        t=time.perf_counter();old_entries=[];reuse_audits=[]
        backend=readouts.backend(self.cfg)
        for material,rule,seed in reference_specs(self.cfg):
            data=bundle['datasets'][material];state=refs[(material,rule,seed)]
            old=self.reader.reference_entry(taskid,material,rule,seed)
            if rule=='L':
                _,_,audit=backend.original_audit(state,data['x'],data['y'],data['mass'],4.,None)
                require(audit['max_gradient']<=1e-5, 'WVI1 old L original stationarity')
            else:
                phi=built[(material,seed)]['O'] if material in MATERIALS else designs.frozen_phi(data['x'],bundle['basis'],seed)
                audit=readouts.audit_explicit(state,data,phi,self.cfg)
            difference=abs(audit['objective']-old['optimizer']['objective'])
            require(difference<1e-10, 'WVI1 immutable reference original risk replay')
            old.update(endpoint_id=evaluate.endpoint_id(taskid,material,'O',rule,seed),design='O',seed=seed,
                       new_fit=False,reused_old=True,accepted=True)
            old_entries.append(old)
            reuse_audits.append(dict(audit,source_task_id=taskid,material=material,rule=rule,seed=seed,
                                     objective_difference=difference,solver_rule=audit.get('rule','original-L')))
        timing['reference_replay_seconds']=time.perf_counter()-t

        def fit_job(material,seed,design):
            common.guard();data=bundle['datasets'][material];values=built[(material,seed)]
            phi=values[design]
            fingerprint=readouts.signature(task,material,design,seed,data,phi,bundle,values['audit'],self.cfg)
            path=directory/material/(design+'-seed'+str(seed)+'.pt');side=path.with_suffix('.json')
            identity=dict(endpoint_id=evaluate.endpoint_id(taskid,material,design,'F',seed),
                source_task_id=taskid,parent_role_id=task['parent_role_id'],role_target=task['role_target'],
                query_deployment=task['query_deployment'],group=task['group'],material=material,design=design,rule='F',seed=seed)
            if fs(side).exists():
                meta=read(side)
                require(meta['fingerprint']==fingerprint and meta['optimizer']['accepted'] and meta['contract_sha256']==sha(OUT/'contract.json'),
                        'WVI1 same-risk owned endpoint compatible')
                entry=dict(identity,path=rel(path),sha256=meta['sha256'],metadata_path=rel(side),metadata_sha256=sha(side),
                    fingerprint=fingerprint,accepted=True,new_fit=True,reused_old=False,optimizer=optimizer_summary(meta['optimizer']))
                state=self.load_new(entry);replay=readouts.audit_explicit(state,data,phi,self.cfg)
                require(abs(replay['objective']-meta['optimizer']['objective'])<1e-10,'WVI1 recovered explicit objective')
                return entry
            require(not fs(path).exists(), 'WVI1 unsealed endpoint is not reusable')
            state,optimizer,audit=readouts.fit_explicit(task,material,design,seed,data,phi,
                refs[(material,'L',0)],self.cfg,identity)
            state=dict(state,mu=bundle['mu'],scale=bundle['scale'],omega=bundle['basis']['seedmaps'][str(seed)]['omega'],
                       seed=seed,t=4.,kappa=1.,training_transform=design,inference_transform='original-Phi-post-only')
            save_tensor(state,path)
            meta=dict(identity,sha256=sha(path),fingerprint=fingerprint,optimizer=optimizer,independent_replay=audit,
                      contract_sha256=sha(OUT/'contract.json'),training_design_receipt_sha256=sha(design_done),
                      source_material_receipt_sha256=source_marker,t=4.,kappa=1.,lambda_x=.0025,lambda_F=.0025,
                      new_fit=True,generator_changed=False,inference_transform='original-Phi-post-only')
            write(side,meta)
            self.access(dict(operation='new_scientific_fit',path=rel(path),sha256=meta['sha256'],
                             endpoint_id=identity['endpoint_id'],numerical=False,accepted=True))
            return dict(identity,path=rel(path),sha256=meta['sha256'],metadata_path=rel(side),metadata_sha256=sha(side),
                        fingerprint=fingerprint,accepted=True,new_fit=True,reused_old=False,optimizer=optimizer_summary(optimizer))

        jobs=[lambda m=m,s=int(s),d=d:fit_job(m,s,d) for m in MATERIALS for s in self.cfg['seeds'] for d in NEW_DESIGNS]
        t=time.perf_counter();new_entries=parallel(jobs,4);timing['fit_seconds']=time.perf_counter()-t
        registry=new_entries+old_entries
        require(len(registry)==32 and len({e['endpoint_id'] for e in registry})==32,'WVI1 complete source32 endpoints')
        save_frame(pd.DataFrame(reuse_audits),directory/'reference-replay.parquet')
        write(directory/'registry.json',dict(passed=True,source_task_id=taskid,endpoints=registry))
        timing.update(scope_seconds=time.perf_counter()-started,new_fits=18,old_references=14)
        write(directory/'timing.json',timing)
        files=[directory/'registry.json',directory/'reference-replay.parquet',directory/'timing.json',design_done]
        files.extend(ROOT/name for name in read(design_done)['files'])
        for e in registry: files.extend([ROOT/e['path'],ROOT/e['metadata_path']])
        done=seal(done_path,files,passed=True,source_task_id=taskid,models=32,new_fits=18,reused_old=14,
                  contract_sha256=sha(OUT/'contract.json'),timing=timing,query_reads=0,generator_changed=False)
        self.access.flush();self.timings.append(timing)
        return done

    def models_barrier(self):
        common.guard();entries=[];files=[OUT/'contract.json',OUT/'contract-seal.json'];geometry=[];projected=[];audits=[]
        for task in self.cfg['tasks']:
            tid=task['id'];directory=OUT/'models'/tid;done=sealed(directory/'complete.json')
            require(done['passed'] and done['models']==32 and done['contract_sha256']==sha(OUT/'contract.json'), 'WVI1 all source tasks qualified')
            entries.extend(read(directory/'registry.json')['endpoints']);files.append(directory/'complete.json')
            files.extend(ROOT/key for key in done['files'])
            geometry.append(pd.read_parquet(fs(OUT/'designs'/tid/'geometry.parquet')))
            projected.append(pd.read_parquet(fs(OUT/'designs'/tid/'old-F-projection.parquet')))
            audits.append(pd.read_parquet(fs(directory/'reference-replay.parquet')))
        require(len(entries)==3840 and sum(e['new_fit'] for e in entries)==2160,'WVI1 global3840/2160 exact endpoint coverage')
        save_frame(pd.concat(geometry,ignore_index=True),OUT/'training-diagnostics/geometry.parquet')
        save_frame(pd.concat(projected,ignore_index=True),OUT/'training-diagnostics/old-F-projection.parquet')
        save_frame(pd.concat(audits,ignore_index=True),OUT/'training-diagnostics/reference-replay.parquet')
        files.extend([OUT/'training-diagnostics'/p for p in ('geometry.parquet','old-F-projection.parquet','reference-replay.parquet')])
        save_frame(pd.DataFrame(self.timings),OUT/'task-timing.parquet');files.append(OUT/'task-timing.parquet')
        result=seal(OUT/'models-complete.json',files,passed=True,source_tasks=120,
             source_task_ids=[t['id'] for t in self.cfg['tasks']],models=3840,new_fits=2160,reused_old=1680,
             endpoint_registry=entries,contract_sha256=sha(OUT/'contract.json'),labels_read=False,
             actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
        return result

    def predict(self):
        common.guard();models_path=OUT/'models-complete.json';model_registry=read(models_path)['endpoint_registry']
        old=self.reader.load_old_unlabelled_predictions(models_path)
        branches=self.reader.load_old_unlabelled_branches(models_path)
        allframes=[];files=[]
        for index,task in enumerate(self.cfg['tasks'],1):
            common.guard();tid=task['id'];directory=OUT/'predictions'/tid;marker=directory/'complete.json'
            if fs(marker).exists():
                cached=sealed(marker)
                require(cached['source_task_id']==tid and cached['rows']==768 and cached['models']==32
                        and cached['labels_read'] is False and cached['models_complete_sha256']==sha(models_path),
                        'WVI1 recovered predictions bind current whole-model barrier')
                frame=pd.read_parquet(fs(directory/'visits.parquet'))
            else:
                bundle=self.reader.load_bundle(tid);query=self.reader.load_query_post(tid,models_path)
                selected=[e for e in model_registry if e['source_task_id']==tid and e['new_fit']]
                frame=evaluate.make_predictions(task,bundle,query,selected,self.load_new,
                        old[old.source_task_id==tid],old_branches=branches[branches.source_task_id==tid])
                require(len(frame)==768,'WVI1 complete physical768 task predictions')
                save_frame(frame,directory/'visits.parquet')
                seal(marker,[directory/'visits.parquet'],passed=True,source_task_id=tid,models=32,rows=768,
                     models_complete_sha256=sha(models_path),labels_read=False)
            allframes.append(frame);files.extend([marker,directory/'visits.parquet'])
            if index%10==0: progress('source_predictions_complete',index=index,total=120)
        frame=pd.concat(allframes,ignore_index=True)
        require(len(frame)==92160 and frame.endpoint_id.nunique()==3840 and frame.visit_id.nunique()==288
                and not frame.duplicated(['endpoint_id','visit_id']).any(),'WVI1 all new/old prediction identities')
        save_frame(frame,OUT/'predictions/visits.parquet');files.append(OUT/'predictions/visits.parquet')
        seal(OUT/'predictions-complete.json',files,passed=True,source_tasks=120,
             source_task_ids=[t['id'] for t in self.cfg['tasks']],models=3840,rows=92160,
             contract_sha256=sha(OUT/'contract.json'),models_complete_sha256=sha(models_path),labels_read=False,
             actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
        self.access.flush()
        return frame

    def score(self,predictions):
        common.guard();labels=[]
        for task in self.cfg['tasks']:
            lab=self.reader.load_query_labels(task['id'],OUT/'predictions-complete.json')
            lab=lab.assign(source_task_id=task['id']);labels.append(lab)
        labels=pd.concat(labels,ignore_index=True)
        require(len(labels)==2880 and not labels.duplicated(['source_task_id','visit_id']).any(),'WVI1 all postseal labels')
        scored=predictions.merge(labels,on=['source_task_id','visit_id'],how='left',validate='many_to_one')
        require(len(scored)==92160 and scored.label_id.notna().all() and scored.content_id.nunique()==18,
                'WVI1 exact complete scored matrix')
        save_frame(scored,OUT/'scored/visits.parquet')
        seal(OUT/'scored/complete.json',[OUT/'scored/visits.parquet',OUT/'predictions-complete.json'],
             passed=True,rows=92160,labels_after_global_predictions=True)
        self.access.flush()
        return scored
