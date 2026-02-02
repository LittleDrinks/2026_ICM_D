"""
联盟扩军影响分析: Task 3

论文章节: Section 8 (Expansion Analysis)

功能:
- 市场份额影响分析
- 电视转播收入变化
- 球员池稀释效应
- 敏感性分析
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
import numpy as np

from src.core.state import State
from src.core.params import FixedParameters, ConfigurableParameters


@dataclass
class ExpansionImpactResult:
    """
    扩军影响分析结果
    
    Attributes:
        revenue_impact: 收入变化百分比
        market_share_loss: 市场份额损失
        tv_revenue_change: 电视收入变化 ($M)
        player_pool_dilution: 球员池稀释系数
        competitive_balance_shift: 竞争平衡变化
        scenario_comparison: 扩军前后场景对比
    """
    revenue_impact: float = 0.0
    market_share_loss: float = 0.0
    tv_revenue_change: float = 0.0
    player_pool_dilution: float = 0.0
    competitive_balance_shift: float = 0.0
    scenario_comparison: Dict[str, Any] = field(default_factory=dict)
    sensitivity_analysis: Dict[str, List[float]] = field(default_factory=dict)


def analyze_expansion_impact(
    state: State,
    params: FixedParameters,
    config: Optional[ConfigurableParameters] = None,
    *,
    n_expansion_teams: int = 2,
    expansion_markets: Optional[List[str]] = None,
    verbose: bool = False,
) -> ExpansionImpactResult:
    """
    分析联盟扩军对球队的影响 (Task 3)
    
    Args:
        state: 当前球队状态
        params: 固定参数
        config: 可配置参数
        n_expansion_teams: 扩军球队数量 (默认 2)
        expansion_markets: 扩军市场 (如 ['Las Vegas', 'Seattle'])
        verbose: 是否显示详细日志
        
    Returns:
        ExpansionImpactResult: 扩军影响分析结果
    """
    if expansion_markets is None:
        expansion_markets = ['Las Vegas', 'Seattle']
    
    if verbose:
        print(f"[Expansion] 分析 {n_expansion_teams} 支扩军球队的影响...")
        print(f"[Expansion] 扩军市场: {expansion_markets}")
    
    # 当前联盟规模
    current_teams = 30
    new_total_teams = current_teams + n_expansion_teams
    
    # 1. 电视收入变化
    # 假设电视收入按球队数量分成
    current_tv_share = 1.0 / current_teams
    new_tv_share = 1.0 / new_total_teams
    tv_share_change = (new_tv_share - current_tv_share) / current_tv_share
    tv_revenue_change = state.market.tv_revenue * tv_share_change
    
    if verbose:
        print(f"[Expansion] 电视收入份额变化: {tv_share_change * 100:.1f}%")
        print(f"[Expansion] 年度电视收入变化: ${tv_revenue_change:.2f}M")
    
    # 2. 市场份额影响
    # 纽约市场相对稳定，但全国市场会被稀释
    national_market_dilution = n_expansion_teams / new_total_teams
    # 假设纽约本地市场不受影响，全国市场占 30%
    local_market_ratio = 0.70
    national_market_ratio = 0.30
    market_share_loss = national_market_ratio * national_market_dilution
    
    if verbose:
        print(f"[Expansion] 市场份额损失: {market_share_loss * 100:.2f}%")
    
    # 3. 球员池稀释
    # 扩军选秀会从现有球队挖走球员
    # 假设每支扩军队伍从每队挖走 0-2 名轮换球员
    avg_players_lost = 0.5 * n_expansion_teams  # 平均损失球员数
    current_roster_size = len(state.roster)
    player_pool_dilution = avg_players_lost / current_roster_size if current_roster_size > 0 else 0.0
    
    if verbose:
        print(f"[Expansion] 预计球员流失: {avg_players_lost:.1f} 人")
    
    # 4. 竞争平衡变化
    # 扩军初期联盟竞争力可能下降，但长期会恢复
    # 对强队有利（扩军队初期较弱）
    competitive_balance_shift = 0.05  # 预计胜率提升 5%
    
    # 5. 综合收入影响
    gate_impact = -market_share_loss * 0.1  # 门票收入受市场份额影响较小
    merch_impact = -market_share_loss * 0.3  # 商品收入受全国市场影响较大
    broadcast_impact = tv_share_change
    
    revenue_impact = (
        gate_impact * 0.4 +      # 门票占 40%
        merch_impact * 0.2 +     # 商品占 20%
        broadcast_impact * 0.4   # 转播占 40%
    )
    
    if verbose:
        print(f"[Expansion] 综合收入影响: {revenue_impact * 100:.2f}%")
    
    # 6. 敏感性分析
    sensitivity_analysis = {}
    
    # 分析不同扩军规模的影响
    expansion_sizes = [1, 2, 3, 4]
    revenue_impacts = []
    for n in expansion_sizes:
        new_teams = current_teams + n
        tv_change = (1.0/new_teams - 1.0/current_teams) / (1.0/current_teams)
        market_loss = n / new_teams * national_market_ratio
        impact = tv_change * 0.4 - market_loss * 0.2
        revenue_impacts.append(impact)
    sensitivity_analysis['expansion_size'] = revenue_impacts
    
    # 场景对比
    scenario_comparison = {
        'baseline': {
            'teams': current_teams,
            'tv_share': current_tv_share,
            'estimated_revenue': state.market.tv_revenue,
        },
        'expansion': {
            'teams': new_total_teams,
            'tv_share': new_tv_share,
            'estimated_revenue': state.market.tv_revenue + tv_revenue_change,
        },
        'markets': expansion_markets,
    }
    
    return ExpansionImpactResult(
        revenue_impact=revenue_impact,
        market_share_loss=market_share_loss,
        tv_revenue_change=tv_revenue_change,
        player_pool_dilution=player_pool_dilution,
        competitive_balance_shift=competitive_balance_shift,
        scenario_comparison=scenario_comparison,
        sensitivity_analysis=sensitivity_analysis,
    )


def run_expansion_sensitivity(
    state: State,
    params: FixedParameters,
    *,
    expansion_range: range = range(1, 5),
    verbose: bool = False,
) -> Dict[str, List[ExpansionImpactResult]]:
    """
    运行扩军敏感性分析
    
    Args:
        state: 当前状态
        params: 固定参数
        expansion_range: 扩军规模范围
        verbose: 是否显示详细日志
        
    Returns:
        Dict: 不同扩军规模的影响结果
    """
    results = []
    
    for n_teams in expansion_range:
        result = analyze_expansion_impact(
            state=state,
            params=params,
            n_expansion_teams=n_teams,
            verbose=verbose,
        )
        results.append(result)
    
    return {
        'expansion_sizes': list(expansion_range),
        'results': results,
    }
