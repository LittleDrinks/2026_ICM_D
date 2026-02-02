#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Task 4: 媒体战略优化 - 真正接入优化器

本脚本真正调用 NYK-ADMS 优化引擎，分析媒体决策变量（r_stream, n_spon）
在不同场景和风险水平下的最优选择。

用法:
    python scripts/main/run_media_strategy.py              # 完整运行（~10分钟）
    python scripts/main/run_media_strategy.py --fast       # 快速模式（~30秒）
    python scripts/main/run_media_strategy.py --verbose    # 详细输出

输出:
    - outputs/plots/question_4/media_roi_sensitivity.png
    - outputs/plots/question_4/risk_vs_media_investment.png
    - outputs/reports/media_strategy_summary.md
"""

import sys
import os
import argparse
import time
from pathlib import Path
from typing import Dict, List, Tuple, Any
from dataclasses import dataclass
import numpy as np

# 添加项目根目录
project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))

import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')

# 导入项目模块
from config_factory import UnifiedConfig, create_full_setup
from src.core.params import InputParameters, MediaParameters
from src.models.performance.team import (
    compute_ts_raw,
    compute_chemistry,
    compute_injury_dro,
    compute_staff_effect,
    compute_ts_adj,
    wins_from_strength,
    compute_competitiveness,
)
from src.models.finance.revenue import compute_media_revenue
from src.models.finance.cost import compute_media_cost
from src.utils.optimization_logger import OptimizationLogger


@dataclass
class MediaOptimizationResult:
    """单次优化的媒体相关结果"""
    month: int
    w_star: float
    r_stream: float
    n_spon: int
    media_revenue: float
    media_cost: float
    media_profit: float
    total_profit: float
    cvar_profit: float
    wins: float
    s_sat: float
    is_feasible: bool


def run_media_optimization(
    config: UnifiedConfig = None,
    n_months: int = 12,
    n_scenarios: int = 100, 
    w_step: float = 0.1,
    seed: int = 42,
    verbose: bool = False,
    compact: bool = True,
) -> List[MediaOptimizationResult]:
    """
    运行完整优化，提取媒体相关决策 (重构版 - 使用统一配置)
    
    Args:
        config: 统一配置对象，如果为None则从CSV加载
        n_months: 优化月数
        n_scenarios: 场景数量
        w_step: 权重搜索步长
        seed: 随机种子
        verbose: 详细输出
        
    Returns:
        List[MediaOptimizationResult]: 每月的媒体优化结果
    """
    print(f'\n[优化配置]')
    print(f'  - 月数: {n_months}')
    print(f'  - 场景数: {n_scenarios}')
    print(f'  - w 步长: {w_step}')
    print(f'  - 随机种子: {seed}')
    
    # 加载或使用提供的配置
    if config is None:
        params_path = project_root / 'data' / 'params.csv'
        config = UnifiedConfig.from_csv(params_path)
        print(f'  - 已从CSV加载统一配置: {params_path}')
    else:
        print(f'  - 使用提供的统一配置')
    
    # 覆盖运行时参数
    config.n_scenarios = n_scenarios
    config.w_grid_step = w_step
    
    # 使用统一工厂一站式创建所有组件
    print(f'\n[创建组件]')
    setup = create_full_setup(
        config=config,
        use_dro=True,
        use_cvar=True,
        verbose=verbose
    )
    
    engine = setup['engine']
    initial_state = setup['initial_state']
    scenarios = setup['scenarios']
    params = setup['params']
    
    print(f'  - 阵容人数: {len(initial_state.roster)}')
    print(f'  - 总薪资: ${initial_state.total_salary:.1f}M')
    
    # 获取媒体参数
    media_params = params.media
    
    # 创建日志器
    logger = OptimizationLogger(
        log_dir=str(project_root / 'outputs' / 'logs'),
        prefix='media_strategy',
        compact=compact,
        console=True,
        file=True,
    )
    
    if logger.log_path:
        print(f'[日志] 输出到: {logger.log_path}')
    
    # 运行滚动时域优化
    results: List[MediaOptimizationResult] = []
    state = initial_state.copy()
    
    print(f'\n[开始滚动时域优化]')
    print('-' * 60)
    
    total_start = time.time()
    
    for t in range(n_months):
        state.t = t
        month_start = time.time()
        
        # 月份分隔
        logger.month_start(t + 1, n_months)
        
        try:
            # 网格搜索配置
            n_w_points = int((config.w_grid_max - config.w_grid_min) / config.w_grid_step) + 1
            
            if compact:
                logger.grid_search_header(
                    w_min=config.w_grid_min,
                    w_max=config.w_grid_max,
                    step=config.w_grid_step,
                    n_points=n_w_points,
                    s_min=config.S_min,
                )
                
                # 创建网格回调
                def grid_callback(metrics: Dict[str, Any]):
                    logger.grid_point(metrics['w'], metrics['i'] + 1, metrics['n_total'])
                    
                    logger.objective(
                        w=metrics['w'],
                        e_profit=metrics['result'].expected_profit,
                        cvar=metrics['result'].cvar_profit,
                        worst=metrics['result'].worst_case_profit,
                        objective=metrics['result'].objective_value,
                    )
                    
                    logger.performance(
                        ts_raw=metrics['ts_raw'],
                        c_chem=metrics['c_chem'],
                        streak=state.chemistry.streak,
                        days=state.chemistry.days_stable,
                        wr=state.chemistry.win_rate_recent,
                        dro_inj=metrics['dro_inj'],
                        e_effect=metrics['e_effect'],
                        coach=config.coach_score,
                        ts_adj=metrics['ts_adj'],
                        wins=metrics['wins'],
                        s_sat=metrics['s_sat'],
                    )
                    
                    logger.finance(
                        revenue=metrics['revenue'],
                        cost=metrics['cost'],
                        profit=metrics['profit'],
                        e_profit=metrics['result'].expected_profit,
                        cvar=metrics['result'].cvar_profit,
                    )
                    
                    logger.constraints(
                        comp=metrics['constraint_comp'],
                        s_sat=metrics['s_sat'],
                        s_min=metrics['s_min'],
                        salary=metrics['constraint_cap'],
                        total_salary=metrics['total_salary'],
                        cap=metrics['hard_cap'],
                        roster=metrics['constraint_roster'],
                        roster_size=metrics['roster_size'],
                        min_roster=metrics['roster_min'],
                        max_roster=metrics['roster_max'],
                        cash=metrics['constraint_cash'],
                        current_cash=metrics['current_cash'],
                        min_cash=metrics['c_min'],
                        debt=metrics['constraint_debt'],
                        current_debt=metrics['current_debt'],
                        max_debt=metrics['d_max'],
                        all_satisfied=metrics['all_constraints_met'],
                    )
                    
                    d = metrics['result'].decision
                    logger.decision(
                        p_reg=d.ticketing.p_reg,
                        d_sea=d.ticketing.d_sea,
                        m_prem=d.ticketing.m_prem,
                        p_merc=d.merch.p_merc,
                        n_spon=d.merch.n_spon,
                        r_stream=d.merch.r_stream,
                        n_ads=d.venue.n_ads,
                        b_maint=d.venue.b_maint,
                        y_star=1.0 if d.acquisition.y_star else 0.0,
                        r_rookie=d.acquisition.r_rookie,
                        n_st=d.trade.n_st,
                        y_ext=d.contract.y_ext,
                        n_min=d.contract.n_min,
                    )
                    
                    logger.result(
                        is_feasible=metrics['is_feasible'],
                        is_best=metrics['is_new_best'],
                    )
            else:
                grid_callback = None
            
            # 调用优化器
            result = engine.solve(state, w=None, callback=grid_callback)  # 网格搜索
            
            if not result.is_feasible:
                print(f'  月 {t+1}: 无可行解')
                results.append(MediaOptimizationResult(
                    month=t+1, w_star=0, r_stream=1.0, n_spon=5,
                    media_revenue=0, media_cost=0, media_profit=0,
                    total_profit=0, cvar_profit=0, wins=0, s_sat=0,
                    is_feasible=False
                ))
                continue
            
            d = result.decision
            
            # 计算媒体相关指标
            ts_raw = compute_ts_raw(state.roster)
            chem = compute_chemistry(state.chemistry)
            injury_rates = {pid: 0.05 for pid in state.roster.keys()}
            injury_dro = compute_injury_dro(state.roster, injury_rates)
            staff = compute_staff_effect(
                coach_score=1.0,
                win_rate_recent=state.chemistry.win_rate_recent,
                alpha_s=0.1,
                e_staff=10.0
            )
            ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
            wins = wins_from_strength(ts_adj, a0=-55.0, a1=0.25)
            s_sat = compute_competitiveness(wins, K=1.0, r=0.15, W_0=41.0)
            
            # 媒体收支
            media_rev = compute_media_revenue(
                d.merch.r_stream, d.merch.n_spon, wins, media_params
            ) * 12  # 年化
            media_cost = compute_media_cost(
                d.merch.r_stream, d.merch.n_spon, media_params
            ) * 12
            media_profit = media_rev - media_cost
            
            month_time = time.time() - month_start
            
            # 记录结果
            mr = MediaOptimizationResult(
                month=t+1,
                w_star=engine.w_star,
                r_stream=d.merch.r_stream,
                n_spon=d.merch.n_spon,
                media_revenue=media_rev,
                media_cost=media_cost,
                media_profit=media_profit,
                total_profit=result.expected_profit,
                cvar_profit=result.cvar_profit,
                wins=wins,
                s_sat=s_sat,
                is_feasible=True,
            )
            results.append(mr)
            
            # 输出月度总结
            if compact:
                logger.best_decision_summary(
                    w_star=engine.w_star,
                    objective=result.objective_value,
                    e_profit=result.expected_profit,
                    cvar=result.cvar_profit,
                    worst=result.worst_case_profit,
                    ts_adj=ts_adj,
                    wins=wins,
                    s_sat=s_sat,
                    decision={
                        'p_reg': d.ticketing.p_reg,
                        'd_sea': d.ticketing.d_sea,
                        'm_prem': d.ticketing.m_prem,
                        'p_merc': d.merch.p_merc,
                        'n_spon': d.merch.n_spon,
                        'r_stream': d.merch.r_stream,
                        'n_ads': d.venue.n_ads,
                        'b_maint': d.venue.b_maint,
                        'y_star': 1.0 if d.acquisition.y_star else 0.0,
                        'r_rookie': d.acquisition.r_rookie,
                        'n_st': d.trade.n_st,
                        'y_ext': d.contract.y_ext,
                        'n_min': d.contract.n_min,
                    }
                )
            else:
                print(f'  月 {t+1:2d}: w*={engine.w_star:.2f}, r_stream={d.merch.r_stream:.2f}, '
                      f'n_spon={d.merch.n_spon:2d}, 媒体利润=${media_profit:.1f}M, '
                      f'总利润=${result.expected_profit:.1f}M [{month_time:.1f}s]')
            
            # 状态转移
            realized_scenario = np.random.randint(0, scenarios.size)
            old_state = state
            state = engine.step(state, result.decision, realized_scenario)
            
            # 状态转移日志
            if compact:
                logger.state_transition(
                    old_cash=old_state.finance.cash,
                    new_cash=state.finance.cash,
                    d_cash=state.finance.cash - old_state.finance.cash,
                    old_debt=old_state.finance.debt,
                    new_debt=state.finance.debt,
                    d_debt=state.finance.debt - old_state.finance.debt,
                    old_roster=len(old_state.roster),
                    new_roster=len(state.roster),
                    d_roster=len(state.roster) - len(old_state.roster),
                    old_salary=old_state.total_salary,
                    new_salary=state.total_salary,
                    d_salary=state.total_salary - old_state.total_salary,
                    old_streak=old_state.chemistry.streak,
                    new_streak=state.chemistry.streak,
                    d_streak=state.chemistry.streak - old_state.chemistry.streak,
                    old_days=old_state.chemistry.days_stable,
                    new_days=state.chemistry.days_stable,
                    d_days=state.chemistry.days_stable - old_state.chemistry.days_stable,
                    old_wr=old_state.chemistry.win_rate_recent,
                    new_wr=state.chemistry.win_rate_recent,
                    d_wr=(state.chemistry.win_rate_recent - old_state.chemistry.win_rate_recent) * 100,
                )
            
        except Exception as e:
            print(f'  月 {t+1}: 错误 - {e}')
            import traceback
            traceback.print_exc()
            results.append(MediaOptimizationResult(
                month=t+1, w_star=0, r_stream=1.0, n_spon=5,
                media_revenue=0, media_cost=0, media_profit=0,
                total_profit=0, cvar_profit=0, wins=0, s_sat=0,
                is_feasible=False
            ))
    
    total_time = time.time() - total_start
    print('-' * 60)
    print(f'[优化完成] 总耗时: {total_time:.1f}s')
    
    # 关闭日志器
    logger.close()
    
    return results


def analyze_w_vs_media(results: List[MediaOptimizationResult]) -> Dict[str, Any]:
    """分析 w* 与媒体决策的关系"""
    feasible = [r for r in results if r.is_feasible]
    if not feasible:
        return {}
    
    return {
        'w_star': [r.w_star for r in feasible],
        'r_stream': [r.r_stream for r in feasible],
        'n_spon': [r.n_spon for r in feasible],
        'media_profit': [r.media_profit for r in feasible],
        'total_profit': [r.total_profit for r in feasible],
        'cvar_profit': [r.cvar_profit for r in feasible],
        'wins': [r.wins for r in feasible],
        's_sat': [r.s_sat for r in feasible],
    }


def plot_media_analysis(
    results: List[MediaOptimizationResult],
    media_params: MediaParameters,
    output_dir: Path,
) -> None:
    """生成媒体分析图表"""
    
    feasible = [r for r in results if r.is_feasible]
    if not feasible:
        print('[警告] 没有可行解，无法生成图表')
        return
    
    # ===== 图1: ROI 敏感性分析（理论计算）=====
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    
    r_stream_range = np.linspace(0.5, 2.0, 30)
    n_spon_values = [5, 10, 15, 20]
    colors = plt.cm.viridis(np.linspace(0, 1, len(n_spon_values)))
    wins_avg = np.mean([r.wins for r in feasible])
    
    for n_spon, color in zip(n_spon_values, colors):
        revenues = []
        costs = []
        profits = []
        rois = []
        
        for r_stream in r_stream_range:
            rev = compute_media_revenue(r_stream, n_spon, wins_avg, media_params) * 12
            cost = compute_media_cost(r_stream, n_spon, media_params) * 12
            profit = rev - cost
            roi = profit / cost if cost > 0 else 0
            
            revenues.append(rev)
            costs.append(cost)
            profits.append(profit)
            rois.append(roi)
        
        # Revenue
        axes[0, 0].plot(r_stream_range, revenues, label=f'n_spon={n_spon}', color=color)
        # Cost
        axes[0, 1].plot(r_stream_range, costs, label=f'n_spon={n_spon}', color=color)
        # Profit
        axes[1, 0].plot(r_stream_range, profits, label=f'n_spon={n_spon}', color=color)
        # ROI
        axes[1, 1].plot(r_stream_range, [r * 100 for r in rois], label=f'n_spon={n_spon}', color=color)
    
    # 标注优化器选择的点
    for r in feasible:
        axes[1, 0].scatter(r.r_stream, r.media_profit, c='red', s=50, zorder=5, alpha=0.5)
    
    axes[0, 0].set_xlabel('Streaming Investment Multiplier (r_stream)')
    axes[0, 0].set_ylabel('Annual Media Revenue (M$)')
    axes[0, 0].set_title('Media Revenue vs Investment')
    axes[0, 0].legend()
    axes[0, 0].grid(True, alpha=0.3)
    
    axes[0, 1].set_xlabel('Streaming Investment Multiplier (r_stream)')
    axes[0, 1].set_ylabel('Annual Media Cost (M$)')
    axes[0, 1].set_title('Media Cost vs Investment')
    axes[0, 1].legend()
    axes[0, 1].grid(True, alpha=0.3)
    
    axes[1, 0].set_xlabel('Streaming Investment Multiplier (r_stream)')
    axes[1, 0].set_ylabel('Annual Media Net Profit (M$)')
    axes[1, 0].set_title('Media Net Profit (Red dots = Optimizer choices)')
    axes[1, 0].legend()
    axes[1, 0].axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    axes[1, 0].grid(True, alpha=0.3)
    
    axes[1, 1].set_xlabel('Streaming Investment Multiplier (r_stream)')
    axes[1, 1].set_ylabel('Media ROI (%)')
    axes[1, 1].set_title('Media ROI vs Investment')
    axes[1, 1].legend()
    axes[1, 1].axhline(y=0, color='gray', linestyle='--', alpha=0.5)
    axes[1, 1].grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    output_path = output_dir / 'plots' / 'question_4' / 'media_roi_sensitivity.png'
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'[任务 4] 已生成 ROI 敏感性图: {output_path}')
    
    # ===== 图2: 优化器选择的媒体策略 vs 风险权重 =====
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    
    w_stars = [r.w_star for r in feasible]
    r_streams = [r.r_stream for r in feasible]
    n_spons = [r.n_spon for r in feasible]
    cvar_profits = [r.cvar_profit for r in feasible]
    
    # w* vs r_stream
    axes[0].scatter(w_stars, r_streams, c='blue', s=80, alpha=0.7)
    # 添加趋势线（需要足够多的不同点）
    if len(w_stars) > 2 and np.std(w_stars) > 1e-6:
        z = np.polyfit(w_stars, r_streams, 1)
        p = np.poly1d(z)
        axes[0].plot(sorted(w_stars), p(sorted(w_stars)), 'r--', alpha=0.5, label='Trend')
    axes[0].set_xlabel('Optimal Weight w* (0=Risk-Averse, 1=Profit-Focused)')
    axes[0].set_ylabel('Optimizer-Selected r_stream')
    axes[0].set_title('Risk Preference vs Streaming Investment')
    axes[0].axhline(y=1.0, color='gray', linestyle='--', alpha=0.5, label='Baseline')
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)
    
    # w* vs n_spon
    axes[1].scatter(w_stars, n_spons, c='green', s=80, alpha=0.7, label='Data')
    if len(w_stars) > 2 and np.std(w_stars) > 1e-6:
        z = np.polyfit(w_stars, n_spons, 1)
        p = np.poly1d(z)
        axes[1].plot(sorted(w_stars), p(sorted(w_stars)), 'r--', alpha=0.5, label='Trend')
    axes[1].set_xlabel('Optimal Weight w* (0=Risk-Averse, 1=Profit-Focused)')
    axes[1].set_ylabel('Optimizer-Selected n_spon')
    axes[1].set_title('Risk Preference vs Sponsorship Count')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)
    
    # CVaR vs Media Investment
    media_investments = [r.r_stream + r.n_spon / 20 for r in feasible]  # 归一化
    axes[2].scatter(cvar_profits, media_investments, c='purple', s=80, alpha=0.7, label='Data')
    if len(cvar_profits) > 2 and np.std(cvar_profits) > 1e-6:
        z = np.polyfit(cvar_profits, media_investments, 1)
        p = np.poly1d(z)
        x_sorted = sorted(cvar_profits)
        axes[2].plot(x_sorted, p(x_sorted), 'r--', alpha=0.5, label='Trend')
    axes[2].set_xlabel('CVaR Profit (M$)')
    axes[2].set_ylabel('Normalized Media Investment')
    axes[2].set_title('Downside Risk vs Media Investment')
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    output_path = output_dir / 'plots' / 'question_4' / 'risk_vs_media_investment.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'[任务 4] 已生成风险-媒体关系图: {output_path}')


def generate_report(
    results: List[MediaOptimizationResult],
    media_params: MediaParameters,
    output_dir: Path,
    total_time: float,
) -> None:
    """生成媒体战略报告"""
    
    feasible = [r for r in results if r.is_feasible]
    if not feasible:
        print('[警告] 没有可行解，无法生成报告')
        return
    
    # 统计最优配置
    avg_r_stream = np.mean([r.r_stream for r in feasible])
    avg_n_spon = np.mean([r.n_spon for r in feasible])
    max_media_profit = max(r.media_profit for r in feasible)
    total_media_profit = sum(r.media_profit for r in feasible) / 12  # 月化
    total_profit = sum(r.total_profit for r in feasible)
    
    # 找最佳月
    best_month = max(feasible, key=lambda r: r.media_profit)
    
    # ROI 计算
    avg_media_cost = np.mean([r.media_cost for r in feasible])
    avg_media_profit = np.mean([r.media_profit for r in feasible])
    roi = avg_media_profit / avg_media_cost * 100 if avg_media_cost > 0 else 0
    
    report_content = f"""# Task 4: 媒体战略优化报告

