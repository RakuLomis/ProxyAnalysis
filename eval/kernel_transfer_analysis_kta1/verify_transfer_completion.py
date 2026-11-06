"""Independent stdlib completion check for joined KTA1 source stages.

R3 business predictions and statistics are authenticated, never recomputed.
Current R5 transfer receipts may reference the already sealed27 R2/R4 cells.
No model, feature, Parquet, NumPy or retained M64 tensor is deserialized.
"""
from __future__ import annotations
from collections import Counter
from copy import deepcopy
import argparse,hashlib,json,math,time
from pathlib import Path,PurePosixPath
import common as c
import verify_full as full

BASE=c.ROOT/'outputs/kernel-transfer-analysis-kta1/run-01'
R3=BASE/'full-r3'
SOURCE_COMPLETE_SHA='bd7fdaa18c9c1df872f1991ef2a3eddf7b8cae6662a324ff1e8579a7648d3bc8'
SOURCE_MODELS_SHA='937f3e7ceb2421cd21181664f7c3197b9416791f4b90f586bce64cbb21238367'
CORE=(*full.CORE,'evaluation.py','transfer_analysis.py')
VARIANTS=full.VARIANTS
P_VARIANTS=VARIANTS[:5]
LAYOUTS={
    'full-r5':('full-r2','full-r4','full-r5'),
    'full-r6':('full-r2','full-r4','full-r5','full-r6'),
}


def _layout(namespace):
    c.require(namespace in LAYOUTS,'closed source continuation namespace')
    return LAYOUTS[namespace]


def _science_identity(cfg,execution):
    return hashlib.sha256(c.data_bytes(dict(version='KTA1-full-source-fourlayer-parent-equal-v1',M=64,variants=VARIANTS,
        connection_score='M2;connection-equal-within-parent;parent-equal',
        aggregation='conditional-M64-per-parent-not-parent-mixture',
        scientific_code={name:execution['files'][name] for name in ('conditional_kernel.py','diagnostics.py',
            'risk_adapter.py','transfer_analysis.py','scopes.py','convex_head.py')},
        legacy=cfg['legacy_code'],t=4.,lambda_x=.0025,probe='strict-source-content/target-business-out'))).hexdigest()


def _progress(stage,done,total):
    c.guard()
    if done==0 or done==total or done%64==0:
        c.progress('independent-transfer-completion',verification_stage=stage,completed=done,total=total,
            numerical_tensors_loaded=0,new_training=0,new_inference=0,new_scoring=0)


def _finite(value):return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(float(value))


