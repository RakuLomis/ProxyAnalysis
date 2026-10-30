"""Synthetic report-only regression: generate -> helper -> immutable seal/readback.

All readers are replaced with in-memory synthetic derivative tables. No actual
experiment input, tensor, CUDA kernel, model fitting, inference or scoring runs.
"""
import contextlib
import json
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import common
import full_report as report


def _fixture():
    pd=common.pd
    rules=[(m,k) for m in common.MATERIALS for k in ('B00','B10','B01','B11')]
    rules += [(m,k) for m in common.TRAIN_MATERIALS for k in ('LOCK','RF167')]
    pooled=pd.DataFrame([dict(arm=m+'::'+k,material=m,method=k,
        **{metric:.75 for metric in report.METRICS}) for m,k in rules])
    deployment=pd.concat([pooled.assign(target=p) for p in common.PROTOCOLS],ignore_index=True)
    seeds=pd.concat([pooled.assign(seed=s) for s in common.SEEDS],ignore_index=True)
    business=pooled.assign(scope='U',label_id=common.LABELS[0],F1=.75,CE=.5,Brier=.2)
    flips=pd.DataFrame([dict(candidate='R-ID::LOCK',reference='R-ID::B11',
        candidate_seed=common.SEEDS[0],reference_seed=common.SEEDS[0],is_U=True,
        visits=4,repaired=1,new_error=1,changed=2,wrong_to_wrong_changed=0)])
    quality=pooled.assign(metric_scope='U',outcome='all',visits=4,CE=.5,Brier=.2)
    tables={'pooled':pooled,'deployment':deployment,'seed-summary':seeds,
        'business':business,'deployment-business':business,'physical-summary':pooled,
        'classes':business,'content-summary':pooled,'error-flip-summary':flips,
        'probability-quality':quality}
    error_cols=['E0_centered_logit_error','E0_probability_error','E0_CE_error',
        'E1_objective_error','scaling_prediction_error','scaling_penalty_error',
        'original_LR_objective_difference','original_joint_objective_difference']
    nested=pd.DataFrame([dict(material='R-ID',passed=True,
        **{key:0. for key in error_cols}) for _ in range(1800)])
    ce=pd.DataFrame([dict(cohort='training',material='R-ID',partition='scope',
        partition_value='U',B00_CE=.5,B10_CE=.6,B01_CE=.7,B11_CE=.8,
        affine_contribution=.1,Fourier_contribution=.2,total_CE_change=.3,identity_error=0.)])
    risk=ce.assign(corner='B00',CE=.5)
    frozen={'nested-objective-audit':nested,'symmetric-CE-paths':ce,
        'risk-components':risk,'class-spectral-shift':pd.DataFrame([dict(synthetic=True)])}
    activity=pd.DataFrame([dict(material=m,method=k,seed=s,scope=t,
        linear_RMS=.2,Fourier_RMS=.1,Fourier_parameter_exact_zero=False,
        Fourier_centered_score_exact_zero=False,linear_centered_score_exact_zero=False,
        total_centered_score_exact_zero=False)
        for m in common.TRAIN_MATERIALS for k in ('LOCK','RF167')
        for s in common.SEEDS for t in ('all','U','C') for _ in range(60)])
    h={'symmetric-CE-paths':ce.assign(cohort='H-post'),'risk-components':risk,
        'centered-symmetric-CE-paths':ce,'error-group-summary':pd.DataFrame([dict(synthetic=True)]),
        'reference-centering-audit':pd.DataFrame([dict(synthetic=True)]),
        'spectral-logit-summary':pd.DataFrame([dict(synthetic=True)]),
        'margin-contributions':pd.DataFrame([dict(synthetic=True)]),
        'branch-activity':pd.DataFrame([dict(synthetic=True)]),
        'new-model-branch-activity':activity}
    source={'source-scores':pd.DataFrame([dict(reference='RR',kappa=1.,U_CE=.5)]),
        'source-audits':pd.DataFrame([dict(kappa_shared=1.,kappa_RR=1.,kappa_S=1.)]),
        'source-NA':pd.DataFrame([dict(state='synthetic_NA')])}
    primary=[dict(name='synthetic-'+str(i),estimate=0.,lower=-.1,upper=.1,
        positive=False,negative=False,terms={}) for i in range(8)]
    js={'primary-mechanism':dict(comparisons=primary),
        'C-cost':dict(comparisons=[dict(arm='R-ID::LOCK',reference='S::LOCK',
            C_F1_change=0.,deployment_changes={'synthetic':0.},practical_screen_passed=True)]),
        'validation':dict(passed=True,synthetic=True),
        'verification':dict(passed=True,synthetic=True,primary_contrasts=[])}
    return tables,js,frozen,h,source


