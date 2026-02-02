"""
球员个体绩效指标: Eq. 13-14

论文章节: Section 3.2 (Performance Metrics - Individual)

公式映射:
- Eq. 13: compute_pps() - Player Performance Score
- Eq. 14: compute_potential() - 潜力系数
"""

from typing import Dict, Optional
import numpy as np

from src.core.state import PlayerState


# @formula: Eq.13 - Player Performance Score (PPS)
def compute_pps(
    player: PlayerState,
    *,
    attributes: Optional[Dict[str, float]] = None,
    weights: Optional[Dict[str, float]] = None,
) -> float:
    """
    计算 Player Performance Score (Eq. 13)
    
    论文公式: PPS_i,t = w_O * O_i,t + w_I * I_i,t + w_P * P_i,t + w_D * D_i,t
                      + w_R * R_i,t + w_A * A_i,t + w_B * B_i,t
    
    其中:
        O = Offensive rating (进攻评分)
        I = Impact rating (影响力评分)
        P = Playmaking rating (组织评分)
        D = Defensive rating (防守评分)
        R = Rebounding rating (篮板评分)
        A = Athleticism rating (运动能力评分)
        B = Brand/popularity rating (品牌/人气评分)
    
    Args:
        player: 球员状态
        attributes: 7 个属性值 {O, I, P, D, R, A, B}
        weights: 7 个权重 {w_O, w_I, w_P, w_D, w_R, w_A, w_B}
        
    Returns:
        PPS: Player Performance Score [0, 100]
    """
    if weights is None:
        weights = {
            'w_O': 0.20,
            'w_I': 0.15,
            'w_P': 0.15,
            'w_D': 0.15,
            'w_R': 0.10,
            'w_A': 0.10,
            'w_B': 0.15,
        }
    
    if attributes is None:
        base = player.pps
        attributes = {
            'O': base * 1.0,
            'I': base * 0.9,
            'P': base * 0.85,
            'D': base * 0.8,
            'R': base * 0.75,
            'A': max(50, 100 - player.age * 1.5),
            'B': base * 0.7 + player.experience * 2,
        }
    
    pps = (
        weights['w_O'] * attributes.get('O', 50) +
        weights['w_I'] * attributes.get('I', 50) +
        weights['w_P'] * attributes.get('P', 50) +
        weights['w_D'] * attributes.get('D', 50) +
        weights['w_R'] * attributes.get('R', 50) +
        weights['w_A'] * attributes.get('A', 50) +
        weights['w_B'] * attributes.get('B', 50)
    )
    
    return float(np.clip(pps, 0.0, 100.0))


# @formula: Eq.14 - Potential Projection
def compute_potential(
    pps: float,
    *,
    lambda_i: float = 0.3,
    delta_i: float = 10.0,
    i_dur: float = 1.0,
    pps_max: float = 100.0,
) -> float:
    """
    计算潜力系数 (Eq. 14)
    
    论文公式: Pot_i,t = 100 * [(1 - lambda_i) * PPS_i,t 
                              + lambda_i * clip(PPS_i,t + Delta_i / 99)] * I_dur,i,t
    
    其中:
        lambda_i: 混合参数 [0, 1]
        Delta_i: 成长潜力代理值
        I_dur,i,t: 耐久性乘数 [0, 1]
    
    Args:
        pps: 当前 PPS 值 [0, 100]
        lambda_i: 混合参数
        delta_i: 成长潜力代理值
        i_dur: 耐久性乘数
        pps_max: PPS 最大值
        
    Returns:
        Pot: 潜力值 [0, 150]
    """
    pps_norm = pps / pps_max
    
    current_ability = (1 - lambda_i) * pps_norm
    potential_ceiling = lambda_i * np.clip(pps_norm + delta_i / 99, 0.0, 1.0)
    
    pot = 100 * (current_ability + potential_ceiling) * i_dur
    
    return float(np.clip(pot, 0.0, 150.0))
