"""RFD1 exact-rational and synthetic lifecycle acceptance; no tensor inputs.

Only caller-supplied manifest mathematics and a fresh owned synthetic folder
are consumed. This module never instantiates the production budget clock.
"""
from __future__ import annotations

from fractions import Fraction as F
import time
import uuid

import common as c


def require(ok,message):
    if not bool(ok):raise AssertionError('RFD1 contract synthetic: '+message)


def _reject(fn,message):
    try:fn()
    except (RuntimeError,PermissionError):return
    raise AssertionError('RFD1 synthetic refusal missing: '+message)


def _fraction_dict(value):return {key:F(item) for key,item in value.items()}


def _expected(arm):
    base={'X_C':F(1,4),'A_C':F(1,4),'T_C':F(1,2)}
    factor=arm['factors'];name=arm['arm']
    if factor is not None:
        require(factor['C'] in (0,1) and factor['D'] in (0,1) and factor['M'] in ('N','R')
                and factor['B'] in ('OLD','RR'),'four binary factor domains')
        rho=F(1,20) if factor['D']==0 else F(1,2)
        require(F(factor['rho'])==rho,'dose factor and rational rho')
        require(name==f"P-C{factor['C']}-D{'05' if factor['D']==0 else '50'}-B{factor['B']}-M{factor['M']}",
                'arm identifier matches its four factors')
        covered=dict(base);covered['A_C']-=F(factor['C'],40)
        if factor['C']:covered['P_N_C']=F(1,40)
        missing={'P_'+factor['M']+'_U':rho}
        if factor['B']=='OLD':missing.update(X_U=(1-rho)*F(10,19),A_U=(1-rho)*F(9,19))
        else:require(factor['B']=='RR','binary real-risk factor');missing['R_U']=1-rho
        return covered,missing
    if name=='S-4':return base,{'X_U':F(1,2),'A_U':F(1,2)}
    if name=='RR-0':return base,{'R_U':F(1)}
    if name=='OLD-0':return base,{'X_U':F(10,19),'A_U':F(9,19)}
    if name=='G-FP':return base,{'R_U':F(1,2),'G_R_U':F(1,2)}
    require(name=='G-LP4','known group-native small control')
    return {'X_C':F(1,4),'A_C':F(9,40),'G_N_C':F(1,40),'T_C':F(1,2)},\
           {'X_U':F(1,2),'A_U':F(9,20),'G_N_U':F(1,20)}


def _slot_rows(slot,layer):
    parents=24 if layer=='source' else 48
    if slot.startswith('T_'):return 12 if layer=='source' else 16
    return parents*8 if slot.startswith(('P_','G_')) else parents


