"""
B1 基线: Greedy Win (w=0)

仅最大化绩效 Perf_t，不考虑利润。设 w=0 使目标函数只包含绩效项。

论文章节: Section 7 (Minimal Reproducible Experiment - Baselines)
论文原文: "B1: Greedy-Win --- maximize Perf_t only (set w=0)."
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
    
    使用 w=0，仅最大化绩效 Perf_t，不考虑利润 Profit_t。
    
    论文目标函数: max E[sum gamma^t (w*Profit + (1-w)*Perf)]
    当 w=0 时: max E[sum gamma^t * Perf_t]
    
    这是一种"只追求胜利"的策略，忽略财务可持续性。
    """
    
    def __init__(self, params: InputParameters):
        """
        初始化基线
        
        Args:
            params: 输入参数
        """
        self.params = params
        self.w = 0.0  # w=0: 仅最大化绩效 Perf_t，忽略利润
        self.solver = ProximalBundleMethod(BundleConfig(max_iter=50))
    
    @property
    def name(self) -> str:
        return "B1: Greedy Win (w=0)"
    
    @property
    def description(self) -> str:
        return "仅最大化绩效策略 (w=0)，忽略利润，只追求胜利"
    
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
