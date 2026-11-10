"""Authenticate and freeze the HOA1 full-study roster and F1 reuse inventory."""
from pathlib import PurePosixPath

from eval.paired_conditional_spectral_transport_pcst1 import common as c
from eval.paired_conditional_spectral_transport_pcst1.verify_report import Reader, _endpoint

from . import preparation


EXPERIMENT = 'PCST2-HOA1-FULL'
PLAN = c.ROOT / 'plan/PCST2-HOA1-FULL-hard-output-alignment-and-Z167-plan-20261108.md'
OUT = c.ROOT / 'outputs/pcst-hard-output-alignment/run-01/full/f1-01'
DOC = c.ROOT / 'docs/pcst-hard-output-alignment'
PILOT = OUT.parents[1] / 'pilot/p01'
PILOT_SHA = '17d0c6ad752396349a0c020722c1cdd8d6f63398021f0529b82280ea6e078bb4'
OLD = c.ROOT / 'outputs/paired-conditional-spectral-transport-pcst1/run-01/full/f1-01'
REFERENCE_ARMS = ('S-167', 'K00-167', 'PCST-P-167')
NEW_ARMS = ('HOA1-P-167', 'HOA1-Perm-167')
DEPS = ('shadowsocks', 'trojan', 'vless', 'vmess')


def path(desc):
    return c.ROOT / c.canonical(desc['path'])


def read(desc, purpose):
    return c.auth_json(path(desc), desc['sha256'], purpose)


def member(seal, item):
    name = c.rel(item)
    return dict(path=name, sha256=seal['files'][name])


def _pilot(state):
    reader = Reader()
    desc = dict(path=c.rel(PILOT/'complete.json'), sha256=PILOT_SHA)
    seal = reader.receipt(desc)
    c.require(seal['experiment'] == 'PCST2-HOA1' and seal['phase'] == 'fixed12-pilot'
              and (seal['scopes'], seal['fits'], seal['classifiers']) == (12, 16, 0)
              and not any(seal[k] for k in ('actual_H', 'query', 'full_round_authorized')),
              'positive fixed12 predecessor with closed capabilities')
    base = reader.receipt(member(seal, PILOT/'preparation/complete.json'))
    source = reader.receipt(base['source'])
    # Check precisely the original filenames. New full-study source is frozen
    # in a separate receipt, so its presence cannot invalidate the predecessor.
    for live, sha in source['live_files'].items():
        old = PILOT/'preparation/source-snapshot'/PurePosixPath(live).name
        c.require(source['files'][c.rel(old)] == sha, 'same frozen pilot source')
        reader.check(live, sha)
    results = read(member(seal, PILOT/'results.json'), 'sealed fixed12 results and trained endpoints')
    fits, records = results['fits'], results['records']
    c.require([item['scope_id'] for item in records] == state['pilot_scope_ids']
              and len(fits) == 16 and len({fit['key'] for fit in fits}) == 8, 'fixed pilot endpoint roster')
    for entry in fits:
        check = reader.receipt(entry['complete'])
        c.require(check['key'] == entry['key'] and check['arm'] == entry['arm']
                  and member(check, path(entry['model'])) == entry['model']
                  and member(seal, path(entry['complete'])) == entry['complete'], 'exact reusable C9 model')
    for entry in records:
        check = reader.receipt(entry['complete'])
        c.require(check['scope_id'] == entry['scope_id'] and check['scored_after_forecast']
                  and member(check, path(entry['scores'])) == entry['scores']
                  and member(seal, path(entry['complete'])) == entry['complete'], 'exact reusable T result')
    return desc, seal['activity_seconds'], fits, records


