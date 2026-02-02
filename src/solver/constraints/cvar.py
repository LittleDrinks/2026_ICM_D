"""
CVaR 风险约束: Eq. 32-33, 37-38

论文章节: Section 5.3 (Constraints - Risk)

公式映射:
- Eq. 37: cvar_main_constraint() - CVaR 主约束
- Eq. 38: cvar_aux_constraint() - CVaR 辅助约束
- Eq. 32-33: cvar_budget_constraint() - CVaR 预算硬约束
"""

from dataclasses import dataclass, field
from typing import Tuple, List
import numpy as np

try:
    import cvxpy as cp
    CVXPY_AVAILABLE = True
except ImportError:
    CVXPY_AVAILABLE = False
    cp = None


@dataclass
class CVaRConstraintResult:
    """
    CVaR 约束计算结果 (T003)
    
    Attributes:
        cvar_value: CVaR 值
        var_value: VaR 值
        zeta: CVaR 辅助变量 ζ
        nu_scenarios: 各场景的辅助变量 ν_ω
        budget_slack: 预算裕度
        is_active: 约束是否激活
        activation_rate: 激活率
    """
    cvar_value: float
    var_value: float
    zeta: float = 0.0
    nu_scenarios: np.ndarray = field(default_factory=lambda: np.array([]))
    budget_slack: float = 0.0
    is_active: bool = False
    activation_rate: float = 0.0
    
    def __post_init__(self):
        if isinstance(self.nu_scenarios, list):
            self.nu_scenarios = np.array(self.nu_scenarios)


# @formula: Eq.32 - CVaR Main Constraint
def cvar_main_constraint(
    profit_scenarios: np.ndarray,
    nu: float,
    z_scenarios: np.ndarray,
    alpha: float = 0.95,
) -> np.ndarray:
    """
    CVaR 主约束 (Eq. 37)
    
    返回约束残差（应 <= 0 表示满足）。
    """
    residuals = -(z_scenarios + profit_scenarios - nu)
    return residuals


# @formula: Eq.33 - CVaR Auxiliary Constraint
def cvar_aux_constraint(
    z_scenarios: np.ndarray,
) -> np.ndarray:
    """
    CVaR 辅助约束 (Eq. 38)
    
    z_omega >= 0 对所有 omega
    """
    return -z_scenarios


# @formula: Eq.32-33 - CVaR Budget Hard Constraint
def cvar_budget_constraint(
    roster_salaries: np.ndarray,
    durability_scenarios: np.ndarray,
    alpha: float = 0.95,
    eta: float = 0.25,
    cap: float = 140.0,
    tau: float = 0.5,
) -> CVaRConstraintResult:
    """
    CVaR 预算硬约束 (Eq. 32-33) - 修复 I3
    
    主约束 (Eq. 32):
      ζ + (1/((1-α)|Ω|)) Σ_ω ν_ω ≤ η * Cap
    
    辅助约束 (Eq. 33):
      ν_ω ≥ L_ω - ζ
      ν_ω ≥ 0
    """
    n_scenarios = durability_scenarios.shape[0]
    
    # 计算每个场景的伤病薪资损失
    salary_losses = np.zeros(n_scenarios)
    for omega in range(n_scenarios):
        injury_mask = durability_scenarios[omega, :] < tau
        salary_losses[omega] = np.sum(roster_salaries * injury_mask)
    
    # VaR
    sorted_losses = np.sort(salary_losses)
    var_idx = int(np.ceil((1 - alpha) * n_scenarios)) - 1
    var_idx = max(0, min(var_idx, n_scenarios - 1))
    zeta = sorted_losses[var_idx] if n_scenarios > 0 else 0.0
    
    # 辅助变量
    nu_scenarios = np.maximum(0, salary_losses - zeta)
    
    # CVaR
    cvar_budget = eta * cap
    cvar_actual = zeta + (1.0 / ((1 - alpha) * n_scenarios)) * np.sum(nu_scenarios) if n_scenarios > 0 else 0.0
    
    budget_slack = cvar_budget - cvar_actual
    n_active = np.sum(nu_scenarios > 1e-6)
    activation_rate = n_active / n_scenarios if n_scenarios > 0 else 0.0
    is_active = budget_slack < 1e-4
    
    return CVaRConstraintResult(
        cvar_value=cvar_actual,
        var_value=zeta,
        zeta=zeta,
        nu_scenarios=nu_scenarios,
        budget_slack=budget_slack,
        is_active=is_active,
        activation_rate=activation_rate,
    )


# @formula: Eq.32 - CVaR Value Extraction
def cvar_value(
    profit_scenarios: np.ndarray,
    probabilities: np.ndarray,
    alpha: float = 0.95,
) -> Tuple[float, float]:
    """
    计算 CVaR 值
    
    Returns:
        (cvar, var): CVaR 和 VaR 值
    """
    n = len(profit_scenarios)
    
    sorted_idx = np.argsort(profit_scenarios)
    sorted_profits = profit_scenarios[sorted_idx]
    sorted_probs = probabilities[sorted_idx]
    
    cum_probs = np.cumsum(sorted_probs)
    
    var_threshold = 1 - alpha
    var_idx = np.searchsorted(cum_probs, var_threshold)
    var_idx = min(var_idx, n - 1)
    var = sorted_profits[var_idx]
    
    tail_mask = sorted_profits <= var
    if np.sum(tail_mask) == 0:
        cvar = var
    else:
        tail_profits = sorted_profits[tail_mask]
        tail_probs = sorted_probs[tail_mask]
        tail_probs = tail_probs / tail_probs.sum()
        cvar = float(np.dot(tail_probs, tail_profits))
    
    return cvar, var


# @formula: Eq.32-33 - CVaR Budget (cvxpy)
def build_cvar_budget_constraints_cvxpy(
    zeta: 'cp.Variable',
    nu: 'cp.Variable',
    roster_salaries: np.ndarray,
    durability_scenarios: np.ndarray,
    cap: float,
    alpha: float = 0.95,
    eta: float = 0.25,
    tau: float = 0.5,
) -> Tuple[List, str]:
    """
    构建 CVaR 预算硬约束的 CVXPY 表达式 (Eq. 32-33)
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required for building CVaR constraints")
    
    n_scenarios = durability_scenarios.shape[0]
    budget = eta * cap
    
    salary_loss_scenarios = np.zeros(n_scenarios)
    for omega in range(n_scenarios):
        injury_mask = durability_scenarios[omega, :] < tau
        salary_loss_scenarios[omega] = np.sum(roster_salaries * injury_mask)
    
    constraints = []
    
    # 主约束
    cvar_expr = zeta + (1.0 / ((1 - alpha) * n_scenarios)) * cp.sum(nu)
    main_constraint = cvar_expr <= budget
    constraints.append(main_constraint)
    
    # 辅助约束
    for omega in range(n_scenarios):
        constraints.append(nu[omega] >= salary_loss_scenarios[omega] - zeta)
    
    # 非负约束
    constraints.append(nu >= 0)
    
    return constraints, "cvar_budget"
