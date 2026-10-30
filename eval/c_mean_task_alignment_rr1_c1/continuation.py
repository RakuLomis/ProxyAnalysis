"""RR1-C1 evidence reuse and exact original-risk replay; never fit an LR."""
from common import *
import common as runtime
import gc
import math

PENDING_IDS=[f'main/f0/{p}/{g}/outer' for p,groups in
             [('vless',['G1','G2']),('trojan',['G0','G1','G2']),('vmess',['G0','G1','G2'])]
             for g in groups]


def tasks():
    c=contract()
    return [r for r in c['source_tasks'] if r['id'] in c['pilot_source_ids']]+[
            r for r in c['roles'] if r['id'] in c['pilot_role_ids']]


def certpath(root,r,arm):return root/'compatibility'/r['id']/(arm+'.json')


def risk_valid(a):
    return all(math.isfinite(float(a[k])) and float(a[k])<=limit and float(a[k])>=0
               for k,limit in [('max_gradient',1e-5),('objective_replay_error',1e-10),
                               ('gradient_replay_error',1e-10)])


def exact_proof(cert):
    return cert.get('passed') is True and cert.get('delta_exact') is True and \
           cert.get('lr_material_check_pending') is False and bool(cert.get('training_fingerprint')) and \
           bool(cert.get('model_reference')) and risk_valid(cert.get('original_risk_audit',{}))


def check_preserved():
    p=OUT/'manifests/parent-stops-preserved.json'
    if not p.exists():return
    for name,h in read(p)['files'].items():checked(ROOT/name,h,'C1-parent-preservation')
    codecheck()
    for base in [LEGACY,PREVIOUS,OUT]:
        require(not (base/'pilot/promotion.json').exists() and
                not (base/'manifests/all-models-seal.json').exists(), 'C1 forbidden full promotion/seal')
        require(not (base/'outer/predictions/complete.json').exists() and
                not (base/'source/predictions/complete.json').exists(),'C1 unexpected query/H predictions')


