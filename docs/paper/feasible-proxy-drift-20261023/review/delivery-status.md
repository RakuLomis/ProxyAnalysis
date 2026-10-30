# R3 manuscript delivery and QA

Date: 2026-10-23. Revision: R3, final polish after the R2 narrative and literature revision.

## Deliverables

- English IEEEtran journal-style main manuscript: **14 pages**, ten problem-oriented sections, and **43 cited references** from a verified 44-entry bibliography.
- Supplementary manuscript: **4 pages**, containing exact weights, codec details, original statistical families, fuller results, and the internal experiment crosswalk.
- Twelve vector figures: two diagrams with editable draw.io sources and ten Python empirical plots. Nine figures appear in the main manuscript; three uncertainty forests appear in the supplement.
- Twelve generated LaTeX tables, alongside the supplement's manually authored definition tables. Five tables appear in the main manuscript.
- Updated figure-data snapshots, publication hashes, claim map, literature verification, and R2/R3 change logs.
- Seven manuscript-specific tests covering input hashes, assets/citations, class-mass algebra, positive-support zero-threshold behavior, primary-family sizes, narrative/reference conventions, and the allocation table's scope.

## Editorial changes

The main text now follows the research problem rather than experiment chronology. It foregrounds the matched Quantile-Pair comparisons, the Joint-DFC result, and the supported Mean-Align comparison. Descriptive method names replace internal run labels. Observation scope, statistical scope, and untested settings are collected in Discussion rather than repeated throughout the abstract, method, and evaluation.

The revision preserves scientific distinctions: Mean-Align's positive comparison is not attributed to Prob-Pair; original inconclusive intervals remain inconclusive; positive-support quantiles remove a particular zero-atom crossing rather than guarantee classification; and the summary feasibility construction is not described as a complete TCP-session generator. The source library's labeled pre/post resources are distinguished from the target-C pairs used for drift fitting.

R3 adds a short introduction bridge, positive inference-scope wording in Figure 1, ALL/POS definitions in Figure 2's caption, Table V on allocation, and consistent BS notation. The allocation table separates H F1 from conditional generated-training-view CE. A check of the current source found that the reported duplicate comma and mixed transpose notation were already absent.

The original manuscript, figures, evidence, and two PDFs are preserved under `revisions/r1-original-20261023/`; the complete R2 is preserved under `revisions/r2-before-polish-20261023/`. The earlier manuscript in `docs/paper/proxy-boundary-correspondence/` is unchanged. No model, trained endpoint, original result, or statistical family was altered. This revision performed no training, inference, new bootstrap, packet-capture scan, actual H-pre read, target-U training numeric read, dependency-version change, Git commit, or push.

## Compilation and visual QA

Both PDFs were compiled using portable Tectonic 0.17.0. The previously verified official Windows archive SHA-256 is `F61CE51F0B0ADE1015B7DE7EF368541C5424E9756ECBD0D7AF97D6D48030845F`. The portable binary is under ignored `outputs/paper-tools-20261023/`; no global PATH or conda environment was changed.

All **18 final pages** were rendered, and all contact sheets plus representative full-size mathematical and result pages were visually inspected. Final logs contain **zero overfull boxes**, **zero undefined citations/references**, **zero empty pages**, and no unresolved question-mark markers. Eight main-text and fifteen supplementary underfull-spacing notices remain; no clipping or overlap was observed.

Final PDF SHA-256:

- Main: `50c7dd0af55c2f62ccf57a4558c2b152bb7173794cb49e9302160ee1c107d321`.
- Supplement: `6c0b9d0fbbbac189c0086e1c6cb8e5b847aa579dfdfed06f46a504b17d393f48`.

`build/qa/qa.json` records automatic checks and PDF hashes. Its manual-review flag describes a requirement beyond automated checks; the visual review reported above has also been completed.

## Author information

Author names, affiliations, funding, and final venue-specific submission declarations remain for the authors to supply. The manuscript is a reference draft; its scientific scope is stated in the Discussion.
