"""
成本模型: Eq. 26-28

论文章节: Section 4 (Financial Model - Cost)

公式映射:
- Salary_t (Eq. 26): compute_salary_cost() - 薪资成本
- OpCost_t (Eq. 27): compute_operating_cost() - 运营成本
- Staff_cost (Eq. 28): 员工成本（决策变量）
- LuxTax: compute_luxury_tax() - 奢侈税 (NBA CBA 规则)
- Cost_t: compute_total_cost() - 总成本
"""

from typing import Dict, Optional
import numpy as np
import logging

from src.core.state import State, PlayerState
from src.core.types import Decision, VenueDecision
from src.core.params import ExpansionParameters, MediaParameters
from src.models.finance.expansion import (
    compute_travel_cost_increase,
    compute_competition_density_multiplier,
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


# @formula: T4 Eq - Media Cost
def compute_media_cost(
    r_stream: float,
    n_spon: int,
    media_params: Optional[MediaParameters] = None,
) -> float:
    """
    媒体成本计算 (Task 4 - T4.tex)
    
    C_{media,t} = (CostFactor * r_stream^2) + (CostPerUnit * n_spon)
    
    第一项是二次形式 (收益递减), 第二项是线性 (边际成本固定).
    
    Args:
        r_stream: 流媒体投资乘数 [0.5, 2.0]
        n_spon: 赞助商数量 [0, 20]
        media_params: 媒体参数配置
        
    Returns:
        float: 月度媒体成本 (M$)
    """
    if media_params is None:
        media_params = MediaParameters()
    
    # 流媒体: 二次成本 (拍摄/营销/基础设施投资递减效应)
    streaming_cost_annual = media_params.streaming_cost_factor * (r_stream ** 2)
    
    # 赞助: 线性成本 (客户管理/活动激活)
    sponsor_cost_annual = media_params.sponsor_cost_per_unit * n_spon
    
    total_annual = streaming_cost_annual + sponsor_cost_annual
    monthly_cost = total_annual / 12.0
    
    logger.debug(
        f"[MediaCost] r_stream={r_stream:.2f}, n_spon={n_spon} "
        f"→ 月度={monthly_cost:.2f}M (流={streaming_cost_annual/12:.2f} + 赞={sponsor_cost_annual/12:.2f})"
    )
    return monthly_cost


# @formula: Eq.26 - Salary Cost
def compute_salary_cost(
    roster: Dict[str, PlayerState],
) -> float:
    """
    薪资成本计算 (Eq. 26)
    
    Salary_t = sum_i (Sal_i) / 12
    """
    total_salary = sum(p.salary for p in roster.values())
    monthly_salary = total_salary / 12
    logger.debug(f"[Cost] 薪资: 年薪={total_salary:.2f}M → 月度={monthly_salary:.2f}M")
    return monthly_salary


# @formula: Eq.27 - Operating Cost
def compute_operating_cost(
    venue: VenueDecision,
    roster_size: int,
    *,
    base_opex: float = 50.0,
    per_player_cost: float = 0.5,
) -> float:
    """
    运营成本计算 (Eq. 27)
    
    OpCost_t = base_opex * b_maint + roster_size * per_player_cost
    """
    maintenance = base_opex * venue.b_maint
    player_cost = roster_size * per_player_cost
    monthly_opex = (maintenance + player_cost) / 12
    
    logger.debug(f"[Cost] 运营: 月度={monthly_opex:.2f}M")
    return monthly_opex


# @formula: Eq.26 - Luxury Tax Component
def compute_luxury_tax(
    total_salary: float,
    luxury_threshold: float,
    apron: float,
    *,
    base_rate: float = 1.5,
    incremental_rate: float = 0.25,
    repeater_multiplier: float = 1.0,
) -> float:
    """
    奢侈税计算 (NBA CBA Rules)
    
    LuxTax_t = progressive_tax(total_salary - threshold)
    """
    if total_salary <= luxury_threshold:
        logger.debug(f"[Cost] 奢侈税: 无税 (薪资≤阈值)")
        return 0.0
    
    excess = total_salary - luxury_threshold
    
    # 简化累进税：每 5M 增加一档
    brackets = [5.0, 5.0, 5.0, 5.0, float('inf')]
    rates = [
        base_rate,
        base_rate + incremental_rate,
        base_rate + 2 * incremental_rate,
        base_rate + 3 * incremental_rate,
        base_rate + 4 * incremental_rate,
    ]
    
    tax = 0.0
    remaining = excess
    
    for bracket_width, rate in zip(brackets, rates):
        if remaining <= 0:
            break
        taxable = min(remaining, bracket_width)
        tax += taxable * rate * repeater_multiplier
        remaining -= taxable
    
    monthly_tax = tax / 12
    logger.debug(f"[Cost] 奢侈税: 月度={monthly_tax:.2f}M")
    return monthly_tax


# @formula: Eq.26-28 - Total Cost Aggregation (Task 4 扩展)
def compute_total_cost(
    state: State,
    decision: Decision,
    expansion_params: Optional[ExpansionParameters] = None,
    expansion_context: Optional[dict] = None,
    include_media: bool = True,
    media_params: Optional[MediaParameters] = None,
) -> float:
    """
    总成本计算 (Eq. 29)
    
    Cost_t = Salary_t + OpCost_t + LuxTax_t + Interest_t [+ Travel_Exp]
    
    Task 3: 支持扩展成本调整 (Staff/Ops Density Multiplier, Travel Distance)
    """
    salary = compute_salary_cost(state.roster)
    dead_money = sum(item.annual_hit for item in state.finance.dead_money) / 12
    
    # 扩展调整逻辑
    adjusted_base_opex = 50.0
    travel_cost_monthly = 0.0
    
    if expansion_params and expansion_context:
        # 1. 密度乘数 (Staff & Ops)
        n_base = expansion_context.get('n_near_base', 0)
        n_new = expansion_context.get('n_near_new', n_base)
        phi = compute_competition_density_multiplier(n_base, n_new, expansion_params)
        
        # 假设 Base Opex 包含 Staff (50%) 和 Venue Ops (50%)
        # Staff ~ Phi, Ops ~ 1 + 0.05(Phi-1)
        staff_mult = phi
        ops_mult = 1.0 + 0.05 * (phi - 1.0)
        blended_mult = 0.5 * staff_mult + 0.5 * ops_mult
        adjusted_base_opex = 50.0 * blended_mult
        
        # 2. 差旅成本增加
        # expansion_context 需提供 'delta_dist_km' 或直接由 engine 计算好传入
        # 这里假设传入 delta_dist_km (平均每次客场距离增量 * 场次?) 
        # T3 公式 Cost_travel = c_D * Delta_D. Delta_D 是总里程增量.
        delta_dist_km = expansion_context.get('delta_dist_km', 0.0)
        travel_cost_annual = compute_travel_cost_increase(0.0, delta_dist_km, expansion_params)
        travel_cost_monthly = travel_cost_annual / 12.0
    
    opex = compute_operating_cost(
        venue=decision.venue,
        roster_size=len(state.roster),
        base_opex=adjusted_base_opex,
    )
    
    luxury_tax = compute_luxury_tax(
        total_salary=state.total_salary,
        luxury_threshold=state.finance.luxury_tax_threshold,
        apron=state.finance.apron,
    )
    
    interest = state.finance.debt * 0.05 / 12
    
    # Task 4: 添加媒体成本
    media_cost_monthly = 0.0
    if include_media:
        media_cost_monthly = compute_media_cost(
            r_stream=decision.merch.r_stream,
            n_spon=decision.merch.n_spon,
            media_params=media_params,
        )
    
    total_cost = salary + dead_money + opex + luxury_tax + interest + travel_cost_monthly + media_cost_monthly
    
    if expansion_params:
         logger.debug(f"[Cost+Exp] 总成本={total_cost:.2f}M (Travel={travel_cost_monthly:.2f}M, OpexBase={adjusted_base_opex:.1f})")
    elif include_media:
         logger.debug(f"[Cost+Media] 总成本={total_cost:.2f}M (Media={media_cost_monthly:.2f}M)")
    else:
         logger.info(f"[Cost] 总成本={total_cost:.2f}M")
         
    return total_cost
