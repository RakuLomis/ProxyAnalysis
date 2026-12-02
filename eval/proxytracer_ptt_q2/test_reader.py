"""Synthetic paired side/role/source checks; no PCAP, tensors or training."""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from eval.proxytracer_ptt_full import common as c
from eval.proxytracer_ptt_full.pipeline import PipelineState
from . import reader, runtime


class FakeClock:
    def __init__(self): self.events = []
    def guard(self): pass
    def event(self, operation, **fields): self.events.append(dict(operation=operation, **fields))
    def progress(self, *args, **kwargs): pass


def _reject(fn):
    try:
        fn()
    except (ValueError, RuntimeError, KeyError, TypeError):
        return True
    raise AssertionError('illegal paired side/source projection accepted')


def _book():
    visits = [dict(session_id=f'toy-c{i:02d}-r{r}', repetition=r, protocol='vless',
                   content_id=f'c{i:02d}', domain=f'd{i//6}', url=f'u{i}', start_ns=100, end_ns=200)
              for i in range(30) for r in (1, 2, 3, 4)]
    train = [r['session_id'] for r in visits if r['repetition'] != 1]
    test = [r['session_id'] for r in visits if r['repetition'] == 1]
    scopes = [dict(id=f'S1-{name}-vless-1', deployment='vless', fold=1, task=name, stage='S1',
                   train=train, test=test, inner_repeats=[2, 3, 4], label='domain' if name == 'DOM' else 'url',
                   classes=[f'd{i}' for i in range(5)] if name == 'DOM' else [f'u{i}' for i in range(30)])
              for name in ('DOM', 'URL')]
    captures = {r['session_id']:{side:dict(path='synthetic/not-opened-'+side+'.pcap', sha256='0'*64, bytes=0)
                               for side in ('pre', 'post')} for r in visits}
    return dict(visits=visits, scopes=scopes, captures=captures)


def _certificate(book, row, side, folder, compat):
    package = dict(session_id=row['session_id'], side=side, records=[
        dict(ordinal=1, timestamp_ns=110, conn_key='toy', direction=1,
             is_original_W_member=True, values={'ip.proto':6, 'ip.len':80 if side == 'pre' else 100})])
    cert = dict(passed=True, side=side, session_id=row['session_id'],
                input=book['captures'][row['session_id']][side], window=[100, 200], compatibility=compat,
                selected_packets=1, connections=1,
                files=dict(selected=c.put(folder/'selected.json', package),
                           summary=c.put(folder/'summary.json', dict(passed=True))))
    ref = c.put(folder/'complete.json', cert)
    return package, cert, ref


