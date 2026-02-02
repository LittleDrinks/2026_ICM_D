"""
收入模型: Eq. 20-25

论文章节: Section 4 (Financial Model - Revenue)

公式映射:
- M_macro,t (Eq. 20): compute_macro_multiplier() - 宏观经济乘数
- R_star,t (Eq. 21): compute_star_revenue() - 明星收入
- Gate_t (Eq. 23): compute_gate_revenue() - 门票收入
- Merc_t (Eq. 24): compute_merch_revenue() - 商品收入
- Revenue_t (Eq. 25): compute_total_revenue() - 总收入
"""

from typing import Dict, Optional
import numpy as np
import logging

from src.core.state import State, PlayerState
from src.core.types import Decision, TicketingDecision, MerchDecision, VenueDecision
from src.models.performance import compute_saturation
from src.models.functions import f_demand, get_function
from src.core.params import ExpansionParameters
from src.models.finance.expansion import apply_revenue_adjustments

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


# @formula: Eq.20 - Macro Multiplier
def compute_macro_multiplier(
    disp_income_ny: float,
    baseline_di: float,
    unemployment: float,
    attn_alt_sports: float,
    *,
    delta: float = 0.1,
) -> float:
    """
    宏观经济乘数计算 (Eq. 20)
    
    M_{macro,t} = (DispIncome_{NY,t} / BaselineDI)
                  * (1 - Unemployment_t)
                  * (1 - δ * Attn_{AltSports,t})
    """
    income_ratio = disp_income_ny / baseline_di if baseline_di > 0 else 1.0
    employment_factor = 1.0 - unemployment
    competition_factor = 1.0 - delta * attn_alt_sports
    
    m_macro = income_ratio * employment_factor * competition_factor
    logger.debug(f"[Macro] M_macro={m_macro:.3f}")
    
    return float(np.clip(m_macro, 0.1, 2.0))


# @formula: Eq.21 - Star Power Revenue
def compute_star_revenue(
    roster: Dict[str, PlayerState],
    *,
    beta_star: float = 2.0,
    b_ref: float = 80.0,
) -> float:
    """
    明星球员收入计算 (Eq. 21)
    
    R_{star,t} = Σ_{i ∈ I_t} β_★ * (B_{i,t} / B_{ref})
    """
    r_star_annual = 0.0
    
    for player in roster.values():
        if player.brand is not None:
            b_it = player.brand
        else:
            b_it = player.pps * 0.7 + player.experience * 3.0
        r_star_annual += beta_star * (b_it / b_ref)
    
    monthly_r_star = r_star_annual / 12
    logger.debug(f"[StarRevenue] 月度={monthly_r_star:.2f}M")
    return monthly_r_star


# @formula: Eq.23 - Gate Revenue
def compute_gate_revenue(
    ticketing: TicketingDecision,
    market_saturation: float,
    fan_satisfaction: float,
    wins: float,
    *,
    base_revenue: float = 100.0,
    win_elasticity: float = 0.02,
) -> float:
    """
    门票收入计算 (Eq. 23)
    
    Gate_t = base * sat * satisfaction * price_effect * (1 + win_elasticity * wins)
    """
    win_effect = 1 + win_elasticity * wins
    
    demand_factor = f_demand(
        ticketing.p_reg,
        base_demand=market_saturation * fan_satisfaction,
        elasticity=-1.2,
    )
    
    f_gate = get_function("f_gate")
    base_gate = f_gate(ticketing, market_saturation, base_revenue=base_revenue)
    
    monthly_gate = base_gate * demand_factor * win_effect / 12
    logger.debug(f"[Gate] 月度={monthly_gate:.2f}M")
    return monthly_gate


# @formula: Eq.24 - Merchandise Revenue
def compute_merch_revenue(
    merch: MerchDecision,
    market_saturation: float,
    brand_value: float,
    *,
    base_revenue: float = 50.0,
    brand_elasticity: float = 0.0001,
) -> float:
    """
    商品收入计算 (Eq. 24)
    
    Merc_t = base * sat * price_effect * (1 + brand_elasticity * brand_value)
    """
    brand_effect = 1 + brand_elasticity * brand_value
    
    demand_factor = f_demand(
        merch.p_merc,
        base_demand=market_saturation,
        elasticity=-1.0,
    )
    
    f_merc = get_function("f_merc")
    base_merch = f_merc(merch, market_saturation, base_revenue=base_revenue)
    
    monthly_merch = base_merch * demand_factor * brand_effect / 12
    logger.debug(f"[Merc] 月度={monthly_merch:.2f}M")
    return monthly_merch


# @formula: Ext - Sponsor Revenue (非论文扩展)
def compute_sponsor_revenue(
    merch: MerchDecision,
    tv_revenue: float,
    wins: float,
    *,
    base_sponsor: float = 5.0,
    win_elasticity: float = 0.01,
) -> float:
    """
    赞助收入计算 (扩展项)
    
    Spon_t = n_spon * base_sponsor * (1 + win_elasticity * wins) * stream_effect
    """
    win_effect = 1 + win_elasticity * wins
    stream_effect = merch.r_stream
    return merch.n_spon * base_sponsor * win_effect * stream_effect / 12


