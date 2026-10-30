"""PCV1 materials: clone the certified PP x, then add centered frozen parent d.

Old delta, raw material, original row order, labels, masses and scale are never
removed or reconstructed.  The correction already has post-standard units.
"""
from common import *
import assignment
import frozen_adapter
import parent_context


def fingerprint(x, y, mass, mu, scale, t):
    h = hashlib.sha256()
    for key, value in [('x',x),('y',y),('mass',mass),('mu',mu),('scale',scale)]:
        h.update(key.encode()); h.update(value.detach().cpu().contiguous().numpy().tobytes())
    h.update(str(float(t)).encode())
    return h.hexdigest()


def base(r):
    guard(); b = artifact(GBD/'materials'/r['id']/'bundle.pt')
    require(b['role_id'] == r['id'] and float(b['t']) == float(r['ptp_t']),
            'PCV1 original GBD PP bundle role/t')
    require(all(torch.is_tensor(b[k]) and b[k].shape == (167,)
                and b[k].is_cuda and b[k].dtype == torch.float64
                and bool(torch.isfinite(b[k]).all()) for k in ['mu','scale'])
            and bool((b['scale'] > 0).all()), 'PCV1 original finite positive post scale')
    d = b['datasets']['P']
    ppath = PTP/'models'/r['id']/'P-Matched-LR.pt'
    meta = read(old_file(ppath.with_suffix('.json'), 'PCV1 original PP training metadata'))
    value = fingerprint(d['x'], d['y'], d['mass'], b['mu'], b['scale'], b['t'])
    require(value == d['fingerprint'] == meta['training_fingerprint'],
            'PCV1 exact historical PP training fingerprint')
    require(meta['role_id'] == r['id'] and meta['arm'] == 'P-Matched-LR'
            and meta['optimizer']['accepted'] and float(meta['t']) == float(b['t']),
            'PCV1 certified historical PP optimizer/t provenance')
    context = parent_context.load(r, b)
    context['assignment'] = assignment.build(r, context['meta'], context['parent_mass'])
    context['PP_fingerprint'] = value; context['_head_cache'] = {}
    return b, context


def center(values, labels, parent_mass):
    """Use original global parent mass, normalized separately within business."""
    require(values.ndim == 2 and len(values) == len(labels) == len(parent_mass)
            and bool(torch.isfinite(values).all()) and bool((parent_mass > 0).all()),
            'PCV1 finite parent centering inputs')
    output = torch.empty_like(values); means = {}; maximum = 0.
    for label in sorted(set(map(int, labels))):
        take = np.flatnonzero(np.asarray(labels, dtype=int) == label)
        ix = torch.as_tensor(take, device=values.device, dtype=torch.long)
        w = parent_mass[ix]/parent_mass[ix].sum(); mean = w@values[ix]
        output[ix] = values[ix]-mean
        means[str(label)] = mean
        if values.shape[1]:
            maximum = max(maximum, relative(w@output[ix], torch.zeros_like(mean),
                           'PCV1 zero class-weighted centered parent correction'))
    return output, means, maximum


def centered_head(model, q, labels, parent_mass):
    a = frozen_adapter.adapter(); psi = a.transform(model['basis'], q)
    g = a.predict(model, q)
    if psi.shape[1] == 0 or model['kind'] == 'CONST' or model['basis']['alias_CONST']:
        # No subtraction of nearly equal intercept vectors for CONST.
        d = torch.zeros_like(g); linear = d.clone(); nonlinear = d.clone()
        mean_g = {str(y):model['eta'].clone() for y in sorted(set(map(int,labels)))}
        center_error = identity = 0.
    else:
        cpsi, _, center_error = center(psi, labels, parent_mass)
        d = cpsi@model['theta']
        direct, mean_g, _ = center(g, labels, parent_mass)
        identity = relative(d, direct, 'PCV1 centered-basis vs predict-then-center identity')
        width = min(3, cpsi.shape[1])
        linear = cpsi[:,:width]@model['theta'][:width]
        nonlinear = cpsi[:,width:]@model['theta'][width:]
        relative(linear+nonlinear, d, 'PCV1 internal linear/nonlinear block decomposition')
    require(bool(torch.isfinite(d).all()), 'PCV1 finite centered parent correction')
    support = a.support(model['basis'], q)
    raw_basis = a.basis._uncentered(model['basis'], q)
    return dict(g=g, mean_g=mean_g, d=d, linear=linear, nonlinear=nonlinear,
        q=q, psi=psi, raw_basis=raw_basis, support=support,
        centered_basis_error=center_error, predict_center_identity_error=identity,
        exact_CONST_zero=bool(torch.equal(d,torch.zeros_like(d)))
                         if model['basis']['alias_CONST'] else None)


