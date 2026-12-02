"""Synthetic BN1 pilot isolation and post-only member capability checks."""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch
from uuid import uuid4

from eval.proxytracer_ptt_full import common as c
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
    raise AssertionError('forbidden BN1 projection was accepted')


def book():
    visits=[dict(session_id=f'bn1-toy-{i:02d}-r{r}',content_id=f'u{i:02d}',url=f'u{i:02d}',
        repetition=r,protocol='vless',domain=f'd{i//6}',start_ns=100,end_ns=200)
        for i in range(30) for r in (1,2,3,4)]
    train=[r['session_id'] for r in visits if r['repetition']!=1]
    test=[r['session_id'] for r in visits if r['repetition']==1]
    scope=dict(id='S1-DOM-vless-1',deployment='vless',fold=1,label='domain',task='DOM',
        classes=[f'd{i}' for i in range(5)],train=train,test=test,inner_repeats=[2,3,4])
    captures={r['session_id']:{side:dict(path=f'synthetic/not-opened-{side}.pcap',sha256='0'*64,bytes=0)
        for side in ('pre','post')} for r in visits}
    return dict(visits=visits,scopes=[scope],captures=captures)


def certificate(roster,row,folder,compat):
    package=dict(session_id=row['session_id'],side='post',records=[dict(ordinal=1,timestamp_ns=110,
        conn_key='synthetic',direction=1,is_original_W_member=True,values={'ip.len':80,'ip.proto':6})])
    value=dict(passed=True,session_id=row['session_id'],side='post',input=roster['captures'][row['session_id']]['post'],
        window=[100,200],compatibility=compat,
        files=dict(selected=c.put(folder/'selected.json',package),summary=c.put(folder/'summary.json',{'passed':True})))
    reference=c.put(folder/'complete.json',value)
    return dict(certificate=value,complete_ref=reference,authority={'kind':'synthetic_prior_seal'})


