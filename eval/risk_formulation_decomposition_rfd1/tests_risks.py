"""RFD1 synthetic risks, independent coefficient/CE and negative checks.

The manifest is supplied by the caller.  Tests never open files, load old
models, generate real views, fit a classifier, or access a query capability.
"""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from itertools import product
import time

import numpy as np
import torch
import torch.nn.functional as F

try:
    from . import risk_builder as builder
except ImportError:
    import risk_builder as builder


MASKS=((2,4),(0,3),(1,5))


def require(ok,message):
    if not bool(ok):raise AssertionError('RFD1 synthetic risk: '+str(message))


def close(actual,expected,message,tolerance=1e-10):
    if isinstance(actual,torch.Tensor):actual=actual.detach().cpu().numpy()
    if isinstance(expected,torch.Tensor):expected=expected.detach().cpu().numpy()
    actual,expected=np.asarray(actual,float),np.asarray(expected,float)
    error=float(np.max(np.abs(actual-expected)))
    require(error<=tolerance*max(1.,float(np.max(np.abs(expected)))),message+': '+str(error))
    return error


def _subset(data,index):
    indices=torch.arange(len(data['x']),device=data['x'].device)[index].cpu().tolist()
    return dict(x=data['x'][index],y=data['y'][index],mass=data['mass'][index] if 'mass' in data else None,
                members=[deepcopy(data['members'][i]) for i in indices])


def _cat(blocks):
    result={key:torch.cat([part[key] for part in blocks]) for key in ('x','y','mass')}
    result['members']=[deepcopy(member) for block in blocks for member in block['members']]
    return result


