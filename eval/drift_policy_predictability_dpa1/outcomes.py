"""Read only authorized rows of PTV1's sealed scored source-query archive."""
from __future__ import annotations

from collections import Counter, defaultdict
from functools import reduce
from operator import or_
from pathlib import Path
import time

import common as c
import scopes


PTV_FINAL_SHA = 'c3539dc472002219c4d0f8fde7eb02893df2a3775efd07b4a49edfc90be1eaf1'
PTV_P0_SHA = 'b918ca36156ccd9fc0a63444c4276ef5699d37780d439ef162fa7c8df47ada7c'
ARMS = ('S', 'K00P', 'K11P', 'K11Pperm')
LOGITS = [f'logit_{i}' for i in range(6)]
PROBS = [f'prob_{i}' for i in range(6)]
KEYS = ['scope_id', 'visit_id', 'content_id', 'label_id', 'protocol', 'is_U', 'true_class']
CELLS = ['excluded_deployment', 'query_deployment', 'role_target', 'group', 'is_historical_direction']
NUMERIC = [*LOGITS, *PROBS, 'CE', 'Brier', 'confidence', 'true_probability', 'true_margin']
COLUMNS = [*KEYS, 'arm', *CELLS, *NUMERIC, 'prediction', 'correct', 'competitor']
PHASES = ('development', 'confirmation', 'matrix')
PREREQUISITES = {
    'development': {},
    'confirmation': {'strict_choices': 'strict-choices-complete.json'},
    'matrix': {'strict_complete': 'strict-complete.json', 'matrix_choices': 'matrix-choices-complete.json'},
}
PREDECESSOR_PHASE = {'strict_choices':'DPA1-strict-choices',
                     'strict_complete':'DPA1-strict-complete',
                     'matrix_choices':'DPA1-matrix-choices'}


def _descriptor(path, digest):
    name = c.rel(path) if isinstance(path, Path) else path
    c.require(isinstance(digest, str) and len(digest) == 64, 'registered producer SHA')
    return dict(path=c.canonical(name), sha256=digest)


def _metadata(desc, purpose):
    name = c.canonical(desc['path'])
    c.require(name.endswith('.json'), 'outcome reader accepts JSON receipt metadata only')
    return c.auth_json(c.ROOT/name, desc['sha256'], purpose)


def _receipt(desc, purpose):
    value = _metadata(desc, purpose)
    c.require(value.get('passed') is True and isinstance(value.get('files'), dict),
              'positive receipt ' + desc['path'])
    return value


def _direct(receipt, path):
    name = c.rel(path) if isinstance(path, Path) else path
    c.require(name in receipt['files'], 'required direct receipt member ' + name)
    return _descriptor(name, receipt['files'][name])


def _archive(inventory):
    """Authenticate PTV1 scoring and scope metadata, without opening the archive."""
    full = _receipt(_descriptor(c.FULL/'complete.json', PTV_FINAL_SHA), 'original PTV1 final')
    c.require(full['completed'] and full['roles'] == 360 and full['logical_endpoints'] == 1440,
              'original completed 360-role endpoint matrix')
    p0 = _receipt(_descriptor(c.PTV/'P0/complete.json', PTV_P0_SHA), 'original PTV1 P0')
    c.require(_metadata(_direct(p0, c.PTV/'P0/inventory.json'), 'original source role inventory') == inventory,
              'outcome capabilities use exact certified original roles')
    models_desc = _direct(full, c.FULL/'models-complete.json')
    prediction_desc = _direct(full, c.FULL/'predictions-complete.json')
    scoring_desc = _direct(full, c.FULL/'scored-inputs-complete.json')
    report_desc = _direct(full, c.FULL/'statistics/complete.json')
    predictions = _receipt(prediction_desc, 'PTV1 predictions sealed before labels')
    scoring = _receipt(scoring_desc, 'PTV1 sealed scored inputs')
    report = _receipt(report_desc, 'PTV1 sealed score archive producer')
    c.require(predictions['models_complete'] == models_desc and predictions['labels_read'] is False
              and scoring['total_rows'] == 34560 and scoring['old_rows'] == 11520
              and report['models_complete'] == models_desc and report['predictions_complete'] == prediction_desc
              and report['evaluation_input_complete'] == scoring_desc and report['rows'] == 34560
              and report['source_only'] and report['historical_exact_replay'] and not report['actual_H_completed'],
              'archive producer binds original frozen predictions and scoring inputs')
    return _direct(report, c.FULL/'statistics/scored-predictions.parquet')


