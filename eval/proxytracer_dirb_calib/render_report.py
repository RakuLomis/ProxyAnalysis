"""Render Direction B Homomorphic ForwardMux Calibration figures (PNG/PDF) and Chinese report."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from eval.proxytracer_decoupled_calib.render_report import _ci_str, _pct, _setup_matplotlib

ROOT = Path(__file__).resolve().parents[2]
SUMMARY_PATH = ROOT / 'outputs/proxytracer-ptt-full/dirb-calib/run-01/summary.json'
FIG_DIR = ROOT / 'docs/proxytracer-ptt-full/figures/dirb-calib-20261205'
REPORT_PATH = ROOT / 'docs/proxytracer-ptt-full/DirectionB-ForwardMux-Calibration-report-20261205.md'

ALL_PROTOS = ('shadowsocks', 'vless', 'trojan', 'vmess', 'anytls', 'hysteria2')
PROTO_SHORT = {'shadowsocks': 'SS', 'vless': 'VLESS', 'trojan': 'Trojan', 'vmess': 'VMess', 'anytls': 'AnyTLS', 'hysteria2': 'Hysteria2'}
CLF_ORDER = ('Linear-LR', 'ExtraTrees', 'Deep-Transformer')


def _plot_fig1(summary: dict, fig_dir: Path) -> None:
    b1 = summary['suites']['b1_broad15_to_6proto_dom14']
    fig, axes = plt.subplots(2, 2, figsize=(16.5, 10.6), dpi=220)

    # Panel (a): AnyTLS & Hysteria2 Breakthrough Across All 3 Models
    ax_a = axes[0, 0]
    arms_a = [
        ('Direct-ConnWaterfall', '#7F7F7F'),
        ('Backward-Demux-v1', '#FF7F0E'),
        ('ForwardMux-Direct', '#17BECF'),
        ('ForwardMux-Shuffled', '#BCBD22'),
        ('ForwardMux-UnpairedMarginal', '#9467BD'),
        ('ForwardMux-PairedEq', '#1F77B4'),
        ('Unified-Homomorphic-Paired', '#D62728'),
    ]
    cats_a = [f'{c}\n(AnyTLS)' for c in CLF_ORDER] + [f'{c}\n(Hysteria2)' for c in CLF_ORDER]
    xa = np.arange(len(cats_a))
    wa = 0.115
    for i, (arm, col) in enumerate(arms_a):
        vals = (
            [float(b1[c]['scores'][arm]['per_proto_macro_f1']['anytls']) * 100.0 for c in CLF_ORDER]
            + [float(b1[c]['scores'][arm]['per_proto_macro_f1']['hysteria2']) * 100.0 for c in CLF_ORDER]
        )
        off = (i - (len(arms_a) - 1) / 2.0) * wa
        rects = ax_a.bar(xa + off, vals, width=wa, color=col, label=arm)
        if arm in ('Direct-ConnWaterfall', 'Backward-Demux-v1', 'ForwardMux-PairedEq', 'Unified-Homomorphic-Paired'):
            for r in rects:
                hv = r.get_height()
                ax_a.text(r.get_x() + r.get_width() / 2.0, hv + 1.0, f'{hv:.1f}',
                          ha='center', va='bottom', fontsize=5.8, fontweight='bold', color=col)
    ax_a.axvline(2.5, color='#333333', linestyle='--', lw=1.0)
    ax_a.set_xticks(xa)
    ax_a.set_xticklabels(cats_a, fontsize=7.6)
    ax_a.set_ylim(0.0, 108.0)
    ax_a.set_ylabel('Zero-Post Macro-F1 (%)')
    ax_a.set_title('(a) AnyTLS (2.4x) & Hysteria2 (50.5x): Backward-Demux vs Forward-Mux Homomorphic')
    ax_a.legend(loc='upper right', ncol=2, fontsize=6.4, frameon=True)

    # Panel (b): ExtraTrees Per-Protocol All-6 Comparison
    ax_b = axes[0, 1]
    xp = np.arange(len(ALL_PROTOS))
    wb = 0.21
    bars_b = [
        ('Direct-ConnWaterfall', '#7F7F7F'),
        ('Backward-Demux-v1', '#FF7F0E'),
        ('ForwardMux-PairedEq', '#1F77B4'),
        ('Unified-Homomorphic-Paired', '#D62728'),
    ]
    for i, (arm, col) in enumerate(bars_b):
        vals = [float(b1['ExtraTrees']['scores'][arm]['per_proto_macro_f1'][p]) * 100.0 for p in ALL_PROTOS]
        off = (i - (len(bars_b) - 1) / 2.0) * wb
        rects = ax_b.bar(xp + off, vals, width=wb, color=col, label=arm)
        for r in rects:
            hv = r.get_height()
            ax_b.text(r.get_x() + r.get_width() / 2.0, hv + 1.0, f'{hv:.1f}',
                      ha='center', va='bottom', fontsize=6.1, fontweight='bold', color=col)
    ax_b.axvline(3.5, color='#333333', linestyle='--', lw=1.1)
    ax_b.set_xticks(xp)
    ax_b.set_xticklabels([PROTO_SHORT[p] for p in ALL_PROTOS], fontsize=8.3)
    ax_b.set_ylim(0.0, 112.0)
    ax_b.set_ylabel('ExtraTrees Zero-Post Macro-F1 (%)')
    ax_b.set_title('(b) ExtraTrees All-6 Protocol Zero-Post F1 (Cross-Day Broad-15 Unlabeled Calib)')
    ax_b.legend(loc='lower left', ncol=2, fontsize=6.9, frameon=True)

    # Panel (c): All-6 Mean & Mux-2 Mean Across 3 Model Families
    ax_c = axes[1, 0]
    xc = np.arange(len(CLF_ORDER))
    wc = 0.19
    groups_c = [
        ('Direct-Conn (All-6)', 'Direct-ConnWaterfall', 'macro_f1', '#7F7F7F'),
        ('Backward-Demux (Mux-2)', 'Backward-Demux-v1', 'mux2_macro_f1', '#FF7F0E'),
        ('ForwardMux-Eq (Mux-2)', 'ForwardMux-PairedEq', 'mux2_macro_f1', '#1F77B4'),
        ('Unified-Homomorphic (Mux-2)', 'Unified-Homomorphic-Paired', 'mux2_macro_f1', '#2CA02C'),
        ('Unified-Homomorphic (All-6)', 'Unified-Homomorphic-Paired', 'macro_f1', '#D62728'),
    ]
    for i, (lbl, arm, key, col) in enumerate(groups_c):
        vals = [float(b1[c]['scores'][arm][key]) * 100.0 for c in CLF_ORDER]
        off = (i - (len(groups_c) - 1) / 2.0) * wc
        rects = ax_c.bar(xc + off, vals, width=wc, color=col, label=lbl)
        for r in rects:
            hv = r.get_height()
            ax_c.text(r.get_x() + r.get_width() / 2.0, hv + 1.0, f'{hv:.1f}',
                      ha='center', va='bottom', fontsize=6.1, fontweight='bold', color=col)
    ax_c.set_xticks(xc)
    ax_c.set_xticklabels(CLF_ORDER)
    ax_c.set_ylim(0.0, 106.0)
    ax_c.set_ylabel('Macro-F1 (%)')
    ax_c.set_title('(c) Model-Agnostic All-6 & Mux-2 Means Across Linear, Tree, and Deep Transformer')
    ax_c.legend(loc='upper left', ncol=2, fontsize=6.7, frameon=True)

    # Panel (d): Deep-Transformer Recovery + Top-3 Accuracy Line
    ax_d = axes[1, 1]
    for i, (arm, col) in enumerate([('Direct-ConnWaterfall', '#7F7F7F'), ('Backward-Demux-v1', '#FF7F0E'), ('Unified-Homomorphic-Paired', '#D62728')]):
        vals = [float(b1['Deep-Transformer']['scores'][arm]['per_proto_macro_f1'][p]) * 100.0 for p in ALL_PROTOS]
        off = (i - 1.0) * 0.25
        rects = ax_d.bar(xp + off, vals, width=0.25, color=col, label=f'Transformer {arm}')
        for r in rects:
            hv = r.get_height()
            ax_d.text(r.get_x() + r.get_width() / 2.0, hv + 1.0, f'{hv:.1f}',
                      ha='center', va='bottom', fontsize=6.2, fontweight='bold', color=col)
    top3_et = [float(b1['ExtraTrees']['scores']['Unified-Homomorphic-Paired']['per_proto_top3'][p]) * 100.0 for p in ALL_PROTOS]
    ax_d.plot(xp, top3_et, marker='D', lw=1.8, color='#111111', linestyle=':', label='ET Unified Top-3 Acc (%)')
    ax_d.axvline(3.5, color='#333333', linestyle='--', lw=1.1)
    ax_d.set_xticks(xp)
    ax_d.set_xticklabels([PROTO_SHORT[p] for p in ALL_PROTOS], fontsize=8.3)
    ax_d.set_ylim(0.0, 112.0)
    ax_d.set_ylabel('Score (%)')
    ax_d.set_title('(d) Deep-Transformer Recovery & ExtraTrees Unified Top-3 Accuracy')
    ax_d.legend(loc='lower left', ncol=2, fontsize=6.8, frameon=True)

    fig.suptitle('Direction B: Topology-Matched Forward Homomorphic Projection + Low-DOF Wave Equalization (6 Protocols)',
                 fontsize=12.4, fontweight='bold')
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.96))
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig1_direction_b_six_protocol_breakthrough.{ext}', dpi=220)
    plt.close(fig)


def _plot_fig2(summary: dict, fig_dir: Path) -> None:
    b3 = summary['suites']['b3_cost_curve_dom14']
    b2 = summary['suites']['b2_smallpre_ss4_to_6proto_dom14']
    ms = sorted(int(k.split('_')[1]) for k in b3.keys())

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.4, 5.4), dpi=220)

    curves = [
        ('ExtraTrees', 'Unified-Homomorphic-Paired', 'macro_f1', '#D62728', '-o', 'ET Unified All-6 Mean'),
        ('ExtraTrees', 'Unified-Homomorphic-Paired', 'per_anytls', '#2CA02C', '-s', 'ET Unified AnyTLS (2.4x)'),
        ('ExtraTrees', 'Unified-Homomorphic-Paired', 'per_hy2', '#1F77B4', '-^', 'ET Unified Hysteria2 (50.5x)'),
        ('Linear-LR', 'Unified-Homomorphic-Paired', 'mux2_macro_f1', '#9467BD', '--d', 'LR Unified Mux-2 Mean'),
        ('ExtraTrees', 'ForwardMux-UnpairedMarginal', 'mux2_macro_f1', '#FF7F0E', ':x', 'ET Unpaired Marginal Mux-2'),
    ]
    for clf, arm, metric, col, fmt, lbl in curves:
        ys = []
        for m in ms:
            a_use = ('ForwardMux-Direct' if 'Mux' in lbl or metric != 'macro_f1' else 'Direct-ConnWaterfall') if m == 0 else arm
            sc = b3[f'M_{m}'][clf][a_use]
            if metric == 'per_anytls':
                ys.append(float(sc['per_proto_macro_f1']['anytls']) * 100.0)
            elif metric == 'per_hy2':
                ys.append(float(sc['per_proto_macro_f1']['hysteria2']) * 100.0)
            else:
                ys.append(float(sc[metric]) * 100.0)
        ax1.plot(ms, ys, fmt, color=col, lw=2.0, markersize=5.5, label=lbl)
        if clf == 'ExtraTrees' and arm == 'Unified-Homomorphic-Paired':
            for xm, yv in zip(ms, ys):
                if xm in (0, 3, 5, 15):
                    ax1.text(xm, yv + 1.5, f'{yv:.1f}', ha='center', fontsize=6.7, fontweight='bold', color=col)
    ax1.set_xticks(ms)
    ax1.set_ylim(0.0, 102.0)
    ax1.set_xlabel('Number of Unlabeled Disjoint Calibration Domains ($M_{cal}$)')
    ax1.set_ylabel('Zero-Post Macro-F1 (%)')
    ax1.set_title('(a) B3: Monotonic Low-DOF Calibration Curve (Zero Instability)')
    ax1.legend(loc='lower right', fontsize=7.3, frameon=True)

    xp = np.arange(len(ALL_PROTOS))
    wb = 0.25
    for i, (arm, col) in enumerate([('Direct-ConnWaterfall', '#7F7F7F'), ('Backward-Demux-v1', '#FF7F0E'), ('Unified-Homomorphic-Paired', '#D62728')]):
        vals = [float(b2['ExtraTrees']['scores'][arm]['per_proto_macro_f1'][p]) * 100.0 for p in ALL_PROTOS]
        off = (i - 1.0) * wb
        rects = ax2.bar(xp + off, vals, width=wb, color=col, label=f'ExtraTrees {arm}')
        for r in rects:
            hv = r.get_height()
            ax2.text(r.get_x() + r.get_width() / 2.0, hv + 1.0, f'{hv:.1f}',
                      ha='center', va='bottom', fontsize=6.3, fontweight='bold', color=col)
    ax2.axvline(3.5, color='#333333', linestyle='--', lw=1.1)
    ax2.set_xticks(xp)
    ax2.set_xticklabels([PROTO_SHORT[p] for p in ALL_PROTOS], fontsize=8.3)
    ax2.set_ylim(0.0, 110.0)
    ax2.set_ylabel('ExtraTrees Macro-F1 (%)')
    ax2.set_title('(b) B2: Single-Env SS Registry (4 Pre/dom) -> All 6 Protocols')
    ax2.legend(loc='lower left', fontsize=7.1, frameon=True)

    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig2_direction_b_cost_and_smallpre.{ext}', dpi=220)
    plt.close(fig)


def render_all(summary_path: Path = SUMMARY_PATH) -> Path:
    _setup_matplotlib()
    summary = json.loads(summary_path.read_text(encoding='utf-8'))
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _plot_fig1(summary, FIG_DIR)
    _plot_fig2(summary, FIG_DIR)

    b1 = summary['suites']['b1_broad15_to_6proto_dom14']
    b2 = summary['suites']['b2_smallpre_ss4_to_6proto_dom14']
    b3 = summary['suites']['b3_cost_curve_dom14']
    routes = summary['unified_routes']
    alphas = summary['mmse_alphas_by_proto']
    da = summary['disk_audit']
    au = summary['final_audit']

    lines = [
        '# 方向 B 实验报告：拓扑同态前向投影 + 低自由度突发波均衡（打通 `AnyTLS` 与 `Hysteria2` 多路复用）',
        '',
        '> **核心思想**：彻底放弃对 50× QUIC 多路复用的病态“1 对 50 逆重构”，转而在 **仅需一次的 `Pre-Tunnel` 业务底库侧** 预构造协议无关的双规范视图——**View I（`ConnWaterfall` 逐连接瀑布流）** + **View II（`ForwardMuxWave` 前向无损混排 `84-d` 突发波与 `[32, 12]` 宏观波浪序列）**；并在无标签配对标定集 $\\mathcal{C}_p$ 上由中位载体比 $\\rho_p$ 自动路由至 **4 自由度逐维 Ridge 均衡器 + 精确 Hat-Matrix 留一法贝叶斯 MMSE 可靠度门控**，同时保持三大异构下游模型零目标 `Post` 样本盲测。',
        '> **代码与产物**：',
        '> - 实验包：[eval/proxytracer_dirb_calib/](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_dirb_calib/run_experiment.py)',
        '> - 前向突发波与均衡器：[features_wave.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_dirb_calib/features_wave.py) · [calibrators_dirb.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_dirb_calib/calibrators_dirb.py) · [models_dirb.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_dirb_calib/models_dirb.py)',
        '> - 汇总 JSON：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/dirb-calib/run-01/summary.json)',
        '',
        '---',
        '',
        '## 1. 无监督拓扑路由、MMSE 门控统计与安全审计',
        '',
        f'- **运行时与磁盘**：耗时 **`{summary["total_seconds"]:.1f} s`**，峰值显存 **`{summary["peak_vram_mb"]:.1f} MiB`**，`dirb-calib/` 总占用仅 **`{da["dirb_dir_mb"]:.2f} MB`**，**`F:` 盘剩余 `{da["workspace_free_gb"]:.2f} GB`**。',
        f'- **零泄漏硬审计**：`zero_post_class_post_train_reads = {au["zero_post_class_post_train_reads"]}`，`cal_label_reads = {au["cal_label_reads"]}`，`pre_test_reads = {au["pre_test_reads"]}`，`test_post_reads = {au["test_post_reads"]}`，`models_sealed = {au["models_sealed"]}`。',
        '',
        '| 协议 | 无标签载体比 $\\rho_p$ | 自动决策同态路由 | LOO MMSE 门控权重均值 (`min .. max`) |',
        '| :--- | :---: | :--- | :---: |',
    ]
    for p in ALL_PROTOS:
        rt = routes[p]
        al = alphas[p]
        lines.append(f'| `{PROTO_SHORT[p]}` | `{rt["rho_p"]:.4f}` | `{rt["route"]}` | `{al["mean"]:.3f}` (`{al["min"]:.3f} .. {al["max"]:.3f}`) |')

    lines.extend([
        '',
        '---',
        '',
        '## 2. Suite B1：六协议零 `Post` 目标 14 域统一评测（`Broad-Disjoint-15` 跨天标定）',
        '',
        '![Direction B Six Protocol Breakthrough](figures/dirb-calib-20261205/fig1_direction_b_six_protocol_breakthrough.png)',
        '',
        '| 分类器 | 对照臂 | `SS` | `VLESS` | `Trojan` | `VMess` | **`AnyTLS`** | **`Hysteria2`** | `Stream-4` | **`Mux-2`** | **`All-6` 统一均值** | `Unified` vs `Backward-Demux-v1` (`Mux-2`) 95% CI | `Unified` vs `Direct` (`All-6`) 95% CI |',
        '| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |',
    ])
    for clf in CLF_ORDER:
        bt_all = b1[clf]['bootstrap']['all6']
        bt_m2 = b1[clf]['bootstrap']['mux2']
        for arm in b1[clf]['scores'].keys():
            sc = b1[clf]['scores'][arm]
            pp = sc['per_proto_macro_f1']
            ci_b = 'Ours' if arm == 'Unified-Homomorphic-Paired' else _ci_str(bt_m2[f'Unified_vs_{arm}'])
            ci_d = 'Ours' if arm == 'Unified-Homomorphic-Paired' else _ci_str(bt_all[f'Unified_vs_{arm}'])
            lines.append(
                f'| `{clf}` | `{arm}` | {_pct(pp["shadowsocks"])} | {_pct(pp["vless"])} | {_pct(pp["trojan"])} | {_pct(pp["vmess"])} | '
                f'**{_pct(pp["anytls"])}** | **{_pct(pp["hysteria2"])}** | {_pct(sc["stream4_macro_f1"])} | **{_pct(sc["mux2_macro_f1"])}** | '
                f'**{_pct(sc["macro_f1"])}** | {ci_b} | {ci_d} |'
            )

    lines.extend([
        '',
        '---',
        '',
        '## 3. Suite B2（单环境 `4 SS-Pre/类`）与 Suite B3（$M_{\\text{cal}}$ 标定成本曲线）',
        '',
        '![Direction B Cost Curve and SmallPre](figures/dirb-calib-20261205/fig2_direction_b_cost_and_smallpre.png)',
        '',
        '### 3.1 Suite B2：仅用 `4` 条 `Shadowsocks Pre` 底库跨六协议泛化',
        '',
        '| 分类器 | 方法 | `SS` | `VLESS` | `Trojan` | `VMess` | **`AnyTLS`** | **`Hysteria2`** | **`Mux-2`** | **`All-6`** |',
        '| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |',
    ])
    for clf in CLF_ORDER:
        for arm in b2[clf]['scores'].keys():
            sc = b2[clf]['scores'][arm]
            pp = sc['per_proto_macro_f1']
            lines.append(
                f'| `{clf}` | `{arm}` | {_pct(pp["shadowsocks"])} | {_pct(pp["vless"])} | {_pct(pp["trojan"])} | {_pct(pp["vmess"])} | '
                f'**{_pct(pp["anytls"])}** | **{_pct(pp["hysteria2"])}** | **{_pct(sc["mux2_macro_f1"])}** | **{_pct(sc["macro_f1"])}** |'
            )

    lines.extend([
        '',
        '### 3.2 Suite B3：标定网站数量 $M_{\\text{cal}}$ 敏感性曲线（`ExtraTrees` 与 `Linear-LR`）',
        '',
        '| $M_{\\text{cal}}$ | `ET Unpaired Mux-2` | `ET ForwardMux AnyTLS` | `ET Unified AnyTLS` | **`ET Unified Hy2`** | **`ET Unified Mux-2`** | **`ET Unified All-6`** | **`LR Unified Mux-2`** |',
        '| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |',
    ])
    for k in sorted(b3.keys(), key=lambda x: int(x.split('_')[1])):
        m_num = int(k.split('_')[1])
        et = b3[k]['ExtraTrees']
        lr = b3[k]['Linear-LR']
        if m_num == 0:
            fd = et['ForwardMux-Direct']
            dc = et['Direct-ConnWaterfall']
            lines.append(
                f'| `0` (Direct) | — | {_pct(fd["per_proto_macro_f1"]["anytls"])} | {_pct(dc["per_proto_macro_f1"]["anytls"])} | '
                f'{_pct(fd["per_proto_macro_f1"]["hysteria2"])} | {_pct(fd["mux2_macro_f1"])} | {_pct(dc["macro_f1"])} | {_pct(lr["ForwardMux-Direct"]["mux2_macro_f1"])} |'
            )
        else:
            up = et['ForwardMux-UnpairedMarginal']
            fm = et['ForwardMux-PairedEq']
            un = et['Unified-Homomorphic-Paired']
            lu = lr['Unified-Homomorphic-Paired']
            lines.append(
                f'| **`{m_num}`** | {_pct(up["mux2_macro_f1"])} | {_pct(fm["per_proto_macro_f1"]["anytls"])} | **{_pct(un["per_proto_macro_f1"]["anytls"])}** | '
                f'**{_pct(un["per_proto_macro_f1"]["hysteria2"])}** | **{_pct(un["mux2_macro_f1"])}** | **{_pct(un["macro_f1"])}** | **{_pct(lu["mux2_macro_f1"])}** |'
            )

    REPORT_PATH.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'[Rendered] {REPORT_PATH}', flush=True)
    return REPORT_PATH


if __name__ == '__main__':
    render_all()
