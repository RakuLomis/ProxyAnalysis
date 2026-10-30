"""Report-only recovery of the stopped RBD1 full run; no scientific execution."""
import time
STARTED=time.perf_counter()
from common import *
import common,full_runtime,full_report

REC=OUT/'full/report-recovery-20261028/attempt-02'
OLD_MANIFEST=OUT/'full/source-manifests/full-code-1793105283069155500.json'
OLD_SUMMARY=OUT/'full/execution-summaries/summary-1793107722020868500.json'
AUDIT=OUT/'full/report-recovery-20261028/independent-existing-seals-audit.json'
AUDIT_SHA='f76eea5d0988ad2a5e9741ad687ae264a6a1ea1c378e7de347e212a6723dab78'
ORIGINAL_FULL_ACTIVITY=2665.725336899981
BASE_ACTIVITY=None
GLOBAL_SEALS=['models-complete.json','predictions-complete.json','scoring-input-complete.json',
              'H-diagnostics-complete.json','statistics/complete.json']


def derived_relative(path,root=None):
    # Normalize both sides through the same Windows extended-path spelling.
    return fs(path).resolve().relative_to(fs(ROOT if root is None else root).resolve()).as_posix()


def source_manifest():
    original=read(OLD_MANIFEST)
    for path,digest_value in original['snapshot_files'].items():
        checked(ROOT/path,digest_value,'original immutable execution source')
    unchanged={}
    for path,digest_value in original['source_files'].items():
        if Path(path).name=='full_report.py':continue
        checked(ROOT/path,digest_value,'unchanged scientific/control source');unchanged[path]=digest_value
    names=['common.py','runtime.py','full_runtime.py','full_report.py',
           'tests_report_closeout.py','report_closeout.py']
    dest=REC/'source-snapshot';require(not fs(dest).exists(),'Report recovery source already frozen')
    fs(dest).mkdir(parents=True);copies={};sources={}
    for name in names:
        source=CODE/name;ast.parse(fs(source).read_text(encoding='utf-8-sig'))
        target=dest/name;shutil.copyfile(fs(source),fs(target))
        require(sha(target)==sha(source),'Report recovery source freeze identity')
        sources[rel(source)]=sha(source);copies[rel(target)]=sha(target)
    p=REC/'source-manifest.json'
    write(p,dict(passed=True,source_files=sources,snapshot_files=copies,
        original_manifest=rel(OLD_MANIFEST),original_manifest_sha256=sha(OLD_MANIFEST),
        original_report_sha256=original['source_files'][rel(CODE/'full_report.py')],
        repaired_report_sha256=sha(CODE/'full_report.py'),unchanged_original_sources=unchanged,
        scope='report interface, synthetic closeout and report-only orchestration',
        no_training=True,no_inference=True,no_scoring=True,no_statistics=True))
    return p


def archive_originals():
    paths=[OUT/'cost-ledger.json',OUT/'progress.json',OUT/'full/active-session.json',
           *sorted((OUT/'stops').glob('*.json'))]
    paths += [DOC/'complete-report.md',*sorted((DOC/'figures').glob('*')),
              *sorted((DOC/'tables').glob('*.csv'))]
    files=[]
    for p in paths:
        if not fs(p).is_file():continue
        target=REC/'preserved-originals'/rel(p)
        require(not fs(target).exists(),'Preserved original cannot be overwritten')
        fs(target.parent).mkdir(parents=True,exist_ok=True);shutil.copyfile(fs(p),fs(target))
        require(sha(target)==sha(p),'Original archive copy must be exact')
        files.append(dict(original=rel(p),archive=rel(target),sha256=sha(p)))
    p=REC/'preserved-originals.json';write(p,dict(passed=True,files=files,old_stops_preserved=True))
    return p


