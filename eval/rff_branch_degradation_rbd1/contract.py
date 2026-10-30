"""Metadata-only RBD1 producer inventory; all H capabilities absent in pilot."""
from common import *
import common
ANCHOR='c68fc704caa18efc415a3060f9b03a5a1561cb326de73fcccb10cf5011e9500e'
PILOTS=['main/f0/shadowsocks/G0/outer','main/f0/vless/G0/outer','main/f0/trojan/G0/outer',
    'main/f0/vmess/G0/outer','main/f1/vless/G2/outer','main/f0/shadowsocks/G1/outer']

def register():
    guard();path=OUT/'contract.json'
    if fs(OUT/'contract-seal.json').exists():return common.contract()
    cp=PSD/'full/completion.json';checked(cp,ANCHOR,'RBD1 completed PSD1 anchor');done=read(cp)
    require(done['passed'] and done['physical_endpoints']==2460 and done['prediction_rows']==59040,'RBD1 completed parent')
    cfgp=PSD/'manifests/full-recovery-contract.json';checked(cfgp,done['full_contract_sha256'],'parent full contract');parent=read(cfgp)
    stats_path=ROOT/done['statistics_complete'];checked(stats_path,done['statistics_complete_sha256'],'parent sealed statistics metadata')
    score_path=PSD/'full/scoring-input-complete.json';checked(score_path,read(stats_path)['scoring_input_complete_sha256'],'parent score receipt metadata')
    pred_path=PSD/'full/predictions-complete.json';checked(pred_path,read(score_path)['predictions_complete_sha256'],'parent prediction receipt metadata')
    pred=read(pred_path);mp=PSD/'full/models-complete.json';checked(mp,pred['models_complete_sha256'],'parent model authority');m=sealed(mp)
    # This authenticates the label-free parent receipt metadata only, not its
    # actual H prediction payload or scoring derivative.
    fixed=dict(m['files']);fixed[rel(mp)]=sha(mp);fixed[rel(cp)]=ANCHOR;fixed[rel(cfgp)]=done['full_contract_sha256']
    training_manifest=ROOT/done['training_source_manifest'];checked(training_manifest,done['training_source_manifest_sha256'],'original training code')
    fixed[rel(training_manifest)]=sha(training_manifest)
    for p,d in read(training_manifest)['snapshot_files'].items():checked(ROOT/p,d,'original PSD1 executed source');fixed[p]=d
    backend='eval/role_asymmetric_transfer_v1/solver_v4.py'
    require(backend in parent['fixed'],'RBD1 pre-certified NR2 backend');fixed[backend]=digest(parent['fixed'][backend]);checked(ROOT/backend,fixed[backend],'local NR2 source')
    endpoints=[e for e in m['endpoint_registry'] if e['arm']!='L-P-OLD-LR']
    require(len(endpoints)==2400 and sum(e['arm'].endswith('-RFF') for e in endpoints)==1800,'RBD1 exact read-only matrix')
    roles=parent['roles'];byid={r['id']:r for r in roles};require(all(p in byid for p in PILOTS),'RBD1 fixed metadata-only pilot')
    for r in roles:
        for p in [PSD/'selection'/r['id']/'complete.json',PSD/'materials'/r['id']/'complete.json']:
            require(rel(p) in fixed,'RBD1 scope receipt inherited from global model closure')
    value=dict(experiment='RBD1',version='RBD1-pilot-v1',authorization='User approved RBD1 plan implementation; independent one-hour pilot only',
        plan=rel(PLAN),plan_sha256=sha(PLAN),parent_completion=rel(cp),parent_completion_sha256=ANCHOR,
        parent_models_complete=rel(mp),parent_models_complete_sha256=sha(mp),parent_contract=rel(cfgp),parent_contract_sha256=sha(cfgp),
        fixed=fixed,roles=roles,source_tasks=parent['source_tasks'],endpoints=endpoints,pilot_role_ids=PILOTS,frequency_seeds=list(SEEDS),kappas=list(KAPPAS),
        materials=MATERIALS,train_materials=TRAIN_MATERIALS,rules=list(RULES),pilot_scientific_fits=144,engineering_solve_replays_max=12,
        full_scientific_fits=1440,full_authorized=False,hard_seconds=3600.,reserve_seconds=120.,independent_budget=True,
        H_reads_allowed=False,H_pre_allowed=False,target_U_training_allowed=False,source_query_pre_allowed=False,
        E2_tolerance=1e-10,E2_is_new_dominance_screen=True,original_gradient_gate=1e-5,replay_tolerance=1e-10,
        full_statistical_family=8,full_bootstrap_draws=10000,full_bootstrap_seed=2026102801,
        parent_PSD1_results_unchanged=True,old_stops_preserved=True)
    write(path,value);write(OUT/'contract-seal.json',dict(passed=True,sha256=sha(path),H_reads=0,target_U_training_reads=0))
    rows=[]
    for e in endpoints:rows.append({k:e.get(k) for k in ['role_id','arm','seed','path','sha256','metadata_path','metadata_sha256','reused','coordinate_path','coordinate_sha256']})
    save(pd.DataFrame(rows),OUT/'asset-manifest.parquet')
    write(OUT/'scope-permissions.json',dict(passed=True,pilot=True,training_materials_only=True,source_curves_only=True,
        H_post=False,H_labels=False,H_pre=False,target_U_training=False,new_source_models=False))
    return common.contract()
