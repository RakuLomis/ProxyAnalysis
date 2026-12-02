"""CPU-only synthetic source/phase/cache-bridge acceptance for Q4-F1."""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch
from uuid import uuid4

import pandas  # noqa: F401
import pyarrow  # noqa: F401
import numpy as np

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_bn1.test_reader import book
from . import reader


class FakeClock:
    def __init__(self):self.events=[];self.batches=[]
    def guard(self):pass
    def progress(self,*args,**kwargs):pass
    def event(self,operation,**fields):
        event=dict(operation=operation,**fields);self.events.append(event);return event
    @contextmanager
    def batch_events(self,operation):
        start=len(self.events)
        try:yield
        finally:self.batches.append(dict(operation=operation,operations=self.events[start:].copy()))


def rejected(fn):
    try:fn()
    except (RuntimeError,ValueError,KeyError,TypeError):return True
    raise AssertionError('forbidden Q4-F1 projection was accepted')


def _sources(roster,row,side,home,compat):
    sid=row['session_id'];folder=home/'source'/sid/side
    selected=dict(session_id=sid,side=side,records=[dict(ordinal=1,timestamp_ns=110,
        conn_key='synthetic',direction=1,is_original_W_member=True,values={'ip.len':80,'ip.proto':6})])
    cert=dict(passed=True,session_id=sid,side=side,input=roster['captures'][sid][side],
        window=[100,200],compatibility=compat,files=dict(selected=c.put(folder/'selected.json',selected),
        summary=c.put(folder/'summary.json',{'passed':True})))
    field=dict(certificate=cert,complete_ref=c.put(folder/'complete.json',cert),authority={'kind':'synthetic'})
    event=dict(path=(reader.EVENT_ROOT/sid/(side+'-W-events.parquet')).as_posix(),sha256='e'*64,rows=3)
    raw=c.put(folder/'stat-raw.json',dict(session_id=sid,side=side,raw178=[0.]*178))
    statcert=dict(passed=True,session_id=sid,side=side,source=event,window=[100,200],raw=raw,
        schema_sha256=reader.features.SCHEMA_SHA256,inventory=reader.EVENT_INVENTORY,
        W6_exact_replay=True,positive_payload_only=True)
    stat=dict(certificate=statcert,complete_ref=c.put(folder/'stat-complete.json',statcert),authority={'kind':'synthetic'})
    return field,event,stat


def _synthetic_cache_authority():
    """Exercise the 180-cache chain using metadata fixtures; no file values."""
    documents={};post={};both={};events={};rows={};hashes={}
    def ref(name):return dict(path=name,sha256='a'*64)
    for number in range(90):
        sid=f'cache-toy-{number:02d}'
        for side in ('post','pre'):
            key=sid+'.'+side
            path=(reader.Q4_HOME/'stat-cache'/sid/side/'complete.json').relative_to(c.ROOT).as_posix()
            rawpath=(reader.Q4_HOME/'stat-cache'/sid/side/'raw.json').relative_to(c.ROOT).as_posix()
            source=dict(path=(reader.EVENT_ROOT/sid/(side+'-W-events.parquet')).as_posix(),sha256='b'*64,rows=3)
            cert=dict(passed=True,session_id=sid,side=side,source=source,window=[100,200],
                schema_sha256=reader.features.SCHEMA_SHA256,inventory=reader.EVENT_INVENTORY,
                raw=ref(rawpath),W6_exact_replay=True,positive_payload_only=True)
            documents[path]=cert;hashes[str(c.ROOT/rawpath)]='a'*64;both[key]=ref(path)
            if side=='post':post[key]=ref(path)
            events[key]=dict(path=source['path'],sha256=source['sha256']);rows[key]=source['rows']
    bref=ref('synthetic/B.json');aref=ref('synthetic/A.json');eref=ref('synthetic/timing.json')
    def inputs(records):return dict(stat_schema_sha256=reader.features.SCHEMA_SHA256,
        inventory=reader.EVENT_INVENTORY,stat_cache_refs=records,stat_event_refs=events,stat_event_rows=rows)
    documents[reader.Q4_COMPLETE['path']]=dict(passed=True,full_matrix_started=False,
        production_results_available=False,engineering=eref)
    documents[eref['path']]=dict(passed=True,all_endpoints_nonproduction=True,receipts=[bref])
    documents[bref['path']]=dict(identity_context=dict(initialization=aref,input_references=inputs(post)))
    documents[aref['path']]=dict(identity_context=dict(input_references=inputs(both)))
    with patch.object(reader,'_STAT_AUTHORITY',None),\
         patch.object(reader,'_read',side_effect=lambda value:deepcopy(documents[value['path']])),\
         patch.object(c,'file_hash',side_effect=lambda path,guard=lambda:None:hashes[str(path)]):
        result=reader.cache_inventory()
    assert result['counts']=={'pre':90,'post':90} and len(result['certificates'])==180
    assert result['numerical_decodes']==0
    return dict(passed=True,certificates=180,numerical_decodes=0,raw_array_decodes=0)


