"""Small synthetic launch/exit/readback checks; no training payloads."""
from __future__ import annotations
import tempfile
from pathlib import Path
import time
import common as c

def run():
    checked=[]
    with tempfile.TemporaryDirectory(prefix='runtime-',dir=c.fs(c.OUT/'synthetic')) as directory:
        root=Path(directory);payload=root/'payload.json';receipt=root/'complete.json'
        c.immutable(payload,dict(passed=True,value=[1,2,3],model_tensor_loads=0))
        c.seal(receipt,[payload],synthetic_only=True)
        accepted=c.verify_receipt(receipt)
        c.require(accepted['passed'] and accepted['synthetic_only'],'small sealed lifecycle readback')
        checked.append('atomic-create-seal-independent-byte-readback')
        try:c.immutable(payload,dict(passed=True,value='different'))
        except RuntimeError:checked.append('immutable-conflict-rejected')
        else:raise AssertionError('immutable conflict accepted')
        c.atomic(payload,b'{"modified":true,"different_length":true}\n')
        try:c.verify_receipt(receipt)
        except RuntimeError:checked.append('corrupted-seal-readback-rejected')
        else:raise AssertionError('corrupt receipt accepted')
    fake=object.__new__(c.Clock)
    fake.start=time.time()-.9;fake.precharge=0.;fake.limit=1.;fake.reserve=.2
    fake.closing=False;fake._tick=time.monotonic();fake.session='synthetic-budget-test'
    try:fake.guard()
    except TimeoutError:checked.append('reserve-stop-before-hard-limit')
    else:raise AssertionError('reserve did not stop')
    fake.closing=True;fake.guard();checked.append('reserved-closeout-window-allowed')
    fake.start=time.time()-1.1
    try:fake.guard()
    except TimeoutError:checked.append('hard-limit-also-applies-to-closeout')
    else:raise AssertionError('closeout exceeded hard limit')
    return dict(passed=True,synthetic_only=True,checks=checked,model_tensor_loads=0,training_fits=0,query_reads=0,H_reads=0)
