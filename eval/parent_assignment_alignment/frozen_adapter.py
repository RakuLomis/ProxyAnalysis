"""Read-only CMB1 heads; only authenticated prediction/audit definitions exist here.

The historical modules and their runners are never imported.  No fitting,
kernel construction, sampler, or historical write function is in the adapter.
"""
from common import *

VERSION = 'PAD1-readonly-CMB1-heads-v1'
HEAD_KEYS = ('P-LIN', 'P-LOCAL4', 'P-FOURIER8',
             'P-LOCAL4-GroupTarget', 'P-FOURIER8-GroupTarget')
_ADAPTER = None


def _extract(filename, functions, constants, namespace, *,
             source_directory='conditional_mean_bias', source_field='frozen_cmb_source_sha256'):
    path = ROOT/'eval'/source_directory/filename
    expected = contract()[source_field][rel(path)]
    checked(path, expected, 'PAD1 authenticated CMB1 prediction mathematics')
    tree = ast.parse(fs(path).read_text(encoding='utf-8-sig'), filename=str(path))
    selected, found = [], set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in functions:
            selected.append(node); found.add(node.name)
        elif isinstance(node, ast.Assign):
            names = {v.id for v in node.targets if isinstance(v, ast.Name)}
            if names and names <= set(constants):
                selected.append(node); found.update(names)
    require(found == set(functions)|set(constants), 'PAD1 frozen definition allowlist mismatch')
    require('fit' not in found, 'PAD1 head fitting is unavailable')
    exec(compile(ast.fix_missing_locations(ast.Module(body=selected, type_ignores=[])),
                 str(path), 'exec'), namespace)
    return expected


def adapter():
    global _ADAPTER
    if _ADAPTER is not None:
        for key, value in _ADAPTER.code_sha256.items():
            checked(ROOT/key, value, 'PAD1 frozen prediction code recheck')
        return _ADAPTER
    base = dict(torch=torch, np=np, pd=pd, math=math, require=require, tensor=tensor, device=device)
    basis = dict(base)
    bsha = _extract('context_basis.py',
                    {'_array', '_inputs', '_uncentered', 'transform', 'support'},
                    {'VERSION'}, basis)
    bmodule = types.SimpleNamespace(**{k:v for k,v in basis.items() if k not in base})
    head = dict(base, context_basis=bmodule)
    hsha = _extract('bias_head.py', {'_relative', '_audit', 'predict'}, {'VERSION'}, head)
    hmodule = types.SimpleNamespace(**{k:v for k,v in head.items() if k not in base})
    codec = dict(base); representation = dict(base)
    options = dict(source_directory='context_conditional_channel', source_field='fixed_source_sha256')
    csha = _extract('feasible_connection.py', {'parts','validate'}, {'LIMIT'}, codec, **options)
    rsha = _extract('representation.py', set(), {'LEVELS'}, representation, **options)
    aggregate = dict(base,validate=codec['validate'],LEVELS=representation['LEVELS'])
    asha = _extract('gpu_representation.py', {'summarize_views'}, set(), aggregate, **options)
    _ADAPTER = types.SimpleNamespace(version=VERSION, predict=head['predict'],
        transform=basis['transform'], support=basis['support'], basis=bmodule,
        head=hmodule, summarize_views=aggregate['summarize_views'], code_sha256={
            'eval/conditional_mean_bias/context_basis.py':bsha,
            'eval/conditional_mean_bias/bias_head.py':hsha,
            'eval/context_conditional_channel/feasible_connection.py':csha,
            'eval/context_conditional_channel/representation.py':rsha,
            'eval/context_conditional_channel/gpu_representation.py':asha})
    return _ADAPTER


def _asset(r, scope):
    require(scope['role_id'] == r['id'], 'PAD1 frozen head role/scope mismatch')
    registered = contract()['head_assets'][r['id']]
    require(scope['id'] in registered, 'PAD1 unregistered frozen head scope')
    return registered[scope['id']]


