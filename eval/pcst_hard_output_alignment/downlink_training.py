"""Train the two Z167 readouts on certified K00 and HOA1 hard-output replays."""

import time

from . import full_registry as reg, full_train_dispatch as dispatch, full_training as original
from .downlink_splice import splice_downlink


c = reg.c
NEW_ARMS = ('DL1-P-167', 'DL1-Perm-167')
REFERENCE_ARMS = ('S-167', 'K00-167')
ARMS = (*REFERENCE_ARMS, *NEW_ARMS)


def train_role(role, inventory, reader, math, home, references, producer, fits, pool=None):
    import torch

    from eval.paired_conditional_spectral_transport_pcst1 import legacy_support, pilot, post_features as pf
    from eval.paired_conditional_spectral_transport_pcst1 import risk_adapter
    from eval.pseudo_target_rotation_ptv1 import risk_math as ptv

    c.guard()
    begin = time.perf_counter()
    c.require(home.is_relative_to(c.OUT) and not c.fs(home).exists(), 'DL1 fresh role destination')
    c.ensure_directory(home)
    atomic = reader.source_atomic(role)
    source_pre = reader.package(role, 'source-pre')
    source_post = reader.package(role, 'source-post')
    C_post = reader.package(role, 'C-post')
    ca, cb = reader.target_atomic(role)
    codec = math.modules['codec']
    source = pf.grouped(atomic, codec)
    pre, post = pf.paired(ca, cb, codec)
    grouped_post = pf.grouped(cb, codec)
    c.require(len(source.keys) == 144 and set(source.keys) == set(source_pre.visit_token.astype(str))
              and len(pre.keys) == 48 and pre.keys == grouped_post.keys
              and torch.equal(pre.parent, grouped_post.parent)
              and torch.equal(pre.parent_content, grouped_post.parent_content)
              and torch.equal(post, grouped_post.encoded), 'DL1 exact source and C12 parent membership')
    scope = dispatch._scope(role)
    key = c.digest([scope, pre.keys, pilot._tensor_hash(pre.encoded, post, pre.parent,
                                                     pre.context, pre.parent_content)])
    pair = producer['generator']['pair']
    c.require(producer['generator']['cache_key'] == key and all(
        row['scope'] == scope and row['key'] == key for row in fits.values()), 'DL1 certified C12 numeric input')
    if role['is_historical_direction']:
        frozen = legacy_support.old_baseline(inventory, role, math)
        base, _ = risk_adapter._historical(role, source_post, C_post, source_pre, frozen, False)
    else:
        base = ptv.baseline(role, source_post, C_post, source_pre=source_pre, device='cuda',
                            canonical_order=True, guard=c.guard)
    data_start = time.perf_counter()

    def risk(atoms):
        views = original._views(atoms, source, math)
        return original.make_augmented(role, base, source_pre, views)

    models, _ = dispatch._restore(fits, pair)
    historical = legacy_support.original_pool(inventory, role, math, ca, cb)
    K00, _ = legacy_support.original_M8(role, math, historical, ca, atomic)
    K00_risk = risk(K00)
    ref = producer['endpoints']['K00-167']
    c.require(ref['risk_fingerprint'] == K00_risk['risk_fingerprint'], 'DL1 K00 exact risk replay')
    identity, _ = splice_downlink(K00, K00, codec)
    c.require(torch.equal(identity, K00), 'DL1 no-op hard replacement is exact')
    strong = base['canonical_S']
    strong_risk = dict(strong, features=strong['x'].new_empty((336, 0)))
    original._replay_references(role, {k: producer['endpoints'][k] for k in ('S-167', 'K00-167')},
                                {'S-167': strong_risk, 'K00-167': K00_risk}, base, math.head, c.guard)
    risks, effects = {}, {}
    for arm, donor in zip(NEW_ARMS, dispatch.SHORT_ARMS):
        c.guard()
        atoms, _ = pf.generate(models[donor], source, codec, 8, role['id'], 'classification-train')
        old_arm = f'HOA1-{donor}-167'
        donor_risk = risk(atoms)
        c.require(donor_risk['risk_fingerprint'] == producer['endpoints'][old_arm]['risk_fingerprint'],
                  'DL1 exact original donor risk replay')
        combined, audit = splice_downlink(K00, atoms, codec)
        data = risk(combined)
        c.require(data['identity_fingerprint'] == K00_risk['identity_fingerprint']
                  and all(torch.equal(data[field], K00_risk[field]) for field in ('y', 'mass', 'mu', 'scale'))
                  and torch.equal(data['x'][:288], K00_risk['x'][:288])
                  and torch.equal(data['x'][1440:], K00_risk['x'][1440:]),
                  'DL1 generated values are the only risk difference')
        effects[arm] = audit
        risks[arm] = data
    fit_start = time.perf_counter()

    def fit(arm):
        data = risks[arm]
        ep = pilot._fit_endpoint(role, arm, data, math.head, home/'models')
        original._qualified(ep['audit'], arm)
        return dict(ep, risk_fingerprint=data['risk_fingerprint'],
                    identity_fingerprint=data['identity_fingerprint'])

    endpoints = list(map(fit, NEW_ARMS)) if pool is None else list(pool.map(fit, NEW_ARMS))
    torch.cuda.synchronize()
    record = dict(passed=True, role_id=role['id'], pair=pair, upstream_role=producer['complete'],
                  references=references, endpoints={ep['arm']: ep for ep in endpoints}, effects=effects,
                  K00_risk=K00_risk['risk_fingerprint'], source_rows=len(source.keys),
                  source_query_reads=0, query_label_reads=0, new_generator_fits=0,
                  phase_seconds=dict(reads=data_start-begin, materials=fit_start-data_start,
                                     heads=time.perf_counter()-fit_start), seconds=time.perf_counter()-begin)
    c.immutable(home/'record.json', record)
    marker = home/'complete.json'
    c.seal(marker, [home/'record.json', reg.path(pair), reg.path(producer['complete']),
                    *(reg.path(ep['complete']) for ep in endpoints)],
           role_id=role['id'], new_heads=2, source_query_reads=0, query_label_reads=0)
    c.verify_receipt(marker)
    reader.clear_cache()
    return dict(record, complete=c.descriptor(marker))
