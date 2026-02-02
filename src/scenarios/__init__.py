"""
场景模块: DRO 模糊集和场景生成

包含:
- ambiguity.py: 矩基模糊集 (Eq. 16)
- generator.py: 场景生成器
- injury.py: Task 5 伤病场景定义 (T5.tex)
- adjustments.py: Task 5 伤病状态调整函数
"""

from .ambiguity import (
    MomentAmbiguitySet,
    compute_ambiguity_radius,
)
from .generator import (
    ScenarioParameters,
    ScenarioSet,
    generate_scenarios,
)
from .injury import (
    InjurySeverity,
    InjuryScenario,
    INJURY_PARAMS,
    LIGHT_INJURY,
    MODERATE_INJURY,
    SEVERE_INJURY,
    ALL_SCENARIOS,
)
from .adjustments import (
    PlayerInjuryState,
    InjuryAdjustmentResult,
    update_pps_injury,
    update_potential_injury,
    compute_team_strength_adj,
    adjust_ticket_revenue,
    adjust_star_revenue,
    apply_all_injury_adjustments,
)

__all__ = [
    # Ambiguity Set (Eq. 16)
    "MomentAmbiguitySet",
    "compute_ambiguity_radius",
    # Scenario Generation
    "ScenarioParameters",
    "ScenarioSet",
    "generate_scenarios",
    # Task 5: Injury Scenarios (T5.tex)
    "InjurySeverity",
    "InjuryScenario",
    "INJURY_PARAMS",
    "LIGHT_INJURY",
    "MODERATE_INJURY",
    "SEVERE_INJURY",
    "ALL_SCENARIOS",
    # Task 5: Injury Adjustments
    "PlayerInjuryState",
    "InjuryAdjustmentResult",
    "update_pps_injury",
    "update_potential_injury",
    "compute_team_strength_adj",
    "adjust_ticket_revenue",
    "adjust_star_revenue",
    "apply_all_injury_adjustments",
]
