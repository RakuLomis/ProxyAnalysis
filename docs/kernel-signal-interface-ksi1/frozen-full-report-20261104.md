# KSI1：完整120任务冻结接口诊断报告

日期：2026-11-04。本报告补全冻结预测、实际M8原训练风险及精确端点变化；未继续局部隐式导数资格修补，未启动A1或新训练。

## 1. 执行范围与样本单位

|项目|值|
|---|---|
|执行完成|True|
|状态|frozen120-complete|
|累计活动秒|2976.5285|
|源内任务|120|
|原固定先导任务|12|
|冻结预测行|8640|
|每项比较的角色×访问事件|2880|
|不同真实query访问|288|
|不同query内容|18|
|输入摘要|outputs/kernel-signal-interface-ksi1/run-01/frozen-full/report-repair-r1/summary.json|
|输入摘要SHA|e6ea67231a684567bad70e61373a5582077b9621221e1d81ccbc62eca73361c8|

120任务结果与原12任务先导分别保留。8640条预测来自三臂，每项比较为2880个重复角色×访问事件；独立支持仍仅288次不同访问、18个内容，不能把角色、遮蔽或重复预测当作新增独立样本。

## 2. P1：冻结真实query上的完整传递账本

保留三项比较K11P−K00P、K11Pperm−K00P、K11P−K11Pperm；all/U/C均在完整六类竞争下评价。CE变化为候选−参照，负值较好；gross改善和损害分别统计，避免均值掩盖错误翻转。

|候选|参照|子集|事件|修复|新增错误|ΔCE|ΔBrier|Δmargin|gross改善|gross损害|
|---|---|---|---|---|---|---|---|---|---|---|
|K11P|K00P|all|2880|21|29|-0.007187666|-0.0020738022|0.047287173|94.438773|73.738295|
|K11P|K00P|U|960|9|17|-0.014481771|-0.0017523832|0.041099935|47.137259|33.234759|
|K11P|K00P|C|1920|12|12|-0.0035406135|-0.0022345118|0.050380792|47.301514|40.503536|
|K11Pperm|K00P|all|2880|16|20|-0.0038198682|0.00024288834|0.0038714093|71.126491|60.125271|
|K11Pperm|K00P|U|960|6|13|-0.0060521041|0.0024769017|0.0057375976|35.886015|30.075995|
|K11Pperm|K00P|C|1920|10|7|-0.0027037503|-0.00087411834|0.0029383152|35.240476|30.049275|
|K11P|K11Pperm|all|2880|28|32|-0.0033677978|-0.0023166906|0.043415764|95.225862|85.526605|
|K11P|K11Pperm|U|960|13|14|-0.0084296669|-0.0042292849|0.035362337|48.019758|39.927278|
|K11P|K11Pperm|C|1920|15|18|-0.0008368632|-0.0013603934|0.047442477|47.206104|45.599327|

### 错误状态与CE变化来源

