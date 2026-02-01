"""
占位符函数: 论文未明确参数化的函数 (FR-E01, FR-E02)

论文章节: Various

这些函数在论文中未给出具体形式，采用标准化实现。
所有函数都标记为"可修改"，参数可配置。

使用方式:
```python
from src.models.functions import register_function, get_function

# 注册自定义函数
def custom_gate(x_tick, s_sat, **kwargs):
    return x_tick.p_reg * s_sat * 100

register_function("f_gate", custom_gate)

# 获取并使用函数
f = get_function("f_gate")
revenue = f(ticketing_decision, saturation)
```
"""

from typing import Optional, Callable, Dict, Any
import numpy as np

from src.core.types import TicketingDecision, MerchDecision, VenueDecision


# =============================================================================
# 函数注册表 (FR-E01, FR-E02)
# =============================================================================

_FUNCTION_REGISTRY: Dict[str, Callable] = {}


def register_function(name: str, func: Callable) -> None:
    """
    注册自定义函数 (FR-E02)
    
    Args:
        name: 函数名称 (如 "f_gate", "f_merc", "f_perf")
        func: 函数实现
    """
    if not callable(func):
        raise TypeError(f"Expected callable, got {type(func)}")
    _FUNCTION_REGISTRY[name] = func


def get_function(name: str) -> Callable:
    """
    获取已注册函数 (FR-E02)
    
    若函数未注册，返回默认实现。
    
    Args:
        name: 函数名称
        
    Returns:
        Callable: 函数实现
    """
    if name in _FUNCTION_REGISTRY:
        return _FUNCTION_REGISTRY[name]
    
    # 返回默认实现
    defaults = {
        "f_gate": f_gate,
        "f_merc": f_merc,
        "f_perf": f_perf,
        "f_venue": f_venue,
        "g_injury": g_injury,
        "f_demand": f_demand,
        "f_saturation": f_saturation,
        "f_fan_satisfaction": f_fan_satisfaction,
    }
    
    if name in defaults:
        return defaults[name]
    
    raise KeyError(f"Unknown function: {name}. Available: {list(defaults.keys())}")


def reset_functions() -> None:
    """重置所有注册函数到默认值"""
    _FUNCTION_REGISTRY.clear()


def list_functions() -> Dict[str, str]:
    """列出所有可用函数及其状态"""
    defaults = ["f_gate", "f_merc", "f_perf", "f_venue", "g_injury"]
    result = {}
    
    for name in defaults:
        if name in _FUNCTION_REGISTRY:
            result[name] = "custom"
        else:
            result[name] = "default"
    
    return result


# =============================================================================
# 默认函数实现
# =============================================================================


def f_perf(
    ts_adj: float,
    *,
    k: float = 0.1,
    x0: float = 50.0,
) -> float:
    """
    绩效映射函数 (Eq. 7 的一部分)
    
    # 可修改：占位符实现
    # 默认使用 logistic 函数，参数可配置
    # 论文未给出具体形式，此处采用标准 S 型曲线
    
    f_perf(TS_adj) = 1 / (1 + exp(-k * (TS_adj - x0)))
    
    Args:
        ts_adj: 调整后团队强度 TS_adj,t
        k: logistic 斜率参数
        x0: logistic 中点参数
    
    Returns:
        Perf_t: 绩效值 [0, 1]
    """
    return 1.0 / (1.0 + np.exp(-k * (ts_adj - x0)))


def f_gate(
    x_tick: TicketingDecision,
    s_sat: float,
    *,
    base_revenue: float = 100.0,
) -> float:
    """
    门票收入函数 (对应 Gate_t)
    
    # 可修改：占位符实现
    # 默认使用线性乘数模型
    
    f_gate(x_tick, s_sat) = base * s_sat * price_effect
    
    Args:
        x_tick: 票务决策变量
        s_sat: 饱和度 [0, 1]
        base_revenue: 基准门票收入 ($M)
    
    Returns:
        Gate_t: 门票收入 ($M)
    """
    price_effect = x_tick.effective_price_index
    
    # 考虑价格弹性：高票价降低需求
    demand_curve = 1.2 - 0.2 * x_tick.p_reg
    
    return base_revenue * s_sat * price_effect * demand_curve


