# PAD1 合法C分配、判别及分布诊断

封存scope 480/480，内容外240/240、业务外240/240；父成本230400/230400，task成本46080/46080。

诊断基线统一为**unshifted_M8**。e=(真实同父post−未平移M8父均值)/scope scale，C_std=||e_i−d_j||²/167，C_raw=||scale(e_i−d_j)||²/167；H96/T11/Q60各按自身维数。以下先均匀汇总scope内组/父，再均匀汇总同类scope，属描述性均值。修复收益gain_MSE=(2e·d−||d||²)/167，正数为改善；不能与旧corrected-minus-baseline符号混用。

**PP绝对误差、逐父排名/余弦/收益以及绝对CE/margin均为NA_no_scope_PP_shift。**不借full-C平移，也不以本表未平移数值冒充PP。共同平移不改变等质量完整双射/边际与ID的组平均平方成本差，d严格组中心化时也不改变组G(alpha)及解析最优alpha；它会改变逐父绝对成本/排名，不保证CE训练风险、重训分类器或H-F1不变。

图表图例：诊断PC-LIN/PC-LOCAL4/PC-FOURIER8分别对应正式分类ID-LIN/ID-LOCAL4/ID-FOURIER8的冻结修正头；诊断held组中心化仍区别于正式源U48父材料。

## T同父描述性恢复与供体排名

| scope_kind | arm | path | assignment | zero_cost_standard | ID_cost_standard | same_content_nonself_cost_standard | cross_content_cost_standard | all_nonself_cost_standard | marginal_cost_standard | ID_rank | ID_tied_candidates | error_energy | correction_energy | inner_product | cosine | gain_MSE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| business | PC-LIN | T | all | 13.122661 | 11.788869 | 14.141371 | 14.092106 | 14.101959 | 13.957391 | 8.230729 | 1.000000 | 2191.484454 | 139.399859 | 181.071573 | 0.018131 | 1.333792 |
| business | PC-LOCAL4 | T | all | 13.122661 | 11.788706 | 14.127210 | 14.078247 | 14.088040 | 13.944331 | 8.234375 | 1.000000 | 2191.484454 | 137.218864 | 179.994669 | 0.017923 | 1.333955 |
| business | PC-FOURIER8 | T | all | 13.122661 | 11.819291 | 14.021198 | 13.973918 | 13.983374 | 13.848119 | 8.246615 | 1.000000 | 2191.484454 | 121.151433 | 169.407181 | 0.021050 | 1.303371 |
| content | PC-LIN | T | all | 13.283911 | 12.073188 | 14.652628 | NA | 14.652628 | 14.007768 | 2.446354 | 1.000000 | 2218.413219 | 120.884010 | 161.537405 | 0.042293 | 1.210723 |
| content | PC-LOCAL4 | T | all | 13.283911 | 12.073523 | 14.641464 | NA | 14.641464 | 13.999479 | 2.447396 | 1.000000 | 2218.413219 | 119.499715 | 160.817286 | 0.041860 | 1.210388 |
| content | PC-FOURIER8 | T | all | 13.283911 | 12.097836 | 14.539313 | NA | 14.539313 | 13.928944 | 2.446615 | 1.000000 | 2218.413219 | 107.720419 | 152.897508 | 0.043949 | 1.186075 |

排名为升序中名次，逐行容差1e-12×max(1,最大绝对代价)，平局数保留；零范数余弦为NA。内容外不存在跨内容供体，其跨内容项为NA。

## 完整分配代价及167/H96/T11/Q60