|candidate|reference|subset|transition|events|gross_CE_improvement_sum|gross_CE_damage_sum|net_CE_improvement_sum|
|---|---|---|---|---|---|---|---|
|K11P|K00P|all|correct_to_correct|2418|26.494067030654918|17.497610490663227|8.996456539991689|
|K11P|K00P|all|wrong_to_wrong|412|61.161679024492365|48.769570411765116|12.392108612727247|
|K11P|K00P|all|wrong_to_correct|21|6.704675924552211|0.0|6.704675924552211|
|K11P|K00P|all|correct_to_wrong|29|0.07835073830167139|7.471113735648055|-7.392762997346384|
|K11P|K00P|U|correct_to_correct|706|11.73088343760777|7.629585095455772|4.101298342152001|
|K11P|K00P|U|wrong_to_wrong|228|33.19528857533501|21.77846181788138|11.416826757453642|
|K11P|K00P|U|wrong_to_correct|9|2.2110867177351903|0.0|2.2110867177351903|
|K11P|K00P|U|correct_to_wrong|17|0.0|3.826711624573373|-3.826711624573373|
|K11P|K00P|C|correct_to_correct|1712|14.763183593047145|9.868025395207457|4.895158197839689|
|K11P|K00P|C|wrong_to_wrong|184|27.96639044915735|26.99110859388374|0.9752818552736078|
|K11P|K00P|C|wrong_to_correct|12|4.493589206817021|0.0|4.493589206817021|
|K11P|K00P|C|correct_to_wrong|12|0.07835073830167139|3.6444021110746814|-3.5660513727730105|
|K11Pperm|K00P|all|correct_to_correct|2427|16.772426145629975|18.479325292824303|-1.7068991471943298|
|K11Pperm|K00P|all|wrong_to_wrong|417|51.67977131168264|37.37453870712842|14.30523260455422|
|K11Pperm|K00P|all|wrong_to_correct|16|2.6742935554145277|0.0|2.6742935554145277|
|K11Pperm|K00P|all|correct_to_wrong|20|0.0|4.271406507329281|-4.271406507329281|
|K11Pperm|K00P|U|correct_to_correct|710|6.898774907449968|8.188436203355948|-1.2896612959059794|
|K11Pperm|K00P|U|wrong_to_wrong|231|28.492065379800003|19.025967542725063|9.466097837074942|
|K11Pperm|K00P|U|wrong_to_correct|6|0.49517483609337243|0.0|0.49517483609337243|
|K11Pperm|K00P|U|correct_to_wrong|13|0.0|2.8615914223430607|-2.8615914223430607|
|K11Pperm|K00P|C|correct_to_correct|1717|9.873651238180006|10.290889089468358|-0.41723785128835034|
|K11Pperm|K00P|C|wrong_to_wrong|186|23.187705931882633|18.348571164403353|4.839134767479279|
|K11Pperm|K00P|C|wrong_to_correct|10|2.1791187193211554|0.0|2.1791187193211554|
|K11Pperm|K00P|C|correct_to_wrong|7|0.0|1.409815084986219|-1.409815084986219|
|K11P|K11Pperm|all|correct_to_correct|2411|27.877320915739418|17.116732294249054|10.760588621490367|
|K11P|K11Pperm|all|wrong_to_wrong|409|56.730131359086485|59.43683128952229|-2.7066999304358|
|K11P|K11Pperm|all|wrong_to_correct|28|10.592858966006926|0.0|10.592858966006926|
|K11P|K11Pperm|all|correct_to_wrong|32|0.025550934873643683|8.973041017455511|-8.947490082581865|
|K11P|K11Pperm|U|correct_to_correct|702|13.359775504908736|7.502216677114996|5.857558827793742|
|K11P|K11Pperm|U|wrong_to_wrong|231|31.78328551135253|30.52770682088423|1.255578690468301|
|K11P|K11Pperm|U|wrong_to_correct|13|2.8766971504704264|0.0|2.8766971504704264|
|K11P|K11Pperm|U|correct_to_wrong|14|0.0|1.8973544308842851|-1.8973544308842851|
|K11P|K11Pperm|C|correct_to_correct|1709|14.517545410830682|9.614515617134057|4.903029793696626|
|K11P|K11Pperm|C|wrong_to_wrong|178|24.94684584773396|28.909124468638066|-3.9622786209040988|
|K11P|K11Pperm|C|wrong_to_correct|15|7.7161618155365|0.0|7.7161618155365|
|K11P|K11Pperm|C|correct_to_wrong|18|0.025550934873643683|7.075686586571225|-7.050135651697581|

### 完整六类中的U/C错误方向

|candidate|reference|endpoint|events|U_to_C|C_to_U|U_to_other_U|C_to_other_C|
|---|---|---|---|---|---|---|---|
|K11P|K00P|reference|2880|232|65|5|131|
|K11P|K00P|candidate|2880|240|63|5|133|
|K11Pperm|K00P|reference|2880|232|65|5|131|
|K11Pperm|K00P|candidate|2880|239|66|5|127|
|K11P|K11Pperm|reference|2880|239|66|5|127|
|K11P|K11Pperm|candidate|2880|240|63|5|133|

