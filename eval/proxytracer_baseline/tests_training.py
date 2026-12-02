"""Reproducible synthetic-only checks for B1 loss, batches and execution."""

from copy import deepcopy
from io import BytesIO

import numpy as np


def make_fixture(n=60, d=178, k=30, arm='ProxyTracer-P', recipe=None, seed=20261112):
    import torch
    from . import common as c
    recipe = c.RECIPES[0] if recipe is None else recipe
    rng = torch.Generator(device='cuda:0').manual_seed(71)
    codes = torch.arange(n, device='cuda:0') % 30
    y = codes.clone() if k == 30 else torch.where(codes < 20, codes//5, 4)
    centers = torch.randn((30, d), device='cuda:0', generator=rng)
    post = centers[codes]+.1*torch.randn((n, d), device='cuda:0', generator=rng)
    pre = .9*post+.1*torch.randn((n, d), device='cuda:0', generator=rng)
    counts = torch.bincount(y, minlength=k)
    mass = 1./(k*counts[y].float())
    return dict(uid=f'synthetic-{n}-{d}-{k}-{arm}-{seed}', arm=arm, seed=seed,
                lr=recipe['lr'], gamma=recipe['gamma'], classes=k,
                xpost=post, xaux=post if arm in ('Post-SUP', 'Post-PT') else pre,
                y=y, mass=mass, pre_mass=torch.full((n,), 1/n, device='cuda:0'),
                content_codes=codes, donor_index=(torch.arange(n, device='cuda:0')+30)%n
                if arm == 'ProxyTracer-G' else torch.arange(n, device='cuda:0'))


def _losses(torch):
    from . import network
    rng = np.random.default_rng(7)
    q0, k0 = rng.normal(size=(4, 64)), rng.normal(size=(4, 64))
    mass = np.array([.1, .2, .3, .4])
    codes = np.array([0, 0, 1, 2])
    qh, kh = q0/np.linalg.norm(q0, axis=1)[:, None], k0/np.linalg.norm(k0, axis=1)[:, None]
    sim = qh@kh.T/.2
    allowed = (codes[:, None] != codes[None, :]) | np.eye(4, dtype=bool)
    sr = np.where(allowed, sim, -np.inf)
    er = np.exp(sr-sr.max(1, keepdims=True)); pr = er/er.sum(1, keepdims=True)
    ec = np.exp(sr-sr.max(0, keepdims=True)); pc = ec/ec.sum(0, keepdims=True)
    expected = -.5*np.sum(mass*(np.log(pr.diagonal())+np.log(pc.diagonal())))
    gs = .5*(mass[:, None]*pr+mass[None, :]*pc)-np.diag(mass)
    gq, gk = gs@kh/.2, gs.T@qh/.2
    gq = (gq-qh*(gq*qh).sum(1)[:, None])/np.linalg.norm(q0, axis=1)[:, None]
    gk = (gk-kh*(gk*kh).sum(1)[:, None])/np.linalg.norm(k0, axis=1)[:, None]
    q = torch.tensor(q0[None], dtype=torch.float32, device='cuda:0', requires_grad=True)
    k = torch.tensor(k0[None], dtype=torch.float32, device='cuda:0', requires_grad=True)
    actual = network.contrastive_loss(q, k, torch.tensor(codes[None], device='cuda:0'),
                                     torch.tensor(mass[None], device='cuda:0', dtype=torch.float32))
    aq, ak = torch.autograd.grad(actual.sum(), (q, k))
    network.require(abs(float(actual)-expected) < 1e-5 and
                    np.allclose(aq.detach().cpu().numpy()[0], gq, atol=1e-4, rtol=1e-4) and
                    np.allclose(ak.detach().cpu().numpy()[0], gk, atol=1e-4, rtol=1e-4),
                    'independent analytic normalized contrastive loss and derivative')
    logits = torch.tensor(rng.normal(size=(1, 4, 5)), device='cuda:0', dtype=torch.float32, requires_grad=True)
    labels = torch.tensor([[0, 1, 3, 4]], device='cuda:0')
    m = torch.tensor(mass[None], device='cuda:0', dtype=torch.float32)
    loss = network.supervised_loss(logits, labels, m)
    grad, = torch.autograd.grad(loss.sum(), logits)
    p = logits.detach().double().softmax(-1)
    expected_g = (p-torch.nn.functional.one_hot(labels, 5))*m[..., None]
    expected_loss = -sum(m[0, i].double()*p[0, i, labels[0, i]].log() for i in range(4))
    network.require(abs(float(loss)-float(expected_loss)) < 1e-5 and
                    torch.allclose(grad.double(), expected_g, atol=1e-5, rtol=1e-5), 'independent weighted CE')
    return dict(passed=True, analytic_contrast=True, analytic_CE=True, same_URL_mask=True)


def run():
    from eval.pcst_connection_crps_audit.runtime import numeric_runtime
    torch, runtime = numeric_runtime()
    from . import common as c, network, trainer
    loss = _losses(torch)
    fixtures = [make_fixture(d=6, k=5, arm=arm) for arm in network.ARMS]
    schedules = []
    for n in (60, 90, 240, 360):
        j = make_fixture(n=n, d=6, k=5)
        index = trainer.balanced_schedule(j['content_codes'], 83, 1200)
        counts = torch.bincount(index.flatten(), minlength=n)
        c.require(torch.equal(counts, torch.full_like(counts, 1200*30//n))
                  and all(torch.unique(j['content_codes'][r]).numel() == 30 for r in index), 'balanced schedule')
        class_mass = (torch.nn.functional.one_hot(j['y'][index], 5).float()*
                      (j['mass'][index]*(n/30))[..., None]).sum(1)
        c.require((class_mass-.2).abs().max() < 2e-6, 'same per-minibatch weighted objective')
        schedules.append(dict(rows=n, epochs=1200//(n//30), each_visit=int(counts[0])))
    initial = network.initial_state(73, 6, 5)
    state = {name: value[None].requires_grad_() for name, value in initial.items()}
    j = fixtures[0]
    initial_loss = network.supervised_loss(network.logits_batched(state, j['xpost'][None]),
                                          j['y'][None], j['mass'][None])
    gp, gh = torch.autograd.grad(initial_loss.sum(), (state['post_w1'], state['head_z']))
    c.require(gp.abs().max() > 0 and gh.abs().max() > 0 and initial['head_z'].abs().sum() > 0,
              'post encoder receives task gradient at first update')
    norm_input = torch.tensor([[[6., 8.]], [[.006, .008]]], device='cuda:0')
    clipped, norm = trainer.clip_by_model([norm_input])
    c.require(torch.allclose(clipped[0][0, 0], norm.new_tensor([3., 4.]), atol=1e-6, rtol=1e-6)
              and torch.equal(clipped[0][1], norm_input[1]), 'independent gradient clipping')
    eager = trainer.fit_jobs(fixtures, execution='eager', guard=c.guard, steps=24)
    records = []
    for job, base in zip(fixtures, eager, strict=True):
        single = trainer.fit_jobs([job], execution='eager', guard=c.guard, steps=24)[0]
        graph = trainer.fit_jobs([job], execution='graph', guard=c.guard, steps=24)[0]
        p_err = max(float((base['state'][key]-single['state'][key]).abs().max()) for key in base['state'])
        g_err = max(float((single['state'][key]-graph['state'][key]).abs().max()) for key in base['state'])
        a, b = network.predict(single['state'], job['xpost']), network.predict(graph['state'], job['xpost'])
        c.require(p_err <= 5e-5 and g_err <= 5e-5 and torch.allclose(a, b, atol=1e-4, rtol=1e-4),
                  'short independent batch and graph replay')
        buffer = BytesIO()
        torch.save(graph['state'], buffer); buffer.seek(0)
        loaded = torch.load(buffer, map_location='cuda:0', weights_only=True)
        c.require(torch.equal(network.predict(loaded, job['xpost']), b), 'serialized post-only logits')
        records.append(dict(arm=job['arm'], batch_error=p_err, graph_error=g_err,
                            snapshots=sorted(graph['snapshots']), passed=True))
    bad = deepcopy(fixtures[2]); bad['arm'] = 'Post-PT'
    rejected = False
    try:
        trainer.fit_jobs([bad], execution='eager', steps=24)
    except ValueError:
        rejected = True
    c.require(rejected, 'post-only trainer rejects paired input values')
    return dict(passed=True, synthetic_only=True, runtime=runtime, losses=loss,
                balanced_schedules=schedules, first_step_gradient=True, independent_clipping=True,
                short_replays=records, pure_post_pre_input_rejected=True,
                production_full_trajectory_qualified=False, real_source_reads=0)


if __name__ == '__main__':
    print(run())
