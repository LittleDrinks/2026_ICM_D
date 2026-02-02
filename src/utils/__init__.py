"""
工具模块

包含:
- logging: 日志配置
- optimization_logger: 优化算法日志（通用，与算法解耦）
- optimization_runner: 通用优化循环（带日志）
- io: 数据输入输出
- validation: 输入验证
"""

from .logging import get_logger, setup_logging
from .io import save_results, load_results
from .validation import validate_roster, validate_decision
from .optimization_logger import (
    OptimizationLogger,
    create_grid_callback,
    log_state_transition,
    log_best_decision,
)
from .optimization_runner import (
    run_optimization_with_logging,
    print_optimization_summary,
)

__all__ = [
    "get_logger",
    "setup_logging",
    "save_results",
    "load_results",
    "validate_roster",
    "validate_decision",
    "OptimizationLogger",
    "create_grid_callback",
    "log_state_transition",
    "log_best_decision",
    "run_optimization_with_logging",
    "print_optimization_summary",
]
