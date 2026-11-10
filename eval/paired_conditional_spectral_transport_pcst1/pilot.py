"""PCST1 metadata preparation and fixed36 CUDA pilot with closed evaluation."""
import argparse
from collections import defaultdict
from datetime import datetime
from io import BytesIO
from pathlib import Path
import hashlib
import json
import os
import re
import sys
import time
import traceback

from . import common as c, legacy_support


ARMS = ('S-167', 'K00-167', 'PCST-P-167', 'PCST-Perm-167',
        'S-215', 'K00-215', 'PCST-P-215', 'PCST-Perm-215')
PROHIBITED = dict(H=False, H_pre=False, query_pre=False, query_post=False,
                  query_labels=False, target_U_training_numeric=False, held_C_post_probe=False)
REFERENCES = {'S-167': 'S', 'K00-167': 'K00P'}
SOLVER = dict(regularization=.0025, t=4, bias_penalty=False)
P0 = c.OUT / 'preparation/p0-01'


def inventory_and_contract():
    from . import materials
    inventory, material_cert = materials.certify(c)
    index, legacy_cert = legacy_support.certify(inventory)
    roles = sorted(inventory['pilot_roles'], key=lambda r: (not r['is_historical_direction'], r['id']))
    c.require(len(inventory['roles']) == 360 and len(roles) == 36
              and sum(r['is_historical_direction'] for r in roles) == 12
              and all(r['outer'] == 0 and r['inner_index'] == 1 for r in roles),
              'fixed36 (12 historical + 24 rotations)')
    unique = lambda rows: len({(r['target'], tuple(sorted(r['C_contents']))) for r in rows})
    probe_roles = [next(r for r in roles if r['target'] == t)
                   for t in sorted({r['target'] for r in roles})]
    contract = dict(passed=True, experiment='PCST1', stage='fixed36-pilot',
                    prohibited=PROHIBITED, role_ids=[r['id'] for r in roles],
                    probe_role_ids=[r['id'] for r in probe_roles],
                    hard_seconds=c.HARD, reserve_seconds=c.RESERVE,
                    all_matrix_roles=360, full_authorized=False, arms=ARMS,
                    complete_C_scopes=unique(inventory['roles']), pilot_C_scopes=unique(roles),
                    fit=dict(seed=20261106, states=3, width=32, lr=.002, updates=400,
                             loss_weight=[.25]*4, explicit_l2=.0001, optimizer_decay=0.),
                    frequencies=dict(train_seed=20261106, evaluation_seed=20261107, pairs=24),
                    generated=dict(M8=8, upstream_M64=64, total_generated_mass=1/30),
                    plan=c.descriptor(c.PLAN), solver=SOLVER)
    return inventory, roles, index, contract, material_cert, legacy_cert


def prepare():
    clock = c.Clock(P0)
    c.fs(P0).mkdir(parents=True, exist_ok=False)
    try:
        start = time.perf_counter()
        inventory, roles, _, contract, materials, legacy = inventory_and_contract()
        cert = P0 / 'inventory.json'
        scopes = P0 / 'scope-registry.json'
        policy = P0 / 'contract.json'
        c.immutable(cert, dict(passed=True, materials=materials, legacy=legacy,
                              metadata_only=True, runtime_s=time.perf_counter()-start))
        c.immutable(scopes, dict(passed=True, pilot_roles=roles, complete_matrix=inventory['roles']))
        c.immutable(policy, contract)
        access = P0 / 'access-log.snapshot.jsonl'
        clock.snapshot_log(access)
        complete = P0 / 'complete.json'
        c.seal(complete, [cert, scopes, policy, access], experiment='PCST1', phase='P0',
               no_numeric_decodes=True, activity_seconds=clock.activity())
        c.verify_receipt(complete)
        c.progress('P0-complete', pilot_roles=36, unique_C_scopes=contract['complete_C_scopes'],
                   activity_seconds=clock.activity(), complete=c.descriptor(complete))
    except BaseException as exc:
        clock.closing = True
        write_stop(clock, 'P0', [], exc)
        raise


