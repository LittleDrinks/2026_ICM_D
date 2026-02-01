#!/usr/bin/env python3
"""
NYK-ADMS: 纽约尼克斯自适应决策管理系统

主入口文件

使用方法:
    python main.py                    # 使用默认配置运行
    python main.py --config config.yaml
    python main.py --months 24        # 运行 24 个月
    python main.py --compare          # 与基线对比
"""

import argparse
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from src.engine import NYKADMSEngine, EngineConfig, create_engine, load_inputs
from src.engine.output import format_report
from src.data import load_parameters
from src.data.mock import generate_nyk_roster
from src.core.state import State, ChemistryState, FinancialState, MarketState, UncertaintyEstimates
from src.baselines import (
    GreedyWinBaseline, ProfitFirstBaseline, DeterministicBaseline,
    compare_baselines, format_comparison_table
)
from src.utils.logging import setup_logging, get_logger


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="NYK-ADMS: 纽约尼克斯自适应决策管理系统"
    )
    parser.add_argument(
        "--config", "-c",
        type=str,
        default=None,
        help="配置文件路径 (YAML)"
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
        default=100,
        help="场景数量 (默认: 100)"
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="与基线策略对比"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="输出目录"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="详细输出"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="随机种子"
    )
    
    return parser.parse_args()


def create_initial_state(seed: int = 42) -> State:
    """创建初始状态"""
    roster = generate_nyk_roster(seed=seed)
    
    return State(
        t=0,
        roster=roster,
        chemistry=ChemistryState(
            days_stable=30,
            streak=0,
            base_chemistry=0.75,
        ),
        financial=FinancialState(
            cash=50.0,
            debt=0.0,
        ),
        market=MarketState(
            fan_base=1.0,
            market_size=1.2,  # 纽约大市场
            brand_value=1.0,
        ),
        uncertainty=UncertaintyEstimates(),
    )


def run_main_optimization(args):
    """运行主优化"""
    logger = get_logger()
    
    # 加载参数
    params = load_parameters(args.config)
    
    # 更新场景数
    params.configurable.n_scenarios = args.scenarios
    
    # 创建引擎
    config = EngineConfig(
        n_scenarios=args.scenarios,
        max_iterations=100,
        verbose=args.verbose,
    )
    engine = create_engine(params, config)
    
    # 创建初始状态
    initial_state = create_initial_state(seed=args.seed)
    logger.info(f"初始阵容: {len(initial_state.roster)} 名球员")
    logger.info(f"总薪资: ${initial_state.total_salary:.1f}M")
    
    # 生成场景
    scenarios = engine.generate_scenarios(seed=args.seed)
    logger.info(f"生成 {scenarios.n_scenarios} 个场景")
    
    # 运行优化
    logger.info(f"开始 {args.months} 个月优化...")
    results = engine.run_horizon(initial_state, scenarios, n_months=args.months)
    
    # 生成报告
    report = format_report(results)
    print("\n" + "=" * 60)
    print("NYK-ADMS 优化结果")
    print("=" * 60)
    print(report)
    
    # 生成第一年行动计划
    if args.months >= 12:
        plan = engine.get_year1_plan(results[:12])
        print("\n" + plan.to_markdown())
    
    return results


def run_baseline_comparison(args):
    """运行基线对比"""
    logger = get_logger()
    
    # 加载参数
    params = load_parameters(args.config)
    params.configurable.n_scenarios = args.scenarios
    
    # 创建初始状态
    initial_state = create_initial_state(seed=args.seed)
    
    # 生成场景
    from src.scenarios.generator import generate_scenarios
    scenarios = generate_scenarios(
        n_scenarios=args.scenarios,
        seed=args.seed,
    )
    
    logger.info("运行 NYK-ADMS 优化...")
    config = EngineConfig(
        n_scenarios=args.scenarios,
        verbose=False,
    )
    engine = create_engine(params, config)
    nyk_results = engine.run_horizon(initial_state, scenarios, n_months=args.months)
    
    logger.info("运行 B1: Greedy Win (w=0)...")
    b1 = GreedyWinBaseline(params)
    b1_results = b1.run_horizon(initial_state.copy(), scenarios, n_months=args.months)
    
    logger.info("运行 B2: Profit First (w=1)...")
    b2 = ProfitFirstBaseline(params)
    b2_results = b2.run_horizon(initial_state.copy(), scenarios, n_months=args.months)
    
    logger.info("运行 B3: Deterministic...")
    b3 = DeterministicBaseline(params)
    b3_results = b3.run_horizon(initial_state.copy(), scenarios, n_months=args.months)
    
    # 对比
    comparison = compare_baselines(nyk_results, b1_results, b2_results, b3_results)
    
    print("\n" + "=" * 60)
    print("策略对比结果")
    print("=" * 60)
    print(format_comparison_table(comparison))
    
    return comparison


def main():
    """主函数"""
    args = parse_args()
    
    # 设置日志
    import logging
    level = logging.DEBUG if args.verbose else logging.INFO
    setup_logging(level=level, chinese=True)
    
    logger = get_logger()
    logger.info("=" * 60)
    logger.info("NYK-ADMS: 纽约尼克斯自适应决策管理系统")
    logger.info("=" * 60)
    
    try:
        if args.compare:
            run_baseline_comparison(args)
        else:
            run_main_optimization(args)
        
        logger.info("运行完成！")
        
    except Exception as e:
        logger.error(f"运行失败: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
