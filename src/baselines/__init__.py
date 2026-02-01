"""
基线模块: 对比策略和评估指标

包含:
- greedy_win.py: B1 基线 (w=0, 只看 CVaR)
- profit_first.py: B2 基线 (w=1, 只看期望)
- deterministic.py: B3 基线 (无 DRO/CVaR)
- metrics.py: M1, M2, M3 评估指标
"""

from .greedy_win import GreedyWinBaseline
from .profit_first import ProfitFirstBaseline
from .deterministic import DeterministicBaseline
from .metrics import (
    compute_m1_expected_profit,
    compute_m2_win_probability,
    compute_m3_cvar_ratio,
    compare_baselines,
)

__all__ = [
    "GreedyWinBaseline",
    "ProfitFirstBaseline",
    "DeterministicBaseline",
    "compute_m1_expected_profit",
    "compute_m2_win_probability",
    "compute_m3_cvar_ratio",
    "compare_baselines",
]
