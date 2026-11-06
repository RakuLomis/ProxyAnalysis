"""Complete fixed nine-arm source classification, with exact pilot replay."""
import hashlib,time
import torch
import common as c
import asset_reader as reader
import risk_adapter as risk
import conditional_kernel as kernel
import full_runtime

def normalize_old(reference):
    d=reference['descriptor']
    return dict(state=reference['state'],metadata=dict(path=d['path'],sha256=d['sha256'],
        expected_objective=d['risk_audit']['objective'],historical_optimizer=reference['metadata']['optimizer'],
        original_metadata_path=d['metadata_path'],original_metadata_sha256=d['metadata_sha256'],
        reuse_provenance='certified historical same-risk source parameter'))

def reference_payload(entry):
    c.verify_receipt(c.ROOT/entry['complete_path'])
    md=c.auth_json(c.ROOT/entry['metadata_path'],entry['metadata_sha256'],'accepted prior source endpoint sidecar')
    c.require(md['accepted'] and md['risk_fingerprint']==entry['risk_fingerprint'],'prior source risk identity')
    state=torch.load(c.checked(c.ROOT/entry['path'],entry['sha256'],'accepted compatible prior source parameters'),
        map_location='cuda:0',weights_only=True)
    c.event(operation='KTA1_source_parameter_reuse',scope_id=entry['scope_id'],arm=entry['arm'],
        path=entry['path'],reference_source=entry.get('reference_source','accepted prior source endpoint'),
        numerical=True,H_reads=0,query_pre_reads=0,source_query_reads=0,target_U_training_numeric_reads=0)
    return dict(state=state,metadata=dict(path=entry['path'],sha256=entry['sha256'],
        risk_fingerprint=entry['risk_fingerprint'],expected_objective=md['expected_objective'],
        historical_optimizer=md['optimizer'],original_metadata_path=entry['metadata_path'],
        original_metadata_sha256=entry['metadata_sha256'],reuse_provenance=entry.get('reference_source','accepted prior source exact-risk replay')))

def pilot_risks(role,loaded,reuse):
    descriptor=reuse['material_values'][role['id']]
    values=torch.load(c.checked(c.ROOT/descriptor['path'],descriptor['sha256'],'independently fingerprint-matched pilot risk bytes'),
        map_location='cuda:0',weights_only=True)
    result={a:risk._base(loaded,a) for a in ('S','Raw','K00P','K00G')}
    for arm in risk.NEW_ARMS:
        base=result['K00G' if arm=='K11G' else 'K00P'];old=values[arm]
        c.require(torch.equal(old['y'],base['y']) and torch.equal(old['mass'],base['mass'])
            and torch.equal(old['x'][:288],base['x'][:288]) and torch.equal(old['x'][1440:],base['x'][1440:]),
            'certified pilot values preserve exact base X/A/T, labels and mass')
        result[arm]=dict(base,x=old['x'],y=base['y'],mass=base['mass'])
    c.require(all(torch.equal(result['Raw'][k],values['Raw'][k]) for k in ('x','y','mass')),'same fixed Raw baseline risk')
    risk.audit_risks(role,result)
    return result

def generate(role,loaded,legacy,train):
    sid=role['id'];frame=loaded['source_pre_flow'];prepared={};records=[]
    for kind in ('P','G'):
        pool,receipt=reader.get_pool(role,kind,role['C_contents']);a,_=reader.calibration(role,kind,role['C_contents'])
        prepared[kind]=kernel.prepare(pool,a,legacy,guard=c.guard)
        records.append(dict(kind=kind,pool=receipt,preparation=prepared[kind]['audit']))
    def work(arm):
        if arm=='bundle':return kernel.generate_bundle(prepared['P'],frame,8,'classification-train',sid,guard=c.guard)
        if arm=='perm':return kernel.generate(prepared['P'],frame,'K11Pperm',8,'classification-train',sid,guard=c.guard)
        return kernel.generate(prepared['G'],frame,'K11G',8,'classification-train',sid,guard=c.guard)
    bundle,perm,group=train.POOL.map(work,['bundle','perm','group'])
    outputs={a:v for a,v in bundle.items() if a!='K00P'};outputs.update(K11Pperm=perm,K11G=group)
    raw={a:{} for a in outputs};old={};summarize=legacy['gpu_representation'].summarize_views
    for visit,index in frame.groupby('local_visit',sort=True).indices.items():
        c.guard();ix=torch.as_tensor(index,device='cuda',dtype=torch.long)
        old[str(visit)]=summarize(bundle['K00P'][0][:,ix])[0]
        for arm,(atomic,audit) in outputs.items():raw[arm][str(visit)]=summarize(atomic[:,ix])[0]
    error=float((risk.native_from_parents(loaded,'P',old)-loaded['atoms']['P_N']['x']).abs().max())
    c.require(error<1e-10,'unchanged original K00 view, coordinates and aggregation')
    return risk.build_risks(loaded,raw),dict(passed=True,pool_records=records,
        K00_native_max_abs=error,generation_workers=3,persistent_cuda_streams=4,
        generated_audits={a:v[1] for a,v in outputs.items()})

