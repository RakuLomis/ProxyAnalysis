"""Authenticated CC1 algorithms, isolated in the CMB1 output namespace.

No historical runtime is imported.  A registered set of contents denotes a
complete residual kernel, not merely one of a larger kernel's LOCO centers.
"""
from common import *
import ast
import types

VERSION = 'CMB1-frozen-CC1-scope-adapter-v1'
_ADAPTER = None


def _new_path(path):
    p = Path(path).resolve()
    require(p.is_relative_to(OUT.resolve()), 'CMB1 kernel cache outside new OUT')
    return p


def _definitions(filename, names, namespace, constants=()):
    path = ROOT / 'eval/context_conditional_channel' / filename
    expected = contract()['fixed_source_sha256'][rel(path)]
    checked(path, expected, 'CMB1-frozen-CC1-function-source')
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    nodes, found = [], set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            nodes.append(node)
            found.add(node.name)
        elif isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if targets and set(targets) <= set(constants):
                nodes.append(node)
                found.update(targets)
    require(found == set(names) | set(constants), 'CMB1 frozen function allowlist mismatch: ' + filename)
    module = ast.Module(body=nodes, type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(path), 'exec'), namespace)
    return expected


def audit_pool_scope(pool, expected, forbidden=()):
    expected = sorted(map(str, expected))
    forbidden = set(map(str, forbidden))
    require(len(expected) >= 9 and not set(expected) & forbidden,
            'CMB1 kernel requires nine legal contents and exclusion')
    require(pool['pool_version'] == 'cc1-raw-encoded-loco-product-v1', 'Frozen residual pool version')
    require(pool['contents'] == expected and pool['scope']['contents'] == expected,
            'Kernel residual donor contents differ from registered scope')
    require(pool['context']['contents'] == expected and pool['full_model']['train_contents'] == expected,
            'Kernel center/context outside scope')
    require(pool['scope']['donor_loco_fits'] == len(expected) and
            pool['scope']['forbidden_query_reads'] == 0, 'Kernel donor exclusion policy')
    require(len(pool['audits']) == len(expected) + 1, 'Incomplete donor LOCO kernel audit')
    holds = []
    for record in pool['audits']:
        held = record['held']
        require(held is None or held in expected, 'Unknown donor holdout')
        train = expected if held is None else [c for c in expected if c != held]
        require(record['train_contents'] == train and not forbidden & set(train),
                'Outer held content entered donor LOCO center')
        holds.append(held)
    require(len(holds) == len(set(holds)) and set(holds) == {None, *expected},
            'Duplicate/missing donor LOCO center')
    return dict(passed=True, contents=expected, excluded=sorted(forbidden),
                logical_ridge=len(expected) + 1, nearest_contents=8,
                center_context_residual_and_donor_exclusion=True)


def adapter():
    global _ADAPTER
    if _ADAPTER is not None:
        for name, digest in _ADAPTER.code_sha256.items():
            checked(ROOT / name, digest, 'CMB1 frozen kernel recheck')
        return _ADAPTER
    base = dict(np=np, pd=pd, torch=torch, json=json, hashlib=hashlib, Path=Path,
                require=require, tensor=tensor, device=device, guard=guard,
                ATOMIC=ATOMIC, FEATURES=FEATURES,
                read=lambda p: read(_new_path(p)),
                put=lambda p, value, **kw: put(_new_path(p), value, **kw),
                artifact=lambda p: artifact(_new_path(p)))
    code, codec = {}, dict(base)
    code['eval/context_conditional_channel/feasible_connection.py'] = _definitions(
        'feasible_connection.py', {'parts', 'validate', 'minimum', 'encode', 'decode'}, codec, {'LIMIT'})
    ctx = dict(base)
    code['eval/context_conditional_channel/context.py'] = _definitions(
        'context.py', {'validate_frame', 'visit_context', 'rows', 'fit_scope', 'local_pool'}, ctx,
        {'CONTEXT_VERSION', 'CONTEXT_NAMES', 'K_CONTENTS'})
    context_module = types.SimpleNamespace(**{k: v for k, v in ctx.items() if k not in base})
    center = dict(base, visit_conditions=context_module, encode=codec['encode'], decode=codec['decode'])
    cnames = {'from_atomic', 'masses', 'target', 'inputs', 'fit', 'predict_latent', 'predict', 'fit_loco_batch'}
    code['eval/context_conditional_channel/center.py'] = _definitions('center.py', cnames, center)
    residual = dict(base, visit_conditions=context_module, encode=codec['encode'],
                    fit=center['fit'], target=center['target'], predict_latent=center['predict_latent'],
                    fit_loco_batch=center['fit_loco_batch'])
    code['eval/context_conditional_channel/residual_pool.py'] = _definitions(
        'residual_pool.py', {'fingerprint', '_canonical_positions', '_ordered_visits', '_fit_cached',
                             '_padded', 'build_kernel'}, residual, {'POOL_VERSION'})
    sampler = dict(base, visit_conditions=context_module, predict_latent=center['predict_latent'],
                   decode=codec['decode'])
    code['eval/context_conditional_channel/sampler.py'] = _definitions(
        'sampler.py', {'_seed', '_generator', '_method', 'local_parameters', '_draw', 'shuffle_views', 'generate'},
        sampler, {'SEED'})
    rep = dict(base)
    code['eval/context_conditional_channel/representation.py'] = _definitions(
        'representation.py', set(), rep, {'LEVELS'})
    agg = dict(base, validate=codec['validate'], LEVELS=rep['LEVELS'])
    code['eval/context_conditional_channel/gpu_representation.py'] = _definitions(
        'gpu_representation.py', {'summarize_views'}, agg)
    require(sampler['SEED'] == 20261019 and ctx['K_CONTENTS'] == 8,
            'Frozen CC1 generator seed/local-pool policy changed')
    _ADAPTER = types.SimpleNamespace(
        version=VERSION, fit_kernel=residual['build_kernel'], fingerprint=residual['fingerprint'],
        generate=sampler['generate'], sampler=types.SimpleNamespace(**sampler),
        summarize_views=agg['summarize_views'], decode=codec['decode'], encode=codec['encode'],
        validate=codec['validate'], context=context_module,
        center=types.SimpleNamespace(**{k: center[k] for k in cnames}), code_sha256=code)
    return _ADAPTER


