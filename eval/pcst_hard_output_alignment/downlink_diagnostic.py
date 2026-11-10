"""Held-C physical and task-score replay for the downlink intervention."""
from dataclasses import dataclass
import time

import numpy as np
import pandas as pd
import torch

from eval.paired_conditional_spectral_transport_pcst1 import post_features as pf, pilot, spectrum, transport, upstream
from eval.pcst_connection_crps_audit import replay
from eval.pcst_connection_crps_audit.diagnostics import crps_terms
from eval.pseudo_target_rotation_ptv1 import risk_math as ptv
from eval.pseudo_target_rotation_ptv1.training_reader import token

from . import full_upstream as f1, full_upstream_f2 as f2
from .downlink_splice import splice_downlink


c = f1.c
ARMS = ('K00', 'P', 'Perm')
DOWN = ('W_down', 'U_down')
AXES = tuple(pf.ATOMIC.index(name) for name in DOWN)
BLOCKS = (('H96', 0, 96), ('T11', 96, 107), ('Q60', 107, 167))


@dataclass(frozen=True)
class Witness:
    mu: torch.Tensor
    scale: torch.Tensor
    weight: torch.Tensor
    bias: torch.Tensor
    audit: dict

    def logits(self, raw):
        return ((raw - self.mu) / self.scale) @ self.weight.T + self.bias


def _fit_witness(role, train, reader, head):
    """Filter whole contents from both sources before projecting the summary."""
    reader._scope(role)
    native = reader._reader
    name = 'source-post'
    c.require(set(train) < set(role['train_contents'])
              and not set(train) & set(role['validation_contents']), 'splice witness closed source train subset')
    frames = [native._read_part(role, name, part, train) for part in native._parts(role, name)]
    frame = pd.concat(frames, ignore_index=True)
    native._validate_frame(role, name, frame, train)
    frame = frame.sort_values(['protocol', 'visit_token'], kind='stable')
    x = torch.as_tensor(frame[ptv.POS].to_numpy(np.float64), device='cuda', dtype=torch.float64)
    labels = frame.label_id.map(dict(zip(ptv.LABELS, range(6))))
    c.require(labels.notna().all() and set(labels) == set(range(6)), 'splice witness retains all six businesses')
    y = torch.as_tensor(labels.to_numpy(np.int64), device=x.device, dtype=torch.long)
    mass = 1. / (6 * torch.bincount(y, minlength=6)[y].to(x.dtype))
    mu = x.mean(0)
    sd = x.std(0, unbiased=False)
    scale = torch.where(sd <= 1e-12, 1., sd)
    standardized = (x - mu) / scale
    features = x.new_empty((len(x), 0))
    state, optimizer = head.fit(standardized, y, mass, features, .0025, guard=c.guard)
    audit = head.audit(state, standardized, y, mass, features, .0025)
    c.require(optimizer['accepted'] and audit['accepted']
              and abs(audit['objective'] - optimizer['objective']) < 1e-10,
              'splice witness original CE objective and numerical gate')
    weight, bias = state['weight'], state['bias']
    identity = dict(train_rows=len(x), train_contents=sorted(train), source_protocols=sorted(role['sources']),
                    train_sha256=pilot._tensor_hash(x, y, mass),
                    witness_sha256=pilot._tensor_hash(mu, scale, weight, bias), fit_audit=audit)
    return Witness(mu, scale, weight, bias, identity)


def _witnesses(role, split, reader, head):
    fit, witnesses = {}, {}
    for content in split['held']:
        # A LOBO C9 generator excludes all three contents of the held business.
        # Its source-only witness excludes the particular scored content to
        # retain examples of that business and keep the six logits identifiable.
        held = split['held'] if split['scheme'] == 'MIX' else (content,)
        train = tuple(sorted(set(role['train_contents']) - set(held)))
        if train not in fit:
            fit[train] = _fit_witness(role, train, reader, head)
        witnesses[content] = fit[train]
    return witnesses, len(fit)


