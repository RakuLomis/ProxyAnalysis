"""Closed RFD1 training assets; no generator, kernel or evaluation reader.

Native P/G are the previously materialized full-six-business summaries.
Aligned U arrays retain the original STV/MGD bytes. Original row order and
five-tensor fingerprints remain independently auditable at historical corners.
"""
from __future__ import annotations
from collections import OrderedDict
from copy import deepcopy
import hashlib,json,os
from pathlib import Path

META=['visit_token','protocol','content_id','label_id']
POS=['Z167-POS_x%03d'%i for i in range(167)]
LABELS=['bing.com::search_results_view','developer.mozilla.org::document_view','github.com::repository_view',
        'wikipedia.org::article_view','youtube.com::search_results_view','youtube.com::video_playback']
_RUNTIME=None

def require(ok,message):
    if not bool(ok):raise RuntimeError('RFD1 TrainingReader: '+message)

def _rt():
    global _RUNTIME
    if _RUNTIME is None:
        import numpy as np
        import pandas as pd
        import pyarrow.dataset as ds
        import torch
        _RUNTIME=np,pd,ds,torch
    return _RUNTIME

def _fs(path):
    s=str(Path(path).absolute())
    if os.name=='nt' and not s.startswith('\\\\?\\'):
        s='\\\\?\\UNC\\'+s[2:] if s.startswith('\\\\') else '\\\\?\\'+s
    return Path(s)

def fingerprint(data,mu,scale,t=4.,shape=False):
    result=hashlib.sha256()
    for key,value in [('x',data['x']),('y',data['y']),('mass',data['mass']),('mu',mu),('scale',scale)]:
        a=value.detach().cpu().contiguous().numpy();result.update(key.encode())
        if shape:result.update(str((a.shape,str(a.dtype))).encode())
        result.update(a.tobytes())
    result.update(str(float(t)).encode());return result.hexdigest()

def _quality(data,n,normalized=True):
    np,pd,ds,torch=_rt();x,y=data['x'],data['y']
    require(x.is_cuda and x.dtype==torch.float64 and tuple(x.shape)==(n,167) and
            y.is_cuda and y.dtype==torch.long and tuple(y.shape)==(n,) and
            bool(torch.isfinite(x).all()) and bool(((y>=0)&(y<6)).all()),'finite CUDA64 x/y shape')
    if 'mass' in data:
        m=data['mass'];require(m.is_cuda and m.dtype==torch.float64 and tuple(m.shape)==(n,) and
            bool(torch.isfinite(m).all()) and bool((m>0).all()),'positive finite original mass')
        if normalized:
            require(abs(float(m.sum())-1)<1e-12 and
                float((torch.nn.functional.one_hot(y,6).to(m.dtype).T@m-1/6).abs().max())<1e-12,
                'sum mass1 and each business1/6')
    require(len(data.get('members',[]))==n,'complete audit-only row identity')

def _member(row,index,slot=None):
    label=row.get('class_id')
    if label is None:label=LABELS.index(str(row.get('label_id',row.get('business_label'))))
    parent=row.get('parent_token',row.get('visit_token'))
    require(parent is not None,'original parent token metadata')
    value=dict(row,parent_token=str(parent),source_deployment=str(row.get('source_deployment',row.get('protocol'))),
        content_id=str(row['content_id']),class_id=int(label),view=int(row.get('view',-1)),row_index=index)
    if slot is not None:value['slot_type']=slot
    return value

def _with_members(data,members):
    value=dict(data);value['members']=[_member(row,i) for i,row in enumerate(members)]
    return value

def _take(data,index):
    np,pd,ds,torch=_rt()
    ix=index if torch.is_tensor(index) else torch.tensor(index,device=data['x'].device,dtype=torch.long)
    if ix.dtype==torch.bool:ix=torch.nonzero(ix,as_tuple=False).flatten()
    ids=ix.detach().cpu().tolist()
    result={k:data[k][ix] for k in ['x','y','mass'] if k in data}
    result['members']=[_member(data['members'][int(old)],i) for i,old in enumerate(ids)]
    return result

