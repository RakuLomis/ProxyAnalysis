"""OSC1 source-C-only projection and strict content-OOF frozen CC1 M8.

The historical source C atom packages have no inherited enclosing digest.
They are never silently registered here.  A trusted projection instead reads
only the registered pseudo-target C from the certified native paired table.
Only this producer sees paired C atoms; G receives independent side identities.
No historical controller is imported and no work happens at import time.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import types

VERSION = 'OSC1-source-C11-LOCO-v1'
M = 8
_API = None
_MATH = None


def configure(api):
    """Bind the owning runtime after Arrow-before-Torch initialization."""
    global _API, _MATH
    _API, _MATH = api, None


def _a():
    if _API is None:
        raise RuntimeError('OSC1 c_loco.configure(api) must precede use')
    return _API


def _req(ok, message):
    _a().require(ok, 'OSC1 C-LOCO: ' + message)


def _checked(path, expected, purpose):
    a = _a()
    if hasattr(a, 'checked'):
        return a.checked(path, expected, purpose)
    _req(a.sha(path) == expected, 'hash mismatch ' + purpose)
    return Path(path)


def _log(operation, **fields):
    a = _a()
    if hasattr(a, 'audit_read'):
        a.audit_read(operation=operation, **fields)
    elif hasattr(a, 'ACCESS'):
        a.ACCESS(dict(operation=operation, **fields))
    elif hasattr(a, 'access'):
        a.access(dict(operation=operation, **fields))
    else:
        raise RuntimeError('OSC1 C-LOCO requires the runtime access-log hook')


def _hash_text(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _token(prefix, value):
    return _hash_text(prefix + str(value))


def _relative(path):
    return _a().rel(path)


def _tasks(cfg):
    values = cfg.get('source_tasks', cfg.get('tasks'))
    _req(isinstance(values, list) and len(values) == 120,
         'exact original 120 source-task registry required')
    return values


def register_sources(cfg, root):
    """Metadata-only authority registration; never decode a numerical package.

    ``cfg.fixed`` must already certify the completed STV1 contract.  STV1 in
    turn certifies PSD1's full contract and the old CC1 rules/native SHA.  The
    function mutates cfg with explicit C projection, summary and source entries.
    """
    a = _a(); root = Path(root); fixed = cfg.setdefault('fixed', {})
    stvp = root / 'outputs/spectral-transfer-validation-stv1/run-01/full/contract.json'
    sk = _relative(stvp)
    _req(sk in fixed, 'STV1 contract must have a previously certified digest')
    _checked(stvp, fixed[sk], 'STV1 completed contract authority')
    stv = a.read(stvp)
    psdp = root / 'outputs/position-shape-discriminative-readout-20261027/run-01/manifests/full-recovery-contract.json'
    ccp = root / 'outputs/context-conditional-channel-20261019/run-01/manifests/contract.json'
    for path in (psdp, ccp):
        key = _relative(path)
        _req(key in stv['fixed'], 'parent contract absent from STV1 authority')
        _checked(path, stv['fixed'][key], 'STV1 inherited source contract')
        fixed[key] = stv['fixed'][key]
    psd, cc = a.read(psdp), a.read(ccp)
    native = 'outputs/protocol-probability-drift-20261004/run-01/features/paired-flow-features.parquet'
    _req(native in cc['fixed'], 'old certified native paired-table digest missing')
    # Do not decode or hash the native numerical payload in metadata-only P0.
    fixed[native] = cc['fixed'][native]
    authority = dict(path=native, sha256=cc['fixed'][native],
        originating_contract=_relative(ccp), originating_contract_sha256=stv['fixed'][_relative(ccp)],
        capability='new-C-only-Arrow-filter-and-column-projection',
        historical_atomic_packages_recertified=False)
    numerical = cfg.setdefault('numerical_allowlist', {})
    _req(isinstance(numerical, dict), 'numerical_allowlist must map paths to expected digests')
    numerical[native] = authority['sha256']
    entries = {}; atom = cfg.get('atomic_columns', [f'{f}_{d}' for f in
        ['W', 'P', 'U', 'E', 'R_unique', 'R_packet'] for d in ['up', 'down']])
    for task in _tasks(cfg):
        tid = task['id']; expected = next(t for t in stv['source_tasks'] if t['id'] == tid)
        _req(task == expected, 'source-task registry differs from frozen STV1')
        _req(task['kind'] == 'source' and len(task['C_contents']) == 12 and
             set(task['C_contents']).isdisjoint(task['U_contents']) and
             set(task['C_contents']).isdisjoint(task['validation_contents']) and
             task['target'] == task['query_deployment'] and
             task['excluded_deployment'] not in [task['target'], *task['sources']],
             'source C scope or deployment isolation failed')
        ent = dict(psd['packages'][tid]['C-post'])
        for path_key, sha_key in [('path', 'sha256'), ('metadata_path', 'metadata_sha256')]:
            _req(ent[path_key] in psd['fixed'] and psd['fixed'][ent[path_key]] == ent[sha_key],
                 'C-post summary expected digest has no inherited authority')
            fixed[ent[path_key]] = ent[sha_key]
        side = a.read(_checked(root / ent['metadata_path'], ent['metadata_sha256'],
                               'PSD1 certified source C-post summary sidecar'))
        _req(side['role_id'] == tid and side['kind'] == 'C-post' and
             side['sha256'] == ent['sha256'] and int(side['rows']) == 48,
             'real C-post marginal summary scope/size changed')
        numerical[ent['path']] = ent['sha256']
        entries[tid] = dict(real_post=ent, native=dict(authority),
            filter=dict(protocol=task['query_deployment'], content_id=sorted(task['C_contents'])),
            columns=['session_id', 'protocol', 'content_id', 'label_id', 'pair_id',
                     *['pre_' + c for c in atom], *['post_' + c for c in atom]],
            native_rows_filtered_before_numeric=True,
            parent_authority=_relative(psdp), parent_authority_sha256=stv['fixed'][_relative(psdp)])
    source = {}
    for name in ['context.py', 'feasible_connection.py', 'center.py', 'residual_pool.py',
                 'sampler.py', 'representation.py', 'gpu_representation.py']:
        key = 'eval/context_conditional_channel/' + name
        _req(key in cc['source_sha256'], 'old CC1 source digest missing: ' + name)
        _checked(root / key, cc['source_sha256'][key], 'CC1 pure mathematical source')
        source[name] = dict(path=key, sha256=cc['source_sha256'][key])
        fixed[key] = cc['source_sha256'][key]
    cfg['c_loco_native_authority'] = authority
    cfg['c_loco_entries'] = entries
    cfg['c_loco_sources'] = source
    cfg.setdefault('atomic_columns', atom)
    return dict(passed=True, source_tasks=120, real_C_summary_visits_per_task=48,
                atom_authority='new registered native-C projection, not historical atomic sidecar',
                numerical_payload_decodes=0, source_paired_capability_added=False,
                native_authority=authority)


def _own(path):
    a = _a(); path = Path(path)
    _req(a.fs(path).resolve().is_relative_to(a.fs(a.OUT).resolve()),
         'mathematical cache escaped the new OSC1 namespace')
    return path


def _load_tensor(path, purpose):
    a = _a(); meta = a.read(Path(path).with_suffix('.json'))
    return a.load_tensor(path, meta['sha256'], purpose)


def _extract(entry, names, env, constants=()):
    a = _a(); p = a.ROOT / entry['path']
    _checked(p, entry['sha256'], 'frozen pure CC1 definitions')
    tree = ast.parse(a.fs(p).read_text(encoding='utf-8-sig'), filename=str(p))
    nodes, found = [], set()
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            nodes.append(node); found.add(node.name)
        elif isinstance(node, ast.Assign):
            labels = {v.id for v in node.targets if isinstance(v, ast.Name)}
            if labels and labels <= set(constants):
                nodes.append(node); found.update(labels)
    _req(found == set(names) | set(constants), 'pure function inventory mismatch')
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), str(p), 'exec'), env)
    return types.SimpleNamespace(**{k: env[k] for k in found})


def mathematics():
    """Extract unchanged CMB/CC1 algorithms under the owning budget/I/O hooks."""
    global _MATH
    if _MATH is not None:
        return _MATH
    a = _a(); cfg = a.contract(); src = cfg['c_loco_sources']
    import numpy as np
    import pandas as pd
    import torch
    atom = cfg['atomic_columns']
    feat = ['W_up', 'W_down', 'U_up', 'U_down', 'P_up', 'P_down',
            'E_up', 'E_down', 'FR_packet_runs', 'R_unique_zero_runs']
    base = dict(np=np, pd=pd, torch=torch, json=json, hashlib=hashlib, Path=Path,
        require=a.require, tensor=a.tensor, device=a.device, guard=a.guard,
        ATOMIC=atom, FEATURES=feat,
        read=lambda p: a.read(_own(p)),
        put=lambda p, v, **kw: a.put(_own(p), v, **kw),
        artifact=lambda p: _load_tensor(_own(p), 'OSC1 own C11 kernel numerical cache'))
    codec = _extract(src['feasible_connection.py'], {'parts', 'validate', 'minimum', 'encode', 'decode'},
                     dict(base), {'LIMIT'})
    context = _extract(src['context.py'], {'validate_frame', 'visit_context', 'rows', 'fit_scope', 'local_pool'},
        dict(base), {'CONTEXT_VERSION', 'CONTEXT_NAMES', 'K_CONTENTS'})
    cn = {'from_atomic', 'masses', 'target', 'inputs', 'fit', 'predict_latent', 'predict', 'fit_loco_batch'}
    center = _extract(src['center.py'], cn,
        dict(base, visit_conditions=context, encode=codec.encode, decode=codec.decode))
    residual = _extract(src['residual_pool.py'], {'fingerprint', '_canonical_positions', '_ordered_visits',
        '_fit_cached', '_padded', 'build_kernel'}, dict(base, visit_conditions=context, encode=codec.encode,
        fit=center.fit, target=center.target, predict_latent=center.predict_latent,
        fit_loco_batch=center.fit_loco_batch), {'POOL_VERSION'})
    sampler = _extract(src['sampler.py'], {'_seed', '_generator', '_method', 'local_parameters', '_draw',
        'shuffle_views', 'generate'}, dict(base, visit_conditions=context,
        predict_latent=center.predict_latent, decode=codec.decode), {'SEED'})
    levels = _extract(src['representation.py'], set(), dict(base), {'LEVELS'})
    agg = _extract(src['gpu_representation.py'], {'summarize_views'},
        dict(base, validate=codec.validate, LEVELS=levels.LEVELS))
    _req(sampler.SEED == 20261019 and context.K_CONTENTS == 8,
         'original seed/local-pool policy changed')
    _MATH = types.SimpleNamespace(codec=codec, context=context, center=center,
        residual=residual, sampler=sampler, aggregate=agg,
        representation_levels=levels.LEVELS, source_sha256=src)
    return _MATH


def _task(task):
    cfg = _a().contract(); matches = [v for v in _tasks(cfg) if v['id'] == task['id']]
    _req(len(matches) == 1 and task == matches[0], 'caller modified the registered task')
    return cfg['c_loco_entries'][task['id']]


def _project(task):
    """Trusted native producer, fixed Arrow filtering before numeric decoding."""
    a = _a(); a.guard(); ent = _task(task); authority = ent['native']
    import pyarrow.dataset as ds
    import pandas as pd
    path = a.ROOT / authority['path']
    _checked(path, authority['sha256'], 'old certified native paired table')
    filt = ((ds.field('protocol') == task['query_deployment']) &
            ds.field('content_id').isin(sorted(task['C_contents'])))
    raw = ds.dataset(str(a.fs(path))).to_table(columns=ent['columns'], filter=filt).to_pandas()
    _req(len(raw) > 0 and raw.pair_id.is_unique and raw.session_id.nunique() == 48,
         'native C projection duplicate/empty parent membership')
    parents = raw[['session_id', 'protocol', 'content_id', 'label_id']].drop_duplicates()
    _req(parents.session_id.is_unique and set(parents.protocol) == {task['query_deployment']} and
         set(parents.content_id) == set(task['C_contents']) and
         parents.groupby('content_id').size().eq(4).all(), 'native projection C12/four-repeat scope')
    _req(set(parents.content_id).isdisjoint(task['U_contents']) and
         set(parents.content_id).isdisjoint(task['validation_contents']), 'forbidden U/query in C projection')
    _log('new_C_native_filtered_projection', path=authority['path'], sha256=authority['sha256'],
         task_id=task['id'], protocol=task['query_deployment'], contents=sorted(task['C_contents']),
         columns=ent['columns'], rows=len(raw), parents=48, filtered_before_numeric=True,
         actual_H_reads=0, source_query_pre_reads=0, target_U_training_numeric_reads=0)
    atom = a.contract()['atomic_columns']; frames = {}
    # The paired ID is exposed only to the P producer; no source identity is read.
    local = raw.session_id.map(lambda v: _token('pq-pair-visit:', _token('pq1-pre:', v)))
    for side in ('pre', 'post'):
        part = pd.DataFrame(dict(content_token=raw.content_id.map(lambda c: _token('pq-content:', c)),
                                 local_visit=local))
        part[atom] = raw[[side+'_'+f for f in atom]].to_numpy()
        frames[side] = part
    group = {}
    for side, salt, seed in [('pre', 'pq1-pre:', 19103), ('post', 'pq1-post:', 19209)]:
        part = frames[side].copy()
        part['local_visit'] = raw.session_id.map(lambda v:
            _token('cc1-group-'+side+':'+task['id']+':', _token(salt, v)))
        group[side] = part.sample(frac=1, random_state=seed).reset_index(drop=True)
    directory = a.OUT / 'c-loco' / _hash_text(task['id'])[:20] / 'projection'
    files=[]
    marker=directory / 'complete.json'
    prior=None
    if a.fs(marker).exists():
        prior=a.sealed(marker)
        _req(prior['task_id']==task['id'] and prior['native_sha256']==authority['sha256'] and
             prior['contents']==sorted(task['C_contents']), 'new C projection receipt source changed')
    for kind,parts in [('P',frames),('G',group)]:
        for side,frame in parts.items():
            path=directory / (kind+'-'+side+'.parquet')
            if a.fs(path).exists():
                if prior is not None:
                    _req(_relative(path) in prior['files'],'projection receipt omitted existing atom package')
                    _checked(path,prior['files'][_relative(path)],'own sealed C projection atom package')
                else:
                    # An unsealed previous producer must not certify its own
                    # numerical output by merely hashing it at recovery time.
                    # Recomputed current native frame is the independent truth.
                    _log('unsealed_C_projection_reconstruction_comparison',path=_relative(path),
                         task_id=task['id'],new_native_projection_used=True)
                old=pd.read_parquet(a.fs(path))
                pd.testing.assert_frame_equal(frame,old,check_exact=True)
            else:
                a.save_frame(frame,path)
            files.append(path)
    if prior is None:
        a.seal(marker,files,passed=True,task_id=task['id'],native_path=authority['path'],
            native_sha256=authority['sha256'],contents=sorted(task['C_contents']),
            protocol=task['query_deployment'],columns=ent['columns'],rows=len(raw),parents=48,
            filtered_before_numeric=True,side_local_group_identities=True,
            original_C_atom_sidecars_not_used_as_authority=True,
            actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
    return dict(P=frames, G=group, parents=parents.to_dict('records'),
                input_rows=len(raw), native_sha256=authority['sha256'], marker=marker)


def _pool_audit(pool, expected, held):
    expected = sorted(expected)
    _req(len(expected) == 11 and held not in expected and pool['kind'] in {'P', 'G'}, 'C11 pool membership')
    _req(pool['pool_version'] == 'cc1-raw-encoded-loco-product-v1' and
         pool['contents'] == pool['scope']['contents'] == pool['context']['contents'] ==
         pool['full_model']['train_contents'] == expected, 'C11 full kernel/context/residual scope')
    holds = []
    for record in pool['audits']:
        h = record['held']; train = expected if h is None else [c for c in expected if c != h]
        _req(record['train_contents'] == train and held not in train and len(train) in {10, 11},
             'outer-held content entered inner donor-LOCO')
        holds.append(h)
    _req(len(holds) == 12 and len(set(holds)) == 12 and set(holds) == {None, *expected},
         'missing full or donor-LOCO fit')
    return dict(passed=True, train_tokens=expected, held_token=held,
                full_center_contents=11, minimum_donor_center_contents=10, logical_ridge_fits=12)


def _real(task, barrier):
    """Read certified real C marginal; never use CMB's mean-repeated postG."""
    a = _a(); a.guard(); a.sealed(barrier); ent = _task(task)['real_post']
    import pyarrow.dataset as ds
    import torch
    path = a.ROOT / ent['path']
    _checked(path, ent['sha256'], 'real C-post marginal summary payload')
    cols = ['visit_token', 'protocol', 'content_id', 'label_id'] + ['Z167-POS_x'+str(i).zfill(3) for i in range(167)]
    real = ds.dataset(str(a.fs(path))).to_table(columns=cols).to_pandas()
    _req(len(real) == 48 and real.visit_token.is_unique and
         set(real.protocol) == {task['query_deployment']} and
         set(real.content_id) == set(task['C_contents']) and
         real.groupby('content_id').size().eq(4).all(), 'real C marginal scope changed')
    labels = a.contract().get('labels', getattr(a, 'LABELS', None))
    _req(isinstance(labels, (tuple, list)) and len(labels) == 6, 'six fixed business names missing')
    ys = real.label_id.map(dict(zip(labels, range(6))))
    _req(ys.notna().all() and set(ys.astype(int)).isdisjoint(task['missing']), 'real C labels include U/unknown')
    _log('new_C_real_marginal_after_OOF_seal', path=ent['path'], sha256=ent['sha256'], task_id=task['id'],
         rows=48, barrier=_relative(barrier), uses_postG_content_mean=False,
         columns=cols, actual_H_reads=0, source_query_pre_reads=0, target_U_training_numeric_reads=0)
    return dict(raw=a.tensor(real[cols[4:]].to_numpy()), labels=a.tensor(ys.to_numpy(), torch.long),
                metadata=real[cols[:4]].to_dict('records'), authority=ent)


