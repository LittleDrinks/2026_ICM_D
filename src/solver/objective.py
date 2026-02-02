"""
目标函数和求解结果

论文章节: Section 6 (Objective Function)
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, TYPE_CHECKING
import numpy as np

if TYPE_CHECKING:
    from src.scenarios.ambiguity import MomentAmbiguitySet

from src.core.state import State
from src.core.types import Decision, SolverStatus
from src.core.params import FixedParameters, ConfigurableParameters
from src.scenarios.generator import ScenarioSet, ScenarioParameters
from src.models.finance import compute_profit, compute_terminal_value, compute_terminal_value_npv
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
        cvar_activation_rate: CVaR 约束激活率 (T004)
        lambda_cvar: CVaR 影子价格 (T004)
        cvar_budget_slack: CVaR 预算裕度 (T004)
        dual_info: 约束对偶信息 (T004)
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
    
    # CVaR 风险诊断 (T004 - 论文要求输出)
    cvar_activation_rate: float = 0.0  # CVaR 约束激活率
    lambda_cvar: float = 0.0           # CVaR 影子价格
    cvar_budget_slack: float = 0.0     # CVaR 预算裕度
    
    # 约束对偶信息 (T004)
    dual_info: Optional['ConstraintDualInfo'] = None
    
    # 约束违反
    constraint_violations: Dict[str, float] = field(default_factory=dict)
    
    @property
    def is_optimal(self) -> bool:
        return self.status == SolverStatus.OPTIMAL
    
    @property
    def is_feasible(self) -> bool:
        return self.status in [SolverStatus.OPTIMAL, SolverStatus.FEASIBLE]
    
    def get_risk_diagnostics(self) -> Dict[str, float]:
        """获取风险诊断信息 (T004)"""
        return {
            "cvar_activation_rate": self.cvar_activation_rate,
            "lambda_cvar": self.lambda_cvar,
            "cvar_budget_slack": self.cvar_budget_slack,
            "expected_profit": self.expected_profit,
            "cvar_profit": self.cvar_profit,
            "worst_case_profit": self.worst_case_profit,
        }

# @formula: Profit Definition - Revenue Minus Cost
# @var: Profit_t^{\omega} (float) - 场景利润
def compute_scenario_profit(
    state: State,
    decision: Decision,
    scenario: ScenarioParameters,
    params: ConfigurableParameters,
    *,
    ambiguity_set: Optional['MomentAmbiguitySet'] = None,
) -> float:
    """
    计算单个场景的利润
    
    Args:
        state: 当前状态
        decision: 当前决策
        scenario: 场景参数
        params: 可配置参数
        ambiguity_set: DRO 模糊集 (FR-A07, 可选)
        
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
        ambiguity_set=ambiguity_set,  # FR-A07: 传递模糊集
    )
    staff = compute_staff_effect(
        coach_score=params.coach_effect,
        win_rate_recent=state.chemistry.win_rate_recent,
    )
    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
    
    # 2. 胜场预测
    # Task 3: 如果有扩军参数，传递给 wins_from_strength 使用 Logistic 模型
    exp_params = getattr(params, 'expansion_params', None)
    exp_context = getattr(params, 'expansion_context', None) or {}
    current_year = exp_context.get('current_year', 2026) if exp_context else 2026
    
    wins = wins_from_strength(
        ts_adj, 
        a0=params.a0, 
        a1=params.a1,
        expansion_params=exp_params,
        current_year=current_year,
    )
    
    # 3. 应用宏观冲击和需求冲击
    adjusted_market = state.market.market_saturation * scenario.demand_shock
    
    # 4. 计算利润
    from src.models.finance import compute_total_revenue, compute_total_cost, compute_macro_multiplier
    
    # 创建调整后的状态
    adjusted_state = state.copy()
    adjusted_state.market.market_saturation = adjusted_market
    
    # Task 3: 提取扩军参数 (如果存在)
    exp_params = getattr(params, 'expansion_params', None)
    exp_context = getattr(params, 'expansion_context', None)
    
    # 计算真实的 M_macro (Eq. 20)
    # M_macro = (DispIncome / BaselineDI) * (1 - Unemployment) * (1 - δ * AltSportsAttn)
    # 场景冲击：对可支配收入施加随机冲击 (1 + macro_shock)
    disp_income_shocked = state.market.disp_income * (1 + scenario.macro_shock)
    delta_alt = getattr(params, 'delta_alt', 0.1)  # 替代体育竞争强度
    
    m_macro = compute_macro_multiplier(
        disp_income_ny=disp_income_shocked,
        baseline_di=state.market.baseline_di,
        unemployment=state.market.unemployment,
        attn_alt_sports=state.market.alt_sports_attn,
        delta=delta_alt,
    )
    
    revenue = compute_total_revenue(
        adjusted_state, 
        decision, 
        wins,
        m_macro=m_macro,  # 传入真实的宏观乘数
        expansion_params=exp_params, 
        expansion_context=exp_context
    )
    
    cost = compute_total_cost(adjusted_state, decision, exp_params, exp_context)
    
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