def execute(clock,manifest,originals,audit,precheck_seconds):
    before={name:sha(OUT/'full'/name) for name in GLOBAL_SEALS}
    original_stops={v['original']:v['sha256'] for v in read(originals)['files'] if '/stops/' in v['original']}
    metadata=read(manifest);contract_path=REC/'recovery-contract.json'
    write(contract_path,dict(passed=True,authorization='User authorized report sealing repair and synthetic closeout only',
        inherited_activity_seconds=BASE_ACTIVITY,independent_audit_seconds=audit['elapsed_seconds'],
        synthetic_precheck_seconds=precheck_seconds,hard_seconds=7200.,conservative_gate_seconds=5760.,
        synthetic_precheck_accounting='6.4402844 + 6.1081845 seconds tool wall times; plus 5.9 seconds observed outer failed-launch time, conservatively charged rather than treated as exact Python CPU time',
        old_scientific_seals=before,source_manifest=rel(manifest),source_manifest_sha256=sha(manifest),
        original_stops=original_stops,models_losses_permissions_numerical_gates_unchanged=True,
        new_training=0,new_inference=0,new_scoring=0,new_statistics=0,
        report_only=True,old_draft_archive=rel(originals)))
    with clock.phase('Report_R1_synthetic_closeout'):
        import tests_report_closeout
        result=tests_report_closeout.run();require(result['passed'],'Synthetic full report closeout')
        test_path=REC/'synthetic-closeout-tests.json';write(test_path,result)
    with clock.phase('Report_R2_reuse_authentication'):
        require(audit['passed'] and audit['reusable'] and audit['seal_count']==65,
            'Independent existing result authentication')
        for item in audit['seal_receipts']:
            checked(ROOT/item['path'],item['sha256'],'independent receipt remains unchanged')
        # Only derivative tables used by the old report may be decoded.
        allowed=set()
        stats=read(OUT/'full/statistics/complete.json')
        allowed.update(p for p in stats['files'] if p.endswith('.parquet'))
        h=read(OUT/'full/H-diagnostics-complete.json')
        allowed.update(p for p in h['files'] if p.endswith('.parquet'))
        cfg=read(OUT/'contract.json')
        for role in cfg['roles']:
            for name in ['nested-objective-audit','risk-components','symmetric-CE-paths','class-spectral-shift']:
                allowed.add(rel(OUT/'diagnostics'/role['id']/(name+'.parquet')))
        allowed.update(rel(OUT/'diagnostics'/(n+'.parquet')) for n in ['source-scores','source-audits','source-NA'])
        summary=read(OLD_SUMMARY);summary['immutable_inputs'].append(dict(path=rel(OLD_SUMMARY),sha256=sha(OLD_SUMMARY)))
        allowed.add(summary['gpu']['path']);allowed.update(x['path'] for x in summary['immutable_inputs'] if x['path'].endswith('.parquet'))
        reuse=REC/'reuse-authorization.json'
        write(reuse,dict(passed=True,global_seals=before,roles=60,science_models=1440,
            independent_audit=rel(AUDIT),independent_audit_sha256=sha(AUDIT),
            only_allowed_parquet_derivatives=sorted(allowed),actual_H_pre_reads=0,target_U_training_numeric_reads=0,
            no_model_or_kernel_tensor_decoding=True,new_training=0,new_inference=0,new_scoring=0,new_statistics=0))
    with clock.phase('Report_R3_generate_and_seal'):
        summary['activity_seconds']=clock.activity()
        summary['report_only_recovery']=True
        summary['report_recovery']=dict(original_stop='Full_P7_report / NameError: status',
            preserved_originals=rel(originals),independent_audit=rel(AUDIT),
            old_report_sha256=metadata['original_report_sha256'],new_report_sha256=metadata['repaired_report_sha256'],
            source_manifest=rel(manifest),source_manifest_sha256=sha(manifest),
            synthetic_closeout=rel(test_path),synthetic_closeout_sha256=sha(test_path),
        original_closed_activity_seconds=ORIGINAL_FULL_ACTIVITY,report_activity_before_render_seconds=clock.activity()-ORIGINAL_FULL_ACTIVITY,
            synthetic_precheck_activity_policy='Conservative external wall-time charge, including failed temporary-path precheck; no experiment data read',
            no_training=True,no_inference=True,no_scoring=True,no_statistics=True)
        for p in [manifest,originals,AUDIT,contract_path,test_path,reuse]:
            summary['immutable_inputs'].append(dict(path=rel(p),sha256=sha(p)))
        report_summary=REC/'report-execution-summary.json';write(report_summary,summary)
        summary['immutable_inputs'].append(dict(path=rel(report_summary),sha256=sha(report_summary)))
        original_reader=pd.read_parquet;parquet_reads=[]
        def derived_only(path,*args,**kwargs):
            key=derived_relative(path);require(key in allowed,'Report attempted non-derivative numeric read: '+key)
            parquet_reads.append(key);return original_reader(path,*args,**kwargs)
        def denied(*args,**kwargs):raise RuntimeError('Report-only recovery denied scientific operation')
        from unittest.mock import patch
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(pd,'read_parquet',derived_only))
            stack.enter_context(patch.object(torch,'load',denied))
            stack.enter_context(patch.object(common,'load_tensor',denied))
            stack.enter_context(patch.object(np,'load',denied))
            receipt=full_report.generate(summary,status='complete')
        require(receipt['passed'] and receipt['status']=='complete','Report seal must be complete')
        require(not torch.cuda.is_initialized(),'Reporting must not initialize CUDA')
        require(not any(m in sys.modules for m in ['full_evaluate','full_statistics','solver','full_workflow']),
            'Report closeout cannot import scientific execution modules')
        access=REC/'report-access.json';write(access,dict(passed=True,scope='sealed report derivatives only',
            parquet_reads=parquet_reads,unique_parquet_reads=len(set(parquet_reads)),
            model_or_kernel_tensor_decodes=0,actual_H_pre_reads=0,target_U_training_numeric_reads=0,
            new_training=0,new_inference=0,new_scoring=0,new_statistics=0,CUDA_initialized=False))
    with clock.phase('Report_R4_independent_readback'):
        marker=OUT/'full/reports/complete.json';receipt=sealed(marker)
        before_marker=sha(marker)
        require(full_report.generate({},status='complete')==receipt and sha(marker)==before_marker,
            'Report closeout must be idempotent')
        for name,d in before.items():checked(OUT/'full'/name,d,'unchanged scientific result')
        for p,d in original_stops.items():checked(ROOT/p,d,'preserved original stop')
        for p,d in metadata['unchanged_original_sources'].items():checked(ROOT/p,d,'unchanged scientific source at closeout')
        readback=REC/'report-readback.json';write(readback,dict(passed=True,report_receipt=rel(marker),
            report_receipt_sha256=sha(marker),report_sha256=receipt['report_sha256'],
            report_members=len(receipt['files']),idempotent=True,original_stops_unchanged=True,
            scientific_seals_unchanged=before,new_training=0,new_inference=0,new_scoring=0,new_statistics=0))
    return dict(receipt=receipt,contract=contract_path,tests=test_path,access=access,readback=readback)


