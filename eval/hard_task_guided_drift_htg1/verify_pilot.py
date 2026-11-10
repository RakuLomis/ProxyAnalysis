"""Independently verify the HTG1 pilot without loading tensors or query values."""

import argparse
import json
import math

from . import run


c = run.c


def _member(seal, desc):
    c.require(seal['files'].get(desc['path']) == desc['sha256'], 'HTG1 verified member of immediate receipt')


def _verify_descriptor(desc):
    path = c.ROOT/c.canonical(desc['path'])
    c.checked(path, desc['sha256'], 'HTG1 independent direct receipt hash')
    return c.verify_receipt(path)


def verify(attempt, sha):
    run.bind()
    desc = dict(path=c.rel(attempt/'complete.json'), sha256=sha)
    seal = _verify_descriptor(desc)
    c.require(seal['stage'] == 'P1-pilot-complete' and seal['roles'] == 12
              and seal['full_authorized'] is False and seal['activity_seconds'] < run.HARD,
              'HTG1 qualified fixed pilot completion only')
    payload = c.bound(seal, attempt/'results.json', 'HTG1 pilot independently reopen result')
    p0 = c.bound(seal, attempt/'P0-complete.json', 'HTG1 original scope authority')
    contract = c.bound(p0, attempt/'P0.json', 'HTG1 exact pilot roles and permissions')
    code = c.bound(seal, attempt/'source-complete.json', 'HTG1 executed source freeze')
    for path, digest in code['live'].items():
        snapshot = attempt/'source-snapshot'/c.ROOT.joinpath(path).name
        c.require(code['files'].get(c.rel(snapshot)) == digest, 'HTG1 exact archived pilot source')
        c.checked(snapshot, digest, 'HTG1 frozen pilot source still exact')
    c.require([r['role_id'] for r in payload['roles']] == contract['pilot_role_ids']
              and payload['synthetic_tests'] >= 7 and payload['read_synthetic']['passed'],
              'HTG1 original fixed role order and synthetic acceptance')
    access_name = c.rel(attempt/'access-log.snapshot.jsonl')
    access = c.checked(c.ROOT/access_name, seal['files'][access_name], 'HTG1 independent source access snapshot')
    events = [json.loads(line) for line in c.fs(access).read_text('utf8').splitlines()]
    c.require(run.audit(events, payload['roles']) == payload['access'], 'HTG1 exact independent permission readback')
    checks, gradients, ratios, signals = [], [], [], []
    n_lrs = 0
    for row in payload['roles']:
        _member(seal, row['complete'])
        role_seal = _verify_descriptor(row['complete'])
        _member(role_seal, row['preparation'])
        home = (c.ROOT/row['complete']['path']).parent
        current = c.bound(role_seal, home/'pilot-checks.json', 'HTG1 exact numerical report')
        c.require(current == {key: val for key, val in row.items() if key != 'complete'}
                  and set(current['arms']) == {'P', 'Perm'}, 'HTG1 all exact role controls')
        prep_seal = _verify_descriptor(row['preparation'])
        prep = c.bound(prep_seal, home/'prepare.json', 'HTG1 accepted material registry')
        _member(prep_seal, prep['material'])
        _member(prep_seal, prep['physical_forecast'])
        forecast = _verify_descriptor(prep['physical_forecast'])
        c.require(forecast['truth_decoded'] is False and forecast['role_id'] == row['role_id'],
                  'HTG1 same physical forecast and held read barrier')
        for record in row['arms'].values():
            c.require(len(record['differences']) == 2 and len(record['physical_score']) == 2
                      and all(math.isfinite(score) and score >= 0. for score in record['physical_score'])
                      and record['max_gate_probability_shift'] >= 0., 'HTG1 two numerical and physical points')
            for check in record['differences']:
                center = check['center_audit']
                c.require(check['passed'] and len(check['rows']) == 2 and center['passed']
                          and center['derivative']['hessian_size'] == 1007,
                          'HTG1 complete authenticated original-coordinate finite difference')
                signals.append(check['informative'])
                all_audits = [center, *(d[side] for d in check['rows'] for side in ('plus_audit', 'minus_audit'))]
                n_lrs += len(all_audits)
                for endpoint in all_audits:
                    gradient = endpoint['max_gradient']
                    c.require(endpoint['passed'] and 0 <= gradient <= 1e-10, 'HTG1 fine original gradient')
                    gradients.append(gradient)
                for point in check['rows']:
                    c.require(point['passed'] and 0 <= point['error'] <= point['tolerance'],
                              'HTG1 hard-bank refit difference passes fixed tolerance')
                    checks.append(point['error'])
                    ratios.append(point['error']/point['tolerance'])
    c.require(len(checks) == 96 and n_lrs == 240 and any(signals), 'HTG1 complete informative engineering matrix')
    return dict(passed=True, experiment='HTG1', pilot=desc, roles=12, checked_points=len(signals),
                informative_points=sum(signals), signed_differences=len(checks), full_LR_solves=n_lrs,
                max_difference_error=max(checks), max_difference_over_tolerance=max(ratios),
                max_original_gradient=max(gradients), activity_seconds=seal['activity_seconds'],
                full_authorized=False, actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0,
                model_tensor_decodes=0, report=seal['report'], timing=seal['timing'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('attempt', type=int)
    parser.add_argument('sha256')
    args = parser.parse_args()
    attempt = run.OUT/'engineering'/f'p{args.attempt:02d}'
    checked = verify(attempt, args.sha256)
    dst = attempt/'independent-verification.json'
    c.immutable(dst, checked)
    print(json.dumps(checked, ensure_ascii=False))
