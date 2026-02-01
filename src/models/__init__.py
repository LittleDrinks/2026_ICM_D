"""
模型模块: 绩效、动力学、财务和占位符函数

包含:
- performance.py: 绩效计算 (Eq. 1-7)
- dynamics.py: 状态更新方程 (Eq. 8-15)
- finance.py: 财务模型
- functions.py: 占位符函数
"""

from .performance import (
    compute_pps,
    compute_potential,
    compute_ts_raw,
    compute_chemistry,
    compute_injury_dro,
    compute_staff_effect,
    compute_ts_adj,
    wins_from_strength,
)
from .dynamics import (
    update_cash,
    update_debt,
    update_days_stable,
    update_streak,
    update_pps,
    update_potential,
    update_durability,
    update_remaining,
    step_state,
)
from .finance import (
    compute_gate_revenue,
    compute_merch_revenue,
    compute_sponsor_revenue,
    compute_venue_revenue,
    compute_total_revenue,
    compute_salary_cost,
    compute_operating_cost,
    compute_luxury_tax,
    compute_total_cost,
    compute_profit,
    compute_terminal_value,
)
from .functions import (
    f_perf,
    f_gate,
    f_merc,
    f_venue,
    g_injury,
)

__all__ = [
    # Performance (Eq. 1-7)
    "compute_pps",
    "compute_potential",
    "compute_ts_raw",
    "compute_chemistry",
    "compute_injury_dro",
    "compute_staff_effect",
    "compute_ts_adj",
    "wins_from_strength",
    # Dynamics (Eq. 8-15)
    "update_cash",
    "update_debt",
    "update_days_stable",
    "update_streak",
    "update_pps",
    "update_potential",
    "update_durability",
    "update_remaining",
    "step_state",
    # Finance
    "compute_gate_revenue",
    "compute_merch_revenue",
    "compute_sponsor_revenue",
    "compute_venue_revenue",
    "compute_total_revenue",
    "compute_salary_cost",
    "compute_operating_cost",
    "compute_luxury_tax",
    "compute_total_cost",
    "compute_profit",
    "compute_terminal_value",
    # Placeholder functions
    "f_perf",
    "f_gate",
    "f_merc",
    "f_venue",
    "g_injury",
]