# @formula: Eq.19 & Eq.30 - Performance Contribution
# @var: Perf_t^{\omega} (float) - 场景绩效
def compute_scenario_perf(
    state: State,
    decision: Decision,
    scenario: ScenarioParameters,
    params: ConfigurableParameters,
    *,
    ambiguity_set: Optional['MomentAmbiguitySet'] = None,
) -> float:
    """
    计算单个场景的绩效 Perf_t (Eq. 19)
    
    LaTeX notation:
      Perf_t = S_sat,t = f_comp(Wins_t)
    
    修正说明 (2026-02-01):
      使用竞争力 S_sat 作为绩效度量，直接反映球队的赢球能力。
      S_sat 已通过 sigmoid 映射 (Eq. 22)，值域为 [0, 1]。
    
    Args:
        state: 当前状态
        decision: 当前决策
        scenario: 场景参数
        params: 可配置参数
        ambiguity_set: DRO 模糊集 (FR-A07, 可选)
        
    Returns:
        perf: 场景绩效值 S_sat [0, 1]
    """
    from src.models.performance import compute_competitiveness
    
    # 计算调整后团队强度
    ts_raw = compute_ts_raw(state.roster)
    chem = compute_chemistry(state.chemistry)
    injury_dro = compute_injury_dro(
        roster=state.roster,
        scenario_injury_rates=scenario.injury_rates,
        ambiguity_set=ambiguity_set,  # FR-A07: 传递模糊集
    )
    staff = compute_staff_effect(
        coach_score=params.coach_effect,
        win_rate_recent=state.chemistry.win_rate_recent,
    )
    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
    
    # 胜场预测
    # Task 3: 如果有扩军参数，传递给 wins_from_strength 使用 Logistic 模型
    exp_params = getattr(params, 'expansion_params', None)
    exp_context = getattr(params, 'expansion_context', None) or {}
    current_year = exp_context.get('current_year', 2026) if exp_context else 2026
    
    wins = wins_from_strength(
        ts_adj, 
        a0=params.a0, 
        a1=params.a1,
        expansion_params=exp_params,
        current_year=current_year,
    )
    
    # f_perf 映射: 使用竞争力 S_sat 作为绩效
    # S_sat = K / (1 + exp(-r * (Wins - W0)))
    perf = compute_competitiveness(wins)
    
    return float(perf)