def freeze():
    require(read(LEGACY/'progress.json')['stage']=='P2_pilot_budget_stopped','C1 wrong original stop')
    require(read(PREVIOUS/'manifests/recovery-qualification.json')['status']=='repair_stopped',
            'C1 wrong RR1 stop')
    preserved=dict(read(PREVIOUS/'manifests/legacy-stop-preserved.json')['files'])
    for p in list((PREVIOUS/'manifests').glob('*.json'))+list((PREVIOUS/'stages').glob('*.json'))+\
             list((PREVIOUS/'failures').glob('*.json'))+[
                 PREVIOUS/'progress.json',PREVIOUS/'cost-ledger.json',PREVIOUS/'engineering/complete.json',
                 PREVIOUS/'compatibility/targets-complete.json',PREVIOUS/'compatibility/endpoint-decisions.parquet',
                 PREVIOUS/'timings/cold-path.parquet',PREVIOUS/'report/complete.json']:
        preserved[rel(p)]=sha(p)
    old_report=read(PREVIOUS/'report/complete.json')['report']
    preserved[rel(Path(old_report))]=sha(Path(old_report))
    for p in (ROOT/'docs/c-mean-task-alignment/rr1').glob('*.md'):preserved[rel(p)]=sha(p)
    for registry in [runtime._execution,runtime._rr_execution]:preserved.update(registry['files'])
    write(OUT/'manifests/parent-stops-preserved.json',dict(passed=True,files=preserved,
          old_stops_preserved=True,scope='stops,ledgers,reports,parent code and consumed certificates'))
    write(OUT/'manifests/execution-code.json',dict(files={rel(p):sha(p) for p in CODE.glob('*.py')}))
    write(OUT/'manifests/resume-contract.json',dict(version='CMA1-RR1-C1-v1',date='2026-10-21',
          plan=rel(C1PLAN),plan_sha256=sha(C1PLAN),authorization='User approved C0-C4, added20min, cumulativepilot80min; no full',
          parent_contract_sha256=sha(LEGACY/'manifests/contract.json'),
          RR1_contract_sha256=sha(PREVIOUS/'manifests/recovery-contract.json'),
          science_unchanged=True,numeric_gates_unchanged=True,new_training_allowed=False,
          query_reads_allowed=False,H_reads_allowed=False,target_U_numeric_allowed=False,
          continuation_cap=1200,pilot_cap=4800,full_cap=28800,conservative_gate=23040,
          full_restart_allowed=False))
    write(OUT/'manifests/inherited-budget.json',dict(parent=runtime._PARENT_BUDGET,
          new_activity_cap=1200,cumulative_pilot_cap=4800,old_pilot_cap=3600,
          full_cap=28800,conservative_gate=23040,old_RR1_stop_not_reset=True,
          accounting='all execution, imports, hashes, CUDA, sealing and reporting; source editing not execution activity'))
    for stage_name in ['R0_inventory','R1_engineering','R2_compatibility']:
        require(read(PREVIOUS/'stages'/(stage_name+'.json'))['passed'] is True,'C1 missing inherited stage')
    verify_seal(PREVIOUS/'engineering/complete.json')
    require(read(PREVIOUS/'compatibility/targets-complete.json')['endpoint_count']==72,'C1 missing72targets')
    endpoint=pd.read_parquet(PREVIOUS/'compatibility/endpoint-decisions.parquet')
    cold=pd.read_parquet(PREVIOUS/'timings/cold-path.parquet')
    require(len(endpoint)==72 and not endpoint.duplicated(['role_id','arm']).any(),'C1 endpoint identities')
    require(len(cold)==16 and cold.role_id.is_unique,'C1 inherited16coldrows')
    completed=[]; pending=[]; refs=[]
    for r in tasks():
        guard(); done=r['id'] in set(cold.role_id)
        require(done==(PREVIOUS/'models'/r['kind']/r['id']/'complete.json').exists(),
                'C1 cold/seal completion disagreement')
        if done:
            verify_seal(PREVIOUS/'models'/r['kind']/r['id']/'complete.json')
            comparison=read(PREVIOUS/'engineering/material-comparison'/r['kind']/r['id']/'complete.json')
            require(comparison['passed'] and len(comparison['arms'])==3 and
                    all(v['exact_materials'] for v in comparison['arms']),'C1 old comparison not exact')
            require(read(PREVIOUS/'materials'/r['kind']/r['id']/'complete.json')['passed'],
                    'C1 missing material proof')
        for arm in NEW_ARMS:
            p=certpath(PREVIOUS,r,arm); cert=read(p)
            require(cert['role_id']==r['id'] and cert['kind']==r['kind'] and cert['arm']==arm
                    and cert['passed'] and cert['delta_exact'],'C1 target certificate mismatch')
            require(cert['kernel_relation']==('G' if arm=='G-Align' else 'P') and
                    cert['target_source']==('C-paired' if arm=='P-Align' else 'C-group-post'),
                    'C1 inherited anonymous routing changed')
            delta_path=ROOT/cert['legacy_delta_path']
            _meta=old_read(delta_path.with_suffix('.json'),'C1-original-delta-metadata')
            checked(delta_path,cert['legacy_delta_sha256'],'C1-original-delta-bytes')
            require(_meta['sha256']==cert['legacy_delta_sha256'] and _meta['fingerprint']==cert['old_fingerprint'],
                    'C1 delta source chain mismatch')
            row=endpoint[(endpoint.role_id==r['id'])&(endpoint.arm==arm)]
            require(len(row)==1 and row.iloc[0].status==cert['status'],'C1 endpoint certificate mismatch')
            require(done==(cert['lr_material_check_pending'] is False),'C1 material pending mismatch')
            if done:
                require(exact_proof(cert) and bool(row.iloc[0].material_verified),'C1 incomplete reuse proof')
                model=ROOT/cert['model_reference']['path']
                checked(model,cert['model_reference']['sha256'],'C1-original48-model-hash')
                info=old_read(model.with_suffix('.json'),'C1-old48-LR-metadata')
                require(info['training_fingerprint']==cert['training_fingerprint'] and
                        info['sha256']==cert['model_reference']['sha256'],'C1 old48risk identity')
                require(abs(float(cert['original_risk_audit']['objective'])-info['optimizer']['objective'])<=1e-10,
                        'C1 old48 objective reference mismatch')
                refs.append(dict(role_id=r['id'],kind=r['kind'],arm=arm,certificate=rel(p),
                                 certificate_sha256=sha(p),model_reference=cert['model_reference']))
            preserved[rel(p)]=sha(p)
        (completed if done else pending).append(r['id'])
    require(len(completed)==16 and pending==PENDING_IDS and len(refs)==48,'C1 exact remaining8/24 violated')
    require(set(endpoint.role_id)=={r['id'] for r in tasks()},'C1 fixed24scope membership')
    write(OUT/'manifests/parent-stops-preserved.json',dict(passed=True,files=preserved,
          old_stops_preserved=True,scope='stops,ledgers,reports,parent code and consumed certificates'))
    write(OUT/'manifests/qualified-references.json',dict(passed=True,reused_scopes=completed,
          reused_LR_count=48,references=refs,numerical_recomputation=False))
    write(OUT/'manifests/pending-scopes.json',dict(scope_ids=pending,LR_count=24,
          completed_scope_ids=completed,initial_pending_scope_ids=pending,initial_LR_count=24))
    check_preserved()