| scope_kind | arm | path | assignment | cost_standard | cost_raw | cost_standard_all | cost_standard_H96 | cost_standard_T11 | cost_standard_Q60 | cost_raw_all | cost_raw_H96 | cost_raw_T11 | cost_raw_Q60 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| business | PC-LIN | T | ID | 11.788869 | 0.145161 | 11.788869 | 17.689395 | 0.175861 | 4.477080 | 0.145161 | 0.007407 | 0.041280 | 0.384613 |
| business | PC-LOCAL4 | T | ID | 11.788706 | 0.145165 | 11.788706 | 17.689135 | 0.176165 | 4.476987 | 0.145165 | 0.007407 | 0.041374 | 0.384607 |
| business | PC-FOURIER8 | T | ID | 11.819291 | 0.145233 | 11.819291 | 17.742631 | 0.179355 | 4.475933 | 0.145233 | 0.007406 | 0.042345 | 0.384619 |
| business | PC-LIN | T | nonself | 14.101959 | 0.155383 | 14.101959 | 21.532659 | 0.278567 | 4.747128 | 0.155383 | 0.007682 | 0.069014 | 0.407539 |
| business | PC-LOCAL4 | T | nonself | 14.088040 | 0.155311 | 14.088040 | 21.509646 | 0.278007 | 4.745309 | 0.155311 | 0.007681 | 0.068858 | 0.407370 |
| business | PC-FOURIER8 | T | nonself | 13.983374 | 0.154710 | 13.983374 | 21.337040 | 0.271665 | 4.731322 | 0.154710 | 0.007664 | 0.067172 | 0.406032 |
| business | PC-LIN | T | marginal_including_self | 13.957391 | 0.154744 | 13.957391 | 21.292455 | 0.272148 | 4.730250 | 0.154744 | 0.007665 | 0.067280 | 0.406106 |
| business | PC-LOCAL4 | T | marginal_including_self | 13.944331 | 0.154677 | 13.944331 | 21.270864 | 0.271642 | 4.728539 | 0.154677 | 0.007664 | 0.067140 | 0.405947 |
| business | PC-FOURIER8 | T | marginal_including_self | 13.848119 | 0.154117 | 13.848119 | 21.112390 | 0.265896 | 4.715360 | 0.154117 | 0.007648 | 0.065621 | 0.404694 |
| business | PC-LIN | T | same_content_nonself | 14.141371 | 0.155451 | 14.141371 | 21.596784 | 0.278676 | 4.754205 | 0.155451 | 0.007698 | 0.068901 | 0.407723 |
| business | PC-LOCAL4 | T | same_content_nonself | 14.127210 | 0.155379 | 14.127210 | 21.573390 | 0.278138 | 4.752319 | 0.155379 | 0.007696 | 0.068754 | 0.407552 |
| business | PC-FOURIER8 | T | same_content_nonself | 14.021198 | 0.154775 | 14.021198 | 21.398694 | 0.271890 | 4.737910 | 0.154775 | 0.007678 | 0.067109 | 0.406204 |
| business | PC-LIN | T | cross_content | 14.092106 | 0.155366 | 14.092106 | 21.516628 | 0.278539 | 4.745358 | 0.155366 | 0.007679 | 0.069042 | 0.407493 |
| business | PC-LOCAL4 | T | cross_content | 14.078247 | 0.155295 | 14.078247 | 21.493709 | 0.277974 | 4.743557 | 0.155295 | 0.007677 | 0.068884 | 0.407325 |
| business | PC-FOURIER8 | T | cross_content | 13.973918 | 0.154693 | 13.973918 | 21.321627 | 0.271609 | 4.729675 | 0.154693 | 0.007660 | 0.067188 | 0.405989 |
| content | PC-LIN | T | ID | 12.073188 | 0.144816 | 12.073188 | 18.239784 | 0.176936 | 4.387615 | 0.144816 | 0.007365 | 0.043665 | 0.383284 |
| content | PC-LOCAL4 | T | ID | 12.073523 | 0.144823 | 12.073523 | 18.240368 | 0.177162 | 4.387571 | 0.144823 | 0.007365 | 0.043736 | 0.383290 |
| content | PC-FOURIER8 | T | ID | 12.097836 | 0.144865 | 12.097836 | 18.283493 | 0.179841 | 4.385750 | 0.144865 | 0.007365 | 0.044545 | 0.383256 |
| content | PC-LIN | T | nonself | 14.652628 | 0.155193 | 14.652628 | 22.545377 | 0.278103 | 4.659559 | 0.155193 | 0.007654 | 0.071447 | 0.406607 |
| content | PC-LOCAL4 | T | nonself | 14.641464 | 0.155129 | 14.641464 | 22.527022 | 0.277572 | 4.657951 | 0.155129 | 0.007653 | 0.071295 | 0.406462 |
| content | PC-FOURIER8 | T | nonself | 14.539313 | 0.154578 | 14.539313 | 22.357487 | 0.271136 | 4.646068 | 0.154578 | 0.007638 | 0.069508 | 0.405278 |
| content | PC-LIN | T | marginal_including_self | 14.007768 | 0.152599 | 14.007768 | 21.468979 | 0.252811 | 4.591573 | 0.152599 | 0.007582 | 0.064502 | 0.400776 |
| content | PC-LOCAL4 | T | marginal_including_self | 13.999479 | 0.152553 | 13.999479 | 21.455358 | 0.252470 | 4.590356 | 0.152553 | 0.007581 | 0.064405 | 0.400669 |
| content | PC-FOURIER8 | T | marginal_including_self | 13.928944 | 0.152150 | 13.928944 | 21.338989 | 0.248312 | 4.580988 | 0.152150 | 0.007570 | 0.063267 | 0.399773 |
| content | PC-LIN | T | same_content_nonself | 14.652628 | 0.155193 | 14.652628 | 22.545377 | 0.278103 | 4.659559 | 0.155193 | 0.007654 | 0.071447 | 0.406607 |
| content | PC-LOCAL4 | T | same_content_nonself | 14.641464 | 0.155129 | 14.641464 | 22.527022 | 0.277572 | 4.657951 | 0.155129 | 0.007653 | 0.071295 | 0.406462 |
| content | PC-FOURIER8 | T | same_content_nonself | 14.539313 | 0.154578 | 14.539313 | 22.357487 | 0.271136 | 4.646068 | 0.154578 | 0.007638 | 0.069508 | 0.405278 |

