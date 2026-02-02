#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS Problem 2: 球员获取策略优化

用法:
    conda activate mcm
    python run_acquisition.py --fast   # 快速模式 (推荐测试)
    python run_acquisition.py          # 完整模式

问题描述:
    基于 run_engine 的决策引擎，专注于球员获取策略优化。
    与 Problem 1 使用相同的优化框架，但重点关注：
    - y_star (是否引进明星球员)
    - r_rookie (新秀投入比例)
    - n_st (短期交易数量)
    - y_ext (续约年数)
"""

import sys
import argparse
import time
import numpy as np
from pathlib import Path
from dataclasses import dataclass
from typing import Dict, Any

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

# 定义项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent

from config_factory import UnifiedConfig, create_full_setup
from src.utils.optimization_logger import OptimizationLogger
from src.models.performance import (
    compute_ts_raw, compute_chemistry, compute_injury_dro,
    compute_staff_effect, compute_ts_adj, wins_from_strength, compute_competitiveness
)


def run_acquisition_optimization(config: UnifiedConfig, n_months: int = 12, verbose: bool = True):
    """
    运行 Problem 2 优化 (重构版 - 使用统一工厂，含完整求解过程日志)
    """
    # 球员引援策略的特定调整
    config.gamma_2 = 0.08  # 提高稳定期系数，注重阵容稳定性
    config.beta_star = 6.0  # 明星效应略高
    
    # 使用统一工厂创建所有组件
    setup = create_full_setup(
        config=config,
        use_dro=True,
        use_cvar=True,
        verbose=False
    )
    
    engine = setup['engine']
    initial_state = setup['initial_state']
    scenarios = setup['scenarios']
    
    # 创建日志器
    logger = OptimizationLogger(
        log_dir=str(PROJECT_ROOT / 'outputs' / 'logs'),
        prefix='T2_acquisition',
        console=False,
        file=True,
    )
    
    # 控制台: 开始 + 日志位置
    print(f"[开始] 引援策略优化 ({n_months}个月)")
    if logger.log_path:
        print(f"[日志] {logger.log_path}")
    
    # 运行滚动优化
    results = []
    state = initial_state.copy()
    total_start = time.time()
    
    for t in range(n_months):
        state.t = t
        month_start = time.time()
        
        # 月份分隔
        logger.month_start(t + 1, n_months)
        
        try:
            # ===== [步骤1] 计算约束相关指标 =====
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
            
            # ===== [步骤2] 网格搜索配置 =====
            n_w_points = int((config.w_grid_max - config.w_grid_min) / config.w_grid_step) + 1
            logger.grid_search_header(
                w_min=config.w_grid_min,
                w_max=config.w_grid_max,
                step=config.w_grid_step,
                n_points=n_w_points,
                s_min=config.S_min,
            )
            
            # 创建网格搜索回调
            def grid_callback(metrics: Dict[str, Any]):
                logger.grid_point(metrics['w'], metrics['i'] + 1, metrics['n_total'])
                
                logger.objective(
                    w=metrics['w'],
                    e_profit=metrics['result'].expected_profit,
                    cvar=metrics['result'].cvar_profit,
                    worst=metrics['result'].worst_case_profit,
                    objective=metrics['result'].objective_value,
                )
                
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
                
                logger.finance(
                    revenue=metrics['revenue'],
                    cost=metrics['cost'],
                    profit=metrics['profit'],
                    e_profit=metrics['result'].expected_profit,
                    cvar=metrics['result'].cvar_profit,
                )
                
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
                
                logger.result(
                    is_feasible=metrics['is_feasible'],
                    is_best=metrics['is_new_best'],
                )
            
            # 调用优化器（网格搜索）
            result = engine.solve(state, w=None, callback=grid_callback)
            
            if not result.is_feasible:
                logger.warning(f"月 {t+1}: 无可行解")
                continue
            
            results.append(result)
            d = result.decision
            
            # 输出月度最优决策总结（重点突出引援决策）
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
            
            # 额外的引援决策摘要
            logger.summary("引援决策", {
                'y_star': '引进明星' if d.acquisition.y_star else '不引进',
                'r_rookie': f'{d.acquisition.r_rookie*100:.0f}%',
                'n_st': f'{d.trade.n_st}笔交易',
                'y_ext': f'{d.contract.y_ext}人续约',
                'n_min': f'{d.contract.n_min}份底薪',
            })
            
            # 状态转移
            realized_scenario = np.random.randint(0, scenarios.size)
            old_state = state
            state = engine.step(state, result.decision, realized_scenario)
            
            # 状态转移日志
            logger.state_transition(
                old_cash=old_state.finance.cash,
                new_cash=state.finance.cash,
                d_cash=state.finance.cash - old_state.finance.cash,
                old_debt=old_state.finance.debt,
                new_debt=state.finance.debt,
                d_debt=state.finance.debt - old_state.finance.debt,
                old_roster=len(old_state.roster),
                new_roster=len(state.roster),
                d_roster=len(state.roster) - len(old_state.roster),
                old_salary=old_state.total_salary,
                new_salary=state.total_salary,
                d_salary=state.total_salary - old_state.total_salary,
                old_streak=old_state.chemistry.streak,
                new_streak=state.chemistry.streak,
                d_streak=state.chemistry.streak - old_state.chemistry.streak,
                old_days=old_state.chemistry.days_stable,
                new_days=state.chemistry.days_stable,
                d_days=state.chemistry.days_stable - old_state.chemistry.days_stable,
                old_wr=old_state.chemistry.win_rate_recent,
                new_wr=state.chemistry.win_rate_recent,
                d_wr=(state.chemistry.win_rate_recent - old_state.chemistry.win_rate_recent) * 100,
            )
            
        except Exception as e:
            month_time = time.time() - month_start
            logger.error(f"月 {t+1}: {e}, 耗时={month_time:.1f}s")
            import traceback
            traceback.print_exc()
    
    total_time = time.time() - total_start
    logger.info(f"引援策略优化完成，总耗时: {total_time:.1f}s")
    
    # 关闭日志器
    logger.close()
    
    # 控制台: 完成
    print(f"[完成] 引援策略优化 ({total_time:.1f}s)")
    
    return results


def main():
    parser = argparse.ArgumentParser(description="NYK-ADMS Problem 2: 球员获取策略")
    parser.add_argument("--months", "-m", type=int, default=12, help="优化月数")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细模式")
    parser.add_argument("--fast", action="store_true", help="快速模式")
    args = parser.parse_args()
    
    # 加载统一配置
    config = UnifiedConfig.from_csv(PROJECT_ROOT / 'data' / 'params.csv')
    
    # 快速模式调整
    if args.fast:
        config.w_grid_step = 0.5  # 只测试3个w值
        config.n_scenarios = 10   # 减少场景数
        args.months = min(args.months, 2)  # 最多2个月
    
    try:
        results = run_acquisition_optimization(config, n_months=args.months, verbose=args.verbose)
    except Exception as e:
        print(f"[错误] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
