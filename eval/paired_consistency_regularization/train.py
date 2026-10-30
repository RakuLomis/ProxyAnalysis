"""All selected endpoints before any actual H numeric producer."""
from common import *
import materials
import geometry
from reuse import seal_endpoint

def run():
    marker=OUT/'selection/complete.json'; require(marker.exists(),'All choices must be sealed')
    for p,h in read(marker)['files'].items(): checked(ROOT/p,h,'complete selection')
    endpoint_rows=[]; files={}
    for i,r in enumerate(contract()['roles']):
        guard(); s=materials.load(r); gs=geometry.build(r,'outer',s)
        choices=read(OUT/'selection'/r['id']/'choices.json')['choices']
        for arm in ARMS:
            lam=0. if arm=='S' else float(choices[arm]['lambda2'])
            info=seal_endpoint(r,arm,lam,s,None if arm=='S' else gs[arm])
            p=OUT/'models/endpoints'/r['id']/(arm+'.json')
            files[rel(p)]=sha(p)
            source=ROOT/info['source_model_path']; files[rel(source)]=info['source_model_sha256']
            files[rel(source.with_suffix('.json'))]=sha(source.with_suffix('.json'))
            endpoint_rows.append(info)
        materials.clear()
        progress('P3_final_role_complete',done=i+1,total=60,activity_seconds=activity())
    require(len(endpoint_rows)==420,'420 logical model endpoints')
    save(pd.DataFrame(endpoint_rows),OUT/'models/endpoints.parquet')
    files[rel(OUT/'models/endpoints.parquet')]=sha(OUT/'models/endpoints.parquet')
    write(OUT/'models/complete.json',dict(passed=True,endpoints=420,task_ids=[r['id'] for r in contract()['roles']],
          files=files,H_reads=0,target_U_reads=0,
          positive_endpoints=sum(x['kind']=='positive-fit' for x in endpoint_rows),
          historical_aliases=sum(x['kind']=='historical-S-alias' for x in endpoint_rows)))
    return endpoint_rows