def main():
    global BASE_ACTIVITY
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--synthetic-precheck-seconds',type=float,required=True)
    args=parser.parse_args();require(args.synthetic_precheck_seconds>=0,'Nonnegative documented engineering cost')
    BASE_ACTIVITY=float(read(OUT/'cost-ledger.json')['activity_seconds'])
    require(not fs(OUT/'full/completion.json').exists(),'RBD1 already complete; no recovery needed')
    require(not fs(OUT/'full/reports/complete.json').exists(),'Unexpected existing report seal')
    require(read(OUT/'full/active-session.json')['status']=='stopped','Original full must be stopped')
    checked(AUDIT,AUDIT_SHA,'independent pre-recovery audit');audit=read(AUDIT)
    originals=archive_originals();ledger=read(OUT/'cost-ledger.json')
    require(abs(ledger['activity_seconds']-BASE_ACTIVITY)<1e-8,'Recovery inherits original closed ledger')
    audit_charged=any(row['stage']=='RBD1_report_recovery_independent_opaque_seal_audit' for row in ledger['stages'])
    for name,seconds in [('independent_opaque_seal_audit',0. if audit_charged else audit['elapsed_seconds']),
                         ('documented_external_synthetic_prechecks',args.synthetic_precheck_seconds)]:
        if seconds==0.:continue
        ledger['stages'].append(dict(stage='RBD1_report_recovery_'+name,seconds=seconds,status='complete',unix=time.time()))
        ledger['activity_seconds']+=seconds
    write(OUT/'cost-ledger.json',ledger)
    manifest=source_manifest();clock=full_runtime.FullClock(STARTED,manifest);full_runtime.install(clock)
    status='stopped';result=None
    try:
        result=execute(clock,manifest,originals,audit,args.synthetic_precheck_seconds);status='complete'
    except BaseException as exc:
        stop=OUT/'stops'/('report-recovery-'+str(time.time_ns())+'.json')
        write(stop,dict(error=str(exc),type=type(exc).__name__,activity_seconds=clock.activity(),
            old_stops_preserved=True,no_training=True,no_inference=True,no_scoring=True,no_statistics=True))
        write(OUT/'progress.json',dict(stage='report_recovery_stopped',error=str(exc),stop=rel(stop)))
        raise
    finally:
        budget=clock.finish(status)
        if status=='complete':
            marker=OUT/'full/reports/complete.json';sp=OUT/'full/statistics/complete.json'
            record=dict(passed=True,status='complete',roles=60,new_models=1440,reused_pilot_models=144,new_full_fits=1296,
                old_endpoints=2400,nested_checks=1800,prediction_rows=178560,new_prediction_rows=120960,
                new_recovery_training=0,new_recovery_inference=0,new_recovery_scoring=0,new_recovery_statistics=0,
                activity_seconds=read(budget)['activity_seconds'],original_stopped_activity_seconds=ORIGINAL_FULL_ACTIVITY,
                inherited_recovery_activity_seconds=BASE_ACTIVITY,
                added_report_recovery_activity_seconds=read(budget)['activity_seconds']-ORIGINAL_FULL_ACTIVITY,
                hard_seconds=7200.,conservative_gate_seconds=5760.,
                budget_snapshot=rel(budget),budget_snapshot_sha256=sha(budget),
                report=result['receipt']['report'],report_receipt=rel(marker),report_receipt_sha256=sha(marker),
                statistics_complete=rel(sp),statistics_complete_sha256=sha(sp),
                source_manifest=rel(manifest),source_sha256=sha(manifest),
                full_contract_sha256=sha(OUT/'full/contract.json'),recovery_contract=rel(result['contract']),
                recovery_tests=rel(result['tests']),recovery_access=rel(result['access']),
                recovery_readback=rel(result['readback']),old_results_preserved=True,old_stops_preserved=True,
                actual_H_pre_reads=0,target_U_training_numeric_reads=0)
            write(OUT/'full/completion.json',record)
            write(OUT/'progress.json',dict(stage='full_complete',full_experiment_started=True,**record))
            print(json.dumps(record,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
