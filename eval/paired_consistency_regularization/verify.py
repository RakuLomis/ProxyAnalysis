"""Independent seal, coverage, zero-alias and fixed-bootstrap replays (no fit)."""
from common import *


def _compare_frame(actual, expected, keys, metrics, tolerance=1e-12):
    a = actual.sort_values(keys).reset_index(drop=True)
    b = expected.sort_values(keys).reset_index(drop=True)
    require(a[keys].equals(b[keys]), 'Independent score key/order mismatch')
    err = float(np.max(np.abs(a[metrics].to_numpy(float) - b[metrics].to_numpy(float))))
    require(err <= tolerance, 'Independent score replay mismatch')
    return err


def run():
    from evaluate import _seal, _roles, build_statistics, PROB_COLS, LOGP_COLS
    with stage('P5_independent_verification'):
        roles = _roles()
        seals = {}
        for name, expected in [('models', 420), ('predictions', 10080), ('scores', None), ('diagnostics', None)]:
            seals[name] = _seal(OUT / name / 'complete.json', expected)
            # A fresh byte-level pass is independent of common.checked's stat cache.
            for key, val in seals[name]['files'].items():
                pth = Path(key) if Path(key).is_absolute() else ROOT / key
                digest = val['sha256'] if isinstance(val, dict) else val
                require(sha(pth) == digest, 'Independent sealed artifact hash mismatch')
        require(set(seals['models']['task_ids']) == {r['id'] for r in roles}, 'All role endpoints sealed')
        meta_count = 0
        for r in roles:
            for arm in ARMS:
                p = OUT / 'models/endpoints' / r['id'] / (arm + '.json')
                require(p.exists(), 'Missing endpoint metadata: ' + str(p))
                relp = str(p.relative_to(ROOT)).replace('\\', '/')
                require(relp in seals['models']['files'], 'Endpoint metadata not in global seal')
                meta_count += 1
        require(meta_count == 420, '420 model logical endpoint metadata')
        d = pd.read_parquet(OUT / 'scores/scored-visits.parquet')
        require(len(d) == 10080 and d.visit_id.nunique() == 480 and d.content_id.nunique() == 30,
                'Full unique visit/content scoring coverage')
        require(d.groupby(['role_id', 'arm']).size().eq(24).all(), '24 rows per role/arm')
        require(not d.duplicated(['role_id', 'arm', 'visit_id']).any(), 'No duplicate predictions')
        p = d[PROB_COLS].to_numpy(float)
        lp = d[LOGP_COLS].to_numpy(float)
        require(np.isfinite(p).all() and np.isfinite(lp).all(), 'Finite probabilities and log probabilities')
        require(np.max(np.abs(p.sum(1) - 1)) <= 1e-12 and p.min() >= 0 and p.max() <= 1,
                'Probability simplex check')
        require(np.array_equal(p.argmax(1), d.prediction.to_numpy(int)), 'Argmax consistency')
        # logp is authoritative when probabilities underflow; use the safe range.
        live = p > np.finfo(float).tiny
        require(np.max(np.abs(np.log(p[live]) - lp[live])) <= 1e-10, 'Log probability replay')
        aliases = read(OUT / 'predictions/exact-alias-replay.json')
        require(aliases['passed'] is True, 'Alias replay seal')
        alias_count = 0
        for alias in aliases['aliases']:
            arm, role = alias['arm'], alias['role_id']
            a = d[(d.arm == arm) & (d.role_id == role)].set_index('visit_id').sort_index()
            b = d[(d.arm == 'S') & (d.role_id == role)].set_index('visit_id').sort_index()
            require(len(a) == len(b) == 24 and np.array_equal(a[PROB_COLS + LOGP_COLS].to_numpy(),
                                                          b[PROB_COLS + LOGP_COLS].to_numpy()),
                    'Zero/degenerate alias must be exactly S at inference')
            alias_count += 1
        stats = build_statistics(d)
        metric_names = [c for c in stats['summary'] if c not in ['arm', 'target', 'group']]
        summary_error = _compare_frame(pd.read_parquet(OUT / 'scores/deployment-mask.parquet'),
                                       stats['summary'], ['arm', 'target', 'group'], metric_names)
        pooled_names = [c for c in stats['pooled'] if c != 'arm']
        pooled_error = _compare_frame(pd.read_parquet(OUT / 'scores/pooled.parquet'), stats['pooled'],
                                      ['arm'], pooled_names)
        for name in ['primary', 'secondary']:
            saved = read(OUT / 'scores' / (name + '.json'))
            require(saved == stats[name], 'Exact deterministic family-bootstrap replay: ' + name)
        require(read(OUT / 'scores/C-cost.json')['arms'] == stats['costs'], 'C-cost policy replay')
        saved_flips = pd.read_parquet(OUT / 'scores/error-flips.parquet')
        fkeys = ['candidate', 'reference', 'role_id', 'visit_id']
        aa, bb = saved_flips.sort_values(fkeys).reset_index(drop=True), stats['flips'].sort_values(fkeys).reset_index(drop=True)
        require(aa.equals(bb), 'Exact error-flip replay')
        cn = pd.read_parquet(OUT / 'scores/confusion.parquet')
        require(cn.equals(stats['confusion']) and int(cn['count'].sum()) == 10080,
                'Full six-by-six confusion replay')
        geometry = pd.read_parquet(OUT / 'diagnostics/C-score-geometry.parquet')
        require(len(geometry) == 2520 and geometry.groupby(['role_id', 'arm']).size().eq(6).all(),
                'C geometry cross evaluation coverage')
        # Verify archived producer declarations and actual logged column projection.
        require(seals['predictions']['H_pre_reads'] == 0 and not seals['predictions']['H_labels_read'],
                'Post-only prediction producer declaration')
        require(seals['diagnostics']['H_pre_reads'] == 0 and seals['diagnostics']['target_U_training_reads'] == 0,
                'C-only diagnostic producer declaration')
        audit_files = list((OUT / 'access-logs').glob('*.json'))
        checked_reads = 0
        for ap in audit_files:
            log = read(ap)
            for item in log.get('reads', []):
                name = str(item.get('path', ''))
                purpose = str(item.get('purpose', ''))
                cols = item.get('columns', item.get('numeric_columns', []))
                if 'H-post' in name and cols:
                    require(not any(str(c).startswith('pre_') for c in cols), 'H-pre column leakage')
                    checked_reads += 1
                if 'H-pre' in name:
                    raise RuntimeError('Forbidden H-pre read audit: ' + purpose)
        receipt = dict(passed=True, verifier='independent-seal-and-statistical-replay-v1',
                       logical_endpoints=420, rows=10080, visits=480, global_contents=30,
                       exact_S_alias_endpoints=alias_count, source_audit_files=len(audit_files),
                       projected_H_reads_checked=checked_reads, summary_max_error=summary_error,
                       pooled_max_error=pooled_error, bootstrap_seed=20261024, bootstrap_draws=10000,
                       primary_family=5, secondary_family=4, no_new_training=True,
                       verified_seal_hashes={n: sha(OUT / n / 'complete.json') for n in seals})
        write(OUT / 'verification.json', receipt)
        progress('P5_independent_verification_passed', **receipt)
        return receipt
