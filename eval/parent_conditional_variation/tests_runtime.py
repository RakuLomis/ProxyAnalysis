"""Repair-focused runtime checks using metadata and synthetic text only.

No worker, training, tensor constructor/load, numeric dataset or actual H/U source
is opened.  Synthetic files remain under the new engineering root for readback.
The live activity ledger and clock are never replaced by these checks.
"""
import copy
from contextlib import contextmanager

import common as c
import report
import runtime


@contextmanager
def _patched(module, **values):
    before = {name: getattr(module, name) for name in values}
    try:
        for name, value in values.items():
            setattr(module, name, value)
        yield
    finally:
        for name, value in before.items():
            setattr(module, name, value)


def _rejected(function):
    try:
        function()
    except RuntimeError as error:
        return str(error)
    raise RuntimeError('PCV1 runtime negative case unexpectedly accepted')


def _budget_cases():
    clock = object.__new__(runtime.Clock)
    clock.error = None
    cases = []
    for consumed, estimate, expected in [
            (0., 10., True), (3449.999, 0., True), (3450., 0., False),
            (3451., 0., False), (3300., 149.999, True), (3300., 150., False),
            (3300., 200., False), (3600., 0., False)]:
        clock.activity = lambda value=consumed: value
        try:
            clock.admission(estimate)
            admitted, error = True, None
        except c.BudgetStop as exc:
            admitted, error = False, str(exc)
        c.require(admitted == expected, 'PCV1 exact pilot cap/reserve regression')
        cases.append(dict(consumed=consumed, estimated_seconds=estimate,
                          hard_cap=3600., reserve=150., admitted=admitted, rejection=error))
    clock.error = 'synthetic checkpoint failure'
    c.require('checkpoint failure' in _rejected(clock.guard), 'PCV1 checkpoint failure must stop')
    return cases


def _phase_cases():
    """Exercise the real phase context manager while all I/O is in memory."""
    result = []
    for fail in [False, True]:
        records = {}
        clock = object.__new__(runtime.Clock)
        clock.guard = lambda: None
        clock.codecheck = lambda: None
        clock.activity = lambda: 12.5
        checkpoints = []
        clock.checkpoint = lambda: checkpoints.append(True)
        fake_reads = [dict(path='synthetic/pre.json', purpose='metadata-only')]
        with _patched(runtime, write=lambda path, value: records.__setitem__(str(path), c.canonical(value)),
                      progress=lambda *args, **kwargs: None, sha=lambda path: 'synthetic-sha',
                      READS=fake_reads):
            try:
                with clock.phase('synthetic_exception' if fail else 'synthetic_normal'):
                    fake_reads.append(dict(path='synthetic/receipt.json', purpose='metadata-only'))
                    if fail:
                        raise ValueError('synthetic finite stop')
            except ValueError as error:
                c.require(fail and str(error) == 'synthetic finite stop', 'PCV1 exception propagation')
        stages = [value for path, value in records.items() if '/stages/' in path.replace('\\', '/')]
        stops = [value for path, value in records.items() if '/stops/' in path.replace('\\', '/')]
        accesses = [value for path, value in records.items() if '/access-logs/' in path.replace('\\', '/')]
        c.require(len(stages) == 1 and len(accesses) == 1 and len(checkpoints) == 1,
                  'PCV1 phase finalization must record status/access/checkpoint')
        c.require(stages[0]['passed'] is (not fail) and
                  stages[0]['status'] == ('stopped' if fail else 'complete'),
                  'PCV1 phase completion/partial distinction')
        c.require(len(stops) == int(fail), 'PCV1 stop evidence retained')
        c.require(accesses[0]['actual_H_reads'] == 0 and not fake_reads,
                  'PCV1 synthetic access audit finalization')
        result.append(dict(exception=fail, status=stages[0]['status'],
                           access_record=True, checkpoint=True, stop_record=bool(stops)))
    return result


