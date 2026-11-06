"""Own-namespace table persistence and selective diagnostic readback."""
from __future__ import annotations
from io import BytesIO
import hashlib
import common as c

def frame_fingerprint(frame):
    import pandas as pd
    h=hashlib.sha256(c.data_bytes(dict(columns=list(frame),dtypes=[str(v) for v in frame.dtypes])))
    h.update(pd.util.hash_pandas_object(frame,index=False).to_numpy().tobytes());return h.hexdigest()

def save_frame(path,frame,csv=False):
    s=BytesIO();frame.to_parquet(s,index=False);c.atomic(path,s.getvalue())
    desc=dict(path=c.rel(path),sha256=c.sha(path),rows=len(frame),columns=list(frame),fingerprint=frame_fingerprint(frame))
    if csv:
        p=path.with_suffix('.csv');c.atomic(p,frame.to_csv(index=False).encode('utf-8-sig'));desc.update(csv_path=c.rel(p),csv_sha256=c.sha(p))
    return desc

def own_path(key):
    from pathlib import Path
    p=Path(key)
    c.require(isinstance(key,str) and not p.is_absolute() and '..' not in p.parts,'canonical own diagnostic path')
    target=(c.ROOT/p).absolute()
    c.require(target.is_relative_to(c.OUT) or target.is_relative_to(c.DOC),'readback confined to own outputs')
    return target

def receipt(path):
    v=c.read(path);c.require(v.get('passed') is True,'accepted own partition')
    for k,h in v['files'].items():c.checked(own_path(k),h,'own diagnostic sealed member')
    return v

def load_frame(desc):
    import pandas as pd
    path=own_path(desc['path']);c.checked(path,desc['sha256'],'own frozen diagnostic table')
    f=pd.read_parquet(c.fs(path))
    if frame_fingerprint(f)!=desc['fingerprint']:
        # Arrow normalizes these nullable numeric object columns to float64.
        # Recover only the type/null convention recorded inside the SHA-bound
        # Parquet metadata, and still require the original exact fingerprint.
        import json
        import pyarrow.parquet as pq
        meta=json.loads(pq.read_metadata(c.fs(path)).metadata[b'pandas'])
        types={v['name']:v['numpy_type'] for v in meta['columns']}
        changed=[]
        for key in ('gross_gain_share','gross_harm_share','absolute_change_share'):
            if key in f and types.get(key)=='object' and str(f[key].dtype)=='float64':
                f[key]=f[key].astype(object).where(f[key].notna(),None);changed.append(key)
        if changed:c.event(operation='own_parquet_type_restoration',path=desc['path'],columns=changed,metadata_authenticated_by_file_SHA=True,values_changed=False,original_fingerprint_still_required=True)
    c.require(len(f)==desc['rows'] and list(f)==desc['columns'] and frame_fingerprint(f)==desc['fingerprint'],'own table exact readback')
    return f

def synthetic_readback():
    import pandas as pd
    f=pd.DataFrame({'gross_gain_share':pd.Series([.5,None],dtype=object),'gross_harm_share':pd.Series([None,.75],dtype=object),'absolute_change_share':pd.Series([.2,.8],dtype=object),'other':[7,8]})
    d=save_frame(c.OUT/'engineering'/'artificial-parquet-readback.parquet',f)
    g=load_frame(d);pd.testing.assert_frame_equal(f,g)
    return dict(passed=True,artificial_only=True,nullable_numeric_object_roundtrip=True,unchanged_original_fingerprint=True,no_tolerance_relaxation=True)

