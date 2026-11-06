"""H1 typed, globally sealed post-only inference and subsequent label scoring.

No pre, query-pre, target-U training, kernel, historical prediction or training
reader exists here.  configure() alone never enables held payload access.
"""
from __future__ import annotations

from copy import deepcopy
from io import BytesIO
import hashlib
from pathlib import PurePosixPath

try:
    from . import common as c
except ImportError:
    import common as c

FULL = c.OUT/'full'
RISKS = ('S', 'P0', 'PW', 'GW')
SEEDS = (2026110101, 2026110102, 2026110103)
ARMS = tuple(r+'-'+k for r in RISKS for k in ('LR', 'LOCAL'))
POS = ['Z167-POS_x%03d'%i for i in range(167)]
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')
FORBIDDEN_POST = {'label_id', 'label', 'truth', 'true_class', 'y', 'is_U', 'content_id'}
LOGITS = ['logit_%d'%j for j in range(6)]
_CONFIG = None
_BARRIERS = None
_ACCESS = dict(H_post_payload_reads=0, H_label_payload_reads=0,
               H_post_completed_reads=0, H_label_completed_reads=0,
               actual_H_pre_reads=0, query_pre_reads=0,
               target_U_training_numeric_reads=0)


def access_snapshot():
    """Failure-safe counters, updated before the first held byte may be opened."""
    return deepcopy(_ACCESS)


def require(ok, message):
    if not bool(ok):
        raise RuntimeError('MFP1-H1 evaluation: '+str(message))


def canonical(name):
    require(isinstance(name, str) and name and '\\' not in name and ':' not in name,
            'canonical workspace-relative capability path')
    p = PurePosixPath(name)
    require(not p.is_absolute() and str(p) == name and all(v not in ('', '.', '..') for v in name.split('/')),
            'no path alias or traversal')
    return name


def _scope_registry(cfg):
    scopes = {s['id']: s for s in cfg.get('scopes', cfg.get('roles', []))}
    require(len(scopes) == 60 and scopes == cfg.get('scope_registry') and tuple(cfg['labels']) == LABELS,
            'closed sixty outer scopes and six-business order')
    folds = {}
    for scope in scopes.values():
        require(scope['level'] == scope['kind'] == 'outer' and len(scope['validation_contents']) == 6
                and len(scope['train_contents']) == 24
                and set(scope['train_contents']).isdisjoint(scope['validation_contents']),
                'all-source global content split before held access')
        held = set(scope['validation_contents'])
        if scope['outer'] in folds:
            require(folds[scope['outer']] == held, 'same global held contents across deployments and masks')
        folds[scope['outer']] = held
    require(len(folds) == 5 and len(set.union(*folds.values())) == 30
            and sum(len(v) for v in folds.values()) == 30, 'five disjoint six-content folds')
    return scopes


def configure(cfg, contract, execution):
    """Bind already-authorized full metadata, without any H payload read."""
    global _CONFIG
    require(cfg.get('full_round_authorized') is True and contract.get('full_round_authorized') is True,
            'explicit independent full H1 authorization')
    for value in (cfg, contract):
        require(value.get('H_post_allowed') == 'after_all1440_logical_models_sealed'
                and value.get('H_label_allowed') == 'after_all34560_predictions_sealed'
                and value.get('actual_H_allowed') is False
                and value.get('actual_H_pre_allowed') is False
                and value.get('source_query_pre_allowed') is False
                and value.get('target_U_training_numeric_allowed') is False,
                'exact staged post/label strings; training H/pre/U remains denied')
    scopes = _scope_registry(cfg)
    require(set(cfg['evaluation_entries']) == set(scopes), 'one typed post/label descriptor per outer role')
    for sid, kinds in cfg['evaluation_entries'].items():
        require(set(kinds) == {'post', 'label'}, 'no additional held/pre operation')
        for kind, d in kinds.items():
            require(d['kind'] == 'H-'+kind and '/'+sid+'/' in d['path']
                    and d['path'].endswith('/H-'+kind+'.parquet'), 'exact per-role H-kind package')
            for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
                canonical(d[pk]); require(cfg['evaluation_fixed'].get(d[pk]) == d[hk],
                                          'held descriptor stays in its separate inherited authority')
            require(d['path'] not in cfg['fixed'] and d['path'] not in cfg['whitelist'],
                    'held numerical payload is not a training capability')
    c.checked(__file__, execution['files']['full_evaluation.py'], 'frozen H1 pure evaluation implementation')
    contract_sha = c.sha(FULL/'contract.json')
    require(c.read(FULL/'contract.json') == contract, 'full evaluation binds the actual immutable contract')
    value = dict(cfg=deepcopy(cfg), scopes=deepcopy(scopes), contract_sha=contract_sha,
                 capability_sha=hashlib.sha256(c.data_bytes(dict(scopes=scopes, entries=cfg['evaluation_entries'],
                     fixed=cfg['evaluation_fixed'], labels=cfg['labels']))).hexdigest())
    require(_CONFIG is None or _CONFIG['capability_sha'] == value['capability_sha'], 'immutable evaluation capabilities')
    _CONFIG = value
    return dict(passed=True, scopes=60, capabilities=120, H_payload_reads=0, H_pre_reads=0,
                query_pre_reads=0, target_U_training_numeric_reads=0, full_contract_sha256=contract_sha,
                post_gate='all1440logical', label_gate='all34560predictions')