def run_synthetic():
    home=reader.OUT/'synthetic'/('reader-'+uuid4().hex)
    roster=book();clock=FakeClock();compat={'synthetic_contract':True};cases=[]
    rows={r['repetition']:r for r in roster['visits'] if r['content_id']=='u00'}
    with patch.object(c,'OUT',home),patch.object(reader,'OUT',home),\
         patch.object(reader,'_compatibility',return_value=compat),\
         patch.object(reader.cache,'_quality',side_effect=lambda cert,summary:None),\
         patch.object(reader.cache,'extract_authorized',side_effect=AssertionError('native extraction forbidden')) as extract:
        index={(rows[r]['session_id'],'post'):certificate(roster,rows[r],home/'source'/str(r),compat) for r in (1,2,3,4)}
        with patch.object(reader,'raw_sources',return_value=index):
            for arm in ('Full-SUP','Full-P'):
                visit=reader.BN1Reader(roster,reader.SCOPE,2,arm,clock)
                assert not visit.packages and not visit.certificates
                assert visit.get(rows[3],'post')['side']=='post'
                assert visit.get(rows[2],'post',split='validation')['side']=='post'
                for row,split in ((rows[3],'train'),(rows[2],'validation'),(rows[1],'test')):
                    assert rejected(lambda row=row,split=split:visit.get(row,'pre',split=split))
                assert rejected(lambda:visit.get(rows[2],'post'))
                assert rejected(lambda:visit.get(rows[3],'post',split='validation'))
                assert rejected(lambda:visit.get(rows[1],'post',split='test'))
                visit.capability=replace(visit.capability,models_sealed=True)
                visit.packages[rows[1]['session_id'],'post']={'forged_test_cache':True}
                assert rejected(lambda:visit.get(rows[1],'post',split='test'))
                visit.packages[rows[3]['session_id'],'pre']={'forged_pre_cache':True}
                assert rejected(lambda:visit.get(rows[3],'pre'))
                assert rejected(lambda:visit.authorize_test(object()))
                assert rejected(lambda:visit.prepare_raw(True))
                cases.append(arm+'_construct_pure_and_all_pre_outer_test_always_denied')

            visit=reader.BN1Reader(roster,reader.SCOPE,2,'Full-P',clock)
            first=visit.get(rows[3],'post');n=len(clock.events)
            assert visit.get(rows[3],'post')==first and len(clock.events)==n+1
            assert clock.events[-1]['cache_hit']
            visit.capability=replace(visit.capability,train_ids=tuple(
                sid for sid in visit.capability.train_ids if sid!=rows[3]['session_id']))
            assert rejected(lambda:visit.get(rows[3],'post'))
            cases.append('warm_field_hits_reauthorize_and_emit_current_operation')

            visit=reader.BN1Reader(roster,reader.SCOPE,2,'Full-SUP',clock)
            codec=dict(train_post_ids=sorted(r['session_id'] for r in visit.train))
            assert rejected(lambda:visit.batch_rows([rows[1]],'post',codec,split='test',pipeline_state=object()))
            assert rejected(lambda:visit.batch_rows([rows[3]],'pre',codec,split='train'))
            wrong=dict(codec,train_post_ids=[])
            assert rejected(lambda:visit.training_post_refs(wrong))
            assert rejected(lambda:visit.batch_rows([rows[3]],'post',wrong,split='train'))
            cases.append('batch_and_training_identity_reject_foreign_codec_or_test_barrier')

            def batch_reference(obj,requested,side,coordinates,*,split,pipeline_state=None):
                return [obj.get(row,side,split=split) for row in requested]
            with patch.object(reader.FieldReader,'batch_rows',new=batch_reference):
                assert len(visit.batch_rows([rows[3],rows[4]],'post',codec,split='train'))==2
            batch=clock.batches[-1]
            assert batch['operation']=='bn1_post_field_batch' and len(batch['rows'])==2
            assert [r['session_id'] for r in batch['rows']]==[rows[3]['session_id'],rows[4]['session_id']]
            cases.append('batched_audit_preserves_complete_parent_projection_roster')

            # Limit the synthetic identity roster to two authorized members;
            # production uses the complete actual 60/90-member set.
            visit.train=[rows[3],rows[4]]
            refs=visit.training_post_refs(dict(train_post_ids=sorted(r['session_id'] for r in visit.train)))
            assert len(refs)==6
            assert all(refs[f'{r["session_id"]}.post.complete']==index[r['session_id'],'post']['complete_ref']
                       for r in visit.train)
            assert all('/bn1/' in ref['path'] for ref in refs.values())  # synthetic source owner
            cases.append('training_post_identity_references_original_certificates_without_copying')

            tampered=dict(rows[3],end_ns=201)
            assert rejected(lambda:visit.get(tampered,'post'))
            other=reader.BN1Reader(roster,reader.SCOPE,2,'Full-SUP',clock)
            altered=deepcopy(index)
            source=altered[rows[3]['session_id'],'post']
            source['certificate']['window']=[100,201]
            source['complete_ref']=c.put(home/'tampered-certificate.json',source['certificate'])
            with patch.object(reader,'raw_sources',return_value=altered):
                assert rejected(lambda:other.get(rows[3],'post'))
            assert rejected(lambda:reader._canonical({'path':'../escape.json','sha256':'0'*64}))
            assert rejected(lambda:reader.BN1Reader(roster,'S1-URL-vless-1',2,'Full-SUP',clock))
            cases.append('canonical_parent_source_window_path_and_DOM_scope_enforced')
        assert extract.call_count==0
    return dict(passed=True,tests=len(cases),cases=cases,real_numeric_reads=0,model_loads=0,
        training_runs=0,raw_capture_reads=0,STAT178_reads=0,native_extraction_calls=0,
        events=len(clock.events),root=home.relative_to(c.ROOT).as_posix())


def test_bn1_reader_synthetic():assert run_synthetic()['passed']


if __name__=='__main__':
    import json
    print(json.dumps(run_synthetic(),ensure_ascii=False,indent=2))
