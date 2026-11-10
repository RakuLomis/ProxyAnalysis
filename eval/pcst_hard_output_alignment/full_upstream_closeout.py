"""Recover stopped HOA1 F2 aggregation from sealed scores, without numerical replay."""
from collections import defaultdict
from statistics import mean
import time

from . import assessment
from . import full_distribution_details as distribution
from . import full_upstream as f1
from . import full_upstream_f2 as f2


c = f1.c
A02_PINS = {
    'stop.json': '7e7fe196f8c7b5c9f344dab5d0aca6d8f4337daad61742f2d89cad5c98378af3',
    'contract.json': '296dd544d728973593264400d1ec94c3c6cee93a053556cd3d2473f3e2e14fc4',
    'source-complete.json': '80432bcdbe7bf052196aa362cfc37eb35788dd179e74c20521b86f20f1da709e',
    'stop-access-log.jsonl': 'ea5fc58b9db0c26ed1667b3f08b8e2976fc5c5a83d0b30171ce0dd7c5196b80e',
}


def _desc(path, digest):
    return dict(path=c.rel(path), sha256=digest)


def _ancestry(a02, f1_attempt, identity, selected_ids, S_ids):
    history = {name: _desc(a02/name, digest) for name, digest in A02_PINS.items()}
    stop = f1._read(history['stop.json'], 'F2 a02 immutable stopped aggregation')
    contract = f1._read(history['contract.json'], 'F2 a02 scientific scope and authority')
    source = c.verify_receipt(a02/'source-complete.json')
    c.require(c.descriptor(a02/'source-complete.json') == history['source-complete.json'] == contract['source']
              and source['F1'] == _desc(f1_attempt/'source-complete.json', identity)
              and stop['passed'] is False and stop['stage'] == 'F2-upstream' and stop['error_type'] == 'KeyError'
              and '_business_and_tail' in stop['traceback'] and 'cells[scheme]' in stop['traceback']
              and contract['passed'] is True and contract['full_authorized'] is True
              and contract['scope_ids'] == selected_ids and set(contract['S_scope_ids']) == S_ids
              and len(selected_ids) == 288 and len(S_ids) == 72, 'F2 identified exact stopped aggregation and roster')
    c.checked(a02/'stop-access-log.jsonl', A02_PINS['stop-access-log.jsonl'], 'F2 unchanged a02 access log bytes')
    if contract['previous_stop'] is not None:
        f1._read(contract['previous_stop'], 'F2 immutable prior attempt stop')
    history.update(F0=contract['F0'], F1=contract['F1'], F1_review=contract['review'])
    numerical = [source['files'][c.rel(a02/'source-snapshot'/name)] for name in
                 ('full_upstream_f2.py', 'full_distribution_details.py')]
    distribution_identity = c.digest([identity, numerical, 'HOA1-F2-physical-distribution-v1'])
    return history, distribution_identity


def _check_pair(key, scope, entries, pair_path):
    c.require(len(entries) == 2 and {r['arm'] for r in entries} == {'P', 'Perm'}, 'F2 two sealed states per C9')
    pair = c.verify_receipt(pair_path)
    c.require(pair['key'] == key and pair['scope'] == scope and pair['fit_count'] == 2,
              'F2 same C9 fit-pair scope')
    for entry in entries:
        complete = entry['complete']
        seal = c.verify_receipt(f1._path(complete))
        c.require(c.descriptor(f1._path(complete)) == complete and f1._member(pair, complete)
                  and seal['passed'] and seal['new_fit'] and seal['exact_state_readback']
                  and seal['key'] == entry['key'] == key and seal['arm'] == entry['arm']
                  and entry['scope'] == scope and f1._member(seal, entry['model']), 'F2 certified C9 state provenance')
        state_metadata = c.bound(seal, f1._path(entry['model']).with_suffix('.json'), 'F2 opaque state-sidecar replay')
        c.require(state_metadata == {k: v for k, v in entry.items() if k != 'complete'},
                  'F2 identical C9 fit record and state metadata')
    return c.descriptor(pair_path)


