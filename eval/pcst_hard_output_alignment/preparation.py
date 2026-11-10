"""Metadata-only qualification of the fixed HOA1 source pilot."""

import hashlib
from pathlib import Path, PurePosixPath
import re

from eval.paired_conditional_spectral_transport_pcst1 import common as c
from eval.pcst_connection_crps_audit import inventory


CODE = Path(__file__).absolute().parent
PLAN = c.ROOT / 'plan/PCST2-HOA1-hard-output-alignment-pilot-20261106.md'
EXPERIMENT = 'PCST2-HOA1'
RCA = 'outputs/pcst-connection-crps-audit/run-01'
RCA_SHA = 'eb00fa329cf6c0c6af8669cf184b22eb5a56dc837f651d5021b8b83d34dc2b88'
RCA_P0 = RCA + '/preparation/p0-01'
RCA_ATTEMPT = RCA + '/execution/a1-01'
RCA_D2 = RCA_ATTEMPT + '/final-results'
RCA_D3 = RCA_ATTEMPT + '/independent-closeout'
AXES = ['W_up', 'W_down', 'U_down']
FORBIDDEN = ('actual_H', 'actual_H_pre', 'source_query', 'query_pre', 'query_post', 'query_labels',
             'target_U_training_numeric', 'classifier_fits', 'full_round')


def _path(desc):
    c.require(set(desc) == {'path', 'sha256'} and re.fullmatch(r'[0-9a-f]{64}', desc['sha256']),
              'HOA1 exact path and digest descriptor')
    return c.ROOT / c.canonical(desc['path'])


def _json(desc, purpose):
    path = _path(desc)
    c.require(path.suffix == '.json', 'HOA1 metadata-only JSON read')
    return c.auth_json(path, desc['sha256'], purpose)


def _member(receipt, name):
    return dict(path=name, sha256=receipt['files'][name])


def _receipt(desc, experiment, phase):
    result = _json(desc, f'HOA1 certified {experiment} {phase} receipt')
    c.require(result['passed'] is True and result['experiment'] == experiment and result['phase'] == phase
              and isinstance(result['files'], dict), 'HOA1 positive producer receipt')
    return result


def _check_source(desc, purpose):
    source = _path(desc)
    c.require(source.suffix == '.py', 'HOA1 source authentication limited to Python files')
    c.checked(source, desc['sha256'], purpose)


def _prior_sources(source, snapshot, live, required):
    recorded = {}
    for name, digest in source['files'].items():
        basename = PurePosixPath(name).name
        c.require(name == snapshot + '/' + basename, 'HOA1 archived source snapshot location')
        _check_source(dict(path=name, sha256=digest), 'HOA1 archived executed source')
        current = live + '/' + basename
        _check_source(dict(path=current, sha256=digest), 'HOA1 live source against archived execution')
        recorded[current] = digest
    c.require(set(required) <= {PurePosixPath(name).name for name in recorded},
              'HOA1 complete relevant prior source coverage')
    return recorded


