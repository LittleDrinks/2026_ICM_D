"""
财务模型包: 收入、成本和利润计算 (Eq. 20-29, Task 4 扩展)

模块拆分:
- revenue.py: 收入相关函数 (Eq. 20-25, Task 4)
- cost.py: 成本相关函数 (Eq. 26-28, Task 4)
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
    # Task 4: 媒体收入
    compute_streaming_revenue,
    compute_sponsorship_revenue,
    compute_media_revenue,
)

from src.models.finance.cost import (
    compute_salary_cost,
    compute_operating_cost,
    compute_luxury_tax,
    compute_total_cost,
    # Task 4: 媒体成本
    compute_media_cost,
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
    # Task 4: Media Revenue
    "compute_streaming_revenue",
    "compute_sponsorship_revenue",
    "compute_media_revenue",
    # Cost
    "compute_salary_cost",
    "compute_operating_cost",
    "compute_luxury_tax",
    "compute_total_cost",
    # Task 4: Media Cost
    "compute_media_cost",
    # Valuation
    "compute_profit",
    "compute_terminal_value",
    "compute_terminal_value_npv",
]
