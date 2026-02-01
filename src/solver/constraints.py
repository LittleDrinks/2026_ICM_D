"""
约束函数: Eq. 17-18 和 FR-F01~F09

论文章节: Section 5.3 (Constraints)

公式映射:
- Eq. 17: cvar_main_constraint() - CVaR 主约束
- Eq. 18: cvar_aux_constraint() - CVaR 辅助约束
- FR-F01: salary_cap_constraint() - 工资帽约束
- FR-F02: roster_size_constraint() - 阵容大小约束
- FR-F03: competitiveness_constraint() - 竞争力约束
- FR-F04: debt_constraint() - 债务约束
- FR-F06: trade_rules_constraint() - 交易规则约束
"""

from typing import List, Dict, Tuple, Optional
import numpy as np

from src.core.state import State
from src.core.types import Decision
from src.core.params import FixedParameters
from src.scenarios.generator import ScenarioSet


def cvar_main_constraint(
    profit_scenarios: np.ndarray,
    nu: float,
    z_scenarios: np.ndarray,
    alpha: float = 0.95,
) -> np.ndarray:
    """
    CVaR 主约束 (Eq. 17)
    
    CVaR_alpha(Profit) = nu + (1/(1-alpha)) * E[z_omega]
    
    其中 z_omega >= -(Profit_omega - nu)
    
    返回约束残差（应 <= 0 表示满足）。
    
    Args:
        profit_scenarios: 各场景利润 [n_scenarios]
        nu: VaR 辅助变量
        z_scenarios: 各场景的 z 变量 [n_scenarios]
        alpha: CVaR 置信水平
        
    Returns:
        constraint_residuals: 约束残差 [n_scenarios]
    """
    # 约束: z_omega >= -(Profit_omega - nu)
    # 即: z_omega + Profit_omega - nu >= 0
    # 转换为 <= 形式: -(z_omega + Profit_omega - nu) <= 0
    residuals = -(z_scenarios + profit_scenarios - nu)
    return residuals


def cvar_aux_constraint(
    z_scenarios: np.ndarray,
) -> np.ndarray:
    """
    CVaR 辅助约束 (Eq. 18)
    
    z_omega >= 0 对所有 omega
    
    Args:
        z_scenarios: 各场景的 z 变量 [n_scenarios]
        
    Returns:
        constraint_residuals: 约束残差 [n_scenarios]
    """
    # 约束: z_omega >= 0
    # 转换为 <= 形式: -z_omega <= 0
    return -z_scenarios


def cvar_value(
    profit_scenarios: np.ndarray,
    probabilities: np.ndarray,
    alpha: float = 0.95,
) -> Tuple[float, float]:
    """
    计算 CVaR 值
    
    CVaR_alpha = nu* + (1/(1-alpha)) * sum_omega p_omega * z*_omega
    
    Args:
        profit_scenarios: 各场景利润
        probabilities: 各场景概率
        alpha: CVaR 置信水平
        
    Returns:
        (cvar, var): CVaR 和 VaR 值
    """
    n = len(profit_scenarios)
    
    # 排序
    sorted_idx = np.argsort(profit_scenarios)
    sorted_profits = profit_scenarios[sorted_idx]
    sorted_probs = probabilities[sorted_idx]
    
    # 累积概率
    cum_probs = np.cumsum(sorted_probs)
    
    # VaR: (1-alpha) 分位数
    var_threshold = 1 - alpha
    var_idx = np.searchsorted(cum_probs, var_threshold)
    var_idx = min(var_idx, n - 1)
    var = sorted_profits[var_idx]
    
    # CVaR: 尾部期望
    tail_mask = sorted_profits <= var
    if np.sum(tail_mask) == 0:
        cvar = var
    else:
        tail_profits = sorted_profits[tail_mask]
        tail_probs = sorted_probs[tail_mask]
        tail_probs = tail_probs / tail_probs.sum()
        cvar = float(np.dot(tail_probs, tail_profits))
    
    return cvar, var


def salary_cap_constraint(
    total_salary: float,
    salary_cap: float,
) -> float:
    """
    工资帽约束 (FR-F01)
    
    TotalSalary <= Cap (软约束，超过触发奢侈税)
    
    注：这是软约束，返回超出量用于计算奢侈税。
    
    Args:
        total_salary: 总薪资
        salary_cap: 工资帽
        
    Returns:
        excess: 超出量（0 表示未超过）
    """
    return max(0, total_salary - salary_cap)


def roster_size_constraint(
    roster_size: int,
    min_size: int = 14,
    max_size: int = 15,
) -> Tuple[float, float]:
    """
    阵容大小约束 (FR-F02)
    
    论文原文: 14 \leq |\mathcal{I}_t| \leq 15
    
    Args:
        roster_size: 阵容人数
        min_size: 最小人数
        max_size: 最大人数
        
    Returns:
        (min_violation, max_violation): 下限和上限违反量
    """
    min_violation = max(0, min_size - roster_size)
    max_violation = max(0, roster_size - max_size)
    return min_violation, max_violation


def debt_constraint(
    current_debt: float,
    max_debt: float,
) -> float:
    """
    债务约束 (FR-F04)
    
    Debt_t <= D_max
    
    Args:
        current_debt: 当前债务
        max_debt: 最大债务限额
        
    Returns:
        violation: 违反量（0 表示满足）
    """
    return max(0, current_debt - max_debt)


