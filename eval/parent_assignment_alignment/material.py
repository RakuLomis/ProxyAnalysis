"""PAD1 pure material construction from supplied authenticated PCV assets.

No file/payload reader or fitter is present. ``info`` is one head's already
business-centered output, or a mapping keyed by LIN/P-LIN/ID-LIN, etc. MARG
uses explicit rows ordered C first, then recipient, donor, original view.
"""
from common import *
import assignment


def fingerprint(x, y, mass, mu, scale, t):
    """Byte-compatible with the accepted PCV training fingerprint."""
    h = hashlib.sha256()
    for key, value in [('x', x), ('y', y), ('mass', mass), ('mu', mu), ('scale', scale)]:
        h.update(key.encode()); h.update(value.detach().cpu().contiguous().numpy().tobytes())
    h.update(str(float(t)).encode())
    return h.hexdigest()


def _indices(value, target):
    return torch.as_tensor(value, device=target.device, dtype=torch.long)


def _head_info(info, head):
    if isinstance(info, dict) and 'd' in info:
        return info
    for key in (head, 'P-' + head, 'ID-' + head):
        if isinstance(info, dict) and key in info:
            return info[key]
    raise RuntimeError('PAD1 supplied frozen head information missing: ' + head)


def _original(r, b, ctx):
    data = b['datasets']['P']; x, y, mass = data['x'], data['y'], data['mass']
    require(x.shape == (832, 167) and x.is_cuda and x.dtype == torch.float64
            and y.shape == mass.shape == (832,) and y.dtype == torch.long
            and mass.dtype == torch.float64 and y.device == mass.device == x.device,
            'PAD1 original CUDA64 PP dimensions and labels')
    require(bool(torch.isfinite(x).all()) and bool(torch.isfinite(mass).all())
            and bool((mass > 0).all()), 'PAD1 finite original PP')
    rows = _indices(ctx['row_index'], x); crows = _indices(ctx['C_rows'], x)
    require(rows.shape == (96, 8) and crows.shape == (64,)
            and torch.equal(torch.sort(torch.cat([rows.reshape(-1), crows])).values,
                            torch.arange(832, device=x.device)),
            'PAD1 exact disjoint original C/parent/view row partition')
    meta = pd.DataFrame(ctx['meta']).reset_index(drop=True)
    require(len(meta) == 96 and meta.parent_token.is_unique
            and set(meta.class_id) == set(r['missing']) and set(meta.protocol) == set(r['sources']),
            'PAD1 source parent role lineage')
    require(torch.equal(y[rows], _indices(meta.class_id.to_numpy(int), x)[:, None].expand(96, 8))
            and not bool(torch.isin(y[crows], _indices(r['missing'], x)).any()),
            'PAD1 recipient labels and C partition remain original')
    expected = torch.where(torch.isin(y, _indices(r['missing'], x)),
                           mass.new_tensor(1 / 2304), mass.new_tensor(1 / 96))
    require(float((mass - expected).abs().max()) <= 1e-12,
            'PAD1 original global row masses, never within-class masses')
    pm = ctx['parent_mass']
    require(pm.shape == (96,) and pm.device == x.device and pm.dtype == torch.float64
            and float((pm - mass[rows].sum(1)).abs().max()) <= 1e-12,
            'PAD1 parent mass is the sum of its eight original row masses')
    require(b['mu'].shape == b['scale'].shape == (167,)
            and b['mu'].dtype == b['scale'].dtype == torch.float64
            and b['mu'].device == b['scale'].device == x.device
            and bool(torch.isfinite(b['mu']).all()) and bool(torch.isfinite(b['scale']).all())
            and bool((b['scale'] > 0).all()) and float(b['t']) == float(r['ptp_t']),
            'PAD1 exact original positive output scale and role regularization')
    original = fingerprint(x, y, mass, b['mu'], b['scale'], b['t'])
    require(original == ctx['PP_fingerprint'], 'PAD1 exact supplied original PP fingerprint')
    if 'fingerprint' in data:
        require(original == data['fingerprint'], 'PAD1 original producer PP fingerprint')
    return data, rows, crows, meta, pm


def _center_check(correction, meta, pm):
    error = 0.
    for label, part in meta.groupby('class_id', sort=True):
        ix = _indices(part.index.to_numpy(), correction); w = pm[ix] / pm[ix].sum()
        require(len(ix) == 48, 'PAD1 correction centered over all forty-eight source-business parents')
        error = max(error, relative(w @ correction[ix], torch.zeros_like(correction[0]),
                                    'PAD1 original business-centered correction'))
    return error


