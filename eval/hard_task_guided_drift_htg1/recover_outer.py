"""Authenticate the one HTG1 outer role interrupted during its final seal."""

import json
from math import isfinite

from . import run


c = run.c
ROLE = 'main/f0/shadowsocks/G0/outer'
META_SHA = 'ce28afbe4a51cd314a821b8d6809cd32ca42025c18c709fa0707aed1bb7ce199'
OLD_SHA = {
    'stop.json': '29de5e69925ecb2c6bdc2bf6e506e5179c80ad22ade23c814c05cf6851b4e9bd',
    'progress.json': '53c916ca127a9aa7c3290096a2df9cea102cd0aa2c98f4af807e30f306db458c',
    'contract.json': '8f04737dc811314339c6d5c15e8c50787fd6614872a50b8c79a4a74807e493e6',
    'source-complete.json': '0e73e953b8afa0ce9399d7e7af5878f9352e2dba3922db2b0fd4bcaec62c1005',
    'stop-access-log.jsonl': '68d36e9c25ed3eb5d225360206fa532076728600a8bf1c13cbdd8e396c701a6b',
}
RECORD_SHA = '1b9439c0cb6e7b93bc9ac1d4291588ef5164863d00adad38187f7f0c9cf8f1e6'
FORBIDDEN = ('actual_H_reads', 'H_reads', 'H_pre_reads', 'query_pre_reads', 'target_U_training_numeric_reads')


def _read_old(path):
    return c.auth_json(path, OLD_SHA[path.name], 'HTG1 exact archived recovery control')


def _role_home(attempt):
    return attempt/'roles'/c.digest(ROLE)[:20]


def _descriptor(attempt, name):
    return dict(path=c.rel(attempt/name), sha256=OLD_SHA[name])


def prior_activity(old_attempt, meta_desc, meta_seal, hard, forecast):
    """Continue the latest charged clock, with the same approved source policy."""
    c.require(old_attempt == run.OUT/'outer/a01' and hard == 21600 and forecast == 17280
              and meta_desc == dict(path=c.rel(run.OUT/'meta/a01/complete.json'), sha256=META_SHA),
              'HTG1 registered a01 stop, fixed META seal and unchanged approved budget')
    stop = _read_old(old_attempt/'stop.json')
    progress = _read_old(old_attempt/'progress.json')
    contract = _read_old(old_attempt/'contract.json')
    c.require(stop['passed'] is False and stop['error_type'] == 'TypeError'
              and stop['error'] == progress['reason'] == "'WindowsPath' object is not subscriptable"
              and "c.ROOT[e['complete']['path']]" in stop['traceback']
              and stop['stage'] == progress['failed_stage'] == 'P3-C16-training'
              and progress['stage'] == 'stopped' and progress['experiment'] == 'HTG1',
              'HTG1 exact pre-role-seal failure signature')
    c.require(contract['passed'] is True and contract['stage'] == 'full-outer'
              and contract['experiment'] == 'HTG1' and contract['policies'] == meta_desc
              and contract['plan'] == c.descriptor(run.PLAN)
              and contract['source'] == _descriptor(old_attempt, 'source-complete.json')
              and contract['actual_H_post_allowed'] == 'after all models'
              and contract['actual_H_labels_allowed'] == 'after all predictions'
              and all(contract[k] is False for k in (
                  'actual_H_pre_allowed', 'query_pre_allowed', 'target_U_training_numeric_allowed'))
              and all(d['hard_seconds'] == hard and d['forecast_seconds'] == forecast
                      for d in (contract, progress, meta_seal))
              and contract['reserve_seconds'] == progress['reserve_seconds'] == run.RESERVE,
              'HTG1 same plan, source, data permissions and budgets')
    c.checked(old_attempt/'source-complete.json', OLD_SHA['source-complete.json'], 'HTG1 archived source seal')
    c.verify_receipt(old_attempt/'source-complete.json')
    blocked = ('complete.json', 'models-complete.json', 'model-registry.json', 'evaluation', 'statistics')
    c.require(not any(c.fs(old_attempt/name).exists() for name in blocked)
              and not c.fs(_role_home(old_attempt)/'complete.json').exists(),
              'HTG1 a01 halted before role and H release barriers')
    values = (contract['inherited_seconds'], stop['activity_seconds'], progress['activity_seconds'])
    c.require(all(isfinite(x) for x in values) and
              meta_seal['activity_seconds'] == values[0] <= values[1] <= values[2] < forecast,
              'HTG1 monotone inherited activity includes original stop closeout')
    return values[2]


