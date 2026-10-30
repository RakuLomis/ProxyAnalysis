"""Read-only verification of accepted CMA1 artifacts; no experiment imports."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path

ARMS = ('P-Align', 'P-GroupAlign', 'G-Align')
BASE = 'outputs/c-mean-task-alignment-20261020/'
ORIGINAL = BASE + 'full-rr2-r1-01'
REPORT_SHA = '0dfce538239a67551e790b04f018172cfad82451b58ed914fa5a9f4720023b10'


def require(value, message):
    if not value:
        raise RuntimeError(message)


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def inventory(folder):
    return {p.relative_to(folder).as_posix():
            dict(size=p.stat().st_size, mtime_ns=p.stat().st_mtime_ns)
            for p in sorted(folder.rglob('*')) if p.is_file()}


class Verifier:
    def __init__(self, root, guard):
        self.root = Path(root).resolve()
        self.old = self.root / ORIGINAL
        self.guard = guard
        self.files = {}
        self.reads = Counter()
        self.references = 0

    def path(self, value):
        p = Path(value)
        require(not p.is_absolute(), 'Only registered root-relative paths accepted')
        p = (self.root / p).resolve()
        require(p.is_relative_to(self.root), 'Read escaped workspace')
        parts = p.relative_to(self.root).parts
        require('Datasets' not in parts and 'packages' not in parts,
                'No original traffic or raw package reads in closeout')
        require(not p.name.startswith(('H-pre', 'source-query-pre')),
                'Forbidden pre payload in closeout')
        return p

    def digest(self, name, refresh=False):
        self.guard()
        p = self.path(name)
        key = p.relative_to(self.root).as_posix()
        if key in self.files and not refresh:
            return self.files[key]
        h = hashlib.sha256()
        with p.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                self.guard()
                h.update(chunk)
        actual = h.hexdigest()
        if key in self.files:
            require(actual == self.files[key], 'Previously verified file changed: ' + key)
        self.files[key] = actual
        self.reads['sha256'] += 1
        return actual

    def read(self, name):
        self.guard()
        self.digest(name)
        self.reads['json'] += 1
        return json.loads(self.path(name).read_text(encoding='utf-8-sig'))

    def old_name(self, name):
        return ORIGINAL + '/' + name

    def old_read(self, name):
        return self.read(self.old_name(name))

    def check(self, name, expected):
        self.references += 1
        require(isinstance(expected, str) and len(expected) == 64,
                'Malformed SHA: ' + name)
        require(self.digest(name) == expected, 'SHA mismatch: ' + name)

    def seal(self, name, old=True):
        name = self.old_name(name) if old else name
        m = self.read(name)
        require(m.get('passed') is True, 'Unaccepted existing seal: ' + name)
        for p, h in m.get('files', {}).items():
            self.check(p, h)
        return m

    def scientific(self):
        legacy = BASE + 'run-01/manifests/'
        scientific = self.read(legacy + 'contract.json')
        original_seal = self.read(legacy + 'seal.json')
        self.check(legacy + 'contract.json', original_seal['sha256'])
        self.check('plan/CMA1-C-content-out-task-mean-alignment-implementation-plan-20261020.md',
                   scientific['plan_sha256'])
        recovery = self.old_read('manifests/recovery-contract.json')
        require(recovery['original_numeric_policy'] == dict(
            gradient_replay_tolerance=1e-10, lbfgs_phase_updates=1024,
            max_eval=20000, max_iter=4000, newton_max_updates=32,
            objective_replay_tolerance=1e-10, original_gradient_max=1e-5),
            'Original numerical policy differs from authorized policy')
        require(recovery['actual_H_pre_allowed'] is False and
                recovery['target_U_training_numeric_allowed'] is False and
                recovery['full_cap_seconds'] == 37800.0 and
                recovery['conservative_gate_seconds'] == 30240.0,
                'Original permission/budget policy changed')
        for prefix in ('run-01', 'rr1-01', 'full-rr2-r1-01'):
            m = self.read(BASE + prefix + '/manifests/execution-code.json')
            for p, h in m['files'].items():
                self.check(p, h)
        preserved = self.old_read('manifests/parent-stops-preserved.json')
        require(preserved['old_stops_preserved'] and
                not preserved['missing_access_log_reconstructed'],
                'Original historical gap declaration changed')
        for p, h in preserved['verified_metadata_files'].items():
            self.check(p, h)

        names = ('manifests/all-models-seal.json', 'C-diagnostics/complete.json',
                 'source/predictions/complete.json', 'source/scores/complete.json',
                 'outer/predictions/complete.json', 'outer/scores/complete.json')
        seals = {p: self.seal(p) for p in names}
        model_seal = seals[names[0]]
        require(model_seal['scopes'] == 180 and model_seal['alignment_trajectories'] == 540,
                'Incomplete model coverage')
        tasks = {r['id']: r for r in scientific['roles'] + scientific['source_tasks']}
        require(len(scientific['roles']) == 60 and len(scientific['source_tasks']) == 120,
                'Scientific role count changed')
        rows = []
        found = set()
        for name in model_seal['files']:
            mark = self.seal(name, old=False)
            rid = mark['role_id']
            require(rid in tasks and rid not in found and mark['endpoints'] == 3,
                    'Duplicate/unregistered/incomplete task: ' + rid)
            found.add(rid)
            folder = str(Path(name).parent).replace('\\', '/')
            align = ORIGINAL + '/alignment/' + rid
            for arm in ARMS:
                mp = folder + '/' + arm + '.json'
                model = self.read(mp)
                opt = model['optimizer']
                require(model['role_id'] == rid and model['arm'] == arm and
                        model['alias'] is False and opt['accepted'] is True,
                        'Endpoint routing/acceptance differs: ' + mp)
                require(opt['dimensions'] == 167 and opt['dtype'] == 'float64' and
                        opt['device'].startswith('cuda') and
                        opt['max_gradient'] <= 1e-5 and
                        opt['objective_replay_error'] <= 1e-10 and
                        opt['gradient_replay_error'] <= 1e-10,
                        'Existing original LR gate failed: ' + mp)
                self.check(folder + '/' + arm + '.pt', model['sha256'])
                am = self.read(align + '/' + arm + '.json')
                require(am['accepted'] and am['role_id'] == rid and am['arm'] == arm
                        and am['candidate_evaluations'] == 97,
                        'Alignment status/routing changed')
                self.check(align + '/' + arm + '.pt', am['sha256'])
                self.check(align + '/' + arm + '.trace.parquet', am['trace_sha256'])
                require(max(am['replay_error'].values()) <= am['replay_tolerance'],
                        'Original alignment replay gate failed')
                require(bool(model['training_fingerprint']) and bool(am['fingerprint']),
                        'Missing original training/alignment fingerprints')
                rows.append(dict(role_id=rid, arm=arm, kind=tasks[rid]['kind'],
                    model_sha256=model['sha256'], training_fingerprint=model['training_fingerprint'],
                    alignment_sha256=am['sha256'], alignment_fingerprint=am['fingerprint'],
                    trace_sha256=am['trace_sha256'], t=model['t'],
                    max_gradient=opt['max_gradient'],
                    objective_replay_error=opt['objective_replay_error'],
                    gradient_replay_error=opt['gradient_replay_error']))
        require(found == set(tasks) and len(rows) == 540, 'Not all 180/540 endpoints covered')
        reuse = self.old_read('compatibility/reuse-complete.json')
        require(reuse['endpoint_count'] == 72 and reuse['scope_count'] == 24 and
                reuse['new_fits'] == 0 and len(reuse['entries']) == 72,
                'Original reuse count changed')
        for item in reuse['entries']:
            self.check(item['copied_model'], item['sha256'])
            self.check(item['inherited_model'], item['sha256'])
            self.check(item['certificate'], item['certificate_sha256'])
            cert = self.read(item['certificate'])
            require(cert.get('passed') is True, 'Unaccepted original reuse proof')

        outer = seals['outer/scores/complete.json']
        require(outer['rows'] == 10080 and outer['roles'] == 60 and
                outer['unique_visits'] == 480 and outer['independent_contents'] == 30 and
                outer['H_pre_reads'] == 0 and outer['target_U_training_numeric_reads'] == 0,
                'H score seal coverage/permission mismatch')
        require(seals['source/predictions/complete.json']['prediction_rows'] == 1123200 and
                seals['source/scores/complete.json']['tasks'] == 120,
                'Source prediction/score seal mismatch')
        require(seals['C-diagnostics/complete.json']['visit_rows'] == 48000 and
                seals['C-diagnostics/complete.json']['role_methods'] == 900,
                'C diagnostic coverage mismatch')
        primary = self.old_read('outer/scores/primary.json')
        require(primary['family'] == 5 and primary['coverage'] == .99 and
                primary['bootstrap_draws'] == 10000 and primary['shared_contents'] == 30 and
                len(primary['comparisons']) == 5,
                'Original inference family changed')
        done = self.old_read('completion.json')
        report = self.old_read('report/complete.json')
        require(done['passed'] is True and report['passed'] is True and
                report['historical_access_audit_complete'] is False and
                done['report_sha256'] == report['report_sha256'] == REPORT_SHA,
                'Completion/report mismatch or historical gap erased')
        self.check(done['report'], REPORT_SHA)
        for name in ('P3_complete_training', 'P4_C_M64_diagnostics', 'P4_source_prediction',
                     'P4_source_score', 'P5_H_prediction', 'P5_H_score', 'final_report'):
            require(self.old_read('stages/' + name + '.json')['passed'] is True,
                    'Scientific stage not sealed: ' + name)
            self.old_read('audits/access-events/' + name + '.json')
        return dict(passed=True, tasks=180, source_tasks=120, outer_roles=60,
            endpoints=540, physical_model_aliases=0, reused_LR=72, new_LR_this_closeout=0,
            deep_C_oof_payloads_rehashed=False,
            deep_C_oof_proof='Original accepted generation seals and compatibility proofs inherited; not a new raw-payload audit',
            report_sha256=REPORT_SHA, primary=primary,
            C_cost=self.old_read('outer/scores/C-cost.json'), endpoints_records=rows)

    def journal(self):
        name = self.old_name('audits/journal.jsonl')
        self.digest(name)
        previous = '0' * 64
        entries, byte_ends = [], []
        byte_end = 0
        counts = Counter()
        first = {}
        phases = {}
        run_id = self.old_read('finalization.json')['run_id']
        contract = self.read(BASE + 'run-01/manifests/contract.json')
        roles = {r['id']: r for r in contract['roles'] + contract['source_tasks']}
        package_prefix = 'outputs/context-conditional-channel-20261019/run-01/packages/'
        for raw in self.path(name).open('rb'):
            self.guard()
            require(raw.endswith(b'\n'), 'Uncommitted old journal tail')
            a = json.loads(raw)
            material = {k: v for k, v in a.items() if k != 'hash'}
            require(a['id'] == len(entries) + 1 and a['prev_hash'] == previous and
                    a['run_id'] == run_id and hashlib.sha256(encoded(material)).hexdigest() == a['hash'],
                    'Old journal chain mismatch')
            msg = a['event']
            require(msg.get('type') not in {'worker_done', 'worker_error'},
                    'Unexpected historical terminal receipt; investigate, do not rewrite')
            phase = msg.get('name')
            if phase:
                phases[phase] = a['id']
            observed = msg.get('observed', {})
            require(not msg.get('cumulative_snapshot'), 'Unexpected accepted cumulative snapshot')
            counts.update(observed.get('read_counts', {}))
            for e in observed.get('events', []):
                p = e['path']; basename = p.rsplit('/', 1)[-1]
                require(not p.startswith('Datasets/') and not basename.startswith('H-pre'),
                        'Forbidden traffic API event in accepted journal')
                first.setdefault(e['purpose'], a['id'])
                if p.startswith(package_prefix) and basename in {
                        'C-paired.parquet', 'C-group-pre.parquet', 'C-group-post.parquet'}:
                    rid = p[len(package_prefix):].rsplit('/', 1)[0]
                    require(rid in roles, 'Unregistered C scope')
                    tokens = {hashlib.sha256(('pq-content:' + x).encode()).hexdigest()
                              for x in roles[rid]['C_contents']}
                    f = e.get('filters'); cols = e.get('columns') or []
                    purpose = e['purpose']
                    require(f and len(f) == 1 and f[0][:2] == ['content_token', 'in'] and
                            set(f[0][2]) <= tokens and e.get('filtered_before_numeric') is True,
                            'Recorded C filter capability invalid')
                    if purpose in {'C-oof-target-P', 'C-oof-target-G'}:
                        expected = 'C-paired.parquet' if purpose.endswith('-P') else 'C-group-post.parquet'
                        require(basename == expected and set(f[0][2]) == tokens and
                                not any(c.startswith('pre_') for c in cols),
                                'Recorded target violated anonymous/paired route')
                    if 'held-pre' in purpose:
                        require(basename != 'C-group-post.parquet' and
                                not any(c.startswith('post_') for c in cols),
                                'Recorded held-pre read post')
                    if purpose.endswith('-G'):
                        require(basename != 'C-paired.parquet', 'Group route opened paired C')
            previous = a['hash']
            byte_end += len(raw)
            entries.append(dict(id=a['id'], hash=a['hash'], prev_hash=a['prev_hash'],
                                type=msg.get('type'), phase=phase))
            byte_ends.append(byte_end)
        receipts = self.old_read('audits/receipts.json')
        require(receipts['run_id'] == run_id and receipts['count'] == len(receipts['entries']) == 746,
                'Old receipt count/run mismatch')
        seen = set()
        for receipt in receipts['entries']:
            i = receipt['event_id'] - 1
            require(0 <= i < len(entries) and i not in seen, 'Invalid/repeated receipt id')
            e = entries[i]
            require(receipt['entry_hash'] == e['hash'] and receipt['byte_end'] == byte_ends[i] and
                    receipt['type'] == e['type'] and receipt.get('phase') == e['phase'],
                    'Old receipt failed independent prefix match')
            seen.add(i)
        require(len(entries) == 748 and phases['final_report_audit_closed'] == 747 and
                entries[-1]['type'] == 'coordinator_closeout', 'Unexpected prior journal final state')
        require(first['source-query-generate'] > phases['P3_complete_training_complete'] and
                first['source-score'] > phases['P4_source_prediction_complete'] and
                first['H-query'] > phases['P4_source_score_complete'] and
                first['H-score'] > phases['P5_H_prediction_complete'],
                'Existing prediction/scoring barrier order invalid')
        final = self.old_read('audits/access-events/final_report.json')
        require(dict(counts) == final['read_counts'], 'API delta totals differ from final scientific audit')
        for key, count in {'H-query': 60, 'H-score': 60, 'source-query-generate': 120,
                           'source-query-post': 360, 'source-score': 120,
                           'C-oof-target-P': 336, 'C-oof-target-G': 336}.items():
            require(counts[key] == count, 'Accepted API count mismatch: ' + key)
        return dict(passed=True, old_run_id=run_id, entries=len(entries), receipts=len(seen),
                    last_hash=previous, valid_bytes=byte_end, accepted_counts=dict(counts),
                    phase_barriers=phases, first_API_event=first,
                    original_worker_terminal_message_observed=False,
                    original_worker_error_receipt_observed=False,
                    historical_access_audit_complete=False,
                    proof='Existing API journal only; not OS-wide filesystem proof')

    def recheck(self):
        for name in list(self.files):
            self.digest(name, refresh=True)
        return dict(passed=True, unchanged_SHA_files=len(self.files),
                    verified_references=self.references, old_artifacts_mutated=False)
