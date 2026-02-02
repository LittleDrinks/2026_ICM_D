"""
约束函数: Eq. 37-38 和 其他约束

论文章节: Section 5.3 (Constraints)

公式映射:
- Eq. 37: cvar_main_constraint() - CVaR 主约束
- Eq. 38: cvar_aux_constraint() - CVaR 辅助约束
- Eq. 28: cvar_budget_constraint() - CVaR 预算硬约束 (T003)
- Eq. 35: salary_cap_constraint() - 工资帽约束
- Eq. 36: roster_size_constraint() - 阵容大小约束
- Eq. 30: competitiveness_constraint() - 竞争力约束
- debt_constraint() - 债务约束
- trade_rules_constraint() - 交易规则约束
"""

from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any, TYPE_CHECKING
import numpy as np

if TYPE_CHECKING:
    from src.scenarios.ambiguity import MomentAmbiguitySet

from src.core.state import State
from src.core.types import Decision
from src.core.params import FixedParameters, ConfigurableParameters
from src.scenarios.generator import ScenarioSet


@dataclass
class CVaRConstraintResult:
    """
    CVaR 约束计算结果 (T003)
    
    Attributes:
        cvar_value: CVaR 值
        var_value: VaR 值
        zeta: CVaR 辅助变量 ζ
        nu_scenarios: 各场景的辅助变量 ν_ω
        budget_slack: 预算裕度 (预算 - 实际 CVaR)
        is_active: 约束是否激活 (binding)
        activation_rate: 激活率 (激活场景占比)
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


@dataclass
class ConstraintDualInfo:
    """
    约束对偶信息 (T003)
    
    用于输出论文要求的 λ_CVaR 等影子价格。
    
    Attributes:
        lambda_cvar: CVaR 预算约束的影子价格 (Eq. 28)
        lambda_salary_cap: 工资帽约束的影子价格
        lambda_competitiveness: 竞争力约束的影子价格
        lambda_debt: 债务约束的影子价格
        lambda_liquidity: 流动性约束的影子价格
        lambda_dscr: DSCR 约束的影子价格
        lambda_roster_min: 阵容下限约束的影子价格
        lambda_roster_max: 阵容上限约束的影子价格
        lambda_apron: 硬上限约束的影子价格
    """
    lambda_cvar: float = 0.0
    lambda_salary_cap: float = 0.0
    lambda_competitiveness: float = 0.0
    lambda_debt: float = 0.0
    lambda_liquidity: float = 0.0
    lambda_dscr: float = 0.0
    lambda_roster_min: float = 0.0
    lambda_roster_max: float = 0.0
    lambda_apron: float = 0.0
    
    def to_dict(self) -> Dict[str, float]:
        """转换为字典"""
        return {
            "lambda_cvar": self.lambda_cvar,
            "lambda_salary_cap": self.lambda_salary_cap,
            "lambda_competitiveness": self.lambda_competitiveness,
            "lambda_debt": self.lambda_debt,
            "lambda_liquidity": self.lambda_liquidity,
            "lambda_dscr": self.lambda_dscr,
            "lambda_roster_min": self.lambda_roster_min,
            "lambda_roster_max": self.lambda_roster_max,
            "lambda_apron": self.lambda_apron,
        }

# @formula: Eq.32 - CVaR Main Constraint
# @var: ζ_t + (1/(1-α)|Ω|) Σ ν_t^ω (np.ndarray) - 约束残差
def cvar_main_constraint(
    profit_scenarios: np.ndarray,
    nu: float,
    z_scenarios: np.ndarray,
    alpha: float = 0.95,
) -> np.ndarray:
    """
    CVaR 主约束 (Eq. 37)
    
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

# @formula: Eq.33 - CVaR Auxiliary Constraint
# @var: ν_t^ω (np.ndarray) - 超额损失残差
def cvar_aux_constraint(
    z_scenarios: np.ndarray,
) -> np.ndarray:
    """
    CVaR 辅助约束 (Eq. 38)
    
    z_omega >= 0 对所有 omega
    
    Args:
        z_scenarios: 各场景的 z 变量 [n_scenarios]
        
    Returns:
        constraint_residuals: 约束残差 [n_scenarios]
    """
    # 约束: z_omega >= 0
    # 转换为 <= 形式: -z_omega <= 0
    return -z_scenarios

