"""NLS1 full-source independent metadata/hash audit, without tensor readers."""
from __future__ import annotations
import math
from pathlib import Path
import time
import common as c

KERNELS=('K00P','K11P','K11Pperm')
ARMS=tuple(k+'_'+a for k in KERNELS for a in ('A0','A1'))+('S',)
POLICY=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,newton_max_updates=32,
    original_gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
FORBIDDEN=('H_reads','actual_H_reads','H_pre_reads','actual_H_pre_reads','query_pre_reads',
    'target_U_training_numeric_reads','target_U_train_reads','new_generation')

def _base():return c.OUT.parent if c.OUT.name=='full' else c.OUT

def _path(value,own=True):
    p=Path(value)
    if not p.is_absolute():p=c.ROOT/p
    c.require(p.absolute().is_relative_to((_base() if own else c.ROOT).absolute()),'full metadata path authority')
    return p

def _zero(value):
    if isinstance(value,dict):
        for key,item in value.items():
            if key in FORBIDDEN:c.require(item==0,'full-source forbidden read evidence '+key)
            _zero(item)
    elif isinstance(value,(list,tuple)):
        for item in value:_zero(item)

def _meta(d):
    c.require(isinstance(d,dict) and {'path','sha256'}<=set(d),'explicit full metadata descriptor')
    p=_path(d['path']);c.require(p.suffix.lower()=='.json','full verifier JSON decode only')
    value=c.auth_json(p,d['sha256'],'NLS1 full independent metadata');_zero(value)
    c.require(isinstance(value,dict),'full metadata object');return value

def _opaque(d):
    c.require(isinstance(d,dict) and {'path','sha256'}<=set(d),'explicit opaque file descriptor')
    c.checked(_path(d['path'],False),d['sha256'],'full immutable file hash; no payload decoding')

def _receipt(d):
    value=_meta(d);c.require(value.get('passed') is True and bool(value.get('files')),'passed nonempty full closure')
    for name,sha in value['files'].items():_opaque(dict(path=name,sha256=sha))
    return value

def _num(value,name):
    c.require(isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value),'finite '+name)
    return float(value)

def _get(objects,*names,default=None):
    for obj in objects:
        if isinstance(obj,dict):
            for name in names:
                if name in obj:return obj[name]
    return default

def _member(receipt,d):c.require(receipt['files'].get(d['path'])==d['sha256'],'closure binds exact member '+d['path'])

def _barriers(value):
    c.require(isinstance(value,dict),'explicit phase barrier metadata')
    ordered=['models_sealed','query_post_started','new_predictions_sealed',
        'labels_and_old_scored_started','scored_inputs_sealed','statistics_started']
    stamps=[]
    for name in ordered:
        item=value.get(name)
        if isinstance(item,dict):item=_get([item],'sequence','monotonic','timestamp','time')
        c.require(isinstance(item,(int,float,str)) and not isinstance(item,bool),'explicit barrier time/order '+name)
        stamps.append(item)
    c.require(all(type(x) is type(stamps[0]) or isinstance(x,(int,float)) and isinstance(stamps[0],(int,float)) for x in stamps),
        'comparable barrier coordinates')
    c.require(all(a<b for a,b in zip(stamps,stamps[1:])),'all-model/post/prediction/label/score/statistics order')
    return dict(passed=True,order=ordered,values=stamps)

