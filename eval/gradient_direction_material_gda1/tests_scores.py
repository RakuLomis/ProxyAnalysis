"""Artificial CUDA-only GDA1 score/policy engineering acceptance."""
from __future__ import annotations
import copy,json,hashlib
import numpy as np
import torch
import torch.nn.functional as F
import gradient_scores as gs
import parent_policy as pp

def fixture():
    gs.require(torch.cuda.is_available(),'CUDA required for artificial acceptance')
    device='cuda:0';g=torch.Generator(device=device).manual_seed(2026103107)
    labels=list(range(6));protocols=['source-A','source-B'];missing=[2,4]
    train=[f'artificial-c{y}-{k}' for y in labels for k in range(3)]
    scope=dict(id='source/synthetic/f0/G0/i0',kind='source',level='source',sources=protocols,target='pseudo',query_deployment='pseudo',excluded_deployment='excluded',role_target='excluded',outer=0,inner_index=0,group='G0',missing=missing,train_contents=train,validation_contents=[f'query-{y}' for y in labels],C_contents=[f'artificial-c{y}-{k}' for y in labels if y not in missing for k in range(3)],U_contents=[f'artificial-c{y}-{k}' for y in missing for k in range(3)])
    post=[];bridge=[]
    for protocol in protocols:
        for y in labels:
            for k in range(3):
                for rep in range(1,5):
                    index=len(post);parent=f'{protocol}-c{y}-{k}-r{rep}'
                    post.append(dict(parent_token='post-'+parent,visit_token='post-'+parent,content_id=f'artificial-c{y}-{k}',source_deployment=protocol,protocol=protocol,class_id=y,view=-1))
                    bridge.append(dict(scope_id=scope['id'],pre_visit_token='pre-'+parent,post_visit_token='post-'+parent,post_row_index=index,class_id=y,content_id=f'artificial-c{y}-{k}',source_deployment=protocol,repetition=rep))
    source_x=torch.randn((144,167),device=device,dtype=torch.float64,generator=g)*.3
    source_y=torch.tensor([r['class_id'] for r in post],device=device,dtype=torch.long)
    native=[];native_x=[];native_y=[]
    for r in bridge:
        for view in range(8):
            native.append(dict(parent_token=r['pre_visit_token'],content_id=r['content_id'],source_deployment=r['source_deployment'],class_id=r['class_id'],view=view))
            native_x.append(source_x[r['post_row_index']]+torch.randn((167,),device=device,dtype=torch.float64,generator=g)*.2+view*.015)
            native_y.append(r['class_id'])
    target_y=torch.tensor([y for y in labels if y not in missing for _ in range(12)],device=device,dtype=torch.long)
    target=[dict(parent_token=f'artificial-target-{i}',content_id=f'artificial-target-{int(y)}',source_deployment='pseudo',class_id=int(y),view=-1) for i,y in enumerate(target_y)]
    x=torch.cat([source_x,source_x+.03,torch.stack(native_x),torch.randn((48,167),device=device,dtype=torch.float64,generator=g)*.3])
    ny=torch.tensor(native_y,device=device,dtype=torch.long);y=torch.cat([source_y,source_y,ny,target_y])
    mass=torch.cat([torch.tensor([.5 if int(k) in missing else .25 for k in source_y],device=device,dtype=torch.float64)/144,torch.tensor([.45 if int(k) in missing else .225 for k in source_y],device=device,dtype=torch.float64)/144,torch.tensor([.05 if int(k) in missing else .025 for k in ny],device=device,dtype=torch.float64)/(144*8),torch.full((48,),1/144,device=device,dtype=torch.float64)])
    data=dict(x=x,y=y,mass=mass,members=copy.deepcopy([*post,*post,*native,*target]),mu=torch.zeros(167,device=device,dtype=torch.float64),scale=torch.ones(167,device=device,dtype=torch.float64),training_fingerprint='artificial')
    teacher=dict(weight=torch.randn((6,167),device=device,dtype=torch.float64,generator=g)*.15,bias=torch.arange(6,device=device,dtype=torch.float64)*.02,mu=data['mu'],scale=data['scale'])
    # Reverse bridge order to expose guessed row-order pairing implementations.
    return scope,data,list(reversed(bridge)),teacher