# @formula: Eq.32-33 - CVaR Budget Hard Constraint
# @var: CVaRConstraintResult - CVaR 诊断结果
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
    
    论文公式 (修正后):
    
    LaTeX notation:
      主约束 (Eq. 32):
        \zeta_t + \frac{1}{(1-\alpha)|\Omega|} \sum_{\omega \in \Omega} \nu_t^\omega
        \le \eta \cdot Cap_t
      
      辅助约束 (Eq. 33):
        \nu_t^\omega \ge \left(
          \sum_{i \in \mathcal{I}_t} Sal_{i,t} \cdot \mathbb{I}(Dur_{i,t}^\omega < \tau)
        \right) - \zeta_t
        \nu_t^\omega \ge 0
    
    符号定义:
      - \zeta_t: VaR 辅助变量
      - \nu_t^\omega: 场景 \omega 的 CVaR 辅助变量
      - Sal_{i,t}: 球员 i 的薪资
      - Dur_{i,t}^\omega: 场景 \omega 的耐久性
      - \tau: 耐久性阈值 (低于此值视为伤病)
      - \alpha = 0.95: CVaR 置信水平
      - \eta = 0.25: 风险预算比例
    
    Args:
        roster_salaries: 球员薪资数组 [n_players]
        durability_scenarios: 各场景耐久性 [n_scenarios, n_players]
        alpha: CVaR 置信水平
        eta: 风险预算比例
        cap: 工资帽 ($M)
        tau: 耐久性阈值 [0, 1]
        
    Returns:
        CVaRConstraintResult: CVaR 约束计算结果
    """
    n_scenarios = durability_scenarios.shape[0]
    n_players = len(roster_salaries)
    
    # 计算每个场景的伤病薪资损失 (Eq. 33 内层)
    # L_\omega = \sum_i Sal_i \cdot I(Dur_i^\omega < \tau)
    salary_losses = np.zeros(n_scenarios)
    for omega in range(n_scenarios):
        injury_mask = durability_scenarios[omega, :] < tau
        salary_losses[omega] = np.sum(roster_salaries * injury_mask)
    
    # 计算 VaR (\zeta): (1-alpha) 分位数
    sorted_losses = np.sort(salary_losses)
    var_idx = int(np.ceil((1 - alpha) * n_scenarios)) - 1
    var_idx = max(0, min(var_idx, n_scenarios - 1))
    zeta = sorted_losses[var_idx] if n_scenarios > 0 else 0.0
    
    # 计算辅助变量 \nu_t^\omega (Eq. 33)
    # \nu_t^\omega = max(0, L_\omega - \zeta)
    nu_scenarios = np.maximum(0, salary_losses - zeta)
    
    # CVaR 预算约束 (Eq. 32)
    # CVaR = \zeta + (1/((1-\alpha)|\Omega|)) * \sum_\omega \nu_\omega
    cvar_budget = eta * cap
    cvar_actual = zeta + (1.0 / ((1 - alpha) * n_scenarios)) * np.sum(nu_scenarios) if n_scenarios > 0 else 0.0
    
    # 预算裕度
    budget_slack = cvar_budget - cvar_actual
    
    # 激活率 (有多少场景的 \nu_\omega > 0)
    n_active = np.sum(nu_scenarios > 1e-6)
    activation_rate = n_active / n_scenarios if n_scenarios > 0 else 0.0
    
    # 约束是否激活 (binding): 裕度接近 0
    is_active = budget_slack < 1e-4
    
    # 返回 CVaR 值 (伤病薪资损失的 CVaR)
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
# @var: CVaR(Profit) (float) - CVaR 数值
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

# @formula: Eq.35 - Salary Cap Limit
# @var: violation (float) - 工资帽违反量
def salary_cap_constraint(
    total_salary: float,
    salary_cap: float,
) -> float:
    """
    工资帽约束 (Eq. 35)
    
    TotalSalary <= Cap (软约束，超过触发奢侈税)
    
    注：这是软约束，返回超出量用于计算奢侈税。
    
    Args:
        total_salary: 总薪资
        salary_cap: 工资帽
        
    Returns:
        excess: 超出量（0 表示未超过）
    """
    return max(0, total_salary - salary_cap)

# @formula: Eq.36 - Roster Size Bounds
# @var: (violation_min, violation_max) (Tuple[float,float]) - 阵容约束违反量
def roster_size_constraint(
    roster_size: int,
    min_size: int = 14,
    max_size: int = 15,
) -> Tuple[float, float]:
    r"""
    阵容大小约束 (Eq. 36)
    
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

