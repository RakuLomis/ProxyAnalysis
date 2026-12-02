"""Metadata-only O1 sources and frozen final90 contract; no test decoding."""
from pathlib import Path
from eval.proxytracer_ptt_full import common as c
from .runtime import ROOT, OUT, POLICY, read_ref

PRIOR = dict(path='outputs/proxytracer-ptt-full/q4-f1/run-01/nr2/full/run-01/closeout/results-complete.json',
    sha256='b191aa82cee9dae164681d45ebb10710eaab7b5aeb5484ab655714f800854d8d')
Q3 = dict(path='outputs/proxytracer-ptt-full/q3/run-01/complete.json',
    sha256='7e8a239e49995f48e417e5c74d1f19878e82217a6f8cda29045bf00e67f75621')


def initialize(clock):
    clock.guard(); previous = read_ref(PRIOR)
    c.require(previous['passed'] and previous['status'] == 'complete', 'completed NR2 source experiment')
    read_ref(previous['audit'])
    c.require(c.file_hash(ROOT/previous['report']['path'], clock.guard) == previous['report']['sha256'], 'prior report preserved')
    run = read_ref(previous['coordinator']); p0 = read_ref(run['p0'])
    c.require(run['passed'] and run['physical_A_updates'] == 300 and run['physical_B_updates'] == 1200
        and run['outer_test_reads'] == 0, 'complete original three-inner-fold program')
    book = read_ref(p0['files']['inventory']); scope = next(v for v in book['scopes'] if v['id'] == 'S1-DOM-vless-1')
    byid = {v['session_id']:v for v in book['visits']}
    train = scope['train']; test = scope['test']
    c.require(len(train) == len(set(train)) == 90 and len(test) == len(set(test)) == 30 and not set(train)&set(test), 'exact ninety/thirty final role')
    c.require({byid[s]['repetition'] for s in train} == {2,3,4} and {byid[s]['repetition'] for s in test} == {1}, 'registered repetitions only')
    c.require({byid[s]['content_id'] for s in train} == {byid[s]['content_id'] for s in test}
        and len({byid[s]['content_id'] for s in train}) == 30, 'same thirty URLs, new visits')
    for url in sorted({byid[s]['content_id'] for s in train}):
        c.require(sorted(byid[s]['repetition'] for s in train if byid[s]['content_id'] == url) == [2,3,4], 'complete training rectangle')
    from .reader import raw_sources, cache_inventory
    raw = raw_sources(); stats = cache_inventory(clock.guard)
    required = {(s,'post') for s in train+test}|{(s,'pre') for s in train}
    c.require(required <= set(raw), 'authenticated existing post120/train-pre90 authority')
    for sid,side in sorted(required):
        item = raw[sid,side]; cert = read_ref(item['complete_ref'])
        c.require(cert == item['certificate'] and cert['session_id'] == sid and cert['side'] == side and cert['passed'], 'unchanged raw certificate metadata')
        for member in cert['files'].values():
            if isinstance(member,dict) and set(member) == {'path','sha256'}:
                c.require(c.file_hash(ROOT/member['path'],clock.guard) == member['sha256'], 'source bytes authenticated without decoding')
    c.require(stats['counts'] == {'pre':90,'post':90} and stats['numerical_decodes'] == 0, 'training raw178 source certificates only')
    authority = c.put(OUT/'p0/cache-inventory.json', dict(passed=True,
        raw={sid+'.'+side:raw[sid,side] for sid,side in sorted(required)}, stat_authority=stats,
        training_post=90, training_pre=90, outer_post_certificates=30, outer_pre_certificates=0,
        selected_numeric_decodes=0, raw178_numeric_decodes=0, test_numeric_decodes=0))
    lr_index_path = ROOT/'outputs/proxytracer-baseline/run-01/stat/full/a01/models-complete.json'
    index = c.read(lr_index_path)
    oldroles = read_ref(p0['files']['roles'])
    reference_inner = read_ref(oldroles['roles']['2']['linear_reference'])
    c.require(index['passed'] and index['all_test_post_reads'] == index['all_test_label_reads'] == 0, 'existing pre-test model producer index')
    old_source_p0 = c.read(ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01/p0/complete.json')
    old_inventory = read_ref(old_source_p0['files']['source_inventory'])
    c.require(index['selection'] == old_inventory['LR_selection'], 'historical producer follows same authenticated LR selection')
    read_ref(index['selection'])
    rows = [v for v in index['endpoints'] if v['uid'] == 'S1-DOM-vless-1-final-STAT178-Post-LR']
    c.require(len(rows) == 1, 'one indexed final LR, no directory whitelist')
    lr = rows[0]; metadata = read_ref(lr['metadata'])
    c.require(lr['recipe_id'] == 'L3' and lr['lambda_x'] == .01 and lr['arm'] == 'Post-LR'
        and metadata['passed'] and metadata['pure_post_inference'] and metadata['classes'] == scope['classes']
        and set(metadata['train_ids']) == set(train) and metadata['representation'] == 'STAT178'
        and metadata['context']['recipe_id'] == reference_inner['context']['recipe_id'] == 'L3'
        and metadata['context']['lambda_x'] == reference_inner['context']['lambda_x'] == .01,
        'same frozen LR policy and exact final90 training members')
    c.require(metadata['model'] == lr['model'] and c.file_hash(ROOT/lr['model']['path'],clock.guard) == lr['model']['sha256'], 'LR model bytes only')
    historical = read_ref(Q3)
    references = c.put(OUT/'p0/reference-policy.json', dict(passed=True, LR=dict(index=c.desc(lr_index_path),
        endpoint=lr, metadata_eligible=True, model_tensor_loaded=False, test_predictions_read=False,
        tensor_coordinate_replay_pending=True, historical_selection_budget=True),
        optional_Q3=dict(root=Q3, DOM=historical['modules']['DOM'], different_seed=20261113,
            module_decoded=False, predictions_decoded=False, interpretation='historical selected reference only')))
    role = c.put(OUT/'p0/outer-role.json', dict(passed=True, scope_id=scope['id'], inner_repeat=None,
        training_role='outer-final90', expected_train_ids=train, test_ids=test, validation_ids=[], classes=scope['classes'],
        train_repetitions=[2,3,4], test_repetitions=[1], train_domains={label:sum(byid[s]['domain']==label for s in train) for label in scope['classes']},
        test_domains={label:sum(byid[s]['domain']==label for s in test) for label in scope['classes']},
        train_test_visit_intersection=0, physical_connection_global_exclusivity_not_newly_proven=True,
        test_numeric_reads_allowed_in_pilot=False))
    original = read_ref(p0['files']['original_stop']); c.require(original['status'] == 'stopped', 'old stop remains stopped')
    old_source = read_ref(p0['files']['source_manifest']); paths = set()
    for row in old_source['files']:
        for key in ('live','archived'):
            c.require(c.file_hash(ROOT/row[key]['path'],clock.guard) == row[key]['sha256'], 'all old source bytes preserved')
        paths.add(ROOT/row['live']['path'])
    paths.update(Path(__file__).parent.glob('*.py')); files = []
    for path in sorted(paths):
        clock.guard(); live = c.desc(path); target = OUT/'p0/source-snapshot'/live['path']
        c.fs(target.parent).mkdir(parents=True,exist_ok=True)
        with c.fs(target).open('xb') as f: f.write(c.fs(path).read_bytes())
        archive = c.desc(target); c.require(archive['sha256'] == live['sha256'], 'exact O1 source archive')
        files.append(dict(live=live, archived=archive))
    semantic = dict(files=[v['live'] for v in files], upstream_revision=c.REVISION,
        training_role='outer-final90', pooling_policy=POLICY['pooling_policy'])
    source = c.put(OUT/'p0/source-manifest.json', dict(passed=True, files=files, semantic=semantic,
        source_sha256=c.digest(semantic), frozen_before_training=True))
    resources = c.desc(OUT/'control/resource-contract.json'); c.require(read_ref(resources) == POLICY, 'approved one-hour pilot resources')
    contract = c.put(OUT/'contract.json', dict(schema='PTT-Q4-F1-O1-pilot-contract-v1',
        plan=c.desc(ROOT/'plan/ProxyTracer-PTT-Q4-F1-O1-fixed-fusion-outer-validation-plan-20261116.md'),
        resources=resources, prior=PRIOR, source_manifest=source, role=role, caches=authority, references=references,
        production_authorized=False, test_numeric_authorized=False, maximum_engineering_updates=21,
        engineering_A=9, engineering_B=12, full_budget_requires_confirmation=True))
    clock.event('O1_P0_metadata_complete', metadata_only=True, test_numeric_reads=0, production_started=False)
    clock.seal_events()
    return c.put(OUT/'p0/complete.json', dict(passed=True, metadata_only=True, activity_seconds=clock.activity(),
        files=dict(inventory=p0['files']['inventory'], role=role, source_manifest=source, resources=resources,
            contract=contract, caches=authority, references=references, original_stop=p0['files']['original_stop'])))
