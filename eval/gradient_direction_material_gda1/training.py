"""GDA1 closed P-only training assets and unchanged original-risk NR2 LR.

No evaluation readers or historical controllers are imported.  All decoded
training files and reference parameters must have an inherited exact SHA.
"""
from __future__ import annotations
from collections import OrderedDict
from copy import deepcopy
from io import BytesIO
import hashlib
import os
from pathlib import Path
import time
import torch
import common as c

POLICY=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,
            newton_max_updates=32,original_gradient_max=1e-5,
            objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10)
_ASSETS=None
_NUMERIC=None
_READER=None
_CONFIG_SHA=None
_REFERENCE_KEYS={}


def fingerprint(data):
    """Exactly the MUR1 tau=0 hard-risk fingerprint, not its data-only FP."""
    h=hashlib.sha256()
    for key in ('x','y','mass'):
        a=data[key].detach().cpu().contiguous().numpy()
        h.update(key.encode());h.update(str((a.shape,str(a.dtype))).encode());h.update(a.tobytes())
    h.update(c.data_bytes(dict(tau=0.,lambda_x=.0025,bias_regularized=False)))
    return h.hexdigest()


def _save_tensor(path,value):
    stream=BytesIO();torch.save(value,stream);c.atomic(path,stream.getvalue())


def configure(cfg):
    global _ASSETS,_NUMERIC,_READER,_CONFIG_SHA,_REFERENCE_KEYS
    c.require(all(s['level']=='source' for s in cfg['scopes']) and len(cfg['scopes'])==120,
              '120 source-only training capabilities')
    ident=hashlib.sha256(c.data_bytes(dict(scopes=cfg['scopes'],entries=cfg['entries'],
                assets=cfg['historical_assets_code'],numeric=cfg['numeric_readout'],
                sources=cfg['numerical_source_sha256'],fixed=cfg['fixed'],
                references=cfg['model_refs'],CE_references=cfg.get('ce_model_refs',{}),
                bridges=cfg['bridge_descriptors']))).hexdigest()
    if _CONFIG_SHA is not None:
        c.require(_CONFIG_SHA==ident,'immutable configured training capability')
        return dict(passed=True,reconfigured=False,policy=POLICY,source_scopes=120)
    d=cfg['historical_assets_code']
    _ASSETS=c.load_module('_gda1_certified_pure_rfd_assets',c.ROOT/d['path'],d['sha256'])
    d=cfg['numeric_readout']
    _NUMERIC=c.load_module('_gda1_certified_pure_rfd_readouts',c.ROOT/d['path'],d['sha256'])
    c.require(_NUMERIC.POLICY==POLICY,'unchanged inherited NR2 numerical policy')
    accepted=_NUMERIC.configure(c.ROOT,cfg['numerical_source_sha256'],c.guard,c.progress)
    _REFERENCE_KEYS={}
    for scope in cfg['scopes']:
        sid=scope['id'];choices=list(cfg['model_refs'][sid].values())+list(cfg.get('ce_model_refs',{}).get(sid,{}).values())
        _REFERENCE_KEYS[sid]={(d['path'],d['sha256'],d['metadata_path'],d['metadata_sha256']) for d in choices}
    _READER=_make_reader(cfg);_CONFIG_SHA=ident
    return dict(passed=True,source_scopes=120,policy=dict(POLICY),numeric=accepted,
        historical_controllers_imported=False,historical_common_imported=False,
        native_G_loaded=False,canonical_container_loaded=False,
        raw_query_read_capability=False,training_reader='P-only authenticated legacy pure method wrapper')


