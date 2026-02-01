"""
w* 权重校准模块

论文章节: Section 6.3 (Weight Calibration)
任务: T127-T130

实现网格搜索找到满足竞争力约束 S_sat >= 0.48 的最小可行 w*
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict
import numpy as np
import time

from src.core.state import State
from src.core.types import Decision, SolverStatus
from src.core.params import FixedParameters, ConfigurableParameters, InputParameters
from src.scenarios.generator import ScenarioSet
from src.solver.bundle import ProximalBundleMethod, BundleConfig, grid_search_w
from src.solver.objective import SolverResult


@dataclass
class CalibrationResult:
    """
    校准结果
    
    Attributes:
        w_star: 最优权重
        is_feasible: 是否找到可行解
        evaluations: 评估历史 [(w, feasible, objective, S_sat)]
        best_result: 最优结果
        total_time: 总耗时
    """
    w_star: float
    is_feasible: bool
    evaluations: List[Tuple[float, bool, float, float]] = field(default_factory=list)
    best_result: Optional[SolverResult] = None
    total_time: float = 0.0


@dataclass
class WStarSearchConfig:
    """
    WStarSearch 配置
    
    Attributes:
        w_min: 权重下界
        w_max: 权重上界
        w_step: 网格步长
        s_sat_threshold: 竞争力约束阈值 (默认 0.48)
        horizon_months: 评估期限（月数）
        verbose: 是否输出详细信息
    """
    w_min: float = 0.0
    w_max: float = 1.0
    w_step: float = 0.05
    s_sat_threshold: float = 0.48
    horizon_months: int = 24
    verbose: bool = True


class WStarSearch:
    """
    w* 网格搜索类
    
    实现论文 FR-G02 要求的网格搜索：
    - 遍历 w ∈ {0, 0.05, 0.10, ..., 1.0}
    - 对每个 w 调用完整 RH-SMIP 求解器
    - 验证 24 个月内 S_sat >= 0.48
    - 返回满足约束的最小可行 w*
    """
    
    def __init__(
        self,
        params: InputParameters,
        config: Optional[WStarSearchConfig] = None,
        bundle_config: Optional[BundleConfig] = None,
    ):
        """
        初始化 WStarSearch
        
        Args:
            params: 输入参数
            config: 搜索配置
            bundle_config: Bundle Method 配置
        """
        self.params = params
        self.config = config or WStarSearchConfig()
        self.bundle_config = bundle_config
        self.solver = ProximalBundleMethod(bundle_config)
        self.evaluations: List[Tuple[float, bool, float, float]] = []
    
    def evaluate_w(
        self,
        w: float,
        initial_state: State,
        scenario_set: ScenarioSet,
    ) -> Tuple[bool, float, List[float]]:
        """
        评估给定 w 的可行性 (T128)
        
        论文要求 (Eq. 2, 修复 I4):
          对给定 w 调用完整 RH-SMIP 求解器，评估 horizon_months 个月内
          S_{sat}(Wins_t) >= S^{min} = 0.48 是否满足。
        
        LaTeX notation:
          S_{sat}(Wins_t) = \frac{K}{1 + \exp(-r(Wins_t - W_0))} \ge S^{min}
        
        Args:
            w: 待评估的权重
            initial_state: 初始状态
            scenario_set: 场景集
            
        Returns:
            (is_feasible, objective, s_sat_history):
                - is_feasible: 是否满足竞争力约束
                - objective: 目标函数值
                - s_sat_history: 各月 S_sat 值
        """
        from src.models.dynamics import step_state
        from src.models.performance import (
            compute_ts_raw,
            compute_chemistry,
            compute_injury_dro,
            compute_staff_effect,
            compute_ts_adj,
            wins_from_strength,
            compute_competitiveness,
        )
        
        state = initial_state.copy()
        s_sat_history = []
        total_objective = 0.0
        all_feasible = True
        
        for t in range(self.config.horizon_months):
            state.t = t
            
            # 求解当前月
            result = self.solver.solve(
                state=state,
                scenario_set=scenario_set,
                w=w,
                params=self.params.fixed,
                config=self.params.configurable,
            )
            
            if not result.is_feasible:
                all_feasible = False
                s_sat_history.append(0.0)
                continue
            
            total_objective += result.objective_value
            
            # 计算胜场数 (修复 I4: 正确计算胜场再传入 compute_competitiveness)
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
            )  # Eq. 3: Wins = a0 + a1 * TS_adj
            
            # 计算竞争力饱和度 S_sat (Eq. 22)
            s_sat = compute_competitiveness(wins)  # 修复 I4: 传入 wins 而不是 (roster, chemistry, w)
            s_sat_history.append(s_sat)
            
            # 检查竞争力约束 (Eq. 2)
            if s_sat < self.config.s_sat_threshold:
                all_feasible = False
            
            # 状态更新（使用中位数场景）
            median_scenario = scenario_set.size // 2
            state = step_state(
                state=state,
                decision=result.decision,
                params=self.params.fixed,
                scenario=scenario_set.scenarios[median_scenario],
            )
        
        return all_feasible, total_objective, s_sat_history
    
    def grid_search(
        self,
        initial_state: State,
        scenario_set: ScenarioSet,
    ) -> Tuple[float, bool]:
        """
        网格搜索最小可行 w* (T129)
        
        遍历 w ∈ {w_min, w_min+step, ..., w_max}，
        找到满足竞争力约束的最小 w*。
        
        Args:
            initial_state: 初始状态
            scenario_set: 场景集
            
        Returns:
            (w_star, found_feasible): 最优权重和是否找到可行解
        """
        w_values = np.arange(
            self.config.w_min,
            self.config.w_max + self.config.w_step / 2,
            self.config.w_step,
        )
        
        self.evaluations = []
        best_w = None
        found_feasible = False
        
        if self.config.verbose:
            print(f"\n[WStarSearch] 开始网格搜索: w ∈ [{self.config.w_min}, {self.config.w_max}], 步长 {self.config.w_step}")
            print(f"[WStarSearch] 竞争力阈值: S_sat >= {self.config.s_sat_threshold}")
            print("=" * 60)
        
        for w in w_values:
            is_feasible, objective, s_sat_history = self.evaluate_w(
                w=w,
                initial_state=initial_state,
                scenario_set=scenario_set,
            )
            
            # 记录评估结果
            min_s_sat = min(s_sat_history) if s_sat_history else 0.0
            self.evaluations.append((w, is_feasible, objective, min_s_sat))
            
            if self.config.verbose:
                status = "✓" if is_feasible else "✗"
                print(f"  w = {w:.2f}: {status} obj = {objective:.2f}, min(S_sat) = {min_s_sat:.3f}")
            
            # 找到第一个可行解（最小 w）
            if is_feasible and best_w is None:
                best_w = w
                found_feasible = True
        
        if self.config.verbose:
            print("=" * 60)
            if found_feasible:
                print(f"[WStarSearch] 结果: w* = {best_w:.2f}")
            else:
                print("[WStarSearch] 警告: 未找到可行 w*")
        
        return best_w if best_w is not None else self.config.w_max, found_feasible
    
    def run(
        self,
        initial_state: State,
        scenario_set: ScenarioSet,
    ) -> CalibrationResult:
        """
        完整校准流程 (T130)
        
        调用引擎 + 网格搜索 + 返回 w*
        
        Args:
            initial_state: 初始状态
            scenario_set: 场景集
            
        Returns:
            CalibrationResult: 校准结果
        """
        start_time = time.time()
        
        # 执行网格搜索
        w_star, found_feasible = self.grid_search(
            initial_state=initial_state,
            scenario_set=scenario_set,
        )
        
        # 如果找到可行解，获取该 w* 对应的最优结果
        best_result = None
        if found_feasible:
            # 用最优 w* 重新求解一次获取详细结果
            best_result = self.solver.solve(
                state=initial_state,
                scenario_set=scenario_set,
                w=w_star,
                params=self.params.fixed,
                config=self.params.configurable,
            )
        
        total_time = time.time() - start_time
        
        return CalibrationResult(
            w_star=w_star,
            is_feasible=found_feasible,
            evaluations=self.evaluations.copy(),
            best_result=best_result,
            total_time=total_time,
        )


def calibrate_w(
    initial_state: State,
    scenario_set: ScenarioSet,
    params: InputParameters,
    *,
    w_min: float = 0.0,
    w_max: float = 1.0,
    w_step: float = 0.05,
    s_sat_threshold: float = 0.48,
    horizon_months: int = 24,
    verbose: bool = True,
) -> CalibrationResult:
    """
    便捷函数：校准最优权重 w*
    
    Args:
        initial_state: 初始状态
        scenario_set: 场景集
        params: 输入参数
        w_min: 权重下界
        w_max: 权重上界
        w_step: 网格步长
        s_sat_threshold: 竞争力约束阈值
        horizon_months: 评估期限
        verbose: 是否输出详细信息
        
    Returns:
        CalibrationResult: 校准结果
    """
    config = WStarSearchConfig(
        w_min=w_min,
        w_max=w_max,
        w_step=w_step,
        s_sat_threshold=s_sat_threshold,
        horizon_months=horizon_months,
        verbose=verbose,
    )
    
    searcher = WStarSearch(params=params, config=config)
    return searcher.run(initial_state=initial_state, scenario_set=scenario_set)
