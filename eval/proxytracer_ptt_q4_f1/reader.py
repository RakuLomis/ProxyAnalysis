"""Q4-F1 independent paired-A/post-B header and STAT178 input contract.

Legacy Readers/runtimes are never activated.  Selected packet values and raw
STAT178 summaries are consumed only after a current role/phase check; a warm
cache does not confer permission.  The pilot has no validation numerical or
outer-test capability.  Historical statistics are authenticated through Q4's
closed engineering producers, not a directory scan or newly invented whitelist.
"""
from __future__ import annotations

from contextlib import nullcontext
from copy import deepcopy
from pathlib import Path, PurePosixPath

import pandas  # noqa: F401 -- native loading order
import pyarrow  # noqa: F401
import numpy as np

from eval.proxytracer_ptt_full import cache, common as c, field_codec
from eval.proxytracer_ptt_full.schedules import require_read
from eval.proxytracer_ptt_full.visit_data import Reader as FieldReader
from eval.proxytracer_baseline import features
from eval.proxytracer_stage1 import post_data

ROOT=c.ROOT
OUT=ROOT/'outputs/proxytracer-ptt-full/q4-f1/run-01'
Q4_HOME=ROOT/'outputs/proxytracer-ptt-full/q4/run-01'
Q4_COMPLETE=dict(path='outputs/proxytracer-ptt-full/q4/run-01/closeout/complete.json',
    sha256='cd2ea00d02ed12d8938b0391c1bf78473f9b194de1ee45b3cbea8c39c9c955c1')
EVENT_INVENTORY=dict(path='outputs/proxytracer-baseline/run-01/stat/pilot/a01/inventory.json',
    sha256='386040640770830c840408bda5a346e6969a16d35cccd0fbfe5735cb00710c9b')
EVENT_ROOT=PurePosixPath('outputs/extend-calibration-20260930/run-01/extraction-03/sessions')
SCOPE='S1-DOM-vless-1'
MODEL_SEAL_SCHEMA='PTT-Q4-F1-models-sealed-v1'
METHOD_ARMS={'JS':'Full-SUP','JP':'Full-P'}
_STAT_AUTHORITY=None
_EVENT_BOOK=None


def _canonical(ref):
    c.require(isinstance(ref,dict) and set(ref)=={'path','sha256'},'canonical Q4-F1 workspace ref')
    path=ref['path'].replace('\\','/');relative=Path(path)
    c.require(not relative.is_absolute() and '..' not in relative.parts and ':' not in path
              and isinstance(ref['sha256'],str) and len(ref['sha256'])==64,
              'workspace-relative Q4-F1 path and SHA256')
    return dict(path=path,sha256=ref['sha256'])


def _read(ref):
    ref=_canonical(ref)
    return c.read(ROOT/ref['path'],ref['sha256'])


def raw_sources():
    from eval.proxytracer_ptt_q4.reader import raw_sources as historical_authority
    return historical_authority()


def _compatibility():
    from eval.proxytracer_ptt_q4.reader import _compatibility as historical_compatibility
    return historical_compatibility()


def cache_inventory(guard=lambda:None):
    """Metadata + raw-byte hashes only; never decode raw178 numerical arrays."""
    global _STAT_AUTHORITY
    guard()
    if _STAT_AUTHORITY is not None:return _STAT_AUTHORITY
    close=_read(Q4_COMPLETE)
    c.require(close['passed'] and close['full_matrix_started'] is False
              and close['production_results_available'] is False,'original closed Q4 engineering authority')
    engineering_ref=close['engineering'];engineering=_read(engineering_ref)
    c.require(engineering['passed'] and engineering['all_endpoints_nonproduction'],
              'Q4 raw cache reuse does not relabel engineering weights as production')
    result={};producers=[]
    for receipt in engineering['receipts']:
        guard();producer=_read(receipt);producers.append((receipt,producer))
        init=producer['identity_context'].get('initialization')
        if init is not None:producers.append((init,_read(init)))
    for producer_ref,producer in producers:
        inputs=producer['identity_context']['input_references']
        c.require(inputs['stat_schema_sha256']==features.SCHEMA_SHA256
                  and inputs['inventory']==EVENT_INVENTORY,'same original STAT178 schema and event inventory')
        for key,ref in inputs['stat_cache_refs'].items():
            guard();sid,side=key.rsplit('.',1);ref=_canonical(ref);certificate=_read(ref)
            c.require(side in ('pre','post') and ROOT/ref['path']==Q4_HOME/'stat-cache'/sid/side/'complete.json',
                      'canonical original same-side statistic certificate')
            source=certificate['source']
            c.require(certificate['passed'] and certificate['session_id']==sid and certificate['side']==side
                      and certificate['schema_sha256']==features.SCHEMA_SHA256
                      and certificate['inventory']==EVENT_INVENTORY
                      and source==dict(inputs['stat_event_refs'][key],rows=inputs['stat_event_rows'][key])
                      and certificate['W6_exact_replay'] and certificate['positive_payload_only'],
                      'original fully replayed statistic source contract')
            raw=_canonical(certificate['raw'])
            c.require(ROOT/raw['path']==Q4_HOME/'stat-cache'/sid/side/'raw.json'
                      and c.file_hash(ROOT/raw['path'],guard)==raw['sha256'],
                      'unchanged original raw statistic bytes without numerical decoding')
            entry=dict(complete_ref=ref,certificate=certificate,
                       authority=dict(producer=producer_ref,source_root=Q4_COMPLETE))
            if key in result:
                c.require(result[key]['complete_ref']==ref and result[key]['certificate']==certificate,
                          'duplicate producers agree on the same original stat cache')
            else:result[key]=entry
    counts={side:sum(key.endswith('.'+side) for key in result) for side in ('pre','post')}
    c.require(counts=={'pre':90,'post':90},'certified original ninety train parents on both sides')
    _STAT_AUTHORITY=dict(schema='PTT-Q4-F1-stat-cache-authority-v1',passed=True,root=Q4_COMPLETE,
        engineering=engineering_ref,inventory=EVENT_INVENTORY,certificates=result,counts=counts,
        numerical_decodes=0)
    return _STAT_AUTHORITY


