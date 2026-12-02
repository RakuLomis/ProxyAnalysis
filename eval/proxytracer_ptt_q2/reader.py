"""Role-checked Q2 raw packet bridges; pre is training-only, never query input.

Historical roots are existing sealed metadata, not hashes discovered by a new
directory scan.  The index contains certificates only.  Numerical packages are
opened only after the current role/side/split capability has been checked.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
import os
from pathlib import Path

from eval.proxytracer_ptt_full import cache, common as c
from eval.proxytracer_ptt_full.schedules import require_read
from eval.proxytracer_ptt_full.visit_data import Reader
from .runtime import ROOT, OUT

Q1 = ROOT/'outputs/proxytracer-ptt-full/q1/run-01'
OLD = ROOT/'outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1'
Q1_CLOSE_SHA = '4a75efb530e634c7a9b3d1dced15b31744c8d8a531a7472f85f22693cec08ded'
Q1_ANALYSIS_SHA = 'a8d9da79a8a9aa1655eb9c44ee598a445d60ceb4d75bb272a3f7ed4a43c596c6'
OLD_CLOSE_SHA = '882a3d1c4b55538748729ab20c63b75e9af17a99a8b1ee375f24083eb4a04031'
SCOPES = frozenset(('S1-DOM-vless-1', 'S1-URL-vless-1'))
_INDEX = None


def _canonical(reference):
    c.require(isinstance(reference, dict) and set(reference) == {'path', 'sha256'},
              'Q2 canonical metadata artifact reference')
    raw = reference['path'].replace('\\', '/')
    relative = Path(raw)
    c.require(not relative.is_absolute() and '..' not in relative.parts and ':' not in raw,
              'Q2 workspace-relative artifact reference')
    return dict(path=raw, sha256=reference['sha256'])


def _read_ref(reference):
    reference = _canonical(reference)
    return c.read(ROOT/reference['path'], reference['sha256'])


def historical_cache_index():
    """Q1 sealed post audit + old pooled Full-P/i2 pre certificate roster.

    The Q1 post audit was already produced and sealed before Q2 was requested.
    It includes byte references for all 120 post certificates.  The 90 training
    references are also cross-checked against Q1's production fit identity.
    No numerical selected packets, raw field tensor or model is loaded here.
    """
    global _INDEX
    if _INDEX is not None:
        return _INDEX
    close_ref = dict(path=(Q1/'closeout/complete.json').relative_to(ROOT).as_posix(), sha256=Q1_CLOSE_SHA)
    closed = _read_ref(close_ref)
    c.require(closed.get('passed') is True and closed['status'] == 'complete', 'completed Q1 source')
    analysis_ref = dict(path=(Q1/'analysis-20261113/analysis-complete.json').relative_to(ROOT).as_posix(),
                        sha256=Q1_ANALYSIS_SHA)
    analysis = _read_ref(analysis_ref)
    c.require(analysis['source'] == close_ref and analysis['original_sealed_references_unchanged'] is True,
              'Q1 post audit follows unchanged sealed Q1 completion')
    input_ref = next(v for v in analysis['artifacts'] if v['path'].endswith('/input-audit.json'))
    audit = _read_ref(input_ref)
    c.require(audit['parents'] == 120 and audit['train_parents'] == 90 and audit['test_parents'] == 30,
              'exact existing Q1 post audit roster')
    dom_ref = closed['modules']['DOM']['complete']
    dom = _read_ref(dom_ref)
    final = _read_ref(dom['final_model'])
    raw = final['identity_context']['raw_cache_refs']
    result = {}
    for observed_ref in audit['cache_certificates']:
        ref = _canonical(observed_ref)
        certificate = _read_ref(ref)
        sid = certificate['session_id']
        c.require(certificate['side'] == 'post' and certificate.get('passed') is True,
                  'quality-qualified historical Q1 post certificate')
        c.require(ROOT/ref['path'] == Q1/'cache'/sid/'post/complete.json', 'canonical Q1 post owner')
        c.require((sid, 'post') not in result, 'unique Q1 post certificate owner')
        key = sid+'.post.complete'
        if key in raw:
            c.require(_canonical(raw[key]) == ref and
                      raw[sid+'.post.selected'] == certificate['files']['selected'] and
                      raw[sid+'.post.summary'] == certificate['files']['summary'],
                      'Q1 training post also matches independently sealed final fit identity')
        else:
            c.require(sid not in final['train_ids'], 'Q1 test post not a historical training member')
        result[sid, 'post'] = dict(certificate=certificate, complete_ref=ref,
            authority=dict(kind='Q1_completed_post_audit', root=close_ref, audit_seal=analysis_ref,
                           audit=input_ref, module=dom_ref, complete=ref))
    c.require(len(result) == 120 and len([k for k in raw if k.endswith('.post.complete')]) == 90,
              '120 Q1 post caches, 90 independently locked training posts')

    old_ref = dict(path=(OLD/'engineering/partial-closeout-r1.json').relative_to(ROOT).as_posix(),
                   sha256=OLD_CLOSE_SHA)
    old = _read_ref(old_ref)
    roles_ref = old['files']['roles-complete.json']
    roles = _read_ref(roles_ref)
    c.require(roles.get('passed') is True, 'completed historical engineering certificate owner')
    owner = next(v for v in roles['results'] if v['scope'] == 'S2-DOM-pooled-1' and v['arm'] == 'Full-P')
    endpoint = _read_ref(owner['complete'])
    identity = endpoint['identity_context']
    c.require(identity['arm'] == 'Full-P' and identity['inner_repeat'] == 2,
              'historical pre authority is exact pooled Full-P/i2 only')
    pre_count = 0
    for key, ref in identity['raw_cache_refs'].items():
        if not key.endswith('.pre.complete'):
            continue
        sid = key[:-len('.pre.complete')]
        certificate = _read_ref(ref)
        c.require(certificate.get('passed') is True and certificate['side'] == 'pre' and
                  certificate['session_id'] == sid and sid in identity['train_ids'],
                  'historical pre cache is a qualified exact training side')
        c.require(certificate['files']['selected'] == identity['raw_cache_refs'][sid+'.pre.selected'] and
                  certificate['files']['summary'] == identity['raw_cache_refs'][sid+'.pre.summary'],
                  'pre numerical references locked by historical fit metadata')
        result[sid, 'pre'] = dict(certificate=certificate, complete_ref=_canonical(ref),
            authority=dict(kind='historical_locked_training_pre', root=old_ref, roles=roles_ref,
                           owner=owner['complete'], complete=ref))
        pre_count += 1
    c.require(pre_count == 240, 'exact four-deployment, two-repeat historical training-pre roster')
    _INDEX = result
    return result


def _compatibility():
    from eval.proxytracer_ptt_full import extract_fields_v2, extract_fields, tls_stream, packet_sampler, contract, tcp_control
    return dict(contract=c.digest(contract.definition()), tcp_control_policy='zero_window_probe_v1',
        source={name:c.file_hash(module.__file__) for name, module in (
            ('extract', extract_fields_v2), ('tcp_base', extract_fields), ('tls', tls_stream),
            ('sampler', packet_sampler), ('tcp_control', tcp_control))})


def _copy_exact(source_ref, target, clock):
    clock.guard()
    reference = _canonical(source_ref)
    source = ROOT/reference['path']
    c.require(c.file_hash(source, clock.guard) == reference['sha256'], 'authenticated raw bridge source bytes')
    raw = c.fs(source).read_bytes()
    c.fs(target.parent).mkdir(parents=True, exist_ok=True)
    with c.fs(target).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    c.require(c.file_hash(target, clock.guard) == reference['sha256'], 'raw bridge exact independent byte readback')
    return c.desc(target)


class PairedReader(Reader):
    def __init__(self, book, scope_id, inner_repeat, arm, clock):
        c.require(c.OUT == OUT, 'Q2 runtime must own current raw cache destination')
        c.require(scope_id in SCOPES and arm == 'Full-P', 'Q2 exact scopes and paired arm')
        c.require(inner_repeat is None or inner_repeat in (2, 3, 4), 'Q2 registered inner/final scope')
        super().__init__(book, scope_id, inner_repeat, arm, clock)
        c.require(self.scope['deployment'] == 'vless' and self.scope['fold'] == 1, 'Q2 VLESS outer repeat one')
        self.certificates = {}
        self._compat = _compatibility()
        self._test_seal = None

    def _check(self, row, side, certificate, summary):
        c.require(certificate.get('passed') is True and certificate['side'] == side and
                  certificate['session_id'] == row['session_id'], 'quality-qualified exact current raw side')
        c.require(certificate['input'] == self.book['captures'][row['session_id']][side] and
                  certificate['window'] == [row['start_ns'], row['end_ns']], 'same capture and visit window')
        c.require(certificate['compatibility'] == self._compat, 'same extraction, sampling and scalar contract')
        cache._quality(certificate, summary)

    def _origin(self, row, side, source):
        return dict(passed=True, source=source['authority'], original_complete=source['complete_ref'],
                    original_certificate_sha256=c.digest(source['certificate']),
                    source_kind='raw_packets_only_no_old_model', session_id=row['session_id'], side=side)

    def _load_new(self, row, side, complete_path):
        certificate = c.read(complete_path)
        source = historical_cache_index().get((row['session_id'], side))
        if source is not None:
            c.require(_read_ref(source['complete_ref']) == source['certificate'], 'historical raw authority unchanged')
            c.require(_read_ref(certificate.get('origin')) == self._origin(row, side, source),
                      'same authenticated historical raw bridge')
            expected = deepcopy(source['certificate'])
            for name in ('selected', 'summary'):
                member = certificate['files'][name]
                c.require(member['sha256'] == expected['files'][name]['sha256'] and
                          ROOT/member['path'] == complete_path.parent/(name+'.json'), 'exact raw bridge paths and hashes')
                expected['files'][name] = member
            expected['origin'] = certificate['origin']
            c.require(certificate == expected, 'historical certificate changes only copied paths and origin')
        else:
            # Only repetition 2 pre was absent from the old Full-P/i2 assets.
            c.require(side == 'pre' and row['repetition'] == 2 and row['session_id'] in self.capability.train_ids,
                      'only currently legal missing training pre can have a new native certificate')
            authority = c.read(complete_path.parent/'training-cache-authority.json')
            c.require(authority.get('passed') is True and authority['certificate'] == c.desc(complete_path) and
                      authority['source'] == self.book['captures'][row['session_id']]['pre'] and
                      authority['arm'] == 'Full-P' and authority['producer_scope'] in SCOPES and
                      row['session_id'] in authority['producer_train_ids'], 'native training pre producer authorization')
            scope = next(v for v in self.book['scopes'] if v['id'] == authority['producer_scope'])
            byid = {r['session_id']:r for r in self.book['visits']}
            inner = authority['producer_inner_repeat']
            expected_ids = [sid for sid in scope['train'] if inner is None or byid[sid]['repetition'] != inner]
            c.require(inner in (None, 3, 4) and authority['producer_train_ids'] == expected_ids,
                      'native pre producer was a legal complete training role')
        for member in certificate['files'].values():
            member = _canonical(member)
            c.require(c.file_hash(ROOT/member['path'], self.clock.guard) == member['sha256'], 'qualified Q2 raw artifact')
        self._check(row, side, certificate, _read_ref(certificate['files']['summary']))
        package = _read_ref(certificate['files']['selected'])
        c.require(package['session_id'] == row['session_id'] and package['side'] == side, 'selected current-side identity')
        return package, certificate

    def _bridge(self, row, side, source, split):
        certificate = source['certificate']
        c.require(_read_ref(source['complete_ref']) == certificate, 'unchanged historically authenticated raw source')
        for member in certificate['files'].values():
            member = _canonical(member)
            c.require(c.file_hash(ROOT/member['path'], self.clock.guard) == member['sha256'], 'historical raw member')
        self._check(row, side, certificate, _read_ref(certificate['files']['summary']))
        folder = OUT/'cache'/row['session_id']/side
        c.require(not c.fs(folder/'complete.json').exists(), 'new raw bridge certificate only')
        projected = deepcopy(certificate)
        for name in ('selected', 'summary'):
            target = folder/(name+'.json')
            c.require(not c.fs(target).exists(), 'partial bridge requires explicit recovery')
            projected['files'][name] = _copy_exact(certificate['files'][name], target, self.clock)
        projected['origin'] = c.put(folder/'origin.json', self._origin(row, side, source))
        c.put(folder/'complete.json', projected)
        self.clock.event('q2_raw_bridge', scope=self.scope['id'], inner_repeat=self.inner_repeat,
                         session_id=row['session_id'], side=side, split=split, source=source['complete_ref'],
                         origin=projected['origin'])
        return self._load_new(row, side, folder/'complete.json')

    def get(self, row, side, *, split='train'):
        # This precedes EVERY hit, including shared validation/test bytes.
        require_read(self.capability, arm=self.arm, side=side, session_id=row['session_id'], split=split)
        c.require(side == 'post' or split == 'train', 'Q2 pre is solely a registered training side')
        if split == 'test':
            c.require(side == 'post' and self._test_seal is not None and self.capability.models_sealed,
                      'current Q2 role model seal before any test cache projection')
        key = row['session_id'], side
        if key in self.packages:
            return self.packages[key]
        self.clock.guard()
        folder = OUT/'cache'/row['session_id']/side
        if c.fs(folder/'complete.json').exists():
            package, certificate = self._load_new(row, side, folder/'complete.json')
            self.clock.event('q2_raw_cache_hit', session_id=row['session_id'], side=side, split=split,
                             scope=self.scope['id'], inner_repeat=self.inner_repeat)
        else:
            source = historical_cache_index().get(key)
            if source is not None:
                package, certificate = self._bridge(row, side, source, split)
            else:
                c.require(side == 'pre' and split == 'train' and row['repetition'] == 2,
                          'only registered missing repetition-two training pre may be newly extracted')
                package, certificate = cache.extract_authorized(self.book, row, side, self.capability, self.clock,
                    scope_id=self.scope['id'], inner_repeat=self.inner_repeat, split='train')
                self._check(row, side, certificate, _read_ref(certificate['files']['summary']))
                c.put(folder/'training-cache-authority.json', dict(passed=True, certificate=c.desc(folder/'complete.json'),
                    source=self.book['captures'][row['session_id']][side], arm=self.arm,
                    producer_scope=self.scope['id'], producer_inner_repeat=self.inner_repeat,
                    producer_train_ids=list(self.capability.train_ids)))
                package, certificate = self._load_new(row, side, folder/'complete.json')
        self.packages[key], self.certificates[key] = package, certificate
        return package

    def batch_rows(self, rows, side, codec, *, split, pipeline_state=None):
        if split == 'test':
            self.authorize_test(pipeline_state)
        return super().batch_rows(rows, side, codec, split=split, pipeline_state=pipeline_state)

    def authorize_test(self, pipeline_state):
        from eval.proxytracer_ptt_full.pipeline import PipelineState
        c.require(type(pipeline_state) is PipelineState, 'real current Q2 model seal object before test reads')
        allowed = pipeline_state.contract['configuration'].get('scope_ids',
                  [pipeline_state.contract['configuration'].get('scope_id')])
        c.require(self.scope['id'] in allowed, 'current Q2 model seal owns the requested role')
        self._test_seal = pipeline_state.authorize('test_post')
        self.capability = replace(self.capability, models_sealed=True)
        return self._test_seal
