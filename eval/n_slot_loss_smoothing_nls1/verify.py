"""Independent NLS1 pilot metadata/hash verification; no tensor decoder/import."""
from __future__ import annotations
import ast
import importlib.util
import math
from pathlib import Path
import time
import uuid
import common as c

KERNELS=('K00P','K11P','K11Pperm')
POLICY=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,newton_max_updates=32,
    original_gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
FORBIDDEN=('H_reads','actual_H_reads','H_pre_reads','actual_H_pre_reads','query_pre_reads',
    'source_query_reads','source_query_post_reads','source_query_label_reads','query_reads',
    'target_U_training_numeric_reads','target_U_train_reads','historical_prediction_decodes',
    'historical_predictions_decoded','old_prediction_decodes','old_predictions_decoded','new_generation')

def _zero(value):
    if isinstance(value,dict):
        for key,item in value.items():
            if key in FORBIDDEN:c.require(item==0,'NLS1 pilot forbidden capability evidence '+key)
            _zero(item)
    elif isinstance(value,(list,tuple)):
        for item in value:_zero(item)

def _path(value,own=True):
    p=Path(value)
    if not p.is_absolute():p=c.ROOT/p
    c.require(p.absolute().is_relative_to((c.OUT if own else c.ROOT).absolute()),'NLS1 metadata path authority')
    return p

def _meta(descriptor):
    c.require(isinstance(descriptor,dict) and {'path','sha256'}<=set(descriptor),'explicit sealed JSON descriptor')
    p=_path(descriptor['path']);c.require(p.suffix.lower()=='.json','verifier decodes JSON metadata only')
    value=c.auth_json(p,descriptor['sha256'],'NLS1 independent metadata verification');_zero(value)
    c.require(isinstance(value,dict),'metadata object');return value

def _receipt(descriptor):
    receipt=_meta(descriptor);c.require(receipt.get('passed') is True,'accepted endpoint closure')
    for name,sha in receipt.get('files',{}).items():
        c.checked(_path(name,False),sha,'NLS1 sealed member opaque hash, no decoding')
    c.require(bool(receipt.get('files')),'nonempty endpoint closure')
    return receipt

def _num(value,name):
    c.require(isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value),'finite '+name)
    return float(value)

def _lookup(objects,names,default=None):
    for obj in objects:
        if isinstance(obj,dict):
            for name in names:
                if name in obj:return obj[name]
    return default

def _mask(mask):
    c.require(isinstance(mask,dict),'explicit producer N mask audit')
    aliases={'rows':('rows','row_count'),'N_rows':('N_rows',),'begin':('begin',),'end':('end',),
        'parents':('parents',),'views':('views',)}
    for field,expected in dict(rows=1488,N_rows=1152,begin=288,end=1440,parents=144,views=8).items():
        c.require(_lookup([mask],aliases[field])==expected,'unchanged N member mask '+field)
    c.require(abs(_num(mask.get('N_mass'),'N_mass')-1/30)<1e-12,'original N quality one thirtieth')
    for key in ('member_mask_verified','range_equal','parent_view_verified'):
        c.require(mask.get(key) is True,'mask producer verification '+key)

