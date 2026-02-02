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
from pathlib import Path
from dataclasses import dataclass

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from run_shared import (
    BaseConfig,
    apply_fast_mode,
    convert_config_to_params,
    create_initial_state,
    run_optimization_loop,
    setup_engine,
    generate_scenario_set,
    add_common_args,
    apply_args_to_config,
)


@dataclass
class AcquisitionConfig(BaseConfig):
    """Problem 2 配置 - 继承基础配置"""
    
    # 可以覆盖某些默认值
    # 例如：更注重阵容稳定性
    gamma_2: float = 0.08  # 提高稳定期系数
    
    # 引援相关
    beta_star: float = 6.0  # 明星效应略高


# 默认配置实例
ACQUISITION_CONFIG = AcquisitionConfig()


def run_acquisition_optimization(config: AcquisitionConfig, n_months: int = 12, verbose: bool = True):
    """
    运行 Problem 2 优化
    """
    print("\n" + "=" * 70)
    print("  NYK-ADMS Problem 2: 球员获取策略优化")
    print("=" * 70)
    
    # 转换配置
    print("[1] 加载配置...")
    params = convert_config_to_params(config)
    
    # 创建初始状态
    print("[2] 创建初始状态...")
    initial_state = create_initial_state(config)
    print(f"    阵容: {len(initial_state.roster)} 人, 薪资: ${initial_state.total_salary:.1f}M")
    
    # 创建引擎
    print("[3] 初始化引擎...")
    engine = setup_engine(params, verbose=False)
    
    # 生成场景
    print(f"[4] 生成 {config.n_scenarios} 个场景...")
    scenarios = generate_scenario_set(engine, initial_state, config.random_seed)
    
    # 创建日志文件
    from datetime import datetime
    log_dir = Path(__file__).parent / "outputs" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"acquisition_{timestamp}.log"
    print(f"[5] 日志文件: {log_file}")
    
    # 运行优化循环
    def on_month_end(state, result, t):
        """每月结束后输出引援相关决策"""
        if result.is_feasible:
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
    
    results = run_optimization_loop(
        config=config,
        params=params,
        initial_state=initial_state,
        engine=engine,
        scenarios=scenarios,
        n_months=n_months,
        problem_name="Problem 2 (Acquisition)",
        on_month_end=on_month_end,
        verbose=verbose,
        log_file=log_file,
    )
    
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
    add_common_args(parser)
    args = parser.parse_args()
    
    config = ACQUISITION_CONFIG
    n_months = apply_args_to_config(args, config)
    
    try:
        results = run_acquisition_optimization(config, n_months=n_months, verbose=args.verbose if hasattr(args, 'verbose') else True)
        
        # 生成图表
        from src.utils.plot_results import generate_plots_for_results
        output_dir = "outputs/plots/question_2"
        plots = generate_plots_for_results(results, output_dir, "Q2 (Acquisition)")
        print(f"\n图表已保存到: {output_dir}")
        for name, path in plots.items():
            print(f"  - {name}: {path}")
        
        print("\n运行完成!")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