def _historical_entry(r, kind, tokens):
    assets = contract().get('kernel_assets', {}).get(r['id'], {}).get(kind, {})
    values = list(assets.values()) if isinstance(assets, dict) else list(assets)
    candidates = [v for v in values if sorted(v['train_tokens']) == tokens]
    require(len(candidates) <= 1, 'Multiple historical kernels for exact CMB1 scope')
    return candidates[0] if candidates else None


def _recover_long_directory(r, kind, contents, tokens, scope_key, pre, post, directory):
    """Copy only hash- and input-certified current-run center endpoints.

    The legacy directory and failed-run receipts are never moved or modified.
    A center computed but not successfully serialized is not a reusable endpoint.
    This function performs no model load, optimization or numeric substitution.
    """
    legacy = OUT/'kernels'/r['id']/kind/scope_key
    if legacy == directory or not fs(legacy).exists():
        return None
    rp=directory/'path-recovery.json'
    if fs(rp).exists():
        recovery=read(rp)
        require(recovery['scope_key_sha256']==scope_key and recovery['kind']==kind and
                recovery['train_tokens']==tokens and recovery['role_id']==r['id'],
                'Long-path recovery directory digest collision')
        for item in recovery['copied_centers']:
            checked(ROOT/item['source_path'],item['payload_sha256'],'Preserved legacy center source')
            checked(ROOT/item['destination_path'],item['payload_sha256'],'Recovered compatible center')
            checked(ROOT/item['source_metadata_path'],item['metadata_sha256'],'Legacy center metadata')
            checked(ROOT/item['destination_metadata_path'],item['metadata_sha256'],'Recovered metadata')
        return recovery
    a=adapter(); copied=[]; skipped=[]
    for held in [None,*tokens]:
        name='full-model.pt' if held is None else 'loco-'+hashlib.sha256(held.encode()).hexdigest()+'.pt'
        source=legacy/name; side=source.with_suffix('.json')
        if not fs(source).exists() or not fs(side).exists():
            skipped.append(dict(held=held,name=name,status='not_serialized_or_unsealed_not_reusable'))
            continue
        meta=read(side)
        aa=pre if held is None else pre[pre.content_token.astype(str)!=held].reset_index(drop=True)
        bb=post if held is None else post[post.content_token.astype(str)!=held].reset_index(drop=True)
        expected=tokens if held is None else [c for c in tokens if c!=held]
        fingerprint=a.fingerprint(aa,bb,kind)
        require(meta['kind']==kind and meta['input_sha256']==fingerprint and
                meta['train_contents']==expected and
                meta['pool_version']=='cc1-raw-encoded-loco-product-v1',
                'Legacy partial center kind/input/member mismatch')
        checked(source,meta['sha256'],'Legacy partial accepted center payload')
        destination=writable(directory/name); target_side=destination.with_suffix('.json')
        side_sha=sha(side)
        for src,dst,digest in [(source,destination,meta['sha256']),(side,target_side,side_sha)]:
            if fs(dst).exists():
                checked(dst,digest,'Existing compatible recovered center')
            else:
                temporary=dst.with_name(dst.name+'.'+uuid.uuid4().hex[:8]+'.tmp')
                shutil.copyfile(fs(src),fs(temporary))
                replace(temporary,dst)
                checked(dst,digest,'Copied compatible recovered center')
        copied.append(dict(held=held,source_path=rel(source),destination_path=rel(destination),
                           source_metadata_path=rel(side),destination_metadata_path=rel(target_side),
                           payload_sha256=meta['sha256'],metadata_sha256=side_sha,
                           input_sha256=fingerprint,train_tokens=expected))
    recovery=dict(passed=True,version='CMB1-long-path-current-center-recovery-v1',role_id=r['id'],
                  kind=kind,scope_key_sha256=scope_key,train_contents=contents,train_tokens=tokens,
                  legacy_directory=rel(legacy),new_directory=rel(directory),
                  copied_centers=copied,unserialized_centers=skipped,
                  old_stop_and_directory_preserved=True,new_model_fits=0,
                  prior_unsaved_computation_not_reusable=True,
                  interrupted_compute_cost_requires_original_stop_ledger=True)
    write(rp,recovery)
    return recovery


