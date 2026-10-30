# PQ2完整实验报告

## 状态与范围

60角色完整内部评价；四TCP部署、480访问、30全局内容、23566对共同有效连接。分类单位为访问；不是外部盲测。源内先导只验工程、权限和预算；下表为全模型和全预测封存后的H-post正式评价。

## 表示与训练

Z167-ALL=H107+原无条件Q60；Z167-POS=H107+正支撑Q60。零质量已在H96首箱，全零正支撑使用预登记0占位。两个表示各S/RawPre/P/G四臂；120个最终P/G映射只读复用，167维尺度/CORAL与LR新拟合。small为CORAL槽10%，总CE质量1/30；每类质量1/6。t仅用固定源内内容query选择，small共享同表示S的选择。CUDA float64、原W上L2、bias不惩罚，原梯度门1e-5、目标/梯度重放门1e-10。

## 总体结果

| arm                   |   F1_all |     F1_U |     F1_C |   accuracy |       CE |    Brier |
|:----------------------|---------:|---------:|---------:|-----------:|---------:|---------:|
| Z167-ALL-S            | 0.874833 | 0.855152 | 0.884673 |   0.876389 | 0.433992 | 0.191963 |
| Z167-ALL-RawPre-small | 0.879711 | 0.861532 | 0.888800 |   0.880556 | 0.430869 | 0.188947 |
| Z167-ALL-P-small      | 0.872152 | 0.850800 | 0.882828 |   0.872917 | 0.433615 | 0.190180 |
| Z167-ALL-G-small      | 0.871703 | 0.848448 | 0.883331 |   0.873611 | 0.463125 | 0.194066 |
| Z167-POS-S            | 0.864226 | 0.841563 | 0.875558 |   0.865972 | 0.422030 | 0.204817 |
| Z167-POS-RawPre-small | 0.872989 | 0.854099 | 0.882434 |   0.874306 | 0.405952 | 0.196937 |
| Z167-POS-P-small      | 0.872037 | 0.852386 | 0.881862 |   0.872917 | 0.406073 | 0.193825 |
| Z167-POS-G-small      | 0.868214 | 0.838343 | 0.883150 |   0.870833 | 0.414581 | 0.201204 |
| H96-P-small           | 0.817674 | 0.796931 | 0.828046 |   0.819444 | 0.640659 | 0.284811 |
| H107-S                | 0.846512 | 0.813473 | 0.863031 |   0.849306 | 0.492347 | 0.229201 |
| Q131-P-small          | 0.850755 | 0.841571 | 0.855346 |   0.852083 | 0.577511 | 0.240536 |

![F1_U](figures/f1-u.png)

## 四项主比较

|   CI98_75_high |   CI98_75_low | candidate        |   delta_F1_U | positive_increment   | reference             |
|---------------:|--------------:|:-----------------|-------------:|:---------------------|:----------------------|
|       0.086578 |      0.022939 | Z167-POS-P-small |     0.055454 | True                 | H96-P-small           |
|       0.030711 |     -0.007767 | Z167-POS-P-small |     0.010822 | False                | Z167-POS-S            |
|       0.018111 |     -0.022180 | Z167-POS-P-small |    -0.001713 | False                | Z167-POS-RawPre-small |
|       0.036938 |     -0.007449 | Z167-POS-P-small |     0.014042 | False                | Z167-POS-G-small      |

30全局内容按六类分层共享bootstrap 10000次；四项Bonferroni 98.75%区间，条件于固定模型。旧PQ1区间不改。

## 表示解释性比较

|   CI95_high |   CI95_low | candidate        | confirmatory   |   delta_F1_U | reference        |
|------------:|-----------:|:-----------------|:---------------|-------------:|:-----------------|
|    0.015304 |  -0.011975 | Z167-POS-P-small | False          |     0.001586 | Z167-ALL-P-small |
|   -0.000455 |  -0.026461 | Z167-POS-S       | False          |    -0.013588 | Z167-ALL-S       |
|    0.051751 |   0.006809 | Z167-POS-S       | False          |     0.028091 | H107-S           |
|    0.042093 |  -0.021643 | Z167-POS-P-small | False          |     0.010814 | Q131-P-small     |