def _checked_path(desc, expected, why):
    c.require(desc['path'] == c.rel(expected), 'HTG1 exact recovery path for '+why)
    c.checked(c.ROOT/c.canonical(desc['path']), desc['sha256'], 'HTG1 recovery '+why)
    return expected


def _sealed_member(seal, path, why):
    desc = dict(path=c.rel(path), sha256=seal['files'][c.rel(path)])
    _checked_path(desc, path, why)
    return desc


def _verify_head(home, endpoint):
    arm = endpoint['arm']
    head = home/'heads'/arm
    mark = _checked_path(endpoint['complete'], head.with_suffix('.complete.json'), 'LR receipt')
    seal = c.verify_receipt(mark)
    model_path, side_path = head.with_suffix('.pt'), head.with_suffix('.json')
    model = _sealed_member(seal, model_path, 'opaque LR state')
    _sealed_member(seal, side_path, 'LR sidecar')
    side = c.read(side_path)
    audit = side['audit']
    c.require(set(seal['files']) == {c.rel(model_path), c.rel(side_path)}
              and seal['role_id'] == side['role_id'] == endpoint['role_id'] == ROLE
              and seal['arm'] == side['arm'] == arm and side['passed'] is True
              and side['model'] == endpoint['model'] == model and side['audit'] == endpoint['audit']
              and side['accepted'] and side['optimization']['accepted'] and audit['accepted']
              and audit['dimensions'] == 167 and audit['row_count'] == 7552 and audit['local_dimensions'] == 0
              and audit['lambda_x'] == .0025 and audit['bias_regularized'] is False
              and 0 <= audit['max_gradient'] <= 1e-5
              and 0 <= audit['objective_replay_error'] < 1e-10
              and 0 <= audit['gradient_replay_error'] < 1e-10, 'HTG1 unchanged recovered LR numeric gate')


def _verify_pair(old, desc, spec):
    from . import inventory

    path = c.ROOT/c.canonical(desc['path'])
    c.require(path.parent.parent == old/'generators' and path.name == 'complete.json'
              and spec['fits'] is None, 'HTG1 original first-role local generator receipt')
    _checked_path(desc, path, 'generator pair')
    c.verify_receipt(path)
    for fit in inventory._pair(desc, path.parent.name, spec['scope']).values():
        c.verify_receipt(c.ROOT/c.canonical(fit['complete']['path']))


def _verify_physical(old, home, desc, spec, meta_desc):
    score_path = _checked_path(desc, home/'physical-scores.json', 'C4 score')
    score = c.read(score_path)
    marker = _checked_path(score['forecast'], home/'physical-forecast-complete.json', 'C4 forecast receipt')
    seal = c.verify_receipt(marker)
    proof_path = home/'physical-forecast.json'
    _sealed_member(seal, proof_path, 'C4 pre-truth forecast metadata')
    proof = c.read(proof_path)
    expected = {'Phys-P', 'Task-P', 'Phys-Perm', 'Task-Perm'}
    c.require(seal['stage'] == 'HTG1-outer-physical-forecast' and seal['experiment'] == 'HTG1'
              and score['passed'] is True and proof['passed'] is True
              and seal['role_id'] == score['role_id'] == proof['role_id'] == ROLE
              and seal['truth_decoded'] is False and proof['truth_decoded'] is False
              and score['truth_visits'] == 16 and score['fitted_kernels'] == 2
              and proof['policy_seal'] == meta_desc and proof['train'] == spec['train'] and proof['held'] == spec['held']
              and set(proof['forecast_sha256']) == set(score['arms']) == expected
              and all(row['generation']['passed'] is True and row['generation']['draws'] == 64
                      and row['generation']['retry_count'] == 0 for row in score['arms'].values()),
              'HTG1 unchanged independent pre-truth C4 forecast and hard output audit')
    packed = home/'physical-hard-forecasts.pt'
    _checked_path(proof['payload'], packed, 'opaque hard forecasts')
    _verify_pair(old, proof['fit'], spec)
    c.require(set(seal['files']) == {c.rel(proof_path), c.rel(packed), proof['fit']['path']}
              and all(seal['files'].get(d['path']) == d['sha256'] for d in (proof['fit'], proof['payload'])),
              'HTG1 C4 forecast bound to both model pair and opaque draw bytes')
    return score['forecast']


