"""
B2 基线: Profit First (w=1)

只关注期望利润（风险中性）。

论文章节: Section 8.1 (Baseline Comparisons)
功能需求: FR-H02
"""

from typing import List, Optional
from src.core.state import State
from src.core.types import Decision
from src.core.params import InputParameters
from src.scenarios.generator import ScenarioSet
from src.solver.bundle import ProximalBundleMethod, BundleConfig
from src.solver.objective import SolverResult


class ProfitFirstBaseline:
    """
    B2 基线: Profit First
    
    使用 w=1，只优化期望利润（忽略风险）。
    这是一种风险中性策略。
    """
    
    def __init__(self, params: InputParameters):
        """
        初始化基线
        
        Args:
            params: 输入参数
        """
        self.params = params
        self.w = 1.0  # 只看期望
        self.solver = ProximalBundleMethod(BundleConfig(max_iter=50))
    
    @property
    def name(self) -> str:
        return "B2: Profit First (w=1)"
    
    @property
    def description(self) -> str:
        return "风险中性策略，只优化期望利润"
    
    def solve(
        self,
        state: State,
        scenario_set: ScenarioSet,
    ) -> SolverResult:
        """
        求解当前状态的最优决策
        
        Args:
            state: 当前状态
            scenario_set: 场景集
            
        Returns:
            SolverResult: 求解结果
        """
        return self.solver.solve(
            state=state,
            scenario_set=scenario_set,
            w=self.w,
            params=self.params.fixed,
            config=self.params.configurable,
        )
    
    def run_horizon(
        self,
        initial_state: State,
        scenario_set: ScenarioSet,
        n_months: int = 12,
    ) -> List[SolverResult]:
        """
        运行滚动优化
        
        Args:
            initial_state: 初始状态
            scenario_set: 场景集
            n_months: 月数
            
        Returns:
            List[SolverResult]: 各月结果
        """
        from src.models.dynamics import step_state
        from src.models.performance import (
            compute_ts_raw, compute_chemistry, compute_injury_dro,
            compute_staff_effect, compute_ts_adj, wins_from_strength
        )
        from src.models.finance import compute_total_revenue, compute_total_cost
        import numpy as np
        
        results = []
        state = initial_state.copy()
        
        for t in range(n_months):
            state.t = t
            result = self.solve(state, scenario_set)
            results.append(result)
            
            if not result.is_feasible:
                continue
            
            # 模拟状态更新
            ts_raw = compute_ts_raw(state.roster)
            chem = compute_chemistry(state.chemistry)
            median_scenario = scenario_set.scenarios[scenario_set.size // 2]
            injury_dro = compute_injury_dro(
                roster=state.roster,
                scenario_injury_rates=median_scenario.injury_rates,
            )
            staff = compute_staff_effect(
                coach_score=self.params.configurable.coach_effect,
                win_rate_recent=state.chemistry.win_rate_recent,
            )
            ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
            wins = wins_from_strength(
                ts_adj,
                a0=self.params.configurable.a0,
                a1=self.params.configurable.a1,
            )
            
            revenue = compute_total_revenue(state, result.decision, wins)
            cost = compute_total_cost(state, result.decision)
            
            from src.utils.roster_transition import apply_all_roster_changes
            state_for_update = state.copy()
            updated_roster, _, dead_money_items = apply_all_roster_changes(
                roster=state_for_update.roster,
                decision=result.decision,
                apron=state_for_update.finance.apron,
                timestamp=state_for_update.t,
            )
            state_for_update.roster = updated_roster
            state_for_update.finance.dead_money.extend(dead_money_items)
            
            roster_changed = (
                result.decision.trade.n_st > 0 or
                result.decision.acquisition.y_star or
                result.decision.contract.y_ext > 0 or
                result.decision.contract.n_min > 0 or
                result.decision.contract.n_waive > 0
            )
            
            state = step_state(
                state=state_for_update,
                decision=result.decision,
                revenue=revenue,
                cost=cost,
                games_won=int(wins / 12),
                games_lost=int((82 - wins) / 12),
                roster_changed=roster_changed,
            )
        
        return results