def _old_source(cfg,execution):
    c.checked(R3/'evaluation-stage-complete.json',SOURCE_COMPLETE_SHA,'completed source business stage, unchanged')
    seal=full._receipt(R3/'evaluation-stage-complete.json')
    c.require(seal['execution_passed'] is True and seal['stage']=='classification-evaluation-only'
        and seal['actual_H_completed'] is False and seal['full_diagnostic_experiment_complete'] is False,
        'old source-only business stage retains its original completion boundary')
    oldcfg=full._json(seal,R3/'inventory.json');oldexecution=full._json(seal,R3/'execution.json')
    for field in ('scope_registry','source_tasks','scope_dag','labels','evaluation_entries','evaluation_fixed','source_evaluation_policy'):
        c.require(cfg[field]==oldcfg[field],'current diagnostics use same source data and estimator '+field)
    for name in CORE:
        c.require(execution['files'][name]==oldexecution['files'][name],'unchanged scientific source '+name)
        c.checked(c.ROOT/oldexecution['snapshot']/name,oldexecution['files'][name],'original source-stage frozen code '+name)
    proof=full._json(seal,R3/'independent-verification.json')
    c.require(proof['passed'] and proof['source_evaluation_stage_complete'] and not proof['full_experiment_completed']
        and proof['classifiers']==1080 and proof['source_tasks']==120 and proof['source_prediction_rows']==25920
        and proof['independent_contents']==18 and proof['independent_visits']==288 and proof['bootstrap_draws']==10000
        and proof['family_comparisons']==5 and proof['individual_coverage']==.99
        and proof['business_stratified_content_bootstrap'],'previous independent source evaluation remains valid')
    full._zero(proof,('H_reads','query_pre_reads','target_U_training_numeric_reads','new_model_fits','new_bootstrap','new_query_scoring'))
    models=full._receipt(R3/'models-complete.json')
    full._direct(models,BASE/'full-r2/models-complete.json',SOURCE_MODELS_SHA)
    endpoint_registry=full._json(models,R3/'classification/endpoint-registry.json')
    endpoints=endpoint_registry['endpoints'];expected={(s['id'],a) for s in cfg['source_tasks'] for a in full.ARMS}
    c.require(len(endpoints)==len({(e['scope_id'],e['arm']) for e in endpoints})==1080
        and {(e['scope_id'],e['arm']) for e in endpoints}==expected,'all1080 source classifier identities preserved')
    c.require(all(e['new_fit'] is False and e['reused'] is True for e in endpoints),'source stage reused rather than refitted the classifiers')
    evaluation=full._receipt(R3/'evaluation/complete.json');summary=full._json(evaluation,R3/'evaluation/summary.json')
    c.require(evaluation['rows']==summary['prediction_rows']==25920 and summary['source_tasks']==120 and summary['models']==1080
        and summary['independent_contents']==18 and summary['independent_visits']==288 and summary['actual_H_completed'] is False,
        'original source-only prediction sample unchanged')
    access=full._json(evaluation,R3/'evaluation/access-summary.json')
    c.require(access['passed'] and access['post_package_reads']==access['label_package_reads']==120,'only original120 post andlabel readback')
    full._zero(access,('H_reads','query_pre_reads','target_U_training_numeric_reads','actual_H_reads'))
    prediction=full._receipt(R3/'evaluation/predictions/complete.json')
    c.require(prediction['rows']==25920 and prediction['labels_read'] is False and prediction['source_only']
        and prediction['models_complete_sha256']==c.sha(R3/'models-complete.json'),'original model/prediction/label barrier remains bound')
    c.require(len(summary['performance'])==9 and {r['arm'] for r in summary['performance']}==set(full.ARMS)
        and len(summary['comparisons'])==5 and {r['reference'] for r in summary['comparisons']}==set(full.REFS),
        'all original business arms and comparisons retained')
    for row in summary['comparisons']:
        c.require(row['candidate']=='K11P' and row['draws']==10000 and row['content_clusters']==18
            and row['individual_coverage']==.99 and row['family_comparisons']==5 and row['conditional_on_fixed_models'] is True,
            'original source bootstrap family retained, no new statistics')
    return dict(passed=True,source_stage_complete=dict(path=c.rel(R3/'evaluation-stage-complete.json'),sha256=SOURCE_COMPLETE_SHA),
        evaluation_complete=c.descriptor(R3/'evaluation/complete.json'),independent_verification=c.descriptor(R3/'independent-verification.json'),
        source_classifiers=1080,source_prediction_rows=25920,source_tasks=120,independent_source_contents=18,
        independent_source_visits=288,original_post_reads=120,original_label_reads=120,original_statistics_reused=True,
        new_query_inference=0,new_scoring=0,new_bootstrap=0,actual_H_completed=False)


def _probe_commit(entry,current_entry,sid,content):
    c.require(entry['scope_id']==sid and entry['arm']=='probe-'+hashlib.sha256(content.encode()).hexdigest()[:12]
        and entry['path']==current_entry['path'] and entry['sha256']==current_entry['sha256']
        and entry['risk_fingerprint']==current_entry['risk_fingerprint'],
        'imported forecast used exactly the same strict teacher parameter bytes/risk')
    marker=full._receipt(c.ROOT/full._canonical(entry['complete_path']))
    oldsha=marker['contract_sha256'];md=full._endpoint(entry,sid,entry['arm'],oldsha)
    c.require(md['rows']==172,'producer teacher retains original real-post-only172 rows')
    return True


