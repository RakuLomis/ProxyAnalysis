"""Synthetic-only RBD1 diagnosis acceptance; caller owns activity budget."""
from common import *
import diagnostics


def run():
    guard();gen=torch.Generator(device=device()).manual_seed(2026102707)
    x=torch.randn((72,167),generator=gen,device=device(),dtype=torch.float64)
    omega=torch.randn((32,167),generator=gen,device=device(),dtype=torch.float64)*.1
    phi=torch.cat([(x@omega.T).cos(),(x@omega.T).sin()],1)/math.sqrt(32)
    # Four parents per content and three views per parent; every parent has
    # one immutable business label, as in the real training member contract.
    y=torch.arange(72,device=device(),dtype=torch.long)//12
    mass=torch.full((72,),1/72,device=device(),dtype=torch.float64)
    lr=dict(weight=torch.randn((6,167),generator=gen,device=device(),dtype=torch.float64)*.05,
        bias=torch.randn((6,),generator=gen,device=device(),dtype=torch.float64)*.1)
    joint=dict(weight=torch.randn((6,231),generator=gen,device=device(),dtype=torch.float64)*.03,
        bias=torch.randn((6,),generator=gen,device=device(),dtype=torch.float64)*.1)
    norm_error=float((phi.square().sum(1)-1).abs().max());require(norm_error<1e-12,'RBD1 synthetic exact phi unit norm')
    parts=diagnostics.logits_parts(x,phi,lr,joint);q=diagnostics.row_quantities(parts,y,[1,5])
    v=joint['weight'][:,167:];lamf=.0005*5/167
    scaling_prediction=float((phi@v.T-(2*phi)@(v/2).T).abs().max())
    scaling_penalty=abs(float(lamf*v.square().sum()-4*lamf*(v/2).square().sum()))
    require(max(scaling_prediction,scaling_penalty)<1e-10,'RBD1 synthetic scale/penalty invariant')
    mean=phi.mean(0)
    rewrite=x@joint['weight'][:,:167].T+(phi-mean)@v.T+joint['bias']+v@mean
    centered_error=float((rewrite-parts['scores']['B11']).abs().max())
    require(centered_error<1e-10,'RBD1 synthetic reference centering identity')
    # The same competitor chosen from B11 must serve all corner margins.
    idx=torch.arange(len(x),device=device());k=q['competitor']
    for name,z in parts['scores'].items():
        require(torch.equal(q['fixed_margin'][name],z[idx,y]-z[idx,k]),'RBD1 fixed competitor shared across all corners')
    # Explicit tie policy selects the lowest nontrue class, independent of outcome.
    zeros=torch.zeros((6,6),device=device(),dtype=torch.float64)
    tied=dict(scores={c:zeros for c in diagnostics.CORNERS},delta_weight=zeros,delta_bias=zeros[0],fourier=zeros)
    tq=diagnostics.row_quantities(tied,torch.arange(6,device=device()),[1,5])
    require(torch.equal(tq['competitor'],tensor([1,0,0,0,0,0],torch.long)),'RBD1 fixed competitor deterministic tie policy')
    # A multi-model, multi-cohort DataFrame branch exercises the full grouped
    # paths that PSD1's original synthetic estimand test did not cover.
    member=pd.DataFrame(dict(parent_token=['p'+str(i//3) for i in range(72)],
        content_id=['c'+str(i//12) for i in range(72)],slot_type=['synthetic-A' if i<36 else 'synthetic-B' for i in range(72)]))
    data=dict(x=x,y=y,mass=mass)
    penalty={c:dict(linear_L2=.01,Fourier_L2=.002 if c in ('B01','B11') else 0.) for c in diagnostics.CORNERS}
    allrows=[];allpaths=[];maxerror=0.
    for material in ['synthetic-first','synthetic-second']:
        for cohort in ['training','R-reference']:
            identity=dict(material=material,cohort=cohort,role_id='synthetic-only',seed=1)
            rows,paths=diagnostics._cohort_metrics(parts,q,data,member,dict(missing=[1,5]),identity,penalty)
            allrows.extend(rows);allpaths.extend(paths)
            compact,metrics=diagnostics._row_assets(parts,q,data,identity)
            grouped=diagnostics._group_rows(member,metrics,data,identity)
            require(len(compact)==len(metrics)==72 and set(grouped.level)=={'parent_token','content_id'},
                'RBD1 complete synthetic row/parent/content flow')
            require(abs(grouped[grouped.level.eq('parent_token')].mass.sum()-1)<1e-12,
                'RBD1 synthetic parent mass conservation')
            maxerror=max(maxerror,max(r['identity_error'] for r in paths))
    frame=pd.DataFrame(allrows);paths=pd.DataFrame(allpaths)
    require(frame.groupby(['material','cohort']).corner.nunique().eq(4).all()
        and paths.groupby(['material','cohort']).size().eq(11).all(),
        'RBD1 full grouped DataFrame iterates distinct models without variable shadowing')
    g,c,e=diagnostics.geometry(x,phi,mass,dict(role_id='synthetic-only',material='synthetic',cohort='training',seed=1))
    require(len(g)==6 and len(c)==167+64+231 and len(e)==2*(167+64+231),
        'RBD1 synthetic full feature geometry output')
    return dict(passed=True,synthetic_only=True,device='cuda:0',dtype='float64',new_fits=0,H_reads=0,
        norm_error=norm_error,scaling_prediction_error=scaling_prediction,scaling_penalty_error=scaling_penalty,
        centered_rewrite_error=centered_error,branch_errors=parts['errors'],row_identity_errors=q['errors'],
        grouped_CE_identity_error=maxerror,DataFrame_rows=len(frame),DataFrame_model_cohorts=4,
        full_grouped_branch_executed=True,free_bias_added=False)
