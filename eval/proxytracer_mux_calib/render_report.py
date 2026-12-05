"""Render 6-Protocol Mux/Demux Feasibility figures (PNG/PDF) and comprehensive Chinese report."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from eval.proxytracer_decoupled_calib.render_report import _ci_str, _dpct, _pct, _setup_matplotlib

ROOT = Path(__file__).resolve().parents[2]
SUMMARY_PATH = ROOT / 'outputs/proxytracer-ptt-full/mux-calib/run-01/summary.json'
FIG_DIR = ROOT / 'docs/proxytracer-ptt-full/figures/mux-calib-20261205'
REPORT_PATH = ROOT / 'docs/proxytracer-ptt-full/Mux-Demux-Calibration-Feasibility-report-20261205.md'

ALL_PROTOS = ('shadowsocks', 'vless', 'trojan', 'vmess', 'anytls', 'hysteria2')
PROTO_SHORT = {'shadowsocks': 'SS', 'vless': 'VLESS', 'trojan': 'Trojan', 'vmess': 'VMess', 'anytls': 'AnyTLS', 'hysteria2': 'Hysteria2'}
CLF_ORDER = ('Linear-LR', 'ExtraTrees', 'Deep-Transformer')


def _plot_fig1(summary: dict, fig_dir: Path) -> None:
    m1 = summary['suites']['m1_broad15_to_6proto_dom14']
    fig, axes = plt.subplots(2, 2, figsize=(16.5, 10.6), dpi=220)

    # Panel (a): Progression on AnyTLS & Hysteria2 across all 3 classifiers
    ax_a = axes[0, 0]
    arms_prog = [
        ('Direct-Pre2Post', '#7F7F7F'),
        ('Unpaired-Shuffled', '#BCBD22'),
        ('Visit-Paired-Carrier', '#1F77B4'),
        ('Conn1to1-Dual-Paired', '#FF7F0E'),
        ('SubflowSplit-Paired', '#9467BD'),
        ('Demux-Dual-Paired', '#D62728'),
    ]
    cats_a = [f'{c}\n(AnyTLS)' for c in CLF_ORDER] + [f'{c}\n(Hysteria2)' for c in CLF_ORDER]
    xa = np.arange(len(cats_a))
    wa = 0.13
    for i, (arm, col) in enumerate(arms_prog):
        vals = (
            [float(m1[c]['scores'][arm]['per_proto_macro_f1']['anytls']) * 100.0 for c in CLF_ORDER]
            + [float(m1[c]['scores'][arm]['per_proto_macro_f1']['hysteria2']) * 100.0 for c in CLF_ORDER]
        )
        off = (i - (len(arms_prog) - 1) / 2.0) * wa
        rects = ax_a.bar(xa + off, vals, width=wa, color=col, label=arm)
        if arm in ('Direct-Pre2Post', 'Conn1to1-Dual-Paired', 'Demux-Dual-Paired'):
            for r in rects:
                hv = r.get_height()
                ax_a.text(r.get_x() + r.get_width() / 2.0, hv + 1.0, f'{hv:.1f}',
                          ha='center', va='bottom', fontsize=6.0, fontweight='bold', color=col)
    ax_a.axvline(2.5, color='#333333', linestyle='--', lw=1.0)
    ax_a.set_xticks(xa)
    ax_a.set_xticklabels(cats_a, fontsize=7.6)
    ax_a.set_ylim(0.0, 106.0)
    ax_a.set_ylabel('Macro-F1 (%)')
    ax_a.set_title('(a) Mux Protocols (AnyTLS 2.4x & Hysteria2 50.5x): Progression Across 3 Models')
    ax_a.legend(loc='upper right', ncol=2, fontsize=6.8, frameon=True)

    # Panel (b): Per-Protocol ExtraTrees Breakdown (Direct vs Conn1to1 vs Demux-Dual-Paired)
    ax_b = axes[0, 1]
    xp = np.arange(len(ALL_PROTOS))
    wb = 0.22
    bars_b = [
        ('Direct-Pre2Post', '#7F7F7F'),
        ('Visit-Paired-Carrier', '#1F77B4'),
        ('Conn1to1-Dual-Paired', '#FF7F0E'),
        ('Demux-Dual-Paired', '#D62728'),
    ]
    for i, (arm, col) in enumerate(bars_b):
        vals = [float(m1['ExtraTrees']['scores'][arm]['per_proto_macro_f1'][p]) * 100.0 for p in ALL_PROTOS]
        off = (i - (len(bars_b) - 1) / 2.0) * wb
        rects = ax_b.bar(xp + off, vals, width=wb, color=col, label=arm)
        for r in rects:
            hv = r.get_height()
            ax_b.text(r.get_x() + r.get_width() / 2.0, hv + 1.0, f'{hv:.1f}',
                      ha='center', va='bottom', fontsize=6.3, fontweight='bold', color=col)
    ax_b.axvline(3.5, color='#333333', linestyle='--', lw=1.1)
    ax_b.set_xticks(xp)
    ax_b.set_xticklabels([PROTO_SHORT[p] for p in ALL_PROTOS], fontsize=8.3)
    ax_b.set_ylim(0.0, 109.0)
    ax_b.set_ylabel('ExtraTrees Zero-Post Macro-F1 (%)')
    ax_b.set_title('(b) ExtraTrees All-6 Protocol Breakdown (Zero Target Post, Broad-15 Calib)')
    ax_b.legend(loc='upper right', ncol=2, fontsize=7.0, frameon=True)

    # Panel (c): All-6 Unified Mean vs 4-Stream Mean vs 2-Mux Mean across 3 Classifiers
    ax_c = axes[1, 0]
    xc = np.arange(len(CLF_ORDER))
    wc = 0.22
    groups_c = [
        ('Direct (All-6)', 'Direct-Pre2Post', 'macro_f1', '#7F7F7F'),
        ('Conn1to1 (Mux-2)', 'Conn1to1-Dual-Paired', 'mux2_macro_f1', '#FF7F0E'),
        ('Demux-Dual (Mux-2)', 'Demux-Dual-Paired', 'mux2_macro_f1', '#2CA02C'),
        ('Demux-Dual (All-6)', 'Demux-Dual-Paired', 'macro_f1', '#D62728'),
    ]
    for i, (lbl, arm, key, col) in enumerate(groups_c):
        vals = [float(m1[c]['scores'][arm][key]) * 100.0 for c in CLF_ORDER]
        off = (i - (len(groups_c) - 1) / 2.0) * wc
        rects = ax_c.bar(xc + off, vals, width=wc, color=col, label=lbl)
        for r in rects:
            hv = r.get_height()
            ax_c.text(r.get_x() + r.get_width() / 2.0, hv + 1.0, f'{hv:.1f}',
                      ha='center', va='bottom', fontsize=6.8, fontweight='bold', color=col)
    ax_c.set_xticks(xc)
    ax_c.set_xticklabels(CLF_ORDER)
    ax_c.set_ylim(0.0, 104.0)
    ax_c.set_ylabel('Macro-F1 (%)')
    ax_c.set_title('(c) Unified Model-Agnostic Generalization Across 6 Protocols & 2 Mux Families')
    ax_c.legend(loc='upper left', ncol=2, fontsize=7.1, frameon=True)

    # Panel (d): Top-3 Accuracy & Deep-Transformer Per-Protocol Lift
    ax_d = axes[1, 1]
    for i, (arm, col) in enumerate([('Direct-Pre2Post', '#7F7F7F'), ('Conn1to1-Dual-Paired', '#FF7F0E'), ('Demux-Dual-Paired', '#D62728')]):
        vals = [float(m1['Deep-Transformer']['scores'][arm]['per_proto_macro_f1'][p]) * 100.0 for p in ALL_PROTOS]
        off = (i - 1.0) * 0.25
        rects = ax_d.bar(xp + off, vals, width=0.25, color=col, label=f'Transformer {arm}')
        for r in rects:
            hv = r.get_height()
            ax_d.text(r.get_x() + r.get_width() / 2.0, hv + 1.0, f'{hv:.1f}',
                      ha='center', va='bottom', fontsize=6.3, fontweight='bold', color=col)
    top3_et = [float(m1['ExtraTrees']['scores']['Demux-Dual-Paired']['per_proto_top3'][p]) * 100.0 for p in ALL_PROTOS]
    ax_d.plot(xp, top3_et, marker='D', lw=1.8, color='#111111', linestyle=':', label='ExtraTrees Demux Top-3 Acc (%)')
    ax_d.axvline(3.5, color='#333333', linestyle='--', lw=1.1)
    ax_d.set_xticks(xp)
    ax_d.set_xticklabels([PROTO_SHORT[p] for p in ALL_PROTOS], fontsize=8.3)
    ax_d.set_ylim(0.0, 110.0)
    ax_d.set_ylabel('Score (%)')
    ax_d.set_title('(d) Deep-Transformer Per-Protocol Recovery + ExtraTrees Top-3 Ceiling')
    ax_d.legend(loc='upper right', ncol=2, fontsize=6.8, frameon=True)

    fig.suptitle('Unified 6-Protocol Decoupled Pre<->Post Calibration (1:1 Stream + AnyTLS K:M + Hysteria2 N:1 Mux)',
                 fontsize=12.4, fontweight='bold')
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.96))
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig1_six_protocol_mux_ablation.{ext}', dpi=220)
    plt.close(fig)


def _plot_fig2(summary: dict, fig_dir: Path) -> None:
    m3 = summary['suites']['m3_cost_curve_dom14']
    m2 = summary['suites']['m2_smallpre_ss4_to_6proto_dom14']
    ms = sorted(int(k.split('_')[1]) for k in m3.keys())

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.2, 5.4), dpi=220)

    # Panel (a): M_cal Cost Curve for AnyTLS, Hysteria2, and All-6 Mean
    curves = [
        ('ExtraTrees', 'Demux-Dual-Paired', 'macro_f1', '#D62728', '-o', 'ET Demux All-6 Mean'),
        ('ExtraTrees', 'Demux-Dual-Paired', 'per_anytls', '#2CA02C', '-s', 'ET Demux AnyTLS (2.4x)'),
        ('ExtraTrees', 'Demux-Dual-Paired', 'per_hy2', '#1F77B4', '-^', 'ET Demux Hysteria2 (50.5x)'),
        ('ExtraTrees', 'SubflowSplit-Paired', 'mux2_macro_f1', '#9467BD', '--d', 'ET SubflowSplit Mux-2 Mean'),
        ('ExtraTrees', 'Conn1to1-Dual-Paired', 'mux2_macro_f1', '#FF7F0E', ':x', 'ET Old Conn1to1 Mux-2 Mean'),
    ]
    for clf, arm, metric, col, fmt, lbl in curves:
        ys = []
        for m in ms:
            a_use = 'Direct-Pre2Post' if m == 0 else arm
            sc = m3[f'M_{m}'][clf][a_use]
            if metric == 'per_anytls':
                ys.append(float(sc['per_proto_macro_f1']['anytls']) * 100.0)
            elif metric == 'per_hy2':
                ys.append(float(sc['per_proto_macro_f1']['hysteria2']) * 100.0)
            else:
                ys.append(float(sc[metric]) * 100.0)
        ax1.plot(ms, ys, fmt, color=col, lw=2.0, markersize=5.5, label=lbl)
        if arm == 'Demux-Dual-Paired':
            for xm, yv in zip(ms, ys):
                if xm in (0, 3, 15):
                    ax1.text(xm, yv + 1.5, f'{yv:.1f}', ha='center', fontsize=6.7, fontweight='bold', color=col)
    ax1.set_xticks(ms)
    ax1.set_ylim(0.0, 102.0)
    ax1.set_xlabel('Number of Unlabeled Disjoint Broad Calibration Domains ($M_{cal}$)')
    ax1.set_ylabel('Zero-Post Macro-F1 (%)')
    ax1.set_title('(a) M3: Unlabeled Calibration Cost Curve on Mux & All-6 Protocols')
    ax1.legend(loc='lower right', fontsize=7.4, frameon=True)

    # Panel (b): M2 Single-Env SmallPre (4 SS Pre/dom) -> All 6 Protocols Post
    xp = np.arange(len(ALL_PROTOS))
    wb = 0.25
    for i, (arm, col) in enumerate([('Direct-Pre2Post', '#7F7F7F'), ('Conn1to1-Dual-Paired', '#FF7F0E'), ('Demux-Dual-Paired', '#D62728')]):
        vals = [float(m2['ExtraTrees']['scores'][arm]['per_proto_macro_f1'][p]) * 100.0 for p in ALL_PROTOS]
        off = (i - 1.0) * wb
        rects = ax2.bar(xp + off, vals, width=wb, color=col, label=f'ExtraTrees {arm}')
        for r in rects:
            hv = r.get_height()
            ax2.text(r.get_x() + r.get_width() / 2.0, hv + 1.0, f'{hv:.1f}',
                      ha='center', va='bottom', fontsize=6.5, fontweight='bold', color=col)
    ax2.axvline(3.5, color='#333333', linestyle='--', lw=1.1)
    ax2.set_xticks(xp)
    ax2.set_xticklabels([PROTO_SHORT[p] for p in ALL_PROTOS], fontsize=8.3)
    ax2.set_ylim(0.0, 108.0)
    ax2.set_ylabel('ExtraTrees Macro-F1 (%)')
    ax2.set_title('(b) M2: Single-Env Registry (4 SS Pre/dom Only) -> All 6 Proxy Protocols')
    ax2.legend(loc='lower left', fontsize=7.4, frameon=True)

    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(fig_dir / f'fig2_mux_cost_curve_and_smallpre.{ext}', dpi=220)
    plt.close(fig)


def render_all(summary_path: Path = SUMMARY_PATH) -> Path:
    _setup_matplotlib()
    summary = json.loads(summary_path.read_text(encoding='utf-8'))
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _plot_fig1(summary, FIG_DIR)
    _plot_fig2(summary, FIG_DIR)

    m1 = summary['suites']['m1_broad15_to_6proto_dom14']
    m2 = summary['suites']['m2_smallpre_ss4_to_6proto_dom14']
    m3 = summary['suites']['m3_cost_curve_dom14']
    par = summary['calibrated_proto_params']
    da = summary['disk_audit']
    au = summary['final_audit']

    lines = [
        '# 六协议统一解复用与突发反卷积标定可行性实验报告（1:1 流 + AnyTLS + Hysteria2）',
        '',
        '> **实验目的**：在不修改 `Pre-Tunnel` 业务底库格式与三大下游分类器结构的前提下，仅升级无标签信道逆算子 $g_p$——加入 **(1) 无标签拥塞比检测与线网伪子流间隙切分（Pseudo-Subflow Splitting）**、**(2) 载体新建/复用序号条件去填充（Carrier-Age Conditioning）** 与 **(3) 多尺度方向突发谱反卷积及集合 Soft-OT 对齐**——检验统一框架能否同时打通 `SS / VLESS / Trojan / VMess` 四大 `1:1` 流协议以及 `AnyTLS`（`K:M` 复用）和 `Hysteria2`（`N:1` 单 QUIC 复用）六大协议。',
        '> **代码与产物**：',
        '> - 实验包：[eval/proxytracer_mux_calib/](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_mux_calib/run_experiment.py)',
        '> - 特征与解复用逆算子：[features_mux.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_mux_calib/features_mux.py) · [calibrators_mux.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_mux_calib/calibrators_mux.py) · [models_mux.py](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/eval/proxytracer_mux_calib/models_mux.py)',
        '> - 汇总 JSON：[summary.json](file:///f:/Program/VSCode/MyGit/ProxyAnalysis/outputs/proxytracer-ptt-full/mux-calib/run-01/summary.json)',
        '',
        '---',
        '',
        '## 1. 无监督信道识别与资源 / 防泄漏审计',
        '',
        f'- **运行时与磁盘占用**：全流程耗时 **`{summary["total_seconds"]:.1f} s`**，峰值显存 **`{summary["peak_vram_mb"]:.1f} MiB`**，`mux-calib/` 总磁盘仅 **`{da["mux_dir_mb"]:.2f} MB`**，**`F:` 盘剩余 `{da["workspace_free_gb"]:.2f} GB`**。',
        f'- **零泄漏硬审计**：`zero_post_class_post_train_reads = {au["zero_post_class_post_train_reads"]}`，`cal_label_reads = {au["cal_label_reads"]}`，`pre_test_reads = {au["pre_test_reads"]}`，`test_post_reads = {au["test_post_reads"]}`，`models_sealed = {au["models_sealed"]}`；`Hysteria2` 与 `AnyTLS` 均实行访问内相对时间戳归一化，彻底阻断跨会话载体历史泄漏。',
        '- **无标签 $\\mathcal{C}_p$ 自动识别到的协议体制与最优切分阈值**：',
        '',
        '| 协议 | 无标签中位载体/内流比 $\\rho_p$ | 自适应最优切分间隙 $\\tau_p^*$ | 识别体制 |',
        '| :--- | :---: | :---: | :--- |',
    ]
    for p in ALL_PROTOS:
        info = par[p]
        regime = '1:1 双射流转发' if info['tau_ms'] is None else ('K:M 空闲池复用' if info['rho_p'] > 0.1 else 'N:1 单隧道全复用')
        tau_s = 'None (保持原连接)' if info['tau_ms'] is None else f'{info["tau_ms"]:.1f} ms'
        lines.append(f'| `{PROTO_SHORT[p]}` | `{info["rho_p"]:.4f}` | `{tau_s}` | {regime} |')

    lines.extend([
        '',
        '---',
        '',
        '## 2. Suite M1：零 `Post` 目标 14 域六协议统一评测（`Broad-Disjoint-15` 跨天无标签标定）',
        '',
        '![Six Protocol Mux Demux Ablation](figures/mux-calib-20261205/fig1_six_protocol_mux_ablation.png)',
        '',
        '| 分类器 | 对照方法 | `SS` | `VLESS` | `Trojan` | `VMess` | **`AnyTLS`** (`2.4x`) | **`Hysteria2`** (`50.5x`) | `Stream-4` 均值 | **`Mux-2` 均值** | **`All-6` 统一均值** | `Demux` vs `Direct` (`All-6`) 95% CI | `Demux` vs `Conn1to1` (`Mux-2`) 95% CI |',
        '| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |',
    ])
    for clf in CLF_ORDER:
        bt_all = m1[clf]['bootstrap']['all6']
        bt_m2 = m1[clf]['bootstrap']['mux2']
        for arm in ('Direct-Pre2Post', 'Unpaired-CalibMarginal', 'Unpaired-Shuffled', 'Visit-Paired-Carrier', 'Conn1to1-Dual-Paired', 'SubflowSplit-Paired', 'Demux-Dual-Paired'):
            sc = m1[clf]['scores'][arm]
            pp = sc['per_proto_macro_f1']
            ci_d = 'Ours' if arm == 'Demux-Dual-Paired' else _ci_str(bt_all[f'Demux_vs_{arm}'])
            ci_m = 'Ours' if arm == 'Demux-Dual-Paired' else _ci_str(bt_m2[f'Demux_vs_{arm}'])
            lines.append(
                f'| `{clf}` | `{arm}` | {_pct(pp["shadowsocks"])} | {_pct(pp["vless"])} | {_pct(pp["trojan"])} | {_pct(pp["vmess"])} | '
                f'**{_pct(pp["anytls"])}** | **{_pct(pp["hysteria2"])}** | {_pct(sc["stream4_macro_f1"])} | **{_pct(sc["mux2_macro_f1"])}** | '
                f'**{_pct(sc["macro_f1"])}** | {ci_d} | {ci_m} |'
            )

    lines.extend([
        '',
        '---',
        '',
        '## 3. Suite M2（单环境 `4 SS-Pre/类 -> 6 协议`）与 Suite M3（$M_{\\text{cal}}$ 标定成本曲线）',
        '',
        '![Mux Cost Curve and Single-Env SmallPre](figures/mux-calib-20261205/fig2_mux_cost_curve_and_smallpre.png)',
        '',
        '### 3.1 Suite M2：仅用 `4` 条 `Shadowsocks Pre` 底库跨六协议泛化（`ExtraTrees` 与其他模型）',
        '',
        '| 分类器 | 方法 | `SS` | `VLESS` | `Trojan` | `VMess` | **`AnyTLS`** | **`Hysteria2`** | **`Mux-2` 均值** | **`All-6` 均值** |',
        '| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |',
    ])
    for clf in CLF_ORDER:
        for arm in ('Direct-Pre2Post', 'Conn1to1-Dual-Paired', 'Demux-Dual-Paired'):
            sc = m2[clf]['scores'][arm]
            pp = sc['per_proto_macro_f1']
            lines.append(
                f'| `{clf}` | `{arm}` | {_pct(pp["shadowsocks"])} | {_pct(pp["vless"])} | {_pct(pp["trojan"])} | {_pct(pp["vmess"])} | '
                f'**{_pct(pp["anytls"])}** | **{_pct(pp["hysteria2"])}** | **{_pct(sc["mux2_macro_f1"])}** | **{_pct(sc["macro_f1"])}** |'
            )

    lines.extend([
        '',
        '### 3.2 Suite M3：标定网站数量 $M_{\\text{cal}}$ 敏感性曲线（`ExtraTrees`）',
        '',
        '| $M_{\\text{cal}}$ | `Conn1to1 AnyTLS` | `Demux AnyTLS` | `Conn1to1 Hy2` | `Demux Hy2` | `SubflowSplit Mux-2` | **`Demux Mux-2`** | **`Demux All-6`** |',
        '| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |',
    ])
    for k in sorted(m3.keys(), key=lambda x: int(x.split('_')[1])):
        m_num = int(k.split('_')[1])
        et = m3[k]['ExtraTrees']
        if m_num == 0:
            sc_d = et['Direct-Pre2Post']
            lines.append(
                f'| `0` (Direct) | {_pct(sc_d["per_proto_macro_f1"]["anytls"])} | — | {_pct(sc_d["per_proto_macro_f1"]["hysteria2"])} | — | — | {_pct(sc_d["mux2_macro_f1"])} | {_pct(sc_d["macro_f1"])} |'
            )
        else:
            c1 = et['Conn1to1-Dual-Paired']
            sf = et['SubflowSplit-Paired']
            dm = et['Demux-Dual-Paired']
            lines.append(
                f'| **`{m_num}`** | {_pct(c1["per_proto_macro_f1"]["anytls"])} | **{_pct(dm["per_proto_macro_f1"]["anytls"])}** | '
                f'{_pct(c1["per_proto_macro_f1"]["hysteria2"])} | **{_pct(dm["per_proto_macro_f1"]["hysteria2"])}** | '
                f'{_pct(sf["mux2_macro_f1"])} | **{_pct(dm["mux2_macro_f1"])}** | **{_pct(dm["macro_f1"])}** |'
            )

    REPORT_PATH.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'[Rendered] {REPORT_PATH}', flush=True)
    return REPORT_PATH


if __name__ == '__main__':
    render_all()
