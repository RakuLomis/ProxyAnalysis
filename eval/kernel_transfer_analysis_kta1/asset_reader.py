"""Closed source-training and lawful C readers; no H/query/target-U route."""
from __future__ import annotations
from collections import OrderedDict
from copy import deepcopy
import hashlib
try:
    from . import common as c
    from . import inventory,scopes,legacy_math
except ImportError:
    import common as c
    import inventory,scopes,legacy_math

ATOMIC=[f'{f}_{d}' for f in ('W','P','U','E','R_unique','R_packet') for d in ('up','down')]
POS=[f'Z167-POS_x{i:03d}' for i in range(167)]
IDENTITY=['visit_token','protocol','content_id','label_id']
_CFG=None
_READER=None
_ASSETS=None
_COUNTS=dict(training_tensor_reads=0,training_arrow_reads=0,kernel_tensor_reads=0,
             H_reads=0,source_query_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)


def access_snapshot():return deepcopy(_COUNTS)


def configure(cfg):
    global _CFG,_READER,_ASSETS
    inventory.validate(cfg)
    if _CFG is not None:c.require(c.data_bytes(_CFG)==c.data_bytes(cfg),'immutable closed numerical reader inventory')
    _CFG=deepcopy(cfg);_ASSETS=legacy_math.source_assets(cfg);_READER=_make_reader(cfg)
    return dict(passed=True,source_scopes=120,narrow_packages=840,numerical_reads=0,
                H_reader=False,source_query_reader=False,target_U_reader=False)


def _authorized(role):
    c.require(_CFG is not None,'configure source-only reader first')
    inventory.authorize_scope(_CFG,role)
    c.require(role['id'] in _CFG['allowed_training_scope_ids'],'registered source scope is not numerically authorized in this pilot')
    c.science_authorized();c.guard()


def _barrier(role,contents,descriptor):
    c.require(isinstance(descriptor,dict) and {'path','sha256'}<=set(descriptor),'held C truth requires explicit new prediction seal')
    name=inventory.canonical(descriptor['path']);path=c.ROOT/name
    c.require(path.absolute().is_relative_to(c.OUT.absolute()),'only current KTA1 prediction barrier grants held C truth')
    value=c.auth_json(path,descriptor['sha256'],'new KTA1 held-C prediction barrier')
    c.require(value.get('passed') is True and value.get('role_id')==role['id']
        and set(map(str,contents))<=set(map(str,value.get('held_contents',[])))
        and value.get('labels_read',False) is False,'barrier binds this role and held content before truth')
    return value


def _read(role,name,contents,columns,*,purpose,held=False,side=None,barrier=None):
    import pyarrow.dataset as ds
    _authorized(role);chosen=sorted(set(map(str,contents)));c.require(chosen,'nonempty registered training projection')
    c.require(name in inventory.PACKAGES and name in _CFG['packages'][role['id']],'narrow package capability only')
    target=name.startswith('C-');allowed=role['C_contents'] if target else role['train_contents']
    c.require(set(chosen)<=set(allowed) and not set(chosen)&set(role['validation_contents']),'no source-query or target-U content')
    if target and held and side=='post':_barrier(role,chosen,barrier)
    d=_CFG['packages'][role['id']][name]
    inventory.authorize(_CFG,d['path'],'training')
    md=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'authorized narrow package original sidecar')
    c.require(md['role_id']==role['id'] and md['kind']==name and md['sha256']==d['sha256']
        and md['columns']==d['columns'] and md['rows']==d['expected_rows'] and set(columns)<=set(md['columns']),
        'unchanged authenticated package schema')
    path=c.checked(c.ROOT/d['path'],d['sha256'],'lawful prefiltered source/C package')
    field='content_token' if name in ('C-paired','C-group-pre','C-group-post') else 'content_id'
    values=[scopes.token(x) for x in chosen] if field=='content_token' else chosen
    predicate=ds.field(field).isin(values)
    if field=='content_id':predicate=predicate & ds.field('protocol').isin([role['target']] if target else role['sources'])
    _COUNTS['training_arrow_reads']+=1
    c.guard();frame=ds.dataset(str(path),format='parquet').to_table(columns=columns,filter=predicate).to_pandas();c.guard()
    c.require(len(frame)>0 and set(frame[field].astype(str))==set(values) and not frame.isna().any().any(),
              'complete requested content projection')
    c.event(operation='KTA1_source_C_package_projection',path=d['path'],sha256=d['sha256'],scope_id=role['id'],
        package=name,purpose=purpose,side=side,rows=len(frame),columns=columns,contents=chosen,
        filtered_before_numeric=True,numerical=any(v in columns for v in [*ATOMIC,*POS,'pre_W_up','post_W_up']),
        data_scope='lawful-held-C-after-seal' if held and side=='post' else 'legal-source-or-C-training',
        H_reads=0,query_pre_reads=0,source_query_reads=0,target_U_training_numeric_reads=0)
    return frame,d