### 按真实query部署分项

|candidate|reference|query_deployment|is_U|events|repaired|new_error|mean_delta_CE|mean_delta_Brier|mean_delta_margin|
|---|---|---|---|---|---|---|---|---|---|
|K11P|K00P|vless|True|240|4|5|0.006365810463329388|-0.0009029463305301688|-0.0029181504027807003|
|K11P|K00P|vless|False|480|6|3|-0.0006197462372719793|-0.0030325940635422565|0.04638301855915054|
|K11P|K00P|vmess|False|480|3|6|-0.007760367936831566|-0.0031952674884446865|0.10269460700742955|
|K11P|K00P|vmess|True|240|2|2|-0.057395803627162886|-0.012242959509265324|0.12144862458446039|
|K11P|K00P|trojan|False|480|3|2|-0.01616967963664011|-0.0057745305535563335|0.050247180080462035|
|K11P|K00P|trojan|True|240|1|4|-0.017848561914715805|-0.0015112450035832579|0.08912891527523066|
|K11P|K00P|shadowsocks|True|240|2|6|0.010951470942018234|0.0076476181513109006|-0.043259649183518205|
|K11P|K00P|shadowsocks|False|480|0|1|0.01038733987916593|0.0030643450740869384|0.002198361197246146|
|K11Pperm|K00P|vless|True|240|1|4|-0.013934080866232683|0.0016714380205185872|0.02510399986337477|
|K11Pperm|K00P|vless|False|480|2|2|-0.004757794482901469|0.0005175640251409489|0.016498141214505664|
|K11Pperm|K00P|vmess|False|480|2|2|-0.004518762437697425|-0.001302818310438147|0.010175147289973424|
|K11Pperm|K00P|vmess|True|240|1|2|-0.013904998435716458|0.005501995031821941|0.015090352055184435|
|K11Pperm|K00P|trojan|False|480|3|3|0.0031324148322840334|0.001553441330453345|-0.016930502677550138|
|K11Pperm|K00P|trojan|True|240|1|1|0.010982478670406914|0.004099904971289949|-0.019763545568355256|
|K11Pperm|K00P|shadowsocks|True|240|3|6|-0.007351815847288081|-0.0013657312420541968|0.0025195839559423246|
|K11Pperm|K00P|shadowsocks|False|480|3|0|-0.004670859058614024|-0.0042646603886332774|0.0020104748862273952|
|K11P|K11Pperm|vless|True|240|6|4|0.02029989132956207|-0.002574384351048756|-0.028022150266155465|
|K11P|K11Pperm|vless|False|480|7|4|0.004138048245629489|-0.003550158088683207|0.02988487734464488|
|K11P|K11Pperm|vmess|False|480|4|7|-0.0032416054991341427|-0.0018924491780065395|0.09251945971745613|
|K11P|K11Pperm|vmess|True|240|3|2|-0.04349080519144642|-0.017744954541087262|0.10635827252927596|
|K11P|K11Pperm|trojan|False|480|4|3|-0.01930209446892415|-0.007327971884009678|0.06717768275801218|
|K11P|K11Pperm|trojan|True|240|2|5|-0.02883104058512272|-0.005611149974873207|0.10889246084358592|
|K11P|K11Pperm|shadowsocks|True|240|2|3|0.018303286789306313|0.0090133493933651|-0.045779233139460536|
|K11P|K11Pperm|shadowsocks|False|480|0|4|0.015058198937779954|0.007329005462720215|0.00018788631101875248|

### 按业务类别分项

