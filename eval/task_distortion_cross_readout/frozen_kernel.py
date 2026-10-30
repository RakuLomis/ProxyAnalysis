"""TD1 read-only CC1 sampler adapter and new B training-view materialization.

Only explicitly named pure function definitions are extracted from the sealed
CC1 sources.  The adapter never imports an old common module, changes an old
OUT, installs modules in sys.modules, or invokes fit/prepare/cache builders.
"""
from common import *
import ast
import hashlib
import json
import types
import numpy as np
import pandas as pd
import torch


ATOMIC = [f'{f}_{d}' for f in ['W', 'P', 'U', 'E', 'R_unique', 'R_packet']
          for d in ['up', 'down']]
FEATURES = ['W_up', 'W_down', 'U_up', 'U_down', 'P_up', 'P_down',
            'E_up', 'E_down', 'FR_packet_runs', 'R_unique_zero_runs']
POS_COLUMNS = ['Z167-POS_x' + str(j).zfill(3) for j in range(167)]
FROZEN_SEED, M_TRAIN = 20261019, 8
_ADAPTER = None


def _rel(path):
    return Path(path).resolve().relative_to(ROOT).as_posix()


def _hash_token(prefix, value):
    return hashlib.sha256((prefix+str(value)).encode()).hexdigest()


def _definitions(filename, names, namespace, constants=()):
    """Extract a hash-verified allowlist, never execute module imports/body."""
    path = ROOT/'eval/context_conditional_channel'/filename
    parent = old_read(OLD/'manifests/contract.json', 'frozen-kernel-code')
    expected = parent['source_sha256'][_rel(path)]
    checked(path, expected, 'TD1-frozen-pure-code')
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    body, found = [], set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            body.append(node)
            found.add(node.name)
        elif isinstance(node, ast.Assign):
            targets = [x.id for x in node.targets if isinstance(x, ast.Name)]
            if targets and set(targets) <= set(constants):
                body.append(node)
                found.update(targets)
    require(found == set(names) | set(constants),
            'Frozen pure-function allowlist changed: ' + filename)
    module = ast.Module(body=body, type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(path), 'exec'), namespace)
    return expected


def frozen_adapter():
    global _ADAPTER
    if _ADAPTER is not None:
        # Check the file fingerprint again through checked(); unchanged files
        # use the runtime's cached SHA rather than rehashing per parent visit.
        for name, expected in _ADAPTER.code_sha256.items():
            checked(ROOT/name, expected, 'TD1-frozen-pure-code-cache')
        return _ADAPTER
    base = dict(np=np, pd=pd, torch=torch, json=json, hashlib=hashlib,
                require=require, tensor=tensor, device=device, guard=guard,
                ATOMIC=ATOMIC, FEATURES=FEATURES)
    code = {}
    codec = dict(base)
    code['eval/context_conditional_channel/feasible_connection.py'] = _definitions(
        'feasible_connection.py', {'parts', 'validate', 'minimum', 'encode', 'decode'},
        codec, {'LIMIT'})
    ctx = dict(base)
    code['eval/context_conditional_channel/context.py'] = _definitions(
        'context.py', {'validate_frame', 'visit_context', 'rows', 'local_pool'}, ctx,
        {'CONTEXT_VERSION', 'CONTEXT_NAMES', 'K_CONTENTS'})
    context_module = types.SimpleNamespace(**{k: v for k, v in ctx.items()
                                             if k not in base})
    center = dict(base, visit_conditions=context_module, encode=codec['encode'])
    code['eval/context_conditional_channel/center.py'] = _definitions(
        'center.py', {'from_atomic', 'inputs', 'predict_latent'}, center)
    sampler = dict(base, visit_conditions=context_module,
                   predict_latent=center['predict_latent'], decode=codec['decode'])
    code['eval/context_conditional_channel/sampler.py'] = _definitions(
        'sampler.py', {'_seed', '_generator', '_method', 'local_parameters',
                       '_draw', 'shuffle_views', 'generate'}, sampler, {'SEED'})
    # LEVELS is an exact frozen constant, read via the same allowlisted AST.
    rep = dict(base)
    code['eval/context_conditional_channel/representation.py'] = _definitions(
        'representation.py', set(), rep, {'LEVELS'})
    aggregation = dict(base, validate=codec['validate'], LEVELS=rep['LEVELS'])
    code['eval/context_conditional_channel/gpu_representation.py'] = _definitions(
        'gpu_representation.py', {'summarize_views'}, aggregation)
    require(sampler['SEED'] == FROZEN_SEED and ctx['K_CONTENTS'] == 8,
            'Frozen CC1 seed or donor policy changed')
    _ADAPTER = types.SimpleNamespace(generate=sampler['generate'],
        summarize_views=aggregation['summarize_views'], validate=codec['validate'],
        code_sha256=code, context=context_module, codec=codec)
    return _ADAPTER


def _source_training_frame(r):
    require(r['kind'] == 'source', 'B views require an original CC1 source task')
    q = package(r, 'source-pre-flow', 'B-train')
    require({'visit_token', 'protocol', 'content_id', 'label_id', *ATOMIC} <= set(q),
            'Source pre-flow schema changed')
    require(q.visit_token.nunique() == 144 and
            set(q.protocol) == set(r['sources']) and
            set(q.content_id) == set(r['train_contents']),
            'B source-pre resource scope changed')
    require(not q.content_id.isin(r['validation_contents']).any() and
            not q.protocol.isin([r['target'], r['excluded_deployment']]).any(),
            'Query/calibration/actual target entered B source-pre material')
    require(q.groupby('visit_token').content_id.nunique().eq(1).all() and
            q.groupby('visit_token').label_id.nunique().eq(1).all(),
            'Source pre parent has conflicting identity')
    q = q.copy()
    q['local_visit'] = q.visit_token
    q['content_token'] = q.content_id.map(lambda x: _hash_token('pq-content:', x))
    return q


