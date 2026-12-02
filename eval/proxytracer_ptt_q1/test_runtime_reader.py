"""Synthetic source/permission/journal acceptance; no traffic, Torch or models."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import time
import sys
import subprocess
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from eval.proxytracer_ptt_full import common as c
from . import runtime,reader


class FakeClock:
    def __init__(self):self.events=[]
    def guard(self):pass
    def event(self,operation,**fields):self.events.append(dict(operation=operation,**fields))
    def progress(self,*args,**kwargs):pass


def _book():
    rows=[dict(session_id=f'toy-c{n:02d}-r{r}',repetition=r,content_id=f'c{n:02d}',
               protocol='vless',domain='d'+str(n//6),url='u'+str(n),start_ns=100,end_ns=200)
          for n in range(30) for r in (1,2,3,4)]
    train=[r['session_id'] for r in rows if r['repetition']!=1]
    test=[r['session_id'] for r in rows if r['repetition']==1]
    scopes=[dict(id=f'S1-{task}-vless-1',deployment='vless',fold=1,task=task,stage='S1',
                 train=train,test=test,inner_repeats=[2,3,4],label='domain' if task=='DOM' else 'url',
                 classes=['d'+str(i) for i in range(5)] if task=='DOM' else ['u'+str(i) for i in range(30)])
            for task in ('DOM','URL')]
    return dict(visits=rows,scopes=scopes,captures={r['session_id']:dict(post=dict(path='synthetic/not-opened.pcap',sha256='0'*64,bytes=0)) for r in rows})


def _reject(fn):
    try:fn()
    except (RuntimeError,ValueError,TypeError,KeyError):return True
    raise AssertionError('illegal source/side/split was accepted')


def run():
    home=runtime.OUT/'synthetic'/('runtime-reader-'+uuid4().hex)
    cases=[]
    # Reproduce a fresh package entry point without src in sys.path; only
    # import code is exercised, not raw captures, model tensors or training.
    startup=subprocess.run([sys.executable,'-c',
        "import sys,json; from pathlib import Path; from eval.proxytracer_ptt_q1 import runtime; "
        "sys.path[:]=[p for p in sys.path if p and Path(p).resolve()!=runtime.ROOT/'src']; "
        "v=runtime._bind_analysis_source(); "
        "from eval.proxytracer_ptt_q1.reader import _compatibility; _compatibility(); "
        "print(json.dumps(v))"],cwd=c.ROOT,capture_output=True,text=True,timeout=20)
    assert startup.returncode==0,startup.stderr
    cases.append('fresh_entry_binds_src_before_extractor_import')
    with patch.dict(sys.modules,{'proxy_analysis':SimpleNamespace(__file__=str(c.ROOT/'foreign/proxy_analysis.py'))}):
        assert _reject(runtime._bind_analysis_source)
    cases.append('foreign_loaded_package_rejected')
    reference={'path':(runtime.OUT/'control/resource-contract.json').relative_to(c.ROOT).as_posix(),'sha256':'0'*64}
    with patch.object(c,'OUT',runtime.OLD),patch.object(c,'Clock'),patch.object(runtime,'_RESOURCE_REF',None), \
         patch.object(runtime,'_read_ref',return_value=dict(runtime.REQUIRED_RESOURCE)), \
         patch.object(c,'read',return_value={'activity_seconds':6045}), \
         patch.object(runtime,'_bind_analysis_source') as binding,patch.object(runtime,'QClock') as clock_factory:
        assert runtime.activate(reference) is clock_factory.return_value
        binding.assert_called_once()
    cases.append('activate_calls_source_binding_before_QClock')
    with patch.object(c,'OUT',home),patch.object(reader,'OUT',home),patch.object(runtime,'OUT',home):
        book=_book();clock=FakeClock();row=next(r for r in book['visits'] if r['repetition']==3)
        source=home/'source'
        selected=c.put(source/'selected.json',dict(session_id=row['session_id'],side='post',records=[
            dict(ordinal=1,timestamp_ns=110,conn_key='toy',direction=1,is_original_W_member=True,
                 values={'ip.proto':6,'ip.len':80})]))
        summary=c.put(source/'summary.json',dict(passed=True))
        compat={'synthetic_contract':True}
        certificate=dict(passed=True,side='post',session_id=row['session_id'],input=book['captures'][row['session_id']]['post'],
                         window=[100,200],compatibility=compat,files=dict(selected=selected,summary=summary),
                         selected_packets=1,connections=1)
        complete=c.put(source/'complete.json',certificate)
        index={row['session_id']:dict(certificate=certificate,complete_ref=complete,authority=dict(kind='synthetic_only'))}
        with patch.object(reader,'_compatibility',return_value=compat),patch.object(reader,'old_cache_index',return_value=index):
            r=reader.QReader(book,'S1-DOM-vless-1',2,'Full-SUP',clock)
            out=r.get(row,'post');assert out['records'][0]['values']=={'ip.proto':6,'ip.len':80};cases.append('exact_source_bridge')
            r2=reader.QReader(book,'S1-DOM-vless-1',2,'Full-SUP',clock)
            assert r2.get(row,'post')==out;cases.append('persistent_bridge_reauthenticated')
            assert _reject(lambda:r.get(row,'pre'));cases.append('pre_denied_before_memory_hit')
            val=next(x for x in book['visits'] if x['repetition']==2)
            test=next(x for x in book['visits'] if x['repetition']==1)
            assert _reject(lambda:r.get(val,'post',split='train'));cases.append('validation_not_training')
            assert _reject(lambda:r.get(test,'post',split='test'));cases.append('unsealed_test_denied')
            r.capability=replace(r.capability,models_sealed=True)
            assert _reject(lambda:r.get(test,'post',split='test'));cases.append('boolean_seal_does_not_open_new_capture')
            assert _reject(lambda:reader.QReader(book,'S1-DOM-shadowsocks-1',2,'Full-SUP',clock));cases.append('wrong_scope_denied')
            assert _reject(lambda:reader.QReader(book,'S1-DOM-vless-1',2,'Full-P',clock));cases.append('dual_side_arm_denied')
            assert _reject(lambda:r._check(row,dict(certificate,passed=False),{'passed':True}));cases.append('failed_quality_denied')
            certpath=home/'cache'/row['session_id']/'post/complete.json'
            actual=c.read(certpath);actual['window']=[100,201];c.put(certpath,actual,replace=True)
            r3=reader.QReader(book,'S1-DOM-vless-1',2,'Full-SUP',clock)
            assert _reject(lambda:r3.get(row,'post'));cases.append('materialized_certificate_tamper_denied')

            # Actual JSON PipelineState objects, synthetic opaque artifacts;
            # no Torch forward, real traffic, or test labels are consumed.
            from eval.proxytracer_ptt_full.pipeline import PipelineState
            model=c.put(home/'fake-model.json',{'synthetic':True})
            def state(task,sealed):
                value=PipelineState.create(home/('pipeline-'+task),dict(scope_id=f'S1-{task}-vless-1'),
                        {'toy':'a'*64},['toy'])
                if sealed:
                    value.register_model('toy','a'*64,model);value.seal_models()
                return value
            domstate=state('DOM',True);urlstate=state('URL',False)
            d=reader.QReader(book,'S1-DOM-vless-1',None,'Full-SUP',clock)
            u=reader.QReader(book,'S1-URL-vless-1',None,'Full-SUP',clock)
            assert _reject(lambda:u.authorize_test(domstate));cases.append('other_role_seal_does_not_authorize_current_test')
            assert _reject(lambda:u.authorize_test(urlstate));cases.append('incomplete_current_models_denied')
            d.authorize_test(domstate)
            def fake_extract(book_arg,row_arg,side,cap,clk,**kwargs):
                assert row_arg['session_id']==test['session_id'] and side=='post' and kwargs['split']=='test'
                folder=home/'cache'/test['session_id']/'post'
                packet=dict(session_id=test['session_id'],side='post',records=[dict(values={'ip.len':100})])
                cert=dict(passed=True,side='post',session_id=test['session_id'],input=book['captures'][test['session_id']]['post'],
                    window=[100,200],compatibility=compat,files=dict(selected=c.put(folder/'selected.json',packet),
                    summary=c.put(folder/'summary.json',{'passed':True})),selected_packets=1,connections=1)
                c.put(folder/'complete.json',cert)
                return packet,cert
            with patch.object(reader.cache,'extract_authorized',side_effect=fake_extract) as extract:
                packet=d.get(test,'post',split='test');assert extract.call_count==1
                assert _reject(lambda:u.get(test,'post',split='test'));cases.append('cached_other_role_test_still_blocked')
                urlstate.register_model('toy','a'*64,model);urlstate.seal_models();u.authorize_test(urlstate)
                assert u.get(test,'post',split='test')==packet and extract.call_count==1
                cases.append('sealed_URL_reuses_DOM_certified_raw_post_without_reextraction')
                assert _reject(lambda:u.get(test,'post',split='train'));cases.append('test_cache_never_becomes_training')

        q=runtime.QClock.__new__(runtime.QClock)
        q.resource_ref={'path':'synthetic','sha256':'0'*64};q.stage='engineering';q.module='DOM';q.module_start=0
        q.closing=False;q.hard=21600;q.reserve=900;q.anchor=time.monotonic();q.initial=0
        q.events=[];q.event_refs=[];q.progress_count=0
        q.event('toy_event',session_id='synthetic')
        q.progress('toy-step',loss=2.0);q.progress('toy-step',loss=1.0)
        assert len(list((home/'journals/progress').glob('*.json')))==2
        assert c.read(home/'journals/progress/0000001.json')['loss']==2.0
        assert c.read(home/'journals/progress/0000002.json')['loss']==1.0
        cases.append('immutable_loss_curve_segments')
        assert len(c.read(home/'control/access-events.json'))==1;cases.append('single_writer_access_readback')
        q.initial=3601
        try:q.guard_engineering()
        except TimeoutError:cases.append('engineering_limit_enforced')
        else:raise AssertionError('engineering budget bypass')
        q.stage='business';q.guard();cases.append('business_does_not_reset_activity')
        q.module=None;q.initial=21000
        try:q.guard()
        except TimeoutError:cases.append('hard_cap_reserve_enforced')
        else:raise AssertionError('hard cap reserve bypass')
    return dict(passed=True,cases=cases,tests=len(cases),real_data_read=0,models_loaded=0,
                training_runs=0,root=str(home.relative_to(c.ROOT)))


if __name__=='__main__':
    import argparse,json
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path)
    args=parser.parse_args();result=run()
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2)
    print(json.dumps(result))
