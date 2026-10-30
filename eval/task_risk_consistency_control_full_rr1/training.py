"""TRC1 full fixed-candidate students and full-C endpoints.

Only this new coordinator is written here.  The fold materials, original NR2
student, frozen generation and post-release objective modules stay unchanged.
No query, H, target-U package reader or classifier selection exists here.
"""
from __future__ import annotations

from pathlib import Path
import time

import numpy as np
import torch

import common as c
import fold_materials
import frozen
import objectives
import student


def _sync():
    torch.cuda.synchronize()


def _deltas():
    values = c.tensor([v['delta'] for v in c.contract()['candidates']])
    c.require(tuple(values.shape) == (25, 12), 'TRC1 full25 delta schema')
    return values


def _clouds(bundle, pool, key):
    pre, flow = bundle['source_pre'], bundle['source_pre_flow']
    c.require(pre.visit_token.is_unique and set(pre.visit_token.astype(str)) ==
              set(flow.local_visit.astype(str)), 'TRC1 source parent identity changed')
    groups = {str(visit): values.reset_index(drop=True)
              for visit, values in flow.groupby('local_visit', sort=False)}
    values, audits = [], []
    for i, visit in enumerate(pre.visit_token.astype(str)):
        c.guard()
        value = frozen.make_visit(pool, groups[visit], 8, 'classification-train', key)
        c.require(value['local_visit'] == visit and value['key'] == key and
                  value['purpose'] == 'classification-train' and value['zero_replay']['passed'],
                  'TRC1 source cloud replay/key changed')
        values.append(value)
        audits.append(dict(parent_order=i, local_visit=visit, content_token=value['content_token'],
            connections=value['connections'], views=8, key=key, purpose='classification-train',
            input_sha256=value['input_sha256'], zero_replay=value['zero_replay'],
            audit=value['audit'], zscale=value['zscale'].detach().cpu().tolist()))
    return values, audits


def _save_material(directory, bundle, slot, candidate_id, K):
    c.write(directory/f'candidate-{candidate_id}-materials.json', dict(
        candidate_id=candidate_id, K=K, training_fingerprint=slot['training_fingerprint'],
        row_fingerprint=slot['row_fingerprint'], provenance=slot['provenance']))
    if candidate_id == 0:
        c.save(slot['row_metadata'], directory/'slot-zero-row-metadata.parquet')
        c.write(directory/'slot-smallstats.json', slot['smallstats'])
        c.write(directory/'scope.json', bundle['scope'])


def _save_model(r, fold, K, i, slot, model, proof, directory):
    c.require(proof.get('accepted') is True, 'TRC1 unaccepted student cannot be sealed')
    key = r['id'] if fold is None else 'TRC1-fold-v1|'+r['id']+'|fold='+str(fold)
    receipt = c.put(directory/f'candidate-{i}.pt', model,
        role_id=r['id'], kind=r['kind'], fold=fold, K=K, candidate_id=i,
        repeat=False, delta=c.contract()['candidates'][i]['delta'], optimizer=proof,
        training_fingerprint=slot['training_fingerprint'], row_fingerprint=slot['row_fingerprint'],
        t=4., source_training_key=key, held_used_for_fit=False)
    return dict(receipt, role_id=r['id'], kind=r['kind'], fold=fold, K=K,
        candidate_id=i, repeat=False, accepted=True, reused=False,
        training_fingerprint=slot['training_fingerprint'], row_fingerprint=slot['row_fingerprint'],
        delta=c.contract()['candidates'][i]['delta'])


def _load_authorized(path, purpose):
    path = Path(path)
    if not path.is_absolute():
        path = c.ROOT/path
    info = c.read_json(path.with_suffix('.json'))
    expected = c._ASSETS.get(c.rel(path))
    c.require(isinstance(expected, str) and expected == info.get('sha256'),
              'TRC1 reusable model payload lacks inherited SHA authority')
    c.checked(path, expected, purpose)
    return torch.load(path, map_location=c.device(), weights_only=True), info


