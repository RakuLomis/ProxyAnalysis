"""RFD1 post-seal statistics, independent source and outer evidence layers.

The caller supplies already sealed labelled predictions.  This module has no
model, generator, optimizer, training-package or H/query input reader.  Its
only numeric file reader is the explicit independent CPU replay of its own
SHA-bound statistical arrays.  A logical rule is never selected here.
"""
from __future__ import annotations

from fractions import Fraction
from io import BytesIO
from itertools import product
from pathlib import Path
import hashlib
import json
import math
import os
import re
import uuid

import numpy as np
import pandas as pd


VERSION='RFD1-independent-source-outer-factorial-statistics-v1'
PROTOCOLS=('shadowsocks','vless','trojan','vmess')
MASKS={'G0':(2,4),'G1':(0,3),'G2':(1,5)}
LABELS=('bing.com::search_results_view','developer.mozilla.org::document_view',
        'github.com::repository_view','wikipedia.org::article_view',
        'youtube.com::search_results_view','youtube.com::video_playback')
LP='P-C1-D05-BOLD-MN'
FP='P-C0-D50-BRR-MR'
REFERENCES=('S-4',LP,FP,'G-FP')
BOOTSTRAP_SEED=2026103007
DRAWS=10000
COVERAGE=1.-.05/7
TAIL=.05/14
LAYERS={'source':dict(scopes=120,contents=18,contents_per_class=3,visits=288,events=2880,
                      U_events=960,C_events=1920,scope_exposures_per_deployment_mask=10),
        'outer':dict(scopes=60,contents=30,contents_per_class=5,visits=480,events=1440,
                     U_events=480,C_events=960,scope_exposures_per_deployment_mask=5)}
METRICS=('F1_U','F1_C','F1_all','accuracy_U','accuracy_C','accuracy_all',
         'CE_U','CE_C','CE_all','Brier_U','Brier_C','Brier_all',
         'correct_U','correct_C','correct_all','errors_U','errors_C','errors_all',
         'C_to_U','U_to_C','U_internal_wrong','C_internal_wrong')
FLIP_COUNTS=('both_correct','repaired','new_error','both_wrong','changed','wrong_to_wrong_changed',
             'new_U_to_C','repaired_U_to_C','new_C_to_U','repaired_C_to_U',
             'new_U_internal','repaired_U_internal','new_C_internal','repaired_C_internal')


def require(ok,message):
    if not bool(ok):raise RuntimeError('RFD1 full statistics: '+str(message))


def _clean(value):
    if isinstance(value,dict):return {str(key):_clean(item) for key,item in value.items()}
    if isinstance(value,(list,tuple,np.ndarray)):return [_clean(item) for item in value]
    if isinstance(value,np.generic):return _clean(value.item())
    if isinstance(value,float) and not math.isfinite(value):return None
    if isinstance(value,Path):return str(value)
    return value


def _fs(path):
    value=str(Path(path).absolute())
    if os.name=='nt' and not value.startswith('\\\\?\\'):
        value='\\\\?\\UNC\\'+value[2:] if value.startswith('\\\\') else '\\\\?\\'+value
    return Path(value)


def _normal(path):return Path(str(path).removeprefix('\\\\?\\')).resolve()


def _root():
    return _normal(os.environ.get('RFD1_WORKSPACE_ROOT',str(Path(__file__).resolve().parents[2])))


def _relative(path):return _normal(path).relative_to(_root()).as_posix()


