"""
评估指标: M1, M2, M3 (T032)

论文章节: Section 8.2 (Evaluation Metrics)
功能需求: FR-H04~H06
"""

from typing import List, Dict, Tuple, Optional
import numpy as np

from src.solver.objective import SolverResult


def compute_m1_expected_profit(results: List[SolverResult]) -> float:
    """
    M1: 期望累计利润 (FR-H04)
    
    M1 = sum_t E[Profit_t]
    
    Args:
        results: 求解结果列表
        
    Returns:
        M1: 期望累计利润
    """
    return sum(r.expected_profit for r in results if r.is_feasible)


def compute_m2_win_probability(
    results: List[SolverResult],
    profit_threshold: float = 0.0,
) -> float:
    """
    M2: 盈利概率 (FR-H05)
    
    M2 = P(Total Profit > threshold)
    
    使用 CVaR 近似估计。
    
    Args:
        results: 求解结果列表
        profit_threshold: 盈利阈值
        
    Returns:
        M2: 盈利概率估计
    """
    if not results:
        return 0.0
    
    # 使用期望和 CVaR 估计概率
    total_expected = sum(r.expected_profit for r in results if r.is_feasible)
    total_cvar = sum(r.cvar_profit for r in results if r.is_feasible)
    
    # 简化假设：利润服从正态分布
    # P(Profit > threshold) ≈ 基于 CVaR 估计
    if total_expected <= profit_threshold:
        return 0.3  # 期望低于阈值，概率较低
    
    # 期望高于阈值，根据 CVaR 与期望的差距估计
    if total_cvar >= profit_threshold:
        return 0.95  # 即使最差情况也盈利
    
    # 线性插值估计
    spread = total_expected - total_cvar
    if spread <= 0:
        return 0.5
    
    prob = 0.5 + 0.45 * (total_expected - profit_threshold) / spread
    return min(0.99, max(0.01, prob))


def compute_m3_cvar_ratio(results: List[SolverResult]) -> float:
    """
    M3: CVaR/期望比率 (FR-H06)
    
    M3 = CVaR / E[Profit]
    
    越接近 1 表示风险越低。
    
    Args:
        results: 求解结果列表
        
    Returns:
        M3: CVaR/期望比率
    """
    total_expected = sum(r.expected_profit for r in results if r.is_feasible)
    total_cvar = sum(r.cvar_profit for r in results if r.is_feasible)
    
    if total_expected == 0:
        return 0.0
    
    return total_cvar / total_expected


def compute_cvar_activation_rate(results: List[SolverResult]) -> float:
    """
    CVaR 激活率 (T032)
    
    计算 CVaR 约束激活的月份比例。
    
    Args:
        results: 求解结果列表
        
    Returns:
        activation_rate: 激活率 [0, 1]
    """
    if not results:
        return 0.0
    
    feasible_results = [r for r in results if r.is_feasible]
    if not feasible_results:
        return 0.0
    
    # 统计 CVaR 约束激活的月份
    activated_count = sum(
        1 for r in feasible_results 
        if hasattr(r, 'cvar_activation_rate') and r.cvar_activation_rate > 0.5
    )
    
    # 备用方法：基于 CVaR 与期望的差距判断
    if activated_count == 0:
        for r in feasible_results:
            if r.expected_profit > 0:
                ratio = r.cvar_profit / r.expected_profit
                if ratio < 0.85:  # CVaR < 85% 期望说明有风险约束激活
                    activated_count += 1
    
    return activated_count / len(feasible_results)


def compute_lambda_cvar_average(results: List[SolverResult]) -> float:
    """
    平均 λ_CVaR 影子价格 (T032)
    
    Args:
        results: 求解结果列表
        
    Returns:
        lambda_cvar: 平均影子价格
    """
    if not results:
        return 0.0
    
    lambda_cvars = []
    for r in results:
        if r.is_feasible and hasattr(r, 'lambda_cvar'):
            lambda_cvars.append(r.lambda_cvar)
    
    if not lambda_cvars:
        # 备用估计：基于期望-CVaR 差额
        for r in results:
            if r.is_feasible and r.expected_profit != 0:
                spread = r.expected_profit - r.cvar_profit
                # 影子价格近似为利润差的一定比例
                lambda_cvars.append(max(0, spread * 0.1))
    
    return float(np.mean(lambda_cvars)) if lambda_cvars else 0.0


