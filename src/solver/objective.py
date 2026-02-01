"""
目标函数和求解结果

论文章节: Section 6 (Objective Function)
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import numpy as np

from src.core.state import State
from src.core.types import Decision, SolverStatus
from src.core.params import FixedParameters, ConfigurableParameters
from src.scenarios.generator import ScenarioSet, ScenarioParameters
from src.models.finance import compute_profit, compute_terminal_value
from src.models.performance import (
    compute_ts_raw,
    compute_chemistry,
    compute_injury_dro,
    compute_staff_effect,
    compute_ts_adj,
    wins_from_strength,
)


@dataclass
class SolverResult:
    """
    单月优化求解结果
    
    Attributes:
        t: 月份
        status: 求解状态
        decision: 最优决策
        objective_value: 目标函数值
        iterations: 迭代次数
        solve_time: 求解时间 (秒)
        gap: 最优性间隙
        worst_case_profit: 最差场景利润
        expected_profit: 期望利润
        cvar_profit: CVaR 利润
    """
    t: int
    status: SolverStatus
    
    # 最优解
    decision: Decision
    objective_value: float
    
    # 诊断信息
    iterations: int = 0
    solve_time: float = 0.0
    gap: float = 0.0
    
    # 场景分析
    worst_case_profit: float = 0.0
    expected_profit: float = 0.0
    cvar_profit: float = 0.0
    
    # 约束违反
    constraint_violations: Dict[str, float] = field(default_factory=dict)
    
    @property
    def is_optimal(self) -> bool:
        return self.status == SolverStatus.OPTIMAL
    
    @property
    def is_feasible(self) -> bool:
        return self.status in [SolverStatus.OPTIMAL, SolverStatus.FEASIBLE]


def compute_scenario_profit(
    state: State,
    decision: Decision,
    scenario: ScenarioParameters,
    params: ConfigurableParameters,
) -> float:
    """
    计算单个场景的利润
    
    Args:
        state: 当前状态
        decision: 当前决策
        scenario: 场景参数
        params: 可配置参数
        
    Returns:
        profit: 场景利润 ($M)
    """
    # 应用场景效应
    
    # 1. 绩效计算（考虑伤病）
    ts_raw = compute_ts_raw(state.roster)
    chem = compute_chemistry(state.chemistry)
    injury_dro = compute_injury_dro(
        roster=state.roster,
        scenario_injury_rates=scenario.injury_rates,
    )
    staff = compute_staff_effect()
    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
    
    # 2. 胜场预测
    wins = wins_from_strength(ts_adj, a0=params.a0, a1=params.a1)
    
    # 3. 应用宏观冲击和需求冲击
    adjusted_market = state.market.market_saturation * scenario.demand_shock
    
    # 4. 计算利润
    from src.models.finance import compute_total_revenue, compute_total_cost
    
    # 创建调整后的状态
    adjusted_state = state.copy()
    adjusted_state.market.market_saturation = adjusted_market
    
    revenue = compute_total_revenue(adjusted_state, decision, wins)
    revenue *= (1 + scenario.macro_shock)  # 宏观冲击
    
    cost = compute_total_cost(adjusted_state, decision)
    
    profit = revenue - cost
    
    return profit


def compute_scenario_objectives(
    state: State,
    decision: Decision,
    scenario_set: ScenarioSet,
    params: ConfigurableParameters,
) -> np.ndarray:
    """
    计算所有场景的利润
    
    Args:
        state: 当前状态
        decision: 当前决策
        scenario_set: 场景集
        params: 可配置参数
        
    Returns:
        profits: 各场景利润 [n_scenarios]
    """
    profits = np.zeros(scenario_set.size)
    
    for i, scenario in enumerate(scenario_set):
        profits[i] = compute_scenario_profit(state, decision, scenario, params)
    
    return profits


def compute_objective(
    state: State,
    decision: Decision,
    scenario_set: ScenarioSet,
    w: float,
    params: FixedParameters,
    config: ConfigurableParameters,
    *,
    include_terminal: bool = False,
    discount_rate: float = 0.10,
    remaining_horizon: int = 0,
) -> Tuple[float, Dict[str, float]]:
    """
    计算目标函数值
    
    J = w * E[Profit] + (1-w) * CVaR_alpha(Profit)
    
    Args:
        state: 当前状态
        decision: 当前决策
        scenario_set: 场景集
        w: 风险偏好权重 [0, 1]
        params: 固定参数
        config: 可配置参数
        include_terminal: 是否包含终端价值
        discount_rate: 折现率
        remaining_horizon: 剩余期数
        
    Returns:
        (objective, details): 目标函数值和详细分解
    """
    # 计算各场景利润
    profits = compute_scenario_objectives(state, decision, scenario_set, config)
    
    # 期望利润
    probs = scenario_set.get_probabilities()
    expected_profit = float(np.dot(probs, profits))
    
    # CVaR
    cvar = scenario_set.cvar(profits, alpha=params.alpha)
    
    # 加权目标
    objective = w * expected_profit + (1 - w) * cvar
    
    # 终端价值（如果需要）
    terminal_value = 0.0
    if include_terminal and remaining_horizon > 0:
        terminal_value = compute_terminal_value(state)
        # 折现到当前
        discount_factor = 1 / (1 + discount_rate) ** (remaining_horizon / 12)
        objective += discount_factor * terminal_value / remaining_horizon
    
    details = {
        'expected_profit': expected_profit,
        'cvar': cvar,
        'worst_case_profit': float(np.min(profits)),
        'best_case_profit': float(np.max(profits)),
        'profit_std': float(np.sqrt(scenario_set.variance(profits))),
        'terminal_value': terminal_value,
        'w': w,
    }
    
    return objective, details


def compute_subgradient(
    state: State,
    decision: Decision,
    scenario_set: ScenarioSet,
    w: float,
    params: FixedParameters,
    config: ConfigurableParameters,
    *,
    epsilon: float = 1e-4,
) -> np.ndarray:
    """
    计算目标函数关于决策变量的次梯度
    
    使用有限差分近似。
    
    Args:
        state: 当前状态
        decision: 当前决策
        scenario_set: 场景集
        w: 风险偏好权重
        params: 固定参数
        config: 可配置参数
        epsilon: 差分步长
        
    Returns:
        subgradient: 次梯度向量 [decision_dim]
    """
    x = decision.to_vector()
    n = len(x)
    grad = np.zeros(n)
    
    # 基准值
    base_obj, _ = compute_objective(state, decision, scenario_set, w, params, config)
    
    for i in range(n):
        # 扰动
        x_plus = x.copy()
        x_plus[i] += epsilon
        
        # 确保在边界内
        x_plus = np.clip(x_plus, 0, None)  # 简化，实际应使用边界
        
        decision_plus = Decision.from_vector(x_plus)
        obj_plus, _ = compute_objective(state, decision_plus, scenario_set, w, params, config)
        
        grad[i] = (obj_plus - base_obj) / epsilon
    
    return grad


def evaluate_decision(
    state: State,
    decision: Decision,
    scenario_set: ScenarioSet,
    params: FixedParameters,
    config: ConfigurableParameters,
) -> SolverResult:
    """
    评估给定决策的性能
    
    Args:
        state: 当前状态
        decision: 决策
        scenario_set: 场景集
        params: 固定参数
        config: 可配置参数
        
    Returns:
        SolverResult: 评估结果
    """
    from src.solver.constraints import build_all_constraints
    
    # 计算各场景利润
    profits = compute_scenario_objectives(state, decision, scenario_set, config)
    probs = scenario_set.get_probabilities()
    
    # 目标值（使用 w=0.5 作为默认）
    w = 0.5
    objective, details = compute_objective(state, decision, scenario_set, w, params, config)
    
    # 约束检查
    violations = build_all_constraints(state, decision, scenario_set, profits, params)
    
    # 判断状态
    is_feasible = all(v <= 1e-6 for k, v in violations.items() if k != 'cvar')
    status = SolverStatus.FEASIBLE if is_feasible else SolverStatus.INFEASIBLE
    
    return SolverResult(
        t=state.t,
        status=status,
        decision=decision,
        objective_value=objective,
        expected_profit=details['expected_profit'],
        cvar_profit=details['cvar'],
        worst_case_profit=details['worst_case_profit'],
        constraint_violations=violations,
    )
