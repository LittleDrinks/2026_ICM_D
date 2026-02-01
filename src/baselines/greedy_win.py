"""
B1 基线: Greedy Win (w=0)

只关注 CVaR（风险厌恶极端）。

论文章节: Section 8.1 (Baseline Comparisons)
功能需求: FR-H01
"""

from typing import List, Optional
from src.core.state import State
from src.core.types import Decision
from src.core.params import InputParameters
from src.scenarios.generator import ScenarioSet
from src.solver.bundle import ProximalBundleMethod, BundleConfig
from src.solver.objective import SolverResult


class GreedyWinBaseline:
    """
    B1 基线: Greedy Win
    
    使用 w=0，只优化 CVaR（最大化最差场景表现）。
    这是一种极端风险厌恶策略。
    """
    
    def __init__(self, params: InputParameters):
        """
        初始化基线
        
        Args:
            params: 输入参数
        """
        self.params = params
        self.w = 0.0  # 只看 CVaR
        self.solver = ProximalBundleMethod(BundleConfig(max_iter=50))
    
    @property
    def name(self) -> str:
        return "B1: Greedy Win (w=0)"
    
    @property
    def description(self) -> str:
        return "极端风险厌恶策略，只优化 CVaR（最差场景）"
    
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
            
            # 模拟状态更新（使用期望场景）
            ts_raw = compute_ts_raw(state.roster)
            chem = compute_chemistry(state.chemistry)
            ts_adj = compute_ts_adj(ts_raw, chem, 1.0, 1.0)
            wins = wins_from_strength(ts_adj)
            
            revenue = compute_total_revenue(state, result.decision, wins)
            cost = compute_total_cost(state, result.decision)
            
            state = step_state(
                state=state,
                decision=result.decision,
                revenue=revenue,
                cost=cost,
                games_won=int(wins / 12),
                games_lost=int((82 - wins) / 12),
            )
        
        return results