def _accepted(entry,alias,oldref):
    sid,kernel=entry['scope_id'],entry['kernel'];m=_meta(entry['metadata'])
    c.require(m.get('scope_id',m.get('role_id'))==sid and m.get('kernel')==kernel,'new scope/kernel identity')
    audit=m.get('audit',{});log=m.get('solver_log',m.get('fit_log',{}));objs=[m,audit,log]
    c.require(m.get('accepted') is True and audit.get('accepted') is True and log.get('accepted') is True,'accepted new target and solver')
    for names,expected in [(('n_loss_temperature',),.25),(('inference_temperature',),1.),
        (('other_temperature','other_slots_temperature'),1.),(('lambda_W','lambda_x'),.0025),
        (('bias_regularized',),False),(('outer_temperature_prefactor','temperature_outside_CE_prefactor'),True),
        (('dimensions',),167),(('row_count',),1488)]:
        c.require(_get(objs,*names)==expected,'fixed new-target field '+names[0])
    c.require(m.get('model_shape')==[6,167] and m.get('bias_shape')==[6],'declared original model shape')
    c.require(m.get('solver_policy')==POLICY,'original solver/gates policy')
    mask=m.get('mask_audit',{})
    for key,expected in dict(rows=1488,N_rows=1152,begin=288,end=1440,parents=144,views=8).items():
        c.require(mask.get(key)==expected,'fixed N mask '+key)
    c.require(abs(_num(mask.get('N_mass'),'N mass')-1/30)<1e-12,'N original mass')
    c.require(all(mask.get(k) is True for k in ('member_mask_verified','range_equal','parent_view_verified')),'N membership producer audit')
    fp=m.get('objective_fingerprint',{});masksha=m.get('N_mask_sha256')
    c.require(isinstance(masksha,str) and len(masksha)==64 and fp.get('N_mask_sha256')==masksha,'objective/mask binding')
    c.require(_get([fp],'temperature','n_loss_temperature')==.25,'objective temperature binding')
    old=alias.get('kernels',{}).get(kernel,{})
    c.require(old.get('material_fingerprint')==m.get('material_fingerprint') and bool(m.get('material_fingerprint')),
        'same certified material fingerprint')
    c.require(old.get('N_mask_sha256')==masksha,'same original N mask')
    c.require(old.get('source_model')==oldref['model'] and old.get('source_metadata')==oldref['metadata'],
        'A1 lineage matches corresponding old A0 endpoint')
    _opaque(entry['model']);receipt=_receipt(entry['complete'])
    _member(receipt,entry['model']);_member(receipt,entry['metadata'])
    if isinstance(m.get('model'),dict):c.require(m['model']==entry['model'],'model descriptor sidecar equality')
    maxg=_num(audit.get('max_gradient'),'new target max gradient');je=_num(audit.get('objective_replay_error'),'J replay')
    ge=_num(audit.get('gradient_replay_error'),'gradient replay')
    c.require(0<=maxg<=1e-5 and 0<=je<1e-10 and 0<=ge<1e-10,'unchanged numerical thresholds')
    return dict(scope_id=sid,kernel=kernel,arm=entry['arm'],origin=entry.get('origin'),reused_pilot=entry.get('reused_pilot'),
        objective=_num(audit.get('objective'),'objective'),max_gradient=maxg,objective_replay_error=je,gradient_replay_error=ge,
        lbfgs_updates=log.get('lbfgs_updates'),newton_updates=log.get('newton_updates'),
        function_evaluations=log.get('function_evaluations'),seconds=log.get('seconds'),
        common_CE_replay=m.get('common_CE_replay',{}),objective_source=fp.get('source_sha256'),
        model=entry['model'],metadata=entry['metadata'],complete=entry['complete'])

def _bootstrap(summary):
    b=summary.get('bootstrap',{});c.require(b.get('passed') is True,'bootstrap independent proof passed')
    c.require(b.get('draws')==10000 and b.get('seed')==2026110401,'fixed bootstrap draws/seed')
    c.require(b.get('CUDA64') is True,'CUDA float64 statistics')
    c.require(b.get('CPU_fixed_draws')==64,'fixed64 CPU independent replay')
    c.require(0<=_num(b.get('max_abs_error'),'CPU/GPU statistics replay')<1e-12,'independent bootstrap replay threshold')
    return b

