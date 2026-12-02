"""Independent BN1 post-only raw-field consumer for the P0--P2 pilot.

No Q3/Q4 runtime is activated and no legacy namespace is rebound.  Only the
historical raw-cache metadata authority is reused.  This pilot reader cannot
open pre or outer-test values, even if handed a model barrier or warm cache.
"""
from __future__ import annotations

from contextlib import nullcontext
from copy import deepcopy
from pathlib import Path

from eval.proxytracer_ptt_full import cache, common as c, field_codec
from eval.proxytracer_ptt_full.schedules import require_read
from eval.proxytracer_ptt_full.visit_data import Reader as FieldReader

ROOT=c.ROOT
OUT=ROOT/'outputs/proxytracer-ptt-full/bn1/run-01'
SCOPE='S1-DOM-vless-1'


def _canonical(reference):
    c.require(isinstance(reference,dict) and set(reference)=={'path','sha256'},
              'canonical BN1 historical artifact reference')
    path=reference['path'].replace('\\','/');relative=Path(path)
    c.require(not relative.is_absolute() and '..' not in relative.parts and ':' not in path
              and isinstance(reference['sha256'],str) and len(reference['sha256'])==64,
              'relative BN1 source and complete SHA256')
    return dict(path=path,sha256=reference['sha256'])


def _read(reference):
    value=_canonical(reference)
    return c.read(ROOT/value['path'],value['sha256'])


def raw_sources():
    """Pure historical certificate index; no numeric packet or capture read."""
    from eval.proxytracer_ptt_q4.reader import raw_sources as previous_authority
    return previous_authority()


def _compatibility():
    from eval.proxytracer_ptt_q4.reader import _compatibility as previous_compatibility
    return previous_compatibility()


class BN1Reader(FieldReader):
    def __init__(self,book,scope_id,inner_repeat,arm,clock):
        c.require(c.OUT==OUT,'independent BN1 output namespace must be active')
        c.require(scope_id==SCOPE and inner_repeat in (None,2,3,4)
                  and arm in ('Full-SUP','Full-P'),'registered BN1 DOM pilot member/arm')
        super().__init__(book,scope_id,inner_repeat,arm,clock)
        c.require(self.scope['deployment']=='vless' and self.scope['fold']==1,
                  'BN1 VLESS outer repetition one')
        self.byid={r['session_id']:r for r in book['visits']}
        self.test=[self.byid[sid] for sid in self.scope['test']]  # metadata only
        self.certificates={};self.raw_cache_refs={};self.source_authorities={}
        self._compat=_compatibility()

    def _authorize(self,row,side,split):
        sid=row.get('session_id')
        c.require(sid in self.byid and row==self.byid[sid], 'canonical BN1 parent metadata')
        c.require(side=='post' and split in ('train','validation'),
                  'BN1 P0--P2 permits train/inner-validation post only; all pre/outer test forbidden')
        require_read(self.capability,arm=self.arm,side=side,session_id=sid,split=split)
        self.clock.guard()
        return sid

    def _batch_events(self,operation):
        method=getattr(self.clock,'batch_events',None)
        return nullcontext() if method is None else method(operation)

    def get(self,row,side,*,split='train'):
        sid=self._authorize(row,side,split);key=sid,side
        hit=key in self.packages
        if not hit:
            source=raw_sources().get(key)
            c.require(source is not None,'existing certified BN1 post fields required; no capture extraction')
            certificate=_read(source['complete_ref'])
            c.require(certificate==source['certificate'] and certificate['passed']
                      and certificate['session_id']==sid and certificate['side']=='post',
                      'exact unchanged historical post certificate')
            c.require(certificate['input']==self.book['captures'][sid]['post']
                      and certificate['window']==[row['start_ns'],row['end_ns']]
                      and certificate['compatibility']==self._compat,
                      'same certified BN1 field source/window/extraction contract')
            selected=certificate['files']['selected'];summary_ref=certificate['files']['summary']
            package=_read(selected);summary=_read(summary_ref)
            cache._quality(certificate,summary)
            c.require(package['session_id']==sid and package['side']=='post',
                      'selected post field package belongs to requested parent')
            self.packages[key],self.certificates[key]=package,certificate
            self.source_authorities[key]=deepcopy(source['authority'])
            for kind,reference in (('complete',source['complete_ref']),('selected',selected),('summary',summary_ref)):
                self.raw_cache_refs[f'{sid}.post.{kind}']=_canonical(reference)
        self.clock.event('bn1_post_field_projection',scope_id=self.scope['id'],inner_repeat=self.inner_repeat,
            arm=self.arm,session_id=sid,side='post',split=split,cache_hit=hit,
            source=self.raw_cache_refs.get(f'{sid}.post.complete'),pre_reads=0,outer_test_reads=0)
        return self.packages[key]

    def _check_codec(self,codec):
        c.require(isinstance(codec,dict) and codec.get('train_post_ids')==sorted(r['session_id'] for r in self.train),
                  'BN1 codec must belong exactly to current training post members')

    def prepare_raw(self,require_pre=False):
        c.require(require_pre is False,'BN1 finite pilot has no pre permission')
        with self._batch_events('bn1_prepare_training_post'):
            packages={row['session_id']:self.get(row,'post') for row in self.train}
        codec=field_codec.fit(packages,[r['session_id'] for r in self.train])
        self._check_codec(codec)
        return codec

    def training_post_refs(self,codec=None):
        if codec is not None:self._check_codec(codec)
        result={}
        with self._batch_events('bn1_training_post_identity'):
            for row in self.train:
                sid=row['session_id'];self.get(row,'post')
                for kind in ('complete','selected','summary'):
                    key=f'{sid}.post.{kind}';result[key]=deepcopy(self.raw_cache_refs[key])
        return result

    def batch_rows(self,rows,side,codec,*,split,pipeline_state=None):
        c.require(side=='post' and split in ('train','validation') and pipeline_state is None,
                  'BN1 pilot batch cannot authorize pre or outer-test inference')
        self._check_codec(codec)
        with self._batch_events('bn1_post_field_batch'):
            return super().batch_rows(rows,side,codec,split=split,pipeline_state=None)

    def authorize_test(self,pipeline_state):
        raise RuntimeError('BN1 P0--P2 does not authorize any outer-test numerical input')


VisitReader=BN1Reader
