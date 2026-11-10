"""Read-only binding to sealed PTV1 endpoints and CC1 numerical primitives."""
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
import inspect

from . import common as c


FULL_SHA = 'c3539dc472002219c4d0f8fde7eb02893df2a3775efd07b4a49edfc90be1eaf1'
SUPPORT = ('legacy_math.py', 'conditional_kernel.py', 'convex_head.py',
           'bounded_hessian.py', 'resource_runtime.py')
_UNTOUCHED_HEAD_FUNCTIONS = ('fit', '_analytic', 'audit_details', '_state', '_newton', 'predict')


def certify(inventory):
    parent = c.PTV / 'full/f1-01'
    complete = c.auth_json(parent / 'complete.json', FULL_SHA, 'PTV1 model lineage only')
    c.require(complete['completed'] and complete['roles'] == 360, 'completed PTV1 model ledger')
    models = c.bound(complete, parent / 'models-complete.json', 'PTV1 model-only producer seal')
    registry = c.bound(models, parent / 'model-registry.json', 'PTV1 model-only endpoint registry')
    index = {(row['scope_id'], row['arm']): row for row in registry['records']
             if row['arm'] in ('S', 'K00P')}
    role_ids = {role['id'] for role in inventory['roles']}
    c.require(set(index) == {(key, arm) for key in role_ids for arm in ('S', 'K00P')},
              'complete reference endpoint coverage for registered 360 roles')
    origin = inventory['origin']['complete']
    nls_complete = c.auth_json(c.ROOT / c.canonical(origin['path']), origin['sha256'],
                               'NLS support-source ancestry')
    execution = c.ROOT / Path(origin['path']).parent / 'execution.json'
    provenance = c.bound(nls_complete, execution, 'certified support-source manifest')
    c.require(provenance['passed'] and provenance['actual_H_allowed'] is False,
              'authenticated source-only numerical support')
    directory = c.ROOT / c.canonical(provenance['snapshot']) / 'kta1_support'
    support = {name: dict(path=c.rel(directory / name), sha256=provenance['support_files'][name])
               for name in SUPPORT}
    for desc in support.values():
        c.checked(c.ROOT / desc['path'], desc['sha256'], 'frozen support code only')
    return index, dict(passed=True, support=support, parent_model_seal=c.descriptor(parent / 'models-complete.json'),
                       registry=c.descriptor(parent / 'model-registry.json'), available_refs=len(index),
                       origin_complete=origin, no_model_or_kernel_tensor_reads=True)


def _extend_head(head):
    """Expand only the archived input validator's auxiliary column ceiling."""
    functions = {k: getattr(head, k) for k in _UNTOUCHED_HEAD_FUNCTIONS}
    original = inspect.getsource(head._inputs)
    old = '0 <= features.shape[1] <= 36'
    c.require(original.count(old) == 1, 'unique legacy auxiliary-width check')
    updated = original.replace(old, '0 <= features.shape[1] <= 48').replace('at most36', 'at most48')
    namespace = {}
    exec(compile(updated, '<PCST1 48-column input contract>', 'exec'), vars(head), namespace)
    head._inputs = namespace['_inputs']
    c.require(all(getattr(head, name) is fun for name, fun in functions.items()),
              'solver, CE/L2 and independent audits remain original')
    return dict(original_limit=36, extension_limit=48, changed_function='_inputs',
                policy=head.POLICY, objective_changed=False, gradient_changed=False,
                updated_validator_sha256=c.digest(updated))


@dataclass(frozen=True)
class Math:
    legacy: object
    modules: dict
    kernel: object
    head: object
    scheduler: object
    certificate: dict


def load(inventory, provenance):
    c.science_authorized()
    support = provenance['support']

    def module(name):
        desc = support[name]
        with c.private_common():
            return c.load_module('_pcst1_' + name.removesuffix('.py'),
                                 c.ROOT / desc['path'], desc['sha256'])

    legacy = module('legacy_math.py')
    legacy.configure(dict(legacy_code=inventory['inherited_metadata']['cfg']['legacy_code'],
                          actual_H_allowed=False))
    modules = legacy.modules()
    kernel = module('conditional_kernel.py')
    head = module('convex_head.py')
    head.configure(support['convex_head.py']['sha256'])
    hessian = module('bounded_hessian.py').install(head, guard=c.guard)
    certificate = dict(input_contract=_extend_head(head), bounded_hessian=hessian,
                       **provenance)
    return Math(legacy, modules, kernel, head, module('resource_runtime.py'), certificate)


def _training_role(role):
    c.require(role['id'] in c.science_authorized()['role_ids'] and role['kind'] == role['level'] == 'source',
              'only registered pilot role numerical capability')


