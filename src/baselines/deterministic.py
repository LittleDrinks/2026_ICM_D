"""
B3 基线: Deterministic (无 DRO/CVaR)

使用确定性优化，忽略不确定性。

论文章节: Section 8.1 (Baseline Comparisons)
功能需求: FR-H03
"""

from typing import List, Optional
import numpy as np

from src.core.state import State
from src.core.types import Decision, SolverStatus
from src.core.params import InputParameters
from src.scenarios.generator import ScenarioSet
from src.solver.objective import SolverResult, compute_scenario_objectives
from src.models.finance import compute_profit
from src.models.performance import (
    compute_ts_raw,
    compute_chemistry,
    compute_injury_dro,
    compute_staff_effect,
    compute_ts_adj,
    wins_from_strength,
)


class DeterministicBaseline:
    """
    B3 基线: Deterministic
    
    使用确定性优化，假设场景为期望值场景。
    不使用 DRO 或 CVaR。
    """
    
    def __init__(self, params: InputParameters):
        """
        初始化基线
        
        Args:
            params: 输入参数
        """
        self.params = params
    
    @property
    def name(self) -> str:
        return "B3: Deterministic (No DRO/CVaR)"
    
    @property
    def description(self) -> str:
        return "确定性优化，忽略不确定性"
    
    def solve(
        self,
        state: State,
        scenario_set: Optional[ScenarioSet] = None,
    ) -> SolverResult:
        """
        求解当前状态的最优决策
        
        使用简单的贪婪搜索代替随机优化。
        
        Args:
            state: 当前状态
            scenario_set: 场景集（可选，用于评估）
            
        Returns:
            SolverResult: 求解结果
        """
        import time
        start_time = time.time()
        
        # 简单策略：使用默认决策，微调关键参数
        best_decision = Decision()
        best_profit = float('-inf')
        
        # 网格搜索关键参数
        for p_reg in [0.8, 1.0, 1.2]:
            for n_spon in [5, 10, 15]:
                decision = Decision()
                decision.ticketing.p_reg = p_reg
                decision.merch.n_spon = n_spon
                
                # 计算确定性利润
                ts_raw = compute_ts_raw(state.roster)
                chem = compute_chemistry(state.chemistry)
                median_scenario = scenario_set.scenarios[scenario_set.size // 2] if scenario_set else None
                injury_dro = compute_injury_dro(
                    roster=state.roster,
                    scenario_injury_rates=median_scenario.injury_rates if median_scenario else None,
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
                
                profit = compute_profit(state, decision, wins)
                
                if profit > best_profit:
                    best_profit = profit
                    best_decision = decision
        
        solve_time = time.time() - start_time
        
        # 如果有场景集，计算场景统计
        expected_profit = best_profit
        cvar_profit = best_profit
        worst_case = best_profit
        
        if scenario_set is not None:
            profits = compute_scenario_objectives(
                state, best_decision, scenario_set, self.params.configurable
            )
            expected_profit = float(np.mean(profits))
            cvar_profit = scenario_set.cvar(profits, self.params.fixed.alpha)
            worst_case = float(np.min(profits))
        
        return SolverResult(
            t=state.t,
            status=SolverStatus.OPTIMAL,
            decision=best_decision,
            objective_value=best_profit,
            iterations=9,  # 3x3 网格
            solve_time=solve_time,
            expected_profit=expected_profit,
            cvar_profit=cvar_profit,
            worst_case_profit=worst_case,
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
        from src.models.finance import compute_total_revenue, compute_total_cost
        
        results = []
        state = initial_state.copy()
        
        for t in range(n_months):
            state.t = t
            result = self.solve(state, scenario_set)
            results.append(result)
            
            # 状态更新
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
