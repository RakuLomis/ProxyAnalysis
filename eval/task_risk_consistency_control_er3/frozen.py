"""TRC1 frozen CC1/CMA1 numerical replay, without legacy runtime imports.

Only SHA-authorized pure definitions are installed.  Source-training M8 clouds,
the independent original-sampler zero replay, codec, and POS167 aggregation use
the original bodies; no Ridge fit, kernel construction, or old output writer is
loaded.  The caller owns typed data capabilities and whole-content exclusion.
"""
from __future__ import annotations

import ast
from collections import OrderedDict
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import torch

import common as c

_ADAPTER = None
_CLOUD = None
_SOURCES = {}
_FUNCTIONS = {}


def _deny_fit(*args, **kwargs):
    raise RuntimeError('TRC1 frozen adapter cannot fit or construct a kernel')


def _expected(path):
    name = c.rel(path)
    expected = getattr(c, '_ASSETS', {}).get(name)
    if expected is None:
        if path.parent.name == 'context_conditional_channel':
            expected = c.read_json(c.OLD/'manifests/contract.json')['source_sha256'].get(name)
        else:
            expected = c.read_json(c.LEGACY/'manifests/execution-code.json')['files'].get(name)
    c.require(isinstance(expected, str) and len(expected) == 64,
              'Frozen source has no authorized SHA: '+name)
    return expected


def _definitions(folder, filename, names, namespace, constants=()):
    path = c.ROOT/'eval'/folder/filename
    expected = _expected(path)
    c.checked(path, expected, 'TRC1-frozen-source')
    payload = path.read_bytes()
    c.require(hashlib.sha256(payload).hexdigest() == expected,
              'Frozen source changed before AST compilation: '+c.rel(path))
    tree = ast.parse(payload.decode('utf-8-sig'), filename=str(path))
    wanted, allowed, found, body = set(names), set(constants), set(), []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in wanted:
            body.append(node)
            found.add(node.name)
        elif isinstance(node, ast.Assign):
            targets = [v.id for v in node.targets if isinstance(v, ast.Name)]
            if targets and len(targets) == len(node.targets) and set(targets) <= allowed:
                body.append(node)
                found.update(targets)
    c.require(found == wanted | allowed, 'Frozen AST allowlist changed: '+c.rel(path))
    c.require(not wanted.intersection({'fit','fit_scope','fit_loco_batch','fit_kernel',
        'build_kernel','train_tasks','run_full','fit_linear','_fit_cached'}),
        'Training definitions are prohibited in the frozen adapter')
    module = ast.Module(body=body, type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(path), 'exec'), namespace)
    name = c.rel(path)
    _SOURCES[name] = expected
    _FUNCTIONS[name] = dict(functions=sorted(wanted), constants=sorted(allowed))


def _base():
    return dict(np=np, pd=pd, torch=torch, json=json, hashlib=hashlib, Path=Path,
        require=c.require, tensor=c.tensor, device=c.device, guard=c.guard,
        ATOMIC=c.ATOMIC, FEATURES=c.FEATURES, SEED=20261019)