def f_merc(
    x_merc: MerchDecision,
    s_sat: float,
    *,
    base_revenue: float = 50.0,
) -> float:
    """
    商品收入函数 (对应 Merc_t)
    
    # 可修改：占位符实现
    # 默认使用线性乘数模型，赞助商数量有加成
    
    f_merc(x_merc, s_sat) = base * s_sat * p_merc * (1 + 0.1 * n_spon)
    
    Args:
        x_merc: 商品决策变量
        s_sat: 饱和度 [0, 1]
        base_revenue: 基准商品收入 ($M)
    
    Returns:
        Merc_t: 商品收入 ($M)
    """
    sponsor_bonus = 1 + 0.1 * x_merc.n_spon
    return base_revenue * s_sat * x_merc.p_merc * sponsor_bonus


def f_venue(
    x_ven: VenueDecision,
    s_sat: float,
    *,
    ad_revenue_per_slot: float = 0.2,
    food_base: float = 20.0,
) -> float:
    """
    场馆收入函数 (对应 Venue_t)
    
    # 可修改：占位符实现
    # 广告收入 + 餐饮收入
    
    f_venue(x_ven, s_sat) = n_ads * ad_rev + food_base * p_food * s_sat
    
    Args:
        x_ven: 场馆决策变量
        s_sat: 饱和度 [0, 1]
        ad_revenue_per_slot: 每广告位收入 ($M)
        food_base: 基准餐饮收入 ($M)
    
    Returns:
        Venue_t: 场馆收入 ($M)
    """
    ad_revenue = x_ven.n_ads * ad_revenue_per_slot * s_sat
    food_revenue = food_base * x_ven.p_food * s_sat
    
    return ad_revenue + food_revenue


def g_injury(
    loss: float,
    *,
    kappa: float = 0.1,
) -> float:
    """
    伤病损失映射函数 (Eq. 6)
    
    论文公式: g(L_inj) = exp(-κ * L_inj)
    
    这是论文指定的指数衰减形式，κ (kappa) 是 Table 1 输入参数之一。
    
    Args:
        loss: 伤病损失 L_inj,t [0, +inf)
        kappa: 衰减参数 (越大，伤病影响越严重)，是 Table 1 输入
    
    Returns:
        g(L): 伤病乘数 (0, 1]，1 表示无伤病影响
    """
    return float(np.exp(-kappa * loss))


def f_demand(
    price: float,
    base_demand: float = 1.0,
    *,
    elasticity: float = -1.2,
    price_baseline: float = 1.0,
) -> float:
    """
    价格-需求函数
    
    # 可修改：占位符实现
    # 默认使用等弹性需求函数
    
    f_demand(p) = base * (p / p0)^elasticity
    
    Args:
        price: 价格乘数
        base_demand: 基准需求
        elasticity: 价格弹性（负值表示价格上涨需求下降）
        price_baseline: 基准价格
    
    Returns:
        demand: 需求量
    """
    if price <= 0:
        return 0.0
    return base_demand * (price / price_baseline) ** elasticity


def f_saturation(
    current_sat: float,
    marketing_spend: float,
    wins: float,
    *,
    alpha: float = 0.1,
    beta: float = 0.01,
    decay: float = 0.05,
) -> float:
    """
    饱和度更新函数
    
    # 可修改：占位符实现
    # 饱和度受营销支出和胜场影响
    
    s_{t+1} = s_t + alpha * marketing - decay * s_t + beta * wins / 82
    
    Args:
        current_sat: 当前饱和度
        marketing_spend: 营销支出 ($M)
        wins: 胜场数
        alpha: 营销效应系数
        beta: 胜场效应系数
        decay: 自然衰减率
    
    Returns:
        s_{t+1}: 更新后饱和度 [0, 1]
    """
    delta = alpha * marketing_spend - decay * current_sat + beta * wins / 82
    new_sat = current_sat + delta
    return float(np.clip(new_sat, 0.0, 1.0))


def f_fan_satisfaction(
    wins: float,
    ticket_price: float,
    team_star_power: float,
    *,
    win_weight: float = 0.5,
    price_weight: float = -0.2,
    star_weight: float = 0.3,
) -> float:
    """
    球迷满意度函数
    
    # 可修改：占位符实现
    # 满意度受胜场、票价和明星效应影响
    
    sat = win_weight * wins/82 + price_weight * (price - 1) + star_weight * star_power
    
    Args:
        wins: 胜场数
        ticket_price: 票价乘数
        team_star_power: 明星效应 [0, 1]
        win_weight: 胜场权重
        price_weight: 票价权重（负值）
        star_weight: 明星权重
    
    Returns:
        satisfaction: 满意度 [0, 1]
    """
    satisfaction = (
        win_weight * wins / 82 +
        price_weight * (ticket_price - 1) +
        star_weight * team_star_power +
        0.5  # 基础满意度
    )
    return float(np.clip(satisfaction, 0.0, 1.0))
