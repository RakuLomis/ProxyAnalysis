"""Synthetic-only frozen-feature and compressed-lineage regression.

The budgeted parent invokes run(); this module opens no scientific asset.
"""
from common import *
import hashlib
import assets,features


def _basis():
    maps={}
    for seed in SEEDS:
        named=hashlib.sha256((features.NAMESPACE+'|'+str(seed)).encode()).digest()
        stream=int.from_bytes(named[:16],'little')
        raw=np.random.Generator(np.random.PCG64(stream)).standard_normal((32,167))
        z=tensor(raw);omega=z/2.
        maps[str(seed)]=dict(seed=seed,stream_seed=stream,Z=z,omega=omega,Omega=omega,
            Z_sha256=hashlib.sha256(np.ascontiguousarray(raw).tobytes()).hexdigest())
    return dict(version=features.VERSION,namespace=features.NAMESPACE,scope_id='synthetic-assets',
        pairs=32,input_dimensions=167,Fourier_dimensions=64,dimensions=231,h=2.,h2=4.,seedmaps=maps,
        input_centering_or_rescaling=False,generated_reference_rows=0,label_dependent=False,reference_rows=352)


def _lineage():
    r=dict(id='synthetic-assets',sources=['src-a','src-b','src-c'],target='target',missing=[0,1],
        train_contents=[f'content-{c}-{u}' for c in range(6) for u in range(4)],validation_contents=['held'])
    records=[];ys=[];mass=[]
    for c in range(2,6):
        for u in range(4):
            for rep in range(4):
                records.append(dict(parent_token=f'target-{c}-{u}-{rep}',source_deployment='target',
                    content_id=f'content-{c}-{u}',business_label=LABELS[c],class_id=c,view=-1))
                ys.append(c);mass.append(1/96)
    for c in range(2):
        for p in r['sources']:
            for u in range(4):
                for rep in range(4):
                    for view in range(8):
                        records.append(dict(parent_token=f'{p}-{c}-{u}-{rep}',source_deployment=p,
                            content_id=f'content-{c}-{u}',business_label=LABELS[c],class_id=c,view=view))
                        ys.append(c);mass.append(1/2304)
    base=dict(x=tensor(np.zeros((832,167))),y=tensor(ys,torch.long),mass=tensor(mass),members=records,arm='P-NONE')
    meta=pd.DataFrame(records);parents=sorted(meta.loc[meta.class_id.isin([0,1]),'parent_token'].unique())
    first=meta.groupby('parent_token').first();original=[];recipient=[];donor=[];views=[]
    for ri,p in enumerate(parents):
        part=meta[meta.parent_token.eq(p)].sort_values('view');row=first.loc[p]
        donors=[j for j,q in enumerate(parents) if first.loc[q,'class_id']==row.class_id
            and first.loc[q,'source_deployment']==row.source_deployment]
        require(len(donors)==16,'synthetic full sixteen-parent donor block')
        for di in donors:
            original.extend(part.index.tolist());recipient.extend([ri]*8);donor.extend([di]*8);views.extend(range(8))
    cix=list(range(64));ix=tensor(original,torch.long)
    marg=dict(x=torch.cat([base['x'][:64],base['x'][ix]]),y=torch.cat([base['y'][:64],base['y'][ix]]),
        mass=torch.cat([base['mass'][:64],base['mass'][ix]/16]),arm='P-MARG',members=dict(
            format='PSD1-expanded-recipient-donor-view-v1',background='P-NONE',parent_tokens=parents,
            original_row=original,recipient=recipient,donor=donor,view=views,C_original_rows=cix))
    return r,base,marg


def run():
    guard();basis=_basis();features.verify_basis(basis,'synthetic-assets')
    rng=np.random.default_rng(2706);x=tensor(rng.normal(size=(13,167)))
    feature_checks=[features.feature_audit(x,basis,s) for s in SEEDS]
    r,base,marg=_lineage();context={'P-NONE':base,'P-MARG':marg}
    b=assets.members_frame(r,base,context);m=assets.members_frame(r,marg,context)
    require(len(b)==832 and len(m)==12352 and m.is_U.sum()==12288 and m.parent_token.nunique()==160,
        'synthetic compressed MARG exact parent/row support')
    require(m.loc[m.is_U].groupby('parent_token').size().eq(128).all()
        and m.loc[m.is_U].groupby(['parent_token','view']).size().eq(16).all(),
        'synthetic every recipient preserves sixteen donors and eight views')
    require(abs(m.sample_mass.sum()-1)<1e-12
        and np.max(np.abs(m.groupby('class_id').sample_mass.sum().to_numpy()-1/6))<1e-12,
        'synthetic expanded lineage preserves original quality')
    # Generated old metadata has no saved slot_type.  The adapter must expose
    # that the slot description was derived rather than fabricate provenance.
    require(b.slot_type_origin.eq('derived-from-certified-material-and-class-deployment').all(),
        'synthetic derived slot provenance is explicit')
    bad=dict(marg,members=dict(marg['members']));bad['members']['donor']=list(bad['members']['donor'])
    first=0;ri=bad['members']['recipient'][first]
    wrong=next(i for i in range(96) if parents_differ(base,bad['members']['parent_tokens'],ri,i))
    bad['members']['donor'][first]=wrong
    try:assets.members_frame(r,bad,context)
    except RuntimeError:negative=True
    else:raise RuntimeError('synthetic cross-business/deployment MARG donor accepted')
    return dict(passed=True,synthetic_only=True,feature_checks=feature_checks,MARG_rows=12352,
        true_parents=160,cross_group_donor_rejected=negative,new_fits=0,H_reads=0,target_U_training_numeric_reads=0)


def parents_differ(base,parents,left,right):
    frame=pd.DataFrame(base['members']).groupby('parent_token').first()
    a,b=frame.loc[parents[left]],frame.loc[parents[right]]
    return a.class_id!=b.class_id or a.source_deployment!=b.source_deployment
