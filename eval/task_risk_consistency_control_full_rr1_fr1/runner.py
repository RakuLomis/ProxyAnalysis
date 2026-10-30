"""Finite FR1 worker. No numerical data reader or training entry exists here."""
import collections
import hashlib
import json
from pathlib import Path
import sys
import traceback
import runtime as r

def main():
    error=None; results={}; reads=None
    try:
        r.guard(); auth=r.authorities()
        r.write('R0/authority-summary.json',dict(passed=True,historical_controls=len(auth['historical']),
            registered_source_files=len(auth['original_code']),bootstrap_pins=auth['bootstrap_pins'],**r.clock()))
        r.write('R0/old-control-pins.json',auth['historical'])
        r.emit('R0_passed')
        import test_control_io
        r.guard(); results['R1']=test_control_io.run_tests(r.OUT/'R1',r.guard)
        r.require(results['R1'].get('passed') is True,'R1 control I/O tests failed')
        r.write('R1/result.json',results['R1']);r.emit('R1_passed')
        import readback, test_readback
        r.guard(); results['R2']=test_readback.run_tests(r.OUT/'R2',r.guard)
        r.require(results['R2'].get('passed') is True,'R2 exact authority tests failed')
        r.write('R2/result.json',results['R2']);r.emit('R2_passed')
        reads=readback.Reader(r.ROOT,auth['controls'],auth['payloads'],guard=r.guard,payload_root=r.OLD)
        class AuthorizedJSON:
            def __call__(self,path): return reads.read_json(path)
            def read_text(self,path):
                # JSONL is a pinned control; hash first, then bind exact bytes again.
                path=Path(path); expected=auth['controls'].get(r.rel(path))
                r.require(expected is not None,'Unpinned text control')
                reads.hash_control(path,expected)
                data=path.read_bytes();r.require(hashlib.sha256(data).hexdigest()==expected,'Pinned text changed')
                return data.decode('utf-8-sig')
            def read_source(self,path,expected):
                path=Path(path);r.require(auth['original_code'].get(r.rel(path))==expected,'Unpinned source')
                data=path.read_bytes();r.require(hashlib.sha256(data).hexdigest()==expected,'Frozen source changed')
                return data
        import metadata
        r.guard();results['R3']=metadata.scan(r.ROOT,r.OLD,r.OUT/'R3',r.guard,AuthorizedJSON())
        r.require(results['R3'].get('passed') is True,'R3 endpoint metadata checks failed')
        r.write('R3/result.json',results['R3']);r.emit('R3_passed')
        r.guard(); verification={}
        for key,mapping in [('historical',auth['historical']),('worker',auth['maps']['seal.json']),
            ('supervisor',auth['maps']['supervision/seal.json']),('original_readback',auth['maps']['external-readback-01/seal.json'])]:
            count=0
            for name,h in mapping.items():
                r.guard();p=r.ROOT/name
                if name in auth['payloads']: reads.hash_payload(p,h)
                else: reads.hash_control(p,h)
                count+=1
            verification[key]=count
        completion=reads.read_json(r.OLD/'completion.json')
        r.require(completion['state']=='stopped' and not completion['passed'],'Original stopped state differs')
        results['R4']=dict(passed=True,counts=verification,closeout_integrity_passed=True,
            scientific_full_coverage_passed=False,original_run_state=completion['state'],native_imports=False,
            tensor_deserializations=0,old_original_readback_unchanged=True)
        r.write('R4/verification.json',results['R4']);r.emit('R4_passed',counts=verification)
        r.guard()
        for p,h in auth['original_code'].items():r.require(r.rawhash(r.ROOT/p)==h,'Original source changed during repair')
        # R1 includes finite subprocess exit/budget/staleness/fault integration.
        integration=results['R1'].get('integration',{})
        r.require(integration.get('passed') is True,'R5 supervised integration incomplete')
        results['R5']=dict(passed=True,original_sources_unchanged=21,integration=integration,
            no_training_entry=True,full_restart=False,native_imports=False,**r.clock())
        r.write('R5/result.json',results['R5']);r.emit('R5_passed')
    except BaseException as exc:
        error=dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc())
        r.write('stop.json',dict(error=error,**r.clock()))
        r.emit('stopped',error=error)
    finally:
        if reads is not None:r.write('readback-files.json',dict(reads=reads.audit,numeric_deserializations=0))
        passed=error is None and len(results)==5
        r.write('worker-completion.json',dict(passed=passed,results=results,error=error,
            training_calls=0,model_loads=0,kernel_loads=0,actual_H_pre_reads=0,target_U_training_numeric_reads=0,
            full_restart=False,native_imports=[x for x in r.NATIVE if x in sys.modules],**r.clock()))
    return 0 if passed else 2

if __name__=='__main__':sys.exit(main())