# @formula: Eq.30 - Discounted Objective Aggregation
# @var: J (float) - 累积目标值
def compute_cumulative_objective(
    profit_sequence: List[float],
    perf_sequence: List[float],
    w: float,
    gamma: float = 0.95,
    terminal_value: float = 0.0,
    perf_scale: float = 100.0,
) -> float:
    """
    计算多期累积目标函数 (FR-A03, Eq. 30)
    
    LaTeX notation:
      J = Σ_{t=0}^{H-1} γ^t (w·E[Profit_t] + (1-w)·Perf_t) + γ^H · Val_{long,H}
    
    其中:
      - γ: 折现因子 (月度)
      - w: 利润-绩效权衡参数 [0, 1]
      - Profit_t: 第 t 期利润 ($M)
      - Perf_t: 第 t 期绩效 [0, 1]
      - Val_{long,H}: 终端价值
    
    修正说明 (2026-02-01):
      原函数错误使用 CVaR 作为第二目标项。
      修正为 Perf (绩效)，符合论文 Eq. 30 的"赚钱与赢球"权衡。
      CVaR 是约束条件 (Eq. 32)，不应出现在目标函数中。
    
    归一化变换 (2026-02-01):
      - Profit 双曲正切归一化: x' = 0.5 * [tanh(x/K) + 1], K=10
      - Perf 改良版幂等变换: ŝ = 0.1 * s + 0.9 * s^0.4
    
    Args:
        profit_sequence: 各期利润列表 [T] ($M)
        perf_sequence: 各期绩效列表 [T] [0, 1]
        w: 利润-绩效权重
        gamma: 月度折现因子
        terminal_value: 终端价值 Val_{long,H}
        perf_scale: 绩效缩放因子 ($M equivalent)
        
    Returns:
        J: 累积目标函数值
    """
    if len(profit_sequence) != len(perf_sequence):
        raise ValueError("Profit and Perf sequences must have same length")
    
    H = len(profit_sequence)
    cumulative = 0.0
    
    # Eq. 30: Σ γ^t (w·E[Profit_t] + (1-w)·Perf_t)
    for t in range(H):
        discount_factor = gamma ** t
        
        # 归一化变换
        # Profit: 双曲正切归一化 x' = 0.5 * [tanh(x/K) + 1], K=10
        K = 10.0
        normalized_profit = 0.5 * (np.tanh(profit_sequence[t] / K) + 1.0)
        # 缩放回货币单位 (归一化到 [0,1]，再乘以缩放因子)
        scaled_normalized_profit = normalized_profit * perf_scale
        
        # Perf: 改良版幂等变换 ŝ = 0.1 * s + 0.9 * s^0.4
        s = perf_sequence[t]
        # 确保 s 非负（避免负数的小数次幂）
        s = max(0.0, min(1.0, s))
        transformed_perf = 0.1 * s + 0.9 * (s ** 0.4)
        # perf_scale 将 Perf [0,1] 映射到与 Profit ($M) 同量级
        scaled_perf = transformed_perf * perf_scale
        
        weighted_value = w * scaled_normalized_profit + (1 - w) * scaled_perf
        cumulative += discount_factor * weighted_value
    
    # 终端价值项: γ^H · Val_{long,H}
    # (FR-A04): 正确折现到初始时刻
    if terminal_value > 0:
        terminal_discount = gamma ** H
        cumulative += terminal_discount * terminal_value
    
    return cumulative

