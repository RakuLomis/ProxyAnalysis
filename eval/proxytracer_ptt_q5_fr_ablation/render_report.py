"""Generate Q5 VLESS ablation summary figures from sealed summary.json."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SUMMARY_PATH = ROOT / 'outputs/proxytracer-ptt-full/q5-fr-ablation/run-01/summary.json'
FIG_DIR = ROOT / 'docs/proxytracer-ptt-full/figures/q5-fr-ablation-20261203'


def _load():
    return json.loads(SUMMARY_PATH.read_text(encoding='utf-8'))


def plot_dom5(summary):
    sc = summary['scores']
    entries = [
        ('Q4 J-S\n(Shortcut)', 81.33, 56.97, 1.0781, 1.3051),
        ('Q4 J-P\n(Shortcut)', 85.63, 63.89, 1.0249, 1.1906),
        ('Orig-LR', sc['Orig-LR:LR:DOM:inner']['macro_f1']*100, sc['Orig-LR:LR:DOM:outer']['macro_f1']*100,
         sc['Orig-LR:LR:DOM:inner']['ce'], sc['Orig-LR:LR:DOM:outer']['ce']),
        ('Robust-LR', sc['Robust-LR:LR:DOM:inner']['macro_f1']*100, sc['Robust-LR:LR:DOM:outer']['macro_f1']*100,
         sc['Robust-LR:LR:DOM:inner']['ce'], sc['Robust-LR:LR:DOM:outer']['ce']),
        ('V0-S\n(FR Only)', sc['V0_fr:S:DOM:inner']['macro_f1']*100, sc['V0_fr:S:DOM:outer']['macro_f1']*100,
         sc['V0_fr:S:DOM:inner']['ce'], sc['V0_fr:S:DOM:outer']['ce']),
        ('V0-P\n(FR Only)', sc['V0_fr:P:DOM:inner']['macro_f1']*100, sc['V0_fr:P:DOM:outer']['macro_f1']*100,
         sc['V0_fr:P:DOM:inner']['ce'], sc['V0_fr:P:DOM:outer']['ce']),
        ('V1-S\n(PTT+rSTAT)', sc['V1_ptt_stat:S:DOM:inner']['macro_f1']*100, sc['V1_ptt_stat:S:DOM:outer']['macro_f1']*100,
         sc['V1_ptt_stat:S:DOM:inner']['ce'], sc['V1_ptt_stat:S:DOM:outer']['ce']),
        ('V1-P\n(PTT+rSTAT)', sc['V1_ptt_stat:P:DOM:inner']['macro_f1']*100, sc['V1_ptt_stat:P:DOM:outer']['macro_f1']*100,
         sc['V1_ptt_stat:P:DOM:inner']['ce'], sc['V1_ptt_stat:P:DOM:outer']['ce']),
        ('V2-S\n(PTT+FR)', sc['V2_ptt_fr:S:DOM:inner']['macro_f1']*100, sc['V2_ptt_fr:S:DOM:outer']['macro_f1']*100,
         sc['V2_ptt_fr:S:DOM:inner']['ce'], sc['V2_ptt_fr:S:DOM:outer']['ce']),
        ('V2-PT\n(PTT+FR)', sc['V2_ptt_fr:PT:DOM:inner']['macro_f1']*100, sc['V2_ptt_fr:PT:DOM:outer']['macro_f1']*100,
         sc['V2_ptt_fr:PT:DOM:inner']['ce'], sc['V2_ptt_fr:PT:DOM:outer']['ce']),
        ('V2-G\n(PTT+FR)', sc['V2_ptt_fr:G:DOM:inner']['macro_f1']*100, sc['V2_ptt_fr:G:DOM:outer']['macro_f1']*100,
         sc['V2_ptt_fr:G:DOM:inner']['ce'], sc['V2_ptt_fr:G:DOM:outer']['ce']),
        ('V2-P\n(PTT+FR)', sc['V2_ptt_fr:P:DOM:inner']['macro_f1']*100, sc['V2_ptt_fr:P:DOM:outer']['macro_f1']*100,
         sc['V2_ptt_fr:P:DOM:inner']['ce'], sc['V2_ptt_fr:P:DOM:outer']['ce']),
        ('V3-S\n(Tri)', sc['V3_ptt_fr_stat:S:DOM:inner']['macro_f1']*100, sc['V3_ptt_fr_stat:S:DOM:outer']['macro_f1']*100,
         sc['V3_ptt_fr_stat:S:DOM:inner']['ce'], sc['V3_ptt_fr_stat:S:DOM:outer']['ce']),
        ('V3-P\n(Tri)', sc['V3_ptt_fr_stat:P:DOM:inner']['macro_f1']*100, sc['V3_ptt_fr_stat:P:DOM:outer']['macro_f1']*100,
         sc['V3_ptt_fr_stat:P:DOM:inner']['ce'], sc['V3_ptt_fr_stat:P:DOM:outer']['ce']),
    ]

    labels = [e[0] for e in entries]
    in_f1 = [e[1] for e in entries]
    out_f1 = [e[2] for e in entries]
    in_ce = [e[3] for e in entries]
    out_ce = [e[4] for e in entries]

    x = np.arange(len(labels))
    w = 0.38
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.5, 7.8), sharex=True, gridspec_kw={'height_ratios': [1.25, 1.0]})

    b1 = ax1.bar(x - w/2, in_f1, w, label='Inner-CV (90 OOF)', color='#4C72B0', alpha=0.9)
    b2 = ax1.bar(x + w/2, out_f1, w, label='Outer-Rep1 (30 Test)', color='#DD8452', alpha=0.95)
    ax1.axhline(66.10, color='#666666', linestyle='--', linewidth=1.0, label='Orig-LR Outer (66.10%)')
    ax1.set_ylabel('DOM5 Macro-F1 (%)')
    ax1.set_ylim(45, 94)
    ax1.grid(axis='y', linestyle=':', alpha=0.5)
    ax1.legend(loc='upper right', ncol=3, frameon=True, fontsize=9)
    ax1.set_title('VLESS DOM5: Anti-Short-Circuit PTT-Full + FR-Seq Ablation (Inner-CV vs Outer-Rep1)', fontsize=12, fontweight='bold')
    for rect in list(b1) + list(b2):
        h = rect.get_height()
        ax1.text(rect.get_x() + rect.get_width()/2, h + 0.6, f'{h:.1f}', ha='center', va='bottom', fontsize=7.5)

    c1 = ax2.bar(x - w/2, in_ce, w, label='Inner-CV CE', color='#55A868', alpha=0.88)
    c2 = ax2.bar(x + w/2, out_ce, w, label='Outer-Rep1 CE', color='#C44E52', alpha=0.9)
    ax2.set_ylabel('Cross-Entropy (nats, lower is better)')
    ax2.set_ylim(0, 3.85)
    ax2.grid(axis='y', linestyle=':', alpha=0.5)
    ax2.legend(loc='upper right', ncol=2, frameon=True, fontsize=9)
    for rect in list(c1) + list(c2):
        h = rect.get_height()
        ax2.text(rect.get_x() + rect.get_width()/2, h + 0.05, f'{h:.2f}', ha='center', va='bottom', fontsize=7.5)

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.5)
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(FIG_DIR / f'dom5-inner-outer-comparison.{ext}', dpi=220)
    plt.close(fig)


def plot_url30(summary):
    sc = summary['scores']
    entries = [
        ('Q3 S-V\n(No FR)', None, 5.56, None, 2.9745, None, None),
        ('Q3 P-V\n(No FR)', None, 0.83, None, 2.7552, None, None),
        ('Orig-LR', sc['Orig-LR:LR:URL:inner']['macro_f1']*100, sc['Orig-LR:LR:URL:outer']['macro_f1']*100,
         sc['Orig-LR:LR:URL:inner']['ce'], sc['Orig-LR:LR:URL:outer']['ce'],
         sc['Orig-LR:LR:URL:inner']['top3_accuracy']*100, sc['Orig-LR:LR:URL:outer']['top3_accuracy']*100),
        ('Robust-LR', sc['Robust-LR:LR:URL:inner']['macro_f1']*100, sc['Robust-LR:LR:URL:outer']['macro_f1']*100,
         sc['Robust-LR:LR:URL:inner']['ce'], sc['Robust-LR:LR:URL:outer']['ce'],
         sc['Robust-LR:LR:URL:inner']['top3_accuracy']*100, sc['Robust-LR:LR:URL:outer']['top3_accuracy']*100),
        ('V0-S\n(FR Only)', sc['V0_fr:S:URL:inner']['macro_f1']*100, sc['V0_fr:S:URL:outer']['macro_f1']*100,
         sc['V0_fr:S:URL:inner']['ce'], sc['V0_fr:S:URL:outer']['ce'],
         sc['V0_fr:S:URL:inner']['top3_accuracy']*100, sc['V0_fr:S:URL:outer']['top3_accuracy']*100),
        ('V0-P\n(FR Only)', sc['V0_fr:P:URL:inner']['macro_f1']*100, sc['V0_fr:P:URL:outer']['macro_f1']*100,
         sc['V0_fr:P:URL:inner']['ce'], sc['V0_fr:P:URL:outer']['ce'],
         sc['V0_fr:P:URL:inner']['top3_accuracy']*100, sc['V0_fr:P:URL:outer']['top3_accuracy']*100),
        ('V1-S\n(PTT+rSTAT)', sc['V1_ptt_stat:S:URL:inner']['macro_f1']*100, sc['V1_ptt_stat:S:URL:outer']['macro_f1']*100,
         sc['V1_ptt_stat:S:URL:inner']['ce'], sc['V1_ptt_stat:S:URL:outer']['ce'],
         sc['V1_ptt_stat:S:URL:inner']['top3_accuracy']*100, sc['V1_ptt_stat:S:URL:outer']['top3_accuracy']*100),
        ('V1-P\n(PTT+rSTAT)', sc['V1_ptt_stat:P:URL:inner']['macro_f1']*100, sc['V1_ptt_stat:P:URL:outer']['macro_f1']*100,
         sc['V1_ptt_stat:P:URL:inner']['ce'], sc['V1_ptt_stat:P:URL:outer']['ce'],
         sc['V1_ptt_stat:P:URL:inner']['top3_accuracy']*100, sc['V1_ptt_stat:P:URL:outer']['top3_accuracy']*100),
        ('V2-S\n(PTT+FR)', sc['V2_ptt_fr:S:URL:inner']['macro_f1']*100, sc['V2_ptt_fr:S:URL:outer']['macro_f1']*100,
         sc['V2_ptt_fr:S:URL:inner']['ce'], sc['V2_ptt_fr:S:URL:outer']['ce'],
         sc['V2_ptt_fr:S:URL:inner']['top3_accuracy']*100, sc['V2_ptt_fr:S:URL:outer']['top3_accuracy']*100),
        ('V2-PT\n(PTT+FR)', sc['V2_ptt_fr:PT:URL:inner']['macro_f1']*100, sc['V2_ptt_fr:PT:URL:outer']['macro_f1']*100,
         sc['V2_ptt_fr:PT:URL:inner']['ce'], sc['V2_ptt_fr:PT:URL:outer']['ce'],
         sc['V2_ptt_fr:PT:URL:inner']['top3_accuracy']*100, sc['V2_ptt_fr:PT:URL:outer']['top3_accuracy']*100),
        ('V2-G\n(PTT+FR)', sc['V2_ptt_fr:G:URL:inner']['macro_f1']*100, sc['V2_ptt_fr:G:URL:outer']['macro_f1']*100,
         sc['V2_ptt_fr:G:URL:inner']['ce'], sc['V2_ptt_fr:G:URL:outer']['ce'],
         sc['V2_ptt_fr:G:URL:inner']['top3_accuracy']*100, sc['V2_ptt_fr:G:URL:outer']['top3_accuracy']*100),
        ('V2-P\n(PTT+FR)', sc['V2_ptt_fr:P:URL:inner']['macro_f1']*100, sc['V2_ptt_fr:P:URL:outer']['macro_f1']*100,
         sc['V2_ptt_fr:P:URL:inner']['ce'], sc['V2_ptt_fr:P:URL:outer']['ce'],
         sc['V2_ptt_fr:P:URL:inner']['top3_accuracy']*100, sc['V2_ptt_fr:P:URL:outer']['top3_accuracy']*100),
        ('V3-S\n(Tri)', sc['V3_ptt_fr_stat:S:URL:inner']['macro_f1']*100, sc['V3_ptt_fr_stat:S:URL:outer']['macro_f1']*100,
         sc['V3_ptt_fr_stat:S:URL:inner']['ce'], sc['V3_ptt_fr_stat:S:URL:outer']['ce'],
         sc['V3_ptt_fr_stat:S:URL:inner']['top3_accuracy']*100, sc['V3_ptt_fr_stat:S:URL:outer']['top3_accuracy']*100),
        ('V3-P\n(Tri)', sc['V3_ptt_fr_stat:P:URL:inner']['macro_f1']*100, sc['V3_ptt_fr_stat:P:URL:outer']['macro_f1']*100,
         sc['V3_ptt_fr_stat:P:URL:inner']['ce'], sc['V3_ptt_fr_stat:P:URL:outer']['ce'],
         sc['V3_ptt_fr_stat:P:URL:inner']['top3_accuracy']*100, sc['V3_ptt_fr_stat:P:URL:outer']['top3_accuracy']*100),
    ]

    labels = [e[0] for e in entries]
    x = np.arange(len(labels))
    w = 0.38
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13.5, 7.8), sharex=True, gridspec_kw={'height_ratios': [1.2, 1.0]})

    in_f1 = [0.0 if e[1] is None else e[1] for e in entries]
    out_f1 = [e[2] for e in entries]
    b1 = ax1.bar(x - w/2, in_f1, w, label='Inner-CV Macro-F1 (90 OOF)', color='#4C72B0', alpha=0.9)
    b2 = ax1.bar(x + w/2, out_f1, w, label='Outer-Rep1 Macro-F1 (30 Test)', color='#DD8452', alpha=0.95)
    for idx, e in enumerate(entries):
        if e[1] is None:
            b1[idx].set_alpha(0.0)
    ax1.axhline(10.0, color='#666666', linestyle='--', linewidth=1.0, label='Orig-LR Outer (10.0%)')
    ax1.set_ylabel('URL30 Top-1 Macro-F1 (%)')
    ax1.set_ylim(0, 27.5)
    ax1.grid(axis='y', linestyle=':', alpha=0.5)
    ax1.legend(loc='upper left', ncol=3, frameon=True, fontsize=9)
    ax1.set_title('VLESS URL30 Fine-Grained Recognition: Top-1 Macro-F1 and Top-3 Accuracy / CE', fontsize=12, fontweight='bold')
    for idx, rect in enumerate(b1):
        if entries[idx][1] is not None:
            ax1.text(rect.get_x() + rect.get_width()/2, rect.get_height() + 0.4, f'{rect.get_height():.1f}', ha='center', va='bottom', fontsize=7.5)
    for rect in b2:
        ax1.text(rect.get_x() + rect.get_width()/2, rect.get_height() + 0.4, f'{rect.get_height():.1f}', ha='center', va='bottom', fontsize=7.5)

    out_top3 = [0.0 if e[6] is None else e[6] for e in entries]
    out_ce = [e[4] for e in entries]
    t_bars = ax2.bar(x - w/2, out_top3, w, label='Outer-Rep1 Top-3 Acc (%)', color='#8172B3', alpha=0.9)
    for idx, e in enumerate(entries):
        if e[6] is None:
            t_bars[idx].set_alpha(0.0)
    ax2.set_ylabel('Outer-Rep1 Top-3 Accuracy (%)', color='#5A4A8A')
    ax2.set_ylim(0, 62)
    ax2.grid(axis='y', linestyle=':', alpha=0.5)

    ax2_r = ax2.twinx()
    c_bars = ax2_r.bar(x + w/2, out_ce, w, label='Outer-Rep1 CE (nats)', color='#C44E52', alpha=0.85)
    ax2_r.set_ylabel('Outer-Rep1 Cross-Entropy (nats)', color='#9B2D30')
    ax2_r.set_ylim(0, 8.6)
    for idx, rect in enumerate(t_bars):
        if entries[idx][6] is not None:
            ax2.text(rect.get_x() + rect.get_width()/2, rect.get_height() + 1.0, f'{rect.get_height():.1f}', ha='center', va='bottom', fontsize=7.5)
    for rect in c_bars:
        ax2_r.text(rect.get_x() + rect.get_width()/2, rect.get_height() + 0.12, f'{rect.get_height():.2f}', ha='center', va='bottom', fontsize=7.5)

    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2_r.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc='upper right', ncol=2, frameon=True, fontsize=9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.5)
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(FIG_DIR / f'url30-ablation-comparison.{ext}', dpi=220)
    plt.close(fig)


def plot_outer_confusions(summary):
    sc = summary['scores']
    dom_short = ['Bing', 'MDN', 'GitHub', 'Wiki', 'YouTube']
    q4_jp_cm = np.array([
        [3, 0, 0, 2, 0],
        [0, 5, 0, 0, 0],
        [0, 0, 4, 1, 0],
        [0, 4, 0, 1, 0],
        [3, 0, 0, 0, 7],
    ])
    panels = [
        ('Q4-O1 J-P (Shortcut)\nF1=63.89%, CE=1.19', q4_jp_cm),
        ('Robust-LR\nF1=65.97%, CE=0.81', np.array(sc['Robust-LR:LR:DOM:outer']['confusion_matrix'])),
        ('V1-P (No-Shortcut PTT+rSTAT)\nF1=72.82%, CE=0.65', np.array(sc['V1_ptt_stat:P:DOM:outer']['confusion_matrix'])),
        ('V2-P (STAT178-Free PTT+FR)\nF1=79.16%, CE=0.38', np.array(sc['V2_ptt_fr:P:DOM:outer']['confusion_matrix'])),
    ]

    fig, axes = plt.subplots(1, 4, figsize=(15.5, 4.2), sharey=True)
    for ax, (title, cm) in zip(axes, panels):
        row_norm = cm / np.maximum(1, cm.sum(axis=1, keepdims=True))
        ax.imshow(row_norm, cmap='Blues', vmin=0.0, vmax=1.0)
        ax.set_title(title, fontsize=10, fontweight='bold')
        ax.set_xticks(range(5))
        ax.set_xticklabels(dom_short, rotation=30, ha='right', fontsize=8.5)
        ax.set_yticks(range(5))
        ax.set_yticklabels(dom_short, fontsize=9)
        ax.set_xlabel('Predicted')
        for r in range(5):
            for c in range(5):
                val = int(cm[r, c])
                txt_color = 'white' if row_norm[r, c] > 0.55 else '#111111'
                ax.text(c, r, str(val), ha='center', va='center', color=txt_color, fontsize=10, fontweight='bold' if r == c else 'normal')
    axes[0].set_ylabel('True Domain')
    fig.suptitle('Outer-Rep1 (n=30) DOM5 Confusion Matrices: Resolving Shortcut Overfitting & Outlier Flip', fontsize=12, fontweight='bold')
    fig.tight_layout()
    for ext in ('png', 'pdf'):
        fig.savefig(FIG_DIR / f'outer-dom5-confusions.{ext}', dpi=220)
    plt.close(fig)


def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    summary = _load()
    plot_dom5(summary)
    plot_url30(summary)
    plot_outer_confusions(summary)
    print('Saved Q5 figures to', FIG_DIR)


if __name__ == '__main__':
    main()