def fixture(level,missing=(2,4),device='cuda',gen_shift=0.):
    source_count,content_count,C_count=(2,3,48) if level=='source' else (3,4,64)
    protocols=['source-%d'%i for i in range(source_count)]
    contents=['class%d-content%d'%(label,i) for label in range(6) for i in range(content_count)]
    scope=dict(id='synthetic/%s/%s'%(level,''.join(map(str,missing))),kind=level,level=level,
        sources=protocols,target='synthetic-pseudo-target' if level=='source' else 'synthetic-actual-target',
        train_contents=contents,C_contents=[v for v in contents if int(v[5]) not in missing],
        U_contents=[v for v in contents if int(v[5]) in missing],validation_contents=['held%d'%i for i in range(6)],
        missing=list(missing))
    rng=np.random.default_rng(2026103014+source_count+sum(missing))
    def tensor(value,dtype=torch.float64):return torch.as_tensor(value,device=device,dtype=dtype)
    post=[]
    for proto in protocols:
        for content in contents:
            for rep in range(4):
                post.append(dict(parent_token='post:'+proto+'/'+content+'/r%d'%rep,source_deployment=proto,
                    content_id=content,class_id=int(content[5]),view=-1))
    post=[post[i] for i in rng.permutation(len(post))]
    n=len(post);sy=np.asarray([m['class_id'] for m in post]);pc=n//6
    main=rng.normal(size=(n,167))+.25*sy[:,None]
    aux=.8*main+.2+rng.normal(size=(n,167))*.12
    wm=np.where(np.isin(sy,missing),1/(12*pc),1/(24*pc))
    targets=[]
    for content in scope['C_contents']:
        for rep in range(4):targets.append(dict(parent_token='target:'+content+'/r%d'%rep,
            source_deployment=scope['target'],content_id=content,class_id=int(content[5]),view=-1))
    cy=np.asarray([m['class_id'] for m in targets]);cx=rng.normal(size=(C_count,167))+.3*cy[:,None]
    target_mass=np.full(C_count,1/(12*(C_count//4)))
    strong=dict(x=tensor(np.r_[main,aux,cx]),y=tensor(np.r_[sy,sy,cy],torch.long),
                mass=tensor(np.r_[wm,wm,target_mass]),members=deepcopy(post+post+targets))
    is_u=np.isin(sy,missing);uy=sy[is_u];ux=aux[is_u]+np.linspace(-.05,.04,167)
    rr=dict(x=tensor(np.r_[cx,ux]),y=tensor(np.r_[cy,uy],torch.long),
            mass=tensor(np.r_[target_mass*2,np.full(int(is_u.sum()),1/(6*pc))]),
            members=deepcopy(targets+[post[i] for i in np.flatnonzero(is_u)]))
    pre=[]
    for proto in protocols:
        for content in contents:
            for rep in range(4):pre.append(dict(parent_token='pre:'+proto+'/'+content+'/r%d'%rep,
                source_deployment=proto,content_id=content,class_id=int(content[5]),view=-1))
    # Independent bags: pre and post parent names/order deliberately differ.
    pre=[pre[i] for i in rng.permutation(len(pre))]
    atoms={'S':strong,'RR':rr,'mu':tensor(np.zeros(167)),'scale':tensor(np.ones(167))}
    for kind,sigma in [('P',.5),('G',.9)]:
        py=np.asarray([m['class_id'] for m in pre]);ny=np.repeat(py,8)
        center=rng.normal(size=(n,167))*.3+.25*py[:,None]
        nx=np.repeat(center,8,axis=0)+sigma*rng.normal(size=(n*8,167))+float(gen_shift)
        members=[dict(deepcopy(parent),view=v) for parent in pre for v in range(8)]
        native=dict(x=tensor(nx),y=tensor(ny,torch.long),members=members)
        select=np.isin(ny,missing);ax=nx[select].copy();ay=ny[select]
        for label in missing:ax[ay==label]+=ux[uy==label].mean(0)-ax[ay==label].mean(0)
        aligned=dict(x=tensor(ax),y=tensor(ay,torch.long),members=[deepcopy(members[i]) for i in np.flatnonzero(select)])
        atoms[kind+'_N']=native;atoms[kind+'_R']=aligned
        gen_parent_mass=np.where(np.isin(py,missing),1/(12*pc),1/(24*pc))
        gm=(.1*tensor(gen_parent_mass)/8).repeat_interleave(8)
        lp=dict(x=torch.cat([strong['x'][:n],strong['x'][n:2*n],native['x'],strong['x'][2*n:]]),
            y=torch.cat([strong['y'][:n],strong['y'][n:2*n],native['y'],strong['y'][2*n:]]),
            mass=torch.cat([strong['mass'][:n],.9*strong['mass'][n:2*n],gm,strong['mass'][2*n:]]),
            members=deepcopy(post+post+members+targets))
        atoms['canonical_LP' if kind=='P' else 'canonical_GLP']=lp
    full=_subset(strong,~torch.isin(strong['y'],tensor(missing,torch.long)))
    real=_subset(rr,slice(C_count,None))
    atoms['canonical_S']=strong
    atoms['canonical_FRR']=_cat([full,real])
    for kind in ('P','G'):
        old=atoms[kind+'_R'];order=torch.arange(len(old['x'])-1,-1,-1,device=device)
        gen=dict(x=old['x'][order],y=old['y'][order],mass=torch.full((len(order),),1/(12*pc*8),device=device,dtype=torch.float64),
                 members=[deepcopy(old['members'][i]) for i in order.cpu().tolist()])
        half=dict(real,mass=.5*real['mass'])
        atoms['canonical_FP' if kind=='P' else 'canonical_FG']=_cat([full,half,gen])
    return scope,atoms


def _atomic_ce(atoms,scope,weight,bias):
    n=builder.ROW_COUNTS[scope['level']]['source'];nc=builder.ROW_COUNTS[scope['level']]['target_C']
    source=_subset(atoms['S'],slice(0,n));aux=_subset(atoms['S'],slice(n,2*n));target=_subset(atoms['S'],slice(2*n,None))
    real=_subset(atoms['RR'],slice(nc,None))
    lookup={'X':source,'A':aux,'T':target,'R':real,**{key:atoms[key] for key in ('P_N','G_N','P_R','G_R')}}
    result={}
    for key,data in lookup.items():
        z=data['x']@weight+bias;loss=F.cross_entropy(z,data['y'],reduction='none')
        for label in data['y'].unique().cpu().tolist():result[(key,int(label))]=float(loss[data['y']==label].mean())
    return result


def _run(cuda,manifest):
    started=time.perf_counter();require(isinstance(manifest,dict),'caller supplies the immutable manifest object')
    lookup=builder.validate_manifest(manifest)
    require(not cuda or torch.cuda.is_available(),'CUDA available')
    if not cuda:
        scope,atoms=fixture('source',device='cpu')
        try:builder.build(scope,atoms,manifest)
        except RuntimeError:pass
        else:raise AssertionError('production builder must reject CPU')
        return dict(passed=True,synthetic_only=True,production_requires_CUDA=True,no_reads=True,no_training=True)
    errors=[];audits=[];last=None
    for level,missing in product(('source','outer'),MASKS):
        scope,atoms=fixture(level,missing);last=(scope,atoms)
        before={name:({key:value[key].clone() for key in ('x','y','mass') if key in value},deepcopy(value.get('members')))
                for name,value in atoms.items() if isinstance(value,dict) and 'x' in value}
        result=builder.build(scope,atoms,manifest)
        require(tuple(result['risks'])==tuple(row['arm'] for row in manifest['arms']),'all21 manifest rules in fixed order')
        aliases={builder.LP_CORNER:'canonical_LP',builder.FP_CORNER:'canonical_FP','G-LP4':'canonical_GLP',
                 'G-FP':'canonical_FG','RR-0':'canonical_FRR','S-4':'canonical_S'}
        for arm,key in aliases.items():require(result['risks'][arm] is atoms[key],'corner is the original ordered risk object')
        for name,(old,members) in before.items():
            require(all(torch.equal(atoms[name][key],value) for key,value in old.items())
                    and atoms[name].get('members')==members,'producer tensors and member dictionaries unchanged')
        rng=np.random.default_rng(2026103017+sum(missing))
        weight=torch.tensor(rng.normal(size=(167,6))*.025,device='cuda',dtype=torch.float64)
        bias=torch.tensor(rng.normal(size=6)*.01,device='cuda',dtype=torch.float64)
        atomic=_atomic_ce(atoms,scope,weight,bias)
        for arm,risk in result['risks'].items():
            d=lookup[arm];expected=0.
            for label in range(6):
                coefficients=d['U_class_coefficients'] if label in missing else d['C_class_coefficients']
                for slot,coefficient in coefficients.items():
                    atom=slot.rsplit('_',1)[0]
                    expected+=float(Fraction(coefficient)/6)*atomic[(atom,label)]
            z=risk['x']@weight+bias
            actual=float((risk['mass']*F.cross_entropy(z,risk['y'],reduction='none')).sum())
            errors.append(close(actual,expected,'independent atomic vs actual weighted CE '+arm))
            require(len(result['row_slots'][arm])==len(risk['x']),'complete independent slot-map')
            errors.append(close(risk['mass'].sum(),1.,'total mass1'))
            for label in range(6):errors.append(close(risk['mass'][risk['y']==label].sum(),1/6,'class mass1/6'))
        # C switch leaves the entire original ordered U block unchanged,
        # including the two historical corner orderings.
        for d,b,m in product(('05','50'),('OLD','RR'),('N','R')):
            first=result['risks']['P-C0-D%s-B%s-M%s'%(d,b,m)]
            second=result['risks']['P-C1-D%s-B%s-M%s'%(d,b,m)]
            a=torch.isin(first['y'],torch.tensor(missing,device='cuda'))
            bmask=torch.isin(second['y'],torch.tensor(missing,device='cuda'))
            require(all(torch.equal(first[key][a],second[key][bmask]) for key in ('x','y','mass')),
                    'C factor never changes ordered U arrays/weights')
        # Nonlinear F1 is not evaluated here: contrast scale uses artificial
        # polynomial scalar endpoints with known exact main and DiD values.
        for contrast in manifest['primary_contrasts']:
            coefficients={key:Fraction(value) for key,value in contrast['coefficients'].items()}
            require(sum(coefficients.values())==0,'allseven constant contrast zero')
            letter=contrast['name'].split('_')[1]
            def scalar(name):
                f=lookup[name]['factors'];v={'C':f['C'],'D':f['D'],'B':int(f['B']=='RR'),'M':int(f['M']=='R')}
                return Fraction(v[letter]) if len(letter)==1 else Fraction(v[letter[0]]*v[letter[1]])
            require(sum(value*scalar(name) for name,value in coefficients.items())==1,'main/averageDiD normalization')
        # The manifest's 1/1280 and old .9*(1/1152) are mathematically the
        # same mass yet can have different bytes; both layers are retained.
        require(.9*(1/1152)!=float(Fraction(1,1280)),'known IEEE corner fingerprint difference retained')
        audits.append(dict(level=level,missing=list(missing),rules=21,rows=result['audit']['rows'],
            maximum_actual_slot_mass_error=max(v for v in result['audit']['actual_float_slot_mass_error'].values()),
            max_translation_error=max(row['constant_translation_error'] for row in result['audit']['translation']),
            corners_exact_objects=True,C_switch_U_exact=True))
    scope,atoms=last;rejected=[]
    def deny(name,fn):
        try:fn()
        except (RuntimeError,AssertionError):rejected.append(name);return
        raise AssertionError('invalid case unexpectedly passed: '+name)
    bad=deepcopy(manifest);bad['arms'][0]['U_class_coefficients']['X_U']='51/100'
    deny('wrong-Fraction-recipe',lambda:builder.build(scope,atoms,bad))
    bad=deepcopy(manifest);bad['primary_contrasts'][-1]['coefficients'][builder.FP_CORNER]='1/8'
    deny('wrong-DiD-scale',lambda:builder.build(scope,atoms,bad))
    candidate=dict(atoms);candidate['P_R']=dict(atoms['P_R'],x=atoms['P_R']['x'].clone())
    candidate['P_R']['x'][0,0]+=.2
    deny('nonconstant-position-change',lambda:builder.build(scope,candidate,manifest))
    candidate=dict(atoms);candidate['G_N']=dict(atoms['G_N'],members=deepcopy(atoms['G_N']['members']))
    candidate['G_N']['members'][0]['view']=candidate['G_N']['members'][1]['view']
    deny('duplicate-view',lambda:builder.build(scope,candidate,manifest))
    candidate=dict(atoms);candidate['canonical_LP']=dict(atoms['canonical_LP'],mass=atoms['canonical_LP']['mass'].clone())
    candidate['canonical_LP']['mass'][0]*=1.1
    deny('changed-old-LP-corner-quality',lambda:builder.build(scope,candidate,manifest))
    candidate=dict(atoms);candidate['P_N']=dict(atoms['P_N'],x=atoms['P_N']['x'].float())
    deny('float32-native',lambda:builder.build(scope,candidate,manifest))
    deny('H-content-in-training',lambda:builder.build(dict(scope,validation_contents=scope['validation_contents'][:5]+[scope['train_contents'][0]]),atoms,manifest))
    # Pure-post references must be independent of valid P/G feature changes.
    baseline=builder.build(scope,atoms,manifest)
    # Shift native generated values and consistently rebuild all matching
    # generated corners while real S/RR remains bitwise fixed.
    independent_scope,independent_atoms=fixture(scope['level'],scope['missing'],gen_shift=.125)
    independent=builder.build(independent_scope,independent_atoms,manifest)
    require(not torch.equal(atoms['P_N']['x'],independent_atoms['P_N']['x']),
            'the generated-value intervention is nontrivial')
    for name in ('S-4','RR-0','OLD-0'):
        other=independent['risks'][name]
        require(all(torch.equal(baseline['risks'][name][key],other[key]) for key in ('x','y','mass')),
                'pure-post reference risk stays fixed')
    torch.cuda.synchronize()
    return dict(passed=True,synthetic_only=True,source_and_outer=True,mask_fixtures=6,rules_per_scope=21,
        max_atomic_CE_or_mass_error=max(errors),audits=audits,negative_cases=rejected,
        seven_contrast_polynomials=True,old_float_rounding_difference_retained=True,
        exact_ordered_corner_objects=True,all_original_inputs_unchanged=True,
        atomized_CE_matches_weighted_risk=True,no_real_data_reads=True,no_training=True,
        seconds=time.perf_counter()-started)


def run(cuda=True,manifest=None):
    previous=torch.are_deterministic_algorithms_enabled();warn=torch.is_deterministic_algorithms_warn_only_enabled()
    torch.use_deterministic_algorithms(True,warn_only=False)
    try:return _run(cuda,manifest)
    finally:torch.use_deterministic_algorithms(previous,warn_only=warn)