def _make_reader(cfg):
    base=_ASSETS.TrainingReader
    class SourcePReader(base):
        """Own source-only constructor; no fake outer registration or old init."""
        def __init__(self):
            self._root=c.ROOT;self._guard=c.guard;self._log=c.event
            self._scopes={s['id']:deepcopy(s) for s in cfg['scopes']}
            self._entries=deepcopy(cfg['entries']);self._cache=OrderedDict();self._hashes={}
            self._fixed=deepcopy(cfg['fixed'])
            c.require(len(self._scopes)==len(self._entries)==120 and set(self._scopes)==set(self._entries),
                'closed source120 training entries')
        def _check(self,key,expected):
            # Authorization happens before stat/hash/open in common.checked.
            c.require(isinstance(key,str) and not Path(key).is_absolute() and '..' not in Path(key).parts
                and '\\' not in key and ':' not in key,'canonical registered training spelling')
            c.require(key in self._fixed and self._fixed[key]==expected,'exact inherited training capability')
            return c.checked(c.ROOT/key,expected,'P-only legal source training member')
        def load_scope(self,scope):
            c.guard();sid=scope['id']
            c.require(sid in self._scopes and scope==self._scopes[sid] and scope['level']=='source',
                'unaltered registered source scope before any payload access')
            if sid in self._cache:return self._cache[sid]
            entry=self._entries[sid];core=self._tensor(entry['core'],scope)
            c.require(isinstance(core,dict) and isinstance(core.get('datasets'),dict) and 'S' in core['datasets'],
                'certified source core container S')
            # torch.load physically decodes this complete legal training
            # container.  Record all dataset keys rather than claiming S-only
            # deserialization.  No G native or canonical tensor is opened.
            c.event(operation='P_only_core_container_decoded',scope_id=sid,path=entry['core']['path'],
                physical_dataset_keys=sorted(core['datasets']),classification_dataset_keys=['S'],
                numerical=True,data_scope='legal-training',native_G_loaded=False,
                canonical_container_loaded=False,query_reads=0,H_reads=0)
            mu,scale=core['mu'],core['scale']
            c.require(mu.shape==scale.shape==(167,) and mu.dtype==scale.dtype==torch.float64
                and mu.is_cuda and scale.is_cuda and bool(torch.isfinite(mu).all())
                and bool(torch.isfinite(scale).all()) and bool((scale>0).all()),'original CUDA64 training coordinate')
            post=self._frame(entry['source_post_identity'],scope,True)
            cp=self._frame(entry['C_identity'],scope,True)
            pre=self._frame(entry['source_pre_identity'],scope,True)
            c.require(len(post)==len(pre)==144 and len(cp)==48,'full legal source and target-C identities')
            members=[_ASSETS._member(v,i,'source-post') for i,v in enumerate(post.to_dict('records'))]
            members += [_ASSETS._member(v,144+i,'plain-CORAL') for i,v in enumerate(post.to_dict('records'))]
            members += [_ASSETS._member(v,288+i,'target-C') for i,v in enumerate(cp.to_dict('records'))]
            strong=_ASSETS._with_members(core['datasets']['S'],members)
            _ASSETS._quality(strong,336)
            c.require(torch.equal(strong['y'],torch.tensor([m['class_id'] for m in strong['members']],device=mu.device)),
                'original source/CORAL/C ordered labels')
            native=self._native(scope,entry['P_N'],pre,mu,scale)
            lp=_ASSETS._lp(scope,strong,native,mu,scale)
            c.require(lp['x'].shape==(1488,167),'same full-six source L-P-4')
            value=dict(scope_id=sid,level='source',canonical_LP=lp,canonical_S=strong,
                P_N=native,post=strong,mu=mu,scale=scale,
                audit=dict(passed=True,P_only_native=True,core_container_all_dataset_keys=sorted(core['datasets']),
                    native_G_loaded=False,canonical_container_loaded=False,source_parents=144,
                    source_query_reads=0,H_reads=0,target_U_training_numeric_reads=0,new_generation=False))
            self._cache[sid]=value
            while len(self._cache)>1:self._cache.popitem(last=False)
            return value
    return SourcePReader()


def _coordinate(state,atoms):
    for key in ('mu','scale'):
        if key in state:c.require(torch.equal(state[key],atoms[key]),'same original model coordinate '+key)


def audit(state,data):
    c.require(_NUMERIC is not None,'configure numerical backend first')
    result=_NUMERIC.audit(state,data,t=4.)
    c.require(result.get('accepted') is True and result['max_gradient']<=1e-5
        and result['objective_replay_error']<1e-10 and result['gradient_replay_error']<1e-10,
        'unchanged original-coordinate numerical gates')
    return result


def _descriptor(cfg,sid,name):
    c.require(sid in cfg['model_refs'],'registered source reference scope')
    return cfg['model_refs'][sid][name]


