"""Synthetic full STV1 report generation/sealing/exit/readback regression.

All files are newly created below a verified temporary workspace child. No
actual query, scored table, model, kernel, training or bootstrap is consumed.
"""
import contextlib,json,tempfile,time
from pathlib import Path
from unittest.mock import patch
import common
import full_report as report


def _fixtures():
    pd=common.pd
    rows=[dict(arm=m+'::'+rule,material=m,rule=rule,method=rule,
        **{key:(.75 if key.startswith(('F1','accuracy')) else .3) for key in report.METRICS})
        for m in common.MATERIALS for rule in ('L','J','F')]
    pooled=pd.DataFrame(rows)
    deployment=pd.concat([pooled.assign(query_deployment=p,target=p) for p in common.PROTOCOLS],ignore_index=True)
    seeds=pd.DataFrame([dict(row,seed=seed) for row in rows
        for seed in ([0] if row['rule']=='L' else list(common.SEEDS))])
    business=pd.DataFrame([dict(row,label_id=lab,class_id=i,scope='U' if i in [2,4] else 'C',
        F1=.75,CE=.5,Brier=.3,accuracy=.75,correct=3,errors=1) for row in rows for i,lab in enumerate(common.LABELS)])
    flips=pd.DataFrame([dict(candidate='SRC-RP0::F',reference='SRC-RP0::L',candidate_seed=common.SEEDS[0],
        reference_seed=0,is_U=True,visits=8,repaired=1,new_error=1,changed=2,wrong_to_wrong_changed=0)])
    quality=pooled.assign(metric_scope='U',outcome='all',visits=24,CE=.5,Brier=.3,confidence=.7,true_probability=.6,max_CE=1.)
    content=pooled.assign(content_id='synthetic-content-0',prediction_events=8,distinct_visits=4)
    tables={'pooled':pooled,'deployment':deployment,'seed-summary':seeds,'business':business,
        'deployment-business':business,'classes':business,'physical-classes':business,
        'confusion-physical':pd.DataFrame([dict(arm='S::L',truth=0,predicted=0,count=4)]),
        'content-errors':content,'content-summary':content,'probability-quality':quality,
        'error-flips':flips,'error-flip-summary':flips,'deployment-mask':deployment.assign(group='G0'),
        'physical-summary':seeds}
    terms=[{'SRC-RP0::F':1,'SRC-RP0::L':-1},{'SRC-RP0::F':1,'S::F':-1},
        {'SRC-RP0::F':1,'SRC-RG0::F':-1},{'SRC-RP0::F':1,'SRC-RP0::L':-1,'RR::F':-1,'RR::L':1}]
    primary=dict(passed=True,family=4,coverage=.9875,draws=10000,seed=2026102803,
        comparisons=[dict(name='synthetic-primary-'+str(i+1),terms=term,estimate=0.,lower=-.1,upper=.1,
            positive=False,negative=False) for i,term in enumerate(terms)])
    docs={'primary-family':primary,
        'C-cost':dict(passed=True,comparisons=[dict(arm='SRC-RP0::F',reference='S::F',C_F1_change=0.,
            deployment_changes={p:0. for p in common.PROTOCOLS},practical_screen_passed=True)]),
        'validation':dict(passed=True,source_tasks=120,physical_predictions=80640,query_contents=18,distinct_visits=288,synthetic=True),
        'verification':dict(passed=True,synthetic=True,independent_full_draw_replay=True)}
    q=pd.DataFrame([dict(source_task_id='synthetic-task',material='SRC-RP0',seed=common.SEEDS[0],class_id=2,
        comparison='generated-training-to-query',delta_phi_RMS=.1,finite_RFF_mean_distance_squared=.64,
        vector_only_in_parquet=common.np.array([.1,.2]))])
    query_tables={'spectral-transfer-ledger':q,
        'spectral-transfer-summary':q.drop(columns='vector_only_in_parquet'),
        'branch-summary':pd.DataFrame([dict(material='SRC-RP0',rule='F',query_deployment='vless',scope='U',
            linear_RMS=.7,Fourier_RMS=.1,total_RMS=.8,CE=.5,Brier=.3,accuracy=.75)]),
        'projected-transfer-summary':pd.DataFrame([dict(material='SRC-RP0',rule='F',query_deployment='vless',scope='U',
            linear_mean_shift_norm=.1,Fourier_mean_shift_norm=.2,total_mean_shift_norm=.3,training_CE=.2,query_CE=.5)])}
    return tables,docs,query_tables


