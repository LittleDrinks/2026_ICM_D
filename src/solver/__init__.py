"""
求解器模块: 约束、目标函数和优化算法

包含:
- constraints.py: 约束函数 (Eq. 17-18, FR-F01~F09)
- objective.py: 目标函数和求解结果
- bundle.py: Proximal Bundle Method
- cvxpy_solver.py: CVXPY/HiGHS 求解器封装 (T002)
"""

from .constraints import (
    cvar_main_constraint,
    cvar_aux_constraint,
    cvar_budget_constraint,
    salary_cap_constraint,
    roster_size_constraint,
    debt_constraint,
    competitiveness_constraint,
    build_all_constraints,
    CVaRConstraintResult,
    ConstraintDualInfo,
)
from .objective import (
    SolverResult,
    compute_objective,
    compute_scenario_objectives,
)
from .bundle import (
    ProximalBundleMethod,
    BundleConfig,
)
from .cvxpy_solver import (
    CVXPYSolverWrapper,
    CVXPYSolverConfig,
    CVXPYSolverResult,
    CVXPYSolverStatus,
    solve_bundle_master_qp,
    solve_feasibility_pump,
    check_cvxpy_available,
    list_available_solvers,
)

__all__ = [
    # Constraints (Eq. 17-18, FR-F01~F09)
    "cvar_main_constraint",
    "cvar_aux_constraint",
    "cvar_budget_constraint",
    "salary_cap_constraint",
    "roster_size_constraint",
    "debt_constraint",
    "competitiveness_constraint",
    "build_all_constraints",
    "CVaRConstraintResult",
    "ConstraintDualInfo",
    # Objective
    "SolverResult",
    "compute_objective",
    "compute_scenario_objectives",
    # Bundle Method
    "ProximalBundleMethod",
    "BundleConfig",
    # CVXPY Solver (T002)
    "CVXPYSolverWrapper",
    "CVXPYSolverConfig",
    "CVXPYSolverResult",
    "CVXPYSolverStatus",
    "solve_bundle_master_qp",
    "solve_feasibility_pump",
    "check_cvxpy_available",
    "list_available_solvers",
]