@torch.no_grad()
def _margin_metrics(witness, generated, truth, label, covered, paired):
    """Use matched T parents and only same-content bags for S."""
    c.require(generated.ndim == 3 and generated.shape[-1] == truth.shape[-1] == 167
              and truth.ndim == 2 and (not paired or len(generated) == len(truth))
              and covered and label not in covered, 'splice witness parent and competitor policy')
    g, t = witness.logits(generated), witness.logits(truth)
    rivals = [k for k in range(6) if k != label]

    def scores(indices):
        gm = g[..., label] - g[..., indices].amax(-1)
        tm = t[..., label] - t[..., indices].amax(-1)
        if paired:
            distance = upstream._crps(gm.T, tm.unsqueeze(0)).mean()
            mean_error = (gm.mean(1) - tm).abs().mean()
        else:
            distance = upstream._crps(gm.flatten(), tm)
            mean_error = (gm.mean() - tm.mean()).abs()
        return dict(generated_mean=float(gm.mean()), truth_mean=float(tm.mean()),
                    generated_nonpositive=float(gm.le(0).to(g.dtype).mean()),
                    truth_nonpositive=float(tm.le(0).to(g.dtype).mean()),
                    mean_abs_center_error=float(mean_error), margin_crps=float(distance))

    # For linear attribution use a single truth-selected C rival per content.
    # This selection is score-only and occurs after the forecast receipt.
    fixed = covered[int(t[:, covered].mean(0).argmax())]
    delta = generated.mean((0, 1)) - truth.mean(0)
    weight_delta = witness.weight[label] - witness.weight[fixed]
    parts = delta / witness.scale * weight_delta
    blocks = {name: float(parts[lo:hi].sum()) for name, lo, hi in BLOCKS}
    blocks.update({name + '_standardized_RMSE': float((delta[lo:hi] / witness.scale[lo:hi]).square().mean().sqrt())
                   for name, lo, hi in BLOCKS})
    return dict(six_class=scores(rivals), vs_calibrated=scores(covered), fixed_rival=ptv.LABELS[fixed],
                fixed_rival_margin_delta=float(parts.sum()), blocks=blocks,
                generated_ce=float(-g.log_softmax(-1)[..., label].mean()),
                truth_ce=float(-t.log_softmax(-1)[..., label].mean()))


@torch.no_grad()
def _score(role, split, frames, groups, atoms, accesses, truth, witnesses, labels, scale, runtime):
    truth_parents = pf.grouped(truth, runtime.modules['codec'])
    c.require(truth_parents.keys == groups['T'].keys and torch.equal(truth_parents.parent, groups['T'].parent)
              and torch.equal(truth_parents.parent_content, groups['T'].parent_content),
              'splice physical scores compare authenticated T connection order')
    truth_summary = upstream._access(truth_parents.values.unsqueeze(0), truth_parents, runtime)[:, 0]
    truth_contents = upstream._members(truth, truth_parents)
    masses = spectrum.hierarchy(truth_parents.parent, truth_parents.parent_content).connection_mass
    target = truth_parents.values[:, AXES]
    physical = {arm: crps_terms(draw[:, :, AXES], target)[0] for arm, draw in atoms['T'].items()}
    rows = []
    for path, members in groups.items():
        contents = upstream._members(frames[path], members)
        for name in split['held']:
            c.guard()
            key = token(name)
            ix = [i for i, value in enumerate(contents) if value == key]
            real = [i for i, value in enumerate(truth_contents) if value == key]
            c.require(len(real) == 4 and (ix == real if path == 'T' else len(ix) == 8),
                      'splice same contents with four T parents or eight anonymous S parents')
            label = labels[name]
            covered = sorted({labels[k] for k in split['train']} - {label})
            for arm in ARMS:
                raw, std = None, None
                if path == 'T':
                    conn = torch.cat([truth_parents.groups[i] for i in real])
                    mass = masses[conn] / masses[conn].sum()
                    score = mass @ physical[arm][conn]
                    raw = dict(zip(DOWN, score.tolist()))
                    std = dict(zip(DOWN, (score / scale[list(AXES)]).tolist()))
                rows.append(dict(role_id=role['id'], target=role['target'], scheme=split['scheme'],
                                 slot=split['slot'], path=path, arm=arm,
                                 content=c.digest(['RCA1-content', name])[:16], business=ptv.LABELS[label],
                                 generated_visits=len(ix), truth_visits=len(real),
                                 physical_crps_raw=raw, physical_crps_std=std,
                                 margin_metrics=_margin_metrics(witnesses[name], accesses[path][arm][ix],
                                     truth_summary[real], label, covered, path == 'T')))
    return rows


