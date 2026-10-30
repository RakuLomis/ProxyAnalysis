"""Four fixed STV1 source risks; only generated U class centers are shifted."""
from common import *
import source_assets
import source_views

MATERIALS=('SRC-RP0','SRC-RG0','RR','S')


def fingerprint(data,mu,scale,t=4.):
    value=hashlib.sha256()
    for key,array in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',mu),('scale',scale)]:
        value.update(key.encode());value.update(array.detach().cpu().contiguous().numpy().tobytes())
    value.update(str(float(t)).encode());return value.hexdigest()


def center_and_pack(task,prepared,views,name):
    require(name in {'SRC-RP0','SRC-RG0'},'STV1 generated material name')
    rr=prepared['datasets']['RR'];source_assets.quality(rr,96)
    require(views['x'].shape==(384,167) and views['y'].shape==(384,), 'STV1 M8 source risk size')
    require(len(views['members'])==384 and views['kind']==('P' if name=='SRC-RP0' else 'G'),
        'STV1 source generation identity')
    c=torch.arange(48,device=device());cy=rr['y'][:48]
    require(not bool(torch.isin(cy,tensor(task['missing'],torch.long)).any())
        and bool(torch.isin(rr['y'][48:],tensor(task['missing'],torch.long)).all()),
        'STV1 original RR is C48 followed by source-U48')
    gen=views['x'].clone();deltas={};max_center=0.;within=0.
    for label in task['missing']:
        take=views['y']==int(label);ref=rr['y']==int(label)
        require(int(take.sum())==192 and int(ref.sum())==24,'STV1 source U class parent/view support')
        weight=rr['mass'][ref];target=weight@rr['x'][ref]/weight.sum()
        delta=target-gen[take].mean(0);deltas[str(label)]=delta.detach().cpu().tolist();gen[take]+=delta
        max_center=max(max_center,float((gen[take].mean(0)-target).abs().max()))
    members=pd.DataFrame(views['members'])
    for parent,g in members.groupby('parent_token',sort=True):
        g=g.sort_values('view');require(g.view.tolist()==list(range(8)) and g.class_id.nunique()==1,
            'STV1 complete same-label parent M8')
        ix=tensor(g.index.to_numpy(),torch.long)
        within=max(within,float(((gen[ix]-gen[ix][:1])-(views['x'][ix]-views['x'][ix][:1])).abs().max()))
    x=torch.cat([rr['x'][:48],gen]);y=torch.cat([cy,views['y']])
    mass=torch.cat([tensor(np.full(48,1/72)),tensor(np.full(384,1/1152))])
    data=dict(x=x,y=y,mass=mass,mu=prepared['mu'],scale=prepared['scale'],t=4.,arm=name,
        members=[dict(row_index=i,slot_type='real-C',source_task_id=task['id'],class_id=int(cy[i])) for i in range(48)]
        +[dict(row_index=48+i,slot_type='generated-source-U',**row) for i,row in enumerate(views['members'])])
    q=source_assets.quality(data,432)
    require(torch.equal(data['x'][:48],rr['x'][:48]) and torch.equal(data['y'][:48],rr['y'][:48])
        and float((mass[:48]-rr['mass'][:48]).abs().max())<=1e-12,'STV1 real C unchanged')
    require(max_center<1e-10 and within<1e-10,'STV1 generated class centers and parent M8 differences')
    data['fingerprint']=fingerprint(data,prepared['mu'],prepared['scale'])
    data['training_fingerprint']=data['fingerprint'];data['audit']=dict(passed=True,**q,
        class_center_error=max_center,within_parent_difference_error=within,C_exact=True,
        class_shift_standardized=deltas,new_kernel_fits=0,readout_t=4.,historical_parent_t=float(prepared['parent_t']),
        positioning_reference='same-scope RR adapted source U; not target U',new_generation_views=384,
        true_target_U_used=False,source_query_numeric_reads=0)
    return data


def build(task,prepared):
    guard();directory=OUT/'materials'/task['id'];marker=directory/'complete.json'
    signatures={k:source_views.input_signature(task,prepared,k) for k in ['P','G']}
    if fs(marker).exists():
        done=sealed(marker);require(done['task_id']==task['id'] and done['materials']==list(MATERIALS)
            and done['readout_t']==4. and done['kappa']==1. and done['generation_inputs']==signatures,
            'STV1 material cache scope/config')
        payload=directory/'bundle.pt'
        value=load_authenticated_tensor(payload,done['files'][rel(payload)],'STV1 accepted source material cache')
        require(torch.equal(value['mu'],prepared['mu']) and torch.equal(value['scale'],prepared['scale']),
            'STV1 material cache uses exact source coordinates')
        return value
    started=time.perf_counter();datasets={}
    for kind,name in [('P','SRC-RP0'),('G','SRC-RG0')]:
        view=source_views.make(task,prepared,kind);datasets[name]=center_and_pack(task,prepared,view,name)
    for name,rows in [('RR',96),('S',336)]:
        data=dict(prepared['datasets'][name]);data.update(mu=prepared['mu'],scale=prepared['scale'],t=4.,arm=name)
        source_assets.quality(data,rows);data['fingerprint']=fingerprint(data,prepared['mu'],prepared['scale'])
        data['training_fingerprint']=data['fingerprint'];datasets[name]=data
    value=dict(task_id=task['id'],role_id=task['id'],generation_inputs=signatures,mu=prepared['mu'],scale=prepared['scale'],basis=prepared['basis'],
        t=4.,kappa=1.,datasets=datasets,asset_audit=prepared['asset_audit'],
        audit=dict(passed=True,task_id=task['id'],rows={k:len(v['x']) for k,v in datasets.items()},
            readout_t=4.,historical_parent_t=float(prepared['parent_t']),new_kernel_fits=0,
            new_training_generation_views=768,source_query_numeric_reads=0,seconds=time.perf_counter()-started))
    payload=directory/'bundle.pt';put(payload,value,task_id=task['id'],readout_t=4.,kappa=1.,materials=list(MATERIALS))
    ap=directory/'audit.json';write(ap,dict(value['audit'],material_audits={k:v.get('audit',{}) for k,v in datasets.items()}))
    seal(marker,[payload,payload.with_suffix('.json'),ap],task_id=task['id'],materials=list(MATERIALS),readout_t=4.,kappa=1.,generation_inputs=signatures,new_kernel_fits=0)
    return value