def _lp(scope,strong,native,mu,scale):
    """Same old small arithmetic/order; source1488 is a new analogue."""
    np,pd,ds,torch=_rt();n=144 if scope['level']=='source' else 288;nc=48 if n==144 else 64
    labels=native['y'][::8];wp=torch.empty(n,device=mu.device,dtype=torch.float64)
    parents=native['members'][::8];protocols=scope['sources']
    for label in range(6):
        share=1. if label in scope['missing'] else .5
        for protocol in sorted(protocols):
            ids=[i for i,row in enumerate(parents) if row['class_id']==label and row['source_deployment']==protocol]
            require(len(ids)==(12 if n==144 else 16),'old small per-source/class parent support')
            wp[torch.tensor(ids,device=mu.device)]=share/(6*len(protocols)*len(ids)*2)
    value=dict(x=torch.cat([strong['x'][:n],strong['x'][n:2*n],native['x'],strong['x'][2*n:]]),
        y=torch.cat([strong['y'][:n],strong['y'][n:2*n],native['y'],strong['y'][2*n:]]),
        mass=torch.cat([strong['mass'][:n],.9*strong['mass'][n:2*n],(.1*wp/8).repeat_interleave(8),strong['mass'][2*n:]]),
        mu=mu,scale=scale,t=4.,members=[*strong['members'][:2*n],*native['members'],*strong['members'][2*n:]])
    value=_with_members(value,value['members']);_quality(value,1488 if n==144 else 2944)
    value['training_fingerprint']=fingerprint(value,mu,scale,4.,True)
    value['native_t_fingerprint']=fingerprint(value,mu,scale,float(scope.get('ptp_t',4.)),True)
    return value

