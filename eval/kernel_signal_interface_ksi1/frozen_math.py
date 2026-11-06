"""KSI1 frozen endpoint/material accounting. No readers, fitting or Hessians.

Logit and margin block sums are exact algebraic descriptions, not causal
feature-removal effects. All inputs are caller-certified fixed tensors.
"""
from __future__ import annotations

import time
import torch
import torch.nn.functional as F
import common as c
import convex_head as head
import numerics as n

ARMS = n.ARMS
BLOCKS = n.BLOCKS
PAIRS = (('K11P-K00P', 'K00P', 'K11P'),
         ('K11Pperm-K00P', 'K00P', 'K11Pperm'),
         ('K11P-K11Pperm', 'K11Pperm', 'K11P'))
SLOTS = {'X': slice(0,144), 'A': slice(144,288),
         'N': slice(288,1440), 'T': slice(1440,1488)}


def _meta(pack):
    return dict(passed=True, role_id=pack['role']['id'], new_model_fits=0,
                new_fits=0, new_generation=0, Hessian_evaluations=0,
                implicit_derivatives=0, actual_H_reads=0, query_pre_reads=0,
                target_U_training_numeric_reads=0,
                original_parameters_unchanged=True, original_L2=.0025,
                bias_regularized=False, descriptive_not_causal=True)


def _blocks(g):
    return {**{key:n.norm_info(g[:,:167][:,sl]) for key,sl in BLOCKS.items()},
            'bias': n.norm_info(g[:,167])}


def training(pack, guard=None, *, _synthetic=False):
    """Read-only 3x3 original risk, original-slot and material-gradient ledger."""
    guard = guard or c.guard; started=time.perf_counter(); guard()
    n._quality(pack)
    risks,states=pack['risks'],pack['states']; cross=[]; slots=[]; own_audits=[]
    for model in ARMS:
        guard(); state=states[model]; own=risks[model]
        value,raw,audit=head.audit_details(state,own['x'],own['y'],own['mass'],
                                         n.empty(own['x']),.0025,synthetic=_synthetic)
        c.require(audit['max_gradient']<=1e-5,'frozen own endpoint original gradient gate')
        saved=pack.get('model_metadata',{}).get(model,{}).get('risk_audit',{})
        stored_error=None
        if 'objective' in saved:
            stored_error=abs(float(value)-float(saved['objective']))
            c.require(stored_error<1e-10,'frozen own objective matches original metadata')
        own_audits.append(dict(model=model,**audit,original_metadata_objective_error=stored_error))
        for material in ARMS:
            guard(); d=risks[material]; v,g=n.total(state,d)
            nc,ng=n.data_gradient(state,d['x'][n.N],d['y'][n.N],d['mass'][n.N])
            l2=.0025*state['weight'].square().sum()
            cross.append(dict(model=model,material=material,objective=float(v),
                weighted_data_CE=float(v-l2),L2=float(l2),N_CE=float(nc),
                total_gradient=n.norm_info(g),gradient_blocks=_blocks(g),
                N_gradient=n.norm_info(ng),N_gradient_blocks=_blocks(ng)))
        summed=torch.zeros_like(raw); loss_sum=own['x'].new_zeros(())
        for name,sl in SLOTS.items():
            v,g=n.data_gradient(state,own['x'][sl],own['y'][sl],own['mass'][sl])
            summed+=g; loss_sum+=v
            slots.append(dict(model=model,slot=name,mass=float(own['mass'][sl].sum()),
                CE=float(v),gradient=n.norm_info(g),blocks=_blocks(g)))
        l2=.0025*state['weight'].square().sum(); summed[:,:167]+=.005*state['weight']
        c.require(float((summed-raw).abs().max())<1e-10 and
                  abs(float(loss_sum+l2-value))<1e-10,'original four slots plus original L2 replay')
    changes=[]; state=states['K00P']; base=risks['K00P']
    lc,gc=n.data_gradient(state,base['x'][n.N],base['y'][n.N],base['mass'][n.N])
    _,gc_norm=n.data_gradient(state,base['x'][n.N],base['y'][n.N],base['mass'][n.N]/n.ALPHA)
    for arm in ARMS[1:]:
        guard(); other=risks[arm]
        ln,gn=n.data_gradient(state,other['x'][n.N],other['y'][n.N],other['mass'][n.N])
        _,gn_norm=n.data_gradient(state,other['x'][n.N],other['y'][n.N],other['mass'][n.N]/n.ALPHA)
        delta=gn-gc; err=float((delta-n.ALPHA*(gn_norm-gc_norm)).abs().max())
        c.require(err<1e-12,'original N mass equals normalized N gradient times alpha once')
        changes.append(dict(arm=arm,at_model='K00P',N_mass=n.ALPHA,N_old_CE=float(lc),
            N_new_CE=float(ln),delta_N_CE=float(ln-lc),d=n.norm_info(delta),
            blocks=_blocks(delta),normalized_N_equivalence_error=err,
            normalized_d=n.norm_info(gn_norm-gc_norm)))
    meta=_meta(pack); meta.update(seconds=time.perf_counter()-started,
        training_rows=1488,dimensions=167,N_rows=1152,N_mass=n.ALPHA,
        cross_cells=9,slot_cells=12,source_query_reads=0,
        own_original_gradient_gate=1e-5,objective_gradient_replay_tolerance=1e-10)
    return dict(metadata=meta,passed=True,role_id=meta['role_id'],cross_losses=cross,
                slot_gradients=slots,material_gradient_changes=changes,own_audits=own_audits)


