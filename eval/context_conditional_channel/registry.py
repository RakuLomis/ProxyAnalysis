"""Fixed 60 outer + 120 pseudo-target tasks, metadata only."""
from common import *

def build(old_roles,meta):
    label=meta.groupby('content_id').label_id.first().to_dict()
    roles=[];source=[]
    for old in old_roles:
        r=dict(old,kind='outer');roles.append(r)
        pseudo=PROTOCOLS[(PROTOCOLS.index(r['target'])+1)%4]
        for inner,val in enumerate(r['inner_validation_contents']):
            train=sorted(set(r['train_contents'])-set(val))
            uc=[c for c in train if LABELS.index(label[c]) in r['missing']]
            cc=sorted(set(train)-set(uc))
            s=dict(id=f"source/f{r['outer']}/{r['target']}/{r['group']}/i{inner}/{pseudo}",kind='source',parent_role_id=r['id'],
                   outer=r['outer'],group=r['group'],inner_index=inner,role_target=r['target'],target=pseudo,
                   query_deployment=pseudo,excluded_deployment=r['target'],sources=[p for p in PROTOCOLS if p not in [pseudo,r['target']]],
                   train_contents=train,C_contents=cc,U_contents=sorted(uc),validation_contents=sorted(val),missing=r['missing'])
            require(len(train)==18 and len(cc)==12 and len(uc)==6 and len(val)==6,'Pseudo task counts')
            require(not set(val)&set(train) and not set(r['validation_contents'])&set(train+val),'Global query content separation')
            source.append(s)
    require(len(roles)==60 and len(source)==120,'Fixed task count')
    pilot=[r['id'] for r in roles if r['outer']==0 and r['group']=='G0']
    spilot=[s['id'] for s in source if s['parent_role_id'] in pilot and s['inner_index']==0]
    require(len(pilot)==len(spilot)==4,'Pilot task count')
    return dict(roles=roles,source_tasks=source,pilot_role_ids=pilot,pilot_source_ids=spilot)
