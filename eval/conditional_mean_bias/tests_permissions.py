"""Metadata-only capability regression tests; no Parquet/tensor is opened."""
from common import *
import capabilities


def run(r=None):
    role = r if r is not None else contract()['roles'][0]
    C = list(role['C_contents'])
    U = list(role['U_contents'])
    train = list(role['train_contents'])
    held = list(role['validation_contents'])
    cases = []

    def test(name, expected, package, contents, side, purpose, barrier=False, current_role=None):
        error = None
        try:
            result = capabilities.validate_request(current_role or role, package, contents,
                                                  side, purpose, barrier_exists=barrier)
            accepted = result is True
        except RuntimeError as exc:
            accepted, error = False, str(exc)
        require(accepted == expected, 'CMB1 capability regression: ' + name)
        cases.append(dict(name=name, expected_allowed=expected, allowed=accepted,
                          package=package, side=side, purpose=purpose, rejection=error))

    test('paired-kernel-C-only', True, 'C-paired', C[:12], 'both', 'kernel-train')
    test('paired-held-pre-query', True, 'C-paired', C[:4], 'pre', 'pre-query')
    test('anonymous-G-pre-query', True, 'C-group-pre', C[:4], 'pre', 'pre-query')
    test('anonymous-G-post-kernel', True, 'C-group-post', C[:12], 'post', 'kernel-train')
    test('held-P-post-after-seal', True, 'C-paired', C[:4], 'post', 'diagnostic-score', True)
    test('held-G-post-after-seal', True, 'C-group-post', C[:4], 'post', 'diagnostic-score', True)
    test('C-post-coordinate-train', True, 'C-post', C[:12], 'post', 'coordinate-train')
    test('source-pre-flow-train-only', True, 'source-pre-flow', train[:2], 'pre', 'pre-query')
    test('source-post-train-only', True, 'source-post', train[:2], 'post', 'post-train')
    test('deny-target-U-paired', False, 'C-paired', U[:1], 'pre', 'pre-query')
    test('deny-mixed-C-U', False, 'C-group-pre', C[:1]+U[:1], 'pre', 'pre-query')
    test('deny-H-pre', False, 'H-pre', held[:1], 'pre', 'pre-query')
    test('deny-H-post-during-pilot', False, 'H-post', held[:1], 'post', 'H-predict', True)
    test('deny-H-label-during-pilot', False, 'H-label', held[:1], 'metadata', 'H-score', True)
    test('deny-explicit-target-U', False, 'target-U-post', U[:1], 'post', 'post-train', True)
    test('deny-held-P-post-before-seal', False, 'C-paired', C[:4], 'post', 'diagnostic-score')
    test('deny-held-G-post-before-seal', False, 'C-group-post', C[:4], 'post', 'diagnostic-score')
    test('deny-G-pre-post-side', False, 'C-group-pre', C[:4], 'post', 'kernel-train')
    test('deny-G-post-pre-side', False, 'C-group-post', C[:4], 'pre', 'pre-query')
    test('deny-paired-both-nonkernel', False, 'C-paired', C[:4], 'both', 'pre-query')
    test('deny-source-global-held', False, 'source-pre-flow', held[:1], 'pre', 'pre-query')
    test('deny-source-paired-bridge', False, 'source-post', train[:1], 'both', 'kernel-train')
    test('deny-source-pre-wrong-side', False, 'source-pre-flow', train[:1], 'post', 'post-train')
    test('deny-source-post-wrong-side', False, 'source-post', train[:1], 'pre', 'pre-query')
    test('deny-empty-member-selection', False, 'C-group-pre', [], 'pre', 'pre-query')
    test('deny-unknown-package', False, 'connection-bridge', C[:1], 'metadata', 'pre-query')
    invalid = dict(role, kind='source')
    test('deny-modified-task-kind', False, 'C-group-pre', C[:1], 'pre', 'pre-query', current_role=invalid)
    return dict(passed=True, tests=len(cases), allowed_tests=sum(c['allowed'] for c in cases),
                denied_tests=sum(not c['allowed'] for c in cases), cases=cases,
                numeric_reads=0, tensor_loads=0, H_reads=0, target_U_training_numeric_reads=0,
                scope_note='Role/side/barrier metadata; outer train/held exclusion is separately audited by scope DAG')
