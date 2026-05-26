# erratic adida 替换为 ma_3 改动记录

## 一、改动描述

**改动日期**：2026-05-24

**改动内容**：在 [ultimate_forecast_6.1.py](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/ultimate_forecast_6.1.py#L1033-L1038) 的 `_get_candidate_methods()` 中，将 `adida` 替换为 `ma_3`。

**改动后 erratic 候选方法**：

| 候选方法 | 方法类型 | 胜出率（替换前） | 保留/新增理由 |
| --- | --- | ---: | --- |
| `winsorized` | V6新增 | 29.0% | 缩尾均值对抗极端波动 |
| `median_5` | 原有方法 | 19.4% | 中位数对异常值天然鲁棒 |
| `ma_3` **★新增** | 原有方法 | — | 短期时序平滑，语义透明 |

**adida 当前状态**：仍保留在 `sparse`、`lumpy`、`intermittent` 模式中。

---

## 二、替换依据

### 2.1 综合推演结论

在 [adida 合理性分析](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/erratic_remove_theta.md)（参见上一轮分析）中已经详细推演：

ADIDA 在 erratic（zero_ratio < 25%）中的实际行为退化为**窗口为 2-3 的移动平均**：

```
avg_interval ≈ 1 / (1 - 0.20) ≈ 1.25
agg_level = ceil(1.25) = 2

ADIDA ≈ mean(两两聚合和) / 2 ≈ MA-2~MA-3
```

ADIDA "因错而对"——它起作用的原因不是聚合降零（zero_ratio 太低，无零可降），而是无意中提供了 erratic 需要的短期时序平滑。

### 2.2 替换理由

| 对比项 | adida（替换前） | ma_3（替换后） |
| --- | --- | --- |
| 设计语义 | 间歇需求聚合-分解 | 简单移动平均平滑 |
| 在 erratic 中的实际作用 | 窗口 2-3 的隐式平滑 | 窗口 3 的显式平滑 |
| 语义透明度 | ❌ 不透明，"为什么间歇方法在低零值模式中？" | ✅ 透明，"短期平均平滑波动" |
| 计算复杂度 | 需要计算间隔、聚合、分解 | O(n)，直接窗口平均 |
| 与其他方法互补性 | — | 与 winsorized（截尾）+ median_5（中心）互补为"平滑+截尾+中位数"三角 |

### 2.3 预期影响

| 指标 | 估算值 | 依据 |
| --- | --- | --- |
| 受影响物料数 | **≤ 7** | adida 在 erratic 中胜出 7 次 |
| 预期 MASE 变化 | **极小，可能改善** | ma_3 是 ADIDA 退化行为的精确化版本，预期效果接近甚至更好 |
| 回退/替代路径 | ma_3 直接替代 | 两种方法在 erratic 中的实际平滑窗口高度相似 |

---

## 三、erratic 候选池演变完整路线

| 阶段 | 候选方法 | 候选数 |
| --- | --- | ---: |
| V6.1 初版 | winsorized, median_5, adida, theta, naive_drift | **5** |
| 第 1 次收窄 | winsorized, median_5, adida, theta | **4**（-naive_drift） |
| 第 2 次收窄 | winsorized, median_5, adida | **3**（-theta） |
| **第 3 次收窄（当前）** | **winsorized, median_5, ma_3** | **3**（adida → ma_3） |

---

## 四、结论

1. **语义修复**：ADIDA（间歇需求方法）在 erratic（低零值）中存在方法-模式错位，ma_3 提供了更直接、更透明的平滑语义。
2. **功能等价**：ADIDA 在 erratic 中的实际行为退化为小窗口移动平均，ma_3 精确提供了同等功能。
3. **计算更优**：ma_3 无需计算间隔、无需聚合分解，复杂度更低。
4. **互补三角成型**：winsorized（截尾抗极端值）+ median_5（中位数稳健估计）+ ma_3（短期平滑），形成 erratic 波动物料的三层防护。

---

**关联文档**：
- [V6.1方法库精简改动报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/V6.1方法库精简改动报告.md)
- [erratic 移除 naive_drift](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/erratic_remove_naive_drift.md)
- [erratic 移除 theta](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/erratic_remove_theta.md)