def _reuse_engineering(r, fold, K, i, slot, old, directory):
    """Actual original-objective replay, not merely old audit qualification."""
    model, info = _load_authorized(old['path'], 'TRC1-P3-engineering-model-replay')
    expected = dict(role_id=r['id'], kind=r['kind'], fold=fold, K=K,
                    candidate_id=i, repeat=False, t=4., held_used_for_fit=False)
    c.require(all(info.get(k) == value for k, value in expected.items()) and
              info['delta'] == c.contract()['candidates'][i]['delta'] and
              info['training_fingerprint'] == slot['training_fingerprint'] and
              info['row_fingerprint'] == slot['row_fingerprint'] and
              info['optimizer']['accepted'], 'TRC1 engineering endpoint is not compatible')
    value, _, replay = student.audit_replay(model, slot)
    c.require(abs(float(value)-float(info['optimizer']['objective'])) <= 1e-10,
              'TRC1 engineering endpoint original risk replay changed')
    receipt = dict(old, role_id=r['id'], kind=r['kind'], fold=fold, K=K,
        candidate_id=i, repeat=False, accepted=True, reused=True,
        replay=replay, training_fingerprint=slot['training_fingerprint'],
        row_fingerprint=slot['row_fingerprint'], delta=c.contract()['candidates'][i]['delta'])
    c.write(directory/f'candidate-{i}-engineering-reuse.json', dict(receipt,
        passed=True, new_fit=False, numerical_replay=True,
        original_objective_difference=abs(float(value)-float(info['optimizer']['objective']))))
    return model, receipt