# @formula: Debt Limit - Policy Constraint
# @var: violation (float) - 债务约束违反量
def debt_constraint(
    current_debt: float,
    max_debt: float,
) -> float:
    """
    债务约束
    
    Debt_t <= D_max
    
    Args:
        current_debt: 当前债务
        max_debt: 最大债务限额
        
    Returns:
        violation: 违反量（0 表示满足）
    """
    return max(0, current_debt - max_debt)

# @formula: Eq.30 Constraint - Competitiveness Floor
# @var: violation (float) - 竞争力违反量
def competitiveness_constraint(
    competitiveness: float,
    s_min: float,
    t: int,
    t0: int,
) -> float:
    """
    竞争力约束 (Eq. 30)
    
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

# @formula: League Rule - Trade Compliance
# @var: violation (float) - 交易规则违反量
def trade_rules_constraint(
    trade_decision: 'TradeDecision',
    current_picks: int,
    *,
    stepien_limit: int = 2,
) -> float:
    """
    交易规则约束
    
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
        'n_waive': (0, 5),
        'r_bonus': (0.0, 0.3),
    }


def build_all_constraints(
    state: State,
    decision: Decision,
    scenario_set: ScenarioSet,
    profit_scenarios: np.ndarray,
    params: FixedParameters,
    *,
    config: Optional['ConfigurableParameters'] = None,
    ambiguity_set: Optional['MomentAmbiguitySet'] = None,
) -> Dict[str, float]:
    """
    构建所有约束的违反量字典 (FR-A08 修复)
    
    Args:
        state: 当前状态
        decision: 当前决策
        scenario_set: 场景集
        profit_scenarios: 各场景利润
        params: 固定参数
        ambiguity_set: DRO 模糊集 (用于计算 injury_dro)
        
    Returns:
        violations: {constraint_name: violation_amount}
    """
    # 导入性能计算函数
    from src.models.performance import (
        compute_ts_raw,
        compute_chemistry,
        compute_ts_adj,
        compute_competitiveness,
        compute_injury_dro,
        compute_staff_effect,
        wins_from_strength,
    )
    from src.models.finance import compute_total_revenue, compute_total_cost
    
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
    
    # 债务约束 (Eq. 33)
    violations['debt'] = debt_constraint(
        current_debt=state.finance.debt,
        max_debt=params.D_max,
    )
    
    # 流动性约束 (Eq. 32)
    # Cash_{t-1} + Profit_t >= C_min
    # 计算当前期利润的期望值
    expected_profit = np.mean(profit_scenarios)
    current_cash = state.finance.cash + expected_profit
    violations['liquidity'] = max(0.0, params.C_min - current_cash)
    
    # DSCR 约束 (Eq. 34)
    # EBITDA_t / DebtService_t >= min_dscr
    # 计算 EBITDA (Revenue - OPEX)
    # 计算预期胜场数
    ts_raw = compute_ts_raw(state.roster)
    chem = compute_chemistry(state.chemistry)
    injury_dro = compute_injury_dro(
        roster=state.roster,
        scenario_injury_rates=None,
        ambiguity_set=ambiguity_set,
    )
    staff_effect = compute_staff_effect(
        coach_score=config.coach_effect if config is not None else 1.0,
        win_rate_recent=state.chemistry.win_rate_recent,
    )
    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff_effect)
    
    # Task 3: 提取扩军参数
    exp_params = getattr(config, 'expansion_params', None) if config is not None else None
    exp_context = getattr(config, 'expansion_context', None) if config is not None else {}
    current_year = exp_context.get('current_year', 2026) if exp_context else 2026
    
    if config is not None:
        wins_for_revenue = wins_from_strength(
            ts_adj, a0=config.a0, a1=config.a1,
            expansion_params=exp_params, current_year=current_year
        )
    else:
        wins_for_revenue = wins_from_strength(ts_adj)
    
    revenue = compute_total_revenue(state, decision, wins_for_revenue)
    opex = compute_total_cost(state, decision)
    ebitda = revenue - opex
    debt_service = state.finance.debt_service if hasattr(state.finance, 'debt_service') else 0.0
    min_dscr = params.min_dscr if hasattr(params, 'min_dscr') else 1.2
    if debt_service > 0:
        dscr = ebitda / debt_service
        violations['dscr'] = max(0.0, min_dscr - dscr) * debt_service
    else:
        violations['dscr'] = 0.0
    
    # 交易规则约束 (Eq. 35)
    # TradeRules(x_t; theta_rules) = True
    violations['trade_rules'] = trade_rules_constraint(
        trade_decision=decision.trade,
        current_picks=state.draft_picks if hasattr(state, 'draft_picks') else 7,
        stepien_limit=2,
    )
    
    # 竞争力约束 - FR-A08 修复: 使用完整链路计算
    from src.models.performance import (
        compute_ts_raw,
        compute_chemistry,
        compute_ts_adj,
        compute_competitiveness,
        compute_injury_dro,
        compute_staff_effect,
        wins_from_strength,
    )
    
    ts_raw = compute_ts_raw(state.roster)
    chem = compute_chemistry(state.chemistry)
    
    # FR-A08: 使用实际计算值而非硬编码 1.0
    injury_dro = compute_injury_dro(
        roster=state.roster,
        scenario_injury_rates=None,  # 使用默认伤病概率
        ambiguity_set=ambiguity_set,  # 传递 DRO 模糊集
    )
    staff_effect = compute_staff_effect(
        coach_score=config.coach_effect if config is not None else 1.0,
        win_rate_recent=state.chemistry.win_rate_recent,
    )
    
    # 使用完整链路计算 ts_adj
    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff_effect)
    
    # 从 ts_adj 计算 wins，再计算 competitiveness (S_sat)
    # Task 3: 传递扩军参数
    if config is not None:
        exp_params = getattr(config, 'expansion_params', None)
        exp_context = getattr(config, 'expansion_context', None) or {}
        current_year = exp_context.get('current_year', 2026) if exp_context else 2026
        wins = wins_from_strength(
            ts_adj, a0=config.a0, a1=config.a1,
            expansion_params=exp_params, current_year=current_year
        )
    else:
        wins = wins_from_strength(ts_adj)
    competitiveness = compute_competitiveness(wins)
    
    violations['competitiveness'] = competitiveness_constraint(
        competitiveness=competitiveness,
        s_min=params.S_min,
        t=state.t,
        t0=params.T0,
    )
    
    # CVaR 约束检查 (硬约束)
    cvar, var = cvar_value(
        profit_scenarios=profit_scenarios,
        probabilities=scenario_set.get_probabilities(),
        alpha=params.alpha,
    )
    violations['cvar'] = -cvar  # 诊断项
    
    roster_salaries = np.array([p.salary for p in state.roster.values()])
    durability_scenarios = scenario_set.get_durability_matrix(state.roster)
    cvar_result = cvar_budget_constraint(
        roster_salaries=roster_salaries,
        durability_scenarios=durability_scenarios,
        alpha=params.alpha,
        eta=params.eta,
        cap=state.finance.salary_cap,
    )
    violations['cvar_budget'] = max(0.0, -cvar_result.budget_slack)
    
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