def _verified_history():
    top_desc = dict(path=RCA + '/complete.json', sha256=RCA_SHA)
    top = _receipt(top_desc, 'PCST1-RCA1', 'D3-completed')
    c.require(top['completed'] is True and top['scopes'] == 288 and top['new_PCST_or_classifier_fits'] == 0,
              'HOA1 RCA1 completed with 288 diagnostic-only scopes')
    p0_desc = _member(top, RCA_P0 + '/complete.json')
    d2_desc = _member(top, RCA_D2 + '/complete.json')
    d3_desc = _member(top, RCA_D3 + '/complete.json')
    p0 = _receipt(p0_desc, 'PCST1-RCA1', 'D0')
    d2 = _receipt(d2_desc, 'PCST1-RCA1', 'D2')
    d3 = _receipt(d3_desc, 'PCST1-RCA1', 'D3-independent-closeout')
    c.require(p0['metadata_only'] is True and p0['no_numeric_decodes'] is True
              and d2['scopes'] == d3['scopes'] == 288 and d2['no_new_training'] is True
              and _member(d2, p0_desc['path']) == p0_desc and _member(d3, d2_desc['path']) == d2_desc,
              'HOA1 RCA1 bound metadata, replay, and independent closeout')
    d3_decision_desc = _member(d3, RCA_D3 + '/decision.json')
    decision = _json(d3_decision_desc, 'HOA1 RCA1 independent hard-output decision')
    finding = 'prioritize_hard_output_alignment_in_separate_contract'
    c.require(top['decision'] == d3_decision_desc and top['report'] == d3['report']
              and _member(d3, top['report']['path']) == top['report'] and d3['finding'] == finding
              and decision['passed'] is True and decision['finding'] == finding
              and decision['original_diagnosis'] == d2_desc and decision['diagnostic_scope_only'] is True
              and decision['new_method_authorized'] is False and decision['original_numeric_payload_decodes'] == 0,
              'HOA1 the archived diagnostic recommends a separate contract')
    c.checked(_path(top['report']), top['report']['sha256'], 'HOA1 RCA1 independent report provenance')
    access = _json(_member(d2, RCA_D2 + '/audit.json'), 'HOA1 RCA1 prior derived access audit')['access']
    c.require(access['held_C_post_reads'] == access['ordered_replay_barriers'] == 288
              and access['forbidden_reads'] == 0, 'HOA1 prior exact forecast-before-held-post barriers')

    inventory_desc = _member(p0, RCA_P0 + '/inventory.json')
    state = _json(inventory_desc, 'HOA1 RCA1 frozen source roster and metadata ancestry')
    old_contract_desc = _member(p0, RCA_P0 + '/replay-contract.json')
    old_contract = _json(old_contract_desc, 'HOA1 RCA1 diagnostic-only contract')
    c.require(state['passed'] is True and state['contract'] == dict(replay_only=True, path='T', views=64,
              role_count=36, scope_count=288, generator_pairs=96, no_numeric_decodes=True)
              and old_contract['path'] == 'T' and old_contract['M'] == 64
              and old_contract['held_post_after_replay_seal'] is True
              and all(old_contract[key] is False for key in ('source_query_allowed', 'query_pre_allowed',
                  'actual_H_allowed', 'target_U_training_numeric_allowed', 'new_model_training_allowed')),
              'HOA1 unchanged RCA1 inventory authority')
    by_id = {entry['scope_id']: entry for entry in state['scopes']}
    roster = state['pilot_roster']
    ids = [entry['scope_id'] for entry in roster]
    c.require(ids == state['pilot_scope_ids'] == old_contract['pilot_scope_ids'] and len(set(ids)) == len(ids) == 12
              and len(by_id) == len(state['scopes']) == 288 and len(state['generator_index']) == 96,
              'HOA1 same fixed 12 out of 288 scopes')
    old_scope_path = RCA_ATTEMPT + '/scopes/'
    c.require({name for name in d2['files'] if name.startswith(old_scope_path)} ==
              {old_scope_path + sid + '/complete.json' for sid in by_id}, 'HOA1 entire D2 scope inventory binding')
    generator_scope = {}
    for sid in ids:
        c.require(re.fullmatch(r'[0-9a-f]{24}', sid), 'HOA1 opaque scope id')
        scope = by_id[sid]
        role, split, key = scope['role'], scope['split'], scope['generator_cache_key']
        train, held = set(split['train']), set(split['held'])
        c.require(role['kind'] == role['level'] == 'source' and split['scheme'] in ('LOBO', 'MIX')
                  and type(split['slot']) is int and split['slot'] in range(4) and len(train) == 9 and len(held) == 3
                  and not train & held and train | held == set(role['C_contents'])
                  and not (train | held) & set(role['U_contents'] + role['validation_contents'])
                  and key in state['generator_index'], 'HOA1 exact lawful C9 and held C3')
        scope_desc = _member(d2, old_scope_path + sid + '/complete.json')
        done = _json(scope_desc, 'HOA1 RCA1 pilot scope exact-replay acceptance')
        c.require(done['passed'] is True and done['scope_id'] == sid and done['exact_replay'] is True
                  and done['original_scores_replayed'] is True, 'HOA1 accepted frozen pilot scope')
        signature = (role['target'], split['scheme'], tuple(sorted(train)))
        c.require(generator_scope.setdefault(key, signature) == signature, 'HOA1 same C9 per reuse key')
    c.require(len(generator_scope) == len(set(generator_scope.values())) == 8, 'HOA1 eight distinct C9 fits per arm')

    rca_source_desc = _member(d2, RCA_ATTEMPT + '/source-complete.json')
    rca_source = _receipt(rca_source_desc, 'PCST1-RCA1', 'D1-D3')
    live = _prior_sources(rca_source, RCA_ATTEMPT + '/source-snapshot', 'eval/pcst_connection_crps_audit',
                          ('diagnostics.py', 'inventory.py', 'replay.py', 'reporting.py', 'run.py', 'runtime.py'))
    closeout_source = _member(d3, 'eval/pcst_connection_crps_audit/closeout.py')
    _check_source(closeout_source, 'HOA1 RCA1 executed independent review source')
    live[closeout_source['path']] = closeout_source['sha256']
    pcst_desc = dict(path=inventory.FULL + '/complete.json', sha256=inventory.FULL_SHA)
    c.require(state['ancestry']['full'] == pcst_desc, 'HOA1 original pinned PCST1 full')
    pcst = _json(pcst_desc, 'HOA1 original completed PCST1 source experiment')
    c.require(pcst['passed'] is True and pcst['completed'] is True and pcst['experiment'] == 'PCST1'
              and pcst['upstream_splits'] == 288 and pcst['roles'] == 360
              and pcst['actual_H_reads'] == pcst['query_pre_reads'] == pcst['target_U_training_numeric_reads'] == 0,
              'HOA1 original PCST1 completed with closed numerical scope')
    pcst_source_desc = _member(pcst, inventory.FULL + '/finish-01/source-complete.json')
    pcst_source = _receipt(pcst_source_desc, 'PCST1', 'finish-01')
    c.require(state['ancestry']['source'] == pcst_source_desc
              and state['ancestry']['source_files'] == pcst_source['files'], 'HOA1 same executed PCST1 snapshot')
    live.update(_prior_sources(pcst_source, inventory.FULL + '/finish-01/source-snapshot',
                              'eval/paired_conditional_spectral_transport_pcst1',
                              ('common.py', 'legacy_support.py', 'losses.py', 'materials.py', 'pilot.py',
                               'post_features.py', 'spectrum.py', 'transport.py', 'upstream.py')))
    legacy = state['ptv_inventory']['inherited_metadata']['cfg']['legacy_code']
    reader = state['material_cert']
    for desc in [*legacy.values(), *state['legacy_cert']['support'].values(),
                 dict(path=reader['ptv_reader_path'], sha256=reader['ptv_reader_sha256'])]:
        _check_source(desc, 'HOA1 unchanged certified codec, math or narrow reader')
        live[desc['path']] = desc['sha256']
    ancestry = dict(rca=top_desc, rca_p0=p0_desc, rca_d2=d2_desc, rca_d3=d3_desc, rca_decision=d3_decision_desc,
                    rca_inventory=inventory_desc, rca_contract=old_contract_desc, rca_sources=rca_source_desc,
                    pcst=pcst_desc, pcst_sources=pcst_source_desc, prior_source_files=live)
    return state, ancestry, list(generator_scope)