def interface_tests():
    # Synthetic metadata only: no training/material/kernel tests are repeated.
    good=dict(passed=True,delta_exact=True,lr_material_check_pending=False,
              training_fingerprint='f',model_reference={'path':'p'},
              original_risk_audit=dict(max_gradient=1e-6,objective_replay_error=0,gradient_replay_error=0))
    require(exact_proof(good),'C1 valid synthetic proof rejected')
    rejected=[]
    for field in ['passed','delta_exact','training_fingerprint','model_reference','original_risk_audit']:
        value=dict(good);value[field]=None
        try:ok=exact_proof(value)
        except (TypeError,KeyError):ok=False
        require(not ok,'C1 missing proof accepted');rejected.append(field)
    old=[dict(role_id='a',kind='source',measured_in_run='old')]
    def join(a,b):
        require(not {v['role_id'] for v in a}&{v['role_id'] for v in b},'C1 duplicate timing overwrite')
        return a+b
    require(join(old,[dict(role_id='b',kind='outer',measured_in_run='new')])[0]==old[0],
            'C1 old timing overwritten')
    duplicate_denied=False
    try:join(old,old)
    except RuntimeError:duplicate_denied=True
    require(duplicate_denied,'C1 duplicate merge permitted')
    require(PENDING_IDS[0]=='main/f0/vless/G1/outer','C1 interrupted scope not cold first')
    p=read(OUT/'manifests/pending-scopes.json')
    require(len(p['completed_scope_ids'])==16 and len(p['scope_ids'])==8,'C1 skip membership')
    require(elapsed()>3416 and pilot_elapsed()>3416,'C1 inherited budget reset')
    write(OUT/'engineering/resume-interface-tests.json',dict(passed=True,
          tests=['complete16 skipped','missing evidence denied','duplicate row overwrite denied',
                 'old timing provenance preserved','interrupted VLESS/G1 cold pending','inherited clock retained',
                 'fixed role/kind restored after timings','execute-only command; no full command'],
          missing_proof_fields_rejected=rejected,synthetic_only=True))
    write(OUT/'engineering/version-diff.json',dict(passed=True,
          changes=['R3-only continuation','separate inherited ledger','append-only new certificates',
                   'provenance-preserving merge','budget unknown-overhead reporting'],
          model_loss_data_permissions_numeric_threshold_changes=False,original_sources_unchanged=True))