def run_fold(r, fold, K, reuse_index=None):
    """Fit/replay all train-feasible students before opening this fold's held C.

    reuse_index keys are (role_id, fold, K, candidate_id), containing only the
    separately authenticated192 engineering *main* candidates, never repeats.
    """
    started = time.perf_counter()
    c.guard(); c.set_fit_scope(r, fold, K)
    directory = c.OUT/'P3/folds'/r['id']/K/f'fold-{fold}'
    t = time.perf_counter(); bundle = fold_materials.build(r, fold); pool = c.pool(r, K, fold)
    prepare_seconds = time.perf_counter()-t
    key = 'TRC1-fold-v1|'+r['id']+'|fold='+str(fold)
    t = time.perf_counter(); clouds, audits = _clouds(bundle, pool, key); _sync()
    cloud_seconds = time.perf_counter()-t
    c.write(directory/'source-cloud-audits.json', dict(key=key, purpose='classification-train',
        ordered_visits=audits, latent_matrices_saved=False, candidate_matrices_saved=False))
    deltas = _deltas()
    t = time.perf_counter()
    with torch.no_grad():
        values, train_audits = frozen.summarize_clouds(clouds, deltas)
    _sync(); source_feature_seconds = time.perf_counter()-t
    c.require(tuple(values.shape) == (25, len(bundle['pre']), 8, 167) and
              len(train_audits) == 25 and train_audits[0]['feasible'],
              'TRC1 full source summary shape/zero feasibility')
    c.register_candidates(r, fold, K, {i: audit for i, audit in enumerate(train_audits)})
    models, records, fit_seconds, reused = {}, [], [], 0
    zero_row = None
    for i in range(25):
        c.guard()
        if not train_audits[i]['feasible']:
            c.write(directory/f'candidate-{i}-unavailable.json', dict(candidate_id=i,
                stage='source-training-decoder', available=False, audit=train_audits[i],
                unavailable_for_both_M_and_Q=True, clipping=False, retries=0))
            continue
        c.require(bool(torch.isfinite(values[i]).all()), 'TRC1 feasible source candidate nonfinite')
        slot = fold_materials.slot(bundle, values[i].reshape(-1, 167), K, i)
        zero_row = zero_row or slot['row_fingerprint']
        c.require(slot['row_fingerprint'] == zero_row, 'TRC1 candidates changed row composition')
        _save_material(directory, bundle, slot, i, K)
        old = (reuse_index if reuse_index is not None else
               getattr(c, 'reuse_candidates', {})).get((r['id'], fold, K, i))
        t = time.perf_counter()
        if old is not None:
            model, receipt = _reuse_engineering(r, fold, K, i, slot, old, directory)
            reused += 1
        else:
            model, proof = student.fit(slot, dict(role_id=r['id'], kind=r['kind'],
                fold=fold, K=K, candidate_id=i, repeat=False))
            receipt = _save_model(r, fold, K, i, slot, model, proof, directory)
        _sync(); fit_seconds.append(time.perf_counter()-t)
        models[i] = model; records.append(receipt)
        del slot
    c.require(0 in models, 'TRC1 full zero teacher missing')
    c.write(directory/'training-candidates-sealed.json', dict(passed=True,
        role_id=r['id'], fold=fold, K=K, records=records, train_audits=train_audits,
        training_feasible_candidate_ids=sorted(models), before_held_release=True))
    # common independently validates all25 registered candidate outcomes and
    # seals accepted original/reused endpoints before opening held real post.
    c.release_held(r, fold, K, records)
    t = time.perf_counter(); held = c.read_held(r, fold)
    targets = c.mean_targets(r, K, fold); held_clouds = c.held_clouds(r, K, fold)
    held_read_seconds = time.perf_counter()-t
    t = time.perf_counter()
    with torch.no_grad():
        held_values, held_audits = frozen.summarize_clouds(held_clouds, deltas)
    _sync(); held_feature_seconds = time.perf_counter()-t
    c.require(len(held_audits) == 25 and held_audits[0]['feasible'],
              'TRC1 held zero decoder must remain feasible')
    scores = []
    t = time.perf_counter()
    for i in range(25):
        c.guard()
        available = i in models and held_audits[i]['feasible']
        row = dict(candidate_id=i, delta=c.contract()['candidates'][i]['delta'],
            available=bool(available), source_decoder_audit=train_audits[i],
            held_decoder_audit=held_audits[i])
        if available:
            # These two paths intentionally never interchange their teachers.
            # Mean sees only the same-fold same-K zero student.
            risk = objectives.risk(r, models[i], held)
            mean = objectives.mean_loss(models[0], held_values[i], held_clouds, targets, K)
            row.update(risk)
            row.update({k: v for k, v in mean.items() if k not in {'held_contents', 'labels_used'}})
            row.update(M_teacher_frozen_candidate_id=0,
                       held_label_usage='CE only after all fold models sealed')
        scores.append(row)
    _sync(); scoring_seconds = time.perf_counter()-t
    result = dict(passed=True, role_id=r['id'], kind=r['kind'], fold=fold, K=K,
        role_target=r.get('role_target', r['target']), deployment=r['target'],
        main_candidates=25, training_feasible=len(models),
        jointly_available=sum(v['available'] for v in scores), physical_fits=len(models)-reused,
        reused_engineering_endpoints=reused, independent_zero_repeats=0,
        source_parents=len(bundle['pre']), source_connections=len(bundle['flow']),
        held_contents=int(held.content_id.nunique()), held_visits=len(held),
        source_cloud_key=key, source_cloud_purpose='classification-train',
        fixed_zero_teacher=True, query_reads=0, H_reads=0,
        target_U_training_numeric_reads=0, held_before_model_seal=False,
        G_target_identity_bridge=False, anonymous_constant_added_to_M=False,
        scores=scores, main_records=records, selected_delta=None,
        timings=dict(prepare_seconds=prepare_seconds, source_cloud_seconds=cloud_seconds,
            source_feature_seconds=source_feature_seconds, fit_seconds=fit_seconds,
            held_read_seconds=held_read_seconds, held_feature_seconds=held_feature_seconds,
            scoring_seconds=scoring_seconds, total_seconds=time.perf_counter()-started))
    c.write(directory/'receipt.json', result)
    c.progress('P3_fold_complete', role_id=r['id'], fold=fold, K=K,
               new_fits=result['physical_fits'], reused=reused)
    return result


def _old_zero(r, K, slot, directory):
    old = c.old_zero_record(r, K)
    path = c.ROOT/old['model_path']
    c.require(path == c.OLD/'models/outer'/r['id']/('CC-'+K+'-V.pt') and
              old['metadata_path'] == c.rel(path.with_suffix('.json')) and
              float(old['expected_t']) == 4., 'TRC1 old zero alias routing changed')
    model, info = _load_authorized(path, 'TRC1-full-C-zero-old-alias-replay')
    c.require(info.get('optimizer', {}).get('accepted') is True and float(info['t']) == 4.
              and info.get('training_fingerprint') == slot['training_fingerprint'],
              'TRC1 expected old outer-zero alias not compatible; stop rather than refit')
    value, _, replay = student.audit_replay(model, slot)
    c.require(abs(float(value)-float(info['optimizer']['objective'])) <= 1e-10,
              'TRC1 old zero alias original objective changed')
    receipt = dict(path=c.rel(path), sidecar=c.rel(path.with_suffix('.json')),
        sha256=info['sha256'], role_id=r['id'], kind=r['kind'], fold=None, K=K,
        candidate_id=0, repeat=False, accepted=True, reused=True, alias=True,
        training_fingerprint=slot['training_fingerprint'], row_fingerprint=slot['row_fingerprint'],
        delta=[0.]*12, replay=replay, original_optimizer=info['optimizer'])
    c.write(directory/'candidate-0-old-zero-alias.json', dict(receipt,
        passed=True, refitted=False, full_C_key=r['id']))
    return model, receipt