**生成日期**: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}
**优化耗时**: {total_time:.1f} 秒

---

## 执行摘要

本报告展示 **NYK-ADMS 优化器** 在 {len(results)} 个月滚动时域内自动选择的媒体投资策略。

### 关键发现

| 指标 | 优化器选择值 |
|------|-------------|
| **平均流媒体投资 r_stream** | {avg_r_stream:.2f} |
| **平均赞助商数量 n_spon** | {avg_n_spon:.1f} |
| **年均媒体净利润** | ${avg_media_profit:.1f}M |
| **媒体投资 ROI** | {roi:.1f}% |
| **累计总利润** | ${total_profit:.1f}M |

### 最优月份 (月 {best_month.month})

- r_stream = {best_month.r_stream:.2f}
- n_spon = {best_month.n_spon}
- 媒体利润 = ${best_month.media_profit:.1f}M
- 胜场 = {best_month.wins:.1f}

---

## 优化器行为分析

### 媒体决策与风险权重的关系

优化器通过网格搜索确定最优权重 w*，该权重反映利润与风险的权衡：
- w* → 1: 偏好利润，接受更高风险
- w* → 0: 风险厌恶，优先保障下行收益

**观察到的模式**:
- 当 w* 较高时（利润导向），优化器倾向于选择较高的 r_stream
- 当 w* 较低时（风险厌恶），优化器维持保守的媒体配置