def apply_correction(r, d, context, correction, *, alpha=1., arm='PP', require_cuda=True):
    """Shared invariant gate, also callable using entirely synthetic CPU arrays."""
    old = d['x']; y = d['y']; mass = d['mass']
    require(old.dtype == mass.dtype == correction.dtype == torch.float64
            and (old.is_cuda and mass.is_cuda and correction.is_cuda or not require_cuda),
            'PCV1 material correction requires CUDA float64')
    require(correction.shape == (96,167) and bool(torch.isfinite(old).all())
            and bool(torch.isfinite(correction).all()) and bool(torch.isfinite(mass).all()),
            'PCV1 finite PP/correction/mass shape')
    require(np.isfinite(alpha) and float(alpha) in (0.,1.), 'PCV1 fixed alpha or exact-zero algebra check')
    row_index = context['row_index']; meta = context['meta']; parent_mass = context['parent_mass']
    require(row_index.shape == (96,8), 'PCV1 intact original view map')
    x = old.clone()
    if float(alpha) != 0. and bool((correction != 0).any()):
        flat = row_index.reshape(-1)
        x[flat] = old[flat]+float(alpha)*correction[:,None,:].expand(96,8,167).reshape(-1,167)
    cix = torch.as_tensor(context['C_rows'], device=old.device, dtype=torch.long)
    require(torch.equal(x[cix],old[cix]), 'PCV1 all real C rows remain exactly original')
    require(len(x) == 832 and bool(torch.isfinite(x).all()), 'PCV1 finite 832-row material')
    class_mass = F.one_hot(y,6).to(mass.dtype).T@mass
    class_mass_error = float((class_mass-1/6).abs().max())
    total_mass_error = abs(float(mass.sum())-1.)
    require(class_mass_error <= 1e-12 and total_mass_error <= 1e-12,
            'PCV1 exact original global/class masses')
    expected_row_mass = torch.where(torch.isin(y, torch.as_tensor(r['missing'],device=y.device)),
                                   mass.new_tensor(1/2304),mass.new_tensor(1/96))
    require(float((mass-expected_row_mass).abs().max()) <= 1e-12,
            'PCV1 original PP row masses, never within_class_mass')
    mean_error = center_error = 0.
    for label in r['missing']:
        ix = torch.nonzero(y == int(label),as_tuple=False).flatten()
        w = mass[ix]/mass[ix].sum()
        mean_error = max(mean_error, relative(w@x[ix],w@old[ix], 'PCV1 fixed PP class means'))
        pi = torch.as_tensor(np.flatnonzero(meta.class_id.to_numpy(int) == label),
                             device=old.device,dtype=torch.long)
        pw = parent_mass[pi]/parent_mass[pi].sum()
        center_error = max(center_error, relative(pw@correction[pi],
            torch.zeros(167,device=old.device,dtype=old.dtype), 'PCV1 centered correction class mean'))
    before = old[row_index]; after = x[row_index]
    within_error = relative(after-after[:,:1],before-before[:,:1],
                            'PCV1 preserved original eight-view parent differences')
    zero_exact = torch.equal(x,old) if float(alpha) == 0. else None
    const_exact = torch.equal(x,old) if torch.equal(correction,torch.zeros_like(correction)) else None
    if float(alpha) == 0.: require(zero_exact, 'PCV1 alpha-zero exact PP replay')
    if const_exact is not None: require(const_exact, 'PCV1 CONST exact PP replay')
    audit = dict(passed=True,arm=arm,alpha=float(alpha),rows=832,C_rows=64,U_rows=768,
        C_exact=True,labels_exact=True,mass_exact=True,members_exact=True,order_exact=True,
        mean_relative_error=mean_error,centered_correction_error=center_error,
        within_parent_difference_error=within_error,class_mass_error=class_mass_error,
        total_mass_error=total_mass_error,alpha_zero_exact=zero_exact,CONST_exact=const_exact,
        old_delta_untouched=True,coordinate='original-post-standardized',
        direct_original_PP_x_clone=True,no_clipping=True,no_posthoc_normalization=True,
        no_physical_projection=True)
    return x, audit


