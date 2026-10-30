"""Trusted filtered producer. Never materializes actual H/pre or target-U values."""
from common import *
from representation import aggregate,from_atomic,summarize,columns
from feasible_connection import validate,encode,decode
import pyarrow.dataset as ds

META=['session_id','protocol','content_id','label_id','fold','pair_id','repetition','logical_id','carrier_id']
_AGG={}
_EVENT_CHECKED=set()

def scope(r):
    return (ds.field('protocol').isin(r['sources'])&ds.field('content_id').isin(r['train_contents'])) | ((ds.field('protocol')==r['target'])&ds.field('content_id').isin(r['C_contents']))

def side_frame(raw,side):
    d=raw[META].copy(); d[ATOMIC]=raw[[side+'_'+f for f in ATOMIC]].to_numpy()
    d['visit_token']=d.session_id.map(lambda v:token('pq1-'+side+':',v))
    d['visit_id']=d.session_id.map(lambda v:token('business-query-v1:',v))
    return d

def summaries(d):
    rows=[]
    for sid,g in d.groupby('session_id',sort=True):
        key=(g.visit_token.iloc[0],sid)
        if key not in _AGG: _AGG[key]=aggregate(g)
        rows.append(_AGG[key])
    return pd.concat(rows,ignore_index=True)