def _references(ancestry, roles):
    reader = Reader()
    predecessor = read(ancestry['pcst'], 'PCST1 full completion authority')
    desc = member(predecessor, OLD/'models-complete.json')
    # Only authenticate the relevant three heads, not every unrelated 215 head.
    top = read(desc, 'PCST1 whole-model barrier')
    c.require(top['passed'] and top['logical_endpoints'] == 2880
              and top['source_query_reads'] == top['query_label_reads'] == 0, 'old model barrier')
    registry = read(member(top, OLD/'model-registry.json'), 'PCST1 old registry')
    allowed = {r['id'] for r in roles}
    references = {rid: {} for rid in allowed}
    for entry in registry['entries']:
        arm, rid = entry['arm'], entry['role_id']
        if arm not in REFERENCE_ARMS:
            continue
        c.require(arm not in references[rid], 'one frozen 167D endpoint per role and arm')
        role_desc = entry['role_complete']
        c.require(member(top, path(role_desc)) == role_desc, 'reference directly bound to old barrier')
        role_seal = read(role_desc, 'old certified role metadata')
        c.require(role_seal['passed'] and role_seal['role_id'] == rid, 'old exact role')
        summary = read(member(role_seal, path(role_desc).with_name('summary.json')), 'old role summary')
        audit = summary['endpoints'][arm]
        _endpoint(reader, rid, arm, audit, role_seal)
        effective = audit['source'] if audit['reused'] else audit
        c.require(effective['model'] == entry['model'] and effective['complete'] == entry['complete'],
                  'same old endpoint producer and model')
        references[rid][arm] = entry
    c.require(all(set(v) == set(REFERENCE_ARMS) for v in references.values()), 'all 1080 frozen references')
    scored_desc = member(predecessor, OLD/'evaluation/scored-inputs-complete.json')
    scored = read(scored_desc, 'historical scoring metadata only')
    predict_desc = scored['predictions_complete']
    c.require(member(scored, path(predict_desc)) == predict_desc and scored['actual_H_reads'] == 0,
              'old prediction metadata from same closed experiment')
    return dict(model_barrier=desc, scored_barrier=scored_desc, predictions_barrier=predict_desc,
                references=references, checked_opaque_files=len(reader.files))


def roster(state):
    roles = state['ptv_inventory']['roles']
    scopes = state['scopes']
    first_s, first_roles = {}, {}
    for row in sorted(scopes, key=lambda x: (x['role']['id'], x['split']['slot'])):
        if row['scope_id'] not in state['pilot_scope_ids']:
            role = row['role']
            first_s.setdefault((role['id'], row['split']['scheme']), row['scope_id'])
            first_roles.setdefault(role['target'], role['id'])
    four = [first_roles[k] for k in DEPS]
    eight = [first_s[rid, scheme] for rid in four for scheme in ('LOBO', 'MIX')]
    c.require(len({r['id'] for r in roles}) == 360
              and len({(r['target'], tuple(sorted(r['C_contents']))) for r in roles}) == 120
              and len(scopes) == 288 and len(first_s) == 72 and len(set(eight)) == 8
              and len({x['generator_cache_key'] for x in scopes}) == 96, 'fixed full and F1 coverage')
    return dict(roles=[r['id'] for r in roles], scopes=[s['scope_id'] for s in scopes],
                first_roles=four, first_scopes=eight, S_scopes=list(first_s.values()),
                reused_T=state['pilot_scope_ids'])


def prepare(home, clock):
    state, ancestry, _ = preparation._verified_history()
    pilot, inherited, fits, records = _pilot(state)
    members = roster(state)
    refs = _references(ancestry, state['ptv_inventory']['roles'])
    contract = dict(passed=True, experiment=EXPERIMENT, stage='F0-F1', plan=c.descriptor(PLAN),
                    inherited_seconds=inherited, engineering_hard_seconds=1800, full_hard_proposed=18000,
                    full_forecast_proposed=14400, reserve_seconds=300, full_authorized=False,
                    prohibited=dict.fromkeys(('H', 'H_pre', 'query_pre', 'query_post',
                                             'query_labels', 'target_U_training_numeric'), False),
                    arms=[*REFERENCE_ARMS, *NEW_ARMS], features=167, M8=8, M64=64,
                    roster_digest=c.digest(members), pilot=pilot)
    c.require(clock.inherited == inherited, 'charge the exact sealed activity')
    outputs = {'contract.json': contract, 'scope-registry.json': members,
               'reuse-inventory.json': dict(ancestry=ancestry, fits=fits, T=records, **refs)}
    for name, data in outputs.items():
        c.immutable(home/name, data)
    mark = home/'complete.json'
    c.seal(mark, [home/name for name in outputs], experiment=EXPERIMENT, phase='F0',
           activity_seconds=clock.activity(), metadata_only=True, full_authorized=False)
    c.verify_receipt(mark)
    return state, members, refs, fits, records, c.descriptor(mark)