def run_scope(scope, reader, runtime, historical, c9_refs, output, *, candidate_record,
              source_path=True, cache=None):
    """Replay one certified C9 split. Restore all generators and seal before held post."""
    started = time.perf_counter()
    role, split, old, _ = replay._scope_inputs(scope)
    sid, key = scope['scope_id'], old['generator_cache_key']
    seal = f1._read(candidate_record['complete'], 'splice certified HOA1 scored scope')
    c.require(seal['scope_id'] == candidate_record['scope_id'] == sid
              and f1._member(seal, candidate_record['candidate']), 'splice exact prior forecast authority')
    candidate, _ = f2._forecast_identity(candidate_record, scope)
    codec = runtime.modules['codec']
    train_pre, train_post = reader.target_atomic(role, contents=split['train'])
    pre, post_encoded = pf.paired(train_pre, train_post, codec)
    train_scope = dict(target=role['target'], contents=split['train'], phase=split['scheme'])
    c.require(key in c9_refs and replay._training_key(train_scope, pre, post_encoded) == key,
              'splice exactly certified C9 and no fit fallback')
    cache = {} if cache is None else cache
    if key not in cache:
        cache[key] = f1._reuse_pair(c9_refs[key], train_scope, key, transport)
    models, pair = cache[key]
    c.require(pair == candidate['models'], 'splice exact sealed C9 transport pair')
    legacy_models, _ = historical._restore(key, train_scope)
    coords = legacy_models['P'].coordinates
    raw_scale, access_scale = upstream._post_scales(train_post, runtime, coords)
    c.require(pilot._tensor_hash(coords.mean, coords.scale, raw_scale, access_scale) == old['train_scales_sha256']
              and all(torch.equal(m.coordinates.mean, coords.mean) and torch.equal(m.coordinates.scale, coords.scale)
                      for m in models.values()), 'splice exact authenticated C9 scaling')
    prepared, _ = historical._pool(train_pre, train_post, split, old['K00_pool_sha256'])
    frames = {'T': reader.target_pre(role, split['held'])}
    source = reader.source_atomic(role)
    label_frame = source[['content_id', 'label_id']].drop_duplicates()
    c.require(label_frame.content_id.is_unique and set(role['C_contents']) <= set(label_frame.content_id),
              'splice one registered business per content')
    labels = {row.content_id: ptv.LABELS.index(row.label_id) for row in label_frame.itertuples()}
    seedkey = old['seed_key']
    if source_path:
        frames['S'] = source[source.content_id.isin(split['held'])].reset_index(drop=True)
        members = frames['S'][['content_id', 'protocol', 'local_visit']].drop_duplicates()
        c.require(set(members.protocol) == set(role['sources']) and len(members) == 24
                  and members.groupby(['content_id', 'protocol'], observed=True).size().eq(4).all(),
                  'splice exact legal held source-pre bags')
        originals, groups, seedkey = upstream._clouds(role, split, prepared, legacy_models, frames, runtime)
    else:
        groups = {'T': pf.grouped(frames['T'], codec)}
        originals = {'T': replay._forecast(role, split, prepared, legacy_models, frames['T'],
                                           groups['T'], runtime, seedkey)}
    c.require(seedkey == old['seed_key'] and len(frames['T']) == old['held_pre_source']['rows']
              and {p: list(g.keys) for p, g in groups.items()} == {p: old['members'][p] for p in frames}
              and f1._identities(originals) == {p: old['forecasts'][p] for p in frames},
              'splice exact frozen K00 input order, seeds and fingerprints')
    audits, atoms, accesses, commitments = {}, {}, {}, {}
    for path, group in groups.items():
        c.guard()
        seed = pf._seed(seedkey, f"PCST1-full-M64-{split['scheme']}-{path}")
        donors = f1._new_clouds(models, group, seed, runtime, upstream, transport)
        expected = candidate['forecasts'][path] if 'forecasts' in candidate else candidate['identity']
        c.require({arm: cloud.identity() for arm, cloud in donors.items()} == expected,
                  'splice exact prior HOA1 predictions, common connection and view index')
        base = originals[path]['K00P']
        atoms[path], accesses[path], audits[path] = {'K00': base.atoms}, {'K00': base.access}, {}
        for arm in ('P', 'Perm'):
            changed, audit = splice_downlink(base.atoms, donors['PCST2-'+arm].atoms, codec)
            atoms[path][arm], audits[path][arm] = changed, audit
            accesses[path][arm] = upstream._access(changed, group, runtime)
        commitments[path] = {arm: pilot._tensor_hash(atoms[path][arm], accesses[path][arm]) for arm in ARMS}
    witnesses, fits = _witnesses(role, split, reader, runtime.head)
    home = output / sid
    c.ensure_directory(home)
    proof = dict(passed=True, exact_replay=True, truth_decoded=False, scope_id=sid, role_id=role['id'],
                 split=split, paths=list(groups), splice_sha256=commitments, splice_audits=audits,
                 draw_policy='same fixed M64 source row and view index', generator_fits=0,
                 generator_pair=pair, prior_candidate=candidate_record['candidate'],
                 original_forecast=scope['forecast_complete'],
                 witnesses={c.digest(['RCA1-content', name])[:16]: w.audit for name, w in witnesses.items()})
    proof_file, marker = home/'pre-truth-proof.json', home/'pre-truth-complete.json'
    c.immutable(proof_file, proof)
    c.seal(marker, [proof_file, f1._path(candidate_record['candidate'])], scope_id=sid, truth_decoded=False)
    c.verify_receipt(marker)
    before = c.descriptor(marker)
    truth = replay._held_post(reader, role, split, frames['T'], old, before, proof)
    rows = _score(role, split, frames, groups, atoms, accesses, truth, witnesses, labels, raw_scale, runtime)
    c.require(len(rows) == 3 * len(ARMS) * len(groups), 'splice complete held-content score roster')
    score, complete = home/'scores.json', home/'complete.json'
    result = dict(passed=True, scope_id=sid, role_id=role['id'], scheme=split['scheme'],
                  slot=split['slot'], paths=list(groups), generator_fits=0, witness_fits=fits,
                  rows=rows, splice_audits=audits, pre_truth=before, seconds=time.perf_counter()-started)
    c.immutable(score, result)
    c.seal(complete, [score, proof_file, marker], scope_id=sid, generator_fits=0,
           witness_fits=fits, scored_rows=len(rows), forecast_before_truth=True)
    c.verify_receipt(complete)
    reader.clear_cache()
    return dict(result, complete=c.descriptor(complete), scores=c.descriptor(score))