def query(pack, query, guard=None):
    """Exact frozen endpoint differences on source-query post, never derivatives."""
    guard=guard or c.guard; started=time.perf_counter(); guard()
    x,y,is_u=query['x'],query['y'],query['is_U'].bool()
    c.require(x.shape==(24,167) and x.is_cuda and x.dtype==torch.float64 and
              y.shape==is_u.shape==(24,) and int(is_u.sum())==8,'fixed source query24 U8/C16 CUDA64')
    c.require(bool(torch.isfinite(x).all()),'finite source query')
    values={a:n.logits(pack['states'][a],x) for a in ARMS}
    for a,z in values.items():
        c.require(bool(torch.isfinite(z).all()),'finite frozen logits')
        if a in query.get('preserved_logits',{}):
            c.require(float((z-query['preserved_logits'][a]).abs().max())<1e-10,'frozen preserved logits replay '+a)
    identities=query.get('identity',[{} for _ in range(24)])
    c.require(len(identities)==24,'exact query identity bridge length')
    true=y[:,None]; rows=[]; summaries=[]; param=[]; maxerror=0.
    for name,ref,alt in PAIRS:
        guard(); sr,sa=pack['states'][ref],pack['states'][alt]; zr,za=values[ref],values[alt]
        dw,db=sa['weight']-sr['weight'],sa['bias']-sr['bias']
        block_z={key:x[:,sl]@dw[:,sl].T for key,sl in BLOCKS.items()}
        block_z['bias']=db[None,:].expand(24,-1)
        dz=za-zr; exact=sum(block_z.values()); err=float((exact-dz).abs().max())
        c.require(err<1e-10,'exact endpoint logits block sum')
        comp_r=zr.clone();comp_r.scatter_(1,true,float('-inf')); cr=comp_r.argmax(1)
        comp_a=za.clone();comp_a.scatter_(1,true,float('-inf')); ca=comp_a.argmax(1)
        mr=zr.gather(1,true).squeeze(1)-zr.gather(1,cr[:,None]).squeeze(1)
        ma=za.gather(1,true).squeeze(1)-za.gather(1,ca[:,None]).squeeze(1)
        fix=dz.gather(1,true).squeeze(1)-dz.gather(1,cr[:,None]).squeeze(1)
        bm={key:z.gather(1,true).squeeze(1)-z.gather(1,cr[:,None]).squeeze(1) for key,z in block_z.items()}
        merr=float((sum(bm.values())-fix).abs().max());c.require(merr<1e-10,'fixed competitor margin block sum')
        maxerror=max(maxerror,err,merr);pr,pa=zr.argmax(1),za.argmax(1)
        ce_r,ce_a=F.cross_entropy(zr,y,reduction='none'),F.cross_entropy(za,y,reduction='none')
        right_r,right_a=pr.eq(y),pa.eq(y)
        for i in range(24):
            ident={k:v for k,v in identities[i].items() if not torch.is_tensor(v)}
            rows.append(dict(ident,role_id=pack['role']['id'],comparison=name,reference=ref,alternative=alt,
                row_index=i,is_U=bool(is_u[i]),true_class=int(y[i]),reference_pred=int(pr[i]),alternative_pred=int(pa[i]),
                fixed_competitor=int(cr[i]),alternative_competitor=int(ca[i]),competitor_changed=bool(cr[i]!=ca[i]),
                reference_margin=float(mr[i]),alternative_actual_margin=float(ma[i]),actual_margin_change=float(ma[i]-mr[i]),
                fixed_margin_change=float(fix[i]),**{'margin_'+k:float(v[i]) for k,v in bm.items()},
                CE_reference=float(ce_r[i]),CE_alternative=float(ce_a[i]),CE_change=float(ce_a[i]-ce_r[i]),
                repair_error=bool(~right_r[i]&right_a[i]),new_error=bool(right_r[i]&~right_a[i]),
                both_wrong=bool(~right_r[i]&~right_a[i]),both_correct=bool(right_r[i]&right_a[i]),
                reference_logits=zr[i].tolist(),alternative_logits=za[i].tolist(),delta_logits=dz[i].tolist(),
                block_delta_logits={k:v[i].tolist() for k,v in block_z.items()},
                exact_sum_error=max(float((exact[i]-dz[i]).abs().max()),float(abs(sum(v[i] for v in bm.values())-fix[i])))))
        for subset,mask in {'all':torch.ones_like(is_u),'U':is_u,'C':~is_u}.items():
            summaries.append(dict(comparison=name,reference=ref,alternative=alt,subset=subset,visits=int(mask.sum()),
                CE_change=float((ce_a-ce_r)[mask].mean()),actual_margin_change=float((ma-mr)[mask].mean()),
                fixed_margin_change=float(fix[mask].mean()),competitor_changed=int((cr.ne(ca)&mask).sum()),
                repaired_errors=int((~right_r&right_a&mask).sum()),new_errors=int((right_r&~right_a&mask).sum()),
                reference_correct=int((right_r&mask).sum()),alternative_correct=int((right_a&mask).sum()),
                **{'margin_'+k:float(v[mask].mean()) for k,v in bm.items()}))
        param.append(dict(comparison=name,reference=ref,alternative=alt,
            delta_W=n.norm_info(dw),delta_bias=n.norm_info(db),
            blocks={k:n.norm_info(dw[:,sl]) for k,sl in BLOCKS.items()},
            # Full values make the exact endpoint identity independently replayable.
            delta_W_values=dw.tolist(),delta_bias_values=db.tolist()))
    meta=_meta(pack);meta.update(seconds=time.perf_counter()-started,query_visits=24,query_U=8,query_C=16,
        comparisons=3,visit_comparison_rows=72,max_exact_sum_error=maxerror,
        fixed_reference_competitor=True,actual_competitor_changes_separate=True,
        derivative_claim=False,no_logit_contribution_causal_claim=True)
    return dict(metadata=meta,passed=True,role_id=meta['role_id'],rows=rows,comparisons=summaries,parameter_changes=param)


