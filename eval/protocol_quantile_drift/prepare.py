"""Trusted filtered producer. Never materializes actual H/pre or target-U values."""
from common import *
from representation import aggregate,from_atomic,summarize
from feasible_connection import validate,encode,decode
import pyarrow.dataset as ds

META=['session_id','protocol','content_id','label_id','fold','pair_id','repetition','logical_id','carrier_id']
_AGG={}
_EVENT_CHECKED=set()

def scope(r):
    return (ds.field('protocol').isin(r['sources'])&ds.field('content_id').isin(r['train_contents'])) | ((ds.field('protocol')==r['target'])&ds.field('content_id').isin(r['C_contents']))

def event_check(raw):
    """Check positive-newbyte packet keys against corresponding positive payload keys."""
    extract=ROOT/'outputs/extend-calibration-20260930/run-01/extraction-03/sessions'
    reports=[]
    for sid,g in raw.groupby('session_id',sort=True):
        if sid in _EVENT_CHECKED: continue
        root=extract/sid; p=root/'T-newbyte-events.parquet'
        events=pd.read_parquet(p); READS.append(dict(path=rel(p),purpose='trusted-training-event-subsequence',sha256=sha(p)))
        for side in ['pre','post']:
            p=root/(side+'-W-events.parquet'); w=pd.read_parquet(p)
            READS.append(dict(path=rel(p),purpose='trusted-training-event-subsequence',sha256=sha(p)))
            keys=['timestamp_ns','raw_packet_ordinal','direction']
            for _,row in g.iterrows():
                ident=row.logical_id if side=='pre' else row.carrier_id
                t=events[(events.side==side)&(events.logical_id==row.logical_id)]
                a=w[w.entity_id==ident]
                require(len(t)>0 and len(a)>0,'Subsequence cache missing')
                tk=pd.MultiIndex.from_frame(t[keys]); wk=pd.MultiIndex.from_frame(a[keys])
                require(tk.isin(wk).all(),'Newbyte event is not a positive packet subsequence')
                require(not tk.duplicated().any(),'Multiple newbyte events per packet changes E definition')
        _EVENT_CHECKED.add(sid); reports.append({'session_token':token('pq-event:',sid),'passed':True})
    return reports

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
    events=event_check(raw)
    pre,post=sides['pre'],sides['post']
    sourcepost=summaries(post[post.protocol.isin(r['sources'])]).sort_values(['protocol','visit_token']).reset_index(drop=True)
    sourcepre=summaries(pre[pre.protocol.isin(r['sources'])]).sort_values(['protocol','visit_token']).reset_index(drop=True)
    cp=summaries(post[post.protocol==r['target']]).sort_values('visit_token').reset_index(drop=True)
    for name,new in [('source-pre',sourcepre),('source-post',sourcepost),('C-post',cp)]:
        p=HISTORICAL/'packages'/r['id']/(name+'.parquet'); checked(p,contract()['fixed'][rel(p)],'H96-allowed-training-replay')
        old=pd.read_parquet(p); keys=['protocol','content_id','label_id',*HIST]
        error=float(abs(new.sort_values(keys)[HIST].to_numpy()-old.sort_values(keys)[HIST].to_numpy()).max())
        require(error<=1e-14,'H96 anonymous multiset replay failed'); errors[name]=error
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
    for side,frame,seed in [('pre',cpre,19103),('post',cpost,19209)]:
        g=frame[['content_id','visit_token',*ATOMIC]].rename(columns={'content_id':'content_token','visit_token':'local_visit'})
        g.content_token=g.content_token.map(lambda x:token('pq-content:',x))
        # IDs are side-local, independently salted. No paired order or cross-side visit mapping.
        g=g.sample(frac=1,random_state=seed).reset_index(drop=True); store(r,'C-group-'+side,g)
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
        write(OUT/'audits/event-subsequence.json',dict(passed=True,sessions=events,distinct_sessions=len(_EVENT_CHECKED),purpose='training-scope structural qualification; not learning input'))
        write(OUT/'audits/codec-roundtrip.json',dict(passed=True,roles=60,all_active_integer_values_exact=True))

if __name__=='__main__': run()