class TrainingReader:
    """Only load_scope is public; evaluation, fitting and native routes absent."""
    def __init__(self,root,cfg,guard,log):
        require(callable(guard) and callable(log),'explicit budget and log(**kw) hooks')
        self._root=Path(root).resolve();self._guard,self._log=guard,log
        self._scopes={s['id']:deepcopy(s) for s in cfg['scopes']};self._entries=deepcopy(cfg['entries'])
        require(len(self._scopes)==len(self._entries)==180 and set(self._scopes)==set(self._entries),'closed180 training scopes')
        self._cache=OrderedDict();self._hashes={}

    def _path(self,key):
        require(isinstance(key,str) and not Path(key).is_absolute() and '..' not in Path(key).parts,'canonical training path')
        denied=('/h-pre','/h-post','/h-label','/source-query','/target-u','/predictions/','/scored/','/kernels/','/kernel/','paired-flow-features')
        require(not any(k in key.lower() for k in denied),'forbidden evaluation/native/kernel data route')
        p=self._root/key;require(p.resolve().is_relative_to(self._root),'training path inside workspace');return _fs(p)

    def _check(self,key,expected):
        self._guard();p=self._path(key);require(isinstance(expected,str) and len(expected)==64,'explicit inherited expected SHA')
        st=p.stat();stamp=(st.st_size,st.st_mtime_ns)
        if key in self._hashes:
            old,h=self._hashes[key];require(old==stamp,'immutable training member changed')
        else:
            result=hashlib.sha256()
            with p.open('rb') as handle:
                for block in iter(lambda:handle.read(1024*1024),b''):self._guard();result.update(block)
            h=result.hexdigest();self._hashes[key]=(stamp,h)
        require(h==expected,'training SHA mismatch '+key);return p

    def _json(self,key,expected):
        value=json.loads(self._check(key,expected).read_text(encoding='utf-8-sig'))
        self._log(operation='RFD1_training_metadata',path=key,numerical=False,numeric=False,data_scope='training-metadata')
        return value

    def _tensor(self,desc,scope):
        np,pd,ds,torch=_rt();receipt=self._json(desc['complete'],desc['complete_sha256'])
        require(receipt['passed'] and receipt['files'][desc['path']]==desc['sha256'],'direct completed training member')
        path=self._check(desc['path'],desc['sha256'])
        require(path.suffix=='.pt' and any(v in desc['path'] for v in ['/materials/','/tasks/','/roles/']),
                'registered training tensor only')
        self._guard();value=torch.load(path,map_location='cuda:0',weights_only=True);self._guard()
        self._log(operation='RFD1_training_tensor',scope_id=scope['id'],level=scope['level'],path=desc['path'],
            sha256=desc['sha256'],numerical=True,numeric=True,data_scope='legal-training')
        return value

    def _frame(self,desc,scope,identity):
        np,pd,ds,torch=_rt();meta=self._json(desc['metadata_path'],desc['metadata_sha256'])
        require(meta['sha256']==desc['sha256'],'original summary/identity sidecar agrees')
        wanted=META if identity else META+['view']+POS
        require(desc['columns']==wanted,'fixed exact column projection')
        protocols=[scope['target']] if desc.get('kind')=='C-post' else scope['sources']
        contents=scope['C_contents'] if desc.get('kind')=='C-post' else scope['train_contents']
        path=self._check(desc['path'],desc['sha256'])
        self._guard();frame=ds.dataset(str(path)).to_table(columns=wanted,
            filter=ds.field('protocol').isin(protocols)&ds.field('content_id').isin(contents)).to_pandas();self._guard()
        require(len(frame)==desc['expected_rows'] and not frame[wanted].isna().any().any() and
            set(frame.protocol)==set(protocols) and set(frame.content_id)==set(contents),'original complete legal training scope')
        self._log(operation='RFD1_training_identity' if identity else 'RFD1_native_M8',scope_id=scope['id'],
            path=desc['path'],columns=wanted,rows=len(frame),filter_protocols=protocols,filter_contents=contents,
            numerical=not identity,numeric=not identity,data_scope='training-identity' if identity else 'legal-training',
            filtered_before_materialization=True)
        return frame

    def _native(self,scope,desc,pre,mu,scale):
        np,pd,ds,torch=_rt();frame=self._frame(desc,scope,False);n=len(pre)
        require(pre.visit_token.is_unique and len(frame)==8*n and not frame.duplicated(['visit_token','view']).any() and
            set(frame.visit_token)==set(pre.visit_token) and set(frame.view)==set(range(8)),'native full-six-class M8 coverage')
        keys=pd.MultiIndex.from_arrays([np.repeat(pre.visit_token.to_numpy(),8),np.tile(np.arange(8),n)],names=['visit_token','view'])
        frame=frame.set_index(['visit_token','view']).loc[keys].reset_index()
        for key in ['protocol','content_id','label_id']:
            require(np.array_equal(frame[key],np.repeat(pre[key].to_numpy(),8)),'original native parent/view provenance')
        y=torch.tensor(frame.label_id.map(dict(zip(LABELS,range(6)))).to_numpy(int),device=mu.device,dtype=torch.long)
        x=(torch.tensor(frame[POS].to_numpy(dtype=np.float64),device=mu.device)-mu)/scale
        data=dict(x=x,y=y,members=[_member(row,i,'native-'+desc['kind']) for i,row in enumerate(frame.to_dict('records'))])
        _quality(data,8*n,False);return data

    def load_scope(self,scope):
        self._guard();sid=scope['id'];require(sid in self._scopes and scope==self._scopes[sid],'unaltered registered scope')
        if sid in self._cache:self._cache.move_to_end(sid);return self._cache[sid]
        np,pd,ds,torch=_rt();require(torch.cuda.is_available(),'CUDA required; no numerical CPU fallback')
        entry=self._entries[sid];core=self._tensor(entry['core'],scope);canon=self._tensor(entry['canonical'],scope)
        is_source=scope['level']=='source';n,nc=(144,48) if is_source else (288,64)
        mu,scale=core['mu'],core['scale'];require(mu.shape==scale.shape==(167,) and mu.dtype==scale.dtype==torch.float64 and
            mu.is_cuda and scale.is_cuda and bool(torch.isfinite(mu).all()) and bool(torch.isfinite(scale).all()) and
            bool((scale>0).all()) and torch.equal(mu,canon['mu']) and torch.equal(scale,canon['scale']),
            'one exact certified historical standard coordinate')
        strong=core['datasets']['S'] if is_source else self._tensor(entry['core']['strong_bundle'],scope)
        if not is_source:require(torch.equal(strong['mu'],mu) and torch.equal(strong['scale'],scale),'outer S coordinate equality')
        post=self._frame(entry['source_post_identity'],scope,True)
        cp=self._frame(entry['C_identity'],scope,True);pre=self._frame(entry['source_pre_identity'],scope,True)
        require(len(post)==len(pre)==n and len(cp)==nc,'complete real training identity support')
        strong_members=[_member(v,i,'source-post') for i,v in enumerate(post.to_dict('records'))]
        strong_members += [_member(v,n+i,'plain-CORAL') for i,v in enumerate(post.to_dict('records'))]
        strong_members += [_member(v,2*n+i,'target-C') for i,v in enumerate(cp.to_dict('records'))]
        strong=_with_members(strong,strong_members);_quality(strong,2*n+nc)
        require(torch.equal(strong['y'],torch.tensor([m['class_id'] for m in strong['members']],device=mu.device)),
                'original post/C/CORAL row-order metadata and numeric labels')
        rr=core['datasets']['RR'];post_members=strong['members'][:n]
        rr_members=strong['members'][2*n:]+[m for m in post_members if m['class_id'] in scope['missing']]
        rr=_with_members(rr,rr_members);_quality(rr,nc+(48 if is_source else 96))
        require(torch.equal(rr['y'],torch.tensor([m['class_id'] for m in rr['members']],device=mu.device)),
                'original RR source-U and C row-order identity')
        native={k:self._native(scope,entry[k+'_N'],pre,mu,scale) for k in ['P','G']}
        nativeU={k:_take(v,torch.isin(v['y'],torch.tensor(scope['missing'],device=mu.device))) for k,v in native.items()}
        aligned,original_aligned={},{}
        for kind in ['P','G']:
            old=core['datasets']['SRC-R'+kind+'0' if is_source else ('RP' if kind=='P' else 'RG')]
            oldU=_take(old,torch.isin(old['y'],torch.tensor(scope['missing'],device=mu.device)))
            original_aligned[kind]=oldU
            lookup={(m['parent_token'],int(m['view'])):i for i,m in enumerate(oldU['members'])}
            require(len(lookup)==len(oldU['x'])==len(nativeU[kind]['x']),'all aligned and native-U parent/view keys')
            ordered=[lookup[(m['parent_token'],int(m['view']))] for m in nativeU[kind]['members']]
            aligned[kind]=_take(oldU,ordered)
            require(torch.equal(aligned[kind]['y'],nativeU[kind]['y']),'same labels on exact parent/view alignment')
            for label in scope['missing']:
                take=nativeU[kind]['y']==int(label);target=rr['x'][rr['y']==int(label)].mean(0)
                delta=aligned[kind]['x'][take]-nativeU[kind]['x'][take]
                require(float((delta-delta[:1]).abs().max())<1e-10 and
                    float((aligned[kind]['x'][take].mean(0)-target).abs().max())<1e-10,
                    'stop_material_not_pure_translation: '+kind)
        lp={k:_lp(scope,strong,v,mu,scale) for k,v in native.items()}
        stored=canon['datasets'] if is_source else canon['risks']
        Cindex=torch.nonzero(~torch.isin(strong['y'],torch.tensor(scope['missing'],device=mu.device))).flatten()
        Cmembers=[strong['members'][i] for i in Cindex.cpu().tolist()]
        Rmembers=rr['members'][nc:]
        canonical={}
        for arm,kind in [('F-P','P'),('F-G','G'),('F-RR',None)]:
            d=stored[arm];members=Cmembers+Rmembers+(original_aligned[kind]['members'] if kind else [])
            d=_with_members(d,members);_quality(d,672 if is_source and kind else 288 if is_source else 1312 if kind else 544)
            require(torch.equal(d['y'],torch.tensor([m['class_id'] for m in d['members']],device=mu.device)),
                    'canonical fixed4 exact old row metadata')
            canonical[arm]=d
        canonical['S-4']=strong
        refs=deepcopy(entry['refs'])
        # Original context/fingerprint interpretation stays explicit. Current
        # canonical fingerprints are new replay evidence, never invented old fp.
        refdata={'P-C0-D50-BRR-MR':canonical['F-P'],'G-FP':canonical['F-G'],
                 'RR-0':canonical['F-RR'],'S-4':strong,'P-C1-D05-BOLD-MN':lp['P'],'G-LP4':lp['G']}
        for name,ref in refs.items():
            d=refdata[name];ref['current_risk_fingerprint']=fingerprint(d,mu,scale,4.)
            ref['current_CC1_fingerprint']=fingerprint(d,mu,scale,4.,True)
            if ref['signature_kind']=='CC1-shape-dtype-t':
                require(ref['producer_metadata']['training_fingerprint']==ref['current_CC1_fingerprint'],
                        'exact original CC1 complete ordered risk fingerprint')
        value=dict(scope_id=sid,level=scope['level'],S=strong,post=strong,RR=rr,P_N=native['P'],G_N=native['G'],
            P_R=aligned['P'],G_R=aligned['G'],mu=mu,scale=scale,native_t=entry['native_t'],legacy_t=entry['native_t'],
            lp_p=lp['P'],lp_g=lp['G'],canonical_LP=lp['P'],canonical_GLP=lp['G'],
            canonical_FP=canonical['F-P'],canonical_FG=canonical['F-G'],canonical_FRR=canonical['F-RR'],canonical_S=strong,
            canonical=canonical,refs=refs,basis_h2=core.get('basis',{}).get('h2') if is_source else None,
            audit=dict(passed=True,source_small_is_new_analogue=is_source,full_native_classes=6,
                native_P_rows=len(native['P']['x']),native_G_rows=len(native['G']['x']),aligned_U_rows=len(aligned['P']['x']),
                original_coordinate=True,original_R_bytes=True,no_new_generation=True,no_kernel_decoded=True,
                actual_H_reads=0,query_reads=0,target_U_training_numeric_reads=0))
        self._cache[sid]=value
        while len(self._cache)>2:self._cache.popitem(last=False)
        return value

