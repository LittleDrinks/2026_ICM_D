"""
绩效模型包: Eq. 3, 13-17, 19

模块拆分:
- individual.py: 球员个体指标 (Eq. 13-14)
- team.py: 球队整体指标 (Eq. 3, 15-17, 19, 22)
"""

from src.models.performance.individual import (
    compute_pps,
    compute_potential,
)

from src.models.performance.team import (
    compute_ts_raw,
    compute_chemistry,
    compute_injury_dro,
    compute_staff_effect,
    compute_ts_adj,
    wins_from_strength,
    compute_saturation,
    compute_competitiveness,
)

__all__ = [
    # Individual
    "compute_pps",
    "compute_potential",
    # Team
    "compute_ts_raw",
    "compute_chemistry",
    "compute_injury_dro",
    "compute_staff_effect",
    "compute_ts_adj",
    "wins_from_strength",
    "compute_saturation",
    "compute_competitiveness",
]
