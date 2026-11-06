"""PTV1 source-only pseudo-target rotation. Metadata only; no data readers."""
from copy import deepcopy
import common as c

PROTOCOLS=('shadowsocks','vless','trojan','vmess')
ARMS=('S','K00P','K11P','K11Pperm')

def expand_roles(old_roles):
    c.require(len(old_roles)==120 and len({r['id'] for r in old_roles})==120,'original120 source scope registry')
    result=[]
    for old in old_roles:
        excluded=old['excluded_deployment']
        c.require(excluded==old['role_target'] and old['kind']==old['level']=='source','excluded actual target metadata')
        for pseudo in PROTOCOLS:
            if pseudo==excluded:continue
            role=deepcopy(old)
            sid=f"source/f{old['outer']}/{excluded}/{old['group']}/i{old['inner_index']}/{pseudo}"
            historical=pseudo==old['query_deployment']
            c.require(not historical or sid==old['id'],'historical direction preserves exact original scope ID')
            role.update(id=sid,target=pseudo,query_deployment=pseudo,
                sources=[p for p in PROTOCOLS if p not in (excluded,pseudo)],
                is_historical_direction=historical,rotation_template_id=old['id'])
            result.append(role)
    audit_roles(result,old_roles)
    return result

def audit_roles(roles,old_roles):
    old={r['id']:r for r in old_roles};seen=set();cells={};groups={}
    for role in roles:
        sid=role['id'];c.require(sid not in seen,'unique rotated source scope');seen.add(sid)
        template=old[role['rotation_template_id']]
        q=role['query_deployment'];excluded=role['excluded_deployment']
        c.require(q==role['target'] and excluded==role['role_target'] and q!=excluded
            and len(role['sources'])==2 and set(role['sources'])==set(PROTOCOLS)-{q,excluded},
            'two source deployments, pseudo-target and actual exclusion separate')
        for key in ('outer','inner_index','group','missing','C_contents','U_contents','train_contents','validation_contents','parent_role_id','t_effective'):
            c.require(role[key]==template[key],'content/label/regularization policy unchanged '+key)
        c.require(len(role['train_contents'])==18 and len(role['C_contents'])==12 and len(role['U_contents'])==6
            and len(role['validation_contents'])==6 and not set(role['train_contents'])&set(role['validation_contents'])
            and set(role['C_contents'])|set(role['U_contents'])==set(role['train_contents'])
            and not set(role['C_contents'])&set(role['U_contents']),'whole content isolation and C/U membership')
        c.require(role['is_historical_direction']==(sid in old),'exact original direction membership')
        key=(excluded,q,role['group']);cells.setdefault(key,[]).append(role)
        groups.setdefault((role['outer'],excluded,role['group'],role['inner_index']),[]).append(q)
    c.require(len(roles)==360 and len(cells)==36 and all(len(v)==10 for v in cells.values()),'360 roles/36 complete cells')
    c.require(len(groups)==120 and all(len(v)==len(set(v))==3 for v in groups.values()),'three lawful pseudo-targets for every old situation')
    c.require(sum(r['is_historical_direction'] for r in roles)==120,'120 historical and240 new directions')
    pilot=[r for r in roles if r['outer']==0 and r['inner_index']==1]
    c.require(len(pilot)==36 and sum(r['is_historical_direction'] for r in pilot)==12,'fixed36 pilot;12 old24 new')
    return dict(passed=True,roles=360,historical=120,new=240,cells=36,pilot_roles=36,pilot_historical=12,
        pilot_new=24,expected_query_contents=len({x for r in roles for x in r['validation_contents']}),
        expected_query_distinct_visits=288,exact_query_visit_identity_count_pending=True,
        actual_H_allowed=False,new_synthetic_or_real_numeric_reads=0)

def pilot_roles(roles):return [r for r in roles if r['outer']==0 and r['inner_index']==1]

def engineering():
    # Structural fixture uses the real scope shape without real content IDs.
    old=[]
    for outer in range(5):
        for i,excluded in enumerate(PROTOCOLS):
            for group in range(3):
                for inner in range(2):
                    q=PROTOCOLS[(i+1)%4];train=[f'train-{j}' for j in range(18)]
                    old.append(dict(id=f'source/f{outer}/{excluded}/G{group}/i{inner}/{q}',
                        kind='source',level='source',outer=outer,inner_index=inner,excluded_deployment=excluded,
                        role_target=excluded,query_deployment=q,target=q,group='G'+str(group),missing=[2*group,2*group+1],
                        sources=[p for p in PROTOCOLS if p not in (excluded,q)],C_contents=train[:12],U_contents=train[12:],
                        train_contents=train,validation_contents=[f'held-{j}' for j in range(6)],
                        parent_role_id=f'outer/{outer}/{excluded}/{group}',t_effective=4.))
    roles=expand_roles(old);audit=audit_roles(roles,old)
    damaged=deepcopy(roles);damaged[0]['sources']=[damaged[0]['query_deployment'],'vmess']
    try:audit_roles(damaged,old)
    except RuntimeError:pass
    else:raise AssertionError('pseudo-target in source list accepted')
    return dict(passed=True,synthetic_only=True,counts=audit,excluded_and_pseudo_leak_rejected=True,real_data_reads=0)
