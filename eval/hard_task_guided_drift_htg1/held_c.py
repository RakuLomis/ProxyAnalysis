"""Narrow META C3 post projection for HTG1 splits with no historical forecast."""

from eval.paired_conditional_spectral_transport_pcst1 import common as c


def read_source_c3(reader, role, spec, pre_frame, barrier):
    import pyarrow.dataset as ds

    from eval.paired_conditional_spectral_transport_pcst1 import post_features as pf
    from eval.pseudo_target_rotation_ptv1.training_reader import token

    reader._scope(role)
    held, train = set(spec['held']), set(spec['train'])
    c.require(len(held) == 3 and len(train) == 9 and not train & held
              and held | train == set(role['C_contents']) and not held & set(role['validation_contents']),
              'HTG1 fixed C-only disjoint source holdout')
    path = c.ROOT/c.canonical(barrier['path'])
    c.require(path.is_relative_to(c.OUT), 'HTG1 own physical forecast barrier')
    seal = c.auth_json(path, barrier['sha256'], 'HTG1 physical hard outputs committed')
    proof = c.bound(seal, path.with_name('physical-forecast.json'), 'HTG1 exact pre-truth forecast proof')
    c.require(seal['passed'] and proof['passed'] and seal['role_id'] == proof['role_id'] == role['id']
              and not seal['truth_decoded'] and not proof['truth_decoded']
              and set(proof['split']['held']) == held and set(proof['split']['train']) == train,
              'HTG1 same approved physical scope and label-free forecast')
    c.verify_receipt(path)
    native = reader._reader
    chosen = native._contents(role, 'C-paired', spec['held'])
    part, = native._parts(role, 'C-paired')
    producer, item = native._part_policy(role, 'C-paired', part)
    cols = ['content_token', 'local_visit', *('post_'+col for col in pf.ATOMIC)]
    md = c.auth_json(c.ROOT/c.canonical(item['metadata_path']), item['metadata_sha256'],
                     'HTG1 exact legal C3 paired producer metadata')
    c.require(md['role_id'] == producer['id'] and md['sha256'] == item['sha256']
              and set(cols) <= set(md['columns']) and set(chosen) == held,
              'HTG1 held C3 post-only projection')
    data = c.checked(c.ROOT/c.canonical(item['path']), item['sha256'], 'HTG1 authorized held C3 post package')
    predicate = native._predicate('C-paired', None, chosen)
    frame = ds.dataset(str(data), format='parquet').to_table(columns=cols, filter=predicate).to_pandas()
    c.guard()
    c.require(len(frame) == len(pre_frame) and frame[['content_token', 'local_visit']].equals(
              pre_frame[['content_token', 'local_visit']]) and frame.local_visit.nunique() == 12
              and frame.groupby('content_token').local_visit.nunique().eq(4).all()
              and set(frame.content_token) == {token(x) for x in chosen} and not frame.isna().any().any(),
              'HTG1 held C3 visit coverage and forecast order')
    frame.columns = ['content_token', 'local_visit', *pf.ATOMIC]
    c.event(operation='HTG1_source_C3_post', role_id=role['id'], held_contents=chosen, columns=cols,
            rows=len(frame), path=item['path'], barrier=barrier, filtered_before_numeric_materialization=True,
            actual_H_reads=0, query_pre_reads=0, target_U_training_numeric_reads=0)
    return frame
