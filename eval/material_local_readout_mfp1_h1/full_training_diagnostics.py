"""Frozen training gate descriptions; never consumes held/query packages."""
from __future__ import annotations
from collections import defaultdict
import torch
import common as c
import local_basis
from full_runtime import FULL

def summarize(scope,loaded,bases,entries):
    rows=[];pairs=[]
    for seed,(basis,desc) in bases.items():
        c.guard()
        k=basis['k'];rank=basis['rank']
        for risk in ('S','P0','PW','GW'):
            data=loaded['risks'][risk];x=data['x'];mass=data['mass']
            p=local_basis.gates(x,basis);psi=local_basis.transform(x,basis)
            slots={'X':(0,288),'A':(288,576),'T':(576,640)} if risk=='S' else {'X':(0,288),'A':(288,576),'N':(576,2880),'T':(2880,2944)}
            for slot,(a,b) in slots.items():
                w=mass[a:b];pp=p[a:b];q=x[a:b,list(basis['q_indices'])]
                outside=((q<basis['q_min']) | (q>basis['q_max'])).any(1)
                content_gate=defaultdict(lambda:x.new_zeros(k))
                # M8 rows contribute their original total parent mass; then
                # content aggregation prevents view count becoming content n.
                for j,m in enumerate(data['members'][a:b]):
                    key=str(m.get('content_id',m.get('content_key')))
                    c.require(key!='None','training diagnostic content lineage')
                    content_gate[key]+=w[j]*pp[j]
                cg=torch.stack(list(content_gate.values()))
                sums=cg.sum(0);ess=sums.square()/cg.square().sum(0).clamp_min(torch.finfo(x.dtype).tiny)
                ww=w/w.sum()
                rows.append(dict(scope_id=scope['id'],seed=seed,risk=risk,slot=slot,rows=b-a,
                    original_mass=float(w.sum()),k=k,rank=rank,soft_occupancy=(ww@pp).cpu().tolist(),
                    gate_entropy=float((ww*(-pp.clamp_min(torch.finfo(x.dtype).tiny).log()*pp).sum(1)).sum()),
                    local_norm_mean=float((ww*psi[a:b].square().sum(1).sqrt()).sum()),
                    outside_reference_Q4_fraction=float((ww*outside).sum()),
                    effective_contents_per_gate=ess.cpu().tolist(),unique_contents=len(content_gate),
                    basis_sha256=desc['sha256'],new_fits=0,H_reads=0))
        x=loaded['risks']['P0']['x'][:288]
        gx=local_basis.gates(x,basis)
        for kind,risk in [('P','P0'),('G','GW')]:
            xx=loaded['risks'][risk]['x'][576:2880];gg=local_basis.gates(xx,basis)
            means=[];within=[];indices=[];l1=[]
            for row in loaded['bridge']:
                j=int(row['post_row_index']);ii=row[kind.lower()+'_view_rows'];g=gg[ii]
                avg=g.mean(0);means.append(avg);indices.append(j)
                within.append((g-avg).square().sum(1).mean())
                l1.append((avg-gx[j]).abs().sum())
            means=torch.stack(means);within=torch.stack(within);l1=torch.stack(l1)
            # Equal parents is a separate explicit descriptive view, never
            # substituted for weighted fitting/reference masses.
            mu=means.mean(0)
            pairs.append(dict(scope_id=scope['id'],seed=seed,kind=kind,parents=288,views_per_parent=8,
                native_to_same_parent_real_X_L1_mean=float(l1.mean()),
                between_parent_gate_trace=float((means-mu).square().sum(1).mean()),
                within_parent_gate_trace=float(within.mean()),equal_parent_descriptive=True,
                source_real_post_only=True,not_target_U_counterfactual=True,H_reads=0))
    value=dict(passed=True,scope_id=scope['id'],gate_rows=rows,same_parent_gate_rows=pairs,
        all_OFF_basis_NA=not bool(bases),diagnostic_only=True,new_fits=0,H_reads=0,
        metadata_keys_are_not_model_inputs=True,views_not_independent_contents=True)
    path=FULL/'scopes'/scope['id']/'training-diagnostics.json'
    c.immutable(path,value)
    return dict(path=c.rel(path),sha256=c.sha(path))