def run():
    home = runtime.OUT/'synthetic'/('paired-reader-'+uuid4().hex)
    cases = []
    book, clock = _book(), FakeClock()
    rows = {r['repetition']:r for r in book['visits'] if r['content_id'] == 'c00'}
    compat = dict(synthetic_contract=True)
    with patch.object(c, 'OUT', home), patch.object(reader, 'OUT', home), \
         patch.object(reader, '_compatibility', return_value=compat):
        index = {}
        for repetition, side in ((3, 'pre'), (3, 'post'), (2, 'post'), (1, 'post')):
            row = rows[repetition]
            _, cert, ref = _certificate(book, row, side, home/'source'/row['session_id']/side, compat)
            index[row['session_id'], side] = dict(certificate=cert, complete_ref=ref,
                                                 authority=dict(kind='synthetic_existing_sealed_source'))
        with patch.object(reader, 'historical_cache_index', return_value=index):
            p = reader.PairedReader(book, 'S1-DOM-vless-1', 2, 'Full-P', clock)
            for side in ('pre', 'post'):
                out = p.get(rows[3], side)
                assert out['side'] == side
                assert out['records'][0]['values']['ip.len'] == (80 if side == 'pre' else 100)
            cases.append('current_training_pre_and_post_bridge_exact_bytes')
            p2 = reader.PairedReader(book, 'S1-DOM-vless-1', 2, 'Full-P', clock)
            assert p2.get(rows[3], 'pre') == p.get(rows[3], 'pre')
            cases.append('persistent_pre_bridge_reauthenticated')
            assert _reject(lambda:p.get(rows[2], 'pre', split='validation'))
            cases.append('validation_pre_denied_even_if_cached_by_another_role')
            assert _reject(lambda:p.get(rows[1], 'pre', split='test'))
            cases.append('test_pre_denied')
            assert _reject(lambda:p.get(rows[2], 'post', split='train'))
            cases.append('validation_not_training')
            assert p.get(rows[2], 'post', split='validation')['side'] == 'post'
            cases.append('legal_validation_post_bridge')
            assert _reject(lambda:p.get(rows[1], 'post', split='test'))
            cases.append('test_post_denied_before_current_model_seal')
            p.capability = replace(p.capability, models_sealed=True)
            assert _reject(lambda:p.get(rows[1], 'post', split='test'))
            cases.append('boolean_model_seal_cannot_authorize_historical_test_cache')
            assert _reject(lambda:reader.PairedReader(book, 'S1-DOM-vless-1', 2, 'Full-SUP', clock))
            assert _reject(lambda:reader.PairedReader(book, 'S1-DOM-shadowsocks-1', 2, 'Full-P', clock))
            cases.append('wrong_arm_and_scope_denied')

            # A missing repetition-two pre is generated only by a role where
            # repetition two is training, not by an inner2 validation role.
            other = reader.PairedReader(book, 'S1-DOM-vless-1', 3, 'Full-P', clock)
            assert _reject(lambda:p.get(rows[2], 'pre'))
            cases.append('missing_pre_does_not_bypass_role_capability')
            def fake_extract(book_arg, row, side, cap, clk, **kwargs):
                assert side == 'pre' and kwargs['split'] == 'train' and row == rows[2]
                package, cert, _ = _certificate(book_arg, row, side, home/'cache'/row['session_id']/side, compat)
                return package, cert
            with patch.object(reader.cache, 'extract_authorized', side_effect=fake_extract) as extract:
                assert other.get(rows[2], 'pre')['side'] == 'pre'
                assert extract.call_count == 1
                final = reader.PairedReader(book, 'S1-URL-vless-1', None, 'Full-P', clock)
                assert final.get(rows[2], 'pre')['side'] == 'pre' and extract.call_count == 1
            cases.append('new_training_pre_producer_authority_and_cross_role_reuse')
            # A warmed package is still refused if the side is no longer part
            # of this reader's current registered training capability.
            other.capability = replace(other.capability,
                train_ids=tuple(x for x in other.capability.train_ids if x != rows[2]['session_id']))
            assert _reject(lambda:other.get(rows[2], 'pre'))
            cases.append('in_memory_pre_hit_rechecks_current_capability')

            fake_model = c.put(home/'fake-model.json', dict(synthetic=True))
            def state(name, complete):
                s = PipelineState.create(home/('pipeline-'+name), dict(scope_id=f'S1-{name}-vless-1'),
                                         {'toy':'a'*64}, ['toy'])
                if complete:
                    s.register_model('toy', 'a'*64, fake_model)
                    s.seal_models()
                return s
            dom, url = state('DOM', True), state('URL', False)
            d = reader.PairedReader(book, 'S1-DOM-vless-1', None, 'Full-P', clock)
            u = reader.PairedReader(book, 'S1-URL-vless-1', None, 'Full-P', clock)
            assert _reject(lambda:u.authorize_test(dom))
            assert _reject(lambda:u.authorize_test(url))
            cases.append('other_role_or_incomplete_model_seal_denied')
            d.authorize_test(dom)
            packet = d.get(rows[1], 'post', split='test')
            assert _reject(lambda:u.get(rows[1], 'post', split='test'))
            cases.append('shared_test_bytes_require_each_current_role_seal')
            url.register_model('toy', 'a'*64, fake_model)
            url.seal_models()
            u.authorize_test(url)
            assert u.get(rows[1], 'post', split='test') == packet
            cases.append('current_URL_seal_allows_existing_test_post_without_extraction')
            assert _reject(lambda:u.get(rows[1], 'post', split='train'))
            cases.append('test_post_cache_cannot_become_training')

            path = home/'cache'/rows[3]['session_id']/'pre/complete.json'
            broken = c.read(path)
            broken['window'] = [100, 201]
            c.put(path, broken, replace=True)
            fresh = reader.PairedReader(book, 'S1-DOM-vless-1', 2, 'Full-P', clock)
            assert _reject(lambda:fresh.get(rows[3], 'pre'))
            cases.append('bridge_certificate_tamper_denied')
            failed = dict(index[rows[3]['session_id'], 'pre']['certificate'], passed='true')
            assert _reject(lambda:fresh._check(rows[3], 'pre', failed, dict(passed=True)))
            cases.append('quality_requires_literal_true')
            assert _reject(lambda:reader._read_ref({'path':'../outside.json', 'sha256':'0'*64}))
            cases.append('path_escape_denied')
    return dict(passed=True, tests=len(cases), cases=cases, real_data_read=0,
                models_loaded=0, training_runs=0, new_inference_calls=0, root=home.relative_to(c.ROOT).as_posix())


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = run()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('x', encoding='utf-8') as stream:
            json.dump(result, stream, indent=2)
    print(json.dumps(result))
