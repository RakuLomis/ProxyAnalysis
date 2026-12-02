# PTT-Q1：VLESS DOM局部能力结果

本模块完成纯post充分训练、三内折选择和单外折评价。测试为30次独立访问；不是完整40角色结果。

| 管线 | macro-F1 | accuracy | CE | Brier |
|---|---:|---:|---:|---:|
| Full-SUP | 26.0504% | 36.6667% | 1.302956 | 0.690723 |
| 匹配STAT178-LR | 66.0952% | 73.3333% | 3.492402 | 0.428099 |
| 差值 | -40.045pp | -36.667pp | -2.189447 | +0.262624 |

修复5次、新增16次错误。输入表示不同，差异不能单独归因GAT；未进行显著性声明。

选择与OOF：

```json
{
  "choices": 6,
  "fixed_final_seed": 20261113,
  "inner_folds": 3,
  "module": "DOM",
  "result": {
    "candidates": [
      {
        "CE": 3.099182107835741,
        "candidate": {
          "arm": "Full-SUP",
          "id": "U1-rate-E40",
          "lr_a": 0.001,
          "lr_b": 0.0005,
          "recipe_id": "U1-rate",
          "stage_a_epochs": 0,
          "stage_b_epochs": 40,
          "weight_decay": 0.0001
        },
        "macro_F1": 0.20902255639097742
      },
      {
        "CE": 2.5262596497969936,
        "candidate": {
          "arm": "Full-SUP",
          "id": "U1-rate-E100",
          "lr_a": 0.001,
          "lr_b": 0.0005,
          "recipe_id": "U1-rate",
          "stage_a_epochs": 0,
          "stage_b_epochs": 100,
          "weight_decay": 0.0001
        },
        "macro_F1": 0.1958065873934547
      },
      {
        "CE": 3.9407128868657777,
        "candidate": {
          "arm": "Full-SUP",
          "id": "U1-rate-E200",
          "lr_a": 0.001,
          "lr_b": 0.0005,
          "recipe_id": "U1-rate",
          "stage_a_epochs": 0,
          "stage_b_epochs": 200,
          "weight_decay": 0.0001
        },
        "macro_F1": 0.1736045241308399
      },
      {
        "CE": 1.405069077993276,
        "candidate": {
          "arm": "Full-SUP",
          "id": "Conservative-rate-E40",
          "lr_a": 0.0003,
          "lr_b": 0.00015,
          "recipe_id": "Conservative-rate",
          "stage_a_epochs": 0,
          "stage_b_epochs": 40,
          "weight_decay": 0.0001
        },
        "macro_F1": 0.363966735966736
      },
      {
        "CE": 2.7247901457540404,
        "candidate": {
          "arm": "Full-SUP",
          "id": "Conservative-rate-E100",
          "lr_a": 0.0003,
          "lr_b": 0.00015,
          "recipe_id": "Conservative-rate",
          "stage_a_epochs": 0,
          "stage_b_epochs": 100,
          "weight_decay": 0.0001
        },
        "macro_F1": 0.1009734012450481
      },
      {
        "CE": 4.648526335360336,
        "candidate": {
          "arm": "Full-SUP",
          "id": "Conservative-rate-E200",
          "lr_a": 0.0003,
          "lr_b": 0.00015,
          "recipe_id": "Conservative-rate",
          "stage_a_epochs": 0,
          "stage_b_epochs": 200,
          "weight_decay": 0.0001
        },
        "macro_F1": 0.05769230769230769
      }
    ],
    "chosen": {
      "CE": 1.405069077993276,
      "candidate": {
        "arm": "Full-SUP",
        "id": "Conservative-rate-E40",
        "lr_a": 0.0003,
        "lr_b": 0.00015,
        "recipe_id": "Conservative-rate",
        "stage_a_epochs": 0,
        "stage_b_epochs": 40,
        "weight_decay": 0.0001
      },
      "macro_F1": 0.363966735966736
    },
    "outer_test_reads": 0,
    "passed": true
  },
  "schema": "PTT-Q1-selection-v1",
  "scope": "S1-DOM-vless-1",
  "sources": [
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i2-U1-rate-E40.json",
      "sha256": "fc1c3e2b98eaa047512cacd7b0f50963325dfecf943f2f0bfe6a10c3ef24263e"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i3-U1-rate-E40.json",
      "sha256": "d57b2cad3619ef9150ff98520386f4c8f28837e2053a603691ffbcf0c6b47a86"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i4-U1-rate-E40.json",
      "sha256": "2bdd8f39ff29315124fa93b4db9ac48fac2317072dce7872d72a82bba00413ab"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i2-U1-rate-E100.json",
      "sha256": "ac067bdeff4ee88cfbdb480450fe8e411def422444bdb0f64599f88aa8b312e4"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i3-U1-rate-E100.json",
      "sha256": "161a8b02476426b2fea59ecccf2e4ee4e802bdc953aae3caefbe6a3d5dc9a80e"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i4-U1-rate-E100.json",
      "sha256": "b352c3ad5abb99fc6d27e12ce9ffe32586368bcbe660b8bbac78f75071099569"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i2-U1-rate-E200.json",
      "sha256": "8444d35692be4b1c702e48d32dd911e4c9e6a85b253f55dfb6436e618d2105c4"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i3-U1-rate-E200.json",
      "sha256": "838125f975d021e8cbd9aa14bbc80213dee8cd52be0bc31df91b3475f2119549"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i4-U1-rate-E200.json",
      "sha256": "73e33255f512e5128057ff49f0e3a163a81bc8fb398b838a5b581c24b26fe607"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i2-Conservative-rate-E40.json",
      "sha256": "6d22ceeac12c8b699087f1073062bac4a5f6861fff4843cf3d6c7c18659e8960"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i3-Conservative-rate-E40.json",
      "sha256": "5fb9fa57fffc916bf46c2cb6db33aa1dc6fa7d44c9750d8ecb6a1b6f90ec5d8e"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i4-Conservative-rate-E40.json",
      "sha256": "7997ca4ba883a54a6c92cac34b3739f6d0c06eaabdf19247feaef79a19c9b421"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i2-Conservative-rate-E100.json",
      "sha256": "ef76f5ece564cbe901b658fb3dddc45f28775959779c610913a3b11eaf385000"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i3-Conservative-rate-E100.json",
      "sha256": "6a18aa4c5d8255eef1a4d33337cbf3731d2908da7ac935eea5cb6582db27cdc0"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i4-Conservative-rate-E100.json",
      "sha256": "bf4887fc5e58885b13509e93b50336154aea4246d7335688040e2f2060a5ed25"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i2-Conservative-rate-E200.json",
      "sha256": "2940e36f246215a06bb01bab0e78e6263399c053c1f185218ac14bafc66253fd"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i3-Conservative-rate-E200.json",
      "sha256": "c12ac6f264c18da44aacba8867773a8e2dc8fdfd14649e9a509d87f53517affb"
    },
    {
      "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/oof/DOM-i4-Conservative-rate-E200.json",
      "sha256": "1a4709dc0b383b19ad1db5a4f5dc4d2f2feb606c1ed3125df5ec47b06b2be25c"
    }
  ],
  "test_reads": 0
}
```

