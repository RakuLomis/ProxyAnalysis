"""GDA1 source-only full authorization and metadata-qualified pilot reuse.

Pilot verification never decodes a model/tensor or reads query/H packages.
Full fitting reuses the unchanged training math through an explicit full
contract and writes a separate endpoint namespace.
"""
from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import time
import common as c

FULL=c.OUT/'full'
PILOT_FINAL_SHA='b51b08ae5b14ad41cf6228c6bf1165829469950a549cea525070b503f8a17db9'
CORE_FILES=('gradient_scores.py','parent_policy.py','training.py','inventory.py')
_FULL=None


def _canonical(name):
    p=Path(name)
    c.require(isinstance(name,str) and not p.is_absolute() and '..' not in p.parts
        and '\\' not in name and ':' not in name,'canonical source receipt member')
    return name


def _own_receipt(path,cfg):
    value=c.read(path);c.require(value.get('passed') is True,'accepted own source receipt')
    for name,h in value['files'].items():
        _canonical(name);p=(c.ROOT/name).absolute()
        own=(p.is_relative_to(c.OUT) or p.is_relative_to(c.DOC)
             or p.is_relative_to(c.ROOT/'eval/gradient_direction_material_gda1'))
        c.require(own or cfg['fixed'].get(name)==h,'receipt cannot grant unknown or H member')
        c.checked(p,h,'accepted GDA1 source receipt member')
    return value


