# 智能物料需求预测系统 Code Wiki

## 目录

1. [项目概述](#1-项目概述)
2. [项目架构](#2-项目架构)
3. [模块职责](#3-模块职责)
4. [核心类详解](#4-核心类详解)
5. [方法库详解](#5-方法库详解)
6. [依赖关系](#6-依赖关系)
7. [项目运行方式](#7-项目运行方式)
8. [数据格式说明](#8-数据格式说明)
9. [输出文件说明](#9-输出文件说明)

---

## 1. 项目概述

**项目名称**: 智能物料需求预测系统 - 扩展方法库版 (v6)

**核心功能**: 针对物料需求数据进行智能预测分析，自动识别数据模式并选择最优预测方法。

**版本演进**:

| 版本 | 方法数量 | 核心改进 |
|------|---------|----------|
| V5 | 9种 | 基础自适应预测框架 |
| V6 | 17种 | 扩展方法库 + 跨模式方法测试 |

**主要技术指标**:

- **MASE** (Mean Absolute Scaled Error): 主要评估指标
- **数据模式识别**: 7种业务模式 + 1种全零模式
- **最优区间**: 13-26周自动寻优

---

## 2. 项目架构

```
forecast_V6/
│
├── ultimate_forecast_6.py      # 主程序（含8个核心类）
├── ready_data.csv              # 输入数据文件
├── ultimate_prediction_results_v6.csv   # 预测结果
├── comparison_report_v6.csv     # 基准方法对比报告
├── drift_analysis_report_v6.csv # 概念漂移分析报告
├── v5_v6_comparison.csv        # V5-V6对比报告
└── V6实验报告.md              # 实验报告文档
```

---

## 3. 模块职责

### 3.1 核心模块划分

| 模块名 | 类名 | 职责 |
|--------|------|------|
| 变化点检测 | `ChangePointDetector` | 检测时间序列中的结构变化点 |
| 数据分析 | `DataAnalyzer` | 分析时间序列特征，识别数据模式 |
| 区间优化 | `OptimalIntervalFinder` | 自动寻找最优训练数据区间 |
| 自适应分析 | `AdaptiveDataAnalyzer` | 综合多层次分析，解决模式漂移 |
| 方法库 | `UltimateForecastMethods` | 17种预测方法的实现 |
| 模型选择 | `AdaptiveModelSelector` | 根据模式匹配最佳方法 |
| 预测执行 | `AdaptiveForecaster` | 主流程控制，结果汇总输出 |

### 3.2 模块依赖关系图

```
AdaptiveForecaster (主控)
    │
    ├── AdaptiveDataAnalyzer
    │       │
    │       ├── DataAnalyzer (×3: 全历史/最优区间/近期)
    │       ├── OptimalIntervalFinder
    │       └── ChangePointDetector
    │
    └── AdaptiveModelSelector
            │
            ├── AdaptiveDataAnalyzer
            └── UltimateForecastMethods (17种方法)
```

---

## 4. 核心类详解

### 4.1 ChangePointDetector

**文件位置**: [ultimate_forecast_6.py#L33-L135](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6/ultimate_forecast_6.py#L33-L135)

**功能**: 检测时间序列中的结构性变化点

**核心方法**:

| 方法 | 参数 | 返回值 | 说明 |
|------|------|--------|------|
| `detect_cusum` | `series`, `threshold_sigma=1.5` | `(change_idx, significance)` | CUSUM变点检测 |
| `detect_mean_shift` | `series` | `(change_idx, significance)` | 均值漂移检测 |
| `detect_variance_shift` | `series` | `(change_idx, significance)` | 方差漂移检测 |
| `detect` | `series` | `int/None` | 综合检测，返回变化点位置 |

**算法原理**:

- **CUSUM**: 累积和检测，标准化后累加，超过阈值触发
- **Mean Shift**: Mann-Whitney U检验，前后半段分布差异
- **Variance Shift**: 方差比值检验，ratio > 3.0触发

---

### 4.2 DataAnalyzer

**文件位置**: [ultimate_forecast_6.py#L137-L302](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6/ultimate_forecast_6.py#L137-L302)

**功能**: 分析时间序列特征，识别数据模式

**关键属性**:

```python
THRESHOLD_SPARSE = 0.8        # 稀疏阈值（零值比例）
THRESHOLD_INTERMITTENT = 0.25 # 间歇阈值
THRESHOLD_CV = 0.7           # 变异系数阈值
TREND_PVALUE_THRESHOLD = 0.05 # 趋势检验p值阈值
TREND_R2_THRESHOLD = 0.1     # 趋势R²阈值
```

**核心方法**:

| 方法 | 功能 |
|------|------|
| `_analyze()` | 提取28个统计特征 |
| `_detect_trend()` | 线性回归检测趋势 |
| `_detect_seasonality()` | ACF自相关检测季节性 |
| `get_pattern_type()` | 返回模式类型 |

**模式识别逻辑** (`get_pattern_type`):

```python
if 序列全零:
    return 'all_zero'
elif 存在季节性:
    return 'seasonal'
elif 存在显著趋势:
    return 'trending'
elif 零值比例 >= 0.8:
    return 'sparse'
else:
    # SBC矩阵四象限分类
    高间歇且高波动 → 'lumpy'
    高间歇且低波动 → 'intermittent'
    低间歇且高波动 → 'erratic'
    低间歇且低波动 → 'stable'
```

**输出特征字典** (`analysis`):

| 特征名 | 说明 |
|--------|------|
| `zero_ratio` | 零值比例 |
| `cv` | 变异系数 |
| `skewness` | 偏度 |
| `kurtosis` | 峰度 |
| `volatility` | 波动率 |
| `acf_1/acf_3/acf_5` | 自相关系数 |
| `trend_direction` | 趋势方向 |
| `seasonal_flag` | 季节性标记 |
| `mean/std/median` | 基本统计量 |

---

### 4.3 OptimalIntervalFinder

**文件位置**: [ultimate_forecast_6.py#L304-L378](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6/ultimate_forecast_6.py#L304-L378)

**功能**: 在13-26周范围内自动寻找最优训练区间

**关键参数**:

```python
MIN_INTERVAL = 13  # 最小区间
MAX_INTERVAL = 26  # 最大区间
TEST_SIZE = 5      # 测试集大小
```

**核心方法**:

| 方法 | 返回值 | 说明 |
|------|--------|------|
| `_find_optimal_interval()` | void | 遍历所有区间，计算MASE |
| `_evaluate_interval()` | `float` | 评估单个区间，返回MASE |
| `get_optimal_data()` | `(array, int)` | 返回最优区间数据和长度 |

**评估逻辑**: 使用移动平均预测，计算MASE值，选择最低MASE对应的区间

---

### 4.4 AdaptiveDataAnalyzer

**文件位置**: [ultimate_forecast_6.py#L380-L458](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6/ultimate_forecast_6.py#L380-L458)

**功能**: 综合多层次分析，解决模式漂移问题

**分析维度**:

| 维度 | 说明 |
|------|------|
| `full_analyzer` | 全历史数据分析 |
| `optimal_analyzer` | 最优区间数据分析 |
| `recent_analyzer` | 近期数据（后半段）分析 |
| `post_change_analyzer` | 变化点后数据分析 |

**核心方法**:

| 方法 | 功能 |
|------|------|
| `_resolve_pattern()` | 综合判断最终采用模式 |
| `_compute_drift_info()` | 计算漂移相关信息 |

---

### 4.5 AdaptiveModelSelector

**文件位置**: [ultimate_forecast_6.py#L1013-L1246](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6/ultimate_forecast_6.py#L1013-L1246)

**功能**: 根据数据模式匹配并测试候选方法，选择最优方法

**核心方法**:

| 方法 | 返回值 | 说明 |
|------|--------|------|
| `select_best_method()` | `(str, dict, dict)` | 返回方法名、结果详情、所有方法结果 |
| `_get_candidate_methods()` | `dict` | 获取候选方法字典 |
| `_calculate_metrics()` | `(float, float)` | 计算MASE和误差 |

**方法选择策略** (`_get_candidate_methods`):

```
每种模式的方法池 = 核心方法 + 扩展方法 + 通用方法

核心方法: 该模式最擅长的方法（3-5种）
扩展方法: 从其他模式引入可能有帮助的方法（2-3种）
通用方法: 所有模式都可测试的方法（4种）
```

**各模式候选方法**:

| 模式 | 核心方法 | 扩展方法 |
|------|---------|----------|
| seasonal | holt_winters, optimized_hw, seasonal_naive, optimized_des, theta | optimized_ses, damped_trend, median_5 |
| trending | optimized_des, damped_trend, naive_drift, holt_winters, optimized_hw | theta, optimized_ses, seasonal_naive |
| sparse | interval_based, median_5, croston, adida, sba | tsb_opt, winsorized |
| lumpy | sba, tsb_opt, croston, adida, interval_based | winsorized, median_5, theta |
| intermittent | sba, tsb_opt, croston, adida, interval_based, median_5 | optimized_ses, winsorized, theta |
| erratic | winsorized, median_5, adida, interval_based | sba, tsb_opt, croston, theta, optimized_ses |
| stable | optimized_ses, ma_3, ma_5, ma_7, theta, interval_based | weighted_ma_5, damped_trend, optimized_des, holt_winters, optimized_hw, seasonal_naive |

**通用方法**（所有模式都测试）:

```python
universal_methods = {
    'ma_3': moving_average(window=3),
    'ma_5': moving_average(window=5),
    'weighted_ma_5': weighted_moving_average(window=5),
    'naive_drift': naive_with_drift(),
}
```

---

### 4.6 AdaptiveForecaster

**文件位置**: [ultimate_forecast_6.py#L1248-L1745](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6/ultimate_forecast_6.py#L1248-L1745)

**功能**: 主流程控制，批量处理，结果汇总输出

**核心方法**:

| 方法 | 功能 |
|------|------|
| `run_analysis()` | 执行完整预测流程 |
| `_generate_summary()` | 生成汇总统计 |
| `_analyze_drift()` | 分析概念漂移 |
| `print_summary()` | 打印汇总结果 |
| `save_results()` | 保存预测结果 |
| `save_comparison_report()` | 保存基准对比报告 |
| `save_drift_report()` | 保存漂移分析报告 |
| `save_v5_v6_comparison()` | 保存V5-V6对比报告 |

---

## 5. 方法库详解

### 5.1 方法库总览

**V6扩展方法库包含17种预测方法**

#### V5原有方法（9种）

| 方法名 | 类内别名 | 适用模式 | 原理 |
|--------|---------|----------|------|
| 移动平均 | `moving_average` | stable/通用 | 简单窗口平均 |
| 优化单指数平滑 | `optimized_ses` | stable | L-BFGS-B优化alpha |
| 优化双指数平滑 | `optimized_des` | trending | 趋势平滑+参数优化 |
| Holt-Winters | `holt_winters` | seasonal | 三参数季节预测 |
| 季节朴素 | `seasonal_naive` | seasonal | 去年同期复制 |
| SBA | `sba` | intermittent/lumpy | Syntetos-Boylan近似 |
| TSB优化 | `tsb_opt` | intermittent/lumpy | Teunter-Syntetos-Babai |
| 中位数预测 | `median_forecast` | sparse/intermittent | 中位数×horizon |
| 区间预测 | `interval_based_forecast` | sparse/intermittent | 需求间隔建模 |

#### V6新增方法（8种）

| 方法名 | 类内别名 | 适用模式 | 原理 | 解决的问题 |
|--------|---------|----------|------|-----------|
| Croston | `croston` | intermittent/sparse | 分离需求量和间隔分别平滑 | 间歇需求预测不充分 |
| ADIDA | `adida` | intermittent/lumpy/sparse | 聚合-分解减少零值干扰 | 零值干扰严重 |
| 优化Holt-Winters | `optimized_holt_winters` | seasonal | 自动优化α/β/γ参数 | V5参数固定未优化 |
| 阻尼趋势 | `damped_trend` | trending | 阻尼系数抑制过度外推 | 趋势预测过度外推 |
| Theta方法 | `theta_method` | stable/seasonal | M3竞赛冠军分解预测 | 缺少高精度通用方法 |
| 加权移动平均 | `weighted_moving_average` | stable/通用 | 近期权重线性递增 | 近期数据重要性 |
| 缩尾均值 | `winsorized_mean` | erratic/lumpy | 截断极端值后均值 | 波动数据极端值干扰 |
| 漂移朴素 | `naive_with_drift` | trending/通用 | 历史均值斜率外推 | 缺少简单有效方法 |

---

### 5.2 核心算法详解

#### 5.2.1 Croston方法

**文件位置**: [ultimate_forecast_6.py#L720-L754](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6/ultimate_forecast_6.py#L720-L754)

```python
@staticmethod
def croston(series, horizon=5, alpha=0.1):
    # 分离非零需求和需求间隔
    non_zero_values = series[non_zero_indices]
    intervals = np.diff(non_zero_indices)
    
    # 分别对需求量和间隔进行指数平滑
    z = alpha * non_zero_values[i] + (1-alpha) * z
    p = alpha * intervals[i] + (1-alpha) * p
    
    # 预测 = (平滑需求量) / (平滑间隔) × horizon
    forecast_per_period = z / p
    return max(0, forecast_per_period * horizon)
```

**优势**: 专门处理间歇需求，避免零值干扰

#### 5.2.2 ADIDA方法

**文件位置**: [ultimate_forecast_6.py#L756-L794](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6/ultimate_forecast_6.py#L756-L794)

```python
@staticmethod
def adida(series, horizon=5):
    # 计算平均需求间隔
    avg_interval = n / non_zero_count
    
    # 聚合到非重叠桶
    agg_level = ceil(avg_interval)
    agg_series = [sum(series[i*agg_level:(i+1)*agg_level]) for i in range(n_agg)]
    
    # 在聚合级别预测
    agg_forecast = mean(agg_series)
    
    # 分解回原始级别
    per_period_forecast = agg_forecast / agg_level
    return max(0, per_period_forecast * horizon)
```

**优势**: 聚合减少零值，预测更稳定

#### 5.2.3 Theta方法

**文件位置**: [ultimate_forecast_6.py#L916-L949](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6/ultimate_forecast_6.py#L916-L949)

```python
@staticmethod
def theta_method(series, horizon=5, theta=2.0):
    # 线性回归获取趋势
    slope, intercept = linregress(range(n), series)
    
    # 构建theta线
    theta_line = (1-theta) * (intercept + slope * i) + theta * series[i]
    
    # 预测 = theta线均值 + 趋势修正
    forecast = mean(theta_line[-5:]) * horizon + (1-theta) * trend_component
    return max(0, forecast)
```

**背景**: M3预测竞赛冠军，简单但高效

#### 5.2.4 Damped Trend方法

**文件位置**: [ultimate_forecast_6.py#L860-L914](file:///c:/Users/Administrator/Desktop/分类预测/forecast_V6/ultimate_forecast_6.py#L860-L914)

```python
@staticmethod
def damped_trend(series, horizon=5):
    # 优化参数: alpha, beta, phi (0.8-1.0)
    # 预测公式: level + phi*trend + phi²*trend + ...
    # 阻尼因子phi抑制趋势过度外推
    
    phi_sum = sum(phi**h for h in range(1, horizon+1))
    forecast = level + phi_sum * trend
    return max(0, forecast)
```

**优势**: 防止趋势在长期预测中过度外推

---

## 6. 依赖关系

### 6.1 Python依赖

```
pandas          # 数据处理
numpy           # 数值计算
scipy           # 统计分析（stats, optimize）
```

### 6.2 内部依赖关系

```
AdaptiveForecaster
    ├── AdaptiveDataAnalyzer
    │       ├── DataAnalyzer (×3实例)
    │       ├── OptimalIntervalFinder
    │       └── ChangePointDetector
    │
    └── AdaptiveModelSelector
            ├── AdaptiveDataAnalyzer
            └── UltimateForecastMethods (静态方法)
```

### 6.3 数据流

```
输入CSV → AdaptiveForecaster.run_analysis()
    ↓
    遍历每个物料
    ↓
    AdaptiveDataAnalyzer (多层次分析)
    ↓
    AdaptiveModelSelector.select_best_method()
    ↓
    遍历候选方法并评估MASE
    ↓
    选择最优方法
    ↓
    保存结果CSV
```

---

## 7. 项目运行方式

### 7.1 环境要求

```bash
# Python版本: 3.7+
# 依赖安装
pip install pandas numpy scipy
```

### 7.2 运行命令

```bash
# 在项目目录下执行
python ultimate_forecast_6.py
```

### 7.3 配置文件

在 `main()` 函数中可配置:

```python
def main():
    data_path = 'ready_data.csv'                    # 输入数据路径
    v5_results_path = 'ultimate_prediction_results_v5.csv'  # V5结果对比
    test_periods = 5                                 # 测试集周期数
```

### 7.4 运行流程

```
1. 加载数据
   ↓
2. 打印数据概览（物料数、历史周期等）
   ↓
3. 逐物料分析:
   - 数据模式识别（自适应分析）
   - 最优区间寻找（13-26周）
   - 候选方法测试（MASE评估）
   - 最优方法选择
   ↓
4. 打印汇总结果
   ↓
5. 生成输出文件
```

### 7.5 关键参数配置

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `test_periods` | 5 | 测试集周期数 |
| `MIN_INTERVAL` | 13 | 最优区间最小值 |
| `MAX_INTERVAL` | 26 | 最优区间最大值 |

---

## 8. 数据格式说明

### 8.1 输入数据格式 (ready_data.csv)

```csv
通用码,周1,周2,周3,...,周56
CF3300320001,10,0,15,...,20
CJ1010003287,0,0,5,...,0
```

**要求**:

- 第一列: 物料编码（通用码）
- 第二列起: 历史需求数据（每列代表一个周期）
- 数值: 需求数量（可为0）

### 8.2 数据规模示例

| 指标 | 示例值 |
|------|--------|
| 物料数量 | 1,239 |
| 历史周期数 | 56周 |
| 训练集 | 51周（自动寻优） |
| 测试集 | 5周 |

---

## 9. 输出文件说明

### 9.1 文件清单

| 文件名 | 内容 |
|--------|------|
| `ultimate_prediction_results_v6.csv` | V6完整预测结果 |
| `comparison_report_v6.csv` | V6与基准方法对比 |
| `drift_analysis_report_v6.csv` | 概念漂移分析报告 |
| `v5_v6_comparison.csv` | V5-V6逐物料对比 |

### 9.2 预测结果字段

**ultimate_prediction_results_v6.csv**

| 字段 | 类型 | 说明 |
|------|------|------|
| 通用码 | string | 物料编码 |
| 数据模式(自适应) | string | 最终采用的数据模式 |
| 最优区间(周) | int | 自动寻优的时间区间长度 |
| 最优方法 | string | 被选中的预测方法 |
| 是否V6新增方法 | string | 是/否 |
| 预测总量 | float | 5期预测总需求 |
| 实际总量 | float | 5期实际总需求 |
| MASE | float | 平均缩放绝对误差 |
| 绝对总量误差 | float | 预测与实际总量差值 |

### 9.3 对比报告字段

**comparison_report_v6.csv**

| 字段 | 类型 | 说明 |
|------|------|------|
| 通用码 | string | 物料编码 |
| 数据模式 | string | 数据模式 |
| 最优方法 | string | V6选中的方法 |
| 是否V6新增方法 | string | 是/否 |
| 移动平均MASE | float | 基准方法MASE |
| 智能方法MASE | float | V6方法MASE |
| MASE提升(%) | float | 性能提升百分比 |

### 9.4 漂移分析字段

**drift_analysis_report_v6.csv**

| 字段 | 类型 | 说明 |
|------|------|------|
| 通用码 | string | 物料编码 |
| 全历史模式 | string | 完整数据分析的模式 |
| 最优区间模式 | string | 最优区间的模式 |
| 模式漂移 | string | 是/否 |
| 最优区间长度 | int | 自动寻优的区间 |
| 变化点位置 | int | 检测到的变化点索引 |

---

## 附录

### A. 模式类型定义

| 模式 | 零值比例 | 变异系数 | 特点 |
|------|----------|----------|------|
| all_zero | 100% | - | 全零数据 |
| seasonal | - | - | 存在季节性周期 |
| trending | - | - | 存在显著上升/下降趋势 |
| sparse | ≥80% | - | 高度稀疏 |
| lumpy | ≥25% | ≥70% | 高间歇+高波动 |
| intermittent | ≥25% | <70% | 高间歇+低波动 |
| erratic | <25% | ≥70% | 低间歇+高波动 |
| stable | <25% | <70% | 低间歇+低波动 |

### B. MASE计算公式

```
MASE = MAE / (mean(|diff(train)|))

其中:
MAE = |forecast_total/horizon - actual_total/horizon|
diff(train) = train[i+1] - train[i]
```

### C. V6性能提升总结

| 指标 | V5 | V6 | 改善 |
|------|----|----|------|
| 平均MASE | 0.3047 | 0.1718 | ↓43.62% |
| 平均总量误差 | 36.95 | 19.60 | ↓46.94% |
| 中位数MASE | 0.1323 | 0.0383 | ↓71.05% |

---

**文档版本**: v1.0  
**生成日期**: 2026-05-23  
**适用版本**: forecast_V6
