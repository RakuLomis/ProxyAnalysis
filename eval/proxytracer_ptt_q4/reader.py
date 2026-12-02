"""Role-owned Q4 field and full-W statistical projections.

This consumer opens previously certified selected packets, never captures.  The
old Q3 reader's *metadata* authority is reusable; its runtime and cache writer
are not.  Every numerical projection, including an in-memory hit, checks the
current side, member, split and phase before consulting either cache.
"""
from __future__ import annotations

from copy import deepcopy
from contextlib import nullcontext
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath

import pandas  # noqa: F401 -- preserve the certified native import ordering
import numpy as np
import pyarrow.parquet as pq

from eval.proxytracer_ptt_full import cache, common as c, field_codec
from eval.proxytracer_ptt_full.schedules import require_read
from eval.proxytracer_ptt_full.visit_data import Reader as FieldReader
from eval.proxytracer_baseline import features
from eval.proxytracer_stage1 import post_data

ROOT = c.ROOT
OUT = ROOT/'outputs/proxytracer-ptt-full/q4/run-01'
SCOPES = frozenset(('S1-DOM-vless-1', 'S1-URL-vless-1'))
Q3_COMPLETE = dict(path='outputs/proxytracer-ptt-full/q3/run-01/complete.json',
    sha256='7e8a239e49995f48e417e5c74d1f19878e82217a6f8cda29045bf00e67f75621')
EVENT_INVENTORY = dict(path='outputs/proxytracer-baseline/run-01/stat/pilot/a01/inventory.json',
    sha256='386040640770830c840408bda5a346e6969a16d35cccd0fbfe5735cb00710c9b')
EVENT_ROOT = PurePosixPath('outputs/extend-calibration-20260930/run-01/extraction-03/sessions')
_RAW_SOURCES = None
_EVENT_BOOK = None


def _canonical(reference):
    c.require(isinstance(reference, dict) and set(reference)=={'path', 'sha256'},
              'canonical Q4 workspace artifact reference')
    value=reference['path'].replace('\\', '/')
    relative=Path(value)
    c.require(not relative.is_absolute() and '..' not in relative.parts and ':' not in value
              and isinstance(reference['sha256'], str) and len(reference['sha256'])==64,
              'relative Q4 source and complete SHA256')
    return dict(path=value, sha256=reference['sha256'])


def _read(reference):
    value=_canonical(reference)
    return c.read(ROOT/value['path'], value['sha256'])


def raw_sources():
    """Certificate JSON only: Q3 train posts, Q1 test posts, Q2 train pre.

    Each authority was sealed before Q4.  No selected packet/summary/capture
    values are decoded while building this metadata index.
    """
    global _RAW_SOURCES
    if _RAW_SOURCES is not None:return _RAW_SOURCES
    from eval.proxytracer_ptt_q3.reader import historical_cache_index
    result=deepcopy(historical_cache_index())
    previous=_read(Q3_COMPLETE)
    c.require(previous['passed'] is True, 'completed unchanged Q3 coordinator')
    dom_ref=previous['modules']['DOM'];dom=_read(dom_ref)
    endpoint_ref=dom['models']['PV'];endpoint=_read(endpoint_ref)
    context=endpoint['identity_context'];raw=context['raw_cache_refs'];count=0
    c.require(endpoint['production_complete'] and context['arm']=='Full-P'
              and context['inner_repeat'] is None, 'Q3 completed final producer')
    for key,ref in raw.items():
        if not key.endswith('.post.complete'):continue
        sid=key[:-len('.post.complete')];certificate=_read(ref)
        old=result[sid, 'post']['certificate']
        c.require(sid in context['train_ids'] and certificate['passed']
                  and certificate['side']=='post' and certificate['session_id']==sid,
                  'Q3 original training-only post certificate')
        c.require(certificate['input']==old['input'] and certificate['window']==old['window']
                  and certificate['compatibility']==old['compatibility'], 'same historical field observation')
        for name in ('selected', 'summary'):
            c.require(certificate['files'][name]==raw[sid+'.post.'+name]
                      and certificate['files'][name]['sha256']==old['files'][name]['sha256'],
                      'same exact selected/summary bytes in certified Q3 bridge')
        result[sid, 'post']=dict(certificate=certificate, complete_ref=_canonical(ref),
            authority=dict(kind='Q3_sealed_train_post', root=Q3_COMPLETE,
                           module=dom_ref, endpoint=endpoint_ref, complete=ref))
        count+=1
    c.require(count==90 and sum(k[1]=='post' for k in result)==120
              and sum(k[1]=='pre' for k in result)==90, 'all existing VLESS post and legal train pre')
    _RAW_SOURCES=result
    return result


