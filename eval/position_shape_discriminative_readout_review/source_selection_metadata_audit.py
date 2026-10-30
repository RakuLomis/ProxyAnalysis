"""Finite append-only PSD1 source-selection metadata audit; no tensor/table imports."""
from pathlib import Path
import collections
import hashlib
import json
import math
import os
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'outputs/position-shape-discriminative-readout-20261027/run-01'
TARGET = OUT/'verification/source-selection-metadata-audit.json'
SEEDS = [2026102701, 2026102702, 2026102703]
KAPPAS = [.25, 1., 4.]
inputs, checks = {}, []


def check(ok, description):
    checks.append(dict(check=description, passed=bool(ok)))
    if not ok:
        raise RuntimeError(description)


def digest(path):
    path = Path(path)
    if path.suffix.lower() not in {'.json', '.py'}:
        raise RuntimeError('Audit only opens JSON/source bytes: '+str(path))
    value = hashlib.sha256(path.read_bytes()).hexdigest()
    inputs[path.relative_to(ROOT).as_posix()] = value
    return value


def read(path, expected=None):
    path = Path(path); actual = digest(path)
    if expected is not None:
        check(actual == expected, 'SHA '+path.relative_to(ROOT).as_posix())
    return json.loads(path.read_text(encoding='utf-8-sig'))


def forbidden(path):
    key = str(path).lower().replace('\\', '/')
    name = key.rsplit('/', 1)[-1]
    return ('target-u' in key or '/heldout-visits/' in key or '/packages/h/' in key
            or name.startswith(('h-', 'h_')))


def choice(values):
    check(set(map(float, values)) == set(KAPPAS), 'three scalar kappa scores')
    check(all(math.isfinite(float(v)) for v in values.values()), 'finite scalar selection scores')
    best = min(map(float, values.values()))
    return max(float(k) for k, v in values.items() if float(v) <= best+1e-12)


