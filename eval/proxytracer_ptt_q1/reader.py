"""Q1 post-only Reader with hash-authenticated historical raw cache bridges.

The old model weights are never consumed.  Only exact raw packet packages
whose certificates are reachable from the sealed engineering closeout may be
projected into this run, and only after current role/side permission checks.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import os

from eval.proxytracer_ptt_full import common as c,cache
from eval.proxytracer_ptt_full.schedules import require_read
from eval.proxytracer_ptt_full.visit_data import Reader
from .runtime import ROOT,OUT,OLD,OLD_CLOSEOUT_SHA,_read_ref

SCOPES=frozenset(('S1-DOM-vless-1','S1-URL-vless-1'))
_OLD_INDEX=None


def old_cache_index():
    """Metadata-only chain: old closeout -> roles/validation -> certificate."""
    global _OLD_INDEX
    if _OLD_INDEX is not None:return _OLD_INDEX
    closing=c.read(OLD/'engineering/partial-closeout-r1.json',OLD_CLOSEOUT_SHA)
    roles_ref=closing['files']['roles-complete.json']
    roles=_read_ref(roles_ref)
    c.require(roles['passed'],'historical raw certificate owner completed engineering')
    owner=next(row for row in roles['results'] if row['scope']=='S2-DOM-pooled-1' and row['arm']=='Full-SUP')
    complete=_read_ref(owner['complete'])
    refs=complete['identity_context']['raw_cache_refs']
    result={}
    for key,reference in refs.items():
        if not key.endswith('.post.complete'):continue
        sid=key[:-len('.post.complete')]
        certificate=_read_ref(reference)
        c.require(certificate['session_id']==sid and certificate['side']=='post','post certificate owner')
        c.require(certificate['files']['selected']==refs[f'{sid}.post.selected'] and
                  certificate['files']['summary']==refs[f'{sid}.post.summary'],'same explicitly locked raw refs')
        result[sid]=dict(certificate=certificate,complete_ref=reference,
            authority=dict(kind='historical_locked_complete_ref',root=roles_ref,owner=owner['complete'],complete=reference))
    validation_ref=closing['files']['validation-post-fields-complete.json']
    validation=_read_ref(validation_ref)
    c.require(validation['passed'] and validation['split']=='validation','historical post validation certificate bundle')
    for certificate in validation['results']:
        c.require(certificate['side']=='post','only post in historical validation bundle')
        sid=certificate['session_id']
        path=ROOT/Path(certificate['files']['selected']['path']).with_name('complete.json')
        c.require(path==OLD/'cache'/sid/'post/complete.json','canonical historical side namespace')
        # The authenticated bundle embeds the certificate but did not record a
        # complete-file byte digest.  Equality certifies its *content*; we never
        # mislabel a fresh byte digest as a historical receipt.
        actual=c.read(path)
        c.require(actual==certificate,'current complete JSON equals authenticated embedded certificate')
        reference=c.desc(path)
        c.require(sid not in result,'historical train/validation sources remain disjoint')
        result[sid]=dict(certificate=certificate,complete_ref=reference,
            authority=dict(kind='authenticated_embedded_certificate_equal',root=validation_ref,
                           certificate_semantic_sha256=c.digest(certificate),observed_complete=reference))
    c.require(len(result)==360,'exact historical training-post plus validation-post roster')
    _OLD_INDEX=result
    return result


def _compatibility():
    from eval.proxytracer_ptt_full import extract_fields_v2,extract_fields,tls_stream,packet_sampler,contract,tcp_control
    return dict(contract=c.digest(contract.definition()),tcp_control_policy='zero_window_probe_v1',
        source={name:c.file_hash(module.__file__) for name,module in (
            ('extract',extract_fields_v2),('tcp_base',extract_fields),('tls',tls_stream),
            ('sampler',packet_sampler),('tcp_control',tcp_control))})


def _copy_exact(source_ref,target,clock):
    clock.guard()
    c.require(c.file_hash(ROOT/source_ref['path'],clock.guard)==source_ref['sha256'],'authenticated source raw member')
    raw=c.fs(ROOT/source_ref['path']).read_bytes()
    c.fs(target.parent).mkdir(parents=True,exist_ok=True)
    with c.fs(target).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    c.require(c.file_hash(target,clock.guard)==source_ref['sha256'],'exact deterministic packet-copy readback')
    return c.desc(target)


class QReader(Reader):
    def __init__(self,book,scope_id,inner_repeat,arm,clock):
        c.require(scope_id in SCOPES and arm=='Full-SUP','Q1 exact scopes and sole supervised arm')
        c.require(inner_repeat is None or inner_repeat in (2,3,4),'Q1 exact inner/final choice')
        super().__init__(book,scope_id,inner_repeat,arm,clock)
        c.require(self.scope['deployment']=='vless' and self.scope['fold']==1,
                  'VLESS outer repeat one scope metadata')
        self.certificates={}
        self._compat=_compatibility()
        self._test_seal=None

    def _check(self,row,certificate,summary):
        c.require(certificate['passed'] and certificate['side']=='post' and
                  certificate['session_id']==row['session_id'],'quality-qualified current post identity')
        c.require(certificate['input']==self.book['captures'][row['session_id']]['post'] and
                  certificate['window']==[row['start_ns'],row['end_ns']],'same source capture and visit window')
        c.require(certificate['compatibility']==self._compat,'same extraction/scalar/sampling contract')
        cache._quality(certificate,summary)

    def _load_new(self,row,complete_path):
        certificate=c.read(complete_path)
        old=old_cache_index().get(row['session_id'])
        if old is not None:
            c.require(_read_ref(old['complete_ref'])==old['certificate'],
                      'original raw certificate remains bound to historical authority')
            origin=_read_ref(certificate.get('origin'))
            c.require(origin==self._origin(row,old),'same authenticated historical raw bridge')
            expected=deepcopy(old['certificate'])
            for name in ('selected','summary'):
                member=certificate['files'][name]
                c.require(member['sha256']==expected['files'][name]['sha256'] and
                          ROOT/member['path']==complete_path.parent/(name+'.json'),'exact materialized raw copy')
                expected['files'][name]=member
            expected['origin']=certificate['origin']
            c.require(certificate==expected,'raw bridge certificate changes only paths and source link')
        else:
            c.require(self._test_seal is not None and self.capability.models_sealed,
                      'new test cache requires a real current model seal')
            authority=c.read(complete_path.parent/'test-cache-authority.json')
            c.require(authority['certificate']==c.desc(complete_path) and
                      authority['source']==self.book['captures'][row['session_id']]['post'],
                      'test cache belongs to authenticated producer certificate')
            previous_models=_read_ref(authority['model_seal'])
            c.require(previous_models.get('passed') is True and previous_models.get('kind')=='models',
                      'new side was produced after a sealed model set')
        for member in certificate['files'].values():
            c.require(c.file_hash(ROOT/member['path'],self.clock.guard)==member['sha256'],'qualified Q1 cache artifact')
        summary=_read_ref(certificate['files']['summary'])
        self._check(row,certificate,summary)
        package=_read_ref(certificate['files']['selected'])
        c.require(package['session_id']==row['session_id'] and package['side']=='post','selected post identity')
        return package,certificate

    def _origin(self,row,source):
        return dict(passed=True,source=source['authority'],original_complete=source['complete_ref'],
                    original_certificate_sha256=c.digest(source['certificate']),
                    source_kind='raw_packets_only_no_old_model',session_id=row['session_id'],side='post')

    def _bridge(self,row,source):
        certificate=source['certificate']
        # Exact certificate content from the sealed authority, not an unknown
        # on-disk file that happens to have a fresh digest.
        c.require(_read_ref(source['complete_ref'])==certificate,'historical source certificate still identical')
        for member in certificate['files'].values():
            c.require(c.file_hash(ROOT/member['path'],self.clock.guard)==member['sha256'],'historical side artifact')
        summary=_read_ref(certificate['files']['summary'])
        self._check(row,certificate,summary)
        folder=OUT/'cache'/row['session_id']/'post'
        c.require(not c.fs(folder/'complete.json').exists(),'new bridge destination, no unknown overwrite')
        projected=deepcopy(certificate)
        for name in ('selected','summary'):
            target=folder/(name+'.json')
            c.require(not c.fs(target).exists(),'partial bridge requires explicit recovery')
            projected['files'][name]=_copy_exact(certificate['files'][name],target,self.clock)
        bridge=c.put(folder/'origin.json',self._origin(row,source))
        projected['origin']=bridge
        c.put(folder/'complete.json',projected)
        self.clock.event('q1_raw_post_bridge',scope=self.scope['id'],inner_repeat=self.inner_repeat,
                         session_id=row['session_id'],source=source['complete_ref'],origin=bridge)
        return self._load_new(row,folder/'complete.json')

    def get(self,row,side,*,split='train'):
        # Must run even for in-memory hits.  A cached held-out post never
        # becomes a training input, and no pre side is opened in Q1.
        require_read(self.capability,arm=self.arm,side=side,session_id=row['session_id'],split=split)
        c.require(side=='post','Q1 never consumes pre values')
        key=row['session_id'],side
        if key in self.packages:return self.packages[key]
        self.clock.guard()
        folder=OUT/'cache'/row['session_id']/'post'
        if c.fs(folder/'complete.json').exists():
            package,certificate=self._load_new(row,folder/'complete.json')
            self.clock.event('q1_raw_post_cache_hit',session_id=row['session_id'],split=split,
                             scope=self.scope['id'],inner_repeat=self.inner_repeat)
        else:
            source=old_cache_index().get(row['session_id'])
            if source is not None:
                c.require(split!='test','old bridge does not authorize hidden test numerical reads')
                package,certificate=self._bridge(row,source)
            else:
                c.require(split=='test' and self.capability.models_sealed,'only sealed final model can extract new test post')
                c.require(self._test_seal is not None,'direct boolean capabilities do not open test numerical values')
                package,certificate=cache.extract_authorized(self.book,row,'post',self.capability,self.clock,
                    scope_id=self.scope['id'],inner_repeat=self.inner_repeat,split='test')
                self._check(row,certificate,_read_ref(certificate['files']['summary']))
                c.put(folder/'test-cache-authority.json',dict(passed=True,
                    certificate=c.desc(folder/'complete.json'),source=self.book['captures'][row['session_id']]['post'],
                    model_seal=self._test_seal['seal'],producer_scope=self.scope['id']))
        self.packages[key]=package
        self.certificates[key]=certificate
        return package

    def batch_rows(self,rows,side,codec,*,split,pipeline_state=None):
        if split=='test':
            self.authorize_test(pipeline_state)
        return super().batch_rows(rows,side,codec,split=split,pipeline_state=pipeline_state)

    def authorize_test(self,pipeline_state):
        """Authenticate this role even when a different role owns cached bytes."""
        from dataclasses import replace
        from eval.proxytracer_ptt_full.pipeline import PipelineState
        c.require(type(pipeline_state) is PipelineState,'real model seal object before test cache reads')
        configuration=pipeline_state.contract['configuration']
        allowed=configuration.get('scope_ids',[configuration.get('scope_id')])
        c.require(self.scope['id'] in allowed,'current model seal includes the requested role')
        self._test_seal=pipeline_state.authorize('test_post')
        self.capability=replace(self.capability,models_sealed=True)
        return self._test_seal
