#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS 演示脚本 - 使用真实数据测试决策引擎
"""

import sys
import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List

# 修复 Windows 编码
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, str(Path(__file__).parent))

from src.core.types import Position, Decision, TicketingDecision, MerchDecision, VenueDecision, TradeDecision, AcquisitionDecision, ContractDecision
from src.core.state import State, PlayerState, FinancialState, ChemistryState
from src.scenarios.generator import generate_scenarios
from src.models.performance import compute_ts_raw, compute_chemistry, compute_injury_dro, compute_staff_effect, compute_ts_adj, wins_from_strength, compute_competitiveness
from src.models.finance import compute_gate_revenue, compute_merch_revenue, compute_sponsor_revenue, compute_total_revenue, compute_salary_cost, compute_luxury_tax, compute_total_cost, compute_profit
from src.models.dynamics import step_state


def load_roster(csv_path: str) -> Dict[str, PlayerState]:
    """从 CSV 加载球员"""
    df = pd.read_csv(csv_path)
    roster = {}
    pos_map = {'PG': Position.PG, 'SG': Position.SG, 'SF': Position.SF, 'PF': Position.PF, 'C': Position.C}
    
    for _, row in df.iterrows():
        age = int(row['age'])
        # 根据年龄估算潜力
        if age <= 23: potential = 1.3
        elif age <= 26: potential = 1.1
        elif age <= 29: potential = 0.9
        else: potential = 0.7
        
        player = PlayerState(
            player_id=row['player_id'],
            name=row['name'],
            position=pos_map[row['position']],
            age=age,
            experience=max(1, age - 19),
            pps=float(row['pps']),
            potential=potential,
            durability=float(row['durability']),
            salary=float(row['salary_m']),
            remaining_years=3,
        )
        roster[player.player_id] = player
    return roster


def create_state(roster: Dict[str, PlayerState]) -> State:
    """创建初始状态"""
    return State(
        t=0,
        roster=roster,
        finance=FinancialState(cash=50.0, debt=100.0, salary_cap=140.0, luxury_tax_threshold=170.0),
        chemistry=ChemistryState(days_stable=90, streak=3, win_rate_recent=0.6),
    )


def main():
    print("\n" + "=" * 70)
    print("  NYK-ADMS Decision Engine Demo")
    print("  New York Knicks Adaptive Decision Management System")
    print("=" * 70)
    
    # 1. 加载球员数据
    csv_path = Path(__file__).parent / "data" / "nyk_roster_2026.csv"
    roster = load_roster(str(csv_path))
    
    print("\n[1] ROSTER - 2026 Knicks 阵容")
    print("-" * 70)
    print(f"{'ID':<5} {'Name':<22} {'Pos':<4} {'Age':<4} {'PPS':<6} {'Dur':<6} {'Salary':<8}")
    print("-" * 70)
    total_sal = 0
    for pid, p in sorted(roster.items()):
        print(f"{pid:<5} {p.name:<22} {p.position.name:<4} {p.age:<4} {p.pps:<6.1f} {p.durability:<6.1f} ${p.salary:.2f}M")
        total_sal += p.salary
    print("-" * 70)
    print(f"Total: {len(roster)} players, ${total_sal:.2f}M salary")
    
    # 2. 创建状态
    state = create_state(roster)
    
    print("\n[2] INITIAL STATE S_0")
    print("-" * 70)
    print(f"  Time t = {state.t}")
    print(f"  Cash: ${state.finance.cash:.2f}M")
    print(f"  Debt: ${state.finance.debt:.2f}M")
    print(f"  Salary Cap: ${state.finance.salary_cap:.2f}M")
    print(f"  Luxury Tax Line: ${state.finance.luxury_tax_threshold:.2f}M")
    print(f"  Chemistry: {state.chemistry.days_stable} days stable, {state.chemistry.streak} streak")
    
    # 3. 绩效模型中间量
    print("\n[3] PERFORMANCE MODEL - Equations 1-7")
    print("-" * 70)
    
    ts_raw = compute_ts_raw(roster)
    print(f"  [Eq.4] TS_raw = sum(w_i * PPS_i) = {ts_raw:.4f}")
    
    chem = compute_chemistry(state.chemistry)
    print(f"  [Eq.5] Chem = f(streak={state.chemistry.streak}, days={state.chemistry.days_stable}) = {chem:.4f}")
    
    injury_rates = {pid: 0.05 for pid in roster.keys()}
    injury_dro = compute_injury_dro(roster, injury_rates)
    print(f"  [Eq.6] Inj_DRO = g(injury_rates) = {injury_dro:.4f}")
    
    staff = compute_staff_effect()
    print(f"  [Staff] Staff effect = {staff:.4f}")
    
    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
    print(f"  [Eq.7] TS_adj = TS_raw * Chem * Inj * Staff")
    print(f"         = {ts_raw:.4f} * {chem:.4f} * {injury_dro:.4f} * {staff:.4f}")
    print(f"         = {ts_adj:.4f}")
    
    wins = wins_from_strength(ts_adj)
    print(f"  [Eq.1] Wins = a0 + a1 * TS_adj = {wins:.1f} / 82 games ({wins/82*100:.1f}%)")
    
    comp = compute_competitiveness(roster, state.chemistry)
    status = "PASS" if comp >= 0.48 else "FAIL"
    print(f"  [S_sat] Competitiveness = {comp:.4f} (threshold 0.48) [{status}]")
    
    # 4. 模拟12个月
    print("\n[4] ROLLING HORIZON OPTIMIZATION - 12 Months")
    print("-" * 70)
    
    decision = Decision(
        ticketing=TicketingDecision(p_reg=1.2, d_sea=0.15, m_prem=1.5),
        merch=MerchDecision(i_merch=5.0, n_spon=5),
        venue=VenueDecision(u_ven=2.0, r_ren=0.0),
        trade=TradeDecision(n_st=0, n_bt=0),
        acquisition=AcquisitionDecision(y_star=False, y_vet=True, y_rook=True),
        contract=ContractDecision(y_ext=0, y_rel=0),
    )
    
    monthly_profits = []
    
    for t in range(12):
        state.t = t
        
        # 财务计算
        gate = compute_gate_revenue(wins=wins, ticket_price_mult=decision.ticketing.p_reg, season_discount=decision.ticketing.d_sea)
        merch = compute_merch_revenue(brand_value=0.7, merch_investment=decision.merch.i_merch)
        sponsor = compute_sponsor_revenue(n_sponsors=decision.merch.n_spon, avg_deal=2.0)
        total_rev = compute_total_revenue(state, decision, wins)
        
        salary = compute_salary_cost(state.roster)
        lux_tax = compute_luxury_tax(total_salary=salary, luxury_threshold=state.finance.luxury_tax_threshold)
        total_cost = compute_total_cost(state, decision)
        
        profit = compute_profit(total_rev, total_cost)
        monthly_profits.append(profit)
        
        print(f"\n  Month {t+1:2}/12:")
        print(f"    Decision: Price={decision.ticketing.p_reg:.2f}x, Sponsors={decision.merch.n_spon}")
        print(f"    Revenue: Gate=${gate:.1f}M, Merch=${merch:.1f}M, Sponsor=${sponsor:.1f}M, Total=${total_rev:.1f}M")
        print(f"    Cost: Salary=${salary:.1f}M, LuxTax=${lux_tax:.1f}M, Total=${total_cost:.1f}M")
        print(f"    Profit: ${profit:.2f}M")
        
        # 状态更新
        monthly_wins = int(wins / 12)
        monthly_losses = int(82/12 - monthly_wins)
        
        new_state = step_state(
            state=state,
            decision=decision,
            revenue=total_rev,
            cost=total_cost,
            games_won=monthly_wins,
            games_lost=monthly_losses,
            roster_changed=False,
            scenario_injuries={},
            delta_t_months=1,
            interest_rate=0.06,
        )
        
        print(f"    State: Cash ${state.finance.cash:.1f}M -> ${new_state.finance.cash:.1f}M, " +
              f"Debt ${state.finance.debt:.1f}M -> ${new_state.finance.debt:.1f}M")
        
        state = new_state
    
    # 5. Year-1 计划总结
    print("\n" + "=" * 70)
    print("  YEAR-1 ACTION PLAN SUMMARY")
    print("=" * 70)
    
    total_profit = sum(monthly_profits)
    avg_profit = total_profit / 12
    
    print(f"""
    Projected Wins:      {wins:.0f} / 82 games
    Win Rate:            {wins/82*100:.1f}%
    Competitiveness:     {comp:.4f} ({'PASS' if comp >= 0.48 else 'FAIL'})
    
    Total Annual Profit: ${total_profit:.2f}M
    Monthly Avg Profit:  ${avg_profit:.2f}M
    Final Cash:          ${state.finance.cash:.2f}M
    Final Debt:          ${state.finance.debt:.2f}M
    
    STRATEGY:
    - Ticket Pricing: Premium (1.2x multiplier)
    - Season Discount: 15%
    - Sponsors: 5 major sponsors
    - Merch Investment: $5M/month
    - Roster: Maintain stability for chemistry bonus
    """)
    
    # 6. 月度利润图
    print("\n  MONTHLY PROFIT DISTRIBUTION:")
    for i, p in enumerate(monthly_profits):
        bar = "#" * max(1, int(p / 3))
        print(f"    M{i+1:2}: {bar:<25} ${p:.1f}M")
    
    print("\n" + "=" * 70)
    print("  Demo Complete!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()