def event_inventory():
    """Pinned B1/Stage2 inventory; returns metadata only."""
    global _EVENT_BOOK
    if _EVENT_BOOK is None:
        value=_read(EVENT_INVENTORY)
        c.require(value['passed'] and len(value['by_id'])==480 and len(value['scopes'])==40,
                  'authenticated unchanged full-W inventory')
        _EVENT_BOOK=value
    return _EVENT_BOOK


def _compatibility():
    # Pure extractor/schema identity calculation; no extractor execution.
    from eval.proxytracer_ptt_q3.reader import _compatibility as previous_compatibility
    return previous_compatibility()


def fit_stat_scale_numpy(transformed, train_post_ids):
    """B1 population std policy, implemented independently of its old runtime."""
    x=np.asarray(transformed, dtype=np.float64)
    ids=sorted(train_post_ids)
    c.require(x.ndim==2 and x.shape==(len(ids), 178) and len(ids)==len(set(ids))
              and len(ids)>0 and np.isfinite(x).all(), 'finite unique train-post statistical rows')
    mu=x.mean(0);std=x.std(0, ddof=0)
    scale=np.where(std==0., 1., np.maximum(std, 1e-3))
    return dict(schema='PTT-Q4-STAT178-post-scale-v1', schema_sha256=features.SCHEMA_SHA256,
        train_post_ids=ids, semantic_transforms='108 log1p; 70 identity',
        constant_scale=1., nonconstant_floor=.001, mu=mu.tolist(), scale=scale.tolist(),
        fit_side='post', ddof=0, clipping=False)


def fit_stat_scale_cuda(transformed, train_post_ids, guard=lambda:None):
    """Use the original B1 CUDA64 reduction, including exact std==0 branch."""
    import torch
    from eval.proxytracer_baseline import linear
    guard();reference=fit_stat_scale_numpy(transformed,train_post_ids)
    c.require(torch.cuda.is_available(), 'canonical statistical scale requires CUDA')
    c.require(getattr(linear.c,'_clock',None) is None,
              'old B1 runtime must remain inactive during pure scaler reuse')
    x=torch.as_tensor(np.asarray(transformed,dtype=np.float64),device='cuda:0',dtype=torch.float64)
    mu,scale=linear.fit_scaler(x)
    gpu_mu=mu.cpu().numpy();gpu_scale=scale.cpu().numpy()
    cpu_scale=np.asarray(reference['scale'],dtype=np.float64)
    cpu_std=np.asarray(transformed,dtype=np.float64).std(0,ddof=0)
    gpu_std=x.std(0,unbiased=False).cpu().numpy()
    reference.update(mu=gpu_mu.tolist(),scale=gpu_scale.tolist(),
        reduction='original B1 linear.fit_scaler CUDA float64',
        numpy_reference_max_abs_mu=float(np.max(np.abs(gpu_mu-np.asarray(reference['mu'])))),
        numpy_reference_max_abs_scale=float(np.max(np.abs(gpu_scale-cpu_scale))),
        numpy_reference_constant_branch_differences=np.flatnonzero((cpu_std==0)!=(gpu_std==0)).tolist())
    guard();return reference


