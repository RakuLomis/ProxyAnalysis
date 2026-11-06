"""DPA1 split certification using only an already authenticated PTV1 registry.

No prediction, model, feature, or query-label reader is available here.
Feedback contents are explicit filtering capabilities, not new labels.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from itertools import product

DEPLOYMENTS=('shadowsocks','vless','trojan','vmess')
HISTORICAL_QUERY=dict(zip(DEPLOYMENTS,DEPLOYMENTS[1:]+DEPLOYMENTS[:1]))
MASKS={'G0':(2,4),'G1':(0,3),'G2':(1,5)}
DEVELOPMENT=((0,0),(1,0),(2,0))
CONFIRMATION=((3,0),(4,0))
PILOT=(0,1)
REPETITIONS=4


def _require(ok,message):
    if not bool(ok):raise RuntimeError('DPA1 split: '+message)


def _membership(role,key,size,labels):
    values=role[key]
    _require(isinstance(values,list) and len(values)==len(set(values))==size
             and set(values)<=labels.keys(),'exact registered '+key)
    return set(values)


def _roles(inventory):
    _require(inventory.get('passed') is True,'authenticated PTV1 metadata supplied by caller')
    roles=inventory['roles'];labels=inventory['inherited_metadata']['cfg']['content_labels']
    _require(len(roles)==360 and len(labels)==30 and Counter(labels.values())=={k:5 for k in range(6)},
             '360 source roles and 30 registered contents, five per business')
    _require(all(type(y) is int for y in labels.values()),'integer canonical business identities')
    by_id={};shapes={};contexts=Counter();seen_cells=Counter()
    for role in roles:
        sid=role['id'];excluded=role['excluded_deployment'];query=role['query_deployment']
        outer=role['outer'];inner=role['inner_index'];mask=role['group'];sources=role['sources']
        _require(role['kind']==role['level']=='source' and excluded in DEPLOYMENTS and query in DEPLOYMENTS
                 and excluded!=query and role['role_target']==excluded and role['target']==query
                 and len(sources)==2 and set(sources)==set(DEPLOYMENTS)-{excluded,query},
                 'source-only role with distinct excluded, pseudo-target and two sources')
        _require(type(outer) is int and outer in range(5) and type(inner) is int and inner in range(2)
                 and mask in MASKS and tuple(role['missing'])==MASKS[mask] and role['t_effective']==4.,
                 'same PTV1 fold, mask, and model policy')
        _require(sid==f'source/f{outer}/{excluded}/{mask}/i{inner}/{query}' and sid not in by_id,
                 'unique canonical source role identity')
        _require(type(role['is_historical_direction']) is bool and
                 role['is_historical_direction']==(HISTORICAL_QUERY[excluded]==query),'same frozen historical ring')
        train=_membership(role,'train_contents',18,labels);feedback=_membership(role,'validation_contents',6,labels)
        calibration=_membership(role,'C_contents',12,labels);missing=_membership(role,'U_contents',6,labels)
        _require(not train&feedback and not calibration&missing and calibration|missing==train
                 and Counter(labels[x] for x in train)=={k:3 for k in range(6)}
                 and Counter(labels[x] for x in feedback)=={k:1 for k in range(6)}
                 and Counter(labels[x] for x in missing)=={k:3 for k in MASKS[mask]}
                 and Counter(labels[x] for x in calibration)=={k:3 for k in range(6) if k not in MASKS[mask]},
                 'same whole-content training/feedback and exact business C/U partition')
        _require(Counter(labels[x] for x in set(labels)-train-feedback)=={k:1 for k in range(6)},
                 'outer withheld contents absent from the base scope')
        split=(outer,inner);shape=(frozenset(train),frozenset(feedback))
        _require(split not in shapes or shapes[split]==shape,'content membership invariant across directions and masks')
        shapes[split]=shape;by_id[sid]=role
        contexts[(outer,inner,excluded,mask)]+=1;seen_cells[(excluded,query,mask)]+=1
    _require(len(shapes)==10 and len(contexts)==120 and set(contexts.values())=={3}
             and len(seen_cells)==36 and set(seen_cells.values())=={10},'complete PTV1 role matrix')
    historical={sid for sid,r in by_id.items() if r['is_historical_direction']};rotated=set(by_id)-historical
    _require(len(historical)==120 and len(rotated)==240,'exact original/new role counts')
    for key,expected in (('old_ids',historical),('new_ids',rotated)):
        if key in inventory:_require(len(inventory[key])==len(expected) and set(inventory[key])==expected,
                                     'same independently declared '+key)
    pilot={sid for sid,r in by_id.items() if (r['outer'],r['inner_index'])==PILOT}
    _require(len(pilot)==36 and len(pilot&historical)==12,'fixed f0/i1 pilot, 12 historical plus 24 rotated')
    if 'pilot_roles' in inventory:
        p=inventory['pilot_roles']
        _require(len(p)==36 and {r['id'] for r in p}==pilot and all(r==by_id[r['id']] for r in p),
                 'same certified fixed pilot role objects')
    return by_id,labels,shapes,pilot


def _support(rows):
    contexts={(r['query_deployment'],content) for r in rows for content in r['feedback_contents']}
    return dict(roles=len(rows),events_per_arm=sum(r['expected_feedback_rows'] for r in rows),
        expected_distinct_contents=len({content for _,content in contexts}),
        expected_distinct_visits=REPETITIONS*len(contexts),physical_identity_count_pending=True)


def _topology(labels,shapes):
    held=shapes[CONFIRMATION[0]][1]
    _require(shapes[CONFIRMATION[1]][1]==held,'f3/i0 and f4/i0 share the exact six confirmation contents')
    query_union=set().union(*(query for _,query in shapes.values()))
    _require(Counter(labels[x] for x in query_union)=={k:3 for k in range(6)},'same 18 PTV1 source-query contents')
    choices=[[x for x in sorted(query_union) if labels[x]==k] for k in range(6)]
    coverable=0;strict=[];complete_edges=0
    for train,query in shapes.values():
        complete_edges+=sum(not train&other and not query&other for _,other in shapes.values())
    for candidate in product(*choices):
        selected=set(candidate);eligible=[query for train,query in shapes.values() if not train&selected]
        confirmation=set().union(*(query&selected for query in eligible))
        development=set().union(*(query-selected for query in eligible))
        if confirmation!=selected:continue
        coverable+=1
        if {labels[x] for x in development}==set(range(6)):strict.append(selected)
    _require(coverable==23 and strict==[set(held)] and complete_edges==0,
             'same exhaustive metadata-only split feasibility audit')
    cuts={f'f{o}/i{i}':len(shapes[o,i][1]-held) for o,i in DEVELOPMENT}
    _require(list(cuts.values())==[3,2,1] and all(not shapes[s][0]&held for s in DEVELOPMENT),
             'three registered development blocks strictly exclude held content at base training')
    return held,dict(passed=True,split_patterns=10,distinct_full_query_sets=len({q for _,q in shapes.values()}),
        balanced_six_content_candidates=3**6,coverable_confirmation_candidates=coverable,
        six_business_development_candidates=len(strict),uncropped_safe_development_edges=complete_edges,
        development_feedback_contents_by_split=cuts,unique_strict_confirmation_contents=sorted(held),
        base_training_content_isolation=True,outcomes_read=0)


def _entry(role,holdout,feedback):
    return dict(scope_id=role['id'],outer=role['outer'],inner_index=role['inner_index'],
        role_target=role['role_target'],excluded_deployment=role['excluded_deployment'],
        query_deployment=role['query_deployment'],sources=list(role['sources']),group=role['group'],
        missing=list(role['missing']),is_historical_direction=role['is_historical_direction'],
        train_contents=list(role['train_contents']),C_contents=list(role['C_contents']),U_contents=list(role['U_contents']),
        feedback_contents=sorted(feedback),expected_feedback_rows=REPETITIONS*len(feedback),
        meta_holdout_deployment=holdout)


def _strict(roles,held,labels,full):
    by_deployment={};all_confirmation=[];all_development=[]
    for d in DEPLOYMENTS:
        dev=[];confirm=[]
        for role in roles:
            split=(role['outer'],role['inner_index']);query=set(role['validation_contents'])
            if role['excluded_deployment']==d and split in DEVELOPMENT:
                remaining=query-held
                _require(bool(remaining) and not set(role['train_contents'])&held
                         and not set(role['C_contents'])&held and not set(role['U_contents'])&held
                         and d not in {*role['sources'],role['query_deployment']},
                         'development base and feedback exclude confirmation content and deployment')
                dev.append(_entry(role,d,remaining))
            if role['query_deployment']==d and split in CONFIRMATION:
                _require(query==held and not set(role['train_contents'])&held and d not in role['sources'],
                         'confirmation base trains with legal target C and never held content')
                confirm.append(_entry(role,d,query))
        grouped=defaultdict(list)
        for row in dev:grouped[(row['query_deployment'],row['group'])].extend(row['feedback_contents'])
        _require(len(grouped)==(9 if full else 6) and
                 all(Counter(labels[x] for x in values)=={k:1 for k in range(6)} for values in grouped.values()),
                 'each cropped development pseudo-target x mask pools all six businesses')
        _require(not {r['scope_id'] for r in dev}&{r['scope_id'] for r in confirm},'disjoint development and confirmation role IDs')
        ds,cs=_support(dev),_support(confirm)
        _require((ds['roles'],ds['events_per_arm'],ds['expected_distinct_visits'])==((27,216,72) if full else (18,144,48))
                 and (cs['roles'],cs['events_per_arm'],cs['expected_distinct_visits'])==((18,432,24) if full else (12,288,24)),
                 'frozen per-deployment development and confirmation support')
        by_deployment[d]=dict(meta_holdout_deployment=d,development=dev,confirmation=confirm,
            development_support=ds,confirmation_support=cs,development_cells=len(grouped),
            target_C_legal_at_confirmation=True,meta_development_excludes_holdout_deployment=True,
            base_local_exclusion_distinct_from_meta_holdout=True)
        all_development.extend(dev);all_confirmation.extend(confirm)
    ds,cs=_support(all_development),_support(all_confirmation)
    _require(cs['roles']==(72 if full else 48) and cs['events_per_arm']==(1728 if full else 1152)
             and cs['expected_distinct_contents']==6 and cs['expected_distinct_visits']==96,
             'all four held deployments use the same six independent confirmation contents')
    return dict(by_deployment=by_deployment,development_support=ds,confirmation_support=cs,
        confirmation_contents=sorted(held),metadata_only=True,interval_policy='descriptive_one_content_per_business')


def build(inventory):
    """Build both predeclared scopes. The caller separately selects availability."""
    role_registry,labels,shapes,pilot=_roles(inventory)
    held,audit=_topology(labels,shapes);result={}
    roles=[role_registry[sid] for sid in sorted(role_registry)]
    for name,full in (('full360',True),('rotated240',False)):
        selected=[r for r in roles if full or not r['is_historical_direction']]
        ids=[r['id'] for r in selected]
        matrix_cells={(r['excluded_deployment'],r['query_deployment'],r['group']) for r in selected}
        matrix_support=_support([_entry(r,None,r['validation_contents']) for r in selected])
        _require(len(matrix_cells)==(36 if full else 24) and matrix_support['expected_distinct_contents']==18
                 and matrix_support['expected_distinct_visits']==288,'predeclared matrix scope and support')
        result[name]=dict(name=name,matrix_ids=ids,matrix_cells=len(matrix_cells),matrix_support=matrix_support,
            strict=_strict(selected,held,labels,full))
    return dict(passed=True,metadata_only=True,pilot_ids=sorted(pilot),confirmation_contents=sorted(held),
        scopes=result,split_audit=audit,counts=dict(roles=360,historical_roles=120,rotated_roles=240,
            pilot_roles=36,pilot_historical_roles=12,pilot_rotated_roles=24),outcomes_read=0)


def audit(registry,inventory):
    """Reject any supplied scope differing from the exact certified construction."""
    expected=build(inventory)
    _require(registry==expected,'supplied registry differs from the frozen role/feedback capabilities')
    return dict(passed=True,metadata_only=True,counts=expected['counts'],split_audit=expected['split_audit'],
        full_confirmation=expected['scopes']['full360']['strict']['confirmation_support'],
        rotated_confirmation=expected['scopes']['rotated240']['strict']['confirmation_support'],outcomes_read=0)


def engineering():
    """Artificial content identities with the registered topology and leak injections."""
    h=((4,0,0,2,0,1),(0,2,2,0,3,3),(1,4,1,3,1,0),(3,1,3,4,2,4),(2,3,4,1,4,2))
    q=(((0,1,1,0,1,0),(1,2,2,1,2,2)),((1,0,0,1,0,0),(2,1,1,2,1,1)),
       ((0,0,0,0,0,1),(2,1,2,1,2,2)),((0,0,0,0,0,0),(1,2,1,1,1,1)),
       ((0,0,0,0,0,0),(1,1,1,2,1,1)))
    labels={f'fixture-{k}-{i}':k for k in range(6) for i in range(5)};roles=[]
    for outer,inner in product(range(5),range(2)):
        val=[f'fixture-{k}-{i}' for k,i in enumerate(q[outer][inner])]
        withheld={f'fixture-{k}-{i}' for k,i in enumerate(h[outer])}
        train=sorted(set(labels)-set(val)-withheld)
        for excluded,target,mask in product(DEPLOYMENTS,DEPLOYMENTS,MASKS):
            if excluded==target:continue
            roles.append(dict(id=f'source/f{outer}/{excluded}/{mask}/i{inner}/{target}',kind='source',level='source',
                outer=outer,inner_index=inner,excluded_deployment=excluded,role_target=excluded,target=target,
                query_deployment=target,sources=[v for v in DEPLOYMENTS if v not in (excluded,target)],
                group=mask,missing=list(MASKS[mask]),t_effective=4.,is_historical_direction=HISTORICAL_QUERY[excluded]==target,
                train_contents=train,validation_contents=val,C_contents=[v for v in train if labels[v] not in MASKS[mask]],
                U_contents=[v for v in train if labels[v] in MASKS[mask]]))
    inventory=dict(passed=True,roles=roles,inherited_metadata=dict(cfg=dict(content_labels=labels)))
    registry=build(inventory);proof=audit(registry,inventory);rejections={}
    for kind in ('feedback_content','base_training_content','deployment','mask'):
        damaged=deepcopy(registry);row=damaged['scopes']['full360']['strict']['by_deployment'][DEPLOYMENTS[0]]['development'][0]
        held=damaged['confirmation_contents'][0]
        if kind=='feedback_content':row['feedback_contents'].append(held)
        if kind=='base_training_content':row['train_contents'][0]=held
        if kind=='deployment':row['sources'][0]=DEPLOYMENTS[0]
        if kind=='mask':row['missing'][0]=row['missing'][1]
        try:audit(damaged,inventory)
        except RuntimeError:rejections[kind]=True
        else:rejections[kind]=False
    damaged=deepcopy(inventory);damaged['roles'][0]['sources'][0]=damaged['roles'][0]['query_deployment']
    try:build(damaged)
    except RuntimeError:rejections['producer_deployment']=True
    else:rejections['producer_deployment']=False
    _require(all(rejections.values()),'all deliberate synthetic leakage and mask changes rejected')
    return dict(passed=True,synthetic_only=True,counts=proof['counts'],split_audit=proof['split_audit'],
        full_confirmation=proof['full_confirmation'],rotated_confirmation=proof['rotated_confirmation'],
        rejected=rejections,outcomes_read=0,new_model_fits=0)
