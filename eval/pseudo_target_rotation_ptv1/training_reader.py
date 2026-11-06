"""PTV1 exact training-only package compositions.

Only configure/package/target_atomic/source_atomic expose production reads.
No model, kernel, generation, query or unrestricted native-table reader exists.
Arrow protocol/content filters precede numeric materialization.  Historical
roles use their own original package order; new roles compose independent
source bags and retain the old target-C paired/anonymous local identities.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import PurePosixPath

try:
    from . import common as c
except ImportError:
    import common as c

PACKAGES = ('source-pre', 'source-post', 'C-post', 'C-paired',
            'C-group-pre', 'C-group-post', 'source-pre-flow')
IDENTITY = ('visit_token', 'protocol', 'content_id', 'label_id')
POS = tuple('Z167-POS_x%03d' % i for i in range(167))
ATOMIC = tuple(f+'_'+d for f in ('W','P','U','E','R_unique','R_packet') for d in ('up','down'))
LABELS = ('bing.com::search_results_view', 'developer.mozilla.org::document_view',
          'github.com::repository_view', 'wikipedia.org::article_view',
          'youtube.com::search_results_view', 'youtube.com::video_playback')
_INVENTORY = None
_REGISTRY = None
_OLD = None
_ALLOWED = None
_CACHE = {}
_COUNTS = dict(training_arrow_reads=0, training_package_requests=0,
               C_paired_atomic_calls=0, source_atomic_calls=0,
               model_tensor_reads=0, kernel_tensor_reads=0,
               H_reads=0, query_pre_reads=0, source_query_post_reads=0,
               source_query_label_reads=0, target_U_training_numeric_reads=0,
               new_fits=0, new_generation=0)


def access_snapshot():
    return deepcopy(_COUNTS)


def canonical(name):
    c.require(isinstance(name,str) and name and '\\' not in name and ':' not in name,
              'canonical inherited package capability')
    path = PurePosixPath(name)
    c.require(not path.is_absolute() and path.as_posix()==name
              and all(v not in ('.','..') for v in path.parts), 'no package capability aliases')
    return name


def token(content):
    return hashlib.sha256(('pq-content:'+str(content)).encode()).hexdigest()


def _role_policy(role):
    c.require(role['level']==role['kind']=='source' and role['target']==role['query_deployment']
              and role['excluded_deployment']==role['role_target']
              and len(set(role['sources']))==2 and role['target'] not in role['sources']
              and role['excluded_deployment'] not in [role['target'],*role['sources']],
              'actual excluded/pseudo-target/two-source separation')
    c.require(len(role['train_contents'])==18 and len(role['C_contents'])==12
              and len(role['U_contents'])==6 and len(role['validation_contents'])==6
              and not set(role['train_contents']) & set(role['validation_contents'])
              and not set(role['C_contents']) & set(role['U_contents'])
              and set(role['C_contents']) | set(role['U_contents']) == set(role['train_contents']),
              'fixed source144/C48 and whole-content isolation')


def configure(inventory, allowed_ids):
    """Bind an authenticated P0 registry; no package payload is opened."""
    global _INVENTORY, _REGISTRY, _OLD, _ALLOWED
    c.science_authorized()
    c.guard()
    c.require(_INVENTORY is None, 'training capability configured once per process')
    p = c.OUT/'P0/complete.json'
    seal = c.verify_receipt(p)
    name = c.rel(c.OUT/'P0/inventory.json')
    c.require(seal['passed'] and seal['metadata_only'] and seal['numerical_payload_decodes']==0
              and name in seal['files'], 'completed metadata-only P0 before numerical reader')
    prior = c.auth_json(c.ROOT/name,seal['files'][name],'same immutable PTV1 P0 metadata inventory')
    c.require(prior==inventory and inventory['passed'] and len(inventory['roles'])==360,
              'caller inventory exactly matches the direct P0 producer member')
    registry = {r['id']:r for r in inventory['roles']}
    old = {r['id']:r for r in inventory['old_roles']}
    pilots = {r['id'] for r in inventory['pilot_roles']}
    chosen = list(allowed_ids)
    c.require(len(registry)==360 and len(old)==120 and len(pilots)==36
              and chosen and len(chosen)==len(set(chosen)) and set(chosen)<=pilots,
              'only an explicit subset of fixed36 pilot roles is numerically allowed')
    for sid in chosen:
        _role_policy(registry[sid])
    _INVENTORY, _REGISTRY, _OLD, _ALLOWED = inventory, registry, old, frozenset(chosen)
    c.event(operation='PTV1_training_reader_configured',all_roles=360,allowed_roles=len(chosen),
            allowed_role_ids=chosen,numerical_payload_decodes=0,query_reader=False)
    return dict(passed=True,metadata_only=True,registered_roles=360,allowed_roles=len(chosen),
                training_packages=list(PACKAGES),query_reader=False,model_reader=False,
                unrestricted_native_reader=False)


def _scope(role):
    c.science_authorized()
    c.guard()
    c.require(_INVENTORY is not None and isinstance(role,dict)
              and role.get('id') in _ALLOWED and _REGISTRY.get(role['id'])==role,
              'exact newly authorized PTV1 pilot role object')
    _role_policy(role)


def _contents(role, name, chosen=None):
    allowed = role['train_contents'] if name.startswith('source-') else role['C_contents']
    selected = list(allowed) if chosen is None else list(chosen)
    c.require(selected and len(selected)==len(set(selected)) and set(selected)<=set(allowed)
              and not set(selected)&set(role['validation_contents']),
              'only legal source train or target-C contents, no query/target-U')
    if name.startswith('source-'):
        c.require(set(selected)==set(role['train_contents']), 'source read retains complete18-content training scope')
    return sorted(map(str,selected))


def _columns(name):
    if name in ('source-pre','source-post','C-post'):
        return [*IDENTITY,*POS]
    if name=='source-pre-flow':
        return [*IDENTITY,*ATOMIC]
    if name=='C-paired':
        return ['content_token','local_visit',*['pre_'+x for x in ATOMIC],*['post_'+x for x in ATOMIC]]
    if name in ('C-group-pre','C-group-post'):
        return ['content_token','local_visit',*ATOMIC]
    raise RuntimeError('PTV1: unknown training package; no query route')


def _parts(role, name):
    cfg = _INVENTORY['inherited_metadata']['cfg']
    if role['id'] in _OLD:
        # Exact old producer, exact old ordering: never replace an original
        # two-protocol bag with a differently ordered concatenation.
        d = cfg['packages'][role['id']][name]
        return [dict(producer_role_id=role['id'],descriptor=d,
                     protocols=list(role['sources']) if name.startswith('source-') else
                         ([role['target']] if name=='C-post' else None),
                     contents=role['train_contents'] if name.startswith('source-') else role['C_contents'],
                     producer_target_proof=role['target'])]
    recipe = _INVENTORY['package_recipes'][role['id']][name]
    c.require(recipe['consumer_role_id']==role['id'] and recipe['package']==name and recipe['recipe_only'],
              'exact P0-authenticated component recipe')
    return recipe['parts']


def _part_policy(role, name, part):
    cfg = _INVENTORY['inherited_metadata']['cfg']
    producer = _OLD.get(part['producer_role_id'])
    c.require(producer is not None, 'only authenticated original source-package producers')
    d = part['descriptor']
    c.require(d==cfg['packages'][producer['id']][name]
              and d['role_id']==producer['id'] and d['kind']==name
              and cfg['fixed'].get(canonical(d['path']))==d['sha256']
              and cfg['fixed'].get(canonical(d['metadata_path']))==d['metadata_sha256'],
              'descriptor is an inherited immutable producer, no live whitelist')
    if name.startswith('source-'):
        protocols = part['protocols']
        c.require(protocols and len(protocols)==len(set(protocols))
                  and set(protocols)<=set(role['sources']) and set(protocols)<=set(producer['sources'])
                  and role['target'] not in protocols and role['excluded_deployment'] not in protocols
                  and set(producer['train_contents'])==set(role['train_contents'])
                  and set(part['contents'])==set(role['train_contents']),
                  'source component filters only newly permitted sources and train18')
    else:
        c.require(producer['target']==role['target'] and set(producer['C_contents'])==set(role['C_contents'])
                  and set(part['contents'])==set(role['C_contents']),
                  'target component contains exactly same pseudo-target and C12')
    return producer, d


def _predicate(name, protocols, contents):
    import pyarrow.dataset as ds
    if name.startswith('source-') or name=='C-post':
        c.require(protocols, 'explicit protocol predicate for identified source/post summary')
        return ds.field('protocol').isin(list(protocols)) & ds.field('content_id').isin(list(contents))
    c.require(name in ('C-paired','C-group-pre','C-group-post'), 'only typed anonymous C packages')
    return ds.field('content_token').isin([token(x) for x in contents])


def _read_part(role, name, part, contents):
    import numpy as np
    import pyarrow.dataset as ds
    _scope(role)
    producer, d = _part_policy(role,name,part)
    cfg = _INVENTORY['inherited_metadata']['cfg']
    md = c.auth_json(c.ROOT/d['metadata_path'],d['metadata_sha256'],'original narrow training package sidecar')
    cols = _columns(name)
    c.require(md['role_id']==producer['id'] and md['kind']==name and md['sha256']==d['sha256']
              and md['rows']==d['expected_rows'] and md['columns']==d['columns']
              and set(cols)<=set(md['columns']), 'same producer, digest and allowed numeric schema')
    protocols = part['protocols'] if name.startswith('source-') else ([role['target']] if name=='C-post' else None)
    predicate = _predicate(name,protocols,contents)
    path = c.checked(c.ROOT/d['path'],d['sha256'],'P0-certified narrow training package')
    c.guard()
    frame = ds.dataset(str(path),format='parquet').to_table(columns=cols,filter=predicate).to_pandas()
    c.guard()
    c.require(len(frame)>0 and not frame.isna().any().any(), 'complete finite nonempty filtered training component')
    field = 'content_id' if name.startswith('source-') or name=='C-post' else 'content_token'
    expected = set(contents) if field=='content_id' else {token(x) for x in contents}
    c.require(set(frame[field].astype(str))==expected, 'all and only requested training contents after Arrow filter')
    if protocols is not None:
        c.require(set(frame.protocol)==set(protocols), 'all and only newly allowed source/target protocols')
    numeric = [x for x in cols if x not in (*IDENTITY,'content_token','local_visit')]
    c.require(np.isfinite(frame[numeric].to_numpy(dtype=np.float64)).all(), 'finite projected training numeric fields')
    _COUNTS['training_arrow_reads'] += 1
    c.event(operation='PTV1_training_component_projection',consumer_role_id=role['id'],
            producer_role_id=producer['id'],package=name,path=d['path'],sha256=d['sha256'],
            columns=cols,filter_protocols=protocols,filter_contents=contents,
            filter_content_field=field,filter_content_values=sorted(expected),rows=len(frame),
            filtered_before_numeric_materialization=True,source_bags_cross_side_joined=False,
            H_reads=0,query_pre_reads=0,source_query_reads=0,target_U_training_numeric_reads=0)
    return frame


def _validate_frame(role, name, frame, contents):
    if name.startswith('source-') or name=='C-post':
        protocols = list(role['sources']) if name.startswith('source-') else [role['target']]
        c.require(set(frame.protocol)==set(protocols) and set(frame.content_id)==set(contents),
                  'complete consumer protocol/content support')
        visits = frame[list(IDENTITY)].drop_duplicates()
        c.require(visits.visit_token.is_unique and len(visits)==len(protocols)*len(contents)*4
                  and visits.groupby(['protocol','content_id'],observed=True).size().eq(4).all(),
                  'four whole visits per permitted protocol/content')
        c.require(set(visits.label_id)<=set(LABELS), 'canonical existing business labels')
        if name!='source-pre-flow':
            c.require(len(frame)==len(visits) and frame.visit_token.is_unique,
                      'summary has one row per complete training visit')
    else:
        c.require(set(frame.content_token)=={token(x) for x in contents}
                  and frame.groupby('content_token',observed=True).local_visit.nunique().eq(4).all()
                  and frame.local_visit.nunique()==len(contents)*4,
                  'same four local C visits per content, no target-U')
        c.require(set(frame)==set(_columns(name)), 'C package exposes no extra linkage fields')


def _package(role, name, chosen=None):
    import pandas as pd
    _scope(role)
    c.require(name in PACKAGES, 'closed seven-package training interface, no query/H route')
    contents = _contents(role,name,chosen)
    key = role['id'],name,tuple(contents)
    _COUNTS['training_package_requests'] += 1
    if key in _CACHE:
        c.event(operation='PTV1_training_package_cache_hit',consumer_role_id=role['id'],package=name)
        return _CACHE[key].copy()
    parts = _parts(role,name)
    frames = [_read_part(role,name,p,contents) for p in parts]
    frame = frames[0].reset_index(drop=True) if len(frames)==1 else pd.concat(frames,ignore_index=True)
    if role['id'] not in _OLD and name in ('source-pre','source-post'):
        frame = frame.sort_values(['protocol','visit_token'],kind='mergesort').reset_index(drop=True)
    _validate_frame(role,name,frame,contents)
    c.event(operation='PTV1_training_package_ready',consumer_role_id=role['id'],package=name,
            historical_direct_order_preserved=role['id'] in _OLD,
            row_order_policy='original producer order' if role['id'] in _OLD else
                ('canonical protocol/visit_token' if name in ('source-pre','source-post') else 'component producer order'),
            rows=len(frame),new_fits=0,new_generation=0,query_reads=0)
    _CACHE[key] = frame
    return frame.copy()


def package(role, name):
    return _package(role,name)


def target_atomic(role, kind='P', contents=None):
    c.require(kind=='P', 'PTV1 matrix grants only the paired C kernel, no G-kernel fitting route')
    frame = _package(role,'C-paired',contents)
    def side(prefix):
        out = frame[['content_token','local_visit']].copy()
        out[list(ATOMIC)] = frame[[prefix+'_'+x for x in ATOMIC]].to_numpy()
        return out
    a,b = side('pre'),side('post')
    c.require(a[['content_token','local_visit']].equals(b[['content_token','local_visit']]), 'original P row alignment')
    _COUNTS['C_paired_atomic_calls'] += 1
    return a,b


def source_atomic(role):
    frame = package(role,'source-pre-flow')
    frame['local_visit'] = frame.visit_token.astype(str)
    frame['content_token'] = frame.content_id.map(token)
    _COUNTS['source_atomic_calls'] += 1
    return frame


def clear_cache():
    _CACHE.clear()


def engineering():
    """Synthetic Arrow filters and scope rejection; no files or real reads."""
    import pyarrow as pa
    import pyarrow.dataset as ds
    invalid_paths = 0
    for value in ('../escape','/absolute','F:/outside','bad\\alias'):
        try:
            canonical(value)
        except RuntimeError:
            invalid_paths += 1
    c.require(invalid_paths==4, 'noncanonical package capabilities rejected')
    table = pa.table({'protocol':['a','b','target','excluded','a'],
                      'content_id':['train','train','U','train','query'],
                      'numeric':[1.,2.,3.,4.,5.]})
    frame = ds.dataset(table).to_table(filter=_predicate('source-post',['a','b'],['train'])).to_pandas()
    c.require(len(frame)==2 and set(frame.protocol)=={'a','b'} and set(frame.content_id)=={'train'},
              'Arrow filters exclude actual target, pseudo-target-U and query before numeric projection')
    anon = pa.table({'content_token':[token('C'),token('U'),token('query')], 'numeric':[1.,2.,3.]})
    chosen = ds.dataset(anon).to_table(filter=_predicate('C-paired',None,['C']))
    c.require(chosen.num_rows==1, 'paired target-C token filter excludes U/query')
    role=dict(kind='source',level='source',target='t',query_deployment='t',
              excluded_deployment='e',role_target='e',sources=['a','b'],
              train_contents=list(range(18)),C_contents=list(range(12)),U_contents=list(range(12,18)),
              validation_contents=list(range(18,24)))
    _role_policy(role)
    bad = dict(role,sources=['t','b'])
    try:
        _role_policy(bad)
    except RuntimeError:
        bad_source_rejected = True
    else:
        bad_source_rejected = False
    c.require(bad_source_rejected, 'pseudo-target cannot enter source component list')
    c.require(_columns('C-paired')==['content_token','local_visit',*['pre_'+x for x in ATOMIC],*['post_'+x for x in ATOMIC]],
              'fixed raw12 P schema and side-independent source API')
    return dict(passed=True,synthetic_only=True,real_numeric_reads=0,real_payload_decodes=0,
                illegal_paths_rejected=4,protocol_and_content_filter_verified=True,
                target_U_and_query_filter_verified=True,pseudo_in_source_rejected=True,
                old_direct_order_policy=True,new_summary_canonical_order=True,
                query_reader=False,model_reader=False,kernel_reader=False)