def _ready():
    require(_CONFIG is not None and c.sha(FULL/'contract.json') == _CONFIG['contract_sha'],
            'configured unchanged full H1 contract')
    return _CONFIG


def _registry_value(parent, key, basename):
    d = parent.get(key)
    if d is None:
        names = [n for n in parent['files'] if PurePosixPath(n).name == basename]
        require(len(names) == 1, 'one direct sealed registry '+basename)
        d = dict(path=names[0], sha256=parent['files'][names[0]])
    if isinstance(d, str): d = dict(path=d, sha256=parent['files'][d])
    canonical(d['path']); require(parent['files'].get(d['path']) == d['sha256'], 'direct registry authority')
    value = c.auth_json(c.ROOT/d['path'], d['sha256'], 'globally sealed H1 registry')
    require(value.get('passed') is True, 'accepted registry')
    return value['endpoints']


def _identities(registries, cfg):
    local, off, aliases = [registries[name] for name in ('local', 'off', 'logical')]
    require(len(local) == 441 and len(off) == 240 and len(aliases) == 1440, 'complete441/240/1440 model matrix')
    lm = {(e['scope_id'], e['arm'], e['seed']): e for e in local}
    om = {(e['scope_id'], e['arm']): e for e in off}
    require(len(lm) == 441 and len(om) == 240, 'unique physical model definitions')
    expected_local, expected_alias = set(), set()
    for scope in cfg['scope_registry'].values():
        sid = scope['id']; group = str(scope['outer'])+'/'+scope['target']
        for risk in RISKS:
            require((sid, risk) in om, 'all four OFF risks per role')
            kappa = cfg['local_choices'][group][risk]
            if kappa: expected_local.update((sid, risk, seed) for seed in SEEDS)
            expected_alias.update((sid, risk+'-'+mode, seed) for mode in ('LR', 'LOCAL') for seed in SEEDS)
    require(set(lm) == expected_local, 'only frozen selected nonOFF heads')
    physical, mapped, keys = {}, [], set()
    for alias in aliases:
        sid, risk, arm, seed = alias['scope_id'], alias['risk'], alias['arm_label'], alias['seed']
        require(risk in RISKS and arm in (risk+'-LR',risk+'-LOCAL') and seed in SEEDS,
                'logical risk, readout and metric seed agree')
        key = (sid, arm, seed); require(key in expected_alias and key not in keys, 'unique logical arm/seed key')
        keys.add(key); scope = cfg['scope_registry'][sid]; kappa = cfg['local_choices'][str(scope['outer'])+'/'+scope['target']][risk]
        e = om[sid, risk] if arm.endswith('-LR') or kappa == 0 else lm[sid, risk, seed]
        require(e.get('accepted') is True and e.get('risk_audit', {}).get('accepted') is True,
                'every physical dependency passed original-coordinate gates')
        for ak, ek in (('physical_path', 'path'), ('physical_sha256', 'sha256'),
                       ('physical_metadata_path', 'metadata_path'), ('physical_metadata_sha256', 'metadata_sha256'),
                       ('physical_complete_path', 'complete_path')):
            require(alias[ak] == e[ek], 'logical alias exact same scoped physical classifier')
        require(alias['kappa'] == (0 if arm.endswith('-LR') else kappa), 'unchanged selected kappa')
        dimension = int(e['risk_audit'].get('local_dimensions', 0))
        basis = e.get('basis_descriptor') if dimension else None
        identity = dict(scope_id=sid, parameter_sha256=e['sha256'],
                        coordinate_sha256=e['coordinate_descriptor']['sha256'],
                        basis_sha256=None if basis is None else basis['sha256'])
        pid = hashlib.sha256(c.data_bytes(identity)).hexdigest()
        physical.setdefault(pid, e)
        mapped.append(dict(scope_id=sid, risk=risk, arm=arm, seed=seed, kappa=alias['kappa'], physical_model_id=pid))
    require(keys == expected_alias and len(physical) <= 681, 'complete logical aliases and bounded physical forward count')
    return physical, mapped