def target_atomic(role,kind,contents,side='both',purpose='kernel-train',barrier=None):
    c.require(kind in ('P','G') and side in ('pre','post','both'),'exact P/G side capability')
    _authorized(role);chosen=sorted(set(map(str,contents)))
    training=purpose.startswith('kernel') or purpose.startswith('train')
    if training:scopes.kernel_scope(_CFG,role,chosen)
    else:
        candidates=_CFG['scope_dag'][role['id']]['heads']
        c.require(any(set(chosen)<=set(h['held_contents']) for h in candidates),'registered held-C projection only')
        c.require(side!='both','diagnostic target inputs and truth require separate capabilities')
    ident=['content_token','local_visit']
    if kind=='P':
        columns=ident+(['pre_'+f for f in ATOMIC] if side in ('pre','both') else [])+(['post_'+f for f in ATOMIC] if side in ('post','both') else [])
        frame,_=_read(role,'C-paired',chosen,columns,purpose=purpose,held=not training,side=side,barrier=barrier)
        def one(which):
            out=frame[ident].copy();out[ATOMIC]=frame[[which+'_'+f for f in ATOMIC]].to_numpy();return out
        result=(one('pre'),one('post')) if side=='both' else one(side)
    else:
        def one(which):
            frame,_=_read(role,'C-group-'+which,chosen,ident+ATOMIC,purpose=purpose,
                          held=not training,side=which,barrier=barrier)
            return frame
        result=(one('pre'),one('post')) if side=='both' else one(side)
    for frame in result if isinstance(result,tuple) else [result]:
        c.require(frame.groupby('content_token').local_visit.nunique().eq(4).all(),'four independent side-local visits per C content')
    return result


def source_atomic(role,contents=None,purpose='source-training-pre'):
    chosen=role['train_contents'] if contents is None else contents
    frame,_=_read(role,'source-pre-flow',chosen,IDENTITY+ATOMIC,purpose=purpose,side='pre')
    c.require(set(frame.protocol)==set(role['sources']) and frame.groupby(['protocol','content_id']).visit_token.nunique().eq(4).all(),
              'source-only complete four-repeat pre-flow rows')
    frame['local_visit']=frame.visit_token.astype(str);frame['content_token']=frame.content_id.map(scopes.token)
    return frame


def post_visits(role,name,contents,purpose='post-train',barrier=None):
    c.require(name in ('source-post','C-post'),'only legal source/target-C post summaries')
    held=name=='C-post' and purpose.startswith(('held','score'))
    frame,_=_read(role,name,contents,IDENTITY+POS,purpose=purpose,held=held,side='post',barrier=barrier)
    c.require(frame.visit_token.is_unique,'post summary has one row per visit')
    return frame