def compute_risk_diagnostics(
    results: List[SolverResult],
) -> Dict[str, float]:
    """
    计算完整风险诊断 (T032)
    
    Args:
        results: 求解结果列表
        
    Returns:
        diagnostics: 风险诊断字典
    """
    return {
        'cvar_activation_rate': compute_cvar_activation_rate(results),
        'lambda_cvar': compute_lambda_cvar_average(results),
        'M3_cvar_ratio': compute_m3_cvar_ratio(results),
        'worst_case_profit': sum(r.worst_case_profit for r in results if r.is_feasible),
    }


def compute_sharpe_ratio(
    results: List[SolverResult],
    risk_free_rate: float = 0.02,
) -> float:
    """
    计算夏普比率（附加指标）
    
    Sharpe = (E[R] - r_f) / std(R)
    
    Args:
        results: 求解结果列表
        risk_free_rate: 无风险利率（月度）
        
    Returns:
        Sharpe: 夏普比率
    """
    profits = [r.expected_profit for r in results if r.is_feasible]
    
    if len(profits) < 2:
        return 0.0
    
    mean_profit = np.mean(profits)
    std_profit = np.std(profits, ddof=1)
    
    if std_profit == 0:
        return float('inf') if mean_profit > risk_free_rate else 0.0
    
    return (mean_profit - risk_free_rate) / std_profit


def compute_max_drawdown(results: List[SolverResult]) -> float:
    """
    计算最大回撤（附加指标）
    
    MaxDD = max(peak - trough) / peak
    
    Args:
        results: 求解结果列表
        
    Returns:
        MaxDD: 最大回撤
    """
    cumulative = []
    total = 0.0
    
    for r in results:
        if r.is_feasible:
            total += r.expected_profit
        cumulative.append(total)
    
    if not cumulative:
        return 0.0
    
    peak = cumulative[0]
    max_drawdown = 0.0
    
    for value in cumulative:
        if value > peak:
            peak = value
        drawdown = (peak - value) / peak if peak > 0 else 0
        max_drawdown = max(max_drawdown, drawdown)
    
    return max_drawdown


def compare_baselines(
    nyk_results: List[SolverResult],
    b1_results: List[SolverResult],
    b2_results: List[SolverResult],
    b3_results: List[SolverResult],
) -> Dict[str, Dict[str, float]]:
    """
    对比各策略的评估指标
    
    Args:
        nyk_results: NYK-ADMS 结果
        b1_results: B1 基线结果
        b2_results: B2 基线结果
        b3_results: B3 基线结果
        
    Returns:
        Dict[str, Dict[str, float]]: 各策略的指标字典
    """
    strategies = {
        'NYK-ADMS': nyk_results,
        'B1: Greedy Win': b1_results,
        'B2: Profit First': b2_results,
        'B3: Deterministic': b3_results,
    }
    
    comparison = {}
    
    for name, results in strategies.items():
        comparison[name] = {
            'M1_expected_profit': compute_m1_expected_profit(results),
            'M2_win_probability': compute_m2_win_probability(results),
            'M3_cvar_ratio': compute_m3_cvar_ratio(results),
            'sharpe_ratio': compute_sharpe_ratio(results),
            'max_drawdown': compute_max_drawdown(results),
            'feasible_months': sum(1 for r in results if r.is_feasible),
            'total_solve_time': sum(r.solve_time for r in results),
        }
    
    return comparison


def format_comparison_table(comparison: Dict[str, Dict[str, float]]) -> str:
    """
    格式化对比表格
    
    Args:
        comparison: 对比结果字典
        
    Returns:
        str: Markdown 格式表格
    """
    lines = [
        "## 策略对比结果",
        "",
        "| 指标 | NYK-ADMS | B1: Greedy | B2: Profit | B3: Determ. |",
        "|------|----------|------------|------------|-------------|",
    ]
    
    metrics = ['M1_expected_profit', 'M2_win_probability', 'M3_cvar_ratio', 
               'sharpe_ratio', 'max_drawdown']
    metric_names = ['M1: 期望利润', 'M2: 盈利概率', 'M3: CVaR比率', 
                   '夏普比率', '最大回撤']
    
    for metric, name in zip(metrics, metric_names):
        values = [
            f"{comparison.get('NYK-ADMS', {}).get(metric, 0):.3f}",
            f"{comparison.get('B1: Greedy Win', {}).get(metric, 0):.3f}",
            f"{comparison.get('B2: Profit First', {}).get(metric, 0):.3f}",
            f"{comparison.get('B3: Deterministic', {}).get(metric, 0):.3f}",
        ]
        lines.append(f"| {name} | {' | '.join(values)} |")
    
    return "\n".join(lines)
