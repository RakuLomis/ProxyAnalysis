"""No-data production control with an independently qualified LR reference."""
from copy import deepcopy
from eval.proxytracer_ptt_q4_f1_o1_control import FinalMatrix,_reference

MODEL_SCHEMA='PTT-Q4-F1-O1-full-models-sealed-v1'
PREDICTION_SCHEMA='PTT-Q4-F1-O1-full-predictions-sealed-v1'
MODEL_KEYS=frozenset(('JS','JP','LR'))


def schedule():
    return [dict(key='A',phase='A',method='JP',updates=100),
        dict(key='JS',phase='B',method='JS',updates=300),
        dict(key='JP',phase='B',method='JP',updates=300)]


class Matrix(FinalMatrix):
    def __init__(self):
        super().__init__();self.LR=None;self.accepted=0

    def accept(self,key,reference,metadata):
        if self.accepted>=3 or key!=schedule()[self.accepted]['key']:raise ValueError('fixed A,JS,JP order')
        context=metadata.get('identity_context',{})
        expected_arm='Full-SUP' if key=='JS' else 'Full-P'
        if context.get('arm')!=expected_arm or context.get('recipe',{}).get('id')!='Conservative-rate':
            raise ValueError('same registered program and recipe')
        super().accept(key,reference,metadata);self.accepted+=1

    def accept_lr(self,reference,metadata):
        if self.seal is not None or self.LR is not None:raise ValueError('one immutable qualified LR')
        ids=metadata.get('train_ids',[])
        if not (metadata.get('passed') is True and metadata.get('pure_post_inference') is True
            and metadata.get('role_id')=='S1-DOM-vless-1' and len(ids)==len(set(ids))==90
            and len(metadata.get('classes',[]))==5):
            raise ValueError('independently verified fixed final90 LR reference required')
        self.LR=_reference(reference)

    def seal_models(self):
        if self.LR is None:raise ValueError('LR reference must be qualified before test')
        result=super().seal_models(self.LR)
        result.update(schema=MODEL_SCHEMA,training_role='outer-final90',test_post_only=True,
            production_A_updates=100,production_B_updates=600)
        self.seal=deepcopy(result);return result

    def seal_predictions(self):
        values=super().seal_predictions()
        result=dict(passed=True,schema=PREDICTION_SCHEMA,predictions=values)
        self.prediction_seal=deepcopy(result);return result


def synthetic_replay():
    matrix=Matrix();rejected=0
    def ref(key):return dict(path=f'synthetic/{key}.json',sha256='0'*64)
    def reject(fn):
        nonlocal rejected
        try:fn()
        except ValueError:rejected+=1
        else:raise AssertionError('unsafe final control operation accepted')
    reject(matrix.seal_models)
    reject(lambda:matrix.authorize('post','test',production_approved=True))
    reject(lambda:matrix.accept_score(ref('score')))
    for job in schedule():
        key=job['key'];phase=job['phase']
        ctx=dict(training_role='outer-final90',inner_repeat=None,phase=phase,train_visit_count=90,
            batches_per_B_epoch=3,engineering=False,engineering_override=False,
            schema=f'PTT-Q4-F1-O1-{phase}-identity-v1',scope_id='S1-DOM-vless-1',seed=20261112,
            model='PTT128-STAT178-fusion192-direct-stat-NR2-v1',pooling_policy='ordered-parent-segment-fp64-accumulate-v1',
            arm='Full-SUP' if key=='JS' else 'Full-P',recipe=dict(id='Conservative-rate'),
            initialization=matrix.A if key=='JP' else None)
        meta=dict(passed=True,production_complete=True,identity_context=ctx,
            physical_A_updates=100 if phase=='A' else 0,physical_B_updates=300 if phase=='B' else 0)
        bad=deepcopy(meta);bad['production_complete']=False
        reject(lambda:matrix.accept(key,ref(key),bad))
        wrong=deepcopy(meta);wrong['identity_context']['inner_repeat']=2
        reject(lambda:matrix.accept(key,ref(key),wrong))
        matrix.accept(key,ref(key),meta)
    reject(matrix.seal_models)
    matrix.accept_lr(ref('LR'),dict(passed=True,pure_post_inference=True,role_id='S1-DOM-vless-1',
        train_ids=[f'synthetic-{i}' for i in range(90)],classes=list('abcde')))
    model=matrix.seal_models()
    reject(lambda:matrix.authorize('post','test',production_approved=False))
    reject(lambda:matrix.authorize('pre','test',production_approved=True))
    assert matrix.authorize('post','test',production_approved=True)
    for key in ('JS','JP','LR'):matrix.accept_prediction(key,ref('pred-'+key))
    predictions=matrix.seal_predictions();matrix.accept_score(ref('score'))
    return dict(passed=True,synthetic_only=True,model_seal=model,predictions=predictions,
        invalid_operations_rejected=rejected,A_updates=100,B_updates=600,real_data_reads=0,CUDA_calls=0,optimizer_updates=0)
