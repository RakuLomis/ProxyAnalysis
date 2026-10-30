"""DI1 bounded frozen diagnostics. Explicitly no training or actual-H replay."""
import os
import time
os.environ['DI1_BOOT'] = str(time.perf_counter())
import sys
sys.dont_write_bytecode = True
import traceback
from pathlib import Path
import json
import ast
import common as c
import numpy as np
import pandas as pd
import torch
import analysis
import risk
import engine
import report


def negative_tests():
    r=c.contract()['roles'][0]
    tests=[]
    for name, action in [
        ('actual_H_pre',lambda:c._path(c.OLD/'packages'/r['id']/'H-pre.parquet')),
        ('actual_H_post',lambda:c._path(c.OLD/'packages'/r['id']/'H-post.parquet')),
        ('target_U_training',lambda:c._path(c.OLD/'packages'/r['id']/'target-U-pre.parquet')),
        ('native_PCAP',lambda:c._path(c.ROOT/'Datasets/forbidden.pcap')),
        ('query_on_outer_role',lambda:c.query(r,'pre')),
        ('optimizer_step',lambda:c.deny_fit()),
        ('modified_role_identity',lambda:c._role(dict(r,target='forbidden'))),
    ]:
        try:
            action()
        except RuntimeError as exc:
            tests.append(dict(test=name,denied=True,message=str(exc)))
        else:
            raise RuntimeError('DI1 capability negative test unexpectedly passed: '+name)
    c.write(c.OUT/'D0/permission-checks.json',dict(passed=True,tests=tests,
        actual_forbidden_files_opened=False,OS_sandbox_claim=False))


def engineering_arithmetic():
    # Deterministic synthetic CUDA identities only. No fit, update or real data.
    x=torch.arange(18*167,device=c.device(),dtype=torch.float64).reshape(18,167).sin()/4
    y=torch.arange(18,device=c.device())%6
    w=torch.arange(6*168,device=c.device(),dtype=torch.float64).reshape(6,168).cos()/7
    slot=dict(x=x,y=y,mass=torch.full((18,),1/18,device=c.device(),dtype=torch.float64),t=4.)
    check=risk._audit(w,slot)
    g=analysis._candidate_margins(w[:,:6])
    direct=torch.stack([w[:,:6][:,j]-torch.cat([w[:,:6][:,:j],w[:,:6][:,j+1:]],1).max(1).values
                        for j in range(6)],1)
    c.require(torch.equal(g,direct),'Synthetic true-class margin identity')
    c.write(c.OUT/'engineering/synthetic-CUDA.json',dict(passed=True,
        gpu=torch.cuda.get_device_name(0),torch=torch.__version__,cuda=torch.version.cuda,
        dtype='float64',new_fits=0,parameter_updates=0,
        objective_replay_error=check['objective_replay_error'],
        gradient_replay_error=check['gradient_replay_error'],
        numpy_gradient_replay_error=check['numpy_gradient_replay_error']))


