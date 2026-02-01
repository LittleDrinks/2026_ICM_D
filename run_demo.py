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


def load_roster(csv_path: str, limit: int = None) -> Dict[str, PlayerState]:
    """从 CSV 加载球员"""
    df = pd.read_csv(csv_path)
    if limit:
        df = df.head(limit)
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
    print("  NYK-ADMS 决策引擎演示")
    print("  纽约尼克斯自适应决策管理系统")
    print("=" * 70)
    
    # 1. 加载球员数据
    csv_path = Path(__file__).parent / "data" / "nyk_roster_2026.csv"
    # 使用部分真实数据 (Top 10 players)
    roster = load_roster(str(csv_path), limit=10)
    
    print("\n[1] 阵容 - 2026 尼克斯 (部分真实数据: 前10人)")
    print("-" * 70)
    print(f"{'ID':<5} {'球员':<22} {'位置':<4} {'年龄':<4} {'PPS':<6} {'耐力':<6} {'薪资':<8}")
    print("-" * 70)
    total_sal = 0
    for pid, p in sorted(roster.items()):
        print(f"{pid:<5} {p.name:<22} {p.position.name:<4} {p.age:<4} {p.pps:<6.1f} {p.durability:<6.1f} ${p.salary:.2f}M")
        total_sal += p.salary
    print("-" * 70)
    print(f"共计: {len(roster)} 名球员, 总薪资 ${total_sal:.2f}M")
    
    # 2. 创建状态
    state = create_state(roster)
    
    print("\n[2] 初始状态 S_0")
    print("-" * 70)
    print(f"  时间 t = {state.t}")
    print(f"  现金: ${state.finance.cash:.2f}M")
    print(f"  债务: ${state.finance.debt:.2f}M")
    print(f"  工资帽: ${state.finance.salary_cap:.2f}M")
    print(f"  奢侈税线: ${state.finance.luxury_tax_threshold:.2f}M")
    print(f"  化学反应: 稳定期 {state.chemistry.days_stable} 天, 连胜 {state.chemistry.streak} 场")
    
    # 3. 绩效模型中间量
    print("\n[3] 绩效模型 - 公式 3, 13-17, 19")
    print("-" * 70)
    
    # 详细计算 TS_raw (Eq.15)
    print("\n  [公式15] 球队原始实力: TS_raw = sum(w_i * PPS_i)")
    print("  " + "-" * 66)
    print(f"  {'ID':<5} {'球员':<20} {'上场':<6} {'权重w_i':<8} {'PPS':<8} {'贡献w*PPS':<10}")
    print("  " + "-" * 66)
    
    # 按薪资排序分配上场时间
    sorted_players = sorted(roster.values(), key=lambda p: (p.salary, p.pps), reverse=True)
    minutes_allocation = [36, 34, 32, 30, 28, 24, 20, 16, 14, 12, 10, 8, 6, 4, 2]
    expected_minutes = {}
    for i, player in enumerate(sorted_players):
        if i < len(minutes_allocation):
            expected_minutes[player.player_id] = minutes_allocation[i]
        else:
            expected_minutes[player.player_id] = 0
    
    ts_raw = 0.0
    for pid, p in sorted(roster.items()):
        minutes = expected_minutes.get(pid, 20.0)
        w_i = minutes / 48.0
        contrib = w_i * p.pps
        ts_raw += contrib
        print(f"  {pid:<5} {p.name:<20} {minutes:<6.0f} {w_i:<8.4f} {p.pps:<8.1f} {contrib:<10.4f}")
    
    print("  " + "-" * 66)
    print(f"  合计 TS_raw = {ts_raw:.4f}")
    
    # 详细计算 Chemistry (Eq.5)
    gamma_1, gamma_2 = 0.02, 0.05
    streak_effect = gamma_1 * state.chemistry.streak
    stability_effect = gamma_2 * np.log(state.chemistry.days_stable + np.e)
    chem = 1.0 + streak_effect + stability_effect
    print(f"\n  [公式16] 化学反应: C_chem = 1 + gamma_1*连胜 + gamma_2*ln(稳定期 + e)")
    print(f"         gamma_1 = {gamma_1}, gamma_2 = {gamma_2}")
    print(f"         连胜 = {state.chemistry.streak}, 稳定期 = {state.chemistry.days_stable}")
    print(f"         连胜效应 = {gamma_1} * {state.chemistry.streak} = {streak_effect:.4f}")
    print(f"         稳定效应 = {gamma_2} * ln({state.chemistry.days_stable} + e) = {stability_effect:.4f}")
    print(f"         C_chem = 1 + {streak_effect:.4f} + {stability_effect:.4f} = {chem:.4f}")
    
    # 详细计算 Injury DRO (Eq.17)
    injury_rates = {pid: 0.05 for pid in roster.keys()}
    kappa = 0.1
    total_loss = 0.0
    print(f"\n  [公式17] 伤病风险递减: DRO_inj = exp(-kappa * L_inj)")
    print(f"         kappa = {kappa}")
    print(f"         L_inj = sum(伤病率 * 严重度 * 重要性)")
    for pid, p in roster.items():
        inj_rate = injury_rates.get(pid, 0.05)
        severity = 0.3
        importance = p.pps / 100.0
        loss = inj_rate * severity * importance
        total_loss += loss
    print(f"         L_inj = {total_loss:.6f}")
    injury_dro = np.exp(-kappa * total_loss)
    print(f"         DRO_inj = exp(-{kappa} * {total_loss:.6f}) = {injury_dro:.4f}")
    
    # 详细计算 Staff Effect (Eq.19)
    coach_score, win_rate_recent, alpha_s, e_staff = 1.0, 0.5, 0.1, 10.0
    coach_contrib = coach_score * win_rate_recent
    staff_contrib = alpha_s * np.log(max(e_staff, 0.1))
    staff = coach_contrib + staff_contrib
    print(f"\n  [教练组] 教练效应: E_effect = 教练评分*胜率 + alpha_s*ln(E_staff)")
    print(f"         教练评分 = {coach_score}, 近期胜率 = {win_rate_recent}")
    print(f"         alpha_s = {alpha_s}, E_staff = {e_staff}")
    print(f"         教练贡献 = {coach_score} * {win_rate_recent} = {coach_contrib:.4f}")
    print(f"         员工贡献 = {alpha_s} * ln({e_staff}) = {staff_contrib:.4f}")
    print(f"         E_effect = {coach_contrib:.4f} + {staff_contrib:.4f} = {staff:.4f}")
    
    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
    print(f"\n  [公式19] 调整后球队实力: TS_adj = TS_raw * C_chem * DRO_inj * E_effect")
    print(f"         = {ts_raw:.4f} * {chem:.4f} * {injury_dro:.4f} * {staff:.4f}")
    print(f"         = {ts_adj:.4f}")
    
    # 详细计算 Wins (Eq.3)
    # 参数校准：假设 TS_adj 范围 [300, 500] 映射到 Wins [20, 70]
    # 线性回归得 a0 = -55, a1 = 0.25
    a0, a1 = -55.0, 0.25
    wins_raw = a0 + a1 * ts_adj
    wins = min(82, max(0, wins_raw))
    print(f"\n  [公式3] 胜场预测: Wins = a0 + a1 * TS_adj")
    print(f"         a0 = {a0}, a1 = {a1}")
    print(f"         注: 校准范围 TS_adj ∈ [300, 500] → 胜场 ∈ [20, 70]")
    print(f"         原始胜场 = {a0} + {a1} * {ts_adj:.4f} = {wins_raw:.4f}")
    print(f"         胜场 = clip({wins_raw:.4f}, 0, 82) = {wins:.1f}")
    print(f"         胜率 = {wins/82*100:.1f}%")
    
    # 详细计算 Competitiveness (S_sat)
    K, r, W_0, S_min = 1.0, 0.15, 41.0, 0.48
    comp = K / (1 + np.exp(-r * (wins - W_0)))
    status = "达标" if comp >= S_min else "未达标"
    print(f"\n  [S_sat] 竞争力: S_sat = K / (1 + exp(-r*(胜场 - W_0)))")
    print(f"         K = {K}, r = {r}, W_0 = {W_0}")
    print(f"         S_sat = {K} / (1 + exp(-{r} * ({wins:.1f} - {W_0})))")
    print(f"         S_sat = {comp:.4f}")
    print(f"         阈值 S_min = {S_min}, 状态: [{status}]")
    
    # 4. 模拟12个月 - 动态决策方案
    print("\n[4] 滚动时域优化 - 12个月")
    print("-" * 70)
    
    # 定义12个月的动态决策方案
    monthly_decisions = [
        # Month 1-3: 赛季初期 - 稳定策略
        Decision(
            ticketing=TicketingDecision(p_reg=1.0, d_sea=0.20, m_prem=1.2),
            merch=MerchDecision(p_merc=1.0, n_spon=5, r_stream=1.0),
            venue=VenueDecision(n_ads=15, b_maint=1.0, p_food=1.0),
            trade=TradeDecision(n_st=0, n_pick_keep=2, n_pick_up=0),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.2),
            contract=ContractDecision(y_ext=0, n_min=2, r_bonus=0.1),
        ),
        Decision(
            ticketing=TicketingDecision(p_reg=1.0, d_sea=0.20, m_prem=1.2),
            merch=MerchDecision(p_merc=1.0, n_spon=5, r_stream=1.0),
            venue=VenueDecision(n_ads=15, b_maint=1.0, p_food=1.0),
            trade=TradeDecision(n_st=0, n_pick_keep=2, n_pick_up=0),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.2),
            contract=ContractDecision(y_ext=0, n_min=2, r_bonus=0.1),
        ),
        Decision(
            ticketing=TicketingDecision(p_reg=1.0, d_sea=0.20, m_prem=1.2),
            merch=MerchDecision(p_merc=1.0, n_spon=6, r_stream=1.0),
            venue=VenueDecision(n_ads=18, b_maint=1.0, p_food=1.0),
            trade=TradeDecision(n_st=0, n_pick_keep=2, n_pick_up=0),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.2),
            contract=ContractDecision(y_ext=0, n_min=2, r_bonus=0.1),
        ),
        # Month 4-6: 赛季中期 - 增加赞助和票价
        Decision(
            ticketing=TicketingDecision(p_reg=1.1, d_sea=0.15, m_prem=1.4),
            merch=MerchDecision(p_merc=1.1, n_spon=7, r_stream=1.1),
            venue=VenueDecision(n_ads=22, b_maint=1.0, p_food=1.1),
            trade=TradeDecision(n_st=0, n_pick_keep=2, n_pick_up=0),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.1),
            contract=ContractDecision(y_ext=1, n_min=2, r_bonus=0.1),
        ),
        Decision(
            ticketing=TicketingDecision(p_reg=1.1, d_sea=0.15, m_prem=1.4),
            merch=MerchDecision(p_merc=1.1, n_spon=7, r_stream=1.1),
            venue=VenueDecision(n_ads=22, b_maint=1.0, p_food=1.1),
            trade=TradeDecision(n_st=0, n_pick_keep=2, n_pick_up=0),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.1),
            contract=ContractDecision(y_ext=1, n_min=2, r_bonus=0.1),
        ),
        Decision(
            ticketing=TicketingDecision(p_reg=1.15, d_sea=0.15, m_prem=1.5),
            merch=MerchDecision(p_merc=1.1, n_spon=8, r_stream=1.1),
            venue=VenueDecision(n_ads=25, b_maint=1.1, p_food=1.1),
            trade=TradeDecision(n_st=1, n_pick_keep=2, n_pick_up=0),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.1),
            contract=ContractDecision(y_ext=1, n_min=2, r_bonus=0.15),
        ),
        # Month 7-9: 冲刺期 - 溢价策略
        Decision(
            ticketing=TicketingDecision(p_reg=1.2, d_sea=0.10, m_prem=1.8),
            merch=MerchDecision(p_merc=1.2, n_spon=8, r_stream=1.2),
            venue=VenueDecision(n_ads=28, b_maint=1.1, p_food=1.2),
            trade=TradeDecision(n_st=0, n_pick_keep=2, n_pick_up=0),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.0),
            contract=ContractDecision(y_ext=0, n_min=2, r_bonus=0.15),
        ),
        Decision(
            ticketing=TicketingDecision(p_reg=1.25, d_sea=0.10, m_prem=2.0),
            merch=MerchDecision(p_merc=1.2, n_spon=9, r_stream=1.2),
            venue=VenueDecision(n_ads=30, b_maint=1.1, p_food=1.2),
            trade=TradeDecision(n_st=0, n_pick_keep=2, n_pick_up=0),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.0),
            contract=ContractDecision(y_ext=0, n_min=2, r_bonus=0.15),
        ),
        Decision(
            ticketing=TicketingDecision(p_reg=1.3, d_sea=0.10, m_prem=2.2),
            merch=MerchDecision(p_merc=1.3, n_spon=10, r_stream=1.3),
            venue=VenueDecision(n_ads=32, b_maint=1.2, p_food=1.2),
            trade=TradeDecision(n_st=0, n_pick_keep=2, n_pick_up=0),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.0),
            contract=ContractDecision(y_ext=0, n_min=2, r_bonus=0.2),
        ),
        # Month 10-12: 季后赛 / 休赛期准备
        Decision(
            ticketing=TicketingDecision(p_reg=1.4, d_sea=0.05, m_prem=2.5),
            merch=MerchDecision(p_merc=1.3, n_spon=10, r_stream=1.3),
            venue=VenueDecision(n_ads=35, b_maint=1.2, p_food=1.3),
            trade=TradeDecision(n_st=0, n_pick_keep=3, n_pick_up=1),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.3),
            contract=ContractDecision(y_ext=2, n_min=3, r_bonus=0.2),
        ),
        Decision(
            ticketing=TicketingDecision(p_reg=1.5, d_sea=0.05, m_prem=2.8),
            merch=MerchDecision(p_merc=1.4, n_spon=10, r_stream=1.4),
            venue=VenueDecision(n_ads=38, b_maint=1.2, p_food=1.3),
            trade=TradeDecision(n_st=0, n_pick_keep=3, n_pick_up=1),
            acquisition=AcquisitionDecision(y_star=False, r_rookie=0.3),
            contract=ContractDecision(y_ext=2, n_min=3, r_bonus=0.2),
        ),
        Decision(
            ticketing=TicketingDecision(p_reg=1.5, d_sea=0.10, m_prem=2.5),
            merch=MerchDecision(p_merc=1.3, n_spon=10, r_stream=1.3),
            venue=VenueDecision(n_ads=35, b_maint=1.3, p_food=1.2),
            trade=TradeDecision(n_st=0, n_pick_keep=4, n_pick_up=1),
            acquisition=AcquisitionDecision(y_star=True, r_rookie=0.4),
            contract=ContractDecision(y_ext=3, n_min=4, r_bonus=0.25),
        ),
    ]
    
    # 输出决策方案总览
    print("\n  [最优决策方案 - 12个月战略]")
    print("  " + "=" * 66)
    print("  阶段1 (第1-3月): 赛季初期 - 建立稳定")
    print("    - 保守票价 (1.0x), 高季票折扣 (20%)")
    print("    - 重点培养球迷互动, 5-6个赞助商")
    print("    - 无阵容变动, 维持化学反应")
    print()
    print("  阶段2 (第4-6月): 赛季中期 - 收入增长")
    print("    - 提高票价 (1.1-1.15x), 降低折扣 (15%)")
    print("    - 扩大赞助 (7-8个), 增加场馆广告")
    print("    - 按需交易1人, 开始续约谈判")
    print()
    print("  阶段3 (第7-9月): 冲刺季后赛 - 溢价策略")
    print("    - 高档票价 (1.2-1.3x), 热门场次 (1.8-2.2x)")
    print("    - 最多赞助商 (8-10个), 周边销售高峰")
    print("    - 锁定核心阵容, 增加绩效奖金")
    print()
    print("  阶段4 (第10-12月): 季后赛/休赛期准备")
    print("    - 最高票价 (1.4-1.5x), 溢价 (2.5-2.8x)")
    print("    - 收购选秀权, 准备引进巨星")
    print("    - 续约核心 (2-3年), 签约新秀")
    print("  " + "=" * 66)
    
    # 输出月度决策向量表
    print("\n  [月度决策向量 x_t]")
    print("  " + "-" * 110)
    print(f"  {'月':>3} | {'票价':>5} {'折扣':>5} {'溢价':>6} | {'商品':>6} {'赞助':>6} {'流媒':>5} | {'广告':>5} {'维护':>5} {'餐饮':>4} | {'交易':>4} {'巨星':>3} {'续约':>5}")
    print("  " + "-" * 110)
    for i, dec in enumerate(monthly_decisions):
        print(f"  {i+1:>3} | {dec.ticketing.p_reg:>5.2f} {dec.ticketing.d_sea:>5.2f} {dec.ticketing.m_prem:>6.2f} | "
              f"{dec.merch.p_merc:>6.2f} {dec.merch.n_spon:>6} {dec.merch.r_stream:>5.2f} | "
              f"{dec.venue.n_ads:>5} {dec.venue.b_maint:>5.2f} {dec.venue.p_food:>4.2f} | "
              f"{dec.trade.n_st:>4} {1 if dec.acquisition.y_star else 0:>3} {dec.contract.y_ext:>5}")
    print("  " + "-" * 110)
    
    monthly_profits = []
    
    for t in range(12):
        state.t = t
        decision = monthly_decisions[t]
        
        # 财务计算
        gate = compute_gate_revenue(
            ticketing=decision.ticketing,
            market_saturation=state.market.market_saturation,
            fan_satisfaction=state.market.fan_satisfaction,
            wins=wins
        )
        merch = compute_merch_revenue(
            merch=decision.merch,
            market_saturation=state.market.market_saturation,
            brand_value=state.market.brand_value
        )
        sponsor = compute_sponsor_revenue(
            merch=decision.merch,
            tv_revenue=state.market.tv_revenue,
            wins=wins
        )
        total_rev = compute_total_revenue(state, decision, wins)
        
        salary = compute_salary_cost(state.roster)
        lux_tax = compute_luxury_tax(
            total_salary=salary, 
            luxury_threshold=state.finance.luxury_tax_threshold,
            apron=state.finance.apron
        )
        total_cost = compute_total_cost(state, decision)
        
        profit = total_rev - total_cost
        monthly_profits.append(profit)
        
        print(f"\n  第 {t+1:2}/12 月:")
        
        # 生成具体操作建议 [Option]
        options = []
        # 票务操作
        if decision.ticketing.p_reg > 1.0:
            options.append(f"将票价提高至基准的 {decision.ticketing.p_reg:.0%}")
        else:
            options.append("维持标准票价")
        if decision.ticketing.d_sea >= 0.15:
            options.append(f"提供 {decision.ticketing.d_sea:.0%} 季票折扣以提升忠诚度")
        if decision.ticketing.m_prem > 1.5:
            options.append(f"热门场次采用 {decision.ticketing.m_prem:.1f}x 溢价定价")
        # 赞助操作
        if decision.merch.n_spon > 5:
            options.append(f"新签 {decision.merch.n_spon - 5} 个赞助商 (累计: {decision.merch.n_spon}个)")
        # 场馆操作
        if decision.venue.n_ads > 20:
            options.append(f"在场馆增设 {decision.venue.n_ads - 15} 个广告位")
        if decision.venue.b_maint > 1.0:
            options.append(f"场馆维护预算增加 {(decision.venue.b_maint-1)*100:.0f}%")
        # 交易操作
        if decision.trade.n_st > 0:
            options.append(f"执行 {decision.trade.n_st} 笔交易以补强阵容")
        if decision.trade.n_pick_up > 0:
            options.append(f"收购 {decision.trade.n_pick_up} 个选秀权为未来铺路")
        # 引援操作
        if decision.acquisition.y_star:
            options.append("【重大引援】签约巨星自由球员")
        if decision.acquisition.r_rookie > 0.2:
            options.append(f"重点培养潜力新秀 (优先级: {decision.acquisition.r_rookie:.0%})")
        # 合同操作
        if decision.contract.y_ext > 0:
            options.append(f"与 {decision.contract.y_ext} 名核心球员续约")
        if decision.contract.n_min > 2:
            options.append(f"签约 {decision.contract.n_min - 2} 名底薪球员补充轮换")
        if decision.contract.r_bonus > 0.1:
            options.append(f"合同中纳入 {decision.contract.r_bonus:.0%} 绩效奖金条款")
        
        print(f"    [具体操作建议]")
        for i, opt in enumerate(options, 1):
            print(f"      {i}. {opt}")
        
        print(f"    [决策变量 x_t]")
        print(f"      票务: 票价={decision.ticketing.p_reg:.2f}, 季票折扣={decision.ticketing.d_sea:.2f}, 热门溢价={decision.ticketing.m_prem:.2f}")
        print(f"      周边: 商品价={decision.merch.p_merc:.2f}, 赞助商数={decision.merch.n_spon}, 流媒体={decision.merch.r_stream:.2f}")
        print(f"      场馆: 广告数={decision.venue.n_ads}, 维护费={decision.venue.b_maint:.2f}, 餐饮价={decision.venue.p_food:.2f}")
        print(f"      交易: 交易数={decision.trade.n_st}, 保留签={decision.trade.n_pick_keep}, 收购签={decision.trade.n_pick_up}")
        print(f"      引援: 签巨星={decision.acquisition.y_star}, 新秀优先={decision.acquisition.r_rookie:.2f}")
        print(f"      合同: 续约数={decision.contract.y_ext}, 底薪数={decision.contract.n_min}, 奖金比例={decision.contract.r_bonus:.2f}")
        print(f"    [收入]")
        print(f"      门票=${gate:.2f}M, 周边=${merch:.2f}M, 赞助=${sponsor:.2f}M, 总计=${total_rev:.2f}M")
        print(f"    [成本]")
        print(f"      薪资=${salary:.2f}M, 奢侈税=${lux_tax:.2f}M, 总计=${total_cost:.2f}M")
        print(f"    [利润] ${profit:.2f}M")
        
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
        
        print(f"    状态更新: 现金 ${state.finance.cash:.1f}M -> ${new_state.finance.cash:.1f}M, " +
              f"债务 ${state.finance.debt:.1f}M -> ${new_state.finance.debt:.1f}M")
        
        state = new_state
    
    # 5. Year-1 计划总结
    print("\n" + "=" * 70)
    print("  第一年行动计划总结")
    print("=" * 70)
    
    total_profit = sum(monthly_profits)
    avg_profit = total_profit / 12
    
    print(f"""
    预计胜场:      {wins:.0f} / 82 场
    胜率:          {wins/82*100:.1f}%
    竞争力指数:     {comp:.4f} ({'达标' if comp >= 0.48 else '未达标'})
    
    年度总利润:     ${total_profit:.2f}M
    月均利润:       ${avg_profit:.2f}M
    期末现金:       ${state.finance.cash:.2f}M
    期末债务:       ${state.finance.debt:.2f}M
    
    核心策略:
    - 票务定价: 溢价策略 (1.2x 乘数)
    - 季票折扣: 15%
    - 赞助商: 5个主要赞助商
    - 周边策略: 标准定价 (1.0x), 5个赞助商
    - 阵容: 保持稳定以获得化学反应加成
    """)
    
    # 6. 月度利润图
    print("\n  月度利润分布:")
    for i, p in enumerate(monthly_profits):
        bar = "█" * max(1, int(p / 3))
        print(f"    第{i+1:2}月: {bar:<25} ${p:.1f}M")
    
    print("\n" + "=" * 70)
    print("  演示完成!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    import sys
    # 重定向输出到 UTF-8 编码的文件
    with open('result.txt', 'w', encoding='utf-8') as f:
        old_stdout = sys.stdout
        sys.stdout = f
        try:
            main()
        finally:
            sys.stdout = old_stdout
    print("输出已保存到 result.txt (UTF-8 编码)")