"""Synthetic donor, member and side-capability checks for Stage2."""

from unittest.mock import patch

from . import common as c, data


def _fixture():
    visits = []
    for content in ('target-A', 'target-B'):
        for repeat in range(1, 5):
            visits.append(dict(session_id=f'{content}-repeat{repeat}', content_id=content,
                               domain='synthetic.test', repetition=repeat, protocol='shadowsocks'))
    by_id = {row['session_id']: row for row in visits}
    scope = dict(id='synthetic', classes=['target-A', 'target-B'], label='url', inner_repeats=[2, 3, 4],
                 train=[r['session_id'] for r in visits if r['repetition'] != 1],
                 test=[r['session_id'] for r in visits if r['repetition'] == 1])
    return dict(passed=True, by_id=by_id, scopes={'synthetic': scope})


def _rejected(operation):
    try:
        operation()
    except RuntimeError:
        return True
    return False


def engineering():
    import torch

    book = _fixture()
    reader = data.Reader(book)
    scope, rows, validation = reader._rows('synthetic', 2)
    c.require({r['repetition'] for r in rows} == {3, 4}
              and {r['repetition'] for r in validation} == {2}, 'legal inner repeat projection')
    order = data.donor_order(rows)
    c.require(order == [1, 0, 3, 2] and all(
        rows[i]['content_id'] == rows[j]['content_id'] and rows[i]['protocol'] == rows[j]['protocol']
        and rows[i]['repetition'] != rows[j]['repetition'] for i, j in enumerate(order)),
        'inner two-repeat donor is an identity-free same-content permutation')
    c.require(_rejected(lambda: reader._rows('synthetic', 1)), 'outer test repeat cannot become validation')
    c.require(_rejected(lambda: data.donor_order(rows[:1])), 'single-repeat donor must fail')
    with patch.object(reader, '_read_side', side_effect=AssertionError('unauthorized numeric source open')) as read:
        c.require(_rejected(lambda: reader.prepare('synthetic', 2, require_pre=True, arm='Post-SUP'))
                  and not read.called, 'Post-SUP has no pre numeric capability')
        c.require(_rejected(lambda: reader.prepare('synthetic', 2, require_pre=True, arm='Post-PT'))
                  and not read.called, 'Post-PT has no pre numeric capability')
    with patch.object(data.Path, 'read_bytes', side_effect=AssertionError('unauthorized file open')) as raw:
        c.require(_rejected(lambda: reader._read_side(validation, 'pre', scope, 2, 'train', 'ProxyTracer-P'))
                  and not raw.called, 'inner validation pre must fail before source open')
        held = [book['by_id'][sid] for sid in scope['test']]
        c.require(_rejected(lambda: reader._read_side(held, 'post', scope, 2, 'validation', 'ProxyTracer-P'))
                  and not raw.called, 'outer test post remains closed during preparation')

    def synthetic_read(rows, side, scope, inner_repeat, purpose, arm):
        return [[float(i+1), 2., 3., 4., 5., 6.] for i in range(len(rows))]

    with patch.object(reader, '_read_side', side_effect=synthetic_read):
        value = reader.prepare('synthetic', 2, require_pre=True, arm='ProxyTracer-P')
        c.require(value['x_post'].shape == value['pre'].shape == (4, 6)
                  and value['val_post'].shape == (2, 6)
                  and value['x_post'].is_cuda and value['x_post'].dtype == torch.float64
                  and torch.equal(value['donor_index'], torch.tensor(order, device='cuda:0'))
                  and abs(float(value['mass'].sum())-1.) < 1e-12
                  and abs(float(value['pretrain_mass'].sum())-1.) < 1e-12
                  and set(value['train_ids']).isdisjoint(value['val_ids']),
                  'synthetic prepared raw CUDA fields, donor and mass')
    return dict(passed=True, synthetic_only=True, source_files_opened=0,
                donor_bijection=True, post_arms_pre_denied=True,
                outer_test_post_denied=True, inner_validation_pre_denied=True,
                prepared_dtype='CUDA float64')
