"""Synthetic selection, matched-path and archival-replay checks for HOA1 full."""
import unittest

import pandas  # noqa: F401
import pyarrow  # noqa: F401

from eval.paired_conditional_spectral_transport_pcst1 import upstream
from . import assessment, full_upstream as full


class FullUpstreamTests(unittest.TestCase):
    def test_select_only_registered_paths(self):
        roster = [dict(scope_id=x) for x in ('pilot', 'fresh', 'other')]
        state = dict(scopes=roster, pilot_scope_ids=['pilot'])
        self.assertEqual(full._roster(state, ('fresh',), ('other', 'fresh')), ([roster[1]], {'fresh', 'other'}))
        for selected, source in ((('fresh', 'fresh'), ()), (('unknown',), ()), (('fresh',), ('pilot',))):
            with self.assertRaisesRegex(RuntimeError, 'registered T/S'):
                full._roster(state, selected, source)

    def test_archived_replay_and_anonymous_S_metric(self):
        rows = []
        for content in ('a', 'b', 'c'):
            for path in ('T', 'S'):
                for arm in assessment.ARMS:
                    metrics = dict(visit_crps_std=1. if path == 'T' else 2., conditional_cf_mse=None,
                                   joint_cf_mse=None, physical_crps_raw=None, physical_crps_std=None)
                    rows.append(dict(role_id='r', target='vless', scheme='LOBO', slot=0, content=content,
                                     path=path, arm=arm, metrics=metrics))
        frozen = [dict(row, metrics=dict(row['metrics'])) for row in rows if row['arm'] in assessment.FROZEN_ARMS]
        self.assertEqual(full._verify_scores(rows, frozen, {'T', 'S'}), 0.)
        summary = next(x for x in full._matched_summary(rows) if x['scheme'] == 'ALL')
        self.assertEqual(summary['matched_cells'], 3)
        self.assertEqual(summary['S_minus_T']['visit_crps_std'], 1.)
        self.assertIsNone(summary['S_minus_T']['physical_crps_raw'])
        frozen[0]['metrics']['visit_crps_std'] = 0.5
        with self.assertRaisesRegex(RuntimeError, 'frozen .* mismatch'):
            full._verify_scores(rows, frozen, {'T', 'S'})
        rows[-1]['metrics']['joint_cf_mse'] = 0.
        with self.assertRaisesRegex(RuntimeError, 'no paired connection score'):
            full._matched_summary(rows)

    def test_scoring_adapter_changes_only_arity_guard(self):
        source = full.c.CODE/'upstream.py'
        digest = full.c.sha(source)
        state = dict(ancestry=dict(source_files={'snapshot/upstream.py': digest}))
        scorer = full._score_adapter(state, upstream)
        self.assertEqual(scorer.__name__, upstream._score.__name__)
        self.assertEqual(scorer.__code__.co_varnames, upstream._score.__code__.co_varnames)
        state['ancestry']['source_files']['snapshot/upstream.py'] = '0'*64
        with self.assertRaisesRegex(RuntimeError, 'authenticated PCST1 source'):
            full._score_adapter(state, upstream)


if __name__ == '__main__':
    unittest.main()
