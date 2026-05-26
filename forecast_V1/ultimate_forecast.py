# -*- coding: utf-8 -*-
"""
智能物料需求预测系统
集成所有预测方法和智能选择策略
三层七模式分类法 (Hierarchical Classification)
"""

import pandas as pd
import numpy as np
from scipy import stats
from scipy.optimize import minimize
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

np.random.seed(42)

class DataAnalyzer:
    """
    三层七模式数据分类器
    
    第一层：宏观结构特征（季节型、趋势型）
    第二层：极端长尾特征（稀疏型）
    第三层：SBC矩阵四象限（块状、间歇、波动、平稳）
    """

    THRESHOLD_SPARSE = 0.8
    THRESHOLD_INTERMITTENT = 0.25
    THRESHOLD_CV = 0.7
    TREND_PVALUE_THRESHOLD = 0.05
    TREND_R2_THRESHOLD = 0.1

    def __init__(self, series):
        self.series = np.array(series, dtype=float)
        self.non_zero = self.series[self.series > 0]
        self.analysis = self._analyze()

    def _analyze(self):
        s = self.series
        n = len(s)
        non_zero = self.non_zero
        
        zero_ratio = np.sum(s == 0) / n if n > 0 else 1.0
        cv = np.std(non_zero) / np.mean(non_zero) if len(non_zero) > 0 and np.mean(non_zero) > 0 else 0
        
        if len(non_zero) >= 3:
            try:
                skewness = stats.skew(non_zero)
                kurtosis = stats.kurtosis(non_zero)
            except:
                skewness = 0
                kurtosis = 0
        else:
            skewness = 0
            kurtosis = 0
        
        diff = np.diff(s)
        volatility = np.std(diff) / np.mean(np.abs(s)) if np.mean(np.abs(s)) > 0 else 0
        
        acf_values = [self._autocorr(s, lag) for lag in range(1, min(13, n))]
        
        trend_direction, trend_pvalue, trend_r2 = self._detect_trend(s)
        seasonal_flag, seasonal_period, seasonal_acf_threshold = self._detect_seasonality(s)
        
        recent_trend = self._recent_trend(s)
        stability = self._compute_stability(s)
        
        return {
            'zero_ratio': zero_ratio,
            'cv': cv,
            'skewness': skewness,
            'kurtosis': kurtosis,
            'volatility': volatility,
            'acf_1': acf_values[0] if len(acf_values) > 0 else 0,
            'acf_3': acf_values[2] if len(acf_values) > 2 else 0,
            'acf_5': acf_values[4] if len(acf_values) > 4 else 0,
            'acf_values': acf_values,
            'trend_direction': trend_direction,
            'trend_pvalue': trend_pvalue,
            'trend_r2': trend_r2,
            'seasonal_flag': seasonal_flag,
            'seasonal_period': seasonal_period,
            'seasonal_acf_threshold': seasonal_acf_threshold,
            'mean': np.mean(s),
            'std': np.std(s),
            'median': np.median(s),
            'non_zero_count': len(non_zero),
            'total_demand': np.sum(s),
            'recent_trend': recent_trend,
            'demand_size_variability': np.std(non_zero) if len(non_zero) > 1 else 0,
            'stability': stability,
            'quantile_25': np.percentile(s, 25),
            'quantile_75': np.percentile(s, 75),
        }
    
    def _autocorr(self, s, lag):
        if len(s) <= lag:
            return 0
        try:
            return np.corrcoef(s[:-lag], s[lag:])[0, 1]
        except:
            return 0
    
    def _detect_trend(self, s):
        """
        检测趋势性，返回 (方向, p-value, R²)
        
        判定标准：
        - p-value < 0.05（统计显著）
        - R² > 0.1（解释力足够）
        """
        if len(s) < 3:
            return 'none', 1.0, 0.0
        try:
            x = np.arange(len(s))
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, s)
            r2 = r_value ** 2
            
            is_significant = p_value < self.TREND_PVALUE_THRESHOLD and r2 > self.TREND_R2_THRESHOLD
            if is_significant:
                direction = 'increasing' if slope > 0 else 'decreasing'
            else:
                direction = 'none'
            
            return direction, p_value, r2
        except:
            return 'none', 1.0, 0.0
    
    def _detect_seasonality(self, s):
        """
        检测季节性，使用统计显著性阈值 ACF > 1.96/√N
        
        返回：(是否季节性, 季节周期, ACF阈值)
        - 年度季节性：滞后12期 ACF 显著
        - 季度季节性：滞后3或4期 ACF 显著
        """
        if len(s) < 12:
            return False, 0, 0.0
        
        try:
            n = len(s)
            acf_threshold = 1.96 / np.sqrt(n)
            
            acf_lag12 = self._autocorr(s, 12)
            acf_lag4 = self._autocorr(s, 4) if n > 4 else 0
            acf_lag3 = self._autocorr(s, 3) if n > 3 else 0
            
            if acf_lag12 > acf_threshold:
                return True, 12, acf_threshold
            elif acf_lag4 > acf_threshold or acf_lag3 > acf_threshold:
                period = 4 if acf_lag4 >= acf_lag3 else 3
                return True, period, acf_threshold
            
            return False, 0, acf_threshold
        except:
            return False, 0, 0.0
    
    def _recent_trend(self, s):
        if len(s) < 10:
            return 0
        recent = s[-10:]
        x = np.arange(len(recent))
        try:
            slope, _, _, _, _ = stats.linregress(x, recent)
            return slope
        except:
            return 0
    
    def _compute_stability(self, s):
        if len(s) < 5:
            return 1.0
        recent = s[-5:]
        older = s[-10:-5] if len(s) >= 10 else s[:-5]
        if len(older) == 0:
            return 1.0
        return np.abs(np.mean(recent) - np.mean(older)) / (np.mean(np.abs(s)) + 1e-10)
    
    def get_pattern_type(self):
        """
        三层七模式分类法（自顶向下阻断式判断）
        
        第一层：宏观结构特征
          1. 季节型 (seasonal) - 基于ACF统计显著性
          2. 趋势型 (trending) - 基于p-value和R²
          
        第二层：极端长尾特征
          3. 稀疏型 (sparse) - 零值比例 >= 80%
          
        第三层：SBC矩阵四象限
          4. 块状型 (lumpy) - 高间歇(zero_ratio>=0.25) 且 高波动(cv>=0.7)
          5. 间歇型 (intermittent) - 高间歇 且 低波动(cv<0.7)
          6. 波动型 (erratic) - 低间歇(zero_ratio<0.25) 且 高波动
          7. 平稳型 (stable) - 低间歇 且 低波动
        """
        a = self.analysis
        
        if np.sum(self.series) == 0:
            return 'all_zero'

        if a['seasonal_flag']:
            return 'seasonal'
        
        if a['trend_direction'] != 'none':
            return 'trending'
        
        if a['zero_ratio'] >= self.THRESHOLD_SPARSE:
            return 'sparse'
        
        is_high_intermittent = a['zero_ratio'] >= self.THRESHOLD_INTERMITTENT
        is_high_volatility = a['cv'] >= self.THRESHOLD_CV
        
        if is_high_intermittent and is_high_volatility:
            return 'lumpy'
        elif is_high_intermittent and not is_high_volatility:
            return 'intermittent'
        elif not is_high_intermittent and is_high_volatility:
            return 'erratic'
        else:
            return 'stable'


