# Scientific claim-to-source map

R3 retains R2's `naming-r2.json` and the unchanged original comparison families. The compact allocation table adds a presentation of already-frozen H scores and generated-training-view diagnostics, not a new experiment. Expanded reference verification is in `literature-r2.md`.

All paths below are relative to the repository root. The new manuscript never reads actual H-pre, target-U training values, model/kernel tensors, or packet traces. The figure snapshot has exact numeric input paths and hashes in `figure-data.json` and `figure-manifest.json`.

| Manuscript claim / scope | Primary local source | Interpretation |
| --- | --- | --- |
| 480 visits / 30 contents / 23,566 pairs; four TCP deployments | `docs/protocol-positive-quantile-drift/design-steps-results-report-20261019.md`, sections 2–3; `docs/context-conditional-channel/complete-report.md` | Visits are classification units; connection pairs are not independent labeled samples |
| C/U/H permissions and global content isolation | same reports; `eval/context_conditional_channel/capabilities.py`, `learning.py` | Target is partially calibrated, not completely unseen; no endpoint identifiers as features |
| Protocol/version facts | `docs/mihomo-protocol-drift-analysis-20261003.md`; `docs/protocol-probability-drift/formal-report.md`; `outputs/mihomo-protocol-audit-20261003/manifest.json` | Captured-build and reference Meta differ; 84 frozen source hashes were read-only verified; parent directory access unavailable during writing |
| Composite probability scores and eight positive comparisons | `docs/protocol-probability-drift/formal-report.md` | Ten-univariate weighted composite score, not a full joint density, Shannon MI, or business gain |
| Representation/codec definitions | `eval/context_conditional_channel/representation.py`, `feasible_connection.py` | Marginal summaries; necessary integer constraints only |
| Conditional 13-input Ridge and LOCO cloud | `eval/context_conditional_channel/center.py`, `residual_pool.py`, `sampler.py` | Ridge predicts standardized encoded change; raw encoded residuals; no fresh noise model claim |
| Four slots / exact class mass | `eval/context_conditional_channel/learning.py` | Symmetric replacement fraction, not equal absolute generated C/U per-class mass; weighted CE not divided by rows |
| Historical H96 and allocation results | `docs/role-asymmetric-transfer-v1-20261017/full-nr2/results-analysis-20261018.md` | H96-S CE_U=.950498, not .861347; latter belongs to P-small |
| Allocation table: four H F1 values and three generated-view CE pairs | `outputs/role-asymmetric-transfer-v1-20261017/full-nr2-01/scores/pooled.parquet`; `outputs/role-asymmetric-transfer-v1-20261017/full-nr2-01/allocation-diagnostic-20261018/summary.json`; `eval/role_asymmetric_transfer_nr2_full/weight_schedule.py` | CE is conditional training-view loss averaged over 60 roles, not H risk. Missing-class-only Gen-C has zero training mass; Full replacement CE was not covered and is left absent |
| PQ1 outcomes and failed zero cases | `docs/protocol-quantile-drift/complete-report.md`; corresponding `scores/primary.json` | Three matched-control positive comparisons; old-H96 comparison uncertain |
| PQ2 main positive comparison | `docs/protocol-positive-quantile-drift/tables/primary.md`; original scores | +5.5454pp vs historical H96-P-small, not isolated exact-identity effect |
| PQ2 zero-case diagnostics | `docs/protocol-positive-quantile-drift/tables/known-zero-cases.md` | Both POS Pair predictions still incorrect; true-class CE reduced |
| Common-truth 1,920 LOCO models | `docs/protocol-positive-quantile-drift/common-truth-loco-report.md` | Same real post target; log totals, summed histogram-block L1, standardized encoded improvement modest |
| CC1 P-V and six inconclusive comparisons | `docs/context-conditional-channel/tables/primary.md`, `pooled.md` | L-P alias refers to CC-P-V, not H96 P-small; no evidence for necessity of V synchronization |
| AD1 factorial controls | `docs/role-asymmetric-transfer-v1-20261017/ad1-2x2-01/results-interpretation-20261018.md` | Four main-effect intervals include zero; no common-mode cancellation theorem |
| Full NER1 | `docs/deproxy-moment-game-v1-20261016/full-NER1-complete-results-analysis-20261017.md` | Complete H; recovery scale record is training-path only; std squared-error ratio about12.24 |
| OR1 | `docs/output-orthogonal-readout-round1-20261015/complete-report.md` | 12 source tasks,96 visits,6 contents; NOT formal H |
| JAT1 | `docs/joint-associated-post-classifier-20261016/complete-report.md` | Complete H negative relative to P-small; gradient conflict is not a causal intervention |
| CMA1 positive S contrast | `docs/c-mean-task-alignment/CMA1-full-experiment-report-20261021.md` | +1.9690pp [+.0456,+3.8813] belongs to P-Align, not CC1; L-P and group comparisons uncertain |
| TRC1 Full-RR2 complete results | `docs/task-risk-consistency-control/full-rr2-01/Full-RR2-detailed-experiment-report-20261023.md`; original `outer/scores/primary.json` | R-P main candidate; M-P descriptive; all six primary intervals cross zero |
| W/T separate 18 contrasts | `docs/extend-calibration-20260930/v3-cohort-and-observation.md`, `formal-v3-results.md` | Separate same-deployment cross-business setting; do not transfer effect sizes to current task |
| Hy2 historical window result | `docs/hy2-window-calibration-0916/summary.md` | 100 visits/25 contents/five classes; not main four-TCP task or a defense intervention |
| O1 observation pilot | `docs/p-small-observation-validation/o1-pilot-report-20261010.md` | 24 PCAP pilot;1235 qualified connection replay; nine missing-SYN endpoints; no new classification |

## Literature verification

References were checked against primary publication/author/standards pages on 2026-10-23: NDSS CUMUL/FlowPrint proceedings, IEEE AppScanner DOI, author arXiv for DF and DeepCorr, AAAI CORAL, PMLR Zhao et al., ICLR/arXiv generalized distillation, CVF modality hallucination, JMLR Cawley/Talbot, and historical RFC8446 record framing. The supplied mmEar text informs organization only; its DOI landing page was unavailable to the web tool, so its metadata source is explicitly the user-supplied article. No priority claim or exhaustive survey follows from this bounded bibliography.
