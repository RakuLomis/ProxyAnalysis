"""Train only the two HOA1 Z167 heads on the original PTV1 role risk."""
from pathlib import Path
import time

import torch

from eval.paired_conditional_spectral_transport_pcst1 import common as c
from eval.paired_conditional_spectral_transport_pcst1 import legacy_support, pilot, post_features as pf
from eval.paired_conditional_spectral_transport_pcst1 import risk_adapter, transport, upstream
from eval.pseudo_target_rotation_ptv1 import risk_math as ptv

from .pilot import fit_pair


REFERENCE_ARMS = ('S-167', 'K00-167', 'PCST-P-167')
NEW_ARMS = ('HOA1-P-167', 'HOA1-Perm-167')
ARMS = (*REFERENCE_ARMS, *NEW_ARMS)
SOLVER_ARMS = dict(zip(NEW_ARMS, ('P', 'Perm')))
SOURCE_ARMS = dict(zip(REFERENCE_ARMS, ('S', 'K00P', 'PCST-P-167')))


def _read(desc, purpose):
    return c.auth_json(c.ROOT / c.canonical(desc['path']), desc['sha256'], purpose)


def _member(receipt, desc):
    c.require(receipt['files'].get(c.canonical(desc['path'])) == desc['sha256'],
              'HOA1 training: exact sealed reference member')


def _qualified(audit, arm):
    c.require(audit['accepted'] is True and audit['dimensions'] == 167
              and audit['local_dimensions'] == 0 and audit['bias_regularized'] is False
              and audit['lambda_x'] == audit['lambda_local'] == .0025
              and audit['max_gradient'] <= 1e-5
              and audit['objective_replay_error'] < 1e-10
              and audit['gradient_replay_error'] < 1e-10
              and audit['row_count'] == (336 if arm == 'S-167' else 1488),
              'HOA1 training: unchanged numerical gate for ' + arm)


@torch.no_grad()
def make_augmented(role, base, source_pre, views, *, guard=None, synthetic=False):
    """Build one 1488-row risk, preserving parent/view order and original mass arithmetic."""
    guard = guard or c.guard
    native = ptv.native_from_views(role, base, source_pre, views, guard=guard, synthetic=synthetic)
    strong = base['canonical_S']
    pre_mass, pre_labels = ptv.weights(native['pre'], base['cp'], role['missing'], device=strong['x'].device)
    native_mass = (ptv.SMALL * pre_mass[:144] / ptv.M).repeat_interleave(ptv.M)
    c.require(torch.equal(native['y'], pre_labels[:144].repeat_interleave(ptv.M))
              and abs(float(native_mass.sum()) - 1 / 30) < 1e-12,
              'HOA1 training: same ordered source-pre labels and 1/30 generated mass')
    members = [*strong['members'][:288], *native['members'], *strong['members'][288:]]
    data = dict(
        x=torch.cat((strong['x'][:288], native['x'], strong['x'][288:])),
        y=torch.cat((strong['y'][:288], native['y'], strong['y'][288:])),
        mass=torch.cat((strong['mass'][:144], .9 * strong['mass'][144:288],
                        native_mass, strong['mass'][288:])),
        members=[dict(row, row_index=i) for i, row in enumerate(members)],
    )
    c.require(len(data['x']) == 1488 and torch.equal(data['x'][:288], strong['x'][:288])
              and torch.equal(data['x'][1440:], strong['x'][288:]),
              'HOA1 training: exact original source-post, CORAL and target-C slots')
    ptv._certify(data, base['mu'], base['scale'], synthetic=synthetic)
    return dict(data, features=data['x'].new_empty((len(data['x']), 0)))


@torch.no_grad()
def _views(atoms, source_atoms, math):
    values = upstream._access(atoms, source_atoms, math)
    c.require(values.shape == (144, 8, 167) and torch.isfinite(values).all()
              and len(source_atoms.keys) == 144,
              'HOA1 training: complete finite hard Z167 M8 without spectral readout')
    return {key: values[i] for i, key in enumerate(source_atoms.keys)}


