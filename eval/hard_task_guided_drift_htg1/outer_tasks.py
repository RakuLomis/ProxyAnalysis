"""Prepare actual target C generators, independent C4 physical scores and H heads."""

import time

import torch

from eval.paired_conditional_spectral_transport_pcst1 import pilot, post_features as pf, spectrum
from eval.pcst_connection_crps_audit.diagnostics import crps_terms

from . import data, material, outer_data, pilot_tasks


c = data.c
TRAINED_ARMS = ('Phys-P', 'Task-P', 'Phys-Perm', 'Task-Perm', 'K00-M24')


def _eta(policy, key, tensor):
    values = tensor.new_tensor(policy[key])
    c.require(values.shape == (8,) and torch.isfinite(values).all(), 'HTG1 exact finite frozen policy parameters')
    return values


def _physical(role, spec, reader, math, home, attempt, policies, cache):
    start = time.perf_counter()
    rid = role['id']
    fitted, pair, train_post, new_fits = pilot_tasks._load_pair(role, spec, reader, math, attempt, cache)
    codec = math.modules['codec']
    held_pre = reader.target_pre(role, spec['held'])
    pre = pf.grouped(held_pre, codec)
    source_scale = material.fit_descriptor_scale(material.truth_descriptors(train_post))
    feature_scale = material.fit_feature_scale(material.truth_views(train_post, math))
    raw_scale = train_post.values.std(0, unbiased=False)
    raw_scale = torch.where(raw_scale <= 1e-12, 1., raw_scale)
    samples, proofs = {}, {}
    for arm, model in fitted.items():
        bank = material.make_bank(model, pre, math, pf._seed(rid, 'HTG1-physical-C4-state-bank'), guard=c.guard)
        features = material.gate_features(bank, source_scale)
        for name, key in (('Phys', 'physical_eta'), ('Task', 'task_eta')):
            probabilities = material.gate_probabilities(bank.base_probabilities, features, _eta(policies[arm], key, features))
            hard, views, states, audit = material.sample_mixture(model, pre, math, probabilities,
                pf._seed(rid, 'HTG1-physical-C4-independent-M64'), guard=c.guard)
            name = name+'-'+arm
            proofs[name] = pilot._tensor_hash(hard, views, states, probabilities)
            samples[name] = hard, views, states, probabilities, audit
    forecast_path = home/'physical-hard-forecasts.pt'
    committed = pilot._write_tensor(forecast_path, {arm: dict(zip(
        ('atoms', 'views', 'states', 'probabilities'), values[:4])) for arm, values in samples.items()})
    restored = torch.load(c.checked(forecast_path, committed['sha256'], 'HTG1 hard forecasts readback'),
                          map_location='cuda:0', weights_only=True)
    c.require(all(proofs[arm] == pilot._tensor_hash(
        *(values[key] for key in ('atoms', 'views', 'states', 'probabilities')))
        for arm, values in restored.items()) and set(restored) == set(proofs), 'HTG1 C4 payload exact readback')
    del restored
    proof = dict(passed=True, role_id=rid, train=spec['train'], held=spec['held'], policy_seal=reader.policy_seal,
                 forecast_sha256=proofs, truth_decoded=False, pre_sha256=pilot._tensor_hash(pre.values),
                 fit=pair, payload=committed, raw_scale_sha256=pilot._tensor_hash(raw_scale, feature_scale))
    proof_path, seal = home/'physical-forecast.json', home/'physical-forecast-complete.json'
    c.immutable(proof_path, proof)
    c.seal(seal, [proof_path, forecast_path, c.ROOT/pair['path']], experiment='HTG1',
           stage='HTG1-outer-physical-forecast',
           role_id=rid, truth_decoded=False)
    marker = c.descriptor(seal)
    truth = pf.grouped(reader.held_post(role, spec['held'], marker, held_pre), codec)
    c.require(truth.keys == pre.keys and torch.equal(truth.parent, pre.parent), 'HTG1 true C4 scope and pair order')
    truth_views = material.truth_views(truth, math)
    masses = spectrum.hierarchy(truth.parent, truth.parent_content)
    rows = {}
    for arm, (hard, views, states, probabilities, audit) in samples.items():
        c.guard()
        c.require(proofs[arm] == pilot._tensor_hash(hard, views, states, probabilities), 'HTG1 exact pre-truth draw bank')
        raw, *_ = crps_terms(hard, truth.values)
        by_axis = masses.connection_mass @ raw
        z = views/feature_scale
        t = truth_views/feature_scale
        total = sum(((z[..., a:b]-t[:, None, a:b]).norm(dim=-1).mean(1) - .5*torch.cdist(
            z[..., a:b], z[..., a:b], compute_mode='donot_use_mm_for_euclid_dist').mean((1, 2))) / (b-a)**.5
            for a, b in ((0, 96), (96, 107), (107, 167))) / 3
        rows[arm] = dict(raw_CRPS=dict(zip(pf.ATOMIC, by_axis.tolist())),
                         standardized_CRPS=dict(zip(pf.ATOMIC, (by_axis/raw_scale).tolist())),
                         access_energy=float(masses.visit_mass @ total),
                         max_atom=dict(zip(pf.ATOMIC, hard.amax(dim=(0, 1)).tolist())), generation=audit)
    out = home/'physical-scores.json'
    c.immutable(out, dict(passed=True, role_id=rid, fitted_kernels=new_fits, truth_visits=len(truth.keys),
                         forecast=marker, arms=rows, seconds=time.perf_counter()-start))
    return out


