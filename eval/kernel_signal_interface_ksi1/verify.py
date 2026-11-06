"""Metadata-only KSI1 pilot closeout; never load models or data tables."""
from __future__ import annotations
from pathlib import Path
import math,time
import common as c

FORBIDDEN=('H_reads','actual_H_reads','actual_H_pre_reads','H_pre_reads','query_pre_reads',
    'target_U_training_numeric_reads','target_U_train_reads')

def _zero(value):
    if isinstance(value,dict):
        for key,item in value.items():
            if key in FORBIDDEN:c.require(item==0,'zero forbidden read counter '+key)
            _zero(item)
    elif isinstance(value,list):
        for item in value:_zero(item)

def _count(value):
    if isinstance(value,int) and not isinstance(value,bool):return value
    if isinstance(value,(list,tuple)):return len(value)
    if isinstance(value,dict):return int(value.get('count',value.get('completed',0)))
    return 0

def verify(summaryfile):
    started=time.perf_counter();source=Path(summaryfile)
    if not source.is_absolute():source=c.ROOT/source
    c.require(source.absolute().is_relative_to(c.OUT.absolute()),'verify only current KSI1 summary')
    summary=c.read(source);contract=c.read(c.OUT/'contract.json');execution=c.read(c.OUT/'execution.json')
    c.require(contract.get('actual_H_allowed') is False and contract.get('actual_H_pre_allowed',False) is False
        and contract.get('source_query_pre_allowed') is False and contract.get('target_U_training_numeric_allowed') is False,
        'source diagnostic contract closes actual H/pre/target U')
    c.require(summary.get('passed') in (True,False) and isinstance(summary.get('status'),str),'explicit pilot status')
    activity=summary.get('activity_seconds');c.require(isinstance(activity,(int,float)) and math.isfinite(activity)
        and 0<=activity<=3600.,'independent one-hour cumulative pilot budget')
    c.require(execution.get('passed') is True and isinstance(execution.get('files'),dict),'frozen source manifest')
    for name,digest in execution['files'].items():
        c.checked(c.ROOT/execution['snapshot']/name,digest,'KSI1 frozen source metadata verification')
    _zero(summary.get('permissions',{}))
    p1=summary.get('P1') or {};p1=p1.get('summary',p1)
    complete_files=[]
    if p1:
        c.require(p1['passed'] and p1['roles']==12 and p1['source_prediction_rows']==864
            and p1['comparison_rows']==864 and p1['role_visit_events_per_comparison']==288,
            'fixed12 roles, three frozen endpoints and24 query events')
        c.require(p1['new_models']==p1['new_model_inference']==p1['new_bootstrap']==0,'frozen-prediction diagnosis only')
        _zero(p1)
        c.verify_receipt(c.OUT/'P1/complete.json');complete_files.append(c.descriptor(c.OUT/'P1/complete.json'))
    roles=summary.get('role_summaries',[]);c.require(isinstance(roles,list) and len(roles)<=12,'at most12 source numerical pilot roles')
    if summary['passed']:c.require(len(roles)==12,'successfulpilot contains every fixed role')
    query_records=[];query_roles=set()
    for row in roles:
        descriptor=row.get('query_diagnostic')
        if descriptor is None:continue
        role_id=row.get('role_id',row.get('scope_id'));path=c.ROOT/descriptor['path']
        c.require(role_id and role_id not in query_roles and path.absolute().is_relative_to((c.OUT/'roles').absolute()),
            'unique role and own offline query diagnostic path')
        value=c.auth_json(path,descriptor['sha256'],'immutable KSI1 query diagnostic metadata')
        c.require(value.get('passed') is True and value.get('new_business_fits',0)==0,'no new business model in query stage')
        _zero(value)
        if value.get('rows'):
            c.require(value.get('source_query_post_used_only_after_training_response_seal') is True
                and len(value['rows'])==48 and len(value.get('summaries',[]))==6,
                'two frozen directions by24 source events, all/U/C summaries after response seal')
            c.require(len(value.get('finite_checks',[]))==12,'two directions bytwo fixed steps bythree query subsets')
        else:c.require(value.get('derivative_qualified') is False and value.get('reason'),
            'empty influence output must report explicit unqualified reason')
        barrier=row.get('barrier');c.require(isinstance(barrier,dict),'query role retains training-response barrier')
        producer=c.auth_json(c.ROOT/barrier['path'],barrier['sha256'],'training-response barrier for offline query')
        c.require(producer.get('training_response_sealed') is True and producer.get('role_id')==role_id,
            'same role training response committed before query diagnostic')
        query_roles.add(role_id);query_records.append(dict(role_id=role_id,descriptor=descriptor,
            derivative_qualified=value.get('derivative_qualified',False),finite_records=len(value.get('finite_checks',[])),
            finite_passed=sum(bool(x.get('derivative_passed')) for x in value.get('finite_checks',[])),
            weak_records=sum(bool(x.get('weak_or_unresolved')) for x in value.get('finite_checks',[]))))
    if summary['passed']:c.require(len(query_records)==12,'successful pilot includesall12 offline query diagnoses')
    refs=_count(summary.get('reference_tasks',summary.get('reference_task_count',0)))
    c.require(0<=refs<=84,'bounded fixed finite-validation tasks, no new business candidates')
    for marker in ('P0/complete.json','training-responses-complete.json','engineering-complete.json'):
        path=c.OUT/marker
        if c.fs(path).exists():
            md=c.read(path)
            if 'files' in md:c.verify_receipt(path);complete_files.append(c.descriptor(path))
    c.require(not contract.get('A1_training_authorized',False),'no A1 intervention in pilot')
    return dict(passed=True,pilot_execution_passed=summary['passed'],pilot_status=summary['status'],
        metadata_only=True,role_results=len(roles),fixed_roles_expected=12,reference_tasks=refs,
        maximum_reference_tasks=84,source_prediction_diagnosis_passed=bool(p1),
        source_query_diagnostic_roles=len(query_records),query_role_records=query_records,
        source_summary=c.descriptor(source),contract=c.descriptor(c.OUT/'contract.json'),
        execution=c.descriptor(c.OUT/'execution.json'),checked_stage_receipts=complete_files,
        model_tensor_decodes=0,Parquet_decodes=0,new_inference=0,new_training=0,new_statistics=0,
        H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,old_results_preserved=True,
        finite_derivative_qualification_not_inferred_from_execution=True,actual_H_completed=False,
        full120_diagnostic_completed=False,seconds=time.perf_counter()-started)

def engineering():
    _zero(dict(H_reads=0,query_pre_reads=0,nested=dict(target_U_training_numeric_reads=0)))
    rejected=False
    try:_zero(dict(nested=[dict(H_reads=1)]))
    except RuntimeError:rejected=True
    c.require(rejected and _count([1,2])==2 and _count(84)==84,'metadata-only forbidden reads and boundedtask semantics')
    return dict(passed=True,synthetic_only=True,no_tensor_or_dataset_reads=True,forbidden_counter_rejected=True,
        pilot12_and_reference84_limits=True,new_fits=0)
