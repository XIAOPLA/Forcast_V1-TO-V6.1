# erratic 移除 theta 改动记录

## 一、改动描述

**改动日期**：2026-05-24

**改动内容**：在 [ultimate_forecast_6.1.py](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/ultimate_forecast_6.1.py#L1033-L1038) 的 `_get_candidate_methods()` 中，将 `theta` 从 `erratic` 模式的候选方法池中移除。

**改动后 erratic 候选方法**（4 → 3）：

| 候选方法 | 方法类型 | 胜出率 | 保留理由 |
| --- | --- | ---: | --- |
| `winsorized` | V6新增 | 29.0% | 缩尾均值对抗极端波动 |
| `median_5` | 原有方法 | 19.4% | 中位数对异常值天然鲁棒 |
| `adida` | V6新增 | 22.6% | 聚合-分解法，见后续专项分析 |

**theta 当前状态**：仍保留在 `seasonal` 和 `stable` 模式中。

---

## 二、移除依据

### 2.1 方法机制与场景的失配

Theta 方法（M3 竞赛冠军）的核心机制是**趋势-季节分解**：

```
theta_line = (1 - theta) * trend_component + theta * original_series
forecast = mean(theta_line_recent) * horizon + (1 - theta) * trend_correction
```

Theta 的强大之处在于分解出季节成分和趋势成分后分别处理。然而 erratic 模式的定义是 zero_ratio < 25% 且 CV ≥ 70%，核心特征是**无确定性趋势、无季节周期、纯高频波动**。

面对纯波动数据，Theta 的分解框架找不到有意义的趋势或季节成分，其预测效果退化到近似简单平均——而此时 winsorized（截尾）和 median_5（中位数）这些针对异常值设计的方法效率更高。

### 2.2 消融实验证据

消融实验 `erratic_remove_theta`（来自 [消融实验报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/mode_pruning_experiments/results/mode_pruning_ablation_report.md)）结果：

| 指标 | 数值 |
| --- | ---: |
| 平均 MASE 变化 | **+0.000101** |
| 受影响物料数 | **2** |
| 受影响物料平均 MASE 变化 | +0.062418 |
| 替代方法 | tsb_opt:1, ma_5:1 |

这是 erratic 所有单独移除实验中代价最低的之一，验证了 theta 在 erratic 中的边际价值极低。

### 2.3 量化数据

来自 [method_contribution_report_v6.1.csv](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/results/method_contribution_report_v6.1.csv)：

| 指标 | theta in erratic | theta in seasonal | theta in stable |
| --- | ---: | ---: | ---: |
| 被测试次数 | 31 | 205 | 144 |
| 胜出次数 | **4** | 62 | 21 |
| 胜出率 | **12.9%** | 30.2% | 14.6% |
| 平均排名 | 2.74 | — | — |

- theta 在 erratic 的 12.9% 胜出率显著低于其在 seasonal（30.2%）和 stable（14.6%）中的表现。
- 平均排名 2.74 看似不低，但这是在只有 4-5 个候选方法中的排名，考虑到 erratic 的 31 个物料基数，4 次胜出的绝对贡献极小。

---

## 三、预期影响

| 指标 | 估算值 | 依据 |
| --- | ---: | --- |
| 受影响物料数 | **≤ 4** | theta 在 erratic 中胜出 4 次（当前贡献报告） |
| 预期 MASE 变化 | **+0.00010 ~ +0.00020** | 消融实验 +0.000101（2 物料），当前代码基线可能略有差异 |
| 回退路径 | winsorized / median_5 | 同为抗异常值方法，且胜出率更高 |

---

## 四、erratic 候选池演变总览

| 阶段 | 候选方法 | 候选数 |
| --- | --- | ---: |
| V6.1 初版 | winsorized, median_5, adida, theta, naive_drift | 5 |
| 移除 naive_drift 后 | winsorized, median_5, adida, theta | 4 |
| 移除 theta 后 | winsorized, median_5, adida | 3 |
| **adida 替换为 ma_3（当前）** | **winsorized, median_5, ma_3** | **3** |

erratic 候选池已从 V6.1 初版的 5 个收紧到 3 个，每个方法聚焦于波动数据的核心处理需求。

---

## 五、结论

1. 消融实验已验证 theta 从 erratic 移除的代价极低（MASE +0.000101，2 个物料）。
2. Theta 的趋势-季节分解框架与 erratic 的纯波动特征不匹配。
3. erratic 候选池当前缩减为 3 个方法（winsorized / median_5 / ma_3），更聚焦。

---

**关联文档**：
- [V6.1方法库精简改动报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/V6.1方法库精简改动报告.md)
- [erratic 移除 naive_drift](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/erratic_remove_naive_drift.md)
- [消融实验报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/mode_pruning_experiments/results/mode_pruning_ablation_report.md)