def _reference_descriptors(role, entries):
    c.require(set(entries) == set(REFERENCE_ARMS), 'HOA1 training: exact three reference endpoints')
    role_desc = entries['S-167']['role_complete']
    role_seal = _read(role_desc, 'HOA1 certified PCST1 training role receipt')
    old_path = (c.ROOT / c.canonical(role_desc['path'])).with_name('summary.json')
    old = c.bound(role_seal, old_path, 'HOA1 certified PCST1 risk and reference lineage')
    c.require(role_seal['passed'] and old['passed'] and role_seal['role_id'] == old['role_id'] == role['id']
              and old['K00_original_risk_exact'] is True,
              'HOA1 training: same role, original K00 risk and PCST1 lineage')
    references = {}
    for arm in REFERENCE_ARMS:
        entry = entries[arm]
        c.require(entry['role_id'] == role['id'] and entry['arm'] == arm
                  and entry['role_complete'] == role_desc, 'HOA1 training: exact reference role and arm')
        accepted = old['endpoints'][arm]
        source = accepted['source'] if arm != 'PCST-P-167' else accepted
        c.require(source['model'] == entry['model'] and source['complete'] == entry['complete'],
                  'HOA1 training: reference summary agrees with frozen model registry')
        seal = _read(entry['complete'], 'HOA1 original endpoint receipt')
        c.require(seal['passed'] and seal['role_id'] == role['id'] and seal['arm'] == SOURCE_ARMS[arm],
                  'HOA1 training: same original reference producer')
        _member(seal, entry['model'])
        if arm == 'PCST-P-167':
            _member(role_seal, entry['complete'])
            meta_path = (c.ROOT / c.canonical(entry['model']['path'])).with_suffix('.json')
            meta = c.bound(seal, meta_path, 'HOA1 original PCST-P risk fingerprint')
            c.require(meta['audit'] == accepted['audit'], 'HOA1 training: PCST1 audit exact readback')
        else:
            _member(seal, source['metadata'])
            meta = _read(source['metadata'], 'HOA1 original PTV1 or historical reference metadata')
            c.require(source['risk_fingerprint'] == meta['risk_fingerprint'],
                      'HOA1 training: original legacy risk fingerprint exact readback')
        _qualified(accepted['audit'], arm)
        references[arm] = dict(entry, reused=True, old_role_complete=role_desc,
                               audit=accepted['audit'], risk_fingerprint=meta['risk_fingerprint'])
    return references, old


def _replay_references(role, references, risks, base, head, guard):
    """Check model coordinates for all roles and replay designated risks without refitting."""
    result = {}
    for arm, item in references.items():
        guard()
        desc = item['model']
        path = c.checked(c.ROOT / c.canonical(desc['path']), desc['sha256'],
                         'HOA1 original 167-only model bytes and coordinate replay')
        state = torch.load(path, map_location='cuda:0', weights_only=True)
        c.require(torch.equal(state['mu'], base['mu']) and torch.equal(state['scale'], base['scale']),
                  'HOA1 training: all five arms use exact same original training scaler')
        risk = risks.get(arm)
        numerical = None
        if risk is not None:
            c.require(risk['risk_fingerprint'] == item['risk_fingerprint'],
                      'HOA1 training: exact original ordered numerical risk for ' + arm)
            numerical = head.audit(state, risk['x'], risk['y'], risk['mass'], risk['features'], .0025)
            _qualified(numerical, arm)
            c.require(abs(numerical['objective'] - item['audit']['objective']) < 1e-10,
                      'HOA1 training: old objective replay for ' + arm)
        c.event(operation='HOA1_reference_167_model_readback', role_id=role['id'], arm=arm,
                path=desc['path'], scaler_exact=True, risk_exact=numerical is not None)
        result[arm] = dict(item, scaler_exact=True, risk_replayed=numerical is not None,
                           audit_replay=numerical)
    return result


