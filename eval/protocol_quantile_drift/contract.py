"""P0 immutable user-authorized scope and historical lineage."""
from common import *
import pyarrow.parquet as pq
import inspect

def run():
    configure(); require(not (OUT/'manifests/seal.json').exists(),'Already registered')
    p=PARENT/'manifests/experiment-contract.json'; parent=read(p)
    require(sha(p)==read(p.with_name('seal.json'))['contract_sha256'],'Parent seal')
    roles=parent['roles']; require(len(roles)==60,'Sixty roles')
    require(pq.ParquetFile(NATIVE).metadata.num_rows==23566,'Native pair count')
    fixed={rel(q):sha(q) for q in [p,p.with_name('seal.json'),NATIVE,FOLDS,AUDIT/'manifest.json']}
    for q in [ROOT/'eval/role_asymmetric_transfer_v1/solver_v4.py',ROOT/'eval/role_asymmetric_transfer_nr2_full/numeric_policy.py']:
        fixed[rel(q)]=sha(q)
    audit=read(AUDIT/'manifest.json')
    for row in audit['sources']:
        q=ROOT/row['local_path']; require(sha(q)==row['sha256'],'Protocol snapshot hash'); fixed[rel(q)]=row['sha256']
    for r in roles:
        q=ROOT/r['reuse_views']; fixed[rel(q)]=sha(q); fixed[rel(q.with_suffix('.json'))]=sha(q.with_suffix('.json'))
        for name in ['source-pre','source-post','C-post']:
            q=HISTORICAL/'packages'/r['id']/(name+'.parquet'); fixed[rel(q)]=sha(q)
        for q in [ROOT/'outputs/strongpost-training-intervention-20261009/run-01/models'/r['id']/'P-small.pt',
                  ROOT/'outputs/calibrated-deployment-business-transfer-20261006/run-04/models'/r['id']/f"CT2-t{r['t']:g}.pt"]:
            fixed[rel(q)]=sha(q); fixed[rel(q.with_suffix('.json'))]=sha(q.with_suffix('.json'))
            require(read(q.with_suffix('.json'))['sha256']==fixed[rel(q)],'Frozen baseline checksum')
    registry=ROOT/'outputs/mechanism-guided-drift-20261003/registry'
    for name in ['protocol-profile-registry.json','protocol-field-registry.json','implementation-registry.json']:
        q=registry/name; fixed[rel(q)]=sha(q)
    code={rel(q):sha(q) for q in Path(__file__).parent.rglob('*.py')}
    c=dict(version='PQ1-v1',authorization='2026-10-19 user authorized P0, representation/feasibility and CUDA/budget pilot; promote if gates pass',
           plan_sha256=sha(PLAN),registered_unix=time.time(),roles=roles,fixed=fixed,source_sha256=code,
           representations=REPS,arms=ARMS,classifier_cap=2340,outer_cap=420,ridge_cap=2040,
           pilot_role_ids=[r['id'] for r in roles if r['outer']==0 and r['group']=='G0'],
           pilot_activity_seconds=3600,full_activity_seconds=28800,full_conservative_gate_seconds=23040,
           GPU=torch.cuda.get_device_name(0),torch=torch.__version__,python=sys.executable,dtype='float64',
           engineering_replay_fit_cap=32,
           installed_LBFGS_sha256=sha(Path(inspect.getfile(torch.optim.LBFGS))),
           PCAP_allowed=False,H_pre_allowed=False,target_U_training_allowed=False,member_changes_allowed=False,
           protocol_numeric_input=False,beta=.1,t_candidates=TS,physical_post_input_qualified=False,
           protocol_source=dict(meta=audit['meta_commit'],captured=audit['captured_build_commit'],files=len(audit['sources'])))
    write(OUT/'manifests/contract.json',c); write(OUT/'manifests/seal.json',dict(sha256=sha(OUT/'manifests/contract.json')))
    # Metadata-only global checks, no H/U feature values.
    cols=['session_id','protocol','content_id','repetition','fold','pair_id','logical_id','carrier_id','registered_epoch_proxy','common_valid_nonempty']
    m=pq.read_table(NATIVE,columns=cols).to_pandas()
    require(m.session_id.nunique()==480 and m.content_id.nunique()==30 and m.pair_id.is_unique,'Cohort IDs')
    require(m.groupby('protocol').size().to_dict()==dict(zip(PROTOCOLS,[5608,5957,5919,6082])),'Deployment counts')
    require(set(m.repetition)=={1,2,3,4} and m.common_valid_nonempty.all(),'Member qualification')
    overlap={k:int(m.groupby(k).fold.nunique().gt(1).sum()) for k in ['session_id','pair_id','logical_id','carrier_id','registered_epoch_proxy','content_id']}
    require(not any(overlap.values()),'Crossfold registered entity')
    write(OUT/'audits/cohort-replay.json',dict(pairs=len(m),visits=480,contents=30,crossfold=overlap,metadata_only=True,H_numeric_reads=0))
    write(OUT/'manifests/source-lineage.json',dict(files=fixed,protocol_source=c['protocol_source']))
    write(OUT/'manifests/permission-matrix.json',dict(source='independent pre/post bags; no row correspondence',C='P exact / G content-anonymous',U='no training numeric reads',H='post after models seal; labels after predictions seal',raw_capture_reads=0))
    textfile(DOC/'config-evidence.md','# PQ1 protocol configuration boundary\n\nSS cipher is not closed by historical evidence. Current Extend VLESS has no REALITY/Vision per frozen cohort report. VMess/Trojan options remain evidence-conditional. AnyTLS and Hy2 are mechanism appendices, not 1:1 TCP members.\n\nPinned source hashes were verified; code capability does not prove a capture configuration. No endpoint, port or credentials are exported.\n')
    progress('P0_contract_complete',roles=60,protocol_snapshots=len(audit['sources']),gpu=c['GPU'])

if __name__=='__main__': run()
