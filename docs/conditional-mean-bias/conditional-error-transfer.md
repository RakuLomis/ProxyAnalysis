# CMB1 合法C条件误差与迁移诊断

已封存外scope：480/480；完整状态：True。

以下为当前父scope坐标内、合法C的描述性误差，各scope训练集和尺度不同。源pre路径S与目标pre路径T分开；原单位和标准单位、H96/T11/Q60分开；局部MSE不能替代H分类。逐父诊断可改变父间形状，正式材料只施加业务常量，两种模式不能混写。

| scope_kind | arm | path | mode | raw_all_RMSE | raw_all_signed_mean | standard_all_RMSE | standard_all_signed_mean | raw_H96_RMSE | raw_H96_signed_mean | standard_H96_RMSE | standard_H96_signed_mean | raw_T11_RMSE | raw_T11_signed_mean | standard_T11_RMSE | standard_T11_signed_mean | raw_Q60_RMSE | raw_Q60_signed_mean | standard_Q60_RMSE | standard_Q60_signed_mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| business | P-RAW | S | uncorrected | 0.348493 | 0.011978 | 2.879819 | 0.575595 | 0.079508 | -0.000000 | 3.476837 | 0.920046 | 0.223139 | 0.052291 | 0.445436 | 0.128709 | 0.559336 | 0.023753 | 1.863567 | 0.106404 |
| business | P-RAW | T | uncorrected | 0.332915 | 0.003873 | 2.997016 | 0.571834 | 0.076741 | 0.000000 | 3.657978 | 0.952072 | 0.141865 | 0.030642 | 0.295766 | 0.087302 | 0.542367 | 0.005162 | 1.846441 | 0.052283 |
| business | G-RAW | S | uncorrected | 0.393595 | 0.030453 | 5.452468 | 0.886306 | 0.087703 | -0.000000 | 6.907405 | 1.464594 | 0.437396 | 0.226352 | 0.851731 | 0.460957 | 0.617161 | 0.043264 | 2.241442 | 0.039027 |
| business | G-RAW | T | uncorrected | 0.389317 | 0.031807 | 5.444166 | 0.880049 | 0.087330 | 0.000000 | 6.890058 | 1.445909 | 0.430929 | 0.230696 | 0.833429 | 0.470704 | 0.610684 | 0.046235 | 2.213600 | 0.049721 |
| business | P-CONST | S | parent-conditional-diagnostic | 0.119526 | 0.008287 | 0.787886 | 0.002983 | 0.020599 | -0.000000 | 0.939267 | -0.035892 | 0.155765 | 0.023199 | 0.325239 | 0.044953 | 0.183425 | 0.018812 | 0.510692 | 0.057488 |
| business | P-CONST | S | group-constant-translation | 0.119526 | 0.008287 | 0.787886 | 0.002983 | 0.020599 | -0.000000 | 0.939267 | -0.035892 | 0.155765 | 0.023199 | 0.325239 | 0.044953 | 0.183425 | 0.018812 | 0.510692 | 0.057488 |
| business | P-CONST | T | parent-conditional-diagnostic | 0.079018 | 0.000182 | 0.690230 | -0.000779 | 0.014677 | 0.000000 | 0.860518 | -0.003865 | 0.079183 | 0.001550 | 0.170758 | 0.003546 | 0.124645 | 0.000222 | 0.344435 | 0.003366 |
| business | P-CONST | T | group-constant-translation | 0.079018 | 0.000182 | 0.690230 | -0.000779 | 0.014677 | 0.000000 | 0.860518 | -0.003865 | 0.079183 | 0.001550 | 0.170758 | 0.003546 | 0.124645 | 0.000222 | 0.344435 | 0.003366 |
| business | P-LIN | S | parent-conditional-diagnostic | 0.117120 | 0.005315 | 0.759359 | 0.016034 | 0.021833 | -0.000000 | 0.902716 | 0.000349 | 0.159915 | 0.010318 | 0.339999 | 0.022578 | 0.178438 | 0.012902 | 0.497481 | 0.039930 |
| business | P-LIN | S | group-constant-translation | 0.117120 | 0.005315 | 0.759359 | 0.016034 | 0.021833 | -0.000000 | 0.902716 | 0.000349 | 0.159915 | 0.010318 | 0.339999 | 0.022578 | 0.178438 | 0.012902 | 0.497481 | 0.039930 |
| business | P-LIN | T | parent-conditional-diagnostic | 0.074711 | -0.000077 | 0.656496 | 0.002615 | 0.015760 | 0.000000 | 0.819419 | 0.004275 | 0.069190 | 0.000879 | 0.162747 | 0.004223 | 0.118655 | -0.000377 | 0.331228 | -0.000337 |
| business | P-LIN | T | group-constant-translation | 0.074711 | -0.000077 | 0.656496 | 0.002615 | 0.015760 | 0.000000 | 0.819419 | 0.004275 | 0.069190 | 0.000879 | 0.162747 | 0.004223 | 0.118655 | -0.000377 | 0.331228 | -0.000337 |
| business | P-LOCAL4 | S | parent-conditional-diagnostic | 0.117006 | 0.005324 | 0.755263 | 0.015760 | 0.021786 | -0.000000 | 0.897354 | -0.000076 | 0.159652 | 0.010570 | 0.339417 | 0.023033 | 0.178281 | 0.012879 | 0.496761 | 0.039764 |
| business | P-LOCAL4 | S | group-constant-translation | 0.117006 | 0.005324 | 0.755263 | 0.015760 | 0.021786 | -0.000000 | 0.897354 | -0.000076 | 0.159652 | 0.010570 | 0.339417 | 0.023033 | 0.178281 | 0.012879 | 0.496761 | 0.039764 |
| business | P-LOCAL4 | T | parent-conditional-diagnostic | 0.074624 | -0.000081 | 0.653232 | 0.002447 | 0.015717 | 0.000000 | 0.815170 | 0.004040 | 0.069168 | 0.001015 | 0.162609 | 0.004482 | 0.118514 | -0.000413 | 0.330550 | -0.000476 |
| business | P-LOCAL4 | T | group-constant-translation | 0.074624 | -0.000081 | 0.653232 | 0.002447 | 0.015717 | 0.000000 | 0.815170 | 0.004040 | 0.069168 | 0.001015 | 0.162609 | 0.004482 | 0.118514 | -0.000413 | 0.330550 | -0.000476 |
| business | P-FOURIER8 | S | parent-conditional-diagnostic | 0.116328 | 0.005621 | 0.740928 | 0.015345 | 0.021512 | -0.000000 | 0.878843 | -0.002135 | 0.158184 | 0.012115 | 0.336293 | 0.025971 | 0.177346 | 0.013423 | 0.492937 | 0.041365 |
| business | P-FOURIER8 | S | group-constant-translation | 0.116328 | 0.005621 | 0.740928 | 0.015345 | 0.021512 | -0.000000 | 0.878843 | -0.002135 | 0.158184 | 0.012115 | 0.336293 | 0.025971 | 0.177346 | 0.013423 | 0.492937 | 0.041365 |
| business | P-FOURIER8 | T | parent-conditional-diagnostic | 0.074235 | 0.000046 | 0.642659 | 0.002632 | 0.015464 | 0.000000 | 0.801568 | 0.003464 | 0.069346 | 0.001572 | 0.162494 | 0.005712 | 0.117836 | -0.000159 | 0.327227 | 0.000735 |
| business | P-FOURIER8 | T | group-constant-translation | 0.074235 | 0.000046 | 0.642659 | 0.002632 | 0.015464 | 0.000000 | 0.801568 | 0.003464 | 0.069346 | 0.001572 | 0.162494 | 0.005712 | 0.117836 | -0.000159 | 0.327227 | 0.000735 |
| business | G-CONST | S | parent-conditional-diagnostic | 0.149575 | 0.001320 | 0.794597 | 0.006782 | 0.021033 | -0.000000 | 0.918412 | 0.009475 | 0.184445 | 0.003161 | 0.412184 | 0.010621 | 0.233495 | 0.003095 | 0.586186 | 0.001769 |
| business | G-CONST | S | group-constant-translation | 0.149575 | 0.001320 | 0.794597 | 0.006782 | 0.021033 | -0.000000 | 0.918412 | 0.009475 | 0.184445 | 0.003161 | 0.412184 | 0.010621 | 0.233495 | 0.003095 | 0.586186 | 0.001769 |
| business | G-CONST | T | parent-conditional-diagnostic | 0.142687 | 0.002674 | 0.747898 | 0.000525 | 0.020330 | 0.000000 | 0.862636 | -0.009209 | 0.163338 | 0.007505 | 0.366444 | 0.020368 | 0.224475 | 0.006066 | 0.547403 | 0.012463 |
| business | G-CONST | T | group-constant-translation | 0.142687 | 0.002674 | 0.747898 | 0.000525 | 0.020330 | 0.000000 | 0.862636 | -0.009209 | 0.163338 | 0.007505 | 0.366444 | 0.020368 | 0.224475 | 0.006066 | 0.547403 | 0.012463 |
| business | G-LIN | S | parent-conditional-diagnostic | 0.158447 | 0.006268 | 0.729814 | 0.028644 | 0.022683 | -0.000000 | 0.812189 | 0.029968 | 0.204599 | 0.023923 | 0.482188 | 0.066835 | 0.245939 | 0.013061 | 0.595579 | 0.019525 |
| business | G-LIN | S | group-constant-translation | 0.158447 | 0.006268 | 0.729814 | 0.028644 | 0.022683 | -0.000000 | 0.812189 | 0.029968 | 0.204599 | 0.023923 | 0.482188 | 0.066835 | 0.245939 | 0.013061 | 0.595579 | 0.019525 |
| business | G-LIN | T | parent-conditional-diagnostic | 0.150463 | 0.006355 | 0.706409 | 0.014900 | 0.021826 | 0.000000 | 0.792224 | 0.003995 | 0.179364 | 0.017751 | 0.434041 | 0.056047 | 0.235844 | 0.014433 | 0.564441 | 0.024803 |
| business | G-LIN | T | group-constant-translation | 0.150463 | 0.006355 | 0.706409 | 0.014900 | 0.021826 | 0.000000 | 0.792224 | 0.003995 | 0.179364 | 0.017751 | 0.434041 | 0.056047 | 0.235844 | 0.014433 | 0.564441 | 0.024803 |
| business | G-LOCAL4 | S | parent-conditional-diagnostic | 0.158260 | 0.006162 | 0.731239 | 0.028498 | 0.022652 | -0.000000 | 0.814489 | 0.030209 | 0.204043 | 0.023536 | 0.480662 | 0.065879 | 0.245698 | 0.012837 | 0.595256 | 0.018907 |
| business | G-LOCAL4 | S | group-constant-translation | 0.158260 | 0.006162 | 0.731239 | 0.028498 | 0.022652 | -0.000000 | 0.814489 | 0.030209 | 0.204043 | 0.023536 | 0.480662 | 0.065879 | 0.245698 | 0.012837 | 0.595256 | 0.018907 |
| business | G-LOCAL4 | T | parent-conditional-diagnostic | 0.150331 | 0.006277 | 0.707380 | 0.014756 | 0.021801 | 0.000000 | 0.793852 | 0.004078 | 0.178980 | 0.017479 | 0.432822 | 0.055329 | 0.235671 | 0.014267 | 0.564134 | 0.024401 |
| business | G-LOCAL4 | T | group-constant-translation | 0.150331 | 0.006277 | 0.707380 | 0.014756 | 0.021801 | 0.000000 | 0.793852 | 0.004078 | 0.178980 | 0.017479 | 0.432822 | 0.055329 | 0.235671 | 0.014267 | 0.564134 | 0.024401 |
| business | G-FOURIER8 | S | parent-conditional-diagnostic | 0.156762 | 0.005760 | 0.730431 | 0.027466 | 0.022436 | -0.000000 | 0.815396 | 0.029781 | 0.200342 | 0.021421 | 0.470630 | 0.060824 | 0.243635 | 0.012106 | 0.592092 | 0.017646 |
| business | G-FOURIER8 | S | group-constant-translation | 0.156762 | 0.005760 | 0.730431 | 0.027466 | 0.022436 | -0.000000 | 0.815396 | 0.029781 | 0.200342 | 0.021421 | 0.470630 | 0.060824 | 0.243635 | 0.012106 | 0.592092 | 0.017646 |
| business | G-FOURIER8 | T | parent-conditional-diagnostic | 0.149324 | 0.006149 | 0.704918 | 0.013913 | 0.021629 | 0.000000 | 0.792091 | 0.002693 | 0.176872 | 0.016881 | 0.425182 | 0.053189 | 0.234202 | 0.014020 | 0.561120 | 0.024665 |
| business | G-FOURIER8 | T | group-constant-translation | 0.149324 | 0.006149 | 0.704918 | 0.013913 | 0.021629 | 0.000000 | 0.792091 | 0.002693 | 0.176872 | 0.016881 | 0.425182 | 0.053189 | 0.234202 | 0.014020 | 0.561120 | 0.024665 |
| business | P-LOCAL4-GroupTarget | S | parent-conditional-diagnostic | 0.113630 | 0.008028 | 0.750519 | 0.025671 | 0.020486 | -0.000000 | 0.893723 | 0.009801 | 0.163953 | 0.029477 | 0.363647 | 0.066248 | 0.172057 | 0.016940 | 0.484914 | 0.043623 |
| business | P-LOCAL4-GroupTarget | S | group-constant-translation | 0.113630 | 0.008028 | 0.750519 | 0.025671 | 0.020486 | -0.000000 | 0.893723 | 0.009801 | 0.163953 | 0.029477 | 0.363647 | 0.066248 | 0.172057 | 0.016940 | 0.484914 | 0.043623 |
| business | P-LOCAL4-GroupTarget | T | parent-conditional-diagnostic | 0.080280 | 0.000530 | 0.660017 | 0.004821 | 0.015693 | 0.000000 | 0.818912 | 0.006666 | 0.108757 | 0.005696 | 0.252703 | 0.018295 | 0.122192 | 0.000431 | 0.337351 | -0.000601 |
| business | P-LOCAL4-GroupTarget | T | group-constant-translation | 0.080280 | 0.000530 | 0.660017 | 0.004821 | 0.015693 | 0.000000 | 0.818912 | 0.006666 | 0.108757 | 0.005696 | 0.252703 | 0.018295 | 0.122192 | 0.000431 | 0.337351 | -0.000601 |
| business | P-FOURIER8-GroupTarget | S | parent-conditional-diagnostic | 0.112974 | 0.007967 | 0.736648 | 0.023828 | 0.020392 | -0.000000 | 0.875667 | 0.006542 | 0.161413 | 0.029130 | 0.355885 | 0.064624 | 0.171320 | 0.016833 | 0.482324 | 0.044005 |
| business | P-FOURIER8-GroupTarget | S | group-constant-translation | 0.112974 | 0.007967 | 0.736648 | 0.023828 | 0.020392 | -0.000000 | 0.875667 | 0.006542 | 0.161413 | 0.029130 | 0.355885 | 0.064624 | 0.171320 | 0.016833 | 0.482324 | 0.044005 |
| business | P-FOURIER8-GroupTarget | T | parent-conditional-diagnostic | 0.079112 | 0.000462 | 0.648585 | 0.004142 | 0.015431 | 0.000000 | 0.804858 | 0.005441 | 0.104840 | 0.005373 | 0.242603 | 0.017031 | 0.120798 | 0.000301 | 0.333031 | -0.000298 |
| business | P-FOURIER8-GroupTarget | T | group-constant-translation | 0.079112 | 0.000462 | 0.648585 | 0.004142 | 0.015431 | 0.000000 | 0.804858 | 0.005441 | 0.104840 | 0.005373 | 0.242603 | 0.017031 | 0.120798 | 0.000301 | 0.333031 | -0.000298 |
| business | R | R | reference | 0.102077 | 0.006947 | 0.409246 | 0.031689 | 0.018611 | -0.000000 | 0.432907 | 0.025631 | 0.183157 | 0.041949 | 0.406253 | 0.097491 | 0.147588 | 0.011644 | 0.347635 | 0.029319 |
| content | P-RAW | S | uncorrected | 0.357123 | 0.012458 | 2.915385 | 0.589685 | 0.081154 | -0.000000 | 3.519875 | 0.943965 | 0.250650 | 0.053047 | 0.507267 | 0.128059 | 0.572222 | 0.024949 | 1.881022 | 0.107468 |
| content | P-RAW | T | uncorrected | 0.336992 | 0.003943 | 3.039913 | 0.584338 | 0.077500 | 0.000000 | 3.718097 | 0.975856 | 0.157864 | 0.030454 | 0.323009 | 0.084928 | 0.548241 | 0.005392 | 1.850922 | 0.049468 |
| content | G-RAW | S | uncorrected | 0.394742 | 0.029881 | 5.578378 | 0.931829 | 0.088326 | -0.000000 | 7.096129 | 1.544626 | 0.446966 | 0.225264 | 0.861018 | 0.452355 | 0.617240 | 0.041871 | 2.218995 | 0.039257 |
| content | G-RAW | T | uncorrected | 0.392458 | 0.030073 | 5.586830 | 0.922037 | 0.087801 | 0.000000 | 7.099265 | 1.525778 | 0.442518 | 0.226182 | 0.840805 | 0.453955 | 0.613943 | 0.042236 | 2.197693 | 0.041867 |
| content | P-CONST | S | parent-conditional-diagnostic | 0.136066 | 0.008624 | 0.843106 | 0.001833 | 0.023919 | -0.000000 | 0.983013 | -0.037820 | 0.188716 | 0.023004 | 0.396533 | 0.043088 | 0.207523 | 0.019786 | 0.587606 | 0.057715 |
| content | P-CONST | S | group-constant-translation | 0.136066 | 0.008624 | 0.843106 | 0.001833 | 0.023919 | -0.000000 | 0.983013 | -0.037820 | 0.188716 | 0.023004 | 0.396533 | 0.043088 | 0.207523 | 0.019786 | 0.587606 | 0.057715 |
| content | P-CONST | T | parent-conditional-diagnostic | 0.089439 | 0.000110 | 0.806144 | -0.003513 | 0.016678 | 0.000000 | 0.999439 | -0.005929 | 0.097781 | 0.000411 | 0.200097 | -0.000043 | 0.140070 | 0.000230 | 0.407527 | -0.000284 |
| content | P-CONST | T | group-constant-translation | 0.089439 | 0.000110 | 0.806144 | -0.003513 | 0.016678 | 0.000000 | 0.999439 | -0.005929 | 0.097781 | 0.000411 | 0.200097 | -0.000043 | 0.140070 | 0.000230 | 0.407527 | -0.000284 |
| content | P-LIN | S | parent-conditional-diagnostic | 0.129855 | 0.006084 | 0.690046 | 0.014980 | 0.023600 | -0.000000 | 0.775272 | -0.004376 | 0.191840 | 0.011149 | 0.404907 | 0.021224 | 0.195683 | 0.014889 | 0.547839 | 0.044805 |
| content | P-LIN | S | group-constant-translation | 0.129855 | 0.006084 | 0.690046 | 0.014980 | 0.023600 | -0.000000 | 0.775272 | -0.004376 | 0.191840 | 0.011149 | 0.404907 | 0.021224 | 0.195683 | 0.014889 | 0.547839 | 0.044805 |
| content | P-LIN | T | parent-conditional-diagnostic | 0.075431 | 0.000016 | 0.610301 | -0.001990 | 0.015245 | 0.000000 | 0.745631 | -0.003032 | 0.073475 | -0.000114 | 0.157070 | -0.001033 | 0.119310 | 0.000066 | 0.349088 | -0.000498 |
| content | P-LIN | T | group-constant-translation | 0.075431 | 0.000016 | 0.610301 | -0.001990 | 0.015245 | 0.000000 | 0.745631 | -0.003032 | 0.073475 | -0.000114 | 0.157070 | -0.001033 | 0.119310 | 0.000066 | 0.349088 | -0.000498 |
| content | P-LOCAL4 | S | parent-conditional-diagnostic | 0.129831 | 0.006093 | 0.689586 | 0.014890 | 0.023590 | -0.000000 | 0.774637 | -0.004523 | 0.191720 | 0.011248 | 0.404656 | 0.021382 | 0.195665 | 0.014897 | 0.547800 | 0.044761 |
| content | P-LOCAL4 | S | group-constant-translation | 0.129831 | 0.006093 | 0.689586 | 0.014890 | 0.023590 | -0.000000 | 0.774637 | -0.004523 | 0.191720 | 0.011248 | 0.404656 | 0.021382 | 0.195665 | 0.014897 | 0.547800 | 0.044761 |
| content | P-LOCAL4 | T | parent-conditional-diagnostic | 0.075457 | 0.000014 | 0.610092 | -0.001982 | 0.015238 | 0.000000 | 0.745342 | -0.003004 | 0.073598 | -0.000127 | 0.157262 | -0.001059 | 0.119340 | 0.000062 | 0.349077 | -0.000516 |
| content | P-LOCAL4 | T | group-constant-translation | 0.075457 | 0.000014 | 0.610092 | -0.001982 | 0.015238 | 0.000000 | 0.745342 | -0.003004 | 0.073598 | -0.000127 | 0.157262 | -0.001059 | 0.119340 | 0.000062 | 0.349077 | -0.000516 |
| content | P-FOURIER8 | S | parent-conditional-diagnostic | 0.129401 | 0.006225 | 0.689742 | 0.014148 | 0.023517 | -0.000000 | 0.775740 | -0.006081 | 0.190589 | 0.012098 | 0.402312 | 0.022774 | 0.195127 | 0.015108 | 0.546091 | 0.044933 |
| content | P-FOURIER8 | S | group-constant-translation | 0.129401 | 0.006225 | 0.689742 | 0.014148 | 0.023517 | -0.000000 | 0.775740 | -0.006081 | 0.190589 | 0.012098 | 0.402312 | 0.022774 | 0.195127 | 0.015108 | 0.546091 | 0.044933 |
| content | P-FOURIER8 | T | parent-conditional-diagnostic | 0.075468 | 0.000025 | 0.612283 | -0.001964 | 0.015182 | 0.000000 | 0.748857 | -0.003038 | 0.074975 | -0.000096 | 0.159498 | -0.000995 | 0.119183 | 0.000087 | 0.347643 | -0.000424 |
| content | P-FOURIER8 | T | group-constant-translation | 0.075468 | 0.000025 | 0.612283 | -0.001964 | 0.015182 | 0.000000 | 0.748857 | -0.003038 | 0.074975 | -0.000096 | 0.159498 | -0.000995 | 0.119183 | 0.000087 | 0.347643 | -0.000424 |
| content | G-CONST | S | parent-conditional-diagnostic | 0.143233 | -0.000611 | 0.870138 | 0.005876 | 0.022450 | -0.000000 | 1.032351 | 0.013767 | 0.198713 | -0.002142 | 0.430837 | -0.005487 | 0.219088 | -0.001307 | 0.558405 | -0.004665 |
| content | G-CONST | S | group-constant-translation | 0.143233 | -0.000611 | 0.870138 | 0.005876 | 0.022450 | -0.000000 | 1.032351 | 0.013767 | 0.198713 | -0.002142 | 0.430837 | -0.005487 | 0.219088 | -0.001307 | 0.558405 | -0.004665 |
| content | G-CONST | T | parent-conditional-diagnostic | 0.143322 | -0.000419 | 0.912068 | -0.003916 | 0.022095 | 0.000000 | 1.091640 | -0.005081 | 0.191179 | -0.001225 | 0.393575 | -0.003888 | 0.220443 | -0.000942 | 0.552514 | -0.002056 |
| content | G-CONST | T | group-constant-translation | 0.143322 | -0.000419 | 0.912068 | -0.003916 | 0.022095 | 0.000000 | 1.091640 | -0.005081 | 0.191179 | -0.001225 | 0.393575 | -0.003888 | 0.220443 | -0.000942 | 0.552514 | -0.002056 |
| content | G-LIN | S | parent-conditional-diagnostic | 0.135729 | 0.000388 | 0.668293 | 0.013476 | 0.022037 | -0.000000 | 0.751862 | 0.021992 | 0.198070 | 0.006900 | 0.428456 | 0.011428 | 0.205677 | -0.000186 | 0.524836 | 0.000228 |
| content | G-LIN | S | group-constant-translation | 0.135729 | 0.000388 | 0.668293 | 0.013476 | 0.022037 | -0.000000 | 0.751862 | 0.021992 | 0.198070 | 0.006900 | 0.428456 | 0.011428 | 0.205677 | -0.000186 | 0.524836 | 0.000228 |
| content | G-LIN | T | parent-conditional-diagnostic | 0.132414 | -0.000684 | 0.706162 | -0.004330 | 0.021134 | 0.000000 | 0.809611 | -0.005032 | 0.178541 | -0.002655 | 0.378039 | -0.007036 | 0.203367 | -0.001418 | 0.519612 | -0.002713 |
| content | G-LIN | T | group-constant-translation | 0.132414 | -0.000684 | 0.706162 | -0.004330 | 0.021134 | 0.000000 | 0.809611 | -0.005032 | 0.178541 | -0.002655 | 0.378039 | -0.007036 | 0.203367 | -0.001418 | 0.519612 | -0.002713 |
| content | G-LOCAL4 | S | parent-conditional-diagnostic | 0.135691 | 0.000369 | 0.669221 | 0.013476 | 0.022031 | -0.000000 | 0.753286 | 0.022105 | 0.197926 | 0.006827 | 0.428142 | 0.011316 | 0.205637 | -0.000226 | 0.524775 | 0.000064 |
| content | G-LOCAL4 | S | group-constant-translation | 0.135691 | 0.000369 | 0.669221 | 0.013476 | 0.022031 | -0.000000 | 0.753286 | 0.022105 | 0.197926 | 0.006827 | 0.428142 | 0.011316 | 0.205637 | -0.000226 | 0.524775 | 0.000064 |
| content | G-LOCAL4 | T | parent-conditional-diagnostic | 0.132435 | -0.000681 | 0.706707 | -0.004289 | 0.021131 | 0.000000 | 0.810421 | -0.004964 | 0.178628 | -0.002625 | 0.378084 | -0.006963 | 0.203391 | -0.001414 | 0.519563 | -0.002718 |
| content | G-LOCAL4 | T | group-constant-translation | 0.132435 | -0.000681 | 0.706707 | -0.004289 | 0.021131 | 0.000000 | 0.810421 | -0.004964 | 0.178628 | -0.002625 | 0.378084 | -0.006963 | 0.203391 | -0.001414 | 0.519563 | -0.002718 |
| content | G-FOURIER8 | S | parent-conditional-diagnostic | 0.135090 | 0.000048 | 0.676966 | 0.013322 | 0.021948 | -0.000000 | 0.765538 | 0.023436 | 0.196303 | 0.005098 | 0.424937 | 0.008046 | 0.204860 | -0.000801 | 0.523537 | -0.001894 |
| content | G-FOURIER8 | S | group-constant-translation | 0.135090 | 0.000048 | 0.676966 | 0.013322 | 0.021948 | -0.000000 | 0.765538 | 0.023436 | 0.196303 | 0.005098 | 0.424937 | 0.008046 | 0.204860 | -0.000801 | 0.523537 | -0.001894 |
| content | G-FOURIER8 | T | parent-conditional-diagnostic | 0.132551 | -0.000673 | 0.710008 | -0.004109 | 0.021119 | 0.000000 | 0.815372 | -0.004691 | 0.179579 | -0.002552 | 0.378658 | -0.006759 | 0.203434 | -0.001404 | 0.518994 | -0.002693 |
| content | G-FOURIER8 | T | group-constant-translation | 0.132551 | -0.000673 | 0.710008 | -0.004109 | 0.021119 | 0.000000 | 0.815372 | -0.004691 | 0.179579 | -0.002552 | 0.378658 | -0.006759 | 0.203434 | -0.001404 | 0.518994 | -0.002693 |
| content | P-LOCAL4-GroupTarget | S | parent-conditional-diagnostic | 0.123723 | 0.008388 | 0.678716 | 0.022710 | 0.022589 | -0.000000 | 0.766793 | 0.002584 | 0.177204 | 0.026510 | 0.379290 | 0.052187 | 0.187438 | 0.018486 | 0.531799 | 0.049509 |
| content | P-LOCAL4-GroupTarget | S | group-constant-translation | 0.123723 | 0.008388 | 0.678716 | 0.022710 | 0.022589 | -0.000000 | 0.766793 | 0.002584 | 0.177204 | 0.026510 | 0.379290 | 0.052187 | 0.187438 | 0.018486 | 0.531799 | 0.049509 |
| content | P-LOCAL4-GroupTarget | T | parent-conditional-diagnostic | 0.082193 | 0.000247 | 0.618237 | -0.000874 | 0.016474 | 0.000000 | 0.751148 | -0.002246 | 0.105437 | 0.000321 | 0.221615 | -0.000394 | 0.126223 | 0.000627 | 0.360251 | 0.001233 |
| content | P-LOCAL4-GroupTarget | T | group-constant-translation | 0.082193 | 0.000247 | 0.618237 | -0.000874 | 0.016474 | 0.000000 | 0.751148 | -0.002246 | 0.105437 | 0.000321 | 0.221615 | -0.000394 | 0.126223 | 0.000627 | 0.360251 | 0.001233 |
| content | P-FOURIER8-GroupTarget | S | parent-conditional-diagnostic | 0.123871 | 0.008349 | 0.680163 | 0.021447 | 0.022655 | -0.000000 | 0.769013 | 0.000593 | 0.177614 | 0.026244 | 0.379234 | 0.051298 | 0.187641 | 0.018428 | 0.531631 | 0.049342 |
| content | P-FOURIER8-GroupTarget | S | group-constant-translation | 0.123871 | 0.008349 | 0.680163 | 0.021447 | 0.022655 | -0.000000 | 0.769013 | 0.000593 | 0.177614 | 0.026244 | 0.379234 | 0.051298 | 0.187641 | 0.018428 | 0.531631 | 0.049342 |
| content | P-FOURIER8-GroupTarget | T | parent-conditional-diagnostic | 0.081709 | 0.000244 | 0.619940 | -0.000939 | 0.016357 | 0.000000 | 0.754376 | -0.002340 | 0.104330 | 0.000354 | 0.218708 | -0.000285 | 0.125557 | 0.000613 | 0.358001 | 0.001182 |
| content | P-FOURIER8-GroupTarget | T | group-constant-translation | 0.081709 | 0.000244 | 0.619940 | -0.000939 | 0.016357 | 0.000000 | 0.754376 | -0.002340 | 0.104330 | 0.000354 | 0.218708 | -0.000285 | 0.125557 | 0.000613 | 0.358001 | 0.001182 |
| content | R | R | reference | 0.102296 | 0.003129 | 0.425406 | 0.017271 | 0.019340 | -0.000000 | 0.439503 | 0.014935 | 0.151510 | 0.008953 | 0.342023 | 0.022111 | 0.153488 | 0.007067 | 0.397569 | 0.020121 |

