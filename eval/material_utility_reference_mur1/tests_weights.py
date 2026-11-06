"""Synthetic CUDA64 risk, bounded-parent-policy and protection tests only."""
from __future__ import annotations

import copy
import hashlib
import json
import numpy as np
import torch
import torch.nn.functional as F
try:
    from . import tests_bridge,source_parent_bridge,weight_policy,protect
except ImportError:
    import tests_bridge,source_parent_bridge,weight_policy,protect


def synthetic_permutation_seed():
    """Independent manifest JSON/SHA/RNG replay, with no CUDA operations."""
    cases=[]
    for scope_id, label, deployment, contents in [
        ('synthetic/source', 2, 'trojan', ['content-c','content-a','content-b']),
        ('synthetic/outer', 5, 'vmess', ['content-d','content-b','content-c','content-a']),
        ('synthetic/含非ASCII', 0, 'vless', ['文档乙','文档甲','文档丙']),
    ]:
        seed=2026103102
        # Deliberately do not call the production helper for the expectation.
        raw=json.dumps([seed,scope_id,label,deployment],ensure_ascii=False,
                       sort_keys=True,separators=(',',':')).encode('utf-8')
        expected_seed=int(hashlib.sha256(raw).hexdigest()[:16],16)
        sequence=np.random.default_rng(expected_seed).permutation(sorted(contents)).tolist()
        expected={sequence[j]:sequence[(j+1)%len(sequence)] for j in range(len(sequence))}
        actual,derived=weight_policy.content_cycle(scope_id,label,deployment,contents,seed)
        weight_policy.require(derived==expected_seed and actual==expected,
                              'independent manifest canonical JSON, hex endian and content-cycle replay')
        wrong_raw=('%d|%s|%d|%s'%(seed,scope_id,label,deployment)).encode('utf-8')
        old_wrong_seed=int.from_bytes(hashlib.sha256(wrong_raw).digest()[:8],'little')
        weight_policy.require(expected_seed!=old_wrong_seed,'test distinguishes former incompatible seed definition')
        cases.append(dict(scope_id=scope_id,class_id=label,source_deployment=deployment,
                          derived_seed=derived,content_cycle=actual))
    return dict(passed=True,synthetic=True,cases=cases,independent_canonical_json_sha_replay=True,
                non_ascii_case=True,CUDA_operations=0,real_data_reads=0,model_fits=0,file_writes=0)


