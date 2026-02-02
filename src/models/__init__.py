"""
模型模块: 绩效、动力学、财务和占位符函数

重构后的模块结构:
- performance/: 绩效计算包 (Eq. 3, 13-19)
  - individual.py: 球员个体指标 (Eq. 13-14)
  - team.py: 球队整体指标 (Eq. 3, 15-17, 19, 22)
- dynamics/: 状态动力学包 (Eq. 5-12)
  - player.py: 球员状态转移 (Eq. 9-12)
  - financial.py: 财务状态转移 (Eq. 5-6)
  - team.py: 球队状态转移 (Eq. 7-8)
  - transition.py: 状态转移编排
- finance/: 财务模型包 (Eq. 20-29)
  - revenue.py: 收入计算 (Eq. 20-25)
  - cost.py: 成本计算 (Eq. 26-28)
  - valuation.py: 估值与利润 (Eq. 29)
- functions.py: 占位符函数
"""

# Performance - 从新的包结构导入
from .performance import (
    compute_pps,
    compute_potential,
    compute_ts_raw,
    compute_chemistry,
    compute_injury_dro,
    compute_staff_effect,
    compute_ts_adj,
    wins_from_strength,
    compute_saturation,
    compute_competitiveness,
)

# Dynamics - 从新的包结构导入
from .dynamics import (
    update_cash,
    update_debt,
    update_salary_cap,
    update_days_stable,
    update_streak,
    update_pps,
    update_potential,
    update_durability,
    update_remaining,
    step_state,
)

# Finance - 从新的包结构导入
from .finance import (
    compute_macro_multiplier,
    compute_star_revenue,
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
    compute_terminal_value_npv,
)

# Placeholder functions
from .functions import (
    f_perf,
    f_gate,
    f_merc,
    f_venue,
    g_injury,
)

__all__ = [
    # Performance (Eq. 13-19, 3)
    "compute_pps",
    "compute_potential",
    "compute_ts_raw",
    "compute_chemistry",
    "compute_injury_dro",
    "compute_staff_effect",
    "compute_ts_adj",
    "wins_from_strength",
    # Dynamics (Eq. 5-12)
    "update_cash",
    "update_debt",
    "update_days_stable",
    "update_streak",
    "update_pps",
    "update_potential",
    "update_durability",
    "update_remaining",
    "step_state",
    # Finance (Eq. 20-29)
    "compute_macro_multiplier",
    "compute_star_revenue",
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