def run():
    started=time.perf_counter()
    common.require('status' not in report.__dict__,'Report test must not inject an accidental global status')
    tables,docs,query_tables=_fixtures();reads=[]
    parent=common.OUT/'full/engineering/synthetic-report-work'
    common.require(common.fs(parent).resolve().is_relative_to(common.fs(common.OUT).resolve()),'Synthetic report temporary parent')
    common.fs(parent).mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='report-',dir=str(parent)) as temporary:
        root=Path(temporary).resolve();out=root/'outputs';doc=root/'docs';full=out/'full';stats=full/'statistics'
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.multiple(common,ROOT=root,OUT=out,DOC=doc,_CHECKED={}))
            stack.enter_context(patch.multiple(report,ROOT=root,OUT=out,DOC=doc,FULL=full,STATS=stats))
            def denied(*args,**kwargs):raise AssertionError('Report attempted scientific execution')
            stack.enter_context(patch.object(common,'load_authenticated_tensor',denied))
            stack.enter_context(patch.object(common,'configure',denied))
            stack.enter_context(patch.object(common.torch,'load',denied))
            original_reader=common.pd.read_parquet
            def synthetic_reader(path,*args,**kwargs):
                common.require(common.fs(path).resolve().is_relative_to(common.fs(root).resolve()),'Report escaped synthetic workspace')
                reads.append(common.rel(path));return original_reader(path,*args,**kwargs)
            stack.enter_context(patch.object(common.pd,'read_parquet',synthetic_reader))
            files=[]
            for name,frame in tables.items():
                p=stats/(name+'.parquet');common.save(frame,p);files.append(p)
            for name,value in docs.items():
                p=stats/(name+'.json');common.write(p,value);files.append(p)
            common.seal(stats/'complete.json',files,synthetic_only=True)
            qfiles=[]
            for name,frame in query_tables.items():
                qp=full/'query-diagnostics'/(name+'.parquet');common.save(frame,qp);qfiles.append(qp)
            qm=full/'query-diagnostics/complete.json';common.seal(qm,qfiles,synthetic_only=True,source_tasks=120)
            provenance=full/'synthetic-provenance.json';common.write(provenance,dict(passed=True,synthetic_only=True))
            summary=dict(passed=True,synthetic_only=True,activity_seconds=1700.,scientific_models=3360,
                reused_pilot_models=336,new_full_fits=2412,source_tasks=120,prediction_rows=80640,
                source_m8_access_views=92160,inherited_pilot_activity_seconds=1607.4612821000435,
                immutable_inputs=[dict(path=common.rel(provenance),sha256=common.sha(provenance))],
                stages=[dict(stage='synthetic',seconds=1.)],gpu={},old_stops=[dict(stage='synthetic_preserved_stop',error='historical synthetic stop')])
            try:report.generate(summary,status='stopped')
            except RuntimeError as exc:common.require('completed evaluation' in str(exc),'Wrong status rejection')
            else:raise AssertionError('Stopped report accepted')
            common.require(not reads,'Non-complete state must be rejected before derivative readers')
            try:report._runtime(dict(immutable_inputs=[dict(path=common.rel(full/'progress.json'),sha256='0'*64)]))
            except RuntimeError as exc:common.require('mutable runtime pointer' in str(exc),'Wrong live-pointer rejection')
            else:raise AssertionError('Mutable progress pointer accepted')
            try:report._runtime(dict(immutable_inputs=['untyped']))
            except RuntimeError:typed_input_rejected=True
            else:raise AssertionError('Untyped immutable input accepted')
            # The actual generate -> helper -> seal -> readback path is used,
            # including Parquet readers, CSV exports and all Python figures.
            receipt=report.generate(summary,status='complete')
            marker=full/'reports/complete.json';output=doc/'complete-report.md'
            common.require(receipt['passed'] and receipt['status']=='complete' and receipt['logical_rules']==12,
                'Explicit helper completion status and rule count')
            common.require(receipt['source_query_evaluation'] and not receipt['actual_H_evaluation'],
                'Source query must not be described as actual H')
            common.require(receipt['new_training'] is False and receipt['new_inference'] is False
                and receipt['new_scoring'] is False and receipt['new_statistics'] is False,'Report must remain derivative-only')
            csvs=list((doc/'tables').glob('*.csv'));figures=list((doc/'figures').glob('*.png'))
            common.require(len(csvs)==len(report.TABLE_NAMES)+len(query_tables) and len(figures)==4,'All tables/figures must reach immutable seal')
            common.require(receipt['report_sha256']==common.sha(output),'Report SHA readback')
            text=common.fs(output).read_text(encoding='utf-8')
            common.require(all('## '+str(i)+'.' in text for i in range(1,15)),'Complete fourteen-section report')
            common.require('98.75%' in text and '18个' in text and '288次' in text and '80640' in text,
                'Family/source estimand coverage appears in report')
            common.require('vector_only_in_parquet' not in (doc/'tables/full-query-spectral-transfer-ledger.csv').read_text(),
                'Scalar CSV must leave vector authority in Parquet')
            for p in [output,*csvs,*figures]:common.require(receipt['files'][common.rel(p)]==common.sha(p),'Exact report member SHA')
            before=common.sha(marker);before_reads=list(reads)
            second=report.generate(summary,status='complete')
            common.require(second==receipt and common.sha(marker)==before and reads==before_reads,
                'Idempotent report must not reread derivative tables or rewrite accepted receipt')
            original=common.fs(output).read_bytes();common.fs(output).write_bytes(original+b'\nsynthetic tamper')
            try:common.sealed(marker)
            except RuntimeError:tamper_rejected=True
            else:raise AssertionError('Modified report member not rejected')
            common.fs(output).write_bytes(original);common.sealed(marker)
            # A diagnostic escape is rejected before any outside-root reader.
            original_q=common.read(qm);common.write(qm,dict(passed=True,files={common.rel(stats/'pooled.parquet'):common.sha(stats/'pooled.parquet')}))
            try:report._query_diagnostics()
            except RuntimeError as exc:common.require('outside dedicated derivative root' in str(exc),'Wrong diagnostic escape rejection')
            else:raise AssertionError('Outside-root query diagnostic accepted')
            common.write(qm,original_q);common.sealed(marker)
            sealed_members=len(receipt['files'])
    return dict(passed=True,synthetic_only=True,full_generate_helper_seal_readback=True,
        explicit_status_forwarded=True,global_status_absent=True,incomplete_status_rejected=True,
        immutable_runtime_typed=True,untyped_input_rejected=typed_input_rejected,mutable_runtime_rejected=True,
        derivative_namespace_escape_rejected=True,report_member_tamper_rejected=tamper_rejected,
        idempotent_second_call=True,exported_tables=len(report.TABLE_NAMES)+len(query_tables),python_figures=4,sealed_members=sealed_members,
        production_asset_reads=0,new_training=0,new_inference=0,new_scoring=0,new_statistics=0,
        source_query_pre_reads=0,actual_H_reads=0,target_U_training_numeric_reads=0,seconds=time.perf_counter()-started)


if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False,sort_keys=True,indent=2))