def _endpoint(role, arm, risk, mass, math, home):
    inputs = dict(x=risk.x, y=risk.y, mass=mass, mu=risk.mu, scale=risk.scale,
                  features=risk.x.new_empty((len(risk.x), 0)),
                  risk_fingerprint=pilot._tensor_hash(risk.x, risk.y, mass, risk.mu, risk.scale))
    out = pilot._fit_endpoint(role, arm, inputs, math.head, home/'heads')
    audit = out['audit']
    c.require(audit['accepted'] and audit['row_count'] == 7552 and audit['dimensions'] == 167
              and audit['max_gradient'] <= 1e-5 and audit['objective_replay_error'] < 1e-10
              and audit['gradient_replay_error'] < 1e-10 and audit['lambda_x'] == .0025
              and not audit['bias_regularized'], 'HTG1 original outer numerical endpoint gates')
    return dict(out, role_id=role['id'])


def _sealed_path(descriptor, purpose):
    c.require(isinstance(descriptor, dict) and set(descriptor) == {'path', 'sha256'},
              'HTG1 canonical role-seal member descriptor')
    path = c.ROOT/c.canonical(descriptor['path'])
    c.checked(path, descriptor['sha256'], purpose)
    return path


def seal_role(home, payload, record, *, recovered_from=None):
    """Seal the same checked role record for a fresh or recovered endpoint."""
    rid = payload['role_id']
    endpoints = payload['endpoints']
    c.require(payload['passed'] is True and payload['actual_H_reads'] == 0
              and [row['arm'] for row in endpoints] == list(TRAINED_ARMS)
              and all(row['role_id'] == rid for row in endpoints)
              and c.fs(record).read_bytes() == c.data_bytes(payload), 'HTG1 exact registered role and record readback')
    files = [record, _sealed_path(payload['full_pair'], 'HTG1 role C16 pair receipt')]
    files.extend(_sealed_path(row['complete'], 'HTG1 role head receipt') for row in endpoints)
    if payload['physical'] is not None:
        physical = _sealed_path(payload['physical'], 'HTG1 role C4 physical score')
        score = c.read(physical)
        c.require(score['role_id'] == rid and score['passed'] is True,
                  'HTG1 physical score belongs to the sealed role')
        files.extend([physical, _sealed_path(score['forecast'], 'HTG1 role C4 forecast receipt')])
    if recovered_from is not None:
        files.append(_sealed_path(recovered_from, 'HTG1 role recovery provenance'))
    mark = home/'complete.json'
    c.seal(mark, files, experiment='HTG1', stage='HTG1-outer-role-complete', role_id=rid, actual_H_reads=0,
           **({} if recovered_from is None else {'recovered_from': recovered_from}))
    c.verify_receipt(mark)
    return dict(payload, complete=c.descriptor(mark))


