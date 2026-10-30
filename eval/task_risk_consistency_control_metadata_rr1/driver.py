"""Metadata-only certification executed exclusively from verified code bytes."""
import ast
import copy
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import os
import sys
import time
from collections import Counter

FULL='outputs/task-risk-consistency-control-20261022/full-01'
C1='outputs/task-risk-consistency-control-20261022/engineering-repair-04-c1'
BASE='outputs/context-conditional-channel-20261019/run-01'
PQ2='outputs/protocol-positive-quantile-drift-20261019/run-01'


class Context:
    def __init__(self,root,out,cfg,boot):
        self.root,self.out,self.cfg,self.boot=root,out,cfg,boot
        self.assets={};self.cache={};self.events=[];self.preserved={}
        self.payload_bytes_read=0
    def require(self,ok,msg):
        if not ok:raise RuntimeError('TRC1 metadata RR1: '+msg)
    def elapsed(self):return 90.+time.perf_counter()-self.boot
    def guard(self,closeout=False):
        self.require(self.elapsed()<(355. if closeout else 300.),'Finite metadata repair activity allowance reached')
        self.require(2766.+self.elapsed()<46800.,'Original cumulative full budget exhausted')
    def rel(self,p):return Path(p).resolve().relative_to(self.root).as_posix()
    def path(self,name):
        p=(self.root/name).resolve()
        self.require(p.is_relative_to(self.root),'Historical read escaped workspace')
        self.require('datasets' not in {x.casefold() for x in p.parts},'Raw datasets forbidden')
        self.require(p.suffix.lower() not in {'.pt','.parquet','.pcap','.pcapng','.npy','.npz','.feather'},'Payload read forbidden')
        self.require(not p.name.casefold().startswith(('h-','source-query-','target-u','u-training')),'Query/H/U read forbidden')
        return p
    def register(self,files,origin):
        for name,h in files.items():
            if not isinstance(h,str) or len(h)!=64:continue
            self.require(name not in self.assets or self.assets[name]==h,'Conflicting inherited SHA: '+name)
            self.assets[name]=h
    def read(self,name,expected=None,purpose='metadata'):
        self.guard();p=self.path(name);name=self.rel(p)
        expected=expected or self.assets.get(name)
        self.require(isinstance(expected,str) and len(expected)==64,'Unregistered historical metadata: '+name)
        before=p.stat();raw=p.read_bytes();after=p.stat()
        actual=hashlib.sha256(raw).hexdigest()
        self.require(actual==expected and (before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Historical SHA/stat mismatch: '+name)
        self.preserved[name]=expected
        self.events.append(dict(path=name,purpose=purpose,expected_sha256=expected,bytes=len(raw),
            activity_seconds=self.elapsed(),payload=False))
        if p.suffix.lower()!='.json':return raw
        value=json.loads(raw.decode('utf-8-sig'),parse_constant=lambda v:(_ for _ in ()).throw(ValueError('Nonfinite JSON '+v)))
        self.cache[name]=value
        return value
    def write(self,name,value):
        p=(self.out/name).resolve();self.require(p.is_relative_to(self.out),'Repair write escaped new root')
        p.parent.mkdir(parents=True,exist_ok=True)
        data=(json.dumps(value,ensure_ascii=False,sort_keys=True,allow_nan=False)+'\n').encode()
        tmp=p.with_name(p.name+'.tmp')
        with tmp.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    def checked_sidecar(self,p):return self.read(p,purpose='historical-endpoint-sidecar')


def authenticate(c):
    # All local anchors are the accepted prior stop, never a fresh data index.
    roots={name:c.read(name,h,'accepted-prior-stop-control') for name,h in c.cfg['old_control_pins'].items()}
    sup=roots[FULL+'/supervision/seal.json'];worker=roots[FULL+'/seal.json'];analysis=roots[FULL+'/analysis-stop-01/seal.json']
    for value in [sup,worker,analysis]:c.register(value['files'],'accepted-prior-stop-seal')
    # Recheck every prior NEW control and its stop/report provenance; no .pt was
    # produced by this initialization stop. Old engineering payloads are not read.
    for value in [sup,worker,analysis]:
        for name,h in value['files'].items():c.read(name,h,'prior-stop-preservation')
    readback=c.read(FULL+'/external-readback-01/seal.json',sup['readback_seal_sha256'],
        'accepted-prior-independent-readback-seal')
    c.register(readback['files'],'accepted-prior-independent-readback-seal')
    verification=c.read(FULL+'/external-readback-01/verification.json')
    c.require(verification['passed'] and verification['closeout_integrity_passed'] and
        verification['scientific_full_coverage_passed'] is False,'Prior stop/readback status changed')
    reads=c.read(FULL+'/external-readback-01/readback-files.json')['reads']
    completion_path=FULL+'/completion.json'
    published=[v['sha256'] for v in reads if v['path']==completion_path]
    c.require(len(published)==1,'Prior independent readback does not bind exact completion control')
    # This is an already published local stop-control snapshot, never a new
    # traffic/model authorization from an unregistered payload's current hash.
    c.register({completion_path:published[0]},'previously-sealed-local-readback-control')
    ref=c.read(FULL+'/closeout/report-reference.json')
    c.read(ref['path'],ref['sha256'],'prior-published-report-preservation')
    prior_verification=c.read(FULL+'/preverification/verification.json')
    for name,h in prior_verification['old_control_files'].items():
        c.read(name,h,'previously-preserved-old-stop-control')
    stopped=c.read(FULL+'/completion.json')
    c.require(stopped['passed'] is False and stopped['fits_started']==0 and stopped['logical_models']==0,'Prior stop incorrectly overwritten')
    c.require(stopped['primary_error']['message']=='TRC1: Historic role/selection regularization mismatch','Prior stopping cause changed')
    latest=c.read(FULL+'/analysis-stop-01/analysis-budget.json')
    c.require(latest['conservative_cumulative_charge_seconds']==2766,'Latest inherited budget changed')
    authority=c.read(FULL+'/audits/historical-source-authority.json')
    c.require(authority['passed'] and authority['fresh_payload_whitelist_entries']==0,'Prior source authority not qualified')
    for item in authority['authenticated_control_reads']:
        value=c.read(item['path'],item['expected_sha256'],'existing-authentication-chain')
        if isinstance(value,dict):
            for field in ['files','unique_read_files']:
                if isinstance(value.get(field),dict):c.register(value[field],item['path'])
    parent_path='outputs/c-mean-task-alignment-20261020/run-01/manifests/contract.json'
    c.require(parent_path in c.cache,'Authenticated parent contract absent')
    parent=c.cache[parent_path]
    old_contract=c.read(C1+'/manifests/contract.json',
        c.cache[FULL+'/preverification/reuse-manifest.json']['files'][C1+'/manifests/contract.json'],
        'inherited-engineering-role-contract')
    c.require(parent['roles']==old_contract['roles'] and len(parent['roles'])==60,'Parent formal roles changed')
    c.register(c.cache[FULL+'/preverification/reuse-manifest.json']['files'],'sealed-engineering-reuse-manifest')
    c.require(len(c.assets)>100000,'Inherited asset authority incomplete')
    # Exact dependency installation metadata and versions, without native import.
    deps={}
    for name,old in authority['packages_unchanged'].items():
        version=importlib.metadata.version(name)
        dist=importlib.metadata.distribution(name)
        actual={str(dist.locate_file(e)):hashlib.sha256(dist.locate_file(e).read_bytes()).hexdigest()
            for e in dist.files or () if e.name in {'METADATA','WHEEL','INSTALLER'} and '.dist-info' in e.as_posix()}
        c.require(dict(version=version,metadata_sha256=actual)==old,'Dependency installation metadata changed: '+name)
        deps[name]=dict(version=version,metadata_sha256=actual,unchanged=True)
    c.write('audits/dependencies.json',dict(passed=True,packages=deps,native_imports=False,dependencies_modified=False))
    c.write('audits/source-authority.json',dict(passed=True,parent_contract=parent_path,
        inherited_assets=len(c.assets),fresh_payload_whitelist_entries=0,authority_reads=len(authority['authenticated_control_reads']),
        local_recovery_roots_not_external_notarization=True,old_stops_preserved=True))
    return parent,old_contract,authority


def audit_optimizer(c,m,r,arm,t):
    opt=m['optimizer']
    c.require(m['role_id']==r['id'] and m['arm']==arm and float(m['t'])==t and
        opt['role_id']==r['id'] and opt['arm']==arm and float(opt['t'])==t and
        opt['accepted'] is True and opt['dimensions']==167 and opt['device']=='cuda:0' and opt['dtype']=='float64',
        'Historical optimizer metadata identity mismatch')
    for name,limit in [('max_gradient',1e-5),('objective_replay_error',1e-10),('gradient_replay_error',1e-10)]:
        c.require(isinstance(opt[name],(int,float)) and math.isfinite(opt[name]) and 0<=opt[name]<=limit,'Recorded original numerical gate failed: '+name)


def endpoint_tables(c,parent,old,meta):
    cc=[];baselines=[];physical={};choices=[];samples=[]
    def record(p,m,scope):
        model=p[:-5]+'.pt'
        c.require(m['sha256']==c.assets.get(model),'Declared model SHA differs from inherited registry')
        c.require(p not in physical,'Duplicate physical endpoint sidecar')
        physical[p]=dict(metadata_path=p,expected_metadata_sha256=c.assets[p],model_path=model,
            expected_payload_sha256=c.assets[model],scope=scope,role_id=m['role_id'],t=m['t'],
            optimizer_max_gradient=m['optimizer']['max_gradient'],
            optimizer_objective_replay_error=m['optimizer']['objective_replay_error'],
            optimizer_gradient_replay_error=m['optimizer']['gradient_replay_error'],
            metadata_passed=True,payload_opened=False,numeric_replay=False)
    for r in parent['roles']:
        c.guard();p=PQ2+'/selection/'+r['id']+'/choices.json';choice=c.read(p)
        t=float(choice['choices']['Z167-POS']['t'])
        choices.append(dict(role_id=r['id'],JA_role_t=r['t'],endpoint_t=t,
            differs=float(r['t'])!=t,choice_path=p,choice_sha256=c.assets[p]))
        for K in ['P','G']:
            p=BASE+'/models/outer/'+r['id']+'/CC-'+K+'-V.json';m=c.checked_sidecar(p)
            item=meta.validate_endpoint(r,K,choice,m,c.assets[p[:-5]+'.pt'])
            cc.append(item);record(p,m,'CC-'+K)
            if not samples:samples=[r,K,choice,m,c.assets[p[:-5]+'.pt']]
        for arm in ['Z167-POS-S','Z167-POS-RawPre-small']:
            p=PQ2+'/models/outer/'+r['id']+'/'+arm+'.json';m=c.checked_sidecar(p)
            audit_optimizer(c,m,r,arm,t);record(p,m,arm)
            baselines.append(dict(role_id=r['id'],arm=arm,endpoint_t=t,passed=True,
                metadata_path=p,model_sha256=m['sha256'],payload_opened=False))
    aggregated=meta.aggregate(cc)
    c.write('tables/CC-endpoints.json',dict(summary=aggregated,records=cc))
    c.write('tables/parameter-origins.json',dict(records=choices,
        JA_parameter_mismatch_roles=sum(v['differs'] for v in choices),
        endpoint_t_authority='authenticated PQ2 selection -> sidecar.t -> optimizer.t',
        nested_lbfgs_exit_t_not_used=True))
    c.write('tables/S-Raw-endpoints.json',dict(passed=True,records=baselines,logical_endpoints=120))
    receipts=c.read(C1+'/P1/receipts.json')
    c.require(len(receipts)==64,'Original64 engineering receipts missing')
    engineering=[];roles={r['id']:r for r in old['source_tasks']+old['roles']}
    for receipt in receipts:
        c.require(receipt['passed'] and receipt['main_candidates']==3 and receipt['independent_zero_repeats']==1 and
            receipt['physical_fits']==4 and not receipt['held_before_model_seal'] and not receipt['G_target_identity_bridge'],
            'Historical engineering receipt contract changed')
        records=receipt['main_records']+[receipt['repeat_record']]
        c.require([(x['candidate_id'],x['repeat']) for x in records]==[(0,False),(1,False),(2,False),(0,True)],'Main/repeat identities mixed')
        for item in records:
            c.guard();p=item['sidecar'];m=c.checked_sidecar(p)
            c.require(item['role_id'] in roles and item['role_id']==receipt['role_id'] and
                item['fold']==receipt['fold'] and item['K']==receipt['K'] and
                not item['held_used_for_fit'] and float(item['t'])==4 and item['accepted'],
                'Historical engineer parent/fold/held identity changed')
            c.require(all(m[k]==item[k] for k in ['role_id','fold','K','candidate_id','repeat','delta','t','training_fingerprint','row_fingerprint','optimizer','sha256']),
                'Engineering sidecar differs from original receipt')
            c.require(m['optimizer']['accepted'] and m['optimizer']['dimensions']==167 and m['optimizer']['t']==4 and
                m['optimizer']['max_gradient']<=1e-5 and m['optimizer']['objective_replay_error']<=1e-10 and
                m['optimizer']['gradient_replay_error']<=1e-10,'Engineering original metadata gate failed')
            c.require(item['path']==p[:-5]+'.pt' and m['sha256']==c.assets[item['path']],'Engineering inherited payload identity differs')
            record(p,m,'engineering-repeat' if item['repeat'] else 'engineering-main')
            engineering.append(dict(role_id=item['role_id'],kind=item['kind'],fold=item['fold'],K=item['K'],
                candidate_id=item['candidate_id'],repeat=item['repeat'],metadata_path=p,
                max_gradient=m['optimizer']['max_gradient'],objective_replay_error=m['optimizer']['objective_replay_error'],
                gradient_replay_error=m['optimizer']['gradient_replay_error'],passed=True,payload_opened=False))
    c.require(len(engineering)==256 and len(physical)==496,'Complete historical physical coverage not496')
    c.write('tables/engineering-endpoints.json',dict(passed=True,main=192,repeat=64,records=engineering))
    c.write('tables/all-physical-endpoints.json',dict(passed=True,physical_endpoints=496,records=list(physical.values()),
        logical_Z_candidates=120,logical_outer_baselines=240,logical_engineering=256,
        L_P_L_G_reuse_existing_CC_paths=True,old_source_CC_excluded_due_to_different_generation_mass=True,
        newly_numerically_qualified_endpoints=0))
    return aggregated,choices,engineering,samples


def metadata_tests(c,meta,sample):
    role,K,choice,m,h=copy.deepcopy(sample)
    tests={}
    def rejects(key,mutate):
        values=copy.deepcopy([role,K,choice,m,h]);mutate(values)
        try:meta.validate_endpoint(*values)
        except meta.MetadataValidationError:tests[key]=True
        else:tests[key]=False
    r=copy.deepcopy(role);r['t']=.25
    tests['different_JA_parameter_is_valid']=meta.validate_endpoint(r,K,choice,m,h)['passed']
    changed=copy.deepcopy(m);changed['optimizer']['lbfgs_exit']['t']=999.
    tests['nested_backend_parameter_not_endpoint_authority']=meta.validate_endpoint(role,K,choice,changed,h)['passed']
    rejects('wrong_endpoint_t',lambda v:v[3].__setitem__('t',1. if v[3]['t']==4 else 4.))
    rejects('wrong_optimizer_t',lambda v:v[3]['optimizer'].__setitem__('t',1. if v[3]['t']==4 else 4.))
    rejects('wrong_payload_sha',lambda v:v.__setitem__(4,'0'*64))
    rejects('wrong_role',lambda v:v[3].__setitem__('role_id','foreign'))
    rejects('gradient_above_original_gate',lambda v:v[3]['optimizer'].__setitem__('max_gradient',1.000001e-5))
    rejects('objective_replay_above_original_gate',lambda v:v[3]['optimizer'].__setitem__('objective_replay_error',1.000001e-10))
    rejects('gradient_replay_above_original_gate',lambda v:v[3]['optimizer'].__setitem__('gradient_replay_error',1.000001e-10))
    rejects('wrong_dimensions',lambda v:v[3]['optimizer'].__setitem__('dimensions',96))
    rejects('wrong_rows',lambda v:v[3].__setitem__('training_rows',2943))
    rejects('missing_training_fingerprint',lambda v:v[3].pop('training_fingerprint'))
    rejects('NaN_parameter',lambda v:v[3].__setitem__('t',float('nan')))
    value=dict(passed=all(tests.values()),checks=tests,synthetic_mutations_only=True,original_gates_unchanged=True)
    c.write('tests/metadata-tests.json',value);c.require(value['passed'],'Metadata positive/negative test failed')
    return value


def run(root,out,cfg,snapshot,sf,meta,boot):
    c=Context(root,out,cfg,boot);error=None;summary={};choices=[];engineering=[];tests={}
    try:
        c.require(not any(x in sys.modules for x in ['numpy','pandas','pyarrow','torch']),'Native runtime is forbidden for metadata repair')
        parent,old,authority=authenticate(c)
        # Preserve the exact prior source divergence; never rewrite Full-01.
        previous=c.read(FULL+'/recovery-contract.json')
        change=cfg['allowed_old_registry_change'];differences=[]
        for name,expected in previous['code_sha256'].items():
            actual=hashlib.sha256(snapshot[name]).hexdigest()
            if actual!=expected:differences.append(dict(path=name,previous_sha256=expected,current_sha256=actual))
        c.require(differences==[dict(path=change['path'],previous_sha256=change['previous_registered_sha256'],
            current_sha256=change['previous_stop_observed_sha256'])],'Unexpected unregistered historical source changes')
        for name,check in authority['six_scientific_modules_and_inventory_parser'].items():
            c.require(hashlib.sha256(snapshot['eval/task_risk_consistency_control_full/'+name]).hexdigest()==check['sha256'],
                'Original scientific/parser module changed: '+name)
        for name,h in cfg['plan_sha256'].items():c.read(name,h,'current-authorized-repair-contract')
        c.write('audits/source-compatibility.json',dict(passed=True,previous_divergence_preserved=differences,
            scientific_modules_unchanged=8,executed_helper='verified memory snapshot',
            old_full_source_resealed=False,original_full_run_restarted=False))
        permission_checks={}
        for label,path in [('model',BASE+'/model.pt'),('kernel',BASE+'/pool.pt'),
            ('parquet',BASE+'/data.parquet'),('raw','Datasets/example.pcap'),
            ('H-pre',BASE+'/H-pre.json'),('U-train',BASE+'/U-training.json'),
            ('query',BASE+'/source-query-post.json')]:
            try:c.path(path)
            except RuntimeError:permission_checks[label]=True
            else:permission_checks[label]=False
        c.require(all(permission_checks.values()),'Metadata-only negative read capability failed')
        c.write('tests/read-capability-tests.json',dict(passed=True,checks=permission_checks,
            test_payload_reads=0,API_guards_not_OS_sandbox=True))
        summary,choices,engineering,sample=endpoint_tables(c,parent,old,meta)
        tests['metadata']=metadata_tests(c,meta,sample)
        fixture=out/'tests/source-freeze-fixtures';fixture.mkdir(parents=True,exist_ok=True)
        tests['freeze']=sf.run_self_tests(fixture)
        c.write('tests/source-freeze-tests.json',tests['freeze'])
        c.require(tests['freeze']['passed'],'Source freeze positive/negative tests failed')
        # Archive verified text bytes for future provenance, without importing
        # any full-run scientific modules from their mutable disk locations.
        archive={}
        for name,raw in snapshot.items():
            dest=out/'source-snapshot'/(name+'.source');dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
            archive[name]=dict(path=dest.relative_to(root).as_posix(),sha256=hashlib.sha256(raw).hexdigest())
        c.write('audits/verified-source-snapshot.json',dict(passed=True,files=archive,
            verified_in_process_separate_from_registration=True,source_modules=len(snapshot),
            helper_executed_from_snapshot=True,disk_reimport_of_endpoint_helper=False,
            full_runner_not_executed=True,OS_level_write_lock_claimed=False))
        sf.verify_snapshot(root,cfg['source_manifest'])
        c.require(not any(x in sys.modules for x in ['numpy','pandas','pyarrow','torch']),'Native dependency unexpectedly imported')
        estimate=c.read(C1+'/P2/full-budget-recommendation.json')
        remainder=(estimate['continuation_revalidation_reserve_seconds']+
            sum(x['conservative_seconds'] for x in estimate['per_kind'])+
            estimate['finalization_reserve_seconds'])
        forecast=2766.+c.elapsed()+11.+remainder
        c.write('audits/future-full-budget-reference.json',dict(
            source=C1+'/P2/full-budget-recommendation.json',
            original_measured_engineering_formula_preserved=True,
            new_conservative_total_seconds=forecast,new_conservative_total_hours=forecast/3600,
            estimate_gate_seconds=37440.,below_estimate_gate=forecast<=37440.,
            full_cap_seconds=46800.,full_started=False,full_runtime_remeasured=False,
            forecasting_does_not_authorize_restart=True))
    except BaseException as exc:error=dict(type=type(exc).__name__,message=str(exc))
    passed=error is None and summary.get('passed') is True
    c.write('audits/access-events.json',dict(events=c.events,physical_metadata_reads=sum(e['purpose']=='historical-endpoint-sidecar' for e in c.events),
        payload_bytes_read=0,actual_H_pre_reads=0,target_U_training_numeric_reads=0,new_fits=0,
        native_runtime_imported=False,historical_audit_gaps_preserved=True,API_log_not_OS_access_proof=True))
    c.write('audits/preservation.json',dict(old_control_files=c.preserved,old_results_modified=False,
        prior_stopping_cause_preserved=True,historical_source_divergence_preserved=True))
    c.write('worker-result.json',dict(passed=passed,error=error,physical_endpoints=496 if passed else 0,
        CC_summary=summary,parameter_mismatch_roles=sum(x['differs'] for x in choices),
        new_fits=0,payload_bytes_read=0,original_risk_gradient_replays=0,
        newly_numerically_qualified_for_reuse=0,full_experiment_started=False,
        activity_seconds=c.elapsed(),prior_activity_seconds=2766.,local_cap_seconds=360.,
        full_cap_seconds=46800.,estimate_gate_seconds=37440.))
    files=[p for p in out.rglob('*') if p.is_file() and p.name!='seal.json']
    c.write('seal.json',dict(passed=passed,files={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        metadata_only=True,old_stops_preserved=True,full_experiment_started=False))
    return dict(passed=passed,error=error)
