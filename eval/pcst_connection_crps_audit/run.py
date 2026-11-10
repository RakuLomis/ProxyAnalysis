"""RCA1 metadata-first preparation and bounded T-path frozen diagnostics."""
import argparse
from collections import Counter
from pathlib import Path
import json
import re
import time
import traceback

from . import reporting, runtime as rt


c = rt.c
P0 = rt.OUT / 'preparation/p0-01'


def _stop(clock, phase, exc, count):
    clock.closing = True
    path = clock.attempt / 'stop.json'
    c.immutable(path, dict(passed=False, stopped=True, experiment='PCST1-RCA1', phase=phase,
                activity_seconds=clock.activity(), completed_scopes=count, error=str(exc),
                error_type=type(exc).__name__, traceback=traceback.format_exc(), original_results_preserved=True))
    if clock.activity() < rt.HARD:
        clock.snapshot_log(clock.attempt / 'stop-access-log.snapshot.jsonl')
        clock.checkpoint('stopped', phase=phase, completed_scopes=count, stop=c.descriptor(path))
    c.progress('RCA1-stopped', phase=phase, completed_scopes=count, reason=str(exc))


def prepare():
    from . import inventory
    clock = rt.start(P0)
    try:
        clock.guard()
        result = inventory.build(c, rt.ROOT)
        c.require(len(result['scopes'])==288 and len(result['pilot_scope_ids'])==12
                  and len(result['generator_index'])==96, 'fixed old split and C9 parameter coverage')
        plan = c.descriptor(rt.PLAN)
        contract_path = P0/'replay-contract.json'
        c.immutable(contract_path,dict(passed=True, experiment='PCST1-RCA1', metadata_only=True,
            hard_seconds=rt.HARD, expected_seconds=rt.EXPECTED, reserve_seconds=rt.RESERVE,
            replay_atol=1e-10, replay_rtol=1e-10, scope_count=288, fixed_pilot_count=12,
            path='T', M=64, source_query_allowed=False, query_pre_allowed=False,
            actual_H_allowed=False, target_U_training_numeric_allowed=False, new_model_training_allowed=False,
            original_P_and_Perm_state_reused=True, deterministic_legacy_K00_reconstruction=True,
            held_post_after_replay_seal=True, plan=plan, pilot_scope_ids=result['pilot_scope_ids']))
        p = P0 / 'inventory.json'
        c.immutable(p, result)
        logs=P0/'access-log.snapshot.jsonl'
        clock.snapshot_log(logs)
        mark=P0/'complete.json'
        c.seal(mark,[p,contract_path,logs], phase='D0', experiment='PCST1-RCA1',
               metadata_only=True, no_numeric_decodes=True, activity_seconds=clock.activity())
        c.verify_receipt(mark)
        clock.checkpoint('D0-completed', scopes=288, fixed_pilot=12, complete=c.descriptor(mark))
        c.progress('RCA1-D0-completed', scopes=288, fixed_pilot=12, C9=96, complete=c.descriptor(mark),
                   activity_seconds=clock.activity())
    except BaseException as exc:
        _stop(clock,'D0-metadata-authentication',exc,0)
        raise


def _p0(digest):
    path=P0/'complete.json'
    seal=c.auth_json(path,digest,'independent RCA1 D0 metadata barrier')
    c.require(seal['passed'] and seal['metadata_only'] and seal['no_numeric_decodes'], 'positive D0 metadata')
    contract=c.bound(seal,P0/'replay-contract.json','RCA1 numerical contract')
    c.require(contract['passed'] and contract['experiment']=='PCST1-RCA1'
              and contract['hard_seconds']==rt.HARD and contract['expected_seconds']==rt.EXPECTED
              and contract['reserve_seconds']==rt.RESERVE
              and all(contract[key] is False for key in ('source_query_allowed','query_pre_allowed',
                  'actual_H_allowed','target_U_training_numeric_allowed','new_model_training_allowed')),
              'RCA1 frozen diagnostic-only authority')
    c.checked(rt.PLAN,contract['plan']['sha256'],'same executable RCA1 plan')
    state=c.bound(seal,P0/'inventory.json','RCA1 frozen split roster')
    c.require(state['pilot_scope_ids']==contract['pilot_scope_ids'],'same ordered 12-scope pilot roster')
    return state,contract,c.descriptor(path)