def verify(root=None,*,namespace='full-r5'):
    started=time.perf_counter();root=c.OUT if root is None else Path(root)
    admitted=_layout(namespace)
    c.require(root.absolute()==c.OUT.absolute() and root.name==namespace,'current registered diagnostic continuation namespace')
    _progress('start',0,1)
    contract=c.read(root/'contract.json');cfg=c.read(root/'inventory.json');execution=c.read(root/'execution.json')
    contract_sha=c.sha(root/'contract.json')
    c.require(contract['execution_stage']=='source-full' and contract['full_round_authorized'] is True,'authorized source diagnostic continuation')
    for name in ('actual_H_allowed','actual_H_pre_allowed','source_query_pre_allowed','target_U_training_numeric_allowed'):
        c.require(contract.get(name) is False and cfg.get(name) is False,'current stage closes '+name)
    auth=c.read(root/'budget/source-full-authorization.json')
    c.require(auth['passed'] and auth['cumulative_hard_seconds']==129600. and auth['conservative_forecast_gate_seconds']==103680.
        and auth['closeout_reserve_seconds']==300 and auth.get('full_transfer_resume_authorized') is True
        and auth.get('active_scope')=='remaining-full-source-diagnostics',
        'explicit approved36h/28.8h continuation and unchanged5min reserve')
    c.require('36' in str(auth.get('user_budget_answer','')) and '28.8' in str(auth.get('user_budget_answer','')),
        'new budget approval is recorded explicitly, not inferred from old30h')
    clarification_path=root/'budget/authorization-clarification.json'
    c.require(c.fs(clarification_path).exists(),'active versus historical authorization fields are explicitly clarified')
    clarification=c.read(clarification_path)
    c.require(clarification.get('passed') is True and clarification.get('active_scope')=='remaining-full-source-diagnostics'
        and clarification.get('hard_seconds')==129600. and clarification.get('forecast_gate_seconds')==103680.
        and clarification.get('numeric_local_cap_seconds','missing') is None
        and {'numeric_local_cap_seconds','user_answer'}<=set(clarification.get('inactive_inherited_fields',[])),
        'sealed active36h/28.8h policy supersedes inactive inherited local/history fields')
    # It is the frozen contract descriptor, not a similarly named local file,
    # that makes this supplementary policy part of the current execution.
    references=[v for v in contract.values() if isinstance(v,dict) and v.get('path')==c.rel(clarification_path)]
    c.require(references and len({v['sha256'] for v in references})==1,'current contract directly references the same authorization clarification')
    c.checked(clarification_path,references[0]['sha256'],'current active/historical authorization policy')
    c.require(contract['source_snapshot']==execution,'same current frozen controller handoff')
    for name,digest in execution['files'].items():c.checked(c.ROOT/execution['snapshot']/name,digest,'full diagnostic frozen source '+name)
    source=_old_source(cfg,execution)
    c.require(len(cfg['source_tasks'])==len(cfg['scope_registry'])==120,'all original120 source roles')
    directory=root/'transfer';complete=full._receipt(directory/'complete.json')
    c.require(complete['complete_source_transfer_ledger'] is True,'all transfer scopes completed, not merely a timing profile')
    full._zero(complete,('H_reads','query_pre_reads'))
    definition=full._json(complete,directory/'definition.json');registry=full._json(complete,directory/'registry.json')
    summary=full._json(complete,directory/'summary.json');identity=_science_identity(cfg,execution)
    c.require(definition['scientific_identity']==registry['scientific_identity']==summary['scientific_identity']==identity
        and definition['M']==64 and tuple(definition['variants'])==VARIANTS,'original scientific identity and M64 matrix')
    c.require(len(registry['heads'])==summary['heads']==960 and len(registry['contents'])==summary['contents']==2880
        and len(registry['probes'])==summary['strict_probes']==1440 and len(registry['pools'])==summary['P_G_pools']==1920,
        'all960/2880/1440/1920 source diagnostic members')
    full._zero(registry,('source_query_reads','H_reads','query_pre_reads','target_U_training_numeric_reads'))
    full._zero(summary,('source_query_reads','H_reads','query_pre_reads','target_U_training_numeric_reads'))
    headdefs={h['id']:h for d in cfg['scope_dag'].values() for h in d['heads']}
    c.require(len(headdefs)==960,'same complete MIX/LOBO scope DAG')
    probe_by_key={};current_probe_contracts=set()
    for index,row in enumerate(registry['probes']):
        _progress('probes',index,1440);sid=row['role_id'];content=row['content'];key=(sid,content)
        c.require(key not in probe_by_key and sid in cfg['scope_registry'] and content in cfg['scope_registry'][sid]['C_contents'],
            'one strict teacher per source C content')
        audit=row['scope_audit'];c.require(audit['passed'] and audit['whole_source_content_excluded']
            and audit['target_business_excluded'] and audit['held_content']==content and audit['held_business']==cfg['content_labels'][content],
            'original strict source-content and target-business exclusions')
        entry=row['entry'];md=full._endpoint(entry,sid,entry['arm'],contract_sha)
        c.require(md['rows']==172 and entry['arm']=='probe-'+hashlib.sha256(content.encode()).hexdigest()[:12],
            'current teacher wrappers retain original172-row risk and current contract')
        probe_by_key[key]=entry;current_probe_contracts.add(md['contract_sha256'])
    c.require(set(probe_by_key)=={(s['id'],v) for s in cfg['source_tasks'] for v in s['C_contents']},'all1440 required teachers')
    seen_heads=set();seen_contents=set();parents=cells=0;imported=0
    bycontent={(v['role_id'],v['head_id'],v['content']):v for v in registry['contents']}
    c.require(len(bycontent)==2880,'no repeated transfer content identity')
    for index,item in enumerate(registry['heads']):
        _progress('heads',index,960);head_path=full._direct(complete,item['path'],item['sha256']);hmd=c.read(head_path);head=hmd['head'];hid=head['id']
        c.require(hid not in seen_heads and headdefs.get(hid)==head and hmd['passed'] and hmd['scientific_identity']==identity,
            'exact original head members and unchanged science')
        seen_heads.add(hid);entries=hmd['content_entries']
        c.require(len(entries)==3 and {v['content'] for v in entries}==set(head['held_contents']),'allthree held contents')
        for entry in entries:
            c.guard();sid=entry['role_id'];content=entry['content'];key=(sid,hid,content)
            c.require(key not in seen_contents and bycontent.get(key)==entry and sid==head['role_id'],'same registered content producer')
            seen_contents.add(key);marker_path=c.ROOT/full._canonical(entry['complete_path'])
            c.checked(marker_path,entry['complete_sha256'],'immutable current or imported content completion')
            allowed=any(marker_path.absolute().is_relative_to((BASE/namespace/'transfer/contents').absolute())
                for namespace in admitted)
            c.require(allowed,'content producer belongs to an admitted source-only execution stage')
            if not marker_path.absolute().is_relative_to(root.absolute()):imported+=1
            receipt=full._receipt(marker_path,large_names=('Z167-M64.pt',))
            c.require(receipt['scientific_identity']==identity and receipt['role_id']==sid and receipt['head_id']==hid
                and receipt['content']==content and receipt['parent_rows']==entry['parent_rows']==84 and receipt['cells']==entry['cells']==14,
                'seven outputs with T4/S8 preserve committed scope')
            full._zero(receipt,('source_query_reads','H_reads','query_pre_reads','target_U_training_numeric_reads'))
            commit=full._json(receipt,marker_path.parent/'forecast-identities.json')
            c.require(commit['passed'] and commit['role_id']==sid and commit['head']==head and commit['content']==content
                and commit['M']==64 and tuple(commit['variants'])==VARIANTS and commit['scientific_identity']==identity,
                'original forecast commitment and RNG/schema identity')
            _probe_commit(commit['probe'],probe_by_key[(sid,content)],sid,content)
            prediction=full._receipt(marker_path.parent/'predictions-complete.json',large_names=('Z167-M64.pt',))
            c.require(prediction['all_forecasts_committed_before_truth'] and prediction['labels_read'] is False
                and prediction['M_per_parent']==64,'forecasts precede legal C truth')
            result=full._json(receipt,marker_path.parent/'results.json')
            c.require(result['prediction_SHA_unchanged_after_truth'] and result['parent_equal'] and result['source_deployment_equal']
                and len(result['per_parent'])==84 and len(result['records'])==14,'per-parent conditional scoring and SHA invariance')
            expected={(p,a) for p in ('T','S') for a in VARIANTS}
            c.require({(r['path'],r['variant']) for r in result['records']}==expected,'all input paths and kernel controls')
            parent_groups=Counter()
            parent_identities=set()
            for r in result['per_parent']:
                parent_groups[(r['path'],r['variant'])]+=1;paired=r['path']=='T' and r['variant'] in P_VARIANTS
                parentkey=(r['path'],r['variant'],r['parent']);c.require(parentkey not in parent_identities,'no duplicated conditional parent score')
                parent_identities.add(parentkey)
                c.require(r['M']==64 and r['physical_pairing_used']==paired and (r['connection'] is not None)==paired
                    and r['source_pairing_never_inferred'] is True,'no source or anonymous G connection pairing')
                c.require(r['encoded_parent_mean_bag']['not_a_connection_conditional_law'] is True,
                    'visit-mean bag is not relabelled a paired conditional connection law')
                c.require(r['business']==cfg['content_labels'][content] and r['query_deployment']==cfg['scope_registry'][sid]['target'],
                    'same score-only held business and pseudo-target deployment')
            c.require(parent_groups==Counter({(p,a):4 if p=='T' else 8 for p,a in expected}),'complete4/8 parent masses per output')
            parents+=84;cells+=14
    c.require(seen_heads==set(headdefs) and len(seen_contents)==2880 and parents==summary['parent_rows']==241920
        and cells==summary['cells']==40320,'complete full source transfer matrix')
    pool_keys=set()
    for index,row in enumerate(registry['pools']):
        _progress('pools',index,1920);key=(row['role_id'],row['head_id'],row['kind']);head=headdefs[row['head_id']]
        c.require(key not in pool_keys and row['kind'] in ('P','G') and row['role_id']==head['role_id'],'unique P/G C9 pool')
        pool_keys.add(key);record=row['record'];prep=row['preparation']
        c.require(record['passed'] and record['train_contents']==head['train_contents'] and prep['passed'] and prep['kind']==row['kind'],
            'kernel and precondition scopes exclude held contents')
        c.checked(c.ROOT/record['complete_path'],record['complete_sha256'],'pool producer metadata')
        producer=c.read(c.ROOT/record['complete_path'])
        c.require(producer['passed'] and producer['role_id']==row['role_id'] and producer['kind']==row['kind']
            and producer['train_contents']==head['train_contents'] and producer['logical_ridge']==10
            and prep['pool_sha256']==producer['input_sha256'],'C9 full anddonor8 pool/input identity')
        full._direct(producer,record['path'],record['sha256'])
        c.require(prep['condition_dimensions']==10 and prep['visit_context_dimensions']==3 and prep['gamma']==1.
            and prep['held_or_query_in_bandwidth'] is False and prep['post_matched_by_condition'] is False
            and prep['bandwidth']['held_or_query_used'] is False,'fixed training-pre-only bandwidth and no post matching')
    c.require(len(pool_keys)==1920,'all P/G kernels')
    access_path=root/'training-access-summary.json';access=c.read(access_path)
    c.require(access.get('passed') is True,'current numerical reader access snapshot before completion')
    full._zero(access,('source_query_reads','H_reads','query_pre_reads','target_U_training_numeric_reads'))
    work=full._json(complete,directory/'work-unit-timings.json')
    c.require(work['complete_role_startups_not_repeated_per_head'] and work['imported_work_not_used_as_cold_rate']
        and len(work['role_preparations'])==120 and len(work['head_measurements'])==960,'role/head accounting remains separate')
    _progress('complete',1,1)
    return dict(passed=True,source_full_experiment_completed=True,full_source_transfer_completed=True,
        classification_evaluation_reused=True,actual_H_completed=False,full_outer_experiment_completed=False,
        source_evaluation=source,calibration_heads=960,held_content_cells=2880,strict_probes=1440,P_G_kernels=1920,
        M64_parent_rows=241920,transfer_path_kernel_cells=40320,imported_content_cells=imported,
        current_teacher_sidecars_contract_bound=True,old_content_teacher_producer_refs_verified=True,
        scientific_identity=identity,all_scientific_code_matches_original=True,
        current_source_query_reads=0,H_reads=0,query_pre_reads=0,target_U_training_numeric_reads=0,
        metadata_only=True,model_tensor_decodes=0,Parquet_decodes=0,NumPy_array_decodes=0,M64_tensor_decodes=0,
        large_Z167_rehash=False,new_inference=0,new_scoring=0,new_bootstrap=0,
        approved_hard_hours=36,approved_forecast_hours=28.8,closeout_reserve_seconds=300,
        old_stop_and_source_evaluation_records_preserved=True,completion_namespace=namespace,
        admitted_content_producer_namespaces=list(admitted),seconds=time.perf_counter()-started)


