"""Independent file and metadata review of the fixed HOA1-FULL F1 receipt."""
import argparse
from math import isclose
from pathlib import Path

from . import full_registry as reg, full_runner as runner


c = reg.c


def review(desc, output):
    runner.bind()
    clock = runner._start(output)
    try:
        home = reg.path(desc).parent
        seal = reg.read(desc, 'fixed F1 primary seal')
        c.require(seal['passed'] and seal['experiment'] == reg.EXPERIMENT and seal['phase'] == 'F1'
                  and seal['full_authorized'] is False, 'positive closed fixed F1 result')
        proof = reg.Reader()
        seal = proof.receipt(desc)
        data = c.bound(seal, home/'engineering-results.json', 'sealed fixed F1 result')
        registry_path = reg.OUT/'preparation/f0-01/complete.json'
        f0 = proof.receipt(reg.member(seal, registry_path))
        roster = c.bound(f0, registry_path.with_name('scope-registry.json'), 'fixed F1 review roster')
        c.require([x['role_id'] for x in data['training']] == roster['first_roles']
                  and [x['scope_id'] for x in data['upstream_records']] == roster['first_scopes'],
                  'only the registered fixed F1 roles and splits')
        scopes, refs, new_heads, c12 = [], [], [], []
        for role in data['training']:
            role_receipt = proof.receipt(role['complete'])
            c.require(role['replay_controls'] and role_receipt['z167_only']
                      and role_receipt['query_reads'] == 0 and len(role['endpoints']) == 5
                      and isclose(role['risk']['total_mass'], 1., abs_tol=1e-12)
                      and isclose(role['risk']['generated_mass'], 1/30, abs_tol=1e-12),
                      'five exact endpoints and fixed risk contract')
            for arm, item in role['endpoints'].items():
                endpoint = proof.receipt(item['complete'])
                c.require(endpoint['role_id'] == role['role_id']
                          and reg.member(endpoint, reg.path(item['model'])) == item['model'],
                          'independent model hash and role proof')
                if arm in reg.NEW_ARMS:
                    new_heads.append(item['complete'])
                else:
                    c.require(arm in reg.REFERENCE_ARMS and item['risk_replayed'] and item['scaler_exact'],
                              'all three historical risk replays')
                    refs.append(item['complete'])
            pair = proof.receipt(role['generator']['pair'])
            c.require(pair['scope']['phase'] == 'full-C' and len(pair['scope']['contents']) == 12
                      and pair['fit_count'] == 2, 'C12 fitted and sealed separately')
            c12.extend(role['generator']['records'])
        for row in data['upstream_records']:
            scope = proof.receipt(row['complete'])
            candidate = proof.receipt(row['candidate'])
            reference = proof.receipt(row['reference'])
            c.require(scope['forecasts_before_truth'] and set(scope['paths']) == {'T', 'S'}
                      and reference['candidates'] == row['candidate'] and candidate['truth_decoded'] is False,
                      'T/S pretruth commitment verified')
            scores = c.bound(scope, reg.path(row['scores']), 'paired T/S derived score only')
            c.require(len(scores['matched_paths']) == 30 and scores['max_reference_replay_error'] < 1e-9,
                      'same original reference metrics and five T/S arms')
            scopes.append(row['complete'])
        for fit in [*c12, *data['upstream_fits']]:
            model = proof.receipt(fit['complete'])
            c.require(model['exact_state_readback'] and model['new_fit'], 'positive state readback')
        c.require(len(c12) == len(new_heads) == len(scopes) == 8 and len(refs) == 12
                  and len(data['upstream_fits']) == 16 and all(data['audit'][key] == 0 for key in (
                      'H', 'source_query', 'query_pre', 'target_U')),
                  'complete fixed F1 counts and prohibited reads zero')
        clock.closing = True
        time_projection = seal['timing']['remaining_conservative_seconds']+clock.cumulative()
        details = output/'review.json'
        c.immutable(details, dict(passed=True, F1=desc, verified_receipts=len(proof.receipts),
                     opaque_members=len(proof.files), C9_fits=len(data['upstream_fits']), C12_fits=len(c12),
                     new_heads=len(new_heads), references_risk_replayed=len(refs), T_S_scopes=len(scopes),
                     cumulative_seconds=clock.cumulative(), projected_cumulative_seconds=time_projection,
                     actual_H=0, query=0, target_U_training_numeric=0, no_tensor_decodes=True))
        complete = output/'complete.json'
        c.seal(complete, [details, home/'complete.json', Path(__file__)], experiment=reg.EXPERIMENT,
               phase='F1-independent-review', full_authorized=False,
               cumulative_seconds=clock.cumulative(), projected_cumulative_seconds=time_projection)
        c.verify_receipt(complete)
        c.progress('HOA1-full-F1-independently-verified', complete=c.descriptor(complete),
                   projected_cumulative_seconds=time_projection, cumulative_seconds=clock.cumulative())
    except BaseException as exc:
        runner._stop(clock, 'F1-independent-review', exc)
        raise


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('sha')
    cli.add_argument('--recovered', action='store_true')
    args = cli.parse_args()
    path = reg.OUT/'engineering'/('f1-r1' if args.recovered else 'f1-01')/'complete.json'
    review(dict(path=c.rel(path), sha256=args.sha), path.parent/'independent-review')
