"""Prepare and validate one HTG1 META role with its fixed held-C panel."""

from dataclasses import fields
import time

import torch

from eval.paired_conditional_spectral_transport_pcst1 import legacy_support, pilot, post_features as pf, risk_adapter
from eval.pcst_connection_crps_audit import replay
from eval.pcst_hard_output_alignment import full_train_dispatch as dispatch, full_upstream as original_upstream
from eval.pcst_hard_output_alignment.pilot import fit_pair

from . import data, feedback, material


c = data.c


def _real_descriptors(x):
    totals = x[..., 96:106].expm1()
    unique = totals[..., 2:4].sum(-1)
    c.require((unique > 0).all(), 'HTG1 valid descriptor scale from real post')
    return torch.stack((unique.log1p(), totals[..., 3]/unique, totals[..., 4:6].sum(-1).log1p(),
                        totals[..., 9].log1p()), dim=-1)


def _load_pair(role, spec, reader, math, attempt, cache):
    from eval.paired_conditional_spectral_transport_pcst1 import transport

    kind = spec['scope']['phase']
    a, b = reader.target_atomic(role, contents=spec['train'])
    codec = math.modules['codec']
    pre, encoded = pf.paired(a, b, codec)
    post = pf.grouped(b, codec)
    scope = dict(target=role['target'], contents=spec['train'], phase=kind)
    c.require(scope == spec['scope'], 'HTG1 exact frozen scope definition')
    key = replay._training_key(scope, pre, encoded)
    c.require(key == spec['key'] or (spec['key'] is None and spec['fits'] is None),
              'HTG1 C kernel input matches archived ordered atoms and scope')
    c.require(pre.keys == post.keys and torch.equal(pre.parent, post.parent)
              and torch.equal(pre.parent_content, post.parent_content) and torch.equal(encoded, post.encoded),
              'HTG1 exact legal pair order')
    fitted = 0
    if key not in cache:
        if spec['fits'] is None:
            models, fits, desc = fit_pair(attempt/'generators'/key, key, scope, pre, post, codec)
            fitted = len(fits)
        elif kind == 'full-C':
            models, desc = dispatch._restore(spec['fits'], spec['seal'])
        else:
            models, desc = original_upstream._reuse_pair(spec['fits'], scope, key, transport)
        c.require(spec['seal'] is None or spec['seal'] == desc, 'HTG1 exact historical pair producer')
        cache[key] = models, desc
    return (*cache[key], post, fitted)


def holdout_scope(role, spec):
    if spec['forecast'] is not None:
        return spec['forecast']
    return dict(role=role, split=dict(scheme=spec['scope']['phase'], slot=0,
                                    train=spec['train'], held=spec['held']))