class Q4Reader(FieldReader):
    def __init__(self, book, scope_id, inner_repeat, arm, clock):
        c.require(c.OUT==OUT, 'Q4 runtime owns all new output')
        c.require(scope_id in SCOPES and arm in ('Full-SUP', 'Full-P'), 'registered Q4 task and arm')
        super().__init__(book, scope_id, inner_repeat, arm, clock)
        c.require(self.scope['deployment']=='vless' and self.scope['fold']==1,
                  'Q4 VLESS outer repetition one')
        self.byid={row['session_id']:row for row in book['visits']}
        self.test=[self.byid[sid] for sid in self.scope['test']]
        self.phase='A' if arm=='Full-P' else 'B'
        self.certificates={};self.raw_cache_refs={};self.stat_cache={};self.stat_refs={}
        self._compat=_compatibility();self._test_seal=None
        self._stat_scale=None

    def set_phase(self, phase):
        c.require(phase in ('A', 'B', 'diagnostic') and (phase!='A' or self.arm=='Full-P'),
                  'Q4 explicit A/B/frozen diagnostic phase')
        self.phase=phase
        return self

    def _authorize(self, row, side, split):
        sid=row.get('session_id')
        c.require(sid in self.byid and row==self.byid[sid], 'canonical unchanged parent metadata')
        require_read(self.capability, arm=self.arm, side=side, session_id=sid, split=split)
        c.require(side=='post' or (self.arm=='Full-P' and self.phase=='A' and split=='train'),
                  'Q4 pre is only paired A training, never B or diagnostic')
        if split=='test':
            c.require(side=='post' and self.phase=='B' and self._test_seal is not None
                      and self.capability.models_sealed, 'Q4 test post needs authenticated model barrier')
        self.clock.guard()
        return sid

    def get(self, row, side, *, split='train'):
        sid=self._authorize(row, side, split);key=sid, side
        hit=key in self.packages
        if not hit:
            source=raw_sources().get(key)
            c.require(source is not None, 'existing certified field source required; no native extraction')
            certificate=_read(source['complete_ref'])
            c.require(certificate==source['certificate'] and certificate['passed']
                      and certificate['session_id']==sid and certificate['side']==side,
                      'unchanged exact historical raw producer certificate')
            c.require(certificate['input']==self.book['captures'][sid][side]
                      and certificate['window']==[row['start_ns'],row['end_ns']]
                      and certificate['compatibility']==self._compat, 'same capture/window/extractor schema')
            selected=certificate['files']['selected'];summary_ref=certificate['files']['summary']
            # Unconsumed full raw-field/TLS artifacts remain references.  Only
            # selected and summary values belong to this numerical consumer.
            package=_read(selected);summary=_read(summary_ref)
            cache._quality(certificate, summary)
            c.require(package['session_id']==sid and package['side']==side,
                      'selected packet parent and observed side')
            self.packages[key],self.certificates[key]=package,certificate
            for kind,ref in (('complete',source['complete_ref']),('selected',selected),('summary',summary_ref)):
                self.raw_cache_refs[f'{sid}.{side}.{kind}']=_canonical(ref)
        self.clock.event('q4_field_projection', scope=self.scope['id'], inner_repeat=self.inner_repeat,
            arm=self.arm, phase=self.phase, split=split, session_id=sid, side=side, cache_hit=hit,
            source=self.raw_cache_refs.get(f'{sid}.{side}.complete'))
        return self.packages[key]

    def prepare_raw(self, require_pre=False):
        c.require(not require_pre or (self.arm=='Full-P' and self.phase=='A'),
                  'only explicit paired A can prepare train pre')
        with self._batch_events('q4_prepare_raw_batch'):
            for row in self.train:
                self.get(row, 'post')
                if require_pre:self.get(row, 'pre')
            return field_codec.fit({r['session_id']:self.get(r,'post') for r in self.train},
                                   [r['session_id'] for r in self.train])

    def _batch_events(self, operation):
        # Batch only persistence, never authorization or event creation.  The
        # real clock must seal the complete row roster before context exit.
        method=getattr(self.clock,'batch_events',None)
        return nullcontext() if method is None else method(operation)

    def _stat_source(self, row, side):
        previous=event_inventory();sid=row['session_id']
        c.require(self.scope['id'] in previous['scopes'], 'same historical statistical scope')
        oldscope=previous['scopes'][self.scope['id']]
        c.require(oldscope['train']==self.scope['train'] and oldscope['test']==self.scope['test']
                  and oldscope['classes']==self.scope['classes'], 'same field/statistics parent split and label set')
        oldrow=previous['by_id'][sid]
        c.require(all(oldrow[name]==row[name] for name in
            ('session_id','protocol','content_id','repetition','start_ns','end_ns')),
            'same canonical statistical parent and observation window')
        source=previous['event_refs'][sid][side]
        c.require(source['path']==(EVENT_ROOT/sid/(side+'-W-events.parquet')).as_posix()
                  and type(source['rows']) is int and source['rows']>0,
                  'canonical full same-side W events')
        if side=='post' and 'post_events' in row:
            observed=row['post_events']
            c.require({key:observed[key] for key in ('path','sha256','rows')}==source,
                      'field inventory post event core authority agrees')
            if 'columns' in observed:
                c.require(tuple(observed['columns'])==tuple(post_data.EVENT_SCHEMA),
                          'field inventory post event schema agrees')
        return source

    def stats_raw(self, row, side, *, split='train'):
        sid=self._authorize(row, side, split)
        source=self._stat_source(row, side)
        key=sid, side, source['sha256'], features.SCHEMA_SHA256
        hit=key in self.stat_cache
        if not hit:
            folder=OUT/'stat-cache'/sid/side
            complete_path=folder/'complete.json'
            if c.fs(complete_path).exists():
                complete=c.read(complete_path)
                c.require(complete['passed'] and complete['source']==source
                          and complete['schema_sha256']==features.SCHEMA_SHA256
                          and complete['window']==[row['start_ns'], row['end_ns']]
                          and complete['inventory']==EVENT_INVENTORY,
                          'same persistent statistic source and schema')
                value=_read(complete['raw'])
                c.require(value['session_id']==sid and value['side']==side,
                          'same persistent statistic parent/side')
                raw=np.asarray(value['raw178'], dtype=np.float64)
                reference=c.desc(complete_path)
            else:
                payload=c.fs(ROOT/source['path']).read_bytes()
                c.require(sha256(payload).hexdigest()==source['sha256'], 'original full-W event bytes')
                stream=pq.ParquetFile(BytesIO(payload))
                c.require(stream.schema_arrow.names==list(post_data.EVENT_SCHEMA)
                          and stream.metadata.num_rows==source['rows'], 'original full-W schema and count')
                table=stream.read(columns=list(post_data.EVENT_COLUMNS))
                c.require(all(column.null_count==0 for column in table.columns), 'non-null physical W event fields')
                arrays=tuple(column.to_numpy() for column in table.columns)
                t=arrays[0]
                c.require(np.all((t>=row['start_ns']) & (t<row['end_ns'])), 'half-open canonical W window')
                raw=features.from_arrays(*arrays)
                w6=features.w6_from_arrays(*arrays)
                replay=np.asarray(post_data.replay(table,row['start_ns'],row['end_ns']),dtype=np.float64)
                c.require(np.array_equal(w6,replay), 'independent exact W6 replay')
                raw_ref=c.put(folder/'raw.json',dict(session_id=sid,side=side,raw178=raw.tolist(),w6=w6.tolist()))
                reference=c.put(complete_path,dict(passed=True,session_id=sid,side=side,
                    source=deepcopy(source),inventory=EVENT_INVENTORY,
                    window=[row['start_ns'],row['end_ns']],schema_sha256=features.SCHEMA_SHA256,
                    raw=raw_ref,numeric_event_rows=source['rows'],W6_exact_replay=True,
                    positive_payload_only=True,raw_capture_reads=0))
            c.require(raw.shape==(178,) and np.isfinite(raw).all() and (raw>=0).all(),
                      'finite nonnegative raw statistic projection')
            self.stat_cache[key]=raw
            self.stat_refs[f'{sid}.{side}']=reference
        self.clock.event('q4_stat_projection',scope=self.scope['id'],inner_repeat=self.inner_repeat,
            arm=self.arm,phase=self.phase,split=split,session_id=sid,side=side,source=source,
            schema_sha256=features.SCHEMA_SHA256,cache_hit=hit,numeric_event_rows=source['rows'])
        return self.stat_cache[key].copy()

    def fit_stat_scale(self):
        """Only current train-post values can fit the shared cross-side scale."""
        ids=sorted(r['session_id'] for r in self.train)
        rows=[self.byid[sid] for sid in ids]
        with self._batch_events('q4_stat_scale_train_post_batch'):
            x=np.stack([features.transforms(self.stats_raw(row,'post')) for row in rows])
        scale=fit_stat_scale_cuda(x,ids,self.clock.guard)
        if self._stat_scale is not None:
            c.require(self._stat_scale==scale, 'immutable exact same-role post statistical scale')
        self._stat_scale=deepcopy(scale)
        return scale

    def input_references(self, require_pre=False):
        """Authenticate exactly the currently permitted training input set.

        This is a numerical operation: selected fields/statistics are actually
        projected under the current capability before their references enter
        an endpoint identity.  The returned references never assume copied
        Q4 field-cache files exist.
        """
        with self._batch_events('q4_input_reference_batch'):
            return self._input_references(require_pre)

    def _input_references(self, require_pre):
        c.require(not require_pre or (self.arm=='Full-P' and self.phase=='A'),
                  'training pre identity only from explicit paired A')
        fields={};statistics={};events={};counts={}
        for row in self.train:
            for side in (('post','pre') if require_pre else ('post',)):
                sid=row['session_id'];self.get(row,side);self.stats_raw(row,side)
                for kind in ('complete','selected','summary'):
                    fields[f'{sid}.{side}.{kind}']=deepcopy(self.raw_cache_refs[f'{sid}.{side}.{kind}'])
                statistics[f'{sid}.{side}']=deepcopy(self.stat_refs[f'{sid}.{side}'])
                source=self._stat_source(row,side)
                events[f'{sid}.{side}']=dict(path=source['path'],sha256=source['sha256'])
                counts[f'{sid}.{side}']=source['rows']
        return dict(raw_cache_refs=fields,stat_cache_refs=statistics,stat_event_refs=events,
            stat_event_rows=counts,stat_schema_sha256=features.SCHEMA_SHA256,
            inventory=EVENT_INVENTORY,training_numeric_sides=['pre','post'] if require_pre else ['post'])

    def stats_rows(self, rows, side, scale, *, split, device='cuda:0', dtype=None):
        with self._batch_events('q4_stat_batch'):
            return self._stats_rows(rows,side,scale,split=split,device=device,dtype=dtype)

    def _stats_rows(self, rows, side, scale, *, split, device, dtype):
        import torch
        dtype=torch.float32 if dtype is None else dtype
        c.require(str(device).startswith('cuda') and torch.cuda.is_available(), 'Q4 neural statistics require CUDA')
        c.require(dtype in (torch.float32,torch.float64) and isinstance(scale,dict)
                  and scale['schema']=='PTT-Q4-STAT178-post-scale-v1'
                  and scale['schema_sha256']==features.SCHEMA_SHA256
                  and scale['train_post_ids']==sorted(r['session_id'] for r in self.train)
                  and scale['fit_side']=='post' and scale['clipping'] is False,
                  'same-role training-post statistical scale')
        # Seal a numerical scale to the actual current train-post fit, rather
        # than trusting a caller's otherwise plausible member list.
        if self._stat_scale is None:self.fit_stat_scale()
        c.require(scale==self._stat_scale, 'caller scale equals independently replayed train-post fit')
        x=np.stack([features.transforms(self.stats_raw(row,side,split=split)) for row in rows])
        mu=np.asarray(scale['mu'],dtype=np.float64);std=np.asarray(scale['scale'],dtype=np.float64)
        c.require(mu.shape==std.shape==(178,) and np.isfinite(mu).all()
                  and np.isfinite(std).all() and (std>0).all(), 'finite explicit statistical coordinates')
        z=(x-mu)/std
        c.require(np.isfinite(z).all(), 'finite nonclipped standardized statistics')
        return torch.as_tensor(z,device=device,dtype=dtype)

    def batch_rows(self, rows, side, codec, *, split, pipeline_state=None):
        if split=='test':self.authorize_test(pipeline_state)
        with self._batch_events('q4_field_batch'):
            return super().batch_rows(rows,side,codec,split=split,pipeline_state=pipeline_state)

    def authorize_test(self, pipeline_state):
        from eval.proxytracer_ptt_full.pipeline import PipelineState
        c.require(type(pipeline_state) is PipelineState and self.phase=='B',
                  'real Q4 inference-phase model barrier before test projections')
        configuration=pipeline_state.contract['configuration']
        allowed=configuration.get('scope_ids',[configuration.get('scope_id')])
        c.require(self.scope['id'] in allowed, 'test barrier owns current role')
        home=Path(pipeline_state.home) if hasattr(pipeline_state,'home') else None
        c.require(home is not None and home.absolute().is_relative_to(OUT), 'model barrier belongs to Q4 namespace')
        self._test_seal=pipeline_state.authorize('test_post')
        self.capability=replace(self.capability,models_sealed=True)
        return self._test_seal


VisitReader=Q4Reader
