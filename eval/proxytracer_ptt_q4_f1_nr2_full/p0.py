"""Authenticate approved pilot and freeze complete source-only continuation."""
from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT, OUT, INHERIT, POLICY, read_ref


def initialize(clock):
    clock.guard(); previous = read_ref(INHERIT)
    c.require(previous['passed'] and previous['full_budget_not_yet_approved'] and
        previous['activity_seconds'] == POLICY['inherited_activity_seconds'], 'last closed NR2 pilot')
    read_ref(previous['independent_audit'])
    c.require(c.file_hash(ROOT/previous['report']['path'], clock.guard) == previous['report']['sha256'], 'unchanged pilot report')
    numeric = read_ref(previous['complete']); p0 = read_ref(numeric['p0'])
    c.require(numeric['passed'] and numeric['status'] == 'engineering_complete_awaiting_full_budget' and
        numeric['physical_disposable_A_updates'] == 11 and numeric['physical_disposable_B_updates'] == 14,
        'complete approved fixed NR2 engineering matrix')
    for key in ('pooling', 'synthetic', 'timing'):
        c.require(read_ref(numeric[key])['passed'], 'all prerequisite gates passed')
    for value in numeric['real'].values(): c.require(read_ref(value)['passed'], 'all three real sequences passed')
    original = read_ref(p0['files']['original_stop'])
    c.require(original['status'] == 'stopped', 'original failure preserved, not reclassified')
    old = read_ref(p0['files']['source_manifest']); paths = set()
    for row in old['files']:
        for key in ('live', 'archived'):
            c.require(c.file_hash(ROOT/row[key]['path'], clock.guard) == row[key]['sha256'], 'pilot frozen source unchanged')
        paths.add(ROOT/row['live']['path'])
    paths.update(Path(__file__).parent.glob('*.py'))
    files = []
    for path in sorted(paths):
        clock.guard(); live = c.desc(path); target = OUT/'p0/source-snapshot'/live['path']
        c.fs(target.parent).mkdir(parents=True, exist_ok=True)
        with c.fs(target).open('xb') as stream: stream.write(c.fs(path).read_bytes())
        archived = c.desc(target); c.require(archived['sha256'] == live['sha256'], 'exact current source copy')
        files.append(dict(live=live, archived=archived))
    semantic = dict(files=[r['live'] for r in files], upstream_revision=c.REVISION,
        pooling_policy=POLICY['numerical_policy'], program='full-three-inner-folds-A100-B100')
    source = c.put(OUT/'p0/source-manifest.json', dict(passed=True, files=files, semantic=semantic,
        source_sha256=c.digest(semantic), frozen_before_training=True, prior=p0['files']['source_manifest']))
    resources = c.desc(OUT/'control/resource-contract.json')
    c.require(read_ref(resources) == POLICY, 'approved five/four-hour policy')
    contract = c.put(OUT/'contract.json', dict(schema='PTT-Q4-F1-NR2-full-contract-v1',
        resources=resources, inheritance=INHERIT, source_manifest=source,
        original_plan=c.desc(ROOT/'plan/ProxyTracer-PTT-Q4-F1-fixed-BN-behavior-fusion-plan-20261116.md'),
        repair_plan=c.desc(ROOT/'plan/ProxyTracer-PTT-Q4-F1-NR2-stable-pooling-repair-plan-20261116.md'),
        recovery_contract=c.desc(ROOT/'plan/ProxyTracer-PTT-Q4-F1-NR2-full-recovery-contract-20261116.md'),
        roles=p0['files']['roles'], inventory=p0['files']['inventory'],
        A_assets=3, B_models=6, A_updates=300, B_updates=1200,
        original_stops_preserved=True, engineering_models_reused_as_production=0,
        all_models_before_validation=True, all_predictions_before_scoring=True, outer_test_reads=0))
    from .scheduler import synthetic_replay
    synthetic = c.put(OUT/'synthetic/scheduler.json', synthetic_replay())
    from .evaluation import synthetic_scoring_acceptance
    scoring = c.put(OUT/'synthetic/scoring.json', synthetic_scoring_acceptance())
    clock.event('full_NR2_P0_complete', metadata_only=True, validation_reads=0, outer_test_reads=0)
    clock.seal_events()
    return c.put(OUT/'p0/complete.json', dict(passed=True, metadata_only=True,
        files=dict(source_manifest=source, contract=contract, resources=resources,
            inventory=p0['files']['inventory'], roles=p0['files']['roles'],
            original_stop=p0['files']['original_stop'], synthetic=synthetic, synthetic_scoring=scoring), activity_seconds=clock.activity()))