最终训练集eval诊断：

```json
{
  "passed": true,
  "scope": "S1-DOM-vless-1",
  "rows": 90,
  "metrics": {
    "macro_F1": 0.21857142857142858,
    "CE": 1.3837499730227079,
    "accuracy": 0.32222222222222224,
    "confusion": [
      [
        12,
        3,
        0,
        0,
        0
      ],
      [
        0,
        15,
        0,
        0,
        0
      ],
      [
        12,
        3,
        0,
        0,
        0
      ],
      [
        3,
        12,
        0,
        0,
        0
      ],
      [
        28,
        0,
        0,
        0,
        2
      ]
    ],
    "Brier": 0.7139219470612729,
    "per_class": [
      {
        "label": "bing.com",
        "support": 15,
        "F1": 0.34285714285714286
      },
      {
        "label": "developer.mozilla.org",
        "support": 15,
        "F1": 0.625
      },
      {
        "label": "github.com",
        "support": 15,
        "F1": 0.0
      },
      {
        "label": "wikipedia.org",
        "support": 15,
        "F1": 0.0
      },
      {
        "label": "youtube.com",
        "support": 30,
        "F1": 0.125
      }
    ],
    "CE_class_equal": 1.3424671825042265
  },
  "complete": {
    "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/fits/DOM-final-Conservative-rate/attempt-001/complete.json",
    "sha256": "0dcd86628ebf0576c4c3ffb6ab9aef53fb72e9d81b38a5a0647371ffc47aa367"
  },
  "closeout": {
    "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/fits/DOM-final-Conservative-rate/attempt-001/closeout.json",
    "sha256": "5df594d1d1b03cb34d9a8f100ed7a186b0a5ee8d8e1deba9b8c06179b54c4328"
  },
  "identity_sha256": "6623f4478045aa19e880db2d97f527da61fe8af4c47138f3cd12a56bf9c44c9b",
  "split": "registered final training post",
  "used_for_selection": false,
  "weights_unchanged": true,
  "buffers_unchanged": true,
  "pre_reads": 0,
  "validation_or_test_reads": 0,
  "activity_seconds": 3676.11714499956,
  "reference": {
    "path": "outputs/proxytracer-ptt-full/q1/run-01/DOM/evaluation/train-diagnostic.json",
    "sha256": "995e286a824456eb6d4142293653c02c7b2d7cf8dd7593c141251c0198a9262d"
  }
}
```

混淆矩阵、逐访问置信度和全部错误翻转见同目录summary.json。学习曲线为progress日志中每步在线训练CE，不将其当作固定参数的整训练集风险。
