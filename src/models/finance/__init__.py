"""
财务模型包: 收入、成本和利润计算 (Eq. 20-29)

模块拆分:
- revenue.py: 收入相关函数 (Eq. 20-25)
- cost.py: 成本相关函数 (Eq. 26-28)
- valuation.py: 终值与利润计算 (Eq. 29)
"""

from src.models.finance.revenue import (
    compute_macro_multiplier,
    compute_star_revenue,
    compute_gate_revenue,
    compute_merch_revenue,
    compute_sponsor_revenue,
    compute_venue_revenue,
    compute_total_revenue,
)

from src.models.finance.cost import (
    compute_salary_cost,
    compute_operating_cost,
    compute_luxury_tax,
    compute_total_cost,
)

from src.models.finance.valuation import (
    compute_profit,
    compute_terminal_value,
    compute_terminal_value_npv,
)

__all__ = [
    # Revenue
    "compute_macro_multiplier",
    "compute_star_revenue",
    "compute_gate_revenue",
    "compute_merch_revenue",
    "compute_sponsor_revenue",
    "compute_venue_revenue",
    "compute_total_revenue",
    # Cost
    "compute_salary_cost",
    "compute_operating_cost",
    "compute_luxury_tax",
    "compute_total_cost",
    # Valuation
    "compute_profit",
    "compute_terminal_value",
    "compute_terminal_value_npv",
]
