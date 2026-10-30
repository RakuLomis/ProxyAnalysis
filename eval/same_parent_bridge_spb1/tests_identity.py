"""Artificial source identities only; no filesystem/native/numerical I/O."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

try:
    from . import source_parent_bridge as bridge_module
except ImportError:
    import source_parent_bridge as bridge_module


def fixture():
    labels = bridge_module.LABELS
    contents = {j: ['synthetic-content-%d-%d' % (j, k) for k in range(3)] for j in range(6)}
    missing = [2, 4]
    task = dict(id='source/SPB1-identity-synthetic', kind='source', sources=['synthetic-source-a', 'synthetic-source-b'],
        train_contents=[c for values in contents.values() for c in values],
        C_contents=[c for j, values in contents.items() if j not in missing for c in values],
        U_contents=[c for j, values in contents.items() if j in missing for c in values],
        validation_contents=['synthetic-query-%d' % j for j in range(6)],
        missing=missing, target='synthetic-pseudo-target', query_deployment='synthetic-pseudo-target',
        excluded_deployment='synthetic-actual-target', outer=0)
    post=[]; native=[]; parents=[]
    for proto in task['sources']:
        for label, values in contents.items():
            for content in values:
                for repetition in range(1, 5):
                    sid='%s|%s|%d' % (proto, content, repetition)
                    pre=bridge_module.legacy_token('pq1-pre:', sid)
                    post.append(dict(visit_token=bridge_module.legacy_token('pq1-post:',sid), protocol=proto,
                                     content_id=content, label_id=labels[label]))
                    if label in missing:
                        # Two duplicate metadata rows represent two logical flows,
                        # not two different source visits or two repetitions.
                        record=dict(session_id=sid, protocol=proto, content_id=content,
                                    label_id=labels[label], repetition=repetition)
                        native.extend([record, dict(record)])
                        parents.append((pre, proto, content, label))
    post=pd.DataFrame(post).sort_values(['protocol','visit_token']).reset_index(drop=True)
    def members(reverse):
        result=[dict(row_index=i,slot_type='real-C',class_id=0) for i in range(48)]
        for parent,proto,content,label in sorted(parents, reverse=reverse):
            for view in range(8):
                result.append(dict(row_index=len(result),slot_type='generated-source-U',
                    source_task_id=task['id'],parent_token=parent,visit_token=parent,
                    source_deployment=proto,protocol=proto,content_id=content,
                    label_id=labels[label],class_id=label,view=view))
        # Physical row_index survives a shuffled metadata transmission order.
        return pd.DataFrame(result).sample(frac=1,random_state=19 if reverse else 23).reset_index(drop=True)
    return task,post,members(False),members(True),pd.DataFrame(native)


def run():
    task,post,p,g,native=fixture()
    descriptor=dict(path='synthetic-native-metadata-only.parquet',sha256='a'*64)
    calls=[]
    def reader(**kw):
        calls.append(kw)
        if kw['columns'] != bridge_module.METADATA_COLUMNS:
            raise RuntimeError('synthetic projection selected extra columns')
        return native.copy()
    result,audit=bridge_module.build(task,post,p,g,descriptor,reader)
    if len(result)!=48 or not audit['passed'] or len(calls)!=1:
        raise RuntimeError('SPB1 synthetic positive identity acceptance failed')
    if bridge_module.legacy_token('pq1-pre:','known')!=hashlib.sha256(b'pq1-pre:known').hexdigest():
        raise RuntimeError('SPB1 synthetic exact inherited salt failed')
    # Physical P and G orders differ, but every stored view map follows view0..7.
    if not any(a!=b for a,b in zip(result.p_view_rows,result.g_view_rows)):
        raise RuntimeError('synthetic did not exercise independent P/G ordering')
    for _,block in result.groupby(['source_deployment','content_id']):
        by_rep=block.set_index('repetition').rr_row_index.to_dict()
        for row in block.to_dict('records'):
            if row['rep_donor_rr_row_index']!=by_rep[row['repetition']%4+1]:
                raise RuntimeError('SPB1 synthetic fixed REP cycle mismatch')
    rejected=[]
    def check(name,tt=task,pp=post,pm=p,gm=g,nm=native):
        try:
            bridge_module.validate_metadata_bridge(tt,pp,pm,gm,nm)
        except RuntimeError:
            rejected.append(name)
        else:
            raise RuntimeError('SPB1 synthetic unexpectedly accepted '+name)
    check('source_post_order_changed',pp=post.iloc[::-1].reset_index(drop=True))
    changed=post.copy();changed.loc[0,'visit_token']=post.loc[1,'visit_token']
    check('duplicate_post_identity',pp=changed)
    changed=p.copy();ix=changed.index[changed.row_index.ge(48)][0]
    bad_parent=changed.loc[ix,'parent_token'];take=changed.parent_token.eq(bad_parent)
    changed.loc[take,'parent_token']=hashlib.sha256(('wrong-salt:'+bad_parent).encode()).hexdigest()
    changed.loc[take,'visit_token']=changed.loc[take,'parent_token']
    check('wrong_legacy_salt',pm=changed)
    changed=p[p.row_index.ne(48)].copy()
    check('missing_generated_view',pm=changed)
    changed=g.copy();ix=changed.index[changed.row_index.ge(48)][0]
    changed.loc[ix,'class_id']=1
    check('wrong_G_parent_label',gm=changed)
    changed=p.copy();ix=changed.index[changed.row_index.ge(48)][0]
    changed.loc[ix,'row_index']=49
    check('duplicate_generated_row_index',pm=changed)
    changed=native.copy();changed.loc[0,'protocol']=task['query_deployment']
    check('target_protocol_metadata_denied',nm=changed)
    changed=native.copy();changed.loc[0,'content_id']=task['validation_contents'][0]
    check('query_content_metadata_denied',nm=changed)
    changed=native.copy();changed.loc[0,'session_id']='synthetic-conflicting-session'
    check('unmatched_source_session',nm=changed)
    changed=native.copy();changed.loc[0,'repetition']=0
    check('invalid_repetition',nm=changed)
    changed=native.copy();changed.loc[0,'label_id']=bridge_module.LABELS[0]
    check('conflicting_native_session_metadata',nm=changed)
    changed=native.copy();changed['post_U_up']=0
    check('post_numerical_column_denied',nm=changed)
    changed=post.copy();changed['Z167-POS_x000']=0.
    check('new_source_post_numeric_read_denied',pp=changed)
    try:
        bridge_module.build(task,post,p,g,descriptor,None)
    except RuntimeError:
        rejected.append('unchecked_native_reader_denied')
    else:
        raise RuntimeError('SPB1 synthetic unchecked reader accepted')
    # Distinct native metadata row orders and duplicate logical-flow rows must
    # not change an already certified parent correspondence.
    reordered,_=bridge_module.validate_metadata_bridge(task,post,p,g,
        native.sample(frac=1,random_state=31).reset_index(drop=True))
    pd.testing.assert_frame_equal(result,reordered,check_exact=True)
    return dict(passed=True,version='SPB1-identity-synthetic-v1',parents=48,
        generated_views_per_kind=384,RR_indices=[48,95],independent_P_G_order=True,
        fixed_REP_cycle=True,rejected_cases=rejected,real_metadata_reads=0,
        real_numerical_reads=0,new_fits=0,query_reads=0,raw_session_ids_exported=False)


if __name__=='__main__':
    import json
    print(json.dumps(run(),ensure_ascii=False,sort_keys=True))