def run():
    started=time.perf_counter()
    common.require('status' not in report.__dict__,'Synthetic test must not supply accidental global status')
    tables,js,frozen,h,source=_fixture()
    reads=[]
    temporary_parent=common.OUT/'full/report-recovery-20261028/synthetic-work'
    common.fs(temporary_parent).mkdir(parents=True,exist_ok=True)
    # TemporaryDirectory removes only this verified, dedicated workspace child.
    common.require(temporary_parent.resolve().is_relative_to(common.OUT.resolve()),'Synthetic temporary scope')
    with tempfile.TemporaryDirectory(prefix='test-',dir=str(temporary_parent)) as tmp:
        root=Path(tmp).resolve();out=root/'outputs';doc=root/'docs';full=out/'full';stats=full/'statistics'
        from report_closeout import derived_relative
        candidate=root/'derivatives'/'synthetic.parquet'
        common.require(derived_relative(candidate,root)=='derivatives/synthetic.parquet'
            and derived_relative(common.fs(candidate),root)=='derivatives/synthetic.parquet',
            'Normal and Windows extended paths must share one derivative identity')
        try:derived_relative(root.parent/'outside.parquet',root)
        except ValueError:outside_rejected=True
        else:raise AssertionError('Outside-root derivative path was accepted')
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.multiple(common,ROOT=root,OUT=out,DOC=doc))
            stack.enter_context(patch.multiple(report,ROOT=root,OUT=out,DOC=doc,FULL=full,STATS=stats))
            # These guards make accidental science calls fail immediately.
            def denied(*a,**kw):raise AssertionError('Synthetic report attempted scientific work')
            stack.enter_context(patch.object(common,'load_tensor',denied))
            stack.enter_context(patch.object(common.torch,'load',denied))
            stack.enter_context(patch.object(common,'configure',denied))
            def aggregate(name,receipt):
                reads.append(('aggregate',name));return tables[name].copy()
            def read_json(name,receipt):
                reads.append(('json',name));return js[name]
            def figures(*args):
                files=[]
                for name in ['learning-rules','primary-family','deployment-results','symmetric-CE-decomposition']:
                    p=doc/'figures'/(name+'.png');common.textfile(p,'synthetic figure placeholder');files.append(p)
                return files
            for name,value in {'_aggregate':aggregate,'_json':read_json,
                '_diagnostics':lambda:(frozen,[]),'_h_diagnostics':lambda:(h,[]),
                '_source':lambda:(source,[]),'_runtime':lambda summary:([],[],{}),
                '_figures':figures}.items():stack.enter_context(patch.object(report,name,value))
            common.seal(stats/'complete.json',[],synthetic_only=True)
            # A non-complete state is rejected before any derived-data reader.
            try:report.generate(dict(synthetic_only=True),status='stopped')
            except RuntimeError as exc:common.require('completed evaluation' in str(exc),'Wrong rejection')
            else:raise AssertionError('Incomplete report status was accepted')
            common.require(not reads,'Rejected report must not read derivative tables')
            receipt=report.generate(dict(synthetic_only=True,activity_seconds=0.,
                report_recovery=dict(synthetic_recovery=True)),status='complete')
            marker=full/'reports/complete.json';output=doc/'complete-report.md'
            common.require(receipt['passed'] and receipt['status']=='complete','Completion status was not forwarded')
            common.require(receipt['new_training'] is False and receipt['new_inference'] is False,'Report science flags')
            common.require(receipt['report_sha256']==common.sha(output),'Report SHA readback')
            csv_files=list((doc/'tables').glob('*.csv'))
            common.require(len(csv_files)==24,'Synthetic report must execute all CSV exports')
            for p in [output,*csv_files]:
                common.require(receipt['files'][common.rel(p)]==common.sha(p),'Written report member SHA')
            text=common.fs(output).read_text(encoding='utf-8')
            common.require('## 1.' in text and '## 16.' in text,'Full report sections not reached')
            common.require('## 报告接口恢复记录' in text,'Append-only recovery provenance missing')
            before=common.sha(marker);before_reads=list(reads)
            second=report.generate(dict(synthetic_only=True),status='complete')
            common.require(second==receipt and common.sha(marker)==before and reads==before_reads,
                'Already-sealed report must be idempotent without new readers')
            # The real immutable-seal readback must detect a corrupt output.
            original=common.fs(output).read_bytes();common.fs(output).write_bytes(original+b'\ncorrupt')
            try:common.sealed(marker)
            except RuntimeError:tamper_rejected=True
            else:raise AssertionError('Seal readback failed to detect modified report')
            common.fs(output).write_bytes(original);common.sealed(marker)
            member_count=len(receipt['files'])
    return dict(passed=True,synthetic_only=True,full_generate_helper_seal_readback=True,
        explicit_status_forwarded=True,global_status_absent=True,incomplete_status_rejected=True,
        extended_path_identity_passed=True,outside_root_rejected=outside_rejected,
        recovery_provenance_rendered=True,
        immutable_readback_tamper_rejected=tamper_rejected,idempotent_second_call=True,
        exported_tables=24,sealed_members=member_count,no_actual_experiment_data_read=True,
        no_training=True,no_inference=True,no_scoring=True,no_statistics=True,
        seconds=time.perf_counter()-started)


if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False,sort_keys=True,indent=2))
