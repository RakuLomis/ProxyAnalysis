"""KTA1 finite source-only calibration scopes, constructed from metadata."""
from __future__ import annotations
from copy import deepcopy
import hashlib
import json
try:
    from . import common as c
except ImportError:
    import common as c


def token(content):
    return hashlib.sha256(('pq-content:'+str(content)).encode()).hexdigest()


def scope_key(contents):
    return hashlib.sha256(json.dumps(sorted(map(str,contents)),separators=(',',':')).encode()).hexdigest()[:24]


def _part(role,family,index,train,held,business=None):
    train,held=sorted(map(str,train)),sorted(map(str,held))
    c.require(len(train)==9 and len(held)==3 and not set(train)&set(held)
              and set(train)|set(held)==set(role['C_contents']),'fixed C12 -> train9/held3 calibration split')
    return dict(id=role['id']+'/'+family.lower()+'-'+str(index),role_id=role['id'],
        family=family,kind=family,index=index,train_contents=train,held_contents=held,
        train_tokens=sorted(token(x) for x in train),held_tokens=sorted(token(x) for x in held),
        held_business=business,kernel_id=scope_key(train),target=role['target'],
        donor_loco_train_count=8,nearest_contents=8)


def enumerate_role(role,content_labels):
    c.require(role['level']==role['kind']=='source' and len(role['C_contents'])==12,
              'KTA1 source META C12 role only')
    groups={}
    for content in role['C_contents']:
        groups.setdefault(int(content_labels[content]),[]).append(content)
    c.require(len(groups)==4 and all(len(v)==3 for v in groups.values()),'four C businesses x three contents')
    labels=sorted(groups);heads=[]
    for fold in range(4):
        held=[content for brank,label in enumerate(labels)
              for crank,content in enumerate(sorted(groups[label])) if (brank+crank)%4==fold]
        c.require(len({content_labels[x] for x in held})==3,'MIX three distinct businesses')
        heads.append(_part(role,'MIX',fold,set(role['C_contents'])-set(held),held))
    for fold,label in enumerate(labels):
        held=groups[label]
        heads.append(_part(role,'LOBO',fold,set(role['C_contents'])-set(held),held,label))
    for family in ('MIX','LOBO'):
        values=[v for h in heads if h['family']==family for v in h['held_contents']]
        c.require(len(values)==len(set(values))==12 and set(values)==set(role['C_contents']),
                  'each C content held once in each calibration family')
    # A single strict probe per held content is shared across MIX/LOBO and
    # source/target input paths. Target calibration excludes that business;
    # sources exclude only the held content, retaining its other class items.
    probes={}
    for content in sorted(role['C_contents']):
        label=int(content_labels[content]);target_train=sorted(set(role['C_contents'])-set(groups[label]))
        probes[content]=dict(id=role['id']+'/probe-'+scope_key([content]),role_id=role['id'],
            held_content=content,held_business=label,
            source_train_contents=sorted(set(role['train_contents'])-{content}),
            target_train_contents=target_train,target_excluded_contents=sorted(groups[label]),
            scope_kind='strict-content-out/source-and-business-out/target',t=4.,lambda_x=.0025)
    return dict(heads=heads,probes=probes,
        final_kernel=dict(id=scope_key(role['C_contents']),role_id=role['id'],
            train_contents=sorted(role['C_contents']),train_tokens=sorted(token(x) for x in role['C_contents']),
            held_contents=[],nearest_contents=8,donor_loco_train_count=11))


def build(cfg):
    roles=cfg['source_tasks'];c.require(len(roles)==120,'all120 source roles')
    dag={r['id']:enumerate_role(r,cfg['content_labels']) for r in roles}
    pilot=[r['id'] for r in roles if r['outer']==0 and r['inner_index']==1]
    c.require(len(pilot)==12 and {cfg['scope_registry'][sid]['group'] for sid in pilot}=={'G0','G1','G2'},
              'fixed f0 i1 four actual roles x three masks pilot')
    return dict(source_tasks=deepcopy(roles),pilot_ids=pilot,scope_dag=dag,
        calibration_heads=sum(len(v['heads']) for v in dag.values()),probe_definitions=sum(len(v['probes']) for v in dag.values()),
        actual_H_allowed=False,source_query_pre_allowed=False)


def authorize(cfg,role,calibration=None):
    c.require(isinstance(role,dict) and cfg['scope_registry'].get(role.get('id'))==role
              and role.get('level')==role.get('kind')=='source','exact source role identity')
    if calibration is not None:
        heads=cfg['scope_dag'][role['id']]['heads']
        c.require(calibration in heads,'exact frozen calibration member set')
    return role


def kernel_scope(cfg,role,contents):
    authorize(cfg,role);wanted=sorted(map(str,contents));d=cfg['scope_dag'][role['id']]
    values=[d['final_kernel'],*d['heads']]
    match=[v for v in values if v['train_contents']==wanted]
    c.require(match,'unregistered kernel contents')
    return deepcopy(match[0])