def register_d0():
    c.initialize()
    cfg=c.contract()
    negative_tests()
    all_roles=cfg['source_tasks']+cfg['roles']
    for r in all_roles:
        c.require(len(r['C_folds'])==4,'Original four-fold C scope count changed')
        held=set(r['validation_contents'])
        c.require(not held.intersection(r['train_contents']) and not held.intersection(r['C_contents']),
                  'Original content holdout overlap')
    groups=['G0','G1','G2','G0']
    sources=[];outers=[]
    for proto,group in zip(c.PROTOCOLS,groups):
        a=[r for r in cfg['source_tasks'] if r['outer']==0 and r['inner_index']==0 and
           r['role_target']==proto and r['group']==group]
        b=[r for r in cfg['roles'] if r['outer']==0 and r['target']==proto and r['group']==group]
        c.require(len(a)==len(b)==1,'Fixed pilot identities ambiguous')
        sources+=a;outers+=b
    c.write(c.OUT/'D0/source-index.json',dict(version='CMA1-DI1-frozen-v1',
        approved_plan=c.rel(c.PLAN),plan_sha256=c.sha(c.PLAN),
        original_contract_sha256=c.sha(c.LEGACY/'manifests/contract.json'),
        source_tasks=cfg['source_tasks'],roles=cfg['roles'],
        pilot_source_ids=[r['id'] for r in sources],pilot_outer_ids=[r['id'] for r in outers],
        pilot_policy='f0/i0; SS:G0,VLESS:G1,Trojan:G2,VMess:G0; fixed before replay',
        engineering_gate_only=True,pilot_cap_seconds=600,total_cap_seconds=3600,
        new_fits=0,parameter_updates=0,new_H_predictions=0,
        historical_access_audit_complete=False))
    rows=[]
    for r in cfg['source_tasks']:
        rows.append(dict(role_id=r['id'],role_target=r['role_target'],query_deployment=r['query_deployment'],
            group=r['group'],P_features_cached=True,PA_features_cached=False,
            PA_logits_cached=True,requires_frozen_cloud_replay=True,
            M_query=64,M_training=8,original_key=r['id'],purpose='offline-score',seed=20261019,
            query_pre_permission='source-only offline after original global model seal',
            material_source_root=c.rel(c.material_root(r))))
    c.save(pd.DataFrame(rows),c.OUT/'D0/material-availability.parquet')
    code={c.rel(p):c.sha(p) for p in sorted(c.CODE.glob('*.py'))}
    c.write(c.OUT/'D0/code-seal.json',dict(passed=True,files=code,
        old_training_modules_imported=False,forbidden_training_entrypoints=True))
    return cfg,sources,outers


def scale_role(r):
    started=time.perf_counter()
    full=c.pool(r);folds={k:c.pool(r,k) for k in range(4)}
    values=analysis.scale_records(r,full,folds,c.delta(r))
    path=c.OUT/'D4/tasks'/r['id']/'scales.parquet'
    c.save(values,path)
    c.require(len(values)==48,'D4 fixed 4x12 scale coverage')
    return dict(role_id=r['id'],seconds=time.perf_counter()-started,path=c.rel(path),rows=48)


def new_frame(path):
    path=Path(path).resolve()
    c.require(path.is_relative_to(c.OUT),'Non-DI1 result reader denied')
    c.guard()
    return pd.read_parquet(path)


def collect_risk(tasks):
    keys=['materials','risks','slots','class_mass','gradient_relation','business_risk','row_influence']
    result={}
    for key in keys:
        paths=[c.OUT/'D3/tasks'/r['id']/(key+'.parquet') for r in tasks]
        existing=[p for p in paths if p.exists()]
        if not existing: continue
        c.require(len(existing)==len(tasks),'Incomplete D3 table: '+key)
        df=pd.concat([new_frame(p) for p in paths],ignore_index=True)
        c.save(df,c.OUT/'D3'/(key+'.parquet'))
        result['risk_'+key if key!='risks' else 'risks']=df
    c.require(len(result['risk_materials'])==360 and len(result['risks'])==720,
              'Frozen D3 complete material/head cells')
    return result


def score_sources(tasks):
    bag={k:[] for k in ['metrics','scored_missing','confusion','classes','flips']}
    projection=[];identity=[]
    for i,r in enumerate(tasks):
        c.guard()
        pred=new_frame(c.OUT/'D1/tasks'/r['id']/'predictions.parquet')
        existing=c.existing_frame(r,'scored')
        part=analysis.score_source(r,existing,pred)
        for key in bag: bag[key].append(part[key])
        metadata=analysis._metadata(existing,r);metadata['role_id']=r['id']
        raw=new_frame(c.OUT/'D2/tasks'/r['id']/'projections.parquet')
        projection.append(analysis.score_analyzed(raw,metadata))
        idpath=c.OUT/'D1/tasks'/r['id']/'identity.json'
        if idpath.exists(): identity.append(c.read_json(idpath))
        if (i+1)%10==0: c.progress('D1_D2_scoring',completed=i+1,total=120)
    tables={}
    for key,values in bag.items():
        df=pd.concat(values,ignore_index=True)
        c.save(df,c.OUT/'D1'/(key+'.parquet'))
        tables['cross_'+key]=df
    d2=pd.concat(projection,ignore_index=True)
    c.save(d2,c.OUT/'D2/score-space-decomposition.parquet')
    tables['d2_scored']=d2
    if identity:
        ids=pd.DataFrame(identity);c.save(ids,c.OUT/'D0/teacher-readout-identity.parquet');tables['identity']=ids
    c.require(len(tables['cross_scored_missing'])==184320 and len(d2)==25920,
              'DI1 prediction/projection coverage mismatch')
    return tables