def main():
    started = time.perf_counter()
    check(not TARGET.exists(), 'new audit record does not overwrite an old record')
    seal = read(OUT/'manifests/seal.json')
    cfg = read(OUT/'manifests/contract.json', seal['sha256'])
    roles = {v['id']: v for v in cfg['roles']}; sources = {v['id']: v for v in cfg['source_tasks']}
    pilots = cfg['pilot_role_ids']; psource = set(cfg['pilot_source_ids'])
    check(len(roles) == 60 and len(sources) == 120 and len(pilots) == 6 and len(psource) == 12,
          '60/120 registered scopes and 6/12 pilot membership')
    check(cfg['frequency_seeds'] == SEEDS and cfg['kappas'] == KAPPAS, 'unchanged three seeds and kappas')
    check(not any(cfg[k] for k in ['H_reads_allowed', 'H_pre_allowed', 'target_U_training_allowed',
                                  'source_query_pre_allowed', 'full_authorized']), 'forbidden capabilities remain disabled')
    check(not any(forbidden(key) for key in cfg['fixed']), 'no H/heldout/target-U payload authority')
    for sid in psource:
        s = sources[sid]; p = roles[s['parent_role_id']]
        check(s['parent_role_id'] in pilots and s['role_target'] == p['target'] == s['excluded_deployment']
              and s['query_deployment'] == s['target'] and s['target'] in p['sources'], 'source deployment identity '+sid)
        check(set(s['train_contents']).isdisjoint(s['validation_contents'])
              and set(s['train_contents']) | set(s['validation_contents']) == set(p['train_contents'])
              and (set(s['train_contents']) | set(s['validation_contents'])).isdisjoint(p['validation_contents']),
              'outer/inner content closure '+sid)
    stages = []
    for path in sorted((OUT/'stages').glob('P1_source_selection-*.json')):
        stage = read(path)
        if stage.get('passed') is True:
            stages.append((path, stage))
    check(len(stages) == 1, 'exactly one completed source-selection phase receipt')
    _, stage = stages[0]
    access_path = ROOT/stage['access_log']; access = read(access_path, stage['access_sha256'])
    check(access['stage'] == 'P1_source_selection' and access['status'] == 'complete'
          and access['actual_H_reads'] == 0 and access['target_U_training_numeric_reads'] == 0,
          'completed source phase reports no forbidden reads')
    reads = access['reads']
    check(not any(forbidden(row['path']) for row in reads), 'no forbidden path in complete recorded phase')
    query = [(i, row) for i, row in enumerate(reads) if row.get('source_query_authorized') is True]
    counts = collections.Counter(row['package'] for _, row in query)
    check(counts == {'source-query-post': 12, 'source-query-label': 12}, '24 exact query reads: 12 post and 12 labels')
    model_count, prediction_count, candidate_meta_count, role_summaries = 0, 0, 0, []
    post_columns = ['visit_id']+['Z167-POS_x'+str(j).zfill(3) for j in range(167)]
    label_columns = ['visit_id', 'content_id', 'label_id', 'protocol', 'is_U']
    for rid in pilots:
        task_ids = sorted([sid for sid in psource if sources[sid]['parent_role_id'] == rid],
                          key=lambda sid: sources[sid]['inner_index'])
        root = OUT/'selection'/rid
        done = read(root/'complete.json')
        model_path, pred_path = root/'models-complete.json', root/'predictions-complete.json'
        model = read(model_path, done['files'][model_path.relative_to(ROOT).as_posix()])
        pred = read(pred_path, done['files'][pred_path.relative_to(ROOT).as_posix()])
        chosen = read(root/'choices.json', done['files'][(root/'choices.json').relative_to(ROOT).as_posix()])
        check(done['models'] == model['models'] == 36 and done['rows'] == pred['rows'] == 864
              and done['role_id'] == model['role_id'] == pred['role_id'] == chosen['role_id'] == rid,
              'role candidate/prediction counts and identity '+rid)
        check(model['source_task_ids'] == pred['source_task_ids'] == chosen['source_task_ids'] == task_ids
              and model['source_query_values_consumed'] is False and pred['query_labels_read'] is False,
              'role source membership and barrier declaration '+rid)
        check(pred['models_complete_sha256'] == digest(model_path), 'model to prediction SHA binding '+rid)
        expected = {(sid, ref, seed, kappa) for sid in task_ids for ref in ['RR', 'S']
                    for seed in SEEDS for kappa in KAPPAS}
        actual = {(v['source_task_id'], v['reference'], int(v['seed']), float(v['kappa'])) for v in model['registry']}
        check(len(model['registry']) == len(actual) == 36 and actual == expected, 'full two-task/risk/seed/kappa registry '+rid)
        for item in model['registry']:
            path = ROOT/item['path']; side = path.with_suffix('.json'); key = side.relative_to(ROOT).as_posix()
            meta = read(side, model['files'][key]); log = meta['optimizer']
            check(meta['source_task_id'] == item['source_task_id'] and meta['parent_role_id'] == rid
                  and meta['reference'] == item['reference'] and meta['seed'] == item['seed']
                  and meta['kappa'] == item['kappa'] and meta['sha256'] == item['sha256'] == model['files'][item['path']],
                  'candidate metadata and payload digest references '+key)
            check(log['accepted'] and log['dimensions'] == 231 and log['row_count'] in [96, 336]
                  and log['max_gradient'] <= 1e-5 and log['objective_replay_error'] < 1e-10
                  and log['gradient_replay_error'] < 1e-10 and float(log['t']) == float(roles[rid]['ptp_t']),
                  'saved original-coordinate numerical acceptance '+key)
            candidate_meta_count += 1
        check(chosen['seeds'] == SEEDS and chosen['kappas'] == KAPPAS and chosen['per_seed_choice'] is False
              and chosen['conditional_on_historical_t'] is True, 'one cross-seed kappa choice per policy '+rid)
        shared, ref_values = chosen['scores_shared'], chosen['scores_reference']
        for kappa in KAPPAS:
            key = str(float(kappa))
            check(abs(float(shared[key])-.5*(float(ref_values['RR'][key])+float(ref_values['S'][key]))) <= 1e-14,
                  'equal RR/S shared scalar selector '+rid+'/'+key)
        expected_choice = dict(kappa_shared=choice(shared), kappa_RR=choice(ref_values['RR']), kappa_S=choice(ref_values['S']))
        check(chosen['choices'] == done['choices'] == expected_choice, 'deterministic finite kappa/tie policy '+rid)
        role_query = [(i, row) for i, row in query if row['role_id'] == rid]
        for sid in task_ids:
            q = [(i, row) for i, row in role_query if row['source_task_id'] == sid]
            check(len(q) == 2 and {v['package'] for _, v in q} == {'source-query-post', 'source-query-label'},
                  'one post and one label read per source task '+sid)
            post = next((i, v) for i, v in q if v['package'] == 'source-query-post')
            label = next((i, v) for i, v in q if v['package'] == 'source-query-label')
            check(post[0] < label[0], 'post precedes label in recorded phase order '+sid)
            for kind, (_, record) in [('post', post), ('label', label)]:
                marker = model_path if kind == 'post' else pred_path
                entry = cfg['packages'][sid]['source-query-'+kind]
                check(record['path'] == entry['path'] and record['sha256'] == entry['sha256']
                      and record['barrier'] == marker.relative_to(ROOT).as_posix()
                      and record['barrier_sha256'] == digest(marker) and record['rows'] == 24
                      and record['columns'] == (post_columns if kind == 'post' else label_columns)
                      and record['role_target'] == roles[rid]['target']
                      and record['query_deployment'] == sources[sid]['query_deployment'],
                      'query exact input fields/barrier/identity '+sid+'/'+kind)
        post_order = [i for i, v in role_query if v['package'] == 'source-query-post']
        label_order = [i for i, v in role_query if v['package'] == 'source-query-label']
        check(max(post_order) < min(label_order), 'all role post inputs precede every role label read '+rid)
        model_count += 36; prediction_count += 864
        role_summaries.append(dict(role_id=rid, source_task_ids=task_ids, models=36,
            prediction_rows=864, choices=chosen['choices'], parent_t=chosen['parent_t']))
    check(model_count == candidate_meta_count == 216 and prediction_count == 5184, 'complete 216/5184 pilot source scope')
    # Record the exact frozen source implementing the audited barriers/selectors.
    source_manifest = ROOT/cfg['source_manifest']
    manifest = read(source_manifest, cfg['source_manifest_sha256'])
    for path, expected in manifest['snapshot_files'].items():
        if Path(path).name in {'common.py', 'contract.py', 'capabilities.py', 'source_select.py'}:
            check(digest(ROOT/path) == expected, 'audited frozen execution source '+path)
    result = dict(passed=True, audit='PSD1-source-selection-finite-metadata-audit-v1',
        roles=60, source_tasks=120, pilot_roles=6, pilot_source_tasks=12,
        source_candidate_models=216, source_prediction_rows=5184, source_query_reads=24,
        query_read_counts=dict(counts), candidate_metadata_count=candidate_meta_count,
        phase_read_records=len(reads), phase_access_log=access_path.relative_to(ROOT).as_posix(),
        scope_checks='parent/source closure, 2 risks x 3 seeds x 3 kappas, exact source package and fields',
        role_summaries=role_summaries, checks=checks, input_sha256=dict(sorted(inputs.items())),
        audit_script=Path(__file__).resolve().relative_to(ROOT).as_posix(),
        audit_script_sha256=digest(Path(__file__)), seconds=time.perf_counter()-started,
        tensor_reads=0, Parquet_reads=0, actual_H_reads=0, target_U_training_numeric_reads=0,
        new_fits=0, old_files_modified=False,
        limitations=['Metadata and recorded access order audit, not an operating-system read trace.',
                     'Tensor/Parquet bytes are not opened; their saved digest references are checked for consistency.',
                     'Saved CE scalars and their finite selector are checked; source CE is not independently recomputed.'])
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    temporary = TARGET.with_name(TARGET.name+'.'+uuid.uuid4().hex+'.tmp')
    with temporary.open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        handle.write('\n'); handle.flush(); os.fsync(handle.fileno())
    if TARGET.exists():
        raise RuntimeError('Append-only audit destination already exists')
    os.rename(temporary, TARGET)
    print(json.dumps(dict(passed=True, output=str(TARGET), models=model_count,
        predictions=prediction_count, query_reads=dict(counts), checks=len(checks),
        seconds=time.perf_counter()-started), ensure_ascii=False))


if __name__ == '__main__':
    main()