def event_inventory():
    global _EVENT_BOOK
    if _EVENT_BOOK is None:
        _EVENT_BOOK=_read(EVENT_INVENTORY)
        c.require(_EVENT_BOOK['passed'] and len(_EVENT_BOOK['by_id'])==480,
                  'same authenticated W event inventory')
    return _EVENT_BOOK


class Q4F1Reader(FieldReader):
    def __init__(self,book,scope_id,inner_repeat,arm,clock):
        c.require(c.OUT==OUT,'independent Q4-F1 runtime owns all new outputs')
        c.require(scope_id==SCOPE and inner_repeat in (2,3,4) and arm in METHOD_ARMS.values(),
                  'fixed three inner DOM5/VLESS roles and two programs')
        super().__init__(book,scope_id,inner_repeat,arm,clock)
        self.byid={row['session_id']:row for row in book['visits']}
        self.test=[self.byid[sid] for sid in self.scope['test']]  # metadata only
        c.require(self.scope['deployment']=='vless' and self.scope['fold']==1
                  and len(self.train)==60 and len(self.validation)==30,'original source-only inner members')
        self.phase='A' if arm=='Full-P' else 'B'
        self.certificates={};self.raw_cache_refs={};self.stat_cache={};self.stat_refs={};self.stat_encoded={}
        self._compat=_compatibility();self._stat_scale=None;self._codec=None
        self._validation_ref=None;self._validation_record=None

    def _batch_events(self,name):
        function=getattr(self.clock,'batch_events',None)
        return nullcontext() if function is None else function(name)

    def set_phase(self,phase):
        c.require(phase in ('A','B') and (phase!='A' or self.arm=='Full-P'),
                  'explicit paired-A or post-B phase')
        self.phase=phase;return self

    def _validation_authorized(self):
        from .runtime import POLICY
        c.require(POLICY.get('production_authorized') is True
                  and POLICY.get('validation_numeric_authorized') is True,
                  'current Q4-F1 pilot cannot read validation numerical values')
        c.require(self._validation_ref is not None and _read(self._validation_ref)==self._validation_record,
                  'unchanged complete new fusion model seal before validation')

    def _authorize(self,row,side,split):
        sid=row.get('session_id')
        c.require(sid in self.byid and row==self.byid[sid],'canonical unchanged same-W parent metadata')
        c.require(side in ('pre','post') and split in ('train','validation'),
                  'Q4-F1 has no outer-test numerical API')
        require_read(self.capability,arm=self.arm,side=side,session_id=sid,split=split)
        c.require(side=='post' or (self.arm=='Full-P' and self.phase=='A' and split=='train'),
                  'pre only for current legal paired A, never B or validation')
        if split=='validation':
            c.require(side=='post' and self.phase=='B','post-only validation inference')
            self._validation_authorized()
        self.clock.guard();return sid

    def get(self,row,side,*,split='train'):
        sid=self._authorize(row,side,split);key=sid,side;hit=key in self.packages
        if not hit:
            source=raw_sources().get(key)
            c.require(source is not None,'existing certified raw selected packet source required')
            cert=_read(source['complete_ref'])
            c.require(cert==source['certificate'] and cert['passed'] and cert['session_id']==sid
                      and cert['side']==side and cert['input']==self.book['captures'][sid][side]
                      and cert['window']==[row['start_ns'],row['end_ns']] and cert['compatibility']==self._compat,
                      'exact raw source, side, sampler and window')
            package=_read(cert['files']['selected']);cache._quality(cert,_read(cert['files']['summary']))
            c.require(package['session_id']==sid and package['side']==side,'same selected parent and side')
            self.packages[key],self.certificates[key]=package,cert
            for kind,ref in (('complete',source['complete_ref']),('selected',cert['files']['selected']),
                             ('summary',cert['files']['summary'])):
                self.raw_cache_refs[f'{sid}.{side}.{kind}']=_canonical(ref)
        self.clock.event('q4_f1_field_projection',scope_id=SCOPE,inner_repeat=self.inner_repeat,arm=self.arm,
            phase=self.phase,session_id=sid,side=side,split=split,cache_hit=hit,
            source=self.raw_cache_refs.get(f'{sid}.{side}.complete'),outer_test_reads=0)
        return self.packages[key]

    def _stat_source(self,row,side):
        previous=event_inventory();sid=row['session_id'];oldscope=previous['scopes'][SCOPE]
        c.require(oldscope['train']==self.scope['train'] and oldscope['test']==self.scope['test']
                  and oldscope['classes']==self.scope['classes'],'same complete split and class coordinates')
        oldrow=previous['by_id'][sid]
        c.require(all(oldrow[name]==row[name] for name in
            ('session_id','protocol','content_id','repetition','start_ns','end_ns')),'same physical statistical parent/window')
        source=previous['event_refs'][sid][side]
        c.require(source['path']==(EVENT_ROOT/sid/(side+'-W-events.parquet')).as_posix(),
                  'canonical original same-side W event source')
        if side=='post' and 'post_events' in row:
            observed=row['post_events']
            c.require({key:observed[key] for key in ('path','sha256','rows')}==source,
                      'same post event core authority')
            if 'columns' in observed:c.require(tuple(observed['columns'])==post_data.EVENT_SCHEMA,'same W schema')
        return source

    def stats_raw(self,row,side,*,split='train'):
        sid=self._authorize(row,side,split);source=self._stat_source(row,side)
        key=sid,side,source['sha256'],features.SCHEMA_SHA256;hit=key in self.stat_cache
        if not hit:
            authority=cache_inventory(self.clock.guard)['certificates'].get(sid+'.'+side)
            c.require(authority is not None,'only preexisting sealed STAT178 cache is reusable')
            cert=_read(authority['complete_ref'])
            c.require(cert==authority['certificate'] and cert['source']==source
                      and cert['window']==[row['start_ns'],row['end_ns']]
                      and cert['schema_sha256']==features.SCHEMA_SHA256,'exact original STAT178 side/window/schema')
            value=_read(cert['raw'])
            c.require(value['session_id']==sid and value['side']==side,'raw STAT178 exact parent and side')
            raw=np.asarray(value['raw178'],dtype=np.float64)
            c.require(raw.shape==(178,) and np.isfinite(raw).all() and (raw>=0).all(),
                      'finite nonnegative original STAT178 vector')
            self.stat_cache[key]=raw;self.stat_refs[sid+'.'+side]=_canonical(authority['complete_ref'])
        self.clock.event('q4_f1_stat_projection',scope_id=SCOPE,inner_repeat=self.inner_repeat,arm=self.arm,
            phase=self.phase,session_id=sid,side=side,split=split,cache_hit=hit,source=source,
            schema_sha256=features.SCHEMA_SHA256,outer_test_reads=0)
        return self.stat_cache[key].copy()

    def _check_codec(self,codec):
        c.require(codec.get('train_post_ids')==sorted(row['session_id'] for row in self.train),
                  'same-role post-training-only original field codec')
        if self._codec is not None:c.require(codec==self._codec,'immutable exact same-role original codec')

    def prepare_raw(self,require_pre=False):
        c.require(type(require_pre) is bool and (not require_pre or (self.arm=='Full-P' and self.phase=='A')),
                  'only paired A may prepare training pre')
        with self._batch_events('q4_f1_prepare_training_fields'):
            post={row['session_id']:self.get(row,'post') for row in self.train}
            if require_pre:
                for row in self.train:self.get(row,'pre')
        codec=field_codec.fit(post,[row['session_id'] for row in self.train]);self._check_codec(codec)
        self._codec=deepcopy(codec);return codec

    def fit_stat_scale(self):
        if self._stat_scale is not None:
            # Re-check the declared source role even when a whole scale is warm.
            for row in self.train:self._authorize(row,'post','train')
            return deepcopy(self._stat_scale)
        from eval.proxytracer_ptt_q4.reader import fit_stat_scale_cuda
        ids=sorted(row['session_id'] for row in self.train)
        with self._batch_events('q4_f1_stat_scale_train_post'):
            transformed=np.stack([features.transforms(self.stats_raw(self.byid[sid],'post')) for sid in ids])
        self._stat_scale=fit_stat_scale_cuda(transformed,ids,self.clock.guard)
        return deepcopy(self._stat_scale)

    def stats_rows(self,rows,side,scale=None,*,split,device='cuda:0',dtype=None):
        import torch
        c.require(str(device).startswith('cuda') and torch.cuda.is_available(),'CUDA statistics input required')
        dtype=torch.float32 if dtype is None else dtype
        c.require(dtype==torch.float32,'fusion STAT178 input uses canonical FP32')
        fitted=self.fit_stat_scale() if self._stat_scale is None else self._stat_scale
        scale=fitted if scale is None else scale
        c.require(scale==fitted,'fixed shared train-post scale for both sides')
        scale_hash=c.digest(scale);mu=np.asarray(scale['mu'],dtype=np.float64);sigma=np.asarray(scale['scale'],dtype=np.float64)
        result=[]
        with self._batch_events('q4_f1_stat_batch'):
            for row in rows:
                raw=self.stats_raw(row,side,split=split)  # authorization before encoded cache too
                key=row['session_id'],side,scale_hash,str(device)
                if key not in self.stat_encoded:
                    value=(features.transforms(raw)-mu)/sigma
                    c.require(np.isfinite(value).all(),'finite untruncated once-standardized statistics')
                    self.stat_encoded[key]=torch.as_tensor(value,device=device,dtype=dtype)
                result.append(self.stat_encoded[key])
        return torch.stack(result)

    def input_references(self,require_pre=False):
        c.require(type(require_pre) is bool and (not require_pre or (self.arm=='Full-P' and self.phase=='A')),
                  'only paired A can bind numerical pre references')
        fields={};statistics={};events={};counts={}
        with self._batch_events('q4_f1_training_input_identity'):
            for row in self.train:
                for side in (('pre','post') if require_pre else ('post',)):
                    sid=row['session_id'];self.get(row,side);self.stats_raw(row,side)
                    for kind in ('complete','selected','summary'):
                        fields[f'{sid}.{side}.{kind}']=deepcopy(self.raw_cache_refs[f'{sid}.{side}.{kind}'])
                    statistics[sid+'.'+side]=deepcopy(self.stat_refs[sid+'.'+side]);source=self._stat_source(row,side)
                    events[sid+'.'+side]=dict(path=source['path'],sha256=source['sha256']);counts[sid+'.'+side]=source['rows']
        return dict(raw_cache_refs=fields,stat_cache_refs=statistics,stat_event_refs=events,stat_event_rows=counts,
            stat_schema_sha256=features.SCHEMA_SHA256,inventory=EVENT_INVENTORY,
            training_numeric_sides=['pre','post'] if require_pre else ['post'],
            stat_scale_sha256=c.digest(self.fit_stat_scale()))

    input_refs=input_references
    training_refs=input_references

    def batch_rows(self,rows,side,codec,*,split,pipeline_state=None):
        c.require(pipeline_state is None and split in ('train','validation'),'no outer-test fusion input interface')
        self._check_codec(codec)
        with self._batch_events('q4_f1_same_side_fusion_batch'):
            view,ci,cv=super().batch_rows(rows,side,codec,split=split,pipeline_state=None)
            view['stat178']=self.stats_rows(rows,side,split=split)
        return view,ci,cv

    def set_validation_seal(self,reference):
        from .runtime import POLICY
        c.require(POLICY.get('production_authorized') is True and POLICY.get('validation_numeric_authorized') is True,
                  'pilot cannot authorize query numerical reads or reuse an old model seal')
        reference=_canonical(reference)
        c.require((ROOT/reference['path']).absolute().is_relative_to(OUT),'current fusion model-seal namespace')
        value=_read(reference);expected={f'{method}-i{inner}' for method in METHOD_ARMS for inner in (2,3,4)}
        c.require(value.get('passed') is True and value.get('schema')==MODEL_SEAL_SCHEMA
                  and set(value.get('models',{}))==expected,'all six new fusion classifiers sealed')
        for key,ref in value['models'].items():
            endpoint=_read(ref);context=endpoint['identity_context'];method,inner=key.split('-i');inner=int(inner)
            c.require(endpoint['passed'] and endpoint['production_complete'] and endpoint['physical_B_updates']==200
                      and context['arm']==METHOD_ARMS[method] and context['inner_repeat']==inner
                      and context['scope_id']==SCOPE and context['points']==[100]
                      and endpoint['identity_sha256']==c.digest(context),'qualified complete same-role fusion B100')
        if self._validation_ref is not None:c.require(reference==self._validation_ref,'immutable fusion validation barrier')
        self._validation_ref=reference;self._validation_record=value;return reference

    def authorize_test(self,pipeline_state):
        raise RuntimeError('Q4-F1 source-only experiment never authorizes outer-test values')


VisitReader=Q4F1Reader
