"""PTV1 bounded execution of one registered new source direction."""
from __future__ import annotations

from io import BytesIO
import hashlib
from pathlib import Path
import time
import traceback

try:
    from . import common as c, production_math, risk_math
except ImportError:
    import common as c
    import production_math
    import risk_math


ARMS = risk_math.ARMS
POLICY = dict(max_iter=4000, max_eval=20000, lbfgs_phase_updates=1024,
              newton_max_updates=32, original_gradient_max=1e-5,
              objective_replay_tolerance=1e-10, gradient_replay_tolerance=1e-10)


def make_pool(math):
    c.science_authorized()
    return math['resource_runtime'].BoundedPool(
        4, guard=c.guard, callback=lambda name, **fields: c.progress(name, **fields))


def _digest(value):
    return hashlib.sha256(c.data_bytes(value)).hexdigest()


def _role_dir(attempt_dir, role_id):
    attempt = Path(attempt_dir).absolute()
    c.require(attempt.is_relative_to(c.OUT.absolute()), 'new attempt inside owned PTV1 output')
    token = hashlib.sha256(role_id.encode('utf-8')).hexdigest()[:20]
    return attempt / 'scopes' / token


def _signature(inventory, role, math, reader):
    authority = math['authority']
    c.require(authority['passed'] and authority['policy'] == POLICY and math['head'].POLICY == POLICY
              and math['head'].LAMBDA_X == .0025, 'certified original hard-CE CUDA backend policy')
    return dict(role_sha256=_digest(role),
        package_recipe_sha256=_digest(inventory['package_recipes'][role['id']]),
        kernel_candidate_sha256=_digest(inventory['kernel_candidates'][role['id']]),
        numerical_source_sha256=_digest(authority['files']),
        execution_source_sha256={
            'pilot_new': c.sha(Path(__file__)),
            'risk_math': c.sha(Path(risk_math.__file__)),
            'production_math': c.sha(Path(production_math.__file__)),
            'training_reader': c.sha(Path(reader.__file__)),
        }, generator=dict(M=8, purpose='classification-train', key=role['id'], gamma=1.),
        objective=dict(t=4., tau=0, lambda_x=.0025, bias_regularized=False))


def _tensor_file(path, value):
    import torch
    c.require(not c.fs(path).exists(), 'numerical endpoint cannot be overwritten')
    buffer = BytesIO()
    torch.save(value, buffer)
    c.atomic(path, buffer.getvalue())
    return c.descriptor(path)


def _sealed_member(receipt, descriptor):
    return receipt['files'].get(descriptor['path']) == descriptor['sha256']


def _completed(directory, role, signature):
    marker = directory / 'complete.json'
    if not c.fs(marker).exists():
        return None
    receipt = c.verify_receipt(marker)
    c.require(receipt['role_id'] == role['id'] and receipt['signature'] == signature,
              'compatible complete role before resume')
    summary = directory / 'summary.json'
    record = c.auth_json(summary, receipt['files'][c.rel(summary)], 'same sealed new PTV1 role summary')
    c.require(record['passed'] and record['role_id'] == role['id'] and record['signature'] == signature
              and tuple(v['arm'] for v in record['endpoints']) == ARMS,
              'complete four-role-endpoint registry')
    c.require(all(_sealed_member(receipt, row[k]) for row in record['endpoints']
                  for k in ('model', 'metadata', 'complete')), 'direct role binding of all four endpoints')
    c.require(all(_sealed_member(receipt, record['material'][k]) for k in ('values', 'metadata', 'complete')),
              'direct role binding of material, assembly and provenance')
    return dict(record, complete=c.descriptor(marker), summary=c.descriptor(summary),
                reused_completed_role=True, new_fits_this_call=0)


def _group_indices(frame, pre):
    """Join the source-pre flow membership only to its own summary identity."""
    keys = risk_math.IDENTITY
    visits = frame[keys].astype(str).drop_duplicates().set_index('visit_token').sort_index()
    expected = pre[keys].astype(str).set_index('visit_token').sort_index()
    c.require(visits.index.is_unique and expected.index.is_unique and visits.equals(expected),
              'source-pre flow and source-pre summary have identical parent identity')
    c.require(frame.local_visit.astype(str).eq(frame.visit_token.astype(str)).all(),
              'source generation uses the same side-local parent tokens')
    groups = frame.groupby('local_visit', sort=True).indices
    c.require(len(groups) == 144 and set(map(str, groups)) == set(pre.visit_token.astype(str)),
              'each of 144 original source-pre parents retains all its flows')
    return groups