95%区间仅探索性；交互见scores/exploratory.json。不能从最好分项事后更换主候选。

## 分部署

| target      | arm                   |     F1_U |     F1_C |   F1_all |       CE |    Brier |
|:------------|:----------------------|---------:|---------:|---------:|---------:|---------:|
| shadowsocks | H107-S                | 0.671818 | 0.823773 | 0.773122 | 0.655926 | 0.323986 |
| shadowsocks | H96-P-small           | 0.716522 | 0.789403 | 0.765109 | 0.788722 | 0.342862 |
| shadowsocks | Q131-P-small          | 0.729866 | 0.806827 | 0.781173 | 0.847572 | 0.319115 |
| shadowsocks | Z167-ALL-G-small      | 0.751658 | 0.850164 | 0.817329 | 0.758270 | 0.270932 |
| shadowsocks | Z167-ALL-P-small      | 0.777875 | 0.841631 | 0.820379 | 0.604861 | 0.252523 |
| shadowsocks | Z167-ALL-RawPre-small | 0.797703 | 0.857021 | 0.837248 | 0.630672 | 0.254327 |
| shadowsocks | Z167-ALL-S            | 0.781025 | 0.843765 | 0.822852 | 0.633505 | 0.264658 |
| shadowsocks | Z167-POS-G-small      | 0.709377 | 0.831377 | 0.790710 | 0.563868 | 0.291875 |
| shadowsocks | Z167-POS-P-small      | 0.791767 | 0.846427 | 0.828207 | 0.485222 | 0.258005 |
| shadowsocks | Z167-POS-RawPre-small | 0.798695 | 0.855659 | 0.836671 | 0.500813 | 0.256231 |
| shadowsocks | Z167-POS-S            | 0.747764 | 0.832171 | 0.804035 | 0.556140 | 0.286555 |
| trojan      | H107-S                | 0.919153 | 0.928135 | 0.925141 | 0.235560 | 0.121064 |
| trojan      | H96-P-small           | 0.875343 | 0.878304 | 0.877317 | 0.394921 | 0.214494 |
| trojan      | Q131-P-small          | 0.910165 | 0.897412 | 0.901663 | 0.404808 | 0.158262 |
| trojan      | Z167-ALL-G-small      | 0.935223 | 0.928575 | 0.930791 | 0.208000 | 0.104171 |
| trojan      | Z167-ALL-P-small      | 0.930706 | 0.930743 | 0.930731 | 0.232985 | 0.108272 |
| trojan      | Z167-ALL-RawPre-small | 0.921711 | 0.922440 | 0.922197 | 0.223467 | 0.115072 |
| trojan      | Z167-ALL-S            | 0.925948 | 0.920353 | 0.922218 | 0.225188 | 0.113915 |
| trojan      | Z167-POS-G-small      | 0.934998 | 0.932588 | 0.933391 | 0.217884 | 0.105439 |
| trojan      | Z167-POS-P-small      | 0.931601 | 0.930065 | 0.930577 | 0.239170 | 0.108881 |
| trojan      | Z167-POS-RawPre-small | 0.923926 | 0.921055 | 0.922012 | 0.240205 | 0.122665 |
| trojan      | Z167-POS-S            | 0.926873 | 0.915135 | 0.919048 | 0.239495 | 0.120683 |
| vless       | H107-S                | 0.829491 | 0.835993 | 0.833826 | 0.580302 | 0.248180 |
| vless       | H96-P-small           | 0.814506 | 0.816473 | 0.815818 | 0.626141 | 0.286122 |
| vless       | Q131-P-small          | 0.837959 | 0.839911 | 0.839260 | 0.567085 | 0.274204 |
| vless       | Z167-ALL-G-small      | 0.826989 | 0.844664 | 0.838772 | 0.557263 | 0.243881 |
| vless       | Z167-ALL-P-small      | 0.831260 | 0.854914 | 0.847029 | 0.562642 | 0.235982 |
| vless       | Z167-ALL-RawPre-small | 0.855382 | 0.872606 | 0.866865 | 0.522884 | 0.219983 |
| vless       | Z167-ALL-S            | 0.843767 | 0.865520 | 0.858269 | 0.534257 | 0.226977 |
| vless       | Z167-POS-G-small      | 0.825535 | 0.853733 | 0.844334 | 0.530028 | 0.242292 |
| vless       | Z167-POS-P-small      | 0.829258 | 0.852046 | 0.844450 | 0.542535 | 0.236044 |
| vless       | Z167-POS-RawPre-small | 0.841216 | 0.855150 | 0.850505 | 0.515542 | 0.231732 |
| vless       | Z167-POS-S            | 0.835817 | 0.857309 | 0.850145 | 0.528120 | 0.237098 |
| vmess       | H107-S                | 0.833428 | 0.864224 | 0.853959 | 0.497599 | 0.223573 |
| vmess       | H96-P-small           | 0.781354 | 0.828004 | 0.812454 | 0.752855 | 0.295766 |
| vmess       | Q131-P-small          | 0.888297 | 0.877236 | 0.880923 | 0.490579 | 0.210563 |
| vmess       | Z167-ALL-G-small      | 0.879922 | 0.909920 | 0.899921 | 0.328965 | 0.157281 |
| vmess       | Z167-ALL-P-small      | 0.863358 | 0.904023 | 0.890468 | 0.333972 | 0.163944 |
| vmess       | Z167-ALL-RawPre-small | 0.871334 | 0.903134 | 0.892534 | 0.346452 | 0.166407 |
| vmess       | Z167-ALL-S            | 0.869866 | 0.909054 | 0.895992 | 0.343016 | 0.162300 |
| vmess       | Z167-POS-G-small      | 0.883464 | 0.914903 | 0.904423 | 0.346544 | 0.165210 |
| vmess       | Z167-POS-P-small      | 0.856916 | 0.898910 | 0.884912 | 0.357365 | 0.172371 |
| vmess       | Z167-POS-RawPre-small | 0.852558 | 0.897871 | 0.882766 | 0.367247 | 0.177120 |
| vmess       | Z167-POS-S            | 0.855799 | 0.897616 | 0.883677 | 0.364364 | 0.174934 |