|candidate|reference|true_class|is_U|events|repaired|new_error|mean_delta_CE|mean_delta_Brier|mean_delta_margin|
|---|---|---|---|---|---|---|---|---|---|
|K11P|K00P|4|True|160|2|2|-0.0013397725129056918|0.0007771417399267348|0.021349142813066723|
|K11P|K00P|1|False|320|3|4|-0.008603865890456506|-0.00477049090085825|0.029307909224609317|
|K11P|K00P|5|False|320|3|0|-0.004401278407349986|-0.0027375850697783253|0.0229055627576362|
|K11P|K00P|0|False|320|1|4|-0.004320667071420819|-0.002208036369928594|0.03521109190947844|
|K11P|K00P|3|False|320|0|2|-0.007698158064714228|0.00039418415163506546|0.03875171575524304|
|K11P|K00P|2|True|160|0|0|-0.03522946349367291|-0.014911369245564738|0.16299483328282033|
|K11P|K00P|4|False|320|3|1|-0.006078497678487751|-0.001211173354263078|0.07303001669466662|
|K11P|K00P|0|True|160|2|2|-0.04110580713509499|-0.007023640270794255|0.011784620706898931|
|K11P|K00P|3|True|160|0|6|-0.00735292096989325|0.0015273239390055184|0.030873159936193807|
|K11P|K00P|2|False|320|2|1|0.009858786215062702|-0.0028739690039913243|0.10307845392479878|
|K11P|K00P|1|True|160|3|6|0.01339716437682385|0.01672487493285101|0.012682984845200699|
|K11P|K00P|5|True|160|2|1|-0.015259826470053611|-0.007608630133526037|0.006914868825907759|
|K11Pperm|K00P|4|True|160|1|1|0.006907678693079722|0.006481779386912171|-0.017392589710223533|
|K11Pperm|K00P|1|False|320|1|4|-0.0011943273132449736|0.0009757190063986527|0.0037480499803131126|
|K11Pperm|K00P|5|False|320|1|1|0.003049975414561575|0.0007644445292969957|0.003999092027973511|
|K11Pperm|K00P|0|False|320|3|2|-0.014912167574859945|-0.0058474372640060805|0.002772350487739402|
|K11Pperm|K00P|3|False|320|2|0|-0.005475842605278546|-0.002212340242418029|0.011252362288619052|
|K11Pperm|K00P|2|True|160|0|0|-0.019925888531554466|-0.0039006869155122407|0.05397191129961219|
|K11Pperm|K00P|4|False|320|1|0|0.0001204221446669488|0.0015200789404622138|0.0012132073427172652|
|K11Pperm|K00P|0|True|160|1|4|0.008428704799649207|0.013166358440024594|-0.02695427627479195|
|K11Pperm|K00P|3|True|160|1|1|-0.01115647258524686|-0.0029977639883812086|0.00528492606500882|
|K11Pperm|K00P|2|False|320|2|0|0.002189438213761612|-0.00044517498494944867|-0.005355171057627829|
|K11Pperm|K00P|1|True|160|2|6|-0.013558436207993666|0.007346848216896265|0.019579366979442663|
|K11Pperm|K00P|5|True|160|1|1|-0.007008210886179392|-0.0052351249675751605|-6.375289982877286e-05|
|K11P|K11Pperm|4|True|160|2|2|-0.008247451205985416|-0.005704637646985434|0.03874173252329026|
|K11P|K11Pperm|1|False|320|6|4|-0.0074095385772115305|-0.005746209907256903|0.025559859244296206|
|K11P|K11Pperm|5|False|320|3|0|-0.00745125382191156|-0.003502029599075321|0.018906470729662696|
|K11P|K11Pperm|0|False|320|3|7|0.010591500503439122|0.0036394008940774853|0.03243874142173904|
|K11P|K11Pperm|3|False|320|0|4|-0.002222315459435682|0.002606524394053094|0.027499353466623987|
|K11P|K11Pperm|2|True|160|0|0|-0.01530357496211844|-0.011010682330052498|0.10902292198320813|
|K11P|K11Pperm|4|False|320|2|1|-0.006198919823154699|-0.0027312522947252915|0.07181680935194937|
|K11P|K11Pperm|0|True|160|4|1|-0.0495345119347442|-0.020189998710818852|0.03873889698169088|
|K11P|K11Pperm|3|True|160|0|6|0.0038035516153536162|0.004525087927386727|0.025588233871184984|
|K11P|K11Pperm|2|False|320|1|2|0.007669348001301086|-0.002428794019041875|0.10843362498242662|
|K11P|K11Pperm|1|True|160|4|3|0.026955600584817507|0.00937802671595474|-0.006896382134241966|
|K11P|K11Pperm|5|True|160|3|2|-0.00825161558387422|-0.002373505165950875|0.006978621725736533|