def process(name,frame,cfg,selection):
    import paired_changes,decomposition,competition
    directory=c.OUT/'partitions'/name;marker=directory/'complete.json'
    fp=frame_fingerprint(frame)
    if c.fs(marker).exists():
        old=receipt(marker);c.require(old['input_projection_fingerprint']==fp and old['contract_sha256']==c.sha(c.OUT/'contract.json'),'same accepted partition inputs and definitions')
        index=c.read(directory/'index.json');c.progress('partition_reused',partition=name,new_training=0);return index,marker
    c.guard();changes=paired_changes.build(frame,cfg,selection);loss=decomposition.run(changes,cfg,selection);comp=competition.run(changes['candidates'],changes['selected'],cfg,selection)
    c.require(changes['audit']['passed'] and loss['audit']['passed'] and comp['audit']['passed'],'pair/loss/competition qualification')
    tables={};tables.update({'loss-'+k:v for k,v in loss['tables'].items()});tables.update({'competition-'+k:v for k,v in comp['tables'].items()})
    index=dict(partition=name,input_projection=save_frame(directory/'source-scored-projection.parquet',frame),candidates=save_frame(directory/'candidate-visit-changes.parquet',changes['candidates']),selected=save_frame(directory/'selected-policy-visit-changes.parquet',changes['selected']),tables={})
    for key,value in tables.items():c.guard();index['tables'][key]=save_frame(directory/'tables'/(key+'.parquet'),value,csv=True)
    index['audits']=dict(pairing=changes['audit'],loss=loss['audit'],competition=comp['audit'])
    c.immutable(directory/'index.json',index)
    files=[directory/'index.json']
    for d in [index['input_projection'],index['candidates'],index['selected'],*index['tables'].values()]:
        files.append(c.ROOT/d['path'])
        if d.get('csv_path'):files.append(c.ROOT/d['csv_path'])
    c.seal(marker,files,partition=name,input_projection_fingerprint=fp,contract_sha256=c.sha(c.OUT/'contract.json'),scope_ids=sorted(frame.scope_id.unique()),input_rows=len(frame),candidate_rows=len(changes['candidates']),selected_rows=len(changes['selected']),new_training=False,new_inference=False,H_reads=0)
    return index,marker

def combine(parts,cfg):
    import pandas as pd
    directory=c.OUT/'diagnostic';frames={}
    for key in ['input_projection','candidates','selected']:
        frames[key]=pd.concat([load_frame(p[key]) for p in parts],ignore_index=True)
    c.require(len(frames['input_projection'])==25920 and len(frames['candidates'])==17280 and len(frames['selected'])==8640,'complete fixed counts')
    c.require(frames['input_projection'].content_id.nunique()==18 and frames['input_projection'].visit_id.nunique()==288,'global unique META contents/visits')
    c.require(not frames['candidates'].duplicated(['scope_id','family','candidate_psi','visit_id']).any(),'unique full candidate keys')
    c.require(not frames['selected'].duplicated(['scope_id','family','visit_id']).any(),'unique full selected keys')
    c.require(int(frames['selected'].candidate_psi.eq(0).sum())==720,'uniform selected self-comparisons retained')
    index=dict(input_projection=save_frame(directory/'source-scored-projection.parquet',frames['input_projection']),candidates=save_frame(directory/'candidate-visit-changes.parquet',frames['candidates']),selected=save_frame(directory/'selected-policy-visit-changes.parquet',frames['selected']),tables={})
    keys=set(parts[0]['tables']);c.require(all(set(p['tables'])==keys for p in parts),'same partition table schemas')
    for key in sorted(keys):
        c.guard();table=pd.concat([load_frame(p['tables'][key]) for p in parts],ignore_index=True)
        index['tables'][key]=save_frame(directory/'tables'/(key+'.parquet'),table,csv=True)
    index['partition_audits']=[p['audits'] for p in parts]
    c.immutable(directory/'index.json',index)
    files=[directory/'index.json']
    for d in [index['input_projection'],index['candidates'],index['selected'],*index['tables'].values()]:
        files.append(c.ROOT/d['path'])
        if d.get('csv_path'):files.append(c.ROOT/d['csv_path'])
    c.seal(directory/'complete.json',files,candidate_rows=17280,selected_rows=8640,scope_count=120,source_only=True)
    return index
