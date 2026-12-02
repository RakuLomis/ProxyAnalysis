"""Finite BN1 synthetic and legal-train engineering acceptance.

``run_engineering`` is called only by the authorized BN1 coordinator.  Its real
updates are disposable engineering copies, never P3 candidates.  No pre,
outer-test, STAT178, historical model or capture is opened here.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from time import perf_counter
import gc

import pandas  # noqa: F401 -- required native import order
import pyarrow  # noqa: F401
import torch

from eval.proxytracer_ptt_full import common as c, field_codec, graphs
from eval.proxytracer_ptt_full.contract import FIELDS, ENUMS
from eval.proxytracer_ptt_full.full_model import LatentTransport
from eval.proxytracer_ptt_full.pipeline import _checked
from eval.proxytracer_ptt_full.schedules import stage_b_schedule
from eval.proxytracer_ptt_full.test_training import compare_step as compare_A
from eval.proxytracer_ptt_q3.model import build_visit_model, forward_visits
from eval.proxytracer_ptt_q3.test_visit_training import compare_step as compare_B
from eval.proxytracer_ptt_q3.trainer import train_step_visit
from eval.proxytracer_stage1.splits import weights
from .reader import BN1Reader, OUT
from . import normalization as norm


ATOL=RTOL=1e-4


def _close(left,right):
    torch.testing.assert_close(left,right,atol=ATOL,rtol=RTOL)


def _buffers(model):
    return {name:value.detach().clone() for name,value in model.named_buffers()}


def _unchanged_buffers(model,before):
    current=dict(model.named_buffers())
    c.require(current.keys()==before.keys() and all(torch.equal(current[k],v) for k,v in before.items()),
              'fixed BN buffers never update during engineering')


def _synthetic_fixture(home,clock):
    """Full original 29-field configuration; six synthetic parents, 12 packets."""
    packages={}
    for parent in range(6):
        sid=f'bn1-synthetic-parent-{parent}'
        records=[]
        for packet in range(2):
            ordinal=2*parent+packet
            value={field:(ENUMS[field][ordinal%len(ENUMS[field])] if field in ENUMS
                          else 32+index+ordinal*(index%5+1)) for index,field in enumerate(FIELDS)}
            value['ip.proto']=6  # all synthetic TCP/TLS fields are naturally legal
            value['tls.handshake.comp_method']=0
            # Missing fields inside an active expert become actual encoded 0;
            # presence remains based on other observed fields, never value==0.
            if ordinal%3==0:value.pop('tcp.urgent_pointer')
            if ordinal%4==0:value.pop('tls.handshake.sig_hash_alg_len')
            records.append(dict(ordinal=ordinal,timestamp_ns=ordinal,conn_key=f'c{parent}',
                direction=1 if packet==0 else -1,is_original_W_member=True,values=value))
        packages[sid]=dict(session_id=sid,side='post',records=records)
    ids=list(packages);codec=field_codec.fit(packages,ids)
    cfg,vocab=field_codec.write_model_files(codec,home/'config')
    batches=[]
    for sid in ids:
        values,presence,observed=field_codec.transform(packages[sid]['records'],codec)
        batches.append((sid,dict(field_values=values,presence=presence,observed=observed)))
    stats=norm.statistics_from_encoded_batches(batches,codec,ids,clock)
    view=dict(field_values={field:torch.cat([v['field_values'][field] for _,v in batches]) for field in FIELDS},
        presence=torch.cat([v['presence'] for _,v in batches]),observed=torch.cat([v['observed'] for _,v in batches]))
    model=build_visit_model(cfg,vocab,graphs.build_graphs(),5)
    norm.apply_fixed_statistics(model,stats)
    return model,view,stats


def run_synthetic(home,clock):
    clock.guard();torch.manual_seed(2026111507);torch.cuda.manual_seed_all(2026111507)
    model,view,stats=_synthetic_fixture(Path(home),clock)
    registry=norm.batchnorm_registry(model)
    c.require(registry['unique_BN']==17 and registry['affine_scalars']==34,
              'original full seventeen-field BN architecture')
    ci=torch.arange(12,device='cuda:0')//2;cv=torch.arange(6,device='cuda:0')
    views=[]
    for index in range(4):
        mask={field:((torch.arange(12,device='cuda:0')+j+index)%11==0)
              & view['observed'][:,j] for j,field in enumerate(FIELDS)}
        views.append(dict(view,ssl_mask=mask))
    before=_buffers(model)
    transport=LatentTransport().cuda()
    A=compare_A(model,transport,views,ci,cv,'Full-P','A',microbatch=4)
    _unchanged_buffers(model,before)
    y=torch.tensor([0,1,2,3,4,0],device='cuda:0')
    mass=torch.full((6,),1/6,device='cuda:0')
    B=compare_B(model,view,ci,cv,y,mass,microbatch=4)
    _unchanged_buffers(model,before)

    fields,_=norm._registry_objects(model)
    affine_before={field:(module.weight.detach().clone(),module.bias.detach().clone()) for field,module in fields.items()}
    optimizer=torch.optim.AdamW(model.parameters(),lr=.00015,weight_decay=.0001)
    parameter_ids={id(p) for group in optimizer.param_groups for p in group['params']}
    c.require(all(id(module.weight) in parameter_ids and id(module.bias) in parameter_ids for module in fields.values()),
              'all thirty-four BN affines remain in optimizer')
    update=train_step_visit(model,view,ci,cv,6,y,mass,optimizer,microbatch=4,execution='two_pass')
    rows={}
    for field,module in fields.items():
        c.require(module.weight.grad is not None and module.bias.grad is not None
                  and torch.isfinite(module.weight.grad).all() and torch.isfinite(module.bias.grad).all(),
                  'active synthetic BN affine receives finite gradients: '+field)
        rows[field]=dict(weight_grad=float(module.weight.grad.abs().max()),bias_grad=float(module.bias.grad.abs().max()),
            weight_updated=not torch.equal(module.weight,affine_before[field][0]),
            bias_updated=not torch.equal(module.bias,affine_before[field][1]))
    c.require(any(r['weight_updated'] or r['bias_updated'] for r in rows.values()),'fixed statistics retain learned affine updates')
    _unchanged_buffers(model,before);norm.validate_fixed_statistics(model,stats)
    result=dict(passed=True,synthetic_only=True,fields=29,unique_BN=17,parents=6,packets=12,
        A_four_view_replay=A,B_visit_replay=B,affine_updates=rows,all_buffers_unchanged=True,
        original_atol=ATOL,original_rtol=RTOL,real_pre_reads=0,real_test_reads=0)
    result['complete']=c.put(Path(home)/'complete.json',result)
    del model,transport,optimizer;gc.collect();torch.cuda.empty_cache();clock.guard()
    return result


def _subset_statistics(reader,rows,codec,clock):
    # Numeric inputs use the actual original 60-parent codec.  Only the
    # accumulator's member certificate is narrowed to the 30 audited parents.
    ids=[row['session_id'] for row in rows]
    member_codec=deepcopy(codec);member_codec['train_post_ids']=sorted(ids)
    accumulator=norm.PopulationStatistics(ids,member_codec)
    for row in rows:
        clock.guard();view,_,_=reader.batch_rows([row],'post',codec,split='train')
        accumulator.update(row['session_id'],view)
    record=accumulator.record()
    record['actual_encoding_codec_sha256']=c.digest(codec)
    return record


def run_engineering(book,clock,home):
    """Full acceptance and at most three steady B30 engineering updates."""
    home=Path(home)
    c.require(c.OUT==OUT and home.absolute().is_relative_to(OUT),'BN1 engineering owns its independent namespace')
    c.require(torch.cuda.is_available(),'CUDA required, no CPU fallback')
    torch.set_num_threads(1);torch.backends.cuda.matmul.allow_tf32=False
    started=perf_counter();clock.guard()
    synthetic=run_synthetic(home/'synthetic',clock)
    reader=BN1Reader(book,'S1-DOM-vless-1',2,'Full-SUP',clock)
    prepared=perf_counter();codec=reader.prepare_raw(False)
    cfg,vocab=field_codec.write_model_files(codec,home/'real/config')
    stats=norm.compute_statistics(reader,codec,clock)
    codec_ref=c.put(home/'real/codec.json',codec)
    stats_ref=c.put(home/'real/statistics.json',stats)
    raw_refs=reader.training_post_refs(codec)
    preparation_seconds=perf_counter()-prepared

    batch=stage_b_schedule(reader.train,20261112+410000,1)[0]
    rows=[reader.train[i] for i in batch['indices']]
    view,ci,cv=reader.batch(batch['indices'],'post',codec)
    expected=_subset_statistics(reader,rows,codec,clock)
    all_labels,all_mass=weights(reader.train,reader.scope['classes'],reader.scope['label'])
    indices=torch.tensor(batch['indices'],device='cuda:0')
    labels=torch.tensor(all_labels,device='cuda:0',dtype=torch.long)[indices]
    mass=torch.tensor(all_mass,device='cuda:0',dtype=torch.float32)[indices]*batch['mass_multiplier']
    torch.manual_seed(2026111508);torch.cuda.manual_seed_all(2026111508)
    model=build_visit_model(cfg,vocab,graphs.build_graphs(),5)
    norm.apply_fixed_statistics(model,stats)
    buffers=_buffers(model);model.eval()
    with torch.inference_mode(),norm.BatchNormInputAudit(model) as audit:
        baseline=forward_visits(model,view,ci,cv,len(rows),microbatch=2048,guard=clock.guard)
    hook=audit.verify(expected,atol=ATOL,rtol=RTOL)
    _unchanged_buffers(model,buffers)
    torch.cuda.reset_peak_memory_stats()
    equivalence=compare_B(model,view,ci,cv,labels,mass,microbatch=2048)
    peak=torch.cuda.max_memory_allocated();_unchanged_buffers(model,buffers)

    # These three updates are explicitly engineering-only and discarded.
    optimizer=torch.optim.AdamW(model.parameters(),lr=.00015,weight_decay=.0001)
    fields,_=norm._registry_objects(model)
    original_affines={name:(m.weight.detach().clone(),m.bias.detach().clone()) for name,m in fields.items()}
    timings=[];step_records=[]
    for step in range(3):
        clock.guard();torch.cuda.synchronize();tick=perf_counter()
        result=train_step_visit(model,view,ci,cv,len(rows),labels,mass,optimizer,
                               microbatch=2048,execution='two_pass')
        torch.cuda.synchronize();timings.append(perf_counter()-tick)
        _unchanged_buffers(model,buffers);norm.validate_fixed_statistics(model,stats)
        step_records.append(dict(step=step+1,seconds=timings[-1],loss=result['loss'],
                                 audit=result['audit']))
    affine={}
    for field,module in fields.items():
        supported=expected['fields'][field]['N']>0
        c.require(not supported or (module.weight.grad is not None and module.bias.grad is not None),
                  'actual active field affine retains gradient: '+field)
        affine[field]=dict(active_B30_rows=expected['fields'][field]['N'],
            weight_has_gradient=module.weight.grad is not None,bias_has_gradient=module.bias.grad is not None,
            weight_updated=not torch.equal(module.weight,original_affines[field][0]),
            bias_updated=not torch.equal(module.bias,original_affines[field][1]))
    c.require(any(row['weight_updated'] or row['bias_updated'] for row in affine.values()),
              'real engineering step updates at least one BN affine')

    model.eval();partitions={}
    with torch.inference_mode():
        reference=forward_visits(model,view,ci,cv,len(rows),microbatch=2048,guard=clock.guard)
        for partition in (1024,2048,4096):
            current=forward_visits(model,view,ci,cv,len(rows),microbatch=partition,guard=clock.guard)
            _close(reference[0],current[0]);_close(reference[1],current[1])
            partitions[str(partition)]=dict(logits_max_abs=float((reference[0]-current[0]).abs().max()),
                representation_max_abs=float((reference[1]-current[1]).abs().max()))
        reverse_view,reverse_ci,reverse_cv=reader.batch_rows(list(reversed(rows)),'post',codec,split='train')
        reverse=forward_visits(model,reverse_view,reverse_ci,reverse_cv,len(rows),microbatch=2048,guard=clock.guard)
        _close(reference[0],reverse[0].flip(0));_close(reference[1],reverse[1].flip(0))
        reverse_error=float((reference[0]-reverse[0].flip(0)).abs().max())
    _unchanged_buffers(model,buffers)

    snapshot=home/'real/engineering-only.pt';c.fs(snapshot.parent).mkdir(parents=True,exist_ok=True)
    torch.save(dict(schema='BN1-engineering-only-v1',statistics=stats,state_dict=model.state_dict()),c.fs(snapshot))
    snapshot_ref=c.desc(snapshot);_checked(snapshot_ref,clock.guard)
    saved=torch.load(c.fs(snapshot),map_location='cuda:0',weights_only=False)
    reload_model=build_visit_model(cfg,vocab,graphs.build_graphs(),5)
    norm.apply_fixed_statistics(reload_model,saved['statistics'])
    reload_model.load_state_dict(saved['state_dict'],strict=True)
    reload_acceptance=norm.validate_fixed_statistics(reload_model,stats)
    reload_model.eval()
    with torch.inference_mode():
        replay=forward_visits(reload_model,view,ci,cv,len(rows),microbatch=2048,guard=clock.guard)
    _close(reference[0],replay[0]);_close(reference[1],replay[1])
    ordinary=build_visit_model(cfg,vocab,graphs.build_graphs(),5)
    ordinary.load_state_dict(saved['state_dict'],strict=True)
    try:norm.validate_fixed_statistics(ordinary,stats)
    except ValueError:ordinary_rejected=True
    else:raise AssertionError('ordinary BN checkpoint loading silently accepted fixed statistics')
    _unchanged_buffers(model,buffers)

    result=dict(passed=True,stage='BN1-engineering-complete',scope_id=reader.scope['id'],inner_repeat=2,
        legal_training_post_visits=len(reader.train),real_B_visits=len(rows),codec=codec_ref,statistics=stats_ref,
        raw_training_post_refs=raw_refs,synthetic=synthetic['complete'],actual_input_hook=hook,
        retained_two_pass=equivalence,affine_updates=affine,all_fixed_buffers_unchanged=True,
        partition_invariance=partitions,visit_reordering_logits_max_abs=reverse_error,
        checkpoint=snapshot_ref,checkpoint_reload=reload_acceptance,ordinary_BN_rejected=ordinary_rejected,
        engineering_updates=3,production_initializations=0,production_candidates=0,
        pre_numeric_reads=0,outer_test_numeric_reads=0,STAT178_reads=0,
        timing=dict(preparation_seconds=preparation_seconds,steady_B30_seconds=timings,
                    max_steady_B30_seconds=max(timings),steps=step_records,total_seconds=perf_counter()-started),
        peak_allocated_bytes=peak,atol=ATOL,rtol=RTOL,activity_seconds=clock.activity())
    reference=c.put(home/'complete.json',result)
    del model,reload_model,ordinary,optimizer,reader;gc.collect();torch.cuda.empty_cache();clock.guard()
    return reference
