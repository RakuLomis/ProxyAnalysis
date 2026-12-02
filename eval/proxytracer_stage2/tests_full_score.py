"""Synthetic-only acceptance for full scoring; never opens dataset numerical files.

Run with ``python -m eval.proxytracer_stage2.tests_full_score``.  The scoring
fixture is entirely generated in memory.  The orchestration test replaces all
source reads, hashes, checkpoint loads, and output writes with an in-memory
registry, while preserving CUDA standardization and softmax execution.
"""

import json
from math import log
from pathlib import Path
import tempfile
from unittest.mock import patch

from eval.proxytracer_stage1 import splits
from . import common as c
from . import full_score as f


def _fixture():
    visits, content = [], 0
    for domain in splits.DOMAINS:
        for index in range(10 if domain == 'youtube.com' else 5):
            for protocol in splits.PROTOCOLS:
                for repetition in splits.REPEATS:
                    visits.append(dict(session_id=f'{content:02}-{protocol}-{repetition}',
                        content_id=f'url-{content:02}', domain=domain,
                        url=f'https://{domain}/{index}', protocol=protocol,
                        repetition=repetition, fold=index % 5))
            content += 1
    scopes = {scope['id']: scope for scope in splits.build(visits)
              if scope['stage'] in ('S1', 'S2')}
    return dict(scopes=scopes, by_id={row['session_id']: row for row in visits}, certificates={})


def _predictions(book):
    rows = []
    for role_id, scope in book['scopes'].items():
        for arm in c.ARMS:
            for seed in c.FINAL_SEEDS:
                for session_id in scope['test']:
                    visit = book['by_id'][session_id]
                    field = 'content_id' if scope['label'] == 'url' else 'domain'
                    truth = scope['classes'].index(visit[field])
                    classes = len(scope['classes'])
                    guess = ((truth+1) % classes
                             if arm == 'Post-SUP' and visit['repetition'] == 1 else truth)
                    probability = [.1/(classes-1)]*classes
                    probability[guess] = .9
                    rows.append(dict(scope=role_id, session_id=session_id, arm=arm,
                                     seed=seed, probabilities=probability))
    return rows


def _schema_checks(book):
    rows = _predictions(book)
    summary = f.score(book, book['scopes'], rows)
    assert summary['passed'] and summary['prediction_rows'] == 23040
    assert len(summary['overall']) == 16 and len(summary['primary_contrasts']) == 12
    assert len(summary['worst_deployment']) == 16
    assert len(summary['metrics_by_seed']) == 12 and len(summary['flip_rows']) == 17280
    repairs = sum(row['repaired'] for row in summary['flips_by_seed']
                  if row['reference'] == 'Post-SUP')
    assert repairs == 1440
    assert sum(row['added_errors'] for row in summary['flips_by_seed']) == 0
    for row in summary['overall']:
        assert abs(row['accuracy']-(.75 if row['arm'] == 'Post-SUP' else 1.)) < 1e-12
        if row['arm'] != 'Post-SUP':
            assert row['macro_F1'] == 1. and abs(row['CE']+log(.9)) < 1e-12
    rejected = []
    malformed = {
        'missing_row': rows[:-1],
        'duplicate_row': [rows[1]]+rows[1:],
        'label_in_prediction': [dict(rows[0], label=3)]+rows[1:],
        'unknown_scope': [dict(rows[0], scope='unregistered')]+rows[1:],
        'invalid_probability': [dict(rows[0], probabilities=[0.]*len(rows[0]['probabilities']))]+rows[1:],
    }
    for name, predictions in malformed.items():
        try:
            f.score(book, book['scopes'], predictions)
        except RuntimeError:
            rejected.append(name)
        else:
            raise AssertionError('malformed prediction accepted: '+name)
    assert 'Post-SUP' in f.report(summary)
    return dict(passed=True, predictions=len(rows), summary_cells=16, primary_contrasts=12,
                flip_rows=17280, known_repairs=repairs, malformed_rejected=rejected,
                independent_accuracy_and_CE_verified=True)


