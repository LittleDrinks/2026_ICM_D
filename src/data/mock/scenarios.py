"""
Mock 数据: 场景数据生成

生成随机场景用于测试。
"""

from typing import List, Optional, Tuple
import numpy as np
from dataclasses import dataclass

from src.scenarios.generator import ScenarioSet


@dataclass
class MockScenarioConfig:
    """Mock 场景配置"""
    n_scenarios: int = 100
    seed: int = 42
    
    # 收入不确定性
    revenue_mean: float = 1.0
    revenue_std: float = 0.15
    
    # 伤病不确定性
    injury_mean: float = 0.10  # 10% 基础伤病率
    injury_std: float = 0.05
    
    # 宏观不确定性
    macro_mean: float = 1.0
    macro_std: float = 0.10


def generate_mock_scenarios(
    config: Optional[MockScenarioConfig] = None,
) -> ScenarioSet:
    """
    生成 Mock 场景集
    
    Args:
        config: 场景配置
        
    Returns:
        ScenarioSet: 场景集
    """
    if config is None:
        config = MockScenarioConfig()
    
    np.random.seed(config.seed)
    
    n = config.n_scenarios
    
    # 收入冲击
    revenue_shocks = np.random.normal(
        config.revenue_mean, config.revenue_std, n
    )
    
    # 伤病冲击
    injury_shocks = np.random.normal(
        config.injury_mean, config.injury_std, n
    )
    injury_shocks = np.clip(injury_shocks, 0, 0.5)  # 最多50%伤病
    
    # 宏观冲击
    macro_shocks = np.random.normal(
        config.macro_mean, config.macro_std, n
    )
    
    # 组合成场景矩阵
    scenarios = np.column_stack([revenue_shocks, injury_shocks, macro_shocks])
    
    # 等权重
    probabilities = np.ones(n) / n
    
    return ScenarioSet(
        scenarios=scenarios,
        probabilities=probabilities,
    )


def generate_stress_scenarios(
    n_normal: int = 80,
    n_stress: int = 20,
    seed: int = 42,
) -> ScenarioSet:
    """
    生成包含压力场景的场景集
    
    Args:
        n_normal: 正常场景数
        n_stress: 压力场景数
        seed: 随机种子
        
    Returns:
        ScenarioSet: 场景集
    """
    np.random.seed(seed)
    
    # 正常场景
    normal_scenarios = np.column_stack([
        np.random.normal(1.0, 0.10, n_normal),   # 收入
        np.random.normal(0.08, 0.03, n_normal),  # 伤病
        np.random.normal(1.0, 0.05, n_normal),   # 宏观
    ])
    
    # 压力场景（收入下降，伤病增加）
    stress_scenarios = np.column_stack([
        np.random.normal(0.70, 0.10, n_stress),  # 收入 -30%
        np.random.normal(0.25, 0.08, n_stress),  # 伤病 +17%
        np.random.normal(0.85, 0.10, n_stress),  # 宏观 -15%
    ])
    stress_scenarios[:, 1] = np.clip(stress_scenarios[:, 1], 0, 0.5)
    
    # 合并
    scenarios = np.vstack([normal_scenarios, stress_scenarios])
    
    # 调整权重（压力场景略低权重）
    n_total = n_normal + n_stress
    probs = np.ones(n_total)
    probs[n_normal:] = 0.8  # 压力场景权重 0.8x
    probs /= probs.sum()
    
    return ScenarioSet(
        scenarios=scenarios,
        probabilities=probs,
    )


def generate_correlated_scenarios(
    n_scenarios: int = 100,
    correlation_matrix: Optional[np.ndarray] = None,
    seed: int = 42,
) -> ScenarioSet:
    """
    生成相关性场景
    
    Args:
        n_scenarios: 场景数
        correlation_matrix: 相关矩阵 (3x3)
        seed: 随机种子
        
    Returns:
        ScenarioSet: 相关场景集
    """
    np.random.seed(seed)
    
    if correlation_matrix is None:
        # 默认：收入与宏观正相关，伤病独立
        correlation_matrix = np.array([
            [1.0, 0.0, 0.5],   # 收入
            [0.0, 1.0, 0.0],   # 伤病
            [0.5, 0.0, 1.0],   # 宏观
        ])
    
    # Cholesky 分解
    L = np.linalg.cholesky(correlation_matrix)
    
    # 生成独立标准正态
    z = np.random.standard_normal((n_scenarios, 3))
    
    # 转换为相关变量
    corr_scenarios = z @ L.T
    
    # 转换到实际均值和标准差
    means = np.array([1.0, 0.10, 1.0])
    stds = np.array([0.15, 0.05, 0.10])
    
    scenarios = means + stds * corr_scenarios
    scenarios[:, 1] = np.clip(scenarios[:, 1], 0, 0.5)  # 伤病约束
    
    return ScenarioSet(
        scenarios=scenarios,
        probabilities=np.ones(n_scenarios) / n_scenarios,
    )


def scenario_stats(scenario_set: ScenarioSet) -> dict:
    """
    计算场景集统计信息
    
    Args:
        scenario_set: 场景集
        
    Returns:
        dict: 统计信息
    """
    scenarios = scenario_set.scenarios
    probs = scenario_set.probabilities
    
    # 加权统计
    weighted_mean = np.average(scenarios, axis=0, weights=probs)
    weighted_std = np.sqrt(np.average(
        (scenarios - weighted_mean) ** 2, axis=0, weights=probs
    ))
    
    return {
        'n_scenarios': scenario_set.n_scenarios,
        'revenue_mean': weighted_mean[0],
        'revenue_std': weighted_std[0],
        'injury_mean': weighted_mean[1],
        'injury_std': weighted_std[1],
        'macro_mean': weighted_mean[2],
        'macro_std': weighted_std[2],
        'min_prob': float(probs.min()),
        'max_prob': float(probs.max()),
    }