def _prediction_identities(frame, scopes=None):
    import pandas as pd
    scopes = _ready()['scopes'] if scopes is None else scopes
    expected = {(sid, arm, seed) for sid in scopes for arm in ARMS for seed in SEEDS}
    keys = ['scope_id', 'arm', 'seed', 'visit_id']
    require(isinstance(frame, pd.DataFrame) and len(frame) == 34560 and not FORBIDDEN_POST & set(frame)
            and not frame[keys].isna().any().any() and not frame.duplicated(keys).any()
            and set(frame[['scope_id', 'arm', 'seed']].itertuples(index=False, name=None)) == expected
            and frame.groupby(keys[:-1]).size().eq(24).all(), 'all1440 models predict exactly24 label-free logical visits')
    visits = {}
    for sid, part in frame.groupby('scope_id', sort=False):
        ids = set(part.visit_id.astype(str))
        require(len(ids) == 24 and all(ids) and all(set(g.visit_id.astype(str)) == ids
                for _, g in part.groupby(['arm', 'seed'], sort=False)), 'same24 held visits in all same-role pipelines')
        visits[sid] = ids
    return visits


def frame_signature(frame):
    import pandas as pd
    h = hashlib.sha256(c.data_bytes(dict(columns=list(frame), dtypes=[str(d) for d in frame.dtypes])))
    h.update(pd.util.hash_pandas_object(frame, index=False).to_numpy().tobytes())
    return h.hexdigest()


class Barriers:
    def __init__(self):
        self.models = None; self.predictions = None; self.visits = {}

    def seal_models(self, registries, descriptor, revalidate=False):
        state = _ready(); canonical(descriptor['path'])
        require(descriptor['path'] == c.rel(FULL/'models-complete.json'), 'owned H1 global model seal')
        marker = c.auth_json(c.ROOT/descriptor['path'], descriptor['sha256'], 'owned all-model barrier')
        require(marker.get('passed') is True and marker.get('contract_sha256') == state['contract_sha'],
                'global model seal binds current H1 contract')
        for name in marker['files']:
            require(PurePosixPath(name).suffix.lower() not in ('.parquet', '.pcap', '.pcapng', '.npy', '.npz'),
                    'model barrier never opens a held/raw numerical package')
        c.verify_receipt(c.ROOT/descriptor['path'])
        frozen = {kind: _registry_value(marker, kind+'_registry', kind+'-registry.json')
                  for kind in ('local', 'off', 'logical')}
        for kind in frozen:
            require(c.data_bytes(frozen[kind]) == c.data_bytes(registries[kind]), 'provided registry equals immutable all-model seal')
        physical, aliases = _identities(frozen, state['cfg'])
        for e in [*frozen['local'], *frozen['off']]:
            for descriptor_value in (e,e['coordinate_descriptor'],e.get('basis_descriptor')):
                if descriptor_value is None: continue
                for pk,hk in (('path','sha256'),('metadata_path','metadata_sha256')):
                    canonical(descriptor_value[pk])
                    require(marker['files'].get(descriptor_value[pk]) == descriptor_value[hk],
                            'global seal directly binds model, coordinates and basis pair')
            canonical(e['complete_path'])
            require(marker['files'].get(e['complete_path']) == c.sha(c.ROOT/e['complete_path'])
                    or (marker['files'].get(e['path']) == e['sha256']
                        and marker['files'].get(e['metadata_path']) == e['metadata_sha256']),
                    'global seal directly identifies endpoint completion or parameter pair')
            end = c.verify_receipt(c.ROOT/e['complete_path'])
            require(end.get('scope_id') == e['scope_id'] and end.get('risk_fingerprint') == e['risk_fingerprint'],
                    'original scoped endpoint acceptance')
            for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
                require(end['files'].get(e[pk]) == e[hk], 'model parameter directly bound in accepted endpoint')
        self.models = deepcopy(descriptor)
        c.event(operation='H1_global_models_barrier_revalidated' if revalidate else 'H1_global_models_barrier_passed', logical_models=1440,
                physical_models=len(physical), H_post_reads=0, H_label_reads=0, numerical=False)
        return physical, aliases

    def allow_post(self):
        _ready(); require(self.models is not None, 'H-post locked before every logical model is sealed')

    def seal_predictions(self, frame, descriptor, revalidate=False):
        self.allow_post(); self.visits = _prediction_identities(frame)
        marker = c.auth_json(c.ROOT/descriptor['path'], descriptor['sha256'], 'all H1 logical predictions sealed')
        require(descriptor['path'] == c.rel(FULL/'predictions-complete.json'), 'owned global prediction barrier')
        c.verify_receipt(c.ROOT/descriptor['path'])
        require(marker.get('passed') is True and marker.get('rows') == 34560 and marker.get('labels_read') is False
                and marker.get('models_complete_sha256') == self.models['sha256']
                and marker.get('frame_signature') == frame_signature(frame), 'exact label-free global prediction seal')
        self.predictions = deepcopy(descriptor)
        c.event(operation='H1_global_predictions_barrier_revalidated' if revalidate else 'H1_global_predictions_barrier_passed', logical_rows=34560, H_label_reads=0, numerical=False)

    def allow_labels(self):
        self.allow_post(); require(self.predictions is not None, 'H-labels locked before all34560 predictions')


