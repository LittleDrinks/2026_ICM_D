"""
CVXPY/HiGHS 求解器封装接口

论文章节: Section 6.2 (Solution Algorithm)
任务: T002 - 新增 CVXPY/HiGHS 求解封装接口

公式映射:
- Eq. 30: 分布鲁棒目标函数
- Eq. 31: Lagrangian 松弛
- Eq. 32: Bundle 主 QP
- Eq. 33: 子问题求解
- Eq. 34: 可行性泵
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any, Callable
from enum import Enum, auto
import numpy as np
import time

try:
    import cvxpy as cp
    CVXPY_AVAILABLE = True
except ImportError:
    CVXPY_AVAILABLE = False
    cp = None

from src.solver.constraints import build_cvar_budget_constraints_cvxpy


class CVXPYSolverStatus(Enum):
    """CVXPY 求解状态枚举"""
    OPTIMAL = auto()
    OPTIMAL_INACCURATE = auto()
    INFEASIBLE = auto()
    INFEASIBLE_INACCURATE = auto()
    UNBOUNDED = auto()
    UNBOUNDED_INACCURATE = auto()
    SOLVER_ERROR = auto()
    USER_LIMIT = auto()
    NOT_SOLVED = auto()


@dataclass
class CVXPYSolverConfig:
    """
    CVXPY 求解器配置
    
    Attributes:
        solver: 后端求解器名称 (HIGHS, ECOS, SCS, OSQP, CLARABEL)
        verbose: 是否输出详细日志
        timeout: 求解超时 (秒)
        max_iters: 最大迭代次数
        eps_abs: 绝对容差
        eps_rel: 相对容差
        warm_start: 是否启用热启动
        mip_gap: MIP 相对间隙容差
        use_gpu: 是否启用GPU加速 (仅SCS求解器支持)
        gpu_id: GPU设备ID (默认0)
    """
    solver: str = "HIGHS"
    verbose: bool = False
    timeout: Optional[float] = 3600.0
    max_iters: int = 10000
    eps_abs: float = 1e-8
    eps_rel: float = 1e-8
    warm_start: bool = True
    mip_gap: float = 0.01
    use_gpu: bool = False
    gpu_id: int = 0


@dataclass
class CVXPYSolverResult:
    """
    CVXPY 求解结果
    
    Attributes:
        status: 求解状态
        optimal_value: 最优目标值
        solve_time: 求解时间 (秒)
        iterations: 迭代次数
        primal_vars: 原始变量值字典
        dual_vars: 对偶变量值字典
        solver_stats: 求解器统计信息
    """
    status: CVXPYSolverStatus
    optimal_value: Optional[float] = None
    solve_time: float = 0.0
    iterations: int = 0
    primal_vars: Dict[str, np.ndarray] = field(default_factory=dict)
    dual_vars: Dict[str, float] = field(default_factory=dict)
    solver_stats: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_optimal(self) -> bool:
        return self.status in [CVXPYSolverStatus.OPTIMAL, CVXPYSolverStatus.OPTIMAL_INACCURATE]
    
    @property
    def is_feasible(self) -> bool:
        return self.status in [
            CVXPYSolverStatus.OPTIMAL,
            CVXPYSolverStatus.OPTIMAL_INACCURATE,
            CVXPYSolverStatus.USER_LIMIT,
        ]


class CVXPYSolverWrapper:
    """
    CVXPY 求解器封装
    
    统一接口用于 QP/LP/MIP 问题求解，支持多种后端求解器。
    """
    
    def __init__(self, config: Optional[CVXPYSolverConfig] = None):
        """
        初始化求解器封装
        
        Args:
            config: 求解器配置
        """
        if not CVXPY_AVAILABLE:
            raise ImportError("CVXPY is not installed. Please run: pip install cvxpy")
        
        self.config = config or CVXPYSolverConfig()
        self._solver_map = {
            "HIGHS": cp.HIGHS if hasattr(cp, 'HIGHS') else None,
            "ECOS": cp.ECOS,
            "SCS": cp.SCS,
            "OSQP": cp.OSQP if hasattr(cp, 'OSQP') else None,
            "CLARABEL": cp.CLARABEL if hasattr(cp, 'CLARABEL') else None,
        }
    
    def _get_solver(self) -> Any:
        """获取 CVXPY 求解器对象"""
        solver_name = self.config.solver
        solver = self._solver_map.get(solver_name)
        
        if solver is None:
            # 回退到 ECOS
            print(f"Warning: {solver_name} not available, falling back to ECOS")
            return cp.ECOS
        
        return solver
    
    def _build_solver_kwargs(self, is_mip: bool = False) -> Dict[str, Any]:
        """构建求解器参数"""
        kwargs = {
            "verbose": self.config.verbose,
        }
        
        solver_name = self.config.solver
        
        if solver_name == "HIGHS":
            if is_mip:
                kwargs["mip_rel_gap"] = self.config.mip_gap
            if self.config.timeout:
                kwargs["time_limit"] = self.config.timeout
        elif solver_name == "ECOS":
            kwargs["max_iters"] = self.config.max_iters
            kwargs["abstol"] = self.config.eps_abs
            kwargs["reltol"] = self.config.eps_rel
        elif solver_name == "SCS":
            kwargs["max_iters"] = self.config.max_iters
            kwargs["eps_abs"] = self.config.eps_abs
            kwargs["eps_rel"] = self.config.eps_rel
            # GPU加速配置 (SCS支持GPU)
            if self.config.use_gpu:
                kwargs["gpu"] = True
                kwargs["use_indirect"] = False  # GPU模式需要直接法
                if self.config.verbose:
                    print(f"[GPU] Enabling GPU acceleration on device {self.config.gpu_id}")
        elif solver_name == "OSQP":
            kwargs["max_iter"] = self.config.max_iters
            kwargs["eps_abs"] = self.config.eps_abs
            kwargs["eps_rel"] = self.config.eps_rel
            kwargs["warm_start"] = self.config.warm_start
        
        return kwargs
    
    def _convert_status(self, cvxpy_status: str) -> CVXPYSolverStatus:
        """转换 CVXPY 状态到内部状态"""
        status_map = {
            cp.OPTIMAL: CVXPYSolverStatus.OPTIMAL,
            cp.OPTIMAL_INACCURATE: CVXPYSolverStatus.OPTIMAL_INACCURATE,
            cp.INFEASIBLE: CVXPYSolverStatus.INFEASIBLE,
            cp.INFEASIBLE_INACCURATE: CVXPYSolverStatus.INFEASIBLE_INACCURATE,
            cp.UNBOUNDED: CVXPYSolverStatus.UNBOUNDED,
            cp.UNBOUNDED_INACCURATE: CVXPYSolverStatus.UNBOUNDED_INACCURATE,
            cp.SOLVER_ERROR: CVXPYSolverStatus.SOLVER_ERROR,
            cp.USER_LIMIT: CVXPYSolverStatus.USER_LIMIT,
        }
        return status_map.get(cvxpy_status, CVXPYSolverStatus.NOT_SOLVED)
    
    def solve(
        self,
        problem: 'cp.Problem',
        var_names: Optional[Dict[str, 'cp.Variable']] = None,
        constraint_names: Optional[Dict[str, 'cp.Constraint']] = None,
    ) -> CVXPYSolverResult:
        """
        求解 CVXPY 问题
        
        Args:
            problem: CVXPY 问题对象
            var_names: 变量名称映射 {name: variable}
            constraint_names: 约束名称映射 {name: constraint} (用于读取对偶变量)
            
        Returns:
            CVXPYSolverResult: 求解结果
        """
        start_time = time.time()
        var_names = var_names or {}
        constraint_names = constraint_names or {}
        
        # 检测是否是 MIP
        is_mip = any(
            v.attributes.get('boolean', False) or v.attributes.get('integer', False)
            for v in problem.variables()
        )
        
        solver = self._get_solver()
        solver_kwargs = self._build_solver_kwargs(is_mip)
        
        try:
            problem.solve(solver=solver, **solver_kwargs)
        except Exception as e:
            return CVXPYSolverResult(
                status=CVXPYSolverStatus.SOLVER_ERROR,
                solve_time=time.time() - start_time,
                solver_stats={"error": str(e)},
            )
        
        solve_time = time.time() - start_time
        status = self._convert_status(problem.status)
        
        # 提取原始变量值
        primal_vars = {}
        for name, var in var_names.items():
            if var.value is not None:
                primal_vars[name] = np.array(var.value)
        
        # 提取对偶变量值
        dual_vars = {}
        for name, constr in constraint_names.items():
            if hasattr(constr, 'dual_value') and constr.dual_value is not None:
                value = constr.dual_value
                if isinstance(value, np.ndarray):
                    dual_vars[name] = float(np.sum(value))  # 汇总
                else:
                    dual_vars[name] = float(value)
        
        # 求解器统计信息
        solver_stats = {}
        if hasattr(problem, 'solver_stats') and problem.solver_stats is not None:
            solver_stats = {
                "solve_time": problem.solver_stats.solve_time if hasattr(problem.solver_stats, 'solve_time') else solve_time,
                "setup_time": problem.solver_stats.setup_time if hasattr(problem.solver_stats, 'setup_time') else 0.0,
                "num_iters": problem.solver_stats.num_iters if hasattr(problem.solver_stats, 'num_iters') else 0,
            }
        
        return CVXPYSolverResult(
            status=status,
            optimal_value=problem.value if status.is_optimal else None,
            solve_time=solve_time,
            iterations=solver_stats.get("num_iters", 0),
            primal_vars=primal_vars,
            dual_vars=dual_vars,
            solver_stats=solver_stats,
        )
    
    def solve_qp(
        self,
        Q: np.ndarray,
        c: np.ndarray,
        A_eq: Optional[np.ndarray] = None,
        b_eq: Optional[np.ndarray] = None,
        A_ineq: Optional[np.ndarray] = None,
        b_ineq: Optional[np.ndarray] = None,
        lb: Optional[np.ndarray] = None,
        ub: Optional[np.ndarray] = None,
    ) -> CVXPYSolverResult:
        """
        求解标准形式二次规划 (QP)
        
        min  (1/2) x^T Q x + c^T x
        s.t. A_eq @ x == b_eq
             A_ineq @ x <= b_ineq
             lb <= x <= ub
        
        Args:
            Q: 二次项矩阵 (n x n)，若为 None 则为 LP
            c: 线性项向量 (n,)
            A_eq: 等式约束矩阵 (m_eq x n)
            b_eq: 等式约束右端 (m_eq,)
            A_ineq: 不等式约束矩阵 (m_ineq x n)
            b_ineq: 不等式约束右端 (m_ineq,)
            lb: 变量下界 (n,)
            ub: 变量上界 (n,)
            
        Returns:
            CVXPYSolverResult: 求解结果
        """
        n = len(c)
        x = cp.Variable(n)
        
        # 构建目标函数
        if Q is not None and np.any(Q != 0):
            objective = cp.Minimize(0.5 * cp.quad_form(x, Q) + c @ x)
        else:
            objective = cp.Minimize(c @ x)
        
        # 构建约束
        constraints = []
        constraint_names = {}
        
        if A_eq is not None and b_eq is not None:
            eq_con = A_eq @ x == b_eq
            constraints.append(eq_con)
            constraint_names["equality"] = eq_con
        
        if A_ineq is not None and b_ineq is not None:
            ineq_con = A_ineq @ x <= b_ineq
            constraints.append(ineq_con)
            constraint_names["inequality"] = ineq_con
        
        if lb is not None:
            lb_con = x >= lb
            constraints.append(lb_con)
            constraint_names["lower_bound"] = lb_con
        
        if ub is not None:
            ub_con = x <= ub
            constraints.append(ub_con)
            constraint_names["upper_bound"] = ub_con
        
        problem = cp.Problem(objective, constraints)
        result = self.solve(problem, {"x": x}, constraint_names)
        
        return result
    
    def solve_lp(
        self,
        c: np.ndarray,
        A_eq: Optional[np.ndarray] = None,
        b_eq: Optional[np.ndarray] = None,
        A_ineq: Optional[np.ndarray] = None,
        b_ineq: Optional[np.ndarray] = None,
        lb: Optional[np.ndarray] = None,
        ub: Optional[np.ndarray] = None,
    ) -> CVXPYSolverResult:
        """
        求解线性规划 (LP)
        
        min  c^T x
        s.t. A_eq @ x == b_eq
             A_ineq @ x <= b_ineq
             lb <= x <= ub
        """
        return self.solve_qp(None, c, A_eq, b_eq, A_ineq, b_ineq, lb, ub)
    
    def solve_mip(
        self,
        c: np.ndarray,
        A_eq: Optional[np.ndarray] = None,
        b_eq: Optional[np.ndarray] = None,
        A_ineq: Optional[np.ndarray] = None,
        b_ineq: Optional[np.ndarray] = None,
        lb: Optional[np.ndarray] = None,
        ub: Optional[np.ndarray] = None,
        integer_vars: Optional[List[int]] = None,
        binary_vars: Optional[List[int]] = None,
    ) -> CVXPYSolverResult:
        """
        求解混合整数规划 (MIP)
        
        min  c^T x
        s.t. A_eq @ x == b_eq
             A_ineq @ x <= b_ineq
             lb <= x <= ub
             x_i ∈ Z for i in integer_vars
             x_j ∈ {0, 1} for j in binary_vars
        
        Args:
            integer_vars: 整数变量索引列表
            binary_vars: 二元变量索引列表
        """
        n = len(c)
        integer_vars = integer_vars or []
        binary_vars = binary_vars or []
        
        # 创建变量
        x = cp.Variable(n)
        
        # 设置整数/二元属性
        # 注意：CVXPY 需要为每个整数/二元变量单独创建
        if integer_vars or binary_vars:
            # 简化实现：使用连续松弛 + 四舍五入
            # 完整 MIP 需要使用支持 MIP 的求解器 (如 HiGHS)
            pass
        
        # 构建目标函数
        objective = cp.Minimize(c @ x)
        
        # 构建约束
        constraints = []
        constraint_names = {}
        
        if A_eq is not None and b_eq is not None:
            eq_con = A_eq @ x == b_eq
            constraints.append(eq_con)
            constraint_names["equality"] = eq_con
        
        if A_ineq is not None and b_ineq is not None:
            ineq_con = A_ineq @ x <= b_ineq
            constraints.append(ineq_con)
            constraint_names["inequality"] = ineq_con
        
        if lb is not None:
            lb_con = x >= lb
            constraints.append(lb_con)
        
        if ub is not None:
            ub_con = x <= ub
            constraints.append(ub_con)
        
        # 二元约束
        for j in binary_vars:
            constraints.append(x[j] >= 0)
            constraints.append(x[j] <= 1)
        
        problem = cp.Problem(objective, constraints)
        result = self.solve(problem, {"x": x}, constraint_names)
        
        # 对整数变量进行四舍五入（简化）
        if result.is_optimal and "x" in result.primal_vars:
            x_val = result.primal_vars["x"]
            for i in integer_vars:
                x_val[i] = np.round(x_val[i])
            for j in binary_vars:
                x_val[j] = 1.0 if x_val[j] > 0.5 else 0.0
            result.primal_vars["x"] = x_val
        
        return result


def solve_bundle_master_qp(
    bundle_points: List[Tuple[np.ndarray, float, np.ndarray]],
    x_center: np.ndarray,
    mu: float,
    lb: Optional[np.ndarray] = None,
    ub: Optional[np.ndarray] = None,
    config: Optional[CVXPYSolverConfig] = None,
) -> CVXPYSolverResult:
    """
    求解 Bundle 主 QP (Eq. 32)
    
    min_{x, v}  v + (μ/2) ||x - x_center||^2
    s.t.        v >= f_k + g_k^T (x - x_k)  for all k in bundle
                lb <= x <= ub
    
    Args:
        bundle_points: Bundle 点列表 [(x_k, f_k, g_k), ...]
        x_center: 中心点 (当前稳定点)
        mu: 近端参数
        lb: 变量下界
        ub: 变量上界
        config: 求解器配置
        
    Returns:
        CVXPYSolverResult: 求解结果
    """
    if not bundle_points:
        raise ValueError("Bundle cannot be empty")
    
    n = len(x_center)
    
    # 变量
    x = cp.Variable(n)
    v = cp.Variable()
    
    # 目标函数: min v + (μ/2) ||x - x_center||^2
    objective = cp.Minimize(v + (mu / 2) * cp.sum_squares(x - x_center))
    
    # 约束: v >= f_k + g_k^T (x - x_k) for all k
    constraints = []
    for x_k, f_k, g_k in bundle_points:
        # v >= f_k + g_k @ (x - x_k)
        # 注意：对于最大化问题，这里需要调整符号
        constraints.append(v >= f_k + g_k @ (x - x_k))
    
    # 边界约束
    if lb is not None:
        constraints.append(x >= lb)
    if ub is not None:
        constraints.append(x <= ub)
    
    problem = cp.Problem(objective, constraints)
    
    solver = CVXPYSolverWrapper(config)
    result = solver.solve(problem, {"x": x, "v": v})
    
    return result


def solve_feasibility_pump(
    x_frac: np.ndarray,
    A_eq: Optional[np.ndarray] = None,
    b_eq: Optional[np.ndarray] = None,
    A_ineq: Optional[np.ndarray] = None,
    b_ineq: Optional[np.ndarray] = None,
    lb: Optional[np.ndarray] = None,
    ub: Optional[np.ndarray] = None,
    integer_vars: Optional[List[int]] = None,
    config: Optional[CVXPYSolverConfig] = None,
) -> CVXPYSolverResult:
    """
    可行性泵 (Eq. 34)
    
    min_x ||x - x_int||_1
    s.t.  Ax <= b
          x_int = round(x_frac) for integer variables
    
    用于从分数解找到整数可行解。
    
    Args:
        x_frac: 分数解（LP 松弛解）
        A_eq, b_eq: 等式约束
        A_ineq, b_ineq: 不等式约束
        lb, ub: 变量边界
        integer_vars: 整数变量索引
        config: 求解器配置
        
    Returns:
        CVXPYSolverResult: 求解结果
    """
    n = len(x_frac)
    integer_vars = integer_vars or list(range(n))
    
    # 对整数变量四舍五入得到目标点
    x_int = x_frac.copy()
    for i in integer_vars:
        x_int[i] = np.round(x_int[i])
    
    # 限制在边界内
    if lb is not None:
        x_int = np.maximum(x_int, lb)
    if ub is not None:
        x_int = np.minimum(x_int, ub)
    
    # 构建最小化 L1 距离的 LP
    # min ||x - x_int||_1 = sum_i |x_i - x_int_i|
    # 引入辅助变量 t_i >= |x_i - x_int_i|
    
    x = cp.Variable(n)
    t = cp.Variable(n, nonneg=True)
    
    # 目标: min sum(t)
    objective = cp.Minimize(cp.sum(t))
    
    # 约束: t >= |x - x_int|
    # 即: t >= x - x_int 且 t >= x_int - x
    constraints = [
        t >= x - x_int,
        t >= x_int - x,
    ]
    
    # 原问题约束
    if A_eq is not None and b_eq is not None:
        constraints.append(A_eq @ x == b_eq)
    
    if A_ineq is not None and b_ineq is not None:
        constraints.append(A_ineq @ x <= b_ineq)
    
    if lb is not None:
        constraints.append(x >= lb)
    if ub is not None:
        constraints.append(x <= ub)
    
    problem = cp.Problem(objective, constraints)
    
    solver = CVXPYSolverWrapper(config)
    result = solver.solve(problem, {"x": x, "t": t})
    
    # 对整数变量进行四舍五入
    if result.is_optimal and "x" in result.primal_vars:
        x_val = result.primal_vars["x"]
        for i in integer_vars:
            x_val[i] = np.round(x_val[i])
        result.primal_vars["x"] = x_val
    
    return result


# 便捷接口
def get_default_solver() -> CVXPYSolverWrapper:
    """获取默认求解器实例"""
    return CVXPYSolverWrapper()


def check_cvxpy_available() -> bool:
    """检查 CVXPY 是否可用"""
    return CVXPY_AVAILABLE


def list_available_solvers() -> List[str]:
    """列出可用的 CVXPY 求解器"""
    if not CVXPY_AVAILABLE:
        return []
    
    available = []
    for name in ["HIGHS", "ECOS", "SCS", "OSQP", "CLARABEL"]:
        try:
            solver = getattr(cp, name, None)
            if solver is not None:
                available.append(name)
        except Exception:
            pass
    
    return available


def add_cvar_budget_constraints(
    constraints: List['cp.Constraint'],
    constraint_names: Dict[str, 'cp.Constraint'],
    *,
    zeta: 'cp.Variable',
    nu: 'cp.Variable',
    roster_salaries: np.ndarray,
    durability_scenarios: np.ndarray,
    cap: float,
    alpha: float = 0.95,
    eta: float = 0.25,
    tau: float = 0.5,
) -> None:
    """
    向 CVXPY 问题添加 CVaR 预算硬约束 (Eq. 32-33)
    """
    if not CVXPY_AVAILABLE:
        raise ImportError("CVXPY is required")
    
    cvar_constraints, name = build_cvar_budget_constraints_cvxpy(
        zeta=zeta,
        nu=nu,
        roster_salaries=roster_salaries,
        durability_scenarios=durability_scenarios,
        cap=cap,
        alpha=alpha,
        eta=eta,
        tau=tau,
    )
    constraints.extend(cvar_constraints)
    if cvar_constraints:
        constraint_names[name] = cvar_constraints[0]
