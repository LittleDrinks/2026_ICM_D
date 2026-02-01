"""
财务模型: 收入、成本和利润计算 (Eq. 20-29)

论文章节: Section 4 (Financial Model)

公式映射:
- M_macro,t (Eq. 20): compute_macro_multiplier() - 宏观经济乘数
- R_star,t (Eq. 21): compute_star_revenue() - 明星收入
- S_sat,t (Eq. 22): from performance.py compute_saturation() - 饱和度函数
- Gate_t (Eq. 23): compute_gate_revenue() - 门票收入
    # 可修改：论文仅指定 f_gate(x_tick, S_sat)，具体形式需自定义
- Merc_t (Eq. 24): compute_merch_revenue() - 商品收入
    # 可修改：论文仅指定 f_merc(x_merc, S_sat)，具体形式需自定义
- Revenue_t (Eq. 25): compute_total_revenue() - 总收入
- Salary_t (Eq. 26): compute_salary_cost() - 薪资成本
- OpCost_t (Eq. 27): compute_operating_cost() - 运营成本
- Staff_cost (Eq. 28): 员工成本 = E_staff,t（决策变量）
- DCF (Eq. 29): compute_terminal_value() - 终端价值 (FR-D11)
- LuxTax: compute_luxury_tax() - 奢侈税 (NBA CBA 规则，非论文公式)
- Cost_t: compute_total_cost() - 总成本
- Profit_t: compute_profit() - 利润
"""

from typing import Dict, Optional
import numpy as np
import logging

from src.core.state import State, PlayerState
from src.core.types import Decision, TicketingDecision, MerchDecision, VenueDecision
from src.models.performance import compute_saturation
from src.models.functions import f_demand, get_function

