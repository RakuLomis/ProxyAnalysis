"""DI1 frozen CC1/CMA1 replay, with no fitting/runtime imports.

Only hash-verified function definitions and named constants are compiled. The
original make_visit/summarize bodies remain unchanged, including independent
zero-shift sampler replay. No center fitting, residual-pool building, optimizer,
workflow, old common module, or old output writer enters these namespaces.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import common as c

_ADAPTER = None
_CLOUD = None
_SOURCES = {}
_FUNCTIONS = {}


def _expected(path):
    name = c.rel(path)
    expected = getattr(c, '_ASSETS', {}).get(name)
    if expected is None:
        if path.parent.name == 'context_conditional_channel':
            expected = c.read_json(c.OLD/'manifests/contract.json')['source_sha256'].get(name)
        else:
            expected = c.read_json(c.LEGACY/'manifests/execution-code.json')['files'].get(name)
    c.require(isinstance(expected, str) and len(expected) == 64,
              'Frozen numerical source lacks a registered SHA: '+name)
    return expected


def _definitions(folder, filename, names, namespace, constants=()):
    """Install named AST bodies only; never execute imports/top-level runtime."""
    path = c.ROOT/'eval'/folder/filename
    expected = _expected(path)
    c.checked(path, expected, 'DI1-frozen-source')
    payload = path.read_bytes()
    c.require(hashlib.sha256(payload).hexdigest() == expected,
              'Frozen source changed between authorization and AST read: '+c.rel(path))
    tree = ast.parse(payload.decode('utf-8-sig'), filename=str(path))
    wanted, allowed_constants, found = set(names), set(constants), set()
    body = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in wanted:
            body.append(node)
            found.add(node.name)
        elif isinstance(node, ast.Assign):
            targets = [v.id for v in node.targets if isinstance(v, ast.Name)]
            if len(targets) == len(node.targets) and targets and set(targets) <= allowed_constants:
                body.append(node)
                found.update(targets)
    c.require(found == wanted | allowed_constants,
              'Frozen AST allowlist changed: '+c.rel(path))
    c.require(not any(name in wanted for name in (
        'fit', 'fit_scope', 'fit_loco_batch', 'build_kernel', '_fit_cached',
        'train_tasks', 'run_full', 'fit_linear')),
        'Training definitions may not be installed in DI1')
    selected = ast.Module(body=body, type_ignores=[])
    exec(compile(ast.fix_missing_locations(selected), str(path), 'exec'), namespace)
    name = c.rel(path)
    _SOURCES[name] = expected
    _FUNCTIONS[name] = dict(functions=sorted(wanted), constants=sorted(allowed_constants))


def _base():
    return dict(np=c.np, pd=c.pd, torch=c.torch, json=json, hashlib=hashlib,
        Path=Path, require=c.require, tensor=c.tensor, device=c.device,
        guard=c.guard, ATOMIC=c.ATOMIC, FEATURES=c.FEATURES, SEED=20261019)


def adapter():
    """Read-only codec/context/predictor/sampler/aggregation adapter."""
    global _ADAPTER
    if _ADAPTER is not None:
        for name, expected in _SOURCES.items():
            path = c.ROOT/name
            stat = path.stat()
            signature = (stat.st_size, stat.st_mtime_ns)
            if _ADAPTER.code_stat.get(name) != signature:
                c.checked(path, expected, 'DI1-frozen-source-revalidation')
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
        CONTEXT_VERSION=context['CONTEXT_VERSION'],CONTEXT_NAMES=context['CONTEXT_NAMES'],
        K_CONTENTS=context['K_CONTENTS'],fit_scope=c.deny_fit)
    center = dict(base,visit_conditions=context_module,encode=codec['encode'])
    _definitions('context_conditional_channel','center.py',
        {'from_atomic','inputs','predict_latent'},center)
    center_module = SimpleNamespace(from_atomic=center['from_atomic'],inputs=center['inputs'],
        predict_latent=center['predict_latent'],fit=c.deny_fit,fit_loco_batch=c.deny_fit)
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
              'Frozen sampler seed/nearest-content policy changed')
    _ADAPTER = SimpleNamespace(context=context_module,center=center_module,
        sampler=SimpleNamespace(**{k:sampler[k] for k in sampler_names}),
        generate=sampler['generate'],decode=codec['decode'],encode=codec['encode'],
        validate=codec['validate'],summarize_views=aggregation['summarize_views'],
        fit_kernel=c.deny_fit,build_kernel=c.deny_fit,code_sha256=_SOURCES,
        code_stat={name:((c.ROOT/name).stat().st_size,(c.ROOT/name).stat().st_mtime_ns)
                   for name in _SOURCES})
    return _ADAPTER


def _cloud_api():
    global _CLOUD
    if _CLOUD is None:
        adapter()
        namespace = dict(_base(),adapter=adapter)
        _definitions('c_mean_task_alignment','latent_cloud.py',
            {'make_visit','_delta','summarize_with_audit','summarize'},namespace,{'VERSION'})
        _CLOUD = namespace
    return _CLOUD


def make_visit(pool, g, M, purpose, key):
    """The unchanged original M64 source-query frozen-cloud computation."""
    c.guard()
    c.require(M == 64 and purpose == 'offline-score' and pool.get('kind') == 'P',
              'DI1 only replays the registered P M64 offline-query cloud')
    c.require(c._PHASE in {'P1','D1'},'Frozen query replay outside the registered phase')
    members = {r['id']:r for r in c.contract()['source_tasks']}
    c.require(key in members,'Frozen query replay requires an original source task key')
    role = members[key]
    expected = sorted(c.token('pq-content:',v) for v in role['C_contents'])
    c.require(pool['contents'] == expected and pool['full_model']['train_contents'] == expected,
              'Frozen replay pool is not this task full-C P kernel')
    allowed = {c.token('pq-content:',v) for v in role['validation_contents']}
    c.require(set(g.content_token.astype(str)) <= allowed,
              'Frozen replay input lies outside the original source query contents')
    return _cloud_api()['make_visit'](pool,g,M,purpose,key)


def summarize(cloud, delta):
    """The unchanged original offset/decode/aggregate calculation."""
    c.guard()
    c.require(cloud.get('views') == 64 and cloud.get('purpose') == 'offline-score',
              'DI1 summarize requires its accepted source-query M64 cloud')
    return _cloud_api()['summarize'](cloud,delta)


def summarize_with_audit(cloud, delta):
    c.guard()
    c.require(cloud.get('views') == 64 and cloud.get('purpose') == 'offline-score',
              'DI1 audited summary requires the registered M64 cloud')
    return _cloud_api()['summarize_with_audit'](cloud,delta)


def provenance():
    return dict(source_sha256=dict(_SOURCES),loaded_definitions=dict(_FUNCTIONS),
        original_function_bodies_unchanged=True,original_runtime_imported=False,
        fit_definitions_loaded=False,training_calls=0,parameter_updates=0,
        replay_only=True)
