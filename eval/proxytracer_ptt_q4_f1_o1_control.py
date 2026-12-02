"""Independent no-data final90 control replay; no runtime activation or I/O."""
from copy import deepcopy
from pathlib import PurePosixPath


def _reference(value):
    if (not isinstance(value,dict) or set(value)!={'path','sha256'} or
        not isinstance(value['path'],str) or not value['path'] or ':' in value['path'] or '\\' in value['path'] or
        PurePosixPath(value['path']).is_absolute() or '..' in PurePosixPath(value['path']).parts or
        not isinstance(value['sha256'],str) or len(value['sha256'])!=64 or
        any(c not in '0123456789abcdef' for c in value['sha256'])):
        raise ValueError('canonical workspace reference required')
    return deepcopy(value)


class FinalMatrix:
    def __init__(self):
        self.A=None;self.models={};self.predictions={};self.seal=None;self.prediction_seal=None;self.score=None

    def accept(self,key,reference,metadata):
        if self.seal is not None:raise ValueError('models already frozen')
        if key=='A':
            if self.A is not None:raise ValueError('duplicate A')
            expected_phase='A'
        elif key in ('JS','JP'):
            if key in self.models:raise ValueError('duplicate B')
            if key=='JP' and self.A is None:raise ValueError('own complete A before paired B')
            expected_phase='B'
        else:raise ValueError('unregistered neural endpoint')
        context=metadata.get('identity_context',{})
        if not (metadata.get('passed') is True and metadata.get('production_complete') is True
            and context.get('engineering') is False and context.get('engineering_override') is False
            and context.get('training_role')=='outer-final90' and context.get('inner_repeat') is None
            and context.get('phase')==expected_phase and context.get('train_visit_count')==90
            and context.get('batches_per_B_epoch')==3
            and context.get('schema')==f'PTT-Q4-F1-O1-{expected_phase}-identity-v1'
            and context.get('scope_id')=='S1-DOM-vless-1' and context.get('seed')==20261112
            and context.get('model')=='PTT128-STAT178-fusion192-direct-stat-NR2-v1'
            and context.get('pooling_policy')=='ordered-parent-segment-fp64-accumulate-v1'
            and metadata.get('physical_A_updates')==(100 if key=='A' else 0)
            and metadata.get('physical_B_updates')==(0 if key=='A' else 300)):
            raise ValueError('exact final90 production qualification required')
        if key=='JP' and context.get('initialization')!=self.A:raise ValueError('paired B own A identity')
        if key=='JS' and context.get('initialization') is not None:raise ValueError('post-only B cannot inherit A')
        if key=='A':self.A=_reference(reference)
        else:self.models[key]=_reference(reference)

    def seal_models(self,lr_reference):
        if self.seal is not None or self.A is None or set(self.models)!={'JS','JP'}:
            raise ValueError('all final models required')
        self.seal=dict(passed=True,A=deepcopy(self.A),models={**deepcopy(self.models),'LR':_reference(lr_reference)})
        return deepcopy(self.seal)

    def authorize(self,side,split,*,production_approved):
        if not production_approved or self.seal is None or side!='post' or split!='test':
            raise ValueError('only approved globally sealed final test-post capability')
        return True

    def accept_prediction(self,key,reference):
        if self.seal is None or self.prediction_seal is not None or key not in ('JS','JP','LR') or key in self.predictions:
            raise ValueError('one prediction per sealed final method')
        self.predictions[key]=_reference(reference)

    def seal_predictions(self):
        if set(self.predictions)!={'JS','JP','LR'} or self.prediction_seal is not None:
            raise ValueError('all final predictions required')
        self.prediction_seal=deepcopy(self.predictions);return deepcopy(self.prediction_seal)

    def accept_score(self,reference):
        if self.prediction_seal is None or self.score is not None:raise ValueError('one score after all predictions')
        self.score=_reference(reference)


def synthetic_acceptance():
    matrix=FinalMatrix();rejects=0
    def ref(key):return dict(path=f'synthetic/{key}.json',sha256='0'*64)
    def reject(function):
        nonlocal rejects
        try:function()
        except ValueError:rejects+=1
        else:raise AssertionError('unsafe control operation accepted')
    reject(lambda:matrix.seal_models(ref('LR')))
    reject(lambda:matrix.authorize('post','test',production_approved=True))
    reject(lambda:matrix.accept_prediction('JS','synthetic'))
    reject(lambda:matrix.accept_score('synthetic'))
    for key in ('A','JS','JP'):
        phase='A' if key=='A' else 'B'
        context=dict(training_role='outer-final90',inner_repeat=None,phase=phase,
            train_visit_count=90,batches_per_B_epoch=3,engineering=False,engineering_override=False,
            schema=f'PTT-Q4-F1-O1-{phase}-identity-v1',scope_id='S1-DOM-vless-1',seed=20261112,
            model='PTT128-STAT178-fusion192-direct-stat-NR2-v1',pooling_policy='ordered-parent-segment-fp64-accumulate-v1',
            initialization=matrix.A if key=='JP' else None)
        metadata=dict(passed=True,production_complete=True,identity_context=context,
            physical_A_updates=100 if key=='A' else 0,physical_B_updates=0 if key=='A' else 300)
        short=deepcopy(metadata);short['production_complete']=False
        reject(lambda:matrix.accept(key,ref(key),short))
        wrong=deepcopy(metadata);wrong['identity_context']['inner_repeat']=2
        reject(lambda:matrix.accept(key,ref(key),wrong))
        matrix.accept(key,ref(key),metadata)
    model_seal=matrix.seal_models(ref('LR'))
    reject(lambda:matrix.authorize('post','test',production_approved=False))
    reject(lambda:matrix.authorize('pre','test',production_approved=True))
    reject(lambda:matrix.authorize('post','validation',production_approved=True))
    assert matrix.authorize('post','test',production_approved=True)
    for key in ('JS','JP','LR'):matrix.accept_prediction(key,ref('pred-'+key))
    predictions=matrix.seal_predictions();matrix.accept_score(ref('score'))
    return dict(passed=True,synthetic_only=True,invalid_operations_rejected=rejects,
        model_seal=model_seal,predictions=predictions,score=matrix.score,
        actual_data_reads=0,model_loads=0,CUDA_calls=0,optimizer_updates=0,
        note='independent control replay; formal entry still requires approved resource contract and source freeze')