def _predicate(role_contents, roles, ds):
    # Group the exact paired scope/content permissions to keep the Arrow
    # expression small. Independent scope and content unions are insufficient.
    groups = defaultdict(list)
    for sid, contents in role_contents.items():
        groups[tuple(contents), roles[sid]['query_deployment']].append(sid)
    clauses = [(ds.field('scope_id').isin(sorted(ids))
                & ds.field('content_id').isin(contents)
                & (ds.field('protocol') == deployment))
               for (contents, deployment), ids in sorted(groups.items())]
    c.require(clauses, 'nonempty exact Arrow outcome predicate')
    return reduce(or_, clauses) & ds.field('arm').isin(ARMS)


def _validate(frame, capabilities, roles, labels, content_labels):
    import numpy as np

    ids = capabilities['role_contents']
    c.require(list(frame.columns) == COLUMNS and len(frame) == capabilities['expected_rows']
              and set(frame.scope_id) == set(ids) and set(frame.arm) == set(ARMS)
              and not frame.isna().any().any()
              and not frame.duplicated(['scope_id', 'arm', 'visit_id']).any(),
              'exact scoped scored archive row and schema census')
    p = frame[PROBS].to_numpy(np.float64)
    truth = frame.label_id.map(dict(zip(labels, range(6))))
    c.require(np.isfinite(frame[NUMERIC].to_numpy(np.float64)).all()
              and ((p >= 0) & (p <= 1)).all()
              and np.allclose(p.sum(axis=1), 1, rtol=0, atol=1e-12)
              and (frame.CE >= 0).all() and (frame.Brier >= 0).all()
              and truth.notna().all() and np.array_equal(frame.true_class, truth)
              and np.array_equal(frame.true_class, frame.content_id.map(content_labels))
              and np.array_equal(frame.prediction, frame[LOGITS].to_numpy(np.float64).argmax(axis=1))
              and np.array_equal(frame.correct, frame.prediction.eq(frame.true_class))
              and frame.competitor.isin(range(6)).all() and frame.competitor.ne(frame.true_class).all(),
              'sealed probabilities, labels and decisions internally agree')
    for sid, part in frame.groupby('scope_id', sort=False, observed=True):
        role = roles[sid]
        identities = part[KEYS].drop_duplicates()
        n = 4*len(ids[sid])
        c.require(len(identities) == n and identities.visit_id.is_unique
                  and Counter(part.arm) == {arm:n for arm in ARMS}
                  and Counter(identities.content_id) == {content:4 for content in ids[sid]}
                  and identities.protocol.eq(role['query_deployment']).all()
                  and all(part[field].eq(role[field]).all() for field in CELLS)
                  and np.array_equal(identities.is_U, identities.true_class.isin(role['missing'])),
                  'exact four arms, common whole visits and correct deployment/content/mask')
    physical = frame[['visit_id', 'protocol', 'content_id', 'true_class']].drop_duplicates()
    c.require(physical.visit_id.is_unique and physical.content_id.nunique() == capabilities['expected_distinct_contents']
              and len(physical) == capabilities['expected_distinct_visits']
              and physical.groupby(['protocol', 'content_id'], observed=True).size().eq(4).all(),
              'exact distinct physical visits after deduplication across roles')


