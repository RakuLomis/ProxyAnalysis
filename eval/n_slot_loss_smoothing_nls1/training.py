"""Unchanged accepted pilot endpoint worker; caller owns full authorization."""
import hashlib,time,traceback
from io import BytesIO
import torch
import common as c
import convex_head as head
import objective,diagnostics

def save(path, value):
    c.require(not c.fs(path).exists(), 'new independent model output')
    stream = BytesIO()
    torch.save(value, stream)
    c.atomic(path, stream.getvalue())

def work(job):
    pack, kernel = job
    scope = pack['role']['id']
    data = pack['risks'][kernel]
    mask = pack['n_mask']
    key = hashlib.sha256(scope.encode()).hexdigest()[:20]
    directory = c.OUT / 'models' / key / kernel
    begin = time.perf_counter()
    try:
        state, log = head.fit(data['x'], data['y'], data['mass'], data['x'].new_empty((len(data['x']), 0)), 0.0025, guard=c.guard, progress=lambda stage, **fields: c.progress(stage, scope_id=scope, kernel=kernel, **fields), initial=None, n_mask=mask, n_loss_temperature=0.25)
        common = diagnostics.audit(head, state, data, mask, 1.0)
        baseline_cold = diagnostics.audit(head, pack['states'][kernel], data, mask, 0.25)
        audit = log['final_audit']
        c.require(audit['accepted'] and log['accepted'], 'new target accepted in both independent records')
        payload = {**state, 'mu': pack['mu'].detach().clone(), 'scale': pack['scale'].detach().clone()}
        save(directory / 'model.pt', payload)
        model = c.descriptor(directory / 'model.pt')
        metadata = dict(passed=True, accepted=True, scope_id=scope, kernel=kernel, model=model, model_shape=list(state['weight'].shape), bias_shape=list(state['bias'].shape), n_loss_temperature=0.25, other_temperature=1.0, inference_temperature=1.0, outer_temperature_prefactor=True, lambda_W=0.0025, bias_regularized=False, dimensions=167, row_count=1488, mask_audit=pack['mask_audit'], N_mask_sha256=objective.mask_sha256(mask), material_fingerprint=pack['risk_fingerprints'][kernel], objective_fingerprint=audit['objective_fingerprint'], solver_policy=dict(head.POLICY), audit=audit, solver_log=log, common_CE_replay=common, same_material_two_objectives=dict(A0_J1=pack['_aliases']['kernels'][kernel]['audit'], A0_J025=baseline_cold, A1_J1=common, A1_J025=audit), mu_sha256=hashlib.sha256(payload['mu'].cpu().numpy().tobytes()).hexdigest(), scale_sha256=hashlib.sha256(payload['scale'].cpu().numpy().tobytes()).hexdigest(), source_query_reads=0, H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0, old_predictions_decoded=0, new_generation=0, wall_seconds=time.perf_counter() - begin)
        p = directory / 'metadata.json'
        c.immutable(p, metadata)
        marker = directory / 'complete.json'
        c.seal(marker, [directory / 'model.pt', p, c.OUT / 'contract.json', c.OUT / 'engineering-complete.json'], accepted=True, scope_id=scope, kernel=kernel, n_loss_temperature=0.25, source_query_reads=0)
        return dict(scope_id=scope, kernel=kernel, model=model, metadata=c.descriptor(p), complete=c.descriptor(marker))
    except BaseException as exc:
        c.immutable(directory / 'failure.json', dict(passed=False, scope_id=scope, kernel=kernel, type=type(exc).__name__, message=str(exc), traceback=traceback.format_exc(), numeric_failure=getattr(exc, 'mfp1_numeric_failure', None), original_model_unchanged=True))
        raise