### 内容、角色与margin的完整附件

全部内容与角色分项、margin跨界和竞争类别变化已保留在下列完整CSV；没有只保留有利内容，也没有对内容行执行新的显著性选择。

- [CE-change-by-transition.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/P1/CE-change-by-transition.csv)
- [by-content_id.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/P1/by-content_id.csv)
- [by-mask.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/P1/by-mask.csv)
- [by-query_deployment.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/P1/by-query_deployment.csv)
- [by-scope_id.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/P1/by-scope_id.csv)
- [by-true_class.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/P1/by-true_class.csv)
- [competition-flows.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/P1/competition-flows.csv)
- [margin-crossings.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/P1/margin-crossings.csv)

## 3. P2：实际M8材料的3×3原风险交叉表

下表对每个“冻结模型×训练材料”组合等权汇总角色；使用原sample_mass、原槽位和原L2，不额外除以行数、视图数或类别数。模型与材料分开，不能把在自身材料上的低风险解释为真实post泛化。

|冻结模型|材料|角色数|原总目标均值|带权CE均值|原L2均值|N槽CE均值|
|---|---|---|---|---|---|---|
|K00P|K00P|120|0.12518198|0.064755073|0.060426906|0.017607298|
|K00P|K11P|120|0.1280216|0.067594696|0.060426906|0.020446922|
|K00P|K11Pperm|120|0.1276067|0.067179797|0.060426906|0.020032022|
|K11P|K00P|120|0.13285407|0.072711982|0.060142083|0.026642003|
|K11P|K11P|120|0.122703|0.062560919|0.060142083|0.016490939|
|K11P|K11Pperm|120|0.13298107|0.072838987|0.060142083|0.026769008|
|K11Pperm|K00P|120|0.12759708|0.067163915|0.060433168|0.020008234|
|K11Pperm|K11P|120|0.12807066|0.067637491|0.060433168|0.02048181|
|K11Pperm|K11Pperm|120|0.12515319|0.064720022|0.060433168|0.017564341|

### N槽原质量差异

N槽变化按原N槽质量进入原风险。normalized_N_equivalence_error只核对归一化表示与原质量换算的一致性，不把N槽归一化风险代替总风险。完整槽位质量、梯度及块梯度见附件。

|材料臂|角色数|原N槽CE|新N槽CE|N槽ΔCE|质量换算误差|
|---|---|---|---|---|---|
|K11P|120|0.017607298|0.020446922|0.0028396237|4.4219129e-17|
|K11Pperm|120|0.017607298|0.020032022|0.0024247242|4.3158672e-17|

## 4. 精确端点变化与固定竞争margin块贡献

每个角色保留24×3条精确端点比较，分别记录真实CE、实际最高竞争类别margin、相对参照冻结竞争类别的margin，以及H96/T11/Q60/bias的精确线性贡献。块贡献之和核对固定竞争margin变化；最高竞争类别改变时，不能把固定竞争margin变化直接当作实际margin变化。

这些是冻结端点的算术分解，不是隐式影响函数、因果归因或训练干预。块贡献可以解释分数由哪些坐标产生，不能证明替换该块或压缩其散布会改善业务。

|附件|完整记录数|
|---|---|
|training-risk-cross-matrix|1080|
|training-slot-gradients|1440|
|material-gradient-changes|240|
|query-exact-endpoint-changes|8640|
|query-comparison-summary|1080|