## 冻结六类判别成本、父均值CE与八视图平均CE

| scope_kind | arm | path | assignment | task_score_squared_sum | parent_mean_CE | eight_view_mean_CE | truth_post_CE |
| --- | --- | --- | --- | --- | --- | --- | --- |
| content | PC-LIN | T | ID | 269.278145 | 6.388932 | 7.138501 | 0.552583 |
| content | PC-LOCAL4 | T | ID | 269.287903 | 6.389279 | 7.138509 | 0.552583 |
| content | PC-FOURIER8 | T | ID | 269.596296 | 6.390550 | 7.138785 | 0.552583 |
| content | PC-LIN | T | nonself | 302.495429 | 6.665693 | 7.407793 | 0.552583 |
| content | PC-LOCAL4 | T | nonself | 302.341161 | 6.663965 | 7.406045 | 0.552583 |
| content | PC-FOURIER8 | T | nonself | 300.839044 | 6.649364 | 7.391353 | 0.552583 |
| content | PC-LIN | T | marginal_including_self | 294.191108 | 6.596502 | 7.340470 | 0.552583 |
| content | PC-LOCAL4 | T | marginal_including_self | 294.077847 | 6.595293 | 7.339161 | 0.552583 |
| content | PC-FOURIER8 | T | marginal_including_self | 293.028357 | 6.584660 | 7.328211 | 0.552583 |

| scope_kind | arm | path | assignment | zero_task_score_squared_sum | zero_parent_mean_CE | zero_eight_view_mean_CE | truth_post_CE |
| --- | --- | --- | --- | --- | --- | --- | --- |
| content | PC-LIN | T | all | 284.764759 | 6.501540 | 7.240071 | 0.552583 |
| content | PC-LOCAL4 | T | all | 284.764759 | 6.501540 | 7.240071 | 0.552583 |
| content | PC-FOURIER8 | T | all | 284.764759 | 6.501540 | 7.240071 | 0.552583 |