def build(task, prepared):
    """Return C generated[M8] and common real marginal in task coordinates.

    Returned P/G entries each have generated[48,8,167], labels[48], metadata;
    real[48,167]/real_labels[48] are a shared unpaired marginal.  The root
    material builder must consume only moments, not join their parent keys.
    """
    a = _a(); a.guard(); _task(task)
    import numpy as np
    import torch
    directory = a.OUT / 'c-loco' / _hash_text(task['id'])[:20]
    marker = directory / 'complete.json'
    signature = _hash_text(json.dumps(dict(version=VERSION, task=task,
        entries=_task(task), sources=a.contract()['c_loco_sources'], M=M,
        coordinate_mu=prepared['mu'].detach().cpu().tolist(),
        coordinate_scale=prepared['scale'].detach().cpu().tolist()), sort_keys=True, separators=(',', ':')))
    if a.fs(marker).exists():
        done = a.sealed(marker)
        _req(done['input_signature'] == signature and done['task_id'] == task['id'], 'OOF cache signature changed')
        value = _load_tensor(directory / 'bundle.pt', 'OSC1 own complete C-LOCO calibrated tensors')
        _req(torch.equal(value['mu'], prepared['mu']) and torch.equal(value['scale'], prepared['scale']),
             'OOF cache target coordinate changed')
        return value
    maths = mathematics(); projection = _project(task)
    labels = a.contract().get('labels', getattr(a, 'LABELS', None))
    labelmap = {p['content_id']: labels.index(p['label_id']) for p in projection['parents']}
    packs = {}; generation_files = []; kernel_counts = dict(P=0, G=0)
    all_tokens = sorted(_token('pq-content:', c) for c in task['C_contents'])
    token_content = {_token('pq-content:', c): c for c in task['C_contents']}
    for kind in ('P', 'G'):
        pre, post = projection[kind]['pre'], projection[kind]['post']; values=[]; ys=[]; metadata=[]; audits=[]
        for held in all_tokens:
            a.guard(); train = [c for c in all_tokens if c != held]
            pa = pre[pre.content_token.ne(held)].reset_index(drop=True)
            pb = post[post.content_token.ne(held)].reset_index(drop=True)
            kernel_dir = directory / 'kernels' / kind / held[:16]
            was_ready=a.fs(kernel_dir / 'pool.pt').exists()
            pool = maths.residual.build_kernel(pa, pb, kind, a.fs(kernel_dir))
            poolaudit = _pool_audit(pool, train, held)
            kernel_counts[kind] += 0 if was_ready else sum(not bool(r.get('reused', False)) for r in pool['audits'])
            query = pre[pre.content_token.eq(held)].reset_index(drop=True)
            held_raw=[]; held_meta=[]
            purpose = 'OSC1-C-LOCO-calibration'
            key = 'OSC1-oof-v1|' + task['id'] + '|held=' + held
            for visit, frame in query.groupby('local_visit', sort=True):
                a.guard(); frame=frame.reset_index(drop=True)
                atomic, audit = maths.sampler.generate(pool, frame, 'CC-'+kind+'-V', M, purpose, key)
                raw, aggregate = maths.aggregate.summarize_views(atomic)
                _req(tuple(raw.shape) == (8, 167) and bool(torch.isfinite(raw).all()), 'C M8 raw representation')
                held_raw.append(raw); content=token_content[held]
                held_meta.append(dict(local_visit=str(visit), content_id=content,
                    content_token=held, label_id=labelmap[content], kind=kind))
                audits.append(dict(kind=kind, held_content=content, local_visit=str(visit),
                    train_contents=[token_content[c] for c in train], kernel=poolaudit,
                    sampler=audit, aggregation=aggregate, key=key, purpose=purpose))
            _req(len(held_raw) == 4, 'held content must have exactly four generated parents')
            values.extend(held_raw); metadata.extend(held_meta); ys.extend([labelmap[token_content[held]]]*4)
            gp=directory / 'generated' / kind / (held[:16]+'.pt')
            if not a.fs(gp).exists():
                a.put(gp, dict(raw=torch.stack(held_raw), metadata=held_meta), task_id=task['id'],
                      kind=kind, held_token=held, input_signature=signature, no_held_real_post_used=True)
            else:
                side=a.read(gp.with_suffix('.json'))
                _req(side['task_id']==task['id'] and side['kind']==kind and side['held_token']==held and
                     side['input_signature']==signature,'partial OOF generation cache identity changed')
                old=_load_tensor(gp,'OSC1 own partial OOF generation independent replay')
                _req(torch.equal(old['raw'],torch.stack(held_raw)) and old['metadata']==held_meta,
                     'partial OOF generation no longer reproduces frozen sampler')
            generation_files.extend([gp, gp.with_suffix('.json')])
            del pool
        raw=torch.stack(values)
        _req(tuple(raw.shape)==(48,8,167), 'complete C12 generated M8 coverage')
        packs[kind]=dict(generated=(raw-prepared['mu'])/prepared['scale'], raw=raw,
            labels=a.tensor(ys,torch.long), metadata=metadata, generation_audits=audits)
    barrier=directory / 'OOF-predictions-complete.json'
    if not a.fs(barrier).exists():
        a.seal(barrier,generation_files,passed=True,task_id=task['id'],input_signature=signature,
               P_G_generated=True,C_real_marginal_consumed_by_this_estimator=False,
               source_paired_capability_added=False,real_C_already_allowed_for_frozen_task_scale=True)
    real=_real(task,barrier)
    # Compare new native-C production with the independently certified old
    # marginal summary only after the OOF prediction barrier.  G receives the
    # resulting marginal matrix, never a same-parent cross-side target map.
    native_rows={}
    native_post=projection['P']['post']
    for record in projection['parents']:
        sid=record['session_id']
        local=_token('pq-pair-visit:',_token('pq1-pre:',sid))
        selected=native_post[native_post.local_visit.eq(local)]
        recovered,_=maths.aggregate.summarize_views(a.tensor(selected[a.contract()['atomic_columns']].to_numpy())[None])
        native_rows[_token('pq1-post:',sid)]=recovered[0]
    reference=torch.stack([native_rows[r['visit_token']] for r in real['metadata']])
    marginal_error=float((reference-real['raw']).abs().max()/real['raw'].abs().max().clamp_min(1.))
    _req(marginal_error<=1e-10,'native C-post projection disagrees with certified real marginal')
    value=dict(version=VERSION, task_id=task['id'],input_signature=signature,
        P=packs['P'],G=packs['G'],real=(real['raw']-prepared['mu'])/prepared['scale'],
        real_raw=real['raw'],real_labels=real['labels'],real_metadata=real['metadata'],
        mu=prepared['mu'],scale=prepared['scale'],audit=dict(passed=True,
            parents_per_kind=48,views_per_parent=8,C11_scopes=24,minimum_donor_center_contents=10,
            new_Ridge_center_fits=kernel_counts,source_paired_capability_added=False,
            actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0,
            shared_real_marginal=True,postG_content_mean_used=False,
            C_moment_estimator_post_read_barrier=_relative(barrier),
            native_C_vs_certified_real_marginal_error=marginal_error,
            new_projection_receipt=_relative(projection['marker'])))
    payload=directory / 'bundle.pt'
    a.put(payload,value,task_id=task['id'],input_signature=signature,version=VERSION)
    a.seal(marker,[payload,payload.with_suffix('.json'),barrier,projection['marker']],passed=True,
           task_id=task['id'],input_signature=signature,version=VERSION,
           actual_H_reads=0,source_query_pre_reads=0,target_U_training_numeric_reads=0)
    return value