def _verified_pool(r, kind):
    require(kind in {'P', 'G'}, 'Unknown frozen relation pool')
    path = OLD/'kernels'/r['id']/kind/'pool.pt'
    info = _pool_metadata(r, kind)
    pool = old_artifact(path, 'B-generate-' + kind)
    require(info['kind'] == pool['kind'] == kind and
            info['input_sha256'] == pool['input_sha256'], 'Frozen pool identity changed')
    expected = sorted(_hash_token('pq-content:', x) for x in r['C_contents'])
    require(pool['contents'] == expected and pool['scope']['contents'] == expected and
            pool['full_model']['train_contents'] == expected,
            'B must use its source task C kernel, not a parent outer kernel')
    require(len(expected) == 12 and pool['scope']['donor_loco_fits'] == 12 and
            pool['scope']['forbidden_query_reads'] == 0,
            'Frozen source task donor scope changed')
    for audit in pool['audits']:
        held = audit['held']
        allowed = expected if held is None else [c for c in expected if c != held]
        require(audit['train_contents'] == allowed,
                'Frozen donor center contains a held-out content')
    return pool, info, path


def _pool_metadata(r, kind):
    directory = OLD/'kernels'/r['id']/kind
    accepted = old_read(directory/'complete.json', 'B-frozen-pool-metadata')
    path = directory/'pool.pt'
    require(accepted.get('passed') is True and accepted['task_id'] == r['id']
            and accepted['kind'] == kind and _rel(path) in accepted['files'],
            'Frozen source pool completion identity changed')
    return dict(kind=kind, input_sha256=accepted['input_sha256'],
                sha256=accepted['files'][_rel(path)])


def ensure_b_views(r):
    """Return new P/G training views; never refit or open source query caches."""
    require(r['kind'] == 'source', 'B source task required')
    q = _source_training_frame(r)
    source_path = OLD/'packages'/r['id']/'source-pre-flow.parquet'
    source_info = old_read(source_path.with_suffix('.package.json'), 'B-source-pre-metadata')
    adapter = frozen_adapter()
    frames = {}
    for kind in ['P', 'G']:
        guard()
        method = 'CC-' + kind + '-V'
        path = OUT/'B/training-views'/r['id']/(method+'.parquet')
        sidecar = path.with_suffix('.json')
        pool_path = OLD/'kernels'/r['id']/kind/'pool.pt'
        pool_info = _pool_metadata(r, kind)
        expected = dict(task_id=r['id'], method=method, M=M_TRAIN,
            seed=FROZEN_SEED, purpose='classification-train', key=r['id'],
            source_sha256=source_info['sha256'], pool_sha256=pool_info['sha256'],
            frozen_code_sha256=adapter.code_sha256, feature_dimensions=167,
            source_only=True, new_generator_fits=0, query_reads=0)
        if path.exists():
            require(sidecar.exists(), 'Existing B view lacks immutable sidecar')
            info = read(sidecar)
            require(info.get('passed') is True, 'Existing B view not accepted')
            for k, value in expected.items():
                require(info.get(k) == value, 'B view provenance mismatch: ' + k)
            checked(path, info['sha256'], 'accepted-B-training-view')
            frame = pd.read_parquet(path)
        else:
            require(not sidecar.exists(), 'B view metadata exists without payload')
            pool, _, _ = _verified_pool(r, kind)
            rows, audits = [], []
            # Preserve opaque visit IDs, visit iteration and input row order.
            # The frozen sampler performs its own numeric canonical ordering.
            for visit, g in q.groupby('local_visit', sort=True):
                guard()
                g = g.reset_index(drop=True)
                atom, audit = adapter.generate(pool, g, method, M_TRAIN,
                                               'classification-train', r['id'])
                features, _ = adapter.summarize_views(atom)
                d = pd.DataFrame(features.detach().cpu().numpy(), columns=POS_COLUMNS)
                d['visit_token'], d['view'] = g.visit_token.iloc[0], np.arange(M_TRAIN)
                for key in ['protocol', 'content_id', 'label_id']:
                    d[key] = g[key].iloc[0]
                rows.append(d)
                audits.append(audit)
            frame = pd.concat(rows, ignore_index=True)
            ap = path.with_name(method+'-audit.json')
            save(frame, path)
            write(ap, dict(task_id=r['id'], method=method, visits=audits,
                           fitted_generators=0, frozen_seed=FROZEN_SEED))
            info = dict(passed=True, sha256=sha(path), rows=len(frame),
                        audit_sha256=sha(ap), **expected)
            write(sidecar, info)
        require(len(frame) == 1152 and frame.visit_token.nunique() == 144 and
                not frame.duplicated(['visit_token', 'view']).any() and
                frame.groupby('visit_token').size().eq(M_TRAIN).all() and
                np.array_equal(np.sort(frame.view.unique()), np.arange(M_TRAIN)),
                'B view parent/draw coverage changed')
        require(set(frame.visit_token) == set(q.visit_token) and
                np.isfinite(frame[POS_COLUMNS].to_numpy(float)).all(),
                'B view input identity or finite values changed')
        frames[kind] = frame
    return frames