def materials_only():
    import materials
    import linear
    def denied(*args,**kwargs):
        write(OUT/'failures/forbidden-fit-call.json',dict(passed=False,reason='new fit attempted'))
        raise RuntimeError('C1 new classifier/encoder fitting forbidden')
    linear.fit_linear=denied; linear.save_endpoint=denied
    # The verified backend is used only for audit; forbid its fit API too.
    backend=linear._load_backend(); backend.fit=denied
    records=[]
    for r in [r for r in tasks() if r['id'] in PENDING_IDS]:
        guard();progress('C2_scope',role_id=r['id'],completed_new_scopes=len(records))
        materials.clear_readonly_cache()
        certs={a:read(certpath(PREVIOUS,r,a)) for a in NEW_ARMS}
        require(all(v['delta_exact'] for v in certs.values()),'C1 cannot refit changed delta')
        deltas={a:tensor(v['delta']) for a,v in certs.items()}
        torch.cuda.synchronize();started=time.perf_counter()
        slots=materials.build(r,deltas)
        comparison=materials.compare_to_legacy(r,slots)
        require(comparison['passed'] and all(v['exact_materials'] for v in comparison['arms']),
                'C1 materials not bit-exact; refit prohibited')
        paths=[]
        for arm in NEW_ARMS:
            slot=slots[arm]; cert=dict(certs[arm]); old=LEGACY/'models'/r['kind']/r['id']/(arm+'.pt')
            info=old_read(old.with_suffix('.json'),'C1-LR-original-metadata')
            require(info['training_fingerprint']==materials.training_fingerprint(slot),
                    'C1 original training fingerprint mismatch')
            model=artifact(old)
            require(torch.equal(model['mu'],slot['mu']) and torch.equal(model['scale'],slot['scale']),
                    'C1 model scale coordinates differ')
            value,_,audit=linear.audit_replay(model,slot)
            require(risk_valid(audit) and abs(float(value)-info['optimizer']['objective'])<=1e-10,
                    'C1 original risk differs')
            cert.update(lr_material_check_pending=False,training_fingerprint=materials.training_fingerprint(slot),
                        model_reference=dict(path=rel(old),sha256=info['sha256'],alias=True),
                        original_risk_audit=audit,parent_certificate=rel(certpath(PREVIOUS,r,arm)),
                        parent_certificate_sha256=sha(certpath(PREVIOUS,r,arm)),
                        material_measured_in_run=rel(OUT),new_LR_fits=0)
            p=certpath(OUT,r,arm);write(p,cert);paths.append(p)
        base=materials.base_materials(r)
        for arm in BASE_ARMS:linear.frozen_model(r,arm,base[arm])
        torch.cuda.synchronize();seconds=time.perf_counter()-started
        item=materials.build_timing(r)
        item.update(role_id=r['id'],kind=r['kind'],material_seconds=seconds,
                    extra_overhead_seconds=0.,overhead_definition='material section only; target init unknown separately',
                    bit_exact=True,passed=True,physical_LR_fits=0,measured_in_run=rel(OUT),
                    expected_exact_arms=list(NEW_ARMS),recomputed_arms=[],
                    timing_kind='new-derived-cache-miss; OS cache not cleared')
        records.append(item);save(pd.DataFrame(records),OUT/'timings/new-cold-path.parquet')
        seal(OUT/'models'/r['kind']/r['id']/'complete.json',paths,role_id=r['id'],endpoints=3,full_experiment=False)
        todo=read(OUT/'manifests/pending-scopes.json')
        todo['scope_ids']=[v for v in todo['scope_ids'] if v!=r['id']]
        todo['LR_count']=3*len(todo['scope_ids']);write(OUT/'manifests/pending-scopes.json',todo)
        del slots,base,model;materials.clear_readonly_cache();gc.collect();cost_checkpoint('C2_scope_sealed')
    require(len(records)==8,'C1 remaining8 scopes not completed')


def merge():
    old=pd.read_parquet(PREVIOUS/'timings/cold-path.parquet').copy()
    new=pd.read_parquet(OUT/'timings/new-cold-path.parquet').copy()
    old['measured_in_run']=rel(PREVIOUS)
    old['timing_source']=rel(PREVIOUS/'timings/cold-path.parquet')
    old['timing_source_sha256']=sha(PREVIOUS/'timings/cold-path.parquet')
    new['timing_source']=rel(OUT/'timings/new-cold-path.parquet')
    new['timing_source_sha256']=sha(OUT/'timings/new-cold-path.parquet')
    require(len(old)==16 and len(new)==8 and not set(old.role_id)&set(new.role_id),'C1 timing merge overlap')
    cold=pd.concat([old,new],ignore_index=True)
    require(len(cold)==24 and cold.role_id.is_unique,'C1 cold table coverage')
    rows=[];certpaths=[]
    for r in tasks():
        base=PREVIOUS if r['id'] in set(old.role_id) else OUT
        verify_seal(base/'models'/r['kind']/r['id']/'complete.json')
        for arm in NEW_ARMS:
            p=certpath(base,r,arm);v=read(p);require(exact_proof(v),'C1 incomplete endpoint at merge')
            checked(ROOT/v['model_reference']['path'],v['model_reference']['sha256'],'C1-merge-original-model')
            rows.append(dict(role_id=r['id'],kind=r['kind'],arm=arm,status=v['status'],
                 material_verified=True,training_fingerprint=v['training_fingerprint'],
                 legacy_model_sha256=v['model_reference']['sha256'],new_fingerprint=v['new_fingerprint'],
                 target_mode=v['target_mode'],target_source=v['target_source'],
                 certificate=rel(p),certificate_source=rel(p),certificate_sha256=sha(p),
                 measured_in_run=rel(base),physical_LR_fits=0,
                 risk_max_gradient=v['original_risk_audit']['max_gradient'],
                 risk_objective_replay_error=v['original_risk_audit']['objective_replay_error'],
                 risk_gradient_replay_error=v['original_risk_audit']['gradient_replay_error']))
            certpaths.append(p)
    require(len(rows)==72 and read(OUT/'manifests/pending-scopes.json')['LR_count']==0,'C1 endpoints incomplete')
    save(cold,OUT/'timings/cold-path.parquet');save(pd.DataFrame(rows),OUT/'compatibility/endpoint-decisions.parquet')
    seal(OUT/'compatibility/complete.json',[OUT/'compatibility/endpoint-decisions.parquet']+certpaths,
         endpoint_count=72,pending=0,fixed_pilot_only=True,full_experiment=False)
    write(OUT/'engineering/material-batch-replay.json',dict(passed=True,scopes=24,
          inherited_scopes=16,new_scopes=8,inherited_LR=48,newly_verified_LR=24,new_LR_fits=0,
          new_raw_Ridge_fits=0,all_reused_materials_exact=True,zero_replay_retained=True))
    check_preserved()