def prepare_role(role, specs, reader, math, attempt, inventory, cache, original_scope):
    """Commit full-C training views and a separate C9 forecast before any held post."""
    start = time.perf_counter()
    rid = role['id']
    home = attempt/'roles'/c.digest(rid)[:20]
    c.require(not c.fs(home).exists(), 'HTG1 fresh role namespace')
    c.ensure_directory(home)
    atomic = reader.source_atomic(role)
    source_pre = reader.package(role, 'source-pre')
    source_post = reader.package(role, 'source-post')
    target_post = reader.package(role, 'C-post')
    c.require(role['is_historical_direction'], 'HTG1 original 120 META roles only')
    frozen = legacy_support.old_baseline(inventory, role, math)
    base, source_pre = risk_adapter._historical(role, source_post, target_post, source_pre, frozen, False)
    codec = math.modules['codec']
    source = pf.grouped(atomic, codec)
    full, full_desc, _, nfull = _load_pair(role, specs['C12'], reader, math, attempt, cache)
    fit9, c9_desc, c9_train_post, nc9 = _load_pair(role, specs['C9'], reader, math, attempt, cache)
    loaded = time.perf_counter()

    descriptor_scale = material.fit_descriptor_scale(_real_descriptors(torch.cat((data.raw_z(source_post),
                                                                                  data.raw_z(target_post)))))
    risks, gates, hashes = {}, {}, {}
    seed = pf._seed(rid, 'HTG1-M24-training')
    for arm in data.SHORT:
        c.guard()
        bank = material.make_bank(full[arm], source, math, seed)
        rk, order = data.risk(role, base, source_pre, bank.keys, bank.views)
        risks[arm] = rk
        gates[arm] = (bank.base_probabilities[order], material.gate_features(bank, descriptor_scale)[order])
        hashes[arm] = pilot._tensor_hash(rk.x, rk.y, rk.parent_mass, *gates[arm])

    scope = holdout_scope(role, specs['C9'])
    if original_scope is not None:
        c.require(scope == original_scope, 'HTG1 exact original MIX scope')
        _, split, committed, _ = replay._scope_inputs(original_scope)
    else:
        c.require(specs['C9']['forecast'] is None, 'HTG1 no alternate path for a registered historical split')
        split = scope['split']
    c.require(role == scope['role'] and specs['C9']['train'] == split['train']
              and specs['C9']['held'] == split['held'], 'HTG1 exact registered C9 and C3 members')
    held_pre_frame = reader.target_pre(role, split['held'])
    held_pre = pf.grouped(held_pre_frame, codec)
    train_post = material.truth_views(c9_train_post, math)
    physical_scale = material.fit_feature_scale(train_post)
    held_descriptor_scale = material.fit_descriptor_scale(_real_descriptors(train_post))
    held_banks = {arm: material.make_bank(fit9[arm], held_pre, math, pf._seed(rid, 'HTG1-M24-C9-held'))
                  for arm in data.SHORT}
    forecasts = {arm: pilot._tensor_hash(b.views, b.base_probabilities, b.descriptors)
                 for arm, b in held_banks.items()}
    held_gate_hash = {arm: pilot._tensor_hash(material.gate_features(b, held_descriptor_scale))
                      for arm, b in held_banks.items()}
    proof = dict(passed=True, role_id=rid, split=split, truth_decoded=False, forecast_sha256=forecasts,
                 physical_gate_sha256=held_gate_hash, full_pair=full_desc, C9_pair=c9_desc,
                 hard_training_sha256=hashes)
    proof_path, receipt = home/'physical-forecast.json', home/'physical-forecast-complete.json'
    c.immutable(proof_path, proof)
    c.seal(receipt, [proof_path, c.ROOT/c9_desc['path']], role_id=rid, truth_decoded=False)
    pred_mark = c.descriptor(receipt)
    frozen_at = time.perf_counter()
    if original_scope is not None:
        truth_frame = replay._held_post(reader, role, split, held_pre_frame, committed, pred_mark, proof)
    else:
        from .held_c import read_source_c3

        truth_frame = read_source_c3(reader, role, specs['C9'], held_pre_frame, pred_mark)
    truth = pf.grouped(truth_frame, codec)
    c.require(truth.keys == held_pre.keys and torch.equal(truth.parent, held_pre.parent),
              'HTG1 held-C parent/connection identity for aggregate physical score')
    ztruth = material.truth_views(truth, math)
    terms, physical_gates = {}, {}
    for arm in data.SHORT:
        bank = held_banks[arm]
        c.require(forecasts[arm] == pilot._tensor_hash(bank.views, bank.base_probabilities, bank.descriptors),
                  'HTG1 score the committed exact hard forecast')
        terms[arm] = material.physical_terms(bank, ztruth, physical_scale)
        physical_gates[arm] = bank.base_probabilities, material.gate_features(bank, held_descriptor_scale)
        c.require(held_gate_hash[arm] == pilot._tensor_hash(physical_gates[arm][1]),
                  'HTG1 identical sealed held-C gate features')

    payload = {'risk': {arm: {f.name: getattr(risks[arm], f.name) for f in fields(data.ClassifierRisk)}
                        for arm in data.SHORT}, 'gate': gates, 'physical_gate': physical_gates,
               'physical_terms': {arm: {f.name: getattr(terms[arm], f.name) for f in fields(terms[arm])}
                                  for arm in data.SHORT}}
    bank_desc = pilot._write_tensor(home/'hard-risk.pt', payload)
    prep = home/'prepare.json'
    c.immutable(prep, dict(passed=True, role_id=rid, training_sha256=hashes, physical_forecast=pred_mark,
                           material=bank_desc, C12=full_desc, C9=c9_desc, new_kernels=nfull+nc9,
                           timing=dict(read_and_restore=loaded-start, material_forecast=frozen_at-loaded,
                                       physical_score_and_cache=time.perf_counter()-frozen_at)))
    prepared = home/'prepared-complete.json'
    c.seal(prepared, [prep, c.ROOT/bank_desc['path'], receipt, c.ROOT/full_desc['path']],
           stage='role-prepared', role_id=rid, META_reads=0)
    c.verify_receipt(prepared)
    reader.clear_cache()
    return dict(risks=risks, gates=gates, physical_terms=terms, physical_gates=physical_gates,
                prepared=c.descriptor(prepared), home=home, meta=c.read(prep))


