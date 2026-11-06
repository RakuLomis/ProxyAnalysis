"""Artificial metadata-only tests of the MUR1 full-six parent bridge."""
from __future__ import annotations

import copy
import numpy as np
import pandas as pd
try:
    from . import source_parent_bridge as bridge
except ImportError:
    import source_parent_bridge as bridge


def fixture(level='source'):
    source = level == 'source';nc = 3 if source else 4
    deployments = ['trojan', 'vmess'] if source else ['vless', 'trojan', 'vmess']
    contents = ['synthetic-business%d-content%d'%(label, ci) for label in range(6) for ci in range(nc)]
    missing = [2, 4]
    scope = dict(id='synthetic/'+level, level=level, kind=level, outer=0,
        target='vless' if source else 'shadowsocks', sources=deployments, missing=missing,
        train_contents=contents, validation_contents=['synthetic-held-%d'%label for label in range(6)],
        C_contents=[c for label in range(6) if label not in missing for c in contents[label*nc:(label+1)*nc]],
        U_contents=[c for label in missing for c in contents[label*nc:(label+1)*nc]])
    if source:scope.update(query_deployment='vless', excluded_deployment='shadowsocks')
    metadata=[];post=[];native=[]
    for deployment in deployments:
        for label in range(6):
            for ci in range(nc):
                content=contents[label*nc+ci]
                for repeat in (1,2,3,4):
                    session='synthetic-session/%s/%s/%d/%d/%d'%(level,deployment,label,ci,repeat)
                    metadata.append(dict(session_id=session,protocol=deployment,content_id=content,
                        label_id=bridge.LABELS[label],repetition=repeat,fold=1+(ci%4)))
                    before=bridge.token('pq1-pre:',session);after=bridge.token('pq1-post:',session)
                    post.append(dict(parent_token=after,visit_token=after,source_deployment=deployment,
                        content_id=content,class_id=label,view=-1,row_index=len(post)))
                    for view in range(8):
                        native.append(dict(parent_token=before,visit_token=before,source_deployment=deployment,
                            content_id=content,class_id=label,view=view,row_index=len(native)))
    # Deliberately unrelated physical row orders; token joins must recover them.
    rng=np.random.default_rng(2026103103)
    raw=pd.DataFrame(metadata).iloc[rng.permutation(len(metadata))].reset_index(drop=True)
    post=[post[int(i)] for i in rng.permutation(len(post))]
    p=[copy.deepcopy(native[int(i)]) for i in rng.permutation(len(native))]
    g=[copy.deepcopy(native[int(i)]) for i in rng.permutation(len(native))]
    return scope,post,p,g,raw


def run(cuda=True):
    del cuda  # This module is deliberately independent of Torch and devices.
    outcomes=[];negatives=[]
    for level in ('source','outer'):
        scope,post,p,g,raw=fixture(level)
        before=copy.deepcopy((scope,post,p,g,raw.to_dict('records')))
        rows,audit=bridge.build_bridge(scope,post,p,g,raw)
        bridge.require(audit['passed'] and len(rows)==(144 if level=='source' else 288), 'both full-six scope sizes')
        bridge.require(before==(scope,post,p,g,raw.to_dict('records')), 'all metadata inputs unchanged')
        bridge.require(all('session_id' not in row and len(row['p_view_rows'])==len(row['g_view_rows'])==8 for row in rows),
                       'session privacy and complete M8')
        rows2,audit2=bridge.build_bridge(scope,post,p,g,raw.sample(frac=1,random_state=31).reset_index(drop=True))
        bridge.require(rows2==rows, 'raw metadata order cannot affect bridge')
        duplicate=pd.concat([raw,raw.iloc[:2]],ignore_index=True)
        duplicate_rows,_=bridge.build_bridge(scope,post,p,g,duplicate)
        bridge.require(duplicate_rows==rows, 'identical source-session metadata duplicates collapse safely')
        outcomes.append(dict(level=level,parents=len(rows),native_rows=audit['native_rows_per_kind']))
    scope,post,p,g,raw=fixture('source')
    def rejected(name,args):
        try:bridge.build_bridge(*args)
        except (RuntimeError,ValueError,TypeError):negatives.append(name)
        else:raise RuntimeError('MUR1 invalid synthetic bridge accepted: '+name)
    rejected('missing-parent',(scope,post,p,g,raw.iloc[:-1]))
    bad=raw.copy();bad.loc[0,'protocol']='shadowsocks';rejected('actual-target-in-metadata',(scope,post,p,g,bad))
    bad=raw.copy();bad.loc[0,'fold']=0;rejected('held-outer-content',(scope,post,p,g,bad))
    bad=raw.copy();bad.loc[0,'repetition']=5;rejected('foreign-repeat',(scope,post,p,g,bad))
    rejected('extra-numeric-projection',(scope,post,p,g,raw.assign(Z167_POS_x000=1.)))
    bad=copy.deepcopy(p);bad[0]=copy.deepcopy(bad[1]);rejected('duplicate-native-view',(scope,post,bad,g,raw))
    bad=copy.deepcopy(g);bad[0]['parent_token']='wrong';bad[0]['visit_token']='wrong';rejected('P-G-parent-mismatch',(scope,post,p,bad,raw))
    bad=copy.deepcopy(post);bad[0]['parent_token']='wrong';bad[0]['visit_token']='wrong';rejected('wrong-token-salt',(scope,bad,p,g,raw))
    different_repeat=int(raw.iloc[0].repetition)%4+1
    bad=pd.concat([raw,raw.iloc[:1].assign(repetition=different_repeat)],ignore_index=True)
    rejected('conflicting-session',(scope,post,p,g,bad))
    bridge.require(len(negatives)==9,'all metadata negative cases')
    return dict(passed=True,synthetic=True,scopes=outcomes,negative_cases=negatives,
                torch_required=False,real_metadata_reads=0,model_loads=0,file_writes=0,new_training=0)
