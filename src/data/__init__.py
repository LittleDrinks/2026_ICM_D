"""
数据模块: Mock 数据、加载器和配置

包含:
- mock/: 模拟数据生成
- loaders/: 数据加载器
- config/: 配置文件
"""

from .loaders.parameters import load_parameters
from .loaders.nba_salaries import load_nba_salaries

__all__ = [
    "load_parameters",
    "load_nba_salaries",
]