task-score为||P6 W_eff(e−d)||²，P6=I−11ᵀ/6，W_eff=W_probe diag(scale_scope/scale_probe)。原raw前向与坐标表达已在评分器逐scope重放；bias/mu只在分数差中抵消，绝对CE使用完整冻结预处理。业务外task/CE/margin为NA；没有为其拟合probe。

## 真类对其余五类的margin及相对真实post误差

| scope_kind | arm | path | assignment | predicted_margin | truth_margin | margin_error | eight_view_mean_margin | absolute_margin_error | squared_margin_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| content | PC-LIN | T | ID | 4.241910 | 6.478869 | -2.236960 | 4.241910 | 7.986190 | 117.394698 |
| content | PC-LOCAL4 | T | ID | 4.241910 | 6.478869 | -2.236960 | 4.241910 | 7.986196 | 117.400705 |
| content | PC-FOURIER8 | T | ID | 4.241910 | 6.478869 | -2.236960 | 4.241910 | 7.985331 | 117.520516 |
| content | PC-LIN | T | nonself | 4.241910 | 6.478869 | -2.236960 | 4.241910 | 8.164836 | 129.777681 |
| content | PC-LOCAL4 | T | nonself | 4.241910 | 6.478869 | -2.236960 | 4.241910 | 8.163220 | 129.714444 |
| content | PC-FOURIER8 | T | nonself | 4.241910 | 6.478869 | -2.236960 | 4.241910 | 8.151225 | 129.125701 |
| content | PC-LIN | T | marginal_including_self | 4.241910 | 6.478869 | -2.236960 | 4.241910 | 8.120174 | 126.681935 |
| content | PC-LOCAL4 | T | marginal_including_self | 4.241910 | 6.478869 | -2.236960 | 4.241910 | 8.118964 | 126.636009 |
| content | PC-FOURIER8 | T | marginal_including_self | 4.241910 | 6.478869 | -2.236960 | 4.241910 | 8.109751 | 126.224405 |

完整五竞争类margin向量保留在封存附件，报告汇总其有符号/绝对/平方误差。下表标量为报告从同一接收者×供体五竞争类margin分别取最小值得到的派生读数：生成/真实post各自的真类分数减最高其他类分数，再求两者差；不是对五个margin_error取最小值。该派生读数只用已封存合法C评分，不拟合模型。

| scope_kind | arm | path | assignment | generated_true_minus_max_other | truth_true_minus_max_other | scalar_margin_error | absolute_scalar_margin_error | squared_scalar_margin_error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| content | PC-LIN | T | ID | -4.394950 | 2.846977 | -7.241927 | 9.411212 | 159.419013 |
| content | PC-LOCAL4 | T | ID | -4.395359 | 2.846977 | -7.242336 | 9.411379 | 159.436322 |
| content | PC-FOURIER8 | T | ID | -4.396569 | 2.846977 | -7.243546 | 9.411270 | 159.660350 |
| content | PC-LIN | T | nonself | -4.671723 | 2.846977 | -7.518700 | 9.724806 | 179.505985 |
| content | PC-LOCAL4 | T | nonself | -4.670020 | 2.846977 | -7.516997 | 9.722923 | 179.422958 |
| content | PC-FOURIER8 | T | nonself | -4.654951 | 2.846977 | -7.501928 | 9.707209 | 178.536698 |
| content | PC-LIN | T | marginal_including_self | -4.602530 | 2.846977 | -7.449507 | 9.646407 | 174.484242 |
| content | PC-LOCAL4 | T | marginal_including_self | -4.601355 | 2.846977 | -7.448332 | 9.645037 | 174.426299 |
| content | PC-FOURIER8 | T | marginal_including_self | -4.590355 | 2.846977 | -7.437332 | 9.633225 | 173.817611 |

