"""No-data fixed matrix and global prediction barriers, with a synthetic replay."""
from copy import deepcopy

MODEL_SCHEMA='PTT-Q4-F1-models-sealed-v1'
PREDICTION_SCHEMA='PTT-Q4-F1-predictions-sealed-v1'
MODEL_KEYS=frozenset(f'{method}-i{inner}' for method in ('JS','JP') for inner in (2,3,4))


def schedule():
    result=[]
    for inner in (2,3,4):
        result.extend([dict(key=f'A-i{inner}',inner_repeat=inner,phase='A',method='JP',updates=100),
                       dict(key=f'JS-i{inner}',inner_repeat=inner,phase='B',method='JS',updates=200),
                       dict(key=f'JP-i{inner}',inner_repeat=inner,phase='B',method='JP',updates=200)])
    return result


class Matrix:
    def __init__(self):
        self.A={};self.models={};self.predictions={}
        self.model_seal=None;self.prediction_seal=None;self.score=None

    def accept(self,key,reference,metadata):
        job=next((j for j in schedule() if j['key']==key),None)
        if job is None:raise ValueError('unregistered matrix job')
        context=metadata.get('identity_context',{})
        if not (metadata.get('passed') and metadata.get('production_complete')
            and not context.get('engineering_override',context.get('engineering',True))
            and context.get('inner_repeat')==job['inner_repeat']
            and context.get('phase')==job['phase']):
            raise ValueError('complete production endpoint must match this exact role')
        if self.model_seal is not None:raise ValueError('cannot modify globally sealed models')
        if job['phase']=='A':
            if metadata.get('physical_A_updates')!=100:raise ValueError('A100 required')
            target=self.A
        else:
            if metadata.get('physical_B_updates')!=200:raise ValueError('complete B100 required')
            if job['method']=='JP':
                expected=self.A.get(f"A-i{job['inner_repeat']}")
                if expected is None or context.get('initialization')!=expected:
                    raise ValueError('paired B must initialize from its own complete A')
            target=self.models
        if key in target:raise ValueError('no duplicate accepted job')
        target[key]=deepcopy(reference)

    def seal_models(self):
        if len(self.A)!=3 or set(self.models)!=MODEL_KEYS:raise ValueError('all nine jobs before validation')
        self.model_seal=dict(passed=True,schema=MODEL_SCHEMA,models=deepcopy(self.models))
        return deepcopy(self.model_seal)

    def accept_prediction(self,key,reference):
        if self.model_seal is None:raise ValueError('six-model barrier required before validation')
        if key not in MODEL_KEYS or key in self.predictions:raise ValueError('exact unique prediction role')
        if self.prediction_seal is not None:raise ValueError('predictions already frozen')
        self.predictions[key]=deepcopy(reference)

    def seal_predictions(self):
        if set(self.predictions)!=MODEL_KEYS:raise ValueError('all six predictions before scoring')
        self.prediction_seal=dict(passed=True,schema=PREDICTION_SCHEMA,predictions=deepcopy(self.predictions))
        return deepcopy(self.prediction_seal)

    def accept_score(self,reference):
        if self.prediction_seal is None:raise ValueError('complete prediction seal required for labels/scoring')
        if self.score is not None:raise ValueError('one immutable score')
        self.score=deepcopy(reference)


def synthetic_replay():
    matrix=Matrix();rejected=0
    def must_reject(operation):
        nonlocal rejected
        try:operation()
        except ValueError:rejected+=1
        else:raise AssertionError('invalid synthetic operation was accepted')
    must_reject(matrix.seal_models)
    must_reject(lambda:matrix.accept_prediction('JS-i2',{'synthetic':True}))
    must_reject(matrix.seal_predictions)
    must_reject(lambda:matrix.accept_score({'synthetic':True}))
    for job in schedule():
        context=dict(inner_repeat=job['inner_repeat'],phase=job['phase'],engineering_override=False)
        if job['phase']=='B' and job['method']=='JP':context['initialization']=matrix.A[f"A-i{job['inner_repeat']}"]
        metadata=dict(passed=True,production_complete=True,identity_context=context,
            physical_A_updates=100 if job['phase']=='A' else 0,
            physical_B_updates=200 if job['phase']=='B' else 0)
        reference=dict(path=f"synthetic/{job['key']}.json",sha256='0'*64)
        wrong=deepcopy(metadata);wrong['identity_context']['inner_repeat']=5
        must_reject(lambda:matrix.accept(job['key'],reference,wrong))
        short=deepcopy(metadata);short['production_complete']=False
        must_reject(lambda:matrix.accept(job['key'],reference,short))
        matrix.accept(job['key'],reference,metadata)
    model_seal=matrix.seal_models()
    for key in sorted(MODEL_KEYS):matrix.accept_prediction(key,dict(path=f'synthetic/pred/{key}.json',sha256='1'*64))
    prediction_seal=matrix.seal_predictions();matrix.accept_score(dict(path='synthetic/score.json',sha256='2'*64))
    return dict(passed=True,synthetic_only=True,A_assets=len(matrix.A),B_models=len(matrix.models),
        A_updates=sum(j['updates'] for j in schedule() if j['phase']=='A'),
        B_updates=sum(j['updates'] for j in schedule() if j['phase']=='B'),
        prediction_blocks=len(matrix.predictions),invalid_operations_rejected=rejected,
        model_seal=model_seal,prediction_seal=prediction_seal,score=matrix.score,
        real_data_reads=0,optimizer_updates=0)
