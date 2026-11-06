"""MUR1 fixed pure-post reference protection on the original X/T rows only."""
from __future__ import annotations

import torch
import torch.nn.functional as F

try:
    from .weight_policy import _data, require
except ImportError:
    from weight_policy import _data, require

VERSION = 'MUR1-observed-post-reference-protect-v1'


@torch.no_grad()
def build(scope, lp_data, teacher):
    spec = _data(scope, lp_data, teacher)
    x, y = lp_data['x'], lp_data['y'];n = spec['parents'];begin = 10*n
    nu = torch.zeros(len(x), device=x.device, dtype=torch.float64)
    cells = []
    for label in range(6):
        source = torch.nonzero(y[:n] == label, as_tuple=False).flatten()
        target = torch.nonzero(y[begin:] == label, as_tuple=False).flatten()+begin
        require(len(source) == spec['sources']*spec['parents_per_source_class'], 'complete real source business support')
        is_u = label in scope['missing']
        if is_u:
            require(len(target) == 0, 'no target U values in protection')
            nu[source] = (1/6)/len(source)
        else:
            require(len(target) == (12 if spec['level'] == 'source' else 16), 'complete target C four-repeat business support')
            nu[source] = (1/18)/len(source)
            nu[target] = (1/9)/len(target)
        cells.append(dict(class_id=label, is_U=is_u, source_visits=len(source), target_visits=len(target),
                          source_mass=float(nu[source].sum()), target_mass=float(nu[target].sum()),
                          total_mass=float(nu[source].sum()+nu[target].sum())))
    mask = nu > 0
    require(int(mask.sum()) == n+spec['target_C'] and bool((nu[n:begin] == 0).all())
            and abs(float(nu.sum())-1.) < 1e-12
            and float((F.one_hot(y, 6).to(nu.dtype).T @ nu-1/6).abs().max()) < 1e-12,
            'X/T-only, mass1 and each original true class1/6')
    # The typed soft-target interface receives valid probabilities on every
    # original row.  A/N remain excluded by their exact zero protection mass.
    logits = x @ teacher['weight'].T + teacher['bias']
    logp = logits.log_softmax(1);p = logp.exp()
    require(bool(torch.isfinite(logp).all()) and bool(torch.isfinite(p).all()), 'stable finite frozen S4 log probabilities')
    require(float((p.sum(1)-1.).abs().max()) < 1e-12, 'normalized S4 probabilities on all original rows')
    reference_entropy_constant = (nu[:, None]*p*logp).sum()
    return dict(teacher_prob=p, teacher_log_prob=logp,
                protect_mass=nu, protect_mask=mask,
                reference_entropy_constant=reference_entropy_constant,
                audit=dict(passed=True, version=VERSION, scope_id=scope['id'], level=spec['level'],
                    visits=int(mask.sum()), source_visits=n, target_C_visits=spec['target_C'],
                    included_slots=['X', 'T'], excluded_slots=['A', 'N'], total_mass=float(nu.sum()),
                    class_masses=[float(nu[y == label].sum()) for label in range(6)],
                    C_source_to_target_mass_ratio=[1, 2], U_source_only=True, cells=cells,
                    teacher='same-scope frozen pure-post S4', reference_entropy_constant=float(reference_entropy_constant),
                    teacher_prob_all_rows_normalized=True, excluded_rows_protect_mass_exact_zero=True,
                    new_training=0, query_reads=0))