def synthetic():
    """No-file capability and old LP arithmetic checks, using artificial rows."""
    np,pd,ds,torch=_rt();require(torch.cuda.is_available(),'CUDA synthetic device')
    scope=dict(level='source',sources=['a','b'],missing=[1,5],ptp_t=4.)
    mu=torch.zeros(167,device='cuda',dtype=torch.float64);scale=torch.ones_like(mu)
    rows=[]
    for p in scope['sources']:
        for label in range(6):
            for i in range(12):rows.append(dict(parent_token=f'{p}-{label}-{i}',source_deployment=p,
                content_id=f'{label}-{i//4}',class_id=label,view=-1))
    cy=[k for k in range(6) if k not in scope['missing'] for _ in range(12)]
    ws=[(1. if m['class_id'] in scope['missing'] else .5)/(6*2*12*2) for m in rows]
    strong=dict(x=torch.zeros((336,167),device='cuda',dtype=torch.float64),
        y=torch.tensor([m['class_id'] for m in rows]*2+cy,device='cuda'),
        mass=torch.tensor(ws*2+[1/144]*48,device='cuda',dtype=torch.float64),
        members=rows+rows+[dict(parent_token='c'+str(i),source_deployment='target',content_id='c'+str(i//4),class_id=y,view=-1) for i,y in enumerate(cy)])
    members=[dict(m,view=v) for m in rows for v in range(8)]
    native=dict(x=torch.ones((1152,167),device='cuda',dtype=torch.float64),
                y=torch.tensor([m['class_id'] for m in members],device='cuda'),members=members)
    result=_lp(scope,strong,native,mu,scale);require(len(result['x'])==1488,'source LP analogue full risk')
    public={key for key in vars(TrainingReader) if not key.startswith('_')}
    require(public=={'load_scope'},'closed single training capability')
    require(abs(float(result['mass'][288:1440].sum())-1/30)<1e-12,'original generated total quality1/30')
    return dict(passed=True,rows=1488,source_native_rows=1152,classes=6,public_capabilities=sorted(public),
                actual_training=False,production_reads=0,kernel_loads=0,H_reads=0)
