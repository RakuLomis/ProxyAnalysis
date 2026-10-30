"""Synthetic-only CUDA tests. Import/compilation never fits or opens real data."""
from common import *
import context as visit_conditions
from center import fit, target, predict_latent, masses
from residual_pool import build_kernel
from sampler import generate, local_parameters
from feasible_connection import validate


def synthetic_frames():
    pre, post = [], []
    for c in range(9):
        for v in range(4):
            for j in range(2+(c+v) % 3):
                zero = (j == 0 and (c+v) % 2 == 0)
                values = [300+c*11+j*3, 220+v*13+j, 9, 8,
                          170+c*7+j, 0 if zero else 80+v*5+j,
                          5, 0 if zero else 4,
                          1 if zero else 2, 0 if zero else 2,
                          2 if zero else 4, 1 if zero else 3]
                info = dict(content_token=f'opaque-content-{c:02d}', local_visit=f'pre-{c:02d}-{v}')
                pre.append(dict(info, **dict(zip(ATOMIC, values))))
                changed = list(values)
                changed[0] += 3*(c % 3+1)
                changed[1] += 4*(v+1)
                changed[2] += 1
                changed[3] += 1
                changed[4] += 5*(c+1)
                if changed[5] > 0:
                    changed[5] += 7*(v+1)
                post.append(dict(info, **dict(zip(ATOMIC, changed))))
    a, b = pd.DataFrame(pre), pd.DataFrame(post)
    validate(tensor(a[ATOMIC].to_numpy(float)))
    validate(tensor(b[ATOMIC].to_numpy(float)))
    return a, b


def _finite_support(pool, selected):
    values, weights, blockmeans = [], [], []
    for content in selected.cpu().tolist():
        for v in range(4):
            np0 = int(pool['pre_lengths'][content, v])
            pre = pool['pre_values'][content, v, :np0]
            if pool['kind'] == 'P':
                values.append(pre)
                weights.append(torch.full((np0,), 1/(8*4*np0), device=device(), dtype=torch.float64))
                blockmeans.append((pre.mean(0), 1/(8*4)))
            else:
                for w in range(4):
                    nb = int(pool['post_lengths'][content, w])
                    post = pool['post_values'][content, w, :nb]
                    e = (post[:, None]-pre[None]).reshape(nb*np0, 12)
                    values.append(e)
                    weights.append(torch.full((len(e),), 1/(8*16*len(e)), device=device(), dtype=torch.float64))
                    blockmeans.append((e.mean(0), 1/(8*16)))
    return torch.cat(values), torch.cat(weights), blockmeans


