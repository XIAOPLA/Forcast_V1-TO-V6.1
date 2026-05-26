# trending 移除 naive_drift 改动记录

## 一、改动描述

**改动日期**：2026-05-24

**改动内容**：在 [ultimate_forecast_6.1.py](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/ultimate_forecast_6.1.py#L998-L1003) 的 `_get_candidate_methods()` 中，将 `naive_drift` 从 `trending` 模式的候选方法池中移除。

**改动后 trending 候选方法**（4 → 3）：

| 候选方法 | 方法类型 | 胜出率 | 保留理由 |
| --- | --- | ---: | --- |
| `optimized_des` | 原有方法 | 22.5% | Holt 线性趋势平滑，趋势预测核心基线 |
| `damped_trend` | V6新增 | 19.7% | 唯一带阻尼因子的模型，防止趋势过度外推 |
| `optimized_hw` | 原有方法 | 33.8% | Holt-Winters 季节-趋势复合，trending 胜出率最高 |

**naive_drift 当前状态**：已从所有模式中移除，不再出现在任何候选池中（此前已从 erratic 和 seasonal 中移除）。

---

## 二、移除依据

### 2.1 详细数据分析

来自当前运行结果（预测物料数 1239）：

**trending 模式胜出分布（71 物料）**：

| 排名 | 方法 | 胜出数 | 胜出率 | 平均MASE | 中位MASE |
|:---:|---| ---: | ---: | ---: | ---: |
| 1 | optimized_hw | 24 | 33.8% | 0.5081 | 0.2659 |
| 2 | naive_drift | 17 | 23.9% | 1.0131 | 0.2585 |
| 3 | optimized_des | 16 | 22.5% | 1.1771 | 0.1613 |
| 4 | damped_trend | 14 | 19.7% | 1.4240 | 0.4899 |

**组合内竞争强度**：

| 指标 | naive_drift | optimized_des | damped_trend | optimized_hw |
| --- | ---: | ---: | ---: | ---: |
| 组合平均排名 | 2.89 | 2.16 | 2.07 | 2.16 |
| Top3 率 | 54.9% | 60.9% | 97.2% | 59.1% |

naive_drift 在组合内平均排名和 Top3 率上均落后于其他三个方法。

### 2.2 核心问题：41% 的胜利是 degenerate 行为

检查 17 个 naive_drift 胜出的物料，发现 **7 个物料（41.2%）的预测结果为 0**：

| 物料编码 | MASE | 预测总量 | 实际总量 | 行为说明 |
| --- | ---: | ---: | ---: | ---: |
| CJ1010008815 | 0.1983 | 0 | 66 | 走势下降 → max(0,·) 截断 |
| CJ1010550023 | 0.0 | 0 | 0 | 全零序列 |
| CJ1021050318 | 0.0 | 0 | 0 | 全零序列 |
| CJ1021210023 | 0.0 | 0 | 0 | 全零序列 |
| CJ4141120416 | 0.0 | 0 | 0 | 全零序列 |
| CJ4142430127 | 0.0 | 0 | 0 | 全零序列 |
| CJ4142470022 | 0.0 | 0 | 0 | 全零序列 |

其中 7 个中有 6 个是预测零→实际零（MASE=0），这些序列已属于 intermittent/sparse 而非真正的 trending。这不是在表达趋势洞察，而是 `max(0,·)` 截断将负预测硬塞成零的 degenerate 行为。

### 2.3 与 optimized_des 的功能重叠

naive_drift 的本质能力——线性趋势外推——与 optimized_des（Holt 线性趋势平滑）高度重叠：

| 对比维度 | naive_drift | optimized_des |
| --- | --- | --- |
| 趋势计算 | `(last-first)/(n-1)` 仅用首尾 2 点 | 全序列平滑估计 alpha, beta |
| 端点敏感性 | 极高（一次异常值即摧毁预测） | 低（整条序列加权抑制噪声） |
| 对下降趋势处理 | 直接跌至零 | 平滑衰减，不会 jump to zero |
| 干净直线场景 | 精确 | 接近（平滑后略有偏差） |
| 有噪声趋势场景 | 脆弱 | 稳健 |

naive_drift 仅在其极端简化假设成立时（干净直线 + 代表性端点）优于 optimized_des，而在噪声场景下表现显著更差。

### 2.4 naive_drift 的移除路线

| 阶段 | 移除位置 | 说明 |
| --- | --- | --- |
| V6.1 初版 | seasonal 中移除 | 季节性数据不适用趋势外推 |
| 第 1 轮收窄 | erratic 中移除 | 纯波动模式不适用趋势外推 |
| **第 2 轮收窄（当前）** | **trending 中移除** | 与 optimized_des 重叠，41% 胜利为退化行为 |

至此，`naive_drift` 从整个预测体系中完全移除。

---

## 三、预期影响

| 指标 | 估算值 | 依据 |
| --- | ---: | --- |
| 受影响物料数 | **17 / 1239 = 1.37%** | naive_drift 在 trending 中胜出 17 次 |
| 预期整体 MASE 变化 | **+0.0001 ~ +0.0003** | 17 个物料回退到 optimized_des 或 damped_trend |
| trending 内 MASE 变化 | 4 个干净线性趋势物料轻微上升 | 其他 13 个物料 MASE 持平或改善 |
| 6 个零预测物料 | **可能改善** | optimized_des 或 damped_trend 给出非零预测 |
| trending 候选池 | 4 → 3 | 功能完全区分 |

---

## 四、trending 候选池演变

| 阶段 | 候选方法 | 候选数 |
| --- | --- | ---: |
| V6.1 初版 | optimized_des, damped_trend, naive_drift, optimized_hw, theta, optimized_ses | 6 |
| 第 1 轮 | optimized_des, damped_trend, naive_drift, optimized_hw | 4 |
| **第 2 轮（当前）** | **optimized_des, damped_trend, optimized_hw** | **3** |

trending 的三个方法覆盖趋势预测的完整光谱：
- **optimized_des**：线性趋势平滑 — 趋势预测基线
- **damped_trend**：趋势衰减 — 防止过度外推
- **optimized_hw**：周期-趋势复合 — 含季节分量的趋势场景

---

## 五、结论

1. naive_drift 的 41% 胜利来自 `max(0,·)` 截断导致的退化零预测，不具备真正的趋势洞察。
2. 核心功能已完全被 optimized_des 覆盖，后者是更稳健的替代。
3. 完全移除后预测体系中再无 naive_drift，也无需恢复。
4. trending 的 3 个方法功能互不重叠，形成趋势预测的稳定三角。

---

**关联文档**：
- [V6.1方法库精简改动报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/V6.1方法库精简改动报告.md)
- [数据模式与候选方法参考文档](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/数据模式与候选方法参考文档.md)
- [消融实验报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/mode_pruning_experiments/results/mode_pruning_ablation_report.md)