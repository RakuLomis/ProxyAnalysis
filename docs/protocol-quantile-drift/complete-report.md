# PQ1 full internal evaluation

## Status and scope

All 60 roles completed. 480 visits, 30 global contents, four TCP deployments. No H-pre or target-U training values; historical cohort, not external blind validation.

## Pooled results

| arm               |   F1_all |     F1_U |     F1_C |   accuracy |       CE |    Brier |
|:------------------|---------:|---------:|---------:|-----------:|---------:|---------:|
| H96-S             | 0.804617 | 0.772708 | 0.820571 |   0.807639 | 0.675111 | 0.299617 |
| H96-P-small       | 0.817674 | 0.796931 | 0.828046 |   0.819444 | 0.640659 | 0.284811 |
| H107-S            | 0.846512 | 0.813473 | 0.863031 |   0.849306 | 0.492347 | 0.229201 |
| Q71-E-S           | 0.842113 | 0.820651 | 0.852844 |   0.845139 | 0.580055 | 0.245654 |
| Q71-B-S           | 0.803731 | 0.785447 | 0.812872 |   0.806250 | 0.700548 | 0.296995 |
| Q131-S            | 0.831745 | 0.816156 | 0.839539 |   0.833333 | 0.615438 | 0.253909 |
| Q131-RawPre-small | 0.837667 | 0.820422 | 0.846289 |   0.839583 | 0.600573 | 0.250394 |
| Q131-P-small      | 0.850755 | 0.841571 | 0.855346 |   0.852083 | 0.577511 | 0.240536 |
| Q131-G-small      | 0.833964 | 0.819001 | 0.841445 |   0.836111 | 0.575094 | 0.254317 |

## Four primary comparisons (joint 98.75% intervals)

| candidate    | reference         |   delta_F1_U |   CI98_75_low |   CI98_75_high | positive_increment   |
|:-------------|:------------------|-------------:|--------------:|---------------:|:---------------------|
| Q131-P-small | H96-P-small       |     0.044640 |     -0.009512 |       0.091840 | False                |
| Q131-P-small | Q131-S            |     0.025415 |      0.010219 |       0.044704 | True                 |
| Q131-P-small | Q131-RawPre-small |     0.021149 |      0.005184 |       0.038825 | True                 |
| Q131-P-small | Q131-G-small      |     0.022571 |      0.009901 |       0.036282 | True                 |

## Practice cost

```json
{
  "overall_C_F1_cost": -0.02730060091064383,
  "deployment_C_cost": {
    "shadowsocks": -0.017423774458325103,
    "trojan": -0.01910892654018903,
    "vless": -0.023437301472956196,
    "vmess": -0.04923240117110498
  },
  "passed": true
}
```

## Boundaries

Finite quantiles omit temporal and joint detail. Necessary feasible summaries are not generated TCP sessions. Conditional centers are not a fully validated probability kernel. P-G tests the pipeline correspondence granularity, not pure flow-identity mutual information. Input relies on the registered offline-associated common TCP cohort and browser-based window. All negative and uncertain endpoints are retained.
