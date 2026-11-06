# GCA1：生成—真实任务类别竞争一致性——完整冻结诊断报告

日期：2026-11-04。覆盖120个合法源内任务。本轮复用NLS1分数，不训练、不生成、不做新query前向，不新增F1或bootstrap；实际H及query-pre未读取。

## 1. 研究问题与范围

检查生成N上增加的具体错类梯度质量，是否对应同角色/业务真实query的竞争类型，以及实际A0/A1终态边界如何变化。类对重合、冻结点压力和终态变化分别描述，不合并成因果结论。

|stage|roles|N_forward_calls|N_rows|pair_rows|query|
|---|---|---|---|---|---|
|固定工程先导|12|60|69120|5400|未读取|
|完整冻结诊断|120|600|691200|54000|复用封存分数|

每role五个物理组合：三核自身A0接收器，以及共同K00接收器上的K11/PERM。K00自身为共同接收器参照时精确复用，未增加第六次前向。每组合1152行＝144父访问×M8，两温度从同一logits计算。

54000训练pair行含all/correct/wrong三层；仅all层18000行进入对齐，形成3600个role×组合×业务组。七管线20160评分行仅18内容、288不同访问；五项端点比较14400事件、五错类margin72000行，均不是新增独立样本。

## 2. 定义与接收器隔离

$$p_\tau=softmax(z/\tau),\quad r_{\tau,k}=softmax(z_{-y}/\tau)_k,\quad a_{\tau,ik}=w_i p_{\tau,ik},\quad\Delta a_{ik}=w_i(p_{0.25,ik}-p_{1,ik}).$$

冻结θ时正温度不改变预测或最高错类身份；条件份额r变大不等于实际a增强。参数梯度还乘输入并跨行抵消，不能用总范数代替逐行压力。

$$A^+_{yk}=\sum_i\max(\Delta a_{ik},0),\quad P_k=A^+_{yk}/\sum_{j\ne y}A^+_{yj},\quad Overlap(P,Q)=\sum_{k\ne y}\min(P_k,Q_k).$$

主Q为同一A0接收器的全部真实query平均错类条件份额。A−及条件错误Qerr是补充，JS用自然对数。零正增加或零真实错误保留NA，不加epsilon，不按压力大小事后删组。

N训练父和query不对应同一访问，只在role/真实业务比较分布，不按行序、URL或最近邻伪配对。各核self差异包含材料及接收器变化；共同K00表固定同一个query接收器。

self实际端点为各核A1−A0；commonK00/K11端点为K11_A0−K00_A0材料差，commonK00/PERM未登记此端点而保留NA。不得与C2混讲。冻结A0温度敏感性也不是A1从零初始化的训练轨迹。

## 3. 实施步骤与旧计数重放

1. 认证旧完成链、120角色、模型/M8/成员指纹及分数生产者。
2. 认证复用12个先导训练账本，只补108角色并封存全部训练侧。
3. 复用七管线logits/标签，禁止query特征读取及新前向。
4. 展开五比较的30类对、内容、错误状态与margin。
5. 依固定接收器、NA和共同有效集合政策对齐。
6. 独立核验、封存并报告，不自动启动干预。

|comparison|subset|observed_repairs|expected_repairs|observed_new_errors|expected_new_errors|observed_reference_U_to_C|expected_reference_U_to_C|observed_alternative_U_to_C|expected_alternative_U_to_C|passed|
|---|---|---|---|---|---|---|---|---|---|---|
|C2|U|1|1|7|7|240|240|246|246|True|
|C1|U|9|9|23|23|232|232|246|246|True|
|KSI1-K11-K00|U|9|9|17|17|232|232|240|240|True|

|comparison|subset|events|repaired|new_error|both_wrong|both_correct|wrong_to_wrong_changed|delta_CE|delta_Brier|delta_margin|distinct_visits|distinct_contents|roles|
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|C2|all|2880|6|9|435|2430|3|0.00521433|0.00371459|-0.06981241|288|18|120|
|C2|U|960|1|7|244|708|2|0.01763953|0.01043857|-0.1070191|288|18|120|
|C2|C|1920|5|2|191|1722|1|-0.0009982695|0.0003525988|-0.05120906|288|18|120|
|D-K00-loss|all|2880|8|11|425|2436|1|0.00364283|0.002810084|-0.06326871|288|18|120|
|D-K00-loss|U|960|1|7|236|716|0|0.014925|0.008933274|-0.1012213|288|18|120|
|D-K00-loss|C|1920|7|4|189|1720|1|-0.001998254|-0.0002515116|-0.04429239|288|18|120|
|D-permutation-loss|all|2880|12|9|425|2434|1|0.003367462|0.002872267|-0.06181536|288|18|120|
|D-permutation-loss|U|960|6|8|238|708|0|0.0157109|0.01008394|-0.100656|288|18|120|
|D-permutation-loss|C|1920|6|1|187|1726|1|-0.002804259|-0.0007335695|-0.04239504|288|18|120|
|KSI1-K11-K00|all|2880|21|29|412|2418|8|-0.007187666|-0.002073802|0.04728717|288|18|120|
|KSI1-K11-K00|U|960|9|17|228|706|5|-0.01448177|-0.001752383|0.04109994|288|18|120|
|KSI1-K11-K00|C|1920|12|12|184|1712|3|-0.003540613|-0.002234512|0.05038079|288|18|120|
|C1|all|2880|23|34|410|2413|10|-0.001973336|0.001640788|-0.02252524|288|18|120|
|C1|U|960|9|23|228|700|6|0.003157757|0.008686189|-0.06591918|288|18|120|
|C1|C|1920|14|11|182|1713|4|-0.004538883|-0.001881913|-0.0008282672|288|18|120|

这些为旧模型事件的精确重放，不重新生成主F1或区间。NLS1原五项99%区间不能移植为本轮诊断检验。

## 4. 主U对齐、覆盖与原压力大小

|diagnostic_type|kernel|receiver|value|defined_cells|required_cells|valid_roles|registered_roles|distinct_query_contents|distinct_query_visits|
|---|---|---|---|---|---|---|---|---|---|
|self|K00P|K00P|0.6769594|12|12|120|120|18|288|
|self|K11P|K11P|0.6655355|12|12|120|120|18|288|
|self|K11Pperm|K11Pperm|0.6698732|12|12|119|120|18|288|
|commonK00|K11P|K00P|0.6640456|12|12|120|120|18|288|
|commonK00|K11Pperm|K00P|0.6719782|12|12|120|120|18|288|

先role内U两类等权，再格内角色等权，最后mask与四部署等权。必要业务缺失使role-U为NA，任一格无有效角色使总体12格NA；不删格后冒称总体。C和全六类完整附表另列。

|diagnostic_type|kernel|receiver|is_U|business_groups|positive_groups|zero_positive_groups|min_positive_total|median_positive_total|min_positive_relative_N_mass|total_positive_pressure|
|---|---|---|---|---|---|---|---|---|---|---|
|self|K00P|K00P|False|480|480|0|1.612877e-05|0.0001904347|0.003870904|0.09715942|
|self|K00P|K00P|True|240|240|0|4.260098e-06|0.0002077292|0.0005112118|0.0545144|
|self|K11P|K11P|False|480|480|0|1.745024e-06|0.0001806178|0.0004188058|0.09587556|
|self|K11P|K11P|True|240|240|0|1.782334e-06|0.0001955122|0.0002138801|0.05242065|
|self|K11Pperm|K11Pperm|False|480|480|0|1.26847e-05|0.0001865656|0.003044328|0.09722118|
|self|K11Pperm|K11Pperm|True|240|239|1|8.082346e-06|0.0002088192|0.0009698815|0.05425918|
|commonK00|K11P|K00P|False|480|480|0|4.716452e-08|0.0001646713|1.131949e-05|0.09615333|
|commonK00|K11P|K00P|True|240|240|0|7.471811e-06|0.000238922|0.0008966173|0.06965064|
|commonK00|K11Pperm|K00P|False|480|480|0|9.448538e-06|0.0002033995|0.002267649|0.1006542|
|commonK00|K11Pperm|K00P|True|240|240|0|2.142075e-05|0.0002322999|0.002570491|0.06083653|

高Overlap仅表示归一分配近似；极小A+也可能获得高值。保留最小正压力、相对N质量和零分母覆盖，不增加新资格阈值。原压力质量与归一分布不能混加。

### 共同有效集合差异

|comparison|value|defined_cells|required_cells|valid_roles|registered_roles|distinct_query_contents|distinct_query_visits|
|---|---|---|---|---|---|---|---|
|self-K11-K00|-0.01142387|12|12|120|120|18|288|
|self-K11-PERM|-0.004758681|12|12|119|120|18|288|
|common-K11-K00|-0.01291374|12|12|120|120|18|288|
|common-PERM-K00|-0.004981135|12|12|120|120|18|288|
|common-K11-PERM|-0.007932604|12|12|120|120|18|288|

差值使用共同有效role/业务集合，各臂自身有效均值另报。self差异含接收器变化，共同K00才固定接收器；不能将不同NA分母的均值硬相减。

## 5. 完整30类对：K11自身接收器的U业务

所有30行均保留。P与Q均值使用同一P+有效角色集合；错误计数覆盖全部登记U事件，分母不同已分别命名。压力是冻结点量，margin和错误是实际端点，未建立因果对应。

|true_business|competitor_business|training_role_pairs|P_plus_defined_role_pairs|positive_pressure_original_mass|P_plus_mean_common_cohort|Q_soft_mean_common_cohort|reference_error_events|alternative_error_events|pair_margin_change_mean|
|---|---|---|---|---|---|---|---|---|---|
|Bing search|MDN documents|40|40|0.003150596|0.3583175|0.4781472|19|20|-0.08697777|
|Bing search|GitHub repository|40|40|0.002004376|0.2191028|0.1077614|8|8|-0.1341791|
|Bing search|Wikipedia article|40|40|0.0006945468|0.0883888|0.09645751|3|3|-0.1116827|
|Bing search|YouTube search|40|40|0.001888183|0.2179144|0.1637609|6|6|-0.1213388|
|Bing search|YouTube video|40|40|0.001062679|0.1162765|0.1538729|3|3|-0.1289273|
|MDN documents|Bing search|40|40|0.002077686|0.2539908|0.2646264|19|22|-0.09468921|
|MDN documents|GitHub repository|40|40|0.0004567758|0.05010583|0.03256649|0|0|-0.1895435|
|MDN documents|Wikipedia article|40|40|0.005109373|0.6313358|0.6972537|46|46|-0.05540294|
|MDN documents|YouTube search|40|40|0.0003987514|0.04438799|0.003181545|0|0|-0.2011083|
|MDN documents|YouTube video|40|40|0.0001939596|0.02017958|0.002371872|0|0|-0.2646902|
|GitHub repository|Bing search|40|40|0.001807235|0.45006|0.4010503|5|5|-0.2634374|
|GitHub repository|MDN documents|40|40|0.0005420129|0.1111266|0.2201527|4|4|-0.3136874|
|GitHub repository|Wikipedia article|40|40|0.0004713935|0.1285008|0.05386126|0|0|-0.3075543|
|GitHub repository|YouTube search|40|40|0.0005886556|0.2233858|0.1003366|2|2|-0.4159704|
|GitHub repository|YouTube video|40|40|0.0001812492|0.08692681|0.2245991|12|11|-0.314452|
|Wikipedia article|Bing search|40|40|0.002258857|0.2138529|0.06445233|0|0|-0.1078102|
|Wikipedia article|MDN documents|40|40|0.00458989|0.4527575|0.7327445|59|60|-0.04317616|
|Wikipedia article|GitHub repository|40|40|0.0009231333|0.09096734|0.01909279|0|0|-0.1096788|
|Wikipedia article|YouTube search|40|40|0.002052962|0.180548|0.1272376|8|8|-0.1400367|
|Wikipedia article|YouTube video|40|40|0.000773056|0.06187422|0.05647281|0|0|-0.1501201|
|YouTube search|Bing search|40|40|0.00195491|0.1424229|0.1679407|2|2|-0.1175703|
|YouTube search|MDN documents|40|40|0.0004801876|0.02729572|0.003750484|0|0|-0.1862524|
|YouTube search|GitHub repository|40|40|0.0006718535|0.04916322|0.04568938|0|0|-0.2366132|
|YouTube search|Wikipedia article|40|40|0.00230468|0.1535505|0.1665721|4|3|-0.1559915|
|YouTube search|YouTube video|40|40|0.00792929|0.6275677|0.6160473|9|11|-0.1301234|
|YouTube video|Bing search|40|40|0.001530391|0.1625448|0.0641225|3|3|-0.1770439|
|YouTube video|MDN documents|40|40|0.0001298101|0.0100115|0.0009284809|0|0|-0.2762901|
|YouTube video|GitHub repository|40|40|0.0008169963|0.08562292|0.04991801|1|1|-0.2106792|
|YouTube video|Wikipedia article|40|40|0.0005432947|0.05987068|0.1231008|1|1|-0.1982601|
|YouTube video|YouTube search|40|40|0.004833865|0.6819501|0.7619302|31|32|-0.1227371|

### 同30类对的错误转换

|true_business|competitor_business|reference_error_events|repaired_from_competitor|new_error_to_competitor|still_wrong_same_competitor|still_wrong_left_competitor|still_wrong_enter_competitor|reference_error_conditional_share|
|---|---|---|---|---|---|---|---|---|
|Bing search|MDN documents|19|0|1|19|0|0|0.4871795|
|Bing search|GitHub repository|8|0|0|8|0|0|0.2051282|
|Bing search|Wikipedia article|3|0|0|3|0|0|0.07692308|
|Bing search|YouTube search|6|0|0|6|0|0|0.1538462|
|Bing search|YouTube video|3|0|0|3|0|0|0.07692308|
|MDN documents|Bing search|19|0|2|19|0|1|0.2923077|
|MDN documents|GitHub repository|0|0|0|0|0|0|0|
|MDN documents|Wikipedia article|46|0|1|45|1|0|0.7076923|
|MDN documents|YouTube search|0|0|0|0|0|0|0|
|MDN documents|YouTube video|0|0|0|0|0|0|0|
|GitHub repository|Bing search|5|0|0|5|0|0|0.2173913|
|GitHub repository|MDN documents|4|0|0|4|0|0|0.173913|
|GitHub repository|Wikipedia article|0|0|0|0|0|0|0|
|GitHub repository|YouTube search|2|0|0|2|0|0|0.08695652|
|GitHub repository|YouTube video|12|1|0|11|0|0|0.5217391|
|Wikipedia article|Bing search|0|0|0|0|0|0|0|
|Wikipedia article|MDN documents|59|0|1|59|0|0|0.880597|
|Wikipedia article|GitHub repository|0|0|0|0|0|0|0|
|Wikipedia article|YouTube search|8|0|0|8|0|0|0.119403|
|Wikipedia article|YouTube video|0|0|0|0|0|0|0|
|YouTube search|Bing search|2|0|0|2|0|0|0.1333333|
|YouTube search|MDN documents|0|0|0|0|0|0|0|
|YouTube search|GitHub repository|0|0|0|0|0|0|0|
|YouTube search|Wikipedia article|4|0|0|3|1|0|0.2666667|
|YouTube search|YouTube video|9|0|1|9|0|1|0.6|
|YouTube video|Bing search|3|0|0|3|0|0|0.08333333|
|YouTube video|MDN documents|0|0|0|0|0|0|0|
|YouTube video|GitHub repository|1|0|0|1|0|0|0.02777778|
|YouTube video|Wikipedia article|1|0|0|1|0|0|0.02777778|
|YouTube video|YouTube search|31|0|1|31|0|0|0.8611111|

每role/业务仅四次query，零观察错误不等于竞争无用。无A0错误时Qerr为NA，而全部query软竞争仍定义。

![K11-U-competition-and-margin](F:/Program/VSCode/MyGit/ProxyAnalysis/docs/generated-competition-alignment-gca1/full/figures/K11-U-competition-and-margin.png)

四图单位不同；前两图按同一P+有效角色集合平均，错误图覆盖全部登记U事件，margin是实际端点均值。灰色为对角或NA，未填零。

## 6. 部署、业务与全部内容支持

### 实际query部署（C2，U）

|comparison|query_deployment|is_U|events|repaired|new_error|delta_CE|delta_margin|distinct_visits|distinct_contents|roles|
|---|---|---|---|---|---|---|---|---|---|---|
|C2|vless|True|240|0|1|-0.005755152|-0.05550667|72|18|30|
|C2|trojan|True|240|1|0|0.01229391|-0.09093068|72|18|30|
|C2|vmess|True|240|0|2|0.01349867|-0.1013952|72|18|30|
|C2|shadowsocks|True|240|0|4|0.05052069|-0.1802439|72|18|30|

### 全部业务（C2，U）

|comparison|true_class|is_U|events|repaired|new_error|delta_CE|delta_margin|distinct_visits|distinct_contents|
|---|---|---|---|---|---|---|---|---|---|
|C2|4|True|160|0|1|0.01293979|-0.1131858|48|3|
|C2|2|True|160|1|0|0.03922051|-0.2688721|48|3|
|C2|0|True|160|0|1|0.003176143|-0.06412051|48|3|
|C2|3|True|160|0|1|0.0002460533|-0.02734437|48|3|
|C2|1|True|160|0|3|0.02303014|-0.05271579|48|3|
|C2|5|True|160|0|1|0.02722453|-0.1158761|48|3|

### 全部内容（C2，U）

|comparison|content_id|events|repaired|new_error|wrong_to_wrong_changed|delta_CE|delta_margin|distinct_visits|roles|
|---|---|---|---|---|---|---|---|---|---|
|C2|https://www.youtube.com/results?search_query=bicycle+maintenance|64|0|0|1|0.009120564|-0.09181001|16|16|
|C2|https://github.com/numpy/numpy|64|0|0|0|0.05632596|-0.2459856|16|16|
|C2|https://github.com/pallets/flask|32|1|0|0|0.02646108|-0.2419831|16|8|
|C2|https://www.youtube.com/results?search_query=bread+baking|32|0|0|0|0.007833921|-0.1171066|16|8|
|C2|https://www.bing.com/search?q=beginner+guitar+chords|64|0|1|0|-0.001035381|-0.0508048|16|16|
|C2|https://en.wikipedia.org/wiki/Computer_network|64|0|0|0|-0.01314893|-0.02135474|16|16|
|C2|https://en.wikipedia.org/wiki/Domain_Name_System|64|0|1|0|0.01034035|-0.02801418|16|16|
|C2|https://www.bing.com/search?q=indoor+plant+care|64|0|0|0|0.003069201|-0.07574064|16|16|
|C2|https://developer.mozilla.org/en-US/docs/Web/HTTP|64|0|2|1|0.04297172|-0.08774499|16|16|
|C2|youtube_video:R6MlUcmOul8|64|0|0|0|0.03869394|-0.09477958|16|16|
|C2|youtube_video:aqz-KE-bpKQ|32|0|0|0|0.03017227|-0.126123|16|8|
|C2|https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching|32|0|1|0|0.02493908|-0.05570849|16|8|
|C2|https://www.youtube.com/results?search_query=astronomy+documentary|64|0|1|0|0.01931194|-0.1326013|16|16|
|C2|https://github.com/RakuLomis/TrafficTracer|64|0|0|0|0.02849478|-0.3052031|16|16|
|C2|https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol|32|0|0|0|0.006847433|-0.03798404|16|8|
|C2|https://www.bing.com/search?q=network+traffic+analysis|32|0|0|0|0.01181307|-0.06751168|16|8|
|C2|https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API|64|0|0|0|0.002134101|-0.01619025|16|16|
|C2|youtube_video:aircAruvnKk|64|0|1|0|0.01428125|-0.1318492|16|16|

### 非零错误类对的内容集中度

|true_class|competitor_class|kind|events|distinct_visits|distinct_contents|roles|top1_events|top3_events|top1_share|top3_share|
|---|---|---|---|---|---|---|---|---|---|---|
|0|1|new_error|1|1|1|1|1|1|1|1|
|0|1|reference_wrong|19|7|3|19|11|19|0.5789474|1|
|0|2|reference_wrong|8|3|2|8|4|8|0.5|1|
|0|3|reference_wrong|3|2|2|3|2|3|0.6666667|1|
|0|4|reference_wrong|6|4|2|6|4|6|0.6666667|1|
|0|5|reference_wrong|3|2|1|2|3|3|1|1|
|1|0|new_error|2|2|2|2|1|2|0.5|1|
|1|0|reference_wrong|19|9|3|17|7|19|0.3684211|1|
|1|3|new_error|1|1|1|1|1|1|1|1|
|1|3|reference_wrong|46|21|3|26|27|46|0.5869565|1|
|2|0|reference_wrong|5|3|2|5|3|5|0.6|1|
|2|1|reference_wrong|4|4|3|4|2|4|0.5|1|
|2|4|reference_wrong|2|2|2|2|1|2|0.5|1|
|2|5|repair|1|1|1|1|1|1|1|1|
|2|5|reference_wrong|12|4|2|12|11|12|0.9166667|1|
|3|1|new_error|1|1|1|1|1|1|1|1|
|3|1|reference_wrong|59|27|3|34|24|59|0.4067797|1|
|3|4|reference_wrong|8|4|2|8|4|8|0.5|1|
|4|0|reference_wrong|2|2|2|2|1|2|0.5|1|
|4|3|reference_wrong|4|3|2|4|3|4|0.75|1|
|4|5|new_error|1|1|1|1|1|1|1|1|
|4|5|reference_wrong|9|5|2|9|6|9|0.6666667|1|
|5|0|reference_wrong|3|1|1|3|3|3|1|1|
|5|2|reference_wrong|1|1|1|1|1|1|1|1|
|5|3|reference_wrong|1|1|1|1|1|1|1|1|
|5|4|new_error|1|1|1|1|1|1|1|1|
|5|4|reference_wrong|31|12|3|20|20|31|0.6451613|1|

完整内容表与移除单内容敏感性都在附件；它固定训练和模型，不是LOCO重训、独立测试或主F1重算。top1/top3只解释，不回流材料筛选。

## 7. 增加压力与实际margin并表

|error_status|pressure_status|pair_groups|role_count|positive_pressure_original_mass|endpoint_defined|endpoint_margin_up|endpoint_margin_down|endpoint_margin_equal|endpoint_margin_NA|
|---|---|---|---|---|---|---|---|---|---|
|all|increased|907|120|0.05242065|907|56|851|0|0|
|all|no_increase|293|97|0|293|5|288|0|0|
|observed_A0_error|increased|168|100|0.01546644|168|22|146|0|0|
|observed_A0_error|no_increase|18|16|0|18|1|17|0|0|
|no_observed_A0_error|increased|419|104|0.01722361|419|25|394|0|0|
|no_observed_A0_error|no_increase|175|76|0|175|3|172|0|0|
|A0_error_distribution_NA|increased|320|70|0.0197306|320|9|311|0|0|
|A0_error_distribution_NA|no_increase|100|51|0|100|1|99|0|0|

类对重合但margin下降意味着重合并不充分；margin上升仍未修复也不说明继续锐化就能跨界。role/业务/竞争组不是独立样本，冻结点压力不是实际训练轨迹，不能称某项压力造成query变化。

## 8. 数值与解释限制

训练竞争及父汇总由冻结CUDA float64计算，query仅重放封存分数。训练near-tie阈值1e−10，query为1e−12，不直接比较两者近并列数量。
all_views_same_wrong_parents不是按当前错类k筛选的父数，本报告没有称其为y→k统一主导父数。每错类分配使用highest_wrong_mass或父级dominant_wrong_class。
实际支持仅18个query内容、每业务3个内容、288访问；角色、M8和类别对均不增加独立支持。全部是历史同批材料的探索性冻结诊断，不新增确认性显著性或外部泛化结论。

## 9. 计时、CUDA、权限与验收

### activity_seconds

    2105.8058683872223

### timings

    [
      {
        "phase": "F0-source-authentication-and-compatible-reuse",
        "seconds": 9.683247699867934
      },
      {
        "phase": "F1-full-synthetic-engineering",
        "seconds": 10.290315800113603
      },
      {
        "phase": "F2-remaining108-training-competition",
        "seconds": 156.91373490006663
      },
      {
        "phase": "F3-all120-training-barrier",
        "seconds": 0.5288422000594437
      },
      {
        "phase": "F4-sealed-existing-query-scores-only",
        "seconds": 0.468646900029853
      },
      {
        "phase": "F5-competition-queries-and-distribution-alignment",
        "seconds": 38.88389669987373
      }
    ]

### GPU

    {
      "all": {
        "memory_peak_MiB": 1309.0,
        "power_mean_W": 23.259689119170982,
        "samples": 193,
        "utilization_max": 68.0,
        "utilization_mean": 26.295336787564768
      },
      "device_level_not_process_exclusive": true,
      "errors": 0,
      "fit": {
        "memory_peak_MiB": 1309.0,
        "power_mean_W": 23.763292682926828,
        "samples": 82,
        "utilization_max": 68.0,
        "utilization_mean": 30.829268292682926
      },
      "sample_interval_seconds": 1.0
    }

### access

    {
      "A1_model_tensor_reads": 0,
      "H_reads": 0,
      "existing_prediction_decodes": 1,
      "existing_prediction_reads": 0,
      "material_tensor_reads": 108,
      "model_tensor_reads": 324,
      "native_M8_reads": 108,
      "new_fits": 0,
      "new_generation": 0,
      "query_feature_reads": 0,
      "query_forward_passes": 0,
      "query_pre_reads": 0,
      "source_query_label_reads": 0,
      "source_query_post_reads": 0,
      "target_U_training_numeric_reads": 0,
      "training_identity_reads": 324,
      "training_role_reads": 108,
      "training_tensor_reads": 108
    }

### verified_counts

    {
      "GPU": {
        "all": {
          "memory_peak_MiB": 1309.0,
          "power_mean_W": 23.259689119170982,
          "samples": 193,
          "utilization_max": 68.0,
          "utilization_mean": 26.295336787564768
        },
        "device_level_not_process_exclusive": true,
        "errors": 0,
        "fit": {
          "memory_peak_MiB": 1309.0,
          "power_mean_W": 23.763292682926828,
          "samples": 82,
          "utilization_max": 68.0,
          "utilization_mean": 30.829268292682926
        },
        "sample_interval_seconds": 1.0
      },
      "H_reads": 0,
      "N_row_records": 691200,
      "access": {
        "A1_model_tensor_reads": 0,
        "H_reads": 0,
        "existing_prediction_decodes": 1,
        "existing_prediction_reads": 0,
        "material_tensor_reads": 108,
        "model_tensor_reads": 324,
        "native_M8_reads": 108,
        "new_fits": 0,
        "new_generation": 0,
        "query_feature_reads": 0,
        "query_forward_passes": 0,
        "query_pre_reads": 0,
        "source_query_label_reads": 0,
        "source_query_post_reads": 0,
        "target_U_training_numeric_reads": 0,
        "training_identity_reads": 324,
        "training_role_reads": 108,
        "training_tensor_reads": 108
      },
      "activity_seconds": 2105.7563514709473,
      "analysis": {
        "H_reads": 0,
        "JS_logarithm": "natural",
        "actual_H_completed": false,
        "all30_K11_U_pairs": [
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.2539908319983148,
            "Q_soft_mean_common_cohort": 0.26462635123881906,
            "alternative_error_events": 22,
            "competitor_business": "Bing search",
            "competitor_class": 0,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.00808105317122279,
            "new_error_to_competitor": 2,
            "not_causal": true,
            "pair_margin_change_mean": -0.0946892082225232,
            "positive_pressure_original_mass": 0.0020776863532626206,
            "query_events": 160,
            "reference_error_conditional_share": 0.2923076923076923,
            "reference_error_events": 19,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 1,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 19,
            "training_role_pairs": 40,
            "true_business": "MDN documents",
            "true_class": 1
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.4527575206515845,
            "Q_soft_mean_common_cohort": 0.7327444933017727,
            "alternative_error_events": 60,
            "competitor_business": "MDN documents",
            "competitor_class": 1,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.010873662848787432,
            "new_error_to_competitor": 1,
            "not_causal": true,
            "pair_margin_change_mean": -0.04317616036523941,
            "positive_pressure_original_mass": 0.004589890041797648,
            "query_events": 160,
            "reference_error_conditional_share": 0.8805970149253731,
            "reference_error_events": 59,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 59,
            "training_role_pairs": 40,
            "true_business": "Wikipedia article",
            "true_class": 3
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.6313357718387311,
            "Q_soft_mean_common_cohort": 0.6972537466444841,
            "alternative_error_events": 46,
            "competitor_business": "Wikipedia article",
            "competitor_class": 3,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.01257042427781751,
            "new_error_to_competitor": 1,
            "not_causal": true,
            "pair_margin_change_mean": -0.05540293990910833,
            "positive_pressure_original_mass": 0.005109373237155828,
            "query_events": 160,
            "reference_error_conditional_share": 0.7076923076923077,
            "reference_error_events": 46,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 1,
            "still_wrong_same_competitor": 45,
            "training_role_pairs": 40,
            "true_business": "MDN documents",
            "true_class": 1
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.681950135479658,
            "Q_soft_mean_common_cohort": 0.7619302362732416,
            "alternative_error_events": 32,
            "competitor_business": "YouTube search",
            "competitor_class": 4,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.01588226167139131,
            "new_error_to_competitor": 1,
            "not_causal": true,
            "pair_margin_change_mean": -0.1227371368839012,
            "positive_pressure_original_mass": 0.004833865067037383,
            "query_events": 160,
            "reference_error_conditional_share": 0.8611111111111112,
            "reference_error_events": 31,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 31,
            "training_role_pairs": 40,
            "true_business": "YouTube video",
            "true_class": 5
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.3583174995647281,
            "Q_soft_mean_common_cohort": 0.4781472334262441,
            "alternative_error_events": 20,
            "competitor_business": "MDN documents",
            "competitor_class": 1,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.009158320676838312,
            "new_error_to_competitor": 1,
            "not_causal": true,
            "pair_margin_change_mean": -0.08697777004907925,
            "positive_pressure_original_mass": 0.0031505963735806173,
            "query_events": 160,
            "reference_error_conditional_share": 0.48717948717948717,
            "reference_error_events": 19,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 19,
            "training_role_pairs": 40,
            "true_business": "Bing search",
            "true_class": 0
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.6275676616039736,
            "Q_soft_mean_common_cohort": 0.6160472917325139,
            "alternative_error_events": 11,
            "competitor_business": "YouTube video",
            "competitor_class": 5,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.01593792828487885,
            "new_error_to_competitor": 1,
            "not_causal": true,
            "pair_margin_change_mean": -0.13012341079112638,
            "positive_pressure_original_mass": 0.007929289776661541,
            "query_events": 160,
            "reference_error_conditional_share": 0.6,
            "reference_error_events": 9,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 1,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 9,
            "training_role_pairs": 40,
            "true_business": "YouTube search",
            "true_class": 4
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.08692681372222973,
            "Q_soft_mean_common_cohort": 0.22459907985548982,
            "alternative_error_events": 11,
            "competitor_business": "YouTube video",
            "competitor_class": 5,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.003955824790531984,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.3144520399215135,
            "positive_pressure_original_mass": 0.00018124924901233508,
            "query_events": 160,
            "reference_error_conditional_share": 0.5217391304347826,
            "reference_error_events": 12,
            "repaired_from_competitor": 1,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 11,
            "training_role_pairs": 40,
            "true_business": "GitHub repository",
            "true_class": 2
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.21910282904617312,
            "Q_soft_mean_common_cohort": 0.10776141822914873,
            "alternative_error_events": 8,
            "competitor_business": "GitHub repository",
            "competitor_class": 2,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.007796065850376768,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.13417914528370767,
            "positive_pressure_original_mass": 0.0020043758110645355,
            "query_events": 160,
            "reference_error_conditional_share": 0.20512820512820512,
            "reference_error_events": 8,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 8,
            "training_role_pairs": 40,
            "true_business": "Bing search",
            "true_class": 0
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.18054802698772449,
            "Q_soft_mean_common_cohort": 0.12723757926364856,
            "alternative_error_events": 8,
            "competitor_business": "YouTube search",
            "competitor_class": 4,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.005933564957961683,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.1400367134907008,
            "positive_pressure_original_mass": 0.0020529620582936895,
            "query_events": 160,
            "reference_error_conditional_share": 0.11940298507462686,
            "reference_error_events": 8,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 8,
            "training_role_pairs": 40,
            "true_business": "Wikipedia article",
            "true_class": 3
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.2179143614709546,
            "Q_soft_mean_common_cohort": 0.16376094693326548,
            "alternative_error_events": 6,
            "competitor_business": "YouTube search",
            "competitor_class": 4,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.004954159765023489,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.12133883586045839,
            "positive_pressure_original_mass": 0.0018881825099975492,
            "query_events": 160,
            "reference_error_conditional_share": 0.15384615384615385,
            "reference_error_events": 6,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 6,
            "training_role_pairs": 40,
            "true_business": "Bing search",
            "true_class": 0
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.45005997305557244,
            "Q_soft_mean_common_cohort": 0.4010503275223226,
            "alternative_error_events": 5,
            "competitor_business": "Bing search",
            "competitor_class": 0,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.008158599575892926,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.2634373522706027,
            "positive_pressure_original_mass": 0.001807235377419489,
            "query_events": 160,
            "reference_error_conditional_share": 0.21739130434782608,
            "reference_error_events": 5,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 5,
            "training_role_pairs": 40,
            "true_business": "GitHub repository",
            "true_class": 2
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.11112655036329337,
            "Q_soft_mean_common_cohort": 0.22015270574896384,
            "alternative_error_events": 4,
            "competitor_business": "MDN documents",
            "competitor_class": 1,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0033599831006158806,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.31368741436358605,
            "positive_pressure_original_mass": 0.0005420128619274323,
            "query_events": 160,
            "reference_error_conditional_share": 0.17391304347826086,
            "reference_error_events": 4,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 4,
            "training_role_pairs": 40,
            "true_business": "GitHub repository",
            "true_class": 2
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.15355053363524193,
            "Q_soft_mean_common_cohort": 0.1665721027070049,
            "alternative_error_events": 3,
            "competitor_business": "Wikipedia article",
            "competitor_class": 3,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.008218611703427678,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.155991525441955,
            "positive_pressure_original_mass": 0.0023046801493961273,
            "query_events": 160,
            "reference_error_conditional_share": 0.26666666666666666,
            "reference_error_events": 4,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 1,
            "still_wrong_same_competitor": 3,
            "training_role_pairs": 40,
            "true_business": "YouTube search",
            "true_class": 4
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.08838880424247156,
            "Q_soft_mean_common_cohort": 0.09645750827025268,
            "alternative_error_events": 3,
            "competitor_business": "Wikipedia article",
            "competitor_class": 3,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0020558677964407006,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.11168268213439939,
            "positive_pressure_original_mass": 0.0006945467912183327,
            "query_events": 160,
            "reference_error_conditional_share": 0.07692307692307693,
            "reference_error_events": 3,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 3,
            "training_role_pairs": 40,
            "true_business": "Bing search",
            "true_class": 0
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.11627650567567271,
            "Q_soft_mean_common_cohort": 0.15387289314108898,
            "alternative_error_events": 3,
            "competitor_business": "YouTube video",
            "competitor_class": 5,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.003188410421270296,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.1289272918260184,
            "positive_pressure_original_mass": 0.0010626794877647819,
            "query_events": 160,
            "reference_error_conditional_share": 0.07692307692307693,
            "reference_error_events": 3,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 3,
            "training_role_pairs": 40,
            "true_business": "Bing search",
            "true_class": 0
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.16254476470170393,
            "Q_soft_mean_common_cohort": 0.06412250323815197,
            "alternative_error_events": 3,
            "competitor_business": "Bing search",
            "competitor_class": 0,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.004172991488447962,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.17704389733278633,
            "positive_pressure_original_mass": 0.0015303907895806005,
            "query_events": 160,
            "reference_error_conditional_share": 0.08333333333333333,
            "reference_error_events": 3,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 3,
            "training_role_pairs": 40,
            "true_business": "YouTube video",
            "true_class": 5
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.22338583287192781,
            "Q_soft_mean_common_cohort": 0.10033662701860828,
            "alternative_error_events": 2,
            "competitor_business": "YouTube search",
            "competitor_class": 4,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.00430404000881188,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.4159704240621629,
            "positive_pressure_original_mass": 0.000588655577988397,
            "query_events": 160,
            "reference_error_conditional_share": 0.08695652173913043,
            "reference_error_events": 2,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 2,
            "training_role_pairs": 40,
            "true_business": "GitHub repository",
            "true_class": 2
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.1424228637757018,
            "Q_soft_mean_common_cohort": 0.16794074602667572,
            "alternative_error_events": 2,
            "competitor_business": "Bing search",
            "competitor_class": 0,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.00664049762709292,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.11757028715560254,
            "positive_pressure_original_mass": 0.00195491049627542,
            "query_events": 160,
            "reference_error_conditional_share": 0.13333333333333333,
            "reference_error_events": 2,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 2,
            "training_role_pairs": 40,
            "true_business": "YouTube search",
            "true_class": 4
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.08562291871085767,
            "Q_soft_mean_common_cohort": 0.04991800548277465,
            "alternative_error_events": 1,
            "competitor_business": "GitHub repository",
            "competitor_class": 2,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0032304078818412075,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.21067920292947556,
            "positive_pressure_original_mass": 0.000816996264127938,
            "query_events": 160,
            "reference_error_conditional_share": 0.027777777777777776,
            "reference_error_events": 1,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 1,
            "training_role_pairs": 40,
            "true_business": "YouTube video",
            "true_class": 5
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.05987067921245133,
            "Q_soft_mean_common_cohort": 0.12310077415090107,
            "alternative_error_events": 1,
            "competitor_business": "Wikipedia article",
            "competitor_class": 3,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.003867714943538569,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.19826012359557343,
            "positive_pressure_original_mass": 0.0005432946862143292,
            "query_events": 160,
            "reference_error_conditional_share": 0.027777777777777776,
            "reference_error_events": 1,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 1,
            "training_role_pairs": 40,
            "true_business": "YouTube video",
            "true_class": 5
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.050105827531371605,
            "Q_soft_mean_common_cohort": 0.03256648587374158,
            "alternative_error_events": 0,
            "competitor_business": "GitHub repository",
            "competitor_class": 2,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0033129559426485055,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.1895434748403777,
            "positive_pressure_original_mass": 0.00045677578840451184,
            "query_events": 160,
            "reference_error_conditional_share": 0.0,
            "reference_error_events": 0,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 0,
            "training_role_pairs": 40,
            "true_business": "MDN documents",
            "true_class": 1
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.04438798806626863,
            "Q_soft_mean_common_cohort": 0.003181544630108616,
            "alternative_error_events": 0,
            "competitor_business": "YouTube search",
            "competitor_class": 4,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0017593315439042992,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.20110826181428482,
            "positive_pressure_original_mass": 0.0003987514483118314,
            "query_events": 160,
            "reference_error_conditional_share": 0.0,
            "reference_error_events": 0,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 0,
            "training_role_pairs": 40,
            "true_business": "MDN documents",
            "true_class": 1
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.020179580565313857,
            "Q_soft_mean_common_cohort": 0.002371871612846592,
            "alternative_error_events": 0,
            "competitor_business": "YouTube video",
            "competitor_class": 5,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0011546129878987176,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.26469015155704867,
            "positive_pressure_original_mass": 0.0001939596374307084,
            "query_events": 160,
            "reference_error_conditional_share": 0.0,
            "reference_error_events": 0,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 0,
            "training_role_pairs": 40,
            "true_business": "MDN documents",
            "true_class": 1
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.1285008299869766,
            "Q_soft_mean_common_cohort": 0.05386125985461543,
            "alternative_error_events": 0,
            "competitor_business": "Wikipedia article",
            "competitor_class": 3,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0018809959168550965,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.3075543321093049,
            "positive_pressure_original_mass": 0.0004713934676923026,
            "query_events": 160,
            "reference_error_conditional_share": 0.0,
            "reference_error_events": 0,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 0,
            "training_role_pairs": 40,
            "true_business": "GitHub repository",
            "true_class": 2
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.21385288629772173,
            "Q_soft_mean_common_cohort": 0.0644523319171839,
            "alternative_error_events": 0,
            "competitor_business": "Bing search",
            "competitor_class": 0,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.006614098871413265,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.10781024971257791,
            "positive_pressure_original_mass": 0.002258857497159654,
            "query_events": 160,
            "reference_error_conditional_share": 0.0,
            "reference_error_events": 0,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 0,
            "training_role_pairs": 40,
            "true_business": "Wikipedia article",
            "true_class": 3
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.09096734298268401,
            "Q_soft_mean_common_cohort": 0.019092790041056098,
            "alternative_error_events": 0,
            "competitor_business": "GitHub repository",
            "competitor_class": 2,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0034225605495596797,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.10967875368856495,
            "positive_pressure_original_mass": 0.0009231332596853319,
            "query_events": 160,
            "reference_error_conditional_share": 0.0,
            "reference_error_events": 0,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 0,
            "training_role_pairs": 40,
            "true_business": "Wikipedia article",
            "true_class": 3
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.06187422308028523,
            "Q_soft_mean_common_cohort": 0.056472805476338706,
            "alternative_error_events": 0,
            "competitor_business": "YouTube video",
            "competitor_class": 5,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0029703434281051714,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.15012005142038914,
            "positive_pressure_original_mass": 0.0007730559617014516,
            "query_events": 160,
            "reference_error_conditional_share": 0.0,
            "reference_error_events": 0,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 0,
            "training_role_pairs": 40,
            "true_business": "Wikipedia article",
            "true_class": 3
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.02729571887783285,
            "Q_soft_mean_common_cohort": 0.0037504841463354846,
            "alternative_error_events": 0,
            "competitor_business": "MDN documents",
            "competitor_class": 1,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.001534167501989972,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.18625236955818372,
            "positive_pressure_original_mass": 0.00048018761757134224,
            "query_events": 160,
            "reference_error_conditional_share": 0.0,
            "reference_error_events": 0,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 0,
            "training_role_pairs": 40,
            "true_business": "YouTube search",
            "true_class": 4
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.0491632221072498,
            "Q_soft_mean_common_cohort": 0.045689375387469866,
            "alternative_error_events": 0,
            "competitor_business": "GitHub repository",
            "competitor_class": 2,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0038221432139615265,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.23661322734397344,
            "positive_pressure_original_mass": 0.0006718534544757589,
            "query_events": 160,
            "reference_error_conditional_share": 0.0,
            "reference_error_events": 0,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 0,
            "training_role_pairs": 40,
            "true_business": "YouTube search",
            "true_class": 4
          },
          {
            "P_plus_defined_role_pairs": 40,
            "P_plus_mean_common_cohort": 0.010011501895329154,
            "Q_soft_mean_common_cohort": 0.0009284808549307417,
            "alternative_error_events": 0,
            "competitor_business": "MDN documents",
            "competitor_class": 1,
            "endpoint_comparison": "C2",
            "fixed_point_receiver": "K11P_A0",
            "negative_pressure_original_mass": 0.0007533305562998952,
            "new_error_to_competitor": 0,
            "not_causal": true,
            "pair_margin_change_mean": -0.2762900803926635,
            "positive_pressure_original_mass": 0.00012981012485913508,
            "query_events": 160,
            "reference_error_conditional_share": 0.0,
            "reference_error_events": 0,
            "repaired_from_competitor": 0,
            "still_wrong_enter_competitor": 0,
            "still_wrong_left_competitor": 0,
            "still_wrong_same_competitor": 0,
            "training_role_pairs": 40,
            "true_business": "YouTube video",
            "true_class": 5
          }
        ],
        "all_subset_training_pair_rows": 18000,
        "all_tables_and_unfavorable_pairs_retained": true,
        "all_views_same_wrong_parents_is_not_per_competitor_count": true,
        "causal_effect_identified": false,
        "class_alignment_rows": 3600,
        "distinct_query_contents": 18,
        "distinct_query_visits": 288,
        "endpoint_comparison_by_receiver_policy": {
          "commonK00_K11": "K11 A0-K00 A0",
          "commonK00_PERM": null,
          "self": "own A1-A0"
        },
        "endpoint_summary": [
          {
            "both_correct": 2430,
            "both_wrong": 435,
            "candidate": "K11P_A1",
            "comparison": "C2",
            "delta_Brier": 0.003714590000145542,
            "delta_CE": 0.005214329746411274,
            "delta_margin": -0.06981241218476228,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 2880,
            "gross_CE_benefit": 25.61603046224647,
            "gross_CE_damage": 40.63330013191094,
            "new_error": 9,
            "reference": "K11P_A0",
            "repaired": 6,
            "roles": 120,
            "subset": "all",
            "wrong_to_wrong_changed": 3
          },
          {
            "both_correct": 708,
            "both_wrong": 244,
            "candidate": "K11P_A1",
            "comparison": "C2",
            "delta_Brier": 0.010438572449892793,
            "delta_CE": 0.017639528304380727,
            "delta_margin": -0.10701911879941525,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 960,
            "gross_CE_benefit": 10.495156082084222,
            "gross_CE_damage": 27.42910325428972,
            "new_error": 7,
            "reference": "K11P_A0",
            "repaired": 1,
            "roles": 120,
            "subset": "U",
            "wrong_to_wrong_changed": 2
          },
          {
            "both_correct": 1722,
            "both_wrong": 191,
            "candidate": "K11P_A1",
            "comparison": "C2",
            "delta_Brier": 0.00035259877527191673,
            "delta_CE": -0.0009982695325734528,
            "delta_margin": -0.051209058877435785,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 1920,
            "gross_CE_benefit": 15.12087438016225,
            "gross_CE_damage": 13.204196877621222,
            "new_error": 2,
            "reference": "K11P_A0",
            "repaired": 5,
            "roles": 120,
            "subset": "C",
            "wrong_to_wrong_changed": 1
          },
          {
            "both_correct": 2436,
            "both_wrong": 425,
            "candidate": "K00P_A1",
            "comparison": "D-K00-loss",
            "delta_Brier": 0.002810083627811322,
            "delta_CE": 0.00364282965113109,
            "delta_margin": -0.06326870612804793,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 2880,
            "gross_CE_benefit": 27.253735514936213,
            "gross_CE_damage": 37.745084910193754,
            "new_error": 11,
            "reference": "K00P_A0",
            "repaired": 8,
            "roles": 120,
            "subset": "all",
            "wrong_to_wrong_changed": 1
          },
          {
            "both_correct": 716,
            "both_wrong": 236,
            "candidate": "K00P_A1",
            "comparison": "D-K00-loss",
            "delta_Brier": 0.00893327414391047,
            "delta_CE": 0.014924996266390921,
            "delta_margin": -0.1012213440194684,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 960,
            "gross_CE_benefit": 10.771558457327389,
            "gross_CE_damage": 25.099554873062672,
            "new_error": 7,
            "reference": "K00P_A0",
            "repaired": 1,
            "roles": 120,
            "subset": "U",
            "wrong_to_wrong_changed": 0
          },
          {
            "both_correct": 1720,
            "both_wrong": 189,
            "candidate": "K00P_A1",
            "comparison": "D-K00-loss",
            "delta_Brier": -0.00025151163023825145,
            "delta_CE": -0.0019982536564988264,
            "delta_margin": -0.04429238718233768,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 1920,
            "gross_CE_benefit": 16.482177057608823,
            "gross_CE_damage": 12.645530037131078,
            "new_error": 4,
            "reference": "K00P_A0",
            "repaired": 7,
            "roles": 120,
            "subset": "C",
            "wrong_to_wrong_changed": 1
          },
          {
            "both_correct": 2434,
            "both_wrong": 425,
            "candidate": "K11Pperm_A1",
            "comparison": "D-permutation-loss",
            "delta_Brier": 0.002872267088971703,
            "delta_CE": 0.003367461847434942,
            "delta_margin": -0.06181536461094155,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 2880,
            "gross_CE_benefit": 28.694484165442745,
            "gross_CE_damage": 38.39277428605538,
            "new_error": 9,
            "reference": "K11Pperm_A0",
            "repaired": 12,
            "roles": 120,
            "subset": "all",
            "wrong_to_wrong_changed": 1
          },
          {
            "both_correct": 708,
            "both_wrong": 238,
            "candidate": "K11Pperm_A1",
            "comparison": "D-permutation-loss",
            "delta_Brier": 0.010083940182072497,
            "delta_CE": 0.015710903805240133,
            "delta_margin": -0.10065601318043305,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 960,
            "gross_CE_benefit": 10.66883634946857,
            "gross_CE_damage": 25.751304002499097,
            "new_error": 8,
            "reference": "K11Pperm_A0",
            "repaired": 6,
            "roles": 120,
            "subset": "U",
            "wrong_to_wrong_changed": 0
          },
          {
            "both_correct": 1726,
            "both_wrong": 187,
            "candidate": "K11Pperm_A1",
            "comparison": "D-permutation-loss",
            "delta_Brier": -0.0007335694575786941,
            "delta_CE": -0.0028042591314676522,
            "delta_margin": -0.04239504032619581,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 1920,
            "gross_CE_benefit": 18.02564781597417,
            "gross_CE_damage": 12.641470283556277,
            "new_error": 1,
            "reference": "K11Pperm_A0",
            "repaired": 6,
            "roles": 120,
            "subset": "C",
            "wrong_to_wrong_changed": 1
          },
          {
            "both_correct": 2418,
            "both_wrong": 412,
            "candidate": "K11P_A0",
            "comparison": "KSI1-K11-K00",
            "delta_Brier": -0.0020738022295817104,
            "delta_CE": -0.0071876659999738765,
            "delta_margin": 0.047287172830164065,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 2880,
            "gross_CE_benefit": 94.43877271800116,
            "gross_CE_damage": 73.7382946380764,
            "new_error": 29,
            "reference": "K00P_A0",
            "repaired": 21,
            "roles": 120,
            "subset": "all",
            "wrong_to_wrong_changed": 8
          },
          {
            "both_correct": 706,
            "both_wrong": 228,
            "candidate": "K11P_A0",
            "comparison": "KSI1-K11-K00",
            "delta_Brier": -0.0017523831730169614,
            "delta_CE": -0.014481771034132769,
            "delta_margin": 0.04109993506834804,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 960,
            "gross_CE_benefit": 47.13725873067798,
            "gross_CE_damage": 33.23475853791052,
            "new_error": 17,
            "reference": "K00P_A0",
            "repaired": 9,
            "roles": 120,
            "subset": "U",
            "wrong_to_wrong_changed": 5
          },
          {
            "both_correct": 1712,
            "both_wrong": 184,
            "candidate": "K11P_A0",
            "comparison": "KSI1-K11-K00",
            "delta_Brier": -0.0022345117578640846,
            "delta_CE": -0.0035406134828944317,
            "delta_margin": 0.050380791711072063,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 1920,
            "gross_CE_benefit": 47.30151398732318,
            "gross_CE_damage": 40.503536100165874,
            "new_error": 12,
            "reference": "K00P_A0",
            "repaired": 12,
            "roles": 120,
            "subset": "C",
            "wrong_to_wrong_changed": 3
          },
          {
            "both_correct": 2413,
            "both_wrong": 410,
            "candidate": "K11P_A1",
            "comparison": "C1",
            "delta_Brier": 0.0016407877705638316,
            "delta_CE": -0.001973336253562603,
            "delta_margin": -0.02252523935459822,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 2880,
            "gross_CE_benefit": 100.5069279651249,
            "gross_CE_damage": 94.82371955486462,
            "new_error": 34,
            "reference": "K00P_A0",
            "repaired": 23,
            "roles": 120,
            "subset": "all",
            "wrong_to_wrong_changed": 10
          },
          {
            "both_correct": 700,
            "both_wrong": 228,
            "candidate": "K11P_A1",
            "comparison": "C1",
            "delta_Brier": 0.00868618927687583,
            "delta_CE": 0.0031577572702479583,
            "delta_margin": -0.06591918373106723,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 960,
            "gross_CE_benefit": 46.705382859683965,
            "gross_CE_damage": 49.73682983912201,
            "new_error": 23,
            "reference": "K00P_A0",
            "repaired": 9,
            "roles": 120,
            "subset": "U",
            "wrong_to_wrong_changed": 6
          },
          {
            "both_correct": 1713,
            "both_wrong": 182,
            "candidate": "K11P_A1",
            "comparison": "C1",
            "delta_Brier": -0.0018819129825921677,
            "delta_CE": -0.0045388830154678836,
            "delta_margin": -0.0008282671663637206,
            "distinct_contents": 18,
            "distinct_visits": 288,
            "events": 1920,
            "gross_CE_benefit": 53.80154510544094,
            "gross_CE_damage": 45.0868897157426,
            "new_error": 11,
            "reference": "K00P_A0",
            "repaired": 14,
            "roles": 120,
            "subset": "C",
            "wrong_to_wrong_changed": 4
          }
        ],
        "experiment": "GCA1",
        "frozen_count_replay_passed": true,
        "full_source_completed": true,
        "hierarchy": "role U2 equal -> query_deployment/mask roles equal -> mask equal -> deployment equal; all12 cells required",
        "near_tie_abs": {
          "direct_count_comparison_valid": false,
          "query": 1e-12,
          "training": 1e-10
        },
        "new_F1": 0,
        "new_bootstrap": 0,
        "new_generation": 0,
        "new_query_inference": 0,
        "new_training": 0,
        "no_automatic_new_training": true,
        "pair_alignment_rows": 18000,
        "passed": true,
        "physical_training_combos": 5,
        "pressure_denominator_coverage": [
          {
            "business_groups": 480,
            "diagnostic_type": "self",
            "is_U": false,
            "kernel": "K00P",
            "median_positive_total": 0.00019043470113660403,
            "min_positive_relative_N_mass": 0.0038709044205395464,
            "min_positive_total": 1.6128768418914777e-05,
            "no_pseudocount": true,
            "no_small_positive_pressure_threshold": true,
            "positive_groups": 480,
            "receiver": "K00P",
            "total_positive_pressure": 0.09715941546103082,
            "zero_positive_groups": 0
          },
          {
            "business_groups": 240,
            "diagnostic_type": "self",
            "is_U": true,
            "kernel": "K00P",
            "median_positive_total": 0.00020772922039042336,
            "min_positive_relative_N_mass": 0.0005112117761223616,
            "min_positive_total": 4.260098134353013e-06,
            "no_pseudocount": true,
            "no_small_positive_pressure_threshold": true,
            "positive_groups": 240,
            "receiver": "K00P",
            "total_positive_pressure": 0.05451440299004667,
            "zero_positive_groups": 0
          },
          {
            "business_groups": 480,
            "diagnostic_type": "self",
            "is_U": false,
            "kernel": "K11P",
            "median_positive_total": 0.00018061777092268105,
            "min_positive_relative_N_mass": 0.00041880579813212,
            "min_positive_total": 1.7450241588838331e-06,
            "no_pseudocount": true,
            "no_small_positive_pressure_threshold": true,
            "positive_groups": 480,
            "receiver": "K11P",
            "total_positive_pressure": 0.09587555559376237,
            "zero_positive_groups": 0
          },
          {
            "business_groups": 240,
            "diagnostic_type": "self",
            "is_U": true,
            "kernel": "K11P",
            "median_positive_total": 0.00019551224494915737,
            "min_positive_relative_N_mass": 0.00021388006913025022,
            "min_positive_total": 1.7823339094187519e-06,
            "no_pseudocount": true,
            "no_small_positive_pressure_threshold": true,
            "positive_groups": 240,
            "receiver": "K11P",
            "total_positive_pressure": 0.052420651217068626,
            "zero_positive_groups": 0
          },
          {
            "business_groups": 480,
            "diagnostic_type": "self",
            "is_U": false,
            "kernel": "K11Pperm",
            "median_positive_total": 0.0001865655610807817,
            "min_positive_relative_N_mass": 0.003044328260966772,
            "min_positive_total": 1.2684701087361548e-05,
            "no_pseudocount": true,
            "no_small_positive_pressure_threshold": true,
            "positive_groups": 480,
            "receiver": "K11Pperm",
            "total_positive_pressure": 0.09722117730408351,
            "zero_positive_groups": 0
          },
          {
            "business_groups": 240,
            "diagnostic_type": "self",
            "is_U": true,
            "kernel": "K11Pperm",
            "median_positive_total": 0.00020881923059753812,
            "min_positive_relative_N_mass": 0.0009698814831841219,
            "min_positive_total": 8.082345693201015e-06,
            "no_pseudocount": true,
            "no_small_positive_pressure_threshold": true,
            "positive_groups": 239,
            "receiver": "K11Pperm",
            "total_positive_pressure": 0.05425917567676362,
            "zero_positive_groups": 1
          },
          {
            "business_groups": 480,
            "diagnostic_type": "commonK00",
            "is_U": false,
            "kernel": "K11P",
            "median_positive_total": 0.00016467132725944347,
            "min_positive_relative_N_mass": 1.1319485248769285e-05,
            "min_positive_total": 4.716452186987202e-08,
            "no_pseudocount": true,
            "no_small_positive_pressure_threshold": true,
            "positive_groups": 480,
            "receiver": "K00P",
            "total_positive_pressure": 0.09615333449144642,
            "zero_positive_groups": 0
          },
          {
            "business_groups": 240,
            "diagnostic_type": "commonK00",
            "is_U": true,
            "kernel": "K11P",
            "median_positive_total": 0.00023892201655629418,
            "min_positive_relative_N_mass": 0.0008966172916958891,
            "min_positive_total": 7.471810764132409e-06,
            "no_pseudocount": true,
            "no_small_positive_pressure_threshold": true,
            "positive_groups": 240,
            "receiver": "K00P",
            "total_positive_pressure": 0.06965064342349385,
            "zero_positive_groups": 0
          },
          {
            "business_groups": 480,
            "diagnostic_type": "commonK00",
            "is_U": false,
            "kernel": "K11Pperm",
            "median_positive_total": 0.0002033995153656997,
            "min_positive_relative_N_mass": 0.0022676490406413766,
            "min_positive_total": 9.44853766933907e-06,
            "no_pseudocount": true,
            "no_small_positive_pressure_threshold": true,
            "positive_groups": 480,
            "receiver": "K00P",
            "total_positive_pressure": 0.1006542078235314,
            "zero_positive_groups": 0
          },
          {
            "business_groups": 240,
            "diagnostic_type": "commonK00",
            "is_U": true,
            "kernel": "K11Pperm",
            "median_positive_total": 0.00023229988047512878,
            "min_positive_relative_N_mass": 0.0025704905939861675,
            "min_positive_total": 2.142075494988473e-05,
            "no_pseudocount": true,
            "no_small_positive_pressure_threshold": true,
            "positive_groups": 240,
            "receiver": "K00P",
            "total_positive_pressure": 0.06083653449511021,
            "zero_positive_groups": 0
          }
        ],
        "primary_U_alignment": [
          {
            "defined_cells": 12,
            "diagnostic_type": "self",
            "distinct_query_contents": 18,
            "distinct_query_visits": 288,
            "incomplete_cells_make_global_NA": true,
            "kernel": "K00P",
            "metric": "overlap_plus_soft",
            "query_content_keys": "[\"https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching\", \"https://en.wikipedia.org/wiki/Computer_network\", \"https://en.wikipedia.org/wiki/Domain_Name_System\", \"https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol\", \"https://github.com/RakuLomis/TrafficTracer\", \"https://github.com/numpy/numpy\", \"https://github.com/pallets/flask\", \"https://www.bing.com/search?q=beginner+guitar+chords\", \"https://www.bing.com/search?q=indoor+plant+care\", \"https://www.bing.com/search?q=network+traffic+analysis\", \"https://www.youtube.com/results?search_query=astronomy+documentary\", \"https://www.youtube.com/results?search_query=bicycle+maintenance\", \"https://www.youtube.com/results?search_query=bread+baking\", \"youtube_video:R6MlUcmOul8\", \"youtube_video:aircAruvnKk\", \"youtube_video:aqz-KE-bpKQ\"]",
            "query_visit_keys": "[\"01ceab4c5783ba135d98ce429b137a015a224ed7020c0bd2aac67687fa717883\", \"0218db68cb50cbadd52e943b3a9bbdfda5fe1bb5c04ea61f4ddaee7790ab08c9\", \"02cb1aed0552f0489f98e3c034c7d4d3f77aad2f12516350b033401291856de9\", \"034b1ee007143c0933d70bb05dbbd48d8c4ba33966e2d6d1d8b98de3985231b9\", \"03e48f50073a691e57a8bca4d6204ff11003cf8daba604347723ce4161d15a5b\", \"03fdbe6b2cb5688fb69e96fa69c0f8003988c7fcd7ba0ca348cf1cf10aada81d\", \"04f6218e09fd4953a2a792846d431027ce994c4b2505002b8e90bba01f974d2d\", \"077170cd95f7dcc8c9b51c1b5f0c87817e9474be613e917c178334a74ca65a2b\", \"089baaae46e23f1ff4774e2265447cce3e7a4ad08f6442a28eb5c60349898ccb\", \"094dbfe0d05648bc8744f3b33f0d98bbe3cfe6672e7457e5ec019c2b9ff88351\", \"097824151132eace7b3579e9b6cd98f6c187621658288bb9e6e33b5e29fec966\", \"09e3715b11aa044c3f8610bbc3de66735330ca5081e005a435c2477a09948edb\", \"0a020076f207e8a4052c2d33b21e3ef4398e5d89ee05712f28c592fd51e6f178\", \"0a602de92783dc9b9d08c22db2f1ad723992a2e4ef0ce03cced43b6956bdecfd\", \"0b6bd7cd8e114d64384333b7c7093af3b7b2df880a0d95afc74c26bc75c5cd7a\", \"0cafd0d377600dc90f3261dcd839a56637dacd438322ea5275814b82c0199de6\", \"0e1e2eca50e9ac747fa94a81106095470660e5798e743b17e1b446d1b41f764b\", \"0e530b9ff3304a3e9b81d99e679424c896723477018a504d06fb64ac251519a4\", \"0e6ad5541cb9fecfb5ce6041a865447a485db707b658504bf259688f62b85e06\", \"0eb44ed797ac04ab27595239f0fabeb8547c36a600fce25a3f7563c7d2453518\", \"0f2021b871de8704c9942d095ba7a93d3095ac3fc430b98844c633d03311835a\", \"10086ed689855734f58cc031cc278e33019188fd8ad2a9e98e21b9aa77442b63\", \"101921dcdbfd5e96b24c01052659272b06f18b55430ef510ded00599c2cd19a0\", \"108ac73eff564974494260086b45ca217bb579dc68c6aadc028cfa2a449dc092\", \"11b83a9973221fd1e2d948f3904821f040c46c208a0212e8e4caabb43ff84fbf\", \"12604728e03ee53d34fe2cfd228521bfb2439dabb8cc56dafa207010a41c6314\", \"1325bc420827cf0959124d13ca1af08dfb793dff7a76f5b55e36f3d243abad64\", \"1394e024aade3927a36161e2c1e2f3c14f9f492588602e0438e8cd10003752c3\", \"14f8a5aba501eba0842d5d98da622700322fc51e0dade1f5e83391370cf4da1c\", \"1634019731575933d2567b238994137402dd8a362f3631960b328691c0dcf286\", \"166c37c8983cbd70511eaad6ec9b3ee169708320998dc5f25106f5154b3a495c\", \"172d3a47664101436803c38a3b5b740aad4e0622d48a332470c65e56912ca706\", \"17456aa6698e1f2804d74039521aa1b4aadaa0b2d4a925d9bf371f8b39b1fd96\", \"184b7e5e500921dcbba3787b654ca9d2e115e2e0d1837d3705e19c12c346503f\", \"19b2577becd1f68d8d1d5557aeca0d38e1dde2f85928541d352de4be7beea6af\", \"1b9c6371a19deb0ffaacadd6bfa556eef68d357b2a7b524ceb46c6a8f1ad46bd\", \"1bf5de3abc16199efd9572379cd6d8e2b5807a61c56162f34a7514efd9b53f31\", \"1c123979e7186c5cfa19b2bc7aaca6d0bf42269ee0816e087d052ebf2f91a669\", \"1e7b90270e34f6e735884d1f22c90aa66083f24fc4ba7575762c935199b9c71b\", \"1eb0cabe10713af70a38b971b9825cbdd11d8cb2764661ffffae7f7920cc1aa4\", \"1f460f2f39c814983d8ea22c856c2c4de4cf8b14e7826d9378b7b1697f7dadb5\", \"2159f4abc6adc66604363606709b3a42765cabf7e2dd436c809e61823f1d7313\", \"2170553211c2b58cd8d8eb2ac913ce20caf215bcc0e988457bd7c92dfb098cf4\", \"217ea5b666abed4a15073ae4fb796d4e89e3a9ad3aba004f5376d4ba0aebc8d0\", \"2293b122f1981a8eed7ad0cb719c484b9b665eee507d39682cc270c0291250f7\", \"22fbc434e6f0515626132f9cd25f484526d31ea1de7b085d91b238d1a83ee60e\", \"2318a3c9d359abd3b1ceb36174e9ca4bbb673b536cafffaf315d46d99d834a0c\", \"2415fc3671895e4cf3cee65385729865e0558d7fa71159f119338fbf85f39461\", \"24741bab4b168eda5c4f4a41255f3ac2ca0e00f0a7a58864ed22d4d722cee978\", \"24b83b01e4773737bb4513ec9910d3881450af3c8b8fabdf75a234d649af36c9\", \"259115fcf879654711a29d47808f49d009cdaba153c3e57e7e7db351bd318ced\", \"26e28e44c399400e22dbc81d37a83c4a39f119dd3789adda0d65b3bfff925e39\", \"2789390ae9eb61b5796ccb87e79a9ec9be22965e959f37773e28a64d9f9a1bb0\", \"28b95c53e8c444954b4317c16f219ea5aecdfd966962b181b544682a77cb7736\", \"29b4079669d146fa9db8264a0e36d2aa3a12793dd26456cc30c4c78b15feca9f\", \"29df93c487d06321a2afb866d9aeba3e20d9d0ff6b07961b5d96906c3bec2b1e\", \"2a8cd89925653cf6db22fb75dd26b5dff0d1ba038ce826ac2c566aee9034dd96\", \"2b735241e908e9f706725812867cb271759979b20c7bcd09bc6ea5881b99a6ac\", \"2c8dde7866c6934c6c1862a8b00bbfba7470aef7a1493f5b461d3b63c490f72d\", \"2c9036115a714edfe3b62b6678f170363f7c63eab074235d552b647c5606e062\", \"2f17eb49279b4c49ae603198eb0950db0b2c5bd2f32ba8695c838c501c85c6e0\", \"2f7292a73f772499336f727e4fc8c4c06afdd97897337510463ca82c21893068\", \"3002432dca98302bee87cff7af73fce29cb999093d4383b33c586b9eb2545035\", \"30441de7fbfbf994f0c221107dbfab0c6d9a77532fb23fe24990c09151b17811\", \"306ca36fc450c34560daed2b5808a02d22e96d9f4d7098e6010e78943ca39d8e\", \"32953b7e21b14654c8654da21d2a0d8a807825c4e0c0d122fd8e55adffc07733\", \"32ab15bdbdaa8b55bcfd1af9f6946c09a2b280b60c509c922df2dbf8d3d23769\", \"32b73a4edfbe535a6430aec8dd7f595cbd3e7ec61f0058815b6ac8f0274742a1\", \"332d2d24f146b10fb7948a7aaaa78c9626152d2ff4a55c68aa90efcf42ab7b62\", \"3362b6e112496be290438fcaee34df49a0962aeaaf616ee5e4389ced27bfab51\", \"33c13df4c8b16150deec2519baaac73848a081d8d9d3d30dc6d4e09108769d19\", \"353eb838ebd19c5df593b9f678706bdcd3cf4a202c14ab2d134fff1bcb5d2a2c\", \"3631bb44b4a11359468ed8ba84d826e8f73163dcdbc103ca1ab601d32fbaaee8\", \"37434cb220c21e202e0f093f181e5ef84384ffdd3f270f712b75694ca560608e\", \"37c6d3ba31b14a2db860e0e2af4860e52bdbcc2be5681dc79b1b91b64423f13d\", \"392ad04c94e7db2f8bdfab2cdcc090aafabb9329d81f4e0bd2d8d4a805901d23\", \"39b7a953b7c78dccdbb906b3ee3e7fe92f2ee7c16ff759d4bbcc37063ddef2b0\", \"3a6841d66e5bcc38cbdb4dd9b3e48868c265863b870d149ae7142a6e0e0b3b1d\", \"3aae47d5da95aeba1676cdc85e8f92ce59bd43a83afea11e99a2fb1f4dfcb10b\", \"3af3a6b6375d92dcca807f923419be4e6901ffed878c7b3dcf40e90822fb15dd\", \"3b24a8bcf94b811803e7154d06cd9ddf8966449a5230cc70d0bea89c4b462ef6\", \"3bedf040f5dc497f0d316741947f580abb54a78a126cc31ee3b81fe0dadc3d06\", \"3c06695ef287fddd9b969f80e321c3179adbffdfab8f1d00a00e07295eca7771\", \"3eaa4a5b900f8196ebb343cd1ead21fa384653dd2f85c3b61c77a7878f03dc79\", \"3ee7bffab79b8c95908a65d32e086b840b9faf9ba4967796990a48f37466b5fd\", \"426ea772de918c9cc333204bd9616a6d8d56cc4a070c6850a8f36478237a3bce\", \"43160ed62740b0ab71bc40ececc6c8c1ea3c146651e8a91302cdff1b1d7d10fa\", \"43737f75a3793fb71ce1c1c8880baed0dc4ccb0d8394bbd7dd25e30a087cfafb\", \"441901771c5eef457dd670657e1137efd538e177240b7a54db8bdb8b7eb36a7f\", \"45a7e41e3c2fd72afe000cbb5f10be00ecdc1055d6ed705e4d61c31aa2ccc601\", \"460f2086538d0c4a759b54365ec5a263447e39959e4e5a11e7a234b851437933\", \"4611850a2140569da9a5c0011ab11b7caf40e5ba05e8cbb5bd499d7f0cfc4ab1\", \"493056923975be9b1da935901c61f1dba297f37d1ed820e42ad2a3a36174fec7\", \"49e698974df89dee35c3c85c85317bebab065faf7b47aac0ad36e2a1ebc24440\", \"4ab2020d0f4f42ce562356a5bab499a6b6668c93a947660a3825c471e9191ce1\", \"4afae3e02f075e01bc895a98be42a712e83b0f699d3cc8e3e0b5640b65065e62\", \"4b1c2c875c1cbebdaabd470e8dff4f9902d6035fb2d111a37c6eb61f75053c33\", \"4b7fb8fd9f18f9581cd780b23768281b970b2374e0801ed309583b727072b64b\", \"4c72aefd42cc438eea17675d3354ca4f9f696b531541ea631409e5aa9a9f8bf7\", \"4ef83c5635167b8f5a765861be240459ddfb4e2fd8707e4e9e5e47bc30cc93c0\", \"511d8a44bc8d409a91d1766a23957e644c3b6968cbe27a5b3762d58c3f948abe\", \"515774370522147f9ad92192eb2f677da899b685b13c320bf35b8c4919597305\", \"51754b5fe5c40536078e00bdc91b9c64990c9fc28f92389e145dca2498aebcce\", \"52636f12398c656a9f800ae26e57f9cdbba4fd4ffa6d7f25c0a37e1215070609\", \"54c7964c596b038750521f99900e912db74f4172fd6d6e633a6bd4624050847e\", \"584d862039d600fe46a23716c03c64d8611a78b337233dff4e0fc6377b9263df\", \"590ed0ade3d2a629246d430c0b68767a686804e9cf7ca48211b5a09281f56c0a\", \"59b64bc4aa0ba59b096e6b52642b65e3abe25af4602c4f97b546beccdc467787\", \"5a842dda3cf18ddf896ca4d8e637b8f1459047cfd44a513aa2228e5e3efd43d3\", \"5b142b5149d4322181a1ae9fadbdb41c78ecdceea46e19baa7bdf0e824212602\", \"5ba852c8956b341042eb5f0e78ceb0b69573e49f2aeb1242cbb0abecb9528b75\", \"5be12e5d8cd75a5930e6e87b4f67bc6ed4f2824d015f93555ca2d288b8e0db9a\", \"5c394b7d88f69717cb79979cb71ae78a3311ba3b6613cc6a6cdcca8bd4d3bd03\", \"5cdf858af18fdb3cec274c49e89ae606207080e893df57deb423812e5d2a4a8f\", \"5d51221420289bd5177b35a3e961b6a5f7f41cbf3b2b5fb773f94b088ae01466\", \"5d82b5803b3254691537b4825cd68a354c48151d4e89ed7139b4df6f09c5a56d\", \"5dfe8eb7f4d5e472b56ff873f30eb7d0848c08ae40b604beb19087d1790a05b9\", \"5e1fc822999060348a6f9d475caa8be33bcbb0d097a5d9241e386d22d586fceb\", \"5e3c484f7baaf2f6b06275b67dd29b2a0b331f149523c75f219711ec4d98cb06\", \"5f29bcfdde68207924b46e77ceaa8163086bb9697e6634f00fb96b0acf0be2c8\", \"5f4edb69c1ea2484f6cc929761dc84a504cd7e2da144b6fd3dbe9ba8639d9ceb\", \"60c7057d8a4285d5c67b9b513cae1c5e6c35045c32ca3a08bbf6d27396312a49\", \"6130b2dbdb7b0963c8d56274216d8758dee42c6b2c2f8a3cef4841547d5435f7\", \"61d7ab1a9d0eaca9a7e7f7d8f7e4aeb91a570e69be05e46b6470ea379167fe28\", \"6362b87b1124a02ae56646c385b17582f7b5c0859d2ffd49f91074f56a4586b1\", \"658726878e21c97d2f60f415149169dc8a70c07b63cdf1ca33534f7ccd39bd00\", \"691e8c5c7fd9ce5baf78e594d4de174840fa73953f455b19b63e8b8b4cbdb1dc\", \"697985f3845457109f9d9b58f8d88f43e4901c877c706c46618ab6203b3be5b6\", \"69fe837aebceda2b958fa2d95e0c8ce64599cde0629690653923a9224ba00989\", \"6b76bdc70471d6950cbc3c66df8981f2537cfbd2a33b0eb7627804897b485158\", \"6dacc1f7e6649622efe348dbe59c4c2ddb2b205bfda1dc552e4fea9eea2f1bb0\", \"6f0a0cdf755b08308f82faa5744ae7ae8a723590a720716b697c045542859266\", \"6f1af5ab15d43e5010e58ffd76336ef2066f7b0c0ba6026ed77571733855cd21\", \"7045d33c6526cefb943216369bd3cf1e762a88af76c158b5362c67edc07da93e\", \"709454e5312535c76f46b23d7499b40234e5cb7edb8c9bdf57944078c54499ef\", \"711eacc87cfcbe1907c4843dd58edd81ea71b8ebab7435179150f8d6c882604a\", \"71ae7b0c146ef99163ee715ba6d5425022e2c5ad845978d500368ada1d892433\", \"72a3c51e9ad8d8646fae4594c7d12187966a8a23d83ff5e7c40f17b2217a219f\", \"7305634a9d3bd5d152c2354ad008cf853e80d982a08ca0f3a5d02dff05ffe782\", \"730b8f98be0a830dcd8b7871619b4dc685a52baa2c260d8eb753a6fae09a24fb\", \"7402068a7f923b7546a83b81ba91a0dbdd090ac5b11cd6b22e0c71fa25951c24\", \"75d85e53b5be5d179b993a5261fe9ba9bf0d55c8be191cac9c33fc0f060ef4b0\", \"76c1539546d3c0b2c714e8b00ac6a0893b4d398e301a74abd96c8a6172009a86\", \"787fceaf7992425c446f1bd6ce8082f73d95583935c9db957caff57e943e194b\", \"789603868208cc7e4eac3a5b0257b0c622dfb96bdd16626221196ea1bb2649a1\", \"78bbabe91de1d0f923afb15479220b666b4834b86a6c6adf6633d53043ca7c65\", \"793ba8d172b789f6b6f770d136043f106a17fdb37367c7ce89db0cd9c2731c82\", \"79a7a9d5d495224d4662426b7de7983e773e2aed2df1ecfec214075d1bb16719\", \"7a27954d58bfa35291abfa63b169d70409942db6b6f854bd643be4e352c520e6\", \"7bfe8c68ef91ac8dfa02013c7aeee81a71283c264f6a88e130980a8b9fe6239e\", \"7ce780de9bbecd4cad15f2a3539e9cf243e576eebf398f3891ef57bf89d0e5df\", \"7dd9515d28a76e0c5af7e2fd38e4d2aaffa3db5730975172ca481531229b6309\", \"7e6a0eb5236092a0e6855b6c75c47c413830143d375653733aba24c5eda6267c\", \"8016c427d9ee17d942c291d6dd90bc4fd6aa1dc7af17d69edea0e179ed450e97\", \"8042bdb1605c11cbb9a3186d109e3a3e3b5af17820436213a8ed604f169df702\", \"8153fe5bcce7e058247fa5cbe7150de55c12176c75c2d1ac0eb671e19283d1cf\", \"81a1b43b15d8b63a6589cc1d4a2712fc0bb5fcb5c8db10334da3c6c1d83f854e\", \"820ce2c336f2290400d271068f999e64578385764f78120621047eca0b709b86\", \"83199c834d4ec1d845025cfc05367d8f1dd3a04f6ce2cbc98429f29f6be95fa8\", \"83a3e5fe4f000d0cb22b4711946134d4f3390f31691ef86f27f3ba5cf570aeff\", \"843b8aef1de4f7c0498197359fe003dc12c285e8386ec76f858c45d2999e9893\", \"867d5a8ea26b2b464a19f6355aa2c84c0d9a2f365ccd1445ed9a2245064f0455\", \"86addc30389a04debb31645a8309c03ef15c0261ce534e183950fa3b1bf76315\", \"87a83fd9a6e3d0470f161ef848b4377cd75438a5a7521a73371d8276c404b05a\", \"8878778a3182be756e5f8ac170cbc7b901da83ccb95b7ba9b8f19abf91c6edc9\", \"89499bbab648577e922ab7e45cbe74f7a96f35f5cdd66eae397ca2772435861b\", \"8a550791c87e3163d3329d4032debcb3bbf5dc4d6103ba577b564681289aeb8e\", \"8b738bf2b0f501e0ad39e5fe8d9f2ef04a5314bacf2007bbd55c63b893676a58\", \"8c4eba0e465bb789be851aeed06b377117475aed0de2fe791623f1a02f191904\", \"8f60b3f1566304f0cb7415879fdb201dd381a1a9ddfc4e7462734f60053e0a42\", \"9068de0905bbaa8bbbb3a49d321aab90ec0e741f82e57093a04ddc6d9f8256dc\", \"933e43144f8c95bf293056c09565c6c5717ed0f06b9d88fc3c97cc0598fde1f3\", \"944c4a927314fa3a61b3cc67bf1c32ae817b2d7a3bed3da16f17eb6812a0912b\", \"945ece3d7e910f1eb0cfb383450385ac57a8c96734ac31b8d2a26b4db514d8c3\", \"95c52536a6cef94bf9cb6ed94352e86dd69f0ff955245695fb9fae78fca506ff\", \"968331709dcab3c2bb5159d3f80a0b85622712ec5732e53df45ed9c4002b07b3\", \"985dcdf60800d67af460706683eb00add03ab4a14b16ccb039125f674ebb4ab1\", \"988dfdcac6a8a6f9aff4c629dccc63a136e8e1671a0bae38178e1f04218e8123\", \"98d1a53787b5ee7d47abaad5039563a121afc152c7acc772e0d45cf5974c8ec1\", \"9a544ffa9830b9c9c504f2379e79d1325a7c8d3a472b6f5c8d5597f66b4f3556\", \"9b53fa4b136ac41d748042d5a759f3306bb289d5ee21172d94f810a78b98fcd2\", \"9c04c72613a8ba804b833fad62273d426914ac9a1434be8814322d53899f23c1\", \"9ca5c72f04bb1d86611dd194bdfeaed82464928102fe1a797cb0b916be5fb5c0\", \"9f7050e01813149524f8065d77954911819e923adb1b19f608a2507532a33a23\", \"9f79b8a6a2ee59c0a017b1d3977d3606d1fe893c0bcd64257ecbea696fcff3d2\", \"a221adf80286d7ea82f9ec0b22fbd80d0a65b9f286f21ae6d11dc7f82342fec9\", \"a39e88132ffa5c0e23c656bbab0a092d7edfda923040fc1b8ec025f6b9a7f509\", \"a439937ffba2fb64163110378955cf8115c55ef3485f531465a8832e2d89b0e7\", \"a4efc360c31579f5e9116a29b9c94519ec82766ebf98321cf5e63ca2e015653c\", \"a58e8e02465cfea7b1b4437948c24f5f2e4e6190d0484e42c3f34b333c6ac13a\", \"a5c1c7a1eb6fc785d86b3b1745d3786114d25556f9e99ca60c047b3f4b641f7c\", \"a5db0784f1e4a5f093eb58fcd7133ebdf379d0c2feb041d9ae04a02af5d8f37c\", \"a6602a239d62a3ab097bcf98b066f0e9926b84b1c618e93287b5c6fbc3b214a1\", \"a6e0e9a6a481336f8fdbbe01837a0692b1938ec21eceb304a8cc76c2e10f3b26\", \"a727b866883542ec7e613833cd53dca26c81e6f6a6512646f373693e38151eac\", \"a764cfde23ba628d106a4de7bcc39f2e349ce99c2cffba2198ba027e7a83671d\", \"a7c2a49e8d8a6d4e194855b5bae0dc03e9f22b502dc66d44b029b7d754252839\", \"a96bc6cddb9b790e88b26b3e549b95e4f6d5110857ecb4c7a41f45b421e13c13\", \"abfb378776fa8db68e5e8a4587dacbc37126c58f4852ce89f19a432ee30f4558\", \"ad759ac53bb46a5271910596c4cc384084ce1af56ec693f789a20db1f39c7a31\", \"ad96e8d0e936853fd1a391f6c5a50236dc623855ec347497ddf7683dca4cd3b5\", \"adabdd127e1eb05d799e48580bedd3d0db14167a67a9cb7a55760a342eb3e0e9\", \"ae3abb53e14c55ba328c71123182b3f3f43ae1da3dc3a33adb9ffecdbce2e5f1\", \"aef9922879ff80b7a42f112b580ead2e63881daf0cb114dd25442a7afc4dddbd\", \"af52608f595c77a9e25278375738c4ef448bb539fcad5d1ff00f3e28e9fb3ec3\", \"b00a157fd65c74d98e00c7f3a2c963fc3c45e37d2fb50489e697eeb9c72abeb0\", \"b10364b94eaee7360cc176a6aeb58b3c4e8c3335e3cdd2df2542eef1d89c734e\", \"b2a248b38d64edb39e04f59a7307735013d34c8056df5bdec012fb8fa74cad26\", \"b512a5ad2b33ab1b74e21ccebda05cb80469590934f2c634986abf2503137ca0\", \"b5517f8c15daa37ddd0cc90497f01e2a14eb3b3c730beb87ad6df7eac8110b4d\", \"b784739fd36101dfedf98bc85b0340cea008a2e8577ec5672cae3d7bfac97acd\", \"bacd251aecaed03974a8967d64e5bfd531027ef999143e387d2711de233cb50a\", \"bb8056a12085354f4a8d6a50dfa3ae7244d79436c953169d98229c7a7be39f49\", \"bbe06ab7b553f803a5008cca6a89e5435ca0b867c5b2dbd475e1815065e8852b\", \"bc8119e0dd642404b902bb2c4978d0d66fb30c535fcf5b5cb8cfc81b771b5846\", \"be93b39a60b64da3995560d2613c8984aabdb29d984aec443549993434899412\", \"beff471a827566ed2960e978ded2f5e792af16d9d9eef705b81ac1448cf009c1\", \"c0e14c41b198cc444da334dda223f1461ad3fdf9725045037a1b403d184a702e\", \"c10f67dccc1cc8109644e9c75f06bfb0041f27e349c8b20ef21505c78dbf6015\", \"c2303c2d115b0d02a4f6600966ee4129e0fce985c5c9c0b2dbcb20cc8b671dc9\", \"c282aa610c729bed6cb8fc2b215463396bc829d9c2a58c413beade91897471fe\", \"c325e249789fd4104eb85f59740965b32aef42c4fe8874dc0fe9265bedc72228\", \"c370749e3b611f84ee88671129f3032ea4a2a7e5484efd2a11ba00654a7fe0ba\", \"c3d1bcc0ab7cc82d28442ee46e39463ffa14c329baaeec539515c654454d00d0\", \"c45be68861a61b4745c51fd095c33b915acce79a74940263f524b72caabea940\", \"c4723e7ce0f2de8d02abd2fa8923288e3d30e5fec869a7adc7428923c7734f33\", \"c47a062a74b11a8ccf4663e76a7ec43c78f7731d503408fac7c02454d5b96e0a\", \"c670eab18a2ec206a829869a11e2df8c4e9806b93241e8ba281961846eacb538\", \"c809a44248f0b8bcbce6ac41a92181646bef6cc07eb0b95e5be443339c9f3afd\", \"c89a66bd519f8f1ece2c050afe711a4b7d8d78c07a61ef3a13973a6c9a95bdf6\", \"c9117115c404c673f261c72af31daab9436579743cea4d8cdc8d7a4019e0f8a2\", \"c99b38ad5d76ffef9fbebd2978082a7f1bac42aab87895578b0f6c065c4812b8\", \"c9e806ca00172c14abad739160f250427bf6c6f52ef59f41a365973d7b63799f\", \"caa45fb342118e4116ed23d1f0e2c90650345cd52666534fddfc3d5167837e29\", \"cbf8136f4c9d695fe25f109ba80e628418632444f07c2f056cd2c7d91b38bc10\", \"cd0d0484cb8a22befdf47f879a08c58d9b0e1819e31e7ad12a9e56b81a444791\", \"cdf74c9aca42a99aed674c630166912dc7fa1e0784df8c1fe752a6d6b69ed350\", \"d372a8d28fcdc3b9a41ca023c63a680523763ce200791916766e358c1cbe562a\", \"d399c431a96d38f96a4096751a3541b4125c93100f8ea6682629489ec5270572\", \"d3de711ce0a6a05905ae757f77c561a44ec59586a4a57f1914fdf0a6b9f848b1\", \"d47ab98d248cb9166e71adcd4f8f7c37eba18084e962be4178483eae1279ecb6\", \"d8bbddee971ff7c981c8571e5574e9c1d6ef67906d313cfe568e68d2c5e72445\", \"d9618f4384cd9275d6e8175407cc419c79d07a2cdd8712079c2ef070d22ab048\", \"d999513a121d2455ad011978c9660a312588c5e5a2811669877f824bf1a16c1d\", \"dcbd866db32313f298fde3a46147b583dbf3d448be1ddeefd4f639077b935607\", \"dd1601e843b9b6a390bbeb3d7fe0cfd6539e8ad3507001fbb5d5c42b7ad04fa8\", \"ddbcd948e2aa24edb1fdf7cb4c2ec3edbf1a4768a58a1531e1c5314e4ba55d7d\", \"dffdfc9e22ef53c9883a4b84260faa951051a189ef510919f721b8b81ebb054a\", \"e0039591da9eb93ab685960c017774145679d558ed0c24c3841727b7e9cc97b2\", \"e05dd3bc53653914e96f87304ea8fb6cc2bd8d0ea95ab1d58509e1c7a973b63e\", \"e16510dfb7be07f2d9dfc7dc153a969013a3c2062cbcce54468a763c3da898d6\", \"e28093defef840c25cf47bbfac57c9013b006c8ff1ed690aeeb5b4a977e05824\", \"e2ff691d68390d88d6d6c6d3299af0bb81f7a41e9fd36e4789b2e3d1a981d16e\", \"e32e9dfe202250bf43bfb9a5db64c09afd207a8a2e046ea65b021c01702c8531\", \"e378296dfb31feb2bcc2ab5b41e5a7909ab76dfc1259b811b5771c415942cf6d\", \"e7a8537771375b0585afba6117d86ea18cc0475116c04c877f6b2ac04a762eef\", \"e8b1aa1c87344c18443ad2900b207e74bcdfc5feaacc1ee0b92bae722af329c6\", \"e8c457b57f23689cd35ade54d5a72174bc295ea109df4a008a4cdb35dd4a3747\", \"e9119182859967f164f3c01b9cc8809861bbd253404c653c9829ff011897b8a1\", \"e91361115163c2d710496e1fa18cc9eebf20dcc4d06a1c090a83b05fab4c2bde\", \"e9bf87537ecf618ccd7d811cdd97706f7d99c35914abba11339a542fbf5d3e7f\", \"e9ed71d51cd4152340a5be47113360f2f85ad467d54b3f4200d1d30f571e891a\", \"eaecebbba53f823ce6c475bfe6941e101e4bd6b53ff72872d3c0a9cd714502d5\", \"ec5c2bd29db94e89e5bdb2730159ee0bd6632fabe17e56cfb6c12186ad624a25\", \"ec6bf57702907251fd7317be0f25364b29b8c2fa337fec0e24392835a413ea09\", \"ec7cf2ab1c70b78ecad01cce7d1c3fa014720780d3dcd8bc405e6ab10bfbad10\", \"ed1d8ea90c4752fb408855daee4a9fa8f90afc2944c444238cd70d973982a3f0\", \"ed49fc4715e7fa6bd6c741a7d0d8884945b4d2dfb08556affae5be558e596ee3\", \"eeee41f911986d2db24812572fe292c5ed0bacb081a2902ac07841486e010a67\", \"f2df57f70744f73cf179553229e9c12502a47c52553cb2a793cff58725319ee6\", \"f2e837424cacf36a6f02adb7329ed8f4a8f0a973aa2dc4cde1f01dd74c9243aa\", \"f471de63e6bda16f480eba6467ec5c827bc35dfabbe6b75c708b93864317d766\", \"f66ed939854dc32ced5d696e46a48711473bcac83954ab46cf4cb3bcccb07120\", \"f721033fa4bca4d178f9a3a0911a525b23815a20aba3f21fcce538463413ab46\", \"f758d9a99d1a20ebc49c805e72850d1965e7ba6f900a950a53d667e8364b06a8\", \"f7de5a06e0875f76ec33cc7ed7d28193344682f6b624ece9cbcc31f15cf76593\", \"f860232f3c17e451910a3128ea09ecbe2df0419ff53cebd639ac96588a7be72f\", \"f95ddf4cffd18a2c81ee73bd70b194696b05b244b1c3a646b002585fb5d4fa05\", \"f9cdbc770504958974652efc1d616c013ca992990ecb047815d7bd9eb69aab77\", \"fa646d472fde89340433fac18f34b31d448d0c3307dcf27255ba4cbfce929095\", \"faea32276ecd0db773e3e86d4546e32b1e7a76294e67b5660b1219fc30e1ca92\", \"fb7d81f81bcb3c5487430fcb9f805b71849f6541c493534bd8b5ce9dc19bf406\", \"fbb5a5bbfec2c3845c6f5f4cbe16229e9e63486dd85dd5f1b433666270d13eab\", \"fc9ff99b2ce24c862bca1039f30294ef907cbdc0a7f4fbab3a07f623092df4e2\", \"fd386bab201c0e6b48eb0ea18f7499f8a6f88d704f9925b34ebd70fc36b4e3f0\", \"fe662fcbb11305376291bd94498e7345edb254575e9d5492b2c3d816c8d2bd6d\", \"febccfa732cd7a1ba30c15db14abb8977e51b3651a63663793e848f4d3860171\", \"ffb308ad5790d19e02521625cc6e5b71d4ddf9891f0b0a5b0b24cc79558884dc\"]",
            "receiver": "K00P",
            "registered_cells": 12,
            "registered_roles": 120,
            "required_cells": 12,
            "subset": "U",
            "valid_roles": 120,
            "value": 0.6769593587508204
          },
          {
            "defined_cells": 12,
            "diagnostic_type": "self",
            "distinct_query_contents": 18,
            "distinct_query_visits": 288,
            "incomplete_cells_make_global_NA": true,
            "kernel": "K11P",
            "metric": "overlap_plus_soft",
            "query_content_keys": "[\"https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching\", \"https://en.wikipedia.org/wiki/Computer_network\", \"https://en.wikipedia.org/wiki/Domain_Name_System\", \"https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol\", \"https://github.com/RakuLomis/TrafficTracer\", \"https://github.com/numpy/numpy\", \"https://github.com/pallets/flask\", \"https://www.bing.com/search?q=beginner+guitar+chords\", \"https://www.bing.com/search?q=indoor+plant+care\", \"https://www.bing.com/search?q=network+traffic+analysis\", \"https://www.youtube.com/results?search_query=astronomy+documentary\", \"https://www.youtube.com/results?search_query=bicycle+maintenance\", \"https://www.youtube.com/results?search_query=bread+baking\", \"youtube_video:R6MlUcmOul8\", \"youtube_video:aircAruvnKk\", \"youtube_video:aqz-KE-bpKQ\"]",
            "query_visit_keys": "[\"01ceab4c5783ba135d98ce429b137a015a224ed7020c0bd2aac67687fa717883\", \"0218db68cb50cbadd52e943b3a9bbdfda5fe1bb5c04ea61f4ddaee7790ab08c9\", \"02cb1aed0552f0489f98e3c034c7d4d3f77aad2f12516350b033401291856de9\", \"034b1ee007143c0933d70bb05dbbd48d8c4ba33966e2d6d1d8b98de3985231b9\", \"03e48f50073a691e57a8bca4d6204ff11003cf8daba604347723ce4161d15a5b\", \"03fdbe6b2cb5688fb69e96fa69c0f8003988c7fcd7ba0ca348cf1cf10aada81d\", \"04f6218e09fd4953a2a792846d431027ce994c4b2505002b8e90bba01f974d2d\", \"077170cd95f7dcc8c9b51c1b5f0c87817e9474be613e917c178334a74ca65a2b\", \"089baaae46e23f1ff4774e2265447cce3e7a4ad08f6442a28eb5c60349898ccb\", \"094dbfe0d05648bc8744f3b33f0d98bbe3cfe6672e7457e5ec019c2b9ff88351\", \"097824151132eace7b3579e9b6cd98f6c187621658288bb9e6e33b5e29fec966\", \"09e3715b11aa044c3f8610bbc3de66735330ca5081e005a435c2477a09948edb\", \"0a020076f207e8a4052c2d33b21e3ef4398e5d89ee05712f28c592fd51e6f178\", \"0a602de92783dc9b9d08c22db2f1ad723992a2e4ef0ce03cced43b6956bdecfd\", \"0b6bd7cd8e114d64384333b7c7093af3b7b2df880a0d95afc74c26bc75c5cd7a\", \"0cafd0d377600dc90f3261dcd839a56637dacd438322ea5275814b82c0199de6\", \"0e1e2eca50e9ac747fa94a81106095470660e5798e743b17e1b446d1b41f764b\", \"0e530b9ff3304a3e9b81d99e679424c896723477018a504d06fb64ac251519a4\", \"0e6ad5541cb9fecfb5ce6041a865447a485db707b658504bf259688f62b85e06\", \"0eb44ed797ac04ab27595239f0fabeb8547c36a600fce25a3f7563c7d2453518\", \"0f2021b871de8704c9942d095ba7a93d3095ac3fc430b98844c633d03311835a\", \"10086ed689855734f58cc031cc278e33019188fd8ad2a9e98e21b9aa77442b63\", \"101921dcdbfd5e96b24c01052659272b06f18b55430ef510ded00599c2cd19a0\", \"108ac73eff564974494260086b45ca217bb579dc68c6aadc028cfa2a449dc092\", \"11b83a9973221fd1e2d948f3904821f040c46c208a0212e8e4caabb43ff84fbf\", \"12604728e03ee53d34fe2cfd228521bfb2439dabb8cc56dafa207010a41c6314\", \"1325bc420827cf0959124d13ca1af08dfb793dff7a76f5b55e36f3d243abad64\", \"1394e024aade3927a36161e2c1e2f3c14f9f492588602e0438e8cd10003752c3\", \"14f8a5aba501eba0842d5d98da622700322fc51e0dade1f5e83391370cf4da1c\", \"1634019731575933d2567b238994137402dd8a362f3631960b328691c0dcf286\", \"166c37c8983cbd70511eaad6ec9b3ee169708320998dc5f25106f5154b3a495c\", \"172d3a47664101436803c38a3b5b740aad4e0622d48a332470c65e56912ca706\", \"17456aa6698e1f2804d74039521aa1b4aadaa0b2d4a925d9bf371f8b39b1fd96\", \"184b7e5e500921dcbba3787b654ca9d2e115e2e0d1837d3705e19c12c346503f\", \"19b2577becd1f68d8d1d5557aeca0d38e1dde2f85928541d352de4be7beea6af\", \"1b9c6371a19deb0ffaacadd6bfa556eef68d357b2a7b524ceb46c6a8f1ad46bd\", \"1bf5de3abc16199efd9572379cd6d8e2b5807a61c56162f34a7514efd9b53f31\", \"1c123979e7186c5cfa19b2bc7aaca6d0bf42269ee0816e087d052ebf2f91a669\", \"1e7b90270e34f6e735884d1f22c90aa66083f24fc4ba7575762c935199b9c71b\", \"1eb0cabe10713af70a38b971b9825cbdd11d8cb2764661ffffae7f7920cc1aa4\", \"1f460f2f39c814983d8ea22c856c2c4de4cf8b14e7826d9378b7b1697f7dadb5\", \"2159f4abc6adc66604363606709b3a42765cabf7e2dd436c809e61823f1d7313\", \"2170553211c2b58cd8d8eb2ac913ce20caf215bcc0e988457bd7c92dfb098cf4\", \"217ea5b666abed4a15073ae4fb796d4e89e3a9ad3aba004f5376d4ba0aebc8d0\", \"2293b122f1981a8eed7ad0cb719c484b9b665eee507d39682cc270c0291250f7\", \"22fbc434e6f0515626132f9cd25f484526d31ea1de7b085d91b238d1a83ee60e\", \"2318a3c9d359abd3b1ceb36174e9ca4bbb673b536cafffaf315d46d99d834a0c\", \"2415fc3671895e4cf3cee65385729865e0558d7fa71159f119338fbf85f39461\", \"24741bab4b168eda5c4f4a41255f3ac2ca0e00f0a7a58864ed22d4d722cee978\", \"24b83b01e4773737bb4513ec9910d3881450af3c8b8fabdf75a234d649af36c9\", \"259115fcf879654711a29d47808f49d009cdaba153c3e57e7e7db351bd318ced\", \"26e28e44c399400e22dbc81d37a83c4a39f119dd3789adda0d65b3bfff925e39\", \"2789390ae9eb61b5796ccb87e79a9ec9be22965e959f37773e28a64d9f9a1bb0\", \"28b95c53e8c444954b4317c16f219ea5aecdfd966962b181b544682a77cb7736\", \"29b4079669d146fa9db8264a0e36d2aa3a12793dd26456cc30c4c78b15feca9f\", \"29df93c487d06321a2afb866d9aeba3e20d9d0ff6b07961b5d96906c3bec2b1e\", \"2a8cd89925653cf6db22fb75dd26b5dff0d1ba038ce826ac2c566aee9034dd96\", \"2b735241e908e9f706725812867cb271759979b20c7bcd09bc6ea5881b99a6ac\", \"2c8dde7866c6934c6c1862a8b00bbfba7470aef7a1493f5b461d3b63c490f72d\", \"2c9036115a714edfe3b62b6678f170363f7c63eab074235d552b647c5606e062\", \"2f17eb49279b4c49ae603198eb0950db0b2c5bd2f32ba8695c838c501c85c6e0\", \"2f7292a73f772499336f727e4fc8c4c06afdd97897337510463ca82c21893068\", \"3002432dca98302bee87cff7af73fce29cb999093d4383b33c586b9eb2545035\", \"30441de7fbfbf994f0c221107dbfab0c6d9a77532fb23fe24990c09151b17811\", \"306ca36fc450c34560daed2b5808a02d22e96d9f4d7098e6010e78943ca39d8e\", \"32953b7e21b14654c8654da21d2a0d8a807825c4e0c0d122fd8e55adffc07733\", \"32ab15bdbdaa8b55bcfd1af9f6946c09a2b280b60c509c922df2dbf8d3d23769\", \"32b73a4edfbe535a6430aec8dd7f595cbd3e7ec61f0058815b6ac8f0274742a1\", \"332d2d24f146b10fb7948a7aaaa78c9626152d2ff4a55c68aa90efcf42ab7b62\", \"3362b6e112496be290438fcaee34df49a0962aeaaf616ee5e4389ced27bfab51\", \"33c13df4c8b16150deec2519baaac73848a081d8d9d3d30dc6d4e09108769d19\", \"353eb838ebd19c5df593b9f678706bdcd3cf4a202c14ab2d134fff1bcb5d2a2c\", \"3631bb44b4a11359468ed8ba84d826e8f73163dcdbc103ca1ab601d32fbaaee8\", \"37434cb220c21e202e0f093f181e5ef84384ffdd3f270f712b75694ca560608e\", \"37c6d3ba31b14a2db860e0e2af4860e52bdbcc2be5681dc79b1b91b64423f13d\", \"392ad04c94e7db2f8bdfab2cdcc090aafabb9329d81f4e0bd2d8d4a805901d23\", \"39b7a953b7c78dccdbb906b3ee3e7fe92f2ee7c16ff759d4bbcc37063ddef2b0\", \"3a6841d66e5bcc38cbdb4dd9b3e48868c265863b870d149ae7142a6e0e0b3b1d\", \"3aae47d5da95aeba1676cdc85e8f92ce59bd43a83afea11e99a2fb1f4dfcb10b\", \"3af3a6b6375d92dcca807f923419be4e6901ffed878c7b3dcf40e90822fb15dd\", \"3b24a8bcf94b811803e7154d06cd9ddf8966449a5230cc70d0bea89c4b462ef6\", \"3bedf040f5dc497f0d316741947f580abb54a78a126cc31ee3b81fe0dadc3d06\", \"3c06695ef287fddd9b969f80e321c3179adbffdfab8f1d00a00e07295eca7771\", \"3eaa4a5b900f8196ebb343cd1ead21fa384653dd2f85c3b61c77a7878f03dc79\", \"3ee7bffab79b8c95908a65d32e086b840b9faf9ba4967796990a48f37466b5fd\", \"426ea772de918c9cc333204bd9616a6d8d56cc4a070c6850a8f36478237a3bce\", \"43160ed62740b0ab71bc40ececc6c8c1ea3c146651e8a91302cdff1b1d7d10fa\", \"43737f75a3793fb71ce1c1c8880baed0dc4ccb0d8394bbd7dd25e30a087cfafb\", \"441901771c5eef457dd670657e1137efd538e177240b7a54db8bdb8b7eb36a7f\", \"45a7e41e3c2fd72afe000cbb5f10be00ecdc1055d6ed705e4d61c31aa2ccc601\", \"460f2086538d0c4a759b54365ec5a263447e39959e4e5a11e7a234b851437933\", \"4611850a2140569da9a5c0011ab11b7caf40e5ba05e8cbb5bd499d7f0cfc4ab1\", \"493056923975be9b1da935901c61f1dba297f37d1ed820e42ad2a3a36174fec7\", \"49e698974df89dee35c3c85c85317bebab065faf7b47aac0ad36e2a1ebc24440\", \"4ab2020d0f4f42ce562356a5bab499a6b6668c93a947660a3825c471e9191ce1\", \"4afae3e02f075e01bc895a98be42a712e83b0f699d3cc8e3e0b5640b65065e62\", \"4b1c2c875c1cbebdaabd470e8dff4f9902d6035fb2d111a37c6eb61f75053c33\", \"4b7fb8fd9f18f9581cd780b23768281b970b2374e0801ed309583b727072b64b\", \"4c72aefd42cc438eea17675d3354ca4f9f696b531541ea631409e5aa9a9f8bf7\", \"4ef83c5635167b8f5a765861be240459ddfb4e2fd8707e4e9e5e47bc30cc93c0\", \"511d8a44bc8d409a91d1766a23957e644c3b6968cbe27a5b3762d58c3f948abe\", \"515774370522147f9ad92192eb2f677da899b685b13c320bf35b8c4919597305\", \"51754b5fe5c40536078e00bdc91b9c64990c9fc28f92389e145dca2498aebcce\", \"52636f12398c656a9f800ae26e57f9cdbba4fd4ffa6d7f25c0a37e1215070609\", \"54c7964c596b038750521f99900e912db74f4172fd6d6e633a6bd4624050847e\", \"584d862039d600fe46a23716c03c64d8611a78b337233dff4e0fc6377b9263df\", \"590ed0ade3d2a629246d430c0b68767a686804e9cf7ca48211b5a09281f56c0a\", \"59b64bc4aa0ba59b096e6b52642b65e3abe25af4602c4f97b546beccdc467787\", \"5a842dda3cf18ddf896ca4d8e637b8f1459047cfd44a513aa2228e5e3efd43d3\", \"5b142b5149d4322181a1ae9fadbdb41c78ecdceea46e19baa7bdf0e824212602\", \"5ba852c8956b341042eb5f0e78ceb0b69573e49f2aeb1242cbb0abecb9528b75\", \"5be12e5d8cd75a5930e6e87b4f67bc6ed4f2824d015f93555ca2d288b8e0db9a\", \"5c394b7d88f69717cb79979cb71ae78a3311ba3b6613cc6a6cdcca8bd4d3bd03\", \"5cdf858af18fdb3cec274c49e89ae606207080e893df57deb423812e5d2a4a8f\", \"5d51221420289bd5177b35a3e961b6a5f7f41cbf3b2b5fb773f94b088ae01466\", \"5d82b5803b3254691537b4825cd68a354c48151d4e89ed7139b4df6f09c5a56d\", \"5dfe8eb7f4d5e472b56ff873f30eb7d0848c08ae40b604beb19087d1790a05b9\", \"5e1fc822999060348a6f9d475caa8be33bcbb0d097a5d9241e386d22d586fceb\", \"5e3c484f7baaf2f6b06275b67dd29b2a0b331f149523c75f219711ec4d98cb06\", \"5f29bcfdde68207924b46e77ceaa8163086bb9697e6634f00fb96b0acf0be2c8\", \"5f4edb69c1ea2484f6cc929761dc84a504cd7e2da144b6fd3dbe9ba8639d9ceb\", \"60c7057d8a4285d5c67b9b513cae1c5e6c35045c32ca3a08bbf6d27396312a49\", \"6130b2dbdb7b0963c8d56274216d8758dee42c6b2c2f8a3cef4841547d5435f7\", \"61d7ab1a9d0eaca9a7e7f7d8f7e4aeb91a570e69be05e46b6470ea379167fe28\", \"6362b87b1124a02ae56646c385b17582f7b5c0859d2ffd49f91074f56a4586b1\", \"658726878e21c97d2f60f415149169dc8a70c07b63cdf1ca33534f7ccd39bd00\", \"691e8c5c7fd9ce5baf78e594d4de174840fa73953f455b19b63e8b8b4cbdb1dc\", \"697985f3845457109f9d9b58f8d88f43e4901c877c706c46618ab6203b3be5b6\", \"69fe837aebceda2b958fa2d95e0c8ce64599cde0629690653923a9224ba00989\", \"6b76bdc70471d6950cbc3c66df8981f2537cfbd2a33b0eb7627804897b485158\", \"6dacc1f7e6649622efe348dbe59c4c2ddb2b205bfda1dc552e4fea9eea2f1bb0\", \"6f0a0cdf755b08308f82faa5744ae7ae8a723590a720716b697c045542859266\", \"6f1af5ab15d43e5010e58ffd76336ef2066f7b0c0ba6026ed77571733855cd21\", \"7045d33c6526cefb943216369bd3cf1e762a88af76c158b5362c67edc07da93e\", \"709454e5312535c76f46b23d7499b40234e5cb7edb8c9bdf57944078c54499ef\", \"711eacc87cfcbe1907c4843dd58edd81ea71b8ebab7435179150f8d6c882604a\", \"71ae7b0c146ef99163ee715ba6d5425022e2c5ad845978d500368ada1d892433\", \"72a3c51e9ad8d8646fae4594c7d12187966a8a23d83ff5e7c40f17b2217a219f\", \"7305634a9d3bd5d152c2354ad008cf853e80d982a08ca0f3a5d02dff05ffe782\", \"730b8f98be0a830dcd8b7871619b4dc685a52baa2c260d8eb753a6fae09a24fb\", \"7402068a7f923b7546a83b81ba91a0dbdd090ac5b11cd6b22e0c71fa25951c24\", \"75d85e53b5be5d179b993a5261fe9ba9bf0d55c8be191cac9c33fc0f060ef4b0\", \"76c1539546d3c0b2c714e8b00ac6a0893b4d398e301a74abd96c8a6172009a86\", \"787fceaf7992425c446f1bd6ce8082f73d95583935c9db957caff57e943e194b\", \"789603868208cc7e4eac3a5b0257b0c622dfb96bdd16626221196ea1bb2649a1\", \"78bbabe91de1d0f923afb15479220b666b4834b86a6c6adf6633d53043ca7c65\", \"793ba8d172b789f6b6f770d136043f106a17fdb37367c7ce89db0cd9c2731c82\", \"79a7a9d5d495224d4662426b7de7983e773e2aed2df1ecfec214075d1bb16719\", \"7a27954d58bfa35291abfa63b169d70409942db6b6f854bd643be4e352c520e6\", \"7bfe8c68ef91ac8dfa02013c7aeee81a71283c264f6a88e130980a8b9fe6239e\", \"7ce780de9bbecd4cad15f2a3539e9cf243e576eebf398f3891ef57bf89d0e5df\", \"7dd9515d28a76e0c5af7e2fd38e4d2aaffa3db5730975172ca481531229b6309\", \"7e6a0eb5236092a0e6855b6c75c47c413830143d375653733aba24c5eda6267c\", \"8016c427d9ee17d942c291d6dd90bc4fd6aa1dc7af17d69edea0e179ed450e97\", \"8042bdb1605c11cbb9a3186d109e3a3e3b5af17820436213a8ed604f169df702\", \"8153fe5bcce7e058247fa5cbe7150de55c12176c75c2d1ac0eb671e19283d1cf\", \"81a1b43b15d8b63a6589cc1d4a2712fc0bb5fcb5c8db10334da3c6c1d83f854e\", \"820ce2c336f2290400d271068f999e64578385764f78120621047eca0b709b86\", \"83199c834d4ec1d845025cfc05367d8f1dd3a04f6ce2cbc98429f29f6be95fa8\", \"83a3e5fe4f000d0cb22b4711946134d4f3390f31691ef86f27f3ba5cf570aeff\", \"843b8aef1de4f7c0498197359fe003dc12c285e8386ec76f858c45d2999e9893\", \"867d5a8ea26b2b464a19f6355aa2c84c0d9a2f365ccd1445ed9a2245064f0455\", \"86addc30389a04debb31645a8309c03ef15c0261ce534e183950fa3b1bf76315\", \"87a83fd9a6e3d0470f161ef848b4377cd75438a5a7521a73371d8276c404b05a\", \"8878778a3182be756e5f8ac170cbc7b901da83ccb95b7ba9b8f19abf91c6edc9\", \"89499bbab648577e922ab7e45cbe74f7a96f35f5cdd66eae397ca2772435861b\", \"8a550791c87e3163d3329d4032debcb3bbf5dc4d6103ba577b564681289aeb8e\", \"8b738bf2b0f501e0ad39e5fe8d9f2ef04a5314bacf2007bbd55c63b893676a58\", \"8c4eba0e465bb789be851aeed06b377117475aed0de2fe791623f1a02f191904\", \"8f60b3f1566304f0cb7415879fdb201dd381a1a9ddfc4e7462734f60053e0a42\", \"9068de0905bbaa8bbbb3a49d321aab90ec0e741f82e57093a04ddc6d9f8256dc\", \"933e43144f8c95bf293056c09565c6c5717ed0f06b9d88fc3c97cc0598fde1f3\", \"944c4a927314fa3a61b3cc67bf1c32ae817b2d7a3bed3da16f17eb6812a0912b\", \"945ece3d7e910f1eb0cfb383450385ac57a8c96734ac31b8d2a26b4db514d8c3\", \"95c52536a6cef94bf9cb6ed94352e86dd69f0ff955245695fb9fae78fca506ff\", \"968331709dcab3c2bb5159d3f80a0b85622712ec5732e53df45ed9c4002b07b3\", \"985dcdf60800d67af460706683eb00add03ab4a14b16ccb039125f674ebb4ab1\", \"988dfdcac6a8a6f9aff4c629dccc63a136e8e1671a0bae38178e1f04218e8123\", \"98d1a53787b5ee7d47abaad5039563a121afc152c7acc772e0d45cf5974c8ec1\", \"9a544ffa9830b9c9c504f2379e79d1325a7c8d3a472b6f5c8d5597f66b4f3556\", \"9b53fa4b136ac41d748042d5a759f3306bb289d5ee21172d94f810a78b98fcd2\", \"9c04c72613a8ba804b833fad62273d426914ac9a1434be8814322d53899f23c1\", \"9ca5c72f04bb1d86611dd194bdfeaed82464928102fe1a797cb0b916be5fb5c0\", \"9f7050e01813149524f8065d77954911819e923adb1b19f608a2507532a33a23\", \"9f79b8a6a2ee59c0a017b1d3977d3606d1fe893c0bcd64257ecbea696fcff3d2\", \"a221adf80286d7ea82f9ec0b22fbd80d0a65b9f286f21ae6d11dc7f82342fec9\", \"a39e88132ffa5c0e23c656bbab0a092d7edfda923040fc1b8ec025f6b9a7f509\", \"a439937ffba2fb64163110378955cf8115c55ef3485f531465a8832e2d89b0e7\", \"a4efc360c31579f5e9116a29b9c94519ec82766ebf98321cf5e63ca2e015653c\", \"a58e8e02465cfea7b1b4437948c24f5f2e4e6190d0484e42c3f34b333c6ac13a\", \"a5c1c7a1eb6fc785d86b3b1745d3786114d25556f9e99ca60c047b3f4b641f7c\", \"a5db0784f1e4a5f093eb58fcd7133ebdf379d0c2feb041d9ae04a02af5d8f37c\", \"a6602a239d62a3ab097bcf98b066f0e9926b84b1c618e93287b5c6fbc3b214a1\", \"a6e0e9a6a481336f8fdbbe01837a0692b1938ec21eceb304a8cc76c2e10f3b26\", \"a727b866883542ec7e613833cd53dca26c81e6f6a6512646f373693e38151eac\", \"a764cfde23ba628d106a4de7bcc39f2e349ce99c2cffba2198ba027e7a83671d\", \"a7c2a49e8d8a6d4e194855b5bae0dc03e9f22b502dc66d44b029b7d754252839\", \"a96bc6cddb9b790e88b26b3e549b95e4f6d5110857ecb4c7a41f45b421e13c13\", \"abfb378776fa8db68e5e8a4587dacbc37126c58f4852ce89f19a432ee30f4558\", \"ad759ac53bb46a5271910596c4cc384084ce1af56ec693f789a20db1f39c7a31\", \"ad96e8d0e936853fd1a391f6c5a50236dc623855ec347497ddf7683dca4cd3b5\", \"adabdd127e1eb05d799e48580bedd3d0db14167a67a9cb7a55760a342eb3e0e9\", \"ae3abb53e14c55ba328c71123182b3f3f43ae1da3dc3a33adb9ffecdbce2e5f1\", \"aef9922879ff80b7a42f112b580ead2e63881daf0cb114dd25442a7afc4dddbd\", \"af52608f595c77a9e25278375738c4ef448bb539fcad5d1ff00f3e28e9fb3ec3\", \"b00a157fd65c74d98e00c7f3a2c963fc3c45e37d2fb50489e697eeb9c72abeb0\", \"b10364b94eaee7360cc176a6aeb58b3c4e8c3335e3cdd2df2542eef1d89c734e\", \"b2a248b38d64edb39e04f59a7307735013d34c8056df5bdec012fb8fa74cad26\", \"b512a5ad2b33ab1b74e21ccebda05cb80469590934f2c634986abf2503137ca0\", \"b5517f8c15daa37ddd0cc90497f01e2a14eb3b3c730beb87ad6df7eac8110b4d\", \"b784739fd36101dfedf98bc85b0340cea008a2e8577ec5672cae3d7bfac97acd\", \"bacd251aecaed03974a8967d64e5bfd531027ef999143e387d2711de233cb50a\", \"bb8056a12085354f4a8d6a50dfa3ae7244d79436c953169d98229c7a7be39f49\", \"bbe06ab7b553f803a5008cca6a89e5435ca0b867c5b2dbd475e1815065e8852b\", \"bc8119e0dd642404b902bb2c4978d0d66fb30c535fcf5b5cb8cfc81b771b5846\", \"be93b39a60b64da3995560d2613c8984aabdb29d984aec443549993434899412\", \"beff471a827566ed2960e978ded2f5e792af16d9d9eef705b81ac1448cf009c1\", \"c0e14c41b198cc444da334dda223f1461ad3fdf9725045037a1b403d184a702e\", \"c10f67dccc1cc8109644e9c75f06bfb0041f27e349c8b20ef21505c78dbf6015\", \"c2303c2d115b0d02a4f6600966ee4129e0fce985c5c9c0b2dbcb20cc8b671dc9\", \"c282aa610c729bed6cb8fc2b215463396bc829d9c2a58c413beade91897471fe\", \"c325e249789fd4104eb85f59740965b32aef42c4fe8874dc0fe9265bedc72228\", \"c370749e3b611f84ee88671129f3032ea4a2a7e5484efd2a11ba00654a7fe0ba\", \"c3d1bcc0ab7cc82d28442ee46e39463ffa14c329baaeec539515c654454d00d0\", \"c45be68861a61b4745c51fd095c33b915acce79a74940263f524b72caabea940\", \"c4723e7ce0f2de8d02abd2fa8923288e3d30e5fec869a7adc7428923c7734f33\", \"c47a062a74b11a8ccf4663e76a7ec43c78f7731d503408fac7c02454d5b96e0a\", \"c670eab18a2ec206a829869a11e2df8c4e9806b93241e8ba281961846eacb538\", \"c809a44248f0b8bcbce6ac41a92181646bef6cc07eb0b95e5be443339c9f3afd\", \"c89a66bd519f8f1ece2c050afe711a4b7d8d78c07a61ef3a13973a6c9a95bdf6\", \"c9117115c404c673f261c72af31daab9436579743cea4d8cdc8d7a4019e0f8a2\", \"c99b38ad5d76ffef9fbebd2978082a7f1bac42aab87895578b0f6c065c4812b8\", \"c9e806ca00172c14abad739160f250427bf6c6f52ef59f41a365973d7b63799f\", \"caa45fb342118e4116ed23d1f0e2c90650345cd52666534fddfc3d5167837e29\", \"cbf8136f4c9d695fe25f109ba80e628418632444f07c2f056cd2c7d91b38bc10\", \"cd0d0484cb8a22befdf47f879a08c58d9b0e1819e31e7ad12a9e56b81a444791\", \"cdf74c9aca42a99aed674c630166912dc7fa1e0784df8c1fe752a6d6b69ed350\", \"d372a8d28fcdc3b9a41ca023c63a680523763ce200791916766e358c1cbe562a\", \"d399c431a96d38f96a4096751a3541b4125c93100f8ea6682629489ec5270572\", \"d3de711ce0a6a05905ae757f77c561a44ec59586a4a57f1914fdf0a6b9f848b1\", \"d47ab98d248cb9166e71adcd4f8f7c37eba18084e962be4178483eae1279ecb6\", \"d8bbddee971ff7c981c8571e5574e9c1d6ef67906d313cfe568e68d2c5e72445\", \"d9618f4384cd9275d6e8175407cc419c79d07a2cdd8712079c2ef070d22ab048\", \"d999513a121d2455ad011978c9660a312588c5e5a2811669877f824bf1a16c1d\", \"dcbd866db32313f298fde3a46147b583dbf3d448be1ddeefd4f639077b935607\", \"dd1601e843b9b6a390bbeb3d7fe0cfd6539e8ad3507001fbb5d5c42b7ad04fa8\", \"ddbcd948e2aa24edb1fdf7cb4c2ec3edbf1a4768a58a1531e1c5314e4ba55d7d\", \"dffdfc9e22ef53c9883a4b84260faa951051a189ef510919f721b8b81ebb054a\", \"e0039591da9eb93ab685960c017774145679d558ed0c24c3841727b7e9cc97b2\", \"e05dd3bc53653914e96f87304ea8fb6cc2bd8d0ea95ab1d58509e1c7a973b63e\", \"e16510dfb7be07f2d9dfc7dc153a969013a3c2062cbcce54468a763c3da898d6\", \"e28093defef840c25cf47bbfac57c9013b006c8ff1ed690aeeb5b4a977e05824\", \"e2ff691d68390d88d6d6c6d3299af0bb81f7a41e9fd36e4789b2e3d1a981d16e\", \"e32e9dfe202250bf43bfb9a5db64c09afd207a8a2e046ea65b021c01702c8531\", \"e378296dfb31feb2bcc2ab5b41e5a7909ab76dfc1259b811b5771c415942cf6d\", \"e7a8537771375b0585afba6117d86ea18cc0475116c04c877f6b2ac04a762eef\", \"e8b1aa1c87344c18443ad2900b207e74bcdfc5feaacc1ee0b92bae722af329c6\", \"e8c457b57f23689cd35ade54d5a72174bc295ea109df4a008a4cdb35dd4a3747\", \"e9119182859967f164f3c01b9cc8809861bbd253404c653c9829ff011897b8a1\", \"e91361115163c2d710496e1fa18cc9eebf20dcc4d06a1c090a83b05fab4c2bde\", \"e9bf87537ecf618ccd7d811cdd97706f7d99c35914abba11339a542fbf5d3e7f\", \"e9ed71d51cd4152340a5be47113360f2f85ad467d54b3f4200d1d30f571e891a\", \"eaecebbba53f823ce6c475bfe6941e101e4bd6b53ff72872d3c0a9cd714502d5\", \"ec5c2bd29db94e89e5bdb2730159ee0bd6632fabe17e56cfb6c12186ad624a25\", \"ec6bf57702907251fd7317be0f25364b29b8c2fa337fec0e24392835a413ea09\", \"ec7cf2ab1c70b78ecad01cce7d1c3fa014720780d3dcd8bc405e6ab10bfbad10\", \"ed1d8ea90c4752fb408855daee4a9fa8f90afc2944c444238cd70d973982a3f0\", \"ed49fc4715e7fa6bd6c741a7d0d8884945b4d2dfb08556affae5be558e596ee3\", \"eeee41f911986d2db24812572fe292c5ed0bacb081a2902ac07841486e010a67\", \"f2df57f70744f73cf179553229e9c12502a47c52553cb2a793cff58725319ee6\", \"f2e837424cacf36a6f02adb7329ed8f4a8f0a973aa2dc4cde1f01dd74c9243aa\", \"f471de63e6bda16f480eba6467ec5c827bc35dfabbe6b75c708b93864317d766\", \"f66ed939854dc32ced5d696e46a48711473bcac83954ab46cf4cb3bcccb07120\", \"f721033fa4bca4d178f9a3a0911a525b23815a20aba3f21fcce538463413ab46\", \"f758d9a99d1a20ebc49c805e72850d1965e7ba6f900a950a53d667e8364b06a8\", \"f7de5a06e0875f76ec33cc7ed7d28193344682f6b624ece9cbcc31f15cf76593\", \"f860232f3c17e451910a3128ea09ecbe2df0419ff53cebd639ac96588a7be72f\", \"f95ddf4cffd18a2c81ee73bd70b194696b05b244b1c3a646b002585fb5d4fa05\", \"f9cdbc770504958974652efc1d616c013ca992990ecb047815d7bd9eb69aab77\", \"fa646d472fde89340433fac18f34b31d448d0c3307dcf27255ba4cbfce929095\", \"faea32276ecd0db773e3e86d4546e32b1e7a76294e67b5660b1219fc30e1ca92\", \"fb7d81f81bcb3c5487430fcb9f805b71849f6541c493534bd8b5ce9dc19bf406\", \"fbb5a5bbfec2c3845c6f5f4cbe16229e9e63486dd85dd5f1b433666270d13eab\", \"fc9ff99b2ce24c862bca1039f30294ef907cbdc0a7f4fbab3a07f623092df4e2\", \"fd386bab201c0e6b48eb0ea18f7499f8a6f88d704f9925b34ebd70fc36b4e3f0\", \"fe662fcbb11305376291bd94498e7345edb254575e9d5492b2c3d816c8d2bd6d\", \"febccfa732cd7a1ba30c15db14abb8977e51b3651a63663793e848f4d3860171\", \"ffb308ad5790d19e02521625cc6e5b71d4ddf9891f0b0a5b0b24cc79558884dc\"]",
            "receiver": "K11P",
            "registered_cells": 12,
            "registered_roles": 120,
            "required_cells": 12,
            "subset": "U",
            "valid_roles": 120,
            "value": 0.665535490201711
          },
          {
            "defined_cells": 12,
            "diagnostic_type": "self",
            "distinct_query_contents": 18,
            "distinct_query_visits": 288,
            "incomplete_cells_make_global_NA": true,
            "kernel": "K11Pperm",
            "metric": "overlap_plus_soft",
            "query_content_keys": "[\"https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching\", \"https://en.wikipedia.org/wiki/Computer_network\", \"https://en.wikipedia.org/wiki/Domain_Name_System\", \"https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol\", \"https://github.com/RakuLomis/TrafficTracer\", \"https://github.com/numpy/numpy\", \"https://github.com/pallets/flask\", \"https://www.bing.com/search?q=beginner+guitar+chords\", \"https://www.bing.com/search?q=indoor+plant+care\", \"https://www.bing.com/search?q=network+traffic+analysis\", \"https://www.youtube.com/results?search_query=astronomy+documentary\", \"https://www.youtube.com/results?search_query=bicycle+maintenance\", \"https://www.youtube.com/results?search_query=bread+baking\", \"youtube_video:R6MlUcmOul8\", \"youtube_video:aircAruvnKk\", \"youtube_video:aqz-KE-bpKQ\"]",
            "query_visit_keys": "[\"01ceab4c5783ba135d98ce429b137a015a224ed7020c0bd2aac67687fa717883\", \"0218db68cb50cbadd52e943b3a9bbdfda5fe1bb5c04ea61f4ddaee7790ab08c9\", \"02cb1aed0552f0489f98e3c034c7d4d3f77aad2f12516350b033401291856de9\", \"034b1ee007143c0933d70bb05dbbd48d8c4ba33966e2d6d1d8b98de3985231b9\", \"03e48f50073a691e57a8bca4d6204ff11003cf8daba604347723ce4161d15a5b\", \"03fdbe6b2cb5688fb69e96fa69c0f8003988c7fcd7ba0ca348cf1cf10aada81d\", \"04f6218e09fd4953a2a792846d431027ce994c4b2505002b8e90bba01f974d2d\", \"077170cd95f7dcc8c9b51c1b5f0c87817e9474be613e917c178334a74ca65a2b\", \"089baaae46e23f1ff4774e2265447cce3e7a4ad08f6442a28eb5c60349898ccb\", \"094dbfe0d05648bc8744f3b33f0d98bbe3cfe6672e7457e5ec019c2b9ff88351\", \"097824151132eace7b3579e9b6cd98f6c187621658288bb9e6e33b5e29fec966\", \"09e3715b11aa044c3f8610bbc3de66735330ca5081e005a435c2477a09948edb\", \"0a020076f207e8a4052c2d33b21e3ef4398e5d89ee05712f28c592fd51e6f178\", \"0a602de92783dc9b9d08c22db2f1ad723992a2e4ef0ce03cced43b6956bdecfd\", \"0b6bd7cd8e114d64384333b7c7093af3b7b2df880a0d95afc74c26bc75c5cd7a\", \"0cafd0d377600dc90f3261dcd839a56637dacd438322ea5275814b82c0199de6\", \"0e1e2eca50e9ac747fa94a81106095470660e5798e743b17e1b446d1b41f764b\", \"0e530b9ff3304a3e9b81d99e679424c896723477018a504d06fb64ac251519a4\", \"0e6ad5541cb9fecfb5ce6041a865447a485db707b658504bf259688f62b85e06\", \"0eb44ed797ac04ab27595239f0fabeb8547c36a600fce25a3f7563c7d2453518\", \"0f2021b871de8704c9942d095ba7a93d3095ac3fc430b98844c633d03311835a\", \"10086ed689855734f58cc031cc278e33019188fd8ad2a9e98e21b9aa77442b63\", \"101921dcdbfd5e96b24c01052659272b06f18b55430ef510ded00599c2cd19a0\", \"108ac73eff564974494260086b45ca217bb579dc68c6aadc028cfa2a449dc092\", \"11b83a9973221fd1e2d948f3904821f040c46c208a0212e8e4caabb43ff84fbf\", \"12604728e03ee53d34fe2cfd228521bfb2439dabb8cc56dafa207010a41c6314\", \"1325bc420827cf0959124d13ca1af08dfb793dff7a76f5b55e36f3d243abad64\", \"1394e024aade3927a36161e2c1e2f3c14f9f492588602e0438e8cd10003752c3\", \"14f8a5aba501eba0842d5d98da622700322fc51e0dade1f5e83391370cf4da1c\", \"1634019731575933d2567b238994137402dd8a362f3631960b328691c0dcf286\", \"166c37c8983cbd70511eaad6ec9b3ee169708320998dc5f25106f5154b3a495c\", \"172d3a47664101436803c38a3b5b740aad4e0622d48a332470c65e56912ca706\", \"17456aa6698e1f2804d74039521aa1b4aadaa0b2d4a925d9bf371f8b39b1fd96\", \"184b7e5e500921dcbba3787b654ca9d2e115e2e0d1837d3705e19c12c346503f\", \"19b2577becd1f68d8d1d5557aeca0d38e1dde2f85928541d352de4be7beea6af\", \"1b9c6371a19deb0ffaacadd6bfa556eef68d357b2a7b524ceb46c6a8f1ad46bd\", \"1bf5de3abc16199efd9572379cd6d8e2b5807a61c56162f34a7514efd9b53f31\", \"1c123979e7186c5cfa19b2bc7aaca6d0bf42269ee0816e087d052ebf2f91a669\", \"1e7b90270e34f6e735884d1f22c90aa66083f24fc4ba7575762c935199b9c71b\", \"1eb0cabe10713af70a38b971b9825cbdd11d8cb2764661ffffae7f7920cc1aa4\", \"1f460f2f39c814983d8ea22c856c2c4de4cf8b14e7826d9378b7b1697f7dadb5\", \"2159f4abc6adc66604363606709b3a42765cabf7e2dd436c809e61823f1d7313\", \"2170553211c2b58cd8d8eb2ac913ce20caf215bcc0e988457bd7c92dfb098cf4\", \"217ea5b666abed4a15073ae4fb796d4e89e3a9ad3aba004f5376d4ba0aebc8d0\", \"2293b122f1981a8eed7ad0cb719c484b9b665eee507d39682cc270c0291250f7\", \"22fbc434e6f0515626132f9cd25f484526d31ea1de7b085d91b238d1a83ee60e\", \"2318a3c9d359abd3b1ceb36174e9ca4bbb673b536cafffaf315d46d99d834a0c\", \"2415fc3671895e4cf3cee65385729865e0558d7fa71159f119338fbf85f39461\", \"24741bab4b168eda5c4f4a41255f3ac2ca0e00f0a7a58864ed22d4d722cee978\", \"24b83b01e4773737bb4513ec9910d3881450af3c8b8fabdf75a234d649af36c9\", \"259115fcf879654711a29d47808f49d009cdaba153c3e57e7e7db351bd318ced\", \"26e28e44c399400e22dbc81d37a83c4a39f119dd3789adda0d65b3bfff925e39\", \"2789390ae9eb61b5796ccb87e79a9ec9be22965e959f37773e28a64d9f9a1bb0\", \"28b95c53e8c444954b4317c16f219ea5aecdfd966962b181b544682a77cb7736\", \"29b4079669d146fa9db8264a0e36d2aa3a12793dd26456cc30c4c78b15feca9f\", \"29df93c487d06321a2afb866d9aeba3e20d9d0ff6b07961b5d96906c3bec2b1e\", \"2a8cd89925653cf6db22fb75dd26b5dff0d1ba038ce826ac2c566aee9034dd96\", \"2b735241e908e9f706725812867cb271759979b20c7bcd09bc6ea5881b99a6ac\", \"2c8dde7866c6934c6c1862a8b00bbfba7470aef7a1493f5b461d3b63c490f72d\", \"2c9036115a714edfe3b62b6678f170363f7c63eab074235d552b647c5606e062\", \"2f17eb49279b4c49ae603198eb0950db0b2c5bd2f32ba8695c838c501c85c6e0\", \"2f7292a73f772499336f727e4fc8c4c06afdd97897337510463ca82c21893068\", \"3002432dca98302bee87cff7af73fce29cb999093d4383b33c586b9eb2545035\", \"30441de7fbfbf994f0c221107dbfab0c6d9a77532fb23fe24990c09151b17811\", \"306ca36fc450c34560daed2b5808a02d22e96d9f4d7098e6010e78943ca39d8e\", \"32953b7e21b14654c8654da21d2a0d8a807825c4e0c0d122fd8e55adffc07733\", \"32ab15bdbdaa8b55bcfd1af9f6946c09a2b280b60c509c922df2dbf8d3d23769\", \"32b73a4edfbe535a6430aec8dd7f595cbd3e7ec61f0058815b6ac8f0274742a1\", \"332d2d24f146b10fb7948a7aaaa78c9626152d2ff4a55c68aa90efcf42ab7b62\", \"3362b6e112496be290438fcaee34df49a0962aeaaf616ee5e4389ced27bfab51\", \"33c13df4c8b16150deec2519baaac73848a081d8d9d3d30dc6d4e09108769d19\", \"353eb838ebd19c5df593b9f678706bdcd3cf4a202c14ab2d134fff1bcb5d2a2c\", \"3631bb44b4a11359468ed8ba84d826e8f73163dcdbc103ca1ab601d32fbaaee8\", \"37434cb220c21e202e0f093f181e5ef84384ffdd3f270f712b75694ca560608e\", \"37c6d3ba31b14a2db860e0e2af4860e52bdbcc2be5681dc79b1b91b64423f13d\", \"392ad04c94e7db2f8bdfab2cdcc090aafabb9329d81f4e0bd2d8d4a805901d23\", \"39b7a953b7c78dccdbb906b3ee3e7fe92f2ee7c16ff759d4bbcc37063ddef2b0\", \"3a6841d66e5bcc38cbdb4dd9b3e48868c265863b870d149ae7142a6e0e0b3b1d\", \"3aae47d5da95aeba1676cdc85e8f92ce59bd43a83afea11e99a2fb1f4dfcb10b\", \"3af3a6b6375d92dcca807f923419be4e6901ffed878c7b3dcf40e90822fb15dd\", \"3b24a8bcf94b811803e7154d06cd9ddf8966449a5230cc70d0bea89c4b462ef6\", \"3bedf040f5dc497f0d316741947f580abb54a78a126cc31ee3b81fe0dadc3d06\", \"3c06695ef287fddd9b969f80e321c3179adbffdfab8f1d00a00e07295eca7771\", \"3eaa4a5b900f8196ebb343cd1ead21fa384653dd2f85c3b61c77a7878f03dc79\", \"3ee7bffab79b8c95908a65d32e086b840b9faf9ba4967796990a48f37466b5fd\", \"426ea772de918c9cc333204bd9616a6d8d56cc4a070c6850a8f36478237a3bce\", \"43160ed62740b0ab71bc40ececc6c8c1ea3c146651e8a91302cdff1b1d7d10fa\", \"43737f75a3793fb71ce1c1c8880baed0dc4ccb0d8394bbd7dd25e30a087cfafb\", \"441901771c5eef457dd670657e1137efd538e177240b7a54db8bdb8b7eb36a7f\", \"45a7e41e3c2fd72afe000cbb5f10be00ecdc1055d6ed705e4d61c31aa2ccc601\", \"460f2086538d0c4a759b54365ec5a263447e39959e4e5a11e7a234b851437933\", \"4611850a2140569da9a5c0011ab11b7caf40e5ba05e8cbb5bd499d7f0cfc4ab1\", \"493056923975be9b1da935901c61f1dba297f37d1ed820e42ad2a3a36174fec7\", \"49e698974df89dee35c3c85c85317bebab065faf7b47aac0ad36e2a1ebc24440\", \"4ab2020d0f4f42ce562356a5bab499a6b6668c93a947660a3825c471e9191ce1\", \"4afae3e02f075e01bc895a98be42a712e83b0f699d3cc8e3e0b5640b65065e62\", \"4b1c2c875c1cbebdaabd470e8dff4f9902d6035fb2d111a37c6eb61f75053c33\", \"4b7fb8fd9f18f9581cd780b23768281b970b2374e0801ed309583b727072b64b\", \"4c72aefd42cc438eea17675d3354ca4f9f696b531541ea631409e5aa9a9f8bf7\", \"4ef83c5635167b8f5a765861be240459ddfb4e2fd8707e4e9e5e47bc30cc93c0\", \"511d8a44bc8d409a91d1766a23957e644c3b6968cbe27a5b3762d58c3f948abe\", \"515774370522147f9ad92192eb2f677da899b685b13c320bf35b8c4919597305\", \"51754b5fe5c40536078e00bdc91b9c64990c9fc28f92389e145dca2498aebcce\", \"52636f12398c656a9f800ae26e57f9cdbba4fd4ffa6d7f25c0a37e1215070609\", \"54c7964c596b038750521f99900e912db74f4172fd6d6e633a6bd4624050847e\", \"584d862039d600fe46a23716c03c64d8611a78b337233dff4e0fc6377b9263df\", \"590ed0ade3d2a629246d430c0b68767a686804e9cf7ca48211b5a09281f56c0a\", \"59b64bc4aa0ba59b096e6b52642b65e3abe25af4602c4f97b546beccdc467787\", \"5a842dda3cf18ddf896ca4d8e637b8f1459047cfd44a513aa2228e5e3efd43d3\", \"5b142b5149d4322181a1ae9fadbdb41c78ecdceea46e19baa7bdf0e824212602\", \"5ba852c8956b341042eb5f0e78ceb0b69573e49f2aeb1242cbb0abecb9528b75\", \"5be12e5d8cd75a5930e6e87b4f67bc6ed4f2824d015f93555ca2d288b8e0db9a\", \"5c394b7d88f69717cb79979cb71ae78a3311ba3b6613cc6a6cdcca8bd4d3bd03\", \"5cdf858af18fdb3cec274c49e89ae606207080e893df57deb423812e5d2a4a8f\", \"5d51221420289bd5177b35a3e961b6a5f7f41cbf3b2b5fb773f94b088ae01466\", \"5d82b5803b3254691537b4825cd68a354c48151d4e89ed7139b4df6f09c5a56d\", \"5dfe8eb7f4d5e472b56ff873f30eb7d0848c08ae40b604beb19087d1790a05b9\", \"5e1fc822999060348a6f9d475caa8be33bcbb0d097a5d9241e386d22d586fceb\", \"5e3c484f7baaf2f6b06275b67dd29b2a0b331f149523c75f219711ec4d98cb06\", \"5f29bcfdde68207924b46e77ceaa8163086bb9697e6634f00fb96b0acf0be2c8\", \"5f4edb69c1ea2484f6cc929761dc84a504cd7e2da144b6fd3dbe9ba8639d9ceb\", \"60c7057d8a4285d5c67b9b513cae1c5e6c35045c32ca3a08bbf6d27396312a49\", \"6130b2dbdb7b0963c8d56274216d8758dee42c6b2c2f8a3cef4841547d5435f7\", \"61d7ab1a9d0eaca9a7e7f7d8f7e4aeb91a570e69be05e46b6470ea379167fe28\", \"6362b87b1124a02ae56646c385b17582f7b5c0859d2ffd49f91074f56a4586b1\", \"658726878e21c97d2f60f415149169dc8a70c07b63cdf1ca33534f7ccd39bd00\", \"691e8c5c7fd9ce5baf78e594d4de174840fa73953f455b19b63e8b8b4cbdb1dc\", \"697985f3845457109f9d9b58f8d88f43e4901c877c706c46618ab6203b3be5b6\", \"69fe837aebceda2b958fa2d95e0c8ce64599cde0629690653923a9224ba00989\", \"6b76bdc70471d6950cbc3c66df8981f2537cfbd2a33b0eb7627804897b485158\", \"6dacc1f7e6649622efe348dbe59c4c2ddb2b205bfda1dc552e4fea9eea2f1bb0\", \"6f0a0cdf755b08308f82faa5744ae7ae8a723590a720716b697c045542859266\", \"6f1af5ab15d43e5010e58ffd76336ef2066f7b0c0ba6026ed77571733855cd21\", \"7045d33c6526cefb943216369bd3cf1e762a88af76c158b5362c67edc07da93e\", \"709454e5312535c76f46b23d7499b40234e5cb7edb8c9bdf57944078c54499ef\", \"711eacc87cfcbe1907c4843dd58edd81ea71b8ebab7435179150f8d6c882604a\", \"71ae7b0c146ef99163ee715ba6d5425022e2c5ad845978d500368ada1d892433\", \"72a3c51e9ad8d8646fae4594c7d12187966a8a23d83ff5e7c40f17b2217a219f\", \"7305634a9d3bd5d152c2354ad008cf853e80d982a08ca0f3a5d02dff05ffe782\", \"730b8f98be0a830dcd8b7871619b4dc685a52baa2c260d8eb753a6fae09a24fb\", \"7402068a7f923b7546a83b81ba91a0dbdd090ac5b11cd6b22e0c71fa25951c24\", \"75d85e53b5be5d179b993a5261fe9ba9bf0d55c8be191cac9c33fc0f060ef4b0\", \"76c1539546d3c0b2c714e8b00ac6a0893b4d398e301a74abd96c8a6172009a86\", \"787fceaf7992425c446f1bd6ce8082f73d95583935c9db957caff57e943e194b\", \"789603868208cc7e4eac3a5b0257b0c622dfb96bdd16626221196ea1bb2649a1\", \"78bbabe91de1d0f923afb15479220b666b4834b86a6c6adf6633d53043ca7c65\", \"793ba8d172b789f6b6f770d136043f106a17fdb37367c7ce89db0cd9c2731c82\", \"79a7a9d5d495224d4662426b7de7983e773e2aed2df1ecfec214075d1bb16719\", \"7a27954d58bfa35291abfa63b169d70409942db6b6f854bd643be4e352c520e6\", \"7bfe8c68ef91ac8dfa02013c7aeee81a71283c264f6a88e130980a8b9fe6239e\", \"7ce780de9bbecd4cad15f2a3539e9cf243e576eebf398f3891ef57bf89d0e5df\", \"7dd9515d28a76e0c5af7e2fd38e4d2aaffa3db5730975172ca481531229b6309\", \"7e6a0eb5236092a0e6855b6c75c47c413830143d375653733aba24c5eda6267c\", \"8016c427d9ee17d942c291d6dd90bc4fd6aa1dc7af17d69edea0e179ed450e97\", \"8042bdb1605c11cbb9a3186d109e3a3e3b5af17820436213a8ed604f169df702\", \"8153fe5bcce7e058247fa5cbe7150de55c12176c75c2d1ac0eb671e19283d1cf\", \"81a1b43b15d8b63a6589cc1d4a2712fc0bb5fcb5c8db10334da3c6c1d83f854e\", \"820ce2c336f2290400d271068f999e64578385764f78120621047eca0b709b86\", \"83199c834d4ec1d845025cfc05367d8f1dd3a04f6ce2cbc98429f29f6be95fa8\", \"83a3e5fe4f000d0cb22b4711946134d4f3390f31691ef86f27f3ba5cf570aeff\", \"843b8aef1de4f7c0498197359fe003dc12c285e8386ec76f858c45d2999e9893\", \"867d5a8ea26b2b464a19f6355aa2c84c0d9a2f365ccd1445ed9a2245064f0455\", \"86addc30389a04debb31645a8309c03ef15c0261ce534e183950fa3b1bf76315\", \"87a83fd9a6e3d0470f161ef848b4377cd75438a5a7521a73371d8276c404b05a\", \"8878778a3182be756e5f8ac170cbc7b901da83ccb95b7ba9b8f19abf91c6edc9\", \"89499bbab648577e922ab7e45cbe74f7a96f35f5cdd66eae397ca2772435861b\", \"8a550791c87e3163d3329d4032debcb3bbf5dc4d6103ba577b564681289aeb8e\", \"8b738bf2b0f501e0ad39e5fe8d9f2ef04a5314bacf2007bbd55c63b893676a58\", \"8c4eba0e465bb789be851aeed06b377117475aed0de2fe791623f1a02f191904\", \"8f60b3f1566304f0cb7415879fdb201dd381a1a9ddfc4e7462734f60053e0a42\", \"9068de0905bbaa8bbbb3a49d321aab90ec0e741f82e57093a04ddc6d9f8256dc\", \"933e43144f8c95bf293056c09565c6c5717ed0f06b9d88fc3c97cc0598fde1f3\", \"944c4a927314fa3a61b3cc67bf1c32ae817b2d7a3bed3da16f17eb6812a0912b\", \"945ece3d7e910f1eb0cfb383450385ac57a8c96734ac31b8d2a26b4db514d8c3\", \"95c52536a6cef94bf9cb6ed94352e86dd69f0ff955245695fb9fae78fca506ff\", \"968331709dcab3c2bb5159d3f80a0b85622712ec5732e53df45ed9c4002b07b3\", \"985dcdf60800d67af460706683eb00add03ab4a14b16ccb039125f674ebb4ab1\", \"988dfdcac6a8a6f9aff4c629dccc63a136e8e1671a0bae38178e1f04218e8123\", \"98d1a53787b5ee7d47abaad5039563a121afc152c7acc772e0d45cf5974c8ec1\", \"9a544ffa9830b9c9c504f2379e79d1325a7c8d3a472b6f5c8d5597f66b4f3556\", \"9b53fa4b136ac41d748042d5a759f3306bb289d5ee21172d94f810a78b98fcd2\", \"9c04c72613a8ba804b833fad62273d426914ac9a1434be8814322d53899f23c1\", \"9ca5c72f04bb1d86611dd194bdfeaed82464928102fe1a797cb0b916be5fb5c0\", \"9f7050e01813149524f8065d77954911819e923adb1b19f608a2507532a33a23\", \"9f79b8a6a2ee59c0a017b1d3977d3606d1fe893c0bcd64257ecbea696fcff3d2\", \"a221adf80286d7ea82f9ec0b22fbd80d0a65b9f286f21ae6d11dc7f82342fec9\", \"a39e88132ffa5c0e23c656bbab0a092d7edfda923040fc1b8ec025f6b9a7f509\", \"a439937ffba2fb64163110378955cf8115c55ef3485f531465a8832e2d89b0e7\", \"a4efc360c31579f5e9116a29b9c94519ec82766ebf98321cf5e63ca2e015653c\", \"a58e8e02465cfea7b1b4437948c24f5f2e4e6190d0484e42c3f34b333c6ac13a\", \"a5c1c7a1eb6fc785d86b3b1745d3786114d25556f9e99ca60c047b3f4b641f7c\", \"a5db0784f1e4a5f093eb58fcd7133ebdf379d0c2feb041d9ae04a02af5d8f37c\", \"a6602a239d62a3ab097bcf98b066f0e9926b84b1c618e93287b5c6fbc3b214a1\", \"a6e0e9a6a481336f8fdbbe01837a0692b1938ec21eceb304a8cc76c2e10f3b26\", \"a727b866883542ec7e613833cd53dca26c81e6f6a6512646f373693e38151eac\", \"a764cfde23ba628d106a4de7bcc39f2e349ce99c2cffba2198ba027e7a83671d\", \"a7c2a49e8d8a6d4e194855b5bae0dc03e9f22b502dc66d44b029b7d754252839\", \"a96bc6cddb9b790e88b26b3e549b95e4f6d5110857ecb4c7a41f45b421e13c13\", \"abfb378776fa8db68e5e8a4587dacbc37126c58f4852ce89f19a432ee30f4558\", \"ad759ac53bb46a5271910596c4cc384084ce1af56ec693f789a20db1f39c7a31\", \"ad96e8d0e936853fd1a391f6c5a50236dc623855ec347497ddf7683dca4cd3b5\", \"adabdd127e1eb05d799e48580bedd3d0db14167a67a9cb7a55760a342eb3e0e9\", \"ae3abb53e14c55ba328c71123182b3f3f43ae1da3dc3a33adb9ffecdbce2e5f1\", \"aef9922879ff80b7a42f112b580ead2e63881daf0cb114dd25442a7afc4dddbd\", \"af52608f595c77a9e25278375738c4ef448bb539fcad5d1ff00f3e28e9fb3ec3\", \"b00a157fd65c74d98e00c7f3a2c963fc3c45e37d2fb50489e697eeb9c72abeb0\", \"b10364b94eaee7360cc176a6aeb58b3c4e8c3335e3cdd2df2542eef1d89c734e\", \"b2a248b38d64edb39e04f59a7307735013d34c8056df5bdec012fb8fa74cad26\", \"b512a5ad2b33ab1b74e21ccebda05cb80469590934f2c634986abf2503137ca0\", \"b5517f8c15daa37ddd0cc90497f01e2a14eb3b3c730beb87ad6df7eac8110b4d\", \"b784739fd36101dfedf98bc85b0340cea008a2e8577ec5672cae3d7bfac97acd\", \"bacd251aecaed03974a8967d64e5bfd531027ef999143e387d2711de233cb50a\", \"bb8056a12085354f4a8d6a50dfa3ae7244d79436c953169d98229c7a7be39f49\", \"bbe06ab7b553f803a5008cca6a89e5435ca0b867c5b2dbd475e1815065e8852b\", \"bc8119e0dd642404b902bb2c4978d0d66fb30c535fcf5b5cb8cfc81b771b5846\", \"be93b39a60b64da3995560d2613c8984aabdb29d984aec443549993434899412\", \"beff471a827566ed2960e978ded2f5e792af16d9d9eef705b81ac1448cf009c1\", \"c0e14c41b198cc444da334dda223f1461ad3fdf9725045037a1b403d184a702e\", \"c10f67dccc1cc8109644e9c75f06bfb0041f27e349c8b20ef21505c78dbf6015\", \"c2303c2d115b0d02a4f6600966ee4129e0fce985c5c9c0b2dbcb20cc8b671dc9\", \"c282aa610c729bed6cb8fc2b215463396bc829d9c2a58c413beade91897471fe\", \"c325e249789fd4104eb85f59740965b32aef42c4fe8874dc0fe9265bedc72228\", \"c370749e3b611f84ee88671129f3032ea4a2a7e5484efd2a11ba00654a7fe0ba\", \"c3d1bcc0ab7cc82d28442ee46e39463ffa14c329baaeec539515c654454d00d0\", \"c45be68861a61b4745c51fd095c33b915acce79a74940263f524b72caabea940\", \"c4723e7ce0f2de8d02abd2fa8923288e3d30e5fec869a7adc7428923c7734f33\", \"c47a062a74b11a8ccf4663e76a7ec43c78f7731d503408fac7c02454d5b96e0a\", \"c670eab18a2ec206a829869a11e2df8c4e9806b93241e8ba281961846eacb538\", \"c809a44248f0b8bcbce6ac41a92181646bef6cc07eb0b95e5be443339c9f3afd\", \"c89a66bd519f8f1ece2c050afe711a4b7d8d78c07a61ef3a13973a6c9a95bdf6\", \"c9117115c404c673f261c72af31daab9436579743cea4d8cdc8d7a4019e0f8a2\", \"c99b38ad5d76ffef9fbebd2978082a7f1bac42aab87895578b0f6c065c4812b8\", \"c9e806ca00172c14abad739160f250427bf6c6f52ef59f41a365973d7b63799f\", \"caa45fb342118e4116ed23d1f0e2c90650345cd52666534fddfc3d5167837e29\", \"cbf8136f4c9d695fe25f109ba80e628418632444f07c2f056cd2c7d91b38bc10\", \"cd0d0484cb8a22befdf47f879a08c58d9b0e1819e31e7ad12a9e56b81a444791\", \"cdf74c9aca42a99aed674c630166912dc7fa1e0784df8c1fe752a6d6b69ed350\", \"d372a8d28fcdc3b9a41ca023c63a680523763ce200791916766e358c1cbe562a\", \"d399c431a96d38f96a4096751a3541b4125c93100f8ea6682629489ec5270572\", \"d3de711ce0a6a05905ae757f77c561a44ec59586a4a57f1914fdf0a6b9f848b1\", \"d47ab98d248cb9166e71adcd4f8f7c37eba18084e962be4178483eae1279ecb6\", \"d8bbddee971ff7c981c8571e5574e9c1d6ef67906d313cfe568e68d2c5e72445\", \"d9618f4384cd9275d6e8175407cc419c79d07a2cdd8712079c2ef070d22ab048\", \"d999513a121d2455ad011978c9660a312588c5e5a2811669877f824bf1a16c1d\", \"dcbd866db32313f298fde3a46147b583dbf3d448be1ddeefd4f639077b935607\", \"dd1601e843b9b6a390bbeb3d7fe0cfd6539e8ad3507001fbb5d5c42b7ad04fa8\", \"ddbcd948e2aa24edb1fdf7cb4c2ec3edbf1a4768a58a1531e1c5314e4ba55d7d\", \"dffdfc9e22ef53c9883a4b84260faa951051a189ef510919f721b8b81ebb054a\", \"e0039591da9eb93ab685960c017774145679d558ed0c24c3841727b7e9cc97b2\", \"e05dd3bc53653914e96f87304ea8fb6cc2bd8d0ea95ab1d58509e1c7a973b63e\", \"e16510dfb7be07f2d9dfc7dc153a969013a3c2062cbcce54468a763c3da898d6\", \"e28093defef840c25cf47bbfac57c9013b006c8ff1ed690aeeb5b4a977e05824\", \"e2ff691d68390d88d6d6c6d3299af0bb81f7a41e9fd36e4789b2e3d1a981d16e\", \"e32e9dfe202250bf43bfb9a5db64c09afd207a8a2e046ea65b021c01702c8531\", \"e378296dfb31feb2bcc2ab5b41e5a7909ab76dfc1259b811b5771c415942cf6d\", \"e7a8537771375b0585afba6117d86ea18cc0475116c04c877f6b2ac04a762eef\", \"e8b1aa1c87344c18443ad2900b207e74bcdfc5feaacc1ee0b92bae722af329c6\", \"e8c457b57f23689cd35ade54d5a72174bc295ea109df4a008a4cdb35dd4a3747\", \"e9119182859967f164f3c01b9cc8809861bbd253404c653c9829ff011897b8a1\", \"e91361115163c2d710496e1fa18cc9eebf20dcc4d06a1c090a83b05fab4c2bde\", \"e9bf87537ecf618ccd7d811cdd97706f7d99c35914abba11339a542fbf5d3e7f\", \"e9ed71d51cd4152340a5be47113360f2f85ad467d54b3f4200d1d30f571e891a\", \"eaecebbba53f823ce6c475bfe6941e101e4bd6b53ff72872d3c0a9cd714502d5\", \"ec5c2bd29db94e89e5bdb2730159ee0bd6632fabe17e56cfb6c12186ad624a25\", \"ec6bf57702907251fd7317be0f25364b29b8c2fa337fec0e24392835a413ea09\", \"ec7cf2ab1c70b78ecad01cce7d1c3fa014720780d3dcd8bc405e6ab10bfbad10\", \"ed1d8ea90c4752fb408855daee4a9fa8f90afc2944c444238cd70d973982a3f0\", \"ed49fc4715e7fa6bd6c741a7d0d8884945b4d2dfb08556affae5be558e596ee3\", \"eeee41f911986d2db24812572fe292c5ed0bacb081a2902ac07841486e010a67\", \"f2df57f70744f73cf179553229e9c12502a47c52553cb2a793cff58725319ee6\", \"f2e837424cacf36a6f02adb7329ed8f4a8f0a973aa2dc4cde1f01dd74c9243aa\", \"f471de63e6bda16f480eba6467ec5c827bc35dfabbe6b75c708b93864317d766\", \"f66ed939854dc32ced5d696e46a48711473bcac83954ab46cf4cb3bcccb07120\", \"f721033fa4bca4d178f9a3a0911a525b23815a20aba3f21fcce538463413ab46\", \"f758d9a99d1a20ebc49c805e72850d1965e7ba6f900a950a53d667e8364b06a8\", \"f7de5a06e0875f76ec33cc7ed7d28193344682f6b624ece9cbcc31f15cf76593\", \"f860232f3c17e451910a3128ea09ecbe2df0419ff53cebd639ac96588a7be72f\", \"f95ddf4cffd18a2c81ee73bd70b194696b05b244b1c3a646b002585fb5d4fa05\", \"f9cdbc770504958974652efc1d616c013ca992990ecb047815d7bd9eb69aab77\", \"fa646d472fde89340433fac18f34b31d448d0c3307dcf27255ba4cbfce929095\", \"faea32276ecd0db773e3e86d4546e32b1e7a76294e67b5660b1219fc30e1ca92\", \"fb7d81f81bcb3c5487430fcb9f805b71849f6541c493534bd8b5ce9dc19bf406\", \"fbb5a5bbfec2c3845c6f5f4cbe16229e9e63486dd85dd5f1b433666270d13eab\", \"fc9ff99b2ce24c862bca1039f30294ef907cbdc0a7f4fbab3a07f623092df4e2\", \"fd386bab201c0e6b48eb0ea18f7499f8a6f88d704f9925b34ebd70fc36b4e3f0\", \"fe662fcbb11305376291bd94498e7345edb254575e9d5492b2c3d816c8d2bd6d\", \"febccfa732cd7a1ba30c15db14abb8977e51b3651a63663793e848f4d3860171\", \"ffb308ad5790d19e02521625cc6e5b71d4ddf9891f0b0a5b0b24cc79558884dc\"]",
            "receiver": "K11Pperm",
            "registered_cells": 12,
            "registered_roles": 120,
            "required_cells": 12,
            "subset": "U",
            "valid_roles": 119,
            "value": 0.669873224181261
          },
          {
            "defined_cells": 12,
            "diagnostic_type": "commonK00",
            "distinct_query_contents": 18,
            "distinct_query_visits": 288,
            "incomplete_cells_make_global_NA": true,
            "kernel": "K11P",
            "metric": "overlap_plus_soft",
            "query_content_keys": "[\"https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching\", \"https://en.wikipedia.org/wiki/Computer_network\", \"https://en.wikipedia.org/wiki/Domain_Name_System\", \"https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol\", \"https://github.com/RakuLomis/TrafficTracer\", \"https://github.com/numpy/numpy\", \"https://github.com/pallets/flask\", \"https://www.bing.com/search?q=beginner+guitar+chords\", \"https://www.bing.com/search?q=indoor+plant+care\", \"https://www.bing.com/search?q=network+traffic+analysis\", \"https://www.youtube.com/results?search_query=astronomy+documentary\", \"https://www.youtube.com/results?search_query=bicycle+maintenance\", \"https://www.youtube.com/results?search_query=bread+baking\", \"youtube_video:R6MlUcmOul8\", \"youtube_video:aircAruvnKk\", \"youtube_video:aqz-KE-bpKQ\"]",
            "query_visit_keys": "[\"01ceab4c5783ba135d98ce429b137a015a224ed7020c0bd2aac67687fa717883\", \"0218db68cb50cbadd52e943b3a9bbdfda5fe1bb5c04ea61f4ddaee7790ab08c9\", \"02cb1aed0552f0489f98e3c034c7d4d3f77aad2f12516350b033401291856de9\", \"034b1ee007143c0933d70bb05dbbd48d8c4ba33966e2d6d1d8b98de3985231b9\", \"03e48f50073a691e57a8bca4d6204ff11003cf8daba604347723ce4161d15a5b\", \"03fdbe6b2cb5688fb69e96fa69c0f8003988c7fcd7ba0ca348cf1cf10aada81d\", \"04f6218e09fd4953a2a792846d431027ce994c4b2505002b8e90bba01f974d2d\", \"077170cd95f7dcc8c9b51c1b5f0c87817e9474be613e917c178334a74ca65a2b\", \"089baaae46e23f1ff4774e2265447cce3e7a4ad08f6442a28eb5c60349898ccb\", \"094dbfe0d05648bc8744f3b33f0d98bbe3cfe6672e7457e5ec019c2b9ff88351\", \"097824151132eace7b3579e9b6cd98f6c187621658288bb9e6e33b5e29fec966\", \"09e3715b11aa044c3f8610bbc3de66735330ca5081e005a435c2477a09948edb\", \"0a020076f207e8a4052c2d33b21e3ef4398e5d89ee05712f28c592fd51e6f178\", \"0a602de92783dc9b9d08c22db2f1ad723992a2e4ef0ce03cced43b6956bdecfd\", \"0b6bd7cd8e114d64384333b7c7093af3b7b2df880a0d95afc74c26bc75c5cd7a\", \"0cafd0d377600dc90f3261dcd839a56637dacd438322ea5275814b82c0199de6\", \"0e1e2eca50e9ac747fa94a81106095470660e5798e743b17e1b446d1b41f764b\", \"0e530b9ff3304a3e9b81d99e679424c896723477018a504d06fb64ac251519a4\", \"0e6ad5541cb9fecfb5ce6041a865447a485db707b658504bf259688f62b85e06\", \"0eb44ed797ac04ab27595239f0fabeb8547c36a600fce25a3f7563c7d2453518\", \"0f2021b871de8704c9942d095ba7a93d3095ac3fc430b98844c633d03311835a\", \"10086ed689855734f58cc031cc278e33019188fd8ad2a9e98e21b9aa77442b63\", \"101921dcdbfd5e96b24c01052659272b06f18b55430ef510ded00599c2cd19a0\", \"108ac73eff564974494260086b45ca217bb579dc68c6aadc028cfa2a449dc092\", \"11b83a9973221fd1e2d948f3904821f040c46c208a0212e8e4caabb43ff84fbf\", \"12604728e03ee53d34fe2cfd228521bfb2439dabb8cc56dafa207010a41c6314\", \"1325bc420827cf0959124d13ca1af08dfb793dff7a76f5b55e36f3d243abad64\", \"1394e024aade3927a36161e2c1e2f3c14f9f492588602e0438e8cd10003752c3\", \"14f8a5aba501eba0842d5d98da622700322fc51e0dade1f5e83391370cf4da1c\", \"1634019731575933d2567b238994137402dd8a362f3631960b328691c0dcf286\", \"166c37c8983cbd70511eaad6ec9b3ee169708320998dc5f25106f5154b3a495c\", \"172d3a47664101436803c38a3b5b740aad4e0622d48a332470c65e56912ca706\", \"17456aa6698e1f2804d74039521aa1b4aadaa0b2d4a925d9bf371f8b39b1fd96\", \"184b7e5e500921dcbba3787b654ca9d2e115e2e0d1837d3705e19c12c346503f\", \"19b2577becd1f68d8d1d5557aeca0d38e1dde2f85928541d352de4be7beea6af\", \"1b9c6371a19deb0ffaacadd6bfa556eef68d357b2a7b524ceb46c6a8f1ad46bd\", \"1bf5de3abc16199efd9572379cd6d8e2b5807a61c56162f34a7514efd9b53f31\", \"1c123979e7186c5cfa19b2bc7aaca6d0bf42269ee0816e087d052ebf2f91a669\", \"1e7b90270e34f6e735884d1f22c90aa66083f24fc4ba7575762c935199b9c71b\", \"1eb0cabe10713af70a38b971b9825cbdd11d8cb2764661ffffae7f7920cc1aa4\", \"1f460f2f39c814983d8ea22c856c2c4de4cf8b14e7826d9378b7b1697f7dadb5\", \"2159f4abc6adc66604363606709b3a42765cabf7e2dd436c809e61823f1d7313\", \"2170553211c2b58cd8d8eb2ac913ce20caf215bcc0e988457bd7c92dfb098cf4\", \"217ea5b666abed4a15073ae4fb796d4e89e3a9ad3aba004f5376d4ba0aebc8d0\", \"2293b122f1981a8eed7ad0cb719c484b9b665eee507d39682cc270c0291250f7\", \"22fbc434e6f0515626132f9cd25f484526d31ea1de7b085d91b238d1a83ee60e\", \"2318a3c9d359abd3b1ceb36174e9ca4bbb673b536cafffaf315d46d99d834a0c\", \"2415fc3671895e4cf3cee65385729865e0558d7fa71159f119338fbf85f39461\", \"24741bab4b168eda5c4f4a41255f3ac2ca0e00f0a7a58864ed22d4d722cee978\", \"24b83b01e4773737bb4513ec9910d3881450af3c8b8fabdf75a234d649af36c9\", \"259115fcf879654711a29d47808f49d009cdaba153c3e57e7e7db351bd318ced\", \"26e28e44c399400e22dbc81d37a83c4a39f119dd3789adda0d65b3bfff925e39\", \"2789390ae9eb61b5796ccb87e79a9ec9be22965e959f37773e28a64d9f9a1bb0\", \"28b95c53e8c444954b4317c16f219ea5aecdfd966962b181b544682a77cb7736\", \"29b4079669d146fa9db8264a0e36d2aa3a12793dd26456cc30c4c78b15feca9f\", \"29df93c487d06321a2afb866d9aeba3e20d9d0ff6b07961b5d96906c3bec2b1e\", \"2a8cd89925653cf6db22fb75dd26b5dff0d1ba038ce826ac2c566aee9034dd96\", \"2b735241e908e9f706725812867cb271759979b20c7bcd09bc6ea5881b99a6ac\", \"2c8dde7866c6934c6c1862a8b00bbfba7470aef7a1493f5b461d3b63c490f72d\", \"2c9036115a714edfe3b62b6678f170363f7c63eab074235d552b647c5606e062\", \"2f17eb49279b4c49ae603198eb0950db0b2c5bd2f32ba8695c838c501c85c6e0\", \"2f7292a73f772499336f727e4fc8c4c06afdd97897337510463ca82c21893068\", \"3002432dca98302bee87cff7af73fce29cb999093d4383b33c586b9eb2545035\", \"30441de7fbfbf994f0c221107dbfab0c6d9a77532fb23fe24990c09151b17811\", \"306ca36fc450c34560daed2b5808a02d22e96d9f4d7098e6010e78943ca39d8e\", \"32953b7e21b14654c8654da21d2a0d8a807825c4e0c0d122fd8e55adffc07733\", \"32ab15bdbdaa8b55bcfd1af9f6946c09a2b280b60c509c922df2dbf8d3d23769\", \"32b73a4edfbe535a6430aec8dd7f595cbd3e7ec61f0058815b6ac8f0274742a1\", \"332d2d24f146b10fb7948a7aaaa78c9626152d2ff4a55c68aa90efcf42ab7b62\", \"3362b6e112496be290438fcaee34df49a0962aeaaf616ee5e4389ced27bfab51\", \"33c13df4c8b16150deec2519baaac73848a081d8d9d3d30dc6d4e09108769d19\", \"353eb838ebd19c5df593b9f678706bdcd3cf4a202c14ab2d134fff1bcb5d2a2c\", \"3631bb44b4a11359468ed8ba84d826e8f73163dcdbc103ca1ab601d32fbaaee8\", \"37434cb220c21e202e0f093f181e5ef84384ffdd3f270f712b75694ca560608e\", \"37c6d3ba31b14a2db860e0e2af4860e52bdbcc2be5681dc79b1b91b64423f13d\", \"392ad04c94e7db2f8bdfab2cdcc090aafabb9329d81f4e0bd2d8d4a805901d23\", \"39b7a953b7c78dccdbb906b3ee3e7fe92f2ee7c16ff759d4bbcc37063ddef2b0\", \"3a6841d66e5bcc38cbdb4dd9b3e48868c265863b870d149ae7142a6e0e0b3b1d\", \"3aae47d5da95aeba1676cdc85e8f92ce59bd43a83afea11e99a2fb1f4dfcb10b\", \"3af3a6b6375d92dcca807f923419be4e6901ffed878c7b3dcf40e90822fb15dd\", \"3b24a8bcf94b811803e7154d06cd9ddf8966449a5230cc70d0bea89c4b462ef6\", \"3bedf040f5dc497f0d316741947f580abb54a78a126cc31ee3b81fe0dadc3d06\", \"3c06695ef287fddd9b969f80e321c3179adbffdfab8f1d00a00e07295eca7771\", \"3eaa4a5b900f8196ebb343cd1ead21fa384653dd2f85c3b61c77a7878f03dc79\", \"3ee7bffab79b8c95908a65d32e086b840b9faf9ba4967796990a48f37466b5fd\", \"426ea772de918c9cc333204bd9616a6d8d56cc4a070c6850a8f36478237a3bce\", \"43160ed62740b0ab71bc40ececc6c8c1ea3c146651e8a91302cdff1b1d7d10fa\", \"43737f75a3793fb71ce1c1c8880baed0dc4ccb0d8394bbd7dd25e30a087cfafb\", \"441901771c5eef457dd670657e1137efd538e177240b7a54db8bdb8b7eb36a7f\", \"45a7e41e3c2fd72afe000cbb5f10be00ecdc1055d6ed705e4d61c31aa2ccc601\", \"460f2086538d0c4a759b54365ec5a263447e39959e4e5a11e7a234b851437933\", \"4611850a2140569da9a5c0011ab11b7caf40e5ba05e8cbb5bd499d7f0cfc4ab1\", \"493056923975be9b1da935901c61f1dba297f37d1ed820e42ad2a3a36174fec7\", \"49e698974df89dee35c3c85c85317bebab065faf7b47aac0ad36e2a1ebc24440\", \"4ab2020d0f4f42ce562356a5bab499a6b6668c93a947660a3825c471e9191ce1\", \"4afae3e02f075e01bc895a98be42a712e83b0f699d3cc8e3e0b5640b65065e62\", \"4b1c2c875c1cbebdaabd470e8dff4f9902d6035fb2d111a37c6eb61f75053c33\", \"4b7fb8fd9f18f9581cd780b23768281b970b2374e0801ed309583b727072b64b\", \"4c72aefd42cc438eea17675d3354ca4f9f696b531541ea631409e5aa9a9f8bf7\", \"4ef83c5635167b8f5a765861be240459ddfb4e2fd8707e4e9e5e47bc30cc93c0\", \"511d8a44bc8d409a91d1766a23957e644c3b6968cbe27a5b3762d58c3f948abe\", \"515774370522147f9ad92192eb2f677da899b685b13c320bf35b8c4919597305\", \"51754b5fe5c40536078e00bdc91b9c64990c9fc28f92389e145dca2498aebcce\", \"52636f12398c656a9f800ae26e57f9cdbba4fd4ffa6d7f25c0a37e1215070609\", \"54c7964c596b038750521f99900e912db74f4172fd6d6e633a6bd4624050847e\", \"584d862039d600fe46a23716c03c64d8611a78b337233dff4e0fc6377b9263df\", \"590ed0ade3d2a629246d430c0b68767a686804e9cf7ca48211b5a09281f56c0a\", \"59b64bc4aa0ba59b096e6b52642b65e3abe25af4602c4f97b546beccdc467787\", \"5a842dda3cf18ddf896ca4d8e637b8f1459047cfd44a513aa2228e5e3efd43d3\", \"5b142b5149d4322181a1ae9fadbdb41c78ecdceea46e19baa7bdf0e824212602\", \"5ba852c8956b341042eb5f0e78ceb0b69573e49f2aeb1242cbb0abecb9528b75\", \"5be12e5d8cd75a5930e6e87b4f67bc6ed4f2824d015f93555ca2d288b8e0db9a\", \"5c394b7d88f69717cb79979cb71ae78a3311ba3b6613cc6a6cdcca8bd4d3bd03\", \"5cdf858af18fdb3cec274c49e89ae606207080e893df57deb423812e5d2a4a8f\", \"5d51221420289bd5177b35a3e961b6a5f7f41cbf3b2b5fb773f94b088ae01466\", \"5d82b5803b3254691537b4825cd68a354c48151d4e89ed7139b4df6f09c5a56d\", \"5dfe8eb7f4d5e472b56ff873f30eb7d0848c08ae40b604beb19087d1790a05b9\", \"5e1fc822999060348a6f9d475caa8be33bcbb0d097a5d9241e386d22d586fceb\", \"5e3c484f7baaf2f6b06275b67dd29b2a0b331f149523c75f219711ec4d98cb06\", \"5f29bcfdde68207924b46e77ceaa8163086bb9697e6634f00fb96b0acf0be2c8\", \"5f4edb69c1ea2484f6cc929761dc84a504cd7e2da144b6fd3dbe9ba8639d9ceb\", \"60c7057d8a4285d5c67b9b513cae1c5e6c35045c32ca3a08bbf6d27396312a49\", \"6130b2dbdb7b0963c8d56274216d8758dee42c6b2c2f8a3cef4841547d5435f7\", \"61d7ab1a9d0eaca9a7e7f7d8f7e4aeb91a570e69be05e46b6470ea379167fe28\", \"6362b87b1124a02ae56646c385b17582f7b5c0859d2ffd49f91074f56a4586b1\", \"658726878e21c97d2f60f415149169dc8a70c07b63cdf1ca33534f7ccd39bd00\", \"691e8c5c7fd9ce5baf78e594d4de174840fa73953f455b19b63e8b8b4cbdb1dc\", \"697985f3845457109f9d9b58f8d88f43e4901c877c706c46618ab6203b3be5b6\", \"69fe837aebceda2b958fa2d95e0c8ce64599cde0629690653923a9224ba00989\", \"6b76bdc70471d6950cbc3c66df8981f2537cfbd2a33b0eb7627804897b485158\", \"6dacc1f7e6649622efe348dbe59c4c2ddb2b205bfda1dc552e4fea9eea2f1bb0\", \"6f0a0cdf755b08308f82faa5744ae7ae8a723590a720716b697c045542859266\", \"6f1af5ab15d43e5010e58ffd76336ef2066f7b0c0ba6026ed77571733855cd21\", \"7045d33c6526cefb943216369bd3cf1e762a88af76c158b5362c67edc07da93e\", \"709454e5312535c76f46b23d7499b40234e5cb7edb8c9bdf57944078c54499ef\", \"711eacc87cfcbe1907c4843dd58edd81ea71b8ebab7435179150f8d6c882604a\", \"71ae7b0c146ef99163ee715ba6d5425022e2c5ad845978d500368ada1d892433\", \"72a3c51e9ad8d8646fae4594c7d12187966a8a23d83ff5e7c40f17b2217a219f\", \"7305634a9d3bd5d152c2354ad008cf853e80d982a08ca0f3a5d02dff05ffe782\", \"730b8f98be0a830dcd8b7871619b4dc685a52baa2c260d8eb753a6fae09a24fb\", \"7402068a7f923b7546a83b81ba91a0dbdd090ac5b11cd6b22e0c71fa25951c24\", \"75d85e53b5be5d179b993a5261fe9ba9bf0d55c8be191cac9c33fc0f060ef4b0\", \"76c1539546d3c0b2c714e8b00ac6a0893b4d398e301a74abd96c8a6172009a86\", \"787fceaf7992425c446f1bd6ce8082f73d95583935c9db957caff57e943e194b\", \"789603868208cc7e4eac3a5b0257b0c622dfb96bdd16626221196ea1bb2649a1\", \"78bbabe91de1d0f923afb15479220b666b4834b86a6c6adf6633d53043ca7c65\", \"793ba8d172b789f6b6f770d136043f106a17fdb37367c7ce89db0cd9c2731c82\", \"79a7a9d5d495224d4662426b7de7983e773e2aed2df1ecfec214075d1bb16719\", \"7a27954d58bfa35291abfa63b169d70409942db6b6f854bd643be4e352c520e6\", \"7bfe8c68ef91ac8dfa02013c7aeee81a71283c264f6a88e130980a8b9fe6239e\", \"7ce780de9bbecd4cad15f2a3539e9cf243e576eebf398f3891ef57bf89d0e5df\", \"7dd9515d28a76e0c5af7e2fd38e4d2aaffa3db5730975172ca481531229b6309\", \"7e6a0eb5236092a0e6855b6c75c47c413830143d375653733aba24c5eda6267c\", \"8016c427d9ee17d942c291d6dd90bc4fd6aa1dc7af17d69edea0e179ed450e97\", \"8042bdb1605c11cbb9a3186d109e3a3e3b5af17820436213a8ed604f169df702\", \"8153fe5bcce7e058247fa5cbe7150de55c12176c75c2d1ac0eb671e19283d1cf\", \"81a1b43b15d8b63a6589cc1d4a2712fc0bb5fcb5c8db10334da3c6c1d83f854e\", \"820ce2c336f2290400d271068f999e64578385764f78120621047eca0b709b86\", \"83199c834d4ec1d845025cfc05367d8f1dd3a04f6ce2cbc98429f29f6be95fa8\", \"83a3e5fe4f000d0cb22b4711946134d4f3390f31691ef86f27f3ba5cf570aeff\", \"843b8aef1de4f7c0498197359fe003dc12c285e8386ec76f858c45d2999e9893\", \"867d5a8ea26b2b464a19f6355aa2c84c0d9a2f365ccd1445ed9a2245064f0455\", \"86addc30389a04debb31645a8309c03ef15c0261ce534e183950fa3b1bf76315\", \"87a83fd9a6e3d0470f161ef848b4377cd75438a5a7521a73371d8276c404b05a\", \"8878778a3182be756e5f8ac170cbc7b901da83ccb95b7ba9b8f19abf91c6edc9\", \"89499bbab648577e922ab7e45cbe74f7a96f35f5cdd66eae397ca2772435861b\", \"8a550791c87e3163d3329d4032debcb3bbf5dc4d6103ba577b564681289aeb8e\", \"8b738bf2b0f501e0ad39e5fe8d9f2ef04a5314bacf2007bbd55c63b893676a58\", \"8c4eba0e465bb789be851aeed06b377117475aed0de2fe791623f1a02f191904\", \"8f60b3f1566304f0cb7415879fdb201dd381a1a9ddfc4e7462734f60053e0a42\", \"9068de0905bbaa8bbbb3a49d321aab90ec0e741f82e57093a04ddc6d9f8256dc\", \"933e43144f8c95bf293056c09565c6c5717ed0f06b9d88fc3c97cc0598fde1f3\", \"944c4a927314fa3a61b3cc67bf1c32ae817b2d7a3bed3da16f17eb6812a0912b\", \"945ece3d7e910f1eb0cfb383450385ac57a8c96734ac31b8d2a26b4db514d8c3\", \"95c52536a6cef94bf9cb6ed94352e86dd69f0ff955245695fb9fae78fca506ff\", \"968331709dcab3c2bb5159d3f80a0b85622712ec5732e53df45ed9c4002b07b3\", \"985dcdf60800d67af460706683eb00add03ab4a14b16ccb039125f674ebb4ab1\", \"988dfdcac6a8a6f9aff4c629dccc63a136e8e1671a0bae38178e1f04218e8123\", \"98d1a53787b5ee7d47abaad5039563a121afc152c7acc772e0d45cf5974c8ec1\", \"9a544ffa9830b9c9c504f2379e79d1325a7c8d3a472b6f5c8d5597f66b4f3556\", \"9b53fa4b136ac41d748042d5a759f3306bb289d5ee21172d94f810a78b98fcd2\", \"9c04c72613a8ba804b833fad62273d426914ac9a1434be8814322d53899f23c1\", \"9ca5c72f04bb1d86611dd194bdfeaed82464928102fe1a797cb0b916be5fb5c0\", \"9f7050e01813149524f8065d77954911819e923adb1b19f608a2507532a33a23\", \"9f79b8a6a2ee59c0a017b1d3977d3606d1fe893c0bcd64257ecbea696fcff3d2\", \"a221adf80286d7ea82f9ec0b22fbd80d0a65b9f286f21ae6d11dc7f82342fec9\", \"a39e88132ffa5c0e23c656bbab0a092d7edfda923040fc1b8ec025f6b9a7f509\", \"a439937ffba2fb64163110378955cf8115c55ef3485f531465a8832e2d89b0e7\", \"a4efc360c31579f5e9116a29b9c94519ec82766ebf98321cf5e63ca2e015653c\", \"a58e8e02465cfea7b1b4437948c24f5f2e4e6190d0484e42c3f34b333c6ac13a\", \"a5c1c7a1eb6fc785d86b3b1745d3786114d25556f9e99ca60c047b3f4b641f7c\", \"a5db0784f1e4a5f093eb58fcd7133ebdf379d0c2feb041d9ae04a02af5d8f37c\", \"a6602a239d62a3ab097bcf98b066f0e9926b84b1c618e93287b5c6fbc3b214a1\", \"a6e0e9a6a481336f8fdbbe01837a0692b1938ec21eceb304a8cc76c2e10f3b26\", \"a727b866883542ec7e613833cd53dca26c81e6f6a6512646f373693e38151eac\", \"a764cfde23ba628d106a4de7bcc39f2e349ce99c2cffba2198ba027e7a83671d\", \"a7c2a49e8d8a6d4e194855b5bae0dc03e9f22b502dc66d44b029b7d754252839\", \"a96bc6cddb9b790e88b26b3e549b95e4f6d5110857ecb4c7a41f45b421e13c13\", \"abfb378776fa8db68e5e8a4587dacbc37126c58f4852ce89f19a432ee30f4558\", \"ad759ac53bb46a5271910596c4cc384084ce1af56ec693f789a20db1f39c7a31\", \"ad96e8d0e936853fd1a391f6c5a50236dc623855ec347497ddf7683dca4cd3b5\", \"adabdd127e1eb05d799e48580bedd3d0db14167a67a9cb7a55760a342eb3e0e9\", \"ae3abb53e14c55ba328c71123182b3f3f43ae1da3dc3a33adb9ffecdbce2e5f1\", \"aef9922879ff80b7a42f112b580ead2e63881daf0cb114dd25442a7afc4dddbd\", \"af52608f595c77a9e25278375738c4ef448bb539fcad5d1ff00f3e28e9fb3ec3\", \"b00a157fd65c74d98e00c7f3a2c963fc3c45e37d2fb50489e697eeb9c72abeb0\", \"b10364b94eaee7360cc176a6aeb58b3c4e8c3335e3cdd2df2542eef1d89c734e\", \"b2a248b38d64edb39e04f59a7307735013d34c8056df5bdec012fb8fa74cad26\", \"b512a5ad2b33ab1b74e21ccebda05cb80469590934f2c634986abf2503137ca0\", \"b5517f8c15daa37ddd0cc90497f01e2a14eb3b3c730beb87ad6df7eac8110b4d\", \"b784739fd36101dfedf98bc85b0340cea008a2e8577ec5672cae3d7bfac97acd\", \"bacd251aecaed03974a8967d64e5bfd531027ef999143e387d2711de233cb50a\", \"bb8056a12085354f4a8d6a50dfa3ae7244d79436c953169d98229c7a7be39f49\", \"bbe06ab7b553f803a5008cca6a89e5435ca0b867c5b2dbd475e1815065e8852b\", \"bc8119e0dd642404b902bb2c4978d0d66fb30c535fcf5b5cb8cfc81b771b5846\", \"be93b39a60b64da3995560d2613c8984aabdb29d984aec443549993434899412\", \"beff471a827566ed2960e978ded2f5e792af16d9d9eef705b81ac1448cf009c1\", \"c0e14c41b198cc444da334dda223f1461ad3fdf9725045037a1b403d184a702e\", \"c10f67dccc1cc8109644e9c75f06bfb0041f27e349c8b20ef21505c78dbf6015\", \"c2303c2d115b0d02a4f6600966ee4129e0fce985c5c9c0b2dbcb20cc8b671dc9\", \"c282aa610c729bed6cb8fc2b215463396bc829d9c2a58c413beade91897471fe\", \"c325e249789fd4104eb85f59740965b32aef42c4fe8874dc0fe9265bedc72228\", \"c370749e3b611f84ee88671129f3032ea4a2a7e5484efd2a11ba00654a7fe0ba\", \"c3d1bcc0ab7cc82d28442ee46e39463ffa14c329baaeec539515c654454d00d0\", \"c45be68861a61b4745c51fd095c33b915acce79a74940263f524b72caabea940\", \"c4723e7ce0f2de8d02abd2fa8923288e3d30e5fec869a7adc7428923c7734f33\", \"c47a062a74b11a8ccf4663e76a7ec43c78f7731d503408fac7c02454d5b96e0a\", \"c670eab18a2ec206a829869a11e2df8c4e9806b93241e8ba281961846eacb538\", \"c809a44248f0b8bcbce6ac41a92181646bef6cc07eb0b95e5be443339c9f3afd\", \"c89a66bd519f8f1ece2c050afe711a4b7d8d78c07a61ef3a13973a6c9a95bdf6\", \"c9117115c404c673f261c72af31daab9436579743cea4d8cdc8d7a4019e0f8a2\", \"c99b38ad5d76ffef9fbebd2978082a7f1bac42aab87895578b0f6c065c4812b8\", \"c9e806ca00172c14abad739160f250427bf6c6f52ef59f41a365973d7b63799f\", \"caa45fb342118e4116ed23d1f0e2c90650345cd52666534fddfc3d5167837e29\", \"cbf8136f4c9d695fe25f109ba80e628418632444f07c2f056cd2c7d91b38bc10\", \"cd0d0484cb8a22befdf47f879a08c58d9b0e1819e31e7ad12a9e56b81a444791\", \"cdf74c9aca42a99aed674c630166912dc7fa1e0784df8c1fe752a6d6b69ed350\", \"d372a8d28fcdc3b9a41ca023c63a680523763ce200791916766e358c1cbe562a\", \"d399c431a96d38f96a4096751a3541b4125c93100f8ea6682629489ec5270572\", \"d3de711ce0a6a05905ae757f77c561a44ec59586a4a57f1914fdf0a6b9f848b1\", \"d47ab98d248cb9166e71adcd4f8f7c37eba18084e962be4178483eae1279ecb6\", \"d8bbddee971ff7c981c8571e5574e9c1d6ef67906d313cfe568e68d2c5e72445\", \"d9618f4384cd9275d6e8175407cc419c79d07a2cdd8712079c2ef070d22ab048\", \"d999513a121d2455ad011978c9660a312588c5e5a2811669877f824bf1a16c1d\", \"dcbd866db32313f298fde3a46147b583dbf3d448be1ddeefd4f639077b935607\", \"dd1601e843b9b6a390bbeb3d7fe0cfd6539e8ad3507001fbb5d5c42b7ad04fa8\", \"ddbcd948e2aa24edb1fdf7cb4c2ec3edbf1a4768a58a1531e1c5314e4ba55d7d\", \"dffdfc9e22ef53c9883a4b84260faa951051a189ef510919f721b8b81ebb054a\", \"e0039591da9eb93ab685960c017774145679d558ed0c24c3841727b7e9cc97b2\", \"e05dd3bc53653914e96f87304ea8fb6cc2bd8d0ea95ab1d58509e1c7a973b63e\", \"e16510dfb7be07f2d9dfc7dc153a969013a3c2062cbcce54468a763c3da898d6\", \"e28093defef840c25cf47bbfac57c9013b006c8ff1ed690aeeb5b4a977e05824\", \"e2ff691d68390d88d6d6c6d3299af0bb81f7a41e9fd36e4789b2e3d1a981d16e\", \"e32e9dfe202250bf43bfb9a5db64c09afd207a8a2e046ea65b021c01702c8531\", \"e378296dfb31feb2bcc2ab5b41e5a7909ab76dfc1259b811b5771c415942cf6d\", \"e7a8537771375b0585afba6117d86ea18cc0475116c04c877f6b2ac04a762eef\", \"e8b1aa1c87344c18443ad2900b207e74bcdfc5feaacc1ee0b92bae722af329c6\", \"e8c457b57f23689cd35ade54d5a72174bc295ea109df4a008a4cdb35dd4a3747\", \"e9119182859967f164f3c01b9cc8809861bbd253404c653c9829ff011897b8a1\", \"e91361115163c2d710496e1fa18cc9eebf20dcc4d06a1c090a83b05fab4c2bde\", \"e9bf87537ecf618ccd7d811cdd97706f7d99c35914abba11339a542fbf5d3e7f\", \"e9ed71d51cd4152340a5be47113360f2f85ad467d54b3f4200d1d30f571e891a\", \"eaecebbba53f823ce6c475bfe6941e101e4bd6b53ff72872d3c0a9cd714502d5\", \"ec5c2bd29db94e89e5bdb2730159ee0bd6632fabe17e56cfb6c12186ad624a25\", \"ec6bf57702907251fd7317be0f25364b29b8c2fa337fec0e24392835a413ea09\", \"ec7cf2ab1c70b78ecad01cce7d1c3fa014720780d3dcd8bc405e6ab10bfbad10\", \"ed1d8ea90c4752fb408855daee4a9fa8f90afc2944c444238cd70d973982a3f0\", \"ed49fc4715e7fa6bd6c741a7d0d8884945b4d2dfb08556affae5be558e596ee3\", \"eeee41f911986d2db24812572fe292c5ed0bacb081a2902ac07841486e010a67\", \"f2df57f70744f73cf179553229e9c12502a47c52553cb2a793cff58725319ee6\", \"f2e837424cacf36a6f02adb7329ed8f4a8f0a973aa2dc4cde1f01dd74c9243aa\", \"f471de63e6bda16f480eba6467ec5c827bc35dfabbe6b75c708b93864317d766\", \"f66ed939854dc32ced5d696e46a48711473bcac83954ab46cf4cb3bcccb07120\", \"f721033fa4bca4d178f9a3a0911a525b23815a20aba3f21fcce538463413ab46\", \"f758d9a99d1a20ebc49c805e72850d1965e7ba6f900a950a53d667e8364b06a8\", \"f7de5a06e0875f76ec33cc7ed7d28193344682f6b624ece9cbcc31f15cf76593\", \"f860232f3c17e451910a3128ea09ecbe2df0419ff53cebd639ac96588a7be72f\", \"f95ddf4cffd18a2c81ee73bd70b194696b05b244b1c3a646b002585fb5d4fa05\", \"f9cdbc770504958974652efc1d616c013ca992990ecb047815d7bd9eb69aab77\", \"fa646d472fde89340433fac18f34b31d448d0c3307dcf27255ba4cbfce929095\", \"faea32276ecd0db773e3e86d4546e32b1e7a76294e67b5660b1219fc30e1ca92\", \"fb7d81f81bcb3c5487430fcb9f805b71849f6541c493534bd8b5ce9dc19bf406\", \"fbb5a5bbfec2c3845c6f5f4cbe16229e9e63486dd85dd5f1b433666270d13eab\", \"fc9ff99b2ce24c862bca1039f30294ef907cbdc0a7f4fbab3a07f623092df4e2\", \"fd386bab201c0e6b48eb0ea18f7499f8a6f88d704f9925b34ebd70fc36b4e3f0\", \"fe662fcbb11305376291bd94498e7345edb254575e9d5492b2c3d816c8d2bd6d\", \"febccfa732cd7a1ba30c15db14abb8977e51b3651a63663793e848f4d3860171\", \"ffb308ad5790d19e02521625cc6e5b71d4ddf9891f0b0a5b0b24cc79558884dc\"]",
            "receiver": "K00P",
            "registered_cells": 12,
            "registered_roles": 120,
            "required_cells": 12,
            "subset": "U",
            "valid_roles": 120,
            "value": 0.6640456189951586
          },
          {
            "defined_cells": 12,
            "diagnostic_type": "commonK00",
            "distinct_query_contents": 18,
            "distinct_query_visits": 288,
            "incomplete_cells_make_global_NA": true,
            "kernel": "K11Pperm",
            "metric": "overlap_plus_soft",
            "query_content_keys": "[\"https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching\", \"https://en.wikipedia.org/wiki/Computer_network\", \"https://en.wikipedia.org/wiki/Domain_Name_System\", \"https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol\", \"https://github.com/RakuLomis/TrafficTracer\", \"https://github.com/numpy/numpy\", \"https://github.com/pallets/flask\", \"https://www.bing.com/search?q=beginner+guitar+chords\", \"https://www.bing.com/search?q=indoor+plant+care\", \"https://www.bing.com/search?q=network+traffic+analysis\", \"https://www.youtube.com/results?search_query=astronomy+documentary\", \"https://www.youtube.com/results?search_query=bicycle+maintenance\", \"https://www.youtube.com/results?search_query=bread+baking\", \"youtube_video:R6MlUcmOul8\", \"youtube_video:aircAruvnKk\", \"youtube_video:aqz-KE-bpKQ\"]",
            "query_visit_keys": "[\"01ceab4c5783ba135d98ce429b137a015a224ed7020c0bd2aac67687fa717883\", \"0218db68cb50cbadd52e943b3a9bbdfda5fe1bb5c04ea61f4ddaee7790ab08c9\", \"02cb1aed0552f0489f98e3c034c7d4d3f77aad2f12516350b033401291856de9\", \"034b1ee007143c0933d70bb05dbbd48d8c4ba33966e2d6d1d8b98de3985231b9\", \"03e48f50073a691e57a8bca4d6204ff11003cf8daba604347723ce4161d15a5b\", \"03fdbe6b2cb5688fb69e96fa69c0f8003988c7fcd7ba0ca348cf1cf10aada81d\", \"04f6218e09fd4953a2a792846d431027ce994c4b2505002b8e90bba01f974d2d\", \"077170cd95f7dcc8c9b51c1b5f0c87817e9474be613e917c178334a74ca65a2b\", \"089baaae46e23f1ff4774e2265447cce3e7a4ad08f6442a28eb5c60349898ccb\", \"094dbfe0d05648bc8744f3b33f0d98bbe3cfe6672e7457e5ec019c2b9ff88351\", \"097824151132eace7b3579e9b6cd98f6c187621658288bb9e6e33b5e29fec966\", \"09e3715b11aa044c3f8610bbc3de66735330ca5081e005a435c2477a09948edb\", \"0a020076f207e8a4052c2d33b21e3ef4398e5d89ee05712f28c592fd51e6f178\", \"0a602de92783dc9b9d08c22db2f1ad723992a2e4ef0ce03cced43b6956bdecfd\", \"0b6bd7cd8e114d64384333b7c7093af3b7b2df880a0d95afc74c26bc75c5cd7a\", \"0cafd0d377600dc90f3261dcd839a56637dacd438322ea5275814b82c0199de6\", \"0e1e2eca50e9ac747fa94a81106095470660e5798e743b17e1b446d1b41f764b\", \"0e530b9ff3304a3e9b81d99e679424c896723477018a504d06fb64ac251519a4\", \"0e6ad5541cb9fecfb5ce6041a865447a485db707b658504bf259688f62b85e06\", \"0eb44ed797ac04ab27595239f0fabeb8547c36a600fce25a3f7563c7d2453518\", \"0f2021b871de8704c9942d095ba7a93d3095ac3fc430b98844c633d03311835a\", \"10086ed689855734f58cc031cc278e33019188fd8ad2a9e98e21b9aa77442b63\", \"101921dcdbfd5e96b24c01052659272b06f18b55430ef510ded00599c2cd19a0\", \"108ac73eff564974494260086b45ca217bb579dc68c6aadc028cfa2a449dc092\", \"11b83a9973221fd1e2d948f3904821f040c46c208a0212e8e4caabb43ff84fbf\", \"12604728e03ee53d34fe2cfd228521bfb2439dabb8cc56dafa207010a41c6314\", \"1325bc420827cf0959124d13ca1af08dfb793dff7a76f5b55e36f3d243abad64\", \"1394e024aade3927a36161e2c1e2f3c14f9f492588602e0438e8cd10003752c3\", \"14f8a5aba501eba0842d5d98da622700322fc51e0dade1f5e83391370cf4da1c\", \"1634019731575933d2567b238994137402dd8a362f3631960b328691c0dcf286\", \"166c37c8983cbd70511eaad6ec9b3ee169708320998dc5f25106f5154b3a495c\", \"172d3a47664101436803c38a3b5b740aad4e0622d48a332470c65e56912ca706\", \"17456aa6698e1f2804d74039521aa1b4aadaa0b2d4a925d9bf371f8b39b1fd96\", \"184b7e5e500921dcbba3787b654ca9d2e115e2e0d1837d3705e19c12c346503f\", \"19b2577becd1f68d8d1d5557aeca0d38e1dde2f85928541d352de4be7beea6af\", \"1b9c6371a19deb0ffaacadd6bfa556eef68d357b2a7b524ceb46c6a8f1ad46bd\", \"1bf5de3abc16199efd9572379cd6d8e2b5807a61c56162f34a7514efd9b53f31\", \"1c123979e7186c5cfa19b2bc7aaca6d0bf42269ee0816e087d052ebf2f91a669\", \"1e7b90270e34f6e735884d1f22c90aa66083f24fc4ba7575762c935199b9c71b\", \"1eb0cabe10713af70a38b971b9825cbdd11d8cb2764661ffffae7f7920cc1aa4\", \"1f460f2f39c814983d8ea22c856c2c4de4cf8b14e7826d9378b7b1697f7dadb5\", \"2159f4abc6adc66604363606709b3a42765cabf7e2dd436c809e61823f1d7313\", \"2170553211c2b58cd8d8eb2ac913ce20caf215bcc0e988457bd7c92dfb098cf4\", \"217ea5b666abed4a15073ae4fb796d4e89e3a9ad3aba004f5376d4ba0aebc8d0\", \"2293b122f1981a8eed7ad0cb719c484b9b665eee507d39682cc270c0291250f7\", \"22fbc434e6f0515626132f9cd25f484526d31ea1de7b085d91b238d1a83ee60e\", \"2318a3c9d359abd3b1ceb36174e9ca4bbb673b536cafffaf315d46d99d834a0c\", \"2415fc3671895e4cf3cee65385729865e0558d7fa71159f119338fbf85f39461\", \"24741bab4b168eda5c4f4a41255f3ac2ca0e00f0a7a58864ed22d4d722cee978\", \"24b83b01e4773737bb4513ec9910d3881450af3c8b8fabdf75a234d649af36c9\", \"259115fcf879654711a29d47808f49d009cdaba153c3e57e7e7db351bd318ced\", \"26e28e44c399400e22dbc81d37a83c4a39f119dd3789adda0d65b3bfff925e39\", \"2789390ae9eb61b5796ccb87e79a9ec9be22965e959f37773e28a64d9f9a1bb0\", \"28b95c53e8c444954b4317c16f219ea5aecdfd966962b181b544682a77cb7736\", \"29b4079669d146fa9db8264a0e36d2aa3a12793dd26456cc30c4c78b15feca9f\", \"29df93c487d06321a2afb866d9aeba3e20d9d0ff6b07961b5d96906c3bec2b1e\", \"2a8cd89925653cf6db22fb75dd26b5dff0d1ba038ce826ac2c566aee9034dd96\", \"2b735241e908e9f706725812867cb271759979b20c7bcd09bc6ea5881b99a6ac\", \"2c8dde7866c6934c6c1862a8b00bbfba7470aef7a1493f5b461d3b63c490f72d\", \"2c9036115a714edfe3b62b6678f170363f7c63eab074235d552b647c5606e062\", \"2f17eb49279b4c49ae603198eb0950db0b2c5bd2f32ba8695c838c501c85c6e0\", \"2f7292a73f772499336f727e4fc8c4c06afdd97897337510463ca82c21893068\", \"3002432dca98302bee87cff7af73fce29cb999093d4383b33c586b9eb2545035\", \"30441de7fbfbf994f0c221107dbfab0c6d9a77532fb23fe24990c09151b17811\", \"306ca36fc450c34560daed2b5808a02d22e96d9f4d7098e6010e78943ca39d8e\", \"32953b7e21b14654c8654da21d2a0d8a807825c4e0c0d122fd8e55adffc07733\", \"32ab15bdbdaa8b55bcfd1af9f6946c09a2b280b60c509c922df2dbf8d3d23769\", \"32b73a4edfbe535a6430aec8dd7f595cbd3e7ec61f0058815b6ac8f0274742a1\", \"332d2d24f146b10fb7948a7aaaa78c9626152d2ff4a55c68aa90efcf42ab7b62\", \"3362b6e112496be290438fcaee34df49a0962aeaaf616ee5e4389ced27bfab51\", \"33c13df4c8b16150deec2519baaac73848a081d8d9d3d30dc6d4e09108769d19\", \"353eb838ebd19c5df593b9f678706bdcd3cf4a202c14ab2d134fff1bcb5d2a2c\", \"3631bb44b4a11359468ed8ba84d826e8f73163dcdbc103ca1ab601d32fbaaee8\", \"37434cb220c21e202e0f093f181e5ef84384ffdd3f270f712b75694ca560608e\", \"37c6d3ba31b14a2db860e0e2af4860e52bdbcc2be5681dc79b1b91b64423f13d\", \"392ad04c94e7db2f8bdfab2cdcc090aafabb9329d81f4e0bd2d8d4a805901d23\", \"39b7a953b7c78dccdbb906b3ee3e7fe92f2ee7c16ff759d4bbcc37063ddef2b0\", \"3a6841d66e5bcc38cbdb4dd9b3e48868c265863b870d149ae7142a6e0e0b3b1d\", \"3aae47d5da95aeba1676cdc85e8f92ce59bd43a83afea11e99a2fb1f4dfcb10b\", \"3af3a6b6375d92dcca807f923419be4e6901ffed878c7b3dcf40e90822fb15dd\", \"3b24a8bcf94b811803e7154d06cd9ddf8966449a5230cc70d0bea89c4b462ef6\", \"3bedf040f5dc497f0d316741947f580abb54a78a126cc31ee3b81fe0dadc3d06\", \"3c06695ef287fddd9b969f80e321c3179adbffdfab8f1d00a00e07295eca7771\", \"3eaa4a5b900f8196ebb343cd1ead21fa384653dd2f85c3b61c77a7878f03dc79\", \"3ee7bffab79b8c95908a65d32e086b840b9faf9ba4967796990a48f37466b5fd\", \"426ea772de918c9cc333204bd9616a6d8d56cc4a070c6850a8f36478237a3bce\", \"43160ed62740b0ab71bc40ececc6c8c1ea3c146651e8a91302cdff1b1d7d10fa\", \"43737f75a3793fb71ce1c1c8880baed0dc4ccb0d8394bbd7dd25e30a087cfafb\", \"441901771c5eef457dd670657e1137efd538e177240b7a54db8bdb8b7eb36a7f\", \"45a7e41e3c2fd72afe000cbb5f10be00ecdc1055d6ed705e4d61c31aa2ccc601\", \"460f2086538d0c4a759b54365ec5a263447e39959e4e5a11e7a234b851437933\", \"4611850a2140569da9a5c0011ab11b7caf40e5ba05e8cbb5bd499d7f0cfc4ab1\", \"493056923975be9b1da935901c61f1dba297f37d1ed820e42ad2a3a36174fec7\", \"49e698974df89dee35c3c85c85317bebab065faf7b47aac0ad36e2a1ebc24440\", \"4ab2020d0f4f42ce562356a5bab499a6b6668c93a947660a3825c471e9191ce1\", \"4afae3e02f075e01bc895a98be42a712e83b0f699d3cc8e3e0b5640b65065e62\", \"4b1c2c875c1cbebdaabd470e8dff4f9902d6035fb2d111a37c6eb61f75053c33\", \"4b7fb8fd9f18f9581cd780b23768281b970b2374e0801ed309583b727072b64b\", \"4c72aefd42cc438eea17675d3354ca4f9f696b531541ea631409e5aa9a9f8bf7\", \"4ef83c5635167b8f5a765861be240459ddfb4e2fd8707e4e9e5e47bc30cc93c0\", \"511d8a44bc8d409a91d1766a23957e644c3b6968cbe27a5b3762d58c3f948abe\", \"515774370522147f9ad92192eb2f677da899b685b13c320bf35b8c4919597305\", \"51754b5fe5c40536078e00bdc91b9c64990c9fc28f92389e145dca2498aebcce\", \"52636f12398c656a9f800ae26e57f9cdbba4fd4ffa6d7f25c0a37e1215070609\", \"54c7964c596b038750521f99900e912db74f4172fd6d6e633a6bd4624050847e\", \"584d862039d600fe46a23716c03c64d8611a78b337233dff4e0fc6377b9263df\", \"590ed0ade3d2a629246d430c0b68767a686804e9cf7ca48211b5a09281f56c0a\", \"59b64bc4aa0ba59b096e6b52642b65e3abe25af4602c4f97b546beccdc467787\", \"5a842dda3cf18ddf896ca4d8e637b8f1459047cfd44a513aa2228e5e3efd43d3\", \"5b142b5149d4322181a1ae9fadbdb41c78ecdceea46e19baa7bdf0e824212602\", \"5ba852c8956b341042eb5f0e78ceb0b69573e49f2aeb1242cbb0abecb9528b75\", \"5be12e5d8cd75a5930e6e87b4f67bc6ed4f2824d015f93555ca2d288b8e0db9a\", \"5c394b7d88f69717cb79979cb71ae78a3311ba3b6613cc6a6cdcca8bd4d3bd03\", \"5cdf858af18fdb3cec274c49e89ae606207080e893df57deb423812e5d2a4a8f\", \"5d51221420289bd5177b35a3e961b6a5f7f41cbf3b2b5fb773f94b088ae01466\", \"5d82b5803b3254691537b4825cd68a354c48151d4e89ed7139b4df6f09c5a56d\", \"5dfe8eb7f4d5e472b56ff873f30eb7d0848c08ae40b604beb19087d1790a05b9\", \"5e1fc822999060348a6f9d475caa8be33bcbb0d097a5d9241e386d22d586fceb\", \"5e3c484f7baaf2f6b06275b67dd29b2a0b331f149523c75f219711ec4d98cb06\", \"5f29bcfdde68207924b46e77ceaa8163086bb9697e6634f00fb96b0acf0be2c8\", \"5f4edb69c1ea2484f6cc929761dc84a504cd7e2da144b6fd3dbe9ba8639d9ceb\", \"60c7057d8a4285d5c67b9b513cae1c5e6c35045c32ca3a08bbf6d27396312a49\", \"6130b2dbdb7b0963c8d56274216d8758dee42c6b2c2f8a3cef4841547d5435f7\", \"61d7ab1a9d0eaca9a7e7f7d8f7e4aeb91a570e69be05e46b6470ea379167fe28\", \"6362b87b1124a02ae56646c385b17582f7b5c0859d2ffd49f91074f56a4586b1\", \"658726878e21c97d2f60f415149169dc8a70c07b63cdf1ca33534f7ccd39bd00\", \"691e8c5c7fd9ce5baf78e594d4de174840fa73953f455b19b63e8b8b4cbdb1dc\", \"697985f3845457109f9d9b58f8d88f43e4901c877c706c46618ab6203b3be5b6\", \"69fe837aebceda2b958fa2d95e0c8ce64599cde0629690653923a9224ba00989\", \"6b76bdc70471d6950cbc3c66df8981f2537cfbd2a33b0eb7627804897b485158\", \"6dacc1f7e6649622efe348dbe59c4c2ddb2b205bfda1dc552e4fea9eea2f1bb0\", \"6f0a0cdf755b08308f82faa5744ae7ae8a723590a720716b697c045542859266\", \"6f1af5ab15d43e5010e58ffd76336ef2066f7b0c0ba6026ed77571733855cd21\", \"7045d33c6526cefb943216369bd3cf1e762a88af76c158b5362c67edc07da93e\", \"709454e5312535c76f46b23d7499b40234e5cb7edb8c9bdf57944078c54499ef\", \"711eacc87cfcbe1907c4843dd58edd81ea71b8ebab7435179150f8d6c882604a\", \"71ae7b0c146ef99163ee715ba6d5425022e2c5ad845978d500368ada1d892433\", \"72a3c51e9ad8d8646fae4594c7d12187966a8a23d83ff5e7c40f17b2217a219f\", \"7305634a9d3bd5d152c2354ad008cf853e80d982a08ca0f3a5d02dff05ffe782\", \"730b8f98be0a830dcd8b7871619b4dc685a52baa2c260d8eb753a6fae09a24fb\", \"7402068a7f923b7546a83b81ba91a0dbdd090ac5b11cd6b22e0c71fa25951c24\", \"75d85e53b5be5d179b993a5261fe9ba9bf0d55c8be191cac9c33fc0f060ef4b0\", \"76c1539546d3c0b2c714e8b00ac6a0893b4d398e301a74abd96c8a6172009a86\", \"787fceaf7992425c446f1bd6ce8082f73d95583935c9db957caff57e943e194b\", \"789603868208cc7e4eac3a5b0257b0c622dfb96bdd16626221196ea1bb2649a1\", \"78bbabe91de1d0f923afb15479220b666b4834b86a6c6adf6633d53043ca7c65\", \"793ba8d172b789f6b6f770d136043f106a17fdb37367c7ce89db0cd9c2731c82\", \"79a7a9d5d495224d4662426b7de7983e773e2aed2df1ecfec214075d1bb16719\", \"7a27954d58bfa35291abfa63b169d70409942db6b6f854bd643be4e352c520e6\", \"7bfe8c68ef91ac8dfa02013c7aeee81a71283c264f6a88e130980a8b9fe6239e\", \"7ce780de9bbecd4cad15f2a3539e9cf243e576eebf398f3891ef57bf89d0e5df\", \"7dd9515d28a76e0c5af7e2fd38e4d2aaffa3db5730975172ca481531229b6309\", \"7e6a0eb5236092a0e6855b6c75c47c413830143d375653733aba24c5eda6267c\", \"8016c427d9ee17d942c291d6dd90bc4fd6aa1dc7af17d69edea0e179ed450e97\", \"8042bdb1605c11cbb9a3186d109e3a3e3b5af17820436213a8ed604f169df702\", \"8153fe5bcce7e058247fa5cbe7150de55c12176c75c2d1ac0eb671e19283d1cf\", \"81a1b43b15d8b63a6589cc1d4a2712fc0bb5fcb5c8db10334da3c6c1d83f854e\", \"820ce2c336f2290400d271068f999e64578385764f78120621047eca0b709b86\", \"83199c834d4ec1d845025cfc05367d8f1dd3a04f6ce2cbc98429f29f6be95fa8\", \"83a3e5fe4f000d0cb22b4711946134d4f3390f31691ef86f27f3ba5cf570aeff\", \"843b8aef1de4f7c0498197359fe003dc12c285e8386ec76f858c45d2999e9893\", \"867d5a8ea26b2b464a19f6355aa2c84c0d9a2f365ccd1445ed9a2245064f0455\", \"86addc30389a04debb31645a8309c03ef15c0261ce534e183950fa3b1bf76315\", \"87a83fd9a6e3d0470f161ef848b4377cd75438a5a7521a73371d8276c404b05a\", \"8878778a3182be756e5f8ac170cbc7b901da83ccb95b7ba9b8f19abf91c6edc9\", \"89499bbab648577e922ab7e45cbe74f7a96f35f5cdd66eae397ca2772435861b\", \"8a550791c87e3163d3329d4032debcb3bbf5dc4d6103ba577b564681289aeb8e\", \"8b738bf2b0f501e0ad39e5fe8d9f2ef04a5314bacf2007bbd55c63b893676a58\", \"8c4eba0e465bb789be851aeed06b377117475aed0de2fe791623f1a02f191904\", \"8f60b3f1566304f0cb7415879fdb201dd381a1a9ddfc4e7462734f60053e0a42\", \"9068de0905bbaa8bbbb3a49d321aab90ec0e741f82e57093a04ddc6d9f8256dc\", \"933e43144f8c95bf293056c09565c6c5717ed0f06b9d88fc3c97cc0598fde1f3\", \"944c4a927314fa3a61b3cc67bf1c32ae817b2d7a3bed3da16f17eb6812a0912b\", \"945ece3d7e910f1eb0cfb383450385ac57a8c96734ac31b8d2a26b4db514d8c3\", \"95c52536a6cef94bf9cb6ed94352e86dd69f0ff955245695fb9fae78fca506ff\", \"968331709dcab3c2bb5159d3f80a0b85622712ec5732e53df45ed9c4002b07b3\", \"985dcdf60800d67af460706683eb00add03ab4a14b16ccb039125f674ebb4ab1\", \"988dfdcac6a8a6f9aff4c629dccc63a136e8e1671a0bae38178e1f04218e8123\", \"98d1a53787b5ee7d47abaad5039563a121afc152c7acc772e0d45cf5974c8ec1\", \"9a544ffa9830b9c9c504f2379e79d1325a7c8d3a472b6f5c8d5597f66b4f3556\", \"9b53fa4b136ac41d748042d5a759f3306bb289d5ee21172d94f810a78b98fcd2\", \"9c04c72613a8ba804b833fad62273d426914ac9a1434be8814322d53899f23c1\", \"9ca5c72f04bb1d86611dd194bdfeaed82464928102fe1a797cb0b916be5fb5c0\", \"9f7050e01813149524f8065d77954911819e923adb1b19f608a2507532a33a23\", \"9f79b8a6a2ee59c0a017b1d3977d3606d1fe893c0bcd64257ecbea696fcff3d2\", \"a221adf80286d7ea82f9ec0b22fbd80d0a65b9f286f21ae6d11dc7f82342fec9\", \"a39e88132ffa5c0e23c656bbab0a092d7edfda923040fc1b8ec025f6b9a7f509\", \"a439937ffba2fb64163110378955cf8115c55ef3485f531465a8832e2d89b0e7\", \"a4efc360c31579f5e9116a29b9c94519ec82766ebf98321cf5e63ca2e015653c\", \"a58e8e02465cfea7b1b4437948c24f5f2e4e6190d0484e42c3f34b333c6ac13a\", \"a5c1c7a1eb6fc785d86b3b1745d3786114d25556f9e99ca60c047b3f4b641f7c\", \"a5db0784f1e4a5f093eb58fcd7133ebdf379d0c2feb041d9ae04a02af5d8f37c\", \"a6602a239d62a3ab097bcf98b066f0e9926b84b1c618e93287b5c6fbc3b214a1\", \"a6e0e9a6a481336f8fdbbe01837a0692b1938ec21eceb304a8cc76c2e10f3b26\", \"a727b866883542ec7e613833cd53dca26c81e6f6a6512646f373693e38151eac\", \"a764cfde23ba628d106a4de7bcc39f2e349ce99c2cffba2198ba027e7a83671d\", \"a7c2a49e8d8a6d4e194855b5bae0dc03e9f22b502dc66d44b029b7d754252839\", \"a96bc6cddb9b790e88b26b3e549b95e4f6d5110857ecb4c7a41f45b421e13c13\", \"abfb378776fa8db68e5e8a4587dacbc37126c58f4852ce89f19a432ee30f4558\", \"ad759ac53bb46a5271910596c4cc384084ce1af56ec693f789a20db1f39c7a31\", \"ad96e8d0e936853fd1a391f6c5a50236dc623855ec347497ddf7683dca4cd3b5\", \"adabdd127e1eb05d799e48580bedd3d0db14167a67a9cb7a55760a342eb3e0e9\", \"ae3abb53e14c55ba328c71123182b3f3f43ae1da3dc3a33adb9ffecdbce2e5f1\", \"aef9922879ff80b7a42f112b580ead2e63881daf0cb114dd25442a7afc4dddbd\", \"af52608f595c77a9e25278375738c4ef448bb539fcad5d1ff00f3e28e9fb3ec3\", \"b00a157fd65c74d98e00c7f3a2c963fc3c45e37d2fb50489e697eeb9c72abeb0\", \"b10364b94eaee7360cc176a6aeb58b3c4e8c3335e3cdd2df2542eef1d89c734e\", \"b2a248b38d64edb39e04f59a7307735013d34c8056df5bdec012fb8fa74cad26\", \"b512a5ad2b33ab1b74e21ccebda05cb80469590934f2c634986abf2503137ca0\", \"b5517f8c15daa37ddd0cc90497f01e2a14eb3b3c730beb87ad6df7eac8110b4d\", \"b784739fd36101dfedf98bc85b0340cea008a2e8577ec5672cae3d7bfac97acd\", \"bacd251aecaed03974a8967d64e5bfd531027ef999143e387d2711de233cb50a\", \"bb8056a12085354f4a8d6a50dfa3ae7244d79436c953169d98229c7a7be39f49\", \"bbe06ab7b553f803a5008cca6a89e5435ca0b867c5b2dbd475e1815065e8852b\", \"bc8119e0dd642404b902bb2c4978d0d66fb30c535fcf5b5cb8cfc81b771b5846\", \"be93b39a60b64da3995560d2613c8984aabdb29d984aec443549993434899412\", \"beff471a827566ed2960e978ded2f5e792af16d9d9eef705b81ac1448cf009c1\", \"c0e14c41b198cc444da334dda223f1461ad3fdf9725045037a1b403d184a702e\", \"c10f67dccc1cc8109644e9c75f06bfb0041f27e349c8b20ef21505c78dbf6015\", \"c2303c2d115b0d02a4f6600966ee4129e0fce985c5c9c0b2dbcb20cc8b671dc9\", \"c282aa610c729bed6cb8fc2b215463396bc829d9c2a58c413beade91897471fe\", \"c325e249789fd4104eb85f59740965b32aef42c4fe8874dc0fe9265bedc72228\", \"c370749e3b611f84ee88671129f3032ea4a2a7e5484efd2a11ba00654a7fe0ba\", \"c3d1bcc0ab7cc82d28442ee46e39463ffa14c329baaeec539515c654454d00d0\", \"c45be68861a61b4745c51fd095c33b915acce79a74940263f524b72caabea940\", \"c4723e7ce0f2de8d02abd2fa8923288e3d30e5fec869a7adc7428923c7734f33\", \"c47a062a74b11a8ccf4663e76a7ec43c78f7731d503408fac7c02454d5b96e0a\", \"c670eab18a2ec206a829869a11e2df8c4e9806b93241e8ba281961846eacb538\", \"c809a44248f0b8bcbce6ac41a92181646bef6cc07eb0b95e5be443339c9f3afd\", \"c89a66bd519f8f1ece2c050afe711a4b7d8d78c07a61ef3a13973a6c9a95bdf6\", \"c9117115c404c673f261c72af31daab9436579743cea4d8cdc8d7a4019e0f8a2\", \"c99b38ad5d76ffef9fbebd2978082a7f1bac42aab87895578b0f6c065c4812b8\", \"c9e806ca00172c14abad739160f250427bf6c6f52ef59f41a365973d7b63799f\", \"caa45fb342118e4116ed23d1f0e2c90650345cd52666534fddfc3d5167837e29\", \"cbf8136f4c9d695fe25f109ba80e628418632444f07c2f056cd2c7d91b38bc10\", \"cd0d0484cb8a22befdf47f879a08c58d9b0e1819e31e7ad12a9e56b81a444791\", \"cdf74c9aca42a99aed674c630166912dc7fa1e0784df8c1fe752a6d6b69ed350\", \"d372a8d28fcdc3b9a41ca023c63a680523763ce200791916766e358c1cbe562a\", \"d399c431a96d38f96a4096751a3541b4125c93100f8ea6682629489ec5270572\", \"d3de711ce0a6a05905ae757f77c561a44ec59586a4a57f1914fdf0a6b9f848b1\", \"d47ab98d248cb9166e71adcd4f8f7c37eba18084e962be4178483eae1279ecb6\", \"d8bbddee971ff7c981c8571e5574e9c1d6ef67906d313cfe568e68d2c5e72445\", \"d9618f4384cd9275d6e8175407cc419c79d07a2cdd8712079c2ef070d22ab048\", \"d999513a121d2455ad011978c9660a312588c5e5a2811669877f824bf1a16c1d\", \"dcbd866db32313f298fde3a46147b583dbf3d448be1ddeefd4f639077b935607\", \"dd1601e843b9b6a390bbeb3d7fe0cfd6539e8ad3507001fbb5d5c42b7ad04fa8\", \"ddbcd948e2aa24edb1fdf7cb4c2ec3edbf1a4768a58a1531e1c5314e4ba55d7d\", \"dffdfc9e22ef53c9883a4b84260faa951051a189ef510919f721b8b81ebb054a\", \"e0039591da9eb93ab685960c017774145679d558ed0c24c3841727b7e9cc97b2\", \"e05dd3bc53653914e96f87304ea8fb6cc2bd8d0ea95ab1d58509e1c7a973b63e\", \"e16510dfb7be07f2d9dfc7dc153a969013a3c2062cbcce54468a763c3da898d6\", \"e28093defef840c25cf47bbfac57c9013b006c8ff1ed690aeeb5b4a977e05824\", \"e2ff691d68390d88d6d6c6d3299af0bb81f7a41e9fd36e4789b2e3d1a981d16e\", \"e32e9dfe202250bf43bfb9a5db64c09afd207a8a2e046ea65b021c01702c8531\", \"e378296dfb31feb2bcc2ab5b41e5a7909ab76dfc1259b811b5771c415942cf6d\", \"e7a8537771375b0585afba6117d86ea18cc0475116c04c877f6b2ac04a762eef\", \"e8b1aa1c87344c18443ad2900b207e74bcdfc5feaacc1ee0b92bae722af329c6\", \"e8c457b57f23689cd35ade54d5a72174bc295ea109df4a008a4cdb35dd4a3747\", \"e9119182859967f164f3c01b9cc8809861bbd253404c653c9829ff011897b8a1\", \"e91361115163c2d710496e1fa18cc9eebf20dcc4d06a1c090a83b05fab4c2bde\", \"e9bf87537ecf618ccd7d811cdd97706f7d99c35914abba11339a542fbf5d3e7f\", \"e9ed71d51cd4152340a5be47113360f2f85ad467d54b3f4200d1d30f571e891a\", \"eaecebbba53f823ce6c475bfe6941e101e4bd6b53ff72872d3c0a9cd714502d5\", \"ec5c2bd29db94e89e5bdb2730159ee0bd6632fabe17e56cfb6c12186ad624a25\", \"ec6bf57702907251fd7317be0f25364b29b8c2fa337fec0e24392835a413ea09\", \"ec7cf2ab1c70b78ecad01cce7d1c3fa014720780d3dcd8bc405e6ab10bfbad10\", \"ed1d8ea90c4752fb408855daee4a9fa8f90afc2944c444238cd70d973982a3f0\", \"ed49fc4715e7fa6bd6c741a7d0d8884945b4d2dfb08556affae5be558e596ee3\", \"eeee41f911986d2db24812572fe292c5ed0bacb081a2902ac07841486e010a67\", \"f2df57f70744f73cf179553229e9c12502a47c52553cb2a793cff58725319ee6\", \"f2e837424cacf36a6f02adb7329ed8f4a8f0a973aa2dc4cde1f01dd74c9243aa\", \"f471de63e6bda16f480eba6467ec5c827bc35dfabbe6b75c708b93864317d766\", \"f66ed939854dc32ced5d696e46a48711473bcac83954ab46cf4cb3bcccb07120\", \"f721033fa4bca4d178f9a3a0911a525b23815a20aba3f21fcce538463413ab46\", \"f758d9a99d1a20ebc49c805e72850d1965e7ba6f900a950a53d667e8364b06a8\", \"f7de5a06e0875f76ec33cc7ed7d28193344682f6b624ece9cbcc31f15cf76593\", \"f860232f3c17e451910a3128ea09ecbe2df0419ff53cebd639ac96588a7be72f\", \"f95ddf4cffd18a2c81ee73bd70b194696b05b244b1c3a646b002585fb5d4fa05\", \"f9cdbc770504958974652efc1d616c013ca992990ecb047815d7bd9eb69aab77\", \"fa646d472fde89340433fac18f34b31d448d0c3307dcf27255ba4cbfce929095\", \"faea32276ecd0db773e3e86d4546e32b1e7a76294e67b5660b1219fc30e1ca92\", \"fb7d81f81bcb3c5487430fcb9f805b71849f6541c493534bd8b5ce9dc19bf406\", \"fbb5a5bbfec2c3845c6f5f4cbe16229e9e63486dd85dd5f1b433666270d13eab\", \"fc9ff99b2ce24c862bca1039f30294ef907cbdc0a7f4fbab3a07f623092df4e2\", \"fd386bab201c0e6b48eb0ea18f7499f8a6f88d704f9925b34ebd70fc36b4e3f0\", \"fe662fcbb11305376291bd94498e7345edb254575e9d5492b2c3d816c8d2bd6d\", \"febccfa732cd7a1ba30c15db14abb8977e51b3651a63663793e848f4d3860171\", \"ffb308ad5790d19e02521625cc6e5b71d4ddf9891f0b0a5b0b24cc79558884dc\"]",
            "receiver": "K00P",
            "registered_cells": 12,
            "registered_roles": 120,
            "required_cells": 12,
            "subset": "U",
            "valid_roles": 120,
            "value": 0.671978223372559
          }
        ],
        "primary_U_common_valid_differences": [
          {
            "comparison": "self-K11-K00",
            "defined_cells": 12,
            "distinct_query_contents": 18,
            "distinct_query_visits": 288,
            "incomplete_cells_make_global_NA": true,
            "metric": "overlap_plus_soft",
            "query_content_keys": "[\"https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching\", \"https://en.wikipedia.org/wiki/Computer_network\", \"https://en.wikipedia.org/wiki/Domain_Name_System\", \"https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol\", \"https://github.com/RakuLomis/TrafficTracer\", \"https://github.com/numpy/numpy\", \"https://github.com/pallets/flask\", \"https://www.bing.com/search?q=beginner+guitar+chords\", \"https://www.bing.com/search?q=indoor+plant+care\", \"https://www.bing.com/search?q=network+traffic+analysis\", \"https://www.youtube.com/results?search_query=astronomy+documentary\", \"https://www.youtube.com/results?search_query=bicycle+maintenance\", \"https://www.youtube.com/results?search_query=bread+baking\", \"youtube_video:R6MlUcmOul8\", \"youtube_video:aircAruvnKk\", \"youtube_video:aqz-KE-bpKQ\"]",
            "query_visit_keys": "[\"01ceab4c5783ba135d98ce429b137a015a224ed7020c0bd2aac67687fa717883\", \"0218db68cb50cbadd52e943b3a9bbdfda5fe1bb5c04ea61f4ddaee7790ab08c9\", \"02cb1aed0552f0489f98e3c034c7d4d3f77aad2f12516350b033401291856de9\", \"034b1ee007143c0933d70bb05dbbd48d8c4ba33966e2d6d1d8b98de3985231b9\", \"03e48f50073a691e57a8bca4d6204ff11003cf8daba604347723ce4161d15a5b\", \"03fdbe6b2cb5688fb69e96fa69c0f8003988c7fcd7ba0ca348cf1cf10aada81d\", \"04f6218e09fd4953a2a792846d431027ce994c4b2505002b8e90bba01f974d2d\", \"077170cd95f7dcc8c9b51c1b5f0c87817e9474be613e917c178334a74ca65a2b\", \"089baaae46e23f1ff4774e2265447cce3e7a4ad08f6442a28eb5c60349898ccb\", \"094dbfe0d05648bc8744f3b33f0d98bbe3cfe6672e7457e5ec019c2b9ff88351\", \"097824151132eace7b3579e9b6cd98f6c187621658288bb9e6e33b5e29fec966\", \"09e3715b11aa044c3f8610bbc3de66735330ca5081e005a435c2477a09948edb\", \"0a020076f207e8a4052c2d33b21e3ef4398e5d89ee05712f28c592fd51e6f178\", \"0a602de92783dc9b9d08c22db2f1ad723992a2e4ef0ce03cced43b6956bdecfd\", \"0b6bd7cd8e114d64384333b7c7093af3b7b2df880a0d95afc74c26bc75c5cd7a\", \"0cafd0d377600dc90f3261dcd839a56637dacd438322ea5275814b82c0199de6\", \"0e1e2eca50e9ac747fa94a81106095470660e5798e743b17e1b446d1b41f764b\", \"0e530b9ff3304a3e9b81d99e679424c896723477018a504d06fb64ac251519a4\", \"0e6ad5541cb9fecfb5ce6041a865447a485db707b658504bf259688f62b85e06\", \"0eb44ed797ac04ab27595239f0fabeb8547c36a600fce25a3f7563c7d2453518\", \"0f2021b871de8704c9942d095ba7a93d3095ac3fc430b98844c633d03311835a\", \"10086ed689855734f58cc031cc278e33019188fd8ad2a9e98e21b9aa77442b63\", \"101921dcdbfd5e96b24c01052659272b06f18b55430ef510ded00599c2cd19a0\", \"108ac73eff564974494260086b45ca217bb579dc68c6aadc028cfa2a449dc092\", \"11b83a9973221fd1e2d948f3904821f040c46c208a0212e8e4caabb43ff84fbf\", \"12604728e03ee53d34fe2cfd228521bfb2439dabb8cc56dafa207010a41c6314\", \"1325bc420827cf0959124d13ca1af08dfb793dff7a76f5b55e36f3d243abad64\", \"1394e024aade3927a36161e2c1e2f3c14f9f492588602e0438e8cd10003752c3\", \"14f8a5aba501eba0842d5d98da622700322fc51e0dade1f5e83391370cf4da1c\", \"1634019731575933d2567b238994137402dd8a362f3631960b328691c0dcf286\", \"166c37c8983cbd70511eaad6ec9b3ee169708320998dc5f25106f5154b3a495c\", \"172d3a47664101436803c38a3b5b740aad4e0622d48a332470c65e56912ca706\", \"17456aa6698e1f2804d74039521aa1b4aadaa0b2d4a925d9bf371f8b39b1fd96\", \"184b7e5e500921dcbba3787b654ca9d2e115e2e0d1837d3705e19c12c346503f\", \"19b2577becd1f68d8d1d5557aeca0d38e1dde2f85928541d352de4be7beea6af\", \"1b9c6371a19deb0ffaacadd6bfa556eef68d357b2a7b524ceb46c6a8f1ad46bd\", \"1bf5de3abc16199efd9572379cd6d8e2b5807a61c56162f34a7514efd9b53f31\", \"1c123979e7186c5cfa19b2bc7aaca6d0bf42269ee0816e087d052ebf2f91a669\", \"1e7b90270e34f6e735884d1f22c90aa66083f24fc4ba7575762c935199b9c71b\", \"1eb0cabe10713af70a38b971b9825cbdd11d8cb2764661ffffae7f7920cc1aa4\", \"1f460f2f39c814983d8ea22c856c2c4de4cf8b14e7826d9378b7b1697f7dadb5\", \"2159f4abc6adc66604363606709b3a42765cabf7e2dd436c809e61823f1d7313\", \"2170553211c2b58cd8d8eb2ac913ce20caf215bcc0e988457bd7c92dfb098cf4\", \"217ea5b666abed4a15073ae4fb796d4e89e3a9ad3aba004f5376d4ba0aebc8d0\", \"2293b122f1981a8eed7ad0cb719c484b9b665eee507d39682cc270c0291250f7\", \"22fbc434e6f0515626132f9cd25f484526d31ea1de7b085d91b238d1a83ee60e\", \"2318a3c9d359abd3b1ceb36174e9ca4bbb673b536cafffaf315d46d99d834a0c\", \"2415fc3671895e4cf3cee65385729865e0558d7fa71159f119338fbf85f39461\", \"24741bab4b168eda5c4f4a41255f3ac2ca0e00f0a7a58864ed22d4d722cee978\", \"24b83b01e4773737bb4513ec9910d3881450af3c8b8fabdf75a234d649af36c9\", \"259115fcf879654711a29d47808f49d009cdaba153c3e57e7e7db351bd318ced\", \"26e28e44c399400e22dbc81d37a83c4a39f119dd3789adda0d65b3bfff925e39\", \"2789390ae9eb61b5796ccb87e79a9ec9be22965e959f37773e28a64d9f9a1bb0\", \"28b95c53e8c444954b4317c16f219ea5aecdfd966962b181b544682a77cb7736\", \"29b4079669d146fa9db8264a0e36d2aa3a12793dd26456cc30c4c78b15feca9f\", \"29df93c487d06321a2afb866d9aeba3e20d9d0ff6b07961b5d96906c3bec2b1e\", \"2a8cd89925653cf6db22fb75dd26b5dff0d1ba038ce826ac2c566aee9034dd96\", \"2b735241e908e9f706725812867cb271759979b20c7bcd09bc6ea5881b99a6ac\", \"2c8dde7866c6934c6c1862a8b00bbfba7470aef7a1493f5b461d3b63c490f72d\", \"2c9036115a714edfe3b62b6678f170363f7c63eab074235d552b647c5606e062\", \"2f17eb49279b4c49ae603198eb0950db0b2c5bd2f32ba8695c838c501c85c6e0\", \"2f7292a73f772499336f727e4fc8c4c06afdd97897337510463ca82c21893068\", \"3002432dca98302bee87cff7af73fce29cb999093d4383b33c586b9eb2545035\", \"30441de7fbfbf994f0c221107dbfab0c6d9a77532fb23fe24990c09151b17811\", \"306ca36fc450c34560daed2b5808a02d22e96d9f4d7098e6010e78943ca39d8e\", \"32953b7e21b14654c8654da21d2a0d8a807825c4e0c0d122fd8e55adffc07733\", \"32ab15bdbdaa8b55bcfd1af9f6946c09a2b280b60c509c922df2dbf8d3d23769\", \"32b73a4edfbe535a6430aec8dd7f595cbd3e7ec61f0058815b6ac8f0274742a1\", \"332d2d24f146b10fb7948a7aaaa78c9626152d2ff4a55c68aa90efcf42ab7b62\", \"3362b6e112496be290438fcaee34df49a0962aeaaf616ee5e4389ced27bfab51\", \"33c13df4c8b16150deec2519baaac73848a081d8d9d3d30dc6d4e09108769d19\", \"353eb838ebd19c5df593b9f678706bdcd3cf4a202c14ab2d134fff1bcb5d2a2c\", \"3631bb44b4a11359468ed8ba84d826e8f73163dcdbc103ca1ab601d32fbaaee8\", \"37434cb220c21e202e0f093f181e5ef84384ffdd3f270f712b75694ca560608e\", \"37c6d3ba31b14a2db860e0e2af4860e52bdbcc2be5681dc79b1b91b64423f13d\", \"392ad04c94e7db2f8bdfab2cdcc090aafabb9329d81f4e0bd2d8d4a805901d23\", \"39b7a953b7c78dccdbb906b3ee3e7fe92f2ee7c16ff759d4bbcc37063ddef2b0\", \"3a6841d66e5bcc38cbdb4dd9b3e48868c265863b870d149ae7142a6e0e0b3b1d\", \"3aae47d5da95aeba1676cdc85e8f92ce59bd43a83afea11e99a2fb1f4dfcb10b\", \"3af3a6b6375d92dcca807f923419be4e6901ffed878c7b3dcf40e90822fb15dd\", \"3b24a8bcf94b811803e7154d06cd9ddf8966449a5230cc70d0bea89c4b462ef6\", \"3bedf040f5dc497f0d316741947f580abb54a78a126cc31ee3b81fe0dadc3d06\", \"3c06695ef287fddd9b969f80e321c3179adbffdfab8f1d00a00e07295eca7771\", \"3eaa4a5b900f8196ebb343cd1ead21fa384653dd2f85c3b61c77a7878f03dc79\", \"3ee7bffab79b8c95908a65d32e086b840b9faf9ba4967796990a48f37466b5fd\", \"426ea772de918c9cc333204bd9616a6d8d56cc4a070c6850a8f36478237a3bce\", \"43160ed62740b0ab71bc40ececc6c8c1ea3c146651e8a91302cdff1b1d7d10fa\", \"43737f75a3793fb71ce1c1c8880baed0dc4ccb0d8394bbd7dd25e30a087cfafb\", \"441901771c5eef457dd670657e1137efd538e177240b7a54db8bdb8b7eb36a7f\", \"45a7e41e3c2fd72afe000cbb5f10be00ecdc1055d6ed705e4d61c31aa2ccc601\", \"460f2086538d0c4a759b54365ec5a263447e39959e4e5a11e7a234b851437933\", \"4611850a2140569da9a5c0011ab11b7caf40e5ba05e8cbb5bd499d7f0cfc4ab1\", \"493056923975be9b1da935901c61f1dba297f37d1ed820e42ad2a3a36174fec7\", \"49e698974df89dee35c3c85c85317bebab065faf7b47aac0ad36e2a1ebc24440\", \"4ab2020d0f4f42ce562356a5bab499a6b6668c93a947660a3825c471e9191ce1\", \"4afae3e02f075e01bc895a98be42a712e83b0f699d3cc8e3e0b5640b65065e62\", \"4b1c2c875c1cbebdaabd470e8dff4f9902d6035fb2d111a37c6eb61f75053c33\", \"4b7fb8fd9f18f9581cd780b23768281b970b2374e0801ed309583b727072b64b\", \"4c72aefd42cc438eea17675d3354ca4f9f696b531541ea631409e5aa9a9f8bf7\", \"4ef83c5635167b8f5a765861be240459ddfb4e2fd8707e4e9e5e47bc30cc93c0\", \"511d8a44bc8d409a91d1766a23957e644c3b6968cbe27a5b3762d58c3f948abe\", \"515774370522147f9ad92192eb2f677da899b685b13c320bf35b8c4919597305\", \"51754b5fe5c40536078e00bdc91b9c64990c9fc28f92389e145dca2498aebcce\", \"52636f12398c656a9f800ae26e57f9cdbba4fd4ffa6d7f25c0a37e1215070609\", \"54c7964c596b038750521f99900e912db74f4172fd6d6e633a6bd4624050847e\", \"584d862039d600fe46a23716c03c64d8611a78b337233dff4e0fc6377b9263df\", \"590ed0ade3d2a629246d430c0b68767a686804e9cf7ca48211b5a09281f56c0a\", \"59b64bc4aa0ba59b096e6b52642b65e3abe25af4602c4f97b546beccdc467787\", \"5a842dda3cf18ddf896ca4d8e637b8f1459047cfd44a513aa2228e5e3efd43d3\", \"5b142b5149d4322181a1ae9fadbdb41c78ecdceea46e19baa7bdf0e824212602\", \"5ba852c8956b341042eb5f0e78ceb0b69573e49f2aeb1242cbb0abecb9528b75\", \"5be12e5d8cd75a5930e6e87b4f67bc6ed4f2824d015f93555ca2d288b8e0db9a\", \"5c394b7d88f69717cb79979cb71ae78a3311ba3b6613cc6a6cdcca8bd4d3bd03\", \"5cdf858af18fdb3cec274c49e89ae606207080e893df57deb423812e5d2a4a8f\", \"5d51221420289bd5177b35a3e961b6a5f7f41cbf3b2b5fb773f94b088ae01466\", \"5d82b5803b3254691537b4825cd68a354c48151d4e89ed7139b4df6f09c5a56d\", \"5dfe8eb7f4d5e472b56ff873f30eb7d0848c08ae40b604beb19087d1790a05b9\", \"5e1fc822999060348a6f9d475caa8be33bcbb0d097a5d9241e386d22d586fceb\", \"5e3c484f7baaf2f6b06275b67dd29b2a0b331f149523c75f219711ec4d98cb06\", \"5f29bcfdde68207924b46e77ceaa8163086bb9697e6634f00fb96b0acf0be2c8\", \"5f4edb69c1ea2484f6cc929761dc84a504cd7e2da144b6fd3dbe9ba8639d9ceb\", \"60c7057d8a4285d5c67b9b513cae1c5e6c35045c32ca3a08bbf6d27396312a49\", \"6130b2dbdb7b0963c8d56274216d8758dee42c6b2c2f8a3cef4841547d5435f7\", \"61d7ab1a9d0eaca9a7e7f7d8f7e4aeb91a570e69be05e46b6470ea379167fe28\", \"6362b87b1124a02ae56646c385b17582f7b5c0859d2ffd49f91074f56a4586b1\", \"658726878e21c97d2f60f415149169dc8a70c07b63cdf1ca33534f7ccd39bd00\", \"691e8c5c7fd9ce5baf78e594d4de174840fa73953f455b19b63e8b8b4cbdb1dc\", \"697985f3845457109f9d9b58f8d88f43e4901c877c706c46618ab6203b3be5b6\", \"69fe837aebceda2b958fa2d95e0c8ce64599cde0629690653923a9224ba00989\", \"6b76bdc70471d6950cbc3c66df8981f2537cfbd2a33b0eb7627804897b485158\", \"6dacc1f7e6649622efe348dbe59c4c2ddb2b205bfda1dc552e4fea9eea2f1bb0\", \"6f0a0cdf755b08308f82faa5744ae7ae8a723590a720716b697c045542859266\", \"6f1af5ab15d43e5010e58ffd76336ef2066f7b0c0ba6026ed77571733855cd21\", \"7045d33c6526cefb943216369bd3cf1e762a88af76c158b5362c67edc07da93e\", \"709454e5312535c76f46b23d7499b40234e5cb7edb8c9bdf57944078c54499ef\", \"711eacc87cfcbe1907c4843dd58edd81ea71b8ebab7435179150f8d6c882604a\", \"71ae7b0c146ef99163ee715ba6d5425022e2c5ad845978d500368ada1d892433\", \"72a3c51e9ad8d8646fae4594c7d12187966a8a23d83ff5e7c40f17b2217a219f\", \"7305634a9d3bd5d152c2354ad008cf853e80d982a08ca0f3a5d02dff05ffe782\", \"730b8f98be0a830dcd8b7871619b4dc685a52baa2c260d8eb753a6fae09a24fb\", \"7402068a7f923b7546a83b81ba91a0dbdd090ac5b11cd6b22e0c71fa25951c24\", \"75d85e53b5be5d179b993a5261fe9ba9bf0d55c8be191cac9c33fc0f060ef4b0\", \"76c1539546d3c0b2c714e8b00ac6a0893b4d398e301a74abd96c8a6172009a86\", \"787fceaf7992425c446f1bd6ce8082f73d95583935c9db957caff57e943e194b\", \"789603868208cc7e4eac3a5b0257b0c622dfb96bdd16626221196ea1bb2649a1\", \"78bbabe91de1d0f923afb15479220b666b4834b86a6c6adf6633d53043ca7c65\", \"793ba8d172b789f6b6f770d136043f106a17fdb37367c7ce89db0cd9c2731c82\", \"79a7a9d5d495224d4662426b7de7983e773e2aed2df1ecfec214075d1bb16719\", \"7a27954d58bfa35291abfa63b169d70409942db6b6f854bd643be4e352c520e6\", \"7bfe8c68ef91ac8dfa02013c7aeee81a71283c264f6a88e130980a8b9fe6239e\", \"7ce780de9bbecd4cad15f2a3539e9cf243e576eebf398f3891ef57bf89d0e5df\", \"7dd9515d28a76e0c5af7e2fd38e4d2aaffa3db5730975172ca481531229b6309\", \"7e6a0eb5236092a0e6855b6c75c47c413830143d375653733aba24c5eda6267c\", \"8016c427d9ee17d942c291d6dd90bc4fd6aa1dc7af17d69edea0e179ed450e97\", \"8042bdb1605c11cbb9a3186d109e3a3e3b5af17820436213a8ed604f169df702\", \"8153fe5bcce7e058247fa5cbe7150de55c12176c75c2d1ac0eb671e19283d1cf\", \"81a1b43b15d8b63a6589cc1d4a2712fc0bb5fcb5c8db10334da3c6c1d83f854e\", \"820ce2c336f2290400d271068f999e64578385764f78120621047eca0b709b86\", \"83199c834d4ec1d845025cfc05367d8f1dd3a04f6ce2cbc98429f29f6be95fa8\", \"83a3e5fe4f000d0cb22b4711946134d4f3390f31691ef86f27f3ba5cf570aeff\", \"843b8aef1de4f7c0498197359fe003dc12c285e8386ec76f858c45d2999e9893\", \"867d5a8ea26b2b464a19f6355aa2c84c0d9a2f365ccd1445ed9a2245064f0455\", \"86addc30389a04debb31645a8309c03ef15c0261ce534e183950fa3b1bf76315\", \"87a83fd9a6e3d0470f161ef848b4377cd75438a5a7521a73371d8276c404b05a\", \"8878778a3182be756e5f8ac170cbc7b901da83ccb95b7ba9b8f19abf91c6edc9\", \"89499bbab648577e922ab7e45cbe74f7a96f35f5cdd66eae397ca2772435861b\", \"8a550791c87e3163d3329d4032debcb3bbf5dc4d6103ba577b564681289aeb8e\", \"8b738bf2b0f501e0ad39e5fe8d9f2ef04a5314bacf2007bbd55c63b893676a58\", \"8c4eba0e465bb789be851aeed06b377117475aed0de2fe791623f1a02f191904\", \"8f60b3f1566304f0cb7415879fdb201dd381a1a9ddfc4e7462734f60053e0a42\", \"9068de0905bbaa8bbbb3a49d321aab90ec0e741f82e57093a04ddc6d9f8256dc\", \"933e43144f8c95bf293056c09565c6c5717ed0f06b9d88fc3c97cc0598fde1f3\", \"944c4a927314fa3a61b3cc67bf1c32ae817b2d7a3bed3da16f17eb6812a0912b\", \"945ece3d7e910f1eb0cfb383450385ac57a8c96734ac31b8d2a26b4db514d8c3\", \"95c52536a6cef94bf9cb6ed94352e86dd69f0ff955245695fb9fae78fca506ff\", \"968331709dcab3c2bb5159d3f80a0b85622712ec5732e53df45ed9c4002b07b3\", \"985dcdf60800d67af460706683eb00add03ab4a14b16ccb039125f674ebb4ab1\", \"988dfdcac6a8a6f9aff4c629dccc63a136e8e1671a0bae38178e1f04218e8123\", \"98d1a53787b5ee7d47abaad5039563a121afc152c7acc772e0d45cf5974c8ec1\", \"9a544ffa9830b9c9c504f2379e79d1325a7c8d3a472b6f5c8d5597f66b4f3556\", \"9b53fa4b136ac41d748042d5a759f3306bb289d5ee21172d94f810a78b98fcd2\", \"9c04c72613a8ba804b833fad62273d426914ac9a1434be8814322d53899f23c1\", \"9ca5c72f04bb1d86611dd194bdfeaed82464928102fe1a797cb0b916be5fb5c0\", \"9f7050e01813149524f8065d77954911819e923adb1b19f608a2507532a33a23\", \"9f79b8a6a2ee59c0a017b1d3977d3606d1fe893c0bcd64257ecbea696fcff3d2\", \"a221adf80286d7ea82f9ec0b22fbd80d0a65b9f286f21ae6d11dc7f82342fec9\", \"a39e88132ffa5c0e23c656bbab0a092d7edfda923040fc1b8ec025f6b9a7f509\", \"a439937ffba2fb64163110378955cf8115c55ef3485f531465a8832e2d89b0e7\", \"a4efc360c31579f5e9116a29b9c94519ec82766ebf98321cf5e63ca2e015653c\", \"a58e8e02465cfea7b1b4437948c24f5f2e4e6190d0484e42c3f34b333c6ac13a\", \"a5c1c7a1eb6fc785d86b3b1745d3786114d25556f9e99ca60c047b3f4b641f7c\", \"a5db0784f1e4a5f093eb58fcd7133ebdf379d0c2feb041d9ae04a02af5d8f37c\", \"a6602a239d62a3ab097bcf98b066f0e9926b84b1c618e93287b5c6fbc3b214a1\", \"a6e0e9a6a481336f8fdbbe01837a0692b1938ec21eceb304a8cc76c2e10f3b26\", \"a727b866883542ec7e613833cd53dca26c81e6f6a6512646f373693e38151eac\", \"a764cfde23ba628d106a4de7bcc39f2e349ce99c2cffba2198ba027e7a83671d\", \"a7c2a49e8d8a6d4e194855b5bae0dc03e9f22b502dc66d44b029b7d754252839\", \"a96bc6cddb9b790e88b26b3e549b95e4f6d5110857ecb4c7a41f45b421e13c13\", \"abfb378776fa8db68e5e8a4587dacbc37126c58f4852ce89f19a432ee30f4558\", \"ad759ac53bb46a5271910596c4cc384084ce1af56ec693f789a20db1f39c7a31\", \"ad96e8d0e936853fd1a391f6c5a50236dc623855ec347497ddf7683dca4cd3b5\", \"adabdd127e1eb05d799e48580bedd3d0db14167a67a9cb7a55760a342eb3e0e9\", \"ae3abb53e14c55ba328c71123182b3f3f43ae1da3dc3a33adb9ffecdbce2e5f1\", \"aef9922879ff80b7a42f112b580ead2e63881daf0cb114dd25442a7afc4dddbd\", \"af52608f595c77a9e25278375738c4ef448bb539fcad5d1ff00f3e28e9fb3ec3\", \"b00a157fd65c74d98e00c7f3a2c963fc3c45e37d2fb50489e697eeb9c72abeb0\", \"b10364b94eaee7360cc176a6aeb58b3c4e8c3335e3cdd2df2542eef1d89c734e\", \"b2a248b38d64edb39e04f59a7307735013d34c8056df5bdec012fb8fa74cad26\", \"b512a5ad2b33ab1b74e21ccebda05cb80469590934f2c634986abf2503137ca0\", \"b5517f8c15daa37ddd0cc90497f01e2a14eb3b3c730beb87ad6df7eac8110b4d\", \"b784739fd36101dfedf98bc85b0340cea008a2e8577ec5672cae3d7bfac97acd\", \"bacd251aecaed03974a8967d64e5bfd531027ef999143e387d2711de233cb50a\", \"bb8056a12085354f4a8d6a50dfa3ae7244d79436c953169d98229c7a7be39f49\", \"bbe06ab7b553f803a5008cca6a89e5435ca0b867c5b2dbd475e1815065e8852b\", \"bc8119e0dd642404b902bb2c4978d0d66fb30c535fcf5b5cb8cfc81b771b5846\", \"be93b39a60b64da3995560d2613c8984aabdb29d984aec443549993434899412\", \"beff471a827566ed2960e978ded2f5e792af16d9d9eef705b81ac1448cf009c1\", \"c0e14c41b198cc444da334dda223f1461ad3fdf9725045037a1b403d184a702e\", \"c10f67dccc1cc8109644e9c75f06bfb0041f27e349c8b20ef21505c78dbf6015\", \"c2303c2d115b0d02a4f6600966ee4129e0fce985c5c9c0b2dbcb20cc8b671dc9\", \"c282aa610c729bed6cb8fc2b215463396bc829d9c2a58c413beade91897471fe\", \"c325e249789fd4104eb85f59740965b32aef42c4fe8874dc0fe9265bedc72228\", \"c370749e3b611f84ee88671129f3032ea4a2a7e5484efd2a11ba00654a7fe0ba\", \"c3d1bcc0ab7cc82d28442ee46e39463ffa14c329baaeec539515c654454d00d0\", \"c45be68861a61b4745c51fd095c33b915acce79a74940263f524b72caabea940\", \"c4723e7ce0f2de8d02abd2fa8923288e3d30e5fec869a7adc7428923c7734f33\", \"c47a062a74b11a8ccf4663e76a7ec43c78f7731d503408fac7c02454d5b96e0a\", \"c670eab18a2ec206a829869a11e2df8c4e9806b93241e8ba281961846eacb538\", \"c809a44248f0b8bcbce6ac41a92181646bef6cc07eb0b95e5be443339c9f3afd\", \"c89a66bd519f8f1ece2c050afe711a4b7d8d78c07a61ef3a13973a6c9a95bdf6\", \"c9117115c404c673f261c72af31daab9436579743cea4d8cdc8d7a4019e0f8a2\", \"c99b38ad5d76ffef9fbebd2978082a7f1bac42aab87895578b0f6c065c4812b8\", \"c9e806ca00172c14abad739160f250427bf6c6f52ef59f41a365973d7b63799f\", \"caa45fb342118e4116ed23d1f0e2c90650345cd52666534fddfc3d5167837e29\", \"cbf8136f4c9d695fe25f109ba80e628418632444f07c2f056cd2c7d91b38bc10\", \"cd0d0484cb8a22befdf47f879a08c58d9b0e1819e31e7ad12a9e56b81a444791\", \"cdf74c9aca42a99aed674c630166912dc7fa1e0784df8c1fe752a6d6b69ed350\", \"d372a8d28fcdc3b9a41ca023c63a680523763ce200791916766e358c1cbe562a\", \"d399c431a96d38f96a4096751a3541b4125c93100f8ea6682629489ec5270572\", \"d3de711ce0a6a05905ae757f77c561a44ec59586a4a57f1914fdf0a6b9f848b1\", \"d47ab98d248cb9166e71adcd4f8f7c37eba18084e962be4178483eae1279ecb6\", \"d8bbddee971ff7c981c8571e5574e9c1d6ef67906d313cfe568e68d2c5e72445\", \"d9618f4384cd9275d6e8175407cc419c79d07a2cdd8712079c2ef070d22ab048\", \"d999513a121d2455ad011978c9660a312588c5e5a2811669877f824bf1a16c1d\", \"dcbd866db32313f298fde3a46147b583dbf3d448be1ddeefd4f639077b935607\", \"dd1601e843b9b6a390bbeb3d7fe0cfd6539e8ad3507001fbb5d5c42b7ad04fa8\", \"ddbcd948e2aa24edb1fdf7cb4c2ec3edbf1a4768a58a1531e1c5314e4ba55d7d\", \"dffdfc9e22ef53c9883a4b84260faa951051a189ef510919f721b8b81ebb054a\", \"e0039591da9eb93ab685960c017774145679d558ed0c24c3841727b7e9cc97b2\", \"e05dd3bc53653914e96f87304ea8fb6cc2bd8d0ea95ab1d58509e1c7a973b63e\", \"e16510dfb7be07f2d9dfc7dc153a969013a3c2062cbcce54468a763c3da898d6\", \"e28093defef840c25cf47bbfac57c9013b006c8ff1ed690aeeb5b4a977e05824\", \"e2ff691d68390d88d6d6c6d3299af0bb81f7a41e9fd36e4789b2e3d1a981d16e\", \"e32e9dfe202250bf43bfb9a5db64c09afd207a8a2e046ea65b021c01702c8531\", \"e378296dfb31feb2bcc2ab5b41e5a7909ab76dfc1259b811b5771c415942cf6d\", \"e7a8537771375b0585afba6117d86ea18cc0475116c04c877f6b2ac04a762eef\", \"e8b1aa1c87344c18443ad2900b207e74bcdfc5feaacc1ee0b92bae722af329c6\", \"e8c457b57f23689cd35ade54d5a72174bc295ea109df4a008a4cdb35dd4a3747\", \"e9119182859967f164f3c01b9cc8809861bbd253404c653c9829ff011897b8a1\", \"e91361115163c2d710496e1fa18cc9eebf20dcc4d06a1c090a83b05fab4c2bde\", \"e9bf87537ecf618ccd7d811cdd97706f7d99c35914abba11339a542fbf5d3e7f\", \"e9ed71d51cd4152340a5be47113360f2f85ad467d54b3f4200d1d30f571e891a\", \"eaecebbba53f823ce6c475bfe6941e101e4bd6b53ff72872d3c0a9cd714502d5\", \"ec5c2bd29db94e89e5bdb2730159ee0bd6632fabe17e56cfb6c12186ad624a25\", \"ec6bf57702907251fd7317be0f25364b29b8c2fa337fec0e24392835a413ea09\", \"ec7cf2ab1c70b78ecad01cce7d1c3fa014720780d3dcd8bc405e6ab10bfbad10\", \"ed1d8ea90c4752fb408855daee4a9fa8f90afc2944c444238cd70d973982a3f0\", \"ed49fc4715e7fa6bd6c741a7d0d8884945b4d2dfb08556affae5be558e596ee3\", \"eeee41f911986d2db24812572fe292c5ed0bacb081a2902ac07841486e010a67\", \"f2df57f70744f73cf179553229e9c12502a47c52553cb2a793cff58725319ee6\", \"f2e837424cacf36a6f02adb7329ed8f4a8f0a973aa2dc4cde1f01dd74c9243aa\", \"f471de63e6bda16f480eba6467ec5c827bc35dfabbe6b75c708b93864317d766\", \"f66ed939854dc32ced5d696e46a48711473bcac83954ab46cf4cb3bcccb07120\", \"f721033fa4bca4d178f9a3a0911a525b23815a20aba3f21fcce538463413ab46\", \"f758d9a99d1a20ebc49c805e72850d1965e7ba6f900a950a53d667e8364b06a8\", \"f7de5a06e0875f76ec33cc7ed7d28193344682f6b624ece9cbcc31f15cf76593\", \"f860232f3c17e451910a3128ea09ecbe2df0419ff53cebd639ac96588a7be72f\", \"f95ddf4cffd18a2c81ee73bd70b194696b05b244b1c3a646b002585fb5d4fa05\", \"f9cdbc770504958974652efc1d616c013ca992990ecb047815d7bd9eb69aab77\", \"fa646d472fde89340433fac18f34b31d448d0c3307dcf27255ba4cbfce929095\", \"faea32276ecd0db773e3e86d4546e32b1e7a76294e67b5660b1219fc30e1ca92\", \"fb7d81f81bcb3c5487430fcb9f805b71849f6541c493534bd8b5ce9dc19bf406\", \"fbb5a5bbfec2c3845c6f5f4cbe16229e9e63486dd85dd5f1b433666270d13eab\", \"fc9ff99b2ce24c862bca1039f30294ef907cbdc0a7f4fbab3a07f623092df4e2\", \"fd386bab201c0e6b48eb0ea18f7499f8a6f88d704f9925b34ebd70fc36b4e3f0\", \"fe662fcbb11305376291bd94498e7345edb254575e9d5492b2c3d816c8d2bd6d\", \"febccfa732cd7a1ba30c15db14abb8977e51b3651a63663793e848f4d3860171\", \"ffb308ad5790d19e02521625cc6e5b71d4ddf9891f0b0a5b0b24cc79558884dc\"]",
            "registered_cells": 12,
            "registered_roles": 120,
            "required_cells": 12,
            "subset": "U",
            "valid_roles": 120,
            "value": -0.011423868549109298
          },
          {
            "comparison": "self-K11-PERM",
            "defined_cells": 12,
            "distinct_query_contents": 18,
            "distinct_query_visits": 288,
            "incomplete_cells_make_global_NA": true,
            "metric": "overlap_plus_soft",
            "query_content_keys": "[\"https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching\", \"https://en.wikipedia.org/wiki/Computer_network\", \"https://en.wikipedia.org/wiki/Domain_Name_System\", \"https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol\", \"https://github.com/RakuLomis/TrafficTracer\", \"https://github.com/numpy/numpy\", \"https://github.com/pallets/flask\", \"https://www.bing.com/search?q=beginner+guitar+chords\", \"https://www.bing.com/search?q=indoor+plant+care\", \"https://www.bing.com/search?q=network+traffic+analysis\", \"https://www.youtube.com/results?search_query=astronomy+documentary\", \"https://www.youtube.com/results?search_query=bicycle+maintenance\", \"https://www.youtube.com/results?search_query=bread+baking\", \"youtube_video:R6MlUcmOul8\", \"youtube_video:aircAruvnKk\", \"youtube_video:aqz-KE-bpKQ\"]",
            "query_visit_keys": "[\"01ceab4c5783ba135d98ce429b137a015a224ed7020c0bd2aac67687fa717883\", \"0218db68cb50cbadd52e943b3a9bbdfda5fe1bb5c04ea61f4ddaee7790ab08c9\", \"02cb1aed0552f0489f98e3c034c7d4d3f77aad2f12516350b033401291856de9\", \"034b1ee007143c0933d70bb05dbbd48d8c4ba33966e2d6d1d8b98de3985231b9\", \"03e48f50073a691e57a8bca4d6204ff11003cf8daba604347723ce4161d15a5b\", \"03fdbe6b2cb5688fb69e96fa69c0f8003988c7fcd7ba0ca348cf1cf10aada81d\", \"04f6218e09fd4953a2a792846d431027ce994c4b2505002b8e90bba01f974d2d\", \"077170cd95f7dcc8c9b51c1b5f0c87817e9474be613e917c178334a74ca65a2b\", \"089baaae46e23f1ff4774e2265447cce3e7a4ad08f6442a28eb5c60349898ccb\", \"094dbfe0d05648bc8744f3b33f0d98bbe3cfe6672e7457e5ec019c2b9ff88351\", \"097824151132eace7b3579e9b6cd98f6c187621658288bb9e6e33b5e29fec966\", \"09e3715b11aa044c3f8610bbc3de66735330ca5081e005a435c2477a09948edb\", \"0a020076f207e8a4052c2d33b21e3ef4398e5d89ee05712f28c592fd51e6f178\", \"0a602de92783dc9b9d08c22db2f1ad723992a2e4ef0ce03cced43b6956bdecfd\", \"0b6bd7cd8e114d64384333b7c7093af3b7b2df880a0d95afc74c26bc75c5cd7a\", \"0cafd0d377600dc90f3261dcd839a56637dacd438322ea5275814b82c0199de6\", \"0e1e2eca50e9ac747fa94a81106095470660e5798e743b17e1b446d1b41f764b\", \"0e530b9ff3304a3e9b81d99e679424c896723477018a504d06fb64ac251519a4\", \"0e6ad5541cb9fecfb5ce6041a865447a485db707b658504bf259688f62b85e06\", \"0eb44ed797ac04ab27595239f0fabeb8547c36a600fce25a3f7563c7d2453518\", \"0f2021b871de8704c9942d095ba7a93d3095ac3fc430b98844c633d03311835a\", \"10086ed689855734f58cc031cc278e33019188fd8ad2a9e98e21b9aa77442b63\", \"101921dcdbfd5e96b24c01052659272b06f18b55430ef510ded00599c2cd19a0\", \"108ac73eff564974494260086b45ca217bb579dc68c6aadc028cfa2a449dc092\", \"11b83a9973221fd1e2d948f3904821f040c46c208a0212e8e4caabb43ff84fbf\", \"12604728e03ee53d34fe2cfd228521bfb2439dabb8cc56dafa207010a41c6314\", \"1325bc420827cf0959124d13ca1af08dfb793dff7a76f5b55e36f3d243abad64\", \"1394e024aade3927a36161e2c1e2f3c14f9f492588602e0438e8cd10003752c3\", \"14f8a5aba501eba0842d5d98da622700322fc51e0dade1f5e83391370cf4da1c\", \"1634019731575933d2567b238994137402dd8a362f3631960b328691c0dcf286\", \"166c37c8983cbd70511eaad6ec9b3ee169708320998dc5f25106f5154b3a495c\", \"172d3a47664101436803c38a3b5b740aad4e0622d48a332470c65e56912ca706\", \"17456aa6698e1f2804d74039521aa1b4aadaa0b2d4a925d9bf371f8b39b1fd96\", \"184b7e5e500921dcbba3787b654ca9d2e115e2e0d1837d3705e19c12c346503f\", \"19b2577becd1f68d8d1d5557aeca0d38e1dde2f85928541d352de4be7beea6af\", \"1b9c6371a19deb0ffaacadd6bfa556eef68d357b2a7b524ceb46c6a8f1ad46bd\", \"1bf5de3abc16199efd9572379cd6d8e2b5807a61c56162f34a7514efd9b53f31\", \"1c123979e7186c5cfa19b2bc7aaca6d0bf42269ee0816e087d052ebf2f91a669\", \"1e7b90270e34f6e735884d1f22c90aa66083f24fc4ba7575762c935199b9c71b\", \"1eb0cabe10713af70a38b971b9825cbdd11d8cb2764661ffffae7f7920cc1aa4\", \"1f460f2f39c814983d8ea22c856c2c4de4cf8b14e7826d9378b7b1697f7dadb5\", \"2159f4abc6adc66604363606709b3a42765cabf7e2dd436c809e61823f1d7313\", \"2170553211c2b58cd8d8eb2ac913ce20caf215bcc0e988457bd7c92dfb098cf4\", \"217ea5b666abed4a15073ae4fb796d4e89e3a9ad3aba004f5376d4ba0aebc8d0\", \"2293b122f1981a8eed7ad0cb719c484b9b665eee507d39682cc270c0291250f7\", \"22fbc434e6f0515626132f9cd25f484526d31ea1de7b085d91b238d1a83ee60e\", \"2318a3c9d359abd3b1ceb36174e9ca4bbb673b536cafffaf315d46d99d834a0c\", \"2415fc3671895e4cf3cee65385729865e0558d7fa71159f119338fbf85f39461\", \"24741bab4b168eda5c4f4a41255f3ac2ca0e00f0a7a58864ed22d4d722cee978\", \"24b83b01e4773737bb4513ec9910d3881450af3c8b8fabdf75a234d649af36c9\", \"259115fcf879654711a29d47808f49d009cdaba153c3e57e7e7db351bd318ced\", \"26e28e44c399400e22dbc81d37a83c4a39f119dd3789adda0d65b3bfff925e39\", \"2789390ae9eb61b5796ccb87e79a9ec9be22965e959f37773e28a64d9f9a1bb0\", \"28b95c53e8c444954b4317c16f219ea5aecdfd966962b181b544682a77cb7736\", \"29b4079669d146fa9db8264a0e36d2aa3a12793dd26456cc30c4c78b15feca9f\", \"29df93c487d06321a2afb866d9aeba3e20d9d0ff6b07961b5d96906c3bec2b1e\", \"2a8cd89925653cf6db22fb75dd26b5dff0d1ba038ce826ac2c566aee9034dd96\", \"2b735241e908e9f706725812867cb271759979b20c7bcd09bc6ea5881b99a6ac\", \"2c8dde7866c6934c6c1862a8b00bbfba7470aef7a1493f5b461d3b63c490f72d\", \"2c9036115a714edfe3b62b6678f170363f7c63eab074235d552b647c5606e062\", \"2f17eb49279b4c49ae603198eb0950db0b2c5bd2f32ba8695c838c501c85c6e0\", \"2f7292a73f772499336f727e4fc8c4c06afdd97897337510463ca82c21893068\", \"3002432dca98302bee87cff7af73fce29cb999093d4383b33c586b9eb2545035\", \"30441de7fbfbf994f0c221107dbfab0c6d9a77532fb23fe24990c09151b17811\", \"306ca36fc450c34560daed2b5808a02d22e96d9f4d7098e6010e78943ca39d8e\", \"32953b7e21b14654c8654da21d2a0d8a807825c4e0c0d122fd8e55adffc07733\", \"32ab15bdbdaa8b55bcfd1af9f6946c09a2b280b60c509c922df2dbf8d3d23769\", \"32b73a4edfbe535a6430aec8dd7f595cbd3e7ec61f0058815b6ac8f0274742a1\", \"332d2d24f146b10fb7948a7aaaa78c9626152d2ff4a55c68aa90efcf42ab7b62\", \"3362b6e112496be290438fcaee34df49a0962aeaaf616ee5e4389ced27bfab51\", \"33c13df4c8b16150deec2519baaac73848a081d8d9d3d30dc6d4e09108769d19\", \"353eb838ebd19c5df593b9f678706bdcd3cf4a202c14ab2d134fff1bcb5d2a2c\", \"3631bb44b4a11359468ed8ba84d826e8f73163dcdbc103ca1ab601d32fbaaee8\", \"37434cb220c21e202e0f093f181e5ef84384ffdd3f270f712b75694ca560608e\", \"37c6d3ba31b14a2db860e0e2af4860e52bdbcc2be5681dc79b1b91b64423f13d\", \"392ad04c94e7db2f8bdfab2cdcc090aafabb9329d81f4e0bd2d8d4a805901d23\", \"39b7a953b7c78dccdbb906b3ee3e7fe92f2ee7c16ff759d4bbcc37063ddef2b0\", \"3a6841d66e5bcc38cbdb4dd9b3e48868c265863b870d149ae7142a6e0e0b3b1d\", \"3aae47d5da95aeba1676cdc85e8f92ce59bd43a83afea11e99a2fb1f4dfcb10b\", \"3af3a6b6375d92dcca807f923419be4e6901ffed878c7b3dcf40e90822fb15dd\", \"3b24a8bcf94b811803e7154d06cd9ddf8966449a5230cc70d0bea89c4b462ef6\", \"3bedf040f5dc497f0d316741947f580abb54a78a126cc31ee3b81fe0dadc3d06\", \"3c06695ef287fddd9b969f80e321c3179adbffdfab8f1d00a00e07295eca7771\", \"3eaa4a5b900f8196ebb343cd1ead21fa384653dd2f85c3b61c77a7878f03dc79\", \"3ee7bffab79b8c95908a65d32e086b840b9faf9ba4967796990a48f37466b5fd\", \"426ea772de918c9cc333204bd9616a6d8d56cc4a070c6850a8f36478237a3bce\", \"43160ed62740b0ab71bc40ececc6c8c1ea3c146651e8a91302cdff1b1d7d10fa\", \"43737f75a3793fb71ce1c1c8880baed0dc4ccb0d8394bbd7dd25e30a087cfafb\", \"441901771c5eef457dd670657e1137efd538e177240b7a54db8bdb8b7eb36a7f\", \"45a7e41e3c2fd72afe000cbb5f10be00ecdc1055d6ed705e4d61c31aa2ccc601\", \"460f2086538d0c4a759b54365ec5a263447e39959e4e5a11e7a234b851437933\", \"4611850a2140569da9a5c0011ab11b7caf40e5ba05e8cbb5bd499d7f0cfc4ab1\", \"493056923975be9b1da935901c61f1dba297f37d1ed820e42ad2a3a36174fec7\", \"49e698974df89dee35c3c85c85317bebab065faf7b47aac0ad36e2a1ebc24440\", \"4ab2020d0f4f42ce562356a5bab499a6b6668c93a947660a3825c471e9191ce1\", \"4afae3e02f075e01bc895a98be42a712e83b0f699d3cc8e3e0b5640b65065e62\", \"4b1c2c875c1cbebdaabd470e8dff4f9902d6035fb2d111a37c6eb61f75053c33\", \"4b7fb8fd9f18f9581cd780b23768281b970b2374e0801ed309583b727072b64b\", \"4c72aefd42cc438eea17675d3354ca4f9f696b531541ea631409e5aa9a9f8bf7\", \"4ef83c5635167b8f5a765861be240459ddfb4e2fd8707e4e9e5e47bc30cc93c0\", \"511d8a44bc8d409a91d1766a23957e644c3b6968cbe27a5b3762d58c3f948abe\", \"515774370522147f9ad92192eb2f677da899b685b13c320bf35b8c4919597305\", \"51754b5fe5c40536078e00bdc91b9c64990c9fc28f92389e145dca2498aebcce\", \"52636f12398c656a9f800ae26e57f9cdbba4fd4ffa6d7f25c0a37e1215070609\", \"54c7964c596b038750521f99900e912db74f4172fd6d6e633a6bd4624050847e\", \"584d862039d600fe46a23716c03c64d8611a78b337233dff4e0fc6377b9263df\", \"590ed0ade3d2a629246d430c0b68767a686804e9cf7ca48211b5a09281f56c0a\", \"59b64bc4aa0ba59b096e6b52642b65e3abe25af4602c4f97b546beccdc467787\", \"5a842dda3cf18ddf896ca4d8e637b8f1459047cfd44a513aa2228e5e3efd43d3\", \"5b142b5149d4322181a1ae9fadbdb41c78ecdceea46e19baa7bdf0e824212602\", \"5ba852c8956b341042eb5f0e78ceb0b69573e49f2aeb1242cbb0abecb9528b75\", \"5be12e5d8cd75a5930e6e87b4f67bc6ed4f2824d015f93555ca2d288b8e0db9a\", \"5c394b7d88f69717cb79979cb71ae78a3311ba3b6613cc6a6cdcca8bd4d3bd03\", \"5cdf858af18fdb3cec274c49e89ae606207080e893df57deb423812e5d2a4a8f\", \"5d51221420289bd5177b35a3e961b6a5f7f41cbf3b2b5fb773f94b088ae01466\", \"5d82b5803b3254691537b4825cd68a354c48151d4e89ed7139b4df6f09c5a56d\", \"5dfe8eb7f4d5e472b56ff873f30eb7d0848c08ae40b604beb19087d1790a05b9\", \"5e1fc822999060348a6f9d475caa8be33bcbb0d097a5d9241e386d22d586fceb\", \"5e3c484f7baaf2f6b06275b67dd29b2a0b331f149523c75f219711ec4d98cb06\", \"5f29bcfdde68207924b46e77ceaa8163086bb9697e6634f00fb96b0acf0be2c8\", \"5f4edb69c1ea2484f6cc929761dc84a504cd7e2da144b6fd3dbe9ba8639d9ceb\", \"60c7057d8a4285d5c67b9b513cae1c5e6c35045c32ca3a08bbf6d27396312a49\", \"6130b2dbdb7b0963c8d56274216d8758dee42c6b2c2f8a3cef4841547d5435f7\", \"61d7ab1a9d0eaca9a7e7f7d8f7e4aeb91a570e69be05e46b6470ea379167fe28\", \"6362b87b1124a02ae56646c385b17582f7b5c0859d2ffd49f91074f56a4586b1\", \"658726878e21c97d2f60f415149169dc8a70c07b63cdf1ca33534f7ccd39bd00\", \"691e8c5c7fd9ce5baf78e594d4de174840fa73953f455b19b63e8b8b4cbdb1dc\", \"697985f3845457109f9d9b58f8d88f43e4901c877c706c46618ab6203b3be5b6\", \"69fe837aebceda2b958fa2d95e0c8ce64599cde0629690653923a9224ba00989\", \"6b76bdc70471d6950cbc3c66df8981f2537cfbd2a33b0eb7627804897b485158\", \"6dacc1f7e6649622efe348dbe59c4c2ddb2b205bfda1dc552e4fea9eea2f1bb0\", \"6f0a0cdf755b08308f82faa5744ae7ae8a723590a720716b697c045542859266\", \"6f1af5ab15d43e5010e58ffd76336ef2066f7b0c0ba6026ed77571733855cd21\", \"7045d33c6526cefb943216369bd3cf1e762a88af76c158b5362c67edc07da93e\", \"709454e5312535c76f46b23d7499b40234e5cb7edb8c9bdf57944078c54499ef\", \"711eacc87cfcbe1907c4843dd58edd81ea71b8ebab7435179150f8d6c882604a\", \"71ae7b0c146ef99163ee715ba6d5425022e2c5ad845978d500368ada1d892433\", \"72a3c51e9ad8d8646fae4594c7d12187966a8a23d83ff5e7c40f17b2217a219f\", \"7305634a9d3bd5d152c2354ad008cf853e80d982a08ca0f3a5d02dff05ffe782\", \"730b8f98be0a830dcd8b7871619b4dc685a52baa2c260d8eb753a6fae09a24fb\", \"7402068a7f923b7546a83b81ba91a0dbdd090ac5b11cd6b22e0c71fa25951c24\", \"75d85e53b5be5d179b993a5261fe9ba9bf0d55c8be191cac9c33fc0f060ef4b0\", \"76c1539546d3c0b2c714e8b00ac6a0893b4d398e301a74abd96c8a6172009a86\", \"787fceaf7992425c446f1bd6ce8082f73d95583935c9db957caff57e943e194b\", \"789603868208cc7e4eac3a5b0257b0c622dfb96bdd16626221196ea1bb2649a1\", \"78bbabe91de1d0f923afb15479220b666b4834b86a6c6adf6633d53043ca7c65\", \"793ba8d172b789f6b6f770d136043f106a17fdb37367c7ce89db0cd9c2731c82\", \"79a7a9d5d495224d4662426b7de7983e773e2aed2df1ecfec214075d1bb16719\", \"7a27954d58bfa35291abfa63b169d70409942db6b6f854bd643be4e352c520e6\", \"7bfe8c68ef91ac8dfa02013c7aeee81a71283c264f6a88e130980a8b9fe6239e\", \"7ce780de9bbecd4cad15f2a3539e9cf243e576eebf398f3891ef57bf89d0e5df\", \"7dd9515d28a76e0c5af7e2fd38e4d2aaffa3db5730975172ca481531229b6309\", \"7e6a0eb5236092a0e6855b6c75c47c413830143d375653733aba24c5eda6267c\", \"8016c427d9ee17d942c291d6dd90bc4fd6aa1dc7af17d69edea0e179ed450e97\", \"8042bdb1605c11cbb9a3186d109e3a3e3b5af17820436213a8ed604f169df702\", \"8153fe5bcce7e058247fa5cbe7150de55c12176c75c2d1ac0eb671e19283d1cf\", \"81a1b43b15d8b63a6589cc1d4a2712fc0bb5fcb5c8db10334da3c6c1d83f854e\", \"820ce2c336f2290400d271068f999e64578385764f78120621047eca0b709b86\", \"83199c834d4ec1d845025cfc05367d8f1dd3a04f6ce2cbc98429f29f6be95fa8\", \"83a3e5fe4f000d0cb22b4711946134d4f3390f31691ef86f27f3ba5cf570aeff\", \"843b8aef1de4f7c0498197359fe003dc12c285e8386ec76f858c45d2999e9893\", \"867d5a8ea26b2b464a19f6355aa2c84c0d9a2f365ccd1445ed9a2245064f0455\", \"86addc30389a04debb31645a8309c03ef15c0261ce534e183950fa3b1bf76315\", \"87a83fd9a6e3d0470f161ef848b4377cd75438a5a7521a73371d8276c404b05a\", \"8878778a3182be756e5f8ac170cbc7b901da83ccb95b7ba9b8f19abf91c6edc9\", \"89499bbab648577e922ab7e45cbe74f7a96f35f5cdd66eae397ca2772435861b\", \"8a550791c87e3163d3329d4032debcb3bbf5dc4d6103ba577b564681289aeb8e\", \"8b738bf2b0f501e0ad39e5fe8d9f2ef04a5314bacf2007bbd55c63b893676a58\", \"8c4eba0e465bb789be851aeed06b377117475aed0de2fe791623f1a02f191904\", \"8f60b3f1566304f0cb7415879fdb201dd381a1a9ddfc4e7462734f60053e0a42\", \"9068de0905bbaa8bbbb3a49d321aab90ec0e741f82e57093a04ddc6d9f8256dc\", \"933e43144f8c95bf293056c09565c6c5717ed0f06b9d88fc3c97cc0598fde1f3\", \"944c4a927314fa3a61b3cc67bf1c32ae817b2d7a3bed3da16f17eb6812a0912b\", \"945ece3d7e910f1eb0cfb383450385ac57a8c96734ac31b8d2a26b4db514d8c3\", \"95c52536a6cef94bf9cb6ed94352e86dd69f0ff955245695fb9fae78fca506ff\", \"968331709dcab3c2bb5159d3f80a0b85622712ec5732e53df45ed9c4002b07b3\", \"985dcdf60800d67af460706683eb00add03ab4a14b16ccb039125f674ebb4ab1\", \"988dfdcac6a8a6f9aff4c629dccc63a136e8e1671a0bae38178e1f04218e8123\", \"98d1a53787b5ee7d47abaad5039563a121afc152c7acc772e0d45cf5974c8ec1\", \"9a544ffa9830b9c9c504f2379e79d1325a7c8d3a472b6f5c8d5597f66b4f3556\", \"9b53fa4b136ac41d748042d5a759f3306bb289d5ee21172d94f810a78b98fcd2\", \"9c04c72613a8ba804b833fad62273d426914ac9a1434be8814322d53899f23c1\", \"9ca5c72f04bb1d86611dd194bdfeaed82464928102fe1a797cb0b916be5fb5c0\", \"9f7050e01813149524f8065d77954911819e923adb1b19f608a2507532a33a23\", \"9f79b8a6a2ee59c0a017b1d3977d3606d1fe893c0bcd64257ecbea696fcff3d2\", \"a221adf80286d7ea82f9ec0b22fbd80d0a65b9f286f21ae6d11dc7f82342fec9\", \"a39e88132ffa5c0e23c656bbab0a092d7edfda923040fc1b8ec025f6b9a7f509\", \"a439937ffba2fb64163110378955cf8115c55ef3485f531465a8832e2d89b0e7\", \"a4efc360c31579f5e9116a29b9c94519ec82766ebf98321cf5e63ca2e015653c\", \"a58e8e02465cfea7b1b4437948c24f5f2e4e6190d0484e42c3f34b333c6ac13a\", \"a5c1c7a1eb6fc785d86b3b1745d3786114d25556f9e99ca60c047b3f4b641f7c\", \"a5db0784f1e4a5f093eb58fcd7133ebdf379d0c2feb041d9ae04a02af5d8f37c\", \"a6602a239d62a3ab097bcf98b066f0e9926b84b1c618e93287b5c6fbc3b214a1\", \"a6e0e9a6a481336f8fdbbe01837a0692b1938ec21eceb304a8cc76c2e10f3b26\", \"a727b866883542ec7e613833cd53dca26c81e6f6a6512646f373693e38151eac\", \"a764cfde23ba628d106a4de7bcc39f2e349ce99c2cffba2198ba027e7a83671d\", \"a7c2a49e8d8a6d4e194855b5bae0dc03e9f22b502dc66d44b029b7d754252839\", \"a96bc6cddb9b790e88b26b3e549b95e4f6d5110857ecb4c7a41f45b421e13c13\", \"abfb378776fa8db68e5e8a4587dacbc37126c58f4852ce89f19a432ee30f4558\", \"ad759ac53bb46a5271910596c4cc384084ce1af56ec693f789a20db1f39c7a31\", \"ad96e8d0e936853fd1a391f6c5a50236dc623855ec347497ddf7683dca4cd3b5\", \"adabdd127e1eb05d799e48580bedd3d0db14167a67a9cb7a55760a342eb3e0e9\", \"ae3abb53e14c55ba328c71123182b3f3f43ae1da3dc3a33adb9ffecdbce2e5f1\", \"aef9922879ff80b7a42f112b580ead2e63881daf0cb114dd25442a7afc4dddbd\", \"af52608f595c77a9e25278375738c4ef448bb539fcad5d1ff00f3e28e9fb3ec3\", \"b00a157fd65c74d98e00c7f3a2c963fc3c45e37d2fb50489e697eeb9c72abeb0\", \"b10364b94eaee7360cc176a6aeb58b3c4e8c3335e3cdd2df2542eef1d89c734e\", \"b2a248b38d64edb39e04f59a7307735013d34c8056df5bdec012fb8fa74cad26\", \"b512a5ad2b33ab1b74e21ccebda05cb80469590934f2c634986abf2503137ca0\", \"b5517f8c15daa37ddd0cc90497f01e2a14eb3b3c730beb87ad6df7eac8110b4d\", \"b784739fd36101dfedf98bc85b0340cea008a2e8577ec5672cae3d7bfac97acd\", \"bacd251aecaed03974a8967d64e5bfd531027ef999143e387d2711de233cb50a\", \"bb8056a12085354f4a8d6a50dfa3ae7244d79436c953169d98229c7a7be39f49\", \"bbe06ab7b553f803a5008cca6a89e5435ca0b867c5b2dbd475e1815065e8852b\", \"bc8119e0dd642404b902bb2c4978d0d66fb30c535fcf5b5cb8cfc81b771b5846\", \"be93b39a60b64da3995560d2613c8984aabdb29d984aec443549993434899412\", \"beff471a827566ed2960e978ded2f5e792af16d9d9eef705b81ac1448cf009c1\", \"c0e14c41b198cc444da334dda223f1461ad3fdf9725045037a1b403d184a702e\", \"c10f67dccc1cc8109644e9c75f06bfb0041f27e349c8b20ef21505c78dbf6015\", \"c2303c2d115b0d02a4f6600966ee4129e0fce985c5c9c0b2dbcb20cc8b671dc9\", \"c282aa610c729bed6cb8fc2b215463396bc829d9c2a58c413beade91897471fe\", \"c325e249789fd4104eb85f59740965b32aef42c4fe8874dc0fe9265bedc72228\", \"c370749e3b611f84ee88671129f3032ea4a2a7e5484efd2a11ba00654a7fe0ba\", \"c3d1bcc0ab7cc82d28442ee46e39463ffa14c329baaeec539515c654454d00d0\", \"c45be68861a61b4745c51fd095c33b915acce79a74940263f524b72caabea940\", \"c4723e7ce0f2de8d02abd2fa8923288e3d30e5fec869a7adc7428923c7734f33\", \"c47a062a74b11a8ccf4663e76a7ec43c78f7731d503408fac7c02454d5b96e0a\", \"c670eab18a2ec206a829869a11e2df8c4e9806b93241e8ba281961846eacb538\", \"c809a44248f0b8bcbce6ac41a92181646bef6cc07eb0b95e5be443339c9f3afd\", \"c89a66bd519f8f1ece2c050afe711a4b7d8d78c07a61ef3a13973a6c9a95bdf6\", \"c9117115c404c673f261c72af31daab9436579743cea4d8cdc8d7a4019e0f8a2\", \"c99b38ad5d76ffef9fbebd2978082a7f1bac42aab87895578b0f6c065c4812b8\", \"c9e806ca00172c14abad739160f250427bf6c6f52ef59f41a365973d7b63799f\", \"caa45fb342118e4116ed23d1f0e2c90650345cd52666534fddfc3d5167837e29\", \"cbf8136f4c9d695fe25f109ba80e628418632444f07c2f056cd2c7d91b38bc10\", \"cd0d0484cb8a22befdf47f879a08c58d9b0e1819e31e7ad12a9e56b81a444791\", \"cdf74c9aca42a99aed674c630166912dc7fa1e0784df8c1fe752a6d6b69ed350\", \"d372a8d28fcdc3b9a41ca023c63a680523763ce200791916766e358c1cbe562a\", \"d399c431a96d38f96a4096751a3541b4125c93100f8ea6682629489ec5270572\", \"d3de711ce0a6a05905ae757f77c561a44ec59586a4a57f1914fdf0a6b9f848b1\", \"d47ab98d248cb9166e71adcd4f8f7c37eba18084e962be4178483eae1279ecb6\", \"d8bbddee971ff7c981c8571e5574e9c1d6ef67906d313cfe568e68d2c5e72445\", \"d9618f4384cd9275d6e8175407cc419c79d07a2cdd8712079c2ef070d22ab048\", \"d999513a121d2455ad011978c9660a312588c5e5a2811669877f824bf1a16c1d\", \"dcbd866db32313f298fde3a46147b583dbf3d448be1ddeefd4f639077b935607\", \"dd1601e843b9b6a390bbeb3d7fe0cfd6539e8ad3507001fbb5d5c42b7ad04fa8\", \"ddbcd948e2aa24edb1fdf7cb4c2ec3edbf1a4768a58a1531e1c5314e4ba55d7d\", \"dffdfc9e22ef53c9883a4b84260faa951051a189ef510919f721b8b81ebb054a\", \"e0039591da9eb93ab685960c017774145679d558ed0c24c3841727b7e9cc97b2\", \"e05dd3bc53653914e96f87304ea8fb6cc2bd8d0ea95ab1d58509e1c7a973b63e\", \"e16510dfb7be07f2d9dfc7dc153a969013a3c2062cbcce54468a763c3da898d6\", \"e28093defef840c25cf47bbfac57c9013b006c8ff1ed690aeeb5b4a977e05824\", \"e2ff691d68390d88d6d6c6d3299af0bb81f7a41e9fd36e4789b2e3d1a981d16e\", \"e32e9dfe202250bf43bfb9a5db64c09afd207a8a2e046ea65b021c01702c8531\", \"e378296dfb31feb2bcc2ab5b41e5a7909ab76dfc1259b811b5771c415942cf6d\", \"e7a8537771375b0585afba6117d86ea18cc0475116c04c877f6b2ac04a762eef\", \"e8b1aa1c87344c18443ad2900b207e74bcdfc5feaacc1ee0b92bae722af329c6\", \"e8c457b57f23689cd35ade54d5a72174bc295ea109df4a008a4cdb35dd4a3747\", \"e9119182859967f164f3c01b9cc8809861bbd253404c653c9829ff011897b8a1\", \"e91361115163c2d710496e1fa18cc9eebf20dcc4d06a1c090a83b05fab4c2bde\", \"e9bf87537ecf618ccd7d811cdd97706f7d99c35914abba11339a542fbf5d3e7f\", \"e9ed71d51cd4152340a5be47113360f2f85ad467d54b3f4200d1d30f571e891a\", \"eaecebbba53f823ce6c475bfe6941e101e4bd6b53ff72872d3c0a9cd714502d5\", \"ec5c2bd29db94e89e5bdb2730159ee0bd6632fabe17e56cfb6c12186ad624a25\", \"ec6bf57702907251fd7317be0f25364b29b8c2fa337fec0e24392835a413ea09\", \"ec7cf2ab1c70b78ecad01cce7d1c3fa014720780d3dcd8bc405e6ab10bfbad10\", \"ed1d8ea90c4752fb408855daee4a9fa8f90afc2944c444238cd70d973982a3f0\", \"ed49fc4715e7fa6bd6c741a7d0d8884945b4d2dfb08556affae5be558e596ee3\", \"eeee41f911986d2db24812572fe292c5ed0bacb081a2902ac07841486e010a67\", \"f2df57f70744f73cf179553229e9c12502a47c52553cb2a793cff58725319ee6\", \"f2e837424cacf36a6f02adb7329ed8f4a8f0a973aa2dc4cde1f01dd74c9243aa\", \"f471de63e6bda16f480eba6467ec5c827bc35dfabbe6b75c708b93864317d766\", \"f66ed939854dc32ced5d696e46a48711473bcac83954ab46cf4cb3bcccb07120\", \"f721033fa4bca4d178f9a3a0911a525b23815a20aba3f21fcce538463413ab46\", \"f758d9a99d1a20ebc49c805e72850d1965e7ba6f900a950a53d667e8364b06a8\", \"f7de5a06e0875f76ec33cc7ed7d28193344682f6b624ece9cbcc31f15cf76593\", \"f860232f3c17e451910a3128ea09ecbe2df0419ff53cebd639ac96588a7be72f\", \"f95ddf4cffd18a2c81ee73bd70b194696b05b244b1c3a646b002585fb5d4fa05\", \"f9cdbc770504958974652efc1d616c013ca992990ecb047815d7bd9eb69aab77\", \"fa646d472fde89340433fac18f34b31d448d0c3307dcf27255ba4cbfce929095\", \"faea32276ecd0db773e3e86d4546e32b1e7a76294e67b5660b1219fc30e1ca92\", \"fb7d81f81bcb3c5487430fcb9f805b71849f6541c493534bd8b5ce9dc19bf406\", \"fbb5a5bbfec2c3845c6f5f4cbe16229e9e63486dd85dd5f1b433666270d13eab\", \"fc9ff99b2ce24c862bca1039f30294ef907cbdc0a7f4fbab3a07f623092df4e2\", \"fd386bab201c0e6b48eb0ea18f7499f8a6f88d704f9925b34ebd70fc36b4e3f0\", \"fe662fcbb11305376291bd94498e7345edb254575e9d5492b2c3d816c8d2bd6d\", \"febccfa732cd7a1ba30c15db14abb8977e51b3651a63663793e848f4d3860171\", \"ffb308ad5790d19e02521625cc6e5b71d4ddf9891f0b0a5b0b24cc79558884dc\"]",
            "registered_cells": 12,
            "registered_roles": 120,
            "required_cells": 12,
            "subset": "U",
            "valid_roles": 119,
            "value": -0.0047586813230843595
          },
          {
            "comparison": "common-K11-K00",
            "defined_cells": 12,
            "distinct_query_contents": 18,
            "distinct_query_visits": 288,
            "incomplete_cells_make_global_NA": true,
            "metric": "overlap_plus_soft",
            "query_content_keys": "[\"https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching\", \"https://en.wikipedia.org/wiki/Computer_network\", \"https://en.wikipedia.org/wiki/Domain_Name_System\", \"https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol\", \"https://github.com/RakuLomis/TrafficTracer\", \"https://github.com/numpy/numpy\", \"https://github.com/pallets/flask\", \"https://www.bing.com/search?q=beginner+guitar+chords\", \"https://www.bing.com/search?q=indoor+plant+care\", \"https://www.bing.com/search?q=network+traffic+analysis\", \"https://www.youtube.com/results?search_query=astronomy+documentary\", \"https://www.youtube.com/results?search_query=bicycle+maintenance\", \"https://www.youtube.com/results?search_query=bread+baking\", \"youtube_video:R6MlUcmOul8\", \"youtube_video:aircAruvnKk\", \"youtube_video:aqz-KE-bpKQ\"]",
            "query_visit_keys": "[\"01ceab4c5783ba135d98ce429b137a015a224ed7020c0bd2aac67687fa717883\", \"0218db68cb50cbadd52e943b3a9bbdfda5fe1bb5c04ea61f4ddaee7790ab08c9\", \"02cb1aed0552f0489f98e3c034c7d4d3f77aad2f12516350b033401291856de9\", \"034b1ee007143c0933d70bb05dbbd48d8c4ba33966e2d6d1d8b98de3985231b9\", \"03e48f50073a691e57a8bca4d6204ff11003cf8daba604347723ce4161d15a5b\", \"03fdbe6b2cb5688fb69e96fa69c0f8003988c7fcd7ba0ca348cf1cf10aada81d\", \"04f6218e09fd4953a2a792846d431027ce994c4b2505002b8e90bba01f974d2d\", \"077170cd95f7dcc8c9b51c1b5f0c87817e9474be613e917c178334a74ca65a2b\", \"089baaae46e23f1ff4774e2265447cce3e7a4ad08f6442a28eb5c60349898ccb\", \"094dbfe0d05648bc8744f3b33f0d98bbe3cfe6672e7457e5ec019c2b9ff88351\", \"097824151132eace7b3579e9b6cd98f6c187621658288bb9e6e33b5e29fec966\", \"09e3715b11aa044c3f8610bbc3de66735330ca5081e005a435c2477a09948edb\", \"0a020076f207e8a4052c2d33b21e3ef4398e5d89ee05712f28c592fd51e6f178\", \"0a602de92783dc9b9d08c22db2f1ad723992a2e4ef0ce03cced43b6956bdecfd\", \"0b6bd7cd8e114d64384333b7c7093af3b7b2df880a0d95afc74c26bc75c5cd7a\", \"0cafd0d377600dc90f3261dcd839a56637dacd438322ea5275814b82c0199de6\", \"0e1e2eca50e9ac747fa94a81106095470660e5798e743b17e1b446d1b41f764b\", \"0e530b9ff3304a3e9b81d99e679424c896723477018a504d06fb64ac251519a4\", \"0e6ad5541cb9fecfb5ce6041a865447a485db707b658504bf259688f62b85e06\", \"0eb44ed797ac04ab27595239f0fabeb8547c36a600fce25a3f7563c7d2453518\", \"0f2021b871de8704c9942d095ba7a93d3095ac3fc430b98844c633d03311835a\", \"10086ed689855734f58cc031cc278e33019188fd8ad2a9e98e21b9aa77442b63\", \"101921dcdbfd5e96b24c01052659272b06f18b55430ef510ded00599c2cd19a0\", \"108ac73eff564974494260086b45ca217bb579dc68c6aadc028cfa2a449dc092\", \"11b83a9973221fd1e2d948f3904821f040c46c208a0212e8e4caabb43ff84fbf\", \"12604728e03ee53d34fe2cfd228521bfb2439dabb8cc56dafa207010a41c6314\", \"1325bc420827cf0959124d13ca1af08dfb793dff7a76f5b55e36f3d243abad64\", \"1394e024aade3927a36161e2c1e2f3c14f9f492588602e0438e8cd10003752c3\", \"14f8a5aba501eba0842d5d98da622700322fc51e0dade1f5e83391370cf4da1c\", \"1634019731575933d2567b238994137402dd8a362f3631960b328691c0dcf286\", \"166c37c8983cbd70511eaad6ec9b3ee169708320998dc5f25106f5154b3a495c\", \"172d3a47664101436803c38a3b5b740aad4e0622d48a332470c65e56912ca706\", \"17456aa6698e1f2804d74039521aa1b4aadaa0b2d4a925d9bf371f8b39b1fd96\", \"184b7e5e500921dcbba3787b654ca9d2e115e2e0d1837d3705e19c12c346503f\", \"19b2577becd1f68d8d1d5557aeca0d38e1dde2f85928541d352de4be7beea6af\", \"1b9c6371a19deb0ffaacadd6bfa556eef68d357b2a7b524ceb46c6a8f1ad46bd\", \"1bf5de3abc16199efd9572379cd6d8e2b5807a61c56162f34a7514efd9b53f31\", \"1c123979e7186c5cfa19b2bc7aaca6d0bf42269ee0816e087d052ebf2f91a669\", \"1e7b90270e34f6e735884d1f22c90aa66083f24fc4ba7575762c935199b9c71b\", \"1eb0cabe10713af70a38b971b9825cbdd11d8cb2764661ffffae7f7920cc1aa4\", \"1f460f2f39c814983d8ea22c856c2c4de4cf8b14e7826d9378b7b1697f7dadb5\", \"2159f4abc6adc66604363606709b3a42765cabf7e2dd436c809e61823f1d7313\", \"2170553211c2b58cd8d8eb2ac913ce20caf215bcc0e988457bd7c92dfb098cf4\", \"217ea5b666abed4a15073ae4fb796d4e89e3a9ad3aba004f5376d4ba0aebc8d0\", \"2293b122f1981a8eed7ad0cb719c484b9b665eee507d39682cc270c0291250f7\", \"22fbc434e6f0515626132f9cd25f484526d31ea1de7b085d91b238d1a83ee60e\", \"2318a3c9d359abd3b1ceb36174e9ca4bbb673b536cafffaf315d46d99d834a0c\", \"2415fc3671895e4cf3cee65385729865e0558d7fa71159f119338fbf85f39461\", \"24741bab4b168eda5c4f4a41255f3ac2ca0e00f0a7a58864ed22d4d722cee978\", \"24b83b01e4773737bb4513ec9910d3881450af3c8b8fabdf75a234d649af36c9\", \"259115fcf879654711a29d47808f49d009cdaba153c3e57e7e7db351bd318ced\", \"26e28e44c399400e22dbc81d37a83c4a39f119dd3789adda0d65b3bfff925e39\", \"2789390ae9eb61b5796ccb87e79a9ec9be22965e959f37773e28a64d9f9a1bb0\", \"28b95c53e8c444954b4317c16f219ea5aecdfd966962b181b544682a77cb7736\", \"29b4079669d146fa9db8264a0e36d2aa3a12793dd26456cc30c4c78b15feca9f\", \"29df93c487d06321a2afb866d9aeba3e20d9d0ff6b07961b5d96906c3bec2b1e\", \"2a8cd89925653cf6db22fb75dd26b5dff0d1ba038ce826ac2c566aee9034dd96\", \"2b735241e908e9f706725812867cb271759979b20c7bcd09bc6ea5881b99a6ac\", \"2c8dde7866c6934c6c1862a8b00bbfba7470aef7a1493f5b461d3b63c490f72d\", \"2c9036115a714edfe3b62b6678f170363f7c63eab074235d552b647c5606e062\", \"2f17eb49279b4c49ae603198eb0950db0b2c5bd2f32ba8695c838c501c85c6e0\", \"2f7292a73f772499336f727e4fc8c4c06afdd97897337510463ca82c21893068\", \"3002432dca98302bee87cff7af73fce29cb999093d4383b33c586b9eb2545035\", \"30441de7fbfbf994f0c221107dbfab0c6d9a77532fb23fe24990c09151b17811\", \"306ca36fc450c34560daed2b5808a02d22e96d9f4d7098e6010e78943ca39d8e\", \"32953b7e21b14654c8654da21d2a0d8a807825c4e0c0d122fd8e55adffc07733\", \"32ab15bdbdaa8b55bcfd1af9f6946c09a2b280b60c509c922df2dbf8d3d23769\", \"32b73a4edfbe535a6430aec8dd7f595cbd3e7ec61f0058815b6ac8f0274742a1\", \"332d2d24f146b10fb7948a7aaaa78c9626152d2ff4a55c68aa90efcf42ab7b62\", \"3362b6e112496be290438fcaee34df49a0962aeaaf616ee5e4389ced27bfab51\", \"33c13df4c8b16150deec2519baaac73848a081d8d9d3d30dc6d4e09108769d19\", \"353eb838ebd19c5df593b9f678706bdcd3cf4a202c14ab2d134fff1bcb5d2a2c\", \"3631bb44b4a11359468ed8ba84d826e8f73163dcdbc103ca1ab601d32fbaaee8\", \"37434cb220c21e202e0f093f181e5ef84384ffdd3f270f712b75694ca560608e\", \"37c6d3ba31b14a2db860e0e2af4860e52bdbcc2be5681dc79b1b91b64423f13d\", \"392ad04c94e7db2f8bdfab2cdcc090aafabb9329d81f4e0bd2d8d4a805901d23\", \"39b7a953b7c78dccdbb906b3ee3e7fe92f2ee7c16ff759d4bbcc37063ddef2b0\", \"3a6841d66e5bcc38cbdb4dd9b3e48868c265863b870d149ae7142a6e0e0b3b1d\", \"3aae47d5da95aeba1676cdc85e8f92ce59bd43a83afea11e99a2fb1f4dfcb10b\", \"3af3a6b6375d92dcca807f923419be4e6901ffed878c7b3dcf40e90822fb15dd\", \"3b24a8bcf94b811803e7154d06cd9ddf8966449a5230cc70d0bea89c4b462ef6\", \"3bedf040f5dc497f0d316741947f580abb54a78a126cc31ee3b81fe0dadc3d06\", \"3c06695ef287fddd9b969f80e321c3179adbffdfab8f1d00a00e07295eca7771\", \"3eaa4a5b900f8196ebb343cd1ead21fa384653dd2f85c3b61c77a7878f03dc79\", \"3ee7bffab79b8c95908a65d32e086b840b9faf9ba4967796990a48f37466b5fd\", \"426ea772de918c9cc333204bd9616a6d8d56cc4a070c6850a8f36478237a3bce\", \"43160ed62740b0ab71bc40ececc6c8c1ea3c146651e8a91302cdff1b1d7d10fa\", \"43737f75a3793fb71ce1c1c8880baed0dc4ccb0d8394bbd7dd25e30a087cfafb\", \"441901771c5eef457dd670657e1137efd538e177240b7a54db8bdb8b7eb36a7f\", \"45a7e41e3c2fd72afe000cbb5f10be00ecdc1055d6ed705e4d61c31aa2ccc601\", \"460f2086538d0c4a759b54365ec5a263447e39959e4e5a11e7a234b851437933\", \"4611850a2140569da9a5c0011ab11b7caf40e5ba05e8cbb5bd499d7f0cfc4ab1\", \"493056923975be9b1da935901c61f1dba297f37d1ed820e42ad2a3a36174fec7\", \"49e698974df89dee35c3c85c85317bebab065faf7b47aac0ad36e2a1ebc24440\", \"4ab2020d0f4f42ce562356a5bab499a6b6668c93a947660a3825c471e9191ce1\", \"4afae3e02f075e01bc895a98be42a712e83b0f699d3cc8e3e0b5640b65065e62\", \"4b1c2c875c1cbebdaabd470e8dff4f9902d6035fb2d111a37c6eb61f75053c33\", \"4b7fb8fd9f18f9581cd780b23768281b970b2374e0801ed309583b727072b64b\", \"4c72aefd42cc438eea17675d3354ca4f9f696b531541ea631409e5aa9a9f8bf7\", \"4ef83c5635167b8f5a765861be240459ddfb4e2fd8707e4e9e5e47bc30cc93c0\", \"511d8a44bc8d409a91d1766a23957e644c3b6968cbe27a5b3762d58c3f948abe\", \"515774370522147f9ad92192eb2f677da899b685b13c320bf35b8c4919597305\", \"51754b5fe5c40536078e00bdc91b9c64990c9fc28f92389e145dca2498aebcce\", \"52636f12398c656a9f800ae26e57f9cdbba4fd4ffa6d7f25c0a37e1215070609\", \"54c7964c596b038750521f99900e912db74f4172fd6d6e633a6bd4624050847e\", \"584d862039d600fe46a23716c03c64d8611a78b337233dff4e0fc6377b9263df\", \"590ed0ade3d2a629246d430c0b68767a686804e9cf7ca48211b5a09281f56c0a\", \"59b64bc4aa0ba59b096e6b52642b65e3abe25af4602c4f97b546beccdc467787\", \"5a842dda3cf18ddf896ca4d8e637b8f1459047cfd44a513aa2228e5e3efd43d3\", \"5b142b5149d4322181a1ae9fadbdb41c78ecdceea46e19baa7bdf0e824212602\", \"5ba852c8956b341042eb5f0e78ceb0b69573e49f2aeb1242cbb0abecb9528b75\", \"5be12e5d8cd75a5930e6e87b4f67bc6ed4f2824d015f93555ca2d288b8e0db9a\", \"5c394b7d88f69717cb79979cb71ae78a3311ba3b6613cc6a6cdcca8bd4d3bd03\", \"5cdf858af18fdb3cec274c49e89ae606207080e893df57deb423812e5d2a4a8f\", \"5d51221420289bd5177b35a3e961b6a5f7f41cbf3b2b5fb773f94b088ae01466\", \"5d82b5803b3254691537b4825cd68a354c48151d4e89ed7139b4df6f09c5a56d\", \"5dfe8eb7f4d5e472b56ff873f30eb7d0848c08ae40b604beb19087d1790a05b9\", \"5e1fc822999060348a6f9d475caa8be33bcbb0d097a5d9241e386d22d586fceb\", \"5e3c484f7baaf2f6b06275b67dd29b2a0b331f149523c75f219711ec4d98cb06\", \"5f29bcfdde68207924b46e77ceaa8163086bb9697e6634f00fb96b0acf0be2c8\", \"5f4edb69c1ea2484f6cc929761dc84a504cd7e2da144b6fd3dbe9ba8639d9ceb\", \"60c7057d8a4285d5c67b9b513cae1c5e6c35045c32ca3a08bbf6d27396312a49\", \"6130b2dbdb7b0963c8d56274216d8758dee42c6b2c2f8a3cef4841547d5435f7\", \"61d7ab1a9d0eaca9a7e7f7d8f7e4aeb91a570e69be05e46b6470ea379167fe28\", \"6362b87b1124a02ae56646c385b17582f7b5c0859d2ffd49f91074f56a4586b1\", \"658726878e21c97d2f60f415149169dc8a70c07b63cdf1ca33534f7ccd39bd00\", \"691e8c5c7fd9ce5baf78e594d4de174840fa73953f455b19b63e8b8b4cbdb1dc\", \"697985f3845457109f9d9b58f8d88f43e4901c877c706c46618ab6203b3be5b6\", \"69fe837aebceda2b958fa2d95e0c8ce64599cde0629690653923a9224ba00989\", \"6b76bdc70471d6950cbc3c66df8981f2537cfbd2a33b0eb7627804897b485158\", \"6dacc1f7e6649622efe348dbe59c4c2ddb2b205bfda1dc552e4fea9eea2f1bb0\", \"6f0a0cdf755b08308f82faa5744ae7ae8a723590a720716b697c045542859266\", \"6f1af5ab15d43e5010e58ffd76336ef2066f7b0c0ba6026ed77571733855cd21\", \"7045d33c6526cefb943216369bd3cf1e762a88af76c158b5362c67edc07da93e\", \"709454e5312535c76f46b23d7499b40234e5cb7edb8c9bdf57944078c54499ef\", \"711eacc87cfcbe1907c4843dd58edd81ea71b8ebab7435179150f8d6c882604a\", \"71ae7b0c146ef99163ee715ba6d5425022e2c5ad845978d500368ada1d892433\", \"72a3c51e9ad8d8646fae4594c7d12187966a8a23d83ff5e7c40f17b2217a219f\", \"7305634a9d3bd5d152c2354ad008cf853e80d982a08ca0f3a5d02dff05ffe782\", \"730b8f98be0a830dcd8b7871619b4dc685a52baa2c260d8eb753a6fae09a24fb\", \"7402068a7f923b7546a83b81ba91a0dbdd090ac5b11cd6b22e0c71fa25951c24\", \"75d85e53b5be5d179b993a5261fe9ba9bf0d55c8be191cac9c33fc0f060ef4b0\", \"76c1539546d3c0b2c714e8b00ac6a0893b4d398e301a74abd96c8a6172009a86\", \"787fceaf7992425c446f1bd6ce8082f73d95583935c9db957caff57e943e194b\", \"789603868208cc7e4eac3a5b0257b0c622dfb96bdd16626221196ea1bb2649a1\", \"78bbabe91de1d0f923afb15479220b666b4834b86a6c6adf6633d53043ca7c65\", \"793ba8d172b789f6b6f770d136043f106a17fdb37367c7ce89db0cd9c2731c82\", \"79a7a9d5d495224d4662426b7de7983e773e2aed2df1ecfec214075d1bb16719\", \"7a27954d58bfa35291abfa63b169d70409942db6b6f854bd643be4e352c520e6\", \"7bfe8c68ef91ac8dfa02013c7aeee81a71283c264f6a88e130980a8b9fe6239e\", \"7ce780de9bbecd4cad15f2a3539e9cf243e576eebf398f3891ef57bf89d0e5df\", \"7dd9515d28a76e0c5af7e2fd38e4d2aaffa3db5730975172ca481531229b6309\", \"7e6a0eb5236092a0e6855b6c75c47c413830143d375653733aba24c5eda6267c\", \"8016c427d9ee17d942c291d6dd90bc4fd6aa1dc7af17d69edea0e179ed450e97\", \"8042bdb1605c11cbb9a3186d109e3a3e3b5af17820436213a8ed604f169df702\", \"8153fe5bcce7e058247fa5cbe7150de55c12176c75c2d1ac0eb671e19283d1cf\", \"81a1b43b15d8b63a6589cc1d4a2712fc0bb5fcb5c8db10334da3c6c1d83f854e\", \"820ce2c336f2290400d271068f999e64578385764f78120621047eca0b709b86\", \"83199c834d4ec1d845025cfc05367d8f1dd3a04f6ce2cbc98429f29f6be95fa8\", \"83a3e5fe4f000d0cb22b4711946134d4f3390f31691ef86f27f3ba5cf570aeff\", \"843b8aef1de4f7c0498197359fe003dc12c285e8386ec76f858c45d2999e9893\", \"867d5a8ea26b2b464a19f6355aa2c84c0d9a2f365ccd1445ed9a2245064f0455\", \"86addc30389a04debb31645a8309c03ef15c0261ce534e183950fa3b1bf76315\", \"87a83fd9a6e3d0470f161ef848b4377cd75438a5a7521a73371d8276c404b05a\", \"8878778a3182be756e5f8ac170cbc7b901da83ccb95b7ba9b8f19abf91c6edc9\", \"89499bbab648577e922ab7e45cbe74f7a96f35f5cdd66eae397ca2772435861b\", \"8a550791c87e3163d3329d4032debcb3bbf5dc4d6103ba577b564681289aeb8e\", \"8b738bf2b0f501e0ad39e5fe8d9f2ef04a5314bacf2007bbd55c63b893676a58\", \"8c4eba0e465bb789be851aeed06b377117475aed0de2fe791623f1a02f191904\", \"8f60b3f1566304f0cb7415879fdb201dd381a1a9ddfc4e7462734f60053e0a42\", \"9068de0905bbaa8bbbb3a49d321aab90ec0e741f82e57093a04ddc6d9f8256dc\", \"933e43144f8c95bf293056c09565c6c5717ed0f06b9d88fc3c97cc0598fde1f3\", \"944c4a927314fa3a61b3cc67bf1c32ae817b2d7a3bed3da16f17eb6812a0912b\", \"945ece3d7e910f1eb0cfb383450385ac57a8c96734ac31b8d2a26b4db514d8c3\", \"95c52536a6cef94bf9cb6ed94352e86dd69f0ff955245695fb9fae78fca506ff\", \"968331709dcab3c2bb5159d3f80a0b85622712ec5732e53df45ed9c4002b07b3\", \"985dcdf60800d67af460706683eb00add03ab4a14b16ccb039125f674ebb4ab1\", \"988dfdcac6a8a6f9aff4c629dccc63a136e8e1671a0bae38178e1f04218e8123\", \"98d1a53787b5ee7d47abaad5039563a121afc152c7acc772e0d45cf5974c8ec1\", \"9a544ffa9830b9c9c504f2379e79d1325a7c8d3a472b6f5c8d5597f66b4f3556\", \"9b53fa4b136ac41d748042d5a759f3306bb289d5ee21172d94f810a78b98fcd2\", \"9c04c72613a8ba804b833fad62273d426914ac9a1434be8814322d53899f23c1\", \"9ca5c72f04bb1d86611dd194bdfeaed82464928102fe1a797cb0b916be5fb5c0\", \"9f7050e01813149524f8065d77954911819e923adb1b19f608a2507532a33a23\", \"9f79b8a6a2ee59c0a017b1d3977d3606d1fe893c0bcd64257ecbea696fcff3d2\", \"a221adf80286d7ea82f9ec0b22fbd80d0a65b9f286f21ae6d11dc7f82342fec9\", \"a39e88132ffa5c0e23c656bbab0a092d7edfda923040fc1b8ec025f6b9a7f509\", \"a439937ffba2fb64163110378955cf8115c55ef3485f531465a8832e2d89b0e7\", \"a4efc360c31579f5e9116a29b9c94519ec82766ebf98321cf5e63ca2e015653c\", \"a58e8e02465cfea7b1b4437948c24f5f2e4e6190d0484e42c3f34b333c6ac13a\", \"a5c1c7a1eb6fc785d86b3b1745d3786114d25556f9e99ca60c047b3f4b641f7c\", \"a5db0784f1e4a5f093eb58fcd7133ebdf379d0c2feb041d9ae04a02af5d8f37c\", \"a6602a239d62a3ab097bcf98b066f0e9926b84b1c618e93287b5c6fbc3b214a1\", \"a6e0e9a6a481336f8fdbbe01837a0692b1938ec21eceb304a8cc76c2e10f3b26\", \"a727b866883542ec7e613833cd53dca26c81e6f6a6512646f373693e38151eac\", \"a764cfde23ba628d106a4de7bcc39f2e349ce99c2cffba2198ba027e7a83671d\", \"a7c2a49e8d8a6d4e194855b5bae0dc03e9f22b502dc66d44b029b7d754252839\", \"a96bc6cddb9b790e88b26b3e549b95e4f6d5110857ecb4c7a41f45b421e13c13\", \"abfb378776fa8db68e5e8a4587dacbc37126c58f4852ce89f19a432ee30f4558\", \"ad759ac53bb46a5271910596c4cc384084ce1af56ec693f789a20db1f39c7a31\", \"ad96e8d0e936853fd1a391f6c5a50236dc623855ec347497ddf7683dca4cd3b5\", \"adabdd127e1eb05d799e48580bedd3d0db14167a67a9cb7a55760a342eb3e0e9\", \"ae3abb53e14c55ba328c71123182b3f3f43ae1da3dc3a33adb9ffecdbce2e5f1\", \"aef9922879ff80b7a42f112b580ead2e63881daf0cb114dd25442a7afc4dddbd\", \"af52608f595c77a9e25278375738c4ef448bb539fcad5d1ff00f3e28e9fb3ec3\", \"b00a157fd65c74d98e00c7f3a2c963fc3c45e37d2fb50489e697eeb9c72abeb0\", \"b10364b94eaee7360cc176a6aeb58b3c4e8c3335e3cdd2df2542eef1d89c734e\", \"b2a248b38d64edb39e04f59a7307735013d34c8056df5bdec012fb8fa74cad26\", \"b512a5ad2b33ab1b74e21ccebda05cb80469590934f2c634986abf2503137ca0\", \"b5517f8c15daa37ddd0cc90497f01e2a14eb3b3c730beb87ad6df7eac8110b4d\", \"b784739fd36101dfedf98bc85b0340cea008a2e8577ec5672cae3d7bfac97acd\", \"bacd251aecaed03974a8967d64e5bfd531027ef999143e387d2711de233cb50a\", \"bb8056a12085354f4a8d6a50dfa3ae7244d79436c953169d98229c7a7be39f49\", \"bbe06ab7b553f803a5008cca6a89e5435ca0b867c5b2dbd475e1815065e8852b\", \"bc8119e0dd642404b902bb2c4978d0d66fb30c535fcf5b5cb8cfc81b771b5846\", \"be93b39a60b64da3995560d2613c8984aabdb29d984aec443549993434899412\", \"beff471a827566ed2960e978ded2f5e792af16d9d9eef705b81ac1448cf009c1\", \"c0e14c41b198cc444da334dda223f1461ad3fdf9725045037a1b403d184a702e\", \"c10f67dccc1cc8109644e9c75f06bfb0041f27e349c8b20ef21505c78dbf6015\", \"c2303c2d115b0d02a4f6600966ee4129e0fce985c5c9c0b2dbcb20cc8b671dc9\", \"c282aa610c729bed6cb8fc2b215463396bc829d9c2a58c413beade91897471fe\", \"c325e249789fd4104eb85f59740965b32aef42c4fe8874dc0fe9265bedc72228\", \"c370749e3b611f84ee88671129f3032ea4a2a7e5484efd2a11ba00654a7fe0ba\", \"c3d1bcc0ab7cc82d28442ee46e39463ffa14c329baaeec539515c654454d00d0\", \"c45be68861a61b4745c51fd095c33b915acce79a74940263f524b72caabea940\", \"c4723e7ce0f2de8d02abd2fa8923288e3d30e5fec869a7adc7428923c7734f33\", \"c47a062a74b11a8ccf4663e76a7ec43c78f7731d503408fac7c02454d5b96e0a\", \"c670eab18a2ec206a829869a11e2df8c4e9806b93241e8ba281961846eacb538\", \"c809a44248f0b8bcbce6ac41a92181646bef6cc07eb0b95e5be443339c9f3afd\", \"c89a66bd519f8f1ece2c050afe711a4b7d8d78c07a61ef3a13973a6c9a95bdf6\", \"c9117115c404c673f261c72af31daab9436579743cea4d8cdc8d7a4019e0f8a2\", \"c99b38ad5d76ffef9fbebd2978082a7f1bac42aab87895578b0f6c065c4812b8\", \"c9e806ca00172c14abad739160f250427bf6c6f52ef59f41a365973d7b63799f\", \"caa45fb342118e4116ed23d1f0e2c90650345cd52666534fddfc3d5167837e29\", \"cbf8136f4c9d695fe25f109ba80e628418632444f07c2f056cd2c7d91b38bc10\", \"cd0d0484cb8a22befdf47f879a08c58d9b0e1819e31e7ad12a9e56b81a444791\", \"cdf74c9aca42a99aed674c630166912dc7fa1e0784df8c1fe752a6d6b69ed350\", \"d372a8d28fcdc3b9a41ca023c63a680523763ce200791916766e358c1cbe562a\", \"d399c431a96d38f96a4096751a3541b4125c93100f8ea6682629489ec5270572\", \"d3de711ce0a6a05905ae757f77c561a44ec59586a4a57f1914fdf0a6b9f848b1\", \"d47ab98d248cb9166e71adcd4f8f7c37eba18084e962be4178483eae1279ecb6\", \"d8bbddee971ff7c981c8571e5574e9c1d6ef67906d313cfe568e68d2c5e72445\", \"d9618f4384cd9275d6e8175407cc419c79d07a2cdd8712079c2ef070d22ab048\", \"d999513a121d2455ad011978c9660a312588c5e5a2811669877f824bf1a16c1d\", \"dcbd866db32313f298fde3a46147b583dbf3d448be1ddeefd4f639077b935607\", \"dd1601e843b9b6a390bbeb3d7fe0cfd6539e8ad3507001fbb5d5c42b7ad04fa8\", \"ddbcd948e2aa24edb1fdf7cb4c2ec3edbf1a4768a58a1531e1c5314e4ba55d7d\", \"dffdfc9e22ef53c9883a4b84260faa951051a189ef510919f721b8b81ebb054a\", \"e0039591da9eb93ab685960c017774145679d558ed0c24c3841727b7e9cc97b2\", \"e05dd3bc53653914e96f87304ea8fb6cc2bd8d0ea95ab1d58509e1c7a973b63e\", \"e16510dfb7be07f2d9dfc7dc153a969013a3c2062cbcce54468a763c3da898d6\", \"e28093defef840c25cf47bbfac57c9013b006c8ff1ed690aeeb5b4a977e05824\", \"e2ff691d68390d88d6d6c6d3299af0bb81f7a41e9fd36e4789b2e3d1a981d16e\", \"e32e9dfe202250bf43bfb9a5db64c09afd207a8a2e046ea65b021c01702c8531\", \"e378296dfb31feb2bcc2ab5b41e5a7909ab76dfc1259b811b5771c415942cf6d\", \"e7a8537771375b0585afba6117d86ea18cc0475116c04c877f6b2ac04a762eef\", \"e8b1aa1c87344c18443ad2900b207e74bcdfc5feaacc1ee0b92bae722af329c6\", \"e8c457b57f23689cd35ade54d5a72174bc295ea109df4a008a4cdb35dd4a3747\", \"e9119182859967f164f3c01b9cc8809861bbd253404c653c9829ff011897b8a1\", \"e91361115163c2d710496e1fa18cc9eebf20dcc4d06a1c090a83b05fab4c2bde\", \"e9bf87537ecf618ccd7d811cdd97706f7d99c35914abba11339a542fbf5d3e7f\", \"e9ed71d51cd4152340a5be47113360f2f85ad467d54b3f4200d1d30f571e891a\", \"eaecebbba53f823ce6c475bfe6941e101e4bd6b53ff72872d3c0a9cd714502d5\", \"ec5c2bd29db94e89e5bdb2730159ee0bd6632fabe17e56cfb6c12186ad624a25\", \"ec6bf57702907251fd7317be0f25364b29b8c2fa337fec0e24392835a413ea09\", \"ec7cf2ab1c70b78ecad01cce7d1c3fa014720780d3dcd8bc405e6ab10bfbad10\", \"ed1d8ea90c4752fb408855daee4a9fa8f90afc2944c444238cd70d973982a3f0\", \"ed49fc4715e7fa6bd6c741a7d0d8884945b4d2dfb08556affae5be558e596ee3\", \"eeee41f911986d2db24812572fe292c5ed0bacb081a2902ac07841486e010a67\", \"f2df57f70744f73cf179553229e9c12502a47c52553cb2a793cff58725319ee6\", \"f2e837424cacf36a6f02adb7329ed8f4a8f0a973aa2dc4cde1f01dd74c9243aa\", \"f471de63e6bda16f480eba6467ec5c827bc35dfabbe6b75c708b93864317d766\", \"f66ed939854dc32ced5d696e46a48711473bcac83954ab46cf4cb3bcccb07120\", \"f721033fa4bca4d178f9a3a0911a525b23815a20aba3f21fcce538463413ab46\", \"f758d9a99d1a20ebc49c805e72850d1965e7ba6f900a950a53d667e8364b06a8\", \"f7de5a06e0875f76ec33cc7ed7d28193344682f6b624ece9cbcc31f15cf76593\", \"f860232f3c17e451910a3128ea09ecbe2df0419ff53cebd639ac96588a7be72f\", \"f95ddf4cffd18a2c81ee73bd70b194696b05b244b1c3a646b002585fb5d4fa05\", \"f9cdbc770504958974652efc1d616c013ca992990ecb047815d7bd9eb69aab77\", \"fa646d472fde89340433fac18f34b31d448d0c3307dcf27255ba4cbfce929095\", \"faea32276ecd0db773e3e86d4546e32b1e7a76294e67b5660b1219fc30e1ca92\", \"fb7d81f81bcb3c5487430fcb9f805b71849f6541c493534bd8b5ce9dc19bf406\", \"fbb5a5bbfec2c3845c6f5f4cbe16229e9e63486dd85dd5f1b433666270d13eab\", \"fc9ff99b2ce24c862bca1039f30294ef907cbdc0a7f4fbab3a07f623092df4e2\", \"fd386bab201c0e6b48eb0ea18f7499f8a6f88d704f9925b34ebd70fc36b4e3f0\", \"fe662fcbb11305376291bd94498e7345edb254575e9d5492b2c3d816c8d2bd6d\", \"febccfa732cd7a1ba30c15db14abb8977e51b3651a63663793e848f4d3860171\", \"ffb308ad5790d19e02521625cc6e5b71d4ddf9891f0b0a5b0b24cc79558884dc\"]",
            "registered_cells": 12,
            "registered_roles": 120,
            "required_cells": 12,
            "subset": "U",
            "valid_roles": 120,
            "value": -0.012913739755661834
          },
          {
            "comparison": "common-PERM-K00",
            "defined_cells": 12,
            "distinct_query_contents": 18,
            "distinct_query_visits": 288,
            "incomplete_cells_make_global_NA": true,
            "metric": "overlap_plus_soft",
            "query_content_keys": "[\"https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching\", \"https://en.wikipedia.org/wiki/Computer_network\", \"https://en.wikipedia.org/wiki/Domain_Name_System\", \"https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol\", \"https://github.com/RakuLomis/TrafficTracer\", \"https://github.com/numpy/numpy\", \"https://github.com/pallets/flask\", \"https://www.bing.com/search?q=beginner+guitar+chords\", \"https://www.bing.com/search?q=indoor+plant+care\", \"https://www.bing.com/search?q=network+traffic+analysis\", \"https://www.youtube.com/results?search_query=astronomy+documentary\", \"https://www.youtube.com/results?search_query=bicycle+maintenance\", \"https://www.youtube.com/results?search_query=bread+baking\", \"youtube_video:R6MlUcmOul8\", \"youtube_video:aircAruvnKk\", \"youtube_video:aqz-KE-bpKQ\"]",
            "query_visit_keys": "[\"01ceab4c5783ba135d98ce429b137a015a224ed7020c0bd2aac67687fa717883\", \"0218db68cb50cbadd52e943b3a9bbdfda5fe1bb5c04ea61f4ddaee7790ab08c9\", \"02cb1aed0552f0489f98e3c034c7d4d3f77aad2f12516350b033401291856de9\", \"034b1ee007143c0933d70bb05dbbd48d8c4ba33966e2d6d1d8b98de3985231b9\", \"03e48f50073a691e57a8bca4d6204ff11003cf8daba604347723ce4161d15a5b\", \"03fdbe6b2cb5688fb69e96fa69c0f8003988c7fcd7ba0ca348cf1cf10aada81d\", \"04f6218e09fd4953a2a792846d431027ce994c4b2505002b8e90bba01f974d2d\", \"077170cd95f7dcc8c9b51c1b5f0c87817e9474be613e917c178334a74ca65a2b\", \"089baaae46e23f1ff4774e2265447cce3e7a4ad08f6442a28eb5c60349898ccb\", \"094dbfe0d05648bc8744f3b33f0d98bbe3cfe6672e7457e5ec019c2b9ff88351\", \"097824151132eace7b3579e9b6cd98f6c187621658288bb9e6e33b5e29fec966\", \"09e3715b11aa044c3f8610bbc3de66735330ca5081e005a435c2477a09948edb\", \"0a020076f207e8a4052c2d33b21e3ef4398e5d89ee05712f28c592fd51e6f178\", \"0a602de92783dc9b9d08c22db2f1ad723992a2e4ef0ce03cced43b6956bdecfd\", \"0b6bd7cd8e114d64384333b7c7093af3b7b2df880a0d95afc74c26bc75c5cd7a\", \"0cafd0d377600dc90f3261dcd839a56637dacd438322ea5275814b82c0199de6\", \"0e1e2eca50e9ac747fa94a81106095470660e5798e743b17e1b446d1b41f764b\", \"0e530b9ff3304a3e9b81d99e679424c896723477018a504d06fb64ac251519a4\", \"0e6ad5541cb9fecfb5ce6041a865447a485db707b658504bf259688f62b85e06\", \"0eb44ed797ac04ab27595239f0fabeb8547c36a600fce25a3f7563c7d2453518\", \"0f2021b871de8704c9942d095ba7a93d3095ac3fc430b98844c633d03311835a\", \"10086ed689855734f58cc031cc278e33019188fd8ad2a9e98e21b9aa77442b63\", \"101921dcdbfd5e96b24c01052659272b06f18b55430ef510ded00599c2cd19a0\", \"108ac73eff564974494260086b45ca217bb579dc68c6aadc028cfa2a449dc092\", \"11b83a9973221fd1e2d948f3904821f040c46c208a0212e8e4caabb43ff84fbf\", \"12604728e03ee53d34fe2cfd228521bfb2439dabb8cc56dafa207010a41c6314\", \"1325bc420827cf0959124d13ca1af08dfb793dff7a76f5b55e36f3d243abad64\", \"1394e024aade3927a36161e2c1e2f3c14f9f492588602e0438e8cd10003752c3\", \"14f8a5aba501eba0842d5d98da622700322fc51e0dade1f5e83391370cf4da1c\", \"1634019731575933d2567b238994137402dd8a362f3631960b328691c0dcf286\", \"166c37c8983cbd70511eaad6ec9b3ee169708320998dc5f25106f5154b3a495c\", \"172d3a47664101436803c38a3b5b740aad4e0622d48a332470c65e56912ca706\", \"17456aa6698e1f2804d74039521aa1b4aadaa0b2d4a925d9bf371f8b39b1fd96\", \"184b7e5e500921dcbba3787b654ca9d2e115e2e0d1837d3705e19c12c346503f\", \"19b2577becd1f68d8d1d5557aeca0d38e1dde2f85928541d352de4be7beea6af\", \"1b9c6371a19deb0ffaacadd6bfa556eef68d357b2a7b524ceb46c6a8f1ad46bd\", \"1bf5de3abc16199efd9572379cd6d8e2b5807a61c56162f34a7514efd9b53f31\", \"1c123979e7186c5cfa19b2bc7aaca6d0bf42269ee0816e087d052ebf2f91a669\", \"1e7b90270e34f6e735884d1f22c90aa66083f24fc4ba7575762c935199b9c71b\", \"1eb0cabe10713af70a38b971b9825cbdd11d8cb2764661ffffae7f7920cc1aa4\", \"1f460f2f39c814983d8ea22c856c2c4de4cf8b14e7826d9378b7b1697f7dadb5\", \"2159f4abc6adc66604363606709b3a42765cabf7e2dd436c809e61823f1d7313\", \"2170553211c2b58cd8d8eb2ac913ce20caf215bcc0e988457bd7c92dfb098cf4\", \"217ea5b666abed4a15073ae4fb796d4e89e3a9ad3aba004f5376d4ba0aebc8d0\", \"2293b122f1981a8eed7ad0cb719c484b9b665eee507d39682cc270c0291250f7\", \"22fbc434e6f0515626132f9cd25f484526d31ea1de7b085d91b238d1a83ee60e\", \"2318a3c9d359abd3b1ceb36174e9ca4bbb673b536cafffaf315d46d99d834a0c\", \"2415fc3671895e4cf3cee65385729865e0558d7fa71159f119338fbf85f39461\", \"24741bab4b168eda5c4f4a41255f3ac2ca0e00f0a7a58864ed22d4d722cee978\", \"24b83b01e4773737bb4513ec9910d3881450af3c8b8fabdf75a234d649af36c9\", \"259115fcf879654711a29d47808f49d009cdaba153c3e57e7e7db351bd318ced\", \"26e28e44c399400e22dbc81d37a83c4a39f119dd3789adda0d65b3bfff925e39\", \"2789390ae9eb61b5796ccb87e79a9ec9be22965e959f37773e28a64d9f9a1bb0\", \"28b95c53e8c444954b4317c16f219ea5aecdfd966962b181b544682a77cb7736\", \"29b4079669d146fa9db8264a0e36d2aa3a12793dd26456cc30c4c78b15feca9f\", \"29df93c487d06321a2afb866d9aeba3e20d9d0ff6b07961b5d96906c3bec2b1e\", \"2a8cd89925653cf6db22fb75dd26b5dff0d1ba038ce826ac2c566aee9034dd96\", \"2b735241e908e9f706725812867cb271759979b20c7bcd09bc6ea5881b99a6ac\", \"2c8dde7866c6934c6c1862a8b00bbfba7470aef7a1493f5b461d3b63c490f72d\", \"2c9036115a714edfe3b62b6678f170363f7c63eab074235d552b647c5606e062\", \"2f17eb49279b4c49ae603198eb0950db0b2c5bd2f32ba8695c838c501c85c6e0\", \"2f7292a73f772499336f727e4fc8c4c06afdd97897337510463ca82c21893068\", \"3002432dca98302bee87cff7af73fce29cb999093d4383b33c586b9eb2545035\", \"30441de7fbfbf994f0c221107dbfab0c6d9a77532fb23fe24990c09151b17811\", \"306ca36fc450c34560daed2b5808a02d22e96d9f4d7098e6010e78943ca39d8e\", \"32953b7e21b14654c8654da21d2a0d8a807825c4e0c0d122fd8e55adffc07733\", \"32ab15bdbdaa8b55bcfd1af9f6946c09a2b280b60c509c922df2dbf8d3d23769\", \"32b73a4edfbe535a6430aec8dd7f595cbd3e7ec61f0058815b6ac8f0274742a1\", \"332d2d24f146b10fb7948a7aaaa78c9626152d2ff4a55c68aa90efcf42ab7b62\", \"3362b6e112496be290438fcaee34df49a0962aeaaf616ee5e4389ced27bfab51\", \"33c13df4c8b16150deec2519baaac73848a081d8d9d3d30dc6d4e09108769d19\", \"353eb838ebd19c5df593b9f678706bdcd3cf4a202c14ab2d134fff1bcb5d2a2c\", \"3631bb44b4a11359468ed8ba84d826e8f73163dcdbc103ca1ab601d32fbaaee8\", \"37434cb220c21e202e0f093f181e5ef84384ffdd3f270f712b75694ca560608e\", \"37c6d3ba31b14a2db860e0e2af4860e52bdbcc2be5681dc79b1b91b64423f13d\", \"392ad04c94e7db2f8bdfab2cdcc090aafabb9329d81f4e0bd2d8d4a805901d23\", \"39b7a953b7c78dccdbb906b3ee3e7fe92f2ee7c16ff759d4bbcc37063ddef2b0\", \"3a6841d66e5bcc38cbdb4dd9b3e48868c265863b870d149ae7142a6e0e0b3b1d\", \"3aae47d5da95aeba1676cdc85e8f92ce59bd43a83afea11e99a2fb1f4dfcb10b\", \"3af3a6b6375d92dcca807f923419be4e6901ffed878c7b3dcf40e90822fb15dd\", \"3b24a8bcf94b811803e7154d06cd9ddf8966449a5230cc70d0bea89c4b462ef6\", \"3bedf040f5dc497f0d316741947f580abb54a78a126cc31ee3b81fe0dadc3d06\", \"3c06695ef287fddd9b969f80e321c3179adbffdfab8f1d00a00e07295eca7771\", \"3eaa4a5b900f8196ebb343cd1ead21fa384653dd2f85c3b61c77a7878f03dc79\", \"3ee7bffab79b8c95908a65d32e086b840b9faf9ba4967796990a48f37466b5fd\", \"426ea772de918c9cc333204bd9616a6d8d56cc4a070c6850a8f36478237a3bce\", \"43160ed62740b0ab71bc40ececc6c8c1ea3c146651e8a91302cdff1b1d7d10fa\", \"43737f75a3793fb71ce1c1c8880baed0dc4ccb0d8394bbd7dd25e30a087cfafb\", \"441901771c5eef457dd670657e1137efd538e177240b7a54db8bdb8b7eb36a7f\", \"45a7e41e3c2fd72afe000cbb5f10be00ecdc1055d6ed705e4d61c31aa2ccc601\", \"460f2086538d0c4a759b54365ec5a263447e39959e4e5a11e7a234b851437933\", \"4611850a2140569da9a5c0011ab11b7caf40e5ba05e8cbb5bd499d7f0cfc4ab1\", \"493056923975be9b1da935901c61f1dba297f37d1ed820e42ad2a3a36174fec7\", \"49e698974df89dee35c3c85c85317bebab065faf7b47aac0ad36e2a1ebc24440\", \"4ab2020d0f4f42ce562356a5bab499a6b6668c93a947660a3825c471e9191ce1\", \"4afae3e02f075e01bc895a98be42a712e83b0f699d3cc8e3e0b5640b65065e62\", \"4b1c2c875c1cbebdaabd470e8dff4f9902d6035fb2d111a37c6eb61f75053c33\", \"4b7fb8fd9f18f9581cd780b23768281b970b2374e0801ed309583b727072b64b\", \"4c72aefd42cc438eea17675d3354ca4f9f696b531541ea631409e5aa9a9f8bf7\", \"4ef83c5635167b8f5a765861be240459ddfb4e2fd8707e4e9e5e47bc30cc93c0\", \"511d8a44bc8d409a91d1766a23957e644c3b6968cbe27a5b3762d58c3f948abe\", \"515774370522147f9ad92192eb2f677da899b685b13c320bf35b8c4919597305\", \"51754b5fe5c40536078e00bdc91b9c64990c9fc28f92389e145dca2498aebcce\", \"52636f12398c656a9f800ae26e57f9cdbba4fd4ffa6d7f25c0a37e1215070609\", \"54c7964c596b038750521f99900e912db74f4172fd6d6e633a6bd4624050847e\", \"584d862039d600fe46a23716c03c64d8611a78b337233dff4e0fc6377b9263df\", \"590ed0ade3d2a629246d430c0b68767a686804e9cf7ca48211b5a09281f56c0a\", \"59b64bc4aa0ba59b096e6b52642b65e3abe25af4602c4f97b546beccdc467787\", \"5a842dda3cf18ddf896ca4d8e637b8f1459047cfd44a513aa2228e5e3efd43d3\", \"5b142b5149d4322181a1ae9fadbdb41c78ecdceea46e19baa7bdf0e824212602\", \"5ba852c8956b341042eb5f0e78ceb0b69573e49f2aeb1242cbb0abecb9528b75\", \"5be12e5d8cd75a5930e6e87b4f67bc6ed4f2824d015f93555ca2d288b8e0db9a\", \"5c394b7d88f69717cb79979cb71ae78a3311ba3b6613cc6a6cdcca8bd4d3bd03\", \"5cdf858af18fdb3cec274c49e89ae606207080e893df57deb423812e5d2a4a8f\", \"5d51221420289bd5177b35a3e961b6a5f7f41cbf3b2b5fb773f94b088ae01466\", \"5d82b5803b3254691537b4825cd68a354c48151d4e89ed7139b4df6f09c5a56d\", \"5dfe8eb7f4d5e472b56ff873f30eb7d0848c08ae40b604beb19087d1790a05b9\", \"5e1fc822999060348a6f9d475caa8be33bcbb0d097a5d9241e386d22d586fceb\", \"5e3c484f7baaf2f6b06275b67dd29b2a0b331f149523c75f219711ec4d98cb06\", \"5f29bcfdde68207924b46e77ceaa8163086bb9697e6634f00fb96b0acf0be2c8\", \"5f4edb69c1ea2484f6cc929761dc84a504cd7e2da144b6fd3dbe9ba8639d9ceb\", \"60c7057d8a4285d5c67b9b513cae1c5e6c35045c32ca3a08bbf6d27396312a49\", \"6130b2dbdb7b0963c8d56274216d8758dee42c6b2c2f8a3cef4841547d5435f7\", \"61d7ab1a9d0eaca9a7e7f7d8f7e4aeb91a570e69be05e46b6470ea379167fe28\", \"6362b87b1124a02ae56646c385b17582f7b5c0859d2ffd49f91074f56a4586b1\", \"658726878e21c97d2f60f415149169dc8a70c07b63cdf1ca33534f7ccd39bd00\", \"691e8c5c7fd9ce5baf78e594d4de174840fa73953f455b19b63e8b8b4cbdb1dc\", \"697985f3845457109f9d9b58f8d88f43e4901c877c706c46618ab6203b3be5b6\", \"69fe837aebceda2b958fa2d95e0c8ce64599cde0629690653923a9224ba00989\", \"6b76bdc70471d6950cbc3c66df8981f2537cfbd2a33b0eb7627804897b485158\", \"6dacc1f7e6649622efe348dbe59c4c2ddb2b205bfda1dc552e4fea9eea2f1bb0\", \"6f0a0cdf755b08308f82faa5744ae7ae8a723590a720716b697c045542859266\", \"6f1af5ab15d43e5010e58ffd76336ef2066f7b0c0ba6026ed77571733855cd21\", \"7045d33c6526cefb943216369bd3cf1e762a88af76c158b5362c67edc07da93e\", \"709454e5312535c76f46b23d7499b40234e5cb7edb8c9bdf57944078c54499ef\", \"711eacc87cfcbe1907c4843dd58edd81ea71b8ebab7435179150f8d6c882604a\", \"71ae7b0c146ef99163ee715ba6d5425022e2c5ad845978d500368ada1d892433\", \"72a3c51e9ad8d8646fae4594c7d12187966a8a23d83ff5e7c40f17b2217a219f\", \"7305634a9d3bd5d152c2354ad008cf853e80d982a08ca0f3a5d02dff05ffe782\", \"730b8f98be0a830dcd8b7871619b4dc685a52baa2c260d8eb753a6fae09a24fb\", \"7402068a7f923b7546a83b81ba91a0dbdd090ac5b11cd6b22e0c71fa25951c24\", \"75d85e53b5be5d179b993a5261fe9ba9bf0d55c8be191cac9c33fc0f060ef4b0\", \"76c1539546d3c0b2c714e8b00ac6a0893b4d398e301a74abd96c8a6172009a86\", \"787fceaf7992425c446f1bd6ce8082f73d95583935c9db957caff57e943e194b\", \"789603868208cc7e4eac3a5b0257b0c622dfb96bdd16626221196ea1bb2649a1\", \"78bbabe91de1d0f923afb15479220b666b4834b86a6c6adf6633d53043ca7c65\", \"793ba8d172b789f6b6f770d136043f106a17fdb37367c7ce89db0cd9c2731c82\", \"79a7a9d5d495224d4662426b7de7983e773e2aed2df1ecfec214075d1bb16719\", \"7a27954d58bfa35291abfa63b169d70409942db6b6f854bd643be4e352c520e6\", \"7bfe8c68ef91ac8dfa02013c7aeee81a71283c264f6a88e130980a8b9fe6239e\", \"7ce780de9bbecd4cad15f2a3539e9cf243e576eebf398f3891ef57bf89d0e5df\", \"7dd9515d28a76e0c5af7e2fd38e4d2aaffa3db5730975172ca481531229b6309\", \"7e6a0eb5236092a0e6855b6c75c47c413830143d375653733aba24c5eda6267c\", \"8016c427d9ee17d942c291d6dd90bc4fd6aa1dc7af17d69edea0e179ed450e97\", \"8042bdb1605c11cbb9a3186d109e3a3e3b5af17820436213a8ed604f169df702\", \"8153fe5bcce7e058247fa5cbe7150de55c12176c75c2d1ac0eb671e19283d1cf\", \"81a1b43b15d8b63a6589cc1d4a2712fc0bb5fcb5c8db10334da3c6c1d83f854e\", \"820ce2c336f2290400d271068f999e64578385764f78120621047eca0b709b86\", \"83199c834d4ec1d845025cfc05367d8f1dd3a04f6ce2cbc98429f29f6be95fa8\", \"83a3e5fe4f000d0cb22b4711946134d4f3390f31691ef86f27f3ba5cf570aeff\", \"843b8aef1de4f7c0498197359fe003dc12c285e8386ec76f858c45d2999e9893\", \"867d5a8ea26b2b464a19f6355aa2c84c0d9a2f365ccd1445ed9a2245064f0455\", \"86addc30389a04debb31645a8309c03ef15c0261ce534e183950fa3b1bf76315\", \"87a83fd9a6e3d0470f161ef848b4377cd75438a5a7521a73371d8276c404b05a\", \"8878778a3182be756e5f8ac170cbc7b901da83ccb95b7ba9b8f19abf91c6edc9\", \"89499bbab648577e922ab7e45cbe74f7a96f35f5cdd66eae397ca2772435861b\", \"8a550791c87e3163d3329d4032debcb3bbf5dc4d6103ba577b564681289aeb8e\", \"8b738bf2b0f501e0ad39e5fe8d9f2ef04a5314bacf2007bbd55c63b893676a58\", \"8c4eba0e465bb789be851aeed06b377117475aed0de2fe791623f1a02f191904\", \"8f60b3f1566304f0cb7415879fdb201dd381a1a9ddfc4e7462734f60053e0a42\", \"9068de0905bbaa8bbbb3a49d321aab90ec0e741f82e57093a04ddc6d9f8256dc\", \"933e43144f8c95bf293056c09565c6c5717ed0f06b9d88fc3c97cc0598fde1f3\", \"944c4a927314fa3a61b3cc67bf1c32ae817b2d7a3bed3da16f17eb6812a0912b\", \"945ece3d7e910f1eb0cfb383450385ac57a8c96734ac31b8d2a26b4db514d8c3\", \"95c52536a6cef94bf9cb6ed94352e86dd69f0ff955245695fb9fae78fca506ff\", \"968331709dcab3c2bb5159d3f80a0b85622712ec5732e53df45ed9c4002b07b3\", \"985dcdf60800d67af460706683eb00add03ab4a14b16ccb039125f674ebb4ab1\", \"988dfdcac6a8a6f9aff4c629dccc63a136e8e1671a0bae38178e1f04218e8123\", \"98d1a53787b5ee7d47abaad5039563a121afc152c7acc772e0d45cf5974c8ec1\", \"9a544ffa9830b9c9c504f2379e79d1325a7c8d3a472b6f5c8d5597f66b4f3556\", \"9b53fa4b136ac41d748042d5a759f3306bb289d5ee21172d94f810a78b98fcd2\", \"9c04c72613a8ba804b833fad62273d426914ac9a1434be8814322d53899f23c1\", \"9ca5c72f04bb1d86611dd194bdfeaed82464928102fe1a797cb0b916be5fb5c0\", \"9f7050e01813149524f8065d77954911819e923adb1b19f608a2507532a33a23\", \"9f79b8a6a2ee59c0a017b1d3977d3606d1fe893c0bcd64257ecbea696fcff3d2\", \"a221adf80286d7ea82f9ec0b22fbd80d0a65b9f286f21ae6d11dc7f82342fec9\", \"a39e88132ffa5c0e23c656bbab0a092d7edfda923040fc1b8ec025f6b9a7f509\", \"a439937ffba2fb64163110378955cf8115c55ef3485f531465a8832e2d89b0e7\", \"a4efc360c31579f5e9116a29b9c94519ec82766ebf98321cf5e63ca2e015653c\", \"a58e8e02465cfea7b1b4437948c24f5f2e4e6190d0484e42c3f34b333c6ac13a\", \"a5c1c7a1eb6fc785d86b3b1745d3786114d25556f9e99ca60c047b3f4b641f7c\", \"a5db0784f1e4a5f093eb58fcd7133ebdf379d0c2feb041d9ae04a02af5d8f37c\", \"a6602a239d62a3ab097bcf98b066f0e9926b84b1c618e93287b5c6fbc3b214a1\", \"a6e0e9a6a481336f8fdbbe01837a0692b1938ec21eceb304a8cc76c2e10f3b26\", \"a727b866883542ec7e613833cd53dca26c81e6f6a6512646f373693e38151eac\", \"a764cfde23ba628d106a4de7bcc39f2e349ce99c2cffba2198ba027e7a83671d\", \"a7c2a49e8d8a6d4e194855b5bae0dc03e9f22b502dc66d44b029b7d754252839\", \"a96bc6cddb9b790e88b26b3e549b95e4f6d5110857ecb4c7a41f45b421e13c13\", \"abfb378776fa8db68e5e8a4587dacbc37126c58f4852ce89f19a432ee30f4558\", \"ad759ac53bb46a5271910596c4cc384084ce1af56ec693f789a20db1f39c7a31\", \"ad96e8d0e936853fd1a391f6c5a50236dc623855ec347497ddf7683dca4cd3b5\", \"adabdd127e1eb05d799e48580bedd3d0db14167a67a9cb7a55760a342eb3e0e9\", \"ae3abb53e14c55ba328c71123182b3f3f43ae1da3dc3a33adb9ffecdbce2e5f1\", \"aef9922879ff80b7a42f112b580ead2e63881daf0cb114dd25442a7afc4dddbd\", \"af52608f595c77a9e25278375738c4ef448bb539fcad5d1ff00f3e28e9fb3ec3\", \"b00a157fd65c74d98e00c7f3a2c963fc3c45e37d2fb50489e697eeb9c72abeb0\", \"b10364b94eaee7360cc176a6aeb58b3c4e8c3335e3cdd2df2542eef1d89c734e\", \"b2a248b38d64edb39e04f59a7307735013d34c8056df5bdec012fb8fa74cad26\", \"b512a5ad2b33ab1b74e21ccebda05cb80469590934f2c634986abf2503137ca0\", \"b5517f8c15daa37ddd0cc90497f01e2a14eb3b3c730beb87ad6df7eac8110b4d\", \"b784739fd36101dfedf98bc85b0340cea008a2e8577ec5672cae3d7bfac97acd\", \"bacd251aecaed03974a8967d64e5bfd531027ef999143e387d2711de233cb50a\", \"bb8056a12085354f4a8d6a50dfa3ae7244d79436c953169d98229c7a7be39f49\", \"bbe06ab7b553f803a5008cca6a89e5435ca0b867c5b2dbd475e1815065e8852b\", \"bc8119e0dd642404b902bb2c4978d0d66fb30c535fcf5b5cb8cfc81b771b5846\", \"be93b39a60b64da3995560d2613c8984aabdb29d984aec443549993434899412\", \"beff471a827566ed2960e978ded2f5e792af16d9d9eef705b81ac1448cf009c1\", \"c0e14c41b198cc444da334dda223f1461ad3fdf9725045037a1b403d184a702e\", \"c10f67dccc1cc8109644e9c75f06bfb0041f27e349c8b20ef21505c78dbf6015\", \"c2303c2d115b0d02a4f6600966ee4129e0fce985c5c9c0b2dbcb20cc8b671dc9\", \"c282aa610c729bed6cb8fc2b215463396bc829d9c2a58c413beade91897471fe\", \"c325e249789fd4104eb85f59740965b32aef42c4fe8874dc0fe9265bedc72228\", \"c370749e3b611f84ee88671129f3032ea4a2a7e5484efd2a11ba00654a7fe0ba\", \"c3d1bcc0ab7cc82d28442ee46e39463ffa14c329baaeec539515c654454d00d0\", \"c45be68861a61b4745c51fd095c33b915acce79a74940263f524b72caabea940\", \"c4723e7ce0f2de8d02abd2fa8923288e3d30e5fec869a7adc7428923c7734f33\", \"c47a062a74b11a8ccf4663e76a7ec43c78f7731d503408fac7c02454d5b96e0a\", \"c670eab18a2ec206a829869a11e2df8c4e9806b93241e8ba281961846eacb538\", \"c809a44248f0b8bcbce6ac41a92181646bef6cc07eb0b95e5be443339c9f3afd\", \"c89a66bd519f8f1ece2c050afe711a4b7d8d78c07a61ef3a13973a6c9a95bdf6\", \"c9117115c404c673f261c72af31daab9436579743cea4d8cdc8d7a4019e0f8a2\", \"c99b38ad5d76ffef9fbebd2978082a7f1bac42aab87895578b0f6c065c4812b8\", \"c9e806ca00172c14abad739160f250427bf6c6f52ef59f41a365973d7b63799f\", \"caa45fb342118e4116ed23d1f0e2c90650345cd52666534fddfc3d5167837e29\", \"cbf8136f4c9d695fe25f109ba80e628418632444f07c2f056cd2c7d91b38bc10\", \"cd0d0484cb8a22befdf47f879a08c58d9b0e1819e31e7ad12a9e56b81a444791\", \"cdf74c9aca42a99aed674c630166912dc7fa1e0784df8c1fe752a6d6b69ed350\", \"d372a8d28fcdc3b9a41ca023c63a680523763ce200791916766e358c1cbe562a\", \"d399c431a96d38f96a4096751a3541b4125c93100f8ea6682629489ec5270572\", \"d3de711ce0a6a05905ae757f77c561a44ec59586a4a57f1914fdf0a6b9f848b1\", \"d47ab98d248cb9166e71adcd4f8f7c37eba18084e962be4178483eae1279ecb6\", \"d8bbddee971ff7c981c8571e5574e9c1d6ef67906d313cfe568e68d2c5e72445\", \"d9618f4384cd9275d6e8175407cc419c79d07a2cdd8712079c2ef070d22ab048\", \"d999513a121d2455ad011978c9660a312588c5e5a2811669877f824bf1a16c1d\", \"dcbd866db32313f298fde3a46147b583dbf3d448be1ddeefd4f639077b935607\", \"dd1601e843b9b6a390bbeb3d7fe0cfd6539e8ad3507001fbb5d5c42b7ad04fa8\", \"ddbcd948e2aa24edb1fdf7cb4c2ec3edbf1a4768a58a1531e1c5314e4ba55d7d\", \"dffdfc9e22ef53c9883a4b84260faa951051a189ef510919f721b8b81ebb054a\", \"e0039591da9eb93ab685960c017774145679d558ed0c24c3841727b7e9cc97b2\", \"e05dd3bc53653914e96f87304ea8fb6cc2bd8d0ea95ab1d58509e1c7a973b63e\", \"e16510dfb7be07f2d9dfc7dc153a969013a3c2062cbcce54468a763c3da898d6\", \"e28093defef840c25cf47bbfac57c9013b006c8ff1ed690aeeb5b4a977e05824\", \"e2ff691d68390d88d6d6c6d3299af0bb81f7a41e9fd36e4789b2e3d1a981d16e\", \"e32e9dfe202250bf43bfb9a5db64c09afd207a8a2e046ea65b021c01702c8531\", \"e378296dfb31feb2bcc2ab5b41e5a7909ab76dfc1259b811b5771c415942cf6d\", \"e7a8537771375b0585afba6117d86ea18cc0475116c04c877f6b2ac04a762eef\", \"e8b1aa1c87344c18443ad2900b207e74bcdfc5feaacc1ee0b92bae722af329c6\", \"e8c457b57f23689cd35ade54d5a72174bc295ea109df4a008a4cdb35dd4a3747\", \"e9119182859967f164f3c01b9cc8809861bbd253404c653c9829ff011897b8a1\", \"e91361115163c2d710496e1fa18cc9eebf20dcc4d06a1c090a83b05fab4c2bde\", \"e9bf87537ecf618ccd7d811cdd97706f7d99c35914abba11339a542fbf5d3e7f\", \"e9ed71d51cd4152340a5be47113360f2f85ad467d54b3f4200d1d30f571e891a\", \"eaecebbba53f823ce6c475bfe6941e101e4bd6b53ff72872d3c0a9cd714502d5\", \"ec5c2bd29db94e89e5bdb2730159ee0bd6632fabe17e56cfb6c12186ad624a25\", \"ec6bf57702907251fd7317be0f25364b29b8c2fa337fec0e24392835a413ea09\", \"ec7cf2ab1c70b78ecad01cce7d1c3fa014720780d3dcd8bc405e6ab10bfbad10\", \"ed1d8ea90c4752fb408855daee4a9fa8f90afc2944c444238cd70d973982a3f0\", \"ed49fc4715e7fa6bd6c741a7d0d8884945b4d2dfb08556affae5be558e596ee3\", \"eeee41f911986d2db24812572fe292c5ed0bacb081a2902ac07841486e010a67\", \"f2df57f70744f73cf179553229e9c12502a47c52553cb2a793cff58725319ee6\", \"f2e837424cacf36a6f02adb7329ed8f4a8f0a973aa2dc4cde1f01dd74c9243aa\", \"f471de63e6bda16f480eba6467ec5c827bc35dfabbe6b75c708b93864317d766\", \"f66ed939854dc32ced5d696e46a48711473bcac83954ab46cf4cb3bcccb07120\", \"f721033fa4bca4d178f9a3a0911a525b23815a20aba3f21fcce538463413ab46\", \"f758d9a99d1a20ebc49c805e72850d1965e7ba6f900a950a53d667e8364b06a8\", \"f7de5a06e0875f76ec33cc7ed7d28193344682f6b624ece9cbcc31f15cf76593\", \"f860232f3c17e451910a3128ea09ecbe2df0419ff53cebd639ac96588a7be72f\", \"f95ddf4cffd18a2c81ee73bd70b194696b05b244b1c3a646b002585fb5d4fa05\", \"f9cdbc770504958974652efc1d616c013ca992990ecb047815d7bd9eb69aab77\", \"fa646d472fde89340433fac18f34b31d448d0c3307dcf27255ba4cbfce929095\", \"faea32276ecd0db773e3e86d4546e32b1e7a76294e67b5660b1219fc30e1ca92\", \"fb7d81f81bcb3c5487430fcb9f805b71849f6541c493534bd8b5ce9dc19bf406\", \"fbb5a5bbfec2c3845c6f5f4cbe16229e9e63486dd85dd5f1b433666270d13eab\", \"fc9ff99b2ce24c862bca1039f30294ef907cbdc0a7f4fbab3a07f623092df4e2\", \"fd386bab201c0e6b48eb0ea18f7499f8a6f88d704f9925b34ebd70fc36b4e3f0\", \"fe662fcbb11305376291bd94498e7345edb254575e9d5492b2c3d816c8d2bd6d\", \"febccfa732cd7a1ba30c15db14abb8977e51b3651a63663793e848f4d3860171\", \"ffb308ad5790d19e02521625cc6e5b71d4ddf9891f0b0a5b0b24cc79558884dc\"]",
            "registered_cells": 12,
            "registered_roles": 120,
            "required_cells": 12,
            "subset": "U",
            "valid_roles": 120,
            "value": -0.00498113537826134
          },
          {
            "comparison": "common-K11-PERM",
            "defined_cells": 12,
            "distinct_query_contents": 18,
            "distinct_query_visits": 288,
            "incomplete_cells_make_global_NA": true,
            "metric": "overlap_plus_soft",
            "query_content_keys": "[\"https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP\", \"https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching\", \"https://en.wikipedia.org/wiki/Computer_network\", \"https://en.wikipedia.org/wiki/Domain_Name_System\", \"https://en.wikipedia.org/wiki/Hypertext_Transfer_Protocol\", \"https://github.com/RakuLomis/TrafficTracer\", \"https://github.com/numpy/numpy\", \"https://github.com/pallets/flask\", \"https://www.bing.com/search?q=beginner+guitar+chords\", \"https://www.bing.com/search?q=indoor+plant+care\", \"https://www.bing.com/search?q=network+traffic+analysis\", \"https://www.youtube.com/results?search_query=astronomy+documentary\", \"https://www.youtube.com/results?search_query=bicycle+maintenance\", \"https://www.youtube.com/results?search_query=bread+baking\", \"youtube_video:R6MlUcmOul8\", \"youtube_video:aircAruvnKk\", \"youtube_video:aqz-KE-bpKQ\"]",
            "query_visit_keys": "[\"01ceab4c5783ba135d98ce429b137a015a224ed7020c0bd2aac67687fa717883\", \"0218db68cb50cbadd52e943b3a9bbdfda5fe1bb5c04ea61f4ddaee7790ab08c9\", \"02cb1aed0552f0489f98e3c034c7d4d3f77aad2f12516350b033401291856de9\", \"034b1ee007143c0933d70bb05dbbd48d8c4ba33966e2d6d1d8b98de3985231b9\", \"03e48f50073a691e57a8bca4d6204ff11003cf8daba604347723ce4161d15a5b\", \"03fdbe6b2cb5688fb69e96fa69c0f8003988c7fcd7ba0ca348cf1cf10aada81d\", \"04f6218e09fd4953a2a792846d431027ce994c4b2505002b8e90bba01f974d2d\", \"077170cd95f7dcc8c9b51c1b5f0c87817e9474be613e917c178334a74ca65a2b\", \"089baaae46e23f1ff4774e2265447cce3e7a4ad08f6442a28eb5c60349898ccb\", \"094dbfe0d05648bc8744f3b33f0d98bbe3cfe6672e7457e5ec019c2b9ff88351\", \"097824151132eace7b3579e9b6cd98f6c187621658288bb9e6e33b5e29fec966\", \"09e3715b11aa044c3f8610bbc3de66735330ca5081e005a435c2477a09948edb\", \"0a020076f207e8a4052c2d33b21e3ef4398e5d89ee05712f28c592fd51e6f178\", \"0a602de92783dc9b9d08c22db2f1ad723992a2e4ef0ce03cced43b6956bdecfd\", \"0b6bd7cd8e114d64384333b7c7093af3b7b2df880a0d95afc74c26bc75c5cd7a\", \"0cafd0d377600dc90f3261dcd839a56637dacd438322ea5275814b82c0199de6\", \"0e1e2eca50e9ac747fa94a81106095470660e5798e743b17e1b446d1b41f764b\", \"0e530b9ff3304a3e9b81d99e679424c896723477018a504d06fb64ac251519a4\", \"0e6ad5541cb9fecfb5ce6041a865447a485db707b658504bf259688f62b85e06\", \"0eb44ed797ac04ab27595239f0fabeb8547c36a600fce25a3f7563c7d2453518\", \"0f2021b871de8704c9942d095ba7a93d3095ac3fc430b98844c633d03311835a\", \"10086ed689855734f58cc031cc278e33019188fd8ad2a9e98e21b9aa77442b63\", \"101921dcdbfd5e96b24c01052659272b06f18b55430ef510ded00599c2cd19a0\", \"108ac73eff564974494260086b45ca217bb579dc68c6aadc028cfa2a449dc092\", \"11b83a9973221fd1e2d948f3904821f040c46c208a0212e8e4caabb43ff84fbf\", \"12604728e03ee53d34fe2cfd228521bfb2439dabb8cc56dafa207010a41c6314\", \"1325bc420827cf0959124d13ca1af08dfb793dff7a76f5b55e36f3d243abad64\", \"1394e024aade3927a36161e2c1e2f3c14f9f492588602e0438e8cd10003752c3\", \"14f8a5aba501eba0842d5d98da622700322fc51e0dade1f5e83391370cf4da1c\", \"1634019731575933d2567b238994137402dd8a362f3631960b328691c0dcf286\", \"166c37c8983cbd70511eaad6ec9b3ee169708320998dc5f25106f5154b3a495c\", \"172d3a47664101436803c38a3b5b740aad4e0622d48a332470c65e56912ca706\", \"17456aa6698e1f2804d74039521aa1b4aadaa0b2d4a925d9bf371f8b39b1fd96\", \"184b7e5e500921dcbba3787b654ca9d2e115e2e0d1837d3705e19c12c346503f\", \"19b2577becd1f68d8d1d5557aeca0d38e1dde2f85928541d352de4be7beea6af\", \"1b9c6371a19deb0ffaacadd6bfa556eef68d357b2a7b524ceb46c6a8f1ad46bd\", \"1bf5de3abc16199efd9572379cd6d8e2b5807a61c56162f34a7514efd9b53f31\", \"1c123979e7186c5cfa19b2bc7aaca6d0bf42269ee0816e087d052ebf2f91a669\", \"1e7b90270e34f6e735884d1f22c90aa66083f24fc4ba7575762c935199b9c71b\", \"1eb0cabe10713af70a38b971b9825cbdd11d8cb2764661ffffae7f7920cc1aa4\", \"1f460f2f39c814983d8ea22c856c2c4de4cf8b14e7826d9378b7b1697f7dadb5\", \"2159f4abc6adc66604363606709b3a42765cabf7e2dd436c809e61823f1d7313\", \"2170553211c2b58cd8d8eb2ac913ce20caf215bcc0e988457bd7c92dfb098cf4\", \"217ea5b666abed4a15073ae4fb796d4e89e3a9ad3aba004f5376d4ba0aebc8d0\", \"2293b122f1981a8eed7ad0cb719c484b9b665eee507d39682cc270c0291250f7\", \"22fbc434e6f0515626132f9cd25f484526d31ea1de7b085d91b238d1a83ee60e\", \"2318a3c9d359abd3b1ceb36174e9ca4bbb673b536cafffaf315d46d99d834a0c\", \"2415fc3671895e4cf3cee65385729865e0558d7fa71159f119338fbf85f39461\", \"24741bab4b168eda5c4f4a41255f3ac2ca0e00f0a7a58864ed22d4d722cee978\", \"24b83b01e4773737bb4513ec9910d3881450af3c8b8fabdf75a234d649af36c9\", \"259115fcf879654711a29d47808f49d009cdaba153c3e57e7e7db351bd318ced\", \"26e28e44c399400e22dbc81d37a83c4a39f119dd3789adda0d65b3bfff925e39\", \"2789390ae9eb61b5796ccb87e79a9ec9be22965e959f37773e28a64d9f9a1bb0\", \"28b95c53e8c444954b4317c16f219ea5aecdfd966962b181b544682a77cb7736\", \"29b4079669d146fa9db8264a0e36d2aa3a12793dd26456cc30c4c78b15feca9f\", \"29df93c487d06321a2afb866d9aeba3e20d9d0ff6b07961b5d96906c3bec2b1e\", \"2a8cd89925653cf6db22fb75dd26b5dff0d1ba038ce826ac2c566aee9034dd96\", \"2b735241e908e9f706725812867cb271759979b20c7bcd09bc6ea5881b99a6ac\", \"2c8dde7866c6934c6c1862a8b00bbfba7470aef7a1493f5b461d3b63c490f72d\", \"2c9036115a714edfe3b62b6678f170363f7c63eab074235d552b647c5606e062\", \"2f17eb49279b4c49ae603198eb0950db0b2c5bd2f32ba8695c838c501c85c6e0\", \"2f7292a73f772499336f727e4fc8c4c06afdd97897337510463ca82c21893068\", \"3002432dca98302bee87cff7af73fce29cb999093d4383b33c586b9eb2545035\", \"30441de7fbfbf994f0c221107dbfab0c6d9a77532fb23fe24990c09151b17811\", \"306ca36fc450c34560daed2b5808a02d22e96d9f4d7098e6010e78943ca39d8e\", \"32953b7e21b14654c8654da21d2a0d8a807825c4e0c0d122fd8e55adffc07733\", \"32ab15bdbdaa8b55bcfd1af9f6946c09a2b280b60c509c922df2dbf8d3d23769\", \"32b73a4edfbe535a6430aec8dd7f595cbd3e7ec61f0058815b6ac8f0274742a1\", \"332d2d24f146b10fb7948a7aaaa78c9626152d2ff4a55c68aa90efcf42ab7b62\", \"3362b6e112496be290438fcaee34df49a0962aeaaf616ee5e4389ced27bfab51\", \"33c13df4c8b16150deec2519baaac73848a081d8d9d3d30dc6d4e09108769d19\", \"353eb838ebd19c5df593b9f678706bdcd3cf4a202c14ab2d134fff1bcb5d2a2c\", \"3631bb44b4a11359468ed8ba84d826e8f73163dcdbc103ca1ab601d32fbaaee8\", \"37434cb220c21e202e0f093f181e5ef84384ffdd3f270f712b75694ca560608e\", \"37c6d3ba31b14a2db860e0e2af4860e52bdbcc2be5681dc79b1b91b64423f13d\", \"392ad04c94e7db2f8bdfab2cdcc090aafabb9329d81f4e0bd2d8d4a805901d23\", \"39b7a953b7c78dccdbb906b3ee3e7fe92f2ee7c16ff759d4bbcc37063ddef2b0\", \"3a6841d66e5bcc38cbdb4dd9b3e48868c265863b870d149ae7142a6e0e0b3b1d\", \"3aae47d5da95aeba1676cdc85e8f92ce59bd43a83afea11e99a2fb1f4dfcb10b\", \"3af3a6b6375d92dcca807f923419be4e6901ffed878c7b3dcf40e90822fb15dd\", \"3b24a8bcf94b811803e7154d06cd9ddf8966449a5230cc70d0bea89c4b462ef6\", \"3bedf040f5dc497f0d316741947f580abb54a78a126cc31ee3b81fe0dadc3d06\", \"3c06695ef287fddd9b969f80e321c3179adbffdfab8f1d00a00e07295eca7771\", \"3eaa4a5b900f8196ebb343cd1ead21fa384653dd2f85c3b61c77a7878f03dc79\", \"3ee7bffab79b8c95908a65d32e086b840b9faf9ba4967796990a48f37466b5fd\", \"426ea772de918c9cc333204bd9616a6d8d56cc4a070c6850a8f36478237a3bce\", \"43160ed62740b0ab71bc40ececc6c8c1ea3c146651e8a91302cdff1b1d7d10fa\", \"43737f75a3793fb71ce1c1c8880baed0dc4ccb0d8394bbd7dd25e30a087cfafb\", \"441901771c5eef457dd670657e1137efd538e177240b7a54db8bdb8b7eb36a7f\", \"45a7e41e3c2fd72afe000cbb5f10be00ecdc1055d6ed705e4d61c31aa2ccc601\", \"460f2086538d0c4a759b54365ec5a263447e39959e4e5a11e7a234b851437933\", \"4611850a2140569da9a5c0011ab11b7caf40e5ba05e8cbb5bd499d7f0cfc4ab1\", \"493056923975be9b1da935901c61f1dba297f37d1ed820e42ad2a3a36174fec7\", \"49e698974df89dee35c3c85c85317bebab065faf7b47aac0ad36e2a1ebc24440\", \"4ab2020d0f4f42ce562356a5bab499a6b6668c93a947660a3825c471e9191ce1\", \"4afae3e02f075e01bc895a98be42a712e83b0f699d3cc8e3e0b5640b65065e62\", \"4b1c2c875c1cbebdaabd470e8dff4f9902d6035fb2d111a37c6eb61f75053c33\", \"4b7fb8fd9f18f9581cd780b23768281b970b2374e0801ed309583b727072b64b\", \"4c72aefd42cc438eea17675d3354ca4f9f696b531541ea631409e5aa9a9f8bf7\", \"4ef83c5635167b8f5a765861be240459ddfb4e2fd8707e4e9e5e47bc30cc93c0\", \"511d8a44bc8d409a91d1766a23957e644c3b6968cbe27a5b3762d58c3f948abe\", \"515774370522147f9ad92192eb2f677da899b685b13c320bf35b8c4919597305\", \"51754b5fe5c40536078e00bdc91b9c64990c9fc28f92389e145dca2498aebcce\", \"52636f12398c656a9f800ae26e57f9cdbba4fd4ffa6d7f25c0a37e1215070609\", \"54c7964c596b038750521f99900e912db74f4172fd6d6e633a6bd4624050847e\", \"584d862039d600fe46a23716c03c64d8611a78b337233dff4e0fc6377b9263df\", \"590ed0ade3d2a629246d430c0b68767a686804e9cf7ca48211b5a09281f56c0a\", \"59b64bc4aa0ba59b096e6b52642b65e3abe25af4602c4f97b546beccdc467787\", \"5a842dda3cf18ddf896ca4d8e637b8f1459047cfd44a513aa2228e5e3efd43d3\", \"5b142b5149d4322181a1ae9fadbdb41c78ecdceea46e19baa7bdf0e824212602\", \"5ba852c8956b341042eb5f0e78ceb0b69573e49f2aeb1242cbb0abecb9528b75\", \"5be12e5d8cd75a5930e6e87b4f67bc6ed4f2824d015f93555ca2d288b8e0db9a\", \"5c394b7d88f69717cb79979cb71ae78a3311ba3b6613cc6a6cdcca8bd4d3bd03\", \"5cdf858af18fdb3cec274c49e89ae606207080e893df57deb423812e5d2a4a8f\", \"5d51221420289bd5177b35a3e961b6a5f7f41cbf3b2b5fb773f94b088ae01466\", \"5d82b5803b3254691537b4825cd68a354c48151d4e89ed7139b4df6f09c5a56d\", \"5dfe8eb7f4d5e472b56ff873f30eb7d0848c08ae40b604beb19087d1790a05b9\", \"5e1fc822999060348a6f9d475caa8be33bcbb0d097a5d9241e386d22d586fceb\", \"5e3c484f7baaf2f6b06275b67dd29b2a0b331f149523c75f219711ec4d98cb06\", \"5f29bcfdde68207924b46e77ceaa8163086bb9697e6634f00fb96b0acf0be2c8\", \"5f4edb69c1ea2484f6cc929761dc84a504cd7e2da144b6fd3dbe9ba8639d9ceb\", \"60c7057d8a4285d5c67b9b513cae1c5e6c35045c32ca3a08bbf6d27396312a49\", \"6130b2dbdb7b0963c8d56274216d8758dee42c6b2c2f8a3cef4841547d5435f7\", \"61d7ab1a9d0eaca9a7e7f7d8f7e4aeb91a570e69be05e46b6470ea379167fe28\", \"6362b87b1124a02ae56646c385b17582f7b5c0859d2ffd49f91074f56a4586b1\", \"658726878e21c97d2f60f415149169dc8a70c07b63cdf1ca33534f7ccd39bd00\", \"691e8c5c7fd9ce5baf78e594d4de174840fa73953f455b19b63e8b8b4cbdb1dc\", \"697985f3845457109f9d9b58f8d88f43e4901c877c706c46618ab6203b3be5b6\", \"69fe837aebceda2b958fa2d95e0c8ce64599cde0629690653923a9224ba00989\", \"6b76bdc70471d6950cbc3c66df8981f2537cfbd2a33b0eb7627804897b485158\", \"6dacc1f7e6649622efe348dbe59c4c2ddb2b205bfda1dc552e4fea9eea2f1bb0\", \"6f0a0cdf755b08308f82faa5744ae7ae8a723590a720716b697c045542859266\", \"6f1af5ab15d43e5010e58ffd76336ef2066f7b0c0ba6026ed77571733855cd21\", \"7045d33c6526cefb943216369bd3cf1e762a88af76c158b5362c67edc07da93e\", \"709454e5312535c76f46b23d7499b40234e5cb7edb8c9bdf57944078c54499ef\", \"711eacc87cfcbe1907c4843dd58edd81ea71b8ebab7435179150f8d6c882604a\", \"71ae7b0c146ef99163ee715ba6d5425022e2c5ad845978d500368ada1d892433\", \"72a3c51e9ad8d8646fae4594c7d12187966a8a23d83ff5e7c40f17b2217a219f\", \"7305634a9d3bd5d152c2354ad008cf853e80d982a08ca0f3a5d02dff05ffe782\", \"730b8f98be0a830dcd8b7871619b4dc685a52baa2c260d8eb753a6fae09a24fb\", \"7402068a7f923b7546a83b81ba91a0dbdd090ac5b11cd6b22e0c71fa25951c24\", \"75d85e53b5be5d179b993a5261fe9ba9bf0d55c8be191cac9c33fc0f060ef4b0\", \"76c1539546d3c0b2c714e8b00ac6a0893b4d398e301a74abd96c8a6172009a86\", \"787fceaf7992425c446f1bd6ce8082f73d95583935c9db957caff57e943e194b\", \"789603868208cc7e4eac3a5b0257b0c622dfb96bdd16626221196ea1bb2649a1\", \"78bbabe91de1d0f923afb15479220b666b4834b86a6c6adf6633d53043ca7c65\", \"793ba8d172b789f6b6f770d136043f106a17fdb37367c7ce89db0cd9c2731c82\", \"79a7a9d5d495224d4662426b7de7983e773e2aed2df1ecfec214075d1bb16719\", \"7a27954d58bfa35291abfa63b169d70409942db6b6f854bd643be4e352c520e6\", \"7bfe8c68ef91ac8dfa02013c7aeee81a71283c264f6a88e130980a8b9fe6239e\", \"7ce780de9bbecd4cad15f2a3539e9cf243e576eebf398f3891ef57bf89d0e5df\", \"7dd9515d28a76e0c5af7e2fd38e4d2aaffa3db5730975172ca481531229b6309\", \"7e6a0eb5236092a0e6855b6c75c47c413830143d375653733aba24c5eda6267c\", \"8016c427d9ee17d942c291d6dd90bc4fd6aa1dc7af17d69edea0e179ed450e97\", \"8042bdb1605c11cbb9a3186d109e3a3e3b5af17820436213a8ed604f169df702\", \"8153fe5bcce7e058247fa5cbe7150de55c12176c75c2d1ac0eb671e19283d1cf\", \"81a1b43b15d8b63a6589cc1d4a2712fc0bb5fcb5c8db10334da3c6c1d83f854e\", \"820ce2c336f2290400d271068f999e64578385764f78120621047eca0b709b86\", \"83199c834d4ec1d845025cfc05367d8f1dd3a04f6ce2cbc98429f29f6be95fa8\", \"83a3e5fe4f000d0cb22b4711946134d4f3390f31691ef86f27f3ba5cf570aeff\", \"843b8aef1de4f7c0498197359fe003dc12c285e8386ec76f858c45d2999e9893\", \"867d5a8ea26b2b464a19f6355aa2c84c0d9a2f365ccd1445ed9a2245064f0455\", \"86addc30389a04debb31645a8309c03ef15c0261ce534e183950fa3b1bf76315\", \"87a83fd9a6e3d0470f161ef848b4377cd75438a5a7521a73371d8276c404b05a\", \"8878778a3182be756e5f8ac170cbc7b901da83ccb95b7ba9b8f19abf91c6edc9\", \"89499bbab648577e922ab7e45cbe74f7a96f35f5cdd66eae397ca2772435861b\", \"8a550791c87e3163d3329d4032debcb3bbf5dc4d6103ba577b564681289aeb8e\", \"8b738bf2b0f501e0ad39e5fe8d9f2ef04a5314bacf2007bbd55c63b893676a58\", \"8c4eba0e465bb789be851aeed06b377117475aed0de2fe791623f1a02f191904\", \"8f60b3f1566304f0cb7415879fdb201dd381a1a9ddfc4e7462734f60053e0a42\", \"9068de0905bbaa8bbbb3a49d321aab90ec0e741f82e57093a04ddc6d9f8256dc\", \"933e43144f8c95bf293056c09565c6c5717ed0f06b9d88fc3c97cc0598fde1f3\", \"944c4a927314fa3a61b3cc67bf1c32ae817b2d7a3bed3da16f17eb6812a0912b\", \"945ece3d7e910f1eb0cfb383450385ac57a8c96734ac31b8d2a26b4db514d8c3\", \"95c52536a6cef94bf9cb6ed94352e86dd69f0ff955245695fb9fae78fca506ff\", \"968331709dcab3c2bb5159d3f80a0b85622712ec5732e53df45ed9c4002b07b3\", \"985dcdf60800d67af460706683eb00add03ab4a14b16ccb039125f674ebb4ab1\", \"988dfdcac6a8a6f9aff4c629dccc63a136e8e1671a0bae38178e1f04218e8123\", \"98d1a53787b5ee7d47abaad5039563a121afc152c7acc772e0d45cf5974c8ec1\", \"9a544ffa9830b9c9c504f2379e79d1325a7c8d3a472b6f5c8d5597f66b4f3556\", \"9b53fa4b136ac41d748042d5a759f3306bb289d5ee21172d94f810a78b98fcd2\", \"9c04c72613a8ba804b833fad62273d426914ac9a1434be8814322d53899f23c1\", \"9ca5c72f04bb1d86611dd194bdfeaed82464928102fe1a797cb0b916be5fb5c0\", \"9f7050e01813149524f8065d77954911819e923adb1b19f608a2507532a33a23\", \"9f79b8a6a2ee59c0a017b1d3977d3606d1fe893c0bcd64257ecbea696fcff3d2\", \"a221adf80286d7ea82f9ec0b22fbd80d0a65b9f286f21ae6d11dc7f82342fec9\", \"a39e88132ffa5c0e23c656bbab0a092d7edfda923040fc1b8ec025f6b9a7f509\", \"a439937ffba2fb64163110378955cf8115c55ef3485f531465a8832e2d89b0e7\", \"a4efc360c31579f5e9116a29b9c94519ec82766ebf98321cf5e63ca2e015653c\", \"a58e8e02465cfea7b1b4437948c24f5f2e4e6190d0484e42c3f34b333c6ac13a\", \"a5c1c7a1eb6fc785d86b3b1745d3786114d25556f9e99ca60c047b3f4b641f7c\", \"a5db0784f1e4a5f093eb58fcd7133ebdf379d0c2feb041d9ae04a02af5d8f37c\", \"a6602a239d62a3ab097bcf98b066f0e9926b84b1c618e93287b5c6fbc3b214a1\", \"a6e0e9a6a481336f8fdbbe01837a0692b1938ec21eceb304a8cc76c2e10f3b26\", \"a727b866883542ec7e613833cd53dca26c81e6f6a6512646f373693e38151eac\", \"a764cfde23ba628d106a4de7bcc39f2e349ce99c2cffba2198ba027e7a83671d\", \"a7c2a49e8d8a6d4e194855b5bae0dc03e9f22b502dc66d44b029b7d754252839\", \"a96bc6cddb9b790e88b26b3e549b95e4f6d5110857ecb4c7a41f45b421e13c13\", \"abfb378776fa8db68e5e8a4587dacbc37126c58f4852ce89f19a432ee30f4558\", \"ad759ac53bb46a5271910596c4cc384084ce1af56ec693f789a20db1f39c7a31\", \"ad96e8d0e936853fd1a391f6c5a50236dc623855ec347497ddf7683dca4cd3b5\", \"adabdd127e1eb05d799e48580bedd3d0db14167a67a9cb7a55760a342eb3e0e9\", \"ae3abb53e14c55ba328c71123182b3f3f43ae1da3dc3a33adb9ffecdbce2e5f1\", \"aef9922879ff80b7a42f112b580ead2e63881daf0cb114dd25442a7afc4dddbd\", \"af52608f595c77a9e25278375738c4ef448bb539fcad5d1ff00f3e28e9fb3ec3\", \"b00a157fd65c74d98e00c7f3a2c963fc3c45e37d2fb50489e697eeb9c72abeb0\", \"b10364b94eaee7360cc176a6aeb58b3c4e8c3335e3cdd2df2542eef1d89c734e\", \"b2a248b38d64edb39e04f59a7307735013d34c8056df5bdec012fb8fa74cad26\", \"b512a5ad2b33ab1b74e21ccebda05cb80469590934f2c634986abf2503137ca0\", \"b5517f8c15daa37ddd0cc90497f01e2a14eb3b3c730beb87ad6df7eac8110b4d\", \"b784739fd36101dfedf98bc85b0340cea008a2e8577ec5672cae3d7bfac97acd\", \"bacd251aecaed03974a8967d64e5bfd531027ef999143e387d2711de233cb50a\", \"bb8056a12085354f4a8d6a50dfa3ae7244d79436c953169d98229c7a7be39f49\", \"bbe06ab7b553f803a5008cca6a89e5435ca0b867c5b2dbd475e1815065e8852b\", \"bc8119e0dd642404b902bb2c4978d0d66fb30c535fcf5b5cb8cfc81b771b5846\", \"be93b39a60b64da3995560d2613c8984aabdb29d984aec443549993434899412\", \"beff471a827566ed2960e978ded2f5e792af16d9d9eef705b81ac1448cf009c1\", \"c0e14c41b198cc444da334dda223f1461ad3fdf9725045037a1b403d184a702e\", \"c10f67dccc1cc8109644e9c75f06bfb0041f27e349c8b20ef21505c78dbf6015\", \"c2303c2d115b0d02a4f6600966ee4129e0fce985c5c9c0b2dbcb20cc8b671dc9\", \"c282aa610c729bed6cb8fc2b215463396bc829d9c2a58c413beade91897471fe\", \"c325e249789fd4104eb85f59740965b32aef42c4fe8874dc0fe9265bedc72228\", \"c370749e3b611f84ee88671129f3032ea4a2a7e5484efd2a11ba00654a7fe0ba\", \"c3d1bcc0ab7cc82d28442ee46e39463ffa14c329baaeec539515c654454d00d0\", \"c45be68861a61b4745c51fd095c33b915acce79a74940263f524b72caabea940\", \"c4723e7ce0f2de8d02abd2fa8923288e3d30e5fec869a7adc7428923c7734f33\", \"c47a062a74b11a8ccf4663e76a7ec43c78f7731d503408fac7c02454d5b96e0a\", \"c670eab18a2ec206a829869a11e2df8c4e9806b93241e8ba281961846eacb538\", \"c809a44248f0b8bcbce6ac41a92181646bef6cc07eb0b95e5be443339c9f3afd\", \"c89a66bd519f8f1ece2c050afe711a4b7d8d78c07a61ef3a13973a6c9a95bdf6\", \"c9117115c404c673f261c72af31daab9436579743cea4d8cdc8d7a4019e0f8a2\", \"c99b38ad5d76ffef9fbebd2978082a7f1bac42aab87895578b0f6c065c4812b8\", \"c9e806ca00172c14abad739160f250427bf6c6f52ef59f41a365973d7b63799f\", \"caa45fb342118e4116ed23d1f0e2c90650345cd52666534fddfc3d5167837e29\", \"cbf8136f4c9d695fe25f109ba80e628418632444f07c2f056cd2c7d91b38bc10\", \"cd0d0484cb8a22befdf47f879a08c58d9b0e1819e31e7ad12a9e56b81a444791\", \"cdf74c9aca42a99aed674c630166912dc7fa1e0784df8c1fe752a6d6b69ed350\", \"d372a8d28fcdc3b9a41ca023c63a680523763ce200791916766e358c1cbe562a\", \"d399c431a96d38f96a4096751a3541b4125c93100f8ea6682629489ec5270572\", \"d3de711ce0a6a05905ae757f77c561a44ec59586a4a57f1914fdf0a6b9f848b1\", \"d47ab98d248cb9166e71adcd4f8f7c37eba18084e962be4178483eae1279ecb6\", \"d8bbddee971ff7c981c8571e5574e9c1d6ef67906d313cfe568e68d2c5e72445\", \"d9618f4384cd9275d6e8175407cc419c79d07a2cdd8712079c2ef070d22ab048\", \"d999513a121d2455ad011978c9660a312588c5e5a2811669877f824bf1a16c1d\", \"dcbd866db32313f298fde3a46147b583dbf3d448be1ddeefd4f639077b935607\", \"dd1601e843b9b6a390bbeb3d7fe0cfd6539e8ad3507001fbb5d5c42b7ad04fa8\", \"ddbcd948e2aa24edb1fdf7cb4c2ec3edbf1a4768a58a1531e1c5314e4ba55d7d\", \"dffdfc9e22ef53c9883a4b84260faa951051a189ef510919f721b8b81ebb054a\", \"e0039591da9eb93ab685960c017774145679d558ed0c24c3841727b7e9cc97b2\", \"e05dd3bc53653914e96f87304ea8fb6cc2bd8d0ea95ab1d58509e1c7a973b63e\", \"e16510dfb7be07f2d9dfc7dc153a969013a3c2062cbcce54468a763c3da898d6\", \"e28093defef840c25cf47bbfac57c9013b006c8ff1ed690aeeb5b4a977e05824\", \"e2ff691d68390d88d6d6c6d3299af0bb81f7a41e9fd36e4789b2e3d1a981d16e\", \"e32e9dfe202250bf43bfb9a5db64c09afd207a8a2e046ea65b021c01702c8531\", \"e378296dfb31feb2bcc2ab5b41e5a7909ab76dfc1259b811b5771c415942cf6d\", \"e7a8537771375b0585afba6117d86ea18cc0475116c04c877f6b2ac04a762eef\", \"e8b1aa1c87344c18443ad2900b207e74bcdfc5feaacc1ee0b92bae722af329c6\", \"e8c457b57f23689cd35ade54d5a72174bc295ea109df4a008a4cdb35dd4a3747\", \"e9119182859967f164f3c01b9cc8809861bbd253404c653c9829ff011897b8a1\", \"e91361115163c2d710496e1fa18cc9eebf20dcc4d06a1c090a83b05fab4c2bde\", \"e9bf87537ecf618ccd7d811cdd97706f7d99c35914abba11339a542fbf5d3e7f\", \"e9ed71d51cd4152340a5be47113360f2f85ad467d54b3f4200d1d30f571e891a\", \"eaecebbba53f823ce6c475bfe6941e101e4bd6b53ff72872d3c0a9cd714502d5\", \"ec5c2bd29db94e89e5bdb2730159ee0bd6632fabe17e56cfb6c12186ad624a25\", \"ec6bf57702907251fd7317be0f25364b29b8c2fa337fec0e24392835a413ea09\", \"ec7cf2ab1c70b78ecad01cce7d1c3fa014720780d3dcd8bc405e6ab10bfbad10\", \"ed1d8ea90c4752fb408855daee4a9fa8f90afc2944c444238cd70d973982a3f0\", \"ed49fc4715e7fa6bd6c741a7d0d8884945b4d2dfb08556affae5be558e596ee3\", \"eeee41f911986d2db24812572fe292c5ed0bacb081a2902ac07841486e010a67\", \"f2df57f70744f73cf179553229e9c12502a47c52553cb2a793cff58725319ee6\", \"f2e837424cacf36a6f02adb7329ed8f4a8f0a973aa2dc4cde1f01dd74c9243aa\", \"f471de63e6bda16f480eba6467ec5c827bc35dfabbe6b75c708b93864317d766\", \"f66ed939854dc32ced5d696e46a48711473bcac83954ab46cf4cb3bcccb07120\", \"f721033fa4bca4d178f9a3a0911a525b23815a20aba3f21fcce538463413ab46\", \"f758d9a99d1a20ebc49c805e72850d1965e7ba6f900a950a53d667e8364b06a8\", \"f7de5a06e0875f76ec33cc7ed7d28193344682f6b624ece9cbcc31f15cf76593\", \"f860232f3c17e451910a3128ea09ecbe2df0419ff53cebd639ac96588a7be72f\", \"f95ddf4cffd18a2c81ee73bd70b194696b05b244b1c3a646b002585fb5d4fa05\", \"f9cdbc770504958974652efc1d616c013ca992990ecb047815d7bd9eb69aab77\", \"fa646d472fde89340433fac18f34b31d448d0c3307dcf27255ba4cbfce929095\", \"faea32276ecd0db773e3e86d4546e32b1e7a76294e67b5660b1219fc30e1ca92\", \"fb7d81f81bcb3c5487430fcb9f805b71849f6541c493534bd8b5ce9dc19bf406\", \"fbb5a5bbfec2c3845c6f5f4cbe16229e9e63486dd85dd5f1b433666270d13eab\", \"fc9ff99b2ce24c862bca1039f30294ef907cbdc0a7f4fbab3a07f623092df4e2\", \"fd386bab201c0e6b48eb0ea18f7499f8a6f88d704f9925b34ebd70fc36b4e3f0\", \"fe662fcbb11305376291bd94498e7345edb254575e9d5492b2c3d816c8d2bd6d\", \"febccfa732cd7a1ba30c15db14abb8977e51b3651a63663793e848f4d3860171\", \"ffb308ad5790d19e02521625cc6e5b71d4ddf9891f0b0a5b0b24cc79558884dc\"]",
            "registered_cells": 12,
            "registered_roles": 120,
            "required_cells": 12,
            "subset": "U",
            "valid_roles": 120,
            "value": -0.007932604377400497
          }
        ],
        "primary_alignment": "Overlap(normalized A_plus, all-A0-query Qsoft)",
        "primary_subset": "U",
        "query_endpoint_comparison_rows": 14400,
        "query_pairwise_margin_rows": 72000,
        "query_pre_reads": 0,
        "scored_prediction_rows": 20160,
        "source_only": true,
        "source_roles": 120,
        "synthetic_only": false,
        "table_rows": {
          "K11_self_U_all30pairs": 30,
          "K11_self_U_visual_matrices": 30,
          "a_cell_alignment": 1440,
          "a_class_alignment": 3600,
          "a_common_valid_business": 57600,
          "a_common_valid_cells": 1440,
          "a_common_valid_deployments": 480,
          "a_common_valid_overall": 120,
          "a_common_valid_roles": 14400,
          "a_deployment_alignment": 480,
          "a_overall_alignment": 120,
          "a_pair_alignment": 18000,
          "a_role_alignment": 14400,
          "frozen_count_replay": 3,
          "full_content_ledger": 180,
          "pressure_denominator_coverage": 10,
          "pressure_endpoint_crosstab": 80,
          "primary_U_alignment": 5,
          "primary_U_common_valid_differences": 5,
          "q_baseline_pairs": 10800,
          "q_by_business": 60,
          "q_by_content": 720,
          "q_by_deployment": 40,
          "q_class_pair_errors": 18000,
          "q_content_concentration": 1350,
          "q_content_sensitivity": 270,
          "q_endpoint_rows": 14400,
          "q_endpoint_summary": 15,
          "q_pairwise_margin_rows": 72000,
          "q_pairwise_margin_summary": 18000
        },
        "target_U_training_numeric_reads": 0,
        "training_pair_rows": 54000,
        "training_query_same_visit_pairing": false,
        "zero_denominator": "NA; no epsilon or pressure threshold"
      },
      "batch_seconds": [
        3.3135825998615474,
        3.3818114998284727,
        3.330065199872479,
        3.349847999867052,
        3.344555800082162,
        3.3238937000278383,
        3.32902600010857,
        3.459876999957487,
        3.340717100072652,
        3.2266549000050873,
        3.373909099958837,
        3.4236514000222087,
        3.3264365000650287,
        3.4511192000936717,
        3.4488807001616806,
        3.3652995000593364,
        3.4074754000175744,
        3.362593299942091,
        3.352994100190699,
        3.320662199985236,
        3.3537940001115203,
        3.345786799909547,
        3.3842843999154866,
        3.3416134000290185,
        3.443318299949169,
        3.1782017000950873,
        3.445371399866417
      ],
      "distinct_query_contents": 18,
      "distinct_query_visits": 288,
      "experiment": "GCA1",
      "forecast_gate_seconds": 5760.0,
      "hard_seconds": 7200.0,
      "inherited_activity_seconds": 1160.3679459095001,
      "load_seconds": [
        0.3933948001358658,
        0.4265609001740813,
        0.37247840012423694,
        0.35716630006209016,
        0.3893367999698967,
        0.3657478999812156,
        0.37761480011977255,
        0.3754600000102073,
        0.3610650000628084,
        0.3618042999878526,
        0.42583510000258684,
        0.3689043000340462,
        0.3742915000766516,
        0.372510900022462,
        0.4003137000836432,
        0.37826610007323325,
        0.4001372999045998,
        0.36652870010584593,
        0.3724271000828594,
        0.36773990001529455,
        0.3659397999290377,
        0.41856490005739033,
        0.37071229983121157,
        0.36219840007834136,
        0.4043473000638187,
        0.35949589987285435,
        0.37108680000528693,
        0.36307800002396107,
        0.36011300003156066,
        0.3716567999217659,
        0.370721299899742,
        0.3540680001024157,
        0.4096672998275608,
        0.4783283001743257,
        0.35267860000021756,
        0.36515729990787804,
        0.3801837000064552,
        0.35907689994201064,
        0.47584589989855886,
        0.36186970002017915,
        0.3570796998683363,
        0.37070839991793036,
        0.3650281000882387,
        0.4065835999790579,
        0.4233841998502612,
        0.3632482001557946,
        0.3799527999944985,
        0.36540260002948344,
        0.35562020004726946,
        0.37544859992340207,
        0.3634335999377072,
        0.3449866999872029,
        0.372635800158605,
        0.35798340011388063,
        0.36241999990306795,
        0.3528990999329835,
        0.3705474999733269,
        0.3621206001844257,
        0.3576313001103699,
        0.36092060012742877,
        0.4529120000079274,
        0.3618659002240747,
        0.36531780008226633,
        0.3659536999184638,
        0.3573215000797063,
        0.4242903001140803,
        0.3585196998901665,
        0.37118050013668835,
        0.40046099992468953,
        0.3689683999400586,
        0.36641880008392036,
        0.361607100116089,
        0.35142700001597404,
        0.4444367000833154,
        0.36275189998559654,
        0.34784960001707077,
        0.37415010016411543,
        0.3668025000952184,
        0.3859099999535829,
        0.36724389996379614,
        0.3652486999053508,
        0.3560756000224501,
        0.4054757999256253,
        0.3624987001530826,
        0.4293872998096049,
        0.3676950999069959,
        0.3497069999575615,
        0.3550256001763046,
        0.36747299996204674,
        0.3526014999952167,
        0.3641110002063215,
        0.3578101999592036,
        0.36030020006000996,
        0.36763660004362464,
        0.36795259988866746,
        0.3586267000064254,
        0.36485869996249676,
        0.35899179987609386,
        0.36325409985147417,
        0.36057620006613433,
        0.3666932999622077,
        0.4668705998919904,
        0.3637759000994265,
        0.36125940014608204,
        0.36707330006174743,
        0.35927490005269647,
        0.3512673999648541,
        0.3631716000381857
      ],
      "new_fits": 0,
      "new_forward_calls": 540,
      "new_generation": 0,
      "new_roles": 108,
      "old_results_preserved": true,
      "pair_records": 54000,
      "parent_records": 86400,
      "passed": true,
      "phases": [
        {
          "phase": "F0-source-authentication-and-compatible-reuse",
          "seconds": 9.683247699867934
        },
        {
          "phase": "F1-full-synthetic-engineering",
          "seconds": 10.290315800113603
        },
        {
          "phase": "F2-remaining108-training-competition",
          "seconds": 156.91373490006663
        },
        {
          "phase": "F3-all120-training-barrier",
          "seconds": 0.5288422000594437
        },
        {
          "phase": "F4-sealed-existing-query-scores-only",
          "seconds": 0.468646900029853
        },
        {
          "phase": "F5-competition-queries-and-distribution-alignment",
          "seconds": 38.88389669987373
        }
      ],
      "query_forward_passes": 0,
      "query_pre_reads": 0,
      "resource": {
        "active_tasks": 0,
        "already_closed": false,
        "callback_errors": [],
        "cleanup_history": [
          {
            "active_workers": 0,
            "after": {
              "allocated_bytes": 57145344,
              "process_peak_allocated_bytes": 166351360,
              "process_peak_reserved_bytes": 325058560,
              "reserved_bytes": 125829120
            },
            "before": {
              "allocated_bytes": 57145344,
              "process_peak_allocated_bytes": 166351360,
              "process_peak_reserved_bytes": 325058560,
              "reserved_bytes": 325058560
            },
            "caller_owned_tensors_unchanged": true,
            "label": "pool-close",
            "model_or_data_reads": 0,
            "passed": true,
            "process_peak_counters_reset": false,
            "python_unreachable_collected": 574,
            "released_reserved_bytes": 199229440,
            "seconds": 0.0630208000075072,
            "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
          }
        ],
        "close_cleanup": {
          "active_workers": 0,
          "after": {
            "allocated_bytes": 57145344,
            "process_peak_allocated_bytes": 166351360,
            "process_peak_reserved_bytes": 325058560,
            "reserved_bytes": 125829120
          },
          "before": {
            "allocated_bytes": 57145344,
            "process_peak_allocated_bytes": 166351360,
            "process_peak_reserved_bytes": 325058560,
            "reserved_bytes": 325058560
          },
          "caller_owned_tensors_unchanged": true,
          "label": "pool-close",
          "model_or_data_reads": 0,
          "passed": true,
          "process_peak_counters_reset": false,
          "python_unreachable_collected": 574,
          "released_reserved_bytes": 199229440,
          "seconds": 0.0630208000075072,
          "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
        },
        "closed": true,
        "completed_tasks": 108,
        "device": "cuda:0",
        "failed_tasks": 0,
        "initialized_workers": 4,
        "map_running": false,
        "model_or_data_reads": 0,
        "numerical_policy_changed": false,
        "peak_active_tasks": 4,
        "persistent_streams": 4,
        "submitted_tasks": 108,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
        "worker_allocator_empty_cache": false,
        "workers": 4
      },
      "reused_forward_calls": 60,
      "reused_pilot_roles": 12,
      "source_query_features_read": 0,
      "source_roles": 120,
      "source_scored_rows": 20160,
      "stage": "source-full",
      "table_descriptors": {
        "K11_self_U_all30pairs": {
          "columns": [
            "true_class",
            "true_business",
            "competitor_class",
            "competitor_business",
            "training_role_pairs",
            "P_plus_defined_role_pairs",
            "query_events",
            "positive_pressure_original_mass",
            "negative_pressure_original_mass",
            "P_plus_mean_common_cohort",
            "Q_soft_mean_common_cohort",
            "reference_error_events",
            "alternative_error_events",
            "reference_error_conditional_share",
            "repaired_from_competitor",
            "new_error_to_competitor",
            "still_wrong_same_competitor",
            "still_wrong_left_competitor",
            "still_wrong_enter_competitor",
            "pair_margin_change_mean",
            "endpoint_comparison",
            "fixed_point_receiver",
            "not_causal"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/K11_self_U_all30pairs.csv",
          "rows": 30,
          "sha256": "85f241202d761e631d0beb138d4569e5d9f642a4fc7e376314a0b4b6b31a2fb0"
        },
        "K11_self_U_visual_matrices": {
          "columns": [
            "true_class",
            "competitor_class",
            "P_plus_mean_common_cohort",
            "Q_soft_mean_common_cohort",
            "reference_error_events",
            "new_error_to_competitor",
            "pair_margin_change_mean"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/K11_self_U_visual_matrices.csv",
          "rows": 30,
          "sha256": "6ec87739f6a7aae2d5f51a7ce9a0f108ad70538d7a5f3de0360138598994ad04"
        },
        "a_cell_alignment": {
          "columns": [
            "diagnostic_type",
            "kernel",
            "receiver",
            "subset",
            "metric",
            "query_deployment",
            "mask",
            "value",
            "registered_roles",
            "valid_roles",
            "valid_role_fraction",
            "distinct_query_contents",
            "distinct_query_visits",
            "query_content_keys",
            "query_visit_keys"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_cell_alignment.csv",
          "rows": 1440,
          "sha256": "7d37d8f249ab3f33be97dba870cdfd6cefcdccfe9e1bba911c71150a9e30d61e"
        },
        "a_class_alignment": {
          "columns": [
            "role_id",
            "diagnostic_type",
            "kernel",
            "receiver",
            "true_class",
            "query_deployment",
            "mask",
            "is_U",
            "A_plus_total",
            "A_minus_total",
            "N_class_mass",
            "baseline_query_errors",
            "query_rows",
            "query_content_keys",
            "query_visit_keys",
            "plus_defined",
            "minus_defined",
            "error_defined",
            "primary_alignment",
            "no_visit_correspondence",
            "overlap_plus_soft",
            "JS_plus_soft",
            "overlap_plus_error",
            "JS_plus_error",
            "overlap_minus_soft",
            "JS_minus_soft",
            "overlap_minus_error",
            "JS_minus_error"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_class_alignment.csv",
          "rows": 3600,
          "sha256": "dbfc07d3d171f68f22272f30aa85a1dfbbd099b9862e9ff5b6007c7656b8b70b"
        },
        "a_common_valid_business": {
          "columns": [
            "comparison",
            "role_id",
            "subset",
            "metric",
            "true_class",
            "common_valid",
            "candidate_value",
            "reference_value"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_common_valid_business.parquet",
          "rows": 57600,
          "sha256": "e0ad1dd58b3a37bc8df6b54af7ec1cb223ebd8591ed73023ebe694c70a84c942"
        },
        "a_common_valid_cells": {
          "columns": [
            "comparison",
            "subset",
            "metric",
            "query_deployment",
            "mask",
            "value",
            "registered_roles",
            "valid_roles",
            "valid_role_fraction",
            "distinct_query_contents",
            "distinct_query_visits",
            "query_content_keys",
            "query_visit_keys"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_common_valid_cells.csv",
          "rows": 1440,
          "sha256": "c05bac018ed49174bffbb54487ae097e1aba98622af8ba32b51bcae0b528fce7"
        },
        "a_common_valid_deployments": {
          "columns": [
            "comparison",
            "subset",
            "metric",
            "query_deployment",
            "value",
            "required_masks",
            "defined_masks",
            "registered_roles",
            "valid_roles"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_common_valid_deployments.csv",
          "rows": 480,
          "sha256": "416b6e4abb46d3a3fc68a018b577df22d888729cda7de501532f555f7501c750"
        },
        "a_common_valid_overall": {
          "columns": [
            "comparison",
            "subset",
            "metric",
            "value",
            "required_cells",
            "defined_cells",
            "registered_cells",
            "registered_roles",
            "valid_roles",
            "distinct_query_contents",
            "distinct_query_visits",
            "query_content_keys",
            "query_visit_keys",
            "incomplete_cells_make_global_NA"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_common_valid_overall.csv",
          "rows": 120,
          "sha256": "7cae09ec7ddb04fc61dee51c955a80e3aa442d51adb843f8c77ec53c0c870b05"
        },
        "a_common_valid_roles": {
          "columns": [
            "comparison",
            "role_id",
            "subset",
            "metric",
            "value",
            "candidate_value",
            "reference_value",
            "required_businesses",
            "common_valid_businesses",
            "common_valid_role",
            "query_content_keys",
            "query_visit_keys",
            "receiver_policy",
            "common_K00_reference_is_exact_alias"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_common_valid_roles.csv",
          "rows": 14400,
          "sha256": "ada3c0259a53e56d35f7ce34ae0be5b919a6a934379ac6aabddc1a2faec78f90"
        },
        "a_deployment_alignment": {
          "columns": [
            "diagnostic_type",
            "kernel",
            "receiver",
            "subset",
            "metric",
            "query_deployment",
            "value",
            "required_masks",
            "defined_masks",
            "registered_roles",
            "valid_roles"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_deployment_alignment.csv",
          "rows": 480,
          "sha256": "048eded8398ef9ecaa42af5d03bc44af6e9c04e1d9aa752db8f2fceb5165c526"
        },
        "a_overall_alignment": {
          "columns": [
            "diagnostic_type",
            "kernel",
            "receiver",
            "subset",
            "metric",
            "value",
            "required_cells",
            "defined_cells",
            "registered_cells",
            "registered_roles",
            "valid_roles",
            "distinct_query_contents",
            "distinct_query_visits",
            "query_content_keys",
            "query_visit_keys",
            "incomplete_cells_make_global_NA"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_overall_alignment.csv",
          "rows": 120,
          "sha256": "3e40fdca417b1f912b6daa0994089a87c62ab3941e0de28734750a2947b51af4"
        },
        "a_pair_alignment": {
          "columns": [
            "role_id",
            "diagnostic_type",
            "kernel",
            "receiver",
            "true_class",
            "query_deployment",
            "mask",
            "is_U",
            "A_plus_total",
            "A_minus_total",
            "N_class_mass",
            "baseline_query_errors",
            "query_rows",
            "query_content_keys",
            "query_visit_keys",
            "plus_defined",
            "minus_defined",
            "error_defined",
            "primary_alignment",
            "no_visit_correspondence",
            "competitor_class",
            "A_plus",
            "A_minus",
            "A_plus_class_normalized",
            "A_minus_class_normalized",
            "P_plus",
            "P_minus",
            "Q_soft",
            "Q_err",
            "a_1",
            "a_low",
            "r_1",
            "r_low",
            "training_highest_wrong_mass",
            "query_highest_wrong_count",
            "parent_count",
            "view_count",
            "training_content_count",
            "A_plus_top1_parent_share",
            "A_plus_top3_parent_share",
            "source_deployments",
            "endpoint_comparison",
            "endpoint_pair_margin_change",
            "endpoint_not_causal_prediction"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_pair_alignment.csv",
          "rows": 18000,
          "sha256": "04ac02b0d8184a11faf65d35c95001c0ad2a30f35741ab388972ab1335d549cf"
        },
        "a_role_alignment": {
          "columns": [
            "role_id",
            "diagnostic_type",
            "kernel",
            "receiver",
            "subset",
            "metric",
            "value",
            "required_businesses",
            "valid_businesses",
            "query_content_keys",
            "query_visit_keys",
            "all_required_businesses_must_be_defined"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_role_alignment.csv",
          "rows": 14400,
          "sha256": "77ace45884810964cbbfe8454e36cb5230b4b3e408cd4152eeffce8f930c593a"
        },
        "frozen_count_replay": {
          "columns": [
            "comparison",
            "subset",
            "observed_repairs",
            "expected_repairs",
            "observed_new_errors",
            "expected_new_errors",
            "observed_reference_U_to_C",
            "expected_reference_U_to_C",
            "observed_alternative_U_to_C",
            "expected_alternative_U_to_C",
            "passed",
            "real_gate_exempt_synthetic"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/frozen_count_replay.csv",
          "rows": 3,
          "sha256": "cd08865fd6fd9444c9e7f831c04350f14ecc989fcf2f8b8eef0c360127a567f1"
        },
        "full_content_ledger": {
          "columns": [
            "comparison",
            "content_id",
            "is_U",
            "events",
            "distinct_visits",
            "distinct_contents",
            "roles",
            "repaired",
            "new_error",
            "both_wrong",
            "both_correct",
            "wrong_to_wrong_changed",
            "delta_CE",
            "delta_margin",
            "gross_CE_benefit",
            "gross_CE_damage"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/full_content_ledger.csv",
          "rows": 180,
          "sha256": "d173451f18b4572ee3b42e00891b71ce82c07de4a000c3f0f7582cb2c665dc08"
        },
        "pressure_denominator_coverage": {
          "columns": [
            "diagnostic_type",
            "kernel",
            "receiver",
            "is_U",
            "business_groups",
            "positive_groups",
            "zero_positive_groups",
            "min_positive_total",
            "median_positive_total",
            "min_positive_relative_N_mass",
            "total_positive_pressure",
            "no_small_positive_pressure_threshold",
            "no_pseudocount"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/pressure_denominator_coverage.csv",
          "rows": 10,
          "sha256": "8b4a2bbef2be2bd2588509838f2f909fba6d04705241fd4f1ce02ed7800f5d3e"
        },
        "pressure_endpoint_crosstab": {
          "columns": [
            "diagnostic_type",
            "kernel",
            "receiver",
            "is_U",
            "endpoint_comparison",
            "error_status",
            "pressure_status",
            "pair_groups",
            "role_count",
            "positive_pressure_original_mass",
            "endpoint_defined",
            "endpoint_margin_up",
            "endpoint_margin_down",
            "endpoint_margin_equal",
            "endpoint_margin_NA",
            "units",
            "not_causal"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/pressure_endpoint_crosstab.csv",
          "rows": 80,
          "sha256": "0dccf4284bcbb7f50a56d00744aee2ab301b644e021211357b168e1a04f35cb8"
        },
        "primary_U_alignment": {
          "columns": [
            "diagnostic_type",
            "kernel",
            "receiver",
            "subset",
            "metric",
            "value",
            "required_cells",
            "defined_cells",
            "registered_cells",
            "registered_roles",
            "valid_roles",
            "distinct_query_contents",
            "distinct_query_visits",
            "query_content_keys",
            "query_visit_keys",
            "incomplete_cells_make_global_NA"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/primary_U_alignment.csv",
          "rows": 5,
          "sha256": "f01e6c384ccbb627f6da7da41365cfe4563f3002e1f7ac7422092ea0e34a6b59"
        },
        "primary_U_common_valid_differences": {
          "columns": [
            "comparison",
            "subset",
            "metric",
            "value",
            "required_cells",
            "defined_cells",
            "registered_cells",
            "registered_roles",
            "valid_roles",
            "distinct_query_contents",
            "distinct_query_visits",
            "query_content_keys",
            "query_visit_keys",
            "incomplete_cells_make_global_NA"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/primary_U_common_valid_differences.csv",
          "rows": 5,
          "sha256": "e55bbc3f748122e3e0f60db54ee46650e902f707903c520ac5543cd162afc65f"
        },
        "q_baseline_pairs": {
          "columns": [
            "role_id",
            "kernel",
            "receiver",
            "diagnostic_type",
            "role_target",
            "query_deployment",
            "mask",
            "true_class",
            "competitor_class",
            "is_U",
            "Q_soft",
            "Q_probability",
            "query_pair_margin",
            "hard_competitor_count",
            "query_rows",
            "baseline_error_count",
            "error_count",
            "error_rate",
            "Q_err",
            "query_content_keys",
            "query_visit_keys",
            "query_distinct_contents",
            "query_distinct_visits",
            "exact_ties",
            "near_ties"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_baseline_pairs.csv",
          "rows": 10800,
          "sha256": "710cbb1b9a1c7600a119c4eb486a9c953c46c9631cde984300db6a1bc3cb2859"
        },
        "q_by_business": {
          "columns": [
            "comparison",
            "true_class",
            "is_U",
            "events",
            "distinct_visits",
            "distinct_contents",
            "roles",
            "repaired",
            "new_error",
            "both_wrong",
            "both_correct",
            "wrong_to_wrong_changed",
            "delta_CE",
            "delta_Brier",
            "delta_margin",
            "gross_CE_benefit",
            "gross_CE_damage"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_by_business.csv",
          "rows": 60,
          "sha256": "91fae3e75746ac4b23c6bd3f9a962ae1096b8aae346cf5a93627bd33f0696ebc"
        },
        "q_by_content": {
          "columns": [
            "comparison",
            "content_id",
            "query_deployment",
            "is_U",
            "events",
            "distinct_visits",
            "distinct_contents",
            "roles",
            "repaired",
            "new_error",
            "both_wrong",
            "both_correct",
            "wrong_to_wrong_changed",
            "delta_CE",
            "delta_Brier",
            "delta_margin",
            "gross_CE_benefit",
            "gross_CE_damage"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_by_content.csv",
          "rows": 720,
          "sha256": "b5cb59f9e2723f41f2f8c10346678239c4775ed3ceb883574c893902a285015e"
        },
        "q_by_deployment": {
          "columns": [
            "comparison",
            "query_deployment",
            "is_U",
            "events",
            "distinct_visits",
            "distinct_contents",
            "roles",
            "repaired",
            "new_error",
            "both_wrong",
            "both_correct",
            "wrong_to_wrong_changed",
            "delta_CE",
            "delta_Brier",
            "delta_margin",
            "gross_CE_benefit",
            "gross_CE_damage"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_by_deployment.csv",
          "rows": 40,
          "sha256": "5fe84350be9b4cf8264da24b8241f9334c752d97cc00d14a28348e960603bffa"
        },
        "q_class_pair_errors": {
          "columns": [
            "role_id",
            "comparison",
            "candidate",
            "reference",
            "query_deployment",
            "mask",
            "true_class",
            "competitor_class",
            "is_U",
            "query_rows",
            "reference_error_count",
            "alternative_error_count",
            "repaired_from_k",
            "new_error_to_k",
            "still_wrong_same_k",
            "still_wrong_left_k",
            "still_wrong_enter_k"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_class_pair_errors.csv",
          "rows": 18000,
          "sha256": "db72be7c26e9f1e1f0ef5fa6f063f16122edaef53881bc8190330e688cc36c38"
        },
        "q_content_concentration": {
          "columns": [
            "comparison",
            "subset",
            "true_class",
            "competitor_class",
            "kind",
            "events",
            "distinct_visits",
            "distinct_contents",
            "roles",
            "top1_events",
            "top3_events",
            "top1_share",
            "top3_share"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_content_concentration.csv",
          "rows": 1350,
          "sha256": "e82707c87fb71684636a424b29745e55b9c456c14e59ae7957c3943d0084b454"
        },
        "q_content_sensitivity": {
          "columns": [
            "comparison",
            "subset",
            "removed_content",
            "descriptive_only",
            "no_retraining",
            "events",
            "distinct_visits",
            "distinct_contents",
            "roles",
            "repaired",
            "new_error",
            "both_wrong",
            "both_correct",
            "wrong_to_wrong_changed",
            "delta_CE",
            "delta_Brier",
            "delta_margin",
            "gross_CE_benefit",
            "gross_CE_damage"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_content_sensitivity.csv",
          "rows": 270,
          "sha256": "e271907264afc14ffd2d055e6145b525009e90f8826758398dd616d393285e96"
        },
        "q_endpoint_rows": {
          "columns": [
            "role_id",
            "comparison",
            "candidate",
            "reference",
            "visit_id",
            "content_id",
            "true_class",
            "is_U",
            "query_deployment",
            "role_target",
            "mask",
            "reference_pred",
            "alternative_pred",
            "reference_competitor",
            "alternative_competitor",
            "error_state",
            "repair",
            "new_error",
            "both_wrong",
            "both_correct",
            "wrong_to_wrong_changed",
            "competitor_changed",
            "reference_margin",
            "alternative_margin",
            "actual_margin_change",
            "fixed_margin_change",
            "delta_CE",
            "delta_Brier",
            "reference_pred_is_U",
            "alternative_pred_is_U"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_endpoint_rows.csv",
          "rows": 14400,
          "sha256": "74a7d2372ed8da77adff7bd33c0f7e4aeb93c3c4020e4c0e09dd90749220b63e"
        },
        "q_endpoint_summary": {
          "columns": [
            "comparison",
            "subset",
            "candidate",
            "reference",
            "events",
            "distinct_visits",
            "distinct_contents",
            "roles",
            "repaired",
            "new_error",
            "both_wrong",
            "both_correct",
            "wrong_to_wrong_changed",
            "delta_CE",
            "delta_Brier",
            "delta_margin",
            "gross_CE_benefit",
            "gross_CE_damage"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_endpoint_summary.csv",
          "rows": 15,
          "sha256": "74adc41c1d0f4e43520bedacb3fa0f1a1507295ff445e5bee488b0a8890df712"
        },
        "q_pairwise_margin_rows": {
          "columns": [
            "role_id",
            "comparison",
            "candidate",
            "reference",
            "visit_id",
            "content_id",
            "true_class",
            "is_U",
            "query_deployment",
            "role_target",
            "mask",
            "reference_pred",
            "alternative_pred",
            "reference_competitor",
            "alternative_competitor",
            "error_state",
            "repair",
            "new_error",
            "both_wrong",
            "both_correct",
            "wrong_to_wrong_changed",
            "competitor_changed",
            "reference_margin",
            "alternative_margin",
            "actual_margin_change",
            "fixed_margin_change",
            "delta_CE",
            "delta_Brier",
            "reference_pred_is_U",
            "alternative_pred_is_U",
            "competitor_class",
            "reference_pair_margin",
            "alternative_pair_margin",
            "pair_margin_change"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_pairwise_margin_rows.parquet",
          "rows": 72000,
          "sha256": "26c9476fb57dd912d007ec3090074d026c0168d695a0af40703ba6d01135bbdc"
        },
        "q_pairwise_margin_summary": {
          "columns": [
            "role_id",
            "comparison",
            "true_class",
            "competitor_class",
            "query_deployment",
            "mask",
            "is_U",
            "events",
            "pair_margin_change",
            "actual_margin_change",
            "fixed_margin_change"
          ],
          "path": "outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_pairwise_margin_summary.csv",
          "rows": 18000,
          "sha256": "e80c715e6f77d91dab60b771292cd7ae60852966773cab89096fe91b6a0dccc9"
        }
      },
      "target_U_training_numeric_reads": 0,
      "total_forward_records": 600,
      "training_all_pair_records": 18000,
      "wall_seconds": 216.9728987000417,
      "write_verify_seconds": [
        0.231681999983266,
        0.2262470000423491,
        0.22386000002734363,
        0.2255760000552982,
        0.22861930006183684,
        0.21940060006454587,
        0.21950610005296767,
        0.2249143999069929,
        0.2226340000052005,
        0.2300319999922067,
        0.22515029995702207,
        0.227720599854365,
        0.2266422000247985,
        0.23523670015856624,
        0.2314852001145482,
        0.22188200009986758,
        0.22963170008733869,
        0.22250259993597865,
        0.227461599977687,
        0.2275421000085771,
        0.2849650999996811,
        0.22894590022042394,
        0.22834679996594787,
        0.22631279984489083,
        0.22845459985546768,
        0.22706320020370185,
        0.22811510018073022,
        0.24120309995487332,
        0.2223638000432402,
        0.22710180003196,
        0.229235399980098,
        0.22453269991092384,
        0.2381112000439316,
        0.2329640998505056,
        0.22721919999457896,
        0.2255241998936981,
        0.2250948001164943,
        0.2274176999926567,
        0.23208959982730448,
        0.2264195999596268,
        0.22983919992111623,
        0.23107509990222752,
        0.22981339995749295,
        0.2290074999909848,
        0.22565999999642372,
        0.2289080999325961,
        0.22647359990514815,
        0.2326156001072377,
        0.2282413998618722,
        0.23245170013979077,
        0.22521509998477995,
        0.2228023000061512,
        0.286898200167343,
        0.23008120013400912,
        0.2323495999444276,
        0.2244913000613451,
        0.2203851998783648,
        0.2332939999178052,
        0.22280119988135993,
        0.22466259985230863,
        0.22361260000616312,
        0.2255284998100251,
        0.22661580005660653,
        0.23296439996920526,
        0.2229907000437379,
        0.22613479988649487,
        0.23403079994022846,
        0.22356409998610616,
        0.21854149992577732,
        0.2258473001420498,
        0.2197976999450475,
        0.22783019999042153,
        0.2293052999302745,
        0.22474529989995062,
        0.2236316001508385,
        0.22532929992303252,
        0.28410349995829165,
        0.22901430004276335,
        0.22356309997849166,
        0.22723580012097955,
        0.22151839989237487,
        0.23202849994413555,
        0.22604990005493164,
        0.2232332001440227,
        0.22821419988758862,
        0.22532170009799302,
        0.2278791000135243,
        0.22131599998101592,
        0.2326898998580873,
        0.228855200111866,
        0.23221889999695122,
        0.22626579995267093,
        0.23018609988503158,
        0.23535390011966228,
        0.2303995001129806,
        0.2338401998858899,
        0.22314370004460216,
        0.23015199997462332,
        0.22434529988095164,
        0.22377609997056425,
        0.28226409992203116,
        0.2293900998774916,
        0.22875940008088946,
        0.2268165999557823,
        0.22754960018210113,
        0.22337969997897744,
        0.2309754998423159,
        0.23234659992158413
      ]
    }

### reuse

    {
      "new_roles": 108,
      "reused_pilot": 12
    }

训练、生成、新query前向、新F1及新bootstrap均0；600次冻结N前向单列。报告和图只消费本轮派生表，不读取旧模型、特征或PCAP。

## 10. 结项边界

高对齐不证明有可迁移梯度，低对齐不否定所有配对或漂移。保留部署/业务异质性及内容依赖；没有稳定模式时限定解释，不用同批query调温度、删父、改损失或自动打开实际H。
NLS1固定0.25候选的结项及旧F1保持不变。本轮清楚失配至多为下一份独立干预合同提供依据，不能把同一诊断再命名为独立验证。

## 11. 全部数值表索引

- [q_baseline_pairs](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_baseline_pairs.csv)；SHA 710cbb1b9a1c7600a119c4eb486a9c953c46c9631cde984300db6a1bc3cb2859
- [q_endpoint_rows](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_endpoint_rows.csv)；SHA 74a7d2372ed8da77adff7bd33c0f7e4aeb93c3c4020e4c0e09dd90749220b63e
- [q_pairwise_margin_rows](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_pairwise_margin_rows.parquet)；SHA 26c9476fb57dd912d007ec3090074d026c0168d695a0af40703ba6d01135bbdc
- [q_pairwise_margin_summary](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_pairwise_margin_summary.csv)；SHA e80c715e6f77d91dab60b771292cd7ae60852966773cab89096fe91b6a0dccc9
- [q_class_pair_errors](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_class_pair_errors.csv)；SHA db72be7c26e9f1e1f0ef5fa6f063f16122edaef53881bc8190330e688cc36c38
- [q_endpoint_summary](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_endpoint_summary.csv)；SHA 74adc41c1d0f4e43520bedacb3fa0f1a1507295ff445e5bee488b0a8890df712
- [q_by_content](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_by_content.csv)；SHA b5cb59f9e2723f41f2f8c10346678239c4775ed3ceb883574c893902a285015e
- [q_by_business](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_by_business.csv)；SHA 91fae3e75746ac4b23c6bd3f9a962ae1096b8aae346cf5a93627bd33f0696ebc
- [q_by_deployment](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_by_deployment.csv)；SHA 5fe84350be9b4cf8264da24b8241f9334c752d97cc00d14a28348e960603bffa
- [q_content_concentration](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_content_concentration.csv)；SHA e82707c87fb71684636a424b29745e55b9c456c14e59ae7957c3943d0084b454
- [q_content_sensitivity](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/q_content_sensitivity.csv)；SHA e271907264afc14ffd2d055e6145b525009e90f8826758398dd616d393285e96
- [a_class_alignment](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_class_alignment.csv)；SHA dbfc07d3d171f68f22272f30aa85a1dfbbd099b9862e9ff5b6007c7656b8b70b
- [a_pair_alignment](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_pair_alignment.csv)；SHA 04ac02b0d8184a11faf65d35c95001c0ad2a30f35741ab388972ab1335d549cf
- [a_role_alignment](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_role_alignment.csv)；SHA 77ace45884810964cbbfe8454e36cb5230b4b3e408cd4152eeffce8f930c593a
- [a_cell_alignment](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_cell_alignment.csv)；SHA 7d37d8f249ab3f33be97dba870cdfd6cefcdccfe9e1bba911c71150a9e30d61e
- [a_deployment_alignment](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_deployment_alignment.csv)；SHA 048eded8398ef9ecaa42af5d03bc44af6e9c04e1d9aa752db8f2fceb5165c526
- [a_overall_alignment](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_overall_alignment.csv)；SHA 3e40fdca417b1f912b6daa0994089a87c62ab3941e0de28734750a2947b51af4
- [a_common_valid_business](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_common_valid_business.parquet)；SHA e0ad1dd58b3a37bc8df6b54af7ec1cb223ebd8591ed73023ebe694c70a84c942
- [a_common_valid_roles](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_common_valid_roles.csv)；SHA ada3c0259a53e56d35f7ce34ae0be5b919a6a934379ac6aabddc1a2faec78f90
- [a_common_valid_cells](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_common_valid_cells.csv)；SHA c05bac018ed49174bffbb54487ae097e1aba98622af8ba32b51bcae0b528fce7
- [a_common_valid_deployments](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_common_valid_deployments.csv)；SHA 416b6e4abb46d3a3fc68a018b577df22d888729cda7de501532f555f7501c750
- [a_common_valid_overall](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/a_common_valid_overall.csv)；SHA 7cae09ec7ddb04fc61dee51c955a80e3aa442d51adb843f8c77ec53c0c870b05
- [frozen_count_replay](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/frozen_count_replay.csv)；SHA cd08865fd6fd9444c9e7f831c04350f14ecc989fcf2f8b8eef0c360127a567f1
- [pressure_denominator_coverage](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/pressure_denominator_coverage.csv)；SHA 8b4a2bbef2be2bd2588509838f2f909fba6d04705241fd4f1ce02ed7800f5d3e
- [K11_self_U_all30pairs](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/K11_self_U_all30pairs.csv)；SHA 85f241202d761e631d0beb138d4569e5d9f642a4fc7e376314a0b4b6b31a2fb0
- [pressure_endpoint_crosstab](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/pressure_endpoint_crosstab.csv)；SHA 0dccf4284bcbb7f50a56d00744aee2ab301b644e021211357b168e1a04f35cb8
- [full_content_ledger](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/full_content_ledger.csv)；SHA d173451f18b4572ee3b42e00891b71ce82c07de4a000c3f0f7582cb2c665dc08
- [primary_U_alignment](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/primary_U_alignment.csv)；SHA f01e6c384ccbb627f6da7da41365cfe4563f3002e1f7ac7422092ea0e34a6b59
- [primary_U_common_valid_differences](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/primary_U_common_valid_differences.csv)；SHA e55bbc3f748122e3e0f60db54ee46650e902f707903c520ac5543cd162afc65f
- [K11_self_U_visual_matrices](F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/generated-competition-alignment-gca1/run-01/full/analysis/K11_self_U_visual_matrices.csv)；SHA 6ec87739f6a7aae2d5f51a7ce9a0f108ad70538d7a5f3de0360138598994ad04

附件保留全部五项端点比较、接收器政策、类对、NA组、共同有效集合及不利结果。
