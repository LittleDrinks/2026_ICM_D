"""
Mock 数据模块
"""

from .players import (
    generate_nyk_roster,
    generate_random_roster,
    generate_mock_player,
    get_player_value,
    NYK_CORE_ROSTER_2024,
)
from .macro import (
    MacroScenario,
    generate_macro_scenario,
    generate_macro_trajectory,
    macro_to_demand_multiplier,
    HISTORICAL_MACRO,
)
from .scenarios import (
    MockScenarioConfig,
    generate_mock_scenarios,
    generate_stress_scenarios,
    generate_correlated_scenarios,
    scenario_stats,
)

__all__ = [
    # 球员
    "generate_nyk_roster",
    "generate_random_roster",
    "generate_mock_player",
    "get_player_value",
    "NYK_CORE_ROSTER_2024",
    # 宏观
    "MacroScenario",
    "generate_macro_scenario",
    "generate_macro_trajectory",
    "macro_to_demand_multiplier",
    "HISTORICAL_MACRO",
    # 场景
    "MockScenarioConfig",
    "generate_mock_scenarios",
    "generate_stress_scenarios",
    "generate_correlated_scenarios",
    "scenario_stats",
]
