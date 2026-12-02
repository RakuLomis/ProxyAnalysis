"""Synthetic metadata/cache/Parquet checks; never open real traffic or CUDA."""
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from unittest.mock import patch

import pandas  # noqa: F401
import pyarrow as pa
import pyarrow.parquet as pq
import numpy as np
import pytest

from eval.proxytracer_ptt_q4_f1_o1 import test_reader as pilot_test
from . import reader


def _ref(name):
    return dict(path=(reader.OUT/'synthetic'/name).relative_to(reader.ROOT).as_posix(), sha256='a'*64)


def _documents(roster):
    train = roster['scopes'][0]['train']; classes = roster['scopes'][0]['classes']
    a_ref = _ref('A.json'); docs = {}
    context = dict(schema='PTT-Q4-F1-O1-A-identity-v1', scope_id=reader.SCOPE,
        training_role='outer-final90',inner_repeat=None,train_visit_count=90,batches_per_B_epoch=3,
        train_ids=train,classes=classes,phase='A',arm='Full-P',seed=20261112,points=[100],
        engineering=False,engineering_override=False,
        model='PTT128-STAT178-fusion192-direct-stat-NR2-v1',
        pooling_policy='ordered-parent-segment-fp64-accumulate-v1')
    docs[a_ref['path']] = dict(passed=True,production_complete=True,physical_A_updates=100,
        physical_B_updates=0,identity_context=context,identity_sha256=reader.c.digest(context))
    models = {}
    for method in ('JS','JP'):
        ref = _ref(method+'.json'); models[method]=ref
        ctx=deepcopy(context);ctx.update(schema='PTT-Q4-F1-O1-B-identity-v1',phase='B',
            arm='Full-SUP' if method=='JS' else 'Full-P',initialization=a_ref if method=='JP' else None)
        docs[ref['path']]=dict(passed=True,schema='PTT-Q4-F1-O1-B-complete-v1',production_complete=True,
            physical_A_updates=0,physical_B_updates=300,classes=classes,identity_context=ctx,
            identity_sha256=reader.c.digest(ctx))
    models['LR']=_ref('LR.json')
    docs[models['LR']['path']]=dict(passed=True,pure_post_inference=True,scope_id=reader.SCOPE,
        role_id=reader.SCOPE,train_ids=train,classes=classes)
    seal_ref=_ref('models.json')
    docs[seal_ref['path']]=dict(passed=True,schema=reader.MODEL_SCHEMA,A=a_ref,models=models)
    return docs,seal_ref


@contextmanager
def fixture():
    with pilot_test.fixture() as (roster,data,clock,*_):
        docs,seal=_documents(roster);docs={**deepcopy(data['documents']),**docs}
        with patch.object(reader,'read_ref',side_effect=lambda ref:deepcopy(docs[ref['path']])) as read, \
            patch.object(reader,'raw_sources',return_value=data['fields']) as raw, \
            patch.dict(reader.POLICY,production_authorized=True,outer_test_numeric_authorized=True):
            obj=reader.FullReader(roster,reader.SCOPE,None,'Full-P',clock)
            yield obj,roster,data,clock,docs,seal,read,raw


def _reject(fn):
    with pytest.raises((RuntimeError,ValueError,KeyError,TypeError)):fn()


def test_constructor_never_opens_test_or_metadata_seal():
    with fixture() as (obj,roster,data,clock,docs,seal,read,raw):
        assert len(obj.train)==90 and len(obj.test)==30 and not obj.validation
        assert obj.capability.test_ids==() and not obj.capability.models_sealed
        assert read.call_count==raw.call_count==0


@pytest.mark.parametrize('side,split',[('post','test'),('pre','test'),('post','validation'),('pre','validation')])
def test_closed_routes_reject_before_cache_or_backend(side,split):
    with fixture() as (obj,roster,data,clock,docs,seal,read,raw):
        row=obj.test[0]
        obj.packages[row['session_id'],'post']={'not':'permission'}
        _reject(lambda:obj.get(row,side,split=split))
        _reject(lambda:obj.stats_raw(row,side,split=split))
        _reject(lambda:obj.stats_rows([row],side,split=split))
        _reject(lambda:obj.batch_rows([row],side,{},split=split))
        assert read.call_count==raw.call_count==0


def test_successful_model_seal_allows_only_exact_test_post():
    with fixture() as (obj,roster,data,clock,docs,seal,read,raw):
        obj.set_phase('B').set_test_seal(seal)
        row=obj.test[0];assert obj._authorize(row,'post','test')==row['session_id']
        assert obj.capability.models_sealed and len(obj.capability.test_ids)==30
        _reject(lambda:obj.get(row,'pre',split='test'))
        _reject(lambda:obj.get(obj.train[0],'post',split='test'))
        _reject(lambda:obj.get(row,'post',split='train'))
        _reject(lambda:obj.get(row,'post',split='validation'))
        _reject(lambda:obj.authorize_test(object()))
        assert raw.call_count==0