def run_synthetic():
    home=reader.OUT/'synthetic'/('reader-'+uuid4().hex);roster=book();clock=FakeClock()
    compat={'synthetic_contract':True};cases=[];raw={};stats={};event_refs={}
    rows={r['repetition']:r for r in roster['visits'] if r['content_id']=='u00'}
    from . import runtime
    with patch.object(c,'OUT',home),patch.object(reader,'OUT',home),\
         patch.object(reader,'_compatibility',return_value=compat),\
         patch.object(reader.cache,'_quality',side_effect=lambda cert,summary:None),\
         patch.object(reader.cache,'extract_authorized',side_effect=AssertionError('raw extraction forbidden')) as extraction:
        for repetition,row in rows.items():
            sid=row['session_id'];event_refs[sid]={}
            for side in ('pre','post'):
                f,e,s=_sources(roster,row,side,home,compat);raw[sid,side]=f
                stats[sid+'.'+side]=s;event_refs[sid][side]=e
            row['post_events']=dict(event_refs[sid]['post'],columns=list(reader.post_data.EVENT_SCHEMA),
                archived_post={'path':'synthetic/never-decoded-archived.npy','sha256':'f'*64})
        eventbook=dict(passed=True,scopes={s['id']:s for s in roster['scopes']},
            by_id={r['session_id']:r for r in roster['visits']},event_refs=event_refs)
        authority=dict(passed=True,certificates=stats)
        with patch.object(reader,'raw_sources',return_value=raw) as raw_access,\
             patch.object(reader,'cache_inventory',return_value=authority) as stat_access,\
             patch.object(reader,'event_inventory',return_value=eventbook):
            sup=reader.Q4F1Reader(roster,reader.SCOPE,2,'Full-SUP',clock)
            pair=reader.Q4F1Reader(roster,reader.SCOPE,2,'Full-P',clock)
            assert raw_access.call_count==stat_access.call_count==0
            cases.append('constructor_is_metadata_only_without_any_legacy_runtime_binding')
            for obj in (sup,pair):
                assert obj.get(rows[3],'post')['side']=='post'
                assert obj.stats_raw(rows[3],'post').shape==(178,)
                assert rejected(lambda:obj.get(rows[2],'post'))
                for side in ('pre','post'):
                    assert rejected(lambda side=side:obj.get(rows[1],side,split='test'))
                    assert rejected(lambda side=side:obj.stats_raw(rows[1],side,split='test'))
                    assert rejected(lambda side=side:obj.get(rows[2],side,split='validation'))
                    assert rejected(lambda side=side:obj.stats_raw(rows[2],side,split='validation'))
            cases.append('pilot_rejects_all_validation_values_and_outer_test_on_both_modalities')

            assert rejected(lambda:sup.get(rows[3],'pre'))
            assert rejected(lambda:sup.stats_raw(rows[3],'pre'))
            assert pair.get(rows[3],'pre')['side']=='pre'
            assert pair.stats_raw(rows[3],'pre').shape==(178,)
            pair.set_phase('B')
            assert rejected(lambda:pair.get(rows[3],'pre'))
            assert rejected(lambda:pair.stats_raw(rows[3],'pre'))
            assert rejected(lambda:pair.prepare_raw(True))
            assert rejected(lambda:pair.input_references(True))
            cases.append('paired_A_only_pre_permission_is_rechecked_on_all_warm_caches')

            before=len(clock.events);pair.get(rows[3],'post');v=pair.stats_raw(rows[3],'post')
            assert len(clock.events)==before+2 and all(e['cache_hit'] for e in clock.events[-2:])
            v[0]=999.;assert pair.stats_raw(rows[3],'post')[0]!=999.
            pair.capability=replace(pair.capability,train_ids=tuple(
                s for s in pair.capability.train_ids if s!=rows[3]['session_id']))
            assert rejected(lambda:pair.stats_raw(rows[3],'post'))
            assert rejected(lambda:pair.get(rows[3],'post'))
            cases.append('warm_hits_reauthorize_log_and_prevent_mutation_of_cached_raw_values')

            pair=reader.Q4F1Reader(roster,reader.SCOPE,2,'Full-P',clock)
            pair.train=[rows[3],rows[4]]
            fake_codec={'train_post_ids':sorted(r['session_id'] for r in pair.train)}
            def fit_only_post(packages,ids):
                assert set(packages)==set(ids) and all(v['side']=='post' for v in packages.values())
                return deepcopy(fake_codec)
            with patch.object(reader.field_codec,'fit',side_effect=fit_only_post):
                assert pair.prepare_raw(True)==fake_codec
            cases.append('field_codec_is_fit_only_on_exact_train_post_even_when_pre_is_prepared')

            def scale_only_post(transformed,ids,guard=lambda:None):
                assert transformed.shape==(2,178) and ids==fake_codec['train_post_ids']
                return dict(train_post_ids=ids,mu=[0.]*178,scale=[1.]*178,fit_side='post')
            from eval.proxytracer_ptt_q4 import reader as old_reader
            with patch.object(old_reader,'fit_stat_scale_cuda',side_effect=scale_only_post):
                scale=pair.fit_stat_scale();refs=pair.input_references(True)
            assert refs['training_numeric_sides']==['pre','post'] and len(refs['stat_cache_refs'])==4
            assert len(refs['raw_cache_refs'])==12 and refs['stat_scale_sha256']==c.digest(scale)
            pair.set_phase('B')
            postrefs=pair.input_references(False)
            assert postrefs['training_numeric_sides']==['post'] and len(postrefs['stat_cache_refs'])==2
            assert all('.pre' not in name for name in postrefs['raw_cache_refs'])
            cases.append('nested_numerical_refs_bind_same_post_scale_and_B_excludes_all_pre_values')

            def field_batch(obj,requested,side,codec,*,split,pipeline_state=None):
                for row in requested:obj.get(row,side,split=split)
                return {'field_values':{},'presence':'synthetic'},'ci','cv'
            def stat_batch(requested,side,*args,split,**kwargs):
                return np.stack([pair.stats_raw(row,side,split=split) for row in requested])
            with patch.object(reader.FieldReader,'batch_rows',new=field_batch),\
                 patch.object(pair,'stats_rows',side_effect=stat_batch):
                view,ci,cv=pair.batch_rows([rows[3],rows[4]],'post',fake_codec,split='train')
            assert view['stat178'].shape==(2,178) and ci=='ci' and cv=='cv'
            assert len(clock.batches[-1]['operations'])==4
            cases.append('same_side_fusion_batch_attaches_ordered_STAT178_and_retains_every_row_audit')

            assert runtime.POLICY['production_authorized'] is False
            assert rejected(lambda:pair.set_validation_seal({'path':'synthetic/seal.json','sha256':'0'*64}))
            assert rejected(lambda:pair.get(dict(rows[3],end_ns=201),'post'))
            assert rejected(lambda:reader._canonical({'path':'../escape.json','sha256':'0'*64}))
            assert rejected(lambda:reader.Q4F1Reader(roster,reader.SCOPE,None,'Full-P',clock))
            cases.append('pilot_resource_contract_and_window_scope_relative_path_are_enforced')
        assert extraction.call_count==0
    chain=_synthetic_cache_authority()
    return dict(passed=True,tests=len(cases),cases=cases,cache_authority=chain,
        CUDA_jobs=0,real_numeric_reads=0,real_capture_reads=0,model_loads=0,training_runs=0,
        events=len(clock.events),root=home.relative_to(c.ROOT).as_posix())


def test_reader_synthetic():assert run_synthetic()['passed']


if __name__=='__main__':
    import json
    print(json.dumps(run_synthetic(),ensure_ascii=False,indent=2))
