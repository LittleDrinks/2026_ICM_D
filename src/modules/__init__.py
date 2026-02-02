"""
Task 5: 球员受伤影响分析模块

包含:
- injury_analysis.py: InjuryAnalysisEngine 主引擎，协调伤病分析流程
- baseline_manager.py: BaselineManager 双基线计算管理器
- output_formatter.py: OutputFormatter 分层输出格式化
- comparisons.py: ComparisonAnalyzer 基线对比分析

论文章节: T5.tex (Task 5: Quantitative Adjustment under Key Player Injury)
"""

from .injury_analysis import InjuryAnalysisEngine
from .baseline_manager import BaselineManager
from .output_formatter import OutputFormatter

__all__ = [
    # 主引擎
    "InjuryAnalysisEngine",
    # 基线管理
    "BaselineManager",
    # 输出格式化
    "OutputFormatter",
]
