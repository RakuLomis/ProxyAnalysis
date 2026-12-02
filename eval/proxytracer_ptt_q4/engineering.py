"""Same-partition retained/replayed acceptance on legal training observations."""
from copy import deepcopy
from io import BytesIO
from time import perf_counter

import pandas  # noqa: F401
import pyarrow.parquet as pq
import numpy as np
import torch

from eval.proxytracer_ptt_full import common as c,field_codec,graphs
from eval.proxytracer_ptt_full.trainer import _snapshot_rng,_restore_rng
from eval.proxytracer_ptt_full.schedules import stage_b_schedule
from eval.proxytracer_stage1.splits import weights
from eval.proxytracer_baseline import features
from .runtime import ROOT,OUT
from .reader import Q4Reader
from .model import build_fusion_model,build_fusion_transport
from .trainer import train_step_fusion
from .fit import views


def compare(model,transport,vv,ci,cv,y,mass,codes,phase,clock):
    device=next(model.parameters()).device
    left,right=deepcopy(model),deepcopy(model)
    lt,rt=deepcopy(transport),deepcopy(transport)
    if phase=='A':
        for m in (left,right):m.aggregator.requires_grad_(False);m.stat_direct.requires_grad_(False)
    lp=list(left.parameters())+(list(lt.parameters()) if phase=='A' else [])
    rp=list(right.parameters())+(list(rt.parameters()) if phase=='A' else [])
    lo=torch.optim.AdamW(lp,lr=3e-4,weight_decay=1e-4)
    ro=torch.optim.AdamW(rp,lr=3e-4,weight_decay=1e-4)
    calls=dict(left_stat=0,right_stat=0,left_head=0,right_head=0);hooks=[]
    for key,module in [('left_stat',left.stat_encoder),('right_stat',right.stat_encoder),
                       ('left_head',left.aggregator),('right_head',right.aggregator)]:
        def hook(_a,_b,_c,key=key):calls[key]+=1
        hooks.append(module.register_forward_hook(hook))
    before=_snapshot_rng(device)
    kwargs=dict(views=vv,connection_index=ci,connection_to_visit=cv,n_visits=len(y),
        url_codes=codes,ssl_mass=mass,y=y,ce_mass=mass,arm='Full-P' if phase=='A' else 'Full-SUP',
        phase=phase,microbatch=2048,guard=clock.guard)
    a=train_step_fusion(left,lt,optimizer=lo,execution='retain',**kwargs)
    expected=_snapshot_rng(device);_restore_rng(before,device)
    b=train_step_fusion(right,rt,optimizer=ro,execution='two_pass',**kwargs)
    c.require(all(torch.equal(x,z) for x,z in zip(expected,_snapshot_rng(device))),'real exact replay RNG')
    for h in hooks:h.remove()
    gradient=parameter=0.
    for lm,rm in ((left,right),(lt,rt)):
        for (name,p),(other,q) in zip(lm.named_parameters(),rm.named_parameters()):
            c.require(name==other and (p.grad is None)==(q.grad is None),'same real parameter gradient presence')
            if p.grad is not None:
                torch.testing.assert_close(p.grad,q.grad,atol=1e-4,rtol=1e-4)
                gradient=max(gradient,float((p.grad-q.grad).abs().max()))
            torch.testing.assert_close(p,q,atol=1e-4,rtol=1e-4)
            parameter=max(parameter,float((p-q).abs().max()))
        for (name,p),(other,q) in zip(lm.named_buffers(),rm.named_buffers()):
            c.require(name==other,'same BN schema')
            if p.is_floating_point():torch.testing.assert_close(p,q,atol=1e-4,rtol=1e-4)
            else:c.require(torch.equal(p,q),'same real BN counters')
    for key in ('visit_representations','header_representations','visit_logits'):
        for x,z in zip(a[key],b[key]):
            if x is None:c.require(z is None,'A no classifier output')
            else:torch.testing.assert_close(x,z,atol=1e-4,rtol=1e-4)
    c.require(abs(a['loss']-b['loss'])<=1e-5,'same real loss')
    c.require(calls['left_stat']==calls['right_stat']==len(vv) and
              calls['left_head']==calls['right_head']==int(phase=='B'),'one stat/head call per real view')
    for name in ('state',):
        lhs,rhs=lo.state_dict()[name],ro.state_dict()[name]
        c.require(lhs.keys()==rhs.keys(),'same real optimizer state members')
        for index in lhs:
            for k in lhs[index]:torch.testing.assert_close(lhs[index][k],rhs[index][k],atol=1e-4,rtol=1e-4)
    return dict(passed=True,phase=phase,visits=len(y),loss=a['loss'],gradient_max_abs=gradient,
        parameter_max_abs=parameter,calls=calls,retained_seconds=a['audit']['seconds'],
        replay_seconds=b['audit']['seconds'],BN_RNG_optimizer_verified=True,atol=1e-4,rtol=1e-4)


