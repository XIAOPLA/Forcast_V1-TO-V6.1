# V6.1 按模式收紧候选方法消融实验报告

## 一、实验目标

本轮实验不做全局删除，而是针对“某个数据模式中的低胜出扩展方法/通用方法”做消融。
判断标准是：如果移除后整体 MASE 基本不变，且受影响物料很少，则该方法可以从对应模式候选池中移除。

## 二、基线结果

| 指标 | 基线 |
| --- | ---: |
| 物料数 | 1239 |
| 平均 MASE | 0.185557 |
| 平均总量误差 | 21.913997 |
| 中位 MASE | 0.038110 |
| V6 新增方法采用数 | 415 |

## 三、实验汇总

| 实验ID                                      | 目标模式   | 移除方法                                    | 原因                                                                                                |   平均MASE |   平均MASE变化 |   平均总量误差 |   平均总量误差变化 |   中位MASE |   V6新增方法采用数 |   受影响物料数 | 主要替代方法                                                          |
|:--------------------------------------------|:-----------|:--------------------------------------------|:----------------------------------------------------------------------------------------------------|-----------:|---------------:|---------------:|-------------------:|-----------:|-------------------:|---------------:|:----------------------------------------------------------------------|
| seasonal_remove_naive_drift                 | seasonal   | naive_drift                                 | naive_drift 在 seasonal 中仅胜出 3 次，作为通用趋势外推方法与季节模式匹配度弱。                     |   0.185819 |       0.000263 |        21.9243 |           0.01027  |   0.038155 |                413 |              3 | median_5:231; ma_5:164; ma_3:94; seasonal_naive:85; interval_based:80 |
| trending_remove_theta                       | trending   | theta                                       | theta 在 trending 中仅胜出 2 次，趋势模式已有 optimized_des/damped_trend/naive_drift 等更直接方法。 |   0.185568 |       1.1e-05  |        21.9232 |           0.00923  |   0.03811  |                413 |              2 | median_5:231; ma_5:164; ma_3:94; seasonal_naive:86; interval_based:80 |
| trending_remove_optimized_ses               | trending   | optimized_ses                               | optimized_ses 在 trending 中仅胜出 2 次，单指数平滑缺少趋势项，功能匹配度弱。                       |   0.185603 |       4.6e-05  |        21.9223 |           0.008304 |   0.03811  |                417 |              2 | median_5:231; ma_5:164; ma_3:94; seasonal_naive:85; interval_based:80 |
| trending_remove_theta_optimized_ses         | trending   | theta, optimized_ses                        | 同时移除 trending 中两个低胜出扩展方法，检验组合收紧影响。                                          |   0.185614 |       5.8e-05  |        21.9315 |           0.017534 |   0.03811  |                415 |              4 | median_5:231; ma_5:164; ma_3:94; seasonal_naive:86; interval_based:80 |
| sparse_remove_weighted_ma_5                 | sparse     | weighted_ma_5                               | weighted_ma_5 在 sparse 中仅胜出 3 次，移动平均类方法易受零值稀疏性干扰。                           |   0.185815 |       0.000259 |        21.9199 |           0.005916 |   0.038155 |                413 |              3 | median_5:232; ma_5:164; ma_3:94; seasonal_naive:85; interval_based:80 |
| erratic_remove_tsb_opt                      | erratic    | tsb_opt                                     | tsb_opt 在 erratic 中仅胜出 1 次，主要面向间歇需求，不是波动模式核心方法。                          |   0.185654 |       9.7e-05  |        21.9163 |           0.002328 |   0.03811  |                415 |              1 | median_5:231; ma_5:164; ma_3:95; seasonal_naive:85; interval_based:80 |
| erratic_remove_croston                      | erratic    | croston                                     | croston 在 erratic 中仅胜出 1 次，主要面向间歇需求，与低零值高波动模式匹配弱。                      |   0.185777 |       0.00022  |        21.9159 |           0.001939 |   0.03811  |                415 |              1 | median_5:231; ma_5:164; ma_3:94; seasonal_naive:85; interval_based:80 |
| erratic_remove_optimized_ses                | erratic    | optimized_ses                               | optimized_ses 在 erratic 中仅胜出 1 次，对极端波动数据的鲁棒性不足。                                |   0.185604 |       4.7e-05  |        21.916  |           0.001987 |   0.03811  |                416 |              1 | median_5:231; ma_5:164; ma_3:94; seasonal_naive:85; interval_based:80 |
| erratic_remove_sba                          | erratic    | sba                                         | sba 在 erratic 中仅胜出 2 次，主要面向间歇需求，可检查是否应限制到间歇/稀疏类。                     |   0.185673 |       0.000116 |        21.9351 |           0.02114  |   0.038155 |                415 |              2 | median_5:232; ma_5:164; ma_3:95; seasonal_naive:85; interval_based:80 |
| erratic_remove_theta                        | erratic    | theta                                       | theta 在 erratic 中仅胜出 2 次，需验证其在波动模式中的边际价值。                                    |   0.185657 |       0.000101 |        21.916  |           0.001973 |   0.03811  |                413 |              2 | median_5:231; ma_5:165; ma_3:94; seasonal_naive:85; interval_based:80 |
| erratic_remove_low_win_intermittent_methods | erratic    | sba, tsb_opt, croston                       | 同时移除 erratic 中低胜出的间歇需求方法组，检验是否可整体收紧。                                     |   0.185991 |       0.000434 |        21.9394 |           0.025407 |   0.038155 |                415 |              4 | median_5:232; ma_5:164; ma_3:96; seasonal_naive:85; interval_based:80 |
| erratic_remove_all_low_win_extensions       | erratic    | sba, tsb_opt, croston, theta, optimized_ses | 移除 erratic 中全部低胜出扩展方法，检验最激进的波动模式收紧影响。                                   |   0.186185 |       0.000628 |        21.9447 |           0.030679 |   0.038155 |                414 |              7 | median_5:232; ma_5:165; ma_3:97; seasonal_naive:85; interval_based:80 |