def mathematics(manifest):
    require(isinstance(manifest,dict),'manifest must be passed as an object')
    arms=manifest['arms'];names=[arm['arm'] for arm in arms]
    require(len(arms)==len(set(names))==21 and tuple(names)==tuple(c.ARMS),'registered twenty-one arms')
    require(manifest['classes']==6 and manifest['dimensions']==167 and manifest['M']==8
            and manifest['t']==4 and F(manifest['lambda_x'])==F(1,400)
            and manifest['bias_regularized'] is False,'unchanged model and numerical semantics')
    core=[arm for arm in arms if arm['factors'] is not None]
    require(len(core)==16 and len({tuple(a['factors'][k] for k in ('C','D','B','M')) for a in core})==16,
            'complete four-factor binary crossing')
    ledger=[]
    for arm in arms:
        expected_C,expected_U=_expected(arm)
        covered=_fraction_dict(arm['C_class_coefficients']);missing=_fraction_dict(arm['U_class_coefficients'])
        require(covered==expected_C and missing==expected_U,'independent coefficient formula '+arm['arm'])
        require(all(v>0 for v in [*covered.values(),*missing.values()])
                and sum(covered.values())==sum(missing.values())==1,'positive normalized class mixtures')
        require(4*F(1,6)*sum(covered.values())+2*F(1,6)*sum(missing.values())==1,
                'unit mass and six class masses equal one sixth')
        generation=(4*sum((v for k,v in covered.items() if k.startswith(('P_','G_'))),F(0))+
                    2*sum((v for k,v in missing.items() if k.startswith(('P_','G_'))),F(0)))/6
        require(generation==F(arm['global_generation_mass']),'global generation denominator')
        for layer in ('source','outer'):
            count=0
            for scope,mixture,multiplicity in [('C',covered,4),('U',missing,2)]:
                actual=_fraction_dict(arm['per_equal_row_mass'][layer][scope])
                expected={slot:coefficient/F(6*_slot_rows(slot,layer)) for slot,coefficient in mixture.items()}
                require(actual==expected,'per-row rational masses '+layer+' '+arm['arm'])
                count+=multiplicity*sum(_slot_rows(slot,layer) for slot in mixture)
            require(count==arm['positive_row_counts'][layer],'positive row count '+layer+' '+arm['arm'])
        ledger.append(dict(arm=arm['arm'],generation_mass=str(generation),
                           source_rows=arm['positive_row_counts']['source'],outer_rows=arm['positive_row_counts']['outer']))
    by={arm['arm']:arm for arm in arms}
    lp=by['P-C1-D05-BOLD-MN'];fp=by['P-C0-D50-BRR-MR']
    require(F(lp['global_generation_mass'])==F(1,30) and lp['positive_row_counts']=={'source':1488,'outer':2944},
            'LP corner global generation and rows')
    require(F(fp['global_generation_mass'])==F(1,6) and fp['positive_row_counts']=={'source':672,'outer':1312},
            'FP corner global generation and rows')
    require(by['OLD-0']['U_class_coefficients']!=by['S-4']['U_class_coefficients'],'OLD-0 is not StrongPost')
    specs=manifest['primary_contrasts'];expected_names=('E_C','E_D','E_B','E_M','I_CD','I_DB','I_BM')
    require(tuple(spec['name'] for spec in specs)==expected_names,'seven preregistered contrasts')
    factor_name={'C':'C','D':'D','B':'B','M':'M'}
    def bit(arm,key):
        value=arm['factors'][factor_name[key]]
        return int(value=='RR') if key=='B' else int(value=='R') if key=='M' else int(value)
    for spec in specs:
        coeff=_fraction_dict(spec['coefficients']);name=spec['name'];keys=[name[-1]] if name.startswith('E_') else list(name[2:])
        expected={arm['arm']:F((2*bit(arm,keys[0])-1)*(1 if len(keys)==1 else 2*bit(arm,keys[1])-1),
                             8 if len(keys)==1 else 4) for arm in core}
        require(coeff==expected and sum(coeff.values())==0,'independent contrast signs and units '+name)
        require(sum((v for v in coeff.values() if v>0),F(0))==(1 if len(keys)==1 else 2),
                'main effect versus interaction scale '+name)
        product=sum((coeff[a['arm']]*F(bit(a,keys[0]))*(1 if len(keys)==1 else bit(a,keys[1])) for a in core),F(0))
        require(product==1,'hand polynomial f=selected factor/product '+name)
    dose=next(v for v in specs if v['name']=='E_D')
    require(sum((F(dose['coefficients'][a['arm']])*F(a['factors']['rho']) for a in core),F(0))==F(9,20),
            'dose effect is not silently divided by 0.45')
    boot=manifest['bootstrap'];require(F(boot['coverage'])==F(139,140) and F(boot['tail_probability'])==F(1,280)
        and boot['per_layer_comparisons']==7 and boot['draws']==10000 and boot['seed']==2026103007
        and boot['separate_layer_families'] is True,'separate seven-item families, not pooled fourteen tests')
    scale=manifest['scale']
    for key,expected in [('logical_endpoints',3780),('outer_predictions',30240),('outer_scopes',60),
                         ('rules_per_scope',21),('source_predictions',60480),('source_scopes',120),
                         ('total_predictions',90720)]:
        require(scale[key]==expected,'manifest logical scale '+key)
    return dict(passed=True,arms=21,core=16,contrasts=7,exact_rational=True,ledger=ledger,
                LP_global_generation='1/30',FP_global_generation='1/6',coverage='139/140')


