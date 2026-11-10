"""Reproduce PCST1's registered T forecasts before a fresh held-C post read."""
from collections import OrderedDict
from dataclasses import dataclass
import time

import torch

from eval.pseudo_target_rotation_ptv1.training_reader import token
from eval.paired_conditional_spectral_transport_pcst1 import common as c
from eval.paired_conditional_spectral_transport_pcst1 import pilot, post_features as pf, spectrum, transport, upstream


@dataclass(frozen=True)
class ReplayResult:
    pre: object
    truth: pf.Parents
    groups: pf.Parents
    train_pre: pf.Parents
    train_post: pf.Parents
    clouds: dict
    coords: spectrum.Coordinates
    raw_scale: torch.Tensor
    access_scale: torch.Tensor
    old_T: list
    content_names: dict
    proof: dict
    phase_seconds: dict
    barrier: dict

    @property
    def encoded_mean(self):
        return self.coords.mean

    @property
    def encoded_scale(self):
        return self.coords.scale


def _json(desc, purpose):
    return c.auth_json(c.ROOT / c.canonical(desc['path']), desc['sha256'], purpose)


def _same_member(receipt, desc):
    return receipt['files'].get(c.canonical(desc['path'])) == desc['sha256']


def _scope_inputs(scope):
    role, split = scope['role'], scope['split']
    c.require(split['scheme'] in ('LOBO', 'MIX') and type(split['slot']) is int
              and 0 <= split['slot'] < 4 and len(set(split['train'])) == 9
              and len(set(split['held'])) == 3 and not set(split['train']) & set(split['held'])
              and set(split['train']) | set(split['held']) == set(role['C_contents'])
              and not (set(split['train']) | set(split['held'])) & set(role['U_contents'])
              and not (set(split['train']) | set(split['held'])) & set(role['validation_contents']),
              'RCA1 frozen C9/C3 split')
    original_barrier = _json(scope['forecast_complete'], 'RCA1 original forecast receipt')
    c.require(original_barrier['passed'] and original_barrier['role_id'] == role['id']
              and original_barrier['split'] == split and original_barrier['draws'] == upstream.M
              and original_barrier['truth_decoded'] is False and _same_member(original_barrier, scope['forecast']),
              'RCA1 exact original T forecast barrier')
    committed = _json(scope['forecast'], 'RCA1 original committed forecast identity')
    c.require(committed['passed'] and committed['forecast_before_truth']
              and committed['role_id'] == role['id'] and committed['split'] == split
              and committed['draws'] == upstream.M
              and committed['scientific_identity'] == original_barrier['scientific_identity']
              and committed['forecast_payload_retained'] is False
              and committed['independent_evaluation_seed'] == spectrum.EVALUATION_SEED
              and committed['generator_cache_key'] == scope['generator_cache_key']
              and committed.get('purpose_policy') == 'PCST1-full-M64-{scheme}-{path}'
              and committed == scope.get('committed', committed),
              'RCA1 identical archived committed material')
    expected = committed['forecasts']['T']
    c.require(set(expected) == set(upstream.ARMS)
              and expected == scope.get('forecasts_T', expected), 'RCA1 exactly three frozen T forecast arms')
    original_score = _json(scope['complete'], 'RCA1 original split completion')
    c.require(original_score['passed'] and original_score['role_id'] == role['id']
              and original_score['split'] == split and original_score['scored_rows'] == 18
              and original_score['exact_forecast_identity_after_score']
              and _same_member(original_score, scope['forecast_complete'])
              and _same_member(original_score, scope['score']), 'RCA1 original scores bound to original forecast')
    score = _json(scope['score'], 'RCA1 original content-level scores')
    c.require(score['passed'] and score['role_id'] == role['id'] and score['split'] == split
              and score['forecast'] == scope['forecast_complete']
              and score['scientific_identity'] == committed['scientific_identity']
              and score['generator']['cache_key'] == committed['generator_cache_key'],
              'RCA1 archived score identity and same generator')
    rows = [row for row in score['rows'] if row['path'] == 'T']
    c.require(len(rows) == 9 and rows == scope.get('rows_T', rows) and rows == scope.get('old_T', rows)
              and {(row['arm'], row['content']) for row in rows}
              == {(arm, content) for arm in upstream.ARMS for content in split['held']},
              'RCA1 exact original nine T content scores')
    return role, split, committed, rows


