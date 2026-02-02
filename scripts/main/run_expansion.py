#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
NYK-ADMS Problem 3: NBA扩军情景模拟

用法:
    conda activate mcm
    python run_expansion.py --fast   # 快速模式 (推荐测试)
    python run_expansion.py          # 完整模式 (三场景对比)

问题描述:
    模拟NBA扩军（西雅图/拉斯维加斯）对尼克斯的影响：
    - 差旅成本增加
    - 竞争密度变化 (32队 vs 30队)
    - 收入稀释 (TV, RSN)
    - 选秀风险
    
    T3.tex 要求的三个场景:
    - BOS: Boston 迁移至 Seattle (对 NYK 影响最小)
    - NYC: NYC 共址 (竞争密度最高)
    - MIN: Minnesota 转至东部分区 (日程结构变化)
"""

import sys
import argparse
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
import numpy as np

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


@dataclass
class ScenarioResult:
    """单个场景的求解结果"""
    scenario_name: str
    description: str
    results: List[Any]
    total_profit: float
    avg_monthly_profit: float
    phi_comp: float
    delta_dist_km: float


def run_single_scenario(
    config: ExpansionConfig,
    scenario_name: str,
    n_months: int = 12,
    verbose: bool = True,
) -> ScenarioResult:
    """
    运行单个扩军场景
    
    Args:
        config: 扩军配置
        scenario_name: 场景名称 ('BOS', 'NYC', 'MIN')
        n_months: 模拟月数
        verbose: 是否输出详细日志
        
    Returns:
        ScenarioResult: 场景求解结果
    """
    from src.core.params import ExpansionParameters
    from src.models.finance.expansion import EXPANSION_SCENARIOS, get_expansion_context_for_scenario
    
    # 获取场景信息
    if scenario_name in EXPANSION_SCENARIOS:
        scenario_info = EXPANSION_SCENARIOS[scenario_name]
        description = scenario_info.description
    else:
        description = '默认扩军场景'
    
    if verbose:
        print(f"\n  [场景 {scenario_name}] {description}")
    
    # 创建扩军参数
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
    
    # 获取场景上下文
    exp_context = get_expansion_context_for_scenario(scenario_name, expansion_params)
    
    if verbose:
        print(f"    差旅增量: {exp_context['delta_dist_km']:.0f} km/年")
        print(f"    竞争密度: phi_comp = {exp_context['phi_comp']:.3f}")
    
    # 转换配置
    params = convert_config_to_params(config, expansion_params=expansion_params)
    # 注入场景上下文
    params.configurable.expansion_context = exp_context
    
    # 创建初始状态
    initial_state = create_initial_state(config)
    
    # 创建引擎 (传入场景名称)
    from src.engine import NYKADMSEngine, EngineConfig
    engine_config = EngineConfig(verbose=False, use_grid_search=True)
    engine = NYKADMSEngine(engine_config)
    engine.load_inputs(params, expansion_scenario=scenario_name)
    
    # 生成场景
    scenarios = generate_scenario_set(engine, initial_state, config.random_seed)
    
    # 运行优化循环 (静默模式)
    from datetime import datetime
    log_dir = Path(__file__).parent.parent.parent / "outputs" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"expansion_{scenario_name}_{timestamp}.log"
    
    results = run_optimization_loop(
        config=config,
        params=params,
        initial_state=initial_state,
        engine=engine,
        scenarios=scenarios,
        n_months=n_months,
        problem_name=f"P3-{scenario_name}",
        on_month_end=None,
        verbose=False,  # 静默运行
        log_file=log_file,
    )
    
    # 汇总结果
    feasible = [r for r in results if r.is_feasible]
    total_profit = sum(r.expected_profit for r in feasible) if feasible else 0.0
    avg_profit = total_profit / len(feasible) if feasible else 0.0
    
    if verbose:
        print(f"    结果: {len(feasible)} 月可行, 累计利润 ${total_profit:.2f}M")
    
    return ScenarioResult(
        scenario_name=scenario_name,
        description=description,
        results=results,
        total_profit=total_profit,
        avg_monthly_profit=avg_profit,
        phi_comp=exp_context['phi_comp'],
        delta_dist_km=exp_context['delta_dist_km'],
    )


def run_baseline(config: ExpansionConfig, n_months: int = 12, verbose: bool = True) -> ScenarioResult:
    """
    运行基线场景 (无扩军)
    
    Args:
        config: 配置
        n_months: 模拟月数
        verbose: 是否输出详细日志
        
    Returns:
        ScenarioResult: 基线结果
    """
    if verbose:
        print("\n  [基线] 无扩军 (30队)")
    
    # 禁用扩军 - 复制配置但不使用 n_months
    baseline_config = ExpansionConfig()
    baseline_config.expansion_enabled = False
    # 复制场景和随机种子配置
    baseline_config.n_scenarios = config.n_scenarios
    baseline_config.random_seed = config.random_seed
    
    params = convert_config_to_params(baseline_config, expansion_params=None)
    initial_state = create_initial_state(baseline_config)
    
    from src.engine import NYKADMSEngine, EngineConfig
    engine_config = EngineConfig(verbose=False, use_grid_search=True)
    engine = NYKADMSEngine(engine_config)
    engine.load_inputs(params)
    
    scenarios = generate_scenario_set(engine, initial_state, baseline_config.random_seed)
    
    from datetime import datetime
    log_dir = Path(__file__).parent.parent.parent / "outputs" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = log_dir / f"expansion_BASELINE_{timestamp}.log"
    
    results = run_optimization_loop(
        config=baseline_config,
        params=params,
        initial_state=initial_state,
        engine=engine,
        scenarios=scenarios,
        n_months=n_months,
        problem_name="P3-BASELINE",
        on_month_end=None,
        verbose=False,
        log_file=log_file,
    )
    
    feasible = [r for r in results if r.is_feasible]
    total_profit = sum(r.expected_profit for r in feasible) if feasible else 0.0
    avg_profit = total_profit / len(feasible) if feasible else 0.0
    
    if verbose:
        print(f"    结果: {len(feasible)} 月可行, 累计利润 ${total_profit:.2f}M")
    
    return ScenarioResult(
        scenario_name='BASELINE',
        description='无扩军 (30队)',
        results=results,
        total_profit=total_profit,
        avg_monthly_profit=avg_profit,
        phi_comp=1.0,
        delta_dist_km=0.0,
    )


def compute_strategy_delta(baseline: ScenarioResult, scenario: ScenarioResult) -> Dict[str, float]:
    """
    计算策略变化 Δx* = x*_exp - x*_base
    
    T3.tex 要求输出:
    - ticketing: 票价策略变化
    - media: 媒体投资变化
    - venue/operations: 场馆运营变化
    - acquisition/trade: 引援/交易策略变化
    """
    delta = {}
    
    base_decisions = [r.decision for r in baseline.results if r.is_feasible]
    exp_decisions = [r.decision for r in scenario.results if r.is_feasible]
    
    if not base_decisions or not exp_decisions:
        return {'error': 'insufficient data'}
    
    # 1. 票价策略
    base_price = np.mean([d.ticketing.p_reg for d in base_decisions])
    exp_price = np.mean([d.ticketing.p_reg for d in exp_decisions])
    delta['delta_p_ticket'] = exp_price - base_price
    
    # 2. 媒体投资
    base_stream = np.mean([d.merch.r_stream for d in base_decisions])
    exp_stream = np.mean([d.merch.r_stream for d in exp_decisions])
    delta['delta_r_stream'] = exp_stream - base_stream
    
    base_spon = np.mean([d.merch.n_spon for d in base_decisions])
    exp_spon = np.mean([d.merch.n_spon for d in exp_decisions])
    delta['delta_n_spon'] = exp_spon - base_spon
    
    # 3. 场馆运营
    base_ads = np.mean([d.venue.n_ads for d in base_decisions])
    exp_ads = np.mean([d.venue.n_ads for d in exp_decisions])
    delta['delta_n_ads'] = exp_ads - base_ads
    
    # 4. 场馆维护
    base_maint = np.mean([d.venue.b_maint for d in base_decisions])
    exp_maint = np.mean([d.venue.b_maint for d in exp_decisions])
    delta['delta_b_maint'] = exp_maint - base_maint
    
    # 5. 引援/交易
    base_star = sum(1 for d in base_decisions if d.acquisition.y_star)
    exp_star = sum(1 for d in exp_decisions if d.acquisition.y_star)
    delta['delta_star_acq'] = exp_star - base_star
    
    base_trades = sum(d.trade.n_st for d in base_decisions)
    exp_trades = sum(d.trade.n_st for d in exp_decisions)
    delta['delta_trades'] = exp_trades - base_trades
    
    # 利润变化
    delta['delta_profit'] = scenario.total_profit - baseline.total_profit
    delta['delta_profit_pct'] = (delta['delta_profit'] / baseline.total_profit * 100) if baseline.total_profit != 0 else 0.0
    
    return delta


def generate_comparison_report(
    baseline: ScenarioResult,
    scenarios: Dict[str, ScenarioResult],
    output_dir: Path,
) -> None:
    """
    生成三场景对比报告 (Markdown)
    
    T3.tex 要求输出 Δx* 分解
    """
    report_path = output_dir / 'reports' / 'expansion_comparison_report.md'
    report_path.parent.mkdir(parents=True, exist_ok=True)
    
    lines = []
    lines.append("# NBA 扩军冲击分析报告 (Task 3)")
    lines.append("")
    lines.append(f"**生成日期**: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    lines.append("## 执行摘要")
    lines.append("")
    lines.append("本报告分析三个扩军场景对纽约尼克斯队决策的影响。")
    lines.append("")
    lines.append("## 场景对比")
    lines.append("")
    lines.append("| 场景 | 描述 | phi_comp | 差旅增量 | 累计利润 | Δ利润 |")
    lines.append("|------|------|----------|----------|----------|-------|")
    lines.append(f"| BASELINE | {baseline.description} | 1.000 | 0 km | ${baseline.total_profit:.1f}M | - |")
    
    for name, sc in scenarios.items():
        delta_profit = sc.total_profit - baseline.total_profit
        lines.append(f"| {name} | {sc.description} | {sc.phi_comp:.3f} | {sc.delta_dist_km:.0f} km | ${sc.total_profit:.1f}M | ${delta_profit:+.1f}M |")
    
    lines.append("")
    lines.append("## 策略变化 Δx* 分解")
    lines.append("")
    
    for name, sc in scenarios.items():
        delta = compute_strategy_delta(baseline, sc)
        lines.append(f"### 场景 {name}")
        lines.append("")
        lines.append(f"**{sc.description}**")
        lines.append("")
        lines.append("| 策略维度 | 基线 → 扩军 | Δ |")
        lines.append("|----------|-------------|---|")
        
        if 'error' not in delta:
            lines.append(f"| 票价乘数 | → | {delta['delta_p_ticket']:+.3f} |")
            lines.append(f"| 流媒体投资 | → | {delta['delta_r_stream']:+.3f} |")
            lines.append(f"| 赞助商数 | → | {delta['delta_n_spon']:+.1f} |")
            lines.append(f"| 广告位数 | → | {delta['delta_n_ads']:+.1f} |")
            lines.append(f"| 场馆维护 | → | {delta['delta_b_maint']:+.3f} |")
            lines.append(f"| 明星引援 | → | {delta['delta_star_acq']:+d} 次 |")
            lines.append(f"| 交易次数 | → | {delta['delta_trades']:+d} 笔 |")
            lines.append(f"| **累计利润** | → | **{delta['delta_profit']:+.1f}M ({delta['delta_profit_pct']:+.1f}%)** |")
        else:
            lines.append("| (数据不足) | - | - |")
        
        lines.append("")
    
    lines.append("## 论文公式验证")
    lines.append("")
    lines.append("### T3.tex 收入调整公式")
    lines.append("")
    lines.append("$$Rev_t = TV^{nat}_t + TV^{rsn}_t + TV^{str}_t + Gate_t + Merch_t + Spon_t + R^{star}_t$$")
    lines.append("")
    lines.append("### 竞争密度乘数")
    lines.append("")
    lines.append("$$\\Phi^{comp} = 1 + \\lambda_{comp} \\frac{N^{near} - N^{near}_0}{N^{near}_0}$$")
    lines.append("")
    lines.append("---")
    lines.append("*本报告由 NYK-ADMS Task 3 模块自动生成*")
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    
    print(f"\n[报告] 已生成: {report_path}")


def run_expansion_optimization(config: ExpansionConfig, n_months: int = 12, verbose: bool = True):
    """
    运行 Problem 3 扩军模拟 - 三场景对比
    
    根据 T3.tex 要求，对 BOS/NYC/MIN 三个场景分别求解，
    并输出 Δx* (策略变化)
    """
    print("\n" + "=" * 70)
    print("  NYK-ADMS Problem 3: NBA扩军情景模拟 (三场景对比)")
    print("=" * 70)
    
    if config.expansion_enabled:
        print("\n  [扩军参数]")
        print(f"    新球队数: {config.new_teams_count} (Seattle & Vegas)")
        print(f"    差旅成本: ${config.cd_travel * 1000:.0f}/1000km")
        print(f"    竞争密度: λ_comp = {config.lambda_comp}")
        print(f"    选秀保护: 前 {config.protected_count} 名球员")
    
    # 1. 运行基线 (无扩军)
    print("\n[1/5] 运行基线场景...")
    baseline = run_baseline(config, n_months=n_months, verbose=verbose)
    
    # 2. 运行三个扩军场景
    scenarios = {}
    for i, scenario_name in enumerate(['BOS', 'NYC', 'MIN'], start=2):
        print(f"\n[{i}/5] 运行场景 {scenario_name}...")
        scenarios[scenario_name] = run_single_scenario(
            config, scenario_name, n_months=n_months, verbose=verbose
        )
    
    # 3. 生成对比报告
    print("\n[5/5] 生成对比报告...")
    output_dir = Path(__file__).parent.parent.parent / 'outputs'
    generate_comparison_report(baseline, scenarios, output_dir)
    
    # 4. 输出摘要
    print("\n" + "=" * 70)
    print("  扩军影响评估摘要")
    print("=" * 70)
    
    print(f"\n  {'场景':<10} {'累计利润':>12} {'Δ利润':>12} {'phi_comp':>10}")
    print(f"  {'-'*10} {'-'*12} {'-'*12} {'-'*10}")
    print(f"  {'BASELINE':<10} ${baseline.total_profit:>10.1f}M {'---':>12} {baseline.phi_comp:>10.3f}")
    
    for name, sc in scenarios.items():
        delta = sc.total_profit - baseline.total_profit
        print(f"  {name:<10} ${sc.total_profit:>10.1f}M ${delta:>+10.1f}M {sc.phi_comp:>10.3f}")
    
    # 5. 关键发现
    worst_scenario = min(scenarios.values(), key=lambda x: x.total_profit)
    best_scenario = max(scenarios.values(), key=lambda x: x.total_profit)
    
    print(f"\n  [关键发现]")
    print(f"    - 最坏场景: {worst_scenario.scenario_name} (Δ利润 ${worst_scenario.total_profit - baseline.total_profit:+.1f}M)")
    print(f"    - 最优场景: {best_scenario.scenario_name} (Δ利润 ${best_scenario.total_profit - baseline.total_profit:+.1f}M)")
    print(f"    - 竞争密度最高: NYC (phi_comp = {scenarios['NYC'].phi_comp:.3f})")
    
    return {
        'baseline': baseline,
        'scenarios': scenarios,
    }


def main():
    parser = argparse.ArgumentParser(description="NYK-ADMS Problem 3: 扩军模拟 (三场景对比)")
    add_common_args(parser)
    parser.add_argument("--no-expansion", action="store_true", help="禁用扩军（仅运行基线）")
    parser.add_argument("--scenario", type=str, choices=['BOS', 'NYC', 'MIN', 'ALL'], 
                        default='ALL', help="运行特定场景或全部")
    args = parser.parse_args()
    
    config = EXPANSION_CONFIG
    
    if args.no_expansion:
        config.expansion_enabled = False
        print("[对照组] 扩军已禁用")
    
    n_months = apply_args_to_config(args, config)
    
    try:
        if args.scenario == 'ALL':
            # 运行完整三场景对比
            all_results = run_expansion_optimization(
                config, n_months=n_months, 
                verbose=getattr(args, 'verbose', True)
            )
            
            # 生成图表
            from src.utils.plot_results import generate_plots_for_results
            output_dir = "outputs/plots/question_3"
            
            # 为每个场景生成图表
            for name, sc in all_results['scenarios'].items():
                plots = generate_plots_for_results(
                    sc.results, 
                    f"{output_dir}/{name}", 
                    f"Q3-{name}"
                )
            
            print(f"\n图表已保存到: {output_dir}")
        else:
            # 运行单个场景
            result = run_single_scenario(
                config, args.scenario, n_months=n_months, 
                verbose=getattr(args, 'verbose', True)
            )
            
            from src.utils.plot_results import generate_plots_for_results
            output_dir = f"outputs/plots/question_3/{args.scenario}"
            plots = generate_plots_for_results(result.results, output_dir, f"Q3-{args.scenario}")
            print(f"\n图表已保存到: {output_dir}")
        
        print("\n运行完成!")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
