"""Synthetic P3 side/phase/all-model barrier acceptance, no traffic or fits."""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch
from uuid import uuid4

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_bn1.test_reader import book
from . import reader


class FakeClock:
    def __init__(self):self.events=[];self.batches=[]
    def guard(self):pass
    def progress(self,*args,**kwargs):pass
    def event(self,operation,**fields):
        value=dict(operation=operation,**fields);self.events.append(value);return value
    @contextmanager
    def batch_events(self,operation):
        start=len(self.events)
        try:yield
        finally:self.batches.append(dict(operation=operation,rows=self.events[start:].copy()))


def rejected(fn):
    try:fn()
    except (RuntimeError,ValueError,KeyError,TypeError):return True
    raise AssertionError('forbidden BN1-P3 projection was accepted')


def certificate(roster,row,side,folder,compat):
    package=dict(session_id=row['session_id'],side=side,records=[dict(ordinal=1,timestamp_ns=110,
        conn_key='synthetic',direction=1,is_original_W_member=True,values={'ip.len':80,'ip.proto':6})])
    value=dict(passed=True,session_id=row['session_id'],side=side,input=roster['captures'][row['session_id']][side],
        window=[100,200],compatibility=compat,
        files=dict(selected=c.put(folder/'selected.json',package),summary=c.put(folder/'summary.json',{'passed':True})))
    return dict(certificate=value,complete_ref=c.put(folder/'complete.json',value),authority={'kind':'synthetic_prior_seal'})


def barrier(home,roster,*,count=6,qualified=True):
    byid={r['session_id']:r for r in roster['visits']};scope=roster['scopes'][0];models={}
    for method,arm in reader.METHOD_ARMS.items():
        for inner in (2,3,4):
            context=dict(schema='PTT-BN1-P3-B-identity-v1',scope_id=reader.SCOPE,inner_repeat=inner,
                arm=arm,train_ids=[sid for sid in scope['train'] if byid[sid]['repetition']!=inner],points=[100])
            # Synthetic references are metadata fixtures, not serialized models.
            snapshot=c.put(home/f'{method}-i{inner}-snapshot.json',{'synthetic_snapshot':True})
            complete=c.put(home/f'{method}-i{inner}-complete.json',dict(passed=True,identity_context=context,
                identity_sha256=c.digest(context),production_complete=qualified,physical_B_updates=200,
                snapshots={'100':snapshot}))
            models[f'{method}-i{inner}']=complete
    return c.put(home/'models-sealed.json',dict(schema=reader.VALIDATION_SEAL_SCHEMA,passed=True,
                                             models=dict(list(models.items())[:count])))


