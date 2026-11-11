"""P0 inventory for the fixed four-TCP Content roster, without feature reads."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re

import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[2]
BASE = Path('outputs/extend-calibration-20260930/run-01')
EXTRACT = BASE/'extraction-03'
PREPARATION = EXTRACT/'training-preparation-01'
OLD = Path('outputs/business-protocol-eval-extend/run-01')
PROTOCOLS = ('shadowsocks', 'vless', 'trojan', 'vmess')
FEATURES = ('W_up', 'W_down', 'P_up', 'P_down', 'R_up', 'R_down')
DOMAINS = ('bing.com', 'developer.mozilla.org', 'github.com', 'wikipedia.org', 'youtube.com')
PINNED = {
    OLD/'cohort.parquet': '18cdf0f1a869c430fb47ff3433e481494af73a3c050847809de2b5a814f94eb5',
    OLD/'source-lock.json': 'aae17476ed167141e20caf7a706c008e869b0522292b93716467d7dd17199c34',
    PREPARATION/'preregistration.json': 'c18fc0b73ce33a23938f78d44998796b973c23a715afd564e6f07d742cb51683',
    BASE/'extraction-01/accepted-lineage-overlay.parquet': '4d669b005d014ef936eca3dcb2eed60d881c4a678e1eb59248af2530e3841e62',
    EXTRACT/'evidence-review-01/audit.json': 'f61ce13c0021f989d11a93e9cd400b5798d53295ad243b951c82078510857c2e',
}
EVENT_COLUMNS = ['timestamp_ns', 'raw_packet_ordinal', 'direction', 'payload_bytes', 'entity_id']


def require(condition, context):
    if not condition:
        raise ValueError(f'ProxyTracer P0: {context}')


def _normalize(name):
    path = PurePosixPath(name.replace('\\', '/'))
    require(not path.is_absolute() and '..' not in path.parts and ':' not in path.as_posix(), 'relative source path')
    return Path(*path.parts)


def _legacy_map(mapping):
    return {_normalize(key): digest for key, digest in mapping.items()}


def _registered_field(document, field):
    """Decode only a named top-level field of a mixed-side receipt."""
    key = re.search(r'^  "' + re.escape(field) + r'": ', document, flags=re.MULTILINE)
    require(key is not None, f'missing receipt field {field}')
    return json.JSONDecoder().raw_decode(document[key.end():])[0]


def _partition_report(owner, visits):
    cross = {}
    for axis in ('fold', 'repetition'):
        cross[axis] = sorted(key for key, members in owner.items()
                             if len({visits[sid][axis] for sid in members}) > 1)
    return dict(keys=len(owner), cross_content_fold=cross['fold'], cross_repetition=cross['repetition'])


def build(root=ROOT):
    """Read roster, route approvals, hashes and Parquet headers, excluding numerical rows."""
    root = Path(root)
    sources = {}
    post_sources = {}

    def authenticated(path, expected=None):
        expected = PINNED[path] if expected is None else expected
        content = (root/path).read_bytes()
        require(sha256(content).hexdigest() == expected, f'changed authority {path}')
        sources[path.as_posix()] = expected
        return content

    lock = json.loads(authenticated(OLD/'source-lock.json'))
    prior = json.loads(authenticated(PREPARATION/'preregistration.json'))
    event_audit = json.loads(authenticated(EXTRACT/'evidence-review-01/audit.json'))
    require(event_audit['passed'] is True and event_audit['checks']['all_reviewed_inputs_unchanged'],
            'sealed independent v3 event evidence')
    event_digests = {p: digest for p, digest in _legacy_map(event_audit['inputs']).items()
                     if p.name == 'post-W-events.parquet'}
    require(len(event_digests) == 480, 'exact historical post event hash coverage')
    locked = _legacy_map(lock['inputs'])
    scoped = _legacy_map(lock['session_evidence'])
    manifests = _legacy_map(prior['package_manifest_hashes'])
    for path in (EXTRACT/'full-gate.json', EXTRACT/'verification-01/verification.json',
                 EXTRACT/'isolation-01/summary.json'):
        authenticated(path, locked[path])
    gate = json.loads((root/EXTRACT/'full-gate.json').read_bytes())
    verification = json.loads((root/EXTRACT/'verification-01/verification.json').read_bytes())
    require(gate['W_passed'] == gate['visits'] == 600 and verification['independent_event_counts'],
            'sealed W coverage and independent event arithmetic')
    cohort = OLD/'cohort.parquet'
    qualified = BASE/'extraction-01/metadata-qualified-pool.parquet'
    overlay = BASE/'extraction-01/accepted-lineage-overlay.parquet'
    authenticated(cohort)
    authenticated(qualified, locked[qualified])
    authenticated(overlay)
    data = pq.read_table(root/cohort).to_pylist()
    rows = {row['session_id']: row for row in pq.read_table(root/qualified, columns=[
        'session_id', 'protocol', 'observed_protocol', 'deployment_id', 'content_id', 'label', 'domain',
        'url', 'repetition', 'manifest_relative', 'route_decision', 'metadata_candidate',
        'selection_ok', 'generation_ok',
    ]).to_pylist()}
    corrections = {row['session_id']: row for row in pq.read_table(root/overlay, columns=[
        'session_id', 'carrier_id', 'evidence_supported', 'applied',
    ]).to_pylist()}
    require(len(data) == len(rows) == 600 and set(rows) == {row['session_id'] for row in data},
            'historical metadata roster and visit identity')
    require(len(corrections) == 7 and all(r['evidence_supported'] and r['applied'] for r in corrections.values()),
            'exact already approved route lineage sidecar')

    # Each historical content fold provides a separately materialized post partition.
    for protocol in PROTOCOLS:
        for fold in range(5):
            scenario = f'W-{protocol}-f{fold}-g0-r0'
            folder = PREPARATION/'packages/scoring'/scenario
            manifest = folder/'manifest.json'
            metadata = json.loads(authenticated(manifest, manifests[manifest]))
            expected = {r['session_id'] for r in data if r['protocol'] == protocol and r['fold'] == fold}
            require(len(expected) == 24 and set(metadata['H_sessions']) == expected and metadata['track'] == 'W'
                    and metadata['protocol'] == protocol and metadata['scenario'] == scenario,
                    'post-only historical manifest roster')
            post = metadata['files']['H_post']
            require(post['filename'] == 'H_post.parquet' and post['columns'] == ['session_id', *FEATURES]
                    and post['rows'] == len(expected), 'old W post projection schema')
            path = folder/post['filename']
            footer = pq.ParquetFile(root/path)
            require(footer.schema_arrow.names == post['columns'] and footer.metadata.num_rows == 24,
                    'physical post archive and schema')
            for sid in expected:
                require(sid not in post_sources, 'old post archive membership unique')
                post_sources[sid] = dict(path=path.as_posix(), sha256=post['sha256'],
                                         manifest=manifest.as_posix(), manifest_sha256=manifests[manifest])

    visits, entities, syn, coverage = {}, {}, {}, {}
    carrier_owners, raw_owners, path_owners, signature_owners = (
        defaultdict(set), defaultdict(set), defaultdict(set), defaultdict(set),
    )
    for visit in sorted(data, key=lambda r: (r['protocol'], r['content_id'], r['repetition'])):
        sid, protocol = visit['session_id'], visit['protocol']
        if protocol not in PROTOCOLS:
            continue
        row = rows[sid]
        require(row['protocol'] == row['observed_protocol'] == protocol
                and row['content_id'] == visit['content_id'] and row['label'] == visit['label_id']
                and row['repetition'] == visit['repetition'] and row['domain'] in DOMAINS
                and visit['label_id'].split('::', 1)[0] == row['domain']
                and all(row[k] for k in ('metadata_candidate', 'selection_ok', 'generation_ok')),
                f'canonical metadata and qualified visit {sid}')
        route = row['route_decision']
        require(route == 'proxy_success' or (route == 'unresolved_mixed_success_routes' and sid in corrections),
                f'qualified proxy route evidence {sid}')
        folder = EXTRACT/'sessions'/sid
        scope_path, complete_path = folder/'scope.json', folder/'complete.json'
        scope = json.loads(authenticated(scope_path, scoped[scope_path]))
        complete = authenticated(complete_path, scoped[complete_path]).decode('utf-8-sig')
        hashes = _registered_field(complete, 'input_hashes')
        start, end = [_registered_field(complete, field) for field in ('start_ns', 'end_ns')]
        require(_registered_field(complete, 'session_id') == sid
                and _registered_field(complete, 'extraction_version') == 'extend-WT-3'
                and _registered_field(complete, 'W_gate_passed') is True and end > start
                and scope['carriers'] and not scope['missing_post'], f'W post eligibility and original capture {sid}')
        if sid in corrections:
            require(corrections[sid]['carrier_id'] in scope['carriers'], f'accepted lineage carrier within scope {sid}')
        old_evidence = EXTRACT/'isolation-01/sessions'/f'{sid}.json'
        old_bytes = (root/old_evidence).read_bytes()
        old_audit = json.loads(old_bytes)
        syn[sid] = [r for r in old_audit['syn'] if r['side'] == 'post']
        coverage[sid] = {r['path_hash']: r for r in old_audit['coverage'] if r['side'] == 'post'}
        ev = folder/'post-W-events.parquet'
        footer = pq.ParquetFile(root/ev)
        require(ev in event_digests and footer.schema_arrow.names == EVENT_COLUMNS
                and footer.metadata.num_rows > 0, f'W event header and sealed source hash {sid}')
        raw = _normalize(row['manifest_relative']).parent
        raw_post = Path('Datasets/extend')/raw/'raw/phys.pcap'
        visits[sid] = dict(visit, deployment_id=row['deployment_id'], url=row['url'], domain=row['domain'],
                           route='proxy_success' if sid not in corrections else 'proxy_via_approved_lineage',
                           original_route=route, manifest_relative=row['manifest_relative'],
                           start_ns=start, end_ns=end,
                           post_events=dict(path=ev.as_posix(), sha256=event_digests[ev],
                                            rows=footer.metadata.num_rows, columns=EVENT_COLUMNS,
                                            archived_post=post_sources[sid]))
        entities[sid] = dict(carriers=sorted(scope['carriers']),
                             raw_hashes={side: hashes[name] for side, name in (
                                 ('pre', 'raw/tun.pcap'), ('post', 'raw/phys.pcap'))},
                             post_paths=sorted(scope['post_path_hashes']), raw_post=raw_post.as_posix(),
                             post_window_ns=[start, end], scope=scope_path.as_posix(),
                             old_post_evidence=dict(path=old_evidence.as_posix(),
                                                    observed_sha256=sha256(old_bytes).hexdigest()))
        for key in entities[sid]['carriers']:
            carrier_owners[key].add(sid)
        for key in entities[sid]['raw_hashes'].values():
            raw_owners[key].add(sid)
        for key in entities[sid]['post_paths']:
            path_owners[key].add(sid)
        for item in syn[sid]:
            signature_owners[item['syn_signature']].add(sid)

    require(len(visits) == len(post_sources) == 480 and set(visits) == set(post_sources), 'fixed four-TCP roster')
    require(Counter((r['protocol'], r['repetition']) for r in visits.values())
            == {(p, rep): 30 for p in PROTOCOLS for rep in range(1, 5)}, 'balanced repetition roster')
    pairs = {(r['content_id'], r['url'], r['domain'], r['fold']) for r in visits.values()}
    require(len(pairs) == len({r[0] for r in pairs}) == len({r[1] for r in pairs}) == 30
            and Counter(r[2] for r in pairs) == dict(zip(DOMAINS, (5, 5, 5, 5, 10)))
            and Counter((r[2], r[3]) for r in pairs) == {
                (domain, fold): 2 if domain == 'youtube.com' else 1 for domain in DOMAINS for fold in range(5)},
            '30 configured URL identities and five global content folds')
    require(len({r['deployment_id'] for r in visits.values()}) == 4
            and len({(r['protocol'], r['deployment_id']) for r in visits.values()}) == 4,
            'one actual deployment per protocol')
    carrier = _partition_report(carrier_owners, visits)
    raw = _partition_report(raw_owners, visits)
    observed_signatures = _partition_report(signature_owners, visits)
    require(all(not summary[key] for summary in (carrier, raw, observed_signatures)
                for key in ('cross_content_fold', 'cross_repetition')), 'registered physical identity overlap')
    require(all(len(sids) == 1 for sids in raw_owners.values()), 'unique original capture byte fingerprints')
    repeated_paths = {key: sorted(sids) for key, sids in path_owners.items()
                      if len({visits[sid]['repetition'] for sid in sids}) > 1}
    missing, incomplete = defaultdict(list), defaultdict(list)
    for key, sids in repeated_paths.items():
        for sid in sids:
            row = coverage[sid].get(key)
            if row is None:
                missing[sid].append(key)
            elif row['tcp_packets_in_window'] > 0 and row['syn_count'] == 0:
                incomplete[sid].append(key)
    targets = {sid: sorted(set(missing[sid]) | set(incomplete[sid]))
               for sid in sorted(set(missing) | set(incomplete))}
    return dict(
        visits=list(visits.values()), entities=entities, sources=sources,
        post_path_audit=dict(
            carrier=carrier, raw=raw, observed_syn=observed_signatures,
            shared_path_hashes=len(repeated_paths), already_observed_paths=len(repeated_paths)-len(
                {h for keys in missing.values() for h in keys}),
            missing_paths={sid: sorted(keys) for sid, keys in sorted(missing.items()) if keys},
            historical_missing_syn={sid: sorted(keys) for sid, keys in sorted(incomplete.items()) if keys},
            targets=targets, cross_repetition_complete=not targets,
        ),
        counts=dict(visits=len(visits), contents=len(pairs), domains=len(DOMAINS), deployments=len(PROTOCOLS),
                    approved_lineage_visits=sum(sid in corrections for sid in visits), post_archives=20),
        observation=dict(
            W_numeric_side='post', W_scope='offline index-assisted selected proxy carrier union',
            W_window='max(pre.capture_ready, post.capture_ready) to browser_quiescent',
            W_post_event_provenance='independent v3 evidence-review pins all 480 post event bytes',
            T_Z167_scope='historical common dual-side valid exclusive TCP pairs',
            T_Z167_qualified_as_post_independent=False,
            numerical_payloads_decoded=0, raw_capture_files_read=0,
        ),
    )