## 分业务U

| label                                |   H107-S |   H96-P-small |   Q131-P-small |   Z167-ALL-G-small |   Z167-ALL-P-small |   Z167-ALL-RawPre-small |   Z167-ALL-S |   Z167-POS-G-small |   Z167-POS-P-small |   Z167-POS-RawPre-small |   Z167-POS-S |
|:-------------------------------------|---------:|--------------:|---------------:|-------------------:|-------------------:|------------------------:|-------------:|-------------------:|-------------------:|------------------------:|-------------:|
| bing.com::search_results_view        | 0.862640 |      0.808373 |       0.851908 |           0.865904 |           0.852391 |                0.854525 |     0.851956 |           0.867637 |           0.844133 |                0.866509 |     0.853689 |
| developer.mozilla.org::document_view | 0.698196 |      0.606028 |       0.858553 |           0.824911 |           0.786509 |                0.782533 |     0.785590 |           0.758407 |           0.768709 |                0.718776 |     0.722271 |
| github.com::repository_view          | 0.881873 |      0.898089 |       0.948018 |           0.940558 |           0.919932 |                0.933751 |     0.927705 |           0.946961 |           0.919932 |                0.935173 |     0.927705 |
| wikipedia.org::article_view          | 0.755840 |      0.752301 |       0.821947 |           0.798014 |           0.832160 |                0.836058 |     0.832160 |           0.796601 |           0.853112 |                0.821155 |     0.821155 |
| youtube.com::search_results_view     | 0.872855 |      0.847215 |       0.806831 |           0.866108 |           0.876355 |                0.916271 |     0.910178 |           0.880775 |           0.890975 |                0.922723 |     0.894354 |
| youtube.com::video_playback          | 0.809431 |      0.869583 |       0.762172 |           0.795192 |           0.837452 |                0.846057 |     0.823319 |           0.779679 |           0.837452 |                0.860256 |     0.830205 |

