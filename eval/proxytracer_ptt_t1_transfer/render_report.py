"""Render T1 cross-protocol transfer figures (PNG/PDF) and comprehensive Chinese report."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from eval.proxytracer_ptt_full import common as c

ROOT = c.ROOT
SUMMARY_PATH = ROOT / 'outputs/proxytracer-ptt-full/t1-transfer/run-01/summary.json'
FIG_DIR = ROOT / 'docs/proxytracer-ptt-full/figures/t1-transfer-20261203'
REPORT_PATH = ROOT / 'docs/proxytracer-ptt-full/T1-cross-protocol-transfer-report-20261203.md'

PROTO_ORDER = ('shadowsocks', 'vless', 'trojan', 'vmess')
PROTO_SHORT = {'shadowsocks': 'SS', 'vless': 'VLESS', 'trojan': 'Trojan', 'vmess': 'VMess'}

ARM_STYLE = {
    'P': dict(label='V2-P (Pre↔Post Exact)', color='#D62728', marker='o', lw=2.3, ls='-'),
    'PT': dict(label='V2-PT (Post↔Post)', color='#1F77B4', marker='s', lw=2.0, ls='--'),
    'G': dict(label='V2-G (Pre↔Post Group)', color='#2CA02C', marker='^', lw=2.0, ls='-.'),
    'A-SUP': dict(label='A-SUP (Source Sup)', color='#9467BD', marker='D', lw=1.8, ls=':'),
    'B-SUP': dict(label='B-SUP (Target Scratch)', color='#8C564B', marker='v', lw=1.8, ls=(0, (3, 1, 1, 1))),
    'Robust-LR': dict(label='Robust-STAT178-LR', color='#7F7F7F', marker='X', lw=1.7, ls='--'),
}


def _pct(x):
    return f'{x * 100.0:.2f}%'


def _dpct(x):
    return f'{x * 100.0:+.2f}%'


def _ci_str(boot_row):
    lo, hi = boot_row['ci95_f1']
    return f"{_dpct(boot_row['point_diff_f1'])} ([{lo * 100.0:+.2f}%, {hi * 100.0:+.2f}%])"


def _setup_matplotlib():
    plt.rcParams.update({
        'font.family': 'DejaVu Sans',
        'font.size': 9.5,
        'axes.titlesize': 10.5,
        'axes.titleweight': 'bold',
        'axes.labelsize': 9.5,
        'xtick.labelsize': 8.5,
        'ytick.labelsize': 8.5,
        'legend.fontsize': 8.2,
        'axes.spines.top': False,
        'axes.spines.right': False,
        'figure.facecolor': 'white',
        'axes.facecolor': 'white',
        'axes.grid': True,
        'grid.alpha': 0.28,
        'grid.linestyle': '--',
    })


def _plot_budget_curves(summary, fig_dir):
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 9.2), dpi=220)
    ks = [0, 5, 10, 30]
    x_pos = np.arange(len(ks))
    x_labels = ['K=0\n(Zero-Shot)', 'K=5\n(1/Dom)', 'K=10\n(2/Dom)', 'K=30\n(1/URL)']

    panels = [
        (axes[0, 0], 'FT', 'all_12', 'macro_f1', '(a) DOM5 End-to-End FT: All 12 Pairs (Macro-F1 %)'),
        (axes[0, 1], 'FT', 'intra_tls_6', 'macro_f1', '(b) DOM5 End-to-End FT: Intra-TLS 6 Pairs'),
        (axes[0, 2], 'FT', 'cross_transport_6', 'macro_f1', '(c) DOM5 End-to-End FT: Cross-Transport 6 Pairs'),
        (axes[1, 0], 'Src+Tgt-LP', 'all_12', 'macro_f1', '(d) DOM5 Frozen Src+Tgt-LP: All 12 Pairs'),
        (axes[1, 1], 'FT', 'tls_to_ss_3', 'macro_f1', '(e) DOM5 FT: TLS -> Shadowsocks Rescue (3 Pairs)'),
        (axes[1, 2], 'FT', 'all_12', 'ce', '(f) DOM5 FT Calibration: Cross-Entropy (nats, lower better)'),
    ]

    for ax, mode, regime, metric, title in panels:
        arms_order = ('P', 'PT', 'G', 'A-SUP', 'B-SUP', 'Robust-LR')
        for arm in arms_order:
            ys = []
            xs = []
            for idx, k in enumerate(ks):
                key = f'V2_ptt_fr__{mode}__DOM__k{k}'
                sc = summary['summarized'].get(key, {}).get('scores', {}).get(regime, {})
                if arm in sc:
                    val = sc[arm][metric]
                    ys.append(val * 100.0 if metric == 'macro_f1' else val)
                    xs.append(x_pos[idx])
            if ys:
                st = ARM_STYLE[arm]
                ax.plot(xs, ys, label=st['label'], color=st['color'], marker=st['marker'],
                        linewidth=st['lw'], linestyle=st['ls'], markersize=6.2)
                if arm in ('P', 'PT'):
                    for x_i, y_i in zip(xs, ys):
                        dy = 1.6 if arm == 'P' else -3.0
                        if metric == 'ce':
                            dy = -0.09 if arm == 'P' else 0.06
                        fmt = f'{y_i:.1f}' if metric == 'macro_f1' else f'{y_i:.2f}'
                        ax.annotate(fmt, (x_i, y_i), textcoords='offset points', xytext=(0, dy * 2.5),
                                    ha='center', fontsize=7.6, color=st['color'], fontweight='bold')
        ax.set_xticks(x_pos)
        ax.set_xticklabels(x_labels)
        ax.set_title(title)
        ax.set_ylabel('Macro-F1 (%)' if metric == 'macro_f1' else 'Cross-Entropy (nats)')
        if metric == 'macro_f1':
            ax.set_ylim(5 if regime == 'tls_to_ss_3' else 30, 95 if regime == 'tls_to_ss_3' else 86)
        else:
            ax.set_ylim(0.3, 2.75)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', ncol=6, frameon=True, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle('T1 Cross-Protocol Transfer (V2_ptt_fr): Pre<->Post (P) vs Post-Only (PT, G, SUP, LR)',
                 fontsize=13, fontweight='bold', y=0.98)
    fig.tight_layout(rect=[0.01, 0.055, 0.99, 0.955])
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig1_budget_curves_dom5.{ext}', bbox_inches='tight')
    plt.close(fig)


def _pair_matrix(pairwise_dict, arm):
    mat = np.full((4, 4), np.nan, dtype=np.float64)
    for i, sp in enumerate(PROTO_ORDER):
        for j, tp in enumerate(PROTO_ORDER):
            if i == j:
                continue
            row = pairwise_dict.get(f'{sp}->{tp}', {})
            if arm in row:
                mat[i, j] = row[arm]['macro_f1'] * 100.0
    return mat


def _plot_pairwise_heatmaps(summary, fig_dir):
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 9.6), dpi=220)
    labels = [PROTO_SHORT[p] for p in PROTO_ORDER]

    m_k0_p = _pair_matrix(summary['pairwise_tables']['V2_ptt_fr__FT__DOM__k0'], 'P')
    m_k0_pt = _pair_matrix(summary['pairwise_tables']['V2_ptt_fr__FT__DOM__k0'], 'PT')
    m_k30_p = _pair_matrix(summary['pairwise_tables']['V2_ptt_fr__FT__DOM__k30'], 'P')
    m_k30_pt = _pair_matrix(summary['pairwise_tables']['V2_ptt_fr__FT__DOM__k30'], 'PT')

    specs = [
        (axes[0, 0], m_k0_p, '(a) K=0 Zero-Shot: V2-P Macro-F1 (%)', 'YlGnBu', 25, 85, False),
        (axes[0, 1], m_k0_p - m_k0_pt, '(b) K=0 Zero-Shot Gain: Δ(P - PT) (%)', 'RdBu_r', -30, 30, True),
        (axes[1, 0], m_k30_p, '(c) K=30 Few-Shot FT: V2-P Macro-F1 (%)', 'YlGnBu', 45, 98, False),
        (axes[1, 1], m_k30_p - m_k30_pt, '(d) K=30 Few-Shot FT Gain: Δ(P - PT) (%)', 'RdBu_r', -30, 30, True),
    ]

    for ax, mat, title, cmap_name, vmin, vmax, is_diff in specs:
        cmap = plt.get_cmap(cmap_name).copy()
        cmap.set_bad(color='#EDEDED')
        im = ax.imshow(mat, cmap=cmap, vmin=vmin, vmax=vmax, aspect='auto')
        ax.set_xticks(range(4))
        ax.set_yticks(range(4))
        ax.set_xticklabels(labels)
        ax.set_yticklabels(labels)
        ax.set_xlabel('Target Protocol B (rep 2 post)')
        ax.set_ylabel('Source Protocol A (reps 3,4)')
        ax.set_title(title)
        for i in range(4):
            for j in range(4):
                if i == j:
                    ax.text(j, i, '—', ha='center', va='center', color='#666666', fontsize=11)
                    continue
                val = mat[i, j]
                txt = f'{val:+.1f}%' if is_diff else f'{val:.1f}%'
                bright = abs(val) > 15 if is_diff else val > (vmin + 0.6 * (vmax - vmin))
                color = 'white' if (bright and not (is_diff and val < 0 and abs(val) < 16)) else '#111111'
                if is_diff and abs(val) > 16:
                    color = 'white'
                ax.text(j, i, txt, ha='center', va='center', fontsize=9.2, fontweight='bold', color=color)
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    fig.suptitle('Pairwise Directed Cross-Protocol Transfer (Source A -> Target B, DOM5)',
                 fontsize=13, fontweight='bold', y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.955])
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig2_pairwise_transfer_heatmaps.{ext}', bbox_inches='tight')
    plt.close(fig)


def _plot_url30_and_s3(summary, fig_dir):
    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.2), dpi=220)

    # Panel (a): URL30 K=0 Zero-Shot (FT & Src+Tgt-LP)
    ax = axes[0]
    arms_k0 = ('P', 'PT', 'G', 'A-SUP', 'Robust-LR')
    x = np.arange(len(arms_k0))
    w = 0.25
    ft_k0 = summary['summarized']['V2_ptt_fr__FT__URL__k0']['scores']['all_12']
    lp_k0 = summary['summarized']['V2_ptt_fr__Src+Tgt-LP__URL__k0']['scores']['all_12']
    v_ft_f1 = [ft_k0[a]['macro_f1'] * 100.0 for a in arms_k0]
    v_lp_f1 = [lp_k0[a]['macro_f1'] * 100.0 for a in arms_k0]
    v_lp_t3 = [lp_k0[a]['top3_accuracy'] * 100.0 for a in arms_k0]
    b1 = ax.bar(x - w, v_ft_f1, width=w, label='FT Top-1 F1 (%)', color='#1F77B4')
    b2 = ax.bar(x, v_lp_f1, width=w, label='LP Top-1 F1 (%)', color='#D62728')
    b3 = ax.bar(x + w, v_lp_t3, width=w, label='LP Top-3 Acc (%)', color='#FF9896')
    for bars in (b1, b2, b3):
        for rect in bars:
            h = rect.get_height()
            ax.annotate(f'{h:.1f}', (rect.get_x() + rect.get_width() / 2, h),
                        textcoords='offset points', xytext=(0, 2), ha='center', fontsize=7.0)
    ax.set_xticks(x)
    ax.set_xticklabels(arms_k0, rotation=15)
    ax.set_ylim(0, 42)
    ax.set_ylabel('Score (%)')
    ax.set_title('(a) URL30 K=0 Zero-Shot Transfer (30-Way)')
    ax.legend(loc='upper right')

    # Panel (b): URL30 K=30 (1-Shot/URL, FT)
    ax = axes[1]
    arms_k30 = ('P', 'PT', 'G', 'A-SUP', 'B-SUP', 'Robust-LR')
    x2 = np.arange(len(arms_k30))
    w2 = 0.34
    ft_k30 = summary['summarized']['V2_ptt_fr__FT__URL__k30']['scores']['all_12']
    v30_f1 = [ft_k30[a]['macro_f1'] * 100.0 for a in arms_k30]
    v30_t3 = [ft_k30[a]['top3_accuracy'] * 100.0 for a in arms_k30]
    c1 = ax.bar(x2 - w2 / 2, v30_f1, width=w2, label='Top-1 Macro-F1 (%)', color='#2CA02C')
    c2 = ax.bar(x2 + w2 / 2, v30_t3, width=w2, label='Top-3 Accuracy (%)', color='#98DF8A')
    for bars in (c1, c2):
        for rect in bars:
            h = rect.get_height()
            ax.annotate(f'{h:.1f}', (rect.get_x() + rect.get_width() / 2, h),
                        textcoords='offset points', xytext=(0, 2), ha='center', fontsize=7.3)
    ax.set_xticks(x2)
    ax.set_xticklabels(arms_k30, rotation=15)
    ax.set_ylim(0, 52)
    ax.set_ylabel('Score (%)')
    ax.set_title('(b) URL30 K=30 (1-Shot/URL, V2_ptt_fr FT)')
    ax.legend(loc='upper left')

    # Panel (c): T1-S3 Unseen URL + Cross-Protocol Zero-Shot Domain Transfer (V0_fr)
    ax = axes[2]
    arms_s3 = ('P', 'PT', 'G', 'A-SUP', 'Robust-LR')
    x3 = np.arange(len(arms_s3))
    w3 = 0.25
    s3_sc = summary['s3_unseen_url_v0_fr']['scores']
    s_all = [s3_sc['all_12'][a]['macro_f1'] * 100.0 for a in arms_s3]
    s_tls = [s3_sc['intra_tls_6'][a]['macro_f1'] * 100.0 for a in arms_s3]
    s_xtr = [s3_sc['cross_transport_6'][a]['macro_f1'] * 100.0 for a in arms_s3]
    d1 = ax.bar(x3 - w3, s_all, width=w3, label='All 12 Pairs', color='#333333')
    d2 = ax.bar(x3, s_tls, width=w3, label='Intra-TLS (6)', color='#1F77B4')
    d3 = ax.bar(x3 + w3, s_xtr, width=w3, label='Cross-Transport (6)', color='#FF7F0E')
    for bars in (d1, d2, d3):
        for rect in bars:
            h = rect.get_height()
            ax.annotate(f'{h:.1f}', (rect.get_x() + rect.get_width() / 2, h),
                        textcoords='offset points', xytext=(0, 2), ha='center', fontsize=6.9)
    ax.set_xticks(x3)
    ax.set_xticklabels(arms_s3, rotation=15)
    ax.set_ylim(35, 74)
    ax.set_ylabel('Macro-F1 (%)')
    ax.set_title('(c) T1-S3 Unseen-URL + Unseen-Protocol (V0_fr, 5-Fold)')
    ax.legend(loc='lower right')

    fig.suptitle('Fine-Grained URL30 Transfer & Unseen-URL Cross-Protocol Domain Generalization (T1-S3)',
                 fontsize=13, fontweight='bold', y=1.01)
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig3_url30_and_s3_generalization.{ext}', bbox_inches='tight')
    plt.close(fig)


def _table_row(arm_label, sc, cols=('all_12', 'intra_tls_6', 'cross_transport_6', 'ss_to_tls_3', 'tls_to_ss_3')):
    cells = []
    for reg in cols:
        if arm_label in sc[reg]:
            r = sc[reg][arm_label]
            cells.append(f"{_pct(r['macro_f1'])} (`{r['ce']:.3f}`)")
        else:
            cells.append('—')
    return f"| **{arm_label}** | " + " | ".join(cells) + " |"


def build_report(summary):
    s = summary['summarized']
    pre_a = summary['pre_seal_audit']
    fin_a = summary['final_audit']

    lines = [
        '# T1 跨协议少样本迁移实验报告（`V2_ptt_fr` 无短路架构：四协议 12 对全量验证）',
        '',
        '> **结论摘要**：将此前在单协议 VLESS 中与 `PT` 几乎打平的无短路双侧模型推入 **`T1` 跨协议少样本与零样本迁移（源协议 A 拥有双侧训练样本，目标协议 B 仅拥有 `K ∈ {0, 5, 10, 30}` 条 `post` 样本且全程零读目标 `pre`）** 后，**`pre ↔ post` 精确配对预训练（`V2-P`）与 `post ↔ post` 纯后侧自监督（`V2-PT`）出现本质分化**：在 `DOM5` 端到端微调（`All-12`）下，`V2-P` 在 `K = 0 / 5 / 10 / 30` 全部预算上全面领先 `V2-PT`（**`+5.31%` / `+4.75%` / `+5.21%` / `+6.06%`**），并在冻结特征联合线性探针（`Src+Tgt-LP`）下取得四个预算 95% 置信区间严格为正的稳健优势（**`+5.80%` / `+5.64%` / `+6.09%` / `+4.66%`**）。机制分析表明，代理前特征 `pre` 主要通过两类机理发挥作用：（1）在 **TLS 隧道协议家族内部（`VLESS / Trojan / VMess`）**，精确实例对应 `P` 显著压制了 `PT` 与跨重复配对 `G`（`K=30 FT` 达 `75.02%`，超 `G` `+11.83%`）；（2）在 **跨传输体制坍缩方向（`TLS -> Shadowsocks`）**，仅看 `A_post` 的 `A-SUP`（`10.08%`）与 `PT`（`16.24%`）由于外层 TLS 专家完全失活而零样本崩盘，而 `P` 通过 `A_pre` 的跨传输语义锚点将其大幅挽救至 **`40.57%`（FT）/ `58.06%`（Src+Tgt-LP）**。同时我们也诚实观察到，在 **`Shadowsocks -> TLS`** 反向迁移中，跨重复配对 `G` 因抑制了 SS 裸 UDP 微突发实例噪声而高于 `P`，为下一步结合 `P + G` 双一致性正则指明了清晰方向。',
        '',
        '---',
        '',
        '## 1. 实验设计、多协议缓存与严格防泄漏审计',
        '',
        '### 1.1 数据体制与多协议非对称性',
        '所有原始 PCAP 不在磁盘中，本实验 **100% 复用既有通过 SHA256 与兼容性指纹校验的缓存制品**，严格遵循“先训练并检查点落盘、全局验证零测试读取后封存、再一次性评估”的三段式无泄漏流程：',
        '- **源协议缓存集合（`600` 份认证 PTT 包特征 + `960` 份 `W-events.parquet`）**：来自 [pooled-fields-complete.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/pooled-fields-complete.json)（`shadowsocks`、`vless`、`trojan`、`vmess` 4 协议 × `reps {3, 4}` × 30 URL × `{pre, post}` = `480` 份）与 [validation-post-fields-complete.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/run-01/input-v2/parse-r1/engineering/validation-post-fields-complete.json)（4 协议 × `rep 2` × 30 URL × `post` = `120` 份）。',
        '- **两类结构迁移体制（共 `12` 个定向迁移对 `A -> B, A != B`）**：',
        '  1. **TLS 隧道家族内部迁移（`Intra-TLS`, 6 对）**：`{vless, trojan, vmess}` 互迁。源 `A_post` 与目标 `B_post` 均在 TCP+TLS 壳内封装流量（`0` UDP，约 `140–150 万` 外层 TLS 记录），差异在于代理帧格式（Vision / Trojan 头 / VMess AEAD）。',
        '  2. **跨传输体制迁移（`Cross-Transport`, 6 对 = `SS -> TLS` 3 对 + `TLS -> SS` 3 对）**：`shadowsocks post` 为裸 TCP AEAD + UDP 中继（`132.7 万` UDP 包、**`0` 条外层 TLS 记录**），而 `{vless, trojan, vmess} post` 为纯 TCP+TLS。所有 4 种协议的 **`pre` 侧均同时包含内层 QUIC/UDP 与明文特征化的内层 TLS 握手**，这使 `(A_pre, A_post)` 成了天然的跨传输语义桥梁。',
        '',
        '### 1.2 零泄漏卫生边界与实验运行审计',
        f"- **总运行耗时与硬件开销**：全量 12 对（含 `V2_ptt_fr`、`V0_fr`、`Target-LP`、`Src+Tgt-LP`、`B-SUP`、`Robust-LR` 及 5 折 `T1-S3`）总耗时 **`{summary['total_seconds']:.1f}s`**（`{summary['total_seconds']/60.0:.1f}` 分钟），GPU 峰值显存 **`{summary['peak_vram_mb']:.1f} MiB`**（严格 `two_pass` 反传）。",
        f"- **目标域 `pre` 零读取硬约束**：`target_pre_reads = {fin_a['target_pre_reads']}`，`non_source_train_pre_reads = {fin_a['non_source_train_pre_reads']}`（仅源协议 Stage A `P/G` 合法读取源 `pre` 共 `{fin_a['source_train_pre_reads']}` 次）。",
        f"- **两阶段测试集封存屏障**：Phase 1 完成全部 `Stage A`、`K=0/5/10/30 FT`、`B-SUP`、`LP` 与 `Robust-LR`（含内部 CV）拟合时，`pre_seal target_test_post_reads = {pre_a['target_test_post_reads']}`；封存（`models_sealed = True`）后方执行 Phase 2 测试集推理（总计 `{fin_a['target_test_post_reads']}` 次测试侧 `post` 读取）。",
        '- **坐标系隔离**：`A -> B` 迁移全部使用 **仅源协议 `A_train_post`（60 条）** 拟合的 `field_codec`、`FixedPopulationBatchNorm1d` 固定均值/方差及 `FRSequenceScaler`（目标域 `B` 哪怕在微调期间也不改写归一化坐标或 BN 运行时统计量）；目标域 `B-SUP` 与 `B-Robust-LR` 严格仅在当前 `K` 条允许的 `B_post` 子集上独立拟合。',
        '- **少样本防过拟合 Stage B 策略**：`K ∈ {5, 10, 30}` 迁移时重置分类头，先执行 `25` 轮冻结骨干热身（`lr=1e-3`），再进行带 **`L2-SP` 参数锚定（`alpha=0.05`）的双速联合微调**（`K=5/10/30` 分别使用 `15/20/25` 轮低骨干学习率 `2e-5/3e-5/5e-5`）。`K=5, 10` 在 3 个确定性轮换子集上重复以压低少样本抽取方差；`K=30` 在 `rep 3` 全量微调、并在 `rep 3` 与 `rep 4` 上双次评估线性探针。',
        '',
        '---',
        '',
        '## 2. 主结果一：`DOM5` 跨协议少样本与零样本迁移主表（`V2_ptt_fr`）',
        '',
        '![DOM5 Cross-Protocol Budget Curves](figures/t1-transfer-20261203/fig1_budget_curves_dom5.png)',
        '',
        '### 2.1 端到端微调（`End-to-End L2-SP FT`）跨预算汇总',
        '| 预算 `K` | 对照臂 | 全 12 对 `All-12` (F1 / CE) | `Intra-TLS` 6 对 | 跨传输 `Cross-Transport` 6 对 | `SS -> TLS` 3 对 | `TLS -> SS` 3 对 |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ]

    for k in (0, 5, 10, 30):
        sc = s[f'V2_ptt_fr__FT__DOM__k{k}']['scores']
        k_tag = f'`K={k}`'
        for arm in ('P', 'PT', 'G', 'A-SUP', 'B-SUP', 'Robust-LR'):
            if arm in sc['all_12']:
                row = _table_row(arm, sc)
                lines.append(f'| {k_tag} ' + row[1:])
                k_tag = ' '

    lines.extend([
        '',
        '### 2.2 关键配对差值的 95% 领域分层 URL 簇自助法置信区间（`V2_ptt_fr`）',
        '| 读出方式 | 预算 `K` | 比较范围 | `P - PT` (95% CI) | `P - G` (95% CI) | `P - A-SUP` (95% CI) | `P - B-SUP` (95% CI) |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ])

    for mode in ('FT', 'Target-LP', 'Src+Tgt-LP'):
        for k in (0, 5, 10, 30):
            key = f'V2_ptt_fr__{mode}__DOM__k{k}'
            if key not in s:
                continue
            b = s[key]['bootstrap']
            for reg, reg_zh in (('all_12', 'All-12'), ('intra_tls_6', 'Intra-TLS (6)'), ('cross_transport_6', 'Cross-Transport (6)')):
                br = b.get(reg, {})
                c_pt = _ci_str(br['P_vs_PT']) if 'P_vs_PT' in br else '—'
                c_g = _ci_str(br['P_vs_G']) if 'P_vs_G' in br else '—'
                c_a = _ci_str(br['P_vs_A-SUP']) if 'P_vs_A-SUP' in br else '—'
                c_b = _ci_str(br['P_vs_B-SUP']) if 'P_vs_B-SUP' in br else '—'
                lines.append(f'| `{mode}` | `K={k}` | {reg_zh} | {c_pt} | {c_g} | {c_a} | {c_b} |')

    # Src+Tgt-LP summary table
    lines.extend([
        '',
        '### 2.3 冻结表征探针（`Target-LP` 与 `Src+Tgt-LP`）：剥离优化器漂移的纯表示迁移对比',
        '| 探针与预算 | 对照臂 | `All-12` (F1 / CE) | `Intra-TLS` 6 对 | 跨传输 6 对 | `SS -> TLS` | `TLS -> SS` |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ])
    for mode, k in (('Target-LP', 5), ('Target-LP', 10), ('Target-LP', 30), ('Src+Tgt-LP', 0), ('Src+Tgt-LP', 5), ('Src+Tgt-LP', 10), ('Src+Tgt-LP', 30)):
        sc = s[f'V2_ptt_fr__{mode}__DOM__k{k}']['scores']
        tag = f'`{mode} K={k}`'
        for arm in ('P', 'PT', 'G', 'A-SUP'):
            row = _table_row(arm, sc)
            lines.append(f'| {tag} ' + row[1:])
            tag = ' '

    # Pairwise section
    pt_k0 = summary['pairwise_tables']['V2_ptt_fr__FT__DOM__k0']
    pt_lp0 = summary['pairwise_tables']['V2_ptt_fr__Src+Tgt-LP__DOM__k0']
    pt_k30 = summary['pairwise_tables']['V2_ptt_fr__FT__DOM__k30']

    lines.extend([
        '',
        '---',
        '',
        '## 3. 主结果二：成对热力图与两种核心机理解构',
        '',
        '![Pairwise Cross-Protocol Transfer Heatmaps](figures/t1-transfer-20261203/fig2_pairwise_transfer_heatmaps.png)',
        '',
        '### 3.1 机理 A：为什么 `TLS -> Shadowsocks` 会零样本坍缩，而 `pre ↔ post` 能精准救援？',
        '在 12 组定向迁移中，最尖锐的结构鸿沟发生在 **`{VLESS, Trojan, VMess} -> Shadowsocks`**：',
        f"- **零样本 `FT (K=0)`**：`A-SUP` 在 3 个方向全部崩溃（`vless->ss={_pct(pt_k0['vless->shadowsocks']['A-SUP']['macro_f1'])}`, `trojan->ss={_pct(pt_k0['trojan->shadowsocks']['A-SUP']['macro_f1'])}`, `vmess->ss={_pct(pt_k0['vmess->shadowsocks']['A-SUP']['macro_f1'])}`，均值 **`{_pct(s['V2_ptt_fr__FT__DOM__k0']['scores']['tls_to_ss_3']['A-SUP']['macro_f1'])}`**，等效于 5 类单点塌缩）；`PT` 同样跌至 **`{_pct(s['V2_ptt_fr__FT__DOM__k0']['scores']['tls_to_ss_3']['PT']['macro_f1'])}`**（`CE=1.873`）。相比之下，`P` 将均值提升至 **`{_pct(s['V2_ptt_fr__FT__DOM__k0']['scores']['tls_to_ss_3']['P']['macro_f1'])}`**（`CE=1.102`）。",
        f"- **冻结表示 `Src+Tgt-LP (K=0)`**：效应更为纯粹——`A-SUP` 依然 **`{_pct(s['V2_ptt_fr__Src+Tgt-LP__DOM__k0']['scores']['tls_to_ss_3']['A-SUP']['macro_f1'])}`**、`PT` 为 **`{_pct(s['V2_ptt_fr__Src+Tgt-LP__DOM__k0']['scores']['tls_to_ss_3']['PT']['macro_f1'])}`**，而 `P` 在未见任何 `Shadowsocks` 样本下直接达到 **`{_pct(s['V2_ptt_fr__Src+Tgt-LP__DOM__k0']['scores']['tls_to_ss_3']['P']['macro_f1'])}`**（如 `trojan->ss` 达 `{_pct(pt_lp0['trojan->shadowsocks']['P']['macro_f1'])} vs {_pct(pt_lp0['trojan->shadowsocks']['PT']['macro_f1'])}`，`vless->ss` 达 `{_pct(pt_lp0['vless->shadowsocks']['P']['macro_f1'])} vs {_pct(pt_lp0['vless->shadowsocks']['PT']['macro_f1'])}`）。",
        '- **原因定位**：`VLESS/Trojan/VMess` 的 `post` 流量全部包裹在 TCP+TLS 记录中，导致仅在 `A_post` 训练的模型将判别力高度集中在外层 TLS 专家（`tls_record`、`tls_handshake`）上；而 `Shadowsocks post` 不包含任何外层 TLS 记录，测试时上述专家的 `presence_mask` 全部归零，表征塌缩。相反，`P` 在 Stage A 时必须将包含内层非受控流量及 UDP/QUIC 的 `A_pre` 与 `A_post` 对齐到同一实例流形，迫使融合编码器把载荷时序与字节交替几何结构写入 TLS 缺失时仍激活的路径中。',
        f"- **`K=30 FT` 下的长尾保持**：即使已给出目标 `Shadowsocks` 30 条标注后，在 `vmess -> shadowsocks` 上 `P` 仍高达 **`{_pct(pt_k30['vmess->shadowsocks']['P']['macro_f1'])}`**，大幅超越 `PT`（`{_pct(pt_k30['vmess->shadowsocks']['PT']['macro_f1'])}`）、`A-SUP`（`{_pct(pt_k30['vmess->shadowsocks']['A-SUP']['macro_f1'])}`）与 `B-SUP`（`{_pct(pt_k30['vmess->shadowsocks']['B-SUP']['macro_f1'])}`）。",
        '',
        '### 3.2 机理 B：`P`（精确访问对应）与 `G`（同 URL 跨重复对应）的双向机制分化',
        '这是本次实验最具诊断价值的新发现——`P` 与 `G` 并非单调压制，而是随传输拓扑方向呈现出稳定的**双模态分化**：',
        f"1. **在 TLS 隧道内部（`Intra-TLS`，6 对）**：精确实例对应 **`P` 系统性胜过同组对应 `G` 与纯后侧 `PT`**。例如 `K=30 FT` 中 `P = {_pct(s['V2_ptt_fr__FT__DOM__k30']['scores']['intra_tls_6']['P']['macro_f1'])}` 显著优于 `G = {_pct(s['V2_ptt_fr__FT__DOM__k30']['scores']['intra_tls_6']['G']['macro_f1'])}`（`+11.83% [+6.43%, +17.61%]`），在 `Src+Tgt-LP` 下 `K=0/5/10/30` 四个预算的 `P - G` 95% 置信区间**全部严格为正**（`+5.96%` / `+6.91%` / `+8.70%` / `+4.70%`）。原因在于同属 TCP+TLS 隧道族时，单次访问精确对齐能高信噪比地把 TLS 内部传输节律迁移到另一个 TLS 代理协议。",
        f"2. **在 `Shadowsocks -> TLS`（3 对）**：跨重复对齐 **`G` 反超精确对齐 `P`**（如 `FT K=0` `G={_pct(s['V2_ptt_fr__FT__DOM__k0']['scores']['ss_to_tls_3']['G']['macro_f1'])} vs P={_pct(s['V2_ptt_fr__FT__DOM__k0']['scores']['ss_to_tls_3']['P']['macro_f1'])}`；`FT K=10` `G={_pct(s['V2_ptt_fr__FT__DOM__k10']['scores']['ss_to_tls_3']['G']['macro_f1'])} vs P={_pct(s['V2_ptt_fr__FT__DOM__k10']['scores']['ss_to_tls_3']['P']['macro_f1'])}`；`Src+Tgt-LP K=30` `G={_pct(s['V2_ptt_fr__Src+Tgt-LP__DOM__k30']['scores']['ss_to_tls_3']['G']['macro_f1'])} vs P={_pct(s['V2_ptt_fr__Src+Tgt-LP__DOM__k30']['scores']['ss_to_tls_3']['P']['macro_f1'])}`）。",
        '- **物理根因解释**：当源协议为 `Shadowsocks` 时，其 `post` 保留了大量无外层 TLS 帧切分的裸 UDP / 微突发片段。若 Stage A 仅要求精确同次访问 `(SS_pre(r), SS_post(r))` 对齐，`P` 会借助两者共享的当次网络抖动与 UDP 微突发指纹快速降低对比损失（即“当次传输捷径”），但一旦目标变为外层 TCP+TLS 重整后的 `VLESS/Trojan/VMess`，当次 UDP 微突发已被重新分片；相反，`G` 通过强迫 `(SS_pre(r3), SS_post(r4))` 跨独立抓取对齐，天然滤除了单次抓取干扰、保留了真正抗重构的内容结构语义。',
        '- **与 `A-SUP` 和 `Robust-LR` 的边界**：当目标完全零样本（`K=0`）时，`P` 在全 12 对显著领先 `A-SUP`（FT **`+6.79% [+1.13%, +12.19%]`**，Src+Tgt-LP **`+10.89% [+7.37%, +14.52%]`**）；但一旦允许少样本 `K=5, 10` 有监督微调，`A-SUP` 凭借源域显式类边界在微调阶段反弹（`FT K=5` `60.18% vs P 53.08%`），说明“纯无监督 `P`”在有少量监督时不带判别先验。至于 `Robust-LR`，其在 `K=30` 的 `Shadowsocks` 目标上极强（`91.67%`），但在所有预算下概率校准持续劣化（`K=0` CE `2.162`，`K=5` CE `2.538`，`K=30` CE `1.691`，比 `V2-P` 的 `0.524` 差逾 3 倍）。',
        '',
        '---',
        '',
        '## 4. 主结果三：`V2_ptt_fr` vs `V0_fr`、`URL30` 细粒度迁移与 `T1-S3` 未见 URL 泛化',
        '',
        '![URL30 and T1-S3 Unseen-URL Transfer](figures/t1-transfer-20261203/fig3_url30_and_s3_generalization.png)',
        '',
        '### 4.1 架构对比：`PTT_Dir + FR-Seq` (`V2_ptt_fr`) vs 纯方向交替序列 (`V0_fr`)',
        '| 任务与预算 | 体制 | `V2_ptt_fr P` (F1 / CE) | `V0_fr P` (F1 / CE) | `Δ(V2 - V0) P` | `V2_ptt_fr PT` | `V0_fr PT` |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ])

    for k in (0, 5, 10, 30):
        s_v2 = s[f'V2_ptt_fr__FT__DOM__k{k}']['scores']
        s_v0 = s[f'V0_fr__FT__DOM__k{k}']['scores']
        for reg, reg_zh in (('all_12', 'All-12'), ('intra_tls_6', 'Intra-TLS (6)'), ('cross_transport_6', 'Cross-Transport (6)')):
            v2p, v0p = s_v2[reg]['P'], s_v0[reg]['P']
            v2pt, v0pt = s_v2[reg]['PT'], s_v0[reg]['PT']
            diff = v2p['macro_f1'] - v0p['macro_f1']
            lines.append(
                f"| `DOM5 FT K={k}` | {reg_zh} | {_pct(v2p['macro_f1'])} (`{v2p['ce']:.3f}`) | "
                f"{_pct(v0p['macro_f1'])} (`{v0p['ce']:.3f}`) | `{_dpct(diff)}` | "
                f"{_pct(v2pt['macro_f1'])} | {_pct(v0pt['macro_f1'])} |"
            )

    lines.extend([
        '',
        '- **关键消融发现**：在 **`K=30` 且属于 `Intra-TLS`（6 对）** 时，`V2_ptt_fr` 凭借 128 维包级方向图专家相对 `V0_fr` 实现 **`+12.90%`（`75.02% vs 62.12%`）** 的巨大增益；而在无监督零样本 `K=0` 且跨 `SS <-> TLS` 体制时，`V0_fr` 因不依赖可能受包头分布偏移影响的包级统计、`FR-Seq` 本身直接对齐时序运行，在 `V0_fr` 上表现更为稳健，揭示了包头专家与方向交替编码在不同数据域下的互补性。',
        '',
        '### 4.2 30 类 URL 细粒度跨协议迁移（`URL30`: `K=0` Zero-Shot 与 `K=30` 1-Shot/URL）',
        '| 设置与读出 | 对照臂 | `All-12` Top-1 F1 | Top-3 Acc | `CE` (nats) | `Intra-TLS` Top-1 F1 | `Cross-Transport` Top-1 F1 |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ])

    for mode, k, arms_l in (
        ('Src+Tgt-LP', 0, ('P', 'PT', 'G', 'A-SUP', 'Robust-LR')),
        ('FT', 0, ('P', 'PT', 'G', 'A-SUP', 'Robust-LR')),
        ('FT', 30, ('P', 'PT', 'G', 'A-SUP', 'B-SUP', 'Robust-LR')),
    ):
        sc = s[f'V2_ptt_fr__{mode}__URL__k{k}']['scores']
        tag = f'`V2 {mode} K={k}`'
        for arm in arms_l:
            r_all = sc['all_12'][arm]
            r_tls = sc['intra_tls_6'][arm]
            r_xtr = sc['cross_transport_6'][arm]
            lines.append(
                f"| {tag} | **{arm}** | {_pct(r_all['macro_f1'])} | {_pct(r_all['top3_accuracy'])} | "
                f"`{r_all['ce']:.3f}` | {_pct(r_tls['macro_f1'])} | {_pct(r_xtr['macro_f1'])} |"
            )
            tag = ' '

    lines.extend([
        '',
        '- 在 **30 类具体网页 URL 零样本迁移（`URL30 K=0`，全未见目标协议）** 上，`V2 Src+Tgt-LP P` 达到 **`10.37%` Top-1 F1 / `33.1%` Top-3 Acc**（显著领先 `PT 7.15% / 25.8%` **`+3.22% [+0.43%, +4.31%]`** 与 `A-SUP 5.54% / 24.2%` **`+4.83% [+1.25%, +6.01%]`**），而 `V2 FT P`（`7.87%` / `27.5%`）同样显著超越 `PT`（`5.96%` / `21.9%`, **`+1.91% [+0.11%, +2.74%]`**）。',
        '- 在 **`URL30 K=30`（每 URL 仅 1 条目标 `post` 样本）** 下，`V2 FT P`（`13.53%` F1, `41.4%` Top-3 Acc, `CE=2.685`）相对于从头训练 **`B-SUP`（`7.95%` F1, `29.2%` Top-3 Acc, `CE=3.163`）** 提升 **`+5.58%` F1 / `+12.2%` Top-3 Acc**；但注意此时在跨传输 `SS` 方向上 `PT` 与 `Robust-LR`（CE 较高 `4.018`）的 Top-1 F1 略高于 `P`（`14.56%` / `16.16%`），说明在极低 `1-shot/class` 30 类细分类上，结合高权重原型或 `FR` 通道仍具提升空间。',
        '',
        '### 4.3 `T1-S3`：未见 URL + 未见协议双重域外零样本迁移（`V0_fr`，5 折 × 12 对 = 1,440 次评估）',
        '| 对照臂 (`V0_fr S3`) | `All-12` (F1 / CE) | `Intra-TLS` 6 对 | 跨传输 6 对 | `P - 对照臂` 95% CI (`All-12` / `Cross-Transport`) |',
        '| --- | --- | --- | --- | --- |',
    ])
    s3 = summary['s3_unseen_url_v0_fr']
    for arm in ('P', 'PT', 'G', 'A-SUP', 'Robust-LR'):
        r_all = s3['scores']['all_12'][arm]
        r_tls = s3['scores']['intra_tls_6'][arm]
        r_xtr = s3['scores']['cross_transport_6'][arm]
        if arm == 'P':
            ci_cell = '— (Reference)'
        else:
            c1 = _ci_str(s3['bootstrap']['all_12'][f'P_vs_{arm}'])
            c2 = _ci_str(s3['bootstrap']['cross_transport_6'][f'P_vs_{arm}'])
            ci_cell = f'{c1} / {c2}'
        lines.append(
            f"| **{arm}** | {_pct(r_all['macro_f1'])} (`{r_all['ce']:.3f}`) | "
            f"{_pct(r_tls['macro_f1'])} (`{r_tls['ce']:.3f}`) | {_pct(r_xtr['macro_f1'])} (`{r_xtr['ce']:.3f}`) | {ci_cell} |"
        )

    lines.extend([
        '',
        '- 在既完全没见过测试 URL、又完全没见过目标协议的双重 OOD 场景（`T1-S3`）下，`P`（`55.69%`, `CE=0.930`）仍稳定且显著地领先 `PT`（`52.82%`, `CE=0.966`，全 12 对 **`+2.88% [+0.89%, +4.79%]`**，跨传输 **`+4.00% [+0.41%, +7.81%]`**），同时与 `G`（`56.74%`）互补；`Robust-LR` 在 `S3` 准确率达到 `61.56%`，但 `CE = 1.916` 严重过置信（`V0-P` `0.930` 为其一半不到）。',
        '',
        '---',
        '',
        '## 5. 结论汇总与下一步改进建议',
        '',
        '1. **主假设在 `T1` 场景得到明确证实**：与单协议充裕监督场景（`Q5`）不同，当把问题切入代理研究的真实需求——**源协议有双侧、目标协议仅有 0~30 条 `post` 标注的跨协议迁移**时，无短路 `V2_ptt_fr` 下的 `(pre, post)` 对齐（`P`）相对纯后侧自监督（`PT`）在全预算与全读出探针上取得了 `+4.7% ~ +6.1%` 的系统性领先（且在 `TLS -> Shadowsocks` 上避免了 `10–16%` 级别的彻底坍缩）。',
        '2. **机制级新洞察指导下一代 Stage A 设计**：',
        '   - **融合 `P + G` 混合对比目标**：实验清楚揭示 `P` 擅长 `Intra-TLS` 精确跨协议传输对齐（`+11.83%` over `G`），而 `G` 在 `SS -> TLS` 上能抑制当次 UDP 微突发实例噪声（`+6%~+18%` over `P`）。因此在 Stage A 构造 **`L_total = L_P(pre_r, post_r) + beta * L_G(pre_r, post_r_other)`**（实例级物理对齐 + 同内容跨重复去噪正则），预期可同时吃下两类体制红利。',
        '   - **监督协同微调 / 原型初始化**：针对 `K=5, 10` 上 `A-SUP` 在已见过少数目标标签后的快速反弹现象，可在 `P/P+G` Stage A 中或 Stage B 初期联合源域已有 `A_post` 分类样本（类似 `Src+Tgt-LP` 在 `K=5` 即达到 `61.92%` 胜过纯 `B_post` 微调的 `53.08%`！——用 60 条源标注共同稳住决策边界），直接将极低少样本（5-shot）性能推高近 9 个百分点。',
        '3. **产物索引**：',
        '   - 实验数据包：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/t1-transfer/run-01/summary.json)、[audit.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/t1-transfer/run-01/audit.json)',
        '   - 实验代码：[data.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_t1_transfer/data.py)、[trainer.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_t1_transfer/trainer.py)、[scoring.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_t1_transfer/scoring.py)、[run_experiment.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_t1_transfer/run_experiment.py)、[test_t1_transfer.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_ptt_t1_transfer/test_t1_transfer.py)',
        '',
    ])
    return '\n'.join(lines)


def main():
    summary = json.loads(SUMMARY_PATH.read_text(encoding='utf-8'))
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _setup_matplotlib()
    _plot_budget_curves(summary, FIG_DIR)
    _plot_pairwise_heatmaps(summary, FIG_DIR)
    _plot_url30_and_s3(summary, FIG_DIR)

    report_md = build_report(summary)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(report_md, encoding='utf-8')
    print(f'[T1 Report] Wrote {REPORT_PATH} and 3 PNG/PDF figure pairs under {FIG_DIR}')


if __name__ == '__main__':
    main()
