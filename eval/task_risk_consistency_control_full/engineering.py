"""TRC1 fixed P1 fold engineering; fit barrier precedes any held-C scoring."""
from pathlib import Path
import time
import numpy as np
import torch
import common as c
import frozen
import fold_materials
import student
import objectives


_PROBE_INPUTS = None


def probe_inputs():
    """Last completed fold's frozen models/raw held C, never labels or a fit."""
    c.guard()
    c.require(_PROBE_INPUTS is not None, 'TRC1 no completed held fold for frozen CUDA probe')
    return _PROBE_INPUTS


def candidates():
    ds = torch.zeros((3, 12), device=c.device(), dtype=torch.float64)
    ds[1, 0], ds[2, 0] = -.125, .125
    return ds


def _sync():
    torch.cuda.synchronize()


def _proof_ok(proof):
    c.require(proof.get('accepted') is True, 'TRC1 engineering student was not accepted')


def _save(r, fold, K, candidate_id, model, proof, slot, delta, repeat=False):
    name = 'zero-repeat.pt' if repeat else f'candidate-{candidate_id}.pt'
    path = c.OUT/'P1/tasks'/r['id']/K/f'fold-{fold}'/name
    metadata = dict(role_id=r['id'], kind=r['kind'], fold=int(fold), K=K,
        candidate_id=int(candidate_id), repeat=bool(repeat), delta=delta.detach().cpu().tolist(),
        optimizer=proof, training_fingerprint=slot['training_fingerprint'],
        row_fingerprint=slot['row_fingerprint'],
        t=4., held_used_for_fit=False, source_training_key='TRC1-fold-v1|' + r['id'] + '|fold=' + str(fold))
    receipt = c.put(path, model, **metadata)
    return dict(receipt, **{key: metadata[key] for key in
        ['role_id', 'kind', 'fold', 'K', 'candidate_id', 'repeat', 'delta', 'training_fingerprint']},
        accepted=True)