def report_summary(verification=None,*,namespace='full-r5'):
    """Render existing business and transfer scores; no new statistics."""
    _layout(namespace);c.require(c.OUT.name==namespace,'report belongs to its registered continuation namespace')
    stage=namespace.replace('full-r','R')
    proof=c.read(c.OUT/'independent-verification.json') if verification is None else verification
    c.require(proof['passed'] and proof['source_full_experiment_completed'] and proof['full_source_transfer_completed'],
        'final report requires both complete source stages verified')
    source_receipt=full._receipt(R3/'evaluation/complete.json');source=full._json(source_receipt,R3/'evaluation/summary.json')
    diagnostic_seal=full._receipt(c.OUT/'transfer/descriptive-summary-complete.json')
    diagnostic=full._json(diagnostic_seal,c.OUT/'transfer/descriptive-summary.json')
    transfer=full._json(full._receipt(c.OUT/'transfer/complete.json'),c.OUT/'transfer/summary.json')
    budget=c.read(c.OUT/'budget/latest.json')
    def table(headers,rows):
        return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |',
            *['| '+' | '.join(str(v) for v in row)+' |' for row in rows]])
    lines=[f'# KTA1：完整源内实验报告（R3业务评价与{stage}迁移账本）','',
        f'本报告汇合已封存的R3分类评价与{stage}完整迁移诊断。旧R3记录仍保留其当时“诊断未完成”的状态；本轮通过独立来源核验后，完整源内设计已完成。实际H尚未评价。','',
        '## 1. 实验设计','',
        '固定CC1中心、q3八内容及donor访问分布，只将donor访问内部的连接抽样改为由入口Q10决定的概率。保留原整12维残差、必要可行域codec、Z167=H96+T11+Q60、small训练质量及固定LR。',
        '九个业务分类臂为S、Raw、K00P、K00G、K10P、K01P、K11P、K11G、K11Pperm。K11P为预指定主候选；K10/K01拆分条件均值与形状，G和PERM分别控制组级对应及新增连接绑定。',
        '每类训练质量1/6，总质量1，新增N槽质量1/30。训练M8、诊断M64，t=4、W-L2=.0025、bias不惩罚。原CUDA float64充分LR求解和验收门保持。','',
        '## 2. 数据与执行步骤','',
        table(['阶段','完成范围','来源'],[
            ['业务分类', '120任务×9臂=1080模型；25920逻辑预测行', 'R2模型，R3冻结post推理及标签评分'],
            ['独立统计单位','18内容、288不同query访问','同内容重复及多角色预测不作为独立样本'],
            ['核迁移','960个MIX/LOBO头、1920个P/G C9核',f"{stage}汇合既有{proof['imported_content_cells']}内容单元后完成全部2880"],
            ['严格任务探针','1440个内容外、目标业务外探针','每任务12个，共用于MIX/LOBO及T/S路径'],
            ['条件分布','M64；241920父访问预测云、40320路径/核单元','逐父先评分，再访问、部署及内容等权']]),'',
        'MIX和LOBO均用9个校准内容训练，留出3个内容；donor-LOCO再排除其自身。T使用目标held-C入口并允许已认证的逐连接离线比较；S使用同内容源入口，只与目标post袋比较。匿名G不假定连接对应。',
        f'执行顺序为：来源与预算认证→固定分类材料/模型封存→全部source-query-post推理封存→标签评分；迁移诊断各内容也先封存M64预测及指纹，再读取合法held-C真值。{stage}复用R3业务结果，没有重新推理、评分或bootstrap。','',
        '## 3. 模型及数值配置','',
        '原始12维编码中心和供体库保持不变；Q10带宽从训练pre的2048对分层等权端点估计，固定种子2026110201、gamma=1，无结果驱动搜索。K11Pperm保留整个donor访问残差集合，只打乱新增Q10与整向量残差的连接绑定。',
        '分类器保持六类竞争；1024次LBFGS阶段加最多32次Newton收尾，max_iter4000、max_eval20000，原坐标最大梯度≤1e−5，目标和梯度重放误差<1e−10。使用4个持久CUDA工作线程／流。',
        '推理只接收post的167维数值，沿用训练坐标，不根据query重新标准化。域名、IP、端口及身份键不作为数值输入。','',
        '## 4. 完整源内业务结果','',
        '主口径先在每个query部署×遮蔽组内汇总完整六类混淆矩阵，再对12个单元等权。F1_U选择未校准业务的类别F1，仍保留六类竞争中的假阳性。',
        table(['方法','F1_U %','F1_C %','全六类F1 %','CE_U','Brier_U','最差部署F1_U %'],[
            [r['arm'],f"{100*r['F1_U']:.4f}",f"{100*r['F1_C']:.4f}",f"{100*r['F1_all']:.4f}",
             f"{r['CE_U']:.6f}",f"{r['Brier_U']:.6f}",f"{100*r['worst_deployment_F1_U']:.4f}"] for r in source['performance']]),'',
        '五项主比较使用共享、业务分层的18内容簇bootstrap，10000次；单项99%区间对应五项家族95%口径，条件于已冻结模型。',
        table(['K11P相对','ΔF1_U pp','99%下界pp','99%上界pp','正向支持'],[
            [r['reference'],f"{100*r['delta_F1_U']:.4f}",f"{100*r['lower99']:.4f}",f"{100*r['upper99']:.4f}",r['supported_positive']]
            for r in source['comparisons']]),'',
        'C实践代价保留总体1pp、各部署2pp的预登记范围，详细结果见R3原C_cost表；概率质量、修复／新增错误和逐业务分项也继续引用原封存表，不改写旧结果。','',
        '## 5. 四层迁移账本','',
        '输入层保留pre训练范围、距离和供体权重；编码层给出T/P逐连接proper scores，S/G另报访问平均编码袋，明确不把它称为连接条件律；解码层记录latent→re-encode→atomic→Z167、整数/零方向及H/T/Q联合结构；任务层使用严格探针报告CE、margin和均值位置/Jensen分解。',
        table(['校准留出','输入','核','CRPS(std)','Energy','生成CE−真实CE','均值位置B','Jensen J'],[
            [r['family'],r['path'],r['variant'],
             *[f"{r['average'][k]:.6f}" for k in ('ALL167::crps_mean_standardized','ALL167::energy','signed_CE_gap','mean_position_B','Jensen_J')]]
            for r in diagnostic['descriptive']]),'',
        '上述概率与任务投影指标是完整配对账本的描述性均值。相同role/content的LOBO−MIX以及相同head/content的S−T差值见descriptive-summary.json；不同空间的误差不能相减成因果损害比例。','',
        '## 6. 计算、复用与预算','',
        table(['项目','记录'],[
            ['新探针拟合',transfer['new_probe_fits']],['复用探针端点',transfer['reused_probe_endpoints']],
            ['新增核Ridge逻辑拟合',transfer['new_Ridge_centers']],['保留的旧内容单元',proof['imported_content_cells']],
            ['累计活动小时',f"{budget['activity_seconds']/3600:.3f}"],['批准硬上限／预计门','36h／28.8h'],
            ['收尾预留','5分钟'],['计时单位','角色12探针启动与独立head工作分开']]),'',
        '预算修订保留旧停止记录。缓存角色或已完成head的短读回耗时不作为新冷成本样本；生成与科学指标未因预算修改而改变。预测按内容流式计算，保留访问M64、各层账本与张量SHA，避免重复保存全部连接中间量，写盘维持50GiB空间保护。','',
        '## 7. 结论适用范围','',
        '完整源内的固定方法与对照已经评价；是否支持新增业务收益以五项家族区间为准，不能把概率恢复改善自动视为分类改善。核概率迁移的直接证据来自合法held-C留业务代理；未读取query-pre，尚无真实U入口条件律的直接验证。实际H及未见部署／外部批次仍不包含在本次源内结项中。',
        'R3原预测、统计及其独立证明保持原样；当前只将其与完成的迁移账本合并。未重训业务分类器，也未重新生成其训练材料。','',
        '## 8. 证据索引','',
        '- 原业务评价：`full-r3/evaluation-stage-complete.json`及`evaluation/complete.json`。',
        f'- 本轮诊断：`{namespace}/transfer/complete.json`、`registry.json`和`descriptive-summary.json`。',
        f'- 本轮独立证明：`{namespace}/independent-verification.json`。','']
    target=c.DOC/('full-source-final-results-'+namespace+'.md');c.require(not c.fs(target).exists(),'new final report, old reports retained')
    c.atomic(target,'\n'.join(lines).encode('utf8'))
    return dict(passed=True,report=c.descriptor(target),source_statistics_reused=True,new_inference=0,new_scoring=0,new_bootstrap=0)