def competitiveness_constraint(
    competitiveness: float,
    s_min: float,
    t: int,
    t0: int,
) -> float:
    """
    竞争力约束 (FR-F03)
    
    S_t >= S_min 对于 t <= T0
    
    在竞争力窗口内必须保持最低竞争力。
    
    Args:
        competitiveness: 当前竞争力 S_t
        s_min: 最低竞争力阈值
        t: 当前时间
        t0: 竞争力窗口
        
    Returns:
        violation: 违反量（0 表示满足）
    """
    if t <= t0:
        return max(0, s_min - competitiveness)
    return 0.0


def trade_rules_constraint(
    trade_decision: 'TradeDecision',
    current_picks: int,
    *,
    stepien_limit: int = 2,
) -> float:
    """
    交易规则约束 (FR-F06)
    
    实施 Stepien Rule 等交易限制。
    
    Args:
        trade_decision: 交易决策
        current_picks: 当前持有的选秀权数量
        stepien_limit: Stepien Rule 限制（连续年份不能交易的选秀权数）
        
    Returns:
        violation: 违反量
    """
    # 简化实现：限制每期交易出去的选秀权数量
    picks_traded_away = trade_decision.n_pick_up  # 获取对方的，意味着可能交易出去
    
    if current_picks - picks_traded_away < stepien_limit:
        return float(stepien_limit - (current_picks - picks_traded_away))
    return 0.0


def build_decision_bounds() -> Dict[str, Tuple[float, float]]:
    """
    构建决策变量边界
    
    Returns:
        bounds: {variable_name: (lower, upper)}
    """
    return {
        # Ticketing
        'p_reg': (0.5, 2.0),
        'd_sea': (0.0, 0.5),
        'm_prem': (1.0, 3.0),
        # Merch
        'p_merc': (0.5, 2.0),
        'n_spon': (0, 20),
        'r_stream': (0.5, 2.0),
        # Venue
        'n_ads': (0, 100),
        'b_maint': (0.5, 2.0),
        'p_food': (0.5, 2.0),
        # Acquisition
        'y_star': (0, 1),
        'r_rookie': (0.0, 1.0),
        # Trade
        'n_st': (0, 5),
        'n_pick_keep': (0, 7),
        'n_pick_up': (0, 3),
        # Contract
        'y_ext': (0, 5),
        'n_min': (0, 10),
        'r_bonus': (0.0, 0.3),
    }


def build_all_constraints(
    state: State,
    decision: Decision,
    scenario_set: ScenarioSet,
    profit_scenarios: np.ndarray,
    params: FixedParameters,
) -> Dict[str, float]:
    """
    构建所有约束的违反量字典
    
    Args:
        state: 当前状态
        decision: 当前决策
        scenario_set: 场景集
        profit_scenarios: 各场景利润
        params: 固定参数
        
    Returns:
        violations: {constraint_name: violation_amount}
    """
    violations = {}
    
    # 工资帽约束
    violations['salary_cap'] = salary_cap_constraint(
        total_salary=state.total_salary,
        salary_cap=state.finance.salary_cap,
    )
    
    # 阵容大小约束
    min_vio, max_vio = roster_size_constraint(
        roster_size=state.roster_size,
        min_size=params.roster_min,
        max_size=params.roster_max,
    )
    violations['roster_min'] = min_vio
    violations['roster_max'] = max_vio
    
    # 债务约束
    violations['debt'] = debt_constraint(
        current_debt=state.finance.debt,
        max_debt=params.D_max,
    )
    
    # 竞争力约束（需要先计算竞争力）
    from src.models.performance import compute_ts_raw, compute_chemistry, compute_ts_adj, compute_competitiveness
    
    ts_raw = compute_ts_raw(state.roster)
    chem = compute_chemistry(state.chemistry)
    ts_adj = compute_ts_adj(ts_raw, chem, 1.0, 1.0)  # 简化
    competitiveness = compute_competitiveness(ts_adj)
    
    violations['competitiveness'] = competitiveness_constraint(
        competitiveness=competitiveness,
        s_min=params.S_min,
        t=state.t,
        t0=params.T0,
    )
    
    # CVaR 约束检查
    cvar, var = cvar_value(
        profit_scenarios=profit_scenarios,
        probabilities=scenario_set.get_probabilities(),
        alpha=params.alpha,
    )
    violations['cvar'] = -cvar  # 存储 CVaR 值（越大越好，负值表示亏损）
    
    return violations


def check_feasibility(
    violations: Dict[str, float],
    tolerance: float = 1e-6,
) -> Tuple[bool, List[str]]:
    """
    检查可行性
    
    Args:
        violations: 约束违反量字典
        tolerance: 容差
        
    Returns:
        (is_feasible, violated_constraints): 是否可行，违反的约束列表
    """
    violated = []
    
    for name, violation in violations.items():
        if name == 'cvar':
            continue  # CVaR 是目标的一部分，不是硬约束
        if violation > tolerance:
            violated.append(f"{name}: {violation:.6f}")
    
    return len(violated) == 0, violated
