"""Pure synthetic CPU algebra and lineage tests; no real assets or fits."""
from common import *
import assignment
import material
import parent_context


def _fixture():
    r = dict(id='synthetic-role',kind='outer',target='target',sources=['s0','s1','s2'],
             missing=[2,4],train_contents=[f'c{y}-{c}' for y in range(6) for c in range(4)],
             validation_contents=[f'held-{y}' for y in range(6)])
    records = []
    for label in range(6):
        is_u = label in r['missing']
        for proto in r['sources'] if is_u else [r['target']]:
            for content in range(4):
                for repeat in range(4):
                    parent = token('synthetic:',f'{label}|{proto}|{content}|{repeat}')
                    for view in range(8) if is_u else [-1]:
                        records.append(dict(parent_token=parent,source_deployment=proto,
                            content_id=f'c{label}-{content}',business_label=LABELS[label],
                            class_id=label,view=view,within_class_mass=123.,role_id=r['id'],material='P'))
    rng = np.random.default_rng(1234); order = rng.permutation(len(records))
    records = [records[int(i)] for i in order]
    g = torch.Generator(device='cpu').manual_seed(20261026)
    x = torch.randn((832,167),generator=g,dtype=torch.float64)
    y = torch.as_tensor([z['class_id'] for z in records],dtype=torch.long)
    mass = torch.as_tensor([1/2304 if z['class_id'] in r['missing'] else 1/96 for z in records],
                           dtype=torch.float64)
    d = dict(x=x,y=y,mass=mass,members=records)
    return r,d,g


def _reject(fn, description):
    try: fn()
    except RuntimeError: return True
    raise RuntimeError('PCV1 synthetic negative test was accepted: '+description)


def run():
    r,d,g = _fixture()
    context = parent_context.index_parents(r,d,require_cuda=False)
    meta = context['meta']; pm = context['parent_mass']; labels = meta.class_id.to_numpy(int)
    v = torch.randn((96,167),generator=g,dtype=torch.float64)
    correction,_,centering_error = material.center(v,labels,pm)
    x,audit = material.apply_correction(r,d,context,correction,arm='synthetic-PC',require_cuda=False)
    require(not torch.equal(x,d['x']), 'PCV1 nonzero parent variation enters the material')
    require(torch.equal(x[context['C_rows']],d['x'][context['C_rows']]),
            'PCV1 synthetic real C rows exact')
    alpha0,alpha_audit = material.apply_correction(r,d,context,correction,alpha=0.,require_cuda=False)
    const,const_audit = material.apply_correction(r,d,context,torch.zeros_like(correction),
                                                require_cuda=False)
    require(torch.equal(alpha0,d['x']) and torch.equal(const,d['x']),
            'PCV1 synthetic alpha0/CONST exact PP identity')
    assigned = assignment.build(r,meta,pm)
    perm = assignment.audit(correction,assigned,meta,pm)
    moved = correction[assigned['donor']]
    _,perm_material_audit = material.apply_correction(r,d,context,moved,
        arm='synthetic-PERM',require_cuda=False)
    # A shuffled input metadata table must produce exactly the same token map.
    order = np.random.default_rng(77).permutation(96)
    again = assignment.build(r,meta.iloc[order].reset_index(drop=True),pm[order])
    require(assigned['audit']['mapping_sha256'] == again['audit']['mapping_sha256'],
            'PCV1 parent-cycle canonical input-order independence')
    for _,part in meta.groupby(['class_id','protocol']):
        visited = []; start = int(part.index[0]); current = start
        for _ in range(16):
            visited.append(current); current = int(assigned['donor'][current])
        require(current == start and set(visited) == set(part.index),
                'PCV1 each random assignment is one complete sixteen-parent cycle')
    # Independent prediction-minus-mean vs centered-design-times-theta replay.
    psi = torch.randn((96,7),generator=g,dtype=torch.float64)
    theta = torch.randn((7,167),generator=g,dtype=torch.float64)
    eta = torch.randn((167,),generator=g,dtype=torch.float64)*100.
    centered_psi,_,_ = material.center(psi,labels,pm)
    centered_prediction,_,_ = material.center(eta+psi@theta,labels,pm)
    replay_error = relative(centered_psi@theta,centered_prediction,
                            'PCV1 synthetic eta cancellation identity')
    linear = centered_psi[:,:3]@theta[:3]; nonlinear = centered_psi[:,3:]@theta[3:]
    branch_error = relative(linear+nonlinear,centered_prediction,
                            'PCV1 synthetic internal branch contributions')
    scale = torch.linspace(.25,3.,167,dtype=torch.float64)
    row_delta = (x-d['x'])[context['row_index']]
    unit_error = relative(row_delta*scale,correction[:,None,:].expand(96,8,167)*scale,
                          'PCV1 correction is directly in standardized post units')
    # Arbitrary positive parent mass is normalized inside each class; the
    # registered PP fixture independently checks its actual equal masses.
    unequal = torch.arange(1,97,dtype=torch.float64)
    weighted,_,weighted_error = material.center(v,labels,unequal)
    for y in r['missing']:
        ix = np.flatnonzero(labels == y); w = unequal[ix]/unequal[ix].sum()
        relative(w@weighted[ix],torch.zeros(167,dtype=torch.float64),
                 'PCV1 synthetic unequal-mass parent centering')
    broken = dict(d); broken['members'] = [dict(z) for z in d['members']]
    first = next(z for z in broken['members'] if z['class_id'] in r['missing'])
    duplicate = next(z for z in broken['members'] if z['parent_token'] == first['parent_token']
                     and z['view'] != first['view'])
    duplicate['view'] = first['view']
    negatives = dict(
        duplicate_view=_reject(lambda:parent_context.index_parents(r,broken,require_cuda=False),
                               'duplicate parent view'),
        wrong_class_mass=_reject(lambda:material.apply_correction(r,dict(d,mass=d['mass']*2),
            context,correction,require_cuda=False),'global mass changed'),
        uncentered_correction=_reject(lambda:material.apply_correction(r,d,context,
            correction+1.,require_cuda=False),'uncentered correction'),
        nonfinite_correction=_reject(lambda:material.apply_correction(r,d,context,
            correction*float('nan'),require_cuda=False),'nonfinite correction'))
    return dict(passed=True,synthetic_only=True,device='cpu',real_payload_reads=0,
        CUDA_work=0,new_fits=0,parent_token_join=True,nontrivial_original_row_order=True,
        original_within_class_mass_ignored=True,centering_error=centering_error,
        audit=audit,alpha0=alpha_audit,CONST=const_audit,permutation=perm,
        permutation_material=perm_material_audit,negative_tests=negatives,
        prediction_center_identity_error=replay_error,branch_error=branch_error,
        standardized_coordinate_error=unit_error,unequal_mass_centering_error=weighted_error,
        fixed_cycle_mapping_sha256=assigned['audit']['mapping_sha256'])
