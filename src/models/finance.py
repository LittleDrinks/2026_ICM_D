"""
财务模型: 收入、成本和利润计算

论文章节: Section 4 (Financial Model)

公式映射:
- Gate_t: compute_gate_revenue() - 门票收入
- Merc_t: compute_merch_revenue() - 商品收入
- Spon_t: compute_sponsor_revenue() - 赞助收入
- Venue_t: compute_venue_revenue() - 场馆收入
- Revenue_t: compute_total_revenue() - 总收入
- Salary_t: compute_salary_cost() - 薪资成本
- OpCost_t: compute_operating_cost() - 运营成本
- LuxTax_t: compute_luxury_tax() - 奢侈税
- Cost_t: compute_total_cost() - 总成本
- Profit_t: compute_profit() - 利润
- V_T: compute_terminal_value() - 终端价值 (FR-D11)
"""

from typing import Dict, Optional
import numpy as np

from src.core.state import State, PlayerState
from src.core.types import Decision, TicketingDecision, MerchDecision, VenueDecision


def compute_gate_revenue(
    ticketing: TicketingDecision,
    market_saturation: float,
    fan_satisfaction: float,
    wins: float,
    *,
    base_revenue: float = 100.0,  # $M per season
    win_elasticity: float = 0.02,
) -> float:
    """
    门票收入计算
    
    Gate_t = base * sat * satisfaction * price_effect * (1 + win_elasticity * wins)
    
    # 可修改：占位符实现
    # 考虑饱和度、满意度、票价和胜场效应
    
    Args:
        ticketing: 票务决策
        market_saturation: 市场饱和度 [0, 1]
        fan_satisfaction: 球迷满意度 [0, 1]
        wins: 胜场数
        base_revenue: 基准门票收入 ($M)
        win_elasticity: 胜场弹性
        
    Returns:
        Gate_t: 门票收入 ($M)
    """
    price_effect = ticketing.effective_price_index
    win_effect = 1 + win_elasticity * wins
    
    # 饱和度限制需求
    demand_factor = market_saturation * fan_satisfaction
    
    # 高票价可能降低需求
    price_demand_curve = 1.2 - 0.2 * ticketing.p_reg
    
    return base_revenue * demand_factor * price_effect * win_effect * price_demand_curve / 12


def compute_merch_revenue(
    merch: MerchDecision,
    market_saturation: float,
    brand_value: float,
    *,
    base_revenue: float = 50.0,  # $M per season
    brand_elasticity: float = 0.0001,
) -> float:
    """
    商品收入计算
    
    Merc_t = base * sat * price_effect * (1 + brand_elasticity * brand_value)
    
    Args:
        merch: 商品决策
        market_saturation: 市场饱和度
        brand_value: 品牌价值 ($M)
        base_revenue: 基准商品收入 ($M)
        brand_elasticity: 品牌弹性
        
    Returns:
        Merc_t: 商品收入 ($M)
    """
    brand_effect = 1 + brand_elasticity * brand_value
    
    # 赞助商数量增加收入
    sponsor_bonus = 1 + 0.05 * merch.n_spon
    
    return base_revenue * market_saturation * merch.p_merc * brand_effect * sponsor_bonus / 12


def compute_sponsor_revenue(
    merch: MerchDecision,
    tv_revenue: float,
    wins: float,
    *,
    base_sponsor: float = 5.0,  # $M per sponsor per season
    win_elasticity: float = 0.01,
) -> float:
    """
    赞助收入计算
    
    Spon_t = n_spon * base_sponsor * (1 + win_elasticity * wins) * stream_effect
    
    Args:
        merch: 商品决策
        tv_revenue: 电视转播收入
        wins: 胜场数
        base_sponsor: 每个赞助商基准收入 ($M)
        win_elasticity: 胜场弹性
        
    Returns:
        Spon_t: 赞助收入 ($M)
    """
    win_effect = 1 + win_elasticity * wins
    stream_effect = merch.r_stream
    
    return merch.n_spon * base_sponsor * win_effect * stream_effect / 12


def compute_venue_revenue(
    venue: VenueDecision,
    market_saturation: float,
    *,
    ad_revenue_per_slot: float = 0.2,  # $M per slot per season
    food_base: float = 20.0,  # $M per season
) -> float:
    """
    场馆收入计算（广告位、餐饮等）
    
    Venue_t = n_ads * ad_revenue + food_base * p_food
    
    Args:
        venue: 场馆决策
        market_saturation: 市场饱和度
        ad_revenue_per_slot: 每广告位收入
        food_base: 基准餐饮收入
        
    Returns:
        Venue_t: 场馆收入 ($M)
    """
    ad_revenue = venue.n_ads * ad_revenue_per_slot * market_saturation
    food_revenue = food_base * venue.p_food * market_saturation
    
    return (ad_revenue + food_revenue) / 12


