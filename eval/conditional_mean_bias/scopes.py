"""Finite CMB1 scope DAG; membership is metadata, never a fitted feature."""
from common import *

def scope_id(contents):
    return hashlib.sha256(json.dumps(sorted(contents),ensure_ascii=False,separators=(',',':')).encode()).hexdigest()[:24]

def _make(r,kind,index,train,held):
    train,held=sorted(train),sorted(held)
    require(not set(train)&set(held) and set(train)|set(held)==set(r['C_contents']),'Head scope partition')
    return dict(id=r['id']+'/'+kind+'-'+str(index),role_id=r['id'],kind=kind,type=kind,index=index,
        train_contents=train,held_contents=held,
        train_tokens=sorted(token('pq-content:',v) for v in train),
        held_tokens=sorted(token('pq-content:',v) for v in held),kernel_id=scope_id(train))

def enumerate_role(r,content_labels):
    C=set(r['C_contents']); final=_make(r,'final',0,C,[])
    heads=[final]
    for f in sorted(r['C_folds'],key=lambda x:x['index']):
        heads.append(_make(r,'content',f['index'],f['train_contents'],f['held_contents']))
    labels=sorted(set(content_labels[c] for c in C))
    require(len(labels)==4,'Four C businesses')
    for y in labels:
        held={c for c in C if content_labels[c]==y}
        require(len(held)==4,'Four train contents per C business')
        heads.append(_make(r,'business',y,C-held,held))
    kernels={}
    for s in heads:
        for subset in [s['train_contents'],*[sorted(set(s['train_contents'])-{c}) for c in s['train_contents']]]:
            key=scope_id(subset)
            kernels[key]=dict(id=key,role_id=r['id'],train_contents=sorted(subset),
                train_tokens=sorted(token('pq-content:',v) for v in subset),
                held_contents=sorted(C-set(subset)),
                held_tokens=sorted(token('pq-content:',v) for v in C-set(subset)),
                donor_center_train_count=len(subset)-1)
    require(len(heads)==9 and len(kernels)==121,'CMB1 expected scope DAG size')
    return dict(heads=heads,kernels=kernels)

def role_scopes(r): return contract()['scope_dag'][r['id']]
def kernel_scope(r,contents):
    contents=sorted(contents); key=scope_id(contents); d=role_scopes(r)['kernels']
    require(key in d and d[key]['train_contents']==contents,'Kernel set not registered in CMB1 DAG')
    return d[key]
def final_scope(r): return next(s for s in role_scopes(r)['heads'] if s['kind']=='final')
def pilot_scopes(r):
    heads=role_scopes(r)['heads']
    return [next(s for s in heads if s['kind']=='content' and s['index']==0),
            min((s for s in heads if s['kind']=='business'),key=lambda s:s['index'])]
def pilot_roles():
    c=contract(); ids=set(c['pilot_role_ids'])
    return [r for r in c['roles'] if r['id'] in ids]
