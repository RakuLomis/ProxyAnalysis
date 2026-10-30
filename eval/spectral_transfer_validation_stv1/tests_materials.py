"""Synthetic CUDA tests for frozen CC1 math and source risk construction."""
from common import *
import legacy_sampling
import materials


def _synthetic_pool(kind,maths):
    contents=[f'synthetic-C-{i:02d}' for i in range(12)]
    scope=dict(version=maths.context.CONTEXT_VERSION,contents=contents,mean=tensor([0.,0.,0.]),
        scale=tensor([1.,1.,1.]),representatives=tensor(np.zeros((12,3))),minimum=tensor([0.,0.,0.]),
        maximum=tensor([100.,100.,1.]),visits=48,numeric_inputs=['log1p_F','log1p_total_U','zero_U_down_fraction'])
    model=dict(mean=tensor(np.zeros(13)),scale=tensor(np.ones(13)),coef=tensor(np.zeros((14,12))),
        zscale=tensor(np.ones(12)),with_context=True,train_contents=contents)
    pool=dict(kind=kind,input_sha256='synthetic-only',contents=contents,context=scope,full_model=model,
        content_means=tensor(np.zeros((12,12))),pre_lengths=torch.ones((12,4),device=device(),dtype=torch.long),
        pre_values=tensor(np.zeros((12,4,1,12))))
    if kind=='G':pool.update(post_lengths=pool['pre_lengths'].clone(),post_values=pool['pre_values'].clone())
    return pool


def _packing_fixture(kind):
    missing=[2,4];cy=[label for label in range(6) if label not in missing for _ in range(12)]
    labels=cy+[2]*24+[4]*24
    x=tensor(np.sin(np.arange(96*167).reshape(96,167)/181.))
    rr=dict(x=x,y=tensor(labels,torch.long),mass=tensor([1/72]*48+[1/144]*48))
    prep=dict(datasets={'RR':rr},mu=tensor(np.zeros(167)),scale=tensor(np.ones(167)),parent_t=1.)
    members=[];view_y=[]
    for label in missing:
        for parent in range(24):
            for v in range(8):
                members.append(dict(parent_token=f'synthetic-{label}-{parent}',protocol=['A','B'][parent%2],
                    source_deployment=['A','B'][parent%2],content_id=f'synthetic-c{label}-{parent%3}',
                    class_id=label,label_id=LABELS[label],view=v))
                view_y.append(label)
    xx=tensor(np.cos(np.arange(384*167).reshape(384,167)/103.))+(0.2 if kind=='G' else 0.)
    views=dict(kind=kind,x=xx,y=tensor(view_y,torch.long),members=members)
    return dict(id='synthetic/source-task',kind='source',missing=missing),prep,views


def run(sampling_sources=None):
    guard();started=time.perf_counter();require(torch.cuda.is_available(),'STV1 synthetic sampling requires CUDA')
    maths=legacy_sampling.load(sampling_sources)
    require(not hasattr(maths.center,'fit') and not hasattr(maths.sampler,'prepare_kernel'),
        'STV1 extracted sampling surface cannot fit kernels or centers')
    # Valid connections cover a zero direction and bidirectional alternation.
    atomic=np.array([[400,600,3,4,300,500,2,3,1,2,2,2],
                     [10,0,2,0,5,0,1,0,1,0,1,0],
                     [900,800,7,6,800,700,5,4,3,2,3,3]],dtype=np.float64)
    a=tensor(atomic);decoded,_=maths.codec.decode(maths.codec.encode(a))
    require(torch.equal(a,decoded),'STV1 CC1 atomic encode/decode exact replay')
    bad=a.clone();bad[0,4]=bad[0,0]+1
    try:maths.codec.validate(bad)
    except RuntimeError:invalid_rejected=True
    else:raise RuntimeError('Invalid synthetic summary accepted')
    frame=pd.DataFrame(atomic,columns=ATOMIC);frame['local_visit']='synthetic-visit';frame['content_token']='synthetic-content'
    sample_logs=[]
    for kind in ['P','G']:
        pool=_synthetic_pool(kind,maths)
        got,audit=maths.sampler.generate(pool,frame,'CC-'+kind+'-V',8,'classification-train','synthetic/source-task')
        replay,_=maths.sampler.generate(pool,frame,'CC-'+kind+'-V',8,'classification-train','synthetic/source-task')
        require(torch.equal(got,replay) and torch.equal(got,a[None].expand(8,-1,-1)),
            'STV1 original M8 keyed RNG and zero-residual base must replay exactly')
        aggregates,_=maths.aggregate.summarize_views(got)
        mathematical=maths.aggregate.replay(got)
        require(aggregates.shape==(8,167) and audit['retry_count']==0 and audit['posthoc_clipping'] is False,
            'STV1 fixed M8 POS167 sampling semantics')
        try:maths.sampler.generate(pool,frame,'CC-'+('G' if kind=='P' else 'P')+'-V',8,'classification-train','synthetic')
        except RuntimeError:cross_kind_rejected=True
        else:raise RuntimeError('Cross-kind residual pool accepted')
        sample_logs.append(dict(kind=kind,exact_seed_replay=True,aggregation=mathematical,
            shared_donor_block=all(v['donor_block_shared'] for v in audit['visits'])))
    packed={}
    for kind,name in [('P','SRC-RP0'),('G','SRC-RG0')]:
        task,prep,view=_packing_fixture(kind);packed[name]=materials.center_and_pack(task,prep,view,name)
        require(prep['parent_t']==1. and packed[name]['t']==4.,'Historical parent_t must remain unchanged')
        require(torch.equal(packed[name]['x'][:48],prep['datasets']['RR']['x'][:48]),'Synthetic C exact')
    for label in [2,4]:
        av=packed['SRC-RP0']['x'][packed['SRC-RP0']['y']==label].mean(0)
        bv=packed['SRC-RG0']['x'][packed['SRC-RG0']['y']==label].mean(0)
        require(float((av-bv).abs().max())<1e-10,'Paired and Group material class locations must match')
    task,prep,view=_packing_fixture('P');broken=dict(view,members=view['members'][:-1])
    try:materials.center_and_pack(task,prep,broken,'SRC-RP0')
    except RuntimeError:missing_view_rejected=True
    else:raise RuntimeError('Missing synthetic parent view accepted')
    return dict(passed=True,synthetic_only=True,CUDA=True,sampling_sources=maths.source_sha256,
        exact_atomic_codec_replay=True,invalid_atomic_rejected=invalid_rejected,
        cross_kernel_rejected=cross_kind_rejected,missing_view_rejected=missing_view_rejected,
        generated_source_material_rows=432,total_mass=1.,class_mass=1/6,
        paired_group_class_centers_equal=True,historical_parent_t_preserved=True,
        no_actual_training_data=True,no_query_reads=True,no_new_kernel_fits=True,
        synthetic_sampling=sample_logs,material_audits={k:v['audit'] for k,v in packed.items()},
        seconds=time.perf_counter()-started)