def run(summarypath):
    started=time.perf_counter();path=_path(summarypath);s=c.read(path);_zero(s.get('permissions',{}))
    c.require(s.get('passed') is True and s.get('error') is None,'full execution complete without error')
    reg=_meta(s['training_registry']);c.require(reg.get('passed') is True,'training registry accepted')
    new=reg.get('new_endpoints',[]);old=reg.get('old_references',[]);allentries=reg.get('endpoints',[]);roles=reg.get('role_records',[])
    c.require(len(new)==360 and len(old)==480 and len(allentries)==840 and len(roles)==120,'full840 model registry')
    keys=[(e['scope_id'],e['arm']) for e in allentries]
    c.require(len(keys)==len(set(keys)) and {a for _,a in keys}==set(ARMS),'unique complete seven pipelines')
    scopes={sid for sid,_ in keys};c.require(len(scopes)==120,'all120 source roles')
    c.require(all({a for ss,a in keys if ss==sid}==set(ARMS) for sid in scopes),'seven pipelines per role')
    identities=lambda entries:{(e['scope_id'],e['arm'],e['model']['sha256'],e['metadata']['sha256']) for e in entries}
    c.require(identities(allentries)==identities(new+old),'combined endpoint registry equals exact new+old union')
    c.require({r['role_id'] for r in roles}==scopes,'complete role source records')
    oldmap={}
    for entry in old:
        _opaque(entry['model']);_opaque(entry['metadata']);oldmap[(entry['scope_id'],entry['arm'])]=entry
    aliases={};diagnostic_rows=[]
    for record in roles:
        sid=record['role_id'];alias=_meta(record['alias']);diag=_meta(record['diagnostics'])
        c.require(alias.get('passed') is True and alias.get('role_id',alias.get('scope_id'))==sid,'old-risk alias identity')
        c.require(alias.get('A0_aliases')==3 and alias.get('S_alias') is True,'all A0 and S exact aliases')
        c.require(diag.get('passed') is True and diag.get('role_id',diag.get('scope_id'))==sid,'training-only diagnostic identity')
        aliases[sid]=alias
        for row in diag.get('gradient_comparison',[]):
            c.require(row.get('role_id',sid)==sid,'training diagnostic role overlap agrees')
            diagnostic_rows.append({'role_id':sid,**row})
    c.require(len(diagnostic_rows)==360,'three training-only gradient comparisons per role')
    endpoint_rows=[_accepted(e,aliases[e['scope_id']],oldmap[(e['scope_id'],e['kernel']+'_A0')]) for e in new]
    reused=[e for e in new if e.get('reused_pilot') is True];fresh=[e for e in new if e.get('reused_pilot') is False]
    c.require(len(reused)==36 and len(fresh)==324 and all(e.get('origin')=='pilot' for e in reused)
        and all(e.get('origin')=='full' for e in fresh),'36pilot reuse +324new exact provenance')
    pilot_path=_base()/'pilot-summary.json';pilot=c.read(pilot_path)
    pilot_entries={(e['scope_id'],e['kernel']):e for e in pilot['endpoints']}
    for entry in reused:
        p=pilot_entries[(entry['scope_id'],entry['kernel'])]
        c.require(all(entry[k]==p[k] for k in ('model','metadata','complete')),'reused pilot byte identities unchanged')
    models=_receipt(s['models_complete']);_member(models,s['training_registry'])
    c.require(models.get('new_models')==360 and models.get('old_refs')==480 and
        _get([models],'logical','logical_endpoints')==840,'models global count barrier')
    for entry in allentries:
        _member(models,entry['model']);_member(models,entry['metadata'])
    predictions=_receipt(s['predictions_complete'])
    c.require(_get([predictions],'new_prediction_rows','new_rows','rows')==8640,'all8640 new predictions sealed')
    c.require(_get([predictions],'labels_decoded','labels_read') is False,'prediction barrier before labels')
    bound=_get([predictions],'models_complete_sha256','models_sha256')
    if bound is None and isinstance(predictions.get('models_complete'),dict):bound=predictions['models_complete'].get('sha256')
    c.require(bound==s['models_complete']['sha256'],'predictions bind frozen model barrier')
    evaluation=_receipt(s['evaluation_complete']);ev=s.get('evaluation_summary',{});_zero(ev)
    for key,value in dict(source_tasks=120,prediction_rows=20160,independent_contents=18,independent_visits=288,
        role_events_per_arm=2880).items():c.require(ev.get(key)==value,'full evaluation support '+key)
    c.require(ev.get('main_candidate')=='K11P_A1' and len(ev.get('performance',[]))==7,'fixed candidate and seven performance rows')
    c.require(len(ev.get('comparisons',[]))==5,'fixed five comparisons')
    for row in ev['comparisons']:
        lo=_num(row.get('lower99'),'lower99');hi=_num(row.get('upper99'),'upper99')
        c.require(lo<=hi,'valid ordered family interval')
        if 'supported_positive' in row:c.require(row['supported_positive']==(lo>0),'support sign replay')
    b=_bootstrap(ev);barrier=_barriers(s.get('barriers'))
    return dict(passed=True,metadata_and_opaque_hash_only=True,new_models360=True,old_references480=True,
        accepted_new_models=360,reused_pilot_models=36,new_full_fits=324,roles=120,logical_endpoints=840,
        new_prediction_rows=8640,total_scored_rows=20160,distinct_contents=18,distinct_visits=288,
        endpoint_rows=endpoint_rows,training_diagnostic_rows=diagnostic_rows,bootstrap=b,barriers=barrier,
        tensor_decodes=0,new_training=0,new_inference=0,new_scoring=0,new_statistics=0,
        shape_and_gradient_are_authenticated_producer_metadata=True,summary=c.descriptor(path),
        seconds=time.perf_counter()-started)

def engineering():
    _zero(dict(H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,source_query_post_reads=120))
    forbidden=False
    try:_zero(dict(H_reads=1))
    except RuntimeError:forbidden=True
    c.require(forbidden,'H forbidden in full source')
    _barriers(dict(zip(['models_sealed','query_post_started','new_predictions_sealed',
        'labels_and_old_scored_started','scored_inputs_sealed','statistics_started'],range(6))))
    failed=False
    try:_barriers(dict(models_sealed=2,query_post_started=1,new_predictions_sealed=3,
        labels_and_old_scored_started=4,scored_inputs_sealed=5,statistics_started=6))
    except RuntimeError:failed=True
    c.require(failed,'wrong label/model ordering rejected')
    return dict(passed=True,synthetic_only=True,no_tensors=True,ordering_negative_rejected=True,forbidden_H_rejected=True)