def train_role(role, inventory, reader, math, cache, home, reference_role, *,
               replay_controls=False, pool=None, guard=None):
    """Seal one five-arm role. Only two heads and unseen C12 pair states are fitted."""
    guard = guard or c.guard
    guard()
    start = time.perf_counter()
    home = Path(home)
    c.require(home.is_relative_to(c.OUT) and home.parent.name == 'roles'
              and not c.fs(home / 'complete.json').exists(), 'HOA1 training: new role output namespace')
    c.ensure_directory(home)
    reference, old = _reference_descriptors(role, reference_role)
    phases = {'reference_metadata': time.perf_counter() - start}
    tick = time.perf_counter()
    atomic = reader.source_atomic(role)
    source_pre = reader.package(role, 'source-pre')
    source_post = reader.package(role, 'source-post')
    C_post = reader.package(role, 'C-post')
    ca, cb = reader.target_atomic(role)
    codec = math.modules['codec']
    source_atoms = pf.grouped(atomic, codec)
    pre, post_encoded = pf.paired(ca, cb, codec)
    post = pf.grouped(cb, codec)
    c.require(len(source_atoms.keys) == 144 and len(pre.keys) == 48
              and set(source_atoms.keys) == set(source_pre.visit_token.astype(str))
              and pre.keys == post.keys and torch.equal(pre.parent, post.parent)
              and torch.equal(pre.parent_content, post.parent_content)
              and torch.equal(post_encoded, post.encoded),
              'HOA1 training: identical lawful source parent and target C12 pair identities')
    if role['is_historical_direction']:
        frozen = legacy_support.old_baseline(inventory, role, math)
        base, _ = risk_adapter._historical(role, source_post, C_post, source_pre, frozen, False)
    else:
        frozen = None
        base = ptv.baseline(role, source_post, C_post, source_pre=source_pre, device='cuda',
                            canonical_order=True, guard=guard)
    strong = base['canonical_S']
    risk_refs = {'S-167': dict(strong, features=strong['x'].new_empty((336, 0)))}
    phases['training_reads_and_baseline'] = time.perf_counter() - tick
    tick = time.perf_counter()
    scope = dict(target=role['target'], contents=sorted(role['C_contents']), phase='full-C')
    key = c.digest([scope, pre.keys, pilot._tensor_hash(pre.encoded, post.encoded, pre.parent,
                                                     pre.context, pre.parent_content)])
    c.require(len(scope['contents']) == 12 and old['generator']['cache_key'] == key,
              'HOA1 training: exact prior C12 input and distinct generator scope')
    fit_records = []
    if key not in cache:
        models, fit_records, pair = fit_pair(home.parent.parent / 'generators' / key, key, scope, pre, post, codec)
        cache[key] = (models, pair)
    models, pair = cache[key]
    phases['C12_fits_and_archive'] = time.perf_counter() - tick

    tick = time.perf_counter()
    if replay_controls:
        original = legacy_support.original_pool(inventory, role, math, ca, cb)
        atoms, _ = legacy_support.original_M8(role, math, original, ca, atomic)
        risks = _views(atoms, source_atoms, math)
        risk_refs['K00-167'] = make_augmented(role, base, source_pre, risks, guard=guard)
        if frozen is not None:
            c.require(torch.equal(risk_refs['K00-167']['x'][288:1440], frozen[1]['x'])
                      and torch.equal(risk_refs['K00-167']['y'][288:1440], frozen[1]['y']),
                      'HOA1 training: original historical K00 raw M8 order and risk')
        del atoms, risks, original
        prior_desc = reference_role['PCST-P-167']['generator']
        prior_path = c.checked(c.ROOT / c.canonical(prior_desc['path']), prior_desc['sha256'],
                               'HOA1 frozen PCST-P C12 generator for fixed engineering role')
        prior = transport.restore(torch.load(prior_path, map_location='cuda:0', weights_only=True))
        c.require(torch.equal(prior.coordinates.mean, models['P'].coordinates.mean)
                  and torch.equal(prior.coordinates.scale, models['P'].coordinates.scale),
                  'HOA1 training: original PCST and both new materials share generator coordinates')
        atoms, _ = pf.generate(prior, source_atoms, codec, 8, role['id'], 'classification-train')
        risk_refs['PCST-P-167'] = make_augmented(role, base, source_pre,
                                                _views(atoms, source_atoms, math), guard=guard)
    endpoints = _replay_references(role, reference, risk_refs, base, math.head, guard)
    phases['reference_risk_and_coordinate_replay'] = time.perf_counter() - tick

    tick = time.perf_counter()
    risks, generation = {}, {}
    for arm, short in SOLVER_ARMS.items():
        guard()
        atoms, audit = pf.generate(models[short], source_atoms, codec, 8, role['id'], 'classification-train')
        risks[arm] = make_augmented(role, base, source_pre, _views(atoms, source_atoms, math), guard=guard)
        generation[arm] = audit
    p, perm = (risks[arm] for arm in NEW_ARMS)
    c.require(torch.equal(p['y'], perm['y']) and torch.equal(p['mass'], perm['mass'])
              and p['identity_fingerprint'] == perm['identity_fingerprint'],
              'HOA1 training: generated material is the only P/Perm risk difference')
    phases['M8_and_risk'] = time.perf_counter() - tick
    tick = time.perf_counter()

    def fit_head(arm):
        data = risks[arm]
        endpoint = pilot._fit_endpoint(role, arm, data, math.head, home / 'models')
        _qualified(endpoint['audit'], arm)
        return dict(endpoint, role_id=role['id'], risk_fingerprint=data['risk_fingerprint'],
                    training_fingerprint=data['training_fingerprint'],
                    identity_fingerprint=data['identity_fingerprint'])

    fitted = list(map(fit_head, NEW_ARMS)) if pool is None else list(pool.map(fit_head, NEW_ARMS))
    endpoints.update({item['arm']: item for item in fitted})
    torch.cuda.synchronize()
    phases['new_LR_wall'] = time.perf_counter() - tick
    c.require(set(endpoints) == set(ARMS), 'HOA1 training: complete five-arm role')
    payload, complete = home / 'record.json', home / 'complete.json'
    record = dict(passed=True, role_id=role['id'], fit_count=2, new_heads=2,
                  historical=role['is_historical_direction'], reference_count=3,
                  generator=dict(cache_key=key, pair=pair, fits=len(fit_records), records=fit_records,
                                 scope=scope, post_scale_scope='canonical C12 target post before assignment',
                                 training_contents=12, training_visits=48),
                  generation=generation, phase_seconds=phases, seconds=time.perf_counter()-start,
                  endpoints=endpoints, replay_controls=replay_controls, query_reads=0,
                  risk=dict(total_mass=float(p['mass'].sum()), generated_mass=float(p['mass'][288:1440].sum()),
                            row_count=len(p['x']), dimensions=167, t=4., lambda_x=.0025, bias_regularized=False))
    c.immutable(payload, record)
    c.seal(complete, [payload, c.ROOT / pair['path'], *(c.ROOT / item['complete']['path'] for item in endpoints.values())],
           role_id=role['id'], new_heads=2, reference_count=3, z167_only=True, query_reads=0)
    c.verify_receipt(complete)
    reader.clear_cache()
    return dict(record, complete=c.descriptor(complete))
