"""One CUDA worker; durable parent acknowledgements occur outside timing."""
import sys
sys.dont_write_bytecode=True
import json
import os
import traceback
import contextlib
CHANNEL = sys.stdout

def exchange(event_type, **payload):
    CHANNEL.write(json.dumps(dict(type=event_type, **payload), ensure_ascii=False, allow_nan=False)+'\n')
    CHANNEL.flush()
    line=sys.stdin.readline()
    if not line: raise RuntimeError('Supervisor IPC closed; no further numerical work')
    answer=json.loads(line)
    if answer.get('error'): raise RuntimeError(answer['error'])
    return answer

def run():
    import common as c
    import core
    import gc
    c.guard()
    core.engineering()
    exchange('engineering_complete', observed=snapshot_delta(c, ({},{},set())),
             interface=c.read(c.OUT/'engineering/interface-tests.json'))
    _,_,provider,cloud_module=core.modules()
    pending=c.read(c.OUT/'manifests/pending.json')['scope_ids']
    by_id={r['id']:r for r in core.tasks()}
    for role_id in pending:
        r=by_id[role_id]
        if not exchange('admit_scope',role_id=role_id,kind=r['kind']).get('continue'):
            return exchange('worker_stopped',reason='scope_not_admitted')
        before=snapshot(c)
        setup_intent=make_intent(c,provider,r,'setup',role_id+'|setup')
        clouds,cache,setup=core._prepare(r,cloud_module)
        exchange('setup_complete', role_id=role_id,setup=setup,intent=setup_intent,
                 observed=snapshot_delta(c,before))
        sequences=[];arms=[];pairs=[];receipts=[]
        for round_name,order,versions in [('AB','old-new',['old','new']),('BA','new-old',['new','old'])]:
            times={}
            for version in versions:
                seq_id='|'.join([role_id,round_name,version])
                intent=make_intent(c,provider,r,version,seq_id)
                if not exchange('read_intent',role_id=role_id,sequence_id=seq_id,intent=intent).get('continue'):
                    return exchange('worker_stopped',reason='sequence_not_admitted',partial_sequences=len(sequences))
                before=snapshot(c)
                seq,rows=core._sequence(r,clouds,cache,version,round_name,order)
                observed=snapshot_delta(c,before)
                reply=exchange('sequence_complete',role_id=role_id,sequence_id=seq_id,
                    sequence=seq,arms=rows,observed=observed)
                receipt=reply['receipt']
                from audit import validate_receipt
                c.require(validate_receipt(receipt),'Durable sequence receipt not verified')
                receipts.append(receipt);sequences.append(seq);arms.extend(rows);times[version]=seq['seconds']
            pairs.append(dict(role_id=role_id,kind=r['kind'],round=round_name,order=order,
                old_seconds=times['old'],new_seconds=times['new'],signed_delta=times['new']-times['old']))
        ab,ba=pairs
        summary=dict(role_id=role_id,kind=r['kind'],role_target=r.get('role_target',r['target']),
            query_deployment=r['target'],old_AB=ab['old_seconds'],new_AB=ab['new_seconds'],delta_AB=ab['signed_delta'],
            old_BA=ba['old_seconds'],new_BA=ba['new_seconds'],delta_BA=ba['signed_delta'],
            h_seconds=max(0.,ab['signed_delta'],ba['signed_delta']),fingerprints_verified=True,
            scope_complete=True,access_audit_complete=True)
        exchange('scope_complete',role_id=role_id,summary=summary,pairs=pairs,sequences=sequences,
                 arms=arms,setup=setup,receipts=receipts)
        del clouds,cache;provider.clear_cache();gc.collect()
    exchange('worker_done',new_scopes=8,new_model_fits=0,query_reads=0,H_reads=0)

def snapshot(c):
    return ({k:int(v['count']) for k,v in c._EVENTS.items()},dict(c._READS),set(c._FILES))

def snapshot_delta(c,before):
    events=[]
    for key,event in c._EVENTS.items():
        count=int(event['count'])-before[0].get(key,0)
        if count: events.append(dict(event,count=count))
    reads={k:int(v)-before[1].get(k,0) for k,v in c._READS.items() if int(v)-before[1].get(k,0)}
    return dict(events=events,read_counts=reads,
        authorized_files={k:v for k,v in c._FILES.items() if k not in before[2]},
        provenance='Observed API frame reads and authorization/hash-check counts; not OS-level proof',
        authorized_files_newly_seen_only=True,
        authorization_checks_are_not_payload_read_counts=True)

def make_intent(c,provider,r,version,seq_id):
    requests=[]
    for mode in ['paired','anonymous']:
        consumer='legacy-comparison' if version=='old' and mode=='paired' else 'alignment'
        req=provider.target_request(r,target_mode=mode,consumer=consumer)
        p=c.OLD/'packages'/r['id']/(req['name']+'.parquet')
        req.update(path=c.rel(p),sha256=c.assets()[c.rel(p)])
        requests.append(req)
    teacher=(c.PQ2/'models/outer'/r['id']/'Z167-POS-S.pt' if r['kind']=='outer'
             else c.OLD/'models/probe'/r['id']/'S.pt')
    cloud_root=c.LEGACY/'C-oof'/r['id']
    # Windows resolve() performs filesystem work. These exact strings are fixed
    # per role, so compute once, not 10,800 times in the inherited-index loop.
    cloud_prefix=c.rel(cloud_root)+'/'
    teacher_path=c.rel(teacher)
    teacher_sidecar=c.rel(teacher.with_suffix('.json'))
    target_paths={p for q in requests for p in
        [q['path'],str(c.Path(q['path']).with_suffix('.package.json')).replace('\\','/')]}
    allowed={k:v for k,v in c._FILES.items() if not any(mark in k for mark in
        ['/packages/','/C-oof/','/models/probe/','/models/outer/'])}
    for k,v in c.assets().items():
        if k.startswith(cloud_prefix) or k in {teacher_path,teacher_sidecar} or k in target_paths:
            allowed[k]=v
    return dict(sequence_id=seq_id,role_id=r['id'],version=version,targets=requests,
        teacher=dict(path=teacher_path,sha256=c.assets()[teacher_path]),
        sealed_cloud_files={k:v for k,v in c.assets().items() if k.startswith(cloud_prefix)},
        authorized_dependencies=allowed,
        intent_only_not_observed=True,allowed_C_contents=r['C_contents'],
        H_query_and_target_U_forbidden=True)

if __name__=='__main__':
    try:
        with contextlib.redirect_stdout(sys.stderr): run()
    except BaseException as exc:
        traceback.print_exc(file=sys.stderr)
        try: exchange('worker_error',error_type=type(exc).__name__,reason=str(exc))
        except BaseException: pass
        sys.exit(1)