def run(manifest):
    start=time.perf_counter();math=mathematics(manifest)
    directory=c.OUT/'engineering'/'synthetic-contract'/uuid.uuid4().hex
    directory.mkdir(parents=True,exist_ok=False)
    first=dict(stage='before',number=2,flag=True,missing=None,rows=['a','b'])
    path=directory/'atomic.json';c.write(path,first);require(c.read(path)==first,'atomic original readback')
    second=dict(first,stage='after');c.write(path,second);require(c.read(path)==second,'atomic replacement readback')
    stable=directory/'immutable.json';c.immutable(stable,first);c.immutable(stable,first)
    _reject(lambda:c.immutable(stable,second),'unequal immutable replacement')
    marker=directory/'member-complete.json';c.seal(marker,[stable],synthetic_only=True)
    c.verify_receipt(marker);saved=c.fs(stable).read_bytes()
    c.atomic(stable,b'{"artificial_corruption_with_different_size": 12345}')
    _reject(lambda:c.verify_receipt(marker),'sealed-member corruption')
    c.atomic(stable,saved);c.verify_receipt(marker)
    source=['synthetic-source-%03d'%i for i in range(120)]
    outer=['synthetic-outer-%03d'%i for i in range(60)];scopes=source+outer
    models=[(scope,arm) for scope in scopes for arm in c.ARMS]
    barrier=c.Barriers(scopes,arms=c.ARMS)
    _reject(barrier.allow_post,'post before complete cross-layer models')
    _reject(barrier.allow_labels,'labels before models and predictions')
    _reject(lambda:barrier.seal_models(models[:2520]),'source-only model seal')
    _reject(lambda:barrier.seal_models(models[2520:]),'outer-only model seal')
    _reject(lambda:barrier.seal_models(models[:-1]+[models[0]]),'duplicate model identity')
    _reject(barrier.allow_post,'failed model seal remains closed')
    barrier.seal_models(models);barrier.allow_post()
    _reject(barrier.allow_labels,'labels after models but before all predictions')
    visits={scope:[scope+'/v%02d'%j for j in range(24)] for scope in scopes}
    predictions=[(scope,arm,visit) for scope,arm in models for visit in visits[scope]]
    require(len(models)==3780 and len(predictions)==90720,'both-layer logical counts')
    _reject(lambda:barrier.seal_predictions(predictions[:60480],visits),'source-only predictions')
    _reject(lambda:barrier.seal_predictions(predictions[60480:],visits),'outer-only predictions')
    _reject(lambda:barrier.seal_predictions(predictions[:-1]+[predictions[0]],visits),'duplicate prediction identity')
    _reject(barrier.allow_labels,'failed partial prediction seal remains closed')
    barrier.seal_predictions(predictions,visits);barrier.allow_labels()
    ledger=directory/'budget.json';c.write(ledger,dict(activity=3.,limit=10.,reserve=2.,status='running'))
    stopped=False
    class SyntheticBudgetStop(RuntimeError):pass
    try:
        if 9.>=10.-2.:raise SyntheticBudgetStop('artificial closing reserve')
    except SyntheticBudgetStop:
        stopped=True;c.write(directory/'stop.json',dict(synthetic=True,activity=9.,original_results_preserved=True))
    finally:c.write(ledger,dict(activity=9.25,previous_activity=3.,limit=10.,reserve=2.,status='closed'))
    require(stopped and c.read(ledger)['activity']==9.25 and c.read(ledger)['previous_activity']==3.,
            'finite exit preserves previous and closing activity without production Clock')
    execution=directory/'execution-complete.json';c.seal(execution,[marker,ledger],synthetic=True)
    digest=c.sha(execution)
    try:raise RuntimeError('artificial notification failure')
    except RuntimeError as exc:c.write(directory/'notification.json',dict(passed=False,error=str(exc),execution_sha256=digest))
    require(c.sha(execution)==digest and c.verify_receipt(execution)['passed'],'notification cannot alter execution seal')
    result=dict(passed=True,synthetic_only=True,mathematics=math,scopes=180,source_scopes=120,outer_scopes=60,
        models=3780,predictions=90720,source_predictions=60480,outer_predictions=30240,
        real_H_reads=0,source_query_reads=0,target_U_training_numeric_reads=0,model_fits=0,
        torch_imported_by_this_module=False,production_clock_instantiated=False,seconds=time.perf_counter()-start)
    c.immutable(directory/'summary.json',result)
    c.seal(directory/'complete.json',[directory/'summary.json',execution,directory/'notification.json',directory/'stop.json'],synthetic_only=True)
    c.event(operation='synthetic_contract_complete',synthetic_only=True,numerical=False,
            data_scope='synthetic-only',models=3780,predictions=90720)
    return result
