# Paired measurement and feasible proxy drift — new reference manuscript

New English IEEEtran journal-style draft, 23 October 2026. The previous manuscript in `../proxy-boundary-correspondence/` is unchanged. This is a reference draft, not a submission-ready paper or a new experiment.

## Reading order

- `build/main.pdf`: compiled 12-page main manuscript.
- `build/supplement.pdf`: compiled three-page supplementary manuscript.
- `main.tex`: main manuscript, ten problem-oriented sections under `sections/`.
- `supplement.tex`: exact weights/codec details, original primary families, historical controls and cohort boundaries.
- `review/writing-notes-zh.md`: Chinese explanation of the narrative and corrections to the proposed outline.
- `evidence/claim-map.md`: local evidence sources for scientific claims.
- `figures/source/*.drawio`: editable framework/observation diagrams.
- `figures/generated/`: Python-generated empirical PDFs/PNGs and diagram previews.
- `tables/`: generated LaTeX tables; captions distinguish overall CE from U-only CE.

The conceptual manuscript name **ProxyTracer** describes the assembled pipeline; it does not rename TrafficTracer or claim that a new application has been implemented. The evaluated post input is an offline-delimited visit summary, not a proven index-free online interface.

## Build and inspection

Use the existing Pytorch312 environment for empirical figures:

```powershell
& 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' -I -X utf8 eval/feasible_proxy_drift_paper/build_evidence.py
& 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' -I -X utf8 eval/feasible_proxy_drift_paper/make_diagrams.py
```

Open this project in the Codex LaTeX editor, or use an IEEEtran-capable TeX installation with BibTeX and repeat compilation. No dependency versions or conda packages are changed by the manuscript build. Diagram preview PDFs are generated from the same node/edge specification as their draw.io sources; they are not claimed to be draw.io Desktop exports.

For the verified portable build on this machine:

```powershell
powershell -File eval/feasible_proxy_drift_paper/build_paper.ps1 -Tectonic 'F:/Program/VSCode/MyGit/ProxyAnalysis/outputs/paper-tools-20261023/tectonic-0.17.0/tectonic.exe'
& 'D:/Tools/Anaconda/envs/Pytorch312/python.exe' -I -X utf8 -m pytest eval/feasible_proxy_drift_paper/test_paper.py -q -p no:cacheprovider
```

The portable tool and public TeX cache are local build dependencies, not experimental dependencies. The original Codex built-in compile attempt timed out; successful PDFs were then compiled locally with official portable Tectonic 0.17.0. See `review/delivery-status.md` for final checks.

## Result interpretation

The central frozen configuration is CC1 `CC-P-V` (later `L-P`), with full-H F1_U 85.8950%. Its six registered intervals all include zero. The positive PQ2 comparison is against the historical H96-P-small pipeline, not proof of exact-pair superiority over every same-representation control. The positive +1.9690pp interval against S belongs to **CMA1 P-Align**, not CC1. TRC1 M-P's 86.1654% is a descriptive point estimate, not a newly selected confirmatory winner.

The reference article influences only organization (problem, challenges, feasibility, modules, modular evaluation). No text or figures are copied. Author affiliations, funding, venue acceptance, and unavailable external validation are not fabricated.

No new fitting, inference, bootstrap, PCAP scan, target H-pre read, target-U training numeric read, Git push, or public data release accompanies this draft.
