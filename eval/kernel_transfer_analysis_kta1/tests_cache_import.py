"""Synthetic multi-generation cache provenance tests; no tensor/model loading."""
from __future__ import annotations
from copy import deepcopy
import hashlib
from pathlib import Path
import time
import types
import uuid
from unittest.mock import patch
import common as c
import cache_import


def run():
    started=time.perf_counter();fixture=c.ROOT/'outputs/kernel-transfer-analysis-kta1/cache-import-tests'/uuid.uuid4().hex
    c.ensure_directory(fixture)
    scope=dict(role_id='synthetic/cache-import',kind='P',train_contents=['synthetic-'+str(i) for i in range(9)],
        input_sha256='a'*64)
    evidence=[]

    def producer(directory,suffix=''):
        items={'pool.pt':b'synthetic opaque pool'+suffix.encode(),
            'pool.json':c.data_bytes(dict(synthetic=True,input_sha256=scope['input_sha256'])),
            'full-model.pt':b'synthetic opaque model'+suffix.encode(),
            'full-model.json':c.data_bytes(dict(synthetic=True,no_tensor=True))}
        for name,raw in items.items():c.atomic(directory/name,raw)
        c.seal(directory/'complete.json',[directory/name for name in items],**scope,logical_ridge=10,H_reads=0)
        evidence.append(directory/'complete.json')
        return c.descriptor(directory/'complete.json')

    def own_seal(directory):
        files=list(c.fs(directory).glob('*.pt'))+list(c.fs(directory).glob('*.json'))
        c.seal(directory/'complete.json',files,**scope,logical_ridge=10,H_reads=0)
        evidence.append(directory/'complete.json')
        return c.descriptor(directory/'complete.json')

    def rejects(fn,message):
        caught=False
        try:fn()
        except RuntimeError:caught=True
        c.require(caught,message)

    native=fixture/'native';d0=producer(native)
    first=fixture/'first';r1=cache_import.import_cache(first,d0,scope)
    r1bytes=c.fs(c.ROOT/r1['receipt']['path']).read_bytes()
    c.require(cache_import.import_cache(first,d0,scope)==r1
        and c.fs(c.ROOT/r1['receipt']['path']).read_bytes()==r1bytes,'same source import is exactly idempotent')
    # Recreate the historical basename which broke the R4->R5 transition.
    legacy=first/'imported-pilot-cache.json'
    c.seal(legacy,[first/'pool.pt',first/'pool.json'],source_complete=d0,**scope,new_center_fits=0)
    legacy_bytes=c.fs(legacy).read_bytes();d1=own_seal(first)
    second=fixture/'second';r2=cache_import.import_cache(second,d1,scope);d2=own_seal(second)
    third=fixture/'third';r3=cache_import.import_cache(third,d2,scope)
    for directory,result in ((first,r1),(second,r2),(third,r3)):
        receipt=c.verify_receipt(c.ROOT/result['receipt']['path'])
        c.require(result['receipt']['path'] not in receipt['files'] and receipt['self_reference'] is False,
            'each generation seals payloads without itself')
        c.require(c.fs(directory/'pool.pt').read_bytes()==c.fs(native/'pool.pt').read_bytes(),
            'multi-level import preserves every opaque pool byte')
    c.require(c.fs(second/'imported-pilot-cache.json').read_bytes()==legacy_bytes
        and c.fs(third/'imported-pilot-cache.json').read_bytes()==legacy_bytes,'legacy provenance stays byte-identical')
    c.require(len({r['receipt']['path'].rsplit('/',1)[1] for r in (r1,r2,r3)})==3,
        'different source seals get distinct new provenance names')
    # A pool.pt that has already been copied is not permission to skip the rest.
    partial=fixture/'partial';c.atomic(partial/'pool.pt',c.fs(native/'pool.pt').read_bytes())
    rp=cache_import.import_cache(partial,d0,scope)
    c.require(rp['imported_members']==4 and c.fs(partial/'full-model.pt').exists(),
        'valid partial opaque copy completes its authenticated import')
    poisoned=fixture/'poisoned';c.atomic(poisoned/'pool.pt',b'wrong existing bytes')
    old=c.fs(poisoned/'pool.pt').read_bytes()
    rejects(lambda:cache_import.import_cache(poisoned,d0,scope),'existing different byte must never be overwritten')
    c.require(c.fs(poisoned/'pool.pt').read_bytes()==old and not c.fs(poisoned/'pool.json').exists(),
        'all existing targets validated before publishing missing payloads')
    other=fixture/'other-source';other_d=producer(other,'different')
    rejects(lambda:cache_import.import_cache(first,other_d,scope),'same basename from another source cannot replace bytes')
    c.require(c.fs(c.ROOT/r1['receipt']['path']).read_bytes()==r1bytes,'rejected other source preserves old import receipt')
    bad_source=fixture/'damaged-source';bad_d=producer(bad_source)
    c.atomic(bad_source/'pool.pt',b'corrupted after original producer seal')
    rejects(lambda:cache_import.import_cache(fixture/'damaged-target',bad_d,scope),'corrupted source rejected before import')
    c.require(not c.fs(fixture/'damaged-target/pool.pt').exists(),'corrupt source publishes no local pool')
    rejects(lambda:cache_import.import_cache(fixture/'wrong-scope',d0,dict(scope,kind='G')),'wrong scope remains rejected')
    rejects(lambda:cache_import.import_cache(fixture/'bad-sha',dict(d0,sha256='0'*64),scope),'producer descriptor SHA is authenticated')

    def malformed(name,members):
        path=fixture/name/'complete.json';c.immutable(path,dict(passed=True,files=members,**scope))
        return c.descriptor(path)
    a=fixture/'collision/a/pool.pt';b=fixture/'collision/b/pool.pt'
    c.atomic(a,b'a');c.atomic(b,b'b')
    collision=malformed('collision',{c.rel(a):c.sha(a),c.rel(b):c.sha(b)})
    rejects(lambda:cache_import.import_cache(fixture/'collision-target',collision,scope),
        'flattening cannot silently choose one of two equal basenames')
    own=fixture/'self-source/complete.json'
    selfref=malformed('self-source',{c.rel(native/'pool.pt'):c.sha(native/'pool.pt'),c.rel(own):'0'*64})
    rejects(lambda:cache_import.import_cache(fixture/'self-target',selfref,scope),'producer/self reference rejected')
    escape=malformed('escape-source',{'../outside/pool.pt':'0'*64})
    rejects(lambda:cache_import.import_cache(fixture/'escape-target',escape,scope),'source path traversal remains rejected')
    rejects(lambda:cache_import.import_cache(c.ROOT.parent/'outside-cache',d0,scope),'destination workspace escape rejected')
    # Exercise asset_reader.get_pool without Torch, tensors, real scopes or data.
    import asset_reader as reader
    private=c.load_module('kta1_cache_import_fixture_common_'+uuid.uuid4().hex,c.CODE/'common.py')
    private.ROOT=c.ROOT;private.OUT=fixture/'reader'
    role=dict(id=scope['role_id'],C_contents=scope['train_contents']+['held-a','held-b','held-c'])
    key=reader.scopes.scope_key(scope['train_contents']);rolekey=hashlib.sha256(role['id'].encode()).hexdigest()[:16]
    cache=private.OUT/'kernels'/rolekey/'P'/key[:16];calls=[]
    def fake_build(a,b,kind,directory):
        c.require(c.fs(directory/('imported-cache-'+d0['sha256']+'.json')).exists(),
            'builder cannot run before full import authentication')
        calls.append('build');return dict(input_sha256=scope['input_sha256'])
    fake=types.SimpleNamespace(fingerprint=lambda *args:scope['input_sha256'],build_kernel=fake_build)
    cfg=dict(inherited_C9_caches={role['id']:{'P':{key:dict(complete=d0)}}})
    patches=[patch.object(reader,'c',private),patch.object(reader,'_CFG',cfg),
        patch.object(reader,'_authorized',lambda *args:None),patch.object(reader,'calibration',lambda *args:(object(),object())),
        patch.object(reader.scopes,'kernel_scope',lambda *args:dict(train_tokens=['synthetic-token'])),
        patch.object(reader.legacy_math,'modules',lambda:dict(residual_pool=fake)),
        patch.object(reader.legacy_math,'audit_pool_scope',lambda *args:dict(passed=True,synthetic=True))]
    for value in patches:value.start()
    try:
        c.atomic(cache/'pool.pt',c.fs(native/'pool.pt').read_bytes())
        _,record=reader.get_pool(role,'P',scope['train_contents'])
        c.require(len(calls)==1 and record['new_center_fits']==0 and private.fs(cache/'complete.json').exists(),
            'reader finishes an authorized pool-present partial import before numerical builder')
        # A different fresh directory containing only a pool has no authority.
        private.OUT=fixture/'reader-unapproved';cfg['inherited_C9_caches']={}
        unapproved=private.OUT/'kernels'/rolekey/'P'/key[:16]
        c.atomic(unapproved/'pool.pt',b'uncertified synthetic pool')
        rejects(lambda:reader.get_pool(role,'P',scope['train_contents']),'uncertified pool-only state cannot reach builder')
        c.require(len(calls)==1,'rejected pool-only state does not call builder')
    finally:
        for value in reversed(patches):value.stop()
    result=dict(passed=True,synthetic_only=True,fixture=c.rel(fixture),native_and_three_levels=True,
        legacy_imported_pilot_cache_preserved=True,each_level_unique_provenance=True,
        same_source_idempotent=True,partial_copy_recovery_authenticated=True,
        existing_different_bytes_not_overwritten=True,other_source_conflict_rejected=True,
        corrupted_source_and_scope_rejected=True,producer_SHA_checked=True,basename_collision_rejected=True,
        producer_self_reference_rejected=True,source_and_destination_escape_rejected=True,
        asset_reader_partial_pool_path_exercised=True,unauthenticated_pool_pt_rejected_before_builder=True,
        real_model_reads=0,real_dataset_reads=0,new_fits=0,new_tensor_decodes=0,
        seconds=time.perf_counter()-started)
    c.immutable(fixture/'acceptance.json',result)
    c.seal(fixture/'complete.json',[fixture/'acceptance.json',*evidence,c.ROOT/r1['receipt']['path'],
        c.ROOT/r2['receipt']['path'],c.ROOT/r3['receipt']['path'],c.CODE/'cache_import.py',Path(__file__).absolute()],
        synthetic_only=True,new_fits=0,existing_experiment_outputs_modified=False)
    return result


if __name__=='__main__':print(c.data_bytes(run()).decode(),flush=True)