def main():
    cfg,sources,outers=register_d0()
    c.phase('P1')
    engineering_arithmetic()
    source_receipts={};risk_receipts={};scale_receipts={}
    for r in sources:
        source_receipts[r['id']]=engine.run_source(r)
        risk_receipts[r['id']]=engine.run_risk(r)
        scale_receipts[r['id']]=scale_role(r)
    for r in outers:
        risk_receipts[r['id']]=engine.run_risk(r)
        scale_receipts[r['id']]=scale_role(r)
    source_s=[v['seconds'] for v in source_receipts.values()]
    source_r=[risk_receipts[r['id']]['seconds'] for r in sources]
    outer_r=[risk_receipts[r['id']]['seconds'] for r in outers]
    scale_s=[v['seconds'] for v in scale_receipts.values()]
    # Max observed role costs, 50% timing margin, plus 120s scoring/report tail.
    pending=116*max(source_s)+116*max(source_r)+56*max(outer_r)+172*max(scale_s)
    estimate=dict(conservative_total_seconds=c.elapsed()+1.5*pending+120.,
        activity_before_promotion=c.elapsed(),pending_observed_cost_projection=pending,
        source_replay_seconds=source_s,source_risk_seconds=source_r,
        outer_risk_seconds=outer_r,scale_seconds=scale_s,
        forecast_margin=1.5,scoring_and_report_reserve_seconds=120.,
        new_fits=0,new_H_predictions=0,pilot_reused_not_repeated=True)
    c.write(c.OUT/'engineering/budget-forecast.json',estimate)
    c.promote(estimate)
    c.phase('D1')
    for i,r in enumerate(cfg['source_tasks']):
        if r['id'] not in source_receipts: source_receipts[r['id']]=engine.run_source(r)
        c.progress('D1_D2_replayed',completed=i+1,total=120,role_id=r['id'])
    predictions=[c.OUT/'D1/tasks'/r['id']/'predictions.parquet' for r in cfg['source_tasks']]
    c.seal(c.OUT/'D1/predictions-complete.json',predictions,source_tasks=120,
           new_prediction_rows=184320,labels_attached=False,new_models=0,actual_H=False)
    c.phase('D2')
    tables=score_sources(cfg['source_tasks'])
    c.phase('D3')
    all_tasks=cfg['source_tasks']+cfg['roles']
    for i,r in enumerate(all_tasks):
        if r['id'] not in risk_receipts: risk_receipts[r['id']]=engine.run_risk(r)
        c.progress('D3_replayed',completed=i+1,total=180,role_id=r['id'])
    tables.update(collect_risk(all_tasks))
    c.write(c.OUT/'D3/mass-and-objective-checks.json',dict(passed=True,roles=180,
        exact_material_fingerprints=360,original_diagonal_replays=360,fixed_cells=720,
        gradient_gate=1e-5,replay_gate=1e-10,new_fits=0,parameter_updates=0))
    c.phase('D4')
    for i,r in enumerate(all_tasks):
        if r['id'] not in scale_receipts: scale_receipts[r['id']]=scale_role(r)
        if (i+1)%10==0:c.progress('D4_scales',completed=i+1,total=180)
    scales=pd.concat([new_frame(c.OUT/'D4/tasks'/r['id']/'scales.parquet') for r in all_tasks],ignore_index=True)
    c.require(len(scales)==8640,'D4 total scope/coordinate count')
    c.save(scales,c.OUT/'D4/fold-full-scale-transfer.parquet');tables['scales']=scales
    c.write(c.OUT/'D4/scope-comparison.json',dict(
        C_fit=dict(M=8,pool='other three content folds',teacher='frozen S',held_target='same held C real post'),
        C_score=dict(M=64,pool='same held-C-excluding child pool',selection=False),
        training=dict(M=8,pool='full permitted C',delta='original frozen'),
        source_query=dict(M=64,pool='full permitted C',purpose='offline-score',key='original role id'),
        scale_fit=False,new_alignment=False))
    frozen_tables=[p for folder in ['D0','D1','D2','D3','D4']
                   for p in (c.OUT/folder).rglob('*') if p.is_file()]
    c.seal(c.OUT/'D5/diagnostic-inputs-seal.json',frozen_tables,
           complete_frozen_diagnostics=True,new_fits=0,new_H_predictions=0)
    c.phase('D5')
    counts=dict(completed=True,completed_source_tasks=120,completed_risk_roles=180,
        new_prediction_rows=184320,unique_query_visits=tables['cross_scored_missing'].visit_id.nunique(),
        unique_query_contents=tables['cross_scored_missing'].content_id.nunique(),
        activity_seconds=c.elapsed(),pilot_seconds=c._PILOT_FINISHED,
        historical_access_audit_complete=False,actual_H_pre_reads=0,target_U_training_numeric_reads=0,
        new_fits=0,parameter_updates=0,new_H_predictions=0)
    c.require(counts['unique_query_visits']==288 and counts['unique_query_contents']==18,
              'Source diagnostic independent unit counts changed')
    c.require(all(v['exact_material_fingerprint_verified'] for v in c._DERIVED.values()),
              'Unverified derived material at closeout')
    result=report.generate(tables,counts,estimate)
    for name,expected in list(c._FILES.items()):
        c.require(c.sha(c.ROOT/name)==expected,'Consumed frozen source changed during DI1: '+name)
    c.audit_snapshot()
    c.write(c.OUT/'timing-by-role.json',dict(source=list(source_receipts.values()),
        risk=list(risk_receipts.values()),scale=list(scale_receipts.values())))
    for name,h in c.read_json(c.OUT/'D0/code-seal.json')['files'].items():
        c.require(c.sha(c.ROOT/name)==h,'DI1 code changed while diagnostic running')
    files=[p for p in c.OUT.rglob('*') if p.is_file() and p.name not in
           {'seal.json','progress.json','cost-ledger.json','diagnostic-completion.json'}]
    c.seal(c.OUT/'seal.json',files,diagnostic=True,training=False,old_results_unchanged=True)
    c.write(c.OUT/'diagnostic-completion.json',dict(counts,passed=True,
        state='DI1_complete_frozen_diagnostics_only',report=result,
        final_activity_seconds=c.elapsed(),source_files_verified=len(c._FILES),
        historical_audit_gap_preserved=True,actual_H_rescored=False))
    c.progress('DI1_complete',report=result)


if __name__=='__main__':
    try:
        main()
    except BaseException as exc:
        if c.OUT.exists():
            error=dict(passed=False,state='DI1_stopped_no_automatic_restart',phase=c._PHASE,
                error_type=type(exc).__name__,message=str(exc),activity_seconds=c.elapsed(),
                traceback=traceback.format_exc(),new_fits=0,parameter_updates=0,
                original_results_preserved=True,actual_H_pre_reads=0,target_U_training_numeric_reads=0)
            c.write(c.OUT/'stop.json',error)
            c.audit_snapshot();c.ledger('stopped')
            c.DOC.mkdir(parents=True,exist_ok=True)
            (c.DOC/'DI1-stop-report-20261021.md').write_text(
                '# DI1冻结诊断停止记录\n\n'+
                f'阶段：{c._PHASE}；活动{c.elapsed():.3f}秒。\n\n'+
                f'原因：`{type(exc).__name__}: {exc}`\n\n'+
                '保留全部既有结果及本次部分产物；没有训练、更新参数或重读实际H。'+
                '尚未完成的诊断不作结果解释，未自动更改设置或重启。\n',encoding='utf-8')
        raise