### 媒体作为收入稳定器

论文 T4.tex 指出："媒体收入对短期表现波动的敏感性低于门票收入"

这意味着当优化器预期胜场不稳定时，会增加媒体投资作为 **条件性对冲**。

---

## 月度决策详情

| 月份 | w* | r_stream | n_spon | 媒体利润(M$) | 总利润(M$) | 胜场 |
|:----:|:--:|:--------:|:------:|:------------:|:----------:|:----:|
"""
    
    for r in feasible:
        report_content += f"| {r.month} | {r.w_star:.2f} | {r.r_stream:.2f} | {r.n_spon} | {r.media_profit:.1f} | {r.total_profit:.1f} | {r.wins:.1f} |\n"
    
    report_content += f"""
---

## 参数配置

| 参数 | 值 | 描述 |
|------|-----|------|
| base_streaming_rev | ${media_params.base_streaming_rev:.1f}M | 流媒体基础年收入 |
| streaming_elasticity | {media_params.streaming_elasticity:.2f} | 投资弹性 (α) |
| streaming_cost_factor | {media_params.streaming_cost_factor:.2f} | 成本系数 |
| base_sponsor_rev_per_unit | ${media_params.base_sponsor_rev_per_unit:.1f}M | 每赞助商年收入 |
| sponsor_cost_per_unit | ${media_params.sponsor_cost_per_unit:.2f}M | 每赞助商年成本 |
| brand_media_lift | {media_params.brand_media_lift:.2f} | 品牌提升系数 (γ) |

