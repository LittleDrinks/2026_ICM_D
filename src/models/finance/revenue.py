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
from src.core.params import ExpansionParameters, MediaParameters
from src.models.finance.expansion import apply_revenue_adjustments


# @formula: T4 Eq - Streaming Revenue
def compute_streaming_revenue(
    r_stream: float,
    wins: float,
    *,
    base_rev: float = 15.0,
    elasticity: float = 0.5,
    win_elasticity: float = 0.005,
) -> float:
    """
    流媒体收入计算 (Task 4 - T4.tex)
    
    R_{stream,t} = Base * (r_stream)^α * (1 + ε_win * Wins)
    
    Args:
        r_stream: 流媒体投资乘数 [0.5, 2.0]
        wins: 当期胜场数
        base_rev: 基础年度收入 (M$)
        elasticity: 投资弹性 (α)
        win_elasticity: 胜场弹性 (ε_win, 应很小 < 0.01)
        
    Returns:
        float: 月度流媒体收入 (M$)
    """
    # R = Base * r^α * (1 + ε * W)
    investment_effect = r_stream ** elasticity
    win_effect = 1.0 + win_elasticity * wins
    annual_rev = base_rev * investment_effect * win_effect
    monthly_rev = annual_rev / 12.0
    
    logger.debug(f"[MediaRev] Streaming: r={r_stream:.2f}, α={elasticity:.2f} → 月度={monthly_rev:.2f}M")
    return monthly_rev


# @formula: T4 Eq - Sponsorship Revenue
def compute_sponsorship_revenue(
    n_spon: int,
    wins: float,
    *,
    base_per_unit: float = 1.0,
    win_elasticity: float = 0.005,
) -> float:
    """
    赞助收入计算 (Task 4 - T4.tex)
    
    R_{spon,t} = n_spon * BasePerUnit * (1 + ε_win * Wins)
    
    Args:
        n_spon: 赞助商数量 [0, 20]
        wins: 当期胜场数
        base_per_unit: 每赞助单元年度收入 (M$)
        win_elasticity: 胜场弹性 (ε_win, 应很小 < 0.01)
        
    Returns:
        float: 月度赞助收入 (M$)
    """
    win_effect = 1.0 + win_elasticity * wins
    annual_rev = n_spon * base_per_unit * win_effect
    monthly_rev = annual_rev / 12.0
    
    logger.debug(f"[MediaRev] Sponsor: n={n_spon}, → 月度={monthly_rev:.2f}M")
    return monthly_rev


# @formula: T4 Eq - Combined Media Revenue
def compute_media_revenue(
    r_stream: float,
    n_spon: int,
    wins: float,
    media_params: Optional[MediaParameters] = None,
) -> float:
    """
    综合媒体收入计算 (Task 4 - T4.tex)
    
    R_media = R_stream + R_spon
    
    Args:
        r_stream: 流媒体投资乘数
        n_spon: 赞助商数量
        wins: 当期胜场数
        media_params: 媒体参数配置 (如果为 None 则使用默认值)
        
    Returns:
        float: 月度媒体总收入 (M$)
    """
    if media_params is None:
        media_params = MediaParameters()
    
    streaming = compute_streaming_revenue(
        r_stream=r_stream,
        wins=wins,
        base_rev=media_params.base_streaming_rev,
        elasticity=media_params.streaming_elasticity,
        win_elasticity=media_params.streaming_win_elasticity,
    )
    
    sponsorship = compute_sponsorship_revenue(
        n_spon=n_spon,
        wins=wins,
        base_per_unit=media_params.base_sponsor_rev_per_unit,
        win_elasticity=media_params.sponsor_win_elasticity,
    )
    
    total = streaming + sponsorship
    logger.debug(f"[MediaRev] 总计: {total:.2f}M (流媒体={streaming:.2f}M + 赞助={sponsorship:.2f}M)")
    return total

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


# @formula: Eq.25 - Total Revenue (Task 4 扩展)
def compute_total_revenue(
    state: State,
    decision: Decision,
    wins: float,
    *,
    m_macro: float = 1.0,
    include_extensions: bool = False,
    include_media: bool = True,
    expansion_params: Optional[ExpansionParameters] = None,
    expansion_context: Optional[Dict[str, float]] = None,
    media_params: Optional[MediaParameters] = None,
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
    # delta_sat: 扩军带来的胜率变化导致的饱和度变化
    # phi_comp: 竞争密度乘数，从上下文获取
    if expansion_params and expansion_params.ENABLED and expansion_context:
        # 计算 delta_sat: 扩军后 s_sat - 基线 s_sat
        # 基线 s_sat (30队) vs 扩军 s_sat (32队，对手变弱)
        baseline_s_sat = expansion_context.get('baseline_s_sat', s_sat)
        delta_sat = s_sat - baseline_s_sat
        
        phi_comp = expansion_context.get('phi_comp', 1.0)
        n_current = int(expansion_context.get('n_current', 32))
        
        logger.debug(f"[Expansion] phi_comp={phi_comp:.3f}, delta_sat={delta_sat:.4f}, n={n_current}")
        
        base_revs = apply_revenue_adjustments(
            base_revenues=base_revs,
            phi_comp=phi_comp,
            delta_sat=delta_sat,
            n_current=n_current,
            params=expansion_params
        )
    
    # 聚合：T3 要求所有六大收入分量都要纳入
    # national_tv + rsn + streaming + gate + merch + spon
    base_revenue = (
        base_revs['national_tv'] + 
        base_revs['rsn'] +
        base_revs['streaming'] +
        base_revs['gate'] + 
        base_revs['merch'] +
        base_revs['spon']
    )
    
    if include_extensions:
        base_revenue += venue_rev
    
    modulated_revenue = m_macro * s_sat * base_revenue
    r_star = compute_star_revenue(state.roster)
    total_revenue = modulated_revenue + r_star
    
    # Task 4: 添加媒体收入 (内生化流媒体 + 赞助)
    if include_media:
        media_rev = compute_media_revenue(
            r_stream=decision.merch.r_stream,
            n_spon=decision.merch.n_spon,
            wins=wins,
            media_params=media_params,
        )
        # 媒体收入不受宏观乘数和饱和度调节 (合同固定)
        total_revenue += media_rev
        logger.debug(f"[Revenue+Media] 媒体贡献={media_rev:.2f}M")
    
    logger.info(f"[Revenue] 总收入={total_revenue:.2f}M")
    return total_revenue
