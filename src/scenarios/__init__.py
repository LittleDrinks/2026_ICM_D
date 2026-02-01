"""
场景模块: DRO 模糊集和场景生成

包含:
- ambiguity.py: 矩基模糊集 (Eq. 16)
- generator.py: 场景生成器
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

__all__ = [
    # Ambiguity Set (Eq. 16)
    "MomentAmbiguitySet",
    "compute_ambiguity_radius",
    # Scenario Generation
    "ScenarioParameters",
    "ScenarioSet",
    "generate_scenarios",
]