def _write_tensor(path, state):
    import torch
    c.require(not c.fs(path).exists(), 'new numerical files are immutable')
    payload = BytesIO()
    torch.save(state, payload)
    c.atomic(path, payload.getvalue())
    return c.descriptor(path)


def _fit_endpoint(role, arm, data, head, home):
    import torch
    c.guard()
    start = time.perf_counter()
    state, optimization = head.fit(data['x'], data['y'], data['mass'], data['features'],
                                   .0025, guard=c.guard)
    audit = head.audit(state, data['x'], data['y'], data['mass'], data['features'], .0025)
    c.require(optimization['accepted'] and abs(audit['objective']-optimization['objective']) < 1e-10,
              'accepted ordinary-CE numerical objective replay')
    base_fields = ('mu', 'scale', 'spectral_mu', 'spectral_scale')
    state = dict(state, **{k: data[k] for k in base_fields if k in data and data[k] is not None})
    model, metadata, seal = (home / (arm+suffix) for suffix in ('.pt', '.json', '.complete.json'))
    desc = _write_tensor(model, state)
    replay = torch.load(c.checked(model, desc['sha256'], 'sealed PCST1 training model readback'),
                        weights_only=True, map_location='cuda:0')
    c.require(replay.keys() == state.keys() and all(torch.equal(state[k], replay[k]) for k in state),
              'serialized training state replay')
    c.immutable(metadata, dict(passed=True, accepted=True, role_id=role['id'], arm=arm, model=desc,
                               risk_fingerprint=data['risk_fingerprint'], audit=audit,
                               optimization=optimization))
    c.seal(seal, [model, metadata], role_id=role['id'], arm=arm)
    return dict(arm=arm, reused=False, model=desc, complete=c.descriptor(seal), audit=audit,
                seconds=time.perf_counter()-start)


def _tensor_hash(*items):
    h = hashlib.sha256()
    for item in items:
        x = item.detach().cpu().contiguous().numpy()
        h.update(c.data_bytes([list(x.shape), str(x.dtype)]))
        h.update(x.tobytes())
    return h.hexdigest()


def _models(role, parents, truth, cache, attempt, scope):
    import torch
    from . import transport
    c.guard()
    key = c.digest([scope, parents.keys, _tensor_hash(parents.encoded, truth, parents.parent,
                                                      parents.context, parents.parent_content)])
    if key in cache:
        return cache[key], dict(cache_key=key, reused=True, fits=0)
    result, records = {}, {}
    for arm in ('P', 'Perm'):
        model, audit = transport.fit(parents.encoded, truth, parents.context, parents.parent,
                                     parents.parent_content, arm=arm, guard=c.guard)
        home = attempt / 'generators' / key / arm
        desc = _write_tensor(home / 'model.pt', model.state_dict())
        restored = transport.restore(torch.load(c.checked(home / 'model.pt', desc['sha256'], 'PCST1 generator readback'),
                                               map_location='cuda:0', weights_only=True))
        c.require(all(torch.equal(v, restored.state_dict()[k]) for k, v in model.state_dict().items()),
                  'generator exact state replay')
        c.immutable(home / 'audit.json', dict(passed=True, scope=scope, arm=arm, audit=audit, descriptor=desc))
        receipt = home / 'complete.json'
        c.seal(receipt, [home / 'model.pt', home / 'audit.json'], generator_key=key, arm=arm)
        records[arm] = dict(audit=audit, model=desc, complete=c.descriptor(receipt))
        result[arm] = model
    a, b = result['P'], result['Perm']
    c.require(torch.equal(a.coordinates.mean, b.coordinates.mean)
              and torch.equal(a.coordinates.scale, b.coordinates.scale)
              and torch.equal(a.frequencies, b.frequencies), 'two arms share exact spectral coordinates')
    cache[key] = result
    return result, dict(cache_key=key, reused=False, fits=2, records=records)