def load_error_pack(r, scope):
    """Load the already accepted training error cache, without constructing it."""
    guard(); entry = _asset(r, scope)
    marker = ROOT/entry['error_complete']
    receipt = sealed(old_file(marker, 'PAD1 frozen error producer receipt'))
    require(receipt['role_id'] == r['id'] and receipt['scope_id'] == scope['id']
            and receipt['train_contents'] == scope['train_contents'],
            'PAD1 frozen error-pack scope identity')
    payload = artifact(ROOT/entry['error_path'])
    require(len(payload['mass']) == 4*len(scope['train_contents'])
            and abs(float(payload['mass'].sum())-1.) <= 1e-12,
            'PAD1 frozen error-pack visit mass')
    for name in ('metaP', 'metaG'):
        if name in payload:
            payload[name] = pd.DataFrame(payload[name])
    payload['receipt'] = receipt; payload['marker'] = marker
    return payload


def load_heads(r, scope):
    """Select the five registered P/PGT heads from the immutable ten-head set."""
    guard(); entry = _asset(r, scope)
    receipt = sealed(old_file(ROOT/entry['complete_path'], 'PAD1 frozen head producer'))
    meta = read(old_file(ROOT/entry['model_metadata'], 'PAD1 frozen head metadata'))
    logs = read(old_file(ROOT/entry['logs_path'], 'PAD1 frozen head optimization receipt'))
    require(receipt['role_id'] == r['id'] and receipt['scope_id'] == scope['id']
            and receipt['heads'] == 10 and meta['role_id'] == r['id']
            and meta['scope_id'] == scope['id'] and logs['passed'] is True,
            'PAD1 immutable frozen head identity')
    all_heads = artifact(ROOT/entry['model_path'])
    require(len(all_heads) == 10 and set(HEAD_KEYS) <= set(all_heads),
            'PAD1 five registered heads must already exist')
    a = adapter(); models = {name:all_heads[name] for name in HEAD_KEYS}
    for name, model in models.items():
        require(model['context'] == scope['id']+'|'+name,
                'PAD1 frozen head context identity')
        require(model['version'] == a.head.VERSION and model['basis']['version'] == a.basis.VERSION,
                'PAD1 frozen model mathematics version')
        require(model['kind'] in {'LIN','LOCAL4','FOURIER8'}
                and model['theta'].dtype == torch.float64 and model['theta'].is_cuda
                and model['eta'].dtype == torch.float64 and model['eta'].is_cuda
                and model['eta'].shape == (167,)
                and bool(torch.isfinite(model['theta']).all())
                and bool(torch.isfinite(model['eta']).all()), 'PAD1 finite CUDA64 frozen head')
    for kind in ['LOCAL4','FOURIER8']:
        pair, group = models['P-'+kind], models['P-'+kind+'-GroupTarget']
        require(pair['kind'] == group['kind'] and pair['penalty'] == group['penalty'],
                'PAD1 PGT reuses original P design penalty')
        for key in ['training_q','feature_center','mass']:
            require(torch.equal(pair['basis'][key],group['basis'][key]),
                    'PAD1 immutable P/PGT shared basis: '+key)
    audit_read(ROOT/entry['model_path'], 'PAD1 five frozen P/PGT heads only',
               role_id=r['id'], scope_id=scope['id'], selected_heads=list(HEAD_KEYS),
               new_head_fits=0)
    return models


def audit_heads(r, scope, models, pack=None):
    """Replay the original CMB1 head risk; never solve or replace coefficients."""
    guard(); pack = load_error_pack(r, scope) if pack is None else pack
    a = adapter(); records = []
    for name in HEAD_KEYS:
        model = models[name]; error = pack['errorPGT' if name.endswith('GroupTarget') else 'errorP']
        require(torch.equal(model['basis']['training_q'], pack['qP'])
                and torch.equal(model['basis']['mass'], pack['mass']),
                'PAD1 frozen head exact training q/mass identity')
        psi = a.transform(model['basis'], pack['qP'])
        audit = a.head._audit(psi, error, pack['mass'], model['eta'],
                              model['theta'], model['penalty'])
        records.append(dict(head=name, **audit))
    return dict(passed=True, role_id=r['id'], scope_id=scope['id'], heads=records,
                frozen_source_sha256=a.code_sha256, new_head_fits=0)


