"""Authenticated metadata ancestry and explicit training-only capabilities."""
from __future__ import annotations
import copy
from pathlib import Path
import common as c

FINAL_SHA='1436edfc61f010644c6dcc5ed11cbc924c7c9e057833fe684bf5a20404d78767'
IDENTITY=['visit_token','protocol','content_id','label_id']

def build():
    final=c.auth_json(c.OLD/'full/complete.json',FINAL_SHA,'pinned accepted OSC1 final authority')
    c.require(final['passed'] and final['status']=='complete','OSC1 not complete')
    def member(path,receipt,purpose):
        k=c.rel(path);c.require(k in receipt['files'],'not a direct authority member '+k)
        return c.auth_json(path,receipt['files'][k],purpose)
    fullseal=member(c.OLD/'full/contract-seal.json',final,'OSC1 full contract seal')
    full=member(c.OLD/'full/contract.json',fullseal,'OSC1 full scientific contract')
    baseseal=member(c.OLD/'contract-seal.json',fullseal,'OSC1 pilot contract seal')
    base=member(c.OLD/'contract.json',baseseal,'OSC1 original resource contract')
    models=member(c.OLD/'full/models-complete.json',final,'OSC1 global model authority')
    stv=c.auth_json(c.ROOT/base['inherited_full_contract']['path'],base['inherited_full_contract']['sha256'],'STV full ancestor')
    pp='outputs/position-shape-discriminative-readout-20261027/run-01/manifests/full-recovery-contract.json'
    cp='outputs/context-conditional-channel-20261019/run-01/manifests/contract.json'
    psd=c.auth_json(c.ROOT/pp,stv['fixed'][pp],'certified PSD source package index')
    cc=c.auth_json(c.ROOT/cp,stv['fixed'][cp],'CC1 native source authority')
    native=base['c_loco_native_authority'];c.require(native['sha256']==cc['fixed'][native['path']],'native authority conflict')
    tasks=base['source_tasks'];c.require(len(tasks)==120 and len({t['id'] for t in tasks})==120,'120 exact tasks')
    pilot=[t['id'] for t in tasks if t['outer']==0 and t['inner_index']==0]
    c.require(len(pilot)==12 and len({(t['role_target'],t['group']) for t in tasks if t['id'] in pilot})==12,'fixed f0/i0 twelve')
    old_by={(e['source_task_id'],e['material']):e for e in models['endpoint_registry'] if e['rule']=='L' and e['design']=='O'}
    entries={}
    for t in tasks:
        c.require(t['kind']=='source' and len(t['sources'])==2 and t['target']==t['query_deployment']
            and t['excluded_deployment'] not in [*t['sources'],t['target']]
            and not set(t['train_contents'])&set(t['validation_contents']),'source split identity')
        tid=t['id'];b=base['entries'][tid]
        package=copy.deepcopy(psd['packages'][tid]['source-post'])
        for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:
            c.require(psd['fixed'][package[pk]]==package[hk],'source-post descriptor direct authority')
        refs={}
        for old,new in [('RR','RR'),('S','S'),('SRC-RP0','P-O'),('SRC-RG0','G-O')]:
            e=old_by[tid,old];c.require(e['accepted'] and e['optimizer']['accepted'],'unaccepted reference')
            for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:
                c.require(models['files'][e[pk]]==e[hk],'model direct member')
            refs[new]=copy.deepcopy(e)
        entries[tid]=dict(bundle=b['bundle'],bundle_complete=b['bundle_complete'],
            bundle_metadata=b['bundle_metadata'],source_post_metadata=package,references=refs)
    return dict(experiment='SPB1',version='SPB1-P0-P1-v1',source_tasks=tasks,pilot_source_ids=pilot,
        labels=base['labels'],entries=entries,native=dict(path=native['path'],sha256=native['sha256']),
        source_anchors=base['source_anchors'],query_entries=copy.deepcopy(base['query_entries']),
        beta=.5,arms=list(c.ARMS),new_arms=list(c.NEW),expected_models=960,expected_new_fits=480,
        expected_predictions=23040,authorized_stages=['P0','P1'],full_authorized=False,
        pilot_limit_seconds=1800,safety_reserve_seconds=120,new_source_visit_metadata_allowed=True,
        new_source_post_numerical_allowed=False,new_source_post_flow_allowed=False,
        source_query_post_allowed=False,source_query_pre_allowed=False,actual_H_allowed=False,
        target_U_training_numeric_allowed=False,primary_comparisons=['P-O','RR','MIX-P','BG','BP-REP','S'],
        bootstrap_draws=10000,bootstrap_seed=2026102902,primary_coverage=1-.05/6,
        plan=c.rel(c.PLAN),plan_sha256=c.sha(c.PLAN),old_final=dict(path=c.rel(c.OLD/'full/complete.json'),sha256=FINAL_SHA),
        ancestry=dict(stv=base['inherited_full_contract'],psd=dict(path=pp,sha256=stv['fixed'][pp]),cc1=dict(path=cp,sha256=stv['fixed'][cp])),
        old_stops_and_audit_gaps_preserved=True,new_generator_fits=0)

