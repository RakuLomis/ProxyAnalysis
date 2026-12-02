"""BN1 P3 training-side packets and all-models-gated inner validation.

The P3 namespace is independent of Q3/Q4/BN1-P0--P2.  Historical raw authority
functions are metadata-only imports, not an activation of historical readers.
No outer-test or STAT178 interface exists.  Pre is available only to paired
Stage A on the current legal training members.
"""
from __future__ import annotations

from contextlib import nullcontext
from copy import deepcopy
from pathlib import Path

from eval.proxytracer_ptt_full import cache, common as c, field_codec
from eval.proxytracer_ptt_full.schedules import require_read
from eval.proxytracer_ptt_full.visit_data import Reader as FieldReader

ROOT=c.ROOT
OUT=ROOT/'outputs/proxytracer-ptt-full/bn1/p3/run-01'
SCOPE='S1-DOM-vless-1'
VALIDATION_SEAL_SCHEMA='PTT-BN1-P3-models-sealed-v1'
METHOD_ARMS={'FS':'Full-SUP','FP':'Full-P'}


def _canonical(reference):
    c.require(isinstance(reference,dict) and set(reference)=={'path','sha256'},
              'canonical BN1-P3 workspace artifact reference')
    path=reference['path'].replace('\\','/');relative=Path(path)
    c.require(not relative.is_absolute() and '..' not in relative.parts and ':' not in path
              and isinstance(reference['sha256'],str) and len(reference['sha256'])==64,
              'relative BN1-P3 path and complete SHA256')
    return dict(path=path,sha256=reference['sha256'])


def _read(reference):
    value=_canonical(reference)
    return c.read(ROOT/value['path'],value['sha256'])


def raw_sources():
    from eval.proxytracer_ptt_bn1.reader import raw_sources as previous_authority
    return previous_authority()


def _compatibility():
    from eval.proxytracer_ptt_bn1.reader import _compatibility as previous_compatibility
    return previous_compatibility()


