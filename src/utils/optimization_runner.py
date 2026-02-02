"""
通用优化循环模块

将优化循环与日志输出统一到一个可复用的函数中。
所有使用拉格朗日松弛/网格搜索的脚本都可以调用此模块。

用法:
    from src.utils.optimization_runner import run_optimization_with_logging
    
    results = run_optimization_with_logging(
        config=config,
        engine=engine,
        initial_state=initial_state,
        scenarios=scenarios,
        n_months=12,
        compact=True,
        log_prefix="my_script",
    )
"""

import time
import numpy as np
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime

from .optimization_logger import (
    OptimizationLogger,
    create_grid_callback,
    log_state_transition,
    log_best_decision,
)


def run_optimization_with_logging(
    config: Any,
    engine: Any,
    initial_state: Any,
    scenarios: Any,
    n_months: int = 12,
    compact: bool = True,
    console: bool = True,
    log_prefix: str = "optimization",
    log_dir: str = "outputs/logs",
    on_month_start: Optional[Callable] = None,
    on_month_end: Optional[Callable] = None,
) -> List[Any]:
    """
    通用优化循环，带统一日志输出
    
    Args:
        config: UnifiedConfig 配置对象
        engine: NYKADMSEngine 优化引擎
        initial_state: 初始状态
        scenarios: 场景集合
        n_months: 优化月数
        compact: 是否使用紧凑模式
        console: 是否输出到控制台
        log_prefix: 日志文件前缀
        log_dir: 日志目录
        on_month_start: 月初回调
        on_month_end: 月末回调
        
    Returns:
        List[OptimizationResult]: 每月的优化结果
    """
    # 延迟导入避免循环依赖
    from src.models.performance import (
        compute_ts_raw, compute_chemistry, compute_injury_dro,
        compute_staff_effect, compute_ts_adj, wins_from_strength, 
        compute_competitiveness
    )
    from src.models.finance import compute_total_revenue, compute_total_cost
    
    # 创建日志器
    logger = OptimizationLogger(
        log_dir=log_dir,
        prefix=log_prefix,
        compact=compact,
        console=console,
        file=True,
    )
    
    if logger.log_path:
        print(f"[INFO] 日志输出到: {logger.log_path}")
    
    # 运行优化
    results = []
    state = initial_state.copy()
    total_start = time.time()
    
    for t in range(n_months):
        state.t = t
        month_start_time = time.time()
        
        # 月份分隔
        logger.month_start(t + 1, n_months)
        
        # 月初回调
        if on_month_start:
            on_month_start(t, state)
        
        try:
            # ===== 计算约束相关指标 =====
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
            
            # ===== 网格搜索配置 =====
            n_w_points = int((config.w_grid_max - config.w_grid_min) / config.w_grid_step) + 1
            
            if compact:
                # 紧凑模式：输出网格搜索头
                logger.grid_search_header(
                    w_min=config.w_grid_min,
                    w_max=config.w_grid_max,
                    step=config.w_grid_step,
                    n_points=n_w_points,
                    s_min=config.S_min,
                )
                
                # 创建网格回调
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
            else:
                grid_callback = None
            
            # ===== 调用优化器 =====
            result = engine.solve(state, w=None, callback=grid_callback)
            results.append(result)
            month_time = time.time() - month_start_time
            
            if not result.is_feasible:
                logger.warning(f"月 {t+1}: 无可行解, 耗时={month_time:.1f}s")
                continue
            
            d = result.decision
            
            # ===== 输出月度最优决策总结 =====
            log_best_decision(logger, engine, result, ts_adj, wins, comp)
            
            # ===== 状态转移 =====
            realized_scenario = np.random.randint(0, scenarios.size)
            old_state = state.copy() if hasattr(state, 'copy') else state
            new_state = engine.step(state, result.decision, realized_scenario)
            
            log_state_transition(logger, old_state, new_state)
            
            state = new_state
            
            # 月末回调
            if on_month_end:
                on_month_end(t, result, state)
            
        except Exception as e:
            month_time = time.time() - month_start_time
            logger.error(f"月 {t+1}: {e}, 耗时={month_time:.1f}s")
            import traceback
            traceback.print_exc()
            break
    
    total_time = time.time() - total_start
    logger.info(f"优化完成，总耗时: {total_time:.1f}s")
    
    # 关闭日志器
    logger.close()
    
    return results


def print_optimization_summary(results: List[Any], engine: Any):
    """
    打印优化结果摘要
    
    Args:
        results: 优化结果列表
        engine: 优化引擎
    """
    print("\n" + "=" * 70)
    print("  优化结果摘要")
    print("=" * 70)
    
    feasible_results = [r for r in results if r.is_feasible]
    total_profit = sum(r.expected_profit for r in feasible_results)
    avg_cvar = np.mean([r.cvar_profit for r in feasible_results]) if feasible_results else 0
    
    print(f"\n    可行解数量: {len(feasible_results)}/{len(results)}")
    print(f"    累计期望利润: ${total_profit:.2f}M")
    if hasattr(engine, 'w_star'):
        print(f"    最优权重 w*: {engine.w_star:.2f}")
    print(f"    平均 CVaR: ${avg_cvar:.2f}M")
    
    return {
        'feasible_count': len(feasible_results),
        'total_count': len(results),
        'total_profit': total_profit,
        'avg_cvar': avg_cvar,
    }
