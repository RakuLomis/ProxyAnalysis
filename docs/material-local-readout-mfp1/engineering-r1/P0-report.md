# MFP1 P0来源核验

已从认证MUR完成链登记120个合法source作用域、四风险、480个OFF来源及20组冻结政策。仅工程先导四作用域数值读取获得本轮执行入口；实际H、query-pre、目标U训练数值及source-query均未开放。

{
  "asset_sources": {
    "frozen_policy_groups": 20,
    "historical_common_imported": false,
    "historical_controllers_imported": false,
    "historical_numerical_backend_imported": false,
    "passed": true,
    "source_query_reader": false,
    "source_scopes": 120,
    "tensor_payload_reads": 0,
    "training_reader": "closed authenticated source120 P/G native reader"
  },
  "mapping": {
    "hardcode_only": false,
    "passed": true,
    "q_indices": [
      106,
      98,
      99,
      27
    ],
    "q_names": [
      "log1p_F",
      "log1p_sum_U_up",
      "log1p_sum_U_down",
      "U_down_zero_bin"
    ],
    "source": "caller-authenticated producer schema",
    "t11_slice": [
      96,
      107
    ],
    "version": "MFP1-post-q4-v1"
  }
}