# 创建专用日志记录器
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# @formula: Eq.20 - Macro Multiplier
# @var: M_{macro,t} (float) - 宏观经济乘数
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
    
    LaTeX notation:
      M_{macro,t} = (DispIncome_{NY,t} / BaselineDI)
                    * (1 - Unemployment_t)
                    * (1 - δ * Attn_{AltSports,t})
    
    符号定义:
      - DispIncome_{NY,t}: 纽约地区可支配收入 ($)
      - BaselineDI: 基准可支配收入 ($)，用于归一化
      - Unemployment_t: 失业率 [0, 1]
      - Attn_{AltSports,t}: 替代体育关注度 [0, 1]（如 MLS、电竞等）
      - δ: 替代竞争参数 (Table 1 输入)
    
    # 可修改：占位符实现
    # 具体宏观经济序列由输入数据提供
    
    Args:
        disp_income_ny: 纽约可支配收入 DispIncome_{NY,t}
        baseline_di: 基准可支配收入 BaselineDI
        unemployment: 失业率 Unemployment_t [0, 1]
        attn_alt_sports: 替代体育关注度 Attn_{AltSports,t} [0, 1]
        delta: 替代竞争参数 δ
        
    Returns:
        M_macro: 宏观经济乘数 (通常在 [0.5, 1.5] 范围内)
    """
    # Eq. 20: 论文公式
    income_ratio = disp_income_ny / baseline_di if baseline_di > 0 else 1.0
    employment_factor = 1.0 - unemployment
    competition_factor = 1.0 - delta * attn_alt_sports
    
    m_macro = income_ratio * employment_factor * competition_factor
    
    logger.debug(f"[Macro] 收入比={income_ratio:.3f}, 就业={employment_factor:.3f}, 竞争={competition_factor:.3f} → M_macro={m_macro:.3f}")
    
    # 合理性检查
    return float(np.clip(m_macro, 0.1, 2.0))

# @formula: Eq.21 - Star Power Revenue
# @var: R_{star,t} (float) - 明星收入
def compute_star_revenue(
    roster: Dict[str, PlayerState],
    *,
    beta_star: float = 2.0,  # $M per unit brand score
    b_ref: float = 80.0,     # 参考品牌分数
) -> float:
    """
    明星球员收入计算 (Eq. 21)
    
    LaTeX notation:
      R_{star,t} = Σ_{i ∈ I_t} β_★ * (B_{i,t} / B_{ref})
    
    符号定义:
      - β_★: 明星效应系数 ($M per brand unit)
      - B_{i,t}: 球员 i 的品牌分数（Table 1 输入或从属性计算）
      - B_{ref}: 参考品牌分数（如联盟平均明星品牌值）
    
    # 可修改：占位符实现
    # B_{i,t} 使用 PPS 和经验的组合作为代理
    
    Args:
        roster: 阵容字典
        beta_star: 明星效应系数 β_★
        b_ref: 参考品牌分数 B_{ref}
        
    Returns:
        R_star: 明星收入 ($M/月)
    """
    # Eq. 21: 论文公式
    r_star_annual = 0.0
    player_count = 0
    
    for player in roster.values():
        # 优先使用品牌分数输入
        if player.brand is not None:
            b_it = player.brand
        else:
            # 回退：使用 PPS 和经验组合作为代理
            b_it = player.pps * 0.7 + player.experience * 3.0
        player_contribution = beta_star * (b_it / b_ref)
        r_star_annual += player_contribution
        player_count += 1
    
    # 转换为月度
    monthly_r_star = r_star_annual / 12
    logger.debug(f"[StarRevenue] {player_count}名球员 → 年度={r_star_annual:.2f}M, 月度={monthly_r_star:.2f}M")
    return monthly_r_star

# @formula: Eq.23 - Gate Revenue
# @var: Gate_t (float) - 门票收入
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
    门票收入计算 (Eq. 23)
    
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
    win_effect = 1 + win_elasticity * wins
    logger.debug(f"[Gate] 胜场效应: wins={wins:.1f} → 乘数={win_effect:.3f}")
    
    # 需求弹性 (Eq. 23)
    demand_factor = f_demand(
        ticketing.p_reg,
        base_demand=market_saturation * fan_satisfaction,
        elasticity=-1.2,
    )
    
    f_gate = get_function("f_gate")
    base_gate = f_gate(ticketing, market_saturation, base_revenue=base_revenue)
    
    monthly_gate = base_gate * demand_factor * win_effect / 12
    logger.debug(f"[Gate] 票价={ticketing.p_reg:.2f}, 饱和度={market_saturation:.3f}, 需求={demand_factor:.3f} → 月度={monthly_gate:.2f}M")
    return monthly_gate

# @formula: Eq.24 - Merchandise Revenue
# @var: Merc_t (float) - 商品/赞助收入
def compute_merch_revenue(
    merch: MerchDecision,
    market_saturation: float,
    brand_value: float,
    *,
    base_revenue: float = 50.0,  # $M per season
    brand_elasticity: float = 0.0001,
) -> float:
    """
    商品收入计算 (Eq. 24)
    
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
    
    demand_factor = f_demand(
        merch.p_merc,
        base_demand=market_saturation,
        elasticity=-1.0,
    )
    
    f_merc = get_function("f_merc")
    base_merch = f_merc(merch, market_saturation, base_revenue=base_revenue)
    
    monthly_merch = base_merch * demand_factor * brand_effect / 12
    logger.debug(f"[Merc] 价格={merch.p_merc:.2f}, 品牌={brand_value:.2f}M, 需求={demand_factor:.3f} → 月度={monthly_merch:.2f}M")
    return monthly_merch

# @formula: Ext - Sponsor Revenue (非论文扩展)
# @var: Sponsor_t (float) - 赞助收入扩展项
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