def load_reference(scope,arm,descriptor,data,atoms):
    d=descriptor;c.guard()
    c.require(scope['level']=='source' and scope==_READER._scopes.get(scope['id']),'registered source reference only')
    key=(d.get('path'),d.get('sha256'),d.get('metadata_path'),d.get('metadata_sha256'))
    c.require(scope['id'] in _REFERENCE_KEYS and key in _REFERENCE_KEYS[scope['id']],
        'exact registered same-source reference before byte access')
    path=_READER._check(d['path'],d['sha256'])
    metadata=c.read(_READER._check(d['metadata_path'],d['metadata_sha256']))
    c.require(metadata.get('optimizer',{}).get('accepted') is True and metadata.get('sha256')==d['sha256'],
        'accepted inherited parameter identity')
    state=torch.load(path,map_location='cuda',weights_only=True);_coordinate(state,atoms)
    replay=audit(state,data)
    objective=d.get('risk_audit',{}).get('objective',metadata['optimizer']['objective'])
    c.require(abs(replay['objective']-objective)<1e-10,'same inherited original training objective')
    fp=fingerprint(data)
    for v in (d,metadata):
        if 'risk_fingerprint' in v:c.require(v['risk_fingerprint']==fp,'same inherited ordered hard risk')
    c.event(operation='same_source_reference_parameter_read',scope_id=scope['id'],arm=arm,path=d['path'],
        numerical=True,data_scope='model-parameters',training_only=True,query_reads=0,H_reads=0)
    entry=dict(scope_id=scope['id'],level='source',arm=arm,accepted=True,new_fit=False,
        path=d['path'],sha256=d['sha256'],metadata_path=d['metadata_path'],metadata_sha256=d['metadata_sha256'],
        risk_fingerprint=fp,risk_audit=replay,exact_historical_alias=True,optimizer_seconds=0.,
        original_optimizer_seconds=float(metadata['optimizer'].get('seconds',0.)))
    return state,entry


def _bridge(scope,cfg,atoms):
    d=cfg['bridge_descriptors'][scope['id']]
    raw=c.read(_READER._check(d['path'],d['sha256']))
    c.require(raw.get('audit',{}).get('passed') is True,'accepted original source parent bridge')
    rows=deepcopy(raw['rows']);c.require(len(rows)==144,'source144 inherited parent bridge')
    post=atoms['canonical_LP']['members'][:144];native=atoms['P_N']['members']
    mapping={(str(v['parent_token']),int(v['view'])):i for i,v in enumerate(native)}
    c.require(len(mapping)==1152,'complete P-native parent/view dictionary')
    for row in rows:
        c.require(row['scope_id']==scope['id'] and row['source_deployment'] in scope['sources']
            and row['content_id'] in scope['train_contents'],'source bridge legal cohort')
        j=int(row['post_row_index']);c.require(0<=j<144,'source bridge X row')
        m=post[j]
        c.require(str(m['parent_token'])==row['post_visit_token'] and int(m['class_id'])==int(row['class_id'])
            and m['content_id']==row['content_id'] and m['source_deployment']==row['source_deployment'],
            'exact inherited X identity and label')
        indices=[mapping[(row['pre_visit_token'],view)] for view in range(8)]
        c.require(indices==row['p_view_rows'],'exact inherited native P view rows')
        for i in indices:
            m=native[i];c.require(int(m['class_id'])==int(row['class_id']) and m['content_id']==row['content_id']
                and m['source_deployment']==row['source_deployment'],'exact native P source lineage')
        row['native_lp_rows']=[288+i for i in indices]
        row.pop('g_view_rows',None)
    c.require(len({r['pre_visit_token'] for r in rows})==len({r['post_row_index'] for r in rows})==144,
        'source bridge complete bijections')
    c.event(operation='sealed_source_parent_bridge_read',scope_id=scope['id'],path=d['path'],
        rows=144,numerical=False,data_scope='training-identity',G_numeric_reads=0,query_reads=0,H_reads=0)
    return rows


def prepare(scope,cfg):
    c.require(_READER is not None,'configure before training scope');start=time.perf_counter()
    atoms=_READER.load_scope(scope);bridge=_bridge(scope,cfg,atoms)
    teacher,ts=load_reference(scope,'S4',_descriptor(cfg,scope['id'],'S4'),atoms['canonical_S'],atoms)
    _base,bs=load_reference(scope,'P00',_descriptor(cfg,scope['id'],'P00'),atoms['canonical_LP'],atoms)
    directory=c.OUT/'scopes'/scope['id']
    c.immutable(directory/'parent-bridge.json',dict(passed=True,rows=bridge,source='inherited sealed metadata, exact P-only numerical lineage replay'))
    timing=dict(scope_id=scope['id'],level='source',prepare_seconds=time.perf_counter()-start,
        source_parents=144,training_rows=1488,query_reads=0,H_reads=0)
    return atoms,bridge,teacher,{'S4':ts,'P00':bs},timing