- [training-risk-cross-matrix.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/report-tables/training-risk-cross-matrix.csv)
- [training-slot-gradients.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/report-tables/training-slot-gradients.csv)
- [material-gradient-changes.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/report-tables/material-gradient-changes.csv)
- [query-exact-endpoint-changes.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/report-tables/query-exact-endpoint-changes.csv)
- [query-comparison-summary.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/report-tables/query-comparison-summary.csv)
- [frozen-parameter-changes.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/report-tables/frozen-parameter-changes.csv)
- [original-risk-replay-audits.csv](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/kernel-signal-interface-ksi1/run-01/frozen-full/report-tables/original-risk-replay-audits.csv)

## 5. 与旧导数先导的关系及结论边界

原导数先导0/144、SR1细中心120/144与原冻结中心85/144分别封存，均未改写。本轮不以合格导数子集代表全矩阵，不对剩余方向重新设步长或放宽门，也不使用局部近似替代这里的精确端点差。

本轮可定位核变化是否进入实际M8训练风险、是否改变真实query边界，以及改善与损害集中在哪些部署、业务和内容；恢复更好、训练风险更低和真实query分类改善是三个不同命题。观察性对应不能唯一识别原因；后续若提出A1，只能单独登记一个受控干预并保持必要控制。

未读取实际H、query-pre或目标U训练数值；未重新训练模型、拟合新核、推理新模型或重做bootstrap。原模型与全部历史分数保持不变。

## 6. 工程、计时、CUDA与权限

### timings

```json
[
  {
    "phase": "F0-authentication",
    "seconds": 1.9418321999255568
  },
  {
    "phase": "F1-engineering",
    "seconds": 0.690443400060758
  },
  {
    "phase": "F2-full-frozen-prediction-ledger",
    "seconds": 1.311522000003606
  },
  {
    "phase": "F3-all120-training-side-frozen-risk",
    "seconds": 68.60994430002756
  },
  {
    "phase": "F4-all120-exact-endpoint-query",
    "seconds": 75.02714799996465
  }
]
```

### gpu

```json
{
  "all": {
    "memory_peak_MiB": 1571.0,
    "power_mean_W": 23.290000000000003,
    "samples": 134,
    "utilization_max": 80.0,
    "utilization_mean": 25.544776119402986
  },
  "device_level_not_process_exclusive": true,
  "errors": 0,
  "fit": {
    "memory_peak_MiB": 1571.0,
    "power_mean_W": 24.185,
    "samples": 62,
    "utilization_max": 79.0,
    "utilization_mean": 25.129032258064516
  },
  "sample_interval_seconds": 1.0
}
```

### permissions

```json
{
  "H_reads": 0,
  "existing_prediction_reads": 1,
  "material_tensor_reads": 240,
  "model_tensor_reads": 720,
  "new_generation": 0,
  "query_pre_reads": 0,
  "source_query_post_reads": 120,
  "target_U_training_numeric_reads": 0,
  "training_role_reads": 240
}
```

## 7. 完整角色清单