def compute_total_revenue(
    state: State,
    decision: Decision,
    wins: float,
) -> float:
    """
    总收入计算
    
    Revenue_t = Gate_t + Merc_t + Spon_t + Venue_t + TV_t
    
    Args:
        state: 当前状态
        decision: 当前决策
        wins: 预期胜场
        
    Returns:
        Revenue_t: 总收入 ($M/月)
    """
    gate = compute_gate_revenue(
        ticketing=decision.ticketing,
        market_saturation=state.market.market_saturation,
        fan_satisfaction=state.market.fan_satisfaction,
        wins=wins,
    )
    
    merch = compute_merch_revenue(
        merch=decision.merch,
        market_saturation=state.market.market_saturation,
        brand_value=state.market.brand_value,
    )
    
    sponsor = compute_sponsor_revenue(
        merch=decision.merch,
        tv_revenue=state.market.tv_revenue,
        wins=wins,
    )
    
    venue = compute_venue_revenue(
        venue=decision.venue,
        market_saturation=state.market.market_saturation,
    )
    
    # TV 收入（联盟分成，按月）
    tv_monthly = state.market.tv_revenue / 12
    
    return gate + merch + sponsor + venue + tv_monthly


def compute_salary_cost(
    roster: Dict[str, PlayerState],
) -> float:
    """
    薪资成本计算
    
    Salary_t = sum_i (Sal_i) / 12
    
    Args:
        roster: 阵容字典
        
    Returns:
        Salary_t: 月度薪资成本 ($M)
    """
    total_salary = sum(p.salary for p in roster.values())
    return total_salary / 12


def compute_operating_cost(
    venue: VenueDecision,
    roster_size: int,
    *,
    base_opex: float = 50.0,  # $M per season
    per_player_cost: float = 0.5,  # $M per player per season
) -> float:
    """
    运营成本计算
    
    OpCost_t = base_opex * b_maint + roster_size * per_player_cost
    
    Args:
        venue: 场馆决策
        roster_size: 阵容人数
        base_opex: 基准运营成本
        per_player_cost: 每球员成本
        
    Returns:
        OpCost_t: 月度运营成本 ($M)
    """
    maintenance = base_opex * venue.b_maint
    player_cost = roster_size * per_player_cost
    
    return (maintenance + player_cost) / 12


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
    
    # 可修改：占位符实现
    # 使用简化的累进税率
    
    Args:
        total_salary: 总薪资
        luxury_threshold: 奢侈税阈值
        apron: 硬上限
        base_rate: 基础税率
        incremental_rate: 累进增量
        repeater_multiplier: 累犯乘数
        
    Returns:
        LuxTax_t: 奢侈税 ($M/年)
    """
    if total_salary <= luxury_threshold:
        return 0.0
    
    excess = total_salary - luxury_threshold
    
    # 简化累进税：每 5M 增加一档
    brackets = [5.0, 5.0, 5.0, 5.0, float('inf')]  # 档位宽度
    rates = [base_rate, base_rate + incremental_rate, 
             base_rate + 2 * incremental_rate, 
             base_rate + 3 * incremental_rate,
             base_rate + 4 * incremental_rate]
    
    tax = 0.0
    remaining = excess
    
    for bracket_width, rate in zip(brackets, rates):
        if remaining <= 0:
            break
        taxable = min(remaining, bracket_width)
        tax += taxable * rate * repeater_multiplier
        remaining -= taxable
    
    return tax / 12  # 月度


def compute_total_cost(
    state: State,
    decision: Decision,
) -> float:
    """
    总成本计算
    
    Cost_t = Salary_t + OpCost_t + LuxTax_t + Interest_t
    
    Args:
        state: 当前状态
        decision: 当前决策
        
    Returns:
        Cost_t: 总成本 ($M/月)
    """
    salary = compute_salary_cost(state.roster)
    
    opex = compute_operating_cost(
        venue=decision.venue,
        roster_size=len(state.roster),
    )
    
    luxury_tax = compute_luxury_tax(
        total_salary=state.total_salary,
        luxury_threshold=state.finance.luxury_tax_threshold,
        apron=state.finance.apron,
    )
    
    # 债务利息（月度）
    interest = state.finance.debt * 0.05 / 12
    
    return salary + opex + luxury_tax + interest


def compute_profit(
    state: State,
    decision: Decision,
    wins: float,
) -> float:
    """
    利润计算
    
    Profit_t = Revenue_t - Cost_t
    
    Args:
        state: 当前状态
        decision: 当前决策
        wins: 预期胜场
        
    Returns:
        Profit_t: 月度利润 ($M)
    """
    revenue = compute_total_revenue(state, decision, wins)
    cost = compute_total_cost(state, decision)
    
    return revenue - cost


def compute_terminal_value(
    final_state: State,
    *,
    discount_rate: float = 0.10,
    terminal_growth_rate: float = 0.03,
    fcf_multiple: float = 15.0,
) -> float:
    """
    终端价值计算 (FR-D11, DCF Gordon Growth Model)
    
    V_T = FCF_T * (1 + g) / (r - g)
    
    或使用倍数法：
    V_T = FCF_T * multiple
    
    # 可修改：占位符实现
    # 使用 Gordon 增长模型
    
    Args:
        final_state: 终端状态
        discount_rate: 折现率 r
        terminal_growth_rate: 永续增长率 g
        fcf_multiple: 自由现金流倍数（备用）
        
    Returns:
        V_T: 终端价值 ($M)
    """
    # 估算终端年 FCF（简化：使用品牌价值的一定比例）
    estimated_fcf = final_state.market.brand_value * 0.05  # 5% of brand value as FCF
    
    # Gordon Growth Model
    if discount_rate > terminal_growth_rate:
        terminal_value = estimated_fcf * (1 + terminal_growth_rate) / (discount_rate - terminal_growth_rate)
    else:
        # 使用倍数法作为后备
        terminal_value = estimated_fcf * fcf_multiple
    
    return terminal_value
