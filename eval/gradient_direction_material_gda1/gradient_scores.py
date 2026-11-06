"""Frozen S4 data-gradient scores; no readers, fitting, or query capability."""
from __future__ import annotations
from collections import defaultdict
import torch
import torch.nn.functional as F

NORM_FLOOR=1e-12
RANGE_TOLERANCE=1e-12

def require(ok,message):
    if not bool(ok):raise RuntimeError('GDA1 scores: '+str(message))

def _guard():
    import common
    common.guard()

def _parent_indices(scope,data,bridge):
    require(scope['level']=='source' and scope.get('kind','source')=='source','source only')
    require(len(scope['sources'])==2 and len(set(scope['sources']))==2 and scope['target'] not in scope['sources'],'two legal sources')
    require(len(scope['train_contents'])==18 and len(set(scope['train_contents']))==18 and not set(scope['train_contents'])&set(scope['validation_contents']),'content isolation')
    x,y,mass=data['x'],data['y'],data['mass'];n=144
    require(x.is_cuda and x.dtype==torch.float64 and x.shape==(1488,167) and y.dtype==torch.long and y.device==x.device and y.shape==(1488,) and mass.device==x.device and mass.dtype==torch.float64 and mass.shape==(1488,),'original source CUDA64 shape')
    require(torch.isfinite(x).all() and torch.isfinite(mass).all() and (mass>0).all() and ((y>=0)&(y<6)).all(),'finite training input')
    require(abs(float(mass.sum())-1)<1e-12 and float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12 and abs(float(mass[2*n:10*n].sum())-1/30)<1e-12,'unchanged normalized LP mass')
    members=data['members'];require(len(members)==1488,'complete original members')
    rows=bridge.to_dict('records') if hasattr(bridge,'to_dict') else list(bridge)
    require(len(rows)==n and len({r['pre_visit_token'] for r in rows})==n,'144 unique bridge parents')
    mapping={}
    for index,m in enumerate(members[2*n:10*n],2*n):
        parent=str(m.get('parent_token',m.get('visit_token')));view=m.get('view')
        require(view is not None and int(view)==view and int(view) in range(8),'native original M8 view')
        key=parent,int(view);require(key not in mapping,'unique parent/view');mapping[key]=index
    result=[]
    for r in rows:
        require(r['scope_id']==scope['id'] and r['source_deployment'] in scope['sources'] and r['content_id'] in scope['train_contents'],'allowed source bridge scope')
        post=int(r['post_row_index']);require(0<=post<n,'real X row')
        m=members[post]
        require(str(m.get('parent_token',m.get('visit_token')))==r['post_visit_token'] and int(y[post])==int(r['class_id']),'exact source X bridge')
        require(m['content_id']==r['content_id'] and m.get('source_deployment',m.get('protocol'))==r['source_deployment'],'same real X content/deployment')
        indices=[mapping.get((r['pre_visit_token'],v)) for v in range(8)]
        require(all(i is not None for i in indices),'complete parent M8')
        for index in indices:
            m=members[index]
            require(int(y[index])==int(r['class_id']) and m['content_id']==r['content_id'] and m.get('source_deployment',m.get('protocol'))==r['source_deployment'],'same source native label/content/deployment')
        require(int(r['repetition']) in (1,2,3,4),'registered repetition')
        result.append(dict(r,native_lp_rows=indices))
    require({int(r['post_row_index']) for r in result}==set(range(n)),'X bridge bijection')
    flat=[i for r in result for i in r['native_lp_rows']]
    require(len(flat)==len(set(flat))==8*n and set(flat)==set(range(2*n,10*n)),'native bridge bijection')
    cells=defaultdict(list)
    for r in result:cells[(int(r['class_id']),r['source_deployment'])].append(r)
    require(len(cells)==12,'six business x two source cells')
    for rr in cells.values():
        require(len(rr)==12 and len({r['content_id'] for r in rr})==3 and len({(r['content_id'],int(r['repetition'])) for r in rr})==12,'three complete contents x four reps per source business')
    return result

def sample_gradients(x,y,teacher):
    """Per-example CE gradient d[W,b], including the bias column."""
    require(x.is_cuda and x.dtype==torch.float64 and x.shape[1]==167 and y.device==x.device and y.dtype==torch.long,'CUDA64 score coordinates')
    w,b=teacher['weight'],teacher['bias']
    require(w.shape==(6,167) and b.shape==(6,) and w.device==b.device==x.device and w.dtype==b.dtype==torch.float64,'original frozen S4 parameters')
    require(torch.isfinite(x).all() and torch.isfinite(w).all() and torch.isfinite(b).all(),'finite data and teacher')
    logits=x@w.T+b;residual=logits.softmax(1)-F.one_hot(y,6).to(x.dtype)
    augmented=torch.cat([x,torch.ones((len(x),1),device=x.device,dtype=x.dtype)],1)
    return residual[:,:,None]*augmented[:,None,:],logits

def cosine(a,b):
    aa=a.flatten(1);bb=b.flatten(1)
    require(aa.shape==bb.shape and torch.isfinite(aa).all() and torch.isfinite(bb).all(),'finite matched cosine tensors')
    na=aa.norm(dim=1);nb=bb.norm(dim=1);valid=(na>NORM_FLOOR)&(nb>NORM_FLOOR)
    score=torch.zeros_like(na)
    score[valid]=(aa[valid]*bb[valid]).sum(1)/(na[valid]*nb[valid])
    require(torch.isfinite(score).all() and bool((score[valid].abs()<=1+RANGE_TOLERANCE).all()),'finite cosine in roundoff range, no clipping')
    return score,valid,na,nb

