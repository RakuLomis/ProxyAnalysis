"""Strict nested content-OOF targets in one parent scope's output coordinates."""
from common import *
import raw_views

VERSION = 'CMB1-nested-raw-error-pack-v1'


def target_summaries(r, kind, contents, *, barrier, purpose='error-target-score'):
    """Read only side-local C-post atoms after the caller's prediction seal."""
    from capabilities import target_atomic
    from kernel_adapter import adapter
    frame = target_atomic(r,kind,contents,side='post',purpose=purpose,barrier=barrier)
    a=adapter(); rows=[]; values=[]; roundtrip_rows=[]
    contents=sorted(contents)
    raw_ids={token('pq-content:',c):c for c in contents}
    ledger_id=hashlib.sha256((rel(barrier)+'|'+kind+'|'+json.dumps(contents)).encode()).hexdigest()
    ledger_dir=OUT/'diagnostics/real-post-roundtrip'/r['id']/kind/ledger_id[:24]
    ledger_files=[]
    for visit,g in frame.groupby('local_visit',sort=True):
        atomic=tensor(g[ATOMIC].to_numpy(dtype=np.float64))
        features,_=a.summarize_views(atomic[None])
        ctoken=str(g.content_token.iloc[0]); content=raw_ids[ctoken]
        label=contract()['content_labels'][content]
        label=LABELS[int(label)] if isinstance(label,(int,np.integer)) else str(label)
        rows.append(dict(local_visit=str(visit),content_token=ctoken,content_id=content,
                         protocol=r['target'],label_id=label))
        values.append(features[0])
        lp=ledger_dir/(hashlib.sha256(str(visit).encode()).hexdigest()+'.pt')
        if lp.exists():
            info=read(lp.with_suffix('.json'))
            checked(lp,info['sha256'],'CMB1 actual-post roundtrip ledger')
            require(info['local_visit']==str(visit) and info['content_token']==ctoken,
                    'Actual post roundtrip ledger identity mismatch')
            require(info['ledger_key_sha256']==ledger_id,'Roundtrip ledger prefix collision')
            row=info['roundtrip']
        else:
            encoded=a.encode(atomic)
            decoded=None; roundtrip_features=None; error=None; da=None
            try:
                decoded,da=a.decode(encoded)
                roundtrip_features,_=a.summarize_views(decoded[None])
            except RuntimeError as exc:
                if isinstance(exc,torch.cuda.OutOfMemoryError):
                    raise
                error=str(exc)
            row=dict(passed=error is None,decode_error=error,decoder=da,
                     atomic_max_absolute_error=None if decoded is None else float((decoded-atomic).abs().max()),
                     POS167_max_absolute_error=None if roundtrip_features is None else
                        float((roundtrip_features-features).abs().max()),
                     atomic_exact=False if decoded is None else bool(torch.equal(decoded,atomic)),
                     features_exact=False if roundtrip_features is None else bool(torch.equal(roundtrip_features,features)),
                     original_real_post_remains_target=True)
            put(lp,dict(real_atomic=atomic,encoded=encoded,decoded=decoded,
                        real_raw_features=features[0],roundtrip_features=None if roundtrip_features is None
                        else roundtrip_features[0]),
                role_id=r['id'],kind=kind,local_visit=str(visit),content_token=ctoken,
                barrier=rel(barrier),roundtrip=row,no_training_material_replacement=True,
                ledger_key_sha256=ledger_id)
        ledger_files.extend([lp,lp.with_suffix('.json')])
        roundtrip_rows.append(dict(local_visit=str(visit),content_token=ctoken,**row))
    meta=pd.DataFrame(rows)
    require(len(meta)==4*len(contents) and meta.groupby('content_token').size().eq(4).all(),
            'CMB1 target side-local four-repeat coverage')
    marker=ledger_dir/'complete.json'
    if not marker.exists():
        seal(marker,ledger_files,version=VERSION,role_id=r['id'],kind=kind,contents=contents,
             ledger_key_sha256=ledger_id,
             visits=len(meta),diagnostic_only=True,all_roundtrips_succeeded=all(x['passed'] for x in roundtrip_rows),
             roundtrip=roundtrip_rows,original_real_post_remains_target=True,barrier=rel(barrier))
    return dict(meta=meta,raw=torch.stack(values),atomic=frame,
                roundtrip=roundtrip_rows,roundtrip_marker=marker)


def _load(directory):
    receipt=sealed(directory/'complete.json')
    result=artifact(directory/'errors.pt')
    for name in ['metaP','metaG']:
        result[name]=pd.DataFrame(result[name])
    result['marker']=directory/'complete.json';result['receipt']=receipt
    return result


