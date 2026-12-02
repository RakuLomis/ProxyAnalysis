"""Synthetic Q4 capabilities, immutable source references and post-only scale.

No production event, packet, model or capture values are read by this suite.
"""
from __future__ import annotations

from dataclasses import replace
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pandas  # noqa: F401 -- native runtime import policy
import numpy as np
import pyarrow as pa

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.pipeline import PipelineState
from . import reader


class FakeClock:
    def __init__(self):self.events=[];self.batches=[]
    def guard(self):pass
    def progress(self,*args,**kwargs):pass
    def event(self,operation,**fields):
        row=dict(operation=operation,**fields);self.events.append(row);return row
    @contextmanager
    def batch_events(self,operation):
        start=len(self.events)
        try:yield
        finally:self.batches.append(dict(operation=operation,rows=self.events[start:].copy()))


def rejected(fn):
    try:fn()
    except (RuntimeError,ValueError,KeyError,TypeError):return True
    raise AssertionError('forbidden Q4 projection was accepted')


def roster():
    rows=[dict(session_id=f'q4-toy-c{i:02d}-r{repeat}',content_id=f'u{i:02d}',url=f'u{i:02d}',
        protocol='vless',repetition=repeat,domain=f'd{i//6}',start_ns=100,end_ns=200)
        for i in range(30) for repeat in (1,2,3,4)]
    train=[r['session_id'] for r in rows if r['repetition']!=1]
    test=[r['session_id'] for r in rows if r['repetition']==1]
    scopes=[dict(id=f'S1-{task}-vless-1',deployment='vless',fold=1,label='domain' if task=='DOM' else 'url',
        task=task,classes=[f'd{i}' for i in range(5)] if task=='DOM' else [f'u{i:02d}' for i in range(30)],
        train=train,test=test,inner_repeats=[2,3,4]) for task in ('DOM','URL')]
    captures={r['session_id']:{side:dict(path=f'synthetic/not-opened-{side}.pcap',sha256='0'*64,bytes=0)
        for side in ('pre','post')} for r in rows}
    return dict(visits=rows,scopes=scopes,captures=captures)


def _certificate(book,row,side,folder,compat):
    package=dict(session_id=row['session_id'],side=side,records=[dict(ordinal=1,timestamp_ns=110,
        conn_key='synthetic',direction=1,is_original_W_member=True,values={'ip.len':80,'ip.proto':6})])
    cert=dict(passed=True,session_id=row['session_id'],side=side,input=book['captures'][row['session_id']][side],
        window=[row['start_ns'],row['end_ns']],compatibility=compat,
        files=dict(selected=c.put(folder/'selected.json',package),summary=c.put(folder/'summary.json',{'passed':True})))
    reference=c.put(folder/'complete.json',cert)
    return dict(certificate=cert,complete_ref=reference,authority={'kind':'synthetic_seal'})