# =============================================================================
# CVXPY 约束表达式构建函数 (T003, T006, T007)
# =============================================================================

try:
    import cvxpy as cp
    CVXPY_AVAILABLE = True
except ImportError:
    CVXPY_AVAILABLE = False
    cp = None

# @formula: Eq.32-33 - CVaR Budget (cvxpy)
# @var: constraints (List[cp.Constraint]) - CVaR 约束集合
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
    构建 CVaR 预算硬约束的 CVXPY 表达式 (Eq. 32-33) - 修复 I3
    
    LaTeX notation:
      主约束 (Eq. 32):
        \zeta + \frac{1}{(1-\alpha)|\Omega|} \sum_{\omega} \nu_\omega \le \eta \cdot Cap
      
      辅助约束 (Eq. 33):
        \nu_\omega \ge L_\omega - \zeta  \quad (\forall \omega)
        \nu_\omega \ge 0                 \quad (\forall \omega)
      
      其中 L_\omega = \sum_i Sal_i \cdot \mathbb{I}(Dur_i^\omega < \tau)
    
    Args:
        zeta: CVaR 辅助变量 ζ (标量)
        nu: 各场景辅助变量 ν_ω (向量, 长度 = |Ω|)
        roster_salaries: 球员薪资 [n_players]
        durability_scenarios: 各场景耐久性 [n_scenarios, n_players]
        cap: 工资帽
        alpha: CVaR 置信水平
        eta: 风险预算比例
        tau: 耐久性阈值
        
    Returns:
        (constraints, constraint_name): CVXPY 约束列表和主约束名称
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required for building CVaR constraints")
    
    n_scenarios = durability_scenarios.shape[0]
    budget = eta * cap
    
    # 计算每个场景的伤病薪资损失 L_\omega (Eq. 33 内层)
    salary_loss_scenarios = np.zeros(n_scenarios)
    for omega in range(n_scenarios):
        injury_mask = durability_scenarios[omega, :] < tau
        salary_loss_scenarios[omega] = np.sum(roster_salaries * injury_mask)
    
    constraints = []
    
    # 主约束 (Eq. 32): ζ + (1/((1-α)|Ω|)) * Σ_ω ν_ω ≤ η * Cap
    cvar_expr = zeta + (1.0 / ((1 - alpha) * n_scenarios)) * cp.sum(nu)
    main_constraint = cvar_expr <= budget
    constraints.append(main_constraint)
    
    # 辅助约束 (Eq. 33): ν_ω ≥ L_ω - ζ
    for omega in range(n_scenarios):
        constraints.append(nu[omega] >= salary_loss_scenarios[omega] - zeta)
    
    # 非负约束: ν_ω ≥ 0
    constraints.append(nu >= 0)
    
    return constraints, "cvar_budget"