def run_synthetic():
    home=reader.OUT/'synthetic'/('reader-'+uuid4().hex)
    roster=book();clock=FakeClock();compat={'synthetic_contract':True};cases=[]
    rows={r['repetition']:r for r in roster['visits'] if r['content_id']=='u00'}
    with patch.object(c,'OUT',home),patch.object(reader,'OUT',home),\
         patch.object(reader,'_compatibility',return_value=compat),\
         patch.object(reader.cache,'_quality',side_effect=lambda cert,summary:None),\
         patch.object(reader.cache,'extract_authorized',side_effect=AssertionError('native extraction forbidden')) as extract:
        index={(rows[r]['session_id'],side):certificate(roster,rows[r],side,home/'source'/str(r)/side,compat)
               for r in (1,2,3,4) for side in ('pre','post')}
        with patch.object(reader,'raw_sources',return_value=index) as source_call:
            sup=reader.P3Reader(roster,reader.SCOPE,2,'Full-SUP',clock)
            pair=reader.P3Reader(roster,reader.SCOPE,2,'Full-P',clock)
            assert source_call.call_count==0 and not sup.packages and not pair.packages
            assert rejected(lambda:reader.P3Reader(roster,reader.SCOPE,None,'Full-P',clock))
            cases.append('constructors_are_metadata_only_and_final_roles_are_not_authorized')

            for obj in (sup,pair):
                assert obj.get(rows[3],'post')['side']=='post'
                assert rejected(lambda:obj.get(rows[2],'post'))
                assert rejected(lambda:obj.get(rows[2],'post',split='validation'))
                assert rejected(lambda:obj.get(rows[2],'pre',split='validation'))
                for side in ('pre','post'):
                    assert rejected(lambda side=side:obj.get(rows[1],side,split='test'))
                obj.capability=replace(obj.capability,models_sealed=True)
                obj.packages[rows[1]['session_id'],'post']={'forged_outer_cache':True}
                assert rejected(lambda:obj.get(rows[1],'post',split='test'))
            cases.append('training_split_exact_and_outer_test_always_denied_even_for_warm_cache')

            assert rejected(lambda:sup.get(rows[3],'pre'))
            assert rejected(lambda:sup.prepare_raw(True))
            assert pair.get(rows[3],'pre')['side']=='pre'
            pair.set_phase('B')
            assert rejected(lambda:pair.get(rows[3],'pre'))
            assert rejected(lambda:pair.input_refs(True))
            pair.set_phase('A')
            assert pair.get(rows[3],'pre')['side']=='pre'
            cases.append('pre_requires_paired_A_on_every_memory_cache_hit')

            partial=barrier(home/'partial',roster,count=5)
            invalid=barrier(home/'unqualified',roster,qualified=False)
            seal=barrier(home/'valid',roster)
            assert rejected(lambda:sup.set_validation_seal(partial))
            assert rejected(lambda:sup.set_validation_seal(invalid))
            assert rejected(lambda:sup.set_validation_seal({'path':'outputs/proxytracer-ptt-full/q3/old.json','sha256':'0'*64}))
            sup.set_validation_seal(seal);pair.set_validation_seal(seal)
            assert rejected(lambda:pair.get(rows[2],'post',split='validation'))
            pair.set_phase('B')
            assert pair.get(rows[2],'post',split='validation')['side']=='post'
            assert sup.get(rows[2],'post',split='validation')['side']=='post'
            assert rejected(lambda:pair.get(rows[2],'pre',split='validation'))
            cases.append('validation_requires_exact_six_qualified_current_namespace_models_and_B_phase')

            n=len(clock.events);assert sup.get(rows[3],'post')['side']=='post'
            assert len(clock.events)==n+1 and clock.events[-1]['cache_hit']
            sup.capability=replace(sup.capability,train_ids=tuple(
                x for x in sup.capability.train_ids if x!=rows[3]['session_id']))
            assert rejected(lambda:sup.get(rows[3],'post'))
            cases.append('warm_projection_rechecks_current_member_and_logs_each_use')

            pair.train=[rows[3],rows[4]]
            codec={'train_post_ids':sorted(r['session_id'] for r in pair.train)}
            post_refs=pair.training_post_refs(codec)
            assert len(post_refs)==6
            pair.set_phase('A');both_refs=pair.training_refs(True)
            assert len(both_refs)==12 and all(ref['path'].startswith(home.relative_to(c.ROOT).as_posix())
                                            for ref in both_refs.values())
            assert rejected(lambda:pair.training_post_refs({'train_post_ids':[]}))
            cases.append('flat_training_references_keep_original_certificates_and_post_only_codec')

            def batch_reference(obj,requested,side,coordinates,*,split,pipeline_state=None):
                return [obj.get(row,side,split=split) for row in requested]
            pair.set_phase('B')
            with patch.object(reader.FieldReader,'batch_rows',new=batch_reference):
                assert len(pair.batch_rows([rows[3],rows[4]],'post',codec,split='train'))==2
            event=clock.batches[-1]
            assert len(event['rows'])==2 and [r['session_id'] for r in event['rows']]==[
                rows[3]['session_id'],rows[4]['session_id']]
            assert rejected(lambda:pair.batch_rows([rows[1]],'post',codec,split='test'))
            assert rejected(lambda:pair.batch_rows([rows[3]],'post',codec,split='train',pipeline_state=object()))
            cases.append('batch_audit_retains_each_authorized_row_without_old_PipelineState')

            # A modified seal is rejected before returning an already warm val.
            changed=c.read(c.ROOT/seal['path']);changed['passed']=False
            c.put(c.ROOT/seal['path'],changed,replace=True)
            assert rejected(lambda:pair.get(rows[2],'post',split='validation'))
            assert rejected(lambda:pair.get(dict(rows[3],end_ns=201),'post'))
            assert rejected(lambda:reader._canonical({'path':'../escape.json','sha256':'0'*64}))
            cases.append('changed_validation_barrier_window_or_relative_path_is_rejected')
        assert extract.call_count==0
    return dict(passed=True,tests=len(cases),cases=cases,real_numeric_reads=0,model_loads=0,
        training_runs=0,raw_capture_reads=0,STAT178_reads=0,native_extraction_calls=0,
        events=len(clock.events),root=home.relative_to(c.ROOT).as_posix())


def test_p3_reader_synthetic():assert run_synthetic()['passed']


if __name__=='__main__':
    import json
    print(json.dumps(run_synthetic(),ensure_ascii=False,indent=2))
