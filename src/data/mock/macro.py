"""
Mock 数据: 宏观经济数据生成

生成 GDP 增长率、通胀等宏观数据。
"""

from typing import Dict, List, Optional
import numpy as np
from dataclasses import dataclass


@dataclass
class MacroScenario:
    """宏观经济场景"""
    gdp_growth: float      # GDP 增长率
    inflation: float       # 通胀率
    interest_rate: float   # 利率
    consumer_conf: float   # 消费者信心指数 (0-100)
    unemployment: float    # 失业率
    
    @property
    def is_recession(self) -> bool:
        """是否为衰退场景"""
        return self.gdp_growth < 0 and self.unemployment > 6.0
    
    @property
    def is_boom(self) -> bool:
        """是否为繁荣场景"""
        return self.gdp_growth > 3.0 and self.consumer_conf > 80


# 美国 2020-2024 宏观数据参考
HISTORICAL_MACRO = {
    2020: MacroScenario(-3.4, 1.2, 0.25, 78.1, 8.1),  # COVID 冲击
    2021: MacroScenario(5.9, 4.7, 0.25, 88.6, 5.4),   # 复苏
    2022: MacroScenario(2.1, 8.0, 4.25, 66.4, 3.6),   # 高通胀
    2023: MacroScenario(2.5, 4.1, 5.25, 69.7, 3.7),   # 软着陆
    2024: MacroScenario(2.8, 3.2, 5.00, 72.0, 4.0),   # 稳定
}


def generate_macro_scenario(
    base_year: int = 2024,
    scenario_type: str = "normal",
    seed: Optional[int] = None,
) -> MacroScenario:
    """
    生成宏观经济场景
    
    Args:
        base_year: 基准年份
        scenario_type: 场景类型 (normal, recession, boom, stress)
        seed: 随机种子
        
    Returns:
        MacroScenario: 宏观场景
    """
    if seed is not None:
        np.random.seed(seed)
    
    base = HISTORICAL_MACRO.get(base_year, HISTORICAL_MACRO[2024])
    
    if scenario_type == "normal":
        # 正常波动
        gdp = base.gdp_growth + np.random.normal(0, 0.5)
        inf = base.inflation + np.random.normal(0, 0.5)
        rate = base.interest_rate + np.random.normal(0, 0.25)
        conf = base.consumer_conf + np.random.normal(0, 5)
        unemp = base.unemployment + np.random.normal(0, 0.3)
        
    elif scenario_type == "recession":
        # 衰退场景
        gdp = np.random.uniform(-3.0, -0.5)
        inf = np.random.uniform(1.0, 3.0)
        rate = np.random.uniform(0.5, 2.0)
        conf = np.random.uniform(50, 65)
        unemp = np.random.uniform(6.0, 9.0)
        
    elif scenario_type == "boom":
        # 繁荣场景
        gdp = np.random.uniform(3.5, 6.0)
        inf = np.random.uniform(2.0, 4.0)
        rate = np.random.uniform(3.0, 5.0)
        conf = np.random.uniform(85, 100)
        unemp = np.random.uniform(3.0, 4.0)
        
    elif scenario_type == "stress":
        # 压力测试场景
        gdp = np.random.uniform(-5.0, -2.0)
        inf = np.random.uniform(6.0, 10.0)
        rate = np.random.uniform(5.0, 8.0)
        conf = np.random.uniform(40, 55)
        unemp = np.random.uniform(8.0, 12.0)
        
    else:
        raise ValueError(f"未知场景类型: {scenario_type}")
    
    return MacroScenario(
        gdp_growth=float(np.clip(gdp, -10, 10)),
        inflation=float(np.clip(inf, 0, 15)),
        interest_rate=float(np.clip(rate, 0, 10)),
        consumer_conf=float(np.clip(conf, 0, 100)),
        unemployment=float(np.clip(unemp, 0, 25)),
    )


def generate_macro_trajectory(
    n_months: int = 24,
    start_scenario: Optional[MacroScenario] = None,
    volatility: float = 1.0,
    seed: Optional[int] = None,
) -> List[MacroScenario]:
    """
    生成宏观经济轨迹（月度）
    
    使用 AR(1) 过程模拟持续性变化。
    
    Args:
        n_months: 月数
        start_scenario: 起始场景
        volatility: 波动率乘数
        seed: 随机种子
        
    Returns:
        List[MacroScenario]: 月度场景序列
    """
    if seed is not None:
        np.random.seed(seed)
    
    if start_scenario is None:
        start_scenario = HISTORICAL_MACRO[2024]
    
    # AR(1) 参数
    phi = 0.95  # 持续性
    
    trajectory = []
    current = start_scenario
    
    for t in range(n_months):
        # 生成新场景（AR(1) 更新）
        gdp = phi * current.gdp_growth + (1 - phi) * 2.5 + \
              np.random.normal(0, 0.3 * volatility)
        inf = phi * current.inflation + (1 - phi) * 3.0 + \
              np.random.normal(0, 0.2 * volatility)
        rate = phi * current.interest_rate + (1 - phi) * 4.0 + \
               np.random.normal(0, 0.1 * volatility)
        conf = phi * current.consumer_conf + (1 - phi) * 70 + \
               np.random.normal(0, 2 * volatility)
        unemp = phi * current.unemployment + (1 - phi) * 4.5 + \
                np.random.normal(0, 0.15 * volatility)
        
        current = MacroScenario(
            gdp_growth=float(np.clip(gdp, -10, 10)),
            inflation=float(np.clip(inf, 0, 15)),
            interest_rate=float(np.clip(rate, 0, 10)),
            consumer_conf=float(np.clip(conf, 0, 100)),
            unemployment=float(np.clip(unemp, 0, 25)),
        )
        trajectory.append(current)
    
    return trajectory


def macro_to_demand_multiplier(macro: MacroScenario) -> float:
    """
    宏观经济影响需求的乘数
    
    Args:
        macro: 宏观场景
        
    Returns:
        float: 需求乘数 (0.7 - 1.3)
    """
    # 消费者信心是主要驱动
    conf_effect = (macro.consumer_conf - 70) / 100
    
    # GDP 增长正相关
    gdp_effect = macro.gdp_growth / 20
    
    # 失业率负相关
    unemp_effect = -(macro.unemployment - 4.5) / 30
    
    # 综合
    multiplier = 1.0 + conf_effect + gdp_effect + unemp_effect
    return float(np.clip(multiplier, 0.7, 1.3))
