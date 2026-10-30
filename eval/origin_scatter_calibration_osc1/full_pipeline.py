"""OSC1 complete source tasks and global model/post/label barriers."""
from __future__ import annotations
import hashlib
import time
import pandas as pd
import torch
import common
import calibration
import readouts
import workflow
import c_loco
import evaluate
from full_runtime import FULL,GATE


def policy_from_pack(pack):
    result={}
    for kind in ('P','G'):
        gen={};real={}
        for label in sorted(set(pack[kind]['labels'].cpu().tolist())):
            ix=(pack[kind]['labels']==label).nonzero().flatten();n=len(ix)
            common.require(n==12,'OSC1 C three contents four parents')
            gen[label]=dict(x=pack[kind]['generated'][ix].reshape(n*8,167),
                mass=torch.full((n*8,),1/(n*8),device='cuda',dtype=torch.float64),
                parent_ids=[str(j) for j in ix.cpu().tolist() for _ in range(8)])
            ri=(pack['real_labels']==label).nonzero().flatten()
            common.require(len(ri)==12,'OSC1 true C marginal per class')
            real[label]=dict(x=pack['real'][ri],mass=torch.full((12,),1/12,device='cuda',dtype=torch.float64),
                            parent_ids=['real-'+str(j) for j in ri.cpu().tolist()])
        result[kind]=calibration.fit_c(gen,real)
    return result


def load_state(entry,log,purpose='OSC1 globally sealed source model'):
    common.guard();path=common.ROOT/entry['path']
    common.checked(path,entry['sha256'],purpose)
    value=torch.load(common.fs(path),map_location='cuda',weights_only=True)
    log(dict(operation='source_frozen_model_read',path=entry['path'],sha256=entry['sha256'],
             numerical=True,accepted=True,purpose=purpose))
    return value


def reuse_audit(task,cfg,bundle,policies,entries,log):
    """Same mathematical risks, independently replayed; no fitting."""
    rows=[];built={}
    for material,kind in workflow.KINDS.items():
        value=calibration.transform_dataset(bundle['datasets'][material],task['missing'],policies[kind]['policy'])
        for design,data in value['datasets'].items():built[(material,design)]=data
    for e in entries:
        common.guard();m,d,r,s=e['material'],e['design'],e['rule'],int(e['seed'])
        data=bundle['datasets'][m] if d=='O' else built[(m,d)]
        state=load_state(e,log,'OSC1 inherited endpoint independent original-risk verification')
        if d=='O':
            audit=readouts.verify_reuse(e,state,data,bundle,cfg,r,None if r=='L' else s)
        else:
            identity=workflow._entry_identity(task,m,d,r,s)
            fingerprint=readouts.signature(data,bundle,r,None if r=='L' else s,context=identity)
            common.require(fingerprint==e['fingerprint'],'OSC1 prior same x/y/mass/coordinate risk')
            audit=readouts.audit_state(r,state,data,bundle,cfg,None if r=='L' else s)
            common.require(abs(audit['objective']-e['optimizer']['objective'])<1e-10,
                           'OSC1 inherited accepted endpoint risk replay')
        rows.append(dict(source_task_id=task['id'],endpoint_id=e['endpoint_id'],**audit))
    return rows