def _contract(state, generator_keys, plan):
    return dict(passed=True, experiment=EXPERIMENT, stage='fixed12-pilot', path='T', M=64,
                hard_seconds=3600, estimated_gate_seconds=2880, reserve_seconds=300, expected_scopes=12,
                expected_fits=16, pilot_scope_ids=state['pilot_scope_ids'], pilot_generator_keys=generator_keys,
                selected_axes=AXES, arms=['HOA1-P', 'HOA1-Perm'], reference_arms=['K00P', 'PCST-P', 'PCST-Perm'],
                auxiliary_weight=.25, uniform_batches=2, draws_per_state=4, optimizer_steps=400,
                approved_training_scope='C9 paired numeric', approved_evaluation_scope='held-C3 T only',
                held_post_after_joint_forecast_seal=True, prohibited=dict.fromkeys(FORBIDDEN, False), plan=plan)


def _snapshot(home):
    snapshot_files, live = [], {}
    for src in sorted(CODE.glob('*.py')):
        raw = c.fs(src).read_bytes()
        dest = home / 'source-snapshot' / src.name
        if not c.fs(dest).exists():
            c.atomic(dest, raw)
        c.require(c.fs(dest).read_bytes() == raw, 'HOA1 exact immutable source snapshot')
        snapshot_files.append(dest)
        live[c.rel(src)] = hashlib.sha256(raw).hexdigest()
    receipt = home / 'source-complete.json'
    c.seal(receipt, snapshot_files, experiment=EXPERIMENT, phase='P0-source', live_files=live)
    return c.descriptor(receipt)