def _make_reader(cfg):
    base=_ASSETS.TrainingReader
    class SourceReader(base):
        def __init__(self):
            self._root=c.ROOT;self._guard=c.guard;self._scopes=deepcopy(cfg['scope_registry']);self._entries=deepcopy(cfg['entries'])
            self._fixed=deepcopy(cfg['fixed']);self._cache=OrderedDict();self._hashes={};self._log=self._event
        def _event(self,**event):
            if event.get('numerical') is True:
                inventory.authorize_scope(cfg,cfg['scope_registry'][event['scope_id']])
                for k in ('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads'):
                    c.require(event.get(k,0)==0,'cannot overwrite forbidden inherited counter');event[k]=0
            c.event(**event)
        def _check(self,name,expected):
            inventory.canonical(name);c.require(self._fixed.get(name)==expected,'exact inherited source descendant')
            return c.checked(c.ROOT/name,expected,'certified source training member')
        def _tensor(self,desc,scope):
            _authorized(scope);inventory.authorize(cfg,desc['path'],'training');_COUNTS['training_tensor_reads']+=1
            return super()._tensor(desc,scope)
        def _frame(self,desc,scope,identity):
            _authorized(scope);inventory.authorize(cfg,desc['path'],'training');_COUNTS['training_arrow_reads']+=1
            return super()._frame(desc,scope,identity)
        def load_scope(self,scope):
            import torch
            _authorized(scope);sid=scope['id']
            if sid in self._cache:self._cache.move_to_end(sid);return self._cache[sid]
            entry=self._entries[sid];core=self._tensor(entry['core'],scope);mu,scale=core['mu'],core['scale']
            c.require(mu.shape==scale.shape==(167,) and mu.dtype==scale.dtype==torch.float64 and mu.is_cuda
                and torch.isfinite(mu).all() and torch.isfinite(scale).all() and (scale>0).all(),'original CUDA64 role coordinates')
            post=self._frame(entry['source_post_identity'],scope,True);pre=self._frame(entry['source_pre_identity'],scope,True)
            target=self._frame(entry['C_identity'],scope,True)
            c.require(len(post)==len(pre)==144 and len(target)==48,'original144 source and48 C visits')
            members=[_ASSETS._member(row,i,'source-post') for i,row in enumerate(post.to_dict('records'))]
            members += [_ASSETS._member(row,144+i,'plain-CORAL') for i,row in enumerate(post.to_dict('records'))]
            members += [_ASSETS._member(row,288+i,'target-C') for i,row in enumerate(target.to_dict('records'))]
            strong=_ASSETS._with_members(core['datasets']['S'],members);_ASSETS._quality(strong,336)
            c.require(torch.equal(strong['y'],torch.tensor([m['class_id'] for m in members],device=mu.device)),'original S row-order labels')
            native={k:self._native(scope,entry[k+'_N'],pre,mu,scale) for k in ('P','G')}
            lp={k:_ASSETS._lp(scope,strong,v,mu,scale) for k,v in native.items()}
            atomic=dict(canonical_S=strong,canonical_LP=lp['P'],canonical_GLP=lp['G'],P_N=native['P'],G_N=native['G'],mu=mu,scale=scale)
            summary,descriptor=_read(scope,'source-pre',scope['train_contents'],IDENTITY+POS,purpose='RawPre-fixed-small-training',side='pre')
            result=dict(scope=deepcopy(scope),scope_id=sid,atoms=atomic,source_pre_summary=summary,
                source_pre_summary_certificate=dict(passed=True,scope_id=sid,rows=144,path=descriptor['path'],
                    sha256=descriptor['sha256'],authorized_training_only=True),
                model_refs=deepcopy(cfg['model_refs'][sid]),**atomic)
            c.require(len(summary)==144 and summary.visit_token.is_unique,'144 lawful raw pre summary rows')
            self._cache[sid]=result
            while len(self._cache)>1:self._cache.popitem(last=False)
            return result
    return SourceReader()


def load_scope(role):
    _authorized(role);value=_READER.load_scope(role)
    if 'source_pre_flow' not in value:value['source_pre_flow']=source_atomic(role)
    if 'lr_references' not in value:
        refs={}
        for name in ('S','K00-P','K00-G'):
            state,d,md=parameter(role,name);refs[name]=dict(state=state,descriptor=d,metadata=md)
        refs['RawPre-small']=None;value['lr_references']=refs
    return value


def parameter(role,risk):
    import torch
    _authorized(role);d=_CFG['model_refs'][role['id']][risk]
    c.require(d is not None,'no fabricated compatible reference parameter')
    inventory.authorize(_CFG,d['path'],'parameter')
    md=c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'accepted original source parameter metadata')
    c.require(md['sha256']==d['sha256'] and md.get('optimizer',{}).get('accepted') is True,'old parameter identity and numerical acceptance')
    state=torch.load(c.checked(c.ROOT/d['path'],d['sha256'],'original accepted source parameter'),map_location='cuda:0',weights_only=True)
    c.event(operation='KTA1_source_reference_parameter',scope_id=role['id'],risk=risk,numerical=True,path=d['path'],
            H_reads=0,query_pre_reads=0,source_query_reads=0,target_U_training_numeric_reads=0)
    return state,deepcopy(d),md