def synthetic():
    """Controller-owned CUDA synthetic P/G C11 kernels and M8 acceptance.

    Only source-code definitions and hand-built atoms are read.  All files are
    clearly separated under own synthetic/.  This function does not call the
    native producer, read a real training package, or consume any query value.
    Synthetic 24 Ridge subproblems are explicitly counted, never presented as
    new scientific classifier endpoints.
    """
    a=_a();a.guard();maths=mathematics()
    import numpy as np
    import pandas as pd
    import torch
    atom=a.contract()['atomic_columns']
    def row(c,j,post=False):
        r=np.array([1+j%2,1+j%2],dtype=np.int64)+(1 if post else 0)
        e=r+np.array([1+j%3,2+c%3])
        u=e+np.array([200+20*c+3*j,180+13*c+5*j])+(70 if post else 0)
        rp=r+1;p=np.maximum(e,rp)+np.array([1,2]);w=np.maximum(u,p)+np.array([10+c,12+j])
        return np.concatenate([w,p,u,e,r,rp])
    records=[];postrecords=[]
    for c in range(11):
        content=_token('osc1-synthetic-content:',c)
        for j in range(4):
            ident=dict(content_token=content,local_visit=_token('osc1-synthetic-pre:',str(c)+'|'+str(j)))
            records.append(dict(ident,**dict(zip(atom,row(c,j).tolist()))))
            postrecords.append(dict(ident,**dict(zip(atom,row(c,j,True).tolist()))))
    pre=pd.DataFrame(records);post=pd.DataFrame(postrecords)
    tokens=sorted(pre.content_token.unique());held=_token('osc1-synthetic-held:','unseen')
    query=pd.DataFrame([dict(content_token=held,local_visit='osc1-synthetic-query',
                             **dict(zip(atom,row(20,j).tolist()))) for j in range(2)])
    logs=[];max_replay=0.;logical=0
    for kind in ['P','G']:
        a.guard();right=post.copy()
        if kind=='G':
            right['local_visit']=right.local_visit.map(lambda v:_token('osc1-synthetic-G-post:',v))
            right=right.sample(frac=1,random_state=19109).reset_index(drop=True)
        directory=a.OUT/'synthetic/c-loco'/kind
        was_ready=a.fs(directory/'pool.pt').exists()
        pool=maths.residual.build_kernel(pre,right,kind,a.fs(directory))
        scope=_pool_audit(pool,tokens,held)
        count=0 if was_ready else sum(not bool(v.get('reused',False)) for v in pool['audits'])
        logical+=count
        generated,sampler=maths.sampler.generate(pool,query,'CC-'+kind+'-V',M,
            'OSC1-synthetic-engineering','OSC1-fixed-synthetic-v1')
        raw,aggregation=maths.aggregate.summarize_views(generated)
        _req(tuple(raw.shape)==(8,167) and bool(torch.isfinite(raw).all()),'synthetic M8 POS167 invalid')
        # Independent NumPy empirical inverse-CDF and physical-bin replay.
        reference=[]
        for sample in generated.detach().cpu().numpy():
            v=np.concatenate([sample[:,[0,1,4,5,2,3,6,7]],sample[:,10:12].sum(1,keepdims=True),
                              sample[:,8:10].sum(1,keepdims=True)],axis=1)
            hh=[];qq=[]
            for j in range(10):
                edges=np.asarray([1,256,1024,4096,16384,65536,262144,1048576] if j<4 else
                                 [1,2,3,4,8,16,32,64,128])
                hh.extend((np.searchsorted(edges,v[:,j],side='right')[:,None]==np.arange(len(edges)+1)).mean(0))
                nz=np.sort(v[v[:,j]>0,j]);levels=np.asarray(maths.representation_levels)
                if len(nz):
                    cdf=np.arange(1,len(nz)+1)/len(nz)
                    ranks=(cdf[:,None]<levels[None,:]).sum(0).clip(max=len(nz)-1)
                    qq.extend(np.log1p(nz[ranks]))
                else:qq.extend(np.zeros(len(levels)))
            reference.append(np.r_[hh,np.log1p(v.sum(0)),np.log1p(len(v)),qq])
        error=float((raw-a.tensor(np.asarray(reference))).abs().max())
        _req(error<=1e-14,'synthetic independent CPU/GPU POS167 replay failed')
        max_replay=max(max_replay,error)
        logs.append(dict(kind=kind,pool_scope=scope,new_synthetic_Ridge_fits=count,
                         max_original_gradient=max(float(v['gradient_max']) for v in pool['audits']),
                         M8_views=8,connections_per_view=2,CPU_GPU_POS167_error=error))
    return dict(passed=True,synthetic_P_G_kernels=True,synthetic_M8=True,
        logical_synthetic_Ridge_fits=logical,real_numerical_package_reads=0,
        real_generations=0,new_scientific_classifier_fits=0,
        max_CPU_GPU_POS167_error=max_replay,records=logs)