def _fit_roster(a02, distribution_identity, roster, pilot_fits, f1_fits, a02_fits):
    signature = {}
    for row in roster:
        role, split, key = row['role'], row['split'], row['generator_cache_key']
        scope = dict(target=role['target'], contents=split['train'], phase=split['scheme'])
        c.require(signature.setdefault(key, scope) == scope, 'F2 one exact C9 scope per key')
    groups = [f1._refs(fits) for fits in (pilot_fits, f1_fits, a02_fits)]
    c.require([len(group) for group in groups] == [8, 8, 80] and
              set().union(*groups) == set(signature) and len(signature) == 96, 'F2 all and only 96 C9 pairs')
    receipts = []
    for group in groups:
        for key, pair in group.items():
            c.guard()
            entries = [pair[arm] for arm in ('P', 'Perm')]
            path = f1._path(entries[0]['complete']).with_name('complete.json')
            desc = _check_pair(key, signature[key], entries, path)
            if key in groups[-1]:
                home = a02/'upstream/generators'/key
                mark = home/'F2-fit-complete.json'
                seal = c.verify_receipt(mark)
                binding = c.bound(seal, home/'F2-fit-record.json', 'F2 certified a02 fit metadata')
                c.require(path.parent == home and f1._member(seal, desc) and seal['key'] == binding['key'] == key
                          and seal['fit_count'] == 2 and binding['scope'] == signature[key]
                          and binding['pair'] == desc and binding['fits'] == entries
                          and seal['distribution_identity'] == binding['distribution_identity'] == distribution_identity
                          and all(f1._member(seal, entry['complete']) for entry in entries),
                          'F2 all 160 a02 states directly bound to original numerical attempt')
                receipts.append(c.descriptor(mark))
    return receipts


def _business_and_tail(roster, scores):
    from eval.pcst_connection_crps_audit.reporting import _business

    field = 'physical_crps_std'
    strata, cells, decode = defaultdict(list), defaultdict(lambda: defaultdict(dict)), defaultdict(list)
    for scope, score in zip(roster, scores, strict=True):
        c.guard()
        names = {c.digest(['RCA1-content', name])[:16]: _business(name) for name in scope['split']['held']}
        for row in score['rows']:
            arm, scheme, content = row['arm'], row['scheme'], row['content']
            values = row['metrics']
            strata[scheme, scope['role']['target'], names[content], arm].append(values)
            cell = cells[scheme][scope['scope_id'], content]
            c.require(arm not in cell, 'F2 unique tail-sensitivity arm per content cell')
            cell[arm] = values[field]
            decode[scheme, arm].append(values['encoded_hard_crps']-values['encoded_latent_crps'])
    business = [dict(scheme=scheme, target=target, business=name, arm=arm, cells=len(rows),
                     metrics={k: mean(r[k] for r in rows) for k in rows[0]})
                for (scheme, target, name, arm), rows in strata.items()]
    sensitivity = []
    for scheme, by_scope in cells.items():
        c.require(all(set(v) == set(assessment.ARMS) for v in by_scope.values()), 'F2 shared tail roster')
        ranked = sorted(by_scope, key=lambda k: (-by_scope[k]['PCST-P'], k))
        rest = ranked[3:]
        sensitivity.append(dict(scheme=scheme, selected_by='frozen PCST-P physical_crps_std',
                                excluded=[dict(scope_id=sid, content=content) for sid, content in ranked[:3]],
                                full_cells=len(ranked), retained_cells=len(rest),
                                full={a: mean(by_scope[k][a] for k in ranked) for a in assessment.ARMS},
                                omit_same3={a: mean(by_scope[k][a] for k in rest) for a in assessment.ARMS} if rest else None))
    decode_summary = [dict(scheme=scheme, arm=arm, cells=len(values), encoded_hard_minus_latent=mean(values))
                      for (scheme, arm), values in decode.items()]
    return business, sensitivity, decode_summary