def _role(role, inventory, reader, index, math, cache, pool, attempt, codec_audit):
    import torch
    from . import post_features as pf, risk_adapter
    c.guard()
    home = attempt / 'roles' / c.digest(role['id'])[:20]
    clock = {}
    tick = time.perf_counter()
    atomic = reader.source_atomic(role)
    pre = reader.package(role, 'source-pre')
    source = reader.package(role, 'source-post')
    target = reader.package(role, 'C-post')
    ca, cb = reader.target_atomic(role)
    clock['arrow_training_projection'] = time.perf_counter()-tick
    codec = math.modules['codec']
    source_atoms = pf.grouped(atomic, codec)
    target_atoms, truth = pf.paired(ca, cb, codec)
    c.require(len(source_atoms.keys) == 144 and len(target_atoms.keys) == 48
              and set(source_atoms.keys) == set(pre.visit_token.astype(str)), 'exact source/C parent scope')
    if codec_audit is None:
        codec_audit = dict(source=pf.replay_codec(source_atoms, codec),
                           target=pf.replay_codec(target_atoms, codec))
    tick = time.perf_counter()
    scope = dict(target=role['target'], contents=sorted(role['C_contents']), phase='full-C')
    models, model_record = _models(role, target_atoms, truth, cache, attempt, scope)
    clock['generators'] = time.perf_counter()-tick
    coordinates, frequencies = models['P'].coordinates, models['P'].frequencies
    tick = time.perf_counter()
    spectra = reader.post_spectra(role, coordinates, frequencies)
    clock['post_only_spectral_projection'] = time.perf_counter()-tick

    tick = time.perf_counter()
    original = legacy_support.original_pool(inventory, role, math, ca, cb)
    legacy_atoms, replay_audit = legacy_support.original_M8(role, math, original, ca, atomic)
    del original
    views = {'K00P': pf.summarize(legacy_atoms, source_atoms, math, coordinates, frequencies)}
    del legacy_atoms
    c.require(len(views['K00P']) == 144, 'K00P regenerated identical parent coverage')
    clock['K00_hard_M8'] = time.perf_counter()-tick

    tick = time.perf_counter()
    gen_audits = {}
    for arm, model in models.items():
        atoms, gen_audits[arm] = pf.generate(model, source_atoms, codec, 8, role['id'], 'classification-train')
        views['PCST-'+arm] = pf.summarize(atoms, source_atoms, math, coordinates, frequencies)
        del atoms
    clock['PCST_hard_M8'] = time.perf_counter()-tick

    tick = time.perf_counter()
    historic = role['is_historical_direction']
    baseline = legacy_support.old_baseline(inventory, role, math) if historic else None
    risks = risk_adapter.build_risks(role, source, target, pre, spectra['source-post'], spectra['C-post'],
                                     views, baseline167=baseline, canonical_order=not historic, guard=c.guard)
    c.require(set(risks) == set(ARMS), 'exact registered readout matrix')
    del views, spectra
    clock['risk_and_spectral_CORAL'] = time.perf_counter()-tick
    tick = time.perf_counter()
    endpoints = {arm: dict(arm=arm, **legacy_support.reference_endpoint(index, role, old, risks[arm], math.head))
                 for arm, old in REFERENCES.items()}
    clock['exact_old_endpoint_replay'] = time.perf_counter()-tick
    tick = time.perf_counter()
    fresh = [arm for arm in ARMS if arm not in REFERENCES]
    records = pool.map(lambda arm: _fit_endpoint(role, arm, risks[arm], math.head, home / 'models'), fresh)
    endpoints.update({v['arm']: v for v in records})
    torch.cuda.synchronize()
    clock['new_LR_wall'] = time.perf_counter()-tick
    tick = time.perf_counter()
    rp = home / 'summary.json'
    report = dict(passed=True, role_id=role['id'], historical=historic, generator=model_record,
                  K00_mode='CC-P-V' if historic else 'PTV1-K00P',
                  K00_audit=c.digest(replay_audit), K00_original_risk_exact=True,
                  new_endpoints=len(fresh), refs=len(REFERENCES), endpoints=endpoints,
                  phase_seconds=clock, generation=gen_audits, codec_replay=codec_audit,
                  atoms=dict(source=len(atomic), target=len(ca)))
    c.immutable(rp, report)
    marker = home / 'complete.json'
    c.seal(marker, [rp, *[c.ROOT / e['complete']['path'] for e in records]], role_id=role['id'],
           new_endpoints=len(fresh), refs=len(REFERENCES), no_query_decode=True)
    c.verify_receipt(marker)
    clock['role_seal'] = time.perf_counter()-tick
    return dict(report, complete=c.descriptor(marker)), codec_audit


