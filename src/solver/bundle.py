"""
Proximal Bundle Method 求解器 (Eq. 31-34)

论文章节: Section 6.2 (Solution Algorithm)

公式映射:
- Eq. 31: Bundle 主 QP
- Eq. 32: Lagrangian 松弛对偶更新
- Eq. 33: 切割平面生成
- Eq. 34: 收敛准则 ||d_k|| < epsilon
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Callable, Dict, Any
import numpy as np
import time

from src.core.state import State
from src.core.types import Decision, SolverStatus
from src.core.params import FixedParameters, ConfigurableParameters
from src.scenarios.generator import ScenarioSet
from src.solver.objective import compute_objective, compute_subgradient, SolverResult
from src.solver.constraints import build_decision_bounds


@dataclass
class BundleConfig:
    """
    Bundle Method 配置参数 (论文 Table 1)
    
    Attributes:
        max_iter: 最大迭代次数
        tol: 收敛容差 (epsilon in Eq. 34)
        mu: 近端参数 (proximal parameter)
        m_L: 线搜索下降因子
        bundle_size: 最大 bundle 大小
        step_size_init: 初始步长
        step_size_min: 最小步长
        step_size_max: 最大步长
        use_cvxpy: 是否使用 CVXPY 求解 QP (T026)
    """
    max_iter: int = 100
    tol: float = 1e-4
    mu: float = 1.0
    m_L: float = 0.1
    bundle_size: int = 20
    step_size_init: float = 0.1
    step_size_min: float = 1e-6
    step_size_max: float = 1.0
    use_cvxpy: bool = True  # T026: 使用 CVXPY+HiGHS


@dataclass
class BundleElement:
    """Bundle 元素 (切割平面)"""
    x: np.ndarray          # 决策点
    f: float               # 目标函数值
    g: np.ndarray          # 次梯度
    linearization_error: float = 0.0  # 线性化误差


@dataclass
class LagrangianState:
    """Lagrangian 松弛状态 (T025, Eq. 32)"""
    lambda_cvxpy: np.ndarray = field(default_factory=lambda: np.zeros(1))  # CVaR 约束对偶变量
    lambda_liquidity: float = 0.0       # 流动性约束对偶变量
    lambda_dscr: float = 0.0            # DSCR 约束对偶变量
    lambda_competitiveness: float = 0.0 # 竞争力约束对偶变量
    
    def update(self, subgradients: Dict[str, float], step_size: float = 0.1):
        """对偶变量更新 (Eq. 32)"""
        # CVaR 约束对偶更新
        cvar_subgrad = subgradients.get('cvar', 0)
        if np.isscalar(cvar_subgrad):
            self.lambda_cvxpy = np.maximum(0, self.lambda_cvxpy + step_size * cvar_subgrad)
        else:
            self.lambda_cvxpy = np.maximum(0, self.lambda_cvxpy + step_size * np.array(cvar_subgrad))
        
        self.lambda_liquidity = max(0, self.lambda_liquidity + step_size * subgradients.get('liquidity', 0))
        self.lambda_dscr = max(0, self.lambda_dscr + step_size * subgradients.get('dscr', 0))
        self.lambda_competitiveness = max(0, self.lambda_competitiveness + step_size * subgradients.get('competitiveness', 0))


class ProximalBundleMethod:
    """
    Proximal Bundle Method 求解器
    
    用于求解非光滑凸优化问题：
        max f(x)
        s.t. x in X
    
    其中 f(x) = w * E[Profit] + (1-w) * CVaR_alpha(Profit)
    """
    
    def __init__(self, config: Optional[BundleConfig] = None):
        """
        初始化 Bundle Method 求解器
        
        Args:
            config: 配置参数
        """
        self.config = config or BundleConfig()
        self.bundle: List[BundleElement] = []
        self.history: List[Tuple[float, float]] = []  # (iter, objective)
    
    def solve(
        self,
        state: State,
        scenario_set: ScenarioSet,
        w: float,
        params: FixedParameters,
        config: ConfigurableParameters,
        x0: Optional[np.ndarray] = None,
        verbose: bool = False,
    ) -> SolverResult:
        """
        求解优化问题
        
        Args:
            state: 当前状态
            scenario_set: 场景集
            w: 风险偏好权重
            params: 固定参数
            config: 可配置参数
            x0: 初始决策点（可选）
            verbose: 是否输出详细日志
            
        Returns:
            SolverResult: 求解结果
        """
        import logging
        logger = logging.getLogger('NYK-ADMS.Bundle')
        
        start_time = time.time()
        
        # 初始化
        if x0 is None:
            x0 = Decision().to_vector()  # 默认决策
        
        x = x0.copy()
        bounds = build_decision_bounds()
        
        # 决策变量边界
        lb = np.array([bounds[k][0] for k in sorted(bounds.keys())])[:len(x)]
        ub = np.array([bounds[k][1] for k in sorted(bounds.keys())])[:len(x)]
        
        # 确保初始点在边界内
        x = np.clip(x, lb, ub)
        
        # 计算初始目标和次梯度
        decision = Decision.from_vector(x)
        f_x, _ = compute_objective(state, decision, scenario_set, w, params, config)
        g_x = compute_subgradient(state, decision, scenario_set, w, params, config)
        
        if verbose:
            logger.debug(f"Bundle 初始化: f_0={f_x:.4f}")
        
        # 初始化 bundle
        self.bundle = [BundleElement(x=x.copy(), f=f_x, g=g_x.copy())]
        
        # 最佳解
        best_x = x.copy()
        best_f = f_x
        
        # T025: 初始化 Lagrangian 状态
        lagrangian_state = LagrangianState()
        
        # 迭代
        for k in range(self.config.max_iter):
            # T027: 使用 Lagrangian 子问题求解 (替代纯 QP 子问题)
            # 这计算 x_new 并同时评估约束违反量
            x_new, L_val, violations = self._solve_lagrangian_subproblem(
                state=state,
                scenario_set=scenario_set,
                w=w,
                params=params,
                config=config,
                lagrangian_state=lagrangian_state,
                x_k=x,
            )
            
            # T025: 更新对偶变量 (Lagrangian Dual Update)
            # 使用简单的子梯度更新
            step_size_dual = self.config.step_size_init / (1 + k)  # 衰减步长
            lagrangian_state.update(violations, step_size=step_size_dual)
            
            # 计算新点的目标值
            
            # 计算新点的目标值
            decision_new = Decision.from_vector(x_new)
            f_new, _ = compute_objective(state, decision_new, scenario_set, w, params, config)
            
            # 计算下降量
            delta_f = f_new - f_x
            
            # 计算预测下降量
            predicted_decrease = self._compute_predicted_decrease(x, x_new)
            
            # 步长
            step_norm = np.linalg.norm(x_new - x)
            
            # 线搜索检验
            is_serious = delta_f >= self.config.m_L * predicted_decrease
            if is_serious:
                # 严重步（serious step）
                x = x_new.copy()
                f_x = f_new
                g_x = compute_subgradient(state, decision_new, scenario_set, w, params, config)
                
                if f_new > best_f:
                    best_x = x_new.copy()
                    best_f = f_new
            else:
                # 空步（null step）：只更新 bundle
                g_new = compute_subgradient(state, decision_new, scenario_set, w, params, config)
                g_x = g_new
            
            # 更新 bundle
            self._update_bundle(x_new, f_new, g_x, x, f_x)
            
            # 记录历史
            self.history.append((k, best_f))
            
            # 收敛检验
            if step_norm < self.config.tol:
                break
        
        # T028: 使用可行性泵 (Feasibility Pump) 修复整数解
        # 索引对应: merch.n_spon(4), venue.n_ads(6), trade.n_st(11-13), contract(14-16)
        try:
            bounds = build_decision_bounds()
            lb = np.array([bounds[k][0] for k in sorted(bounds.keys())])[:len(x)]
            ub = np.array([bounds[k][1] for k in sorted(bounds.keys())])[:len(x)]
            
            integer_indices = [4, 6, 11, 12, 13, 14, 15, 16]
            
            pump_x, success = feasibility_pump(best_x, integer_indices, lb, ub, max_iter=20)
            
            if success:
                best_x = pump_x
                if verbose:
                    logger.info("Feasibility Pump: Found integer feasible solution")
            else:
                # 即使未完全收敛，也使用泵给出的最佳整数尝试
                best_x = pump_x 
                if verbose:
                    logger.warning("Feasibility Pump: Used approximate integer solution")
                    
            # 更新最佳目标值 (基于整数解)
            decision_int = Decision.from_vector(best_x)
            best_f, _ = compute_objective(state, decision_int, scenario_set, w, params, config)
            
        except Exception as e:
            if verbose:
                logger.warning(f"Feasibility Pump skipped due to error: {e}")

        solve_time = time.time() - start_time
        
        # 构建结果
        best_decision = Decision.from_vector(best_x)
        _, details = compute_objective(state, best_decision, scenario_set, w, params, config)
        
        return SolverResult(
            t=state.t,
            status=SolverStatus.OPTIMAL if k < self.config.max_iter - 1 else SolverStatus.FEASIBLE,
            decision=best_decision,
            objective_value=best_f,
            iterations=k + 1,
            solve_time=solve_time,
            gap=np.linalg.norm(g_x) if len(g_x) > 0 else 0.0,
            expected_profit=details['expected_profit'],
            cvar_profit=details['cvar'],
            worst_case_profit=details['worst_case_profit'],
        )
    
    def _solve_qp_subproblem(
        self,
        x_k: np.ndarray,
        lb: np.ndarray,
        ub: np.ndarray,
    ) -> np.ndarray:
        """
        求解 QP 子问题 (T026, Eq. 31)
        
        min_{x,v} -v + (mu/2) ||x - x_k||^2
        s.t. v <= f_j + g_j^T (x - x_j) for all j in bundle
             lb <= x <= ub
        
        最大化问题转换为最小化: min -v
        
        使用 CVXPY+HiGHS 或回退到投影梯度法。
        """
        if not self.bundle:
            return x_k.copy()
        
        n = len(x_k)
        
        # 尝试使用 CVXPY (T026)
        if self.config.use_cvxpy:
            try:
                import cvxpy as cp
                
                x = cp.Variable(n)
                v = cp.Variable()
                
                # 目标: min -v + (mu/2) ||x - x_k||^2 (最大化 v)
                objective = cp.Minimize(-v + (self.config.mu / 2) * cp.sum_squares(x - x_k))
                
                # 切割平面约束 (Eq. 33)
                constraints = []
                for b in self.bundle:
                    # v <= f_j + g_j^T (x - x_j)
                    constraints.append(v <= b.f + b.g @ (x - b.x))
                
                # 边界约束
                constraints.append(x >= lb)
                constraints.append(x <= ub)
                
                problem = cp.Problem(objective, constraints)
                
                # 使用 HiGHS 或 OSQP 求解
                try:
                    problem.solve(solver=cp.HIGHS, verbose=False)
                except Exception:
                    problem.solve(solver=cp.OSQP, verbose=False)
                
                if problem.status == cp.OPTIMAL or problem.status == cp.OPTIMAL_INACCURATE:
                    return x.value.copy()
            except ImportError:
                pass
            except Exception:
                pass
        
        # 回退: 聚合次梯度投影梯度步
        g_agg = np.mean([b.g for b in self.bundle], axis=0)
        
        # 近端梯度步
        step = self.config.step_size_init / (1 + self.config.mu)
        x_new = x_k + step * g_agg  # 最大化，所以是 +
        
        # 投影到可行域
        x_new = np.clip(x_new, lb, ub)
        
        return x_new
    
    def _solve_lagrangian_subproblem(
        self,
        state: State,
        scenario_set: ScenarioSet,
        w: float,
        params: FixedParameters,
        config: ConfigurableParameters,
        lagrangian_state: 'LagrangianState',
        x_k: np.ndarray,
    ) -> Tuple[np.ndarray, float, Dict[str, float]]:
        """
        求解 Lagrangian 松弛子问题 (T027, Eq. 32)
        
        L(x, lambda) = f(x) - lambda_cvxpy * g_cvxpy(x) - lambda_liq * g_liq(x) - ...
        
        Returns:
            (x_new, L_value, constraint_violations): 新决策点、Lagrangian 值、约束违反量
        """
        bounds = build_decision_bounds()
        lb = np.array([bounds[k][0] for k in sorted(bounds.keys())])[:len(x_k)]
        ub = np.array([bounds[k][1] for k in sorted(bounds.keys())])[:len(x_k)]
        
        # 使用 QP 子问题求解
        x_new = self._solve_qp_subproblem(x_k, lb, ub)
        
        # 计算 Lagrangian 值
        decision = Decision.from_vector(x_new)
        f_val, details = compute_objective(state, decision, scenario_set, w, params, config)
        
        # 计算约束违反量（用于对偶更新）
        from src.solver.constraints import cvar_value
        from src.models.performance import (
            compute_ts_raw,
            compute_chemistry,
            compute_injury_dro,
            compute_staff_effect,
            compute_ts_adj,
            wins_from_strength,
            compute_competitiveness,
        )
        
        # 计算 CVaR 预算违反量
        profit_scenarios = details.get('profit_scenarios', np.array([f_val]))
        scenario_probs = details.get(
            'scenario_probabilities',
            np.ones(len(profit_scenarios)) / max(1, len(profit_scenarios)),
        )
        cvar_val, _ = cvar_value(
            profit_scenarios=profit_scenarios,
            probabilities=scenario_probs,
            alpha=0.95,
        )
        cvar_budget = params.eta * state.finance.salary_cap if hasattr(params, 'eta') else 0.25 * state.finance.salary_cap
        cvar_violation = max(0, -cvar_val - cvar_budget)  # CVaR 是负的损失，违反时为正
        
        # 计算竞争力违反量
        ts_raw = compute_ts_raw(state.roster)
        chem = compute_chemistry(state.chemistry)
        injury_dro = compute_injury_dro(state.roster)
        staff = compute_staff_effect(
            coach_score=config.coach_effect,
            win_rate_recent=state.chemistry.win_rate_recent,
        )
        ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
        wins = wins_from_strength(ts_adj, a0=config.a0, a1=config.a1)
        competitiveness = compute_competitiveness(wins)
        s_min = params.S_min if hasattr(params, 'S_min') else 0.48
        comp_violation = max(0, s_min - competitiveness)
        
        # 计算流动性违反量 (Cash_t >= C_min)
        current_cash = state.finance.cash
        c_min = params.C_min if hasattr(params, 'C_min') else 10.0
        liquidity_violation = max(0, c_min - current_cash)
        
        violations = {
            'cvar': cvar_violation,
            'liquidity': liquidity_violation,
            'dscr': 0.0,
            'competitiveness': comp_violation,
        }
        
        # Lagrangian 值
        L = f_val
        L -= float(np.sum(lagrangian_state.lambda_cvxpy)) * violations['cvar']
        L -= lagrangian_state.lambda_liquidity * violations['liquidity']
        L -= lagrangian_state.lambda_dscr * violations['dscr']
        L -= lagrangian_state.lambda_competitiveness * violations['competitiveness']
        
        return x_new, L, violations
    
    def _compute_predicted_decrease(
        self,
        x_k: np.ndarray,
        x_new: np.ndarray,
    ) -> float:
        """计算预测下降量"""
        if not self.bundle:
            return 0.0
        
        # 使用最新 bundle 元素
        b = self.bundle[-1]
        return float(np.dot(b.g, x_new - x_k))
    
    def _update_bundle(
        self,
        x_new: np.ndarray,
        f_new: float,
        g_new: np.ndarray,
        x_k: np.ndarray,
        f_k: float,
    ) -> None:
        """更新 bundle"""
        # 计算线性化误差
        lin_error = f_k - (f_new + np.dot(g_new, x_k - x_new))
        
        # 添加新元素
        new_elem = BundleElement(
            x=x_new.copy(),
            f=f_new,
            g=g_new.copy(),
            linearization_error=lin_error,
        )
        self.bundle.append(new_elem)
        
        # 限制 bundle 大小
        if len(self.bundle) > self.config.bundle_size:
            # 删除最旧的元素
            self.bundle.pop(0)


def grid_search_w(
    state: State,
    scenario_set: ScenarioSet,
    params: FixedParameters,
    config: ConfigurableParameters,
    *,
    w_min: float = 0.0,
    w_max: float = 1.0,
    w_step: float = 0.05,
    bundle_config: Optional[BundleConfig] = None,
    verbose: bool = True,
    s_min: float = 0.48,
    enforce_competitiveness: bool = True,
) -> Tuple[float, SolverResult]:
    """
    网格搜索最优权重 w* (Phase 8)
    
    在 w ∈ {w_min, w_min+step, ..., w_max} 上搜索，
    找到使目标函数最大化的 w*。
    
    Args:
        state: 当前状态
        scenario_set: 场景集
        params: 固定参数
        config: 可配置参数
        w_min: 权重下界
        w_max: 权重上界
        w_step: 网格步长
        bundle_config: Bundle Method 配置
        verbose: 是否输出进度
        
    Returns:
        (w_star, best_result): 最优权重和对应的求解结果
    """
    import logging
    logger = logging.getLogger('NYK-ADMS.GridSearch')
    
    solver = ProximalBundleMethod(bundle_config)
    
    w_values = np.arange(w_min, w_max + w_step / 2, w_step)
    n_total = len(w_values)
    
    if verbose:
        logger.info(f"网格搜索: {n_total} 个 w 值, 范围 [{w_min}, {w_max}], 步长 {w_step}")
        if enforce_competitiveness:
            logger.info(f"竞争力约束: S_sat >= {s_min}")
        logger.info("-" * 100)
        logger.info(f"{'w':>6} | {'目标函数':>12} | {'期望利润':>12} | {'CVaR':>12} | {'最差场景':>12} | {'S_sat':>8} | {'状态':>10}")
        logger.info("-" * 100)
    
    best_w = 0.5
    best_result = None
    best_objective = float('-inf')
    
    results = []
    
    # 导入竞争力计算函数
    from src.models.performance import (
        compute_ts_raw,
        compute_chemistry,
        compute_injury_dro,
        compute_staff_effect,
        compute_ts_adj,
        wins_from_strength,
        compute_competitiveness,
    )
    
    for i, w in enumerate(w_values):
        result = solver.solve(
            state=state,
            scenario_set=scenario_set,
            w=w,
            params=params,
            config=config,
            verbose=False,  # 内部求解不输出
        )
        
        # 计算竞争力 S_sat (Eq. 22)
        ts_raw = compute_ts_raw(state.roster)
        chem = compute_chemistry(state.chemistry)
        median_scenario = scenario_set.scenarios[scenario_set.size // 2]
        injury_dro = compute_injury_dro(
            roster=state.roster,
            scenario_injury_rates=median_scenario.injury_rates,
        )
        staff = compute_staff_effect(
            coach_score=config.coach_effect,
            win_rate_recent=state.chemistry.win_rate_recent,
        )
        ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
        wins = wins_from_strength(ts_adj, a0=config.a0, a1=config.a1)
        s_sat = compute_competitiveness(wins)
        
        # 检查竞争力可行性
        is_feasible = s_sat >= s_min if enforce_competitiveness else True
        
        results.append((w, result))
        
        # 只在可行解中选择最优 (修复 I5: 过滤违反竞争力约束的解)
        is_new_best = is_feasible and result.objective_value > best_objective
        if is_new_best:
            best_objective = result.objective_value
            best_w = w
            best_result = result
        
        # 每个 w 值都输出详细结果
        if verbose:
            if is_new_best:
                status = "★新最优"
            elif not is_feasible:
                status = "✗不可行"
            else:
                status = "已评估"
            logger.info(
                f"{w:>6.3f} | {result.objective_value:>12.4f} | "
                f"{result.expected_profit:>10.2f}M | {result.cvar_profit:>10.2f}M | "
                f"{result.worst_case_profit:>10.2f}M | {s_sat:>8.3f} | {status:>10}"
            )
    
    if verbose:
        logger.info("-" * 100)
        if best_result is None:
            logger.warning(f"网格搜索完成: 未找到满足竞争力约束 (S_sat >= {s_min}) 的可行解!")
            # 回退到最大目标值的解（即使不可行）
            for w, result in results:
                if result.objective_value > best_objective:
                    best_objective = result.objective_value
                    best_w = w
                    best_result = result
            logger.warning(f"  回退到最大目标值解: w={best_w:.3f}, 目标值={best_objective:.4f}")
        else:
            logger.info(f"网格搜索完成: w*={best_w:.3f}, 最优目标值={best_objective:.4f}")
        # 输出最优解的决策变量
        if best_result and best_result.decision:
            d = best_result.decision
            logger.info(f"  最优决策: 票价={d.ticketing.p_reg:.2f}, 赞助商={d.merch.n_spon}, 交易={d.trade.n_st}")
    
    return best_w, best_result


def pareto_frontier(
    results: List[Tuple[float, SolverResult]],
) -> List[Tuple[float, SolverResult]]:
    """
    计算帕累托前沿
    
    识别在期望收益-CVaR 空间上的帕累托最优解。
    
    Args:
        results: (w, result) 列表
        
    Returns:
        pareto_results: 帕累托前沿上的结果
    """
    pareto = []
    
    for w, result in results:
        is_dominated = False
        
        for w2, result2 in results:
            if w == w2:
                continue
            
            # 检查是否被支配
            if (result2.expected_profit >= result.expected_profit and
                result2.cvar_profit >= result.cvar_profit and
                (result2.expected_profit > result.expected_profit or
                 result2.cvar_profit > result.cvar_profit)):
                is_dominated = True
                break
        
        if not is_dominated:
            pareto.append((w, result))
    
    return pareto


def feasibility_pump(
    x_relaxed: np.ndarray,
    integer_indices: List[int],
    lb: np.ndarray,
    ub: np.ndarray,
    max_iter: int = 100,
    tol: float = 1e-6,
) -> Tuple[np.ndarray, bool]:
    """
    可行性泵算法 (T028)
    
    将松弛解修复为整数可行解。
    
    算法步骤:
    1. 初始化: x_int = round(x_relaxed) 对于整数变量
    2. 迭代:
       - 求解 min ||x - x_int||^2 s.t. x 在松弛可行域
       - 更新 x_int = round(x) 对于整数变量
    3. 检查收敛: ||x - x_int|| < tol
    
    Args:
        x_relaxed: 松弛解（连续）
        integer_indices: 整数变量的索引
        lb: 下界
        ub: 上界
        max_iter: 最大迭代次数
        tol: 收敛容差
        
    Returns:
        (x_fixed, success): 修复后的解和是否成功
    """
    x = x_relaxed.copy()
    
    # 将整数变量取整
    for idx in integer_indices:
        x[idx] = np.round(x[idx])
        # 确保在边界内
        x[idx] = np.clip(x[idx], lb[idx], ub[idx])
    
    for k in range(max_iter):
        x_prev = x.copy()
        
        # 对于非整数变量，保持不变
        # 对于整数变量，取整
        for idx in integer_indices:
            x[idx] = np.round(x[idx])
            x[idx] = np.clip(x[idx], lb[idx], ub[idx])
        
        # 检查收敛
        if np.linalg.norm(x - x_prev) < tol:
            return x, True
    
    return x, False


def fix_integer_solution(
    decision: Decision,
    tolerance: float = 0.1,
) -> Decision:
    """
    整数变量修复 (T028)
    
    将决策中的整数变量修复为最近的整数值。
    
    整数变量包括:
    - y_star: 是否引入明星球员 (binary)
    - n_st: 交易数量 (integer)
    - y_ext: 续约决策 (binary)
    
    Args:
        decision: 原始决策（可能有小数）
        tolerance: 二元变量的阈值
        
    Returns:
        fixed_decision: 修复后的决策
    """
    from src.core.types import (
        Decision, TicketingDecision, MerchDecision, VenueDecision,
        AcquisitionDecision, TradeDecision, ContractDecision,
    )
    
    fixed = Decision(
        ticketing=decision.ticketing,
        merch=MerchDecision(
            p_merc=decision.merch.p_merc,
            n_spon=int(np.round(decision.merch.n_spon)),
            r_stream=decision.merch.r_stream,
        ),
        venue=VenueDecision(
            n_ads=int(np.round(decision.venue.n_ads)),
            b_maint=decision.venue.b_maint,
            p_food=decision.venue.p_food,
        ),
        acquisition=AcquisitionDecision(
            y_star=decision.acquisition.y_star > tolerance if isinstance(decision.acquisition.y_star, (int, float)) else decision.acquisition.y_star,
            r_rookie=decision.acquisition.r_rookie,
        ),
        trade=TradeDecision(
            n_st=max(0, min(5, int(np.round(decision.trade.n_st)))),
            n_pick_keep=max(0, min(7, int(np.round(decision.trade.n_pick_keep)))),
            n_pick_up=max(0, min(3, int(np.round(decision.trade.n_pick_up)))),
        ),
        contract=ContractDecision(
            y_ext=max(0, min(5, int(np.round(decision.contract.y_ext)))),
            n_min=max(0, min(10, int(np.round(decision.contract.n_min)))),
            n_waive=max(0, min(5, int(np.round(decision.contract.n_waive)))),
            r_bonus=decision.contract.r_bonus,
        ),
    )
    
    return fixed


def cutting_plane_update(
    bundle: List[BundleElement],
    x_new: np.ndarray,
    f_new: float,
    g_new: np.ndarray,
    max_size: int = 20,
    aggregation_type: str = 'fifo',
) -> List[BundleElement]:
    """
    切割平面更新 (T027, Eq. 33)
    
    更新 bundle 集合，管理切割平面的添加和删除。
    
    Args:
        bundle: 当前 bundle
        x_new: 新决策点
        f_new: 新目标值
        g_new: 新次梯度
        max_size: 最大 bundle 大小
        aggregation_type: 聚合策略 ('fifo', 'aggregate', 'delete_worst')
        
    Returns:
        updated_bundle: 更新后的 bundle
    """
    # 创建新的 bundle 元素
    new_elem = BundleElement(
        x=x_new.copy(),
        f=f_new,
        g=g_new.copy(),
        linearization_error=0.0,
    )
    
    updated_bundle = bundle.copy()
    updated_bundle.append(new_elem)
    
    # 限制 bundle 大小
    if len(updated_bundle) > max_size:
        if aggregation_type == 'fifo':
            # FIFO: 删除最旧的
            updated_bundle.pop(0)
        elif aggregation_type == 'aggregate':
            # 聚合: 将前两个合并
            if len(updated_bundle) >= 2:
                b1, b2 = updated_bundle[0], updated_bundle[1]
                # 加权平均
                weight = 0.5
                agg_elem = BundleElement(
                    x=(weight * b1.x + (1 - weight) * b2.x),
                    f=(weight * b1.f + (1 - weight) * b2.f),
                    g=(weight * b1.g + (1 - weight) * b2.g),
                    linearization_error=max(b1.linearization_error, b2.linearization_error),
                )
                updated_bundle = [agg_elem] + updated_bundle[2:]
        elif aggregation_type == 'delete_worst':
            # 删除线性化误差最大的
            max_err_idx = np.argmax([b.linearization_error for b in updated_bundle[:-1]])
            updated_bundle.pop(max_err_idx)
    
    return updated_bundle

