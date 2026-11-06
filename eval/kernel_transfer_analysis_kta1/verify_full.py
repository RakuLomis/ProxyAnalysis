"""Independent source-full terminal metadata verifier; standard library only.

Numerical replay and scientific scoring belong to the frozen producers.
This process checks original acceptance gates and all required identities.
It hashes parameter files and metadata but does not rehash/decode the large
M64 Z167 forecasts; their producer commitments remain explicitly identified.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path,PurePosixPath
import time
import common as c
from full_reuse import POLICY,_numeric

ARMS=('S','Raw','K00P','K00G','K10P','K01P','K11P','K11G','K11Pperm')
VARIANTS=('K00P','K10P','K01P','K11P','K11Pperm','K00G','K11G')
REFS=('K00P','S','Raw','K11G','K11Pperm')
CORE=('conditional_kernel.py','diagnostics.py','risk_adapter.py','legacy_math.py','scopes.py',
      'convex_head.py','bounded_hessian.py','resource_runtime.py','monitor.py')


def _canonical(name):
    c.require(isinstance(name,str) and name and ':' not in name and '\\' not in name,'canonical evidence path')
    p=PurePosixPath(name)
    c.require(not p.is_absolute() and str(p)==name and all(k not in ('','.','..') for k in name.split('/')),'no evidence traversal')
    return name


def _direct(parent,path,digest=None,*,opaque_large=False):
    name=_canonical(c.rel(path) if Path(path).is_absolute() else str(path))
    c.require(name in parent['files'],'directly sealed full evidence '+name)
    expected=parent['files'][name]
    c.require(isinstance(expected,str) and len(expected)==64 and all(k in '0123456789abcdef' for k in expected),'explicit producer SHA')
    if digest is not None:c.require(expected==digest,'producer registry digest agrees')
    if opaque_large:
        p=c.fs(c.ROOT/name);c.require(p.is_file() and p.stat().st_size>0,'retained large prediction file exists')
    else:c.checked(c.ROOT/name,expected,'independent source-full evidence')
    return c.ROOT/name


def _receipt(path,*,large_names=()):
    value=c.read(path);c.require(value.get('passed') is True and isinstance(value.get('files'),dict),'positive producer receipt')
    for name in value['files']:_direct(value,name,opaque_large=PurePosixPath(name).name in large_names)
    return value


def _json(parent,path):return c.read(_direct(parent,path))


def _zero(value,fields):
    for name in fields:c.require(value.get(name)==0,'prohibited read count '+name)


def _endpoint(e,scope,arm,contract_sha):
    c.require(e['scope_id']==scope and e['arm']==arm and e.get('accepted') is True,'exact accepted endpoint identity')
    marker=_receipt(c.ROOT/_canonical(e['complete_path']))
    c.require(marker['scope_id']==scope and marker['arm']==arm and marker['contract_sha256']==contract_sha
        and marker['risk_fingerprint']==e['risk_fingerprint'],'same full endpoint risk/contract')
    _direct(marker,e['path'],e['sha256']);_direct(marker,e['metadata_path'],e['metadata_sha256'])
    md=c.read(c.ROOT/e['metadata_path'])
    c.require(md['passed'] and md['accepted'] and md['scope_id']==scope and md['arm']==arm
        and md['contract_sha256']==contract_sha and md['risk_fingerprint']==e['risk_fingerprint']
        and md['sha256']==e['sha256'] and md['parameter_path']==e['path'] and md['risk_audit']==e['risk_audit'],
        'full model sidecar agreement')
    _numeric(md['risk_audit'])
    c.require(md['t']==4. and md['tau']==0 and md['lambda_x']==.0025 and md['bias_regularized'] is False
        and abs(float(md['expected_objective'])-md['risk_audit']['objective'])<1e-10,'original full hard risk replay')
    _zero(md,('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads'))
    return md


def verify(root=None):
    start=time.perf_counter();root=c.OUT if root is None else Path(root)
    c.require(root.absolute()==c.OUT.absolute() and root.name.startswith('full-'),'current owned full namespace only')
    contract=c.read(root/'contract.json');cfg=c.read(root/'inventory.json');execution=c.read(root/'execution.json')
    contract_sha=c.sha(root/'contract.json')
    c.require(contract['execution_stage']=='source-full' and contract['full_round_authorized'] is True,
        'authorized source-full contract')
    for name in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        c.require(contract.get(name) is False and cfg.get(name) is False,'source-only capabilities '+name)
    registry=cfg['scope_registry'];c.require(len(registry)==len(cfg['source_tasks'])==120,'all120 source roles')
    c.require(cfg['allowed_training_scope_ids']==[v['id'] for v in cfg['source_tasks']],'exact authorized source role list')
    c.require(contract['source_snapshot']==execution,'same frozen full execution handoff')
    for name,digest in execution['files'].items():c.checked(c.ROOT/execution['snapshot']/name,digest,'full frozen source module')
    reuse=c.read(root/'reuse/pilot-catalog.json')
    for name in CORE:c.require(execution['files'][name]==reuse['scientific_core'][name],'pilot/full scientific source identity '+name)
    auth=c.read(root/'budget/source-full-authorization.json')
    c.require(auth['passed'] and auth['cumulative_hard_seconds']==108000.
        and auth['conservative_forecast_gate_seconds']==86400. and auth['closeout_reserve_seconds']==300,
        'approved cumulative30h/24h and5min closeout')
    model_seal=_receipt(root/'models-complete.json')
    c.require(model_seal['source_only'] and model_seal['contract_sha256']==contract_sha
        and model_seal['endpoints']==1080,'global source model barrier')
    endpoints=_json(model_seal,root/'classification/endpoint-registry.json')['endpoints']
    expected={(sid,a) for sid in registry for a in ARMS};keys=[(e['scope_id'],e['arm']) for e in endpoints]
    c.require(len(keys)==len(set(keys))==1080 and set(keys)==expected,'complete nine-arm120 model matrix')
    for e in endpoints:
        c.guard();md=_endpoint(e,e['scope_id'],e['arm'],contract_sha)
        c.require(md['rows']==(336 if e['arm']=='S' else 480 if e['arm']=='Raw' else 1488),'original classification row slots')
        for p,h in (('path','sha256'),('metadata_path','metadata_sha256')):_direct(model_seal,e[p],e[h])
    transfer=_receipt(root/'transfer/complete.json')
    c.require(transfer['complete_source_transfer_ledger'] and transfer['H_reads']==transfer['query_pre_reads']==0,'source transfer completion')
    definition=_json(transfer,root/'transfer/definition.json');tr=_json(transfer,root/'transfer/registry.json')
    ts=_json(transfer,root/'transfer/summary.json');identity=definition['scientific_identity']
    c.require(definition['passed'] and definition['M']==64 and tuple(definition['variants'])==VARIANTS
        and ts['scientific_identity']==tr['scientific_identity']==identity,'fixed M64 seven-output transfer identity')
    c.require(len(tr['heads'])==ts['heads']==960 and len(tr['contents'])==ts['contents']==2880
        and len(tr['probes'])==ts['strict_probes']==1440 and len(tr['pools'])==ts['P_G_pools']==1920,
        'complete transfer scope and fit counts')
    headdefs={h['id']:h for v in cfg['scope_dag'].values() for h in v['heads']}
    seen_heads=set();seen_content=set();parents=0;cells=0
    by_content={(e['role_id'],e['head_id'],e['content']):e for e in tr['contents']}
    c.require(len(by_content)==2880,'no repeated transfer content endpoint')
    for h in tr['heads']:
        c.guard();path=_direct(transfer,h['path'],h['sha256']);md=c.read(path);definition_h=md['head']
        hid=definition_h['id'];c.require(hid not in seen_heads and headdefs.get(hid)==definition_h
            and md['scientific_identity']==identity and md['passed'],'exact MIX/LOBO member identity')
        seen_heads.add(hid);entries=md['content_entries']
        c.require(len(entries)==3 and {v['content'] for v in entries}==set(definition_h['held_contents']),
            'three held contents per calibrated head')
        for e in entries:
            key=(e['role_id'],e['head_id'],e['content']);c.require(key not in seen_content and by_content.get(key)==e,'same accepted content registry')
            seen_content.add(key)
            marker_path=c.ROOT/_canonical(e['complete_path']);c.checked(marker_path,e['complete_sha256'],'accepted transfer content receipt')
            receipt=_receipt(marker_path,large_names=('Z167-M64.pt',))
            c.require(receipt['scientific_identity']==identity and receipt['role_id']==key[0]
                and receipt['head_id']==key[1] and receipt['content']==key[2]
                and receipt['parent_rows']==e['parent_rows']==84 and receipt['cells']==e['cells']==14,
                'seven outputs times T4/S8 parent rows')
            _zero(receipt,('source_query_reads','H_reads','query_pre_reads','target_U_training_numeric_reads'))
            commit=_json(receipt,marker_path.parent/'forecast-identities.json')
            c.require(commit['passed'] and commit['M']==64 and tuple(commit['variants'])==VARIANTS
                and commit['scientific_identity']==identity,'pre-truth prediction commitment identity')
            prediction=_receipt(marker_path.parent/'predictions-complete.json',large_names=('Z167-M64.pt',))
            c.require(prediction['all_forecasts_committed_before_truth'] and prediction['labels_read'] is False
                and prediction['M_per_parent']==64,'transfer prediction barrier before held C truth')
            results=_json(receipt,marker_path.parent/'results.json')
            c.require(results['prediction_SHA_unchanged_after_truth'] and results['parent_equal']
                and results['source_deployment_equal'] and len(results['per_parent'])==84 and len(results['records'])==14,
                'unchanged post-truth predictions and per-parent scoring')
            c.require({(v['path'],v['variant']) for v in results['records']}=={(p,a) for p in ('T','S') for a in VARIANTS},
                'all transfer input paths and controls')
            parents+=84;cells+=14
    c.require(seen_heads==set(headdefs) and parents==ts['parent_rows']==241920 and cells==ts['cells']==40320,
        'all registered heads and parent mass rows')
    probe_keys=set()
    for e in tr['probes']:
        c.guard();sid=e['role_id'];content=e['content'];key=(sid,content)
        c.require(key not in probe_keys and sid in registry and content in registry[sid]['C_contents'],'strict probe one per source C content')
        probe_keys.add(key);audit=e['scope_audit']
        c.require(audit['passed'] and audit['whole_source_content_excluded'] and audit['target_business_excluded'],
            'strict content/target-business-out probe')
        md=_endpoint(e['entry'],sid,e['entry']['arm'],contract_sha);c.require(md['rows']==172,'strict real-post-only source136/target36')
    c.require(probe_keys=={(s['id'],v) for s in cfg['source_tasks'] for v in s['C_contents']},'all1440 required probes')
    pool_keys=set()
    for p in tr['pools']:
        key=(p['role_id'],p['head_id'],p['kind']);c.require(key not in pool_keys and p['kind'] in ('P','G'),'unique source P/G kernel')
        pool_keys.add(key);r=p['record'];head=headdefs[p['head_id']]
        c.require(p['role_id']==head['role_id'] and r['passed'] and sorted(r['train_contents'])==head['train_contents'] and p['preparation']['passed'],
            'kernel scope excludes held content')
        c.checked(c.ROOT/r['complete_path'],r['complete_sha256'],'accepted kernel producer receipt')
        md=c.read(c.ROOT/r['complete_path'])
        c.require(md['passed'] and md['role_id']==p['role_id'] and md['kind']==p['kind']
            and md['train_contents']==head['train_contents'] and md['logical_ridge']==10,'C9/donor8 kernel producer')
        _direct(md,r['path'],r['sha256'])
    evaluation=_receipt(root/'evaluation/complete.json');es=_json(evaluation,root/'evaluation/summary.json')
    c.require(evaluation['rows']==es['prediction_rows']==25920 and evaluation['independent_contents']==es['independent_contents']==18
        and evaluation['distinct_query_visits']==es['independent_visits']==288 and es['models']==1080
        and es['source_tasks']==120 and es['actual_H_completed'] is False,'complete source-only query evaluation')
    access=_json(evaluation,root/'evaluation/access-summary.json')
    c.require(access['passed'] and access['post_package_reads']==access['label_package_reads']==120,'120 authorized post+label packages')
    _zero(access,('H_reads','query_pre_reads','target_U_training_numeric_reads','actual_H_reads'))
    prediction=_receipt(root/'evaluation/predictions/complete.json')
    c.require(prediction['rows']==25920 and prediction['labels_read'] is False and prediction['source_only']
        and prediction['models_complete_sha256']==c.sha(root/'models-complete.json'),'all predictions sealed before labels')
    c.require(len(es['performance'])==9 and {v['arm'] for v in es['performance']}==set(ARMS)
        and len(es['comparisons'])==5 and {v['reference'] for v in es['comparisons']}==set(REFS),
        'all nine methods and five prespecified comparisons')
    for v in es['comparisons']:
        c.require(v['candidate']=='K11P' and v['draws']==10000 and v['content_clusters']==18
            and v['individual_coverage']==.99 and v['family_comparisons']==5
            and v['conditional_on_fixed_models'] is True,'correct source content-bootstrap family')
    return dict(passed=True,metadata_only=True,model_tensor_decodes=0,kernel_tensor_decodes=0,
        large_Z167_tensor_decodes=0,large_Z167_byte_rehash=False,large_tensor_producer_commitments_retained=True,
        new_fits=0,new_predictions=0,new_scoring=0,source_only=True,actual_H_completed=False,
        classifiers=1080,calibration_heads=960,held_content_cells=2880,strict_probes=1440,P_G_kernels=1920,
        M64_parent_rows=parents,transfer_path_kernel_cells=cells,source_query_prediction_rows=25920,
        independent_source_contents=18,independent_source_visits=288,five_primary_comparisons=True,
        post_package_reads=120,label_package_reads=120,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        original_numerical_gates_unchanged=True,scientific_core_matches_pilot=True,
        all_actual_H_capabilities_closed=True,seconds=time.perf_counter()-start)


def engineering():
    rejected=[]
    for path in ('../outside','/absolute','F:/outside','outputs\\alias','outputs//alias'):
        try:_canonical(path)
        except RuntimeError:rejected.append(path)
    c.require(len(rejected)==5,'independent final evidence path rejection')
    _canonical('outputs/kernel-transfer-analysis-kta1/run-01/full-r1/models-complete.json')
    return dict(passed=True,synthetic_only=True,no_tensor_decodes=True,path_rejections=len(rejected),new_fits=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root');args=parser.parse_args()
    try:print(json.dumps(verify(args.root),ensure_ascii=False,allow_nan=False));raise SystemExit(0)
    except Exception as exc:print(json.dumps(dict(passed=False,error_type=type(exc).__name__,message=str(exc)),ensure_ascii=False));raise SystemExit(1)
