"""Filtered C-only pre/post and source capabilities. No H endpoint in pilot."""
from common import *

def validate_request(r,name,contents,side,purpose,barrier_exists=False):
    require(r['kind']=='outer','CMB1 formal-role registry')
    chosen=set(contents); require(chosen,'Empty CMB1 member read')
    require(name not in {'H-pre','H-post','H-label','target-U','target-U-pre','target-U-post'},'No H or target-U pilot capability')
    require(side in {'pre','post','both','metadata'},'Invalid side')
    if name.startswith('C-'):
        require(chosen<=set(r['C_contents']) and not chosen&set(r['U_contents']),'Target U forbidden')
        require(name in {'C-paired','C-group-pre','C-group-post','C-post'},'Unknown C capability')
        if name=='C-group-pre': require(side=='pre','G pre capability')
        if name=='C-group-post': require(side=='post','G post capability')
        if side=='both': require(name=='C-paired' and purpose.startswith('kernel'),'Paired both is kernel-training only')
        if side=='post' and purpose not in {'post-train','coordinate-train'} and not purpose.startswith('kernel'):
            require(barrier_exists,'C target post needs sealed predictions')
    else:
        require(name in {'source-pre-flow','source-post','source-pre'},'Unknown source capability')
        require(chosen<=set(r['train_contents']) and not chosen&set(r['validation_contents']),'Global held content forbidden')
        require(side!='both','Source paired bridge unavailable')
        require(side==('post' if name=='source-post' else 'pre') or side=='metadata','Source package side mismatch')
    return True

def _read(r,name,contents,columns,purpose,side,barrier=None,token_filter=False):
    cfg=contract(); registered={v['id']:v for v in cfg['roles']}
    require(r['id'] in registered and r==registered[r['id']],'Caller modified role permissions')
    validate_request(r,name,contents,side,purpose,barrier_exists=barrier is not None and Path(barrier).exists())
    if barrier is not None: sealed(barrier)
    p=CC1/'packages'/r['id']/(name+'.parquet'); m=read(old_file(p.with_suffix('.package.json'),'package metadata'))
    old_file(p,'scoped allowed payload'); require(m['role_id']==r['id'] and m['kind']==name,'Package role/kind')
    require(m['sha256']==cfg['fixed'][rel(p)] and set(columns)<=set(m['columns']),'Projected package schema or hash')
    field='content_token' if token_filter else 'content_id'
    values=sorted(token('pq-content:',v) for v in contents) if token_filter else sorted(contents)
    d=ds.dataset(p).to_table(columns=columns,filter=ds.field(field).isin(values)).to_pandas()
    require(len(d)>0 and set(d[field].astype(str))==set(values),'Filtered package member coverage')
    audit_read(p,purpose,role_id=r['id'],package=name,side=side,columns=columns,rows=len(d),
        contents=sorted(contents),filtered_before_numeric=True,barrier=rel(barrier) if barrier else None)
    return d

def target_atomic(r,kind,contents,side='both',purpose='kernel-train',barrier=None):
    require(kind in {'P','G'},'P/G capability')
    ident=['content_token','local_visit']
    if kind=='P':
        columns=ident+(['pre_'+f for f in ATOMIC] if side in {'pre','both'} else [])+(['post_'+f for f in ATOMIC] if side in {'post','both'} else [])
        d=_read(r,'C-paired',contents,columns,purpose,side,barrier,True)
        def part(which):
            z=d[ident].copy(); z[ATOMIC]=d[[which+'_'+f for f in ATOMIC]].to_numpy(); return z
        result=(part('pre'),part('post')) if side=='both' else part(side)
    else:
        require(side in {'pre','post','both'},'Group side')
        def part(which):
            return _read(r,'C-group-'+which,contents,ident+ATOMIC,purpose,which,barrier,True)
        result=(part('pre'),part('post')) if side=='both' else part(side)
    for z in result if isinstance(result,tuple) else [result]:
        require(z.groupby('content_token').local_visit.nunique().eq(4).all(),'Four target side-local visits per content')
    return result

def source_atomic(r,contents,purpose='pre-query'):
    ident=['visit_token','protocol','content_id','label_id']
    d=_read(r,'source-pre-flow',contents,ident+ATOMIC,purpose,'pre')
    require(set(d.protocol)==set(r['sources']),'Source-only atomic query')
    d['local_visit']=d.visit_token; d['content_token']=d.content_id.map(lambda c:token('pq-content:',c))
    return d

def post_visits(r,name,contents,purpose='post-train',barrier=None):
    require(name in {'source-post','C-post'},'Post summary capability')
    ident=['visit_token','protocol','content_id','label_id']; native=['Z167-POS_'+v for v in REPCOLS]
    d=_read(r,name,contents,ident+native,purpose,'post',barrier)
    require(d.visit_token.is_unique,'Distinct real parent visits')
    require(set(d.protocol)==({r['target']} if name=='C-post' else set(r['sources'])),'Post deployment scope')
    return d.rename(columns=dict(zip(native,REPCOLS)))