# @formula: Eq.1 & Eq.30 - DRO Objective Evaluation
# @var: J^* (float) - 权衡目标值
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
    use_dro: bool = True,  # 是否使用 DRO 内层最坏期望
    ambiguity_set: Optional['MomentAmbiguitySet'] = None,
    perf_scale: float = 100.0,  # 绩效缩放因子
) -> Tuple[float, Dict[str, float]]:
    """
        计算目标函数值 (Eq. 30)
    
        论文公式:
            J = max_x min_{P∈P} E_P[Σ γ^t (w·E[Profit_t] + (1-w)·Perf_t)] + Val_long,H
    
        LaTeX notation:
            max_{\bm{x}} min_{P \in \mathcal{P}}
            \mathbb{E}_P\left[\sum_{t=0}^{H-1} \gamma^t
                \big(w \cdot \mathbb{E}[\text{Profit}_t] + (1-w) \cdot \text{Perf}_t\big)\right]
            + \text{Val}_{\text{long},H}
            
        修正说明 (2026-02-01):
        原代码错误地将 CVaR 作为目标项。修正为 Profit 和 Perf 的加权和。
        CVaR 是约束条件 (Eq. 32)，不应出现在目标函数中。
    
    Args:
        state: 当前状态
        decision: 当前决策
        scenario_set: 场景集
        w: 利润-绩效权衡参数 [0, 1]
        params: 固定参数
        config: 可配置参数
        include_terminal: 是否包含终端价值
        discount_rate: 折现率
        remaining_horizon: 剩余期数
        use_dro: 是否使用 DRO 内层最坏期望
        ambiguity_set: 矩基模糊集 (用于 DRO)
        perf_scale: 绩效缩放因子 ($M equivalent), 用于平衡 Profit 和 Perf 的量级
        
    Returns:
        (objective, details): 目标函数值和详细分解
    """
    # 1. 计算各场景利润
    profits = compute_scenario_objectives(state, decision, scenario_set, config)
    
    # 2. 计算各场景绩效 (Perf)
    perfs = np.zeros(scenario_set.size)
    for i, scenario in enumerate(scenario_set):
        perfs[i] = compute_scenario_perf(state, decision, scenario, config, ambiguity_set=ambiguity_set)
    
    # 期望值
    probs = scenario_set.get_probabilities()
    expected_profit = float(np.dot(probs, profits))
    expected_perf = float(np.dot(probs, perfs))
    
    # CVaR (仅用于约束和报告，不进入目标函数)
    cvar = scenario_set.cvar(profits, alpha=params.alpha)
    
    # DRO 内层最坏期望 (针对 Profit)
    if use_dro and ambiguity_set is not None:
        try:
            worst_exp_profit, _, _ = ambiguity_set.worst_case_expectation(
                g=lambda xi: float(np.dot(probs, profits * (1 + 0.1 * xi[:len(profits)]))),
                n_samples=500,
                maximize=False,
            )
            expected_profit = float(worst_exp_profit)
            
            # 同样对 Perf 做 DRO? 论文仅提到 Profi/Constraint 的 DRO?
            # 假设主要针对财务下行风险。Perf 已隐含在 injury_dro 计算中。
        except Exception:
            pass
    
    # 计算加权目标: w * Profit + (1-w) * Perf (Eq. 30)
    # 使用 perf_scale 将 Perf (0-1) 映射到货币量级 (~10-50M)
    #
    # 归一化变换 (2026-02-01):
    # - Profit 双曲正切归一化: x' = 0.5 * [tanh(x/K) + 1], K=10
    # - Perf 改良版幂等变换: ŝ = 0.1 * s + 0.9 * s^0.4
    #
    # 重要说明：
    # - 双曲正切归一化将 Profit 从 (-∞, +∞) 映射到 [0, 1]
    # - K=10 控制饱和速度，Profit 在 [-30, 30]M 范围内基本线性
    # - 幂等变换使低绩效值提升更明显，高绩效值平缓
    
    # Profit 双曲正切归一化
    K = 10.0
    normalized_profit = 0.5 * (np.tanh(expected_profit / K) + 1.0)
    scaled_normalized_profit = normalized_profit * perf_scale
    
    # Perf 改良版幂等变换
    s = expected_perf
    s = max(0.0, min(1.0, s))  # 限制在 [0, 1]
    transformed_perf = 0.1 * s + 0.9 * (s ** 0.4)
    scaled_perf = transformed_perf * perf_scale
    
    # 加权组合
    objective = w * scaled_normalized_profit + (1 - w) * scaled_perf
    
    # 终端价值 (Eq. 29) - FR-A04 修复：使用球员 NPV 和正确折现
    terminal_value = 0.0
    if include_terminal and remaining_horizon > 0:
        # Task 3: 提取扩军参数用于选秀风险调整
        exp_params = getattr(config, 'expansion_params', None)
        
        terminal_value = compute_terminal_value_npv(
            state.roster, 
            discount_rate=discount_rate, 
            expansion_params=exp_params
        )
        monthly_discount = 1 / (1 + discount_rate / 12)
        terminal_discount = monthly_discount ** remaining_horizon
        objective += terminal_discount * terminal_value
    
    details = {
        'expected_profit': expected_profit,
        'expected_perf': expected_perf,
        'scaled_perf': expected_perf * perf_scale,
        'cvar': cvar,
        'worst_case_profit': float(np.min(profits)),
        'best_case_profit': float(np.max(profits)),
        'profit_std': float(np.sqrt(scenario_set.variance(profits))),
        'terminal_value': terminal_value,
        'w': w,
        'use_dro': use_dro,
        'profit_scenarios': profits,
        'scenario_probabilities': probs,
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
    violations = build_all_constraints(
        state,
        decision,
        scenario_set,
        profits,
        params,
        config=config,
    )
    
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


# =============================================================================
# CVXPY 目标函数表达式构建 (T005)
# =============================================================================

try:
    import cvxpy as cp
    CVXPY_AVAILABLE = True
except ImportError:
    CVXPY_AVAILABLE = False
    cp = None

# @formula: Eq.1 - Outer DRO Objective (cvxpy)
# @var: J(x) (cvxpy.Expression) - DRO 目标表达式
def build_dro_objective_cvxpy(
    profit_scenarios: np.ndarray,
    w: float,
    alpha: float = 0.95,
    zeta: 'cp.Variable' = None,
    nu: 'cp.Variable' = None,
) -> Tuple['cp.Expression', Dict[str, Any]]:
    """
    构建分布鲁棒目标函数的 CVXPY 表达式 (Eq. 30)
    
    max  w * E[Profit] + (1-w) * CVaR_α(Profit)
    
    其中 CVaR 通过辅助变量表示:
        CVaR_α = ζ + (1/((1-α)|Ω|)) * Σ_ω ν_ω
    
    Args:
        profit_scenarios: 各场景利润 [n_scenarios]
        w: 风险偏好权重
        alpha: CVaR 置信水平
        zeta: CVaR 辅助变量 ζ (可选，若为 None 则只返回期望)
        nu: 各场景辅助变量 ν_ω (可选)
        
    Returns:
        (objective_expr, info): CVXPY 表达式和辅助信息
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required for building objective expression")
    
    n_scenarios = len(profit_scenarios)
    probabilities = np.ones(n_scenarios) / n_scenarios
    
    # 期望利润
    expected_profit = float(np.dot(probabilities, profit_scenarios))
    
    # CVaR 表达式
    if zeta is not None and nu is not None:
        # CVaR_α = ζ + (1/((1-α)|Ω|)) * Σ_ω ν_ω
        cvar_expr = zeta + (1.0 / ((1 - alpha) * n_scenarios)) * cp.sum(nu)
        
        # 目标函数: max w * E[Profit] + (1-w) * CVaR
        # 转换为 min: min -w * E[Profit] - (1-w) * CVaR
        objective_expr = -(w * expected_profit + (1 - w) * cvar_expr)
    else:
        # 只使用期望（简化版本）
        cvar_value = np.percentile(profit_scenarios, (1 - alpha) * 100)
        objective_expr = -(w * expected_profit + (1 - w) * cvar_value)
    
    info = {
        "expected_profit": expected_profit,
        "n_scenarios": n_scenarios,
        "alpha": alpha,
        "w": w,
    }
    
    return objective_expr, info

# @formula: Eq.30 - Weighted Profit-Performance Objective
# @var: J_w (cvxpy.Expression) - 权衡目标表达式
def build_weighted_objective_cvxpy(
    profit_expr: 'cp.Expression',
    perf_expr: 'cp.Expression',
    w: float,
    terminal_value: float = 0.0,
    discount_factor: float = 1.0,
) -> 'cp.Expression':
    """
    构建加权目标函数的 CVXPY 表达式
    
    J = w * Profit + (1-w) * Perf + γ * TerminalValue
    
    Args:
        profit_expr: 利润表达式
        perf_expr: 绩效表达式
        w: 权重
        terminal_value: 终端价值
        discount_factor: 折现因子
        
    Returns:
        objective_expr: CVXPY 目标表达式 (最大化)
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    objective = w * profit_expr + (1 - w) * perf_expr + discount_factor * terminal_value
    
    # 返回负值用于最小化求解
    return -objective

# @formula: Eq.29 - Terminal Value Expression
# @var: Val_{long,H} (cvxpy.Expression) - 终值表达式
def build_terminal_value_expr(
    fcf_expr: 'cp.Expression',
    wacc: float = 0.10,
    growth: float = 0.03,
) -> 'cp.Expression':
    """
    构建终端价值的 CVXPY 表达式 (Gordon Growth Model)
    
    V_T = FCF * (1 + g) / (r - g)
    
    Args:
        fcf_expr: 自由现金流表达式
        wacc: 加权平均资本成本
        growth: 永续增长率
        
    Returns:
        terminal_value_expr: 终端价值表达式
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    if wacc <= growth:
        raise ValueError("WACC must be greater than growth rate")
    
    multiplier = (1 + growth) / (wacc - growth)
    return fcf_expr * multiplier