# @formula: Liquidity Constraint - Cash Floor
# @var: constraint (cp.Constraint) - 流动性约束
def build_liquidity_constraint_cvxpy(
    cash: 'cp.Variable',
    min_cash: float,
) -> Tuple[List, str]:
    """
    构建流动性约束的 CVXPY 表达式
    
    Cash_t ≥ Cash_min
    
    Args:
        cash: 现金变量
        min_cash: 最低现金要求
        
    Returns:
        (constraints, constraint_name): CVXPY 约束列表和约束名称
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    constraints = [cash >= min_cash]
    return constraints, "liquidity"

# @formula: DSCR Constraint - Debt Service Coverage
# @var: constraint (cp.Constraint) - DSCR 约束
def build_dscr_constraint_cvxpy(
    ebitda: 'cp.Variable',
    debt_service: float,
    min_dscr: float = 1.2,
) -> Tuple[List, str]:
    """
    构建偿债覆盖率 (DSCR) 约束的 CVXPY 表达式
    
    EBITDA / DebtService ≥ min_dscr
    等价于: EBITDA ≥ min_dscr * DebtService
    
    Args:
        ebitda: EBITDA 变量
        debt_service: 债务服务金额
        min_dscr: 最低 DSCR
        
    Returns:
        (constraints, constraint_name): CVXPY 约束列表和约束名称
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    constraints = [ebitda >= min_dscr * debt_service]
    return constraints, "dscr"