def run_synthetic():
    home=reader.OUT/'synthetic'/('reader-'+uuid4().hex)
    book=roster();clock=FakeClock();compat={'synthetic_schema':True};cases=[]
    rows={r['repetition']:r for r in book['visits'] if r['content_id']=='u00'}
    sources={};event_refs={};payloads={};tables={}
    byid={r['session_id']:r for r in book['visits']}
    original_fs=c.fs

    def filesystem(path):
        rel=Path(path).relative_to(c.ROOT).as_posix()
        if rel in payloads:return SimpleNamespace(read_bytes=lambda:payloads[rel])
        return original_fs(path)

    def parquet_file(value):
        data=value.read();table=tables[data]
        return SimpleNamespace(schema_arrow=table.schema,metadata=SimpleNamespace(num_rows=table.num_rows),
                               read=lambda columns:table.select(columns))

    with patch.object(c,'OUT',home),patch.object(reader,'OUT',home),\
         patch.object(reader,'_compatibility',return_value=compat),\
         patch.object(reader.cache,'_quality',side_effect=lambda cert,summary:None),\
         patch.object(reader.cache,'extract_authorized',side_effect=AssertionError('native raw extraction forbidden')) as extract:
        for repeat in (1,2,3,4):
            row=rows[repeat];sid=row['session_id'];event_refs[sid]={}
            for side in ('pre','post'):
                sources[sid,side]=_certificate(book,row,side,home/'source'/sid/side,compat)
                body=f'synthetic-{sid}-{side}'.encode()
                relative=(reader.EVENT_ROOT/sid/(side+'-W-events.parquet')).as_posix()
                event_refs[sid][side]=dict(path=relative,sha256=sha256(body).hexdigest(),rows=3)
                payloads[relative]=body
                tables[body]=pa.table({'timestamp_ns':pa.array([110,120,130],type=pa.int64()),
                    'raw_packet_ordinal':pa.array([1,2,3],type=pa.int64()),
                    'direction':pa.array([1,-1,1],type=pa.int8()),
                    'payload_bytes':pa.array([10,20,30],type=pa.int64()),'entity_id':['x','x','x']})
            row['post_events']=dict(event_refs[sid]['post'],columns=list(reader.post_data.EVENT_SCHEMA),
                archived_post={'path':'synthetic/never-opened-archived-post.npy','sha256':'f'*64})
        events=dict(passed=True,scopes={s['id']:s for s in book['scopes']},by_id=byid,event_refs=event_refs)
        with patch.object(reader,'raw_sources',return_value=sources),\
             patch.object(reader,'event_inventory',return_value=events),\
             patch.object(c,'fs',side_effect=filesystem),\
             patch.object(reader.pq,'ParquetFile',side_effect=parquet_file) as parquet:
            sup=reader.Q4Reader(book,'S1-DOM-vless-1',2,'Full-SUP',clock)
            pair=reader.Q4Reader(book,'S1-DOM-vless-1',2,'Full-P',clock)
            assert parquet.call_count==0 and not sup.packages and not pair.packages
            cases.append('constructor_is_metadata_only')

            assert pair._stat_source(rows[3],'post')==event_refs[rows[3]['session_id']]['post']
            bad=rows[3]['post_events']['columns'];rows[3]['post_events']['columns']=['bad-schema']
            assert rejected(lambda:pair._stat_source(rows[3],'post'))
            rows[3]['post_events']['columns']=bad
            cases.append('extra_archived_metadata_is_unread_while_event_core_and_columns_remain_strict')

            assert sup.get(rows[3],'post')['side']=='post'
            for obj in (sup,pair):
                assert rejected(lambda:obj.get(rows[2],'post'))
                assert obj.get(rows[2],'post',split='validation')['side']=='post'
                assert rejected(lambda:obj.get(rows[1],'post',split='test'))
                assert rejected(lambda:obj.get(rows[2],'pre',split='validation'))
                assert rejected(lambda:obj.stats_raw(rows[2],'pre',split='validation'))
                assert rejected(lambda:obj.get(rows[1],'pre',split='test'))
                assert rejected(lambda:obj.stats_raw(rows[1],'pre',split='test'))
            cases.append('every_arm_rejects_validation_pre_test_pre_and_unsealed_test_post')
            assert rejected(lambda:sup.get(rows[3],'pre'))
            assert rejected(lambda:sup.stats_raw(rows[3],'pre'))
            assert pair.get(rows[3],'pre')['side']=='pre'
            paired_stat=pair.stats_raw(rows[3],'pre')
            assert paired_stat.shape==(178,)
            pair.set_phase('B')
            assert rejected(lambda:pair.get(rows[3],'pre'))
            assert rejected(lambda:pair.stats_raw(rows[3],'pre'))
            pair.set_phase('diagnostic')
            assert rejected(lambda:pair.get(rows[3],'pre'))
            cases.append('training_pre_requires_explicit_paired_A_even_for_warm_cache_hits')

            warm=sup.get(rows[3],'post');n=len(clock.events)
            assert sup.get(rows[3],'post')==warm and len(clock.events)==n+1
            assert clock.events[-1]['cache_hit']
            sup.capability=replace(sup.capability,train_ids=tuple(
                x for x in sup.capability.train_ids if x!=rows[3]['session_id']))
            assert rejected(lambda:sup.get(rows[3],'post'))
            cases.append('warm_fields_reauthorize_and_emit_current_access')

            pair.set_phase('B')
            stat=pair.stats_raw(rows[3],'post');before=parquet.call_count
            stat[0]=999999
            assert pair.stats_raw(rows[3],'post')[0]!=999999
            assert parquet.call_count==before
            assert pair.stats_raw(rows[2],'post',split='validation').shape==(178,)
            fresh=reader.Q4Reader(book,'S1-DOM-vless-1',2,'Full-P',clock).set_phase('B')
            assert np.array_equal(fresh.stats_raw(rows[3],'post'),pair.stats_raw(rows[3],'post'))
            assert parquet.call_count==before+1  # validation only; persistent train statistics reused
            cases.append('raw_STAT178_copies_cannot_mutate_cache_and_persistent_package_replays')

            tampered=dict(rows[3],end_ns=201)
            assert rejected(lambda:pair.get(tampered,'post'))
            assert rejected(lambda:pair.stats_raw(tampered,'post'))
            assert rejected(lambda:pair.input_references(True))
            cases.append('caller_window_tamper_and_B_pre_identity_denied')

            def batch_reference(obj, requested, side, codec, *, split, pipeline_state=None):
                return [obj.get(row,side,split=split) for row in requested]
            with patch.object(reader.FieldReader,'batch_rows',new=batch_reference):
                packets=pair.batch_rows([rows[3],rows[4]],'post',{},split='train')
            assert len(packets)==2
            last=clock.batches[-1]
            assert last['operation']=='q4_field_batch' and len(last['rows'])==2
            assert [e['session_id'] for e in last['rows']]==[rows[3]['session_id'],rows[4]['session_id']]
            assert all(e['operation']=='q4_field_projection' and e['side']=='post' for e in last['rows'])
            cases.append('batch_audit_preserves_every_authorized_parent_projection')

            model=c.put(home/'sealed-model.json',{'synthetic':True})
            state=PipelineState.create(home/'pipeline',{'scope_ids':['S1-DOM-vless-1','S1-URL-vless-1']},
                                       {'toy':'a'*64},['toy'])
            assert rejected(lambda:pair.authorize_test(state))
            state.register_model('toy','a'*64,model);state.seal_models()
            pair.authorize_test(state)
            assert pair.get(rows[1],'post',split='test')['side']=='post'
            assert pair.stats_raw(rows[1],'post',split='test').shape==(178,)
            assert rejected(lambda:pair.get(rows[1],'pre',split='test'))
            cases.append('real_current_Q4_all_model_barrier_opens_post_only_test')
            assert extract.call_count==0

    transformed=np.zeros((3,178));transformed[:,1]=[0.,.001,.002];transformed[:,2]=[0.,1.,2.]
    scale=reader.fit_stat_scale_numpy(transformed,['c','a','b'])
    assert scale['train_post_ids']==['a','b','c']
    assert scale['scale'][0]==1. and scale['scale'][1]==.001
    assert abs(scale['scale'][2]-np.std([0.,1.,2.]))<1e-15
    assert scale['fit_side']=='post' and not scale['clipping']
    assert rejected(lambda:reader.fit_stat_scale_numpy(transformed,['a','a','b']))
    assert rejected(lambda:reader._canonical({'path':'../escape.json','sha256':'0'*64}))
    cases.append('population_std_floor_constant_policy_and_unique_post_roster')
    return dict(passed=True,tests=len(cases),cases=cases,real_numeric_reads=0,model_loads=0,
                training_runs=0,native_raw_extraction_calls=0,events=len(clock.events),
                root=home.relative_to(c.ROOT).as_posix())


def test_q4_reader_synthetic():
    assert run_synthetic()['passed']


def run_scaler_cuda_synthetic():
    """A constant log coordinate exercises CPU/CUDA exact-zero differences."""
    import torch
    if not torch.cuda.is_available():return dict(passed=False,reason='CUDA unavailable')
    x=np.full((60,178),np.log1p(3.),dtype=np.float64)
    x[:,1]=np.arange(60,dtype=np.float64)*1e-6
    value=reader.fit_stat_scale_cuda(x,[f's{i:02d}' for i in range(60)])
    assert value['scale'][0]==1. and value['scale'][1]==.001
    assert len(value['numpy_reference_constant_branch_differences'])>0
    return dict(passed=True,only_synthetic=True,canonical_constant_scale=value['scale'][0],
        nonconstant_floor=value['scale'][1],CPU_CUDA_constant_branch_differences=
            len(value['numpy_reference_constant_branch_differences']),
        production_scaler='original B1 CUDA64')


if __name__=='__main__':
    import json
    result=run_synthetic();result['CUDA_scaler']=run_scaler_cuda_synthetic()
    print(json.dumps(result,ensure_ascii=False,indent=2))