def old_kernel(role,kind):
    import torch
    _authorized(role);c.require(kind in ('P','G'),'registered P/G kernel only')
    d=_CFG['kernel_assets'][role['id']][kind];inventory.authorize(_CFG,d['path'],'kernel')
    seal=c.auth_json(c.ROOT/d['complete_path'],d['complete_sha256'],'old exact full-C kernel completion')
    c.require(seal['files'].get(d['path'])==d['sha256'],'old kernel direct producer binding')
    _COUNTS['kernel_tensor_reads']+=1
    pool=torch.load(c.checked(c.ROOT/d['path'],d['sha256'],'old full-C residual kernel'),map_location='cuda:0',weights_only=True)
    c.require(pool['kind']==kind and pool['input_sha256']==d['input_sha256'],'same fixed original full-C kernel')
    audit=legacy_math.audit_pool_scope(pool,d['train_tokens'])
    return pool,dict(d,audit=audit)


def calibration(role,kind,contents):
    return target_atomic(role,kind,contents,side='both',purpose='kernel-train')


def get_pool(role,kind,contents):
    """Exact old full-C pool or same-algorithm newly registered C9 pool."""
    _authorized(role);definition=scopes.kernel_scope(_CFG,role,contents)
    a,b=calibration(role,kind,contents);math=legacy_math.modules()
    expected=math['residual_pool'].fingerprint(a,b,kind)
    if set(contents)==set(role['C_contents']):
        pool,record=old_kernel(role,kind)
        c.require(pool['input_sha256']==expected,'old full-C pool exact pre/post input fingerprint')
        return pool,dict(record,passed=True,reused_historical=True,new_center_fits=0,
                         role_id=role['id'],train_contents=sorted(contents))
    rolekey=hashlib.sha256(role['id'].encode()).hexdigest()[:16]
    directory=c.OUT/'kernels'/rolekey/kind/scopes.scope_key(contents)[:16]
    marker=directory/'complete.json'
    inherited=_CFG.get('inherited_C9_caches',{}).get(role['id'],{}).get(kind,{}).get(scopes.scope_key(contents))
    if inherited is not None:
        try:from . import cache_import
        except ImportError:import cache_import
        cache_import.import_cache(directory,inherited['complete'],dict(role_id=role['id'],kind=kind,
            train_contents=sorted(contents),input_sha256=expected))
    elif c.fs(directory/'pool.pt').exists():
        c.require(c.fs(marker).exists(),'existing pool.pt needs a certified producer or own complete seal')
    if c.fs(marker).exists():
        record=c.verify_receipt(marker)
        c.require(record['role_id']==role['id'] and record['kind']==kind
            and record['input_sha256']==expected and record['train_contents']==sorted(contents),'own kernel cache exact scope/input')
    was_ready=c.fs(directory/'pool.pt').exists()
    pool=math['residual_pool'].build_kernel(a,b,kind,directory)
    audit=legacy_math.audit_pool_scope(pool,definition['train_tokens'],
        [scopes.token(v) for v in set(role['C_contents'])-set(contents)])
    c.require(pool['input_sha256']==expected,'rebuilt kernel agrees with pre-registered numerical input')
    if not c.fs(marker).exists():
        files=list(c.fs(directory).glob('*.pt'))+list(c.fs(directory).glob('*.json'))
        c.seal(marker,files,role_id=role['id'],kind=kind,input_sha256=expected,train_contents=sorted(contents),
            train_tokens=definition['train_tokens'],audit=audit,logical_ridge=len(contents)+1,H_reads=0)
    return pool,dict(path=c.rel(directory/'pool.pt'),sha256=c.sha(directory/'pool.pt'),
        complete_path=c.rel(marker),complete_sha256=c.sha(marker),passed=True,reused_historical=False,
        reused_current=was_ready,new_center_fits=0 if was_ready else len(contents)+1,
        role_id=role['id'],train_contents=sorted(contents),audit=audit)


def clear_cache():
    if _READER is not None:_READER._cache.clear()
