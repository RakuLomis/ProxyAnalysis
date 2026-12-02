"""Globally sealed O1 final90 inference and fixed thirty-visit evaluation.

Only post is an inference input. LR uses its own authenticated CUDA64 scale.
All truth scoring, comparisons and bootstrap occur after every prediction seal.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import gc

import pandas  # noqa: F401 -- preserve the certified native import order
import pyarrow  # noqa: F401
import numpy as np
import torch

from eval.proxytracer_ptt_full import common as c, graphs
from eval.proxytracer_baseline import features
from eval.proxytracer_ptt_bn1.normalization import validate_fixed_statistics
from eval.proxytracer_ptt_bn1.diagnostic import validate_predictions
from eval.proxytracer_ptt_q4_f1_nr2.model import forward_visits
from eval.proxytracer_ptt_q4_f1_nr2_full.evaluation import _metric as historical_metric, _pair as historical_pair
from .runtime import ROOT, OUT, read_ref

MODEL_SCHEMA = 'PTT-Q4-F1-O1-full-models-sealed-v1'
PREDICTION_SCHEMA = 'PTT-Q4-F1-O1-full-predictions-sealed-v1'
METHODS = ('JS', 'JP', 'LR')
METHOD_ARM = {'JS': 'Full-SUP', 'JP': 'Full-P'}
SCOPE = 'S1-DOM-vless-1'
LR_SCHEMA = 'PTT-Q4-F1-O1-full-LR-verified-v1'


def _canonical(reference):
    c.require(isinstance(reference, dict) and set(reference) == {'path', 'sha256'}, 'canonical saved reference')
    rel = Path(reference['path'])
    c.require(not rel.is_absolute() and '..' not in rel.parts and ':' not in reference['path'], 'workspace-relative reference')
    return reference


def _path(reference, guard=lambda: None):
    guard(); _canonical(reference)
    path = ROOT/reference['path']
    c.require(c.file_hash(path, guard) == reference['sha256'], 'unchanged saved bytes')
    return path


def _metadata(value):
    return read_ref(value) if isinstance(value, dict) and set(value) == {'path', 'sha256'} else value


def _validate_lr_metadata(meta, endpoint, role):
    ids = role['expected_train_ids']; context = meta['context']; audit = meta['audit']
    c.require(meta.get('passed') is True and meta.get('pure_post_inference') is True
        and meta.get('representation') == 'STAT178' and meta['classes'] == role['classes']
        and len(ids) == len(set(ids)) == 90 and len(meta['train_ids']) == 90
        and set(meta['train_ids']) == set(ids) and meta['model'] == endpoint['model']
        and endpoint['uid'] == 'S1-DOM-vless-1-final-STAT178-Post-LR'
        and endpoint['role_id'] == context['role_id'] == role['scope_id'] == SCOPE
        and context['representation'] == 'STAT178' and context['arm'] == endpoint['arm'] == 'Post-LR'
        and context['seed'] is None and context['recipe_id'] == endpoint['recipe_id'] == 'L3'
        and context['lambda_x'] == endpoint['lambda_x'] == audit['lambda_x'] == .01
        and context['step'] == context['updates'] == endpoint['step'] == endpoint['updates'] == 0,
        'fixed historical final90 LR identity, never a new model-selection result')
    c.require(audit['accepted'] is True and audit['classes'] == 5 and audit['dimensions'] == 178
        and audit['row_count'] == 90 and audit['bias_regularized'] is False
        and audit['penalty_convention'] == 'lambda*sum(weight^2)'
        and audit['max_gradient'] <= 1e-5 and audit['objective_replay_error'] < 1e-10
        and audit['gradient_replay_error'] < 1e-10 and audit['internally_refitted_scaler'] is False,
        'original accepted LR numerical objective and unpenalized bias')


def _validate_lr_payload(payload, *, require_cuda=False):
    c.require(isinstance(payload, dict) and set(payload) == {'state', 'mu', 'scale'}
        and isinstance(payload['state'], dict) and set(payload['state']) == {'weight', 'bias'},
        'historical LR container: state, mu, scale only')
    tensors = dict(weight=payload['state']['weight'], bias=payload['state']['bias'],
        mu=payload['mu'], scale=payload['scale'])
    shapes = dict(weight=(5, 178), bias=(5,), mu=(178,), scale=(178,))
    devices = set()
    for key, value in tensors.items():
        c.require(isinstance(value, torch.Tensor) and tuple(value.shape) == shapes[key]
            and value.dtype == torch.float64 and bool(torch.isfinite(value).all()), 'finite exact LR tensor '+key)
        devices.add(value.device)
    c.require(len(devices) == 1 and (not require_cuda or next(iter(devices)).type == 'cuda'), 'one LR device, CUDA for real inference')
    c.require(bool((payload['scale'] >= 1e-3).all()), 'positive original floor-preserving LR scale')
    c.require(float(payload['state']['weight'].sum(0).abs().max()) < 1e-10
        and float(payload['state']['bias'].sum().abs()) < 1e-10, 'original common-class component removed')
    return dict(passed=True, weight_shape=[5,178], bias_shape=[5], scale_shape=[178], dtype='float64',
        input_coordinates='semantic STAT178 transformed once, then own saved (raw-mu)/scale',
        hidden_scaler_fitting=False)


def _lr_logits(transformed, payload, *, require_cuda=True):
    """Exact existing linear.standardize/predict algebra without its old clock."""
    _validate_lr_payload(payload, require_cuda=require_cuda)
    c.require(isinstance(transformed, torch.Tensor) and transformed.ndim == 2
        and transformed.shape[1] == 178 and transformed.dtype == torch.float64
        and transformed.device == payload['mu'].device and bool(torch.isfinite(transformed).all()),
        'finite semantic CUDA64 STAT178 rows in saved LR coordinates')
    result = ((transformed-payload['mu'])/payload['scale']) @ payload['state']['weight'].T + payload['state']['bias']
    c.require(tuple(result.shape) == (len(transformed),5) and bool(torch.isfinite(result).all()), 'finite fixed LR logits')
    return result


def verify_lr(reference_policy, role, clock, home=None):
    """Before test opens: authenticate final90 LR metadata and tensor schema."""
    clock.guard(); policy = _metadata(reference_policy); role = _metadata(role)
    c.require(isinstance(policy,dict) and policy.get('passed') is True and 'LR' in policy, 'authenticated pilot LR policy')
    item = policy['LR']; endpoint = item['endpoint']
    c.require(item.get('metadata_eligible') is True and item.get('test_predictions_read') is False,
        'pilot metadata eligibility did not consume old test predictions')
    index = read_ref(item['index'])
    matches = [r for r in index['endpoints'] if r['uid'] == endpoint['uid']]
    c.require(index['passed'] and matches == [endpoint] and index['all_test_post_reads'] == index['all_test_label_reads'] == 0,
        'one unchanged model from original pre-test producer index')
    meta = read_ref(endpoint['metadata']); _validate_lr_metadata(meta, endpoint, role)
    payload = torch.load(c.fs(_path(endpoint['model'], clock.guard)), map_location='cpu', weights_only=True)
    numerical = _validate_lr_payload(payload)
    clock.guard(); home = OUT/'LR' if home is None else Path(home)
    c.require(home.absolute().is_relative_to(OUT), 'own LR verification namespace')
    reference = c.put(home/'complete.json', dict(passed=True, schema=LR_SCHEMA, production_complete=True,
        scope_id=SCOPE, role_id=SCOPE, training_role='outer-final90', inner_repeat=None,
        train_ids=meta['train_ids'], classes=meta['classes'], representation='STAT178',
        pure_post_inference=True, metadata_eligible=True, numerical_parameters_verified=True,
        model=endpoint['model'], metadata=endpoint['metadata'], reference_policy=deepcopy(reference_policy),
        original_model_index=item['index'], original_endpoint=endpoint, numerical_schema=numerical,
        source_feature_schema_sha256=features.SCHEMA_SHA256,
        tensor_coordinate_source='unchanged original own train-post90 mu/scale; not neural scale',
        coordinate_refit=False, new_fits=0, test_pre_reads=0, test_post_reads=0,
        historical_selection_budget=True, original_audit=meta['audit']))
    clock.event('O1_fixed_LR_verified', reference=reference, training_parents=90, new_fits=0, test_numeric_reads=0)
    del payload
    return reference


def _key(context):
    key = next((k for k,v in METHOD_ARM.items() if v == context.get('arm')), None)
    c.require(key is not None and context.get('inner_repeat') is None and context.get('training_role') == 'outer-final90',
        'registered final90 JS/JP identity')
    return key


def authorize_model_seal(reference, guard=lambda: None):
    guard(); _canonical(reference)
    c.require((ROOT/reference['path']).absolute().is_relative_to(OUT), 'current full O1 model barrier')
    seal = read_ref(reference)
    c.require(seal.get('passed') is True and seal.get('schema') == MODEL_SCHEMA
        and set(seal.get('models',{})) == set(METHODS), 'all JS,JP,LR models before outer post')
    from .fit import READOUT, POOLING_POLICY
    for key in ('JS','JP'):
        complete = read_ref(seal['models'][key]); context = complete['identity_context']
        c.require(complete.get('passed') is True and complete.get('production_complete') is True
            and complete.get('physical_B_updates') == 300 and complete.get('physical_A_updates') == 0
            and context.get('schema') == 'PTT-Q4-F1-O1-B-identity-v1'
            and context.get('scope_id') == SCOPE and context.get('phase') == 'B'
            and context.get('engineering') is False and context.get('engineering_override') is False
            and context.get('train_visit_count') == 90 and context.get('batches_per_B_epoch') == 3
            and context.get('points') == [100] and context.get('model') == READOUT
            and context.get('pooling_policy') == POOLING_POLICY and _key(context) == key
            and complete.get('identity_sha256') == c.digest(context) and '100' in complete['snapshots'],
            'complete exact final90 B100 classifier')
    lr = read_ref(seal['models']['LR'])
    c.require(lr.get('passed') is True and lr.get('schema') == LR_SCHEMA and lr.get('scope_id') == SCOPE
        and lr.get('pure_post_inference') is True and lr.get('numerical_parameters_verified') is True
        and len(lr.get('train_ids',[])) == len(set(lr['train_ids'])) == 90,
        'complete independently verified fixed LR reference')
    return seal


def _test_rows(reader):
    rows = list(reader.test); ids = [r['session_id'] for r in rows]
    c.require(reader.inner_repeat is None and len(ids) == len(set(ids)) == 30
        and set(ids) == set(reader.scope['test']) and not set(ids)&{r['session_id'] for r in reader.train}
        and all(r['repetition'] == 1 for r in rows), 'exact final thirty disjoint outer parents')
    return rows,ids


def predict_endpoint(complete_ref, reader, model_seal_ref, clock, home):
    from .fit import read_snapshot, build_fixed_fusion_model
    clock.guard(); home=Path(home)
    c.require(home.absolute().is_relative_to(OUT), 'own final prediction namespace')
    seal=authorize_model_seal(model_seal_ref,clock.guard)
    complete,payload=read_snapshot(complete_ref,purpose='production',guard=clock.guard)
    context=complete['identity_context']; key=_key(context)
    c.require(seal['models'][key] == complete_ref and reader.scope['id'] == context['scope_id']
        and reader.arm == context['arm'] and [r['session_id'] for r in reader.train] == context['train_ids']
        and reader.scope['classes'] == complete['classes'], 'own frozen final role')
    c.require(torch.cuda.is_available(), 'CUDA FP32 neural inference required')
    rows,ids=_test_rows(reader); statistics=read_ref(complete['statistics'])
    model=build_fixed_fusion_model(_path(complete['model_config'],clock.guard),
        _path(complete['vocabulary'],clock.guard),graphs.build_graphs(),5,statistics)
    model.load_state_dict(payload['model'],strict=True);validate_fixed_statistics(model,statistics)
    model.eval();model.requires_grad_(False)
    c.require(next(model.parameters()).device.type == 'cuda' and all(not m.training for m in model.modules())
        and all(p.dtype==torch.float32 and torch.isfinite(p).all() for p in model.parameters()), 'frozen normal-eval CUDA FP32 model')
    before={k:v.detach().clone() for k,v in model.state_dict().items()}
    reader._check_codec(payload['codec']);reader._codec=deepcopy(payload['codec']);reader._stat_scale=deepcopy(payload['stat_scale'])
    reader.set_phase('B');reader.set_test_seal(model_seal_ref)
    try:
        with torch.inference_mode():
            view,ci,cv=reader.batch_rows(rows,'post',payload['codec'],split='test')
            logits,representation=forward_visits(model,view,ci,cv,30,microbatch=2048,guard=clock.guard)
            fused=model.aggregator(representation);direct=model.stat_direct(view['stat178'])
            c.require(torch.allclose(logits,fused+direct,atol=1e-4,rtol=1e-4), 'frozen logit path decomposition agrees')
            logits=logits.double();probability=logits.softmax(-1)
            saved=[dict(session_id=sid,logits=z,probabilities=p,fusion_head_logits=f,stat_direct_logits=d)
                for sid,z,p,f,d in zip(ids,logits.cpu().tolist(),probability.cpu().tolist(),fused.double().cpu().tolist(),direct.double().cpu().tolist())]
        validate_predictions(saved,ids,complete['classes'])
    finally:
        c.require(all(torch.equal(v,model.state_dict()[k]) for k,v in before.items())
            and all(p.grad is None for p in model.parameters()), 'inference changes no model state or gradient')
        validate_fixed_statistics(model,statistics)
    reference=c.put(home/'complete.json',dict(passed=True,scope_id=SCOPE,method=key,training_role='outer-final90',
        inner_repeat=None,classes=complete['classes'],complete=complete_ref,snapshot=complete['snapshots']['100'],
        model_seal=model_seal_ref,rows=saved,labels_read=False,test_pre_reads=0,pre_numeric_reads=0,
        test_post_parents=30,pure_post_inference=True,exact_saved_coordinates=True,normal_eval=True,model_state_unchanged=True))
    clock.event('O1_test_predictions_sealed',method=key,parents=30,model_seal=model_seal_ref,prediction=reference,
        read_side='post',test_pre_reads=0)
    del model,payload,before;gc.collect();torch.cuda.empty_cache()
    return reference


def predict_lr(verified_lr_ref,reader,model_seal_ref,clock,home):
    clock.guard();home=Path(home);c.require(home.absolute().is_relative_to(OUT), 'own LR prediction namespace')
    seal=authorize_model_seal(model_seal_ref,clock.guard);receipt=read_ref(verified_lr_ref)
    c.require(seal['models']['LR'] == verified_lr_ref and receipt['schema'] == LR_SCHEMA
        and receipt['classes'] == reader.scope['classes'] and set(receipt['train_ids']) == {r['session_id'] for r in reader.train},
        'same final LR and same ninety training members')
    payload=torch.load(c.fs(_path(receipt['model'],clock.guard)),map_location='cuda:0',weights_only=True)
    _validate_lr_payload(payload,require_cuda=True)
    before={k:v.detach().clone() for k,v in {**payload['state'],'mu':payload['mu'],'scale':payload['scale']}.items()}
    rows,ids=_test_rows(reader);reader.set_phase('B');reader.set_test_seal(model_seal_ref)
    with torch.inference_mode():
        raw=np.stack([reader.stats_raw(row,'post',split='test') for row in rows])
        transformed=features.transforms_tensor(torch.as_tensor(raw,device='cuda:0',dtype=torch.float64))
        logits=_lr_logits(transformed,payload);probability=logits.softmax(-1)
        saved=[dict(session_id=sid,logits=z,probabilities=p) for sid,z,p in zip(ids,logits.cpu().tolist(),probability.cpu().tolist())]
    now={**payload['state'],'mu':payload['mu'],'scale':payload['scale']}
    c.require(all(torch.equal(v,now[k]) for k,v in before.items()), 'fixed LR parameters and scale unchanged')
    validate_predictions(saved,ids,receipt['classes'])
    reference=c.put(home/'complete.json',dict(passed=True,scope_id=SCOPE,method='LR',training_role='outer-final90',
        inner_repeat=None,classes=receipt['classes'],complete=verified_lr_ref,snapshot=receipt['model'],
        model_seal=model_seal_ref,rows=saved,labels_read=False,test_pre_reads=0,pre_numeric_reads=0,
        test_post_parents=30,pure_post_inference=True,exact_saved_coordinates=True,
        LR_historical_selection_budget=True,coordinate_refit=False))
    clock.event('O1_test_predictions_sealed',method='LR',parents=30,model_seal=model_seal_ref,prediction=reference,
        read_side='post',test_pre_reads=0)
    del payload,before;gc.collect();torch.cuda.empty_cache()
    return reference


def _metric(rows,scope,byid):
    value=historical_metric(rows,scope,byid)
    value['balanced_accuracy']=float(np.mean([v['recall'] for v in value['per_class']]))
    return value


def _pair(reference,candidate,scope,byid):
    value=historical_pair(reference,candidate,scope,byid)
    value['reference']=_metric(reference,scope,byid);value['candidate']=_metric(candidate,scope,byid)
    value['delta']['balanced_accuracy']=value['candidate']['balanced_accuracy']-value['reference']['balanced_accuracy']
    return value


def _bootstrap(reference,candidate,scope,byid,*,repetitions=20000,seed=2026111601,guard=lambda:None):
    """Fixed-model paired domain-stratified URL bootstrap; not a training gate."""
    guard(); old={r['session_id']:r for r in reference};ids=[r['session_id'] for r in candidate]
    c.require(set(ids)==set(old) and len(ids)==len(set(ids)) and
        len({byid[s]['content_id'] for s in ids})==len(ids),'one frozen outer visit per distinct URL')
    y=np.asarray([scope['classes'].index(byid[s]['domain']) for s in ids],dtype=np.int64)
    a=np.asarray([np.argmax(old[s]['logits']) for s in ids]);b=np.asarray([np.argmax(r['logits']) for r in candidate])
    groups=[np.flatnonzero(y==k) for k in range(5)];c.require(all(len(g)>0 for g in groups),'all five domain strata supported')
    rng=np.random.default_rng(seed)
    draw=np.concatenate([rng.choice(g,size=(repetitions,len(g)),replace=True) for g in groups],axis=1)
    def f1(pred):
        cm=np.zeros((repetitions,5,5),dtype=np.int64)
        np.add.at(cm,(np.arange(repetitions)[:,None],y[draw],pred[draw]),1)
        diagonal=np.diagonal(cm,axis1=1,axis2=2).astype(np.float64);den=cm.sum(1)+cm.sum(2)
        return np.divide(2*diagonal,den,out=np.zeros_like(diagonal),where=den>0).mean(1)
    delta=f1(b)-f1(a);guard();lo,hi=np.quantile(delta,[.025,.975])
    observed=_metric(candidate,scope,byid)['macro_F1']-_metric(reference,scope,byid)['macro_F1']
    return dict(passed=True,comparison='JP-JS',metric='macro_F1',point=float(observed),
        interval=[float(lo),float(hi)],level=.95,replicates=repetitions,seed=seed,
        domain_stratum_counts=[len(g) for g in groups],physical_URL_clusters=len(ids),
        pairing='shared resampled URL indices for both frozen models',replicate_deltas=delta.tolist(),
        conditional_on_fixed_models=True,training_randomness_not_covered=True,new_external_dataset=False,
        model_selection=False,business_gate=False)


def score_saved_predictions(book,predseal,clock,home):
    clock.guard();home=Path(home);seal=read_ref(predseal)
    c.require(home.absolute().is_relative_to(OUT) and seal['passed'] and seal['schema']==PREDICTION_SCHEMA
        and set(seal['predictions'])==set(METHODS),'all three prediction blocks before scoring')
    model_ref=seal['model_seal'];models=authorize_model_seal(model_ref,clock.guard)['models']
    scope=next(r for r in book['scopes'] if r['id']==SCOPE);byid={r['session_id']:r for r in book['visits']}
    ids=list(scope['test']);frozen={}
    c.require(len(ids)==len(set(ids))==30 and not set(ids)&set(scope['train']),'complete final test roster')
    for method in METHODS:
        block=read_ref(seal['predictions'][method])
        endpoint=read_ref(models[method])
        expected_snapshot=endpoint['model'] if method=='LR' else endpoint['snapshots']['100']
        c.require(block['passed'] and block['method']==method and block['scope_id']==SCOPE
            and block['classes']==scope['classes'] and block['training_role']=='outer-final90'
            and block['inner_repeat'] is None and block['complete']==models[method] and block['model_seal']==model_ref
            and block['snapshot']==expected_snapshot
            and block['labels_read'] is False and block['pre_numeric_reads']==block['test_pre_reads']==0
            and block['test_post_parents']==30 and block['pure_post_inference'] is True,'exact frozen final prediction identity')
        validate_predictions(block['rows'],ids,scope['classes']);lookup={r['session_id']:r for r in block['rows']}
        frozen[method]=[lookup[s] for s in ids]
    clock.event('O1_all_predictions_authorize_test_labels',predictions=predseal,model_seal=model_ref,
        physical_test_visits=30,all_predictions_before_scoring=True)
    metrics={m:_metric(r,scope,byid) for m,r in frozen.items()}
    comparisons={f'{new}-{old}':_pair(frozen[old],frozen[new],scope,byid)
        for new,old in (('JP','JS'),('JP','LR'),('JS','LR'))}
    bootstrap=_bootstrap(frozen['JS'],frozen['JP'],scope,byid,guard=clock.guard)
    bootstrap_ref=c.put(home/'bootstrap-JP-JS.json',bootstrap)
    summary={k:v for k,v in bootstrap.items() if k!='replicate_deltas'}
    extreme={}
    for method,rows in frozen.items():
        values=[]
        for r in rows:
            truth=scope['classes'].index(byid[r['session_id']]['domain']);z=np.asarray(r['logits'],dtype=np.float64)
            ce=float(z.max()+np.log(np.exp(z-z.max()).sum())-z[truth]);pred=int(z.argmax())
            values.append(dict(session_id=r['session_id'],content_id=byid[r['session_id']]['content_id'],
                truth=scope['classes'][truth],prediction=scope['classes'][pred],correct=pred==truth,
                CE=ce,target_probability=r['probabilities'][truth],confidence=max(r['probabilities'])))
        values.sort(key=lambda v:-v['CE']);total=sum(v['CE'] for v in values)
        extreme[method]=dict(rows=values,top2_CE_share=sum(v['CE'] for v in values[:2])/total if total else 0.,
            all_samples_retained=True,probability_calibrated=False)
    reference=c.put(home/'scores.json',dict(passed=True,experiment='Q4-F1-O1-full',scope_id=SCOPE,
        classes=scope['classes'],metrics=metrics,comparisons=comparisons,primary_comparison='JP-JS',
        primary_bootstrap=summary,bootstrap=bootstrap_ref,probability_diagnostics=extreme,
        predictions_seal=predseal,model_seal=model_ref,physical_test_visits=30,distinct_contents=30,
        logical_prediction_rows=90,known_URL_new_visit=True,unknown_URL_generalization=False,
        test_pre_reads=0,post_only_inference=True,new_model_selection=False,
        secondary_comparisons_descriptive=True,LR_historical_selection_budget=True,
        external_blind_test=False,interpretation='fixed final90 on historical outer repeat1',
        activity_seconds=clock.activity()))
    clock.event('O1_unified_outer_scores_complete',score=reference,physical_visits=30,
        logical_prediction_rows=90,test_pre_reads=0)
    return reference


def synthetic_scoring_acceptance():
    classes=['bing.com','developer.mozilla.org','github.com','wikipedia.org','youtube.com']
    scope=dict(classes=classes,label='domain');byid={};old=[];new=[]
    for k,label in enumerate(classes):
        for j in range(2):
            sid=f'synthetic-{k}-{j}';byid[sid]=dict(domain=label,content_id=sid,repetition=1)
            for rows,pred in ((old,k if k!=1 or j!=0 else 3),(new,k if k!=2 or j!=0 else 0)):
                z=np.zeros(5);z[pred]=2.;p=np.exp(z-z.max());p/=p.sum()
                rows.append(dict(session_id=sid,logits=z.tolist(),probabilities=p.tolist()))
    pair=_pair(old,new,scope,byid)
    c.require(pair['repaired']==pair['new_errors']==1 and pair['changed']==2,'synthetic repair/new-error counts')
    boot=_bootstrap(old,new,scope,byid,repetitions=200,seed=2026111601)
    c.require(boot==_bootstrap(old,new,scope,byid,repetitions=200,seed=2026111601),'deterministic paired bootstrap')
    return dict(passed=True,synthetic_only=True,real_data_reads=0,model_loads=0,CUDA_calls=0,
        optimizer_updates=0,repairs=1,new_errors=1,bootstrap_replays=2,
        bootstrap_domain_counts=boot['domain_stratum_counts'])