def _snapshot(attempt):
    files=[]
    for src in sorted(rt.CODE.glob('*.py')):
        raw=src.read_bytes()
        out=attempt/'source-snapshot'/src.name
        c.atomic(out,raw)
        c.require(c.fs(out).read_bytes()==raw,'exact replay source snapshot')
        files.append(out)
    path=attempt/'source-complete.json'
    c.seal(path,files,experiment='PCST1-RCA1',phase='D1-D3')
    return c.descriptor(path)


def _math(state):
    from eval.paired_conditional_spectral_transport_pcst1 import legacy_support, materials

    # The private historical reader keeps its original fixed36 auth contract.
    # Replay additionally limits the role and exact C9/C3 membership per split.
    previous=rt.OLD/'pilot/p2-03'/'complete.json'
    p2=c.auth_json(previous,'2d79aab252b3baced12794dd8d65e3a27a52e045228d8d9bdcfc3e5d1ff2bda4',
                   'RCA1 original closed upstream legacy math authority')
    p0=rt.OLD/'preparation/p0-01'/'complete.json'
    base=c.auth_json(p0,p2['files'][c.rel(p0)],'same certified fixed36 historical source contract')
    old_contract=c.bound(base,p0.with_name('contract.json'),'closed original fixed36 training reader')
    c.allow(old_contract)
    math=legacy_support.load(state['ptv_inventory'],state['legacy_cert'])
    reader=materials.TrainingMaterials(c,state['ptv_inventory'],state['material_cert'],c.science_authorized,
                                         math.modules['codec'],math.modules['representation'])
    return math,reader


def _score_scope(scope, replay, math, attempt):
    from . import diagnostics
    start=time.perf_counter()
    sid=scope['scope_id']
    c.require(re.fullmatch(r'[0-9a-f]{16,64}',sid), 'safe opaque split directory id')
    home=attempt/'scopes'/sid
    c.ensure_directory(home.parent)
    c.fs(home).mkdir(exist_ok=False)

    def barrier(proof):
        file=home/'forecast-replay-proof.json'
        c.immutable(file,proof)
        seal=home/'forecast-replay-complete.json'
        c.seal(seal,[file],scope_id=sid,phase='RCA1-original-T-replay',truth_read=False,
               proof=c.descriptor(file))
        desc=c.descriptor(seal)
        c.event(operation='RCA1_forecast_replay_sealed',scope_id=sid,role_id=scope['role']['id'],
                scheme=scope['split']['scheme'],slot=scope['split']['slot'],barrier=desc)
        return desc

    restored=replay.run(scope,seal_forecast=barrier)
    expected={a:{} for a in reporting.ARMS}
    for row in restored.old_T:
        expected[row['arm']][row['content']]=row['metrics']
    t=time.perf_counter()
    result=diagnostics.analyze(clouds=restored.clouds,held=restored.truth,train_pre=restored.train_pre,
                  train_post=restored.train_post,coords=restored.coords,raw_scale=restored.raw_scale,
                  codec=math.modules['codec'],old_scores=expected,content_names=restored.content_names,
                  held_pre=restored.groups,guard=c.guard)
    scored=time.perf_counter()-t
    stage=dict(restored.phase_seconds,coordinate_and_decoder_scores=scored)
    t=time.perf_counter()
    side,values=reporting.archive(home,scope,result)
    stage['output']=time.perf_counter()-t
    stage['total']=time.perf_counter()-start
    details=home/'record.json'
    c.immutable(details,dict(passed=True,scope_id=sid,role_id=scope['role']['id'],split=scope['split'],
                replay=restored.barrier,diagnostics=c.descriptor(side),stage_seconds=stage,
                original_scope=scope['complete'],no_PCST_or_classifier_refit=True))
    complete=home/'complete.json'
    c.seal(complete,[details,side,values,home/'forecast-replay-proof.json',c.ROOT/restored.barrier['path']],
           experiment='PCST1-RCA1',scope_id=sid,exact_replay=True,original_scores_replayed=True)
    c.verify_receipt(complete)
    return dict(scope_id=sid,complete=c.descriptor(complete),seconds=stage['total'],
                phase_seconds=stage,score_replay=[dict(v,content=reporting._token(v['content'])) for v in result['replay']])


