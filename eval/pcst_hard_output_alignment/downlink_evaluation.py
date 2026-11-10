"""DL1 source-only evaluation with unchanged HOA1 readers and pooling."""
from pathlib import Path
from types import SimpleNamespace
import time

from . import full_registry as registry


c = registry.c
EXPERIMENT = 'DL1'
REFERENCES = ('S-167', 'K00-167')
NEW_ARMS = ('DL1-P-167', 'DL1-Perm-167')
ARMS = (*REFERENCES, *NEW_ARMS)
PRIMARY = (('C1', NEW_ARMS[0], 'K00-167'), ('C2', *NEW_ARMS))
EVALUATION_SHA = 'b400d91febc920bc9fc865ec5c7ea94aa6681e5afe885b2741bc9e50692fbaf1'


def _contrasts(overall, deployments, boot):
    import numpy as np

    tail = .05 / (2 * len(PRIMARY))
    results, costs, draws = [], [], []
    for name, candidate, reference in PRIMARY:
        delta = boot['samples'][:, ARMS.index(candidate)] - boot['samples'][:, ARMS.index(reference)]
        lo, hi = np.quantile(delta, [tail, 1 - tail], method='linear')
        points = overall.loc[candidate] - overall.loc[reference]
        results.append(dict(comparison=name, candidate=candidate, reference=reference,
                            lower=float(lo), upper=float(hi), interval_coverage=1 - 2 * tail,
                            family_nominal_coverage=.95, family_comparisons=len(PRIMARY),
                            supported_positive=bool(lo > 0), conditional_on_fixed_models=True,
                            **{f'delta_{key}': float(value) for key, value in points.items()}))
        draws.append(delta)
    for reference in ('K00-167', 'S-167'):
        groups = [('overall', overall, .01)]
        groups.extend((dep, rows.set_index('arm'), .02)
                      for dep, rows in deployments.groupby('query_deployment', observed=True))
        for level, group, limit in groups:
            delta = float(group.loc[NEW_ARMS[0], 'F1_C'] - group.loc[reference, 'F1_C'])
            costs.append(dict(candidate=NEW_ARMS[0], reference=reference, level=level,
                              delta_F1_C=delta, allowed_loss=limit, passed=delta >= -limit))
    return results, costs, np.column_stack(draws)


def _primitives():
    import pandas as pd

    source = Path(__file__).with_name('full_evaluation.py')
    name = f'{__package__}._dl1_private_evaluation'
    adapter = c.load_module(name, source, EVALUATION_SHA)
    adapter.registry = SimpleNamespace(**dict(vars(registry), REFERENCE_ARMS=REFERENCES,
                                             NEW_ARMS=NEW_ARMS))
    adapter.ARMS, adapter.PRIMARY, adapter.EXPERIMENT = ARMS, PRIMARY, EXPERIMENT
    adapter._contrast_tables = _contrasts
    prior_errors = adapter._error_tables

    def with_contents(scored, prior):
        tables = prior_errors(scored, prior)
        flips = []
        for name, candidate, reference in PRIMARY:
            c.guard()
            ledger = prior._ledger(scored, candidate, reference, name)
            fields = ['query_deployment', 'content_id', 'true_class', 'is_U']
            for key, part in ledger.groupby(fields, observed=True):
                flips.append(dict(zip(fields, key), comparison=name, candidate=candidate,
                                  reference=reference, **prior._flips(part)))
        tables['error_flips_by_content'] = pd.DataFrame(flips)
        return tables

    adapter._error_tables = with_contents
    return adapter


