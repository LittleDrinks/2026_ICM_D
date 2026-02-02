"""
Mock 数据: 球员数据生成

生成模拟球员数据用于测试和开发。
"""

from typing import List, Optional, Dict
import random
import numpy as np

from src.core.state import PlayerState
from src.core.types import Position, ContractType


# NBA 2024-25 纽约尼克斯真实核心阵容数据
NYK_CORE_ROSTER_2024 = [
    # 姓名, 位置, 年龄, 年薪(M), 合同年限, 基础PPS, 潜力
    ("Jalen Brunson", Position.PG, 28, 26.3, 3, 0.85, 0.82),
    ("Josh Hart", Position.SG, 29, 18.0, 3, 0.72, 0.68),
    ("OG Anunoby", Position.SF, 27, 38.0, 4, 0.80, 0.78),
    ("Julius Randle", Position.PF, 29, 28.9, 2, 0.78, 0.72),
    ("Mitchell Robinson", Position.C, 26, 14.4, 2, 0.70, 0.75),
    ("Donte DiVincenzo", Position.SG, 27, 11.3, 3, 0.71, 0.70),
    ("Miles McBride", Position.PG, 23, 4.8, 4, 0.62, 0.80),
    ("Precious Achiuwa", Position.PF, 24, 6.0, 1, 0.58, 0.72),
]


def generate_mock_player(
    name: str,
    position: Position,
    age: int,
    salary: float,
    years_remaining: int,
    base_pps: float,
    potential: float,
    seed: Optional[int] = None,
) -> PlayerState:
    """
    生成模拟球员
    
    Args:
        name: 球员名
        position: 位置
        age: 年龄
        salary: 年薪 (百万)
        years_remaining: 合同剩余年数
        base_pps: 基础 PPS
        potential: 潜力值
        seed: 随机种子
        
    Returns:
        PlayerState: 球员状态
    """
    if seed is not None:
        random.seed(seed)
    
    # 根据年龄调整 durability
    durability = 0.95 - (age - 25) * 0.02
    durability = max(0.70, min(0.99, durability))
    
    # 合同类型
    if years_remaining >= 4:
        contract_type = ContractType.VETERAN_MAX
    elif salary > 20:
        contract_type = ContractType.VETERAN_MID
    elif salary > 10:
        contract_type = ContractType.STANDARD
    elif salary > 2:
        contract_type = ContractType.MLE
    else:
        contract_type = ContractType.MINIMUM
    
    return PlayerState(
        player_id=f"NYK_{name.split()[1].upper()[:3]}",
        name=name,
        position=position,
        age=age,
        experience=max(1, age - 19),  # 估算经验年数
        salary=salary,
        remaining_years=years_remaining,
        pps=base_pps + random.uniform(-0.02, 0.02),
        potential=potential + random.uniform(-0.03, 0.03),
        durability=durability + random.uniform(-0.05, 0.05),
        contract_type=contract_type,
    )


def generate_nyk_roster(seed: Optional[int] = None) -> List[PlayerState]:
    """
    生成 2024-25 纽约尼克斯阵容
    
    Args:
        seed: 随机种子
        
    Returns:
        List[PlayerState]: 阵容列表
    """
    roster = []
    
    for i, (name, pos, age, sal, yrs, pps, pot) in enumerate(NYK_CORE_ROSTER_2024):
        player = generate_mock_player(
            name=name,
            position=pos,
            age=age,
            salary=sal,
            years_remaining=yrs,
            base_pps=pps,
            potential=pot,
            seed=(seed + i) if seed else None,
        )
        roster.append(player)
    
    return roster


def generate_random_roster(
    n_players: int = 15,
    seed: Optional[int] = None,
) -> List[PlayerState]:
    """
    生成随机阵容
    
    Args:
        n_players: 球员数
        seed: 随机种子
        
    Returns:
        List[PlayerState]: 阵容列表
    """
    if seed is not None:
        random.seed(seed)
        np.random.seed(seed)
    
    # 位置分布: 2 PG, 3 SG, 3 SF, 4 PF, 3 C
    positions = [Position.PG] * 2 + [Position.SG] * 3 + [Position.SF] * 3 + \
                [Position.PF] * 4 + [Position.C] * 3
    
    roster = []
    for i in range(n_players):
        pos = positions[i] if i < len(positions) else random.choice(list(Position))
        age = random.randint(20, 35)
        salary = np.random.lognormal(mean=2.0, sigma=0.8)  # 5-50M 范围
        salary = max(1.0, min(50.0, salary))
        
        player = generate_mock_player(
            name=f"Player_{i+1}",
            position=pos,
            age=age,
            salary=salary,
            years_remaining=random.randint(1, 5),
            base_pps=0.5 + random.uniform(0, 0.4),
            potential=0.5 + random.uniform(0, 0.4),
            seed=None,  # 已设置过
        )
        roster.append(player)
    
    return roster


def get_player_value(player: PlayerState) -> float:
    """
    估算球员价值（用于交易）
    
    Args:
        player: 球员状态
        
    Returns:
        float: 估计价值 (百万)
    """
    # 综合 PPS、潜力、年龄、合同
    age_factor = max(0.5, 1.0 - (player.age - 27) * 0.05)
    performance = 0.6 * player.pps + 0.4 * player.potential
    contract_factor = 1.0 if player.years_remaining <= 2 else 0.9
    
    base_value = performance * 50 * age_factor * contract_factor
    return max(1.0, base_value)