## U/C概率质量

| arm                   | subset   |       CE |    Brier |   error_confidence |   max_CE |
|:----------------------|:---------|---------:|---------:|-------------------:|---------:|
| H107-S                | C        | 0.381073 | 0.169190 |           0.701202 | 6.894487 |
| H107-S                | U        | 0.714896 | 0.349222 |           0.719792 | 5.784150 |
| H96-P-small           | C        | 0.530316 | 0.235578 |           0.710839 | 7.945255 |
| H96-P-small           | U        | 0.861347 | 0.383276 |           0.714168 | 7.692388 |
| Q131-P-small          | C        | 0.421688 | 0.196133 |           0.710615 | 6.057588 |
| Q131-P-small          | U        | 0.889156 | 0.329340 |           0.744442 | 9.559287 |
| Z167-ALL-G-small      | C        | 0.292600 | 0.139164 |           0.723630 | 5.101919 |
| Z167-ALL-G-small      | U        | 0.804174 | 0.303872 |           0.698782 | 9.042063 |
| Z167-ALL-P-small      | C        | 0.300142 | 0.140223 |           0.691585 | 5.481219 |
| Z167-ALL-P-small      | U        | 0.700561 | 0.290096 |           0.708823 | 8.095496 |
| Z167-ALL-RawPre-small | C        | 0.294643 | 0.141027 |           0.731876 | 5.365204 |
| Z167-ALL-RawPre-small | U        | 0.703321 | 0.284788 |           0.687383 | 7.966918 |
| Z167-ALL-S            | C        | 0.297224 | 0.140489 |           0.709252 | 5.570693 |
| Z167-ALL-S            | U        | 0.707526 | 0.294909 |           0.710449 | 7.757062 |
| Z167-POS-G-small      | C        | 0.308237 | 0.148922 |           0.747839 | 4.895442 |
| Z167-POS-G-small      | U        | 0.627268 | 0.305768 |           0.694126 | 5.501228 |
| Z167-POS-P-small      | C        | 0.313019 | 0.146579 |           0.709376 | 5.672682 |
| Z167-POS-P-small      | U        | 0.592182 | 0.288317 |           0.702502 | 5.651993 |
| Z167-POS-RawPre-small | C        | 0.310579 | 0.150092 |           0.737809 | 5.336087 |
| Z167-POS-RawPre-small | U        | 0.596697 | 0.290626 |           0.727760 | 5.342655 |
| Z167-POS-S            | C        | 0.316365 | 0.152428 |           0.714895 | 5.541340 |
| Z167-POS-S            | U        | 0.633359 | 0.309596 |           0.712100 | 5.753805 |

## 已知零阈值病例（全部保留）