def _materialize(math, pool, prepared, frame, pre, role):
    import torch
    conditional = math['conditional']
    groups = _group_indices(frame, pre)

    def generate(job):
        start = time.perf_counter()
        if job == 'bundle':
            values = conditional.generate_bundle(prepared, frame, 8, 'classification-train', role['id'],
                                                 guard=c.guard)
            chosen = {arm: values[arm] for arm in ('K00P', 'K11P')}
        else:
            chosen = {'K11Pperm': conditional.generate(prepared, frame, 'K11Pperm', 8,
                'classification-train', role['id'], guard=c.guard)}
        generated = time.perf_counter() - start
        result = {}
        for arm, (atomic, audit) in chosen.items():
            c.require(audit['passed'] and atomic.shape == (8, len(frame), 12)
                      and atomic.is_cuda and atomic.dtype == torch.float64,
                      'original feasible raw12 atom M8 dimensions')
            views = {}
            summarize = math['modules']['gpu_representation'].summarize_views
            for visit, positions in groups.items():
                c.guard()
                index = torch.as_tensor(positions, device=atomic.device, dtype=torch.long)
                view = summarize(atomic[:, index])[0]
                c.require(view.shape == (8, 167) and view.dtype == torch.float64
                          and view.device == atomic.device and bool(torch.isfinite(view).all()),
                          'original finite Z167-POS summary for each of eight views')
                views[str(visit)] = view
            result[arm] = dict(views=views, audit=audit)
        return result, dict(job=job, generation_seconds=generated,
                            summarize_seconds=time.perf_counter() - start - generated)

    batches = pool.map(generate, ['bundle', 'permutation'])
    outputs = {arm: record for result, _ in batches for arm, record in result.items()}
    c.require(set(outputs) == set(ARMS[1:]), 'exact three registered M8 materials')
    return ({arm: record['views'] for arm, record in outputs.items()},
            dict(passed=True, M=8, representation='Z167-POS', parent_count=144,
                 input_source_flow_rows=len(frame),
                 generation_audits={arm: record['audit'] for arm, record in outputs.items()},
                 worker_timings=[t for _, t in batches]))


def _write_material(directory, role, signature, risks, audit, operator, generated):
    material = directory / 'material'
    values = material / 'risk-values.pt'
    sidecar = material / 'summary.json'
    marker = material / 'complete.json'
    c.ensure_directory(material)
    tensors = {arm: {k: data[k] for k in ('x', 'y', 'mass', 'mu', 'scale')}
               for arm, data in risks.items()}
    descriptor = _tensor_file(values, tensors)
    c.immutable(sidecar, dict(passed=True, role_id=role['id'], signature=signature,
        material=descriptor, audit=audit, operator=operator, generation=generated,
        ordered_members={arm: data['members'] for arm, data in risks.items()},
        query_reads=0, H_reads=0, target_U_training_numeric_reads=0))
    c.seal(marker, [values, sidecar], role_id=role['id'], signature=signature,
           risk_fingerprints={arm: data['risk_fingerprint'] for arm, data in risks.items()})
    return dict(values=descriptor, metadata=c.descriptor(sidecar), complete=c.descriptor(marker))


def _fit_endpoint(math, role, arm, data, directory, signature, material):
    import torch
    start = time.perf_counter()
    stem = directory / 'models' / arm
    model_path = stem.with_suffix('.pt')
    sidecar = stem.with_suffix('.json')
    marker = stem.with_suffix('.complete.json')
    try:
        c.guard()
        c.require(data['x'].is_cuda and data['x'].dtype == torch.float64, 'CUDA64 fixed original risk')
        c.require(not any(c.fs(path).exists() for path in (model_path, sidecar, marker)),
                  'new fit cannot overwrite a prior endpoint')
        features = data['x'].new_empty((len(data['x']), 0))
        head = math['head']
        state, optimizer = head.fit(data['x'], data['y'], data['mass'], features, .0025, guard=c.guard,
            progress=lambda stage, **fields: c.progress(stage, scope_id=role['id'], arm=arm, **fields))
        audit = head.audit(state, data['x'], data['y'], data['mass'], features, .0025)
        c.require(optimizer['accepted'] and audit['accepted']
                  and abs(float(audit['objective']) - float(optimizer['objective'])) < 1e-10,
                  'independent original weighted-CE+L2 acceptance')
        c.guard()
        seal_start = time.perf_counter()
        descriptor = _tensor_file(model_path, dict(state, mu=data['mu'], scale=data['scale']))
        c.immutable(sidecar, dict(passed=True, accepted=True, role_id=role['id'], scope_id=role['id'],
            arm=arm, rows=len(data['x']), risk_audit=audit, optimizer=optimizer,
            expected_objective=float(audit['objective']), model=descriptor,
            parameter_path=descriptor['path'], sha256=descriptor['sha256'],
            risk_fingerprint=data['risk_fingerprint'], training_fingerprint=data['training_fingerprint'],
            identity_fingerprint=data['identity_fingerprint'], signature=signature,
            material_complete=material['complete'], lambda_x=.0025, t=4., tau=0,
            bias_regularized=False, new_fit=True, reused=False,
            H_reads=0, source_query_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0))
        c.seal(marker, [model_path, sidecar], role_id=role['id'], scope_id=role['id'], arm=arm,
               risk_fingerprint=data['risk_fingerprint'], signature=signature, material_complete=material['complete'])
        timing = dict(optimizer_seconds=float(optimizer.get('seconds', 0.)),
                      endpoint_seal_seconds=time.perf_counter() - seal_start,
                      total_seconds=time.perf_counter() - start)
        c.progress('PTV1-new-endpoint-sealed', role_id=role['id'], arm=arm, **timing)
        return dict(arm=arm, accepted=True, model=descriptor, metadata=c.descriptor(sidecar),
                    complete=c.descriptor(marker), risk_fingerprint=data['risk_fingerprint'],
                    risk_audit=audit, **timing)
    except BaseException as exc:
        c.immutable(stem.with_suffix('.failure.json'), dict(stopped=True, accepted=False,
            role_id=role['id'], arm=arm, failure_type=type(exc).__name__, reason=str(exc),
            optimizer_failure=getattr(exc, 'mfp1_numeric_failure', None),
            traceback=traceback.format_exc(), seconds=time.perf_counter() - start))
        raise