def _own_receipt(marker):
    v=c.read(marker);c.require(v.get('passed') is True,'accepted own training endpoint')
    prefix=c.rel(c.OUT/'scopes')+'/'
    registered={p for keys in _REFERENCE_KEYS.values() for item in keys for p in (item[0],item[2])}
    for name,h in v['files'].items():
        c.require(name in registered or name==c.rel(c.OUT/'contract.json')
            or (name.startswith(prefix) and '..' not in Path(name).parts),'own source receipt cannot grant H or unknown member')
        c.checked(c.ROOT/name,h,'own training endpoint member')
    return v


def fit_one(scope,arm,data,detail,atoms,cfg,readonly=False,origin=None):
    c.guard();c.require(scope['level']=='source' and scope==_READER._scopes.get(scope['id']),'registered source-only LR execution')
    directory=c.OUT/'scopes'/scope['id']/'models';side=directory/(arm+'.json');marker=directory/(arm+'.complete.json')
    fp=fingerprint(data);contract_sha=c.sha(c.OUT/'contract.json');start=time.perf_counter()
    if c.fs(marker).exists():
        receipt=_own_receipt(marker)
        c.require(receipt['scope_id']==scope['id'] and receipt['arm']==arm and receipt['risk_fingerprint']==fp
            and receipt['contract_sha256']==contract_sha,'same accepted own source endpoint')
        meta=c.read(side);path=c.ROOT/meta['parameter_path']
        c.checked(path,meta['sha256'],'own fitted or aliased parameter exact readback')
        state=torch.load(c.fs(path),map_location='cuda',weights_only=True);_coordinate(state,atoms)
        replay=audit(state,data)
        c.require(abs(replay['objective']-meta['optimizer']['objective'])<1e-10,'own original objective readback')
        log=meta['optimizer'];new=False;alias=bool(meta.get('exact_historical_alias',False))
    else:
        c.require(not readonly,'readonly source recovery cannot fit a missing endpoint')
        if origin is not None:
            state,ref=load_reference(scope,arm,origin,data,atoms);path=c.ROOT/ref['path'];alias=True;new=False
            original=c.read(c.ROOT/origin['metadata_path']);log=deepcopy(original['optimizer'])
        else:
            state,log=_NUMERIC.fit(data,context=dict(experiment='GDA1',scope_id=scope['id'],arm=arm))
            c.require(log.get('accepted') is True,'accepted original NR2 solver result')
            state=dict(state,mu=atoms['mu'],scale=atoms['scale']);path=directory/(arm+'.pt')
            _save_tensor(path,state);alias=False;new=True
        replay=audit(state,data)
        c.require(abs(replay['objective']-log['objective'])<1e-10,'stored endpoint original objective')
        meta=dict(scope_id=scope['id'],level='source',arm=arm,risk_fingerprint=fp,
            contract_sha256=contract_sha,parameter_path=c.rel(path),sha256=c.sha(path),
            policy=detail,optimizer=log,risk_audit=replay,exact_historical_alias=alias,
            origin=deepcopy(origin),training_rows=1488,tau=0.,lambda_x=.0025,bias_regularized=False,
            executed_training_source=c.rel(Path(__file__)),executed_training_source_sha256=c.sha(Path(__file__)),
            model_query_interface='post167 only',query_reads=0,H_reads=0)
        c.immutable(side,meta)
        files=[path,side,c.OUT/'contract.json']
        if origin is not None:files.append(c.ROOT/origin['metadata_path'])
        c.seal(marker,files,scope_id=scope['id'],arm=arm,risk_fingerprint=fp,contract_sha256=contract_sha)
    return dict(scope_id=scope['id'],level='source',arm=arm,accepted=True,new_fit=new,
        exact_historical_alias=alias,path=c.rel(path),sha256=c.sha(path),
        metadata_path=c.rel(side),metadata_sha256=c.sha(side),complete_path=c.rel(marker),
        risk_fingerprint=fp,risk_audit=replay,optimizer_seconds=float(log.get('seconds',0.)) if new else 0.,
        wall_seconds=time.perf_counter()-start,lbfgs_updates=int(log.get('lbfgs_updates',0)),
        newton_updates=int(log.get('newton_updates',0)),function_evaluations=int(log.get('function_evaluations',0)),
        readonly=bool(readonly),query_reads=0,H_reads=0)


def backend():
    c.require(_NUMERIC is not None,'configured private original numerical backend')
    return _NUMERIC
