"""Artificial-only execution test of the full transfer content boundary."""
import os
os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG',':4096:8')
import pandas as pd
import pyarrow
import torch
import hashlib,json,time,types,uuid
from io import BytesIO
import common as c
import transfer_analysis as ta


def run():
    started=time.perf_counter();torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False
    receipt=ta.engineering()
    original=dict(OUT=c.OUT,asset_reader=ta.asset_reader,kernel=ta.kernel,disk_guard=ta.disk_guard,guard=c.guard)
    c.OUT=c.ROOT/'outputs/kernel-transfer-analysis-kta1/synthetic-transfer-tests'/uuid.uuid4().hex
    def guard():
        if time.perf_counter()-started>30:raise TimeoutError('30-second artificial-only transfer boundary test')
    c.guard=guard
    atomic=[f'{name}_{d}' for name in ('W','P','U','E','R_unique','R_packet') for d in ('up','down')]
    pos=['Z167-POS_x%03d'%i for i in range(167)];calls=[]
    def frame(visits,protocols):
        rows=[]
        for visit,proto in zip(visits,protocols):
            for j in range(2):rows.append(dict(content_token='fakecontent',local_visit=visit,protocol=proto,
                **{name:10+j for name in atomic}))
        return pd.DataFrame(rows)
    target=frame(['t'+str(i) for i in range(4)],['t']*4)
    source=frame([p+str(i) for p in ('s0','s1') for i in range(4)],[p for p in ('s0','s1') for _ in range(4)])
    def target_atomic(role,kind,contents,side='both',purpose='',barrier=None):
        if side=='post':
            c.verify_receipt(c.ROOT/barrier['path']);calls.append(dict(kind=kind,truth_after_commit=True))
        return target.copy()
    def post(role,name,contents,purpose='',barrier=None):
        c.verify_receipt(c.ROOT/barrier['path']);calls.append(dict(truth_after_commit=True,bag=True))
        return pd.DataFrame([{name:float(j+i) for j,name in enumerate(pos)} for i in range(4)])
    reader=types.SimpleNamespace(ATOMIC=atomic,POS=pos,target_atomic=target_atomic,
        source_atomic=lambda *a,**k:source.copy(),post_visits=post)
    def inputs(frame,context=True):
        value=torch.tensor(frame[atomic].to_numpy(dtype='float64'),device='cuda')
        return torch.cat([value[:,:10],value[:,:3]],1)
    def summary(a):
        return a.mean(1).repeat(1,14)[:,:167],dict(passed=True)
    legacy=dict(codec=types.SimpleNamespace(encode=lambda x:x,decode=lambda x:(x,dict(passed=True))),
        center=types.SimpleNamespace(inputs=inputs),gpu_representation=types.SimpleNamespace(summarize_views=summary))
    def generate(prepared,q,variant,M,purpose,key,**kw):
        value=torch.tensor(q[atomic].to_numpy(dtype='float64'),device='cuda')
        a=value[None].expand(M,-1,-1).clone()
        detail=dict(latent=a.clone(),atomic=a,predicted=value,delta=torch.zeros_like(value))
        return a,dict(passed=True,kind=prepared['kind'],variant=variant),detail
    def bundle(prepared,q,M,purpose,key,**kw):
        return {v:generate(prepared,q,v,M,purpose,key,**kw) for v in ta.VARIANTS[:4]}
    ta.asset_reader=reader;ta.kernel=types.SimpleNamespace(generate=generate,generate_bundle=bundle)
    ta.disk_guard=lambda n=0:dict(passed=True,synthetic_no_physical_space_decision=True)
    def save(path,value):
        b=BytesIO();torch.save(value,b);c.atomic(path,b.getvalue())
    trainer=types.SimpleNamespace(save=save)
    model=dict(mean=torch.zeros(13,device='cuda',dtype=torch.float64),scale=torch.ones(13,device='cuda',dtype=torch.float64),
        zscale=torch.ones(12,device='cuda',dtype=torch.float64))
    prepared={k:dict(kind=k,pool=dict(full_model=model)) for k in ('P','G')}
    state=dict(weight=torch.zeros((6,167),device='cuda',dtype=torch.float64),bias=torch.zeros(6,device='cuda',dtype=torch.float64),
        mu=torch.zeros(167,device='cuda',dtype=torch.float64),scale=torch.ones(167,device='cuda',dtype=torch.float64))
    probe=dict(state=state,scope_audit=dict(passed=True,whole_source_content_excluded=True,target_business_excluded=True))
    role=dict(id='source/synthetic',target='t',sources=['s0','s1'],missing=[4,5])
    head=dict(id='source/synthetic/mix0',family='MIX',train_contents=['artificial-only'],held_contents=['fakecontent'])
    try:
        result=ta._content(dict(content_labels={'fakecontent':0}),role,head,'fakecontent',prepared,
            {k:target for k in ('P','G')},probe,dict(synthetic=True),legacy,trainer,'synthetic-science-identity')
        c.verify_receipt(c.ROOT/result['complete_path'])
        value=c.read(c.ROOT/result['results_path'])
        c.require(len(value['per_parent'])==84 and len(value['records'])==14,'all T4/S8 and seven output rows')
        c.require(len(calls)==3 and all(v['truth_after_commit'] for v in calls),'all real-side mock reads follow prediction commit')
        c.require(all((r['connection'] is not None)==(r['path']=='T' and r['variant'] in ta.P_VARIANTS)
            for r in value['per_parent']),'no source or anonymous connection pairing')
        c.require(all(r['M']==64 for r in value['per_parent']),'M64 remains per conditional parent')
        c.require(all(r['encoded_parent_mean_bag']['not_a_connection_conditional_law']
            and r['encoded_parent_mean_bag']['M_per_parent']==64 for r in value['per_parent']),
            'all S/T and P/G rows retain nonpaired encoded visit-mean bag scores')
        c.require(value['prediction_SHA_unchanged_after_truth'],'committed prediction hash verified after truth')
        result2=ta._content(dict(content_labels={'fakecontent':0}),role,head,'fakecontent',prepared,
            {k:target for k in ('P','G')},probe,dict(synthetic=True),legacy,trainer,'synthetic-science-identity')
        c.require(result2['reused_current'] is True and len(calls)==3,'complete synthetic content reused without new truth/scoring')
        receipt.update(content_fixture_passed=True,synthetic_content_rows=84,synthetic_content_cells=14,
            forecast_before_truth=True,post_truth_SHA_check=True,complete_content_readback=True,
            resumed_complete_content_no_rescore=True,source_and_G_pairing_forbidden=True,
            actual_data_reads=0,new_real_training=0,new_real_inference=0,seconds=time.perf_counter()-started,
            fixture=c.descriptor(c.ROOT/result['complete_path']))
        c.immutable(c.OUT/'engineering-complete.json',receipt)
        return receipt
    finally:
        c.OUT=original['OUT'];c.guard=original['guard'];ta.asset_reader=original['asset_reader']
        ta.kernel=original['kernel'];ta.disk_guard=original['disk_guard']


if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False))
