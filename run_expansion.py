#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS Problem 3: NBA扩军情景模拟

用法:
    conda activate mcm
    python run_expansion.py --fast   # 快速模式 (推荐测试)
    python run_expansion.py          # 完整模式

问题描述:
    模拟NBA扩军（西雅图/拉斯维加斯）对尼克斯的影响：
    - 差旅成本增加
    - 竞争密度变化 (32队 vs 30队)
    - 收入稀释 (TV, RSN)
    - 选秀风险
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
class ExpansionConfig(BaseConfig):
    """Problem 3 配置 - 扩军情景"""
    
    # 扩军开关
    expansion_enabled: bool = True
    
    # 扩军参数 (参考论文)
    new_teams_count: int = 2       # 新增球队数
    cd_travel: float = 0.012       # $12k / 1000km
    lambda_comp: float = 0.20      # 竞争密度乘数
    
    # TV 收入调整
    xi_nat: float = 0.06           # 全美电视增长
    xi_rsn: float = 0.50           # RSN 增长敏感度
    psi_rsn: float = 0.35          # RSN 竞争惩罚
    
    # 选秀风险
    protected_count: int = 8       # 保护名单人数
    pick_prob: float = 0.08        # 选中概率


# 默认配置实例
EXPANSION_CONFIG = ExpansionConfig()


def run_expansion_optimization(config: ExpansionConfig, n_months: int = 12, verbose: bool = True):
    """
    运行 Problem 3 扩军模拟
    """
    from src.core.params import ExpansionParameters
    
    print("\n" + "=" * 70)
    print("  NYK-ADMS Problem 3: NBA扩军情景模拟")
    print("=" * 70)
    
    if config.expansion_enabled:
        print("\n  [扩军参数]")
        print(f"    新球队数: {config.new_teams_count} (Seattle & Vegas)")
        print(f"    差旅成本: ${config.cd_travel * 1000:.0f}/1000km")
        print(f"    竞争密度: λ_comp = {config.lambda_comp}")
        print(f"    选秀保护: 前 {config.protected_count} 名球员")
    
    # 转换配置 + 扩军参数
    print("\n[1] 加载配置...")
    
    expansion_params = ExpansionParameters(
        ENABLED=config.expansion_enabled,
        NEW_TEAMS_COUNT=config.new_teams_count,
        CD_TRAVEL=config.cd_travel,
        LAMBDA_COMP=config.lambda_comp,
        XI_NAT=config.xi_nat,
        XI_RSN=config.xi_rsn,
        PSI_RSN=config.psi_rsn,
        PROTECTED_COUNT=config.protected_count,
        PICK_PROB=config.pick_prob,
    )
    
    params = convert_config_to_params(config, expansion_params=expansion_params)
    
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
    log_file = log_dir / f"expansion_{timestamp}.log"
    print(f"[5] 日志文件: {log_file}")
    
    # 运行优化循环
    def on_month_end(state, result, t):
        """每月结束后输出扩军影响"""
        if result.is_feasible:
            # 可以在这里输出扩军特定的指标
            pass
    
    results = run_optimization_loop(
        config=config,
        params=params,
        initial_state=initial_state,
        engine=engine,
        scenarios=scenarios,
        n_months=n_months,
        problem_name="Problem 3 (Expansion)",
        on_month_end=on_month_end,
        verbose=verbose,
        log_file=log_file,
    )
    
    # 输出扩军影响摘要
    print("\n" + "=" * 70)
    print("  扩军影响评估")
    print("=" * 70)
    
    feasible = [r for r in results if r.is_feasible]
    if feasible:
        total_profit = sum(r.expected_profit for r in feasible)
        avg_profit = total_profit / len(feasible)
        
        print(f"    模拟月数: {len(feasible)} 个月")
        print(f"    累计期望利润: ${total_profit:.2f}M")
        print(f"    月均利润: ${avg_profit:.2f}M")
        
        # 扩军影响估算
        # (与非扩军场景对比需要另行计算)
        print(f"\n    [扩军带来的额外因素]")
        print(f"    - 差旅成本增加: ~${config.cd_travel * 12000:.1f}M/年")
        print(f"    - 竞争密度: 30队 → 32队 (+{(32/30-1)*100:.1f}%)")
        print(f"    - 选秀风险: 每年 {config.pick_prob*100:.0f}% 概率失去保护外球员")
    
    return results


def main():
    parser = argparse.ArgumentParser(description="NYK-ADMS Problem 3: 扩军模拟")
    add_common_args(parser)
    parser.add_argument("--no-expansion", action="store_true", help="禁用扩军（作为对照组）")
    args = parser.parse_args()
    
    config = EXPANSION_CONFIG
    
    if args.no_expansion:
        config.expansion_enabled = False
        print("[对照组] 扩军已禁用")
    
    n_months = apply_args_to_config(args, config)
    
    try:
        results = run_expansion_optimization(config, n_months=n_months, verbose=args.verbose if hasattr(args, 'verbose') else True)
        
        # 生成图表
        from src.utils.plot_results import generate_plots_for_results
        output_dir = "outputs/plots/question_3"
        plots = generate_plots_for_results(results, output_dir, "Q3 (Expansion)")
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