class OutcomeReader:
    """A phase capability binds content scope and strict ordering to one attempt."""

    def __init__(self, inventory, scope_registry, selected_scope, contract_desc, state_desc):
        self.archive = _archive(inventory)
        scopes.audit(scope_registry, inventory)
        c.require(selected_scope in ('full360', 'rotated240'), 'predeclared DPA1 evaluation range')
        self.selected_scope = selected_scope
        self.roles = {r['id']: r for r in inventory['roles']}
        self.labels = inventory['inherited_metadata']['cfg']['labels']
        self.content_labels = inventory['inherited_metadata']['cfg']['content_labels']
        self.scope = scope_registry['scopes'][selected_scope]
        self.contract_desc = contract_desc
        self.state_desc = state_desc
        path = c.ROOT/c.canonical(contract_desc['path'])
        self.attempt = path.parent
        c.require(path.name == 'contract.json' and self.attempt.parent == c.OUT/'full'
                  and self.attempt.name == 'f1-01' and state_desc['path'] == c.rel(self.attempt/'state-complete.json'),
                  'read access must be bound to the full DPA1 attempt')
        contract = _metadata(contract_desc, 'authorized full DPA1 contract')
        c.require(contract['passed'] and contract['experiment'] == 'DPA1'
                  and contract['phase'] == 'DPA1-full' and contract['full_round_authorized']
                  and contract['hard_seconds'] == 3600 and contract['forecast_gate_seconds'] == 2880
                  and contract['reserve_seconds'] == 300
                  and all(contract[key] is False for key in ('actual_H_allowed', 'actual_H_pre_allowed',
                          'source_query_pre_allowed', 'target_U_training_numeric_allowed')),
                  'exact authorized full budget and closed forbidden inputs')
        state = _receipt(state_desc, 'sealed training-only state and frozen selected range')
        c.require(state['phase'] == 'DPA1-states-complete' and state['experiment'] == 'DPA1'
                  and state['selected_scope'] == selected_scope and state['contract'] == contract_desc
                  and _direct(state, path) == contract_desc
                  and _metadata(_direct(state, self.attempt/'scope-registry.json'),
                                'sealed canonical DPA1 scope registry') == scope_registry,
                  'selected evaluation range is sealed before scoring')
        _direct(state, self.attempt/'state-registry.json')
        self.opened = set()

    def capabilities(self, phase, deployment=None):
        c.require(phase in PHASES, 'registered outcome phase')
        if phase == 'development':
            c.require(deployment in scopes.DEPLOYMENTS, 'one holdout deployment per development capability')
            entries = self.scope['strict']['by_deployment'][deployment]['development']
            role_contents = {row['scope_id']: row['feedback_contents'] for row in entries}
        elif phase == 'confirmation':
            c.require(deployment is None, 'confirmation opens only after all choices are sealed')
            role_contents = {row['scope_id']: row['feedback_contents']
                for group in self.scope['strict']['by_deployment'].values() for row in group['confirmation']}
        else:
            c.require(deployment is None, 'one selected fixed full matrix range')
            role_contents = {sid: self.roles[sid]['validation_contents'] for sid in self.scope['matrix_ids']}
        role_contents = {sid: sorted(contents) for sid, contents in sorted(role_contents.items())}
        physical = {(self.roles[sid]['query_deployment'], content)
                    for sid, values in role_contents.items() for content in values}
        rows = 4*sum(map(len, role_contents.values()))
        return dict(passed=True, phase=phase, selected_scope=self.selected_scope,
                    meta_holdout_deployment=deployment, role_contents=role_contents,
                    role_count=len(role_contents), expected_rows_per_arm=rows, expected_rows=4*rows,
                    expected_distinct_contents=len({content for _, content in physical}),
                    expected_distinct_visits=4*len(physical))

    def _gate(self, phase, barrier_desc, deployment, capabilities):
        suffix = phase if deployment is None else phase+'-'+deployment
        gate = _receipt(barrier_desc, 'DPA1 scoped outcome access barrier')
        c.require((c.ROOT/c.canonical(barrier_desc['path'])).parent == self.attempt
                  and gate['phase'] == 'DPA1-outcomes-'+phase and gate['experiment'] == 'DPA1'
                  and gate['selected_scope'] == self.selected_scope
                  and gate['contract'] == self.contract_desc and gate['state_complete'] == self.state_desc
                  and gate['meta_holdout_deployment'] == deployment
                  and _direct(gate, self.attempt/'contract.json') == self.contract_desc
                  and _direct(gate, self.attempt/'state-complete.json') == self.state_desc
                  and set(gate['prerequisites']) == set(PREREQUISITES[phase]),
                  'exact attempt, state and phase prerequisites')
        capability_desc = _direct(gate, self.attempt/('outcome-capabilities-'+suffix+'.json'))
        c.require(_metadata(capability_desc, 'sealed exact role and content outcome permissions') == capabilities,
                  'barrier capability matches the independently derived role/content projection')
        for key, name in PREREQUISITES[phase].items():
            desc = _direct(gate, self.attempt/name)
            c.require(gate['prerequisites'][key] == desc, 'direct frozen prior phase prerequisite '+key)
            prior = _receipt(desc, 'required earlier DPA1 phase completion '+key)
            c.require(prior['experiment'] == 'DPA1' and prior['phase'] == PREDECESSOR_PHASE[key]
                      and prior['selected_scope'] == self.selected_scope
                      and prior['contract'] == self.contract_desc and prior['state_complete'] == self.state_desc,
                      'frozen prerequisite belongs to the same full DPA1 attempt '+key)
        return capability_desc

    def read(self, phase, barrier_desc, deployment=None):
        """Return one exact phase projection, after validating its sealed authority."""
        import pyarrow.dataset as ds

        c.guard()
        start = time.perf_counter()
        capabilities = self.capabilities(phase, deployment)
        key = (phase, deployment)
        c.require(key not in self.opened, 'one read per phase and deployment capability')
        cap_desc = self._gate(phase, barrier_desc, deployment, capabilities)
        self.opened.add(key)
        predicate = _predicate(capabilities['role_contents'], self.roles, ds)
        c.event(operation='DPA1_scoped_source_query_decode_start', phase=phase,
                meta_holdout_deployment=deployment, capability=cap_desc,
                barrier=barrier_desc, archive=self.archive, arrow_filter_before_projection=True)
        path = c.checked(c.ROOT/self.archive['path'], self.archive['sha256'], 'authenticated sealed PTV1 scored source-query')
        dataset = ds.dataset(str(path), format='parquet')
        c.require(set(COLUMNS) <= set(dataset.schema.names), 'original exact outcome projection schema')
        frame = dataset.to_table(columns=COLUMNS, filter=predicate, use_threads=False).to_pandas()
        c.guard()
        _validate(frame, capabilities, self.roles, self.labels, self.content_labels)
        c.event(operation='DPA1_scoped_source_query_decode_complete', phase=phase,
                meta_holdout_deployment=deployment, capability=cap_desc, barrier=barrier_desc,
                archive=self.archive, role_count=capabilities['role_count'], rows=len(frame),
                physical_visits=capabilities['expected_distinct_visits'], allowed_columns=COLUMNS,
                actual_H_reads=0, actual_H_pre_reads=0, query_pre_reads=0,
                target_U_training_numeric_reads=0, new_predictions=0, seconds=time.perf_counter()-start)
        return frame


