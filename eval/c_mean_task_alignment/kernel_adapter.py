"""Hash-verified CC1 algorithms in the new, explicitly supplied CMA1 runtime.

No old module is imported and no old OUT is changed. Only allowlisted function
definitions and constants are compiled. New kernel caches must be below OUT.
"""
from common import *
import ast
import hashlib
import json
import types
import numpy as np
import pandas as pd
import torch


VERSION = 'CMA1-CC1-pure-adapter-v1'
_ADAPTER = None


def _new_path(path):
    p = Path(path).resolve()
    require(p.is_relative_to(OUT.resolve()), 'CMA1 kernel cache outside new OUT')
    return p


def _new_read(path):
    return read(_new_path(path))


def _new_put(path, value, **meta):
    return put(_new_path(path), value, **meta)


def _new_artifact(path):
    return artifact(_new_path(path))


def _definitions(filename, names, namespace, constants=()):
    path = ROOT/'eval/context_conditional_channel'/filename
    parent = old_read(OLD/'manifests/contract.json', 'CMA1-frozen-kernel-code')
    expected = parent['source_sha256'][rel(path)]
    require(sha(path) == expected, 'Frozen CC1 source hash changed: '+filename)
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    body, found = [], set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            body.append(node)
            found.add(node.name)
        elif isinstance(node, ast.Assign):
            targets = [v.id for v in node.targets if isinstance(v, ast.Name)]
            if targets and set(targets) <= set(constants):
                body.append(node)
                found.update(targets)
    require(found == set(names) | set(constants),
            'Frozen function allowlist changed: '+filename)
    module = ast.Module(body=body, type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(path), 'exec'), namespace)
    return expected


def audit_pool_scope(pool, expected, forbidden=()):
    expected = sorted(str(v) for v in expected)
    forbidden = set(str(v) for v in forbidden)
    require(not set(expected) & forbidden, 'Held C entered kernel training contents')
    require(pool['contents'] == expected and pool['scope']['contents'] == expected,
            'Kernel donor contents differ from filtered scope')
    require(pool['context']['contents'] == expected and
            pool['full_model']['train_contents'] == expected,
            'Context or complete center contains excluded C')
    require(pool['scope']['donor_loco_fits'] == len(expected) and
            pool['scope']['forbidden_query_reads'] == 0,
            'Kernel donor LOCO policy changed')
    require(len(pool['audits']) == len(expected)+1, 'Incomplete donor-center audit')
    seen = []
    for record in pool['audits']:
        held = record['held']
        require(held is None or held in expected, 'Unexpected donor holdout')
        allowed = expected if held is None else [c for c in expected if c != held]
        require(record['train_contents'] == allowed and
                not forbidden & set(record['train_contents']),
                'Held C entered residual OOF donor center')
        seen.append(held)
    require(len(seen) == len(set(seen)) and set(seen) == {None, *expected},
            'Missing or duplicate residual donor center')
    return dict(passed=True, contents=expected, excluded=sorted(forbidden),
                logical_ridge=len(expected)+1, nearest_contents=8,
                center_context_residual_and_donor_exclusion=True)


