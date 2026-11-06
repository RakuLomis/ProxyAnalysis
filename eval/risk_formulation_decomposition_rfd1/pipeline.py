"""RFD1 original-risk endpoint fitting and compatible immutable reuse."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from io import BytesIO
import hashlib
import json
import time
import torch
import common as c
import risk_builder
import readouts

LP='P-C1-D05-BOLD-MN'
FP='P-C0-D50-BRR-MR'

def save_tensor(path,value):
    stream=BytesIO();torch.save(value,stream);c.atomic(path,stream.getvalue())

def five_bytes(data,atoms,shape=False,append_t=False):
    result=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',atoms['mu']),('scale',atoms['scale'])]:
        array=value.detach().cpu().contiguous().numpy();result.update(key.encode())
        if shape:result.update(str((array.shape,str(array.dtype))).encode())
        result.update(array.tobytes())
    if append_t:result.update(str(4.).encode())
    return result

def signature(scope,arm,data,atoms):
    raw=five_bytes(data,atoms,shape=True,append_t=True).hexdigest()
    context=dict(version='RFD1-ordered-risk-v1',scope_id=scope['id'],level=scope['level'],arm=arm,
        tensor_fingerprint=raw,t=4.,lambda_x=.0025,policy=readouts.POLICY,
        arm_manifest_sha256=c.sha(c.MANIFEST))
    return hashlib.sha256(json.dumps(context,sort_keys=True).encode()).hexdigest(),context

def old_fingerprint(scope,arm,data,atoms,meta):
    """Recognize only previously authenticated producer fingerprint formats."""
    if 'mathematical_context' in meta:
        result=five_bytes(data,atoms)
        result.update(json.dumps(meta['mathematical_context'],sort_keys=True,separators=(',',':')).encode())
        actual=result.hexdigest();c.require(actual==meta['fingerprint'],'original MPB1 ordered risk fingerprint')
        return dict(available=True,kind='MPB1-context',fingerprint=actual)
    if 'context' in meta:
        ctx=meta['context'];raw=five_bytes(data,atoms,append_t=True).hexdigest()
        c.require(ctx['risk']==raw and float(ctx['t'])==4.,'original H1 five-tensor ordered risk fingerprint')
        actual=hashlib.sha256(json.dumps(ctx,sort_keys=True).encode()).hexdigest()
        c.require(actual==meta['fingerprint'],'original H1 serialized mathematical context')
        return dict(available=True,kind='H1-context',fingerprint=actual)
    if 'training_fingerprint' in meta:
        actual=five_bytes(data,atoms,shape=True,append_t=True).hexdigest()
        c.require(actual==meta['training_fingerprint'],'original CC1 shape/dtype ordered risk fingerprint')
        return dict(available=True,kind='CC1-shape-dtype-t',fingerprint=actual)
    if scope['level']=='source' and arm=='S-4' and 'fingerprint' in meta:
        basis=atoms.get('basis',{})
        h2=atoms.get('basis_h2',basis.get('h2'))
        c.require(h2 is not None,'original source STV1 bandwidth authority')
        spec=dict(version='STV1-readout-v1',rule='L',t=4.,kappa=None,seed=None,
            lambda_x=.0025,lambda_F=None,h2=float(h2),policy=readouts.POLICY)
        result=five_bytes(data,atoms);result.update(json.dumps(spec,sort_keys=True).encode())
        actual=result.hexdigest();c.require(actual==meta['fingerprint'],'original STV1 source S ordered fingerprint')
        return dict(available=True,kind='STV1-source-S',fingerprint=actual)
    c.require(scope['level']=='outer' and arm=='S-4' and float(meta.get('t',-1))==4.
        and 'protocol-positive-quantile-drift' in str(atoms['refs'][arm]['path']),
        'missing original fingerprint allowed only for certified historical PQ2 S')
    return dict(available=False,kind='historical-S-no-checkpoint-training-fingerprint',
        current_ordered_risk=five_bytes(data,atoms,append_t=True).hexdigest(),
        preserved_historical_limitation=True)

def verify_reference(scope,arm,data,atoms):
    descriptor=atoms['refs'][arm]
    path=c.checked(c.ROOT/descriptor['path'],descriptor['sha256'],'RFD1 historical parameter authority')
    meta=c.auth_json(c.ROOT/descriptor['metadata_path'],descriptor['metadata_sha256'],'RFD1 historical model metadata')
    sid=meta.get('role_id',meta.get('task_id',meta.get('source_task_id')))
    c.require(sid==scope['id'] and meta['optimizer']['accepted'],'same-scope accepted historical classifier')
    if 'sha256' in meta:c.require(meta['sha256']==descriptor['sha256'],'original model/metadata SHA agreement')
    c.require(float(meta['optimizer']['t'])==4. and meta['optimizer']['dimensions']==167,'fixed t4 historical risk')
    fp=old_fingerprint(scope,arm,data,atoms,meta)
    c.event(operation='training_parameter_read',scope_id=scope['id'],level=scope['level'],arm=arm,
        path=descriptor['path'],model_parameters=True,numerical=False,data_scope='model-parameters')
    state=torch.load(path,map_location='cuda',weights_only=True)
    for key in ('mu','scale'):
        if key in state:c.require(torch.equal(state[key],atoms[key]),'old parameter frozen coordinate '+key)
    audit=readouts.audit(state,data)
    c.require(abs(audit['objective']-meta['optimizer']['objective'])<1e-10,'historical original objective replay')
    saved=meta['optimizer']
    c.require(saved['lbfgs_updates']<=1024 and saved['newton_updates']<=32 and saved['function_evaluations']<=20000,
        'unchanged historical NR2 numerical policy')
    return state,dict(scope_id=scope['id'],level=scope['level'],arm=arm,accepted=True,new_scientific_model=False,
        new_fit=False,path=descriptor['path'],sha256=descriptor['sha256'],metadata_path=descriptor['metadata_path'],
        metadata_sha256=descriptor['metadata_sha256'],risk_audit=audit,historical_fingerprint=fp,
        original_arm=descriptor.get('origin_arm',descriptor.get('arm')),t_readout=4.,training_rows=len(data['x']))

def parallel(jobs):
    if not jobs:return []
    parent=torch.cuda.current_stream()
    def invoke(fn):
        stream=torch.cuda.Stream()
        with torch.cuda.stream(stream):
            stream.wait_stream(parent);value=fn();stream.synchronize();return value
    with ThreadPoolExecutor(max_workers=4,thread_name_prefix='RFD1-LR') as pool:return list(pool.map(invoke,jobs))

@torch.no_grad()
def training_diagnostics(scope,arm,state,data,atoms,manifest,row_slots):
    """Frozen training CE on each original atomic class, not a task score."""
    strong=atoms['post'];n=144 if scope['level']=='source' else 288;t=48 if scope['level']=='source' else 64
    arrays={'X':{k:strong[k][:n] for k in ('x','y')},'A':{k:strong[k][n:2*n] for k in ('x','y')},
        'T':{k:strong[k][2*n:] for k in ('x','y')},'R':{k:atoms['RR'][k][t:] for k in ('x','y')}}
    arrays.update({name:atoms[name] for name in ('P_N','G_N','P_R','G_R')})
    means={};ledger=[]
    for name,source in arrays.items():
        loss=torch.nn.functional.cross_entropy(readouts.predict(state,source['x']),source['y'],reduction='none')
        for label in range(6):
            take=source['y']==label
            if not bool(take.any()):continue
            value=float(loss[take].mean());means[name,label]=value
            ledger.append(dict(scope_id=scope['id'],level=scope['level'],arm=arm,atom=name,class_id=label,
                is_U=label in scope['missing'],rows=int(take.sum()),conditional_CE=value))
    rule=next(item for item in manifest['arms'] if item['arm']==arm)
    composite=0.
    for label in range(6):
        group='U' if label in scope['missing'] else 'C'
        coeff=rule[group+'_class_coefficients']
        for slot,value in coeff.items():
            name=slot.removesuffix('_'+group)
            contribution=float(Fraction(value))/6*means[name,label];composite+=contribution
            ledger.append(dict(scope_id=scope['id'],level=scope['level'],arm=arm,atom=name,class_id=label,
                is_U=group=='U',class_coefficient=value,objective_contribution=contribution,in_optimized_risk=True))
    loss=torch.nn.functional.cross_entropy(readouts.predict(state,data['x']),data['y'],reduction='none')
    weighted=float((data['mass']*loss).sum())
    c.require(abs(composite-weighted)<1e-10,'atomic formula and actual original weighted data CE')
    c.require(len(row_slots)==len(data['x']),'complete per-row atom identities')
    slots=[]
    for name in sorted(set(row_slots)):
        index=torch.tensor([j for j,value in enumerate(row_slots) if value==name],device=data['x'].device)
        w=data['mass'][index];ce=float((w*loss[index]).sum())
        slots.append(dict(slot=name,rows=len(index),mass=float(w.sum()),weighted_CE=ce,conditional_CE=ce/float(w.sum())))
    c.require(abs(sum(row['weighted_CE'] for row in slots)-weighted)<1e-10,'disjoint risk slots sum once')
    blocks={name:float(state['weight'][:,lo:hi].square().sum()) for name,lo,hi in
        [('H96',0,96),('T11',96,107),('Q60-POS',107,167)]}
    return dict(scope_id=scope['id'],level=scope['level'],arm=arm,slots=slots,atomic_risks=ledger,
        data_CE=weighted,atomic_formula_CE=composite,atomic_replay_error=abs(composite-weighted),
        weight_squared_norms=blocks,regularization=.0025*sum(blocks.values()),query_reads=0)

def prepare_scope(scope,cfg,reader,manifest):
    started=time.perf_counter();atoms=reader.load_scope(scope);built=risk_builder.build(scope,atoms,manifest)
    c.require(set(built['risks'])==set(c.ARMS),'all21 fixed risks')
    refs=atoms['refs'];states={};entries=[]
    for arm in refs:
        state,entry=verify_reference(scope,arm,built['risks'][arm],atoms);states[arm]=state;entries.append(entry)
    signatures={arm:signature(scope,arm,data,atoms)[0] for arm,data in built['risks'].items()}
    directory=c.OUT/'scopes'/scope['id'];path=directory/'preparation.json'
    value=dict(passed=True,scope_id=scope['id'],level=scope['level'],risk_signatures=signatures,
        old_reference_arms=sorted(refs),contract_sha256=c.sha(c.OUT/'contract.json'),
        expected_new_fits=21-len(refs),original_old_fingerprint_replays=[e['historical_fingerprint'] for e in entries])
    if c.fs(path).exists():c.require(c.read(path)==value,'compatible registered preparation')
    else:c.immutable(path,value)
    c.immutable(directory/'material-audit.json',built['audit'])
    coordinate=directory/'coordinates.pt'
    if c.fs(coordinate).exists():
        saved=torch.load(c.fs(coordinate),map_location='cuda',weights_only=True)
        c.require(all(torch.equal(saved[k],atoms[k]) for k in ('mu','scale')),'same-scope frozen coordinate')
    else:save_tensor(coordinate,{k:atoms[k] for k in ('mu','scale')})
    return atoms,built,states,entries,dict(scope_id=scope['id'],level=scope['level'],prepare_seconds=time.perf_counter()-started,
        old_reused=len(refs),expected_new_fits=21-len(refs))

def fit_one(scope,arm,data,atoms,directory):
    path=directory/'models'/(arm+'.pt');side=path.with_suffix('.json');done=path.with_suffix('.complete.json')
    fingerprint,context=signature(scope,arm,data,atoms)
    if c.fs(done).exists():
        prior=c.verify_receipt(done)
        c.require(prior['fingerprint']==fingerprint and prior['contract_sha256']==c.sha(c.OUT/'contract.json'),
            'accepted endpoint original risk and contract')
        state=torch.load(c.fs(path),map_location='cuda',weights_only=True);audit=readouts.audit(state,data)
        log=c.read(side)['optimizer'];fresh=False
    else:
        state,log=readouts.fit(data,dict(scope_id=scope['id'],level=scope['level'],arm=arm))
        state=dict(state,mu=atoms['mu'],scale=atoms['scale']);audit=readouts.audit(state,data)
        save_tensor(path,state)
        c.write(side,dict(scope_id=scope['id'],level=scope['level'],arm=arm,sha256=c.sha(path),
            fingerprint=fingerprint,context=context,optimizer=log,risk_audit=audit,training_rows=len(data['x']),
            contract_sha256=c.sha(c.OUT/'contract.json')))
        c.seal(done,[path,side],scope_id=scope['id'],arm=arm,fingerprint=fingerprint,
            contract_sha256=c.sha(c.OUT/'contract.json'));fresh=True
    return state,dict(scope_id=scope['id'],level=scope['level'],arm=arm,accepted=True,new_scientific_model=True,
        new_fit=fresh,path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),metadata_sha256=c.sha(side),
        risk_audit=audit,t_readout=4.,training_rows=len(data['x']),optimizer_seconds=log['seconds'],
        lbfgs_updates=log['lbfgs_updates'],function_evaluations=log['function_evaluations'],newton_updates=log['newton_updates'])

def run_scope(scope,cfg,reader,manifest,reuse_only=False):
    started=time.perf_counter();c.guard();directory=c.OUT/'scopes'/scope['id'];marker=directory/'complete.json'
    prior=c.verify_receipt(marker) if c.fs(marker).exists() else None
    if reuse_only:c.require(prior is not None,'read-only accepted scope required')
    atoms,built,states,entries,timing=prepare_scope(scope,cfg,reader,manifest)
    risks=built['risks'];pending=[arm for arm in c.ARMS if arm not in atoms['refs']]
    if reuse_only:c.require(all(c.fs(directory/'models'/(arm+'.complete.json')).exists() for arm in pending),'readonly all models exist')
    def invoke(arm):
        state,entry=fit_one(scope,arm,risks[arm],atoms,directory)
        diagnostic=training_diagnostics(scope,arm,state,risks[arm],atoms,manifest,built['row_slots'][arm])
        return entry,diagnostic
    t0=time.perf_counter();outputs=parallel([lambda a=a:invoke(a) for a in pending]);wall=time.perf_counter()-t0
    diagnostics=[row[1] for row in outputs];entries.extend(row[0] for row in outputs)
    for arm,state in states.items():
        diagnostics.append(training_diagnostics(scope,arm,state,risks[arm],atoms,manifest,built['row_slots'][arm]))
    entries.sort(key=lambda row:c.ARMS.index(row['arm']))
    c.require(len(entries)==21 and {row['arm'] for row in entries}==set(c.ARMS),'all21 qualified scope endpoints')
    if reuse_only:c.require(not any(row['new_fit'] for row in entries),'readonly recovery never fits')
    timing.update(fit_and_diagnostic_wall_seconds=wall,total_seconds=time.perf_counter()-started,
        new_fits=sum(e['new_fit'] for e in entries),owned_scientific_models=len(pending),models=21,
        old_reused=len(atoms['refs']),query_reads=0)
    if prior is None:
        c.write(directory/'registry.json',dict(endpoints=entries));c.write(directory/'training-risks.json',diagnostics)
        c.write(directory/'timing.json',timing)
        files=[directory/'preparation.json',directory/'material-audit.json',directory/'coordinates.pt',
            directory/'registry.json',directory/'training-risks.json',directory/'timing.json']
        for entry in entries:
            files.extend([c.ROOT/entry['path'],c.ROOT/entry['metadata_path']])
            if entry['new_scientific_model']:files.append((c.ROOT/entry['path']).with_suffix('.complete.json'))
        c.seal(marker,files,scope_id=scope['id'],level=scope['level'],models=21,
            contract_sha256=c.sha(c.OUT/'contract.json'),owned_scientific_models=len(pending),old_reused=len(atoms['refs']),
            query_reads=0)
    else:
        c.require(prior['contract_sha256']==c.sha(c.OUT/'contract.json'),'same original accepted scope contract')
        c.require(all(c.sha(c.ROOT/p)==h for p,h in prior['files'].items()),'all accepted original members unchanged')
    return dict(entries=entries,timing=timing,complete_path=marker,material_audit=built['audit'],
        atomic_replay_error=max(row['atomic_replay_error'] for row in diagnostics))
