"""WVI1 post-only inference and exact label-free reference prediction reuse.

Training design metadata never enters the numerical inference function. Query
payloads and labels are acquired by separate, globally gated Reader methods.
"""
from __future__ import annotations

import math
import numpy as np
import pandas as pd
import torch


MATERIALS = ('SRC-RP0','SRC-RG0')
SEEDS = (2026102701,2026102702,2026102703)
NEW_DESIGNS = ('W50','W0','T50')
XCOLS = ['x%03d'%i for i in range(167)]
SCORES = ['score%d'%i for i in range(6)]
LOGPS = ['logp%d'%i for i in range(6)]
PROBS = ['p%d'%i for i in range(6)]
LINEAR = ['linear%d'%i for i in range(6)]
FOURIER = ['Fourier%d'%i for i in range(6)]
KEYS = ['endpoint_id','source_task_id','parent_role_id','role_target','query_deployment',
        'group','material','design','rule','seed','visit_id']
PRED_COLUMNS = [*KEYS,'prediction',*SCORES,*LOGPS,*PROBS,*LINEAR,*FOURIER]


def require(value,message):
    if not bool(value):
        raise RuntimeError('WVI1 inference '+message)


def endpoint_id(taskid,material,design,rule,seed):
    return '::'.join(map(str,[taskid,material,design,rule,int(seed or 0)]))


def _identity(task,material,design,rule,seed):
    return dict(endpoint_id=endpoint_id(task['id'],material,design,rule,seed),
                source_task_id=task['id'],parent_role_id=task['parent_role_id'],
                role_target=task['role_target'],query_deployment=task['query_deployment'],
                group=task['group'],material=material,design=design,rule=rule,seed=int(seed or 0))


def _frame(total,linear,spectral,visits,identity):
    require(total.shape == linear.shape == spectral.shape == (24,6), 'complete six-class branch shape')
    require(bool(torch.isfinite(total).all()), 'finite logits')
    lp = total.log_softmax(1); p = lp.exp()
    z = total.detach().cpu().numpy()
    linear = linear.detach().cpu().numpy(); spectral = spectral.detach().cpu().numpy()
    lp = lp.detach().cpu().numpy(); p = p.detach().cpu().numpy()
    return pd.DataFrame(dict(visit_id=list(map(str,visits)),**identity,
             prediction=z.argmax(1),**{name:z[:,i] for i,name in enumerate(SCORES)},
             **{name:lp[:,i] for i,name in enumerate(LOGPS)},**{name:p[:,i] for i,name in enumerate(PROBS)},
             **{name:linear[:,i] for i,name in enumerate(LINEAR)},
             **{name:spectral[:,i] for i,name in enumerate(FOURIER)}))[PRED_COLUMNS]


