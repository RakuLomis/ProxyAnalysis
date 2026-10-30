"""Authenticated, pure CC1 algorithms bound only to the PTP1 runtime.

The historical runtime is never imported.  Pool tensors are opened only through
the finite P0 asset inventory, after identity and content-scope validation.
"""
from common import *
import ast
import hashlib
import json
import types
import numpy as np
import pandas as pd
import torch


VERSION = 'PTP1-frozen-CC1-adapter-v1'
SEED = 20261019
_ADAPTER = None


def _new_path(path):
    p = Path(path).resolve()
    require(p.is_relative_to(OUT.resolve()), 'PTP1 kernel write escaped new OUT')
    return p


def _new_read(path):
    return read(_new_path(path))


def _new_put(path, value, **meta):
    return put(_new_path(path), value, **meta)


def _new_artifact(path):
    return artifact(_new_path(path))


def _definitions(filename, names, namespace, constants=()):
    path = ROOT/'eval/context_conditional_channel'/filename
    expected = contract()['fixed_source_sha256'][rel(path)]
    checked(path, expected, 'PTP1-frozen-CC1-pure-source')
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
            'Frozen CC1 function/constant allowlist changed: '+filename)
    module = ast.Module(body=body, type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(path), 'exec'), namespace)
    return expected


def audit_pool_scope(pool, expected, forbidden=()):
    """Check full center, context and every residual donor's LOCO exclusion."""
    expected = sorted(str(v) for v in expected)
    forbidden = set(str(v) for v in forbidden)
    require(not set(expected) & forbidden, 'Held content entered PTP1 kernel scope')
    require(len(expected) >= 9, 'Frozen K8 donor LOCO requires at least nine contents')
    require(pool['contents'] == expected and pool['scope']['contents'] == expected,
            'Kernel donor contents differ from authenticated filtered scope')
    require(pool['context']['contents'] == expected and
            pool['full_model']['train_contents'] == expected,
            'Kernel context or full center includes excluded contents')
    require(pool['scope']['donor_loco_fits'] == len(expected) and
            pool['scope']['forbidden_query_reads'] == 0,
            'Historical residual donor-LOCO policy changed')
    require(len(pool['audits']) == len(expected)+1, 'Incomplete kernel LOCO audit')
    seen = []
    for record in pool['audits']:
        held = record['held']
        require(held is None or held in expected, 'Unexpected residual donor holdout')
        allowed = expected if held is None else [c for c in expected if c != held]
        require(record['train_contents'] == allowed and
                not forbidden & set(record['train_contents']),
                'Held content entered donor-OOF center')
        seen.append(held)
    require(len(seen) == len(set(seen)) and set(seen) == {None, *expected},
            'Missing or duplicate historical donor-center audit')
    return dict(passed=True, contents=expected, excluded=sorted(forbidden),
                logical_ridge=len(expected)+1, nearest_contents=8,
                center_context_residual_and_donor_exclusion=True)


def adapter():
    """Return frozen CUDA functions; do not import any historical common.py."""
    global _ADAPTER
    if _ADAPTER is not None:
        for name, expected in _ADAPTER.code_sha256.items():
            p = ROOT/name
            st = p.stat()
            signature = (st.st_size, st.st_mtime_ns)
            if _ADAPTER.code_stat[name] != signature:
                checked(p, expected, 'PTP1-frozen-CC1-source-recheck')
                _ADAPTER.code_stat[name] = signature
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
            'Frozen generator seed or content-neighbor count changed')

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


def pool_asset(r, kind, fold=None):
    """Resolve only P0's finite inventory; never discover/register at runtime."""
    require(kind in {'P', 'G'}, 'Unknown PTP1 relation capability')
    name = 'full' if fold is None else str(int(fold))
    require(fold is None or int(fold) in range(4), 'Unregistered C fold')
    entry = contract()['kernel_assets'][r['id']][kind][name]
    require(entry['task_id'] == r['id'] and entry['kind'] == kind,
            'Authenticated kernel task or P/G capability mismatch')
    expected = sorted(token('pq-content:', c) for c in r['C_contents'])
    held = []
    if fold is not None:
        f = [v for v in r['C_folds'] if v['index'] == int(fold)]
        require(len(f) == 1, 'C fold registry identity mismatch')
        expected, held = sorted(f[0]['train_tokens']), sorted(f[0]['held_tokens'])
    require(sorted(entry['train_tokens']) == expected and
            sorted(entry['held_tokens']) == held,
            'Authenticated kernel member scope differs from PTP1 fold')
    path = ROOT/entry['path']
    checked(path, entry['sha256'], 'PTP1-certified-'+kind+'-kernel-payload')
    meta_path = ROOT/entry['metadata_path']
    checked(meta_path, entry['metadata_sha256'], 'PTP1-certified-kernel-sidecar')
    meta = read(meta_path)
    audit_read(meta_path, 'PTP1-certified-kernel-sidecar', role_id=r['id'],
               kind=kind, fold=fold, sha256=entry['metadata_sha256'],
               train_tokens=expected, held_tokens=held)
    require(meta['sha256'] == entry['sha256'] and
            meta['input_sha256'] == entry['input_sha256'] and meta['kind'] == kind,
            'Authenticated historical pool sidecar identity changed')
    require('task_id' not in meta or meta['task_id'] == r['id'],
            'Historical pool sidecar belongs to another task')
    require(meta.get('pool_version', 'cc1-raw-encoded-loco-product-v1') ==
            'cc1-raw-encoded-loco-product-v1', 'Historical residual encoding changed')
    return entry


def load_pool(r, kind, fold=None):
    """Load only a registered full-C/subfold pool, without fitting any tensor."""
    guard()
    entry = pool_asset(r, kind, fold)
    path = ROOT/entry['path']
    audit_read(path, 'PTP1-certified-kernel', role_id=r['id'], kind=kind,
               fold=fold, sha256=entry['sha256'],
               input_sha256=entry['input_sha256'],
               train_tokens=entry['train_tokens'], held_tokens=entry['held_tokens'],
               numeric_tensor_load=True, certified_inventory_only=True)
    pool = torch.load(path, map_location=device(), weights_only=True)
    require(pool['kind'] == kind and pool['input_sha256'] == entry['input_sha256'],
            'Authenticated kernel tensor identity changed')
    require(pool['pool_version'] == 'cc1-raw-encoded-loco-product-v1',
            'Authenticated residual pool version changed')
    audit_pool_scope(pool, entry['train_tokens'], entry['held_tokens'])
    return pool