def _forecast(clock, records, summary_s):
    from statistics import median
    timings=sorted(r['seconds'] for r in records)
    p90=timings[min(len(timings)-1,int(.9*len(timings)))]
    remaining=288-len(records)
    # Summarization includes hashing/scoped verification of every derived-score artifact.
    allowance=max(300., 2*summary_s*288/12)
    return dict(activity_seconds=clock.activity(),p90_scope_seconds=p90,median_scope_seconds=median(timings),
                remaining_scopes=remaining,closeout_and_aggregation_seconds=allowance,
                conservative_seconds=clock.activity()+remaining*p90+allowance)


def _summary(clock, records, source, p0, monitor, torch, state, *, partial, estimate, audit):
    out=clock.attempt/('pilot-results' if partial else 'final-results')
    if partial:
        c.ensure_directory(out)
        started=time.perf_counter()
        summary, paths=reporting.collect(records,out,partial=True)
        summarization_s=time.perf_counter()-started
        forecast=_forecast(clock,records,summarization_s)
    else:
        c.ensure_directory(out)
        summary, paths=reporting.collect(records,out)
        forecast=dict(estimate,activity_seconds=clock.activity(),remaining_scopes=0)
        summarization_s=None
    timing=out/'timing.json'
    c.immutable(timing,dict(forecast,aggregation_seconds=summarization_s,hard_seconds=rt.HARD,
                            expected_seconds=rt.EXPECTED,reserve_seconds=rt.RESERVE))
    name='RCA1-fixed12-pilot-20261106.md' if partial else 'RCA1-complete-diagnosis-20261106.md'
    report=reporting.markdown(rt.DOC/name,summary,forecast,
        '固定 12 切分工程先导通过' if partial else '288 切分完整冻结诊断通过')
    forecast_csv=out/'forecast-replay-check.csv'
    reporting._csv(forecast_csv,[dict(scope_id=row['scope_id'],passed=True,complete_sha=row['complete']['sha256'],
                                  seconds=row['seconds']) for row in records])
    replay_csv=out/'score-replay-check.csv'
    reporting._csv(replay_csv,[dict(scope_id=row['scope_id'],passed=True,detail=json.dumps(
                  reporting._json_native(row['score_replay']),sort_keys=True)) for row in records])
    logs=out/'access-log.snapshot.jsonl'
    events=clock.snapshot_log(logs)
    checked=audit(events,records)
    meta=out/'audit.json'
    gpu=monitor.finish() if not partial else None
    if gpu is not None:
        gpu.update(peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                   peak_reserved_bytes=torch.cuda.max_memory_reserved())
    c.immutable(meta,dict(passed=True,partial=partial, access=checked, gpu=gpu,
                old_ancestry=state['ancestry'],no_new_training=True))
    mark=out/'complete.json'
    c.seal(mark,[*paths,timing,forecast_csv,replay_csv,meta,logs,clock.attempt/'synthetic.json',c.ROOT/report['path'],
                 c.ROOT/source['path'],c.ROOT/p0['path'],*[c.ROOT/r['complete']['path'] for r in records]],
           experiment='PCST1-RCA1',phase='D1' if partial else 'D2',scopes=len(records),
           activity_seconds=clock.activity(),report=report,summary=summary,no_new_training=True)
    c.verify_receipt(mark)
    return c.descriptor(mark),forecast,report


def _audit(events, records):
    c.require(events and [x['sequence'] for x in events]==list(range(1,len(events)+1)),
              'complete ordered numerical audit log')
    forbidden=('actual_H_reads','H_reads','query_pre_reads','query_label_reads','source_query_reads',
               'source_query_numeric_reads','target_U_training_numeric_reads')
    c.require(all(all(row.get(k,0)==0 for k in forbidden) for row in events),'prohibited numerical access closed')
    prior={}
    post=[]
    for row in events:
        op=row['operation']
        if op=='RCA1_forecast_replay_sealed':
            c.require(row['scope_id'] not in prior,'one sealed replay per split')
            prior[row['scope_id']]=row
        if op=='RCA1_held_C_post_after_replay':
            post.append(row)
    keys={r['scope_id'] for r in records}
    c.require(set(prior)==keys and len(post)==len(keys),'one original truth release per sealed replay')
    by_barrier={x['barrier']['path']:x for x in prior.values()}
    matched=set()
    for row in post:
        earlier=by_barrier[row['barrier']['path']]
        c.require(earlier['sequence']<row['sequence'] and earlier['barrier']==row['barrier'],
                  'held C post opened after exact T forecast receipt')
        matched.add(earlier['scope_id'])
    c.require(matched==keys,'all held releases directly match exact replay barriers')
    return dict(events=len(events),operation_counts=dict(Counter(r['operation'] for r in events)),
                ordered_replay_barriers=len(prior),held_C_post_reads=len(post),forbidden_reads=0)


