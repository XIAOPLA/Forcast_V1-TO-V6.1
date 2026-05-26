from pathlib import Path
import importlib.util
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RESULT_DIR = Path(__file__).resolve().parent / "results"
MODULE_PATH = ROOT / "ultimate_forecast_6.1.py"


EXPERIMENTS = [
    {
        "id": "seasonal_remove_naive_drift",
        "pattern": "seasonal",
        "remove_methods": ["naive_drift"],
        "reason": "naive_drift 在 seasonal 中仅胜出 3 次，作为通用趋势外推方法与季节模式匹配度弱。",
    },
    {
        "id": "trending_remove_theta",
        "pattern": "trending",
        "remove_methods": ["theta"],
        "reason": "theta 在 trending 中仅胜出 2 次，趋势模式已有 optimized_des/damped_trend/naive_drift 等更直接方法。",
    },
    {
        "id": "trending_remove_optimized_ses",
        "pattern": "trending",
        "remove_methods": ["optimized_ses"],
        "reason": "optimized_ses 在 trending 中仅胜出 2 次，单指数平滑缺少趋势项，功能匹配度弱。",
    },
    {
        "id": "trending_remove_theta_optimized_ses",
        "pattern": "trending",
        "remove_methods": ["theta", "optimized_ses"],
        "reason": "同时移除 trending 中两个低胜出扩展方法，检验组合收紧影响。",
    },
    {
        "id": "sparse_remove_weighted_ma_5",
        "pattern": "sparse",
        "remove_methods": ["weighted_ma_5"],
        "reason": "weighted_ma_5 在 sparse 中仅胜出 3 次，移动平均类方法易受零值稀疏性干扰。",
    },
    {
        "id": "erratic_remove_tsb_opt",
        "pattern": "erratic",
        "remove_methods": ["tsb_opt"],
        "reason": "tsb_opt 在 erratic 中仅胜出 1 次，主要面向间歇需求，不是波动模式核心方法。",
    },
    {
        "id": "erratic_remove_croston",
        "pattern": "erratic",
        "remove_methods": ["croston"],
        "reason": "croston 在 erratic 中仅胜出 1 次，主要面向间歇需求，与低零值高波动模式匹配弱。",
    },
    {
        "id": "erratic_remove_optimized_ses",
        "pattern": "erratic",
        "remove_methods": ["optimized_ses"],
        "reason": "optimized_ses 在 erratic 中仅胜出 1 次，对极端波动数据的鲁棒性不足。",
    },
    {
        "id": "erratic_remove_sba",
        "pattern": "erratic",
        "remove_methods": ["sba"],
        "reason": "sba 在 erratic 中仅胜出 2 次，主要面向间歇需求，可检查是否应限制到间歇/稀疏类。",
    },
    {
        "id": "erratic_remove_theta",
        "pattern": "erratic",
        "remove_methods": ["theta"],
        "reason": "theta 在 erratic 中仅胜出 2 次，需验证其在波动模式中的边际价值。",
    },
    {
        "id": "erratic_remove_low_win_intermittent_methods",
        "pattern": "erratic",
        "remove_methods": ["sba", "tsb_opt", "croston"],
        "reason": "同时移除 erratic 中低胜出的间歇需求方法组，检验是否可整体收紧。",
    },
    {
        "id": "erratic_remove_all_low_win_extensions",
        "pattern": "erratic",
        "remove_methods": ["sba", "tsb_opt", "croston", "theta", "optimized_ses"],
        "reason": "移除 erratic 中全部低胜出扩展方法，检验最激进的波动模式收紧影响。",
    },
]


