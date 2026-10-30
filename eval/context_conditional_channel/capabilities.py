"""CC1 package capabilities and global phase barriers.

These are explicit functional capabilities, not an operating-system sandbox.
The trusted producer also calls this module *before* a numeric Arrow read.
"""
from pathlib import Path


# The scheduler must seal these global barriers; a per-task marker is not enough.
# ``common.CAPABILITY_BARRIERS`` may supply the same keys with registered paths.
BARRIERS = {
    'source_models': 'source-models-complete.json',
    'source_generated': 'source-predictions-complete.json',
    'source_real': 'source-real-predictions-complete.json',
    'outer_models': 'models/complete.json',
    'outer_predictions': 'predictions/complete.json',
}

CAPABILITIES = {
    'train': {'source-pre', 'source-post', 'C-post'},
    'paired': {'C-paired'},
    'group': {'C-group-pre', 'C-group-post'},
    'source-flow': {'source-pre-flow'},
    'source-generation-query': {'source-query-pre'},
    'source-real-query': {'source-query-post'},
    'source-diagnostic-truth': {
        'source-query-paired-truth', 'source-query-connection-bridge'},
    'source-score': {'source-query-label'},
    'query': {'H-post'},
    'score': {'H-label'},
}


def _runtime():
    # Lazy import permits common.package() to call authorize() without a cycle.
    import common
    return common


def _deny(message, **request):
    c = _runtime()
    if hasattr(c, 'READS'):
        c.READS.append(dict(purpose='capability-denied', message=message,
                            **request))
    c.require(False, message)


def assert_task_scope(r):
    """Validate metadata only; never inspect numeric values or query labels."""
    c = _runtime()
    c.require(r.get('kind') in {'source', 'outer'}, 'Unknown CC1 task kind')
    train, held = set(r['train_contents']), set(r['validation_contents'])
    covered, uncovered = set(r['C_contents']), set(r['U_contents'])
    c.require(not train & held, 'Query content entered task training scope')
    c.require(not covered & uncovered and covered | uncovered == train,
              'C/U partition does not equal the task training scope')
    c.require(len(r['missing']) == 2 and len(set(r['missing'])) == 2 and
              set(r['missing']) <= set(range(6)), 'Invalid six-business mask')
    c.require(r['target'] not in r['sources'], 'Calibration deployment is a source')
    c.require(len(set(r['sources'])) == len(r['sources']), 'Duplicate source deployment')
    if r['kind'] == 'source':
        c.require(len(train) == 18 and len(held) == 6 and len(covered) == 12 and
                  len(uncovered) == 6 and len(r['sources']) == 2,
                  'Source diagnostic task has changed resources')
        c.require(r['excluded_deployment'] not in [r['target'], *r['sources']],
                  'Actual outer target entered source diagnostic scope')
        c.require(set([r['excluded_deployment'], r['target'], *r['sources']]) ==
                  set(c.PROTOCOLS), 'Source task does not partition deployments')
    else:
        c.require(len(train) == 24 and len(held) == 6 and len(covered) == 16 and
                  len(uncovered) == 8 and len(r['sources']) == 3,
                  'Outer task has changed resources')
        c.require(set([r['target'], *r['sources']]) == set(c.PROTOCOLS),
                  'Outer task does not partition deployments')
    return True


def require_barrier(name, r=None):
    c = _runtime()
    mapping = getattr(c, 'CAPABILITY_BARRIERS', BARRIERS)
    c.require(name in mapping, 'Unregistered CC1 barrier')
    p = Path(mapping[name])
    if not p.is_absolute():
        p = c.OUT / p
    pilot = False
    if not p.exists() and name.startswith('source_') and r is not None:
        # Four predeclared pilot tasks may be evaluated after *all four* pilot
        # endpoints seal.  That barrier can never authorize a fifth task.
        pilot_path = c.OUT / 'pilot' / p.name
        if pilot_path.exists():
            cfg = c.contract()
            allowed = set(cfg['pilot_source_ids'])
            if r['id'] not in allowed:
                _deny('Pilot barrier cannot authorize a nonpilot query',
                      barrier=name, role_id=r['id'])
            c.require(len(allowed) == 4, 'Fixed source pilot task count changed')
            p, pilot = pilot_path, True
    if not p.exists():
        _deny('Global phase barrier not reached: ' + name, barrier=name)
    marker = c.read(p)
    c.require(marker.get('passed', marker.get('complete', False)) is True,
              'Global phase barrier is not accepted: ' + name)
    if pilot:
        c.require(set(marker.get('task_ids', [])) == allowed,
                  'Pilot barrier did not seal all and only fixed pilot tasks')
    if r is not None and 'task_ids' in marker:
        c.require(r['id'] in marker['task_ids'], 'Task absent from its phase barrier')
    # If the scheduler supplies a file seal, verify its members as well.
    for path, expected in marker.get('files', {}).items():
        q = Path(path)
        if not q.is_absolute():
            q = c.ROOT / q
        c.checked(q, expected, 'phase-barrier-' + name)
    return marker


def authorize(r, name, purpose):
    """Check package role, requested capability, and phase before any read."""
    c = _runtime()
    assert_task_scope(r)
    request = dict(role_id=r['id'], package=name, requested_purpose=purpose)
    if name not in CAPABILITIES.get(purpose, set()):
        _deny('CC1 package capability mismatch', **request)
    source_only = purpose.startswith('source-') and purpose != 'source-flow'
    if source_only and r['kind'] != 'source':
        _deny('Source diagnostic capability requested for an actual target',
              **request)
    if purpose in {'query', 'score'} and r['kind'] != 'outer':
        _deny('Actual H capability requested for a source task', **request)
    if purpose == 'source-generation-query':
        require_barrier('source_models', r)
    elif purpose == 'source-real-query':
        require_barrier('source_models', r)
        require_barrier('source_generated', r)
    elif purpose in {'source-diagnostic-truth', 'source-score'}:
        require_barrier('source_models', r)
        require_barrier('source_generated', r)
        require_barrier('source_real', r)
    elif purpose == 'query':
        require_barrier('outer_models', r)
    elif purpose == 'score':
        require_barrier('outer_models', r)
        require_barrier('outer_predictions', r)
    return True


def require_read(r, name, purpose):
    c = _runtime()
    kind = c.worker_kind()
    if kind in {None, 'controller'}:
        return authorize(r, name, purpose)
    return worker_capability(kind, r, name, purpose)


def worker_capability(worker_kind, r, name, purpose):
    """Additional check for long-lived workers whose permissions cannot widen."""
    if worker_kind not in {'P', 'G', 'LR', 'source-generation',
                           'source-real', 'source-score', 'H-predict', 'H-score'}:
        _deny('Unknown CC1 worker capability', worker=worker_kind)
    allow = {
        'P': {'paired', 'source-flow', 'source-generation-query'},
        'G': {'group', 'source-flow', 'source-generation-query'},
        'LR': {'train'},
        'source-generation': {'source-generation-query'},
        'source-real': {'source-real-query'},
        'source-score': {'source-diagnostic-truth', 'source-score'},
        'H-predict': {'query'},
        'H-score': {'score'},
    }
    if purpose not in allow[worker_kind]:
        _deny('Worker attempted to widen its fixed capability',
              worker=worker_kind, role_id=r['id'], package=name,
              requested_purpose=purpose)
    return authorize(r, name, purpose)