def _permission_cases():
    """Both old_file denials happen before contract/checked can open a source."""
    calls = []

    def forbidden(*args, **kwargs):
        calls.append('source_open_attempt')
        raise AssertionError('Forbidden request reached source certification')

    cases = []
    with _patched(c, contract=forbidden, checked=forbidden):
        for name, path in [
                ('H-pre', c.CMB / 'synthetic/H-pre.pt'),
                ('H-post', c.CMB / 'synthetic/H-post.pt'),
                ('H-label', c.CMB / 'synthetic/H-label.json'),
                ('target-U', c.OUT / 'synthetic/target-U-post.pt'),
                ('source-query', c.CMB / 'synthetic/source-query.pt')]:
            error = _rejected(lambda path=path: c.old_file(path, 'negative metadata test'))
            cases.append(dict(name=name, denied=True, rejection=error, source_opens=0))
    c.require(not calls, 'PCV1 prohibited source must be rejected before any source open')
    before = copy.deepcopy(c.READS)
    try:
        for path in [c.CMB / 'synthetic/H-pre.pt', c.OUT / 'synthetic/target-U-post.pt']:
            _rejected(lambda path=path: c.audit_read(path, 'negative metadata test'))
        c.require(c.READS == before, 'PCV1 rejected capability must not enter successful access audit')
    finally:
        c.READS[:] = before
    return cases


def _format_and_status(directory):
    value = {1: {'0': c.np.float64(1.25), 3: {'n': c.np.int64(4)}},
             'methods': [{'class': {2: c.np.float32(.5)}}], 'path': c.Path('synthetic')}
    path = directory / 'integer-key-roundtrip.json'
    c.write(path, value)
    actual = c.read(path)
    c.require(actual == c.canonical(value), 'PCV1 nested integer/scalar JSON readback')
    rendered = report._table([dict(nested=value, field='pipe|line\nbreak')])
    c.require('1.25' in rendered and 'pipe\\|line break' in rendered,
              'PCV1 nested integer-key Markdown formatting')
    models = [dict(role_id=f'r{index}', arm=arm, accepted=True)
              for index in range(4) for arm in c.MATERIAL_ARMS]
    diagnostics = [dict(role_id=f'r{index}', scope_id=f's{scope}', passed=True)
                   for index in range(4) for scope in range(2)]
    acceptance = dict(passed=True, full_experiment_started=False, H_reads=0,
                      forecast={2: {'maximum_seconds': c.np.float64(1.5)}})
    complete = report._completion_state(acceptance, models, diagnostics)
    partial = report._completion_state(acceptance, models[:-1], diagnostics)
    failed = report._completion_state(dict(acceptance, passed=False), models, diagnostics)
    denied = report._completion_state(dict(acceptance, H_reads=1), models, diagnostics)
    c.require(complete['status'] == 'engineering_complete' and complete['engineering_passed'],
              'PCV1 complete status requires all endpoints and diagnostics')
    c.require(all(row['status'] == 'partial' and not row['engineering_passed']
                  for row in [partial, failed, denied]), 'PCV1 partial status must stay partial')
    body = report._document(acceptance, partial, dict(activity_seconds=2., stages=[]),
                            models[:-1], diagnostics, [], {}, [])
    c.require('没有新的H-F1' in body and 'source-handoff gap' in body and
              'partial' in body and '完整轮预算仍待用户确认' in body,
              'PCV1 report status and authorization/history boundaries')
    text_path = directory / 'report-format-roundtrip.md'
    c.textfile(text_path, body)
    c.require(c.fs(text_path).read_text(encoding='utf-8') == body, 'PCV1 report text readback')
    return dict(nested_integer_keys=True, numpy_scalar_roundtrip=True, markdown_roundtrip=True,
                complete=complete, partial=partial, failed=failed, forbidden_read=denied,
                json_sha256=c.sha(path), report_sha256=c.sha(text_path))