def run_final(r, selection):
    """Rebuild full-C small slots; physical dedup by exact selected candidate.

    The original full-C sampler key is role_id (not the fold key).  Every
    selected-zero logical endpoint points to the same accepted Z tensor bytes.
    """
    c.require(selection['passed'] and selection['role_id'] == r['id'],
              'TRC1 final fit selection role mismatch')
    output = {}
    for K in ['P', 'G']:
        c.guard(); c.set_fit_scope(r, None, K)
        directory = c.OUT/'P3/final'/r['id']/K
        bundle = fold_materials.build(r, None); pool = c.pool(r, K, None)
        clouds, audits = _clouds(bundle, pool, r['id'])
        c.write(directory/'source-cloud-audits.json', dict(key=r['id'],
            purpose='classification-train', ordered_visits=audits,
            same_key_as_original_CC1=True, latent_matrices_saved=False))
        arm_ids = {name+'-'+K: int(selection['choices'][name+'-'+K]['candidate_id'])
                   for name in ['Z', 'M', 'R']}
        unique = sorted(set(arm_ids.values()))
        c.require(unique[0] == 0 and all(i in range(25) for i in unique),
                  'TRC1 full-C selected candidate identity')
        deltas = c.tensor([c.contract()['candidates'][i]['delta'] for i in unique])
        with torch.no_grad():
            values, decode = frozen.summarize_clouds(clouds, deltas)
        c.require(all(v['feasible'] for v in decode) and bool(torch.isfinite(values).all()),
                  'TRC1 selected full-C candidate became infeasible; no posthoc reselection')
        physical = {}
        for offset, i in enumerate(unique):
            slot = fold_materials.slot(bundle, values[offset].reshape(-1, 167), K, i)
            _save_material(directory, bundle, slot, i, K)
            # The registration fixes56 t=4 outer aliases and4 t=1 roles.
            # Source tasks never reuse their old two-thirds-generation model.
            if i == 0 and r['kind'] == 'outer':
                chosen = c.read_json(c.PQ2/'selection'/r['id']/'choices.json')
                old_t = float(chosen['choices']['Z167-POS']['t'])
                c.require(old_t in {1., 4.}, 'TRC1 registered old outer t composition changed')
            else:
                old_t = None
            if i == 0 and old_t == 4.:
                model, record = _old_zero(r, K, slot, directory)
            else:
                model, proof = student.fit(slot, dict(role_id=r['id'], kind=r['kind'],
                    fold=None, K=K, candidate_id=i, repeat=False))
                record = _save_model(r, None, K, i, slot, model, proof, directory)
            physical[i] = record
            del slot, model
        for arm, i in arm_ids.items():
            record = dict(physical[i], arm=arm, selected_candidate_id=i,
                exact_selected_zero_alias=i == 0, logical_alias=True,
                source_cloud_key=r['id'], source_cloud_purpose='classification-train',
                input_interface='post-only POS167', t=4., M=8, beta=.1)
            c.write(c.OUT/'P3/models'/r['kind']/r['id']/(arm+'.json'), record)
            output[arm] = record
        c.write(directory/'complete.json', dict(passed=True, role_id=r['id'], K=K,
            selected_ids=arm_ids, physical_candidate_ids=unique,
            new_physical_fits=sum(not v.get('reused', False) for v in physical.values()),
            old_zero_aliases=sum(v.get('reused', False) for v in physical.values()),
            endpoints={arm: output[arm] for arm in arm_ids},
            query_reads=0, H_reads=0, target_U_training_numeric_reads=0))
        c.release_final_scope(r, K, [output[arm] for arm in arm_ids])
    c.write(c.OUT/'P3/models'/r['kind']/r['id']/'complete.json', dict(passed=True,
        role_id=r['id'], kind=r['kind'], endpoints=output, logical_endpoints=6,
        selection_sealed_before_final_fit=True, query_reads=0, H_reads=0))
    return output