def pilot_registry(cfg):
    """Return 264 accepted old pilot definitions, without parameter decoding."""
    c.require(len(cfg['scopes'])==120 and all(s['level']=='source' for s in cfg['scopes']),
        'registered source-only training inventory')
    final=c.auth_json(c.OUT/'P0-P2-final-verified-complete.json',PILOT_FINAL_SHA,
        'pinned accepted final engineering closeout')
    c.require(final.get('passed') is True and final.get('full_authorized') is False,'accepted pilot not full grant')
    base_name=c.rel(c.OUT/'P0-P2-complete.json')
    base=c.auth_json(c.ROOT/base_name,final['files'][base_name],'final-bound engineering completion')
    c.require(base.get('passed') is True and base['full_authorized'] is False and base['query_reads']==base['H_reads']==0,
        'pilot source engineering gates without query/H')
    _own_receipt(c.OUT/'P0-P2-final-verified-complete.json',cfg)
    _own_receipt(c.OUT/'P0-P2-complete.json',cfg)
    contract_name=c.rel(c.OUT/'contract.json')
    old=c.auth_json(c.ROOT/contract_name,base['files'][contract_name],'original mathematical pilot contract')
    c.require(old['plan_sha256']==c.sha(c.PLAN) and old['manifest_sha256']==c.sha(c.MANIFEST),
        'unchanged scientific plan and manifest')
    original_inventory=c.auth_json(c.OUT/'inventory.json',old['inventory_sha256'],'original pilot source capability')
    for key in ('scopes','entries','model_refs','legacy_CE_refs','bridge_descriptors','numerical_source_sha256'):
        c.require(original_inventory[key]==cfg[key],'unchanged pilot numerical capability '+key)
    snapshots=[name for name in base['files'] if '/source-snapshots/' in name and name.endswith('/execution.json')]
    c.require(len(snapshots)==1,'one accepted pilot execution manifest')
    execution=c.auth_json(c.ROOT/snapshots[0],base['files'][snapshots[0]],'accepted executed pilot source')
    snapshot_dir=(c.ROOT/snapshots[0]).parent
    for name in CORE_FILES:
        h=execution['files'][name];c.checked(snapshot_dir/name,h,'preserved accepted mathematical core')
        c.require(c.sha(c.CODE/name)==h,'full stage cannot silently change pilot mathematical core '+name)
    registry_name=c.rel(c.OUT/'P2-endpoint-registry.json')
    entries=c.auth_json(c.ROOT/registry_name,base['files'][registry_name],'complete accepted pilot endpoint registry')['endpoints']
    allowed=set(cfg['pilot_ids']);expected={'uniform'}|{f+'-psi'+str(p) for f in ('CE','GP','GG','XI','GS') for p in (-1,1)}
    c.require(len(allowed)==24 and len(entries)==264 and len({(e['scope_id'],e['arm']) for e in entries})==264,
        'fixed24 scopes264 candidate definitions')
    contract_sha=c.sha(c.OUT/'contract.json');counts={};verified=set();result=[]
    for entry in entries:
        c.guard();sid=entry['scope_id'];arm=entry['arm']
        c.require(sid in allowed and entry['level']=='source' and entry['accepted'] is True,'source pilot endpoint')
        counts.setdefault(sid,set()).add(arm)
        scope_path=c.OUT/'scopes'/sid/'complete.json';scope_name=c.rel(scope_path)
        if sid not in verified:
            c.require(base['files'].get(scope_name)==c.sha(scope_path),'pilot scope directly bound by engineering completion')
            scope=_own_receipt(scope_path,cfg)
            c.require(scope['scope_id']==sid and scope['source_only'] is True and scope['query_reads']==0,'accepted query-free source scope')
            verified.add(sid)
        receipt=_own_receipt(c.ROOT/entry['complete_path'],cfg)
        c.require(receipt['scope_id']==sid and receipt['arm']==arm and receipt['contract_sha256']==contract_sha
            and receipt['risk_fingerprint']==entry['risk_fingerprint'],'exact pilot risk and contract')
        c.require(receipt['files'].get(entry['path'])==entry['sha256']
            and receipt['files'].get(entry['metadata_path'])==entry['metadata_sha256'],'pilot parameter/metadata direct binding')
        meta=c.auth_json(c.ROOT/entry['metadata_path'],entry['metadata_sha256'],'qualified pilot endpoint metadata')
        audit=meta['risk_audit']
        c.require(meta['scope_id']==sid and meta['arm']==arm and meta['risk_fingerprint']==entry['risk_fingerprint']
            and meta['sha256']==entry['sha256'] and meta['training_rows']==1488 and meta['tau']==0
            and meta['lambda_x']==.0025 and meta['bias_regularized'] is False,'same pilot model and objective')
        c.require(audit['accepted'] and audit['max_gradient']<=1e-5 and audit['objective_replay_error']<1e-10
            and audit['gradient_replay_error']<1e-10 and meta['optimizer']['accepted'], 'accepted original pilot numerical gates')
        result.append(dict(entry,new_fit=False,reused_pilot=True,pilot_original_new_fit=entry['new_fit'],
            pilot_complete_path=entry['complete_path'],pilot_contract_sha256=contract_sha,
            pilot_final_complete_sha256=PILOT_FINAL_SHA,reuse_is_metadata_qualified=True))
    c.require(set(counts)==allowed and all(v==expected for v in counts.values()),'all exact pilot arm memberships')
    c.event(operation='GDA1_pilot_registry_metadata_qualified',scopes=24,endpoints=264,
        old_new_fits_reused=sum(e['pilot_original_new_fit'] for e in result),model_decodes=0,
        query_reads=0,H_reads=0,numerical=False)
    return result


