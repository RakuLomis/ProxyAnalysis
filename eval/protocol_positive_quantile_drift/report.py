"""Post-seal complete reporting. No training or model selection."""
from common import *
from representation import columns
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def table(d): return d.to_markdown(index=False,floatfmt='.6f')


def run():
    require((OUT/'predictions/complete.json').exists(),'All predictions before report labels')
    d=pd.read_parquet(OUT/'scores/scored-visits.parquet'); pooled=pd.read_parquet(OUT/'scores/pooled.parquet')
    cells=pd.read_parquet(OUT/'scores/deployment-mask.parquet'); classes=pd.read_parquet(OUT/'scores/classes.parquet')
    uclasses=classes[classes.apply(lambda r:LABELS.index(r.label) in MASKS[r.group],axis=1)]
    business=uclasses.groupby(['label','arm']).F1.mean().reset_index(); save(business,OUT/'scores/business-U.parquet')
    deploy=cells.groupby(['target','arm'])[['F1_U','F1_C','F1_all','CE','Brier']].mean().reset_index()
    save(deploy,OUT/'scores/deployments.parquet')
    extras=[]; content=[]
    for (target,group,arm),g in d.groupby(['target','group','arm'],sort=True):
        y=truths(g); prob=g[[f'p{j}' for j in range(6)]].to_numpy(); lp=g[[f'logp{j}' for j in range(6)]].to_numpy()
        err=g.prediction.to_numpy()!=y; ce=-lp[np.arange(len(g)),y]; bs=((prob-np.eye(6)[y])**2).sum(1)
        for subset,mask in [('U',np.isin(y,MASKS[group])),('C',~np.isin(y,MASKS[group]))]:
            extras.append(dict(target=target,group=group,arm=arm,subset=subset,CE=float(ce[mask].mean()),Brier=float(bs[mask].mean()),
                errors=int(err[mask].sum()),error_confidence=float(prob[mask&err].max(1).mean()) if (mask&err).any() else 0.,max_CE=float(ce[mask].max())))
        for i,(_,row) in enumerate(g.iterrows()):
            content.append(dict(role_id=row.role_id,visit_id=row.visit_id,target=target,group=group,arm=arm,content_id=row.content_id,label_id=row.label_id,
                correct=bool(not err[i]),CE=float(ce[i]),Brier=float(bs[i]),confidence=float(prob[i].max()),true_probability=float(prob[i,y[i]])))
    probs=pd.DataFrame(extras); save(probs,OUT/'scores/probability-subsets.parquet'); save(pd.DataFrame(content),OUT/'scores/content-visits.parquet')
    cases=[]; geometry=[]
    for r in contract()['roles']:
        q=package(r,'H-post','query').set_index('visit_id')
        for arm in NEW_ARMS:
            rep=next(k for k in REPS if arm.startswith(k+'-')); m=artifact(OUT/'models/outer'/r['id']/(arm+'.pt'))
            x=tensor(q[columns(rep)]); z=(x-m['mu'])/m['scale']
            geometry.append(dict(role_id=r['id'],arm=arm,maximum_abs_standardized=float(z.abs().max()),constant_dimensions=int((m['scale']==1).sum())))
        if r['target']!='shadowsocks' or r['group']!='G1': continue
        scored=d[(d.role_id==r['id'])&d.content_id.isin(['https://www.bing.com/search?q=solar+system+facts','https://www.bing.com/search?q=sourdough+bread+recipe'])]
        for _,row in scored.iterrows():
            arm=row.arm; qq=q.loc[row.visit_id]; y=LABELS.index(row.label_id)
            cases.append(dict(role_id=r['id'],arm=arm,visit_id=row.visit_id,content_id=row.content_id,F=int(qq.F),
                zero_U_down_fraction=float(qq['p0_U_down']),Fpos_U_down=int(qq['Fpos_U_down']),
                ALL_U_down_P50=float(qq[columns('Z167-ALL')[127]]),POS_U_down_P50=float(qq[columns('Z167-POS')[127]]),
                correct=bool(row.prediction==y),prediction=int(row.prediction),true_probability=float(row['p'+str(y)]),CE=float(-row['logp'+str(y)])))
    save(pd.DataFrame(cases),OUT/'scores/known-zero-cases.parquet'); save(pd.DataFrame(geometry),OUT/'scores/input-geometry.parquet')
    primary=pd.DataFrame(read(OUT/'scores/primary.json')['comparisons']); exploratory=pd.DataFrame(read(OUT/'scores/exploratory.json')['comparisons'])
    probmean=probs.groupby(['arm','subset'])[['CE','Brier','error_confidence','max_CE']].mean().reset_index()
    # CPU-only plotting; no re-fitting.
    fig,ax=plt.subplots(figsize=(10,5)); ax.barh(pooled.arm,pooled.F1_U); ax.set_xlabel('F1_U (deployment/mask equally weighted)'); fig.tight_layout()
    fp=writable(DOC/'figures/f1-u.png'); fig.savefig(fp,dpi=180); plt.close(fig)
    for name,frame in [('pooled',pooled),('primary',primary),('exploratory',exploratory),('deployments',deploy),('business-U',business),('probability-subsets',probmean),('known-zero-cases',pd.DataFrame(cases))]:
        textfile(DOC/'tables'/(name+'.md'),table(frame)+'\n')
    cost=read(OUT/'scores/C-cost.json'); ledger=read(OUT/'cost-ledger.json') if (OUT/'cost-ledger.json').exists() else {}
    body='# PQ2完整实验报告\n\n## 状态与范围\n\n60角色完整内部评价；四TCP部署、480访问、30全局内容、23566对共同有效连接。分类单位为访问；不是外部盲测。源内先导只验工程、权限和预算；下表为全模型和全预测封存后的H-post正式评价。\n\n'
    body+='## 表示与训练\n\nZ167-ALL=H107+原无条件Q60；Z167-POS=H107+正支撑Q60。零质量已在H96首箱，全零正支撑使用预登记0占位。两个表示各S/RawPre/P/G四臂；120个最终P/G映射只读复用，167维尺度/CORAL与LR新拟合。small为CORAL槽10%，总CE质量1/30；每类质量1/6。t仅用固定源内内容query选择，small共享同表示S的选择。CUDA float64、原W上L2、bias不惩罚，原梯度门1e-5、目标/梯度重放门1e-10。\n\n'
    body+='## 总体结果\n\n'+table(pooled)+'\n\n![F1_U](figures/f1-u.png)\n\n## 四项主比较\n\n'+table(primary)+'\n\n30全局内容按六类分层共享bootstrap 10000次；四项Bonferroni 98.75%区间，条件于固定模型。旧PQ1区间不改。\n\n'
    body+='## 表示解释性比较\n\n'+table(exploratory)+'\n\n95%区间仅探索性；交互见scores/exploratory.json。不能从最好分项事后更换主候选。\n\n'
    body+='## 分部署\n\n'+table(deploy)+'\n\n## 分业务U\n\n'+table(business.pivot(index='label',columns='arm',values='F1').reset_index())+'\n\n'
    body+='## U/C概率质量\n\n'+table(probmean)+'\n\n## 已知零阈值病例（全部保留）\n\n'+table(pd.DataFrame(cases))+'\n\n'
    body+='## C实践代价\n\n```json\n'+json.dumps(cost,ensure_ascii=False,indent=2)+'\n```\n\n门为总体1个百分点、单部署2个百分点；点估计实践筛查不是非劣效证明。\n\n'
    body+='## 共同真值恢复与计算量\n\n见[共同真值LOCO报告](common-truth-loco-report.md)。1920个C-only LOCO Ridge，不将原P/G不同目标MSE混称共同真值。新LR为960个内层选择+480个最终模型，另记20个工程重放拟合；先导兼容端点计入总数。源内梯度/恢复不要求先赢，完整业务由上表裁决。\n\n'
    body+='## 结论边界\n\n正支撑排除的是固定正分布下零质量跨阈值导致分位数归零，不排除支撑集合改变、小支撑、Max及标准化外推。保留H107不保证保留旧决策边界。必要可行统计不是合法TCP会话生成，条件中心不是经概率覆盖验证的核。P/G控制对应精细程度和目标离散性，不是纯flow身份的信息量。历史H已反复分析，区间不含重训练变异；观测依赖离线关联共同连接和browser窗口，不等于无索引在线、异批次或未知协议验证。所有异常、负向和不确定结果保留，不按本轮H重新调参。\n'
    textfile(DOC/'complete-report.md',body)
    write(OUT/'report-complete.json',dict(passed=True,report_sha256=sha(DOC/'complete-report.md'),new_LR=1440,LOCO_Ridge=1920,engineering_LR=20,history_unchanged=True))