class EvaluationReader:
    def __init__(self, barriers):
        self.state = _ready(); self.barriers = barriers
        require(isinstance(barriers, Barriers), 'typed real barrier object')

    def _table(self, scope, kind):
        import pyarrow.dataset as ds
        state = _ready(); sid = scope['id'] if isinstance(scope, dict) else scope
        require(sid in state['scopes'] and (isinstance(scope, str) or scope == state['scopes'][sid]), 'exact outer evaluation role')
        require(kind in ('post', 'label'), 'no pre or target-U operation')
        self.barriers.allow_post() if kind == 'post' else self.barriers.allow_labels()
        definition = state['scopes'][sid]; d = state['cfg']['evaluation_entries'][sid][kind]
        require(d['kind'] == 'H-'+kind and '/'+sid+'/' in d['path']
                and d['path'].endswith('/H-'+kind+'.parquet'), 'no held sibling or oracle substitution')
        for pk, hk in (('path', 'sha256'), ('metadata_path', 'metadata_sha256')):
            canonical(d[pk]); require(state['cfg']['evaluation_fixed'].get(d[pk]) == d[hk], 'typed original producer authority')
        md = c.auth_json(c.ROOT/d['metadata_path'], d['metadata_sha256'], 'gated original H1 package metadata')
        require(md['role_id'] == sid and md['kind'] == 'H-'+kind and md['rows'] == 24 and md['sha256'] == d['sha256'],
                'unchanged exact per-role typed producer')
        expected = [d['source_id']]+(POS if kind == 'post' else ['content_id', 'label_id'])
        require(d['columns'] == expected and set(expected) <= set(md['columns']), 'exact narrow held columns')
        _ACCESS['H_'+kind+'_payload_reads'] += 1
        path = c.checked(c.ROOT/d['path'], d['sha256'], 'authorized H1 '+kind+' after its global seal')
        dataset = ds.dataset(str(path), format='parquet')
        require(dataset.count_rows() == 24 and set(expected) <= set(dataset.schema.names), 'exact24-row package')
        if kind == 'post':
            require(not FORBIDDEN_POST & set(md['columns']) and not FORBIDDEN_POST & set(dataset.schema.names),
                    'physical post capability excludes truth/content fields')
            predicate = ds.field(d['source_id']).is_valid()
        else:
            predicate = ds.field('content_id').isin(definition['validation_contents'])
        c.guard(); frame = dataset.to_table(columns=expected, filter=predicate).to_pandas(); c.guard()
        _ACCESS['H_'+kind+'_completed_reads'] += 1
        if d['source_id'] != 'visit_id': frame = frame.rename(columns={d['source_id']: 'visit_id'})
        c.event(operation='H1_actual_H_'+kind, scope_id=sid, path=d['path'], sha256=d['sha256'], rows=len(frame),
            columns=expected, numerical=True, data_scope='actual-H-'+kind,
            global_models_sealed=self.barriers.models is not None,
            global_predictions_sealed=self.barriers.predictions is not None,
            H_pre_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
        return sid, definition, frame

    def post(self, scope):
        import numpy as np
        import torch
        sid, _s, frame = self._table(scope, 'post')
        require(list(frame) == ['visit_id']+POS and len(frame) == 24 and frame.visit_id.is_unique
                and not frame.isna().any().any() and all(frame.visit_id.astype(str)), 'unique raw post-only24 visits')
        raw = frame[POS].to_numpy(dtype=np.float64)
        require(np.isfinite(raw).all() and torch.cuda.is_available(), 'finite post167 on CUDA64')
        return dict(x=torch.as_tensor(raw, device='cuda', dtype=torch.float64), visit_ids=frame.visit_id.astype(str).tolist())

    def labels(self, scope, visits):
        import numpy as np
        self.barriers.allow_labels(); sid = scope['id'] if isinstance(scope, dict) else scope
        require(len(visits) == len(set(visits)) == 24 and set(visits) == self.barriers.visits[sid], 'truth binds sealed visit identities')
        sid, definition, frame = self._table(scope, 'label')
        y = frame.label_id.map(dict(zip(LABELS, range(6))))
        require(list(frame) == ['visit_id', 'content_id', 'label_id'] and len(frame) == 24
                and frame.visit_id.is_unique and not frame.isna().any().any() and y.notna().all()
                and set(frame.visit_id.astype(str)) == set(visits)
                and set(frame.content_id) == set(definition['validation_contents'])
                and set(frame.content_id).isdisjoint(definition['train_contents'])
                and frame.groupby('label_id').size().eq(4).all() and frame.groupby('content_id').size().eq(4).all(),
                'complete six-class true held-content split, four repeats')
        frame['true_class'] = y.astype('int64'); frame['protocol'] = definition['target']
        frame['is_U'] = np.isin(y.to_numpy(int), definition['missing'])
        require(frame.is_U.sum() == 8, 'eight U and sixteen C true held visits')
        return frame


def _save(path, frame):
    stream = BytesIO(); frame.to_parquet(stream, index=False); c.atomic(path, stream.getvalue())


def _components(state, x, features):
    import torch
    require(x.is_cuda and x.dtype == features.dtype == torch.float64 and features.device == x.device,
            'actual post path remains CUDA float64')
    linear = x @ state['weight'].T
    bias = state['bias'][None].expand(len(x), -1)
    local = features @ state['local_weight'].T if features.shape[1] else torch.zeros_like(linear)
    total = linear+local+bias
    require(all(torch.isfinite(v).all() for v in (linear, local, bias, total)), 'finite three-term full logits')
    return linear, bias, local, total


def predict(registries, barrier=None, clock=None):
    """Deduplicated physical forwards, then exact1440 logical alias expansion."""
    import numpy as np
    import pandas as pd
    import torch
    try:
        from . import local_basis
    except ImportError:
        import local_basis
    global _BARRIERS
    state = _ready(); gates = Barriers()
    barrier = barrier or dict(path=c.rel(FULL/'models-complete.json'), sha256=c.sha(FULL/'models-complete.json'))
    physical, aliases = gates.seal_models(registries, barrier); _BARRIERS = gates
    reader = EvaluationReader(gates); records, physical_parts, files = [], [], []
    by_scope = {sid: [] for sid in state['scopes']}
    for pid, e in physical.items(): by_scope[e['scope_id']].append((pid, e))
    for index, scope in enumerate(state['scopes'].values()):
        c.guard(); sid = scope['id']; raw = reader.post(scope); entries = by_scope[sid]
        coordinate = entries[0][1]['coordinate_descriptor']
        require(all(e['coordinate_descriptor'] == coordinate for _pid, e in entries), 'same original preprocessing for every role arm')
        coords = torch.load(c.checked(c.ROOT/coordinate['path'], coordinate['sha256'], 'globally sealed original role coordinates'),
                            map_location='cuda', weights_only=True)
        require(coords['mu'].shape == coords['scale'].shape == (167,) and coords['mu'].dtype == coords['scale'].dtype == torch.float64
                and torch.isfinite(coords['mu']).all() and torch.isfinite(coords['scale']).all() and (coords['scale'] > 0).all(),
                'finite frozen float64 role scale, no test refit')
        x = (raw['x']-coords['mu'])/coords['scale']; basis_cache = {}; rows = []
        for pid, e in entries:
            c.guard(); model = torch.load(c.checked(c.ROOT/e['path'], e['sha256'], 'globally sealed physical classifier'),
                                          map_location='cuda', weights_only=True)
            for key in ('mu', 'scale'):
                if key in model: require(torch.equal(model[key], coords[key]), 'classifier and frozen role coordinate '+key)
            rank = int(e['risk_audit'].get('local_dimensions', 0))
            if rank:
                b = e['basis_descriptor']; key = b['sha256']
                if key not in basis_cache:
                    value = torch.load(c.checked(c.ROOT/b['path'], b['sha256'], 'same-role globally sealed post-only gate'),
                                       map_location='cuda', weights_only=True)
                    require(value['reference_rows'] == 352 and value['rank'] == rank and not value['synthetic_only'], 'actual outer gate reference')
                    basis_cache[key] = local_basis.transform(x, value)
                features = basis_cache[key]
            else: features = x.new_empty((24, 0))
            linear, bias, local, total = _components(model, x, features)
            parts = [v.detach().cpu().numpy() for v in (linear, bias, local, total)]
            for i, visit in enumerate(raw['visit_ids']):
                row = dict(scope_id=sid, role_id=sid, visit_id=visit, physical_model_id=pid,
                    physical_path=e['path'], protocol=scope['target'], query_deployment=scope['target'],
                    role_target=scope['target'], outer=scope['outer'], group=scope['group'],
                    prediction=int(parts[3][i].argmax()))
                for j in range(6):
                    row.update({f'linear_score{j}': float(parts[0][i,j]), f'bias_score{j}': float(parts[1][i,j]),
                                f'local_score{j}': float(parts[2][i,j]), f'logit_{j}': float(parts[3][i,j]),
                                f'score{j}': float(parts[3][i,j])})
                rows.append(row)
        part = pd.DataFrame(rows); physical_parts.append(part)
        path = FULL/'predictions/scopes'/sid/'physical-logits.parquet'; _save(path, part); files.append(path)
        if (index+1) % 10 == 0: c.progress('H1_Hpost_physical_inference', roles=index+1, H_pre_reads=0)
        del raw, x, model, features, basis_cache
    physical_frame = pd.concat(physical_parts, ignore_index=True)
    require(len(physical_frame) == 24*len(physical) <= 16344, 'single physical forward per unique scoped model')
    logical = pd.DataFrame(aliases).merge(physical_frame, on=['scope_id', 'physical_model_id'], how='left', validate='many_to_many')
    require(np.isfinite(logical[LOGITS].to_numpy()).all(), 'complete finite logical alias expansion')
    _prediction_identities(logical)
    physical_path, logical_path = FULL/'predictions/physical-logits.parquet', FULL/'predictions/logical-logits.parquet'
    _save(physical_path, physical_frame); _save(logical_path, logical)
    marker = FULL/'predictions-complete.json'
    c.seal(marker, [*files, physical_path, logical_path, c.ROOT/barrier['path']], rows=34560,
        physical_rows=len(physical_frame), physical_models=len(physical), labels_read=False,
        models_complete_path=barrier['path'], models_complete_sha256=barrier['sha256'],
        logical_path=c.rel(logical_path), physical_path=c.rel(physical_path),
        frame_signature=frame_signature(logical), contract_sha256=state['contract_sha'], H_pre_reads=0)
    result = dict(path=c.rel(marker), sha256=c.sha(marker), logical_path=c.rel(logical_path),
                  physical_path=c.rel(physical_path), logical_rows=34560, physical_rows=len(physical_frame))
    gates.seal_predictions(logical, result)
    return result


def score(predictionseal):
    """Labels only after the global label-free seal; no classifier replay."""
    import numpy as np
    import pandas as pd
    import torch
    state = _ready(); canonical(predictionseal['path'])
    require(predictionseal['path'] == c.rel(FULL/'predictions-complete.json'), 'owned global H1 prediction seal')
    marker = c.auth_json(c.ROOT/predictionseal['path'], predictionseal['sha256'], 'frozen all-role logical prediction receipt')
    c.verify_receipt(c.ROOT/predictionseal['path'])
    model_marker = c.read(c.ROOT/marker['models_complete_path'])
    registries = {kind: _registry_value(model_marker, kind+'_registry', kind+'-registry.json') for kind in ('local', 'off', 'logical')}
    gates = Barriers(); gates.seal_models(registries, dict(path=marker['models_complete_path'], sha256=marker['models_complete_sha256']), revalidate=True)
    path = marker['logical_path']; canonical(path)
    logical = pd.read_parquet(c.checked(c.ROOT/path, marker['files'][path], 'own frozen label-free logical predictions'))
    gates.seal_predictions(logical, predictionseal, revalidate=True); reader = EvaluationReader(gates); truths = []
    for scope in state['scopes'].values():
        sid = scope['id']; part = reader.labels(scope, sorted(gates.visits[sid])); part['scope_id'] = sid; truths.append(part)
    truth = pd.concat(truths, ignore_index=True)
    physical_truth = truth.drop_duplicates(['protocol', 'visit_id'])
    require(len(truth) == 1440 and len(physical_truth) == 480 and physical_truth.content_id.nunique() == 30
            and physical_truth.groupby('label_id').content_id.nunique().eq(5).all()
            and physical_truth.groupby(['protocol', 'content_id']).size().eq(4).all()
            and truth.groupby('visit_id').content_id.nunique().eq(1).all()
            and truth.groupby('visit_id').label_id.nunique().eq(1).all(), 'independent global30-content/480-visit truth consistency')
    # protocol is already role metadata in the post-only table, never a model input.
    merged = logical.merge(truth[['scope_id','visit_id','content_id','label_id','true_class','is_U']],
                           on=['scope_id','visit_id'], how='left', validate='many_to_one', sort=False)
    require(len(merged) == 34560 and not merged.isna().any().any(), 'all frozen prediction identities receive score-only truth')
    z = torch.as_tensor(merged[LOGITS].to_numpy(np.float64), device='cuda', dtype=torch.float64)
    y = torch.as_tensor(merged.true_class.to_numpy(np.int64), device='cuda'); row = torch.arange(len(z), device='cuda')
    lp = torch.log_softmax(z, 1); p = lp.exp(); one = torch.nn.functional.one_hot(y, 6).to(torch.float64)
    other = z.clone(); other[row,y] = -torch.inf
    for j in range(6): merged[f'logp{j}'] = lp[:,j].cpu().numpy(); merged[f'p{j}'] = p[:,j].cpu().numpy()
    merged['CE'] = (-lp[row,y]).cpu().numpy(); merged['Brier'] = (p-one).square().sum(1).cpu().numpy()
    merged['confidence'] = p.max(1).values.cpu().numpy(); merged['true_probability'] = p[row,y].cpu().numpy()
    merged['true_margin'] = (z[row,y]-other.max(1).values).cpu().numpy(); merged['entropy'] = (-(p*lp).sum(1)).cpu().numpy()
    merged['correct'] = merged.prediction.eq(merged.true_class)
    scored_path = FULL/'scoring/scored.parquet'; _save(scored_path, merged)
    audit_path = FULL/'scoring/global-content-audit.json'
    c.immutable(audit_path, dict(passed=True, roles=60, true_role_visits=1440, independent_contents=30,
        independent_visits=480, contents_per_business=5, split_disjoint=True, H_pre_reads=0))
    output = FULL/'scoring-complete.json'
    c.seal(output, [scored_path, audit_path, c.ROOT/predictionseal['path']], rows=34560, labels_read=True,
        predictions_complete_sha256=predictionseal['sha256'], contract_sha256=state['contract_sha'],
        scored_path=c.rel(scored_path), H_pre_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
    return dict(frame=merged, receipt=dict(path=c.rel(output),sha256=c.sha(output)),
                logical_rows=34560, true_role_visits=1440, independent_visits=480, independent_contents=30)


def engineering():
    """Exercise production identities/logits with manufactured arrays only.

    No descriptor here names a real payload.  It deliberately does not call
    configure(), predict(), score(), torch.load() or a typed reader.
    """
    import time
    import numpy as np
    import pandas as pd
    import torch
    started = time.perf_counter(); before = access_snapshot()
    require(torch.cuda.is_available(), 'CUDA64 artificial inference acceptance')
    scopes, choices, local, off, aliases = {}, {}, [], [], []
    for outer in range(5):
        for deployment in range(4):
            number = outer*4+deployment; group = f'f{outer}/d{deployment}'
            choices[group] = {risk: int(number < (13 if risk == 'S' else 12)) for risk in RISKS}
            for mask in range(3):
                sid = f'outer/f{outer}/d{deployment}/G{mask}'
                scopes[sid] = dict(id=sid, outer=f'f{outer}', target=f'd{deployment}')
                for risk in RISKS:
                    prefix = f'artificial/{sid}/{risk}'
                    base = dict(scope_id=sid,arm=risk,accepted=True,
                        path=prefix+'/off.pt',sha256=hashlib.sha256((prefix+'/off').encode()).hexdigest(),
                        metadata_path=prefix+'/off.json',metadata_sha256='m'+prefix,
                        complete_path=prefix+'/complete.json',
                        coordinate_descriptor=dict(sha256='coordinates-'+sid),
                        risk_audit=dict(accepted=True,local_dimensions=0))
                    off.append(base)
                    selected = choices[group][risk]
                    for seed in SEEDS:
                        if selected:
                            e = deepcopy(base); e.update(seed=seed,kappa=selected,
                                path=prefix+f'/local-{seed}.pt',sha256=hashlib.sha256((prefix+str(seed)).encode()).hexdigest(),
                                metadata_path=prefix+f'/local-{seed}.json',metadata_sha256='m'+prefix+str(seed),
                                complete_path=prefix+f'/local-{seed}-complete.json',
                                basis_descriptor=dict(sha256='basis-'+sid+str(seed)),
                                risk_audit=dict(accepted=True,local_dimensions=35))
                            local.append(e)
                        for mode in ('LR','LOCAL'):
                            endpoint = e if selected and mode == 'LOCAL' else base
                            alias = dict(scope_id=sid,risk=risk,arm_label=risk+'-'+mode,seed=seed,
                                         kappa=selected if mode == 'LOCAL' else 0)
                            for ak, ek in (('physical_path','path'),('physical_sha256','sha256'),
                                           ('physical_metadata_path','metadata_path'),
                                           ('physical_metadata_sha256','metadata_sha256'),
                                           ('physical_complete_path','complete_path')):
                                alias[ak] = endpoint[ek]
                            aliases.append(alias)
    cfg = dict(scope_registry=scopes,local_choices=choices)
    registries = dict(local=local,off=off,logical=aliases)
    physical, logical = _identities(registries,cfg)
    require(len(physical) == 681 and len(logical) == 1440, 'artificial full scientific matrix')
    rows = [dict(scope_id=a['scope_id'],arm=a['arm'],seed=a['seed'],visit_id=f'visit-{i}',
                 physical_model_id=a['physical_model_id']) for a in logical for i in range(24)]
    frame = pd.DataFrame(rows); visits = _prediction_identities(frame,scopes)
    require(len(visits) == 60 and len(frame) == 34560, 'full logical expansion and shared visit keys')
    original_signature = frame_signature(frame)
    invalid = frame.copy(); invalid.loc[0,'visit_id'] = invalid.loc[1,'visit_id']
    rejected = False
    try: _prediction_identities(invalid,scopes)
    except RuntimeError: rejected = True
    require(rejected and original_signature != frame_signature(invalid), 'duplicate/logit identity canary')
    rejected = False
    try: _prediction_identities(frame.assign(label_id='forbidden'),scopes)
    except RuntimeError: rejected = True
    require(rejected, 'truth fields rejected before prediction seal')
    # A zero-rank local definition aliases its OFF, rather than manufacturing
    # another forward merely because it has a separate logical definition.
    zero = deepcopy(registries); e = zero['local'][0]
    base = next(v for v in zero['off'] if v['scope_id'] == e['scope_id'] and v['arm'] == e['arm'])
    e['sha256'] = base['sha256']; e['risk_audit']['local_dimensions'] = 0
    for a in zero['logical']:
        if a['scope_id'] == e['scope_id'] and a['risk'] == e['arm'] and a['seed'] == e['seed'] and a['arm_label'].endswith('-LOCAL'):
            a['physical_sha256'] = e['sha256']
    require(len(_identities(zero,cfg)[0]) == 680, 'zero-rank exact physical deduplication')
    rng = np.random.default_rng(2026110201)
    x0, f0 = rng.normal(size=(24,167)), rng.normal(size=(24,35))
    w0, v0, b0 = rng.normal(size=(6,167)), rng.normal(size=(6,35)), rng.normal(size=6)
    tensor = lambda value: torch.as_tensor(value,device='cuda',dtype=torch.float64)
    state = dict(weight=tensor(w0),local_weight=tensor(v0),bias=tensor(b0))
    values = _components(state,tensor(x0),tensor(f0))
    reference = (x0@w0.T,np.broadcast_to(b0,(24,6)),f0@v0.T)
    reference = (*reference,reference[0]+reference[2]+reference[1])
    errors = [float(np.max(np.abs(value.cpu().numpy()-ref))) for value,ref in zip(values,reference)]
    require(max(errors) <= 1e-10, 'independent numpy CUDA64 full-logit decomposition')
    empty = tensor(np.empty((24,0))); off_state = dict(weight=state['weight'],bias=state['bias'])
    off_values = _components(off_state,tensor(x0),empty)
    require(torch.equal(off_values[2],torch.zeros_like(off_values[2])), 'OFF local branch algebraic zero')
    denied = []
    for operation in ('allow_post','allow_labels'):
        try: getattr(Barriers(),operation)()
        except RuntimeError: denied.append(operation)
    require(denied == ['allow_post','allow_labels'], 'premature post and label access denied')
    require(access_snapshot() == before, 'no held payload or truth read in synthetic acceptance')
    return dict(passed=True,synthetic_only=True,logical_models=1440,logical_rows=34560,
                scientific_definitions=681,exact_zero_rank_physical_count=680,
                independent_cuda_numpy_logit_max_abs=max(errors),logit_component_errors=errors,
                global_barrier_canaries=denied,rows_with_truth_rejected=True,
                H_payload_reads=0,H_pre_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
                device='cuda',dtype='float64',activity_seconds=time.perf_counter()-started)
