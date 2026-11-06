"""PTV1 original CC1 coordinate and risk algebra, without any readers or fits.

The A slot is CORAL(source-post), as implemented by the original CC1
``learning.baseline``. Source-pre has its own independent ordering and supplies
only the parents/labels/weights of N. A role's scale sees real source-post and
legal target-C post only; no pre, generated, target-U or query value enters it.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import time
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
try:
    from . import common as c
except ImportError:
    import common as c

VERSION='PTV1-original-CC1-S-and-small-P-risk-v1'
ARMS=('S','K00P','K11P','K11Pperm')
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback')
POS=['Z167-POS_x%03d'%j for j in range(167)]
IDENTITY=['visit_token','protocol','content_id','label_id']
LAMBDA_X=.0025
SMALL=.1
M=8


def _role(role):
    c.require(role.get('kind')==role.get('level')=='source'
        and isinstance(role.get('id'),str) and role['id']
        and len(role.get('sources',[]))==len(set(role['sources']))==2
        and role['target']==role['query_deployment']
        and role['target'] not in role['sources']
        and role['excluded_deployment'] not in [role['target'],*role['sources']],
        'explicit source-only pseudo-target, two sources and excluded deployment')
    train,covered,uncovered,query=map(lambda k:set(role[k]),
        ('train_contents','C_contents','U_contents','validation_contents'))
    c.require(len(train)==18 and len(covered)==12 and len(uncovered)==6 and len(query)==6
        and covered|uncovered==train and not covered&uncovered and not train&query
        and len(set(role['missing']))==len(role['missing'])==2
        and set(role['missing'])<=set(range(6)),'original global content split and two uncovered businesses')
    if 't_effective' in role:c.require(float(role['t_effective'])==4.,'original fixed t4 corresponds to W L2 .0025')


def _frame(role,frame,kind,canonical_order=False):
    c.require(isinstance(frame,pd.DataFrame) and set(IDENTITY+POS)<=set(frame),
        'caller-owned raw x167 and explicit original identity columns')
    target=kind=='C';n=48 if target else 144
    out=frame.copy().reset_index(drop=True)
    if canonical_order and not target:
        out=out.sort_values(['protocol','visit_token'],kind='stable').reset_index(drop=True)
    c.require(len(out)==n and not out[IDENTITY+POS].isna().any().any()
        and out.visit_token.is_unique,'complete unique real visit rows')
    c.require(set(out.protocol)==({role['target']} if target else set(role['sources']))
        and set(out.content_id)==set(role['C_contents'] if target else role['train_contents'])
        and not set(out.content_id)&set(role['validation_contents']),
        'only exact legal source or target-C projection, no held contents')
    labels=out.label_id.map(dict(zip(LABELS,range(6))))
    c.require(labels.notna().all() and np.isfinite(out[POS].to_numpy(np.float64)).all(),
        'finite original167 coordinates and canonical six-business labels')
    c.require(out.groupby(['protocol','content_id'],observed=True).size().eq(4).all()
        and out.groupby('content_id',observed=True).label_id.nunique().eq(1).all(),
        'four visits per deployment/content, single business per content')
    if target:
        c.require(set(labels)==set(range(6))-set(role['missing'])
            and labels.value_counts().eq(12).all(),'targetC supplies only four covered businesses')
    else:
        c.require(np.array_equal(out.content_id.isin(role['U_contents']).to_numpy(),
            np.isin(labels.to_numpy(),role['missing'])),'source content C/U membership matches canonical business')
        for dep,part in out.groupby('protocol',observed=True):
            ys=part.label_id.map(dict(zip(LABELS,range(6))))
            c.require(len(part)==72 and set(ys)==set(range(6)) and ys.value_counts().eq(12).all(),
                'each source supplies all six businesses with twelve visits each')
    return out


def weights(source,cp,missing,*,device='cuda'):
    """Original CC1 two independently ordered source halves and real C mass."""
    ys=source.label_id.map(dict(zip(LABELS,range(6)))).to_numpy(np.int64)
    yc=cp.label_id.map(dict(zip(LABELS,range(6)))).to_numpy(np.int64)
    wm,wc=np.zeros(len(source),np.float64),np.zeros(len(cp),np.float64)
    protocols=sorted(source.protocol.unique())
    c.require(len(protocols)==2,'two source deployments')
    for y in range(6):
        share=1. if y in missing else .5
        for proto in protocols:
            ix=np.flatnonzero((ys==y)&source.protocol.eq(proto).to_numpy())
            c.require(len(ix)==12,'original source class/deployment support')
            wm[ix]=share/(6*len(protocols)*len(ix)*2)
        if y not in missing:
            ix=np.flatnonzero(yc==y);c.require(len(ix)==12,'original C class support')
            wc[ix]=.5/(6*len(ix))
    mass=torch.as_tensor(np.r_[wm,wm,wc],device=device,dtype=torch.float64)
    labels=torch.as_tensor(np.r_[ys,ys,yc],device=device,dtype=torch.long)
    c.require(bool((mass>0).all()) and abs(float(mass.sum())-1)<1e-12
        and float((F.one_hot(labels,6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12,
        'original total1 and each business one sixth, no extra normalization')
    return mass,labels


def root(matrix,power):
    """Original symmetric positive covariance root; +I is applied by caller."""
    ev,v=torch.linalg.eigh((matrix+matrix.T)/2)
    c.require(bool(torch.isfinite(ev).all()) and bool((ev>0).all()),'original CORAL covariance SPD')
    return (v*ev.pow(power))@v.T


def _member(row,index,slot,view=-1):
    return dict(visit_token=str(row['visit_token']),parent_token=str(row['visit_token']),
        protocol=str(row['protocol']),source_deployment=str(row['protocol']),
        content_id=str(row['content_id']),label_id=str(row['label_id']),
        class_id=LABELS.index(str(row['label_id'])),row_index=int(index),view=int(view),slot_type=slot)


def fingerprint(data):
    """Exact original KTA/MFP three-tensor + fixed-objective byte convention."""
    h=hashlib.sha256()
    for key in ('x','y','mass'):
        a=data[key].detach().cpu().contiguous().numpy();h.update(key.encode())
        h.update(str((a.shape,str(a.dtype))).encode());h.update(a.tobytes())
    h.update(c.data_bytes(dict(tau=0.,lambda_x=.0025,bias_regularized=False)))
    return h.hexdigest()


def training_fingerprint(data,mu,scale):
    """Exact original CC1/RFD five-tensor shape/dtype bytes followed by t4."""
    h=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',mu),('scale',scale)]:
        a=value.detach().cpu().contiguous().numpy();h.update(key.encode())
        h.update(str((a.shape,str(a.dtype))).encode());h.update(a.tobytes())
    h.update(str(4.).encode());return h.hexdigest()


def identity_fingerprint(members):
    # A new complementary identity certificate, never represented as a legacy
    # risk fingerprint or an original producer receipt.
    fields=('row_index','slot_type','parent_token','view','source_deployment','content_id','label_id','class_id')
    return hashlib.sha256(c.data_bytes([{k:row[k] for k in fields} for row in members])).hexdigest()


def _quality(data,rows,*,synthetic=False):
    x,y,mass=data['x'],data['y'],data['mass'];members=data['members']
    c.require(x.shape==(rows,167) and y.shape==mass.shape==(rows,) and len(members)==rows
        and x.dtype==mass.dtype==torch.float64 and y.dtype==torch.long
        and x.device==y.device==mass.device and (synthetic or x.is_cuda)
        and bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all())
        and bool((mass>0).all()) and bool(((y>=0)&(y<6)).all()),'finite original x167 risk and complete ordered identities')
    c.require(abs(float(mass.sum())-1)<1e-12
        and float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max())<1e-12,
        'full six equal-class risk; no row-count divisor')
    labels=y.detach().cpu().tolist()
    c.require(all(m['row_index']==i and m['class_id']==label for i,(m,label) in enumerate(zip(members,labels))),
        'numeric labels and ordered members agree')
    return dict(rows=rows,total_mass=float(mass.sum()),class_mass_max_error=float((F.one_hot(y,6).to(mass.dtype).T@mass-1/6).abs().max()))


def _certify(data,mu,scale,*,synthetic=False):
    audit=_quality(data,len(data['x']),synthetic=synthetic)
    data.update(mu=mu,scale=scale,t=4.,lambda_x=.0025,bias_regularized=False,
        risk_fingerprint=fingerprint(data),training_fingerprint=training_fingerprint(data,mu,scale),
        identity_fingerprint=identity_fingerprint(data['members']),audit=audit)
    return data


def baseline(role,source_post_frame,C_post_frame,*,source_pre=None,device='cuda',canonical_order=False,guard=None,synthetic=False):
    """Rebuild original S336 and its coordinates from explicit legal raw frames.

    New-role source sides may each be canonically sorted by protocol/token.
    C-post retains its producer order. Historical callers must preserve all
    original frame orders and prove the resulting legacy fingerprints.
    """
    guard=guard or c.guard;guard();start=time.perf_counter();_role(role)
    device=torch.device(device);c.require(synthetic or device.type=='cuda','production has no CPU numerical fallback')
    source=_frame(role,source_post_frame,'source',canonical_order)
    cp=_frame(role,C_post_frame,'C',False)
    source_content_labels=source[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id
    c.require(np.array_equal(cp.label_id.to_numpy(),cp.content_id.map(source_content_labels).to_numpy()),
        'same registered content has the same business in source and target-C')
    pre=None if source_pre is None else _frame(role,source_pre,'source',canonical_order)
    if pre is not None:
        keys=['protocol','content_id','label_id']
        c.require(pre.groupby(keys,observed=True).size().sort_index().equals(source.groupby(keys,observed=True).size().sort_index()),
            'independent source pre/post cohort composition agrees; no positional pair assumption')
    raw=torch.as_tensor(source[POS].to_numpy(np.float64),device=device,dtype=torch.float64)
    cr=torch.as_tensor(cp[POS].to_numpy(np.float64),device=device,dtype=torch.float64)
    train=torch.cat([raw,cr]);mu=train.mean(0);sd=train.std(0,unbiased=False)
    scale=torch.where(sd<=1e-12,1.,sd);x,cx=(raw-mu)/scale,(cr-mu)/scale
    aux=x.clone();eye=torch.eye(167,device=device,dtype=torch.float64)
    bm=cx.mean(0);bc=(cx-bm).T@(cx-bm)/(len(cx)-1);right=root(bc+eye,.5)
    source_labels=source.label_id.map(dict(zip(LABELS,range(6)))).to_numpy(np.int64);coral={}
    for proto in sorted(source.protocol.unique()):
        guard();ix=np.flatnonzero(source.protocol.eq(proto).to_numpy());match=~np.isin(source_labels[ix],role['missing'])
        a=x[ix][match];c.require(len(a)==48,'source C-only CORAL support')
        am=a.mean(0);ac=(a-am).T@(a-am)/(len(a)-1);matrix=root(ac+eye,-.5)@right
        aux[ix]=(x[ix]-am)@matrix+bm
        coral[str(proto)]=dict(source_C_mean=am,transform=matrix,source_C_rows=len(a),
            target_C_rows=len(cx),target_C_mean=bm,covariance_identity_ridge=1.)
    mass,y=weights(source,cp,role['missing'],device=device)
    post_rows=source[IDENTITY].to_dict('records');cp_rows=cp[IDENTITY].to_dict('records')
    members=[_member(row,i,'source-post') for i,row in enumerate(post_rows)]
    members+=[_member(row,144+i,'plain-CORAL') for i,row in enumerate(post_rows)]
    members+=[_member(row,288+i,'target-C') for i,row in enumerate(cp_rows)]
    strong=_certify(dict(x=torch.cat([x,aux,cx]),y=y,mass=mass,members=members),mu,scale,synthetic=synthetic)
    audit=dict(passed=True,scope_id=role['id'],version=VERSION,source_rows=144,target_C_rows=48,S_rows=336,
        scaler_rows=192,scale_population_std=True,scale_floor=1e-12,scale_fallback=1.,
        scaler_inputs=['source-post','C-post'],pre_and_generated_excluded_from_scaler=True,
        A_input='source-post',A_is_not_source_pre=True,CORAL_fit_source_businesses='covered-only',
        CORAL_target='all legal target-C post',CORAL_covariance_unbiased=True,CORAL_covariance_identity_ridge=1.,
        independent_pre_order=True,canonical_source_order=bool(canonical_order),C_order='original producer order',
        new_kernel_fits=0,new_LR_fits=0,new_generation=0,query_reads=0,H_reads=0,
        target_U_training_numeric_reads=0,seconds=time.perf_counter()-start)
    return dict(role=deepcopy(role),canonical_S=strong,S=strong,mu=mu,scale=scale,
        main=x,aux=aux,C=cx,source=source,source_post=source,cp=cp,C_post=cp,pre=pre,
        source_pre=pre,coral=coral,audit=audit,_canonical_order=bool(canonical_order))


def native_from_views(role,base,source_pre_frame,views,*,guard=None,synthetic=False):
    """Align explicit raw M8 by source-pre parent identity, never post row ID."""
    guard=guard or c.guard;guard();_role(role)
    pre=_frame(role,source_pre_frame,'source',base.get('_canonical_order',False))
    keys=['protocol','content_id','label_id']
    c.require(pre.groupby(keys,observed=True).size().sort_index().equals(base['source'].groupby(keys,observed=True).size().sort_index()),
        'source pre/post have same cohort, independent ordering')
    parents=pre.visit_token.astype(str).tolist();expected=[(p,v) for p in parents for v in range(8)]
    if isinstance(views,pd.DataFrame):
        c.require(set(IDENTITY+['view']+POS)<=set(views),'explicit raw generated M8 identity/feature columns')
        c.require(len(views)==1152 and not views.duplicated(['visit_token','view']).any(),'unique raw M8 row identities')
        index=pd.MultiIndex.from_tuples(expected,names=['visit_token','view'])
        ordered=views.set_index(['visit_token','view']).loc[index].reset_index()
        for key in ('protocol','content_id','label_id'):
            c.require(np.array_equal(ordered[key].to_numpy(),np.repeat(pre[key].to_numpy(),8)),
                'generated metadata agrees with its own source-pre parent '+key)
        raw=torch.as_tensor(ordered[POS].to_numpy(np.float64),device=base['mu'].device,dtype=torch.float64)
    elif isinstance(views,dict) and 'features' in views:
        row_keys=[(str(p),int(v)) for p,v in views['row_keys']]
        c.require(len(row_keys)==len(set(row_keys))==1152 and set(row_keys)==set(expected),
            'complete unique explicit parent/view bridge, no positional fallback')
        raw=views['features'];c.require(torch.is_tensor(raw) and raw.shape==(1152,167),'rank-two raw M8 feature tensor')
        lookup={key:i for i,key in enumerate(row_keys)}
        index=torch.tensor([lookup[key] for key in expected],device=raw.device,dtype=torch.long)
        raw=raw[index]
    else:
        c.require(isinstance(views,dict) and set(views)==set(parents),'exact independent source-pre parent keys')
        for parent in parents:
            value=views[parent];c.require(torch.is_tensor(value) and value.shape==(8,167),
                'each generated parent has raw rank-two8x167 views')
        raw=torch.stack([views[p][v] for p,v in expected])
    mu,scale=base['mu'],base['scale']
    c.require(raw.shape==(1152,167) and raw.dtype==torch.float64 and raw.device==mu.device
        and bool(torch.isfinite(raw).all()) and (synthetic or raw.is_cuda),'finite original CUDA64 raw M8, no clipping')
    records=pre[IDENTITY].to_dict('records');members=[]
    for row in records:
        for view in range(8):members.append(_member(row,len(members),'native-P',view))
    labels=torch.tensor([m['class_id'] for m in members],device=mu.device,dtype=torch.long)
    return dict(x=(raw-mu)/scale,y=labels,members=members,raw_parent_keys=parents,pre=pre)


def build_risks(role,base,source_pre_frame,new_views,*,guard=None,synthetic=False):
    """Original S plus three same-target small risks; no generator or fitting."""
    guard=guard or c.guard;guard();_role(role)
    c.require(base['role']==role and set(new_views)==set(ARMS[1:]),'same scope and all three fixed native-material methods')
    strong=base['canonical_S'];_quality(strong,336,synthetic=synthetic)
    result={'S':strong};mu,scale=base['mu'],base['scale']
    for arm in ARMS[1:]:
        guard();native=native_from_views(role,base,source_pre_frame,new_views[arm],guard=guard,synthetic=synthetic)
        pre=native['pre'];premass,prey=weights(pre,base['cp'],role['missing'],device=mu.device)
        c.require(torch.equal(native['y'],prey[:144].repeat_interleave(8)),'native labels follow their pre parents')
        # Preserve original floating arithmetic order, including .9*old mass.
        nm=(.1*premass[:144]/8).repeat_interleave(8)
        value=dict(x=torch.cat([strong['x'][:144],strong['x'][144:288],native['x'],strong['x'][288:]]),
            y=torch.cat([strong['y'][:144],strong['y'][144:288],native['y'],strong['y'][288:]]),
            mass=torch.cat([strong['mass'][:144],.9*strong['mass'][144:288],nm,strong['mass'][288:]]),
            members=deepcopy(strong['members'][:288])+deepcopy(native['members'])+deepcopy(strong['members'][288:]))
        for i,m in enumerate(value['members']):m['row_index']=i
        _certify(value,mu,scale,synthetic=synthetic)
        c.require(abs(float(value['mass'][288:1440].sum())-1/30)<1e-12
            and torch.equal(value['x'][:288],strong['x'][:288])
            and torch.equal(value['x'][1440:],strong['x'][288:]),'only N values and predeclared small quality replace A mass')
        result[arm]=value
    audit_risks(role,result,synthetic=synthetic)
    return result


def audit_risks(role,risks,*,synthetic=False):
    c.require(set(risks)==set(ARMS),'four original S/K00/K11/PERM risks')
    rows=[]
    for arm in ARMS:
        data=risks[arm];native=arm!='S';_quality(data,1488 if native else 336,synthetic=synthetic)
        slots={'X':(0,144),'A':(144,288),'T':(1440,1488) if native else (288,336)}
        if native:slots['N']=(288,1440)
        classes=[]
        for y in range(6):
            missing=y in role['missing'];expected=dict(X=.5 if missing else .25,A=.5 if missing else .25,T=0. if missing else .5)
            if native:expected['A']*=.9;expected['N']=.05 if missing else .025
            actual={key:float(data['mass'][a:b][data['y'][a:b].eq(y)].sum()) for key,(a,b) in slots.items()}
            c.require(all(abs(actual[k]-expected[k]/6)<1e-12 for k in slots),'original class/slot quality '+arm)
            classes.append(dict(class_id=y,is_U=missing,slot_mass=actual))
        rows.append(dict(arm=arm,rows=len(data['x']),total_mass=float(data['mass'].sum()),
            N_mass=float(data['mass'][288:1440].sum()) if native else 0.,classes=classes,
            risk_fingerprint=data['risk_fingerprint'],training_fingerprint=data['training_fingerprint'],
            identity_fingerprint=data['identity_fingerprint']))
    return dict(passed=True,role_id=role['id'],risks=rows,dimensions=167,M=8,t=4.,lambda_x=.0025,
        bias_regularized=False,weighted_CE_sum=True,extra_division=False,no_new_kernel_or_LR_fit=True,
        source_pre_post_order_independent=True,A_is_CORAL_source_post=True)


def engineering(guard=None):
    """Artificial CUDA64 frames only; old algebra and identities are replayed."""
    guard=guard or (lambda:None);start=time.perf_counter();guard()
    c.require(torch.cuda.is_available(),'CUDA64 synthetic engineering')
    generator=np.random.default_rng(2026110511);train=[f'c{y}-{j}' for y in range(6) for j in range(3)]
    missing=[0,3];covered=[v for v in train if int(v[1]) not in missing]
    role=dict(id='source/synthetic/rotation',kind='source',level='source',target='pt',query_deployment='pt',
        excluded_deployment='excluded',sources=['s0','s1'],missing=missing,train_contents=train,
        C_contents=covered,U_contents=[v for v in train if v not in covered],validation_contents=[f'q{y}' for y in range(6)])
    def frame(protocols,contents,side):
        rows=[]
        for proto in protocols:
            for content in contents:
                y=int(content[1])
                for rep in range(4):
                    value=generator.normal(size=167);value[-1]=7.
                    rows.append(dict(visit_token=f'{side}/{proto}/{content}/{rep}',protocol=proto,content_id=content,
                        label_id=LABELS[y],**dict(zip(POS,value))))
        return pd.DataFrame(rows)
    post=frame(role['sources'],train,'post');pre=frame(role['sources'],train,'pre').iloc[::-1].reset_index(drop=True)
    cp=frame(['pt'],covered,'post');base=baseline(role,post,cp,source_pre=pre,guard=guard,synthetic=True)
    raw=torch.as_tensor(post[POS].to_numpy(np.float64),device='cuda',dtype=torch.float64)
    cr=torch.as_tensor(cp[POS].to_numpy(np.float64),device='cuda',dtype=torch.float64)
    # Independent literal original CC1 coordinate definition, not stored-core reuse.
    original_train=torch.cat([raw,cr]);mu=original_train.mean(0);sd=original_train.std(0,unbiased=False)
    scale=torch.where(sd<=1e-12,1.,sd);x,cx=(raw-mu)/scale,(cr-mu)/scale
    aux=x.clone();eye=torch.eye(167,device='cuda',dtype=torch.float64);bm=cx.mean(0)
    bc=(cx-bm).T@(cx-bm)/(len(cx)-1)
    def old_root(a,power):
        e,v=torch.linalg.eigh((a+a.T)/2);return (v*e.pow(power))@v.T
    right=old_root(bc+eye,.5)
    ys=post.label_id.map(dict(zip(LABELS,range(6)))).to_numpy()
    for proto in sorted(post.protocol.unique()):
        ix=np.flatnonzero(post.protocol.eq(proto).to_numpy());a=x[ix][~np.isin(ys[ix],missing)]
        am=a.mean(0);ac=(a-am).T@(a-am)/(len(a)-1)
        aux[ix]=(x[ix]-am)@(old_root(ac+eye,-.5)@right)+bm
    expected=torch.cat([x,aux,cx]);coordinate_error=float((expected-base['S']['x']).abs().max())
    c.require(torch.equal(mu,base['mu']) and torch.equal(scale,base['scale']) and coordinate_error<1e-10,
        'original baseline coordinates and CORAL replay')
    c.require(float(base['scale'][-1])==1.,'constant coordinate fallback remains one')
    views={}
    for j,arm in enumerate(ARMS[1:]):
        views[arm]={str(row.visit_token):torch.as_tensor(generator.normal(size=(8,167))+j*.01,device='cuda',dtype=torch.float64)
                    for row in pre.itertuples(index=False)}
    risks=build_risks(role,base,pre,views,guard=guard,synthetic=True);audit=audit_risks(role,risks,synthetic=True)
    c.require([m['parent_token'] for m in risks['K00P']['members'][288:1440:8]]==pre.visit_token.tolist(),
        'N order follows independently reversed pre, never source-post')
    keylist=[(str(row.visit_token),v) for row in pre.itertuples(index=False) for v in range(8)]
    rawviews=torch.stack([views['K00P'][p][v] for p,v in keylist]);permutation=torch.arange(1151,-1,-1,device='cuda')
    scrambled=dict(features=rawviews[permutation],row_keys=list(reversed(keylist)))
    rebuilt=native_from_views(role,base,pre,scrambled,guard=guard,synthetic=True)
    c.require(torch.equal(rebuilt['x'],risks['K00P']['x'][288:1440]),'explicit scrambled M8 parent bridge recovers same bytes')
    canonical=baseline(role,post.iloc[::-1],cp,source_pre=pre,canonical_order=True,guard=guard,synthetic=True)
    c.require(canonical['source'][['protocol','visit_token']].equals(post.sort_values(['protocol','visit_token'],kind='stable').reset_index(drop=True)[['protocol','visit_token']]),
        'new source sides have predeclared canonical order; C producer order unchanged')
    c.require(canonical['cp'][IDENTITY].equals(cp[IDENTITY]),'targetC producer order preserved')
    bad=dict(scrambled);bad['row_keys']=list(scrambled['row_keys']);bad['row_keys'][0]=bad['row_keys'][1]
    rejected=False
    try:native_from_views(role,base,pre,bad,guard=guard,synthetic=True)
    except RuntimeError:rejected=True
    c.require(rejected,'duplicate native view bridge rejected')
    # Neither a different pre scale nor a pre-derived A slot may silently enter
    # the original S target. Its numerical fingerprint is order-sensitive.
    reordered=baseline(role,post.iloc[::-1],cp,source_pre=pre,guard=guard,synthetic=True)
    c.require(reordered['S']['risk_fingerprint']!=base['S']['risk_fingerprint'],
        'historical fingerprints reject a source-post row-order substitution')
    badcp=cp.copy();left,right_index=badcp.index[0],badcp.index[12]
    badcp.loc[left,'label_id'],badcp.loc[right_index,'label_id']=badcp.loc[right_index,'label_id'],badcp.loc[left,'label_id']
    label_rejected=False
    try:baseline(role,post,badcp,guard=guard,synthetic=True)
    except RuntimeError:label_rejected=True
    c.require(label_rejected,'inconsistent content labels cannot define a new risk')
    return dict(passed=True,synthetic_only=True,CUDA64=True,real_payload_reads=0,new_kernel_fits=0,new_LR_fits=0,
        original_coordinate_max_error=coordinate_error,source_pre_post_independent_order=True,
        A_is_CORAL_source_post=True,S_rows=336,P_rows=1488,source_rows=144,target_C_rows=48,
        total_mass1=True,each_class_one_sixth=True,N_mass_one_thirtieth=True,original_t4_L2=.0025,bias_free=True,
        source_canonical_order_explicit=True,C_order_preserved=True,M8_explicit_identity_reorder_exact=True,
        duplicate_M8_identity_rejected=True,constant_coordinate_fallback=True,
        fingerprint_order_sensitive=True,inconsistent_content_labels_rejected=True,
        fingerprints_distinguish_materials=len({risks[a]['risk_fingerprint'] for a in ARMS[1:]})==3,
        audit=audit,seconds=time.perf_counter()-start)
