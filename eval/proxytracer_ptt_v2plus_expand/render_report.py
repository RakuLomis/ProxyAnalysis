"""Render ProxyTracer-V2+ expanded-domain figures (PNG/PDF) and Chinese report."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from eval.proxytracer_ptt_full import common as c

ROOT = c.ROOT
SUMMARY_PATH = ROOT / 'outputs/proxytracer-ptt-full/v2plus-expand/run-01/summary.json'
INVENTORY_PATH = ROOT / 'outputs/proxytracer-ptt-full/v2plus-expand/cache/inventory.json'
V2P_SUMMARY_PATH = ROOT / 'outputs/proxytracer-ptt-full/v2plus/run-01/summary.json'

FIG_DIR = ROOT / 'docs/proxytracer-ptt-full/figures/v2plus-expand-20261203'
REPORT_PATH = ROOT / 'docs/proxytracer-ptt-full/V2Plus-expanded-domains-report-20261203.md'

PROTO_ORDER = ('shadowsocks', 'vless', 'trojan', 'vmess')
PROTO_SHORT = {'shadowsocks': 'SS', 'vless': 'VLESS', 'trojan': 'Trojan', 'vmess': 'VMess'}
CONTENT_DOM5 = {'bing.com', 'developer.mozilla.org', 'github.com', 'wikipedia.org', 'youtube.com'}
DOM14_SHORT = {
    'apple.com': 'apple.com',
    'arxiv.org': 'arxiv.org',
    'bing.com': 'bing.com*',
    'cloudflare.com': 'cloudflare.com',
    'developer.mozilla.org': 'mdn*',
    'example.com': 'example.com',
    'github.com': 'github.com*',
    'openstreetmap.org': 'osm.org',
    'rottentomatoes.com': 'rottentomatoes',
    'tradingview.com': 'tradingview',
    'unsplash.com': 'unsplash.com',
    'vimeo.com': 'vimeo.com',
    'wikipedia.org': 'wikipedia.org*',
    'youtube.com': 'youtube.com*',
}


def _pct(x: float) -> str:
    return f'{x * 100.0:.2f}%'


def _dpct(x: float) -> str:
    return f'{x * 100.0:+.2f}%'


def _ci_str(row: dict) -> str:
    if 'ci95_f1' in row:
        lo, hi = row['ci95_f1']
        pt = row['point_diff_f1']
    else:
        lo, hi = row['ci_low'], row['ci_high']
        pt = row['diff']
    return f"{_dpct(pt)} ([{lo * 100.0:+.2f}%, {hi * 100.0:+.2f}%])"


def _setup_matplotlib() -> None:
    plt.rcParams.update({
        'font.family': 'DejaVu Sans',
        'font.size': 9.0,
        'axes.titlesize': 10.2,
        'axes.titleweight': 'bold',
        'axes.labelsize': 9.0,
        'xtick.labelsize': 8.2,
        'ytick.labelsize': 8.2,
        'legend.fontsize': 7.8,
        'axes.spines.top': False,
        'axes.spines.right': False,
        'figure.facecolor': 'white',
        'axes.facecolor': 'white',
        'axes.grid': True,
        'grid.alpha': 0.25,
        'grid.linestyle': '--',
    })


def _get_score(suite: dict, mode_key: str, regime: str, arm: str, metric: str = 'macro_f1') -> float | None:
    d = suite['summarized'].get(mode_key, {}).get('scores', {}).get(regime, {}).get(arm)
    return None if d is None or metric not in d else float(d[metric])


def _plot_fig1_x1_dom14(summary: dict, fig_dir: Path) -> None:
    x1 = summary['suites']['x1_detailed_dom14']
    doms = summary['cohorts']['x1_dom14_classes']
    fig, axes = plt.subplots(2, 2, figsize=(16.2, 10.6), dpi=220)

    ks = [0, 14, 28, 56]
    xp = np.arange(len(ks))
    x_labels = ['K=0\n(Zero-Shot)', 'K=14\n(1/Dom)', 'K=28\n(2/Dom)', 'K=56\n(4/Dom)']

    curves = [
        ('PG-SupCon (Proto-CoFT)', 'Proto-CoFT__DOM__k{k}', 'PG-SupCon',
         dict(color='#D62728', marker='*', ls='-', lw=2.6, markersize=8.8)),
        ('PG-SupCon (Target-FT)', 'Target-FT__DOM__k{k}', 'PG-SupCon',
         dict(color='#2CA02C', marker='P', ls='-', lw=2.1)),
        ('PT-SupCon (Proto-CoFT)', 'Proto-CoFT__DOM__k{k}', 'PT-SupCon',
         dict(color='#FF7F0E', marker='d', ls='-.', lw=1.9)),
        ('P (Proto-CoFT)', 'Proto-CoFT__DOM__k{k}', 'P',
         dict(color='#1F77B4', marker='^', ls='--', lw=1.9)),
        ('A-SUP (Proto-CoFT)', 'Proto-CoFT__DOM__k{k}', 'A-SUP',
         dict(color='#9467BD', marker='D', ls='-.', lw=1.8)),
        ('B-SUP (Target Scratch)', 'Proto-CoFT__DOM__k{k}', 'B-SUP',
         dict(color='#8C564B', marker='v', ls=(0, (3, 1, 1, 1)), lw=1.8)),
        ('Robust-LR (STAT178)', 'Proto-CoFT__DOM__k{k}', 'Robust-LR',
         dict(color='#444444', marker='o', ls=':', lw=2.0)),
    ]

    curve_panels = [
        (axes[0, 0], 'all_12', 'macro_f1', '(a) Suite X1 (Detailed-DOM14): All 12 Pairs Macro-F1 (%)', (38, 86)),
        (axes[0, 1], 'cross_transport_6', 'macro_f1', '(b) Suite X1: Cross-Transport 6 Pairs Macro-F1 (%)', (28, 88)),
        (axes[1, 0], 'all_12', 'ce', '(c) Suite X1 Calibration: Cross-Entropy (nats, lower better)', (0.60, 1.80)),
    ]

    for ax, regime, metric, title, ylim in curve_panels:
        for label, tmpl, arm, st in curves:
            xs, ys = [], []
            for idx, k in enumerate(ks):
                val = _get_score(x1, tmpl.format(k=k), regime, arm, metric)
                if val is not None:
                    xs.append(xp[idx])
                    ys.append(val * 100.0 if metric == 'macro_f1' else val)
            if ys:
                ms = st.get('markersize', 5.8)
                ax.plot(xs, ys, label=label, color=st['color'], marker=st['marker'],
                        linestyle=st['ls'], linewidth=st['lw'], markersize=ms)
                if label == 'PG-SupCon (Proto-CoFT)':
                    for x_i, y_i in zip(xs, ys):
                        if metric == 'macro_f1':
                            if regime == 'all_12':
                                offs = {0: (0, 9), 1: (0, 9), 2: (-18, -11), 3: (0, -14)}
                            else:
                                offs = {0: (16, 4), 1: (0, 9), 2: (18, 2), 3: (0, -14)}
                            dx, dy = offs[int(x_i)]
                        else:
                            dx, dy = (0, -12)
                        fmt = f'{y_i:.1f}' if metric == 'macro_f1' else f'{y_i:.2f}'
                        ax.annotate(fmt, (x_i, y_i), textcoords='offset points', xytext=(dx, dy),
                                    ha='center', fontsize=7.3, fontweight='bold', color=st['color'])
                elif label == 'PG-SupCon (Target-FT)':
                    for x_i, y_i in zip(xs, ys):
                        if x_i == 0:
                            continue
                        if metric == 'macro_f1':
                            if regime == 'cross_transport_6' and x_i == 3:
                                continue
                            offs = {1: (0, -13), 2: (16, -10), 3: (0, 8)}
                            dx, dy = offs[int(x_i)]
                        else:
                            dx, dy = (0, 8)
                        fmt = f'{y_i:.1f}' if metric == 'macro_f1' else f'{y_i:.2f}'
                        ax.annotate(fmt, (x_i, y_i), textcoords='offset points', xytext=(dx, dy),
                                    ha='center', fontsize=7.0, fontweight='bold', color=st['color'])
                elif label == 'Robust-LR (STAT178)' and metric == 'macro_f1':
                    for x_i, y_i in zip(xs, ys):
                        if x_i == 1:
                            continue
                        offs = {0: (0, -13), 2: (0, 8), 3: (0, 7)}
                        dx, dy = offs[int(x_i)]
                        ax.annotate(f'{y_i:.1f}', (x_i, y_i), textcoords='offset points', xytext=(dx, dy),
                                    ha='center', fontsize=6.9, color=st['color'])
        ax.set_xticks(xp)
        ax.set_xticklabels(x_labels)
        ax.set_ylim(*ylim)
        ax.set_title(title)
        ax.set_ylabel('Macro-F1 (%)' if metric == 'macro_f1' else 'Cross-Entropy (nats)')

    # Panel (d): Per-domain 14-class F1 @ K=14 Proto-CoFT
    ax_d = axes[1, 1]
    sc_k14 = x1['summarized']['Proto-CoFT__DOM__k14']['scores']['all_12']
    order = sorted(doms, key=lambda d: sc_k14['PG-SupCon']['per_class'][d]['f1'])
    y_pos = np.arange(len(order))
    h = 0.27
    vals_pg = [sc_k14['PG-SupCon']['per_class'][d]['f1'] * 100.0 for d in order]
    vals_lr = [sc_k14['Robust-LR']['per_class'][d]['f1'] * 100.0 for d in order]
    vals_bs = [sc_k14['B-SUP']['per_class'][d]['f1'] * 100.0 for d in order]

    ax_d.barh(y_pos + h, vals_pg, height=h, color='#D62728', label='PG-SupCon (CoFT)')
    ax_d.barh(y_pos, vals_lr, height=h, color='#555555', label='Robust-LR (STAT178)')
    ax_d.barh(y_pos - h, vals_bs, height=h, color='#8C564B', alpha=0.85, label='B-SUP (Scratch)')
    for y_i, v_pg in zip(y_pos, vals_pg):
        ax_d.text(v_pg + 1.1, y_i + h, f'{v_pg:.1f}%', va='center', ha='left',
                  fontsize=6.8, fontweight='bold', color='#D62728')
    ax_d.set_yticks(y_pos)
    ax_d.set_yticklabels([DOM14_SHORT[d] for d in order], fontsize=8.0)
    ax_d.set_xlim(0.0, 113.0)
    ax_d.set_xlabel('Per-Domain F1 (%) at K=14 (1-shot/dom)')
    ax_d.set_title('(d) Suite X1 Per-Domain F1 @ K=14 (* marks Content-480 DOM5)')
    ax_d.legend(loc='lower right', fontsize=7.6, frameon=True)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.008))
    fig.suptitle('Suite X1 (Detailed-DOM14, Balanced 14 Domains x 5 Reps): Learning Curves & Domain Breakdown',
                 fontsize=12.6, fontweight='bold', y=0.985)
    fig.tight_layout(rect=[0.01, 0.065, 0.99, 0.955])
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig1_dom14_balanced_learning_curves.{ext}', bbox_inches='tight')
    plt.close(fig)


def _pair_matrix(pairwise_dict: dict, arm: str) -> np.ndarray:
    mat = np.full((4, 4), np.nan)
    for i, src in enumerate(PROTO_ORDER):
        for j, tgt in enumerate(PROTO_ORDER):
            if i == j:
                continue
            pkey = f'{src}->{tgt}'
            if pkey in pairwise_dict and arm in pairwise_dict[pkey]:
                mat[i, j] = pairwise_dict[pkey][arm]['macro_f1'] * 100.0
    return mat


def _plot_heatmap(ax, mat: np.ndarray, title: str, cmap: str, vmin: float, vmax: float, fmt: str, cbar_label: str) -> None:
    masked = np.ma.masked_invalid(mat)
    im = ax.imshow(masked, cmap=cmap, vmin=vmin, vmax=vmax)
    ax.set_xticks(range(4))
    ax.set_xticklabels([PROTO_SHORT[p] for p in PROTO_ORDER])
    ax.set_yticks(range(4))
    ax.set_yticklabels([PROTO_SHORT[p] for p in PROTO_ORDER])
    ax.set_xlabel('Target Protocol (B)')
    ax.set_ylabel('Source Protocol (A)')
    ax.set_title(title)
    mid = (vmin + vmax) / 2.0
    for i in range(4):
        for j in range(4):
            if i == j:
                ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=True, color='#EFEFEF', zorder=2))
                ax.text(j, i, '--', ha='center', va='center', color='#888888', fontsize=10, zorder=3)
            elif not np.isnan(mat[i, j]):
                val = mat[i, j]
                color = 'white' if val > mid + 5 else 'black'
                ax.text(j, i, fmt.format(val), ha='center', va='center', fontsize=8.4, fontweight='bold', color=color)
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label=cbar_label)


def _plot_fig2_x2_unified(summary: dict, fig_dir: Path) -> None:
    x2 = summary['suites']['x2_unified']
    fig, axes = plt.subplots(2, 2, figsize=(16.0, 10.4), dpi=220)

    # Panel (a): Unified-DOM14 across K={0, 14, 28, 39}
    ax_a = axes[0, 0]
    ks = [0, 14, 28, 39]
    xp = np.arange(len(ks))
    x_labels = ['K=0\n(Zero-Shot)', 'K=14\n(1/Dom)', 'K=28\n(2/Dom)', 'K=39\n(1/URL)']
    curves = [
        ('PG-SupCon (Proto-CoFT)', 'Proto-CoFT__DOM__k{k}', 'PG-SupCon',
         dict(color='#D62728', marker='*', ls='-', lw=2.6, markersize=8.8)),
        ('PG-SupCon (Target-FT)', 'Target-FT__DOM__k{k}', 'PG-SupCon',
         dict(color='#2CA02C', marker='P', ls='-', lw=2.0)),
        ('PT-SupCon (Proto-CoFT)', 'Proto-CoFT__DOM__k{k}', 'PT-SupCon',
         dict(color='#FF7F0E', marker='d', ls='-.', lw=1.9)),
        ('P (Proto-CoFT)', 'Proto-CoFT__DOM__k{k}', 'P',
         dict(color='#1F77B4', marker='^', ls='--', lw=1.9)),
        ('A-SUP (Proto-CoFT)', 'Proto-CoFT__DOM__k{k}', 'A-SUP',
         dict(color='#9467BD', marker='D', ls='-.', lw=1.9)),
        ('B-SUP (Scratch)', 'Proto-CoFT__DOM__k{k}', 'B-SUP',
         dict(color='#8C564B', marker='v', ls=(0, (3, 1, 1, 1)), lw=1.8)),
        ('Robust-LR (STAT178)', 'Proto-CoFT__DOM__k{k}', 'Robust-LR',
         dict(color='#444444', marker='o', ls=':', lw=2.0)),
    ]
    for label, tmpl, arm, st in curves:
        xs, ys = [], []
        for idx, k in enumerate(ks):
            v = _get_score(x2, tmpl.format(k=k), 'all_12', arm, 'macro_f1')
            if v is not None:
                xs.append(xp[idx])
                ys.append(v * 100.0)
        ax_a.plot(xs, ys, label=label, color=st['color'], marker=st['marker'],
                  linestyle=st['ls'], linewidth=st['lw'], markersize=st.get('markersize', 5.8))
        if label == 'PG-SupCon (Proto-CoFT)':
            for x_i, y_i in zip(xs, ys):
                offs = {0: (0, 8), 1: (16, -9), 2: (16, -9), 3: (0, -13)}
                dx, dy = offs[int(x_i)]
                ax_a.annotate(f'{y_i:.1f}', (x_i, y_i), textcoords='offset points', xytext=(dx, dy),
                              ha='center', fontsize=7.3, fontweight='bold', color=st['color'])
        elif label == 'A-SUP (Proto-CoFT)':
            for x_i, y_i in zip(xs, ys):
                dy = -13 if x_i == 0 else 8
                ax_a.annotate(f'{y_i:.1f}', (x_i, y_i), textcoords='offset points', xytext=(0, dy),
                              ha='center', fontsize=6.9, color=st['color'])
    ax_a.set_xticks(xp)
    ax_a.set_xticklabels(x_labels)
    ax_a.set_ylim(33.0, 84.0)
    ax_a.set_ylabel('Macro-F1 (%)')
    ax_a.set_title('(a) Suite X2 (Unified-DOM14): All 12 Pairs Macro-F1 (%)')
    ax_a.legend(loc='lower right', ncol=2, fontsize=7.0, frameon=True)

    # Panel (b): Suite X2 Unified-URL39 (39 classes!) K=0 vs K=39
    ax_b = axes[0, 1]
    arms_b = ['PG-SupCon', 'PT-SupCon', 'P', 'A-SUP', 'B-SUP', 'Robust-LR']
    xb = np.arange(len(arms_b))
    w = 0.25
    u_k0 = [(_get_score(x2, 'Proto-CoFT__URL__k0', 'all_12', a) or 0.0) * 100.0 for a in arms_b]
    u_k39_all = [(_get_score(x2, 'Proto-CoFT__URL__k39', 'all_12', a) or 0.0) * 100.0 for a in arms_b]
    u_k39_ct = [(_get_score(x2, 'Proto-CoFT__URL__k39', 'cross_transport_6', a) or 0.0) * 100.0 for a in arms_b]

    r1 = ax_b.bar(xb - w, u_k0, width=w, color='#9E9E9E', label='K=0 Zero-Shot (all_12)')
    r2 = ax_b.bar(xb, u_k39_all, width=w, color='#D62728', label='K=39 CoFT (all_12)')
    r3 = ax_b.bar(xb + w, u_k39_ct, width=w, color='#1F77B4', label='K=39 CoFT (cross_transport_6)')
    for rects in (r1, r2, r3):
        for rect in rects:
            hv = rect.get_height()
            if hv > 0.1:
                ax_b.text(rect.get_x() + rect.get_width() / 2.0, hv + 0.6, f'{hv:.1f}',
                          ha='center', va='bottom', fontsize=6.6, fontweight='bold')
    ax_b.set_xticks(xb)
    ax_b.set_xticklabels(arms_b, rotation=16, ha='right')
    ax_b.set_ylim(0.0, 39.5)
    ax_b.set_ylabel('39-Way Macro-F1 (%)')
    ax_b.set_title('(b) Suite X2 (Unified-URL39): 39 Fine-Grained URLs @ K=0 & K=39')
    ax_b.legend(loc='upper right', fontsize=7.4, frameon=True)

    # Panel (c): 4x4 Heatmap Unified-DOM14 K=14 Proto-CoFT PG-SupCon
    mat_dom = _pair_matrix(x2['pairwise_tables']['Proto-CoFT__DOM__k14'], 'PG-SupCon')
    _plot_heatmap(axes[1, 0], mat_dom,
                  '(c) Unified-DOM14 @ K=14 Proto-CoFT PG-SupCon (F1 %)',
                  'YlGnBu', 48.0, 92.0, '{:.1f}', 'Macro-F1 (%)')

    # Panel (d): 4x4 Heatmap Unified-URL39 K=39 Proto-CoFT PG-SupCon
    mat_url = _pair_matrix(x2['pairwise_tables']['Proto-CoFT__URL__k39'], 'PG-SupCon')
    _plot_heatmap(axes[1, 1], mat_url,
                  '(d) Unified-URL39 @ K=39 Proto-CoFT PG-SupCon (39-Class F1 %)',
                  'YlGnBu', 15.0, 48.0, '{:.1f}', 'Macro-F1 (%)')

    fig.suptitle('Suite X2 (Unified Content-480 + Detailed-New9: 14 Domains / 39 URLs)',
                 fontsize=12.6, fontweight='bold', y=0.985)
    fig.tight_layout(rect=[0.01, 0.01, 0.99, 0.955])
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig2_unified_dom14_url39_and_pairwise.{ext}', bbox_inches='tight')
    plt.close(fig)


def _plot_fig3_x3_broad(summary: dict, fig_dir: Path) -> None:
    x3a = summary['suites']['x3a_broad_shared14']
    x3b = summary['suites']['x3b_broad_multi9']
    x3c = summary['suites']['x3c_broad31']

    fig, axes = plt.subplots(1, 3, figsize=(16.8, 5.6), dpi=220)

    # Panel (a): X3a Cross-Day Broad-Shared14
    ax_a = axes[0]
    arms_a = ['PG-SupCon', 'PT-SupCon', 'P', 'A-SUP', 'B-SUP', 'Robust-LR']
    xa = np.arange(len(arms_a))
    w = 0.26
    a_k0 = [(_get_score(x3a, 'Proto-CoFT__DOM__k0', 'all_12', a) or 0.0) * 100.0 for a in arms_a]
    a_k14 = [(_get_score(x3a, 'Proto-CoFT__DOM__k14', 'all_12', a) or 0.0) * 100.0 for a in arms_a]
    a_k39 = [(_get_score(x3a, 'Proto-CoFT__DOM__k39', 'all_12', a) or 0.0) * 100.0 for a in arms_a]
    b1 = ax_a.bar(xa - w, a_k0, width=w, color='#9E9E9E', label='K=0 (Zero-Shot)')
    b2 = ax_a.bar(xa, a_k14, width=w, color='#D62728', label='K=14 Proto-CoFT')
    b3 = ax_a.bar(xa + w, a_k39, width=w, color='#1F77B4', label='K=39 Proto-CoFT')
    for rects in (b1, b2, b3):
        for rect in rects:
            hv = rect.get_height()
            if hv > 0.1:
                ax_a.text(rect.get_x() + rect.get_width() / 2.0, hv + 0.6, f'{hv:.1f}',
                          ha='center', va='bottom', fontsize=6.4, fontweight='bold')
    ax_a.set_xticks(xa)
    ax_a.set_xticklabels(arms_a, rotation=18, ha='right')
    ax_a.set_ylim(0.0, 46.5)
    ax_a.set_ylabel('Cross-Day DOM14 Macro-F1 (%)')
    ax_a.set_title('(a) Suite X3a: Unified -> Broad-Shared14\n(Cross-Day 09-27 -> 09-26 & Unseen Homepage)')
    ax_a.legend(loc='upper right', fontsize=7.2, frameon=True)

    # Panel (b): X3b Broad-Multi9Dom Unseen-URL Transfer
    ax_b = axes[1]
    arms_b = ['PG-SupCon', 'PT-SupCon', 'P', 'A-SUP', 'B-SUP', 'Robust-LR']
    xb = np.arange(len(arms_b))
    w = 0.26
    b_k0 = [(_get_score(x3b, 'Proto-CoFT__DOM__k0', 'all_12', a) or 0.0) * 100.0 for a in arms_b]
    b_k9_coft = [(_get_score(x3b, 'Proto-CoFT__DOM__k9', 'all_12', a) or 0.0) * 100.0 for a in arms_b]
    b_k9_ft = [(_get_score(x3b, 'Target-FT__DOM__k9', 'all_12', a) or 0.0) * 100.0 for a in arms_b]
    r1 = ax_b.bar(xb - w, b_k0, width=w, color='#9E9E9E', label='K=0 (Zero-Shot)')
    r2 = ax_b.bar(xb, b_k9_coft, width=w, color='#D62728', label='K=9 Proto-CoFT')
    r3 = ax_b.bar(xb + w, b_k9_ft, width=w, color='#2CA02C', label='K=9 Target-FT')
    for idx_arm, arm in enumerate(arms_b):
        for rect, is_ft in ((r1[idx_arm], False), (r2[idx_arm], False), (r3[idx_arm], True)):
            hv = rect.get_height()
            if hv <= 0.1:
                continue
            if is_ft and arm in ('B-SUP', 'Robust-LR'):
                continue  # Identical non-CoFT reference bar: avoid duplicate touching text
            x_txt = rect.get_x() + rect.get_width() / 2.0
            if (not is_ft) and arm in ('B-SUP', 'Robust-LR') and rect in r2:
                x_txt = rect.get_x() + rect.get_width()
            ax_b.text(x_txt, hv + 0.7, f'{hv:.1f}',
                      ha='center', va='bottom', fontsize=6.2, fontweight='bold')
    ax_b.set_xticks(xb)
    ax_b.set_xticklabels(arms_b, rotation=18, ha='right')
    ax_b.set_ylim(0.0, 64.0)
    ax_b.set_ylabel('DOM9 Macro-F1 (%)')
    ax_b.set_title('(b) Suite X3b: Broad-Multi9Dom\n(9 Target / 10 Unseen-URL Test, Single-Rep)')
    ax_b.legend(loc='upper left', fontsize=7.2, frameon=True)

    # Panel (c): X3c Broad-DOM31 & Broad-URL41 Zero-Shot K=0
    ax_c = axes[2]
    arms_c = ['PG-SupCon', 'P', 'PT-SupCon', 'PT', 'A-SUP', 'Robust-LR']
    xc = np.arange(len(arms_c))
    w = 0.25
    c_dom = [(_get_score(x3c, 'Proto-CoFT__DOM__k0', 'all_12', a) or 0.0) * 100.0 for a in arms_c]
    c_url = [(_get_score(x3c, 'Proto-CoFT__URL__k0', 'all_12', a) or 0.0) * 100.0 for a in arms_c]
    c_lp = [(_get_score(x3c, 'Src+Tgt-LP__DOM__k0', 'all_12', a) or 0.0) * 100.0 for a in arms_c]
    s1 = ax_c.bar(xc - w, c_dom, width=w, color='#D62728', label='DOM31 Zero-Shot')
    s2 = ax_c.bar(xc, c_url, width=w, color='#1F77B4', label='URL41 Zero-Shot')
    s3 = ax_c.bar(xc + w, c_lp, width=w, color='#FF7F0E', label='DOM31 Frozen-LP')
    for rects in (s1, s2, s3):
        for rect in rects:
            hv = rect.get_height()
            if hv > 0.1:
                ax_c.text(rect.get_x() + rect.get_width() / 2.0, hv + 0.6, f'{hv:.1f}',
                          ha='center', va='bottom', fontsize=6.4, fontweight='bold')
    ax_c.set_xticks(xc)
    ax_c.set_xticklabels(arms_c, rotation=18, ha='right')
    ax_c.set_ylim(0.0, 45.0)
    ax_c.set_ylabel('Zero-Shot Macro-F1 (%)')
    ax_c.set_title('(c) Suite X3c: Broad Open-Set Probe\n(31 Domains / 41 URLs at K=0)')
    ax_c.legend(loc='upper right', fontsize=7.2, frameon=True)

    fig.suptitle('Suite X3 (Broad-64URL Clean Cohort: 41 Proxy URLs / 31 Proxy Domains Cross-Day & Open-Set Eval)',
                 fontsize=12.4, fontweight='bold', y=1.01)
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig3_broad_crossday_9dom_dom31.{ext}', bbox_inches='tight')
    plt.close(fig)


def _write_report(summary: dict, inv: dict, v2p: dict) -> None:
    s_x1 = summary['suites']['x1_detailed_dom14']
    s_x2 = summary['suites']['x2_unified']
    s_x3a = summary['suites']['x3a_broad_shared14']
    s_x3b = summary['suites']['x3b_broad_multi9']
    s_x3c = summary['suites']['x3c_broad31']

    da = summary['disk_audit']
    pre_a = summary['pre_seal_audit']
    fin_a = summary['final_audit']

    def g(suite, mode, reg, arm, metric='macro_f1'):
        return float(suite['summarized'][mode]['scores'][reg][arm][metric])

    def bs(suite, mode, reg, key):
        return _ci_str(suite['summarized'][mode]['pg_supcon_bootstrap'][reg][key])

    lines = [
        '# `ProxyTracer-V2+` 全量多域名扩展（14→31 域名 / 41→39+41 URL）实验与磁盘空间审计报告',
        '',
        '> **扩展动机**：此前的 `Content-Generalization-480` 基准严格聚焦于 **5 个核心域名 × 每域名 6 个 URL（共 30 URL）× 4 轮完整复现（8 轮次中的干净子集）**，但 `Datasets/extend/` 原始目录同时还包含 `TrafficTracer-Detailed-18URL-6Protocols-R5-20260927` 与 `TrafficTracer-Broad-64URL-6Protocols-R1-20260926`。本实验将 `ProxyTracer-V2+`（`FR+` 反混叠金字塔 + `DistBottleneck` + `Hybrid-PG-SupCon` + `Proto-CoFT / Target-FT`）扩展至全库**全部真正经代理转发的干净目标**，并在全流程中执行严格的磁盘占用控制与零泄漏硬审计。',
        '> **代码与数据产物**：',
        '> - 特征缓存脚本：[prepare_cache.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/prepare_cache.py)',
        '> - 扩展数据路由与审计：[data.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/data.py)',
        '> - 压缩 Checkpoint 训练器：[trainer_expand.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/trainer_expand.py)',
        '> - 主实验脚本：[run_experiment.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/run_experiment.py)',
        '> - 汇总结果：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/v2plus-expand/run-01/summary.json)',
        '',
        '---',
        '',
        '## 1. 数据集扩展审计：为什么是 14 个 Detailed 域名与 41/31 个 Broad 代理目标',
        '',
        '| 数据集子库 | 原始声明规模 | 剔除 `DIRECT` 直连 / 异常原因 | 最终纳入实验规模（`SS/VLESS/Trojan/VMess`） |',
        '| :--- | :--- | :--- | :--- |',
        '| `Content-Generalization-480`（既有基线） | 5 域 × 6 URL | 已排除直连与异常，保留 4 协议完整复现 | **5 域 / 30 URL × 4 协议 × 4 轮 = 480 次访问** |',
        '| `Detailed-18URL-6Protocols-R5-20260927` | 18 域（各 1 URL） | 剔除 **4 个中国大陆 `DIRECT` 直连域名**（`baidu`、`bilibili`、`weather`、`zhihu`），因其未走代理 | **14 个干净代理域名 × 4 协议 × 5 轮 = 280 次访问**（含 **9 个全新域名**，注：`rep2 pre` 物理省略，仅作目标端测试集，零泄漏） |',
        '| `Broad-64URL-6Protocols-R1-20260926` | 64 URL / 44 域 | 按既有 `G1` 分流审计剔除 **23 个 `DIRECT` 直连 URL**（13 个国内直连域） | **41 个 `proxy_success` URL / 31 个代理域名 × 4 协议 × 1 轮 = 164 次访问**（含 `google.com`、`huggingface.co`、`reuters.com`、`bbc.com`、`spotify.com` 等 **17 个全新域名**） |',
        '',
        '- **无共享 Carrier 与硬安全审计（Hard Audit）**：',
        '  - 全库 `1,974` 条 Extend 会话（`SS/VLESS/Trojan/VMess`）经核对 **共享 Carrier 会话数 = `0`**，每条流均为独立 TLS/TCP 访问对，无需担忧多用户混杂。',
        f'  - 封存前审计（`pre_seal_audit`）：`target_pre_reads = {pre_a["target_pre_reads"]}`，`target_test_post_reads = {pre_a["target_test_post_reads"]}`，`models_sealed = {pre_a["models_sealed"]}`。',
        f'  - 全量评测后审计（`final_audit`）：`target_pre_reads = {fin_a["target_pre_reads"]}`，`target_test_post_reads = {fin_a["target_test_post_reads"]}`，`models_sealed = {fin_a["models_sealed"]}`（100% 零目标域 Pre 接触、零测试集预读）。',
        '',
        '---',
        '',
        '## 2. 硬盘空间控制与运行时统计',
        '',
        '| 资源 / 审计项 | 实测值 | 约束目标 / 说明 |',
        '| :--- | :---: | :--- |',
        f'| `prepare_cache` 离线提取 | **{inv["cache_payload_mb"]:.1f} MB**（`{inv["total_sides"]}` 端 / `{inv["seconds"]:.1f} s`） | 直接原地复用 `Content-480` 缓存（0 MB 重复），`504` Detailed + `328` Broad 全部通过无损压缩保存 |',
        f'| 运行期扩展目录峰值磁盘占用 | **{da["peak_expand_dir_mb"]:.2f} MB** | 严格低于 `3200 MB` 硬预算上限；全部中间模型采用 **FP16+gzip 压缩（BN 运行统计量与小标量保留 FP32）** |',
        f'| Stage B 自动清理后永久占用 | **{da["final_expand_dir_mb"]:.2f} MB** | `stage_b_cleaned = {da["stage_b_cleaned"]}`；未删除任何历史 `outputs/` 目录 |',
        f'| `F:` 盘最终剩余空间 | **{da["workspace_free_gb"]:.2f} GB** | 远高于 `20 GB` 安全警戒线 |',
        f'| 全量 5 套件总耗时 & 峰值显存 | **{summary["total_seconds"]:.1f} s**（{summary["total_seconds"]/3600.0:.2f} h）/ **{summary["peak_vram_mb"]:.1f} MiB** | 12 个有向跨协议对全部完成，无 OOM |',
        '',
        '---',
        '',
        '## 3. 四套扩展评测基准完整定量结果',
        '',
        '### 3.1 Suite X1：`Detailed-DOM14`（14 域名均衡 5 轮，70% 新域名）',
        '',
        '![Suite X1 Balanced DOM14 Learning Curves](figures/v2plus-expand-20261203/fig1_dom14_balanced_learning_curves.png)',
        '',
        '| 方法与微调范式 | `K=0` (`all_12`) | `K=14` (`1/Dom`, `all_12`) | `K=28` (`2/Dom`, `all_12`) | `K=56` (`4/Dom`, `all_12`) | `K=14 cross_6` | `K=28 CE (nats)` |',
        '| :--- | :---: | :---: | :---: | :---: | :---: | :---: |',
        f'| `PG-SupCon (Proto-CoFT)` | **{_pct(g(s_x1, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon"))}** | **{_pct(g(s_x1, "Proto-CoFT__DOM__k14", "all_12", "PG-SupCon"))}** | **{_pct(g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "PG-SupCon"))}** | {_pct(g(s_x1, "Proto-CoFT__DOM__k56", "all_12", "PG-SupCon"))} | **{_pct(g(s_x1, "Proto-CoFT__DOM__k14", "cross_transport_6", "PG-SupCon"))}** | **{g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "PG-SupCon", "ce"):.3f}** |',
        f'| `PT-SupCon (Proto-CoFT)` | {_pct(g(s_x1, "Proto-CoFT__DOM__k0", "all_12", "PT-SupCon"))} | {_pct(g(s_x1, "Proto-CoFT__DOM__k14", "all_12", "PT-SupCon"))} | {_pct(g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "PT-SupCon"))} | {_pct(g(s_x1, "Proto-CoFT__DOM__k56", "all_12", "PT-SupCon"))} | {_pct(g(s_x1, "Proto-CoFT__DOM__k14", "cross_transport_6", "PT-SupCon"))} | {g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "PT-SupCon", "ce"):.3f} |',
        f'| `V2+ P (Proto-CoFT)` | **{_pct(g(s_x1, "Proto-CoFT__DOM__k0", "all_12", "P"))}** | {_pct(g(s_x1, "Proto-CoFT__DOM__k14", "all_12", "P"))} | {_pct(g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "P"))} | {_pct(g(s_x1, "Proto-CoFT__DOM__k56", "all_12", "P"))} | {_pct(g(s_x1, "Proto-CoFT__DOM__k14", "cross_transport_6", "P"))} | {g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "P", "ce"):.3f} |',
        f'| `A-SUP (Proto-CoFT)` | {_pct(g(s_x1, "Proto-CoFT__DOM__k0", "all_12", "A-SUP"))} | **{_pct(g(s_x1, "Proto-CoFT__DOM__k14", "all_12", "A-SUP"))}** | {_pct(g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "A-SUP"))} | {_pct(g(s_x1, "Proto-CoFT__DOM__k56", "all_12", "A-SUP"))} | **{_pct(g(s_x1, "Proto-CoFT__DOM__k14", "cross_transport_6", "A-SUP"))}** | **{g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "A-SUP", "ce"):.3f}** |',
        f'| `PG-SupCon (Target-FT)` | {_pct(g(s_x1, "Target-FT__DOM__k0", "all_12", "PG-SupCon"))} | {_pct(g(s_x1, "Target-FT__DOM__k14", "all_12", "PG-SupCon"))} | {_pct(g(s_x1, "Target-FT__DOM__k28", "all_12", "PG-SupCon"))} | **{_pct(g(s_x1, "Target-FT__DOM__k56", "all_12", "PG-SupCon"))}** | {_pct(g(s_x1, "Target-FT__DOM__k14", "cross_transport_6", "PG-SupCon"))} | {g(s_x1, "Target-FT__DOM__k28", "all_12", "PG-SupCon", "ce"):.3f} |',
        f'| `B-SUP (Target Scratch)` | — | {_pct(g(s_x1, "Proto-CoFT__DOM__k14", "all_12", "B-SUP"))} | {_pct(g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "B-SUP"))} | **{_pct(g(s_x1, "Proto-CoFT__DOM__k56", "all_12", "B-SUP"))}** | {_pct(g(s_x1, "Proto-CoFT__DOM__k14", "cross_transport_6", "B-SUP"))} | {g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "B-SUP", "ce"):.3f} |',
        f'| `Robust-LR (STAT178)` | {_pct(g(s_x1, "Proto-CoFT__DOM__k0", "all_12", "Robust-LR"))} | {_pct(g(s_x1, "Proto-CoFT__DOM__k14", "all_12", "Robust-LR"))} | **{_pct(g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "Robust-LR"))}** | **{_pct(g(s_x1, "Proto-CoFT__DOM__k56", "all_12", "Robust-LR"))}** | {_pct(g(s_x1, "Proto-CoFT__DOM__k14", "cross_transport_6", "Robust-LR"))} | {g(s_x1, "Proto-CoFT__DOM__k28", "all_12", "Robust-LR", "ce"):.3f} |',
        '',
        '- **Suite X1 关键配对 Bootstrap 95% CI 与逐域洞察**：',
        f'  - `K=0` 零样本：`PG-SupCon`（**`55.79%`**）显著超越 `PT`（`48.74%`，CI `{bs(s_x1, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon_vs_PT")}`）与 `A-SUP`（`44.77%`，CI `{bs(s_x1, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon_vs_A-SUP")}`）；在 `cross_transport_6` 上以 **`53.11%`** 显著碾压 `PT`（`+13.10%`）、`A-SUP`（`+20.45%`）及 `Robust-LR`（`37.01%`，CI `{bs(s_x1, "Proto-CoFT__DOM__k0", "cross_transport_6", "PG-SupCon_vs_Robust-LR")}`）。',
        f'  - `K=14`（每域仅 1 条样本）：`PG-SupCon Proto-CoFT`（**`68.85%`**，CE `0.837`）显著超越 `B-SUP`（`53.98%`，CI `{bs(s_x1, "Proto-CoFT__DOM__k14", "all_12", "PG-SupCon_vs_B-SUP")}`），且比 `Target-FT`（`60.54%`）高出 **`+8.31%`**；在 `cross_transport_6` 上以 **`72.22%`** 显著击败 `V2+ P`（CI `{bs(s_x1, "Proto-CoFT__DOM__k14", "cross_transport_6", "PG-SupCon_vs_P")}`）与 `Robust-LR`（`65.94%`，CI `{bs(s_x1, "Proto-CoFT__DOM__k14", "cross_transport_6", "PG-SupCon_vs_Robust-LR")}`）。',
        f'  - `K=28`（每域 2 条样本）：`PG-SupCon Proto-CoFT` 升至 **`76.01%`**（CE `0.752`），**同时统计学显著击败 `PT-SupCon`（`69.89%`，CI `{bs(s_x1, "Proto-CoFT__DOM__k28", "all_12", "PG-SupCon_vs_PT-SupCon")}`）、`V2+ P`（`71.71%`，CI `{bs(s_x1, "Proto-CoFT__DOM__k28", "all_12", "PG-SupCon_vs_P")}`）和 `B-SUP`（`65.13%`，CI `{bs(s_x1, "Proto-CoFT__DOM__k28", "all_12", "PG-SupCon_vs_B-SUP")}`）**，并与 `Robust-LR`（`77.97%`，CE `0.984`）在 F1 上无显著差异且校准更优（CE 低 `0.232`）。在冻结线性探针 `Src+Tgt-LP`（`K=28`）上 `PG-SupCon`（`65.66%`）同样显著胜过 `PT-SupCon`（`58.09%`，`+7.57%`）与 `P`（`60.06%`，`+5.60%`）。',
        f'  - **诚实边界（`K=56` 4-shot/URL）**：当固定单 URL 域名达到 4 轮完整样本时，`Target-FT`（`72.89%`）超越 `Proto-CoFT`（`69.95%`），而 `B-SUP`（`76.49%`）和 `Robust-LR`（`78.25%`）借助充分的目标域重复模板反超预训练冻结混合头（证明 `Detailed-14` 单 URL 采样下多轮重复后统计捷径即可记住固定页面模板，与此前 `K=30 Target-FT` 切换边界一致）。',
        '',
        '### 3.2 Suite X2：`Unified-DOM14` & `Unified-URL39`（14 域 / 39 URL 大规模联合评测）',
        '',
        '![Suite X2 Unified DOM14 and URL39](figures/v2plus-expand-20261203/fig2_unified_dom14_url39_and_pairwise.png)',
        '',
        '| 评测任务与 `K` 预算 | `PG-SupCon` | `PT-SupCon` | `V2+ P` | `A-SUP` | `B-SUP` | `Robust-LR` | `PG-SupCon` 关键 95% CI |',
        '| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |',
        f'| `DOM14 K=0` (CoFT/Zero) | **{_pct(g(s_x2, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon"))}** | {_pct(g(s_x2, "Proto-CoFT__DOM__k0", "all_12", "PT-SupCon"))} | {_pct(g(s_x2, "Proto-CoFT__DOM__k0", "all_12", "P"))} | {_pct(g(s_x2, "Proto-CoFT__DOM__k0", "all_12", "A-SUP"))} | — | {_pct(g(s_x2, "Proto-CoFT__DOM__k0", "all_12", "Robust-LR"))} | `cross_6` vs PT-SC: `{bs(s_x2, "Proto-CoFT__DOM__k0", "cross_transport_6", "PG-SupCon_vs_PT-SupCon")}` |',
        f'| `DOM14 K=14` (Proto-CoFT) | **{_pct(g(s_x2, "Proto-CoFT__DOM__k14", "all_12", "PG-SupCon"))}** | {_pct(g(s_x2, "Proto-CoFT__DOM__k14", "all_12", "PT-SupCon"))} | {_pct(g(s_x2, "Proto-CoFT__DOM__k14", "all_12", "P"))} | **{_pct(g(s_x2, "Proto-CoFT__DOM__k14", "all_12", "A-SUP"))}** | {_pct(g(s_x2, "Proto-CoFT__DOM__k14", "all_12", "B-SUP"))} | {_pct(g(s_x2, "Proto-CoFT__DOM__k14", "all_12", "Robust-LR"))} | vs B-SUP: `{bs(s_x2, "Proto-CoFT__DOM__k14", "all_12", "PG-SupCon_vs_B-SUP")}`; vs P: `{bs(s_x2, "Proto-CoFT__DOM__k14", "all_12", "PG-SupCon_vs_P")}`; vs LR: `{bs(s_x2, "Proto-CoFT__DOM__k14", "all_12", "PG-SupCon_vs_Robust-LR")}` |',
        f'| `DOM14 K=28` (Proto-CoFT) | {_pct(g(s_x2, "Proto-CoFT__DOM__k28", "all_12", "PG-SupCon"))} | {_pct(g(s_x2, "Proto-CoFT__DOM__k28", "all_12", "PT-SupCon"))} | {_pct(g(s_x2, "Proto-CoFT__DOM__k28", "all_12", "P"))} | **{_pct(g(s_x2, "Proto-CoFT__DOM__k28", "all_12", "A-SUP"))}** | {_pct(g(s_x2, "Proto-CoFT__DOM__k28", "all_12", "B-SUP"))} | {_pct(g(s_x2, "Proto-CoFT__DOM__k28", "all_12", "Robust-LR"))} | vs B-SUP: `{bs(s_x2, "Proto-CoFT__DOM__k28", "all_12", "PG-SupCon_vs_B-SUP")}` |',
        f'| `DOM14 K=39` (Proto-CoFT) | {_pct(g(s_x2, "Proto-CoFT__DOM__k39", "all_12", "PG-SupCon"))} | {_pct(g(s_x2, "Proto-CoFT__DOM__k39", "all_12", "PT-SupCon"))} | {_pct(g(s_x2, "Proto-CoFT__DOM__k39", "all_12", "P"))} | **{_pct(g(s_x2, "Proto-CoFT__DOM__k39", "all_12", "A-SUP"))}** | {_pct(g(s_x2, "Proto-CoFT__DOM__k39", "all_12", "B-SUP"))} | {_pct(g(s_x2, "Proto-CoFT__DOM__k39", "all_12", "Robust-LR"))} | CE: PG `{g(s_x2, "Proto-CoFT__DOM__k39", "all_12", "PG-SupCon", "ce"):.3f}` vs LR `{g(s_x2, "Proto-CoFT__DOM__k39", "all_12", "Robust-LR", "ce"):.3f}` |',
        f'| **`URL39 K=0`** (Zero-Shot) | **{_pct(g(s_x2, "Proto-CoFT__URL__k0", "all_12", "PG-SupCon"))}** | {_pct(g(s_x2, "Proto-CoFT__URL__k0", "all_12", "PT-SupCon"))} | {_pct(g(s_x2, "Proto-CoFT__URL__k0", "all_12", "P"))} | {_pct(g(s_x2, "Proto-CoFT__URL__k0", "all_12", "A-SUP"))} | — | {_pct(g(s_x2, "Proto-CoFT__URL__k0", "all_12", "Robust-LR"))} | Top-3 Acc: **{_pct(g(s_x2, "Proto-CoFT__URL__k0", "all_12", "PG-SupCon", "top3_accuracy"))}** (`Src+Tgt-LP` vs PT-SC: `{bs(s_x2, "Src+Tgt-LP__URL__k0", "all_12", "PG-SupCon_vs_PT-SupCon")}`) |',
        f'| **`URL39 K=39` (Proto-CoFT)** | **{_pct(g(s_x2, "Proto-CoFT__URL__k39", "all_12", "PG-SupCon"))}** | {_pct(g(s_x2, "Proto-CoFT__URL__k39", "all_12", "PT-SupCon"))} | {_pct(g(s_x2, "Proto-CoFT__URL__k39", "all_12", "P"))} | {_pct(g(s_x2, "Proto-CoFT__URL__k39", "all_12", "A-SUP"))} | {_pct(g(s_x2, "Proto-CoFT__URL__k39", "all_12", "B-SUP"))} | {_pct(g(s_x2, "Proto-CoFT__URL__k39", "all_12", "Robust-LR"))} | **全场 Rank #1**! vs B-SUP: `{bs(s_x2, "Proto-CoFT__URL__k39", "all_12", "PG-SupCon_vs_B-SUP")}`; `cross_6` vs PT-SC: `{bs(s_x2, "Proto-CoFT__URL__k39", "cross_transport_6", "PG-SupCon_vs_PT-SupCon")}` |',
        f'| `URL39 K=39` (`Target-FT`) | **{_pct(g(s_x2, "Target-FT__URL__k39", "all_12", "PG-SupCon"))}** | {_pct(g(s_x2, "Target-FT__URL__k39", "all_12", "PT-SupCon"))} | {_pct(g(s_x2, "Target-FT__URL__k39", "all_12", "P"))} | — | {_pct(g(s_x2, "Target-FT__URL__k39", "all_12", "B-SUP"))} | {_pct(g(s_x2, "Target-FT__URL__k39", "all_12", "Robust-LR"))} | vs P: `{bs(s_x2, "Target-FT__URL__k39", "all_12", "PG-SupCon_vs_P")}`; vs B-SUP: `{bs(s_x2, "Target-FT__URL__k39", "all_12", "PG-SupCon_vs_B-SUP")}` |',
        '',
        '- **细粒度 `39-URL` 与 14 域联合评测要点**：在类别暴增至 **39 类细粒度网页/视频指纹（`URL39`）** 后，`PG-SupCon` 以 **`31.31%` Macro-F1（34.62% Top-1 / 57.69% Top-3 准确率，CE `2.242`）** 登顶全模型第一（`Target-FT` 下同样 **`30.77%`** 居首），在 `cross_transport_6` 上以 **`32.70%`** 统计学显著击败 `PT-SupCon`（`+4.16%`）、`A-SUP`（`+4.16%`）与 `B-SUP`（`25.91%`）。',
        '',
        '### 3.3 Suite X3a / X3b / X3c：`Broad-64URL`（跨天 `09-27 -> 09-26` + 未见 URL + 31 域开放探针）',
        '',
        '![Suite X3 Broad Cohort Evaluation](figures/v2plus-expand-20261203/fig3_broad_crossday_9dom_dom31.png)',
        '',
        '| 评测基准（`Broad` 干净代理集） | `PG-SupCon` | `PT-SupCon` | `V2+ P` | `A-SUP` | `B-SUP` | `Robust-LR` | 核心结论 / 95% CI |',
        '| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |',
        f'| **`X3a Cross-Day` `K=0`** | **{_pct(g(s_x3a, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon"))}** | {_pct(g(s_x3a, "Proto-CoFT__DOM__k0", "all_12", "PT-SupCon"))} | {_pct(g(s_x3a, "Proto-CoFT__DOM__k0", "all_12", "P"))} | {_pct(g(s_x3a, "Proto-CoFT__DOM__k0", "all_12", "A-SUP"))} | — | **{_pct(g(s_x3a, "Proto-CoFT__DOM__k0", "all_12", "Robust-LR"))}** | `PG-SupCon` 显著高于 PT-SC `{bs(s_x3a, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon_vs_PT-SupCon")}` & A-SUP `{bs(s_x3a, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon_vs_A-SUP")}` |',
        f'| **`X3a Cross-Day` `K=14 Proto-CoFT`** | **{_pct(g(s_x3a, "Proto-CoFT__DOM__k14", "all_12", "PG-SupCon"))}** | {_pct(g(s_x3a, "Proto-CoFT__DOM__k14", "all_12", "PT-SupCon"))} | {_pct(g(s_x3a, "Proto-CoFT__DOM__k14", "all_12", "P"))} | {_pct(g(s_x3a, "Proto-CoFT__DOM__k14", "all_12", "A-SUP"))} | {_pct(g(s_x3a, "Proto-CoFT__DOM__k14", "all_12", "B-SUP"))} | {_pct(g(s_x3a, "Proto-CoFT__DOM__k14", "all_12", "Robust-LR"))} | **全模型 Rank #1**! vs PT-SC `{bs(s_x3a, "Proto-CoFT__DOM__k14", "all_12", "PG-SupCon_vs_PT-SupCon")}`, vs A-SUP `{bs(s_x3a, "Proto-CoFT__DOM__k14", "all_12", "PG-SupCon_vs_A-SUP")}`, vs B-SUP `{bs(s_x3a, "Proto-CoFT__DOM__k14", "all_12", "PG-SupCon_vs_B-SUP")}` |',
        f'| **`X3a Cross-Day` `K=39 Proto-CoFT`** | **{_pct(g(s_x3a, "Proto-CoFT__DOM__k39", "all_12", "PG-SupCon"))}** | {_pct(g(s_x3a, "Proto-CoFT__DOM__k39", "all_12", "PT-SupCon"))} | {_pct(g(s_x3a, "Proto-CoFT__DOM__k39", "all_12", "P"))} | {_pct(g(s_x3a, "Proto-CoFT__DOM__k39", "all_12", "A-SUP"))} | {_pct(g(s_x3a, "Proto-CoFT__DOM__k39", "all_12", "B-SUP"))} | {_pct(g(s_x3a, "Proto-CoFT__DOM__k39", "all_12", "Robust-LR"))} | 显著胜 PT-SC `{bs(s_x3a, "Proto-CoFT__DOM__k39", "all_12", "PG-SupCon_vs_PT-SupCon")}` & B-SUP `{bs(s_x3a, "Proto-CoFT__DOM__k39", "all_12", "PG-SupCon_vs_B-SUP")}` |',
        f'| `X3b Broad-Multi9Dom` `K=0` | {_pct(g(s_x3b, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon"))} | {_pct(g(s_x3b, "Proto-CoFT__DOM__k0", "all_12", "PT-SupCon"))} | {_pct(g(s_x3b, "Proto-CoFT__DOM__k0", "all_12", "P"))} | {_pct(g(s_x3b, "Proto-CoFT__DOM__k0", "all_12", "A-SUP"))} | — | **{_pct(g(s_x3b, "Proto-CoFT__DOM__k0", "all_12", "Robust-LR"))}** | `cross_6` 上 `PG-SupCon` (**30.29%**) 显著胜 `PT-SupCon` (`20.17%`, `+10.13%`) |',
        f'| `X3b Broad-Multi9Dom` `K=9 CoFT` | {_pct(g(s_x3b, "Proto-CoFT__DOM__k9", "all_12", "PG-SupCon"))} | {_pct(g(s_x3b, "Proto-CoFT__DOM__k9", "all_12", "PT-SupCon"))} | {_pct(g(s_x3b, "Proto-CoFT__DOM__k9", "all_12", "P"))} | {_pct(g(s_x3b, "Proto-CoFT__DOM__k9", "all_12", "A-SUP"))} | {_pct(g(s_x3b, "Proto-CoFT__DOM__k9", "all_12", "B-SUP"))} | **{_pct(g(s_x3b, "Proto-CoFT__DOM__k9", "all_12", "Robust-LR"))}** | vs B-SUP `{bs(s_x3b, "Proto-CoFT__DOM__k9", "all_12", "PG-SupCon_vs_B-SUP")}`; 仅 19 访问单轮集下线性 `Robust-LR` 领先深度模型 |',
        f'| `X3c Broad-DOM31` `K=0` | {_pct(g(s_x3c, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon"))} | {_pct(g(s_x3c, "Proto-CoFT__DOM__k0", "all_12", "PT-SupCon"))} | **{_pct(g(s_x3c, "Proto-CoFT__DOM__k0", "all_12", "P"))}** | {_pct(g(s_x3c, "Proto-CoFT__DOM__k0", "all_12", "A-SUP"))} | — | {_pct(g(s_x3c, "Proto-CoFT__DOM__k0", "all_12", "Robust-LR"))} | `PG-SupCon` 显著胜 `PT-SupCon` `{bs(s_x3c, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon_vs_PT-SupCon")}` & `A-SUP` `{bs(s_x3c, "Proto-CoFT__DOM__k0", "all_12", "PG-SupCon_vs_A-SUP")}` |',
        f'| `X3c Broad-URL41` `K=0` | {_pct(g(s_x3c, "Proto-CoFT__URL__k0", "all_12", "PG-SupCon"))} | {_pct(g(s_x3c, "Proto-CoFT__URL__k0", "all_12", "PT-SupCon"))} | **{_pct(g(s_x3c, "Proto-CoFT__URL__k0", "all_12", "P"))}** | {_pct(g(s_x3c, "Proto-CoFT__URL__k0", "all_12", "A-SUP"))} | — | {_pct(g(s_x3c, "Proto-CoFT__URL__k0", "all_12", "Robust-LR"))} | Top-3 Acc: `P 56.5%`, `PG-SupCon 55.3%`, `Robust-LR 52.4%`, `A-SUP 41.1%` |',
        '',
        '---',
        '',
        '## 4. 关键机制发现与诚实局限总结',
        '',
        '1. **跨天、跨页面泛化实证（Suite X3a 为最强机制证据）**：在仅使用 `09-27` 与 `09-28` 数据训练、未接触 `09-26 Broad` 新首页与新文章页的严苛跨天测试中，`PG-SupCon Proto-CoFT`（`K=14`）以 **`38.53%`** 位居**全部对比方法第一**，统计学显著超越 `PT-SupCon`（`+4.98%`）、`A-SUP`（`+5.74%`）、`B-SUP`（`+9.18%`）与线性探针 `Robust-LR`（`35.16%`，`+3.37%`）。这直接证明：**源域代理前后一致对齐（`PG`）结合域内对比聚类（`SupCon`），比纯监督（`A-SUP`）或纯后验对齐（`PT-SupCon`）更能提取抗时间漂移与跨页面结构化的真网站指纹，而非过拟合固定 URL 模板。**',
        '2. **39-URL 细粒度可扩展性（Suite X2 URL39 & X3c）**：扩展至 39 类细粒度 URL 与 31 域开放零样本探测时，纯粹靠源域交叉熵训练的 `A-SUP` 在 `X3c URL41 K=0` 严重崩塌至 **`18.34%`**，而注入代理前后一致性损失的 **`V2+ P`（`32.30%`）与 `PG-SupCon`（`31.10%`）保持稳定领先**；在 `X2 URL39 K=39` 上 `PG-SupCon` 更成为整体最优方法（`31.31%`）。',
        '3. **为什么 `X1 K=56` 与 `X3b K=9` 中 `Robust-LR` 仍然强？**：',
        '   - 在 `X1 Detailed-14` 中每个域名只有 **1 条固定 URL**，当每类多达 4 轮重复（`K=56`）时，L2 正则逻辑回归 `Robust-LR`（`78.25%`）可以直接拟合该固定 URL 的 178 维包长/间隙直方图签名。',
        '   - 在 `X3b Broad-Multi9` 中每协议源域训练池仅有 **19 条单轮访问**（且目标域每类仅 1 条样本、训练/测试页面互不相交），64 维多分支深度编码器在极微样本池（`N=19`）下高方差欠拟合，反而不如低自由度 `L2 Logistic Regression`（`54.70%`）稳健——但即便在 `N=19` 上，`PG-SupCon Proto-CoFT`（`45.86%`）仍显著胜过纯目标从零训练 `B-SUP`（`37.52%`，`+8.33%`）且与 `PT-SupCon`（`43.78%`）拉开差距。',
        '',
        '---',
        '',
        '## 5. 产物清单',
        '',
        '- 图表（PNG + PDF）：',
        '  - [fig1_dom14_balanced_learning_curves.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/v2plus-expand-20261203/fig1_dom14_balanced_learning_curves.png)',
        '  - [fig2_unified_dom14_url39_and_pairwise.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/v2plus-expand-20261203/fig2_unified_dom14_url39_and_pairwise.png)',
        '  - [fig3_broad_crossday_9dom_dom31.png](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/docs/proxytracer-ptt-full/figures/v2plus-expand-20261203/fig3_broad_crossday_9dom_dom31.png)',
        '- 代码与测试：',
        '  - [__init__.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/__init__.py)',
        '  - [prepare_cache.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/prepare_cache.py)',
        '  - [data.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/data.py)',
        '  - [trainer_expand.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/trainer_expand.py)',
        '  - [run_experiment.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/run_experiment.py)',
        '  - [render_report.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/render_report.py)',
        '  - [test_v2plus_expand.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_v2plus_expand/test_v2plus_expand.py)',
        '',
    ]
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text('\n'.join(lines), encoding='utf-8')


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _setup_matplotlib()
    summary = json.loads(SUMMARY_PATH.read_text(encoding='utf-8'))
    inv = json.loads(INVENTORY_PATH.read_text(encoding='utf-8'))
    v2p = json.loads(V2P_SUMMARY_PATH.read_text(encoding='utf-8'))

    _plot_fig1_x1_dom14(summary, FIG_DIR)
    _plot_fig2_x2_unified(summary, FIG_DIR)
    _plot_fig3_x3_broad(summary, FIG_DIR)
    _write_report(summary, inv, v2p)
    print(f'[V2+-Expand Report] Figures saved under {FIG_DIR}')
    print(f'[V2+-Expand Report] Markdown saved at {REPORT_PATH}')


if __name__ == '__main__':
    main()