def configure_full(cfg,descriptor):
    """Bind new full authorization, keeping the original pilot contract intact."""
    global _FULL
    _canonical(descriptor['path'])
    c.require((c.ROOT/descriptor['path']).absolute()==FULL/'contract.json','one explicit full-source contract path')
    value=c.auth_json(c.ROOT/descriptor['path'],descriptor['sha256'],'authorized GDA1 full-source contract')
    c.require(value.get('full_authorized') is True and value.get('source_only') is True,'explicit source-only full grant')
    c.require(value.get('scopes')==cfg['scopes'] and len(cfg['scopes'])==120
        and all(s['level']=='source' for s in cfg['scopes']),'full-source exact scope registration')
    c.require(value.get('actual_H_allowed') is False and value.get('source_query_pre_allowed') is False
        and value.get('target_U_training_numeric_allowed') is False,'no actual H/pre/target-U grant')
    c.require(value.get('hard_seconds')==7200 and value.get('gate_seconds')==5760,'approved cumulative budget policy')
    c.require(value['plan_sha256']==c.sha(c.PLAN) and value['manifest_sha256']==c.sha(c.MANIFEST),'same scientific definition')
    inventory_name=value.get('inventory_path',c.rel(FULL/'inventory.json'))
    _canonical(inventory_name);c.require((c.ROOT/inventory_name).absolute().is_relative_to(FULL),'own full source inventory')
    registered=c.auth_json(c.ROOT/inventory_name,value['inventory_sha256'],'full-source capability inventory')
    c.require(c.data_bytes(registered)==c.data_bytes(cfg),'full caller exactly matches canonical authorized inventory')
    import training
    acceptance=training.configure(cfg)
    binding=dict(path=descriptor['path'],sha256=descriptor['sha256'])
    if _FULL is not None:c.require(_FULL['descriptor']==binding,'immutable configured full grant')
    _FULL=dict(descriptor=binding,scopes={s['id']:deepcopy(s) for s in cfg['scopes']},cfg=deepcopy(cfg),
        pilot_contract_sha256=c.sha(c.OUT/'contract.json'))
    return dict(passed=True,full_authorized=True,source_only=True,contract=binding,numerical=acceptance,
        pilot_contract_unchanged=True,changed_model_or_objective=False)


def _scope(scope,cfg):
    c.guard();c.require(_FULL is not None,'configure explicit full authorization before source execution')
    c.require(scope.get('level')=='source' and scope==_FULL['scopes'].get(scope.get('id'))
        and cfg==_FULL['cfg'],'exact registered full-source training capability')
    c.require(c.sha(c.ROOT/_FULL['descriptor']['path'])==_FULL['descriptor']['sha256'],'full contract immutable')


def prepare_full(scope,cfg):
    """Same original preparation in a separately authorized output namespace."""
    _scope(scope,cfg);import training
    start=time.perf_counter();atoms=training._READER.load_scope(scope)
    bridge=training._bridge(scope,cfg,atoms)
    teacher,ts=training.load_reference(scope,'S4',cfg['model_refs'][scope['id']]['S4'],atoms['canonical_S'],atoms)
    _base,bs=training.load_reference(scope,'P00',cfg['model_refs'][scope['id']]['P00'],atoms['canonical_LP'],atoms)
    directory=FULL/'scopes'/scope['id']
    c.immutable(directory/'parent-bridge.json',dict(passed=True,rows=bridge,
        source='inherited sealed metadata, exact unchanged P-only lineage replay',
        full_contract_sha256=_FULL['descriptor']['sha256']))
    timing=dict(scope_id=scope['id'],level='source',prepare_seconds=time.perf_counter()-start,
        source_parents=144,training_rows=1488,query_reads=0,H_reads=0)
    return atoms,bridge,teacher,{'S4':ts,'P00':bs},timing


def _full_receipt(path,cfg,scope):
    value=c.read(path);c.require(value.get('passed') is True,'accepted own full-source endpoint')
    own_prefix=c.rel(FULL/'scopes'/scope['id'])+'/'
    for name,h in value['files'].items():
        _canonical(name)
        c.require(name==_FULL['descriptor']['path'] or name.startswith(own_prefix)
            or cfg['fixed'].get(name)==h,'full endpoint receipt cannot grant unknown/H bytes')
        c.checked(c.ROOT/name,h,'accepted full-source endpoint member')
    return value


