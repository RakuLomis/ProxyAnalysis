"""Raw, unshifted M8 visit outputs and optional connection-level ledgers."""
from common import *
from kernel_adapter import adapter, get_pool

M = 8
VERSION = 'CMB1-raw-CC1-M8-v1'
IDENTITY = ['visit_token', 'protocol', 'content_id', 'label_id']
_SOURCE_CONTEXT = {}


def _metadata(r, query):
    mapping = {token('pq-content:', c): c for c in r['train_contents']}
    rows = []
    for visit, frame in query.groupby('local_visit', sort=True):
        require(frame.content_token.nunique() == 1, 'One pre parent spans contents')
        row = dict(local_visit=str(visit), content_token=str(frame.content_token.iloc[0]))
        row['content_id'] = mapping[row['content_token']]
        for name in ['visit_token', 'protocol', 'label_id']:
            if name in frame:
                require(frame[name].nunique() == 1, 'Parent metadata conflict: '+name)
                row[name] = str(frame[name].iloc[0])
        row.setdefault('protocol', r['target'])
        labels = contract().get('content_labels', {})
        if 'label_id' not in row and row['content_id'] in labels:
            label = labels[row['content_id']]
            row['label_id'] = LABELS[int(label)] if isinstance(label, (int, np.integer)) else str(label)
        rows.append(row)
    return pd.DataFrame(rows)


def contexts(r, query):
    meta = _metadata(r, query)
    values = adapter().context.visit_context(query)
    return meta, torch.stack([values[v] for v in meta.local_visit])


def _load_pack(directory):
    info = sealed(directory/'complete.json')
    payload = artifact(directory/'views.pt')
    payload['meta'] = pd.DataFrame(payload.pop('metadata'))
    payload['marker'] = directory/'complete.json'
    payload['receipt'] = info
    return payload


def full_views(r, kind):
    """Read original CC1 source M8, never the already-PTP-shifted material."""
    from capabilities import source_atomic
    guard()
    entry = contract()['full_views'][r['id']][kind]
    path = old_file(ROOT/entry['path'], 'CMB1-original-unshifted-source-M8')
    side_path = ROOT/entry.get('metadata_path', str(Path(entry['path']).with_suffix('.json')))
    meta = read(old_file(side_path, 'CMB1-source-M8-sidecar'))
    require(meta['task_id'] == r['id'] and meta['kind'] == kind and meta['M'] == M and
            meta['seed'] == 20261019 and meta['input_sha256'] ==
            contract()['kernel_assets'][r['id']][kind]['full']['input_sha256'],
            'Source full M8 provenance mismatch')
    native = ['Z167-POS_'+c for c in REPCOLS]
    table = pd.read_parquet(path, columns=[*IDENTITY, 'view', *native])
    table = table.rename(columns=dict(zip(native, REPCOLS)))
    require(len(table) == 2304 and table.visit_token.nunique() == 288 and
            set(table.protocol) == set(r['sources']) and
            set(table.content_id) == set(r['train_contents']), 'Full source M8 coverage')
    require(not table.duplicated(['visit_token', 'view']).any() and
            table.groupby('visit_token').size().eq(M).all() and
            sorted(table.view.unique()) == list(range(M)), 'Full M8 view identity')
    cache = _SOURCE_CONTEXT.get(r['id'])
    if cache is None:
        frame = source_atomic(r, r['train_contents'], purpose='raw-source-context')
        cache = contexts(r, frame)
        _SOURCE_CONTEXT.clear()
        _SOURCE_CONTEXT[r['id']] = cache
    parent, q = cache
    table = table.set_index(['visit_token', 'view'])
    features = torch.stack([tensor(table.loc[v].sort_index()[REPCOLS].to_numpy(dtype=np.float64))
                            for v in parent.visit_token])
    require(features.shape == (288, M, 167) and torch.isfinite(features).all(), 'Full source feature shape')
    audit_read(path, 'CMB1-unshifted-source-M8', role_id=r['id'], kind=kind,
               rows=2304, input_shift_applied=False, columns=[*IDENTITY, 'view', *native])
    return dict(meta=parent.copy(), features=features, q=q, visits=parent.local_visit.tolist(),
                receipt=dict(passed=True, raw_unshifted=True, M=M, path=rel(path)), marker=None)