def real_equivalence(clock,book):
    started=perf_counter();reader=Q4Reader(book,'S1-DOM-vless-1',2,'Full-P',clock)
    reader.set_phase('A');codec=reader.prepare_raw(True);scale=reader.fit_stat_scale()
    cfg,vocab=field_codec.write_model_files(codec,OUT/'engineering/real-equivalence/config')
    torch.manual_seed(2026111506);model=build_fusion_model(cfg,vocab,graphs.build_graphs(),5)
    transport=build_fusion_transport(seed=2026111507)
    all_y,all_mass=weights(reader.train,reader.scope['classes'],reader.scope['label'])
    batch=stage_b_schedule(reader.train,20261112+410000,1)[0];idx=batch['indices']
    pick=torch.tensor(idx,device='cuda');y=torch.tensor(all_y,device='cuda')[pick]
    mass=torch.tensor(all_mass,device='cuda',dtype=torch.float32)[pick]*batch['mass_multiplier']
    codes=torch.arange(len(idx),device='cuda')
    vv,ci,cv=views(reader,idx,codec,scale,'B',0,20261112)
    torch.cuda.reset_peak_memory_stats()
    b=compare(model,transport,vv,ci,cv,y,mass,codes,'B',clock)
    contents=sorted({r['content_id'] for r in reader.train})[:3]
    idx=[i for i,r in enumerate(reader.train) if r['content_id'] in contents]
    c.require(len(idx)==6,'three legal URLs by two repeats for bounded A retained acceptance')
    codes=torch.tensor([contents.index(reader.train[i]['content_id']) for i in idx],device='cuda')
    y=torch.tensor([all_y[i] for i in idx],device='cuda');mass=torch.full((6,),1/6,device='cuda')
    vv,ci,cv=views(reader,idx,codec,scale,'A',0,20261112)
    a=compare(model,transport,vv,ci,cv,y,mass,codes,'A',clock)
    cuda_statistics=[]
    for side in ('post','pre'):
        row=reader.train[idx[0]];raw=reader.stats_raw(row,side)
        source=reader._stat_source(row,side)
        payload=c.fs(ROOT/source['path']).read_bytes()
        c.require(c.file_hash(ROOT/source['path'],clock.guard)==source['sha256'],'independent CUDA stat source')
        table=pq.read_table(BytesIO(payload),columns=list(__import__('eval.proxytracer_stage1.post_data',fromlist=['EVENT_COLUMNS']).EVENT_COLUMNS))
        tensors=[torch.as_tensor(x.to_numpy().copy(),device='cuda',dtype=torch.int64) for x in table.columns]
        result=features.from_tensors(*tensors).cpu().numpy()
        np.testing.assert_allclose(raw,result,atol=1e-8,rtol=1e-10)
        cuda_statistics.append(dict(side=side,session_id=row['session_id'],rows=source['rows'],
                                   maximum_abs_error=float(np.max(np.abs(raw-result)))))
    return c.put(OUT/'engineering/real-equivalence/complete.json',dict(passed=True,A=a,B=b,
        CPU_CUDA_STAT178=cuda_statistics,peak_allocated_bytes=torch.cuda.max_memory_allocated(),
        heldout_reads=0,pre_A_only=True,production_endpoint=False,seconds=perf_counter()-started))
