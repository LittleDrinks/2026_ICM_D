"""
约束管理与对偶变量提取

论文章节: Section 5.3 (Constraints - Manager)

功能:
- ConstraintDualInfo: 对偶变量信息
- build_all_constraints(): 构建所有约束
- check_feasibility(): 检查可行性
- extract_dual_variables(): 提取对偶变量
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional, Any, TYPE_CHECKING
import numpy as np

if TYPE_CHECKING:
    from src.scenarios.ambiguity import MomentAmbiguitySet
    import cvxpy as cp

from src.core.state import State
from src.core.types import Decision
from src.core.params import FixedParameters, ConfigurableParameters
from src.scenarios.generator import ScenarioSet

from src.solver.constraints.cvar import cvar_value, cvar_budget_constraint
from src.solver.constraints.league import salary_cap_constraint, roster_size_constraint, trade_rules_constraint
from src.solver.constraints.financial import debt_constraint, competitiveness_constraint


@dataclass
class ConstraintDualInfo:
    """
    约束对偶信息 (T003)
    
    用于输出论文要求的 λ_CVaR 等影子价格。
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
    
    Returns:
        violations: {constraint_name: violation_amount}
    """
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
    
    # 债务约束
    violations['debt'] = debt_constraint(
        current_debt=state.finance.debt,
        max_debt=params.D_max,
    )
    
    # 流动性约束
    expected_profit = np.mean(profit_scenarios)
    current_cash = state.finance.cash + expected_profit
    violations['liquidity'] = max(0.0, params.C_min - current_cash)
    
    # DSCR 约束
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
    
    # 交易规则约束
    violations['trade_rules'] = trade_rules_constraint(
        trade_decision=decision.trade,
        current_picks=state.draft_picks if hasattr(state, 'draft_picks') else 7,
        stepien_limit=2,
    )
    
    # 竞争力约束 - FR-A08 修复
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
    
    # CVaR 约束
    cvar, var = cvar_value(
        profit_scenarios=profit_scenarios,
        probabilities=scenario_set.get_probabilities(),
        alpha=params.alpha,
    )
    violations['cvar'] = -cvar
    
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
    
    Returns:
        (is_feasible, violated_constraints): 是否可行，违反的约束列表
    """
    violated = []
    
    for name, violation in violations.items():
        if name == 'cvar':
            continue
        if violation > tolerance:
            violated.append(f"{name}: {violation:.6f}")
    
    return len(violated) == 0, violated


def extract_dual_variables(
    problem: 'cp.Problem',
    constraint_map: Dict[str, Any],
) -> ConstraintDualInfo:
    """
    提取 CVXPY 问题的对偶变量 (影子价格)
    """
    dual_info = ConstraintDualInfo()
    
    for name, constraint in constraint_map.items():
        if constraint is None:
            continue
        
        try:
            dual_value = constraint.dual_value
            if dual_value is None:
                continue
            
            if isinstance(dual_value, np.ndarray):
                dual_value = float(np.sum(np.abs(dual_value)))
            else:
                dual_value = float(abs(dual_value))
            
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
