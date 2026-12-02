"""Q3 synthetic side/capability acceptance; no raw capture or selected data.

``--metadata`` additionally authenticates old certificate JSON only.  Its
reader trap rejects selected packet values or capture decoding explicitly.
"""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.pipeline import PipelineState
from . import reader,runtime


class FakeClock:
    def __init__(self):self.events=[]
    def guard(self):pass
    def event(self,operation,**fields):self.events.append(dict(operation=operation,**fields))
    def progress(self,*args,**kwargs):pass


def rejected(fn):
    try:fn()
    except (RuntimeError,ValueError,KeyError,TypeError):return True
    raise AssertionError('forbidden Q3 reader projection was accepted')


def book():
    visits=[dict(session_id=f'toy-{i:02d}-r{r}',content_id=f'c{i:02d}',url=f'u{i:02d}',
        repetition=r,protocol='vless',domain=f'd{i//6}',start_ns=100,end_ns=200)
        for i in range(30) for r in (1,2,3,4)]
    train=[v['session_id'] for v in visits if v['repetition']!=1]
    test=[v['session_id'] for v in visits if v['repetition']==1]
    scopes=[dict(id=f'S1-{task}-vless-1',deployment='vless',fold=1,task=task,
        label='domain' if task=='DOM' else 'url',classes=[f'd{i}' for i in range(5)]
        if task=='DOM' else [f'u{i:02d}' for i in range(30)],train=train,test=test,inner_repeats=[2,3,4])
        for task in ('DOM','URL')]
    captures={row['session_id']:{side:dict(path=f'synthetic/not-opened-{side}.pcap',sha256='0'*64,bytes=0)
        for side in ('pre','post')} for row in visits}
    return dict(visits=visits,scopes=scopes,captures=captures)


def certificate(roster,row,side,folder,compat):
    package=dict(session_id=row['session_id'],side=side,records=[dict(ordinal=1,
        timestamp_ns=110,conn_key='synthetic',direction=1,is_original_W_member=True,
        values={'ip.len':80 if side=='pre' else 100,'ip.proto':6})])
    cert=dict(passed=True,session_id=row['session_id'],side=side,input=roster['captures'][row['session_id']][side],
        window=[100,200],compatibility=compat,selected_packets=1,connections=1,
        files=dict(selected=c.put(folder/'selected.json',package),summary=c.put(folder/'summary.json',{'passed':True})))
    return package,cert,c.put(folder/'complete.json',cert)