|角色|风险格数|精确query比较行|新拟合|H读取|
|---|---|---|---|---|
|source/f0/shadowsocks/G0/i0/vless|9|72|0|0|
|source/f0/shadowsocks/G0/i1/vless|9|72|0|0|
|source/f0/shadowsocks/G1/i0/vless|9|72|0|0|
|source/f0/shadowsocks/G1/i1/vless|9|72|0|0|
|source/f0/shadowsocks/G2/i0/vless|9|72|0|0|
|source/f0/shadowsocks/G2/i1/vless|9|72|0|0|
|source/f0/vless/G0/i0/trojan|9|72|0|0|
|source/f0/vless/G0/i1/trojan|9|72|0|0|
|source/f0/vless/G1/i0/trojan|9|72|0|0|
|source/f0/vless/G1/i1/trojan|9|72|0|0|
|source/f0/vless/G2/i0/trojan|9|72|0|0|
|source/f0/vless/G2/i1/trojan|9|72|0|0|
|source/f0/trojan/G0/i0/vmess|9|72|0|0|
|source/f0/trojan/G0/i1/vmess|9|72|0|0|
|source/f0/trojan/G1/i0/vmess|9|72|0|0|
|source/f0/trojan/G1/i1/vmess|9|72|0|0|
|source/f0/trojan/G2/i0/vmess|9|72|0|0|
|source/f0/trojan/G2/i1/vmess|9|72|0|0|
|source/f0/vmess/G0/i0/shadowsocks|9|72|0|0|
|source/f0/vmess/G0/i1/shadowsocks|9|72|0|0|
|source/f0/vmess/G1/i0/shadowsocks|9|72|0|0|
|source/f0/vmess/G1/i1/shadowsocks|9|72|0|0|
|source/f0/vmess/G2/i0/shadowsocks|9|72|0|0|
|source/f0/vmess/G2/i1/shadowsocks|9|72|0|0|
|source/f1/shadowsocks/G0/i0/vless|9|72|0|0|
|source/f1/shadowsocks/G0/i1/vless|9|72|0|0|
|source/f1/shadowsocks/G1/i0/vless|9|72|0|0|
|source/f1/shadowsocks/G1/i1/vless|9|72|0|0|
|source/f1/shadowsocks/G2/i0/vless|9|72|0|0|
|source/f1/shadowsocks/G2/i1/vless|9|72|0|0|
|source/f1/vless/G0/i0/trojan|9|72|0|0|
|source/f1/vless/G0/i1/trojan|9|72|0|0|
|source/f1/vless/G1/i0/trojan|9|72|0|0|
|source/f1/vless/G1/i1/trojan|9|72|0|0|
|source/f1/vless/G2/i0/trojan|9|72|0|0|
|source/f1/vless/G2/i1/trojan|9|72|0|0|
|source/f1/trojan/G0/i0/vmess|9|72|0|0|
|source/f1/trojan/G0/i1/vmess|9|72|0|0|
|source/f1/trojan/G1/i0/vmess|9|72|0|0|
|source/f1/trojan/G1/i1/vmess|9|72|0|0|
|source/f1/trojan/G2/i0/vmess|9|72|0|0|
|source/f1/trojan/G2/i1/vmess|9|72|0|0|
|source/f1/vmess/G0/i0/shadowsocks|9|72|0|0|
|source/f1/vmess/G0/i1/shadowsocks|9|72|0|0|
|source/f1/vmess/G1/i0/shadowsocks|9|72|0|0|
|source/f1/vmess/G1/i1/shadowsocks|9|72|0|0|
|source/f1/vmess/G2/i0/shadowsocks|9|72|0|0|
|source/f1/vmess/G2/i1/shadowsocks|9|72|0|0|
|source/f2/shadowsocks/G0/i0/vless|9|72|0|0|
|source/f2/shadowsocks/G0/i1/vless|9|72|0|0|
|source/f2/shadowsocks/G1/i0/vless|9|72|0|0|
|source/f2/shadowsocks/G1/i1/vless|9|72|0|0|
|source/f2/shadowsocks/G2/i0/vless|9|72|0|0|
|source/f2/shadowsocks/G2/i1/vless|9|72|0|0|
|source/f2/vless/G0/i0/trojan|9|72|0|0|
|source/f2/vless/G0/i1/trojan|9|72|0|0|
|source/f2/vless/G1/i0/trojan|9|72|0|0|
|source/f2/vless/G1/i1/trojan|9|72|0|0|
|source/f2/vless/G2/i0/trojan|9|72|0|0|
|source/f2/vless/G2/i1/trojan|9|72|0|0|
|source/f2/trojan/G0/i0/vmess|9|72|0|0|
|source/f2/trojan/G0/i1/vmess|9|72|0|0|
|source/f2/trojan/G1/i0/vmess|9|72|0|0|
|source/f2/trojan/G1/i1/vmess|9|72|0|0|
|source/f2/trojan/G2/i0/vmess|9|72|0|0|
|source/f2/trojan/G2/i1/vmess|9|72|0|0|
|source/f2/vmess/G0/i0/shadowsocks|9|72|0|0|
|source/f2/vmess/G0/i1/shadowsocks|9|72|0|0|
|source/f2/vmess/G1/i0/shadowsocks|9|72|0|0|
|source/f2/vmess/G1/i1/shadowsocks|9|72|0|0|
|source/f2/vmess/G2/i0/shadowsocks|9|72|0|0|
|source/f2/vmess/G2/i1/shadowsocks|9|72|0|0|
|source/f3/shadowsocks/G0/i0/vless|9|72|0|0|
|source/f3/shadowsocks/G0/i1/vless|9|72|0|0|
|source/f3/shadowsocks/G1/i0/vless|9|72|0|0|
|source/f3/shadowsocks/G1/i1/vless|9|72|0|0|
|source/f3/shadowsocks/G2/i0/vless|9|72|0|0|
|source/f3/shadowsocks/G2/i1/vless|9|72|0|0|
|source/f3/vless/G0/i0/trojan|9|72|0|0|
|source/f3/vless/G0/i1/trojan|9|72|0|0|
|source/f3/vless/G1/i0/trojan|9|72|0|0|
|source/f3/vless/G1/i1/trojan|9|72|0|0|
|source/f3/vless/G2/i0/trojan|9|72|0|0|
|source/f3/vless/G2/i1/trojan|9|72|0|0|
|source/f3/trojan/G0/i0/vmess|9|72|0|0|
|source/f3/trojan/G0/i1/vmess|9|72|0|0|
|source/f3/trojan/G1/i0/vmess|9|72|0|0|
|source/f3/trojan/G1/i1/vmess|9|72|0|0|
|source/f3/trojan/G2/i0/vmess|9|72|0|0|
|source/f3/trojan/G2/i1/vmess|9|72|0|0|
|source/f3/vmess/G0/i0/shadowsocks|9|72|0|0|
|source/f3/vmess/G0/i1/shadowsocks|9|72|0|0|
|source/f3/vmess/G1/i0/shadowsocks|9|72|0|0|
|source/f3/vmess/G1/i1/shadowsocks|9|72|0|0|
|source/f3/vmess/G2/i0/shadowsocks|9|72|0|0|
|source/f3/vmess/G2/i1/shadowsocks|9|72|0|0|
|source/f4/shadowsocks/G0/i0/vless|9|72|0|0|
|source/f4/shadowsocks/G0/i1/vless|9|72|0|0|
|source/f4/shadowsocks/G1/i0/vless|9|72|0|0|
|source/f4/shadowsocks/G1/i1/vless|9|72|0|0|
|source/f4/shadowsocks/G2/i0/vless|9|72|0|0|
|source/f4/shadowsocks/G2/i1/vless|9|72|0|0|
|source/f4/vless/G0/i0/trojan|9|72|0|0|
|source/f4/vless/G0/i1/trojan|9|72|0|0|
|source/f4/vless/G1/i0/trojan|9|72|0|0|
|source/f4/vless/G1/i1/trojan|9|72|0|0|
|source/f4/vless/G2/i0/trojan|9|72|0|0|
|source/f4/vless/G2/i1/trojan|9|72|0|0|
|source/f4/trojan/G0/i0/vmess|9|72|0|0|
|source/f4/trojan/G0/i1/vmess|9|72|0|0|
|source/f4/trojan/G1/i0/vmess|9|72|0|0|
|source/f4/trojan/G1/i1/vmess|9|72|0|0|
|source/f4/trojan/G2/i0/vmess|9|72|0|0|
|source/f4/trojan/G2/i1/vmess|9|72|0|0|
|source/f4/vmess/G0/i0/shadowsocks|9|72|0|0|
|source/f4/vmess/G0/i1/shadowsocks|9|72|0|0|
|source/f4/vmess/G1/i0/shadowsocks|9|72|0|0|
|source/f4/vmess/G1/i1/shadowsocks|9|72|0|0|
|source/f4/vmess/G2/i0/shadowsocks|9|72|0|0|
|source/f4/vmess/G2/i1/shadowsocks|9|72|0|0|