def _infer(adapter, attempt, inventory, references, models_complete, head):
    import pandas as pd
    from eval.paired_conditional_spectral_transport_pcst1 import evaluation as old

    started = time.perf_counter()
    directory = attempt / 'evaluation'
    c.require(attempt.parent == c.OUT / 'formal' and not c.fs(directory).exists(),
              'DL1 fresh formal evaluation namespace')
    roles = {role['id']: role for role in inventory['roles']}
    models = adapter._model_barrier(attempt, list(roles.values()), references, models_complete)
    c.ensure_directory(directory)
    c.event(operation='HOA1_model_barrier_verified', endpoints=len(models), barrier=models_complete)

    prior = adapter._old_prediction_seal(references)
    baseline = adapter._parquet(prior, registry.OLD / 'evaluation/predictions.parquet',
                                [*adapter.ID, *adapter.LOGITS], 'DL1 frozen unlabeled reference logits',
                                arms=REFERENCES)
    c.event(operation='HOA1_historical_logits_read', rows=len(baseline), barrier=models_complete,
            arms=list(REFERENCES), labels_read=False)
    producers = {role['id']: role for role in inventory['old_roles']}
    rows, members = [baseline], []
    for index, (sid, role) in enumerate(roles.items(), 1):
        c.guard()
        post = adapter._read_query_post(inventory, producers, role, models_complete)
        rows.extend(adapter._predict(head, sid, post, models, NEW_ARMS))
        members.append(post[['visit_id']].assign(scope_id=sid))
        if index % 36 == 0:
            c.progress('DL1-query-post-progress', roles=index, total=adapter.ROLE_COUNT)
    members = pd.concat(members, ignore_index=True)[adapter.KEYS]
    adapter._validate_logits(baseline, members, roles, REFERENCES)
    logits = pd.concat(rows, ignore_index=True)[[*adapter.ID, *adapter.LOGITS]]
    adapter._validate_logits(logits, members, roles, ARMS)
    new_rows = len(logits) - len(baseline)
    logits_path = directory / 'predictions.parquet'
    members_path = directory / 'query-post-membership.parquet'
    old._parquet(logits_path, logits)
    old._parquet(members_path, members)
    prediction = directory / 'predictions-complete.json'
    c.seal(prediction, [logits_path, members_path, registry.path(models_complete),
                       registry.path(references['predictions_barrier'])],
           experiment=EXPERIMENT, stage='predictions-complete', roles=len(roles), rows=len(logits),
           labels_read=False, models_complete=models_complete, new_candidate_rows=new_rows,
           reused_reference_rows=len(baseline), replayed_reference_rows=0)
    pred = c.descriptor(prediction)
    predicted = time.perf_counter()
    truth = adapter._release_truth(directory, pred, models_complete, references)
    scored = adapter._merge_truth(logits, truth, members, roles)
    truth_path = directory / 'truth.parquet'
    scored_path = directory / 'merged-scoring-inputs.parquet'
    old._parquet(truth_path, truth)
    old._parquet(scored_path, scored)
    done = directory / 'scored-inputs-complete.json'
    c.seal(done, [scored_path, truth_path, prediction], experiment=EXPERIMENT, stage='scored-inputs-complete',
           total_rows=len(scored), source_roles=len(roles), unique_visits=288, unique_contents=18,
           actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0,
           predictions_complete=pred, score_only_truth=True)
    c.verify_receipt(done)
    return dict(scored=c.descriptor(scored_path), scored_complete=c.descriptor(done),
                predictions_complete=pred, model_complete=models_complete,
                candidate_rows=new_rows, reused_reference_rows=len(baseline), replayed_reference_rows=0,
                timings=dict(inference_and_seals=predicted-started, labels_and_merge=time.perf_counter()-predicted))


def run(attempt, inventory, references, models_complete, head):
    """Accept 1,440 sealed endpoints before post, and 34,560 sealed logits before truth."""
    attempt = Path(attempt).absolute()
    adapter = _primitives()
    result = _infer(adapter, attempt, inventory, references, models_complete, head)
    return dict(evaluation=result, statistics=adapter.statistics(attempt, inventory, result))


def audit_access(events, result, role_ids):
    events, role_ids = list(events), list(role_ids)
    adapter = _primitives()
    c.require(len(role_ids) == adapter.ROLE_COUNT and len(set(role_ids)) == len(role_ids),
              'DL1 exact full source audit roster')
    post_reads = [row for row in events if row['operation'] == 'HOA1_source_query_post']
    imports = [row for row in events if row['operation'] == 'HOA1_historical_logits_read']
    c.require(len(post_reads) == len(role_ids) and len(imports) == 1
              and imports[0]['rows'] == len(role_ids)*adapter.VISITS*len(REFERENCES)
              and tuple(imports[0]['arms']) == REFERENCES, 'DL1 one query pass and exact reference import')
    return adapter.audit_access(events, result, role_ids)