def _cloud(pool, frame, purpose, key):
    """Expose the exact original sampler draws; independently replay atom/features."""
    a = adapter()
    frame = frame.reset_index(drop=True)
    n = len(frame)
    visit = str(frame.local_visit.iloc[0])
    require(frame.local_visit.nunique() == frame.content_token.nunique() == 1,
            'Cloud must be a whole pre visit')
    predicted = a.center.predict_latent(pool['full_model'], frame)
    numeric = frame[ATOMIC].to_numpy(dtype=np.float64)
    order = np.lexsort(tuple(numeric[:, j] for j in range(11, -1, -1)))
    canonical_frame = frame.iloc[order]
    selected, mean, local = a.sampler.local_parameters(pool, canonical_frame)
    residuals, indices = [], []
    method = pool['kind']+'-V'
    for m in range(M):
        guard()
        generator = a.sampler._generator(key, method, purpose, visit, 'view', m)
        value, index = a.sampler._draw(pool, selected, n, True, generator)
        residuals.append(value-mean)
        indices.append(index)
    residual = torch.stack(residuals)
    donor = torch.stack(indices)
    canonical_latent = predicted[order][None] + residual
    latent = torch.empty_like(canonical_latent)
    latent[:, order] = canonical_latent
    atomic, decoder = a.decode(canonical_latent.reshape(M*n, 12))
    original_atom = torch.empty_like(latent)
    original_atom[:, order] = atomic.reshape(M, n, 12)
    features, aggregate = a.summarize_views(original_atom)
    reference, reference_audit = a.generate(pool, frame, method, M, purpose, key)
    reference_features, _ = a.summarize_views(reference)
    require(torch.equal(reference, original_atom) and torch.equal(reference_features, features),
            'CMB1 exposed cloud changed frozen CC1 atoms or raw POS167')
    donor_sha = hashlib.sha256(donor.detach().cpu().numpy().tobytes()).hexdigest()
    require(reference_audit['visits'][0]['donor_index_sha256'] == donor_sha and
            reference_audit['pool_sha256'] == pool['input_sha256'] and
            reference_audit['posthoc_clipping'] is False and reference_audit['retry_count'] == 0,
            'CMB1 exposed donor indices or sampler policy changed')
    # U0 and U2 use the frozen physical decoder and aggregate.
    center_atomic, center_audit = a.decode(predicted)
    u0, _ = a.summarize_views(center_atomic[None])
    connection_mean = original_atom.mean(0)
    u1, u1_reason = None, None
    if bool((connection_mean == connection_mean.round()).all()):
        try:
            a.validate(connection_mean)
            u1, _ = a.summarize_views(connection_mean[None])
            u1 = u1[0]
        except RuntimeError as exc:
            u1_reason = 'original_validator_rejected_mean: '+str(exc)
    else:
        u1_reason = 'connection_average_is_noninteger; original_aggregate_requires_integer_atomic'
    return dict(latent=latent.detach(), atomic=original_atom.detach(), predicted=predicted.detach(),
                features=features.detach(), U0=u0[0].detach(), U1=None if u1 is None else u1.detach(),
                U1_reason=u1_reason, U2=features.mean(0).detach(), connections=n,
                context=next(iter(a.context.visit_context(frame).values())).detach(),
                audit=dict(passed=True, zero_replay_atomic_exact=True, zero_replay_features_exact=True,
                    method=method, M=M, purpose=purpose, key=key,
                    pool_input_sha256=pool['input_sha256'],
                    donor_index_sha256=donor_sha,
                    sampler=reference_audit, decoder=decoder, center_decoder=center_audit,
                    U1_available=u1 is not None, U1_reason=u1_reason,
                    posthoc_clipping=False, new_delta_applied=False))