def build(r,scope,coordinate):
    """Each training target uses its own complete S-minus-content residual kernel."""
    from capabilities import target_atomic
    import scopes
    guard()
    require(scope['role_id']==r['id'],'CMB1 error scope belongs to another role')
    contents=sorted(scope['train_contents'])
    require(len(contents) in {12,16} and set(contents)<=set(r['C_contents']),
            'CMB1 bias head scope must be registered legal C12/C16')
    directory=OUT/'error-packs'/r['id']/str(scope['id']).replace('/','_')
    if (directory/'complete.json').exists():
        pack=_load(directory)
        require(pack['receipt']['train_contents']==contents and
                torch.equal(pack['mu'],coordinate['mu']) and torch.equal(pack['scale'],coordinate['scale']),
                'CMB1 error pack parent scope/coordinate mismatch')
        return pack
    started=time.perf_counter();packs={'P':[],'G':[]};pred_files=[]
    for content in contents:
        train=[c for c in contents if c!=content]
        scopes.kernel_scope(r,train)
        for kind in ['P','G']:
            query=target_atomic(r,kind,[content],side='pre',purpose='error-held-pre-query')
            key='CMB1-oof-v1|'+r['id']+'|scope='+str(scope['id'])+'|held='+token('pq-content:',content)
            pack=raw_views.generate(r,kind,train,query,purpose='CMB1-bias-OOF-target',key=key,
                                    namespace=str(scope['id'])+'|'+content,ledger=False)
            require(len(pack['meta'])==4 and set(pack['meta'].content_id)=={content},
                    'OOF held target parent coverage')
            packs[kind].append(pack);pred_files.append(pack['marker'])
    prediction_marker=directory/'predictions-complete.json'
    if not prediction_marker.exists():
        seal(prediction_marker,pred_files,version=VERSION,role_id=r['id'],scope_id=scope['id'],
             P_G_predictions_complete=True,train_contents=contents,held_real_post_consumed=False,
             same_parent_coordinate=True)
    truths={k:target_summaries(r,k,contents,barrier=prediction_marker,
                              purpose='error-pack-OOF-target') for k in ['P','G']}
    target_means={}
    for kind,t in truths.items():
        target_means[kind]={c:t['raw'][np.flatnonzero(t['meta'].content_token.eq(c).to_numpy())].mean(0)
                            for c in t['meta'].content_token.unique()}
    outputs={}; mu,scale=coordinate['mu'],coordinate['scale']
    for kind in ['P','G']:
        meta=pd.concat([p['meta'] for p in packs[kind]],ignore_index=True)
        features=torch.cat([p['features'] for p in packs[kind]])
        q=torch.cat([p['q'] for p in packs[kind]])
        require(meta.local_visit.is_unique and len(meta)==4*len(contents), 'OOF target parent uniqueness')
        means=features.mean(1)
        reference=truths[kind]['meta'].reset_index().set_index('local_visit')['index'].to_dict()
        if kind=='P':
            require(set(meta.local_visit)==set(reference),'P same-visit OOF target mismatch')
            post=torch.stack([truths[kind]['raw'][int(reference[v])] for v in meta.local_visit])
        else:
            post=torch.stack([target_means[kind][str(c)] for c in meta.content_token])
        group_post=torch.stack([target_means[kind][str(c)] for c in meta.content_token])
        outputs[kind]=dict(meta=meta,q=q,raw_mean=means,raw_views=features,
                           post=post,group_post=group_post,error=(post-means)/scale,
                           group_error=(group_post-means)/scale)
    p,g=outputs['P'],outputs['G']
    n=4*len(contents)
    mass=torch.full((n,),1./n,device=device(),dtype=torch.float64)
    require(abs(float(mass.sum())-1)<1e-12,'CMB1 bias error mass')
    identity=float(((p['error']-p['group_error'])-(p['post']-p['group_post'])/scale).abs().max())
    require(identity<=1e-10,'P/PGT error identity')
    centered_mean=float(((mass[:,None]*(p['error']-p['group_error'])).sum(0)).abs().max())
    require(centered_mean<=1e-10,'P and PGT intercept target means differ')
    payload=dict(version=VERSION,mu=mu,scale=scale,mass=mass,
                 errorP=p['error'],errorG=g['error'],errorPGT=p['group_error'],
                 qP=p['q'],qG=g['q'],metaP=p['meta'].to_dict('list'),metaG=g['meta'].to_dict('list'),
                 postP=p['post'],postG=g['post'],groupPostP=p['group_post'],
                 rawP=p['raw_views'],rawG=g['raw_views'])
    ep=directory/'errors.pt';put(ep,payload,version=VERSION,role_id=r['id'],scope_id=scope['id'])
    ap=directory/'audit.json'
    write(ap,dict(passed=True,version=VERSION,role_id=r['id'],scope_id=scope['id'],
                  train_contents=contents,parents_per_kind=n,OOF_kernel_contents=len(contents)-1,
                  inner_donor_center_contents=len(contents)-2,M=8,
                  P_PGT_error_identity_max=identity,P_PGT_mean_target_error=centered_mean,
                  raw_predictions_then_common_parent_scale=True,
                  full_C_delta_used=False,G_cross_side_correspondence=False,
                  seconds=time.perf_counter()-started))
    seal(directory/'complete.json',[ep,ep.with_suffix('.json'),ap,prediction_marker],
         version=VERSION,role_id=r['id'],scope_id=scope['id'],train_contents=contents,
         rows=n,seconds=time.perf_counter()-started,source_H_reads=0,
         actual_H_pre_reads=0,target_U_training_numeric_reads=0)
    return _load(directory)
