"""Synthetic source capabilities, CUDA forward and full 80640-row closeout.

Run in a separate child process, so temporary ROOT/OUT patches cannot race the
production activity heartbeat. No actual experiment input is read or fitted.
"""
from common import *
import readouts
import common,full_capabilities as cap,full_evaluate as evaluate,source_assets
import contextlib,tempfile
from unittest.mock import patch


def _tasks():
    roles=[];tasks=[]
    all_contents=[f'synthetic-business-{label}-content-{v}' for label in range(6) for v in range(5)]
    for j in range(60):
        fold=j//12;target=PROTOCOLS[j%4];group=list(MASKS)[(j//4)%3];pseudo=PROTOCOLS[(j%4+1)%4]
        val=[f'synthetic-business-{label}-content-{fold}' for label in range(6)]
        parent=dict(id=f'main/f{fold}/{target}/{group}/outer',kind='outer',target=target,
            train_contents=sorted(set(all_contents)-set(val)),validation_contents=val)
        roles.append(parent)
        options=[v for v in range(3) if v!=fold]
        for inner in range(2):
            qv=options[inner%len(options)];query=[f'synthetic-business-{label}-content-{qv}' for label in range(6)]
            train=sorted(set(parent['train_contents'])-set(query))
            tasks.append(dict(id=f'source/f{fold}/{target}/{group}/i{inner}/{pseudo}',kind='source',
                parent_role_id=parent['id'],outer=fold,inner_index=inner,role_target=target,query_deployment=pseudo,
                target=pseudo,excluded_deployment=target,sources=[v for v in PROTOCOLS if v not in (target,pseudo)],
                group=group,missing=MASKS[group],train_contents=train,validation_contents=query,
                C_contents=[c for c in train if int(c.split('-')[2]) not in MASKS[group]],
                U_contents=[c for c in train if int(c.split('-')[2]) in MASKS[group]]))
    return roles,tasks


def _query_frames(task):
    records=[]
    for label,content in enumerate(task['validation_contents']):
        for repeat in range(4):
            records.append(dict(visit_id=f"{task['query_deployment']}/{content}/repeat-{repeat}",content_id=content,
                label_id=LABELS[label],protocol=task['query_deployment'],is_U=label in task['missing']))
    labels=pd.DataFrame(records)
    ix=np.arange(24)[:,None];j=np.arange(167)[None,:]
    values=np.sin(ix*.31+j*.013)+.1*np.cos(j*.11)
    post=pd.DataFrame(values,columns=cap.POST_COLUMNS[1:]);post.insert(0,'visit_id',labels.visit_id)
    return post,labels


def _reject(fn,message):
    try:fn()
    except (RuntimeError,ValueError):return True
    raise AssertionError(message)


