"""RR1 exact-risk material replay with batched final aggregation only.

Every invocation constructs fresh latent clouds using the independently checked
original sampler.  Legacy adjusted views are comparison targets, never inputs
to generation.  Immutable *input* tables may be cached under strict role/hash
identities.  No query/H reader or classifier fitting exists in this module.
"""
from common import *
import legacy

legacy.install('materials.py', globals())

import time
from collections import Counter, OrderedDict

VERSION = 'CMA1-RR1-batched-final-materials-v1'
BATCH_VISITS = 32
# Bounds padded decode work, not the number of statistical connections/views.
MAX_PADDED_ROWS = 262144
_BASELINE_ORIGINAL = _baseline
_PRE_ORIGINAL = _pre
_FROZEN_ORIGINAL = _frozen_views
_READONLY = OrderedDict()
_READ_STATS = Counter()
_LAST_TIMING = {}


def _sync():
    guard(); torch.cuda.synchronize(device())
    return time.perf_counter()


def _role_signature(r):
    return hashlib.sha256(json.dumps(r, ensure_ascii=False, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _input_identity(path, purpose):
    """Revalidate immutable bytes before serving a cached numeric projection."""
    path = Path(path)
    sidecar = path.with_suffix('.package.json') if path.parent.parent.name == 'packages' else path.with_suffix('.json')
    # Role IDs contain path components, so package detection uses the filename.
    package_meta = path.with_suffix('.package.json')
    if package_meta.exists(): sidecar = package_meta
    info = old_read(sidecar, purpose+'-metadata')
    require(isinstance(info.get('sha256'), str), 'RR1 immutable input lacks SHA256')
    if 'assets' in globals():
        require(rel(path) in assets() and assets()[rel(path)] == info['sha256'],
                'RR1 cache input not in the current role-authorized asset registry')
    checked(path, info['sha256'], purpose+'-bytes')
    return info['sha256'], info


def _frame_signature(d):
    h = hashlib.sha256()
    h.update(str(tuple(d.columns)).encode()); h.update(str(tuple(map(str, d.dtypes))).encode())
    h.update(str(d.shape).encode())
    h.update(pd.util.hash_pandas_object(d, index=True).to_numpy().tobytes())
    return h.hexdigest()


def _tensor_versions(b):
    return {name:(value.data_ptr(), value._version, tuple(value.shape), str(value.dtype))
            for name,value in b.items() if isinstance(value,torch.Tensor)}


def _cache_get(key, expected, category):
    item = _READONLY.get(key)
    if item is None:
        _READ_STATS[category+'_misses'] += 1; return None
    require(item['identity'] == expected, 'RR1 read-only cache crossed a role/input identity')
    value = item['value']
    if isinstance(value,pd.DataFrame):
        require(_frame_signature(value) == item['frame_signature'], 'RR1 cached input table mutated')
    else:
        require(_tensor_versions(value) == item['tensor_versions'], 'RR1 cached baseline tensor mutated')
        require(all(_frame_signature(value[k]) == signature for k,signature in item['frames'].items()),
                'RR1 cached baseline source/C table mutated')
    _READONLY.move_to_end(key); _READ_STATS[category+'_hits'] += 1
    return value


def _cache_put(key, identity, value):
    entry = dict(identity=identity, value=value)
    if isinstance(value,pd.DataFrame): entry['frame_signature'] = _frame_signature(value)
    else:
        entry.update(tensor_versions=_tensor_versions(value),
                     frames={k:_frame_signature(v) for k,v in value.items() if isinstance(v,pd.DataFrame)})
    _READONLY[key] = entry; _READONLY.move_to_end(key)
    while len(_READONLY) > 12: _READONLY.popitem(last=False)
    return value


def clear_readonly_cache():
    """Cold *input* benchmark option; no derived cloud/view cache exists here."""
    _READONLY.clear(); _CACHE.clear(); _READ_STATS.clear()


def _baseline(r):
    identities = []
    for name in ['source-post','C-post']:
        digest,_ = _input_identity(OLD/'packages'/r['id']/(name+'.parquet'), 'RR1-baseline-cache')
        identities.append(digest)
    if r['kind'] == 'source':
        digest,_ = _input_identity(OLD/'models/probe'/r['id']/'S.pt','RR1-baseline-teacher-cache')
        identities.append(digest)
    else:
        p=PQ2/'selection'/r['id']/'choices.json'
        choices=old_read(p,'RR1-baseline-t-cache');identities.append(sha(p))
        require(float(choices['choices']['Z167-POS']['t']) == float(r['t_effective']),
                'RR1 baseline frozen t changed')
    identity=(_role_signature(r),tuple(identities))
    key=('baseline',r['kind'],r['id'])
    found=_cache_get(key,identity,'baseline')
    if found is not None:return found
    # The inherited convenience cache is not itself an identity certificate.
    _CACHE.pop((r['kind'],r['id']),None)
    return _cache_put(key,identity,_BASELINE_ORIGINAL(r))


def _pre(r,b):
    digest,_=_input_identity(OLD/'packages'/r['id']/'source-pre.parquet','RR1-pre-cache')
    identity=(_role_signature(r),digest,_frame_signature(b['source']))
    key=('pre',r['kind'],r['id']);found=_cache_get(key,identity,'pre')
    if found is not None:return found
    return _cache_put(key,identity,_PRE_ORIGINAL(r,b))


def _frozen_views(r,kind,pre):
    require(kind in ['P','G'],'RR1 original view relation')
    method='CC-'+kind+'-V'
    p=((TD1/'B/training-views') if r['kind']=='source' else OLD/'views')/r['id']/(method+'.parquet')
    digest,_=_input_identity(p,'RR1-frozen-view-cache')
    identity=(_role_signature(r),kind,digest,_frame_signature(pre))
    key=('frozen',r['kind'],r['id'],kind);found=_cache_get(key,identity,'frozen')
    if found is not None:return found
    return _cache_put(key,identity,_FROZEN_ORIGINAL(r,kind,pre))


def _blocks(clouds,candidates):
    require(candidates in (1,2),'RR1 fixed one-G/two-P final corrections')
    mapping={}
    for index,cloud in enumerate(clouds):
        shape=tuple(cloud['latent'].shape)
        require(len(shape)==3 and shape[0]==M_TRAIN and shape[1]>0 and shape[2]==12,
                'RR1 final cloud shape')
        width=1<<(shape[1]-1).bit_length()
        mapping.setdefault(width,[]).append(index)
    chunks=[]
    for width,indices in sorted(mapping.items()):
        block=max(1,min(BATCH_VISITS,MAX_PADDED_ROWS//(candidates*M_TRAIN*width)))
        for start in range(0,len(indices),block):chunks.append(indices[start:start+block])
    require(sorted(i for block in chunks for i in block)==list(range(len(clouds))),
            'RR1 bucket order lost or duplicated a parent visit')
    return chunks


def _summaries(clouds,deltas):
    """Yield GPU blocks in deterministic bucket order; caller transfers once."""
    from latent_cloud import summarize_clouds
    for indices in _blocks(clouds,len(deltas)):
        guard();started=_sync()
        value,audits=summarize_clouds([clouds[i] for i in indices],deltas)
        elapsed=_sync()-started
        require(value.shape==(len(deltas),len(indices),M_TRAIN,167) and
                value.is_cuda and value.dtype==torch.float64 and torch.isfinite(value).all() and
                len(audits)==len(deltas) and all(a.get('feasible') is True for a in audits),
                'RR1 batched final aggregate is not fully feasible CUDA FP64')
        yield indices,value,audits,elapsed


def _block_frames(cpu,indices,descriptors,arms):
    """Restore parent/view labels without joining the independently ordered post."""
    require(cpu.shape==(len(arms),len(indices),M_TRAIN,167),'RR1 copied batch shape')
    visits=[descriptors[i] for i in indices];result={}
    for k,arm in enumerate(arms):
        d=pd.DataFrame(cpu[k].reshape(-1,167),columns=POS)
        d['visit_token']=np.repeat([v['visit_token'] for v in visits],M_TRAIN)
        d['view']=np.tile(np.arange(M_TRAIN),len(visits))
        for name in META[1:]:d[name]=np.repeat([v[name] for v in visits],M_TRAIN)
        result[arm]=d
    return result


def build(r,deltas):
    """Cold derived replay: fresh checked clouds, batched nonzero aggregation."""
    from kernel_adapter import load_full_pool
    from latent_cloud import make_visit
    started=_sync();stats0=dict(_READ_STATS)
    require(set(deltas)==set(NEW),'RR1 requires all three correction vectors')
    delta={k:tensor(v['delta'] if isinstance(v,dict) else v) for k,v in deltas.items()}
    require(all(v.shape==(12,) and torch.isfinite(v).all() and (v.abs()<=.25).all()
                for v in delta.values()),'RR1 fixed final correction range')
    timing=dict(version=VERSION,role_id=r['id'],kind=r['kind'],derived_cache_used=False,
        old_adjusted_views_used_to_generate=False,batch_visits=BATCH_VISITS,max_padded_rows=MAX_PADDED_ROWS)
    t=_sync();b=_baseline(r);pre=_pre(r,b);timing['baseline_pre_seconds']=_sync()-t
    t=time.perf_counter();q=package(r,'source-pre-flow','train')
    require(set(META+ATOMIC)<=set(q) and q.visit_token.nunique()==len(pre)
            and set(q.visit_token)==set(pre.visit_token),'RR1 complete permitted source-pre flows')
    require(len(pre)==(144 if r['kind']=='source' else 288),'RR1 source/outer parent count')
    q=q.copy();q['local_visit']=q.visit_token
    q['content_token']=q.content_id.map(lambda v:token('pq-content:',v))
    timing['flow_read_metadata_seconds']=time.perf_counter()-t
    generated={arm:[] for arm in NEW};cloud_audits=[];decoder={arm:Counter() for arm in NEW}
    pool_seconds=cloud_seconds=zero_seconds=aggregate_seconds=copy_seconds=frame_seconds=0.
    for kind,arms in [('P',NEW[:2]),('G',NEW[2:])]:
        t=_sync();pool=load_full_pool(r,kind);frozen=_frozen_views(r,kind,pre)
        pool_seconds+=_sync()-t
        clouds=[];descriptors=[];t=_sync()
        for visit,g in q.groupby('local_visit',sort=True):
            guard();g=g.reset_index(drop=True)
            # make_visit performs original sampler atomic/feature/audit replay
            # for *every* fresh visit, not a sample or an aggregate-only proof.
            cloud=make_visit(pool,g,M_TRAIN,'classification-train',r['id'])
            require(cloud['zero_replay'].get('passed') is True and
                    cloud['zero_replay'].get('atomic_exact') is True and
                    cloud['zero_replay'].get('features_exact') is True and
                    cloud['zero_replay'].get('sampler_audit_exact') is True,
                    'RR1 fresh cloud lacks complete independent zero replay')
            clouds.append(cloud);descriptors.append({name:g[name].iloc[0] for name in META})
            require(descriptors[-1]['visit_token']==visit,'RR1 local parent identity')
            cloud_audits.append(dict(kind=kind,visit_token=visit,connections=len(g),
                purpose='classification-train',key=r['id'],M=M_TRAIN,
                metadata=cloud['audit'],zero_replay=cloud['zero_replay']))
        cloud_seconds+=_sync()-t
        t=_sync();visits=[v['visit_token'] for v in descriptors]
        keys=pd.MultiIndex.from_product([visits,np.arange(M_TRAIN)],names=['visit_token','view'])
        old=frozen.set_index(['visit_token','view']).loc[keys,POS]
        reference=tensor(old).reshape(len(visits),M_TRAIN,167)
        require(torch.equal(torch.stack([c['features0'] for c in clouds]),reference),
                'RR1 every fresh zero cloud must exactly match sealed original M8 views')
        zero_seconds+=_sync()-t
        vector=torch.stack([delta[arm] for arm in arms])
        for indices,value,audits,seconds in _summaries(clouds,vector):
            aggregate_seconds+=seconds;t=time.perf_counter()
            cpu=value.detach().cpu().numpy();copy_seconds+=time.perf_counter()-t
            t=time.perf_counter();frames=_block_frames(cpu,indices,descriptors,arms)
            for arm,d in frames.items():generated[arm].append(d)
            frame_seconds+=time.perf_counter()-t
            for arm,audit in zip(arms,audits):
                for name,count in audit.items():
                    if isinstance(count,(int,np.integer)) and not isinstance(count,bool):decoder[arm][name]+=int(count)
        del clouds,pool,reference
    t=_sync();result={};records=[]
    for arm in NEW:
        d=_ordered_views(pd.concat(generated[arm],ignore_index=True),pre)
        p=OUT/'training-views'/r['kind']/r['id']/(arm+'.parquet')
        expected=dict(role_id=r['id'],kind=r['kind'],arm=arm,M=M_TRAIN,seed=SEED,
            purpose='classification-train',key=r['id'],delta=delta[arm].cpu().tolist(),rows=len(d),
            execution_version=VERSION,derived_cache_used=False)
        if p.exists():
            info=read(p.with_suffix('.json'))
            require(all(info.get(k)==v for k,v in expected.items()),'RR1 accepted output identity changed')
            checked(p,info['sha256'],'RR1-output-only-comparison')
            require(pd.read_parquet(p).equals(d),'RR1 repeated cold material result differs')
        else:save(d,p);write(p.with_suffix('.json'),dict(sha256=sha(p),**expected))
        slot=_slot(r,b,pre,d,arm)
        slot['provenance'].update(delta=expected['delta'],training_views=rel(p),rr1_execution_version=VERSION)
        result[arm]=slot
        records.append(dict(rows=len(slot['x']),t=slot['t'],training_fingerprint=slot['training_fingerprint'],
                            **slot['provenance']))
    timing['slot_output_fingerprint_seconds']=_sync()-t
    timing.update(pool_frozen_input_seconds=pool_seconds,fresh_independent_cloud_seconds=cloud_seconds,
        sealed_zero_comparison_seconds=zero_seconds,batched_aggregate_seconds=aggregate_seconds,
        adjusted_D2H_seconds=copy_seconds,DataFrame_assembly_seconds=frame_seconds,
        source_visits=len(pre),C_visits=len(b['cp']),source_clouds=2*len(pre),
        read_cache_counts={k:_READ_STATS[k]-stats0.get(k,0) for k in _READ_STATS})
    _manifest(OUT/'materials'/r['kind']/r['id']/'complete.json',dict(passed=True,version=VERSION,
        role_id=r['id'],kind=r['kind'],materials=records,cloud_audits=cloud_audits,
        decoder_counts={k:dict(v) for k,v in decoder.items()},derived_cache_used=False,
        independent_zero_replay_visits=2*len(pre),H_pre_reads=0,target_U_training_numeric_reads=0))
    timing['total_seconds']=_sync()-started
    _LAST_TIMING[(r['kind'],r['id'])]=timing
    write(OUT/'timings/material-build'/r['kind']/r['id']/(str(time.time_ns())+'.json'),timing)
    return result


def build_timing(r):
    require((r['kind'],r['id']) in _LAST_TIMING,'RR1 no completed build timing for this role')
    return dict(_LAST_TIMING[(r['kind'],r['id'])])


def compare_to_legacy(r,slots):
    """Reconstruct sealed old risks from old views, never regenerate old clouds.

    A numeric mismatch is reported (the caller decides endpoint compatibility).
    A corrupt old source/fingerprint is an integrity error, never ordinary
    non-equivalence. This function cannot supply views to the new generator.
    """
    started=_sync();require(set(slots)==set(NEW),'RR1 three material comparisons required')
    b=_baseline(r);pre=_pre(r,b);records=[]
    for arm in NEW:
        p=LEGACY/'training-views'/r['kind']/r['id']/(arm+'.parquet')
        info=old_read(p.with_suffix('.json'),'RR1-legacy-material-comparison-metadata')
        require(info['role_id']==r['id'] and info['kind']==r['kind'] and info['arm']==arm
                and info['M']==M_TRAIN and info['seed']==SEED and
                info['purpose']=='classification-train' and info['key']==r['id'],
                'RR1 legacy adjusted view provenance')
        d=old_frame(p,'RR1-legacy-material-comparison-only',columns=META+['view']+POS)
        old_slot=_slot(r,b,pre,d,arm)
        model_meta=old_read((LEGACY/'models'/r['kind']/r['id']/(arm+'.pt')).with_suffix('.json'),
                            'RR1-legacy-risk-fingerprint')
        require(model_meta.get('optimizer',{}).get('accepted') is True or model_meta.get('alias') is True,
                'RR1 old material lacks an accepted LR or exact alias')
        require(model_meta['training_fingerprint']==training_fingerprint(old_slot) and
                float(model_meta['t'])==float(old_slot['t']),
                'RR1 old adjusted material does not replay its sealed original risk')
        component={k:bool(torch.equal(slots[arm][k],old_slot[k])) for k in ['x','y','mass','mu','scale']}
        same_t=float(slots[arm]['t'])==float(old_slot['t'])
        same_fp=training_fingerprint(slots[arm])==model_meta['training_fingerprint']
        records.append(dict(arm=arm,components_equal=component,t_equal=same_t,
            fingerprint_equal=same_fp,exact_materials=all(component.values()) and same_t and same_fp,
            new_training_fingerprint=training_fingerprint(slots[arm]),
            legacy_training_fingerprint=model_meta['training_fingerprint'],
            legacy_view=rel(p),legacy_view_sha256=info['sha256'],legacy_model_sha256=model_meta['sha256'],
            legacy_reference_only=True,legacy_adjusted_views_used_to_generate=False))
    audit=dict(passed=all(row['exact_materials'] for row in records),role_id=r['id'],kind=r['kind'],
        version=VERSION,arms=records,legacy_raw_regeneration=False,new_LR_fits=0,
        H_pre_reads=0,query_reads=0,target_U_training_numeric_reads=0)
    _manifest(OUT/'engineering/material-comparison'/r['kind']/r['id']/'complete.json',audit)
    return dict(audit,seconds=_sync()-started)