def _score_members(scope, scores, details):
    sid, role, split = scope['scope_id'], scope['role'], scope['split']
    contents = {c.digest(['RCA1-content', name])[:16] for name in split['held']}
    expected = {(arm, token) for arm in assessment.ARMS for token in contents}
    c.require(scores['scope_id'] == details['scope_id'] == sid and len(scores['old_score_replay']) == 9,
              'F2 T scores and details bind the same archived T scope')
    for source in (scores, details):
        rows = source['rows']
        c.require(len(rows) == len(expected) == 15 and {(row['arm'], row['content']) for row in rows} == expected
                  and all(row['role_id'] == role['id'] and row['target'] == role['target']
                          and row['scheme'] == split['scheme'] and row['slot'] == split['slot'] for row in rows),
                  'F2 same qualified contents, arms, role and T metadata')
    contrasts = details['contrasts']
    c.require(len(contrasts) == 9 and {(r['arm'], r['control'], r['content']) for r in contrasts} ==
              {(a, b, token) for a, b in assessment.PAIRS for token in contents}, 'F2 exact paired detail roster')


def collect(state, *, pilot_receipt, identity, pilot_fits, pilot_records, scope_ids, S_scope_ids,
            a02, f1_attempt, progress=None):
    """Authenticate and aggregate the derived JSON only. This function writes nothing."""
    roster, S_ids = f1._roster(state, scope_ids, S_scope_ids)
    selected_ids = [row['scope_id'] for row in roster]
    history, distribution_identity = _ancestry(a02, f1_attempt, identity, selected_ids, S_ids)
    recovered_F1 = f1._read(history['F1'], 'F2 exact F1 recovery receipt')
    engineering = c.bound(recovered_F1, f1._path(history['F1']).with_name('engineering-results.json'),
                          'F2 exact already recovered F1 split and C9 register')
    F1_records = {r['scope_id']: r for r in engineering['upstream_records']}
    F1_fits = engineering['upstream_fits']
    c.require(len(F1_records) == 8 and set(F1_records) <= S_ids and len(F1_fits) == 16,
              'F2 exact eight accepted F1 scopes and 16 fits')
    pilot_seal = f1._read(pilot_receipt, 'F2 fixed12 preserved pilot receipt')
    pilot_T = {r['scope_id']: r for r in pilot_records}
    c.require(pilot_seal['experiment'] == 'PCST2-HOA1' and pilot_seal['phase'] == 'fixed12-pilot'
              and len(pilot_fits) == 16 and len(pilot_T) == 12 and set(pilot_T) == set(state['pilot_scope_ids'])
              and not set(pilot_T) & S_ids and all(f1._member(pilot_seal, r['complete'])
                                                   for r in [*pilot_fits, *pilot_records]), 'F2 exact fixed12 ancestry')
    output, legacy = a02/'upstream', f1_attempt/'upstream'
    records, T_scores, details, bags, supplements, a02_fits = [], [], [], [], [], []
    fresh_count = 0
    for scope in roster:
        c.guard()
        sid, role, split = scope['scope_id'], scope['role'], scope['split']
        if sid in pilot_T:
            original = pilot_T[sid]
            T = f1._reuse_T(original, scope, pilot_seal)
            row = dict(scope_id=sid, identity=identity, role_id=role['id'], scheme=split['scheme'],
                       slot=split['slot'], paths=['T'], T_reused=True, C9_generator_key=scope['generator_cache_key'],
                       C9_reused=True, fits=[], complete=original['complete'], scores=original['scores'],
                       phase_seconds=dict(total=0.))
        else:
            root = legacy if sid in F1_records else output
            loaded = f1._resume_scope(root, scope, sid in S_ids, identity)
            c.require(loaded is not None, 'F2 every registered non-pilot scope already sealed')
            row, T, matched = loaded
            bags.extend(matched)
            if sid in F1_records:
                c.require(row == F1_records[sid], 'F2 exact accepted F1 split record')
            else:
                fresh_count += 1
                a02_fits.extend(row['fits'])
        if sid in pilot_T or sid in F1_records:
            recovered = f2._resume_supplement(output, scope, row, distribution_identity)
            c.require(recovered is not None, 'F2 already sealed details for every reused split')
            physical, seal = recovered
            supplements.append(seal)
            row = dict(row, distribution_supplement=seal)
        else:
            c.require(T['distribution_identity'] == distribution_identity, 'F2 exact sealed inline details identity')
            physical = T['distribution_details']
        _score_members(scope, T, physical)
        records.append(row)
        T_scores.append(T)
        details.append(physical)
        if progress is not None:
            progress(completed_splits=len(records), total_splits=len(roster), role_id=role['id'],
                     scheme=split['scheme'], slot=split['slot'], new_fit_count=0,
                     distribution_scopes=len(details), distribution_supplements=len(supplements))
    c.require((fresh_count, len(records), len(bags), len(details), len(supplements), len(a02_fits)) ==
              (268, 288, 2160, 288, 20, 160) and {r['scope_id'] for r in records if 'S' in r['paths']} == S_ids,
              'F2 exact scored 288 T /72 S, 20 T supplements and 160 reusable a02 states')
    fit_receipts = _fit_roster(a02, distribution_identity, roster, pilot_fits, F1_fits, a02_fits)
    business, sensitivity, decode = _business_and_tail(roster, T_scores)
    summary = dict(passed=True, identity=identity, distribution_identity=distribution_identity,
                   T_scopes=288, S_scopes=72, distribution_scopes=288,
                   all_T=assessment.summarize(T_scores),
                   pilot_T=assessment.summarize([x for r, x in zip(records, T_scores) if r['T_reused']]),
                   new_T=assessment.summarize([x for r, x in zip(records, T_scores) if not r['T_reused']]),
                   matched_S_T=f1._matched_summary(bags), distribution_details=distribution.summarize(details),
                   distribution_contrasts=f2._contrast_summary(details), T_business=business,
                   tail_sensitivity=sensitivity, encoded_decode_delta=decode,
                   scopes=[r['complete'] for r in records], distribution_supplements=supplements,
                   recovered_without_numerical_reads=True, a02_fit_receipts=fit_receipts, ancestry=history)
    return summary, records, a02_fits