def _content_splits(role, target_summary):
    four = sorted(target_summary['label_id'].astype(str).unique())
    c.require(len(four) == 4, 'fixed four covered business groups')
    ordered = [sorted(target_summary.loc[target_summary.label_id.eq(label), 'content_id'].astype(str).unique())
               for label in four]
    c.require(all(len(v) == 3 for v in ordered) and set(sum(ordered, [])) == set(role['C_contents']),
              'three registered contents per covered business')
    return {'LOBO': ordered[0],
            'MIX': [content for b, values in enumerate(ordered)
                    for j, content in enumerate(values) if (b+1+j) % 4 == 0]}


def _probe(role, reader, math, cache, attempt):
    import torch
    from eval.pseudo_target_rotation_ptv1.training_reader import token
    from . import post_features as pf
    codec = math.modules['codec']
    source = reader.source_atomic(role)
    # Derive the registered business roster from source-pre metadata only.
    ca_summary = source[source.content_id.isin(role['C_contents'])]
    out = []
    for scheme, held in _content_splits(role, ca_summary).items():
        c.guard()
        timing = {}
        tick = time.perf_counter()
        train = sorted(set(role['C_contents'])-set(held))
        c.require(len(train) == 9 and len(held) == 3, 'registered fixed LOBO/MIX budget probe')
        ca, cb = reader.target_atomic(role, contents=train)
        parents, truth = pf.paired(ca, cb, codec)
        target_pre = reader.target_pre(role, held)
        inputs = {'T': target_pre, 'S': source[source.content_id.isin(held)].reset_index(drop=True)}
        c.require(set(target_pre.content_token) == {token(v) for v in held}
                  and len(set(target_pre.local_visit)) == 12 and len(set(inputs['S'].local_visit)) == 24,
                  'probe uses only approved held-C pre and authorized source pre')
        timing['read_prepare'] = time.perf_counter()-tick
        tick = time.perf_counter()
        scope = dict(target=role['target'], contents=train, phase=scheme)
        models, model_record = _models(role, parents, truth, cache, attempt, scope)
        timing['PCST_probe_fits'] = time.perf_counter()-tick
        tick = time.perf_counter()
        original = math.modules['residual_pool'].build_kernel(ca, cb, 'P')
        math.legacy.audit_pool_scope(original, [token(v) for v in train], [token(v) for v in held])
        prepared = math.kernel.prepare(original, ca, math.modules, guard=c.guard)
        timing['K00_probe_fit'] = time.perf_counter()-tick
        tick = time.perf_counter()
        shapes = {}
        for path, frame in inputs.items():
            grouped = pf.grouped(frame, codec)
            purpose = 'PCST1-budget-probe-'+scheme+'-'+path
            for arm, model in [('K00', None), *models.items()]:
                c.guard()
                if arm == 'K00':
                    raw, _ = math.kernel.generate(prepared, frame, 'K00P', 64, purpose, role['id'], guard=c.guard)
                else:
                    raw, _ = pf.generate(model, grouped, codec, 64, role['id'], purpose)
                views = pf.summarize(raw, grouped, math, models['P'].coordinates, models['P'].frequencies)
                c.require(all(value.shape == (64, 215) for value in views.values()), 'whole held-pre M64 bags')
                shapes[path+':'+arm] = [len(views), len(raw), len(frame)]
                del raw, views
        torch.cuda.synchronize()
        timing['hard_M64_T_and_S'] = time.perf_counter()-tick
        out.append(dict(passed=True, scheme=scheme, role_id=role['id'], train_contents=len(train),
                        held_contents=len(held), held_post_read=False, scoring=False,
                        generator=model_record, phases=timing, shapes=shapes))
    return out