class Pipeline:
    def __init__(self,cfg,reader,clock,log):
        self.cfg,self.reader,self.clock,self.log=cfg,reader,clock,log
        self.timings=[];self.registries={};self.reuse_rows=[]

    def run_task(self,task):
        start=time.perf_counter();tid=task['id'];bundle=self.reader.load_bundle(tid)
        t=time.perf_counter();pack=c_loco.build(task,bundle);csec=time.perf_counter()-t
        t=time.perf_counter();policies=policy_from_pack(pack);psec=time.perf_counter()-t
        folder=common.OUT/'calibration'/hashlib.sha256(tid.encode()).hexdigest()[:20]
        path=folder/'policy.json'
        if common.fs(path).exists():common.require(common.read(path)==common.canonical(policies),'OSC1 same C policy on full reuse')
        else:
            common.write(path,policies)
            common.seal(folder/'complete.json',[path],passed=True,task_id=tid,
                contract_sha256=common.sha(common.OUT/'contract.json'),C_LOCO_signature=pack['input_signature'])
        done=workflow.run_task(task,self.cfg,self.reader,self.clock,self.log,policies,bundle=bundle)
        audited=0.;t=time.perf_counter()
        if done.get('resumed_complete'):
            replay_path=FULL/'reuse-audits'/tid/'complete.json'
            if common.fs(replay_path).exists():
                receipt=common.sealed(replay_path)
                common.require(receipt['full_contract_sha256']==common.sha(FULL/'contract.json'),
                               'OSC1 full reuse audit contract')
            else:
                rows=reuse_audit(task,self.cfg,bundle,policies,done['registry'],self.log)
                p=replay_path.parent/'original-risk-replay.parquet'
                common.save_frame(pd.DataFrame(rows),p)
                common.seal(replay_path,[p],passed=True,source_task_id=tid,models=32,
                    full_contract_sha256=common.sha(FULL/'contract.json'),original_risks_unchanged=True)
            audited=time.perf_counter()-t
        row=dict(done.get('timing',{}),source_task_id=tid,role_target=task['role_target'],
            query_deployment=task['query_deployment'],C_loco_seconds=csec,policy_seconds=psec,
            inherited_risk_audit_seconds=audited,scope_seconds=time.perf_counter()-start,
            resumed_complete=bool(done.get('resumed_complete')),new_fits_this_session=done['new_fits_this_session'])
        self.timings.append(row);self.registries[tid]=done['registry']
        common.save_frame(pd.DataFrame(self.timings),FULL/'task-timing.parquet')
        self.log.flush();return row

    def forecast(self,remaining):
        cold=self.cfg['pilot_cold_max_seconds']
        new=[r['scope_seconds'] for r in self.timings if not r['resumed_complete']]
        maximum=max([float(cold),*new])
        total=self.clock.activity()+remaining*maximum*1.25+900.
        value=dict(passed=total<=GATE,activity_seconds=self.clock.activity(),remaining_tasks=remaining,
            slowest_cold_scope_seconds=maximum,remaining_conservative_seconds=remaining*maximum*1.25+900.,
            cumulative_conservative_seconds=total,gate_seconds=GATE,hard_seconds=9000.)
        common.write(FULL/'forecast-latest.json',value)
        common.require(value['passed'],'OSC1 cumulative conservative forecast exceeds authorized 2-hour gate')
        return value

    def models_barrier(self):
        path=FULL/'models-complete.json'
        if common.fs(path).exists():
            receipt=common.sealed(path)
            self.reader.validate_models_barrier(path)
            self.cfg['actual_new_fits']=receipt['actual_new_fits']
            return receipt['endpoint_registry']
        entries=[];files=[FULL/'contract.json',FULL/'contract-seal.json']
        geometry=[];policy_rows=[]
        for task in self.cfg['source_tasks']:
            common.guard();tid=task['id'];folder=common.OUT/'models'/tid
            done=common.sealed(folder/'complete.json')
            common.require(done['passed'] and done['models']==32,'OSC1 complete source32 task')
            registry=common.read(folder/'registry.json')['endpoints'];entries+=registry
            files.extend([folder/'complete.json',folder/'registry.json'])
            for e in registry:files.extend([common.ROOT/e['path'],common.ROOT/e['metadata_path']])
            gp=common.OUT/'materials'/tid/'geometry.parquet';geometry.append(pd.read_parquet(common.fs(gp)))
            files.extend([common.OUT/'materials'/tid/'complete.json',gp])
            cp=common.OUT/'calibration'/hashlib.sha256(tid.encode()).hexdigest()[:20]/'policy.json'
            for kind,policy in common.read(cp).items():
                policy_rows.append(dict(source_task_id=tid,query_deployment=task['query_deployment'],kind=kind,**policy['policy']))
        common.require(len(entries)==3840 and len({e['endpoint_id'] for e in entries})==3840,
                       'OSC1 all complete source3840 endpoints')
        self.cfg['actual_new_fits']=sum(bool(e['new_fit']) for e in entries)
        common.save_frame(pd.concat(geometry,ignore_index=True),FULL/'training-diagnostics/geometry.parquet')
        common.save_frame(pd.DataFrame(policy_rows),FULL/'training-diagnostics/policies.parquet')
        files += [FULL/'training-diagnostics/geometry.parquet',FULL/'training-diagnostics/policies.parquet']
        path=FULL/'models-complete.json'
        common.seal(path,list(dict.fromkeys(files)),passed=True,source_tasks=120,
            source_task_ids=[t['id'] for t in self.cfg['source_tasks']],models=3840,endpoint_registry=entries,
            contract_sha256=common.sha(FULL/'contract.json'),actual_new_fits=self.cfg['actual_new_fits'],
            old_reference_endpoints=1920,query_reads=0,actual_H_reads=0,source_query_pre_reads=0,
            target_U_training_numeric_reads=0)
        self.reader.validate_models_barrier(path);return entries

    def predict(self,entries):
        global_marker=FULL/'predictions-complete.json'
        if common.fs(global_marker).exists():
            self.reader.validate_predictions_barrier(global_marker)
            receipt=common.sealed(global_marker);p=FULL/'predictions/visits.parquet'
            common.checked(p,receipt['files'][common.rel(p)],'OSC1 same globally sealed post-only predictions')
            value=pd.read_parquet(common.fs(p))
            common.require(len(value)==92160 and not {'label_id','content_id','is_U'}.intersection(value),
                           'OSC1 reused predictions remain label-free')
            self.log(dict(operation='own_sealed_predictions_reused',numerical=True,accepted=True,
                          path=common.rel(p),sha256=receipt['files'][common.rel(p)],rows=len(value)))
            return value
        frames=[];members=[]
        for task in self.cfg['source_tasks']:
            common.guard();tid=task['id']
            p=FULL/'predictions'/tid/'visits.parquet';task_marker=p.parent/'complete.json'
            if common.fs(task_marker).exists():
                receipt=common.sealed(task_marker)
                common.require(receipt['source_task_id']==tid and receipt['rows']==768
                    and receipt['models_complete_sha256']==common.sha(FULL/'models-complete.json')
                    and receipt['contract_sha256']==common.sha(FULL/'contract.json'),
                    'OSC1 exact frozen partial prediction cache')
                frame=pd.read_parquet(common.fs(p));frames.append(frame);members.extend([p,task_marker]);continue
            common.require(not common.fs(p).exists(),'OSC1 unsealed prediction preserved, not silently reused')
            bundle=self.reader.load_bundle(tid)
            query=self.reader.load_query_post(tid,FULL/'models-complete.json')
            local=[e for e in entries if e['source_task_id']==tid]
            frame=evaluate.make_predictions(task,bundle,query,local,
                lambda e:load_state(e,self.log,'OSC1 globally sealed frozen post-only inference'))
            common.save_frame(frame,p)
            common.seal(task_marker,[p],passed=True,source_task_id=tid,rows=768,labels_read=False,
                contract_sha256=common.sha(FULL/'contract.json'),
                models_complete_sha256=common.sha(FULL/'models-complete.json'))
            members.extend([p,task_marker]);frames.append(frame)
        allrows=pd.concat(frames,ignore_index=True)
        common.require(len(allrows)==92160 and allrows.endpoint_id.nunique()==3840 and allrows.visit_id.nunique()==288,
                       'OSC1 all physical frozen predictions before labels')
        path=FULL/'predictions/visits.parquet';common.save_frame(allrows,path)
        common.seal(FULL/'predictions-complete.json',[path,*members,FULL/'models-complete.json'],passed=True,
            source_tasks=120,source_task_ids=[t['id'] for t in self.cfg['source_tasks']],models=3840,rows=92160,
            prediction_files=[common.rel(path)],labels_read=False,contract_sha256=common.sha(FULL/'contract.json'),
            models_complete_sha256=common.sha(FULL/'models-complete.json'),actual_H_reads=0,source_query_pre_reads=0,
            target_U_training_numeric_reads=0)
        self.log.flush();return allrows

    def score(self,predictions):
        previous=FULL/'scored/complete.json'
        if common.fs(previous).exists():
            self.reader.validate_predictions_barrier(FULL/'predictions-complete.json')
            receipt=common.sealed(previous);p=FULL/'scored/visits.parquet'
            value=pd.read_parquet(common.fs(p))
            common.require(receipt['labels_after_all_predictions'] and len(value)==92160,'OSC1 same sealed scoring reuse')
            self.log(dict(operation='own_postseal_scored_reused',numerical=True,accepted=True,
                          path=common.rel(p),sha256=receipt['files'][common.rel(p)],rows=len(value)))
            return value
        labels=[]
        self.reader.validate_predictions_barrier(FULL/'predictions-complete.json')
        for task in self.cfg['source_tasks']:
            value=self.reader.load_query_labels(task['id'],FULL/'predictions-complete.json')
            labels.append(value.assign(source_task_id=task['id']))
        labels=pd.concat(labels,ignore_index=True)
        common.require(len(labels)==2880 and not labels.duplicated(['source_task_id','visit_id']).any(),
                       'OSC1 all postseal labels')
        scored=predictions.merge(labels,on=['source_task_id','visit_id'],how='left',validate='many_to_one')
        common.require(len(scored)==92160 and scored.label_id.notna().all(),'OSC1 complete scored source query matrix')
        path=FULL/'scored/visits.parquet';common.save_frame(scored,path)
        common.seal(FULL/'scored/complete.json',[path,FULL/'predictions-complete.json'],passed=True,
            rows=92160,labels_after_all_predictions=True,actual_H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
        self.log.flush();return scored


def completion_synthetic(fixture,fixture_cfg):
    """Exercise real pipeline I/O, barriers and idempotence on artificial rows.

    Numerical inference and the strict query gate each have their independent
    synthetic tests. This covers the controller-to-pipeline call interface and
    closeout without reading a real model, query, or training package.
    """
    import ast
    import uuid
    global FULL
    origin_out,origin_full,origin_forward=common.OUT,FULL,evaluate.make_predictions
    temporary=origin_full/'engineering/pipeline-synthetic'/uuid.uuid4().hex
    events=[]
    tasks=fixture_cfg.get('source_tasks',fixture_cfg.get('tasks'))
    fixture_cfg=dict(fixture_cfg,source_tasks=tasks)
    groups={t['id']:fixture[fixture.source_task_id.eq(t['id'])] for t in tasks}
    seen={'post':0,'label':0}
    class FakeClock:
        def guard(self):common.guard()
    class FakeLog:
        def __call__(self,row):events.append(row)
        def flush(self):pass
    class FakeReader:
        def load_bundle(self,tid):return dict(task_id=tid)
        def validate_models_barrier(self,path):
            r=common.sealed(path);common.require(r['models']==3840 and r['source_tasks']==120,'synthetic complete model gate')
            return r,common.sha(path)
        def validate_predictions_barrier(self,path):
            r=common.sealed(path);common.require(r['rows']==92160 and not r['labels_read'],'synthetic complete predictions gate')
            return r,common.sha(path)
        def load_query_post(self,tid,path):
            self.validate_models_barrier(path);seen['post']+=1
            visits=groups[tid].visit_id.drop_duplicates().tolist()
            return pd.DataFrame(dict(visit_id=visits,**{f'x{i:03d}':[0.]*24 for i in range(167)}))
        def load_query_labels(self,tid,path):
            self.validate_predictions_barrier(path);seen['label']+=1
            return groups[tid][['visit_id','content_id','label_id','protocol','is_U']].drop_duplicates()
    try:
        common.OUT=temporary;FULL=temporary/'full'
        common.write(FULL/'contract.json',dict(synthetic=True))
        common.write(FULL/'contract-seal.json',dict(synthetic=True))
        registry=fixture[['endpoint_id','source_task_id','material','design','rule','seed']].drop_duplicates().to_dict('records')
        common.require(len(registry)==3840,'synthetic registered3840')
        common.seal(FULL/'models-complete.json',[],passed=True,source_tasks=120,models=3840,
                    endpoint_registry=registry,actual_new_fits=0,synthetic=True)
        evaluate.make_predictions=lambda task,bundle,query,entries,loader:groups[task['id']][evaluate.PRED_COLUMNS].copy()
        pipeline=Pipeline(fixture_cfg,FakeReader(),FakeClock(),FakeLog())
        entries=pipeline.models_barrier()
        predictions=pipeline.predict(entries)
        common.require(len(predictions)==92160 and seen['post']==120 and seen['label']==0,
                       'synthetic all predictions before any labels')
        second=pipeline.predict(entries)
        pd.testing.assert_frame_equal(predictions,second,check_exact=True)
        common.require(seen['post']==120,'synthetic global prediction reuse avoids reinference')
        scored=pipeline.score(predictions);again=pipeline.score(predictions)
        pd.testing.assert_frame_equal(scored,again,check_exact=True)
        common.require(len(scored)==92160 and seen['label']==120,'synthetic scoring and sealed reuse')
        tree=ast.parse(common.fs(common.CODE/'run_full.py').read_text(encoding='utf-8-sig'))
        calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
               and isinstance(n.func.value,ast.Name) and n.func.value.id=='pipeline' and n.func.attr=='predict']
        common.require(len(calls)==1 and len(calls[0].args)==1,'full controller passes endpoint registry to predict')
        return dict(passed=True,synthetic=True,physical_rows=92160,models=3840,post_events=120,label_events=120,
            sealed_prediction_reuse=True,sealed_score_reuse=True,controller_predict_argument=True,
            real_model_reads=0,real_query_reads=0,training_calls=0,namespace=common.rel(temporary))
    finally:
        common.OUT, FULL, evaluate.make_predictions=origin_out,origin_full,origin_forward
