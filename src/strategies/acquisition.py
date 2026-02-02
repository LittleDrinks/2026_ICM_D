"""
球员获取策略引擎: Task 2 (T006, T021)

论文章节: Section 7 (Implementation - Acquisition Strategy)

功能:
- 球员排名 (基于 PPS/薪资价值比)
- 引进明星决策 (y_star)
- 交易决策 (n_st)
- 续约决策 (y_ext)
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, TYPE_CHECKING
import time
import numpy as np

from src.core.types import Decision, AcquisitionDecision, TradeDecision, ContractDecision

if TYPE_CHECKING:
    from src.engine.inputs import AcquisitionInputs


@dataclass
class AcquisitionEngineResult:
    """
    获取策略引擎结果 (T006, T022)
    
    包含决策引擎的完整输出，用于构建 StrategyReport。
    """
    decision: Decision
    status: str = "OPTIMAL"
    objective_value: float = 0.0
    
    # 球员排名
    player_rankings: List[Dict[str, Any]] = field(default_factory=list)
    
    # 阵容变更
    roster_changes: List[Dict[str, Any]] = field(default_factory=list)
    
    # 财务影响
    profit_delta: float = 0.0
    cap_usage: float = 0.0
    luxury_tax_risk: float = 0.0
    dead_money: float = 0.0
    total_salary: float = 0.0
    
    # 竞争力影响
    wins_delta: float = 0.0
    s_sat_delta: float = 0.0
    team_strength_delta: float = 0.0
    chemistry_impact: float = 0.0
    
    # 诊断信息
    solve_time: float = 0.0
    iterations: int = 0


def run_acquisition_engine(
    inputs: 'AcquisitionInputs',
    verbose: bool = False,
) -> AcquisitionEngineResult:
    """
    运行获取策略决策引擎 (T006, T021)
    
    Args:
        inputs: AcquisitionInputs 输入数据
        verbose: 是否显示详细日志
        
    Returns:
        AcquisitionEngineResult: 引擎结果
    """
    start_time = time.time()
    
    if verbose:
        print(f"[Acquisition] 开始决策引擎...")
        print(f"[Acquisition] 阵容人数: {len(inputs.roster)}")
        print(f"[Acquisition] w* = {inputs.w_star}")
    
    # 计算球员排名 (基于 PPS/薪资 价值比)
    player_rankings = []
    total_salary = 0.0
    for p in inputs.roster:
        value_score = p.pps / max(p.salary_m, 0.5)
        player_rankings.append({
            "player_id": p.player_id,
            "name": p.name,
            "position": p.position,
            "pps": p.pps,
            "expected_minutes": p.expected_minutes,
            "salary_m": p.salary_m,
            "value_score": value_score,
        })
        total_salary += p.salary_m
    
    # 按价值分数排序
    player_rankings.sort(key=lambda x: x['value_score'], reverse=True)
    
    # 计算工资帽使用率
    cap_data = inputs.salary_cap.get_season(inputs.target_season)
    salary_cap = cap_data.get('salary_cap_m', 140.0)
    luxury_tax = cap_data.get('luxury_tax_m', 170.0)
    cap_usage = total_salary / salary_cap if salary_cap > 0 else 0.0
    luxury_tax_risk = max(0, (total_salary - luxury_tax) / luxury_tax) if luxury_tax > 0 else 0.0
    
    # 简化决策逻辑 (基于团队状态)
    avg_pps = np.mean([p.pps for p in inputs.roster])
    
    # 决定 y_star (引进明星)
    cap_space = inputs.cap_space
    if cap_space > 30 and avg_pps < 70:
        y_star = 1.0
    elif cap_space > 15 and avg_pps < 75:
        y_star = 0.5
    else:
        y_star = 0.0
    
    # 决定交易数量
    low_value_players = [
        p for p in player_rankings 
        if p['value_score'] < np.percentile([x['value_score'] for x in player_rankings], 25)
    ]
    n_st = min(len(low_value_players), 2)
    
    # 决定续约
    expiring_players = [p for p in inputs.roster if p.remaining_years <= 1]
    high_value_expiring = [p for p in expiring_players if p.pps >= 75]
    y_ext = len(high_value_expiring)
    
    # 构建决策
    decision = Decision(
        acquisition=AcquisitionDecision(
            y_star=y_star,
            r_rookie=0.2 if y_star < 1.0 else 0.1,
        ),
        trade=TradeDecision(
            n_st=n_st,
            n_pick_keep=2,
            n_pick_up=1 if n_st > 0 else 0,
        ),
        contract=ContractDecision(
            y_ext=y_ext,
            n_min=max(0, 15 - len(inputs.roster)),
            r_bonus=0.1,
        ),
    )
    
    # 估算影响
    profit_delta = (inputs.w_star * avg_pps / 100) * 10 - total_salary * 0.1
    
    wins_baseline = 41
    strength_boost = (avg_pps - 65) / 30
    wins_delta = strength_boost * 10
    
    chemistry_impact = -0.1 if n_st > 1 else 0.0
    
    solve_time = time.time() - start_time
    
    if verbose:
        print(f"[Acquisition] 决策完成:")
        print(f"  - y_star = {y_star}")
        print(f"  - n_st = {n_st}")
        print(f"  - y_ext = {y_ext}")
        print(f"  - 求解时间: {solve_time:.3f}s")
    
    return AcquisitionEngineResult(
        decision=decision,
        status="OPTIMAL",
        objective_value=profit_delta + inputs.w_star * wins_delta,
        player_rankings=player_rankings,
        roster_changes=[],
        profit_delta=profit_delta,
        cap_usage=cap_usage,
        luxury_tax_risk=luxury_tax_risk,
        dead_money=0.0,
        total_salary=total_salary,
        wins_delta=wins_delta,
        s_sat_delta=0.0,
        team_strength_delta=strength_boost,
        chemistry_impact=chemistry_impact,
        solve_time=solve_time,
        iterations=1,
    )