def _snapshot(attempt):
    modules = sorted(p for p in c.CODE.glob('*.py') if p.name != 'verify_report.py')
    snapshot = attempt / 'source-snapshot'
    copied = []
    for path in [*modules, c.PLAN]:
        raw = path.read_bytes()
        dest = snapshot / path.name
        c.atomic(dest, raw)
        c.require(c.sha(dest) == hashlib.sha256(raw).hexdigest(), 'snapshot readback')
        copied.append(dest)
    return c.seal(attempt / 'source-complete.json', copied, stage='P2-engineering', source_files=len(copied))


def _synthetic(math):
    from io import StringIO
    import unittest
    import torch
    from . import materials, post_features as pf, tests_risk_adapter, tests_transport
    suite = unittest.defaultTestLoader.loadTestsFromModule(tests_transport)
    transcript = StringIO()
    test_result = unittest.TextTestRunner(stream=transcript).run(suite)
    c.require(test_result.wasSuccessful() and not test_result.skipped, 'CPU/CUDA spectral checks: '+transcript.getvalue())
    material_test = materials.synthetic_test()
    risk_test = [tests_risk_adapter.engineering(device) for device in ('cpu', 'cuda')]
    rng = torch.Generator(device='cuda').manual_seed(11106)
    y = torch.arange(6, device='cuda').repeat(8)
    x = torch.randn(48, 167, device='cuda', dtype=torch.float64, generator=rng) * .1
    f = torch.randn(48, 48, device='cuda', dtype=torch.float64, generator=rng) * .1
    mass = torch.ones(48, device='cuda', dtype=torch.float64)/48
    state, report = math.head.fit(x, y, mass, f, .0025, guard=c.guard)
    audit = math.head.audit(state, x, y, mass, f, .0025)
    logits = math.head.predict(state, x, f)
    cpu = torch.cat([x.cpu(), f.cpu()], 1) @ torch.cat([state['weight'].cpu(), state['local_weight'].cpu()], 1).T + state['bias'].cpu()
    error = float((logits.cpu()-cpu).abs().max())
    c.require(audit['accepted'] and report['accepted'] and error < 1e-11, 'synthetic expanded CUDA/CPU head replay')
    codec = math.modules['codec']
    z = torch.full((2, 3, 12), -.6931471805599453, device='cuda', dtype=torch.float64)
    z[..., [0,1,6]] = 0
    z[1, 1, 0] = 1.1
    a, _ = codec.decode(z.reshape(-1, 12))
    reencoded = codec.encode(a)
    c.require(not torch.equal(reencoded, z.reshape(-1, 12)) and torch.equal(codec.decode(reencoded)[0], a)
              and len(pf.ATOMIC) == 12, 'the continuous and decoded spaces differ; hard round trip exact')
    agg = math.modules['gpu_representation'].replay(a.reshape(2, 3, 12))
    return dict(passed=True, synthetic_only=True, expanded_head_max_gradient=audit['max_gradient'],
                CPU_CUDA_head_logits_max_abs=error, CUDA_POS_replay=agg, hard_codec_roundtrip=True,
                spectrum_tests=test_result.testsRun, risk_tests=risk_test, access_test=material_test)


def write_stop(clock, stage, roles, exc):
    output = clock.attempt
    failure = output / 'stop.json'
    c.immutable(failure, dict(passed=False, stopped=True, stage=stage, completed_roles=len(roles),
                              active_seconds=clock.activity(), error_type=type(exc).__name__,
                              error=str(exc), traceback=traceback.format_exc(), prior_outputs_preserved=True))
    if clock.activity() < c.HARD:
        clock.snapshot_log(output / 'stop-access-log.snapshot.jsonl')
        clock.checkpoint('stopped', completed_roles=len(roles), stop=c.descriptor(failure))