@torch.no_grad()
def compute(scope,data,bridge,teacher):
    _guard();rows=_parent_indices(scope,data,bridge);x,y,mass=data['x'],data['y'],data['mass']
    for key in ('mu','scale'):
        if key in teacher and key in data:require(torch.equal(teacher[key],data[key]),'teacher same input coordinate '+key)
    ix=torch.tensor([r['native_lp_rows'] for r in rows],device=x.device,dtype=torch.long)
    post=torch.tensor([r['post_row_index'] for r in rows],device=x.device,dtype=torch.long)
    nx,ny=x[ix.flatten()],y[ix.flatten()];rx,ry=x[post],y[post]
    hg,zg=sample_gradients(nx,ny,teacher);hg=hg.reshape(144,8,6,168)
    hr,zr=sample_gradients(rx,ry,teacher);hmean=hg.mean(1)
    scores={};valid={};scores['GP'],valid['GP'],ng,nr=cosine(hmean,hr)
    # Keep the historical per-parent reduction order for exact CE reuse.
    parent_mass=torch.stack([mass[r['native_lp_rows']].sum() for r in rows])
    groups=defaultdict(list)
    for i,r in enumerate(rows):groups[(r['content_id'],r['source_deployment'])].append(i)
    target=torch.empty_like(hr)
    for group,ids in groups.items():
        require(len(ids)==4 and {int(rows[i]['repetition']) for i in ids}=={1,2,3,4},'four real repeats per content/deployment')
        require(len({int(rows[i]['class_id']) for i in ids})==1,'one content business')
        q=parent_mass[ids];center=(hr[ids]*(q/q.sum())[:,None,None]).sum(0)
        # Explicit materialization avoids CUDA deterministic index_put_
        # broadcasting differences; all four rows receive the same center.
        target[ids]=center[None,:,:].expand(len(ids),-1,-1).contiguous()
    scores['GG'],valid['GG'],_,group_norm=cosine(hmean,target)
    ng_aug=torch.cat([nx,torch.ones((len(nx),1),device=x.device,dtype=x.dtype)],1).reshape(144,8,168).mean(1)
    rx_aug=torch.cat([rx,torch.ones((len(rx),1),device=x.device,dtype=x.dtype)],1)
    scores['XI'],valid['XI'],_,_=cosine(ng_aug,rx_aug)
    old_source_loss=F.cross_entropy(x[:144]@teacher['weight'].T+teacher['bias'],y[:144],reduction='none')
    old_generated_loss=F.cross_entropy(x[288:1440]@teacher['weight'].T+teacher['bias'],y[288:1440],reduction='none')
    scores['CE']=torch.empty_like(parent_mass)
    for i,r in enumerate(rows):scores['CE'][i]=old_generated_loss[[j-288 for j in r['native_lp_rows']]].mean()-old_source_loss[int(r['post_row_index'])]
    valid['CE']=torch.isfinite(scores['CE']);require(valid['CE'].all(),'finite original CE difference')
    indiv=hg.flatten(2).norm(dim=2);mean_indiv=indiv.mean(1)
    cancellation=torch.full_like(ng,float('nan'));ok=mean_indiv>NORM_FLOOR;cancellation[ok]=ng[ok]/mean_indiv[ok]
    require(bool((cancellation[ok]<=1+RANGE_TOLERANCE).all()),'M8 cancellation triangle inequality')
    # Mean cosine is an explicitly separate descriptive quantity, never policy.
    view_score,view_valid,_,_=cosine(hg.reshape(-1,6,168),hr[:,None,:,:].expand(-1,8,-1,-1).reshape(-1,6,168))
    diag_rows=[]
    cpu_scores={k:v.cpu().tolist() for k,v in scores.items()};cpu_valid={k:v.cpu().tolist() for k,v in valid.items()}
    norms=[v.cpu().tolist() for v in (ng,nr,group_norm,mean_indiv,cancellation)]
    view_score=view_score.reshape(144,8).cpu().tolist();view_valid=view_valid.reshape(144,8).cpu().tolist()
    for i,r in enumerate(rows):
        value=dict(parent_token=r['pre_visit_token'],post_visit_token=r['post_visit_token'],class_id=int(r['class_id']),content_id=r['content_id'],source_deployment=r['source_deployment'],repetition=int(r['repetition']),generated_gradient_norm=norms[0][i],real_gradient_norm=norms[1][i],group_gradient_norm=norms[2][i],M8_mean_individual_gradient_norm=norms[3][i],M8_cancellation_ratio=norms[4][i] if ok[i] else None)
        value['scores']={k:cpu_scores[k][i] if cpu_valid[k][i] else None for k in scores}
        value['valid']={k:bool(cpu_valid[k][i]) for k in scores}
        vv=[v for v,b in zip(view_score[i],view_valid[i]) if b]
        value['M8_individual_cosine_mean']=sum(vv)/len(vv) if vv else None
        value['M8_individual_valid_views']=len(vv);diag_rows.append(value)
    _guard()
    return dict(scores=scores,valid=valid,rows=rows,parent_mass=parent_mass,diagnostics=dict(passed=True,scope_id=scope['id'],parents=144,gradient_shape=[6,168],teacher='original frozen S4',score_is_oof=False,rows=diag_rows,undefined_parents={k:int((~v).sum()) for k,v in valid.items()},new_training=0,query_reads=0,H_reads=0,include_bias=True,include_L2=False,preconditioned_coordinate=False,policy_uses_mean_view_cosine=False))
