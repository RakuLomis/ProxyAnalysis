"""Metadata registration rooted in the accepted PCV1 complete scientific chain."""
from common import *
import common

PCV_REPORT_SHA='e6402a491a49f1bf2809406bbef9190bdda9cbfc274956bd1d1506c777a16937'
PCV_CONTRACT_SHA='77d88ef828560fd0577b5e57120441f7b241cbba8072bcf18fe73842d991ea93'
PCV_SOURCE_SHA='ffe117dc9da6932330ec76c821bc0e564473ba393a8d7f23e327a5d51d6bbc6c'

def register():
    path=OUT/'manifests/contract.json'
    if path.with_name('seal.json').exists():return contract()
    require(not path.exists(),'Unsealed PAD contract needs explicit inspection')
    comp=read(PCV/'full/completion.json')
    require(comp['passed'] and comp['roles']==60 and comp['logical_endpoints']==720,'Completed PCV scientific producer')
    rp=ROOT/comp['report_receipt'];checked(rp,PCV_REPORT_SHA,'Previously observed PCV completion report anchor');report=read(rp)
    require(comp['report_receipt_sha256']==PCV_REPORT_SHA and report['full_experiment_complete'],'Complete anchored PCV report')
    fullp=PCV/'manifests/full-recovery-contract.json';checked(fullp,PCV_CONTRACT_SHA,'Previously certified PCV full contract')
    full=read(fullp);pp=ROOT/full['inherited_contract']['path'];checked(pp,full['inherited_contract']['sha256'],'Certified PCV pilot contract')
    base=read(pp);fixed=dict(base['fixed']);inventory=[]
    def add(p,expected,why,verify=False):
        key=rel(p);require(expected,'Existing authority required '+key)
        require(key not in fixed or fixed[key]==expected,'Conflicting producer '+key)
        if verify:checked(p,expected,why)
        fixed[key]=expected;inventory.append(dict(path=key,sha256=expected,authority=why,payload_verified=verify))
    def marker(p,expected,why):
        add(p,expected,why,True);m=read(p);require(m['passed'],'Unaccepted producer')
        for k,v in m.get('files',{}).items():add(ROOT/k,v,rel(p),Path(k).suffix=='.json')
        return m
    add(rp,PCV_REPORT_SHA,'Observed PCV report completion',True)
    add(fullp,PCV_CONTRACT_SHA,'Observed PCV full authorization',True)
    add(pp,full['inherited_contract']['sha256'],'PCV full contract binds pilot contract',True)
    for name in ['models','diagnostics','frozen-heads']:
        p=PCV/'full'/(name+'-complete.json')
        expected=report['aggregate_inputs'][rel(p)]
        marker(p,expected,'PCV complete report scientific input')
    models=read(PCV/'full/models-complete.json');diag=read(PCV/'full/diagnostics-complete.json')
    mgpath=MGD/'manifests/contract.json'
    add(mgpath,fixed[rel(mgpath)],'PCV inherited authenticated MGD contract',True);mg=read(mgpath)
    gbpath=GBD/'manifests/contract.json'
    add(gbpath,mg['fixed'][rel(gbpath)],'MGD authenticated GBD contract',True);gb=read(gbpath)
    require(gb['roles']==base['roles'],'Authenticated upstream material role identity')
    src=ROOT/comp['source_manifest'];checked(src,comp['source_manifest_sha256'],'Executing PCV source manifest')
    require(comp['source_manifest_sha256']==PCV_SOURCE_SHA,'Observed PCV executing source')
    for k,v in read(src)['source_files'].items():add(ROOT/k,v,'Certified PCV scientific source',True)
    reuse={};diagnostic={};probes={};member_paths={}
    old_alias={'PP':'PP',**{f'ID-{h}':f'PC-{h}' for h in HEAD_KINDS},'RR':'RR','S':'S','L-P':'L-P'}
    registry={(e['role_id'],e['arm']):e for e in models['endpoint_registry']}
    for idx,r in enumerate(base['roles'],1):
        guard();rid=r['id'];reuse[rid]={};diagnostic[rid]={};probes[rid]={}
        for arm,old in old_alias.items():
            entry=dict(registry[(rid,old)]);p=ROOT/entry['path'];side=ROOT/entry['metadata']
            add(p,entry['sha256'],'PCV complete endpoint registry',False)
            add(side,models['files'][rel(side)],'PCV complete endpoint metadata',True)
            m=read(side);op=m['optimizer']
            require(m['role_id']==rid and m['sha256']==entry['sha256'] and op['accepted'] and
                op['max_gradient']<=1e-5 and op['objective_replay_error']<1e-10 and op['gradient_replay_error']<1e-10,
                'Qualified original endpoint risk')
            entry.update(old_arm=old,arm=arm);reuse[rid][arm]=entry
        candidates=[k for k in gb['fixed'] if k.endswith('/'+rid+'/P-members.parquet')]
        require(len(candidates)==1,'Exactly one certified PP member metadata source')
        member=ROOT/candidates[0];mp=member.parent/'complete.json'
        mm=marker(mp,gb['fixed'][rel(mp)],'GBD authenticated MPD material producer')
        require(mm['role_id']==rid and mm['files'][rel(member)]==gb['fixed'][rel(member)],'Upstream PP member payload bound')
        member_paths[rid]=candidates[0]
        for s in base['scope_dag'][rid]['heads']:
            if s['kind']=='final':continue
            directory=PCV/'diagnostics'/rid/(s['kind']+'-'+hashlib.sha256(s['id'].encode()).hexdigest()[:20])
            cm=directory/'complete.json';receipt=marker(cm,diag['files'][rel(cm)],'PCV full diagnostic barrier')
            require(receipt['role_id']==rid and receipt['scope_id']==s['id'],'Exact registered diagnostic scope')
            pm=directory/'predictions-complete.json';require(rel(pm) in fixed,'Diagnostic predictions producer is bound')
            marker(pm,fixed[rel(pm)],'PCV diagnostic prediction-before-truth barrier')
            diagnostic[rid][s['id']]=dict(directory=rel(directory),complete_path=rel(cm),
                prediction_path=rel(directory/'predictions.pt'),prediction_metadata=rel(directory/'predictions.json'),
                prediction_complete_path=rel(pm),vectors_path=rel(directory/'parent-error-vectors.parquet'))
            if s['kind']=='content':
                pdirectory=MGD/'source-diagnostics'/rid/('fold-'+str(s['index']));pc=pdirectory/'complete.json'
                require(rel(pc) in fixed,'Historical probe scope is producer-authenticated')
                marker(pc,fixed[rel(pc)],'Original MGD probe scope')
                probes[rid][s['id']]=dict(model_path=rel(pdirectory/'probe.pt'),metadata=rel(pdirectory/'probe.json'),
                    replay_path=rel(pdirectory/'probe-replay.json'),complete_path=rel(pc))
        if idx%10==0:progress('P0_inventory',completed=idx,total=60)
    require(sum(map(len,reuse.values()))==420 and sum(map(len,diagnostic.values()))==480 and
        sum(map(len,probes.values()))==240,'Complete PAD assets inventory')
    pilot_ids=[f'main/f0/{p}/{g}/outer' for p,g in zip(PROTOCOLS,['G0','G1','G2','G0'])]
    cfg=dict(base);cfg.update(experiment='PAD1',version='PAD1-pilot-v1',plan_sha256=sha(PLAN),
        authorization='User approved PAD plan P0/P1; independent one-hour pilot; full budget awaits measured recommendation',
        fixed=fixed,arms=ARMS,new_arms=NEW_ARMS,old_arms=OLD_ARMS,primary_family=PRIMARY,
        reuse_endpoints=reuse,pcv_diagnostics=diagnostic,probe_assets=probes,member_paths=member_paths,
        pilot_role_ids=pilot_ids,pilot_new_LR=36,pilot_diagnostic_scopes=8,
        pilot_activity_seconds=3600.,closeout_reserve_seconds=150.,full_authorized=False,full_activity_seconds=None,
        H_reads_allowed=False,H_pre_allowed=False,target_U_training_allowed=False,
        full_new_classifiers=2160,reused_classifiers=420,formal_endpoints=2580,formal_prediction_rows=61920,
        diagnostic_baseline='unshifted_M8',scope_PP_shift_available=False,PP_absolute_missing='NA_no_scope_PP_shift',
        alpha=1.,M=8,REP_shifts=[1,2,3],MIX_seeds=list(range(2026102701,2026102709)),
        no_new_kernel=True,no_new_M8_generation=True,no_new_Ridge_head=True,new_probes_expected=0,
        old_results_preserved=True,old_stops_preserved=True,source_handoff_gap_retained=True,
        source_manifest=rel(common.SOURCE_MANIFEST),source_manifest_sha256=sha(common.SOURCE_MANIFEST))
    write(OUT/'manifests/inventory.json',dict(passed=True,metadata_only=True,files=inventory,
        reused_endpoints=420,diagnostic_scopes=480,probe_scopes=240,H_reads=0))
    write(path,cfg);write(path.with_name('seal.json'),dict(passed=True,sha256=sha(path)))
    return contract()