def build(r):
    marker=rolepath(r)/'complete.json'
    require(not marker.exists(),'Preparation endpoint already exists')
    raw=ds.dataset(NATIVE).to_table(columns=META+[s+'_'+f for s in ['pre','post'] for f in ATOMIC],filter=scope(r)).to_pandas()
    require(not raw.content_id.isin(r['validation_contents']).any(),'H values in train package')
    require(not ((raw.protocol==r['target'])&raw.content_id.isin(r['U_contents'])).any(),'Target U numeric access')
    require(raw.session_id.nunique()==352,'Expected 352 training visits')
    READS.append(dict(path=rel(NATIVE),sha256=contract()['fixed'][rel(NATIVE)],purpose='trusted-filter-before-numeric-select',role_id=r['id'],rows=len(raw),H_rows=0,U_rows=0))
    errors={}; relations=[]; sides={}
    for side in ['pre','post']:
        d=side_frame(raw,side); a=tensor(d[ATOMIC]); validate(a)
        back,audit=decode(encode(a)); require(torch.equal(back,a),'Native codec exact roundtrip failed')
        relations.append({'side':side,'connections':len(d),'roundtrip_exact':True,**audit}); sides[side]=d
    events=[] # PQ1 frozen event-subsequence evidence is verified by the PQ2 contract; no rescan.
    pre,post=sides['pre'],sides['post']
    sourcepost=summaries(post[post.protocol.isin(r['sources'])]).sort_values(['protocol','visit_token']).reset_index(drop=True)
    sourcepre=summaries(pre[pre.protocol.isin(r['sources'])]).sort_values(['protocol','visit_token']).reset_index(drop=True)
    cp=summaries(post[post.protocol==r['target']]).sort_values('visit_token').reset_index(drop=True)
    for name,new in [('source-pre',sourcepre),('source-post',sourcepost),('C-post',cp)]:
        p=HISTORICAL/'packages'/r['id']/(name+'.parquet'); checked(p,contract()['fixed'][rel(p)],'H96-allowed-training-replay')
        old=pd.read_parquet(p); keys=['protocol','content_id','label_id',*HIST]
        error=float(abs(new.sort_values(keys)[HIST].to_numpy()-old.sort_values(keys)[HIST].to_numpy()).max())
        require(error<=1e-14,'H96 anonymous multiset replay failed'); errors[name]=error
        oldpq=OLD/'packages'/r['id']/(name+'.parquet'); checked(oldpq,contract()['fixed'][rel(oldpq)],'PQ1-permitted-summary-replay')
        prev=pd.read_parquet(oldpq).set_index('visit_token').loc[new.visit_token]
        require(np.max(np.abs(new[columns('Z167-ALL')[:107]].to_numpy()-prev[['H107_x'+str(i).zfill(3) for i in range(107)]].to_numpy()))<=1e-14,'H107 replay')
        require(np.max(np.abs(new[columns('Z167-ALL')[107:]].to_numpy()-prev[['Q71-E_x'+str(i).zfill(3) for i in range(60)]].to_numpy()))<=1e-14,'Unconditional Q60 replay')
        store(r,name,new)
    require(len(sourcepost)==len(sourcepre)==288 and len(cp)==64,'Resource visit coverage')
    for inner,contents in enumerate(r['inner_validation_contents']):
        q=sourcepost[sourcepost.content_id.isin(contents)].reset_index(drop=True)
        require(len(q)==72,'Inner source query coverage'); store(r,f'inner-query-{inner}',q)
    sf=pre[pre.protocol.isin(r['sources'])][['visit_token','protocol','content_id','label_id',*ATOMIC]].copy()
    sf=sf.sample(frac=1,random_state=19103).reset_index(drop=True); store(r,'source-pre-flow',sf)
    # No source-post flow package exported. Source membership correspondence remains trusted-only.
    cpre=pre[pre.protocol==r['target']]; cpost=post[post.protocol==r['target']]
    paired=cpre[['pair_id','content_id','visit_token',*ATOMIC]].merge(cpost[['pair_id',*ATOMIC]],on='pair_id',suffixes=('_pre','_post'),validate='one_to_one')
    pair=pd.DataFrame({'content_token':paired.content_id.map(lambda x:token('pq-content:',x)),
                       'local_visit':paired.visit_token.map(lambda x:token('pq-pair-visit:',x))})
    for side in ['pre','post']:
        for f in ATOMIC: pair[side+'_'+f]=paired[f+'_'+side].to_numpy()
    store(r,'C-paired',pair)
    dq=pd.DataFrame({'query_key':np.arange(len(pair)), 'content_token':pair.content_token,'local_visit':pair.local_visit})
    dq[ATOMIC]=pair[['pre_'+f for f in ATOMIC]].to_numpy(); store(r,'C-diagnostic-query',dq)
    dt=dq[['query_key','content_token','local_visit']].copy(); dt[ATOMIC]=pair[['post_'+f for f in ATOMIC]].to_numpy()
    store(r,'C-diagnostic-truth',dt)
    for side,frame,seed in [('pre',cpre,19103),('post',cpost,19209)]:
        g=frame[['content_id','visit_token',*ATOMIC]].rename(columns={'content_id':'content_token','visit_token':'local_visit'})
        g.content_token=g.content_token.map(lambda x:token('pq-content:',x))
        # IDs are side-local, independently salted. No paired order or cross-side visit mapping.
        g=g.sample(frac=1,random_state=seed).reset_index(drop=True); store(r,'C-group-'+side,g)
    for nm in ['C-paired','C-group-pre','C-group-post','source-pre-flow']:
        op=OLD/'packages'/r['id']/(nm+'.parquet'); checked(op,contract()['fixed'][rel(op)],'PQ1-exact-mapper-input-replay')
        pd.testing.assert_frame_equal(pd.read_parquet(op),pd.read_parquet(rolepath(r)/(nm+'.parquet')),check_exact=True)
    result=dict(role_id=r['id'],pairs=len(raw),source_visits=288,C_visits=64,H_numeric_rows=0,U_numeric_rows=0,
                H96_errors=errors,relations=relations,event_visits_checked=len(events),raw_capture_reads=0)
    write(rolepath(r)/'native-audit.json',result); write(marker,dict(passed=True,audit_sha256=sha(rolepath(r)/'native-audit.json')))
    return result,events

def run():
    with stage('P0_P2_prepare'):
        c=contract(); checked(NATIVE,c['fixed'][rel(NATIVE)],'native-seal'); rows=[]; events=[]
        for i,r in enumerate(c['roles']):
            guard()
            result,ev=build(r); rows.append(result); events.extend(ev)
            progress('training_packages',roles=i+1,total=60,distinct_event_sessions=len(_EVENT_CHECKED))
        write(OUT/'audits/native-relations.json',dict(passed=True,roles=rows,all_role_scopes_filtered=True,H_pre_values_read=False))
        write(OUT/'audits/event-subsequence.json',dict(passed=True,sessions=events,distinct_sessions=len(_EVENT_CHECKED),purpose='Inherited sealed PQ1 structural evidence; no new event scans'))
        write(OUT/'audits/codec-roundtrip.json',dict(passed=True,roles=60,all_active_integer_values_exact=True))

if __name__=='__main__': run()