| role_id                      | arm                   | visit_id                                                         | content_id                                           |   F |   zero_U_down_fraction |   Fpos_U_down |   ALL_U_down_P50 |   POS_U_down_P50 | correct   |   prediction |   true_probability |        CE |
|:-----------------------------|:----------------------|:-----------------------------------------------------------------|:-----------------------------------------------------|----:|-----------------------:|--------------:|-----------------:|-----------------:|:----------|-------------:|-------------------:|----------:|
| main/f0/shadowsocks/G1/outer | Z167-ALL-S            | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | True      |            0 |           0.982938 |  0.017210 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-S            | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.987860 |  0.012214 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-S            | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            5 |           0.000000 | 29.674912 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-S            | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | True      |            0 |           0.910552 |  0.093705 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-RawPre-small | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | True      |            0 |           0.999857 |  0.000143 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-RawPre-small | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.989890 |  0.010162 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-RawPre-small | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            5 |           0.000000 | 36.704759 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-RawPre-small | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | True      |            0 |           0.935869 |  0.066280 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-P-small      | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | True      |            0 |           0.999853 |  0.000147 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-P-small      | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.993641 |  0.006379 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-P-small      | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            5 |           0.000000 | 32.744067 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-P-small      | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | True      |            0 |           0.936310 |  0.065809 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-G-small      | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | True      |            0 |           0.986732 |  0.013357 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-G-small      | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.994987 |  0.005026 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-G-small      | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            5 |           0.000000 | 41.955006 |
| main/f0/shadowsocks/G1/outer | Z167-ALL-G-small      | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | True      |            0 |           0.938646 |  0.063317 |
| main/f0/shadowsocks/G1/outer | Z167-POS-S            | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | True      |            0 |           0.924768 |  0.078212 |
| main/f0/shadowsocks/G1/outer | Z167-POS-S            | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.896546 |  0.109206 |
| main/f0/shadowsocks/G1/outer | Z167-POS-S            | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            2 |           0.000971 |  6.937344 |
| main/f0/shadowsocks/G1/outer | Z167-POS-S            | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | True      |            0 |           0.816457 |  0.202781 |
| main/f0/shadowsocks/G1/outer | Z167-POS-RawPre-small | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | True      |            0 |           0.999766 |  0.000234 |
| main/f0/shadowsocks/G1/outer | Z167-POS-RawPre-small | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.953827 |  0.047273 |
| main/f0/shadowsocks/G1/outer | Z167-POS-RawPre-small | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            3 |           0.001311 |  6.637015 |
| main/f0/shadowsocks/G1/outer | Z167-POS-RawPre-small | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | True      |            0 |           0.849098 |  0.163581 |
| main/f0/shadowsocks/G1/outer | Z167-POS-P-small      | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | True      |            0 |           0.999604 |  0.000396 |
| main/f0/shadowsocks/G1/outer | Z167-POS-P-small      | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.977918 |  0.022330 |
| main/f0/shadowsocks/G1/outer | Z167-POS-P-small      | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            3 |           0.011146 |  4.496694 |
| main/f0/shadowsocks/G1/outer | Z167-POS-P-small      | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | True      |            0 |           0.848458 |  0.164334 |
| main/f0/shadowsocks/G1/outer | Z167-POS-G-small      | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | True      |            0 |           0.944324 |  0.057286 |
| main/f0/shadowsocks/G1/outer | Z167-POS-G-small      | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.979817 |  0.020389 |
| main/f0/shadowsocks/G1/outer | Z167-POS-G-small      | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            1 |           0.001425 |  6.553914 |
| main/f0/shadowsocks/G1/outer | Z167-POS-G-small      | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | True      |            0 |           0.871828 |  0.137163 |
| main/f0/shadowsocks/G1/outer | H96-P-small           | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | True      |            0 |           0.999985 |  0.000015 |
| main/f0/shadowsocks/G1/outer | H96-P-small           | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.952924 |  0.048220 |
| main/f0/shadowsocks/G1/outer | H96-P-small           | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            4 |           0.000003 | 12.582890 |
| main/f0/shadowsocks/G1/outer | H96-P-small           | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | False     |            5 |           0.107197 |  2.233084 |
| main/f0/shadowsocks/G1/outer | H107-S                | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | True      |            0 |           0.920846 |  0.082462 |
| main/f0/shadowsocks/G1/outer | H107-S                | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.806743 |  0.214750 |
| main/f0/shadowsocks/G1/outer | H107-S                | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            2 |           0.041180 |  3.189798 |
| main/f0/shadowsocks/G1/outer | H107-S                | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | True      |            0 |           0.618760 |  0.480037 |
| main/f0/shadowsocks/G1/outer | Q131-P-small          | 436df2469235aba45a540fded4ac4e638c540d31bad7d4620b024877e50e5809 | https://www.bing.com/search?q=sourdough+bread+recipe |  43 |               0.162791 |            36 |         8.863050 |         8.891512 | False     |            5 |           0.045095 |  3.098992 |
| main/f0/shadowsocks/G1/outer | Q131-P-small          | 204b44ddc311a93a35fcb4d2b14c8cf30dfae8cd79035e1b06d36d4ced361a6c | https://www.bing.com/search?q=sourdough+bread+recipe |  41 |               0.121951 |            36 |         8.883779 |         8.988696 | True      |            0 |           0.912178 |  0.091920 |
| main/f0/shadowsocks/G1/outer | Q131-P-small          | 082bee2ac5a75f42fee979ebaab3b4c9c8946ae5f2029a1271d7f547f7569cc2 | https://www.bing.com/search?q=sourdough+bread+recipe |  58 |               0.637931 |            21 |         0.000000 |         8.799360 | False     |            5 |           0.000000 | 42.080345 |
| main/f0/shadowsocks/G1/outer | Q131-P-small          | 1aba3446f09baeb74671c29998fe4585695169de0dc4942aaf384b042a746475 | https://www.bing.com/search?q=sourdough+bread+recipe |  48 |               0.104167 |            43 |         8.799209 |         8.891374 | True      |            0 |           0.982877 |  0.017271 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-S            | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | True      |            0 |           0.635967 |  0.452608 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-S            | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | True      |            0 |           0.999112 |  0.000889 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-S            | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | False     |            5 |           0.000000 | 21.257341 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-S            | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | True      |            0 |           0.813726 |  0.206132 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-RawPre-small | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | True      |            0 |           0.754261 |  0.282016 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-RawPre-small | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | True      |            0 |           0.999487 |  0.000513 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-RawPre-small | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | False     |            5 |           0.000000 | 27.628219 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-RawPre-small | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | True      |            0 |           0.874864 |  0.133687 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-P-small      | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | True      |            0 |           0.829891 |  0.186461 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-P-small      | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | True      |            0 |           0.999641 |  0.000359 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-P-small      | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | False     |            1 |           0.000000 | 27.642850 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-P-small      | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | True      |            0 |           0.887040 |  0.119865 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-G-small      | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | True      |            0 |           0.935586 |  0.066583 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-G-small      | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | True      |            0 |           0.995615 |  0.004394 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-G-small      | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | False     |            5 |           0.000000 | 47.293349 |
| main/f3/shadowsocks/G1/outer | Z167-ALL-G-small      | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | True      |            0 |           0.797615 |  0.226129 |
| main/f3/shadowsocks/G1/outer | Z167-POS-S            | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | False     |            5 |           0.354680 |  1.036539 |
| main/f3/shadowsocks/G1/outer | Z167-POS-S            | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | True      |            0 |           0.995169 |  0.004843 |
| main/f3/shadowsocks/G1/outer | Z167-POS-S            | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | True      |            0 |           0.506957 |  0.679330 |
| main/f3/shadowsocks/G1/outer | Z167-POS-S            | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | True      |            0 |           0.642240 |  0.442793 |
| main/f3/shadowsocks/G1/outer | Z167-POS-RawPre-small | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | True      |            0 |           0.524749 |  0.644834 |
| main/f3/shadowsocks/G1/outer | Z167-POS-RawPre-small | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | True      |            0 |           0.998413 |  0.001588 |
| main/f3/shadowsocks/G1/outer | Z167-POS-RawPre-small | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | True      |            0 |           0.526987 |  0.640580 |
| main/f3/shadowsocks/G1/outer | Z167-POS-RawPre-small | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | True      |            0 |           0.759929 |  0.274531 |
| main/f3/shadowsocks/G1/outer | Z167-POS-P-small      | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | True      |            0 |           0.621851 |  0.475055 |
| main/f3/shadowsocks/G1/outer | Z167-POS-P-small      | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | True      |            0 |           0.998476 |  0.001525 |
| main/f3/shadowsocks/G1/outer | Z167-POS-P-small      | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | False     |            4 |           0.337955 |  1.084844 |
| main/f3/shadowsocks/G1/outer | Z167-POS-P-small      | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | True      |            0 |           0.777127 |  0.252152 |
| main/f3/shadowsocks/G1/outer | Z167-POS-G-small      | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | True      |            0 |           0.816015 |  0.203322 |
| main/f3/shadowsocks/G1/outer | Z167-POS-G-small      | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | True      |            0 |           0.983338 |  0.016802 |
| main/f3/shadowsocks/G1/outer | Z167-POS-G-small      | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | True      |            0 |           0.502976 |  0.687213 |
| main/f3/shadowsocks/G1/outer | Z167-POS-G-small      | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | True      |            0 |           0.714141 |  0.336675 |
| main/f3/shadowsocks/G1/outer | H96-P-small           | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | False     |            2 |           0.117393 |  2.142226 |
| main/f3/shadowsocks/G1/outer | H96-P-small           | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | True      |            0 |           0.999999 |  0.000001 |
| main/f3/shadowsocks/G1/outer | H96-P-small           | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | False     |            4 |           0.208476 |  1.567933 |
| main/f3/shadowsocks/G1/outer | H96-P-small           | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | False     |            1 |           0.430107 |  0.843722 |
| main/f3/shadowsocks/G1/outer | H107-S                | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | True      |            0 |           0.421160 |  0.864742 |
| main/f3/shadowsocks/G1/outer | H107-S                | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | True      |            0 |           0.999995 |  0.000005 |
| main/f3/shadowsocks/G1/outer | H107-S                | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | False     |            4 |           0.323195 |  1.129499 |
| main/f3/shadowsocks/G1/outer | H107-S                | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | True      |            0 |           0.738105 |  0.303669 |
| main/f3/shadowsocks/G1/outer | Q131-P-small          | 3ffa971ae329d03d77c89a9387c62895569f7aeb04c06dfc699905b26c20e4fc | https://www.bing.com/search?q=solar+system+facts     |  48 |               0.104167 |            43 |         8.858084 |         8.900685 | True      |            0 |           0.991153 |  0.008886 |
| main/f3/shadowsocks/G1/outer | Q131-P-small          | 4e3483842bf73be82bb947f0c66a58988e75c51ac3d04e054c14fcac56b85ec8 | https://www.bing.com/search?q=solar+system+facts     |  44 |               0.090909 |            40 |         9.061840 |         9.074177 | False     |            5 |           0.396300 |  0.925584 |
| main/f3/shadowsocks/G1/outer | Q131-P-small          | fa0cbb817bdff2a6e1e6a70d84e58bdebc44cb28e8b36048510e85452009591d | https://www.bing.com/search?q=solar+system+facts     |  54 |               0.537037 |            25 |         0.000000 |         8.993179 | False     |            5 |           0.000000 | 45.015989 |
| main/f3/shadowsocks/G1/outer | Q131-P-small          | 2d9f55c9ad1adfeb559db4adad0ce01a66be62479f3150c7f18f3c60289e6e8c | https://www.bing.com/search?q=solar+system+facts     |  46 |               0.152174 |            39 |         8.953640 |         9.084777 | True      |            0 |           0.782353 |  0.245450 |