def synthetic(guard=None):
    """CUDA64 synthetic tensors only: algebra, mass, stationarity and flips."""
    guard=guard or (lambda:None);started=time.perf_counter();c.require(torch.cuda.is_available(),'CUDA synthetic required')
    x=torch.zeros((1488,167),device='cuda',dtype=torch.float64)
    y=torch.arange(1488,device='cuda')%6
    mass=torch.empty(1488,device='cuda',dtype=torch.float64)
    for sl,total in ((slice(0,144),.4),(slice(144,288),.4),(n.N,1/30),(slice(1440,1488),1/6)):
        mass[sl]=total/len(x[sl])
    risks={a:dict(x=x.clone(),y=y,mass=mass) for a in ARMS}
    # Identical features within each six-label batch retain exact zero gradients.
    for j,a in enumerate(ARMS[1:],1):
        v=torch.arange(192,device='cuda',dtype=x.dtype).repeat_interleave(6)/1000*j
        risks[a]['x'][n.N,0]=v
    states={a:dict(weight=x.new_zeros((6,167)),bias=x.new_zeros(6),local_weight=x.new_empty((6,0))) for a in ARMS}
    pack=dict(role={'id':'synthetic'},risks=risks,states=states)
    t=training(pack,guard,_synthetic=True)
    # No fitting: analytic fixtures deliberately include different competitors.
    states['K11P']['weight'][0,0]=.2;states['K11P']['bias'][0]=.05
    states['K11Pperm']['weight'][1,96]=-.1;states['K11Pperm']['bias'][2]=.02
    qx=torch.sin(torch.arange(24*167,device='cuda',dtype=x.dtype).reshape(24,167)/71)
    q=dict(x=qx,y=torch.arange(24,device='cuda')%6,is_U=torch.arange(24,device='cuda')<8,
           identity=[dict(visit_id='s%d'%i,content_id='c%d'%(i//4),protocol='synthetic') for i in range(24)])
    out=query(pack,q,guard)
    c.require(len(t['cross_losses'])==9 and len(t['slot_gradients'])==12 and len(out['rows'])==72,'fixed accounting dimensions')
    c.require(out['metadata']['max_exact_sum_error']<1e-10,'synthetic exact margin/logit accounting')
    c.data_bytes(t);c.data_bytes(out)
    return dict(passed=True,synthetic_only=True,CUDA64=True,new_model_fits=0,Hessian_evaluations=0,
        implicit_derivatives=0,no_real_reads=True,original_mass_and_gradient_replay=True,
        cross_risks=9,slot_cells=12,query_comparison_rows=72,JSON_serializable=True,
        exact_block_sum=True,fixed_and_actual_competitors_separate=True,seconds=time.perf_counter()-started)
