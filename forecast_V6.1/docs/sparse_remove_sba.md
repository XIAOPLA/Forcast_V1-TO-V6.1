# sparse 移除 sba 改动记录

## 一、改动描述

**改动日期**：2026-05-24

**改动内容**：在 [ultimate_forecast_6.1.py](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/ultimate_forecast_6.1.py#L1006-L1012) 的 `_get_candidate_methods()` 中，将 `sba` 从 `sparse` 模式的候选方法池中移除。

**改动后 sparse 候选方法**（5 → 4）：

| 候选方法 | 方法类型 | 胜出率 | 保留理由 |
| --- | --- | ---: | --- |
| `median_5` | 原有方法 | 62.3% | 中位数对零值天然鲁棒，sparse 核心方法 |
| `croston` | V6新增 | 11.6% | 经典间歇需求方法，分离需求量和间隔平滑 |
| `adida` | V6新增 | 10.3% | 聚合-分解法，减少零值干扰 |
| `interval_based` | 原有方法 | 9.6% | 需求间隔建模，适合稀疏场景 |

**sba 当前状态**：仍保留在 `intermittent` 和 `lumpy` 模式中。

---

## 二、移除依据

### 2.1 方法重叠分析

SBA（Syntetos-Boylan Approximation）是 Croston 方法的**偏差修正版**。两者的核心差异仅在于最终需求率估计上 SBA 乘以 `(1 - alpha/2)` 的修正因子：

```
Croston: forecast = (平滑需求量 / 平滑间隔) * horizon
SBA:     forecast = (1 - alpha/2) * (平滑需求量 / 平滑间隔) * horizon
```

在 sparse 场景（zero_ratio ≥ 80%）下，需求间隔远大于非零值之间的统计差异，SBA 的偏差修正效果被极度稀释——当大部分数据为零时，需求量均值的微小修正对最终预测的影响可以忽略不计。

### 2.2 量化数据

来自 [method_contribution_report_v6.1.csv](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/results/method_contribution_report_v6.1.csv)：

| 指标 | sba in sparse | croston in sparse | sba in intermittent |
| --- | ---: | ---: | ---: |
| 被测试次数 | 146 | 146 | 503 |
| 胜出次数 | **9** | 17 | 58 |
| 胜出率 | **6.2%** | 11.6% | 11.5% |

### 2.3 跨模式对比

SBA 在不同模式中的表现差异显著：
- `intermittent`（503 物料）：胜出 58 次（11.5%）— 有效
- `lumpy`（70 物料）：胜出 6 次（8.6%）— 较弱
- `sparse`（146 物料）：胜出 9 次（6.2%）— **最弱**

这表明 SBA 的设计假设（偏差修正）在 intermediate 级别的零值比（25%-80%）下最有价值，而在极端稀疏（≥80%）下，偏差修正的意义递减。

---

## 三、预期影响

| 指标 | 估算值 | 依据 |
| --- | ---: | --- |
| 受影响物料数 | **≤ 9** | sba 在 sparse 中胜出 9 次 |
| 预期 MASE 变化 | **+0.00010 ~ +0.00020** | 参照 sparse_remove_weighted_ma_5 的 MASE +0.000259（3 物料），sba 虽多 6 个物料但 croston 作为高度相似方法可无缝替代，单物料冲击更小 |
| 回退路径 | croston / interval_based | croston 与 sba 最接近，interval_based 同为间隔建模方法 |

### 受影响物料预期回退

9 个受影响物料中，预计 ≥ 6 个会回退到 `croston`（功能最接近的方法），其余回退到 `interval_based` 或 `adida`。由于 croston 和 sba 的预测结果通常非常接近，单物料 MASE 上升幅度极低。

---

## 四、结论

1. SBA 作为 Croston 偏差修正版，在 zero_ratio ≥ 80% 的 sparse 场景下，偏差修正效果可忽略不计。
2. 移除后 sparse 候选池从 5 → 4，去除冗余，每个保留方法代表一种不同的问题处理思路（中位数鲁棒 / 间隔分离平滑 / 聚合降零 / 间隔建模）。
3. 性能损失极低，因为大多数受影响物料会被 croston 无缝接替。

---

**关联文档**：
- [V6.1方法库精简改动报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/V6.1方法库精简改动报告.md)
- [消融实验报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/mode_pruning_experiments/results/mode_pruning_ablation_report.md)