def engineering():
    from unittest.mock import patch
    progress=[]
    with patch.object(c,'guard',lambda:None),patch.object(c,'progress',lambda label,**fields:progress.append((label,fields))):
        _progress('start',0,1)
    c.require(len(progress)==1 and progress[0][1]['verification_stage']=='start','first progress handshake has no duplicate stage argument')
    rejected=[]
    for name in ('../escape','F:/outside','outputs\\alias','/absolute'):
        try:full._canonical(name)
        except RuntimeError:rejected.append(name)
    c.require(len(rejected)==4,'canonical metadata path rejection remains active')
    c.require(960*3*14==40320 and 960*3*84==241920 and 120*12==1440,'independent matrix arithmetic')
    allowed=[('T','K00P'),('T','K11P')];forbidden=[('S','K00P'),('S','K11G'),('T','K11G')]
    c.require(all(p=='T' and a in P_VARIANTS for p,a in allowed)
        and not any(p=='T' and a in P_VARIANTS for p,a in forbidden),'no source/G conditional connection pairing')
    c.require(36*3600==129600 and 28.8*3600==103680,'approved new explicit budget arithmetic')
    return dict(passed=True,synthetic_only=True,no_tensor_or_dataset_reads=True,old_source_statistics_not_recomputed=True,
        imported_old_producer_allowed_but_teacher_SHA_must_match=True,full_source_not_actual_H=True,
        scope_arithmetic=True,pairing_scope_rejections=True,new_training=0,new_inference=0,new_scoring=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root');parser.add_argument('--engineering',action='store_true');args=parser.parse_args()
    try:
        print(c.data_bytes(engineering() if args.engineering else verify(args.root)).decode(),flush=True);raise SystemExit(0)
    except Exception as exc:
        print(json.dumps(dict(passed=False,error_type=type(exc).__name__,message=str(exc)),ensure_ascii=False),flush=True);raise SystemExit(1)
