"""
Proximal Bundle Method 求解器

论文章节: Section 6.2 (Solution Algorithm)
"""

from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Callable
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
    Bundle Method 配置参数
    
    Attributes:
        max_iter: 最大迭代次数
        tol: 收敛容差
        mu: 近端参数 (proximal parameter)
        m_L: 线搜索下降因子
        bundle_size: 最大 bundle 大小
        step_size_init: 初始步长
        step_size_min: 最小步长
        step_size_max: 最大步长
    """
    max_iter: int = 100
    tol: float = 1e-4
    mu: float = 1.0
    m_L: float = 0.1
    bundle_size: int = 20
    step_size_init: float = 0.1
    step_size_min: float = 1e-6
    step_size_max: float = 1.0


@dataclass
class BundleElement:
    """Bundle 元素"""
    x: np.ndarray          # 决策点
    f: float               # 目标函数值
    g: np.ndarray          # 次梯度
    linearization_error: float = 0.0  # 线性化误差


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
            
        Returns:
            SolverResult: 求解结果
        """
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
        
        # 初始化 bundle
        self.bundle = [BundleElement(x=x.copy(), f=f_x, g=g_x.copy())]
        
        # 最佳解
        best_x = x.copy()
        best_f = f_x
        
        # 迭代
        for k in range(self.config.max_iter):
            # 求解 QP 子问题（近端步）
            x_new = self._solve_qp_subproblem(x, lb, ub)
            
            # 计算新点的目标值
            decision_new = Decision.from_vector(x_new)
            f_new, _ = compute_objective(state, decision_new, scenario_set, w, params, config)
            
            # 计算下降量
            delta_f = f_new - f_x
            
            # 计算预测下降量
            predicted_decrease = self._compute_predicted_decrease(x, x_new)
            
            # 线搜索检验
            if delta_f >= self.config.m_L * predicted_decrease:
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
            if np.linalg.norm(x_new - x) < self.config.tol:
                break
        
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
        求解 QP 子问题
        
        min_{x,v} v + (mu/2) ||x - x_k||^2
        s.t. v >= f_j + g_j^T (x - x_j) for all j in bundle
             lb <= x <= ub
        
        简化实现：使用投影梯度步
        """
        if not self.bundle:
            return x_k.copy()
        
        # 聚合次梯度（简化）
        g_agg = np.mean([b.g for b in self.bundle], axis=0)
        
        # 近端梯度步
        step = self.config.step_size_init / (1 + self.config.mu)
        x_new = x_k + step * g_agg  # 最大化，所以是 +
        
        # 投影到可行域
        x_new = np.clip(x_new, lb, ub)
        
        return x_new
    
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
        
    Returns:
        (w_star, best_result): 最优权重和对应的求解结果
    """
    solver = ProximalBundleMethod(bundle_config)
    
    w_values = np.arange(w_min, w_max + w_step / 2, w_step)
    
    best_w = 0.5
    best_result = None
    best_objective = float('-inf')
    
    results = []
    
    for w in w_values:
        result = solver.solve(
            state=state,
            scenario_set=scenario_set,
            w=w,
            params=params,
            config=config,
        )
        
        results.append((w, result))
        
        if result.objective_value > best_objective:
            best_objective = result.objective_value
            best_w = w
            best_result = result
    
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