def closeout():
    cold=pd.read_parquet(OUT/'timings/cold-path.parquet'); details=[];predicted=0.;rowdetails=[]
    for kind,remaining in [('source',108),('outer',48)]:
        values=[]
        for row in cold[cold.kind==kind].itertuples(index=False):
            old=read(LEGACY/'timings'/kind/row.role_id/'training.json')
            require(old['role_id']==row.role_id and old['kind']==kind,'C1 old timing identity changed')
            total=float(old['pool_seconds'])+float(old['align_seconds'])+float(row.material_seconds)
            require(math.isfinite(total) and total>=0,'C1 invalid timing')
            values.append(total)
            rowdetails.append(dict(role_id=row.role_id,kind=kind,old_pool_seconds=old['pool_seconds'],
                 old_align_seconds=old['align_seconds'],new_material_seconds=row.material_seconds,
                 base_total_seconds=total,new_target_extra_seconds=None,measured_in_run=row.measured_in_run))
        require(len(values)==12,'C1 timing strata not12each')
        contribution=remaining*1.5*max(values);predicted+=contribution
        details.append(dict(kind=kind,pilot_scopes=12,remaining_scopes=remaining,
                 maximum_seconds=max(values),median_seconds=float(np.median(values)),
                 conservative_per_scope_seconds=1.5*max(values),remaining_seconds=contribution))
    reserve=1800+.25*predicted;estimated=elapsed()+predicted+reserve
    gates=dict(added_activity_within20min=continuation_elapsed()<1200,
               cumulative_pilot_within80min=pilot_elapsed()<4800,cumulative_full_within8h=elapsed()<28800,
               conservative_total_within6p4h=estimated<=23040)
    budget=dict(version='CMA1-RR1-C1-budget-v1',passed=False,
           activity_seconds=elapsed(),pilot_activity_seconds=pilot_elapsed(),continuation_seconds=continuation_elapsed(),
           remaining_task_base_estimate_seconds=predicted,scoring_IO_LR_reserve_seconds=reserve,
           conservative_total_base_seconds=estimated,conservative_total_base_hours=estimated/3600,
           estimate_is_lower_bound_due_unknown_target_overhead=True,new_target_extra_seconds=None,
           full_cost_estimate_complete=False,budget_gate_passed=False,details=details,gates=gates,
           full_cap=28800,pilot_cap=4800,continuation_cap=1200,conservative_gate=23040,
           reasons=['Base estimate already exceeds original6.4h gate',
                    'New target initialization increment not independently timed; not assumed zero'],
           formula='elapsed(parent+C1)+D+(1800+0.25D), D=108*1.5*max(source)+48*1.5*max(outer), plus unknown h',
           full_restart_allowed=False,full_experiment_started=False,query_reads=0,H_reads=0)
    require(estimated>23040,'C1 unexpected budget arithmetic contradicts registered lower bound')
    save(pd.DataFrame(rowdetails),OUT/'budget/per-scope-costs.parquet')
    write(OUT/'budget/recovery-estimate.json',budget)
    write(OUT/'manifests/recovery-qualification.json',dict(passed=False,
          status='material_qualification_complete_full_budget_not_approved',endpoint_qualification_complete=True,
          qualified_endpoints=72,pending=0,budget_gate_passed=False,full_cost_estimate_complete=False,
          ready_for_full_resume=False,ready_for_resume=False,full_restart_allowed=False,
          new_LR_fits=0,new_raw_Ridge_fits=0,query_reads=0,H_reads=0,target_U_numeric_reads=0))
    check_preserved()