def _freeze_case(directory):
    snapshot = directory / 'source-snapshot/synthetic.py'
    manifest = directory / 'source-manifest.json'
    original = '# Synthetic snapshot only; never executed.\n'
    c.textfile(snapshot, original)
    c.write(manifest, dict(snapshot_files={c.rel(snapshot): c.sha(snapshot)}))
    clock = object.__new__(runtime.Clock)
    clock.manifest, clock.digest = manifest, c.sha(manifest)
    clock.codecheck()
    c.textfile(snapshot, original + '# Deliberate source mutation for negative test.\n')
    error = _rejected(clock.codecheck)
    c.require('hash mismatch' in error, 'PCV1 frozen source mutation must be detected')
    c.textfile(snapshot, original)
    clock.codecheck()
    return dict(snapshot_readback=True, mutation_rejected=True, rejection=error,
                snapshot_sha256=c.sha(snapshot), manifest_sha256=c.sha(manifest))


def _report_receipt_case(directory):
    """Exercise generate and resume against a separate synthetic JSON tree."""
    out, doc = directory / 'report-output', directory / 'report-documents'
    namespace = c.types.SimpleNamespace(**{**vars(c), 'OUT': out, 'DOC': doc})
    acceptance = dict(passed=False, full_experiment_started=False, status='synthetic_partial',
                      H_reads=0, target_U_training_numeric_reads=0)
    ap = out / 'engineering/acceptance.json'
    c.write(ap, acceptance)
    c.seal(ap.with_name('complete.json'), [ap])
    mp = out / 'models/synthetic-role/PP.json'
    c.write(mp, dict(role_id='synthetic-role', arm='PP', optimizer=dict(accepted=True, max_gradient=0.)))
    c.seal(mp.with_name('complete.json'), [mp])
    dp = out / 'diagnostics/synthetic-role/synthetic-scope/summary.json'
    c.write(dp, dict(passed=True, role_id='synthetic-role', scope_id='synthetic-scope',
                     scope_kind='content', heads=5, seconds=.01))
    c.seal(dp.with_name('complete.json'), [dp])
    c.write(out / 'cost-ledger.json', dict(activity_seconds=1., stages=[]))
    c.write(out / 'timings/synthetic.json', dict(kind='final_LR', seconds=.5))
    with _patched(report, c=namespace):
        result = report.generate(acceptance)
        receipt = c.read(out / 'reports/pilot-complete.json')
        hashes = {path: c.sha(c.ROOT / path) for path in result['files']}
        resumed = report.generate(acceptance)
        c.require(hashes == {path: c.sha(c.ROOT / path) for path in result['files']},
                  'PCV1 report resume must preserve sealed documents')
    c.require(result['passed'] and result['status'] == 'partial' and not result['engineering_passed']
              and resumed['status'] == 'partial' and receipt['passed']
              and not receipt['pilot_engineering_passed'] and receipt['tensor_loads_in_report'] == 0,
              'PCV1 report producer success must not become engineering completion')
    return dict(generated=True, partial_retained=True, sealed_resume_immutable=True,
                tensor_loads=0, files=hashes)


def run():
    directory = c.OUT / 'engineering' / ('synthetic-runtime-' + str(c.time.time_ns()))
    result = dict(passed=True, budget_policy=_budget_cases(), phases=_phase_cases(),
                  permissions=_permission_cases(), serialization=_format_and_status(directory),
                  frozen_source=_freeze_case(directory), report_receipt=_report_receipt_case(directory),
                  numeric_reads=0, tensor_loads=0,
                  actual_H_reads=0, target_U_training_numeric_reads=0, new_training=0,
                  live_ledger_replaced=False, synthetic_directory=c.rel(directory))
    path = directory / 'complete.json'
    c.write(path, result)
    c.require(c.read(path) == c.canonical(result), 'PCV1 runtime test receipt readback')
    return result
