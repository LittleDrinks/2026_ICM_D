"""
数据加载器: NBA 薪资数据

加载 NBA 薪资帽和球员薪资数据。
"""

from typing import List, Dict, Optional
from dataclasses import dataclass
import numpy as np


@dataclass
class SalaryCapData:
    """薪资帽数据"""
    season: str           # 赛季 (如 "2024-25")
    salary_cap: float     # 薪资帽 (百万)
    luxury_tax: float     # 奢侈税线 (百万)
    apron_1: float        # 第一档围裙 (百万)
    apron_2: float        # 第二档围裙 (百万)
    minimum: float        # 最低薪资 (百万)
    mle: float            # 中产特例 (百万)


# NBA 薪资帽历史数据 (2020-2025)
NBA_SALARY_CAP_HISTORY: Dict[str, SalaryCapData] = {
    "2020-21": SalaryCapData("2020-21", 109.14, 132.63, 138.93, 143.00, 0.90, 9.26),
    "2021-22": SalaryCapData("2021-22", 112.41, 136.61, 143.00, 147.00, 0.93, 9.54),
    "2022-23": SalaryCapData("2022-23", 123.66, 150.27, 157.00, 162.00, 1.02, 10.48),
    "2023-24": SalaryCapData("2023-24", 136.02, 165.29, 172.35, 178.00, 1.12, 12.41),
    "2024-25": SalaryCapData("2024-25", 140.59, 170.81, 178.13, 188.93, 1.16, 12.86),
}


def get_current_salary_cap() -> SalaryCapData:
    """获取当前赛季薪资帽"""
    return NBA_SALARY_CAP_HISTORY["2024-25"]


def project_salary_cap(
    base_year: str = "2024-25",
    years_ahead: int = 5,
    growth_rate: float = 0.05,
) -> List[SalaryCapData]:
    """
    预测未来薪资帽
    
    Args:
        base_year: 基准年份
        years_ahead: 预测年数
        growth_rate: 年增长率
        
    Returns:
        List[SalaryCapData]: 预测的薪资帽数据
    """
    base = NBA_SALARY_CAP_HISTORY.get(base_year, get_current_salary_cap())
    projections = []
    
    # 解析基准年份
    year_start = int(base_year.split("-")[0])
    
    for i in range(1, years_ahead + 1):
        factor = (1 + growth_rate) ** i
        season = f"{year_start + i}-{(year_start + i + 1) % 100:02d}"
        
        proj = SalaryCapData(
            season=season,
            salary_cap=base.salary_cap * factor,
            luxury_tax=base.luxury_tax * factor,
            apron_1=base.apron_1 * factor,
            apron_2=base.apron_2 * factor,
            minimum=base.minimum * factor,
            mle=base.mle * factor,
        )
        projections.append(proj)
    
    return projections


def load_nba_salaries(
    season: str = "2024-25",
) -> SalaryCapData:
    """
    加载 NBA 薪资数据
    
    Args:
        season: 赛季
        
    Returns:
        SalaryCapData: 薪资帽数据
    """
    if season in NBA_SALARY_CAP_HISTORY:
        return NBA_SALARY_CAP_HISTORY[season]
    
    # 尝试预测
    projections = project_salary_cap()
    for proj in projections:
        if proj.season == season:
            return proj
    
    # 默认返回最新
    return get_current_salary_cap()


def calculate_luxury_tax(
    total_salary: float,
    cap_data: Optional[SalaryCapData] = None,
) -> float:
    """
    计算奢侈税
    
    Args:
        total_salary: 总薪资 (百万)
        cap_data: 薪资帽数据
        
    Returns:
        float: 奢侈税金额 (百万)
    """
    if cap_data is None:
        cap_data = get_current_salary_cap()
    
    if total_salary <= cap_data.luxury_tax:
        return 0.0
    
    excess = total_salary - cap_data.luxury_tax
    
    # 累进税率
    tax = 0.0
    brackets = [
        (5.0, 1.50),   # 前 5M: 1.5x
        (5.0, 1.75),   # 5-10M: 1.75x
        (5.0, 2.50),   # 10-15M: 2.5x
        (5.0, 3.25),   # 15-20M: 3.25x
        (5.0, 3.75),   # 20-25M: 3.75x
        (5.0, 4.25),   # 25-30M: 4.25x
        (np.inf, 4.75),  # 30M+: 4.75x
    ]
    
    remaining = excess
    for bracket_size, rate in brackets:
        if remaining <= 0:
            break
        taxable = min(remaining, bracket_size)
        tax += taxable * rate
        remaining -= taxable
    
    return tax


def calculate_cap_space(
    committed_salary: float,
    cap_data: Optional[SalaryCapData] = None,
) -> float:
    """
    计算剩余薪资空间
    
    Args:
        committed_salary: 已承诺薪资 (百万)
        cap_data: 薪资帽数据
        
    Returns:
        float: 剩余空间 (百万)
    """
    if cap_data is None:
        cap_data = get_current_salary_cap()
    
    return max(0, cap_data.salary_cap - committed_salary)
