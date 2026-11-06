"""KTA1 independent pilot JSON/opaque-SHA verifier; standard library only.

No model, kernel or table deserialization, fitting, prediction or scoring.
The numerical replay itself is performed before each immutable endpoint seal;
this process independently verifies its identity, original gates and coverage.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path,PurePosixPath
import sys
try:
    from . import common as c
except ImportError:
    import common as c

ARMS=('S','Raw','K00P','K00G','K10P','K01P','K11P','K11G','K11Pperm')
NEW=('K10P','K01P','K11P','K11G','K11Pperm')
_HASHES={}


def require(ok,message):
    if not bool(ok):raise RuntimeError('KTA1 independent pilot: '+str(message))


def canonical(name):
    require(isinstance(name,str) and name and '\\' not in name and ':' not in name,'canonical relative evidence path')
    p=PurePosixPath(name)
    require(not p.is_absolute() and str(p)==name and all(v not in ('','.','..') for v in name.split('/')),'no path traversal or alias')
    return name


def name(path):return c.rel(path) if Path(path).is_absolute() else canonical(str(path))


def read(path):return json.loads(c.fs(c.ROOT/canonical(path)).read_text(encoding='utf-8-sig'))


def sha(path):
    p=c.fs(c.ROOT/canonical(path));st=p.stat();key=(path,st.st_size,st.st_mtime_ns)
    if key not in _HASHES:
        h=hashlib.sha256()
        with p.open('rb') as stream:
            for block in iter(lambda:stream.read(1048576),b''):h.update(block)
        _HASHES[key]=h.hexdigest()
    return _HASHES[key]


def checked(path,digest):
    require(isinstance(digest,str) and len(digest)==64 and all(v in '0123456789abcdef' for v in digest),'explicit SHA256')
    require(sha(path)==digest,'opaque SHA mismatch '+path)


def receipt(path):
    value=read(path);require(value.get('passed') is True and isinstance(value.get('files'),dict),'positive immutable receipt '+path)
    for member,digest in value['files'].items():checked(member,digest)
    return value


def directly(parent,path,digest=None):
    canonical(path);require(path in parent['files'],'direct sealed member '+path)
    if digest is not None:require(parent['files'][path]==digest,'same direct member digest '+path)
    checked(path,parent['files'][path]);return path


def locate(parent,key,basename):
    entry=parent.get(key)
    if entry is not None:
        path=entry['path'] if isinstance(entry,dict) else entry
        directly(parent,path,entry.get('sha256') if isinstance(entry,dict) else None);return path
    found=[p for p in parent['files'] if PurePosixPath(p).name==basename]
    require(len(found)==1,'one direct sealed '+basename)
    return directly(parent,found[0])


def numerical(audit):
    require(audit.get('accepted') is True and audit.get('lambda_x')==.0025
        and audit.get('bias_regularized') is False and audit.get('local_dimensions')==0,
        'original tau0 linear risk, no extra local branch or bias penalty')
    for key,maximum,inclusive in [('max_gradient',1e-5,True),('objective_replay_error',1e-10,False),('gradient_replay_error',1e-10,False)]:
        v=audit.get(key);require(isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v) and v>=0
            and (v<=maximum if inclusive else v<maximum),'unchanged numerical gate '+key)


def endpoint(entry,cfg,contract_sha):
    sid,arm=entry.get('scope_id'),entry.get('arm');require(sid in cfg['pilot_ids'] and arm in ARMS and entry.get('accepted') is True,
        'accepted registered pilot scientific identity')
    for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:checked(entry[pk],entry[hk])
    md=read(entry['metadata_path']);done=receipt(entry['complete_path'])
    require(md.get('passed') is True and md.get('accepted') is True and md.get('scope_id')==sid and md.get('arm')==arm
        and md.get('risk_fingerprint')==entry['risk_fingerprint'] and md.get('sha256')==entry['sha256']
        and md.get('parameter_path')==entry['path'],'sidecar scientific identity and parameter bytes')
    require(done.get('scope_id')==sid and done.get('arm')==arm and done.get('risk_fingerprint')==entry['risk_fingerprint']
        and done.get('contract_sha256')==md.get('contract_sha256')==contract_sha,'same immutable pilot objective contract')
    for pk,hk in [('path','sha256'),('metadata_path','metadata_sha256')]:directly(done,entry[pk],entry[hk])
    require(md.get('t')==4. and md.get('tau')==0 and md.get('lambda_x')==.0025 and md.get('bias_regularized') is False,
        'fixed original L-P regularization and no MUR/KL')
    rows=336 if arm=='S' else 480 if arm=='Raw' else 1488
    require(md.get('rows')==rows and entry['risk_audit'].get('row_count')==rows,'unaltered source risk row count')
    numerical(entry['risk_audit']);require(md.get('risk_audit')==entry['risk_audit'],'same registry and sidecar audit')
    require(abs(float(md['expected_objective'])-float(entry['risk_audit']['objective']))<1e-10,'original objective replay')
    for k in ('new_fit','reused','new_baseline_fit'):require(md.get(k)==entry.get(k),'fit/reuse provenance '+k)
    require(bool(md['new_fit'])!=bool(md['reused']),'one unambiguous fit/reuse status')
    for key in ('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads'):
        require(md.get(key)==0,'explicit zero endpoint forbidden read '+key)
    if arm in NEW:require(md['new_fit'] is True and md['new_baseline_fit'] is False,'new kernel scientific candidate, no historical shortcut')
    if arm=='Raw':require(md['new_fit'] is True and md['new_baseline_fit'] is True and md.get('origin') is None,
        'Raw missing old reference is explicitly new fixed baseline, not fabricated reuse')
    if md['reused']:
        key={'S':'S','K00P':'K00-P','K00G':'K00-G'}.get(arm)
        require(key is not None,'only explicitly certified S/K00 references reused')
        ref=cfg['model_refs'][sid][key]
        require(ref['path']==entry['path'] and ref['sha256']==entry['sha256'],'exact authenticated historical parameter')
    return (sid,arm),md


def verify(complete=None):
    if complete is None:
        candidates=[c.OUT/'P0-P2-complete.json',c.OUT/'P0-P1-complete.json',c.OUT/'pilot/complete.json']
        found=[p for p in candidates if c.fs(p).exists()];require(len(found)==1,'one explicit pilot complete marker')
        complete=found[0]
    marker=name(complete);done=receipt(marker)
    require(done.get('execution_passed',True) is True,'the primary execution itself completed')
    supplemental_path=c.rel(c.OUT/'postrun-closeout/complete.json')
    supplemental=None
    if c.fs(c.ROOT/supplemental_path).exists():
        supplemental=receipt(supplemental_path)
        directly(supplemental,marker,sha(marker))
    invpath=locate(done,'inventory','inventory.json');contract_path=locate(done,'contract','contract.json')
    cfg,contract=read(invpath),read(contract_path);ch=done['files'][contract_path]
    numerical_parent=done if any(PurePosixPath(p).name=='numerical-source-identity.json' for p in done['files']) else supplemental
    require(numerical_parent is not None,'numerical identity directly bound by primary or explicit postrun supplement')
    numerical_source=read(locate(numerical_parent,'numerical_source','numerical-source-identity.json'))
    require(numerical_source.get('passed') is True and numerical_source.get('numerical_policy_changed') is False,
        'original accepted numerical source retained')
    require(set(numerical_source['files'])=={'convex_head.py','bounded_hessian.py','resource_runtime.py','monitor.py'},
        'exact inherited numerical/resource source set')
    for filename,desc in numerical_source['files'].items():checked(desc['source'],desc['sha256'])
    execution=read(locate(done,'execution','execution.json'))
    require(execution.get('passed') is True and execution==contract.get('source_snapshot'),'primary frozen code source identity')
    for filename,digest in execution['files'].items():
        checked(execution['snapshot']+'/'+filename,digest)
        if filename in numerical_source['files']:require(digest==numerical_source['files'][filename]['sha256'],
            'actual frozen numerical code is identical to accepted historical source')
    require(len(cfg.get('source_tasks',[]))==120 and len(cfg.get('pilot_ids',[]))==12
        and cfg.get('allowed_training_scope_ids')==cfg['pilot_ids'],'120 metadata tasks, exactly12 numerical pilot tasks')
    for record in (cfg,contract):
        for key in ('actual_H_allowed','source_query_pre_allowed','target_U_training_numeric_allowed','full_round_authorized'):
            require(record.get(key) is False,'closed pilot capability '+key)
    for sid in cfg['pilot_ids']:
        s=cfg['scope_registry'][sid];require(s['kind']==s['level']=='source' and s['outer']==0 and s['inner_index']==1,
            'fixed f0/i1 source pilot, no actual target/H scope')
    regpath=locate(done,'endpoint_registry','endpoint-registry.json');registry=read(regpath)
    require(registry.get('passed') is True,'accepted whole-pilot endpoint registry')
    entries=registry.get('endpoints',registry.get('models'))
    require(isinstance(entries,list) and len(entries)==108,'complete12×9=108 scientific endpoints')
    models={};metadata=[]
    for e in entries:
        k,md=endpoint(e,cfg,ch);require(k not in models,'no duplicate scope/arm');models[k]=e;metadata.append(md)
    require(set(models)=={(sid,arm) for sid in cfg['pilot_ids'] for arm in ARMS},'complete fixed nine-arm matrix')
    counts=Counter()
    for e in entries:
        counts['new_fits' if e['new_fit'] else 'reused_references']+=1
        if e['new_baseline_fit']:counts['new_baseline_fits']+=1
    require(counts['new_fits']==72 and counts['reused_references']==36 and counts['new_baseline_fits']==12,
        '60 new kernel fits +12 Raw baseline fits +36 exact reference replays')
    engineering=read(locate(done,'engineering','engineering-complete.json'))
    require(engineering.get('passed') is True,'positive synthetic and runtime acceptance')
    permissions=read(locate(done,'permissions','permissions.json'))
    require('passed' not in permissions or permissions['passed'] is True,
        'permission snapshot is raw counters, not a fabricated passed field')
    zero_keys=('H_reads','query_pre_reads','source_query_reads','target_U_training_numeric_reads')
    for key in zero_keys:require(permissions.get(key)==0,'explicit zero complete permission '+key)
    # Read a sealed audit snapshot only. Do not hash/read the live JSONL stream.
    logs=[p for p in done['files'] if p.endswith('.jsonl') and '/audit/' in p]
    if not logs and supplemental is not None:
        logs=[p for p in supplemental['files'] if p.endswith('.jsonl') and '/audit/' in p]
    require(len(logs)==1,'one directly sealed immutable access-log snapshot')
    events=[json.loads(line) for line in c.fs(c.ROOT/logs[0]).read_text(encoding='utf8').splitlines() if line]
    numeric=[e for e in events if e.get('numerical') is True]
    for e in numeric:
        require(e.get('scope_id') in cfg['pilot_ids'],'every real numerical access limited to12 pilot task ids')
        require(all(e.get(k,0)==0 for k in zero_keys),'no nonzero forbidden counter in raw event history')
        require(not any(v in str(e.get('path','')).lower() for v in ('/h-pre','/h-post','/h-label','/source-query','/target-u')),
            'no forbidden evaluation package path in numerical event')
    report=done.get('report')
    if isinstance(report,dict):report=report['path']
    if report is None:
        reports=[p for p in done['files'] if p.endswith('.md') and p.startswith('docs/kernel-transfer-analysis-kta1/')]
        require(len(reports)==1,'one sealed pilot report');report=reports[0]
    directly(done,report)
    require(not {'torch','numpy','pandas','pyarrow'}&set(sys.modules),'independent verifier imports no numerical backend')
    return dict(passed=True,complete=dict(path=marker,sha256=sha(marker)),report=report,metadata_only=True,
        supplemental_closeout=None if supplemental is None else dict(path=supplemental_path,sha256=sha(supplemental_path)),
        counts=dict(metadata_tasks=120,pilot_roles=12,arms=9,endpoints=108,**counts),
        source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        numerical_events=len(numeric),model_decodes=0,kernel_decodes=0,new_training=0,new_inference=0,new_scoring=0,
        original_numerical_gates_unchanged=True,Raw_baseline_new_fits_explicit=True,
        full_source_experiment_completed=False,calibration_diagnostic_completed_scope='see sealed pilot report; not implied all960',
        historical_results_stops_and_audit_gaps_preserved=True)


def closeout(complete=None,log_path=None):
    """After the worker exits, bind a stable copy of its existing access log.

    Primary receipts/counters/source snapshots are preserved byte-for-byte.
    This is a new metadata-only closeout interface, separately source-bound;
    it is not represented as part of the original frozen production program.
    """
    marker=name(complete or c.OUT/'P0-P2-complete.json');primary=receipt(marker)
    require(primary.get('execution_passed',True) is True,'only completed primary may close independently')
    old_sha=sha(marker);cfg=read(locate(primary,'inventory','inventory.json'))
    execution=read(locate(primary,'execution','execution.json'))
    identity_path=c.rel(c.OUT/'numerical-source-identity.json');identity=read(identity_path)
    require(identity.get('passed') is True and identity.get('numerical_policy_changed') is False,'accepted original numerical identity')
    for filename,d in identity['files'].items():
        require(execution['files'][filename]==d['sha256'],'identity matches original actual frozen numerical file')
        checked(d['source'],d['sha256']);checked(execution['snapshot']+'/'+filename,d['sha256'])
    if log_path is None:
        candidates=[]
        for path in sorted(c.fs(c.OUT/'logs').glob('*.jsonl')):
            records=[json.loads(line) for line in path.read_text(encoding='utf8').splitlines() if line]
            numeric=[r for r in records if r.get('numerical') is True]
            scopes={r.get('scope_id') for r in numeric}
            if set(cfg['pilot_ids'])<=scopes:candidates.append((len(numeric),c.rel(path)))
        require(candidates,'no existing access log covers every completed pilot task')
        candidates.sort(reverse=True);require(len(candidates)==1 or candidates[0][0]>candidates[1][0],
            'ambiguous completed-worker log; supply exact --log-path')
        log_path=candidates[0][1]
    log_path=name(log_path);require(log_path.startswith(c.rel(c.OUT/'logs')+'/') and log_path.endswith('.jsonl'),
        'snapshot only an existing own runtime log')
    path=c.fs(c.ROOT/log_path);before=sha(log_path);raw=path.read_bytes();after=sha(log_path)
    require(before==after==hashlib.sha256(raw).hexdigest(),'worker log must be stable after process completion')
    events=[json.loads(line) for line in raw.decode('utf8').splitlines() if line]
    require(events and any(e.get('operation')=='phase_end' for e in events),'existing worker execution events, not reconstructed audit')
    snapshot=c.OUT/'audit/sealed-access.jsonl'
    if c.fs(snapshot).exists():require(c.fs(snapshot).read_bytes()==raw,'immutable existing access snapshot')
    else:c.atomic(snapshot,raw)
    source=c.OUT/'postrun-closeout/source.json'
    record=dict(passed=True,version='KTA1-postrun-closeout-interface-v2',primary=dict(path=marker,sha256=old_sha),
        runtime_log=dict(path=log_path,sha256=before),snapshot=dict(path=c.rel(snapshot),sha256=sha(c.rel(snapshot))),
        existing_event_bytes_copied=True,historical_events_reconstructed=False,original_permission_snapshot_rewritten=False,
        original_frozen_source_sha256=execution['source_sha256'],
        closeout_verifier=dict(path=c.rel(Path(__file__).absolute()),sha256=sha(c.rel(Path(__file__).absolute()))),
        new_training=0,model_decodes=0,kernel_decodes=0,H_reads=0,query_pre_reads=0,source_query_reads=0,
        target_U_training_numeric_reads=0,historical_CMA1_access_audit_gap_preserved=True)
    c.immutable(source,record)
    c.seal(c.OUT/'postrun-closeout/complete.json',[c.ROOT/marker,snapshot,c.ROOT/identity_path,source,Path(__file__).absolute()],
        original_primary_preserved=True,metadata_only=True,new_training=0,new_inference=0,new_scoring=0)
    require(sha(marker)==old_sha,'primary complete receipt remains unchanged')
    return verify(marker)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--complete');parser.add_argument('--closeout',action='store_true')
    parser.add_argument('--log-path');args=parser.parse_args()
    try:print(json.dumps(closeout(args.complete,args.log_path) if args.closeout else verify(args.complete),ensure_ascii=False,allow_nan=False));raise SystemExit(0)
    except Exception as exc:print(json.dumps(dict(passed=False,error_type=type(exc).__name__,message=str(exc)),ensure_ascii=False));raise SystemExit(1)