def run(attempt_name):
    c.require(re.fullmatch(r'p2-\d\d', attempt_name), 'fixed pilot attempt name')
    attempt = c.OUT / 'pilot' / attempt_name
    clock = c.Clock(attempt)
    c.fs(attempt).mkdir(parents=True, exist_ok=False)
    stage, reports, probes, pool, gpu_monitor = 'runtime', [], [], None, None
    try:
        import pandas
        import pyarrow
        os.environ.setdefault('CUBLAS_WORKSPACE_CONFIG', ':4096:8')
        import torch
        with c.private_common():
            from eval.pseudo_target_rotation_ptv1.engineering import _GPU
        from . import materials
        c.require(torch.cuda.is_available(), 'Pytorch312 CUDA required')
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        torch.cuda.reset_peak_memory_stats()
        gpu_monitor = _GPU()
        gpu_monitor.start()
        with clock.phase('runtime_and_p0_replay'):
            seal = c.verify_receipt(P0 / 'complete.json')
            contract = c.bound(seal, P0 / 'contract.json', 'PCST1 closed fixed-pilot contract')
            inventory, roles, index, current, material_cert, legacy_cert = inventory_and_contract()
            c.require(current == contract or c.data_bytes(current) == c.data_bytes(contract), 'same closed metadata contract')
            c.allow(contract)
            _snapshot(attempt)
            math = legacy_support.load(inventory, legacy_cert)
            reader = materials.TrainingMaterials(c, inventory, material_cert, c.science_authorized,
                                                 math.modules['codec'], math.modules['representation'])
            runtime = dict(python=sys.version.split()[0], pandas=pandas.__version__, arrow=pyarrow.__version__,
                           torch=torch.__version__, cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(0),
                           start=datetime.now().astimezone().isoformat(), head=math.certificate,
                           solver_workers=4)
            c.immutable(attempt / 'runtime.json', runtime)
        stage = 'synthetic-engineering'
        with clock.phase(stage):
            c.immutable(attempt / 'synthetic-complete.json', _synthetic(math))
        stage = 'fixed36-training-material-and-LR'
        cache = {}
        codec_audit = None
        pool = math.scheduler.BoundedPool(4, guard=c.guard)
        for role in roles:
            clock.checkpoint(stage, completed_roles=len(reports), current_role=role['id'])
            c.progress('P2-role-start', role_id=role['id'], completed_roles=len(reports), active=clock.activity())
            report, codec_audit = _role(role, inventory, reader, index, math, cache, pool, attempt, codec_audit)
            reports.append(report)
            if hasattr(reader, 'clear_cache'):
                reader.clear_cache()
            c.progress('P2-role-complete', role_id=role['id'], completed_roles=len(reports),
                       phases=report['phase_seconds'], active=clock.activity())
        pool_summary, pool = pool.close(), None
        stage = 'fixed-LOBO-MIX-timing'
        for role in roles:
            if role['id'] in contract['probe_role_ids']:
                clock.checkpoint(stage, completed_roles=len(reports), completed_probes=len(probes), current_role=role['id'])
                probes.extend(_probe(role, reader, math, cache, attempt))
                c.progress('P2-M64-probe-complete', role_id=role['id'], completed_probes=len(probes), active=clock.activity())
        stage = 'closeout'
        clock.closing = True
        gpu = gpu_monitor.finish()
        gpu_monitor = None
        gpu['peak_allocated_bytes'] = torch.cuda.max_memory_allocated()
        gpu['peak_reserved_bytes'] = torch.cuda.max_memory_reserved()
        gpu['interpretation'] = 'PCST1 fixed36 and M64 engineering, device-level samples'
        closeout(clock, runtime, contract, reports, probes, pool_summary, gpu, reader.access_snapshot())
    except BaseException as exc:
        clock.closing = True
        if pool is not None:
            pool.close()
        if gpu_monitor is not None:
            gpu_monitor.finish()
        write_stop(clock, stage, reports, exc)
        c.progress('P2-stopped', phase=stage, completed_roles=len(reports), error=str(exc))
        raise


