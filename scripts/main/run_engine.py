#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS 决策引擎 - 统一入口

论文模型实现的完整入口脚本。
所有需要用户手动配置的参数都集中在本文件的 CONFIG 区域。

使用方法:
    conda activate mcm
    python run_engine.py                    # 运行完整优化
    python run_engine.py --months 12        # 指定运行月数
    python run_engine.py --fast             # 快速模式

作者: NYK-ADMS Team
日期: 2026-02
"""

import sys
import os
import argparse
import numpy as np
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime

# 修复 Windows 编码
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

# 定义项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent

# 使用统一配置工厂
from config_factory import UnifiedConfig, create_full_setup


# =============================================================================
# =========== 【系统实现】: 以下代码通常不需要修改 ==============================
# =============================================================================
    



def print_config_summary(config: UnifiedConfig):
    """打印配置摘要"""
    print("\n" + "=" * 70)
    print("  NYK-ADMS 用户配置参数汇总")
    print("=" * 70)
    
    sections = [
        ("一、规划周期", [
            ("H (规划期限)", f"{config.H} 月 = {config.H//12} 年"),
            ("T0 (竞争力窗口)", f"{config.T0} 月"),
            ("γ (折现因子)", f"{config.gamma}"),
        ]),
        ("二、CVaR 风险参数", [
            ("α (置信水平)", f"{config.alpha}"),
            ("η (风险预算)", f"{config.eta}"),
        ]),
        ("三、竞争力约束", [
            ("S_min (最低竞争力)", f"{config.S_min}"),
        ]),
        ("四、胜场映射 (Eq.3)", [
            ("a0 (截距)", f"{config.a0}"),
            ("a1 (斜率)", f"{config.a1}"),
        ]),
        ("五、化学反应 (Eq.5)", [
            ("γ1 (连胜系数)", f"{config.gamma_1}"),
            ("γ2 (稳定系数)", f"{config.gamma_2}"),
        ]),
        ("六、财务约束", [
            ("C_min (最低现金)", f"${config.C_min}M"),
            ("D_max (最大债务)", f"${config.D_max}M"),
            ("DSCR (偿债覆盖率)", f"{config.psi_DSCR}"),
        ]),
        ("七、薪资帽 (2025-26)", [
            ("工资帽", f"${config.cap_2026}M"),
            ("奢侈税线", f"${config.luxury_threshold}M"),
        ]),
        ("八、初始状态", [
            ("初始现金", f"${config.initial_cash}M"),
            ("初始债务", f"${config.initial_debt}M"),
            ("初始胜率", f"{config.initial_win_rate:.0%}"),
        ]),
        ("九、场景/求解器", [
            ("场景数量", f"{config.n_scenarios}"),
            ("求解器", config.solver_backend),
            ("随机种子", f"{config.random_seed}"),
        ]),
    ]
    
    for title, items in sections:
        print(f"\n  {title}")
        print("  " + "-" * 40)
        for name, value in items:
            print(f"    {name}: {value}")
    
    print("\n" + "=" * 70)


def run_optimization(config: UnifiedConfig, n_months: int = 12, verbose: bool = True):
    """运行主优化 (重构版 - 使用统一工厂)"""
    import time
    from src.utils.optimization_logger import OptimizationLogger
    
    # 一站式创建所有组件
    setup = create_full_setup(
        config=config,
        use_dro=True,
        use_cvar=True,
        verbose=False  # 内部不输出，统一由 logger 控制
    )
    
    engine = setup['engine']
    initial_state = setup['initial_state']
    scenarios = setup['scenarios']
    
    # 创建统一日志器
    log_dir = Path(__file__).parent.parent.parent / "outputs" / "logs"
    logger = OptimizationLogger(
        log_dir=str(log_dir),
        prefix='T1_engine',
        console=False,  # 求解过程不输出到控制台
        file=True,
    )
    
    # 控制台：开始 + 日志位置
    print(f"[开始] 决策引擎优化 ({n_months}个月)")
    if logger.log_path:
        print(f"[日志] {logger.log_path}")
    
    # 使用自定义循环以显示进度
    results = []
    state = initial_state.copy()
    total_start = time.time()
    
    from src.models.performance import (
        compute_ts_raw, compute_chemistry, compute_injury_dro,
        compute_staff_effect, compute_ts_adj, wins_from_strength, compute_competitiveness
    )
    from src.models.finance import compute_total_revenue, compute_total_cost
    
    for t in range(n_months):
        state.t = t
        month_start = time.time()
        
        # 月份分隔符
        logger.month_start(t+1, n_months)
        
        try:
            # ===== [步骤1] 计算约束相关指标 =====
            # 计算当前 S_sat (完整链路)
            ts_raw = compute_ts_raw(state.roster)
            chem = compute_chemistry(state.chemistry)
            injury_rates = {pid: 0.05 for pid in state.roster.keys()}
            injury_dro = compute_injury_dro(state.roster, injury_rates)
            staff = compute_staff_effect(
                coach_score=config.coach_score, 
                win_rate_recent=state.chemistry.win_rate_recent, 
                alpha_s=config.alpha_s, 
                e_staff=10.0
            )
            ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
            wins = wins_from_strength(ts_adj, a0=config.a0, a1=config.a1)
            comp = compute_competitiveness(wins, K=config.K, r=config.r, W_0=config.W0)
            
            # ===== [步骤2] 开始网格搜索求解 =====
            n_w_points = int((config.w_grid_max - config.w_grid_min) / config.w_grid_step) + 1
            logger.grid_search_header(
                w_min=config.w_grid_min,
                w_max=config.w_grid_max,
                step=config.w_grid_step,
                n_points=n_w_points,
                s_min=config.S_min,
            )
            
            # 创建回调函数用于记录每个w值
            def grid_callback(metrics):
                logger.grid_point(metrics['w'], metrics['i'] + 1, metrics['n_total'])
                
                # 目标函数
                logger.objective(
                    w=metrics['w'],
                    e_profit=metrics['result'].expected_profit,
                    cvar=metrics['result'].cvar_profit,
                    worst=metrics['result'].worst_case_profit,
                    objective=metrics['result'].objective_value,
                )
                
                # 绩效模型
                logger.performance(
                    ts_raw=metrics['ts_raw'],
                    c_chem=metrics['c_chem'],
                    streak=state.chemistry.streak,
                    days=state.chemistry.days_stable,
                    wr=state.chemistry.win_rate_recent,
                    dro_inj=metrics['dro_inj'],
                    e_effect=metrics['e_effect'],
                    coach=config.coach_score,
                    ts_adj=metrics['ts_adj'],
                    wins=metrics['wins'],
                    s_sat=metrics['s_sat'],
                )
                
                # 财务模型
                logger.finance(
                    revenue=metrics['revenue'],
                    cost=metrics['cost'],
                    profit=metrics['profit'],
                    e_profit=metrics['result'].expected_profit,
                    cvar=metrics['result'].cvar_profit,
                )
                
                # 约束检查
                logger.constraints(
                    comp=metrics['constraint_comp'],
                    s_sat=metrics['s_sat'],
                    s_min=metrics['s_min'],
                    salary=metrics['constraint_cap'],
                    total_salary=metrics['total_salary'],
                    cap=metrics['hard_cap'],
                    roster=metrics['constraint_roster'],
                    roster_size=metrics['roster_size'],
                    min_roster=metrics['roster_min'],
                    max_roster=metrics['roster_max'],
                    cash=metrics['constraint_cash'],
                    current_cash=metrics['current_cash'],
                    min_cash=metrics['c_min'],
                    debt=metrics['constraint_debt'],
                    current_debt=metrics['current_debt'],
                    max_debt=metrics['d_max'],
                    all_satisfied=metrics['all_constraints_met'],
                )
                
                # 决策变量（含业务解释）
                d = metrics['result'].decision
                logger.decision(
                    p_reg=d.ticketing.p_reg,
                    d_sea=d.ticketing.d_sea,
                    m_prem=d.ticketing.m_prem,
                    p_merc=d.merch.p_merc,
                    n_spon=d.merch.n_spon,
                    r_stream=d.merch.r_stream,
                    n_ads=d.venue.n_ads,
                    b_maint=d.venue.b_maint,
                    y_star=1.0 if d.acquisition.y_star else 0.0,
                    r_rookie=d.acquisition.r_rookie,
                    n_st=d.trade.n_st,
                    y_ext=d.contract.y_ext,
                    n_min=d.contract.n_min,
                )
                
                # 结果状态
                logger.result(is_best=metrics['is_new_best'], is_feasible=metrics['is_feasible'])
            
            # 网格搜索 w
            result = engine.solve(state, w=None, callback=grid_callback)  # 网格搜索
            results.append(result)
            month_time = time.time() - month_start
            
            if not result.is_feasible:
                compact_logger.info(f"月{t+1}: 无可行解")
                continue
            
            d = result.decision
            
            # 输出月度最优决策总结
            logger.best_decision_summary(
                w_star=engine.w_star,
                objective=result.objective_value,
                e_profit=result.expected_profit,
                cvar=result.cvar_profit,
                worst=result.worst_case_profit,
                ts_adj=ts_adj,
                wins=wins,
                s_sat=comp,
                decision={
                    'p_reg': d.ticketing.p_reg,
                    'd_sea': d.ticketing.d_sea,
                    'm_prem': d.ticketing.m_prem,
                    'p_merc': d.merch.p_merc,
                    'n_spon': d.merch.n_spon,
                    'r_stream': d.merch.r_stream,
                    'n_ads': d.venue.n_ads,
                    'b_maint': d.venue.b_maint,
                    'y_star': 1.0 if d.acquisition.y_star else 0.0,
                    'r_rookie': d.acquisition.r_rookie,
                    'n_st': d.trade.n_st,
                    'y_ext': d.contract.y_ext,
                    'n_min': d.contract.n_min,
                }
            )
            

            
# ===== [步骤5] 状态转移 =====
            realized_scenario = np.random.randint(0, scenarios.size)
            
            # 记录状态转移前的状态
            old_cash = state.finance.cash
            old_debt = state.finance.debt
            old_roster = len(state.roster)
            old_salary = state.total_salary
            old_streak = state.chemistry.streak
            old_days = state.chemistry.days_stable
            old_wr = state.chemistry.win_rate_recent
            
            # 执行状态转移
            new_state = engine.step(state, result.decision, realized_scenario)
            
            # 计算变化量
            d_cash = new_state.finance.cash - old_cash
            d_debt = new_state.finance.debt - old_debt
            d_roster = len(new_state.roster) - old_roster
            d_salary = new_state.total_salary - old_salary
            d_streak = new_state.chemistry.streak - old_streak
            d_days = new_state.chemistry.days_stable - old_days
            d_wr = (new_state.chemistry.win_rate_recent - old_wr) * 100
            
            # 输出状态转移
            logger.state_transition(
                old_cash=old_cash,
                new_cash=new_state.finance.cash,
                d_cash=d_cash,
                old_debt=old_debt,
                new_debt=new_state.finance.debt,
                d_debt=d_debt,
                old_roster=old_roster,
                new_roster=len(new_state.roster),
                d_roster=d_roster,
                old_salary=old_salary,
                new_salary=new_state.total_salary,
                d_salary=d_salary,
                old_streak=old_streak,
                new_streak=new_state.chemistry.streak,
                d_streak=d_streak,
                old_days=old_days,
                new_days=new_state.chemistry.days_stable,
                d_days=d_days,
                old_wr=old_wr,
                new_wr=new_state.chemistry.win_rate_recent,
                d_wr=d_wr,
            )
            
            state = new_state
            
        except Exception as e:
            month_time = time.time() - month_start
            logger.error(f"月 {t+1}: {e}, 耗时={month_time:.1f}s")
            import traceback
            traceback.print_exc()
            break
    
    total_time = time.time() - total_start
    logger.info(f"优化完成，总耗时: {total_time:.1f}s")
    
    # 关闭日志器
    logger.close()
    
    # 控制台：完成
    print(f"[完成] 决策引擎优化 ({total_time:.1f}s)")
    
    return results


def run_baseline_comparison(config: UnifiedConfig, n_months: int = 12):
    """运行基线对比"""
    from src.scenarios.generator import generate_scenarios
    from src.baselines.comparison import run_baseline_comparison as _run_comparison
    from src.utils.optimization_logger import OptimizationLogger
    
    # 创建日志器
    log_dir = Path(__file__).parent.parent.parent / "outputs" / "logs"
    logger = OptimizationLogger(
        log_dir=str(log_dir),
        prefix='baseline',
        console=False,
        file=True,
    )
    
    # 控制台：开始
    print("[开始] 基线对比实验")
    if logger.log_path:
        print(f"[日志] {logger.log_path}")
    
    logger.info("NYK-ADMS 基线对比实验")
    
    # 使用统一工厂创建组件
    setup = create_full_setup(config)
    initial_state = setup['initial_state']
    scenarios = setup['scenarios']
    params = setup['params']
    
    # 运行对比
    result = _run_comparison(
        initial_state=initial_state,
        scenario_set=scenarios,
        params=params,
        n_months=n_months,
        verbose=True,
    )
    
    # 控制台：完成
    print("[完成] 基线对比实验")
    logger.close()
    
    return result


def run_demo(config: UnifiedConfig):
    """运行演示模式（不调用优化器，仅展示计算过程）"""
    raise NotImplementedError("不应该使用演示")
    from src.models.performance import (
        compute_ts_raw, compute_chemistry, compute_injury_dro,
        compute_staff_effect, compute_ts_adj, wins_from_strength, compute_competitiveness
    )
    from src.models.finance import compute_total_revenue, compute_total_cost
    from src.core.types import Decision
    from src.utils.optimization_logger import OptimizationLogger
    
    # 创建日志器
    log_dir = Path(__file__).parent.parent.parent / "outputs" / "logs"
    logger = OptimizationLogger(
        log_dir=str(log_dir),
        prefix='demo',
        console=False,
        file=True,
    )
    
    # 控制台：开始
    print("[开始] 演示模式")
    if logger.log_path:
        print(f"[日志] {logger.log_path}")
    
    logger.info("NYK-ADMS 决策引擎 - 演示模式")
    
    # 使用统一工厂创建初始状态
    setup = create_full_setup(config)
    state = setup['initial_state']
    
    print(f"\n[1] 阵容信息")
    print("-" * 70)
    print(f"{'ID':<10} {'球员':<20} {'位置':<5} {'年龄':<5} {'PPS':<8} {'薪资':<10}")
    print("-" * 70)
    total_sal = 0
    for pid, p in sorted(state.roster.items()):
        print(f"{pid:<10} {p.name:<20} {p.position.name:<5} {p.age:<5} {p.pps:<8.1f} ${p.salary:.2f}M")
        total_sal += p.salary
    print("-" * 70)
    print(f"共计: {len(state.roster)} 人, 总薪资: ${total_sal:.2f}M")
    
    print(f"\n[2] 绩效模型计算")
    print("-" * 70)
    
    # TS_raw
    ts_raw = compute_ts_raw(state.roster)
    print(f"    TS_raw (球队原始实力): {ts_raw:.4f}")
    
    # Chemistry
    chem = compute_chemistry(state.chemistry)
    print(f"    C_chem (化学反应): {chem:.4f}")
    
    # Injury DRO
    injury_rates = {pid: 0.05 for pid in state.roster.keys()}
    injury_dro = compute_injury_dro(state.roster, injury_rates)
    print(f"    DRO_inj (伤病风险): {injury_dro:.4f}")
    
    # Staff effect
    staff = compute_staff_effect(
        coach_score=config.coach_score, 
        win_rate_recent=state.chemistry.win_rate_recent, 
        alpha_s=config.alpha_s, 
        e_staff=10.0
    )
    print(f"    E_effect (教练效应): {staff:.4f}")
    
    # TS_adj
    ts_adj = compute_ts_adj(ts_raw, chem, injury_dro, staff)
    print(f"    TS_adj (调整后实力): {ts_adj:.4f}")
    
    # Wins
    wins = wins_from_strength(ts_adj, a0=config.a0, a1=config.a1)
    print(f"    预测胜场: {wins:.1f} / 82")
    print(f"    预测胜率: {wins/82*100:.1f}%")
    
    # Competitiveness
    comp = compute_competitiveness(wins, K=config.K, r=config.r, W_0=config.W0)
    status = "达标" if comp >= config.S_min else "未达标"
    print(f"    竞争力 S_sat: {comp:.4f} ({status}, 阈值 {config.S_min})")
    
    print(f"\n[3] 财务模型计算")
    print("-" * 70)
    
    # 使用默认决策
    decision = Decision()
    revenue = compute_total_revenue(state, decision, wins)
    cost = compute_total_cost(state, decision)
    profit = revenue - cost
    
    print(f"    总收入: ${revenue:.2f}M")
    print(f"    总成本: ${cost:.2f}M")
    print(f"    月度利润: ${profit:.2f}M")
    
    print(f"\n[4] 决策变量范围 (Decision Space)")
    print("-" * 70)
    print(f"    {'类别':<12} {'变量':<25} {'范围':<20} {'默认值':<10}")
    print(f"    {'-'*12} {'-'*25} {'-'*20} {'-'*10}")
    # 票务
    print(f"    {'票务':<12} {'p_reg (票价乘数)':<25} {'[0.5, 2.0]':<20} {decision.ticketing.p_reg:<10.2f}")
    print(f"    {'':<12} {'d_sea (季票折扣率)':<25} {'[0.0, 0.5]':<20} {decision.ticketing.d_sea:<10.2f}")
    print(f"    {'':<12} {'m_prem (溢价场次乘数)':<25} {'[1.0, 3.0]':<20} {decision.ticketing.m_prem:<10.2f}")
    # 商品
    print(f"    {'商品':<12} {'p_merc (商品价格乘数)':<25} {'[0.5, 2.0]':<20} {decision.merch.p_merc:<10.2f}")
    print(f"    {'':<12} {'n_spon (赞助商数量)':<25} {'[0, 20]':<20} {decision.merch.n_spon:<10}")
    print(f"    {'':<12} {'r_stream (流媒体费率)':<25} {'[0.5, 2.0]':<20} {decision.merch.r_stream:<10.2f}")
    # 场馆
    print(f"    {'场馆':<12} {'n_ads (广告位数量)':<25} {'[0, 100]':<20} {decision.venue.n_ads:<10}")
    print(f"    {'':<12} {'b_maint (维护预算乘数)':<25} {'[0.5, 2.0]':<20} {decision.venue.b_maint:<10.2f}")
    print(f"    {'':<12} {'p_food (餐饮价格乘数)':<25} {'[0.5, 2.0]':<20} {decision.venue.p_food:<10.2f}")
    # 引援
    print(f"    {'引援':<12} {'y_star (引进明星球员)':<25} {'[0, 1]':<20} {'否' if not decision.acquisition.y_star else '是':<10}")
    print(f"    {'':<12} {'r_rookie (新秀引援比例)':<25} {'[0.0, 1.0]':<20} {decision.acquisition.r_rookie:<10.2f}")
    # 交易
    print(f"    {'交易':<12} {'n_st (短期交易数量)':<25} {'[0, 5]':<20} {decision.trade.n_st:<10}")
    print(f"    {'':<12} {'n_pick_keep (保留选秀权)':<25} {'[0, 7]':<20} {decision.trade.n_pick_keep:<10}")
    print(f"    {'':<12} {'n_pick_up (获取选秀权)':<25} {'[0, 3]':<20} {decision.trade.n_pick_up:<10}")
    # 合同
    print(f"    {'合同':<12} {'y_ext (续约年数)':<25} {'[0, 5]':<20} {decision.contract.y_ext:<10}")
    print(f"    {'':<12} {'n_min (底薪合同数)':<25} {'[0, 10]':<20} {decision.contract.n_min:<10}")
    print(f"    {'':<12} {'r_bonus (奖金比例)':<25} {'[0.0, 0.3]':<20} {decision.contract.r_bonus:<10.2f}")
    
    print(f"\n[5] 优化目标函数")
    print("-" * 70)
    print(f"    目标: max J(x) = w * E[Profit] + (1-w) * CVaR_α[Profit]")
    print(f"    ")
    print(f"    其中:")
    print(f"      w ∈ [0, 1]     风险偏好权重 (w=1 风险中性, w=0 风险厌恶)")
    print(f"      α = {config.alpha}        CVaR 置信水平")
    print(f"      η = {config.eta}        风险预算约束")
    print(f"    ")
    print(f"    约束条件:")
    print(f"      - 竞争力约束: S_sat ≥ {config.S_min}")
    print(f"      - 现金约束: Cash_t ≥ ${config.C_min}M")
    print(f"      - 债务约束: Debt_t ≤ ${config.D_max}M")
    print(f"      - 偿债覆盖率: DSCR ≥ {config.psi_DSCR}")
    print(f"      - 工资帽: 软帽 ${config.cap_2026}M, 奢侈税 ${config.luxury_threshold}M")
    
    # 同时记录到日志
    logger.info("演示模式完成 - 详细输出已显示在控制台")
    logger.close()
    
    # 控制台：完成
    print("[完成] 演示模式")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="NYK-ADMS 决策引擎 - 统一入口"
    )
    parser.add_argument(
        "--months", "-m",
        type=int,
        default=12,
        help="运行月数 (默认: 12)"
    )
    parser.add_argument(
        "--scenarios", "-s",
        type=int,
        default=None,
        help="覆盖场景数量 (默认: 100)"
    )
    parser.add_argument(
        "--step",
        type=float,
        default=None,
        help="w网格枚举步长 (默认: 0.1)。0.1表示w=0,0.1,0.2,...,1.0"
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="快速模式: 3个w值(0,0.5,1), 10个场景, 最多2个月, <1分钟完成"
    )
    
    args = parser.parse_args()
    
    # 加载统一配置
    config = UnifiedConfig.from_csv(PROJECT_ROOT / 'data' / 'params.csv')
    
    # 快速模式：3个w值（0, 0.5, 1），10个场景，保证1分钟内完成
    if args.fast:
        config.w_grid_step = 0.5  # 只有 3 个点: 0, 0.5, 1
        config.n_scenarios = 10  # 大幅减少场景数
        config.bundle_max_iter = 10  # 最少迭代
        args.months = min(args.months, 2)  # 最多2个月
    
    # 覆盖场景数量
    if args.scenarios:
        config.n_scenarios = args.scenarios
    
    # 覆盖w网格步长
    if args.step is not None:
        config.w_grid_step = args.step
    
    try:
        results = run_optimization(config, n_months=args.months, verbose=True)
        
        # 生成图表
        from src.utils.plot_results import generate_plots_for_results, generate_markdown_report
        output_dir = Path(__file__).parent.parent.parent / "outputs" / "plots" / "question_1"
        plots = generate_plots_for_results(results, output_dir, "T1 (Base Optimization)")
        
        # 生成 T1 报告
        all_plots = {'Q1': plots} # 保持键为 Q1 以兼容 plot_results.py 的逻辑，或者我去修改 plot_results.py
        report_path = Path(__file__).parent.parent.parent / "outputs" / "reports" / "T1_optimization_report.md"
        generate_markdown_report(all_plots, str(report_path))
        print(f"[报告] {report_path}")
        
    except Exception as e:
        print(f"[错误] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