def _endpoint(entry,role_alias):
    sid=entry['scope_id'];kernel=entry['kernel'];meta=_meta(entry['metadata'])
    c.require(meta.get('scope_id',meta.get('role_id'))==sid and meta.get('kernel')==kernel,'endpoint scope/kernel identity')
    log=meta.get('solver_log',meta.get('fit_log',{}));audit=meta.get('audit',meta.get('acceptance',{}))
    objects=[meta,audit,log]
    c.require(_lookup(objects,('accepted',)) is True,'new objective accepted')
    c.require(log.get('accepted') is True and audit.get('accepted') is True,'fit and independent final audit both accepted')
    c.require(_lookup(objects,('n_loss_temperature',))==.25,'only fixed A1 temperature')
    c.require(_lookup(objects,('inference_temperature',))==1.,'inference original temperature1')
    c.require(_lookup(objects,('other_temperature','other_slots_temperature'))==1.,'non-N temperature1')
    c.require(_lookup(objects,('outer_temperature_prefactor','temperature_outside_CE_prefactor')) is True,'outer temperature prefactor retained')
    c.require(_lookup(objects,('lambda_W','lambda_x'))==.0025,'original W L2 unchanged')
    c.require(_lookup(objects,('bias_regularized',)) is False,'no bias regularization')
    c.require(meta.get('model_shape')==[6,167] and meta.get('bias_shape')==[6],'declared original model shape')
    c.require(_lookup(objects,('dimensions',))==167 and _lookup(objects,('row_count',))==1488,'original input shape')
    mask=meta.get('mask_audit');_mask(mask)
    mask_sha=meta.get('N_mask_sha256');c.require(isinstance(mask_sha,str) and len(mask_sha)==64,'N mask SHA')
    material=meta.get('material_fingerprint');c.require(isinstance(material,(str,dict)) and bool(material),'original material fingerprint')
    fp=meta.get('objective_fingerprint',log.get('objective_fingerprint'))
    c.require(isinstance(fp,dict) and fp.get('N_mask_sha256')==mask_sha,'objective binds exact N mask')
    c.require(_lookup([fp],('n_loss_temperature','temperature'))==.25,'objective binds temperature')
    c.require(meta.get('solver_policy')==POLICY,'unchanged numerical policy metadata')
    maxg=_num(_lookup([audit,log,meta],('max_gradient',)),'max_gradient')
    errj=_num(_lookup([audit,log,meta],('objective_replay_error',)),'objective_replay_error')
    errg=_num(_lookup([audit,log,meta],('gradient_replay_error',)),'gradient_replay_error')
    c.require(0<=maxg<=1e-5 and 0<=errj<1e-10 and 0<=errg<1e-10,'original new-target numerical gates')
    model=entry['model'];p=_path(model['path']);c.require(p.suffix.lower()=='.pt','opaque model payload has expected suffix')
    c.checked(p,model['sha256'],'new accepted model opaque hash; never tensor decode')
    if isinstance(meta.get('model'),dict):c.require(meta['model']==model,'metadata/model descriptor equality')
    closure=entry.get('complete',meta.get('complete'))
    c.require(isinstance(closure,dict),'explicit per-endpoint immutable closure descriptor')
    receipt=_receipt(closure)
    for desc in (entry['model'],entry['metadata']):
        c.require(receipt['files'].get(desc['path'])==desc['sha256'],'endpoint receipt binds model and metadata')
    lineage=role_alias.get('kernels',{}).get(kernel)
    c.require(isinstance(lineage,dict),'per-kernel old risk lineage in role alias')
    c.require(lineage.get('material_fingerprint')==material and lineage.get('N_mask_sha256')==mask_sha,
        'new objective uses certified original material and mask')
    for key in ('source_model','source_metadata'):
        d=lineage.get(key);c.require(isinstance(d,dict) and {'path','sha256'}<=set(d),'explicit old grid source '+key)
        c.checked(_path(d['path'],False),d['sha256'],'old grid '+key+' opaque SHA; no decode')
    return dict(scope_id=sid,kernel=kernel,accepted=True,max_gradient=maxg,objective_replay_error=errj,
        gradient_replay_error=errg,objective=_num(_lookup([audit,log],('objective',)),'new objective'),
        lbfgs_updates=_lookup([log],('lbfgs_updates',)),newton_updates=_lookup([log],('newton_updates',)),
        function_evaluations=_lookup([log],('function_evaluations',)),seconds=_lookup([log],('seconds',)),
        model=entry['model'],metadata=entry['metadata'],complete=closure,
        common_CE_audit=meta.get('common_CE_replay',meta.get('common_CE_audit',meta.get('common_CE',{}))))

