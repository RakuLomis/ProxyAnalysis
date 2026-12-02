"""Post-fit training-only eval diagnostic, never used for model selection."""
import pandas  # noqa: F401
import pyarrow  # noqa: F401
import torch
import numpy as np
from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.evaluation import load_inference
from eval.proxytracer_ptt_full.full_model import canonical_batch
from eval.proxytracer_ptt_full.aggregation import packet_visit_weights
from .reader import PairedReader
from .scoring import _rows_metrics


def training_metrics(book,scope,complete_ref,closeout_ref,expected_context,clock,home):
    complete=c.read(c.ROOT/complete_ref['path'],complete_ref['sha256'])
    chosen=next(iter(complete['snapshots'].values()))
    loaded=load_inference(complete_ref,chosen,expected_context,clock.guard,
        expected_classes=scope['classes'],purpose='production',closeout_ref=closeout_ref)
    reader=PairedReader(book,scope['id'],None,'Full-P',clock)
    model=loaded.model;before={n:x.detach().clone() for n,x in model.named_buffers()};rows=[]
    with torch.inference_mode():
        for first in range(0,len(reader.train),30):
            clock.guard();members=reader.train[first:first+30]
            view,ci,cv=reader.batch_rows(members,'post',loaded.codec,split='train')
            coefficients,_,_=packet_visit_weights(ci,cv,len(members));parent=cv[ci]
            output=torch.zeros((len(members),len(scope['classes'])),device='cuda:0')
            for start in range(0,len(ci),2048):
                stop=min(start+2048,len(ci))
                batch=canonical_batch(model,{n:x[start:stop] for n,x in view['field_values'].items()},
                                      view['presence'][start:stop],ssl_mask=None)
                logits=model(batch,return_packet_repr=True)[0]
                c.require(torch.isfinite(logits).all(),'finite training diagnostic output')
                output.index_add_(0,parent[start:stop],logits*coefficients[start:stop,None])
            logits=output.double();prob=logits.softmax(1)
            rows.extend(dict(session_id=m['session_id'],logits=x,probabilities=p)
                for m,x,p in zip(members,logits.cpu().tolist(),prob.cpu().tolist()))
    c.require(all(torch.equal(before[n],x) for n,x in model.named_buffers()),'train eval buffers unchanged')
    byid={r['session_id']:r for r in book['visits']}
    measured=_rows_metrics(rows,scope,byid)
    y=np.asarray(measured.pop('labels'),dtype=int);counts=np.bincount(y,minlength=len(scope['classes']))
    mass=1/(len(scope['classes'])*counts[y])
    logits=np.asarray([r['logits'] for r in rows]);shifted=logits-logits.max(1,keepdims=True)
    logp=shifted-np.log(np.exp(shifted).sum(1,keepdims=True))
    measured['CE_class_equal']=float(-mass@logp[np.arange(len(y)),y])
    result=dict(passed=True,scope=scope['id'],rows=len(rows),metrics=measured,
        complete=complete_ref,closeout=closeout_ref,identity_sha256=c.digest(expected_context),
        split='registered final training post',used_for_selection=False,weights_unchanged=True,
        buffers_unchanged=True,pre_reads=0,validation_or_test_reads=0,activity_seconds=clock.activity())
    path=home/'evaluation/train-diagnostic.json'
    if c.fs(path).exists():
        old=c.read(path)
        c.require(all(old[k]==result[k] for k in result if k not in ('activity_seconds','metrics')),'same trusted training diagnostic source')
        for k in ('macro_F1','accuracy','CE','Brier','CE_class_equal'):
            c.require(np.isclose(old['metrics'][k],result['metrics'][k],atol=1e-4,rtol=1e-4),'replayed train metric')
        c.require(old['metrics']['confusion']==result['metrics']['confusion'],'same training predictions')
        reference=c.desc(path);result=old
        clock.event('training_diagnostic_independent_replay',artifact=reference,complete=complete_ref)
    else:reference=c.put(path,result)
    return dict(result,reference=reference)