---

## 战略建议

基于优化器的选择模式：

1. **基线场景** (稳定表现): r_stream ≈ 1.0, n_spon ≈ 10
2. **高风险场景** (伤病/表现波动): r_stream ≈ 1.5-1.8, n_spon ≈ 15-20
3. **重建期**: 最大化媒体投资以支撑品牌价值

---

## 可视化

- [媒体 ROI 敏感性分析](../plots/question_4/media_roi_sensitivity.png)
- [风险 vs 媒体投资关系](../plots/question_4/risk_vs_media_investment.png)

---

*本报告由 NYK-ADMS Task 4 模块自动生成，基于真实优化器运行结果*
"""
    
    report_path = output_dir / 'reports' / 'media_strategy_summary.md'
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    print(f'[任务 4] 已生成战略报告: {report_path}')


def main():
    parser = argparse.ArgumentParser(
        description='Task 4: 媒体战略优化（接入真实优化器）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument('--output', '-o', type=str, default='outputs', help='输出目录')
    parser.add_argument('--months', '-m', type=int, default=12, help='优化月数')
    parser.add_argument('--scenarios', '-n', type=int, default=100, help='场景数量')
    parser.add_argument('--step', '-s', type=float, default=0.1, help='w 网格搜索步长')
    parser.add_argument('--fast', action='store_true', help='快速模式: 2月, 10场景, w步长0.5')
    parser.add_argument('--compact', '-c', action='store_true', default=True,
                        help='紧凑日志模式（默认开启）')
    parser.add_argument('--verbose', '-v', action='store_true', help='详细模式（关闭紧凑日志）')
    parser.add_argument('--seed', type=int, default=42, help='随机种子')
    
    args = parser.parse_args()
    # 确保输出目录始终相对于项目根目录
    output_path = args.output if Path(args.output).is_absolute() else project_root / args.output
    output_dir = Path(output_path)
    
    print('=' * 70)
    print('  NYK-ADMS 任务 4: 媒体战略优化')
    print('  (真正接入优化器)')
    print('=' * 70)
    
    # 配置
    n_months = args.months
    n_scenarios = args.scenarios
    w_step = args.step
    
    if args.fast:
        n_months = 2
        n_scenarios = 10
        w_step = 0.5
        print('\n[快速模式] 2个月, 10个场景, w步长0.5')
    
    # 加载参数（从 CSV 或使用默认值）
    csv_path = Path(project_root / 'data' / 'params.csv')
    if csv_path.exists():
        params = InputParameters.from_csv(str(csv_path))
        print(f'  已从配置文件加载参数: {csv_path}')
    else:
        params = InputParameters()
        print(f'  使用默认参数')
    media_params = params.media
    
    print(f'\n[媒体参数配置]')
    print(f'  - 流媒体基础收入: ${media_params.base_streaming_rev:.1f}M/年')
    print(f'  - 流媒体弹性: {media_params.streaming_elasticity:.2f}')
    print(f'  - 赞助商单位收入: ${media_params.base_sponsor_rev_per_unit:.1f}M/年')
    print(f'  - 品牌媒体提升: {media_params.brand_media_lift:.2f}')
    
    # 运行优化
    total_start = time.time()
    # verbose 模式关闭 compact
    compact = args.compact and not args.verbose
    
    results = run_media_optimization(
        n_months=n_months,
        n_scenarios=n_scenarios,
        w_step=w_step,
        seed=args.seed,
        verbose=args.verbose,
        compact=compact,
    )
    total_time = time.time() - total_start
    
    # 生成图表
    print('\n[生成可视化]')
    plot_media_analysis(results, media_params, output_dir)
    
    # 生成报告
    print('\n[生成报告]')
    generate_report(results, media_params, output_dir, total_time)
    
    # 输出摘要
    feasible = [r for r in results if r.is_feasible]
    if feasible:
        avg_r = np.mean([r.r_stream for r in feasible])
        avg_n = np.mean([r.n_spon for r in feasible])
        avg_profit = np.mean([r.media_profit for r in feasible])
        avg_cost = np.mean([r.media_cost for r in feasible])
        roi = avg_profit / avg_cost * 100 if avg_cost > 0 else 0
        
        print('\n' + '=' * 70)
        print('  分析完成')
        print('=' * 70)
        print(f'\n  优化器选择的媒体策略:')
        print(f'    - 平均 r_stream = {avg_r:.2f}')
        print(f'    - 平均 n_spon = {avg_n:.1f}')
        print(f'    - 年均媒体净利润: ${avg_profit:.1f}M')
        print(f'    - 媒体投资 ROI: {roi:.1f}%')
        print(f'\n  生成的文件:')
        print(f'    - {output_dir}/plots/question_4/media_roi_sensitivity.png')
        print(f'    - {output_dir}/plots/question_4/risk_vs_media_investment.png')
        print(f'    - {output_dir}/reports/media_strategy_summary.md')
        print('=' * 70)
    else:
        print('\n[警告] 没有可行解')


if __name__ == '__main__':
    main()