# @formula: Ext - Venue Revenue (非论文扩展)
# @var: Venue_t (float) - 场馆收入扩展项
def compute_venue_revenue(
    venue: VenueDecision,
    market_saturation: float,
    *,
    ad_revenue_per_slot: float = 0.2,  # $M per slot per season
    food_base: float = 20.0,  # $M per season
) -> float:
    """
    场馆收入计算（广告位、餐饮等） (Eq. 25)
    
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

# @formula: Eq.25 - Total Revenue
# @var: Rev_t (float) - 月度总收入
def compute_total_revenue(
    state: State,
    decision: Decision,
    wins: float,
    *,
    m_macro: float = 1.0,
    include_extensions: bool = False,  # 修复 I5: 扩展项开关，默认关闭以符合论文
) -> float:
    """
    总收入计算 (Eq. 25)
    
    LaTeX notation:
      Rev_t = M_{macro,t} \cdot S_{sat}(Wins_t) \cdot (TV_t + Gate_t + Merc_t) + R_{star,t}
    
    符号定义:
      - M_{macro,t}: 宏观经济乘数 (Eq. 20)
      - S_{sat}(Wins_t): 胜场饱和度函数 (Eq. 22)，内部从 wins 计算
      - TV_t: 电视转播收入（联盟分成）
      - Gate_t: 门票收入 (Eq. 23)
      - Merc_t: 商品收入 (Eq. 24)
      - R_{star,t}: 明星球员收入 (Eq. 21)
    
    修复 (FR-A01, FR-A02):
      - wins 参数必需，用于计算 S_{sat}
      - 移除 s_sat 外部参数，统一在函数内部从 wins 计算
    
    注意 (修复 I5):
      - 场馆收入 (Venue) 和赞助收入 (Sponsor) 是代码扩展，非论文原公式
      - 默认 include_extensions=False 以符合论文 1:1 复刻要求
      - 设置 include_extensions=True 启用扩展收入项
    
    Args:
        state: 当前状态
        decision: 当前决策
        wins: 预期胜场 (必需，用于计算 S_{sat})
        m_macro: 宏观经济乘数 M_{macro,t}（默认 1.0，应由调用方提供）
        include_extensions: 是否包含非论文扩展收入项 (默认 False)
        
    Returns:
        Revenue_t: 总收入 ($M/月)
    """
    # 链路修复 (FR-A01): 从 wins 计算饱和度 S_{sat}(Wins_t)
    s_sat = compute_saturation(wins)
    logger.debug(f"[Revenue] 胜场={wins:.1f} → 饱和度 S_sat={s_sat:.4f}")
    
    # 计算基础收入组件 - 使用新计算的 s_sat 而非 state 中的旧值
    gate = compute_gate_revenue(
        ticketing=decision.ticketing,
        market_saturation=s_sat,  # 修复: 使用新计算的 s_sat
        fan_satisfaction=state.market.fan_satisfaction,
        wins=wins,
    )
    
    merch = compute_merch_revenue(
        merch=decision.merch,
        market_saturation=s_sat,  # 修复: 使用新计算的 s_sat
        brand_value=state.market.brand_value,
    )
    logger.debug(f"[Revenue] 门票={gate:.2f}M, 商品={merch:.2f}M")
    
    # TV 收入（联盟分成，按月）
    tv_monthly = state.market.tv_revenue / 12
    logger.debug(f"[Revenue] TV月收入={tv_monthly:.2f}M")
    
    # 明星收入 (Eq. 21) - 不受 M_macro * S_sat 调制
    r_star = compute_star_revenue(state.roster)
    logger.debug(f"[Revenue] 明星收入 R_star={r_star:.2f}M")
    
    # Eq. 25: Rev_t = M_macro * S_sat * (TV + Gate + Merc) + R_star
    base_revenue = tv_monthly + gate + merch
    logger.debug(f"[Revenue] 基础收入={base_revenue:.2f}M (TV+Gate+Merc)")
    
    # 扩展收入项 (修复 I5: 默认关闭)
    if include_extensions:
        sponsor = compute_sponsor_revenue(
            merch=decision.merch,
            tv_revenue=state.market.tv_revenue,
            wins=wins,
        )
        venue = compute_venue_revenue(
            venue=decision.venue,
            market_saturation=s_sat,  # 修复: 使用新计算的 s_sat
        )
        logger.debug(f"[Revenue] 扩展收入: 赞助={sponsor:.2f}M, 场馆={venue:.2f}M")
        base_revenue += sponsor + venue
    
    modulated_revenue = m_macro * s_sat * base_revenue
    total_revenue = modulated_revenue + r_star
    
    logger.info(f"[Revenue] 总收入={total_revenue:.2f}M (调制={modulated_revenue:.2f}M + 明星={r_star:.2f}M, M_macro={m_macro:.3f})")
    return total_revenue

# @formula: Eq.26 - Salary Cost
# @var: Cost_{sal,t} (float) - 月度薪资成本
def compute_salary_cost(
    roster: Dict[str, PlayerState],
) -> float:
    """
    薪资成本计算 (Eq. 26)
    
    Salary_t = sum_i (Sal_i) / 12
    
    Args:
        roster: 阵容字典
        
    Returns:
        Salary_t: 月度薪资成本 ($M)
    """
    total_salary = sum(p.salary for p in roster.values())
    monthly_salary = total_salary / 12
    logger.debug(f"[Cost] 薪资成本: 年薪={total_salary:.2f}M → 月度={monthly_salary:.2f}M ({len(roster)}人)")
    return monthly_salary

# @formula: Eq.27 - Operating Cost
# @var: Cost_{ops,t} (float) - 月度运营成本
def compute_operating_cost(
    venue: VenueDecision,
    roster_size: int,
    *,
    base_opex: float = 50.0,  # $M per season
    per_player_cost: float = 0.5,  # $M per player per season
) -> float:
    """
    运营成本计算 (Eq. 27)
    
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
    monthly_opex = (maintenance + player_cost) / 12
    
    logger.debug(f"[Cost] 运营成本: 维护={maintenance:.2f}M + 球员成本={player_cost:.2f}M → 月度={monthly_opex:.2f}M")
    return monthly_opex