## 四、受影响物料汇总

| 实验ID                                      |   受影响物料数 |   平均MASE变化_仅受影响 |   最大MASE上升 |   平均总量误差变化_仅受影响 | 替代方法分布                                      |
|:--------------------------------------------|---------------:|------------------------:|---------------:|----------------------------:|:--------------------------------------------------|
| seasonal_remove_naive_drift                 |              3 |                0.108515 |       0.169249 |                     4.24152 | optimized_des:1; optimized_ses:1; optimized_hw:1  |
| trending_remove_theta                       |              2 |                0.006976 |       0.013034 |                     5.71794 | seasonal_naive:1; optimized_des:1                 |
| trending_remove_optimized_ses               |              2 |                0.028788 |       0.057434 |                     5.14428 | damped_trend:2                                    |
| trending_remove_theta_optimized_ses         |              4 |                0.017882 |       0.057434 |                     5.43111 | damped_trend:2; seasonal_naive:1; optimized_des:1 |
| sparse_remove_weighted_ma_5                 |              3 |                0.106794 |       0.15015  |                     2.44319 | median_5:1; tsb_opt:1; croston:1                  |
| erratic_remove_tsb_opt                      |              1 |                0.120701 |       0.120701 |                     2.88476 | ma_3:1                                            |
| erratic_remove_croston                      |              1 |                0.272984 |       0.272984 |                     2.40226 | winsorized:1                                      |
| erratic_remove_optimized_ses                |              1 |                0.058328 |       0.058328 |                     2.46143 | theta:1                                           |
| erratic_remove_sba                          |              2 |                0.07216  |       0.081831 |                    13.0964  | ma_3:1; median_5:1                                |
| erratic_remove_theta                        |              2 |                0.062418 |       0.092403 |                     1.22201 | tsb_opt:1; ma_5:1                                 |
| erratic_remove_low_win_intermittent_methods |              4 |                0.134501 |       0.272984 |                     7.86994 | ma_3:2; median_5:1; winsorized:1                  |
| erratic_remove_all_low_win_extensions       |              7 |                0.11118  |       0.272984 |                     5.43011 | ma_3:3; winsorized:2; median_5:1; ma_5:1          |

## 五、初步结论

### 可优先考虑移除的模式候选

- `seasonal_remove_naive_drift`：平均 MASE 变化 0.000263，受影响物料 3 个。
- `trending_remove_theta`：平均 MASE 变化 0.000011，受影响物料 2 个。
- `trending_remove_optimized_ses`：平均 MASE 变化 0.000046，受影响物料 2 个。
- `trending_remove_theta_optimized_ses`：平均 MASE 变化 0.000058，受影响物料 4 个。
- `sparse_remove_weighted_ma_5`：平均 MASE 变化 0.000259，受影响物料 3 个。
- `erratic_remove_tsb_opt`：平均 MASE 变化 0.000097，受影响物料 1 个。
- `erratic_remove_croston`：平均 MASE 变化 0.000220，受影响物料 1 个。
- `erratic_remove_optimized_ses`：平均 MASE 变化 0.000047，受影响物料 1 个。
- `erratic_remove_sba`：平均 MASE 变化 0.000116，受影响物料 2 个。
- `erratic_remove_theta`：平均 MASE 变化 0.000101，受影响物料 2 个。
- `erratic_remove_low_win_intermittent_methods`：平均 MASE 变化 0.000434，受影响物料 4 个。

### 需要谨慎或暂缓移除的候选

- `erratic_remove_all_low_win_extensions`：平均 MASE 变化 0.000628，受影响物料 7 个。

## 六、文件说明

- `mode_pruning_ablation_summary.csv`：每个消融实验的总体影响。
- `mode_pruning_changed_items_summary.csv`：每个实验中方法发生变化的物料汇总。
- `baseline_results.csv`：恢复 `sba/naive_drift/damped_trend` 后的当前基线逐物料结果。
- `*_results.csv`：每个消融实验的逐物料结果。
- `*_changed_items.csv`：每个消融实验中方法发生变化的物料明细。
