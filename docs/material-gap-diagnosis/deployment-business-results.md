# MGD1 全部署/遮蔽/业务结果

F1为比例，scope明确C/U。

| target | group | arm | F1_all | accuracy | CE | Brier | errors | max_CE | wrong_confidence | F1_U | accuracy_U | CE_U | Brier_U | errors_U | max_CE_U | wrong_confidence_U | F1_C | accuracy_C | CE_C | Brier_C | errors_C | max_CE_C | wrong_confidence_C |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| shadowsocks | G0 | PP | 0.8194 | 0.8167 | 0.5313 | 0.2591 | 22 | 9.2326 | 0.7030 | 0.9365 | 0.9250 | 0.2271 | 0.1245 | 3 | 2.2257 | 0.6310 | 0.7608 | 0.7625 | 0.6835 | 0.3263 | 19 | 9.2326 | 0.7144 |
| shadowsocks | G0 | RR | 0.8345 | 0.8333 | 0.5590 | 0.2471 | 20 | 10.1878 | 0.7019 | 0.9365 | 0.9250 | 0.2581 | 0.1199 | 3 | 5.0408 | 0.7559 | 0.7834 | 0.7875 | 0.7095 | 0.3106 | 17 | 10.1878 | 0.6924 |
| shadowsocks | G0 | RP | 0.8113 | 0.8083 | 0.5696 | 0.2700 | 23 | 8.2712 | 0.7021 | 0.9224 | 0.9000 | 0.3224 | 0.1653 | 4 | 3.9255 | 0.7055 | 0.7557 | 0.7625 | 0.6932 | 0.3223 | 19 | 8.2712 | 0.7013 |
| shadowsocks | G0 | PR | 0.7598 | 0.7583 | 0.6584 | 0.3288 | 29 | 10.0561 | 0.6730 | 0.7631 | 0.6750 | 0.6579 | 0.3914 | 13 | 3.3961 | 0.6197 | 0.7581 | 0.8000 | 0.6586 | 0.2974 | 16 | 10.0561 | 0.7163 |
| shadowsocks | G0 | Pavg | 0.8036 | 0.8000 | 0.5898 | 0.2939 | 24 | 9.6805 | 0.7244 | 0.8901 | 0.8250 | 0.3918 | 0.2242 | 7 | 2.7994 | 0.6276 | 0.7603 | 0.7875 | 0.6888 | 0.3287 | 17 | 9.6805 | 0.7642 |
| shadowsocks | G0 | RPavg | 0.7972 | 0.7917 | 0.6038 | 0.2873 | 25 | 9.2582 | 0.7258 | 0.9061 | 0.8500 | 0.4131 | 0.2112 | 6 | 4.5042 | 0.7082 | 0.7427 | 0.7625 | 0.6991 | 0.3254 | 19 | 9.2582 | 0.7313 |
| shadowsocks | G0 | RG | 0.8439 | 0.8417 | 0.5409 | 0.2330 | 19 | 11.8964 | 0.7077 | 0.9622 | 0.9500 | 0.1443 | 0.0767 | 2 | 1.4648 | 0.6059 | 0.7848 | 0.7875 | 0.7393 | 0.3112 | 17 | 11.8964 | 0.7197 |
| shadowsocks | G0 | G-FULL-LR | 0.6315 | 0.6333 | 1.1168 | 0.5252 | 44 | 10.2682 | 0.6612 | 0.4571 | 0.4500 | 1.3309 | 0.7641 | 22 | 6.5050 | 0.6983 | 0.7187 | 0.7250 | 1.0097 | 0.4058 | 22 | 10.2682 | 0.6242 |
| shadowsocks | G0 | S | 0.8338 | 0.8333 | 0.5140 | 0.2529 | 20 | 7.5226 | 0.7180 | 0.8649 | 0.8000 | 0.6022 | 0.2868 | 8 | 7.5226 | 0.7192 | 0.8183 | 0.8500 | 0.4698 | 0.2360 | 12 | 5.4627 | 0.7172 |
| shadowsocks | G0 | L-P | 0.8514 | 0.8500 | 0.4285 | 0.2228 | 18 | 6.7452 | 0.7196 | 0.8919 | 0.8250 | 0.4718 | 0.2266 | 7 | 6.7452 | 0.6859 | 0.8312 | 0.8625 | 0.4069 | 0.2208 | 11 | 3.4366 | 0.7410 |
| shadowsocks | G1 | PP | 0.7640 | 0.7667 | 0.7554 | 0.3337 | 28 | 17.3388 | 0.7432 | 0.5902 | 0.5000 | 1.6561 | 0.7033 | 20 | 17.3388 | 0.7446 | 0.8509 | 0.9000 | 0.3051 | 0.1489 | 8 | 5.7669 | 0.7399 |
| shadowsocks | G1 | RR | 0.8610 | 0.8583 | 0.6223 | 0.2629 | 17 | 13.9894 | 0.8686 | 0.8039 | 0.7250 | 1.1595 | 0.4876 | 11 | 13.9894 | 0.8468 | 0.8896 | 0.9250 | 0.3537 | 0.1506 | 6 | 8.2322 | 0.9086 |
| shadowsocks | G1 | RP | 0.8131 | 0.8167 | 0.6269 | 0.2772 | 22 | 8.7763 | 0.7632 | 0.7009 | 0.6250 | 1.3708 | 0.5886 | 15 | 8.7763 | 0.7930 | 0.8692 | 0.9125 | 0.2550 | 0.1215 | 7 | 5.4912 | 0.6992 |
| shadowsocks | G1 | PR | 0.7192 | 0.7333 | 1.1649 | 0.4398 | 32 | 23.6733 | 0.7834 | 0.4736 | 0.3500 | 2.9018 | 1.0244 | 26 | 23.6733 | 0.7694 | 0.8421 | 0.9250 | 0.2964 | 0.1475 | 6 | 5.5480 | 0.8442 |
| shadowsocks | G1 | Pavg | 0.6872 | 0.7083 | 0.9409 | 0.4176 | 35 | 16.7832 | 0.7469 | 0.3870 | 0.2750 | 2.3727 | 1.0446 | 29 | 16.7832 | 0.7556 | 0.8374 | 0.9250 | 0.2250 | 0.1041 | 6 | 5.3130 | 0.7049 |
| shadowsocks | G1 | RPavg | 0.7963 | 0.8083 | 0.6847 | 0.2985 | 23 | 12.4885 | 0.7864 | 0.6369 | 0.5750 | 1.5331 | 0.6538 | 17 | 12.4885 | 0.7835 | 0.8760 | 0.9250 | 0.2605 | 0.1209 | 6 | 6.7182 | 0.7946 |
| shadowsocks | G1 | RG | 0.8001 | 0.8000 | 0.6645 | 0.3030 | 24 | 6.1435 | 0.7388 | 0.6616 | 0.5750 | 1.3286 | 0.6172 | 17 | 6.1435 | 0.7503 | 0.8694 | 0.9125 | 0.3324 | 0.1460 | 7 | 5.5526 | 0.7107 |
| shadowsocks | G1 | G-FULL-LR | 0.7317 | 0.7333 | 0.9704 | 0.4298 | 32 | 10.8383 | 0.7284 | 0.5032 | 0.4500 | 1.8060 | 0.8312 | 22 | 10.8383 | 0.7491 | 0.8459 | 0.8750 | 0.5526 | 0.2291 | 10 | 7.2558 | 0.6829 |
| shadowsocks | G1 | S | 0.8312 | 0.8333 | 0.5512 | 0.2671 | 20 | 6.9373 | 0.7696 | 0.7692 | 0.7000 | 1.0661 | 0.5077 | 12 | 6.9373 | 0.7892 | 0.8622 | 0.9000 | 0.2937 | 0.1468 | 8 | 5.5037 | 0.7403 |
| shadowsocks | G1 | L-P | 0.8665 | 0.8667 | 0.4646 | 0.2312 | 16 | 5.8551 | 0.7772 | 0.8188 | 0.7500 | 0.8836 | 0.4441 | 10 | 5.8551 | 0.7766 | 0.8904 | 0.9250 | 0.2551 | 0.1247 | 6 | 5.6591 | 0.7782 |
| shadowsocks | G2 | PP | 0.7358 | 0.7417 | 0.5770 | 0.3357 | 31 | 5.4365 | 0.7088 | 0.6217 | 0.5000 | 0.9686 | 0.6101 | 20 | 5.4365 | 0.6929 | 0.7929 | 0.8625 | 0.3812 | 0.1985 | 11 | 4.3404 | 0.7376 |
| shadowsocks | G2 | RR | 0.7026 | 0.7167 | 0.8307 | 0.4377 | 34 | 6.1554 | 0.7676 | 0.5736 | 0.4750 | 1.4647 | 0.8435 | 21 | 4.7376 | 0.8148 | 0.7671 | 0.8375 | 0.5137 | 0.2349 | 13 | 6.1554 | 0.6915 |
| shadowsocks | G2 | RP | 0.7441 | 0.7583 | 0.6960 | 0.3670 | 29 | 6.2890 | 0.7592 | 0.6125 | 0.5500 | 1.1639 | 0.6708 | 18 | 4.1744 | 0.7804 | 0.8099 | 0.8625 | 0.4620 | 0.2151 | 11 | 6.2890 | 0.7244 |
| shadowsocks | G2 | PR | 0.5324 | 0.6083 | 1.2904 | 0.6094 | 47 | 7.2816 | 0.8126 | 0.1250 | 0.0750 | 3.0319 | 1.4253 | 37 | 6.5920 | 0.8212 | 0.7360 | 0.8750 | 0.4196 | 0.2015 | 10 | 7.2816 | 0.7808 |
| shadowsocks | G2 | Pavg | 0.7001 | 0.7167 | 0.7970 | 0.4207 | 34 | 8.3348 | 0.7783 | 0.5259 | 0.3750 | 1.4798 | 0.8643 | 25 | 8.3348 | 0.7614 | 0.7872 | 0.8875 | 0.4556 | 0.1990 | 9 | 6.1827 | 0.8254 |
| shadowsocks | G2 | RPavg | 0.7053 | 0.7250 | 0.8273 | 0.4142 | 33 | 9.7638 | 0.7734 | 0.5344 | 0.4500 | 1.4091 | 0.7940 | 22 | 5.9344 | 0.7868 | 0.7908 | 0.8625 | 0.5365 | 0.2243 | 11 | 9.7638 | 0.7464 |
| shadowsocks | G2 | RG | 0.7279 | 0.7333 | 0.7399 | 0.3980 | 32 | 4.8740 | 0.7742 | 0.6325 | 0.5750 | 1.0633 | 0.6077 | 17 | 4.8555 | 0.7612 | 0.7756 | 0.8125 | 0.5782 | 0.2931 | 15 | 4.8740 | 0.7890 |
| shadowsocks | G2 | G-FULL-LR | 0.6688 | 0.6833 | 0.8817 | 0.4737 | 38 | 7.2964 | 0.7547 | 0.4990 | 0.4250 | 1.5292 | 0.8651 | 23 | 6.1051 | 0.7958 | 0.7537 | 0.8125 | 0.5580 | 0.2779 | 15 | 7.2964 | 0.6916 |
| shadowsocks | G2 | S | 0.7471 | 0.7583 | 0.6033 | 0.3397 | 29 | 5.0303 | 0.7030 | 0.6092 | 0.5000 | 1.1690 | 0.6820 | 20 | 4.5707 | 0.6943 | 0.8160 | 0.8875 | 0.3205 | 0.1685 | 9 | 5.0303 | 0.7222 |
| shadowsocks | G2 | L-P | 0.8049 | 0.8083 | 0.4610 | 0.2648 | 23 | 4.3018 | 0.6909 | 0.7236 | 0.6750 | 0.8080 | 0.4817 | 13 | 3.8650 | 0.7086 | 0.8456 | 0.8750 | 0.2874 | 0.1563 | 10 | 4.3018 | 0.6679 |
| vless | G0 | PP | 0.7273 | 0.7417 | 0.9031 | 0.4027 | 31 | 8.5675 | 0.7600 | 0.6737 | 0.5750 | 1.4820 | 0.6005 | 17 | 8.5675 | 0.7425 | 0.7541 | 0.8250 | 0.6136 | 0.3037 | 14 | 5.1898 | 0.7812 |
| vless | G0 | RR | 0.8428 | 0.8417 | 0.6148 | 0.2656 | 19 | 8.2900 | 0.7710 | 0.8918 | 0.8250 | 0.5420 | 0.2465 | 7 | 6.0383 | 0.7409 | 0.8182 | 0.8500 | 0.6512 | 0.2751 | 12 | 8.2900 | 0.7886 |
| vless | G0 | RP | 0.8260 | 0.8250 | 0.6673 | 0.2997 | 21 | 9.6945 | 0.7824 | 0.8694 | 0.8250 | 0.7777 | 0.3072 | 7 | 9.6945 | 0.8285 | 0.8042 | 0.8250 | 0.6121 | 0.2959 | 14 | 6.7475 | 0.7594 |
| vless | G0 | PR | 0.4530 | 0.5500 | 1.5666 | 0.6796 | 54 | 7.3895 | 0.7446 | 0.0455 | 0.0250 | 3.4207 | 1.4555 | 39 | 7.0965 | 0.7358 | 0.6568 | 0.8125 | 0.6395 | 0.2916 | 15 | 7.3895 | 0.7677 |
| vless | G0 | Pavg | 0.6301 | 0.6750 | 1.2017 | 0.4895 | 39 | 15.1396 | 0.7488 | 0.4779 | 0.4250 | 2.3900 | 0.8881 | 23 | 15.1396 | 0.7560 | 0.7062 | 0.8000 | 0.6076 | 0.2902 | 16 | 6.5194 | 0.7384 |
| vless | G0 | RPavg | 0.8183 | 0.8167 | 0.6811 | 0.3134 | 22 | 7.3761 | 0.7878 | 0.8655 | 0.8000 | 0.7846 | 0.3674 | 8 | 6.3438 | 0.8403 | 0.7947 | 0.8250 | 0.6293 | 0.2864 | 14 | 7.3761 | 0.7578 |
| vless | G0 | RG | 0.8427 | 0.8417 | 0.5736 | 0.2601 | 19 | 7.3951 | 0.7641 | 0.8521 | 0.8500 | 0.5277 | 0.2287 | 6 | 7.3951 | 0.7661 | 0.8380 | 0.8375 | 0.5965 | 0.2758 | 13 | 7.0955 | 0.7632 |
| vless | G0 | G-FULL-LR | 0.6686 | 0.6750 | 1.0011 | 0.4695 | 39 | 7.3721 | 0.6710 | 0.5534 | 0.5250 | 1.4557 | 0.7080 | 19 | 7.3721 | 0.7225 | 0.7262 | 0.7500 | 0.7737 | 0.3503 | 20 | 7.3482 | 0.6220 |
| vless | G0 | S | 0.8593 | 0.8583 | 0.4855 | 0.2338 | 17 | 6.9958 | 0.7147 | 0.8947 | 0.8500 | 0.4747 | 0.2149 | 6 | 6.9958 | 0.6497 | 0.8415 | 0.8625 | 0.4909 | 0.2433 | 11 | 5.8816 | 0.7502 |
| vless | G0 | L-P | 0.8670 | 0.8667 | 0.4715 | 0.2164 | 16 | 6.6492 | 0.6962 | 0.8730 | 0.8500 | 0.4866 | 0.2304 | 6 | 6.5702 | 0.6778 | 0.8640 | 0.8750 | 0.4640 | 0.2094 | 10 | 6.6492 | 0.7072 |
| vless | G1 | PP | 0.7376 | 0.7500 | 0.6689 | 0.3711 | 30 | 6.6691 | 0.7502 | 0.5286 | 0.4250 | 1.3254 | 0.8083 | 23 | 4.7850 | 0.7328 | 0.8421 | 0.9125 | 0.3407 | 0.1526 | 7 | 6.6691 | 0.8073 |
| vless | G1 | RR | 0.8328 | 0.8333 | 0.5482 | 0.2377 | 20 | 8.5985 | 0.7115 | 0.7398 | 0.6750 | 1.0371 | 0.4096 | 13 | 8.5985 | 0.7036 | 0.8793 | 0.9125 | 0.3037 | 0.1518 | 7 | 4.4449 | 0.7263 |
| vless | G1 | RP | 0.8425 | 0.8417 | 0.7438 | 0.2479 | 19 | 14.5908 | 0.7166 | 0.7659 | 0.7250 | 1.6209 | 0.4693 | 11 | 14.5908 | 0.8303 | 0.8808 | 0.9000 | 0.3052 | 0.1372 | 8 | 6.1070 | 0.5603 |
| vless | G1 | PR | 0.5331 | 0.6333 | 1.6268 | 0.6001 | 44 | 8.2644 | 0.7852 | 0.0000 | 0.0000 | 4.4629 | 1.6113 | 40 | 8.2644 | 0.7839 | 0.7997 | 0.9500 | 0.2088 | 0.0945 | 4 | 5.3196 | 0.7982 |
| vless | G1 | Pavg | 0.6360 | 0.6833 | 1.0847 | 0.5081 | 38 | 8.4455 | 0.7828 | 0.2639 | 0.1750 | 2.6643 | 1.2669 | 33 | 8.4455 | 0.7727 | 0.8220 | 0.9375 | 0.2949 | 0.1287 | 5 | 5.3623 | 0.8495 |
| vless | G1 | RPavg | 0.8416 | 0.8417 | 0.8040 | 0.2590 | 19 | 14.7689 | 0.7621 | 0.7802 | 0.7000 | 1.7518 | 0.4939 | 12 | 14.7689 | 0.7941 | 0.8723 | 0.9125 | 0.3302 | 0.1415 | 7 | 5.5877 | 0.7074 |
| vless | G1 | RG | 0.8098 | 0.8167 | 0.5847 | 0.2831 | 22 | 6.2150 | 0.7187 | 0.6625 | 0.6000 | 1.1220 | 0.5561 | 16 | 6.2150 | 0.7139 | 0.8834 | 0.9250 | 0.3160 | 0.1466 | 6 | 4.5743 | 0.7315 |
| vless | G1 | G-FULL-LR | 0.7009 | 0.7000 | 0.8271 | 0.4267 | 36 | 8.7761 | 0.6764 | 0.4933 | 0.4750 | 1.3997 | 0.7419 | 21 | 8.7761 | 0.7091 | 0.8047 | 0.8125 | 0.5408 | 0.2691 | 15 | 5.1871 | 0.6306 |
| vless | G1 | S | 0.8419 | 0.8417 | 0.5740 | 0.2411 | 19 | 9.9547 | 0.7704 | 0.7943 | 0.7250 | 1.1703 | 0.4601 | 11 | 9.9547 | 0.8457 | 0.8657 | 0.9000 | 0.2759 | 0.1316 | 8 | 7.7015 | 0.6668 |
| vless | G1 | L-P | 0.8341 | 0.8333 | 0.5303 | 0.2360 | 20 | 9.5305 | 0.7532 | 0.8056 | 0.7250 | 1.0396 | 0.4224 | 11 | 9.5305 | 0.8096 | 0.8483 | 0.8875 | 0.2756 | 0.1427 | 9 | 6.6118 | 0.6843 |
| vless | G2 | PP | 0.7905 | 0.7917 | 0.6495 | 0.3229 | 25 | 8.5466 | 0.7543 | 0.7270 | 0.7000 | 0.7457 | 0.4294 | 12 | 4.4291 | 0.7427 | 0.8222 | 0.8375 | 0.6015 | 0.2696 | 13 | 8.5466 | 0.7651 |
| vless | G2 | RR | 0.8259 | 0.8250 | 0.5727 | 0.2776 | 21 | 6.9919 | 0.7935 | 0.8030 | 0.8000 | 0.5387 | 0.2837 | 8 | 4.8782 | 0.7762 | 0.8373 | 0.8375 | 0.5897 | 0.2745 | 13 | 6.9919 | 0.8041 |
| vless | G2 | RP | 0.8339 | 0.8333 | 0.6888 | 0.2951 | 20 | 11.0037 | 0.7950 | 0.8283 | 0.8250 | 0.5769 | 0.2651 | 7 | 7.2255 | 0.7252 | 0.8367 | 0.8375 | 0.7447 | 0.3100 | 13 | 11.0037 | 0.8326 |
| vless | G2 | PR | 0.5807 | 0.6583 | 1.3319 | 0.5924 | 41 | 8.4848 | 0.8605 | 0.1781 | 0.1000 | 3.4459 | 1.5371 | 36 | 8.4848 | 0.8811 | 0.7820 | 0.9375 | 0.2750 | 0.1200 | 5 | 5.1075 | 0.7120 |
| vless | G2 | Pavg | 0.6741 | 0.7000 | 0.8805 | 0.4456 | 36 | 7.4860 | 0.7587 | 0.4581 | 0.3250 | 1.8536 | 0.9778 | 27 | 7.4860 | 0.7862 | 0.7821 | 0.8875 | 0.3939 | 0.1796 | 9 | 5.6850 | 0.6762 |
| vless | G2 | RPavg | 0.7999 | 0.8000 | 0.6566 | 0.3206 | 24 | 8.8634 | 0.7802 | 0.7807 | 0.7500 | 0.7237 | 0.3390 | 10 | 8.8634 | 0.7260 | 0.8096 | 0.8250 | 0.6231 | 0.3114 | 14 | 4.7140 | 0.8190 |
| vless | G2 | RG | 0.8162 | 0.8167 | 0.6973 | 0.2913 | 22 | 17.5728 | 0.7620 | 0.8387 | 0.9000 | 0.3216 | 0.1748 | 4 | 3.0031 | 0.7764 | 0.8050 | 0.7750 | 0.8851 | 0.3496 | 18 | 17.5728 | 0.7588 |
| vless | G2 | G-FULL-LR | 0.6783 | 0.6750 | 1.0415 | 0.4566 | 39 | 24.9603 | 0.7370 | 0.5466 | 0.5250 | 1.0288 | 0.6537 | 19 | 4.4882 | 0.7558 | 0.7441 | 0.7500 | 1.0479 | 0.3581 | 20 | 24.9603 | 0.7192 |
| vless | G2 | S | 0.8493 | 0.8500 | 0.5248 | 0.2364 | 18 | 7.9523 | 0.7691 | 0.8184 | 0.8000 | 0.5518 | 0.3007 | 8 | 4.2237 | 0.7780 | 0.8647 | 0.8750 | 0.5114 | 0.2043 | 10 | 7.9523 | 0.7621 |
| vless | G2 | L-P | 0.8735 | 0.8750 | 0.4537 | 0.2067 | 15 | 7.2315 | 0.7638 | 0.8389 | 0.8000 | 0.4971 | 0.2800 | 8 | 3.7402 | 0.7319 | 0.8908 | 0.9125 | 0.4320 | 0.1700 | 7 | 7.2315 | 0.8002 |
| trojan | G0 | PP | 0.7972 | 0.8083 | 0.7611 | 0.2886 | 23 | 17.6551 | 0.7536 | 0.7318 | 0.7000 | 1.3379 | 0.4369 | 12 | 17.6551 | 0.7672 | 0.8299 | 0.8625 | 0.4726 | 0.2145 | 11 | 9.8925 | 0.7388 |
| trojan | G0 | RR | 0.8751 | 0.8750 | 0.3947 | 0.1752 | 15 | 7.5239 | 0.7212 | 0.9268 | 0.9500 | 0.2478 | 0.0794 | 2 | 7.1849 | 0.7575 | 0.8493 | 0.8375 | 0.4681 | 0.2230 | 13 | 7.5239 | 0.7157 |
| trojan | G0 | RP | 0.8833 | 0.8833 | 0.4087 | 0.1885 | 14 | 8.5447 | 0.7635 | 0.9152 | 0.9500 | 0.2400 | 0.0992 | 2 | 5.6734 | 0.8923 | 0.8673 | 0.8500 | 0.4931 | 0.2332 | 12 | 8.5447 | 0.7420 |
| trojan | G0 | PR | 0.5547 | 0.6333 | 1.4096 | 0.5597 | 44 | 8.2291 | 0.7420 | 0.1923 | 0.1250 | 3.5005 | 1.3198 | 35 | 8.2291 | 0.7419 | 0.7358 | 0.8875 | 0.3641 | 0.1797 | 9 | 4.2032 | 0.7421 |
| trojan | G0 | Pavg | 0.6965 | 0.7583 | 1.0291 | 0.3714 | 29 | 21.2566 | 0.7566 | 0.4750 | 0.4750 | 2.2504 | 0.7560 | 21 | 21.2566 | 0.7418 | 0.8073 | 0.9000 | 0.4185 | 0.1792 | 8 | 9.8520 | 0.7955 |
| trojan | G0 | RPavg | 0.8833 | 0.8833 | 0.4091 | 0.1890 | 14 | 9.1346 | 0.7583 | 0.9237 | 0.9250 | 0.3014 | 0.1374 | 3 | 5.7381 | 0.7937 | 0.8631 | 0.8625 | 0.4629 | 0.2148 | 11 | 9.1346 | 0.7487 |
| trojan | G0 | RG | 0.8835 | 0.8833 | 0.4246 | 0.1968 | 14 | 6.8061 | 0.7410 | 0.9140 | 0.9250 | 0.3513 | 0.1236 | 3 | 6.8061 | 0.8381 | 0.8683 | 0.8625 | 0.4612 | 0.2334 | 11 | 4.8169 | 0.7145 |
| trojan | G0 | G-FULL-LR | 0.6559 | 0.6667 | 0.9229 | 0.4632 | 40 | 6.0423 | 0.6527 | 0.4707 | 0.5000 | 1.4372 | 0.7319 | 20 | 5.5640 | 0.7277 | 0.7486 | 0.7500 | 0.6658 | 0.3289 | 20 | 6.0423 | 0.5777 |
| trojan | G0 | S | 0.9242 | 0.9250 | 0.2242 | 0.1143 | 9 | 5.1006 | 0.7111 | 0.9352 | 0.9250 | 0.2522 | 0.1176 | 3 | 5.1006 | 0.7891 | 0.9187 | 0.9250 | 0.2102 | 0.1127 | 6 | 2.4193 | 0.6720 |
| trojan | G0 | L-P | 0.9073 | 0.9083 | 0.2619 | 0.1249 | 11 | 5.0444 | 0.6700 | 0.9089 | 0.9000 | 0.3177 | 0.1338 | 4 | 5.0444 | 0.6983 | 0.9066 | 0.9125 | 0.2340 | 0.1204 | 7 | 4.0670 | 0.6538 |
| trojan | G1 | PP | 0.7695 | 0.7833 | 0.5259 | 0.2936 | 26 | 4.3021 | 0.6931 | 0.5944 | 0.4500 | 1.1772 | 0.7088 | 22 | 3.5595 | 0.6954 | 0.8570 | 0.9500 | 0.2002 | 0.0860 | 4 | 4.3021 | 0.6804 |
| trojan | G1 | RR | 0.9007 | 0.9000 | 0.3734 | 0.1619 | 12 | 9.8749 | 0.7412 | 0.8997 | 0.9000 | 0.5656 | 0.2015 | 4 | 9.8749 | 0.8661 | 0.9011 | 0.9000 | 0.2773 | 0.1422 | 8 | 5.2663 | 0.6787 |
| trojan | G1 | RP | 0.8511 | 0.8500 | 0.4543 | 0.2209 | 18 | 7.2754 | 0.7225 | 0.7850 | 0.7750 | 0.7022 | 0.3258 | 9 | 7.2754 | 0.7090 | 0.8842 | 0.8875 | 0.3303 | 0.1685 | 9 | 5.6037 | 0.7359 |
| trojan | G1 | PR | 0.5440 | 0.6417 | 1.3978 | 0.5638 | 43 | 8.2214 | 0.7806 | 0.0000 | 0.0000 | 3.9143 | 1.5700 | 40 | 8.2214 | 0.7838 | 0.8160 | 0.9625 | 0.1395 | 0.0606 | 3 | 4.6599 | 0.7374 |
| trojan | G1 | Pavg | 0.6304 | 0.6833 | 0.9061 | 0.4626 | 38 | 7.2543 | 0.7659 | 0.2455 | 0.1500 | 2.3291 | 1.2092 | 34 | 7.2543 | 0.7578 | 0.8229 | 0.9500 | 0.1947 | 0.0894 | 4 | 4.9892 | 0.8346 |
| trojan | G1 | RPavg | 0.8744 | 0.8750 | 0.4141 | 0.1922 | 15 | 10.0382 | 0.7120 | 0.8207 | 0.8250 | 0.6765 | 0.2812 | 7 | 10.0382 | 0.7432 | 0.9012 | 0.9000 | 0.2828 | 0.1477 | 8 | 5.0437 | 0.6848 |
| trojan | G1 | RG | 0.7880 | 0.7833 | 0.5170 | 0.2764 | 26 | 6.0439 | 0.6751 | 0.6540 | 0.6500 | 0.7907 | 0.4412 | 14 | 3.9458 | 0.6653 | 0.8551 | 0.8500 | 0.3802 | 0.1940 | 12 | 6.0439 | 0.6866 |
| trojan | G1 | G-FULL-LR | 0.7342 | 0.7417 | 0.7939 | 0.3826 | 31 | 13.6977 | 0.6789 | 0.4492 | 0.4000 | 1.4664 | 0.8299 | 24 | 5.1775 | 0.6893 | 0.8768 | 0.9125 | 0.4577 | 0.1589 | 7 | 13.6977 | 0.6432 |
| trojan | G1 | S | 0.9247 | 0.9250 | 0.2700 | 0.1213 | 9 | 6.7150 | 0.7114 | 0.9365 | 0.9250 | 0.3958 | 0.1579 | 3 | 6.7150 | 0.7216 | 0.9188 | 0.9250 | 0.2071 | 0.1031 | 6 | 5.2413 | 0.7063 |
| trojan | G1 | L-P | 0.9332 | 0.9333 | 0.2702 | 0.1086 | 8 | 8.5452 | 0.6478 | 0.9250 | 0.9250 | 0.4315 | 0.1565 | 3 | 8.5452 | 0.7196 | 0.9374 | 0.9375 | 0.1895 | 0.0847 | 5 | 4.9978 | 0.6048 |
| trojan | G2 | PP | 0.8505 | 0.8500 | 0.4426 | 0.2002 | 18 | 9.7193 | 0.6368 | 0.8048 | 0.7750 | 0.6057 | 0.2959 | 9 | 7.2005 | 0.6158 | 0.8734 | 0.8875 | 0.3610 | 0.1523 | 9 | 9.7193 | 0.6577 |
| trojan | G2 | RR | 0.8990 | 0.9000 | 0.3010 | 0.1433 | 12 | 7.5646 | 0.6467 | 0.8892 | 0.9000 | 0.2754 | 0.1551 | 4 | 2.9179 | 0.6647 | 0.9039 | 0.9000 | 0.3138 | 0.1375 | 8 | 7.5646 | 0.6377 |
| trojan | G2 | RP | 0.8745 | 0.8750 | 0.4180 | 0.2008 | 15 | 10.7152 | 0.7071 | 0.8601 | 0.8500 | 0.4443 | 0.2498 | 6 | 3.5975 | 0.7377 | 0.8816 | 0.8875 | 0.4049 | 0.1763 | 9 | 10.7152 | 0.6867 |
| trojan | G2 | PR | 0.5691 | 0.6667 | 1.3157 | 0.5405 | 40 | 14.3012 | 0.7863 | 0.0909 | 0.0500 | 3.6045 | 1.5045 | 38 | 14.3012 | 0.7902 | 0.8081 | 0.9750 | 0.1712 | 0.0584 | 2 | 6.6042 | 0.7120 |
| trojan | G2 | Pavg | 0.7293 | 0.7583 | 0.7083 | 0.3366 | 29 | 12.0230 | 0.7242 | 0.5104 | 0.3750 | 1.6539 | 0.8493 | 25 | 12.0230 | 0.7315 | 0.8388 | 0.9500 | 0.2356 | 0.0802 | 4 | 9.0472 | 0.6785 |
| trojan | G2 | RPavg | 0.8729 | 0.8750 | 0.4039 | 0.1836 | 15 | 11.9094 | 0.6873 | 0.8504 | 0.8000 | 0.4938 | 0.2768 | 8 | 4.4148 | 0.7127 | 0.8841 | 0.9125 | 0.3589 | 0.1370 | 7 | 11.9094 | 0.6583 |
| trojan | G2 | RG | 0.8852 | 0.8833 | 0.3832 | 0.1805 | 14 | 5.5794 | 0.6826 | 0.8448 | 0.9000 | 0.2906 | 0.1576 | 4 | 3.8819 | 0.7588 | 0.9054 | 0.8750 | 0.4295 | 0.1920 | 10 | 5.5794 | 0.6522 |
| trojan | G2 | G-FULL-LR | 0.7425 | 0.7500 | 0.7742 | 0.3899 | 30 | 9.6206 | 0.7630 | 0.5758 | 0.5250 | 1.2974 | 0.7272 | 19 | 6.2385 | 0.8081 | 0.8258 | 0.8625 | 0.5127 | 0.2212 | 11 | 9.6206 | 0.6851 |
| trojan | G2 | S | 0.9082 | 0.9083 | 0.2242 | 0.1264 | 11 | 2.7548 | 0.6342 | 0.9089 | 0.8750 | 0.2952 | 0.1776 | 5 | 2.2829 | 0.7077 | 0.9079 | 0.9250 | 0.1888 | 0.1008 | 6 | 2.7548 | 0.5729 |
| trojan | G2 | L-P | 0.9084 | 0.9083 | 0.2170 | 0.1187 | 11 | 2.9730 | 0.6169 | 0.9237 | 0.9000 | 0.2422 | 0.1408 | 4 | 2.0209 | 0.6724 | 0.9007 | 0.9125 | 0.2044 | 0.1077 | 7 | 2.9730 | 0.5853 |
| vmess | G0 | PP | 0.7846 | 0.7917 | 0.5855 | 0.2960 | 25 | 5.7307 | 0.6684 | 0.7781 | 0.7750 | 0.6158 | 0.3327 | 9 | 4.5534 | 0.6990 | 0.7878 | 0.8000 | 0.5703 | 0.2776 | 16 | 5.7307 | 0.6512 |
| vmess | G0 | RR | 0.8486 | 0.8500 | 0.4135 | 0.2095 | 18 | 6.7950 | 0.7005 | 0.9268 | 0.9500 | 0.1607 | 0.0815 | 2 | 1.6466 | 0.6455 | 0.8096 | 0.8000 | 0.5399 | 0.2735 | 16 | 6.7950 | 0.7074 |
| vmess | G0 | RP | 0.8656 | 0.8667 | 0.4014 | 0.1983 | 16 | 6.7022 | 0.7037 | 0.9180 | 0.9750 | 0.1046 | 0.0385 | 1 | 1.5263 | 0.5754 | 0.8394 | 0.8125 | 0.5498 | 0.2781 | 15 | 6.7022 | 0.7123 |
| vmess | G0 | PR | 0.5330 | 0.6000 | 1.4858 | 0.5846 | 48 | 7.2863 | 0.6592 | 0.2222 | 0.1500 | 3.4659 | 1.2576 | 34 | 7.2863 | 0.6367 | 0.6883 | 0.8250 | 0.4958 | 0.2481 | 14 | 6.0355 | 0.7138 |
| vmess | G0 | Pavg | 0.6817 | 0.7333 | 0.9451 | 0.4086 | 32 | 10.5590 | 0.6759 | 0.4845 | 0.4750 | 1.8643 | 0.7691 | 21 | 10.5590 | 0.6673 | 0.7803 | 0.8625 | 0.4855 | 0.2283 | 11 | 5.5006 | 0.6923 |
| vmess | G0 | RPavg | 0.8835 | 0.8833 | 0.3976 | 0.1945 | 14 | 5.5478 | 0.7107 | 0.9274 | 0.9500 | 0.1713 | 0.0764 | 2 | 1.1479 | 0.4319 | 0.8615 | 0.8500 | 0.5107 | 0.2535 | 12 | 5.5478 | 0.7572 |
| vmess | G0 | RG | 0.8749 | 0.8750 | 0.4001 | 0.1973 | 15 | 5.1252 | 0.6722 | 0.9024 | 0.9250 | 0.2064 | 0.1094 | 3 | 2.1049 | 0.5913 | 0.8612 | 0.8500 | 0.4970 | 0.2413 | 12 | 5.1252 | 0.6924 |
| vmess | G0 | G-FULL-LR | 0.6250 | 0.6333 | 0.9002 | 0.4927 | 44 | 5.7944 | 0.6327 | 0.4274 | 0.4000 | 1.2693 | 0.7655 | 24 | 3.3931 | 0.6379 | 0.7238 | 0.7500 | 0.7157 | 0.3563 | 20 | 5.7944 | 0.6265 |
| vmess | G0 | S | 0.8918 | 0.8917 | 0.3482 | 0.1689 | 13 | 6.6925 | 0.6892 | 0.9493 | 0.9500 | 0.1750 | 0.0746 | 2 | 1.3529 | 0.3477 | 0.8630 | 0.8625 | 0.4348 | 0.2161 | 11 | 6.6925 | 0.7513 |
| vmess | G0 | L-P | 0.9084 | 0.9083 | 0.3111 | 0.1555 | 11 | 6.8175 | 0.6648 | 0.9365 | 0.9250 | 0.2114 | 0.1066 | 3 | 1.6731 | 0.6117 | 0.8943 | 0.9000 | 0.3610 | 0.1799 | 8 | 6.8175 | 0.6848 |
| vmess | G1 | PP | 0.7779 | 0.7833 | 0.5754 | 0.3022 | 26 | 5.3806 | 0.7176 | 0.6155 | 0.5000 | 1.2884 | 0.6991 | 20 | 5.3806 | 0.7273 | 0.8590 | 0.9250 | 0.2189 | 0.1038 | 6 | 5.1598 | 0.6853 |
| vmess | G1 | RR | 0.9072 | 0.9083 | 0.3176 | 0.1450 | 11 | 6.4106 | 0.7243 | 0.8359 | 0.7750 | 0.6450 | 0.3032 | 9 | 6.4106 | 0.7150 | 0.9428 | 0.9750 | 0.1539 | 0.0659 | 2 | 3.9050 | 0.7666 |
| vmess | G1 | RP | 0.8352 | 0.8333 | 0.4187 | 0.2260 | 20 | 5.4283 | 0.6946 | 0.7250 | 0.6750 | 0.7672 | 0.4174 | 13 | 5.4283 | 0.6802 | 0.8903 | 0.9125 | 0.2445 | 0.1303 | 7 | 4.5381 | 0.7215 |
| vmess | G1 | PR | 0.5514 | 0.6583 | 1.4628 | 0.5622 | 41 | 7.5845 | 0.8084 | 0.0000 | 0.0000 | 4.2517 | 1.6338 | 40 | 7.5845 | 0.8106 | 0.8271 | 0.9875 | 0.0684 | 0.0263 | 1 | 1.8993 | 0.7193 |
| vmess | G1 | Pavg | 0.5836 | 0.6750 | 1.0005 | 0.4899 | 39 | 7.1074 | 0.7620 | 0.0909 | 0.0500 | 2.8248 | 1.3991 | 38 | 7.1074 | 0.7614 | 0.8299 | 0.9875 | 0.0883 | 0.0352 | 1 | 2.6791 | 0.7882 |
| vmess | G1 | RPavg | 0.8339 | 0.8333 | 0.4384 | 0.2363 | 20 | 7.4972 | 0.7544 | 0.7091 | 0.6250 | 0.9668 | 0.5208 | 15 | 7.4972 | 0.7694 | 0.8964 | 0.9375 | 0.1742 | 0.0940 | 5 | 2.2683 | 0.7094 |
| vmess | G1 | RG | 0.8555 | 0.8583 | 0.4553 | 0.2191 | 17 | 5.6328 | 0.7004 | 0.7326 | 0.7000 | 0.9481 | 0.4449 | 12 | 5.6328 | 0.7021 | 0.9169 | 0.9375 | 0.2089 | 0.1062 | 5 | 3.1567 | 0.6964 |
| vmess | G1 | G-FULL-LR | 0.7670 | 0.7750 | 0.6678 | 0.3423 | 27 | 5.1549 | 0.6719 | 0.5703 | 0.5000 | 1.3328 | 0.7302 | 20 | 5.1549 | 0.6842 | 0.8653 | 0.9125 | 0.3353 | 0.1484 | 7 | 3.9037 | 0.6369 |
| vmess | G1 | S | 0.9151 | 0.9167 | 0.3211 | 0.1413 | 10 | 6.9426 | 0.7371 | 0.8496 | 0.7750 | 0.6896 | 0.3253 | 9 | 6.9426 | 0.7292 | 0.9478 | 0.9875 | 0.1369 | 0.0492 | 1 | 4.8957 | 0.8083 |
| vmess | G1 | L-P | 0.9175 | 0.9167 | 0.3126 | 0.1452 | 10 | 6.7533 | 0.7111 | 0.8803 | 0.8250 | 0.6756 | 0.3157 | 7 | 6.7533 | 0.7812 | 0.9361 | 0.9625 | 0.1311 | 0.0600 | 3 | 2.2086 | 0.5474 |
| vmess | G2 | PP | 0.7155 | 0.7250 | 0.6511 | 0.3604 | 33 | 5.7512 | 0.6984 | 0.5640 | 0.4750 | 0.9807 | 0.6469 | 21 | 3.5435 | 0.7251 | 0.7913 | 0.8500 | 0.4864 | 0.2172 | 12 | 5.7512 | 0.6517 |
| vmess | G2 | RR | 0.7827 | 0.7833 | 0.6609 | 0.2765 | 26 | 14.9674 | 0.7108 | 0.7368 | 0.7000 | 1.1791 | 0.3952 | 12 | 14.9674 | 0.7606 | 0.8056 | 0.8250 | 0.4018 | 0.2171 | 14 | 5.6506 | 0.6681 |
| vmess | G2 | RP | 0.8159 | 0.8167 | 0.7121 | 0.2805 | 22 | 23.4423 | 0.7340 | 0.7690 | 0.7500 | 1.1642 | 0.3600 | 10 | 23.4423 | 0.7613 | 0.8393 | 0.8500 | 0.4861 | 0.2407 | 12 | 5.3597 | 0.7112 |
| vmess | G2 | PR | 0.5398 | 0.6333 | 1.5034 | 0.6227 | 44 | 8.2074 | 0.8430 | 0.0870 | 0.0500 | 4.0063 | 1.6194 | 38 | 8.2074 | 0.8589 | 0.7662 | 0.9250 | 0.2519 | 0.1244 | 6 | 5.7479 | 0.7427 |
| vmess | G2 | Pavg | 0.6312 | 0.6750 | 0.9943 | 0.5324 | 39 | 6.1762 | 0.8320 | 0.3373 | 0.2250 | 2.2417 | 1.2390 | 31 | 5.7591 | 0.8387 | 0.7781 | 0.9000 | 0.3705 | 0.1792 | 8 | 6.1762 | 0.8060 |
| vmess | G2 | RPavg | 0.8018 | 0.8083 | 0.5953 | 0.2687 | 23 | 13.2910 | 0.7060 | 0.7477 | 0.7000 | 0.8923 | 0.3775 | 12 | 13.2910 | 0.7051 | 0.8288 | 0.8625 | 0.4469 | 0.2144 | 11 | 5.7504 | 0.7069 |
| vmess | G2 | RG | 0.8253 | 0.8250 | 0.5243 | 0.2555 | 21 | 6.2162 | 0.6770 | 0.8402 | 0.8500 | 0.5282 | 0.2628 | 6 | 6.2162 | 0.7541 | 0.8179 | 0.8125 | 0.5223 | 0.2519 | 15 | 5.7635 | 0.6462 |
| vmess | G2 | G-FULL-LR | 0.6217 | 0.6333 | 1.0640 | 0.5436 | 44 | 6.5674 | 0.7672 | 0.3818 | 0.3250 | 1.8772 | 1.0283 | 27 | 6.0734 | 0.8357 | 0.7416 | 0.7875 | 0.6573 | 0.3012 | 17 | 6.5674 | 0.6583 |
| vmess | G2 | S | 0.8441 | 0.8500 | 0.4238 | 0.2146 | 18 | 6.9605 | 0.7522 | 0.7684 | 0.7000 | 0.7584 | 0.4100 | 12 | 6.4467 | 0.7738 | 0.8820 | 0.9250 | 0.2565 | 0.1169 | 6 | 6.9605 | 0.7092 |
| vmess | G2 | L-P | 0.8624 | 0.8667 | 0.3791 | 0.1903 | 16 | 6.9204 | 0.6783 | 0.7813 | 0.7250 | 0.6244 | 0.3494 | 11 | 4.6728 | 0.6839 | 0.9030 | 0.9375 | 0.2564 | 0.1107 | 5 | 6.9204 | 0.6660 |