## C实践代价

```json
{
  "deployment_C_cost": {
    "shadowsocks": -0.057024527714163664,
    "trojan": -0.05176167721283705,
    "vless": -0.03557239992696256,
    "vmess": -0.07090634074202358
  },
  "overall_C_F1_cost": -0.053816236398996714,
  "passed": true
}
```

门为总体1个百分点、单部署2个百分点；点估计实践筛查不是非劣效证明。

## 共同真值恢复与计算量

见[共同真值LOCO报告](common-truth-loco-report.md)。1920个C-only LOCO Ridge，不将原P/G不同目标MSE混称共同真值。新LR为960个内层选择+480个最终模型，另记20个工程重放拟合；先导兼容端点计入总数。源内梯度/恢复不要求先赢，完整业务由上表裁决。

## 结论边界

正支撑排除的是固定正分布下零质量跨阈值导致分位数归零，不排除支撑集合改变、小支撑、Max及标准化外推。保留H107不保证保留旧决策边界。必要可行统计不是合法TCP会话生成，条件中心不是经概率覆盖验证的核。P/G控制对应精细程度和目标离散性，不是纯flow身份的信息量。历史H已反复分析，区间不含重训练变异；观测依赖离线关联共同连接和browser窗口，不等于无索引在线、异批次或未知协议验证。所有异常、负向和不确定结果保留，不按本轮H重新调参。