def generate(r, kind, train_contents, query, *, purpose, key, namespace, ledger=True):
    """Generate raw views for an already-authorized, explicitly supplied pre query."""
    guard()
    require(kind in {'P', 'G'} and isinstance(query, pd.DataFrame), 'CMB1 raw query relation/schema')
    train = sorted(set(map(str, train_contents)))
    qtokens = set(query.content_token.astype(str))
    require(qtokens <= set(token('pq-content:', c) for c in r['train_contents']) and
            not qtokens & set(token('pq-content:', c) for c in train),
            'OOF query outside legal train/held C or overlaps kernel scope')
    digest = hashlib.sha256((str(namespace)+'|'+kind+'|'+purpose+'|'+key).encode()).hexdigest()
    directory = OUT/'raw-views'/r['id']/kind/digest[:24]
    if (directory/'complete.json').exists():
        pack = _load_pack(directory)
        require(pack['receipt']['train_contents'] == train and pack['receipt']['purpose'] == purpose and
                pack['receipt']['cache_key_sha256']==digest and
                pack['receipt']['key'] == key and pack['receipt']['ledger'] == bool(ledger),
                'CMB1 raw cache provenance changed')
        return pack
    started = time.perf_counter()
    pool, pool_receipt = get_pool(r, kind, train, purpose='raw-view-kernel')
    meta, q = contexts(r, query)
    views, u0s, u1s, u1_available, u1_reasons, audits, ledger_files = [], [], [], [], [], [], []
    for i, visit in enumerate(meta.local_visit):
        guard()
        frame = query[query.local_visit.astype(str).eq(visit)].reset_index(drop=True)
        cloud = _cloud(pool, frame, purpose, key)
        views.append(cloud['features']); u0s.append(cloud['U0'])
        u1_available.append(cloud['U1'] is not None); u1_reasons.append(cloud['U1_reason'])
        u1s.append(cloud['U1'] if cloud['U1'] is not None else torch.zeros_like(cloud['U0']))
        audits.append(dict(local_visit=visit, content_token=str(meta.iloc[i].content_token), **cloud['audit']))
        if ledger:
            lp = directory/'connections'/(hashlib.sha256(visit.encode()).hexdigest()+'.pt')
            put(lp, {k: cloud[k] for k in ['latent','atomic','predicted','features','U0','U1','U2','context']},
                local_visit=visit, content_token=str(meta.iloc[i].content_token), connections=cloud['connections'],
                U1_reason=cloud['U1_reason'], kind=kind, no_real_post_consumed=True)
            ledger_files.extend([lp,lp.with_suffix('.json')])
    features = torch.stack(views)
    require(features.shape == (len(meta), M, 167) and torch.isfinite(features).all(), 'CMB1 raw M8 shape')
    payload = dict(metadata=meta.to_dict('list'), features=features, q=q, visits=meta.local_visit.tolist(),
                   U0=torch.stack(u0s), U1=torch.stack(u1s), U1_available=u1_available,
                   U1_reasons=u1_reasons, U2=features.mean(1))
    vp, ap = directory/'views.pt', directory/'generation-audit.json'
    put(vp,payload,version=VERSION,role_id=r['id'],kind=kind)
    write(ap,dict(passed=True,version=VERSION,role_id=r['id'],kind=kind,pool=pool_receipt,
                 visits=audits,seconds=time.perf_counter()-started,
                 held_real_post_consumed=False,new_generation_visits=len(meta),new_generation_views=M*len(meta)))
    files=[vp,vp.with_suffix('.json'),ap,*ledger_files]
    seal(directory/'complete.json',files,version=VERSION,role_id=r['id'],kind=kind,
         cache_key_sha256=digest,
         train_contents=train,query_tokens=sorted(qtokens),purpose=purpose,key=key,ledger=bool(ledger),
         M=M,parents=len(meta),rows=M*len(meta),pool_input_sha256=pool['input_sha256'],
         seconds=time.perf_counter()-started,held_real_post_consumed=False,
         H_pre_reads=0,target_U_training_numeric_reads=0)
    del pool
    return _load_pack(directory)