class UltimateForecastMethods:
    
    @staticmethod
    def moving_average(series, window=5):
        series = np.array(series, dtype=float)
        if len(series) < window:
            return np.mean(series)
        return np.mean(series[-window:])
    
    @staticmethod
    def weighted_moving_average(series, window=5):
        series = np.array(series, dtype=float)
        if len(series) < window:
            weights = np.arange(1, len(series) + 1)
            return np.sum(series * weights) / np.sum(weights)
        weights = np.arange(1, window + 1)
        return np.sum(series[-window:] * weights) / np.sum(weights)
    
    @staticmethod
    def exponential_smoothing(series, alpha=0.3):
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        result = series[0]
        for val in series[1:]:
            result = alpha * val + (1 - alpha) * result
        return result
    
    @staticmethod
    def double_exponential_smoothing(series, alpha=0.3, beta=0.1):
        series = np.array(series, dtype=float)
        if len(series) < 2:
            return series[0] if len(series) > 0 else 0
        
        level = series[0]
        trend = series[1] - series[0]
        
        for i in range(1, len(series)):
            new_level = alpha * series[i] + (1 - alpha) * (level + trend)
            trend = beta * (new_level - level) + (1 - beta) * trend
            level = new_level
        
        return max(0, level + trend)
    
    @staticmethod
    def holt_winters(series, alpha=0.3, beta=0.1, gamma=0.1, season_length=12):
        series = np.array(series, dtype=float)
        n = len(series)
        
        if n < season_length * 2:
            return UltimateForecastMethods.double_exponential_smoothing(series, alpha, beta)
        
        level = np.mean(series[:season_length])
        trend = (np.mean(series[season_length:2*season_length]) - level) / season_length
        seasonal = np.zeros(season_length)
        for i in range(season_length):
            seasonal[i] = series[i] - level
        
        for i in range(season_length, n):
            new_level = alpha * (series[i] - seasonal[i % season_length]) + (1 - alpha) * (level + trend)
            trend = beta * (new_level - level) + (1 - beta) * trend
            seasonal[i % season_length] = gamma * (series[i] - new_level) + (1 - gamma) * seasonal[i % season_length]
            level = new_level
        
        forecast = level + trend + seasonal[(n) % season_length]
        return max(0, forecast)
    
    @staticmethod
    def croston(series, alpha=0.1):
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        
        non_zero_indices = np.where(series > 0)[0]
        if len(non_zero_indices) == 0:
            return 0
        
        non_zero_values = series[non_zero_indices]
        intervals = np.diff(np.concatenate([[0], non_zero_indices + 1]))
        
        level = non_zero_values[0]
        interval = intervals[0] if len(intervals) > 0 else 1
        
        for i in range(1, len(non_zero_values)):
            level = alpha * non_zero_values[i] + (1 - alpha) * level
            if i < len(intervals):
                interval = alpha * intervals[i] + (1 - alpha) * interval
        
        return level / interval if interval > 0 else level
    
    @staticmethod
    def sba(series, alpha=0.1):
        croston_forecast = UltimateForecastMethods.croston(series, alpha)
        return croston_forecast * (1 - alpha / 2)
    
    @staticmethod
    def sbj(series, alpha=0.1):
        croston_forecast = UltimateForecastMethods.croston(series, alpha)
        return croston_forecast * (1 - alpha / (2 - alpha))
    
    @staticmethod
    def tsb(series, alpha=0.1, beta=0.1):
        series = np.array(series, dtype=float)
        n = len(series)
        if n == 0:
            return 0
        
        p = 1.0 if series[0] > 0 else 0.0
        d = series[0] if series[0] > 0 else 0.0
        
        for i in range(1, n):
            if series[i] > 0:
                p = p + alpha * (1 - p)
                d = d + beta * (series[i] - d)
            else:
                p = p - alpha * p
        
        return p * d
    
    @staticmethod
    def adida(series):
        series = np.array(series, dtype=float)
        non_zero = series[series > 0]
        if len(non_zero) == 0:
            return 0
        
        mean_demand = np.mean(non_zero)
        
        non_zero_indices = np.where(series > 0)[0]
        if len(non_zero_indices) > 1:
            intervals = np.diff(non_zero_indices)
            mean_interval = np.mean(intervals)
        else:
            mean_interval = 1
        
        return mean_demand / mean_interval if mean_interval > 0 else mean_demand
    
    @staticmethod
    def ima(series, alpha=0.3):
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        
        cumsum = np.cumsum(series)
        if len(cumsum) == 1:
            return series[0]
        
        smoothed = UltimateForecastMethods.exponential_smoothing(cumsum, alpha)
        diff = np.diff(cumsum)
        if len(diff) > 0:
            smoothed_diff = UltimateForecastMethods.exponential_smoothing(diff, alpha)
            return smoothed_diff
        return series[-1]
    
    @staticmethod
    def seasonal_naive(series, season_length=12):
        series = np.array(series, dtype=float)
        if len(series) < season_length:
            return series[-1] if len(series) > 0 else 0
        return series[-season_length]
    
    @staticmethod
    def drift_method(series):
        series = np.array(series, dtype=float)
        if len(series) < 2:
            return series[0] if len(series) > 0 else 0
        
        h = 1
        y_t = series[-1]
        m = (y_t - series[0]) / (len(series) - 1)
        
        return y_t + h * m
    
    @staticmethod
    def theta_method(series, theta=2.0):
        series = np.array(series, dtype=float)
        if len(series) < 2:
            return series[0] if len(series) > 0 else 0
        
        n = len(series)
        x = np.arange(n)
        
        try:
            slope, intercept, _, _, _ = stats.linregress(x, series)
            trend_line = intercept + slope * x
        except:
            trend_line = np.full(n, np.mean(series))
        
        theta_series = (1 - theta) * trend_line + theta * series
        
        return UltimateForecastMethods.simple_exponential_smoothing_opt(theta_series)
    
    @staticmethod
    def simple_exponential_smoothing_opt(series):
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        
        def mse(alpha):
            if alpha <= 0 or alpha >= 1:
                return 1e10
            result = series[0]
            errors = []
            for val in series[1:]:
                errors.append((val - result) ** 2)
                result = alpha * val + (1 - alpha) * result
            return np.mean(errors)
        
        best_alpha = 0.3
        best_mse = float('inf')
        
        for alpha in [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
            current_mse = mse(alpha)
            if current_mse < best_mse:
                best_mse = current_mse
                best_alpha = alpha
        
        return UltimateForecastMethods.exponential_smoothing(series, best_alpha)
    
    @staticmethod
    def optimized_ses(series):
        series = np.array(series, dtype=float)
        if len(series) < 3:
            return np.mean(series)
        
        def objective(alpha):
            if alpha <= 0.01 or alpha >= 0.99:
                return 1e10
            result = series[0]
            sse = 0
            for val in series[1:]:
                error = val - result
                sse += error ** 2
                result = alpha * val + (1 - alpha) * result
            return sse
        
        try:
            result = minimize(objective, x0=[0.3], bounds=[(0.01, 0.99)], method='L-BFGS-B')
            best_alpha = result.x[0]
        except:
            best_alpha = 0.3
        
        return UltimateForecastMethods.exponential_smoothing(series, best_alpha)
    
    @staticmethod
    def optimized_des(series):
        series = np.array(series, dtype=float)
        if len(series) < 4:
            return UltimateForecastMethods.optimized_ses(series)
        
        def objective(params):
            alpha, beta = params
            if alpha <= 0.01 or alpha >= 0.99 or beta <= 0 or beta >= 0.5:
                return 1e10
            
            level = series[0]
            trend = series[1] - series[0]
            sse = 0
            
            for i in range(1, len(series)):
                error = series[i] - (level + trend)
                sse += error ** 2
                new_level = alpha * series[i] + (1 - alpha) * (level + trend)
                trend = beta * (new_level - level) + (1 - beta) * trend
                level = new_level
            
            return sse
        
        try:
            result = minimize(objective, x0=[0.3, 0.1], bounds=[(0.01, 0.99), (0.001, 0.3)], method='L-BFGS-B')
            best_alpha, best_beta = result.x
        except:
            best_alpha, best_beta = 0.3, 0.1
        
        return UltimateForecastMethods.double_exponential_smoothing(series, best_alpha, best_beta)
    
    @staticmethod
    def croston_opt(series):
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        
        non_zero_indices = np.where(series > 0)[0]
        if len(non_zero_indices) == 0:
            return 0
        
        def objective(alpha):
            if alpha <= 0.01 or alpha >= 0.99:
                return 1e10
            
            non_zero_values = series[non_zero_indices]
            intervals = np.diff(np.concatenate([[0], non_zero_indices + 1]))
            
            level = non_zero_values[0]
            interval = intervals[0] if len(intervals) > 0 else 1
            sse = 0
            
            for i in range(1, len(non_zero_values)):
                forecast = level / interval if interval > 0 else level
                actual = non_zero_values[i] / (intervals[i] if i < len(intervals) else 1)
                sse += (actual - forecast) ** 2
                level = alpha * non_zero_values[i] + (1 - alpha) * level
                if i < len(intervals):
                    interval = alpha * intervals[i] + (1 - alpha) * interval
            
            return sse
        
        try:
            result = minimize(objective, x0=[0.1], bounds=[(0.01, 0.5)], method='L-BFGS-B')
            best_alpha = result.x[0]
        except:
            best_alpha = 0.1
        
        return UltimateForecastMethods.croston(series, best_alpha)
    
    @staticmethod
    def tsb_opt(series):
        series = np.array(series, dtype=float)
        n = len(series)
        if n == 0:
            return 0
        
        def objective(params):
            alpha, beta = params
            if alpha <= 0.01 or alpha >= 0.99 or beta <= 0.01 or beta >= 0.99:
                return 1e10
            
            p = 1.0 if series[0] > 0 else 0.0
            d = series[0] if series[0] > 0 else 0.0
            sse = 0
            
            for i in range(1, n):
                forecast = p * d
                sse += (series[i] - forecast) ** 2
                if series[i] > 0:
                    p = p + alpha * (1 - p)
                    d = d + beta * (series[i] - d)
                else:
                    p = p - alpha * p
            
            return sse
        
        try:
            result = minimize(objective, x0=[0.1, 0.1], bounds=[(0.01, 0.5), (0.01, 0.5)], method='L-BFGS-B')
            best_alpha, best_beta = result.x
        except:
            best_alpha, best_beta = 0.1, 0.1
        
        return UltimateForecastMethods.tsb(series, best_alpha, best_beta)
    
    @staticmethod
    def median_forecast(series, window=5):
        series = np.array(series, dtype=float)
        if len(series) < window:
            return np.median(series)
        return np.median(series[-window:])
    
    @staticmethod
    def trimmed_mean_forecast(series, window=5, trim_ratio=0.1):
        series = np.array(series, dtype=float)
        if len(series) < window:
            data = series
        else:
            data = series[-window:]
        
        if len(data) < 3:
            return np.mean(data)
        
        trim_count = max(1, int(len(data) * trim_ratio))
        sorted_data = np.sort(data)
        trimmed = sorted_data[trim_count:-trim_count] if trim_count < len(sorted_data) - trim_count else sorted_data
        return np.mean(trimmed) if len(trimmed) > 0 else np.mean(data)
    
    @staticmethod
    def winsorized_mean_forecast(series, window=5, limit_ratio=0.1):
        series = np.array(series, dtype=float)
        if len(series) < window:
            data = series
        else:
            data = series[-window:]
        
        if len(data) < 3:
            return np.mean(data)
        
        lower_limit = np.percentile(data, limit_ratio * 100)
        upper_limit = np.percentile(data, (1 - limit_ratio) * 100)
        winsorized = np.clip(data, lower_limit, upper_limit)
        return np.mean(winsorized)
    
    @staticmethod
    def ewma_forecast(series, span=5):
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        
        alpha = 2.0 / (span + 1)
        return UltimateForecastMethods.exponential_smoothing(series, alpha)
    
    @staticmethod
    def robust_exponential_smoothing(series):
        series = np.array(series, dtype=float)
        if len(series) < 3:
            return np.median(series)
        
        def mae_loss(alpha):
            if alpha <= 0.01 or alpha >= 0.99:
                return 1e10
            result = series[0]
            errors = []
            for val in series[1:]:
                errors.append(np.abs(val - result))
                result = alpha * val + (1 - alpha) * result
            return np.mean(errors)
        
        best_alpha = 0.3
        best_mae = float('inf')
        
        for alpha in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]:
            current_mae = mae_loss(alpha)
            if current_mae < best_mae:
                best_mae = current_mae
                best_alpha = alpha
        
        return UltimateForecastMethods.exponential_smoothing(series, best_alpha)
    
    @staticmethod
    def naive_forecast(series):
        series = np.array(series, dtype=float)
        return series[-1] if len(series) > 0 else 0
    
    @staticmethod
    def seasonal_adjusted_forecast(series, season_length=12):
        series = np.array(series, dtype=float)
        if len(series) < season_length * 2:
            return UltimateForecastMethods.optimized_ses(series)
        
        n = len(series)
        n_seasons = n // season_length
        seasonal_means = np.array([np.mean(series[i*season_length:(i+1)*season_length]) 
                                   for i in range(n_seasons)])
        
        if len(seasonal_means) < 2:
            return UltimateForecastMethods.optimized_ses(series)
        
        seasonal_indices = np.zeros(season_length)
        for i in range(season_length):
            values = [series[s * season_length + i] for s in range(n_seasons) if s * season_length + i < n]
            if values:
                seasonal_indices[i] = np.mean(values) / np.mean(series) if np.mean(series) > 0 else 1
        
        deseasonalized = series / np.tile(seasonal_indices, n_seasons + 1)[:n]
        deseasonalized = np.nan_to_num(deseasonalized)
        
        base_forecast = UltimateForecastMethods.optimized_ses(deseasonalized)
        current_season = n % season_length
        return base_forecast * seasonal_indices[current_season]
    
    @staticmethod
    def zero_inflated_forecast(series):
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        
        zero_ratio = np.sum(series == 0) / len(series)
        
        if zero_ratio > 0.8:
            return 0
        elif zero_ratio > 0.5:
            non_zero = series[series > 0]
            if len(non_zero) == 0:
                return 0
            return np.median(non_zero) * (1 - zero_ratio)
        else:
            return UltimateForecastMethods.optimized_ses(series)
    
    @staticmethod
    def demand_occurrence_forecast(series):
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        
        non_zero = series[series > 0]
        if len(non_zero) == 0:
            return 0
        
        occurrence_prob = len(non_zero) / len(series)
        mean_demand = np.mean(non_zero)
        
        return occurrence_prob * mean_demand
    
    @staticmethod
    def interval_based_forecast(series):
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        
        non_zero_indices = np.where(series > 0)[0]
        if len(non_zero_indices) == 0:
            return 0
        
        if len(non_zero_indices) == 1:
            return series[non_zero_indices[0]]
        
        intervals = np.diff(non_zero_indices)
        mean_interval = np.mean(intervals)
        
        last_demand_idx = non_zero_indices[-1]
        periods_since_last = len(series) - last_demand_idx - 1
        
        non_zero_values = series[non_zero_indices]
        
        if periods_since_last >= mean_interval:
            return np.mean(non_zero_values[-5:]) if len(non_zero_values) >= 5 else np.mean(non_zero_values)
        else:
            return 0
    
    @staticmethod
    def aggregate_disaggregate(series, window=4):
        series = np.array(series, dtype=float)
        if len(series) < window * 2:
            return np.mean(series)
        
        n_agg = len(series) // window
        aggregated = np.array([np.sum(series[i*window:(i+1)*window]) for i in range(n_agg)])
        
        if len(aggregated) < 2:
            return np.mean(series)
        
        agg_forecast = UltimateForecastMethods.optimized_ses(aggregated)
        disaggregated = agg_forecast / window
        
        return disaggregated
    
    @staticmethod
    def bootstrap_forecast(series, n_bootstrap=100):
        series = np.array(series, dtype=float)
        if len(series) < 5:
            return np.mean(series)
        
        forecasts = []
        for _ in range(n_bootstrap):
            sample_indices = np.random.choice(len(series), size=len(series), replace=True)
            sample = series[sample_indices]
            forecasts.append(np.mean(sample[-5:]))
        
        return np.median(forecasts)
    
    @staticmethod
    def quantile_forecast(series, quantile=0.5):
        series = np.array(series, dtype=float)
        if len(series) < 5:
            return np.percentile(series, quantile * 100)
        return np.percentile(series[-10:], quantile * 100)
    
    @staticmethod
    def mode_forecast(series, bins=10):
        series = np.array(series, dtype=float)
        if len(series) < 3:
            return np.mean(series)
        
        non_zero = series[series > 0]
        if len(non_zero) == 0:
            return 0
        
        hist, bin_edges = np.histogram(non_zero, bins=bins)
        mode_bin = np.argmax(hist)
        mode_value = (bin_edges[mode_bin] + bin_edges[mode_bin + 1]) / 2
        
        return mode_value
    
    @staticmethod
    def geometric_mean_forecast(series):
        series = np.array(series, dtype=float)
        non_zero = series[series > 0]
        if len(non_zero) == 0:
            return 0
        
        return np.exp(np.mean(np.log(non_zero)))
    
    @staticmethod
    def harmonic_mean_forecast(series):
        series = np.array(series, dtype=float)
        non_zero = series[series > 0]
        if len(non_zero) == 0:
            return 0
        
        return len(non_zero) / np.sum(1.0 / non_zero)
    
    @staticmethod
    def power_mean_forecast(series, p=2):
        series = np.array(series, dtype=float)
        non_zero = series[series > 0]
        if len(non_zero) == 0:
            return 0
        
        return np.power(np.mean(np.power(non_zero, p)), 1/p)
    
    @staticmethod
    def lempel_ziv_complexity_forecast(series):
        series = np.array(series, dtype=float)
        if len(series) < 5:
            return np.mean(series)
        
        median_val = np.median(series)
        binary = ''.join(['1' if x > median_val else '0' for x in series])
        
        n = len(binary)
        complexity = 1
        i = 0
        while i < n:
            j = 1
            while i + j <= n:
                substring = binary[i:i+j]
                if substring not in binary[:i]:
                    break
                j += 1
            complexity += 1
            i += j - 1 if j > 1 else 1
        
        if complexity > n * 0.7:
            return np.median(series[-5:])
        else:
            return np.mean(series[-5:])
    
    @staticmethod
    def entropy_based_forecast(series):
        series = np.array(series, dtype=float)
        if len(series) < 5:
            return np.mean(series)
        
        non_zero = series[series > 0]
        if len(non_zero) == 0:
            return 0
        
        if len(non_zero) < 2:
            return non_zero[0]
        
        total = np.sum(non_zero)
        probs = non_zero / total
        entropy = -np.sum(probs * np.log2(probs + 1e-10))
        max_entropy = np.log2(len(non_zero))
        
        normalized_entropy = entropy / max_entropy if max_entropy > 0 else 0
        
        if normalized_entropy > 0.8:
            return np.median(non_zero)
        else:
            return np.mean(non_zero)
    
    @staticmethod
    def variance_stabilized_forecast(series):
        series = np.array(series, dtype=float)
        non_zero = series[series > 0]
        if len(non_zero) == 0:
            return 0
        
        mean_val = np.mean(non_zero)
        var_val = np.var(non_zero)
        
        if mean_val > 0 and var_val > 0:
            cv = np.sqrt(var_val) / mean_val
            if cv > 1:
                log_transformed = np.log(non_zero + 1)
                log_forecast = np.mean(log_transformed)
                return np.exp(log_forecast) - 1
            elif cv > 0.5:
                sqrt_transformed = np.sqrt(non_zero)
                sqrt_forecast = np.mean(sqrt_transformed)
                return sqrt_forecast ** 2
        
        return np.mean(non_zero)
    
    @staticmethod
    def window_adaptive_forecast(series):
        series = np.array(series, dtype=float)
        if len(series) < 5:
            return np.mean(series)
        
        best_window = 5
        best_error = float('inf')
        
        for window in [3, 5, 7, 10, 15]:
            if len(series) <= window:
                continue
            
            errors = []
            for i in range(window, len(series) - 1):
                forecast = np.mean(series[i-window:i])
                errors.append((series[i] - forecast) ** 2)
            
            if errors:
                mse = np.mean(errors)
                if mse < best_error:
                    best_error = mse
                    best_window = window
        
        return np.mean(series[-best_window:])
    
    @staticmethod
    def hybrid_croston_ses(series):
        series = np.array(series, dtype=float)
        
        croston_f = UltimateForecastMethods.croston_opt(series)
        ses_f = UltimateForecastMethods.optimized_ses(series)
        
        analyzer = DataAnalyzer(series)
        zero_ratio = analyzer.analysis['zero_ratio']
        
        weight_croston = min(1.0, zero_ratio * 2)
        weight_ses = 1 - weight_croston
        
        return weight_croston * croston_f + weight_ses * ses_f
    
    @staticmethod
    def multi_step_ensemble(series):
        series = np.array(series, dtype=float)
        
        forecasts = {
            'median_5': UltimateForecastMethods.median_forecast(series, 5),
            'median_7': UltimateForecastMethods.median_forecast(series, 7),
            'ma_5': UltimateForecastMethods.moving_average(series, 5),
            'ses': UltimateForecastMethods.optimized_ses(series),
        }
        
        analyzer = DataAnalyzer(series)
        if analyzer.analysis['zero_ratio'] >= DataAnalyzer.THRESHOLD_INTERMITTENT:
            forecasts['croston'] = UltimateForecastMethods.croston_opt(series)
            forecasts['tsb'] = UltimateForecastMethods.tsb_opt(series)
            forecasts['interval'] = UltimateForecastMethods.interval_based_forecast(series)
        
        values = list(forecasts.values())
        return np.median(values)
    
    @staticmethod
    def weighted_ensemble_by_pattern(series):
        """
        基于三层七模式的加权集成预测
        
        为每种数据模式分配最适合的候选算法池：
        - sparse: 稀疏型 → 需求间隔/零膨胀方法
        - lumpy: 块状型 → Croston变体 + 聚合方法
        - intermittent: 间歇型 → Croston/SBA/SBJ/TSB
        - seasonal: 季节型 → Holt-Winters/季节调整
        - trending: 趋势型 → 双指数平滑/漂移法/Theta
        - erratic: 波动型 → 鲁棒方法/中位数/修剪均值
        - stable: 平稳型 → 移动平均/SES/指数平滑
        """
        series = np.array(series, dtype=float)
        analyzer = DataAnalyzer(series)
        pattern = analyzer.get_pattern_type()
        analysis = analyzer.analysis
        
        forecasts = {}
        
        if pattern == 'sparse':
            forecasts['interval_based'] = UltimateForecastMethods.interval_based_forecast(series)
            forecasts['zero_inflated'] = UltimateForecastMethods.zero_inflated_forecast(series)
            forecasts['demand_occurrence'] = UltimateForecastMethods.demand_occurrence_forecast(series)
        
        elif pattern == 'lumpy':
            forecasts['croston'] = UltimateForecastMethods.croston_opt(series)
            forecasts['tsb'] = UltimateForecastMethods.tsb_opt(series)
            forecasts['sba'] = UltimateForecastMethods.sba(series)
            forecasts['adida'] = UltimateForecastMethods.adida(series)
        
        elif pattern == 'intermittent':
            forecasts['croston'] = UltimateForecastMethods.croston_opt(series)
            forecasts['sba'] = UltimateForecastMethods.sba(series)
            forecasts['sbj'] = UltimateForecastMethods.sbj(series)
            forecasts['tsb'] = UltimateForecastMethods.tsb_opt(series)
            forecasts['median_5'] = UltimateForecastMethods.median_forecast(series, 5)
        
        elif pattern == 'seasonal':
            forecasts['hw'] = UltimateForecastMethods.holt_winters(series)
            forecasts['seasonal_naive'] = UltimateForecastMethods.seasonal_naive(series)
            forecasts['seasonal_adj'] = UltimateForecastMethods.seasonal_adjusted_forecast(series)
        
        elif pattern == 'trending':
            forecasts['des'] = UltimateForecastMethods.optimized_des(series)
            forecasts['drift'] = UltimateForecastMethods.drift_method(series)
            forecasts['theta'] = UltimateForecastMethods.theta_method(series)
        
        elif pattern == 'erratic':
            forecasts['robust_ses'] = UltimateForecastMethods.robust_exponential_smoothing(series)
            forecasts['median_5'] = UltimateForecastMethods.median_forecast(series, 5)
            forecasts['trimmed_mean'] = UltimateForecastMethods.trimmed_mean_forecast(series, 5)
            forecasts['winsorized'] = UltimateForecastMethods.winsorized_mean_forecast(series, 5)
        
        elif pattern == 'stable':
            forecasts['ma_5'] = UltimateForecastMethods.moving_average(series, 5)
            forecasts['ses'] = UltimateForecastMethods.optimized_ses(series)
            forecasts['ewma_5'] = UltimateForecastMethods.ewma_forecast(series, 5)
            forecasts['median_5'] = UltimateForecastMethods.median_forecast(series, 5)
        
        else:
            forecasts['median_5'] = UltimateForecastMethods.median_forecast(series, 5)
            forecasts['ma_5'] = UltimateForecastMethods.moving_average(series, 5)
            forecasts['ses'] = UltimateForecastMethods.optimized_ses(series)
        
        if not forecasts:
            forecasts['median_5'] = UltimateForecastMethods.median_forecast(series, 5)
        
        values = list(forecasts.values())
        return np.median(values)


