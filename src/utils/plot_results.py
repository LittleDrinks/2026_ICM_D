#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS 结果绘图模块

为三个问题生成标准化图表。
"""

import os
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import List, Dict, Any

# 设置中文字体和样式
plt.rcParams.update({
    'font.size': 10,
    'axes.titlesize': 12,
    'axes.labelsize': 10,
    'figure.figsize': (8, 5),
    'figure.dpi': 150,
    'savefig.dpi': 150,
    'savefig.bbox': 'tight',
})

try:
    plt.style.use("seaborn-v0_8-whitegrid")
except:
    pass


def ensure_dir(path: str):
    """确保目录存在"""
    Path(path).mkdir(parents=True, exist_ok=True)


def plot_profit_trajectory(results: List, output_dir: str, title: str = "Expected Profit"):
    """
    绘制利润轨迹图
    
    对应论文 Eq.21: Profit_t = Rev_t - Cost_t
    """
    ensure_dir(output_dir)
    
    months = []
    profits = []
    cvars = []
    
    for i, r in enumerate(results):
        if r.is_feasible:
            months.append(i + 1)
            profits.append(r.expected_profit)
            cvars.append(r.cvar_profit)
    
    if not months:
        return None
    
    fig, ax = plt.subplots(figsize=(8, 5))
    
    ax.fill_between(months, cvars, profits, alpha=0.3, color='blue', label='Risk Range (CVaR to E[Profit])')
    ax.plot(months, profits, 'b-o', linewidth=2, markersize=6, label='E[Profit]')
    ax.plot(months, cvars, 'r--s', linewidth=1.5, markersize=5, label='CVaR (95%)')
    
    ax.axhline(y=0, color='gray', linestyle=':', alpha=0.5)
    ax.set_xlabel('Month')
    ax.set_ylabel('Profit ($M)')
    ax.set_title(title)
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)
    
    path = os.path.join(output_dir, 'profit_trajectory.png')
    fig.savefig(path)
    plt.close(fig)
    
    return path


def plot_decision_radar(results: List, output_dir: str, title: str = "Decision Summary"):
    """
    绘制决策雷达图
    
    对应论文 Section 5: 6个决策模块
    """
    ensure_dir(output_dir)
    
    if not results or not any(r.is_feasible for r in results):
        return None
    
    # 汇总决策
    feasible = [r for r in results if r.is_feasible]
    
    # 提取平均值
    avg_p_reg = np.mean([r.decision.ticketing.p_reg for r in feasible])
    avg_n_spon = np.mean([r.decision.merch.n_spon for r in feasible]) / 20  # 归一化
    avg_y_star = np.mean([1 if r.decision.acquisition.y_star else 0 for r in feasible])
    avg_r_rookie = np.mean([r.decision.acquisition.r_rookie for r in feasible])
    avg_n_st = np.mean([r.decision.trade.n_st for r in feasible]) / 5  # 归一化
    avg_n_min = np.mean([r.decision.contract.n_min for r in feasible]) / 10  # 归一化
    
    categories = ['Ticket Price', 'Sponsors', 'Star Acq', 'Rookie Inv', 'Trades', 'Min Contracts']
    values = [avg_p_reg / 2, avg_n_spon, avg_y_star, avg_r_rookie, avg_n_st, avg_n_min]
    
    # 闭合雷达图
    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
    values = values + [values[0]]
    angles = angles + [angles[0]]
    categories = categories + [categories[0]]
    
    fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
    ax.fill(angles, values, alpha=0.25, color='blue')
    ax.plot(angles, values, 'b-o', linewidth=2)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories[:-1])
    ax.set_ylim(0, 1)
    ax.set_title(title)
    
    path = os.path.join(output_dir, 'decision_radar.png')
    fig.savefig(path)
    plt.close(fig)
    
    return path


def plot_w_sensitivity(w_values: List[float], objectives: List[float], output_dir: str):
    """
    绘制权重敏感性分析
    
    对应论文 Eq.w_calib: w* 的网格搜索
    """
    ensure_dir(output_dir)
    
    if not w_values or len(w_values) < 2:
        return None
    
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(w_values, objectives, 'b-o', linewidth=2, markersize=8)
    
    best_idx = np.argmax(objectives)
    ax.scatter([w_values[best_idx]], [objectives[best_idx]], 
               color='red', s=150, zorder=5, label=f'Optimal w*={w_values[best_idx]:.2f}')
    
    ax.set_xlabel('Weight w (Profit vs Performance)')
    ax.set_ylabel('Objective J')
    ax.set_title('Risk-Return Trade-off (w* Calibration)')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    path = os.path.join(output_dir, 'w_sensitivity.png')
    fig.savefig(path)
    plt.close(fig)
    
    return path


def plot_expansion_comparison(base_profits: List[float], exp_profits: List[float], output_dir: str):
    """
    绘制扩军前后对比
    
    对应 T3.tex: Task 3 Expansion Shock
    """
    ensure_dir(output_dir)
    
    months = list(range(1, len(base_profits) + 1))
    
    fig, ax = plt.subplots(figsize=(8, 5))
    
    width = 0.35
    x = np.arange(len(months))
    
    ax.bar(x - width/2, base_profits, width, label='Baseline (30 teams)', color='steelblue')
    ax.bar(x + width/2, exp_profits, width, label='Expansion (32 teams)', color='coral')
    
    ax.set_xlabel('Month')
    ax.set_ylabel('Expected Profit ($M)')
    ax.set_title('Expansion Impact on Profit')
    ax.set_xticks(x)
    ax.set_xticklabels(months)
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')
    
    path = os.path.join(output_dir, 'expansion_comparison.png')
    fig.savefig(path)
    plt.close(fig)
    
    return path


def plot_acquisition_summary(results: List, output_dir: str):
    """
    绘制引援策略摘要
    
    对应 T1.tex Section 5: 决策变量 x_acq, x_trade, x_cont
    """
    ensure_dir(output_dir)
    
    if not results:
        return None
    
    feasible = [r for r in results if r.is_feasible]
    if not feasible:
        return None
    
    months = list(range(1, len(feasible) + 1))
    
    y_star = [1 if r.decision.acquisition.y_star else 0 for r in feasible]
    r_rookie = [r.decision.acquisition.r_rookie for r in feasible]
    n_st = [r.decision.trade.n_st for r in feasible]
    
    fig, axes = plt.subplots(3, 1, figsize=(8, 8), sharex=True)
    
    # Star acquisition
    axes[0].bar(months, y_star, color='gold', edgecolor='black')
    axes[0].set_ylabel('Star Acquisition')
    axes[0].set_ylim(0, 1.2)
    axes[0].set_title('Acquisition Strategy Over Time')
    
    # Rookie investment
    axes[1].bar(months, r_rookie, color='green', alpha=0.7)
    axes[1].set_ylabel('Rookie Investment %')
    axes[1].set_ylim(0, 1)
    
    # Trades
    axes[2].bar(months, n_st, color='purple', alpha=0.7)
    axes[2].set_ylabel('Short-term Trades')
    axes[2].set_xlabel('Month')
    
    plt.tight_layout()
    
    path = os.path.join(output_dir, 'acquisition_summary.png')
    fig.savefig(path)
    plt.close(fig)
    
    return path


def generate_plots_for_results(results: List, output_dir: str, problem_name: str = "Q1"):
    """
    为结果生成所有相关图表
    
    Returns:
        dict: 图表路径映射
    """
    plots = {}
    
    # 利润轨迹
    path = plot_profit_trajectory(results, output_dir, f"{problem_name}: Profit Trajectory")
    if path:
        plots['profit_trajectory'] = path
    
    # 决策雷达图
    path = plot_decision_radar(results, output_dir, f"{problem_name}: Decision Summary")
    if path:
        plots['decision_radar'] = path
    
    # 引援摘要(仅Q2)
    if 'Q2' in problem_name or 'Acquisition' in problem_name:
        path = plot_acquisition_summary(results, output_dir)
        if path:
            plots['acquisition_summary'] = path
    
    return plots


def generate_markdown_report(all_plots: Dict[str, Dict[str, str]], output_path: str):
    """
    生成 Markdown 报告
    """
    ensure_dir(os.path.dirname(output_path))
    
    lines = [
        "# NYK-ADMS 优化结果报告",
        "",
        "## 概述",
        "本报告展示 NYK-ADMS 决策引擎在三个问题上的优化结果。",
        "",
    ]
    
    # Q1
    if 'Q1' in all_plots:
        lines.extend([
            "## Problem 1: 基础决策优化",
            "",
            "**目标**: 最大化 10 年期望利润 + 终值，满足竞争力约束 (S_min=0.48)",
            "",
        ])
        for name, path in all_plots['Q1'].items():
            rel_path = os.path.relpath(path, os.path.dirname(output_path))
            if 'profit' in name:
                lines.extend([
                    "### 利润轨迹",
                    f"![Profit]({rel_path})",
                    "",
                    "- **蓝线**: 期望利润 E[Profit]",
                    "- **红线**: CVaR (95% 尾部风险)",
                    "- **阴影**: 风险范围",
                    "",
                ])
            elif 'radar' in name:
                lines.extend([
                    "### 决策分布",
                    f"![Radar]({rel_path})",
                    "",
                    "显示 6 个决策模块的平均取值（归一化到 0-1）",
                    "",
                ])
    
    # Q2
    if 'Q2' in all_plots:
        lines.extend([
            "## Problem 2: 球员获取策略",
            "",
            "**目标**: 优化引援、交易、续约决策",
            "",
        ])
        for name, path in all_plots['Q2'].items():
            rel_path = os.path.relpath(path, os.path.dirname(output_path))
            if 'acquisition' in name:
                lines.extend([
                    "### 引援策略",
                    f"![Acquisition]({rel_path})",
                    "",
                    "- **y_star**: 是否引进球星 (0/1)",
                    "- **r_rookie**: 新秀投入比例",
                    "- **n_st**: 短期交易数量",
                    "",
                ])
            elif 'profit' in name:
                lines.extend([
                    "### 利润轨迹",
                    f"![Profit]({rel_path})",
                    "",
                ])
    
    # Q3
    if 'Q3' in all_plots:
        lines.extend([
            "## Problem 3: 扩军影响",
            "",
            "**目标**: 模拟 NBA 扩军 (30→32队) 对尼克斯的影响",
            "",
            "扩军带来:",
            "- 差旅成本增加 (~$144M/年)",
            "- 竞争密度上升 (+6.7%)",
            "- 选秀风险 (8%/年)",
            "",
        ])
        for name, path in all_plots['Q3'].items():
            rel_path = os.path.relpath(path, os.path.dirname(output_path))
            if 'profit' in name:
                lines.extend([
                    "### 扩军后利润",
                    f"![Profit]({rel_path})",
                    "",
                ])
            elif 'radar' in name:
                lines.extend([
                    "### 决策调整",
                    f"![Radar]({rel_path})",
                    "",
                ])
    
    lines.extend([
        "---",
        "*Generated by NYK-ADMS Decision Engine*",
    ])
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    return output_path
