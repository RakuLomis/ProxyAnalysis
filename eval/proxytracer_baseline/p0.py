"""Metadata-only authentication of B1's unchanged forty-role W-event roster."""

from collections import Counter
from pathlib import Path

from . import common as c


PREVIOUS = c.ROOT/'outputs/proxytracer-stage2/run-01'
ANCHOR = PREVIOUS/'analysis/a01/analysis-complete.json'


def inventory():
    review = c.read(ANCHOR)
    c.require(review['passed'] and review['original_results_unchanged'], 'completed Stage2 review')
    previous = c.read(review['source_complete'], 'accepted Stage2 completed experiment')
    c.require(previous['passed'] and previous['stage'] == 'full-complete'
              and previous['roles'] == 40 and previous['final_models'] == 480
              and previous['outer_test_pre_reads'] == previous['inner_validation_pre_reads'] == 0,
              'same prior closed-set experiment')
    independent = c.read(review['independent_audit'], 'Stage2 independent completion audit')
    c.require(independent['passed'], 'previous full independent audit')
    reused = c.read(previous['pilot_reuse'], 'Stage2 original data contract provenance')
    p0 = c.read(reused['original_P0'], 'Stage2 authenticated original inventory')
    book = c.read(p0['inventory'], 'same W-event capability inventory')
    c.require(book['passed'] and len(book['scopes']) == 40 and len(book['by_id']) == 480,
              'same forty roles and 480 physical visits')
    visits = list(book['by_id'].values())
    c.require(Counter(v['protocol'] for v in visits) ==
              dict(shadowsocks=120, vless=120, trojan=120, vmess=120), 'four unchanged deployments')
    c.require(len({v['content_id'] for v in visits}) == 30 and len({v['domain'] for v in visits}) == 5,
              'same closed-set classes')
    c.require(set(c.PILOT_ROLES) <= set(book['scopes']), 'fixed SS and pooled pilot roles')
    for scope in book['scopes'].values():
        c.require(not set(scope['train']) & set(scope['test']) and len(scope['inner_repeats']) == 3,
                  'parent-visit outer split and exact three inner repetitions')
        c.require(len(scope['train']) in (90, 360) and len(scope['test']) * 3 == len(scope['train']),
                  'same complete repetition blocks')
    for sid, row in book['by_id'].items():
        for side in ('pre', 'post'):
            ref = book['event_refs'][sid][side]
            expected = f'outputs/extend-calibration-20260930/run-01/extraction-03/sessions/{sid}/{side}-W-events.parquet'
            c.require(ref['path'] == expected and ref['rows'] > 0
                      and (c.ROOT/ref['path']).is_file() and len(ref['sha256']) == 64,
                      'registered side-local event metadata')
        c.require(row['start_ns'] < row['end_ns'], 'same registered half-open window')
    c.event('B1_metadata_inventory', visits=480, roles=40, pre_numeric_reads=0,
            test_numeric_reads=0, source=p0['inventory'])
    return book, dict(passed=True, stage2_review=c.desc(ANCHOR), stage2_complete=review['source_complete'],
                      independent_audit=review['independent_audit'], source_inventory=p0['inventory'],
                      plan=c.desc(c.PLAN), scopes=40, physical_visits=480, side_sources=960,
                      numerical_reads=0, common_W_scope=True)


def complete():
    c.HOME.mkdir(parents=True, exist_ok=False)
    clock = c.Clock()
    try:
        book, proof = inventory()
        inventory_ref = c.put(c.HOME/'inventory.json', book)
        contract = dict(passed=True, stage='P0-complete', experiment='ProxyTracer-B1-A', inventory=inventory_ref,
            proof=proof, pilot_roles=c.PILOT_ROLES, pilot_inner_repeat=2, representations=('STAT178', 'W6-log'),
            recipes=c.RECIPES, arms=c.ARMS, LR_lambdas=c.LR_LAMBDAS,
            selection_seed=c.SELECT_SEED, final_seeds=c.FINAL_SEEDS,
            steps=dict(SSL=1200, SUP_snapshots=(120,720,2400), fine_snapshots=(120,360,1200)),
            logical_batch=30, pilot_limit=c.CAP, closeout_reserve=c.RESERVE,
            test_pre_allowed=False, validation_pre_allowed=False, outer_test_scoring_allowed=False,
            tolerances=c.TOLERANCES, activity_seconds=clock.activity())
        receipt = c.put(c.HOME/'P0-complete.json', contract)
        clock.progress('P0-complete', complete=receipt)
        print(receipt, flush=True)
    except BaseException as exc:
        clock.closing = True
        c.first.put(c.HOME/'P0-stop.json', dict(passed=False, error=str(exc), activity_seconds=clock.activity()))
        raise


if __name__ == '__main__':
    complete()