class TrainingReader:
    def __init__(self,cfg):self.cfg=cfg;self.tasks={t['id']:t for t in cfg['source_tasks']}
    def bundle(self,task):
        import torch
        c.guard();c.require(task==self.tasks.get(task['id']),'changed task')
        e=self.cfg['entries'][task['id']];d=e['bundle_complete']
        r=c.auth_json(c.ROOT/d['path'],d['sha256'],'accepted training material receipt')
        for k in ['bundle','bundle_metadata']:
            a=e[k];c.require(r['files'][a['path']]==a['sha256'],'material direct certified member')
            c.checked(c.ROOT/a['path'],a['sha256'],'original training material '+k)
        v=torch.load(c.fs(c.ROOT/e['bundle']['path']),weights_only=True,map_location='cuda')
        c.require(v['task_id']==task['id'] and set(v['datasets'])=={'SRC-RP0','SRC-RG0','RR','S'},'training bundle identity')
        c.event(operation='training_bundle_read',numerical=True,path=e['bundle']['path'],source_task_id=task['id'],scope='original-source-train-and-C-only')
        return v
    def post_identity(self,task):
        import pyarrow.parquet as pq
        e=self.cfg['entries'][task['id']]['source_post_metadata']
        m=c.auth_json(c.ROOT/e['metadata_path'],e['metadata_sha256'],'source-post original package metadata')
        c.require(m['role_id']==task['id'] and m['kind']=='source-post' and m['sha256']==e['sha256'],'source post metadata identity')
        c.checked(c.ROOT/e['path'],e['sha256'],'source-post bytes authentication only')
        f=pq.read_table(c.fs(c.ROOT/e['path']),columns=IDENTITY).to_pandas()
        c.require(len(f)==144 and f.visit_token.is_unique and list(f[IDENTITY].isna().any())==[False]*4,'source post identity rows')
        c.require(set(f.protocol)==set(task['sources']) and set(f.content_id)==set(task['train_contents']),'source post identity scope')
        c.require(f[['protocol','visit_token']].values.tolist()==f.sort_values(['protocol','visit_token'])[['protocol','visit_token']].values.tolist(),'original source post order')
        c.event(operation='source_post_metadata_projection',numerical=False,columns=IDENTITY,rows=len(f),path=e['path'],source_task_id=task['id'])
        return f
    def native_metadata(self,*,task,descriptor,columns,filter_protocols,filter_contents):
        import pyarrow.dataset as ds
        c.require(task==self.tasks.get(task['id']) and descriptor==self.cfg['native'],'native capability identity')
        c.require(set(filter_protocols)==set(task['sources']) and set(filter_contents)==set(task['U_contents']),'native metadata scope')
        allowed={'session_id','protocol','content_id','label_id','repetition','fold'}
        c.require(set(columns)<=allowed and len(columns)==len(set(columns)),'metadata-only native projection')
        p=c.checked(c.ROOT/descriptor['path'],descriptor['sha256'],'CC1 fixed native; metadata projection only')
        filt=ds.field('protocol').isin(filter_protocols)&ds.field('content_id').isin(filter_contents)
        f=ds.dataset(str(p)).to_table(columns=columns,filter=filt).to_pandas()
        c.event(operation='source_native_metadata_projection',numerical=False,columns=columns,rows=len(f),
                source_task_id=task['id'],filter_protocols=filter_protocols,filter_contents=filter_contents,filtered_before_columns=True)
        return f
    def reference(self,task,name):
        import torch
        e=self.cfg['entries'][task['id']]['references'][name]
        m=c.auth_json(c.ROOT/e['metadata_path'],e['metadata_sha256'],'old accepted LR metadata')
        c.require(m.get('optimizer',{}).get('accepted') is True,'old LR sidecar unaccepted')
        p=c.checked(c.ROOT/e['path'],e['sha256'],'old accepted training model')
        v=torch.load(p,weights_only=True,map_location='cuda')
        c.event(operation='old_reference_model_read',numerical=True,source_task_id=task['id'],arm=name,path=e['path'])
        return v,e
