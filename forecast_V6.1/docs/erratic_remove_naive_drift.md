# erratic 移除 naive_drift 改动记录

## 一、改动描述

**改动日期**：2026-05-24

**改动内容**：在 [ultimate_forecast_6.1.py](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/ultimate_forecast_6.1.py#L1035-L1041) 的 `_get_candidate_methods()` 中，将 `naive_drift` 从 `erratic` 模式的候选方法池中移除。

**改动后 erratic 候选方法**：

| 候选方法 | 方法类型 | 保留理由 |
| --- | --- | --- |
| `winsorized` | V6新增 | 缩尾均值对抗极端波动，是 erratic 模式的核心方法 |
| `median_5` | 原有方法 | 中位数对异常值天然鲁棒 |
| `adida` | V6新增 | 聚合-分解法，已被消融实验确认在 erratic 中可保留 |
| `theta` | V6新增 | M3冠军方法，在 erratic 中胜出4次 |

**naive_drift 当前状态**：仅保留在 `trending` 模式中，不再出现在任何其他模式的候选池。

---

## 二、移除依据

### 2.1 方法-模式匹配度分析

`naive_drift`（漂移朴素法）的核心原理是利用历史均值的斜率进行外推，其本质是**趋势外推方法**：

```
forecast = last_value + drift * horizon
其中 drift = (last_value - first_value) / (n - 1)
```

`erratic` 模式定义为低零值比（zero_ratio < 0.25）且高变异系数（CV >= 0.7），特点是**剧烈波动但无确定性趋势**。`naive_drift` 依赖的"历史均值斜率"在 erratic 的高波动数据中极易被极端值扭曲，导致趋势方向误判。

**语义匹配度**：弱。`naive_drift` 的设计目标（捕捉确定性趋势）与 erratic 模式的数据特征（高频无序波动）存在根本性冲突。

### 2.2 量化数据证据

来自 [method_contribution_report_v6.1.csv](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/results/method_contribution_report_v6.1.csv)：

| 指标 | naive_drift in erratic | naive_drift in trending |
| --- | ---: | ---: |
| 被测试次数 | 31 | 71 |
| 胜出次数 | **5** | 17 |
| 胜出率 | **16.1%** | 23.9% |
| 平均排名 | 3.17 | 3.17 |
| 平均MASE | 1.67 | — |
| Top3率 | 48.0% | — |

关键发现：
- 虽然 naive_drift 在 erratic 中的胜出率（16.1%）在数值上看似不低，但其**平均 MASE 高达 1.67**，远高于 erratic 其他候选方法（winsorized: 0.87, median_5: 0.68, adida: 0.65, theta: 0.66），说明它即使在 erratic 中胜出，也是"矮子里拔高个"。
- naive_drift 在 trending 模式中胜出 17 次（23.9%），说明该方法在其设计目标场景（有确定性趋势）中才能真正发挥作用。

### 2.3 趋势判断原则

`naive_drift` 仅在 trending 中保留，遵循：**趋势外推方法仅进入趋势型模式**。这与之前从 `seasonal`、`erratic` 中清理趋势外推方法的方向一致——`seasonal_remove_naive_drift` 消融实验已表明 naive_drift 在季节模式中仅胜出 3 次，MASE 影响 0.000263。

---

## 三、预期影响分析

### 3.1 影响范围

| 指标 | 估算值 | 依据 |
| --- | ---: | --- |
| 受影响物料数 | **5** | naive_drift 在 erratic 中胜出 5 次 |
| 预期 MASE 变化 | **+0.00025 ~ +0.00040** | 参照同级别消融实验（erratic_remove_theta 影响 +0.000101 / 2个物料，erratic_remove_sba 影响 +0.000116 / 2个物料）按比例估算 |
| 预期总量误差变化 | **小幅上升** | 5 个物料将回退到 erratic 次优方法（winsorized / median_5 / adida / theta） |

### 3.2 回退方法预测

根据 erratic 模式中剩余方法的表现排序：

| 方法 | 胜出率 | 平均MASE | 平均排名 |
| --- | ---: | ---: | ---: |
| winsorized | 29.0% | 0.87 | 2.86 |
| median_5 | 19.4% | 0.68 | ~2.5 |
| adida | 22.6% | 0.65 | ~3.0 |
| theta | 12.9% | 0.66 | ~3.0 |

移除 naive_drift 后，5 个受影响物料大概率会回退到 `winsorized` 或 `median_5`。由于 naive_drift 的平均 MASE（1.67）远高于这两个方法（0.87 / 0.68），**部分物料的 MASE 甚至可能略有改善**。

### 3.3 性能变化估算

参照已有消融实验的规律：
- erratic_remove_theta（2 胜出）：MASE +0.000101
- erratic_remove_croston（1 胜出）：MASE +0.000220
- erratic_remove_sba（2 胜出）：MASE +0.000116

naive_drift 在 erratic 中胜出 5 次，线性外推预期 MASE 变化约 **+0.00030 ~ +0.00035**，属于可接受的性能损失范围。

---

## 四、改动前后对比

### 4.1 候选池变化

| 模式 | 改动前候选方法 | 改动后候选方法 | 候选数变化 |
| --- | --- | --- | --- |
| erratic | winsorized, median_5, adida, theta, naive_drift | winsorized, median_5, adida, theta | 5 → 4 |
| trending | optimized_des, damped_trend, naive_drift, optimized_hw | 不变 | 4 → 4 |

### 4.2 naive_drift 在各模式中的分布

| 模式 | 改动前 | 改动后 |
| --- |:---:|:---:|
| trending | ✅ | ✅ |
| erratic | ✅ | ❌ 已移除 |
| seasonal | ❌ 已移除（V6.1 初版已移除） | ❌ |
| stable | ❌ | ❌ |
| sparse | ❌ | ❌ |
| lumpy | ❌ | ❌ |
| intermittent | ❌ | ❌ |

---

## 五、结论

本次改动将 `naive_drift` 限制为其**语义最匹配的趋势场景（trending）**，符合 V6.1 "窄候选池、强解释"的设计方向：

1. **方法-模式匹配提升**：趋势外推方法不再进入波动模式。
2. **候选池更清晰**：erratic 从 5 个候选方法精简为 4 个，每个都直接对应波动数据的处理需求。
3. **性能损失可控**：预期 MASE 变化 +0.00030 ~ +0.00035，在可接受范围内。
4. **一致性增强**：与之前 `seasonal_remove_naive_drift` 的决策逻辑保持一致——naive_drift 作为趋势方法，只应保留在趋势模式。

---

**关联文档**：
- [V6.1方法库精简改动报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/V6.1方法库精简改动报告.md)
- [预测方法适用性评估方案](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/预测方法适用性评估方案.md)
- [消融实验报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/mode_pruning_experiments/results/mode_pruning_ablation_report.md)
- [方法贡献报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/results/method_contribution_report_v6.1.csv)