def fit_one_full(scope,arm,data,detail,atoms,cfg,readonly=False,origin=None):
    """Same original solve/audit, with full contract and separate endpoints."""
    _scope(scope,cfg);import torch,training
    c.require(arm=='uniform' or arm in {f+'-psi'+str(p) for f in ('CE','GP','GG','XI','GS') for p in (-1,1)},
        'registered full-source candidate arm')
    directory=FULL/'scopes'/scope['id']/'models';side=directory/(arm+'.json');marker=directory/(arm+'.complete.json')
    fp=training.fingerprint(data);contract_sha=_FULL['descriptor']['sha256'];start=time.perf_counter()
    if c.fs(marker).exists():
        receipt=_full_receipt(marker,cfg,scope)
        c.require(receipt['scope_id']==scope['id'] and receipt['arm']==arm and receipt['risk_fingerprint']==fp
            and receipt['contract_sha256']==contract_sha,'same accepted full-source risk and authorization')
        meta=c.read(side);path=c.ROOT/meta['parameter_path']
        c.require(receipt['files'].get(meta['parameter_path'])==meta['sha256'],'parameter direct accepted member')
        c.checked(path,meta['sha256'],'full-source accepted parameter readback')
        state=torch.load(c.fs(path),map_location='cuda',weights_only=True);training._coordinate(state,atoms)
        c.event(operation='GDA1_full_endpoint_parameter_readback',scope_id=scope['id'],arm=arm,
            path=c.rel(path),numerical=True,data_scope='model-parameters',query_reads=0,H_reads=0,readonly=readonly)
        replay=training.audit(state,data)
        c.require(abs(replay['objective']-meta['optimizer']['objective'])<1e-10,'full original objective readback')
        log=meta['optimizer'];new=False;alias=bool(meta['exact_historical_alias'])
    else:
        c.require(not readonly,'readonly full recovery cannot fit missing endpoint')
        if origin is not None:
            state,ref=training.load_reference(scope,arm,origin,data,atoms)
            path=c.ROOT/ref['path'];alias=True;new=False
            original=c.read(c.ROOT/origin['metadata_path']);log=deepcopy(original['optimizer'])
        else:
            state,log=training.backend().fit(data,context=dict(experiment='GDA1-full-source',scope_id=scope['id'],arm=arm))
            c.require(log.get('accepted') is True,'accepted unchanged original NR2 solver')
            state=dict(state,mu=atoms['mu'],scale=atoms['scale']);path=directory/(arm+'.pt')
            training._save_tensor(path,state);alias=False;new=True
        replay=training.audit(state,data)
        c.require(abs(replay['objective']-log['objective'])<1e-10,'full stored original objective')
        meta=dict(scope_id=scope['id'],level='source',arm=arm,risk_fingerprint=fp,
            contract_sha256=contract_sha,pilot_contract_sha256=_FULL['pilot_contract_sha256'],
            parameter_path=c.rel(path),sha256=c.sha(path),policy=detail,optimizer=log,risk_audit=replay,
            exact_historical_alias=alias,origin=deepcopy(origin),training_rows=1488,tau=0.,lambda_x=.0025,
            bias_regularized=False,full_authorized=True,source_only=True,
            executed_full_training_source=c.rel(Path(__file__)),executed_full_training_source_sha256=c.sha(Path(__file__)),
            unchanged_training_core_sha256=c.sha(Path(training.__file__)),
            model_query_interface='post167 only',query_reads=0,H_reads=0)
        c.immutable(side,meta)
        files=[path,side,c.ROOT/_FULL['descriptor']['path']]
        if origin is not None:files.append(c.ROOT/origin['metadata_path'])
        c.seal(marker,files,scope_id=scope['id'],arm=arm,risk_fingerprint=fp,
            contract_sha256=contract_sha,full_authorized=True,source_only=True)
    return dict(scope_id=scope['id'],level='source',arm=arm,accepted=True,new_fit=new,
        exact_historical_alias=alias,path=c.rel(path),sha256=c.sha(path),metadata_path=c.rel(side),
        metadata_sha256=c.sha(side),complete_path=c.rel(marker),risk_fingerprint=fp,risk_audit=replay,
        optimizer_seconds=float(log.get('seconds',0.)) if new else 0.,wall_seconds=time.perf_counter()-start,
        lbfgs_updates=int(log.get('lbfgs_updates',0)),newton_updates=int(log.get('newton_updates',0)),
        function_evaluations=int(log.get('function_evaluations',0)),readonly=bool(readonly),
        full_authorized=True,reused_pilot=False,query_reads=0,H_reads=0)