def run(inventory, role, math, reader, attempt_dir, *, pool=None):
    """One new role in the fixed pilot, with sealed output and explicit timing."""
    c.science_authorized()
    c.guard()
    allowed = {r['id']: r for r in inventory['pilot_new_roles']}
    c.require(len(allowed) == 24 and allowed.get(role['id']) == role
              and role['is_historical_direction'] is False, 'registered new role in fixed pilot24')
    directory = _role_dir(attempt_dir, role['id'])
    signature = _signature(inventory, role, math, reader)
    prior = _completed(directory, role, signature)
    if prior is not None:
        return prior
    c.require(not c.fs(directory).exists(), 'partial role remains in its original attempt; use a fresh attempt namespace')
    c.ensure_directory(directory / 'models')
    start = time.perf_counter()
    timing = {}
    stage = 'initialize'
    owned = pool is None
    try:
        if owned:
            pool = make_pool(math)
        stage = 'raw_read'
        tick = time.perf_counter()
        post = reader.package(role, 'source-post')
        pre = reader.package(role, 'source-pre')
        cp = reader.package(role, 'C-post')
        flow = reader.source_atomic(role)
        timing[stage] = time.perf_counter() - tick

        stage = 'operator_fit'
        tick = time.perf_counter()
        prepared, operator = production_math.prepared_pool(inventory, role, reader, math)
        timing[stage] = time.perf_counter() - tick
        c.require(operator['numeric_C_input_fingerprint_verified'] and operator['new_center_fits'] == 0,
                  'exact C12 reuse, with no new kernel fitting')
        c.progress('PTV1-new-operator-ready', role_id=role['id'], seconds=timing[stage])

        stage = 'generation'
        tick = time.perf_counter()
        views, generated = _materialize(math, pool, prepared, flow, pre, role)
        timing[stage] = time.perf_counter() - tick
        c.progress('PTV1-new-M8-ready', role_id=role['id'], seconds=timing[stage], parents=144, arms=3)

        stage = 'risk_assembly'
        tick = time.perf_counter()
        base = risk_math.baseline(role, post, cp, source_pre=pre, canonical_order=True, guard=c.guard)
        risks = risk_math.build_risks(role, base, pre, views, guard=c.guard)
        audit = risk_math.audit_risks(role, risks)
        audit['baseline'] = base['audit']
        timing[stage] = time.perf_counter() - tick

        stage = 'material_seal'
        tick = time.perf_counter()
        material = _write_material(directory, role, signature, risks, audit, operator, generated)
        timing['seal'] = time.perf_counter() - tick
        del views, prepared, base, post, pre, cp, flow

        stage = 'lr_fit'
        tick = time.perf_counter()
        endpoints = pool.map(lambda arm: _fit_endpoint(math, role, arm, risks[arm], directory, signature, material), ARMS)
        timing[stage] = time.perf_counter() - tick
        c.require(tuple(row['arm'] for row in endpoints) == ARMS and all(row['accepted'] for row in endpoints),
                  'four accepted fixed endpoints')
        del risks

        stage = 'role_seal'
        tick = time.perf_counter()
        files = [c.ROOT / material[k]['path'] for k in ('values', 'metadata', 'complete')]
        files += [c.ROOT / row[k]['path'] for row in endpoints for k in ('model', 'metadata', 'complete')]
        for row in endpoints:
            receipt = c.verify_receipt(c.ROOT / row['complete']['path'])
            c.require(receipt['arm'] == row['arm'] and receipt['role_id'] == role['id']
                      and receipt['signature'] == signature
                      and all(_sealed_member(receipt, row[k]) for k in ('model', 'metadata')),
                      'read back each accepted arm before completing role')
        cleanup = pool.scope_cleanup(role['id'])
        timing['seal'] += time.perf_counter() - tick
        timing['total'] = time.perf_counter() - start
        record = dict(passed=True, role_id=role['id'], is_historical_direction=False,
            query_deployment=role['query_deployment'], excluded_deployment=role['excluded_deployment'],
            sources=list(role['sources']), stage_seconds=timing, endpoints=endpoints, material=material,
            signature=signature, resource_cleanup=cleanup, new_fits=4, new_kernel_fits=0,
            operator_fit_mode='authorized C projection, exact pool authentication and conditional preparation',
            operator_fit_includes_C_read=True, generation_includes_Z167_summary=True,
            lr_fit_includes_parallel_endpoint_seals=True, timing_ends_before_final_role_marker=True,
            query_reads=0, H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
        summary = directory / 'summary.json'
        marker = directory / 'complete.json'
        c.immutable(summary, record)
        c.seal(marker, [*files, summary], role_id=role['id'], signature=signature, accepted_arms=list(ARMS))
        c.progress('PTV1-new-role-sealed', role_id=role['id'], stage_seconds=timing, endpoints=4)
        return dict(record, complete=c.descriptor(marker), summary=c.descriptor(summary),
                    reused_completed_role=False, new_fits_this_call=4)
    except BaseException as exc:
        c.immutable(directory / 'failure.json', dict(stopped=True, role_id=role['id'], stage=stage,
            failure_type=type(exc).__name__, reason=str(exc), stage_seconds=timing,
            resource_failure=getattr(exc, 'mfp1_resource_state', None),
            signature=signature, traceback=traceback.format_exc()))
        raise
    finally:
        if owned and pool is not None:
            pool.close()
        reader.clear_cache()


def engineering():
    """Generated identity and M8 scheduling fixture, without real I/O or fitting."""
    import pandas as pd
    import torch
    from types import SimpleNamespace

    c.require(torch.cuda.is_available(), 'CUDA64 synthetic generation routing check')
    pre = pd.DataFrame([dict(visit_token=f'visit{i:03d}', protocol='s0' if i < 72 else 's1',
                            content_id=f'content{i // 8}', label_id=risk_math.LABELS[(i // 8) % 6])
                        for i in range(144)])
    frame = pre.loc[pre.index.repeat(2)].reset_index(drop=True)
    frame['local_visit'] = frame.visit_token
    calls = []

    def atomic(value):
        return torch.full((8, len(frame), 12), value, device='cuda', dtype=torch.float64), dict(passed=True)

    def bundle(prepared, source, M, purpose, key, guard):
        calls.append(('bundle', M, purpose, key))
        return {arm: atomic(value) for arm, value in [('K00P', 1.), ('K10P', 2.), ('K01P', 3.), ('K11P', 4.)]}

    def perm(prepared, source, variant, M, purpose, key, guard):
        calls.append((variant, M, purpose, key))
        return atomic(5.)

    def summarize(values):
        return values[:, :, 0].mean(1)[:, None].expand(-1, 167).clone(), {}

    math = dict(conditional=SimpleNamespace(generate_bundle=bundle, generate=perm),
                modules=dict(gpu_representation=SimpleNamespace(summarize_views=summarize)))
    pool = SimpleNamespace(map=lambda call, jobs: [call(job) for job in jobs])
    role = dict(id='source/synthetic/rotation')
    views, audit = _materialize(math, pool, {}, frame, pre.iloc[::-1], role)
    c.require(calls == [('bundle', 8, 'classification-train', role['id']),
                        ('K11Pperm', 8, 'classification-train', role['id'])],
              'original purpose and role key passed exactly to generator')
    c.require(set(views) == set(ARMS[1:]) and all(len(v) == 144 for v in views.values())
              and all(float(views[arm]['visit000'][0, 0]) == value
                      for arm, value in [('K00P', 1.), ('K11P', 4.), ('K11Pperm', 5.)]),
              'only registered K00/K11/PERM materials, source-pre order irrelevant')
    bad = frame.copy()
    bad.loc[0, 'label_id'] = risk_math.LABELS[-1]
    try:
        _group_indices(bad, pre)
    except RuntimeError:
        rejected = True
    else:
        rejected = False
    c.require(rejected, 'incompatible parent identity cannot pass generation')
    return dict(passed=True, synthetic_only=True, three_materials=True, parent_count=audit['parent_count'],
                original_generator_seed_arguments=True, mismatched_identity_rejected=True,
                real_reads=0, new_fits=0, files_written=0)
