"""Certified original mathematical components, not historical controllers.

Code authentication is metadata-only. Loading a pool or constructing real CUDA
mathematics additionally requires the bounded PTV1 numerical-pilot authority.
"""
from __future__ import annotations
from pathlib import Path
import sys

try:
    from . import common as c
except ImportError:
    import common as c

NAMES=('legacy_math.py','conditional_kernel.py','convex_head.py',
       'bounded_hessian.py','resource_runtime.py')
_CODE=None
_MATH=None


def authenticate_code(inventory):
    """Follow NLS's existing complete -> execution -> support-snapshot chain."""
    global _CODE
    origin=inventory['origin'];parent=c.ROOT/Path(origin['complete']['path']).parent
    complete=c.auth_json(c.ROOT/origin['complete']['path'],origin['complete']['sha256'],
        'PTV1 certified NLS complete for numerical source ancestry')
    execution_path=parent/'execution.json';name=c.rel(execution_path)
    c.require(name in complete['files'],'old execution directly sealed, no new historical whitelist')
    execution=c.auth_json(execution_path,complete['files'][name],'old frozen support-source manifest')
    c.require(execution['passed'] and execution['actual_H_allowed'] is False,'source-only frozen support code')
    support=execution['support_files'];directory=c.ROOT/c.canonical(execution['snapshot'])/'kta1_support'
    descriptors={}
    for name in NAMES:
        c.require(name in support,'required original mathematical support source '+name)
        path=directory/name
        c.checked(path,support[name],'original pure numerical support snapshot '+name)
        descriptors[name]=dict(path=c.rel(path),sha256=support[name])
    value=dict(passed=True,files=descriptors,parent_execution=dict(path=c.rel(execution_path),
        sha256=complete['files'][c.rel(execution_path)]),
        historical_controller_imported=False,old_common_imported=False,
        metadata_only=True,numerical_payload_decodes=0,
        algorithm='unchanged-original-CC1-and-KTA1',
        policy=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,
            newton_max_updates=32,original_gradient_max=1e-5,
            objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10))
    if _CODE is not None:c.require(_CODE==value,'same certified source ancestry')
    _CODE=value
    return value


def load(inventory):
    global _MATH
    c.science_authorized();c.guard()
    if _MATH is not None:return _MATH
    authority=authenticate_code(inventory)
    # These pure modules' fallback import must resolve to the new closed common,
    # never an old experiment's controller/capabilities.
    c.require(sys.modules.get('common') is c,'explicit new common binding for private support mathematics')
    def module(name):
        d=authority['files'][name]
        return c.load_module('_ptv1_support_'+name.removesuffix('.py'),c.ROOT/d['path'],d['sha256'])
    legacy=module('legacy_math.py')
    cfg=inventory['inherited_metadata']['cfg']
    legacy.configure(dict(legacy_code=cfg['legacy_code'],actual_H_allowed=False))
    modules=legacy.modules()
    conditional=module('conditional_kernel.py')
    head=module('convex_head.py')
    head.configure(authority['files']['convex_head.py']['sha256'])
    hessian=module('bounded_hessian.py');hessian.install(head,guard=c.guard)
    runtime=module('resource_runtime.py')
    _MATH=dict(legacy=legacy,modules=modules,conditional=conditional,head=head,
        bounded_hessian=hessian,resource_runtime=runtime,authority=authority)
    return _MATH


def prepared_pool(inventory,role,reader,math=None):
    """Same-target C-only numerical fingerprint check; no fitting/rebuilding."""
    c.science_authorized();c.guard()
    c.require(role['id'] in {r['id'] for r in inventory['pilot_roles']},'only fixed36 before full authority')
    math=load(inventory) if math is None else math
    candidate=inventory['kernel_candidates'][role['id']];d=candidate['descriptor']
    c.require(candidate['target']==role['target'] and sorted(candidate['train_contents'])==sorted(role['C_contents']),
        'same numerical C12 component capability')
    seal=c.auth_json(c.ROOT/d['complete_path'],d['complete_sha256'],'original C12 P pool producer seal')
    c.require(seal['passed'] and seal['kind']=='P' and seal['input_sha256']==d['input_sha256']
        and seal['files'].get(d['path'])==d['sha256'],'old direct pool producer')
    a,b=reader.target_atomic(role,kind='P',contents=role['C_contents'])
    expected=math['modules']['residual_pool'].fingerprint(a,b,'P')
    c.require(expected==d['input_sha256'],'exact original target C12 input fingerprint before pool decode')
    import torch
    pool=torch.load(c.checked(c.ROOT/d['path'],d['sha256'],'C-only authenticated pool numerical read'),
        map_location='cuda:0',weights_only=True)
    c.require(pool['input_sha256']==expected and pool['kind']=='P','pool numerical identity and relation')
    audit=math['legacy'].audit_pool_scope(pool,d['train_tokens'])
    prepared=math['conditional'].prepare(pool,a,math['modules'],guard=c.guard)
    receipt=dict(passed=True,consumer_role_id=role['id'],producer_role_id=candidate['producer_role_id'],
        pool_descriptor=d,input_sha256=expected,numeric_C_input_fingerprint_verified=True,
        full_and_LOCO_centers_reused=True,new_center_fits=0,audit=audit,
        conditional_preparation=prepared['audit'],new_M8_still_required=True,
        source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0)
    c.event(operation='PTV1_C_only_pool_reuse',consumer_role_id=role['id'],
        producer_role_id=candidate['producer_role_id'],input_sha256=expected,new_center_fits=0)
    return prepared,receipt