def run(summarypath,expected=36):
    started=time.perf_counter();p=_path(summarypath);s=c.read(p);_zero(s.get('permissions',{}))
    c.require(s.get('passed') is True,'execution accepted before independent pilot verification')
    endpoints=s.get('endpoints',[]);records=s.get('role_records',[])
    c.require(len(endpoints)==expected and expected%3==0,'complete expected A1 matrix')
    ids=[(r['scope_id'],r['kernel']) for r in endpoints]
    c.require(len(ids)==len(set(ids)) and all(k in KERNELS for _,k in ids),'unique registered kernel endpoints')
    scopes={sid for sid,_ in ids};c.require(len(scopes)==expected//3,'three endpoints per scope')
    c.require(len(records)==len(scopes) and {r['role_id'] for r in records}==scopes,'complete role alias/diagnostic registry')
    p0=_meta(s['P0']);engineering=_meta(s['engineering'])
    c.require(p0.get('passed',True) is True and engineering.get('passed') is True,'P0 and synthetic/CUDA engineering passed')
    registered=p0.get('pilot_ids',p0.get('cfg',{}).get('pilot_ids'))
    c.require(isinstance(registered,list) and set(registered)==scopes,'same original registered pilot members')
    aliases={};role_rows=[]
    for r in records:
        sid=r['role_id'];alias=_meta(r['alias']);diag=_meta(r['diagnostics'])
        c.require(alias.get('passed') is True and alias.get('role_id',alias.get('scope_id'))==sid,'role alias identity passed')
        c.require(alias.get('A0_aliases')==3 and alias.get('S_alias') is True,'three A0 and S exact alias checks')
        c.require(diag.get('passed') is True and diag.get('role_id',diag.get('scope_id'))==sid,'role diagnostic identity passed')
        aliases[sid]=alias;role_rows.append(dict(role_id=sid,A0_aliases=3,S_alias=True,
            load_seconds=r.get('load_seconds'),training_wall_seconds=r.get('training_wall_seconds')))
    rows=[_endpoint(entry,aliases[entry['scope_id']]) for entry in endpoints]
    c.require(all({k for sid0,k in ids if sid0==sid}==set(KERNELS) for sid in scopes),'all three kernels for each pilot role')
    return dict(passed=True,metadata_and_opaque_hash_only=True,expected_new_models=expected,accepted_new_models=len(rows),
        roles=len(scopes),A0_aliases=3*len(scopes),S_aliases=len(scopes),endpoint_rows=rows,role_rows=role_rows,
        query_decodes=0,tensor_decodes=0,new_training=0,unchanged_numerical_thresholds=True,
        shape_checks_are_producer_metadata=True,summary=c.descriptor(p),seconds=time.perf_counter()-started)

def engineering():
    _mask(dict(rows=1488,N_rows=1152,begin=288,end=1440,parents=144,views=8,N_mass=1/30,
        member_mask_verified=True,range_equal=True,parent_view_verified=True))
    rejected=[]
    for value in (dict(H_reads=1),dict(nested=[dict(source_query_post_reads=1)]),dict(old_prediction_decodes=1)):
        try:_zero(value)
        except RuntimeError:rejected.append(True)
    c.require(len(rejected)==3,'forbidden metadata-read evidence rejected')
    bad=False
    try:_mask(dict(rows=1488,N_rows=1151,begin=288,end=1440,parents=144,views=8,N_mass=1/30))
    except RuntimeError:bad=True
    c.require(bad,'wrong N mask rejected')
    return dict(passed=True,synthetic_only=True,tensor_decodes=0,new_training=0,
        forbidden_reads_rejected=True,mask_mismatch_rejected=True)

def synthetic_closeout():
    """Exercise all36 closures and report using artificial bytes/JSON only."""
    root=c.ROOT/'outputs/n-slot-loss-smoothing-nls1/synthetic-closeout'/uuid.uuid4().hex
    spec=importlib.util.spec_from_file_location('nls1_verify_private_'+uuid.uuid4().hex,c.CODE/'common.py')
    private=importlib.util.module_from_spec(spec);spec.loader.exec_module(private)
    private.OUT=root;private.DOC=root/'documents'
    def definitions(filename):
        namespace={}
        for node in ast.parse((c.CODE/filename).read_text(encoding='utf8')).body:
            if isinstance(node,(ast.Import,ast.ImportFrom)):
                if isinstance(node,ast.Import) and any(v.name=='common' for v in node.names):continue
                exec(compile(ast.Module(body=[node],type_ignores=[]),filename,'exec'),namespace)
            elif isinstance(node,(ast.Assign,ast.FunctionDef)):
                exec(compile(ast.Module(body=[node],type_ignores=[]),filename,'exec'),namespace)
        namespace['c']=private;return namespace
    v=definitions('verify.py');r=definitions('report.py')
    old=root/'source/opaque-old.pt';oldmeta=root/'source/old.json'
    private.atomic(old,b'explicit synthetic opaque bytes; not a Torch model')
    private.immutable(oldmeta,dict(passed=True,synthetic_only=True))
    pilot_ids=['source/synthetic/'+str(i) for i in range(12)]
    p0=root/'P0.json';eng=root/'engineering.json'
    private.immutable(p0,dict(passed=True,pilot_ids=pilot_ids));private.immutable(eng,dict(passed=True))
    endpoints=[];records=[]
    mask=dict(passed=True,rows=1488,N_rows=1152,begin=288,end=1440,parents=144,views=8,N_mass=1/30,
        member_mask_verified=True,range_equal=True,parent_view_verified=True)
    for i,sid in enumerate(pilot_ids):
        directory=root/'roles'/str(i);kernels={}
        for kernel in KERNELS:
            target=directory/kernel;model=target/'model.pt';metadata=target/'metadata.json';complete=target/'complete.json'
            private.atomic(model,b'explicit synthetic-only model placeholder '+kernel.encode())
            descriptor=private.descriptor(model);masksha='a'*64;material='synthetic-material/'+kernel
            kernels[kernel]=dict(material_fingerprint=material,N_mask_sha256=masksha,
                source_model=private.descriptor(old),source_metadata=private.descriptor(oldmeta))
            private.immutable(metadata,dict(accepted=True,scope_id=sid,kernel=kernel,model=descriptor,
                model_shape=[6,167],bias_shape=[6],n_loss_temperature=.25,inference_temperature=1.,
                other_temperature=1.,outer_temperature_prefactor=True,lambda_W=.0025,bias_regularized=False,
                dimensions=167,row_count=1488,mask_audit=mask,N_mask_sha256=masksha,material_fingerprint=material,
                objective_fingerprint=dict(N_mask_sha256=masksha,temperature=.25),solver_policy=POLICY,
                audit=dict(accepted=True,max_gradient=1e-7,objective_replay_error=1e-13,gradient_replay_error=1e-13,objective=.2),
                solver_log=dict(accepted=True,seconds=.01,lbfgs_updates=3,newton_updates=0,function_evaluations=4),
                common_CE_replay=dict(objective=.3,max_gradient=.1)))
            private.seal(complete,[model,metadata],synthetic_only=True)
            endpoints.append(dict(scope_id=sid,kernel=kernel,model=descriptor,metadata=private.descriptor(metadata),
                complete=private.descriptor(complete)))
        alias=directory/'alias.json';diag=directory/'diagnostics.json'
        private.immutable(alias,dict(passed=True,role_id=sid,A0_aliases=3,S_alias=True,kernels=kernels))
        private.immutable(diag,dict(passed=True,role_id=sid,source_query_reads=0))
        records.append(dict(role_id=sid,alias=private.descriptor(alias),diagnostics=private.descriptor(diag),load_seconds=.1,training_wall_seconds=.01))
    summary=root/'summary.json';private.immutable(summary,dict(passed=True,status='synthetic-only',activity_seconds=1.,
        P0=private.descriptor(p0),engineering=private.descriptor(eng),endpoints=endpoints,role_records=records,
        permissions=dict(H_reads=0,source_query_reads=0,old_predictions_decoded=0)))
    proof=v['run'](summary);result=r['render'](summary,verification=proof)
    files=[summary,p0,eng,private.ROOT/result['report']['path'],*[private.ROOT/d['path'] for d in result['attachments']]]
    private.seal(root/'complete.json',files,synthetic_only=True);private.verify_receipt(root/'complete.json')
    return dict(passed=True,synthetic_only=True,accepted_fake_endpoints=36,private_common=True,
        report_readback=True,tensor_decodes=0,new_training=0,live_output_unchanged=True)
