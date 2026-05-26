# lumpy 移除 interval_based 改动记录

## 一、改动描述

**改动日期**：2026-05-24

**改动内容**：在 [ultimate_forecast_6.1.py](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/ultimate_forecast_6.1.py#L1014-L1021) 的 `_get_candidate_methods()` 中，将 `interval_based` 从 `lumpy` 模式的候选方法池中移除。

**改动后 lumpy 候选方法**（6 → 5）：

| 候选方法 | 方法类型 | 胜出率 | 保留理由 |
| --- | --- | ---: | --- |
| `winsorized` | V6新增 | 34.3% | 缩尾均值对抗脉冲波动，lumpy 核心方法 |
| `tsb_opt` | 原有方法 | 20.0% | 双参数概率-数量更新，适合波动间歇 |
| `adida` | V6新增 | 18.6% | 聚合-分解减少波动影响 |
| `croston` | V6新增 | 11.4% | 经典间歇需求基线 |
| `sba` | 原有方法 | 8.6% | Croston 偏差修正版，保留作为备选 |

**interval_based 当前状态**：仍保留在 `sparse` 和 `intermittent` 模式中。

---

## 二、移除依据

### 2.1 方法假设与数据特征的冲突

`interval_based`（间隔法）的核心假设是：**需求间隔相对稳定**，可以通过"平均间隔 × 平均需求量"来建模。其预测逻辑为：

```
forecast = (平均非零需求量) × (horizon / 平均需求间隔)
```

lumpy 模式的定义是 zero_ratio ≥ 25% 且 CV ≥ 70%，这意味着：
- 需求间隔**不稳定**（高 CV 意味着需求量剧烈波动、间隔也大幅震荡）
- 非零需求量的方差极大
- "平均间隔"和"平均需求量"这两个核心参数难以稳定估计

当间隔不稳定时，`interval_based` 的建模框架从根本上与数据特征冲突。

### 2.2 量化数据

来自 [method_contribution_report_v6.1.csv](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/results/method_contribution_report_v6.1.csv)：

| 指标 | interval_based in lumpy | interval_based in intermittent | interval_based in sparse |
| --- | ---: | ---: | ---: |
| 被测试次数 | 70 | 503 | 146 |
| 胜出次数 | **5** | 67 | 14 |
| 胜出率 | **7.1%** | 13.3% | 9.6% |
| 平均排名 | 3.75（全局） | — | — |

### 2.3 跨模式对比

`interval_based` 在不同模式中的表现差异：
- `intermittent`：胜出率 13.3% — 间隔相对稳定的间歇需求，与假设匹配良好
- `sparse`：胜出率 9.6% — 效率较低但假设仍成立
- `lumpy`：胜出率 **7.1%** — 最弱，因为假设被高 CV 破坏

### 2.4 候选池密度考量

lumpy 仅 70 个物料，却配置了 6 个候选方法（方法-物料比 = 1:11.7）。相比之下：
- intermittent：503 物料 / 6 方法 = 1:83.8
- sparse：146 物料 / 4 方法 = 1:36.5（移除 sba 后）

lumpy 的方法密度远高于其他模式，适当精简可减少无效竞争。

---

## 三、预期影响

| 指标 | 估算值 | 依据 |
| --- | ---: | --- |
| 受影响物料数 | **≤ 5** | interval_based 在 lumpy 中胜出 5 次 |
| 预期 MASE 变化 | **+0.00010 ~ +0.00015** | 低于 erratic 同级别移除（erratic_remove_theta: +0.000101 / 2 物料），因 lumpy 剩余 5 个方法中有 4 个同属间歇需求处理体系 |
| 回退路径 | sba / croston / adida / tsb_opt | 同为间歇需求方法，语义连续 |

---

## 四、结论

1. interval_based 依赖的"间隔稳定"假设在 lumpy 的高 CV 场景下被严重破坏。
2. 7.1% 胜出率是 lumpy 所有方法中最低的，5 个受影响物料影响极小。
3. lumpy 候选池从 6 → 5，减少方法冗余，候选池密度更合理。

---

**关联文档**：
- [V6.1方法库精简改动报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/docs/V6.1方法库精简改动报告.md)
- [消融实验报告](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6.1/mode_pruning_experiments/results/mode_pruning_ablation_report.md)