def configure(inventory, scope_registry, selected_scope, contract_desc, state_desc):
    return OutcomeReader(inventory, scope_registry, selected_scope, contract_desc, state_desc)


def engineering():
    """Demonstrate exclusion of cross-joined, wrong-arm and wrong-protocol rows."""
    import pyarrow as pa
    import pyarrow.dataset as ds

    fixture = pa.table(dict(scope_id=['a','a','b','b','a','b','c'], content_id=['x','y','x','y','x','y','x'],
        protocol=['t','t','s','s','s','s','t'], arm=['S','S','S','S','S','unregistered','S'],
        numeric=[1.,999.,999.,2.,999.,999.,999.]))
    roles = {'a':{'query_deployment':'t'}, 'b':{'query_deployment':'s'}}
    result = ds.dataset(fixture).to_table(columns=['scope_id','content_id','numeric'],
        filter=_predicate({'a':['x'], 'b':['y']}, roles, ds), use_threads=False).to_pylist()
    c.require(result == [{'scope_id':'a','content_id':'x','numeric':1.},
                         {'scope_id':'b','content_id':'y','numeric':2.}],
              'Arrow predicate does not permit crossed or substituted scope rows')
    return dict(passed=True, synthetic_only=True, filtered_rows=2, denied_rows=5, real_outcomes_read=0)
