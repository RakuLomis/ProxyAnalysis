"""CMA1 authorization, metadata-only registration and four-fold C scopes."""
from common import *
import shutil


def fourfold(r, labels):
    groups = sorted({labels[c] for c in r['C_contents']})
    require(len(groups) == 4, 'Exactly four C businesses required')
    folds = [[] for _ in range(4)]
    per_business = 3 if r['kind'] == 'source' else 4
    for j, label in enumerate(groups):
        cs = [c for c in r['C_contents'] if labels[c] == label]
        require(len(cs) == per_business, 'C business content count changed')
        cs.sort(key=lambda c: token('CMA1-C4-v1', token('pq-content:', c)))
        for rank, content in enumerate(cs):
            folds[(rank+j) % 4].append(content)
    rows = []
    for index, held in enumerate(folds):
        held = sorted(held)
        train = sorted(set(r['C_contents']) - set(held))
        require(len(held) == (3 if r['kind'] == 'source' else 4), 'Balanced C fold')
        require(len(train) == (9 if r['kind'] == 'source' else 12), 'Nested K8 support changed')
        rows.append(dict(index=index, held_contents=held, train_contents=train,
                         held_tokens=sorted(token('pq-content:', c) for c in held),
                         train_tokens=sorted(token('pq-content:', c) for c in train)))
    require(sorted(c for row in rows for c in row['held_contents']) == sorted(r['C_contents']),
            'C must be held out exactly once')
    return rows


