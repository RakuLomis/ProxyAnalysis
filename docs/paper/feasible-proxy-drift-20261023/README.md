# Paired measurement and feasible proxy drift — new reference manuscript

English IEEEtran journal-style draft, revised 23 October 2026 (R3, final polish). This revision refines the introduction and figure wording, adds a compact allocation table, and standardizes probability-score notation. R2's problem-driven exposition, descriptive method names, and registered results remain unchanged. The earlier manuscript in `../proxy-boundary-correspondence/` is unchanged.

## Reading order

- `build/main.pdf`: revised 14-page main manuscript with 43 cited references.
- `build/supplement.pdf`: revised four-page supplementary manuscript.
- `main.tex`: main manuscript, ten problem-oriented sections under `sections/`.
- `supplement.tex`: exact weights/codec details, original primary families, historical controls and cohort boundaries.
- `review/writing-notes-zh.md`: Chinese explanation of the narrative and corrections to the proposed outline.
- `review/r2-change-log.md`: changes in this revision.
- `review/r3-polish-log.md`: final-polish changes and the allocation table's data scope.
- `evidence/claim-map.md`: local evidence sources for scientific claims.
- `figures/source/*.drawio`: editable framework/observation diagrams.
- `figures/generated/`: Python-generated empirical PDFs/PNGs and diagram previews.
- `tables/`: generated LaTeX tables; captions distinguish overall CE from U-only CE.
- `revisions/r1-original-20261023/`: preserved original sources, assets, evidence, and 12/3-page PDFs.
- `revisions/r2-before-polish-20261023/`: preserved R2 sources, assets, evidence, and 14/4-page PDFs.

**ProxyTracer** integrates TrafficTracer-based measurement, joint representation, conditional generation, and post-only classification. Implementation identifiers map to the paper's method names in `evidence/naming-r2.json`. Observation scope is stated in the threat model and discussion.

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

## Scientific results and nomenclature

Evaluation foregrounds Quantile-Pair's three positive matched-representation comparisons, Joint-DFC's +5.5454pp contrast over Hist-Pair, and Mean-Align's +1.9690pp contrast over strong Joint-Post. Every original control and interval remains in the main text or supplement.

Prob-Pair is the original `CC-P-V`/`L-P`; Mean-Align is `P-Align`; Drift-Mean/Risk are `M-P`/`R-P`. Uncertainty in the finer controls accompanies the corresponding results. The bibliography contains 44 entries, 43 cited; the remaining mmEar entry is retained only as the writing reference.

The reference article influences only organization (problem, challenges, feasibility, modules, modular evaluation). No text or figures are copied. Author affiliations, funding, venue acceptance, and unavailable external validation are not fabricated.

No new fitting, inference, bootstrap, PCAP scan, target H-pre read, target-U training numeric read, Git push, or public data release accompanies this draft.