def _physical_event(old, progress, meta_desc, forecast):
    journal = old/'stop-access-log.jsonl'
    path = c.checked(journal, OLD_SHA[journal.name], 'HTG1 immutable interrupted access journal')
    events = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    c.require(bool(events) and [e['sequence'] for e in events] == list(range(1, len(events)+1))
              and len({e['session_id'] for e in events}) == 1
              and all(e['process_id'] == progress['pid'] for e in events)
              and not any(e.get(k, 0) for e in events for k in FORBIDDEN)
              and not any(e['operation'].startswith('HTG1_H_') or
                          'barrier_verified' in e['operation'] for e in events),
              'HTG1 continuous original access log with H and prohibited data closed')
    reads = [e for e in events if e['operation'] == 'HTG1_outer_training_projection']
    strong = [e for e in events if e['operation'] == 'HTG1_outer_strong_replay']
    physical = [e for e in events if e['operation'] == 'HTG1_outer_physical_truth_release']
    truth = [e for e in reads if e['purpose'] == 'sealed-physical-C4-truth']
    c.require(len(reads) == 9 and len(strong) == len(physical) == len(truth) == 1
              and all(e['role_id'] == ROLE for e in [*reads, *strong, *physical])
              and all(e['filtered_before_numeric_materialization'] and e['policy_seal'] == meta_desc for e in reads)
              and physical[0]['receipt'] == forecast and physical[0]['sequence'] < truth[0]['sequence'],
              'HTG1 exactly one first-role C4 read after its committed forecast')
    return physical[0], len(events)


def restore_role(old_attempt, attempt, book, meta_desc, hard, forecast):
    """Verify the five existing heads and C12/C16 artifacts, then write one new role seal."""
    from . import outer_tasks

    progress = _read_old(old_attempt/'progress.json')
    contract = _read_old(old_attempt/'contract.json')
    home = _role_home(old_attempt)
    current = c.read(attempt/'contract.json')
    c.require(old_attempt == run.OUT/'outer/a01' and attempt != old_attempt
              and current['policies'] == contract['policies'] == meta_desc
              and current['roles'] == contract['roles'] == sorted(book['outer_roles'])
              and current['roles'][0] == ROLE and list(c.fs(home.parent).iterdir()) == [c.fs(home)]
              and current['hard_seconds'] == hard and current['forecast_seconds'] == forecast,
              'HTG1 reuse exactly the first interrupted role under its original roster and policy')
    specs = book['outer_kernel_scopes'][ROLE]
    record = home/'record.json'
    payload = c.auth_json(record, RECORD_SHA, 'HTG1 pinned first-role record before interrupted role seal')
    c.require(payload['passed'] is True and payload['role_id'] == ROLE
              and all(payload.get(k, 0) == 0 for k in FORBIDDEN)
              and payload['new_C16_fits'] == 2 and payload['K00_residual_loco_fits'] == 16
              and [row['arm'] for row in payload['endpoints']] == list(outer_tasks.TRAINED_ARMS),
              'HTG1 original first-role result and endpoint roster')
    for endpoint in payload['endpoints']:
        _verify_head(home, endpoint)
    _verify_pair(old_attempt, payload['full_pair'], specs['C16'])
    physical = _verify_physical(old_attempt, home, payload['physical'], specs['C12'], meta_desc)
    event, event_count = _physical_event(old_attempt, progress, meta_desc, physical)
    proof = _role_home(attempt)/'recovery-complete.json'
    parents = {name: _descriptor(old_attempt, name) for name in OLD_SHA}
    c.seal(proof, [record, *[old_attempt/name for name in OLD_SHA]], experiment='HTG1',
           stage='HTG1-outer-recovered-role-provenance', role_id=ROLE, original_controls=parents,
           original_record=dict(path=c.rel(record), sha256=RECORD_SHA), policies=meta_desc,
           physical_event=event, journal_events=event_count, reused_heads=5, reused_kernel_fits=4,
           reused_physical_panels=1, tensor_decodes=0, actual_H_reads=0)
    c.verify_receipt(proof)
    provenance = c.descriptor(proof)
    row = outer_tasks.seal_role(proof.parent, payload, record, recovered_from=provenance)
    return row, dict(passed=True, role_id=ROLE, provenance=provenance, old_controls=parents,
                     physical_event=event, original_journal_events=event_count, reused_heads=5,
                     reused_kernel_fits=4, reused_physical_panels=1, tensor_decodes=0)