def _reject(fn):
    try:fn()
    except (RuntimeError,KeyError,ValueError,TypeError):return
    raise AssertionError('Expected artificial corruption rejection')

def run():
    scope,data,bridge,teacher=fixture();out=gs.compute(scope,data,bridge,teacher)
    assert out['diagnostics']['passed'] and len(out['rows'])==144
    unchanged={k:data[k].clone() for k in ('x','y','mass','mu','scale')};member_copy=copy.deepcopy(data['members'])
    # Independent autograd of the unregularized per-example library CE.
    analytic,_=gs.sample_gradients(data['x'][:5],data['y'][:5],teacher);error=0.
    for i in range(5):
        w=teacher['weight'].clone().requires_grad_();b=teacher['bias'].clone().requires_grad_()
        loss=F.cross_entropy((data['x'][i:i+1]@w.T+b),data['y'][i:i+1]);dw,db=torch.autograd.grad(loss,(w,b))
        expected=torch.cat([dw,db[:,None]],1);error=max(error,float((expected-analytic[i]).abs().max()))
    assert error<=1e-10
    assert float(analytic.sum(1).abs().max())<1e-10
    # Fixed isometric contrast basis preserves all CE-gradient norms/inner products.
    q=torch.zeros((6,5),device='cuda',dtype=torch.float64)
    for k in range(5):q[:k+1,k]=1/np.sqrt((k+1)*(k+2));q[k+1,k]=-(k+1)/np.sqrt((k+1)*(k+2))
    reduced=torch.einsum('kc,nkd->ncd',q,analytic)
    isometry_error=float((reduced.flatten(1)@reduced.flatten(1).T-analytic.flatten(1)@analytic.flatten(1).T).abs().max())
    assert isometry_error<1e-10
    shifted=dict(teacher,weight=teacher['weight']+torch.linspace(-.05,.05,167,device='cuda',dtype=torch.float64)[None,:],bias=teacher['bias']+1.25)
    shifted_scores=gs.compute(scope,data,bridge,shifted)
    gauge_error=max(float((out['scores'][k]-shifted_scores['scores'][k]).abs().max()) for k in ('GP','GG','XI','CE'))
    assert gauge_error<1e-10
    r=out['rows'][0];indices=r['native_lp_rows'];yy=data['y'][indices]
    raw,_=gs.sample_gradients(data['x'][indices],yy,teacher);at_mean,_=gs.sample_gradients(data['x'][indices].mean(0)[None,:],yy[:1],teacher)
    mean_input_counterexample=float((raw.mean(0)-at_mean[0]).abs().max());assert mean_input_counterexample>1e-6
    assert abs(out['diagnostics']['rows'][0]['scores']['GP']-out['diagnostics']['rows'][0]['M8_individual_cosine_mean'])>1e-6
    # Single-view gradient cosine factorization explains the geometry control.
    a=data['x'][0];b=data['x'][1];label=data['y'][0]
    h,z=gs.sample_gradients(torch.stack([a,b]),torch.stack([label,label]),teacher)
    residual=z.softmax(1)-F.one_hot(torch.stack([label,label]),6).double()
    ca,_valid,_,_=gs.cosine(h[:1],h[1:]);cr,_,_,_=gs.cosine(residual[:1],residual[1:])
    aug=torch.cat([torch.stack([a,b]),torch.ones((2,1),device='cuda',dtype=torch.float64)],1);cx,_,_,_=gs.cosine(aug[:1],aug[1:])
    assert abs(float(ca-cr*cx))<1e-12
    # Compare original CE score calculation using original row blocks and order.
    sl=F.cross_entropy(data['x'][:144]@teacher['weight'].T+teacher['bias'],data['y'][:144],reduction='none')
    gl=F.cross_entropy(data['x'][288:1440]@teacher['weight'].T+teacher['bias'],data['y'][288:1440],reduction='none')
    manual=torch.stack([gl[[j-288 for j in r['native_lp_rows']]].mean()-sl[int(r['post_row_index'])] for r in out['rows']])
    assert torch.equal(manual,out['scores']['CE'])
    policies={};quality_count=0
    for family in pp.FAMILIES:
        for psi in (-1,0,1):
            changed,detail=pp.build(scope,data,out,family,psi);assert detail['quality']['passed'];policies[family,psi]=(changed,detail);quality_count+=1
            assert (changed is data)==detail['uniform_exact_alias']
            if psi==0:assert changed is data
    for family in ('CE','GP','GG','XI','GS'):
        plus=policies[family,1][0]['mass'];minus=policies[family,-1][0]['mass']
        assert float((plus[288:1440]+minus[288:1440]-2*data['mass'][288:1440]).abs().max())<1e-15
    pair=policies['GP',1][1]['parent_rows'];perm=policies['GS',1][1]['parent_rows']
    for (label,deployment),ids in pp.cells(out['rows']).items():
        assert sorted(pair[i]['multiplier'] for i in ids)==sorted(perm[i]['multiplier'] for i in ids)
        raw_seed=json.dumps([2026103102,scope['id'],label,deployment],ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
        derived=int(hashlib.sha256(raw_seed).hexdigest()[:16],16)
        contents=sorted({out['rows'][i]['content_id'] for i in ids});order=np.random.default_rng(derived).permutation(contents).tolist();mapping={v:order[(j+1)%len(order)] for j,v in enumerate(order)}
        assert all(perm[i]['donor_content_id']==mapping[perm[i]['content_id']] and perm[i]['repetition_aligned'] for i in ids)
    # One undefined parent sends its entire family-cell to exact unit weights.
    invalid=dict(out,valid={k:v.clone() for k,v in out['valid'].items()});invalid['valid']['GP'][0]=False
    _,dd=pp.build(scope,data,invalid,'GP',1);cell=(int(out['rows'][0]['class_id']),out['rows'][0]['source_deployment']);ids=pp.cells(out['rows'])[cell]
    assert all(dd['parent_rows'][i]['multiplier']==1 for i in ids)
    const=dict(out,scores={k:torch.zeros_like(v) for k,v in out['scores'].items()})
    assert pp.build(scope,data,const,'GP',1)[0] is data
    zero=torch.zeros((1,6,168),device='cuda',dtype=torch.float64);v=torch.ones_like(zero)
    cs,valid,_,_=gs.cosine(zero,v);assert not bool(valid[0]) and float(cs[0])==0
    saturated=dict(teacher,weight=torch.zeros_like(teacher['weight']),bias=torch.tensor([1000.,-1000.,-1000.,-1000.,-1000.,-1000.],device='cuda',dtype=torch.float64))
    sat=gs.compute(scope,data,bridge,saturated);assert sat['diagnostics']['undefined_parents']['GP']>0
    _,sd=pp.build(scope,data,sat,'GP',1);assert any(v['undefined_cell_uniform'] for v in sd['cells'])
    failures=0
    bad=copy.deepcopy(bridge);bad[0]['post_visit_token']='wrong';_reject(lambda:gs.compute(scope,data,bad,teacher));failures+=1
    bad=copy.deepcopy(bridge);bad[0]['content_id']='forbidden-query';_reject(lambda:gs.compute(scope,data,bad,teacher));failures+=1
    bad=copy.deepcopy(data);bad['members'][288]['view']=10;_reject(lambda:gs.compute(scope,bad,bridge,teacher));failures+=1
    bad=dict(data,x=data['x'].clone());bad['x'][0,0]=float('nan');_reject(lambda:gs.compute(scope,bad,bridge,teacher));failures+=1
    _reject(lambda:pp.build(scope,data,out,'unregistered',1));failures+=1
    _reject(lambda:pp.build(scope,data,out,'GP',2));failures+=1
    for k,v in unchanged.items():assert torch.equal(v,data[k]),k
    assert data['members']==member_copy
    return dict(passed=True,artificial_only=True,analytic_vs_autograd_max=error,class_contrast_isometry_max=isometry_error,common_logit_gauge_score_max=gauge_error,gradient_at_mean_input_counterexample=mean_input_counterexample,CE_original_block_reduction_exact=True,checked_family_direction_policies=quality_count,undefined_cell_uniform=True,zero_denominator_not_divided=True,original_inputs_unchanged=True,negative_cases=failures,CUDA_dtype='float64',real_payload_reads=0,new_training=0,new_inference=0,query_reads=0,H_reads=0)