def run():
    """Run only when explicitly called inside the parent's engineering budget."""
    configure()
    guard()
    a, b = synthetic_frames()
    result = dict(real_data_reads=0, real_models=0, synthetic_ridge_fits=30)
    conditions = visit_conditions.visit_context(a)
    first = a[a.local_visit == 'pre-00-0'].reset_index(drop=True)
    q = conditions['pre-00-0']
    expected = tensor([np.log1p(len(first)), np.log1p((first.U_up+first.U_down).sum()),
                       float((first.U_down == 0).mean())])
    require(torch.allclose(q, expected, atol=1e-14, rtol=0), 'Synthetic pre context reference')
    result['pre_context_reference'] = True
    model, fitlog = fit(a, target(a, b, 'P'))
    # This direct fit is an additional audited synthetic reference.
    result['synthetic_ridge_fits'] += 1
    require(model['coef'].shape == (14, 12) and model['input_dimensions'] == 13, '13-input center dimensions')
    z = predict_latent(model, a)
    require(z.shape == (len(a), 12), 'Raw encoded center shape')
    result['center_gradient'] = fitlog
    result['center_13_inputs'] = True
    P = build_kernel(a, b, 'P')
    require(torch.allclose(P['full_model']['coef'], model['coef'], atol=1e-10, rtol=0),
            'Batched/serial original center coefficient replay')
    require(torch.allclose(predict_latent(P['full_model'], a), z, atol=1e-10, rtol=0),
            'Batched/serial original center latent replay')
    result['batch_serial_reference'] = True
    anon = b.copy()
    anon.local_visit = anon.local_visit.map(lambda s: 'post-side-'+s)
    anon = anon.sample(frac=1, random_state=324).reset_index(drop=True)
    G = build_kernel(a, anon, 'G')
    require(all(x['held'] is None or (x['held'] not in x['train_contents'] and len(x['train_contents']) == 8)
                for x in P['audits']), 'Synthetic OOF bookkeeping')
    result['OOF_content_exclusion'] = True
    for pool in [P, G]:
        selected, localmean, localaudit = local_parameters(pool, first)
        support, mass, blocks = _finite_support(pool, selected)
        mean = (support*mass[:, None]).sum(0)
        maximum = float((mean-localmean).abs().max())
        require(abs(float(mass.sum())-1) < 1e-12 and maximum < 1e-12,
                'Enumerable anonymous/P local mass and mean')
        centered = support-localmean
        require(float((centered*mass[:, None]).sum(0).abs().max()) < 1e-12, 'Exact local expected residual zero')
        # Both I and V have this exact mixture marginal. Only V retains random
        # block means shared by distinct, conditionally independent connections.
        cross = sum(weight*torch.outer(mu-localmean, mu-localmean) for mu, weight in blocks)
        independent_cross = torch.outer((centered*mass[:, None]).sum(0),
                                         (centered*mass[:, None]).sum(0))
        require(float(independent_cross.abs().max()) < 1e-20, 'Independent mixture zero covariance')
        require(float(cross.abs().max()) > 1e-12, 'Joint donor blocks can retain visit covariance')
        result[pool['kind']+'_enumerated'] = dict(states=len(support), local_mean_error=maximum,
            mass_error=abs(float(mass.sum())-1), shared_covariance_max=float(cross.abs().max()),
            every_connection_same_I_V_marginal=True)
    pv, pvlog = generate(P, first, 'P-V', 8, 'synthetic', 'task-0')
    shuf, shlog = generate(P, first, 'P-SHUF', 8, 'synthetic', 'task-0')
    for j in range(len(first)):
        # Lexicographic rows, not per-coordinate sorting, verify whole-vector sets.
        aa = sorted(tuple(r) for r in pv[:, j].cpu().tolist())
        bb = sorted(tuple(r) for r in shuf[:, j].cpu().tolist())
        require(aa == bb, 'P-SHUF decoded full-vector finite marginal')
    replay, _ = generate(P, first, 'P-V', 8, 'synthetic', 'task-0')
    require(torch.equal(replay, pv), 'Stable random-key replay')
    one, _ = generate(P, first, 'P-V', 1, 'synthetic', 'task-0')
    one_shuffle, _ = generate(P, first, 'P-SHUF', 1, 'synthetic', 'task-0')
    require(torch.equal(one, one_shuffle), 'M=1 SHUF alias')
    independent, _ = generate(P, first, 'P-I', 8, 'synthetic', 'task-0')
    require(independent.shape == pv.shape, 'Independent output dimensions')
    gp, glog = generate(G, first, 'G-V', 8, 'synthetic', 'task-0')
    validate(gp.reshape(-1, 12))
    renamed = anon.sample(frac=1, random_state=991).reset_index(drop=True)
    renamed.local_visit = renamed.local_visit.map(lambda s: 'renamed-'+s)
    GG = build_kernel(a.sample(frac=1, random_state=992).reset_index(drop=True), renamed, 'G')
    require(torch.allclose(G['content_means'], GG['content_means'], atol=1e-10, rtol=0),
            'G content product must not depend on side-local naming/row order')
    require(torch.allclose(G['pre_values'], GG['pre_values'], atol=1e-10, rtol=0) and
            torch.equal(G['post_values'], GG['post_values']), 'G whole-side canonical arrays')
    result.update(SHUF_complete_vector_marginal=True, random_replay=True, M1_alias=True,
                  G_anonymous_ID_and_row_invariance=True, generation_CUDA64=True,
                  sampler_audit_JSON_only=True)
    # Audit must be serializable with no special Tensor encoder.
    json.dumps([pvlog, shlog, glog], allow_nan=False)
    return result


if __name__ == '__main__':
    raise RuntimeError('Synthetic tests must be called under the registered engineering budget; no standalone fit')