def adapter():
    """Read-only P/G codec, context, predictor, sampler, and aggregation."""
    global _ADAPTER
    if _ADAPTER is not None:
        for name, expected in _SOURCES.items():
            path = c.ROOT/name
            stat = path.stat()
            signature = (stat.st_size, stat.st_mtime_ns)
            if _ADAPTER.code_stat.get(name) != signature:
                c.checked(path, expected, 'TRC1-frozen-source-revalidation')
                _ADAPTER.code_stat[name] = signature
        return _ADAPTER
    base = _base()
    codec = dict(base)
    _definitions('context_conditional_channel','feasible_connection.py',
        {'parts','validate','minimum','encode','decode'},codec,{'LIMIT'})
    context = dict(base)
    context_names = {'validate_frame','visit_context','rows','local_pool'}
    _definitions('context_conditional_channel','context.py',context_names,context,
        {'CONTEXT_VERSION','CONTEXT_NAMES','K_CONTENTS'})
    context_module = SimpleNamespace(**{k:context[k] for k in context_names},
        CONTEXT_VERSION=context['CONTEXT_VERSION'], CONTEXT_NAMES=context['CONTEXT_NAMES'],
        K_CONTENTS=context['K_CONTENTS'], fit_scope=_deny_fit)
    center = dict(base, visit_conditions=context_module, encode=codec['encode'])
    _definitions('context_conditional_channel','center.py',
        {'from_atomic','inputs','predict_latent'},center)
    center_module = SimpleNamespace(from_atomic=center['from_atomic'],inputs=center['inputs'],
        predict_latent=center['predict_latent'],fit=_deny_fit,fit_loco_batch=_deny_fit)
    sampler = dict(base,visit_conditions=context_module,
        predict_latent=center['predict_latent'],decode=codec['decode'])
    sampler_names = {'_seed','_generator','_method','local_parameters','_draw',
                     'shuffle_views','generate'}
    _definitions('context_conditional_channel','sampler.py',sampler_names,sampler,{'SEED'})
    representation = dict(base)
    _definitions('context_conditional_channel','representation.py',set(),representation,{'LEVELS'})
    aggregation = dict(base,validate=codec['validate'],LEVELS=representation['LEVELS'])
    _definitions('context_conditional_channel','gpu_representation.py',
        {'summarize_views'},aggregation)
    c.require(sampler['SEED'] == 20261019 and context['K_CONTENTS'] == 8,
              'Frozen seed or nearest-content count changed')
    _ADAPTER = SimpleNamespace(context=context_module,center=center_module,
        sampler=SimpleNamespace(**{k:sampler[k] for k in sampler_names}),
        generate=sampler['generate'],decode=codec['decode'],encode=codec['encode'],
        validate=codec['validate'],summarize_views=aggregation['summarize_views'],
        fit_kernel=_deny_fit,build_kernel=_deny_fit,code_sha256=_SOURCES,
        code_stat={name:((c.ROOT/name).stat().st_size,(c.ROOT/name).stat().st_mtime_ns)
                   for name in _SOURCES})
    return _ADAPTER


def _cloud_api():
    global _CLOUD
    if _CLOUD is None:
        adapter()
        namespace = dict(_base(),adapter=adapter,_CLOUD_BATCH_CACHE=OrderedDict())
        _definitions('c_mean_task_alignment','latent_cloud.py',
            {'make_visit','_delta','summarize_with_audit','summarize',
             '_cloud_buckets','_masked_summary','_decoder_counts','summarize_clouds'},
            namespace,{'VERSION'})
        _CLOUD = namespace
    return _CLOUD


def make_visit(pool, g, M, purpose, key):
    """Original P/G M8 cloud with exact original independent zero replay."""
    c.guard()
    c.require(isinstance(M,int) and M == 8 and pool.get('kind') in {'P','G'},
              'TRC1 training/Mean replay requires a P/G M8 cloud')
    c.require(isinstance(purpose,str) and purpose and isinstance(key,str) and key,
              'A cloud requires its caller-frozen purpose and random key')
    return _cloud_api()['make_visit'](pool,g,M,purpose,key)


def _cloud(cloud):
    c.require(cloud.get('views') == 8 and cloud.get('zero_replay',{}).get('passed') is True,
              'TRC1 requires an accepted original-sampler M8 cloud')


def summarize(cloud, delta):
    c.guard()
    _cloud(cloud)
    return _cloud_api()['summarize'](cloud,delta)


def summarize_with_audit(cloud, delta):
    c.guard()
    _cloud(cloud)
    return _cloud_api()['summarize_with_audit'](cloud,delta)


def summarize_clouds(clouds, deltas):
    """Unchanged <=32-candidate batching, including per-candidate rejection."""
    c.guard()
    c.require(isinstance(clouds,(list,tuple)) and len(clouds)>0,
              'TRC1 batched summary requires registered M8 clouds')
    for cloud in clouds:
        _cloud(cloud)
    return _cloud_api()['summarize_clouds'](clouds,deltas)


def provenance():
    return dict(source_sha256=dict(_SOURCES),loaded_definitions=dict(_FUNCTIONS),
        original_function_bodies_unchanged=True,legacy_runtime_imported=False,
        fit_definitions_loaded=False,kernel_training_calls=0,P_and_G_supported=True,
        M=8,zero_replay='independent original sampler; atomic/features/audit exact')
