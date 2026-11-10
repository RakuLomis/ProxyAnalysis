"""Synthetic regression for the real outer role receipt interface."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from . import outer_tasks, run


c = run.c


def _fixture(home):
    rid = 'synthetic/f0/example/G0/outer'
    pair = home/'pair-complete.json'
    c.seal(pair, [], passed_scope='synthetic-C16')
    endpoints = []
    for arm in outer_tasks.TRAINED_ARMS:
        member = home/'heads'/(arm+'.complete.json')
        c.seal(member, [], role_id=rid, arm=arm)
        endpoints.append(dict(role_id=rid, arm=arm, complete=c.descriptor(member)))
    forecast = home/'physical-forecast-complete.json'
    c.seal(forecast, [], role_id=rid)
    physical = home/'physical-scores.json'
    c.immutable(physical, dict(passed=True, role_id=rid, forecast=c.descriptor(forecast)))
    return dict(passed=True, role_id=rid, actual_H_reads=0, full_pair=c.descriptor(pair),
                endpoints=endpoints, physical=c.descriptor(physical))


def engineering():
    """Run real path resolution and seal readback with a separate synthetic journal."""
    io = c._io
    with patch.multiple(io, _clock=None, _events=[], _hashes={}, OUT=run.OUT):
        c.ensure_directory(run.OUT)
        with TemporaryDirectory(prefix='synthetic-role-seal-', dir=c.fs(run.OUT)) as temp:
            root = Path(temp)
            home = root/'fresh'
            payload = _fixture(home)
            record = home/'record.json'
            c.immutable(record, payload)
            result = outer_tasks.seal_role(home, payload, record)
            mark = c.verify_receipt(home/'complete.json')
            expected = {row['complete']['path'] for row in payload['endpoints']}
            c.require(mark['stage'] == 'HTG1-outer-role-complete' and len(mark['files']) == 9
                      and expected <= set(mark['files']) and 'recovered_from' not in mark
                      and result['complete'] == c.descriptor(home/'complete.json'),
                      'HTG1 synthetic normal role seals all five heads and physical evidence')

            old = root/'old'
            payload = _fixture(old)
            record, stop = old/'record.json', old/'stop.json'
            c.immutable(record, payload)
            c.immutable(stop, dict(passed=False, error_type='synthetic'))
            provenance = root/'continuation'/'import-complete.json'
            c.seal(provenance, [record, stop], recovered_role=payload['role_id'])
            authority = c.descriptor(provenance)
            restored = root/'continuation'/'role'
            outer_tasks.seal_role(restored, payload, record, recovered_from=authority)
            mark = c.verify_receipt(restored/'complete.json')
            c.require(len(mark['files']) == 10 and mark['recovered_from'] == authority
                      and mark['files'][authority['path']] == authority['sha256']
                      and c.rel(record) in mark['files'] and not c.fs(old/'complete.json').exists(),
                      'HTG1 synthetic recovered role binds original record and provenance')

            invalid = deepcopy(payload)
            invalid['endpoints'][0]['complete']['sha256'] = '0'*64
            bad_home = root/'invalid'
            bad_record = bad_home/'record.json'
            c.immutable(bad_record, invalid)
            rejected = False
            try:
                outer_tasks.seal_role(bad_home, invalid, bad_record)
            except RuntimeError as exc:
                c.require('SHA mismatch' in str(exc), 'HTG1 synthetic refusal identifies wrong member hash')
                rejected = True
            c.require(rejected and not c.fs(bad_home/'complete.json').exists(),
                      'HTG1 synthetic invalid head cannot create a role receipt')
    return dict(passed=True, synthetic_only=True, fresh=True, recovered=True, wrong_head_hash_rejected=True)