def _stats(values):
    ordered = sorted(values)
    n = len(ordered)
    return dict(count=n, sum=sum(ordered), median=(ordered[(n-1)//2]+ordered[n//2])/2,
                p90=ordered[int(.9*(n-1)+.999999)], maximum=ordered[-1])


def _forecast(contract, reports, probes, activity):
    main, upstream = defaultdict(list), defaultdict(list)
    for row in reports:
        for key, value in row['phase_seconds'].items():
            if key != 'generators' or row['generator']['fits']:
                main[key].append(value)
    for row in probes:
        for key, value in row['phases'].items():
            if key != 'PCST_probe_fits' or row['generator']['fits']:
                upstream[key].append(value)
    main, upstream = ({k: _stats(v) for k,v in d.items()} for d in (main,upstream))
    distinct_pilot = sum(v['generator']['fits'] == 2 for v in reports)
    # Cache equivalence counted only when exact input hashes were observed for every pilot alias.
    seen_c = contract['pilot_C_scopes']
    all_c = contract['complete_C_scopes'] if distinct_pilot == seen_c else 360
    roles_remaining = 360-len(reports)
    probes_remaining = 36*8-len(probes)
    units = {key: all_c-distinct_pilot if key=='generators' else roles_remaining for key in main}
    up_units = {key: probes_remaining for key in upstream}
    def estimate(quantile):
        return (sum(main[key][quantile]*n for key,n in units.items())
                + sum(upstream[key][quantile]*n for key,n in up_units.items()))
    # Independent evaluation, query-post projection, score and final replay are not in P2.
    # Reserve conservatively, subject to separate P3/P4 implementation timing.
    overhead = max(1200., .2*estimate('p90'))
    return dict(activity_seconds=activity, remaining_roles=roles_remaining, remaining_upstream_splits=probes_remaining,
                qualified_C_scope_cache=(distinct_pilot == seen_c), distinct_C_pilot=distinct_pilot,
                projected_complete_C_scopes=all_c, role_stage_statistics=main, upstream_stage_statistics=upstream,
                role_units=units, upstream_units=up_units, work_remaining_median_s=estimate('median'),
                work_remaining_p90_s=estimate('p90'), work_remaining_max_s=estimate('maximum'),
                scoring_and_closeout_allowance_s=overhead, conservative_total_s=activity+estimate('p90')+overhead,
                stress_total_s=activity+estimate('maximum')+overhead)


def closeout(clock, runtime, contract, reports, probes, scheduler, gpu, access):
    c.require(len(reports)==36 and len(probes)==8 and all(v['passed'] for v in reports+probes),
              'all fixed role and budget probes before closeout')
    out = clock.attempt
    estimate = _forecast(contract, reports, probes, clock.activity())
    small = out / 'pilot-summary.json'
    timings = out / 'budget-forecast.json'
    gpupath = out / 'gpu.json'
    log = out / 'access-log.snapshot.jsonl'
    summary = dict(passed=True, experiment='PCST1', roles=36, logical_endpoints=288,
                   new_endpoints=sum(v['new_endpoints'] for v in reports),
                   exact_reference_endpoints=sum(v['refs'] for v in reports), M64_budget_probes=8,
                   query_and_H_allowed=False, numeric_read_access=access, runtime=runtime,
                   role_receipts=[r['complete'] for r in reports], scheduler=scheduler, probes=probes)
    c.immutable(small, summary)
    c.immutable(timings, estimate)
    c.immutable(gpupath, gpu)
    log_rows = clock.snapshot_log(log)
    c.require(len(log_rows)>0 and [row['sequence'] for row in log_rows]==list(range(1,len(log_rows)+1)),
              'audit log sequence and readback population')
    done = out / 'complete.json'
    files = [small, timings, gpupath, log, out / 'runtime.json', out / 'source-complete.json',
             out / 'synthetic-complete.json', P0 / 'complete.json',
             *[c.ROOT / row['complete']['path'] for row in reports]]
    c.seal(done, files, phase='P2', experiment='PCST1', completed=True, roles=36, full_authorized=False,
           activity_seconds=clock.activity())
    c.verify_receipt(done)
    clock.checkpoint('pilot-completed', completed_roles=36, complete=c.descriptor(done))
    c.progress('P2-complete', roles=36, new_endpoints=summary['new_endpoints'],
               reused_endpoints=summary['exact_reference_endpoints'], estimate=estimate['conservative_total_s'],
               activity_seconds=clock.activity())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['prepare', 'run'])
    parser.add_argument('--attempt', default='p2-01')
    args = parser.parse_args()
    if args.stage == 'prepare':
        prepare()
    else:
        run(args.attempt)


if __name__ == '__main__':
    main()
