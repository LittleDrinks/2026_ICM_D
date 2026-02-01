#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS 简洁入口

使用方法:
    python run.py                     # 使用 demo 数据运行
    python run.py --data data/demo    # 指定数据目录
    python run.py --roster data/nyk_roster_2026.csv  # 使用真实阵容
    python run.py --months 6          # 运行 6 个月
"""

import sys
import argparse
from pathlib import Path

# Windows 编码修复
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))


def main():
    parser = argparse.ArgumentParser(description="NYK-ADMS 决策引擎")
    parser.add_argument("--data", "-d", type=str, default="data/demo",
                        help="数据目录路径 (默认: data/demo)")
    parser.add_argument("--roster", "-r", type=str, default=None,
                        help="阵容 CSV 文件路径 (覆盖 data 目录中的 roster.csv)")
    parser.add_argument("--months", "-m", type=int, default=12,
                        help="运行月数 (默认: 12)")
    parser.add_argument("--fast", action="store_true",
                        help="快速模式: 10 场景, 3 个 w 值")
    parser.add_argument("--quiet", "-q", action="store_true",
                        help="安静模式: 减少输出")
    args = parser.parse_args()

    # 导入模块
    from src.data.loaders import load_demo_data, load_roster, create_initial_state
    from src.models.performance import (
        compute_ts_raw, compute_chemistry, compute_injury_dro,
        compute_staff_effect, compute_ts_adj, wins_from_strength, compute_competitiveness
    )
    from src.models.finance import compute_total_revenue, compute_total_cost
    from src.core.types import Decision

    print("=" * 70)
    print("  NYK-ADMS 决策引擎")
    print("=" * 70)

    # 加载数据
    data_path = Path(args.data)
    print(f"\n[1] 加载数据: {data_path}")
    
    if data_path.is_dir():
        data = load_demo_data(str(data_path))
        roster = data.get('roster', {})
        finance = data.get('finance', {})
        coach = data.get('coach', {})
    else:
        print(f"错误: 数据目录不存在: {data_path}")
        return 1

    # 覆盖阵容
    if args.roster:
        roster_path = Path(args.roster)
        if roster_path.exists():
            print(f"    使用阵容文件: {roster_path}")
            roster = load_roster(str(roster_path))
        else:
            print(f"警告: 阵容文件不存在: {roster_path}")

    if not roster:
        print("错误: 阵容为空")
        return 1

    # 创建初始状态
    state = create_initial_state(roster, finance, coach)
    
    # 显示阵容
    print(f"\n[2] 阵容 ({len(roster)} 人)")
    print("-" * 70)
    print(f"{'ID':<6} {'球员':<20} {'位置':<4} {'年龄':<4} {'PPS':<6} {'薪资':<10}")
    print("-" * 70)
    total_sal = 0
    for pid, p in sorted(roster.items(), key=lambda x: x[1].salary, reverse=True):
        print(f"{pid:<6} {p.name:<20} {p.position.name:<4} {p.age:<4} {p.pps:<6.1f} ${p.salary:.2f}M")
        total_sal += p.salary
    print("-" * 70)
    print(f"总薪资: ${total_sal:.2f}M")

    # 绩效计算
    print(f"\n[3] 绩效模型")
    print("-" * 70)

    # 使用 expected_minutes 如果有的话
    expected_minutes = {}
    for pid, p in roster.items():
        if p.expected_minutes is not None:
            expected_minutes[pid] = p.expected_minutes

    ts_raw = compute_ts_raw(roster, expected_minutes if expected_minutes else None)
    chem = compute_chemistry(state.chemistry)
    injury_rates = {pid: 0.05 for pid in roster.keys()}
    injury_dro = compute_injury_dro(roster, injury_rates)
    coach_score = coach.get('score', 1.0) if coach else 1.0
    staff = compute_staff_effect(
        coach_score=coach_score,
        win_rate_recent=state.chemistry.win_rate_recent,
        alpha_s=0.1,
        e_staff=10.0
    )
    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
    
    # 胜场映射参数
    a0, a1 = -55.0, 0.25
    wins = wins_from_strength(ts_adj, a0=a0, a1=a1)
    comp = compute_competitiveness(wins, K=1.0, r=0.15, W_0=41.0)
    
    print(f"    TS_raw (原始实力):     {ts_raw:.2f}")
    print(f"    C_chem (化学反应):     {chem:.4f}")
    print(f"    DRO_inj (伤病系数):    {injury_dro:.4f}")
    print(f"    E_effect (教练效应):   {staff:.4f}")
    print(f"    TS_adj (调整实力):     {ts_adj:.2f}")
    print(f"    预测胜场:              {wins:.1f} / 82")
    print(f"    胜率:                  {wins/82*100:.1f}%")
    status = "✓ 达标" if comp >= 0.48 else "✗ 未达标"
    print(f"    竞争力 S_sat:          {comp:.4f} ({status})")

    # 财务计算
    print(f"\n[4] 财务模型")
    print("-" * 70)
    
    decision = Decision()  # 默认决策
    revenue = compute_total_revenue(state, decision, wins)
    cost = compute_total_cost(state, decision)
    profit = revenue - cost
    
    print(f"    月度收入:     ${revenue:.2f}M")
    print(f"    月度成本:     ${cost:.2f}M")
    print(f"    月度利润:     ${profit:.2f}M")
    print(f"    年化利润:     ${profit * 12:.2f}M")

    # 七属性显示
    has_attrs = any(p.offense is not None for p in roster.values())
    if has_attrs:
        print(f"\n[5] 球员七属性 (Eq.13)")
        print("-" * 70)
        print(f"{'ID':<6} {'球员':<16} {'O':>5} {'I':>5} {'P':>5} {'D':>5} {'R':>5} {'A':>5} {'B':>5}")
        print("-" * 70)
        for pid, p in sorted(roster.items(), key=lambda x: x[1].pps, reverse=True)[:10]:
            O = p.offense if p.offense else 0
            I = p.impact if p.impact else 0
            P = p.playmaking if p.playmaking else 0
            D = p.defense if p.defense else 0
            R = p.rebounding if p.rebounding else 0
            A = p.athleticism if p.athleticism else 0
            B = p.brand if p.brand else 0
            print(f"{pid:<6} {p.name:<16} {O:>5.0f} {I:>5.0f} {P:>5.0f} {D:>5.0f} {R:>5.0f} {A:>5.0f} {B:>5.0f}")
        print("(仅显示 PPS 前 10)")

    print("\n" + "=" * 70)
    print("  完成")
    print("=" * 70)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
