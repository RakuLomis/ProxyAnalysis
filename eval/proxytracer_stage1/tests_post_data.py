"""Synthetic coverage of W6 ordering and physically one-sided access."""

from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

import pyarrow as pa
import pyarrow.parquet as pq

from . import post_data


def fixture():
    return pa.table(dict(timestamp_ns=[15, 11, 10, 11, 14, 11],
                         raw_packet_ordinal=[16, 9, 3, 10, 15, 8],
                         direction=[-1, 1, 1, -1, 1, -1],
                         payload_bytes=[4, 7, 1, 2, 3, 0]))


class PostDataTest(unittest.TestCase):
    def test_counts_use_packet_ordinal_and_skip_empty(self):
        self.assertEqual(post_data.replay(fixture(), 10, 16), (11, 6, 3, 2, 2, 2))

    def test_window_and_direction_refused(self):
        events = fixture()
        with self.assertRaisesRegex(ValueError, 'outside'):
            post_data.replay(events, 11, 16)
        invalid = events.set_column(2, 'direction', pa.array([0, 1, 1, -1, 1, -1]))
        with self.assertRaisesRegex(ValueError, 'direction'):
            post_data.replay(invalid, 10, 16)

    def test_sealed_post_read_only(self):
        sid = '1a2b3c4d-1234-5678-8765-123456789abc'
        relative = post_data.EVENT_ROOT / sid / 'post-W-events.parquet'
        buffer = pa.BufferOutputStream()
        pq.write_table(fixture().append_column('entity_id', pa.array(['entity']*6)), buffer)
        payload = buffer.getvalue().to_pybytes()
        with patch.object(Path, 'read_bytes', autospec=True, return_value=payload) as read:
            row = dict(session_id=sid, start_ns=10, end_ns=16,
                       post_events=dict(path=relative.as_posix(), rows=6,
                                        sha256=sha256(payload).hexdigest()))
            values, audit = post_data.features([row])
            self.assertEqual(values[sid], (11, 6, 3, 2, 2, 2))
            self.assertEqual(audit['pre_numeric_reads'], 0)
            self.assertEqual(audit['post_files'], 1)
            read.assert_called_once_with(post_data._path(row))
            with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                post_data.features([dict(row, post_events=dict(row['post_events'], sha256='0'*64))])
            read.reset_mock()
            with self.assertRaisesRegex(ValueError, 'only the registered physical post'):
                post_data.features([dict(row, post_events=dict(
                    row['post_events'], path=relative.with_name('pre-W-events.parquet').as_posix()))])
            read.assert_not_called()