@torch.no_grad()
def make_predictions(task,bundle,query_frame,new_entries,load_new_state,old_predictions,old_branches=None):
    """Return32 model endpoints x24 rows, no truth/pre/parent input accepted.

    load_new_state(entry) must authenticate the model before CUDA decoding.
    old_predictions/old_branches are already authenticated, label-free tables.
    The original source Fourier mapping is used at inference for every design.
    """
    require(task['kind']=='source' and bundle['task_id']==task['id'], 'registered source coordinate')
    require(list(query_frame)==['visit_id',*XCOLS] and len(query_frame)==24
            and query_frame.visit_id.is_unique and not query_frame.isna().any().any(),
            'post-only query schema: no content/class/parent fields')
    require(np.isfinite(query_frame[XCOLS].to_numpy(float)).all(), 'finite167 post values')
    x = torch.as_tensor(query_frame[XCOLS].to_numpy(float),dtype=torch.float64,device='cuda')
    x = (x-bundle['mu'])/bundle['scale']
    basis = bundle['basis']
    require(x.shape==(24,167) and basis['scope_id']==task['id'], 'frozen source normalization')
    phis = {}
    for seed in SEEDS:
        omega = basis['seedmaps'][str(seed)]['omega']
        angles = x@omega.T
        phi = torch.cat([angles.cos(),angles.sin()],dim=1)/math.sqrt(32.)
        require(phi.shape==(24,64) and float((phi.square().sum(1)-1).abs().max())<=1e-12,
                'original unmodified query Phi')
        phis[seed] = phi
    expected = {(material,design,seed) for material in MATERIALS for design in NEW_DESIGNS for seed in SEEDS}
    keys = [(e['material'],e['design'],int(e['seed'])) for e in new_entries]
    require(len(keys)==18 and len(set(keys))==18 and set(keys)==expected, 'exact18 new query model variants')
    frames = []
    for entry in new_entries:
        material,design,seed = entry['material'],entry['design'],int(entry['seed'])
        require(entry['source_task_id']==task['id'] and entry['rule']=='F', 'new model scope')
        identity = _identity(task,material,design,'F',seed)
        if 'endpoint_id' in entry:
            require(entry['endpoint_id']==identity['endpoint_id'], 'new registry canonical endpoint identity')
        state = load_new_state(entry)
        require(state['weight'].shape==(6,231) and state['bias'].shape==(6,)
                and state['weight'].is_cuda and state['bias'].is_cuda
                and state['weight'].dtype==state['bias'].dtype==torch.float64,
                'frozen CUDA64 F weights')
        for field in ('mu','scale'):
            if field in state:
                require(torch.equal(state[field],bundle[field]), 'new model source '+field)
        if 'omega' in state:
            require(torch.equal(state['omega'],basis['seedmaps'][str(seed)]['omega']), 'new model original frequency')
        linear = x@state['weight'][:,:167].T+state['bias']
        spectral = phis[seed]@state['weight'][:,167:].T
        frames.append(_frame(linear+spectral,linear,spectral,query_frame.visit_id,identity))

    require(old_branches is not None, 'old branch diagnostics must be certified and reused, not reinferred')
    forbidden = {'truth','label_id','content_id','is_U','y'}
    require(not forbidden.intersection(old_predictions.columns) and not forbidden.intersection(old_branches.columns),
            'old references contain no labels')
    refs = old_predictions[old_predictions.source_task_id.eq(task['id'])].copy()
    refs = refs[((refs.material.isin(['SRC-RP0','SRC-RG0','RR','S']))&refs.rule.eq('F'))
                |(refs.material.isin(MATERIALS)&refs.rule.eq('L'))].copy()
    refs['seed'] = refs.seed.fillna(0).astype(int)
    branches = old_branches[old_branches.source_task_id.eq(task['id'])].copy()
    require(len(refs)==336 and refs.endpoint_id.nunique()==14
            and not refs.duplicated(['endpoint_id','visit_id']).any(), 'exact14 old reference endpoints')
    reference_keys = {(m,'F',s) for m in ('SRC-RP0','SRC-RG0','RR','S') for s in SEEDS}
    reference_keys.update((m,'L',0) for m in MATERIALS)
    require(set(zip(refs.material,refs.rule,refs.seed))==reference_keys, 'exact canonical old reference variant set')
    for name in ('parent_role_id','role_target','query_deployment','group'):
        require(set(refs[name])=={task[name]}, 'old reference source scope '+name)
    branches = branches[['endpoint_id','visit_id',*LINEAR,*FOURIER]]
    require(not branches.duplicated(['endpoint_id','visit_id']).any(), 'unique original branch identities')
    joined = refs.merge(branches,on=['endpoint_id','visit_id'],how='left',validate='one_to_one')
    require(len(joined)==336 and not joined[LINEAR+FOURIER].isna().any().any(), 'old branch reuse complete')
    error = np.max(np.abs(joined[LINEAR].to_numpy(float)+joined[FOURIER].to_numpy(float)-joined[SCORES].to_numpy(float)))
    require(error<=1e-10*max(1.,float(np.max(np.abs(joined[SCORES].to_numpy(float))))),
            'old frozen linear plus Fourier equals original scores')
    for (_,rule,_),part in joined.groupby(['material','rule','seed'],sort=True):
        require(len(part)==24 and set(part.visit_id.astype(str))==set(query_frame.visit_id.astype(str)),
                'old prediction visits match current true query partition')
    joined['design'] = 'O'
    joined['seed'] = joined.seed.fillna(0).astype(int)
    joined['endpoint_id'] = [endpoint_id(task['id'],m,'O',r,s) for m,r,s in zip(joined.material,joined.rule,joined.seed)]
    frames.append(joined[PRED_COLUMNS])
    result = pd.concat(frames,ignore_index=True)
    require(len(result)==768 and result.endpoint_id.nunique()==32 and result.visit_id.nunique()==24
            and not result.duplicated(['endpoint_id','visit_id']).any(), 'complete32endpoint physical task prediction')
    z = result[SCORES].to_numpy(float); lp = result[LOGPS].to_numpy(float); p = result[PROBS].to_numpy(float)
    require(np.isfinite(z).all() and np.isfinite(lp).all() and np.isfinite(p).all()
            and np.array_equal(z.argmax(1),result.prediction.to_numpy(int))
            and np.max(np.abs(np.exp(lp)-p))<1e-12 and np.max(np.abs(p.sum(1)-1))<1e-12,
            'frozen allsix probabilities and decisions')
    return result[PRED_COLUMNS]


def permission_schema_synthetic():
    """No query or model file is loaded by this structural acceptance test."""
    metadata_fields = {'truth','label_id','content_id','is_U','parent_token'}
    require(not metadata_fields.intersection(['visit_id',*XCOLS]), 'post-only numerical interface')
    require(len(set(PRED_COLUMNS))==len(PRED_COLUMNS), 'canonical prediction columns unique')
    expected = len(MATERIALS)*len(NEW_DESIGNS)*len(SEEDS)+14
    require(expected==32 and expected*24==768, 'fixed per-task inference matrix')
    return dict(passed=True,post_input_fields=168,new_endpoints_per_task=18,
                old_endpoints_per_task=14,physical_predictions_per_task=768,
                parent_or_label_routing=False,new_generation=False,production_reads=0)