class P3Reader(FieldReader):
    def __init__(self,book,scope_id,inner_repeat,arm,clock):
        c.require(c.OUT==OUT,'independent BN1-P3 namespace must be active')
        c.require(scope_id==SCOPE and inner_repeat in (2,3,4)
                  and arm in METHOD_ARMS.values(),'only three registered BN1-P3 inner roles')
        super().__init__(book,scope_id,inner_repeat,arm,clock)
        c.require(self.scope['deployment']=='vless' and self.scope['fold']==1,
                  'same VLESS DOM outer repetition one')
        self.byid={row['session_id']:row for row in book['visits']}
        self.test=[self.byid[sid] for sid in self.scope['test']]  # metadata only
        self.phase='A' if arm=='Full-P' else 'B'
        self.certificates={};self.raw_cache_refs={};self.source_authorities={}
        self._compat=_compatibility();self._validation_ref=None;self._validation_record=None

    def _batch_events(self,operation):
        method=getattr(self.clock,'batch_events',None)
        return nullcontext() if method is None else method(operation)

    def set_phase(self,phase):
        c.require(phase in ('A','B') and (phase!='A' or self.arm=='Full-P'),
                  'explicit BN1-P3 paired-A or post-B phase')
        self.phase=phase
        return self

    def _check_validation_seal(self):
        c.require(self._validation_ref is not None and self._validation_record is not None,
                  'all six P3 models must be sealed before any inner validation value')
        c.require(_read(self._validation_ref)==self._validation_record,
                  'unchanged authenticated six-model P3 validation barrier')

    def set_validation_seal(self,reference):
        reference=_canonical(reference)
        c.require((ROOT/reference['path']).absolute().is_relative_to(OUT),
                  'validation barrier must belong to current P3 namespace')
        value=_read(reference)
        c.require(value.get('schema')==VALIDATION_SEAL_SCHEMA and value.get('passed') is True
                  and isinstance(value.get('models'),dict) and len(value['models'])==6,
                  'complete original six-model BN1-P3 barrier')
        expected={f'{method}-i{inner}':(method,inner) for method in METHOD_ARMS for inner in (2,3,4)}
        found=set()
        for key,endpoint_ref in value['models'].items():
            c.require(key in expected and key not in found,'all and only six unique P3 method/inner endpoints')
            found.add(key);method,inner=expected[key];endpoint=_canonical(endpoint_ref)
            c.require((ROOT/endpoint['path']).absolute().is_relative_to(OUT),
                      'P3 endpoint belongs to new source-frozen namespace')
            complete=_read(endpoint)
            context=complete.get('identity_context',complete.get('context',{}))
            c.require(complete.get('passed') is True and context.get('scope_id')==SCOPE
                      and context.get('inner_repeat')==inner
                      and context.get('arm')==METHOD_ARMS[method],
                      'qualified endpoint matches the exact six-model role')
            train_ids=[sid for sid in self.scope['train'] if self.byid[sid]['repetition']!=inner]
            c.require(context.get('schema')=='PTT-BN1-P3-B-identity-v1'
                      and context.get('train_ids')==train_ids and context.get('points')==[100]
                      and complete.get('production_complete') is True
                      and complete.get('physical_B_updates')==200
                      and complete.get('identity_sha256')==c.digest(context)
                      and '100' in complete.get('snapshots',{}),
                      'qualified fixed B100 production endpoint and exact training identity')
            snapshot=_canonical(complete['snapshots']['100'])
            c.require((ROOT/snapshot['path']).absolute().is_relative_to(OUT),
                      'fixed-statistic B100 snapshot belongs to current P3 producer')
        c.require(found==set(expected),'all six P3 final models before validation')
        if self._validation_ref is not None:
            c.require(self._validation_ref==reference and self._validation_record==value,
                      'one immutable P3 validation barrier')
        self._validation_ref=deepcopy(reference);self._validation_record=deepcopy(value)
        self.clock.event('bn1_p3_validation_barrier',scope_id=self.scope['id'],inner_repeat=self.inner_repeat,
                         arm=self.arm,models=6,seal=reference,outer_test_reads=0)
        return reference

    def _authorize(self,row,side,split):
        sid=row.get('session_id')
        c.require(sid in self.byid and row==self.byid[sid],'canonical unchanged BN1-P3 parent')
        c.require(split in ('train','validation') and side in ('pre','post'),
                  'BN1-P3 has no outer-test numerical permission')
        require_read(self.capability,arm=self.arm,side=side,session_id=sid,split=split)
        c.require(side=='post' or (split=='train' and self.arm=='Full-P' and self.phase=='A'),
                  'pre is only current-role paired Stage A, never post B or validation')
        if split=='validation':
            c.require(side=='post' and self.phase=='B','inner validation is frozen post-only B inference')
            self._check_validation_seal()
        self.clock.guard()
        return sid

    def get(self,row,side,*,split='train'):
        sid=self._authorize(row,side,split);key=sid,side
        hit=key in self.packages
        if not hit:
            source=raw_sources().get(key)
            c.require(source is not None,'existing certified field source required; no native capture extraction')
            certificate=_read(source['complete_ref'])
            c.require(certificate==source['certificate'] and certificate['passed']
                      and certificate['session_id']==sid and certificate['side']==side,
                      'unchanged certified P3 field source')
            c.require(certificate['input']==self.book['captures'][sid][side]
                      and certificate['window']==[row['start_ns'],row['end_ns']]
                      and certificate['compatibility']==self._compat,
                      'same field capture/window/extraction contract')
            selected=certificate['files']['selected'];summary_ref=certificate['files']['summary']
            package=_read(selected);summary=_read(summary_ref)
            cache._quality(certificate,summary)
            c.require(package['session_id']==sid and package['side']==side,'same exact selected parent and side')
            self.packages[key],self.certificates[key]=package,certificate
            self.source_authorities[key]=deepcopy(source['authority'])
            for kind,reference in (('complete',source['complete_ref']),('selected',selected),('summary',summary_ref)):
                self.raw_cache_refs[f'{sid}.{side}.{kind}']=_canonical(reference)
        self.clock.event('bn1_p3_field_projection',scope_id=self.scope['id'],inner_repeat=self.inner_repeat,
            arm=self.arm,phase=self.phase,session_id=sid,side=side,split=split,cache_hit=hit,
            source=self.raw_cache_refs.get(f'{sid}.{side}.complete'),validation_seal=self._validation_ref
            if split=='validation' else None,outer_test_reads=0)
        return self.packages[key]

    def _check_codec(self,codec):
        c.require(isinstance(codec,dict) and codec.get('train_post_ids')==sorted(r['session_id'] for r in self.train),
                  'same role training-post-only field codec')

    def prepare_raw(self,require_pre=False):
        c.require(type(require_pre) is bool and (not require_pre or (self.arm=='Full-P' and self.phase=='A')),
                  'pre preparation only belongs to paired A')
        with self._batch_events('bn1_p3_prepare_training_fields'):
            post={row['session_id']:self.get(row,'post') for row in self.train}
            if require_pre:
                for row in self.train:self.get(row,'pre')
        codec=field_codec.fit(post,[r['session_id'] for r in self.train])
        self._check_codec(codec)
        return codec

    def input_refs(self,require_pre=False):
        c.require(type(require_pre) is bool and (not require_pre or (self.arm=='Full-P' and self.phase=='A')),
                  'only authorized paired A can bind training pre identity')
        result={}
        with self._batch_events('bn1_p3_training_input_identity'):
            for row in self.train:
                for side in (('pre','post') if require_pre else ('post',)):
                    sid=row['session_id'];self.get(row,side)
                    for kind in ('complete','selected','summary'):
                        key=f'{sid}.{side}.{kind}';result[key]=deepcopy(self.raw_cache_refs[key])
        return result

    training_refs=input_refs

    def training_post_refs(self,codec=None):
        if codec is not None:self._check_codec(codec)
        return self.input_refs(False)

    def batch_rows(self,rows,side,codec,*,split,pipeline_state=None):
        c.require(split in ('train','validation') and pipeline_state is None,
                  'P3 field batch cannot open any outer-test inputs')
        self._check_codec(codec)
        with self._batch_events('bn1_p3_field_batch'):
            return super().batch_rows(rows,side,codec,split=split,pipeline_state=None)

    def authorize_test(self,pipeline_state):
        raise RuntimeError('BN1-P3 has no outer-test numerical capability')


VisitReader=P3Reader