def _training_key(scope, parents, encoded_post):
    return c.digest([scope, parents.keys, pilot._tensor_hash(
        parents.encoded, encoded_post, parents.parent, parents.context, parents.parent_content)])


def _forecast(role, split, prepared, models, frame, groups, math, expected_seed):
    seed = role['id'] + '|' + str(split['slot'])
    c.require(seed == expected_seed, 'RCA1 original per-role/per-slot seed')
    purpose = f"PCST1-full-M64-{split['scheme']}-T"
    raw, audit, details = math.kernel.generate(prepared, frame, 'K00P', upstream.M, purpose,
                                               seed, guard=c.guard, return_details=True)
    clouds = {'K00P': upstream.Cloud(details['latent'], raw, upstream._access(raw, groups, math), audit)}
    codec = math.modules['codec']
    for short in ('P', 'Perm'):
        c.guard()
        model = models[short]
        latent, states = transport.sample(model, groups.encoded, groups.context, groups.parent,
                                          upstream.M, pf._seed(seed, purpose))
        flat, hard_audit = codec.decode(latent.reshape(-1, len(pf.ATOMIC)))
        raw = flat.reshape(latent.shape)
        occupancy = torch.bincount(states.reshape(-1), minlength=3).to(torch.float64) / states.numel()
        near = ((latent - model.lower < 1e-6) | (model.upper - latent < 1e-6)).to(torch.float64).mean()
        clouds['PCST-' + short] = upstream.Cloud(
            latent, raw, upstream._access(raw, groups, math),
            dict(hard_audit, state_mass=occupancy.tolist(), near_support_bound=float(near)),
        )
    c.require(all(cloud.atoms.shape == cloud.latent.shape == (upstream.M, len(frame), 12)
                  and cloud.access.shape == (len(groups.keys), upstream.M, 167)
                  for cloud in clouds.values()), 'RCA1 exact T forecast shapes')
    return clouds


def _receipt_for_proof(barrier, proof):
    path = c.ROOT / c.canonical(barrier['path'])
    c.require(path.is_relative_to(c.OUT), 'RCA1 fresh forecast receipt in RCA output namespace')
    receipt = _json(barrier, 'RCA1 independent replay-before-truth receipt')
    c.require(receipt['passed'] is True and receipt.get('truth_decoded', False) is False,
              'RCA1 accepted pre-truth receipt')
    files = receipt['files']
    expected = c.digest(proof)
    candidates = [name for name, digest in files.items() if digest == expected and name.endswith('.json')]
    c.require(len(candidates) == 1, 'RCA1 new receipt directly commits the exact replay proof')
    member = c.ROOT / c.canonical(candidates[0])
    c.require(member.is_relative_to(c.OUT) and member.parent == path.parent,
              'RCA1 current per-scope replay proof, not an older producer')
    c.require(_json(dict(path=candidates[0], sha256=expected), 'RCA1 fresh exact replay proof') == proof,
              'RCA1 readback of complete T proof before truth')
    return receipt


def _held_post(reader, role, split, pre, committed, barrier, proof):
    import pyarrow.dataset as ds

    c.guard()
    _receipt_for_proof(barrier, proof)
    reader._scope(role)
    selected = reader._reader._contents(role, 'C-paired', split['held'])
    parts = reader._reader._parts(role, 'C-paired')
    c.require(len(parts) == 1 and set(selected) == set(split['held']), 'RCA1 closed C3 post scope')
    producer, item = reader._reader._part_policy(role, 'C-paired', parts[0])
    expected = committed['held_pre_source']
    c.require(item['path'] == expected['path'] and item['sha256'] == expected['sha256']
              and len(pre) == expected['rows'], 'RCA1 same certified paired target file and pre row count')
    md = c.auth_json(c.ROOT / c.canonical(item['metadata_path']), item['metadata_sha256'],
                     'RCA1 same held-C paired producer sidecar')
    cols = [*upstream.KEYS, *(f'post_{column}' for column in pf.ATOMIC)]
    c.require(md['role_id'] == producer['id'] and md['sha256'] == item['sha256']
              and set(cols) <= set(md['columns']), 'RCA1 post-only physical atoms and original pair keys')
    native = c.checked(c.ROOT / c.canonical(item['path']), item['sha256'], 'RCA1 held-C3 post only after replay')
    predicate = reader._reader._predicate('C-paired', None, selected)
    frame = ds.dataset(str(native), format='parquet').to_table(columns=cols, filter=predicate).to_pandas()
    c.guard()
    c.require(frame[upstream.KEYS].equals(pre[upstream.KEYS]) and not frame.isna().any().any()
              and len(frame) == expected['rows'] and frame.local_visit.nunique() == 12
              and set(frame.content_token) == {token(key) for key in selected},
              'RCA1 exact same held pre/post pair ordering and membership')
    frame.columns = [*upstream.KEYS, *pf.ATOMIC]
    c.event(operation='RCA1_held_C_post_after_replay', path=item['path'], sha256=item['sha256'],
            role_id=role['id'], split=split['scheme'], slot=split['slot'], held_contents=selected,
            numeric=True, purpose='frozen-connection-score-only', columns=cols, rows=len(frame),
            barrier=barrier, same_paired_row_order=True)
    return frame


