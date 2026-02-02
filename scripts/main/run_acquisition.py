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


def run_acquisition_optimization(config: UnifiedConfig, n_months: int = 12, verbose: bool = True):
    """
    运行 Problem 2 优化 (重构版 - 使用统一工厂)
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
        prefix='acquisition',
        console=False,
        file=True,
    )
    
    # 控制台: 开始 + 日志位置
    print(f"[开始] 引援策略优化 ({n_months}个月)")
    if logger.log_path:
        print(f"[日志] {logger.log_path}")
    
    # 运行滚动优化
    results = []
    current_state = initial_state
    
    for month in range(n_months):
        # 月份分隔
        logger.month_start(month + 1, n_months)
        
        # 单月优化
        monthly_results = engine.optimize(current_state, scenarios)
        
        if monthly_results and monthly_results[0].is_feasible:
            result = monthly_results[0]  # 取最优解
            results.append(result)
            
            # 日志输出
            d = result.decision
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
            logger.warning(f"月 {month+1}: 无可行解")
    
    # 关闭日志器
    logger.close()
    
    # 控制台: 完成
    print(f"[完成] 引援策略优化")
    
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
        sys.exit(1)


if __name__ == "__main__":
    main()