def run_synthetic():
    home=runtime.OUT/'synthetic'/('reader-'+uuid4().hex)
    roster=book();clock=FakeClock();compat={'synthetic_contract':True};cases=[]
    rows={row['repetition']:row for row in roster['visits'] if row['content_id']=='c00'}
    with patch.object(c,'OUT',home),patch.object(reader,'OUT',home),\
         patch.object(reader,'_compatibility',return_value=compat),\
         patch.object(reader.cache,'_quality',side_effect=lambda cert,summary:None),\
         patch.object(reader.cache,'extract_authorized',side_effect=AssertionError('native extraction forbidden')) as extraction:
        index={}
        for repetition,side in ((2,'post'),(3,'post'),(4,'post'),(1,'post'),(3,'pre'),(2,'pre')):
            row=rows[repetition];_,cert,ref=certificate(roster,row,side,home/'source'/row['session_id']/side,compat)
            index[row['session_id'],side]=dict(certificate=cert,complete_ref=ref,
                authority={'kind':'synthetic_prior_sealed_source'})
        with patch.object(reader,'historical_cache_index',return_value=index):
            for arm in ('Full-SUP','Full-P'):
                visit=reader.VisitReader(roster,'S1-DOM-vless-1',2,arm,clock)
                assert visit.get(rows[3],'post')['side']=='post'
                for row,split in ((rows[3],'train'),(rows[2],'validation'),(rows[1],'test')):
                    assert rejected(lambda row=row,split=split:visit.get(row,'pre',split=split))
                cases.append(arm+'_train_validation_test_pre_all_denied')
                visit.packages[rows[3]['session_id'],'pre']={'forged_cached_pre':True}
                assert rejected(lambda:visit.get(rows[3],'pre'))
                cases.append(arm+'_in_memory_pre_hit_does_not_bypass_post_only_policy')
                assert rejected(lambda:visit.get(rows[2],'post'))
                assert visit.get(rows[2],'post',split='validation')['side']=='post'
                cases.append(arm+'_validation_is_not_training')
            fresh=reader.VisitReader(roster,'S1-DOM-vless-1',2,'Full-P',clock)
            assert fresh.get(rows[3],'post')['side']=='post'
            cases.append('persistent_post_bridge_reauthenticated')
            fresh.capability=replace(fresh.capability,train_ids=tuple(
                sid for sid in fresh.capability.train_ids if sid!=rows[3]['session_id']))
            assert rejected(lambda:fresh.get(rows[3],'post'))
            cases.append('warm_post_hit_rechecks_current_capability')
            assert rejected(lambda:reader.VisitReader(roster,'S1-DOM-shadowsocks-1',2,'Full-P',clock))
            assert rejected(lambda:reader.VisitReader(roster,'S1-DOM-vless-1',2,'Full-G',clock))
            cases.append('wrong_scope_and_undeclared_arm_denied')

            # Only the explicitly declared final A producer may project pre.
            assert rejected(lambda:reader.InitializationReader(roster,'S1-DOM-vless-1',2,'Full-P',clock))
            assert rejected(lambda:reader.InitializationReader(roster,'S1-DOM-vless-1',None,'Full-SUP',clock))
            initialize=reader.InitializationReader(roster,'S1-DOM-vless-1',None,'Full-P',clock)
            assert initialize.get(rows[2],'pre')['side']=='pre'
            assert initialize.get(rows[3],'pre')['side']=='pre'
            assert rejected(lambda:initialize.get(rows[1],'pre',split='test'))
            assert rejected(lambda:initialize.get(rows[2],'pre',split='validation'))
            cases.append('initialization_reader_only_full_P_final_training_pre')

            model_ref=c.put(home/'model.json',{'synthetic':True})
            def pipeline(task,complete):
                state=PipelineState.create(home/('pipeline-'+task),{'scope_id':f'S1-{task}-vless-1'},
                                           {'toy':'a'*64},['toy'])
                if complete:
                    state.register_model('toy','a'*64,model_ref);state.seal_models()
                return state
            dom_state=pipeline('DOM',True);url_state=pipeline('URL',False)
            dom=reader.VisitReader(roster,'S1-DOM-vless-1',None,'Full-P',clock)
            url=reader.VisitReader(roster,'S1-URL-vless-1',None,'Full-P',clock)
            assert rejected(lambda:dom.get(rows[1],'post',split='test'))
            dom.capability=replace(dom.capability,models_sealed=True)
            assert rejected(lambda:dom.get(rows[1],'post',split='test'))
            assert rejected(lambda:dom.authorize_test(True))
            assert rejected(lambda:url.authorize_test(dom_state))
            assert rejected(lambda:url.authorize_test(url_state))
            cases.append('test_post_requires_real_current_role_complete_model_seal')
            dom.authorize_test(dom_state);packet=dom.get(rows[1],'post',split='test')
            assert rejected(lambda:url.get(rows[1],'post',split='test'))
            url_state.register_model('toy','a'*64,model_ref);url_state.seal_models()
            url.authorize_test(url_state)
            assert url.get(rows[1],'post',split='test')==packet
            assert rejected(lambda:url.get(rows[1],'post',split='train'))
            cases.append('shared_test_post_cache_requires_each_role_seal_and_cannot_be_training')

            def initialize_test_attempt():
                initialize.authorize_test(dom_state)
                initialize.get(rows[1],'post',split='test')
            assert rejected(initialize_test_attempt)
            cases.append('initialization_reader_cannot_open_test_even_after_model_seal')

            row=next(row for row in roster['visits'] if row['content_id']=='c01' and row['repetition']==3)
            other=reader.VisitReader(roster,'S1-DOM-vless-1',2,'Full-P',clock)
            assert rejected(lambda:other.get(row,'post'))
            cases.append('missing_old_cache_does_not_trigger_new_extraction')
            tampered=home/'cache'/rows[3]['session_id']/'post/complete.json'
            value=c.read(tampered);value['window']=[100,201];c.put(tampered,value,replace=True)
            other=reader.VisitReader(roster,'S1-DOM-vless-1',2,'Full-P',clock)
            assert rejected(lambda:other.get(rows[3],'post'))
            cases.append('bridge_certificate_tamper_rejected')
            assert rejected(lambda:reader._canonical({'path':'../outside.json','sha256':'0'*64}))
            cases.append('path_escape_rejected')
        assert extraction.call_count==0
    return dict(passed=True,tests=len(cases),cases=cases,real_data_read=0,raw_capture_reads=0,
        models_loaded=0,training_runs=0,new_inference_calls=0,root=home.relative_to(c.ROOT).as_posix())


def run_metadata():
    """Certificate chain only, with an executable selected/capture read trap."""
    original=c.read;calls=[]
    def metadata_read(path,*args,**kwargs):
        path=Path(path)
        assert path.suffix.lower() not in ('.pcap','.pcapng','.parquet','.pt')
        assert path.name not in ('selected.json','summary.json')
        calls.append(path.relative_to(c.ROOT).as_posix())
        return original(path,*args,**kwargs)
    with patch.object(reader,'_INDEX',None),patch.object(c,'read',side_effect=metadata_read):
        index=reader.historical_cache_index()
    counts={side:sum(key[1]==side for key in index) for side in ('post','pre')}
    assert counts=={'post':120,'pre':90}
    return dict(passed=True,metadata_reads=len(calls),certificates=counts,total=len(index),
        selected_numeric_reads=0,raw_capture_reads=0,model_loads=0,training_runs=0)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path);parser.add_argument('--metadata',action='store_true')
    args=parser.parse_args();result=run_synthetic()
    if args.metadata:result['historical_metadata']=run_metadata()
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,ensure_ascii=False,indent=2)
    print(json.dumps(result,ensure_ascii=False))