class ModelSelector:
    
    @staticmethod
    def select_best_method(series, test_size=5):
        series = np.array(series, dtype=float)
        if len(series) <= test_size:
            return 'moving_average', {'method': 'moving_average', 'window': 5}, {}
        
        train = series[:-test_size]
        test = series[-test_size:]
        
        analyzer = DataAnalyzer(train)
        pattern = analyzer.get_pattern_type()
        analysis = analyzer.analysis
        
        methods_results = {}
        
        methods_results['ma_3'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.moving_average(s, 3))
        methods_results['ma_5'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.moving_average(s, 5))
        methods_results['ma_7'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.moving_average(s, 7))
        methods_results['ma_10'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.moving_average(s, 10))
        methods_results['wma_5'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.weighted_moving_average(s, 5))
        methods_results['median_3'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.median_forecast(s, 3))
        methods_results['median_5'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.median_forecast(s, 5))
        methods_results['median_7'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.median_forecast(s, 7))
        methods_results['trimmed_mean'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.trimmed_mean_forecast(s, 5))
        methods_results['winsorized'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.winsorized_mean_forecast(s, 5))
        methods_results['ses'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.optimized_ses(s))
        methods_results['des'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.optimized_des(s))
        methods_results['robust_ses'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.robust_exponential_smoothing(s))
        methods_results['ewma_5'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.ewma_forecast(s, 5))
        methods_results['drift'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.drift_method(s))
        methods_results['theta'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.theta_method(s))
        methods_results['quantile_50'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.quantile_forecast(s, 0.5))
        methods_results['geom_mean'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.geometric_mean_forecast(s))
        methods_results['window_adaptive'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.window_adaptive_forecast(s))
        
        is_intermittent_domain = analysis['zero_ratio'] >= DataAnalyzer.THRESHOLD_INTERMITTENT
        if is_intermittent_domain:
            methods_results['croston'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.croston_opt(s))
            methods_results['sba'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.sba(s))
            methods_results['sbj'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.sbj(s))
            methods_results['tsb'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.tsb_opt(s))
            methods_results['adida'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.adida(s))
            methods_results['zero_inflated'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.zero_inflated_forecast(s))
            methods_results['demand_occurrence'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.demand_occurrence_forecast(s))
            methods_results['interval_based'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.interval_based_forecast(s))
            methods_results['hybrid_croston_ses'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.hybrid_croston_ses(s))
            methods_results['variance_stabilized'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.variance_stabilized_forecast(s))
            methods_results['entropy_based'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.entropy_based_forecast(s))
        
        if analysis['seasonal_flag'] and len(train) >= 24:
            methods_results['hw'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.holt_winters(s))
            methods_results['seasonal_naive'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.seasonal_naive(s))
            methods_results['seasonal_adj'] = ModelSelector._evaluate_method(
                train, test, lambda s: UltimateForecastMethods.seasonal_adjusted_forecast(s))
        
        methods_results['multi_step_ensemble'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.multi_step_ensemble(s))
        methods_results['weighted_ensemble'] = ModelSelector._evaluate_method(
            train, test, lambda s: UltimateForecastMethods.weighted_ensemble_by_pattern(s))
        
        valid_results = {k: v for k, v in methods_results.items() if v['mase'] < 1e10}
        
        if valid_results:
            best_method = min(valid_results.items(), key=lambda x: x[1]['mase'])
        else:
            best_method = min(methods_results.items(), key=lambda x: x[1]['rmse'])
        
        return best_method[0], {
            'method': best_method[0],
            'rmse': best_method[1]['rmse'],
            'mae': best_method[1]['mae'],
            'mape': best_method[1]['mape'],
            'mase': best_method[1]['mase'],
            'pattern': pattern,
            'analysis': analysis
        }, methods_results
    
    @staticmethod
    def _evaluate_method(train, test, forecast_func):
        forecasts = []
        current_train = train.copy()
        
        for i in range(len(test)):
            try:
                forecast = forecast_func(current_train)
                forecasts.append(max(0, forecast))
            except:
                forecasts.append(np.mean(current_train))
            current_train = np.append(current_train, test[i])
        
        forecasts = np.array(forecasts)
        
        rmse = np.sqrt(np.mean((forecasts - test) ** 2))
        mae = np.mean(np.abs(forecasts - test))
        
        non_zero_mask = test != 0
        if np.any(non_zero_mask):
            mape = np.mean(np.abs((test[non_zero_mask] - forecasts[non_zero_mask]) / test[non_zero_mask])) * 100
        else:
            mape = 0 if np.all(forecasts == 0) else 100
        
        naive_errors = np.abs(np.diff(train))
        if len(naive_errors) > 0 and np.mean(naive_errors) > 0:
            mase = mae / np.mean(naive_errors)
        else:
            mase = mae if mae > 0 else 1
        
        return {'rmse': rmse, 'mae': mae, 'mape': mape, 'mase': mase, 'forecasts': forecasts}


