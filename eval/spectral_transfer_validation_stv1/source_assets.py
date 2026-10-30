"""Only certified source-scope prepared assets and frozen P/G pools are decoded."""
from common import *


def quality(data,rows):
    x,y,m=data['x'],data['y'],data['mass']
    require(x.shape==(rows,167) and y.shape==m.shape==(rows,) and x.is_cuda and m.is_cuda
        and x.dtype==m.dtype==torch.float64 and y.dtype==torch.long,'STV1 source CUDA64 risk schema')
    require(bool(torch.isfinite(x).all()) and bool(torch.isfinite(m).all()) and bool((m>0).all()),
        'STV1 finite positive source risk')
    total=abs(float(m.sum())-1);classes=float((torch.nn.functional.one_hot(y,6).to(m.dtype).T@m-1/6).abs().max())
    require(total<=1e-12 and classes<=1e-12,'STV1 unchanged total and six-class source quality')
    return dict(total_mass_error=total,class_mass_error=classes,rows=rows)


def prepare(task,entry=None):
    guard();require(task['kind']=='source','STV1 source task only')
    entry=contract()['source_entries'][task['id']] if entry is None else entry
    e=entry['prepared'];checked(ROOT/e['complete'],e['complete_sha256'],'PSD1 source prepared authority')
    marker=read(ROOT/e['complete'])
    require(marker['passed'] and marker['source_task_id']==task['id']
        and marker['train_contents']==sorted(task['train_contents'])
        and marker['query_contents']==sorted(task['validation_contents']), 'STV1 exact source prepared scope')
    require(e['path'] in marker['files'] and marker['files'][e['path']]==e['sha256'],
        'STV1 prepared payload is a direct certified member')
    p=load_authenticated_tensor(ROOT/e['path'],e['sha256'],'STV1 source prepared training cache')
    require(p['source_task_id']==task['id'] and p['parent_role_id']==task['parent_role_id']
        and p['query_deployment']==task['query_deployment'] and p['role_target']==task['role_target'],
        'STV1 source prepared identity')
    audit=p['preparation_audit']
    require(audit['train_contents']==sorted(task['train_contents'])
        and audit['query_contents']==sorted(task['validation_contents']) and not audit['query_fitted'],
        'STV1 prepared coordinate excludes all query contents')
    require(len(task['train_contents'])==18 and len(task['C_contents'])==12 and len(task['U_contents'])==6
        and len(task['validation_contents'])==6 and not set(task['train_contents'])&set(task['validation_contents'])
        and len(task['sources'])==2 and task['query_deployment'] not in task['sources']
        and task['excluded_deployment'] not in [*task['sources'],task['query_deployment']], 'STV1 legal source scope')
    mu,scale=p['mu'],p['scale']
    require(mu.shape==scale.shape==(167,) and mu.dtype==scale.dtype==torch.float64
        and mu.is_cuda and scale.is_cuda and bool(torch.isfinite(mu).all())
        and bool(torch.isfinite(scale).all()) and bool((scale>0).all()),'STV1 fixed source coordinate')
    q={name:quality(p['datasets'][name],rows) for name,rows in [('RR',96),('S',336)]}
    require(p['reference_x'].shape==(192,167),'STV1 exact 192 real training reference parents')
    require(p['basis']['scope_id']==task['id'] and int(p['basis']['pairs'])==32 and int(p['basis']['input_dimensions'])==167
        and all(str(s) in p['basis']['seedmaps'] for s in SEEDS),'STV1 original source frequency map')
    # Historical parent_t is kept verbatim; it is not the new readout t.
    return dict(p,entry=entry,task=task,fixed_t=4.,fixed_kappa=1.,asset_quality=q,
        asset_audit=dict(passed=True,old_parent_t=float(p['parent_t']),new_readout_t=4.,
            data_coordinate_basis_reused=True,source_query_numeric_reads=0,new_kernel_fits=0))


def pool(task,prepared,kind):
    guard();require(kind in {'P','G'},'STV1 separated P/G kernel capability')
    entry=prepared['entry']['kernels'][kind]
    checked(ROOT/entry['complete'],entry['complete_sha256'],'CC1 source kernel completion authority')
    done=read(ROOT/entry['complete']);e=entry['pool']
    require(done['passed'] and done['task_id']==task['id'] and done['kind']==kind
        and done['files'][e['path']]==e['sha256'],'STV1 source kernel direct membership')
    value=load_authenticated_tensor(ROOT/e['path'],e['sha256'],'STV1 frozen source '+kind+' kernel')
    require(value['kind']==kind and value['input_sha256']==done['input_sha256']
        and len(value['contents'])==12 and value['context']['contents']==value['contents'],
        'STV1 frozen twelve-C-content pool identity')
    require(value['full_model']['train_contents']==value['contents'],'STV1 frozen full center scope')
    return value
