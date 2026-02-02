"""
求解器模块: 约束、目标函数和优化算法

重构后的模块结构:
- constraints/: 约束函数包
  - cvar.py: CVaR 风险约束 (Eq. 32-33, 37-38)
  - league.py: 联盟规则约束 (Eq. 35-36)
  - financial.py: 财务约束 (Eq. 30, 32-34)
  - manager.py: 约束管理与对偶变量提取
- objective.py: 目标函数和求解结果
- bundle.py: Proximal Bundle Method
- cvxpy_solver.py: CVXPY/HiGHS 求解器封装 (T002)
"""

# Constraints - 从新的包结构导入
from .constraints import (
    # CVaR
    CVaRConstraintResult,
    cvar_main_constraint,
    cvar_aux_constraint,
    cvar_budget_constraint,
    cvar_value,
    build_cvar_budget_constraints_cvxpy,
    # League
    salary_cap_constraint,
    roster_size_constraint,
    trade_rules_constraint,
    build_decision_bounds,
    build_roster_constraints_cvxpy,
    build_salary_cap_constraints_cvxpy,
    # Financial
    debt_constraint,
    competitiveness_constraint,
    build_liquidity_constraint_cvxpy,
    build_dscr_constraint_cvxpy,
    build_competitiveness_constraint_cvxpy,
    # Manager
    ConstraintDualInfo,
    build_all_constraints,
    check_feasibility,
    extract_dual_variables,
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
    # Constraints - CVaR
    "CVaRConstraintResult",
    "cvar_main_constraint",
    "cvar_aux_constraint",
    "cvar_budget_constraint",
    "cvar_value",
    "build_cvar_budget_constraints_cvxpy",
    # Constraints - League
    "salary_cap_constraint",
    "roster_size_constraint",
    "trade_rules_constraint",
    "build_decision_bounds",
    "build_roster_constraints_cvxpy",
    "build_salary_cap_constraints_cvxpy",
    # Constraints - Financial
    "debt_constraint",
    "competitiveness_constraint",
    "build_liquidity_constraint_cvxpy",
    "build_dscr_constraint_cvxpy",
    "build_competitiveness_constraint_cvxpy",
    # Constraints - Manager
    "ConstraintDualInfo",
    "build_all_constraints",
    "check_feasibility",
    "extract_dual_variables",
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