def recover(state, attempt, **kwargs):
    """Write the resumed F2 closeout in a distinct attempt, leaving all sources unchanged."""
    started = time.perf_counter()
    summary, records, a02_fits = collect(state, **kwargs)
    output = attempt/'upstream'
    c.require(attempt != kwargs['a02'] and not c.fs(output/'complete.json').exists(), 'F2 isolated recovery destination')
    c.ensure_directory(output)
    details, index_file, complete = (output/name for name in ('summary.json', 'run-index.json', 'complete.json'))
    c.immutable(details, summary)
    result = dict(records=records, fits=[], reused_F2_fits=a02_fits, new_fit_count=0, new_C9_keys=0,
                  reused_F2_fit_count=160, reused_F2_C9_keys=80, seconds=time.perf_counter()-started,
                  T_scopes=288, S_scopes=72, distribution_scopes=288, summary=c.descriptor(details))
    c.immutable(index_file, result)
    parents = [f1._path(x) for x in (*summary['scopes'], *summary['distribution_supplements'],
                                     *summary['a02_fit_receipts'], *summary['ancestry'].values())]
    c.seal(complete, [details, index_file, *parents], identity=summary['identity'],
           distribution_identity=summary['distribution_identity'], scope_ids=[r['scope_id'] for r in records],
           S_scope_ids=sorted(kwargs['S_scope_ids']), T_scopes=288, S_scopes=72, distribution_scopes=288,
           restored_T=12, recovered_without_numerical_reads=True, reused_F2_fit_count=160)
    c.verify_receipt(complete)
    return dict(result, complete=c.descriptor(complete))