def _put(path,payload):
    path=_fs(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        require(path.read_bytes()==payload,'unequal immutable derived output already exists: '+str(path));return
    temporary=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with temporary.open('wb') as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
        for trial in range(8):
            try:os.replace(temporary,path);break
            except PermissionError:
                if trial==7:raise
                import time
                time.sleep(.025*(trial+1))
    finally:
        if temporary.exists():temporary.unlink()


def _json(path,value):
    _put(path,(json.dumps(_clean(value),ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode('utf-8'))


def _csv(path,frame):
    _put(path,frame.to_csv(index=False,lineterminator='\n').encode('utf-8-sig'))


def _array(path,value):
    stream=BytesIO();np.save(stream,value,allow_pickle=False);_put(path,stream.getvalue())


def _sha(path):
    result=hashlib.sha256()
    with _fs(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1048576),b''):result.update(chunk)
    return result.hexdigest()


def _manifest(manifest):
    require(isinstance(manifest,dict) and manifest.get('classes')==6 and manifest.get('dimensions')==167
            and manifest.get('M')==8 and manifest.get('t')==4 and Fraction(manifest.get('lambda_x'))==Fraction(1,400)
            and manifest.get('bias_regularized') is False,'fixed six-class x167 original LR contract')
    rows=manifest.get('arms');require(isinstance(rows,list) and len(rows)==21,'all21 rules')
    arms=tuple(row['arm'] for row in rows);require(len(set(arms))==21,'unique21 rules')
    factors={}
    for c,d,b,m in product((0,1),(0,1),('OLD','RR'),('N','R')):
        name='P-C%d-D%s-B%s-M%s'%(c,'05' if d==0 else '50',b,m)
        factors[name]=dict(C=c,D=d,B=int(b=='RR'),M=int(m=='R'))
    require(set(arms)==set(factors)|{'S-4','RR-0','OLD-0','G-LP4','G-FP'},'full16-factorial/five-reference matrix')
    contrasts=manifest.get('primary_contrasts')
    require(isinstance(contrasts,list) and len(contrasts)==7
            and {row['name'] for row in contrasts}=={'E_C','E_D','E_B','E_M','I_CD','I_DB','I_BM'},'seven fixed contrasts')
    for row in contrasts:
        letters=row['name'].split('_')[1];expected={}
        for name,values in factors.items():
            sign=np.prod([2*values[letter]-1 for letter in letters])
            expected[name]=Fraction(int(sign),8 if len(letters)==1 else 4)
        actual={name:Fraction(value) for name,value in row['coefficients'].items()}
        require(actual==expected and sum(actual.values())==0,'main/average-DiD coefficient units')
    boot=manifest.get('bootstrap',{})
    require(boot.get('seed')==BOOTSTRAP_SEED and boot.get('draws')==DRAWS
            and boot.get('per_layer_comparisons')==7 and Fraction(boot['coverage'])==Fraction(139,140)
            and Fraction(boot['tail_probability'])==Fraction(1,280)
            and boot.get('separate_layer_families') is True,'separate source/outer seven-effect families')
    return arms,factors,contrasts


def _frame(records):
    result=records.copy() if isinstance(records,pd.DataFrame) else pd.DataFrame(records)
    require('level' in result,'explicit source/outer evidence-layer column')
    if 'scope_id' not in result:
        aliases=[key for key in ('source_task_id','role_id') if key in result]
        require(len(aliases)==1,'one unambiguous original scope identity alias')
        result['scope_id']=result[aliases[0]]
    for alias in ('source_task_id','role_id'):
        if alias in result:
            take=result[alias].notna()
            require(result.loc[take,alias].eq(result.loc[take,'scope_id']).all(),'scope identity aliases conflict')
    if 'protocol' not in result:result['protocol']=result['query_deployment']
    return result


def _truth(frame):
    result=frame.label_id.map(dict(zip(LABELS,range(6))))
    require(result.notna().all(),'canonical six business labels')
    return result.to_numpy(np.int64)


def _signature(frame,manifest,level):
    columns=['level','scope_id','arm','query_deployment','group','visit_id','content_id','label_id','is_U','prediction',
             *[prefix+str(i) for prefix in ('score','logp','p') for i in range(6)]]
    if 'role_target' in frame:columns.append('role_target')
    require(set(columns)<=set(frame),'scored signature schema')
    result=hashlib.sha256()
    result.update(json.dumps([(name,str(frame[name].dtype)) for name in columns]).encode())
    result.update(pd.util.hash_pandas_object(frame[columns],index=False).to_numpy(np.uint64).tobytes())
    result.update(json.dumps(_clean(manifest),sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8'))
    result.update(level.encode());return result.hexdigest()


def validate_layer(frame,level,arms):
    spec=LAYERS[level]
    needed={'level','scope_id','arm','query_deployment','group','visit_id','content_id','label_id','is_U','prediction','protocol'}
    needed|={prefix+str(i) for prefix in ('score','logp','p') for i in range(6)}
    require(needed<=set(frame) and not frame[list(needed)].isna().any().any(),'complete labelled frozen-prediction schema')
    require(set(frame.level)=={level} and len(frame)==spec['scopes']*21*24 and frame.scope_id.nunique()==spec['scopes']
            and set(frame.arm)==set(arms),'complete independent-layer fixed21 matrix')
    require(not frame.duplicated(['scope_id','arm','visit_id']).any()
            and frame.groupby(['scope_id','arm']).size().eq(24).all(),'one24-visit endpoint per scope and rule')
    if 'seed' in frame:require(frame.seed.fillna(0).eq(0).all(),'no artificial LR seed replication')
    require(set(frame.query_deployment)==set(PROTOCOLS) and set(frame.group)==set(MASKS)
            and frame.protocol.eq(frame.query_deployment).all(),'actual query deployment identity')
    require(pd.api.types.is_bool_dtype(frame.is_U),'boolean U membership, not a numerical inference input')
    pred=frame.prediction.to_numpy()
    require(np.array_equal(pred,pred.astype(np.int64)) and bool(((pred>=0)&(pred<6)).all()),
            'registered integer six-class predicted labels')
    for sid,part in frame.groupby('scope_id',sort=False):
        require(part.query_deployment.nunique()==part.group.nunique()==1,'fixed scope deployment/mask')
        unique=part[['visit_id','content_id','label_id','is_U']].drop_duplicates()
        require(len(unique)==24 and unique.visit_id.is_unique and unique.content_id.nunique()==unique.label_id.nunique()==6
                and unique.groupby('content_id').size().eq(4).all() and int(unique.is_U.sum())==8,
                'six whole query contents/four repeats/U8/C16')
        require(np.array_equal(np.isin(_truth(part),MASKS[part.group.iloc[0]]),part.is_U.to_numpy(bool)),
                'registered class-mask membership')
    scopes=frame[['scope_id','query_deployment','group']].drop_duplicates()
    require(scopes.groupby(['query_deployment','group']).size().eq(spec['scope_exposures_per_deployment_mask']).all(),
            'fixed number of fold/scope exposures in each deployment/mask')
    contents=frame[['content_id','label_id']].drop_duplicates()
    visits=frame[['visit_id','content_id','label_id','protocol']].drop_duplicates()
    require(len(contents)==spec['contents'] and contents.content_id.is_unique
            and contents.groupby('label_id').size().eq(spec['contents_per_class']).all(),'independent content clusters')
    require(len(visits)==spec['visits'] and visits.visit_id.is_unique
            and visits.groupby(['protocol','content_id']).size().eq(4).all(),'actual repeated visits, not independent scope rows')
    if level=='outer':
        if 'role_target' in frame:require(frame.role_target.eq(frame.query_deployment).all(),'outer actual target matches H deployment')
        for _,part in frame.groupby(['query_deployment','group'],sort=False):
            unique=part[['scope_id','visit_id','content_id']].drop_duplicates()
            require(len(unique)==120 and unique.visit_id.nunique()==120 and unique.content_id.nunique()==30
                    and unique.groupby('content_id').size().eq(4).all(),'outer folds partition all30 H contents')
    z=frame[['score'+str(i) for i in range(6)]].to_numpy(float)
    lp=frame[['logp'+str(i) for i in range(6)]].to_numpy(float)
    p=frame[['p'+str(i) for i in range(6)]].to_numpy(float)
    require(np.isfinite(np.concatenate([z,lp,p],axis=1)).all(),'finite logits/log-probabilities/probabilities')
    centered=z-z.max(1,keepdims=True);expected=centered-np.log(np.exp(centered).sum(1,keepdims=True))
    error=float(np.abs(expected-lp).max())
    require(error<=1e-10 and float(np.abs(np.exp(lp)-p).max())<=1e-10
            and float(np.abs(p.sum(1)-1).max())<=1e-10 and bool((p>=0).all())
            and np.array_equal(z.argmax(1),frame.prediction.to_numpy(int)),'independent frozen logsoftmax/argmax replay')
    return dict(passed=True,level=level,scopes=spec['scopes'],arms=21,logical_endpoints=spec['scopes']*21,
        prediction_rows=len(frame),contents=spec['contents'],contents_per_business=spec['contents_per_class'],
        unique_visits=spec['visits'],role_visit_events_per_arm=spec['events'],U_events_per_arm=spec['U_events'],
        C_events_per_arm=spec['C_events'],logsoftmax_error=error,physical_seed=0,
        source_scope_organizer_not_assumed_query_deployment=True,scope_authority='caller globally sealed registered endpoints')


def row_diagnostics(frame):
    data=frame.copy();truth=_truth(data);ix=np.arange(len(data))
    z=data[['score'+str(i) for i in range(6)]].to_numpy(float)
    lp=data[['logp'+str(i) for i in range(6)]].to_numpy(float)
    p=data[['p'+str(i) for i in range(6)]].to_numpy(float)
    competitors=z.copy();competitors[ix,truth]=-np.inf;other=competitors.argmax(1)
    data['true_class']=truth;data['correct']=data.prediction.to_numpy(int)==truth
    data['predicted_U']=[int(pred) in MASKS[group] for pred,group in zip(data.prediction,data.group)]
    data['CE']=-lp[ix,truth];data['Brier']=((p-np.eye(6)[truth])**2).sum(1)
    data['confidence']=p.max(1);data['true_probability']=p[ix,truth]
    data['true_margin']=z[ix,truth]-z[ix,other]
    data['top_two_margin']=np.sort(z,axis=1)[:,-1]-np.sort(z,axis=1)[:,-2]
    data['entropy']=-(p*lp).sum(1)
    return data


def f1(cm):
    tp=np.diagonal(cm,axis1=-2,axis2=-1);den=cm.sum(-1)+cm.sum(-2)
    return np.divide(2*tp,den,out=np.zeros_like(tp,dtype=np.float64),where=den>0)


def count_cube(frame,arms):
    contents=sorted(frame.content_id.unique());cmap={value:i for i,value in enumerate(contents)}
    cube=np.zeros((4,3,21,len(contents),6,6),np.float64)
    p=frame.query_deployment.map(dict(zip(PROTOCOLS,range(4)))).to_numpy(int)
    g=frame.group.map(dict(zip(MASKS,range(3)))).to_numpy(int)
    a=frame.arm.map(dict(zip(arms,range(21)))).to_numpy(int)
    c=frame.content_id.map(cmap).to_numpy(int)
    np.add.at(cube,(p,g,a,c,frame.true_class.to_numpy(int),frame.prediction.to_numpy(int)),1.)
    require(cube.sum()==len(frame),'content confusion cube exact row accounting')
    return contents,cube


def _estimand_from_cm(cm):
    # Shape draw x deployment x mask x arm x truth x prediction. Never discard
    # C rows before U precision, and never average per-fold F1 first.
    values=f1(cm)
    return np.stack([np.take(values[:,:,gi],MASKS[group],axis=-1).mean(-1).mean(1)
                     for gi,group in enumerate(MASKS)],axis=1).mean(1)


def estimand_numpy(cube,mult=None):
    cm=cube.sum(3)[None] if mult is None else np.einsum('bc,pgacij->bpgaij',mult,cube,optimize=True)
    values=_estimand_from_cm(cm)
    return values[0] if mult is None else values


def multiplicities(contents,labels,level,draws=DRAWS):
    spec=LAYERS[level];require(len(contents)==spec['contents'],'fixed layer content count')
    rng=np.random.default_rng(BOOTSTRAP_SEED);mult=np.zeros((draws,len(contents)),np.float64)
    indices=np.empty((draws,len(contents)),np.int64)
    offset=0
    for label in LABELS:
        ids=np.asarray([i for i,value in enumerate(contents) if labels[value]==label],np.int64)
        require(len(ids)==spec['contents_per_class'],'equal business-stratified independent content support')
        picked=rng.choice(ids,size=(draws,len(ids)),replace=True)
        indices[:,offset:offset+len(ids)]=picked;offset+=len(ids)
        np.add.at(mult,(np.repeat(np.arange(draws),len(ids)),picked.ravel()),1.)
    require(np.array_equal(mult.sum(1),np.full(draws,len(contents))), 'shared whole-content resampling multiplicities')
    return mult,indices


def bootstrap_cuda(cube,mult,guard=None,chunk=128):
    import torch
    require(torch.cuda.is_available(),'main all-draw bootstrap requires CUDA64')
    tensor=torch.as_tensor(cube,device='cuda',dtype=torch.float64);rows=[]
    for start in range(0,len(mult),chunk):
        if guard:guard()
        weight=torch.as_tensor(mult[start:start+chunk],device='cuda',dtype=torch.float64)
        cm=torch.einsum('bc,pgacij->bpgaij',weight,tensor)
        tp=cm.diagonal(dim1=-2,dim2=-1);den=cm.sum(-1)+cm.sum(-2)
        values=torch.where(den>0,2*tp/den.clamp_min(1),torch.zeros_like(tp))
        points=torch.stack([values[:,:,gi].index_select(-1,torch.tensor(MASKS[group],device='cuda'))
                            .mean(-1).mean(1) for gi,group in enumerate(MASKS)],1).mean(1)
        rows.append(points.cpu().numpy())
    return np.concatenate(rows)


def primary_contrasts(points,samples,arms,manifest):
    rows=[]
    for spec in manifest['primary_contrasts']:
        coefficients=np.asarray([float(Fraction(spec['coefficients'].get(arm,'0'))) for arm in arms])
        values=samples@coefficients;lo,hi=np.quantile(values,[TAIL,1-TAIL])
        rows.append(dict(name=spec['name'],type=spec['type'],coefficients=spec['coefficients'],
            estimate=float(points@coefficients),lower=float(lo),upper=float(hi),positive=bool(lo>0),negative=bool(hi<0),
            coverage=COVERAGE,family_comparisons=7,family_error_rate=.05,draws=len(samples),
            bootstrap_seed=BOOTSTRAP_SEED,family_status='confirmatory_within_layer',
            estimand='average high-minus-low effect' if spec['name'].startswith('E_') else 'average difference-in-differences'))
    return rows


def conditional_edges(points,samples,arms,factors):
    lookup={tuple(value[key] for key in 'CDBM'):name for name,value in factors.items()};rows=[]
    for factor in 'CDBM':
        others=[key for key in 'CDBM' if key!=factor]
        for values in product((0,1),repeat=3):
            fixed=dict(zip(others,values));low=dict(fixed,**{factor:0});high=dict(fixed,**{factor:1})
            source=lookup[tuple(low[key] for key in 'CDBM')];target=lookup[tuple(high[key] for key in 'CDBM')]
            i,j=arms.index(source),arms.index(target);delta=samples[:,j]-samples[:,i]
            lo,hi=np.quantile(delta,[.025,.975])
            rows.append(dict(factor=factor,from_arm=source,to_arm=target,conditioning=fixed,
                estimate=float(points[j]-points[i]),lower=float(lo),upper=float(hi),coverage=.95,
                family_status='descriptive_not_primary',confirmatory=False,multiple_testing_corrected=False))
    require(len(rows)==32,'all32 prespecified conditional cube edges')
    return rows


def summaries(frame):
    cells=[];class_rows=[];matrix_rows=[]
    for (dep,mask,arm),part in frame.groupby(['query_deployment','group','arm'],sort=True):
        truth=part.true_class.to_numpy(int);pred=part.prediction.to_numpy(int)
        cm=np.bincount(truth*6+pred,minlength=36).reshape(6,6)
        ff=f1(cm);u=list(MASKS[mask]);covered=[i for i in range(6) if i not in u]
        identity=dict(query_deployment=dep,group=mask,arm=arm)
        row=dict(identity,F1_U=float(ff[u].mean()),F1_C=float(ff[covered].mean()),F1_all=float(ff.mean()),
                 prediction_events=len(part),distinct_visits=part.visit_id.nunique(),scopes=part.scope_id.nunique())
        for name,take in [('U',part[part.is_U]),('C',part[~part.is_U]),('all',part)]:
            row.update({f'accuracy_{name}':float(take.correct.mean()),f'CE_{name}':float(take.CE.mean()),
                        f'Brier_{name}':float(take.Brier.mean()),f'correct_{name}':int(take.correct.sum()),
                        f'errors_{name}':int((~take.correct).sum())})
        row.update(C_to_U=int((~part.is_U&part.predicted_U).sum()),U_to_C=int((part.is_U&~part.predicted_U).sum()),
            U_internal_wrong=int((part.is_U&part.predicted_U&~part.correct).sum()),
            C_internal_wrong=int((~part.is_U&~part.predicted_U&~part.correct).sum()))
        cells.append(row)
        for i,label in enumerate(LABELS):
            take=part[part.true_class.eq(i)]
            precision=float(cm[i,i]/cm[:,i].sum()) if cm[:,i].sum() else 0.
            recall=float(cm[i,i]/cm[i,:].sum()) if cm[i,:].sum() else 0.
            class_rows.append(dict(identity,label_id=label,class_id=i,scope='U' if i in u else 'C',
                precision=precision,recall=recall,F1=float(ff[i]),accuracy=float(take.correct.mean()),
                CE=float(take.CE.mean()),Brier=float(take.Brier.mean()),correct=int(take.correct.sum()),
                errors=int((~take.correct).sum()),prediction_events=len(take)))
            for j in range(6):matrix_rows.append(dict(identity,truth=i,predicted=j,count=int(cm[i,j])))
    cells=pd.DataFrame(cells);classes=pd.DataFrame(class_rows);matrices=pd.DataFrame(matrix_rows)
    overall=cells.groupby('arm',sort=True)[list(METRICS)].mean().reset_index()
    deployment=cells.groupby(['arm','query_deployment'],sort=True)[list(METRICS)].mean().reset_index()
    masks=cells.groupby(['arm','group'],sort=True)[list(METRICS)].mean().reset_index()
    business=classes.groupby(['arm','label_id','class_id','scope'],sort=True)[
        ['precision','recall','F1','accuracy','CE','Brier','correct','errors','prediction_events']].mean().reset_index()
    return cells,overall,deployment,masks,business,classes,matrices


def probability_summaries(frame):
    rows=[];values=('CE','Brier','confidence','true_probability','true_margin','top_two_margin','entropy')
    for arm,part in frame.groupby('arm',sort=True):
        for scope,take in [('U',part[part.is_U]),('C',part[~part.is_U]),('all',part)]:
            for outcome,sub in [('all',take),('correct',take[take.correct]),('wrong',take[~take.correct])]:
                row=dict(arm=arm,scope=scope,outcome=outcome,prediction_events=len(sub),distinct_visits=sub.visit_id.nunique(),
                    confidence_ge_09=int(sub.confidence.ge(.9).sum()),confidence_ge_099=int(sub.confidence.ge(.99).sum()),
                    CE_gt_5=int(sub.CE.gt(5).sum()),CE_gt_10=int(sub.CE.gt(10).sum()))
                row.update({key:float(sub[key].mean()) if len(sub) else None for key in values});rows.append(row)
    return pd.DataFrame(rows)


def c_cost(overall,deployment):
    rows=[];all_points=overall.set_index('arm')
    for reference in ('S-4',LP):
        for candidate in all_points.index:
            delta=float(all_points.loc[candidate,'F1_C']-all_points.loc[reference,'F1_C'])
            rows.append(dict(candidate=candidate,reference=reference,reference_name='L-P-4' if reference==LP else reference,
                scope='overall',query_deployment='all',delta_F1_C=delta,allowed_loss=.01,passed=bool(delta>=-.01),
                practice_screen_only=True,statistical_noninferiority=False,not_model_selection=True))
            for dep in PROTOCOLS:
                points=deployment[deployment.query_deployment.eq(dep)].set_index('arm')
                delta=float(points.loc[candidate,'F1_C']-points.loc[reference,'F1_C'])
                rows.append(dict(candidate=candidate,reference=reference,reference_name='L-P-4' if reference==LP else reference,
                    scope='deployment',query_deployment=dep,delta_F1_C=delta,allowed_loss=.02,passed=bool(delta>=-.02),
                    practice_screen_only=True,statistical_noninferiority=False,not_model_selection=True))
    return pd.DataFrame(rows)


def error_flips(frame,arms,guard=None):
    identities=['scope_id','visit_id','query_deployment','group','content_id','label_id','is_U','true_class']
    if 'role_target' in frame:identities.append('role_target')
    values=['prediction','correct','predicted_U','confidence','true_probability','CE','Brier','true_margin']
    scorecols=['score'+str(i) for i in range(6)];rows=[]
    for reference in REFERENCES:
        other=frame[frame.arm.eq(reference)]
        for candidate in arms:
            if candidate==reference:continue
            if guard:guard()
            part=frame[frame.arm.eq(candidate)]
            joined=part[identities+values+scorecols].merge(other[identities+values+scorecols],on=identities,
                suffixes=('_candidate','_reference'),validate='one_to_one')
            require(len(joined)==len(other),'all rule/reference scope-visits paired before flips')
            joined['candidate']=candidate;joined['reference']=reference;joined['comparison']=candidate+'-vs-'+reference
            joined['both_correct']=joined.correct_candidate&joined.correct_reference
            joined['repaired']=joined.correct_candidate&~joined.correct_reference
            joined['new_error']=~joined.correct_candidate&joined.correct_reference
            joined['both_wrong']=~joined.correct_candidate&~joined.correct_reference
            joined['changed']=joined.prediction_candidate.ne(joined.prediction_reference)
            joined['wrong_to_wrong_changed']=joined.both_wrong&joined.changed
            joined['new_U_to_C']=joined.is_U&joined.new_error&~joined.predicted_U_candidate
            joined['repaired_U_to_C']=joined.is_U&joined.repaired&~joined.predicted_U_reference
            joined['new_C_to_U']=~joined.is_U&joined.new_error&joined.predicted_U_candidate
            joined['repaired_C_to_U']=~joined.is_U&joined.repaired&joined.predicted_U_reference
            joined['new_U_internal']=joined.is_U&joined.new_error&joined.predicted_U_candidate
            joined['repaired_U_internal']=joined.is_U&joined.repaired&joined.predicted_U_reference
            joined['new_C_internal']=~joined.is_U&joined.new_error&~joined.predicted_U_candidate
            joined['repaired_C_internal']=~joined.is_U&joined.repaired&~joined.predicted_U_reference
            require(joined[['both_correct','repaired','new_error','both_wrong']].sum(1).eq(1).all(),'exclusive error four-grid')
            # A fixed reference competitor is used for this paired margin
            # difference. Two independently selected top2 classes are not added.
            truth=joined.true_class.to_numpy(int);index=np.arange(len(joined))
            zr=joined[[name+'_reference' for name in scorecols]].to_numpy(float)
            zc=joined[[name+'_candidate' for name in scorecols]].to_numpy(float)
            competitors=zr.copy();competitors[index,truth]=-np.inf;comp=competitors.argmax(1)
            joined['reference_competitor_class']=comp
            joined['margin_change_fixed_reference_competitor']=(zc[index,truth]-zc[index,comp])-(zr[index,truth]-zr[index,comp])
            joined=joined.drop(columns=[name+suffix for name in scorecols for suffix in ('_candidate','_reference')])
            rows.append(joined)
    full=pd.concat(rows,ignore_index=True)
    keys=['comparison','candidate','reference']
    summary=full.groupby(keys+['is_U'],sort=True)[list(FLIP_COUNTS)].sum().reset_index()
    business=full.groupby(keys+['label_id','is_U'],sort=True)[list(FLIP_COUNTS)].sum().reset_index()
    deployment=full.groupby(keys+['query_deployment','is_U'],sort=True)[list(FLIP_COUNTS)].sum().reset_index()
    contents=full.groupby(keys+['query_deployment','group','content_id','is_U'],sort=True)[list(FLIP_COUNTS)].sum().reset_index()
    return full,summary,business,deployment,contents


def _independent_arrays(frame,arms,level,cube,contents,mult,indices,samples,manifest,guard=None):
    """Separate count/rng/NumPy implementation, all draws and all intervals."""
    restored=np.zeros_like(cube);cmap={value:i for i,value in enumerate(contents)}
    for (dep,mask,arm),part in frame.groupby(['query_deployment','group','arm'],sort=False):
        truth=np.asarray([LABELS.index(label) for label in part.label_id]);pred=part.prediction.to_numpy(int)
        codes=np.asarray([cmap[value]*36+i*6+j for value,i,j in zip(part.content_id,truth,pred)])
        restored[PROTOCOLS.index(dep),list(MASKS).index(mask),arms.index(arm)]=np.bincount(codes,
            minlength=len(contents)*36).reshape(len(contents),6,6)
    require(np.array_equal(restored,cube),'independent all-content/all-class count reconstruction')
    labels=frame[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    rng=np.random.default_rng(BOOTSTRAP_SEED);independent=np.zeros_like(mult);draw_indices=np.empty_like(indices);offset=0
    for label in LABELS:
        ids=[i for i,value in enumerate(contents) if labels[value]==label]
        choices=rng.choice(ids,size=(len(mult),len(ids)),replace=True)
        draw_indices[:,offset:offset+len(ids)]=choices;offset+=len(ids)
        for i in ids:independent[:,i]=(choices==i).sum(1)
    require(np.array_equal(mult,independent) and np.array_equal(indices,draw_indices),
            'independent stratified RNG indices and shared multiplicities')
    chunks=[]
    for start in range(0,len(mult),128):
        if guard:guard()
        chunks.append(estimand_numpy(restored,independent[start:start+128]))
    cpu=np.concatenate(chunks);error=float(np.abs(cpu-samples).max())
    require(error<=1e-12,'all-draw independent CPU/CUDA F1 consistency')
    points=estimand_numpy(restored)
    old=primary_contrasts(points,samples,arms,manifest);new=primary_contrasts(points,cpu,arms,manifest)
    interval_error=max(abs(a[key]-b[key]) for a,b in zip(old,new) for key in ('estimate','lower','upper'))
    require(interval_error<=1e-12,'allseven family interval endpoints independently replayed')
    return dict(passed=True,level=level,draws=len(mult),content_cube_exact=True,business_stratified_indices_exact=True,
        shared_multiplicities_exact=True,bootstrap_F1_max_error=error,family_interval_max_error=interval_error,
        all_draws=True,original_input_packages_opened=False,new_inference=False,new_training=False)


def _tables(frame,points,samples,arms,factors,manifest,guard):
    physical,overall,deployment,masks,business,classes,matrices=summaries(frame)
    lookup=overall.set_index('arm').F1_U
    error=max(abs(float(lookup[arm])-points[i]) for i,arm in enumerate(arms))
    require(error<=1e-12,'overall pooled-confusion points equal bootstrap cube estimand')
    primary=primary_contrasts(points,samples,arms,manifest)
    edges=conditional_edges(points,samples,arms,factors)
    flips,flip_summary,flip_business,flip_deployment,flip_content=error_flips(frame,arms,guard)
    costs=c_cost(overall,deployment)
    counts=[]
    for arm,part in frame.groupby('arm',sort=True):
        row=dict(arm=arm,prediction_events=len(part),distinct_visits=part.visit_id.nunique())
        for scope,take in [('U',part[part.is_U]),('C',part[~part.is_U]),('all',part)]:
            row.update({f'correct_{scope}_total':int(take.correct.sum()),f'errors_{scope}_total':int((~take.correct).sum())})
        row.update(C_to_U_total=int((~part.is_U&part.predicted_U).sum()),U_to_C_total=int((part.is_U&~part.predicted_U).sum()))
        counts.append(row)
    tables={'physical-metrics':physical,'overall-metrics':overall,'deployment-metrics':deployment,'mask-metrics':masks,
        'business-metrics':business,'physical-class-metrics':classes,'confusion-matrices':matrices,
        'confidence-and-branches-summary':probability_summaries(frame),'error-flips':flips,
        'error-flip-summary':flip_summary,'error-flip-business':flip_business,'error-flip-deployment':flip_deployment,
        'error-flip-content':flip_content,'C-cost':costs,'global-event-counts':pd.DataFrame(counts),
        'primary-factorial-family':pd.DataFrame(primary),'conditional-edge-effects':pd.DataFrame(edges)}
    worst=[dict(arm=arm,query_deployment=part.loc[part.F1_U.idxmin(),'query_deployment'],F1_U=float(part.F1_U.min()))
           for arm,part in deployment.groupby('arm',sort=True)]
    return tables,dict(overall=overall.to_dict('records'),primary_comparisons=primary,
        primary_factorial_family=primary,conditional_edges=edges,C_cost_rows=costs.to_dict('records'),
        worst_deployment=worst,pooled_point_replay_error=error,
        C_cost_pass_by_arm_reference=[dict(candidate=arm,reference=reference,
            passed=bool(part.passed.all())) for (arm,reference),part in costs.groupby(['candidate','reference'])])


def _check_output(outdir):
    out=_normal(outdir);allowed=_root()/'outputs/risk-formulation-decomposition-rfd1/run-01'
    require(out.is_relative_to(allowed),'derived statistics remain in the owned RFD1 run namespace')
    return out


def _verify_files(receipt,guard=None):
    require(receipt.get('passed') is True and isinstance(receipt.get('files'),dict),'accepted statistical receipt')
    for name,expected in receipt['files'].items():
        if guard:guard()
        path=_normal(_root()/name)
        require(path.is_relative_to(_root()) and _sha(path)==expected,'sealed derived member SHA changed: '+name)


def run_layer(records,manifest,outdir,level,guard=None):
    """One complete layer; public mainly for bounded engineering replay."""
    require(level in LAYERS,'source/outer layer only')
    if guard:guard()
    arms,factors,_=_manifest(manifest);frame=_frame(records)
    require(set(frame.level)=={level},'run_layer never pools source with outer')
    out=_check_output(outdir);signature=_signature(frame,manifest,level);marker=out/'complete.json'
    if _fs(marker).exists():
        old=json.loads(_fs(marker).read_text(encoding='utf-8-sig'))
        require(old.get('version')==VERSION and old.get('level')==level and old.get('input_signature')==signature,
                'existing accepted statistics bind the exact labelled predictions and manifest')
        _verify_files(old,guard);return old
    accepted=validate_layer(frame,level,arms);data=row_diagnostics(frame)
    contents,cube=count_cube(data,arms)
    labels=data[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
    mult,indices=multiplicities(contents,labels,level)
    points=estimand_numpy(cube);samples=bootstrap_cuda(cube,mult,guard)
    independent=_independent_arrays(data,arms,level,cube,contents,mult,indices,samples,manifest,guard)
    tables,summary=_tables(data,points,samples,arms,factors,manifest,guard)
    paths=[]
    for name,value in tables.items():
        if guard:guard()
        path=out/(name+'.csv');_csv(path,value);paths.append(path)
    arrays={'confusion-content-cube':cube,'bootstrap-multiplicities':mult,'bootstrap-draw-indices':indices,
            'bootstrap-F1_U':samples,'point-F1_U':points,
            'bootstrap-factorial-effects':np.column_stack([samples@np.asarray([
                float(Fraction(row['coefficients'].get(arm,'0'))) for arm in arms])
                for row in manifest['primary_contrasts']])}
    for name,value in arrays.items():
        if guard:guard()
        path=out/(name+'.npy');_array(path,value);paths.append(path)
    context=dict(passed=True,level=level,contents=contents,content_labels=labels,arms=list(arms),
        draws=DRAWS,bootstrap_seed=BOOTSTRAP_SEED,primary_effect_names=[row['name'] for row in manifest['primary_contrasts']],
        input_signature=signature,manifest_sha256=hashlib.sha256(json.dumps(_clean(manifest),sort_keys=True,
            ensure_ascii=False,separators=(',',':')).encode()).hexdigest())
    for name,value in [('bootstrap-context',context),('acceptance',accepted),('independent-replay',independent),
        ('primary-factorial-family',dict(passed=True,level=level,comparisons=summary['primary_comparisons'],coverage=COVERAGE,
            family_comparisons=7,family_error_rate=.05,separate_layer_family=True,joint_fourteen_family_claimed=False)),
        ('conditional-edge-effects',dict(passed=True,level=level,edges=summary['conditional_edges'],confirmatory=False))]:
        path=out/(name+'.json');_json(path,value);paths.append(path)
    spec=LAYERS[level]
    summary.update(passed=True,version=VERSION,level=level,input_signature=signature,
        scopes=spec['scopes'],arms=21,models=21*spec['scopes'],prediction_rows=len(data),
        contents=spec['contents'],independent_query_contents=spec['contents'],unique_query_visits=spec['visits'],
        events_per_arm=spec['events'],U_events_per_arm=spec['U_events'],C_events_per_arm=spec['C_events'],
        coverage=COVERAGE,draws=DRAWS,bootstrap_seed=BOOTSTRAP_SEED,family_comparisons=7,
        evidence_layers_pooled=False,joint_fourteen_family_FWER_claimed=False,
        conditioned_on_fitted_models=True,external_validation=False,not_model_selection=True,
        acceptance=accepted,independent_replay=independent,
        no_training=True,new_generator_fits=0,actual_input_packages_opened_by_statistics=0,
        consumes_already_sealed_labelled_predictions=True,
        CE_units='natural logarithm / nats',Brier_definition='sum of six squared class probability errors',
        estimator='pooled within deployment x mask full6 confusion, then U F1, then twelve-cell equal mean',
        count_semantics='point count columns average twelve cells; global-event-counts and flips are role-event totals',
        exact_zero_division_F1=0.,no_ensemble=True,no_independent_seed_replication=True,
        reference_comparisons_descriptive_only=True,
        primary_risk_question='four main effects and three interactions, not selection of the maximum-F1 rule')
    path=out/'summary.json';_json(path,summary);paths.append(path)
    receipt=dict(summary,files={_relative(path):_sha(path) for path in paths})
    _json(marker,receipt);return _clean(receipt)


def run(records,manifest,outdir,guard=None):
    """Complete independent source/outer analysis of frozen labelled scores."""
    if guard:guard()
    _manifest(manifest);frame=_frame(records)
    require(set(frame.level)==set(LAYERS),'both complete evidence layers supplied, never a selected subset')
    out=_check_output(outdir);layers={}
    for level in LAYERS:
        layers[level]=run_layer(frame[frame.level.eq(level)].copy(),manifest,out/level,level,guard)
    receipt=dict(passed=True,version=VERSION,source=layers['source'],outer=layers['outer'],
        source_outer_pooled=False,separate_seven_effect_families=True,joint_fourteen_family_FWER_claimed=False,
        logical_endpoints=3780,prediction_rows=90720,
        files={_relative(out/level/'complete.json'):_sha(out/level/'complete.json') for level in LAYERS})
    _json(out/'complete.json',receipt)
    return _clean(receipt)


def _read_statistical_array(path,receipt,folder,guard):
    if guard:guard()
    require(_normal(path).is_relative_to(_normal(folder)),'CPU replay reads only own statistical arrays')
    key=_relative(path);require(key in receipt['files'] and _sha(path)==receipt['files'][key],
                              'array directly authenticated by accepted layer statistics')
    with _fs(path).open('rb') as stream:return np.load(stream,allow_pickle=False)


def cpu_replay(records,manifest,outdir,guard=None):
    """Independent-process entry point; no re-inference or old input packages.

    Caller passes the same already sealed labelled frame. All persisted draw
    indices, weights, counts, 21-arm F1 draws and seven effects are read back
    from the first statistics seal, with SHA verification before decoding.
    The separate replay receipt does not modify the main scientific seal.
    """
    if guard:guard()
    arms,_,_=_manifest(manifest);frame=_frame(records);out=_check_output(outdir)
    require(set(frame.level)==set(LAYERS),'both independent layers required for final CPU replay')
    master_path=out/'complete.json';master=json.loads(_fs(master_path).read_text(encoding='utf-8-sig'))
    require(master.get('version')==VERSION and master.get('source_outer_pooled') is False,'accepted independent-layer master')
    _verify_files(master,guard);replays={};all_files={_relative(master_path):_sha(master_path)}
    for level in LAYERS:
        if guard:guard()
        part=frame[frame.level.eq(level)].copy();validate_layer(part,level,arms)
        folder=out/level;receipt_path=folder/'complete.json'
        receipt=json.loads(_fs(receipt_path).read_text(encoding='utf-8-sig'))
        require(receipt['input_signature']==_signature(part,manifest,level),'CPU replay exact input signature')
        _verify_files(receipt,guard)
        context_path=folder/'bootstrap-context.json'
        require(_relative(context_path) in receipt['files'],'direct context binding')
        context=json.loads(_fs(context_path).read_text(encoding='utf-8-sig'))
        contents=context['contents'];require(context['arms']==list(arms) and context['draws']==DRAWS,'same count/arm basis')
        cube=_read_statistical_array(folder/'confusion-content-cube.npy',receipt,folder,guard)
        mult=_read_statistical_array(folder/'bootstrap-multiplicities.npy',receipt,folder,guard)
        indices=_read_statistical_array(folder/'bootstrap-draw-indices.npy',receipt,folder,guard)
        samples=_read_statistical_array(folder/'bootstrap-F1_U.npy',receipt,folder,guard)
        point=_read_statistical_array(folder/'point-F1_U.npy',receipt,folder,guard)
        effects=_read_statistical_array(folder/'bootstrap-factorial-effects.npy',receipt,folder,guard)
        require(cube.shape==(4,3,21,LAYERS[level]['contents'],6,6) and samples.shape==(DRAWS,21)
                and effects.shape==(DRAWS,7),'sealed CPU replay shapes')
        data=row_diagnostics(part)
        replay=_independent_arrays(data,arms,level,cube,contents,mult,indices,samples,manifest,guard)
        require(float(np.max(np.abs(point-estimand_numpy(cube))))<=1e-12,'persisted point vector replay')
        reconstructed=np.column_stack([samples@np.asarray([float(Fraction(row['coefficients'].get(arm,'0')))
            for arm in arms]) for row in manifest['primary_contrasts']])
        require(float(np.max(np.abs(reconstructed-effects)))<=1e-12,'all persisted seven-effect draws replay')
        path=folder/'independent-process-cpu-replay.json';_json(path,replay)
        replays[level]=replay;all_files[_relative(path)]=_sha(path)
    result=dict(passed=True,version=VERSION,source=replays['source'],outer=replays['outer'],
        all_draws=True,separate_layer_families=True,original_statistics_unchanged=True,
        model_loads=0,new_inference=0,new_training=0,raw_or_input_packages_opened=0,files=all_files)
    _json(out/'independent-process-cpu-replay-complete.json',result)
    return _clean(result)


def _synthetic_manifest():
    names=['P-C%d-D%s-B%s-M%s'%(c,'05' if d==0 else '50',b,m)
           for c,d,b,m in product((0,1),(0,1),('OLD','RR'),('N','R'))]
    factors={name:dict(C=int(name[3]),D=int('-D50-' in name),B=int('-BRR-' in name),M=int(name.endswith('-MR')))
             for name in names}
    contrasts=[]
    for label in ('C','D','B','M','CD','DB','BM'):
        coeff={}
        for name,values in factors.items():
            numerator=math.prod(2*values[key]-1 for key in label)
            coeff[name]=str(Fraction(numerator,8 if len(label)==1 else 4))
        contrasts.append(dict(name=('E_' if len(label)==1 else 'I_')+label,
            type='average_main_effect' if len(label)==1 else 'average_difference_in_differences',coefficients=coeff))
    return dict(M=8,classes=6,dimensions=167,t=4,lambda_x='1/400',bias_regularized=False,
        arms=[dict(arm=name) for name in names+['S-4','RR-0','OLD-0','G-LP4','G-FP']],
        primary_contrasts=contrasts,bootstrap=dict(seed=BOOTSTRAP_SEED,draws=DRAWS,per_layer_comparisons=7,
            coverage='139/140',tail_probability='1/280',separate_layer_families=True))


def synthetic_frame(manifest=None):
    """Full artificial identity counts with no input files or flow features."""
    manifest=manifest or _synthetic_manifest();arms,_,_=_manifest(manifest);records=[]
    for level,spec in LAYERS.items():
        for dep_index,dep in enumerate(PROTOCOLS):
            for mask_index,mask in enumerate(MASKS):
                for exposure in range(spec['scope_exposures_per_deployment_mask']):
                    sid='synthetic/%s/%s/%s/f%d'%(level,dep,mask,exposure)
                    content_index=exposure%spec['contents_per_class']
                    for label in range(6):
                        content='synthetic-class%d-content%d'%(label,content_index)
                        for repeat in range(4):
                            visit=dep+'/'+content+'/r%d'%repeat
                            identity=dict(level=level,scope_id=sid,query_deployment=dep,protocol=dep,group=mask,
                                role_target=dep if level=='outer' else PROTOCOLS[(dep_index+1)%4],
                                visit_id=visit,content_id=content,label_id=LABELS[label],is_U=label in MASKS[mask])
                            for arm_index,arm in enumerate(arms):
                                wrong=(label+repeat+exposure+dep_index+arm_index)%7==0
                                prediction=(label+1+arm_index%5)%6 if wrong else label
                                score=np.full(6,-.2);score[prediction]=1.1+.05*((arm_index+label)%4)
                                logp=score-np.log(np.exp(score).sum());prob=np.exp(logp)
                                records.append(dict(identity,arm=arm,prediction=prediction,
                                    **{'score'+str(i):float(score[i]) for i in range(6)},
                                    **{'logp'+str(i):float(logp[i]) for i in range(6)},
                                    **{'p'+str(i):float(prob[i]) for i in range(6)}))
    return pd.DataFrame(records),manifest


def synthetic():
    """Artificial schema, pooled6-CM, effect-unit and CUDA/CPU draw checks."""
    manifest=_synthetic_manifest();arms,factors,contrasts=_manifest(manifest)
    frame,_=synthetic_frame(manifest);details={};negatives=[]
    for level in LAYERS:
        part=frame[frame.level.eq(level)].copy();accepted=validate_layer(part,level,arms)
        data=row_diagnostics(part);contents,cube=count_cube(data,arms)
        labels=data[['content_id','label_id']].drop_duplicates().set_index('content_id').label_id.to_dict()
        mult,indices=multiplicities(contents,labels,level,draws=128)
        samples=bootstrap_cuda(cube,mult,chunk=32)
        replay=_independent_arrays(data,arms,level,cube,contents,mult,indices,samples,manifest)
        physical,overall,*_=summaries(data)
        point=estimand_numpy(cube);lookup=overall.set_index('arm').F1_U
        error=max(abs(point[i]-float(lookup[arm])) for i,arm in enumerate(arms))
        require(error<=1e-12,'synthetic pooled points, not per-fold mean F1')
        require(len(conditional_edges(point,samples,arms,factors))==32,'all32 fixed conditional edges')
        for row in contrasts:
            letters=row['name'].split('_')[1]
            polynomial=np.zeros(21)
            for i,arm in enumerate(arms):
                if arm in factors:polynomial[i]=math.prod(factors[arm][key] for key in letters)
            coef=np.asarray([float(Fraction(row['coefficients'].get(arm,'0'))) for arm in arms])
            require(abs(float(polynomial@coef)-1.)<=1e-15,'main effects and average DiD have specified scale')
        details[level]=dict(scope=accepted,bootstrap=replay,draws=128,point_error=error,
                            seven_contrasts=True,conditional_edges=32)
    # Full6 precision: C->U mistakes remain in a U-class denominator.
    cm=np.diag([4,3,5,5,5,5]).astype(float);cm[2,0]=2;cm[0,3]=1
    correct=float(f1(cm)[0]);require(abs(correct-8/11)<=1e-15,'hand full-six-class precision denominator')
    reduced=cm[:2,:2];require(abs(float(f1(reduced)[0])-correct)>.01,'dropping C rows would change the estimand')
    first=np.zeros((6,6));second=np.zeros((6,6));first[0,0]=1;first[0,2]=9;second[0,0]=9;second[0,2]=1
    require(abs(float(f1(first+second)[0])-.5*float(f1(first)[0]+f1(second)[0]))>.01,
            'pooled-CM F1 differs from averaging fold-level F1')
    def rejected(name,fn):
        try:fn()
        except (RuntimeError,ValueError):negatives.append(name);return
        raise RuntimeError('synthetic invalid case passed: '+name)
    source=frame[frame.level.eq('source')].copy()
    rejected('partial-model-predictions',lambda:validate_layer(source.iloc[:-1],'source',arms))
    bad=source.copy();bad.iloc[-1]=bad.iloc[-2]
    rejected('duplicate-scope-arm-visit',lambda:validate_layer(bad,'source',arms))
    bad=source.copy();bad.loc[bad.index[0],'arm']='foreign-arm'
    rejected('unregistered-rule',lambda:validate_layer(bad,'source',arms))
    bad=source.copy();bad.loc[bad.index[0],'is_U']=not bool(bad.is_U.iloc[0])
    rejected('wrong-mask-membership',lambda:validate_layer(bad,'source',arms))
    bad=source.copy();bad.loc[bad.index[0],'p0']+=.2
    rejected('probability-replay',lambda:validate_layer(bad,'source',arms))
    bad=source.copy();bad['seed']=1
    rejected('fake-independent-LR-seed',lambda:validate_layer(bad,'source',arms))
    bad=source.copy();bad['prediction']=bad.prediction.astype(float);bad.loc[bad.index[0],'prediction']+=.2
    rejected('noninteger-prediction',lambda:validate_layer(bad,'source',arms))
    rejected('source-outer-pooling',lambda:validate_layer(frame,'source',arms))
    require(len(negatives)==8,'all synthetic completeness/semantic/numeric negative cases')
    return dict(passed=True,synthetic=True,artificial_prediction_rows=len(frame),source_outer_separate=True,
        layers=details,hand_full_sixclass_F1=correct,pooled_not_mean_fold_F1=True,
        negative_cases=negatives,production_input_reads=0,model_loads=0,new_training=0,
        file_writes=0,bootstrap_draws_in_synthetic=128,formal_draws=DRAWS)