def register():
    configure()
    marker = OUT/'manifests/seal.json'
    if marker.exists():
        return contract()
    td = read(TD1/'manifests/contract.json')
    require(sha(TD1/'manifests/contract.json') == read(TD1/'manifests/seal.json')['sha256'], 'TD1 contract changed')
    for root, report_path in [(TD1, ROOT/'docs/task-distortion-cross-readout/complete-report.md'),
                              (OLD, ROOT/'docs/context-conditional-channel/complete-report.md')]:
        completion = read(root/'completion.json')
        require(completion['passed'] and sha(report_path) == completion['report_sha256'],
                'Original completion/report changed')
    frozen = read(TD1/'manifests/frozen-asset-index.json')
    require(sha(TD1/'manifests/frozen-asset-index.json') == td['asset_index_sha256'], 'Parent asset index changed')
    files = dict(frozen['files'])
    def add(path, expected=None):
        key = rel(path)
        value = sha(path) if expected is None else expected
        require(key not in files or files[key] == value, 'Conflicting frozen input hash')
        files[key] = value
    for root in [OLD, TD1]:
        for name in ['manifests/contract.json', 'manifests/seal.json', 'completion.json']:
            add(root/name)
    for phase in ['B/models/complete.json', 'B/predictions/complete.json', 'B/scores/complete.json']:
        p = TD1/phase
        info = read(p)
        require(info.get('passed') is True, 'Parent B not completed')
        add(p)
        for name, h in info['files'].items():
            files[name] = h
    # Register query-pre expected hashes from metadata only; do not open payload before global models seal.
    for meta in (OLD/'packages').rglob('*.package.json'):
        info = read(meta)
        if info['kind'] in {'source-query-paired-truth', 'source-query-connection-bridge'}:
            continue
        if info['kind'].startswith('H-') and info['kind'] != 'H-post' and info['kind'] != 'H-label':
            continue
        add(meta)
        payload = meta.with_name(meta.name.replace('.package.json', '.parquet'))
        add(payload, info['sha256'])
    for path, expected in td['source_sha256'].items():
        require(sha(ROOT/path) == expected, 'Frozen algorithm changed: '+path)
        files[path] = expected
    roles = [dict(r) for r in td['roles']]
    source_tasks = [dict(r) for r in td['source_tasks']]
    require(len(roles) == 60 and len(source_tasks) == 120, 'Task registry changed')
    metas, pre_visits = [], {}
    for r in roles:
        p = OLD/'packages'/r['id']/'source-post.parquet'
        checked(p, files[rel(p)], 'P0-metadata')
        d = pd.read_parquet(p, columns=['visit_token', 'protocol', 'content_id', 'label_id'])
        require(len(d) == 288 and set(d.protocol) == set(r['sources']) and
                set(d.content_id) == set(r['train_contents']), 'Source metadata scope mismatch')
        metas.append(d)
        p = OLD/'packages'/r['id']/'source-pre-flow.parquet'
        checked(p, files[rel(p)], 'P0-metadata')
        f = pd.read_parquet(p, columns=['visit_token', 'protocol', 'content_id', 'label_id'])
        for visit, a in f.groupby('visit_token'):
            item = (str(a.protocol.iloc[0]), str(a.content_id.iloc[0]), str(a.label_id.iloc[0]), len(a))
            require(visit not in pre_visits or pre_visits[visit] == item, 'Parent visit/flow conflict')
            pre_visits[visit] = item
    meta = pd.concat(metas).drop_duplicates()
    require(len(meta) == meta.visit_token.nunique() == 480 and meta.content_id.nunique() == 30,
            '480 visits/30 contents metadata replay')
    require(len(pre_visits) == 480 and sum(v[3] for v in pre_visits.values()) == 23566,
            '23566 connections metadata replay')
    require(meta.groupby('content_id').label_id.nunique().eq(1).all(), 'Conflicting content business')
    labels = meta.groupby('content_id').label_id.first().to_dict()
    for r in roles + source_tasks:
        r['C_folds'] = fourfold(r, labels)
        require(not set(r['C_contents']) & set(r['validation_contents']), 'C overlaps query')
        require(not set(r['train_contents']) & set(r['validation_contents']), 'Training overlaps query')
        r['t_effective'] = float(r.get('t_effective', 4.))
    pilot_roles = [r['id'] for r in roles if r['outer'] == 0]
    pilot_sources = [r['id'] for r in source_tasks if r['outer'] == 0 and r['inner_index'] == 0]
    require(len(pilot_roles) == len(pilot_sources) == 12, 'Fixed pilot scope count')
    index = OUT/'manifests/frozen-asset-index.json'
    write(index, dict(files=files, verification_policy='checked at actual authorized consumption; query-pre payload deferred'))
    auth = dict(version='CMA1-v1', authorization_date='2026-10-20',
                authorization='User approved CMA1, pilot 1h/full 8h/conservative 6.4h, source-query-pre offline only after all models seal; actual H-pre and target-U training numeric forbidden',
                plan_sha256=sha(PLAN), asset_index_sha256=sha(index), source_sha256=td['source_sha256'],
                old_CC1_contract_sha256=sha(OLD/'manifests/contract.json'), old_TD1_contract_sha256=sha(TD1/'manifests/contract.json'),
                roles=roles, source_tasks=source_tasks, pilot_role_ids=pilot_roles, pilot_source_ids=pilot_sources,
                delta_box=.25, rho=1., steps=[.125,.0625,.03125,.015625], coordinate_order=list(range(12)),
                objective_evaluations_per_arm=97, acceptance_tolerance=1e-10,
                beta=.1, M_train=8, M_score=64, K_contents=8, seed=20261019, C_hash_salt='CMA1-C4-v1',
                C_fit_purpose='CMA1-C-fit', C_score_purpose='CMA1-C-score', arms=BASE_ARMS+NEW_ARMS,
                bootstrap_draws=10000, bootstrap_coverage=.99, primary_family=5,
                C_cost_overall=.01, C_cost_deployment=.02, C_cost_reference='S',
                pilot_activity_seconds=3600, full_activity_seconds=28800, conservative_gate_seconds=23040,
                H_pre_allowed=False, target_U_training_numeric_allowed=False, PCAP_allowed=False,
                native_numeric_reads_allowed=False, source_query_pre_after_global_models_only=True,
                kernel_content_folds=4, nested_pool_count=1440, logical_Ridge_fits=15840,
                alignment_trajectories=540, new_business_LR_max=540, engineering_LR_cap=96,
                numeric_policy=dict(max_iter=4000,max_eval=20000,lbfgs_phase_updates=1024,newton_max_updates=32,
                                    original_gradient_max=1e-5,objective_replay_tolerance=1e-10,gradient_replay_tolerance=1e-10),
                historical_H_already_studied=True, teacher_C_seen=True, OS_sandbox_claim=False,
                python=sys.executable, torch=torch.__version__, cuda=torch.version.cuda,GPU=torch.cuda.get_device_name(0))
    write(OUT/'manifests/contract.json', auth)
    write(marker, dict(sha256=sha(OUT/'manifests/contract.json')))
    write(OUT/'manifests/C-fourfold-registry.json', dict(tasks=[dict(id=r['id'],kind=r['kind'],folds=r['C_folds']) for r in roles+source_tasks]))
    write(OUT/'manifests/permission-matrix.json', dict(
        C_generation='held C pre only, all target post training filtered before numeric',
        C_targets='after C-oof task seal only; P same local_visit; G anonymous independent bags',
        source_query='pre offline generation only after global all-models seal; labels after source prediction seal',
        H='post after global models seal; labels after outer predictions seal; never pre',
        target_U_training=False, native=False, OS_sandbox_claim=False))
    inherited = read(TD1/'audits/cohort-and-folds.json')
    require(inherited['passed'], 'Inherited content/pair fold audit not accepted')
    write(OUT/'audits/P0-qualification.json', dict(passed=True,visits=480,contents=30,connections=23566,
          roles=60,source_tasks=120,C_nested_pools=1440,C_logical_Ridge_fits=15840,
          inherited_identity_audit=inherited, independent_replay='source metadata and flow counts only',
          P0_numeric_columns_read=0,H_pre_reads=0,target_U_training_numeric_reads=0,source_query_pre_payload_reads=0))
    write(OUT/'audits/environment.json', dict(passed=True,python=sys.executable,torch=torch.__version__,
          cuda=torch.version.cuda,GPU=torch.cuda.get_device_name(0),free_disk_bytes=shutil.disk_usage(ROOT).free))
    progress('P0_registered',roles=60,source_tasks=120,nested_pools=1440)
    return auth