def run(cuda=True):
    started=time.perf_counter();require(cuda and torch.cuda.is_available(),'STV1 synthetic full inference requires CUDA')
    parent=OUT/'full/engineering/synthetic-work';fs(parent).mkdir(parents=True,exist_ok=True)
    require(fs(parent).resolve().is_relative_to(fs(OUT).resolve()),'Synthetic full evaluation stays within STV1')
    with tempfile.TemporaryDirectory(prefix='eval-',dir=str(fs(parent))) as temporary:
        root=Path(temporary).resolve();out=root/'outputs';doc=root/'docs';full=out/'full';reads=[]
        clock=types.SimpleNamespace(guard=lambda:None,admission=lambda seconds=0.:None,activity=lambda:0.)
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.multiple(common,ROOT=root,OUT=out,DOC=doc,_CHECKED={},READS=reads,_CLOCK=clock))
            stack.enter_context(patch.multiple(cap,ROOT=root,OUT=out,FULL=full,READS=reads,_GATES={}))
            stack.enter_context(patch.multiple(evaluate,ROOT=root,OUT=out,FULL=full,READS=reads))
            roles,tasks=_tasks();query_contents=sorted({c for s in tasks for c in s['validation_contents']})
            require(len(query_contents)==18,'Synthetic query content coverage')
            cfg=dict(full_authorized=True,actual_H_allowed=False,source_query_pre_allowed=False,target_U_training_allowed=False,
                roles=roles,source_tasks=tasks,source_entries={},expected_query_contents=query_contents,fixed={})
            stack.enter_context(patch.object(cap,'_cfg',lambda:cfg))
            stack.enter_context(patch.object(cap,'contract_digest',lambda:'a'*64))
            def denied(*args,**kwargs):raise AssertionError('Synthetic full evaluation attempted an actual tensor/package reader')
            stack.enter_context(patch.object(common,'load_authenticated_tensor',denied))
            stack.enter_context(patch.object(evaluate,'load_authenticated_tensor',denied))
            stack.enter_context(patch.object(common,'contract',denied))
            # Original-scope metadata only is synthesized; every physical query
            # package and sidecar below is synthetic and inside the temporary root.
            for task in tasks:
                post,label=_query_frames(task);entry=dict(packages={})
                directory=out/'packages'/task['id']
                for kind,frame in [('post',post),('label',label)]:
                    name='source-query-'+kind;p=directory/(name+'.parquet');save(frame,p);side=p.with_suffix('.package.json')
                    write(side,dict(role_id=task['id'],kind=name,rows=24,columns=list(frame),sha256=sha(p)))
                    entry['packages'][name]=dict(path=rel(p),sha256=sha(p),metadata_path=rel(side),metadata_sha256=sha(side))
                    cfg['fixed'][rel(side)]=sha(side)
                cfg['source_entries'][task['id']]=entry
            missing_post_rejected=_reject(lambda:cap.query(tasks[0],'post'),'Query read before models was accepted')
            pre_rejected=_reject(lambda:cap.query(tasks[0],'pre'),'Query-pre reader was accepted')
            require(not reads,'Denied capabilities cannot claim successful reads')
            g=torch.Generator(device=device());g.manual_seed(2026102805)
            x=torch.randn((24,167),generator=g,device=device(),dtype=torch.float64)*.25
            y=torch.arange(6,device=device(),dtype=torch.long).repeat_interleave(4);mass=torch.full((24,),1/24,device=device(),dtype=torch.float64)
            basis=dict(version='PSD1-discriminative-RFF-v1',pairs=32,input_dimensions=167,h=1.,h2=1.,seedmaps={})
            for seed in SEEDS:
                basis['seedmaps'][str(seed)]=dict(omega=torch.randn((32,167),generator=g,device=device(),dtype=torch.float64)*.04)
            prepared=dict(mu=torch.zeros(167,device=device(),dtype=torch.float64),scale=torch.ones(167,device=device(),dtype=torch.float64),basis=basis,parent_t=1.)
            states={}
            for rule in ('L','J','F'):
                for seed in (0,) if rule=='L' else SEEDS:
                    d=167 if rule=='L' else 231
                    states[(rule,int(seed))]=dict(weight=torch.randn((6,d),generator=g,device=device(),dtype=torch.float64)*.025,
                        bias=torch.randn((6,),generator=g,device=device(),dtype=torch.float64)*.02)
            stack.enter_context(patch.object(evaluate,'_load_model',lambda e,p:states[(e['rule'],int(e.get('seed') or 0))]))
            stack.enter_context(patch.object(source_assets,'prepare',lambda task:prepared))
            stub=out/'models/synthetic/model.bin';textfile(stub,'synthetic parameter placeholder; never decoded')
            side=stub.with_suffix('.json');write(side,dict(sha256=sha(stub),optimizer=dict(accepted=True)))
            all_entries=[];global_files=[stub,side]
            for task in tasks:
                entries=[]
                for material,rule,seed in cap.variants():
                    e=dict(source_task_id=task['id'],parent_role_id=task['parent_role_id'],material=material,rule=rule,
                        seed=None if rule=='L' else seed,path=rel(stub),sha256=sha(stub),metadata_path=rel(side),metadata_sha256=sha(side))
                    entries.append(e);all_entries.append(e)
                reg=out/'models'/task['id']/'registry.json';write(reg,dict(passed=True,endpoints=entries))
                done=reg.parent/'complete.json';seal(done,[reg],source_task_id=task['id'],endpoints=28)
                global_files.extend([reg,done])
            data={m:dict(x=x,y=y,mass=mass,training_fingerprint='synthetic-'+m) for m in MATERIALS}
            trained=evaluate.prepare_training_moments(tasks[0],prepared,dict(datasets=data))
            require(trained['feature_rows']==72 and trained['score_rows']==168,'Full synthetic training-moment writer')
            # Clone already calculated synthetic moments under the other scopes;
            # this tests closure identities without 120 redundant CUDA exercises.
            first=out/'training-moments'/tasks[0]['id'];tf=pd.read_parquet(fs(first/'training-feature-moments.parquet'))
            ts=pd.read_parquet(fs(first/'training-score-moments.parquet'))
            for task in tasks:
                directory=out/'training-moments'/task['id'];marker=directory/'complete.json'
                if task['id']!=tasks[0]['id']:
                    fa=tf.copy();sa=ts.copy()
                    for frame in [fa,sa]:
                        for k,v in evaluate._identity(task).items():frame[k]=v
                        frame['scope']=['U' if int(v) in task['missing'] else 'C' for v in frame.class_id]
                    sa['endpoint_id']=[str(v).replace(tasks[0]['id'],task['id'],1) for v in sa.endpoint_id]
                    fp=directory/'training-feature-moments.parquet';sp=directory/'training-score-moments.parquet'
                    save(fa,fp);save(sa,sp);seal(marker,[fp,sp],source_task_id=task['id'],feature_rows=72,score_rows=168)
                global_files.append(marker)
            model_marker=full/'models-complete.json'
            seal(model_marker,global_files,contract_sha256='a'*64,models=3360,source_tasks=120,
                source_task_ids=[s['id'] for s in tasks],endpoint_registry=all_entries)
            label_before_predictions_rejected=_reject(lambda:cap.query(tasks[0],'label'),'Labels opened before all predictions')
            one=cap.query(tasks[0],'post')
            require(list(one)==['visit_id',*REPCOLS] and len(one)==24,'Source-post numerical projection only')
            # Forward has an independent NumPy calculation for every class.
            phi=readouts.fourier(x,basis,SEEDS[0]);state=states[('F',int(SEEDS[0]))]
            total,linear,spectral=evaluate.forward(state,x,phi)
            independent=x.detach().cpu().numpy()@state['weight'][:,:167].detach().cpu().numpy().T+state['bias'].detach().cpu().numpy()
            independent+=phi.detach().cpu().numpy()@state['weight'][:,167:].detach().cpu().numpy().T
            error=float(np.max(np.abs(total.detach().cpu().numpy()-independent)))
            require(error<1e-10,'Synthetic independent post-only forward')
            escaped=pd.DataFrame({'visit_id':['synthetic'], 'label_id':[LABELS[0]]})
            _reject(lambda:evaluate.forward(state,escaped),'Non-numeric label-routed input accepted')
            pm=evaluate.predict();require(pm['rows']==80640 and pm['distinct_query_visits']==288,'Synthetic full physical predictions')
            require(not any('source-query-label' in r.get('path','') for r in reads),'Label read occurred before prediction closeout')
            sm=evaluate.score();require(sm['rows']==80640,'Synthetic full score closeout')
            scored=pd.read_parquet(fs(full/'scored/visits.parquet'));validation=evaluate.validate_scored(scored,cfg)
            _reject(lambda:evaluate.validate_scored(scored.iloc[:-1],cfg),'Missing physical prediction accepted')
            corrupted=scored.copy();corrupted.loc[0,'protocol']='wrong'
            _reject(lambda:evaluate.validate_scored(corrupted,cfg),'Role/query deployment confusion accepted')
            # Real branch rows and closeout aggregation run at the full grid.
            allbranches=[]
            for task in tasks:
                branch=pd.read_parquet(fs(full/'predictions'/task['id']/'branches.parquet'))
                allbranches.append(evaluate.branch_rows(branch,scored[scored.source_task_id.eq(task['id'])]))
            branches=pd.concat(allbranches,ignore_index=True)
            frows=[];mrows=[];trows=[];prows=[]
            for task in tasks:
                for seed in SEEDS:
                    for label in range(6):
                        ident=dict(evaluate._identity(task),class_id=label,label_id=LABELS[label],seed=int(seed),scope='U' if label in task['missing'] else 'C')
                        frows.append(dict(ident,synthetic=True))
                        base=tf[tf.seed.eq(seed)&tf.class_id.eq(label)&tf.material.eq('RR')].iloc[0]
                        for material in MATERIALS:
                            for relation in ['training-to-RR','training-to-query']:
                                trows.append(evaluate.feature_relation(base,base,dict(ident,material=material,relation=relation)))
                        trows.append(evaluate.feature_relation(base,base,dict(ident,material='RR',relation='RR-to-query')))
                for material,rule,seed in cap.variants():
                    for label in range(6):
                        identity=dict(evaluate._identity(task),material=material,rule=rule,seed=int(seed),class_id=label,
                            scope='U' if label in task['missing'] else 'C')
                        mrows.append(dict(identity,linear_RMS=.1,Fourier_RMS=.05,total_RMS=.12,linear_margin=.1,
                            Fourier_margin=.02,total_margin=.12,CE=.6,Brier=.3,accuracy=.75))
                        prows.append(dict(identity,linear_mean_shift_norm=0.,Fourier_mean_shift_norm=0.,total_mean_shift_norm=0.,
                            training_CE=.6,query_CE=.6,training_Brier=.3,query_Brier=.3))
            dr=evaluate.seal_diagnostic_tables(pd.DataFrame(frows),pd.DataFrame(mrows),pd.DataFrame(trows),pd.DataFrame(prows),branches)
            require(dr['passed'] and len(dr['files'])==8,'Synthetic actual full diagnostic sealing path')
            before=sha(full/'predictions-complete.json');evaluate.predict();evaluate.score()
            require(sha(full/'predictions-complete.json')==before,'Completed inference and score must be idempotent')
            for marker in [full/'predictions-complete.json',full/'scoring-input-complete.json',full/'query-diagnostics/complete.json']:
                require(sealed(marker)['passed'],'Synthetic full receipt readback')
            return dict(passed=True,synthetic_only=True,CUDA=True,source_scopes=120,physical_models=3360,
                physical_predictions=80640,unique_query_visits=288,query_contents=18,
                missing_model_gate_rejected=missing_post_rejected,pre_reader_rejected=pre_rejected,
                labels_before_predictions_rejected=label_before_predictions_rejected,full_unlabelled_prediction_before_labels=True,
                independent_numpy_forward_max_error=error,full_training_moment_writer=True,
                full_scoring_schema=validation,full_diagnostic_closeout=True,complete_calls_idempotent=True,
                actual_experiment_asset_reads=0,new_fits=0,new_generators=0,actual_H_reads=0,source_query_pre_reads=0,
                target_U_training_numeric_reads=0,seconds=time.perf_counter()-started)


if __name__=='__main__':
    configure();print(json.dumps(run(),ensure_ascii=False,sort_keys=True,indent=2))