## 逐业务

| target | group | arm | label_id | truth | scope | F1 |
| --- | --- | --- | --- | --- | --- | --- |
| shadowsocks | G0 | PP | bing.com::search_results_view | 0 | C | 0.8421 |
| shadowsocks | G0 | PP | developer.mozilla.org::document_view | 1 | C | 0.6512 |
| shadowsocks | G0 | PP | github.com::repository_view | 2 | U | 0.9500 |
| shadowsocks | G0 | PP | wikipedia.org::article_view | 3 | C | 0.7000 |
| shadowsocks | G0 | PP | youtube.com::search_results_view | 4 | U | 0.9231 |
| shadowsocks | G0 | PP | youtube.com::video_playback | 5 | C | 0.8500 |
| shadowsocks | G0 | RR | bing.com::search_results_view | 0 | C | 0.8421 |
| shadowsocks | G0 | RR | developer.mozilla.org::document_view | 1 | C | 0.6977 |
| shadowsocks | G0 | RR | github.com::repository_view | 2 | U | 0.9231 |
| shadowsocks | G0 | RR | wikipedia.org::article_view | 3 | C | 0.7368 |
| shadowsocks | G0 | RR | youtube.com::search_results_view | 4 | U | 0.9500 |
| shadowsocks | G0 | RR | youtube.com::video_playback | 5 | C | 0.8571 |
| shadowsocks | G0 | RP | bing.com::search_results_view | 0 | C | 0.8108 |
| shadowsocks | G0 | RP | developer.mozilla.org::document_view | 1 | C | 0.6512 |
| shadowsocks | G0 | RP | github.com::repository_view | 2 | U | 0.8947 |
| shadowsocks | G0 | RP | wikipedia.org::article_view | 3 | C | 0.6829 |
| shadowsocks | G0 | RP | youtube.com::search_results_view | 4 | U | 0.9500 |
| shadowsocks | G0 | RP | youtube.com::video_playback | 5 | C | 0.8780 |
| shadowsocks | G0 | PR | bing.com::search_results_view | 0 | C | 0.8421 |
| shadowsocks | G0 | PR | developer.mozilla.org::document_view | 1 | C | 0.6667 |
| shadowsocks | G0 | PR | github.com::repository_view | 2 | U | 0.8235 |
| shadowsocks | G0 | PR | wikipedia.org::article_view | 3 | C | 0.6977 |
| shadowsocks | G0 | PR | youtube.com::search_results_view | 4 | U | 0.7027 |
| shadowsocks | G0 | PR | youtube.com::video_playback | 5 | C | 0.8261 |
| shadowsocks | G0 | Pavg | bing.com::search_results_view | 0 | C | 0.8421 |
| shadowsocks | G0 | Pavg | developer.mozilla.org::document_view | 1 | C | 0.6667 |
| shadowsocks | G0 | Pavg | github.com::repository_view | 2 | U | 0.9231 |
| shadowsocks | G0 | Pavg | wikipedia.org::article_view | 3 | C | 0.7143 |
| shadowsocks | G0 | Pavg | youtube.com::search_results_view | 4 | U | 0.8571 |
| shadowsocks | G0 | Pavg | youtube.com::video_playback | 5 | C | 0.8182 |
| shadowsocks | G0 | RPavg | bing.com::search_results_view | 0 | C | 0.8108 |
| shadowsocks | G0 | RPavg | developer.mozilla.org::document_view | 1 | C | 0.6364 |
| shadowsocks | G0 | RPavg | github.com::repository_view | 2 | U | 0.8649 |
| shadowsocks | G0 | RPavg | wikipedia.org::article_view | 3 | C | 0.6667 |
| shadowsocks | G0 | RPavg | youtube.com::search_results_view | 4 | U | 0.9474 |
| shadowsocks | G0 | RPavg | youtube.com::video_playback | 5 | C | 0.8571 |
| shadowsocks | G0 | RG | bing.com::search_results_view | 0 | C | 0.8421 |
| shadowsocks | G0 | RG | developer.mozilla.org::document_view | 1 | C | 0.6829 |
| shadowsocks | G0 | RG | github.com::repository_view | 2 | U | 0.9500 |
| shadowsocks | G0 | RG | wikipedia.org::article_view | 3 | C | 0.7143 |
| shadowsocks | G0 | RG | youtube.com::search_results_view | 4 | U | 0.9744 |
| shadowsocks | G0 | RG | youtube.com::video_playback | 5 | C | 0.9000 |
| shadowsocks | G0 | G-FULL-LR | bing.com::search_results_view | 0 | C | 0.6486 |
| shadowsocks | G0 | G-FULL-LR | developer.mozilla.org::document_view | 1 | C | 0.7692 |
| shadowsocks | G0 | G-FULL-LR | github.com::repository_view | 2 | U | 0.5641 |
| shadowsocks | G0 | G-FULL-LR | wikipedia.org::article_view | 3 | C | 0.7222 |
| shadowsocks | G0 | G-FULL-LR | youtube.com::search_results_view | 4 | U | 0.3500 |
| shadowsocks | G0 | G-FULL-LR | youtube.com::video_playback | 5 | C | 0.7347 |
| shadowsocks | G0 | S | bing.com::search_results_view | 0 | C | 0.8293 |
| shadowsocks | G0 | S | developer.mozilla.org::document_view | 1 | C | 0.7907 |
| shadowsocks | G0 | S | github.com::repository_view | 2 | U | 0.8649 |
| shadowsocks | G0 | S | wikipedia.org::article_view | 3 | C | 0.7895 |
| shadowsocks | G0 | S | youtube.com::search_results_view | 4 | U | 0.8649 |
| shadowsocks | G0 | S | youtube.com::video_playback | 5 | C | 0.8636 |
| shadowsocks | G0 | L-P | bing.com::search_results_view | 0 | C | 0.8718 |
| shadowsocks | G0 | L-P | developer.mozilla.org::document_view | 1 | C | 0.8000 |
| shadowsocks | G0 | L-P | github.com::repository_view | 2 | U | 0.8649 |
| shadowsocks | G0 | L-P | wikipedia.org::article_view | 3 | C | 0.7895 |
| shadowsocks | G0 | L-P | youtube.com::search_results_view | 4 | U | 0.9189 |
| shadowsocks | G0 | L-P | youtube.com::video_playback | 5 | C | 0.8636 |
| shadowsocks | G1 | PP | bing.com::search_results_view | 0 | U | 0.7429 |
| shadowsocks | G1 | PP | developer.mozilla.org::document_view | 1 | C | 0.6038 |
| shadowsocks | G1 | PP | github.com::repository_view | 2 | C | 0.9000 |
| shadowsocks | G1 | PP | wikipedia.org::article_view | 3 | U | 0.4375 |
| shadowsocks | G1 | PP | youtube.com::search_results_view | 4 | C | 0.9500 |
| shadowsocks | G1 | PP | youtube.com::video_playback | 5 | C | 0.9500 |
| shadowsocks | G1 | RR | bing.com::search_results_view | 0 | U | 0.8649 |
| shadowsocks | G1 | RR | developer.mozilla.org::document_view | 1 | C | 0.7083 |
| shadowsocks | G1 | RR | github.com::repository_view | 2 | C | 0.9500 |
| shadowsocks | G1 | RR | wikipedia.org::article_view | 3 | U | 0.7429 |
| shadowsocks | G1 | RR | youtube.com::search_results_view | 4 | C | 0.9500 |
| shadowsocks | G1 | RR | youtube.com::video_playback | 5 | C | 0.9500 |
| shadowsocks | G1 | RP | bing.com::search_results_view | 0 | U | 0.8500 |
| shadowsocks | G1 | RP | developer.mozilla.org::document_view | 1 | C | 0.6538 |
| shadowsocks | G1 | RP | github.com::repository_view | 2 | C | 0.9500 |
| shadowsocks | G1 | RP | wikipedia.org::article_view | 3 | U | 0.5517 |
| shadowsocks | G1 | RP | youtube.com::search_results_view | 4 | C | 0.9500 |
| shadowsocks | G1 | RP | youtube.com::video_playback | 5 | C | 0.9231 |
| shadowsocks | G1 | PR | bing.com::search_results_view | 0 | U | 0.3846 |
| shadowsocks | G1 | PR | developer.mozilla.org::document_view | 1 | C | 0.5902 |
| shadowsocks | G1 | PR | github.com::repository_view | 2 | C | 0.8780 |
| shadowsocks | G1 | PR | wikipedia.org::article_view | 3 | U | 0.5625 |
| shadowsocks | G1 | PR | youtube.com::search_results_view | 4 | C | 0.9500 |
| shadowsocks | G1 | PR | youtube.com::video_playback | 5 | C | 0.9500 |
| shadowsocks | G1 | Pavg | bing.com::search_results_view | 0 | U | 0.5517 |
| shadowsocks | G1 | Pavg | developer.mozilla.org::document_view | 1 | C | 0.5714 |
| shadowsocks | G1 | Pavg | github.com::repository_view | 2 | C | 0.8780 |
| shadowsocks | G1 | Pavg | wikipedia.org::article_view | 3 | U | 0.2222 |
| shadowsocks | G1 | Pavg | youtube.com::search_results_view | 4 | C | 0.9500 |
| shadowsocks | G1 | Pavg | youtube.com::video_playback | 5 | C | 0.9500 |
| shadowsocks | G1 | RPavg | bing.com::search_results_view | 0 | U | 0.8293 |
| shadowsocks | G1 | RPavg | developer.mozilla.org::document_view | 1 | C | 0.6538 |
| shadowsocks | G1 | RPavg | github.com::repository_view | 2 | C | 0.9500 |
| shadowsocks | G1 | RPavg | wikipedia.org::article_view | 3 | U | 0.4444 |
| shadowsocks | G1 | RPavg | youtube.com::search_results_view | 4 | C | 0.9500 |
| shadowsocks | G1 | RPavg | youtube.com::video_playback | 5 | C | 0.9500 |
| shadowsocks | G1 | RG | bing.com::search_results_view | 0 | U | 0.7778 |
| shadowsocks | G1 | RG | developer.mozilla.org::document_view | 1 | C | 0.6275 |
| shadowsocks | G1 | RG | github.com::repository_view | 2 | C | 0.9500 |
| shadowsocks | G1 | RG | wikipedia.org::article_view | 3 | U | 0.5455 |
| shadowsocks | G1 | RG | youtube.com::search_results_view | 4 | C | 0.9500 |
| shadowsocks | G1 | RG | youtube.com::video_playback | 5 | C | 0.9500 |
| shadowsocks | G1 | G-FULL-LR | bing.com::search_results_view | 0 | U | 0.5946 |
| shadowsocks | G1 | G-FULL-LR | developer.mozilla.org::document_view | 1 | C | 0.6415 |
| shadowsocks | G1 | G-FULL-LR | github.com::repository_view | 2 | C | 0.8718 |
| shadowsocks | G1 | G-FULL-LR | wikipedia.org::article_view | 3 | U | 0.4118 |
| shadowsocks | G1 | G-FULL-LR | youtube.com::search_results_view | 4 | C | 0.9474 |
| shadowsocks | G1 | G-FULL-LR | youtube.com::video_playback | 5 | C | 0.9231 |
| shadowsocks | G1 | S | bing.com::search_results_view | 0 | U | 0.8718 |
| shadowsocks | G1 | S | developer.mozilla.org::document_view | 1 | C | 0.6957 |
| shadowsocks | G1 | S | github.com::repository_view | 2 | C | 0.9231 |
| shadowsocks | G1 | S | wikipedia.org::article_view | 3 | U | 0.6667 |
| shadowsocks | G1 | S | youtube.com::search_results_view | 4 | C | 0.9000 |
| shadowsocks | G1 | S | youtube.com::video_playback | 5 | C | 0.9302 |
| shadowsocks | G1 | L-P | bing.com::search_results_view | 0 | U | 0.8947 |
| shadowsocks | G1 | L-P | developer.mozilla.org::document_view | 1 | C | 0.7826 |
| shadowsocks | G1 | L-P | github.com::repository_view | 2 | C | 0.9474 |
| shadowsocks | G1 | L-P | wikipedia.org::article_view | 3 | U | 0.7429 |
| shadowsocks | G1 | L-P | youtube.com::search_results_view | 4 | C | 0.9268 |
| shadowsocks | G1 | L-P | youtube.com::video_playback | 5 | C | 0.9048 |
| shadowsocks | G2 | PP | bing.com::search_results_view | 0 | C | 0.7805 |
| shadowsocks | G2 | PP | developer.mozilla.org::document_view | 1 | U | 0.5161 |
| shadowsocks | G2 | PP | github.com::repository_view | 2 | C | 0.9744 |
| shadowsocks | G2 | PP | wikipedia.org::article_view | 3 | C | 0.6250 |
| shadowsocks | G2 | PP | youtube.com::search_results_view | 4 | C | 0.7917 |
| shadowsocks | G2 | PP | youtube.com::video_playback | 5 | U | 0.7273 |
| shadowsocks | G2 | RR | bing.com::search_results_view | 0 | C | 0.7317 |
| shadowsocks | G2 | RR | developer.mozilla.org::document_view | 1 | U | 0.7027 |
| shadowsocks | G2 | RR | github.com::repository_view | 2 | C | 0.9500 |
| shadowsocks | G2 | RR | wikipedia.org::article_view | 3 | C | 0.6829 |
| shadowsocks | G2 | RR | youtube.com::search_results_view | 4 | C | 0.7037 |
| shadowsocks | G2 | RR | youtube.com::video_playback | 5 | U | 0.4444 |
| shadowsocks | G2 | RP | bing.com::search_results_view | 0 | C | 0.8293 |
| shadowsocks | G2 | RP | developer.mozilla.org::document_view | 1 | U | 0.7805 |
| shadowsocks | G2 | RP | github.com::repository_view | 2 | C | 0.9500 |
| shadowsocks | G2 | RP | wikipedia.org::article_view | 3 | C | 0.7568 |
| shadowsocks | G2 | RP | youtube.com::search_results_view | 4 | C | 0.7037 |
| shadowsocks | G2 | RP | youtube.com::video_playback | 5 | U | 0.4444 |
| shadowsocks | G2 | PR | bing.com::search_results_view | 0 | C | 0.7442 |
| shadowsocks | G2 | PR | developer.mozilla.org::document_view | 1 | U | 0.0000 |
| shadowsocks | G2 | PR | github.com::repository_view | 2 | C | 0.9500 |
| shadowsocks | G2 | PR | wikipedia.org::article_view | 3 | C | 0.5714 |
| shadowsocks | G2 | PR | youtube.com::search_results_view | 4 | C | 0.6786 |
| shadowsocks | G2 | PR | youtube.com::video_playback | 5 | U | 0.2500 |
| shadowsocks | G2 | Pavg | bing.com::search_results_view | 0 | C | 0.7907 |
| shadowsocks | G2 | Pavg | developer.mozilla.org::document_view | 1 | U | 0.5000 |
| shadowsocks | G2 | Pavg | github.com::repository_view | 2 | C | 0.9744 |
| shadowsocks | G2 | Pavg | wikipedia.org::article_view | 3 | C | 0.6531 |
| shadowsocks | G2 | Pavg | youtube.com::search_results_view | 4 | C | 0.7308 |
| shadowsocks | G2 | Pavg | youtube.com::video_playback | 5 | U | 0.5517 |
| shadowsocks | G2 | RPavg | bing.com::search_results_view | 0 | C | 0.8095 |
| shadowsocks | G2 | RPavg | developer.mozilla.org::document_view | 1 | U | 0.6842 |
| shadowsocks | G2 | RPavg | github.com::repository_view | 2 | C | 0.9500 |
| shadowsocks | G2 | RPavg | wikipedia.org::article_view | 3 | C | 0.7000 |
| shadowsocks | G2 | RPavg | youtube.com::search_results_view | 4 | C | 0.7037 |
| shadowsocks | G2 | RPavg | youtube.com::video_playback | 5 | U | 0.3846 |
| shadowsocks | G2 | RG | bing.com::search_results_view | 0 | C | 0.7368 |
| shadowsocks | G2 | RG | developer.mozilla.org::document_view | 1 | U | 0.7317 |
| shadowsocks | G2 | RG | github.com::repository_view | 2 | C | 0.9231 |
| shadowsocks | G2 | RG | wikipedia.org::article_view | 3 | C | 0.7500 |
| shadowsocks | G2 | RG | youtube.com::search_results_view | 4 | C | 0.6923 |
| shadowsocks | G2 | RG | youtube.com::video_playback | 5 | U | 0.5333 |
| shadowsocks | G2 | G-FULL-LR | bing.com::search_results_view | 0 | C | 0.7179 |
| shadowsocks | G2 | G-FULL-LR | developer.mozilla.org::document_view | 1 | U | 0.7222 |
| shadowsocks | G2 | G-FULL-LR | github.com::repository_view | 2 | C | 0.9189 |
| shadowsocks | G2 | G-FULL-LR | wikipedia.org::article_view | 3 | C | 0.7111 |
| shadowsocks | G2 | G-FULL-LR | youtube.com::search_results_view | 4 | C | 0.6667 |
| shadowsocks | G2 | G-FULL-LR | youtube.com::video_playback | 5 | U | 0.2759 |
| shadowsocks | G2 | S | bing.com::search_results_view | 0 | C | 0.8372 |
| shadowsocks | G2 | S | developer.mozilla.org::document_view | 1 | U | 0.6667 |
| shadowsocks | G2 | S | github.com::repository_view | 2 | C | 0.9500 |
| shadowsocks | G2 | S | wikipedia.org::article_view | 3 | C | 0.7317 |
| shadowsocks | G2 | S | youtube.com::search_results_view | 4 | C | 0.7451 |
| shadowsocks | G2 | S | youtube.com::video_playback | 5 | U | 0.5517 |
| shadowsocks | G2 | L-P | bing.com::search_results_view | 0 | C | 0.8780 |
| shadowsocks | G2 | L-P | developer.mozilla.org::document_view | 1 | U | 0.7805 |
| shadowsocks | G2 | L-P | github.com::repository_view | 2 | C | 0.9231 |
| shadowsocks | G2 | L-P | wikipedia.org::article_view | 3 | C | 0.7895 |
| shadowsocks | G2 | L-P | youtube.com::search_results_view | 4 | C | 0.7917 |
| shadowsocks | G2 | L-P | youtube.com::video_playback | 5 | U | 0.6667 |
| vless | G0 | PP | bing.com::search_results_view | 0 | C | 0.7500 |
| vless | G0 | PP | developer.mozilla.org::document_view | 1 | C | 0.7317 |
| vless | G0 | PP | github.com::repository_view | 2 | U | 0.9189 |
| vless | G0 | PP | wikipedia.org::article_view | 3 | C | 0.8000 |
| vless | G0 | PP | youtube.com::search_results_view | 4 | U | 0.4286 |
| vless | G0 | PP | youtube.com::video_playback | 5 | C | 0.7347 |
| vless | G0 | RR | bing.com::search_results_view | 0 | C | 0.8000 |
| vless | G0 | RR | developer.mozilla.org::document_view | 1 | C | 0.7500 |
| vless | G0 | RR | github.com::repository_view | 2 | U | 0.8889 |
| vless | G0 | RR | wikipedia.org::article_view | 3 | C | 0.8182 |
| vless | G0 | RR | youtube.com::search_results_view | 4 | U | 0.8947 |
| vless | G0 | RR | youtube.com::video_playback | 5 | C | 0.9048 |
| vless | G0 | RP | bing.com::search_results_view | 0 | C | 0.7895 |
| vless | G0 | RP | developer.mozilla.org::document_view | 1 | C | 0.7500 |
| vless | G0 | RP | github.com::repository_view | 2 | U | 0.8889 |
| vless | G0 | RP | wikipedia.org::article_view | 3 | C | 0.7727 |
| vless | G0 | RP | youtube.com::search_results_view | 4 | U | 0.8500 |
| vless | G0 | RP | youtube.com::video_playback | 5 | C | 0.9048 |
| vless | G0 | PR | bing.com::search_results_view | 0 | C | 0.6522 |
| vless | G0 | PR | developer.mozilla.org::document_view | 1 | C | 0.6667 |
| vless | G0 | PR | github.com::repository_view | 2 | U | 0.0000 |
| vless | G0 | PR | wikipedia.org::article_view | 3 | C | 0.6531 |
| vless | G0 | PR | youtube.com::search_results_view | 4 | U | 0.0909 |
| vless | G0 | PR | youtube.com::video_playback | 5 | C | 0.6552 |
| vless | G0 | Pavg | bing.com::search_results_view | 0 | C | 0.7317 |
| vless | G0 | Pavg | developer.mozilla.org::document_view | 1 | C | 0.6667 |
| vless | G0 | Pavg | github.com::repository_view | 2 | U | 0.8649 |
| vless | G0 | Pavg | wikipedia.org::article_view | 3 | C | 0.6957 |
| vless | G0 | Pavg | youtube.com::search_results_view | 4 | U | 0.0909 |
| vless | G0 | Pavg | youtube.com::video_playback | 5 | C | 0.7308 |
| vless | G0 | RPavg | bing.com::search_results_view | 0 | C | 0.7895 |
| vless | G0 | RPavg | developer.mozilla.org::document_view | 1 | C | 0.7500 |
| vless | G0 | RPavg | github.com::repository_view | 2 | U | 0.8889 |
| vless | G0 | RPavg | wikipedia.org::article_view | 3 | C | 0.7556 |
| vless | G0 | RPavg | youtube.com::search_results_view | 4 | U | 0.8421 |
| vless | G0 | RPavg | youtube.com::video_playback | 5 | C | 0.8837 |
| vless | G0 | RG | bing.com::search_results_view | 0 | C | 0.8421 |
| vless | G0 | RG | developer.mozilla.org::document_view | 1 | C | 0.7805 |
| vless | G0 | RG | github.com::repository_view | 2 | U | 0.8947 |
| vless | G0 | RG | wikipedia.org::article_view | 3 | C | 0.8293 |
| vless | G0 | RG | youtube.com::search_results_view | 4 | U | 0.8095 |
| vless | G0 | RG | youtube.com::video_playback | 5 | C | 0.9000 |
| vless | G0 | G-FULL-LR | bing.com::search_results_view | 0 | C | 0.6667 |
| vless | G0 | G-FULL-LR | developer.mozilla.org::document_view | 1 | C | 0.8000 |
| vless | G0 | G-FULL-LR | github.com::repository_view | 2 | U | 0.7179 |
| vless | G0 | G-FULL-LR | wikipedia.org::article_view | 3 | C | 0.7442 |
| vless | G0 | G-FULL-LR | youtube.com::search_results_view | 4 | U | 0.3889 |
| vless | G0 | G-FULL-LR | youtube.com::video_playback | 5 | C | 0.6939 |
| vless | G0 | S | bing.com::search_results_view | 0 | C | 0.8421 |
| vless | G0 | S | developer.mozilla.org::document_view | 1 | C | 0.8182 |
| vless | G0 | S | github.com::repository_view | 2 | U | 0.8947 |
| vless | G0 | S | wikipedia.org::article_view | 3 | C | 0.8421 |
| vless | G0 | S | youtube.com::search_results_view | 4 | U | 0.8947 |
| vless | G0 | S | youtube.com::video_playback | 5 | C | 0.8636 |
| vless | G0 | L-P | bing.com::search_results_view | 0 | C | 0.8421 |
| vless | G0 | L-P | developer.mozilla.org::document_view | 1 | C | 0.8372 |
| vless | G0 | L-P | github.com::repository_view | 2 | U | 0.8889 |
| vless | G0 | L-P | wikipedia.org::article_view | 3 | C | 0.8718 |
| vless | G0 | L-P | youtube.com::search_results_view | 4 | U | 0.8571 |
| vless | G0 | L-P | youtube.com::video_playback | 5 | C | 0.9048 |
| vless | G1 | PP | bing.com::search_results_view | 0 | U | 0.6286 |
| vless | G1 | PP | developer.mozilla.org::document_view | 1 | C | 0.6667 |
| vless | G1 | PP | github.com::repository_view | 2 | C | 0.8947 |
| vless | G1 | PP | wikipedia.org::article_view | 3 | U | 0.4286 |
| vless | G1 | PP | youtube.com::search_results_view | 4 | C | 0.8571 |
| vless | G1 | PP | youtube.com::video_playback | 5 | C | 0.9500 |
| vless | G1 | RR | bing.com::search_results_view | 0 | U | 0.7368 |
| vless | G1 | RR | developer.mozilla.org::document_view | 1 | C | 0.7660 |
| vless | G1 | RR | github.com::repository_view | 2 | C | 0.9231 |
| vless | G1 | RR | wikipedia.org::article_view | 3 | U | 0.7429 |
| vless | G1 | RR | youtube.com::search_results_view | 4 | C | 0.8780 |
| vless | G1 | RR | youtube.com::video_playback | 5 | C | 0.9500 |
| vless | G1 | RP | bing.com::search_results_view | 0 | U | 0.7317 |
| vless | G1 | RP | developer.mozilla.org::document_view | 1 | C | 0.8000 |
| vless | G1 | RP | github.com::repository_view | 2 | C | 0.9231 |
| vless | G1 | RP | wikipedia.org::article_view | 3 | U | 0.8000 |
| vless | G1 | RP | youtube.com::search_results_view | 4 | C | 0.8500 |
| vless | G1 | RP | youtube.com::video_playback | 5 | C | 0.9500 |
| vless | G1 | PR | bing.com::search_results_view | 0 | U | 0.0000 |
| vless | G1 | PR | developer.mozilla.org::document_view | 1 | C | 0.5634 |
| vless | G1 | PR | github.com::repository_view | 2 | C | 0.9000 |
| vless | G1 | PR | wikipedia.org::article_view | 3 | U | 0.0000 |
| vless | G1 | PR | youtube.com::search_results_view | 4 | C | 0.8085 |
| vless | G1 | PR | youtube.com::video_playback | 5 | C | 0.9268 |
| vless | G1 | Pavg | bing.com::search_results_view | 0 | U | 0.0833 |
| vless | G1 | Pavg | developer.mozilla.org::document_view | 1 | C | 0.5938 |
| vless | G1 | Pavg | github.com::repository_view | 2 | C | 0.9231 |
| vless | G1 | Pavg | wikipedia.org::article_view | 3 | U | 0.4444 |
| vless | G1 | Pavg | youtube.com::search_results_view | 4 | C | 0.8444 |
| vless | G1 | Pavg | youtube.com::video_playback | 5 | C | 0.9268 |
| vless | G1 | RPavg | bing.com::search_results_view | 0 | U | 0.7368 |
| vless | G1 | RPavg | developer.mozilla.org::document_view | 1 | C | 0.7556 |
| vless | G1 | RPavg | github.com::repository_view | 2 | C | 0.9000 |
| vless | G1 | RPavg | wikipedia.org::article_view | 3 | U | 0.8235 |
| vless | G1 | RPavg | youtube.com::search_results_view | 4 | C | 0.8837 |
| vless | G1 | RPavg | youtube.com::video_playback | 5 | C | 0.9500 |
| vless | G1 | RG | bing.com::search_results_view | 0 | U | 0.6250 |
| vless | G1 | RG | developer.mozilla.org::document_view | 1 | C | 0.8000 |
| vless | G1 | RG | github.com::repository_view | 2 | C | 0.9231 |
| vless | G1 | RG | wikipedia.org::article_view | 3 | U | 0.7000 |
| vless | G1 | RG | youtube.com::search_results_view | 4 | C | 0.8837 |
| vless | G1 | RG | youtube.com::video_playback | 5 | C | 0.9268 |
| vless | G1 | G-FULL-LR | bing.com::search_results_view | 0 | U | 0.5128 |
| vless | G1 | G-FULL-LR | developer.mozilla.org::document_view | 1 | C | 0.7059 |
| vless | G1 | G-FULL-LR | github.com::repository_view | 2 | C | 0.7222 |
| vless | G1 | G-FULL-LR | wikipedia.org::article_view | 3 | U | 0.4737 |
| vless | G1 | G-FULL-LR | youtube.com::search_results_view | 4 | C | 0.8718 |
| vless | G1 | G-FULL-LR | youtube.com::video_playback | 5 | C | 0.9189 |
| vless | G1 | S | bing.com::search_results_view | 0 | U | 0.7778 |
| vless | G1 | S | developer.mozilla.org::document_view | 1 | C | 0.7826 |
| vless | G1 | S | github.com::repository_view | 2 | C | 0.9231 |
| vless | G1 | S | wikipedia.org::article_view | 3 | U | 0.8108 |
| vless | G1 | S | youtube.com::search_results_view | 4 | C | 0.8571 |
| vless | G1 | S | youtube.com::video_playback | 5 | C | 0.9000 |
| vless | G1 | L-P | bing.com::search_results_view | 0 | U | 0.7778 |
| vless | G1 | L-P | developer.mozilla.org::document_view | 1 | C | 0.7826 |
| vless | G1 | L-P | github.com::repository_view | 2 | C | 0.9231 |
| vless | G1 | L-P | wikipedia.org::article_view | 3 | U | 0.8333 |
| vless | G1 | L-P | youtube.com::search_results_view | 4 | C | 0.8095 |
| vless | G1 | L-P | youtube.com::video_playback | 5 | C | 0.8780 |
| vless | G2 | PP | bing.com::search_results_view | 0 | C | 0.8293 |
| vless | G2 | PP | developer.mozilla.org::document_view | 1 | U | 0.7317 |
| vless | G2 | PP | github.com::repository_view | 2 | C | 0.9500 |
| vless | G2 | PP | wikipedia.org::article_view | 3 | C | 0.7368 |
| vless | G2 | PP | youtube.com::search_results_view | 4 | C | 0.7727 |
| vless | G2 | PP | youtube.com::video_playback | 5 | U | 0.7222 |
| vless | G2 | RR | bing.com::search_results_view | 0 | C | 0.7692 |
| vless | G2 | RR | developer.mozilla.org::document_view | 1 | U | 0.6829 |
| vless | G2 | RR | github.com::repository_view | 2 | C | 0.8947 |
| vless | G2 | RR | wikipedia.org::article_view | 3 | C | 0.7805 |
| vless | G2 | RR | youtube.com::search_results_view | 4 | C | 0.9048 |
| vless | G2 | RR | youtube.com::video_playback | 5 | U | 0.9231 |
| vless | G2 | RP | bing.com::search_results_view | 0 | C | 0.8293 |
| vless | G2 | RP | developer.mozilla.org::document_view | 1 | U | 0.7619 |
| vless | G2 | RP | github.com::repository_view | 2 | C | 0.8500 |
| vless | G2 | RP | wikipedia.org::article_view | 3 | C | 0.7895 |
| vless | G2 | RP | youtube.com::search_results_view | 4 | C | 0.8780 |
| vless | G2 | RP | youtube.com::video_playback | 5 | U | 0.8947 |
| vless | G2 | PR | bing.com::search_results_view | 0 | C | 0.8636 |
| vless | G2 | PR | developer.mozilla.org::document_view | 1 | U | 0.2609 |
| vless | G2 | PR | github.com::repository_view | 2 | C | 0.9268 |
| vless | G2 | PR | wikipedia.org::article_view | 3 | C | 0.7170 |
| vless | G2 | PR | youtube.com::search_results_view | 4 | C | 0.6207 |
| vless | G2 | PR | youtube.com::video_playback | 5 | U | 0.0952 |
| vless | G2 | Pavg | bing.com::search_results_view | 0 | C | 0.8293 |
| vless | G2 | Pavg | developer.mozilla.org::document_view | 1 | U | 0.5161 |
| vless | G2 | Pavg | github.com::repository_view | 2 | C | 0.9000 |
| vless | G2 | Pavg | wikipedia.org::article_view | 3 | C | 0.7083 |
| vless | G2 | Pavg | youtube.com::search_results_view | 4 | C | 0.6909 |
| vless | G2 | Pavg | youtube.com::video_playback | 5 | U | 0.4000 |
| vless | G2 | RPavg | bing.com::search_results_view | 0 | C | 0.7692 |
| vless | G2 | RPavg | developer.mozilla.org::document_view | 1 | U | 0.6667 |
| vless | G2 | RPavg | github.com::repository_view | 2 | C | 0.8500 |
| vless | G2 | RPavg | wikipedia.org::article_view | 3 | C | 0.7619 |
| vless | G2 | RPavg | youtube.com::search_results_view | 4 | C | 0.8571 |
| vless | G2 | RPavg | youtube.com::video_playback | 5 | U | 0.8947 |
| vless | G2 | RG | bing.com::search_results_view | 0 | C | 0.7692 |
| vless | G2 | RG | developer.mozilla.org::document_view | 1 | U | 0.7727 |
| vless | G2 | RG | github.com::repository_view | 2 | C | 0.8421 |
| vless | G2 | RG | wikipedia.org::article_view | 3 | C | 0.7368 |
| vless | G2 | RG | youtube.com::search_results_view | 4 | C | 0.8718 |
| vless | G2 | RG | youtube.com::video_playback | 5 | U | 0.9048 |
| vless | G2 | G-FULL-LR | bing.com::search_results_view | 0 | C | 0.7568 |
| vless | G2 | G-FULL-LR | developer.mozilla.org::document_view | 1 | U | 0.6316 |
| vless | G2 | G-FULL-LR | github.com::repository_view | 2 | C | 0.9474 |
| vless | G2 | G-FULL-LR | wikipedia.org::article_view | 3 | C | 0.6341 |
| vless | G2 | G-FULL-LR | youtube.com::search_results_view | 4 | C | 0.6383 |
| vless | G2 | G-FULL-LR | youtube.com::video_playback | 5 | U | 0.4615 |
| vless | G2 | S | bing.com::search_results_view | 0 | C | 0.8205 |
| vless | G2 | S | developer.mozilla.org::document_view | 1 | U | 0.7368 |
| vless | G2 | S | github.com::repository_view | 2 | C | 0.9231 |
| vless | G2 | S | wikipedia.org::article_view | 3 | C | 0.8372 |
| vless | G2 | S | youtube.com::search_results_view | 4 | C | 0.8780 |
| vless | G2 | S | youtube.com::video_playback | 5 | U | 0.9000 |
| vless | G2 | L-P | bing.com::search_results_view | 0 | C | 0.8780 |
| vless | G2 | L-P | developer.mozilla.org::document_view | 1 | U | 0.7778 |
| vless | G2 | L-P | github.com::repository_view | 2 | C | 0.9231 |
| vless | G2 | L-P | wikipedia.org::article_view | 3 | C | 0.8571 |
| vless | G2 | L-P | youtube.com::search_results_view | 4 | C | 0.9048 |
| vless | G2 | L-P | youtube.com::video_playback | 5 | U | 0.9000 |
| trojan | G0 | PP | bing.com::search_results_view | 0 | C | 0.8500 |
| trojan | G0 | PP | developer.mozilla.org::document_view | 1 | C | 0.8293 |
| trojan | G0 | PP | github.com::repository_view | 2 | U | 0.9302 |
| trojan | G0 | PP | wikipedia.org::article_view | 3 | C | 0.8649 |
| trojan | G0 | PP | youtube.com::search_results_view | 4 | U | 0.5333 |
| trojan | G0 | PP | youtube.com::video_playback | 5 | C | 0.7755 |
| trojan | G0 | RR | bing.com::search_results_view | 0 | C | 0.8500 |
| trojan | G0 | RR | developer.mozilla.org::document_view | 1 | C | 0.7907 |
| trojan | G0 | RR | github.com::repository_view | 2 | U | 0.9756 |
| trojan | G0 | RR | wikipedia.org::article_view | 3 | C | 0.8333 |
| trojan | G0 | RR | youtube.com::search_results_view | 4 | U | 0.8780 |
| trojan | G0 | RR | youtube.com::video_playback | 5 | C | 0.9231 |
| trojan | G0 | RP | bing.com::search_results_view | 0 | C | 0.8718 |
| trojan | G0 | RP | developer.mozilla.org::document_view | 1 | C | 0.8095 |
| trojan | G0 | RP | github.com::repository_view | 2 | U | 0.9524 |
| trojan | G0 | RP | wikipedia.org::article_view | 3 | C | 0.8649 |
| trojan | G0 | RP | youtube.com::search_results_view | 4 | U | 0.8780 |
| trojan | G0 | RP | youtube.com::video_playback | 5 | C | 0.9231 |
| trojan | G0 | PR | bing.com::search_results_view | 0 | C | 0.7234 |
| trojan | G0 | PR | developer.mozilla.org::document_view | 1 | C | 0.6792 |
| trojan | G0 | PR | github.com::repository_view | 2 | U | 0.3846 |
| trojan | G0 | PR | wikipedia.org::article_view | 3 | C | 0.8000 |
| trojan | G0 | PR | youtube.com::search_results_view | 4 | U | 0.0000 |
| trojan | G0 | PR | youtube.com::video_playback | 5 | C | 0.7407 |
| trojan | G0 | Pavg | bing.com::search_results_view | 0 | C | 0.8372 |
| trojan | G0 | Pavg | developer.mozilla.org::document_view | 1 | C | 0.8372 |
| trojan | G0 | Pavg | github.com::repository_view | 2 | U | 0.9500 |
| trojan | G0 | Pavg | wikipedia.org::article_view | 3 | C | 0.8000 |
| trojan | G0 | Pavg | youtube.com::search_results_view | 4 | U | 0.0000 |
| trojan | G0 | Pavg | youtube.com::video_playback | 5 | C | 0.7547 |
| trojan | G0 | RPavg | bing.com::search_results_view | 0 | C | 0.8421 |
| trojan | G0 | RPavg | developer.mozilla.org::document_view | 1 | C | 0.8182 |
| trojan | G0 | RPavg | github.com::repository_view | 2 | U | 0.9756 |
| trojan | G0 | RPavg | wikipedia.org::article_view | 3 | C | 0.8421 |
| trojan | G0 | RPavg | youtube.com::search_results_view | 4 | U | 0.8718 |
| trojan | G0 | RPavg | youtube.com::video_playback | 5 | C | 0.9500 |
| trojan | G0 | RG | bing.com::search_results_view | 0 | C | 0.8947 |
| trojan | G0 | RG | developer.mozilla.org::document_view | 1 | C | 0.8095 |
| trojan | G0 | RG | github.com::repository_view | 2 | U | 0.9500 |
| trojan | G0 | RG | wikipedia.org::article_view | 3 | C | 0.8421 |
| trojan | G0 | RG | youtube.com::search_results_view | 4 | U | 0.8780 |
| trojan | G0 | RG | youtube.com::video_playback | 5 | C | 0.9268 |
| trojan | G0 | G-FULL-LR | bing.com::search_results_view | 0 | C | 0.7059 |
| trojan | G0 | G-FULL-LR | developer.mozilla.org::document_view | 1 | C | 0.7692 |
| trojan | G0 | G-FULL-LR | github.com::repository_view | 2 | U | 0.6383 |
| trojan | G0 | G-FULL-LR | wikipedia.org::article_view | 3 | C | 0.7692 |
| trojan | G0 | G-FULL-LR | youtube.com::search_results_view | 4 | U | 0.3030 |
| trojan | G0 | G-FULL-LR | youtube.com::video_playback | 5 | C | 0.7500 |
| trojan | G0 | S | bing.com::search_results_view | 0 | C | 0.8947 |
| trojan | G0 | S | developer.mozilla.org::document_view | 1 | C | 0.9048 |
| trojan | G0 | S | github.com::repository_view | 2 | U | 0.9756 |
| trojan | G0 | S | wikipedia.org::article_view | 3 | C | 0.9524 |
| trojan | G0 | S | youtube.com::search_results_view | 4 | U | 0.8947 |
| trojan | G0 | S | youtube.com::video_playback | 5 | C | 0.9231 |
| trojan | G0 | L-P | bing.com::search_results_view | 0 | C | 0.8947 |
| trojan | G0 | L-P | developer.mozilla.org::document_view | 1 | C | 0.9048 |
| trojan | G0 | L-P | github.com::repository_view | 2 | U | 0.9756 |
| trojan | G0 | L-P | wikipedia.org::article_view | 3 | C | 0.9268 |
| trojan | G0 | L-P | youtube.com::search_results_view | 4 | U | 0.8421 |
| trojan | G0 | L-P | youtube.com::video_playback | 5 | C | 0.9000 |
| trojan | G1 | PP | bing.com::search_results_view | 0 | U | 0.7273 |
| trojan | G1 | PP | developer.mozilla.org::document_view | 1 | C | 0.6897 |
| trojan | G1 | PP | github.com::repository_view | 2 | C | 0.9744 |
| trojan | G1 | PP | wikipedia.org::article_view | 3 | U | 0.4615 |
| trojan | G1 | PP | youtube.com::search_results_view | 4 | C | 0.8372 |
| trojan | G1 | PP | youtube.com::video_playback | 5 | C | 0.9268 |
| trojan | G1 | RR | bing.com::search_results_view | 0 | U | 0.8947 |
| trojan | G1 | RR | developer.mozilla.org::document_view | 1 | C | 0.8571 |
| trojan | G1 | RR | github.com::repository_view | 2 | C | 0.9744 |
| trojan | G1 | RR | wikipedia.org::article_view | 3 | U | 0.9048 |
| trojan | G1 | RR | youtube.com::search_results_view | 4 | C | 0.8500 |
| trojan | G1 | RR | youtube.com::video_playback | 5 | C | 0.9231 |
| trojan | G1 | RP | bing.com::search_results_view | 0 | U | 0.7895 |
| trojan | G1 | RP | developer.mozilla.org::document_view | 1 | C | 0.7907 |
| trojan | G1 | RP | github.com::repository_view | 2 | C | 0.9744 |
| trojan | G1 | RP | wikipedia.org::article_view | 3 | U | 0.7805 |
| trojan | G1 | RP | youtube.com::search_results_view | 4 | C | 0.8718 |
| trojan | G1 | RP | youtube.com::video_playback | 5 | C | 0.9000 |
| trojan | G1 | PR | bing.com::search_results_view | 0 | U | 0.0000 |
| trojan | G1 | PR | developer.mozilla.org::document_view | 1 | C | 0.5405 |
| trojan | G1 | PR | github.com::repository_view | 2 | C | 0.9744 |
| trojan | G1 | PR | wikipedia.org::article_view | 3 | U | 0.0000 |
| trojan | G1 | PR | youtube.com::search_results_view | 4 | C | 0.8444 |
| trojan | G1 | PR | youtube.com::video_playback | 5 | C | 0.9048 |
| trojan | G1 | Pavg | bing.com::search_results_view | 0 | U | 0.0909 |
| trojan | G1 | Pavg | developer.mozilla.org::document_view | 1 | C | 0.5797 |
| trojan | G1 | Pavg | github.com::repository_view | 2 | C | 0.9500 |
| trojan | G1 | Pavg | wikipedia.org::article_view | 3 | U | 0.4000 |
| trojan | G1 | Pavg | youtube.com::search_results_view | 4 | C | 0.8837 |
| trojan | G1 | Pavg | youtube.com::video_playback | 5 | C | 0.8780 |
| trojan | G1 | RPavg | bing.com::search_results_view | 0 | U | 0.7778 |
| trojan | G1 | RPavg | developer.mozilla.org::document_view | 1 | C | 0.7805 |
| trojan | G1 | RPavg | github.com::repository_view | 2 | C | 0.9744 |
| trojan | G1 | RPavg | wikipedia.org::article_view | 3 | U | 0.8636 |
| trojan | G1 | RPavg | youtube.com::search_results_view | 4 | C | 0.9000 |
| trojan | G1 | RPavg | youtube.com::video_playback | 5 | C | 0.9500 |
| trojan | G1 | RG | bing.com::search_results_view | 0 | U | 0.6857 |
| trojan | G1 | RG | developer.mozilla.org::document_view | 1 | C | 0.6512 |
| trojan | G1 | RG | github.com::repository_view | 2 | C | 0.9744 |
| trojan | G1 | RG | wikipedia.org::article_view | 3 | U | 0.6222 |
| trojan | G1 | RG | youtube.com::search_results_view | 4 | C | 0.8947 |
| trojan | G1 | RG | youtube.com::video_playback | 5 | C | 0.9000 |
| trojan | G1 | G-FULL-LR | bing.com::search_results_view | 0 | U | 0.5556 |
| trojan | G1 | G-FULL-LR | developer.mozilla.org::document_view | 1 | C | 0.7407 |
| trojan | G1 | G-FULL-LR | github.com::repository_view | 2 | C | 0.9189 |
| trojan | G1 | G-FULL-LR | wikipedia.org::article_view | 3 | U | 0.3429 |
| trojan | G1 | G-FULL-LR | youtube.com::search_results_view | 4 | C | 0.9000 |
| trojan | G1 | G-FULL-LR | youtube.com::video_playback | 5 | C | 0.9474 |
| trojan | G1 | S | bing.com::search_results_view | 0 | U | 0.9231 |
| trojan | G1 | S | developer.mozilla.org::document_view | 1 | C | 0.9048 |
| trojan | G1 | S | github.com::repository_view | 2 | C | 0.9756 |
| trojan | G1 | S | wikipedia.org::article_view | 3 | U | 0.9500 |
| trojan | G1 | S | youtube.com::search_results_view | 4 | C | 0.9000 |
| trojan | G1 | S | youtube.com::video_playback | 5 | C | 0.8947 |
| trojan | G1 | L-P | bing.com::search_results_view | 0 | U | 0.9231 |
| trojan | G1 | L-P | developer.mozilla.org::document_view | 1 | C | 0.9048 |
| trojan | G1 | L-P | github.com::repository_view | 2 | C | 1.0000 |
| trojan | G1 | L-P | wikipedia.org::article_view | 3 | U | 0.9268 |
| trojan | G1 | L-P | youtube.com::search_results_view | 4 | C | 0.8947 |
| trojan | G1 | L-P | youtube.com::video_playback | 5 | C | 0.9500 |
| trojan | G2 | PP | bing.com::search_results_view | 0 | C | 0.8205 |
| trojan | G2 | PP | developer.mozilla.org::document_view | 1 | U | 0.8095 |
| trojan | G2 | PP | github.com::repository_view | 2 | C | 0.9500 |
| trojan | G2 | PP | wikipedia.org::article_view | 3 | C | 0.9231 |
| trojan | G2 | PP | youtube.com::search_results_view | 4 | C | 0.8000 |
| trojan | G2 | PP | youtube.com::video_playback | 5 | U | 0.8000 |
| trojan | G2 | RR | bing.com::search_results_view | 0 | C | 0.8889 |
| trojan | G2 | RR | developer.mozilla.org::document_view | 1 | U | 0.8837 |
| trojan | G2 | RR | github.com::repository_view | 2 | C | 0.9756 |
| trojan | G2 | RR | wikipedia.org::article_view | 3 | C | 0.8421 |
| trojan | G2 | RR | youtube.com::search_results_view | 4 | C | 0.9091 |
| trojan | G2 | RR | youtube.com::video_playback | 5 | U | 0.8947 |
| trojan | G2 | RP | bing.com::search_results_view | 0 | C | 0.8718 |
| trojan | G2 | RP | developer.mozilla.org::document_view | 1 | U | 0.8421 |
| trojan | G2 | RP | github.com::repository_view | 2 | C | 0.9048 |
| trojan | G2 | RP | wikipedia.org::article_view | 3 | C | 0.9000 |
| trojan | G2 | RP | youtube.com::search_results_view | 4 | C | 0.8500 |
| trojan | G2 | RP | youtube.com::video_playback | 5 | U | 0.8780 |
| trojan | G2 | PR | bing.com::search_results_view | 0 | C | 0.8636 |
| trojan | G2 | PR | developer.mozilla.org::document_view | 1 | U | 0.0000 |
| trojan | G2 | PR | github.com::repository_view | 2 | C | 1.0000 |
| trojan | G2 | PR | wikipedia.org::article_view | 3 | C | 0.6909 |
| trojan | G2 | PR | youtube.com::search_results_view | 4 | C | 0.6780 |
| trojan | G2 | PR | youtube.com::video_playback | 5 | U | 0.1818 |
| trojan | G2 | Pavg | bing.com::search_results_view | 0 | C | 0.8372 |
| trojan | G2 | Pavg | developer.mozilla.org::document_view | 1 | U | 0.6875 |
| trojan | G2 | Pavg | github.com::repository_view | 2 | C | 0.9756 |
| trojan | G2 | Pavg | wikipedia.org::article_view | 3 | C | 0.8636 |
| trojan | G2 | Pavg | youtube.com::search_results_view | 4 | C | 0.6786 |
| trojan | G2 | Pavg | youtube.com::video_playback | 5 | U | 0.3333 |
| trojan | G2 | RPavg | bing.com::search_results_view | 0 | C | 0.8421 |
| trojan | G2 | RPavg | developer.mozilla.org::document_view | 1 | U | 0.7778 |
| trojan | G2 | RPavg | github.com::repository_view | 2 | C | 0.9524 |
| trojan | G2 | RPavg | wikipedia.org::article_view | 3 | C | 0.8372 |
| trojan | G2 | RPavg | youtube.com::search_results_view | 4 | C | 0.9048 |
| trojan | G2 | RPavg | youtube.com::video_playback | 5 | U | 0.9231 |
| trojan | G2 | RG | bing.com::search_results_view | 0 | C | 0.9189 |
| trojan | G2 | RG | developer.mozilla.org::document_view | 1 | U | 0.7805 |
| trojan | G2 | RG | github.com::repository_view | 2 | C | 0.9744 |
| trojan | G2 | RG | wikipedia.org::article_view | 3 | C | 0.8095 |
| trojan | G2 | RG | youtube.com::search_results_view | 4 | C | 0.9189 |
| trojan | G2 | RG | youtube.com::video_playback | 5 | U | 0.9091 |
| trojan | G2 | G-FULL-LR | bing.com::search_results_view | 0 | C | 0.9231 |
| trojan | G2 | G-FULL-LR | developer.mozilla.org::document_view | 1 | U | 0.7000 |
| trojan | G2 | G-FULL-LR | github.com::repository_view | 2 | C | 0.9744 |
| trojan | G2 | G-FULL-LR | wikipedia.org::article_view | 3 | C | 0.7000 |
| trojan | G2 | G-FULL-LR | youtube.com::search_results_view | 4 | C | 0.7059 |
| trojan | G2 | G-FULL-LR | youtube.com::video_playback | 5 | U | 0.4516 |
| trojan | G2 | S | bing.com::search_results_view | 0 | C | 0.9231 |
| trojan | G2 | S | developer.mozilla.org::document_view | 1 | U | 0.9231 |
| trojan | G2 | S | github.com::repository_view | 2 | C | 0.9524 |
| trojan | G2 | S | wikipedia.org::article_view | 3 | C | 0.8780 |
| trojan | G2 | S | youtube.com::search_results_view | 4 | C | 0.8780 |
| trojan | G2 | S | youtube.com::video_playback | 5 | U | 0.8947 |
| trojan | G2 | L-P | bing.com::search_results_view | 0 | C | 0.8889 |
| trojan | G2 | L-P | developer.mozilla.org::document_view | 1 | U | 0.9000 |
| trojan | G2 | L-P | github.com::repository_view | 2 | C | 0.9302 |
| trojan | G2 | L-P | wikipedia.org::article_view | 3 | C | 0.8837 |
| trojan | G2 | L-P | youtube.com::search_results_view | 4 | C | 0.9000 |
| trojan | G2 | L-P | youtube.com::video_playback | 5 | U | 0.9474 |
| vmess | G0 | PP | bing.com::search_results_view | 0 | C | 0.7778 |
| vmess | G0 | PP | developer.mozilla.org::document_view | 1 | C | 0.7568 |
| vmess | G0 | PP | github.com::repository_view | 2 | U | 0.9091 |
| vmess | G0 | PP | wikipedia.org::article_view | 3 | C | 0.7907 |
| vmess | G0 | PP | youtube.com::search_results_view | 4 | U | 0.6471 |
| vmess | G0 | PP | youtube.com::video_playback | 5 | C | 0.8261 |
| vmess | G0 | RR | bing.com::search_results_view | 0 | C | 0.7895 |
| vmess | G0 | RR | developer.mozilla.org::document_view | 1 | C | 0.7368 |
| vmess | G0 | RR | github.com::repository_view | 2 | U | 0.9756 |
| vmess | G0 | RR | wikipedia.org::article_view | 3 | C | 0.7619 |
| vmess | G0 | RR | youtube.com::search_results_view | 4 | U | 0.8780 |
| vmess | G0 | RR | youtube.com::video_playback | 5 | C | 0.9500 |
| vmess | G0 | RP | bing.com::search_results_view | 0 | C | 0.8333 |
| vmess | G0 | RP | developer.mozilla.org::document_view | 1 | C | 0.7692 |
| vmess | G0 | RP | github.com::repository_view | 2 | U | 0.9268 |
| vmess | G0 | RP | wikipedia.org::article_view | 3 | C | 0.7805 |
| vmess | G0 | RP | youtube.com::search_results_view | 4 | U | 0.9091 |
| vmess | G0 | RP | youtube.com::video_playback | 5 | C | 0.9744 |
| vmess | G0 | PR | bing.com::search_results_view | 0 | C | 0.6296 |
| vmess | G0 | PR | developer.mozilla.org::document_view | 1 | C | 0.6829 |
| vmess | G0 | PR | github.com::repository_view | 2 | U | 0.4444 |
| vmess | G0 | PR | wikipedia.org::article_view | 3 | C | 0.6957 |
| vmess | G0 | PR | youtube.com::search_results_view | 4 | U | 0.0000 |
| vmess | G0 | PR | youtube.com::video_playback | 5 | C | 0.7451 |
| vmess | G0 | Pavg | bing.com::search_results_view | 0 | C | 0.7556 |
| vmess | G0 | Pavg | developer.mozilla.org::document_view | 1 | C | 0.7895 |
| vmess | G0 | Pavg | github.com::repository_view | 2 | U | 0.8780 |
| vmess | G0 | Pavg | wikipedia.org::article_view | 3 | C | 0.7500 |
| vmess | G0 | Pavg | youtube.com::search_results_view | 4 | U | 0.0909 |
| vmess | G0 | Pavg | youtube.com::video_playback | 5 | C | 0.8261 |
| vmess | G0 | RPavg | bing.com::search_results_view | 0 | C | 0.8718 |
| vmess | G0 | RPavg | developer.mozilla.org::document_view | 1 | C | 0.8000 |
| vmess | G0 | RPavg | github.com::repository_view | 2 | U | 0.9500 |
| vmess | G0 | RPavg | wikipedia.org::article_view | 3 | C | 0.8000 |
| vmess | G0 | RPavg | youtube.com::search_results_view | 4 | U | 0.9048 |
| vmess | G0 | RPavg | youtube.com::video_playback | 5 | C | 0.9744 |
| vmess | G0 | RG | bing.com::search_results_view | 0 | C | 0.8947 |
| vmess | G0 | RG | developer.mozilla.org::document_view | 1 | C | 0.8000 |
| vmess | G0 | RG | github.com::repository_view | 2 | U | 0.9268 |
| vmess | G0 | RG | wikipedia.org::article_view | 3 | C | 0.8000 |
| vmess | G0 | RG | youtube.com::search_results_view | 4 | U | 0.8780 |
| vmess | G0 | RG | youtube.com::video_playback | 5 | C | 0.9500 |
| vmess | G0 | G-FULL-LR | bing.com::search_results_view | 0 | C | 0.5500 |
| vmess | G0 | G-FULL-LR | developer.mozilla.org::document_view | 1 | C | 0.8000 |
| vmess | G0 | G-FULL-LR | github.com::repository_view | 2 | U | 0.4444 |
| vmess | G0 | G-FULL-LR | wikipedia.org::article_view | 3 | C | 0.7368 |
| vmess | G0 | G-FULL-LR | youtube.com::search_results_view | 4 | U | 0.4103 |
| vmess | G0 | G-FULL-LR | youtube.com::video_playback | 5 | C | 0.8085 |
| vmess | G0 | S | bing.com::search_results_view | 0 | C | 0.8000 |
| vmess | G0 | S | developer.mozilla.org::document_view | 1 | C | 0.8444 |
| vmess | G0 | S | github.com::repository_view | 2 | U | 0.9756 |
| vmess | G0 | S | wikipedia.org::article_view | 3 | C | 0.8333 |
| vmess | G0 | S | youtube.com::search_results_view | 4 | U | 0.9231 |
| vmess | G0 | S | youtube.com::video_playback | 5 | C | 0.9744 |
| vmess | G0 | L-P | bing.com::search_results_view | 0 | C | 0.8205 |
| vmess | G0 | L-P | developer.mozilla.org::document_view | 1 | C | 0.8837 |
| vmess | G0 | L-P | github.com::repository_view | 2 | U | 0.9500 |
| vmess | G0 | L-P | wikipedia.org::article_view | 3 | C | 0.9231 |
| vmess | G0 | L-P | youtube.com::search_results_view | 4 | U | 0.9231 |
| vmess | G0 | L-P | youtube.com::video_playback | 5 | C | 0.9500 |
| vmess | G1 | PP | bing.com::search_results_view | 0 | U | 0.6250 |
| vmess | G1 | PP | developer.mozilla.org::document_view | 1 | C | 0.6792 |
| vmess | G1 | PP | github.com::repository_view | 2 | C | 0.9231 |
| vmess | G1 | PP | wikipedia.org::article_view | 3 | U | 0.6061 |
| vmess | G1 | PP | youtube.com::search_results_view | 4 | C | 0.8837 |
| vmess | G1 | PP | youtube.com::video_playback | 5 | C | 0.9500 |
| vmess | G1 | RR | bing.com::search_results_view | 0 | U | 0.8718 |
| vmess | G1 | RR | developer.mozilla.org::document_view | 1 | C | 0.8444 |
| vmess | G1 | RR | github.com::repository_view | 2 | C | 1.0000 |
| vmess | G1 | RR | wikipedia.org::article_view | 3 | U | 0.8000 |
| vmess | G1 | RR | youtube.com::search_results_view | 4 | C | 0.9524 |
| vmess | G1 | RR | youtube.com::video_playback | 5 | C | 0.9744 |
| vmess | G1 | RP | bing.com::search_results_view | 0 | U | 0.8000 |
| vmess | G1 | RP | developer.mozilla.org::document_view | 1 | C | 0.7111 |
| vmess | G1 | RP | github.com::repository_view | 2 | C | 0.9744 |
| vmess | G1 | RP | wikipedia.org::article_view | 3 | U | 0.6500 |
| vmess | G1 | RP | youtube.com::search_results_view | 4 | C | 0.9000 |
| vmess | G1 | RP | youtube.com::video_playback | 5 | C | 0.9756 |
| vmess | G1 | PR | bing.com::search_results_view | 0 | U | 0.0000 |
| vmess | G1 | PR | developer.mozilla.org::document_view | 1 | C | 0.5797 |
| vmess | G1 | PR | github.com::repository_view | 2 | C | 0.9091 |
| vmess | G1 | PR | wikipedia.org::article_view | 3 | U | 0.0000 |
| vmess | G1 | PR | youtube.com::search_results_view | 4 | C | 0.8696 |
| vmess | G1 | PR | youtube.com::video_playback | 5 | C | 0.9500 |
| vmess | G1 | Pavg | bing.com::search_results_view | 0 | U | 0.0000 |
| vmess | G1 | Pavg | developer.mozilla.org::document_view | 1 | C | 0.5882 |
| vmess | G1 | Pavg | github.com::repository_view | 2 | C | 0.9302 |
| vmess | G1 | Pavg | wikipedia.org::article_view | 3 | U | 0.1818 |
| vmess | G1 | Pavg | youtube.com::search_results_view | 4 | C | 0.8511 |
| vmess | G1 | Pavg | youtube.com::video_playback | 5 | C | 0.9500 |
| vmess | G1 | RPavg | bing.com::search_results_view | 0 | U | 0.8235 |
| vmess | G1 | RPavg | developer.mozilla.org::document_view | 1 | C | 0.6809 |
| vmess | G1 | RPavg | github.com::repository_view | 2 | C | 1.0000 |
| vmess | G1 | RPavg | wikipedia.org::article_view | 3 | U | 0.5946 |
| vmess | G1 | RPavg | youtube.com::search_results_view | 4 | C | 0.9302 |
| vmess | G1 | RPavg | youtube.com::video_playback | 5 | C | 0.9744 |
| vmess | G1 | RG | bing.com::search_results_view | 0 | U | 0.7097 |
| vmess | G1 | RG | developer.mozilla.org::document_view | 1 | C | 0.7907 |
| vmess | G1 | RG | github.com::repository_view | 2 | C | 1.0000 |
| vmess | G1 | RG | wikipedia.org::article_view | 3 | U | 0.7556 |
| vmess | G1 | RG | youtube.com::search_results_view | 4 | C | 0.9268 |
| vmess | G1 | RG | youtube.com::video_playback | 5 | C | 0.9500 |
| vmess | G1 | G-FULL-LR | bing.com::search_results_view | 0 | U | 0.6111 |
| vmess | G1 | G-FULL-LR | developer.mozilla.org::document_view | 1 | C | 0.7347 |
| vmess | G1 | G-FULL-LR | github.com::repository_view | 2 | C | 0.9048 |
| vmess | G1 | G-FULL-LR | wikipedia.org::article_view | 3 | U | 0.5294 |
| vmess | G1 | G-FULL-LR | youtube.com::search_results_view | 4 | C | 0.8718 |
| vmess | G1 | G-FULL-LR | youtube.com::video_playback | 5 | C | 0.9500 |
| vmess | G1 | S | bing.com::search_results_view | 0 | U | 0.8421 |
| vmess | G1 | S | developer.mozilla.org::document_view | 1 | C | 0.8889 |
| vmess | G1 | S | github.com::repository_view | 2 | C | 0.9756 |
| vmess | G1 | S | wikipedia.org::article_view | 3 | U | 0.8571 |
| vmess | G1 | S | youtube.com::search_results_view | 4 | C | 0.9524 |
| vmess | G1 | S | youtube.com::video_playback | 5 | C | 0.9744 |
| vmess | G1 | L-P | bing.com::search_results_view | 0 | U | 0.8718 |
| vmess | G1 | L-P | developer.mozilla.org::document_view | 1 | C | 0.8444 |
| vmess | G1 | L-P | github.com::repository_view | 2 | C | 0.9756 |
| vmess | G1 | L-P | wikipedia.org::article_view | 3 | U | 0.8889 |
| vmess | G1 | L-P | youtube.com::search_results_view | 4 | C | 0.9500 |
| vmess | G1 | L-P | youtube.com::video_playback | 5 | C | 0.9744 |
| vmess | G2 | PP | bing.com::search_results_view | 0 | C | 0.7500 |
| vmess | G2 | PP | developer.mozilla.org::document_view | 1 | U | 0.5946 |
| vmess | G2 | PP | github.com::repository_view | 2 | C | 0.9500 |
| vmess | G2 | PP | wikipedia.org::article_view | 3 | C | 0.7200 |
| vmess | G2 | PP | youtube.com::search_results_view | 4 | C | 0.7451 |
| vmess | G2 | PP | youtube.com::video_playback | 5 | U | 0.5333 |
| vmess | G2 | RR | bing.com::search_results_view | 0 | C | 0.7429 |
| vmess | G2 | RR | developer.mozilla.org::document_view | 1 | U | 0.5263 |
| vmess | G2 | RR | github.com::repository_view | 2 | C | 0.9524 |
| vmess | G2 | RR | wikipedia.org::article_view | 3 | C | 0.6222 |
| vmess | G2 | RR | youtube.com::search_results_view | 4 | C | 0.9048 |
| vmess | G2 | RR | youtube.com::video_playback | 5 | U | 0.9474 |
| vmess | G2 | RP | bing.com::search_results_view | 0 | C | 0.7778 |
| vmess | G2 | RP | developer.mozilla.org::document_view | 1 | U | 0.6111 |
| vmess | G2 | RP | github.com::repository_view | 2 | C | 0.9500 |
| vmess | G2 | RP | wikipedia.org::article_view | 3 | C | 0.7347 |
| vmess | G2 | RP | youtube.com::search_results_view | 4 | C | 0.8947 |
| vmess | G2 | RP | youtube.com::video_playback | 5 | U | 0.9268 |
| vmess | G2 | PR | bing.com::search_results_view | 0 | C | 0.7895 |
| vmess | G2 | PR | developer.mozilla.org::document_view | 1 | U | 0.0000 |
| vmess | G2 | PR | github.com::repository_view | 2 | C | 0.9302 |
| vmess | G2 | PR | wikipedia.org::article_view | 3 | C | 0.6667 |
| vmess | G2 | PR | youtube.com::search_results_view | 4 | C | 0.6786 |
| vmess | G2 | PR | youtube.com::video_playback | 5 | U | 0.1739 |
| vmess | G2 | Pavg | bing.com::search_results_view | 0 | C | 0.7778 |
| vmess | G2 | Pavg | developer.mozilla.org::document_view | 1 | U | 0.4138 |
| vmess | G2 | Pavg | github.com::repository_view | 2 | C | 0.9524 |
| vmess | G2 | Pavg | wikipedia.org::article_view | 3 | C | 0.7037 |
| vmess | G2 | Pavg | youtube.com::search_results_view | 4 | C | 0.6786 |
| vmess | G2 | Pavg | youtube.com::video_playback | 5 | U | 0.2609 |
| vmess | G2 | RPavg | bing.com::search_results_view | 0 | C | 0.7429 |
| vmess | G2 | RPavg | developer.mozilla.org::document_view | 1 | U | 0.5455 |
| vmess | G2 | RPavg | github.com::repository_view | 2 | C | 0.9524 |
| vmess | G2 | RPavg | wikipedia.org::article_view | 3 | C | 0.7200 |
| vmess | G2 | RPavg | youtube.com::search_results_view | 4 | C | 0.9000 |
| vmess | G2 | RPavg | youtube.com::video_playback | 5 | U | 0.9500 |
| vmess | G2 | RG | bing.com::search_results_view | 0 | C | 0.7179 |
| vmess | G2 | RG | developer.mozilla.org::document_view | 1 | U | 0.7805 |
| vmess | G2 | RG | github.com::repository_view | 2 | C | 0.9500 |
| vmess | G2 | RG | wikipedia.org::article_view | 3 | C | 0.7317 |
| vmess | G2 | RG | youtube.com::search_results_view | 4 | C | 0.8718 |
| vmess | G2 | RG | youtube.com::video_playback | 5 | U | 0.9000 |
| vmess | G2 | G-FULL-LR | bing.com::search_results_view | 0 | C | 0.6875 |
| vmess | G2 | G-FULL-LR | developer.mozilla.org::document_view | 1 | U | 0.4000 |
| vmess | G2 | G-FULL-LR | github.com::repository_view | 2 | C | 0.9744 |
| vmess | G2 | G-FULL-LR | wikipedia.org::article_view | 3 | C | 0.6122 |
| vmess | G2 | G-FULL-LR | youtube.com::search_results_view | 4 | C | 0.6923 |
| vmess | G2 | G-FULL-LR | youtube.com::video_playback | 5 | U | 0.3636 |
| vmess | G2 | S | bing.com::search_results_view | 0 | C | 0.8421 |
| vmess | G2 | S | developer.mozilla.org::document_view | 1 | U | 0.5625 |
| vmess | G2 | S | github.com::repository_view | 2 | C | 0.9756 |
| vmess | G2 | S | wikipedia.org::article_view | 3 | C | 0.7347 |
| vmess | G2 | S | youtube.com::search_results_view | 4 | C | 0.9756 |
| vmess | G2 | S | youtube.com::video_playback | 5 | U | 0.9744 |
| vmess | G2 | L-P | bing.com::search_results_view | 0 | C | 0.8947 |
| vmess | G2 | L-P | developer.mozilla.org::document_view | 1 | U | 0.5882 |
| vmess | G2 | L-P | github.com::repository_view | 2 | C | 0.9500 |
| vmess | G2 | L-P | wikipedia.org::article_view | 3 | C | 0.7917 |
| vmess | G2 | L-P | youtube.com::search_results_view | 4 | C | 0.9756 |
| vmess | G2 | L-P | youtube.com::video_playback | 5 | U | 0.9744 |
