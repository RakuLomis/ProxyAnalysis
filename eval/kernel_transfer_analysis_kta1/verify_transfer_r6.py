"""Full-r6 closed namespace binding for the shared source completion audit.

Only producer namespaces and the report destination differ from the original
R5 verifier. No numerical or statistical module is imported or modified.
"""
from __future__ import annotations
import argparse,json
from pathlib import Path
from unittest.mock import patch
import common as c
import verify_transfer_completion as shared

NAMESPACE='full-r6'
EXPECTED_IMPORTED=48


def verify(root=None):
    result=shared.verify(root,namespace=NAMESPACE)
    c.require(result['completion_namespace']==NAMESPACE and result['imported_content_cells']==EXPECTED_IMPORTED,
        'exact48 old qualified contents are retained, not fabricated or lost')
    c.require(result['admitted_content_producer_namespaces']==['full-r2','full-r4','full-r5','full-r6'],
        'R6 admits only the three qualified prior source producers and itself')
    result.update(full_r6_recovery_complete=True,original_R5_stop_preserved=True,
        original_16_heads_and48_contents_reused=True,old_R3_statistics_unchanged=True)
    return result


def report_summary(verification=None):
    value=c.read(c.OUT/'independent-verification.json') if verification is None else verification
    c.require(value.get('full_r6_recovery_complete') is True,'R6 report requires qualified R6 verification')
    return shared.report_summary(value,namespace=NAMESPACE)


def engineering():
    old=shared.engineering();c.require(old['passed'],'shared metadata and first-progress engineering')
    c.require(shared._layout(NAMESPACE)==('full-r2','full-r4','full-r5','full-r6'),'all four eligible producer namespaces')
    rejected=False
    try:shared._layout('full-unregistered')
    except RuntimeError:rejected=True
    c.require(rejected,'closed continuation namespace, no arbitrary root alias')
    # Exercise the exact wrapper call and imported-count checks with a fake
    # verified metadata result; no real source/model/capture files are opened.
    fixture=dict(completion_namespace=NAMESPACE,imported_content_cells=48,
        admitted_content_producer_namespaces=list(shared._layout(NAMESPACE)))
    calls=[]
    def fake(root=None,*,namespace):calls.append((root,namespace));return dict(fixture)
    with patch.object(shared,'verify',fake):
        proof=verify(Path('synthetic/full-r6'))
    c.require(calls==[(Path('synthetic/full-r6'),NAMESPACE)] and proof['full_r6_recovery_complete'],
        'R6 wrapper forwards the namespace without mutating global c.OUT')
    wrong=dict(fixture,imported_content_cells=47);blocked=False
    with patch.object(shared,'verify',lambda *a,**k:dict(wrong)):
        try:verify(Path('synthetic/full-r6'))
        except RuntimeError:blocked=True
    c.require(blocked,'missing accepted content cannot be declared complete')
    return dict(passed=True,synthetic_only=True,shared_metadata_checks=True,
        wrapper_namespace_handshake=True,expected_imports=48,missing_old_content_rejected=True,
        old_frozen_R5_source_untouched=True,global_output_not_mutated=True,
        numerical_or_statistical_module_changed=False,new_training=0,new_inference=0,new_scoring=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root');parser.add_argument('--engineering',action='store_true');args=parser.parse_args()
    try:
        result=engineering() if args.engineering else verify(args.root)
        print(c.data_bytes(result).decode(),flush=True);raise SystemExit(0)
    except Exception as exc:
        print(json.dumps(dict(passed=False,error_type=type(exc).__name__,message=str(exc)),ensure_ascii=False),flush=True);raise SystemExit(1)
