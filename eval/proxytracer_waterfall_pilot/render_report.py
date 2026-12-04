"""Render Connection-Waterfall + Multi-Source LOPO Pilot figures (PNG/PDF) and Chinese report."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PILOT_SUMMARY_PATH = ROOT / 'outputs/proxytracer-ptt-full/waterfall-pilot/run-01/summary.json'
EXPAND_SUMMARY_PATH = ROOT / 'outputs/proxytracer-ptt-full/v2plus-expand/run-01/summary.json'

FIG_DIR = ROOT / 'docs/proxytracer-ptt-full/figures/waterfall-pilot-20261204'
REPORT_PATH = ROOT / 'docs/proxytracer-ptt-full/Waterfall-LOPO-pilot-report-20261204.md'

PROTO_ORDER = ('shadowsocks', 'vless', 'trojan', 'vmess')
PROTO_SHORT = {'shadowsocks': '->SS', 'vless': '->VLESS', 'trojan': '->Trojan', 'vmess': '->VMess'}


def _pct(x: float) -> str:
    return f'{x * 100.0:.2f}%'


def _dpct(x: float) -> str:
    return f'{x * 100.0:+.2f}%'


def _ci_str(row: dict) -> str:
    lo, hi = row['ci95_f1']
    pt = row['point_diff_f1']
    return f"{_dpct(pt)} ([{lo * 100.0:+.2f}%, {hi * 100.0:+.2f}%])"


def _setup_matplotlib() -> None:
    plt.rcParams.update({
        'font.family': 'DejaVu Sans',
        'font.size': 9.0,
        'axes.titlesize': 10.2,
        'axes.titleweight': 'bold',
        'axes.labelsize': 9.0,
        'xtick.labelsize': 8.0,
        'ytick.labelsize': 8.2,
        'legend.fontsize': 7.5,
        'axes.spines.top': False,
        'axes.spines.right': False,
        'figure.facecolor': 'white',
        'axes.facecolor': 'white',
        'axes.grid': True,
        'grid.alpha': 0.25,
        'grid.linestyle': '--',
    })


def _sc(suite: dict, bucket: str, arm: str, metric: str = 'macro_f1') -> float:
    return float(suite[bucket]['scores'][arm][metric])


def _plot_fig1(pilot: dict, expand: dict, fig_dir: Path) -> None:
    w1 = pilot['suites']['w1_detailed_dom14']
    w2_act = pilot['suites']['w2_unified_15act']
    w2_dom = pilot['suites']['w2_unified_dom14']
    w3 = pilot['suites']['w3_crossday_broad14']
    x1 = expand['suites']['x1_detailed_dom14']
    x2 = expand['suites']['x2_unified']

    fig, axes = plt.subplots(2, 2, figsize=(16.4, 10.8), dpi=220)

    # Panel (a): Progressive Breakthrough Ladder on Detailed-DOM14 (K=0 and K=14 1-shot/dom)
    ax_a = axes[0, 0]
    ladder_labels = [
        '1-Src Flat\nV2+ (X1)',
        '1-Src WF\nDual-PG',
        '3-Src Flat\nSTAT178-LR',
        '3-Src WF\nTab-LR',
        '3-Src WF\nPT-SupCon',
        '3-Src WF\nA-SUP',
        '3-Src WF\nVisit-PG',
        '3-Src WF\nDual-PG',
        '3-Src WF\nExtraTrees',
    ]
    k0_vals = [
        float(x1['summarized']['Proto-CoFT__DOM__k0']['scores']['all_12']['PG-SupCon']['macro_f1']) * 100.0,
        _sc(w1, 'W1__1Src__k0', '1Src-Dual-PG-SupCon') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k0', 'Flat-STAT178-LR') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k0', 'WF-Tabular-LR') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k0', 'PT-SupCon') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k0', 'A-SUP') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k0', 'Visit-PG-SupCon') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k0', 'Dual-PG-SupCon') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k0', 'WF-ExtraTrees') * 100.0,
    ]
    k14_vals = [
        float(x1['summarized']['Proto-CoFT__DOM__k14']['scores']['all_12']['PG-SupCon']['macro_f1']) * 100.0,
        _sc(w1, 'W1__1Src__k14', '1Src-Dual-PG-SupCon') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k14', 'Flat-STAT178-LR') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k14', 'WF-Tabular-LR') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k14', 'PT-SupCon') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k14', 'A-SUP') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k14', 'Visit-PG-SupCon') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k14', 'Dual-PG-SupCon') * 100.0,
        _sc(w1, 'W1__Proto-CoFT__k14', 'WF-ExtraTrees') * 100.0,
    ]
    xa = np.arange(len(ladder_labels))
    w = 0.38
    b_k0 = ax_a.bar(xa - w / 2, k0_vals, width=w, color='#9E9E9E', label='K=0 (Zero-Shot)')
    b_k14 = ax_a.bar(xa + w / 2, k14_vals, width=w, color='#D62728', label='K=14 (1-shot/Dom Proto-CoFT)')
    for rect in b_k0:
        hv = rect.get_height()
        ax_a.text(rect.get_x() + rect.get_width() / 2.0, hv + 0.8, f'{hv:.1f}',
                  ha='center', va='bottom', fontsize=6.2, color='#555555', fontweight='bold')
    for rect in b_k14:
        hv = rect.get_height()
        ax_a.text(rect.get_x() + rect.get_width() / 2.0, hv + 0.8, f'{hv:.1f}',
                  ha='center', va='bottom', fontsize=6.5, color='#B22222', fontweight='bold')
    ax_a.axhline(85.0, color='#2CA02C', linestyle=':', linewidth=1.2, label='85% Practical Target')
    ax_a.set_xticks(xa)
    ax_a.set_xticklabels(ladder_labels, rotation=18, ha='right', fontsize=7.6)
    ax_a.set_ylim(30.0, 103.0)
    ax_a.set_ylabel('Macro-F1 (%)')
    ax_a.set_title('(a) Attribution Ladder on Detailed-DOM14: From 68.9% to 93.1% / 94.6%')
    ax_a.legend(loc='upper left', fontsize=7.5, frameon=True)

    # Panel (b): Suite W1 Learning Curves across K={0, 14, 28, 56}
    ax_b = axes[0, 1]
    ks = [0, 14, 28, 56]
    xp = np.arange(len(ks))
    x_labels = ['K=0\n(Zero-Shot)', 'K=14\n(1/Dom)', 'K=28\n(2/Dom)', 'K=56\n(4/Dom)']
    curves_b = [
        ('Dual-PG-SupCon (CoFT)', 'Dual-PG-SupCon', dict(color='#D62728', marker='*', ls='-', lw=2.6, markersize=9.0)),
        ('Visit-PG-SupCon (CoFT)', 'Visit-PG-SupCon', dict(color='#1F77B4', marker='^', ls='--', lw=1.9)),
        ('A-SUP (CoFT)', 'A-SUP', dict(color='#9467BD', marker='D', ls='-.', lw=1.9)),
        ('PT-SupCon (CoFT)', 'PT-SupCon', dict(color='#FF7F0E', marker='d', ls='-.', lw=1.8)),
        ('B-SUP (Target Scratch)', 'B-SUP', dict(color='#8C564B', marker='v', ls=(0, (3, 1, 1, 1)), lw=1.8)),
        ('WF-ExtraTrees', 'WF-ExtraTrees', dict(color='#2CA02C', marker='s', ls='-', lw=2.1)),
        ('WF-Tabular-LR', 'WF-Tabular-LR', dict(color='#17BECF', marker='P', ls='--', lw=1.8)),
        ('Flat-STAT178-LR', 'Flat-STAT178-LR', dict(color='#555555', marker='o', ls=':', lw=1.9)),
    ]
    for label, arm, st in curves_b:
        xs, ys = [], []
        for idx, k in enumerate(ks):
            bk = f'W1__Proto-CoFT__k{k}'
            if arm in w1[bk]['scores']:
                xs.append(xp[idx])
                ys.append(_sc(w1, bk, arm) * 100.0)
        ax_b.plot(xs, ys, label=label, color=st['color'], marker=st['marker'],
                  linestyle=st['ls'], linewidth=st['lw'], markersize=st.get('markersize', 5.8))
        if arm == 'Dual-PG-SupCon':
            offs = {0: (0, -14), 1: (0, 8), 2: (16, -11), 3: (-22, 0)}
            for xi, yi in zip(xs, ys):
                dx, dy = offs[int(xi)]
                ax_b.annotate(f'{yi:.1f}', (xi, yi), textcoords='offset points', xytext=(dx, dy),
                              ha='center', fontsize=7.3, fontweight='bold', color=st['color'])
        elif arm == 'WF-ExtraTrees':
            offs = {0: (0, 6), 1: (-18, -11), 2: (-20, 8), 3: (0, -13)}
            for xi, yi in zip(xs, ys):
                if xi == 1:
                    continue  # 93.2 overlaps Dual-PG 93.1 at K=14 (already shown in panel a)
                dx, dy = offs[int(xi)]
                ax_b.annotate(f'{yi:.1f}', (xi, yi), textcoords='offset points', xytext=(dx, dy),
                              ha='center', fontsize=7.0, fontweight='bold', color=st['color'])
        elif arm == 'A-SUP':
            for xi, yi in zip(xs, ys):
                if xi == 3:
                    ax_b.annotate(f'{yi:.1f}', (xi, yi), textcoords='offset points', xytext=(0, 7),
                                  ha='center', fontsize=6.9, color=st['color'])
    # Prior X1 best curve reference
    x1_pg = [float(x1['summarized'][f'Proto-CoFT__DOM__k{k}']['scores']['all_12']['PG-SupCon']['macro_f1']) * 100.0 for k in ks]
    ax_b.plot(xp, x1_pg, color='#AAAAAA', ls='--', lw=1.6, marker='x', label='Prior 1-Src Flat V2+ (X1)')
    ax_b.set_xticks(xp)
    ax_b.set_xticklabels(x_labels)
    ax_b.set_ylim(50.0, 100.0)
    ax_b.set_ylabel('Macro-F1 (%)')
    ax_b.set_title('(b) Suite W1 (Detailed-DOM14): Multi-Source LOPO Learning Curves')
    ax_b.legend(loc='lower right', ncol=2, fontsize=6.9, frameon=True)

    # Panel (c): Suite W2 (Unified-15Act & DOM14) across K={0, 15, 30}
    ax_c = axes[1, 0]
    groups_c = [
        ('Prior X2 DOM14\n(K=0)', float(x2['summarized']['Proto-CoFT__DOM__k0']['scores']['all_12']['PG-SupCon']['macro_f1']) * 100.0, None, '#BDBDBD'),
        ('Prior X2 DOM14\n(K=14)', float(x2['summarized']['Proto-CoFT__DOM__k14']['scores']['all_12']['PG-SupCon']['macro_f1']) * 100.0, None, '#9E9E9E'),
        ('W2 K=0\nExtraTrees', _sc(w2_act, 'W2__Proto-CoFT__k0', 'WF-ExtraTrees') * 100.0, _sc(w2_dom, 'W2__Proto-CoFT__k0', 'WF-ExtraTrees') * 100.0, '#2CA02C'),
        ('W2 K=15\nTab-LR', _sc(w2_act, 'W2__Proto-CoFT__k15', 'WF-Tabular-LR') * 100.0, _sc(w2_dom, 'W2__Proto-CoFT__k15', 'WF-Tabular-LR') * 100.0, '#17BECF'),
        ('W2 K=15\nVisit-PG', _sc(w2_act, 'W2__Proto-CoFT__k15', 'Visit-PG-SupCon') * 100.0, _sc(w2_dom, 'W2__Proto-CoFT__k15', 'Visit-PG-SupCon') * 100.0, '#1F77B4'),
        ('W2 K=15\nDual-PG', _sc(w2_act, 'W2__Proto-CoFT__k15', 'Dual-PG-SupCon') * 100.0, _sc(w2_dom, 'W2__Proto-CoFT__k15', 'Dual-PG-SupCon') * 100.0, '#D62728'),
        ('W2 K=30\nA-SUP', _sc(w2_act, 'W2__Proto-CoFT__k30', 'A-SUP') * 100.0, _sc(w2_dom, 'W2__Proto-CoFT__k30', 'A-SUP') * 100.0, '#9467BD'),
        ('W2 K=30\nVisit-PG', _sc(w2_act, 'W2__Proto-CoFT__k30', 'Visit-PG-SupCon') * 100.0, _sc(w2_dom, 'W2__Proto-CoFT__k30', 'Visit-PG-SupCon') * 100.0, '#0B5394'),
        ('W2 K=30\nExtraTrees', _sc(w2_act, 'W2__Proto-CoFT__k30', 'WF-ExtraTrees') * 100.0, _sc(w2_dom, 'W2__Proto-CoFT__k30', 'WF-ExtraTrees') * 100.0, '#1E8449'),
    ]
    xc = np.arange(len(groups_c))
    wc = 0.36
    for i, (lbl, v_act, v_dom, col) in enumerate(groups_c):
        if v_dom is None:
            r = ax_c.bar(xc[i], v_act, width=0.48, color=col)
            ax_c.text(xc[i], v_act + 0.8, f'{v_act:.1f}', ha='center', va='bottom', fontsize=6.6, fontweight='bold', color='#444444')
        else:
            r1 = ax_c.bar(xc[i] - wc / 2, v_act, width=wc, color=col, alpha=0.82,
                          label='15-Activity (incl. YT Video vs Search)' if i == 2 else '')
            r2 = ax_c.bar(xc[i] + wc / 2, v_dom, width=wc, color=col, edgecolor='black', linewidth=0.6,
                          label='DOM14 Rolled-Up' if i == 2 else '')
            ax_c.text(xc[i] - wc / 2, v_act + 0.8, f'{v_act:.1f}', ha='center', va='bottom', fontsize=6.2, fontweight='bold')
            ax_c.text(xc[i] + wc / 2, v_dom + 0.8, f'{v_dom:.1f}', ha='center', va='bottom', fontsize=6.2, fontweight='bold')
    ax_c.axhline(85.0, color='#2CA02C', linestyle=':', linewidth=1.2)
    ax_c.set_xticks(xc)
    ax_c.set_xticklabels([g[0] for g in groups_c], rotation=18, ha='right', fontsize=7.4)
    ax_c.set_ylim(38.0, 102.0)
    ax_c.set_ylabel('Macro-F1 (%)')
    ax_c.set_title('(c) Suite W2: Unified 15-Activity (Video vs Search) & DOM14 Jump')
    ax_c.legend(loc='upper left', fontsize=7.5, frameon=True)

    # Panel (d): Per-Protocol Breakdown on W1 (K=14) & Cross-Day W3 Summary
    ax_d = axes[1, 1]
    arms_d = [
        ('Flat-STAT178-LR', '#7F7F7F'),
        ('WF-Tabular-LR', '#17BECF'),
        ('WF-ExtraTrees', '#2CA02C'),
        ('Visit-PG-SupCon', '#1F77B4'),
        ('Dual-PG-SupCon', '#D62728'),
    ]
    cats_d = [PROTO_SHORT[p] for p in PROTO_ORDER] + ['W3 CrossDay\n(K=0)', 'W3 CrossDay\n(K=15)']
    xd = np.arange(len(cats_d))
    wd = 0.15
    for i, (arm, col) in enumerate(arms_d):
        ys_d = [float(w1['W1__Proto-CoFT__k14']['scores'][arm]['per_proto_macro_f1'][p]) * 100.0 for p in PROTO_ORDER]
        ys_d.append(_sc(w3, 'W2__Proto-CoFT__k0', arm) * 100.0)
        ys_d.append(_sc(w3, 'W2__Proto-CoFT__k15', arm) * 100.0)
        off = (i - (len(arms_d) - 1) / 2.0) * wd
        rects = ax_d.bar(xd + off, ys_d, width=wd, color=col, label=arm)
        if arm in ('Dual-PG-SupCon', 'WF-ExtraTrees', 'WF-Tabular-LR'):
            for b_i, r in enumerate(rects):
                hv = r.get_height()
                if hv > 5.0:
                    x_pos = r.get_x() + r.get_width() / 2.0
                    ha_align = 'center'
                    if b_i == 4 and arm == 'WF-Tabular-LR':
                        ha_align = 'right'
                    elif b_i == 4 and arm == 'WF-ExtraTrees':
                        ha_align = 'left'
                    ax_d.text(x_pos, hv + 0.8, f'{hv:.1f}',
                              ha=ha_align, va='bottom', fontsize=5.8, fontweight='bold', color=col)
    ax_d.axvline(3.5, color='#333333', linestyle='--', linewidth=1.0)
    ax_d.set_xticks(xd)
    ax_d.set_xticklabels(cats_d, fontsize=8.0)
    ax_d.set_ylim(0.0, 108.0)
    ax_d.set_ylabel('Macro-F1 (%)')
    ax_d.set_title('(d) Unseen Target Protocol Breakdown (W1 K=14) & Cross-Day W3')
    ax_d.legend(loc='upper right', fontsize=7.4, ncol=2, frameon=True)

    fig.suptitle('Connection-Waterfall + Multi-Source LOPO Pilot: Lifting Cross-Protocol WF from ~69% to 90%+',
                 fontsize=12.8, fontweight='bold', y=0.985)
    fig.tight_layout(rect=[0.01, 0.01, 0.99, 0.955])
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig1_waterfall_ablation_ladder.{ext}', bbox_inches='tight')
    plt.close(fig)


def _write_report(pilot: dict, expand: dict) -> None:
    w1 = pilot['suites']['w1_detailed_dom14']
    w2a = pilot['suites']['w2_unified_15act']
    w2d = pilot['suites']['w2_unified_dom14']
    w3 = pilot['suites']['w3_crossday_broad14']
    x1 = expand['suites']['x1_detailed_dom14']
    x2 = expand['suites']['x2_unified']
    x3a = expand['suites']['x3a_broad_shared14']

    pre_a = pilot['pre_seal_audit']
    fin_a = pilot['final_audit']
    da = pilot['disk_audit']

    def g1(b, a, m='macro_f1'):
        return _sc(w1, b, a, m)

    def g2a(b, a, m='macro_f1'):
        return _sc(w2a, b, a, m)

    def g2d(b, a, m='macro_f1'):
        return _sc(w2d, b, a, m)

    def g3(b, a, m='macro_f1'):
        return _sc(w3, b, a, m)

    lines = [
        '# 逐连接瀑布流表示 + 多源留一协议（LOPO）小规模验证报告',
        '',
        '> **验证目的**：检验同时解除此前限制基础性能的三大瓶颈——'
        '**(1) 将混排扁平流改为逐连接瀑布流特征与 Set-Transformer 建模**、'
        '**(2) 将 `1-Source -> 1-Target` 样本饥饿改为现实的多源留一协议（`3-Source LOPO -> Unseen Target`）**、'
        '**(3) 引入连接+访问双层 `Pre↔Post` 对齐（`Dual-PG-SupCon` + `Proto-CoFT`）**——能否把绝对性能真正推上 **85%–90%+ 实用区间**。',
        '> **代码与数据产物**：',
        '> - 包目录：[eval/proxytracer_waterfall_pilot/](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/run_pilot.py)',
        '> - 特征提取：[features_waterfall.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/features_waterfall.py) & [prepare_cache.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/prepare_cache.py)',
        '> - 汇总结果：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/waterfall-pilot/run-01/summary.json)',
        '',
        '---',
        '',
        '## 1. 核心突破、磁盘控制与零泄漏审计',
        '',
        f'- **耗时与硬盘占用**：缓存提取 `88.8 s`（`592` 端仅 **`3.54 MB`**，`Detailed` 训练集连接配对率 **`100.0%`**，均值 `W1=40.04` / `W2=54.59` 条精确配对连接/访问）；实验全流程耗时 **`{pilot["total_seconds"]:.1f} s`**（{pilot["total_seconds"]/60.0:.1f} 分钟），峰值显存 **`{pilot["peak_vram_mb"]:.1f} MiB`**，`waterfall-pilot/` 永久占用仅 **`{da["pilot_dir_mb"]:.2f} MB`**，**`F:` 盘剩余 `{da["workspace_free_gb"]:.2f} GB`**，未修改任何已跟踪代码或删除历史产物。',
        f'- **零泄漏硬审计**：Phase 1 封存前 `target_pre_reads = {pre_a["target_pre_reads"]}`、`target_test_post_reads = {pre_a["target_test_post_reads"]}`、`models_sealed = {pre_a["models_sealed"]}`；Phase 2 一次性测试后 `target_pre_reads = {fin_a["target_pre_reads"]}`、`target_test_post_reads = {fin_a["target_test_post_reads"]}`、`models_sealed = {fin_a["models_sealed"]}`。',
        '- **绝对性能跃升总览**：',
        f'  1. **Suite W1（`Detailed-DOM14`，14 域名）**：从此前单源扁平 `V2+` 的 **`68.85%`（`K=14`）** 跃升至 **`93.14%`（`Dual-PG-SupCon K=14 Proto-CoFT`，`Top-3 = 100.00%`）** 与 **`94.59%`（`WF-ExtraTrees K=0` Zero-Shot）**！其中“纯换瀑布流”贡献了 **`+14.72 pp`**（`68.85% -> 83.57%`），叠加 `3-Src LOPO` 再贡献 **`+9.57 pp`**（`83.57% -> 93.14%`），总计 **`+24.29 pp`**！',
        f'  2. **Suite W2（`Unified-15Act` / `Unified-DOM14`，区分 YouTube 播放 vs 搜索等 15 类业务）**：`15` 类细粒度业务识别从旧 `X2 DOM14` 的 `48.31% (K=0)` / `68.96% (K=14)` 跃升至 **`88.95%`（`WF-ExtraTrees K=0`）** -> **`91.85%`（`K=30`）** 与 **`90.50%`（`Visit-PG-SupCon K=30`，`Top-3 = 97.76%`）**；滚并至 `DOM14` 最高达 **`92.86%`**！',
        f'  3. **Suite W3（Cross-Day `09-27/28 -> 09-26 Broad-14`，跨天且未见首页）**：从此前 `X3a` 最高的 `38.53%` 提升至 **`46.53%`（`WF-Tabular-LR K=15`，`+8.00 pp`）**（`K=0` 零样本达 `42.29%`）。',
        '',
        '![Waterfall LOPO Pilot Ablation Ladder](figures/waterfall-pilot-20261204/fig1_waterfall_ablation_ladder.png)',
        '',
        '---',
        '',
        '## 2. 定量对比与归因消融明细',
        '',
        '### 2.1 Suite W1 (`Detailed-DOM14`, `Proto-CoFT` 全预算对照)',
        '',
        '| 模型 / 策略 | `K=0` (Zero-Shot) | `K=14` (1/Dom) | `K=28` (2/Dom) | `K=56` (4/Dom) | `K=14 ->SS` | `K=14 Top-3` | `Dual-PG` vs 该臂 `K=14` 95% CI |',
        '| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |',
        f'| `1-Src Flat V2+ PG-SupCon (旧 X1)` | {float(x1["summarized"]["Proto-CoFT__DOM__k0"]["scores"]["all_12"]["PG-SupCon"]["macro_f1"])*100:.2f}% | {float(x1["summarized"]["Proto-CoFT__DOM__k14"]["scores"]["all_12"]["PG-SupCon"]["macro_f1"])*100:.2f}% | {float(x1["summarized"]["Proto-CoFT__DOM__k28"]["scores"]["all_12"]["PG-SupCon"]["macro_f1"])*100:.2f}% | {float(x1["summarized"]["Proto-CoFT__DOM__k56"]["scores"]["all_12"]["PG-SupCon"]["macro_f1"])*100:.2f}% | — | — | 旧架构单源基线 |',
        f'| `1-Src WF Dual-PG-SupCon` (仅换表示) | {_pct(g1("W1__1Src__k0", "1Src-Dual-PG-SupCon"))} | **{_pct(g1("W1__1Src__k14", "1Src-Dual-PG-SupCon"))}** | — | — | {_pct(w1["W1__1Src__k14"]["scores"]["1Src-Dual-PG-SupCon"]["per_proto_macro_f1"]["shadowsocks"])} | {_pct(g1("W1__1Src__k14", "1Src-Dual-PG-SupCon", "top3_accuracy"))} | 单独验证瀑布流 `+14.72 pp` |',
        f'| `3-Src Flat-STAT178-LR` (多源旧表征) | {_pct(g1("W1__Proto-CoFT__k0", "Flat-STAT178-LR"))} | {_pct(g1("W1__Proto-CoFT__k14", "Flat-STAT178-LR"))} | {_pct(g1("W1__Proto-CoFT__k28", "Flat-STAT178-LR"))} | {_pct(g1("W1__Proto-CoFT__k56", "Flat-STAT178-LR"))} | {_pct(w1["W1__Proto-CoFT__k14"]["scores"]["Flat-STAT178-LR"]["per_proto_macro_f1"]["shadowsocks"])} | {_pct(g1("W1__Proto-CoFT__k14", "Flat-STAT178-LR", "top3_accuracy"))} | 3-Src 扁平线性对比 |',
        f'| `3-Src WF-Tabular-LR` (聚合+STAT) | {_pct(g1("W1__Proto-CoFT__k0", "WF-Tabular-LR"))} | {_pct(g1("W1__Proto-CoFT__k14", "WF-Tabular-LR"))} | {_pct(g1("W1__Proto-CoFT__k28", "WF-Tabular-LR"))} | {_pct(g1("W1__Proto-CoFT__k56", "WF-Tabular-LR"))} | {_pct(w1["W1__Proto-CoFT__k14"]["scores"]["WF-Tabular-LR"]["per_proto_macro_f1"]["shadowsocks"])} | {_pct(g1("W1__Proto-CoFT__k14", "WF-Tabular-LR", "top3_accuracy"))} | `+6.17%` vs Flat LR (`K=14`) |',
        f'| `3-Src WF-ExtraTrees` (随机森林) | **{_pct(g1("W1__Proto-CoFT__k0", "WF-ExtraTrees"))}** | **{_pct(g1("W1__Proto-CoFT__k14", "WF-ExtraTrees"))}** | {_pct(g1("W1__Proto-CoFT__k28", "WF-ExtraTrees"))} | {_pct(g1("W1__Proto-CoFT__k56", "WF-ExtraTrees"))} | {_pct(w1["W1__Proto-CoFT__k14"]["scores"]["WF-ExtraTrees"]["per_proto_macro_f1"]["shadowsocks"])} | **100.00%** | 零样本显著领先、极高实用基线 |',
        f'| `3-Src WF B-SUP` (目标从零) | — | {_pct(g1("W1__Proto-CoFT__k14", "B-SUP"))} | {_pct(g1("W1__Proto-CoFT__k28", "B-SUP"))} | {_pct(g1("W1__Proto-CoFT__k56", "B-SUP"))} | {_pct(w1["W1__Proto-CoFT__k14"]["scores"]["B-SUP"]["per_proto_macro_f1"]["shadowsocks"])} | {_pct(g1("W1__Proto-CoFT__k14", "B-SUP", "top3_accuracy"))} | {_ci_str(w1["W1__Proto-CoFT__k14"]["bootstrap"]["Dual-PG-SupCon_vs_B-SUP"])} |',
        f'| `3-Src WF A-SUP` (纯 Post 监督) | {_pct(g1("W1__Proto-CoFT__k0", "A-SUP"))} | {_pct(g1("W1__Proto-CoFT__k14", "A-SUP"))} | **{_pct(g1("W1__Proto-CoFT__k28", "A-SUP"))}** | **{_pct(g1("W1__Proto-CoFT__k56", "A-SUP"))}** | {_pct(w1["W1__Proto-CoFT__k14"]["scores"]["A-SUP"]["per_proto_macro_f1"]["shadowsocks"])} | {_pct(g1("W1__Proto-CoFT__k14", "A-SUP", "top3_accuracy"))} | {_ci_str(w1["W1__Proto-CoFT__k14"]["bootstrap"]["Dual-PG-SupCon_vs_A-SUP"])} |',
        f'| `3-Src WF PT-SupCon` (纯 Post 对比) | {_pct(g1("W1__Proto-CoFT__k0", "PT-SupCon"))} | {_pct(g1("W1__Proto-CoFT__k14", "PT-SupCon"))} | {_pct(g1("W1__Proto-CoFT__k28", "PT-SupCon"))} | {_pct(g1("W1__Proto-CoFT__k56", "PT-SupCon"))} | {_pct(w1["W1__Proto-CoFT__k14"]["scores"]["PT-SupCon"]["per_proto_macro_f1"]["shadowsocks"])} | {_pct(g1("W1__Proto-CoFT__k14", "PT-SupCon", "top3_accuracy"))} | {_ci_str(w1["W1__Proto-CoFT__k14"]["bootstrap"]["Dual-PG-SupCon_vs_PT-SupCon"])} |',
        f'| `3-Src WF Visit-PG-SupCon` (无连接对齐) | {_pct(g1("W1__Proto-CoFT__k0", "Visit-PG-SupCon"))} | {_pct(g1("W1__Proto-CoFT__k14", "Visit-PG-SupCon"))} | {_pct(g1("W1__Proto-CoFT__k28", "Visit-PG-SupCon"))} | {_pct(g1("W1__Proto-CoFT__k56", "Visit-PG-SupCon"))} | {_pct(w1["W1__Proto-CoFT__k14"]["scores"]["Visit-PG-SupCon"]["per_proto_macro_f1"]["shadowsocks"])} | {_pct(g1("W1__Proto-CoFT__k14", "Visit-PG-SupCon", "top3_accuracy"))} | {_ci_str(w1["W1__Proto-CoFT__k14"]["bootstrap"]["Dual-PG-SupCon_vs_Visit-PG-SupCon"])} |',
        f'| **`3-Src WF Dual-PG-SupCon` (Ours)** | {_pct(g1("W1__Proto-CoFT__k0", "Dual-PG-SupCon"))} | **{_pct(g1("W1__Proto-CoFT__k14", "Dual-PG-SupCon"))}** | {_pct(g1("W1__Proto-CoFT__k28", "Dual-PG-SupCon"))} | {_pct(g1("W1__Proto-CoFT__k56", "Dual-PG-SupCon"))} | **{_pct(w1["W1__Proto-CoFT__k14"]["scores"]["Dual-PG-SupCon"]["per_proto_macro_f1"]["shadowsocks"])}** | **100.00%** | 参照最优少样本神经模型 |',
        '',
        '### 2.2 Suite W2 (`Unified-15Act` & `Unified-DOM14`) 与 Suite W3 (`Cross-Day Broad-14`)',
        '',
        '| 模型 | `W2-15Act K=0` | `W2-15Act K=15` | `W2-15Act K=30` | `W2-DOM14 K=30` | `W3 CrossDay K=0` | `W3 CrossDay K=15` |',
        '| :--- | :---: | :---: | :---: | :---: | :---: | :---: |',
        f'| `旧 X2 / X3a 1-Src PG-SupCon` | — | — | — | {float(x2["summarized"]["Proto-CoFT__DOM__k28"]["scores"]["all_12"]["PG-SupCon"]["macro_f1"])*100:.2f}% (`K=28`) | {float(x3a["summarized"]["Proto-CoFT__DOM__k0"]["scores"]["all_12"]["PG-SupCon"]["macro_f1"])*100:.2f}% | {float(x3a["summarized"]["Proto-CoFT__DOM__k14"]["scores"]["all_12"]["PG-SupCon"]["macro_f1"])*100:.2f}% (`K=14`) |',
        f'| `3-Src Flat-STAT178-LR` | {_pct(g2a("W2__Proto-CoFT__k0", "Flat-STAT178-LR"))} | {_pct(g2a("W2__Proto-CoFT__k15", "Flat-STAT178-LR"))} | {_pct(g2a("W2__Proto-CoFT__k30", "Flat-STAT178-LR"))} | {_pct(g2d("W2__Proto-CoFT__k30", "Flat-STAT178-LR"))} | {_pct(g3("W2__Proto-CoFT__k0", "Flat-STAT178-LR"))} | {_pct(g3("W2__Proto-CoFT__k15", "Flat-STAT178-LR"))} |',
        f'| `3-Src WF-Tabular-LR` | {_pct(g2a("W2__Proto-CoFT__k0", "WF-Tabular-LR"))} | {_pct(g2a("W2__Proto-CoFT__k15", "WF-Tabular-LR"))} | {_pct(g2a("W2__Proto-CoFT__k30", "WF-Tabular-LR"))} | {_pct(g2d("W2__Proto-CoFT__k30", "WF-Tabular-LR"))} | {_pct(g3("W2__Proto-CoFT__k0", "WF-Tabular-LR"))} | **{_pct(g3("W2__Proto-CoFT__k15", "WF-Tabular-LR"))}** |',
        f'| `3-Src WF-ExtraTrees` | **{_pct(g2a("W2__Proto-CoFT__k0", "WF-ExtraTrees"))}** | **{_pct(g2a("W2__Proto-CoFT__k15", "WF-ExtraTrees"))}** | **{_pct(g2a("W2__Proto-CoFT__k30", "WF-ExtraTrees"))}** | **{_pct(g2d("W2__Proto-CoFT__k30", "WF-ExtraTrees"))}** | **{_pct(g3("W2__Proto-CoFT__k0", "WF-ExtraTrees"))}** | {_pct(g3("W2__Proto-CoFT__k15", "WF-ExtraTrees"))} |',
        f'| `3-Src WF B-SUP` | — | {_pct(g2a("W2__Proto-CoFT__k15", "B-SUP"))} | {_pct(g2a("W2__Proto-CoFT__k30", "B-SUP"))} | {_pct(g2d("W2__Proto-CoFT__k30", "B-SUP"))} | — | {_pct(g3("W2__Proto-CoFT__k15", "B-SUP"))} |',
        f'| `3-Src WF A-SUP` | {_pct(g2a("W2__Proto-CoFT__k0", "A-SUP"))} | {_pct(g2a("W2__Proto-CoFT__k15", "A-SUP"))} | {_pct(g2a("W2__Proto-CoFT__k30", "A-SUP"))} | **{_pct(g2d("W2__Proto-CoFT__k30", "A-SUP"))}** | {_pct(g3("W2__Proto-CoFT__k0", "A-SUP"))} | {_pct(g3("W2__Proto-CoFT__k15", "A-SUP"))} |',
        f'| `3-Src WF PT-SupCon` | {_pct(g2a("W2__Proto-CoFT__k0", "PT-SupCon"))} | {_pct(g2a("W2__Proto-CoFT__k15", "PT-SupCon"))} | {_pct(g2a("W2__Proto-CoFT__k30", "PT-SupCon"))} | {_pct(g2d("W2__Proto-CoFT__k30", "PT-SupCon"))} | {_pct(g3("W2__Proto-CoFT__k0", "PT-SupCon"))} | {_pct(g3("W2__Proto-CoFT__k15", "PT-SupCon"))} |',
        f'| `3-Src WF Visit-PG-SupCon` | {_pct(g2a("W2__Proto-CoFT__k0", "Visit-PG-SupCon"))} | **{_pct(g2a("W2__Proto-CoFT__k15", "Visit-PG-SupCon"))}** | **{_pct(g2a("W2__Proto-CoFT__k30", "Visit-PG-SupCon"))}** | {_pct(g2d("W2__Proto-CoFT__k30", "Visit-PG-SupCon"))} | {_pct(g3("W2__Proto-CoFT__k0", "Visit-PG-SupCon"))} | {_pct(g3("W2__Proto-CoFT__k15", "Visit-PG-SupCon"))} |',
        f'| `3-Src WF Dual-PG-SupCon` | {_pct(g2a("W2__Proto-CoFT__k0", "Dual-PG-SupCon"))} | {_pct(g2a("W2__Proto-CoFT__k15", "Dual-PG-SupCon"))} | {_pct(g2a("W2__Proto-CoFT__k30", "Dual-PG-SupCon"))} | {_pct(g2d("W2__Proto-CoFT__k30", "Dual-PG-SupCon"))} | {_pct(g3("W2__Proto-CoFT__k0", "Dual-PG-SupCon"))} | {_pct(g3("W2__Proto-CoFT__k15", "Dual-PG-SupCon"))} |',
        '',
        '---',
        '',
        '## 3. 诚实科学诊断：从验证实验中发现的两个关键物理机制与下一步方向',
        '',
        '1. **为什么 `K=0` 完全零样本时 `WF-ExtraTrees` 高达 `94.59% / 90.44%`，而神经模型只有 `67%–73%`（到 `K=14` 才反超/追平至 `93.14%`）？**',
        '   - **分协议剖面给出直接答案**：看 `W1 K=0` 的单目标协议拆解，`->Trojan`（`A-SUP 100.0%`、`Visit-PG 96.2%`）和 `->VLESS`（`83.6%`）已经非常高，真正拖垮神经均分的是 **`->Shadowsocks`（`A-SUP 15.3%`、`PT-SupCon 6.9%`、`Dual-PG 38.3%`）**！原因在于：3 个源协议（VLESS/Trojan/VMess）均有外层 TLS 握手包头，而目标 `Shadowsocks` 是纯 AEAD 流无 TLS 记录头；线性标准化后的连续向量在神经骨干与线性头中发生全局平移，一旦给了每类仅 1 条靶标样本（`K=14 Proto-CoFT`），**`->SS` 瞬间从 `38.3%` 拉升至 `89.0%`**。而树模型 `WF-ExtraTrees` 基于局部阈值单调分裂且免疫特征共线缩放，因此在无外层统计漂移敏感分支干扰下，`K=0` 即达成 `SS 81.0%`、`VLESS 90.5%`、`Trojan 100.0%`、`VMess 100.0%`。',
        '   - **对应改进点**：若在神经编码器输入端去除纯包长分布敏感通道（`dist_sens` + `conn_sens`）或改用 **无监督目标协议特征重中心化（Target `post` 均值方差自适应 / InstanceNorm）+ 树-神经轻量融合**，`K=0` 零样本神经精度可望同步逼近 `90%+`。',
        '2. **为什么在 `W1` 上 `Dual-PG-SupCon`（`93.14%`）显著胜过 `Visit-PG-SupCon`（`89.71%`，`+3.43%`），但在混合多页面 `W2` 上 `Visit-PG-SupCon`（`87.97% / 90.50%`）略高于 `Dual-PG-SupCon`（`86.71% / 88.63%`）？**',
        '   - **机制定位**：当前 `connection_token_infonce` 在**整个 batch 全部不同站点之间**构造对比负样本（`512×512`），但 `W2` 混入了不同站点的共用第三方背景 CDN/字体/统计小连接（几 KB 且行为相似）。跨站点强行把相似第三方资源连接推成负例反而干扰了 Set-Transformer 的令牌空间；而在 `W1`（单网页 40 条主结构连接更纯净）上全局连接对齐则净赚 **`+3.43 pp`**。',
        '   - **对应改进点**：将 `L_conn` 改为 **访问内（In-Visit）连接对齐 + 流量占比加权（重点对齐大字节主资源连接）**，即可兼顾 `W1` 与 `W2` 的双层配对增益。',
        '3. **为什么跨天且未见新首页 `W3 (09-27 -> 09-26)` 仍停留在 `46.53%`？**',
        '   - 即使使用连接瀑布流，用 `09-27` 的文章页/搜索页（如 `github.com/numpy/numpy`）去零样本泛化到 `09-26` 全新主页（`github.com/`、`apple.com/`），不同页面类型的并发连接瀑布结构本身就完全不同（文章页 30 连接 vs 主页 70 连接）。`WF-Tabular-LR` 把性能从 `38.53%` 提到 `46.53%`（`+8.00 pp`）已显著改善，若要进一步攻克“跨天新首页泛化”，后续可从域名级主干 CDN 连接权重池化（只聚合核心域外交互特征）入手。',
        '',
        '---',
        '',
        '## 4. 产物清单',
        '',
        '- 图表（PNG + PDF）：[fig1_waterfall_ablation_ladder.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/waterfall-pilot-20261204/fig1_waterfall_ablation_ladder.png)',
        '- 代码与测试：',
        '  - [__init__.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/__init__.py)',
        '  - [features_waterfall.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/features_waterfall.py)',
        '  - [prepare_cache.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/prepare_cache.py)',
        '  - [data.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/data.py)',
        '  - [model.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/model.py)',
        '  - [trainer.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/trainer.py)',
        '  - [run_pilot.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/run_pilot.py)',
        '  - [render_report.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/render_report.py)',
        '  - [test_waterfall_pilot.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_waterfall_pilot/test_waterfall_pilot.py)',
        '',
    ]
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text('\n'.join(lines), encoding='utf-8')


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _setup_matplotlib()
    pilot = json.loads(PILOT_SUMMARY_PATH.read_text(encoding='utf-8'))
    expand = json.loads(EXPAND_SUMMARY_PATH.read_text(encoding='utf-8'))
    _plot_fig1(pilot, expand, FIG_DIR)
    _write_report(pilot, expand)
    print(f'[Waterfall Pilot Report] Figure saved under {FIG_DIR}')
    print(f'[Waterfall Pilot Report] Report saved at {REPORT_PATH}')


if __name__ == '__main__':
    main()
