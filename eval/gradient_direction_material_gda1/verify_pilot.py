"""Independent metadata/SHA closeout; no Torch or feature/model decoding."""
from __future__ import annotations
import datetime as dt
import json
from pathlib import Path
import common as c

def own(name):
    path=Path(name)
    c.require(not path.is_absolute() and '..' not in path.parts,'canonical diagnostic output path')
    target=(c.ROOT/path).absolute()
    c.require(target.is_relative_to(c.OUT) or target.is_relative_to(c.DOC),'own closeout namespace')
    return target

def receipt(path):
    record=c.read(path);c.require(record.get('passed') is True,'accepted receipt')
    for name,h in record['files'].items():c.checked(c.ROOT/name,h,'independent own sealed member')
    return record

def execute():
    clock=c.Clock();c.initialize(clock);clock.closing=True
    try:
        with clock.phase('independent-P0-P2-metadata-seal-readback'):
            root=receipt(c.OUT/'P0-P2-complete.json')
            c.require(root.get('full_authorized') is False and root.get('query_reads')==root.get('H_reads')==0,'engineering-only completion')
            cfg=c.read(c.OUT/'inventory.json');contract=c.read(c.OUT/'contract.json')
            c.require(c.sha(c.OUT/'inventory.json')==contract['inventory_sha256'],'inventory binding')
            allowed=set(cfg['pilot_ids']);c.require(len(allowed)==24 and all(s['level']=='source' for s in cfg['scopes']),'closed source pilot registration')
            registry=c.read(c.OUT/'P2-endpoint-registry.json')['endpoints'];qual=c.read(c.OUT/'P2-acceptance.json')
            c.require(len(registry)==264 and len({(r['scope_id'],r['arm']) for r in registry})==264,'264 exact physical candidate definitions')
            expected={'uniform'}|{f+'-psi'+str(p) for f in ('CE','GP','GG','XI','GS') for p in (-1,1)}
            counts={};new=0;aliases=0;scope_verified=set();maximum=dict(original_gradient=0.,objective_replay=0.,gradient_replay=0.)
            for entry in registry:
                c.guard();sid=entry['scope_id'];arm=entry['arm']
                c.require(sid in allowed and entry['accepted'] is True and entry['level']=='source','accepted registered source endpoint')
                counts.setdefault(sid,set()).add(arm)
                if sid not in scope_verified:
                    sr=receipt(c.OUT/'scopes'/sid/'complete.json')
                    c.require(sr['scope_id']==sid and sr['query_reads']==0 and sr['source_only'] is True,'source scope complete')
                    scope_verified.add(sid)
                er=receipt(own(entry['complete_path']))
                c.require(er['scope_id']==sid and er['arm']==arm and er['risk_fingerprint']==entry['risk_fingerprint'] and er['contract_sha256']==c.sha(c.OUT/'contract.json'),'own endpoint risk and contract binding')
                side=own(entry['metadata_path']);meta=c.auth_json(side,entry['metadata_sha256'],'own endpoint metadata')
                c.require(meta['scope_id']==sid and meta['arm']==arm and meta['risk_fingerprint']==entry['risk_fingerprint'] and meta['sha256']==entry['sha256'],'parameter and ordered risk metadata')
                c.require(er['files'].get(entry['path'])==entry['sha256'] and meta['parameter_path']==entry['path'],'parameter directly bound by accepted endpoint')
                c.require(meta['training_rows']==1488 and meta['tau']==0 and meta['lambda_x']==.0025 and meta['bias_regularized'] is False,'unchanged model objective')
                if not meta['exact_historical_alias']:c.require((c.ROOT/entry['path']).absolute().is_relative_to(c.OUT),'new parameter confined to own output')
                else:c.require(cfg['fixed'].get(entry['path'])==entry['sha256'],'alias uses certified original source parameter')
                for audit in (entry['risk_audit'],meta['risk_audit']):
                    c.require(audit['accepted'] and audit['max_gradient']<=1e-5 and audit['objective_replay_error']<1e-10 and audit['gradient_replay_error']<1e-10,'unchanged original numerical acceptance')
                    maximum['original_gradient']=max(maximum['original_gradient'],audit['max_gradient']);maximum['objective_replay']=max(maximum['objective_replay'],audit['objective_replay_error']);maximum['gradient_replay']=max(maximum['gradient_replay'],audit['gradient_replay_error'])
                c.require(meta['optimizer']['accepted'] and abs(meta['optimizer']['objective']-meta['risk_audit']['objective'])<1e-10,'accepted final optimization and original objective')
                new+=int(entry['new_fit']);aliases+=int(entry['exact_historical_alias'])
            c.require(set(counts)==allowed and all(v==expected for v in counts.values()),'all 24 fixed scopes x11 candidate definitions')
            c.require(new<=192 and new==qual['new_fits'] and aliases+new==264,'actual fits and logical aliases distinct')
            access=[]
            for path in sorted((c.OUT/'logs').glob('*.jsonl')):
                if path.name==clock.session+'.jsonl':continue
                for line in c.fs(path).read_text(encoding='utf-8').splitlines():
                    value=json.loads(line)
                    if value.get('numerical') is True:
                        c.require(value.get('data_scope') in ('legal-training','model-parameters') and value.get('scope_id') in allowed,'numerical decoder source capability')
                        access.append(dict(path=value.get('path'),scope_id=value['scope_id'],data_scope=value['data_scope']))
            c.require(access,'actual legal numerical reads audited')
            accepted=dict(passed=True,independent_process=True,source_only=True,model_tensor_loads_by_verifier=0,query_reads=0,H_reads=0,scopes=24,physical_candidate_definitions=264,new_LR_fits=new,certified_aliases=aliases,max_errors=maximum,numerical_decode_events=len(access),all_numeric_reads_registered_training_or_source_model=True,original_completion_sha256=c.sha(c.OUT/'P0-P2-complete.json'),activity_seconds_including_closeout=clock.activity(),hard_seconds=3600,full_authorized=False,source_code_sha256=c.sha(Path(__file__)),implementation_manual_metadata_log_gap_disclosed=True)
            c.immutable(c.OUT/'independent-closeout.json',accepted)
            original_report=c.DOC/'P0-P2-engineering-cuda-timing-report.md'
            report= c.DOC/'P0-P2-engineering-cuda-timing-report-verified.md'
            text=c.fs(original_report).read_text(encoding='utf-8')
            text+='\n## 11. 独立封存读回验收\n\n独立进程只读元数据与封存字节，未加载模型张量、训练特征或query。已核验24作用域、264个候选定义、实际新拟合与精确别名、原风险及数值门、全部直接文件SHA与源码交接。完整源内实验仍待预算确认。\n\n```json\n'+json.dumps(c.clean(accepted),ensure_ascii=False,sort_keys=True,indent=2)+'\n```\n'
            c.atomic(report,text.encode('utf-8'))
        clock.checkpoint('verified-pilot-complete')
        c.event(operation='independent_pilot_closeout_complete',H_reads=0,query_reads=0,new_fits=0)
        files=[c.OUT/'independent-closeout.json',c.OUT/'P0-P2-complete.json',Path(__file__),report,c.OUT/'logs'/(clock.session+'.jsonl')]
        c.seal(c.OUT/'verified-closeout-complete.json',files,status='pilot_complete_full_confirmation_required',full_authorized=False,activity_seconds=clock.activity())
        print(c.data_bytes(dict(accepted,report=c.rel(report))).decode(),flush=True);return 0
    except BaseException as exc:
        import traceback
        error=dict(error_type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc(),activity_seconds=clock.activity(),original_pilot_preserved=True)
        c.write(c.OUT/'stops'/('independent-'+clock.session+'.json'),error);print(c.data_bytes(error).decode(),flush=True);return 1

if __name__=='__main__':raise SystemExit(execute())