def fixture(level='source',kind='P',cuda=True):
    weight_policy.require(cuda and torch.cuda.is_available(), 'CUDA64 synthetic acceptance; no numerical CPU fallback')
    scope,post,p,g,raw=tests_bridge.fixture(level)
    bridge,_=source_parent_bridge.build_bridge(scope,post,p,g,raw)
    spec=source_parent_bridge.scope_spec(scope);n=spec['parents'];nc=spec['target_C'];device='cuda:0'
    generator=torch.Generator(device=device);generator.manual_seed(2026103104+(kind=='G'))
    x_source=torch.randn((n,167),device=device,dtype=torch.float64,generator=generator)*.2
    post_index={row['post_visit_token']:int(row['post_row_index']) for row in bridge}
    pre_post={row['pre_visit_token']:row['post_visit_token'] for row in bridge}
    native=p if kind=='P' else g
    native_x=torch.stack([x_source[post_index[pre_post[row['parent_token']]]]
                         +torch.randn(167,device=device,dtype=torch.float64,generator=generator)*.1
                         +(.01*int(row['view'])) for row in native])
    source_y=torch.tensor([row['class_id'] for row in post],device=device,dtype=torch.long)
    native_y=torch.tensor([row['class_id'] for row in native],device=device,dtype=torch.long)
    labels=[label for label in range(6) if label not in scope['missing']]
    target_y=torch.tensor([label for label in labels for _ in range(nc//4)],device=device,dtype=torch.long)
    target_x=torch.randn((nc,167),device=device,dtype=torch.float64,generator=generator)*.2
    target=[dict(parent_token='synthetic-target-%d'%i,source_deployment=scope['target'],
        content_id='synthetic-target-content-%d'%(i//4),class_id=int(target_y[i]),view=-1) for i in range(nc)]
    x=torch.cat([x_source,x_source+.03,native_x,target_x]);y=torch.cat([source_y,source_y,native_y,target_y])
    missing=torch.isin(source_y,torch.tensor(scope['missing'],device=device))
    native_missing=torch.isin(native_y,torch.tensor(scope['missing'],device=device))
    mass=torch.cat([torch.where(missing,.5,.25).double()/n,
                    torch.where(missing,.45,.225).double()/n,
                    torch.where(native_missing,.05,.025).double()/(n*8),
                    torch.full((nc,),1/(3*nc),device=device,dtype=torch.float64)])
    # Construct original coefficients in float64, not through float32 literals.
    mass[:n]=torch.tensor([.5 if int(label) in scope['missing'] else .25 for label in source_y],device=device,dtype=torch.float64)/n
    mass[n:2*n]=torch.tensor([.45 if int(label) in scope['missing'] else .225 for label in source_y],device=device,dtype=torch.float64)/n
    mass[2*n:10*n]=torch.tensor([.05 if int(label) in scope['missing'] else .025 for label in native_y],device=device,dtype=torch.float64)/(n*8)
    members=copy.deepcopy([*post,*post,*native,*target])
    for i,row in enumerate(members):row['row_index']=i
    data=dict(x=x,y=y,mass=mass,members=members,mu=torch.zeros(167,device=device,dtype=torch.float64),
              scale=torch.ones(167,device=device,dtype=torch.float64),t=4.,training_fingerprint='synthetic-old-fingerprint')
    teacher=dict(weight=torch.randn((6,167),device=device,dtype=torch.float64,generator=generator)*.08,
                 bias=torch.arange(6,device=device,dtype=torch.float64)*.01,
                 mu=data['mu'],scale=data['scale'])
    return scope,data,bridge,teacher


def run(cuda=True):
    require=weight_policy.require;outcomes=[];negative=[]
    seed_replay=synthetic_permutation_seed()
    for level in ('source','outer'):
        scope,data,bridge,teacher=fixture(level,'P',cuda)
        original={key:data[key].clone() for key in ('x','y','mass','mu','scale')};members=copy.deepcopy(data['members'])
        variants={}
        for psi in (-1,0,1):
            changed,detail=weight_policy.build(scope,data,bridge,teacher,kind='P',family='utility',psi=psi)
            require(detail['quality']['passed'] and detail['parent_count']==len(bridge),'all policy directions accepted')
            require((changed is data)==(psi==0),'uniform exact original-object alias')
            if psi!=0:require('training_fingerprint' not in changed,'new mass cannot inherit old fingerprint authority')
            variants[psi]=(changed,detail)
        plus,detail=variants[1];minus,_=variants[-1]
        n=144 if level=='source' else 288
        require(float(((plus['mass'][2*n:10*n]+minus['mass'][2*n:10*n])-2*data['mass'][2*n:10*n]).abs().max())<1e-15,
                'opposite policy signs yield complementary bounded ratios')
        shuffled,shuffle_detail=weight_policy.permute(scope,data,plus,bridge,detail)
        again,again_detail=weight_policy.permute(scope,data,plus,bridge,detail)
        require(torch.equal(shuffled['mass'],again['mass']) and shuffle_detail['parent_rows']==again_detail['parent_rows'],
                'fixed seeded permutation deterministic')
        for (label,deployment), cell in __import__('itertools').groupby(
                sorted(shuffle_detail['parent_rows'],key=lambda row:(row['class_id'],row['source_deployment'])),
                key=lambda row:(row['class_id'],row['source_deployment'])):
            cell=list(cell);contents=sorted({row['content_id'] for row in cell})
            raw=json.dumps([2026103102,scope['id'],label,deployment],ensure_ascii=False,
                           sort_keys=True,separators=(',',':')).encode('utf-8')
            independent_seed=int(hashlib.sha256(raw).hexdigest()[:16],16)
            order=np.random.default_rng(independent_seed).permutation(contents).tolist()
            expected={order[j]:order[(j+1)%len(order)] for j in range(len(order))}
            require(all(row['donor_content_id']==expected[row['content_id']] for row in cell),
                    'actual multiplier assignment follows independent manifest content-cycle replay')
        require(not torch.equal(shuffled['mass'],plus['mass']),'nonconstant synthetic assignment genuinely permuted')
        zero_shuffle,zero_detail=weight_policy.permute(scope,data,data,bridge,variants[0][1])
        require(zero_shuffle is data and zero_detail['uniform_exact_alias'],'uniform permutation is exact no-op')
        difficult,difficulty_detail=weight_policy.build(scope,data,bridge,teacher,kind='P',family='difficulty',psi=1)
        require(difficulty_detail['family']=='difficulty','matched ordinary post difficulty family')
        protection=protect.build(scope,data,teacher);nu=protection['protect_mass'];prob=protection['teacher_prob']
        require(protection['audit']['passed'] and prob.shape==(len(data['x']),6)
                and float((prob.sum(1)-1.).abs().max())<1e-12,'all original rows have valid teacher probabilities')
        for label in range(6):
            sx=nu[:n][data['y'][:n]==label].sum();tx=nu[10*n:][data['y'][10*n:]==label].sum()
            require(abs(float(sx+tx)-1/6)<1e-12,'each protect true class mass1/6')
            if label not in scope['missing']:require(abs(float(tx-2*sx))<1e-12,'C protect X:T ratio1:2')
        require(bool((nu[n:10*n]==0).all()),'A/native excluded exactly from KL')
        raw_score=data['x']@teacher['weight'].T+teacher['bias']
        require(float((raw_score.log_softmax(1).exp()-prob).abs().max())<1e-15,'teacher same original coordinate')
        # Independent original KL and its folded target objective, no fitting.
        logits=raw_score*.73+.04;logp=logits.log_softmax(1);tau=.05
        hard=(data['mass']*F.cross_entropy(logits,data['y'],reduction='none')).sum()
        kl=(nu[:,None]*prob*(protection['teacher_log_prob']-logp)).sum()
        a=data['mass']+tau*nu
        q=(data['mass'][:,None]*F.one_hot(data['y'],6)+tau*nu[:,None]*prob)/a[:,None]
        folded=-(a[:,None]*q*logp).sum()+tau*protection['reference_entropy_constant']
        require(abs(float(hard+tau*kl-folded))<1e-12 and abs(float(a.sum())-1.05)<1e-12,
                'original hardCE+KL equals nonrenormalized soft folding plus entropy constant')
        constant=dict(teacher,weight=torch.zeros_like(teacher['weight']),bias=torch.zeros_like(teacher['bias']))
        const,cd=weight_policy.build(scope,data,bridge,constant,kind='P',family='utility',psi=1)
        require(torch.equal(const['mass'],data['mass']) and all(row['constant_score'] for row in cd['cells']),
                'constant classifier produces zero score and unit weights')
        require(all(torch.equal(data[key],value) for key,value in original.items()) and data['members']==members,
                'all original arrays and members immutable')
        outcomes.append(dict(level=level,parents=len(bridge),risk_rows=len(data['x']),
                             protect_visits=protection['audit']['visits'],folded_objective_error=abs(float(hard+tau*kl-folded)),
                             ratio_min=detail['quality']['min_ratio'],ratio_max=detail['quality']['max_ratio']))
    scope,data,bridge,teacher=fixture('source','G',cuda)
    changed,detail=weight_policy.build(scope,data,bridge,teacher,kind='G',family='utility',psi=-1)
    require(detail['kind']=='G' and detail['quality']['passed'],'G uses own native row order and values')
    def rejected(name,fn):
        try:fn()
        except (RuntimeError,ValueError,TypeError):negative.append(name)
        else:raise RuntimeError('MUR1 invalid synthetic policy accepted: '+name)
    rejected('unregistered-psi',lambda:weight_policy.build(scope,data,bridge,teacher,kind='G',family='utility',psi=2))
    rejected('G-post-difficulty-not-registered',lambda:weight_policy.build(scope,data,bridge,teacher,kind='G',family='difficulty',psi=1))
    bad=dict(teacher,weight=teacher['weight'].clone());bad['weight'][0,0]=float('nan')
    rejected('nonfinite-teacher',lambda:weight_policy.build(scope,data,bridge,bad,kind='G',family='utility',psi=1))
    badbridge=copy.deepcopy(bridge);badbridge[0]['post_visit_token']='wrong'
    rejected('wrong-post-identity',lambda:weight_policy.build(scope,data,badbridge,teacher,kind='G',family='utility',psi=1))
    rejected('nonfixed-permutation-seed',lambda:weight_policy.permute(scope,data,data,bridge,seed=1))
    require(len(negative)==5,'all weight negative cases')
    return dict(passed=True,synthetic=True,device='CUDA float64',scopes=outcomes,
                G_own_native_case=True,negative_cases=negative,permutation_seed_replay=seed_replay,
                model_fits=0,real_data_reads=0,file_writes=0)