# @formula: Eq.26 - Luxury Tax Component
# @var: Cost_{lux,t} (float) - 奢侈税费用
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
    奢侈税计算 (Eq. 26) (NBA CBA Rules)
    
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
        logger.debug(f"[Cost] 奢侈税: 薪资={total_salary:.2f}M ≤ 阈值={luxury_threshold:.2f}M, 无税")
        return 0.0
    
    excess = total_salary - luxury_threshold
    logger.debug(f"[Cost] 奢侈税: 超出={excess:.2f}M (薪资={total_salary:.2f}M - 阈值={luxury_threshold:.2f}M)")
    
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
    
    monthly_tax = tax / 12
    logger.debug(f"[Cost] 奢侈税: 年度={tax:.2f}M → 月度={monthly_tax:.2f}M")
    return monthly_tax  # 月度

# @formula: Eq.26-28 - Total Cost Aggregation
# @var: Cost_t (float) - 总成本
def compute_total_cost(
    state: State,
    decision: Decision,
) -> float:
    """
    总成本计算 (Eq. 29)
    
    Cost_t = Salary_t + OpCost_t + LuxTax_t + Interest_t
    
    Args:
        state: 当前状态
        decision: 当前决策
        
    Returns:
        Cost_t: 总成本 ($M/月)
    """
    salary = compute_salary_cost(state.roster)
    dead_money = sum(item.annual_hit for item in state.finance.dead_money) / 12
    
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
    
    total_cost = salary + dead_money + opex + luxury_tax + interest
    logger.info(f"[Cost] 总成本={total_cost:.2f}M (薪资={salary:.2f}M + 死钱={dead_money:.2f}M + 运营={opex:.2f}M + 奢侈税={luxury_tax:.2f}M + 利息={interest:.2f}M)")
    return total_cost

# @formula: Profit Definition - Revenue Minus Cost
# @var: Profit_t (float) - 月度利润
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
    profit = revenue - cost
    
    logger.info(f"[Profit] 利润={profit:.2f}M (收入={revenue:.2f}M - 成本={cost:.2f}M)")
    if profit < 0:
        logger.warning(f"[Profit] ⚠️ 亏损 {abs(profit):.2f}M")
    return profit