def adapter():
    global _ADAPTER
    if _ADAPTER is not None:
        for path, expected in _ADAPTER.code_sha256.items():
            p = ROOT/path
            stat = p.stat()
            signature = (stat.st_size, stat.st_mtime_ns)
            if _ADAPTER.code_stat[path] != signature:
                require(sha(p) == expected, 'Frozen CC1 code changed after adapter construction')
                _ADAPTER.code_stat[path] = signature
        return _ADAPTER
    base = dict(np=np, pd=pd, torch=torch, json=json, hashlib=hashlib,
                Path=Path, require=require, tensor=tensor, device=device,
                guard=guard, ATOMIC=ATOMIC, FEATURES=FEATURES,
                read=_new_read, put=_new_put, artifact=_new_artifact)
    code = {}
    codec = dict(base)
    code['eval/context_conditional_channel/feasible_connection.py'] = _definitions(
        'feasible_connection.py', {'parts', 'validate', 'minimum', 'encode', 'decode'},
        codec, {'LIMIT'})
    ctx = dict(base)
    code['eval/context_conditional_channel/context.py'] = _definitions(
        'context.py', {'validate_frame', 'visit_context', 'rows', 'fit_scope', 'local_pool'},
        ctx, {'CONTEXT_VERSION', 'CONTEXT_NAMES', 'K_CONTENTS'})
    context_module = types.SimpleNamespace(**{k: v for k, v in ctx.items() if k not in base})
    center = dict(base, visit_conditions=context_module,
                  encode=codec['encode'], decode=codec['decode'])
    center_names = {'from_atomic', 'masses', 'target', 'inputs', 'fit',
                    'predict_latent', 'predict', 'fit_loco_batch'}
    code['eval/context_conditional_channel/center.py'] = _definitions(
        'center.py', center_names, center)
    center_module = types.SimpleNamespace(**{k: center[k] for k in center_names})
    residual = dict(base, visit_conditions=context_module,
                    encode=codec['encode'], fit=center['fit'], target=center['target'],
                    predict_latent=center['predict_latent'],
                    fit_loco_batch=center['fit_loco_batch'])
    code['eval/context_conditional_channel/residual_pool.py'] = _definitions(
        'residual_pool.py', {'fingerprint', '_canonical_positions', '_ordered_visits',
                             '_fit_cached', '_padded', 'build_kernel'},
        residual, {'POOL_VERSION'})
    sampler = dict(base, visit_conditions=context_module,
                   predict_latent=center['predict_latent'], decode=codec['decode'])
    code['eval/context_conditional_channel/sampler.py'] = _definitions(
        'sampler.py', {'_seed', '_generator', '_method', 'local_parameters', '_draw',
                       'shuffle_views', 'generate'}, sampler, {'SEED'})
    rep = dict(base)
    code['eval/context_conditional_channel/representation.py'] = _definitions(
        'representation.py', set(), rep, {'LEVELS'})
    agg = dict(base, validate=codec['validate'], LEVELS=rep['LEVELS'])
    code['eval/context_conditional_channel/gpu_representation.py'] = _definitions(
        'gpu_representation.py', {'summarize_views'}, agg)
    require(sampler['SEED'] == SEED and ctx['K_CONTENTS'] == 8,
            'Frozen generator seed or local-content count changed')

    def fit_kernel(a, b, kind, cache_dir):
        directory = _new_path(cache_dir)
        pool = residual['build_kernel'](a, b, kind, directory)
        audit_pool_scope(pool, sorted(a.content_token.astype(str).unique()))
        return pool

    _ADAPTER = types.SimpleNamespace(version=VERSION, fit_kernel=fit_kernel,
        generate=sampler['generate'], sampler=types.SimpleNamespace(**sampler),
        summarize_views=agg['summarize_views'], decode=codec['decode'],
        encode=codec['encode'], validate=codec['validate'], context=context_module,
        center=center_module, code_sha256=code,
        code_stat={p: ((ROOT/p).stat().st_size, (ROOT/p).stat().st_mtime_ns) for p in code})
    return _ADAPTER


def load_full_pool(r, kind):
    """Only the exact old role's completed full-C pool; never a new fit."""
    require(kind in {'P', 'G'}, 'Unknown frozen relation kind')
    directory = OLD/'kernels'/r['id']/kind
    marker = old_read(directory/'complete.json', 'CMA1-full-pool-metadata')
    path = directory/'pool.pt'
    require(marker.get('passed') is True and marker['task_id'] == r['id'] and
            marker['kind'] == kind and rel(path) in marker['files'],
            'Old full-C kernel completion identity changed')
    require(sha(path) == marker['files'][rel(path)], 'Old full-C pool hash changed')
    pool = old_artifact(path, 'CMA1-full-pool')
    require(pool['kind'] == kind and pool['input_sha256'] == marker['input_sha256'],
            'Old full-C kernel input identity changed')
    expected = sorted(token('pq-content:', c) for c in r['C_contents'])
    audit_pool_scope(pool, expected)
    return pool