def train_role(role, specs, reader, math, attempt, policies):
    rid = role['id']
    home = attempt/'roles'/c.digest(rid)[:20]
    c.require(not c.fs(home).exists(), 'HTG1 fresh outer role destination')
    c.ensure_directory(home)
    start = time.perf_counter()
    cache = {}
    physical = _physical(role, specs['C12'], reader, math, home, attempt, policies, cache) if 'C12' in specs else None
    physical_done = time.perf_counter()
    fitted, pair, _, new_fits = pilot_tasks._load_pair(role, specs['C16'], reader, math, attempt, cache)
    after_fit = time.perf_counter()
    atomic = reader.source_atomic(role)
    source_pre = reader.package(role, 'source-pre')
    source_post = reader.package(role, 'source-post')
    c_post = reader.package(role, 'C-post')
    base = reader.baseline(role, source_post, c_post)
    codec = math.modules['codec']
    source = pf.grouped(atomic, codec)
    descriptor_scale = material.fit_descriptor_scale(pilot_tasks._real_descriptors(torch.cat((
        data.raw_z(source_post), data.raw_z(c_post)))))
    risks, audits = {}, {}
    for arm, model in fitted.items():
        bank = material.make_bank(model, source, math, pf._seed(rid, 'HTG1-M24-training'), guard=c.guard)
        risk, order = outer_data.risk(role, base, source_pre, bank.keys, bank.views)
        features = material.gate_features(bank, descriptor_scale)
        for prefix, key in (('Phys', 'physical_eta'), ('Task', 'task_eta')):
            name = prefix+'-'+arm
            probabilities = material.gate_probabilities(bank.base_probabilities, features, _eta(policies[arm], key, features))
            risks[name] = risk, risk.weights(probabilities[order])
            audits[name] = dict(state_mass=probabilities.mean(0).tolist(), bank=bank.audit)
    # Same CC1 center/residual code and same training random stream as L-P-4;
    # requesting 24 draws retains the existing first 8 seeds and adds 16.
    kpre, kpost = reader.target_atomic(role, contents=specs['C16']['train'])
    pool = math.modules['residual_pool'].build_kernel(kpre, kpost, 'P')
    legacy, laudit = math.modules['sampler'].generate(pool, atomic, 'CC-P-V', 24, 'classification-train', rid)
    views = torch.stack([math.modules['gpu_representation'].summarize_views(legacy[:, ids])[0]
                         for ids in source.groups]).reshape(288, 3, 8, 167)
    legacy_risk, _ = outer_data.risk(role, base, source_pre, source.keys, views)
    risks['K00-M24'] = legacy_risk, legacy_risk.weights(views.new_full((288, 3), 1/3))
    audits['K00-M24'] = dict(views=24, residual_scope=laudit['pool_sha256'],
                             first_eight_seed_rule='registered CC1 view seeds 0 through 7')
    before_fit = time.perf_counter()
    endpoints = [_endpoint(role, arm, *risks[arm], math, home) for arm in TRAINED_ARMS]
    torch.cuda.synchronize()
    payload = dict(passed=True, role_id=rid, endpoints=endpoints, full_pair=pair, generation=audits,
                   new_C16_fits=new_fits, K00_residual_loco_fits=len(pool['audits'])-1,
                   physical=c.descriptor(physical) if physical is not None else None,
                   actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0,
                   timings=dict(physical=physical_done-start, C16=after_fit-physical_done,
                                material=before_fit-after_fit, heads=time.perf_counter()-before_fit))
    record = home/'record.json'
    c.immutable(record, payload)
    return seal_role(home, payload, record)