def _frequencies(d, context):
    """Exact original CF-output C-only rule; no source or held values choose it."""
    if '_frequencies' in context: return context['_frequencies']
    x = d['x'][context['C_rows']]; w = d['mass'][context['C_rows']]; w = w/w.sum()
    seed = int.from_bytes(hashlib.sha256(b'20261026|CF-output').digest()[:8], 'little')
    directions = torch.as_tensor(np.random.default_rng(seed).standard_normal((8,167)),
                                  device=x.device,dtype=torch.float64)
    directions = directions/directions.square().sum(1,keepdim=True).sqrt()
    projected = x@directions.T; mean = w@projected
    sd = ((projected-mean).square()*w[:,None]).sum(0).sqrt()
    scale = torch.where(sd <= 1e-12,torch.ones_like(sd),sd)
    radii = x.new_tensor([.25,1.,4.])
    omega = (directions[:,None,:]*radii[None,:,None]/scale[:,None,None]).reshape(24,167)
    context['_frequencies'] = dict(omega=omega,seed=20261026,namespace='CF-output',
        source='original-PP-real-C-only',training_rows=len(x),projection_scale=scale)
    return context['_frequencies']


def _cf(x, w, omega):
    mean = w@x; angle = (x-mean)@omega.T
    return dict(real=w@torch.cos(angle),imag=w@torch.sin(angle),mean=mean)


def _shape(x, w):
    mu = w@x; centered = x-mu
    covariance = centered.T@(w[:,None]*centered)
    distances = torch.pdist(x)
    return dict(mean=mu,covariance=covariance,covariance_trace=float(covariance.trace()),
        pair_distance_mean=float(distances.mean()),pair_distance_RMS=float(distances.square().mean().sqrt()),
        pair_distance_max=float(distances.max()),pair_count=len(distances))


def _source_diagnostics(r, b, d, context, x, info, correction, donor):
    meta = context['meta']; parent_mass = context['parent_mass']; rows = context['row_index']
    old_parent, new_parent = d['x'][rows].mean(1), x[rows].mean(1)
    freq = _frequencies(d,context); groups = []
    for label in r['missing']:
        ix = torch.as_tensor(np.flatnonzero(meta.class_id.to_numpy(int) == label),device=x.device,dtype=torch.long)
        w = parent_mass[ix]/parent_mass[ix].sum()
        before, after = _shape(old_parent[ix],w),_shape(new_parent[ix],w)
        oldcf,newcf = _cf(old_parent[ix],w,freq['omega']),_cf(new_parent[ix],w,freq['omega'])
        cf_change = ((newcf['real']-oldcf['real']).square()+
                     (newcf['imag']-oldcf['imag']).square()).mean().sqrt()
        material_rows = rows[ix].reshape(-1)
        row_mass = d['mass'][material_rows]; row_mass = row_mass/row_mass.sum()
        old_material_cf = _cf(d['x'][material_rows],row_mass,freq['omega'])
        new_material_cf = _cf(x[material_rows],row_mass,freq['omega'])
        material_cf_change = ((new_material_cf['real']-old_material_cf['real']).square()+
                              (new_material_cf['imag']-old_material_cf['imag']).square()).mean().sqrt()
        record = dict(class_id=int(label),parents=len(ix),old_parent_shape=before,
            new_parent_shape=after,centered_CF_before=oldcf,centered_CF_after=newcf,
            centered_CF_complex_RMSE_change=float(cf_change),
            centered_CF_unit='parent-eight-view-mean',
            centered_material_CF_before=old_material_cf,centered_material_CF_after=new_material_cf,
            centered_material_CF_complex_RMSE_change=float(material_cf_change),
            centered_material_CF_rows=len(material_rows),
            correction_RMS=float((w[:,None]*correction[ix].square()).sum().div(167).sqrt()),
            correction_weighted_squared_norm=float((w[:,None]*correction[ix].square()).sum()))
        if info is not None:
            linear, nonlinear = info['linear'][donor][ix],info['nonlinear'][donor][ix]
            linear_energy = (w[:,None]*linear.square()).sum()
            nonlinear_energy = (w[:,None]*nonlinear.square()).sum()
            cross = 2*(w[:,None]*linear*nonlinear).sum()
            relative(linear_energy+nonlinear_energy+cross,
                     (w[:,None]*correction[ix].square()).sum(),
                     'PCV1 internal branch contribution with cross term')
            record.update(mean_g=info['mean_g'][str(label)],linear_energy=float(linear_energy),
                          nonlinear_energy=float(nonlinear_energy),cross_term=float(cross))
        groups.append(record)
    raw = x[rows].reshape(-1,167)*b['scale']+b['mu']
    # POS167 groups H96, T11, Q60 are summaries.  These are descriptive
    # violations only; no sample, feature or arm is filtered using them.
    histogram = raw[:,:96]
    boundaries = [0,9,18,27,36,46,56,66,76,86,96]
    histogram_sums = torch.stack([histogram[:,boundaries[j]:boundaries[j+1]].sum(1)
                                  for j in range(10)],1)
    quantiles = raw[:,107:].reshape(-1,10,6)
    log_totals = raw[:,96:106]
    physical = dict(negative_components=int((raw < 0).sum()),negative_rows=int((raw < 0).any(1).sum()),
        minimum_component=float(raw.min()),
        histogram_sum_max_deviation=float((histogram_sums-1.).abs().max()),
        unit_histogram_range_violations=int(((histogram < 0)|(histogram > 1)).sum()),
        decreasing_POS_quantile_pairs=int((quantiles[:,:,1:] < quantiles[:,:,:-1]).sum()),
        POS_quantiles_exceed_log_total=int((quantiles > log_totals[:,:,None]).sum()),
        POS_quantile_excess_max=float((quantiles-log_totals[:,:,None]).clamp_min(0).max()),
        diagnostic_only=True,material_projected=False)
    values = dict(parent_tokens=meta.parent_token.tolist(),assigned_donor_tokens=meta.iloc[
        donor.detach().cpu().numpy()].parent_token.tolist(),q=context['q'],d=correction,
        parent_correction_RMS=correction.square().mean(1).sqrt(),
        parent_correction_norm=correction.square().sum(1).sqrt(),
        parent_correction_max_abs=correction.abs().amax(1),groups=groups,
        frequencies=freq,raw_summary_deviation=physical,
        interpretation='descriptive training-summary variation; no same-parent target truth')
    if info is not None:
        values.update(g=info['g'],mean_g=info['mean_g'],q_support=info['support'],
            transformed_basis=info['psi'],raw_basis=info['raw_basis'],
            centered_linear=info['linear'][donor],centered_nonlinear=info['nonlinear'][donor],
            predict_center_identity_error=info['predict_center_identity_error'])
    return values