def test_seal_rejects_incomplete_historical_engineering_and_wrong_role():
    for change in ('schema','missing_LR','short_B','wrong_train','paired_init','bad_LR'):
        with fixture() as (obj,roster,data,clock,docs,seal,read,raw):
            obj.set_phase('B');model=docs[seal['path']]
            if change=='schema':model['schema']='old-source-only-models'
            elif change=='missing_LR':del model['models']['LR']
            elif change=='short_B':docs[model['models']['JS']['path']]['production_complete']=False
            elif change=='wrong_train':
                ctx=docs[model['models']['JP']['path']]['identity_context'];ctx['train_ids']=ctx['train_ids'][:-1]
            elif change=='paired_init':docs[model['models']['JP']['path']]['identity_context']['initialization']=_ref('wrong-A.json')
            elif change=='bad_LR':docs[model['models']['LR']['path']]['train_ids']=[]
            _reject(lambda:obj.set_test_seal(seal))
            assert not obj.capability.models_sealed and obj.capability.test_ids==()


def test_phase_and_approved_policy_are_required_even_after_seal():
    with fixture() as (obj,roster,data,clock,docs,seal,read,raw):
        _reject(lambda:obj.set_test_seal(seal))
        obj.set_phase('B').set_test_seal(seal)
        with patch.dict(reader.POLICY,production_authorized=False):
            _reject(lambda:obj.get(obj.test[0],'post',split='test'))
        obj.set_phase('A');_reject(lambda:obj.get(obj.test[0],'post',split='test'))


def test_changed_seal_rejects_warm_cache():
    with fixture() as (obj,roster,data,clock,docs,seal,read,raw):
        obj.set_phase('B').set_test_seal(seal);row=obj.test[0]
        obj.packages[row['session_id'],'post']={'cached':True}
        docs[seal['path']]['changed_after_seal']=True
        _reject(lambda:obj.get(row,'post',split='test'))


def test_raw_outer_fields_reuse_source_and_accurately_log_test_reads():
    with fixture() as (obj,roster,data,clock,docs,seal,read,raw):
        obj.set_phase('B').set_test_seal(seal);row=obj.test[0]
        assert row['content_id']=='u00'
        first=obj.get(row,'post',split='test');second=obj.get(row,'post',split='test')
        assert first==second and first['side']=='post'
        logs=[v for v in clock.events if v['operation']=='o1_full_test_field_projection']
        assert len(logs)==2 and all(v['outer_test_reads']==1 and v['split']=='test' and v['side']=='post' for v in logs)
        assert logs[0]['cache_hit'] is False and logs[1]['cache_hit'] is True


def test_stat_cache_still_reauthorizes_and_no_test_scale_fit():
    with fixture() as (obj,roster,data,clock,docs,seal,read,raw):
        obj.set_phase('B').set_test_seal(seal);row=obj.test[0]
        source=data['events']['event_refs'][row['session_id']]['post']
        key=row['session_id'],'post',source['sha256'],reader.features.SCHEMA_SHA256
        obj.stat_cache[key]=np.zeros(178)
        result=obj.stats_raw(row,'post',split='test');result[0]=9.
        assert obj.stats_raw(row,'post',split='test')[0]==0.
        with patch.object(obj,'fit_stat_scale',side_effect=AssertionError('must not fit test scale')):
            _reject(lambda:obj.stats_rows([row],'post',split='test'))
        obj.set_phase('A');_reject(lambda:obj.stats_raw(row,'post',split='test'))


def parquet_fixture():
    table=pa.table(dict(timestamp_ns=pa.array([110,120,130,140],type=pa.int64()),
        raw_packet_ordinal=pa.array([1,2,3,4],type=pa.int64()),
        direction=pa.array([1,-1,-1,1],type=pa.int8()),
        payload_bytes=pa.array([30,40,50,60],type=pa.int64()),
        entity_id=pa.array(['synthetic']*4)))
    buffer=BytesIO();pq.write_table(table,buffer);payload=buffer.getvalue()
    source=dict(path='synthetic/post-W-events.parquet',sha256=sha256(payload).hexdigest(),rows=4)
    row=dict(start_ns=100,end_ns=200)
    return payload,source,row


def test_original_schema_raw178_and_independent_W6_replay():
    payload,source,row=parquet_fixture()
    raw,w6=reader.decode_post_events(payload,source,row)
    assert raw.shape==(178,) and np.isfinite(raw).all() and (raw>=0).all()
    assert np.array_equal(w6,np.array([90,90,2,2,2,1]))


@pytest.mark.parametrize('change',['sha','rows','window'])
def test_synthetic_event_decode_rejects_source_or_window_mismatch(change):
    payload,source,row=parquet_fixture()
    if change=='sha':source['sha256']='0'*64
    elif change=='rows':source['rows']=5
    else:row['end_ns']=130
    _reject(lambda:reader.decode_post_events(payload,source,row))