def prepare(home):
    """Seal the new contract and references to existing metadata, without numeric decode."""
    home = Path(home).absolute()
    c.require(home.is_relative_to(c.OUT), 'HOA1 preparation under current output namespace')
    state, ancestry, keys = _verified_history()
    plan = c.descriptor(PLAN)
    contract = _contract(state, keys, plan)
    source = _snapshot(home)
    binding_path = home / 'binding.json'
    contract_path = home / 'contract.json'
    c.immutable(binding_path, dict(ancestry=ancestry, pilot_roster=state['pilot_roster'], source=source,
                                  numerical_payload_decodes=0))
    c.immutable(contract_path, contract)
    complete = home / 'complete.json'
    c.seal(complete, [binding_path, contract_path, _path(source)], experiment=EXPERIMENT, phase='P0',
           contract=c.descriptor(contract_path), binding=c.descriptor(binding_path), source=source, metadata_only=True)
    return state, contract, c.descriptor(complete)


def authenticate(prepare_descriptor):
    """Independently recheck the prepared namespace, prior roots and live source bytes."""
    complete = _path(prepare_descriptor)
    home = complete.parent
    c.require(complete.is_relative_to(c.OUT) and complete.name == 'complete.json',
              'HOA1 P0 receipt belongs to the active output namespace')
    prepared = _receipt(prepare_descriptor, EXPERIMENT, 'P0')
    c.require(prepared['metadata_only'] is True and set(prepared['files']) ==
              {c.rel(home / name) for name in ('contract.json', 'binding.json', 'source-complete.json')},
              'HOA1 exact P0 member roster')
    for key, name in (('contract', 'contract.json'), ('binding', 'binding.json'), ('source', 'source-complete.json')):
        c.require(prepared[key] == _member(prepared, c.rel(home / name)), 'HOA1 exact P0 member descriptor')
    binding = _json(prepared['binding'], 'HOA1 P0 metadata binding readback')
    contract = _json(prepared['contract'], 'HOA1 P0 contract readback')
    source = _receipt(prepared['source'], EXPERIMENT, 'P0-source')
    c.require(binding['source'] == prepared['source'] and binding['numerical_payload_decodes'] == 0,
              'HOA1 source bound to zero numerical metadata phase')
    live = source['live_files']
    c.require(set(live) == {c.rel(src) for src in CODE.glob('*.py')} and source['files'] == {
              c.rel(home / 'source-snapshot' / PurePosixPath(name).name): digest for name, digest in live.items()},
              'HOA1 exact frozen package and current source roster')
    for path, digest in {**live, **source['files']}.items():
        _check_source(dict(path=path, sha256=digest), 'HOA1 original source and snapshot readback')
    state, ancestry, keys = _verified_history()
    c.require(binding['ancestry'] == ancestry and binding['pilot_roster'] == state['pilot_roster']
              and contract == _contract(state, keys, c.descriptor(PLAN)), 'HOA1 frozen ancestry, roster, and contract')
    return state, contract