def _mass_checks(y, mass):
    total = abs(float(mass.sum()) - 1.)
    classes = float((F.one_hot(y, 6).to(mass.dtype).T @ mass - 1 / 6).abs().max())
    require(total <= 1e-12 and classes <= 1e-12, 'PAD1 unchanged global and six class masses')
    return total, classes


def build(r, arm, b, ctx, info, assign):
    """Build ID-h/REP1-h/MIX01-h/MARG-h; does not fit or read anything."""
    guard()
    require(isinstance(arm, str) and '-' in arm, 'PAD1 material policy/head arm')
    policy, head = arm.split('-', 1)
    require(head in HEAD_KINDS and policy in ('ID', 'MARG', *assignment.POLICIES),
            'PAD1 registered material policy and frozen head')
    data, rows, crows, meta, pm = _original(r, b, ctx)
    old, oldy, oldmass = data['x'], data['y'], data['mass']
    hi = _head_info(info, head); correction = hi['d']
    require(correction.shape == (96, 167) and correction.dtype == torch.float64
            and correction.device == old.device and bool(torch.isfinite(correction).all()),
            'PAD1 supplied finite original standardized frozen correction')
    center_error = _center_check(correction, meta, pm)
    original_views = old[rows]; source_recipient, source_donor, source_view, source_row = [], [], [], []
    permutation = None
    if policy == 'MARG':
        groups = assign['marg_groups']
        require(len(groups) == 6, 'PAD1 six compact MARG groups')
        coverage = torch.cat([_indices(g, old) for g in groups])
        require(torch.equal(torch.sort(coverage).values, torch.arange(96, device=old.device)),
                'PAD1 MARG groups partition all source parents')
        group_for = {}
        for group in groups:
            gi = _indices(group, old)
            require(gi.shape == (16,), 'PAD1 sixteen MARG donors per source block')
            part = meta.iloc[gi.detach().cpu().numpy()]
            require(part.class_id.nunique() == part.protocol.nunique() == 1,
                    'PAD1 MARG never crosses business or source deployment')
            require(float((pm[gi] - pm[gi][0]).abs().max()) <= 1e-12,
                    'PAD1 uniform MARG donor weights require equal parent masses')
            for i in gi.detach().cpu().tolist():
                group_for[int(i)] = gi
        expanded, labels, masses = [], [], []
        max_within = 0.
        for recipient in range(96):
            donor = group_for[recipient]
            chunk = original_views[recipient][None, :, :] + correction[donor, None, :]
            expanded.append(chunk.reshape(128, 167))
            labels.append(oldy[rows[recipient]].repeat(16))
            masses.append(oldmass[rows[recipient]].repeat(16) / 16)
            max_within = max(max_within, relative(chunk - chunk[:, :1],
                (original_views[recipient] - original_views[recipient, :1])[None].expand(16, 8, 167),
                'PAD1 MARG eight original view differences per recipient/donor'))
            source_recipient.extend([recipient] * 128)
            source_donor.extend(donor[:, None].expand(16, 8).reshape(-1).detach().cpu().tolist())
            source_view.extend(list(range(8)) * 16)
            source_row.extend(rows[recipient].repeat(16).detach().cpu().tolist())
        x = torch.cat([old[crows], *expanded]); y = torch.cat([oldy[crows], *labels])
        mass = torch.cat([oldmass[crows], *masses]); new_crows = torch.arange(64, device=old.device)
        require(x.shape == (12352, 167) and len(y) == len(mass) == 12352
                and float((mass[64:] - 1 / 36864).abs().max()) <= 1e-12,
                'PAD1 explicit MARG count and global row mass')
        assigned = correction[_indices(source_donor, old)]
        input_rows = _indices(source_row, old)
        construction_error = relative(x[64:], old[input_rows] + assigned,
                                      'PAD1 MARG exact recipient/donor construction')
        require(torch.equal(torch.bincount(_indices(source_donor, old), minlength=96),
                            torch.full((96,), 128, device=old.device, dtype=torch.long)),
                'PAD1 MARG each whole donor vector occurs exactly 128 times')
        # One correction set is repeated for every recipient; class means
        # retain the original across-business centering, not block zeroing.
        block_error = 0.
        for group in groups:
            gi = _indices(group, old); w = pm[gi] / pm[gi].sum()
            effective = correction[gi].mean(0).expand(16, 167)
            block_error = max(block_error, relative(w @ effective, w @ correction[gi],
                                                   'PAD1 MARG preserved source-block correction mean'))
        members = dict(format='PAD1-expanded-MARG-recipient-donor-view-v1',
            C_original_rows=crows, recipient=_indices(source_recipient, old),
            donor=_indices(source_donor, old), view=_indices(source_view, old),
            original_row=input_rows, U_row_offset=64, parent_tokens=meta.parent_token.tolist())
    else:
        donor = (torch.arange(96, device=old.device) if policy == 'ID'
                 else assign['donors'][policy].to(device=old.device))
        if policy != 'ID':
            permutation = assignment.audit(correction, assign, meta, pm, policy=policy)
        moved = correction[donor]
        x = old.clone(); x[rows.reshape(-1)] = (original_views + moved[:, None, :]).reshape(768, 167)
        y, mass, new_crows = oldy, oldmass, crows
        require(x.shape == (832, 167), 'PAD1 ID/REP/MIX original material row count')
        construction_error = relative(x[rows], original_views + moved[:, None, :],
                                      'PAD1 exact unchanged PP plus whole assigned correction')
        require(torch.equal(y, oldy) and torch.equal(mass, oldmass),
                'PAD1 ID/REP/MIX labels and every original row mass exact')
        max_within = relative(x[rows] - x[rows][:, :1], original_views - original_views[:, :1],
                              'PAD1 assignment preserves each original eight-view parent')
        block_error = 0.
        for _, part in meta.groupby(['class_id', 'protocol'], sort=True):
            ix = _indices(part.index.to_numpy(), old); w = pm[ix] / pm[ix].sum()
            block_error = max(block_error, relative(w @ moved[ix], w @ correction[ix],
                                                   'PAD1 source-block correction mean unchanged'))
        members = dict(format='PAD1-original-PP-with-parent-assignment-v1',
            original_members=data.get('members'), parent_tokens=meta.parent_token.tolist(),
            row_index=rows, C_original_rows=crows, donor=donor)
    require(bool(torch.isfinite(x).all()) and torch.equal(x[new_crows], old[crows])
            and torch.equal(y[new_crows], oldy[crows]) and torch.equal(mass[new_crows], oldmass[crows]),
            'PAD1 C features, labels and masses exactly original')
    total_error, class_error = _mass_checks(y, mass)
    mean_error = 0.
    for label in range(6):
        before, after = oldy == label, y == label
        mean_error = max(mean_error, relative(
            (mass[after] / mass[after].sum()) @ x[after],
            (oldmass[before] / oldmass[before].sum()) @ old[before],
            'PAD1 exact original PP six class means'))
    value = fingerprint(x, y, mass, b['mu'], b['scale'], b['t'])
    audit = dict(passed=True, role_id=r['id'], arm=arm, policy=policy, head=head,
        rows=len(x), C_rows=64, U_rows=len(x) - 64, alpha=1.,
        C_exact=True, C_labels_exact=True, C_mass_exact=True, labels_from_original_recipient=True,
        total_mass_error=total_error, class_mass_error=class_error,
        mean_relative_error=mean_error, centered_correction_error=center_error,
        source_block_mean_error=block_error, within_parent_difference_error=max_within,
        construction_relative_error=construction_error,
        recipient_labels_exact=True, original_row_lineage_complete=True,
        original_PP_fingerprint=ctx['PP_fingerprint'], training_fingerprint=value,
        assignment_sha256=assign['audit']['assignment_sha256'], permutation=permutation,
        mapping_sha256=assign['audit']['policies'][policy]['mapping_sha256'] if policy not in {'ID', 'MARG'} else None,
        centering='original-source-business-forty-eight-parents', recipient_recentered=False,
        coordinate='original-post-standardized', old_delta_untouched=True,
        correction_marginal_preserved=True, no_clipping=True, no_posthoc_normalization=True,
        no_physical_projection=True, MARG_self_donor_fraction=1 / 16 if policy == 'MARG' else None,
        one_translation_per_parent=policy != 'MARG', within_parent_view_differences_preserved=True,
        complete_parent_distribution_preserved=False, H_reads=0, target_U_training_numeric_reads=0,
        material_only=True, new_fits=0)
    return dict(x=x, y=y, mass=mass, mu=b['mu'], scale=b['scale'], t=b['t'], arm=arm,
                audit=audit, training_fingerprint=value, members=members)