def freeze_code():
    p=OUT/'manifests/execution-code.json'
    files={rel(f):sha(f) for f in CODE.glob('*.py')}
    if p.exists():
        require(read(p)['files']==files,'Execution code changed; preserve stop and register engineering revision')
        return read(p)
    obj=dict(files=files,authorization_sha256=sha(OUT/'manifests/contract.json'))
    extra=OUT/'manifests/engineering-assets-supplement.json'
    if extra.exists(): obj['asset_supplement_sha256']=sha(extra)
    obj['asset_supplements']={rel(p):sha(p) for p in sorted((OUT/'manifests').glob('engineering-assets-supplement*.json'))}
    write(p,obj)
    return obj


def register_engineering_assets():
    """Supplement approved old B training views without rewriting P0 contract."""
    p=OUT/'manifests/engineering-assets-supplement.json'
    if p.exists(): return read(p)
    require(not (OUT/'manifests/execution-code.json').exists(),'Asset supplement must precede execution seal')
    files={}
    for r in contract()['source_tasks']:
        for method in ['CC-P-V','CC-G-V']:
            payload=TD1/'B/training-views'/r['id']/(method+'.parquet')
            meta=payload.with_suffix('.json'); m=read(meta)
            require(m['passed'] and m['task_id']==r['id'] and m['purpose']=='classification-train'
                    and m['M']==8 and m['method']==method and m['source_only']
                    and m['query_reads']==0,'Supplemented view lacks approved source-only provenance')
            files[rel(meta)]=sha(meta); files[rel(payload)]=m['sha256']
    obj=dict(parent_contract_sha256=sha(OUT/'manifests/contract.json'),files=files,
             reason='Register existing approved TD1-B source-only views for exact baseline replay',
             model_loss_permissions_thresholds_changed=False,P0_contract_unchanged=True)
    write(p,obj)
    return obj


def register_final_kernel_assets():
    """Register original final-C kernels absent from TD1's source-kernel-only asset index."""
    p=OUT/'manifests/engineering-assets-supplement-02.json'
    if p.exists(): return read(p)
    require(not (OUT/'manifests/execution-code.json').exists(),'Full kernel registration precedes execution seal')
    files={}
    for r in contract()['roles']:
        for kind in ['P','G']:
            directory=OLD/'kernels'/r['id']/kind
            marker=directory/'complete.json';m=read(marker)
            require(m['passed'] and m['task_id']==r['id'] and m['kind']==kind,
                    'Original full-C kernel identity changed')
            payload=directory/'pool.pt'
            require(rel(payload) in m['files'],'Original kernel payload not sealed')
            files[rel(marker)]=sha(marker)
            for name,h in m['files'].items():
                require(Path(ROOT/name).resolve().is_relative_to(directory.resolve()),
                        'Kernel completion scope escaped original role')
                files[name]=h
    obj=dict(parent_contract_sha256=sha(OUT/'manifests/contract.json'),files=files,
             reason='Register approved original outer-C kernels for unchanged final generation',
             model_loss_permissions_thresholds_changed=False,P0_contract_unchanged=True)
    write(p,obj)
    return obj