def engineering(legacy,train):
    """Independent streams must preserve the frozen serial conditional result."""
    import tests_conditional_kernel as tests
    pre,post=tests._frames();q=pre[pre.local_visit.eq('synthetic-c0-v0')].reset_index(drop=True)
    prepared={k:kernel.prepare(tests._pool(pre,post,k,legacy),pre,legacy) for k in ('P','G')}
    def call(a):
        if a=='bundle':return kernel.generate_bundle(prepared['P'],q,8,'synthetic-parallel','frozen')
        if a=='perm':return kernel.generate(prepared['P'],q,'K11Pperm',8,'synthetic-parallel','frozen')
        return kernel.generate(prepared['G'],q,'K11G',8,'synthetic-parallel','frozen')
    keys=['bundle','perm','group'];serial=[call(a) for a in keys];parallel=train.POOL.map(call,keys)
    for k,a,b in zip(keys,serial,parallel):
        if k=='bundle':c.require(all(torch.equal(a[name][0],b[name][0]) for name in a),'parallel four cells exact')
        else:c.require(torch.equal(a[0],b[0]),'parallel independent condition sampling exact')
    return dict(passed=True,synthetic_only=True,serial_parallel_tensor_exact=True,
        real_data_reads=0,new_real_fits=0,parallel_generation_workers=3)

def run(cfg,legacy,train,reuse):
    endpoints=[];timings=[];started=time.perf_counter()
    for role in cfg['source_tasks']:
        c.guard();full_runtime.disk_guard(200*1024**2);t=time.perf_counter();sid=role['id']
        c.ensure_directory(c.OUT/'pilot/scopes'/sid/'models')
        loaded=reader.load_scope(role);coordinates=loaded['atoms']
        if sid in reuse.get('material_values',{}):
            risks=pilot_risks(role,loaded,reuse);audit=dict(passed=True,exact_saved_pilot_risk_replay=True)
        else:risks,audit=generate(role,loaded,legacy,train)
        def fit(arm):
            entry=reuse.get('model_entries',{}).get((sid,arm))
            if entry:ref=reference_payload(entry)
            elif arm in ('S','K00P','K00G'):
                ref=normalize_old(loaded['lr_references'][{'S':'S','K00P':'K00-P','K00G':'K00-G'}[arm]])
            else:ref=None
            return train.fit(role,arm,risks[arm],coordinates,reference=ref)
        accepted=train.POOL.map(fit,list(risk.ARMS));endpoints.extend(accepted)
        material=c.OUT/'classification/materials'/hashlib.sha256(sid.encode()).hexdigest()[:20]
        train.save(material/'new-risk-values.pt',{a:{k:risks[a][k] for k in ('x','y','mass')} for a in ('Raw',*risk.NEW_ARMS)})
        c.immutable(material/'audit.json',dict(passed=True,role_id=sid,audit=audit,
            risk_audit=risk.audit_risks(role,risks),contract_sha256=train.CONTRACT_SHA))
        c.seal(material/'complete.json',[material/'new-risk-values.pt',material/'audit.json'],role_id=sid,
            parent_fingerprints={e['arm']:e['risk_fingerprint'] for e in accepted})
        timings.append(dict(scope_id=sid,seconds=time.perf_counter()-t,new_fits=sum(e['new_fit'] for e in accepted),
            reused=sum(e['reused'] for e in accepted)))
        c.write(c.OUT/'classification/endpoint-registry.json',dict(passed=True,endpoints=endpoints))
        c.write(c.OUT/'classification/timing.json',timings)
        c.progress('full-source-classification-role-complete',scope_id=sid,roles=len(timings),endpoints=len(endpoints),seconds=timings[-1]['seconds'])
        prior=getattr(c._clock,'prior_work',{}).get('classification',{})
        c._clock.update('classification',max(len(timings),int(prior.get('completed',0))),120,
            float(prior.get('seconds',0.))+time.perf_counter()-started)
        del loaded,coordinates,risks;reader.clear_cache();train.POOL.scope_cleanup(sid)
    c.require(len(endpoints)==1080,'all120source tasks x nine arms')
    files=[c.OUT/'classification/endpoint-registry.json',c.OUT/'classification/timing.json',c.OUT/'contract.json']
    for e in endpoints:files.extend([c.ROOT/e['path'],c.ROOT/e['metadata_path'],c.ROOT/e['complete_path']])
    marker=c.OUT/'models-complete.json'
    c.seal(marker,list(dict.fromkeys(files)),source_only=True,total=1080,endpoints=1080,
        contract_sha256=train.CONTRACT_SHA,actual_H_allowed=False,source_query_post_not_yet_read=True)
    return dict(passed=True,endpoints=endpoints,model_barrier=c.descriptor(marker),timings=timings)