def _barrier_checks(book):
    # Respect the Windows runtime import policy even for synthetic CUDA tests.
    import pandas  # noqa: F401
    import pyarrow  # noqa: F401
    import torch
    from eval.proxytracer_stage1 import run as first
    from . import network

    c.require(torch.cuda.is_available(), 'synthetic inference barrier CUDA availability')
    registry, reads, writes, events = {}, [], [], []

    def descriptor(path):
        return dict(path=Path(path).relative_to(c.ROOT).as_posix(), sha256='synthetic-in-memory')

    def put(path, value, **kwargs):
        entry = descriptor(path)
        assert entry['path'] not in registry, 'synthetic output must remain append-only'
        registry[entry['path']] = value
        writes.append(entry['path'])
        return entry

    def read(value, why='metadata'):
        path = value['path'] if isinstance(value, dict) else str(value)
        reads.append((path, why))
        return registry[path]

    def load(path, **kwargs):
        return dict(mu=torch.zeros(6, dtype=torch.float64, device='cuda'),
                    scale=torch.ones(6, dtype=torch.float64, device='cuda'),
                    inference=dict(classes=registry[Path(path).as_posix()]['classes']))

    def predict(state, x):
        return torch.zeros((len(x), state['classes']), device=x.device)

    # Only a new empty temporary directory is used.  Every model, metadata,
    # package, prediction and score payload is held in the local registry.
    c.OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='full-score-synthetic-', dir=c.OUT) as temporary:
        home = Path(temporary)
        endpoints, packages = [], {}
        for role_id, scope in book['scopes'].items():
            field = 'content_id' if scope['label'] == 'url' else 'domain'
            packages[role_id] = dict(
                post=put(home/(role_id+'-post.json'), dict(ids=scope['test'],
                         post=[[0.]*6 for _ in scope['test']])),
                label=put(home/(role_id+'-label.json'), dict(ids=scope['test'],
                          label=[book['by_id'][sid][field] for sid in scope['test']])))
            for arm in c.ARMS:
                for seed in c.FINAL_SEEDS:
                    context = dict(role_id=role_id, arm=arm, seed=seed, recipe='C0')
                    uid = f'{role_id}-{arm}-{seed}'
                    model = put(home/(uid+'.pt'), dict(classes=len(scope['classes'])))
                    metadata = put(home/(uid+'.json'), dict(passed=True, model=model,
                        train_ids=scope['train'], context=context, warm_audit=dict(accepted=True),
                        audit=dict(passed=True, rows=len(scope['train']), classes=len(scope['classes']),
                                   dimensions=6, steps_per_phase=1000, adam_state_reset=True,
                                   arm=arm, seed=seed, lr=c.RECIPES[0]['lr'], gamma=c.RECIPES[0]['gamma'],
                                   execution='graph', independent_models=1,
                                   phases=[dict(steps=1000), dict(steps=1000)])))
                    endpoints.append(dict(model=model, metadata=metadata, uid=uid, **context))
        package_ref = put(home/'stage1-packages.json', packages)
        previous_models = put(home/'stage1-models.json', dict(packages=package_ref))
        baseline_rows = [{key: row[key] for key in ('scope', 'session_id', 'probabilities')}
                         for row in _predictions(book)
                         if row['arm'] == 'Post-SUP' and row['seed'] == c.FINAL_SEEDS[0]]
        baseline = f.previous.summarize(list(book['scopes'].values()), list(book['by_id'].values()),
                                        baseline_rows)
        baseline_ref = put(home/'stage1-statistics.json', baseline)
        book['certificates']['stage1_complete'] = put(home/'stage1-complete.json',
            dict(passed=True, stages=['S1', 'S2'], endpoints=40, prediction_rows=1920,
                 test_pre_reads=0, models=previous_models, statistics=baseline_ref))
        choices = {rid: {arm: dict(c.RECIPES[0], CE=1.) for arm in c.ARMS} for rid in book['scopes']}
        selection_ref = put(home/'selection-complete.json', dict(passed=True, choices=choices,
                            actual_test_post_reads=0, actual_test_label_reads=0))
        contract_ref = put(home/'contract.json', dict(passed=True, experiment='ProxyTracer-Stage2',
            stage='full-registered', role_ids=sorted(book['scopes']), arms=list(c.ARMS),
            final_seeds=list(c.FINAL_SEEDS), selected_execution='graph', selected_concurrency=1))
        mark = dict(passed=True, experiment='ProxyTracer-Stage2', stage='Stage2-all-models-complete',
                    roles=40, all_test_post_reads=0, all_test_label_reads=0, endpoints=endpoints,
                    selection=selection_ref, contract=contract_ref)
        seal = put(home/'models-complete.json', mark)
        with patch.object(c, 'put', put), patch.object(c, 'read', read), \
                patch.object(c, 'checked', lambda value, *args: Path(value['path'])), \
                patch.object(c, 'desc', descriptor), \
                patch.object(c, 'event', lambda operation, **fields: events.append((operation, fields))), \
                patch.object(first, 'atomic', lambda path, payload: None), \
                patch.object(torch, 'load', load), patch.object(network, 'predict', predict):
            # A bad pre-read count must stop before opening even one post source.
            mark['all_test_post_reads'] = 1
            try:
                f._models(home, book, endpoints, seal)
            except RuntimeError:
                pass
            else:
                raise AssertionError('already-read outer model barrier accepted')
            assert not any(why == 'scoped outer post after all-model seal' for _, why in reads)
            mark['all_test_post_reads'] = 0
            endpoint = endpoints[0]
            metadata = registry[endpoint['metadata']['path']]
            rejected_bindings = []
            for field, wrong in [('lr', .99), ('gamma', .99), ('execution', 'eager'),
                                 ('independent_models', 2)]:
                original = metadata['audit'][field]
                metadata['audit'][field] = wrong
                try:
                    f._models(home, book, endpoints, seal)
                except RuntimeError:
                    rejected_bindings.append(field)
                else:
                    raise AssertionError('unbound numerical policy accepted: '+field)
                metadata['audit'][field] = original
            original_train = metadata['train_ids']
            metadata['train_ids'] = original_train+[book['scopes'][endpoint['role_id']]['test'][0]]
            try:
                f._models(home, book, endpoints, seal)
            except RuntimeError:
                rejected_bindings.append('training_members')
            else:
                raise AssertionError('outer test training member accepted')
            metadata['train_ids'] = original_train
            original_choice = choices[endpoint['role_id']][endpoint['arm']]
            choices[endpoint['role_id']][endpoint['arm']] = dict(c.RECIPES[1], CE=1.)
            try:
                f._models(home, book, endpoints, seal)
            except RuntimeError:
                rejected_bindings.append('selected_recipe')
            else:
                raise AssertionError('endpoint differs from selected recipe')
            choices[endpoint['role_id']][endpoint['arm']] = original_choice
            assert not any(why == 'scoped outer post after all-model seal' for _, why in reads)
            reads.clear()
            result = f.evaluate(home, book, endpoints, seal)
        assert result['prediction_rows'] == 23040 and registry[result['complete']['path']]['passed']
        summary = registry[result['summary']['path']]
        assert summary['registered_reference']['statistics'] == baseline_ref
        assert not summary['registered_reference']['new_predictions']
        assert not summary['registered_reference']['new_scoring']
        assert not summary['registered_reference']['seed_replication']
        assert len(summary['fixed_reference_comparisons']) == 16
        assert 'Post-LR（原封存）' in f.report(summary) and '最差部署' in f.report(summary)
        indices = lambda why: [index for index, (_, reason) in enumerate(reads) if reason == why]
        metadata = indices('accepted current-scoped neural endpoint')
        post = indices('scoped outer post after all-model seal')
        prediction = indices('all prediction seal before labels')
        labels = indices('score labels after complete prediction barrier')
        assert len(metadata) == 480 and max(metadata) < min(post)
        assert len(post) == len(labels) == 40 and len(prediction) == 1
        assert max(post) < prediction[0] < min(labels)
        operations = [operation for operation, _ in events]
        assert operations.index('Stage2_all_model_barrier_verified') < operations.index('Stage2_outer_post')
        assert operations.index('Stage2_all_prediction_barrier_verified') < operations.index('Stage2_outer_label')
        assert all(fields.get('test_pre_reads', 0) == 0 for _, fields in events)
    return dict(passed=True, models_checked_before_post=480, post_partitions=40,
                predictions_sealed_before_labels=23040, labels_after_seal=40,
                unauthorized_barrier_rejected=True, real_numeric_source_reads=0,
                registered_fixed_PostLR_statistics_verified=True, worst_protocol_cells=16,
                numerical_binding_rejections=rejected_bindings,
                real_checkpoint_reads=0, real_models_trained=0,
                fixture_inference='mock logits; CUDA float64 standardization and softmax')


def run():
    book = _fixture()
    schema = _schema_checks(book)
    barrier = _barrier_checks(book)
    return dict(passed=schema['passed'] and barrier['passed'], synthetic_only=True,
                schema=schema, barriers=barrier)


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=2))
