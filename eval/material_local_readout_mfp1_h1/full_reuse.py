"""H1 pilot reuse certification: closed JSON only, no tensor/H decoding."""
from __future__ import annotations
from copy import deepcopy
from pathlib import PurePosixPath

import common as c

ARMS=('S','P0','PW','GW')
SEEDS=(2026110101,2026110102,2026110103)


def _name(value):
    c.require(isinstance(value,str) and value and '\\' not in value and ':' not in value,
        'canonical prior-pilot evidence path')
    p=PurePosixPath(value)
    c.require(not p.is_absolute() and str(p)==value and not any(k in ('','.','..') for k in p.parts),
        'prior-pilot path traversal or alias')
    c.require(not any(k in value.lower() for k in ('/h-post','/h-label','/h-pre','/target-u','/source-query')),
        'reuse evidence excludes held data and actual target-U')
    return value


def certify(base,pilotclosed):
    """Return proof and tuple-keyed accepted LOCAL/OFF/basis maps.

    ``pilotclosed`` is an explicit {path,sha256} verified-complete descriptor.
    Parameters are only named by inherited digests here; original-coordinate
    loaded-tensor replay remains mandatory in the current full training scope.
    """
    cache={};records=[]
    def obtain(name,digest,purpose):
        _name(name);c.require(name.endswith('.json'),'reuse only decodesJSON')
        key=(name,digest)
        if key not in cache:cache[key]=c.auth_json(c.ROOT/name,digest,purpose)
        records.append(dict(path=name,sha256=digest,purpose=purpose,numerical=False))
        return cache[key]
    def child(parent_name,parent,name,purpose):
        c.require(name in parent['files'],'prior direct sealed JSON member '+name)
        return obtain(name,parent['files'][name],purpose)
    rootname=_name(pilotclosed['path'])
    root=obtain(rootname,pilotclosed['sha256'],'explicit accepted H1 pilot verified root')
    c.require(root.get('passed') is True and root.get('actual_H_allowed') is False
        and root.get('full_round_authorized') is False,'prior pilot is complete and held-disabled')
    prefix=str(PurePosixPath(rootname).parent)+'/'
    pilotname=prefix+'P0-P2-complete.json';pilot=child(rootname,root,pilotname,'closed H1 engineering scientific pilot')
    cfgname=prefix+'inventory.json';oldcfg=child(pilotname,pilot,cfgname,'same old pilot outer registry')
    c.require(oldcfg==base,'full starts from exact independently sealed H1 inventory')
    verified=child(rootname,root,prefix+'independent-closeout.json','stdlib independent prior pilot qualification')
    c.require(verified.get('passed') is True and verified['parent']==pilotname
        and verified['LOCAL_scientific_definitions']==39 and verified['OFF_scientific_definitions']==16
        and verified['GW_LR_new_fits']==3 and verified['OFF_exact_reuses']==13
        and verified['basis_count']==12 and verified['extra_serial_replays']==4
        and verified['actual_H_payload_reads']==0,'exact accepted pilot39/16/12/four-replay coverage')
    localname=prefix+'pilot/local-registry.json';offname=prefix+'pilot/off-registry.json'
    local=child(pilotname,pilot,localname,'accepted39 pilot local endpoint metadata')['endpoints']
    off=child(pilotname,pilot,offname,'accepted16 pilot OFF endpoint metadata')['endpoints']
    c.require(len(local)==39 and len(off)==16,'prior scientific candidate counts')
    candidates={};offs={};bases={};coordinates={}
    for e in local+off:
        sid,arm=e['scope_id'],e['arm'];is_local=e['kappa']!=0
        c.require(sid in base['pilot_ids'] and arm in ARMS and e.get('accepted') is True,
            'fixed old pilot role/risk identity')
        c.require(pilot['files'].get(e['metadata_path'])==e['metadata_sha256']
            and pilot['files'].get(e['path'])==e['sha256'],'old pilot directly seals parameter and sidecar')
        md=obtain(e['metadata_path'],e['metadata_sha256'],'same original accepted pilot sidecar')
        done=child(pilotname,pilot,e['complete_path'],'accepted pilot endpoint direct receipt')
        c.require(done.get('passed') is True and md.get('accepted') is True
            and md['sha256']==e['sha256'] and md['risk_fingerprint']==e['risk_fingerprint']
            and md['material_risk_fingerprint']==e['material_risk_fingerprint']
            and md['risk_audit']==e['risk_audit'] and md['tau']==0 and md['lambda_x']==.0025
            and md['bias_regularized'] is False and done['files'].get(e['path'])==e['sha256']
            and done['files'].get(e['metadata_path'])==e['metadata_sha256'],
            'unchanged accepted pilot mathematical endpoint identity')
        audit=e['risk_audit']
        c.require(audit['accepted'] and audit['max_gradient']<=1e-5
            and audit['objective_replay_error']<1e-10 and audit['gradient_replay_error']<1e-10,
            'original pilot numerical gates remain unmodified')
        value=deepcopy(e);value.update(prior_metadata_qualified=True,numerical_replay_required=True,
            prior_pilot_root=deepcopy(pilotclosed),prior_complete_sha256=pilot['files'][e['complete_path']])
        coordinate=deepcopy(e['coordinate_descriptor'])
        cm=obtain(coordinate['metadata_path'],coordinate['metadata_sha256'],'original pilot coordinate metadata')
        c.require(cm['sha256']==coordinate['sha256'] and cm['scope_id']==sid,'same old coordinate bytes/source role')
        c.require(sid not in coordinates or coordinates[sid]==coordinate,'one coordinate per pilot role')
        coordinates[sid]=coordinate
        if is_local:
            s=base['scope_registry'][sid];g=str(s['outer'])+'/'+s['target']
            c.require(e['seed'] in SEEDS and e['kappa']==base['local_choices'][g][arm],
                'old fitted candidate is still the frozen selected local endpoint')
            b=deepcopy(e['basis_descriptor']);bm=obtain(b['metadata_path'],b['metadata_sha256'],'old pilot352-reference basis metadata')
            c.require(bm['passed'] and bm['scope_id']==sid and bm['seed']==e['seed']
                and bm['reference_rows']==352 and bm['sha256']==b['sha256']
                and done['files'].get(b['path'])==b['sha256']
                and done['files'].get(b['metadata_path'])==b['metadata_sha256'],'closed accepted pilot basis identity')
            bk=(sid,int(e['seed']))
            c.require(bk not in bases or bases[bk]==b,'same basis across all risks of one role/seed')
            bases[bk]=b
            key=(sid,arm,int(e['seed']),int(e['kappa']))
            c.require(key not in candidates,'unique prior selected local key');candidates[key]=value
        else:
            c.require(e['seed']==0 and e['kappa']==0,'prior OFF seed0/kappa0')
            key=(sid,arm);c.require(key not in offs,'unique prior OFF key');offs[key]=value
    c.require(len(candidates)==39 and len(offs)==16 and len(bases)==12 and len(coordinates)==4,
        'closed prior maps39LOCAL/16OFF/12basis/fourcoordinates')
    certificate=dict(passed=True,pilot_verified=deepcopy(pilotclosed),pilot_complete=dict(path=pilotname,sha256=root['files'][pilotname]),
        inventory=dict(path=cfgname,sha256=pilot['files'][cfgname]),LOCAL_candidates=39,OFF_candidates=16,
        existing_OFF_reused=13,prior_new_GW_OFF=3,basis_count=12,coordinate_count=4,
        records=records,model_or_tensor_decodes=0,H_reads=0,new_training=0,
        metadata_only=True,loaded_original_coordinate_replay_still_required=True,old_receipts_unchanged=True)
    return dict(certificate=certificate,candidates=candidates,off=offs,bases=bases,coordinates=coordinates)