def run_fold(r, fold, K):
    """Fit three fixed candidates plus independent zero before release_held.

    Returns one compact receipt. No delta winner, query prediction or business
    gate is computed. All live activity remains owned by the outer coordinator.
    """
    global _PROBE_INPUTS
    started = time.perf_counter()
    c.guard(); c.require(K in {'P', 'G'} and int(fold) in range(4), 'TRC1 fixed P1 fold')
    c.set_fit_scope(r, fold, K)
    t = time.perf_counter(); bundle = fold_materials.build(r, fold)
    pool = c.pool(r, K, fold)
    prepare_seconds = time.perf_counter() - t
    directory = c.OUT/'P1/tasks'/r['id']/K/f'fold-{fold}'
    t = time.perf_counter()
    c.write(directory/'scope.json', bundle['scope'])
    c.write(directory/'smallstats.json', bundle['smallstats'])
    material_files = [directory/'scope.json', directory/'smallstats.json']
    material_seal_seconds = time.perf_counter() - t
    pre = bundle.get('source_pre', bundle.get('pre'))
    flow = bundle.get('source_pre_flow', bundle.get('flow'))
    c.require(pre is not None and flow is not None and pre.visit_token.is_unique,
              'TRC1 source fold bundle/pre scope')
    c.require({'local_visit', 'content_token'} <= set(flow), 'TRC1 source flow frozen-cloud keys')
    c.require(set(pre.visit_token.astype(str)) == set(flow.local_visit.astype(str)),
              'TRC1 source flow/pre parent identity')
    key = 'TRC1-fold-v1|' + r['id'] + '|fold=' + str(fold)
    grouped = {str(visit): values.reset_index(drop=True)
               for visit, values in flow.groupby('local_visit', sort=False)}
    t = time.perf_counter(); clouds = []
    for visit in pre.visit_token.astype(str):
        c.guard()
        cloud = frozen.make_visit(pool, grouped[visit], 8, 'classification-train', key)
        c.require(str(cloud['local_visit']) == visit, 'TRC1 make_visit changed parent identity')
        clouds.append(cloud)
    _sync(); cloud_seconds = time.perf_counter() - t
    # Persist sampler/scale proof, not latent or candidate feature matrices.
    t = time.perf_counter()
    cloud_audits = [dict(parent_order=i, content_token=cloud['content_token'],
        local_visit=cloud['local_visit'], connections=cloud['connections'],
        views=cloud['views'], key=cloud['key'], purpose=cloud['purpose'],
        input_sha256=cloud['input_sha256'], zero_replay=cloud['zero_replay'],
        audit=cloud['audit'], zscale=cloud['zscale'].detach().cpu().tolist())
        for i, cloud in enumerate(clouds)]
    c.write(directory/'source-cloud-audits.json', dict(
        key=key, purpose='classification-train', ordered_visits=cloud_audits,
        latent_matrices_saved=False, candidate_matrices_saved=False))
    material_files.append(directory/'source-cloud-audits.json')
    material_seal_seconds += time.perf_counter() - t
    deltas = candidates()
    t = time.perf_counter()
    with torch.no_grad():
        packed, audits = frozen.summarize_clouds(clouds, deltas)
    _sync(); source_feature_seconds = time.perf_counter() - t
    c.require(tuple(packed.shape) == (3, len(pre), 8, 167) and packed.is_cuda and
              packed.dtype == torch.float64 and bool(torch.isfinite(packed).all()) and
              len(audits) == 3 and all(v.get('feasible', True) for v in audits),
              'TRC1 engineering source candidates must be feasible CUDA64')
    models, records, slots, fit_costs, seal_costs = [], [], [], [], [material_seal_seconds]
    slot_prepare_seconds = 0.
    for i in range(3):
        c.guard()
        t = time.perf_counter()
        slot = fold_materials.slot(bundle, packed[i].reshape(-1, 167), K, i)
        _sync(); slot_prepare_seconds += time.perf_counter() - t
        t = time.perf_counter()
        if i == 0:
            c.save(slot['row_metadata'], directory/'slot-zero-row-metadata.parquet')
            c.write(directory/'slot-smallstats.json', slot['smallstats'])
            material_files.extend([directory/'slot-zero-row-metadata.parquet',
                                   directory/'slot-smallstats.json'])
        candidate_path = directory/f'candidate-{i}-materials.json'
        c.write(candidate_path, dict(candidate_id=i, K=K,
            training_fingerprint=slot['training_fingerprint'],
            row_fingerprint=slot['row_fingerprint'], provenance=slot['provenance'],
            row_metadata_reference='slot-zero-row-metadata.parquet',
            row_metadata_identical_to_zero=slot['row_fingerprint'] ==
                (slots[0]['row_fingerprint'] if slots else slot['row_fingerprint'])))
        c.require(not slots or slot['row_fingerprint'] == slots[0]['row_fingerprint'],
                  'TRC1 candidates changed fixed row metadata')
        material_files.append(candidate_path)
        seal_costs.append(time.perf_counter() - t)
        descriptor = dict(role_id=r['id'], kind=r['kind'], fold=int(fold), K=K,
                          candidate_id=i, repeat=False)
        _sync(); t = time.perf_counter(); model, proof = student.fit(slot, descriptor)
        _sync(); fit_costs.append(time.perf_counter() - t); _proof_ok(proof)
        t = time.perf_counter(); records.append(_save(r, fold, K, i, model, proof, slot, deltas[i]))
        seal_costs.append(time.perf_counter() - t)
        models.append(model); slots.append(slot)
    # A new solver call from its registered initial state, never an alias of 0.
    descriptor = dict(role_id=r['id'], kind=r['kind'], fold=int(fold), K=K,
                      candidate_id=0, repeat=True)
    _sync(); t = time.perf_counter(); repeat_model, repeat_proof = student.fit(slots[0], descriptor)
    _sync(); repeat_seconds = time.perf_counter() - t; _proof_ok(repeat_proof)
    t = time.perf_counter()
    repeat_record = _save(r, fold, K, 0, repeat_model, repeat_proof, slots[0], deltas[0], repeat=True)
    seal_costs.append(time.perf_counter() - t)
    t = time.perf_counter()
    material_manifest = [dict(path=c.rel(path), sha256=c.sha(path)) for path in material_files]
    c.write(directory/'material-manifest.json', dict(role_id=r['id'], fold=int(fold), K=K,
        files=material_manifest, training_source='globally-held-content-excluded small slots',
        all_main_candidates_share_zero_row_fingerprint=True,
        independent_repeat_reuses_zero_material_not_model=True))
    seal_costs.append(time.perf_counter() - t)
    # No held data are opened until all three main and the repeat are accepted
    # and durably saved. The capability validates the three main records.
    c.release_held(r, fold, K, records)
    t = time.perf_counter(); held = c.read_held(r, fold)
    targets = c.mean_targets(r, K, fold)
    held_clouds = c.held_clouds(r, K, fold)
    held_read_seconds = time.perf_counter() - t
    t = time.perf_counter()
    with torch.no_grad():
        held_values, held_audits = frozen.summarize_clouds(held_clouds, deltas)
    _sync(); held_feature_seconds = time.perf_counter() - t
    c.require(tuple(held_values.shape) == (3, len(held_clouds), 8, 167) and
              bool(torch.isfinite(held_values).all()) and len(held_audits) == 3 and
              all(v.get('feasible', True) for v in held_audits),
              'TRC1 fixed held M8 candidate coverage')
    raw = c.tensor(held[c.POS].to_numpy(dtype=np.float64))
    t = time.perf_counter(); score_rows, forward_errors = [], []
    for i, model in enumerate(models):
        risk = objectives.risk(r, model, held)
        mean = objectives.mean_loss(models[0], held_values[i], held_clouds, targets, K)
        repeated_mean = objectives.mean_loss(repeat_model, held_values[i], held_clouds, targets, K)
        with torch.no_grad():
            batch = objectives.predict(model, raw)
            serial = torch.cat([objectives.predict(model, row[None]) for row in raw], 0)
        error = float((batch - serial).abs().max())
        c.require(error <= 1e-10, 'TRC1 frozen batch/serial held logits disagree')
        forward_errors.append(error)
        score_rows.append(dict(candidate_id=i, delta=deltas[i].detach().cpu().tolist(),
                               **risk, **{key: value for key, value in mean.items()
                                           if key not in {'held_contents', 'labels_used'}},
                               M_raw_repeat_teacher=repeated_mean['M_raw'],
                               anonymous_within_post_constant_repeat_teacher=
                                   repeated_mean['anonymous_within_post_constant'],
                               held_label_usage='CE only after fold models seal',
                               M_teacher_frozen_candidate_id=0))
    repeated_risk = objectives.risk(r, repeat_model, held)
    repeat_Q_error = abs(repeated_risk['Q_raw'] - score_rows[0]['Q_raw'])
    with torch.no_grad():
        repeat_logit_error = float((objectives.predict(repeat_model, raw) -
                                   objectives.predict(models[0], raw)).abs().max())
    # These are distinct fully accepted solves. Their logit/CE differences are
    # descriptive, not an extra 1e-10 model-equivalence gate. The coordinator
    # performs the registered four-fold normalized-score stability <=1e-5 test.
    _sync(); scoring_seconds = time.perf_counter() - t
    result = dict(passed=True, role_id=r['id'], kind=r['kind'],
        role_target=r.get('role_target', r['target']), deployment=r['target'],
        fold=int(fold), K=K, physical_fits=4, main_candidates=3,
        independent_zero_repeats=1, source_parents=len(pre),
        source_connections=len(flow), source_rows=len(slots[0]['x']),
        held_contents=int(held.content_id.nunique()), held_visits=len(held),
        source_cloud_key=key, source_cloud_purpose='classification-train',
        fixed_zero_teacher=True, selected_delta=None, query_reads=0, H_reads=0,
        held_before_model_seal=False, G_target_identity_bridge=False,
        anonymous_constant_added_to_M=False, scores=score_rows,
        Q_raw_zero_repeat=repeated_risk['Q_raw'],
        zero_repeat_Q_error=repeat_Q_error, zero_repeat_logit_error=repeat_logit_error,
        zero_repeat_parameter_equivalence_required=False,
        repeat_selection_score_gate='aggregate-four-fold-normalized-score<=1e-5',
        frozen_batch_serial_max_error=max(forward_errors), main_records=records,
        repeat_record=repeat_record,
        material_manifest=c.rel(directory/'material-manifest.json'),
        material_audit_files=len(material_manifest),
        timings=dict(prepare_seconds=prepare_seconds + slot_prepare_seconds,
            slot_prepare_seconds=slot_prepare_seconds, source_cloud_seconds=cloud_seconds,
            source_feature_seconds=source_feature_seconds, fit_seconds=fit_costs,
            zero_repeat_fit_seconds=repeat_seconds, seal_seconds=seal_costs,
            held_read_seconds=held_read_seconds, held_feature_seconds=held_feature_seconds,
            scoring_seconds=scoring_seconds, total_seconds=time.perf_counter() - started))
    path = c.OUT/'P1/tasks'/r['id']/K/f'fold-{fold}'/'engineering-receipt.json'
    c.write(path, result)
    c.note('TRC1_P1_fold_completed', role_id=r['id'], fold=int(fold), K=K,
           fits=4, receipt=c.rel(path))
    _PROBE_INPUTS = (models + [repeat_model], raw.detach())
    return result
