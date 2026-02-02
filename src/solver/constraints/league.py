"""
联盟规则约束: Eq. 35-36

论文章节: Section 5.3 (Constraints - League Rules)

公式映射:
- Eq. 35: salary_cap_constraint() - 工资帽约束
- Eq. 36: roster_size_constraint() - 阵容大小约束
- trade_rules_constraint() - 交易规则约束
"""

from typing import Dict, Tuple, List, TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.types import TradeDecision

try:
    import cvxpy as cp
    CVXPY_AVAILABLE = True
except ImportError:
    CVXPY_AVAILABLE = False
    cp = None


# @formula: Eq.35 - Salary Cap Limit
def salary_cap_constraint(
    total_salary: float,
    salary_cap: float,
) -> float:
    """
    工资帽约束 (Eq. 35)
    
    TotalSalary <= Cap (软约束，超过触发奢侈税)
    
    Returns:
        excess: 超出量（0 表示未超过）
    """
    return max(0, total_salary - salary_cap)


# @formula: Eq.36 - Roster Size Bounds
def roster_size_constraint(
    roster_size: int,
    min_size: int = 14,
    max_size: int = 15,
) -> Tuple[float, float]:
    r"""
    阵容大小约束 (Eq. 36)
    
    论文原文: 14 \leq |\mathcal{I}_t| \leq 15
    
    Returns:
        (min_violation, max_violation): 下限和上限违反量
    """
    min_violation = max(0, min_size - roster_size)
    max_violation = max(0, roster_size - max_size)
    return min_violation, max_violation


# @formula: League Rule - Trade Compliance
def trade_rules_constraint(
    trade_decision: 'TradeDecision',
    current_picks: int,
    *,
    stepien_limit: int = 2,
) -> float:
    """
    交易规则约束
    
    实施 Stepien Rule 等交易限制。
    
    Returns:
        violation: 违反量
    """
    picks_traded_away = trade_decision.n_pick_up
    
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
        'n_waive': (0, 5),
        'r_bonus': (0.0, 0.3),
    }


# @formula: Roster Bounds Constraint (cvxpy)
def build_roster_constraints_cvxpy(
    roster_size: 'cp.Variable',
    min_size: int = 14,
    max_size: int = 15,
) -> Tuple[List, str]:
    """
    构建阵容大小约束的 CVXPY 表达式 (Eq. 36)
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    constraints = [
        roster_size >= min_size,
        roster_size <= max_size,
    ]
    return constraints, "roster_size"


# @formula: Salary Cap Constraint (cvxpy)
def build_salary_cap_constraints_cvxpy(
    total_salary: 'cp.Variable',
    cap: float,
    apron: float,
) -> Tuple[List, str]:
    """
    构建工资帽和硬上限约束的 CVXPY 表达式 (Eq. 35)
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    constraints = [total_salary <= apron]
    return constraints, "salary_apron"
