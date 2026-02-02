"""
状态动力学模型包: Eq. 5-12

模块拆分:
- player.py: 球员属性转移 (Eq. 9-12)
- financial.py: 财务状态转移 (Eq. 5-6)
- team.py: 球队状态转移 (Eq. 7-8)
- transition.py: 状态转移编排 (step_state)
"""

from src.models.dynamics.player import (
    update_pps,
    update_potential,
    update_durability,
    update_remaining,
)

from src.models.dynamics.financial import (
    update_cash,
    update_debt,
    update_salary_cap,
)

from src.models.dynamics.team import (
    update_days_stable,
    update_streak,
)

from src.models.dynamics.transition import step_state

__all__ = [
    # Player
    "update_pps",
    "update_potential",
    "update_durability",
    "update_remaining",
    # Financial
    "update_cash",
    "update_debt",
    "update_salary_cap",
    # Team
    "update_days_stable",
    "update_streak",
    # Transition
    "step_state",
]
