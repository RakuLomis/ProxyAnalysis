"""MPB1-H1 synthetic startup, receipt, capability and closeout acceptance.

Only a unique owned engineering directory is written. Production Clock is not
instantiated or modified. All roles/visits are synthetic strings; permitting a
synthetic barrier transition never opens an H package or calls a real reader.
"""
from __future__ import annotations

import json
import time
import uuid

import common


def require(condition,message):
    if not bool(condition):raise AssertionError('MPB1-H1 runtime synthetic '+message)


def _reject(callback,message):
    try:callback()
    except (RuntimeError,PermissionError):return True
    raise AssertionError('MPB1-H1 runtime synthetic refusal missing: '+message)


def run():
    """No real model, training sample, H input, query label or network call."""
    started=time.perf_counter()
    directory=common.OUT/'engineering/synthetic-runtime'/uuid.uuid4().hex
    directory.mkdir(parents=True,exist_ok=False)
    checks=[]
    path=directory/'atomic-state.json'
    first=dict(stage='start',integer=3,boolean=True,optional=None,sequence=['a','b'],number=.5)
    second=dict(first,stage='closed',integer=4)
    common.write(path,first);require(common.read(path)==first,'atomic JSON first readback')
    common.write(path,second);require(common.read(path)==second,'atomic JSON replacement readback')
    readback=common.read(path)
    require(type(readback['integer']) is int and type(readback['boolean']) is bool
            and type(readback['sequence']) is list and readback['optional'] is None,
            'JSON control types do not become encoded strings')
    immutable=directory/'immutable.json'
    common.immutable(immutable,first);original_digest=common.sha(immutable)
    common.immutable(immutable,first)
    _reject(lambda:common.immutable(immutable,second),'unequal immutable replacement')
    require(common.sha(immutable)==original_digest,'immutable bytes preserved after rejection')
    checks.append('atomic-replace-JSON-types-and-immutable-readback')
    receipt_path=directory/'artifact-complete.json'
    common.seal(receipt_path,[immutable],synthetic=True,no_real_data=True)
    receipt=common.verify_receipt(receipt_path)
    require(receipt['passed'] is True and receipt['files'][common.rel(immutable)]==original_digest,
            'direct member receipt digest and workspace-relative path')
    saved=immutable.read_bytes()
    common.atomic(immutable,b'{"synthetic_tamper": true, "unequal_length": 123456789}')
    _reject(lambda:common.verify_receipt(receipt_path),'sealed member corruption')
    common.atomic(immutable,saved)
    common.verify_receipt(receipt_path)
    checks.append('receipt-member-tamper-refusal-and-original-byte-restoration')
    roles=('synthetic-role-A','synthetic-role-B')
    arms=tuple(common.ARMS)
    require(len(arms)==7,'seven logical-arm runtime schema')
    barrier=common.Barriers(roles,arms=arms)
    _reject(barrier.allow_post,'post before global model closure')
    _reject(barrier.allow_labels,'labels before models/predictions')
    models=[(role,arm) for role in roles for arm in arms]
    _reject(lambda:barrier.seal_models(models[:-1]),'incomplete global models')
    _reject(lambda:barrier.seal_models(models[:-1]+[models[0]]),'duplicate logical model')
    barrier.seal_models(models);barrier.allow_post()
    _reject(barrier.allow_labels,'labels before complete predictions')
    visits={role:[role+'-synthetic-v'+str(i) for i in range(24)] for role in roles}
    predictions=[(role,arm,visit) for role in roles for arm in arms for visit in visits[role]]
    _reject(lambda:barrier.seal_predictions(predictions[:-1],visits),'incomplete predictions')
    _reject(lambda:barrier.seal_predictions(predictions[:-1]+[predictions[0]],visits),'duplicate prediction member')
    wrong=list(predictions);wrong[-1]=(roles[-1],arms[-1],'unknown-synthetic-visit')
    _reject(lambda:barrier.seal_predictions(wrong,visits),'unknown held visit')
    barrier.seal_predictions(predictions,visits);barrier.allow_labels()
    checks.append('global-model-then-post-then-global-prediction-then-label-barriers')
    # Finite controlled exit exercises ledger serialization and finally cleanup
    # without instantiating or monkeypatching the active production Clock.
    budget=directory/'synthetic-budget.json'
    initial=dict(activity_seconds=3.,hard_seconds=10.,reserve_seconds=2.,status='running')
    common.write(budget,initial)
    class SyntheticBudgetStop(RuntimeError):pass
    stopped=False
    try:
        elapsed=9.
        if elapsed>=initial['hard_seconds']-initial['reserve_seconds']:
            raise SyntheticBudgetStop('synthetic finite safety reserve')
    except SyntheticBudgetStop:
        stopped=True
        common.write(directory/'synthetic-stop.json',dict(type='SyntheticBudgetStop',activity_seconds=elapsed))
    finally:
        common.write(budget,dict(initial,activity_seconds=9.25,status='stopped',closed=True,
                                 previous_activity_seconds=initial['activity_seconds']))
    after=common.read(budget)
    require(stopped and after['closed'] and after['status']=='stopped'
            and after['previous_activity_seconds']==3. and after['activity_seconds']==9.25,
            'safe-stop finally ledger retains prior and closing activity')
    checks.append('finite-synthetic-stop-finally-accounting-without-production-clock')
    execution=directory/'synthetic-execution-complete.json'
    common.seal(execution,[receipt_path,budget],synthetic=True,scientific_execution_complete=True,
                reported_H_values=0)
    execution_digest=common.sha(execution)
    try:
        raise RuntimeError('synthetic completion-notification failure')
    except RuntimeError as error:
        common.write(directory/'notification-status.json',dict(passed=False,notification_error=str(error),
                     execution_complete_sha256=execution_digest,scientific_status_unchanged=True))
    require(common.sha(execution)==execution_digest and common.verify_receipt(execution)['passed'] is True,
            'notification exception cannot rewrite completed execution receipt')
    common.write(directory/'final-closeout.json',dict(passed=True,execution_complete_sha256=execution_digest,
                 accounting_closed=True,notification_separate=True,actual_H_reads=0))
    require(common.read(directory/'final-closeout.json')['execution_complete_sha256']==execution_digest,
            'final closeout JSON readback')
    checks.append('execution-report-notification-status-separation')
    summary=dict(passed=True,synthetic_only=True,checks=checks,checks_count=len(checks),
                 synthetic_roles=len(roles),synthetic_model_endpoints=len(models),
                 synthetic_prediction_events=len(predictions),real_H_reads=0,real_model_reads=0,
                 production_clock_instantiated=False,production_budget_modified=False,
                 actual_training=False,network_calls=0,directory=common.rel(directory),
                 seconds=time.perf_counter()-started)
    common.immutable(directory/'summary.json',summary)
    common.seal(directory/'complete.json',
                [directory/'summary.json',directory/'final-closeout.json',execution,
                 directory/'notification-status.json',directory/'synthetic-stop.json'],
                synthetic_only=True,no_real_H_reads=True)
    return summary