# @formula: Eq.29 - Terminal Value (DCF)
# @var: Val_{long,H} (float) - 终值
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

# @formula: Eq.29 - Terminal Value via NPV
# @var: Val_{long,H} (float) - 阵容终期净现值
def compute_terminal_value_npv(
    roster: Dict[str, PlayerState],
    *,
    discount_rate: float = 0.10,
) -> float:
    """
    终端价值计算 - 球员 NPV 求和 (FR-A04, FR-B05)
    
    LaTeX notation:
      Val_{long,H} = \\sum_{i \\in \\mathcal{I}_H} NPV_i
    
    其中 NPV_i 基于球员剩余合同价值和潜力估算:
      NPV_i = \\sum_{k=1}^{Rem_i} \\frac{Sal_i \\cdot Pot_i / 100}{(1 + r)^k}
    
    符号定义:
      - \\mathcal{I}_H: 终端时刻的阵容集合
      - NPV_i: 球员 i 的净现值
      - Sal_i: 球员年薪
      - Pot_i: 球员潜力值 [0, 150]
      - Rem_i: 剩余合同年限
      - r: 折现率
    
    Args:
        roster: 终端阵容字典
        discount_rate: 年折现率
        
    Returns:
        Val_{long,H}: 终端价值 ($M)
    """
    if not roster:
        return 0.0
    
    total_npv = 0.0
    
    for player in roster.values():
        # 球员年度价值 = 薪资 × (潜力/100) 作为生产力代理
        annual_value = player.salary * (player.potential / 100.0)
        
        # NPV = Σ_{k=1}^{Rem} value / (1+r)^k
        player_npv = 0.0
        for k in range(1, player.remaining_years + 1):
            discount_factor = 1.0 / ((1 + discount_rate) ** k)
            player_npv += annual_value * discount_factor
        
        total_npv += player_npv
    
    return total_npv

# @formula: Eq.29 - Terminal Value via NPV (bounded horizon)
# @var: Val_{long,H} (float) - 有限预测窗口终值
def compute_terminal_value_npv(
    roster: Dict[str, PlayerState],
    *,
    discount_rate: float = 0.10,
    years_ahead: int = 5,
) -> float:
    """
    终端价值计算 - 球员 NPV 求和 (FR-A04, FR-B05, Eq. 29)
    
    LaTeX notation:
      Val_{long,H} = Σ_{i ∈ I_H} NPV(Player_i)
    
    其中球员 NPV 基于：
      - 剩余合同价值
      - 预期产出价值
      - 潜力价值
    
    Args:
        roster: 终端时刻阵容
        discount_rate: 折现率 r
        years_ahead: 预测年数
        
    Returns:
        V_T: 阵容终端价值 ($M)
    """
    if not roster:
        return 0.0
    
    total_npv = 0.0
    
    for player in roster.values():
        # 球员 NPV = 预期产出价值 - 薪资成本的 NPV
        
        # 预期产出价值：基于 PPS 和 potential
        annual_value = player.pps * 0.5 * player.potential  # $M per year equivalent
        
        # 合同年限内的价值
        contract_years = min(player.remaining_years, years_ahead)
        
        # 折现因子求和: Σ 1/(1+r)^t
        discount_factors = [(1 / (1 + discount_rate)) ** t for t in range(1, contract_years + 1)]
        discount_sum = sum(discount_factors) if discount_factors else 0.0
        
        # 产出价值 NPV
        output_npv = annual_value * discount_sum
        
        # 薪资成本 NPV
        salary_npv = player.salary * discount_sum
        
        # 净价值
        player_npv = output_npv - salary_npv
        
        # 只考虑正价值球员（避免负资产拉低终端价值）
        if player_npv > 0:
            total_npv += player_npv
    
    return total_npv