def build(r, arm, heads, b, context, *, alpha=1.):
    guard(); require(arm in MATERIAL_ARMS,'PCV1 unregistered material arm')
    require(float(alpha) == 1.,'PCV1 registered material strength is fixed at one')
    d = b['datasets']['P']; cache = context.setdefault('_head_cache',{})
    donor = torch.arange(96,device=d['x'].device,dtype=torch.long); perm_audit = None
    if arm == 'PP':
        info = None; correction = torch.zeros((96,167),device=d['x'].device,dtype=torch.float64)
    else:
        name = arm[:-5] if arm.endswith('-PERM') else arm
        head_name = HEAD_NAMES[name]
        if head_name not in cache:
            cache[head_name] = centered_head(heads[head_name],context['q'],
                context['meta'].class_id.to_numpy(int),context['parent_mass'])
        info = cache[head_name]
        if arm.endswith('-PERM'):
            assigned = context['assignment']; donor = assigned['donor']
            perm_audit = assignment.audit(info['d'],assigned,context['meta'],context['parent_mass'])
        correction = info['d'][donor]
    x, audit = apply_correction(r,d,context,correction,alpha=alpha,arm=arm)
    # Both checks are evaluated for every concrete arm before any LR fit.
    z = torch.zeros_like(correction)
    x0,_ = apply_correction(r,d,context,correction,alpha=0.,arm='alpha0-algebra')
    const,_ = apply_correction(r,d,context,z,alpha=1.,arm='CONST-algebra')
    require(torch.equal(x0,d['x']) and torch.equal(const,d['x']), 'PCV1 PP algebra identities')
    audit.update(alpha_zero_exact=True,CONST_exact=True,
        original_PP_fingerprint=context['PP_fingerprint'],
        parent_assignment_sha256=context['assignment']['audit']['mapping_sha256'],
        permutation=perm_audit)
    source_diagnostics = _source_diagnostics(r,b,d,context,x,info,correction,donor)
    return dict(x=x,y=d['y'],mass=d['mass'],members=d['members'],mu=b['mu'],scale=b['scale'],
        t=b['t'],arm=arm,parent_tokens=context['meta'].parent_token.tolist(),parent_d=correction,
        donor=donor,parent_audit=context['audit'],audit=audit,
        source_diagnostics=source_diagnostics,
        training_fingerprint=fingerprint(x,d['y'],d['mass'],b['mu'],b['scale'],b['t']))
