"""Fixed two-source-content-fold selection; no actual target U or H."""
from common import *
from concurrent.futures import ThreadPoolExecutor
import materials
import geometry
import numeric
from reuse import endpoint_fit,historical,role_t

def run():
    policy_path=OUT/'production-scheduler.json'
    streams=read(policy_path)['streams'] if policy_path.exists() else 1
    require(type(streams) is int and streams in {1,8},'Unregistered production stream count')
    choices=[]; allrows=[]
    for i,r in enumerate(contract()['roles']):
        path=OUT/'selection'/r['id']/'choices.json'
        if path.exists():
            info=read(path); require(info['role_id']==r['id'],'Selection identity')
            checked(path,read(path.with_name('complete.json'))['sha256'],'sealed role selection')
            choices.append(info); allrows.extend(read(path.with_name('candidates.json'))['rows']); continue
        scores={arm:{lam:[] for lam in LAMBDAS} for arm in GEO_ARMS}
        rows=[]
        for inner in range(2):
            scope='i'+str(inner); s=materials.load(r,scope); gs=geometry.build(r,scope,s)
            q=source_package(r,'inner-query-'+str(inner),scope,'select')
            raw=tensor(q[REPCOLS]); y=tensor(truths(q),torch.long)
            # All scope-local arrays and matrices are produced on the default
            # stream before any independent fitting stream consumes them.
            numeric.step_backend()
            torch.cuda.synchronize()
            candidate_rows={}
            def evaluate_candidate(arm,lam):
                guard(); m,log,_=endpoint_fit(r,scope,arm,lam,s,gs[arm])
                with torch.no_grad(): ce=float(F.cross_entropy(materials.predict(m,raw),y))
                require(np.isfinite(ce),'Nonfinite inner-query CE')
                return dict(role_id=r['id'],inner=inner,arm=arm,lambda2=lam,CE=ce,
                            query_rows=72,alias=bool(log.get('alias',False)),t=role_t(r))
            # The historical zero endpoint and any degenerate-geometry aliases
            # are warmed/certified on the main thread, never fitted again.
            for arm in GEO_ARMS:
                candidate_rows[(arm,0.)]=evaluate_candidate(arm,0.)
            torch.cuda.synchronize()
            positive_specs=[(arm,lam) for arm in GEO_ARMS for lam in LAMBDAS[1:]]
            if streams==8:
                def independent_stream_candidate(spec):
                    stream=torch.cuda.Stream(device=device())
                    with torch.cuda.stream(stream):
                        row=evaluate_candidate(*spec)
                        stream.synchronize()
                    return row
                with ThreadPoolExecutor(max_workers=8) as pool:
                    # map yields in the registered (arm, lambda2) order even
                    # when the independent optimizers finish out of order.
                    positive_rows=list(pool.map(independent_stream_candidate,positive_specs))
            else:
                positive_rows=[evaluate_candidate(*spec) for spec in positive_specs]
                torch.cuda.synchronize()
            for spec,row in zip(positive_specs,positive_rows): candidate_rows[spec]=row
            for arm in GEO_ARMS:
                for lam in LAMBDAS:
                    row=candidate_rows[(arm,lam)]
                    ce=row['CE']
                    rows.append(row); scores[arm][lam].append(ce)
            progress('P2_inner_complete',roles_done=i,role_id=r['id'],inner=inner,streams=streams)
        chosen={}
        for arm in GEO_ARMS:
            means={lam:float(np.mean(v)) for lam,v in scores[arm].items()}
            best=min(means.values()); lam=min(l for l in LAMBDAS if means[l]<=best+1e-12)
            chosen[arm]=dict(lambda2=lam,CE=means[lam],candidates={str(l):means[l] for l in LAMBDAS})
        info=dict(role_id=r['id'],choices=chosen,t=role_t(r),query_rows=144,H_reads=0,target_U_reads=0)
        write(path.with_name('candidates.json'),dict(rows=rows))
        write(path,info); write(path.with_name('complete.json'),dict(passed=True,sha256=sha(path),
             candidates_sha256=sha(path.with_name('candidates.json'))))
        choices.append(info); allrows.extend(rows); materials.clear()
        progress('P2_role_selected',done=i+1,total=60,activity_seconds=activity())
    require(len(choices)==60 and len(allrows)==60*2*6*6,'Complete candidate evaluation count')
    save(pd.DataFrame(allrows),OUT/'selection/candidates.parquet')
    files={rel(OUT/'selection'/r['id']/'choices.json'):sha(OUT/'selection'/r['id']/'choices.json') for r in contract()['roles']}
    write(OUT/'selection/choices.json',dict(roles=choices))
    files[rel(OUT/'selection/choices.json')]=sha(OUT/'selection/choices.json')
    write(OUT/'selection/complete.json',dict(passed=True,role_count=60,choices=360,query_rows_per_role=144,files=files))
    return choices