更高置信度或margin不自动表示更正确。

## 仅评分期alpha与最优双射

| scope_kind | arm | alpha | gain_MSE | alpha_star_unrestricted |
| --- | --- | --- | --- | --- |
| business | PC-LIN | 0.000000 | 0.000000 | 1.133271 |
| business | PC-LIN | 0.500000 | 0.875578 | 1.133271 |
| business | PC-LIN | 1.000000 | 1.333792 | 1.133271 |
| business | PC-LIN | 1.500000 | 1.374641 | 1.133271 |
| business | PC-LIN | 2.000000 | 0.998125 | 1.133271 |
| business | PC-LOCAL4 | 0.000000 | 0.000000 | 1.142648 |
| business | PC-LOCAL4 | 0.500000 | 0.872395 | 1.142648 |
| business | PC-LOCAL4 | 1.000000 | 1.333955 | 1.142648 |
| business | PC-LOCAL4 | 1.500000 | 1.384680 | 1.142648 |
| business | PC-LOCAL4 | 2.000000 | 1.024570 | 1.142648 |
| business | PC-FOURIER8 | 0.000000 | 0.000000 | 1.227664 |
| business | PC-FOURIER8 | 0.500000 | 0.833050 | 1.227664 |
| business | PC-FOURIER8 | 1.000000 | 1.303371 | 1.227664 |
| business | PC-FOURIER8 | 1.500000 | 1.410963 | 1.227664 |
| business | PC-FOURIER8 | 2.000000 | 1.155826 | 1.227664 |
| content | PC-LIN | 0.000000 | 0.000000 | 1.092387 |
| content | PC-LIN | 0.500000 | 0.786326 | 1.092387 |
| content | PC-LIN | 1.000000 | 1.210723 | 1.092387 |
| content | PC-LIN | 1.500000 | 1.273193 | 1.092387 |
| content | PC-LIN | 2.000000 | 0.973734 | 1.092387 |
| content | PC-LOCAL4 | 0.000000 | 0.000000 | 1.100124 |
| content | PC-LOCAL4 | 0.500000 | 0.784086 | 1.100124 |
| content | PC-LOCAL4 | 1.000000 | 1.210388 | 1.100124 |
| content | PC-LOCAL4 | 1.500000 | 1.278907 | 1.100124 |
| content | PC-LOCAL4 | 2.000000 | 0.989642 | 1.100124 |
| content | PC-FOURIER8 | 0.000000 | 0.000000 | 1.166845 |
| content | PC-FOURIER8 | 0.500000 | 0.754296 | 1.166845 |
| content | PC-FOURIER8 | 1.000000 | 1.186075 | 1.166845 |
| content | PC-FOURIER8 | 1.500000 | 1.295339 | 1.166845 |
| content | PC-FOURIER8 | 2.000000 | 1.082086 | 1.166845 |

| scope_kind | arm | status | ID_minus_oracle_MSE | cost_MSE |
| --- | --- | --- | --- | --- |
| business | PC-LIN | complete | 0.134422 | 11.654448 |
| business | PC-LOCAL4 | complete | 0.132729 | 11.655978 |
| business | PC-FOURIER8 | complete | 0.123592 | 11.695698 |
| content | PC-LIN | complete | 0.058445 | 12.014743 |
| content | PC-LOCAL4 | complete | 0.057759 | 12.015764 |
| content | PC-FOURIER8 | complete | 0.054658 | 12.043178 |

alpha仅固定展示0/0.5/1/1.5/2和无约束解析alpha*=sum(w e·d)/sum(w||d||²)，可以为负，零能量为NA。未用这些结果重训或选正式alpha。oracle只在封存合法C矩阵上求完整双射，包含ID；not_run/not_available不填成零，也不输出训练路由或H结果。八视图平方误差恒等式不推广成CE恒等式。

## S组均值、有限CF与自身分支

