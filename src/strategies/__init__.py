"""
策略模块包

模块拆分:
- acquisition.py: 球员获取策略 (Task 2)
- expansion.py: 联盟扩军影响分析 (Task 3)
"""

from src.strategies.acquisition import (
    AcquisitionEngineResult,
    run_acquisition_engine,
)

from src.strategies.expansion import (
    ExpansionImpactResult,
    analyze_expansion_impact,
)

__all__ = [
    # Acquisition
    "AcquisitionEngineResult",
    "run_acquisition_engine",
    # Expansion
    "ExpansionImpactResult",
    "analyze_expansion_impact",
]
