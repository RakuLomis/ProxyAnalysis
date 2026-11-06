# 冻结诊断收尾

{
  "A1_started": false,
  "P1": {
    "complete": {
      "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/P1/complete.json",
      "sha256": "2b768ebb9353982b6a034c92d25c7bc7b73ea4a06e2d9fac8f7556e799e0f4da"
    },
    "passed": true,
    "rows": 8640,
    "summary": {
      "H_reads": 0,
      "arms": [
        "K00P",
        "K11P",
        "K11Pperm"
      ],
      "comparison_rows": 8640,
      "comparisons": [
        {
          "candidate": "K11P",
          "candidate_zero_margin": 0,
          "events": 2880,
          "gross_CE_damage_sum": 73.73829463807641,
          "gross_CE_improvement_sum": 94.43877271800118,
          "margin_improved_without_repair": 207,
          "mean_delta_Brier": -0.0020738022295817104,
          "mean_delta_CE": -0.0071876659999738765,
          "mean_delta_margin": 0.047287172830164065,
          "mean_delta_true_probability": 0.002357870057442644,
          "net_CE_improvement_mean": 0.0071876659999738765,
          "net_CE_improvement_sum": 20.700478079924764,
          "new_error": 29,
          "prediction_changed": 58,
          "reference": "K00P",
          "reference_zero_margin": 0,
          "repaired": 21,
          "subset": "all",
          "unit": "role-visit-event; descriptive only",
          "wrong_to_wrong_changed": 8
        },
        {
          "candidate": "K11P",
          "candidate_zero_margin": 0,
          "events": 960,
          "gross_CE_damage_sum": 33.23475853791052,
          "gross_CE_improvement_sum": 47.13725873067798,
          "margin_improved_without_repair": 118,
          "mean_delta_Brier": -0.001752383173016963,
          "mean_delta_CE": -0.014481771034132769,
          "mean_delta_margin": 0.04109993506834804,
          "mean_delta_true_probability": 0.002468095824808278,
          "net_CE_improvement_mean": 0.014481771034132769,
          "net_CE_improvement_sum": 13.902500192767459,
          "new_error": 17,
          "prediction_changed": 31,
          "reference": "K00P",
          "reference_zero_margin": 0,
          "repaired": 9,
          "subset": "U",
          "unit": "role-visit-event; descriptive only",
          "wrong_to_wrong_changed": 5
        },
        {
          "candidate": "K11P",
          "candidate_zero_margin": 0,
          "events": 1920,
          "gross_CE_damage_sum": 40.503536100165874,
          "gross_CE_improvement_sum": 47.30151398732318,
          "margin_improved_without_repair": 89,
          "mean_delta_Brier": -0.002234511757864084,
          "mean_delta_CE": -0.003540613482894431,
          "mean_delta_margin": 0.05038079171107208,
          "mean_delta_true_probability": 0.0023027571737598276,
          "net_CE_improvement_mean": 0.003540613482894431,
          "net_CE_improvement_sum": 6.797977887157307,
          "new_error": 12,
          "prediction_changed": 27,
          "reference": "K00P",
          "reference_zero_margin": 0,
          "repaired": 12,
          "subset": "C",
          "unit": "role-visit-event; descriptive only",
          "wrong_to_wrong_changed": 3
        },
        {
          "candidate": "K11Pperm",
          "candidate_zero_margin": 0,
          "events": 2880,
          "gross_CE_damage_sum": 60.125270507281996,
          "gross_CE_improvement_sum": 71.12649101272714,
          "margin_improved_without_repair": 209,
          "mean_delta_Brier": 0.00024288834121850134,
          "mean_delta_CE": -0.003819868231057339,
          "mean_delta_margin": 0.0038714093110382487,
          "mean_delta_true_probability": -0.0004589463182088381,
          "net_CE_improvement_mean": 0.003819868231057339,
          "net_CE_improvement_sum": 11.001220505445136,
          "new_error": 20,
          "prediction_changed": 40,
          "reference": "K00P",
          "reference_zero_margin": 0,
          "repaired": 16,
          "subset": "all",
          "unit": "role-visit-event; descriptive only",
          "wrong_to_wrong_changed": 4
        },
        {
          "candidate": "K11Pperm",
          "candidate_zero_margin": 0,
          "events": 960,
          "gross_CE_damage_sum": 30.075995168424072,
          "gross_CE_improvement_sum": 35.88601512334335,
          "margin_improved_without_repair": 115,
          "mean_delta_Brier": 0.00247690169539407,
          "mean_delta_CE": -0.006052104119707577,
          "mean_delta_margin": 0.005737597576536566,
          "mean_delta_true_probability": -0.0016950532027474423,
          "net_CE_improvement_mean": 0.006052104119707577,
          "net_CE_improvement_sum": 5.810019954919274,
          "new_error": 13,
          "prediction_changed": 21,
          "reference": "K00P",
          "reference_zero_margin": 0,
          "repaired": 6,
          "subset": "U",
          "unit": "role-visit-event; descriptive only",
          "wrong_to_wrong_changed": 2
        },
        {
          "candidate": "K11Pperm",
          "candidate_zero_margin": 0,
          "events": 1920,
          "gross_CE_damage_sum": 30.04927533885793,
          "gross_CE_improvement_sum": 35.24047588938379,
          "margin_improved_without_repair": 94,
          "mean_delta_Brier": -0.0008741183358692832,
          "mean_delta_CE": -0.0027037502867322213,
          "mean_delta_margin": 0.002938315178289086,
          "mean_delta_true_probability": 0.000159107124060464,
          "net_CE_improvement_mean": 0.0027037502867322213,
          "net_CE_improvement_sum": 5.191200550525865,
          "new_error": 7,
          "prediction_changed": 19,
          "reference": "K00P",
          "reference_zero_margin": 0,
          "repaired": 10,
          "subset": "C",
          "unit": "role-visit-event; descriptive only",
          "wrong_to_wrong_changed": 2
        },
        {
          "candidate": "K11P",
          "candidate_zero_margin": 0,
          "events": 2880,
          "gross_CE_damage_sum": 85.52660460122685,
          "gross_CE_improvement_sum": 95.22586217570647,
          "margin_improved_without_repair": 203,
          "mean_delta_Brier": -0.0023166905708002115,
          "mean_delta_CE": -0.003367797768916536,
          "mean_delta_margin": 0.043415763519125815,
          "mean_delta_true_probability": 0.0028168163756514823,
          "net_CE_improvement_mean": 0.003367797768916536,
          "net_CE_improvement_sum": 9.699257574479624,
          "new_error": 32,
          "prediction_changed": 65,
          "reference": "K11Pperm",
          "reference_zero_margin": 0,
          "repaired": 28,
          "subset": "all",
          "unit": "role-visit-event; descriptive only",
          "wrong_to_wrong_changed": 5
        },
        {
          "candidate": "K11P",
          "candidate_zero_margin": 0,
          "events": 960,
          "gross_CE_damage_sum": 39.92727792888351,
          "gross_CE_improvement_sum": 48.01975816673169,
          "margin_improved_without_repair": 112,
          "mean_delta_Brier": -0.004229284868411033,
          "mean_delta_CE": -0.008429666914425192,
          "mean_delta_margin": 0.035362337491811474,
          "mean_delta_true_probability": 0.00416314902755572,
          "net_CE_improvement_mean": 0.008429666914425192,
          "net_CE_improvement_sum": 8.092480237848184,
          "new_error": 14,
          "prediction_changed": 31,
          "reference": "K11Pperm",
          "reference_zero_margin": 0,
          "repaired": 13,
          "subset": "U",
          "unit": "role-visit-event; descriptive only",
          "wrong_to_wrong_changed": 4
        },
        {
          "candidate": "K11P",
          "candidate_zero_margin": 0,
          "events": 1920,
          "gross_CE_damage_sum": 45.59932667234334,
          "gross_CE_improvement_sum": 47.20610400897478,
          "margin_improved_without_repair": 91,
          "mean_delta_Brier": -0.0013603934219948014,
          "mean_delta_CE": -0.00083686319616221,
          "mean_delta_margin": 0.04744247653278298,
          "mean_delta_true_probability": 0.0021436500496993627,
          "net_CE_improvement_mean": 0.00083686319616221,
          "net_CE_improvement_sum": 1.6067773366314433,
          "new_error": 18,
          "prediction_changed": 34,
          "reference": "K11Pperm",
          "reference_zero_margin": 0,
          "repaired": 15,
          "subset": "C",
          "unit": "role-visit-event; descriptive only",
          "wrong_to_wrong_changed": 1
        }
      ],
      "distinct_content_keys": 18,
      "distinct_visit_keys": 288,
      "independent_sample_claim": false,
      "new_bootstrap": 0,
      "new_model_inference": 0,
      "new_models": 0,
      "original_argmax_ties_preserved": true,
      "original_predictions_not_replaced": true,
      "passed": true,
      "query_pre_reads": 0,
      "role_visit_events_per_comparison": 2880,
      "roles": 120,
      "source_only": true,
      "source_prediction_rows": 8640,
      "target_U_training_numeric_reads": 0,
      "unit": "Repeated role-visit events; distinct contents/visits reported separately"
    }
  },
  "activity_seconds": 2873.5615153312683,
  "actual_H_started": false,
  "error": null,
  "gpu": {
    "all": {
      "memory_peak_MiB": 1571.0,
      "power_mean_W": 23.290000000000003,
      "samples": 134,
      "utilization_max": 80.0,
      "utilization_mean": 25.544776119402986
    },
    "device_level_not_process_exclusive": true,
    "errors": 0,
    "fit": {
      "memory_peak_MiB": 1571.0,
      "power_mean_W": 24.185,
      "samples": 62,
      "utilization_max": 79.0,
      "utilization_mean": 25.129032258064516
    },
    "sample_interval_seconds": 1.0
  },
  "new_Hessians": 0,
  "new_derivative_checks": 0,
  "new_model_fits": 0,
  "old_qualification": {
    "fine": 120,
    "frozen": 85,
    "original": 0,
    "preserved": true,
    "total": 144
  },
  "original_derivative_branch_closed": true,
  "passed": true,
  "permissions": {
    "H_reads": 0,
    "existing_prediction_reads": 1,
    "material_tensor_reads": 240,
    "model_tensor_reads": 720,
    "new_generation": 0,
    "query_pre_reads": 0,
    "source_query_post_reads": 120,
    "target_U_training_numeric_reads": 0,
    "training_role_reads": 240
  },
  "resources": {
    "active_tasks": 0,
    "already_closed": false,
    "callback_errors": [],
    "cleanup_history": [
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 374314496,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 374314496,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 739,
        "released_reserved_bytes": 138412032,
        "seconds": 0.053756200009956956,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.0626862000208348,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.053313300013542175,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05506039992906153,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05469540017656982,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05906450003385544,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.055442099925130606,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.054929499980062246,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05307309981435537,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.056513499934226274,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05680559994652867,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05642509995959699,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.055750600062310696,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.058004199992865324,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.0616972001735121,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05379689997062087,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.056719599990174174,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05777140008285642,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05549159995280206,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.053893000120297074,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.0543868001550436,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05931689986027777,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.054427399998530746,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05548320012167096,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05680769984610379,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.055228899931535125,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.06002150010317564,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.05519840004853904,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.056674000108614564,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 473956352
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-training-batch",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 805,
        "released_reserved_bytes": 138412032,
        "seconds": 0.06177740008570254,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 360710144
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-query-chunk",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 541,
        "released_reserved_bytes": 25165824,
        "seconds": 0.05458829994313419,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 360710144
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-query-chunk",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 541,
        "released_reserved_bytes": 25165824,
        "seconds": 0.05736390012316406,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 360710144
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-query-chunk",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 541,
        "released_reserved_bytes": 25165824,
        "seconds": 0.0570936999283731,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 360710144
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-query-chunk",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 541,
        "released_reserved_bytes": 25165824,
        "seconds": 0.05709809996187687,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 360710144
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-query-chunk",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 541,
        "released_reserved_bytes": 25165824,
        "seconds": 0.054925400065258145,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 360710144
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-query-chunk",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 541,
        "released_reserved_bytes": 25165824,
        "seconds": 0.056266200030222535,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 360710144
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-query-chunk",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 541,
        "released_reserved_bytes": 25165824,
        "seconds": 0.055546100018545985,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 360710144
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-query-chunk",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 541,
        "released_reserved_bytes": 25165824,
        "seconds": 0.055624299915507436,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 360710144
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-query-chunk",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 541,
        "released_reserved_bytes": 25165824,
        "seconds": 0.06521219993010163,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 360710144
        },
        "caller_owned_tensors_unchanged": true,
        "label": "frozen-query-chunk",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 541,
        "released_reserved_bytes": 25165824,
        "seconds": 0.05837520002387464,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      },
      {
        "active_workers": 0,
        "after": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "before": {
          "allocated_bytes": 335544320,
          "process_peak_allocated_bytes": 376302080,
          "process_peak_reserved_bytes": 473956352,
          "reserved_bytes": 335544320
        },
        "caller_owned_tensors_unchanged": true,
        "label": "pool-close",
        "model_or_data_reads": 0,
        "passed": true,
        "process_peak_counters_reset": false,
        "python_unreachable_collected": 508,
        "released_reserved_bytes": 0,
        "seconds": 0.08838219987228513,
        "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
      }
    ],
    "close_cleanup": {
      "active_workers": 0,
      "after": {
        "allocated_bytes": 335544320,
        "process_peak_allocated_bytes": 376302080,
        "process_peak_reserved_bytes": 473956352,
        "reserved_bytes": 335544320
      },
      "before": {
        "allocated_bytes": 335544320,
        "process_peak_allocated_bytes": 376302080,
        "process_peak_reserved_bytes": 473956352,
        "reserved_bytes": 335544320
      },
      "caller_owned_tensors_unchanged": true,
      "label": "pool-close",
      "model_or_data_reads": 0,
      "passed": true,
      "process_peak_counters_reset": false,
      "python_unreachable_collected": 508,
      "released_reserved_bytes": 0,
      "seconds": 0.08838219987228513,
      "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1"
    },
    "closed": true,
    "completed_tasks": 120,
    "device": "cuda:0",
    "failed_tasks": 0,
    "initialized_workers": 4,
    "map_running": false,
    "model_or_data_reads": 0,
    "numerical_policy_changed": false,
    "peak_active_tasks": 4,
    "persistent_streams": 4,
    "submitted_tasks": 120,
    "version": "MFP1-four-persistent-workers-streams-idle-reclamation-v1",
    "worker_allocator_empty_cache": false,
    "workers": 4
  },
  "roles": [
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/15f05855a611cfb16abf/training-response-complete.json",
        "sha256": "2c42e0ef1c7c88a91c406b9a311675ab7ea1704e9a0df994af583cb29851fb7f"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/15f05855a611cfb16abf",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/15f05855a611cfb16abf/endpoint-diagnostic.json",
        "sha256": "a7b5a206dc8683cad119075ea1192c42d2fc60414bf3f789a55641d2d77ce441"
      },
      "role_id": "source/f0/shadowsocks/G0/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/15f05855a611cfb16abf/training-diagnostic.json",
        "sha256": "6685d7675e58b3c38dee058a940765f7b134b2224158e544f1b6ea3f98f32374"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/623742d19a66186b546f/training-response-complete.json",
        "sha256": "b458a1ac85ab46b9e7538a480d5ea8faaaa23b3d02ba555b08853c3678335b8c"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/623742d19a66186b546f",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/623742d19a66186b546f/endpoint-diagnostic.json",
        "sha256": "b47ff64cea09b05a392b3d9c77d8418f4da251acd64e11a02b5a0861fdc3fc60"
      },
      "role_id": "source/f0/shadowsocks/G0/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/623742d19a66186b546f/training-diagnostic.json",
        "sha256": "a612bedfe2958d4384a571a893ae0c4a4b929accdea2f5bd7fa99f45cb40353b"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/344b81203b2c7bbcf341/training-response-complete.json",
        "sha256": "e561b17140ccc87f4c61d826a182f721fa6a6d31d2940d8a0395a2605f82d2df"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/344b81203b2c7bbcf341",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/344b81203b2c7bbcf341/endpoint-diagnostic.json",
        "sha256": "6a32b9adab8fd1375ba854916824ee447b0868c96d90b30d68740941cfd14e26"
      },
      "role_id": "source/f0/shadowsocks/G1/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/344b81203b2c7bbcf341/training-diagnostic.json",
        "sha256": "f8411ce11fbc74c53163762689f070c7331c99e5f4ff2f7825e818a08087a437"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/958e1fa3051b3de093bf/training-response-complete.json",
        "sha256": "e6184e2dc4bedabb3d7158b9b9b78e8c5fcd8e34b1e0f421263d5a033497db5c"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/958e1fa3051b3de093bf",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/958e1fa3051b3de093bf/endpoint-diagnostic.json",
        "sha256": "6ece0b26ae435fd3f7a1ccbd49ae3c8c3fdfcbf29b9ee14e5061d8886a003256"
      },
      "role_id": "source/f0/shadowsocks/G1/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/958e1fa3051b3de093bf/training-diagnostic.json",
        "sha256": "99716c43e123c506f242a5e60c2332c5c3078baec271809f1f2fd5c6f516f8c6"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/302b346250a88718e142/training-response-complete.json",
        "sha256": "cbbf443ac3124cf9ef6481cb7bc18a3f79ba50d41dadd52dbac95bf2b627d928"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/302b346250a88718e142",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/302b346250a88718e142/endpoint-diagnostic.json",
        "sha256": "591255fdc827db653032227b7fc00e4faf329aaac7d6813503a4093575bb731d"
      },
      "role_id": "source/f0/shadowsocks/G2/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/302b346250a88718e142/training-diagnostic.json",
        "sha256": "a09202fb5b7bea8bccd9cc6df03693524624d45d1a6963befa0277bbbaf870c9"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/878d511753be54b53952/training-response-complete.json",
        "sha256": "bb464293124d71b1de542f1cece4e720b6f87949cffd189471c428db9ab54454"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/878d511753be54b53952",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/878d511753be54b53952/endpoint-diagnostic.json",
        "sha256": "c7bfcaf41692fced4f023a90181b3c1bc9b6b71fb9ca848c13e0b15dd1e0095b"
      },
      "role_id": "source/f0/shadowsocks/G2/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/878d511753be54b53952/training-diagnostic.json",
        "sha256": "108f1a554e59006f72511d880378613149791750907e1986832cf200c93930c1"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/27405164ca39576ef2ea/training-response-complete.json",
        "sha256": "bcb958c1d06ff0f20ef07c9e77f8ddc128d3c5dbfe34d07be8a56fd36e912d19"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/27405164ca39576ef2ea",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/27405164ca39576ef2ea/endpoint-diagnostic.json",
        "sha256": "726bcc5a0fd90bcfa4b6535a7897cc0e52dcb8824cc7180e547fbedb3dc23b41"
      },
      "role_id": "source/f0/vless/G0/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/27405164ca39576ef2ea/training-diagnostic.json",
        "sha256": "f80d340b2278d5115299220f819082da1f7dae757b457718f3444437b8efe31b"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/f5fe3b0c790e24fb2093/training-response-complete.json",
        "sha256": "412acfda520d0fbcc7141e685f7196b66d95f36b21fda328dedd3fdbcb190aac"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/f5fe3b0c790e24fb2093",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/f5fe3b0c790e24fb2093/endpoint-diagnostic.json",
        "sha256": "32503b0c7a2402fb049ac5714149fe18986472d11928228b07aeac7905bb9d52"
      },
      "role_id": "source/f0/vless/G0/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/f5fe3b0c790e24fb2093/training-diagnostic.json",
        "sha256": "2a1dbcb845bd2a0afb2d94fd01ef8373bd488268106e0373f2b83e59cafe53e3"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fa3c224756bd4465e12b/training-response-complete.json",
        "sha256": "14303919cc07a78f021a933f9b0cd4ac82bcae76e9c1f08ffa7ef6900262e6c1"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fa3c224756bd4465e12b",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fa3c224756bd4465e12b/endpoint-diagnostic.json",
        "sha256": "774bd8bcd097792129a1f10ddab8001b1290cfcb903659b772f31935a1908336"
      },
      "role_id": "source/f0/vless/G1/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fa3c224756bd4465e12b/training-diagnostic.json",
        "sha256": "be73dded601064f37dbdeec57bc93f89622da7d39ec61e7441a3782755c28345"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a438173492525b327e14/training-response-complete.json",
        "sha256": "fa3418f6b0e25ab7d9f1addeec543a615bfae61294eabdbbe45066bb8f0d66f6"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a438173492525b327e14",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a438173492525b327e14/endpoint-diagnostic.json",
        "sha256": "54b75f90e385caabab847577fb744aed1497bb09996ef246205058a49e5ad4e2"
      },
      "role_id": "source/f0/vless/G1/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a438173492525b327e14/training-diagnostic.json",
        "sha256": "e533c9b6b15f2e2a8c7b6bc02c06b6a4e64f021f2e5629dbf39e413bf05db35c"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5e639bcd29a4f5ba46ae/training-response-complete.json",
        "sha256": "5f765cebedd87528969bfd833d4870a716fc7400b1dc488c409e07ab3ac58cfc"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5e639bcd29a4f5ba46ae",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5e639bcd29a4f5ba46ae/endpoint-diagnostic.json",
        "sha256": "8669f406ba334359fe058e7b9fde2bc073d40619f8303aa7b61c3196ecca550e"
      },
      "role_id": "source/f0/vless/G2/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5e639bcd29a4f5ba46ae/training-diagnostic.json",
        "sha256": "ab3682cdde34d6617e89b413a693505209eb2d17ca96ec4fa3073082251de9df"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/494d89659e779c4aef7c/training-response-complete.json",
        "sha256": "9a346bdfd687bc82715c9c970992419aa05e67872ca3991cba385ac8380031b7"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/494d89659e779c4aef7c",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/494d89659e779c4aef7c/endpoint-diagnostic.json",
        "sha256": "207fcdc52511034e8c0b359b008922b52d9aa0451cbb4dfcfcef9404b0f8352d"
      },
      "role_id": "source/f0/vless/G2/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/494d89659e779c4aef7c/training-diagnostic.json",
        "sha256": "cc6b21c34a1b5c67a402b599d78b97effe069c6c89a0d053a1c1018981d159bd"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/97f6e232d5ddb7223da0/training-response-complete.json",
        "sha256": "bff9868d59136808e658ac03baf8befcff582116e66ad5a320b6e51f2a0429c8"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/97f6e232d5ddb7223da0",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/97f6e232d5ddb7223da0/endpoint-diagnostic.json",
        "sha256": "e7b8ada272b6596c6909c859e3d7d8db760610a84df47431e50464081c412311"
      },
      "role_id": "source/f0/trojan/G0/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/97f6e232d5ddb7223da0/training-diagnostic.json",
        "sha256": "f546c6553642569f076f6a7c2f0fc2b9503caade6450742791530b9a0f243d1d"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/1d3094ce08c34cb7b592/training-response-complete.json",
        "sha256": "41f89aad291524756a30244013a7be50f8b8237af2bbdaa8d647e2d6ef932fbc"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/1d3094ce08c34cb7b592",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/1d3094ce08c34cb7b592/endpoint-diagnostic.json",
        "sha256": "27bc87d76511ee8b39c70ef49e9f5685cf6bdd7459fdd7d6eca17b74c7984372"
      },
      "role_id": "source/f0/trojan/G0/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/1d3094ce08c34cb7b592/training-diagnostic.json",
        "sha256": "2134d1b0a87af3b9d1fad62cdd002dcc6fcaf16e256149b2f09034509189ee88"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/96e4eb0ac9222093b2ec/training-response-complete.json",
        "sha256": "30028547fd185a288164249a61b2407d336ff7f1bfcbef96f97f4f7a76822c0d"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/96e4eb0ac9222093b2ec",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/96e4eb0ac9222093b2ec/endpoint-diagnostic.json",
        "sha256": "df72af956ba1436d712ff91b94b96afaa74028cec4565e1e6cb52aab51b0db9c"
      },
      "role_id": "source/f0/trojan/G1/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/96e4eb0ac9222093b2ec/training-diagnostic.json",
        "sha256": "a6192871a49a61a57d4eb1d2d328485e91346500c5ec4c1be3e5a432335f57b4"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/142f71afe758350cf577/training-response-complete.json",
        "sha256": "0897aa0888b716f0ac8a52c78730adb2227499d176c850413e320c8d84ace66e"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/142f71afe758350cf577",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/142f71afe758350cf577/endpoint-diagnostic.json",
        "sha256": "c85375d856fc41dc9886e65a5dcf4d66d426522d7be5bb3701c608fbf5afd0eb"
      },
      "role_id": "source/f0/trojan/G1/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/142f71afe758350cf577/training-diagnostic.json",
        "sha256": "35f51d015e65ddca712a0da3be934b9b6aa74228eda9bb1a19ea2bd2a4d77214"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/6bfcc1109d3eb765c8e2/training-response-complete.json",
        "sha256": "4db6a832fd7e53e0c3cddb57fe6a9f13600f376a13bec1327acb5a621c8c565b"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/6bfcc1109d3eb765c8e2",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/6bfcc1109d3eb765c8e2/endpoint-diagnostic.json",
        "sha256": "42b1691d48eb5a426c8b210570ce435e1314d5784a9e53d43742f7dc1f8ee9ca"
      },
      "role_id": "source/f0/trojan/G2/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/6bfcc1109d3eb765c8e2/training-diagnostic.json",
        "sha256": "8b3ee9c5ab9d769d455cf79d3461c325be3b436981f71b40d5318dd47fa5f091"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4a6e25cc8cff221ec80e/training-response-complete.json",
        "sha256": "d1f6801bdf7234869c845ac3b24cfe4cf38885f552f2d65fb97114dc234d768d"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4a6e25cc8cff221ec80e",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4a6e25cc8cff221ec80e/endpoint-diagnostic.json",
        "sha256": "7f0455c0afe0ea95579c299e52d1d641662deec67b720d3ae424423326b0fc3c"
      },
      "role_id": "source/f0/trojan/G2/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4a6e25cc8cff221ec80e/training-diagnostic.json",
        "sha256": "ffc9320a3ebe39118fbc9dfb64229b3234c256debb87f36c9c915030ebad5158"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c481449f41b5070d4faa/training-response-complete.json",
        "sha256": "f5233a26964562f9d10ee3a8490f5d55a4d46eaeae5331723f29b69d0b7a6336"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c481449f41b5070d4faa",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c481449f41b5070d4faa/endpoint-diagnostic.json",
        "sha256": "8fe8caf2c9548d40e8f2e674057c6a3ed6dba7b107fe3d1f7936e87e660c8593"
      },
      "role_id": "source/f0/vmess/G0/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c481449f41b5070d4faa/training-diagnostic.json",
        "sha256": "6f236f46c97c7363aef0acdcdfbd697bebef6556a9e973a581d970dabd87a6e7"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/644ceb901006041345c1/training-response-complete.json",
        "sha256": "ef285269063716ee77bc3f3448db85d454b1ad9b882fd99d3c7abdd16d8500fd"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/644ceb901006041345c1",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/644ceb901006041345c1/endpoint-diagnostic.json",
        "sha256": "c75d1a3328c8aac9cf3a9ba687f192f9ea926db0be26def115958af5af28c1e3"
      },
      "role_id": "source/f0/vmess/G0/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/644ceb901006041345c1/training-diagnostic.json",
        "sha256": "418f6e224dfbcb99c91680a97cd5f0da9526dd20c520e7fc76aeb7ef1b6263c0"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c8ffc20658e0e38ce19a/training-response-complete.json",
        "sha256": "03f7a57d462d077013c5445b13b20fe3cdc600c6ea8db1d9a8cc83ffd0c3be80"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c8ffc20658e0e38ce19a",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c8ffc20658e0e38ce19a/endpoint-diagnostic.json",
        "sha256": "de68b55cc91860e24c0f4a41bccdc8f59b6b1ae0d7c6f473e9665b16c98f52ac"
      },
      "role_id": "source/f0/vmess/G1/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c8ffc20658e0e38ce19a/training-diagnostic.json",
        "sha256": "d5deeb3506096056cbab7f8e77f0109f7c66a5780163a1698bffb025d639706f"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9ccf6e37755602984eeb/training-response-complete.json",
        "sha256": "514d2b914e3a7f894b68c5bd916f19896f51c21b3632e0266e34e9035c7f6728"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9ccf6e37755602984eeb",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9ccf6e37755602984eeb/endpoint-diagnostic.json",
        "sha256": "f1f708d5a2e2614b897292392256636bc29dc0fb1d3761bcbfe699925d84973c"
      },
      "role_id": "source/f0/vmess/G1/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9ccf6e37755602984eeb/training-diagnostic.json",
        "sha256": "4fac05e56b8d425311884c4143193007f43a4443970382c11fb74d0dcda02613"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0807dec22a516480ddaa/training-response-complete.json",
        "sha256": "3ca4225327f7c04f6395651e529748021733450fe5ec8a21a75f04fede432ceb"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0807dec22a516480ddaa",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0807dec22a516480ddaa/endpoint-diagnostic.json",
        "sha256": "c3be3da677a9ee05f4c0a1e651ef50a2e27e0da833097e57b9fd114335014d5a"
      },
      "role_id": "source/f0/vmess/G2/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0807dec22a516480ddaa/training-diagnostic.json",
        "sha256": "d29ebd37f8c426f9ca138fc00d1f90e00114b7bcc804e5017ba001d201d4181c"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/3b08017bc56f9ce212ef/training-response-complete.json",
        "sha256": "f919e36434a81d87e3cb131f1d2fc803ea9233b4e5cabf648e397c3bb365814b"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/3b08017bc56f9ce212ef",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/3b08017bc56f9ce212ef/endpoint-diagnostic.json",
        "sha256": "30368cc252953f61e007afbb9e28fb0d313cfcbd0381ecb8ca01f05854cfd3a2"
      },
      "role_id": "source/f0/vmess/G2/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/3b08017bc56f9ce212ef/training-diagnostic.json",
        "sha256": "a020076246b5cf11c1d636f93acba80b38adfed6cbdcd13db832c96c17f1b9c6"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7b8adea653ce6a2abb29/training-response-complete.json",
        "sha256": "92cb2fb5053f7dcc6be2c4d6d983d003861f1b4de05c6a54caf263f11103a5e6"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7b8adea653ce6a2abb29",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7b8adea653ce6a2abb29/endpoint-diagnostic.json",
        "sha256": "739451416d734151de3cd87b82a5edfd59c593188fa25d5c3b7db7ec419ed58e"
      },
      "role_id": "source/f1/shadowsocks/G0/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7b8adea653ce6a2abb29/training-diagnostic.json",
        "sha256": "9056dde271ec73183830e3809b5e97320c09d293d11b023f041274a6f0dde662"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d135e4facffd4f7107fd/training-response-complete.json",
        "sha256": "110409afcdda2cb215964cbbbcd23127ab07e0fec8ad1526776ddaa83aca36a3"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d135e4facffd4f7107fd",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d135e4facffd4f7107fd/endpoint-diagnostic.json",
        "sha256": "1f1b334ec0fda4d31767ff68fc34687f38ca33b93e4f1092887c76e3b9cb6d8a"
      },
      "role_id": "source/f1/shadowsocks/G0/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d135e4facffd4f7107fd/training-diagnostic.json",
        "sha256": "ac866aaa7a8699b717ed93dabd579cf7ae20a4be8cc0dad3c733755c92c694c8"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9f44ea8138511e6c233/training-response-complete.json",
        "sha256": "f0ae9ac87f65256e7c5e7839c63bef40dd641c85d71750a23e5be909ba1e5fe7"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9f44ea8138511e6c233",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9f44ea8138511e6c233/endpoint-diagnostic.json",
        "sha256": "73dcb9d19dedbb9a17a37824c024750dfd738dbb755e2737cf125559d692b313"
      },
      "role_id": "source/f1/shadowsocks/G1/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9f44ea8138511e6c233/training-diagnostic.json",
        "sha256": "cb2a0a571f12278396911cdcf6efedffa02d825661b29ed1c9859f2d8aca1eaa"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d6bc5ac1c6a5714dcbe8/training-response-complete.json",
        "sha256": "ca18e8f1efab96628ce2c4b3a1ab1fc77b310daf99897a2b63a0af0f8fbfe673"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d6bc5ac1c6a5714dcbe8",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d6bc5ac1c6a5714dcbe8/endpoint-diagnostic.json",
        "sha256": "7e38093ad2d3293d667851d0abd52d34efdd3692601ac4091a92dfb42fab829f"
      },
      "role_id": "source/f1/shadowsocks/G1/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d6bc5ac1c6a5714dcbe8/training-diagnostic.json",
        "sha256": "78ace46b9ed3b0c45f3cb1ddd5983124feb7396557510345206b14d6920fea8d"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8a758d0f057c8f8df318/training-response-complete.json",
        "sha256": "2826d62b35ddb34bd3afebb6b318fd1ce1f214ad0cd8fc83b4ed5bcf1a2adefa"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8a758d0f057c8f8df318",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8a758d0f057c8f8df318/endpoint-diagnostic.json",
        "sha256": "d5c4c9bfa5af730c16bb262e7ff5b83d717b9ca71f0061eabbbcdcf50c55c1d9"
      },
      "role_id": "source/f1/shadowsocks/G2/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8a758d0f057c8f8df318/training-diagnostic.json",
        "sha256": "154702bb14b923d39576fabfc515879db9cd9494241a373ea76503ef0b9d94a2"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fd34e09b506106a3a23e/training-response-complete.json",
        "sha256": "11a6047c47060a677c4090c8cd7289f5951e85fc1ade2e78094a43e10af6820c"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fd34e09b506106a3a23e",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fd34e09b506106a3a23e/endpoint-diagnostic.json",
        "sha256": "f61a15c671ce0974b9f5237707b45163dafad73d1a4ef92a27581e571680578e"
      },
      "role_id": "source/f1/shadowsocks/G2/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fd34e09b506106a3a23e/training-diagnostic.json",
        "sha256": "0d4ab7e97bc2c6178a0321cda721e0afe5f6f4ed67f60eeee12105bcfa7d2801"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/192cd886cc44731f3366/training-response-complete.json",
        "sha256": "d024f5527fbaf6d51cc18c401f022fc0ebd468b7771c20ecfbafd57c6eb1e5fc"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/192cd886cc44731f3366",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/192cd886cc44731f3366/endpoint-diagnostic.json",
        "sha256": "2a7a8995e667da7a7f7a39af977ea1f7575efba4b1e32d8b2da501bbefcc72ad"
      },
      "role_id": "source/f1/vless/G0/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/192cd886cc44731f3366/training-diagnostic.json",
        "sha256": "c193529e884ee59e348c8431337ca43522e60dc44729a5904fdf56e8dc4f3312"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/48be32c402036baf9755/training-response-complete.json",
        "sha256": "4c790487e05405b3b699529b42635b594afcc9db6b8cd83e7845b29a83ddb32f"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/48be32c402036baf9755",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/48be32c402036baf9755/endpoint-diagnostic.json",
        "sha256": "5e808a3d604f75112d562f23abba90f06f1d9054b7a3b42fe6eb23bdc9d4cab9"
      },
      "role_id": "source/f1/vless/G0/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/48be32c402036baf9755/training-diagnostic.json",
        "sha256": "36075eb4e5676c2fcae5756d97e7b9355e0044cd25172280bd27a81e92e7bc73"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d953bb6d31ab0e838933/training-response-complete.json",
        "sha256": "35c4fcae9f77f9fa896a5eb00d441d14c13bed35f5c8d5e540f860e569b543d4"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d953bb6d31ab0e838933",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d953bb6d31ab0e838933/endpoint-diagnostic.json",
        "sha256": "cedb76a61d1664092cbd229778b493f9907ae2f88f78a31ad84eb1e0b19c7cfc"
      },
      "role_id": "source/f1/vless/G1/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d953bb6d31ab0e838933/training-diagnostic.json",
        "sha256": "944e4f97de39ed421a80f2ea6f52d21fea942014d3dd75bd3608e59f5dc52a74"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a44cdd4dbfb4537b3402/training-response-complete.json",
        "sha256": "0419b55f4fdad1f7deac23bd276f3cff8870fd517e4abfaf96d2f4569e550315"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a44cdd4dbfb4537b3402",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a44cdd4dbfb4537b3402/endpoint-diagnostic.json",
        "sha256": "306027a17f23afa7523733dcc9d8ebe8fe7225dbf58e449d94b7db7d27016e70"
      },
      "role_id": "source/f1/vless/G1/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a44cdd4dbfb4537b3402/training-diagnostic.json",
        "sha256": "b3768ac83962854718f03bb60947784a3bf699f73b456b4561a6e5a3306f48fc"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5b7afbe095e253c782d2/training-response-complete.json",
        "sha256": "33bff4280304d77f1ef1405b91a892bf79eaa19c5b3859c8e5afd2d32aeea461"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5b7afbe095e253c782d2",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5b7afbe095e253c782d2/endpoint-diagnostic.json",
        "sha256": "a0487dc2eedec64a98fc665bedec093629718162cd37f7c00c27fbae5c80c555"
      },
      "role_id": "source/f1/vless/G2/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5b7afbe095e253c782d2/training-diagnostic.json",
        "sha256": "2ec047193b3328886ec7608fc3552897e39b4c7966795b3ad6e4d9379013b7a3"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7ca37a288772a6dbaa84/training-response-complete.json",
        "sha256": "c2d481e0dc3a6190c9541259059c150d8f1d938d3a0e72f0694aa39eac9216ea"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7ca37a288772a6dbaa84",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7ca37a288772a6dbaa84/endpoint-diagnostic.json",
        "sha256": "537782302dffa84d45ab7d23f863831fe96374db355f2722e99fdc3ea8452377"
      },
      "role_id": "source/f1/vless/G2/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7ca37a288772a6dbaa84/training-diagnostic.json",
        "sha256": "17b102975573d6ea8e8a8cb8d83582d136174449b508e5c03687f68d34ddcaa6"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/df3e54bcb2ab8e489781/training-response-complete.json",
        "sha256": "38dd665fb2b86a64bb3449a5c662b94b61a11add9648b06c4f9bb1d5e32f9a3b"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/df3e54bcb2ab8e489781",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/df3e54bcb2ab8e489781/endpoint-diagnostic.json",
        "sha256": "efb2af054f9e2ff695f166ad18e7a7647cff9d392b2037a5c36c5206c5bb267d"
      },
      "role_id": "source/f1/trojan/G0/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/df3e54bcb2ab8e489781/training-diagnostic.json",
        "sha256": "1543ba1d4a33993fe249a4a6b06a31f61de449d9684afd98f0c5c1cb503f144c"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c124968909f30031c8a5/training-response-complete.json",
        "sha256": "3ac667cb1358bf2ba9b71ee948d12e305f9810c6b5f8b19f4df6703e2db2d9e7"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c124968909f30031c8a5",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c124968909f30031c8a5/endpoint-diagnostic.json",
        "sha256": "6116f83cdb51f86421273d9572562e723b5a85a94fc8d5cd359e73fc87f86900"
      },
      "role_id": "source/f1/trojan/G0/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c124968909f30031c8a5/training-diagnostic.json",
        "sha256": "98f4ee5ad16b9533cbc816b11edee40c61a1a502beb8991664562bd561bdc9f2"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/068acf3f2dbfad009878/training-response-complete.json",
        "sha256": "c9d8a914246336dc0f18e3641b83cb8e28580785aa7a97797b0ef3f331110fba"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/068acf3f2dbfad009878",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/068acf3f2dbfad009878/endpoint-diagnostic.json",
        "sha256": "693ab112007e67193a9e266b45a611f5a11b4085c32a035141f598335cfd4b21"
      },
      "role_id": "source/f1/trojan/G1/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/068acf3f2dbfad009878/training-diagnostic.json",
        "sha256": "7b0893b679b04b28ace6433ab05fabbedef382d48ff8008960f20d28ad904d14"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b959e6f96b65697d522e/training-response-complete.json",
        "sha256": "4dd7a4f85921e03930012693d2769dc52a43082b53fb57fab16db7b3f52a8ccd"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b959e6f96b65697d522e",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b959e6f96b65697d522e/endpoint-diagnostic.json",
        "sha256": "cac467a0fc49fe4afb9aa2dfccef27450e5ef6471e285e0e8d25dcdfcac8de2d"
      },
      "role_id": "source/f1/trojan/G1/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b959e6f96b65697d522e/training-diagnostic.json",
        "sha256": "f139fd531f2c0bdd6da8a848a9da2ebfceee2120b98b7232308108538f91ad4a"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b9571d7f012adc9756be/training-response-complete.json",
        "sha256": "9dce400911660f1efcf72771fc985e677df01c574531e9c3eb834ce031b24678"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b9571d7f012adc9756be",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b9571d7f012adc9756be/endpoint-diagnostic.json",
        "sha256": "536c58616dc4c2bf3e2776c812b6fec5237af20f2e8603de8ab5ee058ffc433d"
      },
      "role_id": "source/f1/trojan/G2/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b9571d7f012adc9756be/training-diagnostic.json",
        "sha256": "d0effb9229de52c0b7b6c36f0f3944650ab9e15b9e489fcc38643d3d28eac3ff"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0a6abababbe2a6acb840/training-response-complete.json",
        "sha256": "d089c4de1b2a0b6e07c96170938bacd1e08afb947b75fdd72c35a3ccc58a0fa3"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0a6abababbe2a6acb840",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0a6abababbe2a6acb840/endpoint-diagnostic.json",
        "sha256": "7110584acb68f1afe8513b94d16345fe35dea31c7eea34769cec9fef1224d4e4"
      },
      "role_id": "source/f1/trojan/G2/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0a6abababbe2a6acb840/training-diagnostic.json",
        "sha256": "d0bdab2549b9399295c47dbe2d6ec880640cd18b99fc3ddb5d175fcf9a623043"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ad8fc4f625699b92231f/training-response-complete.json",
        "sha256": "62e412da9c26840d512eb53e9cf75d4151c2a572789e7075ec20d369a301ab5c"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ad8fc4f625699b92231f",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ad8fc4f625699b92231f/endpoint-diagnostic.json",
        "sha256": "6d6f8d126b450f5d97e6868dd64f8e1c41a353fe0556d0c9e3c7e77fbd23bc7b"
      },
      "role_id": "source/f1/vmess/G0/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ad8fc4f625699b92231f/training-diagnostic.json",
        "sha256": "417c5df95c24ecde358e5d18a9cb811b8826e1c5bac35d8968bcb94f1b884322"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8ea499cd1823726ecbaa/training-response-complete.json",
        "sha256": "b682af042b434822c9e2f7fac251b36b3a03773bceb66abdba32fb2b549bfc15"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8ea499cd1823726ecbaa",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8ea499cd1823726ecbaa/endpoint-diagnostic.json",
        "sha256": "13ac5a89ef7ca36c014b263f01df07d359b8d675a68f0c6e553ed4259d9e8038"
      },
      "role_id": "source/f1/vmess/G0/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8ea499cd1823726ecbaa/training-diagnostic.json",
        "sha256": "d49c3cb99a7fb3ecc248302e56bb6f6b87b268bfdb04dd6956d2e6588707f848"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/6f60be9f331090162d0d/training-response-complete.json",
        "sha256": "23155f03d93ada2276ff0c79498679a979dd5e31e910b0523c64e0e6f4218cdd"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/6f60be9f331090162d0d",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/6f60be9f331090162d0d/endpoint-diagnostic.json",
        "sha256": "603ce6a6c302988bd3244e7f6c2668a4aeebf62384a5b87d386f0a13479a3612"
      },
      "role_id": "source/f1/vmess/G1/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/6f60be9f331090162d0d/training-diagnostic.json",
        "sha256": "5dd88ecc54a464345459b277f9158984061559625671d5396a88868386d8e425"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c293a9a094cfde5f7b6e/training-response-complete.json",
        "sha256": "2970c8629fec34aa966cd50a7f19b6bfd27c68a4b742d668f31baa9c137672b1"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c293a9a094cfde5f7b6e",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c293a9a094cfde5f7b6e/endpoint-diagnostic.json",
        "sha256": "c1cb5ada96b381bd0c100988b60115237ed852456121dccf5bd316cdba1b3897"
      },
      "role_id": "source/f1/vmess/G1/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/c293a9a094cfde5f7b6e/training-diagnostic.json",
        "sha256": "d70a80b10f592e1949a721068cc35ebe1e6091659b5c306b59596cbae23c0cbc"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a2a5e54b48ea5519a398/training-response-complete.json",
        "sha256": "218700f523833829b916bdef4009f01e18b7b1bb9acc07e869bcb2985d0061fa"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a2a5e54b48ea5519a398",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a2a5e54b48ea5519a398/endpoint-diagnostic.json",
        "sha256": "bc9cd1c743469850ad8dbd82c15de762ca1e83d604c549055d13937c5d5c2b7d"
      },
      "role_id": "source/f1/vmess/G2/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a2a5e54b48ea5519a398/training-diagnostic.json",
        "sha256": "a4e9591bb04e0e4591a7594f0d2839d0212bbc640c3ee55c629a43139af7e1d5"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e510c92ed4c0f75644af/training-response-complete.json",
        "sha256": "437b47eabf93a15511bdf68cfde17db4ed1ce3195ba01259c0c5ada1dc7907a3"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e510c92ed4c0f75644af",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e510c92ed4c0f75644af/endpoint-diagnostic.json",
        "sha256": "1f558c32b6bd303e789a2c20ba54eee492935c4927b3289293f992ccfa473156"
      },
      "role_id": "source/f1/vmess/G2/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e510c92ed4c0f75644af/training-diagnostic.json",
        "sha256": "b3a37c5c7517a17da55a4a0611e636de1017136cb502c138c600bc435f6a1052"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/f3b021424c874db85df7/training-response-complete.json",
        "sha256": "edba6c594032ce7a6e44b8593c941193b44a6a3dc09387760758e656987ffd75"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/f3b021424c874db85df7",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/f3b021424c874db85df7/endpoint-diagnostic.json",
        "sha256": "8de0c1ae8f96d2f09e2113f31ffe9a326a4dda1eb1285fa6a2ddf345b1ded878"
      },
      "role_id": "source/f2/shadowsocks/G0/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/f3b021424c874db85df7/training-diagnostic.json",
        "sha256": "10703f4bed9645fd0f625f3136cadfd8d06805fc39094bf370e64a9d61737d0a"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9aeaf4bcb9337048330d/training-response-complete.json",
        "sha256": "9376f4fbb5195c06c7e435093e855297551fc5ce7606f89ef3f0e4e133a440c7"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9aeaf4bcb9337048330d",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9aeaf4bcb9337048330d/endpoint-diagnostic.json",
        "sha256": "ea6ea63d6b98b8286e99e93a4b790470ecc4f286585a2306aa97122695baeda3"
      },
      "role_id": "source/f2/shadowsocks/G0/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9aeaf4bcb9337048330d/training-diagnostic.json",
        "sha256": "4a0f02ac1740f9e440ce23a5425f384426f7310ab7eac8570dc8d227c3715f54"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d2d9a344edf23328213a/training-response-complete.json",
        "sha256": "46f2ca95a1fa7cba7eafc4a3e3824e84da0bb2cac57857587c7dc4d5da2ad400"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d2d9a344edf23328213a",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d2d9a344edf23328213a/endpoint-diagnostic.json",
        "sha256": "26cdbf1ed530ebfa2cf5ad7d96bab6ca343eb8978dfc50bbe18f2b718b30c389"
      },
      "role_id": "source/f2/shadowsocks/G1/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d2d9a344edf23328213a/training-diagnostic.json",
        "sha256": "95f9c3763b01d5b2baac2e5baf3ff71551715ff46be438e50e1fb101734be3a0"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ad485843c9cf624a71bf/training-response-complete.json",
        "sha256": "e8b629c001251e0a4675b4ccc628d1e34f0466cdc94b524d1e4e6aafff8c9c75"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ad485843c9cf624a71bf",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ad485843c9cf624a71bf/endpoint-diagnostic.json",
        "sha256": "d52f25813e68ff28c4007b463d51fdd89fc6d3a9f5e7071063c81104eeb4ba8b"
      },
      "role_id": "source/f2/shadowsocks/G1/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ad485843c9cf624a71bf/training-diagnostic.json",
        "sha256": "afbbd951a2eab7820cdbca7f57fcfd7a5df87a9e870b2513511ca033e46b4910"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/83c7890f6b4918cd07d8/training-response-complete.json",
        "sha256": "2898b5c616f81f69ecd2823065fe48e80911583e11c0a62465c818f7f39ae255"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/83c7890f6b4918cd07d8",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/83c7890f6b4918cd07d8/endpoint-diagnostic.json",
        "sha256": "4067f74e4148c0991f4a8cd0af076da824abf7d85ccc77c4b972a7dcbc7d0a84"
      },
      "role_id": "source/f2/shadowsocks/G2/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/83c7890f6b4918cd07d8/training-diagnostic.json",
        "sha256": "ab45d41421042dc66e28db31597753278196e5fc726e53dadcb9f8f064755012"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b12f96da7804d5ab0b20/training-response-complete.json",
        "sha256": "04ae802baf9c8181c55fcb10a8dd88d97d6c8a60d60ba80509be9615b7417e0d"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b12f96da7804d5ab0b20",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b12f96da7804d5ab0b20/endpoint-diagnostic.json",
        "sha256": "36686782565d484b2903aa19d6b671b50af2d5eb5b9e62a4cf9bb62bba69710d"
      },
      "role_id": "source/f2/shadowsocks/G2/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/b12f96da7804d5ab0b20/training-diagnostic.json",
        "sha256": "8441e998e41d405f7745bd27e45a2e693f61fb032709400549c58ab9be90860a"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4497852af38a1940e878/training-response-complete.json",
        "sha256": "653d2c411c76b477e1adbe7f7f7fdd548924e9f9a4731dde14919f6463bd7492"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4497852af38a1940e878",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4497852af38a1940e878/endpoint-diagnostic.json",
        "sha256": "1a382f9e16fe16d208591431aada529605efa955686a99bcf49140492a52113d"
      },
      "role_id": "source/f2/vless/G0/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4497852af38a1940e878/training-diagnostic.json",
        "sha256": "e776d91d8dec1ee19504db02e084d8b35df7ab02dd80669014a77915e4d9341a"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/034843b82bd9cb3f3597/training-response-complete.json",
        "sha256": "b1f0aa83a05aef2d2b03fd090877976824561c9b3677ff8c46cd0027df2e1820"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/034843b82bd9cb3f3597",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/034843b82bd9cb3f3597/endpoint-diagnostic.json",
        "sha256": "2396a3cf795c034e0b2c8189844dbda5632191a978b16a520430aba6d4d6be70"
      },
      "role_id": "source/f2/vless/G0/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/034843b82bd9cb3f3597/training-diagnostic.json",
        "sha256": "b36224b96f4f429cd20ce835739bb494dc256c9aa397639f88aca1c632883f19"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fcbd2711c9a9a2b76bcf/training-response-complete.json",
        "sha256": "e835fc984b4e3b4c067c5e33b20778f2ac3f54040f33ecc343215fe60648156e"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fcbd2711c9a9a2b76bcf",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fcbd2711c9a9a2b76bcf/endpoint-diagnostic.json",
        "sha256": "74e3a0064d8cbc521119b9a2f0e5f0b89a92a6b795dbe142c79dcd30bf220ab0"
      },
      "role_id": "source/f2/vless/G1/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/fcbd2711c9a9a2b76bcf/training-diagnostic.json",
        "sha256": "c24e4ff2b8437012d3b68e574986184e1e3e56fa107367b9c05b971fb846529d"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e50cebbde86940881780/training-response-complete.json",
        "sha256": "86e68410c52b78452b3886d03824a770c633f6a38fdefff4db96d07c52479372"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e50cebbde86940881780",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e50cebbde86940881780/endpoint-diagnostic.json",
        "sha256": "a7195ffcb05e721023335e44a5f1f4b9e65f2780d1941bcbecf26bc33b1ae20a"
      },
      "role_id": "source/f2/vless/G1/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e50cebbde86940881780/training-diagnostic.json",
        "sha256": "bb17dc8ebc8bf2af829e732fc44a9bf592bbab6fe7e87bd80c748e7f54c36c08"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/df71180c6ccb8dccc699/training-response-complete.json",
        "sha256": "cae15e33448e27c2fa925b5a9327cc52d1049cb943fec7b991e60abb01b87d78"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/df71180c6ccb8dccc699",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/df71180c6ccb8dccc699/endpoint-diagnostic.json",
        "sha256": "8640ace5d95e1f58d9a79f86cc8f632d6f7cb4013c7f12c52ad5c95091f3c1a1"
      },
      "role_id": "source/f2/vless/G2/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/df71180c6ccb8dccc699/training-diagnostic.json",
        "sha256": "006f8f65a873728f4ae1b7205256cdb5bf69a837f689a7bc146566e06ccfd09b"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/40ed69537ec1a8bf4439/training-response-complete.json",
        "sha256": "0cae82a5925084ca2c014a77e04a56d1f13666ac6d71b631b762a93a286b87c6"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/40ed69537ec1a8bf4439",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/40ed69537ec1a8bf4439/endpoint-diagnostic.json",
        "sha256": "7d69670e8eb0ec7c17795f090184cda32a17384548caaaa60ded58d108b77aab"
      },
      "role_id": "source/f2/vless/G2/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/40ed69537ec1a8bf4439/training-diagnostic.json",
        "sha256": "f7af3b26710f7d2a1e35af680ab6a7957386fe2a3a409a77099a162ae3da5af0"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/978b5e3b13ce8e6e1145/training-response-complete.json",
        "sha256": "5a311fec9058701e31d908cda1a496e529a71d53245944f9b336d9f686e4104a"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/978b5e3b13ce8e6e1145",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/978b5e3b13ce8e6e1145/endpoint-diagnostic.json",
        "sha256": "310fa1219cf428494a22fc9079dd49c030dfa280b403f3ed14ca5b65c385257c"
      },
      "role_id": "source/f2/trojan/G0/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/978b5e3b13ce8e6e1145/training-diagnostic.json",
        "sha256": "ee1d47ebe84cb8efa5191b4e41b401b1c63b11d81e72c09177184b04995810da"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/234aa2209c5442f339ab/training-response-complete.json",
        "sha256": "d6bf84fac5b4f9854252fe2681f3aef084463635496300b5c230a47ac355e134"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/234aa2209c5442f339ab",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/234aa2209c5442f339ab/endpoint-diagnostic.json",
        "sha256": "d0571d7a74f24fd5a93e3bca3408bd83d4437c7064565ca4d21f0c8502f0c6df"
      },
      "role_id": "source/f2/trojan/G0/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/234aa2209c5442f339ab/training-diagnostic.json",
        "sha256": "e04b314d0d8ae03c35b1274390d8f162117016c3c86bdcb6722f0bdf141c7baf"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9d997617090680323452/training-response-complete.json",
        "sha256": "e5c744a44d6403d179c5cecdf9daf26e4b086f99ab6aa6ffd33ce24c6a650091"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9d997617090680323452",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9d997617090680323452/endpoint-diagnostic.json",
        "sha256": "750348c4fe644812e04fcf7ee34e37925b3db0eb1e7b9d9b63123540e99447e3"
      },
      "role_id": "source/f2/trojan/G1/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9d997617090680323452/training-diagnostic.json",
        "sha256": "3ce743140d9da376daf7fac59fadbf7f5d053d7bfac02bbf138091665764a751"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a7922eead93e592658d1/training-response-complete.json",
        "sha256": "e6dd921a58b6a90e70ff83781e49703a20d3ac5359eef30d2b8fb3a733315a88"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a7922eead93e592658d1",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a7922eead93e592658d1/endpoint-diagnostic.json",
        "sha256": "d4826a90e32776bda4ecf4fc700b664bc4a912ff216b6b694fc378d94532b220"
      },
      "role_id": "source/f2/trojan/G1/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a7922eead93e592658d1/training-diagnostic.json",
        "sha256": "c94cf980e71365564539b8e801bc406fa7314ae30c4d8fcec43f121430fd2153"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ce3e8207038f4c25e41d/training-response-complete.json",
        "sha256": "3935e5ef33fcd96609deb0dbcc01d2303a9fd24e540ad3500fe65f274cab30fb"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ce3e8207038f4c25e41d",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ce3e8207038f4c25e41d/endpoint-diagnostic.json",
        "sha256": "a83294e37f72f772cac1a9f86591e79db37739ad2ef1a8402aceeb49c2ee4dd0"
      },
      "role_id": "source/f2/trojan/G2/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ce3e8207038f4c25e41d/training-diagnostic.json",
        "sha256": "ef4736a75688042a22daa2a425f90073ee60292aec2dd490a276bd0992a3d262"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/10cb5ce5c0a1d7fc946a/training-response-complete.json",
        "sha256": "9de36f67fd69329bf478e7a4c434d556a7be288ae0aab3504018f640a66fd0ea"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/10cb5ce5c0a1d7fc946a",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/10cb5ce5c0a1d7fc946a/endpoint-diagnostic.json",
        "sha256": "94e5eb49f2c8b52b6f3af1c154c375fb3249f1f0120a81daf0145f13a3477ee0"
      },
      "role_id": "source/f2/trojan/G2/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/10cb5ce5c0a1d7fc946a/training-diagnostic.json",
        "sha256": "64fada2598b4a722d8c84f83bfc7592e3d86bbd07a3fac2882f3b5d0ce233a6c"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e20beea57f4e596bf44e/training-response-complete.json",
        "sha256": "40e7f0a88edc48e2448a17a569d778325bdbdf3bfd47003726c5be30a6fe075a"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e20beea57f4e596bf44e",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e20beea57f4e596bf44e/endpoint-diagnostic.json",
        "sha256": "40ad0d8d8aec0bcf45b2d490f44d75766c9a1afb4e30ebfdebcf8b3b5a8c4779"
      },
      "role_id": "source/f2/vmess/G0/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e20beea57f4e596bf44e/training-diagnostic.json",
        "sha256": "2f9cb3da9a0ba7edfa76de3a4272591c5d8f5c785fdf725e3ade50dc55301c53"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5ce7a09656de5e9d9425/training-response-complete.json",
        "sha256": "79f058e564a3479feec2928ef4b67121a3437562ecc4637d598b7c4a3fd62c1c"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5ce7a09656de5e9d9425",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5ce7a09656de5e9d9425/endpoint-diagnostic.json",
        "sha256": "bc166453f540e3d140a54147f928f78e82fe3d1b446ba58fdb1f765aee1fd756"
      },
      "role_id": "source/f2/vmess/G0/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5ce7a09656de5e9d9425/training-diagnostic.json",
        "sha256": "1ec0fed0ee7cad79999445904d0a56df5ad834e2827e303821490c7b00a85cfa"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/65f941cc243f53dd742f/training-response-complete.json",
        "sha256": "ddb2c90d9afee00ac68f7f42c3d2fbf293a89ac0bfa6dd11a2e4ccd962867b8f"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/65f941cc243f53dd742f",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/65f941cc243f53dd742f/endpoint-diagnostic.json",
        "sha256": "54d1f5f8c8817d8b4ee20f8b9f6e00357660dc7310fd3fef6f415476d1b7a33f"
      },
      "role_id": "source/f2/vmess/G1/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/65f941cc243f53dd742f/training-diagnostic.json",
        "sha256": "95bc639843b856a3bf6820ad2476c9ccd29c692a7abf29fb788ca37f1a32b6bc"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/80fce37a2dbe7ee783eb/training-response-complete.json",
        "sha256": "07c282e2ca36ed6cac434cea3041d5519f887aeae086e525bf4c92a8b9ec849a"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/80fce37a2dbe7ee783eb",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/80fce37a2dbe7ee783eb/endpoint-diagnostic.json",
        "sha256": "fd6a96fffc17816345b5fcd1c6cc32da1f98c10a58d2c5a0339a234d33d47043"
      },
      "role_id": "source/f2/vmess/G1/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/80fce37a2dbe7ee783eb/training-diagnostic.json",
        "sha256": "7e681e50792a31db3c683be851d917514ce94cf4eb2b1d744f34b34dce726f3e"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/41039a70a125cea5f6d3/training-response-complete.json",
        "sha256": "8db5173ffe899e91e86c7ef80e2960c92aeeec5d5d6877af10ae1866bac6e5e5"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/41039a70a125cea5f6d3",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/41039a70a125cea5f6d3/endpoint-diagnostic.json",
        "sha256": "bac196f24b95d75c364650097c382105e573c06799e809209905caf6c6b83943"
      },
      "role_id": "source/f2/vmess/G2/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/41039a70a125cea5f6d3/training-diagnostic.json",
        "sha256": "641159682613f0d84ceaccd98f414e782a4b270c101d3491e5ca0ab369534814"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a02122cb084e118ca85e/training-response-complete.json",
        "sha256": "f1ecdc8171632348d374ac1147537ea528fe4ed7a4060ddc48645b8e85f846a8"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a02122cb084e118ca85e",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a02122cb084e118ca85e/endpoint-diagnostic.json",
        "sha256": "f9c36eef3897f5b9542ab55041441aa62592228c2e68bfa5fe9ab2106042bc7b"
      },
      "role_id": "source/f2/vmess/G2/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a02122cb084e118ca85e/training-diagnostic.json",
        "sha256": "dd20f2706c107d4f7cf6ba0be9cff71442110c27f975e7ae295380ca008e2698"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/064277a077f7fd36d31c/training-response-complete.json",
        "sha256": "5891dd6c9082e45775159a31b30ee382e473f14baa6f0675cd3e349bae57d2a7"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/064277a077f7fd36d31c",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/064277a077f7fd36d31c/endpoint-diagnostic.json",
        "sha256": "159d7e75976e992987e47fbe1cdb7a2798a6719922bc49811450d831967d1051"
      },
      "role_id": "source/f3/shadowsocks/G0/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/064277a077f7fd36d31c/training-diagnostic.json",
        "sha256": "55a53629a2c3082b9f9cda30ba61cb0c7c653c9fc2841b59ba3734d7944fb08c"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/590bac7ad4d892b72a09/training-response-complete.json",
        "sha256": "ddf64bb30c449b9487d6ae5b8412448735f5f82d4efb71e9bc3371d47a2cdeec"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/590bac7ad4d892b72a09",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/590bac7ad4d892b72a09/endpoint-diagnostic.json",
        "sha256": "0a3bf7659211e47a38131fc18a3e220853711a49768b8a18dd56f2d3c3d7e5a0"
      },
      "role_id": "source/f3/shadowsocks/G0/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/590bac7ad4d892b72a09/training-diagnostic.json",
        "sha256": "3d5267541bbe2114c43bc3ff1e79f9f7a4c6287694f04a74921c2dee4b3c9d4c"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0c410fc3e84627a94e8e/training-response-complete.json",
        "sha256": "253f037b1c8da5f17dd41890ac8134d9d11906d07d76bc608021744fa8cd1c5a"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0c410fc3e84627a94e8e",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0c410fc3e84627a94e8e/endpoint-diagnostic.json",
        "sha256": "cda312a06343a765563d6c93067b6f24f2c8f06256253066c919bde081407505"
      },
      "role_id": "source/f3/shadowsocks/G1/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0c410fc3e84627a94e8e/training-diagnostic.json",
        "sha256": "d8afe95c55d8ec04e7207941621c6bba637378770146e058119d7d041ac8395b"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/03213ac690f710591385/training-response-complete.json",
        "sha256": "4e8da9a9f33d179d2f3a1c88136137afd79582785f4f2d410eb38d480d60bea7"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/03213ac690f710591385",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/03213ac690f710591385/endpoint-diagnostic.json",
        "sha256": "bd3f8bfdf8596af50163332241dc004f27f8dbbbf316f80ed23c7b662d631fce"
      },
      "role_id": "source/f3/shadowsocks/G1/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/03213ac690f710591385/training-diagnostic.json",
        "sha256": "7d79ce7268ba79bbcaaac5f9c3f40bb5fe788d3d5a58d2f6fafb3d2088a5a99f"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/bb1b44a87b426b250a9b/training-response-complete.json",
        "sha256": "2c6b37c44f2b3a17fa9730b8c645a22cd9371e07480e9827bf066d86b30265d7"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/bb1b44a87b426b250a9b",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/bb1b44a87b426b250a9b/endpoint-diagnostic.json",
        "sha256": "22cedc1fc1e61d1235c3145016034307c783ce6b5529c4adad82e55c83814e70"
      },
      "role_id": "source/f3/shadowsocks/G2/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/bb1b44a87b426b250a9b/training-diagnostic.json",
        "sha256": "d3718ac9c5693203623156dd2216e7dd76fb3b684a2478d53bbb2d47b9511e13"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/eaa3aabd91035b3de71a/training-response-complete.json",
        "sha256": "fbea9b344560a7a27602f06dd9cb3ae4a58f10f45997457a225447138042649e"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/eaa3aabd91035b3de71a",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/eaa3aabd91035b3de71a/endpoint-diagnostic.json",
        "sha256": "94069bb7a0e80d2fa0c206b4ba14652217c78a1f43061704e6f6097ed40ef18d"
      },
      "role_id": "source/f3/shadowsocks/G2/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/eaa3aabd91035b3de71a/training-diagnostic.json",
        "sha256": "5e2a24d3f5baa232ecdc8064768a5eb2804613bf3bbbb0f28d8e2c7574424f56"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8d9deb9fcc8d19a604a0/training-response-complete.json",
        "sha256": "d5cf1a77b788708a1b5e1b3fbed2afb1f7d1a42572a18446db60d89dbc333789"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8d9deb9fcc8d19a604a0",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8d9deb9fcc8d19a604a0/endpoint-diagnostic.json",
        "sha256": "058418d7c95856bd8274eb16658345a26866ce74ec0b0ff04be9ed89726f42bb"
      },
      "role_id": "source/f3/vless/G0/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8d9deb9fcc8d19a604a0/training-diagnostic.json",
        "sha256": "6bdec4babcf6d76b426e8bb38c43f46260c963ba70ea998994319fa3bc372497"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/704e949bfe4346c8d5f9/training-response-complete.json",
        "sha256": "d856562d26d834df717781b822b3d9a9039a4c7eca5891fafabb471e339f204f"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/704e949bfe4346c8d5f9",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/704e949bfe4346c8d5f9/endpoint-diagnostic.json",
        "sha256": "8aabdd6a9da1a3b2ebb81b730dab220d9ff5950151531a0535e58273af41f91b"
      },
      "role_id": "source/f3/vless/G0/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/704e949bfe4346c8d5f9/training-diagnostic.json",
        "sha256": "962db1c4057ee034bbfca58400914a6d9789690be6d86508a14317295734b081"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a0f68998b5ecb83c6b07/training-response-complete.json",
        "sha256": "7fb55a083f8a6fc1c99a3a30a565a85e6c9885abf08041454f38acd905b5a32a"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a0f68998b5ecb83c6b07",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a0f68998b5ecb83c6b07/endpoint-diagnostic.json",
        "sha256": "7b88a5da61959ba201d1628560f8fc2c24974ba7546b4fb538a9670b2f5db22a"
      },
      "role_id": "source/f3/vless/G1/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a0f68998b5ecb83c6b07/training-diagnostic.json",
        "sha256": "2f0abc16723e42a74bee9287cee31fc2896adb80571e3a8e9808d31b18da37b4"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e53d12794bfd51ba2b85/training-response-complete.json",
        "sha256": "f1b2fb3deafb3288892ebdb7ece02a1f9c000ff0c530b33907251946d7c9ce1a"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e53d12794bfd51ba2b85",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e53d12794bfd51ba2b85/endpoint-diagnostic.json",
        "sha256": "b88186691540eaa54481beea72623b3047f2cf79b2145af79a4d0756655c2470"
      },
      "role_id": "source/f3/vless/G1/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e53d12794bfd51ba2b85/training-diagnostic.json",
        "sha256": "10c0e5b5d17be5d6a91ed4c9046f3d04eba56ec82c22e7f4004f19656fb544bb"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9a82211a61cb6bba5df0/training-response-complete.json",
        "sha256": "d72f5de7f72b7101366f55b01088d81a30e4de8429001c10ebc0ca5f857a4a7a"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9a82211a61cb6bba5df0",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9a82211a61cb6bba5df0/endpoint-diagnostic.json",
        "sha256": "f6688d08a9ef75b7be757acafd8d1c61d44acf59436d4272fdade8013256ba92"
      },
      "role_id": "source/f3/vless/G2/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9a82211a61cb6bba5df0/training-diagnostic.json",
        "sha256": "6818101ae0410a7a70fb08cafe1070153f027e718c824c4a1430403031b25d13"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/322434c1210dc9660d3e/training-response-complete.json",
        "sha256": "da0896fe128d40a210d1f99e388e8cbc1fa1816de73cadee165b1148f560f7a0"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/322434c1210dc9660d3e",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/322434c1210dc9660d3e/endpoint-diagnostic.json",
        "sha256": "6063ae8ad72562684b69c9046b7f26f6cee44f941af725f38f69c331fdc42997"
      },
      "role_id": "source/f3/vless/G2/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/322434c1210dc9660d3e/training-diagnostic.json",
        "sha256": "9277d7220b754de0ecaebcb837bc705d0cb079d9b6cf676d757ce19f1a278167"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9e0a3b3cec7ce3f6a6f/training-response-complete.json",
        "sha256": "7244deef93bc17e11f96e522ba58245ce7a9b88fd56e404890faae3057c2189a"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9e0a3b3cec7ce3f6a6f",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9e0a3b3cec7ce3f6a6f/endpoint-diagnostic.json",
        "sha256": "7cb62bd5abaebe685fe8a6b967b51aaf21bd73d1764840fbb243959625a7f45c"
      },
      "role_id": "source/f3/trojan/G0/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9e0a3b3cec7ce3f6a6f/training-diagnostic.json",
        "sha256": "8358ffd0348826cdffbc555317d6a2d332cc19297925f368a76bec2aa1fe17ab"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/93a64e0d3ff5f8a17372/training-response-complete.json",
        "sha256": "3ec7808b5feff925242d5b3c018a7a7dc5539562db69ed49c4b725f2d8ebbc12"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/93a64e0d3ff5f8a17372",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/93a64e0d3ff5f8a17372/endpoint-diagnostic.json",
        "sha256": "c21c40b4c82a15dfb9bfca35ec854da35e012fc22d2f5820466d792b9e1f0cf4"
      },
      "role_id": "source/f3/trojan/G0/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/93a64e0d3ff5f8a17372/training-diagnostic.json",
        "sha256": "53b7ded735064815c2d7ccb26ca011a0cefd8802e51bc99d5125d93d4657eb4f"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0c952d4be109ecfdbf4b/training-response-complete.json",
        "sha256": "a0d32df85fb1f5ccc0470165af3aa095e4d94e2620dfaf84946b57d6f407502d"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0c952d4be109ecfdbf4b",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0c952d4be109ecfdbf4b/endpoint-diagnostic.json",
        "sha256": "41209ddbef719981596459199e85a76827d8b12ad32a6640e4aae5c215b519c5"
      },
      "role_id": "source/f3/trojan/G1/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0c952d4be109ecfdbf4b/training-diagnostic.json",
        "sha256": "67e398ecb6f9f4401c1dcb208105002097d165361f0b183edb1af0ff3beaafc1"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/46061bd6f6e35b0f2f81/training-response-complete.json",
        "sha256": "df2b81288a45f87ece64f8305cc88bcd004e49edc7b18904a522963fe5e5c8ef"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/46061bd6f6e35b0f2f81",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/46061bd6f6e35b0f2f81/endpoint-diagnostic.json",
        "sha256": "e652253908deadc5e42c062e62a05eb432ef5d71c0179e49f60aed17fc615a95"
      },
      "role_id": "source/f3/trojan/G1/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/46061bd6f6e35b0f2f81/training-diagnostic.json",
        "sha256": "6d3a19682c84546192cf1e67015c35403ed1a65cae6b0644e12328a523df94a8"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/54448936b6a368b3c451/training-response-complete.json",
        "sha256": "62aac30bfd3c3e3dbae98fb3b210b27820f782b39b8d4a4c2c90461bb487777e"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/54448936b6a368b3c451",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/54448936b6a368b3c451/endpoint-diagnostic.json",
        "sha256": "883e06598b344e6d4e1c3ff177f5fa9342b0aee6fd188ec073e9044876dfe465"
      },
      "role_id": "source/f3/trojan/G2/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/54448936b6a368b3c451/training-diagnostic.json",
        "sha256": "e03490c71bf89917755212b66059a4d6ac90a6dc3f12b7d4a386f1ee2189ee5b"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/2a3ba5745a3d28efd76c/training-response-complete.json",
        "sha256": "7e4dab156b9617b9786897268d23487b09a73087b95ad31be87602a38414d7c0"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/2a3ba5745a3d28efd76c",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/2a3ba5745a3d28efd76c/endpoint-diagnostic.json",
        "sha256": "6ae6ec10a0444eb9bf28610fa69a0dcc48b9f24d6490a0f2cf028ca78def307e"
      },
      "role_id": "source/f3/trojan/G2/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/2a3ba5745a3d28efd76c/training-diagnostic.json",
        "sha256": "7f9ebee3771083ca35845a455754f5ee582f1e9946045a836133b95c259d2221"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4793c290c1e8a4225df0/training-response-complete.json",
        "sha256": "eab3b78ff0b9f4d99510e342a93697cfd89d510087309d242481caa513255fd2"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4793c290c1e8a4225df0",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4793c290c1e8a4225df0/endpoint-diagnostic.json",
        "sha256": "a2605d0e33c7c55110ff403936a897bbbe50059fd38799274613a92b92dbf001"
      },
      "role_id": "source/f3/vmess/G0/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4793c290c1e8a4225df0/training-diagnostic.json",
        "sha256": "358a873b8329642ecfccc12aa49e43004f0b7ba9fd41953a971709cc49f4ee86"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/54cf41dec7f20e17a4bf/training-response-complete.json",
        "sha256": "68eaad05461b2aae54a7e7bdb283452e546de91965fa10798ef191df7dd5608e"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/54cf41dec7f20e17a4bf",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/54cf41dec7f20e17a4bf/endpoint-diagnostic.json",
        "sha256": "32c32354211e16cf55aff62c5df52dfc57b25c93ba08afbfaf2cf50e68b57be9"
      },
      "role_id": "source/f3/vmess/G0/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/54cf41dec7f20e17a4bf/training-diagnostic.json",
        "sha256": "196679e09a9d27e79e97f691c990b6a8d1105e45bdb0f36c54b9d5cebd5d3a55"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ef7cbfe2ffeabb1de518/training-response-complete.json",
        "sha256": "d8ce1d493adbacc147e62e9c692f8511aadff52da8beb0a0ff216169ea7ecad9"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ef7cbfe2ffeabb1de518",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ef7cbfe2ffeabb1de518/endpoint-diagnostic.json",
        "sha256": "05959d5bcc8fb341073a6bb3a90500421a2ae799b78e70eea9f63cac8c37a9d7"
      },
      "role_id": "source/f3/vmess/G1/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/ef7cbfe2ffeabb1de518/training-diagnostic.json",
        "sha256": "1770fb8cbcdec9951742451bf45c2dc9a7bdc982a7567636c1f9b67532b9c6d5"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/005a0c85dc10a4f4fd9f/training-response-complete.json",
        "sha256": "e297b51c34ff7c67a806864c0f20b3a6ce504aff4bf27609516c2b01a5cff6fa"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/005a0c85dc10a4f4fd9f",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/005a0c85dc10a4f4fd9f/endpoint-diagnostic.json",
        "sha256": "863bbab2cbb9bf83e00fb016df0d1733b562d02f824621e3751569d906ee3aa1"
      },
      "role_id": "source/f3/vmess/G1/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/005a0c85dc10a4f4fd9f/training-diagnostic.json",
        "sha256": "ec9331574a73febaa1553c3316f266db71b952a8e6a99fe7766e20cd5b4af0a7"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/732678366b45a8cd8370/training-response-complete.json",
        "sha256": "071b4c293d44854a8fcd5e28c5200b470b610a34acf6c12ba3e09bb4442d281a"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/732678366b45a8cd8370",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/732678366b45a8cd8370/endpoint-diagnostic.json",
        "sha256": "ca4e11a626f9a067ed5b129022cd649511210c68f2ab3e150fd8e17c04bd803f"
      },
      "role_id": "source/f3/vmess/G2/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/732678366b45a8cd8370/training-diagnostic.json",
        "sha256": "328eb8cbacfdabcb5379084ea8881a4375683e74e6b86b003fac004440e72f1c"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/afbd1e987c1c5e995d4a/training-response-complete.json",
        "sha256": "4306e03cc05fa34310440b564381de13d18d64cacbf7b16c659b2b3f78330687"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/afbd1e987c1c5e995d4a",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/afbd1e987c1c5e995d4a/endpoint-diagnostic.json",
        "sha256": "1222a963b0f9d80c7d3fbb3ec05d57b20bc650baec2fceba680917ef4e2a2e17"
      },
      "role_id": "source/f3/vmess/G2/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/afbd1e987c1c5e995d4a/training-diagnostic.json",
        "sha256": "1bd5f704a81087648f4dcebf3a6aa9828853903f6a5fc8432e78ae87babdaa6d"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/90143608f174ea3fd7ae/training-response-complete.json",
        "sha256": "0d78e46dc0ec8100bde93f09ac26c4c702160dc763b547e6f59ef3e3ee3c54d4"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/90143608f174ea3fd7ae",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/90143608f174ea3fd7ae/endpoint-diagnostic.json",
        "sha256": "8583d838905bba05348b0c04cfa6c15674473bef06cd07a8cec74e5dcf5c8311"
      },
      "role_id": "source/f4/shadowsocks/G0/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/90143608f174ea3fd7ae/training-diagnostic.json",
        "sha256": "bf03ccd2924241069a80679737bd8ed6b1a95c9855f8715a2bde2d3693fbf49e"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5f35e4d38af8f25228e9/training-response-complete.json",
        "sha256": "96f607213a9603a6a39cb65125e1e8c4bf1f57495b39bb23a4a1cf8d286c1cb8"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5f35e4d38af8f25228e9",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5f35e4d38af8f25228e9/endpoint-diagnostic.json",
        "sha256": "a76b1dbc1b661f7e0e78a21423df6c80a37da4b0dcea494670d09537b3914b65"
      },
      "role_id": "source/f4/shadowsocks/G0/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5f35e4d38af8f25228e9/training-diagnostic.json",
        "sha256": "46edbde30d9d1f5f2181399f34320e40077bcbb8538e2b29f3d77f04d8d69501"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d4ddf1d86c7fa3944e36/training-response-complete.json",
        "sha256": "253ab5266e4ba73860953f5bb4462d60d9d09d3302f1a668409d61c0c413e810"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d4ddf1d86c7fa3944e36",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d4ddf1d86c7fa3944e36/endpoint-diagnostic.json",
        "sha256": "67915162ca01e963e723ec9d371596d66cd76faf63ea503663c58aacd9f8e233"
      },
      "role_id": "source/f4/shadowsocks/G1/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d4ddf1d86c7fa3944e36/training-diagnostic.json",
        "sha256": "0a5b2b538c54b06f8194369e658eff61da0bd506595a3dc635d551bb2611c90f"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/91adf48a516ee19912eb/training-response-complete.json",
        "sha256": "652573743d7b2cb6584a503c4cb56d0072f9bc1f98ff21f48496cbe47d3ef7a7"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/91adf48a516ee19912eb",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/91adf48a516ee19912eb/endpoint-diagnostic.json",
        "sha256": "b9d8b214cf22f6b09381f892082c9e384e4c5d6c0634f6ad5dad4e29b0c7b581"
      },
      "role_id": "source/f4/shadowsocks/G1/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/91adf48a516ee19912eb/training-diagnostic.json",
        "sha256": "979294e18557d68d7e305372fd3f7728dd5f815e1a2171f9ed77397f27a699c1"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0b302fc62a1acf88f5fc/training-response-complete.json",
        "sha256": "827aec10898f036682778c4894cbcc6cf7891faa0ddfe682532ddfb2daae38df"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0b302fc62a1acf88f5fc",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0b302fc62a1acf88f5fc/endpoint-diagnostic.json",
        "sha256": "41a408dbcd4ad49926d5e6520740c46b48eafbd9f3058a303fc3048b615aa1c3"
      },
      "role_id": "source/f4/shadowsocks/G2/i0/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/0b302fc62a1acf88f5fc/training-diagnostic.json",
        "sha256": "ed21face59ad59467ae03e7ea44dadd513ed06083fa183e23dea7fee88cb108d"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/46898c0c2bfb28ef7f77/training-response-complete.json",
        "sha256": "0484929af420961c8dbf9f397ff949815921589d11e6a4f75513eb255ebb1cbe"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/46898c0c2bfb28ef7f77",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/46898c0c2bfb28ef7f77/endpoint-diagnostic.json",
        "sha256": "78680f14b4fdb2f5b0b156124821b60252674c629718911ce2fb2a6b636ab469"
      },
      "role_id": "source/f4/shadowsocks/G2/i1/vless",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/46898c0c2bfb28ef7f77/training-diagnostic.json",
        "sha256": "bd64a27fc2901828db5fbcc3e81624a7851757b31637861ed4aa3606e103a3f1"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/751782da1f041bc14087/training-response-complete.json",
        "sha256": "85eb14ad001fb9dc900f2cbe0c4afbaff39d84f64e09e357b747df8f290ffe3e"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/751782da1f041bc14087",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/751782da1f041bc14087/endpoint-diagnostic.json",
        "sha256": "c3547171afcc8105b37e5d595e55eedb01ce7e46e5ea68d97a7a39d798408474"
      },
      "role_id": "source/f4/vless/G0/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/751782da1f041bc14087/training-diagnostic.json",
        "sha256": "9a3cf8a6eda3b27f57dd4fdcb39f079e8436ba315351b63964a7b123650295b8"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9b953190cf663abbbef/training-response-complete.json",
        "sha256": "a09f55c673f38b90b2c1a7619166f56e00dabe1924e004a9439a3b613d47c72d"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9b953190cf663abbbef",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9b953190cf663abbbef/endpoint-diagnostic.json",
        "sha256": "ddc569de06b26993da6479b20d62743490cb8bc7364764ca7ef596ad5a0bf711"
      },
      "role_id": "source/f4/vless/G0/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/e9b953190cf663abbbef/training-diagnostic.json",
        "sha256": "965711696c91e139d583e1dec0df91b25bae5201072533adf5b9cb0c1652e3b1"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/29e6b5bec808b51bdc8f/training-response-complete.json",
        "sha256": "0ba5d887a706e3b06ef69a46b047b34633d9d8d657ff8e2b609d8e4c0865d7ad"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/29e6b5bec808b51bdc8f",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/29e6b5bec808b51bdc8f/endpoint-diagnostic.json",
        "sha256": "28e2562fe55ba1551b9ce7fad3d3ccdfba49f5737b7ef988700ae0cc5cf25714"
      },
      "role_id": "source/f4/vless/G1/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/29e6b5bec808b51bdc8f/training-diagnostic.json",
        "sha256": "52dc75b46f45657ed92ed891b2ccd4c1232895dfd089f99e1522de3afd28a367"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a88c08c69f5c92e21d82/training-response-complete.json",
        "sha256": "225b6bfe5834339b23af22711b6a124d3c18f4fe15f0cec5717eaf0bb24cac2a"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a88c08c69f5c92e21d82",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a88c08c69f5c92e21d82/endpoint-diagnostic.json",
        "sha256": "3ebd589e8cfa8ac01c9ea4136f418b61e15decf91fcf793b8d6382b1b72a9f12"
      },
      "role_id": "source/f4/vless/G1/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a88c08c69f5c92e21d82/training-diagnostic.json",
        "sha256": "fa407a6cf6c0779ee2195a85a42827b34ba527a8f04fe71e7f2920ee96177f38"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8ed2bb00098c8259e72a/training-response-complete.json",
        "sha256": "c5840e4b3d8a70d11c6eedd8b8f01be77411d708b9cfd277a5c631e968d40930"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8ed2bb00098c8259e72a",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8ed2bb00098c8259e72a/endpoint-diagnostic.json",
        "sha256": "7b153c116617c25c9a332aaf210355cbe33f196de99a72b31486839ee76fe8ce"
      },
      "role_id": "source/f4/vless/G2/i0/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8ed2bb00098c8259e72a/training-diagnostic.json",
        "sha256": "b5006da911ee55bd9d9dfab3e8ed269b00e0c2f1cb41845456b62301b46c40a8"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5c948f5a9b2ff28649fc/training-response-complete.json",
        "sha256": "41b22d5bf0d9ca86f1d55475133af96c89475792d62b84632140ba78bb33e10d"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5c948f5a9b2ff28649fc",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5c948f5a9b2ff28649fc/endpoint-diagnostic.json",
        "sha256": "9125bc11ed77cc9417b9b7fa62fe9d8c892ffe7420099244278aa8ca5f605b8e"
      },
      "role_id": "source/f4/vless/G2/i1/trojan",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5c948f5a9b2ff28649fc/training-diagnostic.json",
        "sha256": "93bec87bfa289a6ffb5894f0553f146f54ad8f72f54d61dd6235c1281b0aaec8"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7c624d9323ba4daa1e58/training-response-complete.json",
        "sha256": "ae764cac01422834f80ff7f732f2afa089a03e96d4081a6db430570f2aa4c8a7"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7c624d9323ba4daa1e58",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7c624d9323ba4daa1e58/endpoint-diagnostic.json",
        "sha256": "a724decb54a05c7449951be141bb2f53d286e853a44307c94b91115635a375f7"
      },
      "role_id": "source/f4/trojan/G0/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/7c624d9323ba4daa1e58/training-diagnostic.json",
        "sha256": "421b05ab6fc9dada7786e7d59098241cf8919d6445ea87433d2bd09a47742a46"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d4eb1413b0d119a14e75/training-response-complete.json",
        "sha256": "38260b2cbbadc32b73d3a5b7a91ed52741317384caa9362ddb1c38e9c12f7204"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d4eb1413b0d119a14e75",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d4eb1413b0d119a14e75/endpoint-diagnostic.json",
        "sha256": "f6f6a07efa691a925af1c1bf4e9022718890c552a72a1327aeae545167257d7e"
      },
      "role_id": "source/f4/trojan/G0/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/d4eb1413b0d119a14e75/training-diagnostic.json",
        "sha256": "bc476d1ab5c0bc8b70020b680cfaf82ab9041f043f447806543421c34b4dc728"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4b46b999bf1eff09e0c3/training-response-complete.json",
        "sha256": "124ca48ae1534df42281c861931c67b4ea4fd6fbfde5ee69c0d862ca2d416c13"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4b46b999bf1eff09e0c3",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4b46b999bf1eff09e0c3/endpoint-diagnostic.json",
        "sha256": "35869f7b82061914fd7b55ca31c31758e63a3a595b77fae89a94ac7f1c7696fa"
      },
      "role_id": "source/f4/trojan/G1/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/4b46b999bf1eff09e0c3/training-diagnostic.json",
        "sha256": "1074727af93eb6552aac6035f45e56663a6b8312a2baa7ef91fc99dbc96d8183"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/da6c661cbe84b866c114/training-response-complete.json",
        "sha256": "65a29f7f4640582ea1ef6fce8148268e28c7e379e4932609a6de4b540009c41c"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/da6c661cbe84b866c114",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/da6c661cbe84b866c114/endpoint-diagnostic.json",
        "sha256": "64dbb097e51637b4deed1cff27995adcedd94e543d4eb8d1f9cd605e2081279f"
      },
      "role_id": "source/f4/trojan/G1/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/da6c661cbe84b866c114/training-diagnostic.json",
        "sha256": "8b09c67a9509a67fe527e077971e150bcd8eac029c74495cfb7526b60ccc42c7"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8e275ee8dc1860d4cb3e/training-response-complete.json",
        "sha256": "370e2c91ea3fee5f297d04c26fed2574561f0a7918aeb088d7c5c2993af61327"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8e275ee8dc1860d4cb3e",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8e275ee8dc1860d4cb3e/endpoint-diagnostic.json",
        "sha256": "547ba56fac6b68f729c0d53cbf8e4a2dc573c254db6b5d839b50ad716330799e"
      },
      "role_id": "source/f4/trojan/G2/i0/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/8e275ee8dc1860d4cb3e/training-diagnostic.json",
        "sha256": "b3f48bfeac9b8ba665a613b3a9df89322be42f70e1272db60b55d6b4abed7cee"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/93c4e0bbb90ac4e038fd/training-response-complete.json",
        "sha256": "dbea1a8ccfc73b930a487de4a4545b4b11800d1a6cc6a076e905ce6ab72d1d96"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/93c4e0bbb90ac4e038fd",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/93c4e0bbb90ac4e038fd/endpoint-diagnostic.json",
        "sha256": "a880effb933417c3b38add0efac37c61e292e9b38739f6fba5514d636d921b7a"
      },
      "role_id": "source/f4/trojan/G2/i1/vmess",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/93c4e0bbb90ac4e038fd/training-diagnostic.json",
        "sha256": "e7390994c7b2940b6d6d40388605fdf7494374cc8097314611d1b2b3de2fb2b1"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/dd2b055f79a5fc0df77a/training-response-complete.json",
        "sha256": "268a03c9ef951c77705db331e43f373796e68067ca08631a0284f21bc1f23410"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/dd2b055f79a5fc0df77a",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/dd2b055f79a5fc0df77a/endpoint-diagnostic.json",
        "sha256": "024e93a231b24ac50aeb5b383f3110d76903a66b6db39ec7849ac646499a9e0c"
      },
      "role_id": "source/f4/vmess/G0/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/dd2b055f79a5fc0df77a/training-diagnostic.json",
        "sha256": "1d3bd78b9dcefbe5c60e6b642adb5d51efd65320588a36ae02ecd6def4e0665e"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5aa556a0141ab0f27830/training-response-complete.json",
        "sha256": "1a61bfcdd20a91333c97b2f10ce7cc40ddfd15c950bdde2f31a40d599e3b7e09"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5aa556a0141ab0f27830",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5aa556a0141ab0f27830/endpoint-diagnostic.json",
        "sha256": "028325b07a64c5e2dc5c3022258f2ae3e2205712898401065b4e8d33bfbde527"
      },
      "role_id": "source/f4/vmess/G0/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/5aa556a0141ab0f27830/training-diagnostic.json",
        "sha256": "6a6804f46d5a9f6f589eb8f6c9062a04dbd81e8c479995b43b428b900c372b20"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9c06efc8dd0c59f52efe/training-response-complete.json",
        "sha256": "6234f50f705543f415d8ead3276456894fd919e48e745b0b5a8239acb2eb8739"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9c06efc8dd0c59f52efe",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9c06efc8dd0c59f52efe/endpoint-diagnostic.json",
        "sha256": "49dd76152589c2abaa12bcf200933251b8fe8982331d16fa0a0191d6f32f60ac"
      },
      "role_id": "source/f4/vmess/G1/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/9c06efc8dd0c59f52efe/training-diagnostic.json",
        "sha256": "565e27be44abf2aaf71c54e4952d128d3cd3d960b20edb15afd6e8a41b162c5f"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/112db54c82185d6e3589/training-response-complete.json",
        "sha256": "b428bcdc0bb7ba1511084d948cfb9a3cc25282579bfdf61b7854e0636be7cc93"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/112db54c82185d6e3589",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/112db54c82185d6e3589/endpoint-diagnostic.json",
        "sha256": "c5aaff87d13b8df196d1ca118cecb88819eaa57251c11c0b82857cccb8686cee"
      },
      "role_id": "source/f4/vmess/G1/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/112db54c82185d6e3589/training-diagnostic.json",
        "sha256": "ce7515c47ed15ecae0b9c395ede2c5d56ed3844cddc4b91939e7637eca94fcc2"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/bfc45fba5ca93d91002d/training-response-complete.json",
        "sha256": "a09103387e42cb21d94073e61312d268c84109deb7a2e0d382685c4a7bd587fd"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/bfc45fba5ca93d91002d",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/bfc45fba5ca93d91002d/endpoint-diagnostic.json",
        "sha256": "106aaee40743b88c2c3c6711d1d18de6e7a0733524b1d1115b533c233c6c5981"
      },
      "role_id": "source/f4/vmess/G2/i0/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/bfc45fba5ca93d91002d/training-diagnostic.json",
        "sha256": "9531ab14dfc7d7d918a709c8891da12915790ce149b783832991f30ecd61d96a"
      }
    },
    {
      "barrier": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a88410030f778c5ad75c/training-response-complete.json",
        "sha256": "0c2581e2607911b019b1c66625d5912591f791010628c6b2b1cafecf32c63de4"
      },
      "directory": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a88410030f778c5ad75c",
      "query": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a88410030f778c5ad75c/endpoint-diagnostic.json",
        "sha256": "a103f8cb0a3e8340a0849655d76e1442d1987e6a6f33769c5bf74aac7b5876a3"
      },
      "role_id": "source/f4/vmess/G2/i1/shadowsocks",
      "training": {
        "path": "outputs/kernel-signal-interface-ksi1/run-01/frozen-full/roles/a88410030f778c5ad75c/training-diagnostic.json",
        "sha256": "5e7c97124759007b7134d4ad10aa03174ab61865f05e0dc953f7a11c9ea631d8"
      }
    }
  ],
  "session_seconds": 148.59177830000408,
  "source_tasks_expected": 120,
  "status": "frozen120-complete",
  "timings": [
    {
      "phase": "F0-authentication",
      "seconds": 1.9418321999255568
    },
    {
      "phase": "F1-engineering",
      "seconds": 0.690443400060758
    },
    {
      "phase": "F2-full-frozen-prediction-ledger",
      "seconds": 1.311522000003606
    },
    {
      "phase": "F3-all120-training-side-frozen-risk",
      "seconds": 68.60994430002756
    },
    {
      "phase": "F4-all120-exact-endpoint-query",
      "seconds": 75.02714799996465
    }
  ]
}