| scope_kind | arm | path | assignment | CF_RMSE | centered_CF_RMSE | standard_all_group_mean_RMSE | standard_H96_group_mean_RMSE | standard_T11_group_mean_RMSE | standard_Q60_group_mean_RMSE | raw_all_group_mean_RMSE | raw_H96_group_mean_RMSE | raw_T11_group_mean_RMSE | raw_Q60_group_mean_RMSE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| business | ZERO | S | all | 0.574368 | 0.408219 | 2.879819 | 3.476837 | 0.445436 | 1.863567 | 0.348493 | 0.079508 | 0.223139 | 0.559336 |
| business | PC-LIN | S | all | 0.590076 | 0.389227 | 2.879819 | 3.476837 | 0.445436 | 1.863567 | 0.348493 | 0.079508 | 0.223139 | 0.559336 |
| business | PC-LOCAL4 | S | all | 0.589946 | 0.389132 | 2.879819 | 3.476837 | 0.445436 | 1.863567 | 0.348493 | 0.079508 | 0.223139 | 0.559336 |
| business | PC-FOURIER8 | S | all | 0.589116 | 0.389448 | 2.879819 | 3.476837 | 0.445436 | 1.863567 | 0.348493 | 0.079508 | 0.223139 | 0.559336 |
| content | ZERO | S | all | 0.670103 | 0.520659 | 2.915385 | 3.519875 | 0.507267 | 1.881022 | 0.357123 | 0.081154 | 0.250650 | 0.572222 |
| content | PC-LIN | S | all | 0.684482 | 0.502920 | 2.915385 | 3.519875 | 0.507267 | 1.881022 | 0.357123 | 0.081154 | 0.250650 | 0.572222 |
| content | PC-LOCAL4 | S | all | 0.684392 | 0.502948 | 2.915385 | 3.519875 | 0.507267 | 1.881022 | 0.357123 | 0.081154 | 0.250650 | 0.572222 |
| content | PC-FOURIER8 | S | all | 0.683629 | 0.503337 | 2.915385 | 3.519875 | 0.507267 | 1.881022 | 0.357123 | 0.081154 | 0.250650 | 0.572222 |

| scope_kind | arm | path | assignment | linear_squared_norm | nonlinear_squared_norm | twice_cross_term | total_squared_norm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| business | PC-LIN | T | all | 139.399859 | 0.000000 | 0.000000 | 139.399859 |
| business | PC-LIN | S | all | 204.084159 | 0.000000 | 0.000000 | 204.084159 |
| business | PC-LOCAL4 | T | all | 133.118647 | 0.054814 | 4.045404 | 137.218864 |
| business | PC-LOCAL4 | S | all | 195.217152 | 0.045460 | 4.532597 | 199.795208 |
| business | PC-FOURIER8 | T | all | 105.329482 | 0.914023 | 14.907927 | 121.151433 |
| business | PC-FOURIER8 | S | all | 152.480866 | 1.043375 | 18.291642 | 171.815884 |
| content | PC-LIN | T | all | 120.884010 | 0.000000 | 0.000000 | 120.884010 |
| content | PC-LIN | S | all | 190.141384 | 0.000000 | 0.000000 | 190.141384 |
| content | PC-LOCAL4 | T | all | 115.344424 | 0.061771 | 4.093521 | 119.499715 |
| content | PC-LOCAL4 | S | all | 182.276815 | 0.049930 | 4.697251 | 187.023996 |
| content | PC-FOURIER8 | T | all | 91.286061 | 0.880323 | 15.554034 | 107.720419 |
| content | PC-FOURIER8 | S | all | 141.773928 | 1.149960 | 20.985368 | 163.909256 |

S源pre生成路径与目标post没有同父真值，只报告组均值/分布；不按重复号伪造恢复误差或真类margin。CF来自scope训练C-only的24冻结频点，不识别完整分布或真实传递函数。各头内部线性平方范数＋非线性平方范数＋两倍交叉项构成修正范数；LOCAL/Fourier减独立LIN不能解释成自身非线性分支。