class Replay:
    """Use frozen C9 states and only role-scoped C data. No model optimization."""

    def __init__(self, reader, math, generator_index):
        self.reader = reader
        self.math = math
        self.generator_index = generator_index
        self._models = {}
        self._pools = OrderedDict()

    def _restore(self, key, scope):
        if key in self._models:
            return self._models[key], False
        pair = self.generator_index[key]
        c.require(set(pair) == {'P', 'Perm'}, 'RCA1 certified P and Perm pair')
        models = {}
        for arm, entry in pair.items():
            c.guard()
            seal = _json(entry['complete'], 'RCA1 approved exact C9 generator receipt')
            model = entry['model']
            c.require(seal['passed'] and seal['generator_key'] == key and seal['arm'] == arm
                      and _same_member(seal, model), 'RCA1 exact generator key and sealed state')
            path = c.ROOT / c.canonical(model['path'])
            audit_path = path.with_name('audit.json')
            audit = c.bound(seal, audit_path, 'RCA1 exact C9 generator scope')
            c.require(audit['passed'] and audit['scope'] == scope and audit['arm'] == arm
                      and audit['descriptor'] == model and audit['audit'] == entry['audit'],
                      'RCA1 original C9 parameters for the identical training scope')
            state = torch.load(c.checked(path, model['sha256'], 'RCA1 frozen generator weights'),
                               map_location='cuda:0', weights_only=True)
            models[arm] = transport.restore(state)
            c.event(operation='RCA1_frozen_generator_decode', scope_key=key, arm=arm, path=model['path'])
        c.require(torch.equal(models['P'].coordinates.mean, models['Perm'].coordinates.mean)
                  and torch.equal(models['P'].coordinates.scale, models['Perm'].coordinates.scale)
                  and torch.equal(models['P'].frequencies, models['Perm'].frequencies),
                  'RCA1 frozen shared coordinates and frequency basis')
        self._models[key] = models
        return models, True

    def _pool(self, pre, post, split, expected):
        residual = self.math.modules['residual_pool']
        key = residual.fingerprint(pre, post, 'P')
        c.require(key == expected, 'RCA1 identical archived K00 C9 pool input fingerprint')
        rebuilt = key not in self._pools
        if rebuilt:
            pool = residual.build_kernel(pre, post, 'P')
            c.require(pool['input_sha256'] == expected, 'RCA1 deterministic K00 pool reconstruction')
            self._pools[key] = self.math.kernel.prepare(pool, pre, self.math.modules, guard=c.guard)
            if len(self._pools) > 12:
                self._pools.popitem(last=False)
        else:
            self._pools.move_to_end(key)
        prepared = self._pools[key]
        self.math.legacy.audit_pool_scope(prepared['pool'], [token(key) for key in split['train']],
                                         [token(key) for key in split['held']])
        return prepared, rebuilt

    def run(self, scope, *, seal_forecast):
        """Authenticate original T draws, seal exact reproduction, then read held post."""
        c.guard()
        start = time.perf_counter()
        role, split, committed, old_T = _scope_inputs(scope)
        self.reader._scope(role)
        train_pre, train_post = self.reader.target_atomic(role, contents=split['train'])
        codec = self.math.modules['codec']
        pre, encoded_post = pf.paired(train_pre, train_post, codec)
        post = pf.grouped(train_post, codec)
        c.require(len(pre.keys) == 36 and set(train_pre.content_token) == {token(key) for key in split['train']}
                  and pre.keys == post.keys and torch.equal(pre.parent, post.parent)
                  and torch.equal(encoded_post, post.encoded), 'RCA1 exact C9 train atom parents')
        scope_key = dict(target=role['target'], contents=split['train'], phase=split['scheme'])
        key = _training_key(scope_key, pre, encoded_post)
        c.require(key == committed['generator_cache_key'], 'RCA1 exact original C9 generator cache key')
        train_done = time.perf_counter()
        models, restored = self._restore(key, scope_key)
        coordinates = models['P'].coordinates
        raw_scale, access_scale = upstream._post_scales(train_post, self.math, coordinates)
        scale_sha = pilot._tensor_hash(coordinates.mean, coordinates.scale, raw_scale, access_scale)
        c.require(scale_sha == committed['train_scales_sha256'], 'RCA1 exact frozen C9 scales')
        state_done = time.perf_counter()
        prepared, rebuilt = self._pool(train_pre, train_post, split, committed['K00_pool_sha256'])
        pool_done = time.perf_counter()
        frame = self.reader.target_pre(role, split['held'])
        groups = pf.grouped(frame, codec)
        c.require(set(frame.content_token) == {token(key) for key in split['held']}
                  and len(groups.keys) == 12 and list(groups.keys) == committed['members']['T']
                  and len(frame) == committed['held_pre_source']['rows'], 'RCA1 identical held-C3 T members')
        pre_done = time.perf_counter()
        clouds = _forecast(role, split, prepared, models, frame, groups, self.math, committed['seed_key'])
        identity = {arm: cloud.identity() for arm, cloud in clouds.items()}
        expected = committed['forecasts']['T']
        differing = [(arm, key) for arm, fields in expected.items() for key in fields
                     if identity.get(arm, {}).get(key) != fields[key]]
        c.require(identity == expected, 'RCA1 exact T forecast replay mismatch: ' + str(differing))
        forecast_done = time.perf_counter()
        proof = dict(passed=True, truth_decoded=False, role_id=role['id'], split=split, path='T', draws=upstream.M,
                     scope_id=scope.get('scope_id', scope.get('scope_key')),
                     forecasts=identity, members=list(groups.keys), old_forecast=scope['forecast'],
                     old_forecast_complete=scope['forecast_complete'], held_pre_source=committed['held_pre_source'],
                     train_scales_sha256=scale_sha, generator_cache_key=key,
                     K00_pool_sha256=committed['K00_pool_sha256'], seed_key=committed['seed_key'],
                     scientific_identity=committed['scientific_identity'], exact_replay=True,
                     K00_C9_rebuilt=rebuilt, PCST_C9_restored=restored)
        barrier = seal_forecast(proof)
        seal_done = time.perf_counter()
        truth_frame = _held_post(self.reader, role, split, frame, committed, barrier, proof)
        truth = pf.grouped(truth_frame, codec)
        c.require(truth.keys == groups.keys and torch.equal(truth.parent, groups.parent)
                  and torch.equal(truth.parent_content, groups.parent_content), 'RCA1 paired truth parent order')
        token_names = {token(content): content for content in split['held']}
        content_names = dict(enumerate(token_names[key] for key in sorted(token_names)))
        observed_names = upstream._members(frame, groups)
        c.require([token(content_names[int(i)]) for i in groups.parent_content.tolist()] == observed_names,
                  'RCA1 explicit ordered parent-to-content bridge')
        done = time.perf_counter()
        timings = dict(c9_read_and_key=train_done-start, state_and_scale=state_done-train_done,
                       k00_prepare=pool_done-state_done, held_pre_read=pre_done-pool_done,
                       forecast_replay_and_identity=forecast_done-pre_done, proof_seal=seal_done-forecast_done,
                       held_post_read=done-seal_done, total=done-start)
        return ReplayResult(frame, truth, groups, pre, post, clouds, coordinates, raw_scale,
                            access_scale, old_T, content_names, proof, timings, barrier)
