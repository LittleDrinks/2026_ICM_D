"""
约束函数包: Eq. 30-38 和其他约束

模块拆分:
- cvar.py: CVaR 风险约束 (Eq. 32-33, 37-38)
- league.py: 联盟规则约束 (Eq. 35-36)
- financial.py: 财务约束 (Eq. 30, 32-34)
- manager.py: 约束管理与对偶变量提取
"""

from src.solver.constraints.cvar import (
    CVaRConstraintResult,
    cvar_main_constraint,
    cvar_aux_constraint,
    cvar_budget_constraint,
    cvar_value,
    build_cvar_budget_constraints_cvxpy,
)

from src.solver.constraints.league import (
    salary_cap_constraint,
    roster_size_constraint,
    trade_rules_constraint,
    build_decision_bounds,
    build_roster_constraints_cvxpy,
    build_salary_cap_constraints_cvxpy,
)

from src.solver.constraints.financial import (
    debt_constraint,
    competitiveness_constraint,
    build_liquidity_constraint_cvxpy,
    build_dscr_constraint_cvxpy,
    build_competitiveness_constraint_cvxpy,
)

from src.solver.constraints.manager import (
    ConstraintDualInfo,
    build_all_constraints,
    check_feasibility,
    extract_dual_variables,
)

__all__ = [
    # CVaR
    "CVaRConstraintResult",
    "cvar_main_constraint",
    "cvar_aux_constraint",
    "cvar_budget_constraint",
    "cvar_value",
    "build_cvar_budget_constraints_cvxpy",
    # League
    "salary_cap_constraint",
    "roster_size_constraint",
    "trade_rules_constraint",
    "build_decision_bounds",
    "build_roster_constraints_cvxpy",
    "build_salary_cap_constraints_cvxpy",
    # Financial
    "debt_constraint",
    "competitiveness_constraint",
    "build_liquidity_constraint_cvxpy",
    "build_dscr_constraint_cvxpy",
    "build_competitiveness_constraint_cvxpy",
    # Manager
    "ConstraintDualInfo",
    "build_all_constraints",
    "check_feasibility",
    "extract_dual_variables",
]