## 合法probe margin

| scope_kind | arm | path | mode | error |
| --- | --- | --- | --- | --- |
| business | P-RAW | S | uncorrected | NA |
| business | P-RAW | T | uncorrected | NA |
| business | G-RAW | S | uncorrected | NA |
| business | G-RAW | T | uncorrected | NA |
| business | P-CONST | S | parent-conditional-diagnostic | NA |
| business | P-CONST | S | group-constant-translation | NA |
| business | P-CONST | T | parent-conditional-diagnostic | NA |
| business | P-CONST | T | group-constant-translation | NA |
| business | P-LIN | S | parent-conditional-diagnostic | NA |
| business | P-LIN | S | group-constant-translation | NA |
| business | P-LIN | T | parent-conditional-diagnostic | NA |
| business | P-LIN | T | group-constant-translation | NA |
| business | P-LOCAL4 | S | parent-conditional-diagnostic | NA |
| business | P-LOCAL4 | S | group-constant-translation | NA |
| business | P-LOCAL4 | T | parent-conditional-diagnostic | NA |
| business | P-LOCAL4 | T | group-constant-translation | NA |
| business | P-FOURIER8 | S | parent-conditional-diagnostic | NA |
| business | P-FOURIER8 | S | group-constant-translation | NA |
| business | P-FOURIER8 | T | parent-conditional-diagnostic | NA |
| business | P-FOURIER8 | T | group-constant-translation | NA |
| business | G-CONST | S | parent-conditional-diagnostic | NA |
| business | G-CONST | S | group-constant-translation | NA |
| business | G-CONST | T | parent-conditional-diagnostic | NA |
| business | G-CONST | T | group-constant-translation | NA |
| business | G-LIN | S | parent-conditional-diagnostic | NA |
| business | G-LIN | S | group-constant-translation | NA |
| business | G-LIN | T | parent-conditional-diagnostic | NA |
| business | G-LIN | T | group-constant-translation | NA |
| business | G-LOCAL4 | S | parent-conditional-diagnostic | NA |
| business | G-LOCAL4 | S | group-constant-translation | NA |
| business | G-LOCAL4 | T | parent-conditional-diagnostic | NA |
| business | G-LOCAL4 | T | group-constant-translation | NA |
| business | G-FOURIER8 | S | parent-conditional-diagnostic | NA |
| business | G-FOURIER8 | S | group-constant-translation | NA |
| business | G-FOURIER8 | T | parent-conditional-diagnostic | NA |
| business | G-FOURIER8 | T | group-constant-translation | NA |
| business | P-LOCAL4-GroupTarget | S | parent-conditional-diagnostic | NA |
| business | P-LOCAL4-GroupTarget | S | group-constant-translation | NA |
| business | P-LOCAL4-GroupTarget | T | parent-conditional-diagnostic | NA |
| business | P-LOCAL4-GroupTarget | T | group-constant-translation | NA |
| business | P-FOURIER8-GroupTarget | S | parent-conditional-diagnostic | NA |
| business | P-FOURIER8-GroupTarget | S | group-constant-translation | NA |
| business | P-FOURIER8-GroupTarget | T | parent-conditional-diagnostic | NA |
| business | P-FOURIER8-GroupTarget | T | group-constant-translation | NA |
| business | R | R | reference | NA |
| content | P-RAW | S | uncorrected | -2.360434 |
| content | P-RAW | T | uncorrected | -2.236960 |
| content | G-RAW | S | uncorrected | -5.493839 |
| content | G-RAW | T | uncorrected | -5.387232 |
| content | P-CONST | S | parent-conditional-diagnostic | -2.130261 |
| content | P-CONST | S | group-constant-translation | -2.130261 |
| content | P-CONST | T | parent-conditional-diagnostic | -2.006787 |
| content | P-CONST | T | group-constant-translation | -2.006787 |
| content | P-LIN | S | parent-conditional-diagnostic | -1.566780 |
| content | P-LIN | S | group-constant-translation | -1.566780 |
| content | P-LIN | T | parent-conditional-diagnostic | -1.426121 |
| content | P-LIN | T | group-constant-translation | -1.426121 |
| content | P-LOCAL4 | S | parent-conditional-diagnostic | -1.568470 |
| content | P-LOCAL4 | S | group-constant-translation | -1.568470 |
| content | P-LOCAL4 | T | parent-conditional-diagnostic | -1.428138 |
| content | P-LOCAL4 | T | group-constant-translation | -1.428138 |
| content | P-FOURIER8 | S | parent-conditional-diagnostic | -1.584831 |
| content | P-FOURIER8 | S | group-constant-translation | -1.584831 |
| content | P-FOURIER8 | T | parent-conditional-diagnostic | -1.448525 |
| content | P-FOURIER8 | T | group-constant-translation | -1.448525 |
| content | G-CONST | S | parent-conditional-diagnostic | -4.579716 |
| content | G-CONST | S | group-constant-translation | -4.579716 |
| content | G-CONST | T | parent-conditional-diagnostic | -4.473109 |
| content | G-CONST | T | group-constant-translation | -4.473109 |
| content | G-LIN | S | parent-conditional-diagnostic | -3.656014 |
| content | G-LIN | S | group-constant-translation | -3.656014 |
| content | G-LIN | T | parent-conditional-diagnostic | -3.464783 |
| content | G-LIN | T | group-constant-translation | -3.464783 |
| content | G-LOCAL4 | S | parent-conditional-diagnostic | -3.658870 |
| content | G-LOCAL4 | S | group-constant-translation | -3.658870 |
| content | G-LOCAL4 | T | parent-conditional-diagnostic | -3.467857 |
| content | G-LOCAL4 | T | group-constant-translation | -3.467857 |
| content | G-FOURIER8 | S | parent-conditional-diagnostic | -3.679275 |
| content | G-FOURIER8 | S | group-constant-translation | -3.679275 |
| content | G-FOURIER8 | T | parent-conditional-diagnostic | -3.492006 |
| content | G-FOURIER8 | T | group-constant-translation | -3.492006 |
| content | P-LOCAL4-GroupTarget | S | parent-conditional-diagnostic | -1.649300 |
| content | P-LOCAL4-GroupTarget | S | group-constant-translation | -1.649300 |
| content | P-LOCAL4-GroupTarget | T | parent-conditional-diagnostic | -1.484233 |
| content | P-LOCAL4-GroupTarget | T | group-constant-translation | -1.484233 |
| content | P-FOURIER8-GroupTarget | S | parent-conditional-diagnostic | -1.658479 |
| content | P-FOURIER8-GroupTarget | S | group-constant-translation | -1.658479 |
| content | P-FOURIER8-GroupTarget | T | parent-conditional-diagnostic | -1.498823 |
| content | P-FOURIER8-GroupTarget | T | group-constant-translation | -1.498823 |
| content | R | R | reference | -0.171748 |

业务外留出真类无合法训练支持，其真类margin依约为NA；不借见过held内容的full-C或实际H probe补齐。内容外probe只在训练成员、尺度、t和原风险兼容时复用MGD1。各scope均值为描述，角色化组数不增加独立样本。
