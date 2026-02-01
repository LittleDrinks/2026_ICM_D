"""
求解器模块: 约束、目标函数和优化算法

包含:
- constraints.py: 约束函数 (Eq. 17-18, FR-F01~F09)
- objective.py: 目标函数和求解结果
- bundle.py: Proximal Bundle Method
"""

from .constraints import (
    cvar_main_constraint,
    cvar_aux_constraint,
    salary_cap_constraint,
    roster_size_constraint,
    debt_constraint,
    competitiveness_constraint,
    build_all_constraints,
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

__all__ = [
    # Constraints (Eq. 17-18, FR-F01~F09)
    "cvar_main_constraint",
    "cvar_aux_constraint",
    "salary_cap_constraint",
    "roster_size_constraint",
    "debt_constraint",
    "competitiveness_constraint",
    "build_all_constraints",
    # Objective
    "SolverResult",
    "compute_objective",
    "compute_scenario_objectives",
    # Bundle Method
    "ProximalBundleMethod",
    "BundleConfig",
]