def get_pool(r, kind, train_contents, *, purpose='CMB1-registered-kernel'):
    """Get a certified old kernel or build the same algorithm in a new scope."""
    import scopes
    from capabilities import target_atomic
    guard()
    require(kind in {'P', 'G'}, 'Unknown CMB1 relation')
    registered = scopes.kernel_scope(r, list(train_contents))
    contents = sorted(map(str, registered['train_contents']))
    tokens = sorted(token('pq-content:', c) for c in contents)
    forbidden = sorted(set(token('pq-content:', c) for c in r['C_contents']) - set(tokens))
    entry = _historical_entry(r, kind, tokens)
    started = time.perf_counter()
    if entry is not None:
        path = ROOT / entry['path']
        checked(old_file(path, purpose), entry['sha256'], 'Exact-scope historical kernel')
        side = old_file(ROOT / entry['metadata_path'], 'Historical pool sidecar')
        meta = read(side)
        require(meta['sha256'] == entry['sha256'] and meta['kind'] == kind and
                meta['input_sha256'] == entry['input_sha256'], 'Old kernel sidecar identity')
        pool = artifact(path)
        require(pool['kind'] == kind and pool['input_sha256'] == entry['input_sha256'],
                'Historical pool payload identity')
        audit = audit_pool_scope(pool, tokens, forbidden)
        audit_read(path, purpose, role_id=r['id'], kind=kind, train_contents=contents,
                   train_tokens=tokens, numeric_tensor_load=True)
        return pool, dict(**audit, path=rel(path), input_sha256=pool['input_sha256'],
                          reused_historical=True, new_center_fits=0,
                          seconds=time.perf_counter()-started)
    scope_key = hashlib.sha256(json.dumps(tokens, separators=(',', ':')).encode()).hexdigest()
    directory = OUT / 'kernels' / r['id'] / kind / scope_key[:24]
    marker = directory / 'complete.json'
    if marker.exists():
        info = sealed(marker)
        require(info['kind'] == kind and info['role_id'] == r['id'] and info['train_tokens'] == tokens and
                info['scope_key_sha256']==scope_key,
                'CMB1 saved kernel registered scope mismatch')
        pool = artifact(directory / 'pool.pt')
        require(pool['input_sha256'] == info['input_sha256'], 'CMB1 own kernel input mismatch')
        audit = audit_pool_scope(pool, tokens, forbidden)
        return pool, dict(**audit, path=rel(directory/'pool.pt'), input_sha256=pool['input_sha256'],
                          reused_historical=False, reused_current=True, new_center_fits=0,
                          seconds=time.perf_counter()-started)
    pre, post = target_atomic(r, kind, contents, side='both', purpose='kernel-fit')
    a = adapter()
    input_sha = a.fingerprint(pre, post, kind)
    recovery = _recover_long_directory(r,kind,contents,tokens,scope_key,pre,post,directory)
    existing = directory / 'pool.pt'
    was_ready = existing.exists()
    pool = a.fit_kernel(pre, post, kind, directory)
    require(pool['kind'] == kind and pool['input_sha256'] == input_sha,
            'New kernel numeric input identity changed')
    audit = audit_pool_scope(pool, tokens, forbidden)
    new_count = 0 if was_ready else sum(not bool(v.get('reused', False)) for v in pool['audits'])
    files = sorted(p for p in directory.iterdir() if p.is_file() and p.suffix in {'.json', '.pt'})
    info = dict(**audit, version=VERSION, role_id=r['id'], kind=kind,
                train_contents=contents, train_tokens=tokens, input_sha256=input_sha,
                scope_key_sha256=scope_key,
                reused_historical=False, reused_current=was_ready, new_center_fits=new_count,
                compatible_partial_centers_copied=0 if recovery is None else len(recovery['copied_centers']),
                seconds=time.perf_counter()-started, frozen_code_sha256=a.code_sha256)
    seal(marker, files, **{k:v for k,v in info.items() if k!='passed'})
    progress('kernel_complete', role_id=r['id'], kind=kind, contents=len(contents),
             new_center_fits=new_count)
    return pool, dict(**info, path=rel(directory/'pool.pt'))