def restore_prepared(role, prepared):
    """Read the same role-local hard bank and prove its risk and scope binding."""
    home = (c.ROOT/c.canonical(prepared['path'])).parent
    marker = data._read(prepared, 'HTG1 approved reusable prepared role')
    c.require(marker['passed'] and marker['stage'] == 'role-prepared'
              and marker['role_id'] == role['id'] and marker['META_reads'] == 0, 'HTG1 exact reusable role scope')
    c.verify_receipt(home/'prepared-complete.json')
    meta = c.bound(marker, home/'prepare.json', 'HTG1 exact reusable hard-risk descriptor')
    desc = meta['material']
    c.require(marker['files'].get(desc['path']) == desc['sha256'], 'HTG1 exact sealed bank bytes')
    path = c.checked(c.ROOT/c.canonical(desc['path']), desc['sha256'], 'HTG1 certified hard-risk tensor')
    cache = torch.load(path, weights_only=True, map_location='cuda:0')
    risks = {arm: data.ClassifierRisk(**cache['risk'][arm]) for arm in data.SHORT}
    for arm, rk in risks.items():
        c.require(pilot._tensor_hash(rk.x, rk.y, rk.parent_mass, *cache['gate'][arm]) == meta['training_sha256'][arm],
                  'HTG1 exact reused features, identities and probabilities')
    return dict(risks=risks, gates=cache['gate'], physical_gates=cache['physical_gate'],
                physical_terms={arm: material.EnergyTerms(**cache['physical_terms'][arm]) for arm in data.SHORT},
                prepared=prepared, home=home, meta=meta)


def task_risk(preparation, query, arm):
    rk = preparation['risks'][arm]
    baseline, features = preparation['gates'][arm]
    query = rk.normalize_query(query)

    def weights(eta):
        return rk.weights(material.gate_probabilities(baseline, features, eta))

    return feedback.RoleRisk(rk.x, rk.y, weights, query['x'], query['y'], query['mass'])


def check_role(role, preparation, entries, math):
    """Validate actual-source task gradients at two frozen gate points, on CUDA64."""
    start = time.perf_counter()
    query = data.read_meta(role, entries, preparation['prepared'])
    at_zero = torch.zeros(8, dtype=torch.float64, device='cuda:0')
    alternate = torch.tensor([.12, -.12]*4, dtype=at_zero.dtype, device=at_zero.device)
    direction = torch.tensor([1., 2., 1., -2., 2., 1., -2., 1.], dtype=at_zero.dtype, device=at_zero.device)
    direction = direction/direction.norm()
    results = {}
    for arm in data.SHORT:
        scoped = task_risk(preparation, query, arm)
        rk = preparation['risks'][arm]
        p0, feature = preparation['gates'][arm]
        c.require(torch.equal(material.gate_probabilities(p0, feature, at_zero), p0),
                  'HTG1 identical original probabilities on the same hard bank')
        mass = scoped.mass_fn(alternate)
        new_mass = mass[288:3744].reshape(144, -1).sum(-1)
        class_mass = torch.nn.functional.one_hot(rk.y, 6).to(mass.dtype).T @ mass
        c.require((new_mass-rk.parent_mass).abs().max() <= 1e-14 and
                  (class_mass-1/6).abs().max() <= 1e-12,
                  'HTG1 actual parent and class masses exact to numerical tolerance')
        steps, physical = [], []
        for index, point in enumerate((at_zero, alternate)):
            c.guard()
            start_check = time.perf_counter()
            check = feedback.finite_difference(scoped, point, direction, math.head, guard=c.guard)
            if not check['passed']:
                c.immutable(preparation['home']/f'failed-difference-{arm}-{index}.json', check)
                raise RuntimeError(f'HTG1 full-refit difference mismatch for {arm} point {index}')
            steps.append(dict(check, wall_seconds=time.perf_counter()-start_check))
            p, f = preparation['physical_gates'][arm]
            physical.append(float(material.physical_score(preparation['physical_terms'][arm],
                                                          material.gate_probabilities(p, f, point))))
        results[arm] = dict(differences=steps, physical_score=physical, max_gate_probability_shift=
                           float((p0-material.gate_probabilities(p0, feature, alternate)).abs().max()))
    out = preparation['home']/'pilot-checks.json'
    row = dict(passed=True, role_id=role['id'], arms=results, preparation=preparation['prepared'],
               numerical_seconds=time.perf_counter()-start)
    c.immutable(out, row)
    mark = preparation['home']/'complete.json'
    c.seal(mark, [out, c.ROOT/preparation['prepared']['path']], role_id=role['id'], actual_H_reads=0,
           query_pre_reads=0, target_U_training_numeric_reads=0)
    c.verify_receipt(mark)
    return dict(row, complete=c.descriptor(mark))