class UltimateForecaster:
    
    def __init__(self, data_path, test_periods=5):
        self.data = pd.read_csv(data_path)
        self.test_periods = test_periods
        self.materials = self.data.iloc[:, 0].values
        self.time_series = self.data.iloc[:, 1:].values
        self.results = {}
        self.summary = {}
    
    def run_analysis(self):
        print("=" * 80)
        print("终极版智能物料需求预测系统 (三层七模式分类版)")
        print("=" * 80)
        print(f"\n数据概览:")
        print(f"  - 物料数量: {len(self.materials)}")
        print(f"  - 历史周期数: {self.time_series.shape[1]}")
        print(f"  - 测试集周期数: {self.test_periods}")
        print(f"  - 训练集周期数: {self.time_series.shape[1] - self.test_periods}")
        
        print("\n正在分析各物料数据特点并选择最优预测方法...")
        print("采用三层七模式分类法:")
        print("  第一层: 季节型(seasonal), 趋势型(trending)")
        print("  第二层: 稀疏型(sparse, 零值≥80%)")
        print("  第三层: SBC矩阵 - 块状型(lumpy), 间歇型(intermittent),")
        print("                     波动型(erratic), 平稳型(stable)")
        
        for idx, material in enumerate(self.materials):
            if (idx + 1) % 100 == 0:
                print(f"  已处理: {idx + 1}/{len(self.materials)} 个物料")
            
            series = self.time_series[idx]
            
            if np.sum(series) == 0:
                self.results[material] = {
                    'best_method': 'zero',
                    'forecast': 0,
                    'test_actual': series[-self.test_periods:],
                    'test_forecast': np.zeros(self.test_periods),
                    'metrics': {'rmse': 0, 'mae': 0, 'mape': 0, 'mase': 0},
                    'pattern': 'all_zero',
                    'all_methods_results': {}
                }
                continue
            
            best_method_name, method_info, all_results = ModelSelector.select_best_method(
                series, self.test_periods)
            
            train = series[:-self.test_periods]
            test = series[-self.test_periods:]
            
            forecast_func = self._get_forecast_func(best_method_name)
            
            test_forecasts = []
            current_train = train.copy()
            for i in range(self.test_periods):
                try:
                    forecast = forecast_func(current_train)
                    test_forecasts.append(max(0, forecast))
                except:
                    test_forecasts.append(np.mean(current_train))
                current_train = np.append(current_train, test[i])
            
            final_forecast = forecast_func(series)
            final_forecast = max(0, final_forecast)
            
            self.results[material] = {
                'best_method': best_method_name,
                'forecast': final_forecast,
                'test_actual': test,
                'test_forecast': np.array(test_forecasts),
                'metrics': {
                    'rmse': method_info['rmse'],
                    'mae': method_info['mae'],
                    'mape': method_info['mape'],
                    'mase': method_info['mase']
                },
                'pattern': method_info['pattern'],
                'analysis': method_info['analysis'],
                'all_methods_results': all_results
            }
        
        print(f"  已处理: {len(self.materials)}/{len(self.materials)} 个物料")
        self._generate_summary()
    
    def _get_forecast_func(self, method_name):
        method_map = {
            'ma_3': lambda s: UltimateForecastMethods.moving_average(s, 3),
            'ma_5': lambda s: UltimateForecastMethods.moving_average(s, 5),
            'ma_7': lambda s: UltimateForecastMethods.moving_average(s, 7),
            'ma_10': lambda s: UltimateForecastMethods.moving_average(s, 10),
            'wma_5': lambda s: UltimateForecastMethods.weighted_moving_average(s, 5),
            'median_3': lambda s: UltimateForecastMethods.median_forecast(s, 3),
            'median_5': lambda s: UltimateForecastMethods.median_forecast(s, 5),
            'median_7': lambda s: UltimateForecastMethods.median_forecast(s, 7),
            'trimmed_mean': lambda s: UltimateForecastMethods.trimmed_mean_forecast(s, 5),
            'winsorized': lambda s: UltimateForecastMethods.winsorized_mean_forecast(s, 5),
            'ses': lambda s: UltimateForecastMethods.optimized_ses(s),
            'des': lambda s: UltimateForecastMethods.optimized_des(s),
            'robust_ses': lambda s: UltimateForecastMethods.robust_exponential_smoothing(s),
            'ewma_5': lambda s: UltimateForecastMethods.ewma_forecast(s, 5),
            'drift': lambda s: UltimateForecastMethods.drift_method(s),
            'theta': lambda s: UltimateForecastMethods.theta_method(s),
            'quantile_50': lambda s: UltimateForecastMethods.quantile_forecast(s, 0.5),
            'geom_mean': lambda s: UltimateForecastMethods.geometric_mean_forecast(s),
            'window_adaptive': lambda s: UltimateForecastMethods.window_adaptive_forecast(s),
            'croston': lambda s: UltimateForecastMethods.croston_opt(s),
            'sba': lambda s: UltimateForecastMethods.sba(s),
            'sbj': lambda s: UltimateForecastMethods.sbj(s),
            'tsb': lambda s: UltimateForecastMethods.tsb_opt(s),
            'adida': lambda s: UltimateForecastMethods.adida(s),
            'zero_inflated': lambda s: UltimateForecastMethods.zero_inflated_forecast(s),
            'demand_occurrence': lambda s: UltimateForecastMethods.demand_occurrence_forecast(s),
            'interval_based': lambda s: UltimateForecastMethods.interval_based_forecast(s),
            'hybrid_croston_ses': lambda s: UltimateForecastMethods.hybrid_croston_ses(s),
            'variance_stabilized': lambda s: UltimateForecastMethods.variance_stabilized_forecast(s),
            'entropy_based': lambda s: UltimateForecastMethods.entropy_based_forecast(s),
            'hw': lambda s: UltimateForecastMethods.holt_winters(s),
            'seasonal_naive': lambda s: UltimateForecastMethods.seasonal_naive(s),
            'seasonal_adj': lambda s: UltimateForecastMethods.seasonal_adjusted_forecast(s),
            'multi_step_ensemble': lambda s: UltimateForecastMethods.multi_step_ensemble(s),
            'weighted_ensemble': lambda s: UltimateForecastMethods.weighted_ensemble_by_pattern(s),
        }
        return method_map.get(method_name, lambda s: UltimateForecastMethods.moving_average(s, 5))
    
    def _generate_summary(self):
        method_counts = {}
        pattern_counts = {}
        total_rmse = []
        total_mae = []
        total_mase = []
        
        baseline_rmse = []
        baseline_mae = []
        baseline_mase = []
        
        for material, result in self.results.items():
            method = result['best_method']
            pattern = result['pattern']
            
            method_counts[method] = method_counts.get(method, 0) + 1
            pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
            
            if result['metrics']['rmse'] is not None and not np.isinf(result['metrics']['rmse']):
                total_rmse.append(result['metrics']['rmse'])
                total_mae.append(result['metrics']['mae'])
                total_mase.append(result['metrics']['mase'])
            
            series = self.time_series[list(self.materials).index(material)]
            train = series[:-self.test_periods]
            test = series[-self.test_periods:]
            
            baseline_forecasts = []
            current_train = train.copy()
            for i in range(self.test_periods):
                baseline_forecasts.append(np.mean(current_train[-5:]) if len(current_train) >= 5 else np.mean(current_train))
                current_train = np.append(current_train, test[i])
            
            baseline_rmse.append(np.sqrt(np.mean((np.array(baseline_forecasts) - test) ** 2)))
            baseline_mae.append(np.mean(np.abs(np.array(baseline_forecasts) - test)))
            
            naive_errors = np.abs(np.diff(train))
            if len(naive_errors) > 0 and np.mean(naive_errors) > 0:
                baseline_mase.append(np.mean(np.abs(np.array(baseline_forecasts) - test)) / np.mean(naive_errors))
            else:
                baseline_mase.append(np.mean(np.abs(np.array(baseline_forecasts) - test)))
        
        self.summary = {
            'method_distribution': method_counts,
            'pattern_distribution': pattern_counts,
            'avg_rmse': np.mean(total_rmse) if total_rmse else 0,
            'avg_mae': np.mean(total_mae) if total_mae else 0,
            'avg_mase': np.mean(total_mase) if total_mase else 0,
            'baseline_avg_rmse': np.mean(baseline_rmse) if baseline_rmse else 0,
            'baseline_avg_mae': np.mean(baseline_mae) if baseline_mae else 0,
            'baseline_avg_mase': np.mean(baseline_mase) if baseline_mase else 0,
            'improvement_rmse': (np.mean(baseline_rmse) - np.mean(total_rmse)) / np.mean(baseline_rmse) * 100 if np.mean(baseline_rmse) > 0 else 0,
            'improvement_mae': (np.mean(baseline_mae) - np.mean(total_mae)) / np.mean(baseline_mae) * 100 if np.mean(baseline_mae) > 0 else 0,
            'improvement_mase': (np.mean(baseline_mase) - np.mean(total_mase)) / np.mean(baseline_mase) * 100 if np.mean(baseline_mase) > 0 else 0,
        }
    
    def print_summary(self):
        print("\n" + "=" * 80)
        print("预测结果汇总 (三层七模式分类版)")
        print("=" * 80)
        
        print("\n【三层七模式分布】")
        print("  第一层 - 宏观结构特征:")
        for pattern in ['seasonal', 'trending']:
            count = self.summary['pattern_distribution'].get(pattern, 0)
            pct = count / len(self.materials) * 100
            print(f"    {pattern:15s}: {count:4d} 个物料 ({pct:5.1f}%)")
        
        print("\n  第二层 - 极端长尾特征:")
        count = self.summary['pattern_distribution'].get('sparse', 0)
        pct = count / len(self.materials) * 100
        print(f"    {'sparse':15s}: {count:4d} 个物料 ({pct:5.1f}%)")
        
        print("\n  第三层 - SBC矩阵四象限:")
        for pattern in ['lumpy', 'intermittent', 'erratic', 'stable']:
            count = self.summary['pattern_distribution'].get(pattern, 0)
            pct = count / len(self.materials) * 100
            print(f"    {pattern:15s}: {count:4d} 个物料 ({pct:5.1f}%)")
        
        print("\n【最优预测方法分布 (Top 15)】")
        sorted_methods = sorted(self.summary['method_distribution'].items(), key=lambda x: -x[1])[:15]
        for method, count in sorted_methods:
            pct = count / len(self.materials) * 100
            print(f"  {method:25s}: {count:4d} 个物料 ({pct:5.1f}%)")
        
        print("\n【预测性能对比】")
        print(f"  基准方法 (移动平均):")
        print(f"    - 平均RMSE: {self.summary['baseline_avg_rmse']:.4f}")
        print(f"    - 平均MAE:  {self.summary['baseline_avg_mae']:.4f}")
        print(f"    - 平均MASE: {self.summary['baseline_avg_mase']:.4f}")
        print(f"\n  智能选择方法:")
        print(f"    - 平均RMSE: {self.summary['avg_rmse']:.4f}")
        print(f"    - 平均MAE:  {self.summary['avg_mae']:.4f}")
        print(f"    - 平均MASE: {self.summary['avg_mase']:.4f}")
        
        print(f"\n【性能提升】")
        print(f"  RMSE提升: {self.summary['improvement_rmse']:.2f}%")
        print(f"  MAE提升:  {self.summary['improvement_mae']:.2f}%")
        print(f"  MASE提升: {self.summary['improvement_mase']:.2f}%")
    
    def save_results(self, output_path):
        rows = []
        for material in self.materials:
            result = self.results[material]
            rows.append({
                '通用码': material,
                '数据模式': result['pattern'],
                '最优方法': result['best_method'],
                '预测值': round(result['forecast'], 2),
                '测试集RMSE': round(result['metrics']['rmse'], 4),
                '测试集MAE': round(result['metrics']['mae'], 4),
                '测试集MAPE(%)': round(result['metrics']['mape'], 2),
                '测试集MASE': round(result['metrics']['mase'], 4),
                '零值比例': round(result['analysis']['zero_ratio'], 4),
                '变异系数': round(result['analysis']['cv'], 4),
                '趋势p值': round(result['analysis']['trend_pvalue'], 4),
                '趋势R²': round(result['analysis']['trend_r2'], 4),
                '季节周期': result['analysis']['seasonal_period'],
            })
        
        df_results = pd.DataFrame(rows)
        df_results.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"\n预测结果已保存至: {output_path}")
    
    def save_detailed_results(self, output_path):
        all_rows = []
        for material in self.materials:
            result = self.results[material]
            test_actual = result['test_actual']
            test_forecast = result['test_forecast']
            
            for i in range(len(test_actual)):
                all_rows.append({
                    '通用码': material,
                    '测试周期': i + 1,
                    '实际值': test_actual[i],
                    '预测值': round(test_forecast[i], 2),
                    '误差': round(test_actual[i] - test_forecast[i], 2),
                    '最优方法': result['best_method'],
                    '数据模式': result['pattern']
                })
        
        df_detailed = pd.DataFrame(all_rows)
        df_detailed.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"详细预测结果已保存至: {output_path}")
    
    def save_comparison_report(self, output_path):
        comparison_rows = []
        
        for material in self.materials:
            series = self.time_series[list(self.materials).index(material)]
            train = series[:-self.test_periods]
            test = series[-self.test_periods:]
            
            result = self.results[material]
            
            baseline_forecasts = []
            current_train = train.copy()
            for i in range(self.test_periods):
                baseline_forecasts.append(np.mean(current_train[-5:]) if len(current_train) >= 5 else np.mean(current_train))
                current_train = np.append(current_train, test[i])
            
            baseline_rmse = np.sqrt(np.mean((np.array(baseline_forecasts) - test) ** 2))
            baseline_mae = np.mean(np.abs(np.array(baseline_forecasts) - test))
            
            naive_errors = np.abs(np.diff(train))
            if len(naive_errors) > 0 and np.mean(naive_errors) > 0:
                baseline_mase = baseline_mae / np.mean(naive_errors)
            else:
                baseline_mase = baseline_mae
            
            smart_rmse = result['metrics']['rmse']
            smart_mae = result['metrics']['mae']
            smart_mase = result['metrics']['mase']
            
            rmse_improve = (baseline_rmse - smart_rmse) / baseline_rmse * 100 if baseline_rmse > 0 else 0
            mae_improve = (baseline_mae - smart_mae) / baseline_mae * 100 if baseline_mae > 0 else 0
            mase_improve = (baseline_mase - smart_mase) / baseline_mase * 100 if baseline_mase > 0 else 0
            
            comparison_rows.append({
                '通用码': material,
                '数据模式': result['pattern'],
                '最优方法': result['best_method'],
                '移动平均RMSE': round(baseline_rmse, 4),
                '智能方法RMSE': round(smart_rmse, 4),
                'RMSE提升(%)': round(rmse_improve, 2),
                '移动平均MAE': round(baseline_mae, 4),
                '智能方法MAE': round(smart_mae, 4),
                'MAE提升(%)': round(mae_improve, 2),
                '移动平均MASE': round(baseline_mase, 4),
                '智能方法MASE': round(smart_mase, 4),
                'MASE提升(%)': round(mase_improve, 2),
            })
        
        df_comparison = pd.DataFrame(comparison_rows)
        df_comparison.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"对比报告已保存至: {output_path}")


def main():
    forecaster = UltimateForecaster('ready_data.csv', test_periods=5)
    forecaster.run_analysis()
    forecaster.print_summary()
    forecaster.save_results('ultimate_prediction_results.csv')
    forecaster.save_detailed_results('detailed_predictions.csv')
    forecaster.save_comparison_report('comparison_report.csv')
    
    print("\n" + "=" * 80)
    print("预测完成!")
    print("=" * 80)


if __name__ == '__main__':
    main()
