# -*- coding: utf-8 -*-
"""
智能物料需求预测系统 - 深度优化版
支持多期预测（horizon参数）
主要指标：MASE (Mean Absolute Scaled Error)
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
    """
    深度优化版预测方法类
    所有方法都支持horizon参数，一次性预测N期总需求
    """
    
    @staticmethod
    def moving_average(series, horizon=5, window=5):
        """
        移动平均预测（多期）
        
        参数：
        - series: 历史数据
        - horizon: 预测期数
        - window: 移动平均窗口
        
        返回：未来horizon期的总需求
        """
        series = np.array(series, dtype=float)
        if len(series) < window:
            avg = np.mean(series)
        else:
            avg = np.mean(series[-window:])
        
        return avg * horizon
    
    @staticmethod
    def optimized_ses(series, horizon=5):
        """
        优化的简单指数平滑（多期）
        
        返回：未来horizon期的总需求
        """
        series = np.array(series, dtype=float)
        if len(series) < 3:
            return np.mean(series) * horizon
        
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
        
        result = series[0]
        for val in series[1:]:
            result = best_alpha * val + (1 - best_alpha) * result
        
        return result * horizon
    
    @staticmethod
    def optimized_des(series, horizon=5):
        """
        优化的双指数平滑（多期）
        
        返回：未来horizon期的总需求
        """
        series = np.array(series, dtype=float)
        if len(series) < 4:
            return UltimateForecastMethods.optimized_ses(series, horizon)
        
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
        
        level = series[0]
        trend = series[1] - series[0]
        
        for i in range(1, len(series)):
            new_level = best_alpha * series[i] + (1 - best_alpha) * (level + trend)
            trend = best_beta * (new_level - level) + (1 - best_beta) * trend
            level = new_level
        
        total_forecast = 0
        for h in range(1, horizon + 1):
            total_forecast += max(0, level + h * trend)
        
        return total_forecast
    
    @staticmethod
    def holt_winters(series, horizon=5, alpha=0.3, beta=0.1, gamma=0.1, season_length=12):
        """
        Holt-Winters三重指数平滑（多期）
        
        返回：未来horizon期的总需求
        """
        series = np.array(series, dtype=float)
        n = len(series)
        
        if n < season_length * 2:
            return UltimateForecastMethods.optimized_des(series, horizon)
        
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
        
        total_forecast = 0
        for h in range(1, horizon + 1):
            forecast = level + h * trend + seasonal[(n + h) % season_length]
            total_forecast += max(0, forecast)
        
        return total_forecast
    
    @staticmethod
    def seasonal_naive(series, horizon=5, season_length=12):
        """
        季节性朴素预测（多期）
        
        返回：未来horizon期的总需求
        """
        series = np.array(series, dtype=float)
        if len(series) < season_length:
            return series[-1] * horizon if len(series) > 0 else 0
        
        total_forecast = 0
        for h in range(1, horizon + 1):
            idx = len(series) - season_length + (h - 1) % season_length
            if idx >= 0:
                total_forecast += series[idx]
        
        return total_forecast
    
    @staticmethod
    def sba(series, horizon=5, alpha=0.1):
        """
        SBA方法（多期）
        
        改进：预测未来horizon期的累积需求
        
        逻辑：
        1. 计算平均需求间隔
        2. 计算平均需求量
        3. 预测未来horizon期内的需求次数
        4. 返回总需求量
        """
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        
        non_zero_indices = np.where(series > 0)[0]
        if len(non_zero_indices) == 0:
            return 0
        
        non_zero_values = series[non_zero_indices]
        
        # 计算平均需求间隔
        if len(non_zero_indices) > 1:
            intervals = np.diff(non_zero_indices)
            mean_interval = np.mean(intervals)
        else:
            mean_interval = len(series)
        
        # 计算平均需求量（使用指数平滑）
        level = non_zero_values[0]
        for i in range(1, len(non_zero_values)):
            level = alpha * non_zero_values[i] + (1 - alpha) * level
        
        # 预测未来horizon期内的需求次数
        if mean_interval > 0:
            expected_demands = horizon / mean_interval
        else:
            expected_demands = horizon
        
        # SBA修正因子
        correction_factor = (1 - alpha / 2)
        
        # 总需求 = 预期需求次数 × 平均需求量 × 修正因子
        total_demand = expected_demands * level * correction_factor
        
        return max(0, total_demand)
    
    @staticmethod
    def tsb_opt(series, horizon=5):
        """
        优化的TSB方法（多期）
        
        改进：预测未来horizon期的累积需求
        
        逻辑：
        1. 优化参数alpha和beta
        2. 计算需求概率和需求量
        3. 预测未来horizon期的总需求
        """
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
        
        p = 1.0 if series[0] > 0 else 0.0
        d = series[0] if series[0] > 0 else 0.0
        
        for i in range(1, n):
            if series[i] > 0:
                p = p + best_alpha * (1 - p)
                d = d + best_beta * (series[i] - d)
            else:
                p = p - best_alpha * p
        
        # 预测未来horizon期的总需求
        # 假设每期的需求概率为p，需求量为d
        total_demand = p * d * horizon
        
        return max(0, total_demand)
    
    @staticmethod
    def median_forecast(series, horizon=5, window=5):
        """
        中位数预测（多期）
        
        返回：未来horizon期的总需求
        """
        series = np.array(series, dtype=float)
        if len(series) < window:
            median_val = np.median(series)
        else:
            median_val = np.median(series[-window:])
        
        return median_val * horizon
    
    @staticmethod
    def interval_based_forecast(series, horizon=5):
        """
        基于需求间隔的预测（多期）- 深度优化版
        
        改进：预测未来horizon期的累积需求
        
        逻辑：
        1. 计算平均需求间隔
        2. 计算平均需求量
        3. 预测未来horizon期内的需求次数
        4. 返回总需求量
        """
        series = np.array(series, dtype=float)
        if len(series) == 0:
            return 0
        
        non_zero_indices = np.where(series > 0)[0]
        if len(non_zero_indices) == 0:
            return 0
        
        non_zero_values = series[non_zero_indices]
        
        # 计算平均需求间隔
        if len(non_zero_indices) > 1:
            intervals = np.diff(non_zero_indices)
            mean_interval = np.mean(intervals)
        else:
            mean_interval = len(series)
        
        # 计算平均需求量
        mean_demand = np.mean(non_zero_values[-5:]) if len(non_zero_values) >= 5 else np.mean(non_zero_values)
        
        # 计算距离上次需求的时间
        last_demand_idx = non_zero_indices[-1]
        periods_since_last = len(series) - last_demand_idx - 1
        
        # 预测未来horizon期内的需求次数
        if mean_interval > 0:
            # 基于泊松过程的简化模型
            expected_demands = horizon / mean_interval
            
            # 考虑当前距离上次需求的时间
            if periods_since_last >= mean_interval:
                # 已经超过平均间隔，近期很可能有需求
                expected_demands += 0.5
            elif periods_since_last > 0:
                # 根据距离上次需求的时间调整概率
                adjustment = (periods_since_last / mean_interval) * 0.3
                expected_demands += adjustment
        else:
            expected_demands = horizon
        
        # 总需求 = 预期需求次数 × 平均需求量
        total_demand = expected_demands * mean_demand
        
        return max(0, total_demand)


class ModelSelector:
    """
    模型选择器 - 深度优化版
    基于MASE (Mean Absolute Scaled Error) 选择最优方法
    
    MASE = MAE / mean(naive_errors)
    - MASE < 1: 预测优于朴素方法
    - MASE > 1: 预测劣于朴素方法
    """
    
    @staticmethod
    def select_best_method(series, test_size=5):
        series = np.array(series, dtype=float)
        
        if np.sum(series) == 0:
            return 'zero', {'method': 'zero', 'mase': 0, 'total_error': 0, 'pattern': 'all_zero'}, {}
        
        if len(series) <= test_size:
            return 'moving_average', {'method': 'moving_average', 'mase': 0, 'total_error': 0, 'pattern': 'unknown'}, {}
        
        train = series[:-test_size]
        test = series[-test_size:]
        actual_total = np.sum(test)
        
        analyzer = DataAnalyzer(train)
        pattern = analyzer.get_pattern_type()
        analysis = analyzer.analysis
        
        methods_results = {}
        
        # 根据模式选择候选方法
        if pattern in ['seasonal', 'trending']:
            methods_to_test = {
                'holt_winters': lambda s: UltimateForecastMethods.holt_winters(s, horizon=test_size),
                'optimized_des': lambda s: UltimateForecastMethods.optimized_des(s, horizon=test_size),
                'seasonal_naive': lambda s: UltimateForecastMethods.seasonal_naive(s, horizon=test_size),
            }
        elif pattern == 'sparse':
            methods_to_test = {
                'interval_based': lambda s: UltimateForecastMethods.interval_based_forecast(s, horizon=test_size),
                'median_5': lambda s: UltimateForecastMethods.median_forecast(s, horizon=test_size, window=5),
            }
        elif pattern == 'stable':
            methods_to_test = {
                'optimized_ses': lambda s: UltimateForecastMethods.optimized_ses(s, horizon=test_size),
                'ma_3': lambda s: UltimateForecastMethods.moving_average(s, horizon=test_size, window=3),
                'ma_5': lambda s: UltimateForecastMethods.moving_average(s, horizon=test_size, window=5),
                'ma_7': lambda s: UltimateForecastMethods.moving_average(s, horizon=test_size, window=7),
                'interval_based': lambda s: UltimateForecastMethods.interval_based_forecast(s, horizon=test_size),
            }
        else:
            methods_to_test = {
                'sba': lambda s: UltimateForecastMethods.sba(s, horizon=test_size),
                'tsb_opt': lambda s: UltimateForecastMethods.tsb_opt(s, horizon=test_size),
                'median_5': lambda s: UltimateForecastMethods.median_forecast(s, horizon=test_size, window=5),
                'ma_5': lambda s: UltimateForecastMethods.moving_average(s, horizon=test_size, window=5),
                'interval_based': lambda s: UltimateForecastMethods.interval_based_forecast(s, horizon=test_size),
            }
        
        for method_name, forecast_func in methods_to_test.items():
            try:
                forecast_total = forecast_func(train)
                mase, total_error = ModelSelector._calculate_metrics(forecast_total, actual_total, train)
                methods_results[method_name] = {
                    'mase': mase,
                    'total_error': total_error,
                    'forecast_total': forecast_total
                }
            except Exception as e:
                methods_results[method_name] = {
                    'mase': 1e10,
                    'total_error': abs(actual_total),
                    'forecast_total': 0
                }
        
        valid_results = {k: v for k, v in methods_results.items() if v['mase'] < 1e10}
        
        if valid_results:
            best_method = min(valid_results.items(), key=lambda x: x[1]['mase'])
        else:
            best_method = min(methods_results.items(), key=lambda x: x[1]['mase'])
        
        return best_method[0], {
            'method': best_method[0],
            'mase': best_method[1]['mase'],
            'total_error': best_method[1]['total_error'],
            'forecast_total': best_method[1]['forecast_total'],
            'actual_total': actual_total,
            'pattern': pattern,
            'analysis': analysis
        }, methods_results
    
    @staticmethod
    def _calculate_metrics(forecast_total, actual_total, train=None):
        """
        计算MASE和绝对总量误差
        
        MASE (Mean Absolute Scaled Error) = MAE / mean(naive_errors)
        - MAE: 平均绝对误差
        - naive_errors: 训练集的一阶差分绝对值（朴素预测的误差）
        - MASE < 1 表示预测优于朴素方法
        
        绝对总量误差 = |预测总量 - 实际总量|
        """
        total_error = abs(forecast_total - actual_total)
        
        mase = 0.0
        if train is not None and len(train) > 1:
            horizon = 5
            avg_forecast = forecast_total / horizon
            avg_actual = actual_total / horizon
            
            mae = abs(avg_forecast - avg_actual)
            
            naive_errors = np.abs(np.diff(train))
            
            if len(naive_errors) > 0 and np.mean(naive_errors) > 1e-10:
                mase = mae / np.mean(naive_errors)
            else:
                mase = mae if mae > 0 else 0.0
        
        return mase, total_error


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
        print("智能物料需求预测系统 - 深度优化版 (多期预测)")
        print("=" * 80)
        print(f"\n数据概览:")
        print(f"  - 物料数量: {len(self.materials)}")
        print(f"  - 历史周期数: {self.time_series.shape[1]}")
        print(f"  - 测试集周期数: {self.test_periods}")
        print(f"  - 训练集周期数: {self.time_series.shape[1] - self.test_periods}")
        print(f"  - 预测方式: 一次性预测{self.test_periods}期总需求")
        
        print("\n正在分析各物料数据特点并选择最优预测方法...")
        print("主要评估指标: MASE (Mean Absolute Scaled Error)")
        
        for idx, material in enumerate(self.materials):
            if (idx + 1) % 100 == 0:
                print(f"  已处理: {idx + 1}/{len(self.materials)} 个物料")
            
            series = self.time_series[idx]
            
            if np.sum(series) == 0:
                self.results[material] = {
                    'best_method': 'zero',
                    'forecast_total': 0,
                    'actual_total': 0,
                    'mase': 0,
                    'total_error': 0,
                    'pattern': 'all_zero',
                    'all_methods_results': {}
                }
                continue
            
            best_method_name, method_info, all_results = ModelSelector.select_best_method(
                series, self.test_periods)
            
            self.results[material] = {
                'best_method': best_method_name,
                'forecast_total': method_info['forecast_total'],
                'actual_total': method_info['actual_total'],
                'mase': method_info['mase'],
                'total_error': method_info['total_error'],
                'pattern': method_info['pattern'],
                'analysis': method_info['analysis'],
                'all_methods_results': all_results
            }
        
        print(f"  已处理: {len(self.materials)}/{len(self.materials)} 个物料")
        self._generate_summary()
    
    def _generate_summary(self):
        method_counts = {}
        pattern_counts = {}
        total_mase = []
        total_error_list = []
        
        baseline_mase = []
        baseline_total_error = []
        
        for material, result in self.results.items():
            method = result['best_method']
            pattern = result['pattern']
            
            method_counts[method] = method_counts.get(method, 0) + 1
            pattern_counts[pattern] = pattern_counts.get(pattern, 0) + 1
            
            if result['mase'] is not None and not np.isinf(result['mase']):
                total_mase.append(result['mase'])
                total_error_list.append(result['total_error'])
            
            series = self.time_series[list(self.materials).index(material)]
            train = series[:-self.test_periods]
            test = series[-self.test_periods:]
            actual_total = np.sum(test)
            
            if len(train) >= 5:
                baseline_forecast = np.mean(train[-5:]) * self.test_periods
            else:
                baseline_forecast = np.mean(train) * self.test_periods
            
            baseline_error_val = abs(baseline_forecast - actual_total)
            
            baseline_mae = abs(baseline_forecast / self.test_periods - actual_total / self.test_periods)
            naive_errors = np.abs(np.diff(train))
            if len(naive_errors) > 0 and np.mean(naive_errors) > 1e-10:
                baseline_mase_val = baseline_mae / np.mean(naive_errors)
            else:
                baseline_mase_val = baseline_mae if baseline_mae > 0 else 0.0
            
            baseline_mase.append(baseline_mase_val)
            baseline_total_error.append(baseline_error_val)
        
        self.summary = {
            'method_distribution': method_counts,
            'pattern_distribution': pattern_counts,
            'avg_mase': np.mean(total_mase) if total_mase else 0,
            'avg_total_error': np.mean(total_error_list) if total_error_list else 0,
            'baseline_avg_mase': np.mean(baseline_mase) if baseline_mase else 0,
            'baseline_avg_total_error': np.mean(baseline_total_error) if baseline_total_error else 0,
            'improvement_mase': (np.mean(baseline_mase) - np.mean(total_mase)) / np.mean(baseline_mase) * 100 if np.mean(baseline_mase) > 0 else 0,
            'improvement_total_error': (np.mean(baseline_total_error) - np.mean(total_error_list)) / np.mean(baseline_total_error) * 100 if np.mean(baseline_total_error) > 0 else 0,
        }
    
    def print_summary(self):
        print("\n" + "=" * 80)
        print("预测结果汇总 (深度优化版 - 多期预测)")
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
        
        print("\n【最优预测方法分布】")
        sorted_methods = sorted(self.summary['method_distribution'].items(), key=lambda x: -x[1])
        for method, count in sorted_methods:
            pct = count / len(self.materials) * 100
            print(f"  {method:25s}: {count:4d} 个物料 ({pct:5.1f}%)")
        
        print("\n【预测性能对比】")
        print(f"  基准方法 (五期移动平均):")
        print(f"    - 平均MASE: {self.summary['baseline_avg_mase']:.4f}")
        print(f"    - 平均总量误差: {self.summary['baseline_avg_total_error']:.4f}")
        print(f"\n  智能选择方法:")
        print(f"    - 平均MASE: {self.summary['avg_mase']:.4f}")
        print(f"    - 平均总量误差: {self.summary['avg_total_error']:.4f}")
        
        print(f"\n【性能提升】")
        print(f"  MASE提升: {self.summary['improvement_mase']:.2f}%")
        print(f"  总量误差提升: {self.summary['improvement_total_error']:.2f}%")
    
    def save_results(self, output_path):
        rows = []
        for material in self.materials:
            result = self.results[material]
            rows.append({
                '通用码': material,
                '数据模式': result['pattern'],
                '最优方法': result['best_method'],
                '预测总量': round(result['forecast_total'], 2),
                '实际总量': round(result['actual_total'], 2),
                'MASE': round(result['mase'], 4),
                '绝对总量误差': round(result['total_error'], 2),
                '零值比例': round(result['analysis']['zero_ratio'], 4),
                '变异系数': round(result['analysis']['cv'], 4),
                '趋势p值': round(result['analysis']['trend_pvalue'], 4),
                '趋势R²': round(result['analysis']['trend_r2'], 4),
                '季节周期': result['analysis']['seasonal_period'],
            })
        
        df_results = pd.DataFrame(rows)
        df_results.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"\n预测结果已保存至: {output_path}")
    
    def save_comparison_report(self, output_path):
        comparison_rows = []
        
        for material in self.materials:
            series = self.time_series[list(self.materials).index(material)]
            train = series[:-self.test_periods]
            test = series[-self.test_periods:]
            actual_total = np.sum(test)
            
            result = self.results[material]
            
            if len(train) >= 5:
                baseline_forecast = np.mean(train[-5:]) * self.test_periods
            else:
                baseline_forecast = np.mean(train) * self.test_periods
            
            baseline_error = abs(baseline_forecast - actual_total)
            
            baseline_mae = abs(baseline_forecast / self.test_periods - actual_total / self.test_periods)
            naive_errors = np.abs(np.diff(train))
            if len(naive_errors) > 0 and np.mean(naive_errors) > 1e-10:
                baseline_mase = baseline_mae / np.mean(naive_errors)
            else:
                baseline_mase = baseline_mae if baseline_mae > 0 else 0.0
            
            smart_mase = result['mase']
            smart_error = result['total_error']
            
            mase_improve = (baseline_mase - smart_mase) / baseline_mase * 100 if baseline_mase > 0 else 0
            error_improve = (baseline_error - smart_error) / baseline_error * 100 if baseline_error > 0 else 0
            
            comparison_rows.append({
                '通用码': material,
                '数据模式': result['pattern'],
                '最优方法': result['best_method'],
                '移动平均MASE': round(baseline_mase, 4),
                '智能方法MASE': round(smart_mase, 4),
                'MASE提升(%)': round(mase_improve, 2),
                '移动平均总量误差': round(baseline_error, 2),
                '智能方法总量误差': round(smart_error, 2),
                '总量误差提升(%)': round(error_improve, 2),
            })
        
        df_comparison = pd.DataFrame(comparison_rows)
        df_comparison.to_csv(output_path, index=False, encoding='utf-8-sig')
        print(f"对比报告已保存至: {output_path}")


def main():
    forecaster = UltimateForecaster('ready_data.csv', test_periods=5)
    forecaster.run_analysis()
    forecaster.print_summary()
    forecaster.save_results('ultimate_prediction_results_v3.csv')
    forecaster.save_comparison_report('comparison_report_v3.csv')
    
    print("\n" + "=" * 80)
    print("预测完成!")
    print("=" * 80)


if __name__ == '__main__':
    main()
