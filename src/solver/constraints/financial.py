"""
财务约束: Eq. 30, 32-34

论文章节: Section 5.3 (Constraints - Financial)

公式映射:
- Eq. 30: competitiveness_constraint() - 竞争力约束
- debt_constraint() - 债务约束
- liquidity_constraint() - 流动性约束
- dscr_constraint() - DSCR 约束
"""

from typing import List, Tuple

try:
    import cvxpy as cp
    CVXPY_AVAILABLE = True
except ImportError:
    CVXPY_AVAILABLE = False
    cp = None


# @formula: Debt Limit - Policy Constraint
def debt_constraint(
    current_debt: float,
    max_debt: float,
) -> float:
    """
    债务约束
    
    Debt_t <= D_max
    
    Returns:
        violation: 违反量（0 表示满足）
    """
    return max(0, current_debt - max_debt)


# @formula: Eq.30 Constraint - Competitiveness Floor
def competitiveness_constraint(
    competitiveness: float,
    s_min: float,
    t: int,
    t0: int,
) -> float:
    """
    竞争力约束 (Eq. 30)
    
    S_t >= S_min 对于 t <= T0
    
    Returns:
        violation: 违反量（0 表示满足）
    """
    if t <= t0:
        return max(0, s_min - competitiveness)
    return 0.0


# @formula: Liquidity Constraint - Cash Floor (cvxpy)
def build_liquidity_constraint_cvxpy(
    cash: 'cp.Variable',
    min_cash: float,
) -> Tuple[List, str]:
    """
    构建流动性约束的 CVXPY 表达式
    
    Cash_t ≥ Cash_min
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    constraints = [cash >= min_cash]
    return constraints, "liquidity"


# @formula: DSCR Constraint - Debt Service Coverage (cvxpy)
def build_dscr_constraint_cvxpy(
    ebitda: 'cp.Variable',
    debt_service: float,
    min_dscr: float = 1.2,
) -> Tuple[List, str]:
    """
    构建偿债覆盖率 (DSCR) 约束的 CVXPY 表达式
    
    EBITDA / DebtService ≥ min_dscr
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    constraints = [ebitda >= min_dscr * debt_service]
    return constraints, "dscr"


# @formula: Eq.2 - Competitiveness Floor (cvxpy)
def build_competitiveness_constraint_cvxpy(
    s_sat: 'cp.Variable',
    s_min: float,
    t: int,
    t0: int,
) -> Tuple[List, str]:
    """
    构建竞争力约束的 CVXPY 表达式 (Eq. 30)
    
    S_sat,t ≥ S_min 对于 t ≤ T0
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    constraints = []
    if t <= t0:
        constraints = [s_sat >= s_min]
    return constraints, "competitiveness"