# @formula: Roster Bounds Constraint
# @var: constraints (List[cp.Constraint]) - 阵容上下限约束
def build_roster_constraints_cvxpy(
    roster_size: 'cp.Variable',
    min_size: int = 14,
    max_size: int = 15,
) -> Tuple[List, str]:
    """
    构建阵容大小约束的 CVXPY 表达式 (Eq. 36)
    
    14 ≤ |I_t| ≤ 15
    
    Args:
        roster_size: 阵容大小变量
        min_size: 最小阵容
        max_size: 最大阵容
        
    Returns:
        (constraints, constraint_name): CVXPY 约束列表和约束名称
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    constraints = [
        roster_size >= min_size,
        roster_size <= max_size,
    ]
    return constraints, "roster_size"

# @formula: Salary Cap Constraint (cvxpy)
# @var: constraints (List[cp.Constraint]) - 工资帽约束
def build_salary_cap_constraints_cvxpy(
    total_salary: 'cp.Variable',
    cap: float,
    apron: float,
) -> Tuple[List, str]:
    """
    构建工资帽和硬上限约束的 CVXPY 表达式 (Eq. 35)
    
    TotalSalary ≤ Apron (硬上限)
    
    注: 软约束 (工资帽超出触发奢侈税) 在目标函数中处理
    
    Args:
        total_salary: 总薪资变量
        cap: 工资帽
        apron: 硬上限
        
    Returns:
        (constraints, constraint_name): CVXPY 约束列表和约束名称
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    constraints = [total_salary <= apron]
    return constraints, "salary_apron"

# @formula: Eq.2 - Competitiveness Floor (cvxpy)
# @var: constraint (cp.Constraint) - 竞争力约束
def build_competitiveness_constraint_cvxpy(
    s_sat: 'cp.Variable',
    s_min: float,
    t: int,
    t0: int,
) -> Tuple[List, str]:
    """
    构建竞争力约束的 CVXPY 表达式 (Eq. 30)
    
    S_sat,t ≥ S_min  对于 t ≤ T0
    
    Args:
        s_sat: 饱和度变量
        s_min: 最低竞争力阈值
        t: 当前时间
        t0: 竞争力窗口
        
    Returns:
        (constraints, constraint_name): CVXPY 约束列表和约束名称
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    constraints = []
    if t <= t0:
        constraints = [s_sat >= s_min]
    return constraints, "competitiveness"


def extract_dual_variables(
    problem: 'cp.Problem',
    constraint_map: Dict[str, Any],
) -> ConstraintDualInfo:
    """
    提取 CVXPY 问题的对偶变量 (影子价格)
    
    Args:
        problem: 已求解的 CVXPY 问题
        constraint_map: 约束名称到约束对象的映射
        
    Returns:
        ConstraintDualInfo: 对偶变量信息
    """
    dual_info = ConstraintDualInfo()
    
    for name, constraint in constraint_map.items():
        if constraint is None:
            continue
        
        try:
            dual_value = constraint.dual_value
            if dual_value is None:
                continue
            
            # 处理向量约束
            if isinstance(dual_value, np.ndarray):
                dual_value = float(np.sum(np.abs(dual_value)))
            else:
                dual_value = float(abs(dual_value))
            
            # 分配到对应字段
            if "cvar" in name:
                dual_info.lambda_cvar = dual_value
            elif "salary" in name or "cap" in name:
                dual_info.lambda_salary_cap = dual_value
            elif "competitive" in name:
                dual_info.lambda_competitiveness = dual_value
            elif "debt" in name:
                dual_info.lambda_debt = dual_value
            elif "liquid" in name:
                dual_info.lambda_liquidity = dual_value
            elif "dscr" in name:
                dual_info.lambda_dscr = dual_value
            elif "roster_min" in name:
                dual_info.lambda_roster_min = dual_value
            elif "roster_max" in name:
                dual_info.lambda_roster_max = dual_value
            elif "apron" in name:
                dual_info.lambda_apron = dual_value
                
        except Exception:
            pass
    
    return dual_info
