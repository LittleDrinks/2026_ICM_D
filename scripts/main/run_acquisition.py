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
from pathlib import Path
from dataclasses import dataclass

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

# 定义项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent

from config_factory import UnifiedConfig, create_full_setup
from src.utils.optimization_logger import OptimizationLogger


def run_acquisition_optimization(config: UnifiedConfig, n_months: int = 12, verbose: bool = True, compact: bool = True):
    """
    运行 Problem 2 优化 (重构版 - 使用统一工厂)
    """
    print("\n" + "=" * 70)
    print("  NYK-ADMS Problem 2: 球员获取策略优化")
    print("=" * 70)
    
    # 球员引援策略的特定调整
    config.gamma_2 = 0.08  # 提高稳定期系数，注重阵容稳定性
    config.beta_star = 6.0  # 明星效应略高
    
    # 使用统一工厂创建所有组件
    print(f"\n[配置] 引援策略优化 - {n_months}个月滚动优化")
    print(f"  - 稳定期系数: {config.gamma_2}")
    print(f"  - 明星效应: {config.beta_star}")
    
    setup = create_full_setup(
        config=config,
        use_dro=True,
        use_cvar=True,
        verbose=verbose
    )
    
    engine = setup['engine']
    initial_state = setup['initial_state']
    scenarios = setup['scenarios']
    
    print(f"  - 阵容: {len(initial_state.roster)} 人, 薪资: ${initial_state.total_salary:.1f}M")
    print(f"  - 场景数: {scenarios.size}")
    
    # 创建日志器
    logger = OptimizationLogger(
        log_dir=str(PROJECT_ROOT / 'outputs' / 'logs'),
        prefix='acquisition',
        compact=compact,
        console=True,
        file=True,
    )
    
    if logger.log_path:
        print(f"[日志] 输出到: {logger.log_path}")
    
    # 运行滚动优化
    print(f"\n[运行优化] {n_months}个月滚动优化")
    results = []
    current_state = initial_state
    
    for month in range(n_months):
        # 月份分隔
        logger.month_start(month + 1, n_months)
        
        print(f"\n--- 月 {month+1} ---")
        start_time = time.time()
        
        # 单月优化
        monthly_results = engine.optimize(current_state, scenarios)
        
        if monthly_results and monthly_results[0].is_feasible:
            result = monthly_results[0]  # 取最优解
            results.append(result)
            
            # 输出引援相关决策
            d = result.decision
            acq_info = []
            if d.acquisition.y_star:
                acq_info.append("引进球星")
            if d.acquisition.r_rookie > 0.3:
                acq_info.append(f"新秀投入{d.acquisition.r_rookie*100:.0f}%")
            if d.trade.n_st > 0:
                acq_info.append(f"交易{d.trade.n_st}笔")
            if d.contract.y_ext > 0:
                acq_info.append(f"续约{d.contract.y_ext}年")
            if acq_info:
                print(f"       └─ 引援: {', '.join(acq_info)}")
            
            # 日志输出
            if compact:
                logger.summary("引援决策", {
                    'y_star': '是' if d.acquisition.y_star else '否',
                    'r_rookie': f'{d.acquisition.r_rookie*100:.0f}%',
                    'n_st': d.trade.n_st,
                    'y_ext': d.contract.y_ext,
                    'profit': f'${result.expected_profit:.2f}M',
                })
            
            # 更新状态（简化版）
            current_state = result.state_next
        else:
            print(f"    月 {month+1}: 无可行解")
            logger.warning(f"月 {month+1}: 无可行解")
        
        elapsed = time.time() - start_time
        print(f"    耗时: {elapsed:.1f}s")
    
    # 关闭日志器
    logger.close()
    
    # 输出引援策略摘要
    print("\n" + "=" * 70)
    print("  引援策略摘要")
    print("=" * 70)
    
    feasible = [r for r in results if r.is_feasible]
    if feasible:
        star_months = sum(1 for r in feasible if r.decision.acquisition.y_star)
        avg_rookie = sum(r.decision.acquisition.r_rookie for r in feasible) / len(feasible)
        total_trades = sum(r.decision.trade.n_st for r in feasible)
        total_extensions = sum(r.decision.contract.y_ext for r in feasible)
        
        print(f"    引进球星: {star_months} 个月采取行动")
        print(f"    新秀投入: 平均 {avg_rookie*100:.1f}%")
        print(f"    短期交易: 共 {total_trades} 笔")
        print(f"    续约年数: 共 {total_extensions} 年")
    
    return results


def main():
    parser = argparse.ArgumentParser(description="NYK-ADMS Problem 2: 球员获取策略")
    parser.add_argument("--months", "-m", type=int, default=12, help="优化月数")
    parser.add_argument("--compact", "-c", action="store_true", default=True, help="紧凑日志模式（默认开启）")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细模式（关闭紧凑日志）")
    parser.add_argument("--fast", action="store_true", help="快速模式")
    args = parser.parse_args()
    
    # 加载统一配置
    config = UnifiedConfig.from_csv(PROJECT_ROOT / 'data' / 'params.csv')
    
    # 快速模式调整
    if args.fast:
        config.w_grid_step = 0.5  # 只测试3个w值
        config.n_scenarios = 10   # 减少场景数
        args.months = min(args.months, 2)  # 最多2个月
        print("[快速模式] 已启用，减少计算量")
    
    # verbose 模式关闭 compact
    compact = args.compact and not args.verbose
    
    try:
        results = run_acquisition_optimization(config, n_months=args.months, verbose=args.verbose, compact=compact)
        print("\n运行完成!")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