# @formula: Ext - Venue Revenue (非论文扩展)
def compute_venue_revenue(
    venue: VenueDecision,
    market_saturation: float,
    *,
    ad_revenue_per_slot: float = 0.2,
    food_base: float = 20.0,
) -> float:
    """
    场馆收入计算（广告位、餐饮等）
    
    Venue_t = n_ads * ad_revenue + food_base * p_food
    """
    ad_revenue = venue.n_ads * ad_revenue_per_slot * market_saturation
    food_revenue = food_base * venue.p_food * market_saturation
    return (ad_revenue + food_revenue) / 12


# @formula: Eq.25 - Total Revenue
def compute_total_revenue(
    state: State,
    decision: Decision,
    wins: float,
    *,
    m_macro: float = 1.0,
    include_extensions: bool = False,
    expansion_params: Optional[ExpansionParameters] = None,
    expansion_context: Optional[Dict[str, float]] = None,
) -> float:
    """
    总收入计算 (Eq. 25)
    
    Rev_t = M_{macro,t} · S_{sat}(Wins_t) · (TV_t + Gate_t + Merc_t) + R_{star,t}
    
    Task 3: 支持扩军冲击调整 (Expansion Shock).
    """
    s_sat = compute_saturation(wins)
    logger.debug(f"[Revenue] 胜场={wins:.1f} → 饱和度 S_sat={s_sat:.4f}")
    
    gate = compute_gate_revenue(
        ticketing=decision.ticketing,
        market_saturation=s_sat,
        fan_satisfaction=state.market.fan_satisfaction,
        wins=wins,
    )
    
    merch = compute_merch_revenue(
        merch=decision.merch,
        market_saturation=s_sat,
        brand_value=state.market.brand_value,
    )
    
    # 拆分电视转播收入 (Task 3 新增组件)
    tv_nat_monthly = state.market.tv_revenue / 12
    rsn_monthly = getattr(state.market, 'rsn_revenue', 0.0) / 12
    str_monthly = getattr(state.market, 'streaming_revenue', 0.0) / 12
    
    sponsor = 0.0
    venue_rev = 0.0
    
    if include_extensions:
        sponsor = compute_sponsor_revenue(
            merch=decision.merch,
            tv_revenue=state.market.tv_revenue,
            wins=wins,
        )
        venue_rev = compute_venue_revenue(
            venue=decision.venue,
            market_saturation=s_sat,
        )
    
    # 构建基础收入组件 (月度)
    base_revs = {
        'national_tv': tv_nat_monthly,
        'rsn': rsn_monthly,
        'streaming': str_monthly,
        'gate': gate,
        'merch': merch,
        'spon': sponsor,
    }
    
    # 应用扩军调整
    if expansion_params and expansion_params.ENABLED and expansion_context:
        base_revs = apply_revenue_adjustments(
            base_revenues=base_revs,
            phi_comp=expansion_context.get('phi_comp', 1.0),
            delta_sat=s_sat, # 使用 S_sat 作为 delta (相对于 0)
            n_current=int(expansion_context.get('n_current', 30)),
            params=expansion_params
        )
    
    # 聚合
    # 注意: 原始模型只包含 tv_revenue (national), gate, merch
    # Task 3 增加了 RSN, Streaming, Sponsor (if ext)
    # 如果 expansion.ENABLED 或 include_extensions，我们需要加总所有
    
    if expansion_params and expansion_params.ENABLED:
        # 在扩军模式下，我们包含所有组件
        base_revenue = sum(base_revs.values()) + venue_rev
    else:
        # 兼容旧模式: 只加 National TV + RSN/Str/Spon (此时为 0) + Gate + Merch
        # 确保不破坏 Task 1/2 的行为
        base_revenue = (
            base_revs['national_tv'] + 
            base_revs['gate'] + 
            base_revs['merch']
        )
        if include_extensions:
            base_revenue += base_revs['spon'] + venue_rev
            # RSN/Streaming 默认为 0，即使有值，若未显式启用扩军或扩展，可能不应计入?
            # 这里的 RSN/Streaming 是我们在 Task 3 State 中新增的. 
            # 如果 Task 1/2 运行，State 中可能有它们 (default defaults).
            # 但 Task 1/2 应该保持不变. 
            # 原始代码: base_revenue = tv_monthly + gate + merch. 
            # 所以我们只加这个. Correct.
    
    modulated_revenue = m_macro * s_sat * base_revenue
    r_star = compute_star_revenue(state.roster)
    total_revenue = modulated_revenue + r_star
    
    logger.info(f"[Revenue] 总收入={total_revenue:.2f}M")
    return total_revenue
