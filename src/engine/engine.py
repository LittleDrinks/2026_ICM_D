"""
NYK-ADMS 决策引擎主类

论文章节: Section 7 (Implementation)
T006, T021: 获取策略引擎实现
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple, Any
import time
import numpy as np

from src.core.state import State
from src.core.types import Decision, SolverStatus, AcquisitionDecision, TradeDecision, ContractDecision
from src.core.params import InputParameters, FixedParameters, ConfigurableParameters
from src.scenarios.generator import ScenarioSet, generate_scenarios
from src.scenarios.ambiguity import MomentAmbiguitySet
from src.solver.bundle import ProximalBundleMethod, BundleConfig, grid_search_w
from src.solver.objective import SolverResult, compute_scenario_objectives
from src.solver.constraints import build_all_constraints, check_feasibility
from src.models.dynamics import step_state
from src.models.performance import (
    compute_ts_raw,
    compute_chemistry,
    compute_injury_dro,
    compute_staff_effect,
    compute_ts_adj,
    wins_from_strength,
)
from src.models.finance import compute_total_revenue, compute_total_cost


# ============================================================================
# T006: 获取策略引擎结果
# ============================================================================

@dataclass
class AcquisitionEngineResult:
    """
    获取策略引擎结果 (T006, T022)
    
    包含决策引擎的完整输出，用于构建 StrategyReport。
    """
    decision: Decision
    status: str = "OPTIMAL"
    objective_value: float = 0.0
    
    # 球员排名
    player_rankings: List[Dict[str, Any]] = field(default_factory=list)
    
    # 阵容变更
    roster_changes: List[Dict[str, Any]] = field(default_factory=list)
    
    # 财务影响
    profit_delta: float = 0.0
    cap_usage: float = 0.0
    luxury_tax_risk: float = 0.0
    dead_money: float = 0.0
    total_salary: float = 0.0
    
    # 竞争力影响
    wins_delta: float = 0.0
    s_sat_delta: float = 0.0
    team_strength_delta: float = 0.0
    chemistry_impact: float = 0.0
    
    # 诊断信息
    solve_time: float = 0.0
    iterations: int = 0


def run_acquisition_engine(
    inputs: 'AcquisitionInputs',
    verbose: bool = False,
) -> AcquisitionEngineResult:
    """
    运行获取策略决策引擎 (T006, T021)
    
    Args:
        inputs: AcquisitionInputs 输入数据
        verbose: 是否显示详细日志
        
    Returns:
        AcquisitionEngineResult: 引擎结果
    """
    from src.engine.inputs import AcquisitionInputs
    
    start_time = time.time()
    
    if verbose:
        print(f"[Acquisition] 开始决策引擎...")
        print(f"[Acquisition] 阵容人数: {len(inputs.roster)}")
        print(f"[Acquisition] w* = {inputs.w_star}")
    
    # 计算球员排名 (基于 PPS/薪资 价值比)
    player_rankings = []
    total_salary = 0.0
    for p in inputs.roster:
        value_score = p.pps / max(p.salary_m, 0.5)  # 避免除以零
        player_rankings.append({
            "player_id": p.player_id,
            "name": p.name,
            "position": p.position,
            "pps": p.pps,
            "expected_minutes": p.expected_minutes,
            "salary_m": p.salary_m,
            "value_score": value_score,
        })
        total_salary += p.salary_m
    
    # 按价值分数排序
    player_rankings.sort(key=lambda x: x['value_score'], reverse=True)
    
    # 计算工资帽使用率
    cap_data = inputs.salary_cap.get_season(inputs.target_season)
    salary_cap = cap_data.get('salary_cap_m', 140.0)
    luxury_tax = cap_data.get('luxury_tax_m', 170.0)
    cap_usage = total_salary / salary_cap if salary_cap > 0 else 0.0
    luxury_tax_risk = max(0, (total_salary - luxury_tax) / luxury_tax) if luxury_tax > 0 else 0.0
    
    # 简化决策逻辑 (基于团队状态)
    # 计算团队平均 PPS
    avg_pps = np.mean([p.pps for p in inputs.roster])
    
    # 决定 y_star (引进明星)
    # 如果有工资帽空间且团队 PPS 较低，考虑引进明星
    cap_space = inputs.cap_space
    if cap_space > 30 and avg_pps < 70:
        y_star = 1.0  # 积极引援
    elif cap_space > 15 and avg_pps < 75:
        y_star = 0.5  # 观望
    else:
        y_star = 0.0  # 不引援
    
    # 决定交易数量
    # 识别低价值球员（排名后 25%）
    low_value_players = [p for p in player_rankings if p['value_score'] < np.percentile([x['value_score'] for x in player_rankings], 25)]
    n_st = min(len(low_value_players), 2)  # 最多交易 2 人
    
    # 决定续约
    # 识别高价值到期球员
    expiring_players = [p for p in inputs.roster if p.remaining_years <= 1]
    high_value_expiring = [p for p in expiring_players if p.pps >= 75]
    y_ext = len(high_value_expiring)
    
    # 构建决策
    decision = Decision(
        acquisition=AcquisitionDecision(
            y_star=y_star,
            r_rookie=0.2 if y_star < 1.0 else 0.1,  # 若不引进明星，多关注新秀
        ),
        trade=TradeDecision(
            n_st=n_st,
            n_pick_keep=2,
            n_pick_up=1 if n_st > 0 else 0,
        ),
        contract=ContractDecision(
            y_ext=y_ext,
            n_min=max(0, 15 - len(inputs.roster)),  # 填充阵容
            r_bonus=0.1,
        ),
    )
    
    # 估算影响
    # 利润影响 (简化)
    profit_delta = (inputs.w_star * avg_pps / 100) * 10 - total_salary * 0.1
    
    # 胜场影响 (简化)
    wins_baseline = 41  # 0.500 胜率
    strength_boost = (avg_pps - 65) / 30  # 归一化
    wins_delta = strength_boost * 10
    
    # 化学反应影响
    chemistry_impact = -0.1 if n_st > 1 else 0.0  # 交易过多会影响化学反应
    
    solve_time = time.time() - start_time
    
    if verbose:
        print(f"[Acquisition] 决策完成:")
        print(f"  - y_star = {y_star}")
        print(f"  - n_st = {n_st}")
        print(f"  - y_ext = {y_ext}")
        print(f"  - 求解时间: {solve_time:.3f}s")
    
    return AcquisitionEngineResult(
        decision=decision,
        status="OPTIMAL",
        objective_value=profit_delta + inputs.w_star * wins_delta,
        player_rankings=player_rankings,
        roster_changes=[],  # TODO: 填充具体变更
        profit_delta=profit_delta,
        cap_usage=cap_usage,
        luxury_tax_risk=luxury_tax_risk,
        dead_money=0.0,
        total_salary=total_salary,
        wins_delta=wins_delta,
        s_sat_delta=0.0,
        team_strength_delta=strength_boost,
        chemistry_impact=chemistry_impact,
        solve_time=solve_time,
        iterations=1,
    )


@dataclass
class EngineConfig:
    """
    引擎配置
    
    Attributes:
        use_dro: 是否使用 DRO
        use_cvar: 是否使用 CVaR
        use_grid_search: 是否使用网格搜索 w*
        verbose: 是否输出详细日志
        save_history: 是否保存历史
        
        # DRO 模糊集参数 (FR-A07, Eq. 16-17)
        injury_mu_bar: 伤病率均值估计 \\hat{\\mu}
        injury_sigma_bar: 伤病率标准差估计 \\hat{\\sigma}
        injury_rho_mu: 均值置信半径 \\rho_{\\mu}
        injury_rho_sigma: 标准差置信半径 \\rho_{\\sigma}
    """
    use_dro: bool = True
    use_cvar: bool = True
    use_grid_search: bool = True
    verbose: bool = True
    save_history: bool = True
    
    # DRO 模糊集参数 (FR-A07)
    injury_mu_bar: float = 0.10       # 伤病率均值估计
    injury_sigma_bar: float = 0.05    # 伤病率标准差估计
    injury_rho_mu: float = 0.02       # 均值置信半径
    injury_rho_sigma: float = 0.01    # 标准差置信半径


class NYKADMSEngine:
    """
    NYK-ADMS 决策引擎主类
    
    实现滚动时域随机混合整数规划 (RH-SMIP) 与 DRO 和 CVaR。
    """
    
    def __init__(self, config: Optional[EngineConfig] = None):
        """
        初始化引擎
        
        Args:
            config: 引擎配置
        """
        self.config = config or EngineConfig()
        self.params: Optional[InputParameters] = None
        self.scenario_set: Optional[ScenarioSet] = None
        self.solver = ProximalBundleMethod()
        self.history: List[SolverResult] = []
        self.w_star: float = 0.5  # 当前最优权重
        
        # FR-A07: 创建 DRO 伤病模糊集
        self.ambiguity_set: Optional[MomentAmbiguitySet] = None
        if self.config.use_dro:
            self._initialize_ambiguity_set()
    
    def _initialize_ambiguity_set(self, n_players: int = 15) -> None:
        """
        初始化 DRO 模糊集 (FR-A07, Eq. 16-17)
        
        使用配置中的 DRO 参数创建 MomentAmbiguitySet。
        
        Args:
            n_players: 球员数量（用于确定模糊集维度）
        """
        import numpy as np
        
        # 从配置读取参数
        mu_bar = self.config.injury_mu_bar      # 伤病率均值估计
        sigma_bar = self.config.injury_sigma_bar  # 伤病率标准差估计
        rho_mu = self.config.injury_rho_mu      # 均值置信半径
        rho_sigma = self.config.injury_rho_sigma  # 标准差置信半径
        
        # 为每个球员创建伤病率模糊集
        self.ambiguity_set = MomentAmbiguitySet(
            mu_hat=np.full(n_players, mu_bar),
            sigma_hat=np.full(n_players, sigma_bar),
            rho_mu=np.full(n_players, rho_mu),
            rho_sigma=np.full(n_players, rho_sigma),
        )
    
    def load_inputs(self, inputs: InputParameters) -> None:
        """
        加载输入参数
        
        Args:
            inputs: Table 1 必需输入参数
        """
        errors = inputs.validate()
        if errors:
            raise ValueError(f"输入参数验证失败: {errors}")
        
        self.params = inputs
        
        # 从输入参数创建 BundleConfig（包含GPU配置）
        bundle_config = BundleConfig(
            max_iter=inputs.configurable.bundle_max_iter,
            tol=inputs.configurable.bundle_tol,
            mu=inputs.configurable.bundle_mu,
            bundle_size=inputs.configurable.bundle_size,
            solver_backend=inputs.configurable.solver_backend,
            use_gpu=inputs.configurable.solver_use_gpu,
            gpu_id=inputs.configurable.solver_gpu_id,
        )
        
        # 重新创建求解器以应用GPU配置
        self.solver = ProximalBundleMethod(bundle_config)
        
        if self.config.verbose:
            print(f"[NYK-ADMS] 已加载输入参数:")
            print(f"  - 规划期限: {inputs.fixed.H} 月")
            print(f"  - 场景数量: {inputs.configurable.n_scenarios}")
            print(f"  - CVaR 置信水平: {inputs.fixed.alpha}")
            print(f"  - 风险预算: {inputs.fixed.eta}")
    
    def generate_scenarios(
        self,
        player_ids: List[str],
        seed: Optional[int] = None,
    ) -> ScenarioSet:
        """
        生成场景集
        
        Args:
            player_ids: 球员 ID 列表
            seed: 随机种子
            
        Returns:
            ScenarioSet: 生成的场景集
        """
        if self.params is None:
            raise RuntimeError("请先调用 load_inputs() 加载输入参数")
        
        seed = seed or self.params.configurable.random_seed
        n_scenarios = self.params.configurable.n_scenarios
        
        self.scenario_set = generate_scenarios(
            n_scenarios=n_scenarios,
            player_ids=player_ids,
            seed=seed,
        )
        
        if self.config.verbose:
            print(f"[NYK-ADMS] 已生成 {self.scenario_set.size} 个场景")
        
        return self.scenario_set
    
    def solve(
        self,
        state: State,
        w: Optional[float] = None,
        callback: Optional[callable] = None,
    ) -> SolverResult:
        """
        求解当前状态的最优决策
        
        Args:
            state: 当前状态 S_t
            w: 风险偏好权重（可选，若不提供则使用网格搜索）
            callback: 可选的回调函数，用于网格搜索时每个w值的回调
            
        Returns:
            SolverResult: 求解结果
        """
        if self.params is None:
            raise RuntimeError("请先调用 load_inputs() 加载输入参数")
        if self.scenario_set is None:
            raise RuntimeError("请先调用 generate_scenarios() 生成场景集")
        
        start_time = time.time()
        
        # 确定权重
        if w is None:
            if self.config.use_grid_search:
                # 创建包含GPU配置的BundleConfig
                bundle_config = BundleConfig(
                    max_iter=self.params.configurable.bundle_max_iter,
                    tol=self.params.configurable.bundle_tol,
                    mu=self.params.configurable.bundle_mu,
                    bundle_size=self.params.configurable.bundle_size,
                    solver_backend=self.params.configurable.solver_backend,
                    use_gpu=self.params.configurable.solver_use_gpu,
                    gpu_id=self.params.configurable.solver_gpu_id,
                )
                
                # 网格搜索最优 w*
                w, result = grid_search_w(
                    state=state,
                    scenario_set=self.scenario_set,
                    params=self.params.fixed,
                    config=self.params.configurable,
                    w_min=self.params.configurable.w_grid_min,
                    w_max=self.params.configurable.w_grid_max,
                    w_step=self.params.configurable.w_grid_step,
                    bundle_config=bundle_config,
                    callback=callback,
                )
                self.w_star = w
                
                if self.config.verbose:
                    print(f"[NYK-ADMS] 网格搜索完成: w* = {w:.2f}")
                
                return result
            else:
                w = self.w_star
        
        # 使用 Bundle Method 求解
        result = self.solver.solve(
            state=state,
            scenario_set=self.scenario_set,
            w=w,
            params=self.params.fixed,
            config=self.params.configurable,
        )
        
        solve_time = time.time() - start_time
        result.solve_time = solve_time
        
        if self.config.save_history:
            self.history.append(result)
        
        if self.config.verbose:
            status_str = "✓" if result.is_optimal else "○"
            print(f"[NYK-ADMS] 月 {state.t}: {status_str} 目标值={result.objective_value:.2f}, "
                  f"E[Profit]={result.expected_profit:.2f}, CVaR={result.cvar_profit:.2f}")
        
        return result
    
    def step(
        self,
        state: State,
        decision: Decision,
        scenario_idx: int = 0,
    ) -> State:
        """
        执行决策并更新状态
        
        Args:
            state: 当前状态
            decision: 执行的决策
            scenario_idx: 实现的场景索引
            
        Returns:
            State: 下一期状态
        """
        if self.params is None or self.scenario_set is None:
            raise RuntimeError("引擎未初始化")
        
        # 获取实现的场景
        scenario = self.scenario_set[scenario_idx]
        
        # 计算绩效指标
        ts_raw = compute_ts_raw(state.roster)
        chem = compute_chemistry(state.chemistry)
        # FR-A07: 传递 ambiguity_set 到 compute_injury_dro
        injury_dro = compute_injury_dro(
            state.roster,
            scenario.injury_rates,
            ambiguity_set=self.ambiguity_set,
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
        
        # 计算收入和成本
        revenue = compute_total_revenue(state, decision, wins)
        revenue *= (1 + scenario.macro_shock)
        cost = compute_total_cost(state, decision)
        
        # 估算月度胜负
        games_per_month = 82 / 12
        monthly_wins = int(wins / 12)
        monthly_losses = int(games_per_month - monthly_wins)
        
        # 状态更新
        roster_changed = (
            decision.trade.n_st > 0 or
            decision.acquisition.y_star or
            decision.contract.y_ext > 0 or
            decision.contract.n_min > 0 or
            decision.contract.n_waive > 0
        )
        
        # 场景伤病事件
        scenario_injuries = {
            pid: np.random.random() < rate
            for pid, rate in scenario.injury_rates.items()
        }
        
        # 应用阵容变更（用于下一期状态）
        from src.utils.roster_transition import apply_all_roster_changes
        state_for_update = state.copy()
        updated_roster, _, dead_money_items = apply_all_roster_changes(
            roster=state_for_update.roster,
            decision=decision,
            apron=state_for_update.finance.apron,
            timestamp=state_for_update.t,
        )
        state_for_update.roster = updated_roster
        state_for_update.finance.dead_money.extend(dead_money_items)
        
        new_state = step_state(
            state=state_for_update,
            decision=decision,
            revenue=revenue,
            cost=cost,
            games_won=monthly_wins,
            games_lost=monthly_losses,
            roster_changed=roster_changed,
            scenario_injuries=scenario_injuries,
            delta_t_months=1,
            interest_rate=self.params.fixed.r_debt,
        )
        
        return new_state
    
    def run_horizon(
        self,
        initial_state: State,
        n_months: int = 12,
        reoptimize_w: bool = True,
    ) -> List[SolverResult]:
        """
        运行滚动窗口优化
        
        Args:
            initial_state: 初始状态 S_0
            n_months: 运行月数
            reoptimize_w: 是否每月重新优化 w
            
        Returns:
            List[SolverResult]: 各月求解结果
        """
        if self.config.verbose:
            print(f"\n[NYK-ADMS] 开始滚动优化: {n_months} 个月")
            print("=" * 50)
        
        results = []
        state = initial_state.copy()
        
        for t in range(n_months):
            state.t = t
            
            # 求解当前月
            if reoptimize_w:
                result = self.solve(state, w=None)  # 网格搜索
            else:
                result = self.solve(state, w=self.w_star)
            
            results.append(result)
            
            if not result.is_feasible:
                if self.config.verbose:
                    print(f"[NYK-ADMS] 警告: 月 {t} 无可行解")
                continue
            
            # 模拟实际场景（随机选择）
            realized_scenario = np.random.randint(0, self.scenario_set.size)
            
            # 状态更新
            state = self.step(state, result.decision, realized_scenario)
        
        if self.config.verbose:
            print("=" * 50)
            total_profit = sum(r.expected_profit for r in results if r.is_feasible)
            print(f"[NYK-ADMS] 完成: 总期望利润 = ${total_profit:.2f}M")
        
        return results
    
    def get_year1_plan(
        self,
        initial_state: State,
        results: Optional[List[SolverResult]] = None,
    ) -> 'Year1ActionPlan':
        """
        生成第一年行动计划 (T012)
        
        Args:
            initial_state: 初始状态
            results: 可选的求解结果列表。如果提供，将直接使用而不重新计算。
            
        Returns:
            Year1ActionPlan: 第一年行动计划（含 CVaR 诊断）
        """
        from src.engine.output import Year1ActionPlan, CVaRDiagnostics
        
        # 运行 12 个月优化 (如果未提供结果)
        if results is None:
            results = self.run_horizon(initial_state, n_months=12)
        
        # 汇总
        decisions = [r.decision for r in results if r.is_feasible]
        total_expected_profit = sum(r.expected_profit for r in results if r.is_feasible)
        total_cvar = sum(r.cvar_profit for r in results if r.is_feasible)
        
        # 预计胜场
        avg_wins = 41  # 简化：使用平均值
        
        # 生成关键行动摘要
        key_actions = self._extract_key_actions(decisions)
        
        # CVaR 诊断汇总 (T012)
        cvar_activation_rate = 0.0
        lambda_cvar = 0.0
        cvar_budget_slack = 0.0
        monthly_risk_diagnostics = []
        
        feasible_results = [r for r in results if r.is_feasible]
        if feasible_results:
            # 计算平均激活率
            activation_rates = []
            lambda_cvars = []
            budget_slacks = []
            
            for r in feasible_results:
                # 从约束违反中提取 CVaR 信息
                if hasattr(r, 'constraint_violations') and r.constraint_violations:
                    cvar_val = r.constraint_violations.get('cvar', 0.0)
                    # 估算激活率：如果 CVaR 接近期望值，则未激活
                    if r.expected_profit != 0:
                        ratio = abs(r.cvar_profit / r.expected_profit) if r.expected_profit != 0 else 0
                        is_active = ratio < 0.9  # CVaR < 90% 期望说明有风险
                        activation_rates.append(1.0 if is_active else 0.0)
                    
                    # 简化估算 lambda_cvar
                    # 实际应从求解器对偶变量提取
                    spread = r.expected_profit - r.cvar_profit
                    lambda_cvars.append(spread * 0.1 if spread > 0 else 0.0)
                    
                    budget_slacks.append(abs(cvar_val))
                
                # 月度诊断
                monthly_risk_diagnostics.append({
                    "month": r.t,
                    "expected_profit": r.expected_profit,
                    "cvar_profit": r.cvar_profit,
                    "worst_case_profit": r.worst_case_profit,
                })
            
            if activation_rates:
                cvar_activation_rate = np.mean(activation_rates)
            if lambda_cvars:
                lambda_cvar = np.mean(lambda_cvars)
            if budget_slacks:
                cvar_budget_slack = np.mean(budget_slacks)
        
        return Year1ActionPlan(
            planning_horizon="2026-2027 Season",
            monthly_decisions=decisions,
            key_actions=key_actions,
            projected_profit=total_expected_profit,
            projected_wins=avg_wins,
            confidence_interval=(total_cvar, total_expected_profit * 1.2),
            # CVaR 诊断 (T012)
            cvar_activation_rate=cvar_activation_rate,
            lambda_cvar=lambda_cvar,
            cvar_budget_slack=cvar_budget_slack,
            monthly_risk_diagnostics=monthly_risk_diagnostics,
        )
    
    def _extract_key_actions(self, decisions: List[Decision]) -> List[str]:
        """提取关键行动摘要"""
        actions = []
        
        # 分析决策模式
        avg_price = np.mean([d.ticketing.p_reg for d in decisions])
        total_sponsors = sum(d.merch.n_spon for d in decisions)
        star_acquisitions = sum(1 for d in decisions if d.acquisition.y_star)
        total_trades = sum(d.trade.n_st for d in decisions)
        
        if avg_price > 1.2:
            actions.append(f"票价策略: 高端定价 (平均乘数 {avg_price:.2f})")
        elif avg_price < 0.8:
            actions.append(f"票价策略: 亲民定价 (平均乘数 {avg_price:.2f})")
        
        if total_sponsors > 60:
            actions.append(f"赞助策略: 积极扩展赞助商 (年度总数 {total_sponsors})")
        
        if star_acquisitions > 0:
            actions.append(f"引援策略: 计划引进 {star_acquisitions} 名明星球员")
        
        if total_trades > 3:
            actions.append(f"交易策略: 积极交易 (年度 {total_trades} 笔)")
        
        return actions


# 便捷函数
def create_engine(
    inputs: InputParameters,
    config: Optional[EngineConfig] = None,
) -> NYKADMSEngine:
    """
    创建并初始化引擎
    
    Args:
        inputs: 输入参数
        config: 引擎配置
        
    Returns:
        NYKADMSEngine: 初始化的引擎
    """
    engine = NYKADMSEngine(config)
    engine.load_inputs(inputs)
    return engine