def execute(digest,attempt_name):
    c.require(re.fullmatch(r'a1-\d\d',attempt_name),'canonical RCA1 execution attempt')
    attempt=rt.OUT/'execution'/attempt_name
    clock=rt.start(attempt)
    stage='D1-runtime'
    records=[]
    monitor=None
    try:
        torch,numeric=rt.numeric_runtime()
        from . import replay
        state,contract,p0=_p0(digest)
        source=_snapshot(attempt)
        c.immutable(attempt/'start.json',dict(passed=True,source=source,contract=p0,numerics=numeric))
        import unittest
        from io import StringIO
        from . import tests_diagnostics
        transcript=StringIO()
        suite=unittest.defaultTestLoader.loadTestsFromModule(tests_diagnostics)
        synthetic=unittest.TextTestRunner(stream=transcript).run(suite)
        c.require(synthetic.wasSuccessful() and not synthetic.skipped,
                  'RCA1 independent synthetic acceptance: '+transcript.getvalue())
        c.immutable(attempt/'synthetic.json',dict(passed=True,synthetic_only=True,tests=synthetic.testsRun))
        math,reader=_math(state)
        with c.private_common():
            from eval.pseudo_target_rotation_ptv1.engineering import _GPU
        monitor=_GPU()
        monitor.start()
        handler=replay.Replay(reader,math,state['generator_index'])
        byid={x['scope_id']:x for x in state['scopes']}
        pilot=state['pilot_scope_ids']
        order=pilot+[k for k in byid if k not in set(pilot)]
        c.require(len(byid)==len(order)==288 and len(set(order))==288,'same fixed complete and pilot rosters')
        stage='D1-fixed12'
        estimate=None
        for sid in order:
            clock.guard()
            if len(records)%12==0:
                clock.checkpoint(stage,completed_scopes=len(records),total_scopes=288,
                                 current_scope=sid,forecast=estimate)
                c.progress('RCA1-replay-progress',phase=stage,completed_scopes=len(records),
                           total_scopes=288,activity_seconds=clock.activity())
            row=_score_scope(byid[sid],handler,math,attempt)
            records.append(row)
            reader.clear_cache()
            if len(records)==12:
                receipt,estimate,report=_summary(clock,records,source,p0,monitor,torch,state,
                                                partial=True,estimate=None,audit=_audit)
                c.progress('RCA1-D1-completed',scopes=12,forecast=estimate,report=report,complete=receipt)
                stage='D2-all288'
            elif len(records)>12 and len(records)%12==0 and len(records)<288:
                est=_forecast(clock,records,estimate['closeout_and_aggregation_seconds']*12/(2*288))
                estimate=est
            if len(records)%12==0 and len(records)<288 and estimate['conservative_seconds']>rt.EXPECTED:
                c.immutable(attempt/'forecast-stop.json',dict(passed=False,stopped=True,**estimate))
                raise TimeoutError('RCA1 conservative forecast exceeds the 48 minute gate')
        stage='D2-closeout'
        clock.checkpoint(stage,completed_scopes=288,total_scopes=288,forecast=estimate)
        complete,forecast,report=_summary(clock,records,source,p0,monitor,torch,state,
                                          partial=False,estimate=estimate,audit=_audit)
        monitor=None
        clock.checkpoint('D2-completed',completed_scopes=288,total_scopes=288,complete=complete,report=report)
        c.progress('RCA1-D2-completed',scopes=288,complete=complete,report=report,
                   activity_seconds=clock.activity())
    except BaseException as exc:
        clock.closing=True
        if monitor is not None:
            try:
                monitor.finish()
            except Exception as failure:
                c.event(operation='RCA1_monitor_cleanup',error=str(failure))
        _stop(clock,stage,exc,len(records))
        raise


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('stage',choices=('prepare','execute'))
    parser.add_argument('--p0-sha')
    parser.add_argument('--attempt',default='a1-01')
    args=parser.parse_args()
    if args.stage=='prepare':
        prepare()
    else:
        c.require(re.fullmatch(r'[0-9a-f]{64}',args.p0_sha or ''),'explicit D0 digest')
        execute(args.p0_sha,args.attempt)


if __name__=='__main__':
    main()