def engineering():
    """Prove paired pooling and reject incomplete label-free products synthetically."""
    from unittest.mock import patch

    import pandas as pd
    from eval.paired_conditional_spectral_transport_pcst1 import evaluation as old

    adapter = _primitives()
    directory = c.OUT / 'evaluation'
    model = dict(path=c.rel(c.OUT / 'models-complete.json'), sha256='1'*64)
    prediction = dict(path=c.rel(directory / 'predictions-complete.json'), sha256='2'*64)

    def rejects(operation):
        try:
            operation()
        except RuntimeError:
            return True
        return False

    incomplete = dict(passed=True, experiment=EXPERIMENT, roles=360, logical_endpoints=1439)
    with patch.object(adapter.registry, 'read', return_value=incomplete) as reader:
        c.require(rejects(lambda: adapter._model_barrier(c.OUT, [], {}, model)) and reader.call_count == 1,
                  'DL1 incomplete model barrier stops before registry or query reads')
    premature = dict(passed=True, experiment=EXPERIMENT, stage='predictions-complete', roles=360, rows=1)
    with patch.object(adapter.registry, 'read', return_value=premature), patch.object(adapter, '_parquet') as projection:
        c.require(rejects(lambda: adapter._release_truth(directory, prediction, model, {})) and not projection.called,
                  'DL1 incomplete prediction barrier blocks truth before projection')

    deployments = ('p0', 'p1', 'p2', 'p3')
    roles, rows = [], []
    for ex, query in [(ex, q) for ex in deployments for q in deployments if q != ex]:
        for outer in range(5):
            for group in range(3):
                for inner in range(2):
                    sid = f'{outer}/{ex}/{query}/{group}/{inner}'
                    held = [f'{y}/{(outer+inner)%3}' for y in range(6)]
                    train = [f'{y}/{j}' for y in range(6) for j in range(3) if f'{y}/{j}' not in held]
                    missing = (2*group, 2*group+1)
                    roles.append(dict(id=sid, kind='source', level='source', outer=outer, inner_index=inner,
                                      excluded_deployment=ex, query_deployment=query, group=f'G{group}',
                                      missing=missing, validation_contents=held, train_contents=train,
                                      sources=[p for p in deployments if p not in (ex, query)],
                                      is_historical_direction=query == deployments[(deployments.index(ex)+1)%4]))
                    for arm in ARMS:
                        for y, content in enumerate(held):
                            for rep in range(4):
                                chosen = y if arm == NEW_ARMS[0] or rep < 2 else (y+1)%6
                                values = {name: 2. if j == chosen else -.5 for j, name in enumerate(adapter.LOGITS)}
                                rows.append(dict(scope_id=sid, arm=arm, visit_id=f'{query}/{content}/{rep}',
                                                 content_id=content, label_id=old.LABELS[y], protocol=query,
                                                 is_U=y in missing, **values))
    summary, tables, arrays = adapter.evaluate(pd.DataFrame(rows), roles, draws=64, synthetic=True)
    c.require(summary['prediction_rows'] == 34560 and summary['distinct_physical_visits'] == 288
              and len(tables['C_cost']) == 10 and tables['C_cost'].passed.all()
              and tables['error_flips_by_content'].content_id.nunique() == 18
              and all(row['supported_positive'] and abs(row['interval_coverage']-.975) < 1e-15
                      and abs(row['delta_F1_U']-.5) < 1e-15 for row in summary['primary_comparisons'])
              and arrays['contrast_draws'].shape == (64, 2), 'DL1 exact synthetic paired two-contrast effects')
    ids = [role['id'] for role in roles]
    scored = dict(path=c.rel(directory / 'scored-inputs-complete.json'), sha256='3'*64)
    result = dict(model_complete=model, predictions_complete=prediction, scored_complete=scored)
    records = [dict(operation='HOA1_model_barrier_verified', barrier=model),
               dict(operation='HOA1_historical_logits_read', barrier=model, labels_read=False,
                    rows=17280, arms=list(REFERENCES))]
    records.extend(dict(operation='HOA1_source_query_post', barrier=model, rows=24, role_id=sid) for sid in ids)
    records.extend([dict(operation='HOA1_prediction_barrier_verified', barrier=prediction),
                    dict(operation='HOA1_source_query_labels', barrier=prediction, rows=8640),
                    dict(operation='HOA1_statistics_scored_projection', barrier=scored, rows=34560)])
    c.require(audit_access([dict(row, sequence=i) for i, row in enumerate(records, 1)], result, ids)['passed'],
              'DL1 full synthetic data-access chronology')
    records[-3], records[-2] = records[-2], records[-3]
    c.require(rejects(lambda: audit_access([dict(row, sequence=i) for i, row in enumerate(records, 1)], result, ids)),
              'DL1 rejects a premature label read despite a complete matrix')
    return dict(passed=True, synthetic_only=True, no_query_reads=True, no_H_reads=True,
                prediction_rows=34560, roles=360, C_cost_rows=10, bootstrap=summary['bootstrap'])