def load_forecast_module():
    spec = importlib.util.spec_from_file_location("forecast_v61", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def best_after_removal(method_results, remove_methods):
    candidates = {
        method: result
        for method, result in method_results.items()
        if method not in remove_methods and result.get("mase", 1e10) < 1e10
    }
    if not candidates:
        return None, None
    return min(candidates.items(), key=lambda item: item[1]["mase"])


def summarize_rows(rows):
    df = pd.DataFrame(rows)
    return {
        "物料数": len(df),
        "平均MASE": df["MASE"].mean(),
        "平均总量误差": df["绝对总量误差"].mean(),
        "中位MASE": df["MASE"].median(),
        "V6新增方法采用数": int((df["是否V6新增方法"] == "是").sum()),
    }


def build_baseline_rows(forecaster, module):
    rows = []
    for material in forecaster.materials:
        result = forecaster.results[material]
        rows.append({
            "通用码": material,
            "数据模式": result["pattern"],
            "最优方法": result["best_method"],
            "是否V6新增方法": module._is_v6_new_method(result["best_method"]),
            "MASE": result["mase"],
            "绝对总量误差": result["total_error"],
            "预测总量": result["forecast_total"],
            "实际总量": result["actual_total"],
        })
    return rows


def run_experiment(forecaster, module, experiment):
    remove_methods = set(experiment["remove_methods"])
    target_pattern = experiment["pattern"]
    rows = []
    changed_rows = []

    for material in forecaster.materials:
        result = forecaster.results[material]
        method = result["best_method"]
        mase = result["mase"]
        total_error = result["total_error"]
        forecast_total = result["forecast_total"]
        changed = False

        if result["pattern"] == target_pattern:
            new_method, new_result = best_after_removal(result.get("all_methods_results", {}), remove_methods)
            if new_result is not None:
                if new_method != method:
                    changed = True
                    changed_rows.append({
                        "通用码": material,
                        "数据模式": result["pattern"],
                        "原方法": method,
                        "新方法": new_method,
                        "原MASE": round(mase, 6),
                        "新MASE": round(new_result["mase"], 6),
                        "MASE变化": round(new_result["mase"] - mase, 6),
                        "原总量误差": round(total_error, 6),
                        "新总量误差": round(new_result["total_error"], 6),
                        "总量误差变化": round(new_result["total_error"] - total_error, 6),
                    })
                method = new_method
                mase = new_result["mase"]
                total_error = new_result["total_error"]
                forecast_total = new_result["forecast_total"]

        rows.append({
            "通用码": material,
            "数据模式": result["pattern"],
            "最优方法": method,
            "是否V6新增方法": module._is_v6_new_method(method),
            "MASE": mase,
            "绝对总量误差": total_error,
            "预测总量": forecast_total,
            "实际总量": result["actual_total"],
            "方法是否变化": "是" if changed else "否",
        })

    return rows, changed_rows


def make_markdown(summary_df, changed_summary_df, baseline_summary):
    lines = [
        "# V6.1 按模式收紧候选方法消融实验报告",
        "",
        "## 一、实验目标",
        "",
        "本轮实验不做全局删除，而是针对“某个数据模式中的低胜出扩展方法/通用方法”做消融。",
        "判断标准是：如果移除后整体 MASE 基本不变，且受影响物料很少，则该方法可以从对应模式候选池中移除。",
        "",
        "## 二、基线结果",
        "",
        "| 指标 | 基线 |",
        "| --- | ---: |",
        f"| 物料数 | {baseline_summary['物料数']} |",
        f"| 平均 MASE | {baseline_summary['平均MASE']:.6f} |",
        f"| 平均总量误差 | {baseline_summary['平均总量误差']:.6f} |",
        f"| 中位 MASE | {baseline_summary['中位MASE']:.6f} |",
        f"| V6 新增方法采用数 | {baseline_summary['V6新增方法采用数']} |",
        "",
        "## 三、实验汇总",
        "",
        summary_df.to_markdown(index=False),
        "",
        "## 四、受影响物料汇总",
        "",
        changed_summary_df.to_markdown(index=False),
        "",
        "## 五、初步结论",
        "",
    ]

    keep = summary_df[(summary_df["平均MASE变化"] <= 0.0005) & (summary_df["受影响物料数"] <= 5)]
    caution = summary_df[(summary_df["平均MASE变化"] > 0.0005) | (summary_df["受影响物料数"] > 5)]

    if not keep.empty:
        lines.extend([
            "### 可优先考虑移除的模式候选",
            "",
        ])
        for _, row in keep.iterrows():
            lines.append(
                f"- `{row['实验ID']}`：平均 MASE 变化 {row['平均MASE变化']:.6f}，受影响物料 {int(row['受影响物料数'])} 个。"
            )
        lines.append("")

    if not caution.empty:
        lines.extend([
            "### 需要谨慎或暂缓移除的候选",
            "",
        ])
        for _, row in caution.iterrows():
            lines.append(
                f"- `{row['实验ID']}`：平均 MASE 变化 {row['平均MASE变化']:.6f}，受影响物料 {int(row['受影响物料数'])} 个。"
            )
        lines.append("")

    lines.extend([
        "## 六、文件说明",
        "",
        "- `mode_pruning_ablation_summary.csv`：每个消融实验的总体影响。",
        "- `mode_pruning_changed_items_summary.csv`：每个实验中方法发生变化的物料汇总。",
        "- `baseline_results.csv`：恢复 `sba/naive_drift/damped_trend` 后的当前基线逐物料结果。",
        "- `*_results.csv`：每个消融实验的逐物料结果。",
        "- `*_changed_items.csv`：每个消融实验中方法发生变化的物料明细。",
        "",
    ])

    return "\n".join(lines)


def main():
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    module = load_forecast_module()
    data_path = ROOT / "data" / "ready_data.csv"

    forecaster = module.AdaptiveForecaster(data_path, test_periods=module.RuntimeConfig.test_periods)
    forecaster.run_analysis()

    baseline_rows = build_baseline_rows(forecaster, module)
    baseline_summary = summarize_rows(baseline_rows)
    pd.DataFrame(baseline_rows).to_csv(RESULT_DIR / "baseline_results.csv", index=False, encoding="utf-8-sig")

    summary_rows = []
    changed_summary_rows = []

    for experiment in EXPERIMENTS:
        rows, changed_rows = run_experiment(forecaster, module, experiment)
        summary = summarize_rows(rows)
        method_counts = pd.DataFrame(rows)["最优方法"].value_counts().to_dict()

        summary_rows.append({
            "实验ID": experiment["id"],
            "目标模式": experiment["pattern"],
            "移除方法": ", ".join(experiment["remove_methods"]),
            "原因": experiment["reason"],
            "平均MASE": round(summary["平均MASE"], 6),
            "平均MASE变化": round(summary["平均MASE"] - baseline_summary["平均MASE"], 6),
            "平均总量误差": round(summary["平均总量误差"], 6),
            "平均总量误差变化": round(summary["平均总量误差"] - baseline_summary["平均总量误差"], 6),
            "中位MASE": round(summary["中位MASE"], 6),
            "V6新增方法采用数": summary["V6新增方法采用数"],
            "受影响物料数": len(changed_rows),
            "主要替代方法": "; ".join(f"{k}:{v}" for k, v in sorted(method_counts.items(), key=lambda item: -item[1])[:5]),
        })

        if changed_rows:
            changed_df = pd.DataFrame(changed_rows)
            changed_summary_rows.append({
                "实验ID": experiment["id"],
                "受影响物料数": len(changed_df),
                "平均MASE变化_仅受影响": round(changed_df["MASE变化"].mean(), 6),
                "最大MASE上升": round(changed_df["MASE变化"].max(), 6),
                "平均总量误差变化_仅受影响": round(changed_df["总量误差变化"].mean(), 6),
                "替代方法分布": "; ".join(
                    f"{k}:{v}" for k, v in changed_df["新方法"].value_counts().items()
                ),
            })
        else:
            changed_summary_rows.append({
                "实验ID": experiment["id"],
                "受影响物料数": 0,
                "平均MASE变化_仅受影响": 0,
                "最大MASE上升": 0,
                "平均总量误差变化_仅受影响": 0,
                "替代方法分布": "",
            })

        pd.DataFrame(rows).to_csv(RESULT_DIR / f"{experiment['id']}_results.csv", index=False, encoding="utf-8-sig")
        pd.DataFrame(changed_rows).to_csv(RESULT_DIR / f"{experiment['id']}_changed_items.csv", index=False, encoding="utf-8-sig")

    summary_df = pd.DataFrame(summary_rows)
    changed_summary_df = pd.DataFrame(changed_summary_rows)

    summary_df.to_csv(RESULT_DIR / "mode_pruning_ablation_summary.csv", index=False, encoding="utf-8-sig")
    changed_summary_df.to_csv(RESULT_DIR / "mode_pruning_changed_items_summary.csv", index=False, encoding="utf-8-sig")

    report = make_markdown(summary_df, changed_summary_df, baseline_summary)
    (RESULT_DIR / "mode_pruning_ablation_report.md").write_text(report, encoding="utf-8")

    print(f"Baseline avg MASE: {baseline_summary['平均MASE']:.6f}")
    print(f"Experiments: {len(EXPERIMENTS)}")
    print(f"Output: {RESULT_DIR}")


if __name__ == "__main__":
    main()