def reference_endpoint(index, role, old_arm, data, head):
    """Verify one directly sealed previous classifier and replay original risk."""
    import torch

    _training_role(role)
    entry = index[(role['id'], old_arm)]
    c.require(entry['risk_fingerprint'] == data['risk_fingerprint'],
              'same parent order, values, labels and mass for reference ' + old_arm)
    seal_desc, md_desc, model_desc = (entry[k] for k in ('complete', 'metadata', 'model'))
    receipt = c.auth_json(c.ROOT / seal_desc['path'], seal_desc['sha256'], 'old exact endpoint producer')
    c.require(receipt['passed'] and receipt['arm'] == old_arm and receipt['role_id'] == role['id']
              and all(receipt['files'].get(d['path']) == d['sha256'] for d in (md_desc, model_desc)),
              'direct model and metadata binding')
    md = c.auth_json(c.ROOT / md_desc['path'], md_desc['sha256'], 'old accepted model metadata')
    c.require(md['risk_fingerprint'] == entry['risk_fingerprint'] and md['sha256'] == model_desc['sha256'],
              'archived model identity and original risk')
    path = c.checked(c.ROOT / model_desc['path'], model_desc['sha256'], 'same-role accepted reference parameters')
    state = torch.load(path, map_location='cuda:0', weights_only=True)
    c.event(operation='legacy_training_model_decode', role_id=role['id'], arm=old_arm,
            path=model_desc['path'], purpose='reference numerical replay')
    c.require(torch.equal(data['mu'], state['mu']) and torch.equal(data['scale'], state['scale']),
              'original reference model input coordinates')
    audit = head.audit(state, data['x'], data['y'], data['mass'], data['features'], .0025)
    c.require(abs(audit['objective'] - md['risk_audit']['objective']) < 1e-10,
              'original reference objective independently replayed')
    return dict(reused=True, source=entry, audit=audit)


def old_baseline(inventory, role, math):
    """Read only the exact historical S and K00 M8 lineage, with PCST1 logging."""
    import torch

    _training_role(role)
    c.require(role['is_historical_direction'], 'legacy baseline only for historical direction')
    cfg = inventory['inherited_metadata']['cfg']
    original = cfg['scope_registry'][role['id']]
    c.require(all(role.get(k) == v for k, v in original.items()), 'same historical scope')
    pure = math.legacy.source_assets(cfg)

    class Reader(pure.TrainingReader):
        def __init__(self):
            self._root, self._guard, self._log = c.ROOT, c.guard, c.event
            self._cache, self._hashes = OrderedDict(), {}

        def _check(self, key, digest):
            c.require(cfg['fixed'].get(c.canonical(key)) == digest, 'fixed historical training-only capability')
            self._path(key)
            return c.checked(c.ROOT / key, digest, 'historical ordered training baseline')

    loader = Reader()
    entry = cfg['entries'][role['id']]
    core = loader._tensor(entry['core'], original)
    mu, scale = core['mu'], core['scale']
    pre, post, target = [loader._frame(entry[key], original, True)
                         for key in ('source_pre_identity', 'source_post_identity', 'C_identity')]
    members = []
    for frame, slot in ((post, 'source-post'), (post, 'plain-CORAL'), (target, 'target-C')):
        for row in frame.to_dict('records'):
            members.append(pure._member(row, len(members), slot))
    strong = pure._with_members(core['datasets']['S'], members)
    pure._quality(strong, 336)
    c.require(len(pre) == len(post) == 144 and len(target) == 48
              and torch.equal(strong['y'], torch.as_tensor([m['class_id'] for m in members],
                                                           device=mu.device, dtype=torch.long)),
              'historical baseline ordered identity coverage')
    native = loader._native(original, entry['P_N'], pre, mu, scale)
    return strong, native, mu, scale


def original_pool(inventory, role, math, pre, post):
    import torch

    _training_role(role)
    item = inventory['kernel_candidates'][role['id']]
    desc = item['descriptor']
    c.require(item['target'] == role['target'] and sorted(item['train_contents']) == sorted(role['C_contents']),
              'same role target C-only pool')
    marker = c.auth_json(c.ROOT / desc['complete_path'], desc['complete_sha256'], 'old C12 kernel seal')
    expected = math.modules['residual_pool'].fingerprint(pre, post, 'P')
    c.require(marker['passed'] and marker['kind'] == 'P'
              and marker['input_sha256'] == desc['input_sha256'] == expected
              and marker['files'].get(desc['path']) == desc['sha256'], 'original C12 input and exact pool member')
    path = c.checked(c.ROOT / desc['path'], desc['sha256'], 'old C-only P pool numerical payload')
    pool = torch.load(path, map_location='cuda:0', weights_only=True)
    c.event(operation='legacy_C12_pool_decode', role_id=role['id'], path=desc['path'], kind='P')
    c.require(pool['input_sha256'] == expected and pool['kind'] == 'P', 'original C12 pool payload identity')
    math.legacy.audit_pool_scope(pool, desc['train_tokens'])
    return pool


def original_M8(role, math, pool, target_pre, source_pre):
    _training_role(role)
    if role['is_historical_direction']:
        return math.modules['sampler'].generate(pool, source_pre, 'CC-P-V', 8,
                                                  'classification-train', role['id'])
    prepared = math.kernel.prepare(pool, target_pre, math.modules, guard=c.guard)
    return math.kernel.generate(prepared, source_pre, 'K00P', 8, 'classification-train',
                                role['id'], guard=c.guard)
